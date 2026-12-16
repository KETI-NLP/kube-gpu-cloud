"""v4.34.0 Node Tagging & Configurable Equipment Usage Log System (장비일지 / i-Tube).

Features:
1. Per-Node Custom Tags & Equipment Profile (`tags`, `equipment_name`, `equipment_number`,
   `equipment_type`, `require_equipment_log`, `log_template_id`, optional K8s label sync).
2. Configurable Equipment Log Templates:
   - Built-in `tpl-itube-v1` (official 22-column i-Tube Excel template + exact dropdown & date/year/2-month rules).
   - Built-in `tpl-basic-lab` (lightweight internal R&D equipment log).
   - Admin-creatable custom templates bound per node or cluster.
3. 2-Phase Automatic Lifecycle:
   - Phase 1 (Start/Submit): validates required pre-start fields (returning HTTP 422 with template schema
     so AI Agents / UI know exactly what to fill) and opens an `InProgress` equipment log with `start_date`.
   - Phase 2 (Complete/Release): auto-populates `end_date` and exact numeric `usage_hours`, moving entry
     to `Completed` (or allows manual finalization/amendment).
4. Pure-Python Zero-Dependency `.xlsx` (OOXML) & `.csv` Export matching the 22-column i-Tube upload layout.
"""

from __future__ import annotations

import csv
import io
import re
import threading
import zipfile
from datetime import UTC, date, datetime
from typing import Any
from uuid import uuid4
from xml.sax.saxutils import escape as xml_escape

from fastapi import Header, Query, Request
from fastapi.responses import JSONResponse, Response

from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_NODE_GOV = "v4_34_node_governance"
_NS_LOG_TEMPLATES = "v4_34_equipment_log_templates"
_NS_EQUIP_LOGS = "v4_34_equipment_logs"
_NS_LOG_DEFAULTS = "v4_35_equipment_log_defaults"

_TAG_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,48}$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Exact dropdown options extracted from official i-Tube Sheet2
ITUBE_OPTIONS: dict[str, list[str]] = {
    "usage_purpose": ["시험", "분석", "계측", "생산", "교육", "기타"],
    "usage_type": ["외부", "내부", "내부 타부서", "간접지원"],
    "industry": ["소재", "기계로봇", "바이오", "자동차운송", "전기전자", "조선해양", "디자인"],
    "item_by_industry": [
        "세라믹",
        "금속",
        "화학",
        "섬유",
        "공작기계",
        "일반산업기계",
        "건설기계",
        "금형",
        "로봇",
        "바이오_의약",
        "의료기기",
        "자동차_내연기관",
        "항공",
        "미래운송_드론_미래차",
        "전기차",
        "수소차",
        "자율차",
        "전자소자부품_제품",
        "광_레이저",
        "반도체디스플레이",
        "이차전지_에너지",
        "디지털제조",
        "조선",
        "해양",
        "디자인_",
    ],
    "disclosure": ["Y", "N"],
    "equipment_type": ["주장비", "부장비"],
    "include_holidays": ["Y", "N"],
}

ITUBE_COLUMNS_22: list[tuple[str, str]] = [
    ("usage_purpose", "사용목적"),
    ("usage_type", "활용유형"),
    ("org_name", "사용기관 기업명"),
    ("biz_reg_no", "사용기관 사업자등록번호"),
    ("internal_dept", "내부부서명"),
    ("industry", "업종"),
    ("item", "품목"),
    ("sub_item", "세부품목"),
    ("product_name", "제품명"),
    ("sample_count", "시료수/시험수"),
    ("disclosure", "세부지원공개여부"),
    ("detail_content", "세부지원내용"),
    ("equipment_name", "장비명"),
    ("equipment_number", "장비번호"),
    ("equipment_type", "장비구분"),
    ("start_date", "사용시작일"),
    ("end_date", "사용종료일"),
    ("include_holidays", "휴무일자포함"),
    ("usage_hours", "사용시간"),
    ("usage_fee", "사용료"),
    ("purpose_detail", "사용목적"),
    ("remarks", "기타"),
]

