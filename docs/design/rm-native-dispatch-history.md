# v0.758 — 제한 native dispatch 이력과 로컬 객체 세대

첫 배포판의 P1-O3/R2 증분이다. [이전 단일 커널 witness](rm-kernel-dispatch-witness.md)를 여러 기록으로 확장했으며, [검증 기록](../evidence/rm-native-dispatch-history-2026-10-19.json)과 private 원문은 분리한다. 이 구현은 내부 diagnostic collector/replay다. 원래 source/S1 인증, 전체 GPU inventory, allocation/end/fence, 사용자 LWS 정산을 수용한 제품 경로는 아직 아니다.

## 구현 계약

`rm_dispatch_history.py`는 같은 공개 OS wrapper `nvidia_unlocked_ioctl+1492`의 커널 결과를 사용한다. 현재 signed ARM module/function/CALL·register ABI는 이전 검증과 같고, mutable user-buffer 반환 재독이나 notrace core hook을 사용하지 않는다. 기존 `_DispatchTrace`·owned FD/link·현재성·단회 arm·정리를 재사용한다. 기존 생산 코드의 변경은 없다.

- 상태328byte와 새 ARRAY1024×64byte. 덮어쓰기·eviction·이전 map 채택·재arm·상한 초기화는 없다. 예약 index의 atomic fetch-add, 기록별 마지막 sequence CAS, publication counter를 분리한다. 포화·읽기 실패·hole·충돌·scope drift는 영구 Gap이다. 오류를 지워 이후 성공으로 바꾸지 않는다.
- admitted producer의 active counter를 종료의 단방향 CAS보다 먼저 증가시키고 armed를 다시 검사한다. 종료 경쟁에서 미완료 writer를 숨기지 않는다. seal 뒤 늦게 들어온 writer는 예약하지 못한다. stable·active0·reserved=published·errors0·정확한 연속 순번·빈 tail·현재성 전후 검사를 모두 요구한다. CAS seal은 결과 유실에도 한 번만 소비한다.
- command/size가 맞는 공개 NVOS21/64/00/02-wrapper/05/54/55/57/39의 scalar span만 읽는다. 구조10개/선언14개의 수정 없는 공개580 C 선언으로 크기와 offset을 대조했다. pointer·rights·params 배열·user memory·alignment padding은 읽거나 내보내지 않는다. 다른 명령·ABI도 opaque 순번으로 남기며 parameter status를 가짜 성공0으로 만들지 않는다.
- 한 sample은 상태 전후2회와 각 예약 event를 한 번씩 읽고 canonical 원문을 의미 해석보다 먼저 보존한다. 임의 symbol/offset/bytecode 입력이나 외부 mutable map 채택 경로는 없다. 새 map identity도 매 현재성 검사에서 확인한다.

`rm_dispatch_lineage.py`는 저장소·daemon·회계기가 없는 순수 로컬 replay다. 세대 token은 `(capture_epoch, 원래 record sequence)`이며 재사용 숫자 handle이 아니다. root/object 생성, 부모 subtree의 native retirement, 관측된 source를 가진 DUP 관계를 구분한다. 실패/opaque/SHARE/미분류 CONTROL은 unresolved로 남긴다. 재시작 collector는 기존 client를 채택하지 못한다. 동시 호출의 완료 순서는 RM 내부 linearization 증명이 아니므로 의존 allocation이 아직 없으면 순서를 재배열하지 않고 거절한다.

`native_metadata_closed`는 **보존된 해당 batch의 알려진 로컬 native 이력**에서 열린 client와 unresolved가 없다는 뜻뿐이다. 빈 batch나 root Free0으로 실제 GPU 전체 반환을 입증하지 않는다. `original_source_authenticated`, `generation_authority`, `complete_GPU_inventory`, `physical_authority`, `accounting_eligible`은 계속 false다. 공개 ABI를 읽을 수 있음과 모든 실제 allocation/공유/위임/지연 경로의 적격 coverage는 다르다.

## 실제 승인 범위와 결과

같은 dedicated Spark/helper UID·boot·kernel7.0.0-1019-nvidia·module580.178.04·기존 승인 권한을 먼저 대조했다. 기존1hook/관측FD5와 비교해 **같은1hook, 상태328byte+event64KiB, 관측FD7, nativeFD3, arm1/seal1 RUN**으로 영향을 구체화한 뒤 실행했다. 새 권한·RBAC·host 파일·OS/driver·whole payload 설치·API/worker rollout·제품 DB·Unknown·Credit·호출 slot 변경0이다. supplied current5모듈을 독립 메모리 namespace에서 시험했고 기존 설치 dependency manifest를 고정했다.

