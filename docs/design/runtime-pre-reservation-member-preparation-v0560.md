# v0.560 — 예약 전 독립 실행 입력 검증·실제 selector의 후속 연결

기준 `0e45f7d` / v0.559 / schema062. [현재 상태](status.md), [검증 자료](../evidence/runtime-pre-reservation-member-preparation-v0560-2026-10-12.json), [기존 compiler](runtime-member-offline-compiler-v0550.md), [현재 scope·placement](runtime-current-user-scope-placement-v0559.md)를 잇는다. P1-O3 최초 실행 준비의 시간 순서를 보정한다. 새 실행 profile/source/journal/상태 권위/회계기는 만들지 않는다.

## 구현·불변 계약

기존 compiler는 독립 입력 전체의 정적 검사에도 실제 group/Pod selector와 Pod name을 요구했다. 따라서 준비 오류를 알아내기 위해 먼저 예약하거나, 미래 신원을 합성할 유인이 있었다. `prepare_template`는 selector와 Pod name이 **없는** 기존 운영자 template을 받아 source/permission/Kubernetes origin·native Options·자원·layout·caller·namespace ABI·opaque·CDI·두 recipe·infrastructure/driver/release의 같은 정적 검사를 예약 전에 수행한다. 없는 신원 필드를 None·빈 dict·빈 문자열로 대신 제공해도 거절한다.

실제 신원과 시간, 승인 근거를 생성하지 않는다. 계산한 wire는 검증용 복사본에만 사용하고 결과는 입력의 detached 사본이다. 원래 네 정책 slot은 빈 문자열 그대로다. 결과는 기동 선언이 아니며 기존 `declaration`, bound execution·startup·Owned와 member resolution이 직접 받으면 거절한다. 준비 성공·파일 hash는 현재성 lease나 권한이 아니다.

`complete_template`는 별도 실제 `{member_selector, pod_name}`만 붙인다. 준비 단계부터 모든 정적 검사를 다시 수행하고 기존 `compile_member`의 네 slot을 채운다. 완료 출력은 기존 unbound 선언과 byte-exact 동일하다. binding/attempt/generation/start_before/deadline·현재 Pod와 프로그램은 이후 원래 중앙 조회·graph·permission/native 경로가 확인한다. selector 파일을 operator가 썼다는 이유만으로 실제 신원을 수용하지 않는다. 권한 철회 이후의 완료 출력도 기동 시 거절해야 한다.

원래 Pod-bound termination 비교의 UUID·실제 경로·random leaf 검사를 유지한다. 별도 `approved_residue`는 독립 정책의 단 하나의 **빈 host path**만 검사하고, 실제 Create나 받은 host path를 받지 않는다. 준비용 내부 static branch는 selector/name 부재·deferred Run/Create·원래 request custody를 요구한다. bound/Owned와 원래 default branch에는 새 준비 조건을 넣지 않았다. 현재 권한/CAS/멱등성/불변 이력/원자 회계·감사와 중앙 usage/release·원장·Credit은 변경하지 않았다.

## 공식 운영 순서

독립 운영자 승인 자료를 먼저 작성한다. `template.json`은 기존 여섯 키이며 `execution.member_selector`와 `execution.rpc.pod_name`은 없어야 한다. 나머지 신원·설치·정책 입력은 독립 근거로 작성한다. received CRI/현재 Pod를 나머지 보안·mount·device 정책으로 채택하지 않는다.

```sh
python -I -B -m gpu_platform_agent.runtime_member_compile \
  --prepare --template /operator-private/template.json \
  --output /operator-private/prepared-template.json
```

원래 manager/primary/kubelet·SELF custody와 native 입력 준비가 완료된 뒤에만 공식 사용자 예약·prepare/dispatch를 수행한다. 실제 Submitted group/Pod가 생기면 현재 중앙·Kubernetes 근거에서 selector/name을 얻어 별도 owner-private 파일로 작성한다. 미래 ID·Pod·기한이나 synthetic fixture를 사용하지 않는다.

```sh
python -I -B -m gpu_platform_agent.runtime_member_compile \
  --template /operator-private/prepared-template.json \
  --member /operator-private/actual-member.json \
  --output /operator-private/member-execution.json
```

`--prepare`와 `--member`는 동시에 사용할 수 없다. 기존 완전 template의 단일 단계 CLI는 유지한다. 원래 private FD custody/strict JSON·0600 export·O_EXCL·file/parent fsync를 재사용한다. 응답 유실/parent fsync 실패 후 이미 발행된 원본은 보존하며 재시작·같은 출력 경합은 덮어쓰기/자동 채택하지 않는다. 준비 단계는 파일과 실제 host/source의 현재성을 보장하지 않으므로 효과 직전 재검사를 생략할 수 없다.

## 이번 실제 관측과 수용 경계

같은 `user-25cp2`·보호 kubeconfig FD로 현재 scope Ready3 / placement generation2 / Draft1 / policy2 / Credit을 공식 TLS API/CLI에서 읽었다. 양 노드의 원래 설치557·manifest/native ELF/caller/anchor·PID1/cgroup namespace·원래 kubelet/primary socket과 실제 driver/GPU mapping을 확인했다. 각 노드 infrastructure3(device-plugin/DCGM/persistenced)의 원래 process/cgroup/device FD·Pod/DaemonSet binding과 typed PID1 조회를 대조했다. 이는 original native lifetime FD 보존이나 allocation/fence 권위 수용이 아니다.

