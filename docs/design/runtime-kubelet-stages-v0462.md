# v0.462 — 원래 owner를 유지하는 단계별 CRI 실행 연결

기준 `5b5a43da7a73af5a8882b8199d33549ff1ea87bb`/schema062.
[검증](../evidence/runtime-kubelet-stages-v0462-2026-10-08.json), [현재 상태](status.md),
[남은 티켓](../handoff/sol-development/04-remaining-work.md).
기존 pilot 보존·독립 신규 설치457에서 P1→P2→P3 수용 기준을 유지한다.

## 실제 연결의 구조적 누락

RuntimeClass handler는 노드의 CRI 구현에 설정되어 있어야 한다. 객체 생성은 별도 runtime 설치나
별도 endpoint 선택이 아니다. [Kubernetes RuntimeClass 공식 문서](https://kubernetes.io/docs/concepts/containers/runtime-class/).
RKE2의 containerd 설정 template 변경은 RKE2가 관리하는 runtime 설정에 영향을 준다.
[RKE2 공식 구성 문서](https://docs.rke2.io/advanced#configuring-containerd).
이는 private prefix 설치와 다른 변경 범위다. 이번에 전역 설정/서비스/노드/클러스터를 변경하지 않았다.

코드 대조에서 기존 custom daemon v5의 외부 gRPC/TTRPC는 원래 creator의 정확한
pidfd/SO_PEERCRED/SO_PEERPIDFD만 허용한다. 별도 kubelet 프로세스가 직접 접속하면 같은 UID라도
원래 creator가 아니다. 이 gate를 UID0/임의 root client 허용으로 완화하지 않는다.
private455 `runtime.toml`의 handler는 `gpu-platform`이고 default도 동일하다.
직전461 실제 조회의 `gpu-platform-scoped` class Absent와 구분한다. 현재 노드의 effective RKE2 merge/
kubelet endpoint를 새로 관측한 기록은 없으며, global handler 부재를 단정하지 않는다.

기존 `OriginalGPUHostExecution.start()`는 RunPodSandbox→CreateContainer→StartContainer를 원래
creator에서 일괄 호출한다. 이것만으로 kubelet의 LWS Pod 수명/네트워크/Ready를 연결하지 못한다.
이를 새 incoming allocator나 새 journal 대신 **동일 조정기의 단계별 실행**으로 분리했다.

## 구현된 연결 지점

`prepare()`는 원래 source/permission/current·member/application lease·CNI/native inputs/
서비스를 준비하고 원래 socket pin을 보존한다. 아직 세 CRI RPC는 호출하지 않는다.
`run_sandbox(request)`는 설치 전에 고정한 정확한 Run 요청만 허용한다.
`create_container(request)`는 기존 승인 template의 sandbox CID 하나만 원래 Run 결과로 묶는다.
`start_container(request)`는 같은 Create에서 관측한 CID만 사용한다.

순서는 new→prepared→sandbox→created→started다. 같은 잠금/프로세스·stage pin/
retained resource identity를 검사하며, 기존 `start()`도 같은 내부 단계들을 한 번의 잠금 아래 사용한다.
원래 daemon/creator/service/lease/native/source/중앙 permission은 교체하지 않는다.
Run/Create는 동일 socket pin을 사용하고 Start는 기존 Create의 lease/목적지를 그대로 재사용한다.
Create CID는 기존 SHA contract를 검사한 뒤 보존하며, 문자열 자체는 native 권위가 아니다.

다른 요청·타입·unknown wire·순서 오류·중복 호출은 실행 전에 거절하고 정상 시도를 소모하지 않는다.
단계 실행 중 current 철회/응답 유실/부분 실패는 기존 failed latch를 유지한다. 세 RPC 자동 재전송 없음이다.
worker 재시작은 기존 전체 Start 이후의 SAME-owner 경로만 사용한다. 부분 단계에서 이를 복구로
확장하지 않았다. close는 같은 실행 잠금이 끝나기를 기다리고 기존 metadata 정리만 수행한다.
whole-owner 재시작은 기존 signed custody/Owned 복구 계약이며 메모리 stage로 새 실행을 재구성하지 않는다.

별도 CRI server/인증 provider/전역 proxy/새 source/key/journal/SQL/observer/accountant는 없다.
기존 중앙 usage/release·Credit·CAS/감사·불변 원문과 native Go62는 불변이다.
profile/선언 형식과 기존 CLI 일괄 시작은 유지하고 status에 단계만 추가했다.
반환값/status의 native 실행·물리 반환·정산 bit는 여전히 false다.

## 시험과 증거 수준

신규50: 순차 same-owner/no early RPC·정확한 template/CID/socket·foreign/unknown/mutable 입력·
순서/중복·각 단계32경쟁·응답 유실/Unknown·source 철회·close 대기/단계 사이 close·
부분 worker restart 거절·whole-owner 교체 거절·malformed CID·prepare/start 경쟁·stage 변조다.
신규 조정기 양성은 명시 TEST ports이다. 별도 원래 RPC/lease 회귀는 로컬 Unix gRPC·Go fixture·
실제 개발 호스트 pidfd/ELF를 사용하며, 실제 kubelet/native/GPU·LWS 정산 증거가 아니다.
관련10파일 최종359 수집/실행/통과·fail/error/skip0·경고2다. 전체485파일13,019는 수집만이다.
installed/전체 실행0·이번 PostgreSQL 필요 없음·보존35DB 접촉0이다.

예비110pass/44 fixture error는 새 시험 target fixture 누락이다. Ruff fixture import·mypy optional
진단을 보정했다. 중간151/160은 final에 합산하지 않는다. 첫 확장234pass/116 setup error는 기본
offline Go module cache에 잠금 모듈이 없어서 실패했다. 기존 `/tmp/gp313.SOURCE/go-mod`와
신규 private build cache로 재실행했다. source/Go manifests/uv.lock은 변경하지 않았다.
원래 실패/각 terminal/JUnit/수집 로그는 private 보존한다.
최종 JUnit은498.795초(CLI498.83초)다. 종료 전 XML 부재인 audit와 반복 보호 출력의
O_EXCL 거절은 시험 실패가 아니며, 기존 파일 덮어쓰기 없이 보존·동일 내용 비교로 보정했다.

actual cluster/host/DB/GPU/자격/자원 변경·접촉0·actual image/node455 미재배포다.
SQL/lock63·원본11/frozen45/native62/history·직전 private14 hash를 대조해 보존했다.
host source/키 파일을 이번에 재조회했다는 뜻은 아니다. 첫 배포판 미완료·확정 날짜 근거 없음이다.

## 다음 필수 연결·영향 한정

1. 실제 kubelet 인증/원래 사전 승인 Pod/member binding→이 same-creator 단계 경로를 연결한다.
   CRI Version/Status/List/status·조회·종료/Owned 복구·확정 응답의 재조회와 유실 응답의 Unknown을 처리한다.
   첫 요청으로 owner/source를 생성하거나 외부 kubelet에 private daemon 직접 접속을 허용하지 않는다.
2. 현재 primary endpoint/설정/두 아키텍처 artifact와 클러스터 CNI·NetworkPolicy enforcement를
   좁은 읽기 범위로 대조한다. private bootstrap Pod netns의 CNI 성공을 실제 사용자 Pod network로 대신하지 않는다.
   노드 kubelet endpoint 전환은 그 노드의 기존 Pod까지 영향을 줄 수 있으므로 independent namespace 승인에서
   추정하지 않는다. 실제 변경 전 구체 target/영향/롤백을 한정한다. NET_ADMIN/NET_RAW 질문 답변 미수신·적용0이다.
3. 새 scope의 실제 이미지/argv/current policy/placement/route/group-network→FIRST/pre-pin/native/source→
   GPU 원문/head-ACK/current·철회/반환·같은 LWS 비영 중앙 정산/claim·두 노드 학습/추론이다.
   이후 same-install P2 사용자/거절/경쟁/재시작·offline→P3 복구/RPO/RTO/운영/RC·최종 전체 회귀다.

완료한 설치·source 등록·빈 metadata/bootstrap를 반복하지 않는다. 기존 Unknown·원문·PVC·source437/S1은
보존하고 소급 증명/임의 SQL/timeout 반환·선택 기능 추가·현재 목표 축소는 하지 않는다.
