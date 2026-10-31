# 첫 Pod와 원래 이미지 캐시의 설정 일치

2026-10-31 · 기준 `341c8baa` · v0.829 후속 / schema066 유지.
[검증](../evidence/operating-first-store-config-2026-10-31.json) · [현재 상태](status.md).

## 수정한 연결 오류

새 실행기 설치 경로와 기존 완료 이미지 캐시 경로는 서로 달라도 된다. 기존 daemon은 명시적인 `image_store`의 원래 root/pin을 사용하지만, 첫 native frame은 compiler에 새 설치본의 기본 root 설정을 전달했다.
따라서 같은 실제 sandbox의 DNS/hostname 파일을 사용하는 Pod recipe와 compiler의 root가 달라질 수 있었다. 로컬 계약에서 확인한 오류이며 실제 GPU 실행 실패를 재현했다고 주장하지 않는다. 더 높은 Kubernetes 권한을 요구하는 문제도 아니다.

공개 operator의 `first_runtime_config`는 기존 daemon의 `image_store_request`와 `image_store_config`를 그대로 재사용한다.
원래 설치본의 canonical base64/TOML/default root를 검사한 뒤, 명시적인 store가 있으면 기존 파생 함수로 root 한 필드만 바꾼다. handler/backend/options/state/CNI/실행기 경로는 유지한다.
독립 `native_pod_mounts` recipe의 root가 그 결과와 같고, 별도 store가 있으면 원래 root pin도 같아야 한다. 정책을 새 경로로 덮어쓰거나 받은 CRI/현재 파일에서 허용 정책을 추측하지 않는다.

같은 검사를 private packet 생성과 첫 native frame의 첫 쓰기 전에 수행하고, 검증한 동일 bytes를 compiler에 전달한다.
함수 자체에는 IO·캐시 승인·프로세스 생성·source/권한 발급이 없다. 이후 원래 FD/현재 pin/Graph/Pod/중앙 권한/CAS와 전체 OCI 검사는 그대로 필요하다.
제품 package·중앙 usage/release·원장·Credit·SQL·의존성은 변경하지 않았다. operator script 두 개의 수정으로 기존933 공급물을 재사용한다.

## 시험과 실패 구분

관련27전체파일은 소스 환경과 별도 기존933 offline 설치 환경에서 각각 **913수집/913실행/913통과**다. 두 환경을 합산하지 않는다.
동일4,645파일 SHA·failure/error/skip0·자기 TMP PG 잔여0이다. 신규 설정 시험22개와 post-Run 경계1경우를 추가했다.
전체 **33,497는 수집만/전수 실행0**이다. 기존 post-activation 시험 ID 하나를 Run 전/후 두 경우로 분리했고 나머지 직전33,474 ID는 보존했다.
Ruff/format5파일·scoped mypy2파일·diff 검사를 통과했다. 이번 standalone Go 시험·paired/capsule 재빌드0이다.

설정 시험은 기존 daemon과 같은 파생 bytes, 나머지 TOML/options 보존, store 없는 byte-exact 경로, 잘못된 root/pin/profile/추가 필드/null/canonical base64/중복 root의 IO 전 거절, 32 동시 호출, packet 조기 거절과 첫 쓰기 순서를 검증한다.
재개방/재호출은 순수 bytes 작성일 뿐 닫힌 native owner·FD·권한을 재채택하지 않는다.

초기 회귀는 두 환경 각각912실행/906통과/6실패였고 최종 성공 집계에서 제외했다. 네 실패는 실제 poll의 이미지 재검사 객체를 TEST 환경이 제공하지 않아 발생했다. 해당 poll AST는 직전 커밋과 동일함을 대조했고, TEST에 객체를 명시해 Run 전 이미지 재검사와 Run 후 원래 인계 검사를 모두 검증했다.
나머지 두 실패는 격리 설치 Python의 TEST child가 부모에만 추가된 pytest tooling 경로를 상속하지 못한 문제였다. child에 TEST 도구 경로만 뒤로 추가했다. 제품 source bridge나 권한/이미지 검사를 완화하지 않았다.

## 실제 Spark 설치와 불명확 응답 처리

