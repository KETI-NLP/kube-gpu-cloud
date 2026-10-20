# v0.810 — 원래 Unix private 파일 세대와 최종 정리 반환

기준 `56dab3b`/v0.809/schema062. [이전 등록 연결](original-unix-registration.md)의 미관측 open/수명 연결을 확장했다. [검증 기록](../evidence/original-unix-file-generations-2026-10-20.json)은 LOCAL 합성 S1/전송 시험과 새 실제 Spark 구성요소 수집을 구분한다. 첫 배포판 전체 수용은 아니다.

## 공개 경계와 영향

같은 승인 Spark의 kernel7.0.0-1019-nvidia/driver580.178.04·module SHA/build ID/srcversion·helper UID/재시작·mount/capability를 재검사했다. 공개 archive와 실제 module disassembly, 실제 kernel BTF를 대조했다. `struct file`은184바이트이며 `private_data`는+24의 void 포인터다. 크기/offset/타입/중복/flag 불일치는 kernel 객체를 읽기 전에 거절한다. 기존 file/task BTF 모드는 바꾸지 않는다.

성공한 `nvidia_open`의 원래 entry `struct file *`를 동일 worker/task 세대와 연결하고, status0 반환에서만 공개 `file.private_data`를 읽는다. `nv_linux_file_private_t`의 첫 필드가 원래 nvfp이며 포인터 값은 private map에만 보존한다. 실패 open·관측 시작 전 객체·외부 cgroup 객체는 채택하지 않는다. NULL/ERR_PTR/비정렬·누락·읽기 실패·중첩·현재성 변경은 성공으로 변환하지 않는다.

정확한 `nv_free_file_private.part.0`의 entry/return을 추가한다. 공개 helper는 event posting 참조가 끝나기를 기다리고, 최종적으로 원래 객체를 `kfree`한 뒤 반환한다. 실제 disassembly에서도 원래 인자 보존과 최종 free/return을 대조했다. **void 함수이므로 return을 status0으로 해석하지 않으며, 반환에서 해제된 객체를 역참조하지 않는다.** 원래 private key·세대·entry thread에만 결속한다. 다른 worker의 지연 정리도 이미 관측한 live key만 처리한다. 보호된 `rm_cleanup_file_private`는 disabled qualification에서 errno22로 거절되었으며 우회하거나 활성 hook을 시도하지 않았다.

기존33hook에 공개4hook, shared3map와 trace별 state/thread map4개를 더해 **37hook/64map/observer FD178**, map-value 합계816224바이트(커널 오버헤드 제외)다. private native active는64→80바이트다. 실행은 기존 소유 임시 cgroup2GiB/64PID·UID65532/caps0·CUDA16KiB이며, 모든 observer FD를 fork된 원래 사용자 프로세스에서 닫는다. 새 host 설치·서비스·RBAC·권한·커널/드라이버 변경은 없다.

## 원래 세대·CAS·원문

원래 actor/S1·내구 Raw COMMIT 후 해석·v2 조각/전송/archive/headACK를 그대로 사용한다. 명시 profile `runtime-original-rm-unix-file-generations-1024/v1`, mode `rm-native-task-unix-file-generations-1024`만 새 레이아웃을 사용한다. 기본/옛 모드·옛 원문·닫힌 Gap을 소급 수정하지 않는다. 제품 source 또는 설치 profile을 자동 교체하지 않는다.

세대 한도64, private key 용량128이다. 원래 성공 open만 새 세대를 만들며 live/정리 중 세대의 주소 재사용은 거절한다. 최종 정리 반환 후의 주소 재사용만 **전체 세대+phase CAS**로 허용한다. 같은 phase에서 세대만 바뀐 ABA도 거절한다. 별도 파일 사건 시계는 원래 native 시계를 대체하거나 서로의 순서를 추정하지 않는다.

| 원문 | 의미 |
| --- | --- |
| 파일 counter64바이트 | 전/후 각32바이트: birth 수·파일 사건 시계·pending open·pending free |
| 파일 행1024바이트 | 64행×16바이트: 원래 birth task ordinal·phase·birth 시계·최종 정리 반환 시계 |
| phase3→7→27 | 생성→정리 entry→동일 세대 정리 return; phase7은 완료 아님 |
| native 행+120/+124 | 모든 원래 호출의 private 세대 ordinal 또는 미관측0 / 새 레이아웃 marker1 |
| 등록 descriptor tag5 | 기존 selector/상태를 유지하고 word0/1/3의 상위32비트에 source/entry target/return target private 세대 |

