# CFG 보정 중앙 이미지의 실제 전환·데이터 보존

2026-10-24 · 개발v0.829/schema064 · 검증 기준 `9639239783f6602508e0a19e1feeaa75d6103163`.
[검증](../evidence/context-cfg-central-runtime-rollout-2026-10-24.json) · [현재 상태](status.md).

## 실제 변경과 공식 경로

[반입·CPU 수용한 이미지](context-cfg-central-node-import.md)를 기존 제품 namespace
`gpu-platform-pilot-release-v0580`에 공식 `pilot_access_runtime_transition`의
prepare-live→server dry-run→apply→verify로 전환했다. 새 공급기·회계기·제품/TEST 코드는 없다.
current subject·CA/context·namespace/node UID/boot·기존 완료parent/reader/shared Secret과
Deployment→ReplicaSet→Pod 소유관계를 먼저 확인했다. 비밀은 메모리에서만 대조했다.

변경은 **공용 Secret1+기존 Deployment4의 CAS5건**이다. config.release/release.json과
이미지/release marker만 전환하고 DB/TLS/OIDC/catalog/scope·reader 자격·자기 DB 역할
materializer/접근 projection·worker 격리를 유지했다. schema064 migrate/bootstrap·Job·
GRANT·RBAC·노드/드라이버/서비스·새 BPF/source·GPU 변경은0이다.

| 항목 | 수용 값 |
| --- | --- |
| ref | `gpu-platform-pilot-runtime:local-v0829-cfg-209b6e2e78c7` |
| config/실행 ID | `sha256:9b591ea4f01f0491919dd6dbfc6840fbc780d7cab95bc523b81b819cbbc43746` |
| 봉인 plan SHA | `64cea37b8177058cf339ce37346a543787514e01a26a87d30678490432f7a7ea` |
| 완료 head | `3771f9d5e1099be290ef64697c0ad5d3de9d209cdbe2352669c12f2bc6031cda` |
| 새 Pod/실행·init 컨테이너 | 4/7·7, 정확 ID·restart0 |

config ID를 registry digest로 부르지 않는다. 현재4210파일 중 제품897 payload가 반입 이미지와
동일하다. 완료한 빌드/반입/CPU smoke/ARM 설치/비장착 검증은 반복하지 않았다.

## Ready 대기·멱등 확인

원래 apply session67638/PID89655가 CAS5 후 exit0으로 종료됐지만 최초 Ready는 false였다.
status01/02/03은 같은 전환을 읽기 관찰했다. 구 Pod 종료·새 Pod 초기화에서 최종4개
Running/Ready로 진행했다. status02의 종료 중인 구 serving-scope Pod의 Failed 표시는
그대로 보존하며, 이를 새 Pod 실패나 물리 반환으로 해석하지 않는다.
verify-ready가 실제 owner chain·정확 실행/init ID·Ready/restart0 완료 영수증을 기록했다.
verify-replay도 같은 head/Ready·추가 CAS0이다. 재적용·수동 Pod 삭제·재시작0이다.
공식 단계 기록 명령은 prepare52/dry-run131/apply397/verify-ready66/verify-replay66,
상태 관찰3회 각31개이며 모두exit0이다. 최초 Ready false를 완료나 실패로 바꾸지 않는다.

## 실제 DB·API·worker와 보존

같은 DB Pod UID/spec/컨테이너/restart·CA·정확 목적지를 전후 대조했다. 기존 migration 자격과
소유 SSH 터널/verify-full, REPEATABLE READ READ ONLY·UTC·lock2초/statement20초 제한으로
기존 `_read/_validate_snapshot`을 재사용했다. 업무 행·DSN·dump는 저장/출력하지 않고
fingerprint만 보관했다. 각24명령/원래driver exit0·소유 터널 종료를 확인했다.
API에 추가 SELECT/GRANT를 주거나 migration/bootstrap을 반복하지 않았다.

실제 **149객체**의 snapshot·테이블/sequence·원장·Credit·graph·risk/Unknown·역할·명령
fingerprint가 전환 전후 동일하다. Ready/Claimed/Issued 실행 대기 명령0이다.
DB 쓰기·Unknown/Credit/slot 해제0이며, 실제 복원/격리·RPO/RTO·GPU 정산 수용은 아니다.

