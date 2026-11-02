# 원래 부모 종료와 root hook 정리의 공식 명령 인계

2026-11-03 KST · 기반 `540295af` · v0.829 후속 / schema066 · P1-O3/R2.
[직전 root CLI](original-root-recovery-cli.md) · [검증](../evidence/original-parent-control-cli-2026-11-03.json).

## 구현 범위

기존 `OriginalGPUParentStop`·`restore_installation_parent`를 공식 Owned 명령에
연결한다. 새 systemd controller, 상태 권위, journal, allocator나 회계기를 만들지 않는다.
같은 원래 설치의 내구 복구 선언과 현재 운영자 자격을 사용한다.

```sh
python -m gpu_platform_agent.runtime_gpu_host_stop --stop-creator /PRIVATE/original-startup.json
python -m gpu_platform_agent.runtime_gpu_host_runtime --cleanup-owned /PRIVATE/original-owned-recovery.json
python -m gpu_platform_agent.runtime_gpu_host_runtime --stop-owned-parent /PRIVATE/original-owned-recovery.json
python -m gpu_platform_agent.runtime_gpu_host_runtime --detach-owned-root /PRIVATE/original-owned-recovery.json
```

실행 노드의 승인된 원래 host view/설치 Python에서 운영한다. 개발 호스트를 실행
노드로 간주하지 않는다. 첫 명령은 이미 존재하는 creator 종료 명령이다. 그 Known
`done`과 닫힌 원래 member 목록을 확인한 시점의 승인 snapshot을 Owned 선언에 쓴다.
`--cleanup-owned`는 기존 각 app journal을 정리하며 완료 여부를 반드시 확인한다.
부모와 root 명령은 추가 app 정리를 대신하거나 누락된 이력을 만들어 주지 않는다.

Owned 선언은 기존 v1의 다섯 필드 `profile/startup/actor/expected_snapshot_sha256/
permissions` 그대로다. `actor="current-self"`는 이 두 control 명령의 현재 별도 정리
프로세스에만 허용한다. 원래 creator 채택, 일반 사용자 root 권한이나 새로운 실행 허가가
아니다. 기존 다른 Owned 명령의 SELF 제한은 그대로다. CRI·keeper 옵션 혼합은 거절한다.

정상 Ready 설치는 기존 모든 native current 검사를 사용하는 graph로 종료한다.
초기 설치 실패는 원래 Known pin/link와 빈 원래 app 이력을 요구하는 기존 control-only
factory를 사용한다. 양쪽을 호출 실패 시 fallback으로 바꾸지 않으며, 원래 signed root의
Ready 기록으로 경로를 선택하고 실제 factory가 원래 경계와 모든 lock을 재검증한다.

## CPU sandbox를 건너뛰지 않는 부모 종료

원래 S1에 sandbox가 있으면 해당 signed reference·동일 workload/Pod·다른 CID와
현재 CENTRAL Owned를 확인한다. 기존 GPU borrower→root→CPU 순서로 CPU의 원래
writer lock까지 유지한다. 원래 CPU journal의 모든 필요한 app/deadline 정리가 Known
성공이어야 하며 미완료/Unknown이 있으면 부모 종료를 보내지 않는다.

이 lock 아래 head/전체 state·bootstrap·directory/lock pin은 종료 전후 동일해야 한다.
GPU 권한 조회의 기존 checked clock에도 CPU 검사를 결합해 느린 GPU/PID1 조회 전후와
Intent 이후/효과 이후 현재 권한 철회를 거절한다. CPU 조회 자체는 기본 custody clock을
사용해 재귀 검사를 만들지 않는다. 이는 부모 종료 전제의 현재성 검사일 뿐 CPU native
실행 권한을 제공하거나 이미 사라진 부모를 재생성하지 않는다. CPU journal에는 새 사건을
쓰지 않는다.

## 동일 입력의 명시적 단계 인계

부모 종료 후 출력 해시를 사람이 고쳐 쓰지 않아도, 같은 선언으로 root 명령을 호출할
수 있다. 이는 임의 최신 snapshot 자동 승인이 아니다. 원래 승인 hash 이후 인정하는
변화는 다음의 정확하고 연속된 terminal suffix뿐이다.

| 명령/상태 | 허용하는 승인 뒤 suffix |
| --- | --- |
| 처음 부모 종료 | 없음·승인 snapshot 정확 일치 |
| Known 부모 결과 재실행 | 부모 Intent→Job→Result 3개 |
| 처음 root 정리 | 부모 3개, 또는 명시적으로 승인한 현재 snapshot |
| Known root 결과 재실행 | root Intent→Result 2개, 또는 부모3+root2 |

각 사건의 phase·plan·operator·prerequisites·Job/response와 hash 연결·최종 head를
대조한다. 해당 operation만 snapshot에서 제거한 전체 직전 상태의 hash가 원래 승인과
정확히 같아야 한다. creator 종료·inventory 변경·다른 후행 사건·임의 더 이른 조상은
포함하지 않는다. root는 부모의 Known `done`만 허용한다. 실패한 terminal 부모 결과는
이력으로 재실행할 수 있지만 exit2이고 root 정리 허가는 되지 않는다.

