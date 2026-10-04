# LWS 실행 명령 일치와 정상 종료 복구

2026-10-05 KST, 개발 v0.301, 기준 `dc63fda`, DB schema062. 같은 CRI 실행을 원래 handler에 연결한 다음 단계로,
사용자 LWS와 native OCI가 서로 다른 명령을 실행하던 연결 차이를 해소했다. SIGTERM과 KILL도 같은 signed journal 안의
서로 다른 불변 작업으로 기록한다. 별도 실행기·회계·권위 store는 추가하지 않았다. 이는 로컬 구현이며 실제 provider/
BinaryName 배포·GPU 계산·물리 반환·같은 LWS 비영 정산 수용은 아직 아니다.
[검증 기록](../evidence/runtime-cri-lifecycle-v0301-2026-10-05.json)은 실제 시험 범위와 미수용 조건을 구분한다.

## 동일 명령과 원래 승인

[serving_command](../../packages/contracts/src/gpu_platform_contracts/serving_command.py)의 helper를 LWS compiler와
ServingProgram·최초 OCI factory가 같이 사용한다. 기존 server watchdog 원문은 그대로 보존하고, contracts의 공유 원문은
그 파일과 byte 단위로 동일하다. 고정 SHA256 `b2287bdd117b7f9b470cef8bfdc413d620848c3aecf7fadb62d3c9b304ea2a19`를 검사한다.
기존 LWS의 명령·deadline·rank별 사용자 argv·빈 인수·달러 literal escape 의미를 바꾸지 않는다. native에는 Kubernetes가
달러를 해석한 뒤의 동일 literal 명령을 넣으며 shell이나 두 번째 watchdog을 덧씌우지 않는다.

새 class-pinned ServingProgram은 `watchdog_sha256`을 원래 program record/custody/signed bootstrap에 보존한다.
기존 중앙 draft/options·program intent digest·image/rootfs·Secret resolver·storage/network·현재 provider/head/OS/device
검사는 그대로 사용한다. OCI hash를 다시 계산해도 wrapper 생략·본문/기한/사용자 명령 교체·중복 wrapper는 거절한다.
새 CRI 최초 custody와 새 GPU CRI launch는 고정 watchdog을 필수로 요구한다. 기존 실행에 승인된 값을 요청 argv로 바꾸지 않는다.

필드가 없는 구형 program record는 원래 직접 argv와 bytes/hash를 유지한다. 읽기나 복구 과정에서 새 wrapper로 바꾸거나
과거 실행을 소급 증명하지 않는다. 명시적인 null·잘못된 hash·알 수 없는 field는 legacy로 처리하지 않는다. 원래 Known/
Unresolved 결과와 owned 복구는 새 launch 준비 조건으로 재심사하지 않는다. 새 record/TERM event를 구형 reader로
downgrade할 수 있다고 주장하지 않으며, 배포 시 전체 journal 독자와 원래 artifact를 함께 고정해야 한다.

이 watchdog은 원래 trial-only CPU process 정리 장치다. 기존 absolute/monotonic 기한·900초 상한·TERM 뒤 3초 기다리고
KILL하는 원문을 변경하지 않았다. 사용자 image의 python3와 실행 가능 rootfs는 실제 CRI 시험에서 확인해야 한다.
이 본문이나 CPU 종료 성공을 독립 GPU fence로 사용하지 않는다.

## SIGTERM과 KILL의 별도 불변 결과

[runtime_cri](../../packages/agent/src/gpu_platform_agent/runtime_cri.py)는 native `kill`의 15/TERM/SIGTERM을 원래 journal의
`terminate`로, 9/KILL/SIGKILL을 기존 `kill`로 정규화한다. 다른 signal·임의 flag·generic passthrough는 거절한다. 두 작업은
같은 root/container/custody/lease에서 같은 sealed runc를 호출하지만 각각 고정 TERM/KILL과 별도 operation ID를 사용한다.
설치가 고정한 `--all` 옵션도 동일하게 대조한다. TERM을 몰래 KILL로 바꾸거나 기존 Kill Receipt를 TERM 성공으로 재사용하지 않는다.

같은 TERM의 경쟁·응답 유실·재시작은 기존 journal의 멱등성과 Known/Unresolved 규칙을 따른다. Receipt가 유실된 TERM은
재실행하지 않지만 별도 원래 KILL·Delete 복구는 가능하다. TERM 이력은 KILL 성공으로 덮어쓰지 않는다. TERM intent 뒤에는
새 Create/Start를 차단하며, 이미 KILL/Delete intent가 있으면 새 TERM을 추가하지 않는다. 기존 Known TERM 조회는 이력을
읽을 뿐 새 signal을 보내지 않는다. native nonzero·timeout을 물리 반환이나 자동 재시도 근거로 사용하지 않는다.

