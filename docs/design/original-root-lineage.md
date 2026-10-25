# 같은 원래 Raw의 Root 파일·close 경로 결속

2026-10-25 · v0.829 후속 / schema064 · 기준 `b3ceb5b9`.
[검증](../evidence/root-file-close-links-2026-10-25.json).

## 구현한 관측과 경계

기존 Root 계보는 private-file 정리 여부를 보존하지만 같은 Raw의 outer close 객체를
직접 보유하지 않았다. `OuterClose.original_file`에 같은 decoder가 만든 `PrivateFile`을
보존하고 `FileLineage.outer_close`에서 그 원래 close 객체를 참조하도록 연결했다.
Root source와 저장된 OS-info가 같으면 같은 계보 객체를 재사용한다. 서로 다른 파일의
미관측/대기 중 close를 source의 반환이나 같은 task/epoch/번호로 채우지 않는다.

기존 `outer.bindings`와 Root 계보 결합은 원래 파일 객체 신원을 검증한다. 같은 값의
다른 decode/복사본, 중복, 알 수 없는/null 파일, tuple 아닌 입력은 거절한다. Raw를 다시
해석한 새 객체는 자기 graph 안에서만 유효하며 이전 live custody를 복원하지 않는다.

두 읽기 속성 `file_release_entry_observed`/`file_release_return_observed`는 해당 파일의
관측만 나타낸다. close status와 반환 시점 private phase·나중 private cleanup을 따로
유지하고 서로 다른 clock을 비교해 순서를 만들지 않는다. 비영 status의 반환이나
후속 cleanup이 당시 오류/대기를 성공으로 바꾸지 않는다. `complete_Unix_FD_lifetime`,
firmware/physical/accounting/source 인증 flag는 그대로 false이며 새로운 권한 입력이 아니다.

