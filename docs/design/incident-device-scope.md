# 사고 복구의 장치 기준 고정과 같은 사고의 재계획

2026-11-04 · 기반 `085e9862` · v0.829 후속 / schema067 유지.
[직전 사고 접수](lost-evidence-incident-intake.md).
[검증](../evidence/incident-device-scope-2026-11-04.json).

후속 [유지보수 사전 pin·커널 전환 journal·독립 검토](incident-maintenance-history.md)를 구현했다.
아래 해당 생산자/검토 미구현은 이 증분 당시의 기록이다. 실제 유지보수 제어·현재 GPU 재수용·
최종 사고 회계와 실제P1/동일P2/P3/RC는 계속 남아 있다.

## 실제 조사로 확정한 대상과 한계

현재 같은 두 노드의 NVIDIA kernel proc에서 GPU UUID/PCI 위치/장치 major·minor와 boot를 읽었다.
기존 helper/노드 UID·boot/중앙 API를 전후 대조했다. source4의 현재 등록과 비교했을 때
같은 R2의 두 rank에 해당하는 UUID·boot가 모두 일치했다. key/source 원문을 노드 밖으로 복사하지 않았다.

두 노드의 관리 GPU parent cgroup과 root cgroup-device program은 현재0이다. 이 부재로 과거
GPU 실행 종료나 재실행 차단을 판정하지 않는다. 고정 서비스 상태 조회에서는 두 노드 모두
RKE2 agent·persistenced가 active였고 Spark의 gdm·Ollama도 active였다. 이 목록은
모든 GPU 보유 프로세스의 전칭 열거가 아니며, 정상 서비스 중지나 node reboot를 수행하지 않았다.

따라서 원래 graph/custody가 필요한 기존 Owned 정리를 새 owner에 채택하는 방식은 사용하지 않는다.
다음 구현은 이 장치 기준에 고정한 **사고용 유지보수 제어와 재수용**이다. 현재 Kubernetes guard의
새 Pod 차단과 호스트의 기존 실행 종료·장치 접근 회수는 별도 단계다. root 연결이 없다는 이유로
정리 성공을 만들거나 GPU reset/global backing 연구를 새 gate로 추가하지 않는다.

## 중앙에 고정한 등록 신원

기존 사고 계획의 target에 `registered_device_scope`를 추가했다. 해당 tenant/project·논리
node UID에 속한 현재 allocation/release source만 읽는다. source id/epoch/revision/revoked·
등록 본문 SHA를 고정하고 원래 source 등록기의 advisory lock과 각 source SHARE 잠금을 재사용한다.
회전/철회뿐 아니라 같은 node에 새 active source를 삽입하는 경쟁도 보호한다.
등록 신원을 조회할 뿐 source를 만들거나 capability를 변경하지 않는다.

각 rank에는 정확히 한 active allocation/operational-release 쌍이 필요하다. 기존 등록 parser로
body와 row 신원·세대/tenant/project를 대조하고 cluster/node/boot·authority binding·device 집합,
서로 다른 source/principal/public key를 검사한다. rank별 장치 수는 균등한 원래 예약 수량과
맞아야 한다. 총합만 같은 비대칭 rank도 거절한다. 누락/중복/철회·물리 profile 대체·신원 불일치는
이유를 반환하고 host 검증 준비 상태를 false로 둔다. source 조회와 target 크기에 상한이 있다.

`ready_for_host_verification`은 등록상 후보가 갖춰졌다는 뜻이다. `host_verified`,
`historical_allocation_verified`, 기존 `device_scope_resolved`와 모든 실행/차단/반환/정산 권한은
여전히 false다. 실제 API 메모리의 공개 SELECT/순수 함수 검증은 gp_api verify-full TLS·
REPEATABLE READ READ ONLY로 수행했다. 이 진단에서만 source row 잠금을 생략하며
생산 API의 기본 잠금은 유지한다. 새 API 설치·실제 접수·회계 쓰기는 아직 없다.

## 불변 기준과 재계획

처음 완전한 등록 후보를 접수하거나 재계획할 때 `registered_device_baseline`을 불변 사건에
고정한다. 이는 원래 allocation/호스트 종료 증명이 아니라 유지보수 전 대상의 등록상 기준이다.
나중에 source epoch/boot가 바뀌어도 같은 node/rank/GPU UUID를 유지하고 처음 baseline을
보존한다. 다른 장치로 기준을 옮겨 과거 예약을 푸는 재계획은 거절한다. 실제 제어 전에는
별도 host 신원과 제어 intent를 확인·기록해야 하며 새 boot 등록만으로 fence를 수용하지 않는다.

