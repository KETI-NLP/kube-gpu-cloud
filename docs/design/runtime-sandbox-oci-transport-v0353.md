# v0.353 — 원래 생성 전 OCI의 인증된 전달

2026-10-06 KST, 기준 `31e66b6`, DB schema062.
실제 pilot의 마지막 수용 image는 v0.350/payload235b910이며 이번 변경은 미배포다.
[v0.352 생성 계약](runtime-sandbox-original-oci-v0352.md)을 기존 enrollment에 연결한다.
[최신 상태](status.md)/[검증](../evidence/runtime-sandbox-oci-transport-v0353-2026-10-06.json)을 함께 본다.

## 계약과 구현

기존 Pod UID enrollment record와 listener/creator/daemon의 kernel incarnation·ELF·namespace·
SO_PEERPIDFD·현재 record pin을 재사용한다. 새 listener/Secret/source/key/authority journal/회계기는 없다.
`original-oci`는 CPU `OriginalSandboxSourcePlan`에만 허용하고, 정확한 namespace/Pod UID/CID를
대조한 뒤 설치자가 명시한 `SandboxOCIApproval`을 호출한다. GPU plan·미설정 CPU·외부 peer·
incoming OCI·accepted receipt 이후 요청은 거절한다. 기존 `enroll` wire/record는 그대로 유지한다.

`OriginalSandboxService`는 launch의 **명시 original-cid-v1 정책**만 동일 source plan의 producer로
연결한다. legacy SHA/receipt-v1 실행에는 이를 자동 적용하지 않는다. producer와 member/policy/PID를
고정하며 renderer의 기존 중앙 current/creator lease를 전후 검사한다. 원래 store 생성 전 첫 CID를
현재 plan에 소비한 뒤 renderer I/O를 수행한다. 최초 생성 실패는 다른 CID/새 renderer로 재생성하지
않는다. 응답 유실·metadata worker 재시작은 같은 retained plan/CID/bytes와 재검사한 현재성으로만
재전송할 수 있다. store 삽입/Task.Create/native 효과를 재실행하는 API가 아니다.

원래 OCI는 기존 64KiB packet 안의 canonical base64로 전달한다. raw 상한은 32KiB로 제한하고 새
대용량 채널을 열지 않는다. request hash·member hash·CID·spec hash와 닫힌 reply shape를 검증한다.
Go `FetchOriginalSandboxSpec`은 기존 pinned enrollment connection을 열고 현재성을 포함한 교환 후,
v0.352의 표준 `NewContainerOpts`를 반환한다. 실제 원래 creator가 발급한 CID·원래 Pod UID·독립
member hash·native policy를 인자로 공급해야 하며, 응답에서 그 설치 기준을 채택하지 않는다.
단절/비정상 reply는 default OCI/runc·다른 source·runtime fallback으로 바꾸지 않는다.

후속 store receipt enrollment는 이 plan이 먼저 공급한 **동일 CID**만 수용한다. receipt의 기존 현재
중앙/Pod/runtime/불변 graph 검사는 그대로다. 최종 target/OS plan/journal의 receipt·OCI·정책 결합과
현재 native·독립 OS 권한 검사는 계속 필수다. ACK·JSON/hash·원문 전달은 allocation/fence/물리 반환
또는 Unknown/Credit/slot 해제 권위가 아니다. 원래 OCI/이미지의 env를 로그·검증 JSON에 출력하지 않는다.

## 검증 범위

새 Go TEST driver는 실제 pinned connection과 표준 store option을 호출하지만 container store 객체는
TEST다. 실제 Go/Python socket·kernel peer·record의 수명·canonical bytes/SHA·응답 유실·같은 metadata
worker 재시작·32 경쟁·외부 CID/Pod/member·stale/late/current·미설정/외부 peer·실패 소비를 검증한다.
기존 CPU/GPU enrollment·source/drain·installer/launch/provision·kernel/current 회귀를 함께 실행한다.
native 전체 race 시험은 원래 Go manifests를 변경하지 않고 별도 producer manifest로 offline 실행한다.

초기 producer 수집106의 신규12는 TEST fixture target의 잘못된 호출 인자로 setup 오류였고, 기존94는
통과했다. 그 원래 pytest 및 native 시험이 종료된 뒤 Python TEST의 fixture 호출과 외부 peer 거절의
닫힘/reset 관측만 보정했다. 최초 native 상위74 통과와 초기 setup 오류 원문은 보존하되 최종 관련
합계에 중복 포함하지 않는다.

최종 소스7은 원래106/87/124/98 시험 동안 고정했다. 관련14파일은 415 수집/415 실행/415 통과이며
신규12를 한 번만 포함한다. native 전체 offline race는 상위74 실행/74 통과(하위 포함425 통과)로
별도 집계한다. 전체 Python378파일의 9,383건은 수집만 했고 전체 RC는 미실행이다. Ruff/format4·
mypy3·fresh offline7wheel/31dependency/27console·wheel-only579payload·보호63/11/45/기존 native47/
역사 원문을 확인했다. 같은 fixture host의 이번 pytest·새 /tmp PG·TEST driver 잔여0이고 무관한
pytest 관측1/변경0이다. 실제 source/native/OS/GPU 양성 권한과 전체 manager 복구 수용은 아니다.

## 영향과 다음 필수 작업

이번 실제 cluster/host/node/helper/RBAC/Secret/PVC/managed DB/GPU 변경은 없다. SQL001..062/
uv.lock·원본11·동결45·역사 서명 원문을 보존한다. 로컬 DB는 새 /tmp fixture만 사용하며 보존35DB를
시작하거나 migrate하지 않는다. 실제 Pod store/CRI/runtime·Root/native/OS/GPU 수용은 이 시험으로
증명되지 않는다. 기존 승인의 같은 scope는 반복해서 묻지 않는다.

다음 P1-O3은 **고정 containerd CRI producer의 실제 호출 지점**과 설치 입력 공급을 연결하는 것이다.
현재 upstream `podsandbox/sandbox_run.go`는 `WithSpec` 후 `NewContainer`를 호출하며, 기존 공식
daemon overlay는 TaskManager만 연결한다. 새 transport를 그 upstream 호출에 설치한 것으로 표시하지
않는다. 별도 고정 build overlay/실패·설치 입력 시험과 실제 전용 sole-creator 설치에서 full CPU/native·
절대 OS deadline·단절/전체 manager crash/Root 복원·철회/경쟁/부하를 수용해야 한다. host/runtime 영향을
현재 승인된 격리 pilot 대상과 구체적으로 대조하고 기존 shared runtime의 변경·일반 사용자 우회를 막는다.

이후 실제 GPU allocation/fence/Open·같은 사용자 LWS의 비영 중앙 usage/release 정산·멀티노드 결과/
진척·ETA·중지/drain → 같은 offline P2 공식 API/CLI/worker 여정 → P3 실제 장애/복구/RPO/RTO와
고정 전체 RC다. 첫 팀 사용 배포판은 아직 미완료다.
