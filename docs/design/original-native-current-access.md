# v0.792 — 예약 전 원래 native poll의 현재 권한·UID 재검사

기준 `a07440f`/v0.791/schema062. [봉인 증거](../evidence/original-native-current-access-2026-10-20.json). 기존 Unknown은 그대로 보존하면서, 후속 실행이 준비 때의 권한을 예약 전 현재 권한으로 재사용하던 빈틈을 보완했다.

## 계약과 구현

기존 frame은 초기 제한 SA의 SSR/SSAR22/UID GET5를 확인했지만 이후 poll은 원래 FD/namespace/manager·journal current와 SSR 신원만 검사했다. SSR 성공은 현재 RBAC나 대상 UID가 유지된다는 뜻이 아니다. `OriginalServingSequence`의 예약 전 current가 이 poll을 사용하므로, 초기 준비 후 권한 철회/확대·대상 교체를 예약 뒤에야 발견할 수 있었다. 실제 과거 Unknown 발생 원인이 이 결함이었다고 소급 확정하지 않는다.

`runtime_original_native_frame.review_native_access`를 초기와 poll에 공통 연결했다. 같은 원래 `KubernetesHTTPS` 포트와 같은 허용/거절 목록·UID 목록을 사용한다. 각 검사는 SSR 신원을 앞뒤로 확인하고 SSAR의 apiVersion/kind·resourceAttributes echo·정확한 bool allowed·denied 모순·evaluationError, GET의 name/UID/deletion을 검사한다. Kubernetes의 빈 core-group 생략만 정규화한다. 요청/정책 mutation·정수 0/1·다른 리소스에 대한 echo·권한 확대도 거절한다. 새 자격 제공자/권위/회계기는 없다.

활성화 전 poll은 기존 `OriginalGPUNodeBootstrap.current()`로 현재 operator 권한/대상도 앞뒤로 확인한다. 활성화 후에는 원래 handoff/current·journal/peer 검사를 유지하면서 제한 SA의 권한/UID를 재검사하되, 계획된 kubelet 전환 중 옛 kubelet이나 bootstrap NodeReady를 다시 요구하지 않는다. 생성 전 current와 기존 driver의 활성화/복구 검사를 대체하지 않는다.

권한 거절은 성공 poll을 만들지 않고 같은 원래 frame을 보존한다. 기존 명시 close에는 새 생성 권한을 요구하지 않는다. close가 필요한 기존 driver의 정상 원복 조건은 그대로이며 새 owner/FD 재구성, timeout 재기동/재전송·자동 환불은 없다. 중앙 admission은 기존 현재 권한/CAS/멱등/불변 이력·원자 usage/release/원장/Credit 경로를 계속 사용한다.

## 로컬 시험과 실제 검증

신규25는 CPU/AST protocol fixture다. 같은 포트의 성공→철회→복원, 최초/늦은 신원 변경, 허용 철회/금지 권한 확대, 잘못된 bool/응답/echo·UID/name/deletion을 거절한다. 실제 poll/close AST 분기를 실행해 철회 후 성공 응답 없음·정리 독립·활성화 후 handoff 조건을 확인했다. 두 원래 포트 TEST와 observer 사이의 철회 경쟁에서 기존 sequence의 중앙 admission 호출이 0이고 같은 포트/uncertain 이력이 보존됨을 검증했다. native/물리 권위 시험으로 쓰지 않는다.

고정 source1914의 **관련9파일300수집/실행/통과·신규25·경고2·실패/오류/skip0**, collection/lint/format/type/diff **정적5exit0**다. 준비25통과는 가산하지 않는다. 초기 준비 lint의 import 정렬/zip strict 두 건은 reader 종료 후 보정했다. **이번 전체 수집/실행0**이며 안정 RC 전수 수용은 남는다.

같은 승인 WS1 UID/boot/driver/helper·cluster/subject를 재확인했다. 기존 native13/hostPID/Unconfined·RO host root/RW parent·지정 UUID/nvidia RuntimeClass·기존 Kubernetes endpoint만 허용한 **자기 Memory256Mi Pod1/정책1**을 사용했다. 실제 제한 SA의 600초 TokenRequest1은 기존 권한이며 새 RBAC/Secret/host 설정 변경은 없다. 기존 빈 native root를 독립적으로 재조회했으며 재생성하거나 옛 owner를 채택하지 않았다.

