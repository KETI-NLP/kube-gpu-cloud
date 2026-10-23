# 문맥 중앙 이미지 실제 반입·역할 검증·CPU smoke

2026-10-24 · 개발 v0.829 / schema064 · 실행 기준 `d45e8788`.
[검증 기록](../evidence/context-central-node-import-2026-10-24.json) ·
[앞선 정확 산출물](context-offline-central-supply.md).

## 실제 완료 범위

기존 pilot `gpu-platform-pilot-release-v0580`의 schema는 이미064다.
스키마 이전·DB-owner bootstrap을 반복하지 않고 기존 설치의 역할·현재성을 먼저 검사했다.
현재 subject/CA/context, namespace/node UID·boot, 완료 parent head, immutable access Secret,
공용 Secret, 제품4개 Deployment→ReplicaSet→Pod 소유 관계와 Ready, DB Pod·OIDC를 대조했다.
Secret/DSN은 메모리에서만 비교했고 자격/원문을 출력하거나 커밋하지 않았다.

제품4개 Pod는 각각 **자기 역할의 DSN만** 사용해 기존 설치된 `verify_pilot_role`로
REPEATABLE READ READ ONLY 검증을 수행했다. 설치된 database.py SHA와 현재 코드의 일치를
확인하고 schema64·owner 신원·기대5역할의 플래그/ACL을 검증했다. 인증한 runtime 역할은4개다.
migration credential 재인증·DDL·DML·GRANT는0이다. Credit 잔액 재조회로 주장하지 않는다.

초기 임시 adapter는 role-scoped `load`가 반환한1개 principal을5역할 검증기에 넘겨
API 역할 검사에서 실패했다. 제품 격리 정책의 실패가 아니다. 읽기 진단12명령/DB접속0 뒤
원래 공용 설정에서 **principal 이름5개만** 메모리로 투영해 stdin으로 보냈다.
다른 역할의 DSN/비밀번호는 Pod에 보내지 않았고 제품 검증기·권한 경계는 바꾸지 않았다.
초기20명령(19성공/1실패)과 진단12, 최종 역할40 및 최초현재성39를 별도 보존한다.
최종 역할 작업의 최초 도구 호출은 프로세스 생성 전 검토 timeout이었고 도구가 허용한
동일 범위 재시도1회만 실행했다. 별도 BPF scope 거절의 우회와는 관계없다.

## 정확 artifact → workstation1 image → CPU

새 태그 `gpu-platform-pilot-runtime:local-v0829-context-37a3a524663d`를 기존 공식
secure-import/TLS 전송/저널/노드 검증/CPU smoke 경로로 반입했다. 새 공급기·회계기는 없다.
사용한 gzip은 앞선 감사의 **완성 파일** `image-finalization/runtime.tar.gz`이며
132259456byte / SHA256 `a6c67d082c8b9f9e50c86eb6e5282526448789990f09cd1ad24d3f75637dbfe3`다.
미완성 `image-current/runtime.tar.gz`는 전송하지 않았다.

서버는 자기 PID/birth의 정확 LISTEN `10.1.92.1:18766`을 확인한 후 생성했다.
허용 수신자는 workstation1 `10.1.92.11/32`이고 전송 전용 임시 TLS/bearer만 사용했다.
서버 dry-run4 수용 뒤 임시 ConfigMap·Secret·NetworkPolicy·import Pod4개를 생성했다.
완료 다운로드1회·서버 원래exit0·내구 artifact ACK `AckCommitted`다.
`client_received_ack_response_verified`는 여전히false다. **artifact ACK는 관측 source/S1의
head/ACK·Raw COMMIT이나 GPU/회계 권위가 아니다.**

원래 import Pod UID `622be9b8-8a45-447c-85a8-36ab72b257f0`는 Succeeded/exit0/restart0다.
기존 workstation1 helper에서 제한된 읽기 ctr ref/content 조회로 현재 platform content를 확인했다.
추가 host observer/capability·서비스/driver 변경은 없다. 노드 image store에는 새 ref가 추가됐다.

| 신원 | 실제 확인 값 |
| --- | --- |
| OCI index manifest | `sha256:93256d5141a57f64a08c2d9c99d0ab03d6329580e1fce2dfe9cacebbfa3a996c` |
| image config / CPU 실행 ID | `sha256:f5e964e82232171f5da8a4ce9a4929b82775ebf50028038dcda75977eed88cd0` |
| CPU smoke UID | `e8de65eb-f8df-4493-99a6-d550e4a49a00` |

