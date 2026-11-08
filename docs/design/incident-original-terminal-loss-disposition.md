# 종료 응답 유실 사고의 실제 공식 종결

2026-11-08 · 제품 `8b005b68` · 기록 기준 `3dbb8626` · schema068.
[최신 상태](status.md) · [유실 계약](incident-original-terminal-loss.md) ·
[직전 실제 공급](incident-original-terminal-loss-installed-supply.md) ·
[이번 실제 검증](../evidence/incident-original-terminal-loss-disposition-2026-11-08.json).
첫 배포판은 미완료다. 이번 사고 종결은 정상 사용자 GPU 실행·비영 사용량 정산 수용이 아니다.

## 같은 원래 사고만 처리

deployment `970e48c7-ee25-45c0-a8e7-b241b3692145`, group `cafe3acd-2b02-4379-8fbd-0c9b6d9437d6`,
attempt `07b380e8-387a-44ea-a793-d53f7ce99604`, incident `c9fd7a63-7444-4786-b14c-c8feb4c59005`만 처리했다.
현재 Rancher 주체·cluster/node UID와 boot·기존 helper·중앙/gateway Pod와 Secret/Deployment 입력을 재검사했다.
새 실행·프로젝트·장치 별칭을 만들거나 과거 종결 사건을 재개하지 않았다.

기존 mixed custody `e530a2c6`를 그대로 사용했다. workstation1은 실제 수신한 원래 종료 기록이고
Spark는 계속 **OriginalTerminalLost**다. transport exit0·Failed holder를 원래 종료나 GPU 반환으로 승격하지 않았다.
사후 원래 native FD owner를 재구성하거나 거절된 port flag를 초기화하지 않았다.

## 실제 S1 차단·봉인과 현재 source 검증

새67e6b327 설치본의 공식 `incident_native_retirement retire|status`와 `incident_s1_write_fence`를 사용했다.
원래 S1 두 파일의 SHA·header/head·directory pin·합계24,576바이트와 빈 event 이력을 확인하고,
같은 writer 잠금의 시작 차단 표식·실제 read lease·immutable flag·쓰기 EPERM을 수용했다.
표식을 모르는 기존986 Python의 쓰기 open도 EPERM이다. 원래 bytes·marker·봉인 영수증은 정확 재생에서 같았다.
operator 자격은 기존 승인 helper 목적지의 `/run` tmpfs에만 두고 정리했다. GPU·서비스·driver·DB 쓰기는 이 단계에 없다.

기존 release source 각각에 현재 own-node 조회만 5분 위임했다. source ID/key/epoch/revision은 회전하지 않았다.
같은 새 설치본 `incident_pre_native plan|run|status`로 각 노드의 자기4KiB context 생성·패턴 검사·free/destroy와
네 번째 적격 기록을 보존했다. W1은 기존 profile, Spark는 유실 전용 profile이며 terminal 인자를 주지 않았다.
각4기록의 run/status/명시적 재생 bytes가 같고 status/재생에서 GPU를 다시 호출하지 않았다.
이 새 계산은 과거 계산·사용량·물리 반환 증거가 아니다. source119·원래 root inode/빈 상태·봉인은 독립 읽기에서도 같다.

## 최종 조회 실패의 원인과 제한된 보완

source 기록 보존은 성공했지만 최초 별도 reviewer의 최종 cut GET이 `ServingScopeUnavailable`로 거절됐다.
결정 요청 전이므로 이 실패 뒤에도 예약/보류를 유지했다. 실제 고정 transport에서 cluster·두 노드는200,
사고에 고정된 현재 사용자 namespace만403이었다. 중앙 route 계정의 이름 한정 namespace 신원 GET 누락이었다.
trial namespace의 별도403을 사고 대상의 원인으로 단정하지 않았다.

