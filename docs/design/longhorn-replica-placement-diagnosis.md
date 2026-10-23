# DB/archive 세 번째 복제본 배치 장애와 실제 복구

## 현재 — 사용자 의도 확인 후 원래 두 volume healthy/RW3 복구

2026-10-23 · 기준 `8f6d1f7f09c8d2a818e650b5df28e09b444bfe45` · schema064.
[복구 검증](../evidence/longhorn-third-replica-restoration-2026-10-23.json) ·
[중앙 admission/보정 후보·관련475](p1-current-admission-and-corrected-candidate.md).

사용자가 workstation2 cordon은 **“유지할 필요 없음”**이라고 답했다. 일반 Pod의 control-plane/etcd
배치도 열릴 수 있음을 고지하고 현재 권한·node UID/Ready·전체 spec/taint/RV·원래 volume/engine/replica·
core4/parent/Secret을 다시 확인했다. `spec.unschedulable: true→false` **한 필드만 UID/RV/full-spec
JSON Patch CAS1회**로 바꿨다. 직접 taint 편집·Longhorn 전역 설정/anti-affinity·replica 수 변경은0이다.

최초 server dry-run은 exit0이었지만 로컬 wrapper가 API의 기본 false 필드 생략을 exact dict 불일치로
거절했다(driver exit1). live intent/patch 전 중단이므로 그 실행의 live 효과0이다. 실패를 보존한 뒤
새 current 검사로 다시 시작했고 **생략된 boolean false만** 정규화했다. 존재하는 비boolean 값·다른 spec
변경은 거절한다. 성공 경로의 dry-run/live 원문은 검증 전에 보존했다. 두 실행 합계 server dry-run2·
live CAS1이며 결과 유실을 이유로 live 효과를 재발행하지 않았다. 원래 unschedulable taint의
node-controller 제거만 관찰에서 허용했고 직접 제거하지 않았다.

13개 실제 관찰에서 세 번째 replica starting/WO1 중간 상태를 보존한 뒤 다음을 수용했다.

- `postgres-data`와 `observation-archive`: 원래 PVC/PV/volume UID·volume spec·active engine UID 보존,
  **Scheduled=True/healthy/engine running·각 RW3**. 원래 설정 replica3는 그대로다.
- 각 volume은 workstation1/workstation2/Spark의 서로 다른3노드에 running replica가 있다.
  원래4개 replica UID/failedAt 없음이 유지됐고 workstation2에2개가 자동 추가됐다.
  새 DB replica UID `bbd7cce3-3b9c-441e-989a-eb37f9de35b3`, archive UID
  `e11367f0-f8ce-427f-ba44-8e3e175bd2ef`다.
- control-plane의 기존 kube-system Pod UID/상태가 전후 같고 core4 UID/spec/Ready1·완료 parent/Secret도 같다.
  완료 helm Pod의 Succeeded와 실행 Pod Ready를 구분했다. etcd/host 서비스·DB SQL·PVC 직접 변경은0이다.
- Longhorn이 등록된 workstation2 disk에 DB/archive block을 **실제로 복사**했다.
  따라서 “물리 storage 쓰기0”으로 표현하지 않는다. general Pod scheduling을 다시 연 영향도 두 PVC에
  한정된 권한으로 축소하지 않는다. 모든 다른 volume의 health를 검증했다고 주장하지 않는다.

성공 driver는 기록136+patch2=**138명령 exit0·driver exit0**이다. 최초31+dry-run1=32명령 exit0과
그 wrapper exit1, 사후14명령 exit0/driver exit0을 구분하면 저장소 묶음 총184명령 exit0이다.
사후 실제 API GET7/원래 터널 종료-15·원래 API UID/generation19/Ready를 확인했다.
`2026-10-23T11:48:21.662675Z`의 Credit held180µC/charged0/exposure_blocked=true,
ExecutionUnknown/revision6·quota6scope reserved2/cap2는 전후 같다. timeout/SQL/새 tenant 우회는0이다.
source4123 SHA는 문서 갱신 전까지 동일했다. 저장소 전용 신규 pytest0이며 별도 관련475와 합산하지 않는다.
감사229참조/SHA는 복구 검증에 기록했다. 보존35DB/SQL001..064/lock/원본11/동결45/역사 원문은 보존했다.

