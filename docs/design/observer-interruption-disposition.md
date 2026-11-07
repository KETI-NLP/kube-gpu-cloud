# 관측 API 중단의 실제 복구와 원자 사고 종결

2026-11-07 · 기반 `4453f93e` / 중앙·gateway `3e2de0ec` / 노드 `5ec9cace` 986파일 / schema068.
[현재 상태](status.md) · [실제 검증](../evidence/observer-interruption-disposition-2026-11-07.json) ·
[원래 중단과 연결 원인](original-observer-endpoint-cut.md).

## 이번에 완료한 범위

observer의 Kubernetes API TCP timeout으로 native 기동 전에 중단한 **이번 실행만** 처리했다.
deployment `7fc3769c-602e-4e1a-9200-ec0b9e64ab5d`, group `27becae2-ee19-4bc2-842b-688b962c37c2`,
attempt `5000875d-de9d-4c9c-8b17-59aca4c39227`를 기존 공식 사고 경로에 연결했다.
새 사고 `4e9388bb-b55c-430b-90ba-bfc30fa76e48`를 `ResolvedOperatorBorneUnmeasured`로 종결했다.
이전 종결 사고를 다시 열거나 새 scope/SQL/timeout으로 Unknown을 우회하지 않았다.

기존 설치·두 노드 boot/helper·중앙/gateway·분리 DB 역할·GET8·route UID/결속 spec을 재확인했다.
직전 비공개 감사498참조와 같은 제품·시험 소스2,375 SHA를 대조했다. 재공급·migration·source 회전은 없다.

## 원래 자료, 거절과 실제 source 검증

공식 `incident-request`로 원래 attempt를 영구 retirement하고 node 사고 quarantine을 유지했다.
원래 ready·exit0 종료·예약 전 S1 두 개 **24,576바이트**의 정확한 참조를 `incident-custody-retain`으로 보존했다.
접수와 custody 각각의 동일 key 재생은 같은 영수증이며 추가 event/audit/idempotency가 없었다.
참조 보존만을 서버의 원문 검증·GPU 반환 권한으로 사용하지 않았다.

현재 설치된 공식 `incident_native_retirement`와 `incident_s1_write_fence`를 기존 승인 helper에서 호출했다.
이번 원래 S1의 정확한 directory/inode 두 개에만 거절 sidecar와 immutable 봉인을 추가했다.
read lease·현재 권한·원래 header/head/0 operation·원문 SHA를 대조하고 구967 writer의 write-open EPERM을 확인했다.
최초/명시적 metadata 재생은 같은 표식·영수증이며 원래 raw/history를 변경하지 않았다.
기존 사고의 S1·불변 봉인은 해제하거나 다시 적용하지 않았다.

기존 release source에는 자기 노드 입력 GET만 5분 위임했다. 운영자 bearer·source private key를 내보내지 않았다.
노드986 설치본의 공식 `incident_pre_native plan/run/status`와 별도 metadata 재생을 실행했다.
원래 ready/terminal/S1 **전체 bytes**, 현재 원래 빈 native root/inode·봉인/read lease·장치·boot·libcuda를 검증했다.
양 노드 각1회 자기 CUDA context에서4KiB A5 패턴 확인·free/destroy 뒤 네 번째 비취득 적격 기록을 남겼다.
`status`와 재생은 같은 원래4기록을 반환했고 GPU를 추가 호출하지 않았다. 새 source/key/epoch는 만들지 않았다.

이 작은 자기 context 시험은 **정상 사용자 LWS GPU 실행·물리 반환·비영 측정 정산 수용이 아니다**.
native bind/activation·사용자 frontend/GPU·정상 settlement는 이번 증분에서0이다.

## 기존 중앙 결정과 정확한 회계 차이

