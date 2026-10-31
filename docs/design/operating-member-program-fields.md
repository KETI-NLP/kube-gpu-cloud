# 실제 멤버의 LWS 환경값·leader TLS 연결

[검증](../evidence/operating-member-program-fields-2026-10-31.json) · [현재 상태](status.md) · [직전 이미지 선택](operating-first-image-selection.md).

2026-10-31 · 기준 `4266956e` · v0.829 후속 / schema066 유지.

## 완료한 로컬 연결

서버 compiler가 만든 TLS4환경값을 agent가 전부 거절하던 불일치를 보정했다.
단순 whitelist 확대가 아니라 기존 원래 member resolution/CRI/ServingProgram 경로에서 실제 멤버의 값을 연결한다.
새 central endpoint·권한·회계기·journal·native grant는 만들지 않았다. 중앙 prepared member 응답도 변경하지 않았다.

기존 `create_member_fields`의 선택 항목 `program_fields`로 명시한다.

```json
{"profile":"runtime-actual-member-program-fields/v1","tls_server_name":"engine.example.internal"}
```

leader는 중앙 template와 같아야 하는 독립 서버명을 지정하고 worker는 null을 지정한다.
원래 `/tmp`/hosts/termination/metadata 정책과 함께 사용하며 leader의 독립 CRI mount에는 TLS_ROOT의 빈 host_path·readonly slot이 있어야 한다.
미리 채운 LWS/TLS env·native TLS mount·미래 Pod UID·덮어쓰기·암묵적 fallback은 거절한다. 기존 recipe 미선택 경로는 유지한다.
GPU native base/driver mount는 여전히 별도 독립 정책이다. 이 recipe가 빈 기본 mount를 실제 실행 가능하다고 증명하지 않는다.

기존 `RuntimePermissionRemote.resolve_member`의 현재 중앙 binding/준비 자료와 실제 Pod→StatefulSet/LWS owner graph를 먼저 검사한다.
같은 준비 자료/Pod를 재조회한 뒤 순수 함수로 3개 LWS 값과 leader의 고정 TLS4값·해당 Pod UID의 read-only TLS source 경로만 계산한다.
반환 직전 중앙 준비 자료와 실제 Pod view를 다시 검사한다. 과정 중 실패하면 입력은 그대로이며 host 쓰기/Secret GET/native 효과는 없다.
기존 종료 파일·CRI opaque/CDI·현재 권한·원래 creator/lease·native source/FD·중앙 CAS/멱등성/원자 회계를 유지한다.

ServingProgram은 TLS4개 전부·rank0·고정 cert/key/CA 경로·유효한 DNS 서버명만 허용한다. partial/worker/다른 경로·서버명 형식은 거절한다.
CRI의 중앙 Pod env와 독립 native runtime env도 TLS 값을 정확히 비교한다.
최종 program 검사에서는 같은 Pod의 `serving-tls` source·정확한 destination·bind/nosuid/nodev/ro를 요구하고 누락/중복/별칭/다른 Pod/rw/rbind를 거절한다.
TLS와 무관한 mount source의 완전성은 원래 GPUSpec가 계속 담당한다. TLS 검사에 다른 계층의 불필요한 조건을 섞지 않는다.

## 실제 조회와 참고 계약의 범위

