# 최신907 중앙 이미지의 workstation1 반입·CPU 수용

후속 [실제 중앙4개 CAS·DB149 전후 보존·설치907/역할/TLS 수용](storage41-central-runtime-rollout.md)도 완료했다. 아래 중앙9b591ea4/CAS0과 다음전환 계획은 반입 시점 이력이다. 새 current는 후속 완료parent이며, 완료한 반입/전환을 다시 실행하지 않는다.

2026-10-25 · 개발v0.829 후속/schema064 · 기준 `854365c9`.
[검증](../evidence/storage41-central-node-import-2026-10-25.json) · [현재 상태](status.md) ·
[기존 공급물](release-storage-offline-supply.md) · [완료 ARM 비활성 설치](storage41-arm-inactive-install.md).

## 현재 상태와 범위

직전 turn은 실제 Spark의 최신907 비활성 설치를 완료한 진전이다. 이번에는 설치/actual64를 반복하지 않았다.
개발907·Spark의 새 비활성907 prefix와 달리 중앙 실행4개는 여전히 기존897 이미지였다.
새41frame 관측 경로의 중앙 수용에 필요한 **준비된907 이미지의 실제 node 공급/CPU 단계**를 완료했다.
적격 physical backend는 미해결이며 RM 진단·ABI/link/Ready를 물리 반환·정산 권위로 승격하지 않았다.

같은4299 tracked source의907 payload가 기존 공급 artifact와 일치함을 확인했다.
이미지/wheel/native를 재빌드하지 않고 같은 archive bytes를 사용했다.

| 항목 | 고정 값 |
| --- | --- |
| ref | `gpu-platform-pilot-runtime:local-v0829-storage41-a1ea3c2237a1` |
| config/실행 ID | `sha256:76e777a875c15f9922a79d2d42efce52d9000a96d07c723296cdf3d09a02d4ba` |
| gzip | 132389374byte / `bc4d6ed50349a8fa5a08cd4ccb605325844f645e42b5c0d7bfcd84fe35957c93` |
| 원래 tar | 315492352byte / `2da80cf380bf6b6dfc1138cb284bbe84c3722bbe473bfb5b340c4db061a8f253` |
| release manifest | `9d2a069ab68ddde8d0d6b039610aa86a9818161fad9e5b21fdfb36fc9998c5d9` |
| 기존 완료parent | plan `64cea37b…f7a7ea` / head `3771f9d5…1cda` 보존 |

config ID를 registry digest로 부르지 않는다. 실제 node target/manifest digest는 연결된 검증의
`actual_node_import`에 별도로 보존했다. 최신907 이미지가 cache에 있다는 사실은
기존 Deployment가907로 전환됐다는 뜻이 아니다.

## 실제 실행·권한과 현재성

기존 승인 workstation1 containerd image import·동일 TLS endpoint
`10.1.92.1:18766`·수신자 `10.1.92.11/32` 범위를 재사용했다.
공식 secure-import/TLS/내구 journal/node검증/no-hostPath smoke를 그대로 사용했다.
현재 subject·CA/context·namespace/node UID/boot·완료parent/reader/shared Secret·
Deployment→ReplicaSet→Pod 소유관계/Ready·DB Pod/OIDC를 전후 대조했다.
비밀은 메모리에서만 비교하고 임시 TLS/bearer/pilot 자격은 전용/tmp0700·파일0600에 유지했다.

중앙4개는 자기 mounted DSN만 사용해 schema064·owner·기대5역할 flags/ACL을
설치된 공식 verifier로 읽기 확인했다. stdin에는 principal 이름5개만 전달했고
다른 역할 DSN/비밀번호·source key·Raw·사용자자료를 보내지 않았다.
migration 자격 재인증·DDL/DML·GRANT·RBAC·GPU·driver/서비스/노드 설정 변경0이다.
DB 업무 snapshot/잔액 fingerprint를 이번에 조회한 것으로 표시하지 않는다.

server dry-run4개 뒤 공식 journal로 임시 ConfigMap/전송전용 Secret/정책/import Pod를 생성했다.
원래 TLS server의 실제 자기 PID/birth/LISTEN과 같은 실행의 terminal exit0을 확인했다.
다운로드1회·`AckCommitted`·`receiver_ack_durable=true`를 수용했다.
`client_received_ack_response_verified`는 false다. artifact ACK는 S1/source headACK·Raw COMMIT·물리/정산 권위가 아니다.

import Pod UID `11ba3b67-adb5-41bc-8c1b-9c60957574f5`의 Running을 먼저 관측하고
같은 실행의 Succeeded/exit0 뒤 node ref/content를 검증했다. 관측 timeout을 종료나 재시작 근거로 쓰지 않았다.
공식 고정 RO helper의 제한 ctr 읽기만 수행했으며 반입/서버/Pod 재시작0이다.

CPU canary UID `7042e837-8190-4e31-b3bc-c8fbde942b5e`는 같은 정확 image ID·marker·
Succeeded/exit0/restart0이다. nonroot/read-only/cap-drop/SA token0·hostPath0·GPU요청0이다.
실제 node CPU 수용이며 개발 호스트의 이전907/51-import 결과나 실제 GPU 실행과 구분한다.

