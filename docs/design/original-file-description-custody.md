# v0.782 — 원래 DMA-BUF 파일 객체 세대의 생성·조회·종료 결속

P1-O3/R2-A에서 [기존 버퍼 birth/lookup](original-buffer-custody.md)을 원래 공개 `dma_buf.file` 객체와 직접 연결했다. 숫자 FD·inode·두 snapshot의 일치를 파일 description 신원으로 사용하지 않는다. 기존 native/typed 세대·원래 actor/S1·Raw COMMIT·current·archive/headACK·중앙 usage/release/원장/Credit을 재사용한다. 사용자 전체 process birth/위임·완전 GPU inventory·독립 physical/fence와 첫 배포판은 아직 미완료다.

## 계약과 구현

명시 profile `runtime-original-rm-file-custody/v1` / mode `rm-native-file-custody`다. 기존 mode를 바꾸거나 자동 활성화하지 않는다. 기존 public BTF reader에 새 opt-in 선언 검사를 추가했다. 실제 현재 커널의 dma_buf232byte/16개 member·file field offset8·struct file184byte로 향하는 pointer type을 검증하고, 바뀐 선언·중복/잘못된 type·누락/읽기 실패에는 offset을 추측하지 않는다. 원래 root-owned/NOFOLLOW/상한64MiB·전후 stat/current 검사는 그대로다. BTF 해석의 transient 사용자 메모리와 읽기 비용은 별도이며 map value 비용에 포함하지 않는다.

성공한 원래 export 반환의 buffer ordinal을 파일에도 그대로 사용한다. 공개 file pointer8byte만 읽고 private driver/file 내용·FD payload는 읽지 않는다. buffer/file pointer는 사적 map key이며 Raw/보고에 내보내지 않는다. 새 생성은 같은 seal counter 안에서 buffer와 file CAS를 모두 발행한다. 파일 alias 충돌·실패/부분 발행은 오류/Gap이며 일부 성공 행을 지워 깨끗한 원문으로 만들지 않는다.

원래 import frame의 FD 인자·native slot/arg-copy/worker/class를 get 진입/반환에서 재검사한다. 실제 반환 buffer의 file pointer가 원래 파일 stamp와 같은지 검사한다. dup된 FD라도 원래 객체로 연결하며, 관측 이전 birth는 ordinal0 미해결을 유지한다. 나중 export로 소급 채택하지 않는다.

core `dma_buf_file_release(inode, file)`의 **두 번째 인자**를 원래 파일 key로 사용하고 진입/반환의 같은 stamp·safe phase0→3→11→27를 CAS로 확인한다. 반환값0만 성공 표지다. NVIDIA 내부 buffer callback은 원래 파일 callback의 반환 후에만 진행한다. 동일 pointer 재사용은 이전 같은 ordinal의 **파일 callback과 buffer callback 둘 다** 반환했을 때만 별도 ordinal로 허용한다. 살아 있는/부분 파일·교체된 반환·포화·seal 경쟁은 채택/리셋/재시도하지 않는다.

