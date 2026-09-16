# 다른 노드로 인계하는 방법과 시작 프롬프트

작성일: 2026-09-16  
버전: 인계 초안 1.0  
상태: 문서 전달 준비 완료. 대상 노드·경로 미지정, 원격 복사·작업 생성·설치·개발은 수행하지 않음.

## 1. 전달할 자료

이 폴더의 **README와 01~10 Markdown 파일 전체**를 함께 옮긴다. 읽기 순서는 README → 09 → 08 → 07 → 06 → 05 → 10이다. 01~04는 배경·제품 조사 근거가 필요할 때 참조한다. 상대 링크를 유지하기 위해 폴더 안에서 파일을 따로 흩어 놓지 않는다.

전달용 ZIP `gpu-platform-python-handoff-2026-09-16-v1.zip`에는 `gpu-cluster-research/` 폴더 아래 문서와 `MANIFEST.sha256`이 들어 있다. ZIP 옆의 `.zip.sha256`은 ZIP 전체의 SHA-256이다. 문서가 변경되면 ZIP과 두 체크섬도 다시 만들어야 한다. 체크섬은 전송 무결성 확인용이며 작성자 서명은 아니다.

## 2. 현재까지 결정된 것과 미정인 것

| 구분 | 내용 |
|---|---|
| 사용자 방향 | 보유 서버 통합, quota·노드 권한·시간·보고 관리, 멀티노드 학습 필수, 추론, headless backend, 선택 웹, API 중심, Python 선호 |
| 현재 권장 구조 | Python FastAPI·worker·agent·CLI·SDK, PostgreSQL, TypeScript 웹, Compose 개발·Helm 운영 |
| 검증할 제안 | Kueue+Trainer, Python/library 버전, 큐 방식, Execution CRD 세부, serving backend |
| 미정 | 호스트/경로, 노드·GPU·네트워크·저장소, 기존 Kubernetes/OIDC, 운영 권한, 규모·정책 수치 |
| 현재 성과 | 기능 조사·통합 요구·설계 초안·개발 분해·인계 자료 |
| 아직 없는 것 | 제품 실행 코드, 실행된 test/PoC, 설치된 서비스, 검증된 성능·멀티노드 지원 |

대상 노드에는 이 대화의 맥락이 없을 수 있다. 시작 프롬프트에 반드시 문서 경로와 이번 작업 범위를 포함한다. 원격 호스트의 저장소 규칙(AGENTS.md 등)과 기존 구현을 먼저 확인한다.

## 3. 옮기는 절차

1. 개발할 호스트와 저장소 디렉터리를 선택한다. 개발 호스트와 GPU 실행 클러스터는 달라도 된다.
2. ZIP과 `.zip.sha256` 파일을 SFTP/SCP 또는 조직에서 사용하는 파일 전송 방식으로 복사한다. 비밀정보나 kubeconfig를 묶음에 추가하지 않는다.
3. 새 디렉터리에 압축을 풀어 기존 파일을 덮어쓰지 않고 내용을 검토한다.
4. ZIP 및 내부 파일 체크섬을 확인한다.
5. 새 저장소는 `docs/handoff/gpu-cluster-research/`에 문서를 놓는 것을 권장한다. 기존 저장소라면 해당 문서 구조를 따른다.
6. 아래 A 프롬프트로 환경 확인·상세 설계를 먼저 수행한다. 이후 B 프롬프트로 첫 구현을 진행한다.

### 전송 명령 예시

다음은 템플릿이며 실제로 실행한 명령이 아니다. `DEV_HOST`와 `REMOTE_DIR`는 사용자가 확인한 SSH 호스트 별칭과 기존 전송 디렉터리로 치환한다. 대상 디렉터리 접근 권한과 공간을 확인한다.

```powershell
scp "gpu-platform-python-handoff-2026-09-16-v1.zip" "gpu-platform-python-handoff-2026-09-16-v1.zip.sha256" "DEV_HOST:REMOTE_DIR/"
```

Linux 대상에서 ZIP과 체크섬 파일이 있는 디렉터리에서 실행하는 예시:

```bash
sha256sum -c gpu-platform-python-handoff-2026-09-16-v1.zip.sha256
mkdir gpu-handoff-v1
unzip gpu-platform-python-handoff-2026-09-16-v1.zip -d gpu-handoff-v1
cd gpu-handoff-v1/gpu-cluster-research
sha256sum -c MANIFEST.sha256
```

`gpu-handoff-v1`은 아직 없는 디렉터리 이름을 사용한다. 해당 명령/도구가 없는 환경은 동등한 압축 해제·SHA-256 도구를 사용한다. 문서 내 Windows 절대 경로가 있더라도 대상 저장소 경로를 사용한다.

## 4. A 프롬프트 — 상세 설계부터 이어가기 (추천)

