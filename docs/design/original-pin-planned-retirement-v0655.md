# v0.655 — 알려진 pin의 계획된 종료·실제 FD owner 상실 수명

기준 `800cf80` / schema062. [증거](../evidence/original-pin-planned-retirement-v0655-2026-10-16.json).
P1-O3/R2의 원래 객체 보존/읽기 다음 단계다. 기존 mount/원문·중앙 경로를 재사용한다.
**실제 component 시험은 성공했지만 실제 사용자 S1·전체 GPU 반환·정산·첫 배포판 수용은 아니다.**

## 생성·진단·계획된 정리의 조건 분리

기존 `gpu_platform_agent.runtime_target_capture_recovery`의 read profile/기본 CLI 동작을 보존하고
명시적 `gpu-platform-original-target-capture-retire/v1` 입력 profile만 추가했다. 입력의 나머지
shape는 [v653](original-capture-read-recovery-v0653.md)과 같다. 원래 signed managed bootstrap·
별도 SHA·S1 전체 replay·원래 writer.lock 독점·read-only DB·hot sidecar 거절을 재사용한다.

retire profile은 원래 `capture_closed=true` 서명 이력이 반드시 있어야 한다. 활성 capture는
자격/객체를 읽기 전에 거절한다. read profile은 terminal을 새로 관측하지 않으며 destructive
method를 부를 수 없다. 정리는 원래 origin/ref/peer/program/target/custody와 **현재 중앙
`delete/Owned`**를 각 I/O 전후 검사한다. state 조회 권한을 정리 권한으로 쓰지 않는다.
retire profile의 `sample()`도 거절한다. 원래 binary/bundle/private key/PID를 복원하지 않는다.

`python -B -m gpu_platform_agent.runtime_target_capture_recovery --input <비공개 입력>`을 그대로
쓰되, 신뢰된 운영자 입력의 profile로 read/retire를 구분한다. 자격은 파일로만 공급하고 CLI는
자기 candidate FD 정리까지 성공한 뒤에만 결과를 출력한다. 새 signer/source/fact/time/session/
journal/accountant·원문 append·DB mutation은 없다. 원래 terminal 이력이 계획된 관측 종료의
의도이며, 원래 전체 pin receipt만 그 정리 대상이다. 이력 자체를 GPU 반환 완료로 바꾸지 않는다.

## 원래 inode의 no-replace 정리

`RetainedTargetTracePins.retire(before_remove=...)`는 full Known26(v2)/22(v1) inode/object/
program-map-link/zero-miss를 먼저 검증한다. 기존
`runtime_kubelet_route.move`의 Linux `renameat2(RENAME_NOREPLACE)`만 재사용한다. 원래 leaf를
결정적 `retired_<original-leaf>`로 옮겨, held O_PATH inode와 새 경로의 device/inode/owner/mode/
nlink/size를 다시 대조한 뒤 **그 알려진 inode만** unlink한다. 자기 rename의 ctime 변경과
외부 identity/mode 변화를 구분한다. callback 권한과 원래 directory/boot/namespace는 계속 검사한다.

원래 경로 precheck 뒤 교체된 foreign inode는 quarantine에 보존하며 지우지 않는다. 기존
quarantine은 덮어쓰지 않는다. 부분/응답 유실·철회·취소는 재정리/재pin/새 actor로 덮지 않고,
남은 원래/quarantine과 S1·Unknown을 보존한다. 같은 인스턴스는 retire 시도 뒤 current/sample/
retire를 다시 할 수 없고, 새 holder는 사라진 원래 경로를 성공 receipt로 채택할 수 없다.
원래 S1 lock은 협력하는 writer 배제이며 root 비협조자를 격리하는 보안 경계가 아니다.

candidate FD를 닫는 close와 명시적 원래 pin 정리는 별개다. pin이 없어져도 다른 객체/FD/VMA·
GPU 자원이 모두 반환됐다고 주장하지 않는다. 결과의 planned-observation-stop은 의도이고,
continuity/all-target/physical/accounting/settlement/execution 권위는 false다. 원래 Gap을 보존한다.