이전 검증933/ceaac capsule을 Spark에 **한 번만** 설치했다. 설치 후 wrapper가 실제 manifest의32자리 prefix가 아닌33자리 prefix를 확인하도록 작성된 오류를 발견했다.
원래 응답은 exit1·stderr413bytes와 SHA만 남아 있어 정확한 원래 traceback/installer child 종료 코드를 복구했다고 하지 않는다. 같은 설치를 재발행하거나 성공 응답을 만들어 넣지 않았다.
후속 확인 경로는 hand-typed 문자열 대신 보존된 delivery의 원래 `installation_prefix`에서 가져온다.

독립 읽기 검증으로 실제32자리 경로의 원래 root pin/manifest SHA, 공급 입력45개의 bytes/SHA/mode/owner/nlink와 제품933파일 해시, 설치본 CLI 도움말27개를 확인했다.
기존49 manifest와 원래 cache DB/root metadata도 유지됐다. 이는 파일 설치 증거이며 native/FD 소유권·GPU/LWS·물리 반환·정산 수용이 아니다.
설치 임시 Pod/NetworkPolicy는 기록된 원래 UID 두 개에 한해 조건부 정리했다. 기존 pilot/worker·서비스·RBAC·host 설정·GPU·DB/Unknown/Credit는 변경하지 않았다.

이어 같은 새933 prefix에 공식 layout29·빈 native root1·journal seed2·CNI6파일을 최초 준비했다. SYS_CHROOT1cap·hostPID=false·host root RO/정확한 새 prefix만 RW·SA token 없음/deny-all·기존 quota를 사용했고, 그 자기 임시 UID 두 개도 정리했다. 설치/준비 합계 네 UID만 정리했으며 제품/원문은 삭제하지 않았다.
별도 원래 helper에서45입력·layout29·새8파일·빈 native root·원래 source 이력84파일과 CNI 자격 불복사/불변을 확인했다. 현재 caller/PID1/kubelet/RuntimeClass metadata도 새 설치본으로 대조했다. 조회 FD는 live native custody가 아니며 첫 Go daemon/native/GPU 시도는 아직 소비하지 않았다.
준비 래퍼의 첫 실행은 옛 Pod 계획의 로컬 참조 경로가 없어 클러스터 생성 전에 중단됐다. 그 로컬 경로만 보정했으며 이미 발생한 효과를 재발행한 것이 아니다. 중간 실패를 최종 수용에 숨기지 않는다.

## 보존과 다음 필수 티켓

제품933 SHA `ceaac8780d3a9c93520617076f2ebb5e4a2fad3537e750c4b8313c7ed869d7a9`, 이전 capsule/공개9공급물·audit329 전체참조, SQL001..066·uv.lock·원본11·동결45를 보존했다. 보존35DB 시작/migrate0이다.
원래 실패/로컬/설치본/actual 파일 검증 로그는 backup의 `.local/regression-evidence/operating-pod-startup-20261031/`에 분리 보존한다. /tmp 전체 삭제나 불명확 효과의 자동 재시도는 복구 절차가 아니다.
비공개 audit615참조 SHA는 `ebbdf2cbbdc5942b769a1f301dd7b05bfa0a4268f84a9410a99921fa83f029ce`다. 직전329 전체참조도 같은 해시로 유지했다.

P1-O3/R2는 아직 미완료다. 다음은 실제 전체 template에 compute·LWS/TLS·Pod recipe와 이번 동일 store 설정을 연결하고 현재 실행 자격/source/공간/pin을 확인한 뒤, 같은 원래 installer/Go child/live FD를 유지하는 실제 startup/GPU/LWS/TLS 검증이다.
workstation1은 마지막 측정에서 active+새 설치+5% floor+512MiB+operator128MiB 계획보다532,472,141bytes 부족했다. floor를 낮추거나 큰 base를 중복 작성하지 않는다. 기존 이미지/원문/키/journal은 보존하고, 필요한 경우 정확한 미사용 자기 code-only 후보와 원본 capsule/현재 참조를 먼저 확인한다. 이번 삭제0이며 공간은 예약이 아니다.
이후 실제 raw/headACK/current·유실/재전송/재시작·기존 원자정산/지원 다중노드 → 같은 P2 설치/공식 사용자 여정 → P3 배포/복구/RC·최종 전수다.
API404·Pod 종료·누락·fixture·파일 설치·ACK를 물리 반환/fence/재실행 차단 권위로 해석하지 않는다. `physical_backing_verified=false`, 첫 배포판 미완료다.
