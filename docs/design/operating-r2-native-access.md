# 원래 bootstrap의 실제 거절 진단과 현재 member GET 연결

2026-11-01 · 기반 `a3366fac` · v0.829 후속 / schema066.
[검증](../evidence/operating-r2-native-access-2026-11-01.json).

## 실제 진행과 결론

이전 단계의 현재 R2 전체 입력·source4·boot별 빈 mount를 그대로 사용했다.
같은 두 노드의 현재 신원·system quota 사용0·원래 제품 배포/DB를 확인한 뒤 실제 native14
보조 Pod2와 현재 목적지만 허용하는 egress 정책2를 생성했다. 원래 caller/transport/child를 유지하고
기존 `FirstPilotDriver.bootstrap_pair_once`로 두 packet을 ready 대기 없이 전송했다.

두 원래 exec는 `review_native_access`에서 `OriginalNativeAccessRejected`·실제 exit1로 종료했다.
이는 관찰 timeout이 아니라 원래 Popen의 terminal 결과다. ready0·S1/Go child·이미지 준비·native
activation·사용자 GPU/LWS·중앙 예약·정산0이다. 자동 재전송하거나 닫힌 수명을 채택하지 않았다.

동일 공개 코드의 정확한22개 요청을 `agent-execution` 계정의 명시 SubjectAccessReview로
대조했다. 다음 필수 GET 두 개만 부족했고 나머지20개는 기대와 일치했다.

| 대상 | 처음 실제 유효 권한 | 보완 범위 |
| --- | --- | --- |
| 현재 실행 namespace의 StatefulSet | GET 거절 | 해당 namespace GET만 |
| RuntimeClass `gpu-platform-scoped` | GET 거절 | 이 이름 한 개의 GET만 |

관리자 kubeconfig의 권한 부족이나 새 cluster-admin 요구가 아니었다. 새 namespace의 실행 계정은
관리자 권한을 상속하지 않는다. 기존 `render_release_pilot_route_rbac --member-graph-only`와
`serving_catalog_scope_access`의 원래 owner/현재 Ready scope 검사·내구 intent·4UID 설치를 재사용했다.
새 권한 설계·별도 회계기·기존 scope11객체의 수동 변경은 없다.

실제 prepare→POST4→verify→정확 replay POST0/DELETE0·같은4UID를 확인했다.
설치 후 별도 명시 SAR22개는 **허용8/거절14 모두 기대와 일치**한다.
Secret GET·다른 노드/RuntimeClass·namespace 목록·StatefulSet list/watch/변경 등의 원래 거절을 유지했다.
여기서 Secret 관련 결과는 원래 코드가 요청한 namespace 전체 GET에 대한 것이며 임의 이름의
모든 가능한 요청을 시험했다고 확대하지 않는다. 새로운 Secret·exec·생성/변경 권한 추가0이다.
명시 SAR는 유효 RBAC 증거다. 새 native 계정의 실제 인증/자체 SSAR와 원래 수명 수용은 다음
새 실행에서 다시 확인해야 한다. 실패했던 bootstrap을 사후 성공으로 바꾸지 않는다.

## 현재 관측기·통신·용량

기존 관측 이미지 두 개를 실제 cache content/layer SHA로 읽고 현재 관측 모듈32개씩이 일치함을
확인했다. import·추출·lease·관측기 실행은0이다. 현재 NRI socket/socket-parent/journal-root를
기존 공식 probe로 stat3씩 확인했다. socket lease·source 생성·NRI 연결은0이다.

관측기 자신의 projected 계정은 내부 API `https://10.43.0.1:443`와 같은 클러스터 CA를 사용한다.
관리자 확인용 Rancher 주소/자격을 관측기에 전달하지 않았다. 현재 Service/EndpointSlice·Ready
control-plane workstation2를 대조했다. 원래 보조 Pod 각각에서 Rancher SNI·내부 Kubernetes SNI·
현재 R2 source API·관측기용 API IP SAN의 TLS4개를 자격 전송 없이 검증했다.

보조2/NRI2/publisher2의16개 허용 단계 조합 최대치는 pods6·requests CPU0.6/메모리1Gi·
limits CPU5/메모리3.5Gi다. 기존 quota 안에 맞았고 quota 변경0이다. server dry-run2의 default와
실제 두 CREATE UID·Calico 상태를 원래 transport로 검증했다.
기존 승인 native14·hostPID·AppArmor Unconfined·host root RO/platform-parent 및 고정 kubelet
drop-in RW·자기 Memory stage256Mi·같은 cached toolkit digest를 유지했다. 새 capability/host 경로0이다.
이번 실행은 권한 검사에서 멈춰 kubelet drop-in·서비스·driver·GPU 상태를 변경하지 않았다.

## 원래 종료·정리·자격 보존 경계

원래 caller 안에서 두 child의 exit1/ready0를 확인하고 자기 pipe FD만 닫았다.
실패는 S1/Go/native activation 전에 발생했으므로 native close 프로토콜 성공을 주장하지 않았다.
보조 Pod2와 자기 egress2만 UID/RV 조건으로 삭제했다. 기존 system 정책의 UID/spec·quota 사용0·
원래 제품 배포와 단일 소비자를 유지했다. 별도 RO helper로 각 원래 Pod UID의 mount/디렉터리
부재·underlying stage 빈 상태·이번 S1 attempt 부재·빈 native root·daemon log 부재를 확인했다.

