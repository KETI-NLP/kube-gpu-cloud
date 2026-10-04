# Native State와 원래 PID 신원 연결

2026-10-04 KST, 기준 `8de48a5`, 개발 이력 v0.284다. P1-O3의 native 조회 경로를 기존 runtime guard와
signed dispatch journal custody에 연결했다. [최신 상태](status.md)와
[검증 기록](../evidence/native-runtime-state-v0284-2026-10-04.json)을 함께 읽는다.
실제 pilot GPU 집행이나 첫 배포판 전체 수용은 아직 완료하지 않았다.

## 구현 계약

`ScopedRunc.observe_state(on_state=...)`는 고정 container ID와 기존 binary SHA, sealed ELF, runtime root pin을
사용한다. 기존 `invoke("state")`는 stdout을 수집하지 않는 exit-code 전용 동작을 유지한다. 새 조회는 기존
node runtime의 bounded pipe reader를 공유하며 최대64KiB와 설정된 timeout을 적용한다. CLI process group
정리와 컨테이너 종료·GPU 반환은 다른 사실이다.

출력은 중복 키와 비유한 숫자를 거절하는 기존 JSON decoder를 통과해야 한다. container ID와 원래 bundle
경로가 일치해야 하며 `RuntimeState`는 ID, 상태, PID만 전달하는 frozen 객체다. created/running은 양의31bit PID,
stopped는 PID0을 요구한다. annotations, owner와 나머지 raw 출력은 반환하거나 예외에 포함하지 않는다.
없는 container, nonzero exit, timeout, 손상된 출력은 Unknown 조회 오류이지 absence·반환·해제 증거가 아니다.

읽기와 trusted consumer는 같은 기존 lease 안에서 실행한다. 준비 뒤 native 직전, 출력 수집 뒤, consumer 뒤에
현재 권한·소유를 재검사하며 clock은 native 직전 시점보다 뒤로 갈 수 없다. consumer는 typed State를 받아
`ProcessPin`으로 kernel PID 신원을 읽고 고정할 수 있다. consumer 반환 값은 버린다. consumer는 공개 API 입력이
아닌 provider 내부 port이며 권한을 변경하거나 최종 재검사 전에 결과를 게시해서는 안 된다. cooperating 철회
writer는 같은 custody를 사용해야 한다. OS의 비협조적인 PID 종료·exec·이동은 기존 ProcessPin 검사가 담당한다.

State는 journal Dispatch/Receipt를 추가하지 않고 저장 용량이나 Known 결과로 PID를 캐시하지 않는다. 재시작 뒤
같은 서명 key와 원래 target/custody로 이력을 확인하고 native State를 다시 읽는다. 새 journal engine, 중앙 권위,
원장, Credit 계산기, SQL이나 기본 live current provider는 추가하지 않았다. allocation/deadline/release/settlement
권한 flag는 모두 false다. 중앙 usage/release·회계와 Unknown 경로는 그대로다.

## 실제 개발 호스트 CPU 검증

기존 승인된 개발 호스트의 uid1000, runc1.3.5, user namespace, user systemd와 cgroup v2를 확인했다. 고유 rootless
CPU container1개와 user unit5개만 만들었다. 두 process가 서로 다른 process group에서 실행됐으며 기존45초
OS 기한에 원래 pidfd2개가 종료됐다. helper는 성공했고 종료 지연31,081us는 이번 단일 측정이지 SLA가 아니다.

Running State를 sealed runc로 읽어 같은 lease에서 실제 boot/start ticks/exe SHA/cgroup의 원래 PID를 고정했다.
기존 signed journal을 닫고 같은 key로 재개한 뒤 State를 다시 읽었다. 기한 이후 stopped/PID0을 확인한 조회까지
새 native State3회를 수용했고 journal State 기록 추가는0이다. 새 진단 key만 사용했으며 원래 source private key를
읽지 않았다. current reader는 이번 CPU 시험의 소유 파일만 확인하고 allocation/source/deadline 권한은 false,
launch_fenced는 true로 유지했다.

Create/Start는 기존 CPU probe의 직접 고정 runc 경로다. 이번 증거는 sealed State 연결이지 sealed Create/Start 또는
생산 node handler 설치 수용이 아니다. threaded leaf와 종료 뒤 events ENODEV19를 확인했으며 populated_zero는
null로 보존했다. stopped/PID0·pidfd 종료를 모든 generation/thread 또는 GPU 물리 반환으로 승격하지 않는다.
Delete 뒤 runtime root entry0과 정확한 unit5개 not-found를 확인했다. rootfs, 진단 journal과 Persistent timer stamp는
보존했다. 기존 host 정책·전역 서비스·cluster/node config·GPU·managed DB는 변경하지 않았다.

## 실제 pilot source 조회

2026-10-04T13:10:55.252085Z에 기존 주체·제품 namespace와 API Pod/Service UID·Ready·port-forward 권한을 확인했다.
기존 source bearer와 pinned CA/SNI의 HTTPS로 session을 GET만 조회했다. head16/hash와 Gap 상태, execution_enabled와
accounting_eligible=false가 유지됐다. 원래 signing key/Secret·등록·ACK·raw 원문에 접촉하거나 변경하지 않았다.
이 negative 현재성 증거를 CPU 진단 binding의 positive allocation/source 권한으로 연결하지 않는다.

## 시험과 다음 필수 작업

신규43개는 closed output, 엄격한 JSON/64KiB, PID·상태·신원 불일치, 실패/timeout, 읽기와 consumer 사이 철회,
clock regression, 동일 lease 경쟁, 재시작·fresh read·journal 용량·FD 정리·기존 State 호환성을 검증한다.
최종 관련17파일829건 수집/실행/통과, 실패/오류/건너뜀0·경고2·90.88초다. 전체6,649건은1.58초 수집만이며
전체 통과나 RC로 보고하지 않는다. 앞선190·826건 결과는 최종 수에 합산하지 않는다. 보존35DB는 기동/migrate하지
않고 DB 회귀는 새 /tmp PostgreSQL만 사용한다. SQL/lock63·원본11·동결45·원래 capture를 보존한다.

다음 P1-O3는 실제 allocation/source current reader와 같은 custody를 연결하고, node system-manager handler의
영향·권한·지속성·config/reload/rollback을 기존 격리 pilot 승인에 대조하는 것이다. sealed Create/Start의 bundle
FD 저장 경로도 실제 동작으로 확인해야 한다. 이어 GPU 장치 허용·직접 우회·단절·restart·manager/clock fault·모든
generation/thread 반환과 같은 사용자 LWS의 기존 비영 중앙 정산, 지원 GPU 다중 노드, 동일 설치 P2/P3와 고정 전체
RC를 수행한다. 완료한 ACK/설치/조회와 같은 승인 질문을 반복하지 않는다.
