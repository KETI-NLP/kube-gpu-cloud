# v0.829 — 원래 전수 종료·RuntimeClass lock 생성 경쟁 보정

기준 `f15d148` / schema062. [증거](../evidence/runtime-class-lock-publication-2026-10-21.json) · [현재 상태](status.md). 제품 payload867/native/capsule/image829는 그대로이며 첫 배포판은 미완료다.

## 실제 전수 결과와 원인

원래 전수 session18178/8driver를 소스 고정 상태로 끝까지 유지했다. **901파일27374건 수집·실행,27373통과/본문 실패1/오류·skip0·82122 phase**, driver7개 exit0/1개 exit1이다. 시간·조용함·관측 만료에 따른 재시작/신호0이다. 자식 literal collection/phase/JUnit/exit와 부모 파일별 coverage·원래 cache 입력·실제 종료·새 fixture PG pidfile 잔여0을 감사했다. import 시점 UUID parameter는 자식 안에서 원문대로 대조한다. **전수 통과가 아니며 후속 보정으로 옛 결과를 녹색으로 바꾸지 않는다.**

실패는 `test_runtime_class_install.py::test_sixteen_competing_executors_issue_only_one_POST_and_keep_original_records`다. `identity.save()`의 `O_EXCL`은 lock inode를 먼저 게시하고 뒤에 `{}`와 개행을 쓴다. 이 사이 다른 실행이 같은 파일을 열면 기존 `private_fd(nonempty=True)`가 크기0을 거절했다. fixture 오류나 Kubernetes 권한 거절이 아닌 실제 로컬 생성 경쟁 결함이다.

## 최소 계약·구현

`runtime_class_install.locked()`의 lock 파일 한 곳만 `nonempty=False`로 연다. lock의 권위는 `flock` 대상 inode이며 JSON 내용이 아니다. 이미 게시된 빈 sentinel도 같은 inode에서 직렬화하고, 생성 직후 중단된 경우에도 재개한다. lock을 삭제/교체·재생성하거나 timeout/retry로 거절을 숨기지 않는다.

공통 `private_fd`와 plan/intent/pin/receipt 읽기의 기본 비어 있음 거절은 그대로다. 소유자·0700 부모·regular file·inode·nlink1·그룹/타인 권한0·최대64byte·nofollow 보호를 유지한다. 매 실행의 현재 권한/cluster/node/boot 확인·한 번 POST·원래 nonce/UID·불변 이력·Unknown Create 보존·UID 조건부 정리도 같다. 이 lock은 GPU allocation/fence나 Credit 반환 권위가 아니다.

## 실제 시험·소스와 산출물

생산 보정 전 TEST의 Event로 원래 `O_EXCL` 직후를 고정해 빈 inode 경쟁을 재현했다. red8건은 **6통과/2실패·오류·skip0/exit1**이며 원래 16-way와 음성5건은 통과하고 생성 경쟁/빈 lock 재개가 실패했다. 생산 보정 후 관련6파일 **362수집·실행·통과/실패·오류·skip0·1086 phase/driver exit0**, 신규7건이다. 생성자를 멈춘 동안 다른 실행이 정상 완료한 뒤 원래 생성자를 재개해 단 한 POST/동일 UID·후속 원문 불변을 확인한다. 빈 lock 재개와 mode/symlink/hardlink/oversize/부모 mode 거절을 추가했다. 기존 응답 유실·철회·현재성·원래 UID/CAS 회귀도 포함한다. 외부 cluster/GPU 입력은 합성이며 실제 수용으로 승격하지 않는다.

source2093의 생산1/TEST1만 바꾸고 다른2091파일은 같다. 최종 manifest SHA는 `8ad815c4b64fc8b2d6de2263288a709cde7edbef01760c8daf0bbdf3b250b29e`다. ruff check/format check·diff check·mypy1파일을 통과했다. 최종 전체 **901파일27381은 수집만·전수 실행0**이다. red/362/이전 전수·35/588을 합산하지 않는다.

원래 전수 audit `debc5add`/result `ad449091`·101자료, 보정 audit `4ef75fd8`/result `568fba34`·35자료를 보존한다. 이전 산출물169·제품867/native/capsule/image bytes·SQL001..062/uv.lock/원본11/동결45·옛 Raw/Gap/봉인도 대조했다. 새 host 쓰기·observer·GPU/업무 source·Unknown/Credit/slot·보존35DB 시작/접속/migrate/신호0이다.

## 현재 실제 수용의 별도 경계

전수 중 수행한 공식 API GET7의 `2026-10-21T01:29:08.247452Z` 관측은 원래 deployment220a9ff9의 ExecutionUnknown/rev6·Credit held180µC/exposure blocked·GPU quota6범위 각각2/2·Ready scope 만료다. 제한 사용자 응답의 null 예산 필드를 예산 부재로 단정하지 않는다. 이후 현재 상태를 다시 확인하지 않은 채 새 GPU admission을 시도하지 않는다.

[v618 복구 적용성](terminal-unknown-recovery-applicability-v0618.md)의 원래 signed bootstrap/S1 journal 누락은 lock 보정이나 새 설치로 해소되지 않는다. 공개된 v615/v618 인덱스231개를 검토했고228개 exact SHA·뒤에 추가된 log3개의 원래 prefix만 일치한다. 별도 외부 archive의 존재는 미확인이다. 시험 fixture·새 source·PID/FD 재채택·404/종료·SQL/timeout·새 project/tenant로 누락 history나 반환 권위를 채우지 않는다. 원래 보관 위치 질문은 별도 입력 확인이며 RBAC 재승인 문제가 아니다.

## 다음 P1-O3/R2-A·독립 작업의 병행 경계

검토·문서·커밋 후 같은 후보829/최종 source27381의 전수를 고정 실행하고 모든 원래 결과/종료/정리를 감사한다. package/native가 바뀌지 않았으므로 재빌드·새 후보 label은 만들지 않는다. 이전의 광범위한 공급 대기를 다음처럼 구분한다.

- 새 전수와 **독립 병행 가능한 것은 기존 승인 Spark의 비활성 불변 prefix에 대한 캡슐 전달·offline 설치/재개방 검증뿐**이다. 이번 수정은 캡슐 밖의 metadata installer이며 원래 전수에서 나머지 시험이 통과했고 새 관련362건도 통과했다. 대상/UID/boot/helper/현재 권한·정확한 쓰기 경로·기존 설치 보존은 실제 작업 직전에 다시 검사한다.
- 기존 runtime/config·API/worker/observer 활성화, source/key 생성이나 GPU 실행을 이 병행 범위에 포함하지 않는다. **제품 API/worker rollout은 새 고정 전수 통과 후** 현재 UID/CAS·non-release 자격/DB/archive 보존을 확인해 진행한다. 부분 설치를 덮어쓰거나 자동 재호출하지 않는다.
- 실제 GPU admission/정산은 별도의 적격 원래 복구·현재 quota/Credit·독립 권위 조건이 필요하다. 설치/전수 통과로 그 조건을 대신하지 않는다.

이어 같은 공식 설치의 실제 원래 source/S1/current/내구 Raw/archive/headACK·적격 backend/선행 witness/독립 allocation/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 중앙 정산/지원 실제 다중노드 → 동일P2 offline/TLS·분리 DB 역할·공식 API/CLI/worker 여정 → 고정P3/RC·장애/backup·restore/RPO·RTO·최종 안정 source 전수를 완결한다. 새 회계기·전역 queue/heap gate·선택 기능·완료 OS/ALL 반복은 없다.
