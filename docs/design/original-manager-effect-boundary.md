# 원래 manager 소실 뒤 기동·admission의 후속 효과 차단

기준 `469a54ae` / v0.829 후속 / schema064. [검증](../evidence/original-manager-effect-boundary-2026-10-29.json). P1-O3/R2의 원래 제어자 소실 경로를 보정한다. 별도 guardian/keeper·상태 권위·회계기는 추가하지 않았다. **실제 GPU allocation/end/fence·비영 정산·첫 배포판은 미완료**다.

## 재현한 결함

기존 [manager pidfd 감시](original-manager-lifetime.md)는 서비스 stop Event와 기동/관측 호출 앞뒤를 검사한다. 그러나 `OriginalGPUHostRuntime.start()` 내부의 여러 단계와 기존 host admission은 이 원래 manager를 검사하지 않았다. 호출 도중 manager가 사라지면 다음 creator/daemon 단계로 진행하거나 admission을 통과할 수 있었다.

새 로컬 시험에서 원래 manager CPU 자식을 실제 SIGKILL·wait하고, 보존 pidfd·실제 Unix SO_PEERPIDFD 연결을 사용해 **parent 설치 뒤 후속 기동 허용 / 기동 뒤 admission 허용의 두 실패**를 재현했다. systemd·Root·cgroup 배치는 TEST다. 이 결함을 기록되지 않은 과거 실제 health 내부 예외의 원인이라고 소급 확정하지 않는다. Ollama 중지나 Rancher 이동과도 별개다.

## 기존 검사 재사용과 생성·기록·정리 분리

`OriginalNativePublisher`의 기존 PID/객체/연결 FD pin 검사를 `_owned()`로 분리했다. 새 `manager_current()`는 그 검사 전후에 기존 `authenticated(channel, manager)`로 **같은 보존 manager pidfd와 같은 kernel peer**를 검사한다. PID 탐색·재개방·새 연결·부모 채택은 없다. 전체 `current()`는 여전히 원래 custody/actor/input과 peer 검사를 수행하며, 새 parent-only 검사는 publication/native grant를 대체하지 않는다.

이는 알려진 SELF 배치 구간 때문이다. creator 응답 직후 프로세스는 이미 이동했지만 원래 custody의 배치 결속은 아직 확정되지 않았다. 이때 전체 publisher.current를 요구하는 초기 구현은 정상 기동을 거절했다. parent-only 검사를 명확하게 분리하고 기존 전체 검사는 그대로 유지했다. 시험은 이 구간의 전체 current 거절과, 같은 원래 SELF 결속 후 전체 current 성공을 모두 확인한다.

runtime의 기존 policy pin을 확인한 뒤 기동6지점(parent·creator·creator handle·daemon 입력·intent·spawn 앞)에서 parent를 재검사한다. 기존 `_admission()`도 host/process 읽기 전후에 검사한다. manager가 대기 중 소실되거나 늦은 읽기 뒤 소실되면 다음 단계/결과를 거절한다. publication 없는 기존 독립 경로에는 unrelated parent 조건이 없다.

이미 발생한 효과의 원래 응답 기록은 막지 않는다. creator가 이미 수행한 SELF 배치의 원래 custody 결속은 소실 뒤에도 마치고 다음 단계만 거절한다. 이미 daemon spawn이 반환됐다면 기존 S1 Known 응답을 먼저 남기고 이후 admission에서 거절한다. 기존 원래 metadata stop/close·Owned·Raw 복구에는 manager 생존 조건을 추가하지 않았다. partial prefix/intent·알 수 없는 결과·기존 GPU claim/Unknown은 보존하고 자동 재시도·재기동·종료 fact·환급을 만들지 않는다.

검사는 lease나 원자적인 hardware fence가 아니다. 검사 직후 소실 경쟁, 진행 중 native IO 강제 취소, 전체 frame/host 소실에서의 FD 독립 보존은 해결됐다고 주장하지 않는다. parent 종료만으로 GPU backing 반환이나 미래 실행 차단·정산을 승인하지 않는다.

## 실제 시험·검토·공급 경계

고정 **4448파일 SHA**, 관련 **13전체파일410수집/410실행/410통과(신규21)**다. 351+59·중복0·실패/오류/skip0·경고9·JUnit 합218.536초다. 초기158실행(155통과/3실패)은 별도 보존하며 최종에 가산하지 않는다. 그중2개는 제품 재현,1개는 전체 current를 SELF 전환 중 호출하던 초기 구현의 거절이다. 잘못된 TEST 파일명으로 수집 전에 멈춘 명령은 실행0이며, 파일명만 수정해 같은 안정 소스에서 최종 관련 파일 전체를 실행했다.

신규21은 실제 원래 manager 종료, 기동 단계별 소실, 이미 발행된 SELF/spawn 응답 보존, 느린 parent/creator/process 읽기 뒤 소실, metadata lock 뒤 동시 admission32회 거절, 원래 pin 변조·fork 거절, partial/기동 완료 뒤 runtime 재구성 거절, 기존 독립 경로와 원래 stop/close를 검증한다. 기존 실행/단계·FD 전달·S1·Owned·수명/중지·실패/재시작 회귀도 포함한다. 실제 CPU ELF/자식/신호/pidfd/Unix peer/서명 SQLite와 TEST Root/systemd/cgroup/GPU 양성을 구분한다. 실제 API/TLS·새 PostgreSQL·클러스터/GPU 호출·서비스 변경은0이다.

lint/format3·mypy2·diff/design, 허용된 두 클래스 메서드 외 AST 불변과 기존 TEST·SQL001..064/uv.lock·원본11/동결45를 대조했다. 기존 custodian/Owned/source/원장/Credit 경로는 AST 그대로다. 감사77참조이며 전체 프로젝트 수집/회귀0·보존35DB 접근0이다. 자료 이동/삭제도0이다.

개발 payload는 **911/fbce56d3a7771151bc750b416b6052969a00f958f59ee0081faf28730a8570af**, agent2모듈 변경·새 wheel/캡슐/host/중앙 공급0이다. 실제 ARM b0b5/중앙317은 이전 이력이며 새 보정 적용으로 표시하지 않는다.

## 다음 필수 개발·시험

미완료 native transaction·원래 FD/전체 producer/frame 소실의 독립 보존·제어·막힌 IO/host 복구와 적격 실제 allocation/end/fence를 잇는다. 기존 Root/PID custody를 단순 fork/복원/채택하지 않는다. 필요한 실제 후보에 미공급 cohort를 함께 고정하고, 같은 실행의 P1 source/S1/Raw/archive/headACK·유실/재전송/재시작/current 및 기존 중앙 **비영 GPU/LWS·지원 다중노드 정산 → 동일 설치P2 공식 여정 → 고정P3/RC·최종 전수**를 수용해야 한다. 완료 중지/기동 감시/설치·Rancher 이동이나 선택 기능을 반복하지 않는다.
