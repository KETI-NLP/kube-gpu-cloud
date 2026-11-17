# 정상 native 실행을 위한 SSH 권한 축소와 원래 pair 연결

2026-11-12 · 기반 `2cad40d9` · [현재 상태](status.md) · [검증](../evidence/native-ssh-pair-handoff-2026-11-12.json) ·
[직전 실제 GPU 없는 수명 수용](kubelet-ssh-actual-acceptance.md).

## 발견한 구현 공백과 범위

기존 native frame은 `GPU_ADMISSION_CAPS | execution_capabilities(NATIVE_IMAGES)`에 대해
effective/permitted/bounding 정확 일치·inheritable/ambient0·NoNewPrivs1을 요구한다.
기존 제한 Pod는 이 환경을 제공했지만, 새 SSH transport는 sudo root child를 그대로 실행했다.
따라서 root 로그인 성공만으로 정상 native 실행 조건이 맞는다고 볼 수 없다.
이는 **코드 경로의 불일치**를 발견한 것이며, 실제 root SSH capability 상태나 과거 실패의 정확한 원인을 소급 확인한 것은 아니다.

`runtime_native_child_envelope`을 SSH의 고정 native launcher 앞에 연결했다.
같은 원래 child가 private bootstrap을 읽기 전에 기존 설치 제품의 mask를 가져오며 새 권한 정책/사용자 mask는 없다.
root UID/GID·단일 thread·기존 E/P/B의 필요 권한 보유·커널 지원 bit를 먼저 검사한다.
이후 **자기 child만** NNP1, ambient0, 불필요한 bounding bit 제거, E/P 정확 mask·I0으로 줄이고 실제 `/proc` 결과를 대조한다.
권한 부족이나 부분 실패는 거절하며 획득/재기동/자동 재시도가 없다.
Linux의 bounding drop/NNP 의미는 [공식 man-pages](https://man7.org/linux/man-pages/man7/capabilities.7.html)와
[커널 문서](https://origin.kernel.org/doc/html/v5.15/userspace-api/no_new_privs.html)를 따른다.

SSH wrapper·기존 원문 store/응답 수명·기본 sudo-n·명시적 TTY 인증·GPU-free 진단 경로는 그대로다.
새 sudo/host policy·서비스/드라이버·RBAC·GPU reset은 없다. 원래 native의 정확 capability 검사도 완화하지 않았다.
READY는 root wrapper 확인이지 native 권한 축소·S1·GPU 수용 영수증이 아니다.

## 개인 연결 코드를 대체하는 원래 pair 어댑터

`runtime_operator_native_pair.OriginalOperatorNativePair`는 기존 SSH transport 두 개와 startup을
**같은 caller PID/thread**에 유지하고 기존 `FirstPilotDriver` 한 개만 생성한다.
생성 전 두 행의 목적지/키 metadata·host key/SSH hash·UID/boot/attempt·공통 cluster/namespace/실행 신원을 검증한다.
같은 호스트·노드·attempt의 중복, 기존 output 채택, 다른 thread·callback/reader/행/객체 교체는 거절한다.

각 `authenticate_next()`는 한 노드 단계만 진행한다. timeout은 같은 authentication gate/Popen만 이어 읽는다.
두 번째 인증이 실패해도 첫 번째 owner/원문은 그대로 보존하며 새 프로세스/자동 kill·환불은 없다.
양쪽 인증 뒤 다시 현재 권한을 검사하고 기존 driver로 두 packet 검증·송신·S1·admission·원래 운영 경로를 진행한다.
진단 session을 native startup으로 입양하거나 새 회계기를 만들지 않는다.

앞서 만든 진단용 `expected`에는 **관리자 kubeconfig 신원/진단 namespace**가 있다.
이를 실제 native 실행용 ServiceAccount/namespace로 그대로 재사용하면 안 된다.
`from_inputs()`는 현재 caller-owned native 선언의 target/attempt를 기존 transport scope와 대조한 후,
실행 namespace/UID와 executor subject만 해당 선언에서 바인딩한다. 입력 token/packet은 어댑터에 저장하지 않는다.
관리자 신원은 별도 `check_current(row)`가 현재 접속 자격으로 재검사하며 native token/현재 실행 권한은 기존 frame이 검증한다.
이 metadata 바인딩 자체가 인증·GPU/할당 권한이 되는 것은 아니다.

통합 호출 순서는 다음과 같다. 이는 개발 API 설명이며 실제 운영자 실행 명령/완성된 packet이 아니다.

```python
from scripts.check_original_ssh_control import Current

management = Current(management_plan_path, management_plan_sha256)
pair = OriginalOperatorNativePair.from_inputs(
    transport_rows, current_native_inputs_by_node_name,
    management.native_current, fresh_original_identity, existing_observer, evidence_directory,
)
# 호출자는 pair를 계속 보유한다. timeout이면 같은 authenticate_next만 이어 관측한다.
pair.authenticate_next()
pair.authenticate_next()
driver = pair.create_driver_once()
driver.bootstrap_pair_once(current_native_inputs_by_node_uid)
# 같은 driver의 observe_bootstrap → 원래 S1/admission/관측/운영 종료 경로를 사용한다.
```

2026-11-17 연결 보완: `Current` 자체를 위 callback에 전달하면 진단 행과 native 행의
namespace/subject/새 attempt가 달라 거절된다. `native_current`는 같은 노드·boot·설치·SSH
선언을 대조한 뒤 원래 관리 행으로 기존 현재성 검사를 수행한다. 새 native attempt는 허용하되
과거 SSH/FD를 채택하지 않는다. 실행 계정 인증·인가를 대신하지 않으며 실제 native frame에 남긴다.
[현재 연결 검증](../evidence/native-management-binding-2026-11-17.json)을 따른다.

## 검증 수준과 다음 실행

관련19전체파일 **668수집/668실행/668통과**·신규44부분집합·실패/오류/skip/중복0·경고2다.
pytest78.77초/runner79.71초이며 소스 pin은 실행 전후 동일하다. 새 `/tmp` PostgreSQL은 종료·제거했다.
Ruff/format5파일·mypy3모듈·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 확인했다.
초기 집중38/37·1실패는 기존 directory 거절의 TEST 예외형을 ValueError로 단언한 오류였고 실제 FileExistsError에 맞게 수정했다.
제품의 배타 생성/기존 output 보존을 완화하지 않았다. 중간662·직전624는 합산하지 않으며 전체 저장소 회귀는 미실행이다.

새 시험은 CPU Popen/pipe와 명시적 syscall model을 사용한다.
고정 native launcher의 축소→입력 순서, 기존 mask 일치·필요 권한/지원 bit/thread 사전 거절,
부분 실패·정확 사후 검사와 실제 비-root CPU child의 무변경 거절을 구분한다.
실제 root/노드에서 권한 축소·native/S1·GPU를 수행한 증거는 아니다.
pair 시험은 두 번째 인증 지연/실패·첫 owner 보존·단회 driver·첫 packet 전 두 번째 입력 오류 거절,
신원 분리·callback/thread/current 철회·기존 output 재사용 거절을 포함한다.

현재 실제 조회6건은 관리자 신원·지정 UID/boot/namespace와 양 노드 Ready metadata를 확인했다.
기존 두 새 SSH 접속 매개변수로 고정 wrapper/launcher compile을 통과했으며 largest argv는18,077바이트다.
**이 접속 기준점은 실행용 ServiceAccount/namespace가 바인딩된 완성 native packet이 아니다.**
SSH/sudo·자격 발급·host/서비스/GPU/실제 DB 변경·새 S1/예약은0이다. 완료한 수명 시험도 반복하지 않았다.

다음은 현재 Draft/profile/route·기존 observer/operating TLS·현재 노드 선언을 묶어 위 어댑터에 연결하는 것이다.
그 새 원래 수명에서 예약 전 S1→동일 사용자 LWS GPU/raw/headACK/end/fence·비영 중앙 정산을 실제 수용한다.
과거 packet/token/retired FD·진단 owner를 재생하지 않으며 기존 설치/source를 이유 없이 회전하지 않는다.
이후 남은 지원 P1→같은 설치 P2→P3/비영 복원·고정RC/최종 전체 회귀로 종료한다. 첫 배포판은 미완료다.
