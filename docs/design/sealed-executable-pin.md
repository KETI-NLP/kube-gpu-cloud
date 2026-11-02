# 봉인 실행 파일의 원래 FD 결속과 반복 해시 제거

2026-11-03 KST · 기반 `fb130595` · v0.829 후속 / schema066 · P1-O3/R2.
[직전 실제 비용](complete-owner-handoff.md) · [이번 검증](../evidence/sealed-executable-pin-2026-11-03.json).

## 변경 계약과 구현

직전 W1 owner 사전 검사에서 ELF 전체 해시 5,276회/누적62.144초가 관측됐다.
이는 inclusive 계측이며 전체78.342초와 합산하지 않는다. 전체 task 관측 경쟁과는
별개로, 동일한 불변 실행 바이트를 반복 해시하는 비용을 이번에 구현 보정했다.

`runtime_cri_peer.KernelProcessHandle`은 원래 pidfd를 먼저 보유한 생성 중에만
`/proc/original.pid/exe`를 읽기 전용/CLOEXEC로 연다. 다음 조건을 모두 만족하는
봉인 ELF만 `_SealedKernelExecutable`에 한 번 결속한다.

- 기존 validator의 ELF·크기128MiB 상한·소유자·mode와 원래 SHA가 일치한다.
- nlink0이고 WRITE/GROW/SHRINK/SEAL 네 봉인이 모두 존재한다. FUTURE_WRITE만으로
  대신하지 않으며, unlinked 일반 디스크 파일/봉인 읽기 오류는 거절한다.
- 전체 해시 전후 dev/inode/owner/mode/nlink/size/mtime/ctime가 같다.
- 자기 프로세스가 읽기 전용으로 보유한 FD가 원래 inode를 계속 붙잡는다.

후속 `inspect()`는 원래 pidfd의 identity/POLLIN/fdinfo와 현재 PID/start/parent/
UID/GID/cgroup/namespace/boot를 계속 읽는다. 새로 연 현재 exe FD와 보유 FD의
읽기 전용/CLOEXEC·봉인·전체 file identity·크기/mode를 매번 확인한 뒤에만 최초
바이트 SHA를 재사용한다. 현재 권한·역할·lease·host admission 결과는 캐시하지 않는다.
같은 PID/birth/실행 바이트라도 다른 exe inode로 exec하면 거절한다.

일반 linked 실행 파일은 기존 fresh 전체 해시 경로를 유지한다. 독립
`ShimIdentity.inspect_kernel()`과 source-policy `inspect()`도 기존 해시를 유지한다.
기존 명시적 인프라 `_InfrastructureExecutable` 경로는 변경하지 않았다.
부모의 pin은 fork 자식에서 사용할 수 없으며 원래 프로세스 종료/close/파일 metadata
변경을 복구하거나 재결속하지 않는다. close는 자기 exe FD와 pidfd만 정리하고
exe close 오류가 있어도 pidfd 정리를 수행한다. GPU FD를 복제/보유하지 않는다.

