# P2 — 중앙 LWS reader의 공식 API-only 설치 입력 연결

2026-10-22 / 기준 `5aada06` / v0.829 후속 / 개발 schema064.
[현재 상태](status.md) · [검증](../evidence/pilot-serving-access-inputs-2026-10-22.json).

후속 [기존 설치 초기 API 공급](pilot-access-supply.md)·[검증](../evidence/pilot-access-supply-2026-10-22.json)에서 공식 operator/관련511 회귀를 수용했다. 이 문서의 준비 수용은 그대로이며, 당시 다음 티켓의 공유 Secret 키 추가/worker projection 선행 제안은 **공유 Secret·worker 무변경/전용 API 접근 Secret+API CAS**로 대체했다. 실제 image/064 전환·운영 적용/중앙 사용자 여정은 아직 미수용이다. 아래는 직전 준비 증분의 계약·증거 이력이다.

## 수용 범위

기존 중앙 LWS reader는 구현되어 있었지만 공식 설치 입력 준비가 agent-backed `restricted-reader-v1`로 한정되어 있었다. 기존 provider factory를 재사용해 `restricted-serving-reader-v1`도 준비한다. 새 agent/source·namespace·프로젝트·키·토큰·권한·회계기를 만들지 않는다. 중앙 usage/release·원장/Credit·현재 권한/CAS/멱등성/불변 감사와 SQL은 변경하지 않았다.

수용한 것은 **초기 bundle 준비·실제 로컬 materializer·기존 Deployment CAS 요청의 보존·LOCAL API 연결**이다. 기존 제품 Secret에 처음 붙이는 live CAS/rollout 기능, 실제 provider 활성화·사용자 LWS 실행·GPU 정산은 이번 수용이 아니다. 기존 설치 namespace에 준비 사본을 재설치하지 않는다.

## 입력과 발행 계약

- 기존 `prepare_pilot_access_bundle` CLI와 입력 형식을 그대로 쓴다. `cluster_issuer`/`reader_provider` private JSON 절대 경로는 필수, 별도 probe issuer는 선택이다. [기존 명령과 runtime 경계](pilot-api-access-inputs.md)를 따른다.
- legacy reader는 유지한다. 중앙 reader는 기존 loader의 정확한 project/group/LWS UID·cluster/namespace UID·provider ID/epoch·native HTTPS/CA·전용 SA UID·token 검사를 통과해야 한다. agent/source 혼합, 빠진 LWS pin, 비정규 UUID, reserved namespace, watch/log 계약은 거절한다. 명시 전달된 cluster/namespace/namespace UID pin도 대조한다.
- 준비 중 `current()`는 파일 현재성만 확인한다. `verify()`·native API·RBAC 심사·발급·중앙 활성화는 하지 않는다. bundle에는 실행 project/group의 중앙 등록 권위가 없으므로 선언된 binding을 실제 권한으로 표시하지 않는다.
- 원래 bootstrap/DB/TLS/OIDC/key/login token 바이트를 유지한다. reader 설정의 파일 경로만 `/runtime/access-reader.*`로 치환한다. 같은 descriptor config hash와 원래 ID/epoch/UID를 유지하며 가짜 agent/source는 추가하지 않는다.
- private receipt에 reader config hash와 입력 파일의 절대 경로→원문 SHA map을 canonical hash한 `input_sha256`만 추가한다. 원문·경로 map·비밀 값은 출력하지 않는다. token/key/CA/JSON·epoch/UID뿐 아니라 의미가 같은 JSON 공백 변경도 발행 시 재독으로 거절한다.
- 입력 검증→새 `/tmp` 출력 create-only→기존 phase/보조 자료 쓰기→원본 bundle/login 재검사→전체 입력 재준비 결과 대조→receipt 마지막 쓰기/fsync/readback 순서다. 이것은 변경 탐지이며 파일시스템 원자 snapshot/ABA 방지나 중앙 권한 검증은 아니다. 변경·중단의 부분 출력은 보존하고 receipt 없이 남긴다. 같은 목적지를 덮어쓰거나 자동 resume하지 않는다.

runtime 접근 파일은 기존5개(선택 probe 포함7개)다. API만 접근 파일과 API 개인 키를 받고 worker3개는 자기 DSN만 받는다. 초기 관리자 migrate/bootstrap/check Job의 기존 full mount는 유지한다. public runtime certificate/release 파일0644·private key/token/DSN/access CA0600 경계도 바꾸지 않았다.

## 실제 실행한 로컬 검증

신규 TEST24개와 기존 관련443개, 최종8파일 **467수집/467 call/467통과·1401phase·JUnit487.221초**다. 실패/오류/skip0·경고2·원래 pytest/driver exit0이다. 테스트 전체 프로젝트의 수집/실행은 이번0이며 후보 수는 합산하지 않는다.

