# 운영927·schema066 독립 중앙 설치 실제 수용

2026-10-30 · 기준 `2cedcb4b` · v0.829 후속 / schema066.
[검증](../evidence/operating-central-independent-install-2026-10-30.json) ·
[같은 이미지 반입](operating-central-node-import.md).

## 같은 실행물을 쓰는 새 중앙

이미 반입한927 이미지를 재빌드/재반입하지 않고 공식 설치 도구로 새 중앙을 기동했다.
제품 namespace는 `gpu-platform-pilot-release-v0829`, UID
`4eade8f7-18af-4346-b05c-766efc972a30`이다.
시험 namespace는 `gpu-platform-pilot-trial-v0829`, UID
`4855af7f-2c3a-464c-b089-60eabc5fa2a6`이며 default-deny를 적용했다.
**후속 P1과 같은 설치의 P2/P3는 이 v0829를 계속 사용한다.**
기존 pilot이나 과거 Unknown을 복구했다고 표시하지 않으며 새 설치를 다시 반복하지 않는다.

현재 Rancher 주체·cluster/기존 namespace UID·workstation1 UID/boot/Ready/pressure/runtime,
Kubernetes v1.35.5+rke2r2·Volcano v1.15.2·LWS v0.10.0과 기존 PostgreSQL 이미지 준비 상태를 확인했다.
native 공개 `kube-root-ca.crt`, Kubernetes Service/단일 ready EndpointSlice와
Longhorn 기본 StorageClass를 확인했다. native CA와 Rancher proxy CA를 혼동하지 않는다.
이 확인은 기존 Secret/DB 데이터를 읽거나 새로운 권한을 설치하는 작업이 아니다.

기존 독립 신규 설치 승인 범위와 같은 별도 PostgreSQL5Gi/archive1Gi PVC,
DB/API/OIDC TLS·분리5역할·새 bootstrap 신원/tenant/Credit graph,
ServiceAccount·정책·API/worker3개다. 추가 RBAC·host observer·드라이버/노드 설정·GPU 동작은 없다.
기존 중앙 usage/release·원장·Credit·현재 권한/CAS/멱등/불변 이력/원자 회계·감사는 변경하지 않았다.

## 공식 생성·기동·실제 확인

trial의 namespace/정책2개는 기존 공개 Installer API로 생성했다.
제품은 `release_pilot_kubernetes_bundle.py`의 현재066 renderer와
`install_release_pilot_bundle.py` 공식 CLI만 사용했다.
새 계획·현재 권한·기존7namespace와 새 trial UID 보존·CreateIntent/원래 UID/exact readback·
immutable history·원래 Job terminal 심사를 유지했다. foreign adoption/patch/delete·임의 SQL은 없다.

공식 renderer는 `/tmp` 출력을 요구한다. backup 직접 출력은 제품 CREATE 전에 거절됐으며,
이 제약을 완화하지 않고 새0700 `/tmp` staging에서 한 번 생성했다.
검증된 원래 phase/자격/key/receipt bytes를0700/0600 backup에 receipt-last/O_EXCL/fsync로 보존했다.
실제 CLI는 backup의 그 bundle/history를 사용하므로 임시 staging에 의존하지 않는다.
기존 cluster CA의 serial에 대한 cryptography deprecation 경고도 기록했다.
이번 설치에서 그 CA·클러스터 신뢰 설정을 바꾸거나 경고를 수용 권위로 쓰지 않았다.

제품30객체·trial2객체, 공식 CLI8개 생성 phase와3개 terminal 검사 **11실행/11exit0**이다.
이 수는 pytest 수가 아니다.

| 단계 | 실제 결과 |
| --- | --- |
| 새 PostgreSQL | 원래 Pod Ready·기존 DB 접근 없음·별도5Gi PVC |
| migrate | 원래 Job/Pod exit0·schema066·runtime4역할 검증 |
| DB-owner bootstrap | 원래 Job/Pod exit0·새 tenant/관리자·사용자/project/pool·Credit graph |
| check | 원래 Job/Pod exit0·schema066·DB5역할·정확 release manifest |
| archive/runtime | 별도1Gi PVC Bound·API/worker3의4Pod Ready·정확 config ID·restart0 |
| 실제 TLS/API/CLI | CA/정확 leaf/SNI·live/ready200·설치된 gpuctl 운영자/사용자 whoami 각exit0 |

