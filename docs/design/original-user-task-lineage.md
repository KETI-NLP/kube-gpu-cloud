# v0.787 — 원래 사용자 init에서 GPU 자식 세대로 연결

P1-O3/R2-A의 [원래 사용자창](original-user-task-window.md)과 [실제 OCI task 재사용 교정](original-task-object-incarnations.md)을 잇는 필수 증분이다. init TGID만 고르면 GPU를 사용하지 않는 launcher가 fork한 학습/추론 worker의 호출이 빠진다. 기존 source/S1·Raw COMMIT·archive/headACK·중앙 usage/release·원장·Credit을 재사용하며 새 source/key/table/journal/회계기를 만들지 않는다. **관측된 기동 계보이지 완전한 프로세스·FD/VMA 수명 또는 물리/fence 권위가 아니다.**

## 계약과 구현

명시 선택 `runtime-original-rm-task-file-lineage/v1`만 새 Raw mode `rm-native-task-file-lineage`와 `original-task-process-window/v2`를 사용한다. 기존 profile·v1 cut·task/file Raw는 그대로 읽는다. 새 mode는 이미 사용하는 최초 wake hook에서 원래 initiator의 관측 generation ordinal을 자식 행에 추가한다. 같은 `(task pointer, 정확한 start_boottime_ns)` key, BPF_NOEXIST, 예약/완료 counter, 불변 이력, 256행 상한과 sticky Gap을 유지한다. 부모 ordinal은 자식보다 작아야 하며 관측 observer root의 부모만0이다. 임의 provider·하위 클래스를 허용하지 않고 정확한 `_TaskLineageNative` 구체 클래스만 기존 typed graph에 연결한다.

이 관계는 **초기 wake를 수행한 관측 initiator**다. 사후 proc `real_parent` snapshot이나 clone syscall 전체를 읽었다고 주장하지 않는다. 이미 살아 있던 task를 숫자 PID로 채택하지 않으며 다른 주소 생성의 원래 관계를 바꾸지 않는다. 선택한 부모의 start 읽기 실패·중복·부분 발행·포화는 Gap이다. 외부의 관측되지 않은 생성은 원래 admission 전에 제외한다. 이 선별이 모든 fork/clone/위임을 완전하게 포착한다는 뜻은 아니다.

원래 성공 Create callback은 **그때부터 보유한 동일 init pidfd**로만 진행한다. Start 전 두 동일한 완료 cut 사이에서 최초 관측 행을 읽고, init의 global main worker와 같은 행이 정확히 하나일 때만 `origin_task={ordinal,worker,start_boottime_ns}`를 내구 GPUDriverProcess에 묶는다. 같은 숫자 PID의 여러 생성은 모호하므로 거절한다. proc start ticks와 kernel ns를 반올림해 합치지 않는다. 기존 Begin/Ready 해시·counter/clock·관측 worker를 유지하고, 새 Start와 Raw 해석 전후에 같은 holder/current·권한·namespace/cgroup·원래 origin을 재검사한다. 사후 새 pidfd를 열거나 새 Start로 seed를 교체하지 않는다.

원래 Raw COMMIT 후 검증한 DAG에서 origin과 관측 자손의 **cut 이후 native invocation**만 사용자 view에 고른다. unrelated observer 자손은 제외하며 init이 GPU를 쓰지 않아도 실제 자식의 task/file/import 세대를 연결한다. 전체 Raw는 그대로 보존한다. 새 decoder가 만드는 기존 decoder 입력은 순수 파생값일 뿐 원문을 수정·재서명·대체하지 않는다. 원래 S1 replay는 새 mode 선언에서 cut 누락을 거절하고 receiver는 서명된 cut의 init worker 일치를 검증한다. receiver의 세 record는 생략된 전체 S1/current나 signing key custody를 입증하지 않는다.

현재성·CAS·멱등성·불변 감사·원자 회계 경계는 유지한다. `process_birth_verified`, `complete_FD_VMA_history`, `delegation_closed`, `physical_authority`, `accounting_eligible`은 false다. exit·API404·관측 누락·callback 반환·ACK·LOCAL 서명으로 GPU 전체 반환이나 재실행 차단·정산 가능을 추정하지 않는다.

## 실제 환경과 영향

동일 승인 전용 Spark/helper의 현재 권한·UID·부팅·kernel7.0.0-1019-nvidia·driver580.178.04·기존22prefix를 재확인했다. 개발 호스트와 실행 클러스터를 구분하고 기존 자격을 private FD로만 사용했다. 새 Pod/RBAC/capability·hook·상시 observer·OS/driver/서비스·지속 설치·제품DB 변경은 없다. 기존31개 임시 hook/54map/관측FD150이며 map value 용량만2,048byte 증가한574,336byte, private task key 용량4,096byte다. kernel hash/perf overhead를 포함한 전체 메모리 측정치는 아니다.

기존 helper Pod 아래 비어 있는 자기 sibling domain branch와 자기 private mount namespace/tmpfs만 사용했다. 기존 Pod/helper controller bytes·sibling 목록은 전후 직접 비교했고 populated helper leaf의 controls를 변경하지 않았다. 사용자 PID/mount/network/IPC/UTS namespace·UID/GID65532·capability5종0·NoNewPrivs1, memory256MiB/CPU1/pids64·NOFILE256/AS256MiB/CPU soft5·hard10초를 유지했다. read-only public Python/library와 자기 work만 제공하며 private capsule을 사용자에게 mount하지 않았다.

