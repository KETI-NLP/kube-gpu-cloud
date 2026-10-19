# v0.776 — 원래 native·page/import·SGT/DMA 세대의 직접 연결

P1-O3/R2-A의 [원래 import 결속](original-native-import-generations.md)을 이어 **exact580의 기존 prospective typed 자원 추적기 다섯 종류를 같은 native 실행 이력에 직접 연결**했다. 추상 provider나 중복 회계기로 대체하지 않는다. 외부 FD 객체/process birth·완전 GPU inventory·물리 반환 backend는 아직 미완료이며 첫 배포판도 미완료다.

## 계약과 구현

명시 profile `runtime-original-rm-resource-chains/v1`, mode `rm-native-resource-chains`다. 기존 `_AllocationTrace`와 `_System`·`_Contiguous`·`_Import`·`_SGT`·`_DMA`의 private 세대 CAS·원래 FD actor/S1·Read intent·Raw COMMIT·현재 lease/CAS·archive/headACK/재전송/복구를 재사용한다. 기본 profile·옛 Raw/서명·physical/ALL selector와 기존 중앙 usage/release·원장·Credit 경로를 바꾸지 않는다.

page/import 진입에서 원래 active native slot·kernel arg-copy·worker를 고정하고 반환에서 재검사한다. import는 같은 class0x71도 검사한다. SGT는 진입에서 원래 import의 살아 있는 세대 stamp를, DMA는 원래 system/contiguous page 또는 SGT stamp를 잡는다. 반환에서 그 **동일 stamp**를 재검사한다. 같은 주소를 나중에 검색해 다른 세대를 채택하지 않는다. 진입 때 부모가 없으면 미해결로 남고, 부모의 종료/교체/모호성·부분 발행은 기존 sticky Gap으로 닫는다.

새 safe ARRAY는 종류마다1025×8byte이며 1024세대 상한을 줄이지 않았다. word는 `parent_ordinal<<12 | parent_kind<<8 | phase`다. page/import의 parent는 원래 native ordinal이고 SGT/DMA의 parent는 원래 typed 세대다. 세대 식별은 **(종류, capture epoch, ordinal)**이며 종류를 버린 ordinal 일치로 합치지 않는다. private worker/arg-copy 검사는 그대로 유지하지만 safe word에 중복 저장하지 않는다. FD/주소/private driver field는 Raw에 내보내지 않는다.

safe word의 부모 prefix는 불변이며 생성0→prefix|1→prefix|3, 같은 해제 entry/return은3→11→27 CAS만 허용한다. 해제 entry의 원래 word를 보존해 return에서도 그대로 검사한다. 모든 callback은 같은 native seal admission counter를 공유한다. 실패·포화·seal 경쟁·부분 복사는 초기화/재시도/소급 정리하지 않는다. 의존 추적기를 모두 설치한 뒤 arm하고 DMA→SGT→import→page→native 순으로 자기 자원만 정리한다. 외부 thread/중복 enter가 owner cleanup을 소비하지 못한다.

Raw는 `(112,32768,16384,128,128,128,128,128,8200,8200,8200,8200,8200)`, 총90,904byte다. 기존 native/descriptor 세 frame을 그대로 두고 다섯 전후 header와 **다섯 safe map 전체**를 복사한다. counter 밖 부분 행/tail도 숨기지 않는다. 해석은 원래 Raw COMMIT 뒤에만 하며 최종 current도 다시 검사한다. 성공 import constructor의 callback 누락은 Gap이다. 기존24조각·크기 상한을 올리지 않고23조각/28batch로 전달한다. 새 source/key/table/journal/회계기는 없다.

`native_release_observed`는 같은 typed 자원 세대의 공개 해제 함수 반환 표지다. 외부 FD/VMA·exporter·pool·firmware 지연 작업의 완료나 물리 반환/fence는 아니다. `backing_identity_verified`·`process_birth_verified`·`complete_GPU_inventory`·`physical_authority`·`accounting_eligible`는 모두 고정 false다. 미해결 배열이 비었다고 이 flag를 켜지 않는다.

