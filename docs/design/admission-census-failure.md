# 실제 admission census 실패 분리와 제품 오류 진단

2026-11-02 · 기반 `9304456f` · v0.829 후속 / schema066.
[직전 실제 배포](admission-fd-deployment.md) ·
[검증](../evidence/admission-census-failure-2026-11-02.json).

## 실제 확인한 원인

같은 개발 전용 W1/TITAN RTX·Spark/GB10의 현재2611/source6에서 원래 owner/lease를
새로 만들고, 설치된 사전 검사를 각1회 호출했다. GPU/커널 프로그램 장착 전 검사다.
기존 승인 native14·원래 helper/boot·정확 prefix와 현재 권한을 대조했고,
Spark에서는 이미 승인된 gdm/Ollama 정상 중지·원복 부분집합만 사용했다.

- W1: FD reader의 두 번째 cut에서 `os.stat`이 `FileNotFoundError`를 냈다.
  설치본 `runtime_gpu_mappings.py:159`→내부 `read:150`이며 PID1708/TID1809다.
  **조회 중 FD 경로 소실**이지 보호 FD identity 불일치가 아니다. FD close인지 task exit인지는
  이 기록만으로 구분하지 않는다. 읽지 못한 FD를 비보호 장치나 반환으로 분류하지 않는다.
- Spark: FD/VMA 순회를 마친 뒤 `runtime_gpu_kernel_custody.py:129`의
  `host_task_inventory() == inventory`에서 거절했다. **전후 task 신원/집합 불일치**이며
  마지막 locals의 PID2445321이 실패를 일으켰다고 단정하지 않는다. 이번 기록은
  Xorg 보호 FD 점유 거절이나 FD stat 실패가 아니다. 정확히 어떤 task가 바뀌었는지는 미수집이다.

따라서 이번 거절은 kubeconfig/RBAC 부족이나 새 GPU 노드 필요 때문이 아니다.
이전 admission 보정은 완전히 해석한 비보호 FD 변경만 허용하므로 위 두 경쟁 조건을
해결한 것으로 보고하지 않는다. 전체 함수 시간은 W1 76,212ms/Spark32,078ms이며
current/인프라·ELF hash·자기 계측 비용을 포함한다. 중첩 시간은 더하지 않는다.

양쪽 모두 journal 불변·root slot 없음·GPU claim0·새 사용자 호출/커널 load·attach0이다.
원래 daemon exit0/Owned parent JobRemoved(done)2·임시4UID/RV 정리·Memory 자격0·
별도 읽기 전용 S1/원래 프로세스·unit/cgroup 종료·로그1개씩/기존 route·빈 native root를 확인했다.
Spark 서비스2개를 정상 재시작하고 unit 파일/enable 및 RKE2 등 보호4unit을 보존했다.
이는 이전 GUI 세션 내용을 복원했다는 뜻이 아니다. GPU reset/driver/reboot는 하지 않았다.

공식 GET4/source6 독립 대조에서 원문92·Unknown6/보류180/청구0/GPU예약2·
중앙 Ready3/user-worker0·DB/PVC/권한/가드를 보존했다. 원래 source ID·키·epoch·Gap을
회전하거나 새 설치/중앙 rollout·회계 쓰기를 하지 않았다. 과거 Unknown의 원인을
전원 재기동으로 확정하거나 예약을 강제 해제하지 않는다.

## 제품에 반영한 범위

`runtime_startup_diagnostic.census_failure_locations`와 기존 host runtime의 오류 경로를
연결했다. 기존 `fault_locations` 형식은 유지하고, 해당하는 실패가 있을 때만
별도 `census_failure_locations`를 stderr의 기존 무권위 진단에 넣는다.

고정 제품 code object의 실제 identity만 인정한다. 각 행은 `component`, `line`,
`error_kind`뿐이다. 오류 종류는 `missing-entry`, `permission-denied`, `os-error`,
`product-check-or-other`로 한정한다. 외부 subclass를 기본 OS 오류로 분류하지 않는다.
PID/FD/경로/예외 문구·errno·args·locals/자격·관측 원문은 출력하지 않는다.
context16/traceback32/결과8 상한·순환 차단·외부 attribute/metaclass 미호출을 유지하며,
동일해 보이는 복제 code object는 출처가 아니다.

