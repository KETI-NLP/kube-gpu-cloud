# Kubernetes 설치와 노드 실행 제어

## 설치와 정상 사용자 흐름

관리자는 설치용 kubeconfig로 Helm 리소스를 적용한다. 설치는 대상 GPU 풀·노드·RuntimeClass를
정하고, Kubernetes의 설치 권한과 클러스터의 Pod 보안 정책을 따른다. 정상 사용자 작업에는
해당 프로젝트의 Kubernetes 또는 플랫폼 API 권한만 필요하다. 제품 프로세스에는 설치용
kubeconfig를 전달하지 않고 역할별 ServiceAccount를 사용한다.

기존 중앙 제어의 예약과 LWS 요청은 Kubernetes API를 사용한다. 현재 전용 노드 실행 경로는
kubelet의 CRI 연결을 전환하기 때문에 실행을 소유한 노드 프로세스와 응답이 그 전환을
지나서도 살아 있어야 한다. 제품용 노드 에이전트는 설치 때 승인한 범위로 그 원래 실행의
수명을 유지하고, Kubernetes에서 받은 구조화된 요청을 기존 시작·중지·반환 경로에 전달한다.
중앙 정산은 같은 LWS·실행·rank에서 서명된 종료와 장치 회수 기록을 기존 심사 절차로 검증한다.

런타임 복구 뒤 원래 두 세션을 닫는 중 응답이 지연되면, 같은 컨트롤러에서 `close`로
이미 요청한 세션의 응답을 다시 읽을 수 있다. 응답이 확인되면 아직 요청을 받지 않은 세션을
닫는다. 이후 `observe-closed`에서 두 원래 종료 기록을 확인한다. GPU 반환과 정산에는 각각
장치 회수 증거와 중앙 정산 결과가 필요하다.

[runtime-controller 차트](../../deploy/runtime-controller/README.md)는 GPU 노드와
분리한 제어 노드에서 이 컨트롤러를 한 시도당 Job 하나로 실행한다. 차트 시험은
이미지에 포함된 종료 응답 처리 코드의 해시와 실행 의존성을 확인한다. 실제 시도에는
같은 Job과 시도별 PVC 기록을 사용한다.

## 구현된 설치 사전 검사

[`runtime-preflight` 차트](../../deploy/runtime-preflight/README.md)는 지정한 RuntimeClass 하나와
노드 이름을 정확히 조회하는 ServiceAccount를 설치한다. `helm test`는 UID, 아키텍처,
Ready 상태, 스케줄 가능 상태와 NVIDIA GPU 할당 가능 용량을 표시한다.
현재 개발 클러스터에서 Helm lint/template 및 네 리소스의 서버 dry-run과
Spark ARM64·workstation1 AMD64의 실제 Kubernetes 조회를 확인했다.
양쪽 노드는 Ready이고 Kubernetes가 각 GPU 1개를 보고했다.

현재 bootstrap launcher는 원래 frame, driver, bootstrap journal, driver probe의 신뢰한
소스 해시를 전송 데이터와 별도로 보유한다. 두 입력 줄을 읽은 뒤 네 코드와 해시를 확인하고서
기존 frame에 전달한다. 기존 자격·대상·원래 응답과 소유권 검사는 그대로 수행된다.
이 단계의 설치 사전 검사는 GPU 작업을 시작하거나 노드 에이전트를 설치하지 않는다.

## 호스트 실행 파일

릴리스 빌드는 `python -m scripts.build_runtime_host_session`에 설치 prefix, manifest SHA-256,
클러스터와 노드의 UID를 지정해 노드별 worker와 systemd 소켓·서비스 파일을 생성한다. 호스트
systemd는 로컬 root 전용 Unix 소켓 연결을 받아 설치 prefix의 Python으로 worker를 실행한다.
worker는 peer의 UID를 확인하고 연결의 첫 줄에서 attempt UUID와 boot UUID를 읽는다. 설치 시
고정한 코드 해시와 대상·시도·stage를 일치시킨 뒤 원래 installer에 표준 입출력을 연결한다.
기존 기록기는 응답을 디스크에 먼저 보존한다. 시도 UUID에서 파생한 디렉터리가 이미 존재하면
같은 시도의 installer를 다시 시작하지 않는다.

[`runtime-host` 차트](../../deploy/runtime-host/README.md)가 두 노드에서 이 파일을 설치했다.
Kubernetes에 배포한 relay는 mTLS로 컨트롤러를 확인하고 로컬 소켓에 연결한다. 컨트롤러는
서버 인증서 지문과 원래 호스트 종료 영수증을 확인한다. 예약, LWS, 실행 상태와 정산은
기존 Kubernetes 및 플랫폼 API에서 처리한다.

Helm 릴레이를 선택한 실행은 원래 연결을 통해 관측기 준비 영수증, 작업 디렉터리 증거,
서명된 발행 기록을 다시 읽는다. 이 재검사는 kubelet의 Pod 로그나 exec에 의존하지 않는다.
컨트롤러는 재검사 전후에 Kubernetes API에서 같은 LWS·Pod를 확인하고, 중앙이 수락한
발행 기록과 대조한다.