이는 [Linux file seals 계약](https://man7.org/linux/man-pages/man2/F_GET_SEALS.2const.html)의
불변 바이트 조건을 이용한 프로세스 로컬 최적화다.
[memfd 수명](https://man7.org/linux/man-pages/man2/memfd_create.2.html)에 따라 보유 FD
동안 해당 CPU 실행 파일의 수명은 늘어날 수 있다. 할당/fence/물리 반환이나 Python
코드 provenance·현재 허가를 새로 증명하는 기능은 아니다. 새 source/DB schema/
원장/회계/host hook·권한·서비스 변경은 없다.

## 시험 경계

신규 TEST는 실제 로컬 Linux memfd/봉인/pidfd와 봉인 Python ELF의 CPU 자식을
사용한다. 부분 봉인10종·읽기/해시 실패·같은 bytes/다른 inode·metadata/mode/
CLOEXEC/접근 mode/상한·현재 신원8종·실제 exec 교체·fork·32경쟁 읽기·종료·
정리 오류/멱등 close·FD 집합 복구를 검증한다. 최초 hash1회/후속5회 재검사와
독립 inspector의 fresh hash, linked ELF 매번 hash를 직접 센다.

기존 host runtime TEST의 root 배치 투영은 새 보유 핸들 경로에도 명시적으로
연결했다. 실제 hash/seal/inode·pidfd 검사를 수행한 뒤 기존 TEST의 UID/GID/
boot/cgroup/namespace 필드만 동일하게 투영한다. 제품에 TEST fallback을 넣거나
합성 root를 실제 호스트 수용으로 해석하지 않는다.

최종 관련17전체파일 **592수집/592실행/592통과·신규36**이다. 별도collect592/실행0과
JUnit ID가 일치하고 실패/오류/skip/중복/잔여PG0·20 SHA·398.81초·경고6회/3종이다.
Ruff check/format3파일·mypy 제품1파일을 통과했다. 현재 프로젝트 전체 수집/전수0이며
직전1,327/135·이번 예비33/진단48은 최종에 합산하지 않는다.
초기 Go fixture 캐시 미지정은 기존 검증된 offline 캐시를 지정해 해결했으며 의존성/
lock을 갱신하지 않았다. 초기 host TEST 투영 누락·readwrite FD 시험 오류도 별도
기록하며 최종 통과에 합산하지 않는다. 보존35DB는 시작하지 않았고 이번 관련 시험의
PostgreSQL 시작은0이다. 클러스터/GPU/물리 반환·정산 시험이 아니다.
초기 관련589수집의 JUnit589행은 실제 실행589가 아니다. 실제504실행=483통과+
21실패·별도85준비오류로 구분하고 옛 private driver의 잘못된 executed589 필드는
그대로 보존한 뒤 이번 검증에 정정값을 기록했다.

## 실제 환경 확인과 미완료 조건

이번 실제 작업은 GET-only 인증/노드/Pod/PVC/quota 확인뿐이다. 같은 사용자 인증·
세 노드 Ready·W1/Spark 원래 boot·원래 API/DB Pod UID·제품 Pod5개 Ready·PVC2개
Bound·system 임시 Pod0을 확인했다. 클러스터 설치/owner 기동/BPF/GPU 호출·서비스/
노드/권한/Unknown/Credit/DB 쓰기는0이다. 직전 원문92·Unknown180/GPU예약2 등
민감 검증의 원래 private 자료와 audit150 참조는 불변 대조했으며 이번에 DB를 다시
읽어 새 검증한 것으로 표시하지 않는다.

새 최적화의 전체 owner 실제 시간·GPU 수용은 **아직 미측정**이다. 직전62.144초가
모두 제거됐다고 주장하지 않는다. 실제 설치933/2611/source6와 직전 로컬940/add2
공급물도 그대로이며 이번 변경을 포함한 새 공급/배포는 아직 없다.

다음 필수 작업은 **P1-O3/R2 전역 stream의 task 수명/coverage 결합**이다.
새 task·PID 재사용·종료·공유/비공유 table을 양성 원래 신원과 완전 관측으로 연결하고
실패/경쟁/재시작을 시험한다. 이전 first file/VMA task-row 거절은 아직 해결하지 않았다.
누락 무시·비GPU whitelist·반복 통과로 대체하지 않는다. 변경 전체의 필요한 공급/
실제 owner 인계에 이번 pin과 진단을 함께 포함하고 기존 공급/단독 CPU 관측을 다시
독립 gate로 반복하지 않는다. 이어 원래 native/독립 allocation/fence/반환→실제
GPU/LWS/기존 비영 정산/다중노드→동일 설치P2→P3/RC와 최종 전체 회귀다.
Unknown 강제 해제/새 프로젝트·quota 우회/중복 회계기·선택 확대 없이 첫 배포판을 완결한다.
