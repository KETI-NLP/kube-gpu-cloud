# 현재 R2와 두 설치 노드의 source 연결 수용

2026-11-01 · 기반 `0b4e4c7f` · v0.829 후속 / schema066.
[검증](../evidence/operating-r2-source-connection-2026-11-01.json).

## 실제로 완료한 범위

이전 source 등록은 이전 중앙 설치본을 대상으로 준비된 이력이었다.
현재 독립 R2 API의 원래 `gp_api` 역할·verify-full TLS·READ ONLY 거래에서 allocation/release
source가 각각0개임을 확인했다. 양 노드의 현재 UID/boot/helper와 실제 node933 설치 파일을
대조하고 옛 source 이력83/84파일의 원래 해시를 확인했다.

기존 공식 material v1/FIRST CLI로 같은 R2 프로젝트 `13be347a`에 새 source 네 개를 연결했다.
노드별 allocation-authority1·operational-release1이다. 각각 다른 ID/epoch/키/token을 가지며
현재 cluster/node/boot·device UUID·node933/ceaac 설치 prefix/manifest·중앙 deployment에 결속한다.
옛 source ID/키/epoch/원문을 회전하거나 새 중앙에 재등록하지 않았다.
기존 Unknown을 소급 증명·해제하거나 새 프로젝트/회계기를 만든 것이 아니다.

각 source는 prepare→register(expected revision0)→동일 register replay→FIRST 초기화를 거쳤다.
총16CLI가 exit0이며 기존 정상 API의 source 등록·멱등 기록·불변 등록 이력·감사는 발생했다.
DB 쓰기0이라는 뜻이 아니다. 임의 SQL 쓰기나 usage/release·Credit·quota 정산 호출은 없다.

## 현재성·자격·파일 보존

임시 installer를 정리한 뒤 별도 기존 RO helper의 설치 Python으로 새 material/source를 열었다.
각 실제 TLS API의 현재 등록 body/digest와 원래 ID/epoch/revision1·scope·binding을 대조했다.
R2 API의 별도 READ ONLY 조회도 같은 프로젝트의 allocation2/release2를 확인했다.

| 노드 | 실제 등록 | 별도 현재 등록 | 새 파일 보존 | 옛 source 파일 보존 |
| --- | ---: | ---: | ---: | ---: |
| workstation1 / TITAN RTX | 2 | 2 | 40 | 83 |
| spark-6bd6 / GB10 | 2 | 2 | 40 | 84 |

네 source 모두 central session0·local retained0/ACK0·quarantine false·FIRST pending이다.
현재 등록은 양성 head·allocation·운영 반환·fence·실행/정산 권위가 아니다.
등록 replay를 실제 원문 재전송·API/observer 재시작 수용으로 가산하지 않는다.
새 source로 옛 Gap이나 누락된 allocation/반환 사실을 소급 증명하지 않는다.

개인 키와 source token은 각 노드의 새 root 소유0700 parent·0600 material 안에서만 생성·보존했다.
개발 호스트에는 공용 등록 body·경로/pin·파일 해시만 반환했다. 키/token 원문 반출·출력·커밋0이다.
원래 R2 시험 issuer/key/kid/subject/audience/client의 단기600초 운영자 JWT를 메모리/stdin으로
전달하고 Pod 자기 emptyDir의 임시 파일만 사용 후 정리했다. Kubernetes 자격은 전달하지 않았다.
임시 파일 정리를 JWT 철회로 표시하지 않으며 원래 issuer/키/token 파일은 보존했다.

## 승인 범위와 실제 영향

기존 개발 클러스터의 승인된 `gpu-platform-pilot-system-v0201`과 같은 cached digest image를 사용했다.
기존 quota는 pods6/CPU5/메모리3.5Gi·사용0이었고 변경하지 않았다. 두 노드 작업을 직렬 실행했다.
각 Pod는 hostPID=false·CHROOT1cap·SA token 없음·host root RO/platform-parent RW·자기 emptyDir64Mi다.
기존 승인 PTRACE/ADMIN은 요청하지 않았다. 새 정책은 같은 R2 API의 service/Pod IP:8443만 허용했다.
현재 R2의 기존 API ingress 허용도 읽기 전용 확인했으며 ingress/RBAC를 바꾸지 않았다.

