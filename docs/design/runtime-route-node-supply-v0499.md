# v0.499 — 단일 route 파일 CLI의 실제 양 node offline 공급

기준 `c84243e` / v0.498 / schema062다.
[단일 파일 계약](runtime-kubelet-route-v0498.md)을 기존 whole builder·wheel·v6 capsule·installer로 공급했다.
[검증](../evidence/runtime-route-node-supply-v0499-2026-10-09.json), [상태](status.md).
새 설치 프로필/회계기/제품 코드 변경을 추가하지 않았다. 완료 identity/named worker와 옛 공급 시험을 반복한 것이 아니라,
새 module이 추가되어 실제 installed manifest와 개발 payload가 달라진 필수 공급 차이를 수용했다.

## 실제 공급·설치 결과

현재 두 node UID/boot/helper와 cluster/owner·격리 system namespace UID·제품4 UID/spec/Ready1을 확인했다.
기존 승인된 hostPID·Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root·RW exact platform-parent만 사용했다.
추가 SETPCAP/NET_ADMIN/NET_RAW·hostNetwork·privileged·SA token·GPU request는 0이다.
256Mi emptyDir·cached toolkit Never pull·전용 label deny-all 정책은 기존 범위이며 실제 NP packet 격리 수용은 아니다.

current full payload684와 native 입력38을 묶어 AMD64/ARM64 ELF6·wheel7을 offline 재빌드했다.
각 arch dependency wheel31·변경 없는 lock export·원래 pause image를 검증했다.
현재 전체 Python payload를 이미 검증하는 기존 경로를 재사용했으며 새로운 capsule profile/version 조건을 만들지 않았다.
두 실제 노드의 새 immutable prefix에 원래 official installer를 **각 한 번** 실행했다:

```text
/var/lib/gpu-platform/runtime-pilot-76bcb2e42d3cebc65bad99a238132b06
```

actual fresh installed Python에서 CLI27·payload684·artifact46의 hash/mode/owner,
native version/config dump exit0·원래 FD 없는 frontend의 무출력 exit2 거절을 확인했다.
새 route module의 고정 host/leaf/profile과 `python -I -B -m gpu_platform_agent.runtime_kubelet_route --help` exit0을 확인했다.
실제99 leaf는 두 노드 모두 없다. publish/retire·kubelet signal·daemon/source 실행은 하지 않았다.
모듈의 import/help는 current node permission, original FD 또는 GPU allocation/fence 권위가 아니다.

known UID Pod2/정책2 정리 뒤 원래 RO helper에서 같은 full readback을 재확인했다.
새 prefix2와 빈 stage leaf2는 보존했다. AMD 기존 capsule8/파일364/source63·ARM capsule4/파일183,
원래 mount/pin/partial/parent inventory를 유지했다. source63에는 v491의 새 epoch 원문28도 포함된다.
정리된 임시 emptyDir의 설치 tar/installer 원문은 local private capsule/원래 저장소에 보존되어 있다.
최종 system Pod0·제품4 원래 UID/spec/Ready1·원래 node/boot/helper와 기존 kubelet endpoint 유지다.
404/Pod 정리/도움말/manifest를 GPU 반환·Unknown/Credit/slot 해제 근거로 쓰지 않는다.

## 시험과 실패 기록

관련18파일 **857 수집/실행/통과**, 신규 pytest0·fail/error/skip0·경고2다.
v498의 route41은 이 857에 포함되며 별도 가산하지 않는다.
새 `/tmp` PostgreSQL·Linux 파일/process/Unix/FD와 TEST 외부 source/native ports를 구분한다.
PG 종료·fixture parent empty·actual 클러스터 DB 접속0·보존35DB0이다.
전체524파일 **14,300 수집만**, 전수 실행0·installed node pytest0·Go race0·actual GPU/정산0이다.

최초 build는 sandbox의 기본 Go cache가 read-only라 terminal1이었다.
그 원문/partial overlay/lock을 보존하고 새 output의 private GOCACHE·기존 offline GOMODCACHE로 빌드했다.
최초 실제 readback은 private driver의 옛 payload683 기대값 때문에 두 노드에서 거절됐다.
install terminal0/실제 payload684는 이미 확인됐으며, 원래 driver/실패 로그를 보존하고
새 read-only driver에서 기대값만684로 교정했다. installer/host mutation 재진입0·제품 guard 완화0이다.

제품/scripts/tests1439/native70·SQL001..062/uv.lock63·원본11/frozen45·역사적 서명·직전 private48 SHA 보존이다.
원문/드라이버/intent/terminal/JUnit/pins는 private `/tmp/gp499.i1lCd5OQ`(부모700/기록600)에 보존한다.
비밀 자격 출력/커밋0·API/worker image455 변경0·source epoch/key/token/중앙 회계 변경0이다.

## 다음 필수 개발·시험과 미완료 조건

1. **P1-O3:** 새 installed manifest를 기존 같은 source ID4에 official material v2/current 중앙 CAS로 연결한다.
   v491의 current epoch는 아직 old v490 manifest에 묶여 있다. 새 공급물만으로 자동 인수하지 않는다.
   새 epoch/key/token·정확 replay/current reopen·old token 거절·stale CAS·불변 등록/감사·원래 outbox/raw/Gap 보존을 수용한다.
   이번 새 공급/설치는 완료됐으므로 다음 턴에 다시 빌드/재설치하지 않는다.
2. operator 전환/실패 원복 연결과 한 node actual startup다.
   새 kubelet.conf.d RW·추가 SETPCAP/NET_ADMIN/NET_RAW·kubelet 한 node 재기동/공유 Pod30/42 영향은 아직 적용하지 않았다.
   기존 승인된 SYS/mount/설치/RBAC 범위는 재질문하지 않는다. 실제 적용 전 새로운 대상/권한/영향을 대조한다.
   전환 뒤 fresh original kubelet/connected primary hold→동일 creator의 기존 v4 최초 whole listener를 연결한다.
   공백/비소유 pass-through/실패 운영 원복을 검증하며 파일 철회를 kubelet Ready 회복으로 대체하지 않는다.
   원래 defaults/containerd/NVIDIA/DB/PVC/pilot 보존·옛 listener/진단 PID adoption·whole RKE2/containerd 재시작 추론0이다.
3. RuntimeClass/full packet/양 arch CNI·NP→지원 GPU/독립 raw/archive/headACK/재전송/current/철회·물리 반환→
   same-user LWS 비영 기존 usage/release·원장·Credit/claim·지원 멀티노드→같은 설치 P2/P3/RC·최종 전체 회귀다.

첫 팀 배포판은 미완료다. 목표 축소·선택 기능·근거 없는 완료율/날짜는 추가하지 않았다.
