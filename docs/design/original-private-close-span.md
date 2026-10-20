# v0.825 — 원래 private-file 세대의 공개 close 구간

후속 v0.826의 [원래 외부 close·Root 연결](original-outer-close-root.md)과 [검증](../evidence/original-outer-close-root-2026-10-21.json)이 현재 상태다. 아래 v1 Raw/12관측·22미관측/시험 이력은 수정하지 않는다. 새 v2는 원래 file/private 쌍으로 외부34개와 Root1/2를 관측했지만 typed firmware 완료/물리 반환 수용은 아직 아니다.

기준 `3141f54`/schema062. [현재 상태](status.md) · [검증 기록](../evidence/original-private-close-span-2026-10-21.json) · [기존 원문 계약](compact-original-queue-capture.md).

P1-O3/R2-A의 대상별 정리 연결을 구현한다. 이미 승인된 개발 Spark/helper에서 `nvidia_close_callback`·`nvidia_close_deferred`의 entry/return 및 기존 비교 함수의 비활성 등록 6건이 모두 성공했다. 함수 목록 존재와 실제 등록 가능 여부를 구분했다. 그 뒤 공개 callback 2개만 기존 수집에 추가했다. 새로운 capability/RBAC·드라이버/OS 변경·설치·회계기는 없다.

## 구현 계약

- 명시 profile `runtime-original-rm-private-close-span-1024/v1`, mode `rm-native-task-private-close-span-1024`다. 기본 선택과 옛 profile/서명/Raw/Gap은 보존하며, 옛 미관측을 새 관측으로 소급 채우지 않는다. 장시간의 모든 사용자 실행에 이 유한 진단을 새 필수 조건으로 강제하지 않는다.
- 성공한 원래 open에서 이미 관측한 live `nvlfp` 세대만 선택한다. callback 인자0은 기존 private HASH의 key로만 쓰고 역참조하거나 원문에 내보내지 않는다. 다른 작업자가 호출해도 원래 세대를 유지하며 숫자 FD·PID·시간/timeout·늦은 census로 새 세대를 채택하지 않는다.
- 같은 원래 native epoch/stamp·admission/seal을 사용한다. callback 진입 시 append-only private ordinal을 worker별 private map에 저장하고, close 행을 CAS 0→1로 게시한다. 반환은 같은 worker의 저장 ordinal과 원래 private 행의 final-free-return phase27을 검사하고 CAS 1→3으로 게시한다. **반환에서 주소 HASH를 다시 선택하지 않으므로**, 이전 callback 반환 전에 같은 주소에 새 open이 생겨도 새 세대로 바뀌지 않는다.
- 관측 중 중첩 foreign callback도 sticky Gap이다. 그 반환을 선택된 바깥 호출의 반환으로 잘못 채택하지 않는다. 다른 worker 반환은 원래 span을 완료하지 않으며, 중복 선택/경쟁·map 연산 실패·범위/clock 오류는 원래 sticky Gap으로 남긴다. 재귀·유실·부분 상태를 추측 복구하지 않는다.
- 표는 private 세대64개에 대응하는16byte 행64개, counters32byte 전후 복사다. phase/진입·반환 clock/phase27 관측 표시만 내보낸다. 모든 clock·빈 행·범위·pending·원래 private 정리·현재성을 검증한다. callback은 void 함수이므로 임의 반환값을 RM 성공 코드로 해석하지 않는다.
- 기존 actor/S1의 Ready→원래 사용자 cut→Create/Start 현재성→Read/Raw COMMIT→해석·outbox/archive/headACK·재전송·keyless 복구를 재사용한다. LOCAL 실패/경쟁/응답 유실·불변 Gap과 비영 Credit 보존을 시험한다. 새 source/키/DB table/중복 회계기는 없다. 모든 firmware/physical/accounting 권위 flag는 false다.

