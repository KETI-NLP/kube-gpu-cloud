# v0.313 — 실제 Task API·plugin과 원래 Python owner 제어 연결

2026-10-05 KST, 기준 `cf5a259`, DB schema062. [검증 기록](../evidence/runtime-cri-native-owner-v0313-2026-10-05.json).
P1-O3의 native 생성 연결 증분이며 actual creator/allocation/fence·사용자 GPU 수용과 첫 배포판은 미완료다.

## 실제 ABI와 생성 전 입력 대조

공식 containerd v2.2.3/API v1.10.0/plugin v1.0.0을 Go module checksum으로 고정했다. ttrpc는 v1.2.7이다.
개발 중 공개 소스를 받았고 최종 시험/빌드는 `GOPROXY=off`, `-mod=readonly`로 수행했다. 기존 Python uv.lock,
SQL001..062·원본/동결 자료나 기존 Go oracle의 manifest는 변경하지 않았다. native module의 전이 의존성 버전 변경은
동일 containerd 요구사항을 따른 것이며 Python 의존성 변경이 아니다.

`crihook.NativeDecode`는 [generated Task schema](https://github.com/containerd/containerd/blob/8b34ce391bd114e080892cccfa956ef3807c207c/api/runtime/task/v3/shim.proto)의
실제 CreateTaskRequest로 decoding한다. **routing decoder 자체는 실행 승인기가 아니다.** 실제 plugin은 원래 manager가
승인한 전체 request를 받는 `NewNative`를 사용한다. snapshot은 깊게 복사하며 first client 요청에서 만들지 않는다.
PID/CID만 맞춘 뒤 native method를 실행하면 승인되지 않은 Options.BinaryName/default runc가 최초 Python factory보다
먼저 실행될 수 있으므로, BinaryName/root/Options·rootfs/mount·stdio·TTY/checkpoint까지 원래 snapshot과 대조한다.
명시된 absolute canonical BinaryName/root가 필수이며 default/relative binary/root·SystemdCgroup·TTY/checkpoint를
현재 지원 범위로 조용히 수용하지 않는다. 원래 native unmarshaler/context는 그대로 전달하고 메시지를 재작성하지 않는다.

`scopedshim.Register/Run`은 실제 shim interface/registry로 hook을 연결하고 upstream Task plugin을 그대로 link한다.
같은 original manager의 Start/Stop/Info·bootstrap/endpoint를 fork하거나 다른 Task service로 대체하지 않는다.
nil/오류/panic/cancelled/불완전한 factory와 duplicate 등록은 거절한다. installer의 승인 request/원래 owner callback은
필수이며 환경 변수/default-positive provider/자동 소켓 발견이나 native fallback은 없다.

## Go → Python 원래 제어 연결

`OriginalControl`은 installer가 이미 연결한 **exclusive original Unix seqpacket connection**과 고정 target/필수 current
재검사 함수를 받는다. dial/discovery/receipt 생성·재연결·새 신원 채택은 하지 않는다. 연결 handoff의 peer/endpoint incarnation
검사는 original manager 책임이며 단순 UID나 truthy callback이 권위가 되는 것이 아니다.

prepare→check→원래 native Create→check→finish는 같은 연결의 sequence/request SHA로 묶인다. canonical JSON/닫힌
schema·4096byte·truncation/SCM_RIGHTS·현재성/EOF/잘못된 ACK를 검사하고 보낸 sequence를 재전송하지 않는다.
SCM_RIGHTS는 `MSG_CMSG_CLOEXEC`로 받아 모두 닫고 거절한다. caller context 종료 뒤 finish는 한 번만 bounded cleanup으로
시도하며 원래 Unknown이나 quota/Credit을 해제하지 않는다. ACK는 **생성 연결 수명**을 기술할 뿐 allocation/fence 승인이 아니다.

`PreCreateControl`은 원래 manager가 넘긴 endpoint/target/승인 OCI/factory/retained BinaryName listener를 사용한다.
accepted control socket의 SO_PEERPIDFD를 원래 Connect로 확인한 service pidfd와 대조한다. child BinaryName socket은
기존 CRIFirstCreateAuthorizer가 별도로 검증한다. 다른 PID/CID/path/field/rights는 enroll하거나 기존 owner를 교체하지 못한다.
원래 creation lease/중앙 최초 권한/factory·같은 signed bootstrap/journal과 이후 bound authorizer를 재사용한다.

처음 handshake는 5초로 제한하지만 **native 생성 중 무활동 5초를 종료/반환으로 간주하지 않는다**. 정당한 mount/worker
지연에도 원래 연결/held peer/current를 유지하고, finish에서 active call을 drain한 뒤 최초 origin scope를 닫는다.
이후 같은 owner는 계속 lifecycle을 받는다. 실패/유실 시 owned admission handle/duplicate만 닫고 manager의 원래
node/claim/bootstrap/journal과 Unknown/중앙 회계를 남긴다. 무관한 재연결 거절은 이미 동작 중인 owner를 정지시키지 않는다.

## 검증 범위와 제한

개발용 `internal/controlfixture`는 실제 generated Task.Connect와 Go→Python control, kernel parent/child를 시험하는
별도 disposable oracle이며 **production shim/creator가 아니다**. 실행 ELF를 0755로 설치한다. Go의 inherited umask가
만든 0775 ELF는 기존 guard가 거절했고, 검사 완화 없이 fixture 설치 모드를 보정했다. 새로운 fixture-only publisher나
권위를 제품 default로 사용하지 않는다.

Python 신규11개는 실제 Go service의 original peer→Python owner→original factory, 이후 같은 owner, 5.2초 지연,
foreign/field/rights 거절·기존 owner를 보존하는 재연결 거절·finish ACK 유실 뒤 같은 bootstrap 복원을 검사한다.
권위 없는 allocation 때문에 Native Create 자체는 **거절**되는 것이 정상 결과다. 이를 사용자 GPU 실행 성공으로 표시하지 않는다.
native race는 generated 전체 request/우회·불변 snapshot·실제 plugin 등록·원래 Task 보존·local Unix I/O와 32경쟁을 검증한다.
원래 creator/current/양성 중앙 정책·OS/BPF/GPU는 fixture이며 full native Task lifecycle/실제 containerd launch 수용은 아니다.

amd64/arm64 plugin archive compilation은 library build다. runnable production shim·arm64 실행·Go 실행물을 포함한 전체 offline
node 배포 수용이 아니다. Python fresh wheel/CLI와 실제 pilot image의 수준을 구분한다. 이번 pilot 접촉/변경·Secret/host/runtime/
권한/자격 목적지/GPU/managed DB 변경은0이다. 최근 pilot Deployment 선언 v0259는 [v0312의 GET 기록](runtime-cri-precreate-hook-v0312.md)이며
이번에 다시 조회하거나 설치했다고 표시하지 않는다. 최종 시험/collection/초기 오류·source/JUnit/빌드 SHA는 JSON에 있다.

## 다음 필수 구현과 실제 수용

완료한 decoder/plugin/제어 연결·같은 metadata를 반복하지 않는다. 다음은 **실제 sole creator의 original launch/request/
connected control handoff와 production entrypoint, grouped sandbox/app CID enrollment·기존 bootstrap 복원**이다.
원래 allocation/creation lease와 현재 권한 공급자, 독점 allocation effect/result·원래 Open을 연결하고 scoped artifact를 배포해야 한다.
단일 target oracle을 sandbox/app 전체 CRI나 실제 GPU authority로 올리지 않는다. native BinaryName/root/cgroupfs·원래 OCI/
image/mount/CNI의 실제 준비, node/권한/자격 목적지/restart·타 workload 영향/rollback을 기존 승인과 직접 대조한다.
이미 승인된 동일 작업은 다시 묻지 않는다.

이어서 실제 GPU 전체 generation/thread/FD/context/DMA 반환·같은 LWS 비영 중앙 정산·다중 노드/진척/ETA/중지/drain,
동일 offline P2 공식 API/CLI/worker 사용자 여정, P3 장애/upgrade/배포/복구/RPO/RTO와 고정 전체 RC를 수용한다.
선택 기능/새 회계기 없이 첫 팀 배포판 범위를 유지한다. 전체 수집만 결과는 전체 회귀 통과가 아니다.
