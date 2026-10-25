# Spark 저장소 진단64 실제 단회 검증 수용

2026-10-25 · v0.829 후속/schema064 · 기준 `32cc730b`.
[검증](../evidence/client-storage-actual64-2026-10-25.json) · [현재 상태](status.md) ·
[승인된 정확한 전달물](client-storage-current-packet-approval.md) ·
[기존 고정 검증 함수](../../scripts/runtime_client_storage_qualification.py).

## 이번에 실제로 완료한 범위

사용자의 최신23모듈·두 고정 전달물·같은 helper root-memory 범위 승인을 새 기록에 결속했다.
기존 pending의 승인false/시도0·최초 자동 검토 거절·옛15모듈 자료는 수정하지 않았다.
승인된 wire를 재생성하지 않고 **원문 그대로 preflight1회 → qualify1회** 전송했다.
각 단계 직전 source907·overlay23·host/qualifier/wire SHA·현재 subject/UID/boot/exec 권한을 확인했다.
문서-only commit 때문에 product bytes를 바꾸거나 같은 범위를 재승인받지 않았다.

목적지는 기존 `gpu-operator/nvidia-container-toolkit-daemonset-jg55w` /
`nvidia-container-toolkit-ctr`, helper UID `5a209c69-1b17-49fe-bf2c-6e3d564e8750`다.
Spark node UID `3b7cf6ae-2634-45f6-9296-55f72f24035e` /
boot `1c87abbf-9d3a-4f78-b1d1-1a8e79b0b525`·현재 subject `user-25cp2`·namespace3·
helper spec/image/재시작3을 각 exec 전후 대조했다. 총32명령/32 exit0이며
resource GET20·remote exec2다. config/subject/권한 조회는 나머지10명령에 포함한다.
자격·Secret·kernel 주소·Raw는 출력/커밋하지 않았다.

RO /host chroot의 기존 prefix Python 새 프로세스2개에서만 실행했다.
기존897 payload·manifest/root stat/hash를 실행 전후 검증·보존했다.
메모리 overlay는23개 허용 목록이며 실제 import된 것은10개다. **최신907 전체 설치/ARM release 수용은 아니다.**

| 실제 검사 | 원래 exit | 내부 검증 구간 | exec 관측 wall | 결과 |
| --- | ---: | ---: | ---: | --- |
| 사전 compiled/loaded·원래39 public ABI·mapping ABI/getter 읽기1회 | 0 | 1.103초 | 1.560초 | 통과 |
| 새 원래39/getter+storage map6/free2 조합64link1회 | 0 | 17.806초 | 18.226초 | 통과 |

qualify의64 link/program ID는 각각 유일하고 tag/schema·전후 metadata가 일치하며
kernel probe miss와 BPF recursion miss는 모두0이다. 기존 trace의 map shape/ID 및
native guard epoch/stamp·arm0/admission0/error0 재검사도 통과했다.
map ID 원문 목록을 별도로 반환받은 것은 아니며 고정 소유 trace의 동일성 검사 결과다.
자기 capture 전체의 추가 FD는 실제 **303개**, close 성공·원래 FD 번호/device/inode/mode 집합 복귀를 확인했다.
이303을 storage만의 추가량12로 해석하지 않는다. 별도62 대조 실행을 하지 않았으므로
저장소-only FD 차분12는 이번에 직접 측정한 값이 아니다.

SIGALRM/current 검증 구간은45초이며 앞뒤 installed hash/import/readback은 별도다.
client는 timeout으로 원격 종료를 추정하지 않고 같은 실행을 terminal까지 관측했다.
자동 재시도·추가 capture0이다. 완료62/notrace4/GPU reset 반복0이다.
probe는 잠깐 설치됐지만 **arm/seal/표본/GPU/source/키/DB/Unknown/Credit/slot·
host 파일 설치·서비스/노드 설정·재부팅 변경0**이다.
성공해도 synthetic unqualified scope이며 source/S1·physical·fence·회계 권위는false다.
이64link는 이미 닫혔고 metadata를 새 observer/source의 권한으로 재채택하지 않는다.

