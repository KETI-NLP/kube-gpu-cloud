# v0.424 — 원래 GPU shim 수신 OCI의 hash 확정

기준 `4bf267fad7345caec84fba402bff42b19243835a`/schema062.
[현재 상태](status.md)/[남은 필수 티켓](../handoff/sol-development/04-remaining-work.md).
[검증](../evidence/runtime-gpu-host-oci-v0424-2026-10-08.json).

## 공식 기동 공급에서 찾은 선행 입력의 순환 의존

기존 운영 assembly는 CID와 OCI가 생기기 전에 handoff map을 고정한다. 그러나 handoff_bundle은
최종 incoming raw의 expected_spec_sha256를 필수로 요구했다. 테스트는 fixture가 미리 작성한
OCI hash를 공급했으며, 그 방법을 actual original shim의 공식 기동 설정으로 사용할 수 없다.

managed GPU의 정확한 원래 OriginalGPUPlanCreationLease/OriginalGPUCreationLease일 때만
expected_spec_sha256를 생략/None으로 선언할 수 있다. legacy/unmanaged·일반 callback lease에서는
여전히 사전 expected hash가 필요하며, 명시한 hash가 잘못되면 관측 hash로 fallback하지 않는다.
gpu_managed도 exact bool이어야 한다. 이는 file integrity 확정 시점의 분리이지 권한 조건의 완화가 아니다.

## 같은 원문 descriptor에서 확정하고 기존 의미적 검사를 유지

original target은 spec=ZERO·같은 runtime class/creation lease·이미 승인된 program/image/mapping/mount/netns를 요구한다.
동일 원래 directory pin·O_NOFOLLOW descriptor에서 bounds/owner/nlink/mode/identity를 확인하고 raw를 읽는다.
그 raw hash를 최종 target에 묶는다. 명시 expected hash는 여전히 exact 비교한다.

hash를 관측했다고 OCI를 승인하지 않는다. 기존 GPUSpec/program/image·allocation intent·GPU mapping/
권한·readonly root·mount/netns·장치·deadline/cgroup/seccomp·현재 Kube 저장소/환경 검사를 그대로 수행한다.
descriptor/name/identity의 I/O 전후 대조·같은 내용의 0600 hardening/fsync·최종 current 재검사도 유지한다.
원문을 다시 작성하거나 mount/netns를 OCI에서 자동 승인·추정하지 않는다.

기존 typed pre-CID plan은 원래 active admission RPC 안에서 validated InitialBundle에 최종 hash를 bind한다.
이후 v0.423의 동일 source/session head와 기존 first claim/journal/signed bootstrap 경로가 그대로 소비한다.
hash 관측/첫 custody는 actual allocation/fence/physical return 또는 usage/Credit 정산 권위가 아니다.
경쟁·file 교체·semantic 거절·claim 응답 유실 시 원래 시도/bytes/reader를 보존하며 source/키/대체 journal/회계기는 없다.

## 검증 수준과 남은 입력

로컬 원문/ELF/이미지/SQLite/JSON wire·원래 Go store/enrollment·typed plan을 시험한다.
root/PID1/중앙/OS/GPU 양성은 명시 TEST 포트이고 TEST rootfs 이동은 actual System mount가 아니다.
예비 실패·고정 소스·양쪽 실제 통과/수집 수·offline prefix·정적/보존/문서 검증은 위 증거와 최신 status에 기록한다.

고정 source1,296·관련11파일 source341/341(357.121초)·새7제품31의존성 prefix341/341(347.365초),
신규21 양쪽 통과·341 raw 사례 ID 동일·원래4 Popen씩 terminal/JUnit·실패/오류/skip0이다.
제품 module374는 새 prefix·TEST dependency-site/peer repo import는 남으며 all-child wheel-only 여정은 아니다.
628payload·Ruff/format1,132/mypy552·보호63/11/45/native62/history·직전 private73 참조 항목 대조가 통과했다.
전체444파일11,224는 수집만·전체 회귀 실행/통과0이다. 예비20통과·plan4회 각1실패·교정1통과는 별도 보존한다.
pre-mount TEST 입력의 program/image 공급과 원래 active RPC 계약을 수정했으며 초기 masked 오류로 단일 원인을 확정하지 않는다.

이번 연결은 공식 기동 입력 중 사전 OCI hash 요구를 제거한 구현이다. GPU startup CLI 자체를 완결한 것은 아니다.
다음 P1-O3는 원래 source/admission/S1·signed first/restore custody와 독립 승인된 mount/netns/mapping을
닫힌 운영 설정/같은 service 기동에 공급하는 경로다. raw OCI의 mount/network 경로만으로 승인을 대신하지 않는다.
canonical CNI의 capability 범위는 기존 승인과 대조하며, same host 조합을 반복 승인 요청하지 않는다.
live7→legacy8 Known·gate만 채우는 객체·새 source/key/journal/tenant/project/SQL 우회는 하지 않는다.

이어 actual GPU/daemon·whole-owner 소실/전체 반환/기존 중앙 적격 비영 정산/지원 멀티노드 → same P2→P3/RC·최종 전체 회귀다.
이번 actual 접촉/rollout/Unknown 해제는 없으며 첫 배포판은 미완료다. v419 최초 pre-builder 거절의 원인은 여전히 미확정이다.
