# 버전별 실행 코드와 보존한 이미지 저장소의 명시적 연결

기준: `1a6d6c0b22a32bc3e0003cc25121cf7ba3fa3d8b`, v0.829 후속, schema066.
2026-10-31. [검증](../evidence/operating-explicit-image-store-2026-10-31.json).
P1-O3/R2의 로컬 구현·관련 회귀·오프라인 공급물까지 완료했다. 새 설치본의 실제 노드 수용은 아직 아니다.

## 무엇을 바꿨나

실행 코드가 바뀔 때마다 큰 이미지 base까지 다시 만들지 않도록, 설치 경로와 완료된 이미지 저장소를 분리했다.
프로그램·원래 설정·state/socket·CNI·native 실행 관리는 새 설치 경로를 유지한다.
이미지 content/metadata/native base만 운영자가 명시한 기존 root에 연결한다. active 사본을 없애는 기능은 아니다.

`runtime_original_native_frame.py`의 독립 `image_store` 입력은 `root`, `root_pin`, `helper_sha256`만 받는다.
절대 경로와 root 소유·0700 directory pin을 검사하고 helper SHA를 현재 설치 manifest의 고정 shim과 대조한다.
사용자 template의 prefix를 포괄적으로 바꾸거나 이미지·native 승인 객체를 직렬화해 전달하지 않는다.
기존 S1 bootstrap 선언·불변 header에 같은 선택을 기록한다. 재시작에서 다른 store로 바꾼 header는 거절한다.

원래 설치 `runtime.toml`의 SHA와 기존 handler/CNI/state 계약은 그대로 검사한다.
정상 installer 형식의 top-level root 한 곳만 바꾼 sealed memfd를 만들고, 파싱한 의미가 root 외에는 모두 같은지 대조한다.
설치된 설정 파일은 쓰지 않으며 모호한 root/다른 table/원래 root 불일치는 거절한다.

명시적 store뿐 아니라 기본 store도 원래 inode를 고정하고 시작 시 같은 root의 배타적 flock을 보유한다.
같은 FD를 helper와 원래 daemon bootstrap에 전달하도록 구현했다. 부모는 알려진 종료 뒤 close까지 보유한다.
현재성 검사에서 creator·namespace/cgroup·capability·설정과 root pin/FD를 재검사한다.
이 directory pin/flock은 이미지나 물리 반환 권위, native OFD custody의 대체물이 아니다.
flock을 모르는 옛 프로그램을 자동 채택·중지하지 않는다. 선택 대상은 별도로 보존·확인한 quiescent cache여야 한다.

고정 shim의 새 inventory mode는 원래 containerd 2.2.3 API를 사용한다.
root의 정해진 3개 directory, k8s.io namespace 하나, container/sandbox/lease/진행 중 ingest 부재,
metadata와 native의 flat committed snapshot 수, managed image 수를 검사한다.
외부 workload·active/view·미해결 lease·추가 root 항목은 삭제하지 않고 거절한다.
이는 deny-only metadata 검사다. 전체 OCI/tree 검증·실제 member/원래 live FD·현재 권한·기존 Unknown/S1 복구를 대신하지 않는다.
inventory 응답·캐시·API404·Pod 종료를 GPU 반환/fence/정산 증거로 승격하지 않는다.
이 helper는 cache 내부 DB를 여는 artifact IO이며, 실제 노드에서 파일 전체의 무변경을 입증한 읽기 전용 검사라는 뜻도 아니다.

시작 전 최종 읽기 전용 권한 재검사를 유지한다. 그 뒤 lock/helper IO 전에 시도를 소비하므로 불명확한 응답에서 재발행하지 않는다.
원래 child의 stop·알려진 종료 후 close는 새 생성 권한이 철회돼도 기존 owned 경로로 가능하다.
기존 중앙 usage/release·원장·Credit, CAS·멱등성·감사와 30초 시작 창/선언된 60초 제한은 변경하지 않았다.

## 실제로 실행한 시험

관련 **75개 전체파일의 고유 2,727수집/2,727실행/2,727통과**다.
별도 새 오프라인 설치 환경도 같은 **2,727통과**이며 합산하지 않는다.
각 환경은 겹치지 않는 4개 전체파일 묶음, 제외·실패·오류·skip 0이다.
8개 묶음 모두 같은 4,618파일 SHA였고 전후 같았다. 직전 43개 전체파일도 모두 포함했다.
전체 **33,291은 수집만/전수 실행 0**이다. 이전 33,249 ID를 유지했고 새 Python ID는42다.

