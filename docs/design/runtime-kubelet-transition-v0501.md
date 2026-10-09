# v0.501 — 원래 pidfd 종료 요청과 단일 route 운영 원복

기준 `3da2abb` / v0.500 / schema062다. 완료 source CAS/설치를 반복하지 않았다.
[구현](../../packages/agent/src/gpu_platform_agent/runtime_kubelet_transition.py),
[시험](../../tests/test_runtime_kubelet_transition.py),
[검증](../evidence/runtime-kubelet-transition-v0501-2026-10-09.json), [상태](status.md).
이번은 로컬 구현/실패·경쟁·프로세스 종료 시험과 실제 read-only 버전 확인이다. 실제 노드 전환은 아니다.

## 감독 동작을 추정하지 않은 근거

두 원래 RO helper에서 고정 `/usr/local/bin/rke2 --version` exit0·reported `v1.35.5+rke2r2`/commit을 확인했다.
이는 보고된 버전이며 실행 binary의 소스 provenance/서명 검증이나 실제 재시작 수용은 아니다.
해당 [공식 commit의 Kubelet 구현](https://github.com/rancher/rke2/blob/a779b949d9a7987fc51e7c71c146db4160d0e3bf/pkg/executor/staticpod/staticpod.go#L145)은
별도 goroutine에서 kubelet subprocess를 실행하고 종료 뒤 5초 간격의 감독 loop를 유지한다.
[Linux exec 설정](https://github.com/rancher/rke2/blob/a779b949d9a7987fc51e7c71c146db4160d0e3bf/pkg/executor/staticpod/command_linux.go)은 parent death signal을 설정한다.
따라서 전체 RKE2/containerd 재시작을 구현하지 않는다. 실제 새 kubelet·endpoint·Ready·packet 검증은 여전히 필요하다.
공식 원문3의 응답 SHA와 보존 bytes를 대조했다. 기존 native 빌드 입력에 이 원문을 추가하지 않았다.

## 공식 운영 계약과 구현

`python -m gpu_platform_agent.runtime_kubelet_transition`은 실제 UID/GID0·고정 host/leaf만 허용한다.
기존 route plan/body/pin과 같은 private operation directory의 O_EXCL/fsync 기록·nofollow·canonical digest를 재사용한다.
별도 journal/provider/observer/source/key/회계/SQL·lock·capsule profile은 만들지 않았다.
새 기록은 host 파일/종료 요청의 coordination metadata이며 source·실행·정산 권위가 아니다.

| 명령 | 효과와 확인 | 허용하지 않는 추론 |
| --- | --- | --- |
| activate | 기존 concrete bootstrap의 current subject/access/node UID/boot/Ready·같은 baseline endpoint2회·원래 열린 kernel pidfd → 공식 publish → 현재 권한 재검사 → durable intent → SIGTERM1회 | 종료 요청 ≠ 실제 재기동/whole route/GPU |
| observe | 여전히 보유한 원래 pidfd/pin을 poll·원래 exit 관측 기록·live일 때 exact kernel identity 확인 | timeout/파일/숫자 PID로 종료·재실행 추정0 |
| restore | 원래 inode/bytes retire·보존 → 명시 새 current kernel incarnation/원래 exe·view·boot와 unchanged defaults 대조 → 별도 durable intent/SIGTERM1회 | 파일 철회 ≠ node Ready/운영 수용 |
| check | 별도 fresh kernel incarnation·현재 bootstrap·실제 configz endpoint2회/Ready·현재 원래 leaf/defaults 재검사 | metadata observation ≠ native/full packet/물리 반환/lease |

원래 borrowed FD를 인수/닫거나 PID/name/ancestor를 검색하지 않는다. RKE2/systemd unit signal·PID1·자기 PID 종료0이다.
전환 실패 후 최소 root-owned restore는 DB·creator·새 admission·node Ready를 요구하지 않는다.
원래 파일을 먼저 철회하되 defaults가 달라지면 재로드 signal을 거절한다. foreign leaf/inode를 삭제하거나 덮어쓰지 않는다.
publish 전 실패면 종료 요청0이다. cooperative operation/target flock로 동시 운영과 파일 작업을 직렬화한다.
non-cooperating privileged writer까지 원자 검증으로 보장하지 않는다.

signal intent 뒤 살아 있는 원래 프로세스는 모호한 결과다. 응답 유실/실제 controller 종료 후 **다시 signal하지 않는다**.
원래 held FD의 exit를 관측할 수 있지만 새 프로세스를 자동 발견/인수하거나 같은 operation에 다른 pidfd를 대입하지 않는다.
필요한 추가 운영 판단은 현재 operator에게 남기며 새 operation으로 불확실성을 덮지 않는다.
Ready/endpoint check는 매번 실제 외부 조회를 수행하며 성공 receipt/lease를 저장하지 않는다.
현재 부모 PID metadata 일치는 supervisor incarnation 증명이 아니다. supervisor_restart/native_whole_route/GPU/accounting 권한은 false다.

이 경로는 native/Owned를 정리하거나 in-flight custody를 닫지 않는다. 기존 joint recovery/drain/Unknown 경로는 유지한다.
restore 후 전체 운영 수용에는 실제 원래 primary의 비소유 packet·기존 Pod·scope/native 상태 검증이 필요하다.
404/Pod/exit/Ready/합성 HTTP·ACK로 GPU 반환·fence·Unknown 예약/Credit/slot 해제0이다.

## 실제 시험과 보존

관련9파일 **387 수집/실행/통과**·신규35 포함·JUnit135.673초·fail/error/skip0·경고2다.
최초 집중26 통과 후 9개를 추가했고 최초26을 최종387에 합산하지 않았다.
실제 local `/tmp` 파일·원래 child pidfd/SIGTERM·controller os._exit79/80·16동시 운영·유실/late 권한 회수·foreign/FD/defaults 변경·CLI closed shape 거절이다.
root/HTTPS 권한·Ready·configz/외부 실행 source는 명시 TEST다. 실제 kubelet/RKE2/native GPU 수용으로 올리지 않는다.
전체525파일 **14,335 수집만**·전수 실행0·DB 시험/접속0·fixture parent empty·보존35DB0이다.

첫 private 결과 검토는 서로 다른 collection의 정확 nodeID 비교를 요구해 실패했다.
기존 UUID/인증서 parameter ID가 collection마다 달라지는 것을 확인했다. 원래 driver/실패 기록을 보존하고 새 읽기 검토에서
원래1439파일 SHA와 test function별 case 수·새35만의 추가를 대조했다. pytest/제품 실패·guard 완화·재실행0이다.

실제 GET/configz와 RO version exec2만 수행했다. 제품4 원래 UID/spec/Ready1·node/boot/helper·기존 endpoint·RuntimeClass 부재 유지다.
host/서비스/권한/Pod/source/epoch/DB/GPU 변경0이다. 새 모듈은 아직 v499 설치물에 없으며 실제 공급/시작으로 표시하지 않는다.
원래 source1439/native70·SQL001..062/uv.lock63·원본11/frozen45·서명 이력·직전 private151 SHA를 보존했다. 신규 module/test2·현재 source1441이다.
private `/tmp/gp501.TFAbnwcf` 부모700/기록600·비밀 출력/커밋0이다.

## 다음 필수 개발·시험과 미완료 조건

1. **P1-O3:** 전환 뒤 fresh original kubelet/connected primary FD를 같은 승인 creator의 기존 v4 최초 whole 시작에 연결한다.
   실제 조합이 안정된 뒤 기존 official whole 공급/source binding을 한 묶음으로 갱신한다. 중간 helper마다 공급/CAS를 반복하지 않는다.
   기존 SYS/mount/RBAC 승인 재질문0·새 kubelet.conf.d RW/추가 SETPCAP/NET_ADMIN/NET_RAW/한 node 재기동·공유 Pod30/42 영향은 아직 적용하지 않았다.
   실제 적용 전 변경 범위/backup/rollback 대조·한 node씩 공백/pass-through/실패 운영 원복·원래 defaults/containerd/NVIDIA/DB/PVC/pilot 보존이다.
2. RuntimeClass/full packet/양 arch CNI·NP→지원 GPU/독립 raw/archive/headACK/재전송/current/철회·물리 반환→same-user LWS의
   비영 기존 usage/release·원장·Credit/claim·지원 멀티노드→같은 P2 공식 사용자/권한/복구→P3/RC·최종 전체 회귀다.

첫 배포판은 미완료·선택 기능/목표 축소/Unknown 강제 해제/근거 없는 완료율·날짜 없음이다.
