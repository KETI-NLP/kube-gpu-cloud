# 원래 부모 종료 후 GPU 제어 root hook 정리의 공식 CLI 연결

2026-11-03 KST · 기반 `a5f06151` · v0.829 후속 / schema066 · P1-O3/R2.
[직전 실제 준비](current-native-handoff.md) ·
[이번 검증](../evidence/original-root-recovery-cli-2026-11-03.json).

## 구현한 필수 연결

기존 `restore_root_detach`/`OriginalGPURootDetach`는 원래 부모의 Known 종료 후
원래 pinned root를 정리할 수 있지만, 공식 Owned CLI에는 연결되지 않았다.
별도 Python 조작 대신 기존 실행 모듈에서 다음 명령을 제공한다.
여기서 root 정리는 **GPU 접근 제어용 원래 cgroup BPF link의 연결 해제**다.
파일시스템 삭제, GPU reset, 드라이버 교체나 root 계정 변경이 아니다.

```sh
python -m gpu_platform_agent.runtime_gpu_host_runtime --detach-owned-root /PRIVATE/original-owned-recovery.json
```

승인된 실행 노드의 원래 host view와 설치 Python에서 실행하는 운영자 명령이다.
개발 호스트를 실행 노드로 간주하거나 클러스터 일반 사용자에게 root 권한을 주지 않는다.

이는 GPU 사용량 정산·물리 반환·과거 Unknown 강제 해제 명령이 아니다. 새 installer,
controller, source, journal, 권한 제공자나 회계기를 만들지 않는다. 기존 root recovery
factory와 모든 원래 member lock·현재 CENTRAL Owned·actor/PID1/boot·kernel/link 검사를
그대로 사용한다. allocation/fence/반환 원문과 중앙 usage/release·원장·Credit은 변경하지 않는다.

입력은 기존 `gpu-platform-original-host-owned-command/v1`의 `startup`, `actor`,
`expected_snapshot_sha256`, `permissions`와 `profile` 다섯 필드뿐이다. 원래 설치의
내구 복구 선언을 사용하며 새로운 pin·PID·GPU 신원을 발견하거나 생성하지 않는다.
현재 운영자 token/CA는 원래 signed bootstrap에 결속된 동일 목적지만 허용한다.
토큰 내용은 출력하지 않는다. CLI에 CRI 호출/새 실행/keeper 교체 옵션을 섞을 수 없다.

`actor="current-self"`는 이 명령에 한해 현재 별도 정리 프로세스의 정확한 SELF를
검사한다. 원래 creator나 root를 채택하는 뜻이 아니다. 기존 `GPUHostRecoveryPlan`의
root/boot/namespace/원래 parent 밖 위치와 pidfd·현재 중앙 권한 검사를 유지한다.
다른 Owned 명령의 기존 orphan-only SELF 조건은 유지했다.

## 원래 이력에 따른 동작

| 원래 내구 상태 | 공식 명령의 동작 |
| --- | --- |
| 부모 Known `done`, 닫힌 member 목록, 원래 signed pin/link, root 요청 없음 | 기존 factory로 정확한 detach 1회·기존 S1 Intent/Result |
| root Intent 존재·Result 없음 | 운영자 token/새 writer/BPF reopen 전에 거절·Unknown/원문 보존 |
| root Known Result | 현재 승인 또는 원래 승인 바로 뒤의 정확한 Intent/Result 두 기록만 인정·현재 Owned 재검사·이력만 반환·writer/BPF 호출0 |
| 부모/목록/pin/원래 신원 부재 또는 승인 snapshot 불일치 | 거절·발견/초기화/소급 증명 없음 |

Known 재실행은 `historical_metadata_only=true`, `native_invoked=false`다.
과거 관측된 detach 이력이지 현재 GPU 반환/fence 보증이 아니다. 결과의 allocation/
물리 반환/정산 권위는 항상 false다. 재실행에도 현재 권한 철회는 거절한다.
요약의 `root_detached`도 이 원래 link의 Known 정리 이력을 뜻하며 호스트에 다른 root
hook이 없다는 현재성 판정으로 사용하지 않는다.
성공 출력의 새 `snapshot_sha256`를 원래 내구 이력과 대조해 다음 검토에 사용한다.
출력만 유실됐다면 동일 입력으로 재실행할 수 있다. 이때 마지막 두 사건의 phase·plan·
operator·prerequisites·response와 연속 hash를 확인하고, 그 두 사건만 제거한 직전
snapshot이 원래 승인 hash와 정확히 같아야 한다. 더 이른 조상이나 다른 상태를 승인으로
자동 채택하지 않는다. Unknown이나 다른 후행 이력은 이 예외로 통과하지 않는다.

