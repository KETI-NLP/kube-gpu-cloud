# v0.521 — 원래 frontend 자원의 manager 전달

기준 `b1dee18` / 개발 v0.520 / schema062.
[검증](../evidence/runtime-kubelet-fd-custody-v0521-2026-10-11.json).
P1-O3 필수 복구의 **로컬 FD 전달 구현**이다. 기존 v520 whole unary 복구에 원래 자원을 넘긴다.
실제 installer manager launcher 연결·pilot endpoint/GPU·물리 반환·비영 중앙 정산 수용은 남는다.

## 전달할 것은 권한이 아니라 원래 kernel 객체의 복제본

최초 `OriginalKubeletResources`를 소유한 Python 프로세스가 죽으면 그 프로세스의 FD도 사라진다.
소켓 경로나 숫자 PID만으로 이 자원을 재발견하거나 기존 leaf를 다시 bind하면 원래 실행을 증명할 수 없다.
따라서 **이미 알고 있는 설치 manager**가 최초 producer 종료 전에 세 객체의 복제본을 보존한다.

- 원래 whole frontend의 비차단 STREAM listening FD.
- 독립적으로 보유한 원래 kubelet pidfd.
- 독립적으로 보유한 원래 primary 서버 pidfd. 소비된 HTTP/2 wire는 보내지 않는다.

새 `runtime_kubelet_fd_custody`는 기존 private custody·kernel peer handle·canonical JSON·
`runtime_cri_transport`의 SCM_RIGHTS 송수신/모든 수신 FD 종료 계약을 재사용한다.
새 native authority·S1 journal·회계기·PID1 D-Bus FDstore·host service·RBAC을 만들지 않는다.
사용자 명령·image·GPU 실행·fence/release 권한은 이 전달로 부여되지 않는다.

## 이미 알고 있는 양쪽 신원과 원래 자원

manager는 전달 전에 원래 producer의 `KernelProcessHandle`, 원래 kubelet handle,
원래 primary channel/server handle, 승인된 listener path/parent pin을 독립 보유해야 한다.
첫 접속자의 PID를 승인하거나 메시지의 identity를 그대로 신뢰하지 않는다.
producer 역시 상속받은 원래 manager pidfd와 신원을 확인한다.
각 wire의 SO_PEERPIDFD로 실제 kernel 객체를 받아 이미 보유한 incarnation과 전후 대조한다.

첫 설치 listener는 인증된 원래 producer가 기존 계약으로 한 번 생성한다.
수신 복제본은 descriptor inode/type·STREAM/accepting·이미 비차단인지·path/parent/socket pin을 확인한다.
kubelet/primary pidfd는 independently held 원래 객체와 일치해야 한다.
canonical identity의 namespace 배열은 기존 identity parser로 원래 tuple로 복원한다.
JSON 배열과 Python tuple을 직접 비교해 정상 전달을 거부하던 초기 구현 결함을 수정했다.

받은 FD 숫자는 sender 숫자가 아니다. wire에는 자원 metadata만 있고 SCM_RIGHTS로 정확히 세 FD를 보낸다.
extra/missing/swapped rights·일반 파일·변조 identity/path·다른 peer·새 authority field는 거부한다.
수신권 원본은 기존 receive context가 모두 닫고 manager는 검증한 자신의 복제본만 보유한다.
socket constructor가 실패해도 새 복제본만 닫고 borrowed FD를 유지한다.

## 단일 시도, 보존 후 ACK, 권한 없는 현재성

`OriginalFrontendCustodian.accept`는 lock 안에서 receive **전에** 단일 attempt를 고정한다.
32개 경쟁 accept도 하나만 받을 수 있다. 실패·timeout·ACK 유실 후 자동 재전달/새 producer 채택은 없다.
정확한 profile/nonce/resources와 세 FD를 검증한 뒤 `resources`를 **ACK 전에** 보존한다.
ACK는 `{profile, nonce, resources_sha256, metadata_only: true}`뿐이다.
ACK 송신이 실패해도 보유 자원을 폐기하지 않는다. ACK는 readiness·native grant·물리 반환 증거가 아니다.

전용 publication wire의 bounded I/O는 기존 5초 한도다. 공유 listener나 primary wire에는 적용하지 않는다.
dup wrapper의 Python timeout metadata와 실제 O_NONBLOCK를 구분하고 publication 전후 OFD flags를 보존한다.
이미 비차단이어야 하는 listener의 flags를 고쳐서 정상으로 만들지 않는다.

`RetainedFrontendResources.current`는 manager의 현재 private custody와 원래 kubelet/primary,
listener/parent/socket pin을 계속 확인한다. 전달 완료 뒤에는 원래 producer가 살아 있어야 한다는 조건이 없다.
producer 종료는 native creator의 대체·권한 캐시·GPU 반환을 의미하지 않는다.
변조·삭제·교체·원래 kernel 객체 종료·manager custody 상실은 거절한다.
close는 manager 소유 복제본만 닫고 원래 socket leaf를 unlink하지 않는다.

## 공식 최초 기동과 기존 복구 연결

기존 `gpu-platform-original-kubelet-startup/v4`에 선택 `resource_publication`을 추가한다.
다른 profile에는 허용하지 않으며 closed 형태는 다음과 같다.

```text
resource_publication: fd manager_fd manager_identity
```

