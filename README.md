# GPU Platform — Python API/CLI 개발 저장소

공용 GPU 플랫폼의 첫 로컬 개발 슬라이스다. **현재 지원: 개발 인증, 프로젝트 조회, 제출 검증·준비·조회·취소, 내구 worker, 모의 실행, 미할당 사용량 조회.** 실제 GPU 할당/학습/추론·quota 집행·OIDC·kubeconfig 발급은 아직 지원하지 않는다. `/api/v1/capabilities`에 이를 표시한다. UI 없이 실행한다.

- 시작 설계: [v0.3 구현 계약](docs/design/implementation-contract.md)
- 현재 상태·다음 작업: [status](docs/design/status.md)
- 구현 증거와 요구사항별 남은 범위: [개발 검증 기록](docs/design/development-evidence.md)
- 전체 설계: [문서 색인](docs/design/README.md)

## 로컬 실행

검증 환경은 Linux amd64/Python 3.12다. 의존성은 uv.lock에 고정했다. 새 shell에서 작업 디렉토리를 이 저장소로 지정한 뒤 실행한다.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install uv==0.12.15
.venv/bin/uv sync --all-packages --frozen --cache-dir .uv-cache
.venv/bin/python scripts/local_postgres.py
.venv/bin/gpu-platform-server init
```

로컬 PostgreSQL은 pgserver 배포물의 PostgreSQL 16.2 바이너리를 사용한다. 외부 TCP를 열지 않고 소유자 전용 디렉토리의 Unix socket만 사용한다. 이 바이너리는 개발 시험 전용이며 운영 DB 지원 버전의 결정이 아니다. Docker나 기존 Conda 환경을 변경하지 않는다. DB/config/token은 Git에서 제외된 `.local/`에 저장한다. 기본 개발 신원 alice/bob은 서로 다른 프로젝트에 속한다. init은 기존 계정을 재활성화하거나 credential을 회전하지 않는다.

터미널 1:

```bash
.venv/bin/gpu-platform-server api
```

터미널 2:

```bash
.venv/bin/gpu-platform-server worker
```

API는 `127.0.0.1:8000`에만 bind한다. 운영 profile은 아직 시작할 수 없다. CLI 기본 credential은 `.local/alice.token`이며 명령행에 token 원문을 넣지 않는다.

```bash
.venv/bin/gpuctl whoami
.venv/bin/gpuctl capabilities
.venv/bin/gpuctl projects
.venv/bin/gpuctl workload submit examples/fake-workload.json --key example-001
.venv/bin/gpuctl workload list 11111111-1111-4111-8111-111111111111
.venv/bin/gpuctl usage 11111111-1111-4111-8111-111111111111
```

제출 응답의 ID로 이어간다.

```bash
.venv/bin/gpuctl workload status WORKLOAD_ID
.venv/bin/gpuctl operation wait OPERATION_ID --timeout 30
.venv/bin/gpuctl workload cancel WORKLOAD_ID --revision 1 --key cancel-001
```

`submit operation Succeeded`는 **모의 실행 의도 저장 완료**다. 작업은 Preparing에 머무르며 `FakeComputeNotImplemented`를 표시한다. 실제 GPU를 사용하거나 연산을 수행하지 않는다. 취소 operation은 fake tombstone/반환 증거 후 완료된다. worker가 없으면 Accepted가 유지된다. 네트워크 응답 유실 시 같은 입력과 `--key`를 재사용한다. wait timeout은 취소가 아니다. 취소 재시도는 원래 revision/key를 함께 사용한다.

프로세스는 Ctrl-C로 종료하고 DB는 다음으로 중지한다. 데이터는 남는다.

```bash
.venv/bin/python scripts/local_postgres.py stop
```

## 검증과 패키지

```bash
.venv/bin/ruff check packages scripts tests
.venv/bin/ruff format --check packages scripts tests
.venv/bin/mypy packages/server/src packages/agent/src packages/client/src packages/cli/src packages/training-sdk/src
.venv/bin/python scripts/openapi.py --check
.venv/bin/pytest -q
```

pytest는 임시 PostgreSQL database/Unix socket과 loopback HTTP 서버를 만들고 종료 후 정리한다. 기존 DB·클러스터를 사용하지 않는다. 네트워크/socket이 제한된 실행 환경에서는 해당 로컬 실행 권한이 필요하다. OpenAPI 변경은 `scripts/openapi.py`로 생성해 검토한다. CI workflow는 같은 검사를 정의하며 원격 실행 결과는 아직 없다.

`packages/server`의 module port/application과 DB/runtime adapter를 분리했다. `agent`는 명령 식별/ACK 계약, `training-sdk`는 진행 값 타입만 구현되어 있다. 실제 agent/report 전송은 후속이다. CLI/client와 SDK는 각각 서버/Kubernetes 없이 독립 설치 검증했다.

실제 테스트 클러스터 대상은 기존 합의한 test_cluster.yaml의 local context다. 첨부 kubeconfig는 저장소에 포함하지 않는다. 기본 KUBECONFIG를 자동 사용하지 않는다. 실제 설치·권한·GPU/시간 범위와 runtime 호환/종료 증거를 검증한 다음 Kubernetes adapter를 연결한다.
