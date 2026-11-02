# 실제 원래 owner의 장착 전 검사와 Owned 정리

2026-11-02 · 기반 `83ad26ad` · v0.829 후속 / schema066.
[검증](../evidence/native-owner-preflight-2026-11-02.json).

## 설치를 반복하지 않고 수행한 실제 검증

현재933/0e14·source5를 유지하고 기존 설치 API를 조합한 private 운영자 통합 시험을 했다.
새 원래 creator/daemon owner와 원래 PID1/root/parent·인프라3개의 실제 핸들을 확보해
설치된 `preflight_host_fds`를 각 노드에서1회 호출했다. 저장된 Ready·닫힌 FD를 채택하거나
GPUNode/permission을 fixture로 대체하지 않았다. 공식 사용자 CLI 전체 여정 수용은 아니다.

원래 만료 WorkloadBinding·Pod/attempt 계획은 변경 없는 pre-CID metadata lease 입력일 뿐이다.
deadline/expiry·Unknown을 바꾸지 않았고 새 admission/사용자 권한·source 증거로 사용하지 않았다.
현재 운영자 bootstrap 권한으로 metadata parent/creator/containerd만 시작했다.

| 실제 호출 | 결과 | 확인한 거절 위치 | 함수 전체 시간 |
| --- | --- | --- | ---: |
| workstation1 | 거절 | host task inventory 마지막 `/proc` 집합 불일치 | 67,527ms |
| spark-6bd6 | 거절 | 인프라 밖 PID2555의 NVIDIA `195:255` FD | 16,860ms |

이 시간에는 원래 current/인프라 재검사와 IO가 포함된다. 순수 FD/VMA sweep 비용이나
실제 GPU 실행 시간으로 해석하지 않는다. W1에서 대기 중 시행한 RO 프로세스 진단도 새
프로세스를 만들므로 census에 영향을 줄 수 있다. 진단의 마지막 순회 PID를 원인으로
단정하지 않는다. Spark에서는 검사 중 추가 host 진단을 하지 않았다.

Spark 거절 뒤 별도 읽기는 같은 PID2555/start1131·cgroup을 앞뒤 확인했다. 실행 파일/comm은
Xorg, cgroup은 `/user.slice/user-126.slice/session-c1.scope`, FD50개 중 보호 장치195:255/0/254를
보유했다. 인자/환경/메모리·장치 내용은 읽지 않았다. 이를 인프라 허용 목록에 추가하지 않았다.

두 호출 모두 검사 전후 원래 journal 동일·root installer slot 없음/GPU claim0이었다.
원래 infrastructure를 닫아 current 거절을 확인한 뒤 metadata daemon stop/exit0·기존 Owned
parent JobRemoved(done)·자기 Memory 자격 제거·원래 Pod/NetworkPolicy UID/RV 정리를 수행했다.
별도 helper가 같은 S1, 원래 PID/start·unit/cgroup 부재, Memory mount/자격 부재, 빈 native root,
기존 kubelet route와 먼저 끝난 오류 이력/로그 보존을 대조했다. **거절2/허용0이며 GPU 성공이 아니다.**

## private 실패와 복구를 성공 수와 분리

초기 RO 준비 래퍼의 qualified 경로·기본 저장 목적지 참조 오류2가 있었다. 이번에 새로 쓴
RO 영수증4개만 해시 확인 후 올바른 폴더로 보존 이동했고 기존477감사 참조는 덮어쓰지 않았다.
그 뒤 첫 W1 private runner가 문자열을 datetime 검사에 넘겨 census 전에 exit1이었다.
원래 daemon은 exit0/stop_requested이며 Unknown outcome이 없음을 같은 S1에서 확인했다.
현재 actor/UID·원래 PID/start를 대조하고 기존 공식 Owned 절차로 parent·자격·두 UID를 정리했다.
별도 helper로 완료를 확인한 다음에만 idle 로컬 caller를 중단했다.

