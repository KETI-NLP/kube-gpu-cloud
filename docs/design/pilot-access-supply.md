# P2 — 기존 설치의 초기 API 접근 공급과 원래 worker 보존

2026-10-22 / 기준 `dbab73a` / v0.829 후속 / 개발 schema064.
[현재 상태](status.md) · [검증](../evidence/pilot-access-supply-2026-10-22.json).

후속 [reader 세대 재공급](pilot-reader-generation.md)은 완료된 초기/세대 plan과 원래 history를 부모로 받아 token+새 epoch만 새 immutable Secret에 공급한다. 기존 CREATE/CAS를 재사용하며 초기 계약은 유지한다. 같은 pilot 실제 수용과 관련295 결과는 [검증](../evidence/pilot-reader-generation-2026-10-22.json)을 따른다. 아래 최초 수용/경계 기록은 보존한다.

후속 [같은 설치 실제 접근 공급/중앙 연결/제한 사용자 여정](pilot-access-actual.md)·[검증](../evidence/pilot-access-actual-2026-10-22.json)에서 전용 Secret/API CAS/native verify·issuer/reader·원래 lease 요청/승인/자격/철회/거절을 수용했다. 새 `prepare-live`는 원본 DB/TLS/bootstrap Secret을 파일로 내보내지 않는다. 현재 native 요약503/LWS 부재·제품 재시작·proof/token/epoch 재공급은 미수용이다. 아래 최초511/당시 환경을 보존하며 완료 image/064/초기 공급을 반복하지 않는다.

## 구현과 설계 판단

공식 `scripts/run_pilot_access_supply.py`가 offline prepare→inspect→명시 apply→별도 verify를 제공한다. 효과 범위는 **같은 제품 namespace의 전용 immutable Secret1개 CREATE와 원래 API Deployment1개 UID/resourceVersion CAS**다. 기존 공유 Secret·worker3개·DB/PVC·RBAC·host·GPU·Unknown은 변경하지 않는다. 새 자격/프로젝트/agent/source·중앙 활성화·회계 경로를 만들지 않는다.

직전 제안은 worker projection을 좁힌 뒤 공유 Secret에 접근 키를 추가하는 순서였다. 현재 실제 네 역할 모두 공유 Secret의 full mount였다. Pod의 API 부재만으로 옛 full-mount 프로세스의 물리 종료/새 키 비노출을 증명할 수 없으므로 **그 공유 Secret에 새 키를 넣지 않는 방식**으로 대체했다. 불필요한 worker 중지/재시작·물리 반환 판정은 추가하지 않는다. 이것은 기존 worker mount의 모든 과거 비밀 노출을 복구하거나 host 관리자/RBAC 전체를 격리했다는 주장이 아니다.

`gpu-platform-api-access-inputs`에는 공급된 기존 접근 파일5개(선택 probe 포함7개)와 `adapter-config.json` 조각만 있다. DB DSN·TLS 키·release/전체 config를 복제하지 않는다. API는 기존 공유 입력을 자기 역할 projection으로 읽고, 전용 Secret은 첫 materializer에만 read-only mount한다. 기존 materializer 뒤에 Python3.12의 엄격한 access-only JSON 병합·private 접근 파일 복사를 실행한다. 원래 config/DB/TLS/release는 매 기동 기존 공유 원본에서 읽는다. 조각에 DB/schema/TLS 등 임의 필드를 넣거나 기존 access 설정을 덮는 것은 금지다. 원래 API spec·image·replicas·다른 init/sidecar·메타데이터는 보존하며, 빠진 release manifest annotation만 원래 release SHA로 결속한다. 기존 다른 SHA면 거절한다.

이 구현은 **초기 공급**이다. 이미 구성된 access 입력을 덮거나 immutable Secret을 재생성/수정하는 회전 경로가 아니다. DB/TLS/release 원본을 다시 읽는 로컬 시험은 완전한 실제 credential/key/epoch 회전 수용이 아니다. 별도 namespace의 기존 권한/관리자 신뢰 경계를 바꾸지 않는다.

## 현재성·불변 이력·CAS

prepare는 private source Secret snapshot·DeploymentList4개·대상 UID/주체/context/node boot/image ID·기존 접근 입력을 받는다. 명시 current064 pilot/API TLS·원래 release SHA·원래 키/epoch/target pin을 검사한다. 입력은 기존 reader factory로 처리하고 namespace/등록/RBAC/중앙 활성화로 확대하지 않는다. 새 /tmp 사본0700/plan0600·정규 경로/부모 symlink/기존 출력 거절·fsync를 적용한다. CLI 오류에는 원문 예외/경로·자격을 출력하지 않는다.

