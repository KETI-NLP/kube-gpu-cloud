# 04 남은 필수 작업과 완료 판정

## 현재 바로 다음 — 2026-11-18 설치된 제어와 Spark 복구

Helm 호스트 설치와 mTLS relay를 Spark·workstation1에 적용했다. 두 노드의 GPU 없는 실제
kubelet 교체에서 원래 소켓과 자식 PID가 유지됐다. 양쪽 예약 전 S1과 같은 LWS `d04ab21e`의
두 멤버 연결까지 수용했다. Spark의 활성화 뒤 이전 kubelet을 요구하는 journal 현재성 오류를
확인했다. 중앙 중지는 접수됐다. 운영자가 Spark에서 원래 drop-in을 보존·철회한 뒤 Kubernetes에서
Ready와 heartbeat, 원래 경로 보존 기록과 같은 LWS·Pod 삭제를 확인했다.
[실제 실행 기록](../../evidence/kubernetes-host-relay-2026-11-18.json)

1. 해당 실행이 남긴 원래 journal과 중앙 `Unknown`을 대조해 공식 사고 처리를 마친다.
2. 같은 pidfd에 대해 실제 교체 종료를 확인한 뒤의 현재성 수정과, kubelet API가 없어도 원래
   경로를 되돌릴 수 있는 노드 내부 경로를 설치·수용한다.
3. SSH·sudo 입력 없이 새 한 LWS의 실행·종료·GPU 회수·정산을 정상 완료한다.

## 직전 — 2026-11-18 실제 멤버 보정과 제품 노드 제어

새 LWS `923a0983`의 관측기·발행기 준비를 실제로 확인했다. 첫 bind의 sandbox 메타데이터
거절은 원래 승인 manifest와 두 실제 Pod로 재현했고, 기존 전용 프로필을 선택하도록 고쳤다.
두 원래 SSH 종료와 S1을 사고 `95c2780a`에 보존했다. 양쪽 S1 실행 차단과 현재 장치 검증을
마친 뒤 독립 결정 `13b6721d`를 적용해 예약과 1,020μC 보류를 해제했다. 관측기·발행기 객체
22개와 해당 Job의 종료 Pod 2개는 로그를 보존한 뒤 UID를 대조해 정리했다.
[실제 실행과 보정](../../evidence/native-member-bind-2026-11-18.json)

1. Kubernetes API에서 시작한 요청을 kubelet 교체와 독립적인 제품 노드 에이전트에 연결한다.
   설치 시 Helm과 kubeconfig로 권한을 구성한다. 대상 노드·RuntimeClass 사전 검사와
   수신 bootstrap에 대한 설치 해시 검증과 노드별 호스트 실행 파일 생성은 구현됐다.
2. 후속 배치에서 사용자 SSH·sudo 없이 예약 전 S1부터 양쪽 GPU 호출, 원문/headACK,
   반환과 비영 정산까지 같은 LWS로 검증한다.
3. 같은 설치에서 P2 공식 사용자 여정과 P3 복원·고정 RC·전수 회귀를 수용한다.

## 직전 — 2026-11-18 사고 c9204add 복구 뒤 실제 실행

새 LWS `54356dbd`의 두 멤버와 source 등록을 확인했다. 기존 관측기의 노드별 고정 계정이 이미
존재해 새 관측기 Kubernetes 객체를 생성하기 전에 중단됐다. 이번 사고의 두 S1·종료 원문은
중앙 참조 `752bbfc1`로 보존했다. 원래 S1 두 개의 쓰기 차단, 실제 장치 검사, 독립 결정
`2b537e48`로 이번 사고의 예약과 보류가 해제됐다. 양쪽 예전 관측기의 종료 로그는 보존했고
충돌한 계정을 포함한 원래 Kubernetes 객체는 UID를 검증해 정리했다.
[실제 증거와 수정](../../evidence/native-observer-name-conflict-2026-11-18.json)

1. 새 승인 배치에서 같은 LWS의 두 노드 GPU 호출, 원문/headACK, 정상 반환과 중앙 비영 정산을 검증한다.
   정상 실행의 반복 운영자 입력을 줄이는 노드 제어 경로를 별도로 검증한다.
2. 같은 설치에서 P2 공식 사용자 여정과 P3 복원·고정 RC·전수 회귀를 수용한다.

## 직전 — 2026-11-18 정상 P1-O3 실제 수용 준비

사고 `765a42e9`는 원래 S1 쓰기 차단·두 source의 실제 장치 검증·별도 계정의 원자 결정 `1b0f690d`를 수용했다.
새 Draft `ea38a3ea`와 배치 `997571b5`는 운영자 CLI 사전 검사까지 통과했다.
[실제 복구와 준비](../../evidence/incident-765a42e9-originals-2026-11-18.json)

1. 새 운영자 TTY에서 Spark·workstation1의 예약 전 S1을 확인하고 같은 새 LWS의 실제 GPU 호출을 검증한다.
2. 같은 원래 SSH에서 원문/headACK와 정상 종료·재실행 차단을 확인하고 기존 중앙 비영 정산과 claim 반환에 연결한다.
3. 같은 설치의 P2 공식 사용자 여정과 P3 복원·고정 RC·전수 회귀를 수용한다.

## 직전 — 2026-11-18 원본 보존 뒤 사고 복구 준비

사고 `765a42e9`의 실제 S1 두 파일·원래 종료 응답과 exit0, 현재 동일 boot 및 GPU UUID를 확인했다.
공식 원문 참조 `99a39cd2`를 보존했고 기존 양쪽 release source 입력을 대조했다.
[검증](../../evidence/incident-765a42e9-originals-2026-11-18.json)

1. 승인된 두 원래 S1에 기존 공식 차단·쓰기 봉인을 적용하고 바이트를 재확인한다.
   기존 source의 적격 장치 결과를 보존한 뒤 별도 관리자의 현재 계획·장치 재검사와 원자 사고 결정으로 연결한다.
   결정 전 해당 GPU 예약·Credit 1,020μC 보류와 원래 attempt retirement·두 노드 격리를 유지한다.
2. 새 승인 배치에서 같은 LWS의 두 노드 사용자 GPU 실행·원문/headACK·반환·중앙 비영 정산을 검증한다.
3. P2 공식 사용자 여정과 P3 복원·고정 RC·전수 회귀를 수용한다.

## 직전 — 2026-11-18 기동 전 중단 복구와 P1-O3

같은 실제 운영자 세션의 Spark·workstation1 예약 전 S1과 같은 LWS 두 Pod의 배치를 확인했다.
PodList 항목 타입 처리와 중지 키 사전 검증을 수정했고, 다음 실행부터 두 원래 종료 기록을 내구 보존한다.
현재 사고 `765a42e9/AwaitingFencing1`은 원래 시도의 재실행을 차단하고 두 노드를 격리한다.
해당 배치의 GPU 예약과 Credit 1,020μC는 `Unknown`으로 유지된다.
[설계](../../design/native-pair-input-preparation.md) · [검증](../../evidence/native-s1-live-2026-11-18.json)

1. **P1-O3 중단 복구** — 배치 `2324685a`의 원래 S1·종료 원문과 현재 호스트·장치 식별을 먼저 확인한다.
   기존 기동 전 사고 경로가 요구하는 근거를 확보하고 독립 심사로 연결한다.
   이번 터미널의 확인 해시는 확인 결과로 보존하며, 원래 종료 artifact나 장치 재수용의 근거로 대신 제출하지 않는다.
2. **P1-O3 정상 실행** — 새 승인 배치에서 수정 CLI로 예약 전 S1부터 실제 PodList·관측기 두 개를 연결한다.
   같은 LWS의 사용자 GPU 호출·원문/headACK·실행 종료와 안전한 반환을 기존 중앙 비영 정산까지 검증한다.
3. **P2/P3** — 같은 설치의 공식 사용자 여정과 복원·고정 RC·전체 회귀를 수용한다.

## 직전 — 2026-11-18 새 구역에서 운영자 S1 준비

Spark와 workstation1의 현재 입력을 조립했다. 두 노드의 host impact를 새 구역 UID에 연결했다.
실제 새 구역 `215eb83f/Ready3`·정책 rev8과 새 실행 계정의 좁은 읽기 권한을 확인했다.
gateway·배치 `df2ed691/Approved1`·route 슬롯·webhook·실제 CLI 사전 검사까지 마쳤다.
관련 회귀는 2개 파일에서 125개를 수집해 모두 통과했다.
[검증](../../evidence/native-live-preparation-2026-11-18.json)

1. 개발 호스트의 운영자 TTY에서 두 노드의 SSH를 인증하고 예약 전 S1을 관측한다.
2. **P1-O3** 같은 LWS GPU 실행·원문/headACK·반환 증거·중앙 비영 정산을 확인한다.
   그 뒤 같은 설치의 P2 사용자 여정과 P3 복원·고정 RC·전체 회귀를 진행한다.

## 직전 — 2026-11-18 실제 구성과 동일 LWS 수용

관측기·단회 실행 자격 발급·현재 kubelet 조회를 원래 SSH를 유지하는 운영자 CLI에 연결했다.
관련 9개 파일의 고유 339개가 통과했다. 실제 API와 기존 두 helper를 읽어 현재 신원을 확인했다.
이전 구역은 Absent, 정책은 만료, 사용자 Draft는 미예약이다.
[설계](../../design/native-pair-input-preparation.md) · [검증](../../evidence/original-native-operator-2026-11-18.json)

1. 두 노드의 infrastructure·source·image와 host impact 입력을 구성하고 제품과 gateway TLS,
   실행 계정, 두 노드의 현재성을 운영자 CLI로 사전 확인한다. 같은 프로세스에서 sudo를 받을 터미널을 확보한다.
2. 실행 창에서 새 구역·정책 CAS·gateway 배치를 준비하고 실제 자격을 발급한다.
   양쪽 원래 SSH의 예약 전 S1을 확인하고 같은 driver에서 사용자 LWS를 시작한다.
