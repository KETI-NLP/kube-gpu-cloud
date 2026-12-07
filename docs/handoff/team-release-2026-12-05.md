# 공용 GPU 플랫폼 인수인계 · 2026-12-05

**17:27 KST 후속 인계.** 아래 15:02 스냅샷에서 남아 있던 두 GPU 할당은 공식 사고 접수 후 취소됐다. 네 건의 보류는 총 4,080 microcredits이며 중앙 신규 배정 심사는 남아 있다. [두 노드 취소 결과](1f2b89c1-cancellation.md)

## 무엇을 만들고 있는가

**보유한 GPU 서버를 Kubernetes 자원 풀로 묶어 여러 연구자가 각자 서버에 로그인하지 않고 자기 학습·추론 프로그램을 실행하는 팀용 플랫폼**이다. 연구자는 «어느 서버가 비었나»를 알아내거나 작업이 끝난 GPU를 수동으로 반납할 필요가 없어야 한다. 운영자는 누가 어느 GPU를 얼마나 오래 쓸 수 있는지 정하고, 어떤 작업이 자원을 점유했으며 언제 다시 배정할 수 있는지 확인할 수 있어야 한다. [최초 사용자 요구 10개](gpu-cluster-research/01-requirements.md) · [통합 요구사항](gpu-cluster-research/05-integrated-requirements.md)

| 누가 | 첫 팀 배포판에서 할 수 있어야 하는 일 |
|---|---|
| 연구자 | 로그인 → 허용된 프로젝트·노드풀 선택 → 자기 이미지·명령·데이터·필요 자원·시간을 지정해 API/CLI로 제출 → 대기 사유, 상태, 로그, 학습 진척과 예상 잔여시간(ETA) 확인 → 결과 조회 또는 중지 |
| 운영자 | kubeconfig와 Helm으로 지원 클러스터에 설치 → 사용자·팀·프로젝트 권한, 동시 GPU·CPU·메모리 한도, 시간 제한, 내부 크레딧 예산 설정 → 사용량 감사와 사고 복구 |
| 플랫폼 | 권한과 예산을 확인해 작업을 배치하고, 여러 서버가 하나의 학습 또는 추론 작업에 참여하도록 관리한다. 종료 시 GPU를 다음 작업에 돌려주고, 검증된 할당~반환 시간에 따라 같은 작업의 원장을 한 번만 차감한다. |

Volcano는 작업 배치에, LeaderWorkerSet(LWS)은 다중 노드 추론 그룹의 수명 관리에 사용한다. 클러스터 내부에서 장치 접근이 필요한 일은 설치된 노드 구성요소가 맡는다. 정상적인 제출·실행·중지·반환·정산 경로는 Kubernetes API를 통해 동작해야 하며 사용자의 SSH·sudo 입력이나 노드 재부팅에 의존할 수 없다. Spark와 workstation1은 이를 실증하는 개발 장비다. [설계와 사용자 여정](../design/scope.md) · [Volcano/LWS 채택 근거](../adr/009-volcano-lws-inference.md) · [첫 팀 배포판 목표](../../../codex-first-release-goal-v3.txt)

## 12월 5일 실측에서 어디까지 갔는가

아래는 **15:02 KST에 보존한 기록**이다. 배치 `1f2b89c1-9a01-4bd3-b0f4-3934a7d2b3c5`, 그룹 `c290d60d-9a09-4472-98c4-b2cac3ef0c7c`, LWS UID `243cfc30-9eac-4e8e-80ae-38d9c9605732`를 기준으로 서로 대조했다. [실측 종료 기록](../../.local/regression-evidence/lws-1f2b-measured-dec05/post-trial.json)

| 단계 | 확인한 사실 |
|---|---|
| 예약 전 준비 | 두 노드의 원래 세션에서 S1(이번 시도의 예약 전 준비 기록)을 받았다. 예약 생성 전에 재조회한 두 원본의 묶음 해시가 일치했다. 직전 시도의 S1도 보존했다. [예약 전 증거](../../.local/regression-evidence/lws-1f2b-measured-dec05/pre-reservation-evidence.json) |
| 예약·배정 | 같은 LWS 하나를 생성했고 두 노드에서 GPU 한 개씩 배정 서명을 받았다. [Spark 서명](../../.local/regression-evidence/lws-1f2b-measured-dec05/spark-6bd6-grant.json) · [workstation1 서명](../../.local/regression-evidence/lws-1f2b-measured-dec05/workstation1-grant.json) |
| GPU 계산 | 계측기 설치 계정이 준비 Job을 제출하자 Kubernetes가 HTTP 422를 반환했다. 승인 정책이 참조하는 매개변수를 찾지 못했다는 응답이 같은 계정의 서버 측 dry-run에서도 재현됐다. 참조 대상 S1 ConfigMap은 조회됐다. **정책에서 조회되지 않은 근본 원인은 미확정**이다. GPU 호출은 발행되지 않아 기대 계산값 `9.0`은 관측하지 못했다. [거절 원문](../../.local/regression-evidence/lws-1f2b-measured-dec05/stage-dryrun.log) |
| 종료·반환 | 두 원래 세션의 종료 관측 응답을 받았고 LWS와 작업 Pod는 내려갔다. 두 ResourceClaim에는 삭제 요청 후에도 할당·예약이 남았다. GPU 반환 증거 0건이다. [세션 종료 기록](../../.local/regression-evidence/lws-1f2b-measured-dec05/closed-session.log) · [청구 상태](../../.local/regression-evidence/lws-1f2b-measured-dec05/post-trial.json) |
| 원장 | 과거 세 배치의 3,060과 이번 예약의 1,020을 합쳐 **4,080 microcredits 보류, 실제 차감 0**이다. 근거가 유실된 과거 실행에 이번 시험의 증거를 소급 적용할 수 없다. [배치별 원장](../../.local/regression-evidence/lws-1f2b-measured-dec05/trial-ledger-verified.json) |

