# 기존 제품에서 가져올 기능 후보

이 문서는 최초 20개 기능 후보의 근거와 도입 순서 초안이다. 현재 요구사항은 [통합 명세 v0.6](05-integrated-requirements.md)에 반영했다. 0.3의 편의 기능 20개는 FR-59~78, 0.4의 후보 30개는 18장 EX-01~30에서 기존 요구 보강 24개·신규 FR-79~84 6개로 구분해 관리한다. 0.5의 후보 18개는 19장 EX-31~48에서 기존 요구 보강 12개·신규 FR-85~90 6개로 구분한다. 0.6의 후보 12개는 20장 EX-49~60에서 기존 요구 보강 10개·신규 FR-91~92 2개로 구분한다. 실제 확장 구조·구현 순서는 다음 설계 단계에서 결정한다.

작성일: 2026-09-15  
성격: 제품 기능을 참고한 우리 플랫폼 설계 제안. 구현 또는 구매 확정 목록이 아니다.

## 1. 기능을 가져오는 방식

- 기존 엔진 활용: quota·gang·topology 같은 핵심 배치 기능은 검증된 프로젝트의 기능을 설정·연동하는 방향을 우선 검토한다.
- 사용자 경험 차용: 템플릿·환경 자산·상태 설명·실험 복제 흐름을 우리 포털에 적용한다.
- 별도 개발: 조직별 예산 원장, ETA 규약, 시간 연장 승인처럼 우리 정책에 특화된 부분을 구현한다.
- 이 목록은 제품 소스코드 복사 계획이 아니다. 실제 코드를 도입할 때는 라이선스·버전·유지보수 범위를 별도 검토한다.

## 2. 후보 목록

기존 요구 ID는 [01-requirements.md](01-requirements.md)를, 제품 기능 ID와 출처는 [02-software-catalog.md](02-software-catalog.md)를 참조한다.

