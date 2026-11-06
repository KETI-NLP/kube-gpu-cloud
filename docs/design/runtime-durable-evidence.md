# 원래 실행 기록의 내구 저장 경로

2026-11-06 · 기반 `2c6b7740` · 중앙 `f6f4b9d8` / schema068 유지.
[현재 상태](status.md) · [검증](../evidence/runtime-durable-evidence-2026-11-06.json).

## 실행 전 기록의 저장 위치

기존 원래 installer transport·paired driver·serving sequence·scheduled observer factory와 admission은
출력 경로를 `/tmp`로 제한했다. 원래 native/관측 기록을 내구 저장소와 연결하려면 불필요한 이 제약을
제거해야 한다. 기존 release bundle의 임시 출력 계약은 그대로 두고, 이 다섯 실행 경로만 공통
`runtime_evidence_directory`를 사용하도록 연결했다.

호출자는 실제 운영에서 보존·백업할 저장소의 절대 경로를 명시한다. 도구는 canonical 경로·symlink
거절·소유자 전용0700 부모와 출력, exclusive 최초 생성, 원래 device/inode/owner/mode를 검사한다.
기존 `/tmp` 사용은 호환하되 필수 저장소로 강제하지 않는다. child와 부모를 fsync한 뒤에만 생성이
끝난다. 파일의 기존 exclusive 쓰기와 fsync도 유지한다. fsync만으로 실제 RPO나 백업 성공을 주장하지 않는다.
관측 노드별 하위 디렉터리에도 같은 생성기를 사용해 source material을 만들기 전에 부모 entry를 fsync한다.

네 원래 controller는 현재 PID/thread·원래 객체/port 정책과 함께 출력 경로와 pin을 고정한다.
경로 교체·유실·mode 변경·symlink나 다른 입력으로의 변경은 외부 조회/부작용 전에 거절한다.
admission도 원래 reserve intent를 저장하기 전과 기록 저장 뒤에 출력 pin을 다시 검사한다.
현재 권한·CAS·멱등·원자 회계와 기존 API 호출 순서는 바꾸지 않았다.

기존/부분 출력은 지우거나 수리·채택하지 않는다. 생성 응답 유실·fsync 실패·프로세스 재시작은
같은 이름의 재생성/자동 재전송을 허용하지 않는다. 저장된 transcript는 원래 FD/Popen·source·GPU
권한을 재구성하는 수단이 아니다. 원래 살아 있는 프로세스와 pending 응답은 별도로 유지해야 한다.
자격 발급·전달 목적지·호스트 seed·DB/PVC·source 원문은 이 보정에서 변경하지 않았다.

## 실제 양 노드의 원래 시작 입력

같은 Draft/profile과 source-bound 기존967파일 설치를 유지했다. 현재 boot에 bpffs 경로가 없음을
먼저 확인하고 기존 `OriginalRuntimeLinkMount`의 boot별 최초 설치를 두 번 수행했다. 승인된
hostPID/Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root/RW platform-parent 범위다.
빈 filesystem과 `original` 디렉터리만 만들었고 BPF 프로그램/link/pin·GPU·daemon·서비스 동작은 없다.
각 실제 설치 영수증을 보존하고 임시 CPU Pod2/정책2를 UID/RV 조건 정리·quota0을 확인했다.
별도 읽기 전용 helper가 같은 원래 mount ID·inode·빈 항목을 다시 검증했다. 이는 runtime 권한 채택이 아니다.

현재 FIRST·kubelet/configz·GPU 인프라 신원과 기존 archive/root pin을 대조해 template2개를 조립했다.
같은 허용 사용자 이미지 두 아키텍처 ref를 선택했고 native journal 키·현재 source 입력·boot별
bpffs·원래 route를 결속했다. 전체 packet 정책을 실제 설치 UID0에서 두 번 순수 검증했다.
아직 원래 image child의 전체 OCI 검증·native 시작·S1 journal·GPU 계산은 수행하지 않았다.

기존 helper에서 NRI socket·부모·원문 journal root를 노드별 stat3개로 확인하고 현재 자신의
ServiceAccount용 Kubernetes Service/CA·control-plane EndpointSlice를 대조했다. 소켓 연결·소유권
변경·source 생성·socket lease·자격 발급은 없다. 기존 NRI 이미지2개의 전체 layer/config SHA와
현재 모듈32개씩도 메모리에서 대조했다. image import·추출·실행은 하지 않았다. 이는 위 사용자
application image의 원래 child 검증이나 실제 관측 연결을 대신하지 않는다.

