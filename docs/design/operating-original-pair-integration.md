# 두 원래 실행 주체의 S1·중앙 정산·claim 통합

2026-10-30 · 기준 `e56d4085` · v0.829 후속 / schema066 유지.
[검증](../evidence/operating-original-pair-integration-2026-10-30.json) ·
[운영 계약](first-release-operating-contract.md) · [직전 구현](operating-central-settlement.md).

## 닫은 로컬 검증 공백

서로 다른 두 원래 owner 프로세스가 같은 서명 S1로 실제 로컬 HTTP API·새 `/tmp` PostgreSQL을
사용한다. 중앙 이력 공급자나 정산 receipt를 양성 TEST 응답으로 바꾸지 않는다.
기존 사용량·독립 심사·원자 정산·Credit·감사와 정산 후 원래 claim CAS를 재사용했다.
제품·script·SQL 변경이나 새 회계기는 없다.

GPU/root/kernel/systemd/BPF·NRI 및 native creator index의 양성은 기존 **TEST fixture**다.
서명·원문·HTTP·DB·심사·정산의 로컬 실동작을 실제 GPU 반환·fence·두 노드 LWS 수용으로 해석하지 않는다.

```text
서로 다른 원래 rank 0 / rank 1 owner
  → 각 source 등록·grant 전 원래 S1 prefix 중앙 pin
  → Open/사용량 → 원래 Close·운영 영수증·raw/headACK·S1 보관
  → 별도 publisher attest → 다른 reviewer의 현재성 재검사·기존 원자 정산
  → 각 원래 owner가 실제 중앙 receipt 새 조회 → 기존 claim CAS·같은 S1 결과
```

## 세 통합 사례와 TEST 보정

`tests/test_operating_pair_integration.py`는 세 parent 사례를 수집한다.
각 사례는 `tests/operating_pair_actor.py::test_actor`를 두 자식 프로세스에서 명시 실행한다.
자식 파일은 기본 수집 패턴에 넣지 않으며 자식 6통과를 parent 3개에 더하지 않는다.

1. 정상: 실제 입장된 spec/group/rank로 source·pin·Open·사용량·Close·보관·challenge·독립 attest를
   처리한다. 승인 전 claim을 거절한다. 네 개의 같은 승인 경쟁 요청이 한 결정으로 귀결되고,
   해당 attempt의 비영 Credit 정산 뒤 두 원래 claim CAS가 완료된다.
2. 응답 유실·재시작: 실제 중앙 보관 commit 후 응답 유실을 주입한다. 같은 주소의 새 API app에서
   같은 원문만 재전송해 return 두 개를 유지한다. claim 결과 내구 기록 후 응답 유실도
   같은 원래 owner의 새 중앙 조회로 복구한다.
3. source 철회: attest 후 승인 직전에 rank 1의 원래 release source를 실제 API로 철회한다.
   네 승인 모두 현재성 검사에서 거절되고 결정 0건·해당 hold Unknown·두 claim 보존이다.
   timeout이나 SQL로 해제하지 않는다.

API 부재는 stop/challenge의 입력일 뿐 반환 근거가 아니다.
사용량에 기록된 원장을 attest/승인/claim이 중복 변경하지 않는지 대조한다.
준비 단계의 다른 attempt에 있는 Released/0 hold를 이번 비영 실행과 혼동하지 않는다.

기존 image TEST의 rank 문자열 한 곳만 `str(target.rank)`로 매개변수화했다.
나머지 AST와 단언은 그대로다. 입장 spec을 재생성해 교체하지 않으며, 새 TEST 준비 때만
현재 admission 시간/boot를 선택해 서명·기동 전에 고정한다. 옛 원문 시각을 소급 수정하지 않는다.

## 실제 시험과 증거

같은 **4,533개 소스 SHA**에서 관련 3전체파일 **55수집/55실행/55통과**다.
pair 3개와 기존 image/policy 52개·실패/오류/skip 0·경고 합 4·pytest/runner exit 0을 기록했다.
별도 자식 6개도 통과했다. 전체 **32,453은 수집만**이며 최신 전수 성공이 아니다.
새 `/tmp` PG는 모두 종료·pidfile 0이며 보존35DB는 기동·migrate하지 않았다.

각 원래 return/final S1·명령 transcript·JUnit/log와 중앙 pin/return/해당 attempt hold/결정을
비공개 backup에 보존했다. 감사에서 서명 replay·literal prefix·같은 return 본문/해시·
정산 후 S1 연장과 정상/철회별 claim 결과를 다시 대조했다. 자격 파일·키는 보존 대상이 아니다.

