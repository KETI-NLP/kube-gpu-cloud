# v0.786 — 실제 OCI 기동의 task 객체 재사용 교정

P1-O3/R2-A의 [원래 보유 사용자창](original-user-task-window.md)을 실제 OCI 생성·cgroup 배치에 검증한 증분이다. 기존 source/S1·Raw COMMIT/current·archive/headACK와 중앙 usage/release·원장·Credit을 그대로 사용한다. 새 source/key/table/journal/회계기·상시 observer·권한은 추가하지 않는다. **실제 비특권 OCI 구성요소 검증**이지 공식 전체 factory/live 제품 source/S1·LWS·독립 allocation/end/fence·비영 정산 수용은 아니다.

## 원인과 닫힌 구현

실제 runc Create/State가 만드는 짧은 수명의 task들에서 kernel task 주소가 재사용됐다. 옛 task/file 경로는 pointer 하나를 append-only hash key로 삼았기 때문에 정상적인 새 생성에도 `BPF_NOEXIST`가 EEXIST(-17)를 반환했다. 원래 cut의 예약/완료 검사가 이를 Gap으로 올바르게 거절했으나, **서로 다른 생성 자체를 같은 객체로 본 key가 결함**이었다. 사적 진단은 기존 invalid-header reserved word에 첫 errno만 기록하고 Start 이전 무조건 중단했다. 이 진단 override는 제품 producer 원문이나 수용 권위로 사용하지 않았다.

task/file 선택 경로만 private key를 `(실제 task pointer, 정확한 start_boottime_ns)`의16byte로 바꾼다. 값의 original ordinal/start ns와 공개 불변 행은 그대로다. 최초 wake에서만 BPF_NOEXIST로 삽입하고 동일 pair 중복·부분 발행·선택한 생성의 읽기/삽입 실패·256생성 포화는 계속 sticky Gap이다. 옛 key/행을 지우거나 교체·evict·counter reset하지 않는다. 같은 주소의 다른 생성은 별도 ordinal로 보존한다. native/file 진입·반환은 이 pair를 조회한 뒤 start ns·공개 행·실제 worker를 다시 검사한다. 늦은 snapshot이나 같은 숫자 PID만으로 관측 이전 task를 채택하지 않는다.

rooted wake의 외부 부모 선별도 같은 pair를 사용한다. 옛 주소를 재사용했지만 이번 계보에서 관측되지 않은 부모는 native admission 전에 제외한다. 기존 관측 worker TGID와 이미 관측한 원래 부모 계보만 따르고, GPU/native/file 수집은 원래 target cgroup으로 한정한다. proc ticks와 task ns를 반올림해 결합하지 않는다. 기존 pidfd 보유·cut·현재 권한·CAS·불변 이력·원자 회계·감사 검사는 유지한다.

`_TaskFileNative`만 새16byte key를 선택한다. typed composite는 이 **구체 클래스 하나를 명시적으로 허용 목록에 연결**하며 임의 제공자·하위 클래스나 느슨한 isinstance로 바꾸지 않는다. 기존 started/closed/armed·group/level·원래 map 신원 검사는 그대로다. 첫 실제 보정 실행의 실패는 커널 verifier가 아니라 이 구체 클래스 연결 누락이었다. 사적 stack 위치로 구분한 뒤 수정했고 정상 프로그램 load를 확인했다.

선택하지 않은 task-only profile의8byte key와 기존 기본40/window4/buffer6/file8/옛wake1프로그램 byte는 보존한다. Raw mode/20frame90,576byte·행 모양·기존24조각 한도와 task/native256·kind별1024 한도도 바꾸지 않는다. 같은 임시31hook/54map/value572,288byte/관측FD150이며 private task hash key 저장량만2,048byte 늘어4,096byte다. 이는 key/value 용량이며 kernel hash/perf overhead를 포함한 전체 메모리 측정치는 아니다.

## 실제 영향 범위와 복구 기록

동일 승인 Spark/helper의 UID·부팅·kernel7.0.0-1019-nvidia·driver580.178.04·기존22prefix·현재 권한을 다시 확인했다. 개발 호스트와 실행 클러스터를 구분하고 자격은 기존 private FD로만 전달했다. 기존 helper의 권한을 사용했으며 새 Pod/RBAC/capability·OS/driver/서비스·제품DB·DB35 변경은 없다.