**해소된 항목:** 기존 cordon 의도 질의와 원래 두 volume의 설정3 대비 RW2/degraded 배치 장애.
**남은 항목:** healthy/RW3 및 실제 API DB 읽기는 데이터 전체 무결성·archive end-to-end·공동 backup/복구·
RPO-RTO·GPU 물리 반환/fence 수용이 아니다. P1-O3/R2 원래 source/S1/Raw/headACK/current·독립 증거/
비영 GPU 중앙 정산·다중노드→동일P2→P3 복구/최종 전수/RC가 남는다. 옛 reset backend도 미수용이다.

## 이전 진단 — 변경 전 이력(현재 cordon/복제 상태 아님)

2026-10-23 KST · 기준 `0d64ac3ecb7984749fb158c3fb6668c89b043a71` · v0.829 후속 · schema064.
[검증](../evidence/longhorn-replica-placement-diagnosis-2026-10-23.json) · [현재 상태](status.md).

## 실제 확인한 원인

직전 복구에서 남긴 `disks are unavailable`의 구체 원인을 기존 pilot의 GET-only 메타데이터로
대조했다. 원래 `postgres-data`/`observation-archive` PVC/PV/Longhorn volume UID를 따라갔으며
두 volume은 각각 설정 replica3, attached/workstation1, active engine running/RW2다.
replica4개는 모두 running·failedAt 없음이고 각각 Spark/workstation1에 배치돼 있다.
full health·사용자 데이터 무결성·backup/RPO-RTO 수용은 아니다.

Longhorn node는 세 대이고 모두 Ready지만 다음 조합으로 세 번째 배치 대상이 제외된다.

- `workstation2`의 Kubernetes node UID는 `ac30ad63-82a6-4248-b35c-9f9a96446ba6`다.
  control-plane/etcd 역할, `spec.unschedulable=true`, NoSchedule taint가 있다.
  taint timeAdded는2026-06-11 11:33:20 KST, Longhorn의 `KubernetesNodeCordoned` 조건 전환은
  같은 날15:09:02 KST다. **이 cordon의 운영상 의도는 확인되지 않았다**.
- 현재 `disable-scheduling-on-cordoned-node=true`로 cordon 노드의 replica 배치를 제외한다.
  `replica-soft-anti-affinity=false`여서 이미 같은 volume의 정상 replica가 있는 두 노드에
  세 번째를 중복 배치하지 않는다. volume의 해당 override는 `ignored`다.
- workstation2의 Longhorn node/disk allowScheduling은 true이며 disk Ready/Schedulable도 true다.
  disk storageMaximum105089261568, available77280051200, scheduled0, reserved31526778470바이트다.
  따라서 이번 메시지를 단순 디스크 꽉 참/새 GPU 필요로 해석하지 않는다.
  이 여유만으로 전체 scheduler의 미래 배치·재빌드 성공을 보증하지는 않는다.

