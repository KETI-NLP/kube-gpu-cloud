# CPU 소비자 종료 양성·같은 프로젝트 후속 실행 범위 실제 수용

2026-11-01 · 기반 `f5e0f40d` · 개발 v0.829 후속 / schema066.
[검증 요약](../evidence/operating-scope-owner-successor-2026-11-01.json).

## 구현 계약과 경계

`scripts/pilot_cpu_consumer.py`는 기존 CPU scope-worker의 두 컨테이너를
namespace/Pod UID·node UID/boot·spec/image·CRI CID/PID·프로세스 시작 tick/cgroup으로 고정한다.
실행 중인 두 PID의 pidfd를 열고 CRI/시작 신원을 다시 검사한 뒤 `armed`를 발행한다.
호출자의 별도 승인된 CAS 뒤 두 커널 종료 이벤트가 모두 와야 `exited`다.
관측 기한120초는 실패 경계이며 timeout/누락을 종료로 바꾸지 않는다.
FD는 실패/경쟁/기한 경로에서도 닫는다. 신규 host 관측자 설치·신호·GPU 호출은 없다.

기존 hostPID helper의 `/host` 또는 그 안의 host Python `/`만 명시적으로 사용한다.
CRI 응답의 환경/자격은 helper 메모리를 벗어나지 않고 신원 필드만 반환한다.
CPU 자원/비특권/hostPath 없음·init 성공·두 컨테이너 상태를 검사한다.
복구 대상의 과거 재시작 수를 지우거나 최초 기동 restart0 조건으로 바꾸지 않는다.
복구 후 새 Pod의 Ready/restart0·원래 Deployment/전체 spec 검사는 기존 도구를 재사용한다.

DB 표본은 원래 분리 역할·CA/SNI `verify-full`·SSL을 확인하고 새 읽기 전용 트랜잭션에서
같은 역할의 자기 외 연결과 Ready/Claimed scope command를 읽는다.
연결 종료/SQL 수정/회계기는 만들지 않는다. 두 PID 종료와 연결/명령0을 함께 확인한다.
이 결과는 해당 CPU 소비자 전환만의 증거다. 자손 전체·임의 프로그램 종료나 GPU 물리 반환,
fence 권한·Unknown 해제·비영 사용량 정산의 증거가 아니다. 저장한 표본도 현재 권위를 대신하지 않는다.

## 실제 pilot 결과

현재 인증 `user-25cp2`·세 노드 Ready·workstation1의 같은 UID/boot를 확인했다.
기존 승인 helper의 hostPID와 이미지/UID를 대조했다. helper에는 Python이 없었으므로
기존 host Python을 사용했으며 설치/권한/노드 설정 변경0이다.
긴 공개 코드를 argv로 보낸 첫 진단은 nginx414로 원격 실행 전 실패했다.
같은 공개 코드만 stdin으로 전달해 정상 확인했다. 자격을 helper로 전달하지 않았다.

원래 scope-worker만 UID/RV/전체 spec dry-run→CAS `1→0`으로 일시 중지했다.
실제 product PID43457과 refresh-route-token PID13175의 pidfd 종료를 확인했다.
원래 역할의 TLS 읽기 전용 표본은 자기 외 연결 **1→0**, active scope command0이었다.
API Pod 부재/replica0만으로 종료를 선언하지 않았다. intent는 효과 전에 fsync하고
비공개 backup 마운트에도 보존했다. 응답 유실 시 자동 재전송하지 않는 절차를 유지했다.

같은 프로젝트 `13be347a-2db3-466e-b022-12c1f1a77752`에서 정상 설치 gpuctl plan/apply를 실행했다.
후속 scope는 **`3a782eca-9c7a-46f7-9ed7-f19b078d6199` / Ready revision3**,
namespace는 **`gpu-platform-p-13be347a-3a782eca9c7a` / UID `a5e8e020-fb34-48c2-a202-c23fd6e02273`**다.
정책3의 원래 허용 자원/노드/저장소 범위·만료 **2026-11-02 07:29:46.695297 UTC**를 유지했다.
원래 scope는 Absent134/기존 TTL/불변 이력 그대로다. 새 project/tenant·TTL SQL 편집은 없다.

