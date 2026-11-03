# CRI 요청 IO와 원래 처리 응답 대기의 분리

2026-11-03 · 기반 `3d4c0841` · v0.829 후속 / schema067.
[검증](../evidence/cri-response-wait-2026-11-03.json).

## 원인과 구현

원래 제품 CRIClient는 connect/send뿐 아니라 전체 current/kernel/factory 처리의 응답에도
같은 10초 socket 제한을 적용했다. 제품 소스 그대로의 로컬 Go→Python 시험 두 사례는
약 10초에 `CRITransportError→CRIStdioError→TimeoutError`로 끝났다. stdio wrapper의
오류 이름만으로 원래 stdio가 잘못됐다고 판단하지 않는다. 실제 CPU 신원/ELF 검사 비용은
중첩 계측으로 구분했으며, 가변 ELF 해시나 현재 권한 검사를 생략하지 않았다.

제품 한 모듈에서 connect/send 및 서버 packet IO는 `IO_SECONDS=10`으로 유지하고,
클라이언트가 요청을 보낸 뒤 응답을 받는 구간만 고정 `RESPONSE_SECONDS=60`으로 분리했다.
peer UID/GID·원래 socket/parent pin·nonce·FD/stdio·전후 current 검사는 유지한다.
native/grant 기한 연장, 자동 재전송·취소, 호출자가 고르는 timeout이나 새 권위/회계기는 없다.
응답 유실은 여전히 원래 journal의 Known/Unresolved로 복구하며 물리 반환을 뜻하지 않는다.

TEST 세 파일은 다음을 검증한다.

- 실제 socket의 connect/send/receive에서 각각 설정된 제한과 단일 native 효과.
- native 완료 전 응답을 잃어도 원래 journal이 남고, 같은 pin의 새 client 재접속이
  Known을 관찰하며 같은 효과를 중복 실행하지 않음.
- 원래 Go precreate/Finish·record/inode·post-mount factory/node 경로를 유지한 관측/정리.
  TEST observer/drain은 65초이며, 정리 관측 timeout은 원래 관측 실패를 덮어쓰지 않는다.
  자기 원래 executor는 끝까지 drain하고 실패를 성공/취소/물리 반환으로 바꾸지 않는다.
- 제품 소스/hash와 IO10/response60을 확인한 지연 0/5.2초의 full factory 사례.
  합성 authority는 정상 거절하고 journal sequence0·원래 종료를 확인한다.

## 실제 로컬 검증

같은 4,876 추적 파일의 고정 candidate에서 관련 **4전체 파일·140수집/140실행/140통과**다.
CRI 세 파일105와 변경 없는 image-cache 파일35는 ID가 겹치지 않는다.
별도 수집·JUnit·setup/call/teardown을 대조했고 실패/오류/skip/중복/잔여 fixture PG는0이다.
신규3개이며 기존35,036 ID는 전부 유지했다. 후보 전체 **35,039는 수집만/전수 실행0**이다.
Ruff/format4·mypy 제품1·diff 검사를 통과했다.

시험 환경 오류도 별도 보존했다. 초기 core는105수집/98실행·통과/7Go setup 오류였다.
Go VCS 탐색이 worktree의 `.git` 파일 대신 상위 빈 `.git` 디렉터리를 고르는 문제와,
격리 namespace에서 `/usr` UID가65534로 보이는 소유권 거절을 각각 확인했다.
제품 조건은 바꾸지 않았다. 최종105는 실제 UID0의 `/usr`를 보는 로컬 환경에서
**시험용 ELF의 VCS 자동 도장만** 끄고(`-buildvcs=false`) 공식 잠금 의존을 offline 빌드했다.
배포 ELF나 실제 GPU 신원을 이 TEST 도장으로 증명하지 않는다.

image-cache는 같은 파일 전체35에서18통과/17실패를 재현했다. 보관 helper의 SHA는 맞지만
복사한 실행 경로의 상위 backup 디렉터리가 group-writable이어서 `sealed_binary` 진입에서
정상 거절됐다. 같은 helper SHA `76bb02ffefd762f576a6c7c8938e42bda85d01c397d897d8ed1e9f58f97ba9a0`를
새0700 `/tmp`에 복사한 최종35는 모두 통과했다. 제품의 ancestor/mode 검사는 유지한다.
기존 전수의 실패를 삭제하거나 이35를 그 전수의 성공으로 대체하지 않는다.

진단 중 병렬 peer prototype은 채택하지 않았다. 응답 대기만 늘린 TEST prototype의
1통과/1실패(옛15초 TEST observer), observer를 분리한2통과는 구현 채택 전 진단일 뿐이다.
trace용 Popen wrapper가 추가 오류를 만든 실행도 별도 보존했다. 이 결과들과 준비 오류,
이전 소스의 통과를 최종140에 합산하지 않는다.

## 진행 중 전수와 남은 조건

main의 원래 고정 `3d4c0841`/35,036 전수는 중단하거나 수정하지 않았다.
candidate 감사 시점에 **25,689 세 단계 통과·실패 보고24건·원래8worker 실행 중**이었다.
이는 최종 집계가 아니며 전체 통과가 아니다. journal constructor와 observation-reference
실패의 최종 traceback은 아직 미수집이므로 원인이나 해결을 선보고하지 않는다.

그 전수에 앞선 worker main-guard 누락 시도(1,286실행/1,279통과/7실패)는 harness 오류로
통과를 미가산했다. 원래 자기8PID/start를 확인해 종료했고, guard 보정 worker의 callback
29개 smoke는 통과했다. 다음 시도의 SIGTERM143은0수집/0실행·원래 worker 종료를 확인한 뒤
원인 미확정으로 보존했다. 현재 시도는 같은 guard/source의 실제 소유 프로세스 heartbeat만
추가했으며 signal 무시·분리 daemon·과거 통과 재사용은 없다.

이번 코드는 원래 전수를 보호하는 **같은 저장소의 분리 worktree**에서 검증·기록한다.
main 전수 종료/원래 소스 감사 전에는 main HEAD나 소스를 바꾸지 않는다.
종료 후 모든 실패를 검토해 필요한 보정을 통합하고 새 고정 소스 전수를 실행한다.

후보는 **946파일/`0a2719f8a6d7`/schema067**, 직전 실제 중앙은
946/`195ab52af379`/067·노드는944/source8이다. 후보의 배포/실제 GPU/LWS/반환/비영 정산은0이다.
SQL001..067·uv.lock·원본11/동결 자료·보존35DB와 원래 실행/Unknown/예약/Credit은 보존했다.
새 실제 클러스터 조회/쓰기·GPU/host/BPF·reset/driver/reboot는 없다.

다음은 전수 잔여 결함 처리와 **P1-O3/R2 원래 native/독립 제어·적격 운영 반환→정상 예산의
현재 사용자 GPU/LWS·관측/기존 중앙 비영 정산·다중노드→같은 설치 P2→P3/RC**다.
개발 전용 클러스터의 승인된 routine 범위는 다시 묻지 않는다. Unknown을 SQL/timeout/별칭으로
지우거나, 누락된 과거 원문을 새 source로 만들지는 않는다. 첫 배포판은 아직 미완료다.
