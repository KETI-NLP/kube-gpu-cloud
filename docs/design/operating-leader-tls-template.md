# 리더 TLS mount 재작성 수정과 양 노드 실제 준비 수용

2026-10-31 · 기준 `b196a2b7` / v0.829 후속 / schema066.
[검증](../evidence/operating-leader-tls-template-2026-10-31.json).

직전 실제 실패의 원인인 **리더 TLS mount 소실**을 수정했다.
이번에는 Spark와 workstation1 모두 원래 bootstrap 준비·현재 확인·정상 종료를 통과했다.
다만 사용자 프로그램을 GPU에서 실행하거나 LWS·예약·정산한 것은 아니다.
예약 직전 발견한 webhook namespace 선택 누락도 기존 설치 절차로 보완했다.

## 계약과 구현

`scripts/runtime_original_native_frame.py`의 기존 경로는 kubelet 설정을 다시 만들기 전에
전체 mount 목록을 비웠다. 일반 kubelet 작성기는 scratch/hosts/termination 세 mount만
만들므로 독립적으로 선언한 리더의 readonly TLS_ROOT 슬롯이 사라졌다.
최초 template만 검증한 시험으로는 재작성 이후의 결함을 잡지 못했다.

새 순수 함수 `rebuild_original_kubelet_template(document, facts)`는 다음을 수행한다.

1. 완전한 원래 template를 기존 `prepare_template`로 검증하고 분리한다.
2. 기존 `user_kubelet_fields`로 보안·DNS·생성 mount 세 개를 작성한다.
3. facts의 namespace가 원래 실행 namespace와 같은지 검사한다.
4. 생성 mount 세 개만 교체하고 **그 밖의 이미 승인된 독립 mount를 원래 값/순서로 보존**한다.
5. 완전한 결과를 같은 template 계약으로 다시 검증한다.

TLS만 특별 허용하는 새 정책이 아니다. 기존 독립 mount 정책을 보존하며 fixture의
`/approved`도 그대로다. 누락 TLS를 추측해 추가하거나 외부 host_path·Secret/Pod 신원·
미래 member를 만들어 맞추지 않는다. source/facts는 변경하지 않는다.
원래 resource 작성 다음에 이 함수를 호출하며 현재 권한·UID/CAS·원래 FD·실제 member/CRI·
allocation/반환·중앙 회계 계약은 바꾸지 않았다. 제품933 payload도 그대로다.

## 실제 검증 범위와 결과

현재 cluster/subject·두 node/helper/boot·pilot·quota·기존 정책·Draft/placement를 확인했다.
완료한933 설치/FIRST/cache/mount·최소 quota·현재 두 관측 이미지를 재사용했다.
기존 승인 native14/고정 mount/Memory stage/NNP/RuntimeDefault 범위이며 새 RBAC·capability·
host path·privileged/hostNetwork·driver/reset/reboot·서비스/커널 변경은 없다.

새 명시적 attempt로 holder2와 exact egress2를 생성했다. 현재 Service/EndpointSlice/
Pod UID와 목적지를 대조하고 각 holder에서 Rancher/Kubernetes/제품 API TLS3peer를
자격 전달 전에 검증했다.600초 제한 자격과 원래 pair packet2를 각 한 번 전달했다.
원래 부모/pipe를 유지하고 두 노드 모두 `NativeExecutionBootstrapRetained`를 확인했다.
각각 S1 metadata와 **실행 전 미래 Go child 이미지 준비**를 완료했다.
같은 원래 port의 current poll도 activation/frontend attempt=false였다.
이는 준비·현재성 증거이지 실제 Go activation/Run·GPU 사용자 실행 증거가 아니다.

실제 사용자/운영자 API로 같은 Draft rev1·placement generation2·비구속 quota/Credit
preflight를 확인했다. 예약 직전에는 기존 pinned LWS webhook의 namespaceSelector가
`gpu-platform.dev/serving-test=true`를 요구하지만 해당 전용 namespace에 라벨이 없음을
발견했다. 기존 검사가 reserve 전에 거절했다. `driver.request_admission`은 호출되지 않았고
admission_attempted=false/sequence=None·중앙 예약/Group/LWS 생성은0이었다.

기존 `prepare_serving_webhook_namespace.prepare`로 현재 권한·원래 namespace UID/RV/
전체 old labels를 검사하고 **라벨 한 개만 CAS 추가**했다. 기존 mutating/validating
webhook 둘의 namespace coverage를 확인했다. webhook 설정 자체·PSA·RBAC·owner·quota는
바꾸지 않았다. 또한 공식 route pin 계약으로 **비활성 deny-only 정책 슬롯3개**를
dry-run/CREATE했다. allow 규칙이나 Group/member/가짜 UID는 없으며 예약/실행 권위가 아니다.
이3개와 라벨은 다음 실제 경로 연결에 필요한 설치 입력으로 보존한다.