BUILTIN_TEMPLATES: list[dict[str, Any]] = [
    {
        "id": "tpl-itube-v1",
        "name": "i-Tube 공식 장비일지 (22컬럼 표준)",
        "description": (
            "산업기술개발장비 공동이용시스템(i-Tube) 엑셀 업로드 표준 템플릿. "
            "활용유형(내부/내부 타부서/외부/간접지원) 조건부 필수 검증, 동년·2개월 이내 기간 검증, "
            "종료 시 사용시간 자동 계산 및 i-Tube 규격 .xlsx 내보내기를 지원합니다."
        ),
        "builtin": True,
        "format": "itube_22",
        "fields": [
            {
                "key": "usage_purpose",
                "label": "사용목적",
                "type": "select",
                "required": True,
                "stage": "pre_start",
                "options": ITUBE_OPTIONS["usage_purpose"],
            },
            {
                "key": "usage_type",
                "label": "활용유형",
                "type": "select",
                "required": True,
                "stage": "pre_start",
                "options": ITUBE_OPTIONS["usage_type"],
            },
            {
                "key": "org_name",
                "label": "사용기관 기업명",
                "type": "text",
                "required": False,
                "stage": "pre_start",
                "hint": "외부/간접지원 시 필수, 내부 시 미입력",
            },
            {
                "key": "biz_reg_no",
                "label": "사용기관 사업자등록번호",
                "type": "digits",
                "required": False,
                "stage": "pre_start",
                "hint": "숫자만 입력 (외부/간접지원 시 필수)",
            },
            {
                "key": "internal_dept",
                "label": "내부부서명",
                "type": "text",
                "required": False,
                "stage": "pre_start",
                "hint": "내부 타부서 시 필수",
            },
            {
                "key": "industry",
                "label": "업종",
                "type": "select",
                "required": False,
                "stage": "pre_start",
                "options": ITUBE_OPTIONS["industry"],
            },
            {
                "key": "item",
                "label": "품목",
                "type": "text",
                "required": False,
                "stage": "pre_start",
            },
            {
                "key": "sub_item",
                "label": "세부품목",
                "type": "text",
                "required": False,
                "stage": "pre_start",
            },
            {
                "key": "product_name",
                "label": "제품명",
                "type": "text",
                "required": False,
                "stage": "pre_start",
            },
            {
                "key": "sample_count",
                "label": "시료수/시험수",
                "type": "number",
                "required": False,
                "stage": "pre_start",
                "default": 1,
            },
            {
                "key": "disclosure",
                "label": "세부지원공개여부",
                "type": "select",
                "required": True,
                "stage": "pre_start",
                "options": ITUBE_OPTIONS["disclosure"],
                "default": "Y",
            },
            {
                "key": "detail_content",
                "label": "세부지원내용",
                "type": "textarea",
                "required": True,
                "stage": "pre_start",
                "placeholder": "· 지원개요:\n· 인증/인정/시험법:\n· 지원내용:",
            },
            {
                "key": "equipment_name",
                "label": "장비명",
                "type": "text",
                "required": False,
                "stage": "auto_node",
            },
            {
                "key": "equipment_number",
                "label": "장비번호",
                "type": "text",
                "required": False,
                "stage": "auto_node",
            },
            {
                "key": "equipment_type",
                "label": "장비구분",
                "type": "select",
                "required": False,
                "stage": "auto_node",
                "options": ITUBE_OPTIONS["equipment_type"],
                "default": "주장비",
            },
            {
                "key": "start_date",
                "label": "사용시작일",
                "type": "date",
                "required": False,
                "stage": "auto_start",
            },
            {
                "key": "end_date",
                "label": "사용종료일",
                "type": "date",
                "required": False,
                "stage": "auto_end",
            },
            {
                "key": "include_holidays",
                "label": "휴무일자포함",
                "type": "select",
                "required": False,
                "stage": "pre_start",
                "options": ITUBE_OPTIONS["include_holidays"],
                "default": "N",
            },
            {
                "key": "usage_hours",
                "label": "사용시간",
                "type": "number",
                "required": False,
                "stage": "auto_end",
            },
            {
                "key": "usage_fee",
                "label": "사용료",
                "type": "number",
                "required": False,
                "stage": "auto_end",
                "default": 0,
            },
            {
                "key": "purpose_detail",
                "label": "사용목적(상세)",
                "type": "text",
                "required": False,
                "stage": "pre_start",
            },
            {
                "key": "remarks",
                "label": "기타",
                "type": "text",
                "required": False,
                "stage": "post_end",
            },
        ],
    },
    {
        "id": "tpl-basic-lab",
        "name": "간편 내부 연구 장비일지 (Basic R&D)",
        "description": "내부 GPU 서버 실험용 경량 일지 템플릿 — 작업 목적, 실험명, 세부 내용만 입력하면 시작/종료일 및 사용시간이 자동 기록됩니다.",
        "builtin": True,
        "format": "generic",
        "fields": [
            {
                "key": "usage_purpose",
                "label": "사용목적",
                "type": "select",
                "required": True,
                "stage": "pre_start",
                "options": ["학습", "추론", "벤치마크", "디버깅", "교육", "기타"],
            },
            {
                "key": "experiment_name",
                "label": "실험 / 과제명",
                "type": "text",
                "required": True,
                "stage": "pre_start",
            },
            {
                "key": "detail_content",
                "label": "세부 작업 내용",
                "type": "textarea",
                "required": True,
                "stage": "pre_start",
            },
            {
                "key": "equipment_name",
                "label": "장비명",
                "type": "text",
                "required": False,
                "stage": "auto_node",
            },
            {
                "key": "start_date",
                "label": "사용시작일",
                "type": "date",
                "required": False,
                "stage": "auto_start",
            },
            {
                "key": "end_date",
                "label": "사용종료일",
                "type": "date",
                "required": False,
                "stage": "auto_end",
            },
            {
                "key": "usage_hours",
                "label": "사용시간",
                "type": "number",
                "required": False,
                "stage": "auto_end",
            },
            {
                "key": "remarks",
                "label": "비고",
                "type": "text",
                "required": False,
                "stage": "post_end",
            },
        ],
    },
]


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _today_ymd() -> str:
    return datetime.now(UTC).date().isoformat()


def normalize_node_tags(raw_tags: list[str] | str | None) -> list[str]:
    """Normalize and validate node tags (lowercase slug list, deduplicated)."""
    if raw_tags is None:
        return []
    items = raw_tags.split(",") if isinstance(raw_tags, str) else list(raw_tags)
    out: list[str] = []
    seen: set[str] = set()
    for t in items:
        s = str(t or "").strip().lower()
        if not s:
            continue
        if not _TAG_RE.match(s):
            raise ValueError(f"Invalid node tag '{t}': must match ^[a-z0-9][a-z0-9._-]{{0,48}}$")
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def _col_letter(idx_zero: int) -> str:
    n = idx_zero + 1
    out = ""
    while n > 0:
        n, rem = divmod(n - 1, 26)
        out = chr(65 + rem) + out
    return out