CPU Pod는 nonroot/read-only/no-new-privileges/SA-token 자동 mount 없음·hostPath0·GPU 요청0이다.
기존 공식 canary import와 정확 marker·image ID를 수용했고 Succeeded/exit0/restart0다.
실제 node에서 문맥15모듈 기능·39frame 생산자·62link 장착·GPU를 실행한 증거는 아니다.
앞선 개발 호스트의15모듈 SHA/형식 검사와 이 CPU smoke를 구분한다.

## 정리·사후 보존

임시 자원5개만 **원래 UID 조건**으로 정리했고 공식 두 정리 영수증에 API 부재를 기록했다.
Pod·NetworkPolicy·Secret의 첫 DELETE 뒤 API 객체가 잠시 남아 있었다. 임시 adapter의
즉시 부재 가정2건은 실패로 보존하고 원래 내구 intent에서 다시 관찰해 해소했다.
마지막 ConfigMap은 첫 삭제에서 부재가 확인됐고, 불필요한 추가 DeleteNext는 대상 없음으로
거절됐다. 대체 UID 삭제·broad cleanup·API404의 물리 반환 해석은0이다.
이미지와 증거/원문 저널은 보존했다. 정리한 임시 자원은 Git에서 복구하는 대상이 아니다.

반입 후32명령 및 전체 정리 후32명령에서 원래 제품4개·DB Pod·OIDC·parent/access/shared
Secret·현재 subject/node UID/boot를 전후 대조했다. 원래 제품은 **기존 이미지9443c83b…**다.
새 image 반입은 완료했지만 Secret/Deployment CAS 롤아웃은 아직0이다.
기존 노드 이미지 삭제/prune0이며 모든 옛 노드 ref의 독립 재감사로 주장하지 않는다.

## 관련 회귀·감사

동일 추적파일4180 SHA의 **6전체 TEST 파일351수집/351실행/351통과**·1053phase,
원래 session46167/PID4056334·pytest/driver exit0·JUnit327.034초·경고2다.
설치/분리 역할/owner bootstrap/동일schema rollout CAS·응답 유실·재시작/restore/접근 공급의
기존 회귀를 실행했다. 로컬 PostgreSQL은 새 `/tmp` fixture만 사용했고 종료 후 pidfile 잔여0이다.
합성 Kubernetes/새 fixture의 DB 시험을 실제 pilot 업그레이드/장애/복구로 올리지 않는다.
제품/TEST 코드 변경0·새 정적/mypy0·전체 프로젝트 전수0·앞선312/287/473 합산0이다.

문서 변경 전 단회 감사 `/tmp/gp-context-supply-current.2kuk3zW0/audit-result.json` SHA
`1c3564eb012111700c499e685963a4568d3bb2f029ba3e7e6a45106274e2d763`/279참조가
원래 phase/terminal·실패·전송·반입·smoke·정리·전후 현재성을 결속한다.
과거 guard/완료 작업은 새 HEAD에서 재실행하지 않는다.

## 다음 필수 티켓

**P1-O3/R2 다음 공급 단계**는 새 HEAD/current 역할·신원·영향을 재검사한 뒤 기존 공식
Secret+제품4개 Deployment CAS 전환·실제 image/Ready·API/worker/권한/기존 데이터 보존 검증이다.
이미 schema064이므로 migrate/bootstrap 반복0이다. 완료한 uncordon/RW3·이미지 재반입·CPU
smoke를 다음 개발로 반복하지 않는다. 옛 parent guard를 재생하거나 불변 이력을 고쳐 새 상태로
위장하지 않고 공식 rollout 영수증에서 새 현재 guard를 구성한다.

별도 비장착 BPF의 정확 scope 승인은 미수신이며 우회0이다. 수신 후에도 새 HEAD/current와
동일 공개 packet이 필요하다. 이 반입으로 새62link/arm/source를 승인한 것으로 해석하지 않는다.
적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence와 **같은 실제 사용자/source/S1/
Raw/archive/headACK/재전송·재시작/current·비영GPU 중앙 정산·다중노드 → 동일P2 → P3
무결성/공동복구/RPO-RTO/동시/in-flight/최종전수/RC**가 필수 잔여다.
source365 키/원문 읽기·반출0, 보존35DB 접근/시작/migrate0, SQL001..064/lock/원본11/동결45·
역사 Raw/Gap·Unknown/Credit/slot을 보존한다. **첫 배포판 미완료**다.
