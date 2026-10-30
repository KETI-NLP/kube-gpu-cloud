# 운영927 두 노드·독립 중앙 source 연결

2026-10-30 · 기준 `a6776c44` · v0.829 후속 / schema066.
[검증](../evidence/operating-host-source-connection-2026-10-30.json) ·
[같은 중앙 설치](operating-central-independent-install.md).

## 이번에 실제로 연결한 범위

새 `gpu-platform-pilot-release-v0829`를 그대로 사용했다. 이미 설치한 Spark927은 재설치하지 않고,
최신 prefix가 없던 workstation1에만 같은 AMD64 공개 capsule을 공식 installer로 한 번 배타 설치했다.
실제 CLI27·제품927파일·45artifact·prefix 소유권/모드/inode/manifest SHA를 확인했다.
별도 기존 helper가 설치 bytes와 옛31 manifest를 대조했다. Spark의 옛45 manifest도 보존했다.

두 노드에서 각각 allocation·operational-release source를 새 중앙에 등록했다.
cluster/node/현재 boot/device와 같은927 설치 manifest·중앙 deployment를 결속하며,
서로 다른 source ID/epoch/principal/서명 키를 사용한다. 같은 노드의 두 source는 같은 사전 binding을 사용한다.
키와 source token은 각 host의 새 root 소유0700 경로에서 생성·보존하고 개발 호스트로 내보내지 않았다.
기존 source/키/Unknown을 바꾸거나 과거 실행에 새 source를 소급 적용하지 않는다.

공식 material `--prepare`→`--register`→동일 요청 `--register` replay→source `--initialize`를 사용했다.
정상 단계는 source당4개, 총 **16개 CLI exit0**이다. 별도 입력 거절2건은 통과 수에 더하지 않는다.
새 source 등록·인증에 따른 새 중앙의 정상 DB/감사 쓰기는 발생했다. DB 쓰기0이라는 의미가 아니다.
기존 중앙 usage/release·원장·Credit 경로와 물리 심사는 변경하지 않았다.

| 실제 노드 | 설치 | 새 source | 독립 재확인 |
| --- | --- | --- | --- |
| workstation1 / TITAN RTX | 같은927 신규 설치 | allocation1·운영 반환1 | 원래42파일 SHA·옛31 manifest·현재 등록2 |
| spark-6bd6 / GB10 | 기존 같은927 유지 | allocation1·운영 반환1 | 원래43파일 SHA·옛45 manifest·현재 등록2 |

임시 installer를 정리한 뒤 별도 기존 helper의 설치 Python으로 source를 기존 모드로 열었다.
각 등록의 digest·현재성·원래 epoch를 실제 TLS API에서 대조했다.
네 source 모두 central session0·local retained0/ACK0·quarantine false·FIRST pending이다.
현재 등록 확인은 **현재 양성 head 확인이 아니다**. 빈 outbox·서명 키·등록 capability만으로
allocation/fence·실행/반환·정산 권한이 생기지 않는다. 등록 요청 replay는 실제 원문 재전송 수용도 아니다.

## 환경·영향·입력 오류 처리

기존 승인과 현재 Kubernetes 주체·namespace/node/helper UID·boot·이미지·정확 API IP를 대조했다.
임시 Pod는 기존 system namespace, hostPID·AppArmor Unconfined·승인된 세 capability,
read-only host root·정확 platform-parent RW mount·GPU 요청0·SA token 비장착·API8443 전용 egress였다.
기존 helper의 host root mount는 read-only 그대로다. 추가 RBAC·quota/namespace 확장·상주 daemon은 없다.
GPU는 이름/driver/UUID와 장치 번호만 조회했으며 계산·reset·hook·native grant는 실행하지 않았다.

준비 오류와 제품 결함을 구분했다.

- `nvidia-smi`의 미지원 `minor_number` 필드가 최초 조회를 거절했다. 첫 wrapper는 stderr를 결과 파일로
  보존하지 못했고 도구 실행 이력만 남았다. 후속 진단과 표준 필드/장치 stat 조회는 보존했다.
  두 GPU 조회는 정상이며 이를 드라이버 고장이나 업그레이드 필요성으로 해석하지 않았다.
