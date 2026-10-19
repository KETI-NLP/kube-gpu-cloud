# v0.788 — 공식 bootstrap의 명시 GPU 장치 view·최신 AMD64 실제 설치

P1-O3/R2-A의 공식 실행 경로에서 막히던 **CPU 설치자와 GPU bootstrap의 장치 접근 조건**을 분리했다. 제품 payload는 `99dde11`/v0.787/schema062의825파일이며, 개발 v0.788은 operator script2·시험1만 바꾼다. 실제 API/worker image는 **v0.718/Ready4**로 조회했고 rollout하지 않았다. 새 node 설치와 새 operator 코드, 기존 제품의 증거 수준을 합치지 않는다. [봉인 근거](../evidence/original-bootstrap-gpu-device-view-2026-10-20.json).

## 실제 원인과 이번 해결

같은 승인 전용 클러스터의 workstation1 UID/boot·610.43.02·기존 helper·현재 subject/권한을 확인했다. Spark의 정확한580 라이브러리는 ALL3 입력을 거절한다는 [기존 증거](current-arm-r580-mode-diagnosis.md)를 적용했으며 같은 ALL/OS 변경을 반복하지 않았다. WS1에 현재 전체 offline 설치물을 새 불변 경로로 설치한 뒤 다음을 독립 비교했다.

| 실행 환경 | 직접 확인한 결과 | 의미 |
| --- | --- | --- |
| CPU installer·기본 runtime | nvidia0/ctl/uvm/uvm-tools 네 open 모두 EPERM, NVML init999 | host bind mount만으로 장치 접근은 생기지 않음 |
| 기존 승인 helper·같은 새 설치 | 기존 공식 ALL mode3 성공·session 종료·FD복원 | 라이브러리/설치 자체의 실패와 구분 |
| 지정 GPU UUID·기존 nvidia RuntimeClass의 전용 holder | 같은 공식 ALL mode3 성공·current21·session 종료·FD복원 | 이 holder의 bootstrap 준비 조회 성공 |

세 번째 실행은 **GPU 커널/학습/추론·UVM 전 경로·원래 full factory·live 제품 source/S1·독립 allocation/end/fence·물리/비영 정산 수용이 아니다**. 장치 open 네 개를 새 holder에서 별도 전수 시험했다고 주장하지 않는다. ALL receipt의 quiescence/물리/실행/회계 권위는 false다. API404·Pod 종료·ACK·계획 marker로 이를 바꾸지 않는다.

## 계약과 구현

`scripts/runtime_installer_gpu_access.py`의 순수 `plan`은 이미 승인된 original holder spec·현재 RuntimeClass·actual GPU mapping에서 얻은 **단일 전체 UUID**를 받는다. `nvidia` 이름/handler와 UID, non-deleting·비-namespaced·추가 scheduling/overhead 없는 범위를 검사한다. 기존 CPU3 또는 이미 승인된 native13 capability 집합·Unconfined/RuntimeDefault·NNP/RO rootfs·hostPID·SA automount=false·Never와 원래 mounts/network/resource를 유지한다. Linux capability·host mount·RBAC를 자동 추가하지 않는다.

계획이 요청하는 변경은 runtimeClassName=nvidia, 지정 UUID의 `NVIDIA_VISIBLE_DEVICES`, `NVIDIA_DRIVER_CAPABILITIES=compute,utility`와 세 개의 식별 annotation뿐이다. [NVIDIA 공식 설명](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/docker-specialized.html)에 따른 runtime/device 요청이며 GPU allocation이나 접근 성공 증거가 아니다. all/index/다중 UUID/비정규 입력, 기존 다른 runtime·충돌 env·부분 marker·추가 cap/privileged/hostNetwork·GPU resource request/limit은 거절한다. MIG/IMEX/disable-require 등 허용한 두 변수 외의 명시 NVIDIA_* 제어도 거절한다. 같은 계획의 재호출은 입력을 바꾸지 않는다. 일반 tenant API에 이 경로를 노출하거나 사용자 환경변수 제한을 풀지 않는다. image 자체의 승인을 대신하지 않으며 기존 승인 imageID를 사용한다.