3. **P1-O3** 같은 LWS GPU 실행과 두 노드 원문/headACK·반환 증거를 기존 중앙 비영 정산에 연결한다.
   이어서 P2 공식 사용자 여정과 P3 복원·고정 RC·전체 회귀를 검증한다.

## 직전 — 2026-11-18 실제 운영자 구성과 P1-O3

원격 root 선언과 같은 caller의 두 SSH·S1 세션 경로를 구현했다. Spark·workstation1의
설치 레이아웃, compute 라이브러리와 kubelet 환경을 실제 조회했다.
[설계](../../design/native-pair-input-preparation.md) · [검증](../../evidence/operator-native-session-2026-11-18.json)

1. 현재 설치에서 남은 infrastructure·source·image asset·관측기 입력을 확인하고 기존 자격 발급과
   새 kubelet 신원 확인을 운영자 터미널에 연결한다.
2. 실행 직전에 공식 API에서 새 유효 구역·정책 CAS·gateway 배치를 준비한다.
   운영자 TTY의 sudo로 같은 두 SSH를 인증하고 실제 예약 전 S1을 확인한다.
3. 같은 LWS의 GPU 실행·관측·반환·중앙 비영 정산을 수용한 뒤 P2 사용자 여정과 P3 복원·고정 RC를 진행한다.

## 직전 — 2026-11-18 실제 입력/운영자 명령→P1-O3 같은 실행 완결

[공식 template 작성·메모리 TLS](../../design/native-pair-input-preparation.md) · [검증](../../evidence/native-template-authoring-2026-11-18.json).
관련19전체768수집/실행/통과·신규41부분집합이다. 개인 template 작성과 loopback TLS 생성 코드를 공식 경로로 옮겼고,
기존 자원/보안/GPU mount/member compiler·pair·배타 출력/재시작 거절·원래 TLS와 중앙 회계 경로를 재사용했다.
실제 GET7은 이전 scope `4ebe7670/Absent104`·정책rev7 만료·같은 Draft1 미예약을 확인했다. 실제 쓰기/SSH/sudo/GPU는0이다.
합성 user-owned pin/로컬 TLS 통과는 실제 root-owned host 입력·S1·GPU 수용이 아니다. 전체 저장소 회귀는 이번에 실행하지 않았다.

1. 현재 root-owner 조건의 resource/kubelet/infrastructure·source/asset·관측 대상 입력을 기존 승인 경로에서 검증하고,
   메모리 자격/TLS와 같은 원래 caller/driver를 유지하는 실제 운영자 명령을 완성한다. 준비 `--author`를 실행 CLI로 보고하지 않는다.
   원래 owner 검사를 완화하거나 과거 template/packet/FD를 개발 사용자 pin으로 치환하지 않는다. 기존 sudo TTY를 사용한다.
2. 위 연결이 준비된 실제 실행 직전에 공식 경로로 새 유효 구역·정책 CAS·현재 gateway/배치를 준비한다.
   `Absent`의 Ready renew·만료 snapshot/과거 Unknown 재실행은 하지 않는다. 입력 준비 중 먼저 구역을 반복 설치하지 않는다.
3. **P1-O3:** 같은 원래 pair의 예약 전 S1→사용자 LWS GPU/raw/headACK/end/fence·기존 중앙 비영 정산/반환 및 지원P1을 수용한다.
   이어서 같은 설치 P2 API/CLI/worker 사용자 여정→P3 비영 복원·고정RC/전체 회귀로 첫 배포판을 마친다.
완료한 GPU-free 수명·사고 종결·변경 없는 source/설치는 반복하지 않는다. 첫 배포판과 실제 통합 수용은 아직 미완료다.

## 직전 — 2026-11-17 정상 원래 S1·GPU/비영 정산

[공식 입력 조립/준비 CLI·현재 FIRST](../../design/native-pair-input-preparation.md) · [검증](../../evidence/native-input-assembly-2026-11-17.json).
기존 template/asset/placement 검증과 원래 pair의 `bind_rows`를 재사용한 준비 전용 명령을 구현·관련17전체642수집/실행/통과(신규44부분집합)했다.
기존 helper의 FIRST 각1회에서 같은987/manifest/boot·현재 kubelet·빈 native root를 확인했고 workload/native 실행 계정을 분리했다.
**현재 입력 전체·실제 운영자 실행 명령/S1·GPU/비영 정산은 아직 미완료**다. 이 준비 도구로 실제 수용을 대체하지 않는다.

[gateway 실제 인계·설치 CLI/배치 수용](../../design/current-gateway-handoff-acceptance.md) · [검증](../../evidence/current-gateway-handoff-acceptance-2026-11-17.json).
새 `4ebe7670/Ready3`·정책rev7·기존 `01dd10f8/Draft1`·배치 `544fe580/Approved1`을 현재 gateway에 실제 연결·seal했다.
Pod2 Ready/restart0·설치 CLI TLS GET5·현재 배치/사용자 preflight·옛8 UID 조건 철회 후 검사를 수용했다. 관련12전체367수집/실행/통과·신규0이다.

후속 [관리/native 연결 보완](../../design/native-pair-input-preparation.md)·[검증](../../evidence/native-management-binding-2026-11-17.json)에서
`Current.native_current`를 기존 pair에 연결·관련15전체517수집/실행/통과(신규24부분집합)했다. 현재 GET5/metadata13에서 같은 scope/정책·미예약 Draft를 확인했다.
관리 조회가 실행 SA 인증/권한을 대신하지 않는다. 실제 native/S1/GPU·비영 정산과 전체 회귀는 아직이다.

1. **현재 scope/정책 기한(2026-11-18 12:23:32 KST)**과 기존 승인/배치를 확인하고, 새 FIRST에 맞는 독립 template/resource/kubelet/infrastructure·source/asset/관측·operating TLS 입력 및 실제 운영자 명령을 완성한다.
   `management.native_current`를 사용해 같은 기존 pair/driver의 원래 두 SSH·현재 실행 신원으로 예약 전 실제 S1을 확보한다. sudo는 기존 운영자 TTY다.
   gateway 인계/권한 설치·GPU-free 수명·사고 종결을 반복하지 않는다. 기한 경과 시 Ready 재승인과 Absent 신규를 구분하고 과거 FD/token을 채택하지 않는다.
2. 같은 새 실행의 사용자 LWS GPU/raw/headACK/end/fence→기존 중앙 비영 정산·예약/hold/claim 반환과 남은 지원P1을 실제 수용한다.
3. 같은 설치 P2 사용자 여정→P3 비영 복원/RPO·RTO·고정RC/최종 전체 회귀로 첫 배포판을 마친다.
이번 과거 `/tmp` 제어 이력10개 해시 복원은 현재 native 권한이나 DB 복원/RPO·RTO 수용이 아니다. 새 실제 GPU/정산·전체 회귀는 아직이다.
위 P1→P2→P3가 기존 첫 배포판 종료 조건이다. 완료한 기반 구현을 반복하거나 선택 기능을 추가하지 않으며,
실제 통합 수용 전 근거 없는 완료율·완성 날짜 또는 “시험만 남았다”는 표현으로 축소하지 않는다. 아래는 이전 이력이다.

## 직전 — 2026-11-15 준비한 구역의 실제 gateway·GPU/정산

[실제 새 구역·보존·기한](../../design/fresh-user-scope-acceptance.md) · [검증](../../evidence/fresh-user-scope-acceptance-2026-11-15.json).
scope `ae62a1b8/Ready5`11객체·제한 worker 권한4·원래 TLS 목적지3·정책rev6·`01dd10f8/Draft1`을 실제 준비했다.
원래 worker UID/spec 복귀·gateway2 UID/spec·기존12개 실행/quota/사용자 노출을 대조했다. 관련13전체361수집/실행/통과·신규0이다.

1. **현재 scope/정책 기한(2026-11-16 00:13:15 KST)을 재확인**하고 기존 closed-scope 인계/유지보수/복귀 도구로 gateway를 새 구역에 실제 연결한다.
   이미 설치한11+4+3객체·같은 계획/원장은 재생으로 대조하며 새 구역을 이유 없이 복제하지 않는다. 기한 경과 시 Ready 재승인과 Absent 신규 생성을 구분한다.
2. 새 Draft의 현재 배치/route·관측/operating TLS·노드 선언을 기존 pair/driver에 연결한다. 같은 원래 수명에서 예약 전S1→사용자 LWS GPU/raw/headACK/end/fence·기존 비영 중앙 정산·반환 및 지원P1을 수용한다.
3. 같은 설치 P2 사용자 여정→P3 비영 복원/RPO·RTO·고정RC/최종 전체 회귀로 첫 배포판을 마친다.
새 실제 GPU/정산·전체 회귀는 아직이다. 완료한 GPU-free 수명·사고 종결·변경 없는 설치/source 회전을 반복하지 않는다. 아래는 당시 이력이다.

## 직전 — 2026-11-13 유효 실행 구역·같은 원래 S1/GPU

[현재 API/입력 연결](../../design/native-pair-input-preparation.md) · [검증](../../evidence/native-pair-input-preparation-2026-11-13.json).
양쪽 기존 packet 계약을 sudo/SSH 전에 검사하도록 연결·관련20전체688수집/실행/통과했다. 신규20은 부분집합이다.
실제 공식 GET9성공/1NotFound에서 scope3개 Absent·활성 engine0·정책rev5 만료·기존12개 ExecutionUnknown을 확인했다.
NotFound는 배치/engine profile ID 종류 혼동이며 새 권한 요구가 아니다. 실제 GPU·예약·정산/DB 변경0이다.

1. 실제 실행 시 기존 공식 API/worker로 **새 유효 scope**를 준비하고 기존 gateway의 현재 구역·제한 접근을 연결한다.
   정책 CAS·새 미예약 사용자 Draft·배치/route·관측/operating TLS·현재 노드 선언을 같은 실행 입력으로 묶는다.
   Ready 전용 renew로 Absent를 되살리거나 TTL을 임의 연장하지 않는다. 과거 Unknown/token/FD는 재사용하지 않는다.