먼저 기존 S1을 읽기 전용으로 검증한다. 실제 unstarted root 정리만 동일 파일을
`existing_only`/SQLite `mode=rw`로 열고 inode/header/snapshot을 다시 검사한다.
읽기→writer open 사이 파일이 사라지거나 교체돼도 새 DB 생성/초기화/migrate를 하지 않는다.
효과는 기존 factory의 전체 원래 member lock과 S1 CAS 아래 수행한다. 느린 권한 조회
전후 입력/자격/SELF를 검사하고, 결과 유실을 새 syscall이나 부재 판정으로 해결하지 않는다.

## 시험과 검증 수준

최종 관련12전체파일 **235수집/235실행/235통과**, 신규20개(새 CLI19/동시 호출1)다.
별도 collect235/실행0과 JUnit의 모든 ID를 대조했다. 6개 로컬 worker에서 파일별 독립
프로세스로 실행했으며 전체 파일 범위와 개별 사례는 줄이지 않았다. 실패/오류/skip/중복/
잔여 임시 PostgreSQL pidfile0, 각 실행의 기존 deprecation 경고2다. 최종 소스·시험12파일과
후보941파일 SHA가 고정됐고 Ruff5/format5·mypy3(`--follow-imports=skip`)도 통과했다.
현재 프로젝트 전수 수집/실행은0이다.

원래 S1/서명/SQLite/파일·lock과 API 인증/UoW/새 /tmp PostgreSQL은 실제 로컬 구현을
사용했다. PID1/cgroup/BPF/native/권한 HTTP의 양성은 TEST port이며 클러스터 GPU·물리
반환 수용이 아니다. 기존 API38개는 기한 경과/사용자 철회 후 Owned 정리와 새 시작 거절,
현재 운영자 철회·project scope·OIDC/clock 검사를 확인한다. 기존 root/parent/실패 설치/
정산 intake/Unknown 보호 전체 파일도 함께 검증했다.

보정 전 선택7/확장16/API38·경합1씩과, 검토 보정을 위해 정상 SIGINT한 기존177수집 중
완결116통과/이름 없는 interrupt1은 별도 보존했다. helper의117은 완결 통과 수가 아니다.
멱등성 보정 뒤 선택3통과도 최종19개의 부분집합이므로 더하지 않았다. 단순 관찰 timeout으로
시험을 재시작하지 않았으며 수정 필요가 확인돼 중단한 원래 실행의 exit2/fixture 정리도 기록했다.

agent wheel436파일을 offline 고정 도구161개로 빌드·내용 대조했다. repository product
source bridge 없이 wheel에서 세 모듈 import·help를 검증했고 실제 `-m` entry의 help0/
없는 입력 거절1·파일 생성0도 확인했다. 이는 전체 새 capsule/image의 실제 설치 수용이 아니다.
private audit160참조·직전200참조·SQL001..066/uv.lock·원본11 hash·동결45·보존35DB 비기동과
원문92를 확인했다. fresh 공식 GET4는 Unknown6/보류180/청구0/exposure blocked·quota6개
cap2/reserved2·기존 실제 node/boot/helper/API·gateway/가드 유지였다. 업무 DB/host/GPU/RBAC 변경0이다.

## 실제 배포와 남은 조건

이번 새 CLI는 로컬 구현과 offline agent wheel 검증 범위다. 실제 클러스터에 새 코드를
설치하거나 root 정리 명령을 실행하지 않았다. 기존 설치940/source7/중앙 image는 유지한다.
새 개발 후보는941파일(신규1/기존 변경2/불변938/제거0), agent wheel은436파일이다.
전체 새 capsule/image 설치 완료로 표시하지 않는다.

현재 실제 R2의 원래 S1/parent/root 반환 이력이 없는 부분에는 이 명령을 적용할 수 없다.
원래 자료가 없다는 사실을 `NeverAllocated`·GPU 사용0·반환으로 승격하지 않는다.
독립 native/물리 제어 인계, 원래 부모 종료의 공식 운영 연결과 적격 실제 수용은 여전히
필수다. 과거 Unknown을 해제한 것으로 보고하지 않으며 quota/Credit 우회도 없다.

다음 P1-O3/R2는 원래 creator 종료→부모 종료→root 정리의 남은 공식 운영 연결과,
현재 실제 기록에 적용 가능한 독립 물리 제어를 검증하는 것이다. 이미 수용한 단독
author/packet/CPU 준비를 반복 gate로 만들지 않는다. 원래 기록이 있는 적격 복구 경로는
이번 명령을 사용하고, 누락 이력은 그대로 보존한다. 이어 현재 사용자 binding/정상
quota·예산의 실제 GPU/LWS·관측·기존 중앙 비영 정산/다중노드→동일P2 사용자 여정→
P3 운영/장애/복구/RC·최종 전수를 진행한다. 첫 배포판은 미완료다.
