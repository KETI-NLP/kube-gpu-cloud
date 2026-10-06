# v0.362 — 원래 kernel view와 기존 설치기 연결

2026-10-06 KST, 기준 `b8f03c6`, DB schema062.
[검증](../evidence/runtime-sandbox-kernel-capture-v0362-2026-10-06.json).

## 완료한 로컬 구현

기존 `OriginalSandboxInstaller`에 `capture_original(view, *, library, library_sha256, binary,
binary_sha256, root, root_pin)`을 추가했다. 원래 cgroup view 준비 뒤 PID1/controller typed kernel 신원을
읽어 기존 `PrivateManagerPolicy`와 같은 installer를 만든다. 호출자가 두 신원을 따로 조립할 필요를
줄이지만 기존 constructor·dataclass fields·identity·resolve와 signed descriptor는 변경하지 않는다.
service는 이미 이 installer를 받으므로 별도 source owner·새 lifecycle service·positive current
provider·key/journal/회계기를 만들지 않는다. 자동 진입·기동·권한 승격이나 기본 허용값도 없다.

진입한 exact `OriginalCgroupView`의 same PID/TID·독립 boot/ELF SHA·held namespace FD/current를
**kernel identity 읽기 전에** 확인한다. 실제 `ShimIdentity.inspect_kernel(1)`의 boot/manager ELF를
그 승인값과 대조하고 같은 original view에서 caller 신원을 읽는다. 기존 policy/installer의 원래 PID1
parent/Root·controller Root·PID/user namespace 조건을 그대로 사용한다. 두 kernel 신원을 다시 읽고
view/policy/current를 재검사한 뒤 반환한다. drift를 새 승인/신원으로 채택하지 않는다. 입력/신원 거절은
`InstalledSandboxCurrentRejected`로 감추며 private path/hash/자격을 예외에 내보내지 않는다.

binary/library/root/root_pin은 독립 설치 입력이다. 이번 함수는 기존 policy shape를 검사할 뿐 ELF 로드,
root 생성/실제 mount·native effect·source 승인·OS unit 요청을 하지 않는다. 원래 runtime binding과
기존 `InstalledSandboxCurrent`/creator lease/current·same source/중앙 AND·signed first/restore 검사는
계속 필요하다. Root나 kernel metadata만으로 CPU/GPU/allocation/fence 권한을 만들지 않는다.

## 운영 수명 계약

운영자는 명시적으로 원래 view를 준비한 **뒤** installer/controller·creator handle/service를 만들고
같은 view를 유지한 채 기존 service를 운영한다. service/member 및 모든 worker가 종료된 **뒤** view를
복원한다. 이 함수는 view의 소유권을 넘겨받거나 service 수명을 자동으로 관리하지 않는다.
worker/foreign thread에서 이 capture 함수를 다시 호출하지 않는다. 반환 installer는 기존 service
factory의 `current_reader`에 넣고 preparation/creation lease/central remote/clock/key/root policy는
기존 설치 입력을 그대로 사용한다. 예를 들면 순서는 다음과 같다.

```text
독립 승인된 OriginalCgroupViewPolicy
  -> 운영자가 OriginalCgroupView 진입
  -> OriginalSandboxInstaller.capture_original
  -> 같은 view의 원래 creator/daemon handle + 기존 factory/OriginalSandboxService
  -> 기존 source/current/lease/first/restore/native/OS 경로
  -> service와 모든 worker/원래 handle 종료
  -> 원래 invoking-thread view 복원
```

view 진입을 실패했는데 새 namespace/신원/key/journal로 채택하거나 기존 signed identity를 재작성하지
않는다. legacy constructor는 기존 fixture·signed restore와 함께 보존한다. 실제 manager 전체 손실은
이미 존재하는 signed custody 복구 절차의 대상이지 이 capture 함수를 다시 호출해 재기원하는 작업이 아니다.

## 검증·현재 실제 상태와 미완료

신규16은 명시적 TEST kernel/Root/view double와 disposable FD를 사용한다. closed/unentered/wrong
type/foreign thread는 신원 읽기 이전 거절, boot/ELF/Root/PID namespace/원래 manager parent·전후 두
incarnation drift·잘못된 독립 입력은 기존 installer로 채택하지 않음을 검사한다. 이는 actual setns나
실제 kernel authority 시험이 아니다. 관련 original terminal/JUnit·최종 source/static/offline 설치는
검증 JSON에 기록한다. 전체 수집과 실제 실행, 이전 v361 증거를 구분한다.

준비 과정에서 새 TEST 이름이 기존 kernel-custody14 파일과 겹친 것을 전체 수집 차이로 발견했다.
pytest/빌드 시작 전에 기존 파일을 HEAD bytes 그대로 복원하고 새 별도 `test_runtime_original_installer_capture.py`
파일에16case를 둔 뒤 다시 freeze/수집했다. 기존14case는 삭제/축소하지 않았고 이번 관련 시험의 실행
합계에도 넣지 않는다. 최초 잘못된 수집 원문은 private `/tmp/gp362.3a1dCfe1`에 보존하며 성공 근거 제외다.

이번 actual 작업은 Kubernetes metadata 읽기뿐이다. 같은 subject/cluster/ns/node UID·boot·Ready·
제품 API/worker3/OIDC·정리된3Pod/차단된 이름 부재를 재확인했다. 제품 image350/node 설치9b8e9c8은
그대로이고 새 node package 설치·namespace entry·daemon 기동·source/OS/native/GPU 효과는 없다.
v361의 hostPID+AppArmor Unconfined+SYS_CHROOT/SYS_PTRACE/SYS_ADMIN+hostPath 조합은 아직 명시적
승인 대기이며 auto-review create 거절을 helper RW/setns나 sandbox로 우회하지 않는다. 이미 승인한
같은 범위를 재질문하지 않는다. 현재 node/readiness나 소스 통과가 그 권한 승인을 대신하지 않는다.

보존35DB 기동/migrate0·새 /tmp PostgreSQL0·SQL/lock63·원본11·동결45·native59/history를 보존한다.
node 설치/빈 staging3·원본 capsule/원문 및 recoverable `/tmp/gp359.WHgUsZT7/preserved-uv-cache`는
삭제하지 않는다. ordinary RKE2/CNI/unit/RBAC/Secret/DB/GPU 설정·Unknown/Credit/slot 변경0이다.

다음 필수 **P1-O3**은 허용된 실제 original-view 진입/복원·전용 daemon 기동과 이번 capture 연결 →
같은 중앙 LWS member·concrete source/sole creator/CNI/original native/OS/기존 signed first/restore·
full CPU/absolute deadline/단절/manager 복원/철회/경쟁/부하다. 이어 실제 GPU allocation/fence/Open·
같은 LWS 비영 중앙 정산/멀티노드·진척/ETA/중지/drain → 동일 offline P2 공식 여정 → P3 실제 복구/
RPO/RTO·고정 전체 RC다. 첫 팀 배포판은 미완료다.
