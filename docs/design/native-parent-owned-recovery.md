# 원래 부모의 native FD를 기존 Owned 정리·원문 복구에 연결

최신 후속: [보존 source outbox 독립 재전송](retained-source-independent-replay.md)·[481 검증](../evidence/retained-source-independent-replay-2026-10-29.json). **이미 source outbox에 복사된 signed 원문**은 부모/native 사본 없이 기존 source CLI로 전송할 수 있다. 아래 원래 parent port/native journal→outbox copy의 strict pair/Close/fact 조건을 없앤 것이 아니다. missing 원문·FD의 대체 권위나 전체 host 복구 수용은 여전히 아니다.

후속: [부분 생성 실패의 공식 Owned 정리](partial-original-owned-cleanup.md)와 [633건 검증](../evidence/partial-original-owned-cleanup-2026-10-29.json)이 누락 pair/CPU 또는 GPU 참조의 앱 정리 조건을 확장했다. 아래516과 완전 참조/같은 부모 한계는 당시 이력이며, Raw의 원래 pair·committed Close/fact 요구는 그대로다. 현재 상태는 [status](status.md)를 우선한다.

기준 `9c24d5a8` / v0.829 후속 / schema064. [검증](../evidence/native-parent-owned-recovery-2026-10-29.json). [직전 FD 보존](native-parent-fd-publication.md)을 같은 살아 있는 원래 부모의 정리·복구에 연결했다. 새 owner/source/회계기·물리 권위가 아니며 부모/호스트 전체 소실을 해결했다고 주장하지 않는다.

## 원인과 이번 범위

불필요한 Spark Ollama의 정상 중지는 [기존 조치](unneeded-work-and-stop-2026-10-28.md)에 기록돼 있다. 10월29일10:55 KST의 마지막 실제 확인은 inactive/dead·PID0이었다. 이번 증분에서 실제 서비스를 다시 조회·중지하지 않았다. 자동 시작 enabled 설정은 유지돼 있어 재부팅/명시 start 후 재기동할 수 있다. 원래 health 중단의 내부 예외는 미기록이며 Ollama·AMD·Rancher를 원인으로 단정하지 않는다. Unknown은 계속 실행 중이라는 뜻이 아니다.

코드상 원래 자식이 종료된 뒤 부모의 보존 FD를 기존 Owned/Raw 복구에 사용하는 연결이 없었다. 또한 실제 producer 경로는 GPU reference를 등록하지만 기존 `HostGPUReferencesClosed` cutoff를 쓰지 않아, closed inventory를 요구하는 기존 Owned 정리에 도달할 수 없었다. 이 연결 공백을 보정했으며 과거 실제 health 예외를 이번에 재현·확정했다는 뜻은 아니다.

## 기존 계약을 통한 연결

[부모 보존자](../../packages/agent/src/gpu_platform_agent/runtime_native_fd_custody.py)의 복구는 원래 producer의 보유 pidfd에 대한 **positive exit**를 요구한다. timeout·새 PID/path 탐색·새 Ready/admission은 쓰지 않는다. 같은 부모 actor/boot·원래 S1 inode/header·Known creator/SELF·정확한 원래 member/reference·signed bootstrap/native prefix/head·보유 FD pin을 반복 검사한다. fork는 상속 mutex에 들어가기 전에 거절한다.

Owned 입력은 원래 startup의 중앙 permission origin/token/CA 설정과 부모 actor, 현재 원래 S1 snapshot에서 유도한다. 호출자가 새 경로나 actor/provider를 제출하거나 새 입력 파일을 만들지 않는다. `seal_original_inventory`는 모든 기존 signed member를 기존 `verify_inventory`로 검증한 뒤 기존 S1 cutoff CAS만 수행한다. 이 검증은 기존 bootstrap/key/native pin을 읽지만 키 생성·native 실행·source 발급은 하지 않는다. S1의 `existing_only=True` writer는 SQLite `mode=rw`로 이미 존재하는 store만 열며 O_CREAT·초기화·DDL·migrate·손상 복구를 하지 않는다. old head+기존 cutoff event로 계산한 정확한 새 hash와 전체 host snapshot을 대조한다. 응답이 유실돼도 기존 closed event만 재조회하며 admission을 다시 열지 않는다.

이 cutoff는 **이 설치의 신규 reference 등록 중단 metadata**다. 중앙 Owned 권한이 없으면 이어지는 실제 정리는 거절된다. cutoff 자체를 장치 차단·물리 반환·Credit 해제 권위로 올리지 않는다. 기존 [Owned command](../../packages/agent/src/gpu_platform_agent/runtime_host_owned_command.py)의 원래 CPU/GPU graph·공동 lease·현재 중앙/native 권한·기존 journal의 멱등적 정리 순서는 그대로 사용한다.

정리 뒤 원래 anchor pidfd exit와 보유 cgroup FD의 positive end를 읽고, **같은 native state/head와 S1 snapshot인지 다시 비교**한다. 별도 TEST에서 이 마지막 비교가 없으면 end read 도중 바뀐 head를 놓치는1실패를 재현했고, 보정 후 같은 재현1통과를 확인했다. 이는 native prefix/권한 양성을 TEST로 투영한 로컬 경쟁 시험이지 실제 GPU 변조·반환 증거가 아니다.

