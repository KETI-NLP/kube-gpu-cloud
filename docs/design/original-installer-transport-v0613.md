# v0.613 — 승인 holder의 직접 원래 부모 전송

기준 `57a493e` / schema062. [검증](../evidence/original-installer-transport-v0613-2026-10-12.json). 첫 배포판과 실제 통합 GPU·정산은 아직 미완료다.

`scripts/runtime_installer_transport.py`는 호출자가 이미 승인·생성한 holder의 original UID·전체 server-normalized spec·label/annotation·Running·installer 이미지 ID·restart0를 읽고, 현재 subject의 pods/exec 권한 검사 전후로 다시 대조한다. 현재 cluster/node/boot·제품·승인 mount/capability/egress 범위 검증은 기존 호출자 preflight의 책임이다. 이 클래스가 승인 범위를 만들거나 Pod를 생성하지 않는다.

승인된 기존 클라이언트 argv/자격 FD로 `kubectl exec -i`의 binary Popen을 직접 만들고 기존 공식 native LAUNCHER→OriginalInstallerStartup→FirstPilotDriver에 연결한다. 중간 private wrapper를 기동하거나 closed frame/메타데이터에서 원본을 발견·채택하지 않는다. LD_PRELOAD/LD_LIBRARY_PATH/LD_AUDIT를 제거하고 기존 host prefix의 isolated Python만 사용한다. argv에 credential 원문을 추가하지 않는다.

효과 전에 launch intent를 exclusive 파일·fsync·directory fsync로 기록한다. Popen 실패·adapter 검증 실패는 same object의 재실행을 금지하며 기존 directory로 재시작하는 것도 거절한다. adapter 실패 뒤에도 원래 child는 호출자 객체에 남는다. 자동 terminate/close/환불·권위·회계는 없다. 오류 뒤 호출자가 객체/원래 프로세스를 보존해야 하며 host loss나 부모 소실에서 원본 FD를 복구할 수 있다고 주장하지 않는다. GPU 중지·원복·반환·정산은 기존 native/중앙 경로의 별도 실제 증거가 필요하다.

실제 pilot에서 원래 catalog RBAC10의 UID/spec를 GET-only로 재확인했다. 설치·철회·grant 확대0이다. 같은 Ready5/policy3/placement2/Draft1와 current 제품/node/helper를 유지했다. 기존 승인 native13·hostPID·Unconfined·RO host root·RW platform-parent/정확한 kubelet config·private Memory stage·기존 API/Rancher/native API egress의 holder Pod2/정책2를 server dry-run했다. 실제 객체 생성·새 credential 발급/원격 staging·native frame·예약/NRI/LWS/GPU·정산0이다. dry-run을 실제 실행 수용으로 표시하지 않는다.

로컬 disposable CPU Popen/pipe와 TEST Kubernetes/native 입력을 사용해 current UID/spec/image/restart/label·권한 경합·실행 유실/재시작 거절·adapter 실패의 원본 보존·다른 thread/입력 변경을 시험한다. 관련 및 전체 수집/실행 결과는 연결 증거와 최신 status를 따른다. SQL001..062/uv.lock·원본11/frozen45/native70·서명 이력·원문/키/PVC·과거 Unknown을 보존하며 새 /tmp DB만 사용한다.

다음 P1-O1/O2/O3는 준비된 holder plan을 실제 current 권한/UID로 생성하고 이 직접 부모 전송을 factory·실패 원복과 한 실행에 연결하는 것이다. 같은 Draft를 예약하기 전에 모든 운송/관측/원복 경로를 준비하고 fresh original2를 actual member→NRI source/paired published-live Ready→whole/Create/Start/GPU→독립 반환/기존 비영 정산까지 유지한다. 이어 실제 raw/headACK 유실/재전송/재시작/current·다중 노드→same P2→P3/RC·고정소스 전수다. 이미 완료한 RBAC/이미지 공급/standalone FD 준비를 반복하지 않는다.