현재 권한과 ownership은 TERM에서도 원래 lease 아래 재검사한다. 중앙 permission 계약·GPU controller·상호 TLS의 닫힌
operation 집합을 함께 연결했다. TERM은 `Owned` phase만 허용하고 `NewAdmission`을 허용하지 않는다. 현재 운영자·프로젝트
권한 철회는 owned TERM도 막는다. 기존 사용자 철회·source/launch timer/bundle 손실과 원래 운영자의 복구 권한은 구분한다.
permission 조회는 기존 reservation/Credit/usage/release/ledger/audit를 변경하지 않는다.

[go-runc v1.1.0 호출 규약](https://github.com/containerd/go-runc/blob/v1.1.0/runc.go)과
[Kubernetes Pod 종료 절차](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/)를 참조했다.
이 구현은 두 signal의 안전한 전달과 이력 연결이지 전체 shim 호환성 또는 제품 stop/drain 수용이 아니다. 실제 grace period의
관리는 원래 CRI/Kubernetes 경로에 남으며 이 library가 새 timeout controller를 만들지 않는다. systemd-cgroup/TTY/exec/extra FD
등 미지원 요청은 여전히 거절한다. pilot의 기본 runtime config나 기존 helper RO mount를 전역 변경하지 않았다.

## 다음 실제 P1 수용

최종 고정 소스 관련58파일 수집/실행/통과2,307/2,307/2,307·실패/오류/건너뜀0이다. 비중복18/20/20파일의 세
process에서754/508/1,045개가 통과했고 모두 terminal exit0·경고각2다. 신규42개를 포함한다. 전체329파일7,753개는
수집만 했다. 중간289통과·113통과/5fixture 실패·18통과/1fixture 실패와 진단1실패는 최종에 합산하지 않는다.
fixture 실패는 원래 GPU mapping fixture 연결 누락과 기존 fixture key를 없는 것으로 기대한 시험 오류였으며 제품
안전 검사를 완화하지 않았다. 실제 로컬 sealed ELF·signed journal·own CPU watchdog의 literal 출력/정상 종료 및 TERM을
무시하는 own child 강제 정리·새 /tmp PG/API/auth/UoW·loopback TLS를 사용했고 OS/BPF/current/allocation/Kubernetes는 fixture다.

fresh 완전 offline 제품 wheel7/의존성31/module7/console26·추가 fresh wheel-only module4와 watchdog hash·source/wheel
payload541, Ruff/format21·mypy14를 확인했다. 기존 compiler와 전체 LWS manifest 네 입력도 byte 동일하다.
SQL/lock63·원본11·동결45·capture/raw·다른 baseline package를 보존했고 최종 시험/새 /tmp PG 잔여 process0이다.
보존35DB 기동/migrate·이번 실제 pilot 접촉/cluster/host/runtime/helper/Secret/GPU/managed DB/중앙 회계·원래 source/key/
outbox/Gap/Unknown 변경은 모두0이다. v0.299의 pilot 읽기는 과거 이력이지 이번 current API/schema/head 검증이 아니다.

다음 P1-O3는 같은 CRI의 sole creator/provider·설치 소유 BinaryName을 연결하고, 실제 shim이 소유한 bundle/PID/FD·image/
Secret·managed mount/CNI와 원래 OCI/custody 및 선택된 cgroup 모드를 일치시키는 scoped 배포다. 완료한 명령 일치·TERM/KILL
이력이나 동일 metadata/diagnostic을 다시 다음 작업으로 반복하지 않는다. 실제 설치 대상·권한·host 영향·자격 목적지·재시작과
타 workload 영향·원래 artifact/pin을 이용한 rollback을 기존 pilot 승인에 직접 대조하고, 동일 범위의 승인은 반복 요청하지 않는다.

이어 실제 GPU 허용·우회·기한/재시작/단절/clock 장애·모든 generation/thread/FD/context/DMA 반환과 같은 사용자 LWS의 기존
중앙 비영 정산, 지원 다중 노드 학습·추론/진척/ETA/중지/drain을 수용한다. 같은 offline 설치의 P2 공식 API/CLI/worker 사용자
여정과 P3 배포·복구·운영 runbook 및 고정 전체 RC 회귀가 남아 있다. API404·Pod 종료·원문/ACK·signal exit0·합성 fixture를
allocation/fence/물리 반환으로 승격하지 않고, 원래 Gap/Unknown·예약/Credit/호출 slot을 임의 해제하지 않는다.