문서를 권장 경로에 배치했다면 아래를 그대로 시작 프롬프트로 사용할 수 있다. 다른 위치라면 첫 문장의 경로만 바꾼다.

```text
이 작업은 보유 GPU 서버들을 Kubernetes로 통합해 사용자·팀·프로젝트별 권한, 노드 접근, quota, 사용시간, ETA/진행 보고를 관리하고 멀티노드 학습과 추론을 제공하는 플랫폼의 후속 설계다.

인계 문서는 현재 저장소의 docs/handoff/gpu-cluster-research/에 있다. 이 대화의 과거 맥락을 안다고 가정하지 말고 저장소 지침과 기존 코드를 먼저 확인한 뒤, README, 09, 08, 07, 06, 05, 10 순으로 문서를 읽어라. 01~04는 필요한 조사 근거를 확인할 때 참조하라. 문서 경로를 찾지 못하면 현재 작업 디렉터리 내에서 먼저 찾고, 없으면 정확한 위치를 물어라.

우리는 Python을 선호한다. 기본안은 Python FastAPI API, 별도 지속 worker, Python cluster agent, PostgreSQL, Python CLI/학습 SDK, 선택형 React/TypeScript 웹이다. 웹 없이 API/CLI로 모든 핵심 운영이 가능해야 한다. 개발은 Docker Compose, 실제 실행은 Kubernetes/Helm을 기본으로 하며 멀티노드 학습은 필수다. Kueue+Kubeflow Trainer와 구체 라이브러리 버전은 검증할 제안이지 확정 사실이 아니다.

이번 작업 범위는 환경 조사와 구현 가능한 상세 설계다. 현재 호스트·저장소·설치 도구를 읽기 전용으로 확인하고, 권한이 이미 있는 Kubernetes 환경만 조회하라. Secret·토큰·kubeconfig 원문을 출력하지 말고 기존 운영 작업을 변경하지 마라. 개발 호스트와 실제 GPU 실행 클러스터를 구분하라.

08의 M0 산출물을 참고해 docs/design/ 아래 environment.md, scope.md, domain-and-state.md, api-contract.md, policy-and-accounting.md, execution-contract.md, compatibility.md, traceability.md, implementation-plan.md, status.md와 필요한 docs/adr/를 작성하거나 기존 동등 문서를 갱신하라. 설계 검토용 schema·설정 예시는 작성해도 된다. 이번 단계에서는 제품 코드 구현, 패키지/클러스터 설치, GPU 작업 실행을 시작하지 마라.

FR 92개, NFR 18개, AT 56개와 관련 EX/AR/RV를 실제 구현·시험 단계에 연결하라. 10의 대응표는 기능별 첫 배정 초안이지 완료 증거가 아니다. 첫 end-to-end 기능과 전체 P0 운영 출시를 구분하고 기본 추론·UI·보안·복구 요구를 임의 삭제하지 마라. 요구를 모두 한 번에 구현하려 하지 말고 첫 구현 티켓과 후속 단계로 나누어라.

API·worker 재시작, 중복/역순 명령, quota 동시 승인, attempt별 누적시간, checkpoint 완료, 실제 자원 반환, 중앙 단절, 권한 우회에 대한 상태/transaction/소유권 규칙을 구체화하라. 실제 2노드 GPU PoC 계획과 필요 자원·완료 기준을 작성하되 이번 단계에서 실행하지 마라.

현 환경과 다른 가정은 수정 이유·대안·영향을 ADR에 남겨라. 확인할 수 없는 환경 정보는 추측하지 말고 미확인으로 기록하라. 필요한 질문은 묶어서 최소화하고 답이 없어도 독립적인 설계를 진행하라. 최신 제품/라이브러리 정보는 공식 자료와 설치 버전으로 검증하라.

계획 제시만으로 끝내지 말고 상세 설계 문서를 실제 작성하라. 마지막에는 권장 구조, 확정/미정 결정, 첫 구현 티켓과 의존성, 실제 PoC에 필요한 환경, 다음 개발 프롬프트, 변경 파일을 요약하라. status.md에 다음 세션이 바로 이어갈 수 있는 상태를 남겨라.
```

## 5. B 프롬프트 — 상세 설계 후 첫 구현 시작

환경 설계와 첫 범위를 검토한 뒤 사용한다. 이 프롬프트는 저장소 코드·로컬 개발 검증을 시작할 때의 요청이며 운영 배포 요청은 아니다.