2. 공식 pair/기존 driver의 원래 수명에서 예약 전 실제 S1→같은 LWS GPU/raw/headACK/end/fence→기존 비영 중앙 정산·반환과 지원P1을 수용한다.
   이미 수용한 GPU-free SSH/kubelet 시험·사고 종결·변경 없는 설치/source 회전을 반복하지 않는다. 기존 sudo TTY를 사용한다.
3. 같은 설치 P2 사용자 여정→P3 비영 복원/RPO·RTO·고정RC/최종 전체 회귀로 첫 배포판을 마친다.
권한/현재성·CAS/멱등성·불변 이력·원자 회계를 유지하며 아래 당시의 유효 Draft/Ready scope를 현재 사실로 반복하지 않는다.

## 직전 — 2026-11-12 현재 native 선언·예약 전 S1 연결

[정상 SSH native/pair 구현·경계](../../design/native-ssh-pair-handoff.md) · [검증](../../evidence/native-ssh-pair-handoff-2026-11-12.json).
완료한 양 노드 GPU-free 수명은 반복하지 않는다. 새 native child의 기존 capability/NNP 축소와 같은 caller의 두 SSH/pending→기존 driver 연결을 구현했다.
관리자 신원/진단 namespace를 native 실행 신원/namespace로 그대로 쓰지 않고 현재 입력 선언에서 별도 바인딩한다.
관련19전체668수집/실행/통과·신규44부분집합이다. 현재6조회/명령 compile만 실제 확인했고 root 축소·native/S1·GPU/정산은 아직이다.
실제 sudo/자격 발급·host/서비스/GPU·DB 변경0이며 접속 매개변수는 실행 가능한 packet이 아니다.

1. 현재 새 Draft/profile/route·observer/operating TLS·현재 노드 선언으로 native 입력을 완성하고 공식 pair 어댑터/기존 driver에 연결한다.
   기존 운영자 TTY와 현재 관리 신원을 사용하되 native ServiceAccount를 분리한다. 과거 token/packet/진단 owner·retired FD를 재생하지 않는다.
2. 같은 원래 수명에서 예약 전 실제 S1→사용자 LWS GPU/raw/headACK/end/fence·비영 중앙 정산과 예약/hold/claim 반환·남은 지원 P1을 수용한다.
3. 같은 설치 P2 사용자 여정→P3 비영 복원/RPO·RTO·고정RC/최종 전체 회귀로 첫 배포판을 마친다.
새 권한 승인이나 완료한 수명·사고 종결/변경 없는 source·설치 회전을 반복하지 않는다. 아래는 이전 이력이다.

## 직전 — 2026-11-12 정상 같은-ID GPU·비영 정산

[양 노드 실제 수명 수용·다음 범위](../../design/kubelet-ssh-actual-acceptance.md) · [검증](../../evidence/kubelet-ssh-actual-acceptance-2026-11-12.json).
Spark→workstation1 단회 시험은 두 원래 SSH/peer·기존 agent/containerd·새 kubelet·내구 종료 inventory를 대조해 실제 수용했다.
후속 읽기에서도 같은 신원/새 PID·3노드 Ready·제품7 Ready·Longhorn10 healthy다. 추가 sudo/신호/GPU/DB 쓰기0이다.
관련17전체624수집/실행/통과·신규7부분집합으로 인증→기존 native pair 연결을 검사했다. 전체 회귀/실제 GPU 수용과 구별한다.
새 native transport 매개변수2개만 로컬 준비했으며 실행 가능한 packet/운영자 명령은 아직이다. 진단 수명을 native owner로 채택하지 않는다.

1. 현재 새 Draft/profile/route·기존 observer/operating TLS·노드 입력을 결합해 같은 원래 SSH 부모/두 startup·예약 전 S1을 확보한다.
   완료한 인증·GPU 없는 수명 시험/사고 종결·변경 없는 설치/source 회전을 반복하지 않는다. 비밀번호는 운영자 TTY만 사용한다.
2. 같은 실행의 사용자 LWS GPU/raw/headACK·실제 end/fence·비영 중앙 정산·예약/hold/claim 반환과 남은 지원 P1 다중노드/장애를 수용한다.
3. 같은 설치 P2 사용자 여정→P3 비영 복원/RPO·RTO·고정RC/최종 전체 회귀로 첫 배포판을 마친다.
첫 배포판은 미완료다. 아래의 실제 수명 대기는 이전 이력이다.

## 직전 — 2026-11-12 실패 단계가 보존되는 새 단회 실제 시험

[실제 원인 구분·안전 진단·보존](../../design/kubelet-ssh-failure-diagnostics.md) · [검증](../../evidence/kubelet-ssh-failure-diagnostics-2026-11-12.json).
원래 시도는 중단됐고 당시 정확한 예외 원인은 미기록이다. 현재 기존 SSH/명령 길이·sudo prompt/reader는 정상 확인됐다.
실제 비밀번호·control/신호 frame·서비스/GPU/DB 변경0인 별도 진단이다. 상위 권한을 요구하거나 과거 효과 부재를 꾸미지 않는다.
기존 조건을 유지하고 phase·안전 오류·인증 상태·불변 failure 기록을 CLI에 연결했다. 원래 output/attempt는 보존한다.
최종 관련16전체617수집/실행/통과·신규22부분집합이다. 보존35DB 비기동·보호자료/이전 audit58·원래 실패3파일을 확인했다.

1. 현재 metadata로 만든 새 단회 명령에서 실제 Spark→workstation1 kubelet 수명·원래 응답/종료·현재 상태를 수용한다.
   기존 소비한 명령을 재생하지 않고 실패하면 기록한 단계로 분석한다. 비밀번호는 운영자 TTY만 사용한다.
2. 정상 같은-ID GPU/raw/headACK/end/fence·비영 정산·지원 P1→같은 설치 P2 사용자 여정→P3 비영 복원/RC·최종 전체 회귀다.
첫 배포판은 미완료이며 아래는 이전 이력이다.

## 직전 — 2026-11-12 GPU 없는 kubelet 한정 실제 수명

[구현·운영 명령·현재 대상/영향/복구](../../design/kubelet-ssh-survival-probe.md) · [검증](../../evidence/kubelet-ssh-survival-probe-2026-11-12.json).
운영자 결과에서 양 노드 sudo/root READY·native 미송신/예상 exit1을 확인했다. 이 인증 확인을 다시 요구하지 않는다.
현재 정확 agent/containerd/kubelet·boot/부모와3노드 Ready/Longhorn10 healthy를 읽기 전용으로 확인했다.
별도 GPU-free session·기존 원래 SSH/내구 응답/종료 검사·단1회 pidfd 신호/원래 감독자·containerd 불변 관측을 로컬 구현했다.
실제 새 재시작/GPU/정산·전체 저장소 회귀 수용은 아직이다. 새로운 상위 권한/전체 서비스 재시작/회계기는 없다.
관련15전체595수집/실행/통과·신규41부분집합이며 후보 결과를 더하지 않는다. 보호자료/보존35 비기동을 확인했다.

1. 준비된 새 단회 운영자 명령을 Spark→workstation1 순서로 실행해 실제 kubelet 한정 수명·두 원래 응답·종료 inventory·전후 현재 상태를 수용한다.
   비밀번호는 운영자 TTY만 사용하고 기존 소비한 plan/output을 재사용하지 않는다. 첫 노드 불명확/미준비면 다음 신호 없이 중단한다.
2. 정상 같은-ID GPU/독립 raw/headACK/end/fence·비영 정산·지원 P1을 기존 중앙 경로로 수용한다.
3. 같은 설치 P2 사용자 여정→비영 복원·고정RC/최종 전체 회귀 P3를 마무리한다. 아래는 이전 이력이다.

## 직전 — 2026-11-12 준비된 운영자 명령 결과·실제 독립 제어 수명

[공식 CLI·입력·결과 해석](../../design/operator-ssh-control-handoff.md) · [검증](../../evidence/operator-ssh-control-handoff-2026-11-12.json).
기존 transport와 terminal reader를 native bootstrap 없는 단회 확인 CLI에 연결했다. plan SHA/현재 권한·UID/boot·기존 자격을 재검사한다.
현재 클러스터 validate-only 2회/metadata8조회 통과·SSH/sudo/서비스/GPU/실제DB 변경0이다. 두 노드의 기존 키 경로를 쓰는 운영자 명령을 준비했다.
관련14전체554수집/실행/통과·신규38부분집합·전체 저장소 회귀는 아직이다. 원래 child terminal이나 실제 GPU 수용은 아니다.

1. 저장소가 있는 개발 호스트의 운영자 TTY에서 준비된 명령을 실행한다. 비밀번호는 터미널에만 입력하며 같은 output/attempt를 자동 재시도하지 않는다.
2. 그 결과와 현재 정확 kubelet/서비스·DB/Rancher/스토리지 영향·원복을 고정해 GPU 없는 같은 원래 SSH 재시작 생존/응답/종료를 수용한다.
3. 정상 같은-ID GPU/독립 raw/headACK/end/fence/비영 정산 P1→같은 설치 P2→비영 복원/RC/최종 전체 회귀 P3다.
root SSH/NOPASSWD/상위 kubeconfig 승인을 다시 요구하거나 rke2-agent 전체 재시작으로 대신하지 않는다. 아래는 이전 이력이다.

## 직전 — 2026-11-12 터미널 sudo의 원래 실행 인계·실제 독립 제어 수명

[현재 계약](../../design/operator-terminal-sudo.md) · [검증](../../evidence/operator-terminal-sudo-2026-11-12.json).
운영자 sudo UID0/같은 boot/agent active는 양쪽 확인됐다. agent의 새 SSH sudo-n은 각1회/비밀번호 필요다.
관리 방식은 확정했으며 더 높은 kubeconfig·root SSH·NOPASSWD/새 키를 요구하지 않는다.
기존 SSH transport의 명시적 terminal reader/challenge/READY·같은 pending 경로와 실패/철회/경쟁을 로컬 구현했다.
관련13전체516수집/실행/통과·신규47부분집합이다. 실제 인증/원격 공급/재시작·GPU/비영 정산 수용은 아니다.