현재 개발 클러스터의 LWS Deployment metadata GET1회로 `registry.k8s.io/lws/lws:v0.10.0` 선언을 확인했다.
tag 문자열을 실제 binary provenance나 실행 권위로 취급하지 않는다. workload/Secret/Pod 생성·RBAC·서비스·노드 변경은0이다.
기존 product compiler의 ordinal group0·2rank·기본 shared Service 범위에서 주소를 계산하고 실제 Pod의 세 LWS literal과 정확히 비교한다.
주소 계산과 기본 shared 정책은 [v0.10.0 AddLWSVariables](https://raw.githubusercontent.com/kubernetes-sigs/lws/v0.10.0/pkg/utils/pod/pod_utils.go) 및
[v0.10.0 NetworkConfig](https://raw.githubusercontent.com/kubernetes-sigs/lws/v0.10.0/api/leaderworkerset/v1/leaderworkerset_types.go)를 대조했다.
다른 모드를 추측하거나 들어온 CRI의 값을 승인 정책으로 채택하지 않는다. 별도 DNS/접속 양성이나 실제 LWS 수용은 아직 아니다.

Secret 값·TLS key bytes·Secret UID/resourceVersion·certificate content 자체를 새 recipe가 조회/고정한 것은 아니다.
여기서 검증하는 것은 현재 중앙 template와 실제 Pod의 volume 정의 및 같은 Pod의 제한된 native mount 선언이다.
인증서/CA/키의 실제 동작은 기존 TLS/provisioning 검증과 실제 사용자 연결 시험으로 확인해야 한다. 이번 fixture를 그 증거로 승격하지 않는다.

## 시험과 공급물

새 시험은 실제 서버 compiler의 TLS leader/worker template → 기존 member resolution/실제 graph 코드(TEST transport) → CRI 정책과 ServingProgram 검사를 연결한다.
rank/path/UID·partial·readonly/source drift·현재 권한 유실·중간 Pod 변경·동시32호출·직렬화 재개방 거절을 검증한다.
synthetic target/Pod/API/네이티브 메타데이터는 명시적 TEST이며 실제 할당/fence/정산 권위가 아니다.

초기54중42통과/12실패는 TEST의 Kubernetes 기본 종료 필드와 정규화된 옵션 digest 누락이었다. fixture만 보충 후54통과했다.
개발 sandbox의 관련271중263통과/기존SELF8거절은 정상 uid1000/root-owned Python에서 재검증하며 chmod·gate/시간 완화는 하지 않았다.
첫 정상 커널 회귀에서 기존6시험이 양 환경에서 실패했다. TLS helper가 다른 저장소의 부분 정책까지 source 필드를 요구한 구현 오류를 직접 KeyError로 확인했다.
기존6시험은 그대로 두고 TLS 검사 범위만 바로잡았다. 중단8묶음의 원래 pytest 종료를 확인·정확한 자기/tmp PG6개만 fast stop·로그/데이터 보존했다.
그 뒤 새60+기존6=66 예비 시험 통과·부분/예비 수는 최종 수에 가산하지 않는다.
560a/4ca 예비 build·공급물은 보존했지만 최종이나 host 설치로 세지 않는다.

## 남은 필수 작업

이번 변경은 실제 멤버 환경/TLS mount 연결 계약의 로컬 구현·시험이다. 실제 node 설치/Go daemon/native active/GPU/LWS/정산을 수용한 것은 아니다.
다음 P1-O3/R2는 독립 native base·driver library/device mount 정책을 포함한 최신 actual operating-v4 template 완성이다.
필요한 최종 공급물만 실제 환경/권한/source/pin/공간과 대조해 적용하고, 같은 원래 installer/Go child/live FD로 actual member/native active/전체 startup·실패 원복·30초/60초를 검증한다.
기존6bf FIRST·cache·source/epoch·중앙/gateway/worker/DB는 그대로 보존하며 완료 설치/seed를 진단용으로 반복하지 않는다.
그 뒤 같은 실제 GPU/LWS/TLS·raw/archive/headACK/current·유실/재전송/재시작·기존 원자정산/지원 다중노드 → 동일P2/P3/RC·최종 고정 전수다.
API404·종료·누락·TEST·이번 metadata 조회를 물리 반환/fence/정산으로 해석하지 않는다.
physical_backing_verified=false·첫 배포판 미완료다.


## 최종 결과와 보존

관련55전체파일 **2,186수집/2,186실행/2,186통과**, 별도 새932/a1c offline 설치 환경도 **2,186수집/2,186실행/2,186통과**다.
환경별4개 disjoint 전체파일 묶음·같은4,634 SHA·최종 실패/오류/skip/잔여TMP PG0이다. 제품 src bridge0·환경 간/예비/중단 수 합산0이다.
전체 **33,387은 수집만/전수0**·기존33,327 ID 유지·신규60이다. 이번 RC 전체 회귀를 실행한 것이 아니다.
Ruff/format6파일·scoped mypy5파일·diff 통과·이번 standalone Go 시험0이다.
정상 자기 커널 pidfd/SCM·새/tmp DB를 썼다. 별도 설치 회귀는 x86 개발 호스트이며 ARM 실행 수용으로 확대하지 않는다.

최종 source payload는932파일 SHA `a1c031977f8af59107ee905e5c96f6f2b0d49a9d5c33858197bc13e9f1f05607`다.
고정 build 도구161·7제품wheel/31의존성·TEST 전용 packaging29·양 architecture 원래 paired 바이너리6개·v6 capsule2개/각45입력을 검증했다.
공개9artifact는 backup의 `/home/san/backup/gpu_platform/platform/.local/release-member-program-a1c031977f8a`에 보존했다. 자격·키·DB 자료는 공급하지 않았다.
실제 host 설치/기존 FIRST·cache 재작성0이다. 새 기본/driver mount 정책과 전체 actual template는 다음 실제 시도 전 완성해야 한다.

private audit232 SHA `fe8cead008c352428bfc80dda129c7df1b8b41954c22dc7449449a2d3b9d1ba0`·직전 audit178 전체 참조·SQL001..066·uv.lock·원본11/동결45를 검증했다.
새 capsule과 manifest 증거는 backup에 보존해 새 감사 참조가 volatile /tmp staging의 수명에 의존하지 않게 했다.
보존35DB 접근0·원래 Unknown/Credit/호출 slot·중앙 usage/release/원장/회계 경로 변경0·첫 배포판 미완료다.
