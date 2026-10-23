# P1 현재 실행 차단 원인과 재개 결정

[후속 실제 수용](spark-headless-quiesce-acceptance.md): 사용자의 즉시 중지 가능 답변으로 아래67b121c 시점의 창 대기는 해소됐다. Spark gdm/Ollama 정상 중지·진단·원복과 관련160통과를 실제 완료했다. 아래 대기 문장은 당시 이력이며 같은 승인을 다시 요구하지 않는다. 제한된 RM 진단은 기존 Unknown 복구/전체 fence를 대신하지 않는다.

최초 진단 기준 `ab17714`, 유지보수 영향 후속 기준 `daac713` / schema064 / 현재 배포 image f542c21e. [검증](../evidence/p1-current-admission-boundary-2026-10-23.json). 최초 증분은 실제 읽기 전용 진단과 회귀 시험 보강이며, 후속 증분은 실제 읽기 전용 영향 조사/문서만이다. 새 물리 복구 구현·GPU 수용 완료가 아니다.

## 실제 확인한 원인

현재 Rancher subject/cluster·제품 namespace UID·완료 runtime parent32e2fe5c/head8ca52004를 재검사했다. 제품4의 UID/spec/Ready와 공유 Secret은 유지되고, 원래 DB UID06a7eb90에 TLS verify-full READ ONLY로 접속했다. 직전과 같은149객체 지문이다. DB/제품/host/GPU/RBAC/자격/원문 변경0이다.

- workstation1(TITAN RTX/amd64)과 spark-6bd6(GB10/arm64)는 모두 Node Ready이며 GPU1씩 광고한다. driver label은 각각610.43.02/580.178.04다. 이는 현재 NVML·host 프로세스·물리 GPU 유휴 검증이 아니다.
- 현재 tenant에는 **Unknown hold 1건·미소비180µCredit**이 있다. 원래 그룹 ccb70706은 UID known/ApiAbsent이고 시작·실행 기한이 지났다. ExecutionUnknown의 revision을 hold 개수로 세지 않는다.
- 기존 `CreditExecution.uncertain(tenant)` 실제 호출은 true다. 현재 allocation authority session/snapshot·release session/fact·관측 source/session/binding/raw/archive·usage report/settlement/ledger는 모두0행이다. 등록 행이 있다는 것과 실제 권위가 있다는 것을 구분한다.

`uncertain`은 tenant 범위의 미해제 Unknown/기한 초과 hold **존재 여부** 또는 과거 기간 초과 채무를 검사한다. SQL의 `LIMIT 1`은 존재 조회 최적화이지 금액 한도가 아니다. `prepare`는 가격·예산 정책보다 먼저 이를 검사한다. 따라서 **예산 추가·같은 tenant의 다른 프로젝트·같은 DB 재시작·GPU 단독 재부팅은 이 차단의 해결책이 아니다.** 실제 예산/Credit 설정을 바꾸어 시험하지 않았다.

## 두 노드를 이용한 격리의 실제 영향

현재 Kubernetes Pod 메타데이터만 추가로 읽었다. 자격/환경변수/로그/원문은 저장하지 않았다.

| 노드 | 관측 Pod | 비종료 Pod | PVC 사용 Pod | GPU 요청 Pod |
| --- | ---: | ---: | ---: | ---: |
| workstation1 | 65 | 62 | 6 | 0 |
| spark-6bd6 | 18 | 14 | 0 | 0 |

종료 Pod를 포함한 단일 시점 집계이며 Ready Pod 개수가 아니다. GPU 요청0은 host 서비스·FD/VMA·GPU 사용 부재를 보장하지 않는다. workstation1 재부팅은 현재 제품/DB 및 다른 저장소 사용 서비스에 영향을 줄 수 있다. 최초 진단에서는 host 프로세스 census·eviction·중지·재부팅을 하지 않았다. 전체 host client/storage/PDB/복구 접근 조사·서비스 소유자/중지 범위·현재 권한·원복 수단 확인 없이 drain/재부팅하지 않는다.

