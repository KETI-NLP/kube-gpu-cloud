# v0.772 — exact580 소유 관계 inventory의 첫 구성 요소

P1-O3/R2-A의 자원·소유권 backend를 위한 **native 참조 inventory 구성 요소**를 구현했다. 전체 driver inventory나 physical backend를 완성·활성화한 것이 아니다. 기존 RM v1 diagnostic·NVML ALL gate를 변경하지 않으며, 공용 queue birth를 모든 실행의 새 전제조건으로 만들지 않는다.

## 계약과 구현

`runtime_rm_ownership`은 exact580 ABI를 대상으로 한 닫힌 파생 계약이다. `abi_driver`는 해석할 ABI의 이름이지 현재 모듈/실행의 신원 인증이 아니다. `rm_resource_ownership.replay`는 기존에 엄격하게 decode한 joint native call window 한 묶음만 받는다. 임의 provider callback·새 GET API·hook·source·키·journal·회계기는 없다.

- Root와 객체는 capture epoch 및 **원래 call slot**으로 세대를 나눈다. slot ordinal은 식별자이지 시간 순서가 아니다. `created_at/native_retired_at`은 원문 native boundary clock으로 별도 보존하며, 슬롯 예약 뒤 시계 기록 이전의 경쟁에서도 부모 생성·종료 순서를 ordinal 대소로 오해하지 않는다. 이는 RM 내부 선형화나 벽시계/종료 deadline 증명은 아니다. 숫자 핸들 재사용 시 이전 행을 덮어쓰지 않는다. PID/핸들은 사적인 조회에만 쓰고 파생 record에는 내보내지 않는다. PID birth를 증명했다고 주장하지 않는다.
- 복제는 성공한 `hClientSrc/hObjectSrc`가 같은 capture의 **유일하고 살아 있는 원래 참조**로 해석될 때만 선행 origin에 연결한다. 다른 프로세스에서 관측된 원래 client도 포함하지만 이름/숫자가 같은 기존 client를 채택하지 않는다. 모호한 source·미지원 flags는 unresolved다.
- `origin_generation`은 **관측된 복제 계보**다. 동일 물리 backing/최종 reference count/공유 해제 완료를 인증하지 않는다. 복제 상대가 남은 상태에서 exporter Root나 부모를 Free하면 해당 client의 native 참조만 종료 표지하고 다른 참조를 유지한다.
- context-less Device/Subdevice도 객체 행으로 남는다. NVOS02 메모리 경로의 OS descriptor class0x71과 일반 메모리 할당을 구분하되 양쪽의 미확인 backing을 각각 보존한다. 다른 allocation 경로까지 외부 backing을 판별했다는 뜻은 아니다. 공개 INOUT 규약에서 입력0으로 자동 생성된 출력 핸들은 소유자 입력 변조로 오인하지 않으며 owner/parent/class/복제 source 입력은 고정한다. 공유 정책/위임·미분류 control·실패/opaque·native 입력 변조는 불확실성을 남기며 후속 Free로 지우지 않는다.
- 서로 영향을 줄 수 있는 client/복제 source의 call window가 겹치면 완료 순서를 RM 선형화로 해석하지 않는다. 관련 client 이력을 불확실하게 유지한다. 독립 client의 겹침을 임의의 공유 관계로 합치지도 않는다.

모든 출력은 불변 tuple 기반이며 직렬화 시 닫힌 shape·범위·parent/client/origin/class 관계·종료 순서·중복/정렬을 재검사한다. `backend_qualified=False`와 다섯 고정 미충족 조건은 입력 flag나 native 종료 개수로 바꿀 수 없다. 이 profile은 기존 physical declaration/inventory가 받는 profile이 아니다.

## 기존 생산 수집 경로 연결

`OriginalRMHistoryCapture.retain`에서 **같은 원래 S1 Raw COMMIT → 기존 decoder → 소유 관계 재구성 → 현재 권한 재검사** 순서로 실행한다. joint/recognition/queue 계열의 이미 수집된 native Batch를 사용한다. call entry/exit가 없는 옛 scalar-only mode에는 억지로 순서를 붙이지 않는다.

`last_resource_inventory`는 이 Raw에서 다시 만들 수 있는 사적 read model이며 별도 내구 상태나 권위가 아니다. 재시작 시 기존 client/센서를 채택하지 않는다. 기존 archive/headACK·재전송/keyless 복구는 **원래 Raw bytes 그대로** 사용하고, 새 파생 행을 기존 서명 속에 삽입하지 않는다. 재시도는 같은 Raw를 재해석할 뿐 재설치/arm/seal/sample을 반복하지 않는다. 재구성 실패 시 커밋된 Raw를 보존하고 기존 Gap/정리 경로로 닫는다.

