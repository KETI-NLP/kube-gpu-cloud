# 서로 다른 bind mount의 route 발행과 활성화 실패 응답

2026-11-08 · 실제 중앙/gateway `3e2de0ec` · 노드 `a9bb9961`/03531b09·986파일 · schema068.
[현재 상태](status.md) · [남은 필수 작업](../handoff/sol-development/04-remaining-work.md) ·
[검증](../evidence/route-mount-activation-2026-11-08.json).
첫 배포판은 미완료다. 이번 실행도 정상 사용자 GPU·비영 정산·사고 종결을 수용하지 못했다.

## 실제 실행에서 확인한 범위

소스 `8ad5f36c`의 새 deployment `970e48c7-ee25-45c0-a8e7-b241b3692145`,
group `cafe3acd-2b02-4379-8fbd-0c9b6d9437d6`, attempt `07b380e8-387a-44ea-a793-d53f7ce99604`를 사용했다.
독립 author는 준비·해시 전에 올바른 upstream을 선언했다. 양 packet의 경로/config·실제 UID0 정책,
TLS·dry-run·용량 검사를 통과했고 원래 S1 각12,288/합계24,576바이트를 예약 전에 보존했다.
기존420초 기동/60초 사용·120초 drain·1800초 자격·최대600초 관측 예산은 바꾸지 않았다.

양 bind와 전체 Ready3회(33.184/33.489/34.106초)를 통과했다. 첫 Spark activate가 실패했고 frontend start 요청은0이다.
원래 frame의 명시적 `exit_code != 0` 응답을 기존 caller가 성공 응답의 필드 오류로 분류했다.
Spark port는 `transport_rejected=True`, `pending=activate`로 남았으며 정상 명령을 재개할 수 없다.
원래 오류의 errno/내부 traceback은 기록되지 않았다. 형식 오류를 정상 실패로 소급 변경하지 않는다.

같은 owner로 중앙 stop을 한 번 수행했다. 원래 PID3585160/3585285와 동일 IO 정책은 살아 있는 상태로 보존했다.
프로세스 종료·namespace/자격 정리·route 원복·terminal custody·회계 해제는 **아직 확인하지 않았다**.
Spark의 원래 route에는 transition/publish intent만 있고 signal intent와 현재 host leaf는 관측되지 않았다.
이 부재를 syscall 미실행·물리 반환·fence 권한이나 복구 완료로 바꾸지 않는다.
원래 S1 원문/SHA/head·빈 native intent와 source119·이전 불변 S1 이력은 읽기 전용으로 다시 대조했다.

## 원인 대조와 독립 실제 재현