각 자기 실행은 private mount namespace에서 mount propagation을 private로 만들고 그 namespace의 `/tmp`에16MiB tmpfs를 붙인다. host root는 계속 read-only이며 기존 private capsule 권한/파일을 바꾸거나 사용자에게 mount하지 않는다. 원래 helper Pod cgroup 아래의 **비어 있는 자기 sibling domain branch**만 만들고, 자기 user cgroup에 memory256MiB/CPU1/pids64를 제한한다. 기존 Pod/helper controller bytes·sibling 목록은 실행 전후 직접 비교한다. 사용자에게는 read-only public system Python/libraries·자기 work·GPU character device195:0/255만 제공하고 새 PID/mount/network/IPC/UTS namespace·capability0·noNewPrivileges를 사용한다. NOFILE256/AS256MiB/CPU soft5·hard10초도 제한했다. 컨테이너 전용 `/dev` tmpfs는64MiB 상한이다.

초기 CPU 준비에서 populated helper leaf 아래에 branch를 둔 runc가 cpuset/cpu/pids subtree bits를 켜 helper를 threaded domain으로 만든 일이 있었다. 또 Create stdout을 pipe로 받으면 대기 중인 init이 pipe를 상속해 CLI가 끝나도 timeout이 날 수 있었다. 이 실패를 숨기거나 lock/임의 process를 지우지 않았다. 복구 조회로 자기 미시작 CPU init의 PID/start/UID/namespace/executable 및 자기 cgroup의 dev/inode를 관측하고, 이어 같은 신원을 재검사해 정리용 pidfd로 자기 init 하나만 종료하고 자기 cgroup을 제거했다. 이 handle은 Create 때부터 보유한 사용자 handle이 아니며 제품 사용자 신원 재채택이나 물리 권위에 사용하지 않았다. 기존 process에 signal0이다.

