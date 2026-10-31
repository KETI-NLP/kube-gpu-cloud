# 관측 준비와 native 실행 검사 분리

2026-10-31 · 기준 `9d3f6c14` / v0.829 후속 / schema066.
[검증](../evidence/operating-observer-independent-advance-2026-10-31.json).

`FirstPilotDriver.advance_observer_once()`에서 관측 metadata 한 단계마다 반복하던
양쪽 native pipe current poll만 제거했다. 같은 caller의 PID/thread·원래 startup/port/child·
observer·boot·clock 신원 검사는 호출 전후 유지한다. 새 owner 채택이나 자동 재시작은 없다.

관측 단계는 원래 `PairedObservationPreparation`의 현재 Group/member graph·deadline,
source 현재 자격 및 기존 Kubernetes 신원/권한·UID/journal 검사를 사용한다.
관측 수집은 독립 증거 준비이며 native allocation/fence/물리 반환 권위가 아니다.
native 응답이 불확실해도 독립적인 관측 검사를 native pipe 재검사에 직렬 종속시키지 않는다.
관측 오류를 숨기거나 성공으로 바꾸지 않고 원래 예외와 미완료 상태를 보존한다.

예약 전 및 중앙 각 효과 전의 native current, 실제 member 선택, 관측 Ready,
각 native bind/activate/start 직전 current/Ready 검사는 그대로다. 30초/60초 제한,
600초 제한 자격, CAS·멱등성·불변 이력·중앙 usage/release·원장·Credit은 변경하지 않았다.
관측 준비가 빨라질 수 있다는 설계 판단과 실제 종단 수용/성능 측정을 구분한다.

## 로컬 시험

관련 4개 전체 파일을 소스와 별도 기존933 설치환경에서 각각 **133수집/실행/통과**했다.
오류·실패·skip0, 같은4,671개 파일 SHA와 같은 JUnit 식별자다. 양 환경의 수를 합산하지 않는다.
주소 검사 보완 전/형식 정리 전 각119통과는 별도 이력이며 최종 결과에 가산하지 않는다.
신규26은 독립 관측 중 native IO 없음/관측 실패 전파3, owner 변경 선거절6,
실제 로컬 fork 선거절1, 양쪽 native current 실패의 예약 전 차단2,
두 노드 각각의 부적합 API 주소7종 조기 거절14다.
기존 현재 graph·만료·source 철회·응답 유실·부분 생성·원래 journal/재시작·native 순서 시험도
같이 실행했다. 실제 로컬 PostgreSQL/API·SQLite·fork/pipe 시험이며 Kubernetes/native 양성은
TEST fixture다. 이를 실제 클러스터 권위로 표시하지 않는다.

전체 **33,737은 수집만/전체 실행·통과0**이며 직전33,711 식별자를 보존하고26개를 추가했다.
Ruff/format4·scoped mypy2·diff 검사를 통과했다. 새 /tmp PostgreSQL만 사용했고 모두 종료했다.
기존933/ceaac 공급물·SQL001..066·uv.lock·원본11/동결45·보존35DB는 유지했다.
새 build/import/host 설치·driver/reset/reboot·새 host CAP/path 변경은 없다.

## 실제 LWS/member 수용과 관측 준비 실패

현재 cluster/subject·두 node/helper/boot·기존 pilot·quota/정책·read RBAC·webhook coverage를
자격 전에 확인했다. 기존933 설치/FIRST/cache/mount·native14·두 관측 이미지를 재사용했다.
같은 승인 범위의 새 원래 holder2/egress2, 각 TLS3peer,600초 자격과 packet2를 사용했다.
두 원래 bootstrap이 모두 준비된 뒤 같은 caller/port/FD에서 기존 중앙 경로를 한 번 호출했다.

실제 deployment `a3c6ce13-a3e9-49f3-8658-818b6a7e3561`의 reserve/prepare·정책 CAS3·route 등록·
start가 성공했다. 실제 Group은 `91ab869c-811b-4f2d-a7cb-c377c69067e2`,
LWS UID는 `9c06149c-7465-4f3d-8407-8ada0471d459`다.
worker의 실제 Submitted Group과 서로 다른 노드의 실제 scheduled member2를 원래 graph로
검증했다. 중앙 admission 소요43.628초는 예약 전 preflight를 포함한다.
30초 start-before/60초 프로그램/600초 자격 제한은 변경하지 않았다.
LWS/API 객체 생성은 GPU 프로그램 실행·endpoint Ready·물리 권위가 아니다.