제품 이미지는 `gpu-platform-pilot-runtime:local-v0829-operating-41b8353f65ed`,
실제 Pod config ID는 `sha256:7fc9151732b52c6f7645a3c42508b005792f61b7154f233f2dd45b82066a1f6a`다.
원래 Job UID/Pod owner/spec/image/terminal을 공식 CLI가 검사했고,
실제 결과·로그·원래4 runtime Pod metadata를 backup에 보존했다.
Job의 기존 TTL3600초는 유지한다. 원래 성공 이력을 보존한 것이며 live Job 영구 보존을 주장하지 않는다.

API의 원래 UID/ReplicaSet/Deployment와 현재 exec 권한을 확인한 뒤 UID10001의
설치된 `gpuctl`을 실행했다. 실제 API CA·인증서·호스트명과 loopback TCP 목적지를 구분했다.
새 product token은 보호 stdin→자기 `/dev/shm`0600 leaf로만 사용하고 finally 정리했다.
argv/env/공개 출력·커밋에는 넣지 않았으며 Kubernetes 토큰은 Pod에 전달하지 않았다.
원래4Pod/정확 이미지/restart0와 두 PVC Bound를 대조했다.

기존7namespace UID와 선택 API/worker4의 UID/generation/이미지/Ready1은 전후 동일하다.
기존 Secret/DB·source/키·Unknown/Credit을 읽거나 변경하지 않았고 보존35DB는 미기동이다.
이것은 선택 metadata와 작업 범위의 대조이며 모든 기존 DB 행의 전역 불변 증명은 아니다.
새 bootstrap의 agent1은 선언된 experimental CPU 경로이며 실제 GPU allocation/fence 근거가 아니다.
새 issuer는 시험용이며 production OIDC 제공자를 선택한 것이 아니다.

## 회귀·증거 수준·다음

같은4541 SHA·관련4전체파일 **112수집/112실행/112통과**, 신규0·실패/오류/skip0·경고2다.
공식 설치의 정확 replay/재시작·응답 유실·권한 철회/UID/spec 변경·불확실 CREATE 재발급 차단·
single writer/불변 이력·phase/Job 순서·새PG 분리 역할/upgrade 보존을 확인했다.
pytest Kubernetes 양성은 TEST다. 별도 실제 설치/Job/TLS/CLI 결과와 합산하지 않는다.
최종 pytest/runner exit0·새 `/tmp` PG pidfile0·제품/script/TEST 변경0이다.
전체32,469은 직전 수집 이력·이번 전체 수집/전수 실행0·최신 전수 수용은 미완료다.

SQL001..066/uv.lock·원본11/동결45를 대조했다.
비공개 `.local/regression-evidence/operating-central-install-20261030/audit.json`의110참조가
원래 두 설치 journal/head·bundle/Job/CLI·전후 metadata·고정 소스/JUnit을 결속한다.
SHA는 `6c09394f6137fd677a7d8b69ab3abfcd78bddbf52ffe59fd601ed31e243aa735`다.

이번은 준비된 cache 이미지에 의한 제품 독립 설치·기본 TLS/인증 수용이다.
신규 bare host의 완전 disconnected 설치·외부 managed DB·실제 사용자 프로그램/제한 자격·
GPU/LWS·비영 정산·지원 다중노드·장애/복구/RPO/RTO·P2/P3 전체 수용은 아니다.
API Ready·Job 성공·합성 fixture를 물리 반환이나 실행 권위로 해석하지 않는다.

**다음 필수 P1-O3/R2:** 이 v0829 중앙과 같은 최신927 host 실행물을 연결하고,
새 실행의 grant 전 source/policy/pin·독립 원래 S1/raw/archive/headACK·유실/재전송/재시작/current를 검증한다.
같은 실제 비영GPU/LWS의 독립 심사·기존 원자 정산·정산 뒤 claim CAS와 지원 다중노드를 수용한다.
이어 동일 설치 P2의 공식 API/CLI/worker·제한 자격·복구, P3 배포/운영/복구/RC·고정 최종 전수다.
완료 빌드/반입/설치·내부 backing 연구·선택 기능·반복 승인을 새 gate로 늘리지 않는다.
첫 배포판은 미완료다.
