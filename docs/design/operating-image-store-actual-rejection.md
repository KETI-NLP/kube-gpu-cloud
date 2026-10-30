# 실제 AMD 설치 수용과 기존 cache 연결 거절의 원인 대조

기준 `f9efc2f17d1ab85181aa5e3e9f261a0b49bfa462`, v0.829 후속/schema066, 2026-10-31.
[검증](../evidence/operating-image-store-actual-rejection-2026-10-31.json) · [직전 구현·로컬 회귀](operating-explicit-image-store.md).
이번 결과는 **설치 수용·cache 연결 미수용**이다. 새 권한을 요청하거나 더 높은 kubeconfig로 우회할 문제가 아니다.

## 실제 완료한 것

현재 두 node/helper UID·boot·기존 pilot·권한·설치 공간과 새 경로 부재를 먼저 재확인했다.
workstation1에 같은931/ac45 제품을 `/var/lib/gpu-platform/runtime-pilot-ac45d4910a757d8c74794abcd12baaca`로 설치했다.
원래45입력 bytes/mode, 제품931파일, CLI27과 기존35 manifest를 검증했다.
실제 manifest SHA는 `c2fd62aa501f809f03e92bf3fbe67d523f09d5d9c095223171c7ce5f8c8e2658`다.
기존과 같은8cap·hostPID=false·host root RO/platform parent RW·무 SA·deny-all 임시 Pod 범위다.
source·중앙 DB/회계·worker·RBAC·노드 설정이나 GPU는 변경하지 않았다.

그 설치 제품으로 기존930/cbf store의 inventory/설정 연결을 **1회 시도했지만 거절됐다**.
입력·원래 설정 root-only 파생·root pin·고정 helper를 후속 읽기 전용으로 확인한 결과는 정상이다.
원래 실패는 exit1·stderr679바이트와 SHA만 남겼고 raw stderr는 보존하지 못했다. 최초 실패 분기를 독점적인 원인으로 단정하지 않는다.
같은 제품 inventory는 재발행하지 않았다. 별도 진단으로 현재 상태에서 확실히 거절되는 조건을 확인했다.

## 확인한 상태와 의미

공식 containerd 2.2.3 API 기반의 공개 진단 ELF를 자기 Pod의 sealed memfd에서만 실행했다.
중앙 metadata와 native snapshot metadata의 Bolt DB를 **둘 다 ReadOnly**로 열었고, 성공한 진단 전후 두 DB SHA가 같았다.

| 항목 | 실제 조회 결과 |
| --- | --- |
| namespace | k8s.io 하나 |
| container / sandbox / lease | 각각0 |
| image | 4 |
| 중앙 snapshot metadata | Committed2 |
| native snapshot metadata | Committed2 + View2, View의 parent 존재 |

이 표의 native는 containerd 저장소의 backend metadata이며 GPU 물리 상태가 아니다.
View2가 있는 한 현재 inventory의 모든 native snapshot을 flat Committed로 제한한 검사는 통과할 수 없다.
container/lease0·논리 snapshot 부재를 native 정리나 GPU 반환으로 바꾸어 해석하지 않는다.

고정 의존성의 `core/metadata/snapshot.go`에서 `Remove`는 논리 bucket/lease 연결을 지우고 snapshotter dirty를 표시한다.
backend snapshot 제거는 별도의 garbage-collection 경로에 있다. 제품 `imagecache.Execute(checkOnly)`는 View 검사 후 이 metadata Remove를 호출한다.
따라서 논리 Remove 성공만으로 native View가 즉시 사라진다는 전제는 성립하지 않는다.
새 `/tmp`의 독립 fixture로 같은 공식 native/metadata API를 실행해 **논리 View0 / native View1**을 race 시험1개로 재현했다.
이는 현재 거절 조건과 수명 처리 차이에 대한 근거다. 실제 View2 각각의 원래 생성 요청·완료 ACK·parent 귀속을 추가 대조하기 전에는 임의로 자기 객체라고 채택하지 않는다.

첫 읽기 전용 진단은 Stat adapter 미구현으로 실패했다. 그 source/ELF/stderr는 보존하고 별도 v2 진단에서 보정했다.
진단 adapter·로컬 래퍼의 보정은 제품 변경이나 실제 cluster 수용 성공으로 세지 않는다.
실제 product inventory1실패, 읽기 전용 진단, 로컬 dependency race1통과를 서로 구분한다.
이번 pytest·제품 Go 회귀 실행은0이다. 같은 제품의 직전 관련/별도 설치 각각2,727통과·Go race311/일반137·전체33,291 collect-only는 이력이다.

## 보존·정리·현재 공간

View·lease·snapshot·image·download cache를 삭제하거나 GC하지 않았다. GPU/daemon/Group도 시작하지 않았다.
Spark의 새ac45 설치는 시도하지 않았다. 이미 알려진 연결 문제를 두 번째 노드에서 같은 방식으로 반복하지 않는다.
workstation1 새 설치본과 기존930 cache/18c/bd4·중앙41b/gateway fa365/worker/source/DB를 보존했다.
임시 Pod `e277caf6-28ad-4544-9ac8-706855e2c0ef`와 정책 `d3f2fe76-d75f-4e41-b60c-1e6d0a377a98`만 원래 UID 조건으로 삭제·부재 확인했다.
이는 API 객체 정리이며 GPU 반환 증거가 아니다. 최종 양 node/helper/boot/pilot·AMD35/ARM48 옛 manifest와 AMD931 payload를 다시 읽어 대조했다.

정리 뒤 AMD available29,152,296,960B, 현재 active/floor/여유/운영 계획29,678,870,938B로526,573,978B 부족하다.
사전에 조회한 재생성 cache7곳 regular 할당589,746,176B는 아직 정리0이며 회수량 보장/공간 예약이 아니다.
새 프로그램 설치로 실제 공간도 달라졌으므로 직전 약196.7MB 부족 관측을 현재 값으로 재사용하지 않는다.
SQL001..066·uv.lock·원본11·동결45·직전 audit276참조와 보존35DB 경계를 유지했다. 이번 private audit92는 검증 JSON 참조다.

## 다음 필수 P1-O3/R2

먼저 cache 검사 producer의 논리 Remove/native View 수명을 로컬 재현과 같은 공식 API 기준으로 보정한다.
원래 key/parent·완료 ACK·현재 pin·경쟁/응답 유실/재시작과 다른 producer/Unknown lease를 구분해야 한다.
cache-artifact 관리와 GPU/native 실행 권위를 분리하고, 거절 조건을 몰래 지우거나 무조건 GC해서 통과시키지 않는다.
이미 남은 View2는 원래 이력·parent와 보존 상태를 대조한 명시적 복구 계약이 필요하다. 지금은 제거·수용하지 않았다.

그 뒤 필요한 보정 공급·같은 store 연결·현재 공간/필요 최소 재생성 cache 정리·원래 Go daemon FD/store·native active/전체 startup 시간 검증이다.
5% floor·30초/60초·현재 권한/CAS/Owned·기존 usage/release/원장/Credit과 Unknown 보존은 유지한다.
이어서 실제 Group의 GPU/LWS/TLS·raw/headACK/current·유실/재전송/재시작·기존 원자정산/claim·지원 다중노드 → 동일P2/P3/RC·최신 고정 전수다.
`physical_backing_verified=false`, 실제 cache 연결/GPU/LWS/정산과 첫 배포판은 미완료다.
