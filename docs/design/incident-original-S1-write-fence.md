# 원래 S1 파일의 커널 쓰기 차단

2026-11-06 · 기반 `e544b937` / v0.829 후속 / DB schema068.
[현재 상태](status.md) · [앞선 실제 거절 표식](incident-native-installed-denial.md) ·
[검증](../evidence/incident-original-S1-write-fence-2026-11-06.json).

후속 [정식 공급과 원래 파일 실제 차단](incident-original-S1-installed-fence.md)에서 새977파일 설치와
원래 inode2개 적용·공식 명령4회·별도 재생2회를 완료했다. 아래 미공급/미적용 표시는 이력이다.
파일 차단의 범위는 유지하며 현재 GPU 종료·장치 재수용·최종 사고 결정으로 승격하지 않는다.

새 거절 표식을 모르는 옛 SQLite 실행 경로까지 막기 위해, 원래 S1 파일 하나의 쓰기를 커널에서
차단하는 모듈과 실패·경쟁·재시작 시험을 구현했다. 두 실제 노드의 **새 TEST 파일**에서도 같은
커널 동작을 확인했다. 원래 사고 파일에는 아직 적용하지 않았으며, 이 파일 차단만으로 GPU 실행
종료·자원 회수·장치 재수용·최종 사고 결정이 성립하지 않는다.

## 기존 표식과 커널 차단의 차이

설치된976파일의 S1 gate는 이미 원래 사고의 표식을 검사한다. 보존된 옛967파일 설치는 새 표식을
모르므로 표식 검사만으로 옛 코드의 쓰기를 막았다고 할 수 없다. SQLite transaction이나 flock도
그 규약을 모르는 열린 쓰기 FD 전체를 제외하지 못한다.