이번 시험의 네임스페이스 한도는 Pod 6개·CPU limit 5코어로 복원했고 프로젝트 공유 한도 4코어는 유지했다. 설치 계정과 임시 통신 정책을 회수·복원했고, 두 할당기는 기존 대기 설정에서 Ready, 공유 게이트웨이는 두 역할 모두 Ready였다. 남아 있는 두 GPU 청구와 원장 보류는 다음 담당자가 인계받을 상태다. 증거 링크의 `.local` 파일은 해당 개발 호스트에 비공개로 보존된다.

## 다음 담당자가 이어갈 작업

1. **이전 시도를 정리한다.** 중앙 사고 조회와 위 두 ResourceClaim의 UID를 대조한다. 기록 시점에 이번 사고는 미접수였고, 영구 재실행 금지와 일시적 새 배정 제한을 수반하는 공식 접수는 사용자 결정 대기였다. 승인되면 두 노드가 미실행 할당의 취소를 각각 서명하고 중앙에서 심사하도록 한다. 취소 심사와 정상 사용량 차감은 별도 결과다. [사고 미리보기](../../.local/regression-evidence/lws-1f2b-measured-dec05/trial-incident-preview.json)
2. **예약을 하나 더 소비하기 전에 422를 좁힌다.** 차트가 생성한 정책의 `paramKind`와 바인딩의 `paramRef` 이름·네임스페이스, 원본 S1 UID, 설치 계정, 정책이 적용된 시점을 실패 시도와 대조한다. 동일 권한의 허용 대상 Job이 서버 측 dry-run을 통과하고 범위 밖 요청은 거절되는지 회귀 검증한다. LWS 생성 뒤에야 완성되는 입력은 그 시점의 별도 검사로 둔다. [Helm 정책](../../deploy/runtime-observer-installer/templates/workload-access.yaml) · [준비 Job 승인 코드](../../scripts/runtime_meter_approval.py)
3. **한 번의 정상 사용자 실행으로 판정한다.** 새 실측이 승인되면 동일 LWS UID 아래 예약 전 S1 두 건 → 두 노드 GPU 배정 → 사용자 계산값 `9.0` → 종료 → 양쪽 장치 반환 서명 → 측정 시간과 일치하는 비영 원장 차감 → 해당 예약·잔여 보류 해제를 대조한다. 같은 종료·사용량 보고를 재전송해도 추가 차감은 0이어야 한다. 사용자가 노드에 들어갈 단계가 생기면 제품 경로의 결함으로 기록한다.

## 첫 배포판의 완료 기준

| 범위 | 무엇으로 완료를 판정하는가 |
|---|---|
| 실제 GPU 사용 | 위 정상 정산을 통과하고, 지원 조합에서 실제 다중 노드 학습과 LWS 추론의 각 노드 참여·결과·시간 제한·중지를 확인한다. |
| 같은 설치의 사용자 여정 | 다른 운영자와 연구자가 배포물·문서·공식 API/CLI만으로 설치, 사용자·정책 설정, 제출, 상태·로그·ETA 확인, 제한 자격 발급·철회, 취소와 결과 조회를 재현한다. 개발 호스트의 개인 스크립트에만 있는 필수 작업은 제품으로 옮긴다. |
| 운영 인수 | 고정한 릴리스 후보에서 동시 요청과 예산 경합, 장애·재시작, 사용 이력이 있는 플랫폼 DB의 백업·복원, 이중 실행·이중 차감 방지, 전체 회귀를 검증한다. 설치물·운영 문서·증거의 버전을 맞춘다. |

현재 가장 가까운 미완료 항목은 **한 사용자 작업이 실제 GPU를 쓰고, 두 장치를 돌려주고, 그 사용분만 한 번 차감되는 것**이다. 이 항목을 통과하면 핵심 실행 경로를 입증한다. 전체 첫 배포판의 완료 판정에는 위 사용자 여정과 운영 인수 결과도 필요하다.
