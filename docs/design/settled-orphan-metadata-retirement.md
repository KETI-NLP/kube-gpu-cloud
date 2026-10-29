# 정산 완료된 원래 orphan 사본의 메타데이터 정리

기준 `ebb858e83a36aeeb697a0d784879bce0944a9b34` / v0.829 후속 / schema064. [검증](../evidence/settled-orphan-metadata-retirement-2026-10-29.json). 기존 [미할당 회수](unissued-orphan-metadata-retirement.md)에 **원래 claim 정산이 이미 완료된 경우만** 연결했다. 진행 중 할당·Unknown 복구나 실제 Root/GPU/host 수용을 완료한 것이 아니다.

## 계약과 기존 경로

새 CLI/설정/회계기 없이 기존 `--cleanup-owned`의 `orphan_keeper.retire_metadata: true`를 사용한다. 생략하면 사본을 보존한다. 원래 S1 결속·전체 inventory/snapshot CAS·새 SELF·전체 GPU/CPU Owned lease·현재 권한·앱 정리·native head는 기존 절차 그대로다. 원래 keeper를 새 프로세스로 교체하거나 옛 FD/Root 권위를 채택하지 않는다.

미할당 분기는 기존 `retire-unissued-orphan` 계약을 유지한다. 할당 이력이 있는 경우에는 같은 서명 native journal의 기존 `GPUClaimReleaseIntent`와 `GPUClaimReleaseResult`가 모두 있어야 한다. 기존 공용 검증기로 Open/Close·deadline/fence/physical facts·intent/result 해시를 검사하고, 원래 `deadline_kernel`과 keeper record 및 모든 앱 정리 완료를 대조한다. 이 helper는 intent/result를 생성하거나 claim CAS를 재실행하지 않는다. 결과가 없거나 불확실하면 사본을 보존한다.

기존 Owned graph에 고정된 정확한 `CentralRuntimePermissions → OwnedGPUCurrent`와 authority/native/reader slot을 검사한다. 기존 중앙 settlement read를 새 nonce로 호출하고 전후 전체 현재 권한·reader/graph·서명 journal 상태를 재검사한다. 원래 allocation과 불변 정산 chain이 같아야 하며 RPC 뒤에도 새 read로 확인한다. 응답 유실·철회·지연·다른 allocation/원장 해시는 거절한다. 새로운 source/fact/권한 제공자·usage/release/원장/Credit writer는 없다.

이미 완료된 정산을 조회하므로 `database_snapshot_at`, `schema_version`, `migration_count`는 새 응답의 관측 metadata다. 이 세 값의 과거 값과의 동일성만 제외하고 나머지 정산 snapshot은 전부 대조한다. 기존 응답 검증기의 엄격 shape·타입·해시·현재 승인·검증 flags·금액·시간 제한은 유지한다. schema 숫자 변화만으로 거절하던 실패를 재현해 보정했다. 이는 실제 DB upgrade/복구 수용 증거가 아니다.

## 단회 close·내구 ACK·명시 재요청

기존 private 동일 UID socket에 닫힌 opcode `retire-settled-orphan`과 `claim_release_sha256`만 추가했다. keeper도 원래 공개 서명 prefix·동일 claim digest/head·원래 owner/anchor pidfd의 양성 종료·원래 cgroup Empty/Retired를 확인한다. keeper에 중앙 자격/private key/FD 내보내기나 새 권한을 주지 않는다. 공개 Raw reader의 execution 필수 조건도 유지한다.

기존 `Retirement` 엔진의 단회 close·O_EXCL/0600·파일/디렉터리 fsync·ACK 후 helper 종료를 재사용한다. 결과는 `gpu-platform-settled-orphan-metadata-retirement/v1`, basis는 `SettledOriginal`이다. 원래 record/head·S1 snapshot·전체 cleanup·claim digest가 응답과 cache에 같아야 한다. 불확실 close는 재실행하지 않는다. 확정 close 뒤 저장/fsync/ACK 실패는 기존 캐시의 내구 publication만 명시 재요청할 수 있다. 자동 재송신은 없다.

새 운영자의 cache 재확인에도 기존 전체 권한/CAS와 fresh settlement read를 적용한다. 연결 거절만으로 helper 종료를 추정하지 않으며, 양성 종료 관측이 없으면 `helper_exit_observed=false`다. 원래 S1/native/source/영수증은 수정·삭제하지 않는다. 모든 execution/physical release/settlement/allocation authority/deadline/accounting/native-invoked 결과는 false다. API404·Pod 종료·관측 누락·합성 fixture는 물리 반환/fence나 Unknown/Credit/slot 해제 권한이 아니다.

