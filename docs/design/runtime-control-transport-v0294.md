# v0.294 GPU 실행 controller의 상호 TLS 연결

2026-10-05 KST, 기준 `58aefba`. [원래 GPU 실행기](runtime-gpu-node-v0293.md)의 내부 port를 상호 TLS 인증과 현재
controller scope 검사로 연결했다. [검증 기록](../evidence/runtime-control-transport-v0294-2026-10-05.json)은 실제 loopback TLS와
기존 signed journal·sealed ELF 시험이며 OS/BPF/긍정 allocation provider는 fixture다. 실제 pilot listener·독립 exclusive
producer·API/worker/CRI 배포·GPU 실행·LWS 비영 정산은 아직 수용하지 않았다.

## 인증과 현재 호출 범위

`RuntimeControlServer`는 deployment가 이미 accept한 연결 하나만 받아 닫는다. listener 주소나 credential을 자동 생성하지
않는다. server/client는 명시적 context·CERT_REQUIRED·TLS1.3을 요구하며 key logging·지연 peer 인증·resumed session을
거절한다. client는 고정 IP/port·인증서 hostname·exact server leaf DER SHA를 검증한다. proxy/DNS routing이 없고 생성 시
고정한 endpoint/context 교체도 거절한다. 배포는 제한된 listener와 bounded concurrency를 별도로 구성해야 한다.

검증된 peer certificate DER SHA·원래 target/custody SHA·operation으로 trusted `authorize`를 호출한다. CA membership만으로
권한을 부여하지 않는다. callback은 원래 runtime lease 아래 매 요청 controller scope·철회·유효성을 확인하고 허용 시 None,
거절 시 exception을 반환한다. credential 유효 기간의 TLS 검사는 handshake에 적용되며 callback의 현재 정책 검사를 대체하지
않는다. callback은 원래 runtime current_reader와 별개이며 allocation/fence/deadline bool을 만들지 않는다. 같은 handler는
현재 permission/ownership·신규 launch의 source/OS/device/시간을 기존 경로로 재검증한다. public 사용자 endpoint가 아니다.

## 제한된 wire 계약과 실패 복구

한 TLS 연결에는 요청 하나와 응답 하나만 처리한다. network-order 길이4바이트 뒤 canonical JSON이며 요청1KiB·응답64KiB다.
handshake/요청 읽기와 응답 쓰기를 제한하고 duplicate key·NaN·비정규 JSON·부분/무응답·과대 길이를 거절한다. 요청은 profile과
operation/target SHA/custody SHA뿐이다. arbitrary argv/path·권한 bool·새 target/plan을 받지 않는다. 응답 request SHA와 inner
target/operation/native_invoked를 대조하며 포함된 allocation/deadline/release/회계 권한 필드는 정확히 false여야 한다.
transport 성공도 정산 권한으로 승격하지 않는다.

권한 callback과 dispatch는 같은 lifetime-owned journal/lease를 사용한다. 별도 transport journal·grant·회계·SQL은 없다.
기존 Dispatch→Receipt가 native 효과를 보존한다. 연결 실패·dispatch 거절·응답 유실은 고정된
`RuntimeControlOutcomeUnavailable`로만 노출하며 remote exception·credential·원문을 반환하지 않는다. client는 자동 재전송하지
않는다. 같은 원래 target/operation을 원래 journal로 재심사하며 응답 부재를 native 효과 없음·GPU 반환·예약/Credit/slot 해제로
해석하지 않는다. 응답 send timeout은 native 실행의 독립 deadline이 아니며 기존 bounded native/OS와 원래 deadline을 쓴다.
send가 실패해도 Known은 남고 native Receipt가 유실된 Unresolved는 재실행하지 않는다. recovery-only 복원에서도 현재
controller/permission/ownership을 확인하되 source/launch gate 상실로 Known/owned 복구를 불필요하게 막지 않는다.

## 로컬 시험과 배포 증거의 구분

신규44개 집중 시험은39.34초에 통과했다. 실제 loopback TCP/TLS handshake·peer chain/EKU/expiry·hostname/server pin과 원래
signed journal을 연결했다. OS/BPF/current provider는 fixture이며 native ELF는 container/GPU가 아니다. 32경쟁 native 효과1회,
missing/stranger/expired/server-only certificate 거절, 현재 peer/permission 철회, closed 요청·wire·길이/시간 제한, 응답 binding/
권한 승격 거절, Known 응답 유실·Unresolved native Receipt 유실 뒤 process reopen을 검증했다. 초기32통과26.72초는 확대 전
이력이며 현재44개나 최종 관련 집계에 합산하지 않는다.

안정화 후 최종 관련35파일 수집/실행/통과1,632/1,632/1,632·442.61초·실패/오류/건너뜀0·경고2다. 전체7,355는1.84초
수집만 했다. fresh 완전 offline 제품7/의존성31/module7/console26·source/wheel payload530·별도 fresh wheel-only 신규
module1 import를 확인했다. Ruff/format2·mypy1·SQL001..062/lock63·원본11·동결45·원래 capture/raw·기존 runtime19모듈/
journal 계약을 대조했고 잔여 증분 pytest/새 /tmp PostgreSQL/native process0이다. 기존 중앙 회계 source는 변경하지 않았다.
`response_sent`는 server send 완료의 로컬 표시이지 peer 수신/ACK·head/currentness·배포 수용 증거가 아니다.

network 없는 wheel7을 새로 빌드했다. 최종 관련 JUnit/source/wheel hash·fresh offline 설치 결과는 검증 JSON을 우선한다.
개발 호스트의 loopback 시험만 했으며 actual cluster/helper/host child/unit/GPU/Secret/managed DB/중앙 회계·원래 source/key/
outbox/Gap/Unknown 변경0이다. 보존35DB는 기동/migrate하지 않는다. 실제 product v0.259/schema062는 이전 v0.293의 읽기 증거를
유지하며 이번에 재조회하지 않았다. [Python3.12 TLS 문서](https://docs.python.org/3.12/library/ssl.html)는 peer/context 검증을
설명하지만 실제 host binary/독립 allocation/fence 수용 증거를 대체하지 않는다.

## 다음 필수 구현과 실제 시험

P1-O3는 이 인증 port에 실제 exclusive producer/current provider와 API/worker/CRI controller를 연결한 scoped pilot 배포다.
기존 승인을 artifact/rootfs/명령·정확한 node/host child/key/journal 지속성·listener/peer credential 목적지·mount 내용/
namespace inode·권한·타 workload 영향·rollback에 대조한다. 완료한 diagnostic attach나 같은 metadata/승인 질문은 반복하지
않는다. 현재 제품 LWS worker의 Kubernetes 실행 경로가 자동으로 이 port를 사용한다고 주장하지 않는다.

이어 actual runc 초기 준비·선택 GPU 계산/우회·원래 독립 기한·manager/handler 재시작·단절/clock·전체 generation/thread/context
반환·같은 LWS 기존 중앙 비영 정산, 지원 GPU 다중 노드, 동일 offline 설치 P2/P3·고정 전체 RC를 검증한다. 첫 배포판은
미완료이며 credential possession/TLS 성공/로컬 fixture로 반환·회계 권위를 만들지 않는다.
