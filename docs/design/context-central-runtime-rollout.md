# 문맥 중앙 이미지 실제 CAS 전환·DB 보존·새 역할 검증

2026-10-24 · 개발 v0.829 / schema064 · 실행 기준 `34bcefc1`.
[검증 기록](../evidence/context-central-runtime-rollout-2026-10-24.json) ·
[직전 실제 반입](context-central-node-import.md).

## 실제 변경과 완료 조건

기존 `gpu-platform-pilot-release-v0580`에서 공식
`scripts/pilot_access_runtime_transition.py`의 prepare-live→dry-run→apply→verify를 사용했다.
새 설치·전이 엔진·source·회계기 없이 기존 Installer/lock/내구 intent·현재 권한·UID/RV CAS와
원래 완료 접근 parent를 재사용했다. parent/immutable reader Secret은 수정하지 않았다.
DB는 이미064이므로 migrate/bootstrap/check Job을 다시 만들지 않았다.

server dry-run5건 뒤 **공용 Secret1+Deployment4 CAS5건**을 적용했다.
Secret은 config.release/release.json만 바꾸고 DB/TLS/OIDC/커서/catalog/scope 등 비release
원문을 보존했다. 각 Deployment는 원래 UID/spec의 이미지·release marker만 전환했다.
기존 자기 역할 materializer·API-only 접근 projection과 worker 격리를 유지했다.
실제 Pod4개는 새 UID이며 Deployment→ReplicaSet→Pod 소유 관계와 Ready를 확인했다.

| 값 | 실제 결과 |
| --- | --- |
| 새 image | `gpu-platform-pilot-runtime:local-v0829-context-37a3a524663d` |
| config / 컨테이너 image ID | `sha256:f5e964e82232171f5da8a4ce9a4929b82775ebf50028038dcda75977eed88cd0` |
| 전이 plan SHA | `6a5fc0732a4badfba339bbec24c83a342ee676b50016312ed08710556535f07c` |
| 완료 head | `411a6f82a26b38deec8c09b3b8d6e799c8148b50ddffe342ee47f903eaaceaaf` |
| 실행 / init 컨테이너 | 7 / 7, 모두 해당 image ID·restart0 |

원래 apply session98242/PID4105276은 CAS5를 마쳤지만 첫 Ready 관찰은 false였다.
이는 실패/롤백/재적용 사유가 아니다. 원래 프로세스의 exit0을 확인한 뒤 같은 저널의
verify가 Ready4를 수용했다. 별도 verify 재검증도 같은 head·CAS0이었다.
기록 명령은 prepare52/dry-run131/apply400/verify66/verify-replay66이며 모두exit0이다.
새 image build/import·CPU smoke·새 host prefix 설치·Pod DELETE·RBAC/host/서비스 변경0이다.
이 값은 registry digest가 아니며 image 빌드 revision은 앞선 `ae96132c`다.
새 실행 HEAD의 제품897파일 payload가 그 image 입력과 동일함을 별도로 대조했다.

## 실제 DB 전체 보존과 역할 경계

최초 API 자기 역할의 전체 DB snapshot 검사는 exit1이었다. 후속 catalog 읽기에서 설치 감사
모듈 SHA는 같고 `fake_runtime.allocations/executions/inbox` 3개에 SELECT 권한이 없음을
확인했다. 의도된 API 역할 격리이며 GRANT나 제품 검증 완화로 해결하지 않았다.

이전 실제 수용에 사용한 **기존 migration 자격·자기 SSH 터널·verify-full** 경로에서 기존
`restore_database_audit._read/_validate_snapshot`을 호출했다. DSN/비밀번호는 메모리에서만
사용하고 현재 DB Pod UID/spec/컨테이너/restart·CA/원래 DB 목적지를 대조했다.
REPEATABLE READ READ ONLY·UTC·lock timeout2초/statement timeout20초로 전후 각각 읽었다.
업무 행·DSN 원문·dump는 저장/출력하지 않고 fingerprint만 보존했으며 자기 터널만 종료했다.

**실제149객체**의 전체 snapshot·테이블/sequence·원장·Credit·graph·risk/Unknown·역할 flags·
명령 fingerprint가 전환 전후 동일하다. 실행 대기 Ready/Claimed/Issued 명령0도 확인했다.
각 읽기는24개 클러스터 명령·원래exit0이다. DDL/DML/GRANT·Unknown/Credit/slot 해제0이다.
기존 감사의 보수적 restore/quarantine 필드를 실제 복원이나 운영 권위로 사용하지 않았다.
이 결과는 백업/복원·in-flight 정산·실제 GPU 사용량 수용이 아니다.

## 새 API/worker의 실제 검증