| ID | 가져올 기능·원천 | 기존 대비 | 적용 제안 | 우선순위 | 수용 기준 |
|---|---|---|---|---|---|
| NEW-01 | 환경·자원·인증정보 자산 조합 — RUN-10~12 | UX-01·OPS-02 구체화 | 이미지 환경, 자원 preset, 데이터·secret을 권한 안에서 조합 | P0 | secret 노출 없이 표준 분산 학습 제출. template 버전 추적 |
| NEW-02 | 최소 실행 보호시간 — KAI-05·VOL-09 | 새로운 정책 | 회수 가능 학습도 재시작 후 일정 시간 스케줄러 회수 보호 | P1 | 반복 경쟁에서 초기화만 반복하지 않으며 보호 종료 후 회수 가능 |
| NEW-03 | 과거 사용량 기반 fair-share — KUE-06·KAI-02·SLM-07 | EFF-07 구체화 | 최근 사용량과 대기시간을 반영, 사용자에게 정책 설명 | P1 | 단기·장기 사용자의 대기 분포 확인. 월 예산 차단과 별도 표시 |
| NEW-04 | 호환 가능한 GPU 대체 선택 — KUE-03 | 새로운 제출 옵션 | 사용자가 GPU 모델 하나 대신 허용 모델·VRAM·노드 조건 지정 | P1 | 대체 GPU 선택 이유·예산 가중치를 표시하고 금지 유형에는 배치 안 됨 |
| NEW-05 | 외부 admission 검사 — KUE-07 | CORE-06·UX-03 확장 | 데이터 준비, 접근 승인, 예산 예약이 끝나야 실행 허용 | P0 기반 | 검사 timeout·실패 사유 표시. 검사 실패 시 GPU 무기한 점유 없음 |
| NEW-06 | 예약·예산·상한을 다른 객체로 관리 — VOL-04·RUN-02·SLM-04 | CORE-02·06 구체화 | 기본 몫, 전용 자원, 초과 상한, 누적 예산을 분리 | P0 | 기본 몫이 남을 때 대여 여부를 정책대로 처리. 예산 중복 차감 없음 |
| NEW-07 | 탄력적 worker 범위 — KAI-08·KUE-13 | 새 고급 실행 모드 | 지원하는 학습만 최소·최대 worker 수를 지정 | P2 | resize 후 학습 정상 진행·batch 의미·checkpoint 복구 검증 |
| NEW-08 | 단편화 비용을 고려한 재배치 — KAI-06·07 | EFF-05 구체화 | checkpoint 가능한 작업에만 재배치 허용, 손실보다 효익이 큰 경우 적용 | P2 | 큰 작업 대기 감소와 재시작 손실 GPU·시간을 함께 비교 |
| NEW-09 | topology의 필수·선호 조건 — RUN-08·VOL-06·KAI-04 | CORE-07·EFF-04 확장 | 같은 고속 통신 영역은 필수, 같은 랙은 선호 등 계층 표현 | P0 기본 | 필수 조건 위반은 대기, 선호 완화는 사용자에게 이유 표시 |
| NEW-10 | 시간 예약·자동 반환 — SLM-05 | CORE-06 구체화 | 시연·큰 학습·점검 용량 예약, 미사용 예약의 반환 정책 추가 | P2 | 예약 충돌·연장·취소·미사용 처리 확인 |
| NEW-11 | 예측 기반 backfill — SLM-06 | EFF-06 구체화 | 큰 작업 시작을 늦추지 않는 짧은 작업을 빈 시간에 실행 | P2 | 예약 작업 지연 여부 검증. 부정확한 ETA에만 의존하지 않음 |
| NEW-12 | 실험 복제와 변경 비교 — CLR-01~03 | UX-04·08 구체화 | 코드·환경·파라미터·데이터 변경 diff와 재실행 | P0 최소/P1 비교 | 이전 작업과 달라진 항목을 확인하고 재현 가능 |
| NEW-13 | 데이터 조회 조건 버전 — CLR-09 | UX-08 확장 | 파일 버전뿐 아니라 필터·샘플링·분할 조건 기록 | P1 | 동일 조건 재실행 시 같은 데이터 집합을 추적 |
| NEW-14 | 전처리→학습→평가 Pipeline — CLR-04 | EFF-03 구체화 | 단계별 CPU/GPU 자원을 다르게 요청 | P1 | 전처리 실패 시 GPU 학습 미실행, 필요 단계부터 재시도 |
| NEW-15 | 실험 묶음·동시성·총 예산 — CLR-05·SLM-08 | 새로운 사용 단위 | HPO·평가 배열을 하나의 묶음으로 제출·취소·관측 | P1 | 자식 작업이 총 동시성·예산을 넘지 않고 일부 실패가 식별됨 |
| NEW-16 | 모델 registry와 실행 계보 — CLR-10·11 | 결과 관리 확장 | 배포 모델에서 학습·코드·데이터·평가 결과로 이동 | P1 | 운영 모델의 원본 실험을 추적. 배포 승인은 별도 정책 |
| NEW-17 | 스케줄링 설명 타임라인 — KAI-11·KUE-12 | UI-01·02 구체화 | quota 확보, 승인, topology 대기, 회수의 근거를 사용자 언어로 표시 | P0 | raw Kubernetes 이벤트 없이 대표 대기 원인을 이해 |
| NEW-18 | 미래 멀티클러스터 확장 — KUE-11 | 새로운 확장 방향 | 작업 스키마에 대상 자원풀·데이터 위치를 분리 | P2 | 데이터 접근·secret·예산 귀속을 유지하며 다른 클러스터에 dispatch |
| NEW-19 | Request/Limit 기반 GPU 공유 — RUN-09·KAI-09 | EFF-10 구체화 | 작고 변동이 큰 개발·인퍼런스에 공유 옵션 제공 | P2 | OOM·간섭·응답시간·가중 회계 검증, 기본 exclusive와 구분 |
| NEW-20 | 비용·사용량 귀속 화면 — CLR-13·SLM-04 | UI-03·지표 확장 | 팀·사용자·작업·GPU 유형별 할당시간·추정 비용 조회 | P1 | 원장 합계와 화면 합계 일치, 실패·재시도 차감 기준 설명 |

## 3. 우선 참고할 설계와 근거

### 3.1 Run:ai의 자산 조합