진단 자체나 stderr 전송이 실패해도 기존 Owned abort를 계속한다. 새 재시도·허용 목록·
회계기·예약 해제 경로를 만들지 않았고 실제 FD/VMA/task 검사나 strict 반환/observer 경로도
완화하지 않았다. 이 제품 보정은 로컬 구현이며 **현재 클러스터에는 아직 미배포**다.
실제 실패 원인은 먼저 실행한2611 설치본에서 private 자기 스레드 계측으로 분리한 것이다.

## 시험과 오류 기록

최종 관련17전체파일 **1,007수집/1,007실행/1,007통과·새 제품23**이다. 이 중
제품 TEST999/비공개 운영자 진단 TEST8이며 후자는 실제 GPU 시험이 아니다.
별도collect1,007/실행0/동일 JUnit ID·실패/오류/skip/중복/잔여PG0·362.07초·경고2다.
관련24 SHA·Ruff check/format4/mypy2를 확인했다. 구현 전 소스의969/운영자8과 초기 선택
결과는 최종에 합산하지 않는다. 기반4,802 SHA를 고정했고 변경 대상 외 파일은 보존했다.
이번 현재 프로젝트 전체 수집/전수는0이며 보존35DB 접근0·로컬 fixture는 새/tmp만 사용했다.
합성 FD 두 cut/보호 identity/task add·remove·birth·cgroup 변경, 감춘 예외 context·순환·
긴 chain·외부 code 복제·hostile 속성/metaclass, CLI 진단 오류/전송 오류 후 Owned 정리와
기존 실제 CPU/pidfd·유실/경쟁/재시작 회귀를 포함한다. 합성 양성은 GPU 권위가 아니다.

사전 RO 준비 wrapper의 마지막 로컬 `scope.json` O_EXCL 충돌1은 이미 끝난 결과를
독립 대조하고 보존했다. 실제 준비나 owner 시작을 재전송하지 않았다. private 진단 TEST의
누락 import 때문에 난 초기7실패/1통과와 복제 함수 TEST의 keyword-only 기본값 누락으로 난
선택67통과/1실패도 별도 보존하며, 최종 통과 수에 가산하지 않는다. 제품 검사 완화는 없다.

## 다음 필수 구현·실제 시험

P1-O3/R2의 바로 다음은 **관측 경쟁 조건 보정**이다. 이번 오류 진단만 별도 재설치한 뒤
동일 실패를 반복하는 단계를 만들지 않는다. 변경 없는 FIRST/source CAS/중앙 정렬도 반복하지 않는다.

기존 `/proc` 이름 열거→stat 사이 소실을 숨기지 않으면서 커널이 보유한 file/task 참조로
메타데이터를 읽는 방법을 구현·검증한다. Linux의
[BPF iterator](https://docs.kernel.org/bpf/bpf_iterators.html)는 후보이며 아직 구현/장착하지 않았다.
완전 스트림·상한·종료/잘림·원래 task birth/cgroup·공유/비공유 FD table의 coverage를
검증해야 한다. EOF나 TID 필터의 빈 결과만으로 완전 관측을 선언하지 않는다.
정상 프로세스 변동을 다루더라도 누락·권한 오류/PID 재사용을 양성으로 바꾸거나
retry-until-green·RKE2 중지·GPU FD 복제/임의 whitelist로 우회하지 않는다.

새 host 관측을 실제 사용할 때에는 read-triggered iterator의 kernel load/JIT/link 수명과
기존 probe/CAP 승인 범위를 구체적으로 대조한다. 파일 내용/커널 포인터·자격을 내보내지 않고
자기 FD/link만 정리하며, 새 장치 open·GPU 계산/reset·서비스 변경·물리 권위를 만들지 않는다.
현재의 독립 allocation/fence/반환 심사는 대체하지 않는다.

이후 같은 원래 native/독립 반환 인계·실제 실패/경쟁/재시작→적격 GPU/LWS/NRI/raw/archive/
headACK/current·기존 중앙 비영 usage/release·원장/Credit·다중노드→동일 설치P2→P3/RC와
최종 전수를 수행한다. 추가 GPU/클러스터·반복 승인·선택 기능은 새 필수 조건이 아니다.
첫 배포판은 미완료이며 로컬 진단 수용을 실제 GPU/반환/정산 수용으로 표시하지 않는다.