POST `/api/v1/user-serving-deployments/{id}/incident:replan`과
`gpuctl serving incident-replan ID --incident-id UUID --previous-request-sha256 SHA
--plan-sha256 SHA --revision N --reason 사유 --key KEY`를 추가했다.
입력은 원래 요청의 전체 SHA와 현재 plan/CAS를 모두 지칭한다. 같은 사고 ID/처음 requester를
보존하고 request revision·replan actor·이전 요청 SHA·변경 target을 새 불변 사건으로 추가한다.

차단 심사 전 AwaitingFencing만 지원하며 이미 권한이 생긴 결과를 되감지 않는다. 같은 대상은
원래 요청을 조회하고, 바뀐 대상만 명시적으로 재계획한다. 자기 재계획 사건은 자기 plan을
무효화하지 않는다. 현재 관리자 재검사, 멱등 replay, 동시 요청의 단일 revision, 감사 실패 원복은
기존 intake와 같다. 후속 독립 심사는 전체 불변 계보의 기여자와 현재 권한을 대조해야 한다.

## 시험과 원래 자료 보존

고정 최종 source의 관련3전체파일은 **64수집/64실행/64통과**·신규25·실패/오류/skip/중복0이다.
정확한 수집/JUnit ID, 전후 제품/TEST10파일 SHA, pytest/원래 실행기 exit0·320.52초·경고2건을
확인했다. 기존 운영 원문/기동 전 pin/Owned 심사23개와 최초 사고 접수16개도 같은 실행에 포함된다.
Ruff/format8파일·mypy7파일을 통과했고 fresh `/tmp` PG fixture 종료·보존35DB 비기동을 확인했다.
요구사항268행·원본11 hash·설계 링크9,826/인계 링크7,013·동결45 SHA·baseline SQL53 SHA와
SQL001..067/lock 미변경·diff도 대조했다. 최초 보존 검증기의 migration 목록 형식 가정 오류는
검증기 입력 처리만 보정했으며 제품 시험 수에 포함하지 않는다.

전체는 **35,093수집만/전수 실행·통과0**이다. 이전35,068 ID를 모두 보존하고 신규25가 정확히
이번 파일·관련 실행에 포함됨을 대조했다. 최초 재계획 응답 dict 오류의11통과/1실패,
miniforge 실행의49통과/11 native fixture 오류, 최종 rank별 coverage 보정 전64통과는 제외했다.
miniforge ELF의 group-write775는 기존 엄격 실행 검사에 거절되므로 검사·인터프리터 권한을
완화하지 않고 기존 지원 system Python으로 최종 실행했다. 기존 raw/실패 원본을 유지한다.

원래92파일/248,334바이트를 고정 manifest SHA로 대조한 뒤 같은 개발 호스트 backup 볼륨의
비공개 `.local/regression-evidence/incident-device-scope-20261104/original-r2-retained`에도
복사·fsync했다. 디렉터리0700/파일0600이며 원래 `/tmp` 자료와 복사본의92 SHA가 모두 같다.
원래 파일 삭제/수정·새 key/FD custody 재구성·과거 할당/반환/권위 생성은 없다. 복사 작업은
완료 영수증과 실행 프로세스 종료를 확인했으며 관측 timeout 때문에 재실행하지 않았다.

비공개 감사31참조 SHA는 `8c298971e8287c835188f3652e7e95ddd090c11bf4451cf993de7314d51571c7`다.
실제 수용 수준은 현재 source/장치 신원의 읽기 대조와 자료 내구 보존까지이며 실제 새 API 배포·
사고 접수/회계·기존 실행 종료·GPU 재수용/비영 정산 수용은 아니다.

## 다음 구현

장치/node/boot 후보의 조사와 등록 고정은 이번 묶음에서 완료한다. 같은 조회/source 회전을
다음 gate로 반복하지 않는다. 다음은 이 baseline에 묶인 실제 maintenance intent와 제한된
제어 실행기·긍정 종료/장치 소유권 재수용 생산자다. 원래 제어가 불가능하면 node 유지보수의
서비스/DB·Rancher·스토리지 영향과 복구 순서를 구체화하고 기존 승인 범위와 대조한다.
restart를 사용하는 경로라면 변경된 실제 kernel boot와 같은 장치·옛 자격/실행 재생성 차단을
함께 검증해야 하며 단순 재부팅 요청/새 source/Pod 부재만으로 성공하지 않는다.

이어 현재 독립 심사·기존 중앙 운영 부담/hold/quota 원자 처리와 응답 유실/경쟁/재시작을
완성한 뒤 실제 새 GPU 사용자 실행·비영 정산/다중노드→동일P2→P3/RC로 진행한다.
SQL001..067·uv.lock·원본11/동결·원래 원문/Unknown·보존35DB를 보존한다.