kubelet을 교체하는 동안에도 컨트롤러가 중앙 API와 게이트웨이에 접근할 수 있어야 한다.
교체 대상 노드의 Pod에 직접 건 포트포워딩은 해당 kubelet의 연결이 끊기면 종료된다.
중앙 API가 의존하는 PostgreSQL과 인증 서비스도 같은 노드의 Ready 상태에 묶여 있으면
호스트 릴레이가 계속 응답해도 중앙 중지 요청을 처리할 수 없다. 시험 전에 사용할 제어 경로와
중앙 서비스의 배치가 두 대상 노드의 kubelet 교체를 견딜 수 있는지 확인해야 한다.

파일럿 번들의 `--control-node`에 GPU 교체 대상에 포함되지 않는 노드를 지정하면 중앙 API,
OIDC, PostgreSQL과 관련 작업을 그 노드에 배치한다. 게이트웨이는 게이트웨이 설치 계획의
노드 값으로 배치한다. 제품 이미지를 선택한 노드에 반입하고, 기존 설치를 옮길 때는
PostgreSQL의 기존 PVC가 정상 종료 및 분리를 거쳐 다시 연결된 뒤 API를 확인한다.
Helm 릴레이 운영자는 예약 전에 API·OIDC·PostgreSQL·게이트웨이의 현재 `EndpointSlice`를
확인한다. 사용 가능한 엔드포인트가 없거나 그 중 하나가 교체 대상 노드에 있으면 예약을 중단한다.

파일럿 배치 `acbb782c`에서 두 노드의 kubelet이 시험용 CRI 소켓에 연결하려다가
`ENOENT`로 종료했다. 운영자는 전환 설정을 게시하기 전에 원래 실행 세션에서 새 Unix
리스너를 연다. 교체 kubelet이 연결하면 요청은 그 리스너에서 대기한다. 운영자가 교체
프로세스의 pidfd와 실행 파일 신원을 확인한 뒤, 같은 리스너의 FD를 기존 CRI 프런트엔드에
넘긴다. 프런트엔드는 해당 kubelet의 연결만 받고, 다른 노드의 전환 전에 이 인계를 진행한다.
전환을 시작하는 단계에서 관측기 준비와 기존 승인 범위를 확인하고, GPU 실행은 기존
프런트엔드의 멤버·소유권 검사를 따른다.

Spark와 workstation1에서 GPU 없는 단회 kubelet 교체 중 같은 호스트 소켓과 실행기 PID가
유지됐고, 두 노드의 Ready와 heartbeat가 확인됐다. 양쪽 mTLS 연결은 원래 프로세스의
종료 코드를 전달했으며 잘못된 서버 인증서 지문을 거절했다.

실제 LWS 실행에서 기존 S1 journal 확인이 이미 종료된 kubelet을 다시 검사하는 결함이
나타났다. 수정된 frame은 원래 kubelet의 종료를 확인한 후에도 같은 pidfd와 원래 소유권을
계속 검증한다. 중지 요청을 기록한 뒤 relay의 `retire-route`로 해당 CRI drop-in을
보존·철회할 수 있다. 프런트엔드 시작을 시도한 경우에는 원래 자식의 종료, FD 인계
응답이 없었던 사실, 원래 S1 journal에 실행 기록이 비어 있는 상태를 함께 확인한다.
이 응답은 파일의 철회를 확인한다.
수정한 frame과 driver는 설치된 worker의 코드 해시를 새로 발행한 뒤 적용해야 한다.

## 같은 부팅에서 원래 systemd 세션 복구

실행 전 실패로 종료 응답을 받지 못한 경우, 사고 custody에 원래 systemd 인스턴스와
프로세스 시작 시각을 기록한다. 원래 S1에 실행 의도가 없음을 확인하고 기존 사고 실행 차단
표식과 파일 쓰기 차단을 적용한다. 임시 kubelet 경로가 철회됐고 원래 실행 루트가 비어 있어야 한다.

`incident_native_retirement systemd-retire`는 같은 인스턴스와 프로세스를 다시 확인하고
내구 의도를 만든 뒤, 고정한 pidfd에 한 번만 종료 신호를 보낸다. 준비 중인 이미지 자식이
있으면 같은 부모와 고정 코드가 확인돼야 한다. 응답 유실 뒤에는 `systemd-status`로 상태만
확인한다. 새 실행 없이 같은 부팅에서 원래 PID 종료와 비어 있는 cgroup을 확인한 뒤 기존
서명 장치 검사와 독립 사고 심사로 이어간다.

유지보수 체크포인트가 `Prepared` 상태로 남아 있어도 계획이 현재 사고와 일치하고
어느 노드에도 재부팅 티켓이 발급되지 않았다면 같은 부팅의 기존 원본 증명 경로를 사용할
수 있다. 이 경우 독립 심사 영수증은 준비된 유지보수 계획도 해시로 고정한다.
기존 S1 파일의 실행 차단, 종료 증거, 서명된 장치 검사 요건을 모두 통과해야 한다.
사고가 종결된 뒤에도 준비 기록은 조회할 수 있으며 새 재부팅 티켓 요청은 거절된다.

## 다음 실제 검증의 완료 조건

1. Kubernetes API의 요청에서 두 노드의 원래 S1을 확보하고, 같은 LWS의 실제 실행과
   사용자 요청을 연결한다. 정상 작업의 운영자 SSH·sudo 입력 횟수는 0이어야 한다.
2. 같은 실행의 종료·장치 회수·정산과 예약·claim 반환을 중앙에서 대조한다.
