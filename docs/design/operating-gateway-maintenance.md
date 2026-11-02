# 활성 gateway의 CPU 유지보수 전환·생성 조건 분리

2026-11-02 · 기반 `92e9ca55` · v0.829 후속 / schema066.
[검증](../evidence/operating-gateway-maintenance-2026-11-02.json) ·
[동일 노드 유지보수 계획](operating-same-node-maintenance.md).

## 실제로 진행을 막던 조건과 수정

같은 개발 전용 클러스터에서 admission 가드2개·기존 활성 gateway 두 Pod·완료 CAS5·원래
CREATE/설정 이력을 확인했다. 새 GPU나 더 높은 kubeconfig가 필요한 문제가 아니었다.
실제 중지 전 읽기 전용 준비가 다음 두 조건에서 각각 거절됐다.

1. `GatewayScopeDestinationsScopeGroupActive`: 새 실행 영역 연결의 활성 그룹0 조건을
   CPU 소비자 중지에도 적용했다. 기존 Unknown이 있어도 기존 제어면을 안전하게 중지하는
   작업은 가능해야 한다. 중지 전용 owner 조회만 분리했고 생성/재개 경로의 이 조건은 유지했다.
2. `LiveGatewayRecoveryConsumerCASLineageChanged`: 사용자 실행 이후 NetworkPolicy를 최초
   기동 정책과 비교했다. 실제 같은 UID의 정책 SHA `7896de8b...`는 기존 DB binding의 같은 group을
   `serving_gateway_network.policies`로 렌더한 결과와 일치했고, 초기 정책 SHA `100efa5b...`와 달랐다.
   더 넓은 네트워크 권한을 승인한 것이 아니다. CPU 중지 전용 경로에서는 그 정책을 수정하거나
   실행·재개 권한으로 쓰지 않으므로 원래 UID·생성 marker를 검증하고 정책 본문을 그대로 보존한다.

첫 두 준비는 Deployment/Pod 변경 전에 중단됐고 원래 계획 디렉터리가 비어 있음을 확인했다.
같은 디렉터리에 명시적으로 보정 준비를 수행했다. 무조건 재시도하거나 기존 조건을 전역 해제하지 않았다.
Unknown을 해제하지 않고도 독립적으로 가능한 구현·실제 유지보수를 진행한 결과다.

## 계약·구현

공개 CLI `scripts/pilot_gateway_maintenance.py`의 `prepare/step/verify`를 구현했다.
기존 recovery/activation CREATE 원장·role/TLS·현재 scope/승인/UID와 원래 두 CPU template을
고정한다. 기존 `guarded_cas_step`의 writer lock·directory pin·fsync intent·UID/RV CAS·불변 완료
기록·유실/no resend를 재사용한다. 새 회계기·상태 권위·환불·source 재등록은 없다.

준비는 기존 설정2개의 실제 UID/body와 activation 원장, 최종 catalog 소비자 신원·권한을 확인한다.
`ReadSession`은 현재 owner/승인/기한/원래 이력은 유지하되 활성 그룹 부재를 요구하지 않고,
변경 메서드는 항상 거절한다. 실제 `Session`만 두 Deployment의 replica1→0을 허용한다.
다른 image/config/spec·NetworkPolicy 변경·생성·재개 경로는 없다.
원래 `run_pilot_gateway_recovery.Session`의 생성·재개 조건은 유지했다.

모든 효과 전에 같은 admission 가드의 현재 정책 UID/spec·타입 검사와 원래 설정·scope를 재검사한다.
현재 활성 serving 명령은 원래 worker DB 역할의 TLS/READ ONLY transaction에서 확인해0이어야 한다.
다른 Pod UID로 교체되거나 완료된 중지가 원복되면 다음 효과를 거절한다.
중지 후 검증은 API/Pod 부재 외에 기존 trusted CPU-only 이미지/CRI/host procfs의 완전 census
두 번과 자기 두 DB 역할의 퇴역 Pod 주소 연결0을 요구한다. 제품 원래 API 등의 정상 연결은 중지하지 않는다.
이것은 CPU 소비자 검증이며 사용자 GPU·host root의 물리 반환/fence 권위가 아니다.

공유 CPU 관측과 원래 역할 TLS 연결 유지 코드를 기존 live adapter에서 재사용하도록 분리했다.
원래 `pilot_gateway_cpu.py` bytes/hash는 변경하지 않았다. 재실행은 같은 원래 계획/intent/UID로만
하며 불확실한 CAS를 재전송하지 않는다. 완료 receipt의 GPU/회계 권위는 항상 false다.

## 실제 결과·현재 운영 상태

명시 계획 SHA `c574f0f79cfb9680614606017a44216b0cf3c12da92071f4b33795362191910a`로
같은 gateway namespace `gpu-platform-serving-gateway-v0829-r2`의 두 Deployment만 전환했다.

