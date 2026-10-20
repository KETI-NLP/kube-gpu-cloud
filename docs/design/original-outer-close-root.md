# v0.826 — 원래 file/private 세대의 외부 close와 Root 결속

후속 v0.827의 [원래 close-bound Root-Free](original-close-bound-root-free.md)와 [검증](../evidence/original-close-bound-root-free-2026-10-21.json)이 최신 상태다. 아래 v2 원문/시험 이력은 변경하지 않는다. 새 shared 관측은 Root4/private2의 typed pair/consumer를 관측했지만 추가 표의 별도 live/source·product S1·물리/정산 수용은 아직 아니다.

기준 `1ba8a1f`/schema062. [현재 상태](status.md) · [검증 기록](../evidence/original-outer-close-root-2026-10-21.json) · [이전 callback 계약](original-private-close-span.md).

P1-O3/R2-A에서 빠져 있던 control-Root의 원래 private-file 세대를 공개 `nvidia_close` entry/return에 연결했다. 기존 승인 개발 Spark/helper에서 권한·영향·UID/boot/module을 먼저 대조했고, 같은 승인 안에서 실행했다. 추가 승인 대기·RBAC/capability 확장·host 설치·OS/driver 변경·새 회계기는 없다. 이 증분은 실제 firmware 완료/물리 반환 수용을 완료했다는 뜻이 아니다.

## 원래 신원과 내구 경로

명시 profile은 `runtime-original-rm-private-close-span-1024/v2`, mode는 `rm-native-task-private-close-span-1024-v2`다. 기본 선택을 바꾸거나 v1 실패 때 자동 전환하지 않는다. 원래 성공한 open이 보유한 `struct file*`와 private 세대를 **둘 다** 검사한다. 검증된 public BTF의 `file.private_data` offset24에서8byte를 읽어 기존 live private HASH를 선택하고, 그 행에 저장된 원래 file 주소도 비교한다. foreign 호출에서도 이8byte 선택 읽기가 발생할 수 있으나 주소는 private map 안에서만 사용한다. 숫자 FD/PID·시각·늦은 census로 세대를 채택하거나 pointer를 원문/로그에 내보내지 않는다.

진입에서 private ordinal을 worker별 map에 저장하고 CAS로 span을 게시한다. 반환은 저장 ordinal의 append-only 원래 행을 검사한다. `file.private_data`나 주소 HASH를 다시 선택하지 않으므로 final-free 뒤 주소 재사용에도 다른 세대로 바뀌지 않는다. foreign alias·누락/중첩/중복·경쟁·map 오류는 sticky Gap이며 조용히 복구하지 않는다. 내부 callback과 외부 close는 다른 map이어서 정상적인 중첩은 허용한다.

외부 `nvidia_close`는 deferred cleanup을 queue한 뒤에도0을 반환할 수 있다. 따라서 반환 시 원래 private 행의 phase3/7/27과 실제 signed int close status를 그대로 보존한다. 이후 phase27이 관측돼도 앞선 반환 스냅샷을 소급 수정하지 않는다. private phase27·close status0 모두 firmware RPC status나 GPU 완료가 아니다. control 분기에 내부 callback이 없다는 이유만으로 Root의 외부 close를 부정하지도 않는다. 원래 callback의 미관측 기록은 그대로 남긴다.

외부 표는64세대×8byte다. 첫 u32의 네 byte는 phase(1/3), 진입 clock, 반환 clock, 반환 시 private phase이고 둘째 u32는 close status다. counters32byte를 전후 복사한다. entry/return 전역 clock은 이 표 안에서1..128이며 내부/private/native의 다른 clock domain과 합치지 않는다. 빈 행·부분 반환·범위·순서·단조성·현재성과 원래 private 증거를 검사한다. 새 v2의 Raw36frame383904byte,50hook/84map/237FD·명목 map value999912byte다. 추가2hook/4map/10FD·1120byte이며 커널/hash/ARRAY overhead는 이 명목 합에 포함하지 않는다.

기존 actor/S1 Ready→원래 사용자 cut→Create/Start 현재성→Read→**Raw COMMIT 뒤 해석**→outbox/archive/headACK·재전송·keyless 재시작을 재사용한다. 기존 v3 metadata 분할은 닫힌 두 close mode에만 적용한다. chunk8192byte·signed Raw524288byte·metadata16384byte·session71행 상한과 옛 v1/v2·서명/CAS·현재 권한·중앙 usage/release/원장/Credit을 유지한다. 부분 transport ACK는 native 완료가 아니다. SQL/DB table·새 source/키·중복 회계기는 없다. v1 BPF entry1232byte/return1192byte의 원래 golden bytes도 보존한다.

