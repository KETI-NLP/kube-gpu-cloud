# v0.775 — 기존 import 세대의 원래 native 호출 결속·S1·실제 Spark 교정

P1-O3/R2-A의 [backing 미해결/복제 연결](native-backing-obligations.md)을 이어서 **exact580의 기존 typed import 생산 추적기를 원래 native 호출에 생성 시점부터 결속**한다. FD 번호의 사후 join이나 새 추상 provider/회계기로 대체하지 않았다. 이 구성 요소는 외부 backing 신원·process birth·완전 GPU inventory·물리 반환 backend의 완성이 아니다. 첫 배포판은 미완료다.

## 생산 수집 계약

명시 profile `runtime-original-rm-import-generations/v1`, mode `rm-native-import-generations`만 추가했다. 기존 target-driver/GSP-origin 선언, 원래 FD actor·권한/lease/CAS·Ready/arm·Read intent·Raw COMMIT 경로를 재사용한다. 기본 mode나 actual physical/ALL selector를 바꾸지 않는다. 기존 기본 typed import의 네 프로그램 byte는 이전 commit `bcfef74`와 동일하다.

`_ImportCapture`는 기존 `_AllocationTrace`의 native +1488/+1492와 `_Import`의 `nv_dma_import_from_fd`/`nv_dma_release_dma_buf` entry/return 네 지점을 묶는다. 임시 총6link·관측 FD30·map10개/value178,680byte(커널 내부 overhead 제외)다. 기존 typed import의 private 생성 counter/object/history 및 generation CAS를 그대로 사용하며, 안전한 binding ARRAY(1025×32byte)만 추가한다. import thread frame은 선택 시에만72→96byte다. 새로운 host 권한·노드 설정·상주 observer·설치는 없다.

import 진입에서 동일 worker의 원래 active native slot과 kernel arg-copy 주소를 사적 frame에 고정한다. 반환에서도 같은 slot/arg-copy/worker와 아직 열린 class0x71 native row인지 재검사한다. 둘 중 하나가 없거나 바뀌면 미확인 새 slot을 채택하지 않는다. FD 입력 값이나 private 객체 주소/구조체를 Raw에 내보내지 않는다. 공개 함수 인자/기존 public output pointer slot 외의 사용자 메모리·driver private field 읽기를 추가하지 않는다.

모든 import/release callback은 기존 native seal의 callback counter에 먼저 진입하고 scope/arm을 재검사한 뒤 빠져나온다. entry/return의 재검사와 one-shot seal이 경쟁하면 실패/Gap을 보존한다. 원래 import 세대의 binding metadata는 CAS로0→1→3, 같은 원래 해제 entry/return은3→11→27만 허용한다. 주소 재사용은 새 counter 세대이며 옛 행은 유지된다. late free/교체/부분 발행·포화·helper 실패를 초기화하거나 재시도하지 않는다. 해제 worker가 달라도 원래 세대의 binding은 바뀌지 않는다.

새 안전한 Raw는 `(112,32768,16384,128,32800)`, 합82,192byte다. import state의 전후64byte와 **binding map 전체**를 읽으므로 실패 후 orphan/부분 행을 counter로 숨기거나 깨끗한 tail을 만들어내지 않는다. 의미 검사는 원래 Raw COMMIT 후에만 한다. 읽기 실패 자체는 기존 ReadFailed/Read intent이고 복사된 의미 오류는 Raw 보존 후 Gap이다. 최종 current도 다시 검사한다.

decoder는 원래 native·descriptor frame을 변조/재번호하지 않는다. 각 import generation을 동일 원래 호출에 결속하고 native 참조가 성립했는지도 따로 표시한다. class0x71 constructor가 성공했는데 원래 import callback이 없으면 정상적인 zero-resource 결과가 아니라 coverage Gap이다. 이 명시 mode는 모든 OS descriptor 종류를 지원한다고 선언하지 않는다. `native_import_released`는 공개 해제 함수의 같은 세대 반환 표지일 뿐 외부 FD/VMA·exporter·pool·firmware 완료나 물리 반환이 아니다. 외부 backing/process-birth/completeGPU/physical/accounting flag는 고정 false다.

## 내구 전달·실제 증거의 수준

