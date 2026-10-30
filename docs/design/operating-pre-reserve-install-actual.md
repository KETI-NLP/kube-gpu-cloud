# 예약 전 원래 child 준비의 두 실제 노드 수용

기준: `75c2970059bb9042be108c6699d9c67eac6ead34`, v0.829 후속, schema066.
날짜: 2026-10-31. [검증](../evidence/operating-pre-reserve-install-actual-2026-10-31.json).
직전 [동일 child 준비 구현·양 환경 회귀](operating-pre-reserve-original-images.md)를 실제 노드에 공급한 증분이다.
제품/script/TEST 코드 변경은0이다. 첫 배포판 전체 완료나 실제 GPU/LWS/정산 수용 기록은 아니다.

## 실제로 끝낸 일

workstation1과 Spark의 현재 node/helper UID·boot·pilot/worker·기존 설치·설치 공간·RBAC를 먼저 대조했다.
같은 931파일 제품을 `/var/lib/gpu-platform/runtime-pilot-bd4e70b77a63112cbad41de97dcda2ec`에 새로 설치했다.
각 노드에서 원래45입력 bytes/mode·payload931·CLI27을 확인했고 옛 manifest는 AMD34개/ARM47개를 보존·대조했다.
공개9artifact는 backup의 `.local/release-pre-reserve-images-bd4e70b77a63/`에 그대로 있다.
기존 930/cbf579f8 cold cache·18c 설치·중앙41b8353f·gateway fa36542f·worker/source/DB를 전환하거나 덮지 않았다.

각 노드의 기존 hostPID helper에서 **설치된 제품**으로 자기 CPU image-only child 하나를 만들었다.
원래 vendor+pause OCI 전체를 검사하고, 같은 child와 원래 pidfd를 유지한 채 현재성을32회 확인했다.
workstation1 준비는 **224.958초**, Spark는 **94.247초**였다. 이미지 준비에 이미30초보다 오래 걸렸으므로 예약 전으로 옮긴 이유를 실제로 확인했다.
이 수치는 원본 이미지 준비 시간이지 실제 GPU startup·실행 시간이나 미래 성능 보장은 아니다.
각 자기 child만 원래 pidfd로 중지하고 kernel 종료를 확인했다. 닫은 probe를 다음 실제 Group에 채택하지 않는다.

설치 Pod/NetworkPolicy는 node별로 순차 생성·실행했다. 기존2CPU/2Gi quota를 늘리지 않았다.
설치 Pod는 기존 승인 범위의 hostPID/hostNetwork/hostIPC=false, 무SA token, deny-all, host root RO/platform parent RW와8cap 요청이었다.
image-only probe는 별개의 기존 hostPID helper를 사용했으며 새 권한/host 설정을 추가하지 않았다.
이를 실제 daemon7cap/GPUparent14cap·native active·사용자 Group 검증으로 확대하지 않는다.
임시 Pod2개와 NetworkPolicy2개를 알려진 자기 UID 조건으로 정리하고 부재를 확인했다. 새 설치와 원문/cache는 보존한다.

## 검증 수준·실패·보존

이번 실제 workflow의 설치2회와 image-only probe2회는 모두 정상 종료했다. 제품/script/TEST 변경 및 이번 pytest 수집/실행은0이다.
직전 동일 코드의 관련1,569통과와 별도 설치1,569통과는 이력이며 더하지 않는다. 전체33,249는 수집만인 이력이다.
커밋 후 첫 공개 metadata 확인은 로컬 system Python의 pydantic 부재로 클러스터 호출 전에 실패했다.
설치된 의존성을 갖춘 고정 TEST 환경에서 같은 읽기를 완료했다. 제품/클러스터 오류나 더 높은 권한 문제로 해석하지 않았다.
실제 설치·probe의 실패/재시도는0이며 진행 중 exec를 timeout으로 재발행하지 않았다.

새 host 쓰기는 새 전용 prefix 설치와 자기 임시 Pod의 작업 공간뿐이다. probe는 공개 입력 읽기와 자기 프로세스/FD만 사용했다.
새 cache seed·native daemon·GPU 계산·reset·driver·재부팅·서비스·RBAC·quota·중앙 DB/source/Unknown/Credit 변경은0이다.
probe 종료와 Pod 부재는 물리 GPU 반환이나 fence/정산 권위가 아니다. `physical_backing_verified=false`다.
SQL001..066·uv.lock·원본11·동결45와 직전 audit174참조 SHA를 재대조했다. 보존35DB는 접근하지 않았다.
이번 private audit95참조와 SHA는 검증 JSON에 있다. 자격·키·관측 원문은 공개 문서/전달물에 포함하지 않는다.

## 다음 필수 P1-O3/R2

**새931 설치와 image-only 준비 시험은 완료했으므로 반복하지 않는다.**
다음은 보존한930 cold cache를 같은931 실행 계약에 안전하게 연결할 수 있는지 대조·필요한 보정을 하고,
새 설치를 포함한 현재 총량과 남은 native active 복사·전체 startup 시간을 검증하는 것이다.
설치만 들어간다는 사전검사는 전체 GPU 공간 승인이 아니다. AMD에서 큰 base를 무조건 중복 작성하거나 5% floor/시간 제한을 낮추지 않는다.
cache 재사용이 native owner·관측 ACK·권한 승격을 뜻하지 않는다.

그 뒤 완전 operating-v4 template·제한 executor GET·현재 권한·원래 live FD·실제 Group으로
같은 실제 GPU/LWS/TLS, raw/archive/headACK/current·유실/재전송/재시작,
기존 원자 usage/release·원장·Credit 정산/claim·지원 다중노드를 수용한다.
그 다음 동일 P2 설치/사용자 여정 → P3 배포·복구·운영/RC → 최신 고정 소스 전체 회귀다. 첫 배포판은 미완료다.
