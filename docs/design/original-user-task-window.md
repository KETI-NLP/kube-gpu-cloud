# v0.785 — 원래 보유 사용자와 task/file 수집 창의 결속

P1-O3/R2-A에서 [단일 task/file/typed 창](original-task-file-custody.md)을 원래 `GPUProcess → GPUDriverProcess` 및 기존 source/S1에 연결한다. 기존 중앙 usage/release·원장·Credit, 현재 권한·CAS·멱등성·불변 이력을 재사용한다. 새 source/key/journal/표/회계기나 별도 상시 observer는 추가하지 않는다. 이 결속은 사용자별 **부분 관측 관계**이며 독립 allocation/end/fence·전체 FD/VMA·물리 반환·정산 권위가 아니다.

## 원래 Create 경계와 재채택 금지

선택 task/file profile에서만 원래 성공 Create 완료 callback 안의 기존 보유 pidfd/cgroup 신원을 사용한다. 기존 `GPUDriverProcess` payload의 선택 `task_window`는 같은 S1에 다음을 내구 기록한다. 새 record kind나 transport는 없다.

- profile `original-task-process-window/v1`, 원래 task/file mode와 원래 Begin/Ready record SHA256.
- 같은 native map의 완료 호출 수와 논리 clock, task map의 완료 생성 수.
- 같은 관측 worker의 TGID/TID와 원래 start ticks. 이것은 관측자 신원이지 사용자 신원이 아니다.

cut은 arm/seal/read를 새로 수행하지 않는 읽기 전용 연산이다. 같은 원래 link/FD·권한/current 아래 native→task→native→task→native를 비교하고 native 예약=완료, clock=2×호출 수, active/open/error0, task 예약=완료, 원래 stamp·zero tail을 요구한다. 불안정·callback 진행 중이면 실패하며 counter를 초기화하거나 안정한 값을 합성하지 않는다. native/task256·kind별1024·Raw20frame90,576byte·기존24조각 한도는 그대로다.

새 Start는 같은 원래 S1/payload·reader·**동일 보유 handle 객체**·process/namespace/cgroup·현재 권한·진행 중인 관측 창을 다시 확인한다. handle이 없어졌다면 일반 State reader가 새 pidfd를 열기 **전에** 거절한다. 같은 숫자 PID나 늦은 State로 복원하지 않는다. cut 발행의 전/후 COMMIT 응답 유실도 기존 Unknown·단회 Create·Owned cleanup을 유지한다. Known/Owned 정리와 선택 필드 없는 기존 CPU/GPU 경로에는 새 조건을 추가하지 않는다.

## 원문 해석과 시간 기준

기존 Read intent→Raw COMMIT→decode 후, 같은 원래 사용자 pidfd와 namespace/cgroup이 살아 있는지 해석 전후 검사한다. cut 이후 시작한 native 호출 중 원래 보유 TGID와 일치하는 호출만 별도 불변 `UserView`로 추린다. kernel task 객체/start ns·native 진입/반환·file/typed 직접 연결은 기존 decoder가 검증한다. cut 이전의 같은 PID 호출이나 다른 task 호출은 사용자 view에 포함하지 않지만 **전체 Raw는 그대로 보존**한다. cut을 가로지른 호출·원래 worker 교체·불완전 task 행은 거절한다.

