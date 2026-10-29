# 정산 완료 복구915/8863의 offline 공급·설치 코드 검증

제품 소스 `7eee086777cee97c9c0d44e4d30504bc54497195` / v0.829 후속 / schema064 / 2026-10-30 KST. [검증](../evidence/settled-recovery-offline-cohort-2026-10-30.json) · [구현 계약](settled-orphan-metadata-retirement.md). 최신915파일을 실제 설치 가능한 같은 입력 묶음으로 고정했다. 이번 제품·script·TEST 소스 변경은0이다. 로컬 공급/설치 시험을 실제 Root/GPU/P1/P2/P3 수용으로 확대하지 않는다.

## 공급물과 보존

payload SHA는 `8863a200aedca8a7afa67022b4a1bb68ac004d96741045ef4b1575c9e138ecf8`다. 선언 prefix는 `/var/lib/gpu-platform/runtime-pilot-8863a200aedca8a7afa67022b4a1bb68`이며 실제 host 경로를 만들거나 부재를 확인하지 않았다. [전달 metadata](../../.local/release-settled-offline-8863a200aedc/delivery.json)에 공개7파일+metadata1파일을 결속했다. backup의 새0700 디렉터리·파일0600·O_EXCL·파일/디렉터리 fsync로 보존했다. 자격·키·DB 데이터는 포함하지 않는다.

| 공개 공급 파일 | bytes | SHA256 |
| --- | ---: | --- |
| amd64-inputs.tar | 144148480 | `48d057e6323347135b0228c38f2e3f570612c9f24589167d3b3f27b42caaa209` |
| arm64-inputs.tar | 138670080 | `41fc32e89467561c9d08f25b02fad3c3adad72a6e398f5bda5093b829c66f55b` |
| install_runtime_pilot_inputs.py | 56115 | `e6dfbe7c4e8e521b9959a2a8fed262afdd101a1ba4c33040f8d8440f8f89bc36` |
| runtime_first_driver_probe.py | 19073 | `8ca546e455b1b7aa3b2ba2671af581304c451003b95103b9e46e6080dc61ed41` |

별도 `scripts/runtime_first_kubelet.py`, `scripts/runtime_original_installer_port.py`, `scripts/runtime_original_native_frame.py`도 각각 기존 상대 경로·bytes/SHA로 고정했다. FIRST/설치자 모듈을 V6 artifact에 추가하거나 독립 새 실행기로 만들지 않았다. 각 capsule은 기존45artifact+manifest이며 이전914/87d4 대비 agent wheel·runtime.toml **2artifact**만 달라지고 나머지43은 같다. manifest metadata도 새915에 결속된다. 현재 lock export·dependency31·원래 pause image·모든 artifact의 bytes/SHA/mode를 검증했다. 옛 공급물8파일도 재대조·보존했다.

새 wheel7과 native6의 실제 빌드를 수행했다. 기존 고정 도구161·upstream1409·Go/native 입력을 대조했고 버전/의존성/uv.lock 변경·추가 다운로드0이다. native6은 새 출력에 실제 빌드한 뒤 이전914의 ELF와 **6개 전부 bytes 동일**함을 확인했다. 이전 파일을 복사해 새 빌드로 표시하지 않았다. 원래 같은 upstream 경로를 사용했으며, 과거 b0b5→914의 서로 다른4 ELF 이력을 바꾸지 않는다. pair manifest는 현재915 전체 Python payload와 native 입력을 다시 결속한다.

## 공식 설치와 설치된 코드의 실제 시험

기존 공식 `verify_release_install.py`로 새 venv에 dependency31/product7을 완전 offline 설치했다. CLI27·runtime import51·recovery help3·제품915 bytes를 검증했다. 제품 개발 src bridge는0이다.

별도 새 offline 설치 환경에서 관련12전체파일의 **고유339수집/339실행/339통과**를 수용했다. 신규 정산 완료40·기존 keeper/Owned/prefix118·기존 claim/FD/중앙 정산181이며 ID 중복0·최종 실패/오류/skip0·경고15·JUnit 합1903.260초다. 시험마다 setup/teardown/session 종료에 설치915 bytes와 로드된 모든 제품 module의 설치 위치를 검사했다. 제품 `packages/*/src` bridge/PYTHONPATH가 없다. tests/scripts와 별도로 고정한 TEST 도구만 사용했다.

첫 실행339의297통과/42오류는 그대로 보존했다. TEST pgserver 패키지를 복사할 때 형제 `pgserver.libs`의 공유 라이브러리3개가 빠져 `initdb`가 loader exit127로 실패한 원인이다. 원래 전체 실행이 종료한 뒤 기존2115 TEST 파일의 bytes를 유지하고 해당3파일만 해시 대조해 추가했다. `initdb`/`pg_ctl` 버전 명령의 정상 실행을 확인하고 **중앙7전체파일181개**를 새 `/tmp` DB로 다시 실행·통과했다. 제품 gate/SQL/fixture/동작은 바꾸지 않았다.

