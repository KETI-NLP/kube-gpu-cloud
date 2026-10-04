# GPU 실행 경로의 중앙 현재 권한 연결

2026-10-05 KST, v0.295, 기준 `50a8b6a`, schema062. 원래 GPU handler와
[상호 TLS 연결](runtime-control-transport-v0294.md)에 중앙의 현재 운영자·사용자·프로젝트 정책 검사를 연결했다.
새 GPU 권위나 회계기는 만들지 않는다. [검증 기록](../evidence/runtime-central-permissions-v0295-2026-10-05.json)은
개발 호스트의 실제 API 인증·새 /tmp PostgreSQL·loopback TLS·sealed ELF 시험이며, OS/BPF/allocation provider는 fixture다.
실제 pilot 배포·GPU 계산·독립 allocation/fence·전체 물리 반환·같은 LWS의 비영 정산은 아직 수용하지 않았다.

## 중앙 조회 계약

구현 위치는 [순수 계약](../../packages/evidence/src/gpu_platform_evidence/runtime_permissions.py),
[중앙 서비스](../../packages/server/src/gpu_platform/application/runtime_permissions.py),
[HTTP 경로](../../packages/server/src/gpu_platform/transport/runtime_permissions.py),
[노드 권한 reader](../../packages/agent/src/gpu_platform_agent/runtime_permission_reader.py)다.

`POST /internal/v1/runtime-permissions:check`는 현재 제품 운영자만 사용할 수 있는 조회다. 기존 요청 인증과 OIDC 처리를
재사용한다. 현재 policy admin뿐 아니라 해당 프로젝트에서 원래 사용자 실행을 관리할 권한도 요구한다. 사용자·다른 프로젝트의
admin·allocation ingest bearer는 이 경로의 운영자 자격을 대신하지 못한다. DB와 통신하는 별도 권위 서비스를 만들지 않았다.

입력은 profile·fresh nonce·원래 실행 reference·closed operation·phase뿐이다. reference는 원래 group/attempt/binding,
allocation/generation/rank, cluster/node/boot/Pod/container, spec/allocation/target/custody SHA와 start_before/deadline에 묶인다.
현재 group의 user-lws-v1 binding·전체 두 rank·namespace/queue/scope와 원래 target SHA를 대조한다. start_before 해시는 기존
노드 계약과 같은 UTC 표현으로 정규화한다. 이 대조는 원래 중앙 바인딩의 일치 검사이며, 요청의 Pod/boot/allocation 신원이
실제로 할당되었다거나 custody가 물리 장치를 소유한다는 증거가 아니다. 독립 provider가 해당 사실을 별도로 집행해야 한다.

중앙 transaction은 기존 tenant 인증 잠금→Credit 보호→deployment→group→workload 순서와 현재 권한·정책 검사를 재사용한다.
조회는 commit·audit·새 reservation·hold·grant·usage/release·ledger·Credit posting을 만들지 않는다. 기존 Unknown을 시간 제한이나
새 조회 성공으로 해제하지 않는다. source 등록·회전·철회 같은 기존 변경 API의 CAS·멱등성·원자 감사는 변경하지 않았다.

## 신규 실행과 원래 실행 복구

| 경로 | 중앙 검사 | 원래 노드 검사 |
| --- | --- | --- |
| 새 Create/Start/device allow/deadline 설치 | 현재 사용자 submit 권한, 원래 제출 이후 철회 이력, 현재 정책 SHA, Run/generation, Submitted/LWS UID, start window/deadline, 기존 reservation/Credit 집행 | 기존 allocation/source/OS/device/deadline/fence와 현재 permission/ownership |
| 원래 Known 결과 확인 | 현재 운영자·프로젝트 권한, 원래 group/binding/target/generation | Known 무재실행, 원래 custody와 현재 permission/ownership |
| 원래 Kill/Delete/deny/관측·기한 정리 | 현재 운영자·프로젝트 권한과 원래 실행 소유 관계 | 기존 owned 복구·native 신원·현재 permission/ownership, launch source/시간 손실과 분리 |

phase는 원격 GPU caller가 선택하지 못한다. `CentralRuntimePermissions`가 같은 원래 journal에서 계산한다. admission operation에
결과가 없거나 Dispatch의 exit_code가 None이면 `NewAdmission`이다. intent를 이미 기록했지만 효과 전/후 검사 중인 호출을
`Owned`로 낮추지 않는다. 결과가 보존된 Known은 재실행 없이 Owned 검사로 확인한다. Unresolved는 다시 실행하지 않는다.
사용자 권한을 복원해도 이전 제출의 철회 이력은 없어지지 않으며, 현재 운영자 권한 자체가 사라지면 복구 조회도 거절한다.

## 원래 authority와 원격 현재성

운영자가 같은 원래 `RuntimeDispatchAuthority`와 target, 기존 native current_reader, 중앙 transport, 정확한 controller peer DER SHA를
명시적으로 조립한다. current_reader가 없는 positive default는 없다. 중앙 결과를 받은 뒤 원래 native provider를 다시 읽고
permission/ownership은 각각 기존 값과 AND로 결합한다. allocation/source/deadline/fence 값은 변경하지 않으며, 중앙 True가
native False를 덮어쓰지 못한다. 상호 TLS의 current authorize callback에도 같은 원래 lease 아래 이 조회를 연결한다.

