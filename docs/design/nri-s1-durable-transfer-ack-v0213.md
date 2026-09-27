# v0.213 NRI S1 exact transfer의 내구 ACK

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-durable-transfer-ack-v0213-2026-09-27.json),
[v0.212 current readiness](nri-s1-current-import-readiness-v0212.md),
[v0.208 authenticated transfer](nri-s1-authenticated-transfer-v0208.md)를 함께 본다.

## 문제와 경계

기존 `serve_exact_artifact.py`는 receiver가 exact bytes/SHA를 확인한 뒤 보낸 authenticated ACK에204를 반환하고 결과를
stdout에 썼다. ACK 수신과 stdout 출력 사이에 server가 중단되면 내구 근거가 남지 않는 구간이었다. stdout을 나중에
합성하거나 ACK가 있었을 것이라고 추정할 수 없고, ACK 자체도 node import·image content·GPU·회계 권한이 아니다.

v0.213은 한 server instance 전용 owner-private receipt directory를 필수 CLI 입력으로 추가한다. cluster/object/node/
host/GPU/DB·회계 mutation은 수행하지 않으며 실제 pilot 전송도 이번 단계에서는 실행하지 않았다.

## 내구 전이

1. exact artifact immutable snapshot, certificate, bearer, bind/port/CIDR를 검증한 뒤 새 mode0700 directory에
   `01-prepared.json`을 O_EXCL mode0600/fsync한다. private event만 bearer SHA를 가지며 stdout summary에는 없다.
2. TLS socket bind가 성공한 뒤 `02-ready.json`을 이전 event hash에 연결해 fsync한다. bind 실패나 ready 기록 실패를
   성공으로 바꾸지 않는다.
3. receiver의 인증된 artifact GET이 하나 이상 완료된 뒤 exact ACK body를 받으면 `03-ack.json`을 먼저 O_EXCL/fsync하고
   나서만 `204`를 반환한다. event 기록 실패에서는 ACK count를 올리거나204를 보내지 않는다.
4. deadline에 ACK가 없으면 `03-failure.json`을 fsync하고 `TransferIncomplete`로 종료한다. 같은 receipt directory를
   재사용하거나 terminal을 덮어쓰지 않는다.

offline verifier는 exact file 집합,0700/0600·owner/single-link, strict field set, previous hash, artifact/certificate/
endpoint/client/download bounds와 모든 false authority flag를 재검사한다. `AckCommitted`는 server가 ACK를 내구화했다는
뜻일 뿐 client가204를 실제 수신했거나 이후 `ctr import`가 실행·성공했다는 뜻이 아니다. 그래서
`client_received_ack_response_verified=false`, `node_import_performed=false`, `gpu_or_accounting_authority=false`를
고정한다. 다음 actual 수용은 별도의 import Pod terminal/log, independent node content/ref, fresh no-hostPath non-root
smoke를 요구한다.

## 실패·경쟁·재시작

- 같은 receipt path의 concurrent server 둘 중 `mkdir` winner 하나만 Ready가 되며 loser는
  `ExactArtifactReceiptOutputExists`로 bind 전 닫힌다.
- timeout은 durable failure이고 같은 path 재시작은 거절한다. 새 attempt는 새 credential/certificate/receipt path를
  사용한다.
- ACK event fsync failure는 connection을204 없이 닫고 최종 failure를 남긴다. receiver command는 ACK POST 성공 전
  import로 진행하지 않는다.
- receipt 변조·추가 file·mode/hash-chain 불일치는 offline verify에서 닫힌다. API404·Pod 종료·ACK 누락/존재 어느 것도
  GPU 물리 반환이나 Credit/slot 해제 근거가 아니다.

## 검증과 다음 gate

TLS transfer 집중 **21/21**, NRI/renderer/lifecycle/transfer/materializer/probe 고유 관련 **635/635**가 socket 허용
환경에서 통과했다(경고2). 전체 suite는 **4,994건 수집만** 했고 최신 전체 실행은 v0.200의4,867/4,867이다.
Ruff/format, mypy436 source, compileall, design check를 통과했다. 모두 로컬 fixture이며 actual cluster/object/node/host/
GPU/DB/회계 변경은0이다.

다음 actual mutation 범위는 v0.212와 같다. 새 attempt의 durable transfer receipt를 사용해4객체를 한 head씩 만들고,
ACK receipt와 별도로 import Pod success, node content/ref, no-hostPath smoke를 검증한 뒤 known UID만 역순 정리한다.
runtime restart, old image/content delete/GC, NRI chmod, GPU, DB/회계는 그 import 단계에 포함하지 않는다. H200은 이
기능 gate의 필수 조건이 아니다.
