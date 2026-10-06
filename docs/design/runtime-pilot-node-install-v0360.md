# v0.360 — 실제 노드 offline 설치와 원래 OS peer 호환성

2026-10-06 KST, 기준 `9b8e9c8`, DB schema062.
[검증](../evidence/runtime-pilot-node-install-v0360-2026-10-06.json).

## 이번 완료 범위

v359의 설치기를 변경하지 않고 workstation1의 실제 새 고정 경로
`/var/lib/gpu-platform/runtime-pilot`에 설치했다. 이전 restricted Pod emptyDir 설치와 다르다.
동일 immutable capsule·독립 설치기/Python SHA·Root private prefix·O_EXCL/fsync·부분 출력 보존·
기존 경로 재호출 거절 계약을 재사용했다. 새 설치기/권위 journal/key/회계기를 만들지 않았다.
제품 소스/TEST 변경0이며 이번 증분은 실제 배포 실행과 검증·운영 인계다.

actual 대상의 subject/cluster/ns/node UID·boot/Ready와 기존 helper UID/readOnly host mount/access를
전후 확인했다. host Python은 3.12.3이며 이전 Pod의 3.12.14와 구분한다. offline7wheel/31dependency·
fresh wheel-only583payload/console27 help·원래 image 전체 검증을 통과했다. 동일 UID 재설치는
`RuntimePilotInstallationRejected`/exit1로 거절되었고44artifact SHA·Python/cache inode가 불변이다.
private driver의 terminal exit0과 거절 대상 installer의 예상 exit1을 구분한다.

설치 Pod 정리 뒤 기존 readOnly helper로 새 node wheel-only 환경을 다시 사용했다. 설치 파일44의
SHA/mode/Root owner, prefix0700과 원래 host Python/runc/CNI loopback SHA를 확인했다.
원래 capsule·installer·원문·노드 설치를 보존했다. 기존 제품 API/worker3·OIDC와 두 노드는 Ready다.
actual 제품 image는 여전히 v350이며 node capsule의 제품 payload는 commit9b8e9c8이다.

## 실제 영향과 보존

기존 격리 pilot 승인과 대상/목적/영향을 대조하여 같은 승인을 반복하지 않았다. 새 임시 Pod는
system namespace `gpu-platform-pilot-system-v0201`, workstation1, known UID
`0cbe9bf8-6253-408b-a725-06a77cf50746`다. server dry-run 후 생성했다.
cached image350/Never pull·no SA token·seccomp RuntimeDefault·readOnlyRootFilesystem·
allowPrivilegeEscalation=false·ALL drop와 **SYS_CHROOT만 추가**했다. privileged/hostPID/hostNetwork/
GPU 요청은 없다. 기존 privileged helper의 권한·mount를 변경하지 않았다.

hostPath 두 개는 `/`의 readOnly `/host`와 기존 `/var/lib/gpu-platform`의 RW 하위 mount다.
RW 부모 노출을 hostPath 없는 시험으로 보고하지 않는다. 독립 SHA로 고정한 stdlib bootstrap만
host Python으로 chroot 실행했다. Pod startup에서 host 부모 전체를 chmod하지 않았다.
새 host persistent 설치 prefix는 Root0700이고 실제 노드 storage를 쓴다. 정확한 설치 사용 byte는
측정하지 않았으며 사전 가용84,398,034,944bytes와 새 경로 부재를 확인했다.

입력 staging bytes는 private256Mi emptyDir overlay에만 있었다. containerd가 mountpoint로 만든
`/var/lib/gpu-platform/runtime-pilot-stage-v0360`의 **Root0755 빈 host 디렉터리**는 정리 뒤
읽기 확인하고 보존했다. 실제 host 파일 변경0이라고 표시하지 않는다. 설치 prefix/placeholder를
재귀 삭제하지 않았고 Pod만 UID 조건부로 정리했다. capsule와 검증 원문은 private local /tmp에
남아 있다. Pod 부재는 Pod 수명 확인이지 물리 GPU 반환/fence 증명이 아니다.

ordinary RKE2 runtime·전역 CNI·systemd unit·RBAC·Secret·DB·GPU 설정 변경0이다.
daemon/container/task/Create/GPU·unit create/start/stop 호출0, mount/setns0이며 Unknown 예약·
Credit·호출 slot을 해제하지 않았다. 보존35DB 기동/migrate0다.

## 실제 OS 읽기 검증 — deadline 권위 아님

