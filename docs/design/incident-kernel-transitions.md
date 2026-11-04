# 원래 사고의 순차 커널 전환과 노드 복구

2026-11-04 · 기반 `3a491933` · v0.829 후속 / schema067 유지.
[사전 기록](incident-maintenance-before.md) · [검증](../evidence/incident-kernel-transitions-2026-11-04.json).

원래 maintenance `2efa8aa2-d32d-4c21-9f9f-8ff50a7b8650`에서 Spark와 workstation1에
정상 재부팅을 각각 한 번 요청했다. 원래 source9 키·Before·Dispatch를 그대로 연장한 실제
서명된 After를 두 노드에서 수집하고 독립 재생했다. 두 journal은 sequence3이며 같은 node UID·
machine-id·GPU UUID/PCI/char device와 바뀐 boot를 연결한다.
이 결과는 커널 전환 이력이다. 중앙 maintenance observe/review, source 전환, driver 재수용,
독립 최종 심사·사고 회계는 아직 수행하지 않았다.

## 실제 단회 요청과 After

이미 설치한967의 공식 단회 실행기와 고정 systemctl ELF를 사용했다. 실제 host snapshot이나
실행기를 TEST로 바꾸지 않았다. 원래 영속 journal의 Dispatch와 중앙 단회 소비가 실행 전에
확정되고, 현재 권한·기한을 재검사한 메모리 실행권으로 정상 reboot를 요청했다.
토큰은 자기 프로세스 메모리에서만 사용했고 source private key는 원래 노드 파일에서 읽었다.
GPU reset·강제 재부팅·drain/PDB 우회·Rancher 이전·동시 노드 중단은 없었다.

| 노드 | 원래 boot | 실제 새 boot | 중앙 단회 명령 | After head |
| --- | --- | --- | --- | --- |
| Spark | `82e960fd-5a7d-4b90-b7c0-092c48694858` | `7b06cbeb-57cc-42ae-a81f-ead108aa6ca5` | `649980f9-caf3-42f5-92f6-5748e4679059` | `a25c1033352dc8b6344163172c058e9693ae308e381b3a07df84fd566cca7061` |
| workstation1 | `50813e25-b22c-40a5-b9ec-5e6c9d4fc38f` | `ae9485a9-9073-4a85-97d5-53bdae5f5be2` | `368415f8-11f8-4ac8-a188-b5b159f2a6e2` | `261d90082cbb1fd0fa6f9911ae807598ee5addb9231be5bc77f061a73a0d9254` |

Spark는 reboot 중 실행 연결이 끊겨 exit1이었다. 원래 명령의 중앙 소비를 GET으로 확인하고
같은 요청을 재전송하지 않았다. 최초 Ready 뒤 잠시 Ready가 내려가 After용 Pod 생성 전
검사가 중단됐고, 복귀 후 완료한 임시 정리는 재실행하지 않고 After 단계만 재개했다.

workstation1의 실행기는 요청 수락을 반환했다. 이후 아래 커널 모듈 결손 때문에 Kubernetes
복귀가 지연됐다. 원래 900초 관측은 exit1로 끝났고 성공으로 계산하지 않았다. 복구 후 원래
컨트롤러의 API에서 같은 command ID를 조회하고 실제 After를 수집했다. 두 번째 재부팅은 없다.

## workstation1의 삭제된 커널 모듈 복구

