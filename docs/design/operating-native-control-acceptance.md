# 같은 두 개발 노드의 실제 관리 daemon 시작·정상 종료 수용

2026-11-02 · 기반 `5b4adf69` · v0.829 후속 / schema066.
[검증](../evidence/operating-native-control-acceptance-2026-11-02.json) ·
[직전 bootstrap](operating-native-bootstrap-acceptance.md).

## 완료한 실제 경로

개발 전용 workstation1/Spark와 설치933/45e866c0·source revision2를 그대로 사용했다.
추가 GPU·클러스터·상위 kubeconfig·반복 승인을 요구하지 않았다. 기존 공개 구현의
`--serve-bootstrap-host`와 `--stop-node-parent-host`를 실제 설치된 Python에서 실행했다.
이번 제품/script/TEST 변경은 없으며 설계만 작성한 증분이 아니다.

각 노드에서 현재 bootstrap 권한·host/manager/boot와 원래 directory pin을 재검사하고,
공식 `FirstBootstrapJournal`로 새 전용 S1을 준비했다. 실제 systemd의 새 parent/creator
transient unit·InvocationID와 원래 CLI의 Popen/pidfd·실제 자기 containerd를 연결했다.
S1의 parent/creator/daemon 응답과 Ready를 확인한 뒤 같은 원래 연결에서 current를 검사했다.
사용자 member·kubelet route·Go frontend·GPU 실행은 시작하지 않았다.

각 원래 CLI pidfd에 SIGTERM을 1회 보냈다. CLI가 원래 자기 daemon을 정상 종료하고
S1에 stop intent/Exited0을 남긴 뒤 CLI도 exit0이었다. bootstrap CA/token을 먼저 제거한
상태에서 공식 Owned 정리 경로가 기록된 원래 parent·InvocationID·효과 시점 빈 cgroup을
대조하고 실제 StopUnit/JobRemoved(done)을 수용했다. 새 admission 자격이나 과거 PID 채택으로
정리하지 않았다. 정상 응답 유실을 실제 주입한 시험은 아니며 자동 재전송도 없다.

성공한 임시 helper2/NetworkPolicy2를 원래 UID/RV로 정리했다. 별도 기존 RO helper에서
각 S1 최종4종 응답 일치·원래 controller/daemon/cleanup 프로세스 종료·두 cgroup 부재·
unit inactive/dead·Memory mount/자격0·빈 native root·기존 kubelet route 불변을 확인했다.
실제 host 쓰기는 S1/daemon 로그·containerd 자체 metadata와 transient unit이다.
두 parent 정리는 **metadata 전용**이며 GPU physical fence/반환/회계 권위는 모두 false다.

## 영향·실패·보존

기존 승인 native14/hostPID/Unconfined·RO host root/RW platform-parent·Memory256Mi와
기존 NVIDIA RuntimeClass를 사용했다. NetworkPolicy egress는 bootstrap API의
10.1.92.12:443 하나로 제한했다. 새 RBAC·driver/reset/재부팅·기존 서비스 변경·BPF 장착·
사용자 binding/관측/업무DB·source CAS/회계 쓰기는 없다. 자기 새 daemon 외 소비자는 건드리지 않았다.

최초 W1 private wrapper는 S1 디렉터리 준비를 빠뜨려 unit 생성 전에 중단됐다.
실패 wrapper의 S1 부재 처리에도 오류가 있어 원래 child의 exit code는 성공으로 추정하지 않는다.
별도 조회로 S1 부재·원래 PID 부재·daemon log 부재·unit 불변을 확인하고 자기 Memory3파일과
원래 실패 helper/정책2UID를 정리했다. 실패 attempt를 재개하거나 사후 S1을 만들지 않았다.
공식 S1 준비를 연결한 **새 attempt**가 위 실제 성공이다.

별도 dry-run wrapper의 빈 ingress 정규화 오류·효과 전 도구 연결 유실·보존 wrapper의 로컬
참조 경로 오류도 보존한다. 효과 전 연결을 잃은 감독기1개는 CREATE/host launch0 및
원래 PID/start/pidfd를 대조해 종료했다. GPU/기존 서비스 신호가 아니다.
성공4객체와 실패2객체를 합쳐 총6UID/RV를 정리·system quota 사용0이다.

실제 S14종/원래 daemon 로그와 자체 metadata를 host에 보존한다. 빈0755 host mountpoint는
남지만 Memory mount·자격은 없다. **고정 `original-daemon.private.log`는 O_EXCL 계약**이므로
이번 종료 후 같은 prefix의 다음 시작은 현재 그대로 재실행할 수 없다. 로그 삭제·새 prefix 설치로
이를 숨기지 않는다. 다음 실행의 진단 경로를 원래 정상 종료/S1 이력과 연결하는 재기동 계약을
다음 P1 구현에서 처리해야 한다. 옛 Unknown의 소유권이나 물리 반환을 소급 구성하지 않는다.

현재 source4/revision2·옛 자격401×4·옛 source247/새82파일·원래92파일을 별도 조회로 대조했다.
공식 GET4/4는 Unknown revision6/예약 활성·보류180/청구0·각 GPU예약2를 유지한다.
제품 API/scope-worker/DB/PVC·gateway0/catalog10부재·가드2와 SQL001..066/lock/원본11/동결45·
보존35DB·`pilot_gateway_cpu.py`를 보존했다. 중앙 image933/3ab는 아직 미전환이다.

## 시험과 다음 필수 작업

고정4764 source SHA에서 관련7전체파일 **500수집/500실행/500통과·신규0**이다.
기존 시작/권한·로그 충돌/no resend·원래 pidfd 종료·정리 자격 분리·효과 전후 유실/경쟁/
재시작·S1 불변 이력 계약을 실행했다. 로컬 kernel/프로세스·mock systemd 증거와 위 실제
cluster/systemd 수용을 구분한다. 실패/오류/skip/중복/잔여 임시PG0·경고2다.
별도 collect-only500/실행0이며 현재 프로젝트 전체 수집/전수0이다.
새 구현이 없어 Ruff/mypy를 이번에 실행하지 않았다. 이전 시험을 합산하지 않는다.

비공개 audit108참조 SHA `01e3a920acf8b0de8ca7a879170de85a3acab800e296bbb9d528993710f1bcd1`와
직전174참조를 대조했다. 실제 응답 유실/실제 재시작·GPU/NRI/raw/headACK/정산은 이번 미수용이다.

**다음 P1-O3/R2:** 정상 종료 이력을 보존하는 다음 daemon 실행 진단 경로와 원래 native/
인프라 prospective 제어 인계·실패/경쟁/재시작을 구현·수용한다. 이어 같은 payload 중앙 image
일치·실제 activation/Go frontend/GPU/LWS/NRI/raw/archive/headACK/current·재전송/재시작·독립
allocation/반환 심사와 기존 비영 원자 usage/release/원장/Credit/claim·다중노드다.
이후 동일P2 API/CLI/worker 여정→P3 배포/복구·고정RC 전수로 끝낸다.
옛 Unknown 임의 해제·별칭/새 DB 우회·새 회계·선택 기능 추가0·첫 배포판 미완료다.
