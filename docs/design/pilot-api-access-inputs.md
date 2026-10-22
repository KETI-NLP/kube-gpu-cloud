# P2 — 기존 pilot 접근 자격 공급과 runtime 비밀 격리

## 현재064 — 준비와 기존 설치 초기 공급 operator

[현재 installed 공급 계약·공식 명령·시험](pilot-access-supply.md) · [검증](../evidence/pilot-access-supply-2026-10-22.json).

기존 설치에는 공유 Secret의 access 키 추가가 아니라 전용 immutable 접근 Secret+원래 API CAS를 쓴다. legacy worker full mount/옛 Pod의 물리 종료를 추정하지 않고 원래 공유 Secret/worker3개를 보존한다. 전용 Secret은 접근5/선택7파일과 access-only 설정 조각만 포함한다. API는 기존 DB/TLS/release/config를 계속 읽고 fragment만 병합한다. 기존 CREATE 이력·내구 CAS intent/hash-chain·UID/resourceVersion·현재 권한·응답 유실/재시작을 재사용한다. 관련511통과·전체0·실제 운영 apply/rollout0이다. 같은 pilot064/image 전환 뒤 공식 실제 공급/verify·중앙 사용자 여정이 다음이다. 아래 초기 bundle 준비/당시 미구현 상태는 이력이다.

## 직전064 — 중앙 LWS reader 준비 연결 수용 이력

[현재 계약·실행 증거·다음 개발/시험](pilot-serving-access-inputs.md) · [검증](../evidence/pilot-serving-access-inputs-2026-10-22.json).

기존 provider factory로 legacy `restricted-reader-v1`와 중앙 `restricted-serving-reader-v1`를 모두 준비한다. 중앙 binding은 project/group/LWS UID·cluster/namespace UID이며 agent/source를 추가하지 않는다. 원래 key/epoch/descriptor·API-only5/선택7파일·원래 DB/TLS/OIDC/bootstrap·관리자 Job full mount를 유지한다. 복사 뒤 전체 입력 재독·원문 hash 결속으로 token/key/CA/epoch/UID/의미 같은 JSON 공백 drift를 거절한다. receipt는 마지막 발행·부분 출력/같은 목적지 비재시도다. 실제 등록/RBAC/활성화·API 발급은 준비 명령의 권한이 아니다.

최종 관련467수집/call/통과(신규24)·LOCAL TLS/새 /tmp DB·합성 LWS graph의 실제 materializer→API3회 재구성/철회 거절을 수용했다. 실제 installed Secret의 초기 access CAS/rollout은 아직 미구현이다. worker full mount가 남은 공유 Secret에 키를 먼저 넣지 않도록 projection 선행·Secret→API 적용 순서/UID·응답 유실·경쟁/재시작이 다음 티켓이다. 이미 설치된 namespace에 새 bundle을 재설치하지 않는다. 아래 schema062 기록은 당시 수용 이력이며 현재의 legacy-only 한정으로 읽지 않는다.

## schema062 당시 이력

2026-10-22 / 기준d3335f1 / v0.829 후속 / schema062.
[현재 상태](status.md) · [검증](../evidence/pilot-api-access-inputs-2026-10-22.json).

## 구현과 남은 연결 문제

설치·배포 스크립트4개(신규2·기존2)와 신규 TEST1개다. 검증된 기존 private bundle을 다시 render하지 않고 공급된 기존 접근 어댑터를 붙인 새 사본을 만든다. bootstrap·DB·TLS·OIDC 신원과 자격의 재생성/유효기간 연장, 키·agent·source·RBAC 생성, issuer/provider 활성화와 실제 적용은 없다. 중앙 usage/release·원장·Credit·현재 권한/CAS/멱등성/불변 감사·SQL도 바꾸지 않았다.

기존 access lease/reader provider는 agent를 참조하고 제한 조회는 agent-backed Job/Pod graph를 사용한다. 중앙 관리 LWS attempt는 agent_id가 없는 별도 serving graph다. **이번은 어느 경로에도 필요한 공급 구현이지 LWS 제한 target 연결 완료가 아니다.** 가짜 agent를 붙이거나 LWS를 Job으로 표시하지 않는다. 직전 해당 project inventory scope0을 전역 agent 부재로 확대하지 않는다. 이번 실제 클러스터/API/운영 DB 조회·변경은0이다.

## 입력·보존·발행 계약

`scripts/prepare_pilot_access_bundle.py`는 원래 receipt SHA·phase hash·객체 범위를 기존 installer로 검증한다. 입력 JSON의 cluster_issuer/reader_provider는 필수이며 access_issuer만 선택 사항이다. 값은 기존 private JSON 파일의 절대 경로다. issuer는 기존 issuer_id/epoch/key_file, reader는 기존 ProviderConfig.load 형태를 사용한다. 실제 값이 아닌 형식 예시는 다음과 같다.

```json
{
  "cluster_issuer": "/tmp/private-access/cluster-issuer.json",
  "reader_provider": "/tmp/private-access/reader.json",
  "access_issuer": "/tmp/private-access/probe-issuer.json"
}
```