helper의 원래 domain+live process 기록과 [kernel cgroup v2 규칙](https://www.kernel.org/doc/html/latest/admin-guide/cgroup-v2.html)에 따라 원래 subtree_control이 비었다고 **추론**했으며 그 최초 byte를 직접 읽었다고 주장하지 않는다. 같은 dev/inode·자기 child0·부모 불변을 확인한 뒤 실제 관측한 세 bits만 철회해 domain/empty를 복구했다. 이후 모든 최종 실행에서는 원래 bytes를 직접 snapshot하고 기존 controller/sibling 불변을 검사했다. 생성 위치는 populated leaf가 아닌 위의 자기 빈 sibling branch로 고쳤다. Create/Start/Kill/Delete stdout은 DEVNULL, stderr는 자기 regular file, State만 짧은 pipe를 사용한다. OCI mount/readonly 계약은 [공개 OCI spec](https://raw.githubusercontent.com/opencontainers/runtime-spec/v1.2.1/config.md)을 참조하되 실제 적용 여부는 자체 관측으로 확인했다.

## 실제 OCI 사용자 GPU 검증

`oci-cpu-wire`에서 sealed runc의 Create→State(created)→Start→State(stopped)→Delete5명령exit0을 먼저 확인했다. 원래 init의 보유 pidfd·UID/GID65532·일곱 namespace·cgroup이 exec 전후 동일했고 Start 전 사용자 프로그램 미실행·exit 뒤 원래 pidfd 거절·자기 cgroup/tmpfs/fixture 정리를 확인했다. GPU 작업이나 관측 hook은 사용하지 않은 CPU 구성요소 증거다.

최종 `oci-gpu-final`은 최신36개 parent component body와 사용자 쪽 공개 ABI4개 full module/2개 추출 fragment를 private 메모리에서 사용했다. 공식 full factory를 실행했다고 해석하지 않는다. wake/native/file/typed hook을 **실제 runc Create 이전**에 arm하고 원래 init pidfd를 cut·Start 이전부터 Raw 읽기까지 계속 보유했다. cut은 native0/clock0/task23이며 Raw에는 실제 초기 wake29개가 보존됐다. 그중 같은 원래 사용자 task1의 cut 이후14호출·file birth1/import1·typed 관계와 file/buffer callback 반환을 확인했다. 첫 opaque FD 등록201/4도 남겼다.

실제 사용자 PID namespace의 PID1·UID/GID65532 및 CapInh/Prm/Eff/Bnd/Amb 모두0·NoNewPrivs1을 직접 읽었다. 자기16KiB NO_MAP allocation/export/dup/import·Root2 단회 Free·사용자 current31·부모/사용자 FD복원·33program load·31link/miss0·정리 오류0이다. Create/State/Start/State/Delete5명령 및 전후 클러스터 검사22명령exit0·기존22prefix/Pod/helper controls/sibling 불변·자기 cgroup/tmpfs/fixture 제거를 확인했다. CUDA kernel 실행·VA/mmap·host 재설치·기존 workload 변경은 없다.

원래 전체 product source/S1는 아직 연결하지 않았으며 cut Begin/Ready 해시는 LOCAL marker다. 실제 Raw를 바꾸지 않고 두 새 로컬 interpreter에서 재생·재조립한 결과는 동일했고90,576byte·23조각/28batch다. LOCAL TEST scope/서명을 실제 제품 인증으로 승격하지 않는다. 물리/fence/정산 권위 flags는 계속 false이며 API404·exit·callback 반환·ACK·조용한 관측을 GPU 전체 반환으로 해석하지 않는다. Raw SHA256은 `a1e0236dbd71bee3b45934c15602f677810b545d523de6353a6cccab2747517e`다.

## 로컬 검증·보존·다음

실제 Raw의 task 행에는 birth 당시 cgroup을 넣지 않는다. 따라서 정확히 입증한 것은 원래 wake 계보와 Create 완료/Start/Raw 때의 같은 target cgroup 배치이며, 별도의 이동 syscall·birth 전후 cgroup 전이 이벤트를 직접 관측했다고 주장하지 않는다. private wrapper의 `actual_initial_wake_lineage_and_cgroup_move=true`는 이 배치/계보에 대한 wrapper 해석이며 이동 이벤트의 독립 증거가 아니다. 원문은 고치지 않고 이 한계를 명시한다. 공식 anchor 이동 이력의 수용은 다음 작업에 남긴다.

고정 source1,903개에서 최종 관련71파일 **2,204수집/실행/통과·신규26 포함·실패/오류/skip0·경고29**다. 276×4+275×4의 terminal/JUnit/같은 선택 ID·전후 SHA를 대조했다. 정적6exit0·offline wheel agent338/evidence80/server343source의3build/3import exit0·기존 CPU 원문/record ID 및 기본 bytecode 동일·과거 LOCAL 서명1,240 재생/파일 불변이다. **전체798파일24,254는 수집만·최신 전수 실행0**이다.

첫 CPU69통과/2실패는 TEST의8→16byte key fixture와 공개 필드 읽기 설정이 낡은 것이었고 보정 뒤92통과다. 구체 클래스 연결 전 관련2,194통과 및 연결 후49통과는 준비 결과이며 최종에 가산0이다. 최초 import 정렬 및 최종 manifest 생성 전 wheel wrapper 호출의 FileNotFoundError도 보존했다. 설치나 wheel build 전에 중단된 준비 호출이지 제품 설치 실패가 아니다. 실행 중 source 변경·시험 중단/재시작 없이 각 terminal 뒤에만 source를 고쳤다.

사적 root `/tmp/gp786-oci-window.xjeqx49P`의 원문777개·audit script SHA256 `217c248c6b51afdc249982077f351c3fd7ec417f31a1ad95100f7987f28a6d1a`·result `4c1ebf9c46ed2bb53148f17e5e982da51cec263bf6cba1bc4bf2063dd24b763b`를 봉인했다. 이전 Raw265/SQL001..062/uv.lock/원본11/동결45·Unknown180/source196/oldGap/Credit/slot 불변·자기 시험/PG/OCI 잔여0·DB35 I/O0이다. 로컬 DB는 새 짧은 `/tmp` PostgreSQL만 사용했다. [기계 판독 증거](../evidence/original-task-object-incarnations-2026-10-20.json)와 최신 [status](status.md)에 실제/LOCAL/합성을 구분하며 검토/커밋/main clean은 같은 root의 review/postcommit 기록을 따른다.

**다음 개발·시험 P1-O3/R2-A:** 이 실제 OCI 구성요소를 원래 공식 GPUProcess/GPUDriverProcess Create callback·anchor 이동·Start/exit·재시작·원래 live source/S1로 수용한다. 전체 FD/VMA·dup/fork/shared table·SCM queue/위임·지원 inventory/다른 constructor/MIG·독립 allocation/end/fence·pool/firmware 지연 완료도 잔여다. 이어 같은 사용자GPU/LWS의 기존 중앙 **비영 정산·지원 다중노드 → 동일 설치P2 공식 API/CLI/worker/TLS/분리 DB 여정 → 고정P3/RC·안정 source 최종 전수**로 닫는다. 같은 승인/ALL3/OS 반복·Unknown 소급·새 source/project 우회·선택 기능 확대 없이 진행한다. **첫 배포판은 미완료**다.
