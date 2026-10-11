# v0.550 — 기존 member 선언의 공식 offline 컴파일

기준 `4dba313` / v0.549 / schema062. [현재 상태](status.md), [최종 증거](../evidence/runtime-member-offline-compiler-v0550-2026-10-11.json), 기존 [metadata 작성](runtime-member-container-metadata-v0549.md), [Options 작성](runtime-native-options-authoring-v0548.md), [CDI 비교](runtime-cdi-create-policy-v0547.md), [조회 전 검사](runtime-independent-input-preflight-v0540.md)를 잇는다. 별도 실행 profile/journal/source/권위/회계기를 만들지 않고 작성된 조각을 기존 unbound member 선언으로 연결한다.

## 계약·실제 사용 경로

`runtime_member_compile.compile_member`는 독립 운영자 execution template, sandbox_config, create_config, 설치 runtime_config 원문, prefix, handler만 받는다. 수신 CRI·실제 Pod를 정책으로 채택하지 않는다. JSON detached copy에서 sandbox/gpu.options_base64와 rpc.sandbox_opaque_base64/create_opaque_base64의 **명시적 빈 문자열4개만** 채운다. 기존 값·None·bool·빠진 필드를 덮어쓰거나 기본값으로 정상화하지 않는다. selector/source/layout/caller/native anchor/recipe/권한/자원/driver/release 등 나머지 입력은 독립적으로 제공해야 한다.

기존 exact installer handler/backend 검사와 Options writer를 사용하고 선언된 CRINativeOptions를 다시 검사해 같은 직렬화 결과를 요구한다. NoPivotRoot/NoNewKeyring/shim_root가 설치 config와 다르면 거절한다. 기존 delete_force/kill_all은 routing 정책이며 변경하지 않는다. **shim_root는 routing 주소**이므로 원래 native owner root와 동일하게 만들지 않는다. 실제 native root/pin/binary/anchor/caller 신원은 기존 owners가 별도로 검사한다.

기존 sandbox_policy/create_policy가 금지된 metadata/CID/program/resource override·alias/type를 거절한다. 기존 member declaration decoder가 source/layout/caller/opaque/CDI/두 recipe 등 독립 입력을 중앙 조회 전에 재검사한다. compilation 성공은 current permission·유효 실제 member·native 준비/실행·source allocation/fence/반환·정산 권위가 아니다. bound/startup에서 기존 중앙 preparation/current/Pod graph/lease/CAS/S1/원래 fullwire·원자 usage/release/원장/Credit를 계속 적용한다.

공식 offline 명령은 다음과 같다. `--template`은 owner-private 단일-link 일반 파일이며 닫힌 키6개(`execution`, `sandbox_config`, `create_config`, `runtime_config_base64`, `prefix`, `handler`)만 가진다. execution은 기존 unbound 선언의 위4 slot을 비운 상태다. CLI template 자체는 offline 입력 파일 형식일 뿐 새로운 runtime/state profile이 아니다.

```sh
python -I -B -m gpu_platform_agent.runtime_member_compile \
  --template /private/member-template.json \
  --output /private/member-execution.json
```

결과를 기존 first-start startup.execution에 넣는다. 전체 envelope/manager/원래 primary·kubelet FD lifetime·bootstrap/native/효과 권한을 이 CLI가 생성하거나 대체하지 않는다. 아직 없는 실제 group/Pod/time/CID를 만들거나 허용된 자원·프로젝트를 우회하지 않는다. 설치 전 컴파일은 가능한 로컬 경로이며 새 코드를 배포한 실제 사용자 여정 수용과 구분한다.

## 원문 custody·실패·재시작

CLI는 기존 `_Custody`로 원래 private input FD·inode/full bytes를 전후 검사하며 actor/native 승인 경로를 호출하지 않는다. strict_json의 중복 키/비정상 수 거절과 최대16MiB 입력 경계를 적용한다. 출력 parent는 원래 owner-private directory FD·pin으로 고정하고 전후 경로를 재검사한다. 기존 node_journal.write_new의 file fsync→exclusive hard-link publish→parent fsync를 재사용한다. 새 일반 artifact일 뿐 node journal/source를 생성하지 않는다.

같은 destination의 경쟁32개는 하나만 성공한다. 이미 있는 파일·symlink·출력은 **같은 bytes여도** 덮어쓰기/재시작 채택을 하지 않는다. 발행 전 입력 교체는 출력0, parent 교체는 새 경로로 redirect0다. file fsync 실패는 final0·자체 임시 파일 정리, parent fsync/발행 후 검사 실패는 이미 발행한 original을 보존하고 재실행은 거절한다. 성공 stdout은 SHA/bytes/published만, 실패 stdout은 고정 오류만 내보내며 config/env/원문/자격을 출력하지 않는다. 이런 실패가 실행 reservation/Unknown을 해제하지 않는다.

