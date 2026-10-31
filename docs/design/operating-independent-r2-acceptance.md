# 독립 R2 설치 수용과 운영 원문 저장소 경계 보정

2026-10-31 · 기준 `44a9c2ad` / v0.829 후속 / schema066.
[검증](../evidence/operating-independent-r2-acceptance-2026-10-31.json) ·
[직전 상태](operating-pair-installed-readiness.md) ·
[운영 반환 계약](first-release-operating-contract.md).

## 승인한 새 수용 기준과 실제 설치

사용자의 후속 진행 승인에 따라 기존 pilot/Unknown/원문을 보존한 독립 신규 설치 수용으로
진행 기준을 전환했다. 기존 tenant의 보호 예산을 올리거나 project를 만들어 우회한 것이 아니다.
앞으로 P1과 같은 설치의 P2/P3는 **`gpu-platform-pilot-release-v0829-r2`**를 사용한다.
namespace UID는 `d3729620-5208-4260-83f1-9a830a6b6174`다. 이 설치를 다시 만들지 않는다.

새 trial namespace `gpu-platform-pilot-trial-v0829-r2`의 UID는
`97ba89c3-9c44-4860-8e57-a1b2fd647985`이며 default-deny를 적용했다.
현재 cluster/주체·두 node/helper/boot, 기존 pilot metadata와 기존 namespace UID를 대조했다.
기존 승인과 같은 별도 PostgreSQL 5Gi/archive 1Gi, DB/API/OIDC TLS, 분리 DB5역할,
새 bootstrap 신원·내부 Credit graph, API/worker3개 범위다.
추가 host CAP/path·GPU 호출·드라이버/reset/reboot·기존 DB/Unknown 변경은 하지 않았다.

옛 중앙 이미지와 현재 코드의 서버/계약10파일 차이를 확인해 이미 검증한 7wheel을 재사용했다.
개발 호스트에서 network=none으로 새933/`ceaac878` 이미지를 빌드했다.
공식 검증은 CLI27·복구 명령3·runtime import54·의존성31·payload933 일치,
read-only rootfs/host mount0/pip check 통과다. 기존125 tag와 base14 layer prefix를 보존했다.
공개 image bytes만 기존 TLS 목적지로 workstation1에 반입했다.
원래 import Pod exit0·containerd ref/content·CPU smoke exit0/restart0·자기 임시5UID 정리를 확인했다.
CPU smoke와 전송 ACK는 GPU 실행·반환·정산의 증거가 아니다.

실제 image는 `gpu-platform-pilot-runtime:local-v0829-operating-ceaac8780d3a`, config ID는
`sha256:d87aaa67dabfc7c95638880599953053cb85282cf866c4f4b5d93e5d6a021cb8`다.
공식 create-only 설치8phase·원래 Job terminal 검사3회, 총11명령이 exit0이다.
제품30객체/trial2객체·불변 history·원래 UID·현재 권한과 기존14개 namespace 및 새 trial을 보존했다.
실제 migrate→DB-owner bootstrap→check는 schema066/DB5역할/정확 release manifest로 통과했다.
별도 PVC2개 Bound·API/worker3의4Pod Ready/restart0·TLS CA/leaf/SNI·live/ready200,
설치된 gpuctl 운영자/사용자 whoami 각 exit0·자기 tmpfs 자격 정리를 확인했다.
새 bare host의 완전 disconnected 설치나 외부 managed DB 수용으로 확대하지 않는다.

기존 v0829는 공식 CLI GET5개로 다시 확인했다. a3c6ce13/rev6 ExecutionUnknown,
Group91ab869c/ApiAbsent·예약 active·release_verified=false·Unknown180/정산0과
6개 quota GPU cap2/reserved2·tenant exposure 차단이 그대로다. 논리 예약과 물리 사용은 다르다.
과거 원래 S1/부분 source 키를 새 실행에 채택하거나 누락된 과거 allocation/반환 fact를 만들지 않았다.

## 전체 회귀 실패와 제품 수정

