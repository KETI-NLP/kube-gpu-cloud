# 운영 반환 제어의 실제 두 노드 공급과 실행 준비

2026-11-07 · 제품 `5ec9cace` / v0.829 후속 / schema068.
[현재 상태](status.md) · [제어 계약](original-operating-control.md) ·
[검증](../evidence/original-operating-control-installation-2026-11-07.json).

## 완료한 공급

변경된 v4 원래 반환 제어를 동일한 workstation1·Spark에 오프라인 공급했다.
새 비활성 prefix는 `/var/lib/gpu-platform/runtime-pilot-85543c9289080b4aac6cb3bacb869374`이며
제품986파일의 SHA는 `85543c9289080b4aac6cb3bacb869374413ad8cfdfcf16189870c443d7a6c029`다.
기존 source-bound967과 이전985 설치는 대체·삭제하지 않았다. 중앙/gateway는 기존 `3e2de0ec`다.

깨끗한 고정 커밋에서7개 제품 wheel과 기존31개 의존 wheel, 각 아키텍처의 native3개를 조립했다.
기존 build tool161·upstream1,409파일, V6 각45자료·원래 이미지/uv/lock을 대조했다.
공개 설치물9개를 backup에 보존했고 자격/source 키/DB 자료나 온라인 다운로드는 없다.

소스 package bridge 없는 설치본에서 관련23전체파일을 **808수집/808실행/808통과·신규0**으로 검증했다.
실패/오류/skip/중복0·경고3이며 JUnit/수집 ID, 제품986·소스/SQL/config2,375 SHA와 새 `/tmp` PG 종료를 확인했다.
직전 소스808과 같은 사례이므로1,616으로 더하지 않는다. 전체 저장소 수집/전수는 미실행이다.

## 실제 범위와 독립 확인

기존 승인된 system namespace의 순차 installer Pod/NetworkPolicy를 사용했다.
hostPID·CAP3·AppArmor Unconfined·RO host root/RW platform-parent의 범위는 같다.
새 RBAC·privileged·hostNetwork/hostIPC·SA token mount·GPU 요청은 없다.
각 설치 exit0·공식 entrypoint27개와45자료/986파일을 확인하고, 기존 공식 FIRST 도구로
새 prefix에 빈 layout29개·빈 native root·native journal seed2개·자격 없는 CNI6개 복사를 준비했다.
이 seed는 새 native journal용이며 기존 source 키/epoch 교체나 S1/실행 권한이 아니다.

각 원래 helper의 별도 프로세스에서7개 설치 모듈·제품/설치 자료·layout/키 hash/CNI·공식 FIRST를 읽었다.
두 native root가 실제 비어 있고 원래 FD 수명을 얻지 않았음을 확인했다.
기존967/985 bytes·원래 manifest inode/hash·source119파일·원래 S1/retirement/immutable 차단은 그대로다.
임시4객체는 원래 UID/RV로 정리했고 system quota0·중앙35테이블 동일과 기존 gateway/노드 current를 확인했다.

## 중단과 재개

사전 조회의 API 라벨 가정은 실제 metadata와 대조해 효과 전에 보정했다.
workstation1 설치 뒤 CNI 입력을 FIRST metadata에서 찾은 개인 어댑터 오류가 있었다.
이미 완료한 설치/layout/native root/키의 결과와 실제 inode/hash를 대조해 이 작업들을 반복하지 않았다.
이어서 이전 CNI 입력은 호스트 자격 파일 신원이 달라져 거절됐다. 설정/바이너리는 같았다.
새 목적지가 실제 비어 있음을 확인하고 현재 hash-only 입력으로 별도 계획을 기록해 복사했다.
자격 원문은 전송·복사하지 않았고 제품 검사도 완화하지 않았다. 실패/원래 intent는 보존했다.

Spark 최초 사전 조회는 병행 독립 읽기와 원래 로컬 guard lock이 경합해 intent 전에 종료됐다.
다른 조회의 종료와 빈 출력 디렉터리를 확인한 뒤 직렬 진행했다. lock을 삭제하거나 guard를 우회하지 않았다.
불확실한 CREATE/설치/키 생성·native 동작을 재전송하지 않았고 원래 살아 있는 FD를 채택하지 않았다.

중복 공개 `/tmp` 조립본 약1.1GiB만 SHA 대조 뒤 정리했다. 배포물9개와 빌드/증거는 backup에 보존했다.
DB·source 원문·자격·기존 설치는 삭제하지 않았다. 보존35DB 비기동과 SQL001..068·lock·원본11·동결45·내구92를 확인했다.

## 다음 필수 실행

완료한 공급/새 prefix 최초 준비는 반복하지 않는다. 같은 Draft/profile/scope/route와 기존 독립 source transport를
**이번 설치/준비 prefix의 원래 paired native·관측 수명과 private operating TLS**에 연결한다.
예약 전 내구 S1을 확보하고 같은 실제 실행의 GPU 계산→독립 raw/headACK→실제 종료/재실행 차단→
비영 중앙 usage/원장/Credit·예약/보류/claim 반환을 수용한다. 이번 bootstrap/S1·GPU·예약/정산은0이다.
동일 후보의 중앙/gateway/노드 전체 P2 수용도 아직 아니다. 이후 지원 다중노드·장애 P1→같은 설치 P2→P3/RC로 마친다.
