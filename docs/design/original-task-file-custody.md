# v0.784 — 원래 task·파일·typed 세대의 단일 수집 창

P1-O3/R2-A의 [task 초기 기동](original-kernel-task-generations.md)과 [파일 세대](original-file-description-custody.md)를 기존 원래 native seal에서 통합했다. 명시 profile `runtime-original-rm-task-file-custody/v1` / mode `rm-native-task-file-custody`이며 기본 프로파일은 바꾸지 않는다. 파일 생성자와 import 호출자의 원래 task 세대를 각각 보존한다. 기존 actor/S1 Read intent→Raw COMMIT→decode/current·archive/headACK·유실/재전송/재시작과 중앙 usage/release·원장·Credit을 재사용하며 새 source/key/journal/표/회계기0이다.

## 결속 계약과 실패 경계

기존 공개 task_struct/file BTF reader와 같은 원래 task pointer·정확한 start_boottime ns를 재사용한다. private pointer는 map key에만 남고 원문에 나오지 않는다. 파일 birth/get 진입·반환에서 동일 task의 원래 생성 ordinal을 다시 확인하며 48byte callback frame의 기존 빈 마지막8byte에 ordinal을 보유한다. 원래 buffer/file 생성 성공 후 별도 append-only1025×4byte safe lane에 생성자 ordinal을 CAS0으로 발행한다. 같은 file pointer를 재사용해도 기존 file/buffer 두 callback 완료와 기존 native/typed 세대 CAS가 먼저 충족되어야 하고, 각 세대의 생성자 행은 덮어쓰지 않는다.

native 진입·반환도 같은 task map을 사용한다. typed 자원·원래 import slot·실제 dma_buf_get·공개 file 객체는 기존 직접 연결을 유지한다. numeric PID/FD/inode join이나 늦은 snapshot 채택이 아니며 관측 이전/미관측 task는 파일 생성자로 채택하지 않는다. 원래 task 객체/시각/행/ordinal의 교체, 부분 발행·없는 생성자·orphan tail·CAS 충돌·누락/포화는 Gap이다. task의 원래 생성 map을 별도 상시 observer나 제품 권위로 복제하지 않는다.

기존 worker-only buffer/file decoder의 호출자 조건은 기본 경로에 그대로 남긴다. 통합 decoder에서만 같은 세 frame의 원래 native 전체와 정확히 일치하는 task inventory를 넘겨 파일/버퍼와 해석한다. 생성자와 import 호출자가 다르면 두 세대를 보존하고 `same_creator_task=false`로 표시한다. 서로 다른 두 신원을 성공적으로 보존해도 그 사이 dup/fork/shared table·SCM_RIGHTS·VMA의 전체 사건 계보나 전달 수명 종료가 증명된 것은 아니다.

새 긍정은 **task 생성 → 같은 native 호출·파일 생성·원래 import/typed 세대**의 관측 관계다. `user_process_bound`, `complete_FD_VMA_history`, `delegation_closed`, `complete_GPU_inventory`, `physical_authority`, `accounting_eligible`는 고정 false다. file/typed release callback 반환은 독립 backing End/fence·firmware 지연 완료나 GPU 물리 반환과 구분한다. 같은 PID·비어 있는 FD·404·Pod 종료·ACK·quiet는 이를 대신하지 않는다.

## 원래 수명·한도·전달

관측 worker의 기존 pidfd/current pin과 actor thread 소유권을 유지하며 사용자 호출자와 혼동하지 않는다. graph native 생성 지점을 선택적으로 확장해 기존 정확한 `_AllocationTrace` 또는 `_TaskNative`만 허용한다. 공개 task layout은 설치 전에 확인한다. 같은 창의 모든 원래 link/FD/map identity와 권한을 재검사하고 단회 arm/seal/read 및 역순 Owned cleanup을 유지한다. 중복 enter가 살아 있는 수집 창을 닫지 못하도록 자원 생성 이전 guard를 둔다. 부분 설치·creator lane 읽기 실패·권한 상실은 재시도/재채택 없이 원래 Read/Raw/Gap과 정리를 남긴다.

native/task 각각256·자원 kind별1024 상한을 줄이지 않았다. 기존 file19frame81,228byte에 task safe5,248와 생성자4,100을 **하나의9,348byte extension**으로 추가해 총20frame90,576byte다. 전체 header/행/tail을 복사하며 사적 map을 열거하거나 깨끗한 tail을 합성하지 않는다. 기존 전송은 frame별 추정이 아니라 원래 서명 record 전체를 직렬화하여8,192byte씩 나눈다. 실제 및 TEST 원문은23조각/28batch로 기존24조각/196,608byte 상한 안에 들었다. 상한 확대나 새 transport/회계기0이다.

## 실제 Spark의 승인 범위·영향·결과

