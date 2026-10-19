# v0.798 — 고정1024 native 호출을 typed/task·원래 S1 전송에 연결

기준 `585513f`/v0.797/schema062. [봉인 검증](../evidence/typed-native-lineage-capacity-2026-10-20.json). P1-O3/R2-A의 기존 native256 포화를 위한 이식이다. 과거 Gap·서로 다른 capture를 합치거나 새 source를 과거 권위로 삼지 않는다. 새 중앙 회계기·SQL·키·archive 저장소·자동 fallback은 없다.

## 하나의 명시 profile과 고정 자원 범위

`runtime-original-rm-task-file-lineage-1024/v1`만 새 `rm-native-task-file-lineage-1024`를 선택한다. 기본256 profile과 native-only1024 진단은 그대로다. 원래 owner/thread·scope/capacity pin·현재 권한·원래 map identity·단회 arm/seal/read·역순 정리를 재사용한다. task 세대256, typed resource 세대1024, 원래31 hook/54 map/150 observer FD는 늘리지 않는다. 고정 native record/descriptor/task binding/buffer-get 배열을 함께1024로 맞춘다. 예약 초과는 여전히 sticky Gap이며 resize/rearm/overwrite/누락 제거는 없다.

전체 Raw는20frame/249296byte이다. native 배열131072, descriptor65536, per-call buffer8192, task 확장14468byte이며 나머지 고정 typed/file 구조는 유지한다. 커널 map value 합계는755584byte로, 커널 부가 메모리는 제외한 수치다. 임의512/4096/bool capacity나256/1024 frame 혼합은 거절한다.

원래 signed Raw COMMIT 뒤에만 내부 순수 projection으로 기존 decoder를 재사용한다. `LargeInventory`와 `original-task-process-window/v3`를 정확히 짝짓고 이전v1/v2 cut과 교환하지 않는다. 원래 init birth/시작 시각·creator 연결·native 순번·thread/argument-copy·CAS·file와 exporter의 별도 완료를 유지한다. reference 재생의 명시v2도1024 한도를 선언하며 이전v1의256 한도/직렬화는 유지한다. 파생 projection은 Raw를 재서명하거나 교체하지 않는다.

## 기존 원문·archive/head/ACK의 bounded 전송

새 profile만 `gsp-diagnostic-chunks-v2`를 사용한다. 조각8192byte·signed record524288byte·최대64조각/69sequence이며 외부 observation batch 크기는 바꾸지 않는다. 기존v1은196608byte·24조각/29sequence 그대로다. 첫 원래 signed Begin의 mode와 전송 schema를 고정하고, 이후 schema·source/pod/scope/key/session·offset·digest chain을 재검사한다. 재조립한 정확한 canonical bytes의 hash와 전체 원래 서명을 확인하기 전에는 Raw FSM을 진전시키지 않는다. 부분 ACK는 transport 진척뿐이다.

기존 원래 S1 adapter·outbox·현재 권한 확인·PostgreSQL 불변 receipt·archive·head/ACK를 사용한다. ACK 유실 후 keyless 재시작은 기존 원문/receipt를 재전송할 뿐 새 관측을 만들어내지 않는다. 순서 누락/혼입·권한 철회·경쟁 duplicate/기존 Gap receipt 재시도도 기존 경계를 유지한다. transport/typed 진단은 allocation/end/fence·사용자 실행·회계 권위가 아니다.

## 시험과 실제 검증

고정 source1925에서26파일622건을 수집하고, literal ID를 중복 없이 네 묶음으로 나눠622건 모두 실행·통과했다. 신규86·실패/오류/skip0·정적5exit0·34source mypy·기본210 BPF vector byte 동일·agent341/evidence80/server343 source가 정확히 일치하는 offline wheel build3/import1 exit0이다. 경고는 shard별2/4/2/3회로 반복 import 경고를 포함한다. 전체 회귀 수집/실행은0이며 첫 배포판 전수 수용을 뜻하지 않는다.

초기20통과/25실패·48/6·67/9·587/10은 별도 보존/최종 합계 가산0이다. 기존 reference256 한도와 fixture hook 목록, native type/target-driver profile 연결 누락, TEST adapter 인터페이스를 보완했다. 여섯 TEST의 admission 카운터 기대는 실행 중 hook 수와 중단된 import frame을 구분해0으로 수정했고 원래 CAS/세대 거절은 유지했다. 타입 인터페이스/별칭·사적 호환성 입력 level0·lock 감사 준비 오류도 기록에 남겼다. 코드/기대값은 최종 독자 실행 중 바꾸지 않았다.

