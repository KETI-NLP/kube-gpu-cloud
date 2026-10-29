# 최초 deadline cgroup의 원래 FD 연속성

기준 `e2fe8cfa` / v0.829 후속 / schema064. [검증](../evidence/native-deadline-cgroup-fd-custody-2026-10-29.json). 전체 frontend 자식 소실 복구를 준비하며, 최초 CPU/GPU anchor 캡처가 읽은 cgroup FD를 보유자 생성 전에 닫던 경계를 보완했다. **부모 native FD publication이나 전체 guardian의 완성은 아니다.**

## 확인한 소유·복구 경계

| 객체/기록 | 현재 보존 위치와 의미 | 전체 자식/host 소실의 잔여 |
| --- | --- | --- |
| listener·kubelet pidfd·primary pidfd | 기존 manager가 SCM_RIGHTS 사본을 ACK 전에 보존 | 메타데이터 복구이며 native owner 채택 권위가 아님 |
| deadline anchor pidfd·cgroup FD | native frontend 자식이 보유. 이번은 최초 cgroup FD를 놓치지 않도록 연결 | 독립 부모 전달·원래 signed S1 대조·grant 전 ACK 연결이 아직 없음 |
| root PID1 deadline·원래 BPF pin·S1 | 별도 OS 객체/내구 기록. 기존 Known/Owned/current 검사 필요 | 타이머/서명/빈 목록을 전체 backing 반환으로 올릴 수 없음 |
| committed allocation/release raw | 기존 [원문 복구](allocation-recovery-transport-guard.md)·outbox/head/ACK 재사용 | 기록되지 않은 Close/fact나 소실한 원래 kernel FD를 만들지 않음 |

근거는 [기존 publication](../../packages/agent/src/gpu_platform_agent/runtime_kubelet_fd_custody.py), [manager](../../packages/agent/src/gpu_platform_agent/runtime_kubelet_manager.py), [kernel end](../../packages/agent/src/gpu_platform_agent/runtime_kernel_end.py), [GPU custody](../../packages/agent/src/gpu_platform_agent/runtime_gpu_deadline_kernel.py), [Owned 복구](../../packages/agent/src/gpu_platform_agent/runtime_gpu_owned.py)다. 원래 pidfd의 종료와 원래 kernfs FD의 unlink/empty 판정은 경로·PID 부재로 재구성할 수 없다. 이것을 이유로 기존 Owned를 새 original creator로 바꾸거나 원래 source 이력을 소급 생성하지 않는다.

## 구현

agent 두 모듈의 기존 일곱 메서드만 변경했다.

`CgroupHandle(..., kernel_fd=...)`은 내부 설치/보유 FD를 빌리는 선택 인자다. 기본 경로는 기존대로다. 제공된 경우 int>2·실제 cgroup2 FS·원래 device/inode/root owner/group/mode를 **경로를 열기 전에** 검사하고 자기 FD로 복제한다. 닫힌 숫자 FD가 뒤이은 자기 path open에 재사용돼 수용되는 우회를 막는다. 새 FD도 원래 identity와 비교하고, 기존 `inspect`의 fresh exact-path 검사도 유지한다. 경로는 현재성 확인용이지 제공 FD를 대체하는 수단이 아니다. 자기 copy만 CLOEXEC로 만들며 빌린 FD/OFD flags는 바꾸거나 닫지 않는다.

CPU/GPU `DeadlineAnchorCustody.capture`는 최초 `opened` 문맥 **안에서** 같은 FD를 보유자에게 전달한다. 공통 custody가 자기 cgroup copy를 확보한 뒤 문맥이 닫힌다. 이후 anchor→timer는 기존 동일 핸들 이전 경로를 그대로 사용한다. 복원/known replay는 여전히 기존 경로와 원래 signed snapshot 검사를 따른다. 새 CLI/wire/profile/S1 event/SQL·source/key·accountant·권한 bit는 없다.

새 FD 취득 중단 경계도 정리했다. cgroup 보유자 및 공통 anchor/group 생성자는 BaseException에서도 자기 사본을 정리하고 일반 오류의 기존 닫힌 code를 유지한다. KeyboardInterrupt/SystemExit는 원래 예외를 전파한다. 빌린 원본을 닫거나 중단을 성공/반환으로 바꾸지 않는다. 임의 OS 정리 실패나 모든 비동기 신호 시점의 완전한 정리를 보장한다는 주장은 아니다.

이 선택 인자는 FD 전달을 위한 내부 수단이지 외부 JSON의 FD 번호·snapshot을 신뢰하는 API가 아니다. 실제 부모 수신에는 원래 peer·S1/member/bootstrap·대상 scope·kernel snapshot을 별도로 대조해야 한다. 이번 실제 SCM 시험은 기존 bounded `send/receive`의 **TEST socketpair**이며 실제 manager peer 인증/publication 통합 시험이 아니다.

## 로컬 검증 — 고유 사례와 실행 이벤트 구분

같은 **4412파일 SHA**의 관련8개 전체 파일, 고유242사례를 수용했다. 첫242 수집/실행은 **238통과·4준비오류·제품 assertion 실패0**이었다. 원래 시험 fixture가 기본 Go 모듈 캐시에서 필요한 locked 모듈을 찾지 못해 `GOPROXY=off`로 거절됐다. 단독 오프라인 빌드에서도 같은 오류를 재현했다. 이미 존재하는 `/tmp/gp313.SOURCE/go-mod`와 새 private build cache를 지정하자 같은 source/go.mod/go.sum의 단독 빌드가 exit0이었다. 다운로드·lock 수정·제품/TEST gate 변경은 없다. TEST Go oracle 빌드는 배포용 native6/wheel/캡슐 빌드와 다르다.