기존 별도 개발 관리자 계정이 현재 source·원문4기록·원래 root·cluster/node/boot·재무 cut을 심사했다.
계정 분리는 독립된 사람의 심사가 아니다. 공식 `incident-resolve`의 현재 권한·CAS·멱등성·원자 회계/감사를 재사용했다.
원래 GPU2 예약·hold780μC와 연결 quota6개만 반환했다. node 사고 quarantine은 해소됐지만 원래 attempt는 영구 retired다.

verify-full TLS·REPEATABLE READ/READ ONLY의35테이블 전후 비교에서 결정이 바꾼 테이블은7개다.
`reservations`, `credit_holds`, `quota_buckets`, `credit_postings`, `serving_group_events`, `audit`, `idempotency`다.
원래 예약/hold만 변경되고 연결 quota6개가 GPU2/CPU2000/메모리2147483648씩 반환됐다.
사고 event·`IncidentDisposition` 비청구 표식·현재 심사자의 감사·멱등 기록이 각1개 추가됐다.
나머지28테이블과 과거 행·다른 실행·원장·usage/priced usage/settlement·source는 보존했다.
동일 body/key의 별도 CLI 결정 재생 및 최종 조회 뒤35테이블은 같았다.

`unmeasured_usage=Unknown`, 운영 손실/상한 NULL, `physical_return_verified=false`,
`historical_usage_verified=false`, `settlement_approved=false`, `execution_enabled=false`를 유지했다.
비청구 표식 amount0은 측정 사용량0이나 손실0이 아니다. kernel-transition/fence 영수증을 만들어 대입하지 않았다.

## 검증, 오류 보존과 환경

중앙 공식 CLI **32명령:31 exit0/일반 사용자의 관리자 조회 Forbidden1**, 노드 공식 CLI **20명령 모두 exit0**다.
일반 사용자에게 거절된 조회만 기존 심사 계정으로 이어 받았고 성공한 결정/재생·나머지3조회는 반복하지 않았다.
비공개 composer의 경로 변수 shadow와 심사 역할 입력 제한 오류도 보존했다. 제품 권한을 완화하지 않았다.

제품/시험 코드 변경·새 pytest 수집/실행/통과·전체 저장소 수집/전수는 **모두0**이다.
변경 없는 직전304통과를 재실행하거나 이번 통과 수로 합산하지 않았다. 새 DB fixture도 만들지 않았다.
보존35DB 비기동·SQL001..068·uv.lock·원본11·동결45·내구92·CPU script를 대조했다.
원래 source119파일과 기존/이번 S1 bytes·불변 봉인, system Pod0/quota0을 최종 readback에서 확인했다.
이번 새 K8s 객체·RBAC·host 설정·driver/reset/reboot/서비스 변경은0이다.
비공개 감사179참조·SHA는 검증 JSON에 고정한다. 비밀/원문은 커밋하지 않는다.

## 다음 개발·시험

1. 이 사고는 종결됐다. 접수·source probe·봉인·결정·공급/GET8·driver 작업을 반복하지 않는다.
2. 현재 EndpointSlice·CA/IP SAN·정확 egress를 재확인하고, 검증한 native backend를 사용하는 **새 명시적 원래/관측 수명**으로 진행한다.
   실패한 옛 plan/Pod/FD/packet을 복원해 성공으로 바꾸지 않는다. publisher의 별도 API/DB/source 경로도 기존 계약으로 확인한다.
3. 새 실행 ID에서 실제 사용자 GPU 계산→독립 raw/headACK·재전송/현재성→긍정적 종료/재실행 차단→
   기존 중앙 비영 usage/원장/Credit·예약/claim 반환을 한 실행으로 닫는다. 이것이 현재 P1-O3 수용이다.
4. 지원 다중노드/ETA/실패·경쟁·재시작 P1, 같은 설치의 offline/TLS/분리DB·공식 API/CLI/worker P2,
   비영 원장 포함 복원·고정RC/전체 회귀·운영 runbook P3가 남아 있다. 첫 배포판은 미완료다.
