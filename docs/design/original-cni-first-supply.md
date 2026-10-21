# P1-O3/R2-A — 실제 원래 Canal 인증·비활성 FIRST CNI 공급

2026-10-22 / 기준 `b13a547` / 개발 v0.829 후속 / schema062.
[현재 상태](status.md) · [검증](../evidence/original-cni-first-supply-2026-10-22.json).

## 이번 수용과 경계

기존 source4개·native journal key2개·layout30개를 다시 만들지 않았다. 이미 승인된 개발 클러스터의
같은 Spark/node UID/boot·현재 사용자/권한·helper UID/image/restart를 검사하고, 실제 Canal 입력을
기존 공식 도구로 인증한 뒤 정확한 비활성 prefix에 CNI 파일6개를 FIRST 공급했다. 생산/TEST 코드
변경0이며 설계만 작성한 단계가 아니다. 공급한6파일은 보존한다.

이 작업은 설치 입력 준비다. 공급한 CNI 실행·host 네트워크 설정 변경·runtime/서비스 기동·새 source
등록·S1/Begin/Ready/member Create·GPU 계산·반환/정산 수용은0이다. 임시 Pod 자체의 정상 클러스터
네트워크 생성과, 공급한 CNI 실행을 혼동하지 않는다. TEST fixture를 실제 입력으로 사용하지 않았다.

## 실제 신원과 원래 바이트

현재 `rke2-canal` DaemonSet의 install-cni/ServiceAccount와 원래 Kubernetes Service를 대조했다.
기존 `probe_runtime_pre_reservation_inputs.capture_file`로 고정 경로의 config/credential/ELF5개
metadata를 수집하고, 수정 없는 `probe_runtime_cni_current.project`에 실제 Service endpoint와
`system:serviceaccount:kube-system:canal` 주체를 전달했다. 원래 CA 동일성·native TLS의 실제
SelfSubjectReview 201/주체·config/plugin/ELF/소유/모드/해시·후속 파일/boot 검사를 통과했다.
token claim만으로 인증하지 않았고 token/CA 내용은 출력·저장·반출하지 않았다.

이 결과는 검사 시점의 인증이다. 이후 기동 시 원래 파일과 현재 TLS/권한을 다시 검사해야 하며,
이 metadata나 과거 token 유효기간을 영구적인 기동/배치 권위로 사용하지 않는다.

기존 `install_runtime_pilot_inputs.py`의 공식 `prepare-cni` CLI를 수정 없이 메모리에서 실행했다.
원래 manifest와 prefix/기존 CNI 디렉터리3개의 pin·빈 목적지를 대조하고, 모든 원본을 먼저 검증한 뒤
exclusive copy/fsync 및 반복 원본 검사를 수행했다. 공급 대상은 다음6개, 합계 **81,979,425bytes**다.

- `cni/bin/{bandwidth,calico,host-local,loopback,portmap}`: root 소유0755 실행 파일5개.
- `cni/conf/10-canal.conflist`: root 소유0600 설정1개.

원래 `/etc/cni/net.d/calico-kubeconfig`는 RO/hash 검사만 했으며 복사하지 않았다. 설정의 원래
credential 참조를 유지했고 서비스/노드의 활성 CNI 경로를 덮어쓰지 않았다. 설치 payload770/capsuleV6
및 제품 image829는 그대로다. 최신 소스 전체를 해당 설치에 반영했다는 의미가 아니다.

## 승인 범위·정리·독립 재검증

기존 승인보다 좁은 system namespace 임시 Pod1/NetworkPolicy1을 사용했다. hostPID/Unconfined,
SYS_CHROOT1·privileged false·SA token false·host root RO·정확한 비활성 prefix만 RW,
ingress/egress deny-all이다. outbox/source material RW·operator 자격 전달·새 RBAC/권한/노드 변경은 없다.
native runtime용 더 큰 capability/namespace custody를 이 준비용 Pod로 대체하지 않는다.

기존 host manifest23과 제품 core4+OIDC1의 UID/spec/Ready를 전후 대조했다. 실제 Canal controller
spec/ServiceAccount/Service 신원도 보존했다. 생성한 Pod/Policy의 원래 UID 조건으로 순서대로 삭제하고
부재를 확인했다. 별도 RO helper 점검에서 **원래 layout30 pin·키2개 pin/bytes/hash·공급6개 pin/hash**,
목적지의 정확한 파일 목록·credential 미복사·native-root empty를 확인했다. controller/사후 점검 exit0다.
이 차례에 Unknown API를 다시 읽지는 않았다. 직전 GET7 시점 `2026-10-21T20:16:07.361589Z`의
Unknown rev6/held180µC·charged0/차단·quota6범위2/2를 새 현재 조회로 표시하지 않는다.
DB35/manual SQL/migrate·Unknown/Credit/slot 쓰기0, 중앙 회계 경로 변경0이다.

## 실제 시험과 감사

고정 source2105에서 기존 `test_probe_runtime_cni_current.py`, `test_runtime_pilot_cni_supply.py`
**2파일60 수집·실행·통과(신규0)/180 phase·10.61초·실패/오류/skip0·경고2**다. literal ID와
setup/call/teardown/JUnit·원래 pytest/driver exit0·원래 PID 종료·전후 소스 불변을 대조했다.
실패/권한 거절·TLS 뒤 교체·symlink·32경쟁·부분 쓰기/새 프로세스 재채택 거절을 포함하며, LOCAL
TLS 모의 응답을 위 실제 native TLS와 구분한다. 이전296/28 통과나 전체 회귀를 합산하지 않았다.
신뢰 Python/offline 환경·새 /tmp fixture만 사용했고 새 PG pidfile0, 정적4 exit0다.

source manifest SHA `94398722649f869469e4a9a28dde55a9940f7577adc6413edbf54406447a3e70`,
감사58+81+30자료 SHA `cc253a5018366f31487b1cc65ddce3b67dc1edca29b9fb9b102ac6e5ebb8b4ec`다.
SQL001..062/uv.lock/원본11/동결45·직전 봉인74+161+28을 보존했다. 전체 프로젝트 수집/실행0이다.

## 다음 개발·시험

완료 source 등록/키/layout/CNI 공급·OS/ALL 검사를 반복하지 않는다. 원래 operator 정책과 현재
runtime/kubelet/source/키/layout/CNI 입력을 결속해 원래 FIRST startup·서명 Begin/Ready→실제 member
Create cut/Start current→같은 recorder의 source-S1/내구 Raw/archive/headACK·유실/재전송/재시작을
수용한다. 현재 권한은 기동 시 재검사하며 새 source/project/tenant로 옛 Unknown이나 누락 이력을 우회하지 않는다.

별도로 적격 원래 Unknown 복구 또는 구체적인 물리 위험 분리, 독립 driver/end/fence/전체 FD-VMA
증거가 필요하다. R580의 미지원 ALL이나 부분 RM 관측을 이번 CNI 준비로 해결했다고 보지 않는다.
같은 사용자 GPU/LWS 비영 중앙 정산·지원 다중노드/진척·ETA/중지/drain→동일 설치P2 사용자·복구
여정→고정P3/RC·RPO/RTO·최종 안정 소스 전수가 남는다. **첫 배포판 미완료**다.
