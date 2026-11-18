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

Spark와 workstation1에서 GPU 없는 단회 kubelet 교체 중 같은 호스트 소켓과 실행기 PID가
유지됐고, 두 노드의 Ready와 heartbeat가 확인됐다. 양쪽 mTLS 연결은 원래 프로세스의
종료 코드를 전달했으며 잘못된 서버 인증서 지문을 거절했다.

실제 LWS 실행에서 기존 S1 journal 확인이 이미 종료된 kubelet을 다시 검사하는 결함이
나타났다. 수정된 frame은 원래 kubelet의 종료를 확인한 후에도 같은 pidfd와 원래 소유권을
계속 검증한다. 중지 요청을 기록한 뒤 frontend가 시작되지 않은 원래 시도는 relay에서
`retire-route`로 해당 CRI drop-in을 보존·철회할 수 있다. 이 응답은 파일의 철회를 확인한다.
수정한 frame과 driver는 설치된 worker의 코드 해시를 새로 발행한 뒤 적용해야 한다.

## 다음 실제 검증의 완료 조건

1. Kubernetes API의 요청에서 두 노드의 원래 S1을 확보하고, 같은 LWS의 실제 실행과
   사용자 요청을 연결한다. 정상 작업의 운영자 SSH·sudo 입력 횟수는 0이어야 한다.
2. 같은 실행의 종료·장치 회수·정산과 예약·claim 반환을 중앙에서 대조한다.
