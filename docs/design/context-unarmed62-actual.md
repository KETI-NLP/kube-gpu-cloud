# Spark context 62link 단회 비활성 검증 — 실제 수용

2026-10-24 · 개발 v0.829 / schema064 · 검증 기준 `e61f1b7415a86faa2f13af104713ecc87e561621`.
[검증 증거](../evidence/context-unarmed62-actual-2026-10-24.json) · [현재 상태](status.md).

## 완료한 범위

사용자가 “추가 4지점 포함 비활성 62link 단회 검증 승인”으로 답한 정확한 범위를 실행했다.
[이전 사전 검사](context-unarmed62-preflight.md)의 승인 미수신·시도 0은 당시의 이력이며,
현재 차단 조건이 아니다. 공개 코드 4,425바이트의 SHA256은
`b013debe1372942293c671784645b8f2f9b93da5f1965442df21e0624fc08c32`로 그대로다.
과거 pending 파일의 승인 false 필드는 수정하지 않고 직접 응답을 새 기록에 결속했다.

기존 `_VMACapture`를 `joint=True, mapping_context=True`로 한 번 열었다. 실제 Spark에서
기존 58개와 `nv_add_mapping_context_to_file`, `nv_get_file_private` entry/return 4개를
합친 **62link 모두 검증에 통과**했다. 새 source·상태 권위·회계기·allocator는 만들지 않았다.
정확한 설치897/중앙 image9b591ea4가 이미 공급돼 있어 재빌드·재설치·반입·CAS도 하지 않았다.

이것은 node-global kernel probe/JIT의 실제 장착 시험이다. 단순한 로컬 합성이나 비장착
program-load 시험이 아니다. 다만 관측 scope는 합성/미적격이며, native arm word가 0인
상태에서만 검사했다. arm/seal/sample/boundary·사용자 GPU 호출·source/S1 발행은 없다.

## 실제 결과와 정리

- 실제 시도 1회, qualification true, 실패 목록 비어 있음. 자동 재시도·다른 helper 우회 0회.
- 62개 link/program ID가 각각 유일하고 두 번 읽은 coverage가 같다. 모든
  `kernel_probe_missed`, `BPF_recursion_missed`는 0이다. 이는 비활성 검사 구간의 값이지
  실제 사용자 부하 중 무손실 관측·전체 lifetime coverage를 보증하지 않는다.
- 준비 완료 시 자기 추가 FD는 291개였다. 원래 capture의 역순 소유 정리가 성공했고
  닫힘/close 결과 true·전후 원래 FD 집합 일치를 확인했다. 이전 58link의 273개는 과거
  별도 실행이며, 이번에는 62link를 다시 열거나 58link를 별도로 반복하지 않았다.
- 내부 45초 제한 코드를 바꾸지 않았다. arm false, VMA samples 0, GPU calls 0,
  source/S1/accounting authority false다. 공개 결과에는 주소나 관측 원문 대신 소유 link의
  ID/tag/miss와 검사 결과만 있다. host 파일·pin·daemon·서비스·노드 설정 변경은 없다.
- 실제 기록 명령은 사전 30 + 실행/사후 33 = 63개, 모두 exit0이다. 이는 kubectl 읽기·
  exec 영수증 수이며 BPF 실행 63회가 아니다. 원래 사전/실행 driver 두 개도 exit0이다.

새 HEAD와 전체 4,217파일 SHA를 고정하고 현재 user-25cp2 권한·namespace UID·Spark
UID/boot `1c87abbf-9d3a-4f78-b1d1-1a8e79b0b525`·기존 helper UID/restart3/
privileged/RO host root·제품4개/OIDC UID/spec/Ready를 전후 대조했다. reader/shared
Secret은 메모리에서만 비교했고 raw 자격을 출력·커밋하지 않았다.

새 완료 plan64cea37b/head3771f9d5는 전후 동일하다. 같은 prefix
`/var/lib/gpu-platform/runtime-pilot-209b6e2e78c767b983c755770918c93e`의
device66306/inode11822858/uid0/mode0700·manifest SHA
`b8807dc1371ae5f0cfc6ae5dfdb8f867fc576b3948b1d5ddfc274db73f33566d`·전체897파일 SHA를
실행 전후 읽기 검증했다. kernel7.0.0-1019-nvidia/driver580.178.04·공개 joint/context ABI·
compiled/loaded build도 같다. 이 보존 확인에 DB149 재조회나 실제 사용자 작업은 포함되지 않는다.

