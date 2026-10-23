# DB/archive 세 번째 복제본의 현재 배치 장애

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