- system quota2CPU/2Gi 때문에 두 번째 Pod dry-run이 CREATE 전에 거절됐다. AMD 작업·원래 UID 정리 뒤
  Spark를 순차 실행했다. 이미 생성한 Spark 정책 UID를 유지했으며 quota를 늘리지 않았다.
  Kubernetes의 빈 ingress 필드 생략은 명시적 defaulting 대조로 처리·정책 자체는 수정하지 않았다.
- AMD FIRST의 비표준 outbox leaf는 mkdir 전에 거절됐다. 원래 material·키·등록/replay를 대조·보존하고
  공식 `allocation-source-<sourcehex>-<epochhex>` leaf 입력만 바로잡았다. 재발급/재키잉은 없다.
- Spark 첫 prepare는 자기 emptyDir `/tmp`0777 입력 보호 조건에서 키 생성 전에 거절됐다.
  원래 parent/계획·부재를 확인하고 같은 emptyDir inode만1777로 고쳤다. host `/tmp`와 제품 guard는 그대로다.

두 installer Pod·정책 **4객체는 원래 UID 조건으로 정상 정리**했다.
설치 prefix·네 source 키/원문 경로는 보존했고 임시 운영자 token만 finally 제거했다.
system quota 사용량0·새 중앙4Deployment와 기존 pilot4Deployment의 UID/generation/이미지/Ready는 전후 동일하다.
이는 선택 metadata 대조이며 기존 DB 전체 행의 전역 불변 증명은 아니다.
API404/객체 삭제를 GPU 물리 반환 근거로 쓰지 않는다.

## 로컬 회귀와 증거

같은4543 소스 SHA의 관련6전체파일 **407수집/407실행/407통과**,
신규0·실패/오류/skip0·경고2·최종 pytest/runner exit0·새 `/tmp` PG pidfile0이다.
설치·material 등록/replay·현재 source 철회/변경·FIRST 부분/재시작·outbox 복구와 기존 실패/경쟁 검사를 포함한다.
외부 양성 fixture는 TEST이며 실제 source 등록16CLI와 pytest 수를 합산하지 않는다.
전체32,469은 직전 수집 이력·이번 전체 수집/전수 실행0·최신 단일 소스 전수는 미완료다.

제품/script/TEST 변경0·SQL001..066/uv.lock·원본11/동결45를 대조했다. 보존35DB는 접근·기동하지 않았다.
비공개 `.local/regression-evidence/operating-host-sources-20261030/audit.json`의124참조가
원래 CREATE/UID/terminal·source/hash/current·정리·고정 소스/JUnit과 보호 자료를 결속한다.
SHA는 `f3ec1d6157f405aeacd7d2d6ffe7f99d81696d972a6a59252d4a3de6c23556a0`이다.
공개 기록에는 자격·개인 키·관측 원문을 넣지 않았다.

## 다음 필수 P1-O3/R2

**같은 v0829·설치927·네 source ID/epoch/원래 키를 계속 사용한다.** 완료한 설치/등록을 반복하지 않는다.
다음은 원래 host bootstrap과 grant 전 운영 policy/pin·NRI 실행 신원/live custody를 연결하고,
실제 비영GPU/LWS의 두 원래 S1/raw/archive/headACK·유실/재전송/재시작/current를 검증하는 것이다.
기존 독립 심사·원자 정산 뒤 creator claim CAS와 지원 다중노드를 수용한다.
과거 Unknown을 임의 SQL/timeout으로 해제하거나 운영 source를 legacy 물리 source로 위장하지 않는다.
내부 physical backing 연구는 별도이며 승인한 운영 계약의 `physical_backing_verified=False` 경계를 유지한다.
이어 동일 설치 P2 전체 API/CLI/worker 사용자 실행·제한 자격/복구→P3 배포/운영/복구/RPO-RTO/RC·고정 전수다.
실제 GPU 실행·S1 원문·정산·전체P2/P3·첫 배포판은 아직 미완료다.