최종339는 첫 실행의 new40+keeper118과 재시험 central181이다. 첫 중앙139통과는 중복으로 제외하고42오류를 통과로 바꾸지 않는다. 검증 JUnit 항목 합520·본문 통과478 중139중복을 제외한 고유 통과339다. 전체 제품/TEST 소스4479 SHA는 전후 같지만 **단일 TEST 도구 cohort로 표시하지 않는다**. 최종 TEST 도구2118파일과 원래/보완 사본을 대조했다. 새PG 종료/pidfile0이다.

자기 CPU/SCM·원래 owner/anchor SIGKILL·서명 SQLite replay·실제 keeper·ACK 유실·내구 cache·권한 철회와 기존 API/새PG 회귀를 실행했다. Root/native/GPU/graph/cgroup Empty 및 신규 중앙 승인 양성은 명시적 TEST다. 실제 Root capability 하향·host/컨테이너 복구·물리 반환·fence·비영 LWS 정산 수용은 아니다.

새 overlay의 Go6패키지 **최상위117실행/117통과**, fail/skip0이다. nested547 pass event는117에 가산하지 않는다. amd64 containerd/shim version2와 입력 없는 frontend의 exit2/무출력 거절을 확인했다. daemon·ARM ELF·GPU는 실행하지 않았다. 양 아키텍처 byte staging16사례/18child는 경쟁 승자2·예상 거절16이며, 완료/부분 재시작·잘못된 pin·전송/내부 변조·잘림과 원래46파일 보존을 검사했다. 이 수는 pytest/host 설치 수가 아니다.

이번 전체 프로젝트 수집/실행은0이다. 이전32,240은 collect-only이며 이번 설치339나 이전 소스의 통과를 전체 회귀로 합산하지 않는다. SQL001..064·uv.lock·원본11 hash·동결45·기존 중앙 usage/release/원장/Credit/claim 구현을 유지했다.

## 실제 환경·용량·미해결 범위

현재 첨부 kubeconfig의 정적 인증/TLS와 기존 product/system namespace·workstation1/spark-6bd6의 UID/boot/Ready를 읽기 전용 재확인했다. 기존 Spark helper UID/image/container/restart3/mount·get pods/create pods/exec 권한도 같다. Secret/DB/GPU 읽기·실제 mutation0이다. 더 높은 kubeconfig 부족으로 판정하지 않는다.

이전 자동 검토가 거절한 privileged helper의 host 사전 조회는 이번에도 실행하지 않았고 SSH/다른 Pod로 우회하지 않았다. 공개 manifest·host Python hash·자기 UID/capability/boot만 읽고 쓰기/Secret/키/GPU/서비스/노드/DB 변경0인 범위를 명시 확인 요청 중이다. 승인/실제 Root 공급 수용으로 표시하지 않는다. 기존 실제 ARM b0b5/중앙317도 새915 수용이 아니다.

개발 호스트와 실행 노드는 다르다. 이번 로그/cache/공개 공급물은 backup·새 private `/tmp` 자료는 **2,106,712,064byte**다. 루트/backup 여유 약1.5TB/547GB·root guard10GiB·이번 임시 예산4GiB를 유지했다. 추가 삭제/이동·보존35DB 접근0이며 삭제된 옛 `/tmp` 원문/자격·FD/SQLite를 복구했다고 표시하지 않는다. 감사197참조는 [비공개 감사](../../.local/regression-evidence/settled-offline.w3BBS2K0/audit-result.json)에 보존하며 SHA는 `cfd93406404150433de0ce85edc710e0b5f37dd421a2a056b361d138b7f438bd`다.

## 다음 필수 개발·시험

공급 준비를 반복하거나 원래 creator 없는 신규 claim/권위를 만들지 않는다. 과거 Unknown 전체 해제는 첫 배포판의 새 완료 조건이 아니다. 진행 중/불확실 claim은 원래 권위·기존 CAS가 있을 때만 기존 경로를 사용하고, 없는 경우는 보존한다. 이 구현이 전체 원래 owner 소실 뒤의 권위를 재구성한다고 주장하지 않는다.

미해결 host 사전 조회 범위를 해결한 뒤, 필요한 동일915 cohort의 실제 Root CLI/진행 중 IO·컨테이너/host 복구와 선언 지원 범위의 **같은 실제 실행 P1 allocation/end/fence·source/S1/Raw/archive/headACK/current·기존 중앙 비영 GPU/LWS/지원 다중노드 정산**을 수용한다. 이어 동일 설치 P2 offline/TLS/분리 DB 역할/migrate→owner bootstrap→check/API·CLI·worker 사용자 여정, P3 고정 동시/장애/upgrade/backup·restore/RPO·RTO/운영 runbook/RC·최종 전체 회귀다. runtime 설치물의 로컬 검증은 이 전체 여정 수용이 아니다. 선택 UI·지원 범위 확대·GPU reset/Rancher 이동 없이 첫 배포판은 미완료다.