| 보유 원래 상태 | 이번 처리 | 유지되는 경계 |
| --- | --- | --- |
| cleanup 성공·원래 anchor/group end·AllocationAttempt/Open/device-allow 모두 없음 | 부모 자기 metadata FD만 닫고 canonical bytes의 메모리 영수증 보존 | 물리 반환/정산 false, 새 grant 없음 |
| 할당 시도/발행/장치 허용 또는 불확실 이력 있음 | cleanup 성공이어도 FD 사본 보존 | Unknown·Credit·slot 강제 해제 없음 |
| 원래 pair/member/S1/CPU reference 또는 현재 권한 없음 | 기존 정리/복구 거절 | 없는 원문·권한을 새 owner로 보충하지 않음 |
| committed Close/fact 있음 | 기존 allocation/release Raw recovery·outbox·relay로 복구/재전송 | 동일 원래 source/session/registration/key/epoch·head/ACK 검사 |
| Close/fact 없음 | source 생성자 전에 거절 | 새 Close·반환/fence fact 생성 없음 |

정상 grant의 metadata retirement는 직전 구현의 기존 claim CAS/result 경로를 그대로 사용한다. 이번 미발행 metadata 영수증은 부모 메모리 내 값이며 새 내구 store/물리 fact가 아니다. 재조회도 현재 Owned 권한을 다시 검사한다.

Raw 복구는 원래 startup의 고정 source 설정만 사용하며 `allocation`, `independent_deadline`, `launch_fence`, `physical_release` 네 기존 capability 중 하나만 선택한다. 기존 private writer lock·서명 prefix·committed row 투영·lookup-before-retry·멱등 outbox/ACK와 중앙 경로를 재사용한다. 구체적인 원래 부모의 currentness를 각 기존 RPC 전후 guard에도 연결했다. private key/token은 원래 검증 순서를 통과한 기존 source에서만 읽고 출력하지 않는다.

같은 설치자 pipe의 기존 port에 다음을 연결했다. 새 연결·owner 재채택·생성용 identity 갱신은 없다. timeout이면 기존 `receive_pending()`으로 **같은 응답**을 확인하며 재전송으로 대체하지 않는다.

```python
port.cleanup_original()
port.recover_original_raw(capability="allocation", flush=False)
```

`cleanup-original`은 operation만, `recover-raw`는 operation/capability/flush만 받는다. frame→원래 FirstKubelet→manager→custodian→기존 Owned/Raw 경로이며 응답은 authority/physical_release_verified/settlement_authorized를 긍정할 수 없다.

## 실제 시험과 공급

같은4421파일 SHA의 관련 **15전체파일516수집/516실행/516통과(신규64)**다. 중복 없는 두 묶음82+434의 collection/JUnit 목록과 소스가 일치한다. 실패/오류/skip0·경고9(각 묶음 기존 deprecation2개 및 의도한 fork 음성 시험5개)·JUnit 합1465.812초이며 병렬 wall time이 아니다. 새/tmp PG teardown 뒤 pidfile0이다. 전체 프로젝트 회귀·실제 GPU 시험은0이다. 기존 시험 본문과 허용 메서드 밖 제품 AST·SQL64/lock·원본11/동결45를 확인했고 lint/format/type9소스/diff/design이 통과했다.

head 변경 재현1실패→같은 시험 보정1통과·예비23/12/28/38/57은 최종 수치에 더하지 않는다. 변경 전515 수집 묶음은 자기 pytest에 검증된 pidfd SIGINT를 보내 중단했다. 부분 JUnit104사례와 teardown traceback/collection 불일치 거절을 보존하고 최종 통과 가산0이다. 초기 mypy 설정/타입 narrowing과 감사 helper의 import 경로 오류도 기록했으며 제품 인증을 완화하지 않았다. [비공개 감사](../evidence/native-parent-owned-recovery-2026-10-29.json)의97참조와 source/collection/JUnit을 보존한다.

개발 package payload는 **910 / 9cc074f6eace37b6df106417702003c866650b2eee5645c14557808db33cff60**다. agent6모듈·별도 script3개를 변경했으며 미공급이다.

실제 개발호스트 CPU/pipe/SCM·SQLite/서명/파일 잠금·새/tmp PostgreSQL/API 시험과 Root/SELF/GPU/Owned/종료 양성의 TEST 투영을 구분한다. 실제 공식 unprivileged 자식의 native preflight 거절을 실제 GPU 실행/전체 owner 상실 수용으로 올리지 않는다. 기존 시험 본문은 보존하고 설치자 TEST peer의 새 operation 응답만 추가했다.

개발 payload·감사 hash는 위 검증 자료에 기록한다. 새 wheel/양 V6/host/중앙 공급은 하지 않았다. 별도 FIRST/frame/installer port script도 변경됐으므로 다음 필요한 후보 공급 때 원래 package/script cohort를 함께 고정해야 한다. 기존 실제 ARM b0b5/중앙317은 이전 수용 이력이며 이번 실제 재조회·GPU/서비스/DB/source/Unknown/Credit 변경·35DB 접근은0이다. SQL001..064·uv.lock·원본11 hash·동결45/역사적 원문은 유지한다.

## 미완료 조건과 다음 개발·시험

현재 정리는 **원래 pair와 완전한 CPU/GPU reference를 가진 같은 살아 있는 부모 및 사용 가능한 원래 control pipe**에 한정된다. 최초 pair/CPU reference 확보 전 부분 실패, 부모/호스트 전체 소실, EOF로 원래 control이 닫힌 뒤 독립 복구, 막힌 native IO는 수용되지 않았다. 새 pidfd/path나 source로 이를 대신하지 않는다.

다음은 이 P1-O3/R2 필수 복구 경계를 기존 original S1/Owned 계약으로 완결하고, 적격 실제 allocation/end/fence 생산·원복을 검증하는 것이다. 이어 같은 실행 P1 source/S1/Raw/archive/headACK·유실/재전송/재시작/current·중앙 비영GPU/LWS/지원 다중노드 정산→동일 설치 P2 사용자 여정→P3 배포/복구·고정RC·최종 전체 회귀가 남는다. 완료한 서비스 중지/같은 설치나 Rancher 이동을 반복하지 않으며 첫 배포판 미완료다.