- API UID `b872c04e-52e6-4252-aaba-e281fdec9800`: CAS1·replica0.
- worker UID `2de0c9c3-a381-496c-9be4-57094a259af3`: CAS1·replica0.
- 원래 Pod2의 전체 호스트 CPU cgroup census 두 번은 각각587프로세스 스캔·대상0, CRI Ready다.
- 원래 `gp_api`·`gp_user_serving_worker` 역할의 퇴역 두 Pod 주소 DB 연결은 각각0이다.
  CA/SNI/실제 SSL/verify-full·READ ONLY·자기 역할 조건을 검증했다.
- 새 CLI 프로세스에서 각각 다시 실행해 추가 CAS0을 확인했다. gateway Pod0·두 설정/정책/권한은 보존했다.

현재 **gateway API/worker는 유지보수를 위해 중지 상태**다. 해당 gateway 서비스는 사용할 수 없다.
제품 원래 API·scope-worker·DB/PVC와 기존 central user-worker replica0는 유지한다.
admission 가드2개도 계속 유지하므로 새 GPU/scoped Pod를 발행하지 않는다.
Node/driver/서비스·GPU reset/계산·source/key/epoch·업무 DB/원장/회계 변경0이다.

최종 원래 API의 공식 CLI GET4/4, Unknown6/예약 활성·보류180/청구0·각 quota GPU2,
원래 보관92파일 SHA를 확인했다. 현재 NetworkPolicy는 실제 같은 group의 정상 렌더 결과 그대로다.
두 CPU 소비자 종료를 GPU 물리 반환이나 과거 Unknown의 정산 근거로 제출하지 않았다.
원래 `/tmp/gpgatewaymaintenance.dcw6ke_y`와 같은 SHA의 `retained-maintenance` 보존본을 남겼다.
보존본을 자동으로 새 custody로 채택하거나 옛 gateway/central replica1을 자동 복구하지 않는다.

## 시험·실패·보존

같은4,751파일 SHA에서 겹치지 않는 관련11전체파일 **440수집/440실행/440통과·신규27**이다.
두 원래 실행은5파일185와6파일255로 각각 exit0·소스 SHA 불변·실패/오류/skip/임시PG0이다.
별도 collect-only는440수집/실제 실행0이며 최종 통과에 더하지 않는다.
Ruff check/format6·mypy3(import 추적 제외) 통과·중복0·audit116참조/직전66참조를 검증했다.
계획 변조·현재 권한/승인/가드/설정/Pod UID·완료 상태 원복·디렉터리 교체·동시 writer·CAS 전후
유실/재시작/no resend·CPU/DB 잔존·원래 생성 거절과 중지 전용 조회의 분리·읽기 전용 어댑터의
변경 거절·post-launch 정책의 비권위성을 시험했다. 로컬 TLS/PG/pidfd와 합성 Kubernetes이며 GPU 양성은 아니다.

첫 기본 venv는 `os.pidfd_open` 미제공으로 수집 오류였다. 기존 trusted Python으로 조건을 유지했다.
소켓 제한 환경의 원래 실행 중단(exit130), 잘못된 TEST namespace/CN 길이와 writer-lock 예외 모형
오류(중간22통과/1실패)는 최종에 합산하지 않는다. 공유 fixture는 실제 namespace 접두사와 원래
FQDN SAN을 유지하고 짧은 TEST CN을 추가했다. 새 scoped 조건의 선택2통과도 별도 미가산이다.
실제 첫 두 준비 거절은 해당 원인/영향0으로 기록했고 보정 전 실패를 성공으로 소급하지 않았다.

현재 프로젝트 전체 수집/전수0·옛33,847은 `6ead2f77` 이력이다. 중앙933/3ab·SQL001..066·uv.lock·
원본11·동결45·보존35DB를 보존했다. 기존 DB 기동/migrate·GPU image/runtime 변경0이다.

## 다음 개발·시험

다음 필수 **P1-O3/R2 동일 노드 실제 실행 권한 인계**는, 중지된 기존 소비자의 현재 실행 권한과
host/native 소유 경계를 대조하고 불필요해진 scoped 권한의 원래 UID 철회·거절 검증 및
실제 prospective physical/native gate를 수용하는 것이다. 이 CPU 중지/Pod0만으로 새 GPU 실행을
발행하거나 옛 Unknown을 해제하지 않는다. 정상 source/boot/권한/예산·분리 수용 세대에서 실제
GPU/LWS/NRI/raw/archive/headACK/current·유실/재전송/재시작·독립 심사·기존 비영 원자 정산/claim·
다중노드→동일P2 공식 사용자 여정→P3 장애/복구/RPO·RTO/runbook/고정 RC 전수가 남았다.
추가 GPU/H200/클러스터는 필수 조건이 아니며 첫 배포판은 아직 미완료다.
