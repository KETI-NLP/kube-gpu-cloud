# 새 boot FIRST 읽기 수집의 짧은 SHA 고정 stdin 전송

2026-10-23 KST · 기준 `ffceb0612886e1a8185c83bbd20f7127c72ac915` · v0.829 후속 · schema064.
[검증](../evidence/first-input-stdin-transport-2026-10-23.json) · [현재 상태](status.md) ·
[직전 Spark 원복](spark-recovery-and-operand-restore.md).

## 원인과 구현

복구된 Spark에서 기존 공식 `probe_runtime_pre_reservation_inputs.py`를 읽기 전용으로
실행하려다 긴 공개 코드를 `kubectl exec -c` 인자에 넣어 전송이 거절됐다.
최초 수집/import 진단은 exit1·stdout0/stderr206을 기록했으나 private wrapper가
빈 stdout을 먼저 JSON 파싱해 **그 두 회차의 raw stderr는 보존하지 못했다**.
설치 Python·필수 모듈 import·짧은 stdin 전송은 각각 성공했고, 정확한 이전 import-only
인자를 다시 진단해 raw nginx **`414 Request-URI Too Large`**를 보존했다.
첫 두 실패의 raw 원인을 소급 확보했다고 주장하지 않는다. 권한·GPU driver 문제로 단정하거나
nginx 제한/host 설정을 변경하지 않았다. 실패한 전송에서 실제 collector 수용은 없었다.

동일 수집기에 `inputs`/`packet`/`launcher`를 추가했다. 기존 선언·파일 소유/모드·manifest·
boot·원래 프로세스·소켓 검사는 유지한다. 선언은 기존3필드만 detached 검증하고,
현재 코드와 SHA를 canonical header 한 줄, 선언을 다음 줄로 stdin에 전달한다.
짧은 launcher의 **별도 고정 expected SHA**와 header의 SHA/실제 코드 SHA가 모두 같아야
compile/exec한다. wire의 코드와 해시를 함께 바꿔도 거절하며, 비정규/중복/추가 필드·
잘린 header·개행/크기 위반을 거절한다. packet은2MiB, 선언은4096바이트로 제한한다.
main의 정확한 int0/1을 원래 종료값으로 전달하고 bool/None/다른 값·compile/main 예외는
일반 오류로 거절한다. 예외 원문/자격은 출력하지 않는다.

새 subprocess나 host 파일을 만드는 API가 아니라 기존 current/helper guard를 유지한 호출자가
공개 코드를 공급하는 도구다. 코드 SHA는 **source 신원/S1·allocation/fence 권위가 아니다**.
긴 코드를 URL 인자에 넣지 않으며 host capsule/중앙 image/RBAC 재배포도 필요하지 않다.

## 실제 새 boot 읽기 수용과 한계

기존 helper UID `5a209c69-1b17-49fe-bf2c-6e3d564e8750`와 현재 컨테이너·현재 exec 권한,
중앙 core4 UID/spec/Ready1·완료 parent/reader Secret을 전후 확인했다.
새 boot는 `1c87abbf-9d3a-4f78-b1d1-1a8e79b0b525`다.
현재 코드를 **966바이트 launcher / 12,030바이트 stdin**으로 공급해 collector exit0,
stdout3497/stderr0과 driver exit0·37명령 모두 exit0을 확보했다.

설치 prefix `runtime-pilot-514251c67fcbbeb57fcd3d7efb0a15ae`의 ARM890 manifest SHA
`f8b5b9aa5456100bf9591af0d2f7ef1d19bad3d7018329668846815f9e258b00`와
payload890개·관련 binary/런타임 설정·현재 PID1/kubelet 메타데이터를 수집했다.
temporary 읽기 FD/pidfd는 닫았으며 **후속 live original frame의 FD custody를 취득한 것이 아니다**.
`state/native-runc`는 이 수집에서 **없음**을 확인했을 뿐 생성하거나 옛 owner로 채택하지 않았다.

actual helper 전송 성공은 사용자 LWS/source/S1/Raw/archive/headACK/재전송/current의
같은 실행 수용이 아니다. 이번 GPU 호출·arm/hook·서비스 변경·설치·source365 반출·
DB/PVC/Unknown/Credit/slot 쓰기는0이다. 이전 reset 결과/fence는 여전히 미수용이고,
직전 확인한 storage degraded/RW2를 healthy나 무결성 증거로 올리지 않는다.

## 로컬 시험·실패 보존

신규22개는 실제 로컬 child Python/stdin과 **TEST 코드**로 전달/변조/경계/원래 종료값·
예외 비노출을 시험한다. 기존 파일 경쟁/교체/원래 FD 정리26개와 후보48통과 후,
관련5개 전체 파일을 동일 nodeid 집합으로 확대 검증했다.

- 최초157수집, call131실행,129통과/2실패와26 setup 오류, pytest/driver exit1을 보존했다.
  기존 TEST fixture의 긴 임시 경로가 `/runtime/state/containerd.sock`까지117바이트였다.
  제품의 Unix socket107바이트 한도를 바꾸지 않고 새 `/tmp` basetemp만 짧게 했다.
- 최종 **157수집/157실행/157통과**, 실패/오류/skip0·경고2,
  471phase·JUnit62.101초·원래 pytest/driver exit0이다. 같은5개 파일/nodeid를 유지했고
  제품/TEST 변경 없이 경로가92바이트가 되어 통과했다. 후보48/실패 회차를 더하지 않는다.
- Ruff/check·format2파일, mypy 수집기1파일, diff 검사 통과. 시험/실제 수용의 source4119 SHA는
  동일하다. 전체 프로젝트 수집/실행0·DB 시험/새 PG0이다.

감사 `/tmp/gpi.1AwK43Y0/audit-result.json` SHA
`dd611d22bc9679bc0fb86be77dfe4b3d8743fa620e14be21685e251e1b7f2595`,214참조에
실패/원래 terminal·소스·실제 current 보존을 결속했다. 실제 명령 로그는 총149개 중146 exit0/
3 exit1이며 별도 minimal 진단3개 exit0이다. 이 수와 pytest 통과 수를 혼합하지 않는다.
SQL001..064/uv.lock/원본11·동결45/역사 Raw·Gap 변경0·보존35DB 접근0이다.

## 다음 필수 개발·시험

**P1-O3/R2**의 다음은 새 boot의 실제 operator/source 입력을 원래 FD 보유 frame과 대조하고
정상 admission 가능한 전향적 실행창을 확보하는 것이다. 현재 metadata 수집이나 없는 native root를
옛 lifetime/Close·해제 권위로 재구성하지 않는다. Unknown을 새 프로젝트/tenant/source 또는
timeout/SQL로 우회하지 않으며 reset을 재시도하지 않는다.
정확 산출물로 post-arm VMA/clone→같은 사용자/source/epoch/holder의 S1/Raw/archive/headACK/
유실·재전송/current→독립 allocation/end/fence와 기존 중앙 비영 GPU 정산/다중노드를 실제 검증한다.
동일 설치 P2 여정과 P3 storage scheduling/지원 범위·복구/무결성/RPO-RTO·최종 전수/RC는
별도 필수 잔여다. **첫 배포판 미완료**이며 이번 읽기 전송 보정을 이 수용의 대체로 삼지 않는다.
