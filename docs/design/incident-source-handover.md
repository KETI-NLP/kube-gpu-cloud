# 사고 복구 source 세대 전환과 driver 입력 연결

2026-11-04 · 기반 `8ce0c8d5` · v0.829 후속 / schema067 유지.
[유지보수 원문](incident-maintenance-history.md) · [driver 검증](incident-driver-probe.md) ·
[실제 admission 관측](incident-admission-observation.md).

최신 [실제 전환·현재 진단](incident-source-transition-current-probe.md)에서 원래 source4개를 공식9→10으로
전환하고 구 자격401·불변9/10세대와 원래 After2 중앙 보존/current를 대조했다.
현재 `source_handover_ready=true`·입력2개지만 적격 driver receipt와 `readmission_cut`은 아직 없다.
별도 실제 CUDA 성공을 이 누락을 메우는 서명 journal로 취급하지 않는다.

사고 유지보수 전후의 allocation·release source를 불변 등록 이력과 현재 등록 행으로 대조한다.
단순한 boot 값 수정은 source 세대 교체로 취급하지 않는다.
원래 source 자격의 교체·철회와 현재 키의 driver 기록을 같은 실행에 연결한 입력은
최종 사고 처리에서 다시 사용할 수 있지만, 그 자체가 native fence·GPU 반환·회계 승인은 아니다.

## 불변 등록 이력과 현재 자격

원래 유지보수 receipt의 `target.registered_device_scope`를 사전 기준으로 사용한다.
새로운 baseline이나 다른 장치를 채택하지 않는다. rank·node UID·장치 UUID 집합을 유지하고,
사전 boot와 현재 boot가 다른지 확인한다. 같은 유지보수 After와 현재 driver 입력의 결속은
기존 서명 검증 경로를 그대로 따른다.

각 source의 원래·현재 등록을 기존 `*_authority_registrations`에서 source ID/epoch/revision으로 조회하고,
등록 body의 SHA·scope·장치를 해당 사전·현재 pin과 대조한다.
현재 `*_authority_sources` 행도 같은 epoch/revision/body SHA여야 하며 tenant/project custody와 비철회 상태를 확인한다.
등록 이력이 없는 body 편집이나 등록 이력과 다른 현재 행은 준비 상태로 승격하지 않는다.

같은 source ID를 사용하면 기존 공식 등록 계약에 따라 epoch·공개키를 교체하고 revision을 증가시켜야 한다.
새 source ID를 사용하면 원래 ID의 철회 상태를 확인한다. 이름만 바꾼 source나 여전히 유효한 원래 자격은
교체로 인정하지 않는다. allocation·release 두 종류를 모두 대조하며 한쪽만 준비된 결과를 반환하지 않는다.
원래 source에 기발행된 host 명령의 실행 차단은 이 중앙 자격 판정과 별개다.

조회는 기존 source 등록의 공유 advisory lock과 tenant/project 조건의 행 SHARE lock을 사용한다.
등록 phantom과 회전·철회 경쟁을 막는 기존 순서를 유지하며 token hash는 SELECT하거나 출력하지 않는다.
새 source 저장소·변경 API·회계기·migration은 추가하지 않았다.

## 기존 API와 CLI의 응답 확장

기존 `GET /api/v1/user-serving-deployments/{deployment_id}/incident/driver-probe`와
`gpuctl serving incident-driver-probe`를 그대로 사용한다.
새 POST body나 native journal 형식 변경 없이 다음 조회 결과를 추가했다.

- 각 `inputs` 노드의 `source_handover`는 사전/현재 pin과 `SupersededEpoch` 또는 `RevokedSource` 판정을 담는다.
- `source_handover_ready`는 모든 노드의 source 전환이 대조됐다는 뜻이다. driver 기록이 없더라도 true일 수 있다.
- `readmission_cut`은 현재 source 전환과 보존된 driver 기록이 함께 대조될 때만 생성한다.

`readmission_cut`은 현재 계획 SHA·유지보수 SHA·probe receipt SHA와 노드별 source 전환 SHA·
driver head·host SHA·현재 boot를 고정한다. 기존 verifier로 서명을 다시 확인한다.
`source_and_driver_cut_ready=true` 외에 `current_native_fence_verified`와 기존 8개 권한은 모두 false다.
호출자가 전달한 이 JSON을 최종 권한으로 사용하지 않고, 후속 처리자는 현재 DB 잠금 안에서 다시 계산해야 한다.

source 전환이 불완전해도 진단용 자체 driver probe를 막지는 않는다.
기존 원문을 읽거나 유지보수 문제를 진단하는 기능에 불필요한 승인 조건을 추가하지 않는다.
source 철회·계획 변경 뒤에는 준비 flag/cut을 제거하되 기존 probe receipt와 서명 원문은 역사로 보존한다.
메타데이터의 독립 검토 역시 중앙 사고 정산이나 GPU 재배정 권한을 만들지 않는다.

## 시험 범위

새 `/tmp` PostgreSQL에서 공식 API의 ASGI TestClient 등록·회전·철회와 기존 인증 저장소의 이전 token hash 거절을 연결한다.
원래 서명 유지보수 journal → 양 종류 source 전환 → 현재 키의 driver journal 보존 → 독립 검토 →
현재 source 철회 뒤 cut 제거를 같은 실행 ID로 검증한다. 재시작 재계산·실제 NOWAIT 행 잠금과
불변 등록 이력의 UPDATE/DELETE 거절도 확인한다.
host 전환과 CUDA는 명시적 TEST 포트이며 실제 GPU 수용이나 클러스터 권한으로 계산하지 않는다.
예전 합성 boot 편집 시험도 진단 입력은 유지하되 `source_handover_ready=false`임을 검증한다.

고정 관련 회귀와 보존 결과는 [검증 자료](../evidence/incident-source-handover-2026-11-04.json)에 기록한다.
관련 7개 전체 파일 **184수집·실행·통과**, 신규 25건이며 실패·오류·skip·중복은 0이다.
세 묶음의 66/77/41건과 정확 수집/JUnit ID·전후 2,310개 source SHA를 대조했다.
Ruff/format 4파일·mypy 3파일을 통과했고 전체 **35,357건은 수집만** 했다.
예비 19통과/3 fixture 오류·보정 22/24통과·통합 1통과는 최종 수에 더하지 않는다.
첫 fixture 오류는 sandbox의 Unix socket 제한이었으며 권한을 갖춘 새 `/tmp` fixture로 시험했다.
SQL001..067/uv.lock·원본11/동결45·원래92 SHA쌍과 직전 실제 admission 증거를 보존했다.
보존35DB는 시작·migrate하지 않았고 종료 후 잔여 임시 PostgreSQL은 0이다.
실제 cluster 조회·source 회전·host/GPU/DB 회계 변경 없이 독립적인 로컬 연결을 구현했다.

## 다음 필수 연결

원래 host의 구세대 명령 실행 차단과 현재 admission·유지보수·driver의 장치 재수용을 실제로 결합한다.
이번 현재 입력 cut을 독립 최종 심사와 기존 중앙 운영 부담·hold/quota/호출 slot의 원자 사고 처리에 연결하고,
정상 정산과 다른 사고 종결 projection을 완성한다. 현재 source 자격 교체만으로 과거 실행 종료를 대신하지 않는다.
필요한 공급·내구 key·보존 DB/원문 복구 준비를 묶어 같은 GPU에서 적용한 뒤,
새 실제 GPU 비영 정상 정산/다중노드 → 동일 P2 → P3/RC를 수용한다.
