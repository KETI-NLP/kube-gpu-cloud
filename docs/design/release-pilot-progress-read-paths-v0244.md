# v0.244 추가 검증 — 기존 user-LWS 진척 API/CLI 재사용

2026-09-30 KST. 기준 commit `35af4de`, source/actual pilot v0.244/schema062 변경 없음.
[현재 상태](status.md) · [증거](../evidence/release-pilot-progress-read-paths-v0244-2026-09-30.json).

## 새 endpoint 없이 확인한 실제 경로

이전 actual 일반 workload GET의 `CoordinatorMismatch`409는 batch coordinator 경계의 정상 거절이다. 그것이 진척 조회까지
거절된다는 증거는 아니었다. 현재 `ReportService.read`는 현재 사용자/프로젝트 view 권한을 재검사한 뒤 기존 reports repository를
읽는다. 새 endpoint·ETA 계산기·회계기·SQL migration·runtime image를 만들지 않는다.

실제 user draft `61e2b08c-61a0-472c-99c1-8e4b96739086`의 전용 group GET에서 workload ID
`e16e4f2b-fe8b-492a-8641-679385b22c36`와 attempt ID를 얻고 같은 사용자로 다음을 확인했다.

| 읽기 경로 | 실제 결과 | 의미 |
| --- | --- | --- |
| `/api/v1/serving-deployments/{deployment_id}/group` |200/ApiAbsent | 구조 상태, 반환 증거 아님 |
| `/api/v1/workloads/{workload_id}/progress` |200/rank0·1 missing/진척 null/ETA null | 기존 진척 view 재사용 가능, 실제 보고 없음 |
| `/api/v1/workloads/{workload_id}/reports?rank=0&limit=50&after_seq=0` |200/items0 | 허가된 범위의 보고 이력 없음 |
| `/api/v1/serving-deployments/{deployment_id}/group/events` |200/33개 lifecycle event | 실제 Create/Delete/health 이력, 프로그램 보고와 별개 |
| `/api/v1/user-serving-deployments/{deployment_id}/drain` |404/NotFound | drain 요청 없음, 실제 drain 수용 아님 |
| `/api/v1/workloads/{workload_id}` |409/CoordinatorMismatch | 일반 batch 상세 경계 유지 |

11:26:51 UTC의 API 결과에서 ETA method는 `positive-window-v1`, reason=`missing-report`, seconds=null, window_samples0,
`affects_deadline=false/affects_accounting=false`다. group event나 Pod 부재로 진척률·수치 ETA·완료·물리 반환을 합성하지 않는다.
첫 private harness의 미요청 drain200 기대와 Problem envelope top-level 기대를 각각404와 `error.code`로 보정했다.
이 오류들은 GET-only에서 중단됐으며 어떤 drain/실행/반환 요청도 보내지 않았다.

## 실제 standalone CLI, local DNS override의 명시적 범위

11:31:09 UTC에 별도 로컬 subprocess의 실제 gpuctl entrypoint로 다음을 수행했다.

```bash
gpuctl --url "$PILOT_API_URL" --token-file /owner-private/user.token --ca-file /owner-private/api-ca.pem \
  workload progress WORKLOAD_ID
gpuctl --url "$PILOT_API_URL" --token-file /owner-private/user.token --ca-file /owner-private/api-ca.pem \
  workload reports WORKLOAD_ID --rank 0 --limit 50
gpuctl --url "$PILOT_API_URL" --token-file /owner-private/user.token --ca-file /owner-private/api-ca.pem \
  workload status WORKLOAD_ID
```

progress/reports는 exit0으로 같은 missing/null/빈 history를 반환했고, 일반 status는 exit4/CoordinatorMismatch였다.
개발 호스트에서 cluster Service FQDN을 직접 해석할 수 없어 이 **단일 FQDN만** local port-forward 127.0.0.1:29460으로
해석하는 private launcher를 사용했다. 원래 HTTPS URL hostname/SNI와 CA 검증은 유지하며 `/etc/hosts`, cluster DNS,
제품 code를 바꾸지 않는다. HTTP/서버/인증을 fake로 대체하지 않았다. 이는 로컬 standalone CLI→실제 pilot TLS 수용이며
새 cluster CLI Pod나 실제 프로그램 진척 보고의 수용은 아니다. token은 기존 owner-private 파일에서 읽으며 원문/hash를
출력·artifact에 넣지 않았다. 첫 잘못된 `workload get` 명칭은 exit2/세 번째 RPC0으로 실패했고 `status` 보정 뒤 재검사했다.

11:34:22 UTC에 current owner/cluster/DB UID를 재검사한 verify-full READ ONLY SELECT도 읽기 전과 같은 중앙 상태를
확인했다. 예약/hold 각각 Released4/Unknown1, usage/ledger0/schema62다. 임의 SQL 반환·Unknown 해제는 수행하지 않았다.

## 로컬 회귀와 불변성

`tests/test_serving_progress_read_paths.py`의8개는 새 `/tmp` PostgreSQL과 명시 synthetic I/O로 검증한다. user-LWS Pending,
Submitted, ApiAbsent에서 generic GET409와 progress/reports200을 대조하고 rank0/1 missing·진척/ETA null·회계/기한 영향false를
확인한다. 반복 GET 전후 모든 control table count와 reservations/Credit holds/usage/ledger/attempt row가 동일하다.
ApiAbsent에서는 Released1/Unknown1을 그대로 보존하며 usage/ledger0이다. 신원 disabled·membership 철회·no token·다른
프로젝트·foreign workload ID도 매 읽기에서 거부한다. 이 합성 transport는 실제 allocation/fence 권한이 아니다.

신규8/8은30.07초에 통과했다. format 보정 뒤 같은8개와 기존 user LWS/reporting49개를 묶은 최종57/57은189.06초에
모두 통과했다. 실패·오류·건너뜀0, 각 실행 경고2다. Ruff/format825·제품 mypy438·compileall·OpenAPI·두 proto·
design268요구/11hash/3,001링크·diff 검사도 통과했다. 종료 뒤 임시 PostgreSQL/process/directory·owner proxy·이번
port-forward 잔존은0이다.
현재275파일5,314건은 수집 결과다. 제품·기존 시험·SQL·lock·OpenAPI가 변경되지 않았으므로 이전 증분의 전체5,306건 성공과
신규8건을 비중복 커버리지로 연결한다. 이번에5,314건 전체를 다시 실행했다고 표현하지 않고57개 중 겹친 기존49개를
합계에 더하지 않는다. 실제 프로그램·보고 source·수치 ETA·GPU 반환·중앙 settlement는 별도 미수용이다.

## 다음 actual 여정에서 사용할 것

먼저 exact route RBAC 승인과 current scope TTL/UID/dependency/권한을 재검사한다. 승인 전 RBAC 생성은 재시도/우회하지 않는다.
새 CPU2rank actual Ready/peer 결과를 확인한 다음 전용 group/events와 **기존 workload progress/reports**를 사용한다.
reporting=none 사용자 프로그램의 ETA가 null/missing-report인 것은 정직한 unknown 결과이며, 수치 ETA가 있다고 쓰지 않는다.
drain은 기존 request/CAS/기한/slot 계약과 별도 실증으로 검사한다. 기존 Unknown은 독립 source/allocation/fence 및 중앙 경로로만
복구한다. P1 actual source/GPU, P2 제한 kubeconfig, P3 managed backup/restore/RPO/RTO·배포 수용이 여전히 남아 있다.