현재 Longhorn manager DaemonSet의 image tag는v1.12.0이고 desired3/Ready3다.
이 정책의 의미는 [동일 버전 공식 설정](https://longhorn.io/docs/1.12.0/references/settings/#disable-scheduling-on-cordoned-node)과
[배치 절차](https://longhorn.io/docs/1.12.0/nodes-and-volumes/nodes/scheduling/)에 대조했다.
실제 노드/설정/replica 조합은 세 번째 replica를 놓을 수 없는 충분한 제약이며,
설정 변경 뒤 다른 장애가 없다는 증명은 아니다. 별도의 native scheduler 실행/재빌드는 하지 않았다.

두 volume의 `lastDegradedAt` 필드는 각각2026-10-12 10:17:36/10:24:55 KST를 보고한다.
현재 필드의 값과 장기간 cordon 이력을 기록하며, Spark reset이 이 장애를 만들었다고 단정하지 않는다.
RequiredPackages/NFS/multipath/kernel-module 경고도 현재 남아 있지만 이를 곧바로 이번 배치 실패의
원인으로 바꾸거나 apt/서비스 변경을 하지 않았다. 지원할 RWO/RWX·암호화 범위에 맞춘 별도 판단이 필요하다.

## 변경하지 않은 범위와 필요한 판단

사용자는 개발 pilot/기존 GPU 유지보수 원복을 승인했지만 이 작업은 **별도 control-plane/etcd 노드의
오래된 cordon**까지 자동 해제하는 것으로 확대하지 않았다. 현재 권한으로 읽을 수 있다는 사실도
그 운영 의도나 변경 승인을 대신하지 않는다. 사용자에게 유지해야 하는 cordon인지 질의했다.

미실행 대안의 영향은 다음과 같다. 어느 것도 자동 적용하거나 새 수용 기준으로 확정하지 않았다.

- uncordon: replica 후보를 열 수 있지만 일반 Pod의 control-plane 배치도 허용할 수 있다.
  노드 UID/RV·spec/taint·현재 권한·원래 의도를 대조해야 하며 단순 GPU 원복이 아니다.
- cordon 유지/Longhorn의 cordon 제외 설정 변경: 일반 Pod 차단은 유지해도 **클러스터 전체**
  replica scheduling 정책이 바뀐다. 다른 기존 volume도 재복제 대상이 될 수 있고 etcd와 디스크 I/O를
  공유한다. 두 제품 PVC만의 변경으로 표현하지 않는다.
- 두 worker replica2 지원 범위: 현 관측 RW2와 정책을 맞추려면 첫 배포판 저장소 지원 범위와
  backup/장애/복구 수용 조건의 명시적 판단이 먼저다. `3→2`로 표시만 녹색화하거나 현재3복제 수용으로
  보고하지 않는다. 이 문서는 해당 변경이나 목표 축소를 승인하지 않는다.

replica 삭제/재빌드·수 축소·anti-affinity 완화·uncordon·taint/host/서비스·DB/PVC 쓰기0다.
DB 내용·source/key·GPU 호출·새 install/Secret/API rollout도0이며 Unknown/Credit/slot을 변경하지 않았다.
보존35DB 접근/시작/migrate0·SQL001..064/uv.lock/원본11/동결45/역사 서명 원문 변경0이다.

## 실제 검증과 다음 개발·시험

원래 두 driver는 각각55/37개, 총 **92개 명령 모두 exit0·driver exit0**이다.
현재 주체/cluster/namespace·exec 없는 GET-only 권한과 원래 core4 UID/spec/Ready1·완료 parent/reader
Secret을 전후 대조했다. source4121파일 SHA도 전후 같다.
최초 `/usr/bin/python3`의 httpx 누락은 import 단계/외부 호출0에서 실패했으며, 저장소의 기존 Python으로
실제 조회했다. 실패를 감추거나 명령 실패를 성공 집계에 더하지 않는다.

이번은 실제 진단과 문서 변경뿐이다. 신규 pytest 수집0/실행0/통과0·전체0·DB 시험/새PG0이며
직전157을 재실행/합산하지 않았다. 문서 JSON/상대 링크·감사 참조/SHA·변경 검토를 수행한다.
감사 `/tmp/gp-storage-current.iY6AFOHy/audit-result.json`, SHA
`db11bd3b76b6628afaf91f47137fff32baf4935ca30c048fe72583037bc858b5`는102참조를 결속한다.

다음 저장소 작업은 cordon 의도·지원 범위를 확인한 뒤 정확한 영향의 조치만 수행하고,
기존 UID·PV/volume·replica·engine RW·Scheduled/robustness와 DB/archive 기능·무결성을 재검증하는 것이다.
P1-O3/R2의 같은 원래 실행/source/S1/Raw/headACK·독립 증거/비영 GPU 중앙 정산·다중노드와
동일P2·P3 복구/최종 회귀/RC는 별도로 남는다. **이번에 중앙 admission/Credit의 현재 상태는 새로
조회하지 않았고 GPU 실행도 발행하지 않았다.** 메타데이터 진단을 P1 사용자 실행 수용으로 쓰지 않는다.
**첫 배포판 미완료**다.
