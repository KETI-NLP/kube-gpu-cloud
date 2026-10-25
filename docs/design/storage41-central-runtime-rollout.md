# 최신907 중앙 실행 전환·실제 DB149 보존 수용

2026-10-25 · 개발v0.829 후속/schema064 · 기준 `f2ea7473`.
[검증](../evidence/storage41-central-runtime-rollout-2026-10-25.json) · [현재 상태](status.md) ·
[완료 node 반입](storage41-central-node-import.md).

## 공식 전환과 실제 현재 상태

직전 turn은 최신907 이미지의 node 반입/CPU를 완료한 진전이었다. 이번에는 완료 반입·ARM 설치·
actual64를 반복하지 않고, 같은 공식 `pilot_access_runtime_transition`의
prepare-live→server dry-run→apply→verify-ready→verify-replay를 수행했다.
현재 subject·namespace/node UID/boot·이전 완료parent/reader/shared Secret·
Deployment→ReplicaSet→Pod·DB/OIDC·자기 역할을 전환 전에 새로 검사했다.

변경은 **공용 Secret1+기존 Deployment4 CAS5건**이다.
Secret은 config.release/release.json, Deployment는 image/release marker만 전환했다.
DB/TLS/OIDC/catalog/scope·reader·비release 자격·역할별 materializer/DSN projection·worker 격리는 유지했다.
기존 DB가064이므로 migrate/bootstrap·Job·GRANT·DDL/DML·RBAC·source/키·GPU·host/서비스 설정 변경0이다.
새 공급기·회계기·상태 권위나 제품/TEST 코드는 만들지 않았다.

| 항목 | 수용 값 |
| --- | --- |
| ref | `gpu-platform-pilot-runtime:local-v0829-storage41-a1ea3c2237a1` |
| 실제 config/실행 ID | `sha256:76e777a875c15f9922a79d2d42efce52d9000a96d07c723296cdf3d09a02d4ba` |
| release manifest SHA | `9d2a069ab68ddde8d0d6b039610aa86a9818161fad9e5b21fdfb36fc9998c5d9` |
| 새 plan SHA | `fdfa7ba3a961cd563bda067b3c9558892a2830fb0011a4cc36ee7bacc681ed44` |
| 새 완료 head | `810f4fa852731273f78191b620a4bce314f25885fd04309e73aa8e73f5c8ddb4` |
| 새 Pod/실행·init 컨테이너 | 4/7·7 · 정확 ID/restart0 |

config ID는 registry digest가 아니다. **실제 중앙4개는 이제 최신907 이미지**다.
Spark의 새907 prefix는 계속 비활성이며, 중앙 전환을 node daemon/센서 활성화로 해석하지 않는다.

## Ready 관측과 원래 journal

원래 apply PID493809/session76431이 CAS5 뒤 exit0으로 종료됐다.
그때 `runtime_ready=false`였으며, 실패/완료로 단정하거나 재적용하지 않았다.
status01은 같은 Deployment UID·새 Pod의 Running/Ready1을 읽기 확인했다.
공식 verify-ready가 owner chain·정확 실행/init ID·restart0·Ready 완료를 원래 journal에 기록했다.
verify-replay도 같은 head/Ready이며 **추가 CAS0**이다. 수동 Pod 삭제/재시작/롤백0이다.

새 current parent는
`/tmp/gp-storage-rollout.2UZi4Sng/live-plan/plan.private.json`/위 plan SHA·완료 head다.
후속 작업은 이 새 완료parent를 계승한다. 옛
`/tmp/gp-cfg-rollout.6EyBHYIw/live-plan/plan.private.json`/64cea37b…/3771f9d5…는 보존된 이전 이력이며
새 live Secret/spec의 current guard로 재생하지 않는다. 원래 source/observer를 재구성하거나 key/epoch를 돌리는 지침은 아니다.

## 실제 DB·역할·TLS·설치 코드

전환 전 현재 DB Pod UID/spec/컨테이너/restart·CA·정확 목적지를 대조했다.
기존 migration 자격과 **소유 verify-full SSH 터널**로 기존 `_read/_validate_snapshot`을 재사용했다.
REPEATABLE READ READ ONLY·UTC·lock2초/statement20초 제한이며
Ready/Claimed/Issued 실행 대기 명령0을 확인한 뒤 CAS했다.
업무 행·DSN·dump는 출력/저장하지 않고 fingerprint만 보관했다.
API 역할에 추가 SELECT/GRANT를 주거나 DB35에 연결하지 않았다.

전환 뒤 같은 DB를 다시 읽어 **149객체의 snapshot·테이블/sequence·원장·Credit·graph·
risk/Unknown·역할·명령 fingerprint가 모두 동일**함을 확인했다.
전후 각24명령/원래 driver exit0이며 소유 SSH 터널도 각각 종료했다.
이는 실제 복원/격리·RPO/RTO·GPU 정산 수용이 아니며 Unknown/hold/slot 해제0이다.