처음의48link 전송은 Ready/End가8192byte를 넘는데 Raw만 분할하던 기존 경로가 거절했다. 새 mode 전용 `gsp-diagnostic-chunks-v3`로 Ready/End도 분할한다. **조각8192byte·Raw524288byte·단일 외부 관측 크기·원래 서명/CAS/중앙 회계는 유지**하며 옛 v1/v2 계약은 바꾸지 않는다. 새 metadata record는 최대16384byte/2조각, session은 Begin/Read/Cleanup 각1 + Ready/End 각2 + Raw최대64 = 최대71행이다. 전체 canonical bytes/SHA/원래 서명·동일 session/schema·native FSM 검증 전에는 Ready/End를 진행시키지 않는다. 부분 조각의 transport head ACK는 native 완료가 아니다. 기존 서버 prefix 검증/동일 archive/outbox를 사용하고 SQL 변경은 없다.

추가 효과는 공개 hook2·map4·FD10, 명목 map-value1632byte다. 총48hook/80map/227FD·명목998792byte다. hash/커널 구조·ARRAY 정렬 공간은 이 명목 합과 다르다. 기존 자기 cgroup2GiB/pids64 범위에서 verifier/load했다. Raw34frame383328byte이며 signed Raw 한도524288을 올리지 않는다. 새 S1 mode도 v2 intent/v4 원래 사용자 cut에 연결한다.

## 실제 Spark 결과와 정확한 미완료

같은 cluster/node/helper UID·subject·exec 권한·boot·580.178.04 module SHA `b6ec4003`·CUDA library SHA `b11359b0`·기존22prefix를 전후 대조했다. source95모듈의 메모리 overlay이며 제품 설치/rollout/source/S1 수용이 아니다. GPU 전 원래 pidfd/native0 cut을 보유한 UID65532/capability0/NoNewPrivs1 자기 자식의16KiB pending memset 후 exit86만 실행했다.

원래 native283/task4, private-file34 정리 반환을 유지하면서 **close span12개 모두 진입·반환**, 세대3/4/5/6/7/8/20/25/31/32/33/34를 관측했다. **22세대는 원래 close 진입 미관측**이다. Root 생성 호출1/4의 원래 source/clientOSInfo private 세대1/2도 이12개에 없다. 이 공백은 성공으로 채우지 않았다. exact580 소스의 `nvidia_close`는 control-device이면 별도 `nvidia_ctl_close`로 가고 그 경로도 `rm_cleanup_file_private`/final-free를 수행한다. 이 분기는 관측 분포를 설명하는 다음 구현 근거이며, 이번 Raw 자체가22개의 inode 종류나 모든 분기를 인증했다는 뜻은 아니다.

unbound574·bound copy148·receipt74·control 응답 metadata27·기존 미해결621·native reference4/퇴역 확정0은 그대로다. 추가 close 미해결은 진입 미관측22개와 typed firmware Root-Free 미결속12개다. clock domain이 다른 표의 시각을 합치거나 서로 다른 capture를 보완 증거로 합산하지 않는다. private final-free/close 반환·자식 exit·ACK는 전체 Unix FD/위임·firmware 완료·물리 반환/fence·GPU/LWS 비영 정산이 아니다.

private Raw의 **전체 unqualified Scope와34frame·48link**를 file+directory fsync하고 ACK한 뒤에만 live 원래 scope/current로 해석했다. decode/sticky error/probe miss·자기 정리 오류0이다. 자기 FD집합/cgroup/부모 controls/siblings를 원복했다. 이후 원문만의 독립 구조 재생은 live 현재성이나 제품 source 인증이 아니다. 원래 업무 Unknown/Credit/slot/정산 및 DB35 시작/접속/migrate/신호는0이다.

## 시험 및 다음 티켓

고정 source2074 SHA `baa2073b`의 최초554 후보는 완료된 녹색 회귀가 아니다. 계획722 중554를 선택했고, 독립 전송 실패 재현 뒤 exact PID/birth/argv를 확인한 자기 시험에만 SIGINT를 보냈다. 원래 **완료 call381통과/8실패**와 미완료·종료를 보존했다. 시간/조용함에 따른 중단은 아니다. 당시 전체888파일27073도 수집만이다.