시간 문자열의 명시적 datetime 변환만 고친 새 명시적 수명으로 실제 검사를 수행했다.
제품의 시각 검사·typed lease·권한을 완화하지 않았다. 이전 runner 코드는 원래 SHA로 보존했다.
도구 검토의 새 생성 전 거절2는 실제 미전송이었다. 살아 있는 새 터미널의 PID/start/TTY·자식0,
정확한 새 UID 대상 부재·create/launch intent0·quota0과 이전 Owned 정리를 RO 확인한 뒤
첫 생성이 허용됐다. 생성/기동 효과를 자동 재발행하거나 관측 timeout으로 재시작하지 않았다.
기존 증거 이름에 대한 O_EXCL 재쓰기 거절도 덮어쓰기나 실제 실행 성공으로 처리하지 않았다.

총 실제3수명은 원래 daemon exit0·parent done3/원래6UID 정리다. private runner는 정상2/오류1이며
실제 census 호출2/거절2·검사 전 오류1을 구분한다. 독립 terminal readback3/system quota0이다.
서비스 중지·GPU/BPF·reset/driver/reboot·새 source/키·DB/회계 쓰기는 없다.

## 현재 Unknown의 기존 복구 조건

현재 API `gp_api`/verify-full TLS·READ ONLY에서 같은 group을 다시 확인했다.
ApiAbsent·원래 LWS UID 있음·Create/Delete 모두 Done이며 운영 pin/return·allocation snapshot·
release fact 네 종류가 각각0이다. 이는 할당0/반환의 증명이 아니다. 기존 unissued 해제는
Pending·LWS UID 없음·Create 미발행을 요구하므로 해당하지 않고, 기존 운영 반환 심사는
원래 prospective pin과 allocation/return 원문을 요구한다. 새 pin으로 소급 채우지 않았다.

공식 CLI GET4·source5/옛401×4·원문92 SHA와 Unknown6/보류180/청구0/GPU예약2를 보존했다.
중앙/노드0e14·Ready3/user-worker0·gateway0/가드2·DB/PVC는 유지한다. 모든 과거 Unknown의
강제 해제를 완료 조건으로 만들지 않으며, 이번 부재·정리를 반환/정산 권위로 확대하지 않는다.

## 회귀와 다음 필수 작업

현재13전체파일 **922수집/922실행/922통과·신규0**·별도collect922/실행0/동일 ID·실패/오류/skip/
중복/잔여PG0·경고2·제품 source19/추적4795 SHA 고정이다. 직전895·이전 신규18은 미가산이다.
제품/script/TEST 변경0·이번 Ruff/mypy 미실행·현재 프로젝트 전체 수집/전수0이다.
로컬 TEST의 kernel/권한 양성·유실/32경쟁/재시작/Owned 복구는 실제 GPU 수용과 별개다.
audit129참조 SHA `0f97f7d1d6f28344c3dc1ae5fcd5b8f653d5fa2471389e896ecd0be4b3263d39`와
이전477참조를 유지하고 SQL001..066/uv.lock/원본11/동결45/보존35DB를 보존했다.

다음 P1-O3/R2는 [기존 Spark 정상 quiesce/원복 승인](spark-headless-quiesce-acceptance.md)을
현재 boot/helper/unit·Xorg 점유와 대조해 필요한 부분집합에 연결하는 것이다. 과거 RM 진단이나
전체 유지보수를 반복하지 않는다. W1은 추가 host 진단이 census를 교란하지 않도록 하고 원래
current를 포함한 검사 비용을 분리 계측한다. 새 reset/driver/reboot나 임의 Xorg whitelist는 없다.
이어 원래 native/독립 반환·실제 실패/경쟁/재시작→적격 GPU/LWS/NRI/raw/archive/headACK/current·
기존 중앙 비영 원자 정산/다중노드→동일P2 공식 사용자 여정→P3 복구/배포/RC를 수용한다.
첫 배포판은 미완료다.