```text
docs/handoff/gpu-cluster-research/의 인계 문서와 docs/design/의 최신 상세 설계, docs/adr/, status.md 및 저장소 지침을 읽고 이어서 구현하라. 기존 코드와 변경사항을 확인하고 사용자 작업을 보존하라.

이번 목표는 합의된 M1 headless 수직 기능이다. Python package/CI와 API·DB·지속 worker·agent·CLI 경계를 만들고, 프로젝트/권한 → 제출 → 조회 → 취소 → 자원 반환 상태 → 기본 사용량의 첫 경로를 구현하라. 같은 요청의 재전송, 권한 거절, worker 재시작, 명령 재시도·중복에 대한 검증을 포함하라. API·SDK·CLI 계약과 실행 명령을 문서화하라. 설치 도구와 저장소 실행 정책을 준수하고 별도 격리된 개발 환경을 사용하라.

먼저 DB·fake runtime 통합으로 검증하되 모의 결과를 실제 GPU 지원으로 표시하지 마라. 이미 지정·허가된 시험 Kubernetes context/namespace·GPU 예산이 있으면 그 범위 안에서 실제 CPU/GPU 경로를 검증하라. 없으면 구현과 독립적인 검증을 완료한 뒤 실제 실행에 필요한 context·namespace·노드/GPU 수·시간·설치 변경 목록을 구체적으로 제시하라. 임의 클러스터 초기화, driver/CNI/CSI 변경, 기존 운영 작업 중단·삭제를 하지 마라.

누락된 구현 세부는 상세 설계 원칙에 따라 결정하고 중요한 변경은 ADR에 남겨라. 핵심 작업을 FastAPI BackgroundTasks나 메모리 큐만으로 처리하지 마라. 관측 불가를 종료/반환으로 간주하지 말고 누적시간·원장·정책 의미를 유지하라. 웹 구현과 후속 고급 기능은 이번 M1 목표 이후로 둔다.

관련 test를 실행해 실패를 수정하고, 실행할 수 없는 test는 이유와 필요 환경을 기록하라. 작동하지 않는 골격만 만든 뒤 완료했다고 하지 마라. status.md와 traceability.md를 갱신하고 구현한 경로, 실제 검증 범위, 미완료 항목, 다음 티켓을 요약하라. M1 완료를 전체 P0 제품 완성으로 표현하지 마라.
```

## 6. 대상 환경 입력 양식

가능한 항목만 채워도 시작할 수 있다. 모르는 항목은 `미확인`으로 유지한다. 실제 값은 대상 저장소의 접근 정책에 맞게 저장하고 비밀정보는 참조 이름만 기록한다.

| 항목 | 값 | 확인 방법/시각·설계 영향 |
|---|---|---|
| 개발 호스트·OS·저장소 경로 | 미확인 | 개발 도구·컨테이너 사용 가능 여부 |
| 기존 코드·branch·미커밋 변경 | 미확인 | 새 구현과 기존 작업의 경계 |
| 개발 도구 Python/uv/Docker/Compose/kubectl/Helm | 미확인 | 사용 가능 버전·설치 필요 목록 |
| 실행 cluster context·시험 namespace·허용 작업 | 미확인 | 읽기/쓰기·설치/실험 범위 구분 |
| GPU 모델·VRAM·노드별 개수·CPU/RAM | 미확인 | 표준 학습 규모·허용 자원 조합 |
| 드라이버·runtime·장치 plugin·Kubernetes 버전 | 미확인 | 실제 지원 조합 |
| 노드 간 Ethernet/IB/RoCE·대역폭·방화벽 | 미확인 | 멀티노드 통신·topology |
| 공유/객체 저장소·PVC·registry·외부망 | 미확인 | 데이터·checkpoint·이미지·폐쇄망 |
| 기존 OIDC·TLS·DNS·DB·관측 도구 | 미확인 | 재사용·설치 책임 |
| 사용자·팀·동시 작업·최대 분산 노드 수 | 미확인 | 부하 목표·quota 규모 |
| ETA hook 의미·framework·checkpoint 방식 | 진행 callback으로 잠정 정의 | 코드 통합과 강제 정책 |
| 시간 제한·fair-share·예산 hard limit | 미확인 | 원장·회수·초기 범위 |
| serving 모델·최소 용량·지연 목표 | 미확인 | 초기 추론 adapter·보호 정책 |
| PoC에 허용된 GPU 수·실행시간·중단 조건 | 미확인 | 실제 GPU 시험 실행 범위 |
| 운영 배포/유지보수 창·복구 목표 | 미확인 | 설치·업그레이드·데이터 보존 |

## 7. 인계 후 작업 방식

첫 세션에서 모든 미정 사항을 완벽히 알아야만 진행하는 방식은 피한다. 각 미정에 영향·검증 시점·독립적으로 할 수 있는 일을 기록한다. 제품 설정과 인프라 변경을 구분하고 코드 구현→격리 검증→허가된 실제 환경 PoC→운영 준비 순으로 진행한다.

후속 개발에서 문서를 갱신할 때 기존 조사 자료를 최신 구현 증거로 덮어 해석하지 않는다. 요구/설계/구현/검증 상태를 구분하며 `status.md`와 요구 추적표를 지속 갱신한다.
