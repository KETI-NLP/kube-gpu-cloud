# 새 실행 구역의 실제 gateway 복귀 수용

2026-11-07 · 기반 `42448f62` · 중앙과 gateway `3e2de0ec` / schema068.
[현재 상태](status.md) · [검증 기록](../evidence/gateway-current-scope-activation-2026-11-07.json).

기존 CPU gateway를 만료된 구역에서 새 `348e6215/Ready5` 구역으로 실제 인계했다.
원래 Deployment UID·TLS·DB 자격과 생성 이력을 보존하고, 현재 중앙과 같은 runtime으로 복귀했다.
새 사용자 초안·배치 승인·사전 검사는 통과했지만 GPU 계산·비영 정산 수용은 아직이다.

## 실제 중지와 복귀

기존 [폐쇄 구역 인계 계약](gateway-closed-scope-successor.md)의 공식 도구를 사용했다.
현재 subject·node UID/boot·helper·중앙 Deployment/Secret SHA와 새 scope 승인을 먼저 확인했다.
이전 감사92참조와 원본 유지보수 계획을 바꾸지 않고 새 내구 디렉터리에서 원래 계획 bytes를 사용했다.

1. 원래 CPU Deployment2개의 UID/RV/spec CAS로 replicas1→0을 수행했다.
   두 번의 완전한 host CPU cgroup census·CRI Ready와 원래 `gp_api`/`gp_user_serving_worker`
   역할의 verify-full/READ ONLY 연결 종료를 확인했다. 이 결과는 GPU 반환·fence·회계 권한이 아니다.
2. 같은 route 서비스 계정에 기존 renderer의 제한 접근10개를 새 namespace/Queue에 설치했다.
   현재 owner·11객체 UID와 두 consumer UID/spec을 재검사했고 정확 재생 POST/DELETE0을 확인했다.
   Secret 읽기·Pod exec·직접 Pod 생성/삭제·namespace/RBAC 변경 권한은 추가하지 않았다.
3. 공식 `resume_pilot_gateway`로 현재 이미지·입력3개를 준비하고 정지 상태의 CAS3개,
   원래 Deployment의 복귀 CAS2개와 activation/seal을 수행했다.
   이미지 새 빌드/import 없이 이미 캐시된 중앙 runtime을 사용했다. 원래 Secret은 덮어쓰지 않았다.
4. 새 API Pod `1f951df9-d041-4858-bfea-ea184069d937`와 worker Pod
   `9996d35e-8a27-4511-95a5-5c4044ee5416`는 Ready/restart0이다.
   원래 UID/spec 계보·현재 이미지·새 구역·catalog10 UID를 독립 대조하고 공식 TLS API/CLI를 확인했다.

중앙 API·DB·Rancher·기존 scope-worker spec은 그대로다. 직접 host 설정·driver·BPF·reset/reboot·
DB migration·source/key/epoch·노드 원문 쓰기는0이다. 새 구역의 사용자 Pod/LWS도 아직0이다.

## 생성 도중 연결 종료의 실제 재개

두 CPU 복귀 뒤 마지막 확인에서 개발 호스트의 읽기 전용 DB 터널이360초 한도로 종료됐다.
서버의 GPU/권한 장애가 아니며, 기동 CAS나 CREATE를 자동 재발행하지 않았다.

원래 activation 원장에는 API 설정의 CreateIntent1개와 Created0개가 남아 있었다.
실제 API 설정은 원래 session/body annotation·같은 UID로 존재했다. worker 설정은
intent/객체가 모두 없어 최초 요청 전임을 확인했다. Pod Ready만으로 worker 설정 완료를 추정하지 않았다.

같은 원장의 공식 `seal`을 새 TLS 연결에서 이어갔다. API 설정은 재전송 없이 대조해 기록했고,
worker 설정만 최초 CREATE했다. 최종 설정2 UID와 실제 app 기동을 확인했다.
Installer의 새 Created 기록 수와 실제 CREATE 수를 같은 값으로 계산하지 않는다.

