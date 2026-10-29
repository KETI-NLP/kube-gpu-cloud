# 부모 소실 후 공식 Owned 정리와 새 운영자 SELF

후속: [미할당 사본의 명시 회수·내구 저장/보관자 마무리](unissued-orphan-metadata-retirement.md)·[검증](../evidence/unissued-orphan-metadata-retirement-2026-10-29.json). 아래는 기본 사본 보존 경로와 이전 단계 기록이다. 기본 동작은 유지하고 명시 `retire_metadata: true`만 후속 조건을 추가한다. 실제 Root/GPU 수용은 아니다.

기준 `b4c63d9f8f051e8fb7f80157b99db5c70e2cd1ab` / v0.829 후속 / schema064. [검증](../evidence/orphan-owned-control-2026-10-29.json). 기존 공식 정리 명령을 원래 keeper와 결속하고, 옛 PID 선언을 고쳐 쓰지 않는 명시적 새 `current-self`를 연결했다. 이는 로컬 구현·시험이며 실제 Root/GPU/host 복구 수용은 아니다.

## 원래 보관과 새 정리자의 분리

원래 frame 전체가 사라지면 그 Root actor/FD 객체를 새 Python 프로세스에 채택할 수 없다. 반면 기존 `GPUHostRecoveryPlan`과 `--cleanup-owned`는 별도로 승인된 현재 정리자의 SELF와 원래 signed S1/native graph를 사용하도록 이미 설계돼 있다. 이번에는 이 기존 경로를 재사용한다. keeper를 native 실행자/권한 제공자로 바꾸거나 사본 FD를 내보내지 않는다.

기존 private recovery 선언에 다음 필드만 명시한다. 나머지 startup·expected snapshot·permissions는 같은 원래 설치와 현재 승인 범위의 입력이다.

```json
{
  "actor": "current-self",
  "orphan_keeper": {
    "receipt_file": "/absolute/original/planned-keeper.sock.json",
    "expected_record_sha256": "APPROVED_CANONICAL_ORIGINAL_RECORD_SHA256"
  }
}
```

이는 완전한 선언 파일이 아닌 추가/변경 필드 예시다. `current-self`는 **orphan 옵션이 있는 `--cleanup-owned`에만** 허용한다. 현재 프로세스의 실제 kernel identity를 읽고 기존 `_Custody.approve()`와 `GPUHostRecoveryPlan`의 Root/같은 boot·namespace/원래 parent 밖 조건을 검사한다. 선언 파일이나 원래 actor/S1을 수정하지 않는다. 일반 기동·inspect/check·CRI 서비스의 새 actor 우회 옵션으로 사용할 수 없으며 기존 명시 actor 형식도 유지한다.

## 효과 전후의 원래 결속

새 `OriginalOrphanOwnedGuard`는 **거절 전용**이다. 원래 private receipt를 기존 custody에 보존하고, 기존 keeper 조회기의 directory/socket/영수증 pin·SO_PEERCRED/SO_PEERPIDFD·엄격 metadata 계약을 사용한다. 원래 owner의 양성 pidfd 종료·pair retained=true/retired=false와 승인 record SHA256을 요구한다. 원래 owner가 살아 있거나 다른 pair/store/재생성 listener면 거절한다. API404·EOF·관측 누락·timeout으로 owner 종료나 GPU 반환을 추정하지 않는다.

이어 기존 `_originals()`가 검증한 signed S1의 정확한 GPU member 참조와 record를 결속한다. namespace scope/plan·target·anchor/server boot가 맞아야 하며, sender 경로나 새 목록으로 원래 대상을 대체하지 않는다. 이 결속은 native 권한의 증명이 아니다. 기존 bootstrap/native current·전체 closed inventory·원래 writer flock·현재 중앙 Owned mask/lease·단계별 native journal이 여전히 모든 효과를 결정한다.

