# v0.385 — 같은 원래 creator의 GPU StartContainer 전송

기준 `9559b67`, 개발 제품 v0.385·DB schema062.
[검증](../evidence/runtime-gpu-start-rpc-v0385-2026-10-07.json).
actual image350/node payload9b8e9c8/native pair365는 변경하지 않았다. 첫 팀 배포판은 미완료다.

## 필요한 경로와 구현

v384는 원래 pre-CID plan/store와 최초 OCI bundle을 같은 creator lease에 연결했지만 GPU의
제품 StartContainer sender는 없었다. 새 `OriginalGPUStartRPC`는 설치가 독립 승인한 원래
CID·전체 request bytes/hash·daemon destination pin과 기존 enrollment owner/plan만 받는다.
CreateContainer 입력·CID·full workload policy·v5 daemon 설치 승인은 선행 조건이다.
이 client가 그 승인을 만들거나 CID를 첫 요청에서 발견하지 않는다. hash만으로 승인하지 않는다.

기존 CRI descriptor/source SHA는 보존하고 `runtime_cri_wire`의 private pool에 Start request/response만
열었다. 정확한 lowercase CID와 canonical wire·중복/unknown field·크기를 검증한다.
빈 bytes는 StartContainerResponse에서만 허용한다. Stop/Remove나 임의 CRI method는 추가하지 않았다.
빈 응답의 parser는 권위 verdict를 반환하지 않는다.

client는 같은 typed pre-CID GPU lease의 원래 creator/daemon held handles·published enrollment
record·private socket/directory pins·request bytes·worker를 재검사한다. worker가 아직 시작되지
않은 알려진 no-IO preflight는 attempt/client 참조를 소모하지 않는다. worker 시작 후 같은 객체가
원래 요청을 한 번 보낼 수 있다. 전송/불확실성이 발생한 후의 재시도와는 다르다.

기존 lease에 유지하는 단일 client 참조는 metadata attempt latch다. 두 client/32개 호출도 같은
plan에서 한 번만 예약하며, duplicate는 원래 RPC queue에 들어가기 전 거절한다. 따라서 duplicate가
이미 받은 client의 coordinator를 불필요하게 소모하거나 또 Start를 보내지 않는다.
같은 원래 metadata/RPC lock을 쓰며 별도 GPU 경쟁 lock/daemon/native journal/회계기는 없다.
이 client 참조는 quota/Credit/gateway 호출 slot이 아니며 그 예약을 해제하는 경로가 아니다.

gRPC retries/proxy를 끄고 고정 Unix destination에 같은 original creator RPC frame에서 전송한다.
응답 뒤에도 원래 authenticated Go store receipt·plan/member/source·CID·같은 lease·원문·현재성을
재검사한다. 반환값은 원래 spec0 RuntimeTarget의 routing metadata일 뿐 실행/Ready/할당/반환/
정산 증거가 아니다. 초기 Source Begin만으로 native grant나 GPU 실행을 주장하지 않는다.

응답 유실/timeout/후속 재검사 실패는 같은 coordinator의 불확실성을 보존하고 재전송을 막는다.
metadata close는 native 효과를 취소하거나 Unknown/Credit/slot을 해제하지 않는다. metadata worker
재시작은 같은 client/plan/listener/원문을 쓴다. 전체 creator 손실을 새 pidfd/client로 채택하지 않는다.
현재 권한·CAS·불변 journal·usage/release/원장/Credit·head/ACK는 기존 경로를 유지한다.

## 시험 수준

실제 로컬 Unix gRPC와 kernel/pidfd·Go original store/source를 사용한다. TEST의 Python gRPC server는
held Go daemon 자체가 아니다. socket pin/응답을 same-wire server attestation이나 v5 설치 증거로
올리지 않는다. 중앙/current/native/Root/GPU/mount는 TEST fixture다.

원래 metadata 경로·worker 재시작·두 client/32개 호출·응답만/foreign CID/unknown wire/응답 유실·
close/timeout·원래 request/hash/socket/mode/declaration 변경·no-worker/no-IO·canonical wire를 검증한다.
별도의 full-path 시험은 같은 sender 안에서 원래 Go Begin/Publish/Finish → 최초 OCI bundle/factory
→ TEST native 거절1·node 존재·기존 journal sequence0·후속 admission 거절까지 확인한다.
RPC privacy wrapper가 초기 assertion을 가리지 않도록 full-path proof를 wrapper 밖에서 확인한다.
fixture의 native 거절이며 실제 positive GPU 수용이 아니다.

초기21/21과 추가 계약까지24/24는 최종 관련 시험에 합산하지 않는다. 최종 관련·설치·전체 수집 수와
정적/보존 검사는 검증 자료와 최신 status에 별도로 기록한다. 이전 소스의 전수/관련 결과를 이번
소스 통과로 올리지 않는다. 실제 P2/P3/RPO/RTO/RC는 별도 필수 수용이다.

최종 source1,217에서 관련11파일244의 비중복122/122 원래 Popen 모두 exit0·수집/실행/통과·
실패/오류/skip0·source 전후 동일·524.210초다. 전체403파일9,926은 수집만·새 소스 전수 통과 아님이다.
fresh offline7/31/entrypoint27/payload592·공식 로컬 worker 재시작6/dump restore·새 wheel-only24/24·
제품 module320의 새 설치 prefix를 확인했다. 개발 pytest/TEST만 append하고 editable .pth나 개발
제품 bridge를 쓰지 않았다. 초기/이전/설치 결과를 최종244에 합산하지 않는다.
Ruff/format1,048·clean mypy516·보호63/11/45/native62/history와 원래 CRI proto/descriptor 보존을 확인했다.

## 다음 필수 구현·검증

실제 cooperating GPU allocation issuer/current provider와 원래 승인된 CreateContainer 입력에서
이 sender까지의 운영 설치 및 kubelet-facing CRI 진입점은 여전히 미완료다. 이 class는 arbitrary
user RPC proxy/server가 아니다. RKE2 handler만 추가하거나 기존 containerd를 원래 Python creator의
자식으로 간주하지 않는다. 실제 provider/원래 journal/중앙 현재성과 승인된 전체 사용자 생성 경로를
연결해 실패/경쟁/응답 유실/재시작을 검증해야 한다.

이어 same 실제 GPU 독립 deadline/launch fence/physical release·비영 중앙 usage/release/원장/Credit·
멀티노드 → 동일 offline P2 공식 API/CLI/worker 여정 → actual P3 복구/RPO/RTO·고정 RC다.
API404/Pod 종료/관측 누락·fixture·BPF open 제한·metadata/ACK를 물리 반환/fence로 올리지 않는다.
새 source로 과거 원문을 소급 만들거나 Unknown/새 DB·tenant로 우회하지 않는다.

이번 actual 접촉/host/NET/GPU/RBAC/자격/DB/Unknown 변경 및 보존35DB 접촉은 0이다.
이미 승인된 동일 host 조합은 반복 질문하지 않는다. 별도 global RKE2/kubelet/CRI endpoint/CNI 변경은
영향·대상을 기존 승인과 대조하고, denied 변경을 기존 privileged helper로 우회하지 않는다.
SQL001..062/uv.lock63·원본11·동결45·native62·역사 원문을 보존한다.
