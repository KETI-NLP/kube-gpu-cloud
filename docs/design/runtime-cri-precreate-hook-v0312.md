# v0.312 — 원래 shim의 생성 직전 hook과 Python 소유 수명

2026-10-05 KST, 기준 `ae8f645`, DB schema062. [검증 기록](../evidence/runtime-cri-precreate-hook-v0312-2026-10-05.json).
P1-O3의 생성 연결 증분이며 **실제 creator/allocation/fence·사용자 GPU·첫 배포판 수용은 아니다**.

## 연결 위치와 범위

containerd 2.2.3의 [shim plugin interface/등록](https://github.com/containerd/containerd/blob/v2.2.3/pkg/shim/shim.go)은
`TTRPCServerUnaryOptioner.UnaryServerInterceptor`를 native Task handler 앞에서 연결한다. 해당 interface와 같은
ttrpc 1.2.7 함수 타입의 최소 Go ABI glue를 `packages/agent/native/crihook`에 구현했다. 원래 생성 전에 Python 소유자가
Connect/origin을 준비하고 **같은** native method에 동일 context/unmarshaler를 전달한다. 새 Task service나 endpoint,
bootstrap, rootfs, container, 회계기를 만들지 않는다. Go는 ABI 연결만 맡고 제품 정책·원문·중앙 권한·회계는 Python이다.
이 upstream 위치를 pilot의 설치된 custom shim으로 검증한 것은 아니다.

`Hook.New`는 원래 installer의 고정 CID/absolute canonical bundle과 필수 Decode/Prepare를 받는다. native generated
CreateTaskRequest를 쓰는 decoder는 **routing만** 읽고 원래 target과 일치해야 한다. 다른 CID/경로·nil·해제된 context·
decoder 오류/panic은 공급자 호출 전에 거절한다. 유효 첫 호출은 한 번만 Prepare/native로 진행하고 불확실한 결과 뒤에는
attempt를 초기화하지 않는다. 이 atomic latch는 **전송 중복 방지일 뿐**, GPU 권위나 영속 CAS가 아니다. 재시작 복구는
원래 claim/bootstrap/journal로 수행한다. nil/typed-nil scope, current/close 실패·panic 뒤 native fallback은 없다.
native 오류는 성공으로 바꾸지 않으며 cleanup은 원래 scope를 한 번만 닫는다. 효과의 취소·Unknown/예약 해제는 하지 않는다.

Connect와 다른 lifecycle은 같은 native service로 전달한다. 이는 별도의 lifecycle 권한 부여가 아니다. 기존 설치 소유
BinaryName→accepted SO_PEERPIDFD→중앙 reader→journal 경로가 계속 검사한다. plugin 자동 등록이나 기본 provider,
환경 변수로 만드는 키·권위·fallback은 없다. 이 hook만 설치해도 완성된 CRI가 된다는 뜻이 아니다.

## 원래 lease와 교착 방지

`runtime_cri_precreate.precreate_scope`는 원래 creation lease 안에서 endpoint scope/원래 pidfd를 열고 기존
`CRIFirstCreateAuthorizer`를 구성한다. origin의 수명은 native Create 전체에 유지하되 **thread-owned lease는 native
Create/BinaryName의 다른 worker를 기다리는 동안 잡지 않는다**. 첫 worker와 기존 factory는 동일 원래 lease를 다시
획득하고 kernel caller·원래 endpoint/spec pin·현재 중앙 권한을 검사한다. 새 local lock을 공급자 권위로 대체하지 않는다.

모든 endpoint/spec/권한 writer는 여전히 원래 공급자 lease에 협조해야 한다. capture와 worker 사이의 틈을 권한으로
해석하지 않는다. 원래 pidfd/pin/current를 재획득 후 검사하며 변형/상실 시 거절한다. native Create 안에서 추가 Connect를
호출하지 않으므로 upstream map mutex와 BinaryName의 순환 대기를 만들지 않는다.

manager는 기존 retained listener에 이 최초 인증기를 연결하고 worker를 가동한 **뒤에만** native Create를 위임한다.
native 호출을 drain한 뒤 scope를 종료해야 한다. 성공 반환 때 원래 authenticated factory/node/retained shim을 재검사한다.
factory를 한 번도 거치지 않은 성공은 채택하지 않는다. 정상 종료 후 origin은 닫고 동일 bound authorizer/node는 manager가
보유하므로 이후 호출에는 Connect나 최초 origin 재발견이 없다. 실패 시 admission handle만 닫고 부분 claim/journal/
bootstrap·원래 Unknown과 회계는 manager의 기존 복구 대상으로 남긴다. node/journal을 암묵적으로 삭제하거나 재생성하지 않는다.

## 이번 시험과 실제 환경

Python 신규7개는 별도 실제 로컬 Connect service와 자식, original RLock, 다른 worker의 기존 factory 진입을 검사한다.
실패 전/후·closed/origin 상실·factory 없는 성공 거절과 부분 journal 불변을 검사한다. native Go 시험은 실제 로컬 Unix
ttrpc에서 Create 도중 Connect가 먼저 처리됨을 확인하고 32경쟁·routing·nil/panic·철회/close·동일 payload/context와
cleanup 전달을 검사한다. **native task/decoder/공급자와 OS/BPF/GPU·중앙 양성 정책은 fixture**다. Go 통신 시험의
Empty protobuf는 production CreateTaskRequest decoder 검증이 아니다. 원래 fixture/bootstrap 복구 회귀도 함께 실행한다.

amd64/arm64 archive의 offline compilation은 ABI package build이며 runnable custom shim/offline node 설치 수용이 아니다.
amd64 native race와 Python 관련 시험의 수집/실행/통과, 전체 수집만 수치, 초기 실패와 최종 고정 source SHA는 JSON에 있다.
Python wheel-only imports는 새 module을 포함한다. **Go glue는 Python wheel의 native 실행물로 포함되었다고 주장하지 않는다.**

승인된 GET-only preflight로 두 node UID/boot/Ready, 기존 helper UID·RO host mount와 product namespace를 대조했다.
4개 제품 Deployment의 template image는 `gpu-platform-pilot-runtime:local-v0259`이고 각각 readyReplicas1이다.
OIDC Deployment는 별도 v0236이다. v0310/v0311의 v0244 표기는 과거 기준의 잘못된 최신 표기로, 이번 최신 상태에서 정정한다.
과거 증거 파일은 그대로 보존한다. Deployment 선언/Ready를 image bytes·custom shim/GPU/정산 수용으로 올리지 않는다.
이번 node exec·Secret 조회·host/runtime/권한/자격 목적지/GPU/managed DB 변경은 모두0이다.

## 다음 필수 연결과 검증

다음은 완료한 hook/origin/caller를 재구현하는 일이 아니라 **원래 manager의 production decoder/plugin 등록과
Python owner 제어 연결**이다. 같은 installer-held endpoint/listener와 lease를 사용해 승인 OCI/rootfs/mount/CNI를 공급하고,
grouped sandbox/app CID 처리·새 genesis와 원래 bootstrap 복원·BinaryName/cgroupfs·기존 runtime과의 범위를 검증한다.
현재 단일 target hook을 grouped CRI 전체 호환으로 표시하지 않는다. 현재성 callback이나 ACK를 actual allocation issuer로
승격하지 않는다. 독점 allocation effect/result·원래 Open과 device/deadline/fence가 연결되어야 실제 GPU 시험을 시작할 수 있다.

전용 handler/native artifact 설치의 exact node/권한·자격 목적지·restart/타 workload 영향·rollback을 기존 승인과 대조한다.
이미 승인된 동일 작업은 다시 묻지 않는다. 전역 containerd/default handler 변경이나 restart를 조용히 수행하지 않는다.
이어 실제 GPU의 전체 generation/thread/FD/context/DMA 반환·같은 LWS 비영 중앙 정산·다중 노드/진척/ETA/중지/drain,
동일 offline P2 공식 API/CLI/worker 여정, P3 장애/upgrade/배포/복구/RPO/RTO와 고정 전체 RC를 수용한다. 선택 기능은 추가하지 않는다.
