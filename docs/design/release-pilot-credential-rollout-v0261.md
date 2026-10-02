# pilot 자격 회전과 최신 제품 배포

2026-10-02 KST, 기준 `1c3bd70`, 개발·검증 증분 v0.261, 실제 제품 image v0.259/schema062다.
[검증 기록](../evidence/release-pilot-credential-rollout-v0261-2026-10-02.json),
[현재 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.
사용자가 승인한 기존 제품 유지보수·DB5역할/API CA/cursor 회전과 알려진 pilot client trust 갱신을 실제 수행했다.
이어 이미 반입한 최신 image를 기존 CAS rollout 경로로 배포했다. 첫 배포판 전체나 모든 외부 client custody의 완료는 아니다.

## 대상과 실제 변경

09:51:17 UTC에 subject `user-25cp2`, 고정 cluster/namespace/node UID·boot·현재13권한을 재검사했다.
제품 namespace는 `gpu-platform-pilot-release-v0235`이며 반입용 system namespace가 아니다.
현재4개 Deployment의 전체 spec·UID/RV, runtime Secret UID와 `postgres-0` UID를 owner-private 입력으로 확보했다.
native TLS 읽기 전용 DB identity/schema062·5역할 OID/flags/SCRAM과 기존 비밀번호 일치를 대조한 뒤
기존 공식 도구로 새 자격을 한 번 생성하고 rotation/operator SHA를 고정했다. private plan·DSN·예외를 출력하지 않았다.

공식 operator의 현재 권한·전체 spec·UID/RV CAS로4개를 정지했다. 실제 Pod0 뒤10:05:58 UTC에 기존5역할을
한 transaction으로 교체했다. 해당 역할 세션은 이미0개였으므로 종료 접수0, 별도 부재 조회0이다.
이를 세션 종료5건이나 물리 fence로 표시하지 않는다. Secret CAS·새 trust 저장 뒤 같은 v0.244 spec에
credential SHA marker만 추가해4개를 복귀시켰다. DB Pod/PVC·DB CA·OIDC·Rancher·catalog/archive·회계는 바꾸지 않았다.

노출된 서버 키의 일반 회전이 아니라 다른 신뢰 공개키 API CA·새 leaf/key·cursor를 사용했다.
알려진 pilot operator/CLI가 참조하는 공용 CA 파일을 새 CA로 갱신하고 readback했다.
옛 CA와 새 CA를 함께 신뢰하지 않는다. 옛 자료는 private forensic plan에 보존하며 출력 삭제·secure erasure나
모든 외부 client의 전환, 옛 인증서의 전역 CRL/OCSP 철회를 주장하지 않는다.

## 실제 검사로 확인한 두 결함

첫 quiesce는4개 CAS 정지를 적용했지만 Pod0 검사를 완료하지 못했다. 같은 plan의 현재 상태를 재조회해 모두
paused임을 확인했다. 실제 완전한 v1/PodList의 DB·OIDC 항목은 `apiVersion`·`kind`를 생략한다.
합성 runner만 사용한 기존 검사가 이를 불완전 목록으로 오판했다.
[operator](../../scripts/run_release_pilot_credential_operator.py)는 정확한 상위 typed list·RV·continuation 없음과
항목 UID/name/namespace/spec 검사를 유지하면서 TypeMeta의 **생략만** 허용한다. 명시 foreign/null/빈 타입,
terminating/terminal·owner/Secret 소비 Pod·부분 목록을0으로 생략하지 않는다. 재개에 추가 Deployment replace는 없었다.

직접 DB Pod port-forward의 첫 역할 검사는 옛 비밀번호 접속을 받아들여 실패했다. localhost HBA `trust` 경로의
TLS 접속은 비밀번호 철회 증거가 아니다. DB HBA를 바꾸거나 실패를 성공으로 바꾸지 않았다.
[역할 검사기](../../scripts/release_pilot_credential_checks.py)는 native libpq `used_password`도 요구하도록 보정했다.
비밀번호 인증 없는 TLS는 SQL 권한 검사 전에 거절한다. 새/옛 비밀번호를 실제로 사용한 접속과 서버28P01만 수용한다.

현재 `pods/exec` 권한을 추가 조회한 뒤 기존 non-root API Pod에서 읽기 전용으로 같은 checker 함수 bytes를 검증했다.
이어 정확한 API/DB Pod UID를 각 연결 전후 대조하는 임시 loopback→API exec stdio→고정 DB Service5432의
TCP byte relay로 기존 공식 verify-credentials 입력을 유지했다. TLS는 native PostgreSQL에서 끝나며 terminator,
원격 listener·새 Pod/Secret/권한·host observer·Pod 파일을 추가하지 않았다. SQL 재전송도 없다.
직접 port-forward는 접속 종료의 connection reset으로 끊겼으며 request-timeout을 제거하는 것만으로 해결되지 않았다.
연결별 stream과 실제 workload HBA 경로로 구분해 해결했다. 이 private transport adapter는 진단 도구이지 설치 구성요소가 아니다.

## 제품 배포 전후 실제 수용

10:21:47 UTC에 공식 verify-credentials가 실제 새 CA/exact leaf·Host/SNI·TLS 최소1.2·live/ready200,
옛 CA chain 거절과5역할 새 password 인증·schema/role/ACL·금지42501·옛 password28P01을 통과했다.
trace는 봉인된128KiB memfd에서만 사용했고 stdout/디스크로 내보내지 않았다.
검사 사이 current 대상/권한·desired DB/Secret·4개 spec/marker/RS/image를 재검사했다.

이미 반입한 v0.259의 exact manifest를 Secret+Deployment4개에 server dry-run한 뒤 기존 rollout 도구로 적용했다.
같은 입력의 멱등 재실행은 같은 Pod/ReplicaSet UID를 확인했다. 이후 현재 전체4개 spec SHA·generation/Ready·
credential marker와 회전 자격·비release 자료 byte 보존, 기존 DB PVC UID/Bound를 별도 대조했다.
10:28:59 UTC의 새 image 재검사에서도4개 Ready/restart0, 실제 TLS와5역할 새/옛 인증·권한 검사를 다시 통과했다.
API certificate의 PEM SHA와 native peer DER SHA는 서로 다른 encoding의 hash이며 혼동하지 않는다.

정지 전후·복귀 뒤·rollout 뒤147개 플랫폼 table/sequence fingerprint는 모두 같았다.
기존 scope event 약808MB와 command 약80.9MB의2테이블은 전체 row hash에서 제외했고 이를 공개 증거에 명시했다.
전체 DB 전수 불변이나 해당 이력의 전수 검증으로 확대하지 않는다. 삭제·압축·임의 SQL 정리는 없다.
10:32:37 UTC의 native TLS/SCRAM READ ONLY 확인은 예약/hold Released4·Unknown1, usage/ledger0, schema62다.
Unknown을 timeout·API404·Pod0·새 source로 해제하거나 과거 사용량을 만들어 넣지 않았다.

## 시험과 보존

신규13개, 최종4파일 수집/실행/통과199/199/199·55.51초·exit0·실패/오류/건너뜀0·경고2다.
전체5,706은1.31초 **수집만**이며 전수 실행은 하지 않았다. 실제 pilot proof를 pytest 수에 더하지 않는다.
수정 전 TypeMeta12건 중6실패/6통과와 password-auth guard1실패를 보존하고 선행134/146/198·집중12통과를 합산하지 않는다.
Ruff/format837, 제품 mypy439·변경 script2, compileall·OpenAPI·PodResources/NRI proto를 확인했다.
최초 mypy의 namespace 중복은 explicit-package-bases 실행으로 해결한 도구 호출 오류이지 제품 typing 성공이 아니었다.
최초 증거 JSON 입력의300줄 잘림은 private 감사 입력을 완전히 재읽어 해결했으며 실제 실행 결과는 바꾸지 않았다.

SQL001..062/uv.lock63·동결45·원본11 hash·보존35DB·node 원문/key/journal/outbox를 보존한다.
임시 localhost tunnel은 정상 종료하고 listener0을 확인했다. private 복구/검증 기록은 보존한다.

## 다음 필수 티켓

완료한 자격 회전·image 반입/rollout을 반복하지 않는다. 현재 확인한 pilot client 외의 trust/credential custody와
DB bootstrap/복원 입력의 자격 취급 범위는 미수용이다. 이를 임의로 false→true로 바꾸지 않는다.

다음 P1-O2는 별도 storage/API 범위를 확정한 뒤 기존 제품 namespace의 `observation-archive` Longhorn1GiB PVC,
API-only mount/config CAS·같은 store witness·API 재시작 readback·보호된 node original ACK/전체 user currentness다.
DB PVC를 공유하지 않고 새 host 관측기를 추가하지 않는다. 이어 O3 source-side 집행의 실제 영향/권한·독립 원문과
같은 사용자 LWS의 비영 정산, 지원 GPU·같은 설치 P2 사용자 여정·P3 backup/복구/RPO/RTO·고정 RC 전체 회귀를 수용한다.
대용량 scope 이력의 증가 원인/운영 용량도 미검증이며, 해법은 불변 이력을 지우거나 Unknown을 해제하는 방식이 아니다.

이번 회전/배포 성공은 GPU 물리 반환·allocation/fence·archive/node ACK·첫 배포판 완료 증거가 아니다.
