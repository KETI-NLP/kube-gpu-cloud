# 보존 참조 API 실제 공급과 중앙 기록

2026-11-06 · 제품 `a1a76d6a` / v0.829 / schema068.
[참조 계약](incident-pre-native-custody.md) · [현재 상태](status.md) ·
[검증](../evidence/incident-custody-installed-supply-2026-11-06.json).

새 보존 참조 API와 CLI를 기존 중앙 설치에 공급하고, 이번 기동 전 중단의 원래 자료 참조를 공식 API로
기록했다. 같은 요청을 별도 CLI 프로세스에서 재생해 같은 영수증과 중복 기록0을 확인했다.
이는 참조 보존의 실제 수용이며, GPU 반환이나 사고 종결의 수용은 아니다.

## 오프라인 설치본과 실제 공급

깨끗한 커밋에서 제품7wheel을 외부 다운로드 없이 빌드했다. 설치 제품975파일의 SHA가 소스와 같고,
기존 의존31wheel·고정 build tool161파일·베이스14layer·기존 로컬 이미지 태그145개를 보존했다.
새 이미지 ref는 `gpu-platform-pilot-runtime:local-v0829-custody-75018f6832b5`이며 config ID는
`sha256:cd336932f6fdd03c8248d8007bf7f1293661cb68e0b38570b5607a63f694df9c`다.
config ID를 registry manifest digest라고 표시하지 않는다.

승인된 TLS `10.1.92.1:18766` 경로로 workstation1에 전달해 실제 containerd ref/content·원래 ACK를
검증했다. GPU·hostPath 없는 CPU smoke는 exit0/restart0이었다. 전달4객체와 smoke Pod1을 원래 UID 조건으로
정리했고 system quota 사용량0을 확인했다. 노드에는 이 새 이미지가 추가됐으며 source·driver·커널 설정은 바꾸지 않았다.

공개 `update_release_pilot_runtime.py`로 같은 중앙 namespace의 Secret release 필드와 Deployment4개를
서버 dry-run 뒤 CAS 갱신했다. 모든 Deployment UID·Secret UID와 release 외 설정/자격은 그대로다.
실행 중인 API·worker·scope worker3개는 새 이미지로 Ready/restart0이고 사용자 worker는 replicas0을 유지한다.
schema068 그대로이므로 migration은 수행하지 않았다. gateway2개와 그 원래 binding은 `f6f4b9d8` 그대로다.
이번 중앙 공급을 전체 구성요소의 동일 cohort P2 수용으로 표시하지 않는다.

## 실제 참조 보존과 멱등 재생

대상은 기존 사고 `0cd14f4c-a948-416f-8b8f-c7006296eaac`, group
`cc0faedb-57e3-4c1d-a9ff-fde8e68c402c`다. 새 사고를 접수하거나 이전 종결 사고를 다시 열지 않았다.
원래 두 S1 metadata 원문24,576바이트·준비/header/head·종료 기록의 참조를 그대로 사용했다.

기존 중앙 API의 정확한 TLS와 기존 플랫폼 계정으로 다음 공식 명령을 실행했다.

```text
gpuctl serving incident-custody ID
gpuctl serving incident-custody-retain ID input.json --revision REV --key KEY
```

현재 권한·원래 요청/계획 SHA·revision6을 대조한 최초 요청의 영수증 ID는
`bff70b09-300f-42db-9f20-785831cda82e`다. custody SHA는
`a01f3bea58c04ac90c97b384b352ae02fb4e56359aa3dbd22f928dc7509c9234`다.
중앙 DB의 gp_api 역할·verify-full TLS·REPEATABLE READ READ ONLY로 선택35테이블을 대조했다.
최초 보존에서는 기존 사건·감사·멱등성에 각1행만 추가됐고 다른32테이블은 불변이었다.
별도 CLI 재생 뒤에는35테이블 전체가 같았다. 실제 성공 CLI20개는 조회18·최초 POST1·같은 key 재생 POST1이다.

## 남아 있는 반환 조건

응답은 `ForensicReferencesRetained`, `historical_reference_only=true`, `artifact_bytes_verified=false`다.
서버는 해시 참조를 보존했을 뿐 원문·커널 종료·장치 재수용의 적격 증거로 검증하지 않았다.
원래 attempt 영구 거절·중앙 quarantine, GPU 예약량2·Credit780μC Unknown, 기존 원장과 이전 종결 사고는 그대로다.
기존 guard2를 철회하거나 다른 경로로 우회하지 않았고, GPU 실행·reset/reboot·서비스 중지는 없다.

다음 P1-O3/R2는 이 custody SHA와 현재 사고/차단을 원래 기동 전 종료 및 **현재 자원 회수·장치 재수용의
적격 생산자/검증기**에 결속하는 것이다. 실패·경쟁·응답 유실·단계별 재시작을 검증한 뒤 기존 독립 중앙 사고
결정과 원자 회계/감사로 해당 보류만 반환해야 한다. 참조나 빈 S1·Pod 부재로 보류를 해제하지 않는다.
완료한 공급·접수·retirement를 반복하지 않는다.

이후 같은 GPU 정상 계산·원문/headACK·종료/차단·비영 정산과 지원 다중노드 P1,
동일 설치 P2, P3 비영 원장 복원·운영·고정RC/최종 전수가 남는다. 첫 배포판은 미완료다.

## 설치본 관련 시험

설치 제품 경로를 확인하고 소스 package bridge 없이 관련6전체파일 **443수집/실행/통과**를 수용했다.
사고 처리4파일105개는 새 `/tmp` PostgreSQL/API·TEST host/Kubernetes를 사용했고,
공급2파일338개는 CAS·분리 DB 역할 projection·멱등 재개·실패/경쟁 등의 합성 시험이다.
두 수집 ID/JUnit 집합은 정확히 일치하며 서로 중복이 없다. 신규 시험 추가0·실패/오류/skip/중복0·각 실행 기존 경고2다.
직전 소스 시험105를 설치 시험443에 더하지 않는다. 이번 전체 저장소 수집/전수 실행은0이다.

초기 비공개 중앙 조회의 CA 경로 오류는 API 요청 전 파일 읽기에서 종료됐다. 중앙의 기존 `/runtime/api-ca.pem`
경로로 보정해 조회를 완료했다. 별도 시험 어댑터의 출력 이름 치환 단언도 pytest 시작 전에 보정했다.
이를 제품 회귀 실패나 미실행 시험 통과로 계산하지 않는다.

문서 갱신 전 추적5,025파일·코드2,471 SHA와 SQL001..068·uv.lock·원본11·동결45·내구92를 대조했다.
보존35DB 비기동과 원본 `pilot_gateway_cpu.py` 불변을 확인했다. 비공개 감사138참조의 SHA는
`2dc9092ebc75107c6adbdf94c1816f844cefc992579b8f02971fa8e2af125888`다.
