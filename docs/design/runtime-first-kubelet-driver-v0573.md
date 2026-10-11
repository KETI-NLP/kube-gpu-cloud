# v0.573 — 최초 checked 전환·원래 whole manager·최소 원복의 연결

기준 `b0ee803` / 개발 v0.572 / schema062.
[상태](status.md) / [남은 티켓](../handoff/sol-development/04-remaining-work.md) /
[검증](../evidence/runtime-first-kubelet-driver-v0573-2026-10-12.json).

## 구현과 권위의 경계

`scripts/runtime_first_kubelet.py`의 `OriginalFirstKubelet`은 신뢰된 **같은 live installer의
Python 호출 frame**에서 사용하는 연결 library다. 임의 CLI 프로세스 runner, PID 검색,
이전 transcript/FD 숫자의 채택, 새 owner/profile/source/journal/회계기는 아니다.
installer가 이미 승인된 host view에 진입한 자기 `_Custody`/ExitStack, 원래 PID1 manager,
connected primary, 독립적으로 읽고 실제 보유한 kubelet `KernelProcessHandle`을 계속 소유한다.
library는 이 원본들을 빌리며 닫거나 재발급하지 않는다. PID와 thread가 바뀌면 거절한다.

기존 manager의 `check_first_inputs`는 bootstrap Ready를 새로 요구하지 않는다.
전환 직후 NotReady 예외는 기존 checked/exited history와 fresh 원래 pidfd에 결속된
`OriginalKubeletRouteHandoff`의 transport entry에만 적용된다. 정상 운영 Ready 확인은
그 예외를 사용하지 않는다. 따라서 새로운 readiness 우회나 package 수정·재공급은 필요 없다.

## 같은 원래 호출 수명에서의 순서

1. **예약 전:** 현재 설치570/source13·4와 independent layout/credential/cap/CNI/ELF 입력,
   원래 actor/view/PID1 manager/primary/kubelet을 준비한다. 기존 `runtime_kubelet_route.prepare`로
   exact defaults·directory·endpoint·cluster/node/boot의 계획을 만든다. 계획은 signal 권한이나
   미래 member/Ready lease가 아니다. 이번 turn에는 actual live installer를 새로 띄우지 않았다.
2. 기존 admission 자동화와 공식 worker를 통해 actual Submitted LWS와 scheduled Pod의 UID/name을
   얻는다. 기존 `complete_template`에 실제 selector/name만 붙인다. 미래 group/attempt/Pod UID,
   binding, generation, deadline은 만들지 않는다. 이 실제 입력과 위 원래 핸들로 driver를 생성한다.
   같은 공식 member prelude가 실제 member를 resolve/prepare하고 원래 입력을 다시 검증한다.
3. `activate()`는 서로 다른 absent activation/publication/child-input/listener leaf와 같은
   parent pin을 사용한다. 기존 dirfd `save_at`의 O_EXCL·NOFOLLOW·0600·file/parent fsync로
   activation 원문을 기록하고, **같은 custody가 원래 private FD를 보유**한다.
   기존 same-process `ACTIVATE_CHECKED`가 정상 bootstrap current·원래 FD·정적 입력·route를
   검사하고 원래 transition을 호출한다. 시도 flag는 호출 전에 기록해 응답 유실/interrupt 후
   driver의 자동 재호출을 거절한다. local flag는 authority나 복구 journal이 아니다.
4. `observe_activation()`은 같은 old pidfd와 기존 journal만 관측한다. 실제 독립 fresh identity로
   이미 보유한 handle을 `start(fresh)`에 전달한다. 변경되는 실행 입력은 fresh kubelet identity뿐이다.
   기존 handoff의 full custody/fresh/primary bind·current가 **manager publication 전에** 끝나야 한다.
   manager는 같은 parent에서 원래 child를 한 번 생성하고 FD metadata를 반환한다.
   반환은 frontend/native Ready나 SELF/GPU 완료가 아니다. 기존 startup·source·permission·CRI/native의
   effect-time current 검사가 계속 적용되며 최초 resolution을 권한 lease로 쓰지 않는다.
