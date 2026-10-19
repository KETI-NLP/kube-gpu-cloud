# v0.774 — import 경로 누락 보정과 원래 backing 미해결의 복제 참조 연결

P1-O3/R2-A에서 [allocation descriptor 수집](exact580-allocation-descriptors.md)을 이어서 보정한다. **새 external backing 신원 producer나 완전 GPU backend가 완성된 것은 아니다.** 기존 원문의 참조 계보에서 복제된 메모리의 미해결 조건을 잃지 않고 추적하는 데 필요한 구현이다. 첫 배포판은 미완료다.

## 확인한 누락과 구현

이전 `rm_resource_ownership.replay`는 ABI kind4에만 `allocation-backing-unresolved`/`import-backing-unresolved`를 표시했다. 그러나 기존 지원 native wrapper의 일반 allocation에서도 class0x3E/0x71이 올 수 있다. 특히 기존 `runtime_rm_dmabuf_import._allocate_import`는 class0x71의 NVOS21 경로를 쓴다. 따라서 **descriptor가 없는 일반 constructor의 import 미해결 분류가 누락**될 수 있었다. 이전에도 backend/physical/accounting 권한은 false였으므로 실행 허용이나 실제 반환으로 승격되었다는 뜻은 아니다.

이제 기존 constructor kind1/2/4/5/9의 해당 메모리 class도 동일한 미해결 이유로 남긴다. Duplicate kind7은 class 인자가 아니라 source client/object를 가지므로 constructor로 재분류하지 않는다. 기존 wire 이유와 불변 Raw/서명·프로필·journal·회계 경로를 그대로 사용한다.

`rm_allocation_inventory.decode`는 같은 Raw에서 성립한 메모리 origin별 `backing_obligations`를 재구성한다. origin은 capture epoch와 원래 호출 ordinal이며, FD 번호·주소·limit·class 일치로 외부 객체를 합치지 않는다. 기존 native 참조의 origin 연결만 따라 직접/전이 복제와 다른 captured process의 참조 구간을 연결한다. Root/handle 재사용과 새 capture는 별개의 세대다. 기존 descriptor가 없으면 `allocation-descriptor-not-observed`를 남긴다. 알려진 두 class 또는 실제 descriptor를 가진 origin을 처리할 뿐 다른 모든 allocation class/경로를 포괄했다고 선언하지 않는다.

`observed_references_at(boundary)`는 현재 배치의 원래 native clock 안에서만 생성 이상·native 종료 미만의 참조를 돌려준다. exporter Root Free 뒤에도 수신/전이 참조가 있으면 남는다. 마지막 관측 참조가 native 종료되어 결과가 빈 tuple이어도 **backing 의무를 해소하거나 physical 반환을 증명하지 않는다**. reference ordinal은 boundary clock이 아니며 timeout으로 관측 구간을 연장할 수 없다.

모든 그룹에는 외부 backing 신원, 원래 source/process birth, 외부 FD/VMA·지연 완료의 미해결을 유지한다. descriptor의 FD/pointer 미해결도 복제 origin 그룹에 남는다. `backing_identity_verified`/`physical_authority`/`accounting_eligible`는 생성자 입력이 아닌 고정 false다. 기존 전체 driver/firmware 및 독립 end/fence 경계도 그대로다. 새 상태 권위·원장·수동 SQL·회계기·복구 저장소는 없다.

## 기존 S1·전달·현재성

새 파생 그룹도 기존 original actor/S1의 **Raw COMMIT 후** decode에서만 만든다. 생성 뒤 현재 scope를 다시 검사하며, 권한 상실이면 결과를 채택하지 않는다. Raw의 layout, 기본 bytecode, hook/map/FD 수, read 범위, mode, 조각/ACK 한도와 기존 physical/ALL guard는 변경하지 않았다. 같은 원문을 재해석하며 historical Raw나 옛 서명을 고쳐 쓰지 않는다.