## 실제 시험 결과와 증거 수준

최종 같은4477파일 SHA의 관련12전체파일 **339수집/339실행/339통과(신규40)**·중복0·실패/오류/skip0·경고15·JUnit 합1810.028초다. 신규40, 기존 keeper/Owned/prefix118, 기존 claim/FD/중앙 정산181을 각각 전부 실행했다. 새 `/tmp` PostgreSQL 종료 뒤 pidfile0을 확인했다. 전체 **32,240수집은 collect-only·전체 실행0**이다. Ruff/format/mypy5모듈/diff 검사는 통과했다.

실제 자기 CPU/SCM·owner/anchor SIGKILL·별도 keeper·서명 SQLite 읽기·단회 close·저장 실패·ACK 유실/새 명시 재확인을 실행했다. 기존 중앙 API/새PG 회귀도 실제 실행했다. 단, 신규 양성 GPU allocation/Root·graph/permissions·cgroup Empty 및 중앙 승인 응답은 명시적 TEST다. 일반 old creator가 완료 claim 뒤 새 unit stop을 발행한다고 가정하지 않고, 별도 TEST producer가 기존 서명 Dispatch/Receipt 계약으로 cleanup을 기록한다. 기존 이력을 삭제하거나 제품 gate를 낮추지 않았다.

초기 fixture/예상 예외 보정·중간338통과·schema 실패 재현 등 **383 진단 실행은 최종339에 가산하지 않는다**. 잘못된 TEST 파일명으로 수집 전 실패1회도 보존했다. 최종 schema 보정 뒤12파일 전체를 같은 소스로 다시 실행했다.

개발 payload **915 / `8863a200aedca8a7afa67022b4a1bb68ac004d96741045ef4b1575c9e138ecf8`**, 기존 agent4+신규1·기존 TEST 변경0·신규 TEST1·script0·미공급이다. 이전914/87d4 offline 공급·ARM b0b5/중앙317 이력은 새915의 실제 수용이 아니다. 문서 갱신은 시험 종료 뒤에만 수행했다. SQL001..064·uv.lock·원본11 hash·동결45는 유지했다.

감사180참조는 backup의 [비공개 감사](../../.local/regression-evidence/settled-orphan.kFqVc2zr/audit-result.json)에 보존하며 SHA는 `7fa5fe098804f8c8941569d5e42d3cae7fa1edea12630fab973f86c0684f00e7`다. 이번 루트 여유 약1.5TB·backup 약547GB·추가 삭제/이동0·보존35DB 접근0이다. 삭제된 옛 `/tmp` 원문/자격을 복구했다고 표시하지 않는다. 실제 cluster/host/Secret/DB/PVC/GPU/Unknown/Credit/slot 조회·변경0이며, 이전 privileged host 사전 조회의 자동 검토 거절을 재시도하거나 SSH/다른 Pod로 우회하지 않았다.

## 후속 공급·설치 검증

[915/8863 offline 공급](settled-recovery-offline-cohort.md)에서 같은 구현을 새 wheel/양 V6로 고정하고, 실제 설치된 관련12파일의 고유339개를 수용했다. TEST 공유 라이브러리 누락42오류·중앙181개 재시험·중복139 제외를 보존했다. 위 미공급 설명은 구현 당시 이력이다. 실제 Root/host/GPU·P1/P2/P3 수용은 아직 아니다.

## 다음 필수 개발·시험

완료된 metadata 회수를 반복하거나 선택 기능을 늘리지 않는다. 진행 중/불확실 원래 claim 복구는 기존 CAS·적격 allocation/end/fence와 현재 권한으로만 처리해야 하며 이번에 수용하지 않았다. 실제 Root CLI/진행 중 IO·컨테이너/host 복구와 필요한 동일 cohort 공급/검증을 마친다. 이어 같은 실행 P1 source/S1/Raw/archive/headACK/current·기존 비영 GPU/LWS/지원 다중노드 정산 → 동일 설치 P2 offline/TLS/분리 DB 역할/API·CLI·worker 사용자 여정 → P3 고정 장애·backup/recovery·운영 runbook/RC·최종 전체 회귀다. 실제 host 조회의 미해결 검토 범위는 이 로컬 시험으로 대체하지 않는다. 첫 배포판은 미완료다.
