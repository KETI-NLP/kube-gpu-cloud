# v0.468 — 원래 공동 Owned 복구의 공식 운영 명령

후속 계약: [부분 생성 실패 정리](partial-original-owned-cleanup.md)·[633건 검증](../evidence/partial-original-owned-cleanup-2026-10-29.json). `--cleanup-owned`만 원래 S1에서 CPU만/closed GPU만/공동 scope를 유도한다. 새 선택 입력은 없고 손상된 기존 참조는 거절하며 현재 승인 actor·권한/lease·원래 journal·Unknown을 유지한다. inspect/check/CRI/serve의 완전 참조 요구는 그대로다. 아래는 당시 v0.468 이력이며 최신 [status](status.md)를 우선한다.

기준 `d1e3affa925dbc89f7ea003ca35fdeb868f762c6`/schema062.
기존 pilot 보존·독립 설치457·P1→동일 설치 P2→P3 기준을 유지한다.
이번은 로컬 운영 진입점 구현이며 actual image/node455에 재배포하지 않았다.
[현재 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md),
[검증](../evidence/runtime-host-owned-command-v0468-2026-10-09.json).

## 운영 계약

기존 공식 `python -m gpu_platform_agent.runtime_gpu_host_runtime`에
`--inspect-owned PRIVATE_RECOVERY`, `--check-owned PRIVATE_RECOVERY`,
`--cleanup-owned PRIVATE_RECOVERY` 세 명령을 연결한다. 기존 startup/serve 분기와
fixture-only boundary CLI는 변경하지 않는다. 새 daemon/source/creator/admission,
provider/store/key/journal/SQL/회계는 없다. 기존 공동 복구기와 signed CPU/GPU native
handler·중앙 현재 Owned permission reader·usage/release/원장/Credit 경로를 재사용한다.

운영 입력은 실제 승인된 원래 actor와 원래 startup 선언, 기대 S1 snapshot 해시,
원래 중앙 permission origin/kind·개별 token/CA 파일 경로를 담는 private JSON이다.
`profile`은 `gpu-platform-original-host-owned-command/v1`이며 허용 필드는 다음과 같다.

```text
profile
startup                 기존 원래 _startup_inputs 선언 그대로
actor                   사전 승인된 현재 ShimIdentity 전체 레코드
expected_snapshot_sha256
permissions             origin, kind, token_file, ca_file, ca_sha256, connect_address
```

중복 JSON key/추가 필드·잘못된 profile·상대 경로·symlink/hardlink·public writable
입력은 거절한다. 입력은 최대2MiB, token은 private 최대16KiB, CA는 고정 SHA/최대1MiB다.
HTTPS는 CA 해시를 필수로 하고 기존 literal connect-address/TLS/redirect 거절을 재사용한다.
평문은 기존 loopback 계약만 가능하며 CA/connect-address를 허용하지 않는다.
원래 CPU 및 모든 GPU signed bootstrap의 permission origin/kind와 선언을 먼저 대조한다.
다른 출처이면 token을 읽거나 중앙 요청을 보내지 않는다. 새로운 출처에 기존 자격을 전달하지 않는다.

`inspect`는 같은 원래 S1을 read-only로 열고 signed CPU/closed GPU inventory를 검토한다.
snapshot/reference/inventory 해시와 member 수만 whitelist로 출력하며 원문·키·token·경로를
출력하지 않는다. 승인 actor가 현재 존재하거나 token이 준비돼 있다는 검증은 하지 않는다.
현재 Owned/실행/정리/물리 반환/정산 권위는 모두 false다. inspect snapshot을 확인한 후
기대 해시를 별도 운영 선언에 지정한다. 명령이 입력을 수정하거나 현재 해시를 자동 채택하지 않는다.

`check`와 `cleanup`은 먼저 PID가 자기 자신인 명시 승인 actor를 kernel identity/pidfd로 고정한다.
S1/원래 native·credential I/O 이전 검사다. 기존 생성 actor를 새로운 actor로 자동 치환하지 않는다.
원래 S1 snapshot CAS·signed 참조·원래 plan/binding/group/generation/rank/Pod/boot와
closed GPU graph를 검토하고 기존 공동 Owned session으로 들어간다.
원래 root boundary가 signed PIN profile이면 그 journal의 정확한 directory/pin/leaf만 사용한다.
검색/다른 pin 채택/새 BPF 설치·mount는 없다. constructor 검사를 현재 BPF/fence 권위로 해석하지 않는다.
legacy profile을 PIN으로 변환하지 않는다. 기존 driver가 원래 signed link 복구/current를 검증한다.

입력/token/CA의 FD identity와 원문 SHA 및 actor pidfd/kernel birth를 명령 동안 고정한다.
기존 중앙/native checked clock의 deny-only guard에서 교체/철회/exec를 재검사한다.
guard는 새 긍정 permission provider가 아니며 기존 현재 permission/ownership/installed
native 검사와 각 효과 전후 공동 Owned 검사 모두 그대로 실행한다. 중앙 확인을 분산 락이나
원자 물리 실행으로 주장하지 않는다. 정리 뒤에도 원래 S1 snapshot은 바뀌지 않아야 한다.

