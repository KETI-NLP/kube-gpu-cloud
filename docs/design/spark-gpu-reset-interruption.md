# Spark 단회 GPU reset 시험의 접속 단절과 복구 인계

후속 현재: [새 boot 접근 복구·원래 GPU operand3 원복](spark-recovery-and-operand-restore.md)을 확인했다. 아래는 원래 단절/미확보 terminal 이력이며, 후속 복구를 reset 성공/반환 권위로 바꾸지 않는다.

2026-10-23 KST · 기준 `7d630d3`/4111파일 · v0.829 후속 · schema064.
[검증](../evidence/spark-gpu-reset-interruption-2026-10-23.json) · [현재 상태](status.md).

## 후속 접근 재검사 — 현장 복구 결과 필요

기준 `8eb70ff`의 [재검사](../evidence/spark-recovery-access-recheck-2026-10-23.json)는 같은 node UID·
Ready Unknown·마지막 heartbeat10:31:02Z, 기존 SSH `No route to host`/exit255다.
현장 결과나 원래 reset의 종료/현재 살아 있는 handle을 확보하지 못했다. 따라서 검증된 live
process를 기다리는 상태라고 하지도, 원격 프로세스가 종료됐다고 단정하지도 않는다.
같은 접근 장애가3개 연속 goal 회차에 반복됐고 독립 clone 보정은 직전427건 로컬 검증까지 완료했다.
추가 reset/자동 reboot·새 PID/boot 채택·Unknown 우회·완료한 build 반복을 대안으로 쓰지 않는다.
현장 화면/전원·복구 결과 또는 기존 SSH 접근 회복이 다음 실제 복구/원복 검증의 필요한 입력이다.
이번 node GET1/SSH1 외 외부 변경0·새 pytest/전체/DB0·직전427 재실행0이다.

## 실제 결과 — 수용 실패, 반환값 미확보

사용자가 명시 승인한 Spark 전용 GPU 유지보수 범위에서 NVIDIA 공식 reset을 **1회 시도**했다.
직후 원격 스트림은 reset 반환값·health·서비스 원복 terminal 없이 끊겼다.
Kubernetes Ready는 `Unknown`, 기존 SSH `workstation3` → `10.1.92.13:22`는 timeout/exit255다.
**GPU reset 성공·실패 반환값은 알 수 없으며, backend 수용 실패다.**
원격 `kubectl exec`의 exit0은 전송 도구의 종료일 뿐이다. 실제 reset-terminal과 complete가
없어 유지보수 driver는 exit1로 거절했다. kernel panic·전원 꺼짐·자동 재부팅 중 무엇인지
단정하지 않는다. 현장 화면/전원 확인을 사용자에게 요청했다. 새 reset·자동 재부팅·
직접 sysfs/bus reset·드라이버 변경·임의 PID kill로 복구를 시도하지 않았다.

## 승인·대상·선행 검사

