# v0.525 — 현재 kubelet termination 파일의 제한적 late binding

기준 `4501fa5` / v0.524 / schema062. [검증](../evidence/runtime-termination-mount-v0525-2026-10-11.json).
P1-O3 실제 첫 기동 입력의 불가능한 선행 조건을 제거하는 구현 증분이다. 첫 배포판·실제 GPU 수용 완료가 아니다.

## 실제 원인과 증거 수준

기존 deferred Create는 현재 중앙 program과 실제 Pod를 확인하지만 모든 나머지 opaque bytes를 정확히 사전 승인한다.
실제 두 노드 kubelet은 `v1.35.5+rke2r2`다. 기존 product Pod의 `/dev/termination-log` 원본 host 파일은
`/var/lib/kubelet/pods/<실제 Pod UID>/containers/product/93e6456e`이며 root:root·regular·0666·nlink1이다.
pods root와 현재 Pod/containers/product 부모는 root 소유 0750이다. 원문 내용은 읽지 않았다.
[Kubernetes v1.35.5 공식 구현](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/kuberuntime/kuberuntime_container.go)의
`makeMounts`는 Create 직전에 `%08x` 임의 이름의 파일을 만들고 0666으로 설정한다.
이 자료는 upstream 동작의 근거이며 설치된 RKE2 fork ELF와 정확히 같은 소스라는 attestation은 아니다.
실제 관측과 upstream 근거를 구분해도 미래 임의 leaf의 정확한 값을 첫 기동 전에 요구하는 조건은 성립하지 않는다.
현재 알려진 product 파일은 진단 증거다. 이를 새 engine Pod의 native allocation/fence 권위로 사용하지 않는다.

## 닫힌 opt-in 계약

`rpc.termination_mount`는 선택 사항이다. 없으면 기존 exact opaque 정책이 그대로다.
있으면 deferred Create와 기존 original request-custody가 필수이며 다음 닫힌 선언만 받는다.

```json
{
  "profile": "gpu-platform-current-kubelet-termination-file/v1",
  "pods_directory": "/var/lib/kubelet/pods",
  "pods_directory_pin": {"device": 64512, "inode": 1840300, "owner": 0, "mode": 16872}
}
```

위 pin은 이번 실제 workstation1 읽기 값이며 다른 환경에 복사하거나 재포획한 값을 원래 승인으로 취급하지 않는다.
경로는 절대·정규·symlink 미추종이어야 한다. root pin은 device/inode/owner/full mode를 정확히 대조한다.
일반 설치에서는 독립 승인된 해당 환경의 root pin을 제공한다. pin mismatch를 자동 rebasing하지 않는다.

독립 승인 `create_opaque_base64`는 `/dev/termination-log` mount 하나의 `host_path`만 비워 둔 **정책 residue**다.
이 값은 실행할 Create가 아니며 빈 경로의 packet을 보내거나 미래 Create/leaf를 합성하지 않는다.
실제 Create에서 **같은 mount의 host_path 하나만** 정규화해 승인 residue와 비교한다.
실제 host 경로는 `<승인 root>/<현재 실제 Pod UID>/containers/engine/<8자리 소문자 hex>`여야 한다.
mount는 writable이며 recursive-read-only가 아니어야 한다. duplicate/누락·다른 destination/Pod/engine·traversal은 거부한다.
나머지 mount·device·security·SELinux flag·annotation·log/resource/image-extra는 계속 독립 승인 opaque와 정확히 일치해야 한다.
incoming packet/현재 Pod의 map equality로 그 나머지를 자기 승인하지 않는다.

## 원래 실행과 파일 수명 연결

기존 원래 sandbox CID와 actual Run을 확인한 뒤 현재 중앙 program/Pod projection을 전후 재검사한다.
원래 kernel-authenticated `OriginalKubeletIngress`와 기존 S1 capture를 확인하고 원본 파일을 보유한다.
known root/실제 Pod/containers/engine 디렉터리를 symlink 미추종으로 열고 owner·group/world 쓰기 금지를 확인한다.
leaf는 원래 parent FD에서 O_PATH·NOFOLLOW·CLOEXEC로 열고 regular·nlink1·현재 actor uid/gid·0666을 확인한다.
자원은 원래 frame에 한 번 보존한다. mkdir/write/unlink·path discovery·원문 content 승인·새 listener/store/회계기는 없다.

