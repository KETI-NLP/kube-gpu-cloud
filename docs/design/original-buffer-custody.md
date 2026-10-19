# v0.777 — 원래 DMA-BUF birth/lookup과 worker incarnation 결속

P1-O3/R2-A의 [원래 native·typed 자원 연결](original-native-resource-chains.md)을 이어 **exact580의 공개 DMA-BUF 생성 반환과 실제 import lookup 객체를 같은 생성 세대로 결속**했다. 관측 worker의 원래 process incarnation도 기존 pidfd 구현으로 보유한다. 기존 원래 actor/S1·Raw COMMIT/current·내구 전달·중앙 usage/release·원장·Credit을 재사용하며 새 회계기나 상태 권위를 만들지 않는다. 전체 FD/VMA 참조 수명·사용자 프로세스 출처·physical backend와 첫 배포판은 미완료다.

## 생산 계약

명시 profile `runtime-original-rm-buffer-custody/v1`, mode `rm-native-buffer-custody`다. 기존 native2+typed20 hook에 `dma_buf_export`·`dma_buf_get`·`nv_dma_buf_release` entry/return 여섯 지점만 더한다. 공개 export_info.ops8byte를 고정 BTF/현재 module ops에 대조한다. 반환 DMA-BUF 주소는 사적인 key일 뿐 Raw에 내보내거나 private driver/file 구조체를 역참조하지 않는다. FD 번호·inode를 사후 join하지 않는다.

관측 중 성공한 export 반환에서 불변 생성 ordinal을 소비하고 객체 stamp와 safe phase를 CAS로 발행한다. 같은 주소가 살아 있으면 충돌/Gap이고, 이전 같은 세대 release callback 반환이 관측된 경우에만 새 export 반환을 별도 세대로 남긴다. safe phase는0→3→11→27만 허용한다. 원래 해제 entry의 stamp가 반환에서 달라졌으면 다른 세대를 종료시키지 않는다. callback 반환은 내부 경고/조기 반환·외부 참조·지연 작업의 완료를 뜻하지 않는다.

get 진입/반환 모두 기존 import frame의 FD 인자·native slot·kernel arg-copy·worker와 원래 active native class0x71을 재검사한다. 공개 get의 실제 반환 객체가 앞서 관측한 birth인지 결속한다. 복제 FD라도 실제 객체를 사용하며 숫자 일치로 원래 FD를 채택하지 않는다. 기존 객체/관측 이전 birth는 ordinal0의 미해결이고, 나중의 export로 고쳐 쓰지 않는다. 같은 native slot의 두 번째 lookup·부분 발행·포화·교체·seal 경쟁은 초기화/재시도하지 않는다. 모든 새 callback은 기존 native seal admission counter를 공유한다.

기존 `NativeProcessIdentity`/`_InitHandle`로 원래 관측 worker의 PID/start_ticks/boot/UID/GID/cgroup/namespaces와 살아 있는 같은 pidfd를 arm 이전에 보유하고 current에서 재검사한다. 새 PID를 검색하거나 죽은 PID를 새 incarnation으로 채택하지 않는다. perf 대상과 BPF worker 검사도 같다. **이 구성 요소는 관측 worker의 incarnation이며, 사용자 프로그램의 최초 fork/birth·공유 FD table·위임 출처 또는 원래 제품 live source 인증의 완성은 아니다.** exec/parent 변화와 OCI/image 승인은 기존 별도 경계를 따른다.

## 원문·전달·정리

typed 종류별1024세대·원래 native256호출 상한은 그대로다. 새 mode에서만23bit 이내인 typed parent/phase word를4byte ARRAY/CMPXCHG로 보관한다. 기존 private64bit stamp·기본8byte mode/옛 Raw/서명은 유지한다. 새로운 buffer birth1024개와 native256slot lookup도 전체 safe map을 복사한다. 상한을 줄이거나 유효하지 않은 높은 bit/부분 행을 잘라 깨끗한 원문을 합성하지 않는다.

새 Raw는17frame, 총77,000byte다. native/descriptor3frame·typed 전후 header5개·종류별4100byte safe map5개·외부 전후 header/counter392byte·birth4100byte·lookup2048byte·worker56byte다. 원래 Raw COMMIT **후**에만4byte typed word를 기존 해석기의8byte 표현으로 무손실 전개한다. 저장/전달 Raw 자체는 변하지 않는다. 최종 current도 다시 검사한다. 기존24조각/196608byte 등 상한 안에서20조각/25batch이며 source/key/table/journal/회계기는 추가하지 않았다.