현재 workstation1의 `nvidia-persistenced`는 systemd GET에서 failed/MainPID0이다. 과거 private 수집기가
항상 active라고 가정해 원래 시작 전에 실패했다. 제품 계약은 이미 실제 참여자1..3개를 허용한다.
서비스를 시작하거나 예외 권한을 만들지 않고 실제 선언의 W1 2개/Spark 3개만 사용했다. 뒤에 새로
장치 FD를 가진 프로세스가 생기면 원래 kernel/FD/current 검사가 계속 적용되며 이 조회로 제외하지 않는다.
과거 stdout의 고정3개씩/완료6개 표시는 실제 선언의 합계5개와 구분해 보정 기록을 보존했다.

## 시험과 실패 기록

실제 비 `/tmp`의 자기 전용 디렉터리에서 생성·fsync·동시 최초 생성·symlink/권한/교체/유실·
부분 생성과 재시작 거절을 시험한다. 네 controller 모두 같은 내구 경로를 사용하고 디렉터리 교체를
외부 IO 전에 거절하는지 확인한다. 실제 로컬 API/새 `/tmp` PostgreSQL로 admission의 같은 intent·
중복 호출 방지·reserve 전 기록 유실 시 POST0을 검증한다. CPU/합성 native 응답은 실제 GPU 권한이 아니다.

최초 새 시험은 sequence의 policy 계산 시점을 root/pin 초기화 뒤로 옮기기 전에 fixture4개가 오류로
중단됐다. 이를 보정한 예비193·신규18 통과를 최종 고정 실행에 더하지 않는다. 실제 인프라 수집의
active 가정 실패와 기존 intent 이름 충돌도 보존하며 native 시작·GPU 연산을 재시도한 기록으로 바꾸지 않는다.
NRI 읽기 전용 준비 wrapper의 kubectl bytes/JSON 해석 오류1개도 stat 전 보정했다. 권한을 확대하지 않았다.
관측 하위 디렉터리의 부모 fsync 추가 보정 때문에 이전484수집/333실행을 자기 TEST PID의 SIGINT로
중단했다. 해당 결과는 최종 통과에 합산하지 않는다. 관측 timeout이나 native 프로세스 종료가 아니다.

관련11전체파일은 **486수집/실행/통과**, 실패/오류/skip/중복0·경고4였다. 이후 새 시험 fixture가
미리 만든 `.local` 디렉터리를 요구하지 않도록 자기 임시 경로만 저장소 아래로 옮겼다. 해당 전체파일
18수집/실행/통과·경고2를 재검증했다. 최종 수용은 변하지 않은 공통468+최종 새 파일18의
**고유486·신규20**이며, 두 실행의 실제 case 실행504회를 고유 시험 수로 더하지 않는다.
각 실행의 source 전후는 일치하고 최종2,468 SHA 전체를 대조했다. 두 실행 사이에 바뀐 것은
재검증한 시험 fixture 한 파일뿐이다. Ruff/format8파일·mypy6파일(`follow-imports=skip`)도 통과했다.
경고는 TEST client의 폐기 예정 API2건과 다중 스레드 TEST의 fork2건이다. 실제 native fork 권한이 아니다.
이번 전체 저장소 수집/전수 실행0이며 과거35,652는 수집만이다. SQL001..068/lock·원본11/동결45/내구92와
보존35DB 비기동·기존 CPU pilot 스크립트를 유지한다.

## 다음 필수 실행과 시험

완료한 layout/키/CNI·boot별 빈 bpffs 최초 설치와 source 회전은 반복하지 않는다. 다음 P1-O3/R2는
검증한 같은 packet과 내구 경로를 원래 paired parent/child·관측 수명에 연결하고, 예약 전 S1 기록을
확보한 뒤 같은 GPU 정상 계산→원문/head/ACK→실제 종료·재실행 차단→기존 중앙 비영 정산·예약 반환을 수용하는 것이다.
archive pin·빈 filesystem·순수 packet 검증을 Ready나 GPU 반환으로 승격하지 않는다.
이후 지원 다중노드/장애→동일 설치P2→P3 비영 원장 복원·운영/고정RC·최종 전수로 종료한다. 첫 배포판은 미완료다.
