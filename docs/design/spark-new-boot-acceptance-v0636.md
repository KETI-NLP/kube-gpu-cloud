# v0.636 — 실제 새boot/firmware3 성공·저장소 복제/ALL 잔여

기준 `768fd06` / schema062. [읽기 전용 실제 증거](../evidence/spark-new-boot-acceptance-v0636-2026-10-15.json). 사용자 재부팅 보고를 SSH와 Kubernetes에서 대조했다. 이번 요청은 상태 확인이므로 agent는 새 host/cluster 변경 없이 진단만 수행했다.

## 재부팅·업데이트 실제 결과

Spark의 기존 node UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`는 그대로이고, boot는 기존 `9758d236-4d56-4166-a689-39c9b4e8f1f4`에서 **`740756ad-e5bb-4547-8f43-85c3dba85604`**로 바뀌었다. SSH와 Kubernetes가 같은 새boot를 보고하며 kernel `7.0.0-1019-nvidia`, `nvidia-smi` GB10/driver `580.178.04`, RKE2 active다. `dpkg --audit` exit0/빈 출력·의존 check exit0·APT/DPKG/firmware CLI 실행 중0을 확인했다.

fwupd의 **현재 장치 버전**과 history의 목표 버전을 함께 대조했다. EC `0x03000508`, SoC/UEFI `0x02009b0b`, USB-C PD `0x00000516` 모두 목표 일치·UpdateState2/error 없음이다. [동일 fwupd2.0.20 enum](https://github.com/fwupd/fwupd/blob/2.0.20/libfwupd/fwupd-enums.h)에서 state2는 Success다. history의 Version은 이전 버전일 수 있어 단독으로 현재 버전이라 쓰지 않았다. JSON 업데이트 후보 Devices는 빈 목록이며 exit0이다. 이는 현재 공급 metadata 기준이지 미래 업데이트 부재·firmware downgrade/실제 원복 수용은 아니다. 추가 firmware/OS 재설치를 반복할 근거는 없다.

현재 Rancher Ready4/원래 WS1 관리 Pod UID/Ready·DB 원래 UID/Ready/WS1·양 노드 Ready=True다. WS1 boot/uncordoned는 원래대로이고 Spark는 유지보수 cordon=true다. 정상 admission의 uncordoned/원래 boot/current 요구를 수정하지 않았다. 새boot 진단 receipt는 원래 native 수명/권한의 자동 승계가 아니다.

## 발견된 잔여1 — Longhorn 복제본 아직 미복구

재부팅 전 각 volume에 양 노드 RW각1이었으나 현재 engine6은 WS1에서 running·**각각 WS1 RW1개만** 연결된다. volume6은 degraded이고 Spark에 배정된 replica CR은0개다. 과거12개 RW를 현재로 재사용하지 않는다. DB Ready는 확인했으나 완전 데이터 일치/복구·RPO/RTO 수용은 아니다.

Spark의 Longhorn node/disk Ready와 disk Schedulable은 true다. 그러나 node Schedulable은 `KubernetesNodeCordoned`/false, 기존 instance-manager는 error/PodReady NotFound·NodeReady Unschedulable(`Instance manager node spark-6bd6 is unschedulable`)이다. 따라서 **유지 중 cordon이 instance-manager 복귀를 막는 현재 명시적 조건**을 확인했다. 이것만으로 전체 replica 소실의 정확한 생성/삭제 경위까지 단정하지 않는다. 기존 multipathd/dm_crypt 경고의 transition은 6월이며 이번 kernel의 신규 원인으로 단정하지 않았다.

이번 상태 요청에서 자동 uncordon/Longhorn 설정·replica salvage/delete/기존 Pod eviction/DB 쓰기를 하지 않았다. 다음 복구 작업은 기존 유지보수 승인·GPU 위험 격리와 스케줄링 원복 영향을 대조하고 current 재검사/CAS/단회 효과 기록으로 범위를 정해야 한다. 기존 디스크 데이터가 없다고 추정하거나 단일 WS1 copy를 삭제하지 않는다. 새 GPU 실행 전에 저장소 복제/현재성을 우선한다.

## 발견된 잔여2 — 업데이트로 ALL API 요구 해결되지 않음

기존 v629의 hash-pinned ctypes 조회 구조를 재사용해 **비특권 SSH uid1000**에서 읽기 전용 진단했다. NVML 초기화/종료0·driver580.178.04/library SHA·Process32/Detail24를 기록했다. mode0/1/2는0, ALL3과 invalid4는2(Invalid Argument)다. root 비교 시험/실제 allocation/학습/추론/물리 반환·완전 inventory 수용은 아니다. 이 명령은 GPU workload를 실행하지 않는다.

v629에서 공식580 업데이트만으로 ALL 해결을 보장하지 않았던 잔여가 실제 새boot에서도 남는다. CUDA/driver를 다시 강제 교체하거나 부분모드 목록 합치기·검사 생략으로 반환 권위를 만들지 않는다. 다음은 현재580 API에 맞는 관측 계약/적격 독립 증거 경로를 검토·실패/경쟁/재시작 시험하는 것이며, 실행 권한 변경 전에 구체적 영향을 대조한다.

## 검증 수준·다음 티켓

실제 SSH/host/firmware/Kubernetes/Longhorn/NVML 읽기 전용 검사이며 pytest가 아니다. 새pytest 수집/실행/통과0/0/0·전체0·과거159pass 합산0이다. source1589/SQL001..062/uv.lock/원본11/동결/native/서명/과거 증거/기존 DB dump SHA 보존·35DB 접촉0·agent host/cluster/DB/회계 쓰기0·Unknown180 해제0다. 재부팅/Pod 종료를 물리 반환·fence로 해석하지 않는다.

다음 **P1-O3/R2:** 저장소 단일 copy 위험 우선 복구/현재 replica 검증과 GPU 배치 위험 격리·원래 스케줄링 원복 범위 확인→580 ALL 호환 관측/적격 독립 recovery 계약과 관련 시험→실제P1 NRI/raw/headACK/재전송/current/GPU/적격 반환·기존 중앙 비영 usage/원장/Credit/다중노드→동일 설치P2/P3/RC·고정 source 전수다. **OS/firmware 새boot 확인 완료와 첫 배포판 완료를 구분**한다.