새 `gpu_platform_agent.incident_s1_write_fence`는 실제 Linux read lease로 이미 열린 쓰기 FD를
제외한 뒤, 같은 inode에 ext4 immutable flag만 추가한다. lease 중 쓰기 시도에 따른 SIGIO 또는
`F_GETLEASE` 변화도 거절한다. flock은 차단 명령끼리의 직렬화에만 사용한다.
이 구분은 Linux의 [lease 충돌 검사](https://raw.githubusercontent.com/torvalds/linux/v6.8/fs/locks.c)와
[ext4 flag 처리](https://raw.githubusercontent.com/torvalds/linux/v6.8/fs/ext4/ioctl.c)를 따른다.

## 적용 계약과 실패 처리

현재 관리자 권한의 기존 incident/custody GET, 원래 ready 전체 bytes, node/boot, 원래 directory pin,
S1 원문 SHA·header/head·빈 host operations와 기존 표식을 모두 대조한다. 새 journal이나 이력을
만들지 않고 원래 S1을 read-only로 연다. 최초 지원 파일시스템은 실제 검증한 ext4로 제한한다.

순서는 현재성 재검사 → 실제 read lease → 기존 flag/pin 확인 → exclusive0600 intent와 파일·부모
fsync → immutable 추가1회 → fsync/readback → 정확한 `EPERM` 쓰기 거절 → 현재성·원문·이력 재검사 →
exclusive0600 result와 파일·부모 fsync다. 다른 inode flag는 보존하며 원문 bytes는 쓰지 않는다.
write-open 검사는 `O_NONBLOCK|O_NOFOLLOW`이고 truncate/create/write를 하지 않는다.
`EACCES`, lease의 `EAGAIN`, read-only mount의 `EROFS`는 immutable 성공으로 인정하지 않는다.

intent가 이미 있으면 현재 inode에 정확한 완료 flag가 있는 경우만 재인증·readback을 이어간다.
flag가 없거나 setter 응답이 불확실하면 `IncidentS1WriteFenceOutcomeUnknown`으로 거절하며 setter를
자동 재발행하지 않는다. 부분·외부·link·디렉터리 자료를 수리/교체/채택하지 않는다.
flag 적용 뒤 권한 철회나 fsync 실패도 성공으로 표시하지 않으며 차단은 유지한다.
제품 모듈에는 immutable 해제·임의 flag 설정 옵션이 없다.

공식 모듈 입력은 원래 `--startup-file`, `--original-ready`, 정확한 `--deployment-id`, 기존
`--server`/TLS pin, private `--token-file`, 새 private `--output`이다. root와 기존
`/var/lib/gpu-platform`의 원래 journal만 허용한다. 토큰을 명령행 값이나 저장소에 넣지 않는다.
출력의 `kernel_S1_writes_denied`는 해당 파일의 제한된 사실이며 기존 물리 반환·fence·장치 재수용·
정산 권위 필드는 모두 false다. 중앙 DB/원장/Credit 변경이나 별도 회계기는 없다.

## 실제 두 노드의 TEST 파일 검증

기존 helper UID·boot·원래976 prefix/manifest와 root namespace를 대조했다. 새 RBAC·capability·
Pod/spec·서비스 변경 없이 기존 privileged helper의 자기 프로세스만 PID1 mount/PID namespace에
진입했다. 새 공개 모듈의 SHA 고정 bytes는 자기 Python 메모리에만 전달했다. 설치된 지원 코드는976이며
새 모듈 전체를 제품 설치물로 공급한 시험은 아니다. 자격·키·관측 원문은 전달하지 않았다.

각 노드의 기존 비활성976 prefix 아래 새 exclusive0700 TEST 디렉터리와0600 SQLite8,192바이트만 만들었다.
열린 SQLite writer가 있으면 실제 read lease가 거절됐고, 닫은 뒤 실제 immutable 설정·fsync·flag readback과
nonblocking writer-open의 `EPERM`을 확인했다. lease를 해제한 뒤에도 별도 옛967 Python/SQLite
프로세스의 INSERT가 실패했고 TEST 원문은 같았다. 새 모듈을 모르는 writer에 대한 커널 동작 시험이다.

검사 종료 때 정확한 자기 TEST inode만 원래 flag로 되돌리고 자기 파일/빈 디렉터리만 제거했다.
제품의 해제 경로가 아니며 원래 사고 S1에는 flag·intent·result를 쓰지 않았다.
전후 양 설치의976/967파일·native45자료씩·기존 manifest·source119파일과 원래 S1 총24,576바이트·
header/head·표식·inode flag를 대조했다. 두 실제 검사 모두 통과했다.

READ ONLY35테이블은 전후 동일하다. 중앙 `a1a76d6a`의3 Ready/사용자 worker0·gateway `f6f4b9d8`·
guard2와 사고 AwaitingFencing·GPU 예약량2/Credit780μC Unknown을 유지한다.
GPU·BPF·driver·서비스·reset/reboot·migration·guard 삭제 재시도/우회는 없다.

## 로컬 시험과 다음 작업

관련9전체파일 **304수집·304실행·304통과·신규41·실패/오류/skip/중복0·경고2**다.
실제 로컬 lease·SQLite·파일/fsync와 새 `/tmp` PostgreSQL을 사용했고 immutable ioctl·remote 현재성은
TEST model이다. 실제 노드의 새 TEST 파일 검사2회와 구분한다. 수집/JUnit ID·2,475 source SHA 불변·
fixture DB 종료, Ruff/format2파일·mypy1파일을 확인했다. 최초 신규34의32통과/2단언 실패는
TEST 디렉터리 생성에 따른 원래 parent nlink 변화를 올바르게 거절하도록 단언만 고쳤다.
예비41통과와 앞선263통과를304에 더하지 않는다. 이번 전체 저장소 수집/전수 실행은0이다.

다음 **P1-O3/R2**는 이 모듈을 source-bound 배포물로 공급하고 원래 S1의 제한된 쓰기 차단을 적용·
검증한 뒤, 현재 실행 종료/차단·자원 회수/장치 재수용의 적격 생산자/검증기와 기존 독립 중앙 결정을
연결하는 것이다. 옛 kernel/driver 영수증을 새 사고에 대입하지 않는다. 해당 중앙 CAS·멱등성·원자
회계/감사 수용 전에는 Unknown을 유지한다. 이후 같은 GPU 정상 비영 정산/다중노드 P1 → 같은 설치 P2 →
P3 복원·운영·고정RC/최종 전체 회귀로 마친다. 이 커널 시험을 실제 GPU 수용으로 계산하지 않는다.
