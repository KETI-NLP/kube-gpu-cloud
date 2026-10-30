# 예약 전에 같은 원래 실행 child의 이미지를 준비하는 경로

기준: `e9bb00aeb7a4c84f2f3cc0fbe9b2b8d35a04ab8e`, v0.829 후속, schema066.
날짜: 2026-10-31. [검증](../evidence/operating-pre-reserve-original-images-2026-10-31.json).
직전 [실제 두 노드 설치·캐시 수용](operating-native-cache-actual.md)에 이어 P1-O3/R2의 예약 순서를 보정했다.
이번에는 로컬 구현·설치본 회귀와 실제 노드 읽기 전용 사전검사까지 완료했다. 새931의 실제 노드 설치·GPU/LWS·정산 수용은 아니다.

## 쉽게 설명하면

GPU를 빌린 다음 큰 이미지를 검사하면, 프로그램이 시작하기도 전에 시작 제한 시간을 소비할 수 있다.
이제 **나중에 실제 프로그램을 담당할 같은 프로세스**를 먼저 만들고 이미지를 검사한다.
검사한 원래 객체를 그 프로세스 안에 그대로 보관하고, 실제 예약이 생긴 뒤 그 예약의 원래 FD와 현재 권한을 연결한다.
다른 프로세스의 “검사 성공” JSON을 믿거나 가짜 예약을 만들어 준비하는 방식이 아니다.
30초 시작 창과 선언된 60초 실행 제한, 기존 중앙 사용량·원장·Credit 경로는 변경하지 않았다.

## 구현 계약

`runtime_kubelet_images.py`의 `PreparedExecutionImages`는 원래 `SandboxImageApproval.from_archive`로
pause/application 두 이미지의 OCI 전체를 검증한다. 같은 PID·객체·archive incarnation·reference·architecture를 고정한다.
예약 뒤 실제 중앙 template의 이미지와 선택이 달라지면 거절한다. 승인 객체를 직렬화·복원·fork·재기준화하지 않는다.

`PreparedKubeletChild`는 고정 제품 진입점의 자기 Popen child와 원래 pidfd, 비공개 seqpacket을 보유한다.
NNP와 원래 E/P/I/B/A capability·boot·UID/GID·executable·cgroup·namespace를 검사한다.
준비 완료를 받은 뒤에만 기존 installer Ready를 보고하며, 오래 걸린 이미지 IO 뒤 bootstrap/current를 다시 검사한다.
예약 전 poll도 같은 child의 원래 이미지 객체를 검사한다. 검사 실패나 응답 유실에서 새 child나 새 승인을 만들지 않는다.

실제 member binding 뒤 기존 manager가 publication/manager/kubelet/primary/peer와 선택 observation FD를 SCM_RIGHTS로 전달한다.
동일한 FD pin을 검사하고 수신 측 번호만 바꾼다. 이미지 승인이나 native owner를 전달하는 계약은 아니다.
manager는 숫자 PID를 다시 열지 않고 준비 때부터 보유한 **같은 kernel pidfd를 dup**한다.
같은 child가 기존 `serve_original_child` → kubelet command → `OriginalGPUHostExecution`으로 이어지며 두 이미지 객체를 재사용한다.
현재 권한·실제 Group·중앙 template·NRI·원래 resource graph·CAS·Owned 복구·source와 회계 검사는 유지한다.

준비·FD 전달·run은 효과 전에 상태를 소비한다. 완료 응답이 불명확하면 재발행하지 않는다.
installer 입력 HUP는 준비 IO lock과 별개의 stop 경로로 자기 image-only child만 원래 pidfd로 중지할 수 있다.
run 전송을 시도한 뒤에는 image-only라고 가정해 버리지 않고 기존 bound manager/Owned 경로가 정리한다.
TERM 응답이나 timeout은 종료 증거가 아니며, 실제 kernel 종료도 GPU 물리 반환 증거가 아니다.
새 회계기·물리 반환 backend·권한 프로필·SQL·자동 Unknown 해제는 추가하지 않았다.

## 시험 결과와 실패 이력

관련 **43전체파일, 고유 1,569수집/1,569실행/1,569통과**다. 별도 새 오프라인 설치 환경에서도 같은 1,569개를 통과했다.
두 환경의 통과를 합산하지 않는다. 각 환경은 겹치지 않는 4개 전체파일 묶음이며 제외/skip·실패·오류는 0이다.
8개 묶음 모두 같은 4,613파일 SHA였고 전후 동일했다. 전체 **33,249는 수집만이며 전수 실행 0**이다.
이전 33,209 ID를 모두 유지했고 신규40은 이미지 child37·startup barrier3이다.

실제 로컬 OCI 검증·pidfd·SCM·fork 거절·동일 child 32회 현재성·경쟁/재시작 거절·원문/mode/inode/객체 변경·FD 누수와
준비 ACK/descriptor ACK 유실·run 전송 불명확·준비 중 HUP·초기 pidfd 실패·중지 응답 불명확을 시험했다.
manager의 긍정 metadata fixture는 기존 TEST first-envelope seam을 사용한다. native 쓰기는 기존 조건에서 거절되며 실제 GPU 수용 증거가 아니다.
로컬 DB가 필요한 시험은 새 `/tmp` fixture만 사용했고 각 최종 묶음의 잔여 PostgreSQL pidfile은 0이다. 보존35DB는 접근하지 않았다.

