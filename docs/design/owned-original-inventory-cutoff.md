# 원래 open GPU 목록의 독립 Owned 정리

기준 `3b0c263d` / v0.829 후속 / schema064. [검증](../evidence/owned-original-inventory-cutoff-2026-10-29.json). [부분 생성 실패 정리](partial-original-owned-cleanup.md)의 closed-only 제약을 기존 공식 CLI와 S1 cutoff로 보완했다. 새 guardian·owner/source·native 정리기·회계기·SQL은 없다.

## 원인과 범위

원래 생성자가 signed member 참조를 S1에 등록한 뒤 목록 닫기 전에 사라지면, 원래 서명·bootstrap·journal이 남아 있어도 독립 Owned CLI는 open inventory를 거절했다. 기존 cutoff는 살아 있는 원래 부모 객체의 `seal_original_inventory`에 연결돼 있었다. 새/tmp의 inspect/cleanup 두 실패로 이 공백을 재현했다. 이것이 과거 실제 pilot health 실패의 내부 원인이라고 단정하지 않는다. 당시 내부 예외는 미기록이며 [불필요 Ollama 중지](unneeded-work-and-stop-2026-10-28.md)는 별도 완료 이력이다. 이번 서비스 재조회·추가 중지는 없다.

`--inspect-owned`는 원래 signed 참조·origin·S1 검증 뒤 open 여부와 snapshot SHA를 읽기 전용으로 표시할 수 있다. 현재 권한 획득·정리·물리 반환을 뜻하지 않는다. check/CRI/serve는 기존 closed 공동 그래프 조건을 유지한다. 새 입력 flag나 private 입력 자동 수정은 없다.

```text
python -m gpu_platform_agent.runtime_gpu_host_runtime --cleanup-owned PRIVATE_RECOVERY
```

독립 cleanup은 기존 private 입력 custody와 명시 승인 현재 Root actor, 같은 boot/namespace·원래 parent 밖 배치, expected snapshot, CPU/GPU 원래 signed bootstrap·origin을 먼저 검사한다. 같은 inode/header의 S1만 `existing_only=True`로 열고 기존 `HostGPUReferencesClosed`를 기록한다. 기존 inventory digest CAS에 선택적 **전체 event head CAS**를 더해, inventory가 같아도 daemon/CPU 등 다른 S1 이력이 끼면 쓰기 전에 거절한다. 추가 SQL/event 필드는 없고 기존 호출의 기본 동작은 유지한다.

느린 signed 파일 재검사 중 승인 입력이 바뀌어도 거절 전 cutoff가 남는 공백도 1실패로 재현했다. 기존 custody guard를 쓰기 직전과 이후에 재검사하도록 연결했다. guard 반환값은 권위가 아니며 현재 Root/파일 신원 검사를 우회하는 positive provider가 아니다.

## 응답 유실·경쟁과 권위 경계

commit 뒤 응답/프로세스를 잃어도 private expected hash를 덮어쓰지 않는다. 현재 S1의 **마지막 event가 동일 cutoff인 정확한 직후 상태**이고 이를 역산한 predecessor 전체 SHA가 승인된 snapshot과 같을 때만 `AlreadyRecorded`로 재개한다. 임의의 과거 ancestor·다른 최신 hash 채택·추가 이력 뒤 자동 재개는 거절한다. 같은 root/borrower 목록과 기존 불변 이력을 사용하며 새 member를 탐색·등록하거나 목록을 다시 열지 않는다.

cutoff는 **이 설치의 신규 참조 등록을 닫는 deny-only metadata**다. 이미 진행 중인 IO 취소, 전체 실행 차단, launcher/daemon 종료, GPU 물리 반환/fence 또는 정산 권위가 아니다. 원래 writer가 살아 있으면 기존 signed journal flock이 정리를 거절한다. 현재 중앙 권한이 거절돼도 cutoff는 남을 수 있으나 native 효과는 실행하지 않는다. 실제 정리는 여전히 기존 closed graph·현재 중앙/native Owned 권한·lease·원래 journal을 통과해야 한다. GPU 먼저→CPU 순서와 멱등성·Unknown은 그대로이며 없는 Close/fact·source·Credit 해제는 만들지 않는다.

## 실제 시험과 보존

관련 **10전체파일, 고유235수집/235통과(신규23)**다. 수용 묶음 실제 수집·실행은 **237회**다: 첫 120은118통과/새 TEST 자식 context 준비2실패, 별도115는115통과, 제품 변경 없이 자식의 `with S1InstallJournal`을 기존 `closing(...)`으로 보정한 정확2재시험은2통과다. 중복 통과0·최종 미해결 실패/오류/skip0이다. 각 실행 source SHA 전후 동일·제품과 나머지4431파일은 모두 동일하고, 새 TEST 한 함수의 자식 wrapper 두 줄만 달랐음을 원래 SHA 역산/AST 및 정확 사례 목록으로 확인했다. 경고13은 기존 deprecation/fork 음성 시험이다. JUnit 합1385.893초는 병렬 wall time이 아니다. DB 시험은 새/tmp PostgreSQL만 사용했고 teardown 후 pidfile0이다. 전체 프로젝트 수집/회귀·실제 GPU 시험0이다.

실제 로컬 SQLite/hash/CAS·signed bootstrap·flock·CLI 재개방과 자기 metadata writer의 commit 후 exit/SIGKILL을 사용했다. Root/PID1/native/GPU/현재 권한 양성은 TEST이며 원래 GPU 생산자 전체 소실·실제 host 장애 수용은 아니다. root+borrower, 출력 유실, 동시 CLI, 현재 권한 거절, live writer 잠금, 서명/actor/origin/hash/입력 손상, unrelated head 경쟁, cutoff 뒤 추가 이력 거절, native create Unknown 보존을 포함한다. 진단 baseline2실패·집중45중43통과/TEST 필드 누락2실패·보강7통과·custody 재현1실패(총55실행)는 최종235에 가산하지 않는다.

감사76참조·lint/format5/type3·diff/design·SQL64/uv.lock/원본11/동결45와 기존 TEST 본문을 보존했다. `/tmp` 여유 확보를 위해 사용자가 없는 종료된 과거 TEST ELF5개/각15,308,675bytes만 보존 볼륨으로 옮겨 SHA/bytes/mode/owner를 대조했다. 원문·SQLite·socket·현재 fixture는 옮기거나 삭제하지 않았다. 경로 mapping은 비공개 감사에 보존하며 inode/실행 권위 보존으로 주장하지 않는다.

개발 payload는 **910 / b7aee88762b78c5af9d30670b2d250eae3e6a19561a65998f898e6862a7e9931**, agent3모듈 변경·미공급이다. 실제 ARM b0b5/중앙317은 이전 이력이며 이번 cluster/host/GPU/서비스/DB/source/Unknown/Credit 실제 조회·변경과 보존35DB 접근0이다.

## 다음 필수 개발·시험

이번 open inventory 정리를 반복하지 않는다. 원래 native FD·Raw 생산자 전체 소실을 견디는 독립 보존/제어와 막힌 native in-flight·전체 host 장애 복구가 남는다. 적격 실제 allocation/end/fence→같은 실행 source/S1/Raw/archive/headACK 유실·재전송/재시작/current→기존 중앙 비영 GPU/LWS·지원 다중노드 정산→동일 설치 P2/P3·고정RC·최종 전체 회귀를 수용해야 한다. CPU/metadata 증거를 실제 GPU 수용으로 올리거나 완료 중지/설치·Rancher 이동·선택 기능으로 대체하지 않는다. 첫 배포판은 미완료다.