제품/시험 소스를 바꾸지 않고 **오류였던 정확한4개만 재수집/재실행해4통과**했다. 최초 통과238과 정정4의 pass 집합은 겹치지 않으며 합집합이 원래242 목록과 정확히 같다. 따라서 **최종 고유 통과242**, 이 수용 묶음의 실제 수집/JUnit testcase 이벤트는 **246**, 통과 이벤트242·준비오류 이벤트4다. 최초 오류를 지우거나 “한 번에242/오류0”으로 표시하지 않는다. 각 묶음 경고2·skip0·JUnit446.763+72.070=518.833초다. 새 짧은0700 `/tmp` PG만 사용했고 각 teardown 뒤 pidfile0, 확인했던 최초 PG PID 종료를 검증했다. 전체 프로젝트 회귀0이다. 직전 전송 보정의 다른7파일242통과를 이번 수치에 더하지 않는다.

신규21개는 다음과 같다.

- 실제 개발 호스트 cgroup2 FD의 사본/빌린 flags/CLOEXEC2, 잘못된 fd·닫힌 fd·다른 FS/identity/path 거절8, 복제 뒤 중단의 자기 copy 정리3, 32개 독립 receiver1, 실제 SCM_RIGHTS 사본을 받은 뒤 자기 CPU sender의 pidfd SIGKILL/회수 후 보존1: 합15개다. root cgroup은 종료된 member가 아니며 events 부재/거절도 end proof로 쓰지 않는다. 실제 cgroup/서비스/노드 변경은 없다.
- CPU/GPU 최초 캡처가 원래 열린 FD를 보유자 생성까지 유지하는 순서2개다. native/PID1/cgroup 양성은 명시 TEST다. 변경 전 두 순서 요구가 실패했으며 실제 cgroup ABA 재사용을 발생시켰다는 주장은 아니다.
- 공통 생성자가 group 취득 중 KeyboardInterrupt/SystemExit를 만나면 이미 얻은 자기 anchor copy를 정리하는4개다. TEST anchor 객체로 초기 구현의4실패를 재현했고 원래 borrowed FD는 유지한다.

예비17은16통과/1실패였다. 실제 사본 보존 뒤 root의 `cgroup.events` 부재로 거절된 OSError를 시험이 ValueError로만 한정한 오류였다. 거절은 그대로 두고 시험의 기대 예외만 정정했다. 이 예비/변경 전 결과는 최종 고유 통과에 가산하지 않았다. 기존 시험 함수 본문과 허용 일곱 메서드 밖 제품 AST는 같다. 대상 lint/format/type·diff/design·SQL64/uv.lock·원본11/동결45·감사94참조를 검증했다.

## 실제 API 재확인과 공급 수준

코드 변경 전 UTC **2026-10-29T01:20:03.376299Z** 기준 동일 pin/issuer/CA/TLS·현재 principal로 제품 GET8을 실행해 모두 HTTP200을 확인했다. 명시 Kubernetes identity/metadata 명령16도 exit0이다. identity/access 검사의 subresource POST와 제품의 GET-only를 구분한다. 원래 임시 loopback tunnel은 종료했다. 키/token/DSN을 출력·저장하지 않았고 동일 issuer/principal의 짧은 token은 메모리에서만 갱신했다.

현재 실행은 ExecutionUnknown revision6·held180/charged0·exposure blocked, quota6개 각각 GPU2/2, group은 기지 UID의 ApiAbsent, assessment는 Ineligible·observed capabilities0/release_verified=false다. API image317과 Spark node UID/boot/Ready metadata를 확인했지만 전체 node/driver/library/설치 bytes를 다시 검증한 것은 아니다. 제품 변경 요청·Kubernetes object 변경·host/GPU/서비스/source/Unknown/Credit/slot 변경·직접DB/35DB접근0이다. 같은 빈 상태를 반환/fence·새 실행 가능으로 올리지 않는다.

개발909 payload는 `285a7bdea41b299a468662c035afed9f871beebf981b29d1e0128c48077fc0f6`다. 직전 개발616695aa에서 `runtime_sandbox_kernel.py`, `runtime_gpu_deadline_kernel.py` 두 모듈만 다르다. 새 배포용 native6/wheel/캡슐·host/중앙 공급은0이다. 실제 ARM b0b5는 이전 설치 이력이고 중앙317의 이번 API image 확인도 새 코드 적용 증거가 아니다.

## 다음 개발·시험

P1-O3/R2의 다음은 **원래 deadline anchor pidfd와 cgroup FD를 독립 manager에 보존하는 실제 제품 연결**이다. 원래 S1/member/bootstrap·scope와 kernel snapshot을 대조하고, 알려진 원래 peer/SELF 전환을 검증해 grant 전에 전달한다. receiver는 ACK 전에 자기 사본을 보존하고, ACK 유실/중단/경쟁/전체 자식 SIGKILL에서도 native 재실행·새 owner 채택 없이 원래 FD와 committed raw를 유지해야 한다. 기존 metadata publication 성공을 이 native 연결 완료로 바꾸지 않는다.

host 소실은 같은 boot의 FD 보존과 다르다. 적격 실제 allocation/전체 backing end/fence backend와 같은 실행 P1-O2 source/S1/Raw/archive/headACK 유실·재전송/재시작/current·기존 중앙 비영GPU/LWS/지원 다중노드 정산→동일P2/P3/고정RC·최종 전수는 여전히 필수다. 이미 완료한 v620의 header 준비·Ollama 중지·같은 설치나 Rancher 이동으로 대체하지 않는다. 첫 배포판 미완료다.
