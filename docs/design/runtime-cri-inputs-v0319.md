# v0.319 — 중앙의 원래 실행 내용과 CRI 프로그램·이미지 준비 연결

2026-10-05 KST, 기준 `08e35d6`, DB schema062.
[검증 기록](../evidence/runtime-cri-inputs-v0319-2026-10-05.json)을 함께 읽는다.

## 결과와 기존 경로

기존 중앙 권한 조회는 원래 프로그램의 hash를 검사하지만 원래 생성자에게 프로그램을 공급하지 않았다.
새 내부 `POST /internal/v1/runtime-program:read`는 **최초 custody/OCI/claim 전**에 중앙의 불변 사용자
`UserServingDraft`와 원래 intent/options hash를 읽는다. node의 incoming Task/Create나 OCI argv를 승인 원본으로
채택하지 않는다. 제품 운영자 자격을 쓰며 관측·allocation ingest 자격을 재사용하지 않는다.

별도 승인기나 회계기는 없다. `RuntimePermissionService`의 같은 actor/exclusive lock·현재 admin/project 권한,
tenant Credit lock·deployment/group/workload row lock, 원래 binding/target/generation/rank/node 대조,
현재 사용자 submit 권한·철회·정책·계획·예약·Credit·시작/종료 시각 검사를 공유한다.
기존 custody 기반 `/internal/v1/runtime-permissions:check`의 wire 계약과 Owned 정리 경로는 그대로다.
읽기 전용 응답은 commit/audit/history/예약/원장/Credit 변경을 하지 않는다.

새 계약은 intent-v2/spec=0의 create/NewAdmission만 받는다. 아직 없는 custody/program hash를 가짜 값으로
채우지 않으며 Owned/start/snapshot-v1이나 추가 권한 필드를 받지 않는다. nonce를 포함한 전체 request hash와
target hash, original intent/options hash, observed_at 및 정규화된 draft를 대조한다. 모든 allocation/fence/
물리 반환/정산/회계 적격성/실행 허용 ceiling은 **false**다. request 8KiB·draft 512KiB 한도를 유지한다.
private argv/literal env가 응답에 포함될 수 있으므로 성공·인증/권한/계약 오류 모두 `Cache-Control: no-store`와
`Pragma: no-cache`를 적용한다. middleware는 body를 읽거나 미리 buffering하지 않는다.

## 같은 원래 준비 입력

`RuntimePermissionRemote.prepare_program`은 기존 고정 origin/TLS·bounded transport를 재사용한다.
매번 새 nonce로 읽고 응답의 시간/계약/hash를 검사한 뒤 기존 `ServingProgram.prepare`로 typed program을 만든다.
original runtime environment는 manager 입력이어야 한다. 사용자 OCI 환경이나 자동 Secret 검색을 공급하지 않는다.
캐시·retry·default 양성 provider·실행 권한 부여는 없다. 같은 원래 creator lease 안에서 mandatory current callback을
중앙 I/O 전후 실행한다.

`runtime_cri_inputs.prepare`는 이 program과 기존 `ImageRootfs.prepare`를 조립한다. approved image reference와
rank architecture는 중앙의 원래 draft/binding에서 얻는다. 이미 제공된 offline archive와 unpacked root를 digest/tree로
검증하며 pull/extract/mount/native 호출을 하지 않는다. 원래 private bundle의 CID·directory pin·process identity,
boot/scope·current ownership/permission·시작 창을 검사하고, image 작업 뒤 중앙 프로그램을 다시 읽는다.
중앙 I/O 양쪽에서 image bytes와 원래 신원을 다시 확인한다.

`PreparedCRIInputs.current()`는 같은 lease/program/image/원래 current 검사를 다시 수행한다. repr에는 argv/env를
노출하지 않는다. 기존 `initial-custody.json` 또는 `init.pid`가 있으면 재준비하지 않고 거절한다.
이는 warm adoption이나 manager crash 복구가 아니다. 원래 bootstrap/journal/held handle 복원 경로를 사용해야 한다.
결과의 program/image는 **같은 기존 handoff_bundle/create_cri_node** 입력용이다. 아직 없는 실제 daemon 준비 port를
자동 설치하거나 원래 creator를 대신 생성하지 않는다.

준비의 중앙 조회는 point-in-time read이지 분산 fence가 아니다. 성공 응답 직후 권한이 철회될 수 있으므로 다음 current
조회가 거절하며, 기존 최초 factory는 **최종 custody**와 native/중앙 현재 권한을 claim 전후에 다시 검사한다.
준비 성공을 allocation/Open/OS/BPF/GPU 또는 실제 containerd 생성 성공으로 해석하지 않는다.

## 검증 경계

새 시험은 실제 FastAPI/auth와 새 `/tmp` PostgreSQL, provider-independent OIDC, 실제 local OCI archive/root bytes를
사용한다. 운영자/사용자/ingest 구분·원래 reference 변조·user/project/policy 철회·closed response·nonce·시간·grant
거절·image/boot/claim/ownership 상실과 32 current 경쟁·같은 process의 reader 재준비를 검사한다.
기존 CRI factory/owner/permission/journal/recovery·program/image·stream middleware 회귀를 함께 실행한다.
초기 실패와 최종 고정 source 결과, 전체 수집만과 실제 관련 실행, Python과 native parent/leaf 수를 분리한다.

creator lease/current·양성 정책·OS/BPF/GPU는 명시적 fixture다. 실제 local API/DB/image/kernel 회귀를 실제 sole creator/
GPU/전체 manager crash·pilot 설치/P2/P3 수용으로 올리지 않는다. 이번 실제 pilot 접촉/변경, node exec, host privilege,
runtime restart, Secret/자격 목적지, GPU/managed DB 변경과 보존35DB 기동/migrate는 모두 없다.
SQL001..062·uv.lock·원본11·동결45·원래 capture/raw·Go manifests를 보존한다.

## 미완료와 다음 개발·시험

다음 P1-O3는 원래 daemon의 **mount activation 후 공급 port**를 기존 compiler/준비 입력/handoff/launch owner에
실제로 연결하는 것이다. sandbox와 GPU app의 준비·권한은 구분하고 original manager 수명에서 원래 listener/held
handle/custody를 보존한다. 실제 System mounts·stdio/options와 승인 program/image의 동일성을 검사하며 실패/응답 유실/
32경쟁/manager 재시작에서 같은 one-attempt/Unknown을 유지한다. 완료한 중앙 draft 공급·image 준비/조회/metadata나
동일 승인을 반복하지 않는다.

이어 독립 allocation effect/result/Open와 checksummed offline native bundle/scoped 설치를 수용한다.
실제 GPU 전체 generation/thread/FD/context/DMA 반환·같은 사용자 LWS 비영 중앙 정산·다중 노드/진척/ETA/중지/drain,
동일 offline P2 공식 API/CLI/worker 여정, P3 장애/upgrade/배포/backup/restore/RPO/RTO와 고정 전체 실행 RC가 남는다.
실제 작업 전 exact 환경/권한/host·runtime 영향/자격 목적지/restart/rollback을 기존 승인과 대조하며 같은 범위는 다시 묻지 않는다.
선택 기능을 추가하지 않으며 첫 팀 배포판은 아직 미완료다.