synthetic native bytes의 LOCAL S1/API/DB/archive 수용과 실제 GPU component capture·제품 source/S1 수용은 구분한다. 새 로컬 DB는 `/tmp` PostgreSQL뿐이며 보존35DB를 사용하지 않는다. raw364/audit `1575a32d`/result `e88dcc78`·이전254/199/239/218·기존770/46/22prefix/제품6/image718·SQL62/lock/원본11/동결45·자기 live0을 확인했다. 제품 source/Unknown/Credit/slot/정산 쓰기와 이번 Unknown 재조회는0이며 새 설치/rollout도0이다.

### 실제 Spark에서 확인한 범위와 남은 Gap

같은 승인 Spark/helper에서 기존31 hook/54 map/150 observer FD를 사용했다. 자기 임시 cgroup(2GiB/64PID), 비특권 UID65532·cap5종0 자식, GPU 이전부터 원래 pidfd를 보유한 단일 CUDA fixture다. 초기 시도는 새 native type의 명시 허용 목록 누락으로 GPU 실행 전에 거절됐고, 자기 자원·cgroup·FD는 모두 복원됐다. 누락 보완 후 별도 새 실행으로 진행했으며 앞선 시도와 v0.797의256 Gap은 수정하지 않았다.

실제 CUDA25 API는22회0·예상 pending600 3회이며, gate 진행·event 완료·16KiB 데이터 확인·자기 정리/자식 exit0·부모 FD/cgroup/controller/sibling 복원을 확인했다. native 호출은 할당/pending/완료에서283개, 정리 후404개·clock808·error/open/callback0이다. Raw20frame/249296byte를 private 파일과 디렉터리 fsync→SHA ACK 후 해석했고 원래 자식 pidfd를 계속 보유했다. **이 ACK는 제품 source/S1·중앙 archive/head ACK가 아니다.** 관측기를 닫은 뒤 자식이 종료하므로 exit callback 전체 수용도 아니다.

같은 원문을 다시 실행하지 않고 로컬에서 분석했다. native404개/opaque63개와 원래 task 세대4개·initiator `[0,1,1,1]`를 확인했고404개 모두 원래 cut root 세대에 연결된다. 이는 독립 native/task 구성요소이며 전체 `UserView`나 process-birth/FD-VMA/fence 권위가 아니다. opaque63은 실제 실패63건이 아니며 인식된 native 비영 반환1회도 CUDA API 실패로 해석하지 않는다.

전체 typed chain은 `rm-native-resource-chain`으로 거절됐다. system-pages는 생성/퇴역34/34·관측 오류 카운터10, contiguous-pages는32/27·오류13, DMA는109/80·오류0이다. 남은5/29는 이 원문에서의 typed 세대 수이지 미반환 GPU 수나 physical 종료 판정이 아니다. 기존 오류 카운터만으로 정상적인 실패 반환과 관측 누락을 구분할 수 없으므로 오류를 무시하거나 전체 GPU 반환으로 승격하지 않는다. 원문 보존·native 용량 이식은 확인했지만 실제 전체 typed/S1·GPU/LWS 정산은 미수용이다.

## 남은 필수 조건

다음 P1-O3/R2-A는 **typed pages 오류10/13의 원래 callback 반환/실패 경로 원인 분리**와 **원래 pidfd 양성 종료 이후 최종 Raw 수집 순서**다. 같은404개 용량 실험을 반복하지 않고 원래 반환·phase 원인을 내구 원문으로 구분할 최소 진단 계약/실패·경쟁·재시작 시험을 연결한다. 정상적인 음성 반환과 witness 실패를 구분하기 전에 검사 완화나 global heap0 조건을 추가하지 않는다. 원래 handle을 유지한 종료 관측은 현재 실행 허가와 구분하고 PID 재개방·새 source 채택으로 과거 Gap을 고치지 않는다.

후속 설계 후보는 기존 [guard provenance compiler](../../packages/agent/src/gpu_platform_agent/runtime_rm_os_error_program.py)의 `fail(reason,status)`·원래 error 증가/합계 대조를 재사용하는 것이다. 현재 resource profile에는 적용되지 않았으며 이번 카운터만으로 사후 원인을 발명하지 않는다. 고정580 공개 소스의 pages 함수는 `NV_STATUS` 반환과 정상적인 음성 반환 경로를 포함하지만, 이번10/13이 그 경로였다는 실제 증거는 아직 없다.

opaque mapping/등록 ABI, GPU kernel/deferred/GSP·전체 FD/VMA/위임·독립 allocation/end/fence도 남는다. 이를 whole factory/현재 live source/S1와 연결한 뒤 같은 사용자 GPU/LWS 비영 중앙 정산·지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전체 회귀로 진행한다. 선택 기능을 늘리지 않으며 첫 배포판 완료로 표시하지 않는다.