선택의 closed shape·mode/inode/정책 변경·기본/명시적 alias 경쟁·32경쟁·FD 누락/재사용·시도 중 불명확·restart/header 불일치,
helper 응답의 잘못된 SHA/추가 필드/중복 JSON/과대 크기/권위 표방·원래 stop/close를 시험했다.
로컬 C-ELF child는 실제 pidfd/상속 FD/flock을 검사하지만 실제 Go daemon/GPU 실행은 아니다.
root 양성 fixture는 별도 TEST user namespace의 자기 interpreter/creator를 사용한다. inventory 성공 seam은 명시적 TEST다.
별도 설치 시험의 namespace child도 설치된 제품 경로임을 검사한다. pytest 도구 경로를 제품 source bridge로 쓰지 않는다.
S1 시험은 자기 SQLite 파일만 사용했다. 최종 묶음의 잔여 `/tmp` PostgreSQL pidfile은0이며 보존35DB는 접근하지 않았다.

같은 Go 소스로 이번 증분의 standalone race **311run/311pass**, daemonport 일반 **137run/137pass**를 실행했다.
parent/subtest run 항목을 포함하며 Python 수에 더하지 않는다. 새 Go run 항목14에는 실제 공식 store의 오염·lease 보존·busy/FD·wire 시험이 포함된다.
Ruff/format은 변경 Python5파일, scoped mypy는 제품/script3파일을 검사했다. 전체 프로젝트 mypy 통과 주장은 아니다.

초기 75파일 실행은 양 환경 각각 **2,687통과/40실패**였다. 38개는 TEST namespace child의 pytest 경로 누락,
1개는 이전 이미지 모듈3개의 보안 참조 목록 누락, 1개는 lock 추가 후 최종 권한 재검사/attempt 순서 회귀였다.
TEST 도구 경로와 명시적 참조 목록을 보정하고 제품의 최종 pre-effect 검사를 복구했다. 기존 순서 단언·시간 제한은 완화하지 않았다.
보정 확인 117통과는 최종 수에 더하지 않는다. 앞선 PID/proc·TEST 소유권/도구·fixture·attempt 보정 실패도 private 원문에 보존했다.
새 namespace 입력은 소스/설치 환경의 제품 경로를 각각 고정한다. 보안 목록 추가는 CVE 면책이나 전이적 도달성 증명이 아니다.

## 공급물·실제 조회·미완료 조건

최종 제품931파일 SHA는 `ac45d4910a757d8c74794abcd12baacade26b318d9f31e2a0d69736ce813bb76`이다.
고정 도구로 7wheel/31 runtime 의존성을 새 설치했다. TEST packaging29파일은 제품 요구사항/uv.lock 변경이 아니다.
양 아키텍처 native ELF 각3개를 재빌드하고 v6 capsule 각45입력·제품931 closure를 독립 대조했다.
공개9artifact/manifest1개는 backup의 `.local/release-image-store-offline-ac45d4910a75/`에 보존했다. 자격·키·DB dump는 없다.
새 예정 경로는 `/var/lib/gpu-platform/runtime-pilot-ac45d4910a757d8c74794abcd12baaca`다. **실제 노드에는 아직 설치하지 않았다.**

양 실제 node/helper UID·boot·pilot, 기존930 store pin/옛 manifest와 새 경로 부재를 읽기 전용 재확인했다.
설치만의 계획은 두 노드에 들어가지만, AMD의 최신 available29,482,160,128B는 향후 active/5% floor/여유/운영128MiB 계획29,678,870,938B보다196,710,810B 부족했다.
기존 다운로드 cache7곳의 regular 할당589,746,176B와 설치 파일/hardlink·symlink 분리를 읽기 전용 확인했다. **삭제0이며 회수량 보장/공간 예약이 아니다.**
옛27곳 정리를 재실행하지 않았다. 이번 host 설치/cache IO/GPU·source/중앙DB·RBAC·서비스·노드 변경은0이다.
SQL001..066·uv.lock·원본11·동결45 및 직전 audit95/174 SHA를 보존했다. 이번 private audit276은 검증 JSON 참조다.

**다음 P1-O3/R2:** 현재 환경/승인·공간 재대조 → 새 설치본의 두 노드 공급·설치 제품의 기존 cache inventory/설정 연결 확인이다.
필요하면 검증한 재생성 다운로드 cache의 최소 부분만 공식 고정 uv로 정리하고 원본·설치·키·journal을 다시 대조한다.
큰 base를 다시 만들거나 5% floor/30초/60초를 낮추지 않는다. 실제 Go daemon의 FD/원래 store 연결·native active/전체 startup 시간은 아직 미수용이다.
이후 완전 operating-v4/제한 GET·현재 권한·원래 live FD/실제 Group에서 같은 실제 GPU/LWS/TLS,
raw/archive/headACK/current·유실/재전송/재시작·기존 원자정산/claim·지원 다중노드 → 동일 P2/P3/RC·고정 최신 전수다.
`physical_backing_verified=false`이며 첫 배포판은 미완료다. 선택 기능이나 새 회계기를 추가하지 않는다.