노드별 Pod1/NetworkPolicy1, 총4임시 객체만 원래 UID 조건으로 삭제·부재 확인했다.
새 source parent/outbox·옛 source 자료는 보존했다. node/driver/서비스·native/daemon/BPF·GPU 계산/reset·
중앙 user-worker replica0·기존 gateway/DB/PVC·과거 Unknown은 변경하지 않았다.
GPU는 기존 helper의 이름/driver/UUID·장치 stat 조회만 했다.

## 시험·실패와 증거 수준

고정4,731파일 SHA에서 기존 관련6전체파일 **409수집/409실행/409통과**·신규0이다.
실패/오류/skip/중복/잔여 임시PG0·정상 pytest/runner exit0이다.
material/FIRST·원문 보존·현재 등록/철회·잘못된 epoch·부분 실패·경쟁·replay를 검증했다.
로컬 DB는 새 `/tmp` PostgreSQL만 사용했다. 합성 권위 양성은 실제 GPU 수용이 아니다.
직전506·실제16CLI를 이번409에 더하지 않는다.
제품/공개 script/TEST/type 변경0이므로 신규 제품 mypy/Go 시험은 실행하지 않았다.
현재 프로젝트 전체 수집/전수는0·옛33,847은 `6ead2f77` 이력이다.

첫 읽기 전용 DB wrapper는 존재하지 않는 `ConnectionInfo.ssl_in_use`를 사용했다.
같은 실패의 stderr를 별도 보호 기록으로 남긴 뒤 기존 `pgconn.ssl_in_use` 속성으로 보정했다.
처음 호출의 stderr 원문은 보관하지 못했으며 복구했다고 주장하지 않는다.
계획 wrapper의 첫 현재성 호출은 sandbox 네트워크 거절로 계획/효과 전에 중단됐다.
승인된 네트워크 실행으로 같은 읽기와 계획 작성을 완료했다.

workstation1의 첫 installer는 Pod/정책 생성 뒤 `hostPID: false`의 표준 API 생략을
private wrapper가 처리하지 못해 source 실행·자격 전달 전에 멈췄다.
원래 계획 해시·두 CREATE UID·현재 body를 대조하고 명시적 false/empty ingress/readOnly=false
생략만 정규화했다. 같은 두 UID에서 이어갔고 추가 CREATE0·제품 gate 변경0이다.
source material/FIRST 자체의 실패나 불명확한 등록을 재전송한 것이 아니다.

비공개 `.local/regression-evidence/operating-r2-sources-20261101/`의 audit64참조 SHA는
`02c6fa7ece7b2189ef53e64456fbf1f37b378f4f328fb0f9ae5f52a65725e584`다.
직전 audit113참조도 전부 같은 SHA로 대조했다. 중앙933/3ab·node933/ceaac 재설치/재빌드0·
SQL001..066·uv.lock·원본11/동결45 보존·보존35DB 시작/migrate0이다.

## 다음 필수 P1-O3/R2 → P2/P3

이번 source4와 현재 R2/boot·같은 image_store/compute/LWS/TLS를 완전 operating-v4 template에
연결한다. 현재 권한/승인/TTL/예산·source/pin/공간을 재검사하고 같은 원래 installer/Go child/live FD를
유지한 예약 전 이미지 준비→실제 사용자 GPU/LWS/NRI/raw/archive/headACK/current·유실/재전송/재시작을
수용한다. 완료 설치/FIRST 파일/중앙 인계/source 등록을 반복하지 않는다.

독립 allocation/운영 반환의 적격 증거를 기존 중앙 심사·비영 원자 usage/release·원장·Credit 정산과
정산 후 원래 claim CAS에 연결하고 다중노드 결과/진척·ETA/중지·drain을 검증한다.
이후 동일P2 공식 설치/사용자 여정→P3 활성 세대 반복 복구·장애/backup·restore·RPO/RTO/runbook·고정RC전수다.
선택 UI·새 GPU/driver·새 회계기·과거 Unknown 강제 해제를 추가 종료 조건으로 삼지 않는다.
첫 팀 사용 배포판은 아직 미완료다.
