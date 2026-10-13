# v0.623 — Spark 유지보수의 관리 접속·커널/패키지 원복 선행 조건

기준 `38d0d99` / schema062. [v622 실제 ALL/desktop 결과](same-node-driver-readability-v0622.md)를 이어 읽기 전용으로 확인한 [증거](../evidence/spark-maintenance-recovery-plan-v0623-2026-10-13.json)다. 실제 OS/커널/driver·그래픽 세션·Rancher 배치·RBAC·DB·GPU 변경은 없다. 유지보수 승인 요청에 아직 응답이 없으며 이를 승인으로 해석하지 않는다.

## 새로 확인한 현재 상태

- Rancher Deployment UID `3bde7098-17d5-457d-af41-3a97c21bca06`, generation7/replica3/Ready3이며 현재 Pod/endpoint3가 모두 Spark에 있다. anti-affinity는 preferred이고 PDB가 없다. replica3만으로 노드 장애 시 관리 접속을 보장하지 못한다.
- workstation2는 control-plane/etcd지만 unschedulable=true와 NoSchedule taint가 있다. 자동 uncordon이나 제어 노드 사용은 제안의 기본값이 아니다.
- workstation1은 Ready·uncordoned·taint 없음이다. Rancher의 non-Windows 요구 조건과 일치하는 후보지만 실제 rollout·image pull·자원 수용·TLS 접속을 검증하기 전에는 관리 우회 경로가 확보됐다고 하지 않는다. Node image cache 메타데이터와 현재 Pod 수만 별도 기록했다.
- Spark에는 현재 6.11.0-1016-nvidia의 vmlinuz/initrd·모듈·headers와 이전1014가 있다. 현재 커널 두 artifact의 실제 bytes/hash를 확인했다. 그러나 NVIDIA/커널 deb cache는 비어 있고 apt hold도 없다. bootloader 파일 존재나 기존 kernel 파일만으로 580 패키지 전체 원복·부팅 선택·console 접근 성공을 보증하지 못한다.

## 승인 후 실행할 순서와 중단 조건

1. 변경 창을 고정한다. Spark의 그래픽/원격 그래픽 접속 중단, driver610.43.02·kernel6.17·firmware/DKMS/graphics 패키지 교체 및 필요 재시작과 Rancher/스토리지 영향을 별도로 승인 범위에 연결한다. 기존 CAP/mount/RBAC 승인을 재사용하되 OS disruption 승인으로 확대하지 않는다.
2. 기존 pilot/Unknown·DB/PVC·source/원문/key/epoch와 현재 package/kernel·boot 설정을 보호한다. 580의 제거 예정 패키지와 정확한 버전/서명/hash의 원복 archive, 유지할6.11 kernel/initrd/modules/headers, 접근 가능한 boot/console 및 실제 복구 절차를 준비한다. apt cache가 없다는 현재 결과 때문에 archive 확보 전 교체하지 않는다. 비밀은 private 저장소에만 보관한다.
3. Spark를 중단하기 전에 Rancher 관리 접속을 확보한다. 승인된 현재 Deployment UID/RV의 CAS로 최소 하나의 replica를 workstation1에서 실제 Ready/TLS endpoint로 수용하는 방안을 우선한다. 다른 배치/Secret/서비스를 임의 변경하지 않으며 성공을 확인하기 전 Spark drain/reboot를 하지 않는다. 필요하다면 기존 승인 계정의 직접 native API 경로를 현재 인증/권한·TLS·민감 목적지와 대조해 준비하되, 새 광역 RBAC/관리 자격을 암묵 발급하지 않는다.
4. Longhorn·GPU operator·Fleet 등 Spark의 running42 Pod/스토리지 상태와 disruption 의존을 현재 재검사한다. 전체 강제 delete·무조건 drain·management workload downtime을 `pilot`이라는 이름으로 정당화하지 않는다. 실제 eviction/placement/boot 변경은 UID/RV와 현재 권한·독립 이력으로 기록한다.
5. GUI/Xorg/gnome-shell 등 식별된 외부 GPU 소비자를 승인된 운영 방법으로 quiesce한다. PID 숫자만으로 kill하지 않는다. 필요한 node maintenance 뒤 현재 driver/library·boot/인프라/native pins와 ALL 조회를 실제 검증한다. dependency simulation exit0은 실제 DKMS/build/boot/GB10 지원의 대체가 아니다.
6. 새 boot에 과거 receipt를 적용하지 않는다. old pilot/Unknown과 signed history는 유지하고 source/key/epoch/current 입력은 새 실행의 전향적 범위로 검증한다. actual headless/prospective native/independent recovery gate가 충족된 후에만 독립 수용 범위의 P1 GPU/raw/headACK/반환/기존 비영 정산을 진행한다.
7. 실패 시 승인된 정확한 원복 archive/kernel/boot 경로로 복구하며 current UID/boot/driver/Rancher/TLS/DB/PVC/source 상태를 확인한다. node Ready·API404·재부팅만으로 물리 반환 또는 과거 Credit 해제를 판정하지 않는다.

어느 단계든 current UID/권한·원복 archive·관리 접속·스토리지 조건이 없으면 영향을 일으키는 다음 단계는 중단한다. 문서상의 계획을 실제 관리 HA·원복 rehearsal·P3 수용 완료로 표시하지 않는다.

## 검증 수준과 남은 조건

이번은 실제 Kubernetes GET·approved read-only helper의 boot/kernel/cache 조회 및 문서 검증 증분이다. 제품 source1589는 unchanged·새 pytest 수집/실행/통과0·v622의147pass는 과거 해당 소스 시험 이력으로만 참조한다. 보존35DB·SQL001..062·uv.lock·원본11·동결 자료·서명 원문은 유지한다. 사용자 승인이 아직 없으므로 rollout/uncordon/자격 발급·OS 적용·재시작을 수행하지 않았다.

다음 필수 작업은 위 Spark 유지보수의 새 변경 범위를 승인과 연결하고, 원복 archive·Rancher 선행 Ready/TLS를 실제 수용하는 것이다. 그 뒤 같은 두 GPU node에서 actual ALL/headless/native gate·독립 복구→P1 실제 GPU/기존 비영 정산→그 동일 설치 P2 사용자/설치·복구→P3 운영/RC·고정 source 전수를 진행한다. 첫 배포판은 미완료다.