Create 전·후 및 Start 전에는 동일 parent/file 경로와 FD의 inode/소유자/mode/type/flags/nlink를 재검사한다.
기존 creator/RPC 직렬화 뒤 S1 intent 경계와 native Create/Start RPC 호출 직전에도 같은 creation-only 검사를 한다.
이는 privileged host 변경과 원자적인 pathname 소비를 보증하지 않는다. 이 검사만으로 native mount/물리 반환 권위를 선언하지 않는다.
기존 최종 OCI/native 원래 객체·current 권한·source 검사와 중앙 심사는 계속 필수다.
S1에는 정규화 residue가 아니라 기존 경로대로 **첫 수신 전체 원문 bytes/field order와 실제 결과**를 보존한다.
다른 임의 leaf의 두 번째 Create는 같은 residue여도 원래 full-wire/one-attempt 이력으로 거부한다.
native 결과 유실은 원래 Unknown·무재전송이다. 결과가 기록된 후 file 교체로 client ACK가 거부된 경우와 구분한다.

termination log는 프로그램이 쓰는 파일이므로 내용·크기·mtime를 불변 spec/source fact로 pin하지 않는다.
Owned/result/read/기존 worker 재시작에는 Pod/log 경로 존재를 새 생성 권한으로 요구하지 않는다.
`close()`는 같은 PID가 소유한 **같은 device/inode FD 사본**만 정리한다. unlink/chmod/chown 뒤에도 가능하다.
foreign FD/metadata 변조/fork에서는 타인의 FD를 닫지 않는다. log 삭제·Pod404·exit·정리는 물리 반환이나 Credit 해제 증거가 아니다.
전체 owner 손실 후에는 기존 signed S1/Owned 심사를 사용하며 새 파일 class를 재포획하거나 Create/Start를 재전송하지 않는다.

## 시험·실제 영향·다음 작업

신규63은 실제 로컬 O_PATH/inode/private 디렉터리·Go/Unix/pidfd·기존 S1·새 process reopen을 사용한다.
central/Pod/native/positive 권한은 명시적 TEST다. 실제 node kubelet/GPU/fence/정산 성공으로 합치지 않는다.
wrong path/Pod/engine·누락/중복·opaque 변경·symlink/hardlink/FIFO·mode/root pin·파일/부모/FD 교체·fork·32 경쟁,
mutable log·unlink 후 metadata close·Create/Start 전후 유실·Unknown/ACK 구분·원문 재개방을 시험한다.
초기54 실행은43 통과/11 실패였다. TEST 중간 mkdir가 umask에 따라 group-writable이어서 거부된 것이다.
fixture의 각 중간 디렉터리를 명시적0700으로 만들었고 생성 guard는 완화하지 않았다.
그 뒤 집중57/62/최종63 통과는 최종 관련 회귀에 중복 합산하지 않는다. 실제 최종 수는 검증 JSON을 따른다.

실제 current owner/cluster·양 노드 UID/boot/helper·제품4 Ready/Secret UID·API/DB Pod UID·scope/policy/Credit을 읽기로 대조했다.
기존 capsule10/source119·parent/link-pin mount/defaults inode/bytes/99 leaf 부재·빈 stage는 보존됐다.
actual 제품 image523 유지·host 설정 변경/kubelet signal/source CAS/새 group·예약·dispatch/GPU/수동 DB 접속0이다.
보존35DB/기존 pilot DB를 접속·기동·migrate하지 않았다. 정상 설치 API 읽기는 수동 SQL 경로가 아니다.
개발525는 아직 실제 whole host에 설치되지 않았다. 실제 첫 whole/GPU/독립 물리 반환/중앙 비영 정산은 남는다.

다음은 actual group/Pod selector·독립 **나머지** opaque/native 입력·동일 capsule/source·원래 manager FD 수명 연결이다.
static 입력 준비 없이 새 group/Unknown을 만들지 않는다. 완료 image import/standalone helper 반복을 대체 작업으로 삼지 않는다.
같은 승인 범위에서 효과 직전 scope/UID/boot/권한/primary feature/영향 재검사→workstation1 checked first whole/조건부 원복·Owned 복구다.
이어 양 arch CNI/NetworkPolicy·지원 GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드를 수용한다.
같은 P2 offline/API·CLI·worker 사용자·장애/복구→P3 운영/runbook/RC/최종 전수 실행으로 끝낸다.
동일 범위 재승인·Unknown 강제 해제·중복 회계기·선택 기능·첫 배포판 종료 조건 축소는 없다.
