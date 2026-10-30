# 같은 설치의 실제 사용자 LWS 정책·초안·실행영역 계획

2026-10-30 · 기준 `2f9c1800` · v0.829 후속 / schema066 유지.
[검증](../evidence/operating-user-lws-foundation-2026-10-30.json) ·
[직전 source 연결](operating-source-epoch-connection.md) · [현재 상태](status.md).

## 실제 변경과 구현

같은 v0829 중앙·프로젝트·pool·두 노드의 UID/boot를 유지했다.
host는 설치927/`18c45577`, 중앙은 기존927/`41b8353f` 그대로이며 새 workload 때문에 재설치/rollout하지 않았다.
설치된 공식 `gpuctl`로 현재 권한/TLS를 확인하고 다음 세 변경을 정상 API/CAS/감사 경로로 기록했다.

- 사용자 정책 revision1→2: 테스트 registry를 실제 캐시의 `nvcr.io`로 바꾸고 AMD+ARM을 허용했다.
  기존 adapter/GPU class/network/grant/자원 ceiling은 유지·quota/Credit/가격을 늘리지 않았다.
- 사용자 Draft `2783ed39-2d8b-4d64-a27a-e375a40d87fa` revision1:
  두 immutable PyTorch 이미지·각1GPU/1CPU/1Gi·최대60초·저장소/비밀 참조 없는 사용자 argv를 저장했다.
- scope `888ee4ce-dc85-4d2f-b87e-89210b0b9a2b` revision1:
  기존 v2 계약의 2GPU/2CPU/2Gi·명시 Pod 기본값·default-deny·제한 실행 계정 등 **11객체 계획만** 저장했다.
  namespace `gpu-platform-p-bcaf287b-888ee4cedc85`와 Queue/RBAC를 실제 생성하거나 worker apply하지 않았다.

각 원래 body/key를 그대로 재전송해 정책2·Draft1·scope1의 정확한 동일 응답을 확인했다.
실제 CLI는 **25호출 중24exit0**다. 최초 `credit budget show`의 scope 인자 누락1건은 exit2/호출 전 입력 오류이며 성공에 더하지 않는다.
보정한 tenant/project/principal budget 조회4개와 owner GET7개는 통과했다.
사용자 quota·운영자 Credit 잔액은 전후 동일·hold/charge/open interval0이다.
정책/초안/계획 및 정상 감사 DB 쓰기는 발생했지만 직접 SQL·예약·dispatch·GPU·회계/Unknown 해제는 없다.

정책 만료는 `2026-10-31T10:49:42.432676Z`, scope 만료는 `2026-10-31T10:51:13.372621Z`다.
실행 직전 현재 정책/권한/의존성/기간을 다시 검사해야 한다. 만료 시 기존 CAS로 갱신하며 새 프로젝트·초안·source를 만들어 우회하지 않는다.
preflight의 quota/Credit fits는 비구속30초 preview다. `admission_ready=false`, `execution_enabled=false`이고 예약도 없다.
quota 응답의 `execution_mode=fake`는 기존 정적 profile 조회의 미등록 pool 기본 라벨이다.
이를 실제 GPU backend 설정이나 실행 성공/실패의 증거로 해석하지 않는다.

`scripts/pilot_user_lws_program.py`는 새 플랫폼 기능이 아니라 이 사용자 초안의 공개 검증 workload다.
각 rank가 GPU에서 작은 선형모델의 부분값3.5/5.5를 계산하고 leader가 worker의 부분값을 받아9.0을 반환하도록 구현했다.
입력4KiB·짧은 비스트리밍 요청·peer timeout을 제한·프롬프트/헤더를 기록하지 않는다.
검사 중 Torch import/CUDA 호출은 없었고 실제 PyTorch/driver/TITAN·GB10 kernel 호환성도 아직 검증하지 않았다.
캐시 image metadata만 읽었다. 이 작은 모델은 LLM 엔진·다중노드 학습 수용이나 allocation/fence/반환/정산 생산자가 아니다.
기존 runtime deadline·사용자 gateway·중앙 usage/release·Credit 경로를 사용하며 새 회계기나 의존성은 추가하지 않았다.

## 자격·시험·보존

같은 시험 issuer/key/kid/subject/client/audience의1시간 임시 자격만 보호 stdin과 자기0600 shm 파일로 사용했다.
Kubernetes 관리자 token은 Pod에 전달하지 않았다. 각 batch의 자기 shm와 개발 호스트의 임시 token2개를 inode 확인 후 정리했다.
원래 자격·source/키/epoch/outbox·기존 pilot·host/driver/RBAC는 변경하지 않았다.
실제 API/worker4 metadata와 node/helper UID/boot는 전후 동일하다.

같은4554 source SHA에서 서로 겹치지 않는 **7전체파일/230수집·230실행·230통과**다.
사용자 정책/초안/검증 workload4파일166 + scope/자원계약/owner3파일64이며 신규17은 요청/부분값/응답 경계 검사다.
기존 CAS·현재 권한 철회·멱등성·경쟁·감사 rollback·응답 유실/재시작/Unknown 보존 시험을 함께 실행했다.
실패/오류/skip0·각 cohort 경고2·원래 pytest/runner exit0·새 `/tmp` PG pidfile0이다.
외부 권위 양성은 TEST이며 이 로컬 시험이나 실제 CLI를 실제 GPU 수용으로 더하지 않는다.
최초 독립 pytest의 repository PYTHONPATH 누락 수집 오류1건은 고정 runner 경로로 보정했고 최종 통과에 가산하지 않는다.

전체 **32,529는 수집만**이며 기존32,512 ID+신규17을 대조했다. 최신 전수 실행/통과는0이다.
Ruff check/format2파일·diff 통과·추가 mypy0·제품927/`18c45577`·SQL001..066/uv.lock·원본11/동결45 유지다.
재빌드/설치/중앙 rollout0·보존35DB 접근/기동/migrate0이다.
감사95참조는 비공개 `.local/regression-evidence/operating-lws-foundation-20261030/audit.json`,
SHA `d976f985800e178dd8c7777f9874d64110527edb7070e53ada7b799b70650a88`로 결속했다.

## 다음 필수 P1-O3/R2

**같은 Draft1·scope 계획1·정책2와 source4 revision2를 재사용한다.**
현재 환경을 재검사해 기존 owner workflow의 실행영역 실제 생성·제한 route/executor 의존성을 연결하고,
원래 두 host bootstrap/FD custody·grant 전 운영 source policy/pin·NRI를 준비한 뒤 예약/실행한다.
그 같은 실제 비영GPU/LWS의 두 S1/raw/archive/headACK/current·유실/재전송/재시작·독립 심사·기존 원자 정산/정산 후 claim·지원 다중노드를 검증한다.
이어서 동일P2 사용자/제한 자격/복구→P3 배포/운영/복구/RPO-RTO/RC·최종 고정 전수다.
완료 설치/회전/초안을 반복하거나 backing 연구·선택 기능·반복 승인을 새 gate로 늘리지 않는다. 첫 배포판은 미완료다.
