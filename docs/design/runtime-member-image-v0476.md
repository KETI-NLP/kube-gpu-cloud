# v0.476 — 실제 kubelet 이미지 참조/ID 구분과 기존 검증 이미지 연결

기준 `2d86c990f26950bbec16cb4064c685edebf65488`/schema062.
[상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md),
[검증](../evidence/runtime-member-image-v0476-2026-10-09.json).
기존 pilot/독립 설치457·image455/node capsule471 보존·이번 코드 미재배포다.

## 실제 버전 소스로 확인한 차이

직전 actual RO의 kubelet은 v1.35.5+rke2r2다. 브라우저 cache miss와 달리 일반 HTTPS에서
공식 v1.35.5 소스6개를 수집했다. 원문은 private /tmp, URL/bytes/SHA는 검증 자료에 보존한다.
공식 [container 생성 코드](https://raw.githubusercontent.com/kubernetes/kubernetes/v1.35.5/pkg/kubelet/kuberuntime/kuberuntime_container.go)는
사용자가 지정한 참조와 runtime이 해석한 imageRef를 다른 ImageSpec 필드에 둔다.
참조 [containerd2.2.3 image store](https://raw.githubusercontent.com/containerd/containerd/v2.2.3/internal/cri/store/image/image.go)는
config descriptor digest를 이미지 ID로 사용한다. 이는 실제 daemon의 ImageStatus/실행 증거가 아니다.

v475의 `config.image.image == Pod image`는 실제 config ID를 거절할 수 있다.
직전 함수 그대로와 real OCI bytes/현재 TEST 중앙·Pod 그래프로 이 거절을 재현했다.
새 코드의 동일 case 수용을 별도 확인했다. 단순히 self-reported user_specified_image만 믿도록 완화하지 않는다.

또한 [공식 v1.35.5 api.proto](https://raw.githubusercontent.com/kubernetes/kubernetes/v1.35.5/staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto)는
기존 동결 파일과 **byte-for-byte 동일**하며 SHA는
`a1ac3e1b238569cee4f5e65cbd826c6fe316fe4721d1d45a8b6c1fbe435de7aa`다.
동결 schema/descriptor/compiler/Go manifests를 수정하거나 버전 차이만으로 교체하지 않는다.
기존 v1.34.1 label 참고와 actual 소스 확인을 구분하며, schema 일치는 실제 packet/whole-CRI 수용이 아니다.

## 기존 이미지 검증·원래 실행 재사용

공식 `OriginalGPUHostExecution.prepare`는 기존 중앙 pre-CID member의 image 참조와 해당 node architecture로
기존 `SandboxImageApproval`/동일 full offline archive verifier를 재사용해 application archive를 검증한다.
request-selected 참조/config digest나 별도 이미지 검증기를 쓰지 않는다.
같은 준비의 현재 권한을 전후 확인하고, 기존 resources pin에 같은 이미지 객체를 보존한다.
검증은 frontend 준비/최초 Run 전에 수행한다. 부분 실패는 기존 failed/원래 참조 경계다.

원래 RPC는 그 객체/원래 identity를 기존 immutable policy에 묶고 IO 전 current를 재검토한다.
`user_specified_image`는 중앙/Pod 참조와 같아야 한다. resolved ID 형식은 검증된 **config SHA**와 같아야 한다.
manifest/index digest 혼동·다른 archive/ref/architecture·미검증/재기준화·archive 변경은 거절한다.
original reference를 쓰는 기존 승인 packet/CPU-only caller는 유지하고, 그 경우에도 잘못된 user_specified_image를 거절한다.
이미지 API 응답/ID/SHA만으로 실제 사용·allocation/fence·물리 반환을 승인하지 않는다.

전체 operator-approved request의 byte 계약, 실제 Pod/Secret 해석 후 재검토,
원래 Native image/rootfs/program/current, 한 번의 RPC/유실 latch/replay/signed 역사 원문을 유지한다.
새 source/provider/key/packet compiler/journal/SQL/회계는 없다. 기존 중앙 usage/release·원장/Credit은 변경하지 않는다.
이 준비 검증이 뒤의 actual rootfs/native 검증을 대체하거나 실제 큰 이미지의 성능을 수용한 것은 아니다.

## 실제 시험·보호 범위

관련13파일 **490 수집/실행/통과**·신규20·단일 최종 고정 source·fail/error/skip0·438.55초다.
전체504파일 **13,585 수집만/전수 실행0**·installed node pytest0다.
real OCI single/multi-arch/index/config bytes·actual local Go/Unix/pidfd/RPC·fresh /tmp PG/API/UoW를 사용했다.
중앙/Kubernetes/creator-native 양성 포트는 TEST이고, actual GPU/독립 authority/비영 정산 수용이 아니다.
resolved ID가 원래 RPC에 연결되는 양성, 잘못된 ID/누락 approval/검사 뒤 archive 변경과 재실행 거절을 검토했다.

초기228시험 중226pass/arm64 fixture2fail은 잘못된 amd64 node 입력 때문이었다.
TEST compiler 입력을 실제 arm64로 구성해 보정했다. 제품의 architecture 검사를 완화하지 않았다.
보정86/신규20 통과를 최종490에 가산하지 않는다. 기존 host execution92개의 본문은 보존하고
coordinator TEST 중앙 template fixture만 새 준비 검증에 맞춰 보정했다.

Ruff/format8·changed3 scoped mypy·동결 descriptor·설계/OpenAPI/diff·보존 검사를 수행한다.
SQL/lock63·원본11/동결45/native64·기존 이미지/rootfs 검증기·중앙 reader/회계·signed 역사·직전 private36을 보존했다.
fresh /tmp PostgreSQL 종료/정리·parent empty다. 보존35DB/제품DB/클러스터/host/GPU/source/자격 접촉·변경0이다.
이번 외부 접촉은 공식 소스 HTTPS 읽기만이다. 비밀 출력/커밋0이다.

## 다음 개발·시험과 첫 배포판 잔여

P1-O3: source가 고정된 current release pair/capsule·production full request 제공을 연결한다.
실제 kubelet incarnation/상속 FD·effective scoped route는 아직 없다. **동결 CRI 교체는 이번 결과의 다음 작업이 아니다.**
원래 primary를 보존하는 전체 연결 계약/실패·재시작 시험을 우선하고, 부분15-method frontend를 primary로 바꾸지 않는다.
node-global 변경은 v475 조회 당시 Pod30/42·기존 pilot/Longhorn/DB에 대한 구체 영향과 backup/rollback을 먼저 한정한다.
NET_ADMIN/NET_RAW 추가 미답변/적용0·같은 승인 재질문/권한 확대/old455 source binding 자동 인수0이다.

same-install actual GPU/source/raw/head-ACK/current·철회/반환→같은 LWS 비영 기존 중앙 정산/claim·멀티노드→
same P2 full offline/API·CLI·worker 사용자/실패/복구→P3 운영/RPO/RTO/RC·전체 회귀가 남았다.
첫 배포판 미완료·선택 기능/목표 축소·완료율/날짜 확정 없음이다.
