# v0.824 — 비정상 종료의 관측 누락 없이 같은 Raw 한도 유지

기준 `7ba1818`/schema062. [검증](../evidence/compact-original-queue-capture-2026-10-21.json) · [현재 상태](status.md) · [기존 계약](original-control-queue-receipt.md).

P1-O3/R2-A의 실제 pending exit86을 기존 native/GSP 수집에 연결하자, 정상 종료에서는 드러나지 않았던 **native 밖 이벤트512 한도**와 **파생 TX/RX 뷰384 한도**가 드러났다. 574개를 기록하려던 v1 원문은 sticky Gap으로 보존했다. 이를 성공으로 바꾸거나 관측을 버리지 않고, 같은 전송 공간의 명시 v2로 보정했다. 첫 배포판·물리 backend 적격화 완료가 아니다.

## 닫힌 형식·기존 원문 보존

- 새 profile `runtime-original-rm-control-queue-1024/v2`, mode `rm-native-task-control-queue-1024-v2`만 압축 형식을 선택한다. 기존 v1/다른 mode·서명·Raw·Gap과 기본 선택은 그대로다. 길이 추측·자동 fallback·옛 Gap의 새 epoch 소급 복구는 없다.
- mixed 표는512×8에서1024×4로 바뀌지만 **4096byte 그대로**다. uint32에 task ID1..256을 bits0..8, 종류1/2/4/8을 bits9..12, 관측 queue ordinal0..128을 bits13..20에 넣는다. 상위11bit는0이다. 종류별 queue 유무·현재 원래 task·범위·tail·전후 head·현재성은 모두 검사한다.
- 예약은 기존 atomic counter를 재사용하고 원래 slot만 단회 게시한다.1025번째는 counter/오류를 남기는 sticky Gap이지 wrap·eviction·중복 덮기·이벤트 생략이 아니다. 원래 native/copy clock·native1024/task256/bound copy384/receipt128 한도는 바꾸지 않는다.
- v2는 mixed 전부를 검증한 뒤 bound-copy를 기존 strict decoder로 해석하고, 검증한 **전체 TX/RX entry**를 불변 파생 뷰에 붙인다. 실제386개의 entry를 기존384행 projection에 맞추려고 버리지 않는다. Raw를 재작성하거나 파생 뷰에 새 서명을 만들지 않는다.
- 기존 `entry/return/receipt` BPF3개는 `7ba1818`에서 독립 생성한 바이트와 같다. 새 형식은 explicit factory/type/map-layout pin을 사용하고, closed mode/profile·원래 actor/S1·v2 intent/v4 user cut·Create 전/Start 현재성 재검사를 기존 경로에 연결한다.
- Raw32frame/382240byte와 signed Raw 한도524288·기존 base64/chunk/archive/headACK·CAS/멱등·불변 Gap을 유지한다. 중앙 usage/release·원장·Credit·SQL 변경은 없다. 권위 flag는 모두 false다.

hook46/map76/관측FD217·명목 map-value997160byte는 같다. 새4byte ARRAY slot의 커널8byte 정렬 때문에 실제 배열 저장 공간은 약4096byte 추가될 수 있다. 이를 명목 value 합이나 전체 커널 메모리와 혼동하지 않는다. 기존 자기 cgroup2GiB/pids64 범위에서 실제 verifier/load를 수행했고 새 hook·capability·RBAC·host 설치/설정은0이다.

## 실제 Spark 결과

같은 승인 cluster/node/helper UID·boot·현재 subject/exec 권한·driver580.178.04·kernel7.0.0-1019-nvidia·module SHA `b6ec4003`·CUDA library·기존22prefix를 직전/직후 대조했다. source92모듈은 메모리 overlay다. 새 capsule/제품 image의 설치·수용이 아니다.

GPU 전 원래 pidfd와 native0 cut을 보유한 UID65532·capability0·NoNewPrivs1 자기 자식만 실행했다. 기존 fixture의 context/stream·명시적16KiB memset을 대기시키고 pending event600을 확인한 뒤 자식이 exit86했다. 정상 CUDA memory/context 정리 반환을 관측한 것은 아니다. 다른 PID 신호·timeout kill·OS/driver 변경·업무 source/Unknown/Credit/slot/정산 쓰기는0이다.

새 원문은 **native283/task4·bound copy148·unbound574(TX193/RX193/poll188)·receipt74·control 응답 metadata27**을 보존했다. private Raw file+directory fsync ACK **뒤에만** 해석했고 decode 오류·native sticky error·probe miss·자기 정리 오류0이다. 자기 cgroup 제거/부모 controls·siblings·FD집합 복원을 확인했다.