새 영수증의 Pod UID·이미지·Ready를 다시 검사했다. 각 Pod는 자기 DSN만 사용해 기존
`verify_pilot_role`로 schema64·owner/기대5역할 flags/ACL을 읽기 검증했고 PID1의 실제 역할도
확인했다. principal 이름만 stdin으로 보내며 다른 DSN/비밀번호를 전달하지 않았다.

API에서는 기존 `PinnedTLSAPIHealthProbe`로 요청 전에 정확한 leaf pin을 확인하고
`/health/live`, `/health/ready`의 HTTP200/정확 본문·TLS1.3을 수용했다.
실제 API 컨테이너의 설치15모듈 경로/SHA, 명시39frame/358992byte/선언62link,
기존35/37 형식·FD 집합 복귀·authority 기본false도 확인했다.
**새62link 장착·BPF/syscall 실행·source/S1/Raw/archive/headACK나 물리 반환 검증은 아니다.**
worker는 정상 롤아웃의 새 프로세스/역할 검증이며 실제 장애 주입·작업 처리/복구로 주장하지 않는다.

사후에는 원래 Deployment UID4개·새 Pod UID4개·OIDC·DB Pod·공용 Secret 비release SHA·
immutable reader Secret·옛 완료 parent를 보존했다. 새 공식 전이 parent에서 다음 현재 guard를
구성할 수 있으며, 옛 plan을 고치거나 이전 이미지용 guard를 재생하지 않는다.

## 관련 회귀·실패 이력·감사

동일 추적파일4182 SHA에서 **5전체파일324수집/324실행/324통과**·972phase,
원래 session55958/PID4101142·pytest/driver exit0·JUnit183.279초·경고2다.
공식 전이/공급/CAS의 실패·권한 변조·같은 parent 경쟁·효과 전후 응답 유실·원래 intent 복구·
child crash/worker 중복 효과 방지를 포함한다. 새 `/tmp` PostgreSQL session fixture1개는
정상 teardown·잔여0이고 보존35DB 접근0이다. 합성 K8s/로컬 DB·fake worker 증거를 실제
pilot 장애/물리 수용과 구분한다. 전체 프로젝트 전수/새 정적/mypy0·이전351/312 합산0이다.

사후 임시 읽기 adapter 두 실패도 보존했다. 첫 역할 검사는 아직 실행 중인 원래 verify-replay와
로컬 Installer 잠금이 충돌해 **원격 명령 전** 거절됐다. 원래 exit0 후 직렬화했다.
다른 보존 adapter는 완료 parent의 상속 view(`secret` 포함)를 엄격 raw-plan Guard에 넘겨
거절됐다. 원래 봉인 plan은 그대로 두고 raw plan/상속 view 용도만 구분했다.
공식 Guard·잠금·스키마를 완화하지 않았고 추가 CAS0이다. 수정한 읽기 검사는 각각 통과했다.

문서 전 단회 감사 `/tmp/gp-context-rollout.LUvWi1Zh/audit-result.json` SHA
`7fb00ece6c5659915495375ef4620cd7725a63e58b54e77ffd13951eee6153ea`/936참조가
원래 terminal/phase·실패·전이 이력·역할/TLS·DB 보존·정리를 결속한다.
제품/TEST 코드 변경0이며 문서 이후 전체 저장소 SHA가 같다는 주장은 하지 않는다.

## 다음 필수 개발·시험

**P1-O3/R2**는 이제 중앙 반입/전환 반복이 아니라 실행측의 정확한 문맥 관측 공급·현재성,
적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence와 원래 실행창 검증이다.
동일 실제 사용자/source/epoch/holder의 S1/Raw COMMIT/archive/headACK·유실/재전송·재시작/current를
잇고 기존 중앙 usage/release·원장·Credit으로 비영GPU 정산·다중노드를 수용해야 한다.
[비장착 BPF 정확 scope](context-unattached-verifier.md) 승인은 아직 미수신·우회0이며,
수신 후에도 새 HEAD/current·동일 packet이 필요하다. 이 rollout을 새 hook/arm/source 승인으로
해석하지 않는다. 이미 완료한064 migrate/bootstrap·uncordon/RW3·반입/4CAS는 반복하지 않는다.

이어 같은 설치의 P2 공식 API/CLI/worker 사용자 여정과 P3 무결성/공동복구/RPO-RTO·동시/
in-flight/최종 전체 회귀/RC가 필수다. 선택 기능·새 tenant/source·SQL/timeout 우회는 추가하지
않는다. SQL001..064/lock/원본11/동결45·역사 Raw/Gap·source365 키/원문·Unknown/Credit/slot을
보존하며 source365 읽기/반출0·추가 reset/reboot0·**첫 배포판 미완료**다.
