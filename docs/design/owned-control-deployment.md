# 장애 정리 보정944의 실제 설치·source8·중앙 정렬

2026-11-03 KST · 기반 `bdfb9ce2` · v0.829 후속 / schema066 · P1-O3/R2.
[직전 구현](initial-joint-cleanup.md) · [검증](../evidence/owned-control-deployment-2026-11-03.json).

## 이번 실제 완료 범위

사용자가 제공한 개발 전용 클러스터의 기존 승인 범위에서 진행했다. 별도 GPU나
상향 kubeconfig를 요구하지 않았다. 제품·TEST 소스 추가 변경0이며, 앞선 CPU 정리·
부모 종료·root 정리 보정을 묶어 공식 offline 설치물로 실제 공급했다.

| 대상 | 이전 | 이번 실제 상태 |
| --- | --- | --- |
| workstation1 / Spark | 940 / `3a107d6a0ea7` | 별도 전용 경로944 / `4e6b14c33efa` |
| allocation / operating source 네 ID | revision7 | 같은 ID CAS7→8·새 epoch/key/build 결속 |
| 원래 Secret / 네 Deployment | 940 | 같은944·Ready3 / 사용자 worker0 |

전체 payload SHA256은 `4e6b14c33efa31a539fdaad58fb9775a4a1850e3ed1e09158184cdc053a4a9ac`다.
이전940 대비 신규4·변경3·불변937·제거0이다. 기존 설치를 덮어쓰지 않고
`/var/lib/gpu-platform/runtime-pilot-4e6b14c33efa31a539fdaad58fb9775a`에 설치했다.

고정 도구161·제품7 wheel·의존31 wheel을 사용했다. 공개 containerd/v2@v2.2.3
원본1,409개를 확인하고 별도 복사본에서 양 아키텍처 native 세 바이너리씩을
현재944 전체 입력에 결속해 빌드했다. 원본 cache·uv.lock은 바꾸지 않았다.
각 V6의45자료/944파일·mode·전체 바이트를 공급 전과 별도 helper에서 대조했다.
두 기존 prefix940와 과거 manifest97개, 이전 source739파일을 보존했다.

FIRST는 각 layout29·빈 native root·노드 전용 seed2·공개 CNI6·tools8을 준비했다.
source 네 ID의 공식 material/source CLI16회·동일 register replay·이전 토큰401×4·
새 원문함/head/ACK/중앙 session0을 확인했다. 새 source82파일은 같은 노드의 전용
경로에만 남겼고, 과거 원문이나 Gap을 새 키로 다시 작성하지 않았다.

중앙도 같은7 wheel의 offline 이미지 검증 후 기존 승인 TLS 경로로 반입했다.
ref/content 대조·CPU smoke exit0·원래 Secret1/Deployment4 UID·RV CAS를 완료했고,
같은 입력 replay의 추가 replace는0이었다. 새 API는
`gpu-platform-api-79c5bcb99c-jw86l`이며 과거 API Pod pin을 현재 입력으로 채택하지 않는다.
별도 READ ONLY 접속에서 `gp_api`·TLS `verify-full`을 확인했다.

설치4/FIRST4/source4/import·CPU smoke5, 총17개의 임시 원래 UID 자원을 조건부로
정리했다. system quota0·원래 DB Ready/PVC2 Bound·이름 지정 GET 권한4·가드2·
gateway0·과거 닫힌 owner/Memory0/로그8·관측 원문92를 대조했다.
source 등록·감사 DB 쓰기 외의 회계·Credit·Unknown 변경은 없다.

## 실패를 성공으로 합산하지 않는 기록

첫 격리 시험은 pidfd/소켓 등 로컬 OS 기능 제한으로 실패했다. 같은 설치본과 시험을
필요한 OS 기능이 허용된 로컬 환경에서 별도 실행했다. 보존35DB는 사용하지 않았다.
초기 집계기가 이전 격리 실행의 JUnit을 읽은 경로 오류는 원본을 보존하고,
새 실제 JUnit·stdout·종료 코드·수집 ID를 독립 대조해 집계를 보정했다.
시험 성공을 로그의 종료 코드 하나만으로 판단하지 않는다.

첫 전송 서버는 system Python의 `cryptography` 누락으로 Ready 전에 종료됐다.
원래 journal 생성효과0·계획4객체 미생성을 조회한 뒤, 검증된 설치 Python으로
새 불변 시도를 수행했다. FIRST도 동시 import의 system quota 사용을 확인해
생성 intent 전에 중단했으며, 빈 원래 폴더를 보존하고 import 정리 후 직렬 진행했다.
source private 어댑터의 사전 치환 assertion도 remote 명령0에서 중단됐다.
보정 후 비실행 확장으로 실제 CAS7→8·원래 ID·객체 이름을 먼저 대조했다.
모호한 CREATE·native 효과를 자동 재전송하거나 원래 실패 기록을 덮어쓰지 않았다.

새 wheel-only 설치본의 관련35전체파일 **1,047수집/1,047실행/1,047통과**다.
별도 collect의 동일 ID/실행0과 새 실제 JUnit·35시험/944설치 바이트를 대조했다.
실패/오류/skip/중복/잔여 임시PG0·새TEST0이며, FIRST122·material333은 이 결과의
부분집합이다. 초기 private 요약8건의 잘못된 경로 집계는 실제 새 JUnit에서 보정했고
원본을 덮어쓰지 않았다. 직전 소스472통과나 초기 격리 실행은 최종 수에 더하지 않는다.
제품·TEST 소스가 같아 이번 Ruff/mypy는 실행하지 않았다.

별도 전체 수집은 **34,978개/실행0/통과0**이며 관련1,047 ID는 그 부분집합이다.
전체 수집을 전체 회귀 통과로 보고하지 않는다. private audit2,973참조·직전206참조와
SQL001..066/uv.lock/원본11 hash/동결45/보존35DB 비기동을 재검증했다.

## 미완료 조건과 바로 다음 작업

이번은 복구 코드의 실제 **설치/FIRST/source/중앙 정렬** 수용이다. 새 정리 명령의
실제 native 효과·root 장착·사용자 GPU/LWS·독립 allocation/fence/물리 반환·비영
정산 수용은 아직0이다. 빈 ACK·CPU smoke·API404·Pod 종료가 그 증거를 대신하지 않는다.
기존 R2는 ExecutionUnknown revision6·보류180·청구0·GPU 예약2로 보존했다.
기존 R2에 없는 원래 S1/parent/root 이력을 이번 설치로 소급 생성하지 않는다.

다음 필수 P1-O3/R2는 **이944/source8/새 API에서 원래 native·독립 제어와 적격
prospective physical 경계를 실제 수용하는 것**이다. 이미 완료한 설치·FIRST·source
갱신이나 단독 metadata 검사를 다시 별도 gate로 반복하지 않는다. 현재 사용자 binding·
정상 quota/예산의 GPU/LWS·관측·기존 중앙 비영 원자 정산·다중노드로 연결한다.
이후 동일 설치 P2 공식 API/CLI/worker 여정 → P3 복구/운영/RC와 고정 소스 전체 회귀다.
드라이버/reset/재부팅·새 회계기·Unknown/quota 별칭 우회·선택 기능 확대 없이 진행한다.
첫 팀 사용 배포판은 아직 미완료다.