신규 시험은 원래 바이트·target/descriptor pin 보존, 명시 pin 불일치3·혼합/범위 위반7, 복사 중 drift7, 네트워크/발급 금지, 동시8개 한 winner, 실제 child exit73 후 부분 보존/별도 CLI process의 새 출력 재시작을 포함한다. optional probe 두 경우 모두 네 역할의 **rendered init shell을 실제 실행**하고 접근 파일 격리·파일 모드·기존 UID/resourceVersion CAS 요청/재생·foreign UID 거절을 확인했다. 이는 apiserver CAS가 아니다.

별도 신규 통합1개는 새 `/tmp` PostgreSQL·LOCAL TLS upstream과 **합성 중앙 LWS graph**다. 기존 승인/provider 검증·활성화/session fixture의 원래 키/epoch를 bundle→실제 API materializer→기존 `entrypoints.main.build`로 전달했다. API를3회 재구성해 소유자 발급/제한 Pending Pod 조회·비소유자403·철회 전후/재시작 후403을 확인했다. reservations/credit_holds/usage_intervals/ledger/quota_buckets/serving_commands/agents snapshot은 불변이다. 렌더링한 bootstrap을 DB에 다시 적용하거나 우회 프로젝트를 만들지 않았다. gateway TLS는 LOCAL fixture를 사용했으므로 full pilot config loader·실제 설치 gateway 주소 수용으로 확대하지 않는다.

초기 red1실패로 기존 거절을 재현했다. 후보64수집/62통과·2실패는 public 파일까지0600을 요구한 시험 기대를 기존0644 계약으로 고쳤다. 다음 후보24수집/23통과·1setup 오류는 가져오지 않은 session fixture를 보정했고 후보24통과 뒤 최종467을 실행했다. 모두 private 원자료에 보존하며 최종 수에 합산하지 않는다.

정적7종(ruff/format·스크립트 module/standalone mypy·설계/OpenAPI/diff) exit0이다. 제품 package 변경0·기존 wheel7개 재사용/재빌드0·현재875 payload/RECORD/metadata/의존/entry point 일치, 새 완전 offline 환경의 제품7/의존31/CLI27/runtime import40을 확인했다. 시험 소스3968 전후 동일·새 `/tmp/g99t.Rv28bIL4` fixture pidfile0·SQL001..064/uv.lock/원본11/동결45·도구161·직전 감사174참조를 보존했다.

private 감사는 `/tmp/gp-serving-stage.PtjVlNyy/audit-result.json` SHA `aca2f8b2e90a131826998537cc7eafaf1f8b71cc17a3588e1bd1fa34ab4fcb32`·원자료81참조다. 디렉터리0700/감사0600이며 원문 자격은 커밋하지 않았다. 관련 시험은 같은 디렉터리의 `run.py final`에 기록된8파일·command/collection/phases/JUnit/원래 process terminal로 재현한다. 기존 완료 출력은 재사용/덮어쓰기하지 않고 새 private 시험 root/새 `/tmp` DB를 지정한다.

## 다음 개발·시험과 실제 경계

1. 기존 installed Secret/API에 대한 **초기 access 공급 CAS**를 기존 updater·현재 주체/대상/UID/resourceVersion·불변 이력 재사용으로 연결한다. 키/epoch·DB/TLS/bootstrap/catalog 보존·응답 유실 재생·foreign/drift/중단/경쟁을 시험한다. 현재 worker full mount가 남으면 공유 Secret에 접근 키를 먼저 넣지 않는다. worker3개의 역할별 projection 선행 확인/필요 CAS→Secret→API projection/rollout 순서와 영향 범위를 구체화한다. 준비만으로 live 공급 완료를 주장하지 않는다.
2. 보정 wheel의 실제 image 공급·전환 시점 보호/쓰기 영향·원복 접근과 기존 승인을 대조해 **같은 pilot062→064 DB-owner migrate/check** 및 역할 보존을 수용한다. 완료 최신062 백업/격리 복원은 이유 없이 반복하지 않는다.
3. 같은 설치의 중앙 provider/epoch와 실제 LWS UID chain을 확인하고 공식 API/CLI 요청·승인·발급·조회·비소유자/CA/주소/UID 교체 거절·철회·제품 재시작을 수용한다. LOCAL Pending graph는 실제 LWS 실행 증거가 아니다.

이번 actual cluster/API/live DB 재조회·새 dump·Secret/RBAC/host/GPU/Unknown 변경·image build/import/rollout·DB35 접촉은0이다. 마지막 실제062/image5947e17/867과 개발064/875를 구분한다. API404/Pod 종료/관측 누락·합성 fixture/ACK로 물리 반환/fence나 Unknown/Credit/slot 해제를 추정하지 않는다. P1 원래 source-S1/독립 물리 증거/GPU/LWS 비영 중앙 정산·지원 다중노드, P3 고정 동시/in-flight 장애/외부 custody/실제 RPO-RTO·최종 안정 전체 회귀와 **첫 배포판/RC는 미완료**다.