`OriginalInstallerTransport`는 선택한 계획에만 `read_gpu_runtime_class`를 요구하고 원래 policy pin에 같은 callback identity를 결속한다. 현재 exact Pod UID/spec/image/restart를 검사한 뒤 현재 RuntimeClass UID/handler·계획 env/marker를 다시 대조한다. launch의 기존 current→SSAR→current 순서 안에서 검사하므로 class 교체/철회/handler 변경·SSAR 경합·callback 교체는 Popen/launch intent 이전에 거절된다. CPU-only 호출은 그대로다. 원래 단회 기동·불확실 수명·holder.json/launch-intent·기존 native current/S1/CAS·중앙 usage/release·원장·Credit을 유지하며 새 상태 권위/회계기를 만들지 않는다.

운영 caller는 실제 mapping/RuntimeClass를 읽어 계획하고 기존 승인 생성 절차로 Pod를 만든 뒤 **원래 응답 UID와 actual admitted spec/imageID**를 보유한다. 그 원본과 현재 RuntimeClass reader로 transport를 구성하고 기존 `OriginalInstallerStartup`을 사용한다. 이번 actual에서는 transport의 현재 readback까지만 검증했으며 native launch는 시도하지 않았다. marker나 callback 반환이 source/권한·실행 Ready를 대신하지 않는다.

## 실제 설치·영향·보존

현재 package payload에 결속한 fresh wheel7/native ELF3·잠금 의존31을 offline으로 빌드했다. tools161/upstream1409/native inputs38·lock export를 검증했다. capsule143,861,760byte SHA `32f496a5000086daef054ad23bc2cca0776e39a778613ee48d776c57c1ef365c`, manifest SHA `759daa536c97db877c027691665281f8573e26c18a191d48b88c7901c405bcb0`다. operator-only script 변경 뒤에도 package payload825/native38은 같으므로 불필요한 재빌드를 하지 않았다.

새 설치는 `/var/lib/gpu-platform/runtime-pilot-0054fe1c80da3149c4d299e9885e0a34`다. 기존28개 prefix는 보존했다. 원래 installer Pod의 자기 emptyDir로 capsule/공식 installer만 전달하고 root-owned0700의 새 경로에 한 번 설치했다. credentials/key 포함0·local fresh CLI27과 실제 node CLI27·payload825/regular46 해시를 확인했다. 정리 뒤 기존 helper에서 다시825/46 전부 읽었고 선택 모듈12도 설치에서 import했다. read-only FIRST 입력 수집기는 현재 PID1/kubelet/endpoint·파일 pin을 얻고 닫았다. native-root/state/key는 생성되지 않았으며 **관측한 메타데이터는 다음 원래 native 수명 핸들이 아니다**.

실제 권한은 기존3cap·hostPID/Unconfined·RO host root/RW exact platform-parent·SA=false·deny-all 정책을 유지했다. 추가 차이는 **같은 지정 GPU의 compute/utility 장치 view 요청**이다. 새 privileged/hostNetwork·Linux capability·node/OS/driver·kubelet signal/config·서비스·platform hook·제품 rollout·DB/PVC·source/key/epoch·예약/정산 변경은0이다. NVIDIA runtime이 자기 새 Pod의 장치 접근을 구성한 것과 기존 platform root/member 정책 변경을 구분한다. 실제 native13 기동을 수용했다고 주장하지 않는다.

자기 Pod2/정책2를 알려진 UID 조건으로 정리하고 API 부재를 확인했다. 첫 GPU 정책 생성은 성공했으나 사적 matcher가 생략된 빈 배열을 거절해 원래 응답 UID가 저장되지 않았다. 현재 exact deny-all spec/UID를 GET으로 대조한 **정리·후속 Pod 생성용 식별**이며 원래 생성 receipt/native/source custody는 아니다. 정책 POST는 반복하지 않았고 Pod는 최초 생성 전에 없음을 확인한 뒤 한 번 생성·UID를 의미 검사 전에 보존했다. 이 한계를 원문에 남긴다.