## 관련 로컬 시험과 초기 기록기 실패

같은4295 tracked SHA의10전체파일에서 최종 **375수집/375실행/375통과**·1125phase·
원래 pytest exit0·경고2·실패/오류/skip0이다. JUnit 합22.970초,
pytest wall27.39초/driver wall33.236초다. 이 시험의 syscall/capture/FD 포트는 TEST이며,
위 실제 kernel 검증2회와 구분한다. 실제 결과 metadata의 기존 validator 재읽기1회와
누락/ID 중복/kernel miss/recursion miss/tag 변조의 기대 거절5개는 별도 로컬 assertion이며 pytest 수에 가산하지 않는다.

최초 관련 시험도375수집했지만 **286 call 통과 기록 뒤 로컬 기록기 INTERNALERROR/exit1**로 중단됐다.
실패 시험이 의도적으로 바꾼 `Path.open`을 기록기까지 사용한 것이 원인이다.
원래 시험/로그를 보존하고 임시 기록기만 builtin `open`으로 고친 뒤 전체10파일을 새 디렉터리에서
다시 실행했다. 제품/tests·거절 조건 변경0이며 초기286/과거375·311·562는 최종에 가산0이다.
이 로컬 재실행 동안 Spark 검사를 반복하지 않았다. 새PG/DB fixture·전체 프로젝트 수집/실행0이다.

감사 `/tmp/gp-approved64.Lqla1GAp/audit-result.json` SHA
`c018c199e2c6036371b07d8f44e8e14ed75fb043b2e3592fdffe5a76296b7320`/71참조는
승인·고정 bytes·32명령/terminal·actual64·초기 기록기 오류·최종 nodeid/phase/JUnit/PID/birth·
전후 source SHA를 결속한다. 직전77·옛63참조 및 동결45를 재검사했다.
SQL001..064/uv.lock·원본11·보존35DB·역사 Raw/Gap·실제 Unknown/Credit/slot은 보존한다.
이번 repo 제품/scripts/tests/SQL/lock 변경0이다. 이미 구현한 경로를 실제 환경에서 검증했으며
성공을 이유로 새 회계기나 optional collector를 추가하지 않았다.

## 다음 개발·시험 — 같은 P1-O3/R2에서 끝내야 할 것

**비활성64 적격성 항목은 완료**다. 같은 승인/검사를 다음 작업으로 되풀이하지 않는다.
다음은 준비된907 공식 설치물의 실제 적용과 **같은 원래 사용자/source/epoch/holder**의
실행 전 S1/내구 Raw·archive/headACK·응답 유실/재전송·키 없는 재시작/current 수용이다.
실제 효과는 기존 승인과 현재 배포 대상·영향을 대조하며, 이번 unarmed 권한을 arm/사용자 실행으로 확대하지 않는다.

배포를 막는 핵심은 여전히 **적격 physical backend의 완전한 allocation/backing/end/fence**다.
고정 R580의 기존 NVML ALL 입력 거절은 이번 ABI/link 성공으로 해결되지 않는다.
ALL 반복/부분 목록·quiet·Free/404/ACK 승격이나 공용 큐 birth를 만들기 위한 reset/서비스 중지를 하지 않는다.
현재 exact580 후보 계약의 context-less/공유·import·위임·FD/VMA·지연/GSP·실패/포화 경계를
기존 생산 경로와 연결하고 독립 증거가 닫히기 전에는 공식 GPU 실행 거절을 유지한다.
선택적인 hook/profile을 계속 늘리는 것은 다음 목표가 아니다.

이어 기존 중앙에서 같은 실제 GPU/LWS 비영 usage/release·원장/Credit·지원 실제 다중노드 →
같은P2 offline/TLS/분리 역할/migrate→owner bootstrap→check/API·CLI·worker/복구 →
P3 장애·운영·복구·고정 RC/최종 전체 회귀 수용으로 종료한다. **첫 배포판은 미완료**다.
