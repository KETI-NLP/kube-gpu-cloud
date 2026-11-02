# 기동 창 보정946의 실제 중앙 배포·schema067 이행

2026-11-03 KST · 기반 `449d0324` · v0.829 후속 / schema067 · P1-O3/R2.
[기동 창 계약](funded-cold-start-window.md) · [검증](../evidence/funded-start-deployment-2026-11-03.json).

## 이번 실제 완료

개발 전용 클러스터의 기존 승인 범위에서 진행했다. 새 GPU·상향 kubeconfig·반복
권한 승인은 요구하지 않았다. 중앙에는 이미 검증한946파일의7 wheel/31의존을 공급했고,
노드의 native/observer944와 원래 source8 네 ID는 변경하지 않았다. agent 제품 변경이
없는 증분에서 두 노드 설치·FIRST·source 회전을 독립 반복 gate로 만들지 않는다.

중앙 payload는 `195ab52af379d992456eb371f00a256dd8666bcc935b2751aaf53e1241f6838a`,
이미지는 `gpu-platform-pilot-runtime:local-v0829-funded-195ab52af379`이며 config ID는
`sha256:e69c470478556e84256b944cad2dc13f27963a888e8f21e6df5d813938a2b35b`다.
기존 기반14 layer/139 tag를 보존하고 network=none 빌드·공식 이미지 검증·TLS18766
반입·원래 노드/ref/content 대조·hostPath 없는 CPU smoke exit0을 완료했다.

같은 제품 DB를 원래 owner/TLS `verify-full`/READ ONLY exported snapshot으로
백업했다. dump1,429,063바이트와151객체 snapshot은 개발 호스트의 비공개 보존 폴더에
남겼다. 새 `/tmp` PostgreSQL에만 격리 복원하여 snapshot 일치·066→067·분리5역할·
DB-owner bootstrap 무변경 replay·migration replay·재시작 뒤150기존객체/원장/Credit/
Unknown 보존을 검증하고 fixture를 정지했다. 보존35DB는 시작하지 않았다.

그 뒤 기존 API/worker/scope-worker 세 Deployment를 원래 UID/RV·spec CAS로 잠시
0으로 내리고 runtime Pod0을 확인했다. 사용자 worker는 기존0을 유지했다. 같은 namespace의
임시 owner Job에서 공식 **migrate→DB-owner bootstrap→check**를 단회 수행했다.
SQL067만 추가됐고5역할이 준비됐으며 bootstrap은 `created=false/database_writes=false`다.
기존 백업의 비교 해시와 실제 DB 전후 상태를 대조했다. 임시 Job의 backoff는0이다.

원래 Secret1/Deployment4 UID·RV CAS5건으로 새 중앙946/schema067을 적용하고
API/worker/scope-worker Ready3·사용자 worker0을 수용했다. 같은 요청 replay의 추가
replace는0이다. 새 API는 `gpu-platform-api-67d6fbbb5c-72nlh`,
UID `37aa8174-0a9b-4bfe-b186-9b0505dc98dd`다. 이전 API pin을 현재 입력으로 쓰지 않는다.

별도 개발 호스트의 공식 `verify_upgraded_database`를 실제 TLS READ ONLY 접속으로
실행해150기존객체·원장/Credit/Unknown·source 상태 보존을 다시 확인했다. 이 함수의
일반 계약 flag는 실행 허가가 아니다. 실제 접속/클러스터 조회 여부는 바깥 실제 검증
기록과 구분한다. 새 API 자체도 `gp_api`/TLS `verify-full`/READ ONLY/schema067을 확인했다.

반입/CPU smoke5개와 이행 Job/그 Pod/임시 Secret3개, 총8개의 원래 UID 조건 정리와
부재를 확인했다. system quota Pod0·원래 DB/PVC2 Bound·동일 두 node/boot/helper·
gateway0/가드2·원래 GET 대상10을 보존했다. 노드 서비스·GPU/BPF/reset/driver/reboot·
RBAC·source/key/epoch 변경은 없다. 기본 시작 창은30초이며 기존 binding을300초로
바꾸거나 새 grant를 발행한 수용은 아니다.

## 배포 도구의 실제 누락 보정

`update_release_pilot_runtime.prepare_secret`의 이전 schema 허용 목록이065에서
현재 상수067로 건너뛰어 **실제066 설치를 거절**했다. 두 목록에066만 추가했다.
manifest/UID/RV·현재 권한·CAS·비배포 자격 보존 조건과 별도 DB 이행 요구는 유지한다.
도구가 직접 migrate하거나 사용자 worker를 임의 재개하지 않는다.

변경 전 목록을 메모리에서 재현한065 양성1/066 실패1을 보존했다. 최종 관련6전체파일은
**426수집/426실행/426통과**, 별도collect/JUnit ID 동일·실패/오류/skip/중복/잔여PG0이다.
066 전환·desired replay·비배포 자격 보존·지원 밖60/68/문자열/bool 거절을 추가/강화했고,
기존 실패/CAS/응답 유실·역할·기동 창 파일도 전체 실행했다. Ruff/format2·mypy1·diff를
검증했다. 전체 **35,029는 수집만/전수 실행0**이다. 직전2,034통과와 합산하지 않는다.

초기 private runner의 pytest 경로/`__file__`, 역할 조회 key 오류는 효과/시험 시작 전
중단됐다. 백업 첫 두 시도는 DB 연결 종료 때 RKE2 공유 port-forward가 닫혀 실패했다.
별도 원래 handle을 갖는 세션별 opaque TLS 전달로 보정했으며 효과 재전송은 하지 않았다.
한 CLI 이름 치환 오류도 실제 capture 전에 중단됐다. 최종 공식 capture는 exit0이지만
그 뒤 wrapper의 이전 출력 경로 조회는 exit1이었다. 원래 성공 bundle을 독립 검증·복원해
수용했으며 wrapper 실패를 덮어쓰거나 이미 완료된 dump를 다시 만들지 않았다.

자동 안전 검토는 상세 백업 snapshot을 새 Kubernetes Secret에 전송하는 계획을 거절했다.
그 전송은 실행하지 않았다. 실제 Job에는 비교 SHA만 넣고 원문 snapshot은 개발 호스트에
보존했다. 같은 DB에서 읽은 전후 상태와 독립적인 호스트 측 공식 검증으로 수용했다.

## 미완료 조건과 다음 개발·시험

현재 실제 수준은 **중앙946/schema067·노드944/source8**이다. 새 사용자 GPU/LWS·
독립 운영 반환·비영 정산·지원 다중노드 수용은 아직 없다. 과거 R2 Unknown과 보류180/
청구0/GPU예약2를 유지했다. namespace/DB/physical 별칭·quota 증액이나 SQL/timeout
해제로 우회하지 않았다. 기동 창 배포·CPU smoke·백업/이행 성공은 GPU 반환 증거가 아니다.

다음 필수 P1-O3/R2는 원래 native/독립 제어와 적용 가능한 운영 반환 실제 수용이다.
원래 이력이 없는 과거 Unknown에 새 계약을 소급하지 않고, 현재 사용자 binding·정상
quota/예산·필요한 시작 창을 정식 설정한 실행의 GPU/LWS·관측·기존 중앙 비영 정산·
다중노드를 연결한다. 끝난 중앙 공급/DB 이행/CPU smoke를 반복 gate로 만들지 않는다.
global NVML ALL/firmware backing 연구는 새 출시 전제가 아니다. 이어 같은 설치의 P2
공식 사용자 여정→P3 장애/복구/운영/RC·고정 소스 전체 회귀로 마친다. 첫 배포판은 미완료다.