첫 노드의 로컬 prospective source key/token을 만든 뒤 NRI renderer가
`LiveSessionAPIServerInvalid`로 거절했다. 원인은 원래 bootstrap TLS용
`https://kubernetes.default.svc:443`을 NRI API 주소에도 사용한 구성 오류다.
NRI 정책은 정확한 IPv4 ipBlock을 생성하므로 hostname을 허용하지 않는다.
이 정적 계약을 예약 전 검사에서 확인하지 않아 오류가 늦게 드러났다.
추가 Kubernetes 권한이나 GPU/CPU 종류·드라이버 문제가 아니다.
source 등록 POST/NRI 객체·publisher·원문/headACK 수집0, native bind/activate/start/Run0,
사용자 GPU/TLS·비영 정산0이다. 이번 실제 시도는 관측 advance까지 도달하지 않았으므로
중복 poll 제거의 실제 속도 개선을 측정했다고 주장하지 않는다.

실패 뒤 `ScheduledObserverFactory.preflight()`에 기존 renderer의 동일 `_api_endpoint()`
검사를 연결했다. 양 노드를 먼저 확인해 provider IO·source/key 생성·첫 reserve 전에 거절한다.
IP/CA 검사를 풀거나 DNS 예외를 추가하지 않았다. 기존 승인 Kubernetes Service IP인
`https://10.43.0.1:443`과 기존 native 공개 CA를 다음 명시적 관측 입력으로 보존했다.
현재 두 helper에서 이 IP의 실제 TLS SAN/CA를 검증했다. 토큰 전송/새 source/새 실행은0이다.
이 보완은 로컬 최종133시험과 실제 TLS까지 수용됐으며, 보완 후 LWS 재실행 성공은 아니다.

## 정상 중지·보존과 다음 개발/시험

기존 중앙 stop1회를 요청했다. LWS/member API는 사라졌지만 중앙은 배포 rev6/ExecutionUnknown,
Group ApiAbsent·reservation_released=false·release_verified=false,
hold **Unknown/초기180 microcredits/정산0**을 보존했다. source/latest_report는 없다.
미전송 취소였던 이전 Stopped/Released와 달리 이번에는 실제 command/LWS가 발행됐으므로
API 부재·native 미실행·timeout만으로 예약이나 Credit을 해제하지 않았다. 임의 SQL/환불0이다.

두 원래 close/후속 종료 응답·exec exit0·namespace/FD/자격 정리를 확인했다.
원래 close는 no_runtime_attempt=true이나 물리 반환/정산 증거가 아니다.
자기 holder2/egress2만 UID/RV로 정리하고 노드의 해당 Pod mount 부재/빈 stage·S1 원래
header/head/operations0을 readonly 확인·보존했다. 사용자 정책2와 원래 bootstrap client1은
같은 UID/RV/full-spec test·dry-run·CAS로 이전 spec에 복원했다. 기존 정책3·RBAC·pilot·quota
spec/used0은 유지했다. system 보조 quota0과 사용자 Unknown 예약은 서로 다른 값이다.
부분 로컬 source key/token은 원래 비공개 /tmp에 보존했다. 등록/원격 전달/복사/삭제/새 owner
채택0이며 해당 위치는 비공개 검증 자료에 기록했다. 원래 /tmp를 임의 삭제하지 않는다.
자격 없는 operator receipt만 별도 보존했다. 설치된 공식 CLI의 현재 GET5회도 이를 확인했다.

다음 필수 P1-O3/R2는 이번 issued Unknown의 실제 상태·기존 독립 allocation/fence 및 중앙
증거 수용 경로를 대조하는 것이다. ApiAbsent/빈 S1/닫힌 FD나 새 source로 과거 실행을 소급
증명하지 않는다. 기존 Unknown을 강제로 비우거나 새 프로젝트로 우회하지 않고,
허용되는 현재 예산·권한·독립 증거 수준을 확인한 뒤 보정 주소의 새 명시적 원래 실행에서
NRI/raw/headACK/current·유실/재전송/재시작·native GPU/TLS·기존 비영 정산·다중노드를 검증한다.
그 뒤 동일P2 공식 API/CLI/worker 여정 → P3 배포/장애/복구/RC·최종 전수다.
선택 기능/완료 설치 반복 없이 진행하며 첫 배포판은 미완료·physical_backing_verified=false다.
