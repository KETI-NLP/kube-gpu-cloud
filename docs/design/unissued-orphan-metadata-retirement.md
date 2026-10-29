# 미할당 orphan 사본의 독립 회수와 보관자 마무리

기준 `f7631cef7a2ff86944a618cc95ed4c0f78688c8d` / v0.829 후속 / schema064. [검증](../evidence/unissued-orphan-metadata-retirement-2026-10-29.json). 기존 공식 Owned 정리에 **미할당 원래 실행만** 대상으로 하는 명시적 metadata retirement를 연결했다. 실제 Root/GPU/host 복구 수용이나 첫 배포판 완료는 아니다.

## 계약과 기존 경로

기존 private recovery 선언의 `orphan_keeper`에 `"retire_metadata": true`만 추가한다. 나머지 `receipt_file`, 승인된 `expected_record_sha256`, startup, snapshot CAS, permissions와 명시적 `actor: "current-self"`는 [기존 절차](orphan-owned-control.md)를 따른다. 생략하면 기존처럼 사본을 보존한다. false/숫자/문자열은 지원하지 않는다. 새 CLI, 권한 제공자, source, native journal, 회계기나 SQL은 없다.

```bash
python -m gpu_platform_agent.runtime_gpu_host_runtime --cleanup-owned /absolute/private-recovery.json
```

실제 실행은 현재 승인된 Root/native 환경과 동일한 고정 cohort에서만 한다. 새 명령을 이해하지 못하는 옛 live keeper를 교체하거나 그 사본을 새 프로세스로 채택하지 않는다. 이번 개발 payload는 미공급이다.

기존 원래 S1/참조·전체 inventory cutoff CAS·writer flock·Root SELF·전체 GPU/CPU Owned lease·현재 중앙/native 권한·단계별 정리를 그대로 사용한다. GPU/CPU 원래 graph가 모두 있어야 한다. 같은 원래 member의 native head, 전체 GPU/CPU cleanup receipt 해시, 정리 후 S1 snapshot을 고정하고 요청 전후 권한과 이력을 재검사한다. CPU/GPU 일부 graph만 있으면 기존 앱 정리만 가능하고 사본은 회수하지 않는다.

회수 조건은 원래 `deadline_kernel`과 보존 record의 동일성, 모든 앱 정리의 확정, `gpu_allocation_attempt/open` 없음, `device-allow` 이력 없음이다. 할당 시도·Unknown·불확실 close는 성공한 kill/delete나 timeout으로 해제하지 않는다. 이미 할당된 사본의 독립 claim-backed retirement는 이번 범위가 아니며 보존한다.

## 보관자·내구 저장·명시 재요청

새 권한은 보관자에게 주지 않는다. 기존 Root 운영자/동일 UID private socket 신뢰 경계를 사용하고, 보관자는 자기 capability 하향을 유지한다. 중앙 자격·native private key·FD를 전송하지 않는다. 보관자도 원래 public bootstrap/서명 SQLite prefix를 읽기 전용으로 검증하고, **원래 owner/anchor pidfd의 양성 종료와 원래 cgroup의 양성 Empty/Retired**를 확인한다. Raw reader의 별도 execution 결속 검사는 유지한다. 읽기용 공개 prefix 경로를 Raw/source 권한으로 쓰지 않는다.

자기 사본 close는 단회다. 불확실 close는 다시 실행하지 않는다. 확정 close 뒤 `.sock.retired.json`을 O_EXCL/0600으로 저장하고 파일·디렉터리를 fsync한 뒤 ACK와 helper 정상 종료로 이어간다. 이는 기존 상태에서 파생된 비권위 metadata cache이지 새 정리/정산 이력이 아니다. 원래 S1/native/source 원문·영수증·socket leaf를 덮어쓰거나 삭제하지 않는다.

ACK 유실은 자동 재송신하지 않는다. 새 운영자의 명시 재요청은 기존 정리 journal/현재 권한을 다시 확인한다. 완전한 파일 뒤 directory fsync가 실패한 경우도 파일 존재만으로 완료하지 않는다. 같은 파일/디렉터리를 재동기화하고, 원래 helper가 살아 있으면 같은 peer/pidfd에 캐시된 결과의 마무리만 요청한다. 사본 close·native 효과는 반복하지 않는다. helper 연결 거절 시 이미 검증·동기화한 metadata만 반환할 수 있으며 **helper 종료 관측은 false**다. 양성 `helper_exit_observed=true`는 같은 peer pidfd의 종료를 실제 본 경우에만 표시한다.

