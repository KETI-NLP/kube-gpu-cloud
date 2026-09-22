# v0.49 NRI 관측 프로토콜 구현·호환 검증

후속 v0.121의 정상 idle/부분 frame timeout 계약은 [idle 경계](nri-observer-idle-contract.md)를 따른다. 아래의 timeout 설명은 당시 기본 probe 동작이며 현재 `allow_idle=True` 호출의 정상 idle 반환을 포함하지 않는다.

2026-09-18 / P-01. [v0.48](allocation-lifecycle-v2-contract.md)의 다음 관측 transport를 Python으로 구현했다. 실제 노드 socket 등록·plugin 배포·GPU 실행은 하지 않았다. [M-04 중앙 계약](observation-ingest-contract.md)은 설계이며 이번 서버 API/DB 구현이 아니다.

## 원본과 wire

[원본 schema·hash](../../packages/evidence/src/gpu_platform_evidence/proto/nri/sources.json)는 NRI0.11.0 api.proto, ttrpc1.2.7 request.proto와 그 **자체** proto/status.proto다. 기존 protobuf/compiler 버전을 유지하며 [재현 도구](../../scripts/nri_proto.py)가 descriptor를 byte-for-byte 검증한다. [NRI mux](https://github.com/containerd/nri/blob/v0.11.0/pkg/net/multiplex/mux.go)·[연결 번호](https://github.com/containerd/nri/blob/v0.11.0/pkg/net/multiplex/ttrpc.go)·[ttrpc 규약](https://github.com/containerd/ttrpc/blob/v1.2.7/PROTOCOL.md)을 대조했다.

[codec](../../packages/evidence/src/gpu_platform_evidence/nri_wire.py)은 8byte mux header(channel/length), 10byte ttrpc header(length/stream/type/flags), logical connection1 Plugin/2 Runtime, odd client stream ID를 구현한다. 두 channel은 각각 별도 byte buffer를 사용한다. network fragment·mux chunk·ttrpc message의 경계가 같다고 가정하지 않는다. unary Request/Response만 지원하며 streaming Data/flags는 거절한다.

메시지 상한4MiB, mux payload4MiB+10, 전체 buffer3×mux 상한, 한 feed의 frame64개, 세션 callback10,000개, sync object1,024개, Pod UID allowlist64개다. 잘못된 길이는 payload 전체를 기다리기 전에 거절한다. unknown protobuf 필드는 버리며 원본 보존을 주장하지 않는다.

## 관측 세션·정보 최소화

[세션](../../packages/agent/src/gpu_platform_agent/nri_observer.py)은 **주입된 socket**만 사용하며 실제 NRI 경로에 연결하는 CLI/dialer가 없다. RegisterPlugin을 Runtime 연결로 보내면서 Plugin 연결의 Configure/Synchronize도 처리하여 등록 응답 전 callback을 막는 교착을 피한다. 등록 응답과 최종 sync가 모두 확인되어야 ready다. runtime 이름/버전은 호출자가 고정한 값과 일치해야 한다.

Configure가 구독하는 이벤트는 Create/PostCreate/Start/PostStart/Stop/Remove container다. Create/Stop 응답은 빈 조정/갱신 목록이고 StateChange는 Empty다. unsolicited UpdateContainers·컨테이너 변경·프로세스 종료·장치 조정 함수는 제공하지 않는다. 기능상 관측 전용이어도 plugin 장애/지연이 runtime에 미치는 영향은 live 설치 전 별도 시험이 필요하다.

allowlist Pod의 UID/namespace/name/sandbox/runtime handler와 container ID/name/state/존재하는 source timestamp만 projection에 남긴다. config·metadata·args/env·labels/임의 annotations·status message·mount/device 목록은 저장하지 않는다. 현재 projection은 GPU identity가 없으며 기존 device/UID 관측 및 권한 있는 allocation source를 대체하지 않는다. 0 timestamp는 None이며 관측 시각으로 사용 시작/종료를 합성하지 않는다.

Synchronize는 container가 Pod보다 먼저 온 chunk도 처리한다. 마지막 chunk까지 모은 제한된 projection을 한 batch로 전달하고 RecoveredUnproven으로 표시한다. 누락 callback·과거 실행 구간·v2 binding generation은 생성하지 않는다. 재접속은 새 session ID와 새 sync를 요구한다. session_id/sequence는 **저장이 확인된 projection batch**의 순서이며 raw RPC 총수나 runtime binding별 순서가 아니다. rpc_stream은 연관된 ttrpc 요청 ID이며 chunk sync는 최종 chunk ID를 가리킨다.

## 저장 확인·장애

ProjectionSink.append는 caller가 공급하는 port다. handler는 append 반환 후에만 RPC 성공을 보낸다. projection에 head/previous_hash를 계산하며 execution_enabled/accounting_eligible/release_verified/wire_preserved는 false다. 중앙 신원/서명·내구 sink·원본 ACK 구현은 아직 없다. 메모리 시험 sink를 production 저장소로 표시하지 않는다.

sink가 저장한 뒤 응답만 유실한 경우도 있으므로 예외 시 pending_record를 보존하고 sink_uncertain/Gap으로 세션을 닫는다. 같은 sequence로 다른 Gap을 재append하지 않는다. source 결과 재조회/중복 ACK는 M-04에서 고정한다. transport EOF/시간 초과/부분 frame·stream 재사용·source mismatch도 Gap이며 성공 응답/회계 해제는 없다. poll의 bounded timeout은 개발 probe의 I/O 예산이며 운영 idle 유지/독립 workload deadline과 다르다. sink 호출 자체의 강제 취소/지연 SLO도 후속이다.

## 독립 호환 증거와 범위

[Go 모의 런타임](../../scripts/nri_oracle/main.go)은 수정하지 않은 upstream NRI/ttrpc library를 사용한다. [Python 구동 도구](../../scripts/nri_compatibility.py)가 개발 호스트의 임시 Unix socket에서 registration, Configure, Sync2chunk, Create, PostCreate/Start/PostStart, Stop, Remove, Shutdown을 교환한다.10callback·9projection batch의 hash chain과 민감 필드 제거·mutation 응답0을 검증했다. Go는 개발용 oracle에만 필요하다.

[프로토콜 시험](../../tests/test_nri_protocol.py)은 fragment/interleave·header/크기·순서·EOF/timeout·source pin·stream 재사용·redaction·sink 저장 응답 유실을 다룬다. [검증 JSON](../evidence/nri-training-integration-2026-09-18.json)은 새 시험, 관련 기존 회귀, 정적 검사·wheel·보존을 분리한다. 전체 기존1,613시험을 이번에 모두 재실행한 것으로 집계하지 않는다.

P-01 로컬 wire 적합성은 완료했으며 P-02 실제 image/manifest/RBAC/socket 권한·runtime 지연·rollback 검토가 남는다. 중앙 원본/현재 신원·철회·독립 fencing/물리 반환이 없으므로 실제 GPU 사용량 발행을 활성화하지 않는다.