upstream [Linux v7.0 bpffs 구현](https://raw.githubusercontent.com/torvalds/linux/v7.0/kernel/bpf/inode.c)은
directory rename/unlink와 pin reference 수명을 별도로 제공한다. 이를 배포 kernel의 byte 동일성이나
실제 수명 증거로 삼지 않고, 아래 지원 NVIDIA Ubuntu kernel에서 실제 시스템콜/원래 객체를 대조했다.

## 실제 영향·환경과 범위

현재 cluster/product/system namespace UID·subject·Spark node/boot·기존 helper UID/image/hostPID/
RO host root·exec 권한을 다시 확인했다. [v654](boot-scoped-link-mount-v0654.md)의 같은 boot
mount6363/private inode4965892를 독립 receipt SHA로 사용했고 재설치하지 않았다.

같은 승인 root/hostPID/Unconfined/RuntimeDefault·기존 CHROOT/PTRACE/ADMIN 조합의 임시 actor
Pod 하나를 system namespace에 생성했다. 새 CAP/privileged/GPU request/hostNetwork/SA token은 없다.
host root는 RO이며, 승인된 **동일** `/var/lib/gpu-platform` hostPath만
`/host/var/lib/gpu-platform`에 RW로 연결했다. chroot 안에서도 이 parent 밖은 RO다. 기존 read-only
helper를 remount/쓰기 actor로 바꾸지 않았다. GPU 메타데이터 작업은 이미 승인된 기존 helper가
자기 RM root/빈 UVM FD만 만들고 닫는 범위다. 관측 selector는 그 원래 helper cgroup inode/ancestor에
고정하고, 관측 FD owner는 별도 임시 actor 안의 child다. 실제 사용자 LWS/grant가 아니다.

12개 현재 module source를 고정 SHA/순서로 메모리 전송했다. 기존 설치 source를 덮어쓰거나 개발
tree를 remote import하지 않았다. 원래 typed port/kernel checks를 patch/fixture로 바꾸지 않는다.
declaration을 보존하고 첫 pin 의도를 확인한 뒤 원래 객체26개만 보존했다. full receipt를 보존한
다음 FD/thread owner를 `os._exit(0)`로 종료했고, 같은 원래 pidfd의 POLLIN과 원래 Popen exit0을
확인했다. API404·timeout·Pod 종료를 owner 사망으로 대신하지 않았다.

그 뒤 원래 객체 ID/tag·pin inode·누락0을 유지한 채 read-only map을 재열었다. 최초 RM/UVM
counter는 모두0이었다. **owner 상실 후** 기존 helper의 새 자기 RM3/빈 UVM2를 CPU19에서
생성·종료했고, 원래 map은 각각 create-entry/return/destroy-entry/return **3/3/3/3·2/2/2/2**,
오류0·UVM retired2/deferred-entry/return0을 보였다. 원래 sample의 metadata current 검사는 동일
link/program과 누락0을 대조한다. 별도 verifier가 최초/후속 원문 counter·declaration hash·pidfd/
exit·Known receipt와 정리26 role을 다시 검사했다. 첫 collector exit0만으로 통과시킨 것이 아니다.

명시적 자기 진단 관측 종료 의도를 보존한 후 같은 원래 receipt의 pin26개만 정리하고 candidate
FD를 닫았다. 임시 Pod는 원래 UID로만 삭제했다. 이후 기존 RO helper에서 원래 mount/private
inode 보존과 그 정확한 original/quarantine52 이름의 부재를 확인했다. 다른 파일을 탐색·삭제하지
않았다. pin/FD 부재를 GPU 반환 증거로 쓰지 않는다. 실제 component 정리의 guard는 원래 host/
mount/cgroup/실행 신원이다. **실제 중앙 delete 심사와 signed user S1 정리는 아직 아니며**, 그
composition은 LOCAL signed S1·TEST central wire 시험으로 별도 검증했다.

실제 GPU 등록/채널/메모리/계산/reset·다른 client 종료·source/key/원장/Credit/Unknown180/oldGap·
제품 rollout·DB 접속·OS/RBAC/새 host mount 변경0이다. actual deferred 분기·shared/export/DMA·
전체 FD-VMA/독립 end/fence를 검증한 것이 아니다. 마지막 수용 제품 b401f05/image616과 구분한다.

임시 검증기의 false 생략 처리 실패도 보존한다. CREATE는 성공해 원래 UID가 저장됐으나 API가
`readOnly:false`를 생략해 단순 dict equality에서 종료됐다. 현재 Running/restart0/UID를 읽고
false 기본값만 정규화해 같은 Pod를 재검증했으며 CREATE나 pin을 재전송하지 않았다. 예비 시험의
fixture import를 Ruff가 unused로 제거한 오류도 TEST alias만 보정했다. 제품 검사 완화는 없다.

## 검증·다음

관련6파일 최종 **187 수집/187 실행/187 통과·신규23**다. 실패/오류/skip0·분리3프로세스 exit0·
collection/JUnit 집합 exact·경고 shard별2(총6회/2종)다. JUnit shard 시간은 각각
803.707/788.732/19.194초이며 병렬 합계를 단일 경과 시간으로 표시하지 않는다.
source1629 전후SHA 일치·기존1625 SHA 불변이며 예비 시험/실제 component 결과를 합산하지 않는다.
설계 링크/원본11 hash·OpenAPI·CRI proto·Ruff/format·diff·보호 경로 불변의 정적 검사7개도 통과했다.
LOCAL은 실제 private inode/renameat2/unlink·원래 signed S1/lock·CLI·thread/fork이며 GPU/BPF/
central positive는 TEST다. 실제 component 원문과 LOCAL pass 수를 합산하지 않는다. 전체 프로젝트
회귀는 아직 미실행이다. 보존35DB·SQL001..062/uv.lock/원본11/동결·이전 signed raw를 보존한다.

다음 **P1-O3/R2**는 이 실제 원래 kernel 객체 수명을 공식 사용자 grant 전 capture/S1·동일 사용자
GPU 실행·raw/archive/headACK/current에 연결하는 것이다. 원래 ALL/first-driver gate·shared/export/
deferred/DMA·독립 end/fence/완전 host FD-VMA의 적격 반환과 기존 중앙 비영 정산을 수용한다.
다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 offline/TLS/분리 DB 역할/API·CLI·worker/
복구→P3 운영/장애·복구/RC·고정 source 전수는 남는다. 첫 팀 사용 배포판은 미완료다.