기존 공식 owner의 UoW/lease/승인 재검사 경로가 **GET12/POST11/DELETE0**으로 생성·Ready를 수용했다.
각 Kubernetes 효과 전 pause/boot/현재 신원을 추가 확인했다.
기존 named worker 접근 도구로4개를 생성했고 현재 owner/UID 대조 replay는 **POST0/DELETE0**이었다.
원래 Deployment UID/전체 spec으로 CAS `0→1` 복구·generation6·새 Pod
`4b185f59-0375-4a43-be20-e92b24077b3f`의 두 컨테이너 Ready/restart0을 확인했다.
그 자체 projected 자격 SSR1/SSAR10은 **4허용/6거절**, 자격 반출0이다.

최종 공식 API/CLI는 새 Ready3/11Ready·원래 Absent134·같은 Draft1/정책3·6quota 예약0·
Credit 가용1,000,000/held0/charged0을 확인했다. 이번 grant/정책 변경0이다.
설치 gpuctl **9실행/9성공**, 공식 owner/접근8명령 성공이다.
독립 GET으로 새11/권한4 UID와 body를 대조하고 기존 handoff 코어에 실제 값을 연결했다.
기존 parent를 유지하고 향후 engine TLS Secret/Role/Binding3개의 목적지만 바꾸는 계약을 확인했으나,
그3개 생성·gateway 전환·새 설정 활성화는 아직 하지 않았다.

## 시험·진단 한계·보존

관련 **6전체파일 175수집/175실행/175통과**·신규 CPU36·중복/실패/오류/skip0이다.
실제 로컬 pidfd와 새 `/tmp` PostgreSQL/TLS, 합성 CRI를 사용했다.
잘못된 UID/boot/image/CID/cgroup·PID 재사용·기한·GPU/권한/host mount·init 누락·
DB 역할/CA/SNI·열린 트랜잭션·잔여 연결/명령을 거절한다.
같은4,715파일 SHA·실행 exit0·잔여 임시 PG0·Ruff2/mypy1(import 추적 제외) 통과다.
초기23은 중간 소스 기록이며 최종175에 더하지 않는다.
전체33,847은 옛6ead 이력이고 이번 소스 전체 수집/전수는 수행하지 않았다.

첫 독립 조회는 scope 전용 projection 함수를 worker RBAC에 잘못 적용해 거절됐다.
둘째는15 UID 검사를 통과한 뒤 bundle 디렉터리 인자를 파일로 전달해 로컬에서 거절됐다.
기존 named-access 소유 검사/로더 계약으로 바로잡았고 모두 읽기 전용·변경0이었다.

진단 중 비공개 bundle 전체 한 줄을 도구 출력으로 요청한 실수도 기록한다.
저장된 이번 대화의 잘린 출력에는 비공개 키/DSN10후보의 전체 값 또는 앞80문자 일치가0이었다.
비밀을 재출력/커밋하지 않았다. 잘리기 전 출력의 백엔드 보존은 미검증이며,
이를 전역적인 노출 없음 또는 배포 자격 수용으로 확대하지 않는다.
기존 배포 전 자격/로그 보존 점검에서 이 기록을 함께 확인한다.

독립 audit **164참조**, SHA `5f577aa89efbe436a96fa187085316657b5c4b7b47d09bbef1d636dbf591e89b`다.
제품933/3ab·SQL001..066·uv.lock·원본11/동결45·보존35DB·직전94참조·원래 두 설치 원장 SHA를 보존했다.
DB/PVC·다른 worker·host/GPU·기존 Unknown/회계 수동 변경0이다.

## 다음 필수 개발·시험

**P1-O3/R2:** 새 scope의 현재 승인/만료/예산을 재검사하고 원래 gateway의
route/catalog 목적지와 engine3개 CREATE 계보를 연결한다. 보존본·완료 CAS/후속 세대·
catalog 소비자 현재성·실제 gateway CPU/DB 종료·새 UID 설정 활성화·유실/no resend/replay를
공식 어댑터/CLI로 완결한다. 방금 완료한 scope 생성/권한 설치는 반복하지 않는다.
이후 실제 source/raw/archive/headACK/current/재전송·GPU/LWS·독립 allocation/fence 심사·
기존 중앙 비영 정산/다중노드→동일 설치 P2 여정→P3 장애/복구/고정 RC 전수다.
CPU 복구에 Credit 양성 gate나 선택 기능을 추가하지 않는다. 첫 배포판은 미완료다.
