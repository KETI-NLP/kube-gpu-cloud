# v0.629 — 580 API 호환성 재검증과 DGX Spark 공식 업데이트 경로

기준 `224a00e` / schema062. 사용자는 현재580에서 다른 원인을 먼저 확인하고, 해결할 수 없으면 NVIDIA Spark 공식 방법으로 업데이트하도록 요청했다. 사용자가 직접 root 터미널에서 유지보수 명령을 실행할 수 있다고 확인했으므로 계정/비밀번호 공유나 광역 NOPASSWD 변경은 필요하지 않다. [실제 진단 증거](../evidence/spark-official-update-compatibility-v0629-2026-10-14.json). **과거의 generic610 강제 교체 준비를 현재 필수 작업으로 이어가지 않는다.**

## 실제 ABI·라이브러리·mode 비교

같은 cluster/node UID/boot·기존 RO helper/현재 권한을 확인한 뒤 두 노드에서 metadata API만 호출했다. 실제로 로드된 단일 NVML 파일의 root 소유/권한·ELF·전후 hash·driver/NVML 버전·패키지 소유자를 확인했다. Spark는 NVIDIA_DGX_Spark/DGX OS7.2.3, ARM64/GB10/580.95.05이며 GDM은 여전히 active다. 다른 노드는 x86_64/TITAN RTX/610.43.02다. 두 GPU 모두 NVIDIA이며 AMD64는 CPU 아키텍처 표기다.

| 실제 대상 | compute0 | graphics1 | MPS2 | ALL3 | 잘못된 mode4 대조 |
| --- | --- | --- | --- | --- | --- |
| Spark/580.95.05 | 0 | 0 | 0 | 2 | 2 |
| workstation1/610.43.02 | 0 | 0 | 0 | 0 | 2 |

오류2는 NVIDIA의 Invalid Argument다. Spark에서 kernel·패키지·실제 loaded library 모두580.95.05로 일치하며 다른 버전 라이브러리 혼용은 발견하지 못했다. pointer8/Process32/Detail24 및 각 필드 offset도 동일하다. 정확한 NVIDIA580.95.05 및580.159.03 공개 헤더를 **실제 Spark GCC syntax-only**에 넣었을 때 layout/version 검사는 둘 다 성공했다. 두 헤더 모두 ALL enum은 없어 해당 enum compile은 예상대로 거절됐다. 현재 공개 최신 헤더에는 ALL=3이 있다.

따라서 기본 ARM64 ABI/정렬 오류나 단순 library/kernel mismatch보다 **현재 플랫폼의 ALL 요구와 해당580 API 계약 사이의 호환성 차이**라는 근거가 강하다. 두 GPU/CPU/드라이버가 동시에 다르므로 ARM·GB10 관련 모든 결함을 배제한 완전한 인과 실험은 아니다. 헤더의 enum 부재만으로 새580 runtime의 실제 ALL 결과를 단정하지도 않는다. 부분 모드들의 합을 완전 inventory/fence/물리 반환으로 승격하지 않으며 현재 실패 차단은 유지한다. init/shutdown은 양쪽0이고 GPU 사용자 프로그램/할당/반환·회계 변경은 없다.

