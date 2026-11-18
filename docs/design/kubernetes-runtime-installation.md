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

이 파일의 생성과 검증은 구현됐다. 운영 설치에는 소켓·서비스를 배포하는 Helm 리소스와
Kubernetes 요청을 전달하는 인증된 컨트롤러 연결이 필요하다. 실제 노드에서 kubelet이 교체될 때
같은 소켓과 worker가 계속 동작하는지도 검증해야 한다.

## 다음 실제 검증의 완료 조건

1. 노드별 실행 파일을 배포 이미지에 넣고 제품용 노드 에이전트를 Helm에 연결한다.
   kubelet 교체에 종속된 exec 스트림을 원래 실행의 수명으로 사용하지 않는다.
2. Kubernetes API의 요청에서 두 노드의 원래 S1을 확보하고, 같은 LWS의 실제 실행과
   사용자 요청을 연결한다. 정상 작업의 운영자 SSH·sudo 입력 횟수는 0이어야 한다.
3. 같은 실행의 종료·장치 회수·정산과 예약·claim 반환을 중앙에서 대조한다.
