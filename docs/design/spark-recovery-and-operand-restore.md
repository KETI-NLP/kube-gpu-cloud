# Spark 접근 복구와 원래 GPU operand 원복

2026-10-23 KST · 기준 `83fec07`/4116파일 · v0.829 후속 · schema064.
[검증](../evidence/spark-recovery-and-operand-restore-2026-10-23.json) ·
[이전 reset 단절](spark-gpu-reset-interruption.md) · [현재 상태](status.md).

## 실제 복구·원복 결과

사용자가 연결 복구를 알린 뒤 기존 SSH와 Kubernetes에서 같은 Spark node UID
`3b7cf6ae-2634-45f6-9296-55f72f24035e`·Ready True를 확인했다.
실제 `/proc` boot는 `1c87abbf-9d3a-4f78-b1d1-1a8e79b0b525`로 바뀌었다.
이전 `740756ad-e5bb-4547-8f43-85c3dba85604`의 handle·서비스 invocation·source receipt를
새 boot에 채택하지 않았다. 이번 agent가 reboot나 GPU reset을 실행하지는 않았다.

kernel7.0.0-1019-nvidia·GB10/580.178.04·원래 GPU UUID와 root-owned `nvidia-smi`
inode/SHA가 같다. 공개 GPU identity query exit0이며 **CUDA 연산/전체 GPU 건강 시험은 아니다**.
gdm·Ollama·persistenced·RKE2는 모두 새 invocation에서 active/running이다.
원복 전후 같은 새 invocation/상태를 확인했고 NeedDaemonReload는 모두 no다.
서비스 start/restart·daemon-reload·unit/driver 편집은 하지 않았다.

기존 승인된 유지보수의 원복으로 다음3개 라벨만 false→**원래 true**로 복원했다.

- `nvidia.com/gpu.deploy.device-plugin`
- `nvidia.com/gpu.deploy.gpu-feature-discovery`
- `nvidia.com/gpu.deploy.dcgm-exporter`

현재 권한·원래 node UID/현재 RV·full current labels의 test와 원래 false 값 검사를 사용했다.
서버 dry-run1·실제 CAS1이며 응답 유실에 따른 재전송은 없다. 원래 DaemonSet UID/spec는 유지됐다.
새 operand Pod UID3개를 별도로 확인하고 모두 Ready를 수용했다. 이 새 Pod를 옛 실행의 owner나
물리 반환/fence 출처로 삼지 않는다.

중앙 API/worker4개의 기존 UID/spec·Ready1과 완료 parent/reader Secret이 원복 전후 같다.
제품 namespace Pod6·Rancher6·Longhorn26이 사후 API에서 Ready이며, Longhorn의 Spark4개도
Ready다. Pod/접속 복구는 데이터 무결성이나 기존 Unknown 정산의 증거가 아니다.

## 저장소 가용성과 복제 정상 상태의 구분

`postgres-data`와 `observation-archive`는 모두 기존 PVC/PV/Longhorn volume UID로 Bound,
workstation1에 attached다. 각 active engine은 running·RW replica2다.
그러나 volume robustness는 둘 다 **degraded**, 설정된 replica 수는3이다.
따라서 DB/archive 전체 건강·데이터 무결성·RPO/RTO를 수용하지 않았다.

두 volume의 Scheduled=False/ReplicaSchedulingFailure는 현재
`precheck new replica failed: disks are unavailable`을 보고한다. 조건 전환 시각은 각각
2026-10-12 10:17:31/10:24:50 KST다. 이 시각은 해당 scheduling 조건의 기록이지 degraded 시작
시각이나 이번 reset의 인과 증거가 아니다. replica/디스크/volume/PVC·DB는 변경하지 않았다.

최초 private 원복 driver는 모든 volume의 healthy를 요구해 **쓰기 전 exit1**로 멈췄다.
읽기 진단으로 attached/running/RW2와 실제 redundancy 부족을 분리했다. DB/스토리지에 쓰지 않는
GPU 모니터링/플러그인 **원래 상태 복원**은 이 가용 상태를 명시하고 진행했으며, degraded를
healthy로 통과시키거나 배포 수용 조건을 낮추지 않았다. 전체 replica 정상화와 데이터 검증은 별도 남는다.
진단 wrapper의 로컬 변수 충돌/StopIteration도 cluster 호출 전 실패로 보존했다.

## 이전 reset·authority와 증거 경계

이전 단회 reset의 반환값/원래 complete는 여전히 미확보이며 reset backend는 **미수용**이다.
bounded 이전/현재 kernel journal 요약에서도 원인을 확정하지 못했다. 새 boot·Ready·NVML query·
Pod Ready를 physical return/fence·옛 source 연속성·Credit 해제로 승격하지 않는다.
새 boot의 원래 권한/current 계약을 검증하기 전 옛 S1/실행 객체를 재구성하거나 재실행하지 않는다.
기존 source365 반출·Unknown/Credit/slot·서명 Raw/Gap 수정0이며 보존35DB는 접근하지 않았다.

이번 수용 driver는 원래 exit0·기록 명령145+별도 patch2=147이다. 앞선 쓰기 전 거절28명령과
읽기 진단34명령을 포함한 driver 명령209개는 모두 exit0이고, 별도 직접 조회6개도 exit0이다.
이 집계와 최초 driver exit1/로컬 wrapper exit1을 구분한다. 새 pytest 수집0/실행0/통과0·전체0·
DB 시험/새 PG0·이전427 재실행/합산0이다. 제품 코드·SQL001..064·uv.lock·원본/동결 자료 변경0이다.
작업 전후4116파일 SHA는 같으며 ARM891 후보/새 clone 보정 설치도0이다.

감사 `/tmp/gp-spark-restored.DUEZa2K9/audit-result.json`, SHA
`79800377ec41c00ae0257b19d47d1b8d938e6d10c885e6573aa630fc101915e2`는265참조로
새 boot·서비스·CAS·원래 terminal·스토리지 경계·소스 보존을 결속한다.

## 다음 필수 개발·시험

Spark 접근/원복 차단은 해소됐다. 다음은 기존 boot/current/source 계약과 정확 산출물·실제 operator
입력을 새 boot에 대조해 유효한 **전향적 실행창**을 확보하는 것이다. 옛 Gap/Unknown을 새 source나
새 프로젝트로 우회·소급 증명하지 않는다. 완료한 reset/후보 조립/단독 helper 검사를 반복하지 않는다.

P1-O3/R2의 post-arm file birth/VMA/clone·같은 실행/source/epoch/holder·native seal/Raw/archive/
headACK/유실·재전송/current와 적격 독립 allocation/end/fence, 기존 중앙 비영 정산·다중노드는 남는다.
P2 동일 설치의 공식 여정과 P3의 storage scheduling 원인/지원 범위·backup/restore/무결성·
RPO/RTO·장애/최종 전수/RC도 남는다. 디스크·replica 설정을 임의로 바꾸거나 가용2개를
설정3개 정상 수용으로 표시하지 않는다. **첫 배포판 미완료**다.