이 typed guard를 기존 `_Custody.clock/current`에 한 번 결속하므로 각 기존 정리 단계의 검사에서도 같은 keeper/pair와 선언·receipt·자격 파일의 원래 pin/hash를 다시 확인한다. 느린 조회 도중 입력이 바뀌면 그 뒤에도 파일을 재검사한다. 임의 callback/current provider를 받거나 결속한 guard를 제거해 성공으로 바꾸지 않는다. 새 central grant·상태 권위·정리 journal·source·회계기는 없다. 기본 옵션 경로는 새 통합만 AST에서 제거하면 이전 코드와 정확히 동일하다.

## 공식 복구 순서와 멈춰야 할 조건

원래 frame이 제공한 planned receipt 경로를 사용하고, 기존 `runtime_native_fd_keeper --inspect-receipt`로 원래 metadata를 읽는다. planned 경로 자체나 metadata의 bool은 Ready/물리/fence 권한이 아니다. 승인할 record의 canonical SHA256과 원래 S1 snapshot을 recovery 선언에 고정한다. `current-self`를 사용하면 새 프로세스 PID를 임시 driver로 생성해 선언을 고칠 필요가 없다.

기존 공식 명령은 그대로다.

```bash
python -m gpu_platform_agent.runtime_gpu_host_runtime --cleanup-owned /absolute/private-recovery.json
```

실제 실행은 해당 설치에서 이미 승인된 Root/native 환경과 고정된 interpreter/cohort를 사용한다. 이 명령은 creator를 재생성하거나 원래 producer를 자동으로 죽이지 않는다. producer가 writer flock을 보유하면 정리를 거절한다. 필요한 creator 중지는 별도 기존 `runtime_gpu_host_stop --stop-creator ORIGINAL_PRIVATE_INSTALLATION`의 원래 unit/JobRemoved·불변 S1 경로를 사용한다. 이는 명령 순서 설명이지 현재 실행 승인/현재 unit 소유권의 대체 증거가 아니다. Unknown/유실된 JobRemoved를 부재로 완료 처리하거나 새 관측자로 재시도하지 않는다. 원래 writer가 정상 종료한 뒤에만 같은 공식 cleanup을 현재 권한으로 명시 재요청한다.

입력/권한/keeper 소실은 진행을 거절하고 기존에 확정된 단계는 원래 journal에 남는다. 출력이 유실돼도 자동 재송신하지 않는다. 운영자의 명시 재요청은 기존 멱등 journal을 재생하며 Unknown 효과를 재실행하지 않는다. 새 SELF도 기존 Role/tenant 보호·Credit/slot 경계를 바꾸지 않는다.

성공은 **기존 application cleanup 기록**에 한정한다. 원래 keeper/pair는 계속 보존하고 `native_metadata_retired=false`를 반환한다. GPU 계산/물리 backing 반환·재실행 fence·정산·parent 중지/root detach를 새로 승인하지 않는다. 보관자 수명/FD 회수·원래 kernel end/claim/CAS를 갖춘 독립 retirement·실제 in-flight IO·컨테이너/host 소실 복구는 남는다. 임의 SQL·timeout으로 Unknown·예약·Credit·호출 slot을 해제하지 않는다.

## 실제 검증 수준과 실패 기록

관련 **14전체파일 고유407수집/407실행/407통과(신규25)**·중복 없는25+145+237·수용 실패/오류/skip0·경고19·JUnit 합1824.851초다. 전체 **32,150수집은 collect-only·전체 실행0**이다. 각4466파일 SHA는 실행 전후 동일하다. 수용 chunk의 제품/나머지4465파일은 같고, 독립 EOF TEST helper 초기화 두 줄만 다르므로 하나의 동일 전체 소스 cohort라고 표시하지 않는다.