새 Pod4개 각각 자기 mounted DSN만으로 설치된 공식 verifier에서
schema064·owner·기대5역할 flags/ACL·PID1 역할을 확인했다.
stdin에는 공개 검사 코드/모듈 SHA와 principal 이름5개만 전달했고 다른 DSN/비밀번호는 보내지 않았다.
API의 기존 exact leaf-pin probe는 /health/live·/health/ready의 정확 본문·HTTP200·TLS1.3을 수용했다.

실제 API 설치의 공식 **51모듈 경로/SHA와 전체907 payload SHA**
`a1ea3c2237a1906c726755b482ee444292619384045a651792cde7222a40f33f`를 확인했다.
명시41frame/361104byte·64link·기존35/37/39·무권위 기본값과 자기 FD집합 복귀도 확인했다.
이 선언 검사는 capture/센서/source를 시작하지 않는다. 별도의 DB 역할 검사가 실제 DB를 읽었다는 사실과
CPU 선언 receipt의 `host_GPU_or_DB_IO=false`를 혼동하지 않는다.
worker는 정상 전환의 새 프로세스/자기 역할 수용이지 실제 GPU 작업 처리·장애 주입 수용은 아니다.

최종28명령은 원래 Deployment UID4·새 Pod UID4·OIDC·공용 Secret 비release·
immutable reader Secret·옛 완료parent 보존을 확인했다.
모든 actual 검사 동안 같은4301 source SHA였고 문서 갱신 뒤까지 전체 SHA 동일이라고 주장하지 않는다.

## 회귀·감사·보존

같은4301 SHA의5전체파일 **324수집/324실행/324통과**·972phase·
원래 pytest/driver exit0·초기 실패0·오류/skip0·경고2다.
JUnit69.653초/pytest wall71.84초다. 기존 공식 전이/권한/CAS·변조·경쟁·응답 유실·원래 intent 복구와
실제 로컬 worker child 종료/lease 재전달·중복 효과 방지를 회귀했다.
새/tmp PostgreSQL session fixture1개/fake runtime이며 actual pilot GPU/물리 정산 증거가 아니다.
fixture 잔여 pidfile0·보존35DB 접근0이다. 이전324/351/311·예비 결과 가산0이다.

실제 metadata/역할/전환 기록은 **943명령/943 exit0/실패0**이다.
snapshot39/사전 역할40/prepare52/dry-run131/apply397/Ready66/replay66/
DB전후24+24/status31/새 runtime45/보존28이다.
작업 driver10개도 모두exit0이며 이 수를 pytest 수에 더하지 않는다.
관측 중 아직 Ready가 아닌 상태를 오류/성공으로 바꾸지 않았다.

감사 `/tmp/gp-storage-rollout.2UZi4Sng/audit-result.json` SHA
`69453e88cfb6e95b1928c8fea044eed699e491581fa11b78bfdfb6dfaee52ba1`/1042참조가
고정 source/collection/phase/JUnit/PID/terminal·current/권한·CAS/Ready/멱등 완료·
DB 전후/소유 터널·역할/TLS/전체907/선언·보존과 새 완료parent를 결속한다.
직전453참조·원본11/동결45·SQL001..064/uv.lock·역사 Raw/Gap·Unknown/Credit/slot을 보존했다.
제품/scripts/tests/SQL/lock 변경0·새Ruff/mypy0·전체 프로젝트 수집/실행0이다.
전용/tmp의 private plan/journal 보존을 영구 backup/RPO 수용으로 재라벨하지 않는다.

## 다음 필수 개발·시험

**최신907의 ARM 비활성 설치·node 반입/CPU·중앙 CAS/DB 보존·actual64는 완료**다.
같은 공급/전환/064/설치/비활성 검사를 다음 작업으로 반복하지 않는다.
새 current parent를 사용해 같은 원래 user/source/epoch/holder의 실행 전 S1·내구 Raw/
archive/headACK·응답 유실/재전송·키 없는 재시작/current를 실제로 수용해야 한다.

핵심 미완료는 여전히 적격 exact580 physical backend의 완전 allocation/backing/공유·위임/
지연·GSP/end/fence와 독립 증거다. 현재 R580의 NVML ALL 입력 거절·RM 진단의 불완전 범위는
이번 rollout/CPU/DB 보존으로 해결되지 않았다. 부분 목록·Free/관측 종료/ACK/404·합성 fixture를
물리 반환이나 fence 권위로 승격하거나 oldGap/Unknown을 새 source/tenant/SQL로 우회하지 않는다.

이후 같은 실제 GPU/LWS의 기존 중앙 비영 usage/release·원장/Credit·지원 다중노드 →
같은P2 공식 운영자/사용자 API·CLI·worker/제한 자격/복구 →
고정P3 배포·장애/민감 공동복구/RPO-RTO·고정 RC/최종 전체 회귀가 남는다.
선택 UI/지원 확대·추가 hook 연구로 종료를 미루지 않는다. **첫 배포판은 미완료**다.