## 관련 로컬 회귀와 증거 수준

같은 4,217파일 SHA에서 기존 3개 전체 TEST 파일을 새 원래 pytest 한 번으로 실행했다.

- `test_rm_mapping_context_capture.py`: 32개.
- `test_runtime_vma_context_verifier_probe.py`: 75개.
- `test_rm_vma_custody_capture.py`: 26개.

**133수집 / 133실행 / 133통과**, setup/call/teardown 399phase, pytest/driver exit0,
JUnit 16.608초, 기존 deprecation 경고 2개다. 신규 TEST 0개·전체 프로젝트 수집/전수 0회이며
이전 71/323/324 등의 결과를 합산하지 않는다. 새 PostgreSQL fixture 0개, /tmp PG 잔여 0이다.
ABI 선행 거절·부분 attach/cleanup 실패·원래 자원/owner/FD 치환·현재성 상실·잘못된 계획·
기존35/37 호환·독립 backend 경쟁·cold process에서 qualification 채택 거절을 로컬로 확인했다.
이 실패/경쟁/재시작 시험은 fake UAPI/합성 포트이며 실제 노드 장애 주입은 아니다.

고정 공개 packet 두 개의 compile/AST를 다시 확인했다. 코드의 원래 enter 한 번과
arm/seal/sample/boundary 호출 부재를 검증했으며 실제 결과와 구분한다. 실제 과정과 관련
시험의 전후 4,217파일 SHA는 모두 같다. 제품/TEST/SQL/lock 변경 0이다.

감사 `/tmp/gp-context62-actual.vKNyw3AZ/audit-result.json` SHA256
`3d6eb116f5a1a25a5aa55690eea4deb901dbcd9e33a2cae7d2574fbd254244a0`의 108참조가
고정 승인 코드·원래 PID/birth/session·명령 영수증·actual 결과·collection/phase/JUnit/
terminal/source를 결속한다. 원래 driver는 모두 종료했다. 문서 커밋 뒤 이 e61f1b74용
일회 guard를 재생하거나 과거 결과를 새 source 검증으로 재라벨하지 않는다.

## 미완료 조건과 다음 개발·시험

다음 필수 티켓은 **P1-O3/R2의 같은 실제 사용자/source 실행창 연결**이다. 이번 단회
unarmed 승인은 소진됐고 실제 표본 수집·source 활성화·사용자 GPU 실행 승인은 아니다.
다음 효과를 기존 승인과 대조하되 완료한 설치/CAS/비장착/58/62 검증을 반복하지 않는다.

1. 기존 source/epoch/holder의 현재 권한·동일 실행 신원을 공식 경로에 결속한다. 원래
   S1의 signed Raw COMMIT·archive/head/ACK와 유실/재전송·키 없는 재시작/current를
   실제 실행으로 검증한다. 새 source로 과거 Gap을 소급 증명하지 않는다.
2. 같은 실행의 적격 독립 allocation/backing·공유/위임/deferred/GSP 종료·future-launch
   fence 출처를 확보·검증한다. 이 context 장착·Root/file 라벨·공개 VMA free나 ACK로
   물리 반환을 추정하지 않는다. GPU reset 재시도·driver/서비스 변경으로 대체하지 않는다.
3. 이 증거를 기존 중앙 usage/release·원장·Credit 심사에 전달해 같은 사용자 비영 GPU
   정산과 다중노드 학습/추론을 수용한다. 이어 같은 설치의 P2 공식 API/CLI/worker 여정과
   P3 무결성·공동복구/RPO-RTO·동시/in-flight·최종 전체 회귀/RC를 완료한다.

보존35DB·source365 host 키/원문 접근 0, DB149 재조회 0, Unknown/Credit/slot 쓰기 0이다.
SQL001..064/uv.lock/원본11/동결45·역사 signed Raw/Gap은 보존한다. 이번 성공은 독립
물리 권위·실제 사용자 LWS 정산·P2/P3 수용이 아니며 **첫 배포판은 아직 미완료**다.