## API와 실제 증거의 한계

봉인된 공개 NVIDIA580.178.04 source를 원본 archive bytes와 대조했다. `CLIENT_GET_CHILD_HANDLE(0xd05)` 구현은 자기 client의 parent에서 지정 class에 맞는 자식을 찾아 한 handle을 반환한다. 전체 자원/외부 소유권 열거 API가 아니다. 이 API를 새 full-inventory 경로로 등록하거나 실제 호출하지 않았다. 공개 소스의 선택 assertion은 GPU 실행 시험이 아니다.

이전 v770 실제 Spark 원문 두 묶음을 변경 없이 **로컬의 새 interpreter 두 번**에서 재해석했다. 단일 실행의 native15/client3/참조6, 두 thread의 native8/client2/참조4를 동일하게 재구성했고 native 종료 표지는 각각6/4·미해결 항목0이다. 이는 당시 수집한 자기 metadata 객체의 원문 재생이며 **신규 클러스터 명령/새 실제 수용은0**이다. 원래 제품 source/S1의 신원이나 완전 GPU 목록·물리 반환/fence·정산 수용으로 승격하지 않는다. 두 thread는 다중노드가 아니다.

## 미완료와 바로 다음 구현·시험

다섯 미충족 조건은 (1) 원래 source와 process birth, (2) 완전 driver 자원 포괄성, (3) allocation parameter와 외부 backing, (4) deferred/pool/firmware 완료, (5) 독립 end/fence와 host FD-VMA다. 모든 native 참조 종료나 RM memory0으로 이 조건을 충족 처리하지 않는다.

**다음 P1-O3/R2-A:** 이 참조 계보에 exact580의 원래 allocation descriptor·외부 import/dup/backing 신원과 현재 source를 결속하는 구체 producer를 구현·시험한다. 단순 typed count/Free0 대신 관측의 포괄 범위와 누락/실패/포화/MIG/PID birth·경쟁·재시작을 닫고, 기존 kernel end/fence/FD-VMA 및 대상 firmware 완료와 결합한다. 적격성 전에는 새 physical selector를 등록하거나 기존 거절을 우회하지 않는다. 선택 진단 mode를 계속 추가하는 것으로 이 필수 작업을 대신하지 않는다.

이어 같은 실제 사용자 GPU/LWS의 기존 중앙 **비영 usage/release·원장/Credit 정산과 지원 다중노드 → 동일 설치 P2 공식 offline/TLS/분리 DB/API·CLI·worker/복구 → 고정 P3 운영·배포/복구/RC·최종 안정 source 전체 회귀**로 끝낸다. 선택 기능·새 회계기·oldGap/Unknown 소급·새 source/project 우회는 없다. **첫 배포판은 미완료**다.

시험의 실제 수집/통과 수·정적 검사·offline wheel·원문 재생·원본 보존 검토는 [봉인 검증 기록](../evidence/exact580-native-reference-inventory-2026-10-19.json)에 기록한다. 기존 SQL001..062·uv.lock·원본11·동결45·역사적 서명/22prefix·보존35DB·Unknown180/source196/oldGap/Credit/slot은 유지한다. 이 증분의 host/RBAC/OS/driver/제품 DB 변경은0이다.

최종 고정 source1836의 **관련13파일447수집/실행/통과·신규45 포함·실패/오류/skip0·warning12(2/2/6/2)**, disjoint112/112/112/111·node ID/JUnit/전후SHA·정적6/회귀4exit0를 대조했다. 최초440통과 스냅샷은 종료·보존한 뒤 slot/clock 및 ABI 구분을 보완했다. 원래 엄격 decoder가 수용한 CPU 원문의 정상 순서를 ordinal 검사만 거절하던 반례도 보존했다. 단위23/24·private 후보41·초기440은 최종447에 가산하지 않는다. 초기 annotation9개·repo import 정렬과 sandbox cache 거절도 최종 고정 전 보정/보존했다.

최종 offline wheel의 agent315/evidence76 source byte·wheel-only import3exit0와 이전 actual 두 묶음의 로컬 새 interpreter2회가 일치했다. **전체758파일23619건은 수집만·최신 전수 실행0**이다. audit `298853ca98611c33b27c7d7c597b350998380721969f9adce86e17c15fa31bf5`/result `a10b9cf4df8b993d386e8a1aebbe75e55d6a55abfc00282f2e832a107894e7d9`/raw142를 대조했으며 초기 제어 script 두 개의 당시 bytes도 별도 archive로 보존했다. 자기 pytest/새 fixture PG 잔여0·보존DB 신호/시작/정리0이다. staged 검토·커밋·main clean은 같은 root의 `review-result.json`/`postcommit.json`에 기록한다.