1. 준비된 원래 installer를 운영자 터미널에서 실행하도록 인계한다. 비밀번호는 터미널에만 입력하며 채팅/파일로 받지 않는다.
2. 현재 정확 kubelet PID/부모·기존 서비스/DB/Rancher/스토리지 영향/원복을 고정하고 GPU 없는 같은 원래 SSH 생존·응답/종료를 수용한다.
   rke2-agent 전체 재시작은 이 시험의 대체물이 아니다. 실패/timeout은 같은 handle만 관측한다.
3. 정상 같은-ID GPU/raw/headACK/end/fence/비영 정산과 지원 P1→같은 설치 P2→비영 복원/RC/최종 전체 회귀 P3다.
이번 실제 서비스/GPU/DB 변경0이며 첫 배포판은 미완료다. 아래 관리 방식 미확정/승인 대기는 과거 이력이다.

## 직전 — 2026-11-08 실제 독립 제어 수명 수용

2026-11-12: [명시 승인된 root SSH id 조회 결과](../../evidence/approved-root-id-2026-11-12.json).
두 노드에 각1회 시도했고 모두 인증 거절/exit255다. 원격 id 실행/UID 확인0이며 다른 키/계정/sudo/helper로 재시도하지 않았다.
아래 승인 대기는 해소됐다. 현재 필요한 입력은 **이미 쓰는 허용된 관리 접속 방식 또는 기존 키 파일 경로**다.
root 로그인 정책/키 등록 변경·서비스 재시작은 승인 범위에 없어서 수행하지 않았다. 비밀값은 채팅에 받지 않는다.
확정 뒤 현재 환경/영향/원복을 다시 확인하고 GPU 없는 실제 제어 수명→정상 P1→같은P2/P3를 진행한다.
이번 새 pytest0·이전 결과 미합산·실제 GPU/DB 변경0이다. 아래는 이전 이력이다.

**현재 차단:** [관리 실행 경로 감사](../../evidence/management-execution-blocker-2026-11-08.json).
같은 선행조건이 f589212f/e3784d9d/83c00f55 세 증분 동안 미확정이며 독립 제어/내구 응답/검사·필수 P2 조립은 완료했다.
기존 두 SSH 계정은 UID1000, sudo는 비밀번호 필요다. 별도 root 조회는 안전 검토에서 미실행이며 재탐색/다른 helper로 우회하지 않는다.
기존 root SSH id-u 조회만의 명시적 승인 또는 이미 허용된 비대화형 관리 실행 수단이 필요하다. 새 키/계정·상위 kubeconfig를 요구하지 않는다.
새 시험/원격 동작0이며 실제 GPU 없는 수명 수용 전 새 사용자 GPU를 실행하지 않는다. 아래250/469는 이전 결과다.

[필수 조회 계획 공식화·운영 명령](../../design/executor-read-install-plans.md) ·
[이번 검증](../../evidence/executor-read-install-plans-2026-11-08.json): 기존 member/infrastructure 두 계획8객체를 같은 입력으로 렌더하고
기존 owner 설치/재개/철회를 재사용하도록 공식 순서를 연결했다. 로컬 관련10전체250수집/실행/통과·신규23부분집합이다.
durable 비-/tmp 출력과 실패/경쟁·재개/원자 회계 보존을 검증했으며 실제8권한 설치는 반복하지 않았다.
현재 metadata132행에서 Spark Rancher2/Longhorn14·현재 제품5개 workstation1 배치를 확인했다. Secret/exec/host/서비스/DB/GPU 변경0이다.
P2 독립 준비만 진전했으며 아래 실제 P1 우선 순서는 같다. 관리 실행 수단·kubelet 한정 영향/원복→실제 GPU 없는 수명 수용이 다음이다.
기존 접근 거절을 우회하거나 Rancher를 옮기지 않는다. 아래469는 직전 후보 결과이며250과 합산하지 않는다.

[최신 상태](../../design/status.md) · [재시작 검사·운영 방법](../../design/retained-installer-stream-inspection.md) ·
[검증](../../evidence/retained-installer-stream-inspection-2026-11-08.json).
원래 입력 전달 전 stream claim·응답 목록/terminal 결합과 공식 읽기 전용 검사 CLI를 구현했다.
최종 관련12전체469수집/실행/통과·신규48부분집합이다. 집중98/이전94·465/직전421을 합산하지 않는다.
불완전/변조 원문·경쟁·재시작을 로컬 검증했으며 과거 metadata를 실행/반환/정산 권한으로 바꾸지 않는다.
이번 원격 변경0·실제 SSH/kubelet 수용은 아직이다. 기존 sudo/root 조회 미수용을 우회하지 않는다.

1. 명시된 관리 실행 수단과 실제 kubelet 대상·DB/Rancher/스토리지 영향·원복을 확정한다.
2. 같은 새 원래 SSH 프로세스에서 GPU 없는 재시작 전후 현재성·생존·내구 응답/terminal·재시작 검사 결과를 수용한다.
   실패/timeout은 같은 handle을 관측하고 새 child/adoption/재전송으로 대체하지 않는다.
3. 그 전 새 사용자 GPU 없이 정상 같은-ID GPU/독립 raw·headACK/종료·차단/비영 정산·지원 P1→같은 설치 P2→P3/비영 복원·RC·전체 회귀다.
완료한 사고/설치/source/driver 회전과 로컬 검사를 이유 없이 반복하지 않는다. 아래는 이전 증분이다.

## 직전 — 2026-11-08 독립 제어의 실제 GPU 없는 수용

[최신 상태](../../design/status.md) · [구현·실제 접근 경계](../../design/kubelet-independent-installer-control.md) ·
[검증](../../evidence/kubelet-independent-installer-control-2026-11-08.json).
SSH 원래 Popen/pipe·응답 선보존을 기존 startup/port/paired 경로에 연결했다. 관련11전체421수집/실행/통과·신규50은 부분집합이다.
실제 SSH 두 계정 UID1000은 확인했지만 sudo 비밀번호가 필요하다. root SSH 조회 요청은 안전 검토로 미실행이며 우회하지 않는다.
새 키/권한·host wrapper·서비스/노드 변경·실제 kubelet/GPU 수용은 아직이다. c9fd 결정0f4366dc/Unknown 이력·기존 설치는 같다.

1. 명시적으로 허용된 관리 실행 수단을 확인한다. 새 root 계정/키나 더 높은 kubeconfig를 출시 조건으로 추가하지 않는다.
2. 같은 새 원래 SSH 프로세스의 실제 **GPU 없는** kubelet 재시작 전후 현재성·생존·응답/종료 원문을 수용한다.
   대상 kubelet·DB/Rancher/스토리지 영향·원복을 고정하고 기존 승인 범위와 대조한다. 실패/timeout은 같은 handle만 관측하고 재전송하지 않는다.
3. 그 전 새 사용자 GPU는 실행하지 않는다. 이후 정상 같은-ID GPU/독립 raw/headACK/종료·차단/비영 정산과 지원 다중노드·장애 P1,
   같은 설치 P2/필수 glue 공식화→비영 복원/RPO·RTO/고정RC·전체 회귀 P3다.
완료한 사고·로컬 구현·변경 없는 설치/source/driver 회전을 반복하지 않는다. 아래는 이전 증분이다.

## 직전 — 2026-11-08 kubelet 독립 제어 수명

[최신 상태](../../design/status.md) · [실제 사고 종결](../../design/incident-original-terminal-loss-disposition.md) ·
[검증](../../evidence/incident-original-terminal-loss-disposition-2026-11-08.json).
같은 c9fd는 실제 원래 S1 차단/봉인·기존 source 각4기록/자기4KiB·별도 계정의 공식 결정0f4366dc로 종결됐다.
예약GPU2/hold1,020μC·quota6만 반환했고 과거 Unknown/영구 retirement·정상 정산 false는 보존한다.
중앙 현재 namespace GET403은 기존 renderer의 named GET-only2개로 보완했다. source119/S1/제품/설치는 같다.
중앙CLI22 exit0/최초 GET 거절1·노드CLI20 exit0, 결정35테이블7변경/28동일·재생 추가 쓰기0이다. 새 pytest0·직전369 미합산이다.

1. **kubelet 재시작 독립 installer 제어 수명/응답 보존**을 구현한다. 로컬 연결 유실/부분 송신·경쟁·재시작·중복·철회·현재성과
   실제 GPU 없는 재시작 수명을 수용한다. 알려진 exec 거절을 argv 이름 변경으로 우회하지 않는다. 새 listener/host unit/자격 영향은 승인 범위와 대조한다.
2. 그 전 새 사용자 GPU를 실행하지 않는다. 이후 같은-ID 정상 GPU·독립 raw/headACK·종료/차단·비영 정산 P1-O2/O3와 지원 다중노드/장애 P1이다.
3. 같은 설치 P2 offline/TLS/분리DB/공식 API·CLI·worker·필수 개인 glue 공식화→비영 복원/RPO·RTO/고정RC·전체 회귀 P3다.
완료한 사고·봉인/probe/공급·source/driver 회전은 반복하지 않는다. 별도 계정은 독립된 사람이 아니다. 아래는 이전 증분이다.

## 직전 — 2026-11-08 같은 c9fd S1 차단·재수용·원자 결정

[최신 상태](../../design/status.md) · [실제 공급·참조](../../design/incident-original-terminal-loss-installed-supply.md) ·
[검증](../../evidence/incident-original-terminal-loss-installed-supply-2026-11-08.json).
8b005b68의 node987/67e6b327·중앙4 CAS/3 Ready·사용자 worker0과 설치본369수집/실행/통과를 수용했다.
같은 c9fd에 실제 mixed custody e530a2c6를 공식 보존/멱등 재생했고 event/audit/idempotency 각1행만 추가됐다.
GPU2/Credit1,020μC Unknown·격리/retirement·원래 이력은 유지된다. 실제 봉인/재수용/최종 결정은 아직이다.

