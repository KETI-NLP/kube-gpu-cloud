# v0.773 — 원래 native allocation descriptor 수집·S1·실제 Spark 검증

P1-O3/R2-A의 다음 구성 요소로 **NVOS02 descriptor를 같은 native 호출/참조 세대에 결속하는 생산 수집기**를 구현했다. [이전 native 참조 inventory](exact580-native-reference-inventory.md)에 limit·포인터/FD 존재 상태를 더한다. 이 구성 요소와 실제 교정 시험은 **완전 GPU inventory·backing 신원·물리 반환 backend 적격화가 아니다**.

## 닫힌 수집 계약

새 명시 profile은 `runtime-original-rm-allocation-inventory/v1`, mode는 `rm-native-allocation-descriptors`다. 기존 `rm_history_observation` 선택과 원래 actor/S1/target-driver/GSP-origin 선언 계약을 재사용하며, 기본 동작이나 driver selector를 바꾸지 않는다. 기존 선택 origin 관측 자체도 없앴다는 뜻은 아니다. **이 descriptor trace 자체**는 GSP queue나 birth를 관측하지 않고, 같은 exact580 `nvidia_unlocked_ioctl`의 기존 +1488/+1492 두 지점만 사용한다. 공용 queue birth를 모든 사용자 실행의 새 선행 조건으로 추가하지 않는다.

`rm_dispatch_windows.instructions`의 선택 인자로 map을 결속하되, 선택하지 않은 기존 entry/exit bytecode는 이전 commit과 **byte 동일**하다. 새 `_AllocationTrace`는 자기 소유 ARRAY 하나(256×64=16,384byte)를 추가하고 map ID/shape를 다시 검사한다. 총 map value57,672byte·tracing FD12·link2이며 같은 단회 arm/seal/sample·역순 정리·fork/thread 소유권을 유지한다. descriptor map이 없는 상태에서 이 trace의 프로그램을 생성할 수 없다.

명령0x27/크기56의 고정 NVOS02 wrapper에서만 진입/종료마다 arg-copy +24의16byte와 +48의4byte, **20byte씩** 추가로 읽는다. 공개 헤더의 C static assertion6개로 NVOS02 크기48·pMemory24·limit32·status40·wrapper56·FD48을 확인했다. 실제 ARM module/기존 두 offset의 current 검사는 별도로 유지한다. kernel arg-copy의 pMemory 값은 사적 stack에서 0/비0으로 줄일 뿐 **그 주소를 역참조하지 않는다**. FD도 lookup하지 않는다. 주소/FD 번호는 새 map/원문에 저장하지 않는다. 추가 PID/사용자 메모리/가변 params/권한 배열 읽기는 없다.

64byte 행은 입력 limit/포인터 존재/FD 상태, 출력의 같은 세 항목, ABI 표지와 발행 phase를 보존한다. FD−1은 없음, FD0을 포함한 비음수는 존재하나 신원 미확인, 그 밖의 음수는 미지원이다. 다른 ABI도 동일 native slot의 빈 descriptor 행을 발행하여 누락을 숨기지 않는다. phase CAS0→1→2·원래 callback/open/complete counter가 함께 닫혀야 하며, helper 실패/충돌/부분 발행은 기존 sticky Gap 조건이다. slot 번호를 시계로 해석하지 않는다.

## 같은 S1·참조 계보·전달/복구

`rm_allocation_inventory.decode`는 기존 **원래 Raw COMMIT 뒤**에만 호출한다. 원래 두 native frame·완전한 native-only clock을 그대로 검사하고, descriptor를 원래 call token 및 이미 성립한 참조 세대에 결속한다. 가짜 GSP frame이나 새 completion 번호를 만들지 않는다. 실패한 allocation의 descriptor는 남겨도 참조를 채택하지 않는다. 실제 output limit은 request와 달라도 원문 그대로 보존한다. UINT64_MAX·pointer/FD 존재·미분류 class·성립하지 않은 참조는 명시적 미해결이다. 알려진 no-pointer/no-FD descriptor도 물리 backing을 증명하지 않는다.

`last_allocation_inventory`/`last_resource_inventory`는 커밋된 원문에서 다시 만드는 사적 read model이다. 새 source/key/table/journal/회계기는 없다. 기존 현재 권한·lease/CAS·원래 actor에서 Begin→Ready→arm, Read→seal→단회 sample→Raw COMMIT→decode/current 재검사 순서를 유지한다. 의미가 잘못된 Raw는 보존 후 Gap, 읽기 자체 실패는 ReadFailed/Read intent이며 없는 Raw를 발명하지 않는다. 권한 상실·fork·다른 thread·부분 읽기/FD ID 변경도 원래 정리 경로를 사용한다.