원래 S1 Read intent/COMMIT·권한 상실·stale CAS·불변 Raw/Gap·API/archive/headACK·ACK 유실·동시 중복·재전송·keyless 재시작을 재사용한다. 비영 Credit hold를 ACK나 원문 해제 표지로 정리하지 않는다. 부분 설치/읽기는 원래 resource와 process pin을 역순 정리하며 실패 Read를 다시 수행하지 않는다. 기존 graph의 완료된 owner close가 닫힌 native FD에 다시 접근하던 부분도 멱등 처리했다. foreign thread/fork가 owner 정리를 소비할 수는 없다.

`release_callback_returned`는 같은 공개 callback 반환 표지일 뿐 물리 반환이 아니다. `backing_identity_verified`·`process_birth_verified`·`complete_GPU_inventory`·`physical_authority`·`accounting_eligible`는 고정 false다. 원문/서명/ACK·pidfd 보유·빈 미해결 목록이나 모든 관측 callback 종료만으로 이를 켜지 않는다.

## 실제 Spark와 로컬 증거

동일 승인 전용 Spark/helper의 UID·권한·부팅·driver·22prefix 및 세 공개 함수의 정확한 core/nvidia 소속을 읽기22명령으로 대조했다. 이전22hook 대비 임시6hook 증가, 총28link·44map/value542,968byte(커널 overhead 제외)·FD131(기존102보다29 증가, own pidfd1 포함)다. 새 capability·상주 observer·노드/RBAC/서비스 설정은 없다. 새 hook도 같은 승인 공개 DMA-BUF/기존 typed 범위이며 주소/FD 내용은 출력하지 않는다.

GPU FD를 열기 전에 원래 process pidfd와 observer를 준비하고, 등록 이후 arm한 다음 자기16KiB NO_MAP·export/dup/import를 실행했다. **buffer birth1→실제 get1→같은 import/native slot11→SGT/DMA**, 같은 buffer release callback 반환을 확인했다. native13/참조5·기존 typed5세대·28link/miss0·실제30program load·current516·자기Root2 단회 Free·export FD 정리·FD 집합 복원·cleanup 오류0·실제 단계22명령exit0다. contiguous-page 실제 생성은0이다.

23개 최신 component body를 사적 메모리에서만 실행했다. 임시 hook/메모리/FD의 실제 커널 효과는 있었으나 지속 host/OS/driver/RBAC/서비스/제품 설치/제품DB·DB35 변경0·보존22prefix 불변이다. GPU VA/channel/kernel·reset·GUI/서비스 종료도 하지 않았다. **whole 설치·원래 live 제품 source/S1·전체 FD/VMA/위임 custody·사용자 process birth·완전 GPU/physical/fence·GPU 비영 중앙 정산/다중노드 수용은 아니다.**

같은 실제 원문을 새 interpreter2회 LOCAL TEST scope/서명으로 재생·재조립했다. 최초 wrapper의 가짜 group77과 실제 Raw group의 불일치는 정상 거절됐으며 로그를 보존했다. 수정 wrapper는 원문을 바꾸지 않고 실제 원문의 group/epoch를 로컬 labels로 사용한다. 이를 live source/권한 재검증으로 해석하지 않는다. offline wheel328/76source·3명령exit0 및 기존40개 프로그램의 HEAD 대비 byte 동일도 대조했다.

## 검증·보존·다음

최종 고정 source1867 관련49파일 **1853수집/실행/통과·신규64 포함·실패/오류/skip0**, disjoint464/463/463/463의 terminal/JUnit/node ID/전후SHA를 대조한다. 정적6/관련4명령과 warning·audit/hash는 [봉인 증거](../evidence/original-buffer-custody-2026-10-19.json)를 따른다. **전체776파일23909건은 수집만·최신 전수 실행0**이다. 준비 시험 수는 가산하지 않는다.

초기 TEST map 초기화 누락17실패·실제 counter 키의 스택 alias로4실패·TEST의 compact method/bool 이름 충돌58실패/8오류, 타입 선언과 초기 wrapper group 거절을 보존/수정했다. 최종 생산 byte는 실제23body·wheel과 같으며, 검토 중 새 소스의 시험으로 과거 통과를 대신하지 않는다. SQL001..062/uv.lock/원본11/동결45/옛 Raw137·서명·22prefix·DB35/Unknown180/source196/oldGap/Credit/slot을 보존한다. 자기 pytest/fixture PG 잔여·검토/커밋/main clean은 같은 root 기록을 따른다.

**다음 개발·시험 P1-O3/R2-A:** 실제 FD/VMA 참조 수명을 dup/close·fork/shared table·SCM_RIGHTS/위임·프로세스 재사용/재시작까지 닫고, 사용자 실행의 원래 process birth와 source/S1/current에 직접 결속한다. 관측 worker pin이나 DMA-BUF callback을 사용자 source로 승격하지 않는다. 다른 constructor·MIG·독립 allocation/end/fence·pool/firmware 지연 완료도 필요하다. 이후 실제 사용자GPU/LWS·기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수**로 닫는다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·새source 우회·선택 기능 확대는 없다.