1. **같은 c9fd/custody/S1**의 신규 FIRST 차단·실제 불변 봉인→기존 release source의 현재 자기 context/4기록→
   별도 기존 계정의 공식 원자 사고 결정을 수용한다. 참조/Pod 종료/전송 exit0·새 source로 과거 사용/반환을 소급 증명하지 않는다.
2. **kubelet 재시작 독립 제어 수명/응답 보존**을 로컬 실패/경쟁/재시작과 실제 GPU 없는 시험으로 먼저 수용한다.
3. 그 전 새 사용자 GPU를 실행하지 않는다. 이후 정상 같은-ID GPU·독립 raw/headACK·종료/차단·비영 정산 P1-O2/O3→
   지원 P1→같은 설치 P2(필수 glue 공식화)→비영 복원/RPO·RTO/RC·전체 회귀 P3다.
완료한 공급·접수·참조 보존·source/driver 회전을 반복하거나 선택 기능을 추가하지 않는다. 아래는 이전 증분이다.

## 직전 — 2026-11-08 유실 전용 경로의 공급·같은 사고 수용

[최신 상태](../../design/status.md) · [별도 계약·근거](../../design/incident-original-terminal-loss.md) ·
[검증](../../evidence/incident-original-terminal-loss-2026-11-08.json).
terminal 유실 custody와 완전한 원래 pre-FIRST 자료/현재 쓰기 차단에 한정한 판정을 기존 중앙 소비자에 연결했다.
기존 v1 종료 조건을 완화하지 않는다. HostIntent·runtime/청구·slot이 있으면 이 분기를 거절한다.
현재 실제 양 holder Failed/DeadlineExceeded는 종료/반환 증거가 아니며 Spark 원래 terminal은 미확인이다.
같은 c9fd 사고·중앙35·GPU2/Credit1,020μC Unknown/격리·retirement를 유지했다. 실제 공급/봉인/결정은 아직이다.
관련14전체파일369수집/실행/통과·신규48·실패/오류/skip/중복0이며 전체 저장소 회귀는 아직이다.

1. **검증된 변경 offline 공급→같은 c9fd 공식 복구**: 유실 custody, 원래 S1 launch 차단·실제 불변 봉인,
   기존 source의 현재 자기 context 결과, 별도 계정의 기존 원자 사고 결정을 수용한다.
   새 source/새 원문으로 과거를 소급 증명하거나 임의 SQL/timeout으로 해제하지 않는다.
2. **kubelet 재시작 독립 제어 수명/응답 보존**을 로컬 실패/경쟁/재시작과 실제 GPU 없는 시험으로 먼저 수용한다.
   종료가 유실된 같은 owner를 새로 생성/adopt하지 않는다. argv 음성 검사는 독립성 수용이 아니다.
3. 그 뒤 정상 사용자 GPU·독립 raw/headACK·양의 종료/차단·비영 정산 P1-O2/O3→지원 P1→
   같은 설치 offline/TLS/분리DB/공식 API·CLI·worker P2→비영 복원/RPO·RTO/고정RC·전체 회귀 P3다.
   선택 기능·불필요한 driver/reset/source 회전은 추가하지 않는다. 아래는 이전 증분이다.

## 직전 — 2026-11-08 terminal 유실 복구·재시작 독립 제어

[최신 상태](../../design/status.md) · [계약·실제/로컬](../../design/route-interruption-control.md) ·
[검증](../../evidence/route-interruption-control-2026-11-08.json).
같은 c9fd7a63의 inode/이력 보존과 단회 restore 뒤 kubelet 종속 exec 통신이 유실됐다.
새 kubelet/Ready/기본 endpoint는 확인했지만 Spark original terminal/kernel exit receipt는 미확인이다.
workstation1만 원래 정상 종료를 확인했다. AwaitingFencing·GPU2/hold1,020μC·격리/retirement는 유지하며 중앙35는 같다.
알려진 kubectl/oc exec의 예약/activation 전 거절·제한된 복구 도구를 구현했다.
관련12전체477수집/실행/통과·신규44, 별도 전송39통과다. 초기/중간/직전 수와 합산하지 않으며 전체 회귀는 아직이다.

1. **같은 사고의 terminal 유실을 다루는 공식 복구**: 원래 launch 차단·긍정적 kernel/cgroup 범위/종료·
   S1 불변 봉인·기존 source 재수용·기존 원자 사고 결정을 연결한다. 원래 terminal을 꾸미거나 임의 SQL/timeout으로 해제하지 않는다.
2. **kubelet 재시작과 독립된 installer 제어 수명/응답 보존**을 구현한다. 로컬 실패/경쟁/재시작/중복·철회 시험과
   실제 GPU 없는 재시작 수명으로 먼저 수용한다. argv 음성 검사나 더 높은 RBAC를 독립성 증거로 대체하지 않는다.
3. 사고 종결/독립 통신 수용 후에만 정상 GPU·비영 정산 P1-O2/O3→지원 P1→같은 설치 P2→비영 복원/RC·전체 회귀 P3다.
   선택 기능·불필요한 driver/source 회전으로 종료를 미루지 않는다. 아래는 이전 이력이다.

## 직전 — 2026-11-08 미확정 route 발행의 같은 원래 복구

[최신 상태](../../design/status.md) · [계약·실제/로컬](../../design/route-mount-activation.md) ·
[검증](../../evidence/route-mount-activation-2026-11-08.json).
새cafe3acd는 양 bind/전체 Ready3회를 통과했지만 첫 activate가 실패했다. 동일 holder의 다른 mount 간 link EXDEV18을 재현했다.
새 frame의 같은-mount 저장과 FAILED 응답을 구현·관련14전체파일536수집/실행/통과·신규31·새 `/tmp` PG 종료로 검증했다.
이전488 등은 미합산·전체 회귀는 아직이다. 이번 사고c9fd7a63은 접수/영구 retirement·node 격리만 완료한 AwaitingFencing이다.
원래 PID3585160/3585285·IO/S1·source119를 보존했고 Spark port는 거절 상태다. 이번 GPU2/hold1,020μC는 유지한다.
원래 프로세스 종료/route 원복/terminal custody·장치 재수용/최종 결정·정상 GPU/비영 정산은 아직이다.

1. **이번 같은 원래 실행의 미확정 발행/거절된 pipe에 대한 제한된 공식 원복·종결을 구현·시험·수용한다.**
   새 native 동작 없이 원래 process/IO·inode/route intent·현재 endpoint/kernel 객체를 확인한다.
   살아 있는 코드/port flag를 바꾸거나 재전송/adoption·pre-native terminal 억지 적용·임의 SQL/timeout 해제를 하지 않는다.
   이 case를 종결하기 전 새 GPU 실행을 하지 않는다. 기존 회계·현재 권한/CAS/멱등/불변 이력 경계를 유지한다.
2. 그 뒤 새 same-mount frame의 실제 활성화→같은 정상 GPU·독립 원문/headACK·긍정적 종료/차단·비영 정산 P1-O2/O3를 수용한다.
3. 지원 P1→같은 설치 offline/TLS/분리DB/공식 사용자 여정 P2→비영 복원/RPO·RTO/고정RC·전체 회귀 P3를 끝낸다.
   선택 기능·원래 자료 유실·불필요한 재공급/source/driver/reset으로 종료를 미루지 않는다.

아래는 이전 증분 이력이다.

## 직전 — runtime 경로 사전검사

[최신 상태](../../design/status.md) · [계약·실제 원인](../../design/runtime-path-preflight.md) ·
[검증](../../evidence/runtime-path-preflight-2026-11-08.json).
새6bb61cc1은 publisher/전체 Ready 뒤 잘못된 upstream RPC 선언으로 첫 bind가 거절됐고 사용자 GPU/정상 정산0이다.
host frame에서 template/daemon prefix·RPC·netns·유효 config 원문을 예약 전에 교차 검사한다.
관련13전체파일488수집/실행/통과·신규42·새 `/tmp` PG 종료다. 초기467/21오류·직전551/947은 미합산이다.
원래 종료/S1/source119·26UID 정리 뒤 이번 사고a0ecec30만 기존 공식 결정dacc5023으로 종결했다.
GPU2/hold1,020μC·quota6 반환·결정35테이블7변경/28동일·재전송 쓰기0·과거 Unknown/retirement·정상 정산 false를 유지한다.
별도 플랫폼 계정은 독립된 사람이 아니다. 완료한 과거 사고/공급은 반복하지 않는다.

1. 새 독립 author에서 `containerd.sock` upstream을 준비/해시/publish 전에 명시하고 양 packet을 예약 전에 검사한다.
   실패 packet은 수정/재전송하지 않는다. 같은 정상 실행의 실제 GPU·독립 원문/headACK·긍정적 종료/차단·
   비영 usage/release/원장/Credit/예약·claim CAS P1-O2/O3를 수용한다. 노드 재공급/source/driver/reset은 불필요하다.
2. 지원 다중노드 학습/LWS/ETA·실패/경쟁/재시작 P1 → 같은 설치 offline/TLS/분리DB/공식 사용자 여정 P2 →
   비영 복원/RPO·RTO/고정RC·전체 회귀/runbook P3를 끝낸다. 필수 개인 glue 공식화와 전체 회귀는 남는다.

아래 현재/다음은 이전 증분 이력이다. 맨 위와 최신 status를 우선한다.

2026-11-08 · 실제 중앙·gateway 코드 `3e2de0ec` / v0.829 후속 / DB schema068.
[현재 상태](../../design/status.md) · [현재 구현·실제 복구·다음](../../design/publisher-ready-pending.md).
[최신 검증](../../evidence/publisher-ready-pending-2026-11-08.json).
완료 순서는 **P1 실제 사용자 GPU·정산 → 같은 설치 P2 → P3 배포 수용**이다.
아래는 남은 수용 범위이며 기존 로컬 기능을 다시 구현하라는 목록이 아니다.