Intent 또는 Job까지만 남은 Unknown은 token/writer/manager/BPF 재개방 전에 거절한다.
이미 durable Result를 쓴 뒤 응답·출력만 잃었다면 현재 Owned를 재검사하고 이력만
반환한다. Known 부모 재실행은 writer/manager/BPF 효과0이다. 부모 정리 뒤 root까지
끝난 입력으로 부모를 다시 조작하지 않는다.

원래 S1을 먼저 읽기 전용으로 검증한다. 효과가 시작되지 않은 정리만 동일 원래 파일을
`existing_only`/`mode=rw`로 열어 pin/header/snapshot을 대조하며 대체 DB를 만들거나
초기화/migrate하지 않는다. 기존 부모 Intent/Job/Result·원래 PID1 JobRemoved·현재
SELF/boot/namespace·원래 member lock과 CAS가 모든 실제 효과를 소유한다.

## 실제 시험과 공급 수준

제품5모듈(신규2)·신규 TEST2파일(22개)·기존 root 음성 시험 강화를 묶었다.
최종 관련15전체파일 **280수집/280실행/280통과**다. 별도collect280/실행0과 JUnit의
모든 ID를 대조했고 실패/오류/skip/중복/잔여 임시 PG pidfile0이다. 파일별 독립 로컬
프로세스·최대6 worker이며 사례를 줄이지 않았다. 원래 S1/서명/SQLite/파일/lock과
API38개의 인증/UoW/새 /tmp PostgreSQL은 실제 로컬 구현이다. PID1/cgroup/BPF/native/
HTTP 양성은 TEST port이지 실제 GPU 권위가 아니다. 기존 deprecation 경고는 실행당2다.
전체 프로젝트 전수 수집/실행은0이다. Ruff check/format8·mypy5(`--follow-imports=skip`)와
최종 시험15/제품943파일 SHA를 확인했다.

초기 fixture의 미정리 app/누락 pin, Unknown을 조회 연산 또는 cleanup 뒤 새 create로
기록한 오류, 직접 helper의 flock 거절 예외 형식은 제품 조건을 완화하지 않고 고쳤다.
해당 파일 전체를 다시 실행했다. 부모16 중15/CPU6 중5의 보정 전 통과, 선택 시험,
강화 전 root19와 직전235는 최종280에 더하지 않았다. root 음성은 허용된 부모 인계가
아닌 creator 종료 이전의 실제 조상으로 강화했고, token 접근이 TEST assertion으로
실패한 것을 정상 거절로 착각하지 않도록 별도 접근 횟수도 확인한다. 제품 소스는 최종
회귀 동안 고정됐으며 관찰 timeout으로 실행을 재시작하지 않았다.

고정 도구161개의 offline agent wheel438파일을 빌드했다. repository product source
bridge 없이 wheel의 다섯 모듈 import와 실제 `-m` help exit0/없는 부모 입력 거절 exit1·
파일 생성0을 검증했다. 후보943은 실제940 대비 신규3/기존 변경2/불변938/제거0이다.
이는 새 전체 capsule/image 설치가 아니다. 실제 두 노드/중앙940·source7은 그대로이며
새 CLI 배포/실행0이다. fresh 공식 GET4·원문92·현재 node/boot/helper/API/가드/gateway·
Unknown revision6/보류180/청구0/exposure blocked·quota6개 cap2/reserved2를 대조했다.
host/GPU/RBAC/업무 DB 변경0·SQL001..066/uv.lock/원본11/동결45/보존35DB 비기동과
private audit175/직전160 참조를 확인했다.

## 완료 판정 경계와 다음

`parent_stopped`는 해당 원래 systemd Job의 Known `done` 이력이며 물리 GPU 반환이
아니다. `root_detached`도 해당 원래 GPU 접근 제어 link의 정리 이력이다. Pod/API 부재,
관측 누락이나 TEST 양성을 allocation/fence/반환으로 바꾸지 않는다. 기존 중앙
usage/release·원장·Credit 및 Unknown 예약은 변경하지 않는다.

현재 실제 R2에 원래 S1/parent/root 이력이 없는 부분은 이 명령으로 해결하지 못한다.
또한 GPU 초기 설치가 실패하고 CPU sandbox의 deadline/app 정리가 미완료인 공동
설치는 이 명령이 정상 거절한다. 기존 공동 `--cleanup-owned`가 정상 GPU Ready graph를
요구하므로, **초기 실패의 원래 Known pin·빈 GPU app 이력 아래 CPU 정리를 기존
handler로 수행하는 control-only 연결**은 다음 필수 구현이다. 이 부분을 CPU 미완료
조건을 생략하거나 부모 StopUnit을 먼저 보내는 방식으로 해결하지 않는다.
첫 배포판에는 적용 가능한 독립 물리 제어와 적격 실제 사용자 GPU/LWS·관측·기존 중앙
비영 정산/다중 노드 수용이 여전히 필요하다. 이번 명령·로컬 시험·wheel을 실제 설치나
GPU 수용으로 보고하지 않는다. 필요한 전체 보정 공급/실제 검증을 묶고 이미 끝난
CPU/author/packet 준비를 반복 gate로 만들지 않는다. 다음 초기 실패 공동 정리 연결과
실패/경쟁/재시작을 포함해 필요한 공급·실제 독립 제어를 수용한다. 이어 동일 설치의 P2 공식 사용자
여정→P3 운영·장애·복구/RC·고정 소스 전체 회귀를 완료한다.
