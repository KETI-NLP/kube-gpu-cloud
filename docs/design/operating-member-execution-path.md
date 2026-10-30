# 운영 v4의 공식 사용자 실행 템플릿 연결

2026-10-30 · 기준 `8575d1a9` · 개발 v0.829 후속 / schema066 유지.
[검증](../evidence/operating-member-execution-path-2026-10-30.json) ·
[직전 실제 source 연결](operating-host-source-connection.md) · [운영 계약](first-release-operating-contract.md).

## 실제 실행으로 가는 경로에서 발견한 공백

원래 host 실행 엔진은 `gpu-platform-original-gpu-host-execution/v4`를 지원하지만,
공식 사용자 member 템플릿의 `runtime_member_resolution`은 v1/v2/v3만 허용했다.
따라서 운영 v4를 선언하면 예약 전 `prepare_template()`에서 거절됐다.
설치 frame의 source 결합과 whole-template 사전검사도 v2/v3만 처리했다.
이것은 Kubernetes 권한이나 GPU 드라이버 문제가 아니라 기존 운영 모드의 연결 누락이다.
기존 설치물 기준 재현1실패와 고정 개발 소스 재현1실패를 확인했으며 최종 통과 수에는 더하지 않는다.

## 보완한 구현

기존 member compiler/resolver에 명시적 v4를 연결했다.
member UID/Pod 이름 없는 예약 전 준비→실제 selector 결합→중앙 현재 member/Pod graph 조회→
기존 bound execution 검사로 이어진다. caller·native·CRI·자원·mount·scope·중앙 권한 검사는 유지한다.
운영 모드에서도 기존 infrastructure 선언과 동일 node/boot/device 범위를 요구한다.
기존 `operating_release`의 닫힌 shape/session/source 설정을 검사하며 물리 driver·release_sources나
선택 진단 hook을 함께 싣지 못한다. v3 실패 뒤 자동 v4 fallback도 없다.

원래 설치 frame은 명시적 `operational_release` 입력의 **기존 source/session**을 결합한다.
그 입력은 정확히 `session_id`와 `source`만 허용한다. source/키/epoch/session을 새로 생성하거나
임의 callback·물리 producer로 바꾸지 않는다. 입력과 템플릿은 detached 사본으로 처리한다.
v2 관측과 v3의 세 독립 물리 source 결합은 그대로다.

whole-template 사전검사는 v4의 완전한 독립 선언·기대 cluster/node/boot·현재 callback을 확인한다.
명시적 v4에는 NVML ALL 질의나 backing 관측을 요구하지 않는다. 이는 승인한 운영 계약에 따른
모드 분리이며 v3의 필수 ALL 질의를 생략하거나 실패 뒤 우회하는 기능이 아니다.
보고서에는 template/source 설정 digest와 모든 권위 false를 기록한다.
이 단계는 source 파일/키를 열거나 native 효과를 실행하지 않으며 **현재 source/head·grant 전 pin·
GPU 반환·정산의 증거가 아니다**. 실제 source 현재성과 사전 운영 정책 선택은 기존 원래 실행 경로가 다시 검사한다.

중앙 API/usage/release·원장·Credit·SQL·원래 dispatch journal·claim CAS는 변경하지 않았다.
새 allocator·회계기·상태 권위·제품 기능을 추가하지 않았다.

## 실패·경쟁·다시 읽기와 회귀

신규28개는 v4 준비/완성/현재 member 결합, 원래 source/session 보존,
파일/source/native/driver IO 없는 사전검사, 물리/관측 입력 혼합·잘못된 scope/session/key 거절,
각 현재성 확인 시점의 철회,16경쟁과 템플릿 다시 읽기의 불변성을 확인한다.
템플릿을 다시 읽은 검증은 원래 프로세스/FD custody의 재구성이나 실제 host 재시작 복구 수용이 아니다.
중앙·Pod·root/native의 양성은 명시적 TEST이며 실제 GPU 시험으로 표시하지 않는다.

같은4546 소스 SHA의 관련12전체파일 **499수집/499실행/499통과**, 신규28 포함·실패/오류/skip0·경고2다.
pytest/runner exit0·새 `/tmp` PG pidfile0이며 기존 v2 관측·v3 필수 ALL, material/해당 권한·
현재 중앙 member 조회·원래 installer/worker의 실패·경쟁·복구 회귀를 포함한다.
기존 TEST 파일은 수정하지 않았다.