## 현재 바로 다음 작업

새 group4d051c61은 native 동작 전 publisher 준비의 관측 Ready 경쟁에서 중단됐고 정상 GPU/비영 정산0이다.
host 도구2개에서 효과 없는 같은 journal의 live nonterminal NotReady만 Pending으로 보완했다. 현재 권한/graph/deadline은 유지한다.
원래 frame/관측2개씩 exit0·S1 24,576바이트·source119·23UID 정리와 원래 local caller 종료를 확인했다.
이번 사고bfb57321은 기존 공식 사고/봉인·기존 source 자기4KiB·별도 계정 원자 결정2924f1ab로 종결했다.
해당 GPU2/hold1,020μC·quota6만 반환했고 과거 Unknown/영구 retirement·물리 반환/정상 정산 false는 보존했다.
관련12전체파일551수집/실행/통과·신규24·실패/오류/skip/중복0·경고4·581.82초·새 `/tmp` PG 종료다.
초기 fixture 오류/중단·집중24·직전947은 최종 통과에 합산하지 않는다. 전체 저장소 회귀는 아직이다.
노드제품a9bb9961/03531b09/986은 같고 재공급/source/driver/권한 변경은 없다. 과거/이번 S1·중앙 이력/보호자료는 보존한다.
정상 사용자 GPU·비영 정산은 아직0이다. 독립 recipe는 준비/해시/publish 전에 명시하며 실패 packet은 바꾸지 않는다.

1. **현재 설치본의 새 정상 사용자 GPU·비영 정산 P1-O2/O3**를 같은 실행 ID로 수용한다.
   Pending 보완의 실제 재개·독립 controller recipe·현재420초 기동/60초 사용·drain/자격/관측 예산을 대조하고 모든 bind/activate/start,
   독립 raw/headACK·긍정적 종료/차단·기존 usage/release/원장/Credit/claim CAS를 연결한다.
   완료한 사고·공급/source/driver는 반복하지 않는다. 권한 캐시/과거 packet 수정/Unknown timeout 해제는 없다.
2. 아래 지원 다중노드/학습/LWS/ETA·실패/경쟁/재시작 P1 → 같은 설치 P2(필수 개인 glue 공식화 포함) →
   P3/비영 복원/RC·전체 회귀를 끝낸다. 선택 기능은 추가하지 않는다.

## 직전 metadata 전송·공급 — 현재 작업 아님

기존 owner-private UDS proxy로 publisher의 새 metadata/권한 검사를 그대로 전송한다. 캐시/fallback/재시작은 없다.
실제 동일 검사3회2.365→0.468초·GET15/POST6·원래 FD 보존/자기 proxy 정리·중앙35 동일이다.
전체 Ready/GPU 속도 수용은 아니다. 관련10전체파일467수집/실행/통과·신규50·새 PG 종료이며 이전461은 미합산이다.
host 도구만 바뀌어 기존 노드986/양 native 폐쇄는 같고 재설치는 필요하지 않다. 아래 공급은 이미 완료한 배경이다.

세 false 생략 비교 수정의 제품a7c501d2·986 payload를 양 노드 새8bce3de6 경로에 offline 설치/준비했다.
설치본9전체파일365수집/실행/통과·새 `/tmp` PG 종료·모듈 위치/986해시·독립 FIRST를 수용했다.
소스365/신규44와 같은 사례로 합산하지 않는다. 임시4UID 정리·중앙35 동일·source119/S1/기존 설치/보호자료 보존이다.
이번 추가 GPU/예약/정산0·전체 회귀는 아직이다. 완료한 공급·최초 경로 준비·종결 사고는 현재 미완료 티켓이 아니다.

1. **P1-O2/O3: 같은 정상 사용자 GPU·비영 정산**을 수용한다. 새 설치본의 원래 paired 수명에 앞서
   준비→bind/activate/start→deadline/drain·자격/최대600초 관측을 함께 대조하고 기존 funded 모델의 필요한 사전 설정만 적용한다.
   metadata 표본을 전체 Ready/GPU 수용으로 외삽하지 않는다. 현재 권한/UID/source/raw/headACK·매 효과 새 검사는 유지한다.
   과거 시각 변경·권한 캐시·timeout 반환 없이 실제 GPU·긍정적 종료/차단·기존 usage/release/원장/Credit/claim CAS까지 수용한다.
2. 지원 다중노드/학습/LWS/ETA·실패/경쟁/재시작 P1을 끝낸다.
3. 동일 설치 offline/TLS/분리DB/migrate→owner bootstrap→check/공식 API·CLI·worker P2 →
   비영 복원/RPO·RTO/고정RC/전체 회귀·runbook P3를 끝낸다. 선택 기능과 불필요한 source/권한/driver 회전을 추가하지 않는다.

## 직전 제한된 거절 진단 — 현재 작업 아님

새 group7289250a의 실제 Ready43.168/41.626초·bind까지95.314초로 시간 감소를 확인했다.
그러나 기동 제한보다6.021초 앞선 첫 bind도 거절됐다. 시계 차이/템플릿 컴파일 검사만으로 원인을 확정하지 않는다.
정상 GPU/비영 정산0이다. 원래 실패의 고정 공개 위치 진단과 첫 bind 전 중복 Ready 제거를 구현했다.
매6효과의 새 전체 Ready·현재 권한/원문/headACK·두 교차 라운드와 Unknown 보존은 유지한다.
관련10전체파일382수집/실행/통과·신규21·새 `/tmp` PG 종료를 확인했다. 초기/보완 전363은 미합산·전체 회귀는 아직이다.
이번 사고c4555bf2만 기존 source/별도 계정 원자 결정36e92722로 종결했고 Unknown 이력/retirement·정상 정산 false를 유지한다.

1. **P1-O2/O3: 새 원래 packet에서 bind 거절 위치를 확인·보완하고 같은 정상 사용자 GPU·비영 정산을 수용한다.**
   완료한 source 회전·공급/native986/GET8·driver/reset·종결 사고는 반복하지 않는다.
   독립 raw/headACK·긍정적 종료/차단·기존 usage/release/원장/Credit/예약·claim CAS를 연결한다.
2. 지원 다중노드/ETA·실패/경쟁/재시작 P1 → 같은 설치 offline/TLS/분리DB/API·CLI·worker P2 →
   비영 복원·RPO/RTO·고정RC/전체 회귀·runbook P3를 끝낸다. 선택 기능을 추가하지 않는다.

## 직전 publisher 보완 — 현재 작업 아님

group80db9f99는 실제 새 NRI batch를 썼지만 준비161.047초 뒤 bind까지156.602초로 빨라지지 않았다.
start_before보다50.509초 늦었고 native activation/start·정상 GPU·비영 정산0이다. 원격 상세가 없어 단독 원인은 단정하지 않는다.
이번 사고1a830e7c만 기존 공식 source/별도 계정 결정8edbc8cf로 종결했고 과거 Unknown·retirement는 보존했다.
publisher 검사12→4회로 보완했으며 NRI4·두 교차 라운드·실제12 IO·현재 권한/subject·UID/head·원문/ACK와 매 효과 재검사는 유지한다.

관련11전체파일499수집/실행/통과·신규12, 새 `/tmp` PG 종료·보호자료/기존2,373 pin 보존이다.
초기 오류·예비39·직전449는 미합산이며 전체 저장소 회귀는 아직이다.

1. **P1-O2/O3: 이 publisher 보완의 실제 단계별 시간과 같은 정상 사용자 GPU·비영 정산**을 수용한다.
   원래 caller에서 전체 Ready의 단계별 시간도 남겨 실패 원인을 추측하지 않는다. 같은 실행의 독립 raw/headACK,
   긍정적 종료/차단·기존 usage/release/원장/Credit/예약·claim CAS까지 연결한다. 실제 개선은 아직 수용하지 않았다.
2. 지원 다중노드/ETA·실패/경쟁/재시작 P1 → 같은 설치 offline/TLS/분리DB·공식 API/CLI/worker P2 →
   비영 복원·RPO/RTO·고정RC/전체 회귀·운영 runbook P3로 종료한다. 선택 기능을 추가하지 않는다.
   완료한 사고·source 회전·native986/관측 이미지 공급·GET8·driver/reset은 반복하지 않는다.

## 직전 NRI 읽기 묶음 — 현재 작업 아님

새 group29ec9d89는 새 자격 수명과 긴 관측439/427초·NRI/publisher2의 현재 raw/headACK를 통과했다.
그러나 준비 이후 중첩 조회 약156초로 첫 bind가 start_before보다38초 늦게 거절됐다. native activation/start·GPU0이다.
이번 사고e029e362만 기존 원래 봉인·source 검증/별도 계정 원자 결정으로 종결했고 과거 Unknown·retirement는 보존했다.
현재 검사를 제거하지 않고 원래 NRI 중첩7회를 읽기 묶음의 전후2회로 줄였다. 두 교차 라운드/실제 파일·prefix IO,
현재 권한·UID/head·최종 graph와 매 native 효과의 새 검사는 그대로다. 실제 새 기동/시간 개선은 아직 수용하지 않았다.
관련10전체파일449수집/실행/통과·신규36과 새 `/tmp` PG 종료를 확인했다. 초기 오류·예비·이전426은 미합산이다.
전체 저장소 수집/회귀와 실제 새 장벽의 기동/GPU·정산은 아래 필수 작업으로 남는다.

1. **이 읽기 묶음을 쓰는 새 실행의 실제 기동 시간과 정상 사용자 GPU 결과**를 수용한다.
   같은 실행의 독립 raw/headACK·긍정적 종료/차단·기존 비영 usage/release·원장/Credit/예약·claim CAS까지 연결한다.
   완료한 자격 준비·native986 설치/GET8·관측 이미지·source 회전·종결 사고·driver/reset은 반복하지 않는다.
