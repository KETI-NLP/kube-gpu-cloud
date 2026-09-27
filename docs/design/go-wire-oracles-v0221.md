# v0.221 offline Go wire oracle 재수용

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/go-wire-oracles-v0221-2026-09-28.json),
[v0.219 전체 회귀](local-full-regression-v0219.md)를 함께 본다.

## 목적과 입력

v0.200에서는 개발 host PATH에 `go`가 없어 CI의 checkpoint/NRI 독립 oracle 재빌드를 미실행으로 남겼다. 현재
저장소의 private `.local` 검증 자료에는 공식 Go1.25.0 linux/amd64 toolchain과 두 oracle의 고정 module cache가
보존돼 있었다. 새 다운로드나 system Go 설치 없이 현재 `scripts/checkpoint_oracle`, `scripts/nri_oracle`의
`go.mod`/`go.sum`과 CI 명령을 다시 실행했다.

모든 빌드는 `GOTOOLCHAIN=local`, `GOPROXY=off`, `-mod=readonly`와 새 `/tmp` build cache를 사용했다. checkpoint는
보존 v0.45 module cache, NRI는 v0.49 module cache만 읽었다. 제품 Python runtime, 배포 artifact, `uv.lock`, Go source나
module lock은 변경하지 않았다.

## 실행과 실패 분리

첫 병렬 시도는 oracle 하위 cwd에서 상대 toolchain 경로를 잘못 사용해 두 build가 exit127로 시작 전에 끝났다. 절대
toolchain 경로로 바꾼 다음 시도는 default module cache `/home/san/go`가 sandbox read-only라 시작 전에 실패했다. 이는
소스·wire·제품 실패가 아니며 성공 결과에 포함하지 않는다.

oracle별 보존 module cache를 명시한 최종 build는 둘 다 성공했다. Python↔Go 검증 결과는 다음과 같다.

- checkpoint: upstream Kubernetes Go checkpoint vector **32/32 일치**
- NRI 최초: 제한 sandbox의 Unix socket `connect()`가 `EPERM`으로 시작 전에 실패
- NRI socket 허용 재실행: callbacks10, projection records9, mutation responses0, NRI0.11.0/ttrpc1.2.7,
  chain verified, sensitive fields excluded, live connections0으로 통과

별도 새 build cache에서 두 oracle을 다시 완전 offline 빌드했고 첫 성공 바이너리와 각각 `cmp` byte-identical이었다.
checkpoint binary SHA는 `9d3204d8…234a`, NRI는 `6ffee115…89d`다. 모든 `/tmp` binary/cache는 검증 뒤 삭제해
잔존0을 확인했다.

## 해석과 경계

이 결과는 현재 Python codec/검증기가 고정 upstream Go 구현과 synthetic vector 및 local Unix socket wire에서
상호운용한다는 P3-RC 로컬 근거다. 실제 kubelet checkpoint, live NRI socket/source identity, allocation/fence,
GPU 물리 반환, central settlement 또는 원격 CI 성공을 뜻하지 않는다. 실제 cluster/host/managed DB/GPU/회계 변경은
0이며 H200도 필요하지 않다.

다음 필수 gate는 v0.220의 credential 회전 확인과 exact Secret delivery/containerd import 승인 후 actual
import/verify/smoke/cleanup을 수행하고, 새 user LWS/source의 raw/head/ACK/replay를 기존 중앙 settlement에 연결하는
것이다. 이어 현재 GPU P1-V2와 실제 pilot host/managed DB의 P2/P3 수용·원격 CI가 남는다.