새 wheel의 설치된 제품 모듈에서도 신규28개를 별도 재실행해28통과했다.
이 재실행은 pytest 등 **개발 시험 의존성 bridge**를 후순위로 연결했으며 제품 src bridge는 없다.
중복28은 고유499에 더하지 않는다. 최초 재실행 시도는 독립 제품 환경에 pytest가 없어 수집0으로 끝났다.
제품 의존성을 바꾸지 않고 시험 호출에만 bridge를 추가했으며 그 실패/원래 process 자료도 보존했다.
이와 별개인 아래 공식 설치 검증에는 개발 bridge가 없다.

전체 **32,497개는 수집만** 했다. 직전32,469 ID를 전부 유지하고 신규28만 추가됐다.
최신 단일 소스 전수 회귀는 아직 미완료이며 실행0·통과0이다.
Ruff check/format4파일·mypy 제품1모듈·diff 검사를 통과했다.

## 새 개발 실행물과 실제 pilot의 구분

고정 도구161파일 SHA를 유지해 제품7wheel을 새로 만들고 고정 의존성31개로 offline 설치했다.
제품927파일 전체 bytes를 대조했으며 직전927 대비 변경된 payload는 `runtime_member_resolution.py` 하나다.
새 payload SHA는 `18c45577445c77bdb2f030af379985ca6d525938e4f4149148458a09e4bab2e8`이다.
installer/probe의 변경된 두 script도 별도로 공급해야 한다. 개발 소스의 수용을 실제 설치로 바꾸어 쓰지 않는다.

공식 fresh install에서 CLI27·runtime import54·recovery help3·실제 로컬 TLS 연결34·
분리5역할/schema066의 migrate→DB-owner bootstrap→check/replay를 확인했다.
새 `/tmp` PostgreSQL만 사용·종료했으며 보존35DB는 접근/기동/migrate하지 않았다.
SQL001..066·uv.lock·원본11/동결45를 대조했다.

실제 cluster의 현재 자기 인증·namespace/node/helper UID/boot·API/worker4 metadata는 직전과 같다.
이번 실제 host exec·Secret/DB/source 조회·GPU/NRI 동작·변경은0이다.
현재 v0829 중앙과 두 host의 실제 payload는 **기존927/`41b8353f` 그대로**다.
직전 source4 등록/FIRST 증거는 그 원래 설치/binding의 증거이며 새 개발 payload의 실제 실행 증거가 아니다.
원래 네 source·키·epoch·빈 outbox는 변경하지 않았다.

비공개 `.local/regression-evidence/operating-member-path-20261030/audit.json`의76참조가
고정 source/JUnit/ID·기존 실패·설치 bytes/공식 여정·실제 metadata·보호 자료를 결속한다.
SHA는 `37c70137dd96e257e1e6ef2d0106730a5d3df697cf2cdd8b6b14ca13aa1ec803`이다.

## 다음 필수 P1-O3/R2

**같은 v0829 중앙을 유지**한다. 수정한 agent 실행물과 두 설치 script를 실제 host 경로에 공급하고,
원래 source/키/epoch·설치 manifest/build binding을 대조해 새 실행의 사전 연결을 확정한다.
기존 source를 소급 수정하거나 원래 키/이력을 삭제하지 않으며, 옛 source 등록을 새 build 증거로 주장하지 않는다.
완료한 중앙 설치/이미지 반입을 반복할 필요는 없다.

이어 원래 host bootstrap·grant 전 운영 policy/pin·NRI/live custody를 실제로 연결해
같은 비영GPU/LWS의 두 원래 S1/raw/archive/headACK·유실/재전송/재시작/current·
기존 독립 심사/원자 정산/정산 뒤 claim·지원 다중노드를 수용한다.
단순 선언 검사의 통과를 실제 운영 policy 선택이나 GPU 반환으로 승격하지 않는다.
동일P2 사용자 API/CLI/worker·제한 자격/복구→P3 배포/운영/복구/RPO-RTO/RC·최종 고정 전수가 남아 있다.
내부 physical backing 연구·반복 승인·선택 기능을 새 gate로 추가하지 않으며 첫 배포판은 미완료다.