### 후속 실제 영향 조사 — 두 노드 전체 재부팅 대신 변경 범위 축소

`daac713`의 깨끗한 작업 트리와 원래 현재 공급 이력에서 GET/기존 SSH만 사용했다. 두 SSH boot가 Kubernetes node UID/boot와 전후 일치하며 제품4 UID/spec/Ready·DB UID는 보존됐다. root/sudo·서비스 조작·새 host observer·dump/원문 반출0이다.

- **Rancher Ready4/endpoint4가 모두 workstation1**에 있다. 과거 Spark에3/WS1에1이던 배치를 현재 상태로 재사용하면 안 된다. 지금 workstation1을 비우기 전에 별도 관리 접속/배치와 storage 보호가 필요하며 Ready4가 노드 분산/장애 수용을 증명하지 않는다.
- PVC/PV/Longhorn volume은 각6개(235/457/580의 DB와 archive)다. volume6 모두 workstation1에 attached/degraded이고 목표 replica3 중 WS1/Spark에서 running 각1, 나머지는 미배치다. CR의 running은 engine RW/데이터 일치·복구 가능성까지 증명하지 않는다. 동시 양 노드 중단이나 임의 replica 목표 감소·복제본 삭제를 하지 않는다.
- PDB4 중 양 노드 Longhorn instance-manager의2개는 각각 `disruptionsAllowed=0`이다. 일반 drain이 성공할 수 있다고 단정하거나 PDB 우회·강제 eviction을 하지 않는다.
- 기존 SSH의 NVIDIA compute query는 양쪽0행/exit0이지만, 별도 `nvidia-smi -q -x`의 Spark process 목록은 **Xorg/gnome-shell의 graphics2행**이다. 실제 driver는 WS1 610.43.02/Spark580.178.04다. `display_active=Disabled`나 compute0도 graphics 사용 부재를 뜻하지 않는다. XML 전체는 저장하지 않고 선택된 process 메타데이터만 private 보존했다. 이 목록은 kernel client/FD/VMA 전체 inventory·미래 실행 차단·반환 권위가 아니다.
- Spark의 gdm/Ollama는 active이고 WS1에는 두 unit이 없다. 양쪽 rke2-agent/docker/containerd는 active다. Ollama active가 현재 GPU 사용 중이라는 증거는 아니며, 서비스의 향후 GPU 사용 가능성과 현재 graphics2를 구분한다.

따라서 먼저 검토할 변경 창은 **Spark의 gdm 및 Ollama 정상 중지/원복**으로 좁힌다. 그래픽/원격 그래픽 세션 및 Ollama API가 중단될 수 있다. rke2-agent/docker/containerd·Longhorn/Rancher·DB/PVC는 중지/수정 대상이 아니며, 이 단계는 drain/재부팅도 아니다. 창이 정해지면 현재 boot/unit/권한을 재검사하고 원래 active 상태를 기록한 뒤 정상 quiesce→읽기 전용 재관측→합의한 창 종료 시 원복을 수행한다. PID kill·자동 driver 교체·새 수용 설치를 추가하지 않는다. **아직 창 답변이 없어 실제 중지/원복은0**이다.

이 범위 축소는 GPU 관측 전제의 외부 간섭을 조사하기 위한 것이며 기존 Unknown 차단을 해결하지 않는다. 원래 적격 복구 입력 또는 수용 대상/재진입/물리·예산 분리 결정은 여전히 별도로 필요하다. GUI 중지를 전체 fence/물리 반환 수용으로 승격하지 않는다. 이번 후속 pytest 수집/실행/통과는0/0/0이며 직전20은 재실행/합산하지 않았다. 실제 증거는 별도 private 감사78참조로 봉인했고 문서 검증을 수행한다.

## 기존 승인과 재개 경로

이 문제는 H200 부재·노드 전원·Kubernetes 권한 부족으로 확인된 것이 아니다. [기존 복구 적용성](terminal-unknown-recovery-applicability-v0618.md)의 원래 signed Close/live retained FD 공백을 새 서명·다시 검색·404로 채울 수 없다. 과거235 source365 custody는 별도 계보이며 현재580의 누락된 S1/사용자 binding을 대신하지 않는다. 원문 반출 재시도0이다.