FD는 실제 상속된 전용 SEQPACKET publication channel과 원래 manager pidfd다.
manager는 actor와 다른 PID·같은 boot/UID/GID여야 한다. callback/provider/임의 authority 필드는 없다.
`--inspect-kubelet`은 metadata만 검사하며 이 FD에 접근하지 않는다.
`--check-kubelet`/checked activation은 기존 사전 검사/전환만 한다. publication은 실제 serve 경로에서만 수행한다.

`--serve-kubelet`은 기존 private 입력·host entry·원래 resources/parent/ELF/handoff 검사 후,
**최초 writable S1/native startup 전에** publication/ACK와 최종 current 검사를 수행한다.
실패하면 writable S1/native startup을 시작하지 않고 이미 생성된 원래 listener leaf는 보존한다.
inherited v3 설정에서는 이 first-start hook을 제거한다. 장애 복구에서 다시 publication/start를 수행하지 않는다.

manager의 `inherited()` 출력은 listener/kubelet/primary_origin metadata와 manager 소유 FD만 포함한다.
기존 v520 `inherited_values`에 별도 승인된 rpc/frontend 설정을 합쳐 원래 listener/kubelet을 복제한다.
primary는 같은 원래 서버 pidfd/parent/socket pin으로 **새 metadata wire**를 열고 kernel peer를 검증한다.
이후 기존 signed CPU/GPU 공동 Owned·S1 원문·fresh 중앙/native 권한과 기존 cleanup/receipt 경로를 사용한다.
원래 signed creator나 history를 새 recovery SELF로 덮어쓰지 않는다.

원래 manager까지 모든 FD를 잃었으면 복구 가능하다고 주장하지 않는다.
ACK 유실·최초 기동 전 실패에 signed Owned가 없으면 이 metadata만으로 native 복구/새 실행을 하지 않는다.
명시적인 기존 설치·정리 계약 외에 leaf를 삭제하거나 Unknown을 해제하지 않는다.

## 검증 수준과 남은 실제 수용

새 시험은 실제 로컬 Unix/SCM_RIGHTS/pidfd, 잘못된 FD/peer/identity, ACK 유실, 32 경쟁,
OFD flags, 보존 metadata 변조·삭제, 공식 first-start 순서와 별도 producer 프로세스 종료를 검증한다.
마지막 시험은 parent가 직접 만든 알려진 TEST producer를 pidfd로 종료하고,
받은 원래 listener/kubelet/primary 서버 객체로 기존 recovery 입력을 구성해 새 primary wire를 검증한다.
실제 node kubelet/containerd/GPU에는 signal을 보내지 않는다.

bootstrap/native/현재 권한의 긍정 ports는 TEST다. 공식 CLI lifecycle/publication 성공 seam도 TEST다.
새 파일의 실제 SCM_RIGHTS 전달과 별개로 구분한다. v520 Go/Unix/kernel 복구 회귀도 실행하지만,
이 둘을 완전 production subprocess E2E·실제 manager launcher 설치로 합치지 않는다.

실제 pilot은 Kubernetes metadata GET·비영구 auth SelfSubjectReview로 재확인했다.
원래 cluster/subject/양 노드 UID·boot·제품4 UID/spec/Ready1·Secret UID/data SHA·dependency UID를 대조했다.
Secret data는 private 파일에만 보존하고 출력하지 않았다. DB는 Pod metadata만 읽었고 연결하지 않았다.
last actual image512가 그대로이며 개발 v521은 설치하지 않았다. 이 snapshot은 다음 작업의 권한 lease가 아니다.

다음은 동일 승인 범위의 **실제 installer manager launcher/상속 FD publication 연결**, 실제 group/Pod selector,
독립 opaque/coherent offline 공급이다. actual scope/UID/boot/권한/primary feature/영향을 효과 직전에 다시 대조한다.
그 뒤 workstation1 checked first whole/조건부 원복·양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/
물리 반환·기존 중앙 비영 정산/멀티노드→같은 P2 offline/API·CLI·worker 여정→P3 복구/운영/RC/전수 실행이다.
GetContainerEvents/Evented PLEG 미지원 조건은 기존 v520과 같고 pilot feature 요구를 먼저 확인한다.
선택 기능·추가 회계기·보존35DB/기존 pilot DB 접속·Unknown 강제 해제·종료 조건 축소는 없다.

## 최종 실제 실행 결과

안정된 최종 source SHA로 관련15파일 529개를 수집/실행/통과했다. 신규38·실패/오류/skip0다.
세 분할은 176 passed(214.72초), 175 passed(228.23초), 178 passed(203.76초)·각 경고2다.
JUnit 고유 case ID와 수집 목록을 대조했고 중복0·source 전후 불변이다.
이 관련15파일은 PostgreSQL fixture 의존성이 없다. PostgreSQL 기동/접속0·임시 DB 잔존0이다.
전체546파일 15,013개는 **수집만 확인했고 전수 실행0**이다.
최종 Ruff/format3파일·mypy2파일·OpenAPI/CRI descriptor gate가 통과했다.
source1473/기존1470 unchanged·native70·SQL/lock63·원본11·frozen45·signed history·직전private81을 보존했다.
초기 JSON 배열/tuple 구현 결함, TEST primary mode 실패, ACK 정밀 비교 보강 전 실행을 원문 보존한다.
그 결과와 검토 중 source가 변경된 이전 분할525 실행은 최종 통과 수에 합산하지 않는다.