def build_itube_xlsx_bytes(
    rows: list[dict[str, Any]], *, template: dict[str, Any] | None = None
) -> bytes:
    """Build a valid OOXML .xlsx workbook matching the official 22-column i-Tube upload layout (zero external deps)."""
    if template and template.get("format") != "itube_22":
        cols = [
            (str(f["key"]), str(f.get("label") or f["key"])) for f in (template.get("fields") or [])
        ]
    else:
        cols = list(ITUBE_COLUMNS_22)

    notice = (
        "※ Kube GPU Cloud 자동 생성 장비일지 (i-Tube 업로드 규격)\n"
        "- 4번 행부터 데이터가 입력되어 있으며, 최대 1000건까지 i-Tube에 업로드 가능합니다.\n"
        "- 날짜 형식: YYYY-MM-DD (동년, 2개월 이내), 사업자등록번호/시료수/사용시간/사용료는 숫자 값으로 출력됩니다."
    )

    sheet_rows: list[list[tuple[str, Any]]] = []
    # Row 1: notice banner
    sheet_rows.append([("s", notice)])
    # Row 2: 1..N column index
    sheet_rows.append([("n", i + 1) for i in range(len(cols))])
    # Row 3: Korean headers
    sheet_rows.append([("s", lbl) for _, lbl in cols])
    # Row 4+: data rows (max 1000 per i-Tube rule)
    numeric_keys = {"sample_count", "usage_hours", "usage_fee"}
    for rec in rows[:1000]:
        raw_vals = rec.get("values")
        vals: dict[str, Any] = raw_vals if isinstance(raw_vals, dict) else rec
        row_cells: list[tuple[str, Any]] = []
        for key, _lbl in cols:
            v = vals.get(key)
            if v is None or v == "":
                row_cells.append(("s", ""))
            elif key in numeric_keys:
                try:
                    row_cells.append(("n", float(v)))
                except (TypeError, ValueError):
                    row_cells.append(("s", str(v)))
            else:
                row_cells.append(("s", str(v)))
        sheet_rows.append(row_cells)

    xml_rows: list[str] = []
    for r_idx, cells in enumerate(sheet_rows, start=1):
        cell_xml: list[str] = []
        for c_idx, (ctype, val) in enumerate(cells):
            ref = f"{_col_letter(c_idx)}{r_idx}"
            style = ' s="1"' if r_idx == 3 else ""
            if ctype == "n":
                num_str = str(int(val)) if float(val).is_integer() else f"{float(val):.2f}"
                cell_xml.append(f'<c r="{ref}"{style}><v>{num_str}</v></c>')
            else:
                cell_xml.append(
                    f'<c r="{ref}" t="inlineStr"{style}><is><t>{xml_escape(str(val))}</t></is></c>'
                )
        xml_rows.append(f'<row r="{r_idx}">{"".join(cell_xml)}</row>')

    last_col = _col_letter(max(0, len(cols) - 1))
    sheet1_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"<sheetData>{''.join(xml_rows)}</sheetData>"
        f'<mergeCells count="1"><mergeCell ref="A1:{last_col}1"/></mergeCells>'
        "</worksheet>"
    )
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
        '<fills count="3"><fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFFFFF00"/><bgColor indexed="64"/></patternFill></fill></fills>'
        '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="2">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>'
        "</cellXfs></styleSheet>"
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets>'
        "</workbook>"
    )
    wb_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        "</Relationships>"
    )
    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        "</Types>"
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", root_rels_xml)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels_xml)
        zf.writestr("xl/styles.xml", styles_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet1_xml)
    return buf.getvalue()


