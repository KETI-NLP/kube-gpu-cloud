# Spark 정상 quiesce·기존 RM 진단·서비스 원복 실제 수용

기준 `67b121c` / schema064 / 배포 image f542c21e. [검증](../evidence/spark-headless-quiesce-acceptance-2026-10-23.json). 사용자가 **“지금 당장 당연히 중지할 수 있지. 계속 개발 진행해.”**라고 답해 [직전 유지보수 창](p1-current-admission-boundary.md)의 gdm/Ollama 중지 대기를 해소했다. 이번은 실제 운영 검증·기존 회귀/문서 증분이며 생산/TEST 구현 변경0이다.

## 범위와 실제 실행

Spark node UID/boot740756ad, 기존 toolkit helper Pod UID5a209c69·DaemonSet UID·hostPID·이미지/실제 containerID/restart·RO `/host` mount·현재 subject/exec 권한을 전후 확인했다. SSH의 비대화형 sudo는 password required였으므로 비밀번호를 요구하거나 저장하지 않고 **이미 승인된 기존 root helper**를 사용했다. 새 Pod/RBAC/CAP/mount/sysctl·host 설치/설정 파일은 만들지 않았다.

현재 active 상태와 unit 경로/enable 상태를 기록한 뒤 `gdm.service`와 `ollama.service`만 systemd 정상 stop1회/두 unit으로 중지했다. 두 unit의 inactive/MainPID0을 SSH로 별도 읽었다. RKE2/docker/containerd는 active/원래 PID/상태가 같았다. PID kill·disable/mask·drain·재부팅·GPU reset·driver/firmware 교체0이다.

| 단계 | graphics 목록 | gdm/Ollama | 기존 RM 진단 |
| --- | ---: | --- | --- |
| 중지 전 | Xorg/gnome-shell 2행 | active/active | 실행 전 |
| 정상 중지 후 | 0행 | inactive/inactive | 사용자 client4·계측 memory6필드 모두0 |
| 정상 원복 후 | graphics2행 | active/active | 자기 metadata session 종료 확인 |

원복은 finally에서 현재 boot/helper/권한을 재확인하고 원래 active였던 inactive unit만 정상 start1회/두 unit으로 수행했다. 양 서비스 active/running·원래 unit 경로/enable 상태를 검증했다. 이전 GUI 로그인 세션 내용까지 복원했다는 의미는 아니다. 중지·진단·원복의 원래 process는 각각 terminal0이며 응답 유실을 가정한 재발행0이다. 중지/시작은 systemd 운영 호출이며 DB CAS라고 주장하지 않는다.

## 진단의 의미와 한계

현재 고정 소스의 기존 `gpu-platform-rm-user-client-probe/v1`을 사용했다. 전달 packet SHA와 원래 모듈 bytes를 독립 재구성/대조했고 root·같은 PID/thread/boot·두 unit inactive를 매 RM 호출 전후 재검사했다. 기존 별도 진단 profile의 정확한580.178.04/GB10·단일 비분할 GPU·정상 장치 접근을 유지했다. temporary root/device/subdevice metadata handle만 만들고 같은 자기 root/FD를 정리했다. 사용자 channel/VA/compute/memory 할당·setter/reset·타 client 해제0이다.

사용자 client4에는 관찰자의 metadata client도 포함된다. memory0·자기 session 종료는 **internal/kernel client·backing·FD/VMA·전체 GPU 물리 반환·미래 실행 차단·중앙 회계 권위가 아니다.** 이 결과를 NVML ALL/v1이나 원래 S1로 바꾸지 않았고 새 source/key/epoch·과거 Gap/Close 복원·기존 Unknown 해제0이다. GPU가 물리적으로 비었다고 선언하지 않는다.

ABI 추가 검토에서 [NVIDIA 공개 header](https://github.com/NVIDIA/go-nvml/blob/main/pkg/nvml/nvml.h)의 `NVML_PROCESS_MODE_ALL=3`과 detail/list 필드 선언을 확인했다. 이 최신 공개 선언 대조는 현재580의 지원이나 실제 ALL 호출 성공 증거가 아니다. 임의 mode 교체·compute/graphics 합집합 fallback·추가 driver 교체를 하지 않았다. **이번 headless 실제 진단은 RM profile이며 NVML ALL 재수용은 아니다.**

## 제품·DB·스토리지 보존

제품4 UID/spec/Ready·공유 Secret/완료 runtime 이력과 DB UID06a7eb90을 유지했다. Rancher Ready4·Longhorn6 attached/WS1/degraded는 전후 같고 PDB·replica 목표/내용·DB/PVC를 변경하지 않았다. 정상 서비스 정지/시작의 부수적인 OS 로그·캐시 변경까지 없다고 주장하지 않는다.

서비스 원복 뒤 원래 pilot에 TLS verify-full READ ONLY/repeatable-read로 접속해 **149객체 지문6157d169 일치**를 확인했다. Unknown hold1/180µCredit·tenant uncertain=true·중앙 관측/usage/settlement/ledger0이 그대로다. 자격은 메모리에만 사용했고 원문/dump 반출·DB/회계 쓰기0이다. 자기 SSH 운송은 정상 종료0이다. 보존35DB를 시작/읽기/migrate하지 않았다.

## 회귀·검토

고정 source4029의 기존4파일 **160수집/160실행/160통과**·480phase·JUnit196.095초·fail/error/skip0·원래 pytest/driver exit0·전후 source 동일·새 `/tmp` PG 종료다. 신규 시험0이며 직전20/과거140·전체 회귀를 합산하지 않는다. 경고3은 기존 FastAPI/Starlette 두 종류와 기존 multi-thread 이후 fork 시험의 Python 경고다. 경고 억제/조건 완화0이다.

대상은 `test_runtime_rm_client_probe.py`, `test_runtime_first_driver_probe.py`, `test_runtime_gpu_driver.py`, `test_runtime_gpu_physical_fact.py`다. metadata cleanup·current 상실/응답 유실·격리 child/재시작·32경쟁자·잘못된 원문/물리 fact 거절을 기존 시험으로 회귀한다. emulator/TEST ELF/로컬 CPU/DB 양성을 실제 GPU authority로 합산하지 않는다. 전체 수집/실행0이다. 감사253참조와 직전78/도구161을 봉인·보존했고 SQL001..064/uv.lock·원본11/동결45·역사적 서명을 유지한다.

## 다음 개발·시험

**완료한 gdm/Ollama 승인·중지·원복과 이번 RM 진단을 다시 승인 대기/동일 반복 작업으로 등록하지 않는다.** 또 다른 driver 업그레이드나 전체 노드 재부팅을 다음 작업으로 추정하지 않는다.

다음 필수는 P1-O3/R2의 **동일 실제 실행에 대한 독립 allocation/inventory/end/fence·host FD/VMA 적격성 및 전향적 S1/custody**다. 원래 signed Close/live FD가 없는580의 Unknown을 이번 진단으로 해결할 수 없으며, 재개에는 원래 적격 입력 또는 구체적인 재진입/물리·제어·예산 위험 분리와 수용 범위 결정이 필요하다. 서비스 중지 승인을 새 설치/tenant·DB/과거 자격 철회 승인으로 확대하지 않는다.

그 뒤 같은 실행의 실제 LWS/GPU·원문/headACK/retransmission/current·기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드/진척·ETA/중지/drain, 동일 수용 설치의 P2 공식 사용자 여정과 P3 운영 공동 복구/동시·in-flight/최종 전체 회귀·runbook/RC를 완결한다. **첫 배포판은 미완료**다.
