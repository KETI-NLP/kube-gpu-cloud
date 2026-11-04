# 사고 driver 검증 입력의 source 전용 읽기

2026-11-04 · 기반 `5fb9161a` · v0.829 후속 / schema067 유지.
[기존 driver journal](incident-driver-probe.md) · [직전 실제 결과](incident-source-transition-current-probe.md).
[이번 검증](../evidence/incident-driver-source-read-2026-11-04.json).

후속 실제 수용: [968 공급·양 GPU source 서명 journal·중앙 보존](incident-source-driver-acceptance.md).
아래 미공급 표기는 이 구현 단계의 이력이다. 다음 실제 단계는 독립 최종 심사/기존 중앙 사고 종결이며 공급을 반복하지 않는다.

노드의 정식 driver 검증 부모가 관리자 토큰을 받아야 했던 경로에 최소 읽기 위임을 추가했다.
노드는 기존 release source 자격을 원래 영속 파일에서 읽고, 자기 노드의 현재 입력만 조회한다.
기존 서명 journal·중앙 보존·독립 심사 경로는 유지한다. 읽기 위임은 GPU 실행·fence·예약/Credit 해제 권한이 아니다.

## 위임 범위와 현재성

관리자가 원래 배포 revision·현재 plan SHA·대상 node UID와 이유를 제출하면, 기존 group 불변 이력에
5분짜리 `LostEvidenceDriverReadDelegated`를 기록한다. 현재 node 입력 SHA·release source ID/epoch/revision·
위임자 principal revision과 만료를 고정한다. 새 bearer·키·JWK나 provider별 역할 claim은 발급하지 않는다.
같은 멱등키의 재생은 원래 영수증만 반환하며 유효기간을 연장하지 않는다.

source 조회는 다음 조건을 매번 재검사한다.

- 현재 release source token·비철회 상태와 같은 tenant/project custody.
- 최신 불변 위임, 위임자의 활성 관리자 상태와 고정 principal revision.
- 같은 deployment/group/node·source 세대와 다시 계산한 전체 node 입력 SHA.
- 발행 이후·만료 이전 시각. 느린 plan/source 조회 후에도 만료를 다시 검사한다.

응답은 자기 node 입력1개·공개 위임 pin과 모두 false인 기존 권한 flag뿐이다.
다른 노드 입력·관리자/source token·token hash·private key·전체 probe 이력은 반환하지 않는다.
관리자 JWT·사용자 token·allocation source 자격의 fallback은 없다. 성공과 오류 모두 no-store/no-cache다.
source 회전·철회, 위임 교체·만료 또는 위임자 비활성/권한·revision 변경 뒤에는 과거 응답을 현재 입력으로 재생하지 않는다.

위임 기록은 관측/회계 target의 event head에서 제외해 스스로 현재 plan을 무효화하지 않는다.
반대로 독립 심사의 기여자 목록에는 위임자를 포함한다. 위임자는 기존 driver 독립 심사를 겸할 수 없다.

## 기존 잠금과 원자 기록

첫 token hash 조회는 custody/위임 발견만 하며 권한이나 원문을 반환하지 않는다.
이후 기존 관리자 인증과 같은 tenant 배타 잠금 → 현재 위임자 → Credit → deployment/group/workload/예약 →
source 등록 공유 advisory/행 잠금 → 현재 source 인증 순서를 지킨다.
source를 먼저 잠그거나 동시 reader의 SHARE→UPDATE 승격 교착을 만들지 않는다.
위임 event·기존 operations 멱등 기록·감사는 같은 트랜잭션으로 commit/rollback한다.
새 저장소·회계기·migration·OIDC provider 설정은 추가하지 않는다.

## 공식 API와 실행 순서

| 경로 | 용도 |
| --- | --- |
| POST `/api/v1/user-serving-deployments/{id}/incident/driver-probe:delegate-source-read` | 현재 관리자·If-Match·멱등키로 node 입력 읽기 위임 |
| GET `/internal/v1/incident-driver-inputs/{id}` | 기존 release source 자격으로 자기 node 입력만 현재 조회 |
| `gpuctl serving incident-driver-delegate-source` | 위임 요청 document·revision·key 제출 |
| `python -m gpu_platform_agent.incident_driver plan/run --source-read` | 원래 source token 파일을 사용하는 실제 TLS 조회 |

필요한 코드 공급과 실제 GPU 접근 경로 확인을 먼저 끝낸 뒤 위임을 발행한다.
노드 CLI에는 현재 CA/origin·source token 파일·현재 node·버전 libcuda 경로/SHA를 명시한다.
`run`은 기존 private 영속 source 키와 원래 형태의 `incident-driver-probe/v1` journal을 사용한다.
GPU를 배정받지 않은 helper의 접근 실패는 기존 Dispatch 전 FD 검사로 거절한다.

`DriverProbeRemote`는 source 읽기 모드·경로·원래 transport/PID를 pin한다. 현재 입력을 native 효과 전후에
실제 HTTPS로 다시 읽으며, 자식에는 원래대로 공개 binding/host·library FD만 전달한다.
위임이 효과 후 만료/철회/교체되면 자기 CUDA 자원은 정리하되 Completed를 기록하지 않는다.
남은 Dispatch는 같은 journal에서 재발행하지 않는다. 기존 실패 journal을 삭제·초기화하거나
새 directory의 결과로 과거 실패를 성공 처리하지 않는다.

양 노드 원문이 적격이면 관리자가 기존 `incident-driver-retain`으로 보존한다.
source 자격에는 이 POST나 review·사고 회계 권한을 주지 않는다. `source_handover_ready`와 적격 driver
journal이 결합된 현재 cut도 최종 사고 심사·회계를 대신하지 않는다.

## 검증과 남은 실제 수용

새 `/tmp` PostgreSQL/API·현재 자격·불변 이력·서명 journal의 로컬 연결을 시험한다.
host/CUDA는 명시적 TEST이며 기존 중앙 수용과 원장/Credit 불변을 같은 실행으로 대조한다.
위임 전/후·source 회전/철회·관리자 철회·정확한 만료 경계·느린 조회·동시 요청/조회·commit 응답 유실·
감사 실패·프로세스 재시작과 CUDA 정리 후 철회/교체를 포함한다.

고정 관련12전체파일 **375수집·실행·통과**, 신규34·실패/오류/skip/중복0이다.
네 묶음34/119/84/138의 정확 수집/JUnit ID·전후2,442 SHA와 Ruff/format10·mypy9를 대조했다.
전체 **35,495수집만/전수 실행·통과0**이며 이전35,461 ID를 보존했다.
예비 import 수집1오류·fixture UUID 불일치의11통과/1실패·확장 전31통과는 최종 수에 더하지 않았다.
SQL001..067/uv.lock·원본11/동결45·원래92 SHA쌍과 직전 실제 감사182참조를 보존했다.
보존35DB 비기동·실제 cluster/GPU/제품 회계 변경0이다.

실제 클러스터에는 이 변경을 아직 공급하지 않았다. 직전 양 GPU의 별도 진단2건을 이 새 경로의
실제 서명 journal 수용으로 계산하지 않는다. 다음은 필요한 offline 코드 공급 → 원래 source10을 쓰는
적격 실제 journal2개와 기존 중앙 보존 → 독립 최종 심사·기존 중앙 원자 사고 종결이다.
source 회전·Before/reboot·백업을 다시 만들거나 관리자 자격 목적지를 넓히지 않는다.