증거 export 첫 실행은 DB bytea를 JSON으로 바로 쓴 오류로 3실패했다.
원문이 canonical byte와 같음을 단언한 뒤 decode하는 TEST export만 고쳐 재실행을 통과했다.
수정 전 진단은 PID/start tick/전체 명령/UID/가짜 KUBECONFIG를 대조해 자기 pytest만 SIGINT로
중단·PG 정리했다. 부분 101통과·초기 진단·직전 754통과는 최종 55에 가산하지 않는다.

제품 927파일/`41b8353f`는 직전과 같고 기존 설치 7wheel의 전체 bytes를 다시 대조했다.
이번 새 공식 CLI/TLS/DB 여정은 0이다. 직전 설치 통과를 새 pilot 수용으로 바꾸지 않는다.
Ruff check/format 3파일·diff·SQL001..066/lock/원본11/동결45 보존을 확인했다.
제품 타입 변경 0이므로 이번 새 mypy 실행은 없다.

## 같은 최신 실행물의 offline 공급 준비

현재927/`41b8353f`의 AMD64·ARM64 V6 capsule을 backup에 보존했다.
[공개 전달 metadata](../../.local/release-operating-offline-41b8353f65ed/delivery.json)의 SHA는
`e99ce921648969107370b8615197107923ca44049859cccc5f175ebc85873b2a`다.
선언한 새 prefix는 `/var/lib/gpu-platform/runtime-pilot-41b8353f65ed000dc1aaf2169417b9e3`이며
실제 host에는 만들지 않았다. 원래 installer/probe와 분리된 FIRST 모듈 3개도 같은 전달 묶음으로 고정했다.

- AMD64: 144,168,960바이트·SHA `1b76ec444aa88648f6ca130dd02edae2951166727e5e391a34091dc7aeb0365b`.
- ARM64: 138,700,800바이트·SHA `6dbdf922aefab07ba5d5f24c26aa7c431c47c79c95ac9aa7faa0f8db985dcf02`.

기존 해시 검증된 제품7wheel은 재사용했으며 새 wheel 빌드로 표시하지 않는다.
native6은 현재 입력으로 실제 새 빌드했고 이전915의6 ELF와 모두 bytes 동일하다.
고정 Go/upstream1409·native 입력을 대조하고 새 pair manifest에는 현재927 payload를 결속했다.
각 capsule은 기존45artifact+manifest이며 이전915 대비 agent/evidence/server wheel·runtime.toml
네 artifact만 다르고 나머지41은 같다. 현재 uv.lock의 offline export·dependency31·원래 pause image와
양 아키텍처의 새 local byte staging 전체 해시/크기/mode를 검증했다.
새 Go 시험·ARM 실행·host 설치·공식 CLI/P2 사용자 여정으로 수를 늘리지 않는다.

준비 script의 cache 경로 누락, 기존 staging 이름 재사용 거절, metadata의 중복 architecture 키 오류를
각각 기록하고 기존 출력은 덮어쓰지 않았다. 명시적 private offline cache와 새 staging 경로에서 마무리했다.
이미 만든 AMD64 capsule도 새 결과와 bytes가 같은지 대조한 뒤 보존했다. 제품 설치 guard는 그대로다.
공개 임시 staging은 `/tmp`의 자기 디렉터리 약1.59GiB이며 전달물·내구 증거는 backup에 별도 보존한다.
비밀/키/DB 데이터 포함0·이전 전달8파일 보존·실제 GPU/cluster 변경0이다.
별도 supply 감사54참조의 SHA는 `3025485654e30106525bdc8da65e7815ebe936537b7720b9ac7ba01e3aeaead0`다.

## 실제 환경과 다음 필수 티켓

2026-10-30 07:44:07 UTC에 실제 자기 인증과 node/namespace/deployment metadata를 읽었다.
Spark·workstation1은 GPU allocatable 각 1·Ready이며 기존 UID/boot를 기록했다.
product/system namespace Active·API와 worker 3개 각 1/1이다. 이는 GPU 건강/권한·반환 검증이 아니다.
privileged exec·Secret/DB 읽기·실제 mutation 0이며 다음 실제 작업 전에는 그 시점의 현재성을 재확인한다.

다음 **P1-O3/R2**는 이번 준비한 동일 cohort의 실제 전달·설치 뒤 같은 비영 GPU/LWS 실행에서
이번 두 원래 S1→중앙→claim과 선언 지원 다중노드를 수용하는 것이다.
이어 동일 설치 P2 offline TLS/분리 DB 역할/사용자 API·CLI·worker 여정과
P3 복구·운영 runbook/RC·최종 고정 전수다. 완료한 로컬 연결·내부 backing 연구·더 높은 kubeconfig·
H200·Rancher 이동을 새 gate로 반복하지 않는다. 첫 배포판은 미완료다.
