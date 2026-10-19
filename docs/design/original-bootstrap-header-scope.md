# v0.791 — 실제 S1 헤더와 원래 startup checkpoint 검증 일치

기준은 `f33f6b5`/v0.790/schema062다. [봉인 증거](../evidence/original-bootstrap-header-scope-2026-10-20.json). 실제 개발 클러스터의 기존 WS1에서 실행 전 원래 연결을 검증하다가 정상 준비 응답을 거절하는 결함을 발견하고 수정했다. 새 권한이나 회계 경로를 추가한 작업이 아니다.

## 원인과 계약

기존 `S1InstallJournal` 헤더는 `attempt_id`, `manifest_digest`, `cluster_uid`, `node_uid`, `boot_id`, `host_bootstrap`의 6개 필드다. `host_bootstrap.target`의 context/server/namespace 등은 전체 `host_bootstrap`과 그 digest에 포함된다. 그런데 `OriginalInstallerStartup.receive_ready`는 target 전체를 헤더 최상위에도 펼쳐 해시를 재계산했다. 실제 target에는 scope 외의 필드가 있으므로 실제 S1 receipt와 달랐다. 기존 CPU fixture는 target을 scope 3개로만 만들어 이 오류를 놓쳤다.

검증 측의 최상위 scope를 기존 S1과 같은 3개 필드로 제한했다. 전체 선언의 digest와 `host_bootstrap`은 그대로 포함하므로 context 등 나머지 대상 설정도 계속 결속된다. 헤더의 임의 필드를 무시하거나 receipt 검사를 생략하지 않는다. 기존 권한/current/CAS/멱등성/불변 이력·중앙 usage/release/원장/Credit은 바뀌지 않았다.

시험 fixture에 scope 외의 context를 추가하고, 실제 `/tmp` S1 헤더/receipt를 CPU pipe로 전달하는 양성·전체 target을 최상위에 펼친 위조·target context 교체 거절을 추가했다. 실제 파일 이력은 전후 동일하다. 이 시험의 root directory pin/process/권한/namespace 응답은 명시적 TEST이며 실제 native나 physical 권한이 아니다.

## 실제 검증과 실패 처리

현재 클러스터/subject·WS1 UID/boot·기존 helper·RuntimeClass·승인 native13/hostPID/mount를 재확인했다. 기존 독립 source 4종은 각 원래 registration 파일을 현재 authenticated TLS GET과 공식 `_registered`로 대조했고, session 목록은 모두 비어 있었다. source 파일/키/epoch/outbox/Raw/ACK를 변경하거나 파일 metadata를 새 owner로 채택하지 않았다.

새 Memory 256Mi stage Pod1과 필요한 Kubernetes endpoint만 허용한 정책1을 사용했다. 새 native root는 공식 FIRST 준비로 만들었다. 기존 제한 `agent-execution` SA에 600초 TokenRequest 2회를 사용했으며 새 RBAC/Secret은 만들지 않았다. 기존 로컬 pilot issuer의 같은 claims로 API GET에 사용한 토큰은 서버 issuer/권한 변경이 아니다. 실제 자격은 공식 transport로 전달하고 원격 원래 tmpfs FD의 단회 쓰기 검사를 통과했다. tmpfs의 swap/hibernation 부재나 과거 디스크 stage 안전 삭제/회전은 증명하지 않았다.

첫 frame은 실제 준비 응답 후 **헤더 검증 line288에서 거절**됐다. 원래 부모/pipe를 유지해 원인을 조사했으며 timeout 재전송/kill/자동 재시작은 없었다. 실제 S1 operation이 비어 있음을 확인한 뒤 거절된 원래 부모의 입력을 명시적으로 닫았다. 이 시도는 정상 close 성공이 아니다. 별도 자기 Pod의 실제 tmpfs 검사에서 다른 정확한 launcher 없음·7개 파일/해시·빈 S1·kubelet 설정 불변을 확인하고 자기 파일만 제거했다. 첫 S1/route 준비 이력은 보존했다.