최종 실제 구성요소는 runc Create 전에 arm→원래 init pidfd 보유→native0/clock0/origin ordinal14 cut→Start→**GPU 호출 없는 PID namespace init1이 fork한 자식7의 native14/file birth1/import1**→같은 init pidfd 보유 중 Raw 읽기를 검증했다. 원래 wake31개와 선택된 자식 task1, 첫 opaque FD 등록201/4를 보존했다. 자기16KiB NO_MAP export/dup/import·Root2 단회 Free·자식 회수·부모/사용자FD복원·33program load·31link/miss0·정리 오류0이다. runc5명령과 전후22명령exit0·자기 fixture/cgroup/tmpfs 제거·기존 controls/sibling/prefix 불변이다. CUDA kernel/VA/mmap 시험은 아니다.

최신38개 producer body를 사적 메모리에서 사용한 **실제 OCI 구성요소**다. 공식 전체 ScopedRunc factory·원래 live 제품 source/S1·LWS·물리/정산 수용과 구분한다. Begin/Ready는 LOCAL marker다. 원문에 birth cgroup 전이 이벤트가 없으므로 완료 Create/Start/Raw의 배치만 확인했으며 별도 이동 syscall의 독립 관측은 false다. Raw20frame92,624byte를 두 새 interpreter에서 LOCAL 서명 경로로 동일 재생·재조립했다. 실제24조각/29batch로 기존24조각 상한을 유지한다. Raw SHA256은 `1a9782d400f86101dbe905e490e81f3dc7c76fed78263cbdcb0a58cc3a78b64b`다.

## 로컬 시험·보존·검토

최종 source manifest는1,910파일이며 변경한 생산14파일은 실제 Spark/8분할/재시험 동안 동일하다. 관련76파일2,294개를 먼저 모두 실행해2,293통과/1실패·경고30을 확인했다. 실패는 새 합성 전송 시험의23조각/28batch 기대였으며 실제24조각/29batch였다. 모든 reader가 종료한 뒤 **이 독립 시험 함수의 기대 상수 한 줄만** 고쳤다. 같은 파일6개 재시험은 모두 통과·경고2다. 다른 시험 source와 생산 source가 동일하고 이 파일의 외부 import가 없음을 감사했다. 따라서 고유2,294개에 최종 통과 증거가 있으며 실제2,300실행/2,299통과/초기1실패/미해결0이다. 한 시험 source snapshot의8분할 전부 통과라고 주장하지 않으며, 재시험의 중복5개를 고유 수에 가산하지 않는다.

최종 정적6exit0·offline wheel agent340/evidence80/server343source의3build/3import exit0이다. 기존 CPU 원문/record ID·기본40/window4/buffer6/file8/옛wake1 및 rooted/incarnation wake3·bound native4프로그램 byte 동일·과거 LOCAL 서명1,240 재생/파일 동일을 확인했다. **전체803파일24,344는 수집만·최신 전수 실행0**이다. 초기 CPU114통과·추가 순수55통과와 실제 준비 실행은 최종 수에 가산0이다. 첫 정적 검사4타입 오류는 새 subclass의 필수 keyword override와 기존 다른 branch가 쓰던 decoder 변수 이름 충돌이었고, 선택 의미를 바꾸지 않고 수정했다. 첫 실제 Raw 재생 wrapper도 옛 조각 수 기대만 실패했으며 원문/제품 decoder를 유지하고 새 출력에서 실제 수로 검증했다.

사적 root `/tmp/gp787-official.e4N6rI9U`의 원문272개·audit SHA256 `7a489d32f51546a569fc1975f2a9202ff251509ade06a6c2e45dc93204c8a931`·result `14b85fb77c8451bc6e6f40bf6a13c04469731787504e3b844915877142d625bc`를 봉인했다. [검증 기록](../evidence/original-user-task-lineage-2026-10-20.json)의 terminal/JUnit/선택ID·source SHA·실제38body·정리 결과를 대조했다. 옛 원문777·SQL001..062/uv.lock/원본11/동결45 불변·자기 시험/PG/OCI 잔여0·DB35 I/O0이다. Unknown180/source196/oldGap/Credit/slot에 쓰기0이며 원문/자격은 커밋하지 않는다. 검토·커밋·main clean의 최종 근거는 같은 root의 review/postcommit 결과다.

## 남은 필수 개발·시험

공식 full startup의 기존 필수 NVML ALL mode3 선행 조건은 제거하거나 약화하지 않았다. 같은 환경의 앞선 실제 status2 기록과 이번 읽기 전용 환경 확인을 구분하며 이번에 같은 ALL/OS/재설치를 반복하지 않았다. 새 profile의 LOCAL original S1/actor/SQLite/실제 API·archive·ACK 유실/재시작 시험과 실제 kernel 구성요소를 합쳐 live 제품 source/S1 인증이라고 주장하지 않는다.

다음 P1-O3/R2-A는 원래 공식 Create/anchor/Start/exit·재시작·live source/S1, fork/shared table·dup/SCM queue·위임·전체 FD/VMA·지원 inventory/다른 constructor/MIG·독립 allocation/end/fence·지연 완료다. 이어 같은 사용자 GPU/LWS의 기존 중앙 **비영 정산·지원 다중노드 → 동일 설치 P2 공식 API/CLI/worker 여정 → 고정 P3/RC·안정 source 최종 전수** 순서다. 같은 승인 반복·진단 승격·Unknown 소급 해제·새 source/project 우회·선택 기능 확대 없이 첫 배포판 종료 조건을 유지한다.