cluster/probe의 ID·epoch·32byte key domain을 분리한다. reader는 원래 cluster UID와 맞는 restricted-reader-v1만 허용하고 private token·CA pin·정규 HTTPS를 검사한다. 입력 재독으로 변경을 거절한다. **등록 신원·namespace UID·현재 권한·GET-only RBAC는 실제 기존 중앙 활성화 심사 사항**이다. 준비 receipt는 이를 확인했다고 표시하지 않으며 쓰기 가능한 route 자격을 reader로 승인하지 않는다.

원래 API TLS certificate SHA/listener8443을 대조하고 원래 서비스 DNS/CA/cert/key를 사용한다. 원래 Secret의 config.json 외 기존 항목은 모두 같은 바이트다. 보조 operator/user token은 원래 hash, OIDC private key는 기존 JWKS 공개키/kid와 대조해 그대로 복사한다. 만료 자격을 갱신하지 않는다. 기존 access 설정이 있는 bundle은 초기 attach 대상이 아니며 회전 경로를 대신하지 않는다.

새 /tmp 출력만 create-only로 만들고 parent symlink/경로 우회·기존 목적지를 거절한다. 디렉터리0700/파일0600·phase/보조 파일 쓰기→source 재검사→receipt 마지막 쓰기/fsync→기존 installer 재독 순서다. 중단된 사본은 유효 receipt가 없으며 새 목적지에서 원래 신원 그대로 재시작한다. CLI 오류는 private 값/경로의 예외 내용을 출력하지 않는다.

## runtime 격리와 운영 경계

runtime Deployment4개는 Secret.items 허용 목록으로 자기 DSN만 마운트한다. API만 api.key/cursor·접근 파일5개(선택 probe 포함7개)를 받는다. worker3개는 API 개인 키·접근 파일·다른 역할 DSN을 마운트하지 않는다. user-serving-worker catalog와 serving-scope-worker의 기존 scope 설정은 유지한다. **초기 migrate/bootstrap/check 관리자 Job의 전체 입력 mount는 기존대로다.** API-only라는 범위는 상시 runtime 역할 사이의 격리다.

기존 updater는 legacy full mount 또는 정확한 역할별 projection만 허용하고 기존 CAS/UID·원래 spec을 유지한다. API 접근 파일과 projection을 보존하며 worker로 확대하지 않는다. 기존 live 설치에 키를 붙이거나 full mount를 좁히는 CAS 적용은 이번 준비 명령의 기능이 아니다.

설치 전 bundle·입력이 준비된 경우 아래 자리표시자를 실제 private 경로/원래 SHA로 대체한다. 이미 설치된 namespace에 이 사본을 재설치해 현재 상태를 덮어쓰지 않는다.

```bash
python -m scripts.prepare_pilot_access_bundle \
  --bundle /tmp/private-original/bundle \
  --expected-sha256 ORIGINAL_RECEIPT_SHA256 \
  --access-inputs /tmp/private-access/inputs.json \
  --output-directory /tmp/private-access/new-bundle
```

receipt는 공급 검증이지 실제 신원·RBAC·allocation/fence 권위가 아니다. API404/Pod 종료/관측 누락·합성 fixture로 Unknown·Credit·호출 slot을 해제하지 않는다. DB35·운영 DB·host/GPU 변경0이며 이전 최신 dump 목적지 거절도 우회하지 않았다.

## 검증·다음 티켓

최종8파일 **463수집/실제 call463/통과463(신규41·기존422),1389phase,160.644초·실패/오류/skip0·경고2·pytest/driver exit0**다. 원래 신원·보조 key/token 보존, 선택 probe/domain 분리, mount 및 로컬 shell materializer 격리, 잘못된 입력/CA/token·원본 변조·경로 우회 거절, 동시8개 생성의 단일 승자, 복사 중단/새 목적지 재시작, legacy/새 projection rollout replay·drift 거절, CLI 모듈/직접 실행의 오류 비밀 미출력을 검증했다. 기존 TLS·owner/revoke와 새 /tmp PostgreSQL 역할/권한 회귀를 포함하지만 실제 pilot 발급·GPU/LWS 수용은 아니다.

후보32 및 초기 sandbox462수집/433통과·2실패/27setup오류(exit1)는 별도 보존·합산0이다. 초기 TLS socket EPERM 확인 후 별도 호스트 실행의 새 /tmp fixture/loopback으로 재검증했다. 전체 프로젝트 수집/실행0이다. 최종 tracked+신규3929파일 전후 고정·SQL62/uv.lock/원본11/동결45·직전 감사114자료 보존과 전체868 runtime payload/원래 wheel7 SHA 일치를 확인했다. 이번 wheel/native/image 재빌드·반입·live rollout0이며 직전 실제 image는5947e17/867이다(이번 재조회0). 감사56자료를 결속했다.

다음 P2는 **기존 LWS scope/attempt/member UID graph의 제한 조회 target 연결**→같은 설치의 공급/CAS·전용 reader 현재 신원/권한→공식 API/CLI 요청/승인/소유자 발급·조회/비소유자·주소/CA 변조 거절/철회·재시작이다. P1 실제 source-S1/GPU/LWS 비영 중앙 정산·다중노드와 P3 최신 백업/외부 custody·고정 장애/RPO-RTO·최종 안정 전수도 남는다. 첫 배포판/RC 미완료이며 완료 작업/기존 승인 반복·새 source/tenant로 Unknown 우회0이다.