2. 지원 다중노드/ETA·실패/경쟁/재시작 P1을 닫고, 같은 설치 offline/TLS/분리DB·공식 API/CLI/worker 사용자 여정 P2,
   비영 원장 포함 복원·고정 RC/전체 회귀·운영 runbook P3를 수용한다. 선택 기능을 추가하지 않는다.

## 직전 관측 예산·이미지 공급 이력 — 현재 작업 아님

실제 groupba699ceb의 NRI2는 backend6443에서 Ready를 통과했지만 고정100초가 publisher/현재성 검사 중 끝났다.
GPU 기동0·원래 frame2 exit0/원문 보존·26 UID 정리 뒤 새 사고cfe56c54만 기존 source/별도 계정 결정으로 종결했다.
과거 사고·source119/S1·미측정 Unknown 이력은 보존했다. source 회전/driver/reset 문제로 되돌리지 않는다.
그룹 deadline+drain120초/최대600초의 관측/publisher 예산과 중첩 조회 종료 경쟁을 보완했고 관련10전체파일
426수집/실행/통과·신규38이다. 초기414의4실패/60 PG 오류는 별도 보존·미합산이다. 새 PG 종료·보호자료를 확인했다.

변경 NRI canary 이미지는 두 노드에 공급·캐시32 SHA/기존 이미지 보존·CPU smoke2/정확 UID10 정리를 완료했다.
중앙35테이블/source119/S1/GET8/route/보호자료는 같고 새 pytest0·직전426 미합산이다. publisher는 새 plan의
embedded code이므로 옛 publisher image150 때문에 교체가 필요하다는 이전 설명을 정정한다. 공급은 현재 미완료 티켓이 아니다.

아래 당시 자격 수명 대조는 위 새 실행에서 완료했다. 정상 GPU/정산은 계속 미완료다.

1. 새 원래 packet 자격 수명이 준비→그룹 deadline/drain을 포괄하는지 먼저 대조한다. 새 실행에서 실제 사용자 GPU
   계산·독립 raw/headACK·긍정적 종료/차단·기존 비영 usage/원장/Credit/예약·claim CAS를 한 번에 수용한다.
   원래 native 설치/GET8·종결 사고·관측 이미지·기존 source4를 불필요하게 재공급/회전하지 않는다.
2. 지원 다중노드/ETA·실패/경쟁/재시작 P1을 닫고, 같은 설치 offline/TLS/분리DB·공식 API/CLI/worker P2,
   비영 원장 포함 복원·고정 RC/전체 회귀·운영 runbook P3를 수용한다. 선택 기능은 추가하지 않는다.

## 직전 사고 종결 이력 — 현재 작업 아님

이번 group27becae2/attempt5000875d를 사고4e9388bb로 공식 접수하고 원래 bytes·현재 원래 root/불변 봉인·
실제 source 각4기록·자기 context4KiB/free/destroy를 기존 별도 관리자의 원자 결정에 연결했다.
GPU예약2/Credit보류780μC·연결quota6개만 반환했고 node quarantine을 해소했으며 원래 attempt는 영구 retired다.
미측정 이력 Unknown·물리 반환/정상 정산 false·기존 source119/기존·이번 S1을 보존했다. 이전 사고를 다시 열지 않았다.
중앙 CLI32개 중31 exit0/일반 사용자 관리자 조회 Forbidden1·노드 CLI20 exit0,35테이블 결정 delta7/보존28·
같은 키 재생/최종 조회 추가 쓰기0을 확인했다. 제품/시험 코드 변경·새 pytest 수집/실행/통과0·전체 회귀는 아직이다.
현재 다음은 **검증한 native backend/정확 egress를 쓰는 새 원래·관측 수명→같은 사용자 GPU/비영 중앙 정산**이다.
아래 이번 새 Unknown 유지/복구 대기는 직전 증분의 이력이다. 종결된 사고·probe·봉인·공급/GET8·driver를 반복하지 않는다.

## 직전 구현·실제 검증 이력

최신 frame의 실제 원래 S1/이미지 준비2개·예약 전 원문24,576바이트/정상 종료 뒤 SHA 보존을 수용했다.
같은 Draft 공식 실행 뒤 NRI stage2는 성공했으나 observer2가 최초 API TCP timeout/exit1에 종료했다.
native bind/activation/frontend·GPU/비영 정산은0이다. 종료 진단/boolean barrier를 보완하고 관련5전체파일
304수집/실행/통과·신규9·실패/오류/skip/중복0·경고4와 새 `/tmp` PG 종료·Ruff/format3·mypy2를 확인했다.
초기303통과/boolean 계약1실패와 최종 재검증은 별도 보존·중복 미합산이며 전체 저장소 회귀는 아직이다.
backend-only 정책의 CPU Pod2에서 양 노드 backend/Service TLS1.3·CA/IP SAN4연결이 통과했다.
원래 frame2 exit0·NRI lease 공식 원복/독립 stat·이번22 UID 정리/system quota0·source119/새·은퇴 S1을 보존했다.
공식 실행으로 중앙14테이블이 변경됐고 나머지21개는 같다. 이번 새 GPU2/Credit780μC Unknown은 유지한다.
**현재 다음은 이번 새 기동 전 중단의 공식 복구/독립 결정→검증한 backend API 목적지의 새 수명→정상 GPU/비영 정산**이다.
아래의 S1/예약0은 각 이전 증분 당시 기록이다. 이전 종결 사고를 다시 열거나 완료한 공급/GET8/driver를 반복하지 않는다.

이번 새 원래 bootstrap2개는 권한/읽기 전용 infrastructure 준비를 통과했으나 운영 TLS 파일명의
tmpfs writer 연결 누락으로 S1/예약 전 exit1에 끝났다. 정확한 PEM10개/각64KiB만 원래 writer에 연결했다.
관련7전체파일317수집/실행/통과·신규39이며 초기 TEST2실패/진단·예비는 별도 보존·미합산이다.
이번4UID 정리·quota0·Memory 자격/S1 부재·빈 native root·중앙35테이블 동일·source119/원래 차단을 보존했다.
installer frame은 packet으로 전송하며 노드986 payload는 같으므로 재공급/회전은 필요하지 않다.
다음은 최신 커밋 frame과 새 caller/attempt/stage로 예약 전 S1→같은 실제 GPU·비영 중앙 정산이다.
실제 새 S1/GPU/정산·지원 다중노드/장애 P1·동일P2·P3/전체 회귀는 남아 있다.

직전 원래 bootstrap2개는 새 실행 SA의 GET 누락으로 S1/예약 전 exit1에 끝났다.
기존 공식 member/infrastructure 렌더·같은 owner/current catalog로 GET-only8개를 설치했고
완료 재개 POST/DELETE0·실제 SA/TLS의 각34종 허용13/거절21·10 UID GET을 수용했다.
이번 임시4UID 정리·quota0·같은 미예약 Draft/배치/route·중앙35테이블 동일·source119/원래 S1 차단을 보존했다.
관련6전체파일 최종 고유150수집/실행/통과·신규0이다. 초기149통과/옛 AST1실패와 변경파일37 재검증은
별도 보존·중복 미합산이며 제품 검사를 완화하지 않았다. 실제 GPU/비영 정산과 전체 회귀는 아직0이다.
다음은 새 attempt/stage의 원래 수명·예약 전 S1→같은 실제 GPU·비영 중앙 정산이다.
완료한8권한/공급/사고/driver를 반복하지 않는다. P2에는 이 두 실행 계정용 GET-only 계획을 공식 설치 순서에 포함한다.

직전에는 제품5ec9cace/986파일의 두 노드 offline 공급·새85543c92 prefix의 layout/native root/seed/CNI 준비와
독립 FIRST/원본 보존 대조를 완료했다. 설치본23전체파일808수집/실행/통과·신규0이며 직전 소스808과 합산하지 않는다.
임시4객체 UID/RV 정리·quota0·중앙35테이블 동일이고 bootstrap/S1·GPU·예약/정산은0이다.
다음은 이 설치/준비 경로를 같은 Draft/profile/route·원래 paired/관측 수명·운영 TLS에 연결해 예약 전 S1→정상 GPU/비영 정산이다.
완료한 공급·최초 prefix 준비·사고/driver 작업을 반복하지 않는다.

직전에는 새 실행의 실제 입력·packet2·holder/TLS/route를 준비하는 도중 v4 반환 생산자의 원래 호출 통로 누락을
예약 전에 확인하고 구현했다. 기존 loopback mTLS/현재 권한·원래 Node/issuer·중앙 심사/claim을 재사용한다.
GPU·bootstrap/S1·예약은0이며 임시4객체 UID 정리/quota0·미예약 Draft/배치·중앙35테이블 동일을 확인했다.
새 route slot2는 다음 실행 준비로 보존했다. 당시 미완료였던 실제 공급/설치본 확인은 위 후속에서 완료했다.
관련23전체파일808수집/실행/통과·신규70을 수용했다. 환경 준비 오류와 같은 코드의 전체파일 재검증은
최신 검증에 구분했고 예비/중복은 합산하지 않았다. 전체 저장소 회귀는 아직이다.
다음은 같은 Draft/profile/route의 원래 수명과 예약 전 S1→정상 GPU/비영 정산이다.

직전에는 실제 CPU 중지/종료·제한 catalog10개·현재 runtime 복귀/seal을 완료했다.
새 API/worker는 Ready/restart0이며 옛 미사용 권한은 원래10개 중 잔존8개만 UID/RV로 철회했다.
같은 프로젝트/자원의 정책 기한 CAS4→5·새 Draft `7fc3769c`와 배치 `813ba17e/generation1`의 공식 검사를 수용했다.
CLI25명령 중24 exit0/예상 일반 사용자 Forbidden1이다. 최종35테이블 중29개는 동일하고
정책/새 Draft/intent/배치와 추가 audit/idempotency만 변경됐다. 기존 회계/Unknown·source는 그대로다.
제품/시험 코드 변경·새 pytest는0이며 이전321을 재가산하지 않는다. 같은2,372 pin과 보호자료를 대조했다.
다음은 위 새 실행의 원래 native/독립 관측 수명·예약 전 S1과 정상 GPU/비영 정산이다.

