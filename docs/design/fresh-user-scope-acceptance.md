# 새 사용자 실행 구역의 실제 준비

2026-11-15 KST · 기반 `5edf88fd` · [현재 상태](status.md) ·
[검증 기록](../evidence/fresh-user-scope-acceptance-2026-11-15.json).

## 실제로 바뀐 것

기존 개발 클러스터·제품 설치·프로젝트 `13be347a`·pool `2ec060a6`와 두 GPU 노드를 유지했다.
현재 관리 신원·지정 node UID/boot·API Pod UID·Secret UID/전체 hash 및 원래 CA/SNI를 확인했다.
3노드 Ready와 기존 scope worker replicas1을 관측했다. Ready는 물리 반환 증거가 아니다.
보존35DB를 시작하거나 migrate하지 않았으며 실제 DB 변경은 기존 공식 API/worker 경로만 사용했다.

- 새 scope: `ae62a1b8-95f7-405d-b2a4-19d8e25b0e21`, **Ready revision5**.
- namespace: `gpu-platform-p-13be347a-ae62a1b895f7`, UID `664580fb-2507-4e30-9db3-e94eccb5b838`.
- Queue: `gp-serve-ae62a1b895f7`. 기존 renderer의 quota/LimitRange/default-deny·SA/제한 RBAC를 포함한 **11객체**의 UID를 확인했다.
- 사용자 정책: 공식 CAS **5→6**. 기존 허용 이미지·명령·자원·저장소·참조 권한은 유지하고 revision/기한만 새 실행에 맞췄다.
- 새 사용자 Draft: `01dd10f8-e130-4548-8f7c-86a4c06de8e7`, **Draft revision1·예약 없음**.

새 scope/정책 기한은 **2026-11-16 00:13:15 KST**다. 이는 영구 승인이나 과거 실행의 연장이 아니다.
만료 뒤 이 문서의 Ready snapshot을 현재 권한으로 쓰지 않는다. 실제 실행 직전 현재 상태를 다시 확인하며,
Ready 전용 재승인과 이미 회수된 Absent 구역의 신규 생성을 구분한다.

원래 scope worker Deployment `45b124f8`만 UID/RV/전체 spec 조건부 CAS로 잠시1→0,
작업 후 동일 UID/원래 spec의0→1로 복귀했다. 복귀 후 Ready1도 관측했다.
API·사용자 worker·기존 gateway·DB/PVC·Rancher·host/driver·GPU/reset/reboot는 변경하지 않았다.

## 최초 거절과 원래 계획의 공식 재조정

첫 Apply 뒤 실제 이력은 namespace `CreateIssued(attempt1)` → `CreateRejected`/Failed3이었다.
개인 실행 단계는 Applying을 고정 가정했다가 이 상태에서 중단됐다. 그 단계에서는 owner DB 접속이나
새 CREATE를 수행하지 않았다. 정확한 최초 HTTP 상태·처리 프로세스는 이 기록만으로 확정하지 않는다.
중지 CAS/Pod 부재를 CPU 종료나 command 미실행 증거로 취급해서도 안 된다.

현재 실패 이력·불변 plan hash·관측 UID 없음과 worker 상태를 읽고, 기존 공식 API로 별도
명시적 CAS3→4 Reconcile을 접수했다. 원래 Apply를 재전송하거나 SQL로 상태를 고치지 않았다.
이는 GPU 실행 Unknown/예약/Credit의 종결이 아니라 **아직 실행 없는 새 구역의 재조정**이다.

기존 one-shot scope worker와 원래 분리 DB 역할 `gp_serving_scope_worker`를 사용했다.
새 명령 `5b6df0e8-02b4-40db-9d50-43a3225906fa`의 plan/권한/lease·CAS를 매 단계 검사했고,
13turn 뒤 Apply/Done/Ready5를 수용했다. 해당 원격 요청은 GET14/POST11/DELETE0이다.
namespace create_attempts2와 최초 거절 이력은 그대로이며, 나머지10객체는 각1회 생성이다.
404는 이 빈 구역의 기존 재조정 계약 안에서만 사용했고 GPU 반환·재실행 차단으로 해석하지 않았다.