[Linux VFS 문서](https://docs.kernel.org/filesystems/vfs.html)는 `release`를 열린 파일의
마지막 참조가 닫힐 때의 callback으로 구분한다. 봉인된
[정확580 `nv.c`](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia/nv.c)의
`nvidia_fops.release = nvidia_close`와 control/deferred 분기를 원본 archive bytes와 대조했다.
archive SHA는 `f30d4c20feda9f570a69084573a72423067e1e2d46c50ca58c391664872a9e01`이다.
이는 **정적 의미 확인**이며 현재 loaded module/원래 source 인증·모든 파일/외부 위임/FD-VMA·
GSP·대상 backing의 완료나 독립 fence를 검증한 것이 아니다. 따라서 단일 close/return0을
전체 GPU 반환으로 사용하지 않는다.

기존 Raw COMMIT→decode/current·한 번 해석한 첫 graph 보존·41 held-user/전체 alias 경로를
재사용했다. 새 hook/수집기/mode/wire/source/key/epoch·journal/회계기·SQL·native state/Delete·
정리 gate는0이다. 과거 Raw/서명에 새 필드를 삽입하거나 옛 Gap/Unknown을 소급 해제하지 않는다.

## 최종 시험과 실패 대조

같은4346파일 snapshot의 **12전체파일 221수집/221실행/221통과(신규25)**·663phase·
원래 pytest3개 exit0이다. focus84는 pytest111.56초/부모112.9507초, regression54는
pytest891.15초/부모893.6979초, storage83은 pytest175.39초/부모177.3103초다. 경고2/3/2이며
전체 프로젝트 수집/전수는0이다. 동시16개 decode와 새 interpreter2회의 검사는 사례 안에
포함되고 pytest 수에 추가하지 않는다. 새/tmpPG2는 teardown 완료·해당 경로 잔여 pidfile0이다.

신규25는 원래 객체, source/OS-info의 독립 대기·누락, 당시 private phase/비영 status,
다른 decode/복사·중복·unknown/null 거절, false 권위 flag, 동시/새 interpreter, 41 사용자
계보의 storage phase0/1/3/7을 검증한다. 기존 Root/capture/actor/S1/CAS/current/fork·Raw 응답
유실/replay·API/archive/headACK·전체 alias·비영 Credit 보존 회귀를 포함한다. API/PG와
로컬 S1은 실제 동작이지만 **긍정 kernel/GPU/root/host 인가는 TEST**이며 실제 pilot 수용이 아니다.

초기 결과는 최종221에 가산하지 않는다.

- 최초 새 연결1사례는 미구현 필드로1실패했다.
- 예비79는78통과/1실패였다. TEST가 close를 지우고 그 close에 연결된 firmware copy를
  남겨 기존 parser가 올바르게 거절했다. TEST의 고아 copy를 제거했으며 제품 검사를 풀지 않았다.
- 보정 선택5통과 뒤 첫 관련 전체221은219통과/2실패였다. 기존 S1 TEST의 decode2회 기대를
  현재 첫 graph cache가 거절했다. 별도 interpreter에 직전 커밋의 **정확한 두 decoder 모듈만**
  로드해 같은2실패를 재현했다. 권한/fixture/native 동작을 완화한 overlay가 아니다.
- 이후 제품2모듈 bytes는 그대로 두고 기존 S1 TEST 한 함수만 보강했다. Raw COMMIT 뒤
  원래 파일/close 결속과 첫 graph 재사용·추가 decoder/센서/이벤트/journal head 효과 없음·
  원래 객체 신원을 검사한다. 최종12전체파일을 같은 새 source snapshot에서 재실행했다.

Ruff check/format4파일·mypy2모듈·diff와 공개 archive/member bytes, SQL001..064·uv.lock·
원본11/동결45·직전 TLS 감사49참조를 대조했다. 현재 감사
`/tmp/gp-root-file-close.pQHkf5tC/audit-result.json` SHA는
`457f5bb77ee9e7a854d0590320dfa6704f216680507b50ca117d360296369c66`이며104참조다.
collection/phase/JUnit/PID/birth/exit·전후 source·중간/직전 모듈 대조를 결속한다.
`/tmp` 보존은 영구 backup/RPO 수용이 아니다.

## 실제 환경과 미완료 조건

기존 고정 CA/endpoint·원래 kubeconfig FD와 공식 bounded JSON reader로 실제 환경 확인
8명령/8 exit0을 수행했다. subject/namespace·세 node UID/boot/Ready와 Spark helper UID/image/
Ready/restart를 대조했다. label·metadata이지 loaded module/실행 권한·source·GPU 가용성·
현재 Credit/정산의 증거가 아니다. 초기 helper는 YAML 모듈 부재로 API/자격 FD 전 실패했고,
기존 공식 config-view JSON reader를 재사용해 보정했다. 의존성 설치/lock 수정·자격 출력/커밋은0이다.

실제 exec/GPU/source/제품 DB/host·노드 변경·설치/중앙 전환은0이다. 실제909 prefix/capsule과
중앙 image는 그대로이며 이번2모듈은 아직 배포하지 않았다. 보존35DB 접근·시작·migrate·
신호 및 역사 Raw/Gap/Unknown/Credit/slot 변경도0이다.

다음 **P1-O3/R2**는 이 관측을 같은 실제 원래 primary/daemon/Node/user/source/S1의
Raw/archive/headACK·응답 유실/재전송/재시작/current, 적격 exact580 allocation/backing/
공유·위임/지연/firmware와 독립 end/fence의 완전한 composite에 결합하는 것이다. 현재 NVML
v1의 지원 공백이나 독립 물리 backend 미수용은 이 결속으로 해소되지 않는다. 단순 close/ACK·
부분 목록·free0/합성 fixture로 권위를 만들거나 완료 설치/actual64/CAS·ALL/reset을 반복하지 않는다.

중앙 실제 비영GPU/LWS 정산·지원 다중노드→동일P2 공식 offline/TLS/분리DB·API/CLI/worker/
사용자 여정·복구→고정P3 운영/배포·복구/RC·최종 전체 회귀가 남으며 **첫 배포판 미완료**다.

# 기존 구현 이력 — 같은 원래 S1의 Root·task·private file·native reference 연결

2026-10-23 KST · 기준 `40fc9ce` · v0.829 후속 · schema064. [검증](../evidence/original-root-lineage-2026-10-23.json).

P1-O3/R2-A의 공개 wrapper 증거 경로를 보완했다. 직전 세 미지원 census hook을 다시 시도하지 않고, 이미 수집하는 **한 원래 ROOT_FREE Raw** 안의 관측을 연결한다. 새 hook/수집기·wire profile·API·SQL·회계기·제품 gate는 없다. 기존 pilot 보존/위험 분리 새 수용 방향 승인은 유지하며 다시 묻지 않는다. **GB10 물리 반환 backend와 첫 배포판은 미완료**다.

## 구현과 관측의 의미

[기존 decoder](../../packages/agent/src/gpu_platform_agent/rm_root_free_decode.py)의 `RootObservation.lineage`에 불변 `RootLineage`/`FileLineage`를 추가했다. 기존 context/private-file/policy replay의 **원래 capture epoch와 native invocation/task/private generation**만 사용한다. 생성 task의 start_boottime, source NVFP와 실제 저장된 OS-info의 private birth task, native client interval과 관측 reference/퇴역 미관측 목록을 보존한다. PID·숫자 handle·다른 batch·후속 스냅샷·시간 근접성으로 결합하지 않는다.

같은 Root에서 source와 stored OS-info가 같은 private generation이면 같은 파생 노드를 재사용한다. 다른 file은 같은 task/PID에서 만들어졌어도 합치지 않는다. 관측되지 않은 OS-info birth는 `None`으로 남기며 source/PID로 채우지 않는다. 초기 wake 발신자 관측 체인은 상한 내에서 따라가되 **실제 부모 프로세스나 Unix FD 상속/위임 전체를 증명하는 것으로 해석하지 않는다.**

native client/reference interval, private cleanup, close/Free 응답은 서로 다른 관측이다. 각 clock domain을 비교·통합하지 않는다. 합성 원문에서 다음 두 경우를 그대로 구별한다.

| 관측 사례 | native client | private file cleanup | 매칭/소비된 Root Free 응답 |
| --- | --- | --- | --- |
| 원래 close-bound 응답 | 퇴역 미관측 | 반환 관측 | 성공 관측 |
| 명시 native Free, Unix close 없음 | native 반환 관측 | 반환 미관측 | 미관측 |

어느 행도 물리 반환이 아니다. 빈 관측 reference 목록/퇴역 미관측 목록도 전체 reference 부재/완결을 뜻하지 않는다. 원래 unresolved 이유를 지우지 않는다. process birth/전체 Unix FD 수명/firmware 완료/physical/accounting 권위는 파생 뷰에서도 생성 인수로 올릴 수 없는 false다.

## 기존 생산 경로 연결과 경계

기존 `OriginalRMHistoryCapture.retain`이 같은 Raw COMMIT 뒤 이 decoder를 호출하므로 새 뷰는 `last_root_free`에서 제공된다. 원래 `_dispatch_scope` 현재성 재검사·CAS·불확실 COMMIT의 원문 재사용·Gap/정리·키 없는 재시작·archive/head/ACK는 그대로다. 파생 뷰는 journal의 새 사실/서명으로 저장하지 않는다. 원래 raw/frame/signature/timestamp/전송 조각 크기·해시를 바꾸거나 새 mode로 재해석하지 않는다.

S1 생산 경로와 local API/archive 양쪽 설치 모드 시험에서 새 lineage를 확인하면서 원래 Raw/서명·ACK·비영 Credit/예약 보존을 회귀했다. 여기서 GPU/kernel/OCI/source 입력은 **합성**이며 DB/mTLS/API/archive와 새 decoder process는 실제 로컬 실행이다. 이 시험이 실제 pilot source/GPU 수용은 아니다. 새 wheel/image/설치/제품 전환·실제 cluster/host/DB/Unknown/원문 반출은0이다. 기존 pilot DB149지문/Unknown180을 이번에 재조회했다고 표시하지 않는다.

## 시험·실패 보존·다음 개발/시험

고정 source4038에서 관련7파일 **124수집/124실행/124통과**(신규18/기존106)·372phase·JUnit893.263초·실패/오류/skip0·경고4(기존 Starlette2/멀티스레드 fork2)다. 원래 pytest/driver exit0·소스 전후 일치·새 /tmp PostgreSQL fixture teardown 성공/pidfile0·전체 프로젝트 수집/실행0이다. Ruff/format·mypy1모듈과 문서 검사를 수행한다. 보존35DB·SQL001..064·uv.lock·원본11/동결 자료·역사적 원문은 수정하지 않는다.

신규18은 같은/다른 task·최초 wake 발신자 양방향 체인·동일 TGID의 다른 thread·같은 task의 다른 file·OS-info unknown·native Free/Unix close의 분리·capture epoch 분리·잘못된 birth/체인·권위 인수 거절과 실제 새 process의 같은 원문 재해석이다. 기존 S1/전송/해석 회귀에는 CAS/holder 상실·불확실 read/COMMIT·fork/현재 권한·동시 중복·ACK 유실·부분/순서 역전·철회·archive/keyless restart·Credit 보존이 포함된다. GPU 물리 증거를 합성 시험으로 대체하지 않는다.

최초 후보는35수집/34통과/1기대값 실패였다. Unix close가 없더라도 해당 합성 원문에는 명시 native Free가 들어 있어 interval이 `(2, 8)`이었다. 올바르게 분리한 제품 decoder를 약화시키지 않고 시험 기대값을 고쳤다. 원래 실패 기록은 보존하고 최종124에 합산하지 않았다. 감사 `/tmp/gp-root-lineage-final.k33nYbsf/audit-result.json` SHA `e963d1f5dab3ea2a4bb5a5290625175202847f47e1eeee858cd39dbfdee0153a`·raw1689/최초5 참조·직전1478/도구161 보존이다.

**다음 P1-O3/R2-A:** 기존 원래 pidfd/process cut의 `UserView`에 이 Root 관측을 **동일 decoded Raw/lineage 객체·cut 이후 invocation**으로 선별 연결한다. cut 이전/helper Root·다른 batch/capture·동일 PID·상실한 원래 holder를 채택하지 않는 시험을 함께 수행한다. 이어 client/객체/backing·전체 FD/VMA·GSP completion/독립 end/fence의 미완료 조건과 승인된 새 대상의 물리/제어/예산 분리를 닫는다. 같은 공식 source/S1/current·내구 Raw/archive/headACK→동일 실제 사용자 GPU/LWS 비영 중앙 정산·지원 다중노드/P2 live→고정 P3 운영 공동 복구/동시·in-flight·최종 전체 회귀/runbook/RC 순서를 유지한다. 새 tenant/SQL/과거 Gap 소급 증명·미지원 hook/ALL/서비스 중지 재시도는 하지 않는다.
