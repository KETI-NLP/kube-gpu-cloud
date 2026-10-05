# v0.318 — 원래 containerd 입력의 전체 native Create 요청 공급

2026-10-05 KST, 기준 `a1d7795`, DB schema062.
[검증 기록](../evidence/runtime-original-create-v0318-2026-10-05.json)을 함께 읽는다.

## 결과와 범위

`crihook.CompileOriginalCreate`는 **원래 daemon의 최종 `runtime.CreateOpts`**에서 전체
`CreateTaskRequest`와 기존 Python `OriginalLaunch`가 받는 protobuf bytes를 만든다.
고정 containerd v2.2.3 `core/runtime/v2/shim.go:shimTask.Create`와 공식 generated schema를 사용한다.
첫 incoming Task/Create를 승인 원본으로 복사하거나 동결하지 않는다.

신뢰된 설치자의 별도 `OriginalCreatePolicy.Options`와 decoded native 옵션 전체를 대조한다.
BinaryName/root뿐 아니라 NoPivotRoot/NoNewKeyring/IO UID/GID 및 승인된 확장도 같아야 한다.
일반 default runc, 다른 runtime, SystemdCgroup, TTY, checkpoint/restore는 이 GPU profile에서 거절한다.
원래 CreateOpts의 restore flag가 true이면 checkpoint 문자열이 비어 있어도 거절한다.
기존 `NewNative`와 공통 profile 검사를 쓰며 두 경로 모두 BinaryName/root의 NUL을 거절한다.

이 공급부는 프로그램·이미지·allocation을 승인하는 기관이 아니다. 실제 승인 `ServingProgram`/`ImageRootfs`,
원래 bundle/config/mount/CNI/stdio custody, 중앙 현재 권한, 최초 claim/원래 journal은 기존
`handoff_bundle`/first factory/owner/handler 경로에서 검증한다. 새 source/key/bootstrap/lease/회계기는 없다.

## 원래 생성 규칙

| 원래 daemon 입력 | 전체 generated 요청에 보존하는 값 |
| --- | --- |
| original target | ID, Bundle |
| mount activation 뒤 Rootfs | 모든 Mount의 Type/Source/Target/Options 및 순서 |
| original IO | Stdin/Stdout/Stderr/Terminal |
| original Checkpoint | Checkpoint; 이 profile은 비어 있을 때만 허용 |
| TaskOptions | 우선 사용; nil 또는 Value==nil일 때만 RuntimeOptions로 fallback |
| 원래 Options Any | TypeUrl/Value와 원래 protobuf unknown 필드 |

Value가 비어 있지만 **nil이 아닌** TaskOptions는 RuntimeOptions fallback 조건이 아니다.
typeurl.Any가 깨졌거나 panic하면 값 없는 거절로 끝나며 default 실행으로 우회하지 않는다.
원래 Spec/Runtime/SandboxID/Address/Version은 upstream Create protobuf의 필드가 아니다.
Runtime은 전용 `io.containerd.gpu-platform.v1`인지 검사하지만, 이 직렬화만으로 다른 메타데이터의
custody/endpoint/group/CNI가 승인됐다고 해석하지 않는다. ParentCheckpoint도 만들지 않는다.

원래 request의 protobuf size를 options decoding/deep clone 전에 기존 launch 한도32KiB로 제한한다.
모든 중첩 mount/Any를 deep snapshot으로 동결하고 deterministic generated protobuf로 직렬화한다.
`Request()`와 `Wire()`는 항상 사본을 반환한다. 원래 입력·정책·반환 사본의 이후 변경이 원래 snapshot을
바꾸지 못한다. 원래 입력 자체의 concurrent writer 배제는 **기존 creation lease**의 책임이다.

## 기존 경로 연결과 수명

원래 sole creator는 기존 lease 안에서 원래 mount.Manager.Activate가 반환한 **System mounts**와
입출력·runtime options를 이 함수에 공급한다. 활성화 전 mount spec을 최종값인 것처럼 공급하지 않는다.
그 뒤 Wire()를 같은 Python OriginalLaunch에 전달하고, 기존 publisher/installed client/Group/OriginalControl/
first factory/NewNative를 사용한다. 이 함수가 listener를 만들거나 original manager lifetime을 소유하지 않는다.