누락/변조된 cache, 원래 경로/boot 변경, head/CAS 변경, 권한 철회는 거절한다. cache를 새 FD/Root 권위로 복원하지 않는다. 모든 결과의 execution/physical release/fence·deadline 권위/accounting/settlement/native-invoked 표시는 false다. API404·Pod 종료·관측 누락·cgroup unlink는 GPU 물리 반환·재실행 차단·Credit/slot 해제 증거가 아니다.

## 발견한 결함과 시험 수준

실제 자기 user service의 원래 cgroup이 unlink된 뒤 `RetainedNativeHandles.close()`가 실패하는 결함을 재현했다. 기존 pin이 정상 변경되는 nlink/size/mtime/ctime까지 비교하던 원인이다. pidfd의 기존 pin은 유지하고 cgroup은 원래 FD 번호·cgroup2·device/inode·Root UID/GID/mode로 고정했다. Root 소유권 조건은 낮추지 않았다.

개발 호스트의 이미 위임된 user cgroup에서 자기 CPU pidfd 종료·cgroup unlink·사본 close·일회성 unit 회수를 확인했다. **실제 UID1000 소유권만 TEST Root 투영**했으므로 실제 Root 수용이 아니다. 프로토콜 시험은 실제 CPU/SCM/owner SIGKILL/ACK/별도 metadata reader와 TEST Root/native kernel 결속·cgroup Empty를 구분한다. 실제 cluster/GPU/driver/BPF/DB/PVC 변경은 없다.

관련17파일의 **고유485수집/485실행/485통과(신규50)**·검증491실행/통과 중 reader6중복 제외·수용 실패/오류/skip0·반복 포함 경고21·JUnit 합3029.342초·새/tmp PG 종료/pidfile0이다. 전체32,200은 collect-only·전체 실행0이다. 각4471/4473 SHA는 실행 전후 같다. 마지막 내구 보정 후 신규2파일49개를 모두 재시험했다. 최종 검토에서 public Raw reader의 None 입력을 경로 IO 전에 거절하도록 명시하고 reader7개를 추가 재시험했다(6중복). 이외 custody AST와 나머지 기존 경로를 대조했고 keeper 타입 주석도 AST 동일하다. **단일 동일 전체 소스 cohort로 표시하지 않는다.** 기존 TEST/SQL64/uv.lock/원본11/동결45와 중앙 회계 파일은 보존했다.

초기37은26통과/11실패였다. tuple/list 영수증 동등성 결함을 canonical bytes로 보정했다. 기존 공용 TEST producer가 이미 app device-allow를 발행하던10실패는 처음부터 해당 이벤트를 발행하지 않는 별도 signed fixture로 분리했다. 이력 삭제/제품 조건 완화는 없다. 예비·보정 전·핵심 시험90실행은 최종485에 가산0이다. 개발 package **914 / 87d4182c04c9b0557077abfab82459c1458d9011cf98b8afcbd0bd2a0d75a608**·기존 agent4+신규1·script0·미공급이다. 비공개 근거는 backup의 `.local/regression-evidence/orphan-retirement/` 0700에 보존한다.

## 후속 공급·설치 코드 검증

[914/87d4 offline 공급](orphan-recovery-offline-cohort.md)에서 이 구현을 새 wheel/양 V6로 고정하고, 설치된 제품의 keeper43/retirement43/reader7 전체93개를 실제 실행·통과했다. 위 미공급 설명은 구현 당시 이력이다. 실제 Root/GPU/host 복구·할당 사본 회수·정산 수용은 여전히 미완료다.

## 후속 완료 claim metadata 분기

[정산 완료 사본 정리](settled-orphan-metadata-retirement.md)에서 기존 intent/result가 모두 완료된 경우만 fresh 중앙 읽기와 같은 단회 내구 엔진에 연결했다. 관련12파일339수집/실행/통과·신규40·915/8863a200 미공급이다. 위의 미할당 조건과 과거 시험 기록은 유지한다. 진행 중/불확실 claim·실제 Root/GPU 수용은 여전히 미완료이며 이를 timeout/metadata로 해제하지 않는다.

## 다음 필수 개발·시험

실제 Root CLI/진행 중 IO·컨테이너/host 복구와 이미 할당된 원래 사본의 기존 claim/CAS 연결, 적격 실제 allocation/end/fence를 수용한다. 이어 같은 실행 P1 source/S1/Raw/archive/headACK/current·기존 비영 GPU/LWS/지원 다중노드 정산 → 동일 설치 P2 사용자 여정 → P3 고정 장애/backup/recovery/RC·최종 전체 회귀다. 완료한 미할당 회수·앱 정리/SELF·설치·Rancher 이동을 반복하거나 선택 기능으로 종료 조건을 늘리지 않는다. 첫 배포판은 미완료다.
