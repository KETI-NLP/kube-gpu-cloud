# 공식 원래 parent 경로의 확정 prefix 운반

기준 `75b617e3` / v0.829 후속 / schema064. [검증](../evidence/original-parent-prefix-route-2026-10-29.json). 직전 standalone `--committed-prefix`는 동작했지만 공식 원래 parent 복구 경로는 option을 전달하지 않았고 custodian의 Close-only 검사에서 중단됐다. Open/관측 두 경우의 연결 누락2실패를 먼저 보존했다.

## 공식 연결과 계약

새 복구기나 source 없이 같은 원래 객체와 입력을 연결한다.

```text
OriginalInstallerPort → 원래 frame → OriginalFirstKubelet
  → OriginalKubeletManager → OriginalNativeCustodian
  → 기존 RuntimeAllocationRawRecovery → 같은 outbox/중앙 relay
```

원래 살아 있는 installer port에서 호출한다. 새 port/actor/FD를 발견·채택하지 않는다.

```python
port.recover_original_raw(
    capability="allocation", flush=True, committed_prefix_only=True
)
```

같은 private frame wire 요청은 다음과 같다.

```json
{"operation":"recover-raw","capability":"allocation","flush":true,"committed_prefix_only":true}
```

기존 호출의 false/default option은 wire에서 생략해 이전 형식을 유지한다. 공통 순수 `recovery_options`는 네 기존 capability·strict bool만 받고, true mode는 allocation에만 허용한다. independent_deadline/launch_fence/physical_release의 Close/fact 조건을 낮추지 않는다. request에 raw·source path·actor·FD·새 timestamp를 받지 않는다.

원래 manager는 보존한 동일 child의 실제 종료 관측을 계속 요구한다. custodian은 원래 FD/S1/bootstrap/reference·producer pidfd 양성 종료·current custody 검사를 그대로 수행한다. 해당 검증과 effect/Owned 부분의 AST는 기준과 같다. 명시적 allocation 운반일 때만 새로 연결한 기존 raw 모드를 호출하며, Raw 복구기는 원래 Open·서명 prefix·source policy·기존 writer flock을 다시 검증한다. default는 여전히 committed Close를 요구한다. 불확실 native journal을 수리·rollback하거나 원래 FD를 재구성하지 않는다.

## 대기 요청과 응답

port는 pipe write 전에 원래 recovery options의 canonical bytes를 기존 pending 요청에 결속한다. timeout은 같은 요청/부분 응답을 보존하며, 다른 mode/capability의 후속 호출로 원래 options를 덮어쓰거나 재전송하지 못한다. `receive_pending()`으로 같은 늦은 응답을 관측한다. 새 mode의 성공은 prefix marker=true·Close 여부의 실제 bool·false authority flags를 요구한다. marker 누락/잘못된 bool/권위 승격 응답은 pending을 보존하고 transport를 거절한다. fork/thread 재사용은 lazy import/상속 mutex 전에 기존 owner/PID 검사로 거절한다.

원래 frame의 명시적 failed/same-originals-retained 응답과 응답 유실을 구분한다. 전자는 음성 결과를 관측한 것이므로 같은 살아 있는 frame에서 원래 idempotent raw 복구를 명시적으로 재요청할 수 있다. 실제 API 수락 뒤 socket 유실은 기존 receipt 조회/ACK로 재개하며 POST를 중복하지 않는다. 어떤 실패도 Unknown/Credit/slot 해제·새 grant·Close/fact 생성으로 바꾸지 않는다.

## FD 보존자 조사와 남은 한계

현재 `OriginalNativeCustodian`은 원래 installer/frame 안의 thread다. `_Custody`와 receiver의 PID/Root actor/원래 handle·S1 pin·객체 정책은 다른 프로세스로 단순 fork/복원할 수 없다. 새 actor나 파일 경로를 원래 권위로 채택하는 방법으로 우회하지 않았다. 이번은 **같은 살아 있는 원래 frame과 보존된 FD/S1**의 공식 경로 연결이며 별도 keeper, PID1 FDstore, 새 daemon·권한·host 설정을 추가하지 않았다. frame 자체/host 소실·막힌 native IO의 독립 보존·제어는 미완료다.

## 실행 증거

최종 같은 **4445파일 SHA**의 관련 **11전체파일403수집/403실행/403통과(신규35)**다. 중복 없는181+222·실패/오류/skip0·경고9·JUnit 합801.614초이며 병렬 wall time이 아니다. collection/JUnit ID와 전후 SHA를 대조했고 각 새/tmp PostgreSQL teardown 후 pidfile0이다. 전체 프로젝트 수집/회귀와 실제 GPU 시험은0이다.

신규35개는 원래 Open/관측의 parent 복구·기본 Close-only 유지, 실제 frame branch/driver/manager/custodian 메서드 전달, live-child 거절, release capability의 mode 거절, strict 옵션·기존 wire 형식, 실제 borrowed pipe의 marker/타입/권위 응답 거절·timeout/다른 mode 덮어쓰기 금지·늦은 응답·fork 거절을 검증했다. 기존 TEST 변경0이다.

두 경우는 실제 자기 CPU child pipe에서 제품의 frame request-shape/복구 branch와 driver/manager/custodian 메서드 bodies→서명된 native 원문/source→고정 로컬 TLS→실제 API 로직/TestClient·새PG 수락 뒤 socket 유실→같은 frame의 명시적 재요청/receipt ACK·중복 POST0→현재 source 철회를 수용했다. privileged Root/FD/S1/producer-exit 양성은 TEST harness이므로 **전체 privileged installer 기동·frame 소실·실제 GPU 수용이 아니다.** native DB bytes와 ledger/usage_intervals 행 수 불변을 확인했으나 전체 Credit/DB 내용 불변 또는 비영 정산 증거로 확대하지 않는다.

초기2재현실패·예비77/34통과의113실행은 최종403에 가산하지 않았다. import 정렬·pending bytes type 진단은 guard 완화나 cast 없이 보정했다. 최종 lint/format7/type6·diff/design과 감사57참조를 남겼다. SQL001..064/uv.lock·원본11/동결45를 보존했다. 완료 과거 TEST ELF7개/합107,160,725bytes만 fuser·해시/bytes/uid/gid/mode 대조해 보존 볼륨으로 옮겼고 원문/SQLite/socket/현재 fixture 이동·자료 삭제0이다. 실행 inode 권위 보존으로 주장하지 않는다.

## 공급·다음 필수 개발/시험

개발 payload **911 / 9ac2d48a6e3398575f73d128dcb87f820fed158dae3be22af50909f6b26a1557**·agent3/script3 변경·미공급이다. 실제 ARM b0b5/중앙317은 이전 이력이며 이번 실제 cluster/node/GPU/서비스/기존pilot DB/source/Unknown/Credit 조회·변경과 보존35DB 접근은0이다. 필요한 후보 공급에는 미공급 cohort를 함께 고정한다.

다음은 미완료 native transaction·원래 FD/전체 생산자 및 frame 소실의 독립 보존·제어/막힌 native IO·host 복구·적격 실제 allocation/end/fence다. 같은 실행 P1 source/S1/Raw/archive/headACK 유실·재전송/재시작/current·기존 중앙 비영 GPU/LWS/지원 다중노드 정산→동일 설치P2 공식 여정→P3 배포·장애·복구/고정RC·최종 전수를 완결해야 한다. 완료 운반/같은 parent 연결·중지/설치·Rancher 이동과 선택 기능을 반복하지 않으며 **첫 배포판 미완료**다.