execute는 기존 pinned kubeconfig fd와 current subject/cluster/namespace/node·권한 검사를 재사용한다. 각 효과 앞뒤 원래 공유 Secret UID/data hash·worker3개 UID/spec·API UID/원래 또는 desired spec·공급 입력 원문/hash를 다시 대조한다. inspect/verify는 get/list만 요구하며 create/update 권한을 요구하지 않는다. verify의 native Pod/ReplicaSet/image/Ready 심사는 기존 `_ready_evidence`를 재사용한다. **Ready는 provider 검증/활성화·자격 발급/조회·GPU 수용이 아니다.**

Secret CREATE는 기존 `Installer.create`의 단일 writer lock·동일 SQLite schema·Session/CreateIntent/Created hash-chain과 server dry-run/정확 readback을 사용한다. foreign 객체/UID 변경·불명 CREATE 뒤 부재는 거절하고 자동 재생성/정리하지 않는다. API CAS는 기존 credential operator의 내구 intent helper를 재사용한다. helper의 기본 contract/기존 호출 바이트는 유지하며 새 명시 contract만 선택한다. intent 전체 digest를 같은 설치 이력의 `ReplaceIntent`에 결속해 UID/원래 resourceVersion/request digest 변조를 탐지한다. SQLite 표/trigger·새 DB 권위/회계기는 추가하지 않았다.

CAS 응답 유실 뒤 실제 desired spec/UID·원래 intent/hash-chain을 재검사하고 불필요한 replace를 보내지 않는다. before-effect 유실은 명시 재실행 시 **같은 UID/resourceVersion CAS**만 재전송할 수 있으며 새 버전으로 rebase하지 않는다. 완료 뒤 원래 spec으로 되돌아가거나 다른 이력이 만든 Secret/desired spec은 채택하지 않는다. 입력·원본 변경이나 효과 뒤 거절은 부분 상태를 보존하며 자동 rollback/delete/권한 회수나 전체 원자 transaction을 주장하지 않는다.

## 공식 명령과 실행 순서

아래는 형식만 보여주는 자리표시자다. 자격은 채팅/명령 출력에 붙이지 않는다. 같은 설치가 실제064/보정 image·분리 역할을 수용한 뒤 현재 target/접근 입력만 private 디렉터리에 준비하고 `prepare-live`로 원본을 메모리 조회한다. 호환 offline prepare의 source Secret snapshot은 민감 자료이며 이미 승인된 owner-private 목적지에서만 사용한다. 그때 Deployment 파일은 정확한 `apps/v1 DeploymentList` 또는 기존 `{"deployments": [...]}` 형식이다.

```bash
python -m scripts.run_pilot_access_supply prepare-live \
  --kubeconfig /tmp/private/kubeconfig --target /tmp/private/target.json \
  --access-inputs /tmp/private/access-inputs.json --directory /tmp/private/new-supply

python -m scripts.run_pilot_access_supply inspect \
  --plan /tmp/private/new-supply/plan.private.json --expected-sha256 PLAN_SHA256 \
  --access-inputs /tmp/private/access-inputs.json --kubeconfig /tmp/private/kubeconfig
```

같은 pins로 `inspect` 대신 `apply`를 명시하면 두 효과를 수행한다. `verify`는 별도 현재 native Ready 확인이며 쓰지 않는다. `prepare-live`는 원본을 메모리에서 두 번 대조한다. 기존 private snapshot이 이미 승인돼 있는 offline `prepare --source-secret ... --deployments ...`도 호환 유지한다. 새로운 Secret 목적지·API mount 변경을 기존 승인과 대조하되 동일 범위의 승인을 반복 요청하지 않는다. DB-owner migration/관리자 bootstrap/check·실제 사용자 여정은 이 명령이 대신하지 않는다. 재시도는 원래 plan/이력을 그대로 쓴다. 다른 history로 foreign 객체를 채택하거나 원래 불명 기록/부분 Secret을 지우지 않는다.

## 실행한 시험과 실제 읽기 전용 확인

최종8파일 **511수집/511 call/511통과**(신규39·기존472)·1533phase·JUnit137.673초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. 소스3974 전후 동일·새 `/tmp/g101t.EvYIZjAA` fixture pidfile0·전체 프로젝트 수집/실행0이다. 고정한 최종 소스의 시험만 이 수에 포함한다.