## 실제 Spark와 로컬 증거의 구분

같은 승인 전용 Spark/helper의 환경·UID·권한·부팅·driver·보존22prefix를 읽기19명령으로 먼저 대조했다. 기존 허용된 다섯 typed observer 범위이며 native2+typed20=22임시 hook·34map/value539,712byte(커널 overhead 제외)·tracing FD102다. 앞선 import6hook/FD30보다 임시16hook/72FD가 늘지만 새 host 권한·상주 observer·노드 설정·RBAC/서비스 변경은 없다.

자기16KiB NO_MAP/DMA-BUF export/dup/import에서 native13/참조5와 **system-page1→DMA1, import1→SGT1→DMA2** 연결을 관측했다. 앞쪽 호출 slot10, 뒤쪽 slot11이며 다섯 원래 자원 세대 모두 같은 해제 반환이 관측됐다. **contiguous-page 생성은 실제0**이므로 그 양성은 CPU fixture 근거뿐이다. 22link의 probe/recursion miss0·실제24program load·current362·자기Root2 단회 Free·export FD 정리·부모 FD 집합 복원·cleanup 오류0·실제 단계22명령exit0다. 보존22prefix digest와 전후 환경도 같았다.

19개의 최신 component body를 사적 메모리에만 실행했다. 임시 hook/자기 메모리·FD의 실제 커널 효과는 있었지만 지속 host/OS/driver/서비스/RBAC/제품 설치/제품DB·DB35 변경은0이다. GPU VA/channel/kernel·reset·GUI/서비스 종료도 하지 않았다. **whole 설치·원래 제품 live source/S1·외부 backing/process birth·완전 GPU/physical/fence·GPU 비영 중앙 정산·다중노드 수용은 아니다.** 같은 원문의 새 interpreter2회 재생과 재조립도 LOCAL TEST scope/서명이며 live 인증으로 승격하지 않는다.

## 검증·보존·다음

최종 고정 source1859 관련43파일 **1659수집/실행/통과·신규72 포함·실패/오류/skip0**다. 네 disjoint415/415/415/414의 node ID/JUnit/terminal/전후SHA를 대조한다. 전체772파일23845는 **수집만·최신 전수 실행0**이며 준비45/46/9를 최종 통과 수에 더하지 않는다. TEST의 partial-frame 주입 위치와 constructor 우회 fixture의 새 선택 필드를 최종 freeze 전에 바로잡았다. 상세 warning·audit hash·Raw 목록은 [봉인 증거](../evidence/original-native-resource-chains-2026-10-19.json)를 따른다.

실제19body와 offline wheel324/76source의 생산 byte가 최종 고정 source와 같다. wheel 빌드/import3exit0·실제 원문 두 로컬 재생exit0·기존 기본 및 native-import 프로그램20개 HEAD 대비 byte 동일도 확인한다. SQL001..062/uv.lock/원본11/동결45/옛 Raw193·서명·22prefix·DB35/Unknown180/source196/oldGap/Credit/slot을 보존한다. 자기 pytest/fixture PG 잔여·검토/커밋/main clean은 같은 증거 root 기록을 따른다.

**다음 개발·시험 P1-O3/R2-A:** 외부 FD 객체 birth와 process birth·복제/import/위임 custody를 이 원래 typed/native 세대 및 원래 source/S1/current에 결속한다. FD 번호/inode 일치의 사후 join을 신원으로 삼지 않고 PID/FD 재사용·close/dup/전달 경쟁·누락/실패/포화·재시작을 시험한다. 다른 constructor/descriptor·MIG·독립 allocation/end/fence/FD-VMA·pool/firmware 지연 완료도 잔여다. 실제 사용자GPU/LWS·기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수**로 닫는다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·새source 우회·선택 기능 확장은 없다.