기존 공식 `render_incident_identity_reads`로 같은 중앙 `gpu-platform-route` 계정에 GET-only 두 객체를 생성했다.
`gp-incident-current-42a4df14274b97d9`의 ClusterRole UID는 `33d8fe13-19f3-401c-b1d0-e99e5d9244b2`,
Binding UID는 `63c2d7cd-35bf-4c64-b3f7-d9388c525a90`다. 현재 UID 대조·server dry-run·원래 권한 보존·정확 readback을 거쳤다.
대상은 kube-system/현재 사용자 namespace와 원래 두 노드의 이름 한정 GET뿐이다. Secret·Pod exec·실행·RBAC 쓰기 권한은 없다.
같은 설치의 현재 신원 확인용으로 보존하며 삭제가 필요하면 이 UID에 조건을 걸어야 한다.

넓은 `/run` 설정/자격 탐색 진단은 안전 검토에서 거절되어 실행하지 않았다. 공개 Pod command의 정확한
`/runtime/config.json`과 기존 설치 transport GET만 사용한 대안으로 진단했다. 직접 자격 탐색/해시 수집은 실행하지 않았다.
또 초기 개인 어댑터의 역사적 `context` 모듈명 충돌은 host intent 전에 중단됐고 고유 이름으로 보정했다.
제품 검사나 권한 조건은 완화하지 않았다. 성공한 GPU/retain/조회 두 개는 반복하지 않고 실패한 reviewer GET suffix만 이어갔다.

## 기존 중앙 원자 결정과 보존성

최종 소비자는 `incident-original-terminal-loss-readmission-input-cut/v1`을 실제 수용했다.
`original_terminal_loss=true`, `original_terminal_verified=false`, `pre_native_non_acquisition_verified=true`이고
kernel transition·물리 반환·정상 정산·실행 허용은 false다. runtime/청구/slot 노출이 없는 같은 pre-FIRST 사건에 한정한다.

기존 별도 플랫폼 계정의 공식 `incident-resolve` 결정은 **`0f4366dc-5bd6-4570-b7ae-5aa4440a4729`**다.
`ResolvedOperatorBorneUnmeasured`로 이번 예약GPU2·Credit보류1,020μC·연결quota6개만 반환했다.
금액0의 기존 `IncidentDisposition` posting1개이며 가짜 사용량이나 손실액을 만들지 않았다.
미측정 과거는 Unknown, 손실/상한은 null, 원래 attempt 영구 retirement는 유지한다. 현재 사고 node 격리만 해제됐다.
별도 계정은 독립된 사람의 심사가 아니다.

gp_api/verify-full/REPEATABLE READ READ ONLY35테이블에서 결정 전후 변경은 정확7테이블이다.
이번 reservation/hold와 quota6개만 바뀌고 posting/event/audit/idempotency 각1행만 추가됐다.
다른28테이블·기존 불변 이력·다른 실행은 같다. 같은 key 별도 CLI 재생과 최종35 snapshot은 추가 변경0이다.

이번 중앙 공식 CLI23개 중22 exit0·최초 cut GET 거절1개, 노드 공식 CLI20 exit0을 보존했다.
새 pytest 수집/실행/통과는0이다. 제품/시험/SQL/lock 소스가 같아 직전 설치본369를 재실행하거나 합산하지 않았다.
SQL001..068·uv.lock·원본11/동결45/내구92·기존5,906참조 audit·보존35DB 비기동을 확인했다. 새 로컬 PG도 기동하지 않았다.
이번 audit173참조 SHA는 `851f6ff143f719de94c9c4d0e11a3e92a6262be06bc81a902b507fb012282b15`다.

## 다음 필수 개발·시험

다음은 **kubelet 재시작과 독립된 installer 제어 수명/응답 보존**이다.
로컬 연결 유실·부분 송신·재시작·중복·철회·현재성 시험과 실제 GPU 없는 재시작 수명으로 먼저 수용한다.
새 listener/host unit/자격 수명이 필요하면 대상·영향·원복을 명시하고 기존 승인과 대조한다. argv 이름 변경으로 우회하지 않는다.
그 전 새 사용자 GPU는 실행하지 않는다. 이후 같은-ID 정상 GPU·독립 raw/headACK·종료/차단·비영 정산 P1,
지원 다중노드/장애 P1→같은 설치 P2와 필수 개인 glue 공식화→비영 복원/RPO·RTO/고정RC·전체 회귀 P3다.
완료한 사고·공급·source/driver 회전은 반복하지 않는다.
