# 실제 노드 runtime imports 조회와 집행 경로 판단

2026-10-04 KST, 기준 `bb9bdc8`, 증분 v0.278이다. [검증 기록](../evidence/release-pilot-runtime-import-actual-v0278-2026-10-04.json),
[최신 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.
사용자의 “읽어서 판단해서 진행” 지시로 기존 두 helper의 추가 imports 읽기 대기는 해소됐다.
같은 읽기 범위의 재승인 없이 실제 조회와 필요한 transport 구현·실패/재시작 시험을 수행했다.
조회는 성공했지만 독립 allocation/fence/기한/물리 반환과 첫 배포판은 아직 수용되지 않았다.

## 실제 조회 결과

기존 cluster UID·호출 주체·두 node UID/boot/Ready·toolkit DaemonSet/controller 및 helper UID·이미지/
container ID·restart count·readOnly host-root mount를 조회 전후와 각 exec 직전에 확인했다.
현재 `pods/exec` 권한도 확인했다. 새 helper·namespace·RBAC·host mount는 만들지 않았다.

읽은 정확한 디렉터리는 두 노드의 `/var/lib/rancher/rke2/agent/etc/containerd/config-v3.toml.d`다.
기존 [제한 읽기 계약](release-pilot-runtime-import-read-v0277.md)의 목록256·선택32·각1MiB·합계4MiB,
no-follow/single-link/regular FD와 경로·목록·파일의 전후 대조를 적용했다. 재귀 imports는 읽지 않았다.
일반 읽기에 따른 atime 변화 가능성은 있으며, 설정/권한 쓰기는 없었다.

두 디렉터리는 모두 Present이고 각각 TOML1개·324바이트다. 각 노드의 두 번 읽기와 두 노드 사이의 SHA는
`ebd7291b5fff50639defda676165f74747ddf99fc4056c42dac010ebb58a99ba`로 같았다.
version은 생략됐고 nested imports0·NRI table/default-validator 선언 없음·required_plugins0이다.
인식된 runtime handler는 `nvidia`·runtime type은 `io.containerd.runc.v2`다. 임의 BinaryName 값은 공개하지 않는다.
이는 NVIDIA handler의 선언이지 해당 바이너리의 신원·실행 또는 GPU 할당 증거가 아니다.

초기 실제 collector4회와 공용 transport 구현을 사용한 실제 collector4회가 같은 결과였다.
이어 이미 승인된 root config를 새로4회 읽었다. 두 노드의 root는 version3·1962바이트이며 SHA
`7861bf26af42bff617defe33c8586847fa07698317c9bab46611ee8bcecb03fe`로 이전 root와 같다.
imports1은 위 정확한 디렉터리의 `*.toml`이며 root에도 NRI table/default-validator 선언과 required_plugins가 없다.
총 native exec 읽기12회 중 imports8·root4다. root와 imports는 서로 다른 시각의 조회이며 원자적 runtime snapshot은 아니다.

## 구현과 원문 경계

`scripts.inspect_release_pilot_runtime_imports.native_capture_program`은 기존 capture 함수에서 같은 제한 reader를
구성한다. 개발 호스트에서 directory를 열거나 원격 실행하지 않으며 읽기 권한도 발급하지 않는다.
실제 호출자는 앞의 현재 권한·UID를 별도로 재검사했다. 노드에서 추가 Python package를 설치하지 않았다.

native stdout은 원문 bytes를 포함하는 PRIVATE base64 transport다. base64는 암호화나 비밀 제거가 아니다.
이번 호출은 `capture_output` 메모리에만 받아 `project_transport`로 검증·투영했다. 원문/encoded 원문/파일명/
임의 설정 값은 터미널·파일·검증 JSON·커밋에 남기지 않았다. 저장한 결과는 allowlist 선언과 해시뿐이다.

transport는 6MiB 상한·정확한 envelope·중복 JSON key 거절·타입/합계/파일수·canonical base64·파일/합계 용량과
Absent 시 파일 부재를 검증한다. malformed JSON/base64/비밀-bearing 오류는 고정 코드만 반환한다.
기존 root/parser·fragment의 SHA/version 계약을 공유하고 `inspect` 공개 형식은 유지했다.
native error도 고정 코드만 stdout 없이 반환한다. 모든 authority/정산 flag는 false다.

## 집행 경로 판단

현재 읽은 root와 fragment에는 플랫폼 필수 NRI 집행기 선언이 없다. 따라서 기존 ACK를 실제 차단 증거로 삼거나,
설정만 읽고 P1-O3를 완료할 근거가 없다. **이는 NRI가 비활성 또는 집행기가 전혀 없다는 증명은 아니다.**
active daemon/binary/socket·다른 startup 입력을 조사하거나 runtime에 명령을 보내지 않았다.

version 생략을 단순 v3 deep merge로 처리하지 않는다. upstream [containerd v2.2.3 loader](https://raw.githubusercontent.com/containerd/containerd/v2.2.3/cmd/containerd/server/config/config.go)는
version0/1 migration과 native merge/import 처리를 가진다. 이 upstream 코드 검토는 관측된 k3s1 바이너리의
동작 검증이 아니다. 이번 parser는 선언만 투영하며 native migration/effective config를 검증했다고 표시하지 않는다.
조회 가능한 NVIDIA handler를 device exclusivity·deadline·모든 generation 반환 producer로 자동 승격하지 않는다.

다음 필수 P1-O3 구현은 [기존 독립 authority 계약](serving-o3-release-authority-provider.md)과
[설치 영향 검토](allocation-source-install-review.md)에 맞는 **실제 집행 producer 연결**이다.
먼저 전용 사용자 실행에 한정한 native handler/집행 경로와 Create/Start 우회·연결 소실·기한 종료·재시작 시험을
구체화한다. 전역 required plugin 정책이나 legacy device-plugin→DRA 전환을 기본 해결책으로 자동 실행하지 않는다.
그 변경은 플랫폼 외 static/system Pod·다른 runtime handler·GPU advertiser에도 영향을 줄 수 있으므로 대상·
지속성·복구 영향을 기존 격리 pilot 승인과 대조해야 한다. 현재 읽기 성공을 그 변경의 승인으로 대신하지 않는다.
준비되지 않은 변경의 포괄 승인이나 같은 읽기 승인을 다시 요청하지 않는다.

실제 producer가 current node/boot·allocation/generation·정확한 사용자 LWS/Pod/container/device를 확인하고
독립 fence/deadline/full physical return을 증명한 뒤, 기존 source/outbox/중앙 usage/release·원장·Credit 경로로
같은 실행의 비영 정산을 수용한다. 이전 ApiAbsent/Unknown을 SQL·timeout·새 tenant로 우회하지 않는다.
지원 GPU 다중 노드·동일 설치 P2/P3·source 고정 전체 RC는 그 다음이며 선택 기능은 추가하지 않는다.

## 시험과 보존

신규36·최종6파일 수집/실행/통과250/250/250·5.47초·exit0·실패/오류/건너뜀0·경고2다.
전체6,287은1.46초 수집만이다. duplicate/unknown JSON key·타입·bad base64/비정규 padding·깊은 JSON·용량/
합계·Absent 모순·parser 비밀 제외·shared native reader2회 재시작/실패·program 구성 때 대상 directory/exec 접근 부재를 검증했다.
기존 경합·32reader·FD 누수·root/current target 검증도 최종 관련 집합에 포함된다.
초기 직접 pytest 실행은 import 경로로 수집 오류6/실행0, 다음은 새 시험의 str/bytes assertion 오류1이었다.
호출과 fixture를 보정한 최종 결과만 수용하며 초기249통과를 더하지 않는다. mypy의 package-bases 호출 오류도
최종 통과에 합산하지 않았다. 최종 Ruff/format4·mypy2는 통과했다.

SQL/lock63·원본11·동결45·원래 capture receipt/journal과 package v0.263·actual image v0.259/schema062를 유지한다.
이번 source signing key/원래 capture Secret·runtime socket·managed DB·GPU에는 접촉하지 않았다.
보존35DB/새 PostgreSQL 기동0, 객체/설정/PSA/RBAC/원장/Unknown 변경0이다. Unknown 등 제품 상태를 이번에
다시 조회한 것은 아니며 이전 사용자 CLI 증거를 fresh 상태로 복제하지 않는다.
private 안전한 결과·JUnit/수집 log는 `/tmp/gp278.SRUKKG`에 보존한다. 원문은 저장하지 않았다.