## 정리·보존

원래 journal·UID precondition으로 임시 import4객체와 CPU Pod1개만 정리했다.
삭제 요청 뒤 같은 journal을 계속 관측해 두 cleanup receipt에서 UID5개 부재와
미확인 삭제 결과 없음·원래 소유관계를 확인했다. force·대체UID 삭제·재생성0이다.
정리된 manifest/UID/저널은 보존해 재생성 참고가 가능하지만 원래 UID를 되살릴 수는 없다.
새 node image·기존 image/ref·로컬 산출물/기록은 보존했고 image prune0이다.
API404는 임시 관리 자원 정리 근거이며 GPU 반환/fence 근거가 아니다.

마지막 읽기33명령에서 중앙4개·DB/OIDC·완료parent/access/shared Secret·현재 신원이
처음 snapshot과 같았다. 중앙4개 실행은 계속 기존9b591ea4 이미지이며
**공용 Secret/Deployment CAS·새 rollout0**이다. 기존 source의 키/원문·
역사 Raw/Gap·Unknown/Credit/slot 쓰기0이며 보존35DB는 접근하지 않았다.

## 실제 시험·초기 실패·감사

같은4299 SHA의8전체파일 **351수집/351실행/351통과**·1053phase·
원래 pytest/driver exit0·실패/오류/skip0·기존 경고2다.
JUnit19.380초/pytest wall21.79초/driver wall23.041초다.
실제 로컬 TLS·secure-import dry-run/lifecycle·node검증·CPU smoke/CAS의
실패·변조·경쟁·응답 유실/재시작 회귀이며, 실제 GPU 권위 시험으로 가산하지 않는다.
이전351/311/375는 최종에 더하지 않는다. 새PG/전체 프로젝트 수집/실행0이다.

처음 init-import는 제한 환경의 현재 subject 읽기 단계에서 exit1이었다.
원래 journal 디렉터리와 외부 변경이 없음을 확인하고, 허용된 네트워크 환경에서
**같은 attempt/plan의 journal을 최초 생성**했다. 실패 명령/trace는 보존했다.
전송/이미지/원격 작업을 timeout 때문에 다시 시작한 것이 아니다.

별도 로그 진단은 제한8192byte를 메모리에서 marker/오류종류·bytes/SHA로만 분류했다.
원문/토큰을 저장·출력하지 않았다. 완료marker 뒤 자기 download.response 크기 조회는 exit1/크기 미확인으로 끝났다.
파일은 정상 경로에서 제거되며 container도 종료될 수 있으므로 원문 stderr 없이 둘 중 하나로 단정하지 않는다.
이미 독립 검증한 반입 실패로 해석하거나 재전송하지 않았다.
metadata/역할 기록은 **257개/256 exit0/1 exit1**이며 위 초기 읽기 실패1을 포함한다.
별도 진단의 자기파일 조회1거절과 모든 실제 transport GET을 이257의 완전한 목록으로 주장하지 않는다.

감사 `/tmp/gp-storage-central.36WJLGcs/audit-result.json` SHA
`5efd9983483fb1cf8dba6b76f2434a214d68704828ecc98d602ae72de738aec7`/453참조가
scope·현재성/역할·전송·원래 terminal·node수용·임시UID 정리/보존·최종
collection/phase/JUnit/PID/birth·전후 source SHA와 초기 실패를 결속한다.
기존 공급370·ARM 설치485·옛 반입496참조/동결45를 재검사했다.
제품/scripts/tests/SQL/lock 변경0·새Ruff/mypy0이며 문서만 갱신한다.

## 다음 개발·시험

**현재907 node 반입·CPU와 ARM 비활성 설치·actual64는 완료**다. 같은 단계를 다시 실행하지 않는다.
다음은 같은 공식 `pilot_access_runtime_transition`의 prepare-live→dry-run→CAS5→
Ready/실행·init ID/멱등 완료 검증과 **실제 DB 전후 fingerprint·원장/Credit/Unknown/역할 보존**이다.
schema064인 DB의 migrate/bootstrap·수동 SQL 보정·새 자격/tenant로 우회하지 않는다.
worker 전환 전 Ready/Claimed/Issued 명령과 현재 영향을 확인하고 원래 journal로 복구한다.

동시에 P1-O3/R2의 적격 exact580 physical backend 전체 allocation/backing/end/fence와
같은 원래 user/source/epoch/holder 실행 전 S1/Raw·archive/headACK/유실·재전송·재시작/current가 미완료다.
NVML ALL 재호출·부분 RM/합성 fixture·Free/ACK 승격·reset/선택 hook 확장으로 대신하지 않는다.
기존 중앙 실제 GPU/LWS 비영 정산·지원 다중노드→같은P2 공식 사용자여정/제한 자격/복구→
고정P3 운영/장애·민감 공동복구/RPO-RTO·고정 RC/최종 전체 회귀가 남는다. **첫 배포판은 미완료**다.