준비 중 새 owner의 Queue 이름과 옛 입력의 이름 불일치, 원장 동시 검사 잠금 충돌도 효과 전에
거절됐다. 원본을 보존하고 정확한 새 owner 입력·직렬 처리로 진행했다. 제약이나 권한을 완화하지 않았다.

## 새 사용자 초안과 배치 승인

같은 프로젝트 `13be347a`·물리 풀 `2ec060a6`·두 노드·허용 이미지/명령/자원과 기존 프로그램을 유지했다.
만료가 가까운 사용자 정책만 공식 CAS4→5로 갱신했다. 변경은 revision/기한이며 rate의 시작 창300초,
기존 grant·quota·예약·Credit은 연장하지 않았다.

새 사용자 Draft는 `7fc3769c-602e-4e1a-9200-ec0b9e64ab5d`, 새 배치 profile은
`813ba17e-7c70-4e31-b60d-8a5827693877/generation1`이다. Draft revision1·미예약 상태다.
운영자는 새 namespace/Queue/SA·default-deny·quota/LimitRange의 실제 UID와 새 gateway를 고정해
배치 승인을 게시했다. 과거 attempt/deadline을 복사하지 않았다.

일반 사용자의 관리자 전용 `placement-check`는 Forbidden으로 거절됐다. 이는 새 Kubernetes 권한이
필요하다는 뜻이 아니다. 기존 플랫폼 운영자 계정으로 해당 GET만 실행해 의존성 검사를 통과했고,
이미 성공한 사용자 조회3개는 반복하지 않았다. 사용자의 생성·자기 조회·quota/Credit 사전 검사도 통과했다.
위치 승인/사전 검사 결과는 예약·실행 승인·native/GPU 권한이 아니다.

## 미사용 권한과 중앙 회계 보존

새 인계와 disjoint 경로10개를 확인한 뒤 옛 구역의 원래 접근10개를 공식 철회했다.
옛 namespace의2개는 이미 없었고 잔존8개만 원래 UID/RV 조건으로 DELETE했다.
원본 manifest/receipt를 보존했다. 새10 UID는 그대로이며 철회 후 실제 배치 검사도 통과했다.

gateway 복귀까지 선택35테이블은 모두 동일했다. 최종 사용자 metadata 단계의 변경은
정책·새 Draft/intent·배치 승인4테이블과 append-only audit/idempotency뿐이다.
나머지29테이블, 과거 실행·Unknown·retirement·사용량·예약·quota·Credit·원장·source 행을 보존했다.
새 예약/hold/usage/settlement/posting은0이다.

## 검증 수준과 다음 필수 작업

실제 공식 CLI25명령 중24개 exit0과 위의 정상 권한 거절1개를 보존했다.
새 pytest 수집/실행은0이며 직전 관련321통과를 이번 통과 수에 합산하지 않는다.
제품/시험 코드는 변경하지 않았고 직전 시험의 Python/SQL/config2,372 SHA가 같다.
SQL001..068·uv.lock·원본11·동결45·내구92·CPU 관찰 코드와 보존35DB 비기동,
이전92/151참조를 대조했다. 새 `/tmp` PG나 전체 저장소 수집/전수 실행은 없다.

다음은 위 새 Draft/profile을 한 원래 paired/native·독립 관측 수명에 연결하는 것이다.
예약 전 내구 S1·이미지·현재 권한/유지보수를 확인하고, 같은 새 실행의 GPU 계산→원문/headACK→
실제 종료·재실행 차단→기존 중앙 비영 정산·반환을 수용한다.
지원 다중노드/장애 P1, 같은 설치 P2, P3 고정 RC/최종 회귀·복원은 그대로 남아 있다.
완료한 gateway 인계·권한 설치/철회·정책 갱신을 반복하거나 종결된 옛 attempt를 재실행하지 않는다.