같은 source ID/epoch/principal과 AMD revision11·ARM2의 등록을 실제 TLS로 각4개씩 확인했다. 기존 loader/current·빈 raw/ACK/central session과 원래 source28파일/노드, layout29/노드, CNI6/노드, 키2/노드, user/pause archive·link/pod-root pin을 검사했다. 키/token 원문 출력·재공급·CAS/FIRST/append/ACK·daemon/kubelet signal/BPF/CNI ADD/DEL/GPU 효과는 없다. source 현재 등록/빈 ACK가 allocation·fence·물리 반환 증거는 아니다.

같은 managed pilot의 `gp_api`/verify-full TLS/password·Repeatable Read READ ONLY로 전후 group/예약/hold/authority session/fact/usage/ledger0 및 Draft/policy 이력을 확인했다. 이는 보존35DB나 과거 pilot Unknown의 해제를 뜻하지 않는다. 제품4 원래 Deployment UID/full spec/Ready1, API·DB Pod UID, Secret hash, node UID/boot/helper를 대조했다. scope-worker Pod의 원래 신원 보존은 주장하지 않는다. 동일 fixture issuer/key/subject의 새 1시간 읽기 token2는 private /tmp에만 두었고 제품 자격·Secret을 회전하지 않았다.

제품 image523 / 실제 host557(payload705, source11·2) / 개발560을 구분한다. 이번 새 준비 기능의 host 영구 설치나 실제 first whole/Owned/GPU 수용은 없다. operator-side 작성기의 추가만을 이유로 이미 완료한 host 공급·source CAS를 반복하지 않는다. 원래 native 기동 시에는 설치·caller·권한·source·scope의 현재성 및 새 artifact와 기존 실행 경로의 호환성을 확인한다.

## 최종 시험·보존

관련25파일 **1,152 수집/실행/통과**(800+352), 신규53·fail/error/skip0·경고4·합산720.64초다. 같은 최종 source·고유 case·collection/JUnit exact를 대조했다. 전체569파일 **16,174 수집만/전수 실행0**이다. 순수 준비·실제 selector 후속 연결의 byte equality, 모든 원래 정적 guard·중앙 철회, 기동 입력 직접 사용 거절, 32 경합, 두 단계 새 CLI 프로세스·재시작 거절, private member file/symlink/strict JSON·FD custody 교체, file/parent fsync 실패·원본 보존과 기존 first whole/Owned/release 회귀를 수행했다. 로컬 central/native 긍정 포트는 TEST이며 실제 allocation/fence나 GPU 수용으로 합산하지 않는다.

최초 새 시험42pass/2fail은 fixture의 shallow alias에 신원 필드를 pop한 시험 오류로 detached copy를 사용해 보정했다. 중간44pass는 최종 신규53에 중복 합산하지 않는다. 최초 sandbox 집중102pass/17error는 kernel identity fixture 거절이며 정상 실행 환경에서 새 fixture로 재실행했다. 두 번째 묶음 최초의 잘못된 시험명은 collection exit4/실행0이다. source 입력 driver의 증거 파일명 오류는 host 실행 전 거절했고, release FIRST에 존재하지 않는 session 참조 실패는 원래 log/terminal로 보존했다. 새 label에서 release session을 만들어 넣지 않고 기존 입력만 읽었다. 이들 실패/중간 결과는 최종 성공에 합산하지 않았으며 guard를 완화하지 않았다.

source1519 중 제품4 변경/신규test1·기존 다른1514/native70, SQL001..062/uv.lock63, 원본11/frozen45/서명 이력, 직전28증거/private4141을 보존 검증했다. 새 /tmp fixture만 사용했고 자체 PostgreSQL 잔존0이다. 실제 cluster·host 변경과 native 효과는 없다. 최종 정적/문서/비밀 검토 결과 및 private 원본 SHA는 연결된 최종 증거에 기록한다.

## 미완료 조건·다음 필수 작업

예약 전 오류 검증 경로를 완료했지만 실제 첫 실행용 완전 template·한 retained original manager/primary/kubelet과 SELF lifetime, 실제 group/Pod selector 연결·first whole/Owned·조건부 원복·GPU 실행은 아직 미완료다. 이 읽기 증거나 로컬 TEST를 해당 수용으로 대체하지 않는다.

다음 P1-O3은 같은 Ready scope3/placement2/설치557/source11·2에서 원래 parent와 실제 승인 입력을 고정한 뒤, 이번 예약 전 검사→공식 actual member→기존 first whole/Owned 경로를 연결한다. 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산·다중 노드를 수용한다. 그 뒤 같은 설치 P2 사용자/복구→P3 운영/runbook·RC·최종 전수다. scope 만료 연장·Unknown/Credit/slot 임의 해제·새 프로젝트 우회·동일 승인 재질의·선택 기능 확대는 하지 않는다. 첫 팀 사용 배포판은 미완료다.