전송 보정 source2075 SHA `acca73e6`에서 **관련28파일 계획878 중710을 수집·실행, 709통과/TEST1실패·오류/skip0**으로 끝냈다. 파생 사용자 window는 새 close 및 기존 compact v2 변형을 선택했고 다른 기존 변형168은 제외했다. 원래8driver의 literal ID·2130 phase·JUnit·종료·전후 source를 대조했다. 실패는 v3의4행에 옛3행을 기대한 공통 TEST 상수 두 곳이다.

원래710 종료 후 **TEST1파일만** 보정했다. source2075 SHA `0bcd9fcd`에서 다른2074파일/제품13파일은 같고, **두 영향 파일15건 수집·실행·통과/실패·오류·skip0**다. 원래 실패 literal ID와 옛 사용자 window 변형도 재실행했고45 phase·JUnit·4driver 종료를 감사했다. 신규 수집 증가128은 제품 회귀710에 포함된 범위이며 소스/반복 결과를 합산하지 않는다. **최종 source의710 전부가 한 실행에서 녹색이라고 표시하지 않는다. 전체889파일27098은 최종 source에서도 수집만·전수 실행0**이다.

초기 프로그램/decoder 준비21통과/10실패 뒤31통과, restricted 환경16통과/18 setup 오류, 전송 보정 전 준비52통과/8실패, 새 metadata 회귀25통과와 이후 준비16통과/TEST1실패를 분리했다. 제품 보호를 완화하지 않았다. 마지막 private 보고기의 hook 인자명 오류는 pytest 수집 전4driver 종료·실행0으로 보존하고, 보고기만 고쳐 새 경로에서 위15건을 실행했다. 이 준비 결과는 최종 통과에 가산하지 않는다.

lint/format/mypy13/diff와 offline wheel3/source byte/import1이 통과했다. 실제95모듈은 전송·TEST 보정 전후 바이트가 동일해 GPU를 문서/전송 변경 때문에 반복하지 않았다. 생산13/TEST12파일이며 다른 기존2050 source·SQL62/uv.lock/원본11/동결45·옛327+Gap90자료를 보존했다. `/tmp/gp825-final.HSB0xjHd` 종료238자료/audit `0de8d051`/result `bd2d0ab8`과 이전 후보244자료를 대조했다. 이후 문서 검토·커밋/clean 확인은 별도 기록하며 봉인을 덮지 않는다. 설치/rollout·DB35 접근은0이다.

**다음 P1-O3/R2-A:** 공개 `nvidia_close`의 원래 `struct file*`/검증된 private-data 연결로 control 분기와 대상별 Root 세대1/2를 먼저 포괄한다. 외부 close 반환0만으로 deferred 완료를 확정하지 않고, 기존 private-free/이번 callback span·typed firmware Root-Free의 원래 allocation generation/queue·요청/응답·consumer/status를 결속한다. protected 함수의 임의 offset 부착·새 전역 queue/heap 완전 관측 조건은 만들지 않는다. 다음 후보의 비활성 등록 결과와 active 구현/실제 수용은 구분한다.

공개 `nvidia_close`의 자기 PID 비활성 entry/return 등록2건은 같은 module/current에서 성공하고 FD를 모두 닫았다. 이 후보에는 아직 active hook/원래 Root 결속 구현·실제 수용이 없다.

이어서 exact580 적격 backend·원래 source/S1/current/내구 Raw/archive/headACK·선행 witness·독립 allocation/end/fence/전체 FD-VMA → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 실제 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수다. 완료 OS/ALL 거절·bare exit/census 반복이나 선택 UI/부가 기능으로 첫 배포판 종료를 미루지 않는다. **첫 배포판 미완료**다.