[Linux 공개 v7.0 구현](https://raw.githubusercontent.com/torvalds/linux/v7.0/drivers/dma-buf/dma-buf.c)에서 file callback과 dentry/exporter callback은 다른 단계다. 이 자료는 의미 참고이며 배포 kernel binary의 동일성이나 fence 증명으로 쓰지 않는다. 실제 대상은 현재 BTF/module/원래 핀·직접 hook/current를 별도 대조했다. callback 반환은 GPU backing 반환/firmware 지연 완료나 독립 fence가 아니다.

## 기존 원문·전달·정리 재사용

원래 native256/typed1024/buffer1024 상한을 유지한다. 파일 세대는 별도 회계 세대가 아니라 같은 buffer ordinal이며 새 source/key/table/journal/회계기는0이다. 새 Raw는19frame/81,228byte로 기존17frame에 파일 전후 header128byte와 전체 safe map4100byte만 더한다. 기존24조각 상한 안의21조각/26batch다. 이전 mode의 Raw와 서명은 그대로이고 기본40개/기존 buffer6개 프로그램 byte도 같다.

원래 S1 Read/Raw COMMIT **후** 해석과 최종 current, 원래 FD actor, stale CAS·부모 fork/current 상실·불변 Gap·단회 읽기/역순 정리 경로를 재사용한다. 같은 API/archive/headACK·ACK 유실·동시 중복·재전송·signer 없는 outbox/native key 없는 복구를 검증했다. Unknown180/source196/oldGap·Credit·호출 slot에 backfill/timeout/SQL 해제를 하지 않았다.

`file_release_callback_returned`는 관측한 callback 반환만 뜻한다. `process_birth_verified`, `delegation_closed`, `complete_GPU_inventory`, `physical_authority`, `accounting_eligible`는 고정 false다. 파일 세대가 닫혔다는 관측을 전체 사용자 thread/FD/VMA·SCM queue/위임 사건의 포괄성이나 물리 권위로 승격하지 않는다.

## 실제 Spark 범위

동일 승인 개발 Spark/helper의 UID·부팅·현재 권한·driver580.178.04/kernel7.0.0-1019·공개 함수 소속/BTF·보존22prefix를 읽기22명령으로 대조했다. 기존28hook에 file release entry/return2개를 추가한 임시30hook,44→48map, value542,968→558,396byte(+15,428, kernel overhead 제외),FD131→141이다. 새 capability·상주 observer·host/노드/RBAC/OS/driver/서비스/제품 설치/제품DB·DB35 변경0이다.

최신27component body를 사적 메모리에서만 실행했다. 원래 worker pidfd/observer를 GPU FD 이전에 보유하고 자기16KiB NO_MAP export/dup/import만 실행했다. **buffer/file birth1 → 실제 get1 → 같은 native import slot11 → SGT/DMA → 같은 file callback 반환 → 같은 NVIDIA buffer callback 반환**을 확인했다. native13/참조5/typed5·30link/miss0·32program load·current567·관측FD141·자기Root2 단회 Free·부모 FD 집합 복원·정리 오류0·실제22명령exit0다. contiguous-page 실제 생성은0이다.

원문81,228byte를 바꾸지 않고 두 새 interpreter의 LOCAL TEST scope/서명으로 재해석·재조립해 동일 byte를 확인했다. 이는 원래 제품 live source/S1 인증이 아니다. 실제 helper 자기 버퍼 검증은 사용자 GPU workload/LWS·whole 설치·비영 중앙 정산/지원 다중노드·독립 physical/fence 수용과 구분한다.

## 최종 검증과 다음

고정 source1881 **관련54파일1953수집/실행/통과·신규54 포함·실패/오류/skip0·경고27**이다. disjoint245+244×7의 terminal/JUnit·동일 ID 집합·전후SHA, 정적6exit0·offline wheel331/79/343source/5exit0·기본40/buffer6 byte 동일·옛 Raw131·SQL62/lock/원본11/동결45를 대조했다. 원문189·auditcbf43b9c/resultffcbe80e·자기 시험/PG/helper 잔여0이다. **전체784파일24080은 수집만·최신 전수 실행0**이다. [봉인 증거](../evidence/original-file-description-custody-2026-10-20.json)와 private root `/tmp/gp782-file-description.CfxSep3M`를 따른다.

초기 CPU56/로컬26/TEST 보정27 통과는 최종에 가산0이다. 추가 TEST에서 int map key를 bytes로 다룬4실패와 지원하지 않는 TEST read-address 주입1실패를 종료/보존 후 TEST만 보정했다. 초기 타입 선언17·import 순서1·sandbox uv cache lock 거절도 보존했고, source 고정 후 실제 probe/최종 회귀/offline build를 수행했다. 실행 중 source 변경·시험 중단/재시작0이다.

**다음 개발·시험 P1-O3/R2-A:** 이 원래 파일 세대를 원래 사용자 process/native 관측·source/S1 참조에 직접 연결하고, dup/fork/shared table·SCM queue/위임과 VMA 수명의 누락/경쟁/재시작을 닫는다. 지원 FD-export 제한·다른 constructor/MIG·독립 allocation/end/fence·pool/firmware 지연 완료와 원래 live source 실제 수용은 남아 있다. 이어 같은 사용자GPU/LWS의 기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수**로 마친다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·새 source/project 우회·선택 기능 확장0·**첫 배포판 미완료**다.