## 실제 Spark 관측과 한계

같은 cluster/node/helper UID·subject·exec 권한·boot `740756ad…`·580.178.04 module SHA `b6ec4003…`·CUDA library SHA `b11359b0…`·기존22prefix를 전후 대조했다. source96모듈 메모리 overlay이며 제품 설치/rollout/source/S1 승격이 아니다. GPU 전 원래 pidfd/native0 cut을 보유한 UID65532/capability0/NoNewPrivs1 자기 자식의16KiB pending memset 후 의도적 exit86만 수행했다. 정상 CUDA cleanup 시험으로 표시하지 않는다.

**private34세대 모두 외부 close 진입·반환**을 관측했다. 실제 반환은 모두 status0/private phase27이다. 원래 Root 생성호출1은 source/client private1, 호출4는 private2에 결속됐고 두 Root 모두 source/client 외부 반환이 관측됐다. 이전 callback12/미관측22는 그대로다. 이 새 관측이 과거 v1 Raw/Gap의22개 공백을 수정하지 않으며,22개 모두의 inode 분기를 인증하지도 않는다. deferred/cross-worker/phase3·7은 LOCAL 시험의 검증 범위이고 실제 이번34개가 deferred였다는 주장은 없다.

native283/task4·bound copy148/unbound574·receipt74/control metadata27·기존 미해결621·native reference4/퇴역0을 유지한다. 외부34개에도 typed firmware Root-Free 응답 미결속을 명시한다. Root의 전체 FD alias/외부 위임/GPU fence 미해결도 남아 있다. private final-free·close 반환·exit86·ACK를 독립 allocation/end/fence·전체 FD-VMA·GPU/LWS 비영 정산 증거로 쓰지 않는다.

전체 unqualified Scope와50link/36frame의 원문을 private file+directory fsync/ACK한 뒤 live 원래 current로 해석했다. 원문 SHA `9b934538e70ff6955866954e9e47c070f9780c618404c2e33644505b5690b463`, decode/sticky/probe miss·자기 정리 오류0이다. 자기 자식은 원래 waitpid86으로 회수했고 FD집합/cgroup/부모 controls/siblings를 원복했다. 이후 동일 원문의 구조 재생은 live 현재성/제품 source 인증이 아니다. 원래 업무 Unknown/Credit/slot/정산 쓰기와 DB35 시작/접속/migrate/신호0이다.

## 검증 기록과 다음 필수 구현

최종 고정 source2080 SHA `6179e3ad8ac33f53b1dd4dbbd50cde25c9c76712508345067f81b74410097fc4`를 사용한다. 관련33파일 계획1017 중 기존 다른 derived 변형168을 제외해849를 선택·수집·실행했고 **849통과/실패·오류·skip0**이다. literal ID/2547 setup·call·teardown/JUnit/8driver exit0·전후 source와 새 /tmp PG pidfile 잔여0을 대조했다. 종료204자료/audit `fea29e17`/result `fc507377`이며 이전238+244/327+Gap90자료도 대조했다. 준비 program/decoder46통과 및 capture/metadata76통과는 최종 회귀에 합산하지 않는다. 초기 TEST syntax 오타는 수집 전 오류·실행0으로 분리한다. 전체893파일27234는 **수집만·전수 실행0**이다.

정적4검사/mypy11파일과 offline wheel3/source byte/import1을 확인했다. 설치/rollout0이며 마지막 제품 image718 관측을 새 현재 상태로 표시하지 않는다. 변경은 생산11/TEST12파일이며 이전2075 source 중2057파일, SQL001..062/uv.lock/원본11/동결45·옛 Raw/Gap/봉인을 보존한다. private 증거 root는 `/tmp/gp826-outer.vfYcL4ib`다.

**다음 P1-O3/R2-A:** 이번 원래 Root/private close 구간에 typed firmware Root-Free 요청·기대 응답·consumer/status를 원래 allocation generation으로 결속한다. 단순 시간/sequence·숫자 handle만으로 unbound RPC를 뒤늦게 채택하거나 외부 반환0을 firmware 성공으로 쓰지 않는다. 기존 유한 Raw 한도 안에서 계약·실패/경쟁/재시작 시험과 실제 관측을 한 묶음으로 구현한다. protected 임의 offset 부착·모든 전역 queue/heap 완전성이라는 새 조건은 만들지 않는다.

이어서 exact580 적격 backend·원래 source/S1/current/내구 Raw/archive/headACK·선행 witness·독립 allocation/end/fence/전체 FD-VMA → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 실제 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수다. 완료 OS/ALL 거절·bare 진단을 반복하거나 선택 기능을 추가해 종료를 미루지 않는다. **첫 배포판 미완료**다.