class NodeGovernanceAndLogManager:
    """Manages per-node custom tags, equipment metadata, log templates & 2-phase equipment logs."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    @staticmethod
    def _nkey(tenant_id: str, cluster_id: str, node_name: str) -> str:
        cid = (cluster_id or "in-cluster-local").strip() or "in-cluster-local"
        return f"{tenant_id}::{cid}::{node_name.strip()}"

    # --- Node Tags & Equipment Policy ---

    def set_node_governance(
        self,
        *,
        tenant_id: str,
        cluster_id: str,
        node_name: str,
        tags: list[str] | str | None = None,
        equipment_name: str | None = None,
        equipment_number: str | None = None,
        equipment_type: str | None = None,
        require_equipment_log: bool | None = None,
        log_template_id: str | None = None,
        notes: str | None = None,
        sync_k8s_labels: bool = False,
        cluster_registry=None,
    ) -> dict[str, Any]:
        cid = (cluster_id or "in-cluster-local").strip() or "in-cluster-local"
        nname = (node_name or "").strip()
        if not nname:
            raise ValueError("node_name is required")
        clean_tags = normalize_node_tags(tags) if tags is not None else None
        if log_template_id:
            if self.get_template(tenant_id, log_template_id) is None:
                raise ValueError(f"Unknown equipment log template '{log_template_id}'")
        if equipment_type is not None and equipment_type not in {"", "주장비", "부장비"}:
            raise ValueError("equipment_type must be '주장비' or '부장비'")

        key = self._nkey(tenant_id, cid, nname)
        now = _now_iso()
        with self._lock:
            prev = self._store.get(_NS_NODE_GOV, key) or {}
            rec: dict[str, Any] = {
                "tenant_id": tenant_id,
                "cluster_id": cid,
                "node_name": nname,
                "tags": clean_tags if clean_tags is not None else list(prev.get("tags") or []),
                "equipment_name": (
                    equipment_name.strip()
                    if equipment_name is not None
                    else str(prev.get("equipment_name") or nname)
                ),
                "equipment_number": (
                    equipment_number.strip()
                    if equipment_number is not None
                    else str(prev.get("equipment_number") or "")
                ),
                "equipment_type": (
                    equipment_type
                    if equipment_type is not None
                    else str(prev.get("equipment_type") or "주장비")
                )
                or "주장비",
                "require_equipment_log": (
                    bool(require_equipment_log)
                    if require_equipment_log is not None
                    else bool(prev.get("require_equipment_log", False))
                ),
                "log_template_id": (
                    (log_template_id.strip() or None)
                    if log_template_id is not None
                    else prev.get("log_template_id")
                ),
                "notes": notes.strip() if notes is not None else str(prev.get("notes") or ""),
                "updated_at": now,
            }
            if rec["require_equipment_log"] and not rec["log_template_id"]:
                rec["log_template_id"] = "tpl-itube-v1"
            self._store.put(_NS_NODE_GOV, key, rec, tenant_id=tenant_id)

        k8s_synced = False
        if (
            sync_k8s_labels
            and cluster_registry is not None
            and hasattr(cluster_registry, "k8s_request")
        ):
            lbl_patch: dict[str, str | None] = {
                f"gpu-platform.io/tag-{t}": "true" for t in rec["tags"]
            }
            if rec["equipment_number"]:
                lbl_patch["gpu-platform.io/equipment-no"] = re.sub(
                    r"[^A-Za-z0-9._-]", "-", rec["equipment_number"]
                )[:63]
            if lbl_patch:
                sc, _ = cluster_registry.k8s_request(
                    tenant_id,
                    cid,
                    "PATCH",
                    f"/api/v1/nodes/{nname}",
                    {"metadata": {"labels": lbl_patch}},
                )
                k8s_synced = sc in (200, 201)
        return {**rec, "k8s_labels_synced": k8s_synced}

    def get_node_governance(
        self, tenant_id: str, cluster_id: str, node_name: str
    ) -> dict[str, Any] | None:
        cid = (cluster_id or "in-cluster-local").strip() or "in-cluster-local"
        rec = self._store.get(_NS_NODE_GOV, self._nkey(tenant_id, cid, node_name))
        if rec is None:
            # Fallback match by node_name if cluster_id alias differs
            for row in self._store.list(_NS_NODE_GOV, tenant_id=tenant_id):
                if row.get("node_name") == node_name:
                    return dict(row)
            return None
        return dict(rec)

    def list_node_governance(
        self, tenant_id: str, *, cluster_id: str | None = None
    ) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_NODE_GOV, tenant_id=tenant_id)
        if cluster_id:
            cid = cluster_id.strip()
            rows = [r for r in rows if str(r.get("cluster_id") or "") == cid]
        rows.sort(key=lambda r: (str(r.get("cluster_id") or ""), str(r.get("node_name") or "")))
        return rows

    def matching_nodes_for_tags(
        self, tenant_id: str, required_tags: list[str], *, cluster_id: str | None = None
    ) -> set[str]:
        req = set(normalize_node_tags(required_tags))
        if not req:
            return set()
        matched: set[str] = set()
        for r in self.list_node_governance(tenant_id, cluster_id=cluster_id):
            ntags = set(r.get("tags") or [])
            if req.issubset(ntags):
                matched.add(str(r.get("node_name") or ""))
        return matched

    def all_distinct_tags(self, tenant_id: str, *, cluster_id: str | None = None) -> list[str]:
        tags: set[str] = set()
        for r in self.list_node_governance(tenant_id, cluster_id=cluster_id):
            for t in r.get("tags") or []:
                tags.add(str(t))
        return sorted(tags)

    def resolve_required_log_policy(
        self,
        *,
        tenant_id: str,
        cluster_id: str | None = None,
        node_name: str | None = None,
        required_node_tags: list[str] | None = None,
    ) -> dict[str, Any] | None:
        """Determine if the target node or tag-selected nodes require an equipment log & which template."""
        if node_name:
            rec = self.get_node_governance(tenant_id, cluster_id or "in-cluster-local", node_name)
            if rec and rec.get("require_equipment_log"):
                return rec
        if required_node_tags:
            req = set(normalize_node_tags(required_node_tags))
            for r in self.list_node_governance(tenant_id, cluster_id=cluster_id):
                if req.issubset(set(r.get("tags") or [])) and r.get("require_equipment_log"):
                    return r
        # If targeting a cluster where ALL registered nodes require a log, enforce on cluster submit
        if cluster_id:
            rows = self.list_node_governance(tenant_id, cluster_id=cluster_id)
            req_rows = [r for r in rows if r.get("require_equipment_log")]
            if rows and len(req_rows) == len(rows):
                return req_rows[0]
        return None

    # --- Equipment Log Templates ---

    def list_templates(self, tenant_id: str) -> list[dict[str, Any]]:
        custom = self._store.list(_NS_LOG_TEMPLATES, tenant_id=tenant_id)
        by_id: dict[str, dict[str, Any]] = {t["id"]: dict(t) for t in BUILTIN_TEMPLATES}
        for c in custom:
            by_id[str(c["id"])] = dict(c)
        return list(by_id.values())

    def get_template(self, tenant_id: str, template_id: str) -> dict[str, Any] | None:
        for t in BUILTIN_TEMPLATES:
            if t["id"] == template_id:
                return dict(t)
        rec = self._store.get(_NS_LOG_TEMPLATES, f"{tenant_id}::{template_id}")
        return dict(rec) if rec else None

    def create_template(
        self,
        *,
        tenant_id: str,
        name: str,
        description: str = "",
        fields: list[dict[str, Any]],
        template_id: str | None = None,
    ) -> dict[str, Any]:
        clean_name = (name or "").strip()
        if not clean_name:
            raise ValueError("Template name is required")
        if not fields or not isinstance(fields, list):
            raise ValueError("At least one field definition is required")
        clean_fields: list[dict[str, Any]] = []
        for f in fields:
            k = str(f.get("key") or "").strip()
            if not k:
                raise ValueError("Each template field must have a non-empty 'key'")
            clean_fields.append(
                {
                    "key": k,
                    "label": str(f.get("label") or k),
                    "type": str(f.get("type") or "text"),
                    "required": bool(f.get("required", False)),
                    "stage": str(f.get("stage") or "pre_start"),
                    "options": list(f.get("options") or []),
                }
            )
        tid = (template_id or f"tpl-{uuid4().hex[:8]}").strip().lower()
        if tid in {t["id"] for t in BUILTIN_TEMPLATES}:
            raise ValueError("Cannot overwrite built-in template id")
        rec = {
            "id": tid,
            "tenant_id": tenant_id,
            "name": clean_name,
            "description": description.strip(),
            "builtin": False,
            "format": "custom",
            "fields": clean_fields,
            "created_at": _now_iso(),
        }
        with self._lock:
            self._store.put(_NS_LOG_TEMPLATES, f"{tenant_id}::{tid}", rec, tenant_id=tenant_id)
        return rec

    # --- Equipment Log Validation & 2-Phase Lifecycle ---

    def validate_log_values(
        self,
        *,
        template: dict[str, Any],
        values: dict[str, Any],
        stage: str = "pre_start",
    ) -> list[str]:
        """Validate equipment log payload against template rules (including official i-Tube rules)."""
        errors: list[str] = []
        vals = values or {}
        for f in template.get("fields") or []:
            k = str(f["key"])
            f_stage = str(f.get("stage") or "pre_start")
            v = vals.get(k)
            is_empty = v is None or str(v).strip() == ""
            if f.get("required") and (stage == "final" or f_stage == "pre_start") and is_empty:
                errors.append(f"'{f.get('label', k)}' ({k}) is required")
                continue
            if not is_empty:
                opts = f.get("options") or []
                if opts and str(v) not in opts:
                    errors.append(f"'{f.get('label', k)}' ({k}) must be one of {opts}")
                if f.get("type") == "digits" and not re.fullmatch(r"\d+", str(v).strip()):
                    errors.append(f"'{f.get('label', k)}' ({k}) must contain digits only")
                if f.get("type") == "number":
                    try:
                        float(str(v))
                    except (TypeError, ValueError):
                        errors.append(f"'{f.get('label', k)}' ({k}) must be numeric")
                if f.get("type") == "date" and not _DATE_RE.match(str(v).strip()):
                    errors.append(f"'{f.get('label', k)}' ({k}) must follow YYYY-MM-DD format")

        # Official i-Tube cross-field rules (Sheet1 Row 1 instructions #2, #3, #7, #8)
        if template.get("format") == "itube_22":
            utype = str(vals.get("usage_type") or "").strip()
            org_name = str(vals.get("org_name") or "").strip()
            biz_no = str(vals.get("biz_reg_no") or "").strip()
            dept = str(vals.get("internal_dept") or "").strip()
            if utype == "내부":
                if org_name or biz_no or dept:
                    errors.append(
                        "활용유형 '내부' 선택 시 기업명/사업자등록번호/내부부서명은 비워두어야 합니다 (i-Tube 규칙 #3)"
                    )
            elif utype == "내부 타부서":
                if not dept:
                    errors.append(
                        "활용유형 '내부 타부서' 선택 시 '내부부서명' (internal_dept)은 필수입니다 (i-Tube 규칙 #3)"
                    )
            elif utype in {"외부", "간접지원"}:
                if not org_name:
                    errors.append(
                        f"활용유형 '{utype}' 선택 시 '사용기관 기업명' (org_name)은 필수입니다 (i-Tube 규칙 #3)"
                    )
                if not biz_no or not re.fullmatch(r"\d+", biz_no):
                    errors.append(
                        f"활용유형 '{utype}' 선택 시 '사용기관 사업자등록번호' (biz_reg_no)는 숫자만 필수 입력입니다 (i-Tube 규칙 #2, #3)"
                    )

            sd = str(vals.get("start_date") or "").strip()
            ed = str(vals.get("end_date") or "").strip()
            if sd and ed and _DATE_RE.match(sd) and _DATE_RE.match(ed):
                d1 = date.fromisoformat(sd)
                d2 = date.fromisoformat(ed)
                if d2 < d1:
                    errors.append("사용종료일(end_date)은 사용시작일(start_date) 이후여야 합니다")
                if d1.year != d2.year:
                    errors.append(
                        "사용시작일과 사용종료일은 동일 연도(동년)여야 합니다 (i-Tube 규칙 #7)"
                    )
                if (d2 - d1).days > 62:
                    errors.append(
                        "사용시작일과 사용종료일 기간은 최대 2개월(62일) 이내여야 합니다 (i-Tube 규칙 #8)"
                    )
        return errors

    def build_missing_log_error(
        self, policy_node: dict[str, Any], template: dict[str, Any], errors: list[str]
    ) -> dict[str, Any]:
        return {
            "code": "EquipmentLogRequired",
            "status_code": 422,
            "node_name": policy_node.get("node_name"),
            "cluster_id": policy_node.get("cluster_id"),
            "template_id": template["id"],
            "template_name": template["name"],
            "validation_errors": errors,
            "required_fields": [
                {
                    "key": f["key"],
                    "label": f["label"],
                    "type": f["type"],
                    "options": f.get("options") or [],
                    "hint": f.get("hint") or "",
                }
                for f in (template.get("fields") or [])
                if f.get("stage") == "pre_start" and f.get("required")
            ],
            "message": (
                f"Equipment '{policy_node.get('equipment_name') or policy_node.get('node_name')}' requires "
                f"an equipment usage log using template '{template['id']}' ({template['name']}). "
                + (
                    "; ".join(errors)
                    if errors
                    else "Provide `equipment_log` object with required fields."
                )
            ),
        }

    # --- User Default Equipment Log Profile (Zero-Friction Auto-Merge) ---

    def get_user_log_defaults(self, tenant_id: str, owner: str) -> dict[str, Any]:
        uname = str(owner or "").removeprefix("user:").strip()
        rec = self._store.get(_NS_LOG_DEFAULTS, f"{tenant_id}::{uname}")
        if rec is None:
            return {
                "owner": uname,
                "template_id": "tpl-itube-v1",
                "auto_fill_summary": False,
                "grant_code": "",
                "default_grant_code": "",
                "values": {},
            }
        out = dict(rec)
        out.setdefault("default_grant_code", out.get("grant_code", ""))
        return out

    def set_user_log_defaults(
        self,
        *,
        tenant_id: str,
        owner: str,
        template_id: str = "tpl-itube-v1",
        values: dict[str, Any] | None = None,
        grant_code: str = "",
        auto_fill_summary: bool = False,
    ) -> dict[str, Any]:
        uname = str(owner or "").removeprefix("user:").strip()
        gc = (grant_code or "").strip()
        rec = {
            "tenant_id": tenant_id,
            "owner": uname,
            "template_id": (template_id or "tpl-itube-v1").strip(),
            "grant_code": gc,
            "default_grant_code": gc,
            "auto_fill_summary": bool(auto_fill_summary),
            "values": dict(values or {}),
            "updated_at": _now_iso(),
        }
        with self._lock:
            self._store.put(_NS_LOG_DEFAULTS, f"{tenant_id}::{uname}", rec, tenant_id=tenant_id)
        return rec

    def merge_with_user_defaults(
        self,
        *,
        tenant_id: str,
        owner: str,
        incoming: dict[str, Any] | None,
        fallback_summary: str = "",
    ) -> dict[str, Any] | None:
        """Merge caller's saved default equipment log profile with per-job overrides."""
        defaults = self.get_user_log_defaults(tenant_id, owner)
        base_vals = dict(defaults.get("values") or {})
        inc_vals = dict(incoming or {})
        if not base_vals and not inc_vals:
            return None
        merged = {**base_vals, **{k: v for k, v in inc_vals.items() if v is not None and v != ""}}
        if (
            not merged.get("detail_content")
            and defaults.get("auto_fill_summary")
            and fallback_summary
        ):
            merged["detail_content"] = (
                f"· 지원개요: {fallback_summary}\n· 지원내용: Kube GPU Cloud 자동 실행 작업"
            )
        if defaults.get("grant_code") and not merged.get("grant_code"):
            merged["grant_code"] = defaults["grant_code"]
        return merged

    def create_log(
        self,
        *,
        tenant_id: str,
        owner: str,
        template_id: str,
        values: dict[str, Any],
        cluster_id: str = "in-cluster-local",
        node_name: str = "",
        job_id: str | None = None,
        allocation_id: str | None = None,
        workspace_id: str | None = None,
        grant_code: str | None = None,
        status: str = "InProgress",
        strict: bool = True,
    ) -> dict[str, Any]:
        tpl = self.get_template(tenant_id, template_id or "tpl-itube-v1")
        if tpl is None:
            raise ValueError(f"Unknown template '{template_id}'")

        merged = dict(values or {})
        # Apply template defaults
        for f in tpl.get("fields") or []:
            if "default" in f and (merged.get(f["key"]) is None or merged.get(f["key"]) == ""):
                merged[f["key"]] = f["default"]

        # Auto-fill equipment info from node governance profile if available
        node_gov = self.get_node_governance(tenant_id, cluster_id, node_name) if node_name else None
        if node_gov:
            merged.setdefault("equipment_name", node_gov.get("equipment_name") or node_name)
            if node_gov.get("equipment_number") and not merged.get("equipment_number"):
                merged["equipment_number"] = node_gov["equipment_number"]
            if node_gov.get("equipment_type") and not merged.get("equipment_type"):
                merged["equipment_type"] = node_gov["equipment_type"]
        elif node_name and not merged.get("equipment_name"):
            merged["equipment_name"] = node_name

        if not merged.get("start_date"):
            merged["start_date"] = _today_ymd()

        stage = "final" if status == "Completed" else "pre_start"
        if strict:
            errs = self.validate_log_values(template=tpl, values=merged, stage=stage)
            if errs:
                raise ValueError("; ".join(errs))

        now = _now_iso()
        if status == "Completed":
            if not merged.get("end_date"):
                merged["end_date"] = _today_ymd()
            if merged.get("usage_hours") is None or merged.get("usage_hours") == "":
                merged["usage_hours"] = 1.0

        log_id = f"elog_{uuid4().hex[:10]}"
        rec: dict[str, Any] = {
            "id": log_id,
            "tenant_id": tenant_id,
            "owner": owner,
            "template_id": tpl["id"],
            "template_name": tpl["name"],
            "cluster_id": cluster_id or "in-cluster-local",
            "node_name": node_name,
            "job_id": job_id,
            "allocation_id": allocation_id,
            "workspace_id": workspace_id,
            "grant_code": (grant_code or str(merged.get("grant_code") or "")).strip() or None,
            "status": status,
            "started_at": now,
            "ended_at": now if status == "Completed" else None,
            "values": merged,
            "created_at": now,
            "updated_at": now,
        }
        with self._lock:
            self._store.put(_NS_EQUIP_LOGS, log_id, rec, tenant_id=tenant_id)
        return rec

    def finalize_log(
        self,
        *,
        tenant_id: str,
        log_id: str,
        updates: dict[str, Any] | None = None,
        ended_at: str | None = None,
    ) -> dict[str, Any] | None:
        """Auto-fill end_date & exact elapsed usage_hours and mark log Completed."""
        with self._lock:
            rec = self._store.get(_NS_EQUIP_LOGS, log_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                return None
            rec = dict(rec)
            vals = dict(rec.get("values") or {})
            if updates:
                for k, v in updates.items():
                    if v is not None:
                        vals[k] = v

            end_iso = ended_at or _now_iso()
            end_dt = datetime.fromisoformat(end_iso.replace("Z", "+00:00"))
            start_iso = str(rec.get("started_at") or rec.get("created_at") or end_iso)
            try:
                start_dt = datetime.fromisoformat(start_iso.replace("Z", "+00:00"))
            except ValueError:
                start_dt = end_dt

            elapsed_h = max(0.1, round((end_dt - start_dt).total_seconds() / 3600.0, 2))
            vals["end_date"] = str(vals.get("end_date") or end_dt.date().isoformat())
            if (
                updates is None
                or "usage_hours" not in updates
                or updates.get("usage_hours") is None
            ):
                vals["usage_hours"] = elapsed_h

            tpl = self.get_template(tenant_id, str(rec.get("template_id") or "tpl-itube-v1"))
            if tpl is not None:
                errs = self.validate_log_values(template=tpl, values=vals, stage="final")
                if errs:
                    raise ValueError("; ".join(errs))

            rec["values"] = vals
            rec["ended_at"] = end_iso
            rec["status"] = "Completed"
            rec["updated_at"] = _now_iso()
            self._store.put(_NS_EQUIP_LOGS, log_id, rec, tenant_id=tenant_id)
            return rec

    def auto_finalize_by_ref(
        self,
        *,
        tenant_id: str,
        job_id: str | None = None,
        allocation_id: str | None = None,
        workspace_id: str | None = None,
    ) -> int:
        """Automatically close any InProgress equipment logs linked to a completed job/alloc/workspace."""
        closed = 0
        for row in self._store.list(_NS_EQUIP_LOGS, tenant_id=tenant_id):
            if row.get("status") != "InProgress":
                continue
            hit = (
                (job_id and row.get("job_id") == job_id)
                or (allocation_id and row.get("allocation_id") == allocation_id)
                or (workspace_id and row.get("workspace_id") == workspace_id)
            )
            if hit:
                try:
                    self.finalize_log(tenant_id=tenant_id, log_id=str(row["id"]))
                    closed += 1
                except Exception:
                    pass
        return closed

    def list_logs(
        self,
        tenant_id: str,
        *,
        owner: str | None = None,
        cluster_id: str | None = None,
        node_name: str | None = None,
        template_id: str | None = None,
        grant_code: str | None = None,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_EQUIP_LOGS, tenant_id=tenant_id)
        if owner:
            clean_o = owner.removeprefix("user:")
            aliases = {owner, clean_o, f"user:{clean_o}"}
            rows = [r for r in rows if str(r.get("owner") or "") in aliases]
        if cluster_id:
            rows = [r for r in rows if str(r.get("cluster_id") or "") == cluster_id]
        if node_name:
            rows = [r for r in rows if str(r.get("node_name") or "") == node_name]
        if template_id:
            rows = [r for r in rows if str(r.get("template_id") or "") == template_id]
        if grant_code:
            rows = [r for r in rows if str(r.get("grant_code") or "") == grant_code]
        if status:
            rows = [r for r in rows if str(r.get("status") or "") == status]
        rows.sort(key=lambda r: str(r.get("created_at") or ""), reverse=True)
        return rows

    def get_log(self, tenant_id: str, log_id: str) -> dict[str, Any] | None:
        rec = self._store.get(_NS_EQUIP_LOGS, log_id)
        if rec is None or rec.get("tenant_id") != tenant_id:
            return None
        return dict(rec)


def register_node_governance_and_logs_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
) -> NodeGovernanceAndLogManager:
    mgr = NodeGovernanceAndLogManager(state_store=state_store)
    app.state.node_governance_manager = mgr

    @app.get("/api/v1/nodes/tags", include_in_schema=False)
    def list_nodes_tags_route(
        cluster_id: str | None = Query(default=None),
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        items = mgr.list_node_governance(tid, cluster_id=cluster_id)
        return JSONResponse(
            {
                "items": items,
                "distinct_tags": mgr.all_distinct_tags(tid, cluster_id=cluster_id),
                "count": len(items),
            }
        )

    @app.put("/api/v1/clusters/{cluster_id}/nodes/{node_name}/governance", include_in_schema=False)
    async def upsert_node_governance_route(
        cluster_id: str,
        node_name: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            body = await request.json()
            rec = mgr.set_node_governance(
                tenant_id=tid,
                cluster_id=cluster_id,
                node_name=node_name,
                tags=body.get("tags") if "tags" in body else None,
                equipment_name=body.get("equipment_name") if "equipment_name" in body else None,
                equipment_number=body.get("equipment_number")
                if "equipment_number" in body
                else None,
                equipment_type=body.get("equipment_type") if "equipment_type" in body else None,
                require_equipment_log=body.get("require_equipment_log")
                if "require_equipment_log" in body
                else None,
                log_template_id=body.get("log_template_id") if "log_template_id" in body else None,
                notes=body.get("notes") if "notes" in body else None,
                sync_k8s_labels=bool(body.get("sync_k8s_labels", False)),
                cluster_registry=getattr(app.state, "cluster_registry", None),
            )
            return JSONResponse(rec)
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/equipment-logs/templates", include_in_schema=False)
    def list_equipment_log_templates_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        items = mgr.list_templates(tid)
        return JSONResponse({"items": items, "count": len(items), "itube_options": ITUBE_OPTIONS})

    @app.post("/api/v1/equipment-logs/templates", include_in_schema=False)
    async def create_equipment_log_template_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            body = await request.json()
            rec = mgr.create_template(
                tenant_id=tid,
                name=str(body.get("name") or ""),
                description=str(body.get("description") or ""),
                fields=list(body.get("fields") or []),
                template_id=body.get("id"),
            )
            return JSONResponse(rec, status_code=201)
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/equipment-logs/defaults", include_in_schema=False)
    def get_equipment_log_defaults_route(authorization: str | None = Header(default=None)):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return JSONResponse(mgr.get_user_log_defaults(tid, owner))

    @app.put("/api/v1/equipment-logs/defaults", include_in_schema=False)
    async def set_equipment_log_defaults_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        body = await request.json()
        rec = mgr.set_user_log_defaults(
            tenant_id=tid,
            owner=owner,
            template_id=str(
                body.get("template_id") or body.get("default_template_id") or "tpl-itube-v1"
            ),
            values=dict(body.get("values") or {}),
            grant_code=str(body.get("grant_code") or body.get("default_grant_code") or ""),
            auto_fill_summary=bool(body.get("auto_fill_summary", False)),
        )
        return JSONResponse(rec)

    @app.get("/api/v1/equipment-logs", include_in_schema=False)
    def list_equipment_logs_route(
        cluster_id: str | None = Query(default=None),
        node_name: str | None = Query(default=None),
        template_id: str | None = Query(default=None),
        status: str | None = Query(default=None),
        scope: str = Query(default="me"),
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        eff = (
            gr_mgr.resolve_effective(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=getattr(app.state, "user_account_manager", None),
            )
            if gr_mgr is not None
            else {"is_admin": True}
        )
        is_admin = bool(eff.get("is_admin"))
        owner_filter = None if (is_admin and scope == "all") else owner
        items = mgr.list_logs(
            tid,
            owner=owner_filter,
            cluster_id=cluster_id,
            node_name=node_name,
            template_id=template_id,
            status=status,
        )
        return JSONResponse({"items": items, "count": len(items), "is_admin": is_admin})

    @app.post("/api/v1/equipment-logs", include_in_schema=False)
    async def create_equipment_log_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            body = await request.json()
            rec = mgr.create_log(
                tenant_id=tid,
                owner=owner,
                template_id=str(body.get("template_id") or "tpl-itube-v1"),
                values=dict(body.get("values") or body),
                cluster_id=str(body.get("cluster_id") or "in-cluster-local"),
                node_name=str(body.get("node_name") or ""),
                job_id=body.get("job_id"),
                allocation_id=body.get("allocation_id"),
                workspace_id=body.get("workspace_id"),
                status=str(body.get("status") or "Completed"),
                strict=True,
            )
            return JSONResponse(rec, status_code=201)
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "EquipmentLogValidationError", "message": str(exc)}},
                status_code=422,
            )

    @app.post("/api/v1/equipment-logs/{log_id}/finalize", include_in_schema=False)
    async def finalize_equipment_log_route(
        log_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        existing = mgr.get_log(tid, log_id)
        if existing is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Equipment log not found"}},
                status_code=404,
            )
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        eff = (
            gr_mgr.resolve_effective(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=getattr(app.state, "user_account_manager", None),
            )
            if gr_mgr is not None
            else {"is_admin": True}
        )
        if not eff.get("is_admin") and str(existing.get("owner") or "").removeprefix(
            "user:"
        ) != owner.removeprefix("user:"):
            return JSONResponse(
                {
                    "error": {
                        "code": "Forbidden",
                        "message": "Only owner or admin can finalize this log",
                    }
                },
                status_code=403,
            )
        try:
            body = await request.json() if (await request.body()) else {}
            rec = mgr.finalize_log(
                tenant_id=tid,
                log_id=log_id,
                updates=dict(body.get("values") or body) if isinstance(body, dict) else None,
                ended_at=body.get("ended_at") if isinstance(body, dict) else None,
            )
            return JSONResponse(rec)
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "EquipmentLogValidationError", "message": str(exc)}},
                status_code=422,
            )

    @app.get("/api/v1/equipment-logs/export", include_in_schema=False)
    def export_equipment_logs_route(
        template_id: str = Query(default="tpl-itube-v1"),
        fmt: str = Query(default="xlsx"),
        scope: str = Query(default="all"),
        cluster_id: str | None = Query(default=None),
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        eff = (
            gr_mgr.resolve_effective(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=getattr(app.state, "user_account_manager", None),
            )
            if gr_mgr is not None
            else {"is_admin": True}
        )
        owner_filter = None if (bool(eff.get("is_admin")) and scope == "all") else owner
        rows = mgr.list_logs(
            tid, owner=owner_filter, cluster_id=cluster_id, template_id=template_id
        )
        tpl = mgr.get_template(tid, template_id)
        if fmt.strip().lower() == "csv":
            cols = (
                [
                    (str(f["key"]), str(f.get("label") or f["key"]))
                    for f in (tpl.get("fields") or [])
                ]
                if (tpl and tpl.get("format") != "itube_22")
                else list(ITUBE_COLUMNS_22)
            )
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow([lbl for _, lbl in cols])
            for r in rows[:1000]:
                vals = r.get("values") or {}
                w.writerow([vals.get(k, "") for k, _ in cols])
            return Response(
                content=buf.getvalue().encode("utf-8-sig"),
                media_type="text/csv; charset=utf-8",
                headers={
                    "Content-Disposition": f'attachment; filename="equipment-logs-{template_id}.csv"'
                },
            )
        xlsx_bytes = build_itube_xlsx_bytes(rows, template=tpl)
        return Response(
            content=xlsx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="itube-equipment-logs-{template_id}.xlsx"'
            },
        )

    return mgr
