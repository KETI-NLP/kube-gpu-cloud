# v0.218 NRI S1 secure-import dry-run 내구 실행기

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-secure-import-dryrun-v0218-2026-09-28.json),
[v0.217 transfer credential generator](nri-s1-transfer-credential-generator-v0217.md)를 함께 본다.

## 목적과 승인 경계

secure-import 네 manifest의 server-side dry-run은 지금까지 operator가 `kubectl create --dry-run=server`를 네 번 직접
실행했다. Secret 요청 원문·응답 UID가 terminal에 나타날 수 있고, 응답 유실/중간 실패/재시작에서 어느 요청까지
전송됐는지 내구 경계가 없었다. 새 `nri_s1_secure_import_dryrun.py`는 exact plan/target/attempt/subject를 immutable file
chain에 고정하고 네 dry-run을 한 번씩 실행하는 port와 offline verifier를 제공한다.

이 도구는 external approval의 진위를 인증하지 않는다. Prepared event는 Secret payload delivery가 외부 명시 승인을
필요로 한다고 고정하며, 해당 승인이 없는 현재 turn에는 실제 Kubernetes API에 실행하지 않았다. dry-run 성공도 real
CREATE, node image import, host/GPU/DB·회계 권한이 아니다. H200은 필요하지 않다.

## 요청 전 현재성·권한 계약

`run`은 current certificate를 포함한 private plan verifier와 외부 target 결합을 API 전에 수행한다. 새0700 receipt
directory에 `Prepared`를 O_EXCL0600/fsync한 뒤 pinned CA/token transport에서 cluster/system/trial/node UID, boot,
AMD64/containerd runtime, Ready/pressure를 두 round exact 확인하고 `TargetVerified`를 보존한다.

ConfigMap→Secret→NetworkPolicy→Pod 각각에 대해 다음을 반복한다.

1. plan/target/certificate와 네 request digest를 다시 읽어 처음 header와 exact 비교
2. current target snapshot과 exact 이름 부재 확인
3. SelfSubjectReview와 해당 resource CREATE SelfSubjectAccessReview 재확인
4. `DryRunIntent`를 fsync한 뒤에만 `?dryRun=All&fieldValidation=Strict` POST 한 번
5. response apiVersion/kind/name/namespace와 request 전체 subset을 메모리에서 대조
6. exact 이름 API absence, target before/after equality 확인 뒤 secret-free `DryRunAccepted` fsync

모두 통과하면 `Complete`를 기록한다. event에는 request/plan hash와 safe response identity만 있고 Secret data, bearer,
base64 bearer, generated UID/resourceVersion을 보존하지 않는다. final summary는 Secret request가 응답으로 확인됐는지와
intent만 있어 전송 가능성만 남았는지를 분리한다.

## 실패·경쟁·재시작

- POST response 유실 또는 response 검증/absence/target-after 실패는 intent만 남겨 `unknown_dry_run_outcome=true`다.
  같은 receipt path는 재사용하지 않아 POST를 반복하지 않는다. Secret intent만으로 payload 전송을 단정하지 않는다.
- subject/access/name conflict나 plan/target expiry·변조는 해당 intent/POST 전에 중단한다.
- 기존·부분·symlink/추가 file directory는 거절하며 같은 output 경쟁자는 mkdir winner 하나만 성공한다.
- 모든 event는 sequence, previous hash, canonical JSON, exact filename prefix와 field set을 offline verifier가 다시 계산한다.
- incomplete chain은 dry-run complete로 승격되지 않는다. 새 시도는 fresh credential/certificate/plan/attempt/receipt path를
  요구하고 real object cleanup이나 node/GPU 반환을 추정하지 않는다.

## 시험과 실제 효과

집중 **16/16**, generator/dry-run을 포함한 NRI/import/transfer/lifecycle/verifier/smoke 관련 **710/710**이 socket 허용
환경에서 통과했다(경고2). 응답 유실4종, response mismatch, persisted-object oracle, target drift, subject/access/name,
plan expiry/tamper/target mismatch, event tamper/extra/binding, competing directory, restart/CLI verify와 secret 비보존을 검사했다.
전체 suite는 **5,069건 수집만** 했고 최신 전체 실행은 v0.200의4,867/4,867이다. Ruff/format783 files, package
mypy433 source+새 script1 source, compileall, design check를 통과했다.

이번 증분의 Kubernetes API request, cluster object, transfer listener, node image, host permission, GPU workload, DB·중앙
회계 변경은 모두0이다. 시험 API는 합성 fixture이며 actual admission 증거가 아니다.

## 다음 gate

v0.216의 unrelated Rancher machine/registration credential 회전과 exact Secret payload dry-run/CREATE+workstation1
containerd import 범위 명시 승인이 필요하다. 승인 후 v0.217 fresh credentials와 새 plan/attempt로 이 실행기를 actual
실행해 Complete receipt를 얻고, lifecycle create→TLS/ACK→v0.214 ref/content→v0.215 CPU smoke→두 journal UID cleanup을
수행한다. runtime restart, old image delete/GC, NRI socket lease, GPU, DB·회계는 그 범위 밖이다.