`check`는 원래 session/current만 확인하고 앱 정리 효과를 발행하지 않는다.
`cleanup`은 기존 GPU 앱 prerequisites 뒤 CPU timer/helper→kill/delete→anchor 순서를 사용한다.
각 원래 signed journal/lease/intent/result가 효과와 멱등성을 소유한다. flocks 부분 취득 실패는
해제되며 기존 경쟁 owner나 빌린 S1을 닫지 않는다. context 종료 자체는 native cleanup이 아니다.
Known receipt/출력 유실 재시작은 효과를 재발행하지 않는다. Unknown stop/Create는 보존한다.

종료0은 해당 명령 계약의 성공, 종료1은 경로/자격/예외 원문 없는
`RuntimeHostOwnedCommandRejected`, 종료2는 기록된 정리 결과 중 unresolved/Unknown이 남은 경우다.
종료2에 자동 retry/timeout/SQL 정리는 없다. 성공 출력도 parent-stop/root-detach/physical-return/
settlement/execution-enabled는 false다. GPU 물리 반환·예약/Credit/call-slot 해제는 원래 중앙
release/정산 경로의 별도 실제 증거가 있어야 한다. Pod/404/관측 누락은 그 증거가 아니다.

이 명령은 원래 root/host namespace와 설치된 native access 및 **현재 명시 승인 actor** 안에서
실행해야 한다. 임의 개발 호스트 셸에서 입력의 PID/hash를 즉석 재작성해 실행하지 않는다.
자동 host namespace 진입·상속 launcher·kubelet ingress/CRI 응답 변환은 이번 구현 범위가 아니다.
원래 CPU 참조가 없는 과거 설치/source437/Unknown의 소급 인수 경로도 없다.

## 로컬 시험과 실제 수용의 구분

신규 시험은 실제 원래 두 signed CPU/GPU bootstrap·S1 SQLite/hash chain·flocks·무해 ELF를
사용하고 root/OS/BPF/native/현재 중앙 권한 양성은 명시 TEST port다. CPU OS adapter도
명시 TEST로 고정한다. 잘못된 actor/origin/kind/snapshot·입력 보존 조건·권한/ownership 철회·
I/O 중 입력/token/actor 교체·경쟁 owner·출력 유실/재시작·Unknown exit2·원래 PIN constructor를
검증한다. PIN constructor 시험은 실제 BPF pin/current 검증이 아니라 명시 emulation이다.
이번 관련 시험은 PostgreSQL/API/UoW fixture를 사용하지 않으며 보존35DB는 접촉하지 않는다.

초기 stderr 수집 fixture는 `os.write`를 받지 못해 capfd로 보정했다. 추가 actor 시험의 누락된
TEST import가 일반 오류 거절로 통과한 것을 Ruff 검토에서 발견했다. import를 보정하고 실제
actor 변경 발생/다른 identity를 확인하는 assertion을 추가했다. 보정 전 extra3 및 중단된
회귀1pass는 수용 근거가 아니다. 원문을 보존하고 최종 통과 수에는 합산하지 않는다.

최종 관련5파일162 수집/실행/통과·신규23 포함·단일 실행·539.95초·fail/error/skip0이다.
공식 명령23·공동 Owned23·host runtime22·startup30·bootstrap64다.
별도 corrected20pass·보강 actor1pass/22deselect는 중복 합산하지 않는다.
전체492파일13,280 수집만/전수 실행0·installed product 수용0이다.
Ruff/format3/mypy2/고정 CRI descriptor·설계/OpenAPI/diff 검사를 실시했다.
SQL/lock63·원본11/frozen45/native64/history·직전 private21을 hash audit로 보존 확인했다.
이번 actual DB/cluster/host install/GPU/source/real credential 변경·접촉0이며 전용 PG parent는 empty다.

## 다음 필수 개발·시험

1. P1-O3 원래 복구를 CRI 오류 경계와 연결·사전 Pod/member actual wire·상속 launcher/caps/NNP·
   유실/경쟁/재시작을 시험한다. 이 운영 명령을 whole-CRI/kubelet 재시작 수용으로 표시하지 않는다.
2. 현재 primary와 effective scoped handler·두 architecture artifact·CNI/NP를 원래 UID/boot/권한/TTL로
   대조하고 영향/롤백을 한정한다. 부분15-method server의 primary 설치/전역 RKE2/kubelet/containerd
   전환은 이번에 하지 않았다. NET_ADMIN/NET_RAW 추가 질문 미답변·적용0·동일 기존 승인 재질문 없음이다.
3. 같은 독립 신규 설치의 actual GPU/source raw/head-ACK/current·철회/반환→같은 LWS 비영 기존 중앙
   정산/claim·멀티노드→same P2 완전 offline/API·CLI·worker 사용자/실패/복구→P3 운영/RPO/RTO/RC·전체 회귀다.

기존 pilot/Unknown/source/S1/PVC·SQL001..062/uv.lock/원본11/frozen45/native64/history 보존이다.
첫 배포판은 미완료이며 선택 기능/완료한 설치 반복·목표 축소·근거 없는 날짜 확정은 하지 않는다.
