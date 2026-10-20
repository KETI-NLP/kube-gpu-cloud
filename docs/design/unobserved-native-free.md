# v0.808 — 미관측 Free와 관측 참조 수명의 분리

기준 `70b60a8`/v0.807/schema062. [Core/Unix 경계](core-control-fd-boundary.md)에서 남긴 call15를 다룬다. 기존 copied-policy mode의 같은 native replay만 보정한다. 새 source·권한·회계기·체크포인트·Raw/전송 포맷은 추가하지 않는다.

## 근거와 계약

정확한 NVIDIA580.178.04 공개 archive의 Makefile은 `RS_COMPATABILITY_MODE=1`을 지정한다. `serverFreeResourceTreeLockAndFindResource`는 resource lookup 실패를 NV_OK로 바꿀 수 있고, 호출자는 NULL resource인 경우 tree free에 들어가지 않는다. 따라서 성공한 Free만으로 객체의 존재·부재·실제 반환을 결정할 수 없다. 이 정적 가능성은 실제 call15가 그 분기를 실행했다는 증거가 아니다.

`escape.c`는 NVOS00 크기를 확인하고 `Nv01FreeWithSecInfo`를 호출한다. 이 wrapper는 `hObjectParent`를 무시하며 root/object를 전달한다. root Free 성공에는 별도 OS-event 정리가 따른다. `rmapiFreeWithSecInfo`는 resource lookup 전에 object별 control-cache 속성을 무효화할 수 있다. **미관측 Free를 read/no-op으로 분류하지 않는다.** 실제 Unix FD·외부 backing·지연 수명 의무도 남긴다. archive 원문/관련7파일 해시는 [검증 기록](../evidence/unobserved-native-free-2026-10-20.json)에 보존한다.

| 원래 관측 상태 | 기존 replay의 처리 | 보존할 불확실성 |
| --- | --- | --- |
| live client와 live object가 관측됨 | 기존 subtree native retirement 경로 유지 | 외부 alias/FD/backing·물리 반환은 별도 |
| live client만 있고 object는 미관측 | 정확한 성공 NVOS00만 별도 의무로 기록, 무관한 관측 참조의 재생은 계속 | 기존 `missing-object`는 삭제하지 않음 |
| client 부재, 이전 opaque/실패, 겹친 변경, 입력 변경 또는 미지원 ABI | 기존 불확실성·차단 유지 | 이후 성공 Free로 복구·소급 채택하지 않음 |

보정은 kind3/command0x29/16바이트·성공 status 두 개·원래 scalar 불변·미사용 word0·nonzero nonroot object에만 적용한다. parent가 무시되는 ABI여도 입출력 값 변경은 허용하지 않는다. 기존 live client generation은 같은 원문에서 먼저 관측돼야 한다. 빠진 객체나 client를 만들어 채우지 않는다. root/client의 미관측 Free에는 예외를 적용하지 않는다.

`History.unobserved_frees`는 원래 invocation/client generation과 같은 client에서 앞서 관측·퇴역된 동일 handle의 generation 후보만 기록한다. 후보가 있어도 현재 대상과 동일하다고 판단하지 않는다. root/object handle 재사용·다른 client generation을 넘어 후보를 연결하지 않는다. 기존 `missing-object` 기록과 별도 의무는 나중 root Free 후에도 남으며, 모든 객체 부재·Unix FD 완결·physical/accounting 권위는 false다. 해석은 원래 S1 Raw COMMIT 뒤 수행하고, 저장된 원문에서 재구성한다. 별도 영속 상태 권위를 만들지 않는다.

## 검증 수준

[검증 기록](../evidence/unobserved-native-free-2026-10-20.json)은 고정 source의 수집/실행/통과·신규 사례와 준비 실행을 구분한다. 로컬 native bytes는 합성이다. 실패·중복·재사용·subtree/다른 client alias·정책 경쟁·현재성/CAS·commit 불확실성·fork·닫힌 Gap을 검사한다. 기존 전송/API/archive 경로에는 같은 합성 원문으로 head/ACK 유실·키 없는 재시작·동시 중복·철회·불변 Gap·비영 Credit hold/예약/quota 불변 시험을 적용한다. 새 /tmp PostgreSQL만 사용한다.

별도 합성 변형 비교4096개에서 미관측 Free85930개를 삽입하고, 원래 시계 매핑 뒤 관측 client/reference의 generation·parent·origin·native retirement가 동일하며 미확인 의무가 모두 남는지 검증했다. pytest 통과 수에 가산하지 않는다. 구형 mode·BPF·wire/프레임·기존 원문과 Gap은 바꾸지 않는다.

**새 실제 수집이 아닌 v0.807 Spark 원문의 재해석**에서 call15를 별도 의무로 남기고 다음 call16의 기존 조회 재생을 허용했다. 다음 미분류는 call17 `0x202`/40바이트이며 그 뒤 opaque/실패·불확실성은 유지한다. 관측 참조1/퇴역 확정0, 제품 source/S1/headACK·full GPU·독립 allocation/end/fence·비영 정산 수용은 아니다. 이번 증분은 클러스터 조회·쓰기·설치·host 변경·업무 데이터 쓰기0이며 제품 live 상태를 다시 조회하지 않는다.

## 다음 필수 개발·시험

P1-O3/R2-A의 다음 구현은 `0x202`의 정확한 resource class/ABI·handler와 REGISTER_FD/OS-event/map, 원래 Unix FD generation·device refcount/rollback·close/deferred, 실제 client cached ProcID 출처다. 미관측을 부재로 바꾸지 않고 실패·경쟁·재사용·재시작 및 필요한 새 실제 수집을 검증한다. 이후 공식 같은 설치 source/S1/내구 Raw/headACK·원래 사용자 cut/pidfd 양성 종료 → 독립 전체 allocation/end/fence → 같은 사용자 LWS 비영 중앙 usage/release·원장·Credit/지원 다중노드 → 동일 설치 P2 → 고정 P3/RC·안정 source 전체 회귀를 완료한다. 첫 팀 사용 배포판은 미완료다.

다음 경계를 미리 대조했다. `0x202`의 공개 payload에는 `szName` 포인터 필드가 있으므로 이를 GPU/객체 신원이나 사용자 포인터 역참조 권한으로 쓰지 않는다. 이어 call18은 실제 원문 header상 `0xc9 REGISTER_FD`/4바이트지만 현재 capture에서는 opaque다. FD payload를 소급 복원할 수 없다. 공개 wrapper의 성공 경로는 `ctl_nvfp`와 보유 참조를 close까지 유지하므로, 새로운 원래 수집과 실제 FD lifetime 결속이 필요하다. 이 사전 대조는 해당 명령의 새 분류·실제 수집·권위 수용이 아니다.