이 준비가 끝날 무렵 원래 제한 자격의600초 만료 시점에 도달했다.
만료 시간을 늘리거나 자격/owner를 갈아 끼워 admission하지 않았다.
양쪽 같은 원래 port에 close를 각1회 요청하고 `NativeExecutionCredentialsClosed`와
**원래 exec exit0 둘**을 확인했다. FD 종료·namespace 복원·임시 자격 제거=true,
no_runtime_attempt=true·no_S1_or_GPU_effects=false·normal_route_restoration_checked=false다.
실행하지 않은 route 복구나 GPU 반환 성공을 주장하지 않는다.

자기 holder2/egress2만 원래 UID/RV로 정리했다. 별도 node metadata readback에서
해당 Pod 디렉터리/Memory mount 부재·빈 underlying stage를 확인했다.
두 노드 S1 원래 header/head·operations0을 readonly 대조하고 **이력을 보존**했다.
기존 system 정책3 UID/spec·원래 Failed Pod·quota spec/used0·pilot·Draft rev1 미예약·
source/key/epoch/session/서명 원문·DB/PVC/Unknown/Credit을 유지했다.
API 부재·정상 종료·빈 이력·TLS/ACK를 물리 반환/fence/정산 권위로 사용하지 않는다.

## 로컬 시험과 보존

안정화한4,665 소스 SHA에서 관련 **33전체파일**을 소스/별도 기존933 설치 환경 각각
**1,248수집/1,248실행/1,248통과**로 검증했다. JUnit 사례 일치·실패/오류/skip/
잔여 TMP PG0·환경 간 합산0이다. 새로운24는 리더/worker×SELinux4·옛 소실 경로 재현1·
변조/누락/외부 경로/미래 신원/facts 거절16·분리된 flags1·반복/동시 작성1·실제 호출 연결1이다.
나머지는 기존 관련 시험이며 새 시험 수로 세지 않는다.

예비 두 실행은 각각212실행/208통과/4실패였다. TEST가 기존 `/approved` mount까지
보존된다는 사실을 누락했고, 다음에는 선택 resource 필드의 부재를 고려하지 않았다.
TEST 비교를 수정한 뒤212/212통과·최종1,248에 가산하지 않았다. 제품 계약을 풀지 않았다.
전체 **33,686은 수집만/전수 실행0**이다. 기존33,662 ID 유지·추가24만 확인했다.
Ruff/format2·원래 package map의 scoped mypy1·diff 통과이며 전체 mypy/Go 시험은0이다.

audit285·직전330/이전291·198·184·288·781의 SHA와 참조를 대조했다.
SQL001..066·uv.lock·원본11·동결45·제품933/ceaac payload를 보존했다.
보존35DB는 시작/migrate하지 않았다. DB fixture는 새 `/tmp`만 허용하며 잔여 PID0이다.
제품/이미지 rebuild·import·host 재설치는0이다. 자격/키/원문/private packet/DB는 출력·커밋하지 않았다.
비공개 metadata 증거와 원래 operator transcript는 `.local/regression-evidence/operating-leader-tls-20261031/`
및 기록된 원래 `/tmp` 위치에 보존했다. 새 source로 옛 Gap/이력을 소급 대체하지 않는다.

## 다음 필수 개발·시험

P1-O3/R2: 보존한 비활성 route 슬롯3의 **현재 UID/spec**과 namespace webhook coverage·
기존 설치/cache/image/source/pin/공간을 먼저 검증하고, 그 뒤 새 제한 자격을 발급한다.
닫힌 child/FD·만료 packet·옛 S1을 재사용하지 않고 새 명시적 원래 양쪽 startup을 연결한다.
설치 준비를 자격 발급 뒤에 반복해 유효 시간을 소비하지 않는다.

그 원래 수명에서 기존 중앙 reserve→prepare→실제 Group/route CAS→start/LWS/member·
native bind/activation/Run·GPU/사용자 TLS와 NRI raw/headACK/current·응답 유실/재전송/재시작·
독립 allocation/반환·기존 비영 원자 정산·지원 다중노드를 수용해야 한다.
이후 동일P2 공식 API/CLI/worker 여정 → P3 배포/장애/복구/RC·최종 고정 전수다.
이번 만료로 admission 불가능이나30초 계약의 불필요함이 증명된 것은 아니다.
새 권위/회계기·시간 완화·Unknown 강제 해제·선택 기능으로 우회하지 않는다.
**첫 배포판 미완료·physical_backing_verified=false**다.