기존 member 조회 전 caller 검사에는 절대/정규 경로·UTF-8 argv 합산 크기 조건이 빠져 있었고, 원래 `_caller_policy`는 이를 더 늦은 native 경로에서 검사했다. **같은 기존 predicate를 새 unbound member declaration의 조회 전에만** 사용한다. 공유 bound `_independent_inputs`/decoder와 Owned/readonly에는 새 gate를 넣지 않는다. 원래 invalid caller로도 서명된 Unknown을 읽기·보존할 수 있지만 실행 admission은 원래 native dispatcher가 계속 거절한다. 요구 mask/argv 의미/identity/원래 process FD/current 검사를 약화하거나 새 caller 권위를 만들지 않는다. 실제 native 실패를 재현했다고 주장하지 않는다.

## 시험·실제 읽기 수준

신규56개는 네 slot의 원본/형태·handler/config/flags 불일치·received metadata/자원/CDI 거절·원래 caller malformed path/UTF-8/크기 조회 전 거절·양 recipe+metadata+CDI+Options의 같은 중앙/Pod 조합·32 순수 경쟁/새 프로세스2·공식 CLI/32 writer/재시작·중복 JSON/비정상 수·symlink/hardlink/mode·input/parent 교체·fsync 부분 실패와 original 보존·새 caller gate 없이 과거 bound/readonly signed Unknown의 재읽기2×3와 원문 불변을 포함한다. 관련21파일 **1,082 수집/실행/통과**·실패/오류/skip0·경고2·300.35초·동일 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**이다.

실제 양 노드 기존 host544 prefix/manifest/config inode/full SHA·ELF3와 node UID/boot/helper를 RO 대조했다. 실제 설치 config2를 사용하되 selector/source/caller/device는 **명시적 TEST**인 선언2개를 개발 호스트 공식 CLI로 컴파일하고 새 프로세스 재시작2회 거절·원본 보존을 확인했다. 이 둘은 실제 first-start 선언이나 ARM/AMD 실제 member admission이 아니다. private aggregate driver의 들여쓰기 오류로 첫 row만 들어간 잘못된 집계와 두 번째 O_EXCL 실패를 보존했다. 성공 CLI2/재시작2의 원래 출력·terminal·template를 별도 read-only closure가 재검증했으며 잘못된 집계를 수용하지 않는다. caller 검사 위치를 보정한 최종 source에서는 새 고유 label의 CLI2/재시작2를 다시 실행했다. 과거 출력 덮어쓰기·최종 통과 중복 합산0이다.

기존 AMD source9 네 개의 실제 공식 TLS current를 같은 ID/원래 registration·자격으로 새로 읽었다. 새 source/key/token/CAS/epoch0·원문 이력/Gap 보존·등록 문자열/서명/ACK/관측 부재를 물리 권위로 해석0이다. 제품4 UID/spec/Ready·API/DB Pod·Secret hash·양 node UID/boot/helper를 전후 유지했다. host/클러스터·CNI/GPU 효과0·image523/host544 payload699/source9 유지·새547..550 코드 설치0다. 공식 사용자 API/CLI 새 읽기0·old product API/DB·보존35DB/수동 SQL 접촉0이며 기존 snapshot의 old namespace UID GET-only는 구분한다.

초기 test syntax bracket 오류는 collection error/실행0, 다음46pass/2fail은 strict_json의 기존 ProtocolError를 test가 잘못 기대한 사례다. 거절은 그대로 유지하고 시험만 보정했다. 공유 decoder에 넣었던 caller 검사는 위 경계에 맞게 새 declaration으로 옮겼으며, 회귀 보강의3fail은 tuple/list canonical 표현을 시험이 직접 비교한 오류라 canonical 비교로 수정했다. 집중53/56pass·변경 전1,034pass·이전 전체15,986 수집은 최종에 중복 합산하지 않는다. 최종 source1504·기존1501/native70/SQL001..062+uv.lock63/원본11/frozen45/서명 이력·직전18증거 private2056을 검사하고 새 /tmp PostgreSQL만 사용한다. 검사 결과는 최종 증거에 기록한다.

## 다음 필수 개발·시험

P1-O3: 공식 compiler를 사용해 독립 실제 first-start 입력을 조합하고 남은 caller/native anchor·ARM source/infrastructure·한 retained original manager/primary/kubelet FD lifetime/조건부 원복을 연결한다. 새547..550를 포함한 coherent 설치/source current를 실제 효과 전에 확인→공식 actual group/Pod selector·checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 중앙 비영 정산/다중 노드다. 작성기/TEST CLI/GET/TLS current를 이 실제 수용의 대체물로 삼지 않는다.

같은 승인/CNI/key/archive를 재사용하고 효과 직전 현재 권한/source/scope/UID/boot/version·host/CNI/IPAM/log/cache/route 영향을 대조한다. Unknown/Credit/slot 임의 해제·새 프로젝트 우회·같은 승인 재질의0이다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이며 첫 팀 사용 배포판은 미완료다. 선택 기능/종료 조건 축소는 없다.