## 기존 worker의 제한 접근과 보존

기존 공식 renderer/설치 도구로 새 구역 객체 이름에 한정한 GET/DELETE 권한 **4객체**를 설치했다.
새 CREATE·일반 node/Secret 접근·GPU 실행/회계 권한은 추가하지 않았다.
원래 owner/현재 scope·worker UID/spec을 재검사했고 정확 재생의 POST0/DELETE0·같은4 UID를 확인했다.
DB는 원래 TLS verify-full/SNI/CA와 지정 역할을 사용했고 임시 자격 파일·자기 연결은 종료·제거했다.

최종 공식 API에서 기존12개 실행 view가 전부 이전과 같고 새 Draft1개만 추가된 것을 대조했다.
기존 quota view와 사용자 Credit 노출도 전후 동일하다. 이를 전체 금융 DB snapshot이나 물리 GPU 반환
검증으로 부풀리지 않는다. 과거 Unknown·retirement·source/원문을 변경하는 경로를 호출하지 않았다.

## 남은 첫 배포판 조건

새 구역 자체의 설치 수용이다. gateway의 실제 구역 인계/기동과 새 배치·route 승인은 별도다.
그 뒤 현재 native/관측·operating TLS/노드 선언을 기존 원래 pair에 묶어 예약 전 S1 →
같은 사용자 LWS GPU/raw/headACK/end/fence → 기존 중앙 비영 정산·반환을 실제 수용해야 한다.
완료한 GPU-free SSH/kubelet 수명·사고 종결·변경 없는 설치/source 회전을 반복하지 않는다.

남은 지원 P1, 같은 설치 P2 사용자 여정, P3 비영 복원·RPO/RTO·고정 RC·전체 회귀가 끝나기 전에는
첫 배포판 완료나 근거 없는 완료일을 선언하지 않는다. 이번에는 새 pytest/실제 결과를 따로 기록한다.

## gateway 목적지3개와 검증 수준

기존 공식 handoff 도구로 폐쇄된 선행 구역들의 실제 DB 이력·새 Ready 구역/owner/11 UID를
읽기 전용 재검사했다. 새 namespace에 원래 TLS bytes의 Secret·읽기 전용 Role·Binding **3개**를
기존 생성 원장으로 설치했고 정확 재생의 새 기록0을 확인했다. 독립 GET에서도 원래 UID/body digest·
Secret data가 일치하며 기존 gateway Deployment2개의 UID/spec은 같다. gateway 기동/route 수용은 아니다.
최종 사용자/구역/정책·quota/노출·기존12개 실행도 다시 대조했다. 총 새 Kubernetes 객체는 **18개**다.

독립 조회 초기에 scope 전용 `projected()`를 gateway 객체에 적용해 거절됐다. 이 도구는 scope의
고유 소유권 digest를 요구하므로 종류가 맞지 않았다. 기존 Installer의 원래 검사·UID/body digest와
동일 Secret data로 대조했고 제품/권한을 완화하지 않았다. 그 앞의 pool 인자 누락 GET도 별도 보존했다.
조회 실패를 배포/물리/회계 실패로 계산하거나 원래 CREATE를 재발행하지 않았다.

관련13전체파일은 겹치지 않는 두 집합 **295+66=361수집/361실행/361통과**, 실패/오류/skip/중복0이다.
pytest546.66초/88.86초·runner548.05초/89.60초이며 프로세스별 경고2다. 이 시간들을 전체 wall time으로 합산하지 않는다.
신규 pytest는0이고 직전688을 합산하지 않는다. 실패·lease 경쟁·권한 철회·CAS·응답 유실/재시작·재생·회계 보존을 포함한다.
두 새 `/tmp` PG는 종료·제거했고 Python/SQL/시험 등2,386 source pin이 전후 동일하다.
SQL68/lock/원본11/동결45/내구92·보존35DB 비기동·직전 감사50과 이번 감사191참조를 대조했다.
제품 Python/SQL·설치 이미지는 변경하지 않았으며 전체 저장소 수집/전수·실제 GPU/S1/비영 정산은 미실행이다.