등록 target은 단순 포인터 존재가 아니라 **관측된 target 세대의 원래 file 포인터와 기존 ctl_nvfp_priv의 정확한 일치**도 요구한다. source 세대는 원래 native 호출의 출처와 같아야 한다. 모든 native entry/return에서 private 세대를 확인하며 중간 소멸/재사용·뒤늦은 채택을 허용하지 않는다. 숫자 FD·kernel 주소·주소 hash는 원문으로 내보내지 않는다.

24frame/256528바이트다. 해석기는 counter 전후 일치·tail zero·64세대/128사건 한도·task 범위·중복/빈 시계·phase/pending 수·등록/native 세대 일치를 검사한다. pending open은 Gap, pending free는 미완료다. 기존 decoder 호출에 필요한 native 예약8바이트/descriptor 상위 half/tag 마스킹은 **COMMIT된 원문이 아닌 메모리 내 파생 뷰에만** 적용한다. 기존 guard의 frame hash도 해당 파생 뷰의 hash이지 원래24frame의 hash로 가장하지 않는다.

## 검증과 남는 권위 경계

LOCAL 시험은 실패 open·NULL/ERR_PTR/정렬·한도·읽기/insert/delete 실패·outside cgroup·외부 정리 worker·live/inflight 재사용·전체 세대 CAS 경쟁·원래 held file 변경·native 출처 변경·원문 불변·bad marker/index/clock/phase/task를 다룬다. TEST 인터프리터의 unsigned64 immediate 비교 오류와 생산 코드의 map helper 호출 전 레지스터 덮어쓰기 오류를 준비 시험에서 찾아 고쳤다. 앞선 실패 실행을 숨기거나 최종 통과 수에 더하지 않는다.

같은 원래 S1에서 Raw COMMIT 전 해석 금지·멱등 재시도·현재 권한/CAS·철회·fork·Read/Raw commit 불확실성·불변 Gap을 검사한다. 새 `/tmp` PostgreSQL/API/archive에서는 ACK 유실·키 없는 재시작·동시 중복·partial/revoked/missing/reorder/early-end와 **비영 Credit hold/예약/quota 불변**을 검사한다. native 바이트는 합성이며 실제 제품 source 권위로 승격하지 않는다. 전체/관련 수집·실행과 준비 실행은 검증 기록에서 구분한다.

새 실제 Spark 실행은 BPF verifier와37link를 수용했고 native404/task4, **private 파일 세대34/최종 정리 반환34, 원래 native 출처404/404, 등록9건의 target 세대2**를 관측했다. 등록 source는4/5/6/20/25/31/32/33/34다. 원래 pidfd를 GPU 전에 보유하고 CUDA25호출(0:22/예상 pending600:3)과 양성 종료/exit0 뒤 private Raw file+directory fsync ACK를 받았다. probe miss0, 자기 FD/cgroup/controller/sibling 원복과 기존 제품6/image718·설치770/46regular/22prefix 보존을 확인했다.

**이것은 private nvfp 저장소의 관측 세대와 정리 반환이며 전체 Unix FD table/alias 수명·cached ProcID·물리 GPU 반환·재실행 차단/fence·정산 완료가 아니다.** 다른 alias/VMA/위임·GPU의 모든 할당과 독립 fence는 별도 의무다. 기존 native reference2/퇴역 확정0, Free15 미확인 의무1/missing-object1, 외부 수신자2와 미분류 call21/control0x801402/3바이트를 유지한다. 각 공개 객체의 `complete_Unix_FD_lifetime`, `physical_authority`, `accounting_eligible`은 false다. 원래 종료/private ACK는 제품 live source/S1/중앙 ACK의 대체물이 아니다.

## 다음 필수 개발·시험

P1-O3/R2-A: 이번에 확보한 원래 모든 native 호출의 private 출처를 root client 생성·`clientOSInfo` 선택·cached ProcID 출처에 연결한다. 공개 `RmIoctl`은 ctl_nvfp가 있으면 그것, 없으면 원래 nvfp를 선택하지만, 이 선택을 실제 관측 없이 추정하지 않는다. FD alias/held reference·실패 rollback/동시 등록/close·OS-event/map과 정확한0x801402 계약을 모델링하고 재사용·재시작·현재성 및 필요한 실제 증거를 검증한다.

이어 공식 같은 설치 source/S1/내구 Raw/headACK·원래 user cut/pidfd 종료 → 독립 전체 allocation/end/fence → 동일 사용자 LWS 비영 중앙 usage/release·원장·Credit/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. DB35·SQL/timeout Unknown 우회·중복 회계기·선택 기능 확대는 없다. 첫 팀 사용 배포판은 미완료다.