초기 전체파일 실행은 각 환경 1,566통과/3실패였다. TEST packaging 누락1과 수동 manager fixture의 새 기본 필드 누락2였다.
제품 의존성 대신 고정 TEST 도구29파일을 별도 환경에 보충했고 fixture에 `image_child=None`만 추가했다. 기존 단언/AST는 그대로다.
중간 비최종 실행은 source 1,566통과/3실패, installed 1,567통과/2실패였다. fixture2 외 source의 기존 unary 시험에서
`DEADLINE_EXCEEDED` 1회가 있었다. 원인을 확정하거나 숨기지 않았고 시간 조건을 늘리지 않았다. 이 실행은 중간 source 변경도 있어 최종 cohort가 아니다.
그 뒤 고정 소스/도구로 43파일 전부를 양 환경에서 재검증한 결과가 위 최종 1,569다.
개발 중 Conda/fixture mode/TEST helper 설정 실패·부분 통과, capsule 요약 TypeError·검사 map 비교 오류와 읽기 전용 pin 형식 오류도 private 기록에 보존했다.
완료한 AMD capsule은 요약 오류 때문에 재생성하지 않았다. 어느 실패도 실제 GPU/클러스터 장애로 표시하지 않는다.

Ruff/format10파일, 변경 제품·script7파일의 scoped mypy, diff 검사를 통과했다.
전체 프로젝트 mypy 통과는 아니다. 명시적 package map 검사에서 발견한 변경 없는 bootstrap-journal Optional 진단은 별개다.
양 아키텍처 native ELF 각3개를 원래 고정 source로 재빌드·931 payload closure와 대조했다. 직전 Go race297/일반137은 이력이며 이번 standalone Go 재시험 수는0이다.

## 전달물·실제 환경·보존

새 제품은 931파일 / `bd4e70b77a63112cbad41de97dcda2ec3b68bb6418b15dcdb7641410d892f158`다.
7개 제품 wheel·고정 runtime 의존성31개로 별도 설치했다. TEST packaging29는 제품 의존성/uv.lock 변경이 아니다.
각 v6 capsule은 원래45입력+manifest, bytes/mode·payload·native pair를 독립 검사했다.
공개 전달9artifact/manifest1개는 backup의 `.local/release-pre-reserve-images-bd4e70b77a63/`에 보존했다. 자격·키·DB dump는 없다.
새 예정 prefix는 `/var/lib/gpu-platform/runtime-pilot-bd4e70b77a63112cbad41de97dcda2ec`이며 **아직 노드에 설치하지 않았다**.

실제 workstation1/Spark의 현재 node/helper UID·boot·기존 pilot/worker를 읽기 전용으로 확인했다.
기존 archive는 원래9항목 identity가 일치했다. 이번 조회에서 수 GB archive의 full hash를 재검증했다고 표시하지 않는다.
두 helper의 hostPID와 자기 proc PID 일치, 새 prefix 부재, 옛 manifest 보존 및 설치만의 공간 계획을 확인했다.
기존 930/cbf579f8 cache·18c 설치·중앙41b8353f·gateway fa36542f·source/head/DB는 유지했다.
이전 다운로드 cache27 정리를 반복하지 않았고 새 host 쓰기·RBAC·서비스·노드 설정·GPU·중앙 DB 변경은0이다.

SQL001..066, uv.lock, 원본11·동결45, 직전 audit128과 그 이전163참조의 SHA를 재대조했다.
이번 audit174참조의 SHA는 검증 JSON에 있다. private 원문/자격은 공개 문서에 넣지 않는다.

## 다음 필수 P1-O3/R2와 첫 배포판 미완료 조건

다음 실제 묶음은 기존 승인과 현재 환경/용량을 다시 대조한 뒤 새931을 전용 경로에 공급하고,
같은 원래 image-only child의 실제 준비·현재성·정상 종료를 확인하는 것이다. 종료한 probe child를 다음 Group에 채택하지 않는다.
기존 완료 cold cache를 안전하게 보존·재사용할 경로를 먼저 대조한다. AMD에서 20GB base를 무조건 다시 만들지 않는다.
현재 설치만 들어간다는 관측을 전체 GPU 실행 공간 승인으로 확대하지 않는다.

**남은 native active 복사와 전체 LWS startup이 시작 창 안에 드는지는 아직 실제 미검증**이다. 이미지 full scan 순서 보정만으로 이를 완료 처리하지 않는다.
이후 완전 operating-v4 template·제한 executor GET·현재 권한·원래 live FD·실제 Group에서 같은 실제 GPU/LWS/TLS,
raw/archive/headACK/current·유실/재전송/재시작, 기존 원자 usage/release·원장·Credit 정산/claim·지원 다중노드를 수용해야 한다.
그 다음 동일 P2 설치/사용자 여정 → P3 배포·복구·운영/RC → 고정 최신 소스 전체 회귀다.
첫 배포판은 미완료다. 선택 UI·새 GPU·driver 교체·Rancher 이동·새 회계기·Unknown 강제 해제를 추가 종료 조건으로 삼지 않는다.