현재 코드가 들어간 원래 frame에서 **초기와 poll의 같은 제한 SSAR22/UID GET5 재검사·활성화 전 bootstrap current·같은 원래 PID1/kubelet/primary 연결·필수 ALL3 → 명시 close → FD 종료/namespace 복원/자격 제거 → 원래 Popen exit0**을 확인했다. **실제 RBAC를 철회하거나 권한 확대를 주입하지 않았다.** 철회/경쟁/전환/정리 실패 시험은 위 로컬 fixture 결과다. bind/reserve/activate/Create/Start·source/Raw/ACK/fact·사용자 GPU·비영 정산 수용은 0이다. 새 빈 S1 준비 이력1개와 route 준비 이력은 보존했고 route 적용/신호/복원 시험은 아니다.

## 기존 Unknown의 현재 입력

공식 API GET에서 deployment ExecutionUnknown6/group ApiAbsent·만료 Ready scope5·Unknown hold180μC/exposure blocked·각 quota reserved_gpu2/cap2를 다시 확인했다. 전후 scope/deployment/group/events/quota/policy와 Credit의 조회시각 `as_of`를 제외한 필드는 같다. 새 예약/프로젝트로 우회하지 않았다.

과거 원래 tool handle74303은 현재 lookup에서 missing이다. 이것은 terminal exit·물리 반환/fence 증거가 아니며 새 부모/PID/FD로 복구하지 않았다. **확인한 WS1 경로**의 원래 host S1은 부재, 원래 native root는 같은 pin/빈 상태였다. 기존 source4 DB는 sidecar 부재·mode=ro/immutable/query_only/trusted_schema=OFF·전후 SHA/stat 동일 조건으로 조회했다. allocation snapshots0/release facts0/ACK0/quarantine0이고 현재 authenticated registration4/session0이다. 키·writer lock·새 원문·Close/fact/ACK를 만들지 않았다. 이 입력으로 기존 committed-copy recovery를 호출하지 않았으며 빈 기록을 NeverAllocated/물리/fence로 승격하지 않는다. Spark/전체 과거 실행을 새로 감사했다는 주장도 아니다.

## 보존과 다음 필수 작업

자기 Pod1/정책1만 최초 응답 UID 조건으로 정리·API 부재를 확인했다. 실제 Memory 비움·새 S1 operation 없음·native root/route defaults 불변·빈 underlay1 보존을 확인했다. payload825/regular46 전체 SHA·기존28 prefix manifest/sibling pin·제품6 Pod UID/image/Ready/restart는 이전 기준과 같다. 제품 image718/rollout0·불변 package 그대로이며 최신 전체 설치 수용은 아니다. 과거 디스크 자격 잔존 제거/회전과 tmpfs swap/hibernation 부재는 검증하지 않았다.

원문305를 `/tmp/gp792-current.I5PhxuMd`에 봉인했다. audit `853d8edd`/result `7010ec44`·이전508/259/338/657/22·SQL001..062/uv.lock/원본11/동결45 보존·자기 자격 사용 live0·DB35 I/O0다. 검토/커밋/main clean은 같은 root 후속 review/postcommit을 따른다.

**다음 P1-O3/R2-A:** 이번 readonly 감사/Memory/ALL/준비 checkpoint를 반복하지 않는다. 원래 whole native factory의 Create·anchor·Start/exit·재시작·live 관측 source/S1과 전체 FD/VMA/위임·지원 inventory/지연 완료·독립 allocation/end/fence를 구현/수용한다. 기존 Unknown은 적격 독립 복구 입력 없이 새 사실/예약/프로젝트로 우회하지 않는다. 같은 사용자 LWS의 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수까지 남는다. 현재 빈 입력을 후속 절차로 보완했다고 표시하지 않는다. **첫 배포판은 미완료다.**
