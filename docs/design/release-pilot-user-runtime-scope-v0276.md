# 사용자 LWS 현재 상태와 runtime 추가 읽기 범위

2026-10-04 KST, 기준 `3324015`, 개발 증분 v0.276이다. [검증 기록](../evidence/release-pilot-user-runtime-scope-v0276-2026-10-04.json),
[현재 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.
완료한 [원본 relay ACK와 재시작](observation-node-relay-actual-v0275.md)은 반복하지 않았다.
이번에는 기존 사용자 실행의 현재 상태를 실제 API/CLI로 확인하고, 독립 runtime 집행 경로의 미해결 imports 목적지를 좁혔다.
설정 검사 결과는 allocation·fence·기한·물리 반환 또는 정산 권한이 아니다.

## 실제 사용자 상태

동일 pilot·issuer·operator/user 주체·TTL3600의 기존 승인으로 공식 OIDC 갱신을 수행했다.
server dry-run·public JWKS CAS 교체·issuer Pod 교체·공식 receipt verify와 제품/archive runtime 전후 확인을 수용했다.
서명 private key는 cluster에 저장하지 않았고 TLS·DB·제품 API/worker는 변경하지 않았다.
같은 인증 갱신이나 relay 목적지를 재승인 받지 않았다.

고정 API Pod/image·Service/Deployment UID·namespace/node UID/boot/Ready를 TLS 연결 전후 확인했다.
원래 origin의 Host/SNI와8443·pinned CA를 유지한 loopback tunnel에서 공식 사용자 CLI7개를 실행했다.
`whoami`, 배포, 그룹, 관측 assessment, link list, metering, settlement list는 모두 exit0이다.

| 현재 조회 | 실제 API 결과 | 수용하지 않는 해석 |
| --- | --- | --- |
| 배포 `61e2b08c-61a0-472c-99c1-8e4b96739086` | user-lws-v1, ExecutionUnknown, revision6 | 재실행 또는 예약 해제 가능 |
| 그룹 `f97632d5-87c0-469b-a023-6c3edef910ca` | ApiAbsent, 기존 LWS UID 유지 | GPU 물리 반환 또는 fence |
| 사용자 관측 | link0, Ineligible, rank0/1 연결과6개 필수 capability 없음 | 종료된 진단 source를 사용자 전체 증거로 승격 |
| metering와 정산 | source0, latest report 없음, hold Unknown, settlement0, release/endpoint false | 비영 사용량·원장/Credit 정산 수용 |

최초 읽기 묶음의 `serving preflight`는 Draft가 아닌 기존 배포라 `ServingNotDraft`로 거절됐다.
이는 Credit reserve 시험이 아니며 `CreditExposureUncertain`을 이번 reserve 응답으로 보고하지 않는다.
나머지 GET을 별도 묶음으로 완료했고 owned tunnel2개를 모두 종료했다. 원본 응답은 private 임시 경로에만 보존했다.
직접 managed DB 접속이나 SQL·새 reserve·hold 해제·새 프로젝트/tenant 우회는 수행하지 않았다.

## 기존 검사기 보완과 실제 root 조회

[기존 검사기](release-pilot-runtime-inspection-v0265.md)의 private FD/SHA·TOML v3·1MiB 한도·안전한 field projection을 재사용한다.
`import_scope`를 추가해 고정 allowlist의 정확한 문자열만 occurrence index와 함께 보고한다.
알 수 없는 문자열은 개수만 보고하며 path 정규화·glob 확장·중복 제거·추가 파일 읽기를 하지 않는다.
`imports_resolved`, `additional_read_authorized`와 모든 실행/회계/authority flag는 계속 false다.
새 parser·merge engine·collector·회계기를 만들지 않았다.

현재 두 노드와 기존 helper/controller·container·readOnly host mount·exec 권한을 재검사한 뒤,
이미 승인된 `/var/lib/rancher/rke2/agent/etc/containerd/config.toml`만 메모리에서 읽었다.
최종 두 노드 각각2회 읽기는 file metadata/SHA가 같으며 root SHA는
`7861bf26af42bff617defe33c8586847fa07698317c9bab46611ee8bcecb03fe`다.
두 root 모두 imports1개가 다음 정확한 패턴이다.

```text
/var/lib/rancher/rke2/agent/etc/containerd/config-v3.toml.d/*.toml
```

단계별 고정 allowlist 보정에 사용한 총 node exec는16회이며, 모두 같은 승인 root 파일만 읽었다.
최종4회만16회에 중복 합산하지 않는다. 최초 세 projection의 unknown count1은 설정 실패나 node 장애가 아니라
고정 값 분류의 미인식이었다. root bytes는 같고 원문은 출력/파일 저장하지 않았다.
imports 디렉터리 부재/내용·파일 수·effective merge·활성 native profile은 아직 확인하지 않았다.

참고한 [K3s template 원문](https://github.com/k3s-io/k3s/blob/main/pkg/agent/templates/templates.go)은
config-v3.toml.d 패턴의 출처이며 main 브랜치다. 고정 v1.35.4 raw 조회는 cache miss였다.
이 upstream 조회를 actual binary/활성 config attestation으로 바꾸지 않는다.
[NVIDIA 설치 안내](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/1.18.0/install-guide.html)의
기본 drop-in 경로도 allowlist 참고일 뿐 이번 노드의 import 대상이라는 증거가 아니다.
임의 Python deep merge로 containerd의 effective config를 대신 만들지 않았다.

## 시험과 보존

신규25개를 포함한 최종4파일 수집/실행/통과는165/165/165,8.61초,exit0이며 실패/오류/건너뜀0·경고2다.
정확한 패턴10종·유사 경로/URL/NUL/비밀 문자열 거절·순서/중복 보존·256항목 한도와 기존 private FD 경쟁,
32 reader·native CLI 재시작을 확인했다. source code는 로컬 검사기만 바뀌었다.
최종 전체 수집 수와 실제 실행 수는 검증 기록을 따른다. 선행88/160/163/173 통과와 actual CLI/exec를 최종 pytest 수에 더하지 않는다.
파일명 오기로 exit4·실행0인 묶음도 별도 실패 기록이다. Ruff/format2·mypy1은 통과했다.

SQL/lock63·원본11·동결45와 package v0.263·actual image v0.259/schema062를 유지한다.
원래 capture receipt/journal·source key/outbox·Gap·Unknown을 보존했고 보존35DB는 시작/migrate하지 않았다.
이번 시험은 PostgreSQL fixture를 시작하지 않는 local filesystem/CLI mock 시험이다.
실제 GPU·authority·정산·동일 설치 P2/P3·고정 RC 및 첫 배포판은 미완료다.

## 다음 필수 작업과 영향 범위

다음 P1-O3는 동일 두 toolkit helper에서 확인된 config-v3.toml.d 디렉터리의 `*.toml`만 추가 읽기하는 범위다.
노드별 최대32파일·파일당1MiB·합계4MiB, no-follow regular/single-link·전후 file/list identity 확인과 메모리 전용
검사를 제안했다. 새 경로이므로 기존 root 읽기나 relay 승인을 이 추가 읽기의 권한으로 해석하지 않는다.
추가 범위 응답은 아직 미수신이며 원문/비밀 출력·저장, 다른 imports 추적·socket·host 설정/GPU/DB/Unknown 변경은 포함하지 않는다.

범위가 확정되면 현재 UID/boot/helper/권한을 재확인하고 imports 유무·내용과 정확한 native 적용 조건을 검토한다.
독립 집행 profile의 실제 구현/우회·단절·기한·모든 allocation generation 반환 증거 없이는 source를 적격으로 등록하지 않는다.
이후 사용자 LWS 전체 source/session/rank/Pod UID·철회/epoch/currentness와 같은 실행의 기존 중앙 비영 정산,
지원 GPU 다중 노드·동일 설치 P2/P3·source 고정 clean RC로 잇는다. 추가 선택 기능이나 완료한 설치/ACK 반복으로 대신하지 않는다.