기존 helper `gpu-operator/nvidia-container-toolkit-daemonset-jg55w`, UID
`5a209c69-1b17-49fe-bf2c-6e3d564e8750`의 host root Python을 사용했다.
Spark UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`, boot
`740756ad-e5bb-4547-8f43-85c3dba85604`, kernel7.0.0-1019-nvidia·driver580.178.04·GB10을
실제 확인하고 현재 exec/node patch 권한·완료 parent/Secret·제품4개를 대조했다.
설치된 root-owned `nvidia-smi`/`systemctl`의 inode·SHA를 잡고 원래 FD로 실행했다.

설치된580 도움말도 기본 `--gpu-reset`이 FLR임을 명시한다. GPU 소비자를 중지하고 reset 뒤
상태를 검증해야 하며 모든 장치/조건의 성공이 보장되지는 않는다.
[NVIDIA nvidia-smi 공식 문서](https://docs.nvidia.com/deploy/nvidia-smi/index.html).
앞선 PCI `reset` 속성 존재·`reset_method=flr bus` 읽기는 방법의 광고일 뿐 실행 성공 증거가 아니다.
[Linux PCI sysfs ABI](https://www.kernel.org/doc/Documentation/ABI/testing/sysfs-bus-pci).
이번에는 이 sysfs 파일을 쓰지 않았다.

실제 DaemonSet의 nodeSelector와 노드 라벨을 대조한 **3개만** `true→false`로 바꿨다.
각 요청은 현재 UID/RV·원래 값의 JSONPatch test를 포함했다. 서버 dry-run1·실제 CAS1이다.

- `nvidia.com/gpu.deploy.device-plugin`
- `nvidia.com/gpu.deploy.gpu-feature-discovery`
- `nvidia.com/gpu.deploy.dcgm-exporter`

이 노드별 operand 제어 방법은 NVIDIA 문서에도 쓰인다. 거기에 있는 다른 driver/MIG 변경
절차는 실행하지 않았다.
[GPU Operator 공식 release notes](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/26.3/release-notes.html).
toolkit·driver·MIG·RKE2·스토리지 설정은 변경하지 않았다. 대상 operand Pod의 API 부재는
quiesce 순서의 관측일 뿐 물리 idle/fence가 아니다. Spark의 전체 namespace 조회에서 실행 중
GPU 자원 요청 Pod는0이었지만 host 프로세스 전체 부재나 새 실행 차단을 증명하지 않는다.

## 원래 명령과 미원복 상태

원래 Id/FragmentPath·InvocationID·MainPID·active 상태를 비교한 뒤 gdm(별칭 중복 없이1개),
Ollama, persistenced를 순서대로 stop했다. **stop3개 exit0와 inactive/MainPID0**를 받았다.
모두 unit 파일/설정이 디스크에서 바뀌었다는 systemd 경고가 있었다. 별도 daemon-reload나
unit 편집은 하지 않았고 이 경고를 숨기지 않는다. RKE2는 reset 직전까지 원래 invocation과 같았다.

원래 Python이 `nvidia-smi --gpu-reset -i 000f:01:00.0` intent1을 출력한 뒤 terminal이 없다.
원래 Popen을 기다렸으며 timeout으로 완료를 추정하거나 reset을 재전송하지 않았다.
마지막 heartbeat는 `2026-10-23T10:31:02Z`, Ready Unknown 전환은 `10:31:59Z`다.
API가 과거 boot를 보고하는 것을 실제 host가 같은 boot에서 살아 있다는 증거로 쓰지 않는다.

**서비스 재시작·GPU health·operand 원복은 확인되지 않았다.** 안전한 원래 remote complete가
없어 라벨 원복도 아직 하지 않았다. 위3개는 마지막 API 조회에서 `false`다. 노드가 돌아왔다고
이를 무조건 true로 덮거나 GPU workload를 시작하지 않는다.

사후 읽기에서 중앙 제품4개의 원래 UID/spec·Ready1, 원래 parent/Secret은 유지됐다.
Rancher Pod6개는 Spark 외부에서 Ready다. Longhorn26개 중 외부22개는 Ready이고 Spark4개의
status는 stale일 수 있다. 이 배치만으로 volume/데이터 무결성·DB/Unknown 잔액 보존·관리 HA를
증명하지 않는다. DB/PVC·Unknown/Credit·source/원문에 직접 쓰지 않았으며 사후 DB 시험은0이다.

## 재개 순서와 금지 조건

1. 현장 화면/전원·복구 결과를 확인한다. SSH 불가 시 사용자가 현장에서 복구한다는 기존 연락
   경로를 사용한다. 자동 reboot·추가 reset은 실행하지 않는다.
2. 접근 복구 후 node UID·**실제** boot·driver/PCI/GPU 신원·커널 진단·RKE2/스토리지·제품을
   읽기 확인한다. 새 boot/새 helper가 생겼으면 옛 실행 handle/receipt를 채택하지 않는다.
3. 원래 서비스의 현재 Id/설정·상태를 확인해 필요한 원복만 한다. 이미 active인 다른 invocation을
   원래 프로세스로 간주하거나 덮어쓰지 않는다. GPU/host 상태가 불명확하면 operand는 유지 중지한다.
4. GPU/서비스가 정상임을 확인한 뒤 원래 UID/RV·세 라벨 false를 CAS로 검사해 원래 true를
   복원하고 대상3개 Ready를 검증한다. 중앙/Secret/DB/PVC·원문은 별도 확인한다.
5. **이 구성의 reset backend는 미수용**으로 남긴다. 원인 규명 없는 같은 reset 반복이나
   reset metadata/재부팅/Pod 부재를 old Unknown 해제·fence 권위로 승격하지 않는다.

다음 필수 작업은 이 장애 복구와 영향 검증이다. 이후 P1-O3/R2의 유효한 원래 실행창/적격
독립 증거·구체 위험 분리, 준비된 ARM891의 필요한 단회 공급·공식 startup packet,
post-arm file birth/VMA/clone·같은 source/S1/Raw/archive/headACK/재전송/current를 실제 연결한다.
이어 적격 allocation/end/fence·LWS/GPU 비영 중앙 정산/다중노드→동일 P2→P3 복구/최종 전수/RC다.
**첫 배포판 미완료**이며 이 reset을 P1 완료로 계산하지 않는다.

## 증거 수준

이번4개 driver의 기록된 run 명령218개와 별도 원래 exec1개, 합계219개 cluster 명령은 exit0이지만
**유지보수 driver exit1**과 구분한다.
원래 SSH exit255·실제 reset terminal0개·서비스 원복 검증0개다. 앞선 별도 read-only118명령과
PCI/서비스/배치 감사는 별도 이력이며 시험 수에 합산하지 않는다.
새 pytest 수집0/실행0/통과0·전체 프로젝트0·DB/새 PG0·과거151/303 합산0이다.
private 운영 스크립트2개 문법 검사와251참조 감사는 pytest나 제품 수용이 아니다.

`/tmp/gp-spark-reset.iMNJsIQl/audit-result.json`, SHA
`7093cbec499295da1d73235c89b5242bb457193a7a672b978e67b0ff6eaccb08`에 run218명령과 별도 exec terminal·
단회 reset intent/미확보 terminal·현장 요청·원복 미완료를 결속했다.
시험 전후 source4111은 같고 제품 코드/SQL/lock 변경0이다. 보존35DB·원본/동결·역사 서명
Raw/Gap을 건드리지 않았고 source365 반출0·ARM891 설치0·새 source/회계기0이다.