**미해결621·native reference4/퇴역 확정0은 그대로다.** private-file34개 정리 반환이나 응답 metadata27은 전체 Unix FD/위임·firmware Root-Free 완료·물리 반환/fence가 아니다. 관측 queue1개도 출생/재사용 배제가 인증된 queue 세대가 아니다. private fsync ACK/이 실제 primitive는 제품 source/S1·중앙 ACK·GPU/LWS 비영 정산 수용을 대체하지 않는다. 기존 Unknown을 재조회하거나 해제하지 않았다.

먼저 실행한 v1은 같은283 native/574 mixed에서512개를 넘겨 Gap이었다. 그 원문·오류·자기 정리 결과는 별도 `/tmp/gp824-exit-capture.Dr8ii5sx`에 보존한다. 새 v2의 다른 prospective capture를 옛 원문의 보완분으로 합치지 않는다.

## 최종 시험·offline 빌드·보존

고정 source2067 SHA `6f3284cc`에서 **관련451건 선택·수집·실행·통과(신규89), 실패/오류/skip0**다. 관련17파일 계획 수집619 중 다른 기존 derived-mode 변형168은 이번 선택 실행에 포함하지 않았다.8개 literal shard의 원래 ID·1353 phase·JUnit·driver/pytest 종료·전후 source SHA를 대조했다. 한도1024/1025·384/385·512/513/574, 오염/형식 혼동·새 slot 소실·layout 변경·단회 read·실패/경쟁/철회/CAS/commit 불확실성·Create/Start·ACK 유실/keyless 재시작·비영 Credit 불변을 검사했다. 합성 kernel/OCI와 새 /tmp PG/API/archive는 실제 GPU 권위가 아니다.

**전체884파일26970은 수집만·전수 실행0**이다. 지난 소스의 전수를 새 녹색으로 표시하지 않는다. v823의 신규2와 이번 신규89를 서로 구분했다. 준비157통과·safe interpreter preview36통과·반복 통과는 최종451에 가산하지 않았다.

첫 개발 interpreter는 mode0775여서 원래 executable 검사가 거절했다. 독립 재현 뒤 정확한 자기 PID/argv/birth를 대조해 SIGINT로 종료하고 원문 및 teardown 예외도 보존했다. 다음 초기8shard는 source가 같았지만 private driver의 umask077 때문에 rootfs fixture의0755 디렉터리가0700이 되어360통과/91 setup 오류였다. 이 원인을077/022 양쪽에서 독립 재현하고 **기존 runbook과 같은 시험 umask022**로 최종451을 전부 새 실행했다. 제품 보호를 완화하지 않았다. 첫 wheel 준비의 uv cache 읽기 전용 거절도 build 전 실패로 분리했다.

lint/format/mypy10파일/diff와 설계·JSON 검증을 수행한다. agent373/evidence80/server343 source의 offline wheel3개는 내부 byte/SHA가 현재 source와 같고, 설치 없는 zip-wheel import1도 통과했다. 원격 설치·image/capsule 공급·rollout은0이다. 생산10/TEST10파일 변경, 기존 base의 다른2047 source·SQL62·uv.lock·원본11·동결45·옛179/20/211/106봉인을 보존했다. DB35 시작/접속/migrate/신호0이다.

`/tmp/gp824-final.nnrtrQYJ`의 종료327자료와 이전 capture90자료는 audit `3f405ed7`/result `cca039e7`로 봉인했다. 이후 문서 검토·커밋 후 확인은 별도 결과에 기록하며 이 봉인을 덮지 않는다.

## 다음 필수 구현과 시험

**P1-O3/R2-A:** 이번 용량 보정과 bare exit/census를 반복하지 않는다. 원래 Root/client·private-file 세대를 **대상별 close/deferred 구간과 typed firmware Root-Free 응답**에 연결한다. 현재 같은 module의 `nvidia_close_callback/nvidia_close_deferred/nvidia_close`는 symbol/ftrace 목록에 각각1개, `nvidia_ctl_close`는0개였다. 읽기 전용 후보 확인일 뿐 등록/부착 성공·적격화가 아니며 새 hook0이다. 현재성/정확한 공개 ABI·원래 세대·실패/경쟁/재시작·새 영향 범위를 확인한 뒤 구현한다. callback 반환이나 공개 소스의 기본 설정만으로 전체 deferred/firmware 완료를 추정하지 않는다.

exact580 적격 inventory/physical backend·원래 실제 source/S1/current/내구 Raw/archive/headACK·선행 witness·독립 allocation/end/fence/전체 FD-VMA → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 실제 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수는 남는다. 새 전역 queue birth/heap0·관련 없는 kernel client 부재나 선택 기능을 추가하지 않는다. **첫 배포판 미완료**다.