신규25와 기존 Owned145 통과 뒤 기존 독립 stop의 EOF6실패를 확인했다. 과거 TEST helper가 `object.__new__`로 manager를 만들며 새 `stop_lock/stop_requested/stop_policy`를 초기화하지 않아 제품 stop 검사에서 거절되고, 같은 frame의 fail-stop 보존 경로가 이를 유지한 것이었다. 실제 제품 생성자는 이미 초기화한다. private TEST shadow에서 두 줄만 보충하자 같은 EOF1이 통과했다. 실제 helper에 그 두 줄을 보충하고 **영향 범위237개 전체를 재시험해 전부 통과**했다. 제품 stop guard와 기존 TEST 함수 본문은 바꾸지 않았다. 첫237 실행의231통과/6실패는 수용407에 가산하지 않는다.

그 외 예비31실행은 기존 TEST Root/PID 투영13실패·새 TEST import 누락14 setup 오류/1통과·핵심3통과다. 제품 검사를 낮추지 않고 알려진 자기 CPU 프로세스만 실제 조회하도록 fixture를 분리했다. shadow1을 포함한 진단269실행은 최종407에 가산0이다. 별도 자격 검사 스크립트의 optional YAML 모듈 부재는 의존성을 추가하지 않고 kubectl config view 결과를 메모리에서만 파싱해 해결했다. `uv.lock`은 그대로다.

실제 자기 CPU/SCM·별도 keeper·부모 SIGKILL·32조회·원래 writer flock·출력 유실을 사용했다. 기존 실제 signed S1/native journal/CAS/permission wire·공식 `execute/run` 경로를 연결했으나 Root/PID1/native/BPF/GPU 효과 양성은 TEST projection이다. 실제 비권한 SELF는 거절된다. 다른 OS 프로세스의 실제 Root 정리 CLI/host/GPU 수용을 주장하지 않는다. 기존 로컬 TLS/API·새/tmp PG 회귀를 포함하며 teardown 뒤 pidfile0이다. 감사129참조·lint/format4·type2·diff/design·SQL64/uv.lock/원본11/동결45를 확인했다.

## 현재 환경·공급·다음 개발/시험

사용자가 제공한 원래 첨부 kubeconfig를 TLS 검증·정적 인증으로 읽어 인증 self-review와 기존 namespace/두 노드 UID·boot·Ready만 조회했다. 인증 정상·`workstation1`/`spark-6bd6` 모두 Ready이며 기존 namespace/node UID와 boot가 일치한다. 이는 GPU/driver·Root 실행 환경·mutation 권한·설치/서비스/정산 수용이 아니다. Secret/DB/GPU 접근·배포/RBAC/노드 변경0·자격 값 출력/저장/커밋0이다. 개발 호스트는 `san-Precision-5820-Tower`이며 실행 클러스터와 구분한다. 옛/tmp 원문/자격을 복구했다고 표시하지 않는다.

개발 payload **913 / 80090906d33f5322d7c734e4608750a64daad0d74cb6b26fbd0c921af55b582d**, agent 기존1+신규1·script 변경0·미공급이다. 실제 ARM b0b5/중앙317은 이전 이력이며 이번 조회로 그 이미지/설치 cohort를 재수용한 것이 아니다. 추가 host observer/capability/서비스 변경 없이 별도 현재 운영자의 기존 cleanup 경로와 보관자 읽기 전용 조회만 연결했다. 보존35DB 접근·추가 자료 삭제/이동0이다.

**다음 필수:** 원래 pair의 양성 kernel end·기존 claim/정리 CAS·현재 권한을 연결한 독립 metadata retirement와 keeper 수명 회수, 실제 Root CLI/IO·컨테이너/host 장애 수용 및 적격 allocation/end/fence를 진행한다. 이어 같은 실행 P1 source/S1/Raw/archive/headACK/current·기존 비영GPU/LWS/지원 다중노드 정산→동일 설치 P2 사용자 여정→P3 고정 장애/복구/RC·최종 전체 회귀다. 완료한 SELF/애플리케이션 정리 연결·동일 설치·Rancher 이동을 반복하지 않으며 첫 배포판 미완료다.