HTTP는 기존 `AuthorityRemote`의 고정 origin·private CA pin·redirect/proxy 거절·bounded JSON을 재사용하지만, credential은
현재 제품 운영자 credential이다. allocation ingest bearer를 재사용하지 않는다. transport의 allocation kind는 기존 라이브러리
슬롯일 뿐이다. 실제 배포는 HTTPS와 원래 credential 목적지를 별도로 고정해야 한다. 로컬 HTTP는 loopback fixture만 사용했다.

현재 제품 운영자 credential은 다른 기존 admin API에도 권한이 있을 수 있다. 이번 로컬 조립이 해당 credential을 모든 node나
사용자 Pod에 배포하는 승인은 아니다. 실제 worker/CRI 배포에서는 보유 주체·프로젝트 범위·유효 기간·회전·노출 시 영향을
검토하고 기존 승인과 대조해야 한다. 기존 relay/source credential 목적지 승인으로 제품 admin credential의 새 목적지를
소급 허용하지 않는다. 이 증분에는 자동 credential 발급·Secret 생성·node credential 설치가 없다.

매 조회에는 새 nonce를 사용하며 응답의 request/target/custody SHA와 정확한 false 권위 ceiling을 검사한다. observed_at은
로컬 요청 전후 시간의 ±2초 안이어야 하고 조회는 10초 이내이며 clock 역행/naive 시간은 거절한다. cache·자동 retry는 없다.
중앙 transaction을 native 효과 동안 계속 보유하지 않는다. 따라서 이 조회는 분산 원자 fence나 독립 deadline이 아니다.
실제 allocation/revocation writer는 원래 custody와 협력하여 물리 집행을 직렬화해야 한다. nonce/TLS/ACK/정책 응답만으로
allocation·physical return·accounting·settlement·execution 권위를 부여하지 않으며 해당 ceiling은 모두 false다.

## 시험과 보존

신규55개는 안정화 후 최종 관련45파일의1,921/1,921 통과에 포함된다. 수집/실행/통과1,921/1,921/1,921·1,005.30초이며
실패/오류/건너뜀0·경고2다. 전체318파일7,410개는 수집만 했다. fresh 완전 offline 제품7/의존성31/module7/console26·
source/wheel payload534·별도 fresh wheel-only 신규 module4 import·Ruff/format7·mypy4를 확인했다. 초기 import 오류1개,
첫 집중21통과/5실패/fixture setup오류15개는 UTC 정규화·fixture 연결로 보정했다. 보정 후 확대52통과/1실패211.05초는
기존 정보 비공개404 응답을 예상하지 못한 assertion 문제였다. 정상404 기대 보정과 추가 OIDC/효과 후 철회4개는17.89초에
통과했고, 이후 안정화된 소스의 최종 관련 실행을 끝까지 읽었다. 중간 결과를 최종 집계에 합산하지 않는다.

신규 시험은 현재 운영자/프로젝트/사용자 철회·복원, 다른 프로젝트 admin, OIDC 서명과 DB 권한, generation 취소, 기한 경계,
native False 보존, 응답 대체/시간 지연/단절, native 읽기 직전 변경, Dispatch 전후 철회, 32경쟁, Known 응답 유실·Unresolved
Receipt 유실과 원래 journal 재개를 검증한다. native ELF는 OCI container/GPU 프로그램이 아니며 source·OS·BPF의 positive 값은
fixture다. 전체 수집과 실제 통과, 초기 오류·중간 통과·최종 관련 집계를 합산하지 않는다. 실제 결과와 source/wheel/JUnit hash는
검증 JSON 및 [최신 status](status.md)를 우선한다.

SQL001..062·uv.lock·원본11·동결45·원래 capture/raw·기존 runtime/회계 경로를 보존한다. DB 시험은 새 /tmp PostgreSQL만 쓰며
보존35DB는 기동/migrate하지 않는다. 실제 cluster/host child/unit/GPU/Secret/managed DB·original source/key/outbox/Gap/Unknown
변경은 없다. product image v0.259/schema062는 이전 관측이며 이번에 재조회하거나 새 wheel을 실제 pilot에 배포하지 않았다.

## 다음 필수 구현과 실제 시험

P1-O3의 다음 구현은 실제 exclusive allocation producer/current provider와 worker/CRI 실행 경로를 이 중앙 권한·인증 port에
연결한 scoped 배포다. 고정 artifact/rootfs/명령·분리 host child/key/journal 지속성·listener/peer/operator credential 목적지·mount
내용/namespace inode·권한·타 workload 영향·rollback을 기존 isolated pilot 승인과 대조한다. 같은 승인이나 완료한 diagnostic을
반복하지 않는다. 현 사용자 LWS Kubernetes worker가 자동으로 새 runtime port를 사용한다고 주장하지 않는다.

이어 실제 runc 초기 준비·GPU 계산/우회·독립 기한·manager/handler 재시작·단절/clock·전체 generation/thread/context 반환과
같은 LWS의 기존 중앙 usage/release·원장·Credit 비영 정산을 검증한다. 지원 GPU 다중 노드, 동일 offline 설치의 공식 P2 사용자
여정, P3 배포/장애/복구 수용과 고정 전체 RC가 남아 있다. 선택 기능은 추가하지 않으며 첫 배포판은 미완료다.