bootstrap 과정에서 자기 Memory stage에 임시 자격 파일5개씩은 실제 작성됐다.
보조 Pod 정리 뒤 해당 mount와 자격 파일은 없어졌다. 토큰 자체를 철회했다고 표시하지 않는다.
기존 관리자 자격·source 키/epoch/원문·DB/PVC·Unknown은 삭제·회전·수동 해제하지 않았다.
API/Pod 부재를 GPU 물리 반환이나 기존 Unknown 해제 권위로 사용하지 않았다.

원래 `/tmp` 제어 기록과 backup 마운트의 같은 SHA 사본을 보존했다. 자격 파일을 복사하지 않았고
사본은 원래 FD나 수명을 대체하지 않는다. member 공용 render3파일도 원래 `/tmp`와 같은 SHA로
보존했고 설치 계획은 원래 경로를 계속 참조한다. GET-only4는 현재 scope용으로 보존한다.
종료/만료 시 원래 catalog의 UID 조건 revoke를 사용하며 scope 삭제만으로 cluster binding까지
없어졌다고 추정하지 않는다.

## 시험·실패와 검증 수준

같은4,735파일 SHA에서 서로 겹치지 않는12전체파일 **501수집/501실행/501통과**다.
7파일273 + 3파일168 + 2파일60·신규0·실패/오류/skip/중복/잔여 임시PG0이다.
로컬 실제 pidfd/ELF·새 `/tmp` PostgreSQL과 합성 scope/권한/실패·경쟁·재시작/유실 시험이다.
이501을 실제 GPU/독립 allocation·반환·정산 수용으로 표시하지 않는다.
직전584나 옛 `6ead2f77` 전수33,847과 합산하지 않는다. 현재 프로젝트 전수·새 제품 type/Go 검사는0이다.
제품/공개 script/TEST 코드는 바꾸지 않았다.

초기 시험 파일명 오류는0수집/exit4였다. private wrapper가 이 첫 결과를 선택해 실행 전 거절됐고
최종273 결과를 명시 고정했다. 초기 내부 API backend의 W1 가정은 현재 EndpointSlice의 W2와
대조해 바로잡았다. 원래 caller의 SSL context와 stage module 별칭 충돌은 CREATE 전에 발견했고
같은 부모에서 바로잡았다. 이때 원래 native child나 CREATE를 재구성·재전송한 것이 아니다.

RBAC replay의 첫 도구 요청은 완료 분기를 입증하지 못해 자동 안전 검토에서 실행 전에 거절됐다.
우회하지 않고 공개 verify/현재 SAR를 수행했다. 완료 영수증 검증 뒤 public execute가 lock 아래
`completed=True`·`api_for(write=False)`의 GET-only 경로를 사용하고 객체 부재를 POST 전에 거절함을
확인했다. wrapper에도 완료 영수증 검증을 추가하고 같은 명령을 재검토받아 실제 replay POST0을
확인했다. 공개 권한/정책을 패치하거나 최초 거절을 실행 성공으로 기록하지 않았다.

최종 공식 GET4/4는 현재 placement 의존성·같은 Draft1·quota 예약0·Credit held0를 확인했다.
scope/DB 역할은 원래 `gp_serving_scope_worker`·verify-full·같은 DB Pod를 사용했고 install/replay의
DB 경로는 현재 snapshot 조회뿐이다. 자기 DB forward·임시 DSN/CA는 각각 정리했다.

비공개 `operating-r2-native-20261101/audit.json`은182참조,
SHA `29e5b553ed098f401b0ddc453eaa3c914fd44ecdfdfbe17fec9f660fb5c33e61`이다.
직전 audit175참조·중앙933/3ab·node933/ceaac·SQL001..066·uv.lock·원본11/동결45를 유지했다.
보존35DB 시작/migrate·수동 SQL/Unknown/Credit 해제0이다.

## 다음 필수 P1-O3/R2 → P2/P3

완료 source4/전체 입력/이미지 content 검증·member4 설치를 다시 하지 않는다.
현재 scope/승인/TTL/예산·node/boot/source·합산 용량·같은 원래 설치본을 재검사한다.
실패한 packet/child는 재사용하지 않고 새 명시적 attempt와 Memory stage의 원래 수명을 시작한다.
현재22권한은 새 계정 인증/SSAR로도 확인한다.

현재 namespace는 아직 LWS webhook selector에 포함되지 않았다. 기존 공개 namespace 준비 도구로
그 namespace의 기존 selector 라벨 한 개만 UID/RV CAS하고 전역 webhook/PSA/RBAC는 유지한다.
실행 영역의 deny-only route 슬롯2개와 **기존 gateway-client 한 개**를 원래 CAS 대상으로 연결해
정확 policy inventory를 예약 전에 검사한다. 새 client 정책을 중복 만들지 않는다.
이번 라벨/route 준비는 계획만 했고 실제 변경0이다.

같은 원래 installer/Go child/live FD의 실제 이미지 준비→기존 중앙 admission/route/start→
실제 사용자 GPU/LWS/NRI/raw/archive/headACK/current·유실/재전송/재시작을 수용한다.
독립 allocation/운영 반환 심사→같은 실행의 기존 비영 원자 usage/release·원장·Credit·claim CAS·
다중노드 결과/진척·ETA/중지·drain→동일P2 공식 여정→P3 반복 복구/장애/backup·restore/RPO·RTO/
runbook/고정RC전수다. 첫 팀 사용 배포판은 아직 미완료다.