5. `observe_frontend`/`stop_frontend`는 같은 manager의 원래 child 관측/한 번 TERM이다.
   원래 child exit가 확인되지 않으면 `restore`를 거절한다. child가 없거나 원래 exit가 관측됐으면
   기존 최소 restore가 exact bytes를 retire한 후 caller의 원래 current kubelet에 조건부 TERM한다.
   creator/새 admission/Ready는 원복 선행 조건이 아니다. 별도 `restored_ready`는 기존 정상
   `check_ready(..., 'restore', ...)`로 독립 fresh incarnation·baseline endpoint·Ready를 검증한다.
   이것이 성공하기 전에는 시도한 driver를 `close`할 수 없다. borrowed 원본과 불변 원문/이력은 보존한다.

옛 kubelet FD가 소실되면 최초 activation 관측/새 start는 계속 거절한다. 하지만 같은 원래 frame의
frontend 관측/종료·최소 restore·정상 restored Ready/close에는 obsolete old FD를 선행 조건으로
재추가하지 않는다. 원래 manager의 child와 실제 current kubelet handle·기존 exact journal/bytes 검사는
그대로다. 다른 프로세스/thread·변경된 declaration이나 metadata만으로의 재인수는 허용하지 않는다.

## 실패·불확실성과 실제 실행의 남은 조건

기존 leaf·alias·다른 parent·긴 Unix socket 경로·다른 thread는 효과 전 거절한다.
activation file의 intervening leaf도 덮어쓰지 않는다. 첫 attempt 후 return-denied·응답 유실·interrupt를
정상 복구/반환으로 처리하지 않는다. fresh handoff 실패는 publication을 열지 않는다.
manager.start 응답 유실 뒤에는 같은 객체와 actual 원래 process 핸들을 보유하고 재기동하지 않는다.

caller는 효과 시도 뒤 exception/EOF/timeout 때 **같은 frame/ExitStack을 살아 있게 유지해야 한다**.
이 library 자체가 interpreter/Pod/host loss를 견디는 daemon이나 persistent owner를 만드는 것은 아니다.
원래 불확실 수명 보존 경로를 caller에 연결해야 한다. 정상 원복·Ready도 GPU 물리 반환/적격 중앙 정산이 아니다.
API404·Pod exit·누락·ACK·합성 TEST를 allocation/fence 권위로 쓰거나 Unknown/Credit/slot을 해제하지 않는다.
기존 중앙 usage/release·원장·Credit·current/CAS/멱등성/불변 이력/원자 회계·감사는 수정하지 않았다.

실제 승인 대상과 영향은 다음 실행 시 현재 UID/boot/원래 defaults/99 leaf와 대조한다.
같은 격리 system namespace·native13·hostPID/Unconfined·RO host root·RW exact platform parent는 기존 범위다.
v506의 exact kubelet.conf.d RW·original kubelet TERM은 workstation1 승인이다.
ARM의 mount/signal 영향은 cluster-wide pilot 승인과 구체적으로 대조해야 하며 역사 문서만을 새 권한으로 쓰지 않는다.
동일한 승인 범위에는 다시 묻지 않는다. 전체 RKE2/containerd/NVIDIA 재시작·broad host 쓰기를 추가하지 않는다.

## 시험과 다음 필수 실행

로컬 시험은 실제 자신의 disposable 자식 pidfd·Unix originals·`/tmp` route/defaults를 사용한다.
실제 route 발행→원래 child TERM/exit→fresh kernel handoff/full primary bind→exact retire→원래 fresh
child TERM/exit→별도 baseline fresh Ready 검증을 정상/응답 유실 두 경로에서 대조한다.
root/bootstrap HTTPS/Ready와 positive manager/native 동작은 **TEST**이며 actual host/GPU 증거가 아니다.
전체 수집과 실제 실행 수, 예비 실패 및 최종 고정 source 결과는 연결 검증 JSON에 기록한다.
새 /tmp PostgreSQL만 사용하고 SQL001..062/uv.lock·native70·원본11/frozen45·서명 이력과 이전 증거를 보존한다.

**P1-O3 다음 개발·시험:** 이 library를 fresh original live installer에 예약 전에 연결해 원래 모든 수명을
계속 유지하고, 같은 admission→actual LWS/Pod UID completion→checked 전환/실패 원복→양 노드 최초
whole/SELF/GPU를 수행한다. 이미 닫힌569 owner의 채택·완료 공급/metadata-only 준비 반복은 하지 않는다.
이어서 독립 allocation/fence/raw/headACK/재전송/current·적격 반환·기존 비영 정산과 실제 다중 노드 학습/추론,
같은 설치 P2 공식 사용자/복구, P3 운영/RC/최종 전수를 수용한다. 첫 배포판은 아직 미완료다.