SSH에서 실제 새 boot를 확인했으나 RKE2는 `overlayfs` mount의 `no such device`로 대기했다.
실행 커널은 `6.8.0-136-generic`이었고 같은 커널의 image/modules/modules-extra 패키지가
`rc` 상태였다. `/boot`에는136 image가 남아 있었지만 overlay·br_netfilter·NVIDIA 모듈 파일은
없었다. `modinfo`와 `modprobe -n`은 오래된 index의 경로를 반환해 파일 존재까지 증명하지 못했다.
RKE2의 기본 snapshotter는 [공식 agent 설정](https://docs.rke2.io/reference/linux_agent_config)의
overlayfs다. snapshotter를 바꾸거나 원래 containerd/PVC 자료를 지우지 않았다.

개발자의 기존 SSH 계정은 sudo 비밀번호가 필요했다. 사용자가 직접 다음 두 복구를 수행했고
실제 사후 읽기로 대조했다. 전체 dist-upgrade·드라이버 버전 변경·추가 reboot는 없다.

1. `linux-modules-6.8.0-136-generic`와 `linux-modules-extra-6.8.0-136-generic`을
   `6.8.0-136.136`으로 복원하고 overlay·br_netfilter를 로드했다. 모의 계획과 실제 출력은
   업그레이드0·신규2·삭제0이었다. RKE2가 active로 전환됐다.
2. 같은 버전의 common/generic headers2개를 복원했다. 기존 NVIDIA `610.43.02`가 header
   postinst의 DKMS로136 커널에 빌드·서명·설치됐다. 명시적 같은 DKMS 설치는 이미 설치됐다고
   반환했다. nvidia·nvidia_uvm을 로드했고 실제 사후 읽기에서 기존 드라이버 패키지 버전
   `610.43.02-1ubuntu1`, DKMS136 설치와 원래 TITAN RTX UUID/장치 파일을 확인했다.

사후 검증은 복원된 패키지7개, 모듈4개의 실제 파일·SHA·로드 상태와 같은 boot/machine-id를
대조했다. 에이전트가 SSH로 sudo 설치나 nvidia-smi/CUDA를 수행하지 않았다. 모듈 복원은 사용자
실행이며 별도 GPU 계산 시험 통과가 아니다. 패키지가 삭제된 시점·작업자는 이번 증거로 확정하지 않는다.
향후 유지보수 점검에는 현재/예정 boot의 커널 패키지와 필요한 모듈 파일 실재를 포함한다.
이번 재부팅 전 점검은 systemctl·키·저장소·백업은 확인했지만 이 결손을 검출하지 못했다.

## 자동 교체된 Pod와 원래 데이터 대조

노드 중단이 eviction 시간보다 길어 API·worker·OIDC와 DB5 Pod가 컨트롤러에 의해 교체됐다.
옛 Pod UID를 새 Pod에 덮어쓰거나 수동으로 재생성하지 않았다. 원래 API ReplicaSet UID와
Deployment 소유관계·고정 template, DB5의 원래 StatefulSet UID와 PVC10의 UID를 대조했다.
API는 `gpu-platform-api-76b685856-b2lg5` / UID `8a7bc89a-e91c-4060-8ac9-89bc2c800ca2`다.
새 Pod UID를 이유로 새 설치나 새 데이터로 판단하지 않으며 Pod 부재를 장치 반환으로 사용하지 않는다.

사후 실제 노드3/DB5 Ready·Longhorn10 healthy/3복제를 확인했다. 원래 user-serving worker0·
guard2 UID는 유지됐다. 임시 Pod/NetworkPolicy8 UID는 자기 삭제 또는 컨트롤러 제거 뒤 부재를
대조했다. 자기 system namespace Pod0·quota0이며 원문/journal은 지우지 않았다.

원래 R2는 gp_api READ ONLY·verify-full TLS로 예약·hold·quota·원장/usage/정산/호출 slot을
전과 대조했다. GPU예약2·hold180·청구0·slot0·active command0은 그대로이며 source9 등록4행도
동일하다. 불변 사고 요청1·Prepared1에 단회 reboot 소비2건만 추가됐다. Prepared의 동일 영수증과
현재 등록 기준 GET은 확인했지만, 아직 새 boot의 source 등록이나 중앙 After observe를 뜻하지 않는다.

## 검증 범위와 다음 개발

이번 제품·추적 TEST 변경과 pytest 수집/실행/통과는0이다. 이전 설치본185통과는 provenance로만
재사용하며 더하지 않는다. 비공개 검증 스크립트13개의 Ruff F 검사와 감사340참조를 대조했다.
감사 SHA는 `56609d50f37865dd9414c916d22d56b52b31bdf5407173605dcbc62ca50e6435`다.
SQL001..067/uv.lock·원본11/동결45·원래92 SHA쌍·직전 백업 감사는 보존했고 보존35DB는 시작하지 않았다.

다음은 두 실제 After를 원래 source 세대 전환·중앙 maintenance observe/review·driver 재수용에
연결하고, 독립 최종 심사와 기존 중앙 운영 부담/hold/quota/호출 slot의 원자 사고 종결을 완성하는
것이다. 완료한 reboot·Before·백업을 반복하지 않는다. 이어 실제P1 GPU 비영 정상 정산·다중 노드
학습/LWS→같은 설치P2→P3/고정RC를 수용하며 전체 목표는 미완료·active다.