host에는 자기 staging **빈 underlay 두 곳을 남겼다**. helper view에서 root-owned/비-mount/empty를 직접 확인했다. 이를 지우려 새 cleanup Pod를 만들지 않았다. API 부재를 emptyDir의 안전 삭제나 GPU 반환으로 해석하지 않는다. 원문·새 prefix와 기존28개 설치는 보존했고 제품718/Ready4를 조회했다. 제품 프로세스의 평소 DB 연결이 없다는 뜻은 아니며 **이번 도구의 DB/Secret/예약/정산 접근·변경이0**이다.

## 시험·실패·감사와 다음

실제 실행 뒤 검토에서 미허용 NVIDIA_* 제어 거부를 추가했다. 실제로 사용한 Pod에는 두 허용 변수만 있었고, 최종 계획의 출력과 실제 요청은 동일하며 archived admitted spec도 최종 계약에 맞음을 확인했다. 이는 **최종 코드의 새 live 현재성/기동 검증이 아니라 보존 입력의 동등성 검사**다. ALL probe/설치 payload·transport source는 그대로다. 보강 전 actual 원문657개와205통과는 불변 보존하며 최신 소스 통과에 합산하지 않는다.

최종 고정 source1912에서 관련6파일 **211수집/실행/통과·신규55·경고2·실패/오류/skip0**다. collection/JUnit exact·전후 source SHA·정적5exit0을 확인했다. 첫 준비는61통과/1실패로, 숫자만 있는 UUID를 upper()해도 값이 같다는 잘못된 TEST 기대였다. mypy namespace recipe 실패도 `--explicit-package-bases`로 바로잡았다. 이번 전체 프로젝트 수집/실행은0이며 이전 소스의24,344 수집을 최신 전수로 표시하지 않는다.

CPU Pod init999와 실제 네 EPERM, 사적 NP matcher/생성 전 Ready 조회/기존 exclusive 출력 label 충돌 및 staging 부재를 기대한 두 사적 post-check 실패를 모두 보존했다. 최종에는 해당 경로의 실제 empty 상태를 확인했으며 제품 검증을 약화하지 않았다. 생산 source를 reader 실행 중 바꾸거나 살아 있는 시험을 중단/재시작하지 않았다. actual 사적 root `/tmp/gp788-official.MauGCE2i`의657원문/audit `76adfe96`/result `f03c5e0b`와, 최종 검토 root `/tmp/gp788-review.pnGbRlAY`의22원문/audit `7b6fa46d`/result `d29ed27a`를 각각 봉인했다. 옛 원문272·SQL001..062/uv.lock/원본11/동결45 불변·자기 live 시험/전송0·DB35 I/O0·Unknown/Credit/slot 강제 해제0이다. 검토/커밋/main clean은 최종 root의 review/postcommit 근거를 따른다.

**다음 P1-O3/R2-A:** 이번 설치를 다시 공급하거나 같은 ALL 시험을 반복하지 않고, 원래 **native13 공식 bootstrap/manager/primary/Create·anchor·Start/exit·재시작·live source/S1**를 수용한다. scope/source 자격은 현재 공식 절차로 검증하고 과거 metadata/PID/서명/Gap을 채택하지 않는다. 독립 allocation/end/fence·전체 FD/VMA/위임·지원 inventory/지연 완료, 같은 사용자 LWS의 기존 중앙 **비영 정산·지원 다중노드 → 동일 설치P2 API/CLI/worker 여정 → 고정P3/RC·안정 source 최종 전수**가 남는다. Spark580의 ALL 우회/부분 fallback·Unknown 소급·새 source/project 우회·선택 확대0·**첫 배포판 미완료**다.