첫 read-only helper의 `checkpoint-inspect.json`은 **S1 헤더/빈 operation의 증거만** 사용한다. helper namespace의 stage는 host underlay이지 holder의 Memory mount가 아니므로 그 빈 목록은 자격 제거 증거가 아니다. 당시 route 불변 flag도 실제 조회가 없어 채택하지 않았다. 이 한계는 `inspection-limitations.json`에 명시했고 이후 자기 holder의 `clear-rejected-stage-result.json`과 `accepted/final-check.json`에서 실제 tmpfs·route를 검사했다.

모든 원래 reader 종료 후 source를 수정하고 고정했다. 수정 후 새 메타데이터 준비 attempt의 **원래 PID1 manager stream·kubelet pidfd·기본 containerd socket/peer pidfd·제한 SA SSR/SSAR22·UID GET5·필수 NVML ALL mode3**를 보유한 checkpoint가 실제로 수용됐다. 같은 부모/Popen/pipe로 poll → 명시적 close → FD 종료·원래 cgroup namespace 복원·private 자격 제거 → 원래 Popen exit0을 확인했다. 별도의 재구성 owner나 cached 권한은 없다.

**bind/reserve/activate/Create/Start는 하지 않았다.** 현재 실제 deployment는 ExecutionUnknown/revision6, scope는 만료 Ready/revision5, 기존 group은 ApiAbsent다. 만료 binding은 실행 전 template metadata에만 사용했고 현재 실행 권한으로 취급하지 않았다. route는 준비만 했으며 적용/신호/복원 시험은 아니다. 빈 S1 2개와 native root를 보존했고 이는 live 관측 source/S1·사용자 GPU·allocation/end/fence·물리 반환·정산 수용이 아니다.

## 시험·보존·다음

고정 source1913에서 **관련8파일275수집/실행/통과·신규5·경고2·실패/오류/skip0**, collection/lint/format/type/diff **정적5exit0**다. 준비61통과는 별도이며 가산하지 않는다. **이번 전체 수집/실행0**이고 최종 전수 수용은 남는다. 실행 중 생산 source 수정이나 살아 있는 시험 중단은 없다. private checker의 registration nesting/placement와 binding 차이/UTC 표기 차이 및 시스템 Python import 실패도 별도 보존했다.

자기 Pod1/정책1은 최초 응답 UID 조건으로 정리하고 API 부재를 확인했다. 빈 underlay1·설치·S1/route 이력은 보존했다. 설치 payload825/regular46 전체 hash·기존28 prefix manifest/sibling pin과 제품6 Pod의 UID/image/Ready/restart가 이전 기준과 같다. 실제 제품 image718/rollout0·기존 package 불변이며 최신 전체 설치 수용은 아니다. API 전후 scope/deployment/group/events/quota/policy 및 Credit의 `as_of`를 제외한 필드는 같다. 첫 post-API 전체 동등 비교는 정상 조회 시각 차이로 실패했으며 변화 없이 같다고 덮어쓰지 않았다.

원문508을 `/tmp/gp791-native.rHlOF7xf`에 봉인했다. audit `b3841384`/result `95657b91`·이전259/338/657/22·SQL001..062/uv.lock/원본11/동결45 보존·자기 자격 사용 live0·DB35 I/O0다. 검토/커밋/main clean은 같은 root 후속 review/postcommit 기록을 따른다.

**다음 P1-O3/R2-A:** 이번 checkpoint/Memory/ALL 공급을 반복하지 않는다. 기존 Unknown의 원래 S1과 적격 독립 allocation/end/fence 복구 근거를 대조하고, 현재 사용자 권한/scope와 구분한 whole native factory의 primary/Create·anchor·Start/exit·재시작·live 관측 source/S1을 수용한다. 전체 FD/VMA/위임·지원 inventory/지연 완료, 같은 사용자 LWS의 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수가 남는다. Unknown/만료/404·새 source/project 우회·선택 기능 확대는 하지 않는다. **첫 배포판은 미완료다.**
