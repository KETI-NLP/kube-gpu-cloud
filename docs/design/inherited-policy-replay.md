# v0.806 — PID 정책과 관측 참조 이력의 분리

기준 `678ac6b`/v0.805/schema062. [선행 수집 계약](inherited-policy-kernel-copy.md)의 같은 원래 Raw를 사용한다. 새 hook·권한·호스트 설치·원문 포맷·회계기나 상태 저장소는 추가하지 않는다. 구형 mode의 참조 해석과 이미 닫힌 Gap은 유지한다.

## 정책 변경과 참조 수명

공개 R580 `cliresCtrlCmdClientSetInheritedSharePolicy_IMPL`은 root resource의 공유 목록을 `clientShareResource_IMPL`로 변경한다. 이 호출 자체는 참조 allocation/free가 아니다. 명시 copied-policy mode에서만 검증된 같은 호출의 요청·copy status·outer-control status를 기존 `rm_resource_ownership.replay`에 전달한다. `0xd04`를 READS에 넣지 않는다.

type4 PID·정의된 action 비트·성공한 복사와 control·기존 live client generation이 모두 맞을 때 상속 목록 변경을 해석한다. native 참조 생성·duplicate·parent/root retirement는 기존 replay가 처리하고, 정책 호출에는 외부 수신자 미확인 사유를 남긴다. copy/control 실패, 미지원 type/action, 누락된 client, 앞선 opaque 호출은 기존 sticky uncertainty를 유지한다. 정책끼리 또는 정책과 조회/생성/해제가 겹치면 완료 순서로 선형화하지 않는다. 과거 불확실성은 후속 replacement/revoke로 지워지지 않는다.

## 정확한 목록 의미

- 초기 상속/default 목록은 `None`(미관측)이며 빈 목록과 다르다. 처음 COMPOSE만 관측했다면 미확인 목록을 채택하지 않는다.
- COMPOSE가 없으면 기존 목록을 비운 뒤 요청을 적용한다. 따라서 REVOKE만 있는 replacement는 빈 목록이 된다.
- COMPOSE는 같은 PID 정책의 mask를 합친다. REQUIRE가 있는 항목과 없는 항목은 별도 키다. PID type의 target 정수는 키나 수신 PID가 아니다.
- REVOKE는 해당 키의 mask를 차감한다. 공개 `rsAccessMaskIsEmpty`는 정의된 네 권리만 검사하므로 상위 비트만 남은 항목도 삭제한다. 삽입 시 zero/high-bit mask는 임의 정규화하지 않는다.
- REQUIRE는 권리를 부여하지 않는다. `conditional_PID_allow_mask`는 해당 PID callback이 참이라는 조건 아래 이 목록의 네 정의 권리만 나타낸다. 실제 callback 결과·global/internal 정책·cached rights나 허용 판정이 아니다.

정책 상태는 원래 client generation별이며 root handle 재사용 시 초기 미확인 상태로 시작한다. 이력은 매번 같은 committed batch에서 새로 재생한다. 다른 capture/checkpoint를 채택하거나 mutable replay context를 재사용할 수 없다.

## process 신원과 원문 경계

원래 root allocation 호출을 같은 Raw의 task generation/start-boottime에 연결한다. 이것은 **호출 task의 출처**이지 RM client의 cached ProcID를 읽은 증거가 아니다. 공개 `client.c`에는 current process뿐 아니라 GSP offload process-token 분기도 있다. PID callback의 source/destination cached ProcID 비교, parent+kernel destination의 current-process 비교를 단순 worker TGID 숫자로 대체하지 않는다.

새 진단의 `allocations`는 기존 replay로 정제한 native 참조·descriptor·backing obligation이다. 같은 원문의 `original`은 선행 보수적 구성요소 진단으로 보존한다. 해당 호출에 실제 참조가 확립된 descriptor만 reference-not-established를 제거하며, pointer/FD/VMA·미관측 backing·외부 위임·deferred 완료 의무는 남긴다. 새 원장·사용량·release·Credit 경로는 없다. 모든 physical/accounting/complete-policy 권위는 false다.

기존 source actor는 원래 Raw COMMIT 후에만 해석한다. 수집 bytes와 서명·chunk/outbox/archive/headACK는 바꾸지 않는다. 현재성/CAS, commit 불확실성, 권한 철회, 재시작, fork, 원래 Gap 보존을 같은 경로로 시험한다. 로컬 S1 시험의 native는 합성이며 실제 제품 source 수용이 아니다.

## 검증 수준과 다음 필수 작업

[검증 기록](../evidence/inherited-policy-replay-2026-10-20.json)에 최종 관련 회귀의 수집·실행·통과, 신규 사례, 정적 검사와 오프라인 wheel 결과를 기록한다. 공개 C 함수 본문을 그대로 사용한 로컬 비교에서는 성공 경로의 권한·컨테이너 동작을 stub으로 한정한다. 이는 커널 실행 검증이 아니다. 실패한 준비 수집·비교 harness 빌드·빌드 sandbox 시도도 별도 보존한다.

v0.805 실제 Spark Raw를 재해석하면 두 성공 요청의 PID allow 목록은 mask1에서 mask5로 합성된다. 이는 새 실제 수집이나 닫힌 S1 Gap의 재개가 아니다. 선행 해석 client2/reference0과 새 해석 client2/reference1(미퇴역)을 구분한다. 다음 호출8의 미분류 `SYSTEM_GET_FEATURES(0x1f0)`부터 후속 이력은 계속 불확실하다. descriptor18/실제 참조0, 외부 backing·위임·전체 GPU·물리 반환·fence·비영 정산은 여전히 미완료다.

다음 P1-O3/R2-A는 같은 실제 호출의 정확한 control 분류와 원래 client/process 관측이다. `SYSTEM_GET_FEATURES`·`GPU_GET_PROBED_IDS` 등의 실제 구현·ABI와 변경 경계를 확인한다. 호출11의 `GPU_ATTACH_IDS(0x215)`는 상위 API 설명만 보면 부착 변경이지만, **이 R580 Core handler는 probed ID 검증과 임시 메모리 처리만 한다.** 실제 FD별 GPU 부착은 별도 Unix `NV_ESC_ATTACH_GPUS_TO_FD(0xd4)`에서 attached_gpus·device get/실패 put을 처리한다. Core handler 반환이나 Raw에 0xd4가 보이지 않는 것만으로 실제 부착이 없었다고 판단하지 않는다. 이름만으로 변경/조회로 분류하지 않고 정확한 Unix dispatch·FD 수명·실패 원복·참조/지연 수명과 cached ProcID 출처를 결속해 실패·경쟁·재시작 시험 및 필요한 새 실제 수집을 진행한다.

이어 공식 같은 설치물의 source/S1/내구 Raw/headACK·사용자 cut/자원 구간/원래 pidfd 종료 → 독립 전체 allocation/end/fence/whole live source → 동일 사용자 LWS 비영 중앙 usage/release·원장·Credit 정산과 지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수를 수용해야 한다. 첫 팀 사용 배포판은 아직 미완료다.