같은 승인 개발 Spark/helper의 현재 UID/부팅·kernel7.0.0-1019/driver580.178.04·공개 task 함수/BTF·권한과 보존22prefix를 읽기22명령으로 확인했다. 기존 file30hook에 wake1을 합친 임시31hook·54map/value572,288byte(kernel overhead 제외)·관측FD150이며 이전 file141보다9FD 증가다. 구성은 native15 + typed5×18 + file15/8/8/8 + wake5 + pidfd1이다. 새 capability·상주 observer·지속 host/노드/RBAC/OS/driver/서비스/설치/제품DB·DB35 변경0이다.

최신33component body를 사적 메모리에서 실행하고 arm 뒤 자기 자식 하나만 fork했다. 자식은 상속한 원래 관측FD 복제본150개만 먼저 닫고 자기16KiB NO_MAP export/dup/import와 Root2 단회 Free를 수행했다. **초기 task1 → 같은 정확한 start ns → 파일 birth1 → 같은 task의 실제 get/import slot12 → typed5 → 같은 file/buffer callback 반환**을 확인했다. native14/참조5·첫 opaque FD 등록201/4 보존·31link/miss0·33program load·부모current561/자식32·정확한 자식 회수·부모/자식FD복원·정리 오류0·최종 actual22명령exit0다. contiguous-pages 실제0은 TEST 양성과 구분한다.

첫 private wrapper는 wake perf FD를 빠뜨려149를 기대했다가 실제150에서 **arm/GPU 이전** 설치 검사로 중단했다. 원래150FD/hook을 정상 정리하고 전후 current/host 불변을 확인했다. 기대값만 보정한 `actual-fixed`가 최종 성공이며 생산 byte/권한/hook 변화는 없다. 실패 원문도 보존하며 성공 횟수에 합산0이다.

실제 Raw를 두 새 interpreter에서 LOCAL TEST scope/서명으로 재해석·전달/재조립해 동일 byte를 확인했다. 첫 로컬 재생은 합성 cgroup77과 원래 file worker frame의 실제 group 불일치로 거절됐고, wrapper가 **변경하지 않은 원문**의 원래 group을 읽도록 보정했다. decoder 검사는 완화하지 않았다. 이 재생은 원래 live 제품 source/S1 인증이 아니며 실제 helper 자식은 원래 OCI 사용자 GPU/LWS 실행이 아니다.

## 검증과 잔여

고정 source1,896개에서 관련63파일 **2,057수집/실행/통과·신규44 포함·실패/오류/skip0·경고29**다. 258+257×7의 terminal/JUnit/동일 node ID 집합/전후SHA를 대조했다. 정적6exit0·offline wheel agent337/evidence79/server343source의3build/2import exit0·CPU wire/record ID와 기본40/native window4/buffer6/file8/초기wake1프로그램 byte 동일을 확인했다. **전체793파일24,184는 수집만·최신 전수 실행0**이며 RC가 고정되기 전 전체 통과를 주장하지 않는다.

사적 root `/tmp/gp784-task-file.qW9Rqt4T`의 원문249개·audit script SHA256 `18556093745cc869d69c6c9228816b866fffbf9df759ce53a074204996b0b7f6`·result `eba796d9f11ce4eff240ec77edde582740ff537da17c97f009c2bc10cc7a852d`를 봉인했다. 이전 Raw347개·SQL001..062/uv.lock/원본11/동결45 불변·자기 시험/PG/helper 잔여0·DB35 I/O0이다. Unknown180/source196/oldGap/Credit/slot을 보존한다. [기계 판독 검증](../evidence/original-task-file-custody-2026-10-20.json)에 실제/로컬/TEST와 실패 준비를 구분했고, 검토·커밋·main clean은 같은 root의 review/postcommit 기록을 따른다.

초기 수집1오류(새 dataclass 주석의 tasks 이름 충돌), TEST import 실수17실패/53통과→같은 CPU70통과, integration41통과/조각 기대1실패, 타입9오류·import 정렬1오류를 보존했다. sandbox offline build는 읽기 전용 기존 cache에서 build 전 거절됐고 같은 고정 source를 정상 호스트의 새 목적지에서 offline 빌드했다. 준비 통과/실패는 최종에 합산하지 않는다. 실행 중 source 변경·시험 중단/재시작0이다.

**다음 개발·시험 P1-O3/R2-A:** 이 단일 원래 task/file/typed 창을 원래 GPUProcess/GPUDriverProcess의 보유 신원·namespace/cgroup·권한/current·source/S1에 직접 결속한다. 실제 OCI 사용자 생성/이동/재시작에서 관측 범위의 일치를 검증하고 PID나 관측 worker로 대체하지 않는다. 지원 FD-export 제한·dup/fork/shared table·SCM queue/위임·VMA의 누락/경쟁/재시작·다른 constructor/MIG·완전 지원 inventory/독립 allocation/end/fence·pool/firmware 지연 완료·원래 live source 실제 수용은 잔여다. 이후 같은 사용자GPU/LWS의 기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수**로 닫는다. 같은 승인/ALL3/OS 반복·Unknown 소급·새 source/project 우회·선택 기능 확장0·**첫 배포판 미완료**다.