앞선 증분에서는 만료된 scope의 제한 후속 계보·CPU 중지 전용 모드와 새 구역 복귀 계약을 구현했다.
실제 원본으로 중지 계획을 준비하고 새 scope에 기존 TLS의 목적지3개를 설치했다.
정확 재생 추가 CREATE0·같은 UID와 중앙35테이블 불변을 확인했다. 이후 위의 실제 gateway 전환까지 완료했다.
[관련10전체파일321수집/실행/통과·신규53](../../evidence/gateway-closed-scope-successor-2026-11-07.json),
실패/오류/skip/중복0·pytest별 경고2·시험 pin2,372 불변·새 `/tmp` PG 종료다.
운영 도구6개 외 기존2,484 source pin과 보호자료를 보존했다. 전체 저장소 수집/전수·실제 GPU 호출은0이다.
당시 다음이었던 실제 CPU 복귀와 새 Draft/placement도 위에서 수용했다.
차단 철회·scope11객체·목적지3개·gateway 인계·권한 설치/철회를 새 작업으로 반복하지 않는다.

현재 [임시 차단 철회와 새 scope 수용](../../design/maintenance-exit-new-scope.md)을 완료했다.
원래2 UID 조건 철회·공식 종료 확인·서버 dry-run4개와 새 scope `348e6215/Ready5`의11객체,
이름 제한 GET/DELETE4권한·재생 추가0·원래 CPU worker 복귀를 실제 수용했다.
이전 scope는 승인 TTL 만료로 공식 정리된 Absent97이며 과거 계획/UID/이력은 보존했다.
[관련5전체파일164수집/실행/통과·신규0](../../evidence/maintenance-exit-new-scope-2026-11-07.json),
실패/오류/skip/중복0·경고2·새 `/tmp` PG 종료·2,490 제품 SHA 불변이다. 이전246과 합산하지 않는다.
이번 GPU 호출·전체 저장소 수집/전수는0이다. 다음은 기존 gateway의 새 scope 인계와 새 정상 GPU/비영 정산이다.

P1 시작 실패의 [공식 재시작 조회](../../design/admission-restart-inspection.md)는 로컬 후속 구현이다.
첫 HTTP 전 내구 신원과 원래 intent/응답·현재 API를 연결하지만 요청 재발행·호스트/FD 채택·보류 해제는 하지 않는다.
실제 보존29파일의 metadata 대조와 현재 실제 GPU·비영 정산 수용은 구분한다. 새 조회 도구 공급을 추가 GPU gate로 만들지 않는다.
[관련6전체파일246수집/실행/통과·신규43](../../evidence/admission-restart-inspection-2026-11-06.json),
실패/오류/skip/중복0·경고2·2,490 SHA·새 `/tmp` PG 종료다. 형식 보정/AST 동일 대조 후 TEST1 재검증은 미합산이다.
전체 저장소 수집/전수·설치본-only·새 실제 원격/GPU 동작은0이다.

## 완료한 P1-O3 R2 기동 전 중단 복구

제품985파일의 중앙·두 노드 offline 공급과 설치본795수집/실행/통과·신규0을 완료했다.
두 실제 source에서 원래 원문/root·immutable/EPERM·장치·자기 context4KiB/free/destroy와 각4기록·metadata 재생을 수용했다.
source119·원래 S1 24,576바이트/차단·기존 설치를 보존했고 GPU를 반복하지 않는다.
실제153,608바이트 요청의413을 좁은 HTTP 한도 수정으로 해결하고 중앙에 공급했다.
관련4전체파일 소스94수집/실행/통과·신규25와 설치본94수집/실행/통과·신규0은 같은 사례의 별도 검증이다.
이전795와도 합산하지 않는다.2,488 code SHA·Ruff/format5·mypy4·새 `/tmp` DB 종료를 확인했고 전체 수집/전수는 미실행이다.
동일 원래 journal/body/key를 GPU 재호출 없이 보존하고 현재 별도 관리자·CAS·멱등·기존 원자 회계/감사로 사고를 종결했다.
원래 GPU예약2·Credit보류780μC·quota6개만 반환했고35테이블 delta와 재생 추가 쓰기0을 확인했다.
과거 Unknown·grant·원래 attempt 영구 retirement는 보존했고 해당 node quarantine은 해소했다.
물리 반환/정상 측정 정산은 false이며 계정 분리는 독립된 사람의 심사가 아니다. 당시 유지한 guard2는
11월7일 위의 공식 철회로 종료했다. 이 철회는 반환/정산 권한이 아니다.

다음 개발·시험:

1. 공급/설치본 검증과 새 prefix 최초 준비·현재 실행 SA GET-only8개 연결/실제 허용·거부 검사를 완료했다.
   TLS-stage 수정과 실제 원래 S1/이미지 준비2개·원문24,576바이트를 수용했다. observer API timeout으로 중단한
   이번 group27becae2/attempt5000875d의 원래 S1·종료·source 이력에 대한 공식 복구/별도 관리자 결정을 완료했다.
   해당 사고/Unknown을 다시 처리하지 않는다. 검증한 native API backend/정확 egress를
   다음 새 명시적 관측/원래 수명에 사용해 같은 GPU·독립 raw/headACK·긍정적 종료/fence·비영 중앙 정산을 수용한다.
   완료한 S1/CPU TLS/원복·22 UID 정리·공급/GET8을 반복하거나 과거 packet/FD를 재구성하지 않는다.
2. 완료한 사고 접수/source 검증·HTTP 보정·보존/결정·파일 차단·source 회전·driver/reset/reboot를 반복하지 않는다.
   원래 attempt를 다시 실행하지 않고 정상 수용은 새 실행 ID로 수행한다.
3. 다른 Unknown에는 이 결과를 대입하지 않는다. 표식·참조·빈 이력·Pod/parent 부재·timeout은 반환 권한이 아니다.

## P1-O1 O2 O3와 V1 V2 실제 사용자 실행

기존 node/device/NRI·중앙 usage/release·원장/Credit을 사용한다. 진단 관측과 실제 allocation/fence 권위를 구분한다.
로컬 구현·이전 합성/CPU 시험·다른 실행의 부분 수용으로 아래 통합 수용을 완료 처리하지 않는다.

- P1-O1: 승인된 실제 실행 제어 경계와 독립 관측 source의 권위를 같은 사용자 LWS 실행에 연결한다.
- P1-O2: cluster/node/device·사용자 group/attempt/member/source 신원, epoch/철회·현재성, 내구 원문·head/ACK·
  유실/재전송·재시작을 같은 실행 수명으로 수용한다.
- P1-O3: 정상 GPU 계산·관측·실제 종료/재실행 차단·독립 반환 심사·비영 정산·예약/보류 반환을 같은 실행 ID로 완결한다.
- P1-V1/V2: 지원 실제 GPU/CPU 아키텍처·이미지 조합의 양 노드 학습과 LWS 추론, 결과 정확성·진척/ETA·기한·
  중지/drain·한 rank만 시작/장애·API/worker/agent 재시작·archive 실패/용량 부족·정리 중 권한 만료·중복 청구 방지를 검증한다.

미측정 ETA는 unknown이고 사고 종결은 정상 측정 정산이 아니다. 이미 완료한 기동 시간·예산 예약 코드를 재개발하지 않는다.

## P2 같은 설치의 설치와 사용자 여정

P2-R1 engine registry·R2 scope lifecycle·A1/A2 초기화/인증·D1 설치의 기존 구현을 재사용한다.
P1과 같은 설치/후보에서 다음을 실제 수용한다.

- 완전 offline 제품·의존·controller pin, TLS, process별 분리 DB 역할과 `migrate→DB-owner bootstrap→check`.
- 운영자 초기 구성→사용자/팀/프로젝트·quota/Credit→API/CLI 학습/추론→로그/상태/ETA→제한 자격의 발급·거절·철회.
- 중지·정산·재시작 복구, 호환 upgrade/rollback/uninstall과 데이터 보존의 경계.
- 개인 `.local` 어댑터에 숨은 필수 절차의 공식 도구 통합. 다른 운영자가 배포물과 runbook만으로 설치·사용·복구할 수 있어야 한다.

현재 중앙·gateway·새 비활성 노드 버전의 부분 공급은 전체 동일 cohort P2 완료가 아니다.

## P3-D0 V1 V2 RC 배포 수용

지원 노드·GPU/runtime·이미지·저장소·사용자/동시 작업 수·실행 시간·관측 보존·복구 목표를 고정하고 실제 시험한다.
동시 사용자와 quota/Credit 경쟁·API/worker/DB 장애·지원 upgrade 경로를 검증한다.
비영 사용량·원장·Credit·Unknown·관측 원문과 외부 source/key/epoch를 포함해 backup/격리 restore를 수행한다.
복원 뒤 과거 토큰·lease·Create/invoke·실행 부활과 이중 실행/차감이 없어야 하며 실제 RPO/RTO·한계를 기록한다.
후보 소스를 고정한 뒤 전체 회귀를 실행하고 배포물·설치/운영/복구 runbook·증거를 같은 후보로 정렬한다.
선택 UI·추가 GPU 지원·backing/firmware 연구·HA/SLA로 첫 배포판 종료를 미루지 않는다.

## 유지할 원래 상세 계약과 이력

이전12,234줄과 모든 티켓별 상세 산출물·시험·요구 추적은
[3f761794까지의 상세 계약과 이력](04-remaining-work-history-through-3f761794.md)에 bytes 그대로 보존했다.
여기서 요약한 필수 범위를 줄이지 않으며, 완료 감사에는 해당 상세 계약과 현재 사용자 목표를 함께 대조한다.
그 안의 역사적 다음 작업·미승인 표기를 현재 완료/승인 상태로 재사용하지 않는다.
SQL001..068·uv.lock·원본11·동결 자료·불변 이력·보존35DB 비기동을 유지하며 로컬 DB는 새 `/tmp` fixture만 사용한다.