proc start ticks를 task의 정확한 ns로 반올림해 결합하지 않는다. Linux의 [proc 구현](https://raw.githubusercontent.com/torvalds/linux/v7.0/fs/proc/array.c)은 `start_boottime`에 time-namespace 변환 후 clock ticks를 적용하고 [시간 변환 구현](https://raw.githubusercontent.com/torvalds/linux/v7.0/kernel/time/time.c)은 정수 변환을 한다. 따라서 둘의 단순 수치 일치를 원래 task 생성 증명으로 삼지 않는다. 여기서는 **원래 pidfd를 보유한 시간 구간 + 원래 native counter cut + kernel task 세대**를 결합한다.

Raw를 읽은 뒤 사용자 exit/current 상실이 발생하면 원문과 원래 End/cleanup/Gap은 남지만 새 사용자 view는 발행하지 않는다. 이미 만든 view와 서명 원문은 과거 사실로 재전송할 수 있으며 새로운 현재 권한이 아니다. keyless receiver/recovery는 같은 서명 bytes/ACK/archive만 복구하고 보유 사용자 신원이나 살아 있는 관측 창을 재구성하지 않는다. receiver의 3-record 투영은 선택 cut의 닫힌 모양을 검사하며, 생략된 Begin/Ready의 원래 순서·해시는 전체 S1을 읽는 publisher가 검사한다. 권위 flags는 고정 false다.

## 사용자 생성과 관측 범위

사용자 init은 처음부터 최종 anchor cgroup에서 태어난다고 가정할 수 없다. task/file 선택 경로의 기존 wake hook은 관측자 자신의 TGID와 **이미 관측한 원래 부모 객체/start ns**에서 발생한 후손만 따라간다. 외부 부모는 같은 target cgroup에 있어도 채택하지 않고 native admission 전에 제외한다. native/file의 실제 수집은 계속 원래 target cgroup으로 한정한다. 선택하지 않은 task-only profile의 기존 ancestor 필터와 bytecode는 보존한다.

TEST CPU interpreter에서는 anchor 밖 부모→자식→손자, cgroup 변화, 부모 객체/start 재사용·외부 root 거절을 검사한다. 이는 실제 OCI 이동의 증거가 아니다. task/file 수집 map의 원래256 상한과 누락/포화 Gap을 유지하며 전체 host task 목록을 만들지 않는다.

## 실제 Spark 범위와 결과

같은 승인 전용 Spark/helper의 현재 UID/부팅·kernel7.0.0-1019-nvidia·driver580.178.04·공개 BTF/함수·권한 및22개 보존 prefix를 읽기22명령으로 확인했다. 기존 임시31hook/54map/value572,288byte(커널 overhead 제외)/관측FD150를 유지한다. wrapper의 두 방향 IPC4FD와 자기 자식 pidfd1은 별도다. 새 capability·cgroup 생성/이동·지속 host/노드/RBAC/OS/driver/서비스/설치/제품DB·DB35 변경은 없다.

최신36component body를 사적 메모리에서 사용했다. 자기 fork 자식은 상속한 관측FD 복제본150개만 닫고 GPU 작업 전에 대기한다. 부모는 원래 자식 pidfd를 먼저 보유하고 native0/clock0/task1 cut을 기록한다. 자식이 자기16KiB NO_MAP export/dup/import·Root2 단회 Free를 마친 뒤에도 살아 있는 동안 부모가 같은 pidfd를 보유하며 Raw를 읽는다. **cut 이후 native14호출·같은 task 세대1·file birth1/import1·typed5·file/buffer callback 반환**을 확인했다. 첫 opaque FD 등록201/4·참조5도 보존했다.

31link/miss0·33program load·부모current573/자식32·정확한 자식 회수·부모/자식FD복원·정리 오류0·actual22명령exit0이다. 최초 실행은 옛 설치 모듈에 task/file 상수가 없어 hook/GPU 이전 import에서 실패했고 원문을 보존했다. 최신 의존 모듈을 같은 메모리 실행에 포함한 `actual-current`가 최종 성공이며 host 재설치나 생산 source 보정은 없었다.

이 실제 자기 자식은 원래 OCI/LWS 사용자가 아니며, cut의 Begin/Ready 해시도 wrapper용 LOCAL 값이다. 실제 cgroup 이동을 수행하지 않았다. 실제 Raw90,576byte·23조각/28batch의 두 새 로컬 interpreter 재생/재조립 결과는 동일했다. 이때 LOCAL TEST scope/서명은 원래 live 제품 source/S1 인증이나 사용자 물리/정산 수용을 대신하지 않는다.

## 검증 기록과 다음 작업

고정 source1,902개에서 관련70파일 **2,178수집/실행/통과·신규44 포함·실패/오류/skip0·경고29**다. 273×2+272×6의 terminal/JUnit/동일 node ID 집합/전후SHA를 대조했다. 정적6exit0·offline wheel agent338/evidence80/server343source의3build/3import exit0·CPU wire/record ID·기본40/window4/buffer6/file8/옛wake1 byte 동일·과거 로컬 서명1,240 재생/파일 불변이다. **전체797파일24,228은 수집만·최신 전수 실행0**이다.

사적 root `/tmp/gp785-user-task.objaPpQX`의 원문265개·audit script SHA256 `adf6b7dc97b56585236a62fe31a132fbf4bc5fb7894c5e79d86f54e83020af4a`·result `732ce06e6dece19f8803dd655174a9716f9a26bfeeadf78c984186cc86fa282c`를 봉인했다. 옛 Raw249개 및 보존 자료 불변·자기 시험/PG/helper 잔여0·DB35 I/O0이다. 실제 Raw SHA256은 `97a40618cac5d9a275c80b74dc7541291eb47b27c090c9c2c1d75a5fc4e8d636`이다.

초기31통과/3실패·단축 진단1실패 뒤 TEST shift 해석과 scope가 겹친 cgroup 기대값을 고쳐 CPU59통과를 확인했다. 전달 시험의 기존 열 이름/유실 주입 위치 오류는3실패→3통과/1실패→4통과로 검증했다. format 초기 실패도 보존한다. 모든 준비 결과는 최종 통과에 가산0이며 살아 있는 시험을 중단/재시작하거나 실행 중 source를 변경하지 않았다.

최종 고정 source·terminal/JUnit·관련/전체 수집의 구분, 준비 실패, 보존 원문과 검토/커밋 기록은 [기계 판독 증거](../evidence/original-user-task-window-2026-10-20.json) 및 최신 [status](status.md)를 따른다. 준비 통과를 최종 통과에 합산하지 않는다. SQL001..062/uv.lock/원본11/동결45·역사적 원문·Unknown180/source196/oldGap/Credit/slot을 유지하고, 로컬 DB는 새 짧은 `/tmp` PostgreSQL만 사용한다.

**다음 개발·시험 P1-O3/R2-A:** 이 원래 보유 사용자/cut 결속을 공식 원래 OCI 생성·anchor 이동·Start/exit·재시작에 적용하고 원래 live 제품 source/S1까지 실제 수용한다. dup/fork/shared table·SCM queue/위임·VMA의 전체 수명, 지원 inventory/다른 constructor/MIG·독립 allocation/end/fence·pool/firmware 지연 완료는 별도 잔여다. 이어 같은 사용자GPU/LWS의 기존 중앙 **비영 정산·지원 다중노드 → 동일 설치P2 공식 사용자 여정 → 고정P3/RC·안정 source 최종 전수**를 완료한다. 같은 승인/ALL3/OS 반복·Unknown 소급·새 source/project 우회·선택 기능 확장 없이 진행하며 **첫 배포판은 미완료**다.