원래 manager는 member별 같은 hook/control을 계속 보존해야 한다. compiled snapshot을 다시 만들 수 있다는
사실이 native 재시도를 허용하지 않는다. 기존 Group의 같은 one-attempt hook은 성공/오류/응답 유실 뒤에도
바뀌지 않는다. 복구는 기존 signed bootstrap/journal/held shim/listener를 쓰며 이 compiler로 재등록하지 않는다.
Unknown/예약/Credit/slot은 이 코드의 성공·실패·시간 경과로 해제하지 않는다.

Role을 명시적으로 `gpu-application`으로 지정해야 한다. sandbox/pause, CPU application, 누락 role은
GPU 앱 승인 scope에 자동 등록하지 않는다. **별도 sandbox 준비·권한·실행 경로는 아직 미완료**다.
전용 RuntimeClass가 Pod sandbox에도 사용된다는 사실을 무시하고 app만 성공하면 pilot 수용이라고 하지 않는다.

## 검증 수준

새 native 시험은 전체 request 필드/TaskOptions precedence와 nil-vs-empty/별도 정책 전체 대조/잘못된 Any/
default 우회/restore/role/size/NUL/unknown 보존/deep snapshot을 검사한다. 사본32경쟁과 같은 Group의 native32경쟁,
성공·오류 뒤 같은 latch 유지/새 producer snapshot으로 hook 재채택하지 않음을 검사한다.
실제 개수·최종 source/log/JUnit/빌드 hash는 연결된 검증 JSON이 기준이다.

개발용 controlfixture는 이전 수동 빈 request 생성 대신 **제품 compiler**로 원래 fixture CreateOpts의
mount/stdio/options 전체를 공급한다. 기존 Python OriginalLaunch/owner/control 및 실제 local kernel peer/Unix
전달 경로를 회귀한다. fixture creator/원래 mount/양성 정책/OS/BPF/GPU는 합성이며 실제 containerd 생성이 아니다.

native 오프라인 race/vet/mod verify/gofmt와 두 architecture shim ELF build·amd64 version을 검증한다.
Go compiler의 설치 호출자/daemon 준비 port는 library 경계이며 installed shim main에 자동 등록하지 않는다.
shim ELF 빌드는 원래 daemon producer가 pilot에 설치됐다는 증거가 아니다.
Python 제품/시험 bytes·SQL001..062·uv.lock·Go manifests·원본11·동결45·원래 capture/raw를 유지한다.
Python 제품이 바뀌지 않아 이번 새 wheel/console 수용은 재실행하지 않으며 과거 성공을 이번 성공으로 세지 않는다.

## 미완료와 다음 개발·시험

이번 local 요청 공급부가 실제 sole creator 전체 조립이나 실제 GPU 수용을 완료한 것은 아니다.
다음 P1-O3는 **원래 daemon의 mount activation 후 공급 port**에 실제 승인 program/image와 준비 입력을 연결하고,
sandbox/app의 구분된 준비·권한을 조립하며 실제 manager 수명 동안 listener/held handle/원래 custody를 보존하는 것이다.
현재 compiler/late owner/publisher/wire를 다시 만드는 작업을 하지 않는다.

이어 독점 allocation effect/result/Open의 실제 출처와 checksummed offline native bundle/scoped 설치를 수용한다.
실제 GPU 전체 generation/thread/FD/context/DMA 반환·같은 LWS 비영 중앙 정산/다중 노드/진척/ETA/중지/drain,
동일 offline 설치의 P2 공식 API/CLI/worker 여정, P3 장애/upgrade/배포/backup/restore/RPO/RTO와 고정 전체 실행 RC가 남는다.
실제 작업 전 exact 환경/권한/host·runtime 영향/자격 목적지/restart/rollback을 기존 승인과 대조한다.
이미 승인된 동일 범위는 다시 묻지 않으며, 이번에는 pilot/host runtime/Secret/GPU/managed DB 변경이 없다.