[독립 설치457](runtime-independent-install-v0457.md)와 [현재580 설치](create-only-independent-install-v0580.md)는 이미 승인·실행된 이력이다. 현재580 역시 Unknown이 생겼으므로 **세 번째 namespace/DB/tenant를 만드는 것 자체를 해결이나 기존 승인 재실행으로 취급하지 않는다.**

재개에는 다음 중 실제 입력/운영 결정이 필요하다.

1. 원래 실행의 적격 signed 복구 자료가 별도 보관되어 있다면 **실제 보관 경로와 원래 계보**를 기존 복구 경로에 연결한다. 자료의 존재는 아직 확인되지 않았다.
2. 자료가 없다면 기존 두 GPU 노드를 독점 유지보수 창으로 전환할 수 있는지 결정한다. 이전 pilot의 실행 writer/재진입 자격·host GPU client·저장소 영향과 복구 수단을 먼저 확정하고, 이전 실행의 재진입 차단과 새 검증의 물리/제어/예산/자격 분리를 실제 증거로 검토한다. 별도 수용 대상이 필요하다면 기존580 보존·기존 DB/PVC/Unknown 불변과 신규 대상/DB/키/예산·변경 자원을 명시해야 한다. 단순 재설치/노드 재부팅만으로 이를 충족했다고 주장하지 않는다.

두 번째 경로는 노드 추가/H200을 필수로 요구하는 제안이 아니다. 하지만 기존 비종료 Pod76개가 있는 노드의 서비스 중지·자격 회수·유지보수와 수용 대상 변경은 이번 읽기 전용 진단이나 이전580 설치 재생과 다른 영향이다. **이 문서는 실행 승인이나 새로운 fence 권위가 아니며**, 새로운 대상 생성/기존 자격 철회/host 변경0이다. 운영 결정 전 또 다른 보조 검증기·동일 설치·반복 build/import를 진척으로 쌓지 않는다.

## 구현·시험·남은 티켓

생산 계약을 느슨하게 하지 않고 `tests/test_credit_execution.py`에4사례를 추가했다. 합성 Unknown180/630000과 같은/다른 프로젝트를 조합하고, API 예산 추가와 유효한 다른 프로젝트 가격/예산 설정 후에도 두 번의 admission 재시도가 `CreditExposureUncertain`으로 거절되는지 확인한다. hold·budget link·snapshot·posting·grant·reservation7테이블이 그대로이며 반환/차감0이다. SQL Unknown 설정은 **새 /tmp fixture 전용**이고 운영 복구 절차가 아니다.

관련2파일 **20수집/20실행/20통과**(신규4/기존16)·60phase·JUnit92.099초·fail/error/skip0·경고2·원래 pytest/driver exit0·고정 source4027 동일·새 PG 종료다. 전체 수집/실행0이며 직전189를 재실행/합산하지 않았다. 실제 읽기 감사38참조/최종79참조는 private 원본에 보존했다. 초기 private 감사의 과도한 `LIMIT` 금지 assertion을 존재 조회 의미에 맞게 수정했으며 생산 조건/시험 성공을 조작하지 않았다. 리뷰에서 이전 증분의 source4025를 잘못 옮긴 것을 현재 실제 manifest4027로 바로잡았다.

다음 필수 순서는 **P1 원래 적격 복구 또는 실제 위험 분리 결정 → 예약 전 원문/S1/custody·현재 권위 준비 → 동일 실행의 LWS/GPU·독립 반환·중앙 비영 정산·지원 다중노드 → 같은 수용 설치의 P2 live 사용자 여정 → P3 운영 공동 복구/동시·in-flight/최종 전체 회귀·runbook/RC**다. 기존 중앙 회계·CAS·현재 권한·불변 이력은 유지하며 첫 배포판은 미완료다.