정확한 공개 소스: [580.95.05 헤더](https://raw.githubusercontent.com/NVIDIA/nvidia-settings/580.95.05/src/nvml.h), [580.159.03 헤더](https://raw.githubusercontent.com/NVIDIA/nvidia-settings/580.159.03/src/nvml.h), [현재 헤더](https://raw.githubusercontent.com/NVIDIA/go-nvml/main/pkg/nvml/nvml.h). private 원문/SHA를 고정했으며 현재 main은 조회 시점의 자료이지 영구 버전 식별자가 아니다.

## 공식 Spark 방법과 기존610안의 정정

[NVIDIA Spark 업데이트 안내](https://docs.nvidia.com/dgx/dgx-spark/os-and-component-update.html)는 Founders Edition에서 DGX Dashboard를 우선 권장하고 다음 CLI 대안을 제시한다. 전원·작업 저장·백업/복구·유지보수 창을 먼저 갖춘다. 아래는 **공식 순서의 참고 기록이지 지금 일괄 실행하라는 명령이 아니다.**

```bash
sudo apt update
sudo apt dist-upgrade
sudo fwupdmgr refresh
sudo fwupdmgr upgrade
sudo reboot
```

[공식 release notes](https://docs.nvidia.com/dgx/dgx-spark/release-notes.html)의 조회 시점 기준은 DGX OS7.5.0/driver580.159.03/kernel6.17이다. 일반 CUDA 저장소의610 후보가 Spark의 공식 권장 driver라는 뜻이 아니다. 공식580.159.03 헤더에도 ALL이 없으므로 **공식 업데이트가 현재 ALL 문제를 해결한다고 보장하지 않는다.** 정상적인 지원 스택 갱신과 플랫폼 관측 계약의 적합성 검증은 별개다. Dashboard는 장치 유지보수 도구이며 제품에 웹 UI를 추가하는 것이 아니다.

현재 cache의 `apt-get --simulate dist-upgrade`는 exit0이며 **Inst570/Remv2/Conf570=1,142개 계획 작업**이다. 1,142개 고유 패키지를 뜻하지 않는다. driver는580.159.03으로 남으며 kernel6.17·컨테이너 도구·많은 OS 구성도 바뀐다. 제거2에는 현재6.11의 factory +1000 NVIDIA module 패키지가 포함된다. 모의 계산은 실제 postinst/서비스 재시작/firmware/boot 성공이 아니다. apt 목록을 아직 갱신하지 않았으므로 최신 적용 계획도 아니다.

이번 GET에서도 Longhorn6개 모두 workstation1 attached/degraded이고 실행 replica는 workstation1 6·Spark6·미배치5다. Spark 배치47/Running42와 기존 Rancher Ready4/원래 WS1 replica를 확인했다. 이 상태를 무시한 즉시 reboot·강제 drain·replica 축소는 하지 않는다. metadata만으로 장애 중 가용성이나 실제 원복을 수용하지 않는다.

범용610을 강제 선택하거나 `.run` 설치·새 저장소·무조건 `-y`·과거 firmware/kernel receipt 재사용으로 우회하지 않는다. 최신 목록/시뮬레이션을 사용자 root 터미널에서 먼저 실행하도록 요청했다. 이는 패키지 metadata 갱신/계획 확인 단계이며 실제 설치·firmware·reboot를 아직 실행한 것은 아니다.

## 적용 순서·원복·다음 필수 작업

1. 사용자 root 터미널에서 `apt update`, `apt-get -s dist-upgrade`를 실행해 최신 변경 요약과 드라이버/커널 후보·오류를 확인한다. 이 요청을 일반 유지보수 승인 재요청으로 취급하지 않는다. 자격이 포함된 저장소 URL은 출력/공유하지 않는다.
2. 새 실제 계획을 기존 승인과 대조한다. DB의 기존 private dump/로컬 복원 증거를 보존하고, 원문/key·quarantine 및 factory module의 **실제 root 원복**을 확보한다. 기존 관리 replica/Longhorn 상태·노드 업무·원격/현장 복구 접근을 적용 직전에 확인한다. v624의 degraded storage를 시간이 지났다는 이유로 정상으로 가정하지 않는다.
3. 같은 승인 창에서 공식 Dashboard 또는 공식 CLI 순서로 업데이트한다. 기존 observer RO mount를 remount/권한 우회하지 않는다. firmware 대상·전원·재부팅은 단계별 실제 상태로 확인하며 새 장애나 원복 부재 시 다음 효과를 중단한다. 아직 이 단계의 실행 증거는 없다.
4. 새 boot에서 kernel/driver/NVML·GPU operator/container runtime·Rancher/제품 TLS/DB/PVC·원문/key를 확인한다. 동일 ABI/mode 검사를 반복하고, ALL이 계속 불가하면 공식 스택을 넘어610을 강제하지 말고 별도 적격 독립 증거 경로/관측 계약을 검토한다. 불확실성을 성공·반환·과거 Unknown 해제로 바꾸지 않는다.
5. 이어 P1 실제 NRI/raw/headACK/current/GPU·독립 recovery/적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2/P3/RC·고정 source 전체 회귀다. old Unknown을 모두 해제하는 것이 완료 조건은 아니다.

## 검증 수준과 보존

이번은 실제 RO NVML/시뮬레이션과 공개 헤더의 실제 ARM64 compiler 검사다. compiler layout2 성공·enum2 예상 거절을 pytest4pass로 표시하지 않는다. 제품/시험 source1589 변경0·새 pytest 수집/실행/통과0/0/0·이번 전체0이며 v628159pass는 이전 실행 이력이다. 실제 API TLS/Ready4·DB/PVC/Secret/설치 hash·Rancher4/원래 WS1 replica·Unknown180/예약/exposure block을 GET 재확인했다. SQL001..062/uv.lock/원본11/동결/native/서명/과거 증거·보존35DB는 유지한다. 실제 apt update/install·GUI stop·firmware·reboot·GPU 프로그램·원장/Credit 변경은 아직 없다. 첫 배포판 미완료다.