`44a9c2ad` 전수 시도는 **33,739수집 / 387실행 / 386통과 / 1실패**로 fail-fast 종료했다.
실패는 `test_package_import_boundaries`였다. application의 운영 원문 현재성 검사/보존이
PostgreSQL adapter를 직접 import한 두 곳을 찾았다. 전체 성공으로 표시하지 않는다.

기존 `ServingMeteringRepository`에 현재성/보존 port를 명시하고 PostgreSQL 구현이
기존 `runtime_operating_review.current/retain`을 호출하도록 옮겼다.
현재성은 같은 repository connection, 보존은 같은 UoW/connection/repository를 사용한다.
다른 트랜잭션은 IO 전에 거절한다. 기존 source/head/raw SHARE lock·권한·CAS·불변 이력·
기존 원자 회계와 감사, application의 원래 commit/오류 처리 위치는 유지했다.
새 심사기·회계기·DB/table/SQL·fallback은 없다.

최종8전체파일은 소스/별도 새 offline 설치 각각 **112수집/실행/통과**다.
같은4,674 파일 SHA/JUnit·실패/오류/skip/잔여 TMP PG0이며 새 CPU12개는 부모112에 포함된다.
별도 actor 자식6개씩은 부모 수에 더하지 않는다. 같은 signed S1/실제 로컬 HTTP/새PG의
정상·응답 유실/API 재시작·source 철회, 독립 심사·기존 비영 원자 정산·claim CAS를 재검증했다.
GPU/root/NRI/native 양성은 TEST다. 실제 GPU/LWS 정산 수용이 아니다.
설치/반입11전체파일도 최종 소스에서 **247수집/실행/통과**했다. 묶음 수를 전수에 합산하지 않는다.
Ruff/format5파일·scoped mypy4파일·diff 통과다.

최신 **33,751은 수집만/전수 실행·통과0**, 기존33,739 ID 보존·새12개다.
중간105실행/104통과/1경계실패와 pytest 경로 누락의 수집·실행0, 로컬 render/probe 경로 오류는
분리 보존했다. 원래 실패/Job을 성공으로 바꾸거나 불확실 CREATE를 재발급하지 않았다.

## 공급 버전 구분과 다음 필수 작업

위 실제 설치는 경계 수정 **전**933/`ceaac878`이다.
수정 후 새7wheel/의존성31의933/`3ab4e174`는 **로컬 설치 검증만** 완료했다.
변경은 서버4파일이며 agent/contracts/evidence 등 나머지 payload는 같다.
새 수정본이 이미 실제 배포됐다고 표시하지 않는다. SQL001..066·uv.lock·원본11·동결45·보존35DB는 유지했다.

다음 P1-O3/R2는 수정본을 공식 image/ref/content·현재 UID/CAS 경로로 **같은 R2 설치**에 반영하고,
필요한 gateway/사용자 scope·source/pin/자격 목적지를 이 독립 설치에 맞춰 연결하는 것이다.
node933 설치/FIRST/cache와 종료한 원래 FD·옛 S1을 반복/채택하지 않는다.
그 뒤 실제 NRI/raw/headACK/current·유실/재전송/재시작·GPU/LWS/TLS·운영 종료/독립 심사·
기존 비영 정산/다중노드 → 그 같은 설치의 P2 공식 사용자 여정 → P3 배포/장애/복구/RC·최종 전수다.
내부 backing 연구/H200/더 높은 kubeconfig를 새 gate로 붙이지 않는다.
첫 배포판 미완료·physical_backing_verified=false다.

비공개 audit488참조 SHA는
`8e8f32db8f59fe13db6c68d7664931c7e6130a3dcab00eb1614847f8e7f8d3b0`이다.
실제 새 bundle/key·설치/import journal은 소유자 전용 backup에 보존했고 비밀은 공개 문서에 포함하지 않았다.
TEST 원문 export는 이름을 고정한 signed journal/중앙 canonical 결과만 보존하며 actor context/키/PG data는 제외했다.