새 Raw는 **(112,32768,16384), 합49,264byte**다. 기존 서명/fragment/outbox/API/archive/headACK 경로로13조각/18batch를 사용하며 상한24조각·196,608/32,768byte는 그대로다. 유실 HTTP ACK·중복/동시 head·부분 ACK/철회·변조/조기 End·비영 Credit hold 보존과 native key가 없는 두 번의 복구를 시험했다. 재시작은 같은 원래 signed Raw를 재전달할 뿐 센서·키·native client/backing custody를 재구성하지 않는다. 복제 source의 native 종료가 수신 참조 종료보다 빠르더라도 그 사이 참조를 지우지 않는다.

## 실제 개발용 Spark와 로컬 근거의 구분

동일 승인 node/boot/helper UID/권한·보존 설치를 읽기 전용19명령으로 대조한 뒤, 자기 Root2개·Device/Subdevice metadata·**16KiB NO_MAP 시스템 메모리와 복제1개**만 실행했다. GPU channel/kernel·reset·서비스 중지·OS/driver/RBAC/지속 host 설정/설치/제품 DB 변경은 없다. 최초 준비 adapter의 `checks` 변수 범위 NameError는 `_context`에서 GPU FD/hook 생성 전에 종료됐다. 종료/빈 stdout/초기 script를 보존하고 wrapper 문맥 lint와 환경 재대조 후 보정했다. 이 실패를 없었던 것으로 처리하거나 모든 명령이 처음부터 성공했다고 표시하지 않는다.

보정 실제 단계22명령exit0·current47회·2link/miss0·tracing FD12/native FD2·자기 Root 단회 Free2·부모 FD 집합 복원을 확인했다. **native13/client2/참조5/descriptor1**, 입력/출력 limit16383·class0x3E·flags0x40001010·포인터/FD 없음이 관측됐다. 실제 복제 계보에서 exporter native 종료가 수신 참조 종료보다 앞선다. 별도의 `allocation-backing-unresolved`는 유지한다. Root Free0와 이 descriptor는 물리 반환 증거가 아니다.

현재11 component의 동일 source body를 기존 prefix 위의 **사적 메모리에서만** 실행했다. whole 설치/image 갱신이나 원래 제품 live source/S1 수용이 아니다. 실제 원문을 로컬 TEST 라벨/서명으로 두 새 interpreter에서 재생·재조립한 결과도 byte 동일하지만 **실제 source 인증/physical/정산으로 승격하지 않는다**. 이 시험은 다중노드 학습·추론이나 비영 GPU 사용량 정산도 아니다.

## 최종 검증·보존·다음

[봉인 근거](../evidence/exact580-allocation-descriptors-2026-10-19.json). 고정 source1844의 **관련27파일681수집/실행/통과·신규59 포함·실패/오류/skip0·warning14(2/6/3/3)**, 겹치지 않는171/170/170/170·node ID/JUnit/전후SHA·정적6/회귀4exit0를 대조했다. 초기75·loader7·고정 전39는 가산0이며 초기 S1 TEST 이유 오기2실패와 startup fixture 누락1오류도 보존했다. 최종 offline wheel318/76source·import3exit0·실제 frame의 로컬 재생2exit0도 동일 source다. **전체763파일23678건은 수집만·최신 전수 실행0**이다.

audit `e20eb121243edeb422a07a76aca0867324f7b71a52262d97b6b86af32247abe9`/result `8525a9b61784394055f3e1234f7ff04ed0f9d072de18f70e9da61c6f8eedf798`/raw152를 대조했다. SQL001..062·uv.lock·원본11·동결45·역사적 Raw/서명·22prefix·보존35DB·Unknown180/source196/oldGap/Credit/slot을 보존한다. 자기 pytest/fixture PG 잔여0·보존DB 신호/시작/정리0이다. 검토·커밋·main clean은 같은 root의 `review-result.json`/`postcommit.json`을 따른다.

**다음 P1-O3/R2-A:** NVOS02의 관측된 descriptor에서 **외부 backing의 실제 객체/FD 세대·process birth·복제/import/위임 소유권**을 닫고, 다른 allocation 경로의 class별 parameter 포괄성과 누락/실패/포화/MIG/경쟁/재시작을 결합한다. 원래 source/S1/current·독립 allocation/end/fence/host FD-VMA·대상 firmware/pool/deferred 완료가 없으면 새 physical selector를 활성화하지 않는다. 부분 NVML 합집합·같은 ALL3/OS 반복·GUI 종료·oldGap/Unknown 소급은 없다. 이어 같은 실제 사용자GPU/LWS·중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수**로 종료한다. 선택 기능을 추가하지 않으며 **첫 배포판은 미완료**다.