신규 시험은 legacy/중앙 reader·선택 probe, module/직접 CLI prepare, typed native-response **합성 simulator**의 실제 adapter/CREATE/CAS·foreign/current drift/권한 거절·원본과 worker 보존, 응답 유실4종·동일 CAS 버전 강제/완료 rollback 거절·intent/hash-chain 변조3종, lock 경합8·foreign history 거절을 포함한다. 실제 child exit73/별도 process가 같은 CREATE 이력을 이어가며 중복 CREATE0도 확인했다. materializer shell은 실제 실행해 config 조각/기존 DSN 재독·private 모드·기존 reader/signer loader 일치를 검증했다. native Ready verifier를 simulator로 연결하고 쓰기 권한 없이 확인·NotReady 거절을 시험했다. 기존 자격 복구/새 /tmp DB·LOCAL TLS/중앙 API fixture 회귀를 포함하지만 실제 클러스터 수용이 아니다.

초기 후보25수집/24통과·1실패는 fixture import의 경고 출력 기대를, 다음33수집/31통과·2실패는 같은 child 경고와 빠진 release annotation 처리를 보정했다. 후보33통과 뒤 CAS 이력/CLI를 추가했고38수집/36통과·2실패로 CLI의 DeploymentList decoder 누락을 찾아 기존 decoder를 재사용했다. 후보38통과와 중간 결과는 최종511에 합산하지 않는다. child fixture 경고 억제는 child 시험 interpreter에만 적용하며 제품 경고 정책은 바꾸지 않았다.

정적7종 exit0·제품 package 변경0·wheel7 재사용/재빌드0·875 payload/RECORD/metadata/의존/entry point 일치·새 완전 offline 제품7/의존31/CLI27/import40이다. SQL001..064/uv.lock/원본11/동결45·도구161·직전 감사81참조를 보존했다. private `/tmp/gp-access-supply.Mt2BS0tZ/release/audit-result.json` SHA `1931550bf78714bf1257e52383999636e61b4c5f84de5cd2b18aa287e2a63556`·130참조에 command/collection/phases/JUnit·원래 process terminal과 초기 실패를 결속했다.

실제 확인은 별도 **읽기 전용7명령**이다. 원래 endpoint/CA·주체/cluster/namespace·제품4 UID를 대조하고 workstation1/Spark Ready2·제품 Ready4·image ref `gpu-platform-pilot-runtime:local-v0829-authority-5947e17`·네 private-input full mount를 관측했다. kubeconfig는 메모리 검사만 했고 원문을 보관/출력하지 않았다. live Secret/DB/exec·schema/이미지 content 재검증·image build/import·운영 apply/rollout·RBAC/host/GPU/Unknown 변경·DB35 접촉은0이다. 마지막 실제062/867과 개발064/875를 구분한다.

## 다음 필수 개발·시험

마지막 검토에서 Secret CREATE 도중 Deployment의 상태 기록만으로 resourceVersion이 바뀌는 경우를 보정했다. **첫 CAS intent 직전** 현재 API 객체를 재독하고, 이미 기록한 불명 CAS는 여전히 다른 버전으로 rebase하지 않는다. 이 경쟁 시험1개를 추가한 뒤 최종511을 다시 실행했다. 이전 소스의510통과/JUnit134.155초/source3972와 private `/tmp/gp-access-supply.Mt2BS0tZ/audit-result.json`/96참조는 그대로 보존하고 최신 통과 수에 합산하지 않는다. 최신 감사130참조는 이 중간96참조와 그 감사 원문까지 결속한다.

다음은 같은 pilot의 **보정875 image 공급·전환 시점 backup 현재성/쓰기 영향/원복 대조→실제062→064 owner migrate/check·역할 보존→이 공식 초기 access 공급의 실제 CREATE/API CAS/verify**다. 그 뒤 전용 reader 현재 신원/권한·중앙 provider/epoch·실제 LWS UID chain과 같은 설치 API/CLI 요청/승인/발급/조회/거절/철회·제품 재시작을 수용한다. 완료한 backup/reader 인증/준비를 이유 없이 반복하지 않는다.

P1 원래 source-S1/내구 원문/archive/headACK·독립 allocation/fence/물리 증거·GPU/LWS 비영 중앙 정산·지원 다중노드, P3 고정 동시/in-flight 장애·실제 외부 source/key/epoch 회수/복구·custody/RPO-RTO·최종 안정 전체 회귀는 남는다. API404/Pod 종료/관측 누락/timeout/fixture/서명/ACK로 물리 반환이나 Unknown/Credit/slot 해제를 추정하지 않는다. 첫 배포판/RC 미완료다.