kernel6.8.0-134-generic·원래 PID1 systemd·cgroup2 controllers와 `/run/systemd/private`를 확인했다.
원래 PID1 ELF의 독립 SHA는
`b472aadf808bef87c0eb203056a77cb64bd268b71b756306013a53de68a94173`, 승인한 실제
`/usr/lib/x86_64-linux-gnu/libsystemd.so.0.38.0`의 SHA는
`bdf59c828b547bcdbe7b3576c0810d9d9d2e982d8b61b365812542da6a4c4a99`다.
새 설치의 기존 `PrivateManagerPolicy`/held-FD `_library`와 `KernelProcessHandle`을 사용했다.
원래 kernel PID1 신원·boot를 확인하고 같은 SOCK_STREAM의 SO_PEERCRED `(1,0,0)`와
SO_PEERPIDFD=77을 실제로 얻어 원래 PID1 handle의 전후 현재성을 검사했다. fallback은 없다.
helper caller의 PID/user namespace는 원래 PID1과 같고 mount view는 다르며 이 차이도 기록했다.
caller incarnation은 두 읽기에서 별개이고 PID1 identity SHA는 같았다.

read-only helper/host mount에서 `-I -B`로 실행해 개발 bridge/pyc 쓰기 없이 fresh node package를
사용했다. 독립 승인 ELF를 보유 FD로 실제 로딩했다. D-Bus method/DeadlinePlan/positive current
callback/테스트 binding을 만들지 않았다. 이는 **실제 OS loader/kernel peer 호환성**이며
absolute deadline 설치·stop·native permission·allocation/fence/Open 수용이 아니다.
`runtime-custody`는 여전히 없다. 하나의 특정 RKE2 CNI config 경로 부재를 모든 CNI 부재나
노드 종료/권한 부족으로 해석하지 않는다. host `/run/containerd`는 이미 존재하나 수정/사용하지 않았다.

## 설치·복구 운영 계약

새 대상에서만 Root가 원래 제품의 stdlib installer와 private capsule을 사용한다. 설치기/Python/capsule
SHA는 요청자가 준 값이나 metadata를 승인값으로 채택하지 않고 독립 배포 입력과 대조한다.
설치 명령의 형태는 다음과 같다. **이번 노드의 기존 prefix에 다시 실행해 성공을 기대하지 않는다.**

```sh
/usr/bin/python3.12 -I -S /private/staging/install_runtime_pilot_inputs.py \
  --capsule /private/staging/inputs.tar \
  --capsule-sha256 28f062f9f06021e2ba8e94a85d032add130818e57f3ab77782ec45d755f7d052 \
  --python /usr/bin/python3.12 \
  --python-sha256 e50d468e8b0adfb05733f5b87b3cff34829c4a8c1aea50c865aa8bdfe4bb150f
```

private staging은 전달 수단이며 runtime key/권한이 아니다. 기존/부분 prefix가 있으면 원문/owner/
해시를 보존하고 원래 복구 상태를 조사한다. mkdir 강제·uv 재진입·새 journal/key로 채택하거나
Unknown을 직접 SQL로 정리하지 않는다. 첫 signed custody와 manager 복원은 기존 중앙 승인/현재성/
CAS/journal/서명 경로를 실제 original runtime에 연결하여 별도로 수용해야 한다.
개발 ignored uv cache는 `/tmp/gp359.WHgUsZT7/preserved-uv-cache`에 recoverable 보존 중이며
그 root/cache를 삭제하지 않는다. 현재 설치 성공을 cache 영구 복구로 해석하지 않는다.

## 시험과 남은 필수 티켓

동일 source4의 관련3파일 **125 수집/125 실행/125 통과**(installer33·release92, 중복 없음)다.
실패/오류/건너뜀0, 전체384파일 **9,528은 수집만**이며 전체 RC는 미실행이다. v359의309 통과를
이번125에 더하거나 재실행된33을 신규 시험으로 세지 않는다. source/TEST 편집0·새 native build/race/
ARM 실행0·static 재실행0이며 이전 동일 source의 static/wheel 증거를 명시적으로 참조한다.
SQL/lock63·원본11·동결45·native59/history와 같은 fixture host의 own pytest/새 /tmp PG/native 잔여0을
다시 확인했다. 무관한 pytest1은 변경하지 않았다. storage wrapper substring·groups 준비 전 두 시험
호출·두 expanded-source 조회 오류는 target/test 실행 전 private driver 오류이며 통과 합계 제외다.
actual 설치/replay/OS peer/cleanup은 original terminal을 확인했다.

다음 미완료 필수 **P1-O3**은 같은 중앙 사용자 LWS member·concrete source owner/sole creator·
canonical CNI·original native/OS·기존 signed first/restore custody의 actual runtime 연결이다.
별도 daemon Version이나 Kubernetes Pod UID를 shadow 실행에 복사하여 수용하지 않는다.
full CPU·absolute deadline·단절/전체 manager crash/Root 복원·철회/경쟁/부하 → 실제 GPU allocation/
fence/Open·같은 LWS 비영 중앙 정산/멀티노드 결과·진척/ETA/중지/drain → 동일 offline P2 공식 여정 →
P3 실제 장애/복구/RPO/RTO·고정 전체 RC 순이다. 선택 기능/같은 승인 반복 없음·첫 팀 배포판 미완료다.