새 Pod4개 각각 자기 mounted DSN만으로 설치 검증기를 사용해 schema064·owner/기대5역할
flags/ACL과 PID1 역할을 확인했다. stdin에는 principal 이름5개와 공개 검사 코드/해시만
전달했다. 다른 역할 DSN/비밀번호를 전달하지 않았다. API는 기존 정확 leaf pin probe로
`/health/live`·`/health/ready`의 HTTP200·정확 본문·TLS1.3을 확인했다.

실제 API 컨테이너의 설치15모듈 경로/SHA·MappingAncestry/default false·기존35/37·
39frame/358992byte·선언62link·FD 집합 복귀를 확인했다. 보정 resolver RETURN299/
ENTRY217명령의 정확 SHA/전체 도달성도 설치된 코드에서 수용했다. 이는 명령 생성/CPU
검사이며 실제62link 장착·source/S1/GPU 실행 증거가 아니다.
worker는 정상 전환의 새 프로세스/자기 역할 검사이며 실제 작업 처리·장애 주입 수용은 아니다.

최종 보존 검사는 직렬28명령exit0으로 원래 Deployment UID4개·새 Pod UID4개·OIDC·
공용 Secret 비release·immutable reader Secret·옛 완료parent를 확인했다.
이전 turn의 보조 검사 잠금/로그명 충돌을 반복하지 않았다. 새 current guard는 아래 새
완료plan/head를 사용하며 옛 plan을 수정하거나 일회guard를 재생하지 않는다.

## 관련 회귀·감사

같은4210 SHA의 **5전체파일324수집/324실행/324통과**·972phase·pytest/driver exit0·
JUnit91.981초/경고2다. 공식 전이/공급/CAS의 권한·변조·실패·같은 parent 경쟁·응답 유실·
원래 intent 재시작 복구와 실제 로컬 worker child exit/lease 재전달·중복 효과 방지를 포함한다.
worker child 시험은 새 `/tmp/gpar.8czre5vb` PostgreSQL session fixture1개/fake runtime이며
실제 pilot 장애·물리 정산 증거가 아니다. fixture 디렉터리/pidfile 잔여0·보존35DB 접근0이다.
전체 프로젝트 수집/실행·새 Ruff/mypy·제품/TEST/SQL/lock 수정0·이전351/과거324 합산0이다.

감사 `/tmp/gp-cfg-rollout.6EyBHYIw/audit-result.json` SHA
`33b292069f91b28985a01cb9a376cf94ecd7f7cf6646b4f8eb290bd1cfa6b3dd`/1076참조가
원래 source/phase/JUnit/terminal·현재성·공식 CAS/Ready 대기·멱등 완료·DB 전후·역할/TLS/
설치CFG·보존을 결속한다. 실제검사 완료까지4210 SHA 동일이며 문서 수정 뒤 전체 SHA
동일을 주장하지 않는다. SQL001..064/uv.lock/원본11/동결45·역사 Raw/Gap·source365 키/원문·
Unknown/Credit/slot을 보존하고 reset/reboot/드라이버·새 host 권한 변경은0이다.

## 다음 필수 개발·시험

완료한 보정본의 ARM 설치/중앙 반입·CPU/CAS/비장착/064/uncordon/RW3는 반복하지 않는다.
다음 **P1-O3/R2**는 현 GPU/driver에서 같은 실제 사용자/source/epoch/holder 실행창과 적격
독립 allocation/backing/공유·위임/deferred/GSP/end/fence를 연결·검증하는 것이다.
같은 S1/Raw COMMIT/archive/headACK·유실/재전송/재시작/current와 기존 중앙 usage/release·
원장·Credit의 비영GPU 정산·다중노드 수용은 계속 필수다. 비장착 수락/공급/Ready/ACK를
추가 장착 권한·독립 물리 증거나 실제 사용자 수용으로 올리지 않는다. 효과 변경은 기존 승인과
대조하고 별도 GPU reset은 재시도하지 않는다.

이후 동일P2 공식 API/CLI/worker 사용자 여정·제한 자격·복구와 P3 실제 무결성/공동복구/
RPO-RTO/동시·in-flight/최종 전체 회귀/RC가 남는다. 새 tenant/source·SQL/timeout 해제로
Unknown을 우회하지 않고 선택 기능으로 종료 기준을 늘리지 않는다. **첫 배포판 미완료**다.