원래 actor mountinfo에서 platform-parent는 mount11235, 정확한 kubelet config 디렉터리는11283이며
둘 다 device259:2다. 기존 원래 body는 platform-parent 쪽, 발행 leaf는 config 쪽이었다.
Linux hard link는 같은 underlying device만으로 성립하지 않고 서로 다른 mount 경계에서 `EXDEV`가 가능하다.
([Linux link(2)](https://man7.org/linux/man-pages/man2/link.2.html))

같은 원래 holder의 두 허용 RW 경로에 임시 디렉터리2개·공개1바이트 파일2개와 자기 링크만 만들었다.
기존 방식과 같은 `os.link(/proc/self/fd/…, dst_dir_fd=…, follow_symlinks=True)`는 mount11235→11283에서
실제로 `EXDEV(18)`, 같은11283 안의 방식은 성공하고 원래 inode를 유지했다. 자기 fixture만 inode 대조 후 정리했다.
실제 `.conf`·원래 route/이력·서비스·GPU·DB는 바꾸지 않았다. 이것은 동일 mount view의 별도 재현이며
기록되지 않은 원래 activation errno를 복원한 것이 아니다.

## 제한된 수정

새 frame의 route 원문/이력 디렉터리는 **기존 승인된 정확한 kubelet config RW mount 안**의
`.gpu-platform-route-<canonical-attempt-UUID>`다. 새 inode 복사/원래 이력 이동·덮어쓰기나 mount/권한 확대는 없다.
기존 `prepare/publish/retire`의 현재 directory/defaults pin·동일 원래 inode·배타 생성·불변 intent·보존 rename을 재사용한다.
body/plan.json/전환 기록/retained에는 `.conf` 접미사가 없다. kubelet은 하위 디렉터리도 순회하지만
`.conf` 파일만 읽으므로 보관 자료를 활성 설정으로 사용하지 않는다.
([Kubernetes config-dir 규칙](https://kubernetes.io/docs/tasks/administer-cluster/kubelet-config-file/),
[kubelet 구현](https://github.com/kubernetes/kubernetes/blob/v1.35.0/cmd/kubelet/app/server.go))

`activate_original`은 실제 driver를 한 번만 호출하고 정확한 int0/JSON object만 성공 응답으로 반환한다.
비영/잘못된 종료값·잘못된 JSON·예외는 기존 frame의 `failed=True`/same-originals-retained 응답으로 이어진다.
실패 stdout은 반환하지 않는다. 미래 caller는 이 정상 실패 응답을 소비하되 activate 재전송은 금지하고
원래 소유자의 명시적 기존 cleanup 경로만 남긴다. malformed/foreign/ambiguous wire 거절은 그대로다.
실패 뒤 부분 효과가 없었다고 추정하거나 자동 retry/restore/close/refund를 추가하지 않는다.

host frame만 변경했다. 노드986·중앙/gateway·native 이미지·source/driver/RBAC는 같고 재공급·reset·서비스 변경은0이다.
수정을 이번 살아 있는 원래 frame이나 이미 거절된 port에 주입/적용하지 않았다. Spark의 거절 flag도 해제하지 않는다.

## 실제 사고는 접수만 완료

기존 공식 API로 이번 사고 `c9fd7a63-7444-4786-b14c-c8feb4c59005`를 접수했다.
원래 attempt 영구 retirement·현재 node launch quarantine을 기록했고 같은 키 재전송의 추가 쓰기는0이다.
상태는 **AwaitingFencing**, 이번 GPU예약2/Credit1,020μC와 Unknown은 그대로다.
terminal custody/원래 S1 봉인·장치 재수용·최종 심사·원자 종결은 아직이다. 이전 종결 사고는 다시 처리하지 않았다.

## 검증과 바로 다음

관련14전체파일 **536수집/536실행/536통과**, 신규31·실패/오류/skip/중복0·경고2·148.76초다.
실제 로컬 inode/link/rename·실제 CPU pipe와 기존 원래 owner/실패/경쟁/재시작 시험을 포함한다.
신규31은 잘못된 종료값/JSON·출력 비노출·단회 호출·canonical UUID·같은 mount 디렉터리의 원래 inode 보존과
정상 실패 응답 뒤 같은 pipe의 TEST cleanup을 검증한다. native 신호/GPU·권한은 TEST이며 실제 복구 수용이 아니다.
새 `/tmp` PG 종료·고정 소스·Ruff/format2·mypy1·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 확인했다.
직전488/551/947은 합산하지 않는다. 전체 저장소 수집/회귀는 아직이다.
실제 실패 snapshot39참조는 live SQLite/로그를 제외했고 접수31참조·로컬12참조 audit와 구분한다.

**다음 필수 티켓은 이번 같은 원래 실행의 미확정 발행/거절된 pipe에 대한 제한된 공식 원복·종결 경로다.**
현재 process/IO·원래 inode/route intent·현재 endpoint/원래 kernel 객체를 확인하고 신규 실행 차단 상태에서 처리한다.
이미 거절된 port의 flag를 지우거나 재전송/adoption/임의 SQL/timeout 해제, 현재 없음만으로 성공 판정을 하지 않는다.
기존 pre-native terminal 계약을 이 부분 활성화에 억지로 적용하지 않는다. 이 case를 종결하기 전 새 GPU 실행은 하지 않는다.
그 뒤 새 same-mount frame의 실제 활성화→같은 정상 GPU/비영 정산 P1-O2/O3 → 지원 P1 → 같은 설치 P2 →
비영 복원/RPO·RTO/고정RC·전체 회귀 P3를 끝낸다. 현재 실패의 복구·비영 정상 정산·P2/P3를 작은 검사 성공으로 대체하지 않는다.