공식 기능: 작업 템플릿, 환경, scope가 있는 credentials를 관리한다. 우리 적용안은 이를 사용자에게 환경 선택→데이터 선택→자원 선택의 짧은 제출 흐름으로 제공하는 것이다. [템플릿](https://run-ai-docs.nvidia.com/self-hosted/2.22/workloads-in-nvidia-run-ai/workload-templates), [Credentials](https://run-ai-docs.nvidia.com/self-hosted/workloads-in-nvidia-run-ai/assets/credentials)

### 3.2 Kueue의 실행 승인 확장 지점

공식 기능: 외부 검사를 admission 과정에 포함한다. 우리 적용안은 예산 확인과 데이터 준비를 여기에 연결하는 것이다. 월간 예산 원장 자체는 Kueue 기본 기능으로 간주하지 않는다. [Admission](https://kueue.sigs.k8s.io/v0.19/docs/concepts/admission/)

### 3.3 KAI·Volcano의 회수 보호

공식 기능: KAI의 minimum runtime, Volcano의 CDP는 반복 회수를 완화한다. 우리 적용안은 재개 비용·최대시간과 조합한 보호 정책이다. 예시로 10분 보호를 검토할 수 있으나 수치는 실제 준비·checkpoint 시간을 보고 정한다. [KAI 변경 기록](https://github.com/kai-scheduler/KAI-Scheduler/blob/main/CHANGELOG.md), [Volcano CDP](https://volcano.sh/zh-hans/docs/userguide/user_guide_how_to_use_cdp_plugin/)

### 3.4 Slurm의 예약과 backfill

공식 기능: 특정 시간·사용자·자원 예약과 우선 작업을 늦추지 않는 backfill을 제공한다. 우리 적용안은 시연·큰 학습 예약과 취소·미사용 자동 반환을 포털로 제공하는 것이다. 자동 반환의 조직별 규칙은 자체 정책이다. [예약](https://slurm.schedmd.com/reservations.html), [Backfill](https://slurm.schedmd.com/sched_config.html)

### 3.5 ClearML의 재현과 계보

공식 기능: Task 복제, Pipeline, 모델 registry를 제공한다. 우리 적용안은 실행 결과에서 바로 재실행·비교하고, 배포 모델에서 원본 실험으로 돌아갈 수 있는 흐름이다. [Task 복제](https://www.clear.ml/docs/latest/docs/getting_started/reproduce_tasks/), [Pipeline](https://www.clear.ml/docs/latest/docs/pipelines/), [Model Registry](https://clear.ml/docs/latest/docs/model_registry/)

## 4. 구현 계층 제안

| 계층 | 책임 | 기존 엔진 활용 또는 자체 작업 |
|---|---|---|
| 사용자 포털·CLI | 템플릿·데이터·자원 선택, 상태·예산·알림 | 기존 UI 평가 후 필요한 UX만 추가 |
| 조직 정책 | 신원·팀·허용 queue·예외·시간 정책 | 인증·RBAC·admission 정책 연동 |
| 예산·텔레메트리 | 예산 원장·ETA·heartbeat·checkpoint 상태 | 조직 요구에 맞춘 개발 가능성이 큼 |
| 실행 controller | worker 생성·rank·종료·재시도·학습 실행 | Trainer·JobSet·VolcanoJob 등 검증된 경로 |
| admission·scheduler | quota·대여·gang·topology·회수 | Kueue/KAI/Volcano/Run:ai 중 목적에 맞게 구성 |
| serving | 배포·트래픽·자동 확장·응답 목표 | 별도 serving 계층 또는 제품 내 통합 기능 |
| 인프라 | GPU driver·네트워크·저장소·모니터링 | 하드웨어와 Kubernetes 호환 구성 |

Kueue와 Pod scheduler는 계층이 다르므로 연동 가능한 구성이 존재한다. 다만 여러 엔진이 quota·회수를 중복 결정하도록 무계획하게 결합하지 않는다. 먼저 하나의 검증된 조합으로 PoC를 한다.

## 5. 제안 도입 순서

### 1단계: 신뢰할 수 있는 공용 실행

- CORE-01~07의 세부 정책 확정과 2노드 실제 학습.
- NEW-01 템플릿·자산, NEW-05 사전 검사, NEW-06 quota 의미 분리.
- NEW-09 topology 기본, NEW-12 재실행, NEW-17 상태 설명.
- 로그·checkpoint·제한된 재시도·권한 강제·운영 감시.

월간 예산이 운영 시작의 필수 조건이면 원장을 1단계에 포함한다. 아직 결정되지 않았다면 단순 동시 quota와 최대시간부터 시작할 수 있다.

### 2단계: 효율과 반복 실험 개선

- 최소 실행 보호, 과거 사용량 공정 배분, GPU 대체 선택.
- 데이터 버전, Pipeline, 실험 묶음, 모델 계보, 비용 귀속.
- 실제 대기·실패·준비시간 자료로 정책 조정.

### 3단계: 복잡한 최적화

- 탄력적 worker, 재배치, 시간 예약·backfill, GPU 공유, 멀티클러스터.
- 기능을 하나씩 추가하고 학습 손실·서비스 지연·운영 부담까지 비교.

## 6. 설계상 금지할 오해

- ETA가 짧다고 무조건 우선 실행하면 긴 작업이 굶을 수 있다.
- GPU 사용률이 낮다고 바로 종료하면 정상 평가·저장·인퍼런스를 끊을 수 있다.
- worker 수를 바꿔도 학습 의미가 자동으로 보존된다고 가정하지 않는다.
- consolidation을 모든 모델의 무중단 이동이라고 설명하지 않는다.
- 팀 기본 몫과 전용 예약을 혼동하면 공유 효율이 떨어질 수 있다.
- 예산 대시보드를 hard limit이라고 설명하지 않는다.
- 멀티클러스터 dispatch를 한 학습의 WAN 분산 지원이라고 설명하지 않는다.

## 7. 다음 문서화 항목

1. 실제 서버·GPU·네트워크·저장소 인벤토리.
2. CORE 기능의 정책 수치와 예외 처리 방식.
3. 후보 조합 2개에 대한 버전 고정 PoC 계획.
4. 사용자 제출·대기·복구 화면 흐름.
5. 예산 원장 및 작업 상태 보고 API 스키마.

이 항목들은 다음 단계 후보이며 현재 구현된 결과물이 아니다.