기존 signed Raw/fragment/outbox/API/archive/headACK·유실·철회·keyless 재시작을 사용한다. 기존24조각 및 크기 상한 안에서 **21조각/26batch**이며 journal/table/source/key/회계기를 새로 만들지 않는다. 현행 권한 상실·stale CAS·fork/thread·partial copy·잘못된 signature/fragment·비영 Credit hold 보존도 같은 경로에서 시험한다. 보존 Raw/서명과 Unknown/oldGap을 고쳐 쓰지 않는다.

동일 승인 Spark/helper/부팅·driver·보존22prefix를 읽기19명령으로 먼저 대조했다. 기존 자기16KiB NO_MAP 시스템 메모리의 원래 DMA-BUF export/dup/import만 실행했다. **native13/참조5/import1·원래 호출 slot11 결속·같은 import 세대의 해제 반환**, link6/miss0·관측FD30·자기 Root2 단회 Free와 export FD 정리·부모 FD 집합 복원·cleanup 오류0을 확인했다. 실제 단계22명령exit0·current87회 및 전후 host/prefix digest 불변이다. GPU VA/channel/kernel·reset·GUI/서비스 중지·OS/driver/RBAC/제품 설치·제품DB·DB35 변경은 없다. 임시 hook/자기 소유 메모리·FD의 실제 커널 효과는 있었으며 이를 지속 host 설정 변경과 혼동하지 않는다.

현재18 component body의 사적 메모리 실행이다. **whole 설치·원래 제품 live source/S1·외부 backing/process birth·완전 GPU/physical/fence·GPU 비영 중앙 정산·다중노드 수용은 아니다.** 실제 frame의 새 interpreter2회 재생/재조립도 LOCAL TEST scope/서명을 사용하며 원래 live 인증으로 승격하지 않는다.

## 검증·보존·다음

최종 고정 source1852 **관련39파일1587수집/실행/통과·신규61 포함·실패/오류/skip0·warning15(3/3/2/7)**다. disjoint397/397/397/396의 terminal/JUnit/node ID/전후SHA·정적6/회귀4exit0를 대조했다. **전체768파일23773건은 수집만·최신 전수 실행0**이다. offline wheel321/76source/import3exit0·실제 원문82,192byte의 로컬 재생2exit0도 최종 생산 body와 같다. audit `f6dda59290c3bda77f489b5e53a8b963722ed148821b19d42f515027bcd00f6d`/result `69c221cf0bd73ecdf8fe1cab18bca48b182423be36e3885a64c44b84e06e4e87`/raw193·이전 raw76 불변·자기 pytest/fixture PG 잔여0을 확인했다.

최종 고정 source와 실제 terminal/JUnit/node ID 대조 결과는 [봉인 증거](../evidence/original-native-import-generations-2026-10-19.json)를 따른다. 전체 수집과 실제 실행/통과를 구분하며 준비 시험 수를 최종 수에 더하지 않는다. 초기 seal 경쟁 재검사 공백의 회귀 실패, 제한 환경의 handler setup 오류 및 TEST의 target fixture 누락을 보존/보정했다. 첫 관련 회귀는1,365통과/222실패였으며, 222건은 모두 생성자를 우회한 기존 syscall fixture의 새 `native` 필드 초기화 누락이었다. 네 프로세스가 모두 종료된 뒤 **TEST 세 줄만** 보정했다. 해당 자원 추적520통과도 최종 수에 가산하지 않는다. 생산 body는 바뀌지 않아 실제 시험을 반복하지 않고, 실제18body와 wheel의 모든 생산 source byte가 최종 source와 같은지 대조한다. SQL001..062/uv.lock/원본11/동결45·역사적 Raw/서명·DB35/Unknown180/source196/oldGap/Credit/slot을 보존한다. 검토/커밋/main clean은 같은 root 기록을 따른다.

**다음 P1-O3/R2-A:** 이 원래 import generation에 기존 prospective SGT/DMA 생성 세대를 직접 결합하고, 외부 FD 객체 세대·process birth·dup/import/위임 custody를 원래 source/S1/current에 연결한다. 다른 constructor의 descriptor/포괄성·누락/실패/포화/MIG·경쟁/재시작·독립 allocation/end/fence/FD-VMA·대상 pool/firmware 지연 완료도 잔여다. 현재 positive import 해제나 한 번의 교정 시험으로 physical selector를 활성화하지 않는다. 같은 ALL3/OS 재시험·진단 승격·GUI 종료·Unknown 소급·새source 우회 없이 실제 사용자GPU/LWS·기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수**로 끝낸다. 선택 기능을 추가하지 않는다.
