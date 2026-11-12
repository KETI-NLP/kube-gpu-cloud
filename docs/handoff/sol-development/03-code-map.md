# 03 — 코드·시험 수정 위치 지도

## 2026-11-12 현재 — 정상 native SSH 권한 축소·원래 pair

[계약·연결 API·검증 수준](../../design/native-ssh-pair-handoff.md).
`scripts/runtime_native_child_envelope.py`는 기존 제품 mask를 가져와 새 native child만 private 입력 전 축소한다.
`runtime_ssh_installer_transport.py`의 native launcher에만 연결하며 GPU-free 목적/기존 wrapper·원문은 변경하지 않는다.
`runtime_operator_native_pair.py`는 기존 두 transport/startup·same pending과 caller PID/thread를 유지해 기존 FirstPilotDriver로 연결한다.
`from_inputs()`는 관리자 접속 신원 대신 현재 native 선언의 namespace/subject를 바인딩하며 token/packet을 저장하지 않는다.
새 시험은 `tests/test_runtime_native_child_envelope.py`, `test_runtime_operator_native_pair_owner.py`의44개이며 최종 관련668의 부분집합이다.
실제 root/native/S1·GPU/정산은 아직이며 정상 현재 입력의 실제 연결이 다음이다. 아래는 이전 이력이다.

## 직전 — 2026-11-07 관측 중단 실제 사고 종결

[실제 범위·검증·다음](../../design/observer-interruption-disposition.md).
기존 CLI의 `incident-request`, `incident-custody-retain`, `incident-pre-native-*`, `incident-resolve`와
agent의 `incident_native_retirement`, `incident_s1_write_fence`, `incident_pre_native`를 현재 설치에서 재사용했다.
새 제품/시험 코드·회계기·schema 변경은 없다. 실제 원자 결정·metadata 재생과 source119/S1 보존을 수용했다.
다음은 아래 기존 renderer의 현재 native backend/정확 egress를 새 원래/관측 수명과 정상 사용자 GPU·비영 정산에 연결한다.
개인 `.local` 복구 composer의 필수 절차를 공식 배포 도구로 통합하는 P2는 아직 남아 있다.

## 직전 — 원래 S1·종료된 observer 진단

[현재 실제 범위와 다음](../../design/original-observer-endpoint-cut.md) · [검증](../../evidence/original-observer-endpoint-cut-2026-11-07.json).
`scripts/nri_s1_live_session_lifecycle.py`의 `ObserverExitedBeforeReady`는 원래 UID/spec·권한·target/head 검증 뒤의
종료 진단이며 journal terminal/복구/반환 권한을 생성하지 않는다. `runtime_paired_observation_prepare.py`와
`runtime_first_pilot_driver.py`의 기존 준비 경로로 전파된다. `runtime_serving_observation_barrier.py`는 해당 진단만
false로 처리하고 다른 노드/current 검사를 유지한다. 관련 시험 위치는 05의 최신5전체파일 목록을 따른다.
기존 `render_nri_s1_live_session.py --api-server`는 현재 TLS 검증된 native backend IP/port를 명시할 수 있다.
이번 S1/CPU TLS/중단 원복은 실제 GPU/비영 정산 완료가 아니다. 아래 최신907/current 표기는 당시 이력이다.

## v0.829 후속 이력 — 최신907 중앙4개 CAS·DB149 보존 수용 / 실제 source·GPU 잔여

[실제 전환·보존·새 current·다음 개발/시험](../../design/storage41-central-runtime-rollout.md) · [검증](../../evidence/storage41-central-runtime-rollout-2026-10-25.json).

공식 prepare-live→dry-run→공용 Secret1+기존 Deployment4 CAS5→Ready/replay로 **실제 중앙4개를907/76e777a8로 전환**했다. 새Pod4/실행7·init7의 정확ID/restart0·새4역할 자기DSN/PID1·API TLS1.3 health2·설치51모듈/전체907SHA/41frame 선언/FD복귀를 수용했다. 실제DB149 객체의 전후 snapshot·테이블/sequence·원장·Credit·Unknown/graph·역할·명령 fingerprint는 동일하고 전환전 대기명령0이다. migrate/bootstrap/GRANT·source/키/GPU/host/RBAC 변경0이다.

새 current parent는 /tmp/gp-storage-rollout.2UZi4Sng/live-plan/plan.private.json, plan fdfa7ba3…681ed44/head810f4fa8…c8ddb4다. 옛64cea37b/3771f9d5는 보존 이력이지 새live current guard가 아니다. 최초apply의 Readyfalse를 완료로 추정하지 않고 같은전환을관측해 공식Ready를기록했으며 replay 추가CAS0이다. 기존Deployment UID·OIDC·비release/reader 자격·옛parent 보존이다.

같은4301 SHA·5전체파일 **324수집/324실행/324통과**·972phase·원래exit0·경고2·초기실패0이다. 실제943명령/943 exit0·감사1042참조·새/tmpPG fixture1/잔여pidfile0·제품/scripts/tests/SQL/lock 변경0·전체전수0·원본11/동결45/보존35DB·역사Raw/Gap/Unknown/Credit/slot 보존이다. 정상전환/역할·CPU 선언을 실제GPU/정산·전체P2/RC로 올리지 않는다.

**다음 P1-O3/R2:** 완료한 최신907 공급/ARM설치/반입/CPU/CAS/DB보존/actual64를 반복하지 않고 새current로 같은 실제 user/source/epoch/holder 실행 전 S1/Raw/archive/headACK/유실·재전송·재시작/current와 적격 exact580 allocation/backing/end/fence를 닫는다. 기존 중앙 실제 비영GPU/LWS·지원 다중노드→같은P2 공식여정/복구→고정P3/RC 최종전수는 필수 잔여이며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신907 중앙 node 반입·CPU 수용 / 당시 실제 중앙 CAS·GPU 여정 잔여

[실제 반입·보존·실패 이력·다음 개발/시험](../../design/storage41-central-node-import.md) · [검증](../../evidence/storage41-central-node-import-2026-10-25.json).

같은4299 source/907의 준비된 이미지76e777a8을 기존 승인 TLS·공식 secure-import journal로 workstation1에 반입했다. 다운로드1회/내구ACK·원래server exit0·같은import Pod Succeeded·node ref/content·정확 CPU canary image ID/marker/Succeeded/exit0/restart0을 수용하고 원래UID5개를 정리·부재 확인했다. 기존 중앙4개/DB/OIDC/parent/reader/shared Secret·node신원은 전후 같다. **중앙 실행은 여전히 기존9b591ea4이며 Secret/Deployment CAS0**·GPU/source/DB쓰기/새권한/host설정0이다.

관련8전체파일 **351수집/351실행/351통과**·1053phase·원래exit0·경고2다. 최초 제한환경의subject읽기1실패는 journal생성 전 실패로 보존하고 같은attempt로 허용환경에서 최초생성했다. 반입후 자기파일조회1거절도 별도 기록·재전송0이다. metadata/역할257기록/256 exit0/1 exit1·감사453참조·옛370/485/496·제품/scripts/tests/SQL/lock 변경0·새PG/전체전수0·원본11/동결45/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2 중앙 단계:** 완료한 ARM설치/반입/CPU/actual64를 반복하지 않고 같은 공식prepare-live→dry-run→Secret1+Deployment4 CAS→정확 실행ID/Ready/멱등 완료·실제DB 전후 fingerprint/원장·Credit·Unknown·역할 보존을 수용한다. 적격 exact580 physical backend·같은 실제 user/source/S1/Raw/headACK/재시작/current·비영GPU/LWS/지원 다중노드→같은P2/P3·고정RC 최종전수는 그대로 필수다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신907 Spark 비활성 설치·ARM import51 수용 / 당시 실제 GPU·중앙 여정 잔여

[실제 설치·보존·실패 이력·다음 개발/시험](../../design/storage41-arm-inactive-install.md) · [검증](../../evidence/storage41-arm-inactive-install-2026-10-25.json).

기존 V6 전달/새경로 설치 승인과 installer/native/의존성 동일·공개 변경23을 대조해 최신907을 Spark 새 불변prefix에 **단회 비활성 설치**했다. CLI27·설치된 import51/41frame 선언·전체907/46파일 SHA·ARM CPU 점검·FD복귀와 UID 정리 뒤 같은inode14823489를 수용했다. 기존37manifest/152parent항목·중앙5 Deployment/parent/Secret은 보존했다. 자기 임시Pod/정책만 UID조건으로 삭제·부재 확인했으며 daemon·capture/arm/GPU/source/DB·중앙롤아웃0이다.

같은4297 SHA·6전체파일 최종 **311수집/311실행/311통과**·933phase·원래exit0·경고2다. 최초 캐시 환경/소켓 제약의30실패·279통과·setup오류2, 준비 KeyError와 별도 readback1실패를 보존·가산0이다. 임시 시험/읽기 보조 코드만 보정했으며 제품/scripts/tests/SQL/lock 변경0·실제389명령/388 exit0/1 exit1·감사485참조·옛370/742/71·SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2:** 최신907 ARM 비활성 설치와 actual64는 완료했으므로 반복하지 않는다. 적격 exact580 physical backend의 완전 allocation/backing/end/fence, 같은 실제 user/source/S1/Raw/archive/headACK/유실·재전송·재시작/current 및 필요한 중앙907 전환의 CAS/데이터·역할 보존을 수용한다. 기존 중앙 실제 비영GPU/LWS·지원 다중노드→같은P2 공식 여정/복구→고정P3/RC 최종전수는 필수 잔여다. 이번 설치 component를 전체P2·물리/정산 권위로 올리지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — Spark 실제 비활성64 단회 통과 / 당시 P1 물리 backend·사용자 수용 잔여

[Spark 실제 단회 검증·실패 이력·다음 개발/시험](../../design/client-storage-actual64.md) · [검증](../../evidence/client-storage-actual64-2026-10-25.json).

승인된 최신23모듈의 고정 원문으로 사전 읽기1회와 **새 비활성64link1회가 실제 Spark에서 통과**했다. 전후 subject/namespace·node/helper UID/boot/spec/image/권한·기존897 설치물 보존,64 ID/tag·miss0·비활성 guard·자기 전체 FD303개 정리/원래 집합 복귀를 확인했다. 총32명령/32 exit0·원격 exec2이며 arm/표본/GPU/source/DB/설치·노드 변경0이다. synthetic scope이며 물리/정산 권위가 아니다.

관련10전체파일 최종 **375수집/375실행/375통과**·1125phase·원래exit0·경고2다. 최초 기록기 Path.open 모킹 충돌은286 call 통과 뒤 INTERNALERROR/exit1이었다. 임시 기록기만 고쳐 새 전체 실행했으며 초기/이전 결과는 가산0·실제 Spark 반복0이다. 제품/scripts/tests/SQL/lock 변경0·같은4295 SHA·감사71참조·옛77/63·동결45/원본11/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2:** 비활성64 항목은 완료했으므로 반복하지 않는다. 최신907 공식 실제 설치와 같은 실제 user/source/S1/Raw/archive/headACK/응답 유실·재전송·재시작/current, 특히 아직 해결되지 않은 적격 exact580 physical backend의 완전 allocation/backing/end/fence를 닫고 기존 중앙 비영GPU/LWS·지원 다중노드→같은P2/P3/고정 RC 최종전수로 간다. 추가 선택 hook 확장·NVML ALL/reset 반복으로 미루지 않는다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신907·23모듈 전달물 보정 / 당시 실제64 범위 확인 대기

[현재 읽기·고정 전달물·로컬 검증·필요한 실제 범위](../../design/client-storage-current-packet-approval.md) · [검증](../../evidence/client-storage-current-packet-2026-10-24.json).

제품 코드 변경0이다. [고정 qualifier](../../../scripts/runtime_client_storage_qualification.py)와 [기존 collector](../../../packages/agent/src/gpu_platform_agent/rm_client_storage_capture.py)·[wire](../../../packages/evidence/src/gpu_platform_evidence/runtime_gsp_diagnostic.py)는 현재 bytes를 유지했다. 읽기7명령은 exit0이며 현재 subject/namespace3·Spark UID/boot/Ready·helper UID/spec/image/재시작3이 동결 시점과 같다. K8s상 Ready이며 GPU/host/prefix 재검증은 아니다. 옛 transport는 b21d3b12/906/15 agent-only를 강제해 최신 코드에서 실행 불가였다. 이를 보존하고 현재907의 정확한 공개23파일 allowlist로 로컬 전달물만 보정했다. host 차이는 수량/폐쇄 목록뿐이고 동일 finder AST·qualifier는 그대로다. **새 전송·원격 exec·probe/GPU/source/DB 작업0**이다.

새 고정 wire는 preflight208688byte/SHA a9f758fd…391b3d8, qualify208686byte/SHA 5a36f916…cfd3a5이며 전체 SHA·23파일·목적지는 연결 문서에 있다. 검증 구간45초는 앞뒤 hash/import/readback을 포함한 전체 exec wall 상한이 아니다. 실제 기존897 wheel을 새 /tmp에 설치하고 동일 finder+23 overlay의 새 독자4개에서 정상2회/기대 거절2회를 검증·설치897과 FD집합을 보존했다. 이는 source/S1/physical 권위가 아니다.

같은4293 SHA·10전체파일 **375수집/375실행/375통과**·1125phase·원래exit0·경고2다. 최초 CPU 누락 wire의 ImportError 분류 오류는 TEST helper만 보정했고 초기2/이전311·562는 가산0이다. 제품/scripts/TEST/SQL/lock 변경0·새PG/전수/Ruff/mypy0·감사77참조·옛63/동결45/원본11/35DB·Unknown/Credit/slot 보존이다.

**다음 필수 실제 단계:** 위 최신23 두 전달물의 동일 helper root-memory 전달·unarmed64 단회 범위 확인→승인된 원문 그대로 최신 current/UID/boot/exec 권한·source907/code/hash/prefix 검사→사전 읽기 성공 시 새64/miss/map-ID/소유 FD 복귀다. 62 승인이나 옛15 packet을 확대·우회하지 않는다. 독립 로컬 S1/TLS/최신 공급·이번 준비를 완료했지만 실제 단계 승인은 미수신이다. 실제 user/source/S1/headACK/재시작/current·적격 완전 allocation/backing/end/fence·중앙 비영GPU/다중노드→같은P2/P3/고정 RC 최종전수는 필수 잔여이며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 진단41 최신 V6·중앙 archive 공급 / 관련311 통과

[공식 공급·실제 artifact 실패/경쟁/재시작·다음 개발/시험](../../design/release-storage-offline-supply.md) · [검증](../../evidence/release-storage-offline-supply-2026-10-24.json).

제품 코드 수정0이며 기존 [native builder](../../../scripts/build_runtime_daemon_overlay.py)·[capsule prepare](../../../scripts/prepare_runtime_pilot_inputs.py)·[byte installer](../../../scripts/install_runtime_pilot_inputs.py)·[공식 설치 검사](../../../scripts/verify_release_install.py)를 그대로 사용했다. 같은907 payload의 AMD64/ARM64 native pair·V6 캡슐2개·중앙 image archive를 준비했다. native6 ELF와 native 입력38개는 이전과 동일하며 전체 Python 입력만 최신으로 결속했다. wheel7·정확 image ID는 동일 source bytes를 검증해 재사용했다. AMD 새 offline 환경의 CLI27/import51/복구help3/pip check와 두 캡슐의 manifest1/artifact45·전체907을 수용했다. **개발 호스트 공급 준비이며 실제 host 설치/ARM 실행/GPU/source 권위/RC 수용은 아니다.**

제품/scripts/TEST/SQL/lock 변경0·같은4291 SHA·6전체파일 **311수집/311실행/311통과**·933phase·원래exit0이다. 최초311의309통과/소켓 경로 setup오류2는 짧은 새/tmp fixture에서 전체 재실행해 해결·가산0이다. 별도 실제 캡슐 복사본16사례/새 child18개는 바이트 staging2·예상 거절16이며 pytest 수에 합산하지 않는다. 경쟁·완료/partial 재시작 미채택·pin/내부 변조/잘림 거절·원래46파일 보존을 확인했다. 감사370참조·직전321·SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2 실제 단계:** 정확한 pending 공개 전달물/목적지 승인 경계→새 current/UID/boot/권한·영향 읽기→새64 단회 link/miss/map-ID/FD 복귀다. 현재907 공식 실제 공급/설치·같은 실제 user/source/S1/Raw/headACK/재전송/재시작/current·적격 독립 GSP/backing/end/fence·기존 중앙 비영GPU/다중노드→같은P2/P3/고정 RC 최종전수는 필수 잔여다. 거절된 원격 전달을 설치로 우회하거나 옛897/동결 packet을 최신 수용으로 올리지 않는다. 이번 실제 cluster/BPF/GPU/DB·새PG/전체 전수·완료62/notrace4/reset 반복0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 진단41 공식 설치 선언·offline907·로컬 이미지 / 관련562 통과

[구현·실제 설치/이미지·실패 이력·다음 개발/시험](../../design/release-storage-diagnostic-install.md) · [검증](../../evidence/release-storage-diagnostic-install-2026-10-24.json).

[공식 probe](../../../packages/server/src/gpu_platform/entrypoints/release_install_probe.py)·[선언 검사](../../../packages/server/src/gpu_platform/entrypoints/release_storage_diagnostic_probe.py)·[설치/image 검증](../../../scripts/verify_release_install.py)과 [새114시험](../../../tests/test_release_storage_diagnostic_probe.py)·[기존 AST 시험](../../../tests/test_runtime_pilot_install.py)을 연결했다. 현재 공식 필수 import를42→51로 확장하고 명시41 mode/profile/v4 window·frame/무권위 선언을 실제 설치 코드에서 검사한다. 과거 schema062의39 import·생성 probe 전체 bytes/출력 계약과 기존 패키지/의존성/전체 payload 검사는 보존했다. 새 source/회계기/권위 경로는 없으며 등록된 개발 profile을 실제 source/GPU 권위로 올리지 않는다.

제품2모듈/scripts1/TEST8 변경·같은4289 SHA·10전체파일 **562수집/562실행/562통과(신규114)**·1686phase·원래exit0·정적4통과다. 새 wheel7/고정 의존31의 실제 offline 환경에서 CLI27/import51/복구help3/pip check·전체907 설치 바이트·cold 독자 정상→변조 거절→복구를 검증했다. 같은907 로컬 후보 image도 network none/nonroot/read-only/cap-drop/host mount0에서 공식 검사를 통과했고 기존 image42개는 보존했다. 실제 클러스터/ARM/GPU/source/DB/노드 설치·RC 승격/전수0이다.

초기 KINDS 검사1실패와 AST 추가 범위2실패·예비114/2는 보존·최종 가산0이다. 제품2모듈 mypy는 통과했으나 scripts의 기존 no-redef2개는 기준점에도 동일 재현됐으며 통과로 보고하지 않는다. 감사321참조·이전63/51/97/42참조·SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2 공급 준비:** 최신907 payload로 기존 native pair/V6 manifest·AMD/ARM 캡슐·중앙 archive를 결속하고 공식 offline/설치 실패·재시작을 검증한다. 별도 정확한 승인 범위의 실제64 단회 link/miss/map-ID/FD 복귀와 같은 실제 user/source/S1/Raw/headACK/current/재시작·적격 독립 GSP/backing/end/fence·기존 중앙 비영GPU/다중노드→같은P2/P3/고정 RC 최종전수는 필수 잔여다. 옛897 설치/동결 packet을 최신 전체 release로 올리지 않으며 거절된 원격 재시도·완료62/notrace4/reset 반복0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 같은 사용자41 S1의 TLS relay 종료·복구 / 관련22 통과

[계약·수용 경계·다음 작업](../../design/client-storage-tls-recovery.md) · [검증](../../evidence/client-storage-tls-recovery-2026-10-24.json).

제품 수정0이다. [새8사례](../../../tests/test_client_storage_process_restart.py)는 같은 원래 사용자41 Root/child/storage graph와 S1을 [기존 실제 TLS/CLI 종료 시험](../../../tests/test_mapping_context_process_restart.py)에 연결한다. [기존 ancestry 검사](../../../tests/test_mapping_context_child_s1_delivery.py)는 기본39 타입을 유지하면서 명시41 타입도 검사한다. Raw COMMIT 전에만 새 합성 child lane을 구성하며 저장된 Raw·외부 decode graph는 이식하지 않는다.

첫 relay부터 --verify-archives를 명시하고, 중간 Raw 중앙 COMMIT 후 정확한 TEST relay Popen 자식만 SIGKILL한다. keyless 새 CLI2 경쟁/정상 재개·철회401·CA pin 거절·원문 유실503/동일 원문 복원에서 원래 서명/ACK/receipt/비영 Credit을 보존했다. 같은4285 SHA·관련3전체파일22수집/실행/통과(신규8)·66phase·두 원래exit0·정적3통과다. 초기 옵션 누락1실패·예비1·이전497은 보존·합산0이고 실제 pilot/GPU/source/물리·정산 수용은 아니다.

다음은 [공식 설치 probe](../../../packages/server/src/gpu_platform/entrypoints/release_install_probe.py)의 최신 storage/history/사용자 구간 import·41 profile/mode/frame/무권위 검사를 보완하고 schema062 과거 계약을 보존하는 것이다. 새 offline wheel-only/정확 payload·별도 정확한 승인 범위의 실제64·실제 source/S1/headACK/current/재시작·독립 GSP/backing/end/fence·비영GPU/다중노드→같은P2/P3/최종전수/RC가 남는다. 동결 packet을 최신 전체 release로 올리지 않으며 원격 재시도/62/notrace4/reset 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 진단41의 같은 actor·사용자 구간 / 관련497 통과

[계약·시험·다음 작업](../../design/client-storage-user-window.md) · [검증](../../evidence/client-storage-user-window-2026-10-24.json).

[기존 history](../../../packages/agent/src/gpu_platform_agent/runtime_rm_history_capture.py)·[actor](../../../packages/agent/src/gpu_platform_agent/rm_history_actor_port.py)·[사용자 선택](../../../packages/agent/src/gpu_platform_agent/runtime_rm_user_tasks.py)에 명시41 프로파일/factory·Raw COMMIT 뒤 같은 Root graph·새 진단 user view를 연결했다. [구간 계약](../../../packages/evidence/src/gpu_platform_evidence/runtime_task_process_window.py)과 [공식 사전 검사](../../../scripts/runtime_first_driver_probe.py)도 같은 명시 opt-in을 사용한다. 기본/기존 모드·wire bytes·옛 v1 의미·중앙 회계 경로는 보존한다.

[선택13](../../../tests/test_client_storage_user.py)·[원래 S1/actor 사용자40](../../../tests/test_client_storage_user_window.py)·[사전 검사 추가20](../../../tests/test_runtime_first_vma_preflight.py)·[구간 추가3](../../../tests/test_derived_user_window_contract.py)를 포함한19전체파일497수집/실행/통과(신규76)·동일4282 SHA·1491phase·두 원래exit0·정적4통과다. 초기 setup/binding 준비 오류와 수정 중 예비 결과는 보존·합산0이며 최종 두 실행은 코드 고정 뒤 다시 수용했다. 실제 source/GPU/물리·정산 수용은 아니다.

다음 P1-O3/R2는 같은 사용자41 TLS 중간 COMMIT 뒤 실제 relay 종료·새 keyless CLI 경쟁/철회·archive 복구, 별도 정확한 승인 범위의 단회 실제64/miss/map-ID/FD 복귀다. 이어 최신 공식 공급·같은 실제 user/source/S1/headACK/재시작/current·qualified 독립 GSP/backing/end/fence·비영GPU/다중노드·동일P2/P3/최종전수/RC가 남는다. 동결 packet을 최신 전체 release로 재라벨하지 않으며 실제 재전달0·새 권위/회계기/SQL0·35DB/Unknown/Credit/slot 보존·첫 배포판 미완료다.

## v0.829 후속 이력 — 진단41의 기존 S1·중앙 전달 / 관련265 통과

[계약·다음 개발/시험](../../design/client-storage-s1-delivery.md) · [검증](../../evidence/client-storage-s1-delivery-2026-10-24.json).

제품 수정은 [공용 진단 계약](../../../packages/evidence/src/gpu_platform_evidence/runtime_gsp_diagnostic.py)1모듈이다. 명시41 frame/361104byte와 getter 뒤 free2를 포함한64link를 기존 고정 크기·서명/fragment 상한·기존62 validator에 결속한다. 새 source/journal/table/회계기·전역 상한 확대는 없다.

[fixture](../../../tests/client_storage_fixtures.py) · [wire16](../../../tests/test_client_storage_wire.py) · [S1 14](../../../tests/test_client_storage_s1.py) · [API6](../../../tests/test_client_storage_delivery.py) · [cold CLI5](../../../tests/test_client_storage_cli_recovery.py)가 기존 journal/publisher/outbox/API/archive 경로를 시험한다. 같은 원문/Root·Raw COMMIT 응답 유실·중간 fragment 재전송·keyless CLI2 경쟁·current 철회·비영 Credit 보존을 확인했다. 동일4278 SHA·14전체파일265수집/실행/통과(신규41)·795phase·원래exit0·정적4통과이며 초기/예비 합산0이다. live profile/actor·CLI 활성화 및 실제 원격/BPF/GPU/source/설치 시험은 아니다.

다음 P1-O3/R2는 closed41 profile/actor/typed-retain·같은 held-user/current/CAS/Root·실패/재시작 로컬 결속이다. 별도 동결15-module packet의 정확한 승인/단회 실제64·miss/FD 정리, 최신 wire 공식 공급·실제 같은 source/S1/headACK/current·독립 GSP/backing/end/fence·비영GPU/다중노드·동일P2/P3/최종전수/RC는 남는다. 동결 packet에는 새 wire가 없고 전달0이다. SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 보존·첫 배포판 미완료다.

## v0.829 후속 이력 — 고정 비활성64 검증 함수와 전달 경계

[검증 함수](../../../scripts/runtime_client_storage_qualification.py) · [신규34 시험](../../../tests/test_runtime_client_storage_qualification.py) · [계약·현재 승인 차이](../../design/client-storage-inactive-qualification.md) · [검증](../../evidence/client-storage-inactive-qualification-2026-10-24.json).

기존 같은39/storage capture1회를 사용해64 metadata/native arm0/miss와 자기 FD 복귀를 확인한다. arm/seal/sample/boundary/source/DB 경로는 호출하지 않는다. 같은4271 SHA·관련10전체파일375수집/실행/통과·1125phase·원래exit0·정적4통과다. 원격15모듈 전달은 자동 검토가 명시 payload/목적지 승인 확인 부족으로 생성 전 차단했으며 실제 새 장착0·우회0이다.

다음 P1-O3/R2는 상세 문서의 두 고정 전달물과 같은 helper/비활성45초 범위 승인→새 current/사전 검사·단회64/miss/자기 정리다. 이어 전향적 같은 source/S1/Raw/headACK/복구·적격 독립 GSP/backing/end/fence·기존 중앙 비영GPU/다중노드·동일P2/P3/최종전수/RC가 남는다. 새 권위/회계기·완료62/notrace4/reset 반복·Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 저장소 collector/41 해석의 코드·시험

[계약·시험·다음 작업](../../design/rm-client-storage-collector.md) · [검증](../../evidence/rm-client-storage-collector-2026-10-24.json).

수정 시작점은 agent의 [storage trace](../../../packages/agent/src/gpu_platform_agent/rm_client_storage_trace.py), [41 수집기](../../../packages/agent/src/gpu_platform_agent/rm_client_storage_capture.py), [같은 Root 해석](../../../packages/agent/src/gpu_platform_agent/rm_client_storage_decode.py)다. 기존 client-context→Root-free→VMA capture의 기본 false opt-in으로 연결하고 단일 getter를 유지한다. 새 TEST는 [trace](../../../tests/test_rm_client_storage_trace.py)·[조합](../../../tests/test_rm_client_storage_capture.py)·[해석](../../../tests/test_rm_client_storage_decode.py) 세 전체 파일/110사례다.

이번 관련27전체파일868수집/실행/통과·2604phase·정적4통과이며 전체전수나 실제 source/장착/GPU/회계 수용은 아니다. 공식 wire/S1/CLI registry·schema064·중앙 회계·기존 공급물은 바꾸지 않았다. 다음 P1-O3/R2는 새 경로 실제 비활성 link/miss/소유 정리와 전향적41의 기존 source/S1/Raw/archive/headACK/현재성/재시작 계약 통합이다. 적격 독립 GSP/backing/end/fence·비영GPU/다중노드·동일P2/P3/최종전수/RC는 필수 잔여다. 완료62/notrace4/reset 반복·Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 최신 중앙4개 CAS·DB149 보존 / 관련324 통과

[최신 실제 전환·보존·다음 개발/시험](../../design/mapping-ancestry-central-runtime-rollout.md) · [검증](../../evidence/mapping-ancestry-central-runtime-rollout-2026-10-24.json).

공식 dry-run5 뒤 Secret1+중앙4개 CAS5를 적용했고 새Pod4개·실행7/init7컨테이너의 정확image3912a4e0/Ready/restart0을 수용했다. API pinned TLS health2·자기역할/ACL/PID1 4개·설치15모듈 SHA/계보·DB149객체/원장/Credit/Unknown 전후fingerprint 동일·비release/reader/옛parent 보존이다. 같은4198 SHA의 **5전체파일324수집/324실행/324통과**·972phase·원래exit0/JUnit83.822초·새/tmpPG1 정리/잔여0이며 전체전수/이전결과합산0이다. 초기Ready대기/CAS0·보존보조잠금/로그충돌은 보존했고 최종직렬검사 통과·추가CAS0이다. 새BPF/source-S1/실제GPU정산 수용0이다.

다음 **P1-O3/R2**는 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence·같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드다. 완료한 최신 중앙반입/CAS·Spark 설치·064/uncordon/RW3는 반복하지 않는다. 별도27map/14program 비장착 BPF scope 승인 미수신·우회0이다. 동일P2 공식사용자여정/제한자격/복구→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신 중앙 이미지 실제 반입·CPU 수용 / 관련351 통과

[최신 실제 반입·경계·다음 개발/시험](../../design/mapping-ancestry-central-node-import.md) · [검증](../../evidence/mapping-ancestry-central-node-import-2026-10-24.json).

새 중앙image3912a4e0를 workstation1에 공식 TLS/journal로 반입했고 ref/content·CPU marker/image/exit0/restart0을 확인했다. 자기 역할4개의 schema064/owner/기대5역할 ACL 읽기 검증·임시UID5개 정리·원래 제품4개/DB Pod/OIDC/parent/Secret 보존이다. 같은4196 SHA의 **8전체파일351수집/351실행/351통과**·1053phase·원래exit0/JUnit35.571초이며 초기 sandbox340통과/11실패·보조 코드/로그 충돌·아직실행중 반입 거절은 보존/합산0이다. 제품/TEST/SQL/새PG/전체전수0·제품롤아웃/새BPF/source-S1/GPU정산 수용0이다.

다음 **P1-O3/R2 공급 단계**는 새 current 권한/UID/parent/Secret/역할·영향 대조와 공식 Secret+제품4개 CAS·실제 image/Ready/API·worker/기존 데이터 보존 검증이다. 완료 반입/CPU/Spark 설치/uncordon/RW3 반복0이다. 적격 독립 allocation/backing/end/fence·같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드→동일P2/P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC는 필수 잔여다. 별도27map/14program 비장착 BPF scope 승인 미수신·우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신 계보 ARM의 기존 공식 설치 경로

[실제 수용·경계·다음 개발/시험](../../design/mapping-ancestry-arm-inactive-install.md) · [검증](../../evidence/mapping-ancestry-arm-inactive-install-2026-10-24.json).

제품/TEST 수정0이다. 기존 [공식 installer](../../../scripts/install_runtime_pilot_inputs.py)의 동일 SHA를 그대로 사용해 새prefix0fabe6c6에 ARM897을 단회 비활성 설치했다. CLI27/핵심15 import·전체SHA·정리 후 같은inode/기존33manifest·중앙4Pod 보존·관련260통과다. 임시 실행/감사는 /tmp/gp-ancestry-arm.OOJfOjFN에 보존했다. 설치/CPU 검사를 새BPF/source-S1/물리/GPU정산 권위로 승격하지 않으며 P1-O3/R2/정확중앙공급→동일P2/P3는 필수 잔여다.

## v0.829 후속 이력 — 최신 계보 공급 준비의 기존 코드 경로

[산출물·검증·다음 작업](../../design/mapping-ancestry-offline-supply.md) · [검증](../../evidence/mapping-ancestry-offline-supply-2026-10-24.json).

제품/TEST 수정0이다. 기존 [native pair](../../../scripts/build_runtime_daemon_overlay.py)·[V6 생성](../../../scripts/prepare_runtime_pilot_inputs.py)·[전체 입력/설치 검사](../../../scripts/install_runtime_pilot_inputs.py)·[wheel/image 수용](../../../scripts/verify_release_install.py)을 그대로 사용한다. 현재897 payload·새 content prefix/캡슐/image SHA와 원래312통과를 결속했다. 개발 TEST helper의 공개 합성8조합을 설치 모듈에서 해석한 것은 실제 source/S1/물리 권위가 아니다. 실제 공급과 P1-O3/R2 적격 backend/같은 사용자 GPU정산은 필수 잔여다.

## v0.829 후속 이력 — 원래 사용자 mapping 계보의 수정 위치

[계약/증거/다음 작업](../../design/mapping-context-user-ancestry.md) · [검증](../../evidence/mapping-context-user-ancestry-2026-10-24.json).

[계보 helper](../../../packages/agent/src/gpu_platform_agent/runtime_rm_user_vmas.py)의 MappingAncestry/mapping_ancestry는 같은 inventory의 원래 객체만 최대256행 안에서 따라간다. [기존 사용자 선택](../../../packages/agent/src/gpu_platform_agent/runtime_rm_user_tasks.py)의 MappingContextUserView에만 같은 호출의 resource 참조를 추가한다. [신규38시험](../../../tests/test_mapping_context_ancestry.py)과 [기존 S1/COMMIT 시험](../../../tests/test_user_mapping_context_window.py)을 보강했고 관련209통과·wire/native/SQL/lock/회계기 변경0이다. 실제 독립 backend/같은 source-S1/GPU정산은 P1-O3/R2 필수 잔여다.

## v0.829 후속 이력 — 정확 Raw 복구 회귀의 수정 위치

[신규 시험](../../../tests/test_mapping_context_raw_recovery.py) · [계약/결과/다음 작업](../../design/context-raw-cold-recovery.md) · [검증](../../evidence/context-raw-cold-recovery-2026-10-24.json).
기존 ObservationOutbox/ObservationRemote·API/archive·공식 CLI를 그대로 사용한다. Raw 해시/offset 선택·loopback HTTP 응답 유실·두 cold CLI GET barrier·철회/archive 실패·비영 hold 보존의10사례만 추가했다. 제품/SQL/lock/새 회계기 변경0·관련6전체파일62통과·실제 source/S1/물리/GPU 정산은 P1-O3/R2 필수 잔여다.

## v0.829 후속 이력 — ARM897 비활성 설치·정리 완료 / 관련260 통과

[실제 설치·경계·다음 개발/시험](../../design/context-arm-inactive-install.md) · [검증](../../evidence/context-arm-inactive-install-2026-10-24.json).

기존 승인 범위의 Spark 새prefix37a3a524에 공식 ARM897을 단회 비활성 설치했다. CLI27·전체artifact/payload SHA·설치15모듈/39형식·native버전/config·권위FD 없는 frontend 예상exit2를 수용했다. 임시 UID2개 부재·정리 전후 같은inode/빈stage·기존32manifest/parent항목·core5/원래 중앙4Pod/컨테이너 영수증을 보존했다. 새 BPF/장착/arm/source/키/daemon/GPU/DB 변경0이다.

최종 **6전체파일260수집/260실행/260통과**·780phase·원래exit0/JUnit23.226초·정적1파일 통과다. 초기178중2실패는 명시 old062 AST 계약을 반영하도록 TEST1만 보정했다. 추가readback namespace 오류/exit1·안전진단도 보존하고 정확 namespace로 전체검사를 통과했다. 각4184 SHA 전후동일·cohort 사이 TEST1차이/제품897·native·installer·lock동일·재설치0/전체전수0/과거합산0이다.

다음 **P1-O3/R2**는 적격 독립 allocation/backing/end/fence·실제 원래 실행창과 같은 source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드다. 별도 비장착 BPF scope 승인은 미수신·우회0·수신 후 새 HEAD/current·동일packet이 필요하다. 완료한 ARM897/중앙반입/4CAS/064/uncordon/RW3 반복0이며 동일P2→P3 무결성/공동복구/RPO-RTO/최종전수/RC가 남아 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 중앙4개 CAS 전환·DB149 보존 / 관련324 통과

[실제 전환·경계·다음 개발/시험](../../design/context-central-runtime-rollout.md) · [검증](../../evidence/context-central-runtime-rollout-2026-10-24.json).

공식 내구 전이로 Secret1+제품4개 UID/RV CAS5건을 적용했다. 새 Pod4개·실행7/init7컨테이너의 정확 image/restart0·자기 DB역할4개/PID1·API TLS health2·설치15모듈/39형식을 수용했다. 실제 DB149객체·원장/Credit/Unknown/graph/역할/명령 fingerprint 전후동일·원래 OIDC/reader/비release/옛 parent 보존·재검증 같은 완료head/CAS0이다. 새 BPF/source/S1/GPU/정산 수용은 아니다.

관련 **5전체파일324수집/324실행/324통과**·972phase·원래exit0/JUnit183.279초/source4182동일·새/tmpPG1 정리/잔여0이다. API역할의 전체snapshot 거절·사후 adapter 잠금/상속view 실패를 보존하고 권한/Guard 완화0·전체전수0·이전351/312 합산0이다.

다음 **P1-O3/R2**는 실행측 정확 문맥 공급/current·적격 독립 allocation/backing/end/fence와 같은 실제 source/S1/Raw/archive/headACK/유실·재전송·재시작/비영GPU 중앙정산·다중노드다. 완료한 중앙반입/4CAS/064 migrate/bootstrap/uncordon/RW3는 반복하지 않는다. 별도 비장착 BPF scope 승인은 미수신·우회0이며 이후에도 새 HEAD/current·동일packet이 필요하다. 동일P2→P3 무결성/공동복구/RPO-RTO/동시/in-flight/최종전수/RC는 남고 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 실제 노드 image·CPU 수용 / 관련351 통과

[실제 공급·경계·다음 개발/시험](../../design/context-central-node-import.md) · [검증](../../evidence/context-central-node-import-2026-10-24.json).
기존 schema064·runtime4역할/5역할 ACL을 읽기 검증했고 새 image를 workstation1에 반입했다. 공식 CPU smoke의 marker/새 image ID·exit0/restart0과 임시 UID5개 부재를 수용했다. artifact ACK는 source/S1 ACK나 물리 권위가 아니다. 제품4개는 기존 이미지·Secret/DB/parent 보존·롤아웃0이다.
관련 **6전체파일351수집/351실행/351통과**·1053phase·원래exit0/JUnit327.034초·source4180동일·새/tmpPG 정리/잔여0이다. 초기 adapter 역할1실패·즉시부재 가정2실패·추가빈정리 거절을 보존하며 전체전수0/이전312 합산0이다.
다음 **P1-O3/R2**는 새 current guard의 공식 Secret+제품4개 CAS 전환·Ready/image/API/worker·보존 검증이다. 이미064인 migrate/bootstrap·완료한 uncordon/RW3/반입을 반복하지 않는다. 별도 비장착 BPF 승인은 미수신·우회0이다. 적격 독립 backing/end/fence와 같은 실제 source/S1/Raw/headACK/비영GPU 중앙정산/다중노드→동일P2→P3 복구/무결성/RPO-RTO/최종전수/RC가 남고 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 897파일 offline·중앙 image 준비 / 관련312 통과

[공급 계약·실제 경계·다음 개발과 시험](../../design/context-offline-central-supply.md) · [검증](../../evidence/context-offline-central-supply-2026-10-24.json).

동일 제품897파일을 wheel7·AMD/ARM native 각3개·공식 V6 캡슐과 새 중앙 후보 image에 공급했다. AMD 새 offline 환경과 격리 image에서 각각 CLI27/import42/복구help3을 검증했고 image의 문맥15모듈 SHA·39frame 형식도 확인했다. 실행 클러스터 반입·설치·롤아웃·새 BPF/source/GPU/DB 변경은0이다.

최종 관련 **7전체파일312수집/312실행/312통과**·936phase·원래exit0·정적3파일 통과다. 빌드/시험 source4178은 각각 전후 동일하지만 사이에 TEST3 차이가 있으며 제품897/native/lock은 같다. 최초 환경 실패·204중1/312중3 실패·의도적 압축/대기queue exit143과 부분 파일을 보존했고 정상 압축 최종화는 exit0이다. 이전287/473 등 합산0·전체 프로젝트 전수/DB fixture0이다.

다음은 새 산출물의 현재 권한/UID/boot·parent/Secret·schema/DB역할·4지점 영향 대조와 공식 실제 공급 수용이다. 별도 비장착 BPF scope 승인은 아직 미수신이며 우회0·승인 후에도 새 HEAD/current guard와 동일packet이 필요하다. 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence와 같은 실제 사용자/source/S1/Raw/archive/headACK/재전송·재시작/current·비영 GPU 중앙 정산·다중노드 → 동일P2 → P3 무결성/복구/RPO-RTO/최종전수/RC는 필수 잔여다. SQL001..064/lock/원본11/동결45·보존35DB·역사 Raw/Gap·source365·Unknown/Credit/slot을 유지하며 **첫 배포판 미완료**다.

TEST 보정 위치는 tests/test_release_generation_imports.py·test_release_previous_imports.py·test_release_resource_imports.py다. 과거39/현행42와 명시 복구3개를 고정했고 제품 파일은 바꾸지 않았다. 산출물은 기존 prepare_runtime_pilot_inputs/install_runtime_pilot_inputs/verify_release_install·공식 Containerfile을 재사용한다.

## v0.829 후속 이력 — context verifier287·현재성27 확인·실제 BPF 승인 대기

[구현·실제 경계·다음 개발과 시험](../../design/context-unattached-verifier.md) · [검증](../../evidence/context-unattached-verifier-2026-10-24.json).
기존6/10 plan을 보존한 명시 context27map/14program을 구현했다. 관련6전체파일287수집/실행/통과(신규75)·861phase·원래exit0/JUnit47.240초/경고2/source4176동일·정적2/1 통과·전체프로젝트전수/DB0이다. 모든map/load실패·현재성/변조·동시2/4·cold 재시작 거절을 검증했으며 예비/이전473 합산0이다.
실제 현재권한/UID/boot·parent/Secret/core5 조회27명령exit0 뒤, 공개91074byte 코드의 자기메모리 비장착 BPF 실행은 자동검토가 별도 승인 범위로 판단해 프로세스 생성 전 거절했다. 원격BPF실행/새hook/GPU/설치/운영DB/source 변경0·정확범위 승인 요청·우회0이다. 다음은 승인 후 새HEAD/current/동일packet 단회 검증이며 독립적인 정확offline/중앙39 준비는 계속한다. P1 적격 독립allocation/backing/공유·위임/deferred/GSP/end/fence·같은 실제 source/S1/Raw/headACK/비영GPU정산·다중노드→동일P2→P3 무결성/복구/RPO-RTO/최종전수/RC는 필수 잔여다. Unknown/Credit/source365/보존35DB·SQL001..064/lock/원본11/동결45·역사Raw/Gap 보존·첫 배포판 미완료다. 아래 진행/미공급 표기는 시점 이력이다.
변경 구현은 scripts/runtime_vma_verifier_probe.py의 CONTEXT_PROFILE/CONTEXT_MAP_SHAPES·plan/packet 선택이다. tests/test_runtime_vma_context_verifier_probe.py75건을 추가했다. 실제 전송용 임시guard는 /tmp/gp-context-verifier.MSNyv7P3/actual.py이며 거절 후 실행하지 않았다.

## v0.829 후속 이력 — mapping-context를 원래 S1/user/중앙 경로에 통합

[계약·실제 경계·다음 개발과 시험](../../design/mapping-context-s1-integration.md) · [검증](../../evidence/mapping-context-s1-integration-2026-10-24.json).
`rm_mapping_context_program/decode/custody_decode`3모듈은 원래 생성 세대·held-file resolver·같은 Root/joint full39 해석을 담당한다. 기존 `rm_vma_custody_capture`/`rm_vma_mmap_program`에 명시선택을 추가하고 `runtime_rm_history_capture`/`rm_history_actor_port`/`runtime_rm_user_tasks/user_vmas`에서 같은 COMMIT/원래객체/current/Gap를 재사용한다. evidence `runtime_gsp_diagnostic`/`runtime_task_process_window`와 FIRST에39frame/62link 선택만 추가하며 SQL/API/회계기 추가0이다. 신규형식194/관련473통과·정적34/15·소스대조 뒤 통합했고 실제 설치/권위 수용은 아니다. 다음은 기존 `scripts/runtime_vma_verifier_probe.py`의 명시 context plan/실패·소유정리, 정확공급/실제source 연결과 P1 적격독립backend/GPU정산·다중노드/P2/P3다.

## v0.829 후속 이력 — 같은 Raw의 원래 allocation/native 객체 결속

[계약·후보/실제 경계·다음 개발/시험](../../design/original-resource-decode-identity.md) · [검증](../../evidence/original-resource-decode-identity-2026-10-24.json).
`rm_native_graph_decode.decode`는 enclosing allocation의 전체 새 prefix를 대조한 뒤 같은 객체를 재사용하고, `rm_buffer_custody_decode`가 원래 task 객체를 전달한다. `runtime_rm_user_backings._resources`는 원래 allocation/native identity를 요구한다. 새 wire/SQL/회계기0·신규20/관련454통과·정적4/3다. 별도 `/tmp/gp-context-integration.eESKkhrR/HANDOFF.md`의 mapping-context S1/중앙 통합은 미병합 후보이며 main 코드 존재/수용과 구분한다. 다음은 coherent 통합 회귀/병합과 P1 독립 물리 backend·실제 같은 source 정산·다중노드/P2/P3다.

## v0.829 후속 현재 — pilot authority 선택의 기존 중앙 경로 고정

[계약](../../design/pilot-authority-default.md) · [검증](../../evidence/pilot-authority-default-2026-10-22.json).

- `entrypoints/deployment_config.py::serving_authority_contract/load`: pilot 누락/null을 기존 Postgres provider로 정규화한다. local fixture의 None은 유지하고 미지원 타입/값은 거절한다.
- `entrypoints/main.py::build`: issuer/DB 구성 전 같은 순수 선택기를 사용하고 기존 `serving_authority_adapters`에 전달한다. usage/release/current-head·회계·accepted profile·SQL은 변경하지 않는다.
- 신규 `test_pilot_serving_authority_default.py`46개와 기존11파일: 최종210/630 phase/exit0·정적5. 새 /tmp PG/API의 누락/null·사후 서명 보고 거절/동일·다른 key·hold/예약 보존, 모든 loader role·local 호환·외부 구성 전 잘못된 값 거절을 포함한다. 실제 GPU 권위가 아니다.
- source2107/생산2/신규TEST1·서버 wheel1 재빌드/기존6 재사용·전체867·새 offline CLI27이다. actual image829·기존 node/native/source/key는 변경하지 않았다.

## v0.829 후속 이력 — 실제 기동 대상의 whole source cohort

[실제 원인·경계](../../design/current-node-cohort.md) · [검증](../../evidence/current-node-cohort-2026-10-22.json).

- 생산/TEST 변경0. 기존 `source_payload`, `_runtime_payload`, `frontend_inventory`, overlay `generate/build_pair`, `prepare_runtime_pilot_inputs`와 공식 installer만 재사용했다. source2106/wheel7/payload867·두 architecture3 ELF씩·capsule2가 정확히 같은 current source다.
- legacy770의 Root-Free module 직접 부재와 별도 보존867/current manifest의12파일 차이를 구분한다. 새 current prefix는 `runtime-pilot-b4f91b5603e8eedac9b49d45e8834530`이며 old source/key/원문은 재발급하지 않았다.
- 실제 전체 설치/해시/import9·UID2개 정리·readonly readback·ARM CPU smoke는 원래 full native/S1/GPU 권위가 아니다. 관련6파일226/678 phase/exit0·최종 정적4이며 다음은 이 prefix의 필수 FIRST layout/CNI와 같은 원래 live startup/current/source-S1/Raw/ACK 연결이다.

## v0.829 후속 이력 — 공식 frame의 명시 native key/image 선택 결속

[계약·실제 경계](../../design/original-selected-asset-binding.md) · [검증](../../evidence/original-selected-asset-binding-2026-10-22.json).

- `runtime_original_native_frame.py::bind_original_assets`: 원래 독립 `keys/pause/user_archive`가 명시한 key/archive/reference/user만 순수 detached 결속한다. 외부 공유 archive 허용·복사/새 권위0·실패 fallback0이며 원래 파일/이미지 loaders가 실제 bytes/current를 재검사한다.
- `_main`: 원래 source 조립 전에 호출1개만 추가한다. 이후 전체 compiler/current/선택된 v2-v3 preflight/journal/native/회계와 다른 helper는 AST 불변이다.
- 신규 `test_runtime_original_asset_binding.py`21건·관련242/726 phase/exit0다. 실제 최종 binder 메모리 적용과 key2/이미지2·현재 infrastructure/kubelet metadata는 전체 native startup/S1/GPU 수용과 구분한다. 다음은 같은 원래 live frame과 실제 source-S1/Raw/ACK 결속이다.

## v0.829 후속 이력 — 기존 공식 CNI 도구의 실제 FIRST 적용

[계약·실제 경계](../../design/original-cni-first-supply.md) · [검증](../../evidence/original-cni-first-supply-2026-10-22.json).

- `probe_runtime_pre_reservation_inputs.capture_file`와 `probe_runtime_cni_current.project`: 고정 원래 파일/ELF5·credential metadata를 실제 수집하고 원래 CA/native TLS Canal 주체·후속 current를 대조했다. token/CA 내용 반출0이다.
- `install_runtime_pilot_inputs.py prepare-cni`: 원래 manifest/prefix/CNI dir3 pin·빈 목적지와 원본 전체를 검사한 공식 CLI로6파일을 exclusive copy/fsync했다. credential은 원래 RO 경로이고 공급 CNI 실행/daemon/권위/회계 변경0이다.
- 생산/TEST 수정0·기존 두 시험파일60/180 phase/exit0다. 임시 UID2개 정리 뒤 원래 layout30/키2/CNI6 pin/hash를 별도 RO로 확인했다. 다음은 원래 operator/runtime/kubelet/source로 actual startup/S1·Raw/ACK를 연결하는 작업이며 공급을 반복하지 않는다.

## v0.829 후속 이력 — allocation source local current와 명시 remote 점검 분리

[계약](../../design/allocation-source-current.md) · [검증](../../evidence/allocation-source-current-2026-10-22.json).

- `runtime_allocation_source.py::RuntimeAllocationSource.current`: 원래 canonical policy/registration/key/token·목적지와 세 파일 경로/내용을 재검사한다. local current/close에 새 network 의존을 넣지 않는다.
- `inspect_current`/module `main --source ... --check-registration`: existing loader와 기존 `_registered`·TLS remote를 재사용해 registration/catalog/registration GET만 수행한다. create/flush/append/ACK·새 권위/회계는 없고 사용된 history도 보고만 한다. 기본 CLI는 local status다.
- 신규 `test_runtime_allocation_source_current.py`33건과 관련296/별도 기존 key28·exit0다. 실제 기존 source revision3/current 인증·196파일 보존, 기존 공식 native journal key2 FIRST/독립 RO 대조·UID2개 정리는 S1/GPU/정산 수용과 구분한다. 다음은 기존 source/원래 key/layout의 actual startup/Raw/ACK 결속이다.

## v0.829 후속 이력 — 공식 source 조립·FIRST 실제 준비

[계약](../../design/first-observation-preflight.md#공식-source-조립과-실제-first-준비-후속) · [증거](../../evidence/original-observation-source-binding-2026-10-22.json).

- `scripts/runtime_original_native_frame.py::bind_original_release_sources`: detached 명시 v2에 release 필드가 있으면 거절하고 반환 source를 읽지 않는다. v3는 원래 driver/선언·독립 source3개·고유 session을 재검사한다. 공식 `_main`의 unconditional loop만 이 함수 호출로 바꿨고 이후 전체 compiler/current/기동은 같다.
- 신규 `tests/test_runtime_original_source_binding.py`19건: 원래 loop 실패·v2 불필요 source 미접근/혼합 거절·v3 부분/중복/오염 거절·16동시·반복 비재사용·전체 compiler/관측 preflight 결속이다. 관련264/별도 기존 준비50·exit0이며 새 권위/회계0이다.
- 기존 `install_runtime_pilot_inputs.py::prepare_layout`와 `prepare_runtime_native_root.py`를 수정 없이 실제 승인 prefix에 적용했다. 임시 Pod는 그 prefix만 RW·cap1/통신 차단이며 원래 UID2개를 정리했다. 실제30 pin은 준비 metadata일 뿐 source/실행 권위가 아니다. 다음은 원래 source-S1/current/Raw/ACK 결속이다.

## v0.829 후속 이력 — 전체 template 기준의 관측/반환 준비 분리

[계약·범위](../../design/first-observation-preflight.md) · [증거](../../evidence/first-observation-preflight-2026-10-22.json).

- `scripts/runtime_first_driver_probe.py::probe_template`: 기존 전체 prepare compiler·expected GPUMap scope를 재검사한다. 명시 v2는 Root-Free 관측 compatibility만, v3는 원래 ALL 경로다. 새 실행/driver/권위 profile·실패 fallback은 없고 새 tag는 readonly 보고 구분뿐이다.
- `_capture_preflight`: 기존 capture 검사 본문만 공유한다. low-level probe/isolated child/ABI/mode/error AST는 그대로다.
- `scripts/runtime_original_native_frame.py`: 부분 execution 대신 전체 원래 document를 넘긴다. bootstrap/예약/기동과 모든 기존 current/claim/권한 경계는 유지한다.
- 신규 `test_runtime_first_observation_preflight.py`27개·기존 startup TEST의 함수/인수 기대 보정. 관련245/735 phase/exit0·정적4·source2103/다른2099 보존이다. 혼합 TEST 정책+실제 ARM metadata는 actual source/멤버 수용이 아니며 다음은 실제 원래 operator/source-S1·독립 반환·중앙 정산 결속이다.

## v0.829 후속 이력 — original installation과 live/retired fence 분리

[계약·범위](../../design/original-retired-launch-fence.md) · [증거](../../evidence/original-retired-launch-fence-2026-10-22.json).

- `runtime_gpu_release_fact.py`: `_installed_native`는 원래 설치/Root/descriptor/manager/kernel custody·claim 검사를 공유하고 `_armed_native`만 기존 live kernel/timer를 검사한다. 공통 권한·불변 journal/outbox는 유지한다.
- agent `runtime_gpu_fence_fact.py`: immutable Retired Close에서만 concrete `inspect_retired_end`와 전후 installation 검사를 사용한다. live 실패 fallback이나 caller positive는 없다.
- evidence `runtime_gpu_fence_fact.py`: v2 Retired/null readback·원래 end identity와 기존 strict retired proof를 결속한다. v1 live 원래 digest replay·기존 effective_until/false 회계 flags는 유지한다.
- 신규 `test_runtime_gpu_retired_fence.py`41개. 관련6파일230/690 phase/exit0·정적4·설명 문장만 후속 정정(실행 로직 동일)·source2102/다른2098 보존이다. 실제 pilot/GPU·전체 시험0이며 source-S1/독립 반환/LWS 정산 결속이 다음이다.

## v0.829 후속 이력 — 같은 cgroup FD의 양성 삭제 표시

[계약·실제 범위](../../design/original-cgroup-deleted-end.md) · [증거](../../evidence/original-cgroup-deleted-end-2026-10-22.json).

- `runtime_kernel_end.py::cgroup_end`: legacy nlink0 유지·원래 cgroup2/inode/owner/mode와 정확한 held FD magiclink의 삭제 표시를 전후 대조한다. live는 원래 경로/empty events 유지, 마지막 FD/owner/group/original/policy도 확인한다. wire/회계/새 권위0이다.
- 신규 `test_runtime_cgroup_deleted_end.py`23개·기존 kernel-end fixture1보정. 관련7파일253/759 phase/exit0·정적4, 실제 Spark 자기 cgroup/제한 자식의 원래 pidfd·Empty/Retired·경로/FD 교체 거절은 kernel-object 구성요소이며 GPU/fence/S1/정산 수용이 아니다.
- source2101 중 생산1/기존TEST1/신규TEST1 외2098·보호 자료/옛106+91 보존·전체0·설치 image829 미반영이다. 다음은 original claim/current·원래 driver/end/fence·실제 source-S1/중앙 정산 결속이다.

## v0.829 후속 이력 — runtime 신원과 host kernel birth parser 분리

[계약·실제 범위](../../design/host-census-kernel-birth.md) · [증거](../../evidence/host-census-kernel-birth-2026-10-22.json).

- `oci_deadline.py`: 공통 raw 검증 분리·`host_start_ticks` 추가. 같은 stat의 유효 PF_KTHREAD일 때 비-PID1 tick0을 보존하며 generic `start_ticks`의 기존 거절은 유지한다.
- `runtime_gpu_mappings.py`, `runtime_gpu_allocation_end.py`, `runtime_gpu_kernel_custody.py`: original host cut/허용 전/종료 census에만 host parser를 연결한다. observer/runtime 신원·journal/회계·새 권위는 바꾸지 않는다.
- 신규 `test_runtime_host_start_ticks.py`42개. 최종 관련8파일429/1287 phase/exit0·정적4, 실제 Spark major195/499 task2132/FD51230/VMA113338·전후 cut 동일은 metadata 수용이며 physical/S1/정산이 아니다. source2100/다른2095·보호 해시 보존·전체0·설치 image829 미반영이다.

## v0.829 후속 이력 — 원래 host task cut의 제품 공유

[계약·비용·한계](../../design/host-census-membership.md) · [증거](../../evidence/host-census-membership-2026-10-22.json).

- `runtime_gpu_mappings.py`: 고정 `/proc`의 bounded `host_task_inventory`. 원래 PID/TID·birth/cgroup·구성 대조, 비공개 오류이며 device 효과/자동 재시도/authority0이다.
- `runtime_gpu_kernel_custody.py`, `runtime_gpu_allocation_end.py`: 같은 inventory를 허용 전/종료 FD/VMA 검사 전·중·인프라 현재성 검사 후 대조한다. mid-read 소멸을 exit로 skip하지 않는다. 기존 결과/journal·current/kernel guard는 유지한다.
- 신규 `test_runtime_gpu_census_membership.py`32개·기존 fixture2개 보정. 관련6파일341/1023 phase/exit0·정적4, 실제 child/pidfd1은 제한 proc fixture이며 full host/GPU가 아니다. source2099/다른2093·보호 해시 보존·전체0·설치 image829 미반영이다. 적격 Root/descriptor·독립 end/fence·실제 source-S1/정산은 남는다.

## v0.829 후속 이력 — 고정 finite queued kernel과 종료 실패 사례

[계약·실제 범위](../../design/queued-kernel-exit-qualification.md) · [증거](../../evidence/queued-kernel-exit-qualification-2026-10-22.json).

- `scripts/cuda_stream_completion_fixture.py`: 명시 `kernel=True, queued=True`의 고정4M LCG·CPU callback0·4096값 전체 대조. 기본19/kernel23 ABI와 기본 형식은 유지하고 queued만 attribute 포함24 ABI다. attribute17은 알려진0/1 정보이며 unknown은 context 전에 거절한다. ACK 중 완료를 허용하고 원래 PID/thread 정리·모든 false 권위를 유지한다. 장치 시작/exit 때 계속 실행을 event600에서 추정하지 않는다.
- `tests/test_cuda_queued_kernel_fixture.py`: 신규24개. 독립 예상값·watchdog0/1·unknown/잘못된 선택·누락 symbol·native 실패/단회 cleanup·현재 철회·ACK 완료 경쟁·원래 자식 exit86/부모 EOF다. 기존72와 최종96/288 phase·정적4/exit0이며 수정 전94/실제 GPU와 합산하지 않는다.
- 실제 정상/실패는 기존48hook/80map/227FD/동일16KiB·자기 cgroup의 단일 Raw31씩이다. 생산 package867·기존 decoder·회계·driver/backend·wire 변경0이며 source-S1/physical/LWS 정산 수용이 아니다.

## v0.829 후속 이력 — 같은 Raw의 Root별 관측 요약

[계약·실제 경계](../../design/kernel-root-free-capture.md) · [증거](../../evidence/kernel-root-free-capture-2026-10-22.json).

- `rm_root_free_decode.py`: 기존 `RootBinding`을 상속하는 불변 `RootObservation`과 같은 decoder가 검증한 RX 객체 참조. 원래 invocation/private 세대·고유 TX/RX에 결속하며 typed RX/기대 consumer/성공 consumed RX 관측을 분리한다. 기존 unresolved와 inherited firmware/physical/accounting false, 최종 current를 유지한다. wire·회계·센서 추가0이다.
- `test_rm_root_free_decode.py`: 기존 양성 강화와 신규9회귀. 다른 private·누락/늦은/중복 poll·중복 TX/RX·RPC/parameter 비영 status·최종 current 철회를 구분한다. 합성 새 Raw만 변형하며 실제 저장 Raw는 바꾸지 않는다.
- `test_root_free_s1.py`, `test_root_free_delivery.py`: 원래 COMMIT 뒤 객체 동일성과 관측 요약/false 권위·기존 API/archive exact Raw/중앙 회계 보존. **최종 관련8파일127 수집·실행·통과/381 phase·실패·오류·skip0·exit0·정적4**이며 지정9파일 중231 deselect/신규9·기준65/후보16·18을 구분한다.
- 실제 kernel/원래 native capture는 기준4785ea4의 기존 도구·profile을 사용했다. 새 decoder의 같은 원문 CPU 재해석은 제품 source-S1/새 live current가 아니다. image829 미반영이다.

## v0.829 후속 이력 — opt-in CUDA kernel 구성요소 시험

[계약·실제 범위](../../design/cuda-kernel-qualification.md) · [증거](../../evidence/cuda-kernel-qualification-2026-10-22.json).

- `scripts/cuda_stream_completion_fixture.py`: `run(..., kernel=True)`의 고정 PTX·4096uint32 출력·module/함수/launch/unload4 ABI, 원래 context/stream/event/16KiB·pid/thread 소유·현재성·불확실 cleanup 단회 소비. 기본 `kernel=False`의19 ABI/memset과 기존 결과 계약은 유지한다. 실제 runner가 대상/library를 먼저 고정하고 원래 child pidfd를 GPU 전에 보유해야 하며 import 자체는 CUDA를 로드하지 않는다.
- `tests/test_cuda_kernel_completion_fixture.py`: 신규21개 합성 회귀. module/launch/unload 오류·데이터 불일치·현재 철회/checkpoint 유실·원래 pending child exit86/부모 EOF·잘못된 선택/누락 symbol·기본 ABI 보존. 기존 stream51과 합친72/216 phase가 최종 관련 수다. 실제 Spark kernel1회/4096값·정리는 별도 증거이며 제품 source-S1/physical/fence/정산 권위가 아니다.

## v0.753 이력 — 실제 요청 포착에서 발견한 root 형태 보정

- [실제 component/보정/잔여](../../design/gsp-root-request-actual-capture.md)·[봉인 증거](../../evidence/gsp-root-request-actual-capture-2026-10-19.json).
- `gsp_allocation_origin.decode_snapshot`: 기존 ABI/current/CAS 결과 검사·client/count/length/reserved와 false 권위를 유지하면서 parent/object/class 모두0인 NV01_ROOT 요청만 추가 보존한다. 다른 선언/emitter/초기 map·loader·Free binding·중앙 회계는 불변이다.
- `tests/test_gsp_allocation_origin.py`: 실제 비밀 없는 root shape 양성3/경계 거절7,224byte 상한/완료 기록 동결/false 권위. 실제 Spark 수집은 별도 private 증거이며 합성 시험을 source 인증으로 표시하지 않는다. 다음은 원래 source/S1/기존 relay의 실제 결속이다.

## v0.752 이력 — 공식 GSP/V6 readonly 실제 경로

- [실제 opt-in/잔여](../../design/gsp-v6-readonly-actual-preflight.md)·[봉인 증거](../../evidence/gsp-v6-readonly-actual-preflight-2026-10-19.json): 생산/TEST source1751은 불변·새pytest0이다.
- `scripts/runtime_first_driver_probe.py::probe_execution`: 실제 GSP/V6 옵션을 함께 전달해 GSP readonly→V6 readonly→필수 ALL2 거절을 확인했다. production 함수/반환을 대체하지 않고 parent profiler에서 exact 두 함수의 안전한 call/return만 관찰했다.
- `gsp_origin_trace.preflight`·`runtime_target_driver_preflight.preflight`와 관련8모듈은 실제 설치/현재 SHA가 같았다. v751 actor1bytes 차이는 생성0으로 구분했으며 새 hook/S1/source·latest whole 설치0이다. 다음 추가 OS-copy2hook capture 승인과 원래 source/전체 독립 증거·사용자LWS/비영 정산 수용이 남는다.

## v0.751 이력 — 원래 actor terminal cleanup handoff

- [재현/구현/실제 제한](../../design/actor-terminal-cleanup-handoff.md)·[봉인 증거](../../evidence/actor-terminal-cleanup-handoff-2026-10-19.json): 새 권위가 아닌 기존 같은 actor/S1 정리 인계 보정이다.
- `runtime_target_driver_actor.py`의 `origin_call`/`_exchange`: mutex 안에서 원래 identity를 재검사하고 finished/선언 trace 모두 close면 같은 thread를 join해 terminal 결과만 반환한다. live mailbox·FD-thread `_run`/나머지9메서드는 AST 불변이며 새 FD/스레드·관측·프로필/회계기0이다.
- `tests/test_gsp_actor_port.py`·`tests/test_runtime_gsp_actor.py`: 실제 로컬 종료 경쟁·finally 대기·불확실 정리 false·payload/재arm 거절과 signed S1 Planned/Raw/cleanup을 신규16건으로 검사한다. 관련274통과/전체22438수집만·kernel/GPU는 TEST·실제 source/capture/LWS/전체 physical/정산 수용은 남는다.

## v0.750 이력 — 실제 IPC와 기존 diagnostic/physical 거절 회귀

- [실제 공유/정리/잔여](../../design/rm-cuda-ipc-sharing.md)·[봉인 증거](../../evidence/rm-cuda-ipc-sharing-2026-10-19.json): 기존 v749 prefix의 고정 RM probe와 CUDA library로 자기2context/2MiB IPC·byte 일치·memSharedDuped 증분/정리 순서를 실제 검증했다. 새 생산 모듈/authority/회계기0이다.
- `tests/test_runtime_rm_cuda_lifecycle_contract.py`: 두 역할 교환×4단계 합성8건을 추가했다. owner0/import잔여·import정리/owner잔여·Free0/context잔여는 diagnostic clear 거절, 양쪽 USER0도 physical 승격 거절·입력/기존 ioctl 이력 불변이다. 실제 GPU 공유를 원래 observer 신원으로 채택하지 않는다.
- `runtime_rm_driver.user_clients_clear`·`runtime_gpu_driver.physical_declaration`와 기존 중앙 경로는 변경하지 않았다. 신규8 포함 관련210통과/전체22422수집만이며 원래 source/S1·독립 전체 end/fence·사용자LWS/비영 정산은 남는다.

## v0.749 이력 — 현재 source의 새 ARM 설치·공식 entry 검증 위치

- [새 설치/실제 actor/다음](../../design/current-arm-offline-preflight-install.md): 생산/TEST source1751은 불변이다. 기존 build/prepare/install 도구로 wheel7·fresh ARM3·770payload capsule을 만들고 새 prefix에 단회 설치했다. 기존 모듈/import 경로를 임시 driver로 대체하지 않는다.
- `scripts/install_runtime_pilot_inputs.py`·`prepare_runtime_pilot_inputs.py`·`build_runtime_daemon_overlay.py`: 기존 공식 source walk·whole payload/native38 결속·exclusive 새 prefix/원래 host Python·offline 설치를 그대로 사용했다. CLI27/새14모듈·정리 뒤770SHA는 실제 ARM이다.
- `scripts/runtime_first_driver_probe.py`의 공식 entry: 새 설치에서 GSP import 부재가 해소됐고 기존 승인 helper에서는 ALL status2·부모FD 복원이 확인됐다. 설치 Pod의 EPERM1/init999는 별도 actor 거절이며 권한을 늘리지 않았다. 사용자GPU/S1/전체 end/fence/정산 수용은 남는다.

## v0.748 이력 — 공식 preflight의 metadata 프로세스 분리

- `scripts/runtime_first_driver_probe.py`: 기존 low-level ALL probe는 그대로 유지하고 공식 entry만 isolated exec/순서 current RPC·닫힌 오류/결과·EOF/actual exit0·자기 Popen 정리로 연결한다. 부모 current 객체/lock은 child로 넘기지 않는다.
- `scripts/runtime_original_native_frame.py`: 이미 검증한 같은 capsule code를 preflight namespace에 결속한다. journal/driver namespace의 타입 명시 외 기존 기동/정산 경로는 유지한다.
- `tests/test_runtime_first_driver_process.py`: 실제 local exec/socket·TEST ELF retained-FD·반복/동시/fork/현재성/프로토콜/기동 실패23건. 기존35 ABI/GSP 순서 TEST는 low-level에 명시적으로 직접 연결한다.
- [최종252통과/22414수집·실제 제한·다음 티켓](../../design/nvml-preflight-process-lifetime.md): Spark 직접 격리 port의 FD 복원과 ALL status2 거절은 실제지만 구형 설치 GSP 모듈 부재·전체 공식 기동/사용자GPU/정산 수용은 별도다.

## v0.747 이력 — CUDA 단계의 기존 diagnostic 계약 회귀

- `tests/test_runtime_rm_cuda_lifecycle_contract.py`: observer/infrastructure×4단계8건·신원2×memory6필드12건의 합성 회귀. 비영 diagnostic clear 거절/모두0은 digest만·모든 physical 승격 거절이다. 실제 CUDA를 부르지 않고 생산 코드 변경0·기존 source1749불변이다.
- [실제 CUDA component·합성/로컬 분리·다음 티켓](../../design/rm-cuda-memory-visibility.md): 실제 GB10 context/16KiB HtoD/DtoH는 private 고정 fixture이며 신규20/관련202통과와 별개다. 원래 source/S1/사용자 LWS·전체 end/fence/정산을 수용한 backend가 아니다.

## v0.745 이력 — 기존 Free-copy 세션의 프로세스 소유권

- `gsp_free_diagnostic.py`: 원래 PID 고정·state/observe/finish 잠금 전 검사·current callback 전후 검사·foreign 예외/GAP 변경 거절. 같은 PID의 mutex/CAS·정확 재전송은 유지한다. 새 physical/backend/회계기나 wire schema가 아니다.
- `test_gsp_session_owner.py`: 실제 fork의3operation×locked/unlocked6건, decode 전/후 callback fork2건. 자식 fresh session RX는 GAP, 부모는 원래 상태와 정상 RX 처리 능력을 유지한다.
- [실제 재현·기존 선언/ARM 바이트 대조·다음 수용](../../design/gsp-free-session-process-owner.md): 관련570통과/전체22371수집만·actual cluster/GPU/DB/정산0이다. 원래 source/실제 제한 capture·지원 driver ALL/독립 전체 증거는 별도 수용한다.

## v0.744 이력 — Free 복귀 CFG와 실제 ARM load-only

- `gsp_free_copy_program.py`: 모든 return 경로 뒤의 unreachable jump1개만 제거했다. entry bytes·도달 CFG·읽기/기존 CAS/phase/권위 조건은 유지한다.
- `test_gsp_program_cfg.py`: LD_IMM64 continuation을 제외하고 조건 양쪽 edge의 도달 가능성을 확인하는 TEST 전용 회귀7건이다. 커널 verifier나 source/physical 인증기가 아니다.
- [actual ARM/실패·대조 기록](../../design/gsp-arm-load-verifier.md): 기존 승인 helper의5template load-only·초기Free return182거절/보정수용·FD 정리와 관련530통과를 구분한다. 기존 raw/회계 경로는 변경하지 않았다. 다음 원래 source/module/S1 아래 실제 제한 capture/driver ALL·독립 전체 증거/사용자GPU·정산은 별도다.

## v0.743 이력 — 공식 observer 선언/기동과 worker 안전 전달

- `runtime_gsp_observer.py`: recovery와 같은 순수 descriptor validator·원래 bootstrap/등록/source/key/epoch/S1 결속·worker 별 기존 outbox open/close·로컬 복사/명시적 flush. 네트워크 동안 metadata lock을 잡지 않는다.
- `runtime_gpu_host_execution.py`, `runtime_member_resolution.py`, `runtime_gsp_origin.py`: 닫힌 `gsp_observer`를 기존 GSP opt-in에만 허용하고 공식 pending/independent/bound/complete 선언/hash에서 보존한다.
- `runtime_gpu_host_runtime.py`: 기존 bootstrap SHA/Open 뒤 relay 객체 pin/bind→같은 actor 설치→Begin/Ready local copy·파일 재검사 후 native Create. 미확정 객체는 대체하지 않는다.
- `runtime_target_driver.py`: Raw 뒤 local copy·typed `relay_gsp_origin`·모든 owned observing FD 정리 뒤 terminal prefix copy. `runtime_gsp_recovery.py`는 같은 descriptor validator만 재사용하며 원래 읽기 전용 복구는 유지한다.
- `test_gsp_official_observer.py`와 `test_gsp_origin_startup.py`: 신규23 포함 선언/완전 prepare wiring·실제 S1/actor/outbox·worker/fork/실패/재시작·새 `/tmp` API/ACK/archive/철회·비영 회계 불변 시험이다. kernel/driver·전송 어댑터는 TEST다.

[계약/잔여](../../design/gsp-official-observer-binding.md), [실제 최종 결과](../../design/status.md)를 따른다. 실제 ARM/원래 source/driver ALL·독립 전체 증거/사용자GPU·정산은 별도 수용한다.

## v0.742 이력 — 원래 GSP raw 복구·기존 전달 경로

- evidence의 `gsp_relay_binding.py`·`runtime_dispatch.py`: 기존 S1의 선택 `GSPRelayBound` 한 번·prospective Open/Ready/source/epoch/Pod/outbox/목적지 결속. 소비/실행 뒤 사후 결속·권위 상승을 거절하고 이전 replay shape를 유지한다.
- agent의 `runtime_gsp_observation.py`: 원래 publisher의 `bind()`와 기존 prefix 복사 공통 함수. `observation_outbox.py`의 `existing_writer()`는 기존 observer signer만 사용하며 keyless `existing_only=True` 계약은 바꾸지 않는다.
- `runtime_gsp_recovery.py`: 기존 `runtime_allocation_recovery.py` 읽기 전용 core의 동일 snapshot을 재사용하는 CLI. 기존 bootstrap/S1/lock 검증→원래 결속→기존 자격/파일 재검사→기존 raw 복사/headACK/archive다. 새 센서/epoch/source/table/회계기는 없다.
- `test_gsp_relay_binding.py`·`test_runtime_gsp_recovery.py`: 닫힌 계약과 실제 로컬 서명/SQLite/lock·응답 유실/재시작·새 `/tmp` PostgreSQL API/archive/철회·기존 비영 Credit 불변 시험이다. kernel/cgroup/driver는 TEST다.

[상세 계약과 잔여](../../design/gsp-original-raw-recovery.md), [실제 검증 결과](../../design/status.md)를 따른다. binder/CLI의 로컬 구현을 공식 설치물의 observer 결속이나 실제 ARM/GPU·물리 반환/정산 수용으로 표시하지 않는다.

## v0.741 이력 — 원래 actor와 공식 선언/설치

- `gsp_actor_port.py`와 `runtime_target_driver_actor.py`: 고정 typed operation·요청별 rendezvous·같은 actor의 owned FD/실패 격리. S1/authority callback을 FD thread에서 실행하지 않는다.
- `runtime_gsp_origin.py`와 `runtime_target_driver.py`: threaded 원래 capture·명시적 `retain_gsp_origin`·exact-owner terminal `_dispose`. 기존 local-thread/strict coverage/불변 S1를 유지한다.
- `runtime_gpu_host_execution.py`, `runtime_member_resolution.py`, `runtime_gpu_host_runtime.py`: 고정 `gsp_origin_observation` 선언·같은 actor 선택·durable Open 후/native Create 전 설치·원래 실패 객체 보존.
- `gsp_origin_trace.py`와 `scripts/runtime_first_driver_probe.py`: 예약 전 읽기 전용 module/symbol/traceable 대조. 주소를 버리고 필수 ALL 검사를 계속 수행하며 verifier/실제 권위로 승격하지 않는다.
- 신규 TEST4파일은 actor/서명 S1/공식 시작 순서/사전 호환성·실패/경쟁/재시작·정리를 구분한다. 실제 kernel/pt_regs/GPU 입력은 TEST다.

[상세 계약](../../design/gsp-original-actor-install.md), [최신 실제 결과/다음 작업](../../design/status.md)을 따른다. 실제 ARM/verifier·기존 source 전달·미복사 S1 recovery·전체 allocation/end/fence/중앙 비영 정산은 별도다.

## v0.740 이력 — GSP 원문과 기존 관측 전달

- evidence의 `gsp_observation.py`: 별도 닫힌 진단 schema·내부 서명/범위/원문/prefix 검증. `runtime_gsp_diagnostic.py`의 공유 continuation을 재사용하며 native Begin의 전체 S1 custody 검사를 대체하지 않는다.
- agent의 `runtime_gsp_observation.py`: 원래 recorder/전체 S1→기존 `ObservationOutbox`로 같은 서명 원문만 복사. key 없는 existing-only outbox 재전송과 기존 archive remote를 그대로 쓴다.
- server의 `adapters/postgres/observations.py`: 같은 source lock/원자 receipt·head에서 NRI/GSP 혼용 거절·bounded prefix·불변 Conflict. 새 DB schema/table/회계기는 없다.
- 신규 `test_gsp_observation.py`, `test_gsp_observation_ingest.py`, `test_runtime_gsp_observation.py`: 닫힌 계약·실제 새 `/tmp` DB/API·원래 signed S1/SQLite·응답 유실/재시작/정산 불변성. kernel/GPU 입력은 TEST다.

[최신 결과/다음 티켓](../../design/status.md), [상세 계약과 실제 수용 경계](../../design/gsp-observation-relay.md)를 먼저 따른다. 공식 actor/실제 ARM·원래 키 독립 인증/전체 allocation/end/fence/사용자GPU·중앙 비영 정산 수용은 아직 아니다.

## v0.706 이력 — 원전수 실패2 보존·보정 main 통합

검토와 커밋 후 재검토를 거쳐 **e4917da main 정상 fast-forward 통합 완료**다. branch/main source1711 SHA·이전 검증 원문과 보존45·SQL001..062/uv.lock을 대조했다. [실제 통합 기록](../../evidence/v0706-main-integration-2026-10-17.json). 통합은 새 시험 통과·제품 배포가 아니며 CRI 원인 미확정/보정 source 전수 미실행·첫 배포판 미완료를 유지한다.

[실제 종료 대조](../../evidence/integrated-regression-failure-audit-v0706-2026-10-17.json). 원래 main629/source1710 전수는 **21490 수집/21490 call 실행/21490 종료·21488 통과/2실패·오류/skip0**, 실제 coordinator exit1로 종료했다. 8개 worker와 raw collection/report/JUnit ID·source1710 전후SHA를 독립 대조했다. 긴 V4 두 항목도 재시작 없이 실제 통과했지만 보정 source의 새 통과나 성능 보장으로 소급하지 않는다. **종료된74763은 다시 poll/재시작하지 않는다.**

gRPC 종료 표현은 v705 TEST 보정·관련170건으로 확인했으나 보정 source 전수는 미실행이다. CRI line194 실패의 원인은 아직 미확정이며 v706 실패 계약 관련73건·추가 문맥 진단을 원래 실패 해결로 표시하지 않는다. [계약과 다음 개발/시험](../../design/installed-finish-uncertainty-v0706.md). 정확한39파일 순서는 원본629의 독립 작업트리/session48746에서 진단 중이고 main 소스를 읽는 전수와 분리한다.

통합된 보정 source1711은 기존 v706 관련 source와 같고 전체681파일 **21492개는 수집만·새 전수 실행/통과0**이다. 이번 통합 완료 기록은 문서만 변경했다. 원래 실패/과거 소스 통과·단독/진단 결과를 새 전수에 가산하지 않는다. SQL001..062/uv.lock·원본11/보존45·native·서명 원문/dump·oldGap/Unknown180을 보존하며 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 독립39파일 순서 진단의 실제 실패 위치로 CRI 원인을 보정한다. 현재 실패가 남은 동안 후보 승격이나 전수 반복을 하지 않는다. 그 뒤 고정 보정 source 새 전수→새 공식 offline 배포물/설치자 검토→같은 build의 독립 allocation/end/fence/전체 inventory/host FD-VMA·같은 실제 user GPU/S1/raw/archive/headACK/current·기존 중앙 비영 정산/다중노드→동일 설치P2/P3/RC다. 완료한 OS/설치 반복·Unknown 소급 해제0이다.

## v0.706 이력 — 설치된 Finish 불확실 오류 계약 검증

[계약·원인 미확정·LOCAL/실제 구분](../../design/installed-finish-uncertainty-v0706.md). 같은 설치 Go client→원래 owner/factory의 Finish ACK 손실·다른 요청 digest 거절을 신규2건으로 검증했다. 원래 node/journal·게시 원문/inode·시도1·native/GPU 실행0·같은 helper 재요청 거절을 확인했다. 일반 오류를 native 거절 확인으로 인정하지 않으며 기존 양성 시험의 기대값·생산/fixture/CLIENT·제한 시간·권한·회계 변경0이다.

최종 관련5파일 **73 수집/73 call 실행/73 종료/73 통과·신규2·실패/오류/skip0**, collection/report/JUnit exact·source1711 전후SHA/기존 v705 source1710 불변이다. 정적9개 관문·mypy680 오류0이며 새 전체681파일 **21492개는 수집만·전수 실행/통과0**이다. 단독2·관측 harness24·이전170·main 부분 통과를 합산하지 않는다.

main 원전수는 알려진 실패2건을 보존한 같은 실행이다. CRI의 원래 line194 실패 원인은 **미확정**이며 별도 정상 재현은 보정 증거가 아니다. 이번은 실패 계약 TEST 보강이지 원래 실패 해결이 아니다. main 소스/HEAD를 바꾸지 않으며 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 원래 전수 실제 종료·모든 실패 대조와 CRI 원인 보정→source reader 종료 뒤 branch 통합→고정 보정 source 새 전수다. 이어 새 공식 배포물·독립 allocation/end/fence/전체 inventory/host FD-VMA·같은 실제 user GPU/S1/raw/archive/headACK/current·기존 중앙 비영 정산/다중노드·동일 설치P2/P3/RC다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.705 이력 — deadline 취소 경합의 TEST 보정

[계약·진단/실제 구분](../../design/grpc-deadline-cancellation-oracle-v0705.md). 원래 main 전수에서 deadline 기대값 대신 CANCELLED/RST8이 나온 실패1건을 보존했다. 같은 원래 생산 소스의 별도12회 진단에서 두 표현을 모두 관측하고 전송 오류1회·loss latch·실행 open·효과/호출 증가0·재시도 거절을 확인했다. 고정 grpc-go1.78.0의 deadline RST_CANCEL 경로와 일치한다. TEST 두 함수만 두 종료 표현을 정확히 허용하고 먼저 안전 상태를 검증하도록 보정했다. 생산 코드·fixture/CLIENT·timeout·권한·회계 변경0이다.

최종 관련6파일 **170 수집/170 call 실행/170 종료/170 통과·신규0·실패/오류/skip0**, collection/report/JUnit exact·source1710 전후SHA/기존1708 불변·mypy680 포함 정적9개 관문 통과다. 전체680파일 **21490개는 수집만·보정 source 전수 실행/통과0**이다. 진단12와 원래 main 부분 통과는 가산하지 않는다. 원래 main의 실패1건 전수는 아직 실행 중이며 새 결과로 소급 통과 처리하지 않는다. 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/정산0·첫 배포판 미완료다.

12경로 최종 검토10개 관문·private116/이전138·176개 SHA·보존45개·생산/fixture/timeout 불변도 확인했다. 다음 **CI/P1-O3:** 원래 전수 실제 종료·실패 대조→main 통합→고정 보정 source 새 전수다. 이어 새 공식 배포물·설치자 검토, 같은 build의 독립 allocation/end/fence/전체 inventory/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·backup/restore·RPO/RTO·runbook·RC다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.704 이력 — 새 journal 단일 replay·main 통합

[구현·LOCAL/실제 구분](../../design/fresh-journal-single-replay-v0704.md). shared journal이 같은 새 원문을 두 번 replay하던 중복만 제거했다. 모든 호출의 새 원문 읽기·완전한 서명/한도/현재 binding 검사와 append의 기존 prospective 검증·SQL은 유지한다. 상태/권한 캐시·ELF 해시 생략·새 회계기0이다. 최종 관련17파일 **540 수집/540 call 실행/540 종료/540 통과·신규15·실패/오류/skip0**, 원래 collection/report/JUnit ID 일치다. 신규15의 수정 전13통과/2실패·보정 후15통과는 별도 기록하며 합산하지 않는다. source1710/기존1708 불변·mypy680 포함 정적14개 관문 통과다. 전체680파일21490개는 **수집만·새 소스 전수 실행/통과0**이다.

원래 e93 전수는 **21468 수집/call/종료·21466 통과/2실패·오류/skip0**으로 끝났다. 두 실패는 v703에서 보정한 패키지 경계·정확한 참조 목록이다. 원래 긴 V4 항목도 재시작 없이 통과했으나 새 소스 통과/성능 보장으로 소급하지 않는다. 별도 한도 진단·현재성을 no-op으로 바꾼 합성 호출 모델의 수용 채택0이다. 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/실제 정산0·첫 배포판 미완료다.

검토10개 관문·커밋 후 재검토를 거쳐 **b935c2f main 통합 완료**다. 통합 source1710과 검증 branch SHA·private176/이전138·SQL001..062/uv.lock/보존45개를 대조했다. 문서 작성 시점 새 전수 통과0이며, 준비된 원래677파일 순서+신규3파일/22건의 새 전수를 별도로 실행한다. 이전 관련/원전수 통과를 가져오지 않는다.

다음 **CI/P1-O3:** 고정 보정 소스21490건 전수다. 이어 같은 build의 독립 allocation/end/fence/전체 inventory/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·backup/restore·RPO/RTO·runbook·RC다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.703 이력 — 영수증 포트·참조 목록

[구현·LOCAL/실제 구분](../../design/settlement-receipt-port-v0703.md). 애플리케이션의 DB 직접 참조를 기존 repository 포트로 옮기고 같은 UoW 연결의 원래 중앙 reconciler를 재사용했다. 검토된 직접 참조 TEST 목록은 정확한 상대경로3개만 가산해7→10으로 갱신했으며 scanner/CVE·권위 판정은 변경하지 않았다. 같은 Git 저장소의 분리 작업트리에서 관련16파일 **360 수집/360 call 실행/360 종료/360 통과·신규7·실패/오류/skip0**, source1709 전후SHA/기존1703 불변·mypy680 포함14 gate 통과다. 새 전체679파일 **21475개는 수집만·새 소스 전수 실행/통과0**이다. 원래 main의 source1707/HEAD/깨끗한 상태와 진행 중 전수는 별도로 보존하며 통합은 종료 대조 후다. 환경 오류 시도·private 후보·이전 소스 통과는 합산하지 않는다. 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/실제 정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 원래 전수의 실제 종료·모든 실패를 대조한 뒤 수정 branch를 통합하고 고정 보정 소스의 전수를 새로 실행한다. 이어 같은 실제 user GPU/독립 allocation·end·fence·전체 inventory·host FD-VMA/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3/RC다. OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.702 이력 — bootstrap 제어 예외 보존·전수 대기

[구현·LOCAL/실제 구분](../../design/bootstrap-control-flow-v0702.md). CPU 서비스 생성자가 원래 정리 후 KeyboardInterrupt/SystemExit까지 일반 bootstrap 거절로 감싸던 경로를 보정했다. 기존 creator lease처럼 제어 예외는 같은 객체로 전파하고 일반 오류 비공개 처리·현재 권한·CAS·원래 close/drain·소비 lease는 유지한다. 실제 고정 source 관련10파일 **327 수집/327 call 실행/327 통과·신규6·실패/오류/skip0**, 원래 collection/report/JUnit ID 일치·source1707 전후SHA/기존1705 불변·mypy680 포함14 gate 통과다. 이전 source 순서 재현273통과·분리 후보6통과는 합산하지 않는다. 최신 전체677파일 **21468개는 수집만·전수 실행/통과0**이다. 원래 CPU publication 거절과 과거 RPC bootstrap 실패의 역사적 원인은 미확정이다. 제품690/마지막 수용694·새 배포/GPU/정산0·후보697 철회·첫 배포판 미완료를 유지한다.

다음 **CI/P1-O3:** 커밋 고정 source21468건을 새로 전수 실행하고 원래 CPU publication/bootstrap 거절의 문맥·단계 증거를 대조한다. 관측 만료만으로 재시작하거나 부분 통과로 후보를 승격하지 않는다. 대기 중인 전달 범위와 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3/RC가 남는다. OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.701 이력 — 타입 계약·재생 보정, 전수 미통과

[구현·LOCAL/실제 구분](../../design/type-contract-replay-repair-v0701.md). 전체 타입 오류178건/29파일을 기존 범위·억제 변경 없이 보정했다. 원래23프로파일188 BPF 출력·8개 MRO/메서드 소유자를31개 시험으로 고정했다. TEST FD 번호 재사용·CLI 정책 시계와 V5/V6 두 번째 서명 관측의 graph 참조 누락을 보정했다. 최종 관련10선택 **244 수집/244 call 실행/244 통과·신규37·실패/오류/skip0**, source1706 전후SHA/기존1672 불변·mypy680 포함14 gate 통과다. 최신 전체676파일 **21462개는 수집만·전수 실행/통과0**이다. 이전 전수는21456 수집/16969통과/3실패, 다음 전수는21460 수집/6653통과/3실패에서 중단했다. CPU metadata/서비스 bootstrap 거절은 원인 미확정이며 단일·파일·16회 반복 통과가 원본 실패를 대신하지 않는다. 실제 제품690/수용694·새 배포/GPU/정산0·후보697 철회 유지·첫 배포판 미완료다.

다음 **CI/P1-O3:** 원래 CPU metadata/서비스 bootstrap 거절의 순서·문맥/단계 진단과 원인 보정→고정 source 전수 완주를 우선한다. 전수 통과 전 새 후보를 승격하지 않는다. 대기 중인 전달 범위와 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 사용자 여정/복구→P3/RC가 남는다. 완료한 OS/설치를 반복하거나 oldGap/Unknown을 소급 해제하지 않는다.

## v0.700 이력 — 실제 original OCI wire 호출 계약 보정

[구현·LOCAL/실제 구분](../../design/original-oci-real-wire-contract-v0700.md). 전체 CI 점검에서 실제 GPU pre-store OCI 호출의 keyword-only sandbox_id/원래 정책 누락과 CPU 공통 메서드 서명 불일치를 확인해 보정했다. 느슨한 binder 대역을 실제 CRI wire 검증으로 교체하고 CPU GPU-only 입력·현재 wire/재전송·실패 latch 거절을 유지했다. 관련126파일 **4956 수집/4956 통과/0 skip·실패/오류0·신규21**·8개 비중복 shard·source1705 전후SHA/기존1698 불변이다. 전수 pytest는0이며 전체 mypy는180/31파일→178/29파일로 여전히 실패한다. 기존 후보697은 알려진 결함으로 승격 보류·설치자 허용 철회·원문 산출물 보존이며 재빌드0이다. 실제 제품690/마지막 수용694·새 actual GPU/배포/정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 남은29파일178건의 타입 계약을 검사 범위/오류 억제 변경 없이 한 묶음으로 보정하고 고정 source 전수 회귀를 수행한다. 이후 새 보정 후보를 준비한다. 후보697을 보정된 것처럼 재표기하거나 승격하지 않는다. 대기 중인 전달 범위 응답과 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3/RC가 남는다. 완료한 OS/설치 반복·부분 metadata 권위 승격·과거 Gap/Unknown 소급 해제0이다.

## v0.699 이력 — V6 후보 release-only 설치자 LOCAL 준비

[구현·LOCAL/실제 구분](../../design/v6-release-installer-readiness-v0699.md). 공식 release-only CAS 설치자의 닫힌 목록에 검토된 후보697 한 개만 추가했다. 응답 유실·재시작/멱등성·same-schema/archive/non-release 보존·마지막 target 경쟁·쓰기 사이 권한/boot/namespace 상실 및 미검토696/698/개행 거절을 검증했다. 관련14파일 **643 수집/643 실행/643 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1704 전후SHA 일치/기존1702 불변·전체0이다. 기존 후보697의 payload756/ARM 전체 입력과 v698 private91 SHA가 일치해 재빌드0이다. LOCAL/TEST이며 실제 제품690/마지막 수용694·공급/배포/host/GPU/정산0·첫 배포판 미완료다.

다음 **P1-O3/R2:** 대기 중인 데이터 전달 범위 응답을 확인하고 같은 build의 exporter/peer 마지막 참조·전역 core hook 영향을 검증한다. 준비된 공식 V6 후보와 새 불변 ARM 설치를 같은 원래 capture에 연결하며 설치만 반복하지 않는다. 전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 metadata 권위 승격·과거 Gap/Unknown 소급 해제0이다.

## v0.698 이력 — 통합 V6 offline 후보·ARM capsule LOCAL 준비

[구현·LOCAL/실제 구분](../../design/v6-offline-candidate-inputs-v0698.md). 고정 sourcee1bcd81의 통합 V6를 wheel7·새 image697/비특권 RO CPU·756-payload ARM native3/v6 capsule에 묶어 검증했다. import39/CLI27/의존31·source1704 SHA·도구161/upstream1409·기존6이미지/host 설치물을 보존했다. 이번은 문서만 변경·신규 pytest/전체0이며 v697 관련3865 고유 항목 통과·신규/확장75는 참조만 한다. 실제 제품690/마지막 수용694·ARM 실행/host 설치/재배포/새 hook/GPU/정산0이다. 데이터 전달 미응답·ALL/RM USER 및 부분 metadata 반환 거절·oldGap/Unknown180 보존·첫 배포판 미완료다.

다음 **P1-O3/R2:** 대기 중인 데이터 전달 범위를 해결한 뒤 같은 build의 exporter/peer 마지막 참조와 전역 core hook 영향을 검증하고, 준비된 공식 V6 image/39-module 새 불변 설치물을 같은 원래 capture에 연결한다. 설치만 반복하지 않는다. preexisting/pool/deferred/firmware·전체 inventory/독립 end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/빌드 반복·과거 Gap/Unknown 소급 해제0이다.

## v0.697 이력 — exporter 원래 capture·S1·128pin 복구

[구현·LOCAL/실제 구분](../../design/exporter-original-capture-v0697.md). exporter 관측을 명시적 V6의 원래 grant 전 capture·5-port actor·서명 S1·128개 원래 pin·keyless RO 복구에 연결했다. V5 import→SGT→DMA는 재사용하고 별도 RM_exports/4hook만 추가한다. 공개 ABI/ops의 예약 전 RO preflight와 실제 시작 재검사를 유지하며, raw native state와 보고 메서드를 분리했다. 공식 fresh-install import는37→39이다. 관련 **3865 고유 항목 수집/실행/최종 통과·신규·확장75**·실패/오류/skip0·collection/JUnit exact다. 초기10shard의 TEST 기대값1 보정 뒤 해당 파일·공유 fixture 소비 파일33개를 재검증해 대체했다. 보정 source1704 전후SHA/다른1703 불변·기존1683 불변이며 초기 실패/반복·예비 결과는 합산하지 않는다. 이번은 LOCAL/TEST이며 새 실제 hook/GPU/원문 공급/정산0·제품 마지막 image690/수용694·전체 회귀0·첫 배포판 미완료다.

다음 **P1-O3/R2:** 기존 데이터 전달 범위의 미응답 확인 후 같은 build의 exporter/peer 마지막 참조·전역 core hook 영향을 공식 V6/39-module 설치물의 원래 capture와 함께 실제 검증한다. preexisting/pool/deferred/firmware·전체 inventory/독립 end/fence/host FD-VMA→같은 실제 사용자 GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 metadata 권위 승격·완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

코드: [원래 lifecycle](../../../packages/agent/src/gpu_platform_agent/runtime_target_driver.py), [원래 actor](../../../packages/agent/src/gpu_platform_agent/runtime_target_driver_actor.py), [pin/RO 복구](../../../packages/agent/src/gpu_platform_agent/runtime_target_trace_pins.py), [예약 전 RO preflight](../../../packages/agent/src/gpu_platform_agent/runtime_target_driver_preflight.py). 시험: [V6 S1·pin·owner 상실](../../../tests/test_runtime_target_exported_capture.py), [여섯 전체 이력](../../../tests/test_runtime_exported_resource_pin_reader.py).

## v0.696 이력 — 원래 exporter-private 세대·양성 파괴 관측

[구현·LOCAL/실제 구분](../../design/export-private-generation-v0696.md). 원래 NVIDIA exporter의 공개 ops/priv 신원과 성공 생성→같은 세대 kfree 복귀를 연결하는 명시적 관측을 구현했다. callback 조기 복귀·FD/프로세스 종료는 해제로 세지 않는다. 기존 세대 CAS/불변 이력/owned FD를 재사용하고 V1~V5·ALL/RM USER 거절·S1/중앙 회계를 보존한다. 실제 Spark 공개 BTF와 bpftool 선언의56/16/48 배치를 대조했으며, 새 hook/GPU/S1/물리 반환/정산 수용은0이다. 관련 **3585 수집/3585 실행/3585 통과·신규150**·8개 비중복 shard·collection/JUnit exact다. TEST fixture 보정 뒤 core2818 재검증/다른1701 SHA 불변·최종 source1702 전후SHA 일치/기존1692 불변·전체0이다. 예비 실패/통과·계획 중단한 단일 capture는 합산하지 않는다. 실제 제품 image690/마지막 수용694와 구분하며 첫 배포판 미완료다.

다음 **P1-O3/R2:** 같은 build의 exporter 양성 파괴·peer 참조와 전역 kfree 관측 영향을 검증하고, 적격 보정 묶음으로 원래 grant 전 capture/actor/S1/pin 복구를 연결한다. preexisting/pool/deferred/firmware·지원 전체 inventory/독립 end/fence/host FD-VMA→같은 실제 사용자 GPU/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 관측의 반환 권위 승격·완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

코드: [공개 ABI/원래 factory](../../../packages/agent/src/gpu_platform_agent/runtime_rm_export_private.py), [기존 세대 trace 재사용](../../../packages/agent/src/gpu_platform_agent/runtime_rm_resource_graph.py), [권위 없는 계약](../../../packages/evidence/src/gpu_platform_evidence/runtime_rm_export_private.py). 시험: [export 세대/실패/경쟁](../../../tests/test_runtime_rm_export_private.py), [공개 BTF/FD](../../../tests/test_runtime_export_public_abi.py).

## v0.695 이력 — 원래 live anchor/member 종료 경쟁 보강

[구현·LOCAL/실제 구분](../../design/original-anchor-member-end-v0695.md). 원래 live end의 `/proc` 1회 열거가 늦은 fork/exit 자식을 놓칠 수 있음을 재현하고, 같은 원래 cgroup FD/pidfd에서 anchor 단독·자식 subtree의 양성 empty를 host FD/VMA census 전후 확인하도록 보강했다. retired end·wire·중앙 usage/release/원장/Credit·ALL/RM USER 거절은 그대로다. 관련13파일 **527 수집/527 실행/527 통과·신규56**·경고3·실패/오류/skip0·collection/JUnit exact·source1698 전후SHA 일치/기존1694 불변·전체0이다. 예비 재현/TEST mode 오류·좁은114 통과는 합산하지 않는다. LOCAL/TEST 증거이며 새 actual host/GPU/배포/정산0·제품 마지막 실제 image690/v694·Unknown/oldGap 보존이다. 첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원 driver 전체 inventory·독립 end/fence/host FD-VMA의 적격 경로를 검증하고, 보정 묶음이 고정된 뒤 공식 offline 설치물/같은 실제 사용자 GPU·S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit을 수용한다. ALL 미지원·RM USER-only 거절을 부분 관측으로 우회하지 않는다. 이어 지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/V5 설치/owner 상실 반복·중복 회계기·oldGap/Unknown 소급 해제0이다.

코드: [원래 member 검사](../../../packages/agent/src/gpu_platform_agent/runtime_kernel_end.py), [기존 live-end 연동](../../../packages/agent/src/gpu_platform_agent/runtime_gpu_kernel_custody.py). 시험: [FD/경쟁/복구](../../../tests/test_runtime_anchor_only.py), [late fork/end 연동](../../../tests/test_runtime_gpu_allocation_end.py).

## v0.694 이력 — 공식 V5 원래 pin·owner 상실·SGT/DMA 관측

[설계·실제/LOCAL 구분](../../design/installed-v5-owner-loss-acceptance-v0694.md). 설치된 공식 V5에서 원래115 pin/38hook/153trace FD를 생성하고 owner의 실제 pidfd 종료 뒤 같은 영수증을 RO 복구했다. 자기16KiB NO_MAP/import의 원래 SGT→DMA 사슬을 관측했으며 최종 미연결 DMA0/SGT0·양성 완결 import/SGT/DMA 사슬1이다. 명시적115pin 종료·자기230이름 부재·원래 Pod/정책 UID 정리·기존 capsule21/source196 SHA·제품690 Ready4/사용자 TLS/Unknown180을 확인했다. 관련11파일 **430 수집/430 실행/430 통과·신규0**·경고2·source1697 불변·전체0이다. 이번 관측을 과거 V4 입력의 소급 증명이나 전체 반환/사용자 S1/비영 정산 권위로 삼지 않는다. 첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원 driver의 전체 inventory와 독립 end/fence/전체 host FD-VMA 실행 가능성을 검증하고, 이번 V5 사슬을 포함한 exporter-peer/preexisting/pool/deferred/firmware 범위를 기존 physical fact issuer에 적격화한다. ALL-driver 미지원·RM USER-only 거절을 부분 typed metadata로 우회하지 않는다. 같은 실제 user GPU/raw/archive/headACK→기존 중앙 비영 usage/원장/Credit·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/설치/단순 owner 상실 반복·새 회계기·oldGap/Unknown 소급 해제0이다.

## v0.693 이력 — ARM offline 설치·공식 V5 import 수용

[설계·실제/LOCAL 구분](../../design/arm-offline-v5-host-acceptance-v0693.md). 준비된754-payload V5 ARM capsule을 Spark의 새 불변 prefix에 공식 offline 설치하고 dependency31/CLI27/원래 pause archive·핵심 import37 SHA·V5 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID 정리·후속 부재 확인 후 원래 RO helper에서 같은 설치를 재검증했다. 기존 prefix20/source196 SHA·제품690 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap을 보존했다. 제품/설치자/시험 코드 변경0·관련8파일 **350 수집/350 실행/350 통과·신규0**·경고2·실패/오류/skip0·source1697 전후SHA 일치/전체0이다. observer/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V5의 원래 actual capture/115pin/owner 상실·DMA 입력 출처를 fresh build/target/current 권한·hook/map/pin/FD 영향 대조 후 검증하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 원래 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 V5 설치/OS·불필요한 source 등록 반복과 oldGap/Unknown 소급 해제0이다.

제품 코드 변경 없음: [기존 공식 offline 설치자](../../../scripts/install_runtime_pilot_inputs.py), [설치/layout 시험](../../../tests/test_runtime_pilot_install.py), [V5 import 회귀](../../../tests/test_release_resource_imports.py).

## v0.692 이력 — V5 후보 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](../../design/v5-candidate-pilot-acceptance-v0692.md). 고정 제품 source75d4796/image690을 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import37 SHA·사용자 API TLS GET·멱등 재검증을 수용했다. 개발692는 검토된690 literal/관련 시험만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인·원래 서버 exit0/listener 종료이며 이미지/원문은 보존한다. 관련14파일 **619 수집/619 실행/619 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1697 전후SHA 일치/기존1695 불변·전체0이다. ARM V5 capsule은 LOCAL 준비만·host 설치/actual V5 hooks/GPU/비영 정산0이다. Unknown180/예약/Credit·oldGap/RM USER 및 V5 metadata-only 반환 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 준비된 V5 ARM capsule을 fresh 동일 범위 대조 후 새 불변 prefix에 공식 설치/import37하고 원래 actual V5/pin115/owner 상실·DMA 입력 출처·exporter-peer/preexisting/pool/deferred/firmware·current/end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한690 공급/OS·구 prefix 덮어쓰기·과거 Gap/Unknown 소급 해제0이다.

코드: [공식 CAS 설치자](../../../scripts/update_release_pilot_runtime.py). 시험: [응답 유실·권한·경쟁·non-release 보존](../../../tests/test_update_release_pilot_runtime.py).

## v0.691 이력 — 통합 V5 offline 후보·ARM capsule LOCAL 준비

[구현·LOCAL/실제 구분](../../design/v5-offline-candidate-inputs-v0691.md). 고정 source75d4796의 통합 V5를 wheel7·새 image690/비특권 RO CPU·754-payload ARM native3/v6 capsule에 묶어 검증했다. import37/CLI27/의존31·source1697 SHA·도구161/upstream1409·이전5이미지/기존 설치물을 보존했다. 이번은 문서만 변경·신규 pytest/전체0이며 v690의 관련1925 수집/실행/통과를 새 실행으로 합산하지 않는다. 실제 제품684/마지막 수용688·ARM 실행/host 설치/재배포/observer/GPU/정산0이다. oldGap/Unknown180/예약/Credit·RM USER 및 V5 metadata-only 반환 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** image690를 기존 release-only CAS 설치자에서 검토하고 fresh 동일 target/권한/영향을 기존 승인과 대조해 공식 공급·import·같은 설치 CPU 기동·새 불변 ARM prefix import를 수용한다. 이어 원래 actual V5/pin115/owner 상실·DMA 입력 출처·exporter-peer/preexisting/pool/deferred/firmware·원래 current/end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/독립 SGT 재포장·구 prefix 덮어쓰기·과거 Gap 소급0이다.

## v0.690 이력 — 원래 import→SGT→DMA capture·복구

[구현·LOCAL/실제 경계](../../design/original-import-sgt-dma-capture-v0690.md). 전향적 SGT backing 세대를 DMA 진입/복귀에 연결하고 명시적 V5의 원래 capture·actor·signed S1·115pin/RO owner 상실 복구를 구현했다. 모호성·재사용/늦은 연결·부분 시작/pin/Ready 응답 유실·권한/이력 경쟁·재시작을 거절한다. 기존 V1~V4/bytecode16·중앙 경로 보존·공식 import closure33→37이다. 관련32파일 **1925 수집/1925 실행/1925 통과·신규175**·4 shard 경고 총8회·실패/오류/skip0·collection/JUnit exact다. TEST2 보정 뒤 core1799 재검증/이전 core는 미합산·생산 포함 나머지1695 불변·기준1676 불변·전체0이다. 실제 kernel/GPU·설치/재배포·중앙 정산0·제품684/마지막 실제 수용688이며 첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 통합 V5의 고정 source로 공식 후보·전체 ARM capsule을 준비하고 fresh 지원 build/target/current 권한·증가분(hook4/map5/pin13/FD17)을 기존 승인과 대조한다. 같은 새 불변 설치의 import37·원래 actual V5/pin115/owner 상실·양성 세대 사슬로 DMA 입력1의 출처를 판별한다. exporter-peer/preexisting/pool/deferred/firmware·원래 current/end/fence/전체 host FD-VMA 적격화→같은 실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/설치 반복·부분 metadata 권위 승격·oldGap/Unknown 소급 해제0이다.

새 위치: agent/evidence의 `runtime_rm_imported_resource_graph.py`, agent `runtime_rm_resource_history.py`·`runtime_target_driver_trace.py`·`runtime_target_driver.py`·`runtime_target_driver_actor.py`·`runtime_target_trace_pins.py`, evidence capture/pin 계약 및 server `release_install_probe.py`다. V4 기본과 중앙 회계 경로를 유지한다.

## v0.689 이력 — 원래 import→SGT 등록 세대 연결

[구현·LOCAL/실제 경계](../../design/original-import-sgt-registration-v0689.md). 고정 NVIDIA580.178.04 공식 archive/file4를 대조하고, 공개 nv_register_sgt/nv_unregister_sgt의 원래 import→등록 신원을 세대 CAS·보존 history·양성 해제로 연결했다. 진입 import stamp의 복귀 재검사·미관측/늦은 주소 연결 거절·partial native 정리·sticky 관측 실패를 구현했다. 기존 V4 resource bytecode12/wire·중앙 경로 보존, 새 경로의 실제 kernel/GPU·설치·S1/pin 통합0이다. 관련23파일 **1501 수집/1501 실행/1501 통과·신규137**·경고2·당시 source1692 전후SHA 일치다. 새 TEST만 서식 변경 후 AST동일/나머지1691 SHA불변·137 수집/실행/통과를 별도 재검증했으며 두 실행을 합산하지 않는다. 기존1684 불변·전체0이다. 실제 제품684/마지막 수용688이며 DMA 입력1의 실제 원인·전체 반환/정산·첫 배포판은 미완료다.

다음 **P1-O3/R2:** 원래 import→SGT→DMA 전체 사슬의 전향적 backing 세대·모호성/해제/재사용 경쟁을 구현하고 새 명시적 capture/actor/pin/RO-owner-loss profile에 묶는다. 통합 후 같은 지원 build의 실제 원래 관측으로 DMA 입력1 출처를 판별한다. 독립 SGT만 재포장/재배포하지 않는다. exporter-peer/preexisting/pool/deferred/firmware·current/end/fence/전체 host FD-VMA 적격화→같은 실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드/ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.688 이력 — 공식 V4 원래 pin·owner 상실 복구 수용

[설계·실제/LOCAL 구분](../../design/installed-v4-owner-loss-acceptance-v0688.md). 설치된 공식 V4에서 원래102 pin을 생성하고 owner의 실제 pidfd 종료 뒤 같은 영수증을 RO 복구했다. 자기16KiB NO_MAP/import 참조 유지→양성 page free1/DMA unmap2/import release1과 OS154/RW2 종료·오류0을 관측했다. 명시적102pin 종료·자기204이름 부재·원래 Pod/정책 UID 정리·기존 capsule20/source196 SHA·제품684 Ready4/사용자 TLS/Unknown180을 확인했다. 관련7파일 **118 수집/118 실행/118 통과·신규0**·경고2·source1689 불변·전체0이다. DMA 입력1 미연결·전체 반환/실제 사용자 S1/중앙 비영 정산은 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 V4에 남은 미연결 DMA 입력1의 원래 import/backing 출처와 exporter-peer/preexisting/pool/deferred 범위를 규명하고 세대·실패/경쟁/재시작 시험으로 보강한다. 같은 원래 current/end/fence/전체 host FD-VMA와 적격화한 뒤 실제 user GPU/raw/archive/headACK→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수로 진행한다. 완료한 OS/설치/단순 owner 상실 반복·균형 counter의 반환 권위 승격·oldGap/Unknown 소급 해제0이다.

## v0.687 이력 — 보정 ARM offline 설치·공식 V4 import 수용

[설계·실제/LOCAL 구분](../../design/corrected-arm-offline-v4-host-acceptance-v0687.md). 준비된750-payload V4 ARM capsule을 Spark의 새 불변 prefix에 공식 offline 설치하고 dependency31/CLI27/원래 pause archive·핵심 import33 SHA·V4 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID 정리·후속 부재 확인 후 원래 RO helper에서 같은 설치를 재검증했다. 기존 prefix19/source196 SHA·제품684 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap을 보존했다. 제품/설치자/시험 코드 변경0·관련8파일 **322 수집/322 실행/322 통과·신규0**·경고2·실패/오류/skip0·source1689 전후SHA 일치/전체0이다. observer/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V4의 원래 actual capture/pin/owner 상실을 fresh build/target/current 권한·hook/map/pin/FD 영향 대조 후 검증하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 원래 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 V4 설치/OS·불필요한 source 등록 반복과 oldGap/Unknown 소급 해제0이다.

제품 코드 변경 없음: [기존 공식 offline 설치자](../../../scripts/install_runtime_pilot_inputs.py), [설치/layout 시험](../../../tests/test_runtime_pilot_install.py), [V4 import 회귀](../../../tests/test_release_resource_imports.py).

## v0.686 이력 — V4 후보 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](../../design/corrected-v4-candidate-pilot-acceptance-v0686.md). 고정 제품 sourcef42659a/image684을 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import33 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발686는 검토된684 literal/관련 시험만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인, 원래 서버 exit0/listener 종료·이미지/원문 보존이다. 관련14파일 **581 수집/581 실행/581 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1689 전후SHA 일치/기존1687 불변·전체0이다. 보정 ARM V4 capsule은 LOCAL 준비만 완료·host 설치/GPU0이다. Unknown180/예약/Credit·oldGap/RM USER-only release 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 준비된 V4 ARM capsule을 fresh 동일 범위 대조 후 새 불변 prefix에 공식 설치/import하고, 원래 V4 actual capture/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한684 공급/OS·자기 컴포넌트 실험 반복과 oldGap/Unknown 소급 해제0이다.

코드: [공식 CAS 설치자](../../../scripts/update_release_pilot_runtime.py). 시험: [응답 유실·권한·경쟁·non-release 보존](../../../tests/test_update_release_pilot_runtime.py).

## v0.685 이력 — 콜백 보정 V4 offline 후보 준비

[구현·LOCAL/실제 구분](../../design/corrected-v4-offline-candidate-inputs-v0685.md). 고정 source f42659a의 콜백 보정을 새 wheel7·image684/RO CPU·전체750-payload ARM native3/v6 capsule에 묶어 검증했다. import33/CLI27/의존31·source1689 SHA·도구161/upstream1409·기존350/657/675/680 이미지·원문을 보존했다. 이번은 문서만 변경·신규 pytest/전체0이며 같은 source의 v684 관련631 수집/실행/통과를 새 실행으로 합산하지 않는다. 실제 제품은680/마지막 ARM 설치v683·보정의 host 설치/재배포/observer/GPU/정산0이다. oldGap/Unknown180/예약/Credit·RM USER-only 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 보정 image684를 기존 release-only CAS 설치자에서 검토하고 같은 승인 범위의 fresh 권한/target 대조 후 공식 공급·import/CPU 기동·새 불변 ARM prefix 설치/import를 수용한다. 이어 실제 V4 선언/pin102/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA→같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/펌웨어·구 capsule 재설치/덮어쓰기·개인 overlay·과거 Gap 소급0이다.

## v0.684 이력 — V4 선언 거절·소유 callback 결함 보정

[설계·실제/LOCAL 구분](../../design/v4-owned-generation-callback-fix-v0684.md). 실제 설치 V4 actor가 start 뒤 pin 선언에서 거절되어 원래 선언/known pin·GPU 작업은0이었다. 원래 exec terminal1과 자기 pin204이름 부재·원래 Pod/정책 UID 정리·mount/기존 prefix18/source196 보존을 확인했다. 생산 세대 pack에 없는 current를 TEST 대역만 제공한 결함을 native 계약으로 재현하고 OS/RW 소유 trace callback 대조로 수정했다. 제품은 아직 sourcecf9b2d3/image680이며 보정의 실제 재배포/102pin·owner 상실 수용은0이다. 관련16파일 **631 수집/631 실행/631 통과·신규6**·경고2·실패/오류/skip0·source1689 전후SHA 일치/기존1684 불변·전체0이다. 이전 중단/예비 결과는 합산하지 않는다. 제품680 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap/RM USER-only 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 보정 source를 고정해 공식 후보/전체 ARM capsule을 공급하고 같은 승인 범위에서 실제 V4 선언·pin/owner 상실을 다시 검증한다. 구 설치물 덮어쓰기/개인 overlay·과거 Gap 소급0이다. shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA→같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다.

코드: [소유 OS/RW callback 대조](../../../packages/agent/src/gpu_platform_agent/runtime_target_trace_pins.py). 시험: [native 인터페이스·foreign/missing·102pin](../../../tests/test_runtime_target_resource_pins.py).

## v0.683 이력 — ARM offline 설치·공식 V4 import 수용

[설계·실제/LOCAL 구분](../../design/arm-offline-v4-host-acceptance-v0683.md). 준비된750-payload V4 ARM capsule을 Spark의 새 불변 prefix에 공식 offline 설치하고 dependency31/CLI27/원래 pause archive·핵심 import33 SHA·V4 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID 정리·후속 부재 확인 후 원래 RO helper에서 같은 설치를 재검증했다. 기존 prefix18/source196 SHA·제품680 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap을 보존했다. 제품/설치자/시험 코드 변경0·관련8파일 **322 수집/322 실행/322 통과·신규0**·경고2·실패/오류/skip0·source1689 전후SHA 일치/전체0이다. observer/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V4의 원래 actual capture/pin/owner 상실을 fresh build/target/current 권한·hook/map/pin/FD 영향 대조 후 검증하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 원래 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 V4 설치/OS·불필요한 source 등록 반복과 oldGap/Unknown 소급 해제0이다.

제품 코드 변경 없음: [기존 공식 offline 설치자](../../../scripts/install_runtime_pilot_inputs.py), [설치/layout 시험](../../../tests/test_runtime_pilot_install.py), [V4 import 회귀](../../../tests/test_release_resource_imports.py).

## v0.682 이력 — V4 후보 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](../../design/v4-candidate-pilot-acceptance-v0682.md). 고정 제품 sourcecf9b2d3/image680을 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import33 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발682는 검토된680 literal/관련 시험만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인, 원래 서버 exit0/listener 종료·이미지/원문 보존이다. 관련14파일 **571 수집/571 실행/571 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1689 전후SHA 일치/기존1687 불변·전체0이다. ARM V4 capsule은 LOCAL 준비만 완료·host 설치/GPU0이다. Unknown180/예약/Credit·oldGap/RM USER-only release 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 준비된 V4 ARM capsule을 fresh 동일 범위 대조 후 새 불변 prefix에 공식 설치/import하고, 원래 V4 actual capture/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한680 공급/OS·자기 컴포넌트 실험 반복과 oldGap/Unknown 소급 해제0이다.

코드: [공식 CAS 설치자](../../../scripts/update_release_pilot_runtime.py). 시험: [응답 유실·권한·경쟁·non-release 보존](../../../tests/test_update_release_pilot_runtime.py).

## v0.681 이력 — V4 offline 후보·ARM capsule LOCAL 준비

[구현·LOCAL/실제 경계](../../design/v4-offline-candidate-inputs-v0681.md). 고정 source cf9b2d3의 wheel7·잠금 의존31·payload750/import33/CLI27을 새 offline AMD image680/비특권 RO CPU smoke로 검증했다. 같은 전체 payload750의 ARM native3·v6 capsule을 새 `/tmp` stage에서 검증했고 기존 도구161/upstream1409·base/657/675·prefix/원문을 보존했다. ARM 실행/host 설치/cluster·DB/observer/GPU/정산0·실제 제품675 마지막 수용v678이다. 이번 repo는 문서만 변경·신규 pytest/전체0이며 기존 동일 runtime source1689 SHA의 v680 관련1151 수집/실행/통과는 새 실행으로 합산하지 않는다. oldGap/Unknown180·Credit/예약·RM USER-only release 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 검토된680 release literal/현재 권한·같은 target를 기존 승인과 대조해 공식 공급/import·같은 설치 CPU 기동·새 불변 ARM prefix import를 수용하고, 원래 V4 실제 attach/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·복구/RPO·RTO/runbook/RC·고정 source 전수다. 로컬 포장 성공을 권위로 올리거나 완료한675/OS/빌드를 반복하지 않는다.

## v0.680 이력 — 원래 typed 자원 capture·signed S1·pin 복구

[구현·LOCAL/실제 경계](../../design/original-resource-capture-recovery-v0680.md). 명시적 V4에만 page/contiguous/DMA/import graph를 grant 전 원래 capture·actor·signed S1·pin102/RO owner 상실 복구에 연결했다. live/RO 공통 decoder와 두 전체 이력 대조·현재 권한·원래 object/zero-miss를 유지한다. partial attach·Ready/부분 pin 응답 유실·동시 호출·private 이력 경쟁·재시작을 검증했으며 새 observer 재기동/과거 Gap 소급0이다. 기존 V1~V3/bytecode·중앙 usage/release/원장/Credit·RM USER-only release 거절은 보존한다. 관련28파일 **1151 수집/1151 실행/1151 통과·신규131**, 경고2·실패/오류/skip0·source1689 전후SHA 일치/기존1666 불변·전체0이다. 예비 오류/실패는 최종에 합산하지 않는다. 실제 observer/GPU/원격host/운영DB 접근·재배포0·cluster GET-only에서 원래 UID/boot·Spark Ready·제품runtime4 Ready/image675 확인이다. 제품 마지막 실제 수용v678·Unknown180/oldGap 변경0·첫 배포판 미완료다.

다음 **P1-O3/R2:** V4 import33의 새 공식 후보·ARM capsule과 원래 V4의 실제 supported-build attachment/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 end/fence/전체 host FD-VMA와 함께 적격화한다. 이어 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·복구/RPO·RTO/runbook/RC·고정 source 전수다. 부분 graph를 반환 권위로 올리거나 완료한 OS/capsule/source 등록을 반복하지 않는다.

## v0.679 이력 — typed page/DMA/import 세대 보존·전향적 graph

[구현·LOCAL/실제 경계](../../design/typed-resource-generation-graph-v0679.md). system/contiguous page·DMA map·DMA-BUF import의 성공 publication/양성 free 복귀를 세대 CAS·보존 이력으로 묶었다. DMA backing은 map 진입 당시 종류/세대만 고정하고 복귀에 재검사해 늦은 주소 연결·재사용 혼동을 차단한다. 부분 setup 실패는 원래 FD를 정리하고, owner·scope·map·16hook 관측 실패는 sticky 거절하며 원래 owner의 명시적 close까지 FD를 보존한다. 재시작/재채택0이다. 기존56 bytecode·V1/V2/V3 S1·중앙 usage/release/원장/Credit·RM USER-only release 거절을 유지한다. 관련27파일 **1623 수집/1623 실행/1623 통과·신규265**, 경고2·실패/오류/skip0·source1679 전후SHA 일치/기존1675 불변·전체0이다. 예비 sandbox270 setup error는 최종에 합산하지 않는다. 실제 observer/GPU/원격host/cluster/운영DB 접근·재배포0·제품675 마지막 실제 수용v678·Unknown180/oldGap 변경0·첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 전향적 typed graph를 원래 grant 전 capture·actor·signed S1·pin/owner 상실 복구에 연결하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성과 원래 end/fence/전체 host FD-VMA를 검증한다. 이어 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수다. 부분 graph를 반환 권위로 올리거나 완료한 OS/capsule/source 등록을 반복하지 않는다.

## v0.678 이력 — 새boot/V3 source binding CAS·세대 회수 수용

[설계·실제/LOCAL 구분](../../design/current-boot-v3-source-binding-v0678.md). 같은 Spark source ID4개/principal/device/project를 유지해 새boot·745-payload manifest binding을 기존 중앙 CAS2→3으로 갱신했다. 공식 material/v2 prepare→register/exact replay→빈 FIRST outbox를 사용하고, 정리 후 원래 RO helper에서 current4·중앙 session/raw/ACK0·직전 epoch 자격4개의401·원래168파일 SHA/새28파일을 확인했다. 기존 공개 CA 재사용·관리자 자격은 격리 Pod emptyDir에만 전달·원래 UID 정리/부재 확인이다. 제품675 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap 유지다. 관련7파일 **440 수집/440 실행/440 통과·신규4**·경고2·실패/오류/skip0·source1676 전후SHA 일치/기존1675 불변·전체0이다. 등록/빈 outbox는 GPU·fence/물리 반환·정산 권위가 아니다. RM USER-only release 거절은 유지하며 첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원 target의 shared/import/export/preexisting/pool/deferred/DMA 완전성을 원래 end/fence/완전 host FD-VMA와 묶어 적격 반환 producer를 통합·검증한다. RM 부분 목록·V3 import/등록/균형 counter를 반환 권위로 승격하지 않는다. 이어 같은 실제 사용자 GPU/S1/current/raw/archive/headACK→기존 중앙 비영 정산·지원 다중노드 학습·추론/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수다. 필요 없는 capsule/binding 반복과 oldGap/Unknown 소급 해제0이다.

기존 코드: [material/CAS](../../../packages/agent/src/gpu_platform_agent/runtime_allocation_material.py), [FIRST](../../../packages/agent/src/gpu_platform_agent/runtime_allocation_source_install.py). 신규 시험: [세 epoch 보존/응답 유실/stale CAS](../../../tests/test_runtime_material_rotation.py).

## v0.677 이력 — ARM offline 설치·공식 V3 import 수용

[설계·실제/LOCAL 구분](../../design/arm-offline-v3-host-acceptance-v0677.md). 준비된745-payload ARM capsule을 Spark의 새 불변 prefix에 공식 설치하고, dependency31/CLI27/원래 image·핵심 import28 SHA·V3 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID로 정리하고 원래 RO helper에서 같은 설치를 다시 열어 검증했다. 기존 prefix17/source168·제품675 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap 보존이다. 기록 파일 이름 충돌 뒤 설치 재실행 없이 완전 readback으로 결과를 확인했다. 개발677은 오래된 AST 동일성 시험을 보정하고 원래 검사 보존의 가산 검증1개를 추가했다. 관련7파일 **286 수집/286 실행/286 통과·신규1**, 경고2·실패/오류/skip0·source1676 전후SHA 일치/기존1675 불변·전체0이다. daemon 시작/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V3 profile을 fresh node/source binding·원래 실행 권한과 연결해 같은 실제 사용자 GPU/S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 완료한 capsule 재설치·자기 컴포넌트 반복·oldGap/Unknown 소급 해제0이다. 지원 다중노드 학습·추론/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수로 이어간다.

코드 변경 없음: [공식 offline 설치자](../../../scripts/install_runtime_pilot_inputs.py). 보정/신규 시험: [역사·보강 AST와 가산 검사](../../../tests/test_runtime_pilot_install.py).

## v0.676 이력 — 후보675 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](../../design/runtime-candidate-pilot-acceptance-v0676.md). 고정 제품 source8d66ad3/image675를 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고, 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import28 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발676은 설치자 allowlist/TEST만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인, 이미지/원문은 보존했다. 관련13파일 **525 수집/525 실행/525 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1676 전후SHA 일치/기존1674 불변·전체 회귀0이다. ARM native3/745-payload capsule은 LOCAL 준비만 완료·host 설치/GPU0이다. Unknown180/예약/Credit·oldGap 유지·첫 배포판 미완료다.

진단 glob 실수로 임시 artifact 전송 bearer의 Secret 원문이 도구 출력에 포함됐다. 원래 서버 exit0·listener 종료·원래 Secret UID 정리/부재를 확인했고 해당 bearer/서버 재사용0이다. 제품/OIDC/Rancher 자격과 별개이며 비밀 값은 문서·Git에 기록하지 않는다.

다음 **P1-O3/R2:** 준비된 ARM capsule을 새 불변 prefix로 설치/import 검증한 뒤 공식 V3 profile·같은 실제 사용자 GPU/S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 완료한675 공급·자기 컴포넌트 실험 반복/oldGap·Unknown 소급 해제0이다. 다중노드 학습·추론/진척·ETA/중지·drain→같은P2 사용자 여정/복구→P3 장애·복구/runbook/RC·고정 source 전체 회귀로 이어간다.

코드: [공식 release-only CAS 설치자](../../../scripts/update_release_pilot_runtime.py). 시험: [응답 유실·재시작·현재 권한·UID 경쟁·non-release 보존](../../../tests/test_update_release_pilot_runtime.py).

## v0.675 이력 — V3 설치 import closure·고정 후보 검증

[설계·LOCAL/설치 구분](../../design/release-generation-import-closure-v0675.md). 기존 공식 설치 probe의 닫힌 import 목록에 V3의 지연 로딩 의존13개를 추가해 핵심28개를 실제 import·fresh 경로/원문 SHA·같은 wheel의 단일 regular member로 검증한다. 재귀 plugin/CLI main 탐색·GPU/host/DB port 호출·새 회계/권위는 없다. wheel7·새 venv의 import28/CLI27을 확인했지만 개발 dependency bridge이며 완전 offline 수용과 구분한다. 고정 source8d66ad3의 새 offline AMD 후보675를 network=none/pull=false로 빌드하고 비특권/RO/no-host-mount CPU smoke에서 payload745·import28·CLI27/의존31을 검증했다. config-ID는 registry digest가 아니며 기존 base/657 이미지·원문을 보존했다. 관련8파일 **271 수집/271 실행/271 통과·신규92**·경고2·실패/오류/skip0·collection/JUnit exact·source1676 전후SHA 일치/기존1674 불변·전체 회귀0이다. 실제 제품657·Unknown180/예약/Credit 유지(마지막 live 확인674)·첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 후보의 지원 ARM host import/공식 V3 실행 profile과 같은 설치 실제 사용자 GPU·원래 S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 제품657 재공급·컴포넌트 귀속 실험 반복·import 성공의 실행/반환 권위 승격·oldGap/Unknown 소급 해제0이다. 이어 다중노드 학습/추론·진척/ETA·중지/drain→같은 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수다.

코드: [기존 공식 설치 probe](../../../packages/server/src/gpu_platform/entrypoints/release_install_probe.py). 시험: [V3 의존 누락·교체·재시작·wheel 신원](../../../tests/test_release_generation_imports.py).

## v0.674 이력 — 원래 세대 capture·pin·owner 상실 복구

[설계·실제/LOCAL 구분](../../design/original-generation-capture-recovery-v0674.md). 보정된 OS/RW 세대 이력을 명시적 V3 capture·원래 actor·signed S1 Start/intent/known/Ready·pin50·읽기 전용 복구에 연결했다. V1/V2 wire·기존56 bytecode·중앙 usage/release/원장/Credit은 보존한다. 실제 original actor의 pidfd 종료 뒤 새 자기 RM3/UVM2·OS63/RW3 양성 생성/free·이전 세대26·오류/미종료0을 같은 pin에서 검증하고 명시적 planned stop으로 pin50/FD를 정리·원래 UID의 임시 Pod도 정리했다. 사용자 GPU·전체 target/물리 반환/fence·실제 사용자 S1/중앙 비영 정산 수용은 아니다. 관련43파일 **2646 수집/2646 실행/2646 통과·신규51**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1675 전후SHA 일치/기존1655 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** V3의 새 import closure를 포함한 후보 공급·실행 profile을 검증하고, 지원 target의 shared/import/export/preexisting/pool/deferred 전체 경계와 원래 S1/current/end/fence/완전 host FD-VMA를 연결해 실제 공식 사용자 GPU/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 제품657 재공급·단순 자기 귀속/owner 실험 반복·부분 ALL fallback·host-heap-zero 새 gate·oldGap/Unknown 소급 해제0이다. 이어 실제 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수다.

코드: [원래 lifecycle](../../../packages/agent/src/gpu_platform_agent/runtime_target_driver.py), [원래 pin/readonly reader](../../../packages/agent/src/gpu_platform_agent/runtime_target_trace_pins.py), [공유 history 소비](../../../packages/agent/src/gpu_platform_agent/runtime_rm_retained_history.py), [순수 snapshot 계약](../../../packages/evidence/src/gpu_platform_evidence/runtime_rm_generation.py). 시험: [V3 S1](../../../tests/test_runtime_target_driver_generation.py), [pin·복구](../../../tests/test_runtime_target_generation_pins.py), [순수 계약·UAPI](../../../tests/test_runtime_generation_snapshot.py).

## v0.673 이력 — 양성 free·세대 CAS 보정 실제 자기 probe 완결

[설계·실제/LOCAL 구분](../../design/rm-positive-free-correction-v0673.md). 공개 RW free 복귀를 원래 OS 관측에 반영하는 별도 명시적 보정 모드를 구현했다. 세대+상태 단일 word CAS와 write-once 신원/단조 stage 이력으로 key 삭제·과거 오류 지우기 없이 재사용/늦은 free 복귀를 구분한다. 최종 실제 정상175/SIGKILL174 생성·free 진입·free 복귀가 일치·오류/미종료0·이전 세대90/95 보존·두 전체 자기 probe terminal0/component 균형이다. GPU 계산·전체 target/물리 반환·S1·중앙 정산 수용은 아니다. 기존48 bytecode/과거 거절5·3/중앙 경로를 보존했다. 관련36파일 **2421 수집/2421 실행/2421 통과·신규122**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1670 전후SHA 일치/기존1663 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 보정된 세대/history를 기존 OriginalTargetDriverLifecycle·actor/pins·원래 S1 capture에 연결하고 지원 target의 shared/import/export/preexisting/pool/deferred 완전성과 owner 상실/경쟁/재시작을 검증한다. 단순 자기 귀속 실험 반복이나 component 균형의 물리 권위 승격0이다. 같은 원래 current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 진행하며 oldGap/Unknown 소급 해제0다.

코드: [단일 word CAS·write-once 이력](../../../packages/agent/src/gpu_platform_agent/runtime_rm_retirement_program.py), [보존 이력 소비·OS/RW 대조](../../../packages/agent/src/gpu_platform_agent/runtime_rm_retirement_trace.py), 기존 generator/composite/probe 재사용이다.
시험: [세대 재사용·늦은 free·경쟁/재시작/실패·원래 guard](../../../tests/test_runtime_rm_retirement_trace.py).

## v0.672 이력 — 원래 publication 세대·RW 양성 파괴 연결

[설계·실제/LOCAL 구분](../../design/rm-publication-generation-v0672.md). 원래 OS 성공 publication에만 private 단회 표식을 붙여 같은 RW 생성 frame/공개 반환/양성 free 복귀를 연결했다. 최종 실제 정상/SIGKILL 각각 실패 뒤 OS 행이 같은 원래 표식의 RW phase3과 연결1·RW 생성2/free2/오류0이다. 같은 module SHA의 기존 compiled free(kfree/vfree·os_free_mem call 없음) 근거와 대조했다. 단 실패 삽입과 뒤 조회의 원자성·전체 GPU 반환은 미입증이다. OS errors5/3와 terminal1 거절·원문을 보존했고 key 강제 삭제/정산 승격0·기존40 bytecode/중앙 경로 유지다. 관련35파일 **2299 수집/2299 실행/2299 통과·신규116**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1667 전후SHA 일치/기존1658 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 확인된 공개 typed free 경계를 원래 OS 수명 관측에 세대 안전하게 반영한다. lookup→delete를 CAS로 간주하지 않고 불변 실패 이력·재사용/겹침/누락/owner 상실/재시작·전체 target probe를 검증한다. 동일 귀속 진단 반복이 아니라 원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 진행한다. oldGap/Unknown 소급 해제0다.

코드: [단회 표식·공개 frame 연결](../../../packages/agent/src/gpu_platform_agent/runtime_rm_generation_program.py), [원래 map 단일 소유·stable 진단](../../../packages/agent/src/gpu_platform_agent/runtime_rm_generation_trace.py). 기존 generator/probe/OS 진단/typed RW와 정리를 재사용한다.
시험: [세대·실패/경쟁/재시작·FD 포트](../../../tests/test_runtime_rm_generation_trace.py).

## v0.671 이력 — 원래 OS 삽입 충돌·실패 위치 구분

[설계·실제/LOCAL 구분](../../design/rm-os-error-provenance-v0671.md). 원래 OS guard의 실패 위치·공개 helper errno·자기 map phase를 분리했다. 실제 정상/SIGKILL은 object-insert -EEXIST1·실패 뒤 같은 key 조회 phase1(mask2)과 nested_create4/2로 오류5/3이 정확히 나뉜다. 전체 probe는 둘 다 terminal1 거절이며, 기존 key를 지우거나 양성 반환/정산으로 올리지 않았다. 원래 자원 종류·해제 경로·세대 동일성·실제 오류 인과 순서는 아직 미입증이다. 기본36 bytecode/중앙 경로를 보존했다. 관련34파일 **2183 수집/2183 실행/2183 통과·신규106**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1664 전후SHA 일치/기존1657 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 같은 충돌 key/원래 세대를 기존 typed 양성 파괴·고정 binary의 공개 free 경로에 연결한다. RW-lock/cache·물리 잔존·free-return gap으로 추정하거나 map 강제 삭제로 통과시키지 않는다. 세대 안전한 실패/경쟁/재시작·전체 target/원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 이어간다. oldGap/Unknown 소급 해제0다.

코드: [고정 오류 edge/공개 code](../../../packages/agent/src/gpu_platform_agent/runtime_rm_os_error_program.py), [원래 OS snapshot·합계 대조](../../../packages/agent/src/gpu_platform_agent/runtime_rm_os_error_trace.py), 기존 generator/probe의 explicit opt-in이다.
시험: [TEST VM·errno/phase·native FD 포트·probe](../../../tests/test_runtime_rm_os_error_trace.py).

## v0.670 이력 — child import 양성·전체 OS guard 거절 보존

[설계·실제/LOCAL 구분](../../design/linux-dmabuf-child-import-v0670.md). 원래 자기 child가 수신 FD를 새 자기 root로 import하고 FD를 먼저 닫는 경로를 구현했다. 실제 정상/SIGKILL 두 순차 실행의 원래 typed 관측은 import1·page1·DMA2 유지→같은 import release1/page free1/unmap2·exact backing link1을 보였으나, 전체 probe는 원래 OS 오류5/3·entry/return 불일치로 둘 다 terminal1 거절이다. 실패를 성공/반환 권위로 올리지 않고 원문·원래 guard·36 bytecode·중앙 경로를 보존했다. 관련33파일 **2077 수집/2077 실행/2077 통과·신규89**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1661 전후SHA 일치/기존1654 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 원래 OS 오류5/3와 create-entry/return 불일치의 공개 ABI·중첩/반환 실패/세대 출처를 규명한다. ABA/cache/누수로 추정하거나 guard를 우회하지 않는다. 전체 target preexisting/pool/deferred/peer·exporter/observer 상실/경쟁/재시작→같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수다. 완료한 단순 child/자기 import 반복·oldGap/Unknown 소급 해제0다.

코드: [ReceivedDMABufImport](../../../packages/agent/src/gpu_platform_agent/runtime_rm_dmabuf_received_import.py), 기존 import/recipient/trace/shared probe의 opt-in 경로다.
시험: [수신 root·source·ACK·child namespace·whole-probe TEST](../../../tests/test_runtime_rm_dmabuf_received_import.py).

## v0.669 이력 — 다른 자기 process의 DMA-BUF 참조·양성 해제

코드: [OwnDMABufRecipient](../../../packages/agent/src/gpu_platform_agent/runtime_rm_dmabuf_recipient.py)와
기존 `runtime_rm_shared_probe.probe(recipient_exit=None)`의 opt-in 정상/강제 종료 경로다.
시험: [TEST process/socket·CPU memfd·whole-probe 실패](../../../tests/test_runtime_rm_dmabuf_recipient.py).
원래 reference/exporter·page/DMA trace·중앙 회계를 재사용하며 새 반환 authority는 없다.

[설계·실제/LOCAL 구분](../../design/linux-dmabuf-child-reference-v0669.md). 원래 자기 child 한 개에만 검증된 DMA-BUF FD를 전달하는 소유권·단회 전송·pidfd barrier를 구현했다. 실제 정상/강제 종료 두 순차 시험에서 부모 root2/일반FD/원본·복제exportFD 종료 뒤에도 child가 page1/DMA1을 유지했고, child 종료 뒤 같은 원래 page free1/unmap1·exact link1을 확인했다(오류/누락0·각60 trace FD/export2FD/child·socket·pidfd 정리). 종료만을 반환 증거로 쓰지 않는다. 원래 OS89/88/pending1·Incomplete/36 bytecode/중앙 경로 보존·전체 target/정산 권위 false다. 관련32파일 **1988 수집/1988 실행/1988 통과·신규100**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1659 전후SHA 일치/기존1655 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 외부 process importer·원래 exporter 상실과 target preexisting/pool/deferred 참조 완전성·원래 observer owner 상실/경쟁/재시작을 검증한다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 단순 child FD-holder 반복·oldGap/Unknown 소급 해제0다.

## v0.668 이력 — same-GPU DMA-BUF importer·두 해제 순서

[설계](../../design/linux-dmabuf-import-release-v0668.md)/[증거](../../evidence/linux-dmabuf-import-release-v0668-2026-10-16.json). 새 `runtime_rm_dmabuf_import.OwnDMABufImport`·`runtime_rm_dmabuf_import_trace.RMDMABufImportTrace`·generator explicit mode·기존 probe import/order bool·두 새 TEST다. 공개6번째 output과 void release/입력FD·creator private tags, 기존32 SHA를 대조한다. 같은 GPU의 다른 자기 root로 FD import를 구현하고 같은 opaque import 객체의 양성 release를 관측했다. 두 실제 순서에서 importer-first 해제 뒤에도 exporter가 page1/DMA1을 유지했고, importer-last는 exporter FD2 종료 뒤 page1/DMA2를 유지하다 마지막 import 해제 뒤 모두 반환됐다(오류/누락0·각75 trace FD/export2FD 정리). 초기 실제 관측의 인자 슬롯 오류는 거절·원문 보존 후 공개6번째 인자로 수정했고, 최종 두 실행의 module SHA는 최종 소스와 일치한다. 외부 peer/전체 target 반환·정산 권위 false·원래 OS Incomplete/32 bytecode/중앙 경로 보존이다. 관련31파일 **1888 수집/1888 실행/1888 통과·신규165**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1657 전후SHA 일치/기존1650 불변·전체0다. 제품657/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 외부 peer·preexisting/pool/deferred 참조와 원래 target graph 완전성·owner 상실/경쟁/재시작을 검증한다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 exporter/importer 순서 시험 반복·oldGap/Unknown 소급 해제0다.

## v0.667 이력 — Linux DMA-BUF exporter·원래 FD 정리

[설계](../../design/linux-dmabuf-export-lifetime-v0667.md)/[증거](../../evidence/linux-dmabuf-export-lifetime-v0667-2026-10-16.json). 새 `runtime_rm_dmabuf_references.OwnDMABufReferences`·기존 export의 `_OwnReferenceFDs` 공통 정리·`runtime_rm_shared_probe.probe(dmabuf_references=True)`·새 TEST가 변경점이다. raw ioctl217/2608·fdinfo bound·최종 verified latch를 검사한다. 연속·비연속 두 순차 자기 메모리에서 실제 Linux DMA-BUF FD와 복제본의 exporter/size/inode 일치·root2/일반 FD/원본 export FD 종료 뒤 page1/DMA1 유지·마지막 복제 FD 뒤 같은 free1/unmap1을 확인했다(오류/누락0·각 trace60FD/export2FD 정리). raw GPU ioctl217/2608 ABI와 기존 FD 소유권·정리를 공유하며, 모호한 출력의 채택/재시도·불완전 setup의 clean report를 거절한다. 실제 module SHA는 최종 소스와 일치한다. importer/peer/전체 target 반환·정산 권위는 false·원래 OS Incomplete/32 bytecode/중앙 경로 보존이다. 관련29파일 **1723 수집/1723 실행/1723 통과·신규87**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1653 전후SHA 일치/기존1648 불변·전체0다. 제품657/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 importer/peer·preexisting/pool/deferred 책임과 원래 target graph 완전성·owner 상실/경쟁/재시작을 검증해 적격 반환 출처를 닫는다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 RM/DMA-BUF exporter 실험 반복·oldGap/Unknown 소급 해제0다.

## v0.666 이력 — RM export 참조·마지막 복제 FD

[설계](../../design/rm-export-reference-lifetime-v0666.md)/[증거](../../evidence/rm-export-reference-lifetime-v0666-2026-10-16.json). 새 `runtime_rm_export_references.OwnExportReferences`와 기존 `runtime_rm_shared_probe.probe(export_references=True)`·새 TEST가 변경점이다. GET-only client/generator/S1/중앙 경로는 그대로다. 연속·비연속 두 순차 자기 메모리에서 root2·일반 FD 종료 뒤에도 export FD/복제본이 page1/DMA1을 유지했고, 마지막 복제본 close 뒤 같은 page free1/unmap1을 확인했다(오류/누락0·각 trace60FD/export2FD 정리). Linux DMA-BUF/전체 target 반환·정산 권위는 false다. 실제 overlay 뒤 최종 소스는 마지막 관측 오류 거절 한 줄만 추가했고 해당 오류 주입은 LOCAL로 검증했다. 원래 OS Incomplete·32 bytecode·중앙 경로를 보존한다. 관련28파일 **1636 수집/1636 실행/1636 통과·신규98**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1651 전후SHA 일치/기존1647 불변·전체0다. 제품657/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 Linux DMA-BUF/exporter-peer·preexisting/pool/deferred 책임과 원래 target graph 완전성·owner 상실/경쟁/재시작을 확인해 적격 반환 출처를 닫는다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 RM export 실험을 반복하거나 oldGap/Unknown을 소급 해제하지 않는다.

## v0.665 이력 — public DMA slot·같은 backing graph

[설계](../../design/rm-page-DMA-lifecycle-v0665.md)/[증거](../../evidence/rm-page-DMA-lifecycle-v0665-2026-10-16.json). generator `rm_dma`·새 `runtime_rm_dma_map_trace.RMDMAMapTrace/linked_sample`·`RMContiguousPagesTrace`·기존 자기 probe explicit bool·TEST VM의 선택 public args 포트다. thread48/object32·map 여섯째/unmap 넷째 void**·NV_STATUS/device/count를 대조하며 private 객체 필드를 읽지 않는다. 원래 OS Incomplete·28 bytecode·중앙 경로 보존·전체 DMA/반환 권위 false다. 관련27파일 **1538 수집/1538 실행/1538 통과·신규191**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1649 전후SHA 일치/기존1641 불변·전체0다. 제품657/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** target의 imported/exported/preexisting/pool/deferred 참조와 exporter 책임을 실패/경쟁/재시작에서 검증하고, 같은 원래 S1/current/end/fence/완전 FD-VMA·실제 user GPU→기존 중앙 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 page/DMA 실험·OS/lock 진단을 반복하거나 부분 ALL/관측만으로 oldGap·Unknown을 소급 해제하지 않는다.

## v0.664 이력 — public page 인자·phase3 관측

[설계](../../design/rm-shared-system-pages-v0664.md)/[증거](../../evidence/rm-shared-system-pages-v0664-2026-10-16.json). generator `rm_system_pages`·새 `runtime_rm_system_pages_trace.RMSystemPagesTrace`·기존 `runtime_rm_shared_probe.probe(observe_system_pages=True)`·새 TEST다. 공개 두 번째 인자 identity만 읽고 원래 NV_STATUS 성공/void free·phase3을 연결한다. 실제 shared page1→마지막 참조 뒤 free1·오류/누락0·원래 OS Incomplete 보존이다. 관련25파일 **1347 수집/1347 실행/1347 통과·신규100**·경고3종(8 shard 총17회)·실패/오류/skip0·collection/JUnit exact·source1646 전후SHA 일치/기존1641 불변·전체0다. 제품657/Unknown180·Credit/예약 보존·첫 배포판 미완료다.

다음 **P1-O3/R2:** target의 contiguous/import/export/preexisting/pool/deferred/DMA 지원 경계·같은 원래 signed S1/current/end/fence/완전 FD-VMA를 연결하고 실제 user GPU→기존 중앙 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수를 수용한다. 부분 ALL fallback·host-heap-zero 새 gate·oldGap/Unknown 소급 해제0다.

## v0.663 이력 — typed public lock 이력·private exact-key 비교

[설계·경계](../../design/rm-rwlock-positive-destruction-v0663.md). generator 명시적 `rm_rwlock`·새 `runtime_rm_rwlock_trace.RMRWLockTrace`/`RMOSRWLockComparison`·TEST다. public64-bit 포인터 반환→같은 free 진입/복귀·transient phase3 보존·주소 재사용 거절·원래 두 map의 exact key 내부 대조다. 기존20 bytecode/S1/ALL/중앙 경로 미변경·actual lock2파괴/OSpending2 일치·compiled kfree/vfree 경계 확인·관련904 통과/new79·전체0이다. 다음 실제 user GPU/필수 target 반환·기존 정산/P2/P3/RC·제품657/Unknown180 보존·첫 배포판 미완료다.

## v0.662 이력 — bounded helper67·심볼 이름만 출력

[설계·경계](../../design/rm-lock-call-provenance-v0662.md). `runtime_target_driver_trace.instructions` 명시적 callers·새 `runtime_rm_os_block_callers.RMOSBlockCallerTrace`/TEST·기존 size reader decode hook·TEST VM helper67/비중첩 stride다. thread96/object88·max8 kernel frame→현재 loaded module/원래 text anchor/kallsyms 이름만 출력·opaque data 경계는 함수로 채택하지 않는다. 기본16SHA/중앙 경로 미변경·관련825 통과/new80·actual client RW-lock 생성 경로·전체0다. 다음 typed 파괴 양성 대조·제품657/Unknown180 보존·첫 배포판 미완료다.

## v0.661 이력 — 명시적 OS 요청 크기 map

[설계·경계](../../design/rm-os-request-sizes-v0661.md). `runtime_target_driver_trace.instructions`의 명시적 `rm_block_sizes`·새 `runtime_rm_os_block_sizes.RMOSBlockSizeTrace`와 `tests/test_runtime_rm_os_block_sizes.py`다. 기존 TEST VM은 map byte 수 hook만 추가했다. 진입 NvU64→원래 output·thread24/object16·자기 map GET_NEXT_KEY·요청 크기/phase 개수만 출력한다. 기본12 bytecode/중앙 경로 미변경·관련745 통과/new82·actual40 bytes×2·전체0이다. 다음 P1-O3/R2 실제 귀속/완전성·제품657/Unknown180 보존·첫 배포판 미완료다.

## v0.660 이력 — 운영자 전용 원래 child 수명 대조

[설계·경계](../../design/rm-shared-owner-exit-v0660.md). `scripts/runtime_rm_shared_owner_probe.py`와 `tests/test_runtime_rm_shared_owner_probe.py`만 추가했다. 기존 RMOSBlockTrace/자기 shared probe 재사용·agent/S1/ALL/중앙 회계 미변경이다. CPU Popen/pipe/pidfd는 실제 로컬·GPU/BPF counter는 TEST로 구분한다. 실제 helper의 같은 부모 map130/128/pending2 전후 불변·관련663 통과/new60·기존1636 소스 불변·전체0·제품657/Unknown180 보존·첫 배포판 미완료다. 다음 P1-O3/R2는 잔여 자원 귀속/완전성이다.

## v0.659 이력 — 공유 RM 수명·root 종료 뒤 잔여 관측

[계약·실제/로컬 경계](../../design/rm-shared-lifetime-boundary-v0659.md)/[증거](../../evidence/rm-shared-lifetime-boundary-v0659-2026-10-16.json). 기존 root624/UVM 기본 bytecode8개를 보존하고 명시적 RM OS-block 관측·자기 공유 sysmem probe를 구현했다. 정상 자기 FD 등록과 root/FD의 단회 정리를 시험했다. 실제 자기 root1/1 종료 뒤에도 마지막 FD close 후 OS block69/68·pending1이 남아 **Incomplete로 거절**했다(오류/누락0·자기 정리 완료). 잔여1의 GPU/보조 metadata 구분은 미입증이며 새 제품 반환 gate가 아니다. 최종 관련10파일 **686 수집/686 실행/686 통과·신규125**·경고2·실패/오류/skip0·collection/JUnit exact·source1636 전후SHA 일치/기존1630 SHA 불변·전체 회귀0이다. 후속 제품4 Ready/사용자 TLS·Unknown180/예약/Credit 차단 보존·제품source7b63306/image657 유지·실제 user GPU/물리 반환/비영 정산/RC·첫 배포판은 미완료다.

다음 필수 **P1-O3/R2:** 잔여 OS block의 정체와 target shared/export/deferred/DMA 완전성을 검증해 적격 반환 출처를 정한다. 보조 cache로 추정해 제외하거나 all-host-heap-zero를 새 release 조건으로 삼지 않는다. 같은 원래 user grant 전 capture/GPU/S1/raw/archive/headACK/current·독립 end/fence/host FD-VMA→기존 중앙 비영 정산→실제 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수로 이어간다. oldGap/Unknown 소급 해제·ALL 부분 목록 fallback·완료한657 공급 반복0이다.

## v0.658 이력 — runtime657 같은 설치 실제 공급·기동 수용

[계약·실제/로컬 경계](../../design/runtime-candidate-pilot-acceptance-v0658.md)/[증거](../../evidence/runtime-candidate-pilot-acceptance-v0658-2026-10-16.json). 제품 source7b63306/image657을 재빌드 없이 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고, 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import15 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발658은 설치자 allowlist/TEST만 변경한다. 임시 import4/smoke1은 원래 UID 정리 완료·이미지/원문 보존이다. 관련12파일 **423 수집/423 실행/423 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1632 전후SHA 일치/기존1630 SHA 불변·전체 회귀0이다. non-release Secret/PVC/DB UID·SQL001..062/lock/원본/동결·Unknown180/oldGap 유지·새 GPU/물리 반환/비영 정산/ARM 설치/P2 전체/RC 수용은 아니다. 첫 배포판 미완료다.

다음 필수 **P1-O3/R2:** 지원580의 적격 shared/export/deferred/DMA 전체 반환 출처·원래 end/fence/완전 host FD-VMA와 기존 ALL 호환 경계를 닫고, 같은 user grant 전 capture/GPU/S1/raw/archive/headACK/current→기존 중앙 비영 정산을 실제 수용한다. 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수로 이어간다. 완료한657 공급을 반복하거나 ACK/pin/Pod 종료로 과거 Gap·Unknown을 승격·해제하지 않는다.

## v0.657 이력 — offline runtime import closure·새 고정 소스 CPU 후보

[계약·로컬/실제 경계](../../design/release-runtime-import-closure-v0657.md)/[증거](../../evidence/release-runtime-import-closure-v0657-2026-10-16.json). 공식 fresh venv/image 설치 검증에서 실행·관측·복구 핵심 module15개를 실제 import하고 정확한 fresh 경로/원문 SHA를 같은 wheel의 단일 regular member와 대조하도록 구현했다. 누락/의존 오류·외부 shadow·변조/중복/symlink/크기 초과를 거절하며 기존 payload/lock/CLI 검사는 유지한다. 관련7파일 **179 수집/179 실행/179 통과·신규15**·경고2·실패/오류/skip0·collection/JUnit exact·source1632 전후SHA 일치/기존1627 SHA 불변·전체 회귀0이다. source7b63306에서 외부 다운로드 없는 wheel7·새 venv(개발 dependency bridge 명시)·offline AMD 후보657을 만들고 network=none/비특권/RO/no-host-mount에서 payload724·핵심 import15·CLI27/pip check를 수용했다. base/기존 archive 보존·클러스터 import/rollout/GPU/운영DB/35DB 접촉0이다. 실제 ARM·사용자 GPU·반환/정산·P2 동일 설치·RC 수용은 아니다. 제품 마지막 수용 b401f05/image616·SQL/lock/원본/동결/Unknown180/oldGap 유지·첫 배포판 미완료다.

다음 필수 **P1-O3/R2:** 지원580 대상의 shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA의 적격 반환 출처와 기존 ALL 호환 경계를 닫는다. 공식 같은 user grant 전 capture/S1·GPU/raw/archive/headACK/current→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 P2 공식 여정/복구→P3 runbook/RC·고정 source 전수다. 새 offline 후보나 import 성공을 GPU 권위로 승격하거나 oldGap/Unknown을 소급 해제하지 않는다. 이 후보의 target 공급/ARM 설치와 실제 수용은 별도 현재성·영향 검증이 필요하다.

## v0.656 이력 — 공식 예약 전 target 관측 호환성 검사

[계약·실제/로컬 경계](../../design/target-driver-before-reserve-v0656.md)/[증거](../../evidence/target-driver-before-reserve-v0656-2026-10-16.json). 공식 native 준비에서 opt-in target 관측의 읽기 전용 kernel/module 호환 검사를 기존 bootstrap ready·중앙 예약 앞으로 연결했다. 기존 exact context/compiled/loaded 검사와 packet SHA를 재사용하며, 뒤의 NVML ALL 및 원래 capture/Ready/grant 검사는 유지한다. 실제 기존 RO Spark helper에서 v1/v2 module SHA/build-id/srcversion·UVM 버전 일치를 확인했다. GPU FD/BPF/Pod/mount/RBAC/OS/제품/DB 효과0이며 실제 capture·ALL·user GPU/S1/반환/정산 수용은 아니다. 관련9파일 **277 수집/277 실행/277 통과·신규22**·경고2·실패/오류/skip0·collection/JUnit exact·source1631 전후SHA 일치/기존1625 SHA 불변·전체 회귀0이다. 예비94pass·초기 import 실패는 최종과 분리·원문 보존했다. 제품 b401f05/image616·35DB/SQL/lock/원본/동결/Unknown180/oldGap 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원580의 대상 shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA의 적격 반환 출처와 기존 ALL 호환 경계를 닫는다. 공식 같은 user grant 전 capture/S1·GPU/raw/archive/headACK/current→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 P2 공식 여정/복구→P3 runbook/RC·고정 source 전체 회귀다. 호환 metadata·pin·계획 정리·부분 목록을 반환 권위로 승격하거나 oldGap/Unknown을 소급 해제하지 않는다.

## v0.655 이력 — 원래 pin 계획 정리·owner 상실 뒤 새 이벤트 실제 검증

[계약·실제/로컬 경계](../../design/original-pin-planned-retirement-v0655.md)/[증거](../../evidence/original-pin-planned-retirement-v0655-2026-10-16.json). 원래 signed S1의 명시적 관측 종료와 현재 delete/Owned를 요구하는 Known pin 정리 profile을 구현했다(LOCAL). 기존 writer lock/read-only 원문과 no-replace rename을 재사용해 inode 대조·부분/철회/경쟁 보존·기본 read 동작을 유지한다. ACTUAL component는 원래 pin26개 보존→원래 pidfd로 FD owner 종료 확인→그 뒤 새 자기 RM3/빈UVM2 생성·종료의 원래 map counter 3/3/3/3·2/2/2/2, 오류0을 독립 검증했다. Known26 정리·자기 FD close·임시 Pod 원래 UID 정리 후 RO helper에서 original/quarantine52 이름 부재·기존 mount 보존을 확인했다. 실제 user S1/중앙 delete·GPU 계산·deferred/전체 반환·정산 수용은 아니다. 관련6파일 **187 수집/187 실행/187 통과·신규23**·경고 shard별2(총6회/2종)·실패/오류/skip0·collection/JUnit exact·source1629 전후SHA 일치/기존1625 SHA 불변·전체 회귀0이다. 제품 b401f05/image616·35DB/SQL/lock/원본/동결/Unknown180/oldGap 보존·첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 실제 kernel 객체 수명을 공식 user grant 전 capture/S1·동일 GPU 실행·raw/archive/headACK/current에 연결한다. 기존 ALL/first-driver gate와 shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA의 적격 반환→기존 중앙 비영 정산을 수용한다. 이어 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 runbook/RC·고정 source 전체 회귀다. pin 존재/계획된 정리나 새 source로 과거 Gap·Unknown을 승격/해제하지 않는다.

## v0.654 이력 — 새 boot 전용 bpffs 실제 설치·원래 출력 보존

[계약·실제/로컬 경계](../../design/boot-scoped-link-mount-v0654.md)/[증거](../../evidence/boot-scoped-link-mount-v0654-2026-10-16.json). 새 boot에서 과거 전용 bpffs가 소실되고 원래 ext4 경로만 남은 것을 확인했다. 기존 stdlib 설치기에 boot UUID로 고정한 opt-in v3 출력만 추가해 과거 출력·같은 boot의 부분/Unknown 이름을 보존했다. 같은 승인 hostPID/Unconfined/CHROOT·PTRACE·ADMIN/RO host root/RW platform-parent 조합으로 Spark 새 전용 mount1/private child를 실제 설치·새 process check·원래 UID의 임시 Pod/ConfigMap 정리·기존 RO helper readback까지 수용했다. 설치 receiver/check exit0·mount6363/private4965892·과거 경로 불변이며 임시 wrapper 실패는 원문 보존·CREATE/mount 재전송0으로 분리했다. 관련6파일 **181 수집/181 실행/181 통과·신규23**·경고2/실패·오류·skip0·collection/JUnit exact·source1627 전후SHA 일치/기존1624 SHA 불변·전체0이다. 실제 BPF pin/owner 상실 연속성/GPU 반환·정산은 아직 아니다. 제품 b401f05/image616·35DB/SQL/lock/원본/동결/Unknown180/oldGap 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 원래 새 boot receipt를 기존 pin port/builder에 공급하고 알려진 객체·명시적 관측 종료의 정리와 실제 pin→FD owner 상실→**그 뒤 새 RM/빈 UVM 생성·종료** 양성 대조를 검증한다. 같은 boot mount 재설치·옛 receipt 채택·pin 존재/누락0만으로 연속성 승격0이다. 이어 실제 user GPU/기존 중앙 비영 정산·다중노드→같은 설치 P2 공식 여정/복구→P3 runbook/RC·고정 source 전수다.

## v0.653 이력 — 원래 signed S1·현재 권한의 보존 capture 읽기

[계약·CLI·경계](../../design/original-capture-read-recovery-v0653.md)/[증거](../../evidence/original-capture-read-recovery-v0653-2026-10-16.json). 원래 signed bootstrap/S1·독점 writer.lock·read-only DB를 재사용해 보존 receipt를 읽는 공식 Python/CLI를 구현했다(LOCAL). 자격 읽기 전 managed GPU/worker/origin/ref·완전 Pins/Ready를 검사하고 매 kernel I/O 전후 원래 신원과 현재 중앙 Owned 권한을 재검사한다. 키·binary·bundle 재구성/새 observer·source·fact·회계기·pin 삭제0·출력의 연속성/반환/정산/실행 권위 false다. 관련6파일 **212 수집/212 실행/212 통과·신규31**, 경고2·실패/오류/skip0·collection/JUnit exact·source1626 전후SHA 일치/기존1623 SHA 불변·전체0이다. 새 /tmp PG만·35DB/SQL/lock/원본/동결/oldGap/Unknown180 보존이다. ACTUAL은 SSH/cluster RO 사전조회뿐이며 Spark 새boot/7.0-1019/580.178/RKE2 active·Node3 Ready·기존 bpffs를 확인했다. host/RBAC/mount/OS/배포/운영 DB 변경0·제품 b401f05/image616 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 private 목적지/helper/권한·쓰기 영향을 기존 승인과 대조한 뒤 원래 객체 pin·owner 상실 **후 새 RM/빈 UVM 생성·종료**로 수명/연속성을 검증한다. 적격 terminal의 알려진 pin 정리·전향적 독립 복구 fact와 같은 실제 user GPU/기존 중앙 비영 정산→다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수는 남는다.

## v0.652 이력 — 원래 S1 pin 이력·관측 스레드·grant 전 준비 연결

[계약·구현·경계](../../design/target-trace-durable-ready-v0652.md)/[증거](../../evidence/target-trace-durable-ready-v0652-2026-10-16.json). 기존 공식 runtime의 관측 profile+원래 root pin 목적지를 재사용해 Start(pins필수)→PinIntent→완전 Pins→Ready(hash)→기존 attempt/claim/grant/Open을 연결했다(LOCAL). 순수 object 계약을 공유하고 caller의 원래 lock/현재 권한 검사를 fixed actor 작업의 rendezvous로 수행·actor에 callback/journal/권한 잠금을 보내지 않는다. 권한 검사 밖 취소도 caller finally의 명시적 신호로 같은 worker 정리를 기다린다. 부분 pin/append 응답 유실·철회·취소는 같은 원래 이력/Unknown을 보존·재pin/재채택/새 actor·grant 거절이다. 기존 기록 생략 shape·원장/Credit/ALL/end/fence 경계를 유지한다. source1624·관련11파일 **331 수집/331 실행/331 통과·신규41**·경고2/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/기존1614 SHA 불변·전체0다. 실제 pin/owner 상실 연속성·물리 반환/정산 수용은 아니다. 실행 클러스터/노드·실제 GPU/운영 DB 접근·배포0이다. runtime_target_driver/actor·runtime_gpu_host_runtime·기존 runtime_dispatch/target_driver와 공유 runtime_target_trace_pins 계약이다. 새 server API/SQL/회계기0다.

다음 **P1-O3/R2:** 원래 read-only bootstrap/S1 lock·현재 권한으로 보존 receipt 소비/owner 상실 복구와 알려진 적격 terminal 정리를 구현·시험한다. fresh 대상/bpffs/승인 영향 대조 후 실제 pin·원래 FD owner 상실 수명을 검증한다. 동일 실제 user GPU/S1/raw/archive/headACK/current·shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수는 남는다. 제품 b401f05/image616·35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v651 이하는 이력이다.

## v0.651 이력 — 원래 관측 객체 pin 보존·읽기 전용 복구 포트

[계약·구현·경계](../../design/original-trace-pin-custody-v0651.md)/[증거](../../evidence/original-trace-pin-custody-v0651-2026-10-16.json). 기존 private bpffs pin IO를 재사용해 원래 RM/UVM map/program/link22개(v1)/26개(deferred v2)의 닫힌 보존·복구 포트를 구현했다. exact boot/namespace/inode/object·누락0·현재 권한을 I/O 전후 검사하고 map은 readonly로 열어 count만 읽는다. 부분/응답 유실 재시도·재채택/주소 출력/새 observer·source·key·회계기0다. 공식 startup/actor/S1 intent·완전 receipt→Ready/grant 통합과 실제 pin/owner 상실 연속성·GPU 반환/정산은 아직 아니다. LOCAL source1621·관련8파일 **424 수집/424 실행/424 통과·신규69**·경고2/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/기존1618 SHA 불변·전체0이다. 기존 production1개 보정+production/test2개 추가·실제 pin/cluster/DB/GPU 효과0·별도 SSH 환경 RO 확인만 수행했다. runtime_target_trace_pins.py/새 시험69개·기존 cgroup_device_link_pin._pin_fd 공유/readonly GET 확장이다. 공식 startup 활성화0다.

다음 **P1-O3/R2:** 원래 S1의 grant 전 pin intent→완전 receipt→Ready와 원래 전용 actor·읽기 전용 복구 소비/알려진 적격 종료 정리를 연결·시험한다. fresh 대상/bpffs/권한·영향 대조 후 실제 pin/owner 상실 수명을 검증한다. 원래 Gap·ALL/end/fence/완전 host FD-VMA를 유지하고 동일 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수로 진행한다. 제품 b401f05/image616·35DB/Unknown180 보존·첫 배포판 미완료·v650 이하는 이력이다.

## v0.650 이력 — 별도 PID target 생성·종료 실제 대조·불필요한 변경 배제

[실제/LOCAL 경계·다음](../../design/target-cross-process-observation-v0650.md)/[증거](../../evidence/target-cross-process-observation-v0650-2026-10-16.json). 기존 승인 helper의 같은10hook/36FD에서 observer/actor와 다른 CPU19 자식 PID가 자기 RM3/빈UVM2를 생성·종료했고, 살아 있을 때 생성3/2·종료0→종료 후3/2 일치·오류/누락0·FD36 정리/child exit0를 확인했다. create의 perf TID 배치를 사용자 BPF selector로 오인한 초기 판단은 kernel 소스/actual로 정정·제품 코드/권한 변경0이다. 실제 user GPU 계산/원래 pilot S1·전체 shared/deferred/DMA 반환/중앙 정산·owner 상실 수용은 아니다. LOCAL source1619·관련5파일 **309 수집/309 실행/309 통과·신규24**·경고2/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/기존1617 SHA 불변·전체0이다. TEST interpreter1개 확장+새 시험1개이며 실제/합성을 합산하지 않는다. 후속 Rancher Ready4·원래DB Ready·Longhorn6에 WS1/Spark RW각1/degraded 유지·배포/DB/Unknown 변경0이다. test_runtime_target_cross_process24개·기존 test_runtime_uvm_release_trace.VM의 PID 인자(default41)만 추가했다. 실제 관측 backend/서버/SQL/회계 source0변경이다.

다음 **P1-O3/R2:** 생성 hook 배치의 추측 수정 대신 원래 kernel capture 수명의 내구화·fact commit 전 owner 상실의 적격 독립 반환/복구다. 기존 S1/current·원래 Gap·ALL/end/fence/전체 host FD-VMA를 보존한다. 같은 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current·target shared/export/deferred/DMA→기존 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수는 남는다. 35DB/Unknown180 보존·첫 배포판 미완료·v649 이하는 이력이다.

## v0.649 이력 — owner 상실 뒤 commit된 release 원문만 복구

[계약·구현·복구 입력](../../design/runtime-release-raw-recovery-v0649.md)/[증거](../../evidence/runtime-release-raw-recovery-v0649-2026-10-16.json). 원래 owner 상실 뒤 이미 signed S1에 commit된 deadline/fence/physical fact만 같은 release outbox로 복구한다. 기존 allocation recovery의 read-only bootstrap/S1·writer lock을 공유하고, 자격 읽기 전 원래 source.json·FIRST initializer SHA·등록/session/목적지를 검사한다. 기존 현재 등록·lookup-before-retry·ACK/quarantine과 모든 remote I/O 전후 원래 신원 검사를 재사용한다. 새 fact/time/source/key/owner·물리 권위·회계기0이며 fact 전 owner 상실/Gap의 적격 복구는 미완료다. LOCAL source1618·관련11파일 **429 수집/429 실행/429 통과·신규36**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1615 SHA 불변이다. 새 /tmp PG/API·CLI·경쟁/재시작을 검증했으며 GPU/kernel/end 긍정은 TEST·실제 cluster/host/GPU/제품 배포·실제 DB 접속/새 실제 수용0·전체 프로젝트 수집/실행0이다. 기존 runtime_allocation_recovery._OriginalRawJournal을 추출하고 runtime_release_recovery·test_runtime_release_recovery를 추가했다.

다음 **P1-O3/R2:** fact commit 전 owner 상실의 적격 독립 반환/복구, target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA와 같은 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current 수용이다. 기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 offline/TLS/분리 역할/API·CLI·worker/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v648 이하는 이력이다.

## v0.648 이력 — grant 전 capture 시작·준비의 내구 이력

[계약·구현·잔여](../../design/target-driver-durable-capture-v0648.md)/[증거](../../evidence/target-driver-durable-capture-v0648-2026-10-16.json). 기존 member signed S1에 Start(관측 FD 이전)/Ready(원래 probe 준비 이후)를 기록하고 profile·creator/GPUMap/device/cgroup·prefix·zero-miss descriptor를 고정했다. 기존 allocator의 claim/attempt·native grant·Open 전에 같은 살아 있는 capture/현재 probe coverage·전후 현재성을 재검사한다. 첫 raw 전 두 메모리 slot 상실도 signed Start로 검출해 재생성·새 grant·Close·physical 승격을 거절한다. Start/Ready는 연속성/반환 권위가 아니며 whole-owner 적격 복구는 미완료다. 기존 Open/Close 원문 복구·과거 replay shape·v647 종료 순서/ALL/end/fence·중앙 usage/release/원장/Credit을 유지한다. S1 kind2개 확장 외 서버 API/SQL/중앙 release wire·새 key/회계기0다. LOCAL source1616·관련21파일 **666 수집/실행/통과·신규40**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1609 SHA 불변·전체0다. 실제 cluster/host/GPU/제품 배포·실제 DB 접속/새 실제 수용0이다. agent runtime_target_driver의 Start/Ready·_ready, runtime_gpu_allocation의 grant 전 현재성, runtime_gpu_physical_fact의 첫 raw 이전 유실 검출과 evidence runtime_target_driver/runtime_dispatch의 내구 전이 검증을 보정했다. 신규 test_runtime_target_driver_capture40개·기존 startup TEST port를 갱신했다.

다음 **P1-O3/R2:** whole-owner 상실 뒤 원래 Gap을 보존한 적격 독립 반환/복구, target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA와 같은 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current 수용이다. 기존 중앙 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v647 이하는 이력이다.

## v0.647 이력 — 완료 raw를 먼저 보존한 뒤 새 불변 Close

[계약·구현·잔여](../../design/target-driver-prospective-close-v0647.md)/[증거](../../evidence/target-driver-prospective-close-v0647-2026-10-16.json). 기존 producer가 원래 live/명시적 retired end를 재검사하며 완료 nonterminal을 먼저 보존한다. 미완료면 Open·원래 시각·claim·같은 actor/outbox를 유지하고 Close를 기록하지 않는다. 완료 뒤 현재 권한/slot을 재검사해 새 불변 Close→같은 counter의 terminal을 기록한다. 기존 Close/응답 유실은 원문·시각 그대로 복구한다. physical interlock은 완료 raw의 Close 이전/terminal의 이후 순서를 요구하며 early planned end·늦은 완료를 반환 권위로 승격하지 않는다. 기존 ALL/end/fence·중앙 usage/release·원장/Credit/SQL/wire는 유지한다. LOCAL source1615·관련15파일 **473 수집/실행/통과·신규25**(새 파일24+기존 parameter1)·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1609 SHA 불변·전체0다. 실제 cluster/host/GPU/제품 배포·실제 DB 접속/새 실제 수용0이다. `runtime_gpu_allocation.py`의 _observation_capture/새 Close 순서, agent `runtime_target_driver.py`의 retain_ended/동일 thread end scope, `runtime_gpu_node.py`의 pending/terminal 분리, `runtime_gpu_physical_fact.py`의 인과 순서 검사를 보정했다. 신규 `test_runtime_target_driver_close.py`24개와 기존 end parameter1개를 추가했다.

다음 **P1-O3/R2:** grant 이전 durable capture 시작/연속성·전체 owner 상실 복구, target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA 적격 독립 반환이다. 같은 실제 user GPU/S1/raw/archive/headACK/current→기존 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v646 이하는 이력이다.

## v0.646 이력 — 원래 end 후 관측 유지·반환 모순 거절

[계약·구현·잔여](../../design/target-driver-post-end-v0646.md)/[증거](../../evidence/target-driver-post-end-v0646-2026-10-16.json). 기존 issuer의 signed Close/원래 end 검사를 먼저 처리하고 미완료 RM/UVM/deferred 관측은 같은 actor에 유지한다. 기존 live-end 또는 명시적 retired-end로 종료 후 현재성을 검사하며 path 부재 fallback/재채택0다. controller lock은 원래 metadata→journal로 맞추고 fork는 lock 전에 거절한다. 기존 physical 경로는 관측의 pending/failed/논리 end만 있음/slot 유실 및 signed 이력과 두 slot 동시 유실을 거절한다. 동일 완료 raw가 Close 이전에 있어야 하며 늦은 완료를 이전 반환시각으로 소급하지 않는다. 이는 deny-only 검사이며 ALL/end/fence·중앙 회계 조건을 대체하지 않는다. LOCAL source1614·관련13파일 **407 수집/실행/통과·신규29**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1608 SHA 불변·전체0다. 실제 cluster/GPU/DB 접속·제품 배포0·과거 actual 재합산0다. `runtime_gpu_node.py`는 순서/lock, agent `runtime_target_driver.py`는 post-end 원래 custody/관측 유지, evidence 동명 모듈은 objects_drained, `runtime_gpu_physical_fact.py`는 deny-only interlock을 담당한다. 신규 `test_runtime_target_driver_end.py`29개와 기존 관련 회귀다.

다음 **P1-O3/R2:** 완료 관측과 원래 불변 allocation end 시각의 전향적 연결·grant 이전 durable capture 시작/연속성·전체 owner 상실 복구와 target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA 적격 독립 반환이다. 관측 raw 첫 commit 전 전체 metadata 유실까지 해결했다고 주장하지 않는다. 같은 실제 user GPU/S1/raw/archive/headACK/current→기존 비영 정산/다중노드·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v645 이하는 이력이다.

## v0.645 이력 — v2 UVM trace/S1·terminal guard 위치

[계약·구현·경계](../../design/target-uvm-deferred-lifecycle-v0645.md)/[증거](../../evidence/target-uvm-deferred-lifecycle-v0645-2026-10-16.json). agent `runtime_uvm_release_trace.py`는 6hook/21FD·88-byte state·16-byte thread key·40-byte object value/atomic retirement다. `runtime_uvm_lifecycle_probe.py`의 확장점은 legacy v1을 보존한다. actor/target driver·execution/member/runtime은 closed v2와 같은 capture를 유지한다. evidence 동명 모듈/dispatch는 기존 S1의 UVM_release·단조·누락/profile을 검증한다. producer retain은 durable terminal을 kernel 조회/멱등 검사 전에 거절한다. 신규 bytecode 시험70개 및 기존 actor/startup/S1 보강·terminal 회귀3개를 포함한다. 최종 source1613·관련21파일 **1022 수집/실행/통과·net 신규99**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치·이전1600 SHA 불변·전체0다.

다음 **P1-O3/R2:** 지원 target shared/export/deferred/DMA 완전성·원래 end/fence/완전 host FD-VMA의 적격 독립 반환과 동일 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current 수용이다. 기존580 ALL/first-driver gate를 생략하지 않는다. 이어 기존 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 첫 배포판 미완료·35DB/Unknown180/oldGap 보존·v644 이하는 이력이다.

## v0.644 이력 — 공식 startup/전용 trace thread 위치

[계약·검증](../../design/target-driver-official-startup-v0644.md). agent `runtime_target_driver_actor.py`가 고정 state/coverage/close mailbox와 원래 thread/FD를 담당한다. 기존 `runtime_target_driver.py`는 명시적 threaded 경로를 지원하지만 권한/원래 owner/S1는 호출 worker의 같은 lease에 유지한다. `runtime_gpu_host_execution.py`/`runtime_member_resolution.py`는 closed 설치 설정 보존, `runtime_gpu_host_runtime.py`는 grant 전 준비/Open 뒤 기록, `runtime_gpu_node.py`는 기존 관측/close control 연결이다. 신규 actor/startup 시험2파일·기존 S1 시험 추가 등신규33·최종 관련1330 수집/실행/통과·신규33·경고3다. main-only 단회 진단 기본값/ALL gate/기존 중앙 회계는 유지·v643 이하는 이력이다.

## v0.643 이력 — 원래 target lifecycle/S1 구현 위치

[계약·실제/LOCAL 경계](../../design/target-driver-lifecycle-s1-v0643.md). agent의 `runtime_target_driver_trace.py`는 cgroup subtree별 RM 후보/UVM private object map·8hooks/30FD·누락/중첩/ABA/용량 검사를 담당한다. `runtime_target_driver.py`는 원래 owner/issuer/GPUMap·deadline custody·grant 이전 head·현재성/deny-only capture를 기존 signed S1에 연결한다. evidence의 동명 모듈과 `runtime_dispatch.py`는 기존 kind/id·prefix/단조/논리 종료를 검증한다. 신규 시험2파일142개·기존15파일 포함1014pass이며 실제 user/physical provider 배선은 다음 P1-O3/R2다. 임의 worker thread의 trace FD 조회/재채택·새 권위/회계기를 만들지 않는다. v642 이하는 이력이다.

## v0.642 이력 — RM class block 관측 위치

[계약·실제 경계](../../design/rm-root-class-lifecycle-v0642.md). `packages/agent/src/gpu_platform_agent/runtime_rm_root_lifecycle_probe.py`는 exact module/build profile·고정 OS alloc/free bytecode·자기 root1개 단회 생성/종료를 담당한다. `runtime_uvm_lifecycle_probe.py`의 기존14FD/link/current/CPU/누락 검사를 공유하며 사용자/중앙 입력으로 임의 함수·주소·profile을 선택하지 않는다. `tests/test_runtime_rm_root_lifecycle_probe.py` 신규88·기존8파일과640pass·공유 backend 실제 UVM 회귀다. 원래 사용자 실행 전체 target/S1/물리 반환/중앙 정산 연결은 다음 P1-O3/R2이며 이 진단을 authority provider로 배선하지 않는다. v594 이하는 이력이다.

## v0.594 현재 — 기존 first-admission의 non-binding catalog GET 연결

[계약·시험](../../design/user-serving-catalog-pre-reservation-v0594.md)/[검증](../../evidence/user-serving-catalog-pre-reservation-v0594-2026-10-12.json). `scripts/admit_user_serving.py`의 `check_placement`는 기존 Client GET·현재 generation/revision과 false authority를 대조하고 webhook/reserve 전에 호출된다. `tests/test_admit_user_serving.py`의 신규16은403/404/변조/GET 유실/재시작·later prepare drift와 기존 수명/회계를 검증하고 TEST HTTP 어댑터의 query를 보존한다. 새 endpoint/SQL/회계/권한/30초 조건0·related178 통과/전수17,006 수집만이다. 제품/API586/source25ea 유지·helper 메모리 RO503은 설치/실행/GPU 수용이 아니다. 다음은 같은 catalog 승인→원래 plan/current→P1 actual→same P2/P3/RC다.

## v0.593 이력 — 공식 metadata·revision 계약·기존 catalog installer

[실제/로컬 구분](../../design/official-user-serving-foundation-v0593.md)/[검증](../../evidence/official-user-serving-foundation-v0593-2026-10-12.json). `packages/cli/src/gpu_platform_cli/serving_placements.py`의 help는 registry generation·profile expected Reserved revision·check current deployment revision을 구분한다. `tests/test_serving_placement_registry_cli.py`의 신규2는 Draft profile1/3 거절/불변·profile2 게시/replay/check/no-reserve를 검증한다. 기존 `serving_catalog_scope_access.py`/`render_release_pilot_route_rbac.py`의 canonical/current/원래 journal을 그대로 사용한다. 새 준비 도구/DTO/SQL/회계/guard 변경0이다.

실제 installed API586/source25ea의 policy2/Draft1/placement1과 현재 catalog GET20=403·RBAC plan 준비를 수용했으며 grant execute는 구체적 승인 부족으로 실행 전 차단됐다. 개발593 help를 설치한 것이 아니다. local239/전체16,990 수집만·actual GPU/정산0이다. 다음은 그 승인→원래 plan/current→original custody/member/node-observer-v2·P1 실제→same P2/P3/RC다.

## v0.571 이력 — 정리·원본 수명 보정의 양 노드 실제 공급

[실제 계약·다음 실행](../../design/runtime-current-retention-host-supply-v0571.md)/[검증](../../evidence/runtime-current-retention-host-supply-v0571-2026-10-12.json). 기준 `17bfe26` / schema062. v568 빈 parent 정리와 v570 불확실 drain의 원본 프로세스 보존을 같은 source570의 offline v6 wheel7·payload706·source-bound whole ELF6으로 양 노드의 새 불변 prefix `runtime-pilot-461732e457f0954641bb39256a3313f8`에 공급했다. 실제 CLI27/arch·전체 payload/layout/CNI/archive·옛 설치18/14·원문343/84·원래 키를 검증했다. 같은 source ID/principal/scope/device의 material v2 CAS AMD12→13·ARM3→4 각4, exact replay·FIRST/current·old token401/stale CAS412 각8과 원래 UID 정리 후 독립 current8을 수용했다. 빈 source/ACK는 allocation/fence/물리 반환 권위가 아니다.

최종 관련16파일 **526 수집/실행/통과**(신규0·JUnit 692.308초·동일 source/collection-JUnit exact·fail/error/skip0), 전체576파일 **16,522 수집만/전수 실행0**이다. 앞 sandbox 실행526의 247 통과·35 실패·244 setup 오류는 보존하며 최종에 합산0이다. 같은 kernel inspector의 실제 자기 신원은 sandbox에서 거절/기존 로컬 환경에서 수용됐고 guard 완화0이다. 제품/TEST 소스1527 변경0·native70·SQL/lock63·원본11/frozen45·직전39증거/private5952·서명 이력을 보존했다.

임시 CPU Pod4/정책4만 원래 UID 조건으로 정리했다. 독립 RO helper가 옛 S1 전체 상태/Unknown false·원래 host history 파일과 native-root pin·빈 상태를 재확인했다. 제품 image523·제품4/Secret/API·DB Pod/node/helper·Ready3/placement2/Draft1/policy2/Credit·native DB TLS READ ONLY 중앙0은 유지했다. 설치 코드는 source570이며 개발 기록571과 구분한다. 기존 material v2는 새 epoch별 signing key/token/material/source8을 생성하고 옛 파일·native key는 보존했다. 새 RBAC/native key 회전/CNI ADD·DEL/SELF·S1·native daemon/whole·kubelet route·signal/GPU·사용자 group·예약0, 보존35DB·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 설치570/source13·4와 같은 current scope3/placement2를 재사용한다. 예약 전 자동화와 fresh original manager/primary/kubelet 전 수명 → 공식 actual group/Pod member wire·checked 전환/실패 원복·first whole/SELF/GPU → 독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 공식 사용자/복구 → P3 운영/RC/최종 전수다. 새 결함이 없는 공급/metadata 준비 반복·같은 승인 재질의·새 owner/profile/회계기0이다. 불확실 원본 보유는 복구 완료가 아니다. **실제 GPU·정산과 첫 배포판은 미완료**다.

## v0.570 이력 — 불확실 drain의 원본 프로세스 수명 보존

[구현·증거 경계](../../design/runtime-uncertain-process-retention-v0570.md)/[검증](../../evidence/runtime-uncertain-process-retention-v0570-2026-10-12.json). 기준 `652a9cc` / schema062. 최초 whole/기존 Owned frontend의 drain 실패 후 전역 목록에 원본을 넣고 오류를 반환하면 공식 자식의 SystemExit가 FD·객체를 소실시킬 수 있는 경로를 보정했다. 같은 원래 tuple/ExitStack을 현재 프로세스·호출 frame에 유지하고 SIGINT/TERM·interrupt/SystemExit·진단 sink 유실·전역 목록 소실을 종료/반환으로 사용하지 않는다. 새 기동·재시도·timeout 해제·자동 native 정리·새 owner/profile/source/journal/회계기0이다. 정상 종료·기동 전 거절과 기존 현재 권한/CAS/불변 이력/중앙 usage/release·원장·Credit는 유지한다. 보유는 복구·GPU 반환 완료가 아니며 SIGKILL/host loss에도 영속 수명을 보장하지 않는다.

최종 관련9파일 **289 수집/실행/통과**(신규19·JUnit 461.641초·동일 source/collection-JUnit exact·fail/error/skip0), 전체576파일 **16,522 수집만/전수 실행0**이다. 신규19는 실제 로컬 isolated 자식·original pidfd/private FD/원래 stack 미종료를 대조했다. lifecycle/native/permission 양성은 TEST이고 SIGKILL은 정확한 자기 disposable 자식 종료에만 사용했다. 초기31·source drift 예비 관련 실행/16,517 수집은 최종에 합산0이다. source1527 중 기존 제품2/TEST2 수정·TEST1 추가, 다른 기존1522/native70·SQL/lock63·원본11/frozen45·서명 이력·직전38증거/private5896 보존·자체 /tmp PG 잔존0이다.

실제 pilot은 API/CLI TLS·native DB TLS READ ONLY만 수행했다. 제품4/Secret/API·DB Pod/node/helper·같은 Ready3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0을 전후 확인했다. 제품 image523·host source566/payload706은 변경하지 않았다. 보정570은 미설치이며 actual native/whole/GPU 기동·kubelet signal·source CAS/FIRST/rawACK·host/RBAC/Pod 변경0이다. 보존35DB·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 v568/v570 보정을 한 coherent offline 공급물로 연결하되 옛 prefix/원문·키·source ID/이력은 보존한다. 같은 current scope/placement의 예약 전 준비 → 공식 actual group/Pod·원래 manager/primary/fresh kubelet 전 수명·checked 전환/실패 원복·first whole/SELF/GPU → 독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 완료한 metadata/준비 반복·같은 승인 재질의·선택 기능 확대0이다. **실제 GPU·정산과 첫 배포판은 미완료**다.

## v0.569 이력 — 실제 제한 native 자격·예약 전 원본 준비

[실제 범위](../../design/runtime-native-pre-reservation-custody-v0569.md)/[검증](../../evidence/runtime-native-pre-reservation-custody-v0569-2026-10-12.json). 기준 `1d545ab` / schema062. 같은 설치566/source12·3에서 AMD/ARM의 fresh original credential FD·manager/primary/kubelet 수명을 유지하며 native TLS SSR, SSAR22(허용8/거절14), 지정 GET5와 current poll 각2를 수용했다. 현재 설치/layout·plugin·kubelet 자원/보안/DNS/mount 입력으로 예약 전 template2를 작성했다. 미래 group/Pod selector·binding·deadline은 만들지 않았고 prepared hash는 실행 권위가 아니다. 기존 작성기/중앙 usage/release·원장·Credit 재사용·제품/시험 소스 변경0·새 profile/source/회계기0이다.

원래 세션2는 자격 만료 전 정상 exit0/FD 종료/namespace 복원했다. 같은 격리 emptyDir의 exact 임시 leaf14(자격10 포함)·원래 UID/RV CPU Pod2/정책2를 정리했다. 승인된 같은 클러스터 native Service443/endpoint6443만 한정 egress에 연결했다. 새 RBAC/Secret/hostNetwork/privileged0이다. current prefix의 native-root0700 두 개는 원래 pin·빈 상태로 보존했다. 독립 RO helper의 직전 S1 불변 이력/Unknown false·source current8·원문28/layout29/키/CNI/archive·제품4/Secret/API·DB Pod/node/helper·Ready3/placement2/Draft1/policy2/Credit·중앙0을 재확인했다. 이번 SELF/S1/native daemon/CRI/CNI/BPF/GPU/route/signal/group/예약0이다. 닫힌 actor를 다음 owner로 채택하지 않는다.

최종 관련6파일 **192 수집/실행/통과**(신규0·JUnit 208.977초·동일 source/collection-JUnit exact·fail/error/skip0), 전체575파일 **16,503 수집만/전수 실행0**이다. source1526/native70·SQL/lock63·원본11/frozen45·서명 이력·직전37증거/private5727 보존·자체 /tmp PG 잔존0이다. 제품 image523·host source566/payload706은 개발569와 구분한다. 보존35DB·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 같은 설치/source/scope/placement에서 공식 actual group/Pod member wire와 fresh original full execution/SELF/whole을 연결하고 원래 kubelet의 checked 전환·실패 원복을 수행한다. 완료한 예약 전 준비/metadata 기동/공급 반복·guard 완화·같은 승인 재질의0이다. actual GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. **실제 GPU·정산과 첫 배포판은 미완료**다.

## v0.568 이력 — 실제 원본 자격·SELF 수명과 중지된 빈 parent 정리

[구현·실제 범위](../../design/runtime-original-live-custody-empty-parent-v0568.md)/[검증](../../evidence/runtime-original-live-custody-empty-parent-v0568-2026-10-12.json). 기준 `450edc8` / schema062. AMD/ARM의 실제 한정 자격 private FD·original PID1 manager/primary stream/kubelet pidfd를 같은 actor에 유지하고 native13·현재 bootstrap·SELF·daemon Known·current poll 각2·원래 daemon Exited0/namespace 복원을 수용했다. 같은 승인 Rancher 목적지·격리 emptyDir만 사용·새 RBAC0이다. 중지된 빈 bootstrap parent 정리는 metadata/rootful 두 프로필의 exact host operations·Known/Exited0·현재 invocation/cgroup empty·원래 JobRemoved·CAS/불변 이력을 그대로 요구한다. member/GPU/creator/root/Unknown·fence/물리 반환·Credit 조건은 완화하지 않았다.

양 노드 실제 parent JobRemoved done과 독립 RO helper의 같은 S1/Unknown false·source12/3 TLS current8·원문/키/CNI/archive 유지·임시 Pod/정책 부재/host mountpoint empty를 확인했다. 임시 자격 leaf12·CPU Pod2/정책2만 원래 신원으로 정리했다. 제품 image523·host source566/payload706은 불변이며 보정 cleanup module만 검증 SHA의 메모리에서 실행했다(새 wheel 설치 아님). original actor는 CLOSED·재채택 불가다. 제품4/Secret/API·DB Pod/node/helper·Ready3/placement2/Draft1/policy2/Credit·native DB TLS READ ONLY 중앙0을 유지했다.

최종 관련9파일 **331 수집/실행/통과**(전체 수집 순증31·JUnit 260.660초·경고2·fail/error/skip0·동일 source/collection exact), 전체575파일 **16,503 수집만/전수 실행0**이다. 집중112·source drift 예비300은 합산0이다. source1526의 기존3파일만 변경·native70/SQL·lock63/원본11/frozen45/서명 이력/직전36증거/private5541 보존·자체 /tmp PG 잔존0이다. 수동 SQL·보존35DB·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 같은 설치566/source12·3/Ready3/placement2를 재사용해 official actual group/Pod wire와 한정 native Kubernetes/operator 자격을 **예약 전에** 준비한다. 종료한 actor/S1 owner 채택·완료한 metadata-only 기동 반복 없이 별도 fresh S1 attempt의 한 original full execution+whole frontend+SELF를 연결한다. actual CRI/OCI·조건부 원복·GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 같은 승인 재질의0·선택 기능 확대0·**첫 배포판과 실제 GPU/반환/정산은 미완료**다.

## v0.567 이력 — 최신 kubelet 작성기 양 노드 공급·같은 source 현재성

[실제 범위·다음 절차](../../design/runtime-coherent-kubelet-host-acceptance-v0567.md)/[검증](../../evidence/runtime-coherent-kubelet-host-acceptance-v0567-2026-10-12.json). 기준 `e8d6c1c` / schema062. 현재 source566의 wheel7·payload706과 새 whole ELF6을 공식 offline v6로 양 노드의 새 불변 prefix `runtime-pilot-9498dfbeddcfeee9ac3d7ae3fb0b76fe`에 설치했다. 실제 CLI27/arch·전체 payload/layout/CNI/archive·옛 설치17/13·원문315/56·키를 검증했다. 같은 source ID/principal/device/scope의 material v2 CAS AMD11→12·ARM2→3 각4·exact replay·FIRST/current·old token401/stale CAS412 각8을 수용하고 원래 UID 정리 뒤 독립 current8을 재확인했다. source 초기화/빈 ACK는 allocation/fence/반환 권위가 아니다.

이번 관련7파일 **237 수집/실행/통과**(신규0·75.431초·경고2·fail/error/skip0·동일 source/collection-JUnit exact), 전체575파일 **16,472 수집만/전수 실행0**이다. source1526/native70·SQL/lock63·원본11/frozen45·서명 이력·직전35증거/private4953 보존이다. 실제 CPU Pod4/정책4만 알려진 UID로 정리했다. 제품 image523·제품4/Secret/API·DB Pod/node/helper·Ready scope3/placement2/Draft1/policy2/Credit와 native DB TLS READ ONLY 중앙0은 유지했다. 새 RBAC/원래 키/CNI 실행·kubelet signal·GPU·수동 SQL·보존35DB·Unknown/Credit/slot 강제 해제0이다. 과거 scope GET 오류·필수 CLI 인자 누락·다른 설치 Pod 존재 거절은 변경 전에 보존하고 guard를 낮추지 않았다.

**다음 개발·시험:** P1-O3 설치566/source12·3과 같은 Ready3/placement2를 재사용한다. 한정 live Kubernetes/operator 자격 custody·fresh original SELF/caller·manager/primary/kubelet 전 수명 → 공식 실제 group/Pod·full CRI/OCI·first whole/Owned·조건부 원복 → GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 종료한 actor/SELF 채택·완료한 작성기/공급 반복·같은 승인 재질의0이다. **실제 GPU/반환/정산과 첫 배포판은 미완료**다.

## v0.566 이력 — 독립 kubelet 보안·DNS·mount 입력 연결

[구현·실제 경계](../../design/runtime-independent-kubelet-fields-v0566.md)/[검증](../../evidence/runtime-independent-kubelet-fields-v0566-2026-10-12.json). 기준 `0146227` / schema062. 기존 compiler에 독립 보안·DNS·known mount 작성기와 `--prepare --kubelet-inputs`를 연결했다. fsGroup 보조 그룹·AppArmor 필드 부재·CPU thermal masked 경로·최종 SELinux 활성 조건을 정확히 작성한다. 기존 정책 덮어쓰기·received CRI/Pod 정책 채택·guard 완화·새 source/profile/권위 journal/회계기0이다.

원래 kubelet PID/start ticks/실행 파일과 pidfd를 유지해 읽은 입력에서 AMD thermal16·ARM0, host search `.`와 양 노드 SELinux 비활성을 확인했다. 최종 owner-root pure 준비2가 통과했다. 영구 image523/host557(payload705·source11/2)·RBAC/Secret/Pod·native/signal/GPU/DB 변경0이며 actor/SELF는 CLOSED다. 실제 full CRI/Allocate/GPU/적격 반환/비영 정산 수용은 아니다.

최종 관련13파일 **670 수집/실행/통과**(신규63·JUnit235.22초·경고3·fail/error/skip0·source1526/collection exact)다. 전체575파일 **16,472 수집만/전수 실행0**이다. 초기196·보정 전662 통과/16,464 수집은 합산0·새 /tmp DB fixture 종료다. 공식 user API/CLI TLS·gp_api native DB TLS READ ONLY의 동일 Ready scope3/placement2/Draft1/policy2/Credit·중앙0·제품4/Secret/API·DB Pod/node/helper 유지다. 다른source1523/native70·SQL/lock63·원본11/frozen45·서명 이력·직전 private4808 보존·보존35DB/Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 한정 live Kubernetes/operator 자격 custody·fresh original SELF/caller·manager/primary/kubelet 전 수명 → 한 coherent 공급/current → 공식 실제 group/Pod·full CRI/OCI·first whole/Owned·조건부 원복 → GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 완료한 resource/CDI/control/security/DNS/mount 작성기 반복 확장·같은 승인 재질의0·첫 배포판 미완료다.

## v0.565 이력 — 독립 plugin 제어 환경·원래 중앙 program 연결

[구현·실제 경계](../../design/runtime-device-plugin-controls-program-v0565.md)/[검증](../../evidence/runtime-device-plugin-controls-program-v0565-2026-10-12.json). 기준 `55c3239` / schema062. 독립 세 bool flag로 정확한 `NVIDIA_GDRCOPY/GDS/MOFED=enabled`만 작성하고 기존 manager `gpu.runtime_environment`를 원래 startup·ServingProgram·full CRI·최종 OCI 검사에 연결했다. 받은 요청에서 정책을 만들지 않고 누락/추가/변경/중복·중앙 env 충돌·고정 후 drift를 거절한다. 원래 중앙 draft/intent hash·current/CAS/멱등성·불변 이력·usage/release/원장/Credit·원자 회계/감사 유지·새 source/profile/권위 journal/회계기0이다.

양 노드 원래 plugin PID1 실행 파일/argv·allowlisted flag 환경·동일 바이너리 기본값을 독립 읽어 세 flag=True를 확인했다. 직전 후보의 제어 literal3만 추가한 owner-root pure 준비2가 통과했다. Allocate RPC·RDMA/device/hook/native 권위·실제 GPU/반환/정산 수용은 아니다. 제품 image523/host557(payload705·source11/2) 설치는 그대로이고 original actor/SELF는 종료 상태다. 같은 승인 재질의·plugin DS/host/권한/GPU/DB 쓰기·새 source current 수용0이다.

최종 관련15파일 **625 수집/실행/통과**(507+118·신규61·JUnit511.08초·경고4·fail/error/skip0·source1525/collection exact)다. 전체574파일 **16,409 수집만/전수 실행0**이다. 초기1fail/93pass·보정94pass 합산0·원래 producer 고정 전 TEST 입력 순서만 보정·guard 완화0·새 /tmp DB fixture 종료다. 다른source1518/native70/SQL·lock63/원본11/frozen45/서명 이력/직전 private4720 보존이며, 공식 user TLS·gp_api native DB TLS READ ONLY의 동일 Ready scope3/placement2/Draft1/policy2/Credit·중앙0·제품4/Secret/API·DB Pod/node/helper를 확인했다. 보존35DB·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 남은 독립 security/DNS/mount·full actual CRI/OCI·한정 live Kubernetes 자격 custody를 연결한다. 완료 control/GET/source 공급 반복·새 사용자 Draft/placement 생성0이다. fresh original SELF/manager-primary-kubelet 전 수명과 한 coherent 공급/current → 공식 actual group/Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 선택 기능 확대0·첫 팀 사용 배포판 미완료다.

## v0.564 이력 — 실제 member GET 연결·MOFED metadata 권위 분리

[구현·실제 경계](../../design/runtime-member-reads-mofed-metadata-v0564.md)/[검증](../../evidence/runtime-member-reads-mofed-metadata-v0564-2026-10-12.json). 기준 `50970d6` / schema062. 기존 scope/catalog/current·불변 install journal로 실행 SA의 자기 namespace StatefulSet·지정 RuntimeClass **GET-only4개**를 실제 설치·보존했다. reopen POST0·현재 권한/UID 재검사, native TLS SSR1·SSAR22(허용8/거절14)·지정 GET5(200·UID 일치)를 확인했다. list/watch/write·다른 대상·Secret/Pod 생성 권한은 추가하지 않았다. 같은 승인 재질의0이다.

기존 CDI 비교기에 명시적 `mofed_metadata_only=True`의 정확한 ARM 추가 이름 하나만 허용했다. legacy·full GPU UUID/ordered opaque/S1·중앙 환경/usage/release/원장/Credit·현재 권한/CAS/멱등성·불변 이력·원자 회계/감사를 유지했다. 실제 양 노드 pure 정적 준비2가 통과했지만 RDMA/device/hook/mount/env/OCI 권위는 추가0이다. original actor/SELF는 종료 상태이며 제품 image523/host557(payload705·source11/2) 설치 변경0·full actual CRI/OCI/GPU/반환/정산 수용은 아니다.

최종 관련12파일 **448 수집/실행/통과**(434+14·신규55·JUnit306.82초·경고4·fail/error/skip0·source1523/collection exact)다. 전체573파일 **16,348 수집만/전수 실행0**이다. 초기 실패2+3·중간44/51/92pass 합산0·새 /tmp DB fixture 종료다. 다른source1517/native70/SQL·lock63/원본11/frozen45/서명 이력/직전 private4584를 보존했다. 제품4/Secret/API·DB Pod/node/helper·같은 Ready scope3/placement2/Draft1/policy2/Credit·native DB TLS READ ONLY 중앙0을 확인했다. private relay pidfd 종료/port 폐쇄·임시 shm token 정상 정리 확인, host/GPU/DB 쓰기·보존35DB/Unknown/Credit/slot 강제 해제0·이번 fresh source TLS current 수용0이다.

**다음 개발·시험:** P1-O3 device-plugin 제어 환경의 독립 중앙 program 계약·security/DNS/mount·전체 실제 CRI/OCI·한정 live Kubernetes 자격 custody를 연결한다. fresh original SELF/manager-primary-kubelet 전 수명과 한 coherent 공급/current → 공식 actual group/Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 완료 GET/source 공급 반복·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.563 이력 — 실제 device-plugin CDI 계약·실행 계정 TLS 검증

[구현·실제 경계](../../design/runtime-device-plugin-cdi-access-v0563.md)/[검증](../../evidence/runtime-device-plugin-cdi-access-v0563-2026-10-12.json). 기준 `3c86f28` / schema062. 원래 CDI 비교기에 명시적 `k8s.device-plugin.nvidia.com/gpu=` qualifier만 추가했다. legacy 기본값·전체 ordered opaque/S1·현재 권한/CAS/멱등성·중앙 usage/release/원장/Credit는 유지·새 profile/source/회계기0이다.

현재 plugin/CDI/GPU mapping을 독립 읽어 AMD pure 정적 준비1을 수용했으나 ARM의 실제 `mofed=all` 추가 class는 기존 guard로 거절했다. 기존 실행 SA의 native TLS SSR1·SSAR13과 named GET4(200·UID 일치)를 확인했다. 지정 RuntimeClass GET403·자기 namespace StatefulSet GET 거절이 남는다. 진단 오류와 임시 shm token 파일1의 정확한 SHA/owner/0600 제거·최종 정상 정리도 보존했다. 제품 image523/host557(payload705·source11/2)·종료한 actor를 구분한다. 새 RBAC·host 쓰기·설치/GPU/예약/DB 변경0이며 실제 first whole/Owned·물리 반환·정산 수용은 아니다.

최종 관련10파일 **558 수집/실행/통과**(신규37·188.00초·경고2·fail/error/skip0·동일 source·collection/JUnit exact)다. 전체571파일 **16,293 수집만/전수 실행0**이다. 초기95·정렬 전558을 합산0·새 /tmp DB fixture 종료·다른source1519/native70/SQL·lock63/원본11/frozen45/서명 이력/직전 private4478 보존이다. 최종 공식 user TLS·gp_api native DB TLS READ ONLY의 같은 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0·제품4/Secret/API·DB Pod/node/helper를 확인했다. 보존35DB·Unknown/Credit/slot 강제 해제0·이번 fresh source TLS current 수용0이다.

**다음 개발·시험:** P1-O3 지정 RuntimeClass·namespace StatefulSet GET-only를 기존 공식 scope/catalog/current/CAS에 연결하고 ARM 추가 CDI의 opaque 비교와 OCI/RDMA/device 권위를 최소 계약으로 분리한다. 남은 독립 security/DNS/mount/full CRI·OCI·live 자격 custody → fresh original SELF/manager-primary-kubelet 전 수명 → 예약 전 검사/공식 actual group·Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 → P3 운영/RC/최종 전수다. 같은 승인 재질의·완료 공급 반복·선택 기능 확대0·첫 팀 사용 배포판 미완료다.

## v0.562 이력 — 독립 Guaranteed 자원 작성

[구현·운영 계약](../../design/runtime-independent-guaranteed-resources-v0562.md)/[검증](../../evidence/runtime-independent-guaranteed-resources-v0562-2026-10-12.json). 기준 `f579bcf` / schema062. P1-O3의 독립 Guaranteed 자원 작성과 공식 `--prepare --kubelet-resources`를 연결했다. 여섯 키/네 빈 slot·현재 member/native 심사·중앙 usage/release·원장·Credit를 유지한다. 기존 resource 정책 덮어쓰기·새 profile/source/journal/회계기0이다.

양 노드 실제 configz/MemoryQoS metric/원래 kubelet·host hugepage 순서/swap controller를 독립 읽고, 최종 pure 작성기5개를 stdin 메모리에서만 사용해 owner-root 정적 검사2를 수용했다. 후보 OOM -998→-997·미확인 OOM-group 제거·각 node hugepage zero limit을 보정했다. 제품 image523/host557(payload705·source11/2) 설치 변경0·이전 actor/SELF lifetime은 종료 상태다. 전체 CRI/OCI·first whole/Owned/GPU/적격 반환·비영 정산 수용은 아니다.

최종 관련8파일 **463 수집/실행/통과**(신규82·177.66초·경고2·fail/error/skip0·동일 source·collection/JUnit exact)다. 전체570파일 **16,256 수집만/전수 실행0**이다. 초기66·중간450/462 통과와 최초 CLI 회귀460통과/2시험 예외 오류를 최종에 합산하지 않는다. 기존 guard를 유지하고 시험 예외 기대값을 수정·CPU int64 곱셈 경계를 보강했다. 새 /tmp DB fixture 종료·다른source1517/native70·SQL/lock63·원본11/frozen45/서명 이력·직전 private4342 보존이다. 공식 사용자 TLS·gp_api native DB TLS READ ONLY에서 같은 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0·제품4/Secret/API·DB Pod/node/helper를 확인했다. 이번 source TLS current 새 수용0·host/cluster/DB 변경·보존35DB/Unknown·Credit·slot 강제 해제0이다.

**다음 개발·시험:** 완료한 자원 작성·설치/source 공급은 반복하지 않고 P1-O3 남은 독립 security/DNS/mount/CDI/OCI 호환과 live operator·한정 Kubernetes TLS custody를 연결한다. 같은 scope3/placement2에서 fresh original SELF/caller·manager/primary/kubelet의 전 수명 유지→예약 전 검사→공식 actual group/Pod→first whole/Owned·조건부 원복→실제 GPU·독립 allocation/fence/raw/headACK/current/적격 반환·기존 비영 정산/다중 노드→같은 설치 P2→P3 운영/RC/전수다. 같은 승인 재질의0·첫 팀 사용 배포판 미완료다.

## v0.561 이력 — 양 노드 실제 예약 전 template 준비

[실제 수행·운영 경계](../../design/runtime-actual-pre-reservation-template-v0561.md)/[검증](../../evidence/runtime-actual-pre-reservation-template-v0561-2026-10-12.json). 기준 `58ccd79` / 제품 소스560 / schema062. 동일 승인 native13·격리 system namespace의 CPU Pod2에서 양 노드 original PID1 manager/primary stream/kubelet pidfd를 같은 live parent에 보존하고 각3회 current poll했다. source11·2/설치557·caller/layout/driver/infrastructure 입력을 담은 candidate template2가 기존 예약 전 pure API/private-FD 발행을 통과했다. 미래 group/Pod selector/name/binding/deadline/CID0·네 slot은 원래 빈 값이다. operator plan/release session nonce는 권위가 아니다. 새 source/profile/journal/key/회계기0이다.

native root와 shim routing root를 분리해 현재 prefix `state/native-runc`0700 leaf2만 최초 준비·원래 pin/빈 상태로 보존했다. 검증된 개발560 순수 작성기4개는 임시 stdin 입력뿐이며 host/native 설치557 덮어쓰기0이다. 원래 holder2는 정상 FD close/cgroup-view 원복/exit0 했으므로 지금 live lifetime을 주장하지 않는다. 이번 Pod2/NetworkPolicy2만 UID/RV 조건 정리·독립 부재4를 확인했다. source TLS current 준비 전8/정리 후8·원문28/layout29/key2/노드·제품4/Secret/API·DB/node/helper와 같은 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0을 확인했다. 부재·빈 ACK/원문·prepared hash는 물리 권위가 아니다.

**이번 pytest 수집/실행/통과0**·제품source1519/native70 변경0이다. 직전 동일 source 관련1,152 통과/전체16,174 수집만은 이전 결과이며 새 통과로 재표시0이다. 문서/design/OpenAPI/CRI/diff·링크/비밀 검토 및 SQL·lock63/원본11/frozen45/서명 이력/직전 private4224 보존을 확인한다. 초기 AMD namespace-relative cgroup identity 거절은 host 쓰기 전 실패로 보존했고 기존 OriginalCgroupView 진입/원복으로 새 label을 검증했다. guard 완화0이다.

actual CRI/OCI byte/의미 호환·live transport·retained SELF lifetime·first whole/Owned/GPU/반환/정산은 **미완료**다. 후보의 DNS/security/resource/mount/CDI와 아직 공급하지 않은 token/CA 경로를 actual 수용으로 해석하지 않는다. 같은 승인 재질의·source CAS/FIRST/raw/ACK·키/CNI/capsule 재공급·kubelet route/signal/BPF/GPU/reserve·manual DB/보존35DB/Unknown·Credit·slot 강제 해제0이다.

**다음 개발·실제 시험:** P1-O3 같은 scope3(`d6554cc2-8358-4da8-824d-382bb528c0e7`, 만료 `2026-10-12T14:21:25.133645Z`)/placement2/설치557/source11·2에서 독립 actual CRI/OCI 정책·live transport를 완결하고 fresh original parent의 실제 caller/SELF·manager/primary/kubelet를 전체 수명 유지→예약 전 검사→공식 actual group/Pod→first whole/Owned·조건부 원복→GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드다. 종료한 owner/FD metadata를 채택하지 않는다. 그 뒤 같은 설치 P2→P3 운영/runbook·RC/전수다. **첫 팀 사용 배포판은 미완료**다.

## v0.560 이력 — 예약 전 독립 입력 검증·실제 selector 후속 연결

[구현·운영 순서](../../design/runtime-pre-reservation-member-preparation-v0560.md)/[검증](../../evidence/runtime-pre-reservation-member-preparation-v0560-2026-10-12.json). 기준 `0e45f7d` / schema062. 기존 compiler에 예약 전 `--prepare`와 실제 `--member` 연결을 추가했다. selector/Pod name은 None·빈 값으로도 만들지 않고 네 빈 slot·원래 operator template을 보존한다. 준비 결과는 기동 선언이 아니며 기존 startup/Owned/member 조회가 거절한다. 실제 selector를 붙일 때 모든 정적 검사를 다시 수행하고 기존 compiler와 byte-exact 같은 unbound 선언을 만든다. 이후 원래 중앙/graph/권한/native 심사를 생략하지 않는다. 새 실행 profile/source/journal/회계기0·기존 Pod-bound termination UUID/path·중앙 usage/release·원장·Credit 유지다.

관련25파일 **1,152 수집/실행/통과**(800+352·신규53·고유 case·동일 source·collection/JUnit exact), fail/error/skip0·경고4·합산720.64초다. 전체569파일 **16,174 수집만/전수 실행0**이다. 초기 시험 alias 오류2·sandbox kernel fixture 오류17·시험명 collection exit4/실행0과 release FIRST에 없는 session 참조 거절은 최종에 합산하지 않는다. 새 /tmp fixture 종료·자체 PostgreSQL 잔존0·source1519 중 기존4 변경/신규test1·다른1514/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private4141 보존이다.

실제 readonly host 입력에서 양 node UID/boot·설치557/manifest/native ELF·원래 kubelet/primary/PID1·driver/GPU mapping·infrastructure3/노드를 확인했다. 같은 AMD source11·ARM2의 실제 TLS current 각4와 원문28/layout29/CNI6/key2/노드·기존 user/pause archive를 검증했다. 공식 user TLS 및 gp_api native TLS READ ONLY에서 같은 Ready scope3/current placement2/Draft1/policy2/Credit·group/예약/hold/authority/usage/ledger0을 확인했다. 제품4 UID/fullspec/Ready1·API/DB Pod/Secret·node/helper 보존이며 scope-worker 원래 Pod 보존은 주장하지 않는다.

제품 image523 / 실제 host557(payload705·source11/2) / 개발560을 구분한다. 새 기능 host 영구 설치·완전 actual first-start template·retained original native lifetime·first whole/Owned·GPU·반환·정산은 미완료다. 이번 cluster/host 쓰기·source CAS/FIRST/append/ACK·capsule/CNI/key 재공급·native/kubelet signal/BPF/GPU/start/reserve0·보존35DB/DB 수동 변경/Unknown·Credit·slot 강제 해제0다. 새 fixture 읽기 token2는 같은 issuer/key/subject·private /tmp뿐이며 제품 자격 회전0이다. 같은 승인 재질의0·읽기/준비/fixture를 물리 권위로 해석0이다.

**다음 개발·실제 시험:** P1-O3 같은 Ready scope3(`d6554cc2-8358-4da8-824d-382bb528c0e7`, 만료 `2026-10-12T14:21:25.133645Z`)/placement2/설치557/source11·2에서 original parent/SELF·manager/primary/kubelet와 독립 actual 입력을 고정→예약 전 검증→공식 actual group/Pod selector→기존 first whole/Owned·조건부 원복→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드다. 이후 같은 설치 P2 사용자/복구→P3 운영/runbook·RC/최종 전수다. operator 작성기만을 이유로 완료 공급/source 회전을 반복하거나 optional 범위를 늘리지 않는다. **첫 팀 사용 배포판은 미완료**다.

## v0.559 이력 — 만료 scope 정리·같은 사용자 placement의 현재 연결

[실제 수용·운영 절차](../../design/runtime-current-user-scope-placement-v0559.md)/[검증](../../evidence/runtime-current-user-scope-placement-v0559-2026-10-12.json). 기준 `061750b` / schema062. 공식 TLS/READ ONLY DB에서 이전 scope Absent3·활성/Unknown group/예약/hold0을 확인했다. 같은 프로젝트·두 노드·기존 quota의 공식 새 scope `d6554cc2-8358-4da8-824d-382bb528c0e7`를 최초 생성11회로 Ready3 수용하고 scope-worker 원래 Deployment UID/full spec/Ready1을 복구했다. 새 namespace `gpu-platform-p-e120bd32-d6554cc28358`, 만료 `2026-10-12T14:21:25.133645Z`다. 이전 scope의 만료 연장·새 프로젝트/Unknown 우회0이다.

공식 named4/catalog10 설치·GET-only reopen, 원래 kube-system GET-only2 보존·실제 scoped subject2/worker subject1의 native TLS SSR와 SSAR43을 확인했다. 만료 scope의 잔여 named2/catalog8만 원래 UID/RV로 삭제·전체 target4/10 부재를 확인했다. 과거 private 원본 변경0이며 별도 metadata 사본에서 정리했다. 같은 placement ID `db5d581c-7536-4759-9bc3-8c438e9dc0e9`의 generation1→2 CAS/정확 재전송/Forbidden·stale CAS·키-body 충돌 거절/현재 dependency-check를 실제 수용했다. 기존 Draft1/policy2/Credit·그룹/예약/hold/usage/ledger0을 유지했다. dependency-check는 admission/execution 권한이 아니다.

관련14파일 **264 수집/실행/통과**(202+62·고유 case·동일 source·collection/JUnit exact), 신규0·fail/error/skip0·경고4·697.90초다. 전체568파일 **16,121 수집만/전수 실행0**이다. 최초 sandbox socket 거절(1fail/81pass/120error), 부재 미확인 거절과 relay 참조 날짜 오류는 보존·최종 통과 합산0이다. 새 /tmp fixture DB 종료·자체 잔존0, source1518/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3791 보존이다.

제품 image523와 v558의 host557/payload705/AMD source11·ARM2를 구분한다. 이번 host/source current 새 수용·capsule/CNI/key 공급/CAS/FIRST 반복0·native daemon/kubelet signal/BPF/GPU/start/reserve0이다. scope-worker Pod의 정상 교체는 원래 Pod 보존이나 GPU 반환이 아니다. 효과 전 subject·UID/boot·영향을 동일 승인과 대조했고 같은 승인 재질의0·Secret/DB PVC 변경0·manual SQL/보존35DB/Unknown·Credit·slot 강제 해제0이다. own loopback relay는 원래 pidfd terminal/port 폐쇄를 확인했다.

**다음 개발·실제 시험:** P1-O3 새 Ready3/current placement2와 설치557/source11·2를 재사용해 독립 actual recipes·공식 실제 group/Pod selector와 한 retained original manager/primary/kubelet first whole/Owned·조건부 원복을 연결한다. 효과 직전 source/current scope/권한/UID/boot 재검사→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 비영 정산/다중 노드→같은 설치 P2 사용자/복구→P3 운영/runbook·RC/최종 전수다. 준비 없이 scope를 반복 생성하지 않고 optional 기능을 늘리지 않는다. **first whole/GPU/반환/정산·첫 팀 사용 배포판은 미완료**다.

## v0.558 이력 — 양 노드 GPU 소비 코드 공급·같은 source 현재성 연결

[실제 수용·경계](../../design/runtime-current-gpu-consumer-host-acceptance-v0558.md)/[검증](../../evidence/runtime-current-gpu-consumer-host-acceptance-v0558-2026-10-12.json). 기준 `8e9f612` / schema062. 고정 v557 AMD/ARM pair와 현재 wheel7·의존31/arch·payload705를 기존 공식 offline v6 설치물로 공급했다. 새 불변 prefix `runtime-pilot-fa84dc54c1e3783e8c11c0f145cade55`의 설치 CLI27·전체 payload·layout29·CNI6/arch·원래 archive/pause를 실제 검증했다. 기존 ID/principal/device/scope를 유지하여 공식 material v2 CAS AMD10→11·ARM1→2 각4·exact replay·새 epoch source 초기화/current·old token401/stale CAS412 각8을 수용했다. 원래 UID 정리 뒤 독립 helper가 TLS/current8·옛 파일/원문·키·설치와 빈 stage를 재검사했다. **first whole/Owned·실제 GPU·적격 물리 반환·비영 중앙 정산/다중 노드는 아직 미완료**다.

관련6파일 **174 수집/실행/통과**·신규0·fail/error/skip0·경고2·89.48초·같은 source/고유 case/collection-JUnit exact다. 전체568파일 **16,121 수집만/전수 실행0**이다. 이번 새 Go build0·직전 동일 소스 ELF6을 정확히 재사용했다. 제품/시험 source1518 변경0·native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3229를 보존했다. 중간 실패·과거 시험·실제 설치를 pytest 통과에 합산0이다.

양 노드 원래 CNI 자격의 과거 SHA 불일치를 공급 전에 거절했다. 파일 신원/config/ELF는 동일했고 독립 원래 CA·protected API service/Canal SA와 실제 TLS SelfSubjectReview로 현재 principal을 인증했다. 자격 원문 출력/복사·자체 회전0·과거 SHA 기록 수정0이며 새 bounded 공급은 현재 입력을 exact 고정했다. 동일 승인 installer3cap·RO host root/RW exact parent의 임시 CPU Pod4/정책4만 사용·원래 UID 정리했다. 제품 image523와 host source557를 구분하며 제품4/Secret/API·DB Pod/node UID·boot/helper·공식 사용자 Draft/scope/policy/Credit는 전후 보존했다. scope 만료 `2026-10-11T15:08:20.940314Z` 연장0·native daemon/kubelet signal/BPF/CNI ADD/DEL/GPU/group/예약·수동 SQL·보존35DB 시작/migrate·Unknown/Credit/slot 강제 해제0이다. 빈 ACK·등록/CAS·GET 부재를 allocation/fence/반환 권위로 보지 않는다.

**다음 개발·실제 시험:** P1-O3 설치된557/AMD11·ARM2를 재사용해 독립 actual first-start/native recipes·원래 manager/primary/kubelet lifetime→retained first whole/Owned·조건부 원복→실제 CUDA·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 비영 정산/다중 노드다. 효과 직전 현재 scope·권한·UID/boot/source·영향을 승인과 대조한다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 완료 공급/CNI/key/archive/source FIRST 반복·동일 승인 재질의·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.557 이력 — 원래 Go/containerd GPU 생성 전 원문 소비 연결

[구현·경계](../../design/runtime-original-gpu-oci-consumer-v0557.md)/[검증](../../evidence/runtime-original-gpu-oci-consumer-v0557-2026-10-11.json). 기준 `3755ac4` / schema062. 원래 full Create protobuf/unknown fields·SandboxStore/CNI·image/config·numeric user와 기존 pinned Python source를 Go 생성부에 연결했다. 같은 연결의 bounded 네 검사에서 현재 Create·중앙 program/환경·원문을 재검사한다. 기본 CDI/spec 대신 원문을 NRI·snapshot·store 전에 연결하고 NRI drift는 고쳐 쓰지 않고 거절한다. 불확실한 name/IO/directory/store/snapshot은 원래 containerd GC lease로 expiration 없이 보존하며 실패 context fallback·lease adoption이 없다. 기존 CPU/일반 처리·full handoff·중앙 usage/release/원장/Credit를 유지한다. **로컬 연결 완료이며 실제 creator/native/GPU·적격 반환·정산/다중 노드 수용은 미완료**다.

관련10파일 **231 수집/실행/통과**(신규19)·fail/error/skip0·경고2·332.10초·동일 최종 source/고유 case/collection-JUnit exact다. 별도 새 Go case event103(실제 client/specopts46×새 프로세스2·full Create/GC lease API11)은 Python 통과에 합산0이다. 실제 로컬 Go/Python kernel peer와 TEST store/snapshot/central/native를 구분한다. 전체568파일 **16,121 수집만/전수 실행0**이다. 초기 실패·보정 전 회귀/빌드는 최종 성공에 합산0이다. 최종 offline AMD/ARM daemon/shim/frontend ELF6·원래 upstream1409 전후 보존·source1518 중 기존2 변경/신규6·다른1510/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3129 보존이다.

이번 fresh cluster/API TLS/host 읽기·설치/source CAS·group/예약·kubelet signal·native/CNI/BPF/GPU 효과0이다. image523/host550 payload703·AMD source10/ARM source1은 이전 설치 증거이지 이번 current 수용이 아니다. 개발 payload705·새 ELF는 미설치다. GC lease/metadata·TEST/ACK를 allocation/fence/물리 반환으로 취급하지 않는다. 새 authority profile/journal/key/회계기·보존35DB 시작/migrate·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·실제 시험:** P1-O3 호환된 source/pair/payload 한 묶음의 공식 offline 공급과 같은 source material CAS/current를 연결한다. 효과 직전 현재 scope·권한/영향·UID/boot/source·원래 manager/primary/kubelet를 승인과 대조한다. retained first whole/Owned·조건부 원복→실제 CUDA/독립 allocation·fence/raw/headACK/current/적격 물리 반환/기존 비영 정산·다중 노드→같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 완료 archive/CNI/키/source FIRST 반복·동일 승인 재질의·scope 연장·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.556 이력 — 원래 GPU 생성 전 Python 원문 source 연결

[구현·경계](../../design/runtime-original-gpu-oci-source-v0556.md)/[검증](../../evidence/runtime-original-gpu-oci-source-v0556-2026-10-11.json). 기준 `60e3e2f` / schema062. 같은 원래 execution·GPU plan lease·이미지/CNI·현재 활성 Create 요청에 typed producer를 연결하고 기존 enrollment 채널로 생성 전 OCI 원문을 제공한다. 실제 Pod 전후·중앙 program/환경·Create SHA·numeric user/current를 재검사한다. producer I/O 전에 단 하나의 CID/입력·최초 시도를 보존하며 실패 후 재생성은 거절하고 동일 원문 재전송만 허용한다. store 이후 기존 전체 handoff에 원문 SHA를 대조하며 명시된 SHA를 덮어쓰지 않는다. **Go/containerd GPU 생성부의 소비 연결과 실제 GPU 수용은 아직 미완료**다.

관련22파일 **780 수집/실행/통과**(신규41)·fail/error/skip0·경고2·1414.55초·동일 최종 source/고유 case/collection-JUnit exact다. 실제 로컬 seqpacket/kernel peer·응답 유실·fork와 명시적 TEST execution/lease/central/native 포트를 구분한다. 전체567파일 **16,102 수집만/전수 실행0**이다. 초기 fixture 실패/중간 source-drift 및 집중 시험은 최종 통과에 합산0이다. 새 /tmp PostgreSQL 종료·source1512 중 기존6 변경/신규2·다른1504/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3063 보존이다.

이번 실제 cluster/API TLS/host 읽기·설치/source CAS·Go build·group/예약·native/CNI/BPF/GPU 효과0이다. image523/host550 payload703·AMD source10/ARM source1은 이전 설치 증거를 이어온 상태이지 이번 fresh current 수용이 아니다. 개발 payload705는 미설치다. 기존 중앙 usage/release·원장·Credit와 old bound/readonly/Owned 조건은 유지·새 profile/권위/회계기·보존35DB 시작/migrate·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 원래 Go/containerd GPU pre-store consumer를 연결한다. full Create protobuf SHA·현재 SandboxStore/image/config/CNI/user·pinned source를 대조하고 받은 원문을 실제 store 입력으로 연결하며 NRI 변경은 store 전에 거절한다. 부분 실패/응답 유실/재시작의 원래 시도 보존·동결 native70 보존·고정 upstream overlay/AMD·ARM paired build 및 실제 SpecOpts/transport 시험을 묶는다. 호환성 확보 후 한 번의 coherent 공급/current→retained first whole/Owned·조건부 원복→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환/기존 비영 정산·다중 노드→동일 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수다. 완료 archive/CNI/키/source FIRST 반복·동일 승인 재질의·scope 연장·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.555 이력 — 원래 GPU OCI 생성기 공통화·기존 발행 guard 유지

[구현·남은 연결](../../design/runtime-original-gpu-oci-renderer-v0555.md)/[검증](../../evidence/runtime-original-gpu-oci-renderer-v0555-2026-10-11.json). 기준 `1cdd819` / schema062. 독립 GPUSpec/DeadlinePlan/ServingProgram의 pure OCI 생성기를 기존 `prepare_bundle`과 공통화했다. 이전 commit과 발행 bytes/정책이 같고, 손상된 hook·추가 GID·namespace·환경·프로그램·자원·장치 rule은 기존 전체 spec 검사에서 파일 생성 전에 거절한다. 이미지/current/lease·원래 발행/cleanup·중앙 usage/release·원장·Credit는 유지한다. **GPU pre-store source/creator 연결과 실제 CUDA 수용은 아직 미완료**다.

관련12파일 **518 수집/실행/통과**(신규27)·fail/error/skip0·경고2·424.58초·동일 최종 source/고유 case/collection-JUnit exact다. 전체566파일 **16,061 수집만/전수 실행0**이다. 중간 source drift 회귀509/집중 시험은 최종 통과 수에 합산0이다. 새 /tmp PostgreSQL 종료·source1510 중 기존1 변경/신규 test1·다른1508/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3018 보존이다.

이번 fresh cluster/API TLS/host 읽기·source CAS·설치·group/예약·native/CNI/BPF/GPU 효과0이다. image523/host550 payload703·AMD source10/ARM source1은 이전 증거를 이어온 상태이지 이번 current 수용이 아니다. 개발 payload704·이번 함수는 미설치이며 v554 ELF6을 이번 소스의 빌드로 재표시하지 않는다. 새 권위/회계기·보존35DB 접촉·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 원래 GPU pre-store source/creator transport에 actual CID/accepted Create·이미지/CNI/retained lease/current를 동일 생성 시도로 연결하고 sole-first/원자 claim·불일치·응답 유실/재전송/경쟁/새 프로세스 재시작 경계를 검증한다. 호환성 확보 후 한 번의 coherent 공급/source current→실제 retained first whole/Owned·조건부 원복→GPU/독립 allocation·fence/raw/headACK/current/적격 반환/기존 비영 중앙 정산·다중 노드다. 이어 동일 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수다. 같은 승인 재질의·완료 archive/CNI/키/source FIRST 반복·scope 연장0·첫 배포판 미완료다.

## v0.554 이력 — 최초 사용자 OCI namespace 생성 연결

[구현·경계](../../design/runtime-original-application-namespaces-v0554.md)/[검증](../../evidence/runtime-original-application-namespaces-v0554-2026-10-11.json). 기준 `6fbcddd` / schema062. 고정 containerd의 전용 application 최초 spec 생성에서 private IPC/UTS와 원래 sandbox CNI 경로를 작성한다. 받은 OCI/CRI 원문을 바꾸거나 namespace·GPU 권위를 채택하지 않는다. 새 unbound compiler는 독립 Run/Create namespace ABI를 조회·효과 전에 거절/검사하며 old bound/Owned/current 조건·중앙 usage/release·원장·Credit는 그대로다. 일반 런타임·동결 native70/SQL·lock/원본11/동결45/직전 private2870 보존이다.

신규45 포함 관련17파일 **792 수집/실행/통과**·fail/error/skip0·경고2·254.56초·동일 source/고유 case/collection-JUnit exact다. 전체565파일 **16,034 수집만/전수 실행0**이다. 별도 실제 Go SpecOpts27 case를 새 프로세스2에서 시험했으며 Python 통과 수에 합산0이다. 동일 원문1409 전후 보존·AMD64/ARM64 daemon/shim/frontend ELF6 offline 빌드 성공은 cluster/native/GPU 수용이 아니다.

실제 양 노드의 원래 GPU infrastructure3씩·typed PID1 읽기·driver610.43.02/580.95.05·mapping/보호 major·CDI3/4·Pod/DS binding·configz/UID/boot/제품4/Secret/API·DB Pod를 읽고 전후 대조했다. FD는 진단 후 닫았으며 retained native lifetime이 아니다. 제품 image523/host550 payload703·source AMD10/ARM1은 이전 공급 기준으로 유지·이번 source CAS/host 설치/group/예약/native/GPU 효과0이다. 개발 payload704·namespace 수정은 아직 미설치다. 실제 CDI metadata의 hook·추가 장치/GID/env는 기존 closed GPU OCI와 맞지 않으며 실제 사용자 OCI 관측으로 표시하지 않는다.

**다음 개발·시험:** P1-O3의 남은 CUDA/CDI 최초 OCI 생성 경로를 독립 정책으로 닫고 임의 hook/graphics/장치 권한 확대 없이 기존 fullwire/current/CAS/S1를 보존한다. 호환성이 갖춰진 한 묶음으로 coherent 공급/source current→실제 group/Pod selector·원래 manager/primary/kubelet의 retained first whole/Owned·조건부 원복→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환·기존 비영 정산/다중 노드를 검증한다. 이어 동일 설치 P2 사용자/복구→P3 운영/RC/최종 전수다. 같은 승인 재질의·완료 source FIRST/CNI/키/archive 반복·scope 연장·Unknown/Credit/slot 임의 해제0·첫 배포판 미완료다.

## v0.553 이력 — ARM source FIRST·원래 FD 시작 준비 실제 수용

[실제 준비·경계](../../design/runtime-arm-source-original-preparation-v0553.md)/[검증](../../evidence/runtime-arm-source-original-preparation-v0553-2026-10-11.json). 기준 `4939915` / schema062. 승인된 AMD native13 CPU Pod에서 기존 typed manager/primary/kubelet kernel FD5를 한 세션으로 유지·current2회·close/원래 cgroup namespace 복구했다. 이 준비 세션은 native owner/accepted caller/first whole lifetime lease가 아니다. 양 노드의 실제 anchor/caller ELF·원래 PID1/kubelet 입력을 독립 수집했다.

ARM source4를 최신 host551 manifest/payload703에 공식 material v1 FIRST CAS0→1·exact replay·빈 source initialize/current reopen으로 처음 연결했다. stale CAS412×4·추가 변경0·정리 후 독립 TLS current8(AMD10/ARM1)·AMD 원문287/ARM 새28·capsule16/12/layout29/CNI6/key2/archive/parent pin 보존이다. 임시 CPU Pod2/정책2는 원래 UID 정리·실제 부재 확인, 제품4/Secret/API·DB Pod/node UID·boot/공식 사용자/scope/policy/Credit 보존이다. 빈 retained=ACK0·central session0을 allocation/fence/GPU/물리 반환 권위로 해석하지 않는다.

관련13파일 **669 수집/실행/통과**·신규0·fail/error/skip0·경고7·354.98초·동일 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**·source1504 변경0다. 효과 전 private 이미지 대조/전체-stat 비교 실패와 이전 입력 probe 실패를 보존했고 제품 guard/old Gap 완화·수정0이다. 새 회계기/권위0·보존35DB/수동 SQL/Unknown·Credit·slot 강제 해제0다.

**다음 개발·시험:** P1-O3 AMD source10/ARM source1·이미 공급된 compiler/CNI/키/archive를 재사용한다. 남은 독립 ARM infrastructure/native 선언·actual first-start recipes를 조합하고 공식 actual group/Pod selector→원래 manager/primary/kubelet를 실제 first whole 동안 유지하는 checked startup/Owned·조건부 원복→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 중앙 정산/다중 노드를 검증한다. 이어 동일 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 완료한 공급/source FIRST/준비 세션 반복은 다음 작업이 아니다. 첫 배포판 미완료·scope 만료 연장0·동일 승인 재질의0·효과 직전 현재 권한/UID/boot/source/영향 대조는 유지한다.

## v0.552 이력 — 최신 manifest에 기존 source4 실제 연결

[실제 연결·경계](../../design/runtime-current-manifest-source-acceptance-v0552.md)/[검증](../../evidence/runtime-current-manifest-source-acceptance-v0552-2026-10-11.json). 기준 `3a05e34` / schema062. 기존 AMD source ID4·principal/device/scope를 유지하고 공식 material v2 CAS9→10으로 host551의 payload703/current manifest에 연결했다. exact replay/FIRST/current reopen4·old token401×4/stale CAS412×4·원래 UID Pod/정책 정리 후 독립 TLS current4가 실제 통과했다. 옛 원문259+새28·옛 capsule16/layout29/CNI6/key2/user archive·parent/link·제품4/Secret/API·DB Pod/node UID·boot·공식 사용자/scope/policy/Credit 보존이다.

관련14파일 **686 수집/실행/통과**·신규0·fail/error/skip0·경고2·370.09초·동일 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**이다. 제품·시험 source1504 변경0·새 회계기/상태 권위/원래 Gap 수정0이다. 빈 retained=ACK0·central session0은 실제 allocation/fence/GPU/물리 반환·정산 권위가 아니다. 제품 image523/실제 host source550·AMD source10과 ARM source 미수용을 구분한다. 같은 설치물 재공급·동일 source 재회전은 다음 작업이 아니다.

**다음 개발·시험:** P1-O3 공급된 compiler/CNI/key/archive/source10으로 독립 actual first-start 입력·원래 caller/native anchor·ARM source/infrastructure·한 retained original manager/primary/kubelet FD lifetime/조건부 원복→공식 actual group/Pod selector·checked first whole/Owned→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환·기존 비영 중앙 정산/다중 노드다. 이어 동일 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 첫 배포판 미완료·scope 만료 연장0·효과 직전 current 권한/UID/boot/source와 영향 대조·동일 승인 재질의/Unknown·Credit·slot 강제 해제/새 프로젝트 우회0이다.

## v0.551 이력 — 최신 코드의 양 노드 실제 offline 공급

[실제 설치·경계](../../design/runtime-current-offline-host-acceptance-v0551.md)/[검증](../../evidence/runtime-current-offline-host-acceptance-v0551-2026-10-11.json). 기준 `cf3cd0c` / schema062. 제품·시험 source1504 변경0이며 source550의 CDI/Options/metadata/compiler를 기존 v6 capsule/공식 installer로 실제 양 노드에 공급했다. 각 payload703/CLI27/layout29/CNI6·설치된 RO 사용자 archive/pause 검증·원래 UID 정리/독립 readback을 수용했다. 키/Calico 자격/옛 capsule15·11/AMD 원문259·원래 layout/parent/link·제품4/Secret/API·DB Pod/node UID·boot·공식 TLS 사용자/scope/policy/Credit 보존·새 권위/회계기0이다.

관련21파일 **1,042 수집/실행/통과**·신규0·fail/error/skip0·경고2·329.20초·같은 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**이다. 설치된 양 아키텍처 공식 compiler의 TEST 선언2 성공/재시작 거절4는 실제 first-start/member/native/GPU 수용이 아니다. 원래 root owner guard의 TEST 거절1과 private driver 실패를 보존·guard 완화0이다. source9 TLS current 전후 fresh·CAS0이며 아직 host544 manifest binding이다. 제품 image523·host source550의 실제 설치와 개발/사용자 수용 수준을 구분한다.

**다음 개발·시험:** P1-O3 같은 ID4의 새 manifest 공식 CAS9→10·replay/FIRST/current/old token/stale CAS 거절·옛 Gap/원문 보존→이미 공급된 compiler/CNI/키/archive로 독립 actual first-start 입력·caller/native anchor·ARM source/infrastructure·한 retained original manager/primary/kubelet FD lifetime/조건부 원복→actual group/Pod selector·checked first whole/Owned→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환·기존 비영 중앙 정산/다중 노드다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 첫 배포판 미완료·scope 만료 연장0·효과 직전 current/권한/UID/boot/source와 host/CNI 영향 대조·동일 승인 재질의/완료 공급 반복/Unknown·Credit·slot 강제 해제/새 프로젝트 우회0이다.

## v0.550 이력 — 공식 offline member compiler·기동/복구 경계

[구현·경계](../../design/runtime-member-offline-compiler-v0550.md)/[검증](../../evidence/runtime-member-offline-compiler-v0550-2026-10-11.json). 기준 `4dba313` / schema062. 독립 설치 config·CRI 설정을 기존 unbound 선언의 빈4 slot에만 작성하는 공식 CLI를 연결했다. 같은 원래 caller predicate는 새 member 조회 전에만 적용하고 bound/readonly/Owned에는 새 gate를 넣지 않는다. 원래 exact fullwire/S1/current/lease/CAS·중앙 usage/release/원장/Credit 유지·새 profile/journal/source/권위/회계기0다.

신규56 포함 관련21파일 **1,082 수집/실행/통과**·실패/오류/skip0·경고2·300.35초·동일 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**이다. 실제 양 노드 설치 config/manifest/ELF3를 RO 대조하고 같은 설정으로 개발 호스트 공식 CLI의 TEST 선언2/새 프로세스 재시작 거절2를 실행했다. 실제 first-start/member/native/GPU 수용이 아니다. AMD source9 네 개의 공식 TLS current는 이번 fresh 읽기·새 token/key/CAS0다. 초기 오류·53/56 집중·변경 전1,034 통과는 최종 합산0이다.

**다음 개발·시험:** P1-O3 공식 compiler로 독립 실제 first-start 입력 조합·남은 caller/native anchor·ARM source/infrastructure·한 retained original manager/primary/kubelet FD lifetime/조건부 원복→새547..550 포함 coherent 설치/source current→공식 actual group/Pod selector·checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 중앙 비영 정산/다중 노드다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544 payload699/source9 유지·새 코드 미설치·이번 공식 사용자 API/CLI 새 읽기0·첫 배포판 미완료다. 같은 승인/CNI/key/archive 재사용·Unknown/Credit/slot 임의 해제/새 프로젝트 우회0·효과 직전 현재 권한/source/scope/UID/boot/version 및 영향 대조는 유지한다. 과거 다음 작업이나 TEST/GET/TLS를 실제 수용으로 대체하지 않는다.

## v0.549 이력 — 첫 Create metadata author와 Pod view

[구현·경계](../../design/runtime-member-container-metadata-v0549.md)/[검증](../../evidence/runtime-member-container-metadata-v0549-2026-10-11.json). 신규 runtime_member_container_metadata를 기존 runtime_member_create_policy에 연결했다. runtime_member_requests.pod_view는 삭제 유예 전후 변화를 포함한다. 신규 TEST Python/Go reference와 별도 fixture mod/sum은 동결 native70/lock을 변경하지 않는다.

신규60 포함 관련19파일 **907 수집/실행/통과**·실패/오류/skip0·경고2·388.90초·동일 최종 source/고유 case/collection-JUnit exact다. 전체562파일 **15,933 수집만/전수 실행0**이다. 실제 양 노드 v1.35.5+rke2r2·UID/boot 및 기존 API Pod hash2의 로컬 Go equality는 호환성 진단이며 사용자 Create/native/GPU 수용이 아니다.

**다음 개발·시험:** P1-O3 독립 first-start 선언 조합·남은 opaque/native/caller·ARM source/infrastructure·한 retained original manager/primary/kubelet FD와 조건부 원복→새547..549 포함 coherent 설치/source current→공식 actual group/Pod selector·checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드다. 이어 같은 설치 P2 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544/source9 유지·새 코드 미설치·source9 최신 실제 TLS current는 직전547·이번 공식 사용자 CLI/source TLS 읽기0·첫 배포판 미완료다. 같은 승인/CNI/key/archive 재사용·Unknown/Credit/slot 강제 해제0·효과 직전 current 권한/source/scope/UID/boot/version과 영향 대조는 유지한다.

## v0.548 이력 — native Options writer와 기존 handler 검사

[구현·경계](../../design/runtime-native-options-authoring-v0548.md)/[검증](../../evidence/runtime-native-options-authoring-v0548-2026-10-11.json). 신규 runtime_cri_options.native_options와 기존 runtime_daemon_process.runtime_handler_options를 연결했다. tests/test_runtime_cri_options.py와 tests/runtime_runc_options_fixture.go가 실제 upstream generated message/기존 CPU·GPU validator를 대조한다. 동결 packages/agent/native70 변경0·새 Go reference는 TEST 파일이다.

신규36 포함 관련10파일 **600 수집/실행/통과**·실패/오류/skip0·경고2·481.99초·동일 최종 source/고유 case/collection-JUnit exact다. 전체561파일 **15,873 수집만/전수 실행0**·초기26 중복 합산0이다. 양 노드의 기존 설치 config에서 독립 Options2개를 로컬 작성하고 원래 upstream bytes 전체/CPU·GPU validator4회가 수용했다. 이것은 실제 입력 custody/오프라인 검증이며 native Task/Create나 GPU 수용이 아니다.

**다음 개발·시험:** P1-O3 남은 Create fixed opaque·ARM source/infrastructure·원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결한다. 새547/548 구현을 포함한 coherent 설치/source current를 실제 효과 전에 확인→공식 actual group/Pod selector와 checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 중앙 비영 정산/다중 노드다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544 payload699 유지·새 코드 미설치·source9의 최신 실제 current는 직전547 증거·이번 공식 사용자 CLI/source TLS 읽기0이다. 이미 공급한 CNI/키/archive는 재사용하며 동일 승인 재질의·Unknown/Credit/slot 강제 해제0다. 효과 직전 현재 환경·권한·source/scope/UID/boot와 영향을 기존 승인과 재대조한다. 첫 배포판은 미완료다.

## v0.547 이력 — 기존 실행 코드의 CDI 비교 연결

[구현·경계](../../design/runtime-cdi-create-policy-v0547.md)/[검증](../../evidence/runtime-cdi-create-policy-v0547-2026-10-11.json). 신규 packages/agent/src/gpu_platform_agent/runtime_cdi_annotations.py는 순수 declaration/residue만 제공한다. 기존 runtime_gpu_host_execution._rpc_inputs/_independent_inputs/check_deferred_create에 연결하며 tests/test_runtime_cdi_annotations.py 신규58개가 있다. device_uuids=None 기존 signature는 유지하되 CDI-no-plan은 거절한다. source1494 중 기존 실행1 변경·신규2·기존1491 보존이다.

최종 관련28파일 **1,405 수집/실행/통과**·신규58 포함·실패/오류/skip0·동일 최종 source/고유 case/collection-JUnit exact다. 겹치지 않는 두 실행은 507통과(578.00초·경고2)와 898통과(595.72초·경고2)다. 전체560파일 **15,837 수집만/전수 실행0**·이전 실패/중복 통과 합산0이다. SQL001..062/uv.lock63/native70/원본11/동결45/서명 이력·직전 private1895를 보존했다.

**다음 개발·시험:** P1-O3 남은 독립 Create fixed/native 입력·ARM source/infrastructure·원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결한다. 새 CDI 구현을 포함한 coherent 설치/source current를 실제 효과 전에 확인→공식 actual group/Pod selector와 checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 비영 정산/다중 노드다. 이어 같은 설치 P2 사용자·복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544 payload699/source9 유지·새547 코드 미설치·첫 whole/GPU/반환/정산/첫 배포판 미완료다. 이미 공급한 CNI/키/archive 반복·같은 승인 재질의·Unknown/Credit/slot 강제 해제0이다. 효과 직전 현재 환경·권한·scope·UID/boot/source와 영향 범위를 기존 승인과 재대조한다.

## v0.546 이력 — 기존 installer만 재사용

[실제 준비](../../design/runtime-arm-native-input-preparation-v0546.md)/[증거](../../evidence/runtime-arm-native-input-preparation-v0546-2026-10-11.json). 제품 source1492 변경0·기존 `scripts/install_runtime_pilot_inputs.py`의 prepare-cni/prepare-native-keys·원래 loader/CLI/AuthorityRemote를 그대로 사용했다. ARM CNI6/키2 실제 생성·독립 RO 검증·원래 UID 정리 완료·새 profile/journal/권위/회계기0다. `runtime_cri_wire.create_opaque`는 기존 frozen proto의 `CDI_devices`와 annotation을 보존한다. 실제 CDI dual 방식의 request UUID 비교 연결은 다음 구현이며 수신 packet을 독립 정책으로 채택하지 않는다. 다음 P1-O3 개발·시험은 실제 CDI-only(annotations+CRI) 설정에 맞는 독립 Create 검증 연결이다. 독립 승인 device 목록과 일치하는 UUID annotation만 비교하고 원래 전체 wire/S1/current/native·중앙 usage/release·원장·Credit를 유지한다. 이어 ARM source/infrastructure·원래 caller incarnation·한 retained original manager/primary/kubelet FD와 조건부 원복→공식 actual group/Pod selector→checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·비영 정산/다중 노드다. 동일 설치 P2 사용자·복구→P3 운영/RC/최종 전수 실행 순서와 첫 배포판 종료 조건을 유지한다.

## v0.545 이력 — 기존 material/source/manager 재사용

[현재 상태](../../design/status.md)/[실제 검증](../../design/runtime-coherent-source-current-v0545.md). 기존 runtime_allocation_material/runtime_release_material·source_install/RuntimeAllocationSource/RuntimeReleaseSource·AuthorityRemote·PrivateSystemdManager를 설치된 host544에서 사용·제품 source1492 변경0·새 profile/journal/권위/회계기0이다. same-ID CAS8→9/exact replay/FIRST/current reopen4·old-token401×4/stale-CAS412×4·정리 후 독립 원문259/기존 pin 검증·같은 PID1 authenticated typed stream unit 조회를 실제 확인했다. 관련839 수집/실행/통과·전체15,779 수집만·image523/host shadow544/source9다. native lifetime lease/first whole/GPU/반환/비영 정산은 미완료다. P1-O3: source9/host544와 이미 공급한 원문·CNI·layout·키를 재사용한다. 남은 독립 Create fixed policy/native CRI·원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결하고, 공식 actual group/Pod selector→checked first whole/Owned를 검증한다. ARM 원래 CNI·키/source 준비와 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 usage/release·원장·Credit 비영 정산/다중 노드는 필수다.

## v0.544 이력 — 기존 wheel/capsule/installer 재사용

기존 scripts의 build_runtime_daemon_overlay/build_release_wheels/build_runtime_pilot_capsule/install_runtime_pilot_inputs와 fresh release-install probe를 재사용·제품 소스1492 변경0/새 profile·회계기0이다. host536 대비 payload delta는 runtime_image/runtime_gpu_host_execution/runtime_member_resolution/runtime_sandbox_user와 member sandbox/Create recipe 두 모듈이다. 양 노드699 payload actual SHA/CLI27·RO 원래 image 검증·AMD CNI6·layout29·원래 UID 정리를 수용했다. [현재 상태](../../design/status.md)/[계약·검증](../../design/runtime-coherent-host-supply-v0544.md). 관련1,573 통과·전체15,779 수집만·image523/host shadow544/source8 old536 binding·first whole/GPU/정산 미완료다.

## v0.543 이력 — 기존 installer native 키 명령

기존 `scripts/install_runtime_pilot_inputs.py`의 `prepare_native_keys`/명시적 CLI와 신규 `tests/test_runtime_pilot_native_keys.py`다. 원래 prefix/manifest FD·capsule current/독립 raw32·exclusive write/fsync/반환 전 양 파일 재검사를 구현했다. 기존 `runtime_bootstrap.key_at` 형식만 연결·source 키/프로필/journal/권위/회계 경로 변경0이다. [최신 상태](../../design/status.md)/[계약·검증](../../design/runtime-native-journal-key-preparation-v0543.md). 관련348 실행/통과·신규28·전체15,779 수집만·실제 AMD 키2 생성·독립 RO/원래 UID 정리·image523/host536/source8 유지·coherent code539..543 미설치다.

## v0.542 이력 — Create member 경로 recipe

기존 `packages/agent/src/gpu_platform_agent/runtime_member_resolution.py`와 신규 `runtime_member_create_policy.py`, `tests/test_runtime_member_create_policy.py`다. 같은 central/Pod graph에서 독립 승인 opaque의 `/tmp`·`/etc/hosts` host path만 작성하고 두 recipe를 제거/full inputs/current를 재검사한다. 다른 bytes/termination class/S1/native/회계 경로는 유지·incoming 정책 채택/새 profile/journal/권위/회계기0이다. [최신 상태](../../design/status.md)/[계약·검증](../../design/runtime-member-create-policy-v0542.md). 신규53·전체15,751 수집만·최종 관련21파일은 증거를 따른다. image523/host536/source8 유지·code542 미설치다.

최종 관련21파일 **1,110 실행/통과**·신규53·경고2·430.42초·전체15,751 수집만이다. scratch 수량은 기존 정확한 quantity projection의 path 문맥을 유지해 비교한다.

## v0.541 이력 — 닫힌 member 작성 recipe

기존 `packages/agent/src/gpu_platform_agent/runtime_member_resolution.py`와 신규 `runtime_member_sandbox_policy.py`, `tests/test_runtime_member_sandbox_policy.py`다. declaration에서 recipe/base 충돌을 조회 전 거절·bind_execution에서 같은 중앙 preparation/Pod graph 전후 확인·member 종속 opaque만 작성·recipe 제거/full inputs 재검사한다. 원래 runtime policy/current/native/lease/S1/CAS·usage/release/원장/Credit 경로는 유지한다. [최신 상태](../../design/status.md)/[계약·검증](../../design/runtime-member-sandbox-policy-v0541.md). 신규55/관련924 통과·새 profile/journal/권위/회계기0이다. 실제 RO 설정 확인은 user Run 수용이 아니며 image523/host536/source8 유지·code541 미설치다.

## v0.540 이력 — 기존 bound 검사 공유

`packages/agent/src/gpu_platform_agent/runtime_gpu_host_execution.py`의 `_independent_inputs`/`inputs`, `runtime_member_resolution.py`의 `declaration`, `runtime_sandbox_user.py`의 `validate_fields`와 `tests/test_runtime_member_input_preflight.py`를 변경했다. 기존 source/CRI/layout/device/user/driver/release 계약을 재사용·순수 정적 검사만 조회 전 수행한다. 실제 Binding/target/시간·중앙 graph/current·lease/native/effect-time/S1/CAS·기존 usage/release/원장/Credit 경로는 유지한다. [최신 상태](../../design/status.md)/[계약·검증](../../design/runtime-independent-input-preflight-v0540.md). 새 source/profile/journal/회계기·가짜 target/SHA0, 신규109/관련705 통과다. 실제 RO/current 읽기와 설치/native 수용은 구분·image523/host536/source8 유지·code540 미설치다.

## v0.539 이력 — 기존 verifier의 임시 디스크 의존성 제거

기존 `packages/agent/src/gpu_platform_agent/runtime_image.py`의 `BoundedReads.seekable`과 `_archive_tree`, `tests/test_runtime_image.py`만 변경했다. 원래 archive FD의 full diffID/gzip footer 읽기→같은 stream rewind/tree 대조·전후 identity를 사용하고 tempfile 쓰기를 제거한다. 기존 SandboxImageApproval/ImageRootfs·native/중앙 권한/회계 경로를 재사용한다. 신규19/32 reader/새 프로세스·관련435 통과다. [최신 상태](../../design/status.md)/[실제·구현](../../design/runtime-readonly-image-inputs-v0539.md). 두 host의 공급 원문과 메모리 verifier539는 실제며 image523/host package536/source8은 미변경·coherent 설치/native 수용은 미완료다.


## v0.538 이력 — 기동 자격의 원래 FD/출력 directory FD

기존 `scripts/materialize_nri_s1_pilot_credentials.py`의 `_original_input`, guarded runner, `dir_fd` 상대 exclusive write와 `tests/test_materialize_nri_s1_pilot_credentials.py`를 변경했다. 새 profile·API·journal·회계기·host package는 없다. [최신 상태](../../design/status.md)/[구현·검증](../../design/runtime-startup-credentials-current-v0538.md). 실제 bootstrap/current-source/CNI 대조는 기존 제품 클래스를 재사용했고 host536/source8을 유지한다. 실제 whole/GPU 수용은 미완료다.

## v0.537 이력 — 원래 Canal 입력 공급과 source8 실제 연결

[계약·구현](../../design/runtime-canal-inputs-source-binding-v0537.md)/[실제 source/CNI·최종 회귀](../../evidence/runtime-canal-inputs-source-binding-v0537-2026-10-11.json). 기준 `29ba490` / v0.536 / schema062다.
P1-O3 준비된 전용 경로에 기존 공식 installer의 `prepare-cni`를 구현했다. 원래 current prefix/manifest·CNI 디렉터리 inode와 보호된 original Canal 설정/ELF5/자격 메타데이터를 검사해 exact bytes6만 exclusive copy/fsync한다. 원래 Calico kubeconfig 경로는 유지·자격 복사/위임0·CNI ADD/DEL/daemon/native/host network 효과0이다. 기존/부분 생성은 보존·재시작/채택/자동 복구 거절·Owned/read/cleanup의 새 조건/새 journal/회계기0이다.
**실제 workstation1**에서 기존 source ID4·principal/device/scope를 유지하고 공식 source CAS7→8을 host536 manifest/prefix에 연결했다. 각 exact replay/FIRST/current reopen4·old-token401×4/stale-CAS412×4가 통과했다. 기존 원문203/새28·material/source leaf8·old capsule14·parent/link/mount를 보존했다. retained/head ACK0·central session0은 allocation/fence/물리 반환 권위가 아니다.
같은 승인3-cap/hostPID/Unconfined/RO host root/RW exact parent 임시 CPU Pod1/API-IP TCP8443 egress 정책1을 사용했다. official installer SHA를 검증하고 AMD prefix `runtime-pilot-cdb7d5ee61934db68708d5eb723487de`의 CNI ELF5/설정1을 실제 공급했다. 원래29 디렉터리 pin·copied6 inode/SHA·원본 CNI/자격과 다른 빈 구조를 원래 UID 정리 전후 independent RO helper로 대조했다. system Pod0·Calico 자격/원문/Unknown/기존 제품은 보존했다. **ARM CNI 공급/실제 CNI 실행은 아직0**이다.
신규25 포함 관련12파일 **628 수집/실행/통과**·fail/error/skip0·경고2·최종 source/고유 case/collection-JUnit exact다. 전체556파일 **15,470 수집만/전수 실행0**이다. 32 경쟁·부분 실패/새 프로세스 재시작 거절·원본/복사 bytes drift·directory 교체·malformed pin/profile/ELF/link를 시험했다. 초기사례18/보강21/변경 중 회귀488은 중복 합산0이다. Ruff/format2·mypy1·설계/OpenAPI/CRI descriptor/diff 통과다.
source1486 중 installer1 변경·다른1485/native70·SQL/lock63·원본11/frozen45/signed history·직전 private209+98+46+42+343 보존·새 /tmp 시험 PostgreSQL 잔존0이다. source1487·신규 test1·package payload697/host wheel/capsule/native ELF 변경0·새 build/rollout0이다. 최초 fixture 부모0775 거절3은 TEST private0700으로 보정·제품 guard 완화0이다. CNI metadata 경로 추정 실패3/FD 사전 guard 실패1/감사 필드명 오류를 기록했다. 실제 CRI info로 original CNI 기본 경로를 확인·FD guard 변경 없이 독립 같은 inode/bytes/actor 확인 뒤 최초 copy만 실행했다. FD 실패 원인은 미확정이다.
공식 TLS CLI 전후 제품4 UID/spec/Ready1·API/DB Pod/Secret hash·node/boot/helper·Draft1/placement1/Ready scope5/policy2/Credit 유지다. 기존 fixture read token2 재사용·새 token/제품/Rancher/CNI 자격·scope 연장0·만료 `2026-10-11T15:08:20.940314Z`다. 제품 image523/host 공급536 유지·source8·CNI 공급기537이며 host write는 실제다. 새로운 user group/예약/GPU/first whole/기존 비영 정산·kubelet 신호/device BPF·수동 DB/보존35DB/old pilot 접촉0이다.
**완전한 독립 입력·checked first whole/Owned·실제 GPU·독립 물리 반환·기존 비영 중앙 정산·첫 배포판 미완료**다. copy/source 등록/빈 ACK/Pod 부재를 native/fence/반환/회계 권위로 해석0이다.
**다음 P1-O3 개발·시험:** 이번 prefix/source8/AMD CNI 실제 pin을 유지·다음 capsule/source 공급을 반복하지 않는다. first whole에 필요한 sealed bootstrap/permission 자격·완전한 독립 opaque/native·actual group/Pod selector·원래 manager FD 수명/조건부 복구를 연결한다. 효과 직전 source/scope/권한/UID/boot/primary feature·실제 Canal의 credential/IPAM/log/cache/host route·NP 영향을 기존 승인과 대조→checked first whole/Owned다. static 준비 없는 Unknown/일회성 SELF probe0이다.
이어 ARM original CNI/실제 CNI-NP·GPU/독립 allocation-fence/raw/headACK/current/물리 반환·기존 usage/release/원장/Credit 비영 정산/멀티노드→같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·선택 기능/종료 조건 축소0이다.

## v0.536 이력 — 전용 빈 디렉터리 준비와 양 노드 실제 설치

[계약·구현](../../design/runtime-private-layout-host-supply-v0536.md)/[실제 두 노드·최종 회귀](../../evidence/runtime-private-layout-host-supply-v0536-2026-10-11.json). 기준 `7391bef` / v0.535 / schema062다.
P1-O3 explicit private layout을 기존 offline installer의 `prepare-layout`으로 구현했다. 원래 prefix inode/manifest·기존 capsule 전체 hash를 검사하고 고정 빈 디렉터리29만 exclusive mkdir/FD pin/fsync로 만든다. 기존·부분 생성은 보존/재실행 거절·자동 채택/복구/정리0이다. Owned 복구의 새 조건이나 새 journal·권위·회계기를 만들지 않는다.
개발533/534/535를 포함한 coherent offline ELF6·제품 wheel7·의존31/arch·payload697을 새 prefix `runtime-pilot-cdb7d5ee61934db68708d5eb723487de`로 **workstation1/AMD64와 spark-6bd6/ARM64에 실제 설치**했다. 공식 CLI27/파일46·payload697·native version/config dump·원래 FD 없는 frontend exit2를 검증했다. 노드별29개의 실제 원래 inode/빈 구조를 임시 자원 정리 전후 대조했다. 이는 실제 host write이며 first native/GPU 수용은 아니다.
기존 승인3-cap installer/hostPID/AppArmor Unconfined/RO host root/RW exact parent 범위다. 임시 CPU Pod2/label deny-all 정책2만 만들고 원래 UID 조건으로 정리했다. old capsule13/9·AMD 원문203·parent/link/mount/defaults/99 부재와 제품4 UID/spec/Ready1·API/DB Pod/Secret hash·node/boot/helper를 보존했다.
신규30 포함 관련8파일 **274 수집/실행/통과**·fail/error/skip0·경고2·최종 source/고유 case/collection-JUnit exact다. 전체555파일 **15,445 수집만/전수 실행0**이다. 32 경쟁 단일 승자·mkdir/fsync 부분 실패/재실행·기존 파일/dir/link의 새 격리 프로세스 거절12·prefix 교체/manifest 변조를 시험했다. 집중30/보강 전274를 중복 합산0·Ruff/format2·mypy1·설계/OpenAPI/CRI descriptor/diff 통과다.
source1485 중 기존 installer1만 변경·다른1484/native70·SQL/lock63·원본11/frozen45/signed history·직전 private98+46+42+343 보존·새 /tmp 시험 PostgreSQL 잔존0이다. source1486·신규 test1이다. 초기 존재하지 않는 시험 선택 exit4/실행0·typing1·시스템 Python import 실패2는 기록·제품 guard 완화0이다.
공식 TLS CLI 전후 Draft1/placement1/Ready scope5/policy2/Credit 유지다. 같은 issuer/key/subject의 1시간 fixture 읽기 token2만 사용·제품/Rancher 자격 회전/범위 연장0·만료 `2026-10-11T15:08:20.940314Z`다. 제품 image523 유지·host supply536·source 마지막 revision7 유지/**이번 CAS0**다. 원문·journal 내용·키·CNI 실행 설정·daemon·kubelet 신호/device BPF·새 예약/group/GPU·수동 DB/보존35DB/old pilot 접촉0이다.
**완전한 독립 입력·checked first whole/Owned·실제 GPU·독립 물리 반환·기존 비영 중앙 정산·첫 배포판 미완료**다. 빈 디렉터리/설치/ACK/Pod 정리를 allocation/fence/반환/회계 권위로 해석0이다.
**다음 P1-O3 개발·시험:** 이번 원래 pin을 유지하고 actual CNI/밀봉 자격/완전 독립 opaque·native 선언을 준비→같은 공식 source CAS7→8을 이번 manifest/prefix에 연결·replay/old-token/stale-CAS/current reopen→actual group/Pod selector/원래 manager FD 수명/조건부 복구→checked first whole/Owned다. 완료 공급 반복·static 준비 없는 Unknown/일회성 SELF probe0이다.
이어 실제 GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 usage/release/원장/Credit 비영 정산/멀티노드→같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·선택 기능/종료 조건 축소0이다.

## v0.535 이력 — 실제 kubelet·CNI 주석의 닫힌 비교 계약

[계약·구현](../../design/runtime-kubelet-annotation-contract-v0535.md)/[실제 읽기·로컬 회귀](../../evidence/runtime-kubelet-annotation-contract-v0535-2026-10-11.json). 기준 `713ebfe` / schema062다.
P1-O3 actual 입력 수집에서 기존 API Pod의 kubelet-local 진단2와 API-only CNI 결과3의 차이를 확인·닫힌 opt-in 비교 계약을 구현했다. 미래 timestamp/RPC를 만들거나 incoming/주석을 정책·native 권위로 채택0이다.
deferred Run/Create+original custody에만 적용·same-frame 선언/독립 opaque를 RPC 직전 재검사·immutable 정책 고정이다. 받은 first raw/canonical 실제 Run/sandbox config/S1과 full Pod 전후 검사를 보존한다. 일반주석/network 입력·hostpath/security/device·current 권한/중앙 graph/native·회계 검사 완화0·legacy exact 그대로다.
신규80 포함 관련14파일 **693 수집/실행/통과**·fail/error/skip0·경고2·같은 최종 source/고유 case/collection-JUnit exact다. 전체554파일 **15,415 수집만/전수 실행0**·집중76/초기59·97/중단84 중복 합산0이다.
초기 집중2·다음 fixture4 실패와 검토 보강 전 회귀 exit2 중단을 보존했다. tuple/list assertion·Start 누락·시험 loop 위치를 보정·제품 current/kernel/native guard 완화0이다. 최종 Ruff/format6·mypy4·설계/OpenAPI/CRI descriptor/diff 검사 통과다.
실제 GET·공식 TLS CLI 전후 제품4 UID/spec/Ready1·API/DB Pod/Secret hash·node UID/boot/helper·Draft1/placement1/Ready scope5/policy2/Credit 보존이다. 같은 기존 fixture read token2 재사용·새 token/만료 연장0이다.
양 노드 configz와 AMD 기존 RO helper로 host532 payload695/hash·GPU mapping1/CDI3/driver/file/directory pin·known primary API sandbox config를 읽었다. host exec는 실제·host write/새 resource/source CAS/group/예약/GPU/first native·kubelet 신호/device BPF·수동 DB/보존35DB/old pilot 접촉0이다.
처음 access 인자 오류·crictl status NotFound2·direct Python quoting 실패·사용자 읽기 참고 경로 오류를 보존했다. typed actual Pod UID selector+same sandbox Status 및 보정된 공식 CLI 읽기가 성공했다. NotFound를 Pod 부재/반환으로 해석0이다.
기존 source1483 중 제품3/test1 변경·다른1479/native70·SQL/lock63·원본11/frozen45/history·직전 private46+42+343 보존·새 /tmp fixture 종료/자체 PostgreSQL 잔존0이다. 신규 제품1/test1·source1485다.
현재 image523/AMD host532·마지막 source7·개발535 미설치다. **완전한 독립 입력·checked first whole/Owned/GPU/물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다. 새 prefix native/state/netns 부재를 보존·미래 inode/PID/Pod/receipt 작성0이다.
**다음 P1-O3 개발·시험:** 기존 승인 RW parent의 explicit private layout 준비→실제 pin/나머지 독립 opaque/native·actual group/Pod selector·원래 manager FD 유지/조건부 복구→이번 필요한 변경을 한 coherent 공식 offline 설치/source current CAS로 묶어 checked first whole/Owned를 실행한다. 완료한 공급만 반복·static 준비 없는 Unknown/일회성 SELF probe0이다.
이어 실제 GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 usage/release/원장/Credit 비영 정산/멀티노드→같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·목표 축소0이다.

## v0.534 이력 — 독립 런타임 opaque 정책의 닫힌 작성 경로

[계약·구현](../../design/runtime-cri-policy-authoring-v0534.md)/[로컬·실제 읽기 검증](../../evidence/runtime-cri-policy-authoring-v0534-2026-10-11.json).
기준 `237dee1` / schema062다. 독립 runtime 잔여 필드 dict를 원래 opaque bytes로 작성하는 `runtime_cri_policy.sandbox_policy/create_policy`를 제품 Python 패키지에 추가했다. 미래 full RPC/member/CID/program을 만들거나 전송0이다.
동결 descriptor·기존 opaque 검사를 재사용하고 unknown/alias/null/coercion·금지된 member/program/중앙 resource 필드는 empty/default여도 거절한다. 반복 순서·message presence·나머지 runtime/security/mount/device/annotations를 보존한다. 자동 승인 출처·새 source/profile/API/console·journal·회계기0이다.
신규52 포함 관련7파일 **354 수집/실행/통과**·fail/error/skip0·경고2·같은 source/고유 case/collection-JUnit exact다. 전체553파일 **15,335 수집만/전수 실행0**·초기 집중50 중복 합산0이다. 32 경쟁과 두 새 프로세스의 작성/원본 보존을 시험했다.
기존 source1481 전부/native70·SQL/lock63·원본11/frozen45/history·직전 private42+343 보존·새 /tmp fixture 종료/자체 PostgreSQL 잔존0이다. 새 제품1/test1·source1483이며 기존 ingress/중앙 current/native/회계 코드 변경0이다.
실제 GET·공식 TLS CLI로 제품4 UID/spec/Ready1·API/DB Pod/Secret hash·node UID/boot/helper·Draft1/placement1/Ready scope5/policy2/Credit 전후를 보존했다. 같은 fixture issuer/key/subject 1시간 읽기 token2만 private 발급·제품 자격/범위 만료 연장0이다.
actual cluster resource 변경·pilot host exec/write·source CAS/새 group/예약/GPU·kubelet 신호/device BPF·수동 DB/보존35DB/old pilot DB 접촉0이다. 제품 image523/current 읽기와 마지막 host532/source7 검증을 구분·이번 host prefix/source readback0/개발534 host 설치0이다.
**완전한 실제 opaque/native 선언·first whole/Owned/GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다. 작성 성공·TEST literal·hash를 native/반환 승인으로 해석0이다.
**다음 P1-O3 개발·시험:** 이번 제품 함수를 operator-side 준비에 사용해 실제 독립 runtime 값으로 완전한 정책/native 입력을 준비하고 actual group/Pod selector·원래 manager FD 유지/조건부 original 복구→coherent prefix `runtime-pilot-f08b9ecbfab824c91bf9c0d8f4cf67ed`/source7의 한 retained owner checked first whole/Owned를 연결한다. 작성기만을 위한 완료 공급/rollout 반복·static 준비 없는 Unknown·일회성 SELF probe0이다.
효과 직전 current scope/권한/UID/boot/primary feature/공유 Pod 영향→실제 GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 usage/release/원장/Credit 비영 정산/멀티노드→같은 P2 사용자/복구→P3 운영/RC/최종 전수 실행이다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·목표 축소0이다.

## v0.533 이력 — 미해석 자원·RPC의 중앙 조회 전 거절

[계약·구현](../../design/runtime-member-input-preflight-v0533.md)/[로컬 검증](../../evidence/runtime-member-input-preflight-v0533-2026-10-11.json).
기준 `be7d5e2` / schema062다. P1-O3 미해석 선언의 device/자원·RPC 검사가 중앙 멤버 조회 뒤였던 순서를 보정했다. 기존 intent/RPC 검사를 공통 순수 함수로 재사용해 조회·operator 자격 보유 전에 거절한다.
미래 Binding/attempt/generation/time/Pod/native 권위를 생성0·중앙 current/graph/실제 Pod·effect-time/lease/S1/CAS·기존 usage/release/원장/Credit 경계는 그대로다. 모든 나머지 static 입력 준비나 실제 first 수용을 완료했다고 표시0이다.
신규45 포함 관련14파일 **585 수집/실행/통과**·fail/error/skip0·경고2·고유 case/같은 source/collection-JUnit exact다. 전체552파일 **15,283 수집만/전수 실행0**·집중163 중복 합산0이다.
초기 baseline45 실패와 sandbox 집중30 실패/133 통과를 보존했다. 선언 JSON tuple/list 비교22는 TEST assertion을 보정·기존 kernel 신원 거절8은 같은 제품 검사를 실행 호스트에서163 통과로 검증했다. 제품 kernel/native guard 완화0이다.
source1481 중 기존 제품3 변경/신규 test1·기존 다른1477/native70·SQL/lock63·원본11/frozen45/history·직전 private343+69 보존·새 /tmp PostgreSQL fixture 종료/자체 잔존0이다.
이번 실제 cluster 읽기/변경·pilot host exec/write·source CAS/새 예약/GPU·kubelet 신호/device BPF·수동 DB/보존35DB/old pilot DB 접촉0이다. 마지막 실제 image523/host532/source7을 이번 current snapshot으로 표시0·개발533 미설치다.
**첫 whole/Owned/실제 GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다.
**다음 P1-O3 개발·시험:** coherent prefix `runtime-pilot-f08b9ecbfab824c91bf9c0d8f4cf67ed`/source7을 유지하고 나머지 독립 opaque/native·실제 group/Pod selector·원래 manager FD 유지/조건부 original 복구→한 retained owner의 workstation1 checked first whole/Owned를 연결한다. 공급/rollout 반복·static 준비 없는 Unknown/일회성 SELF probe0이다.
효과 직전 current 권한/scope/UID/boot/primary feature/공유 Pod 영향 재검사→GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드→같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·새 회계기·fixture/ACK/Pod 종료로 실제 수용 추정0이다.

## v0.532 이력 — 현재 FIRST 검사의 양 노드 설치와 source CAS 연결

[공급·계약·영향](../../design/runtime-current-guard-host-supply-v0532.md)/[실제·로컬 검증](../../evidence/runtime-current-guard-host-supply-v0532-2026-10-11.json).
기준 `bc52b45` / schema062·source1480 변경0이다. installed host527에 없던 개발528/529 기동 사전 검사를 기존 offline 경로로 양 노드에 실제 설치·원래 UID 정리 후 readback했다.
새 prefix는 `runtime-pilot-f08b9ecbfab824c91bf9c0d8f4cf67ed`·source ID4의 공식 CAS6→7/replay/FIRST/current reopen4·old401×4/stale412×4가 통과했다. 등록/빈 retained·ACK0/session0은 native allocation/fence 권위가 아니다.
관련128 수집/실행/통과·전체15,238 수집만·제품 image523/제품4/Secret/DB·scope/Credit 보존이다. first whole/Owned/GPU/반환/비영 중앙 정산·첫 배포판 미완료다.
다음 P1-O3는 이번 prefix/source7을 그대로 사용해 독립 나머지 opaque/native·실제 group/Pod selector·원래 manager FD/조건부 복구→한 retained owner의 checked first whole/Owned→GPU/기존 정산·멀티노드→같은 P2 사용자/복구→P3 RC/최종 전수 실행이다. 공급/rollout 반복·동일 승인 질의·Unknown 강제 해제0이다.

## v0.531 이력 — 실제 GPU device 거절 원인과 SELF 기동 순서 검증

[계약·실제 원인](../../design/runtime-device-policy-cause-v0531.md)/[검증](../../evidence/runtime-device-policy-cause-v0531-2026-10-11.json).
기존 승인13의 workstation1 전용 Pod에서 실제 device BPF를 읽었다. 상위4에는 program0·container leaf에는2가 있고 두 원문 모두 NVIDIA read/write를 거부한다. 실제 GPU open3 EPERM과 일치·충분한 원인이며 다른 LSM/driver 배제 증명은 아니다.
원래 view 복원·Pod1/정책1 original UID 정리·제품/Secret/DB·scope/Credit 보존·device filter/host/S1/kubelet/GPU/새 예약/source 변경0이다.
정식 parent→creator→원래 SELF→daemon/owner 순서와 실패 시 재기동 거부의 신규5 포함 관련349 수집/실행/통과·전체15,238 수집만이다. 실제 SELF 배치/GPU 접근·first whole/Owned/물리 반환/비영 중앙 정산·첫 배포판은 미완료다.
다음 P1-O3는 개발529 coherent 설치 조합/독립 opaque·native/source·실제 group/Pod selector·원래 manager FD 준비→한 retained whole owner의 checked first/조건부 원복·Owned→실제 GPU/기존 정산·멀티노드→같은 P2 사용자/복구→P3 RC/최종 전수 실행이다. 같은 승인 반복 질의·일회성 SELF probe·장치 필터 우회0이다.

## v0.530 이력 — 승인13의 실제 전달과 원래 FD 준비 검증

[최신 상태](../../design/status.md)/[계약·실제 영향](../../design/runtime-native-parent-envelope-acceptance-v0530.md)/[검증](../../evidence/runtime-native-parent-envelope-acceptance-v0530-2026-10-11.json).
추가7 변경분 승인·workstation1 실제13-cap 전달과 원래 kubelet/primary FD 준비·원복을 검증했다. GPU 장치 open EPERM·실제 first whole/GPU/반환/비영 정산은 미완료다.
관련111 수집/실행/통과·전체15,233 수집만·source1480 변경0·원래 UID 정리·제품/DB 보존이다. 동일7 재승인 없이 device 접근/기존 creator·S1 순서→P1 실제 수용→같은 P2→P3/전수 실행으로 진행한다.

## v0.529 이력 — FIRST native 사전 검사와 전환·bind 이전 거절

[계약](../../design/runtime-kubelet-native-preflight-v0529.md).
`runtime_kubelet_command._first_resources.current`와 `OriginalKubeletResources`: 기존 native/CNI floor를 FIRST 공통 검사/atomic bind 직전에 재사용·checked activation 전에 거절·inherited/read/cleanup 제외다.
`test_runtime_kubelet_native_preflight.py` 신규34와 manager real-unprivileged parent1·root/metadata TEST seams를 실제 kernel/FD 수명과 구분한다. 개발529 미설치·source1480/native70 보존·중앙 회계 변경0이다.

## v0.528 이력 — 실제 native capability 차이 확인과 S1 이전 거부

[계약](../../design/runtime-native-launch-envelope-v0528.md).
`runtime_gpu_host_runtime._validate_launch_envelope`/`_configured`: 기존 GPU_ADMISSION_CAPS와 CNI_CAPS를 현재 호출 thread에 대조·첫 writable S1 전 거부·readonly skip·mask/profile/권위 추가0이다.
`test_runtime_gpu_host_launch_envelope.py`: actual /tmp S1 Unknown·32 경쟁/reopen·closed v3/v4·disposable TEST userns syscall40·신규45다. native70/SQL-lock63 보존·개발528 미설치다.

## v0.526 이력 — 기존 공급·source CLI의 실제 연결

[계약·실제 경계](../../design/runtime-current-host-source-supply-v0526.md).
`build_runtime_daemon_overlay.py`/`prepare_runtime_pilot_inputs.py`/`install_runtime_pilot_inputs.py`: 현재 payload695·whole pair/native input38·wheel7/dependency31를 같은 v6 capsule과 실제 두 node prefix에 결속한다.
`runtime_allocation_material.py`/`runtime_release_material.py`/`runtime_allocation_source_install.py`/`runtime_release_source_install.py`: 같은 source4/principal/scope/device의 기존 CAS4→5·정확 replay/FIRST/current reopen을 재사용한다.
manager/termination을 포함한 기존 source1477/native70·중앙/SQL/lock/API는 변경0이다. 실제 native first/Owned/GPU/기존 비영 정산은 남는다. 운영자 token은 임시 emptyDir만·source 원문/Gap/key/outbox/history는 보존한다.

## v0.525 이력 — termination mount 연결

[계약·검증 경계](../../design/runtime-termination-mount-v0525.md).
`runtime_termination_mount.py`: 닫힌 opt-in·한 host_path residue·원래 parent/O_PATH 파일 pin·creation vs metadata close.
`runtime_gpu_host_execution.py`: current Pod/program/original ingress 확인 후 capture·Create 전후/Start 전 게이트·동일 frame 보존.
`runtime_host_cri_custody.py`·`runtime_gpu_create_rpc.py`·`runtime_gpu_rpc.py`: 같은 S1 intent/native 호출 직전 creation-only 재검사·원문과 Unknown 유지.
`tests/test_runtime_termination_mount.py`: 실제 local 파일/Unix/pidfd/S1/새 process·TEST 중앙/native·신규63. 새 회계기·API·SQL/native 파일 변경0이다.

## v0.524 이력 — 부모 manager와 현재 member 해석 연결

[설계·계약](../../design/runtime-manager-member-resolution-v0524.md)/[검증](../../evidence/runtime-manager-member-resolution-v0524-2026-10-11.json). 기준 `240ba3a` / schema062·actual 제품 image523 유지다.
manager가 승인된 완전 SELF·원래 kubelet/primary FD를 먼저 확인하고 기존 공식 현재 member 해석을 직접 호출한다. caller의 binding/attempt/generation/시간 재조립·새 권위/회계기0이다.
기존 중앙→실제 Pod/LWS graph→중앙/graph 재검사와 private credential/current를 재사용·해석은 detached 입력·기존 signed S1/원문/Unknown/first-attempt 경계 유지다.
신규16은 실제 로컬 Unix/pidfd/private 파일·격리 제품 child/publication·32 경쟁/실패/새 reader 재검사다. 중앙/Pod/opaque/native 긍정은 TEST·실제 native preflight 거절은 수용 성공이 아니다.
관련17파일 **602 수집/실행/통과**·fail/error/skip0·동일 final source/고유 case/collection-JUnit602 exact·fresh /tmp PG 종료/제거다. 집중31 통과·초기30 통과/1 TEST tuple-list 비교 실패는 중복 합산0이다.
전체547파일 **15,054 수집만/전수 실행0**·source1475/기존1473/native70·SQL/lock63·원본11/frozen45/history/직전private164 보존이다.
actual owner/cluster/양 노드 UID·boot/helper·제품4 Ready1/Secret UID·원래 kubelet ELF/argv/start-ticks·defaults inode/bytes/99 부재 재확인이다. configz endpoint는 원래 primary다.
RO helper로 기존 capsule10/source119·원래 parent/link-pin mount·빈 stage를 SHA/inode/mode 대조했다. 보존 확인은 현재 source/fence 권위나 새 설치 수용이 아니다.
featureGates 미표시만으로 추정0·같은 보유 ELF의 `--help` 기본 EventedPLEG=false와 원래 argv override0을 대조했다. 진단 PID는 실행 권위가 아니며 효과 직전 재검사는 필수다.
같은 installed TLS 사용자/운영자 Draft1/placement1/Ready scope5/policy2/Credit 금액 유지·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다.
**개발524 연결 미설치·new whole host prefix/manager native·GPU/독립 물리 반환/중앙 비영 정산·첫 배포판 미완료**다. host 설정/원래 kubelet signal/source CAS/새 예약·group/dispatch/수동 DB·보존35DB/기존 pilot DB 접촉0이다.
**다음 P1-O3 개발·시험:** actual group/Pod selector·독립 opaque/native 입력·같은 capsule/source·원래 manager FD 수명을 연결→효과 직전 scope/UID/boot/권한/feature/영향→workstation1 checked first whole/조건부 원복·Owned endpoint 복구다.
완료 image import/rollout·standalone helper 반복이나 fixture UID/Run 자기승인으로 대체0·양 arch CNI-NP/GPU·allocation/fence/raw/headACK/current/물리 반환·기존 비영 중앙 정산/멀티노드→같은 P2 사용자/복구→P3 운영/runbook/RC/최종 전수 실행이다. 동일 승인 재질문/Unknown 강제 해제/선택 기능·종료 조건 축소0이다.

## v0.523 이력 — 최신 manager/Owned 경로의 offline 공급과 실제 제품 갱신

[설계·공급·경계](../../design/runtime-product-manager-supply-v0523.md)/[검증](../../evidence/runtime-product-manager-supply-v0523-2026-10-11.json).
제품 source `140a571`의 wheel7·현재 payload694·amd64/arm64 whole ELF6/v6 capsule2를 offline 빌드·로컬 stage했다. host prefix/manager native 기동은 아직 아니다.
새 `local-v0523` image의 원래 base/layer·source label·payload694·console27/pip check를 검증했다. capsule은 credential/key0·ARM native 실행0이다.
actual owner/cluster/node UID·boot·helper/제품4·Secret·scope를 재확인→승인 TLS 전송→same original import Pod Succeeded/exit0/marker·durable ACK/native ref/content 수용→CPU smoke 성공이다.
임시 import4/smoke1은 original UID 조건으로 정리했다. smoke 첫 receipt는 API 부재 미관측으로 거부→같은 journal/UID GET으로 완결·실제 DELETE1/재발행0이다. 이미지·원문·이력은 보존했다.
기존 공식 updater의 current 권한·4대상 prevalidate·UID/RV CAS로 release-only Secret1/제품4를 갱신·같은 입력 rerun 수용·새 Pod/image ID/current spec/Ready1 재확인했다.
제품 UID/SA·PVC2 UID/Bound·DB Pod UID·비release Secret/DB역할·OIDC/TLS/archive/catalog/scope 자격·dependency UID/노드 boot/helper는 보존했다. 과거 worker full-spec/Pod-pin receipt 재사용0이다.
같은 installed TLS API/CLI의 Draft1/placement1/Ready scope5/policy2/Credit 금액 전후 동일·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다.
관련16파일 **588 수집/실행/통과**·신규10·fail/error/skip0·경고2·326.37초·같은 final source SHA·fresh /tmp PG 종료/제거다. focused95 통과는 중복 합산0이다.
전체547파일 **15,038 수집만/전수 실행0**·source1475/기존1473 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private48 보존이다.
collection/JUnit584 nodeid exact·random TEST 인증서4는 동일 source·subject/issuer/SAN/CA/validity/algorithm/변형으로 대조·제품/시험 guard 완화0이다.
**actual 제품 image523 설치 완료·new whole host prefix/manager first native/GPU/물리 반환/중앙 비영 정산 미완료·첫 배포판 미완료**다. 이번 source CAS/host 설정 변경/kubelet signal/GPU/수동DB접속0이다.
**다음 P1-O3 개발·시험:** actual group/Pod selector·독립 opaque/native 입력과 같은 capsule/source/manager original FD 수명 연결→효과 직전 scope/UID/boot/current 권한/primary feature/영향 검사→workstation1 checked first whole/조건부 원복·전체 endpoint/Owned 복구다.
완료 image import/제품 rollout·standalone helper만 반복하지 않고 양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드→같은 P2 사용자/복구→P3 운영/runbook/RC/전수 실행으로 진행한다.
동일 승인 재질문·보존35DB/기존 pilot DB 접속/기동/migrate·Unknown 강제 해제·추가 회계기/SQL/권한·선택 기능/종료 조건 축소0이다.

## v0.522 이력 — 원래 frontend의 부모 manager와 제품 자식 기동

[설계·계약](../../design/runtime-kubelet-manager-v0522.md)/[검증](../../evidence/runtime-kubelet-manager-v0522-2026-10-11.json).
승인된 부모 SELF가 원래 kubelet/primary FD를 보유하고 고정 제품 자식을 gate로 기동하는 내부 Python API를 연결했다.
own Popen child의 실제 pidfd/신원·NoNewPrivs/capability envelope를 검증하고 private 입력 fsync 후 공식 first serve→v521 publication을 실행한다.
원래 signed S1/creator/원문·현재 권한·회계는 그대로다. 첫 시도/ACK 유실/unknown signal 재시도0·live/uncertain custody 폐기0·원래 leaf/borrowed FD 보존이다.
신규15는 actual 로컬 Unix/kernel/pidfd/SCM_RIGHTS·isolated 제품 child/공식 first serve·32 경쟁/실패/변조 시험이다. 실제 unprivileged native preflight가 첫 writable S1 전에 거부한다.
bootstrap/native 선언·primary backend/sleeping producer는 TEST·metadata publication/child exit는 native readiness·물리 반환·GPU 정산이 아니다.
관련16파일 **544 수집/실행/통과**·최종 fail/error/skip0·세 분할 같은 final source SHA/고유 case·각 경고2다. PostgreSQL fixture 의존성/기동/접속0이다.
전체547파일 **15,028 수집만/전수 실행0**·source1475/기존1472 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private99 보존이다.
초기14 passed/fixture teardown error2와 focused14 통과는 보존·최종 수 합산0·제품 guard 약화0이다.
이번 actual cluster GET/mutation·host exec/변경·kubelet signal·GPU·제품DB 연결/source CAS0·마지막 actual v513/image512와 구분한다.
**개발 v522 미설치·실제 installed manager 수명/whole endpoint·GPU/독립 물리 반환/중앙 비영 정산 미완료·첫 배포판 미완료**다.
**다음 P1-O3 개발·시험:** coherent offline wheel/capsule 공급·actual group/Pod selector/독립 opaque와 installed manager original FD 수명을 연결한다.
같은 승인 범위에서 효과 직전 scope/UID/boot/current 권한/primary feature/영향 대조→workstation1 checked first whole/조건부 원복→양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드다.
그 뒤 같은 P2 offline/API·CLI·worker 사용자/장애·복구→P3 운영/runbook/RC/최종 전수 실행·동일 승인 재질문/보존35DB 접촉/Unknown 강제 해제/추가 회계기/선택 기능/종료 조건 축소0이다.

## v0.521 이력 — 원래 frontend 자원의 manager 전달

[설계·계약](../../design/runtime-kubelet-fd-custody-v0521.md)/[검증](../../evidence/runtime-kubelet-fd-custody-v0521-2026-10-11.json).
원래 listener·kubelet pidfd·primary 서버 pidfd를 이미 알고 있는 manager에 SCM_RIGHTS로 전달하는 구현을 추가했다.
양쪽 실제 kernel peer/독립 보유 원래 객체·closed metadata를 확인하고 copies를 ACK 전에 보존한다. ACK 유실·32 경쟁은 재전달/새 producer 채택0이다.
공식 v4 first serve는 최초 writable S1/native startup 전에 publication/current를 확인한다. inspect/check/checked activation은 publication0·inherited 복구 설정은 first-start hook 제거다.
원래 producer 종료 후 받은 FD로 기존 v520 recovery 입력/같은 원래 primary 서버의 새 wire를 구성한다. 원래 signed creator/원문·현재 권한·회계 경로는 그대로다.
신규38은 실제 로컬 Unix/SCM_RIGHTS/kernel/pidfd·자체 TEST producer 종료·ACK 유실/변조·32 경쟁·FD flags/변조/거부와 공식 순서 시험이다. bootstrap/native/current 긍정·CLI lifecycle/publication 성공 seam은 TEST다.
관련15파일 **529 수집/실행/통과**·최종 fail/error/skip0·세 분할 동일 최종 source SHA/고유 case 중복0·각 경고2다. PostgreSQL fixture 의존성/기동/접속0·임시 DB 잔존0이다.
전체546파일 **15,013 수집만/전수 실행0**·source1473/기존1470 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private81 SHA 보존이다.
초기 identity JSON 배열/tuple 비교 결함·TEST primary mode 실패·ACK boolean/integer 검토 보강 전 실행은 보존·최종 수 합산0이다.
실제 pilot readonly 재확인: 원래 cluster/subject/노드 UID·boot/제품4 UID·spec·Ready1/Secret UID·data SHA/dependency UID 동일·actual image512 유지다. Secret 출력0·제품 DB 연결/클러스터 mutation/host exec·변경/GPU/source CAS0이다.
**실제 installer manager launcher/FD 전달 설치·actual 전체 endpoint/GPU·독립 물리 반환·중앙 비영 정산은 미완료**·개발 v521 미설치·첫 배포판 완료 아님이다.
**다음 P1-O3 개발·시험:** 실제 launcher의 original FD publication/상속 연결→actual group/Pod selector·독립 opaque/coherent offline 공급이다.
동일 승인 범위에서 효과 직전 scope/UID/boot/권한/primary feature/영향 재검사→workstation1 checked first whole/조건부 원복→양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드다.
이어 같은 P2 offline/API·CLI·worker 사용자/장애·복구→P3 운영/runbook/RC/최종 전수 실행이다. 동일 승인 재질문·보존35DB/기존 pilot DB 접속·Unknown 강제 해제·추가 회계기·선택 기능·종료 조건 축소0이다.

## v0.520 이력 — 원래 signed Owned의 whole unary endpoint 복구

[설계·계약](../../design/runtime-kubelet-recovery-v0520.md)/[검증](../../evidence/runtime-kubelet-recovery-v0520-2026-10-11.json).
v518 scoped broker·v519 요청 단위 native worker와 기존 sealed Go/whole ingress를 같은 원래 signed S1·CPU/GPU 공동 Owned로 연결했다.
원래 manager listener/kubelet pidfd·primary 서버 pidfd/socket pin을 보존하고 새 recovery SELF·own metadata child만 검증/종료한다.
이미 소비된 HTTP/2 wire 재사용 결함을 실제 로컬 프로세스 종료 시험으로 발견·수정했다. successor는 같은 원래 server에 새 metadata wire만 만들고 SO_PEERPIDFD/전후 original socket pin을 확인·numeric PID 채택/요청 replay0이다.
original signed image alias·fresh 현재 권한·native flock 해제 후 RPC/ACK·Known 멱등 receipt 유지·Run/Create/Start/native admission/새 journal/추가 회계기0이다.
공식 --serve-owned-kubelet의 private 입력/FD 상속·SIGTERM/INT own metadata stop·accepted drain·최종 fresh Owned 검사·기존 deny-only uncertain custody 보존을 연결했다.
원래 listener 공유 OFD flags를 고치지 않고 보존·보호 domain 실패는 primary-only 성공으로 우회하지 않는다.
실제 로컬 kernel/pidfd·Unix·sealed Go·Python owner 종료/successor 재시작과 별도 signed joint SQLite/native IPC·flock·기존 receipt 결합을 검증했다.
메타데이터 프로세스 시험의 signed/native/current ports와 joint 긍정 OS/native/current/daemon mapping은 TEST다. CLI 종료 seam도 TEST·이를 실제 production/GPU authority나 완전 subprocess E2E로 합치지 않는다.
GetContainerEvents/Evented PLEG stream은 이 복구 mode에서 FAILED_PRECONDITION·실제 kubelet feature 요구는 pilot 적용 전에 확인한다.
관련28파일 **873 수집/실행/통과**·신규58·최종 fail/error/skip0·세 분할 동일 최종 source SHA/고유 case 중복0·각 경고2·fresh /tmp PG 종료/제거다.
전체545파일 **14,975 수집만/전수 실행0**·source1471/기존1463 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private125 SHA 보존이다.
초기 consumed HTTP/2/STREAM-peer helper 결함과 TEST message/status/예외/fixture 위치 오류·검토 중 source 변경 실행은 보존·최종 회귀에 합산0이다.
**실제 manager의 원래 FD publication/전달·actual endpoint 복구/first GPU는 여전히 남음**·개발 v520 미설치·이번 actual cluster/host/GPU/source CAS/제품DB mutation0이다.
마지막 실제 v513/image512와 구분·실제 물리 반환/정산·첫 배포판 완료를 주장하지 않는다.
**다음 P1-O3 개발·시험:** 같은 manager FD publication/전달·actual group/Pod selector·독립 opaque/coherent offline 공급을 연결한다.
승인 scope/UID/boot/권한/primary feature/영향 대조→workstation1 checked first whole/조건부 원복→양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드다.
같은 P2 offline/API·CLI·worker 사용자/장애·복구→P3 운영/runbook/RC/최종 전수 실행 회귀·기존 승인 재질문/보존35DB·기존 pilot DB 접촉/Unknown 강제 해제/선택 기능·종료 조건 축소0이다.

## v0.519 이력 — 원래 native worker의 요청 단위 Owned 복원

[설계·계약](../../design/runtime-host-owned-cri-worker-v0519.md)/[검증](../../evidence/runtime-host-owned-cri-worker-v0519-2026-10-11.json).
원래 retained shim pidfd·listening FD와 signed CPU/GPU 공동 Owned를 사용해 native worker를 요청 단위로 복원한다.
kernel caller를 native 복원 전에 인증하고 원래 CID의 state/terminate/kill/delete만 허용·create/start/admission0이다.
idle native flock0·효과와 최종 native/current 검사까지 원래 lease 유지·모든 native flock 해제 뒤 ACK다.
ACK는 원래 permission reference의 fresh 중앙 Owned·kernel/private custody 검사만 사용·긍정 grant 캐시/전체 native 재복원0·기존10초 유지다.
공식 --serve-owned-native-cri는 원래 FD 복제본만 사용·공유 OFD 비차단 flags 보존·종료 시 accepted drain/최종 fresh 권한 검사·자동 native cleanup0이다.
실제 로컬 signed SQLite/별도 프로세스 flock/Unix IPC/FD flags·32 제안 경쟁/새 worker reopen·철회/Unknown/ACK 유실을 검증했다.
새 joint 긍정 held/caller/native/current는 TEST·원래 fixture shim 종료·real kernel prefix/외부 parent 음성 검사와 기존 실제 peer 회귀는 별도다.
관련18파일 **579 고유 사례 검증**·신규27다. 최초579 실행은577 통과/TEST 연결 실패2·실제 CLI HTTP 철회 연결 보정 뒤 영향 파일27 수집/실행/통과다.
제품/다른 시험 SHA·공유 fixture/기타 AST 불변을 대조했다. 회귀 실제606 실행/604 통과·초기 실패2 보존·고유 사례 중복 통과 합산0·각 실행 경고2·fresh /tmp PG 종료/제거다.
전체543파일 **14,917 수집만/전수 실행0**·source1468/기존1463 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private55 SHA 보존이다.
초기 typed routing/ACK-flock·IPC budget/shared OFD 결함과 TEST Unknown/경쟁 기대 오류·검토 중 source 변경 실행은 보존·회귀 수 합산0이다. TEST 보정 뒤18파일 전수 재실행은 하지 않았다.
**whole frontend/Go ingress와 native worker의 전체 endpoint 프로세스 복구는 여전히 남음**·개발 v519 미설치·이번 actual cluster/host/GPU/source CAS/제품DB mutation0이다.
마지막 실제 v513/image512와 구분하며 실제 GPU/물리 반환/정산·첫 배포판 완료를 주장하지 않는다.
**다음 P1-O3 개발·시험:** 원래 manager의 frontend listening FD/kubelet pidfd publication·Go ingress를 이 worker와 v518 scoped broker에 연결해 전체 endpoint 장애/재시작을 검증한다.
같은 actual group/Pod selector·독립 opaque/coherent offline 공급→승인 workstation1 checked first whole/조건부 원복→실제 CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 비영 중앙 정산/멀티노드다.
같은 P2 offline/API·CLI·worker 사용자/장애·복구→P3 운영/배포/runbook/RC/최종 전수 회귀·동일 승인 재질문/보존35DB·기존 pilot DB 접촉/Unknown 강제 해제/추가 회계기/선택 기능·종료 조건 축소0이다.

## v0.518 이력 — 원래 signed Owned의 scoped CRI 조회·중지

[설계·계약](../../design/runtime-host-owned-cri-v0518.md)/[검증](../../evidence/runtime-host-owned-cri-v0518-2026-10-11.json).
기존 readonly S1/최초 원문·signed CPU/GPU 공동 Owned·현재 중앙/native 권한을 사용해 8개 scoped 조회·중지를 연결했다.
원래 복구 flock은 외부 containerd RPC 전에 완전히 닫고, 호출 앞뒤 새 reader로 현재 권한·서명·같은 S1 원문을 재검사한다.
Start ACK 유실은 signed CID의 조회·중지를 허용하지만 Unknown/result/history는 그대로·생성/Start 재전송0이다.
공식 --invoke-owned-cri는 private 입력/token/CA/승인 actor custody와 daemon pidfd·socket pin을 확인하고 SHA만 출력한다.
실제 로컬 signed SQLite·별도 프로세스 flock·Unix gRPC·pidfd·32 경쟁/새 reader reopen·철회/응답 유실/변조 시험이다.
host/native/current 긍정과 joint daemon mapping은 TEST·실제 kernel listener TEST snapshot도 native 권위로 사용하지 않는다.
관련10파일 **306 수집/실행/통과**·신규32·최종 fail/error/skip0·세 batch 같은 source SHA/고유 사례 중복0·각 경고2다.
전체542파일 **14,890 수집만/전수 실행0**·fresh /tmp PG 종료/제거·source1466/기존1460 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private70 SHA 보존이다.
초기 TEST 디렉터리 모드 실패·검토 중 source 변경 preflight/초기 수집은 보존·최종 통과 수에 합산0이다.
**whole frontend/native worker 전체 프로세스 복구는 아직 미완료**·개발 v518 미설치·실제 cluster/host/GPU/source CAS/제품DB mutation0이다.
v513 마지막 실제 image512와 구분하며 GPU 물리 반환·정산·첫 배포판 완료를 주장하지 않는다.
**다음 P1-O3 개발·시험:** 원래 frontend listening FD/kubelet pidfd publication·native worker의 Owned 복원을 이 scoped broker에 연결해 실제 전체 endpoint 장애/재시작을 검증한다.
actual group/Pod selector·독립 opaque/coherent offline whole/current source→승인 workstation1 checked 전환/first whole/조건부 원복이다.
실제 양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 비영 중앙 정산/멀티노드→같은 P2 설치/API·CLI·worker 사용자/복구→P3 runbook/RC/최종 전수 회귀다.
동일 승인 범위 재질문·보존35DB/기존 pilot DB 접속·Unknown 강제 해제·추가 회계기·선택 기능/종료 조건 축소0다.

## v0.517 이력 — 현재 중앙 member 해석·효과 전 공식 기동 연결

[설계·계약](../../design/runtime-current-member-resolution-v0517.md)/[검증](../../evidence/runtime-current-member-resolution-v0517-2026-10-11.json).
`evidence/runtime_member_resolution.py`: closed selector·canonical target/nonce response·기존 sandbox preparation 재사용이다.
`application/runtime_permissions.py`/`transport/runtime_permissions.py`: 기존 member route의 현재 read-only resolution·동일 current/잠금 경로다.
`agent/runtime_permission_reader.py`: 무캐시/무재시도·current 앞뒤/최종 시간 검사·기존 target/prepared 반환이다.
`agent/runtime_member_resolution.py`/`runtime_kubelet_command.py`: 기존 closed execution 결속·원래 private file/pidfd·기존 graph/중앙 앞뒤 검사를 S1 전에 연결한다.
`tests/test_runtime_member_resolution.py` 42·`tests/test_runtime_member_resolution_startup.py` 26 신규 사례·OpenAPI 기존 enum에 profile1 추가다.
다음 전체 endpoint signed Owned 조회/중지 복구·coherent 공급/실제 GPU 정산 수용이며 native/SQL/회계기 변경0다.

## v0.516 이력 — 최초 실제 Run·pending 조회 결속

[계약](../../design/runtime-deferred-run-v0516.md)/[검증](../../evidence/runtime-deferred-run-v0516-2026-10-11.json).
`runtime_gpu_host_execution.py`의 deferred Run/현재 Pod materialization과 `runtime_kubelet_outcome.py`의 caller gate를 수정했다.
`runtime_cri_wire.py`의 sandbox opaque와 신규 `runtime_cri_pending.py`의 비protobuf 읽기 전용 신원을 사용한다.
`runtime_cri_queries.py`·`runtime_cri_views.py`는 Run/Create 미발행 조회·이미지 병합을 지원한다.
신규 `tests/test_runtime_deferred_run.py` 64사례와 연결된 관련 회귀를 따른다. 실제 GPU/전체 endpoint 복구 완료가 아니다.

## v0.465 이력 — 원래 nodes/중앙 Owned CRI adapter

[설계](../../design/runtime-kubelet-owned-v0465.md)/[검증](../../evidence/runtime-kubelet-owned-v0465-2026-10-08.json).
`runtime_kubelet_owned.py`: retained service/plan/member/first/node/handler·서명 binding·같은 remote·원래 IDs/workload identity→fresh 중앙 Owned→같은 daemon IO다.
`runtime_kubelet_ingress.py`: 정리4개와 failed/retiring/철회된 상태4개 분기·original transport/current 유지다.
`runtime_gpu_host_execution.py`: retiring/pin·new current 거절·status retiring이다. native/중앙 accounting engine 변경0이다.
`runtime_cri_wire.py` 고정 descriptor cleanup8message 허용·Go main opcode12..15 추가·기존1..11 불변이다.
`tests/test_runtime_kubelet_owned.py` 신규64·기존 ingress/cri_wire의 미지원 기대만 갱신·관련406 pass다.
기존 permission_reader/cri_recovery/gpu_owned3파일 추가72 pass·다음 whole-owner signed 복구/오류 mapping/actual wire·런처·CNI다.

## v0.464 이력 — 같은 원래 실행의 CRI query wire/adapter

[설계](../../design/runtime-kubelet-queries-v0464.md)/[검증](../../evidence/runtime-kubelet-queries-v0464-2026-10-08.json).
`runtime_cri_queries.py`: 순수 original QueryScope/Plan·닫힌 wire·IO 전 ID/image 한정·native 응답 검증/canonical 출력이다.
`runtime_kubelet_queries.py`: 같은 OriginalGPUHostExecution lock/current·원래 parent/socket pin→동일 Unix gRPC 조회·캐시/자동 retry0이다.
`runtime_cri_wire.py`: 고정 descriptor 조회 message16개 허용·기존 creation canonical 검사/descriptor bytes 불변이다.
`runtime_kubelet_ingress.py`와 `native/internal/kubeletbridge/main.go`: 기존 생성 opcode1..3 보존/조회4..11 추가다.
`tests/test_runtime_kubelet_queries.py` 신규54·기존 ingress method fixture 범위 갱신·관련342 pass/실제 local transport다.
다음 기존 Owned 철회/Unknown 상태·Stop/Remove/복구·actual kubelet/member·상속 런처/CNI/native다. 중앙 회계/권한/SQL/journal 변경0이다.

## v0.463 이력 — inherited kubelet ingress·같은 원래 실행

[설계](../../design/runtime-kubelet-ingress-v0463.md)/[검증](../../evidence/runtime-kubelet-ingress-v0463-2026-10-08.json).
`runtime_kubelet_ingress.py`: original handles/ELF/socket/current·정확한 bytes·확정 metadata/cache/lock·Unknown/close 경계다.
기존 `runtime_gpu_host_execution.py`: prepared 단계 one-shot bind/retain만 추가했다.
`native/internal/kubeletbridge/main.go`: inherited listener/pidfd→HTTP2/raw codec→original seqpacket·nonce/한계/lost·실행 재발행0이다.
기존 `native/creatorport/custody_linux.go`의 동일 pidfd poll EINTR 관측만 최대8회로 보정했다. 기존 native60/Go manifests는 불변이다.
`tests/test_runtime_kubelet_ingress.py` 신규50·기존 custody Go 시험6subcase/새 ingress Go 시험7subcase·관련288/별도 race14최상위 통과다.
다음 Version/Status/List/image/Owned Stop/Remove/복구·실제 kubelet binding/런처/CNI/native다. 이 ingress는 실제 배포/전체 CRI 수용이 아니다.

## v0.462 이력 — 원래 owner의 단계별 CRI 실행 연결

[설계](../../design/runtime-kubelet-stages-v0462.md)/[검증](../../evidence/runtime-kubelet-stages-v0462-2026-10-08.json).
기존 `runtime_gpu_host_execution.py`: prepare/run_sandbox/create_container/start_container·원래 일괄 start 공통 내부 단계·socket/CID 보존이다.
`tests/test_runtime_gpu_host_execution_stages.py` 신규50·기존 coordinator fixture Create 반환을 실제 CID 계약에 맞췄다.
관련10파일359 pass·제품 구현1/기존 시험1/신규 시험1이다. 원래 Go62/SQL/uv.lock/중앙 회계·권한은 변경하지 않았다.
단계별 연결은 실제 CRI server나 kubelet 배포가 아니다. 다음 인증 진입점/상태·종료·Owned 복구/CNI/native·실제 사용자 여정이다.

## v0.461 이력 — route named RuntimeClass renderer/원래 cleanup

[설계](../../design/runtime-route-class-read-v0461.md)/[검증](../../evidence/runtime-route-class-read-v0461-2026-10-08.json).
`scripts/render_release_pilot_route_rbac.py`: 선택 class NAME=UID/v2·named get·별도10객체 이름·v1 golden bytes다.
`scripts/cleanup_release_pilot_route_rbac.py`: 같은 receipt/manifest 재구성·original UID/RV history를 재사용하고 새 class 존재/handler를 Owned gate로 요구하지 않는다.
`tests/test_release_pilot_route_runtime_class.py` 신규31·기존 cleanup fixture 확장1이다. 기존 RuntimeClass dependency/placement/native/회계 구현은 변경하지 않았다.
관련99 pass·actual class Absent·도구 offline 출력/클러스터 apply0·actual image/node455·schema062 유지다. 다음 actual kubelet/native 설치·사용자 경로 연결은 미완료다.

## v0.460 이력 — FIRST 전 동일 CNI envelope predicate

[설계](../../design/runtime-launch-envelope-v0460.md)/[검증](../../evidence/runtime-launch-envelope-v0460-2026-10-08.json).
`packages/agent/src/gpu_platform_agent/runtime_daemon_process.py`의 `validate_execution_envelope`를 원래 `_creator`와
`runtime_gpu_host_runtime.py`의 writable `_configured`가 함께 사용한다. closed decoder 다음·pin/bootstrap/S1 이전이며 readonly/Owned에는 gate 없다.
`tests/test_runtime_launch_envelope.py` 신규30은 capability별 deny·FIRST/retained/Unknown·경쟁/restart·원래 spawn 전 revoke를 검증한다.
기존 central/source/native/회계·SQL/lock/schema062 변경0·actual image/node455 미재배포다. 다음 native/LWS 실제 배선은 미완료다.

## v0.455 이력 — 공식 rollout의 승인 버전·same node installer

[설계](../../design/runtime-current-pilot-rollout-v0455.md)/[검증](../../evidence/runtime-current-pilot-rollout-v0455-2026-10-08.json).
[기존 rollout](../../../scripts/update_release_pilot_runtime.py)에 승인455 추가·[기존 시험](../../../tests/test_update_release_pilot_runtime.py)에10 case 추가다.
제품454 package는 동일하며 기존 TLS import/CPU smoke/installer·journal/CAS/멱등·현재 권한·중앙 usage/release·원장/Credit을 재사용한다.
actual image/node455·663 payload/27 CLI·API12 module SHA·정상 배포를 확인했다. 새로운 source/key/daemon·회계/SQL/native 구현은 없다.
관련13파일 양쪽384 final pass·전체12,896 수집만이다. 다음 actual original 증거/current 적격·v3/root/GPU/정산/claim→same P2/P3다.

## v0.454 이력 — S1 claim intent/result·original CAS consumer

[설계](../../design/runtime-gpu-claim-release-v0454.md)/[검증](../../evidence/runtime-gpu-claim-release-v0454-2026-10-08.json).
[계약](../../../packages/evidence/src/gpu_platform_evidence/runtime_gpu_claim_release.py)/[기존 replay](../../../packages/evidence/src/gpu_platform_evidence/runtime_dispatch.py)에 immutable intent/result를 추가했다.
[consumer](../../../packages/agent/src/gpu_platform_agent/runtime_gpu_claim_release.py)/[original issuer](../../../packages/agent/src/gpu_platform_agent/runtime_gpu_allocation.py)는 기존 central reader와 physical producer·creator lock/index를 재사용한다.
[node](../../../packages/agent/src/gpu_platform_agent/runtime_gpu_node.py)/[mTLS](../../../packages/agent/src/gpu_platform_agent/runtime_control_transport.py)는 settlement UUID만 받는 claim-release를 제공한다.
[reader](../../../packages/agent/src/gpu_platform_agent/runtime_permission_reader.py)는 final current 검사의 시간 경계를 적용한다. 신규31·관련27파일·새 DB/원장/key 없음이다.
다음 actual GPU/LWS/claim 수용→same P2/P3다. local reader/claim 구현을 반복하지 않는다.

## v0.453 이력 — 중앙 receipt contract·기존 bridge 검증 재사용

[설계](../../design/runtime-settlement-receipt-v0453.md)/[검증](../../evidence/runtime-settlement-receipt-v0453-2026-10-08.json).
[닫힌 계약](../../../packages/evidence/src/gpu_platform_evidence/runtime_settlement_receipt.py)/[동일 UoW adapter](../../../packages/server/src/gpu_platform/adapters/postgres/runtime_settlement_receipt.py)는 원래 allocation·current source와 snapshot을 묶는다.
[기존 runtime policy service](../../../packages/server/src/gpu_platform/application/runtime_permissions.py)/[API](../../../packages/server/src/gpu_platform/transport/runtime_permissions.py)/[reader](../../../packages/agent/src/gpu_platform_agent/runtime_permission_reader.py)를 확장했다.
[bridge](../../../packages/server/src/gpu_platform/entrypoints/serving_settlement_bridge.py)의 같은 snapshot_connection 본문을 재사용한다. 새 accounting 경로·SQL/source/key는 없다.
신규83+Credit numeric 경계3·관련21파일이다. 다음 original S1/journal·claim CAS 정상 lifecycle이며 reader 성공만으로 제거하는 코드는 없다.

## v0.452 이력 — 공식 최신 byte 설치·코드 변경 없음

[설계](../../design/runtime-offline-node-current-v0452.md)/[검증](../../evidence/runtime-offline-node-current-v0452-2026-10-08.json).
기존 [prepare](../../../scripts/prepare_runtime_pilot_inputs.py)/[installer](../../../scripts/install_runtime_pilot_inputs.py)와 직전 검증 wheel을 재사용했다.
1,361 source hash 불변·node659 payload/27 CLI·driver/admission/mappings SHA와 host execution v3 profile을 actual 확인했다.
제품 구현·API/worker435·SQL/lock·native·source/key/outbox·회계 경로 변경 없음이다. 이번 저장소 변경은 실제 배포 증거/인계 문서다.
다음 원래 Unknown 정상 증거 복구/current 중앙 적격·v3 original 실제 집행·GPU 전체 반환/비영 정산·receipt/CAS lifecycle은 별도 필수다.

## v0.451 이력 — 기존 observer 배치·SELF FD/VMA/latch

[설계](../../design/runtime-gpu-observer-boundary-v0451.md)/[검증](../../evidence/runtime-gpu-observer-boundary-v0451-2026-10-08.json).
[admission](../../../packages/agent/src/gpu_platform_agent/runtime_gpu_host_admission.py)의 observer_current는 기존 pre-pin SELF placement·같은 host/runtime/owner/handles/current를 검사한다.
[driver](../../../packages/agent/src/gpu_platform_agent/runtime_gpu_driver.py)는 이를 native I/O에 연결하고 unknown shutdown/idle 실패를 latch한다.
[reader](../../../packages/agent/src/gpu_platform_agent/runtime_gpu_mappings.py)의 observer_idle은 held scandir·모든 task protected FD/VMA·birth/cgroup을 검사한다.
[observer23 시험](../../../tests/test_runtime_gpu_observer.py)과 기존 driver 신규6을 추가했다. root compiler/native/회계/SQL/key는 바꾸지 않았다.
다음은 기존 공식 v3 original 배치와 current source/중앙 적격·root/member/device 접근의 actual 수용이다.

## v0.450 이력 — original driver·physical fact·trusted 세 source 구성

[설계](../../design/runtime-gpu-physical-fact-v0450.md)/[검증](../../evidence/runtime-gpu-physical-fact-v0450-2026-10-08.json).
[driver](../../../packages/agent/src/gpu_platform_agent/runtime_gpu_driver.py)는 root ELF/full hash/실제 C function mapping·device inode·ALL mode3를 확인한다.
[physical issuer](../../../packages/agent/src/gpu_platform_agent/runtime_gpu_physical_fact.py)/[codec](../../../packages/evidence/src/gpu_platform_evidence/runtime_gpu_physical_fact.py)는 원래 claim/Closed/end·FD/VMA와 독립 source/current 권한을 묶는다.
[공식 sources](../../../packages/agent/src/gpu_platform_agent/runtime_gpu_release_sources.py)는 host execution v3/prepare_native의 original Open 뒤 기존 세 concrete issuer를 설치한다.
기존 private release 엔진·dispatch replay·mTLS/outbox/중앙 usage/release를 확장했다. 새 SQL/key/회계기 없음이다.
신규 driver39/physical38/source13 TEST다. 다음은 root 정책에서 original observer 접근/수명·실제 집행/반환 수용이다. 현재 fixture는 actual authority가 아니다.

## v0.449 이력 — 기존 GPU admission/end의 file-backed VMA gate

[설계](../../design/runtime-gpu-mappings-v0449.md)/[검증](../../evidence/runtime-gpu-mappings-v0449-2026-10-08.json).
새 [bounded VMA reader](../../../packages/agent/src/gpu_platform_agent/runtime_gpu_mappings.py)는 `/proc/TID/map_files` 실제 rdev와 전체 budget을 검사한다.
[admission](../../../packages/agent/src/gpu_platform_agent/runtime_gpu_kernel_custody.py)/[end](../../../packages/agent/src/gpu_platform_agent/runtime_gpu_allocation_end.py)는 같은 held infrastructure/current 신원 분류를 재사용한다.
[새62 시험](../../../tests/test_runtime_gpu_mappings.py)과 기존 두 synthetic proc fixture를 변경했다. 새 evidence/DB schema/회계 API는 없다.
다음 concrete original driver ALL inventory·독립 physical-release issuer는 기존 release fact/journal/outbox/provider 경로에 연결한다.
actual probe는 현재 driver 지원 검증이며 공식 설치/물리 반환 authority가 아니다.

## v0.448 이력 — original GPU 인프라·kernel/FD 호환성 연결

[설계](../../design/runtime-gpu-infrastructure-v0448.md)/[검증](../../evidence/runtime-gpu-infrastructure-v0448-2026-10-08.json).
기준 `75e242ef5c9d8df7033934f7dd366e0a2e7f00f7`/개발448/schema062.
명시 original GPU 인프라를 trusted host 실행·kernel policy·admission/end FD census·기존 signed journal에 연결했다.
device plugin/DCGM/persistence의 같은 pidfd·cgroup/ELF FD, Pod/container/image/DaemonSet UID 또는 PID1 invocation을 대조한다.
원래 creator metadata slot CAS·I/O 전후 current 권한/신원·서비스 교체/철회/FD 이동/재시작 실패를 유지한다.
root/name/PID wildcard·자식/descendant·추가 minor·인프라 mknod 허용은 없다. generic shim64MiB/legacy policy는 보존했다.
kernel TGID/cgroup/rdev branch만으로 완전한 process 수명·driver 반환을 증명하지 않는다. 더 강한 신원 검사는 원래 held custody가 담당한다.
신규126(새 infrastructure113+기존 journal13)·고정1,350·관련41파일 source/새 prefix 각각 **1,984 수집/실행/통과**·fail/error/skip0이다.
원래7 Popen씩 terminal과 비중복 case ID를 대조했다. 7제품31의존성 offline wheel·TEST bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,186/mypy577·전체473파일 **12,588은 수집만**·최종 전체 회귀 실행0이다. 예비 실패/format 전 cohort는 합산하지 않는다.
실제 같은 workstation1/helper/boot/exec 권한과 세 관리 process·Pod/서비스 원래 신원을 재확인했다.
Linux6.8에서66 instructions 미부착 BPF load 성공→FD close다. managed parent 부재로 verifier 전용 TEST ancestor를 썼다.
actual kernel 임시 load1이며 완전한 read-only/커널 작업0은 아니다. root/member attach0·노드/서비스/자격/DB 변경0이다.
actual allocation/fence/deadline/물리 반환·LWS 비영 정산·공식 최신 배포는 미수용이다. 제품435/node436은 보존 이력이다.
SQL/lock63·원본11/동결45/native62/history·직전447 private31 보존·보존35DB 접촉0·Unknown/Credit/quota/slot 변경0이다.
다음 P1-O3는 공식 trusted installation/current 중앙 적격·실제 root/member enforcement와 독립 driver 모든 context/VMA·부분/종료 후 반환 생산자다.
이어 같은 actual LWS/GPU 전체 반환·비영 중앙 정산·멀티노드→같은 P2 offline TLS/split DB/migrate-owner-bootstrap-check/API·CLI·worker→P3 운영/복구/RC·최종 전체 회귀다.
완료한 compatibility/FD 출처/로컬 deadline·fence·committed raw 복구를 반복하지 않는다. 첫 배포판 미완료·같은 승인 재질문/NET 확대/SQL·timeout 해제/새 tenant 우회 없음이다.

원래 참여 계약: [evidence codec](../../../packages/evidence/src/gpu_platform_evidence/runtime_gpu_infrastructure.py), [custody](../../../packages/agent/src/gpu_platform_agent/runtime_gpu_infrastructure.py), [BPF compiler](../../../packages/agent/src/gpu_platform_agent/cgroup_device_infrastructure.py).
기존 host execution/kernel install/Owned readback/allocation end와 같은 정책을 사용한다. [신규 시험](../../../tests/test_runtime_gpu_infrastructure.py)·기존 journal 시험을 함께 변경했다.

## v0.447 이력 — actual GPU 인프라 FD 출처·필수 호환성 보정

[설계](../../design/runtime-gpu-system-holder-provenance-v0447.md)/[검증](../../evidence/runtime-gpu-system-holder-provenance-v0447-2026-10-08.json).
기준/제품 소스 `78035b655151ba7fc86ef82e82fee89ca235a029`/개발447/schema062·actual 제품435/node436은 보존 이력이다.
446 구현 뒤 같은 승인된 기존 workstation1/helper/RO host와 Kubernetes 선택 메타데이터를 읽었다. 신규 node exec2·서비스/정책/DB 변경0이다.
보호 FD 보유자3: NVIDIA device plugin·DCGM exporter·host `nvidia-persistenced`다. executable SHA/원래 start ticks/cgroup을 재대조했다.
앞2개는 current Pod UID→container ID/image digest→original DaemonSet UID, 뒤1개는 systemd MainPID/InvocationID/cgroup/active와 연결됐다.
task2,306·FD stat50,085·thread FD 참조386·race1·unreadable0이다. shared FD 중복이며 unique FD/GPU 작업386개가 아니다.
선별 NVIDIA VMA metadata0도 driver context/allocation/물리 반환 증명은 아니다. args/environ/FD 내용/Secret/DB는 열지 않았다.
현재 권한/노드 문제가 아니라 **정상 GPU 인프라와 전역 protected FD=0/root deny 계약의 호환성**을 실제로 식별했다.
현재 신원은 미래 trust/lifetime 권위가 아니다. PID/root/name whitelist·서비스 정지·root/member policy 완화·Unknown 변경은 하지 않았다.
필수 다음 P1-O3는 exact original 인프라 참여/현재 권한/lifetime·재시작/철회 실패 계약의 구현·시험, driver 모든 context/VMA·부분 반환 생산자다.
완료한 FD 출처 점검·deadline/fence 로컬 생산자·committed raw 복구를 반복하지 않는다. 공식 설치/중앙 적격→actual same LWS/GPU/전체 반환/비영 정산·멀티노드→P2/P3/RC다.
제품1,346 source hash 불변·447 신규 관련/전체 시험 실행0이다. 직전446 source/새 prefix 각각1,000 통과·전체12,462 수집만은 보존한 이전 시험이다.
447은 actual 증거/문서 증분이며 문서·OpenAPI·링크·원문 hash·비밀 미노출을 검증한다. SQL/lock63·원본11/동결45/native62/history·v446 private83 유지다.
host/resource/credential/권한/Unknown/Credit/quota/slot 변경·DB 접속/보존35DB 접촉·actual 배포/authority/물리 반환/정산 수용0·첫 배포판 미완료다.
동일 승인 범위 재질문/NET 확대·임의 whitelist/foreign kill·SQL/timeout·새 tenant/project 우회 없이 기존 중앙 회계/CAS/멱등/불변 이력/원자 감사 유지다.

제품 코드 변경0이다. 핵심 수정 대상은 `cgroup_device_boundary.DeviceBoundaryPolicy`와 `runtime_gpu_kernel_custody._foreign_fds`/`runtime_gpu_allocation_end.census`의 explicit infrastructure lifetime 계약이다.
현재 v446 private closed deadline/fence 엔진·signed replay·기존 outbox/중앙 경로는 재사용한다. 새로운 회계기/신원 이름 기반 positive fallback은 만들지 않는다.

## v0.446 이력 — original live launch-fence 사실·actual 읽기 전용 출처 점검

[설계](../../design/runtime-gpu-fence-fact-v0446.md)/[검증](../../evidence/runtime-gpu-fence-fact-v0446-2026-10-08.json).
기준 `eacbd75a436ca857852d91154a57d208b08c2429`/개발446/schema062·actual 제품435/node436은 보존 이력이다.
원래 Closed allocation·retained claim·root/member deny·PID1 deadline과 현재 protected FD census를 독립 source 원문에 연결했다.
deadline/fence 두 concrete class만 공유 private journal→기존 outbox/lookup-before-retry/ACK를 사용한다. generic provider/새 회계기 없음이다.
현재 권한/등록/ownership/descriptor/kernel을 native·remote I/O 뒤 다시 확인한다. safe census churn은 허용하고 마지막 새 census를 기록한다.
fence ID는 원래 allocation/generation/kernel의 안정적 digest이며 시각은 현재 관측이다. live 정상 Close·deadline 전만 fresh 발행한다.
committed raw 복구·same creator source 재열기는 새 census/시각/regrant 없이 동일 원문만 재전송한다. deadline 기존 계약은 유지한다.
신규36·고정1,346·관련23파일 source/새 offline prefix 각각 **1,000 수집/실행/통과**·fail/error/skip0이다.
원래4 Popen씩 terminal·551.208/516.378초·raw ID997/기존 import-time UUID3 정규화 후1,000 동일·차이 원문 보존이다.
7제품31의존성 offline wheel·제품 module385는 새 prefix다. TEST 의존성/scripts bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,182/mypy574·전체472파일 **12,462는 수집만**·최종 전체 회귀 실행0(관련1,000 별도)이다.
실제 로컬 signed SQLite/outbox/경쟁/fork/mTLS와 새 /tmp PG API ACK/철회를 시험했다. root PID1/GPU/kernel/BPF 양성은 TEST다.
actual scope/현재 두 노드·helper 신원/exec 권한을 읽기 전용 확인하고 기존 workstation1 helper에서 host 명령2개를 실행했다.
task2,308·FD stat50,427·보호 FD 참조386(195:286/238:100)이 선언 parent 밖에 있다. 스레드별 shared FD 중복이므로 작업/프로세스386개가 아니다.
race1·unreadable0·FD 내용/args/environ/Secret 미열람·driver context/VMA/holder 출처·서비스 수명은 미검증이다.
host/resource/credential/DB/Unknown/Credit/quota/slot 변경0·DB 접속/보존35DB 접촉0·actual 배포/authority/물리 반환/정산 수용0이다.
SQL/lock63·원본11/동결45/native62/history·v445 private82를 대조했다. actual 원래44/root mount/partial 자료도 보존한다.
다음 P1-O3 **실제 FD holder 출처·소유권/명시 trusted 서비스 수명**→physical-release 모든 context/VMA·부분 반환/종료 후 독립 사실·공식 설치/중앙 적격이다.
이어 공식 최신 rollout→same LWS/GPU/전체 반환/비영 중앙 정산·멀티노드→same P2/P3/RC·최종 전체 회귀다.
첫 배포판 미완료·현재 권한/CAS/멱등/불변 이력/원자 감사 유지·동일 host 승인 재질문/NET 확대·임의 whitelist/foreign kill·SQL/timeout·새 tenant 우회 없음이다.

`agent.runtime_gpu_release_fact._OriginalGPUReleaseFactIssuer`: 닫힌 공통 엔진·exact class mode/원래 descriptor pin이다.
`runtime_gpu_fence_fact.OriginalGPULaunchFenceFactIssuer`: typed original custody의 새 live inspect_end·`runtime_gpu_deadline_fact`: 기존 얇은 concrete class다.
`evidence.runtime_gpu_fence_fact/runtime_gpu_deadline_fact/runtime_dispatch`: signed closed codec/shared armed readback·`runtime_gpu_node/runtime_control_transport`: 내부 fence 두 operation이다.
`test_runtime_gpu_fence_fact`: 신규36·deadline 신규39 회귀도 그대로 통과했다. DB/native/uv.lock/중앙 회계 변경0이다.

## v0.445 이력 — original GPU deadline 사실·기존 독립 source

[설계](../../design/runtime-gpu-deadline-fact-v0445.md)/[검증](../../evidence/runtime-gpu-deadline-fact-v0445-2026-10-08.json).
기준 `bb65ab87c32c21a4a5cd7eb28f9dd21ad7d73dbb`/개발445/schema062·actual 제품435/node436은 보존 이력이다.
다른 source ID/principal/key의 기존 release source로 original root PID1/held GPU timer의 현재 deadline 사실을 발행한다.
현재 권한·등록·original boot/creator/claim/kernel/OS readback을 native/HTTP 뒤 다시 확인한다. 새 launch window와 구분하고 절대 deadline은 유지한다.
signed journal→기존 release outbox/lookup-before-retry/ACK다. committed raw 복구와 same creator source 재시작에는 새 deadline sample/시각이 없다.
fresh positive는 deadline 전의 원래 armed kernel만 지원한다. 종료된 kernel/whole-owner 유실·부재를 긍정 사실로 만들지 않는다.
신규39·고정1,342·관련20파일 source/새 offline prefix 각각 **875 수집/실행/통과**·fail/error/skip0이다.
원래4 Popen씩 terminal·460.227/472.124초·raw ID872/기존 import-time UUID3 정규화 후875 동일·원래 차이 보존이다.
7제품31의존성 offline wheel·제품 module382는 새 prefix다. TEST 의존성/scripts bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,178/mypy571·전체471파일 **12,426은 수집만**·최종 전체 회귀 실행0(관련875 별도)이다.
로컬 signed SQLite/outbox/경쟁/fork/mTLS와 새 /tmp PG의 실제 API ACK·등록 철회를 시험했다. root PID1/GPU/kernel/BPF 양성은 TEST다.
예비 fixture cleanup/API group FK/mTLS 호출을 교정했다. 원래 예비와 예비 source 고정 기록은 보존하고 최종 수에 합산하지 않는다.
actual cluster/host/resource/credential/DB 연결·변경0·Unknown/Credit/quota/slot 변경0·보존35DB 접촉0·445 actual 배포0이다.
SQL/lock63·원본11/동결45/native62/history·v444 private72를 대조했다. deadline ACK는 실제 fence/물리 반환/정산 수용이 아니다.
다음 P1-O3 original launch-fence/physical-release producer·종료 후 독립 사실·공식 설치 연결/중앙 적격→actual same LWS/GPU/전체 반환/비영 정산·멀티노드→P2/P3/RC다.
첫 배포판 미완료·기존 중앙 usage/release/원장/Credit 재사용·동일 host 승인 재질문/NET 확대·SQL/timeout·새 tenant/project 우회 없음이다.

`agent.runtime_gpu_deadline_fact.OriginalGPUDeadlineFactIssuer`: 같은 creator/typed original kernel→native fact→기존 release source다.
`evidence.runtime_gpu_deadline_fact`/`runtime_dispatch`: closed signed codec/replay·`runtime_gpu_node/runtime_control_transport`: 내부 명시 operation 두 개다.
`release_outbox/runtime_release_source`: default thread restriction 유지·same lease의 opt-in thread 사용·`test_runtime_gpu_deadline_fact`: 신규39다.

## v0.444 이력 — owner 유실 뒤 committed Close 원문 복구

[설계](../../design/runtime-allocation-raw-recovery-v0444.md)/[검증](../../evidence/runtime-allocation-raw-recovery-v0444-2026-10-08.json).
기준 `df85abbf12935d5924393ea78abf5aaf5f672e2b`/개발444/schema062·actual 제품435/node436은 보존 이력이다.
원래 bootstrap/public key·exclusive noncreating lock으로 native journal을 읽기 전용 검증한다.
이미 committed된 Close 원문만 원래 source/outbox에 복사하고 기존 publisher/lookup-before-retry/ACK/중앙 회계를 재사용한다.
미커밋 Close·owner/handle 부재·deadline으로 종료나 반환을 만들지 않는다. claim/Unknown/Credit/quota/slot 유지다.
`runtime_bootstrap.receipt`: private native key/runtime 없는 signed metadata 검증. `load`는 기존 native 검사를 유지한다.
`runtime_allocation_raw`: 동일 target/session/committed 원문 prefix 순수 공통 검증·투영이다.
`runtime_allocation_recovery`: 기존 flock+읽기 전용 native journal→기존 source/outbox/relay·운영 python -m 경로다.
`runtime_allocation_publish`: recovery 뒤 outbox가 앞선 경우 committed 투영으로 exact 비교하고 native transport copy만 재개한다.
`test_runtime_allocation_recovery`: 신규33·alias/서명/schema/sidecar/owner/credential·응답 유실/32경쟁/fork/CLI/원래 publisher/중앙 ledger0다.
신규33·고정1,339·관련19파일 source/새 offline prefix 각각 **651 수집/실행/통과**·fail/error/skip0이다.
원래4 Popen씩 terminal·699.566/690.991초·raw ID648/기존 import-time UUID3 정규화 후651 동일·원래 차이를 보존한다.
7제품31의존성 offline wheel·제품 module374는 새 prefix다. TEST 의존성/scripts bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,175/mypy569·전체470파일 **12,387은 수집만**·최종 전체 회귀 실행0(관련651 별도)이다.
예비 JSON text/bytes·bootstrap inode 검사와 ACK 기대 오류를 보정했다. 원래 예비9 중8통과/1실패·보정 tail7통과는 최종 수에 합산하지 않는다.
actual cluster/host/resource/credential/DB 연결·변경0·보존35DB 접촉0·444 actual 배포0이다.
SQL/lock63·원본11/동결45/native62/history·v443 private72를 대조했다. 실제 GPU 반환/fence/정산 수용은 아니다.
다음 P1-O3 독립 launch-fence/deadline/physical-release producer/원래 중앙 적격→공식 rollout/same LWS·GPU·전체 반환·비영 정산·멀티노드→P2/P3/RC다.
첫 배포판 미완료·동일 승인 host 조합 재질문/NET 확대·SQL/timeout·새 tenant/project 우회 없음이다.

## v0.443 이력 — positive original kernel exit·retired Close

[설계](../../design/runtime-gpu-allocation-retired-v0443.md)/[검증](../../evidence/runtime-gpu-allocation-retired-v0443-2026-10-08.json).
신규 `runtime_kernel_end.pidfd_exit/cgroup_end`: retained pidfd POLLIN·cgroup2 original inode unlink/recursive Empty다.
`runtime_gpu_kernel_custody.inspect_retired_end`: original signed anchor/root/claim·positive kernel end/census·Empty exact deny다.
`runtime_gpu_allocation.close_retired_allocation/_close`: same engine/two reads/current 권한·Closed current allocation false다.
`runtime_gpu_node`/`runtime_control_transport`: explicit mTLS retired operation·`evidence.runtime_gpu_allocation/runtime_dispatch`: retired profile/original snapshot codec다.
신규 `test_runtime_kernel_end`28/`test_runtime_gpu_allocation_retired`40·관련19파일 source/새 prefix 각각693 수집/실행/통과다.
schema/native/uv.lock/회계 변경0·claim 유지·actual 변경0·whole-owner/handle 유실 복구·독립 release 미완료다.
다음 original retained custody/독립 release→actual P1→same P2/P3/RC다.

## v0.442 이력 — original Close·native end readback

[설계](../../design/runtime-gpu-allocation-close-v0442.md)/[검증](../../evidence/runtime-gpu-allocation-close-v0442-2026-10-08.json).
`runtime_gpu_allocation.OriginalGPUAllocationIssuer.close_allocation`: original lock/current/claim·두 native readback·불변 Close다.
`runtime_gpu_kernel_custody.inspect_end`/신규 `runtime_gpu_allocation_end.census`: same live anchor/root/deny·bounded thread-private cgroup/FD다.
`evidence.runtime_gpu_allocation`/`runtime_dispatch`: Close codec/prerequisite/불변 sequence/hash·caller Closed/reopen 거절이다.
`runtime_allocation_publish`: committed Close만 기존 Snapshot/outbox 복구·`runtime_gpu_node`/`runtime_control_transport`: 명시 mTLS close다.
신규 `test_runtime_gpu_allocation_close`47/`test_runtime_gpu_allocation_end`32·관련16파일 source/새 prefix 각각593 수집/실행/통과다.
API/schema/native/uv.lock/회계 변경0·claim 유지·actual 변경0·deadline 후/whole-owner 종료 recovery 미완료다.
다음 original 종료 recovery/독립 release producer→actual P1→same P2/P3/RC다.

## v0.441 이력 — canonical bounded Pod 수량과 중앙 metering

[설계](../../design/bounded-serving-metering-v0441.md)/[검증](../../evidence/bounded-serving-metering-v0441-2026-10-08.json).
`contracts.serving_resources.pod_quantities`: strict plan 수량/validated binding·기존 aggregate budget·ephemeral/NVIDIA0다.
`adapters.user_lws.pod_resources`/`domain.serving_metering.resources`: 같은 pure helper·두 rank requests/limits 정확 비교·malformed binding409다.
`test_bounded_serving_metering`71: pure 수량/구조55·prepare 이전 bounded fixture/새 /tmp PG 중앙 회계16이다.
기존 사용/반환/원장/Credit/현재 auth·CAS·원자 감사는 재사용한다. API/schema/native/uv.lock 변경0이다.
신규71 source/새 offline prefix 통과·관련 최종 원문은 검증·전체12,207 수집만·actual 제품435/node436 유지다.
다음 original GPU Close·독립 release producer→same 중앙 적격/실제 LWS/GPU/정산·멀티노드→P1/P2/P3다.

## v0.440 이력 — original allocation issuer의 연속 관측

[설계](../../design/runtime-gpu-allocation-observe-v0440.md)/[검증](../../evidence/runtime-gpu-allocation-observe-v0440-2026-10-08.json).
`runtime_gpu_allocation.OriginalGPUAllocationIssuer.observe`: 같은 creator→journal/current·원래 Open 그대로·fresh observed_at/연속 hash다.
pending raw는 기존 publisher로 복구만 한다. 다른 PID·시각 역행·원래 kernel/claim/권한 상실은 새 원문 없이 거절한다.
`runtime_gpu_node`/`runtime_control_transport`: 닫힌 allocation-observe·같은 peer/operation 권한·native_invoked/권위 flag false다.
`test_runtime_gpu_allocation_observe`31: head stale/fresh·ACK 분리·만료 admission 보존·원문/전송/mTLS 응답 유실·32 경쟁·metadata restart·다른 PID 거절이다.
관련12파일 source/새 offline prefix 각각398 통과·전체12,136 수집만·TEST GPU/root/BPF 양성은 actual 권위가 아니다.
새 API/schema/native/uv.lock/원장/Credit 변경0·actual 제품435/node436에440 미배포다.
다음 CPU Unknown original member/집행 이력·중앙 복구 조건과 별도 GPU custody/독립 Close-release→actual P1/P2/P3다.

## v0.439 이력 — 기존 release 원문/relay와 공유 FIRST

[설계](../../design/runtime-release-source-v0439.md)/[검증](../../evidence/runtime-release-source-v0439-2026-10-08.json).
`release_outbox`: create=False/current·원래 dev/inode/owner/mode·schema/등록/DELETE journal/서명/ACK·I/O 후 재검사다.
`runtime_allocation_source_install`: 닫힌 kind별 profile/loader만 공유한다. allocation 공개 profile/leaf/응답은 유지한다.
`runtime_release_source_install`: 명시 FIRST CLI·원래 등록/key/current auth/빈 catalog·atomic private root·부분 보존이다.
`runtime_release_source`: existing-only 운영 source/로컬 current·인증 등록 전후 대조·기존 flush·status/flush CLI다.
`test_release_outbox_existing`87/`test_runtime_release_source`99: 원문/ACK 유실·재시작·교체/alias·quarantine·FIRST 경쟁/process death·TLS/중앙 auth/revoke다.
관련14파일 source/새 prefix 각각581 통과·전체12,105 수집만이다. 새 API/schema/uv.lock/원장/Credit/native 변경0이다.
다음 원래 독립 issuer/custody/집행과 실제 실행 증거의 공식 연결/중앙 심사→actual P1/P2/P3다.

## v0.438 이력 — 같은 material 엔진과 release 전용 진입점

[설계](../../design/runtime-release-material-v0438.md)/[검증](../../evidence/runtime-release-material-v0438-2026-10-08.json).
`runtime_allocation_material`의 내부 kind 분기만 공유한다. allocation 공개 함수/CLI의 profile/bytes는 그대로다.
`runtime_release_material`의 prepare/show/register CLI는 release profile만 수용하며 네 false flag를 반환한다.
`test_runtime_release_material`135: 세 capability의 경쟁/fsync/process loss·domain/key 분리·중앙 CAS/replay/revoke·TLS다.
`test_observation_remote` TEST 서버만 경로별 exact admin/source credential opt-in을 추가했고 기존22 기본 사례도 회귀한다.
관련 source/새 offline prefix 각각369 수집/실행/통과다. 새 API/schema/원장/Credit/native/uv.lock 변경0이다.
다음 release existing-only/FIRST·원래 독립 issuer/custody/중앙 심사→actual signed custody/LWS→P1/P2/P3다.

## v0.437 이력 — 기존 구현의 실제 source 등록·FIRST 수용

[설계](../../design/runtime-allocation-first-pilot-v0437.md)/[검증](../../evidence/runtime-allocation-first-pilot-v0437-2026-10-08.json).
`runtime_allocation_material --prepare/--register`·`runtime_allocation_source_install --initialize`를 actual capsule436에서 사용했다.
제품/시험/SQL/uv.lock·native 코드 변경0이다. `rotate_release_pilot_oidc`의 기존 공식 갱신 경로도 그대로 사용했다.
관련4파일119 통과·전체11,784 수집만·actual 동일 POST replay/재열기/중복 FIRST 거절/미등록401이다.
중앙 source1/등록1/멱등1/감사1·session0·retained/ACK0이며 metadata/ACK는 native 권위가 아니다.
다음 이미 생성한 source와 기존 `runtime_bootstrap`/custody/원래 native/RPC·사용자 LWS를 연결한다.
다시 material/FIRST를 생성하거나 별도 회계기를 만들지 않는다. actual P1→same P2/P3/RC는 남아 있다.

## v0.436 이력 — FIRST 키/token과 원래 중앙 등록 연결

[설계](../../design/runtime-allocation-material-v0436.md)/[검증](../../evidence/runtime-allocation-material-v0436-2026-10-08.json).
`runtime_allocation_material`: closed prepare/show/register CLI·fresh leaf/O_EXCL/fsync·manifest/파일/pin 검증·원문 고정 재전송이다.
`authority_relay.register_source`: 기존 POST origin/TLS에 닫힌 관리 CAS/멱등 header만 추가한다. 일반 intake header override는 없다.
`test_runtime_allocation_material`69/`test_authority_relay`신규10: 경쟁·부분/교체·process/restart·실제 /tmp API/PG replay/auth/revoke·FIRST 연결·TLS다.
source/새 prefix 각각207 통과·전체11,784 수집만이다. 기존 loader/중앙 회계/SQL/uv.lock·native source는 보존한다.
actual 새637payload 모듈 설치/조회만 수용했다. 다음 실제 원래 binding/material 등록→FIRST→signed custody/적격 LWS→P1/P2/P3다.

## v0.435 이력 — 기존 CAS rollout의 실제 source 경로 배포

[설계](../../design/runtime-source-pilot-rollout-v0435.md)/[검증](../../evidence/runtime-source-pilot-rollout-v0435-2026-10-08.json).
`scripts/update_release_pilot_runtime.py`: 닫힌 opt-in435·기존 UID/RV CAS/current·non-release 보존/멱등/응답 유실 재개다.
`tests/test_update_release_pilot_runtime.py`: 새로운 release의 응답 유실/동일 schema dry-run/apply 사례3 추가다.
제품 package/SQL/uv.lock 변경0·v434 제품636payload를 offline image435로 실제 API/worker4개에 배포했다.
source/새 prefix 각각358 통과·전체11,705 수집만·actual 모듈9 SHA/TLS health200/등록 GET2 거절401이다.
다음 original node-bound 등록/키·내구 자격/FIRST·signed custody·사용자 LWS→actual GPU→same P2/P3/RC다.

## v0.434 이력 — FIRST source 공급과 기존 auth

[설계](../../design/runtime-allocation-source-install-v0434.md)/[검증](../../evidence/runtime-allocation-source-install-v0434-2026-10-08.json).
`runtime_allocation_source_install`: 닫힌 FIRST config·parent/source pin·등록/빈 catalog 전후 검사·atomic fresh leaf·source.json O_EXCL/fsync다.
`runtime_allocation_source`: 공통 순수 policy validation을 공유하되 loader는 pin/create=False를 요구한다.
`authority_relay.get_registration`: 같은 고정 origin/TLS/source 자격의 GET이다.
server `authority_sources`: 기존 authenticate/revoke lock에서 source 자신의 공개 등록만 읽는다. 등록 CAS/감사·중앙 회계는 그대로다.
OpenAPI 새 GET2 및 기존 runtime snapshot 누락3/schema4 동기화·기존 경로 변경/삭제0이다.
신규41과 기존 outbox/head/ACK/publisher/signed bootstrap/provision/실행 회귀를 양쪽481 통과했다.
actual은 RO scope/설치된 API route·custody 부재만이다. 다음 actual 배포/original 공급→signed custody/LWS→GPU→P2/P3다.

## v0.433 이력 — 실행 연결과 shared literal TLS

[설계](../../design/runtime-execution-tls-v0433.md)/[검증](../../evidence/runtime-execution-tls-v0433-2026-10-08.json).
`pinned_https.literal_address`: canonical IP 순수 검증, 기존 pilot transport가 공유한다.
`authority_relay.AuthorityRemote`: 선택 HTTPS 목적지·same Host/SNI/CA·목적지 변경 거절이다.
`runtime_allocation_source`/`runtime_gpu_host_execution`: 닫힌 optional field·별도 source/운영자 token·같은 origin/CA/dial이다.
실행 Kubernetes는 root 또는 닫힌 Rancher proxy 경로만 허용한다. source authority origin은 root-only를 유지한다.
`kubernetes_http`: 동일 CA bytes pin/context·선택 shared HTTPS handler·기존 projected token/REST API path 검사를 유지한다.
`test_runtime_execution_tls`: 신규54·실제 loopback TLS/lost ACK·원래 source reopen, central/native 양성은 TEST다.
기존 observation fixture hook만 TEST 확장했다. source/새 설치본 각각366 통과, actual Rancher 읽기 전용 GET5다.
다음 original source/session/custody/user LWS·actual GPU/정산→same P2→P3다.

## v0.432 이력 — 정식 host entry와 원래 TLS origin

[설계](../../design/runtime-host-environment-v0432.md)/[검증](../../evidence/runtime-host-environment-v0432-2026-10-08.json).
`runtime_gpu_host_environment`: closed envelope·동일 boot/manager와 original namespace pin·사전 admission/Owned 분리다.
`runtime_gpu_host_runtime`/`runtime_gpu_host_stop`: 명시 host CLI·same view 수명/복원·기존 S1/CAS/job 경로다.
`nri_s1_pilot_transport`/`runtime_gpu_host_bootstrap`: 선택 literal 목적지·기존 config hash/current 검사다.
`pinned_https`/`observation_remote`: origin Host/SNI/CA 유지·proxy/redirect 거절·relay loopback 및 기존 import alias 보존이다.
신규 environment/TLS42와 기존 view/경쟁/재시작/Unknown/Owned/credential-check 회귀를 source/새 설치본 각각363 통과했다.
actual metadata/Owned/view 복원만 수용했다. 다음 적격 source/session/custody/user LWS·actual GPU→P2→P3다.

## v0.408 원래 root link 생성·원문·native 정리 port

[설계](../../design/runtime-gpu-original-link-v0408.md)/[검증](../../evidence/runtime-gpu-original-link-v0408-2026-10-07.json).

`cgroup_device_link`: 닫힌 command15/28/34·OriginalCgroupDeviceLink의 exact FD/pin/current·단일 native detach다.
`runtime_gpu_kernel_install`: trusted opt-in link_kernel·기존 mutex/journal의 별도 original profile/Link 기록이다.
`runtime_gpu_boundary`/`runtime_dispatch`: legacy Attempt 소급 link 추가·link 원문 없는 Program/Ready·변조/중복을 거절한다.
`runtime_gpu_kernel_custody`: 같은 원래 FD의 전후 current 검사다. `runtime_gpu_owned`는 FD 없는 새 mode restore를 거절한다.
신규 native/link 설치43건과 Owned downgrade 거절1·기존 kernel/custody/allocation/current/graph/parent/permission/journal 회귀다.
내구 detach 제어·whole-owner custody·운영 builder는 아직 미완료다. 다음 actual P1→P2→P3까지 선택 기능 없이 진행한다.

## v0.407 전체 app prerequisite와 exact parent StopUnit

[설계](../../design/runtime-gpu-app-parent-cleanup-v0407.md)/[검증](../../evidence/runtime-gpu-app-parent-cleanup-v0407-2026-10-07.json).

`runtime_gpu_app_cleanup`: 원래 signed 상태의 전체 prerequisite, borrower→root 전체 lease와 기존 Owned 정리 순서다.
`runtime_gpu_parent_stop.OriginalGPUParentStop`: current central/actor/PID1·exact parent invocation/inode와
전체 original heads를 검사하고 같은 원래 stream/job을 기존 S1 이력에 기록한다.
`recorded_parent_stop`은 과거 Known job metadata만 조회하고 native/GPU authority를 제공하지 않는다.
`nri_s1_install_journal.host_parent_stop_event`: 기존 events/hash chain의 intent/job/result·CAS와 같은 파일 worker rw다.
`systemd_private_manager`: 닫힌 creator/parent별 original watcher pin·동일 stream의 StopUnit 한 번만 허용한다.
`test_runtime_gpu_app_cleanup`/`test_runtime_gpu_parent_stop`/기존 creator manager 시험은
로컬 signed/S1/ELF와 TEST host/PID1/job 효과를 구분한다. 다음은 root detach/control 복구와 actual P1→P2→P3다.

## v0.406 전체 original member와 공유 root의 Owned 복구

[설계](../../design/runtime-gpu-owned-graph-v0406.md)/[검증](../../evidence/runtime-gpu-owned-graph-v0406-2026-10-07.json).

`runtime_gpu_owned_graph.OwnedGPUHostGraph`/`restore_owned_graph`: closed exact S1 inventory와 전체 원래 flock,
S1 creator/daemon/PID1/parent 대조·root journal lease의 읽기 참조·모든 member 현재 Owned 검사다.
`dispatch_all`은 기존 Owned 단계 하나를 전 member에 적용하며 parent/root/반환/정산을 완료하지 않는다.
`runtime_gpu_owned.OwnedGPUCurrent`: trusted exact graph의 borrower root readback과 protected major·원래 객체 pin이다.
`runtime_gpu_node.restore_owned`: 같은 기존 복구 adapter에 trusted host graph를 전달한다. 요청/RPC provider가 아니다.
`test_runtime_gpu_owned_graph`/기존 Owned·reference fixture는 실제 S1/서명 journal/ELF와 TEST host/PID1/BPF를 분리한다.
다음 전체 app prerequisite·parent/root stop-detach → actual P1 → 같은 P2 → P3/RC다.

## v0.405 기존 S1의 최초 효과 전 전체 original 참조

[설계](../../design/runtime-gpu-host-references-v0405.md)/[검증](../../evidence/runtime-gpu-host-references-v0405-2026-10-07.json).

`runtime_gpu_host_references`: exact reference/event 계약·원래 signed bootstrap/key/lock/native pin capture·
원래 ordered inventory의 slow I/O 전후 검증이다. 별도 권위/store/key/회계기가 아니다.
`nri_s1_install_journal.host_gpu_reference`: 기존 events/hash chain/transaction의 reference와 closed CAS다.
worker는 원래 pin의 기존 파일만 rw로 열고 자신의 connection만 닫는다. schema/create/migrate는 하지 않는다.
`runtime_cri_peer`: 최초 authorizer의 원래 bootstrap receipt를 `prepare_native`에 전달한다.
`runtime_gpu_host_runtime`: 최초 root/deadline/issuer 전에 참조를 보존하고 native root/binary·현재성을 재검사한다.
`runtime_gpu_host_install`: closed 이력을 신규 admission gate에서 현재 검사한다.
`test_runtime_gpu_host_references`/`runtime_gpu_reference_fixture`와 기존 host prepare/runtime 시험은
실제 private SQLite/서명 원문·TEST host/PID1/BPF를 분리한다. 참조가 공유 Owned/물리 반환 권위를 주지 않는다.
다음은 이 exact inventory를 기존 중앙 Owned·원래 root journal/program/invocation에 연결하는 공유 graph 정리다.

## v0.404 최초 GPU native의 원래 설치 입력 연결

[설계](../../design/runtime-gpu-host-inputs-v0404.md)/[검증](../../evidence/runtime-gpu-host-inputs-v0404-2026-10-07.json).

`runtime_gpu_host_inputs.OriginalGPUHostNativeInputs`: 원래 runtime/lease/controller·binary/root/manager 입력 선언과 pin이다.
`materialize`는 accepted final bundle/shim으로 기존 concrete reader를 최초 node 전에 만든다.
attempt 소비·slow I/O 교체 거절·원래 reader/claim 보존이며 새 positive provider/회계기/store가 아니다.
`runtime_gpu_host_runtime.member_plan`/`runtime_gpu_host_member`: 같은 typed 입력을 builder와 pinned factory 생성 전에 필수 전달한다.
`runtime_daemon_supply`: metadata I/O 전후 입력을 대조하고 같은 metadata 재시작에 유지한다.
`runtime_cri_bundle`: handoff 뒤 concrete reader를 최초 native factory의 로컬 복사본에만 전달한다.
metadata callback/legacy OS reader는 native 양성을 대신하지 않는다. 기존 중앙 mask·installer/issuer/journal 경로다.
`test_runtime_gpu_host_inputs`/기존 host member/enrollment 시험은 누락/교체·손실·경쟁·publication/restart를 검증한다.
host/kernel 양성은 TEST다. 다음 내구 전체 original 공유 graph → actual P1/P2/P3다.

## v0.403 원래 private PID1의 닫힌 GPU deadline 쓰기

[설계](../../design/systemd-deadline-private-v0403.md)/[검증](../../evidence/systemd-deadline-private-v0403-2026-10-07.json).

`systemd_deadline_private.PrivateDeadlineUnits`: immutable plan·signed Dispatch·same lease/manager/bus를 대조한다.
원래 stream의 Subscribe/JobRemoved와 닫힌 StartTransientUnit/auxiliary helper·StopUnit·optional ResetFailedUnit을 연결한다.
현재 mask/plan/policy/stream/writer/watch·original invocation을 slow I/O 전후 pin한다. Unknown/재시도 금지는 기존 journal이다.
`systemd_private_manager._Bus`: ExecStart a(sasb)·TimersCalendar a(ss)·auxiliary unit·empty reset reply codec이다.
Timer.Unit은 조회 전용이며, 고정 timer/helper basename으로 연결한다. argv 표면은 계속 조회 전용이다.
`systemd_deadline_install`: trusted 최초 GPU marker와 signed GPU 이력 복원에서 같은 writer를 연결한다.
`runtime_dispatch_journal`/`runtime_gpu_owned`: writer pin과 원래 invocation이 필요한 Owned unit stop 3개를 추가했다.
`runtime_private_deadline_fixture`는 TEST unit/job ports다. 실제 PID1 수용·GPU 권위로 해석하지 않는다.
`test_systemd_deadline_private`/`test_runtime_gpu_owned`: codec·손실/철회/원래 binding 변동·경쟁·재시작을 검증한다.
다음 운영 builder concrete 입력·내구 공유 graph → actual P1/P2/P3다. 신규 creator/회계기·parent/root 정리는 추가하지 않았다.

## v0.402 원래 root 설치 member의 Owned 정리

[설계](../../design/runtime-gpu-owned-v0402.md)/[검증](../../evidence/runtime-gpu-owned-v0402-2026-10-07.json).

`runtime_gpu_owned.OwnedGPUCurrent`: 같은 signed installation/root 원문과 독립 승인 actor·원래 PID1을 pin한다.
새 creator lease/shim·source·grant 없이 원래 root program ID/load time/owner/tag·parent inode를 읽고 현재성을 검사한다.
`runtime_dispatch_journal`: GPU Owned mode/typed reader pin·닫힌 state/device-deny/terminate/kill/delete만 허용한다.
`runtime_bootstrap.restore`/`runtime_permission_reader`: 원래 signed central origin/peer/reference의 기존 AND를 재사용한다.
`runtime_gpu_node.restore_owned`: 원래 GPUNode/native/device 경로를 연결하고 자체 획득 handles만 닫는다.
`test_runtime_gpu_owned`: owner 소실·signed pin·현재 권한·경쟁·Unknown/actor 재시작·I/O 변동·자격 회전·신규/미지원 효과 차단을 검증한다.
TEST OS/BPF와 실제 로컬 signed SQLite/harmless ELF를 구분한다. 공유 parent/root·다른 member 복구는 미완료다.
실제 `PrivateSystemdManager.__call__`의 deadline unit write가 없다는 점을 확인했다. TEST의 OS write 대체와 구분하며
이번 Owned mode에서는 unit 종료를 dispatch 이전 거절한다. 실제 unit write·운영 builder·공유 graph가 다음 필수 구현이다.

## v0.401 원래 GPU current의 운영 CRI 복구 연결 이력

[설계](../../design/runtime-gpu-cri-recovery-v0401.md)/[검증](../../evidence/runtime-gpu-cri-recovery-v0401-2026-10-07.json).

`runtime_gpu_node.restore`: 명시적인 permission_remote를 기존 signed bootstrap에 전달한다.
`runtime_bootstrap.restore`: bind/manager I/O 뒤 최종 GPU binding을 원래 signed permissions와 다시 대조한다.
`runtime_cri_recovery.restore`: marked GPU의 기존 mask 한 개만 재사용하고 legacy 경로는 그대로 한 번 구성한다.
`permission_policy`/`RecoveredCRIOwner`: 활성화 중앙 I/O 전후와 실행 중 target/peer/ref/reader/remote/binding을 pin한다.
`test_runtime_gpu_cri_recovery`의24건과 기존 CRI 복구 활성화 변동3건이 추가됐다.
rootful peer/OS/kernel 양성은 TEST이며 기존 legacy pidfd/IPC와 retained listener는 실제 로컬이다.
같은 original runtime/lease의 metadata 복원이지 전체 owner 소실 후 Owned 효과 graph 복구는 아니다.
다음 전체 original owner/Owned parent/root/app/native graph·trusted 운영 builder 적용 → actual P1/P2/P3다.

## v0.400 원래 GPU current의 최초 binding 지도

[현재 상태](../../design/status.md)/[설계](../../design/runtime-gpu-current-v0400.md)/[검증](../../evidence/runtime-gpu-current-v0400-2026-10-07.json).

`runtime_gpu_current`: 닫힌 GPUNativeInstallation → original runtime/lease/shim을 받는 InstalledGPUCurrent다.
`runtime_provision.create_node`: 첫 효과 전 승인 native 경로·caller/CRI를 검사하고 같은 private manager를 bind한다.
`runtime_bootstrap`: 같은 signed key/root에 gpu_native_installation/gpu_permissions 쌍을 보존하고 exact restore만 허용한다.
`runtime_permission_reader`: 같은 중앙 origin/kind/ref/peer를 pin하며 삭제/변조와 I/O 뒤 변동을 거절한다.
`runtime_allocation_head.retained_matches`: 원래 signed prefix와 head의 순수 대조만 공유하여 기존 오류 계약을 보존한다.
`runtime_dispatch_journal`: 같은 original reader를 보존하고 기존 issuer/driver-FD 뒤 현재 권한을 refresh한다.
`test_runtime_gpu_current`의35건·관련26파일 source/wheel942건씩 통과다. OS/GPU 양성은 TEST다.
전체 owner/Owned graph 및 trusted 운영 builder 입력 적용 → actual P1/P2/P3/RC가 남았다.

## v0.399 원래 GPU deadline kernel 지도

[설계](../../design/runtime-gpu-deadline-kernel-v0399.md)/[검증](../../evidence/runtime-gpu-deadline-kernel-v0399-2026-10-07.json).

evidence `runtime_gpu_deadline_kernel`은 두 GPU 전용 닫힌 profile/managed service 경로를 검사한다.
agent 동명 모듈은 GPUAnchorSnapshot/GPUKernelSnapshot과 최초 capture/동일 핸들 timer 이관을 구현한다.
`runtime_sandbox_kernel`은 저수준 mechanics만 공유하고 target/snapshot/type policy를 pin한다.
`runtime_gpu_host_runtime.prepare_native` → `systemd_deadline_install.require_gpu_kernel`이
첫 효과 전 원래 host/shim/private manager를 확인한다. read/write는 같은 stream이다.
`runtime_dispatch`는 기존 journal에 GPUDeadlineAnchor/Kernel과 필수 profile을 검사하며 CPU bytes는 유지한다.
`runtime_dispatch_journal`은 같은 authority의 원래 reader/handles를 보존하고 `runtime_deadline_gate`는
typed GPU custody를 검사하되 authority ceiling을 false로 유지한다.
`test_runtime_gpu_deadline_kernel`의 새 32건과 관련 CPU/GPU installer/bootstrap/issuer 회귀가 대상이다.
OS/PID1/kernel 양성은 명시적 TEST다. 다음 concrete GPU current/driver-FD와 전체 owner/Owned 복구다.

## v0.398 최초 source 실패 진단 지도

[설계](../../design/runtime-source-diagnostic-v0398.md)/[검증](../../evidence/runtime-source-diagnostic-v0398-2026-10-07.json).

`runtime_daemon_supply.SourceFailure`는 닫힌 12단계/6필드의 frozen local snapshot이다.
`OriginalDaemonOwner.handle`은 원래 흐름의 최초 실패만 기존 mutex로 보존하고 `diagnostic()`으로 읽는다.
다른 PID는 inherited mutex 전 거절한다. permission/내구 custody/회계 provider가 아니다.
`test_runtime_daemon_supply`는 필드·단계 실패·원래 정상 흐름·경쟁·PID·malformed op 30건을 추가했다.
`test_runtime_sandbox_service`는 동일 metadata 재시작의 source/member/record 보존 1건을 추가했다.
`test_runtime_daemon_reply_budget`는 기존 실제 ACK backpressure/finish 시험의 최초 단계 보존을 대조한다.
다음은 운영 native-current/driver-FD·전체 owner/Owned 복구 → actual P1 → 동일 P2 → P3/RC다.

## v0.397 최초 검증 완료 신호 지도

[설계](../../design/runtime-accept-readiness-v0397.md)/[검증](../../evidence/runtime-accept-readiness-v0397-2026-10-07.json).

`runtime_cri_owner._ListenerOwner.run`의 기존 `accept_ready`는 최초 검증 뒤 설정하고 종료 시 지운다.
`runtime_cri_control._start`, `runtime_daemon_supply.prepare`, `runtime_daemon_enrollment.install`,
`runtime_sandbox_launch.serve`, `runtime_sandbox_service.start`가 이 신호를 기다린다.
각 기존 시험 파일에 검증 보류/실패/조기 반환/재생/같은 자원 재시작 8건을 추가했다.
5초 제한·후속 현재 권한·CAS·회계 경로는 그대로다. 새 positive provider가 아니다.
다음 P1-O3 설치본 CPU source publication 거절 진단·보정 → 운영 native-current/driver-FD와 전체 original owner/Owned 복구 → actual P1 → 동일 P2 → P3/RC다.

## v0.396 원래 host 운영 member 공급 지도

[설계](../../design/runtime-gpu-host-member-v0396.md)/[검증](../../evidence/runtime-gpu-host-member-v0396-2026-10-07.json).

runtime_gpu_host_runtime.member_plan → runtime_gpu_host_member.OriginalGPUHostMemberBuilder → 기존 OriginalDaemonMemberPlan/store receipt → OriginalDaemonMember → 기존 managed 첫 CRI factory다.
builder는 retained lease/runtime/policy를 kwargs로 받는다. member 생성 전 factory에 명시하며 생성 뒤 pinned map을 수정하지 않는다.
runtime_daemon_supply는 typed pair/lease/original creator/parent inode를 검사하고 publication 뒤 원래 참조를 유지한다.
test_runtime_gpu_host_member는 실제 로컬 Go/store 연결·단일 공급/실패/후검사 자원 보존/교체/경쟁/metadata 재시작/전체 첫 factory를 검증한다.

## v0.395 원래 host GPU 첫 native worker 지도

[설계](../../design/runtime-gpu-host-native-v0395.md)/[검증](../../evidence/runtime-gpu-host-native-v0395-2026-10-07.json).

`runtime_gpu_host_admission.py`는 same runtime/owner/S1에 묶인 deny-only gate다. positive provider가 아니다.
`nri_s1_install_journal.py`의 host_read는 같은 원래 inode/header/input의 read-only worker 연결이다.
`runtime_gpu_host_install.py`는 이미 보존한 Known parent/creator만 현재 재검사한다.
`runtime_gpu_host_runtime.py`는 original metadata→runtime 잠금과 root→deadline→기존 issuer 준비 순서다.
`runtime_creator_lease.py`/`runtime_dispatch_journal.py`는 같은 owner/권한에 deny gate를 연결하며 새 상태 권위가 없다.
`runtime_cri_bundle.py`는 managed typed pair를 handoff 전에 검사한다. `runtime_cri_peer.py`는 원래 node를
먼저 보존하고 GPU 준비 뒤 기존 bound authorizer를 사용한다. Known/Unresolved/Owned는 fresh lease와 분리한다.
`test_runtime_gpu_host_native.py`와 `test_runtime_gpu_host_prepare_native.py`는 worker/current/실패/경쟁/replay와
Unknown/Owned 구분을 시험한다. 기존 Go CRI/creator·root/deadline/grant/outbox/Credit/회계 경로는 유지한다.
운영 enrollment/member 공급·native-current/driver-FD·전체 owner 복구 및 actual GPU/P2/P3/RC는 남았다.

## v0.394 원래 creator scope stop 복구 지도 이력

[설계](../../design/runtime-gpu-host-stop-v0394.md)/[검증](../../evidence/runtime-gpu-host-stop-v0394-2026-10-07.json).

`runtime_gpu_host_stop.py`는 원래 S1 Known creator의 외부 actor 종료/내구 결과와 private module CLI다.
`runtime_gpu_host_plan.py`는 v1 정확한 복원과 새 TERM-only v2/parent 밖 recovery actor를 분리한다.
`systemd_private_manager.py`는 같은 original stream에서 recovery-only StopUnit/Subscribe/닫힌 scope 읽기만 허용한다.
`systemd_host_jobs.py`는 bounded C callback·uoss JobRemoved·same accepted job/result/current 검증이다.
`nri_s1_install_journal.py`는 같은 S1의 HostCreatorStopIntent/Job/Result CAS·immutable hash chain을 재사용한다.
`runtime_gpu_host_install.py`는 stop marker 뒤 기존 host admission을 거절한다. 독립 native/member fence는 아니다.
`test_runtime_gpu_host_stop.py`35건과 `test_systemd_host_jobs.py`20건이 유실/경쟁/재열기/유효 세대/정책/신호를 검증한다.
새 회계기/키/DB/console은 없으며 actual PID1/GPU stop 양성으로 해석하지 않는다. 다음은 운영 provider·기존
Owned parent/root/app 복구→actual GPU 전체 반환/중앙 정산→동일 P2/P3/RC다.

## v0.393 원래 host·creator·daemon 조립 지도 이력

[설계](../../design/runtime-gpu-host-runtime-v0393.md)/[검증](../../evidence/runtime-gpu-host-runtime-v0393-2026-10-07.json).
`runtime_gpu_host_runtime.py`는 기존 host installer→원래 creator pidfd→original child→동일
creator owner와 기존 root installer/issuer를 조립한다. 동일 session 참조를 metadata worker에 전달한다.
`python -m ... --inspect/--serve PRIVATE_FILE`은 닫힌 운영자 입력의 read-only 조회/metadata
supervisor다. 새 console entrypoint/회계기/CRI admission/provider를 만들지 않는다.
`runtime_gpu_host_daemon.py`는 pre-CID daemon 요청/동일 original identity/불변 lifecycle/Unknown 계약이다.
`nri_s1_install_journal.py`는 같은 S1 SQLite의 daemon Intent/Known/StopIntent/Exited CAS·history다.
`test_runtime_gpu_host_runtime.py`21건은 실제 local ELF/child/pidfd/S1와 명시적 TEST root/PID1/배치,
TEST GPU 연결 포트를 사용한다. GPU/kernel/issuer actual 수용으로 해석하지 않는다.
실패/경쟁/metadata 재참조/readonly 재열기/요청 pin 변조·GPU claim/installer slot의 stop 거절을 검증한다.
다음은 전체 owner/host 수명 복구·운영 CRI/native-current/member 공급과 실제 GPU→중앙 정산/P2/P3다.

## v0.392 CID 전 원래 host 설치 지도

[설계](../../design/runtime-gpu-host-install-v0392.md)/[검증](../../evidence/runtime-gpu-host-install-v0392-2026-10-07.json).
`runtime_gpu_host_plan.py`는 target/CID 없는 기존 S1 scope/attempt/manifest·원래 SELF/PID1
계획, generated slice/scope 이름·닫힌 속성·원래 response 계약이다.
`nri_s1_install_journal.py`는 같은 SQLite/hash chain의 HostIntent/HostKnown/CAS·Unknown·
exact replay와 host 수명을 무시하는 Kube-only rollback 거절을 담당한다. 새 DB/키는 없다.
`systemd_private_manager.py`는 기존 DeadlinePlan의 read-only를 유지하며 host plan 전용
trusted 생성과 closed readback/원래 socket·peer·view 재검사를 제공한다. job decoder는
기존 typed GetUnit의 허용 경로를 넓히지 않는다.
`runtime_gpu_host_install.py`는 새 single-threaded/childless SELF의 효과 전 intent·배치 후
Known·같은 owner metadata 복구·원래 creator KernelProcessHandle 전달이다. CPU/GPU 권위는 없다.
`test_runtime_gpu_host_install.py`의35건과 기존 S1/parent/kernel/issuer·CPU 복구 회귀를 검증한다.
기존 CPU current TEST fixture에는 `host=False`를 명시하며 production guards는 낮추지 않는다.
공식 startup→creator/daemon→root installer/issuer 조립·전체 owner 소실/host unit 정리와 actual
GPU 수용은 남았다. 기존 source/head/ACK/중앙 usage/release·원장·Credit을 계속 재사용한다.

## v0.380 제품 client10 회귀 지도 / 제품 v0.379 유지

[설계](../../design/runtime-product-client-budget-v0380.md)/[검증](../../evidence/runtime-product-client-budget-v0380-2026-10-06.json).
새 `test_runtime_cri_production_budget.py`2건은 기존 supply의 원래 Go child와 source/factory
검사를 재사용하되 TEST raw60 대신 실제 `CRIClient`/설치 receipt/IO10을 사용한다. 정확한 module
hash와 child의 TimeoutError 유무를 검사하고 원래 record/inode/Finish/node/journal0을 유지한다.
로컬 거절 경로만 검증하며 actual positive native/GPU 수용이 아니다. 제품/native/회계 변경0이다.
wheel-only 검증에서는 byte가 동일한 이전 v379 제품을 재사용·새 설치물로 표시하지 않는다.

## v0.379 fresh 전체 실행파일 해시 지도

[설계](../../design/runtime-executable-digest-v0379.md)/[검증](../../evidence/runtime-executable-digest-v0379-2026-10-06.json).
`scoped_runc._validated_file`은 기존 전후 identity/소유자/권한/link/완전 seal 계약을 공유한다.
`executable_sha256`은64KiB chunk로 매번 전체 bytes를 해시하며 `runtime_cri_peer._inspect`만
이를 사용한다. 기본 `file_bytes` data/flag 계약·boot/ticks/pidfd/namespace·중앙 경로는 유지한다.
`test_runtime_executable_digest.py`53건은 chunk/짧은 read·실패/변경/32경쟁·완전 seal·실제 self
kernel과 memory를 검증한다. 새 권위/회계/해시 cache·native/SQL/lock 변경 없음이다.
실제 CRI10/Control5/metadata60 전체 지연·과거 Finish/Publish 원인은 다음 P1-O3에 남는다.

## v0.378 control ACK와 완료 관측 지도

[설계](../../design/runtime-control-observation-v0378.md)/[검증](../../evidence/runtime-control-observation-v0378-2026-10-06.json).
`runtime_cri_control.PreCreateControl._reply`의 send만 기존5초 이하로 제한하고 finally에 동일
receive timeout을 복원한다. 현재성/lease/native/회계 경로는 변경하지 않는다.
`test_runtime_cri_control_reply_budget.py`13건은 세 ACK·idle/짧은/nonblocking·kernel backpressure다.
`test_runtime_daemon_supply.py`의 완료 관측 한계만 기존 TEST client60초에 맞췄다. 제품 IO10은
유지하며 실제 부하 적합성은 남는다. baseline4 실패/9 통과·개발/설치13 통과·최종 관련257
수집/실행/통과·실패/오류/skip0다. 전체9,799는 수집만·native62/SQL/lock/원본/동결/역사 원문은 보존한다.

## v0.377 metadata ACK 전송 한계 지도

[설계](../../design/runtime-daemon-reply-budget-v0377.md)/[검증](../../evidence/runtime-daemon-reply-budget-v0377-2026-10-06.json).
`runtime_daemon_supply.OriginalDaemonOwner.handle`은 각 reply send 직전에만 기존5초 timeout을
복원한다. 성공 reply 뒤 idle receive=None·원래 held peer/member/current/lease/sequence는 유지한다.
Prepare/Finish 소비·불변 원문 보존 뒤 IO 유실을 기존 unavailable로 처리하며 재접속·replay/
native 취소·중앙 예약/Credit/호출 slot 해제 없음이다. Go metadata60/native control5는 보존한다.
새 `test_runtime_daemon_reply_budget.py`3건은 idle5.2초/Current·Finish reply bounds·kernel queue
backpressure의 실제 timeout·동일 원래 peer/리스너/member 재시작 거절/원문·claim 보존을 검증한다.
baseline3건은 실패·보정 초기3건과 설치 wheel-only3건은 통과했다. 이전 Finish/Publish 원인 해결이나
actual Source/LWS/GPU 수용으로 해석하지 않는다. 새 diagnostic protocol/상태 권위는 없다.
`test_runtime_cri_control_diagnostic.py`는 미수집 세션의 KeyError로 먼저 발생한 assertion을
가리지 않으며 세 Finish 주입 경로의 순수3건이 원래 assertion 객체 전달을 검증한다.

## v0.375 daemon CNI 실행 envelope 지도

[설계](../../design/runtime-daemon-cni-privilege-v0375.md)/[검증](../../evidence/runtime-daemon-cni-privilege-v0375-2026-10-06.json).
`runtime_daemon_process.OriginalDaemonProcess`의 `execution_profile`은 기본 metadata-only와
명시 rootful-cni-v1만 허용한다. creator root/thread E/P/B·private config 경로를 생성 전 검사하고,
고정 bootstrap에서 B=3cap/E/P=3cap/I/A0/NNP1 뒤 exec한다. current는 same held child를 검사한다.
부모 cap/namespace·기존 native/중앙 회계·owned stop 분리는 유지한다. 새 권위/프로토콜 없음이다.
`tests/fixtures/original_daemon_process.c`의 선택 TEST fork/exec/새 netns probe와 새
`test_runtime_daemon_cni_profile.py`32건이 bounds/실패/32경쟁/원래 정리를 검증한다.
최종 관련346/346이며 실제 source/member/native/CNI plugin 수용으로 해석하지 않는다.

## v0.374 타입·TEST 종료·관측 보정 지도

[설계](../../design/runtime-regression-corrections-v0374.md)/[검증](../../evidence/runtime-regression-corrections-v0374-2026-10-06.json).
제품 `systemd_deadline.DeadlinePlan`은 exact-type 거절 뒤 명시 union narrowing을 사용한다.
record/hash/deep detach/diagnostic 제약 유지·새 순수 target-detach3시험이다.
`test_runtime_sandbox_launch`는 inner executor drain 전 원래 TEST metadata Finish를 실행하고
begin/publish assertion unwind2를 추가한다. 기존 source bytes/inode/claim/journal은 보존한다.
`test_runtime_cri_origin.line`/`test_runtime_cri_control.command`의 TEST 관측 옵션만 Finish 유실
75/80초로 사용하며 metadata60/native5·Go 명령은 유지한다. `test_nri_s1_archive_surface`는
package-relative 닫힌7 import를 대조한다. scanner/CVE gate 완화나 새로운 회계/권위 없음이다.
최종 관련331/331·제품 mypy515 통과이며 최초 병렬 Publish 거절 원인은 별도로 남는다.

## v0.373 정적 진단과 기존 IO 전 검사 지도

[설계](../../design/runtime-regression-preflight-v0373.md)/[검증](../../evidence/runtime-regression-preflight-v0373-2026-10-06.json).
`systemd_deadline.DeadlinePlan`의 union replace가 전체 제품 mypy515에서 오류1을 낸다.
기존 exact-type/diagnostic 거절은 유지하고 원래 전수 terminal 뒤 최소 narrowing을 적용한다.
`runtime_sandbox_rpc.run→lease.rpc→preparation.before_store`는 이미 channel IO 전 중앙/Pod-LWS를
검사한다. Go podsandbox producer가 CNI 뒤라는 이유로 중복 권한 protocol을 추가하지 않는다.
`runtime_daemon_process` Cap0/NNP1과 실제 CNI 실행 privilege 연결은 구분한다. 제품/TEST 변경0다.

## v0.372 현재 Credit·복구 거절 회귀 지도

[설계](../../design/runtime-current-admission-audit-v0372.md)/[검증](../../evidence/runtime-current-admission-audit-v0372-2026-10-06.json).
`credit_execution.prepare→mode/uncertain`의 기존 가격 DML 전 거절을 실제 READ ONLY 설치에서
대조했다. `serving_reservations.reserve→reserve_resources`와 기존 중앙 회계는 변경하지 않는다.
`RecoveryService.mutate→require_batch`는 사용자 LWS의 일반 batch 복구를 거절한다. 사용자 LWS의
정산은 기존 serving source/candidate/challenge/attest/decide다. 제품 source 변경0이다.
`tests/test_user_serving_unknown_admission.py`4시험을 그대로 보존한다. 별도
`tests/test_user_serving_unknown_recovery_audit.py`4시험이32경쟁/서비스 재생성·READ ONLY guard·
worker 재생성·batch 복구 거절과 전체 hold/reservation/quota 불변을 보강한다. 최종 집중8/8이다.

## v0.371 원래 daemon 단발 기동 지도

[설계](../../design/runtime-original-daemon-process-v0371.md)/[검증](../../evidence/runtime-original-daemon-process-v0371-2026-10-06.json).
`packages/agent/src/gpu_platform_agent/runtime_daemon_process.py`가 기존 creator fd/독립 승인 ELF·
config/같은 prefix pin을 단발 bootstrap/Cap0/NNP1/held child로 연결한다. 새 interpreter를 쓰고
FD 확보 handshake·original thread view·고정 env·same owned stop/terminal close를 유지한다.
`runtime_cri_peer.py`의 kernel exe 읽기만 `scoped_runc.file_bytes`의 완전 sealed memfd 지원을
명시 사용한다. 일반 input nlink1·서명/중앙/회계 유지다. `tests/test_runtime_daemon_process.py`의
41시험과 TEST C ELF를 포함해 관련573/573이며 local v5 Version을 actual CPU/GPU로 올리지 않는다.

## v0.370 original metadata 시간 예산 지도

[설계](../../design/runtime-original-metadata-budget-v0370.md)/[검증](../../evidence/runtime-original-metadata-budget-v0370-2026-10-06.json).
native `crihook/message.go`의 `originalMetadataDeadline`을 `ExchangeOriginal`에만 적용했다.
기존 control/launch `setControlDeadline`5초는 byte-identical이다. 새 `message_test.go`6상위/
4하위는 caller deadline/취소·5.1초 metadata·expiry/철회/IO 전 거절이다. Go manifests/다른 기준
native60·Python/source/current/서명/Owned/회계 유지다. 실제 node/CPU/GPU 수용은 아니다.

## v0.369 original CPU CRI caller 지도

[설계](../../design/runtime-original-sandbox-rpc-v0369.md)/[검증](../../evidence/runtime-original-sandbox-rpc-v0369-2026-10-06.json).
`runtime_sandbox_rpc.OriginalSandboxRPC`는 same service/구체 lease·before_store·원래 source receipt의
단발 caller다. `DaemonGRPCSocketPin`은 metadata만이며 peer proof가 아니다. `runtime_cri_wire`는
private descriptor pool/closed request-response·pinned `proto/cri/api.proto`/`api.pb`를 쓴다.
`scripts/runtime_cri_proto.py --check`로 원문/descriptor를 검증한다. grpcio/protobuf 기존 의존성·
중앙 회계/native61/서명/Owned는 그대로다. 새 `test_runtime_sandbox_rpc.py`26+wire29·관련484/484,
실제 v5 설치/RunPodSandbox/native/OS/CPU/GPU 수용은 아니다. 다음 실제 caller 조립/부하/복구다.

## v0.368 실제 native access — 제품 변경 없음

[설계](../../design/runtime-native-access-live-v0368.md)/[검증](../../evidence/runtime-native-access-live-v0368-2026-10-06.json).
기존 `OriginalCgroupView`/`OriginalSandboxInstaller.capture_original`/`admission_access`를 exact
공식 wheel 두 module로 실제 검증했다. 기존 current/scoped-runc/systemd-manager/kernel-peer4는
wheel SHA와 같았다. 제품/TEST·source/current/중앙 회계 변경0·이번 localpytest0·이전429/429 유지다.
native access는 service의 필수 기술 입력일 뿐 source/native/OS/allocation/fence grant가 아니다.

## v0.367 원래 store 전 graph 지도

[설계](../../design/runtime-prestore-member-graph-v0367.md)/[검증](../../evidence/runtime-prestore-member-graph-v0367-2026-10-06.json).
`runtime_member_graph._member_graph`는 기존 accepted 기준 그대로다. `before_store`는 pristine
SandboxMemberTarget/Pending 조회이며 receipt/CID를 만들지 않는다. `runtime_sandbox_member` 새
method가 same lease/mutex·중앙 전후검사/lost를 묶고 `runtime_sandbox_cni.bind`가 FD 결합 전에
호출한다. 기존 Owned methods/CNI 후검사·source/native/OS/중앙 경로 유지다. 신규 TEST17+CNI3·
관련429/429이며 실제 runtime 설치/권위 수용은 아니다.

## v0.366 동일 creator/source lease 지도

[설계](../../design/runtime-creator-source-lease-v0366.md)/[검증](../../evidence/runtime-creator-source-lease-v0366-2026-10-06.json).
`runtime_creator_lease.OriginalDaemonCreator`가 borrowed original kernel handles/NodeScope를 고정하고
`OriginalSandboxCreationLease`는 동일 member의 callable metadata/current와 `.rpc` 직렬화를 분리한다.
`OriginalSandboxService.__init__`는 이 구체 타입이면 첫 bind 전 held object/member를 검사한다.
기존 source/member/current/signed Owned/회계 경로는 그대로다. 신규 TEST19·관련354/354이며 actual
launcher/LWS 자동 설치는 아니다. trusted installer는 명시 v5 입구와 모든 admission RPC 연결이 필요하다.

## v0.365 원래 creator daemon 입구 지도

[설계](../../design/runtime-original-creator-v0365.md)/[검증](../../evidence/runtime-original-creator-v0365-2026-10-06.json).
`native/creatorport/custody_linux.go`의 inherited pidfd→SO_PEERCRED/동일 SO_PEERPIDFD→transport/
handler current와 own FD Close/Clone을 `build_runtime_daemon_overlay.transform_creator_server`의
exact original server hook에 연결했다. 명시 `--original-creator-custody`+기존 sandbox producer만 v5다.
새 Go TEST12(1 helper entry)/Python TEST9·기존 전체 native/overlay/release를 검증했다.
실제 Version ingress 수용이며 original Python service creation lease/native/OS/중앙 연결은 다음이다.

## v0.364 최초 source 생성 전 접근 검사 지도

[설계](../../design/runtime-installer-admission-access-v0364.md)/[검증](../../evidence/runtime-installer-admission-access-v0364-2026-10-06.json).
`runtime_sandbox_installation.OriginalSandboxInstaller.admission_access`는 기존 native mask/KernelProcessHandle/
thread view/sealed_binary/Root directory pin을 전후 읽는다. `OriginalSandboxService.__init__`의 same
creator lease 안, 첫 `_listen` 전 한 곳에 연결했다. current/start/stop/close·Owned 복구는 변경하지 않았다.
`test_runtime_installer_admission_access.py`16의 실패/drift/중단/32경쟁·FD, 기존 service 신규2의
early reject/권한 유실 뒤 worker restart/close 보존을 검증한다. 실제 native/source 권위가 아니다.

## v0.363 실제 원래 입력 연결 지도

[설계](../../design/runtime-original-view-live-v0363.md)/[검증](../../evidence/runtime-original-view-live-v0363-2026-10-06.json).
제품/TEST 변경0. exact 공식 wheel의 `runtime_cgroup_view` → 실제 cgroup-only entry/current →
`OriginalSandboxInstaller.capture_original` → 원래 PID1/controller 입력·Root0700 private root/state →
기존 pair Cap0 daemon/private socket Version·peerpidfd77 → original child held-pidfd 종료 →
원래 thread view 복원/2FD close를 검증했다. 최신 두 module은 node 메모리 실행이며 설치 payload는
9b8e9c8 그대로다. 아직 source owner/creator/native/OS/signed service 권위를 조립한 것은 아니다.

## v0.362 이력 기존 installer의 원래 kernel capture 연결

[설계](../../design/runtime-sandbox-kernel-capture-v0362.md)/[검증](../../evidence/runtime-sandbox-kernel-capture-v0362-2026-10-06.json).
`runtime_sandbox_installation.OriginalSandboxInstaller.capture_original` → entered exact
`OriginalCgroupView.current` → PID1/controller `ShimIdentity.inspect_kernel` 전후 → 기존
`PrivateManagerPolicy`/같은 installer 구성이다. namespace 자동 진입/OS 요청/native grant는 없다.
기존 factory `current_reader`에 사용하며 service/worker 종료 뒤 view 복원 계약을 유지한다.
`tests/test_runtime_original_installer_capture.py`16은 명시적 TEST kernel/Root/view와 disposable FD다.
기존 `test_runtime_sandbox_kernel_capture.py`14는 다른 OS journal custody 시험이며 byte 그대로 보존한다.

## v0.361 원래 cgroup view 입력 지도

[설계](../../design/runtime-cgroup-view-v0361.md)/[검증](../../evidence/runtime-cgroup-view-v0361-2026-10-06.json).
`packages/agent/src/gpu_platform_agent/runtime_cgroup_view.py`: `OriginalCgroupViewPolicy` 독립 승인
boot/PID1 ELF SHA/kernel namespace → Root/original PID-user·고정 proc held FD/type ioctl → 필요할 때만
SYS_ADMIN/cgroup-only setns → 같은 PID/TID/current → 원래 held FD 복원/owned FD close다. syscall 직후
중단 예외도 복원한다. 기존 `ShimIdentity`/creator lease/native/OS/signed first/restore는 그대로다.
새 module은 service에 자동 연결하지 않는다. `tests/test_runtime_cgroup_view.py`33은 disposable
FD/명시적 TEST kernel·Root·type·namespace doubles로 거절/경쟁/복원/closed·fork/thread를 검사한다.
actual same-view read는 exact wheel bytes를 기존 node Python에 메모리 로딩한 것이며 node upgrade나
실제 cross-view 진입이 아니다. default authority/key/journal/중앙 회계 변경0이다.

## v0.360 실제 node 설치·OS peer 읽기 지도

[설계](../../design/runtime-pilot-node-install-v0360.md)/[검증](../../evidence/runtime-pilot-node-install-v0360-2026-10-06.json).
제품/TEST 변경 없이 기존 `install_runtime_pilot_inputs.py`/packaged probes/immutable capsule을 실제 node에
사용했다. 기존 `ShimIdentity.inspect_kernel` → `PrivateManagerPolicy`/held-FD `_library` → 원래 PID1
SOCK_STREAM SO_PEERCRED/77 → `KernelProcessHandle` 현재성 읽기다. source/key/journal/DeadlinePlan/
positive current/default authority를 만들지 않는다. local helper driver는 OS 호환성 검증 수단이지 P2
공식 사용자 여정이나 node daemon/native 실행 권한이 아니다. 실제 node installation prefix는 보존 중이다.

## v0.359 실제 offline 설치 bootstrap 지도

[설계](../../design/runtime-pilot-install-v0359.md)/[검증](../../evidence/runtime-pilot-install-v0359-2026-10-06.json).
`scripts/install_runtime_pilot_inputs.py` stdlib CLI → strict45regular/hash/layout/nofollow FD → 새 고정
Root/private prefix O_EXCL/fsync → same capsule uv·hash-pinned31deps/7wheel → fresh wheel-only
`gpu_platform.entrypoints.release_install_probe` → console27/583payload/기존 원래 image 전체 검증이다.
개발 `verify_release_install.py`는 기존 probes를 re-export하며 AST/상수는 동일하다. 신규 TEST33은
파일/부분/실패/경쟁/재시작·exact isolated probe와 private tempfile을 검사하며 native 권위가 아니다.
installer는 source/key/journal/daemon/native/accounting을 만들지 않는다. private actual driver의
restricted Pod 설치·원래 daemon exit1·후속 Pod-local16Mi emptyDir의 실제 paired serve/Version RPC/
원래 pidfd child exit0은 제품 생성/fence/LWS 정산 수용과 구분한다.

## v0.358 offline runtime 설치 입력 지도

[설계](../../design/runtime-pilot-inputs-v0358.md)/[검증](../../evidence/runtime-pilot-inputs-v0358-2026-10-06.json).
`scripts/prepare_runtime_pilot_inputs.py` → 기존 `_runtime_payload`/`_dependency_wheel_manifest`/
`SandboxImageApproval` → nofollow regular pinned FD/hash/복사 전후 재검사 → 기존 private /tmp output/
O_EXCL/fsync → immutable manifest/USTAR다. `tests/test_runtime_pilot_inputs.py`24는 byte/CAS/실패/
경쟁/재시작을 검사한다. opaque TEST binary/wheel은 native 실행/권위가 아니다. 기존 runtime private
`opened()`/dep 조건·중앙 회계/Unknown은 변경하지 않았다. direct/module CLI help2도 PYTHONPATH 없이
검사한다. 실제 설치/sole creator/CNI/OS 연결은 남는다.

## v0.357 원래 sandbox 숫자 사용자 지도

[설계](../../design/runtime-sandbox-user-v0357.md)/[검증](../../evidence/runtime-sandbox-user-v0357-2026-10-06.json).
`runtime_sandbox_user.SandboxUserPolicy` → 같은 `SandboxOCIApproval`/source/enrollment optional closed5
metadata → `ociproducer/original_user.go`와 original SandboxStore의 Config/current → 기존 launch/
capture/prepare/`SandboxSpec` → guard/journal/bootstrap/Known 복구다. 새 숫자 정책은 signed policy SHA에
포함하고 legacy None은 wire/Spec/record에서 생략한다. `original_network.go`는 같은 원래 record/hash를
전후 재검사한다. TEST original store/kernel/native/OS 양성은 실제 권한이 아니다. actual helper/Pod
읽기·offline compilation·실제 installed full CPU/GPU 수용을 구분한다.

## v0.356 이력 — 원래 이미지 신원 결합 지도

[설계](../../design/runtime-sandbox-image-v0356.md)/[검증](../../evidence/runtime-sandbox-image-v0356-2026-10-06.json).
기존 `runtime_image._archive_tree/archive_config` → `runtime_sandbox_image.SandboxImageApproval` →
`SandboxOCIApproval.bind_original_image/declared` → 같은 source/enrollment optional closed4 metadata →
`ociproducer/original_image.go` → optional 실제 CRI caller의 `containerdImage.Target()`/`image.ID`다.
기존 archive_tree3tuple·legacy identity/Spec·post-mount image/rootfs/current 검증과 중앙 회계를 유지한다.
신규 Python19·Go 상위1(9하위) 및 TEST store/kernel 권한 양성은 실제 grant/설치 수용이 아니다.
다음 user 정책은 `runtime_sandbox_execution`/OCI renderer/원래 CRI user와 독립 승인 연결을 함께 검사한다.

## v0.355 이력 — 원래 CNI 결합 지도

[설계](../../design/runtime-sandbox-cni-v0355.md)/[검증](../../evidence/runtime-sandbox-cni-v0355-2026-10-06.json).
`runtime_sandbox_cni.OriginalSandboxCNI` → `SandboxOCIApproval.bind_original_network/network_path` →
같은 `OriginalSandboxSourcePlan`/enrollment optional closed metadata → original caller의 실제 SandboxStore
→ native `ociproducer/original_network.go`의 pre/post current → 기존 exact Spec/capture/launch다.
신규 Python20·native2 상위 함수와 TEST-only store/kernel type double은 실제 권한이 아니다.

## v0.354 실제 CRI producer 지도

[설계](../../design/runtime-sandbox-cri-producer-v0354.md)/[검증](../../evidence/runtime-sandbox-cri-producer-v0354-2026-10-06.json).
`runtime_daemon_enrollment.client_record`의 명시 CPU v2 → native installed record/current reference →
`ociproducer.FetchInstalledOriginalSandboxSpec`의 원래 image/CNI 대조 → optional 공식 CRI v4 overlay다.
`scripts/runtime-daemon/sandbox_producer.go.tmpl`와 고정 original controller/outer run의 호출·보존을
검사한다. 기존 builder default v3와 원래 Go manifests를 유지하고 full CRI 의존성 view만 별도 파생한다.
Python 신규16·Go 신규 상위4 및 원래 helper의 별도 실제 negative 호출은 실제 양성 권한이 아니다.


## v0.353 원래 OCI 전달 지도

[설계](../../design/runtime-sandbox-oci-transport-v0353.md)/[검증](../../evidence/runtime-sandbox-oci-transport-v0353-2026-10-06.json).
`runtime_daemon_enrollment.handle`의 닫힌 original-oci 분기와 `runtime_sandbox_source`의 동일 CID/
producer/current 소비를 `runtime_sandbox_service`의 명시 정책에 연결했다. native `ociproducer/transport.go`
는 existing installed pinned connection → exact reply → 기존 standard NewContainerOpts다. 신규 Python12와
Go reply 시험1(16하위), 별도 TEST driver는 실제 peer/packet을 검사하되 store/권한 양성은 TEST다.
실제 upstream CRI 호출/build overlay 연결은 다음 작업이며 원래 native47/manifest는 변경하지 않았다.

## v0.352 원래 OCI producer

[설계](../../design/runtime-sandbox-original-oci-v0352.md)/[검증](../../evidence/runtime-sandbox-original-oci-v0352-2026-10-06.json).
`runtime_sandbox_oci.original/resolve`가 같은 renderer를 공유한다. `runtime_sandbox_execution`의
새 target naming·`runtime_sandbox_inputs`/`launch` 전달·`systemd_deadline` 이름은 legacy default를
보존한다. native `ociproducer/sandbox.go`는 표준 original NewContainerOpts이며 TEST/build manifests도
그 별도 package에 둔다. 새 Python TEST23·Go 새 함수4는 권한 양성이 아니라 생성/이력 계약을 검사한다.

제품·build manifest8 고정·관련15파일 **598 수집/598 실행/598 통과**·실패/오류/건너뜀0이다.
신규 Python23은 한 번만 포함한다. 원래94/124와 같은 제품 closure의204/124/52 terminal을 대조했다.
마지막 TEST2만 종료 뒤 보정했고 무관한14 TEST는 byte 동일하다. Go native 전체 offline race는
상위73/73 통과(하위 포함408 통과·Python 합계에 미합산)다. 전체377파일 **9,371 수집만**이며
전체 RC는 미실행이다. 초기 dependency/TEST 누락/native/service 거절·중복 시험은 보존/최종 합계 제외다.
service 병렬 거절 원인은 미확정·단독 통과를 actual 부하 수용으로 바꾸지 않는다.
Ruff/format6·mypy5·fresh offline7wheel/31dependency/27console/wheel-only579payload·보호63/11/45/
원래 native43·history를 확인했다. actual cluster/host/GPU/managed DB 효과0·보존35DB 기동/migrate0다.

## v0.351 사전 OCI 정책·원래 CID 뒤 해시

[설계](../../design/runtime-sandbox-oci-approval-v0351.md)/[검증](../../evidence/runtime-sandbox-oci-approval-v0351-2026-10-06.json).
새 `runtime_sandbox_oci.SandboxOCIApproval`은 no-CID explicit 정책을 immutable로 보존한다.
`OriginalSandboxLaunchInputs`는 legacy SHA 또는 이 typed 정책만 받아 source Publish의 같은 original
receipt/current lease로 resolve한 **한 SHA**를 기존 installer와 capture에 전달한다. `sandbox_program`은
렌더링/기존 실행 validation의 명령/env·절대 cwd 조건을 공유한다. 원래 OCI file/native/회계를 쓰지 않는다.
신규33건과 실제 API Pod CRI 구조 read를 구분한다. normal CRI producer/OS cgroup·full CPU/GPU는 남는다.

고정 source4·관련12파일/4shard **457 수집/457 실행/457 통과**·실패/오류/건너뜀0·원래71/75/187/
124 모두 terminal exit0다. 전체376파일 **9,348 수집만**이며 전체 RC 회귀는 실행하지 않았다.
신규33은 포함하고 초기26/19/TEST7·집중33은 중복 합계 제외다. Ruff/format4·mypy3·fresh offline7wheel/
31dependency/27console·wheel-only579payload/typed 계약·보호63/11/45/native43/history를 확인했다.
같은 fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0·보존35DB 기동/
migrate0다. actual full CPU/native/OS/GPU/전체 RC는 미수용이다.


## v0.350 실제 pilot 제품 이미지 갱신

[설계](../../design/release-runtime-candidate-v0350.md)/[검증](../../evidence/release-runtime-candidate-v0350-2026-10-06.json).
`scripts/update_release_pilot_runtime.py`의 strict reviewed allowlist에 v0.350만 추가했고 기존 current auth/
whole4 spec/Secret CAS·archive/nonrelease 보존·response-loss 재개는 그대로다. 기존 시험 param10건을
추가해 accepted350·인접/개행 거절·foreign4번째 대상/권한 drift/응답 유실을 검사한다. Containerfile·
제품7package/native/lock은 변경하지 않았다. 커밋235b910의 offline wheel578payload가 actual API/w3
image350으로 설치됐다. private adapter는 공식 경로 호출/읽기 전용 확인뿐이며 설치 의존성이 아니다.

관련6파일/2shard **202 수집/202 실행/202 통과**·실패/오류/건너뜀0·원래 terminal exit0다.
전체375파일 **9,315 수집만**이며 전체 RC 회귀는 실행하지 않았다. static2/mypy1·offline7wheel/
31dependency/27console/578payload·보호63/11/45/native43/역사 raw·같은 fixture host 잔여0을 확인했다.
무관한 pytest 관측1/변경0·보존35DB 기동/migrate0다. 실제 fault 주입/CPU full first/GPU 수용과 다르다.


## v0.349 서명 CPU 소유권의 정리 전용 복원

[설계](../../design/runtime-sandbox-recovery-v0349.md)/[검증](../../evidence/runtime-sandbox-recovery-v0349-2026-10-06.json).
`runtime_member_graph.validate_store_receipt`는 기존 closed CPU/GPU store schema 검증을 공유한다.
`runtime_bootstrap.retain/load/recover_sandbox_preparation/restore`는 같은 signed 원문/기존 key와
`OriginalSandboxMemberPreparation._from_signed_owner`를 연결하며 NewAdmission은 거절한다.
`InstalledSandboxCurrent.recovery_controller`는 명시 승인 새 Root identity만 사용하고 원래 signed
descriptor를 보존한다. `RuntimeDispatchAuthority`는 모드/policy/원래 lease와 기존 독점 claim/CAS를
재검사한다. 새 `test_runtime_sandbox_recovery.py`33건은 실제 API/PG/서명/history/metadata child와
TEST Root/PID1/native/OS를 구분한다. 실제 CPU/GPU/P2/P3 및 cold OS 실패 복구 수용은 남는다.

## v0.348 원래 source/control 서비스 수명

[설계](../../design/runtime-sandbox-service-v0348.md)/[검증](../../evidence/runtime-sandbox-service-v0348-2026-10-06.json).
`runtime_sandbox_service.OriginalSandboxService`는 explicit handles/layout/CPU typed factory와 원래 listener4·
기존 `OriginalSandboxLaunchInputs`/source plan/enrollment owner를 연결한다. client record는 기존 schema다.
`SandboxServiceLayout`/`BundleParentPin`은 readonly bundle 부모0711과 private leaf 역할을 분리하며 기존
`DirectoryPin`은 바꾸지 않는다. 새 `test_runtime_sandbox_service.py`25건의 actual Go/kernel/metadata와 TEST
Root/central/native 양성을 구분한다. `test_runtime_daemon_supply.supply_setup`은 assertion 실패 때도 원래
TEST Finish를 보내 drain한다. 기존 first/restore/current/회계 경로와 실제 CPU/GPU/P2/P3 수용 경계는 유지한다.

## v0.347 원래 source 게시·CPU 설치 조립

[설계](../../design/runtime-sandbox-installation-v0347.md)/[검증](../../evidence/runtime-sandbox-installation-v0347-2026-10-06.json).
`runtime_sandbox_installation.OriginalSandboxInstaller`는 pre-CID 설치 입력을 post-Start accepted source/
held original Connect/bundle pin으로 concrete reader에 resolve한다. `runtime_sandbox_launch.prepare`가
같은 original scope/ExitStack·local factory copy/capture/control에 연결한다. `runtime_sandbox_inputs`는
typed 입력의 closed factory/remote/anchor/native pin을 대조하고 직접 callable capture를 거절한다.
`runtime_sandbox_current.bind/close_unbound`는 같은 lock으로 source 정리와 기존 manager custody 이전을
직렬화한다. 새 `test_runtime_sandbox_installation.py`23건의 actual kernel/Go/metadata와 TEST Root/native
양성을 구분한다. 기존 first/restore/중앙/OS/journal 경로와 실제 CPU/GPU/P2/P3 수용 경계는 유지한다.

## v0.346 원래 실행 worker view·같은 최초/서명 복구

[설계](../../design/runtime-original-worker-view-v0346.md)/[검증](../../evidence/runtime-original-worker-view-v0346-2026-10-06.json).
`runtime_sandbox_current.InstalledSandboxCurrent`의 명시 `original_shim`과 `original_view()`가 사전 설치 입력을
기존 authenticated caller/signed shim에 대조한다. `systemd_private_manager`는 같은 controller/worker와
original PID1 stream을 사용하며 승인 view 간 I/O 중 교체도 거절한다. `runtime_sandbox_provision`은 OS 연결
전에 대조하고 `runtime_bootstrap`은 같은 signed full shim에 선택적 `worker_sha256`을 결합한다. legacy
descriptor는 보존한다. `test_runtime_sandbox_current`/`test_systemd_private_manager`의 다른 view first/
restore/Owned·생략/교체·부재 응답/교체·동일 stream 시험을 actual pilot/native 권위로 올리지 않는다.
실제 source/control/sole creator 설치와 CPU/GPU/P2/P3 수용은 남아 있다.

## v0.344 설치된 CPU native current·same first/restore

[설계](../../design/runtime-sandbox-current-v0344.md)/[검증](../../evidence/runtime-sandbox-current-v0344-2026-10-06.json).
`agent/runtime_sandbox_current.py`의 mandatory `SandboxNativeInstallation`/`InstalledSandboxCurrent`가 실제
invoking thread/kernel/승인 native/root·original source와 CPU 독립 OS 조건을 판독한다. OS transport는 기존
`systemd_private_manager`를 사용하고 `runtime_sandbox_provision`은 caller auth 뒤 연결·claim 전 입력 대조·
State reader/중앙 AND 전에 bind한다. `runtime_bootstrap`은 동일 signed descriptor/복구 전후 일치를 요구한다.
`runtime_dispatch_journal`은 reader chain/원래 설치 신원과 자원 수명을 확인하고 기존 원장/회계를 유지한다.
`runtime_sandbox_inputs`는 기존 factory에 typed current를 연결하며 source/image pipeline을 다시 만들지 않는다.
`test_runtime_sandbox_current.py`에서 first/restore·철회/경쟁/응답 유실·Known/Owned와 실제 unprivileged 거절을
구분한다. Root/PID1/OS/native positive는 fixture다. 다음 actual CPU OS/원래 manager 전체 복구·client lifetime/
자연 Begin/Finish → actual GPU/LWS·같은 offline P2/P3·전체 RC는 미완료다.

## v0.343 원래 PID1 동일 연결 deadline 판독

[설계](../../design/systemd-private-manager-v0343.md)/[검증](../../evidence/systemd-private-manager-v0343-2026-10-06.json).
`agent/systemd_private_manager.py`의 `PrivateManagerPolicy`는 독립 승인한 원래 PID1/kernel 신원과
OS library pin을 모두 요구한다. `PrivateSystemdManager`는 고정 private stream의 peer-pidfd를 보유하고
같은 stream duplicate를 OS sd-bus에 넘긴다. `reader()`는 기존 exact `SystemdDeadlineReader`를 반환한다.
기존 `systemd_deadline_install`의 helper 읽기/NoSuchUnit·다른 Owned 읽기와 원래 pin을 유지하며
새 unit 변경/회계/key/원장·positive native current를 만들지 않는다. 실제 OS codec/FD와 TEST root/PID1/
unit 양성은 `test_systemd_private_manager.py`에서 분리한다. first/restore는 아직 자동 private producer가
아니며 다음 수정 위치는 기존 signed bootstrap/CPU first factory의 설치 descriptor 및 concrete native
permission/ownership/source reader·원래 State/kernel/OS 독립 집행 연결이다. fixture로 이를 대신하지 않는다.

## v0.330 원래 pause producer/source

[설계](../../design/runtime-pause-source-v0330.md)/[검증](../../evidence/runtime-pause-source-v0330-2026-10-05.json).
`native/daemonport/original_member.go`는 원래 store의 역할을 기존 app/pause reader에서 선택한다.
`local_linux.go`는 동일 pinned record/enrollment/sequence transport의 role/current를 고정한다.
`crihook/original_create.go`의 별도 CPU serializer role은 whole native wire를 바꾸거나 native 권한을 주지 않는다.
`task_manager_supply.go.tmpl`은 selector를 NewBundle 전에 사용하며 `build_runtime_daemon_overlay.py`는 v3
manifest와 같은 daemon/shim 쌍을 만든다. native role/32경쟁/kernel IPC·원래 TaskManager CPU/GPU fixture를 시험한다.
다음 수정 위치는 Python `runtime_daemon_supply`/`runtime_daemon_enrollment`/original installer의 독립 CPU
owner·Pod UID plan, original store image/config/OCI와 기존 `runtime_sandbox_execution`/dispatch native provider 연결이다.
현재 Python GPU-only recipient의 실패를 fake allocation이나 positive default로 우회하지 않는다.

## v0.329 pause CPU 실행·기존 native journal

[설계](../../design/runtime-sandbox-execution-v0329.md)/[검증](../../evidence/runtime-sandbox-execution-v0329-2026-10-05.json).
`agent/runtime_sandbox_execution.py`는 distinct immutable CPU target/current와 accepted receipt/approved image
config/exact OCI/CPU·memory/device deny policy를 같은 original preparation/lease에 연결한다. default grant는 없다.
`scoped_runtime_guard.py`는 CPU/GPU current type를 분리하고 기존 launch/Owned/Known/Unresolved 순서를 공유한다.
`runtime_dispatch_journal.py`는 같은 original preparation/receipt/installer lease를 pin하고 native 전 구간 보유한다.
CPU에는 allocation snapshot/device/unit 작업을 금지하며 기존 signed journal binding/스키마는 그대로다.
`scoped_runc.py`는 CPU policy를 custody에 넣고 기존 sealed ELF/고정 argv·FD/전후 OCI·image 검사를 재사용한다.
`test_runtime_sandbox_execution.py`는 실제 local ELF/image/journal 및 fixture central/native rights/Pod/TLS를
구분하여 loss/32경쟁/commit/reopen/Owned/expiry/변조를 시험한다. CPU profile과 upstream 기본 OCI 지원 차이,
actual pause daemon hook/transport/native provider/manager 전체 복구·GPU 수용 미완료를 보존한다.

## v0.328 allocation/CID-free pause 중앙 준비·원래 sandbox 신원

[설계](../../design/runtime-sandbox-member-v0328.md)/[검증](../../evidence/runtime-sandbox-member-v0328-2026-10-05.json).
`evidence/runtime_sandbox_preparation.py`는 기존 member read의 닫힌 allocation-free profile/reference/response다.
기존 `runtime_member_preparation.validate_member`의 원래 template/node/runtime/LWS 검사를 공유한다.
`server/application/runtime_permissions.py`/`transport/runtime_permissions.py`는 같은 중앙 operator/사용자/current/
예약/Credit 잠금과 불변 compiled 자료를 그대로 사용한다. 별도 endpoint/SQL/회계는 없다.
`agent/runtime_sandbox_member.py`는 immutable pre-CID target와 같은 lease/central/graph·한 receipt/실패 latch다.
`runtime_permission_reader.py`는 type 기반 같은 API·nonce/hash/time/current 전후 검사를 수행하고,
`runtime_member_graph.py`는 기존 GPU11/독립 pause9 receipt를 구분하여 같은 actual Pod/LWS owner를 확인한다.
`native/daemonport/sandbox_member.go`는 원래 pause container/sandbox store/Pod Config/int64/record hash reader다.
GPU Source/CompileOriginalCreate에 등록하지 않았으며 daemon pause hook/transport/native 실행 연결은 다음 필수다.
`test_runtime_sandbox_member.py`는 fresh PG/API/인증/권한 철회/stop/응답 유실/경쟁/latch/API 재시작,
`test_runtime_sandbox_member_graph.py`는 같은 graph 전체 failure/owner/I/O table와 typed target 실패,
`sandbox_member_test.go`는 원래 두 store/자기CID/변조·누락/32 concurrent read/int64 반올림 금지를 검증한다.
fixture central/current/native 결과를 실제 allocation/fence/정산 수용으로 올리지 않는다.

## v0.327 GPU 앱 CID-owned shim·같은 offline build pair

[설계](../../design/runtime-grouping-v0327.md)/[검증](../../evidence/runtime-grouping-v0327-2026-10-05.json).
`scripts/build_runtime_daemon_overlay.py`는 세 원래 source pin·daemon sandbox bootstrap 경로/전용 shim grouping
변환·v2 manifest와 공식 `--build-architecture` paired builder다. original manifests/cache를 바꾸지 않는다.
`scripts/runtime-daemon/task_manager_supply_test.go.tmpl`은 원래 startup/binary.Start/fixture subprocess/Task RPC에서
inherited Address/version/bootstrap를 GPU endpoint로 재사용하지 않는지 검사한다. 일반 runtime의 원래 경로도 대조한다.
`runtime_grouping_test.go.tmpl`은 original Linux manager helper의 label 우선순위/64 concurrent CID separation 시험이다.
`test_runtime_daemon_overlay.py`는 source 변조/부분 출력/같은 build view/실패 artifact 보존을 검사하고,
`test_runtime_daemon_enrollment.py`는 기존 같은 member에 fresh endpoint의 원래 Connect→first factory를 연결한다.
새 회계/권위/SQL/console이 없으며 실제 pause 권한·whole-manager 복구·GPU 수용은 다음 필수 작업이다.

## v0.326 원래 Pod UID 계획→실제 CID 등록

[설계](../../design/runtime-daemon-enrollment-v0326.md)/[검증](../../evidence/runtime-daemon-enrollment-v0326-2026-10-05.json).
`runtime_daemon_enrollment.py`는 필수 installer builder/원래 lease/handles의 closed pre-CID plan과 Pod UID owner다.
`runtime_allocation.intent_plan`은 CID가 없는 계획의 strict schema이며 권위가 아니다. `runtime_daemon_supply.py`는
원래 graph를 한 번 accept하고 정상 Begin의 정확한 receipt/current를 유지한다. `runtime_cri_launch_owner.py`는
기존 peer pin/CAS/fsync를 공유하며 기존 CID record schema/bytes를 보존한다.
`native/installed/record_linux.go`/`transport_linux.go`는 별도 closed Pod UID record·원래 kernel pins·exact leaf absence·
raw record SHA를 연결한다. `native/daemonport/local_linux.go`는 기존 CID record 부재 때만 rendezvous를 수행하고
I/O 전후 original store/ACK hash를 확인한 뒤 동일 normal source v3로 진행한다. stale record fallback은 없다.
`test_runtime_daemon_enrollment.py`의 신규28건과 `installed/enrollment_linux_test.go` top3/leaf16은
응답 유실/철회/closed schema/32경쟁/기존 stale CID/정책 변조/같은 plan worker 재시작/first factory를 검사한다.
운영 provider/installer·sandbox/app·whole-manager 복구는 아직 필수 미완료이며 incoming CID로 권위를 만들지 않는다.

## v0.325 원래 container store와 현재 member 신원 연결

[설계](../../design/runtime-member-identity-v0325.md)/[검증](../../evidence/runtime-member-identity-v0325-2026-10-05.json).
`native/daemonport/member.go`는 원래 store의 read-only receipt/fingerprint를 같은 context에 보존한다.
`local_linux.go`/`source.go`와 원래 TaskManager overlay는 필수 v3 Begin receipt·sandbox match·I/O 전후 current를
검사한다. `runtime_member_graph.py`는 typed 중앙 준비/TLS Pod/LWS identity/owner/rank/template 검증이다.
`runtime_daemon_supply.py`는 기존 member에 필수 graph를 연결한다. `runtime_cri_mount_inputs.py`와
`runtime_cri_peer.py`는 같은 graph를 post-mount 최초 factory/claim에 고정하고 기존 Owned 경로는 유지한다.
새 journal/key/positive provider/SQL/회계는 없다. 신규 `test_runtime_member_graph.py`, 기존 supply/mount-inputs와
native member/upstream fixture가 실패/경쟁/손실/교체·claim 전후 보존·Owned 404를 검사한다.
최종 전체 수집과 실제 통과는 증거에서 구분한다. 운영 enrollment·sandbox/app·전체 manager 복구와 실제 GPU는
다음 수용 대상이다. 완료한 graph/receipt·같은 승인은 반복하지 않는다.

## v0.324 생성 전 중앙 member 준비·source idle 분리

[설계](../../design/runtime-member-preparation-v0324.md)/[검증](../../evidence/runtime-member-preparation-v0324-2026-10-05.json).

- [runtime_member_preparation.py](../../../packages/evidence/src/gpu_platform_evidence/runtime_member_preparation.py): strict NewAdmission/create 계약·원래 LWS UID/rank template/digest·기존 false ceiling. Ready/CID 증거나 enrollment grant 아님.
- [runtime_permissions.py](../../../packages/server/src/gpu_platform/application/runtime_permissions.py), [transport](../../../packages/server/src/gpu_platform/transport/runtime_permissions.py), [private_headers.py](../../../packages/server/src/gpu_platform/transport/private_headers.py): 같은 중앙 actor/current/예약/Credit/locks의 read-only member API·원래 manifest/template 대조·성공/오류 no-store/no-cache. writes/회계기 없음.
- [runtime_permission_reader.py](../../../packages/agent/src/gpu_platform_agent/runtime_permission_reader.py), [runtime_member_preparation.py](../../../packages/agent/src/gpu_platform_agent/runtime_member_preparation.py): nonce/timeliness·I/O 전후 current·독립 target binding·immutable private 응답. 실제 Pod/CID 연계와 같은 lease는 원래 installer 책임.
- [runtime_cri_owner.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_owner.py), [runtime_daemon_supply.py](../../../packages/agent/src/gpu_platform_agent/runtime_daemon_supply.py): source만 idle transport/current 분리·held handles/record pins 유지·요청/publication full current·accepted Finish drain. 다른 owner default full 검사는 유지.
- [test_runtime_member_preparation.py](../../../tests/test_runtime_member_preparation.py), [test_runtime_daemon_supply.py](../../../tests/test_runtime_daemon_supply.py): 신규 API/reader27와 barrier idle/stop/철회/drain3. 정확한 기준 코드의 행동 실패2와 최종 회귀를 분리하며 실제 GPU/whole-manager 복구 증거가 아님.

다음 원래 container store CID/role/sandbox↔실제 현재 Pod owner UID/rank→같은 member installer·sandbox/app 분리·
전체 manager 수명/복구·RC 부하/지연 수용이다. 준비 read/idle 분리·동일 승인을 반복하지 않는다.

## v0.323 원래 ShimInstance receipt

[설계](../../design/runtime-daemon-endpoint-v0323.md)/[검증](../../evidence/runtime-daemon-endpoint-v0323-2026-10-05.json).

- [endpoint.go](../../../packages/agent/native/daemonport/endpoint.go): 실제 원래 ShimInstance의 정확한 scope/bundle/endpoint/version 전후 snapshot, metadata-only context. [local_linux.go](../../../packages/agent/native/daemonport/local_linux.go)는 필수 v2 original_endpoint를 전달한다.
- [runtime_daemon_endpoint.py](../../../packages/agent/src/gpu_platform_agent/runtime_daemon_endpoint.py): future bundle에 독립 정책 설치, same lease의 한 번-only receipt/원래 bootstrap raw·identity/socket ctime, 기존 ManagedShimEndpoint 사용·교체/재채택 거절. enrollment/권위/복구 설치기 아님.
- [runtime_daemon_supply.py](../../../packages/agent/src/gpu_platform_agent/runtime_daemon_supply.py): typed port를 same member/current/lease/capture/control/first factory에 연결한다. opaque callback fallback 없음.
- [build_runtime_daemon_overlay.py](../../../scripts/build_runtime_daemon_overlay.py), [task_manager_supply_test.go.tmpl](../../../scripts/runtime-daemon/task_manager_supply_test.go.tmpl): 실제 원래 Start의 shim 전달·upstream 연결의 receipt assertion. 다른 runtime/원래 manifests/cache 변경 없음.
- [test_runtime_daemon_endpoint.py](../../../tests/test_runtime_daemon_endpoint.py), [test_runtime_daemon_supply.py](../../../tests/test_runtime_daemon_supply.py), [local_linux_test.go](../../../packages/agent/native/daemonport/local_linux_test.go): 신규 Python29+driver cleanup1/native leaf18·교체/재작성/32경쟁/future bundle·I/O 후 변조/필수 receipt. 원래 권한/current/GPU는 fixture이며 중간 실패·최종을 분리한다.

다음 중앙 UID/CID 운영 enrollment·sandbox/app 분리·전체 manager/held handle/custody 수명·기존 복구 및 부하/지연 수용이다.

## v0.322 원래 daemon 공급 통신→같은 Python owner

[설계](../../design/runtime-daemon-bridge-v0322.md)/[검증](../../evidence/runtime-daemon-bridge-v0322-2026-10-05.json).

- [daemonport/local_linux.go](../../../packages/agent/native/daemonport/local_linux.go): 고정 root의 기존 pinned transport를 사용하는 실제 LocalSource/Session·strict 순서/digest/full options/compiler wire·lost latch·same CID/bundle·owned connection Finish. allocator/fence 아님.
- [installed/transport_linux.go](../../../packages/agent/native/installed/transport_linux.go), [crihook/message.go](../../../packages/agent/native/crihook/message.go): 기존 record/kernel peer/current/canonical/SCM fd 정리를 공유하는 bounded serialized metadata exchange. native effect 취소/reconnect 없음.
- [runtime_daemon_supply.py](../../../packages/agent/src/gpu_platform_agent/runtime_daemon_supply.py): installer-only 원래 member/daemon handle·current/lease/endpoint reader·central capture→same control/launch/first owner; 준비 가시성·metadata→creator lock order·Finish/drain/Unknown 보존. 운영 enrollment/full manager 복구는 미수용.
- [runtime_cri_launch_owner.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_launch_owner.py): 기존 transport record/immutable publication/CAS helper 공유. 기존 launch의 pre-use 검사 유지·새 journal/key/provider 없음.
- [build_runtime_daemon_overlay.py](../../../scripts/build_runtime_daemon_overlay.py), [task_manager_supply.go.tmpl](../../../scripts/runtime-daemon/task_manager_supply.go.tmpl): pinned plugin 초기화가 fixed-root LocalSource를 한 번 등록. 초기화는 member/listener/authority 생성 없음.
- [test_runtime_daemon_supply.py](../../../tests/test_runtime_daemon_supply.py), [local_linux_test.go](../../../packages/agent/native/daemonport/local_linux_test.go), [transport_linux_test.go](../../../packages/agent/native/installed/transport_linux_test.go): 신규 Python24/native leaf24·실제 local Go/Python/kernel IPC·중앙/OS/GPU fixture·root rename·loss/current/CAS32/owner 교체/두 barrier 경쟁을 구분.

다음 운영 member enrollment/receipt·sandbox/app grouping/권한·전체 original manager 수명/복구→allocation/Open/
scoped 설치→실제 GPU/LWS 정산/다중 노드→P2/P3·고정 전체 RC다. 완료한 protocol/capture/same-owner를 반복하지 않는다.

## v0.321 원래 daemon 공급 hook·불확실한 생성 자료 보존

[설계](../../design/runtime-daemon-supply-v0321.md)/[검증](../../evidence/runtime-daemon-supply-v0321-2026-10-05.json).

- [daemonport/source.go](../../../packages/agent/native/daemonport/source.go): 원래 Source/Session routing·독립 Options snapshot·same compiler/owner publication·current/alias 검사·한 시도/loss·source-owned metadata drain. 실제 allocator/권위/회계 아님.
- [build_runtime_daemon_overlay.py](../../../scripts/build_runtime_daemon_overlay.py): 정확한 pinned TaskManager의 생성 hook/cleanup 분리 변환·새 private overlay/별도 build view/manifest. 원래 cache/Go manifests/node 변경 없음.
- [task_manager_supply.go.tmpl](../../../scripts/runtime-daemon/task_manager_supply.go.tmpl): TaskManager별 한번-only source 설치·missing source before-bundle 거절·일반 runtime 유지.
- [source_test.go](../../../packages/agent/native/daemonport/source_test.go), [task_manager_supply_test.go.tmpl](../../../scripts/runtime-daemon/task_manager_supply_test.go.tmpl), [test_runtime_daemon_overlay.py](../../../tests/test_runtime_daemon_overlay.py): 신규 source leaf34/upstream bridge leaf9/Python12. 실제 upstream 메서드/Unix RPC와 명시적 source/mount/Taskservice fixture를 구분.
- [build.mod](../../../packages/agent/native/daemonport/build.mod)/[build.sum](../../../packages/agent/native/daemonport/build.sum): 기존 native manifests를 유지한 별도 고정 daemon build view. pinned split API/RPC와 같은 genproto parent commit.

다음은 운영 Source/Session↔같은 Python owner publication/중앙 program·sandbox/app/grouping·manager 수명 조립이다.
full ELF 빌드·local RPC 통과는 운영 provider/실제 GPU/정산/P2/P3 수용이 아니다.

## v0.320 이력 — 원래 mount 뒤 인증된 최초 실행 준비

[설계](../../design/runtime-cri-mount-inputs-v0320.md)/[검증](../../evidence/runtime-cri-mount-inputs-v0320-2026-10-05.json).

- [runtime_cri_mount_inputs.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_mount_inputs.py): 원래 중앙 program/archive/lease/current/bundle pin capture, future root 미검사, held sealed caller 인증 후 기존 program/image 준비, per-thread original mount view·I/O 현재성, warm/default/foreign 거절. mount/pull/extract/권위/회계 없음.
- [runtime_cri_control.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_control.py)와 [runtime_cri_precreate.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_precreate.py): 같은 원래 policy에 선택적 typed input_plan 전달; native 다른 thread 대기 중 lease 없음; 원래 owner/scheduler/drain 유지.
- [runtime_cri_peer.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_peer.py): 기존 첫 kernel caller 인증/started latch 후 materialize, 같은 handoff/factory/claim에 typed program/image만 공급, Owned 호출 재준비 없음.
- [test_runtime_cri_mount_inputs.py](../../../tests/test_runtime_cri_mount_inputs.py): 신규38, 원래 root arrival/central/archive/image/current/plan/namespace 손실·foreign/missing 입력·32경쟁·같은 Go/Python prepare-before-root/finish/replay. root rename/creator/current/중앙 program은 명시적 fixture.
- [test_runtime_cri_control.py](../../../tests/test_runtime_cri_control.py): 기존 installed fixture에 같은 input_plan 전달; 기존 시험 변경 없음.

다음 actual daemon supply port/원래 OCI·sandbox/app 구분·manager lifetime 조립 및 allocation/Open/offline scoped 설치다.
local 이미지/kernel/first factory/API/새 PG 통과를 실제 daemon/mount/GPU/정산/P2/P3 수용으로 올리지 않는다.

## v0.319 이력 — 중앙 원래 실행 내용·CRI 프로그램/이미지 준비

[설계](../../design/runtime-cri-inputs-v0319.md)/[검증](../../evidence/runtime-cri-inputs-v0319-2026-10-05.json).

- [runtime_program_preparation.py](../../../packages/evidence/src/gpu_platform_evidence/runtime_program_preparation.py): custody 전 intent-v2/create/NewAdmission의 closed 원래 draft 공급 계약·nonce/hash/time/ceiling false. 실제 권위·실행 grant 없음.
- [runtime_permissions.py](../../../packages/server/src/gpu_platform/application/runtime_permissions.py): 기존 actor/current user/project/policy/plan/reservation/Credit·row locks를 공유하는 read-only program 공급. 기존 custody/Owned 검사 유지.
- [transport/runtime_permissions.py](../../../packages/server/src/gpu_platform/transport/runtime_permissions.py): 운영자 전용 `POST /internal/v1/runtime-program:read`; [private_headers.py](../../../packages/server/src/gpu_platform/transport/private_headers.py)는 private argv/env의 성공·오류 응답 캐시를 막으며 body를 buffering하지 않음.
- [runtime_permission_reader.py](../../../packages/agent/src/gpu_platform_agent/runtime_permission_reader.py): 같은 고정 origin/operator transport·원래 current callback 전후·nonce/time/intent/options 대조로 기존 ServingProgram 공급. 기존 custody permission wire는 유지.
- [runtime_cri_inputs.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_inputs.py): 같은 원래 creator lease/current/bundle와 중앙 program/기존 ImageRootfs 조립·image/권한 I/O 전후 재검사·warm claim 재준비 거절. pull/extract/native/journal/권위/회계 생성 없음.
- [test_runtime_cri_inputs.py](../../../tests/test_runtime_cri_inputs.py): 신규46·실제 local API/auth/새 /tmp PG/image bytes·철회/변조/시간/중간 손실/32경쟁/reader reopen. creator/current/OS/BPF/GPU는 fixture.
- [test_guarded_stream.py](../../../tests/test_guarded_stream.py): 신규 endpoint의 header-only/no buffering·no-store/no-cache 회귀 추가.

다음은 actual daemon post-activation 공급 port·sandbox/app 구분·original manager listener/held handle/custody 수명과
allocation/Open/offline scoped 설치다. 준비 성공을 실제 creator/GPU/정산/P2/P3 수용으로 올리지 않는다.

## v0.318 원래 daemon 입력의 전체 native 요청 공급

[설계](../../design/runtime-original-create-v0318.md)/[검증](../../evidence/runtime-original-create-v0318-2026-10-05.json).

- [crihook/original_create.go](../../../packages/agent/native/crihook/original_create.go): 공식 runtime.CreateOpts/generated request·TaskOptions precedence·별도 native options/명시 GPU role·bounded immutable Request/Wire 공급. 권위/회계/최초 요청 채택 없음.
- [crihook/native.go](../../../packages/agent/native/crihook/native.go): 기존 compiler/hook 공통 native profile와 NUL BinaryName/root 거절; 전체 승인 snapshot/같은 native payload 유지.
- [crihook/precreate.go](../../../packages/agent/native/crihook/precreate.go): 기존 target 검사 공유; attempt/scope/native/Unknown 수명 그대로.
- [crihook/original_create_test.go](../../../packages/agent/native/crihook/original_create_test.go): 신규 compiler leaf35·원래 모든 필드/옵션/fallback/size/role/확장/사본32경쟁·같은 native32경쟁/uncertainty latch. 기존 native guard에 NUL leaf2 추가.
- [internal/controlfixture/main.go](../../../packages/agent/native/internal/controlfixture/main.go): 수동 빈 요청 대신 제품 compiler의 원래 fixture mount/stdio/options 전체를 기존 Python 경로에 공급. 실제 issuer/creator/GPU는 아님.

관련5파일111통과·native 전체 검증 leaf203/race·전체8,236 수집만이다. 실제 post-activation daemon 공급 port/
승인 program/image·sandbox/app·manager 수명과 allocation/Open/scoped 설치·GPU/정산/P2/P3는 남아 있다.

## v0.317 원래 signed bootstrap의 late CRI owner 복원

[설계](../../design/runtime-cri-recovery-v0317.md)/[검증](../../evidence/runtime-cri-recovery-v0317-2026-10-05.json).

- [runtime_cri_recovery.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_recovery.py): 기존 GPUNode/bootstrap/중앙 권한/held shim/listener의 복원 조립·같은 bounded owner·현재성·context stop/drain/owned-FD 종료.
- [runtime_cri_peer.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_peer.py): optional held original FD 복제·inspect→dup close fallback 차단·permissions 입력 교체 전후 검사. 복원 API는 held handle 필수.
- [runtime_cri_owner.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_owner.py): 기존 close 계약 유지·private locked-FD close 공유. key/journal/provider/회계 생성 없음.
- [test_runtime_cri_recovery.py](../../../tests/test_runtime_cri_recovery.py): 신규20·actual local kernel/accepted child/원래 이력·Known/Unresolved/no retry·32경쟁·source loss/drain/shim death/동일 process2instance 복원. GPU/OS/current/creator는 fixture.

관련25파일778통과·전체8,236 수집만이다. actual 승인 native request 공급/sole creator/sandbox/app/manager 수명과
allocation/Open/offline scoped 설치·실제 GPU/같은 LWS 정산·P2/P3는 남아 있다. 완료한 조립/같은 승인은 반복하지 않는다.

## v0.314 원래 승인 요청·CID별 같은 hook/공유 origin

[설계](../../design/runtime-cri-original-launch-v0314.md)/[검증](../../evidence/runtime-cri-original-launch-v0314-2026-10-05.json).

- [crihook/group.go](../../../packages/agent/native/crihook/group.go): CID-only trusted lookup·조회1회/같은 원래 hook·32경쟁·고정 limit·불확실 재실행 거절. incoming request로 enrollment하지 않음.
- [crihook/launch.go](../../../packages/agent/native/crihook/launch.go): original connected channel의 전체 승인 protobuf·retained origin profile을 검사하고 같은 NewNative/OriginalControl로 전달.
- [crihook/message.go](../../../packages/agent/native/crihook/message.go): 기존 control/launch가 공유하는 bounded canonical record/CLOEXEC rights 거절·닫기.
- [scopedshim/group.go](../../../packages/agent/native/scopedshim/group.go): 원래 Task/manager와 GroupFactory/RegisterGroup/RunGroup; InitFn에서는 실제 Connect를 요구하지 않음.
- [runtime_cri_launch.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_launch.py): original enrolled 승인 원문·kernel peer/current 확인 뒤 같은 control/owner/factory 전달; 자체 issuer가 아님.
- [runtime_cri_origin.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_origin.py): member_scope의 active original group origin/같은 pidfd·독립 member bootstrap; RPC/새 PID 없음. process_current는 kernel-only.
- [test_runtime_cri_launch.py](../../../tests/test_runtime_cri_launch.py): 신규28·실제 wire/kernel/기존 factory·loss/foreign/member/reader/종료·RPC 없는 연결. 기존 control/precreate/origin/peer/owner 회귀 포함.

다음 actual original creator 수명 조립·runnable entrypoint/원래 복원·sandbox/app 준비·allocation/Open·scoped 설치다.
fixture/ABI/library를 실제 GPU 권위·일반 CRI 수용으로 올리지 않는다. 완료한 lookup/control·metadata를 반복하지 않는다.

## v0.313 이력

[시작점](README.md). 실제 파일 존재와 AST를 확인해 만든 지도다. class 이름이 있어도 실제 수용 완료를 뜻하지 않는다.

경로는 저장소 root 기준이며 링크는 해당 소스로 연결된다. 기존 구현을 먼저 읽고 같은 기능의 두 번째 서비스/원장을 만들지 않는다.

## v0.313 실제 native API·원래 owner 제어

[설계](../../design/runtime-cri-native-owner-v0313.md)/[검증](../../evidence/runtime-cri-native-owner-v0313-2026-10-05.json).

- [native/crihook/native.go](../../../packages/agent/native/crihook/native.go): 실제 generated Create decoding과 전체 original approval snapshot·BinaryName/root/options/mount/stdio 검사. routing-only decode는 승인기가 아님.
- [native/scopedshim/plugin.go](../../../packages/agent/native/scopedshim/plugin.go): 실제 shim interface/registry, 원래 Task plugin/manager 보존·필수 owner factory.
- [native/crihook/control.go](../../../packages/agent/native/crihook/control.go): installer-connected exclusive seqpacket의 prepare/check/finish·현재성·ACK/rights/유실 검사; 재연결 없음.
- [runtime_cri_control.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_control.py): accepted original peer와 기존 PreCreate/CRIOwner 연결·이후 같은 owner·실패 시 원래 이력 보존/drain.
- [test_runtime_cri_control.py](../../../tests/test_runtime_cri_control.py): 신규11·실제 Go/Python/kernel/기존 factory·지연/거절/재연결/응답 유실/원래 복원. [internal/controlfixture](../../../packages/agent/native/internal/controlfixture/main.go)는 development-only oracle이며 production provider가 아님.

다음 actual creator launch/request/control handoff·production entrypoint·grouped CID와 allocation/Open/scoped 설치다.

## v0.312 native 생성 직전 연결

[설계](../../design/runtime-cri-precreate-hook-v0312.md)와 [검증](../../evidence/runtime-cri-precreate-hook-v0312-2026-10-05.json).

- [runtime_cri_precreate.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_precreate.py): 같은 원래 lease의 capture/worker 재획득·origin lifetime·최초 factory와 이후 bound auth 연결.
- [native/crihook/precreate.go](../../../packages/agent/native/crihook/precreate.go): 필수 original manager port를 받는 ttrpc unary interceptor. 새 endpoint/Task service/기본 provider는 없음.
- [test_runtime_cri_precreate.py](../../../tests/test_runtime_cri_precreate.py): 신규7, 실제 로컬 shim/다른 worker·factory 없는 성공 거절·부분 이력 보존.
- [native/crihook/precreate_test.go](../../../packages/agent/native/crihook/precreate_test.go): 최상위7/leaf37, 32경쟁/race·실제 로컬 ttrpc ordering·nil/panic/current/close·원래 payload/cleanup.

native Go module은 ABI build를 위한 최소 종속성 묶음이며 Python uv.lock·기존 oracle manifest는 바꾸지 않는다.
production decoder/plugin 등록·Python owner 제어 transport·actual allocation/Open·scoped 설치는 미완료다.

## v0.311 최초 caller에서 원래 factory로

[설계](../../design/runtime-cri-first-create-v0311.md)와 [증거](../../evidence/runtime-cri-first-create-v0311-2026-10-05.json)를 우선한다.

- [runtime_cri_peer.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_peer.py): `CRIFirstCreateAuthorizer`·`CRICallerScope`, 같은 kernel caller 검사를 재사용하고 최초 생성 뒤 기존 `CRIShimAuthorizer`로 전환.
- [runtime_cri_transport.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_transport.py): `CRIServer._resolved`의 typed 최초 인증 경로에도 accepted SO_PEERPIDFD 적용.
- [runtime_cri.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri.py): `CRIInvocation._binding`, 최초 custody 전에도 같은 closed routing 검사.
- [runtime_cri_bundle.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_bundle.py)와 [runtime_provision.py](../../../packages/agent/src/gpu_platform_agent/runtime_provision.py): typed held caller guard를 기존 current/중앙 I/O 전후에 적용; legacy 기본 None.
- [test_runtime_cri_first_create.py](../../../tests/test_runtime_cri_first_create.py): 신규43개, 실제 자식/IPC·first factory/32경쟁·중앙 I/O/부분 실패·같은 bootstrap 복원.

actual manager/OCI/allocation/Open·전용 CRI 설치는 다음이다. 새 권위/store/key/회계/console을 만들지 않는다.

## v0.310 최초 CRI shim 신원과 같은 bootstrap

[설계](../../design/runtime-cri-origin-v0310.md)와 [증거](../../evidence/runtime-cri-origin-v0310-2026-10-05.json)를 우선한다.

- [runtime_cri_origin.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_origin.py): `ManagedShimEndpoint`/`ShimOrigin`, pre-Create bounded Connect·원래 listener/pidfd·RPC 없는 current.
- [runtime_cri_bundle.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_bundle.py): `create_cri_node`, 같은 origin/lease 아래 기존 handoff/factory/중앙 권한 연결.
- [runtime_provision.py](../../../packages/agent/src/gpu_platform_agent/runtime_provision.py)와 [runtime_bootstrap.py](../../../packages/agent/src/gpu_platform_agent/runtime_bootstrap.py): typed `original_shim`과 같은 signed bootstrap의 선택 필드·원래 identity 복원.
- [runtime_handler.py](../../../packages/agent/src/gpu_platform_agent/runtime_handler.py): typed retained metadata이며 grant가 아님.
- [test_runtime_cri_origin.py](../../../tests/test_runtime_cri_origin.py)39개와 [test_runtime_cri_genesis.py](../../../tests/test_runtime_cri_genesis.py)19개: protocol/drift/death/closed scope·같은 journal/32경쟁/부분 실패·서명된 원래 identity 복원.

actual source excerpt는 codec/listener만 실행했다. 전체 scope/factory·실제 manager/CRI 설치나 GPU 권위 수용이 아니다.
새 key/store/회계/console을 추가하지 않는다. 다음 actual pre-Create hook/최초 caller 인증/OCI 준비가 필요하다.

## v0.309 최초 중앙 권한과 원래 custody

[설계](../../design/runtime-initial-permissions-v0309.md)와 [증거](../../evidence/runtime-initial-permissions-v0309-2026-10-05.json)를
우선한다. 실제 GPU issuer/CRI 설치나 사용자 실행 수용은 아니다.

| 파일 | 역할 | 주요 symbol |
| --- | --- | --- |
| [agent/runtime_provision.py](../../../packages/agent/src/gpu_platform_agent/runtime_provision.py) | 신규 intent-v2의 typed 중앙 자격/peer 입력 필수; claim 전 NewAdmission과 current 재검사, journal 생성 뒤 원래 중앙 reader 연결 | `create_node`, `_create_node` |
| [tests/test_runtime_initial_permissions.py](../../../tests/test_runtime_initial_permissions.py) | 입력/최초·사후 철회·current/clock·32경쟁·Known/Owned 복원·실제 중앙 API의 사용자 자격/무관 대상 거절 | 신규17개 |
| [tests/test_runtime_allocation_intent.py](../../../tests/test_runtime_allocation_intent.py) | 새 최초 준비의 positive policy는 명시적 nonce/response wire fixture이며 actual authority가 아님 | `PermissionFixture`, `prepared` |
| [tests/test_runtime_allocation_publish.py](../../../tests/test_runtime_allocation_publish.py) | 중앙 reader를 교체하지 않고 원래 provider port를 계측해 held heartbeat와 mutable raw 보존 시험 | 기존 시험 보정 |

## v0.308 CRI 조회 전 원래 호출자 인증

[설계](../../design/runtime-cri-resolution-v0308.md)와 [증거](../../evidence/runtime-cri-resolution-v0308-2026-10-05.json)를
우선한다. 실제 creator/issuer 설치나 GPU 반환 수용은 아니다.

| 파일 | 역할 | 주요 symbol |
| --- | --- | --- |
| [agent/runtime_cri_peer.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_peer.py) | 조회 전에 원래 kernel peer와 중앙 현재 권한 검사; resolver/native 동안 동일 lease·두 pidfd 유지 | `CRIShimAuthorizer.resolve_scope`, `scope` |
| [agent/runtime_cri_transport.py](../../../packages/agent/src/gpu_platform_agent/runtime_cri_transport.py) | typed authorizer 경로에서 인증 뒤 조회·binding 재검사·원래 native 호출; callback은 효과 없는 조회 전용 | `CRIServer._resolved`, `handle` |
| [tests/test_runtime_cri_resolution.py](../../../tests/test_runtime_cri_resolution.py) | 조회 전 거절·조회 중 종료/철회/교체·동일 lease·socket kernel 거절/FD 회수·Known/Unresolved 보존/원래 authorizer 복원 | 신규22개 |
| [tests/test_runtime_cri_resolution_api.py](../../../tests/test_runtime_cri_resolution_api.py) | 실제 중앙 API/auth/새 /tmp PG에서 현재 권한과 철회가 조회 전에 적용되며 회계/원래 이력이 바뀌지 않음을 확인 | 신규2개 |

## v0.307 원래 할당 원문 발행 연결

아래는 로컬 구현 위치다. 실제 allocation issuer/sole creator 배포·GPU 반환·정산 수용을 뜻하지 않는다.
[설계](../../design/runtime-allocation-publication-v0307.md)와 [증거](../../evidence/runtime-allocation-publication-v0307-2026-10-05.json)를 대조한다.

| 파일 | 역할 | 주요 symbol |
| --- | --- | --- |
| [agent/runtime_allocation_publish.py](../../../packages/agent/src/gpu_platform_agent/runtime_allocation_publish.py) | 원래 provider snapshot을 동일 native journal에 먼저 보존하고 기존 outbox/relay로 재전송; 기존 state/Owned 권한·현재 allocation 검사 | `RuntimeAllocationPublisher` |
| [evidence/runtime_dispatch.py](../../../packages/evidence/src/gpu_platform_evidence/runtime_dispatch.py) | 기존 signed journal의 AllocationSnapshot replay·source/session/첫 open 불변성; 구형 bytes/shape 유지 | `allocation_record_id`, `replay` |
| [agent/runtime_gpu_node.py](../../../packages/agent/src/gpu_platform_agent/runtime_gpu_node.py) | provider 전용 보존/flush; 공개 dispatch 입력에는 원문이나 권한 flag를 추가하지 않음 | `GPUNode.retain_allocation`, `GPUNode.flush_allocation` |
| [agent/runtime_dispatch_journal.py](../../../packages/agent/src/gpu_platform_agent/runtime_dispatch_journal.py) | 원래 Create/Start lease에서 마지막 journal snapshot과 ACK된 head의 exact 일치 검사; Known/Unresolved/Owned 복구 유지 | `_Lease.current_launch` |
| [tests/test_runtime_allocation_publish.py](../../../tests/test_runtime_allocation_publish.py) | 실제 local 원문/서명/journal/outbox·원래 bootstrap 복원·32경쟁·현재 권한/clock·중앙 PG 수용/철회·이전 ACK의 pending tail 우회 거절; 실제 GPU authority는 fixture | 신규41개 |

## 프로세스·인증·저장소 조립

| 파일 | 역할 | 주요 현재 symbol |
| --- | --- | --- |
| [server/entrypoints/main.py](../../../packages/server/src/gpu_platform/entrypoints/main.py) | API/공통 worker/user-serving/scope worker·local/pilot profile gate·catalog/TLS/OIDC 조립 | `RegisteredOnlyRuntime`, `build`, `main` |
| [server/entrypoints/deployment_config.py](../../../packages/server/src/gpu_platform/entrypoints/deployment_config.py) | strict pilot config·process별 DB/adapter private preflight·release/API TLS pin | `load`, `PROCESS_ROLES` |
| [server/entrypoints/deployment.py](../../../packages/server/src/gpu_platform/entrypoints/deployment.py) | 7-wheel/설치 plan·process preflight·pinned systemd bundle 생성/검증/제거 | `wheel_manifest`, `process_preflight`, `service_bundle`, `verify_service_bundle` |
| [server/entrypoints/deployment_accounts.py](../../../packages/server/src/gpu_platform/entrypoints/deployment_accounts.py) | process별 service account·systemd credential/config projection bundle v2 | `service_account_plan`, `isolated_service_bundle`, `verify_isolated_service_bundle` |
| [server/entrypoints/deployment_store.py](../../../packages/server/src/gpu_platform/entrypoints/deployment_store.py) | owner-private install root·불변 release/event hash-chain·CAS 활성화/rollback·중단 복구 | `initialize_install_root`, `install_release`, `activate_release`, `recover_install_root`, `remove_release` |
| [server/entrypoints/deployment_host.py](../../../packages/server/src/gpu_platform/entrypoints/deployment_host.py) | target passwd/group account 대조·unit/credstore 원자 materialization·내구 intent/event/CAS/rollback·중단 복구 | `host_install_plan`, `initialize_host_install_root`, `apply_host_release`, `recover_host_install`, `host_install_status` |
| [server/entrypoints/deployment_services.py](../../../packages/server/src/gpu_platform/entrypoints/deployment_services.py) | current host receipt 기반 systemd stop/reload/start·process health·내구 성공/실패·재시작/rollback 상태 기계 | `SystemctlManager`, `service_reconcile_plan`, `reconcile_host_services`, `recover_host_services`, `host_service_status` |
| [server/entrypoints/deployment_health.py](../../../packages/server/src/gpu_platform/entrypoints/deployment_health.py) | current config/materialization/service receipt에 pinned HTTPS live/ready를 묶는 내구 CAS·복구 상태 기계 | `PinnedTLSAPIHealthProbe`, `api_health_acceptance_plan`, `accept_api_health`, `recover_api_health`, `api_health_status` |
| [server/entrypoints/deployment_journal.py](../../../packages/server/src/gpu_platform/entrypoints/deployment_journal.py) | current service/API health에 strict namespace policy·bounded redaction/합성 ENOSPC 증거를 묶는 불변 bundle; 실제 journald 수용은 false | `journal_acceptance_plan`, `journal_acceptance_bundle`, `verify_journal_acceptance_bundle` |
| [server/entrypoints/deployment_backup.py](../../../packages/server/src/gpu_platform/entrypoints/deployment_backup.py) | 운영자 책임/RPO/RTO 선언과 현재 schema061 backup/DB snapshot·restore-quarantine 형식을 묶는 private custody bundle; 실제 목표/복원 권한은 false | `backup_custody_plan`, `backup_custody_bundle`, `verify_backup_custody_bundle` |
| [server/entrypoints/deployment_restore_drill.py](../../../packages/server/src/gpu_platform/entrypoints/deployment_restore_drill.py) | custody→quarantine exact source 및 후보 DB read-only 일치를 재검증하는 private 인계 bundle; dump provenance/활성화 false | `restore_drill_handoff_plan`, `restore_drill_handoff_bundle`, `verify_restore_drill_handoff_bundle` |
| [scripts/isolated_restore_drill.py](../../../scripts/isolated_restore_drill.py) | 신뢰 가능한 `/tmp` fixture dump만 새 private Unix-socket PostgreSQL로 실제 복원하고 기존 handoff/read-only audit 대조; 운영 권한 false | `execute_local_restore`, `main` |
| [server/entrypoints/release_acceptance.py](../../../packages/server/src/gpu_platform/entrypoints/release_acceptance.py) | P3-D0 nullable support/ENV/gate·최소 시험 예산 compiler와 pinned bundle | `acceptance_plan`, `acceptance_bundle`, `verify_acceptance_bundle` |
| [server/entrypoints/restore_quarantine.py](../../../packages/server/src/gpu_platform/entrypoints/restore_quarantine.py) | P3-V2 DB/external artifact·anchor pin, rollback/전진/충돌 대조와 항상 거절하는 복구 process gate | `restore_quarantine_plan`, `restore_quarantine_bundle`, `verify_restore_quarantine_bundle`, `restore_process_gate` |
| [server/entrypoints/restore_reconciliation.py](../../../packages/server/src/gpu_platform/entrypoints/restore_reconciliation.py) | P3-V2 외부 anchor+current/historical DB 위험의 불변 Pending receipt와 항상 거절하는 재검증 gate | `restore_reconciliation_bundle`, `verify_restore_reconciliation_bundle`, `restore_reconciliation_process_gate` |
| [server/entrypoints/restore_disposition.py](../../../packages/server/src/gpu_platform/entrypoints/restore_disposition.py) | P3-V2 current authority 서명·dump/target 계보와 restored item별 현재 DB disposition/Unknown 보존을 검증하는 불변 receipt; 활성화는 항상 거절 | `restore_disposition_inventory`, `restore_disposition_bundle`, `verify_restore_disposition_bundle`, `restore_disposition_process_gate` |
| [server/entrypoints/restore_execution_observation.py](../../../packages/server/src/gpu_platform/entrypoints/restore_execution_observation.py) | P3-V2 수행자와 분리된 current observer의 4-event raw hash/signature chain·contiguous ACK; 합성 의미와 process 활성화는 항상 거절 | `restore_execution_observation_bundle`, `verify_restore_execution_observation_bundle`, `restore_execution_observation_process_gate` |
| [server/entrypoints/restore_external_artifacts.py](../../../packages/server/src/gpu_platform/entrypoints/restore_external_artifacts.py) | P3-V2 외부 artifact6종의 별도 owner-private staging bytes·current 8-anchor receipt; replay/key 활성화와 process 시작은 항상 거절 | `restore_external_artifact_bundle`, `verify_restore_external_artifact_bundle`, `restore_external_artifact_process_gate` |
| [server/entrypoints/operating_bootstrap.py](../../../packages/server/src/gpu_platform/entrypoints/operating_bootstrap.py) | 기존 A1 원자 bootstrap; local 또는 pilot migration credential 해석 | `main` |
| [server/entrypoints/identity.py](../../../packages/server/src/gpu_platform/entrypoints/identity.py) | 기존 principal의 offline 외부 신원 연결; tenant bootstrap 자체는 아님 | `bind`, `main` |
| [server/adapters/postgres/database.py](../../../packages/server/src/gpu_platform/adapters/postgres/database.py) | Database/PgUnitOfWork·migration checksum·pilot role grant/exact schema check | `Database`, `PgUnitOfWork`, `migrate`, `provision_pilot_roles`, `verify_schema` |
| [server/adapters/postgres/bootstrap.py](../../../packages/server/src/gpu_platform/adapters/postgres/bootstrap.py) | 로컬 seed·fixture token; 운영 초기화로 재사용하지 않음 | `seed`, `create_tokens` |
| [server/adapters/oidc.py](../../../packages/server/src/gpu_platform/adapters/oidc.py) | 고정 issuer/audience/JWKS·bounded 검증·cache | `https_url`, `OidcConfig`, `unavailable`, `denied`, `OidcVerifier` |
| [server/application/request_credential.py](../../../packages/server/src/gpu_platform/application/request_credential.py) | 요청 credential bridge |  |
| [server/transport/api.py](../../../packages/server/src/gpu_platform/transport/api.py) | 라우터와 인증/에러·capability 조립 | `BodyLimit`, `create_app` |
| [server/adapters/postgres/identity.py](../../../packages/server/src/gpu_platform/adapters/postgres/identity.py) | 현재 권한·tenant/principal/membership·외부 identity | `Identity` |

## 일반 사용자 작업·학습·참조

| 파일 | 역할 | 주요 현재 symbol |
| --- | --- | --- |
| [contracts/workloads.py](../../../packages/contracts/src/gpu_platform_contracts/workloads.py) | WorkloadSpec·PolicySnapshot·자원/참조 DTO | `no_nul`, `Contract`, `absolute_path`, `Image`, `Environment`, `SecretReference`, `StorageReference` 등 |
| [contracts/planning.py](../../../packages/contracts/src/gpu_platform_contracts/planning.py) | 정규 명세·revision digest·순수 계획/정책 검증 | `Adapter`, `DraftError`, `canonical`, `revision_document`, `adapters`, `plan_workload` |
| [contracts/workload_bindings.py](../../../packages/contracts/src/gpu_platform_contracts/workload_bindings.py) | 현재 cluster/node/SA/PVC/PV/Secret/network의 운영자 binding | `ObjectRef`, `NodeBinding`, `StorageBinding`, `SecretBinding`, `NetworkBinding`, `WorkloadBinding` |
| [contracts/dependencies.py](../../../packages/contracts/src/gpu_platform_contracts/dependencies.py) | 공통 참조 snapshot 대조 | `require`, `check_dependencies`, `check_binding_dependencies` |
| [contracts/user_training.py](../../../packages/contracts/src/gpu_platform_contracts/user_training.py) | 현재 두 노드·60초 등의 실행 capability | `require_training_execution` |
| [server/application/user_workloads.py](../../../packages/server/src/gpu_platform/application/user_workloads.py) | 제출/현재 정책/개인 명세 조회 | `view`, `policy_view`, `UserWorkloadService` |
| [server/application/user_execution.py](../../../packages/server/src/gpu_platform/application/user_execution.py) | 사용자 start·agent 선택·원자 admission·실행 의도 | `UserExecutionService`, `check_execution_policy`, `before_dispatch` |
| [server/application/user_reservations.py](../../../packages/server/src/gpu_platform/application/user_reservations.py) | 미전송 일반 예약·회수 | `UserReservations` |
| [server/adapters/postgres/user_workloads.py](../../../packages/server/src/gpu_platform/adapters/postgres/user_workloads.py) | 일반 submission과 reservation/execution 연결 | `UserWorkloads` |
| [server/adapters/postgres/user_training_evidence.py](../../../packages/server/src/gpu_platform/adapters/postgres/user_training_evidence.py) | 양 rank·config·UID의 중앙 수용 | `require`, `UserTrainingEvidence` |
| [server/adapters/agent_runtime.py](../../../packages/server/src/gpu_platform/adapters/agent_runtime.py) | RoutedRuntime·agent command/observation 변환 | `decode_result`, `_decode_result`, `RoutedRuntime` |
| [server/application/worker.py](../../../packages/server/src/gpu_platform/application/worker.py) | 공통 outbox·reconcile·반환 적용 | `Worker` |
| [agent/cpu_journal.py](../../../packages/agent/src/gpu_platform_agent/cpu_journal.py) | agent 명령/관측의 내구 journal과 재기동 | `CpuJournal` |
| [agent/user_training_jobs.py](../../../packages/agent/src/gpu_platform_agent/user_training_jobs.py) | 양 rank·Volcano·suspended barrier·종료/정리 | `UserTrainingJobs` |
| [agent/user_training_rank.py](../../../packages/agent/src/gpu_platform_agent/user_training_rank.py) | 사용자 rank 프로그램 실행 경계 | `RankAPI`, `TrainingRank` |
| [agent/user_training_route.py](../../../packages/agent/src/gpu_platform_agent/user_training_route.py) | 학습 운영 route 검증 | `build_route`, `main` |
| [agent/user_training_collector.py](../../../packages/agent/src/gpu_platform_agent/user_training_collector.py) | 사용자 학습 보고 수집 | `UserTrainingCollector` |
| [agent/user_checkpoint_collector.py](../../../packages/agent/src/gpu_platform_agent/user_checkpoint_collector.py) | checkpoint 수집/대조 | `collect`, `submit`, `main` |
| [server/application/user_checkpoints.py](../../../packages/server/src/gpu_platform/application/user_checkpoints.py) | 명시 restore와 현재 권한·잔여시간 검증 | `remaining`, `guard_restore`, `UserCheckpointService` |

## 사용자 추론 — 다음 작업의 주 경로

| 파일 | 역할 | 주요 현재 symbol |
| --- | --- | --- |
| [contracts/user_serving.py](../../../packages/contracts/src/gpu_platform_contracts/user_serving.py) | UserServingDraft·ServingOptions·plan | `ServingOptions`, `UserServingDraft`, `serving_plan` |
| [contracts/serving_routes.py](../../../packages/contracts/src/gpu_platform_contracts/serving_routes.py) | 승인 user-serving route | `ControllerPin`, `WebhookPin`, `UserServingRoute` |
| [contracts/serving_placements.py](../../../packages/contracts/src/gpu_platform_contracts/serving_placements.py) | placement 등록 계약 | `ServingPrepareInput`, `ServingPlacementProfile`, `ServingPlacementPublication`, `ServingPlacementRevocation` |
| [contracts/serving_engine_profiles.py](../../../packages/contracts/src/gpu_platform_contracts/serving_engine_profiles.py) | 재사용 engine profile·엄격한 endpoint/lease 계약 | `ServingEngineProfile`, `ServingEngineProfilePublication`, `ServingEngineProfileRevocation` |
| [contracts/serving_scopes.py](../../../packages/contracts/src/gpu_platform_contracts/serving_scopes.py) | scope 자원/node/참조/TTL의 엄격한 dry-plan 입력 | `ServingScopePlanInput`, `ServingScopeResources`, `ServingScopeAction` |
| [contracts/serving_gateway.py](../../../packages/contracts/src/gpu_platform_contracts/serving_gateway.py) | gateway/TLS/NetworkPolicy 바인딩 | `ServingGatewayBinding`, `UserServingGatewayRoute`, `ControlTLSPeer`, `ServingControlPlane`, `ServingControlGatewayBinding`, `serving_gateway_binding`, `UserServingControlRoute` 등 |
| [server/application/user_serving.py](../../../packages/server/src/gpu_platform/application/user_serving.py) | 사용자 의도·현재 정책·privacy | `current_intent`, `user_intent_revoked`, `UserServingService` |
| [server/application/serving_placements.py](../../../packages/server/src/gpu_platform/application/serving_placements.py) | 내구 placement 세대·게시/철회·현재성 | `placement_view`, `ServingPlacementService` |
| [server/application/user_serving_prepare.py](../../../packages/server/src/gpu_platform/application/user_serving_prepare.py) | 외부 참조 조회 전후 권한/CAS 재검사 | `prepare_operation`, `replay_view`, `UserServingPrepareService` |
| [server/application/serving_groups.py](../../../packages/server/src/gpu_platform/application/serving_groups.py) | 그룹 준비·Create/Delete journal·stop/UID graph | `exposure_unknown`, `stop_group`, `ServingGroupService`, `ServingGroupWorker` |
| [server/application/user_serving_routes.py](../../../packages/server/src/gpu_platform/application/user_serving_routes.py) | route 승인/철회·사용자 start·전용 worker | `route_view`, `UserServingRouteService`, `RegisteredUserServingWorker` |
| [server/application/user_invocations.py](../../../packages/server/src/gpu_platform/application/user_invocations.py) | 사용자 backend·임의 JSON·single-send·결과 현재성 | `live_user`, `witness`, `descriptor`, `current_backend`, `user_backend_view`, `UserBackendService`, `UserInvocationService` |
| [server/application/serving_engine_profiles.py](../../../packages/server/src/gpu_platform/application/serving_engine_profiles.py) | project 범위 engine profile 세대·CAS·현재 승인·감사 | `engine_profile_view`, `ServingEngineProfileService` |
| [server/application/serving_scopes.py](../../../packages/server/src/gpu_platform/application/serving_scopes.py) | scope plan/action API와 한 외부 요청씩 수행하는 복구 worker | `scope_view`, `ServingScopeService`, `ServingScopeWorker` |
| [server/application/serving_drains.py](../../../packages/server/src/gpu_platform/application/serving_drains.py) | 불변 유예 기한·기존 slot·중지 | `drain_view`, `reconcile_drain`, `ServingDrainService` |
| [server/application/user_serving_health.py](../../../packages/server/src/gpu_platform/application/user_serving_health.py) | 현재 graph·재시작 baseline·교체 stop·정산 UID journal | `reconcile_health` |
| [server/adapters/user_lws.py](../../../packages/server/src/gpu_platform/adapters/user_lws.py) | 순수 사용자 LWS compiler·process guard 삽입 | `require`, `literal`, `compile_user_group` |
| [server/adapters/user_lws_runtime.py](../../../packages/server/src/gpu_platform/adapters/user_lws_runtime.py) | 참조·정책·controller·manifest·실제 K8s I/O | `digest`, `require`, `isolated_network_policy`, `dependency_paths`, `UserLwsRuntime` |
| [server/adapters/user_serving_catalog.py](../../../packages/server/src/gpu_platform/adapters/user_serving_catalog.py) | transport/placement/engine 조립·RegisteredUserLwsRuntime | `UserServingCatalog`, `RegisteredUserLwsRuntime` |
| [server/adapters/user_serving_placement.py](../../../packages/server/src/gpu_platform/adapters/user_serving_placement.py) | 현재 운영자 참조 해석 | `resolve_placement` |
| [server/adapters/user_gateway.py](../../../packages/server/src/gpu_platform/adapters/user_gateway.py) | 고정 HTTPS engine·양 rank witness·bounded JSON | `UserLeaderWitness`, `UserHTTPSBackend` |
| [server/adapters/serving_control_tls.py](../../../packages/server/src/gpu_platform/adapters/serving_control_tls.py) | 제품 API/DB TLS 구성 계약 | `ServingControlTLS` |
| [server/adapters/serving_scope_provisioner.py](../../../packages/server/src/gpu_platform/adapters/serving_scope_provisioner.py) | 분리된 fixed-origin/CA-pin Kubernetes provisioner transport | `KubernetesServingScopeProvisioner` |
| [server/domain/serving_scopes.py](../../../packages/server/src/gpu_platform/domain/serving_scopes.py) | 결정적 10객체/권한 plan·desired digest·projection | `render`, `desired_digest`, `projected` |
| [server/adapters/postgres/serving_groups.py](../../../packages/server/src/gpu_platform/adapters/postgres/serving_groups.py) | group/command/event 저장·불변 계획 | `ServingGroups` |
| [server/adapters/postgres/serving_drains.py](../../../packages/server/src/gpu_platform/adapters/postgres/serving_drains.py) | drain/slot·health 조회 | `ServingDrains` |
| [server/adapters/postgres/serving_engine_profiles.py](../../../packages/server/src/gpu_platform/adapters/postgres/serving_engine_profiles.py) | schema055 append-only engine registry·tombstone | `ServingEngineProfiles` |
| [server/adapters/postgres/serving_scopes.py](../../../packages/server/src/gpu_platform/adapters/postgres/serving_scopes.py) | schema056 scope/object/command/event·lease/TTL cleanup journal | `ServingScopes` |
| [server/transport/serving_engine_profiles.py](../../../packages/server/src/gpu_platform/transport/serving_engine_profiles.py) | 운영자 engine profile list/get/history/publish/revoke | `register_serving_engine_profiles` |
| [server/transport/serving_scopes.py](../../../packages/server/src/gpu_platform/transport/serving_scopes.py) | 운영자 scope plan/list/get/events/apply/reconcile/delete | `register_serving_scopes` |
| [server/transport/user_serving.py](../../../packages/server/src/gpu_platform/transport/user_serving.py) | 공개 사용자 추론 경로 | `register_user_serving`, `register_user_invocations` |
| [cli/serving.py](../../../packages/cli/src/gpu_platform_cli/serving.py) | gpuctl serving 묶음 | `register_serving_cli` |

## 자원·Credit·정산 — 재사용할 중심

| 파일 | 역할 | 주요 현재 symbol |
| --- | --- | --- |
| [server/application/admission.py](../../../packages/server/src/gpu_platform/application/admission.py) | reserve_resources·미전송 증명 기반 반환 | `reserve_resources`, `require_batch`, `release_unissued_serving`, `release_unissued_user`, `require_dispatchable` |
| [server/adapters/postgres/policy.py](../../../packages/server/src/gpu_platform/adapters/postgres/policy.py) | 6scope quota·정렬 lock·grant/반환 | `Policy` |
| [server/domain/accounting.py](../../../packages/server/src/gpu_platform/domain/accounting.py) | 정수 ms·구간 합집합·UTC 월 분할 | `duration_ms`, `union_ms`, `month_segments`, `resource_request` |
| [server/adapters/postgres/accounting.py](../../../packages/server/src/gpu_platform/adapters/postgres/accounting.py) | 구간 검증·peak envelope·append-only ledger | `Accounting` |
| [server/domain/credits.py](../../../packages/server/src/gpu_platform/domain/credits.py) | Fraction 단가·누적 올림 delta | `integer`, `label`, `Rate`, `canonical_rates`, `rate_digest`, `selected_rates`, `price_usage` 등 |
| [server/adapters/postgres/credit_execution.py](../../../packages/server/src/gpu_platform/adapters/postgres/credit_execution.py) | Credit guard·hold·사용 sync·불확실 노출 | `CreditExecution` |
| [server/application/credits.py](../../../packages/server/src/gpu_platform/application/credits.py) | 운영자 가격·지급·budget 관리 | `public`, `CreditService` |
| [server/application/credit_corrections.py](../../../packages/server/src/gpu_platform/application/credit_corrections.py) | 분리 승인·금액 정정 | `CreditCorrectionService` |
| [server/domain/serving_metering.py](../../../packages/server/src/gpu_platform/domain/serving_metering.py) | usage/release 계약·admitted resources·context hash | `require`, `shape`, `timestamp`, `uuid`, `sha`, `context`, `resources` 등 |
| [server/application/serving_metering.py](../../../packages/server/src/gpu_platform/application/serving_metering.py) | source·upload·challenge/attest/approve와 원자 정산; 주입된 candidate adapter가 있으면 provenance도 같은 UoW | `ServingMeteringService` |
| [server/application/serving_usage_candidates.py](../../../packages/server/src/gpu_platform/application/serving_usage_candidates.py) | 서버 주입형 allocation port와 중앙 current-source snapshot 조립; 공개 API 아님 | `AllocationSnapshotProvider`, `ServingUsageCandidateAdapter` |
| [server/application/serving_release_candidates.py](../../../packages/server/src/gpu_platform/application/serving_release_candidates.py) | pinned usage/current runtime·allocation·release fact를 기존 settlement 검토 후보로 조립; 공개 API 아님 | `ServingReleaseCandidateAdapter` |
| [server/domain/serving_release_candidates.py](../../../packages/server/src/gpu_platform/domain/serving_release_candidates.py) | 여섯 capability fact와 모든 source 신원·deadline·physical journal의 exact 순수 validator | `release_candidate_assessment` |
| [server/adapters/postgres/allocation_authority.py](../../../packages/server/src/gpu_platform/adapters/postgres/allocation_authority.py) | signed allocation raw/session head/receipt 보존, custody CAS와 current-head provider의 동일 UoW lock | `AllocationAuthority`, `PostgresAllocationSnapshotProvider`, `PostgresAllocationAuthorityRemote` |
| [server/adapters/postgres/migrations/059_allocation_authority.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/059_allocation_authority.sql) | source/registration/session/snapshot/conflict의 append-only allocation authority 저장소 |  |
| [server/adapters/postgres/release_authority.py](../../../packages/server/src/gpu_platform/adapters/postgres/release_authority.py) | signed fence/deadline/physical raw/session head/receipt, custody CAS와 current-head provider | `ReleaseAuthority`, `PostgresReleaseFactProvider`, `PostgresReleaseAuthorityRemote` |
| [server/adapters/postgres/migrations/060_release_authority.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/060_release_authority.sql) | release source/raw/head/conflict와 불변 settlement candidate provenance |  |
| [server/adapters/postgres/migrations/061_authority_source_scope.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/061_authority_source_scope.sql) | allocation/release source tenant/project custody와 조회 index |  |
| [server/application/authority_sources.py](../../../packages/server/src/gpu_platform/application/authority_sources.py) | admin CAS/idempotency/audit source 관리와 current credential ingest | `AuthoritySourceService` |
| [server/transport/authority_sources.py](../../../packages/server/src/gpu_platform/transport/authority_sources.py) | 관리 등록·회전·철회 및 source 전용 internal ingest/session/receipt API | `register_authority_sources` |
| [agent/authority_relay.py](../../../packages/agent/src/gpu_platform_agent/authority_relay.py) | pinned CA/fixed-origin private relay; 기존 outbox lookup-before-retry 호출 | `AuthorityRemote`, `main` |
| [agent/authority_acceptance.py](../../../packages/agent/src/gpu_platform_agent/authority_acceptance.py) | exact allocation2+release6 source set의 raw/head/ACK/currentness·keyless restart를 기존 relay/outbox로 수용하고 non-authoritative private receipt 생성·재검증 | `accept_authority_relay`, `read_authority_acceptance_receipt`, `main` |
| [server/adapters/postgres/serving_metering.py](../../../packages/server/src/gpu_platform/adapters/postgres/serving_metering.py) | 서명 history·전체 graph·usage candidate hash-chain/CAS·release candidate·challenge/decision | `ServingMetering` |
| [server/transport/serving_metering.py](../../../packages/server/src/gpu_platform/transport/serving_metering.py) | 기존 공통 추론 metering HTTP | `ServingSource`, `ServingSignedEvidence`, `ServingSettlementDecision`, `register_serving_metering` |
| [cli/serving_metering.py](../../../packages/cli/src/gpu_platform_cli/serving_metering.py) | usage-upload·settlement-open/evidence/decide | `register_metering_cli` |
| [evidence/serving.py](../../../packages/evidence/src/gpu_platform_evidence/serving.py) | usage/release 분리 서명 domain | `domain`, `sign`, `verify` |
| [evidence/allocation_authority.py](../../../packages/evidence/src/gpu_platform_evidence/allocation_authority.py) | allocation 전용 Ed25519 wire/source/snapshot strict parser; release/accounting flag는 항상 false | `registration`, `snapshot`, `signed`, `verify` |
| [evidence/release_authority.py](../../../packages/evidence/src/gpu_platform_evidence/release_authority.py) | capability별 release Ed25519 wire/source/fact strict parser; settlement/release/accounting flag는 항상 false | `registration`, `fact`, `signed`, `verify` |

## 독립 관측·복구 — 재사용 가능성과 한계를 함께 읽을 것

| 파일 | 역할 | 주요 현재 symbol |
| --- | --- | --- |
| [agent/node_runtime.py](../../../packages/agent/src/gpu_platform_agent/node_runtime.py) | 제한 CRI 조회·노드/boot/context 현재성 | `bounded_command`, `CrictlReader`, `NodeConfig`, `NodeIdentity`, `failed`, `collect` |
| [agent/node_journal.py](../../../packages/agent/src/gpu_platform_agent/node_journal.py) | private spool·원자 저장·서명 관측 | `private_read`, `write_new`, `NodeJournal` |
| [agent/node_observer.py](../../../packages/agent/src/gpu_platform_agent/node_observer.py) | node observer CLI/조합 | `main` |
| [agent/device_collector.py](../../../packages/agent/src/gpu_platform_agent/device_collector.py) | PodResources/장치의 현재 snapshot 대조 | `failed`, `collect` |
| [agent/device_checkpoint_collector.py](../../../packages/agent/src/gpu_platform_agent/device_checkpoint_collector.py) | kubelet 장치 checkpoint UID 매핑 | `failed`, `collect` |
| [agent/boundary_journal.py](../../../packages/agent/src/gpu_platform_agent/boundary_journal.py) | 경계 이벤트 journal; fixture trust 주의 | `AllocationBoundarySource`, `BoundaryJournal` |
| [agent/callback_inbox.py](../../../packages/agent/src/gpu_platform_agent/callback_inbox.py) | 콜백 중복/충돌·재시작 처리 | `CallbackRequest`, `CallbackSource`, `response_bytes`, `validate_response`, `CallbackInbox` |
| [agent/nri_observer.py](../../../packages/agent/src/gpu_platform_agent/nri_observer.py) | NRI observer 처리·sink; 등록 runtime version exact 또는 그 값의 단일 `v` build spelling만 허용하고 등록 spelling을 투영 | `ProjectionSink`, `text`, `pod_projection`, `container_projection`, `NriObserverSession` |
| [agent/nri_live_registration.py](../../../packages/agent/src/gpu_platform_agent/nri_live_registration.py) | actual user LWS namespace/LWS/node/Pod/container currentness 재조회, 비권한 owner-private source binding과 binding/registration/private-key bundle strict 대조 | `current_lws_snapshot`, `prepare_live_registration`, `validate_live_source_bundle` |
| [agent/nri_s1_live_source_stage.py](../../../packages/agent/src/gpu_platform_agent/nri_s1_live_source_stage.py) | exact 새 host child source stage, hostPath 없는 projected identity 복사, v0.226 coordinator와 startup gate CLI; socket/회계 권한 없음 | `stage_source_material`, `stage_projected_identity`, `coordinate_live_session`, `live_session_started`, `main` |
| [agent/nri_s1_socket_lease.py](../../../packages/agent/src/gpu_platform_agent/nri_s1_socket_lease.py) | exact NRI socket의 intent-before-mutation·immutable hash-chain·event-head CAS·crash-safe 임시 group/mode lease와 동일 object 원복; 모든 authority/회계 false | `S1SocketLease`, `main` |
| [agent/nri_s1_socket_lease_session.py](../../../packages/agent/src/gpu_platform_agent/nri_s1_socket_lease_session.py) | Register/Configure/final Synchronize 뒤 source ready receipt와 bounded root plan/decision/same-inode restore/final receipt를 결합; timeout·invalid·apply unknown·crash/restart·경쟁에서 재apply 금지, 모든 authority/회계 false | `write_runtime_ready_receipt`, `prepare_session`, `run_session`, `session_status` |
| [agent/observation_outbox.py](../../../packages/agent/src/gpu_platform_agent/observation_outbox.py) | 관측 envelope·중앙 전송/ACK | `ObservationOutbox`, `main` |
| [agent/allocation_outbox.py](../../../packages/agent/src/gpu_platform_agent/allocation_outbox.py) | owner-private allocation raw/envelope·순차 tail·lookup-before-retry ACK와 재시작/quarantine·redacted accepted head | `AllocationOutbox`, `accepted_sessions` |
| [agent/release_outbox.py](../../../packages/agent/src/gpu_platform_agent/release_outbox.py) | owner-private release fact raw/envelope·순차 tail·lookup-before-retry ACK와 재시작/quarantine·redacted accepted head | `ReleaseOutbox`, `accepted_sessions` |
| [agent/kubernetes_http.py](../../../packages/agent/src/gpu_platform_agent/kubernetes_http.py) | 명시 TLS/token Kubernetes transport·bounded JSON·실제 DELETE status 반환 | `KubernetesHTTPS`, `delete_with_status` |
| [agent/nri_s1_preflight.py](../../../packages/agent/src/gpu_platform_agent/nri_s1_preflight.py) | S1 host/cluster와 pilot exact identity read-only snapshot | `inspect_host`, `inspect_pilot_identity`, `inspect_pilot_cluster` |
| [agent/nri_s1_pilot_transport.py](../../../packages/agent/src/gpu_platform_agent/nri_s1_pilot_transport.py) | v2 target·CA/token 고정 transport; 두 round 신원 후 scope claim과 두 pinned namespace의 bounded log GET, 설치 승인 아님 | `PilotTLSConfig`, `PilotKubernetesHTTPS`, `logs_scoped` |
| [agent/nri_s1_dryrun.py](../../../packages/agent/src/gpu_platform_agent/nri_s1_dryrun.py) | 8객체 strict dry-run과 객체별 현재 주체/CREATE access 재검사 | `dry_run_pilot_candidate`, `verify_pilot_admission` |
| [agent/nri_s1_pilot_admission.py](../../../packages/agent/src/gpu_platform_agent/nri_s1_pilot_admission.py) | owner-private target/registration·고정 transport·admission-only CLI와 내구 receipt 조립 | `run_pilot_admission`, `main` |
| [agent/nri_s1_pilot_admission_receipt.py](../../../packages/agent/src/gpu_platform_agent/nri_s1_pilot_admission_receipt.py) | exact admission report의 O_EXCL/fsync receipt와 설치 journal handoff | `write_admission_receipt`, `read_admission_receipt`, `prepare_install_journal` |
| [agent/nri_s1_install_journal.py](../../../packages/agent/src/gpu_platform_agent/nri_s1_install_journal.py) | CREATE intent/response 불변 journal; pilot receipt SHA·subject scope와 status용 SQLite read-only open | `S1InstallJournal` |
| [agent/nri_s1_pilot_create.py](../../../packages/agent/src/gpu_platform_agent/nri_s1_pilot_create.py) | 검증 receipt handoff가 있는 journal만 공개 CREATE port 진입 | `create_next_pilot_object`, `_create_next_pilot_object` |
| [agent/nri_s1_pilot_install.py](../../../packages/agent/src/gpu_platform_agent/nri_s1_pilot_install.py) | event-head CAS 기반 한 객체 CREATE CLI와 credential-free local status | `run_pilot_install_step`, `read_pilot_install_status`, `main` |
| [agent/nri_s1_pilot_rollback.py](../../../packages/agent/src/gpu_platform_agent/nri_s1_pilot_rollback.py) | operation/head CAS 기반 한 DELETE/cleanup 전이 CLI와 credential-free local status | `run_pilot_rollback_step`, `read_pilot_rollback_status`, `main` |
| [agent/nri_s1_pilot_lifecycle.py](../../../packages/agent/src/gpu_platform_agent/nri_s1_pilot_lifecycle.py) | admission/install/source head·ACK/rollback을 read-only 검증하고 snapshot-CAS 불변 receipt로 결합·재검증; 회계 권한 없음 | `read_pilot_lifecycle_status`, `write_pilot_lifecycle_receipt`, `verify_pilot_lifecycle_receipt`, `main` |
| [agent/nri_s1_pilot_delete_journal.py](../../../packages/agent/src/gpu_platform_agent/nri_s1_pilot_delete_journal.py) | UID DELETE intent/reply와 cleanup evidence 불변 journal; status용 SQLite read-only open | `S1PilotDeleteJournal` |
| [agent/nri_s1_pilot_daemonset_cleanup.py](../../../packages/agent/src/gpu_platform_agent/nri_s1_pilot_daemonset_cleanup.py) | DaemonSet child/host cleanup과 runtime socket 보존, lease가 있으면 Restored/Original/current metadata를 요구 | `S1HostCleanupReader`, `verify_daemonset_cleanup` |
| [scripts/exact_artifact_files.py](../../../scripts/exact_artifact_files.py) | transfer/renderer 공통 owner-private parent/file·NOFOLLOW·single-link·bounded read 검사 | `private_fd`, `read_private` |
| [scripts/serve_exact_artifact.py](../../../scripts/serve_exact_artifact.py) | owner-private exact artifact를 immutable snapshot으로 고정해 TLS·bearer·bounded retry로 전송하고 ACK를204 전에 Prepared→Ready→AckCommitted/Failure hash-chain으로 fsync; ACK는 import/회계 권한 없음 | `ExactArtifactTransferReceipt`, `verify_transfer_receipt`, `ExactArtifactServer`, `prepare_server`, `main` |
| [scripts/render_nri_s1_secure_import.py](../../../scripts/render_nri_s1_secure_import.py) | current target·exact payload·digest helper를 CA/Secret/NetworkPolicy/Pod 4객체와 secret-free hash receipt로 결정화; create/import 권한 없음 | `load_target`, `render_plan`, `validate_plan`, `write_plan`, `verify_directory`, `main` |
| [scripts/nri_s1_secure_import_lifecycle.py](../../../scripts/nri_s1_secure_import_lifecycle.py) | exact plan/target/attempt/subject의 immutable lifecycle과 pinned transport 두 target snapshot·operator event-head CAS의 한 객체 create/reconcile/delete CLI; unknown POST 재전송 금지, node/GPU/회계 권한 없음 | `SecureImportLifecycleJournal`, `verify_transport_target`, `reconcile_create_response`, `create_next_object`, `delete_next_object`, `run_lifecycle_step`, `main` |
| [scripts/materialize_nri_s1_pilot_credentials.py](../../../scripts/materialize_nri_s1_pilot_credentials.py) | owner-only kubeconfig를 inherited descriptor로 읽고 two-round target·SelfSubjectReview 뒤 CA/token/private receipt를 새0700/0600 경로에 쓰며 stdout은 secret-free; expiry·mutation 권한 없음 | `materialize`, `verify_directory`, `main` |
| [scripts/generate_nri_s1_transfer_credentials.py](../../../scripts/generate_nri_s1_transfer_credentials.py) | exact RFC1918 endpoint용 bounded RSA2048 self-signed IP-SAN CA/private key/random bearer를 새 O_EXCL/fsync private path에 만들고 restart strict verify; 기존/부분 path 재사용·secret stdout·cluster mutation 없음 | `generate`, `verify_directory`, `main` |
| [scripts/nri_s1_secure_import_dryrun.py](../../../scripts/nri_s1_secure_import_dryrun.py) | secure-import4객체의 Prepared→target→intent/accepted→Complete private hash chain; 매 요청 current plan/target/subject/access/absence, unknown no-retry, Secret/UID 비보존, real CREATE 권한 없음 | `SecureImportDryRunJournal`, `run_dryrun`, `verify_receipt`, `main` |
| [scripts/verify_nri_s1_node_import.py](../../../scripts/verify_nri_s1_node_import.py) | exact plan+durable transfer ACK+lifecycle UID와 current import Pod terminal/log를 묶고 current privileged toolkit helper의 read-only ctr list/check로 node ref/content만 확인; O_EXCL/fsync receipt와 offline verifier, GPU·회계 권한 없음 | `verify_node_import`, `verify_node_import_receipt`, `main` |
| [scripts/render_nri_s1_no_hostpath_smoke.py](../../../scripts/render_nri_s1_no_hostpath_smoke.py) | node-import receipt+plan+target을 token/hostPath/GPU 없는 non-root/read-only trial Pod와 private exact plan receipt에 고정 | `render_plan`, `validate_plan`, `write_plan`, `verify_directory`, `main` |
| [scripts/nri_s1_no_hostpath_smoke_lifecycle.py](../../../scripts/nri_s1_no_hostpath_smoke_lifecycle.py) | smoke Pod create intent/UID current→terminal imageID/log→UID cleanup의 immutable head-CAS lifecycle; Unknown POST 재전송 금지, failure cleanup과 success 분리, node/GPU/회계 권한 없음 | `NoHostPathSmokeJournal`, `create_smoke`, `reconcile_create`, `observe_smoke`, `delete_smoke`, `run_step`, `main` |
| [scripts/probe_nri_s1_host_impact.py](../../../scripts/probe_nri_s1_host_impact.py) | current target/subject/pinned helper를 앞뒤 재검사하고 read-only `/host` exact stat3개로 socket·parent·journal-root 영향을 O_EXCL/fsync receipt에 고정; host/source/socket/GPU/회계 mutation·승인 없음 | `probe_host_impact`, `verify_host_impact_receipt`, `main` |
| [scripts/render_nri_s1_live_session.py](../../../scripts/render_nri_s1_live_session.py) | fresh source bundle·current target/host receipt·exact image/API CA를 SA/Secret/RBAC/NetworkPolicy/source-stage Job/native-sidecar session Pod 7객체와 redacted receipt에 고정; coordinator20초/gate5초/current RKE2 issuer audience 및 이미 실행된 세 legacy cleanup profile 검증 | `render_plan`, `validate_plan`, `write_plan`, `verify_directory`, `main` |
| [scripts/nri_s1_live_session_lifecycle.py](../../../scripts/nri_s1_live_session_lifecycle.py) | exact 7객체의 순차 create·응답 유실 reconcile/quarantine·stage/session terminal 원문·reverse UID cleanup을 owner-private SQLite hash-chain/event-head CAS로 수행; coordinator final 또는 독립 plan/decision/receipt+host `RecordRecovery` 전 session DELETE 금지, host/GPU/회계 권한 없음 | `LiveSessionLifecycleJournal`, `verify_transport_target`, `create_next_object`, `reconcile_create_response`, `quarantine_unknown_create`, `observe_stage`, `observe_session`, `record_session_recovery`, `delete_next_object`, `run_lifecycle_step`, `main` |
| [evidence/allocation_lifecycle.py](../../../packages/evidence/src/gpu_platform_evidence/allocation_lifecycle.py) | allocation/runtime generation 분리·capability ceiling | `check`, `natural`, `Capability`, `NodeScope`, `SourceRegistration`, `ClaimBinding`, `AllocationIdentity` 등 |
| [server/application/observations.py](../../../packages/server/src/gpu_platform/application/observations.py) | 중앙 관측 source/session/ingest | `ObservationService` |
| [server/application/observation_review.py](../../../packages/server/src/gpu_platform/application/observation_review.py) | 관측 검토·currentness·권한 | `ObservationReviewService` |
| [server/application/observation_archive.py](../../../packages/server/src/gpu_platform/application/observation_archive.py) | raw 보존/아카이브·정책 | `ObservationArchiveService` |
| [server/domain/serving_observation_bridge.py](../../../packages/server/src/gpu_platform/domain/serving_observation_bridge.py) | runtime-only O3 부적격 판단과 exact allocation/raw/current source를 기존 metering `usage()`로 재검증하는 순수 candidate projector; 직접 회계하지 않음 | `runtime_only_assessment`, `usage_candidate_assessment` |
| [server/adapters/postgres/serving_observations.py](../../../packages/server/src/gpu_platform/adapters/postgres/serving_observations.py) | user LWS rank와 보존 관측 원문/head의 불변 연결·usage 입력 및 stopped-group pinned provenance 현재성 재검사 | `ServingObservations`, `usage_candidate_inputs`, `release_candidate_sources_current` |
| [server/application/serving_observations.py](../../../packages/server/src/gpu_platform/application/serving_observations.py) | 현재 admin/ACL·deployment CAS·source/group lock·감사/멱등성 | `ServingObservationService` |
| [server/transport/serving_observations.py](../../../packages/server/src/gpu_platform/transport/serving_observations.py) | observation link 생성·조회·evidence export·철회 API | `register_serving_observations` |
| [server/application/invocation_recovery.py](../../../packages/server/src/gpu_platform/application/invocation_recovery.py) | 독립 호출 종료 수용; user backend 호환 여부 별도 확인 | `view`, `InvocationRecoveryService` |
| [server/application/recovery.py](../../../packages/server/src/gpu_platform/application/recovery.py) | DB restore/recovery mode 경계 | `RecoveryService` |

## 제한 kubeconfig·접근

| 파일 | 역할 | 주요 현재 symbol |
| --- | --- | --- |
| [server/application/access_leases.py](../../../packages/server/src/gpu_platform/application/access_leases.py) | 요청·승인·회수·현재 대상 권한 | `AccessLeaseService` |
| [server/application/cluster_sessions.py](../../../packages/server/src/gpu_platform/application/cluster_sessions.py) | provider/session/별도 audience | `ClusterSessionService`, `validate_cluster_signers` |
| [server/application/access_credentials.py](../../../packages/server/src/gpu_platform/application/access_credentials.py) | 단기 자격·현재 lease/epoch | `AccessGrant`, `AccessCredentialService` |
| [server/transport/kubernetes_reader.py](../../../packages/server/src/gpu_platform/transport/kubernetes_reader.py) | 제한 Kubernetes 호환 조회 | `GatewayView`, `GatewayCredentialRequest`, `status_response`, `discovery`, `validate_request`, `register_kubernetes_reader` |
| [server/transport/native_watch.py](../../../packages/server/src/gpu_platform/transport/native_watch.py) | watch와 현재 권한 | `NativeWatchResponse` |
| [server/transport/pod_logs.py](../../../packages/server/src/gpu_platform/transport/pod_logs.py) | 별도 log 경계 | `PodLogResponse`, `register_pod_logs` |
| [server/adapters/object_provider.py](../../../packages/server/src/gpu_platform/adapters/object_provider.py) | 승인 upstream·TLS/CA·SA·범위 | `private_read`, `ProviderConfig`, `permissions`, `KubernetesObjectProvider` |

## 교차 수정 순서

새 기능은 보통 `contracts/domain → port → PostgreSQL → application → transport → client → CLI → tests → docs/evidence` 순서로 검토한다.
모든 층이 반드시 바뀌는 것은 아니다. 기존 API로 해결되는 내부 동작 보완에 새 endpoint/테이블을 만들지 않는다.
client의 실제 호출은 [Client](../../../packages/client/src/gpu_platform_client/client.py), CLI root는 [main](../../../packages/cli/src/gpu_platform_cli/main.py)에서 확인한다.
의존 경계는 [test_boundaries_protocol](../../../tests/test_boundaries_protocol.py), 생성된 API는 [OpenAPI](../../../api/openapi.json)으로 점검한다.

## 시험 탐색

[05의 시험 행렬](05-test-runbook.md)에서 현재 티켓과 직접 연결된 시험부터 선택한다.
pilot 설치 core는 [test_pilot_deployment.py](../../../tests/test_pilot_deployment.py), 내구 install root는
[test_pilot_install_store.py](../../../tests/test_pilot_install_store.py), account 격리는
[test_pilot_service_accounts.py](../../../tests/test_pilot_service_accounts.py), host materialization은
[test_pilot_host_install.py](../../../tests/test_pilot_host_install.py), service reconcile은
[test_pilot_service_reconcile.py](../../../tests/test_pilot_service_reconcile.py), P3-D0 compiler는
[test_pilot_release_acceptance.py](../../../tests/test_pilot_release_acceptance.py)를 본다. 계약과 한계는
[pilot-deployment-core.md](../../design/pilot-deployment-core.md), [pilot-service-bundle.md](../../design/pilot-service-bundle.md),
[pilot-install-root.md](../../design/pilot-install-root.md), [pilot-service-account-bundle.md](../../design/pilot-service-account-bundle.md),
[pilot-release-acceptance-plan.md](../../design/pilot-release-acceptance-plan.md), 최신 실측은
[pilot-release-acceptance-plan-2026-09-21.json](../../evidence/pilot-release-acceptance-plan-2026-09-21.json)을 먼저 본다.
함수명/예외 code의 호출 지점은 `rg -n`으로 찾는다. 전체 repo grep 출력이나 모든 과거 status를 매번 모델 context에 넣지 않는다.
테스트 fixture에 주입된 synthetic runtime, fake source, 하드코딩 true를 live adapter의 사실 판정 코드로 복사하지 않는다.