원래 S1의 retain/retry 시험에서 같은 그룹과 Raw를 보존하고, 기존 outbox/API/archive/headACK·유실·철회·keyless 재시작 시험을 회귀한다. 재시작이 키·native 자원·외부 backing custody를 되살리거나 과거 Unknown/Gap을 해소하는 것은 아니다.

## 실제 증거의 수준

새 클러스터 명령·hook 설치·GPU 호출·host/RBAC/OS/driver/제품 설치 변경은 없다. 이전 실제 Spark 원문49,264byte를 새 interpreter 두 개에서 **로컬 TEST scope/서명으로만** 재생했다. native13·descriptor1·메모리 origin1·참조2가 재구성된다. origin 호출10의 native 참조 종료24 뒤에도 alias 호출11의 참조가 boundary26까지 남는다. 모든 관측 native 참조가 끝난 뒤에도 외부 backing 의무는 미해결이다. 같은 원문은 기존13조각/18batch 후 byte 동일하다. 이는 새 실제 original source/S1나 물리 반환·fence·GPU 비영 정산 수용이 아니다.

고정 source1845의 **관련28파일715수집/실행/통과·신규34 포함·실패/오류/skip0·warning15(3/3/2/7)**다. 네 disjoint179/179/179/178의 terminal/JUnit/node ID/전후SHA와 정적6명령exit0를 대조했다. 초기 단위34통과는 최종 수에 가산하지 않는다. **전체764파일23712건은 수집만·최신 전수 실행0**이다. offline wheel318/76source·import3exit0·로컬 실제원문 재생2exit0도 같은 source다. 처음 wheel 빌드의 sandbox cache 잠금 쓰기 거절은 보존했으며 별도 경로 재실행만 성공으로 기록했다. 생산 소스나 시험을 재시작한 것은 아니다.

[봉인 증거](../evidence/native-backing-obligations-2026-10-19.json)의 audit `4738b55844b7d06fccf2fa8997a21a7ee0ac690dfce752327cf971f06592cac7`/result `a237d4605248ae11294cd3fbbdaec42fefc260aa2e150cdae3fff2fb77b633d3`/raw76 및 이전 raw152 불변을 대조했다. SQL001..062/uv.lock/원본11/동결45/옛 Raw·서명·보존35DB/Unknown180/source196/oldGap/Credit/slot을 유지한다. 자기 pytest/fixture PG 잔여0이며 DB35 시작·신호·정리0이다. 검토/커밋/main clean은 같은 root의 `review-result.json`/`postcommit.json`을 따른다.

## 다음 필수 구현·시험

외부 backing producer는 새 별도 회계기가 아니라 기존 `runtime_rm_resource_graph._Import`의 원래 import 반환 객체 세대·`runtime_rm_imported_sgt`의 prospective SGT/DMA 연결을 재사용해야 한다. 현재 그 진단 경로의 FD/creator 값만으로는 native invocation 및 process birth가 결속되지 않는다. **같은 원래 active slot/세대와 import 생성 시점에서 결속**해야 하며, 나중의 FD 번호·inode·주소·수량 일치로 join하거나 이전 객체를 채택하지 않는다. 일반 NVOS21/class0x71의 공개 params descriptor, process birth, FD 재사용·dup/import/위임·다른 경로 누락/실패/포화/MIG·경쟁/재시작 및 독립 allocation/end/fence/FD-VMA·대상 pool/firmware 지연 완료가 잔여다.

적격성 전 physical selector 활성화·부분 NVML 합집합·같은 ALL3/OS 재시험·GUI 종료·oldGap/Unknown 소급은 하지 않는다. 이후 실제 사용자GPU/LWS·기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 공식 여정 → 고정P3 배포/장애/복구·RC/최종 안정 source 전수**로 닫는다. 선택 기능이나 공용 큐 연구로 종료 범위를 확대하지 않는다.
