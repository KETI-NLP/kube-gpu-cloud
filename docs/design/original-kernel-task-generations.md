# v0.783 — 원래 kernel task 기동과 native 호출 세대 결속

P1-O3/R2-A에서 [원래 파일 세대](original-file-description-custody.md)에 필요한 **커널 task 초기 기동과 같은 task의 native 호출**을 수집한다. 이전 file/typed profile의 create hook·buffer filter는 관측 worker에 결속돼 있으므로 이를 사용자 실행으로 간주하지 않는다. 새 경로는 숫자 PID나 늦은 State snapshot으로 process birth를 만들어내지 않는다. 기존 native 호출·원래 actor/S1·Raw COMMIT/current·archive/headACK와 중앙 usage/release·원장·Credit을 재사용한다. 파일/typed와 원래 OCI 사용자/source의 최종 통합 및 첫 배포판은 미완료다.

## 공개 task 계약

명시 profile `runtime-original-rm-task-generations/v1` / mode `rm-native-task-generations`이며 기존 프로파일은 자동 변경하지 않는다. 기존 native 두 hook(+1488/+1492)에 core `wake_up_new_task` 진입 한 지점만 더한다. [Linux 공개 v7.0 코드](https://raw.githubusercontent.com/torvalds/linux/v7.0/kernel/sched/core.c)의 초기 task 기동 의미를 참고하되 공개 코드만으로 배포 kernel binary/완전 fork 성공이나 권한을 증명하지 않는다. 실제 현재 BTF·함수 소속·module/부팅/current와 직접 callback을 별도 확인한다.

root-owned/NOFOLLOW·전후 stat/current·64MiB/1백만 type 상한의 기존 BTF reader를 재사용한다. 현재 task_struct8704byte·pid/tgid offset1904/1908·start_boottime offset2256, 해당 typedef/한정자의 유한 연결과 최종 integral 폭4/4/8byte를 확인한다. 중복·bitfield/offset/type 교체·cycle에는 추측/fallback이 없다. file/export의 기존 선언 검사는 별도이며 기본 bytecode/Raw는 바뀌지 않는다.

초기 기동에서 공개 pid/tgid8byte와 start_boottime8byte만 읽는다. kernel task pointer는 사적 HASH key에만 두고 원문/보고에 내보내지 않는다. 기존 native seal admission counter 안에서 새로운 task ordinal과 전체 safe 행을 NOEXIST/CAS로 발행한다. 같은 주소의 재등장·부분 발행·실패/포화는 sticky Gap이다. 이 단계는 task free hook을 추가하거나 주소 재사용을 사후 채택하지 않는다.

native 진입·반환은 `get_current_task`의 실제 객체와 같은 정확한 start ns, 원래 생성 행의 pid/tgid를 다시 대조한다. 같은 native slot에 생성 ordinal을 CAS로 기록하고 반환에서도 일치해야 한다. PID/TID가 같아도 다른 task pointer/시각은 원래 incarnation이 아니다. 관측 이전 task는 등록/소급 채택하지 않으며, 반환 사이 교체·누락은 원래 native 완료로 처리하지 않는다. 부모/현재 호출의 scope ancestor 검사도 유지한다.

새 task와 native 호출 한도는 각각256으로 고정했고 기존 mode의 한도는 줄이지 않았다. fork/clone thread의 별도 기동은 별도 생성 ordinal이다. 초기 기동 하나를 전체 process tree·FD table/SCM/VMA 수명이나 원래 OCI 사용자 신원으로 확대하지 않는다. cgroup 바깥에서 태어나 들어온 task/누락된 기동을 완전 관측으로 간주하지 않는다.

## 원래 Raw·전달·정리

새 Raw는4frame/54,512byte다. 기존 native/descriptor3frame49,264byte에 task 전후 header128·전체256×16byte 생성 행·256×4byte native ordinal5,248byte를 더한다. 사적 task map 주소를 열거하거나 잘라 깨끗한 tail을 합성하지 않는다. 실제 원문은 기존24조각 상한 안의14조각/19batch였다.

원래 S1 Read intent와 Raw COMMIT **후** 해석, 최종 current·불변 이력·stale CAS·부모 fork/권한 상실·단회 arm/seal/sample·부분 설치/읽기 및 역순 Owned cleanup을 유지한다. 새 `last_task_generations`는 같은 원문의 파생 결과이지 새로운 표/journal/source/key/회계기가 아니다. API/archive/headACK·동시 중복·ACK 유실·재전송·keyless/outbox 재시작과 활성 Credit hold 불변도 기존 경로로 검증한다.

`user_process_bound`, `process_birth_verified`, `complete_FD_VMA_history`, `complete_GPU_inventory`, `physical_authority`, `accounting_eligible`는 고정 false다. 긍정적인 것은 해당 초기 기동·같은 원래 task/native 호출의 관측 관계다. 관측의 정합성·ACK·부재/빈 batch는 실행 허가/물리 반환/fence 또는 정산 권위가 아니다.

## 실제 Spark 영향과 증거

동일 승인 개발 Spark/helper의 현재 UID·부팅·권한·driver580.178.04/kernel7.0.0-1019·공개 BTF/함수와 보존22prefix를 읽기22명령으로 대조했다. 선택된 native inventory profile 대비 임시 hook1개 증가한 총3hook·9map/value67,464byte(kernel overhead 제외)·관측FD20이다. pipe2FD와 자기 자식의 native2FD는 별도이며, 자식은 상속한 관측 FD 복제본20개만 먼저 닫는다. 새 capability/상주 observer·지속 host/노드/RBAC/OS/driver/서비스/제품 설치/제품DB·DB35 변경0이다.

최신30component body를 사적 메모리에서만 실행했다. 관측 arm 뒤 자기 자식 하나를 fork해 자기16KiB NO_MAP export/dup/import만 수행했다. **초기 task 기동1 → 같은 정확한 start ns → 원래 native14호출 전부 같은 생성 ordinal**을 확인했다. 첫 opaque FD 등록 ioctl201/4도 버리지 않았다. 등록 전부터 arm했으므로 이전13호출보다1개 많은 정상 관측이며 import는 새 native slot12다. 참조5·3link/miss0·5program load·current44+32·자기Root2 단회 Free·자식 회수/부모·자식 FD 복원·정리 오류0·최종 actual22명령exit0다.

첫 private wrapper는 nested-main의 global/nonlocal 오기로 GPU 이전 child current 검사에서 실패했다. 자식의 상속 observer close는 owner guard가 거절했고, 원래 부모가 자식·trace·FD를 정상 정리했다. 두 번째는 GPU·정리/native decode가 성공했으나 옛13개 기대가14개 관측을 거절했다. 두 시도와 원문을 보존하고 private wrapper만 보정했으며, 최종 실제 성공도 생산 byte는 동일하다. 이를 성공 실행으로 합산하거나 unknown ioctl을 숨기지 않는다.

같은 실제 Raw를 두 새 interpreter의 LOCAL TEST scope/서명으로 재해석·재조립해 동일 byte를 확인했다. 자기 helper 자식은 실제 OCI 사용자/LWS가 아니고 이 로컬 wrapper는 원래 live 제품 source/S1 인증이 아니다. whole 설치·완전 GPU/독립 physical/fence·GPU 비영 중앙 정산/다중노드 수용도 아니다.

## 최종 검증과 다음

고정 source1,889개에서 관련59파일 **2,013수집/실행/통과·신규60 포함·실패/오류/skip0·경고27**이다. 동일 node ID 집합을252×5+251×3으로 나누고 각 terminal/JUnit/전후SHA를 대조했다. 정적6exit0·offline wheel agent334/evidence79/server343source의3build/2import exit0·CPU wire/record ID 및 이전 기본40/buffer6/native window4프로그램 byte 동일을 확인했다. **전체789파일24,140은 수집만이며 최신 전수 실행0**이다.

사적 root `/tmp/gp783-task-birth.KAEkv3RJ`의 원문347개·audit script SHA256 `8bf72d093c81e69dc30cb0b1375462ddf46012348ec9593e7993a9f7e50d4d04`·result `84fb932c65cff2b9f3ce6f831366e5732f32d23b238d86cb87ea37cc7db12b80`를 봉인했다. 이전 Raw189개·SQL001..062/uv.lock/원본11/동결45 불변·자기 시험/PG/helper 잔여0·DB35 I/O0이다. Unknown180/source196/oldGap/Credit/slot은 보존한다. 검토/커밋/main clean은 같은 root의 review/postcommit 결과를 따른다. [기계 판독 검증](../evidence/original-kernel-task-generations-2026-10-20.json)에 실제/로컬/합성과 실패 준비·전체 수집 수를 분리했다.

초기 CPU26 중24통과/2잘못된 TEST root 실패·보정35/42통과·S1 fixture hook ID 충돌18실패/보정18통과·타입6오류를 보존했다. 첫 관련2013의2001통과/12실패는 TEST 보조 map의2-field/기존5-field 이름 충돌이며 모두 terminal 뒤 두 TEST 파일의 선택적 필드명을 분리했다. 생산 code·실제30body·wheel byte는 그대로이고, 확인75와 이전 통과는 최종에 가산0이다. 마지막 동일2013을 새 source로 전부 재실행했다. private runner 기준 경로 오기는 시험 시작 전 보정했다. 실행 중 source 변경·시험 중단/재시작0이다.

**다음 개발·시험 P1-O3/R2-A:** 새 task 생성 map/native slot을 기존 file/typed 원래 세대와 같은 수집 창으로 통합하고, 원래 GPUProcess/GPUDriverProcess의 보유 신원·권한/current·source/S1에 직접 결속한다. 관측 worker나 PID만으로 사용자 소유를 정하지 않는다. dup/fork/shared table·SCM queue/위임·VMA의 누락/경쟁/재시작, 지원 범위의 constructor·완전 inventory/독립 allocation/end/fence·pool/firmware 지연 완료·원래 live source 실제 수용은 잔여다. 이후 같은 사용자GPU/LWS의 기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수**로 마친다. 같은 승인/ALL3/OS 반복·Unknown 소급·새 source/project 우회·선택 기능 확장0·**첫 배포판 미완료**다.