실제 순서는 자기 root2개→readonly GET2개→명시적 VA-only Device/Subdevice4개→자기 Device subtree Free→같은 객체 숫자2개 재생성→root2개 Free→새 root 생성/Free다. **15개 kernel dispatch, root3세대/객체6세대, native/parameter status 모두0, unresolved0**, 현재성46회·link/miss0·FD집합 복원·자기 root Free3개 단회·정리 오류0·actual exit0이다. 원문은 header80+event65536byte이고, 실제 선택 scalar 읽기328byte/보존 canonical scalar480byte다. sample batch1개에서 state2회/event15회 읽기이며 재독·resample은 없다. Kubernetes22/22명령 exit0이다.

GPU application/메모리/VA/channel/학습·추론은 실행하지 않았다. 자기 transient RM metadata 관리 효과는 있으며 그것을 물리 반환이나 전체 GPU 사용량0으로 해석하지 않는다. 실제 DUP/SHARE/legacy/XFER의 전체 수용은 이 양성에 포함되지 않는다.

## 실제 시험·보존

관련13파일 **904수집/904실행/904통과, 신규59 포함, 실패/오류/skip0, warning2**다. CPU BPF 모델의 예약/순서 역전/종료 경쟁/상한/wrap/hole·scope·객체/부모/복제/재사용·재시작과 fake syscall의 FD 소유/부분 초기화/identity 변경/모호한 seal을 검증했다. 실제 kernel/ARM 수용은 위 pilot 기록으로 별도 대조했다. 초기 syntax collection1오류, 경쟁 시험의 잘못된 중간 positive 기대1실패, fake CPU 설정7실패, 타입 검사13진단은 보정 전 결과이며 통과에 더하지 않는다. 중간30/52/59 또는 이전845를 최종904에 가산하지 않는다.

정적7명령·관련2명령 exit0이다. source1758 중 기존1755는 동일하며 SQL001..062·uv.lock·보존45·원본11 hash를 대조했다. 공개 선언의 host C compile/run0은 sanitizer/assert가 켜진 로컬 ABI 시험이지 ARM/GPU 시험이 아니다. 최신 전체 **707파일22697수집만, 최신 전수 실행0**이다.

기준cd649fd/source1751의 원래22448 전수는 session46489를 유지한다. 2026-10-19 04:05:29UTC에는20993 fully-closed 통과/관측 실패·skip0, 7terminal·1live다. 최신1758 전수의 성공이 아니며 main reader의 HEAD/clean/hash 경계를 유지해 별도 branch에서 검토·커밋한다. 실제 terminal·전수 감사 후에만 descendant chain을 통합한다.

## 다음 필수 개발·시험

1. 원래 actor/source/S1·GSP allocation/Free/queue와 이 prospective native 세대를 연결한다. causal 순서/소유·실패·공유/위임/지연·전체 범위 적격성은 아직 닫히지 않았다. 과거 Gap/Unknown의 소급 증명이나 새 source 우회는 없다.
2. **현재 observation batch/서명 envelope의 한도는32768byte**다. 고정 raw65616byte를 그대로 넣거나 전역 한도를 올리지 않는다. 원문/원래 서명·순서·종료를 보존하는 제한 chunk 계약을 기존 journal/outbox/raw/archive/headACK 경로에 연결하고, 부분/중복/순서 역전·응답 유실·철회·재시작·상한 실패를 검증한다. 아직 이 mode는 S1/public CLI/central ingest에 연결되지 않았다. chunk만 수용해 original signature/complete 권위를 만드는 것도 금지한다.
3. 명시적580 전체 범위와 독립 allocation/end/fence/FD-VMA→같은 사용자GPU/LWS·중앙 **비영** 정산/다중노드→같은 설치P2→고정P3/RC·최종 안정 소스 전수로 닫는다. 기존 회계·현재 권한·CAS·멱등/불변 이력·원자 감사는 그대로다. 같은 ALL3/OS/권한/단일 root 재시험이나 선택 기능으로 범위를 늘리지 않는다. 첫 배포판 미완료다.
