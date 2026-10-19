# v0.800 — native active 누락 원인 확인·같은 S1의 진단 원문 결속

기준 `8bc5c47`/v0.799/schema062. [검증 기록](../evidence/native-page-guard-s1-2026-10-20.json). P1-O3/R2-A의 실제 pages10/13을 세분화하고 원문 보존 경로를 연결한 증분이다. 오류를 지우거나 새 source로 과거 누락을 증명하지 않는다. 기존 중앙 usage/release·원장·Credit·현재 권한·CAS·불변 이력은 유지한다.

## 확인한 실제 원인과 아직 모르는 것

같은 승인 Spark/helper의 자기 cgroup2GiB/64PID·UID65532/cap5종0 자식에서 **system-pages10건과 contiguous-pages13건 전부 create-entry의 `native_active_missing`**을 확인했다. 단순한 비영 할당 반환이나 worker/순번/세대/CAS 오류로 뭉쳐 보고하지 않는다. 이는 해당 진입 시점에 같은 thread의 native active map 행이 없었다는 사실이다. 이 사실만으로 정상적인 dispatch 바깥 할당인지, 미관측 실행 경로인지, 누구의 전체 GPU 자원인지 결정할 수는 없다. 관련 할당을 버리거나 성공으로 바꾸지 않는다.

이전64행 진단과 기본 native/typed profile은 그대로다. 새 명시 v2 진단만 4phase×32reason의128행을 사용한다. 기존16reason과 별도 native epoch/scope/arm/worker/active/ordinal/generation/row guard를 구분하며 예약 slot은 항상0이다. 공개 NV_STATUS/BPF errno 외의 상태/주소를 내보내지 않는다. default218개(기본210+이전 pages8) BPF vector는 byte 동일하다. 모든 진단 실패는 원래 error 증가·native admission 차감으로 이어진다.

같은31 hook/56 map/152 observer FD를 유지하고 두 map value만 총3072→6144byte로 늘렸다. 전체 map value761728byte(커널 부가 메모리 제외)·native1024/task256/resource1024 한도다. 새 hook·cap/RBAC/Secret·host 설치/서비스·노드 설정 변경은 없다. 원래 owner/thread·scope/map identity·현재성·단회 수명과 자기 정리를 유지한다.

## 명시적인 제품 진단 profile과 원래 S1

`runtime-original-rm-task-page-guards-1024/v1` / `rm-native-task-page-guards-1024`만 기존20frame와 두 진단표를 같은22frame/255440byte로 수집한다. 기존 actor/원래 S1의 Read intent→단회 seal/sample→서명 Raw COMMIT→해석 순서를 재사용한다. 커밋 전 해석·부분 표만 별도 성공 기록·새 journal/source/key/회계기는 없다.

Raw 커밋 뒤 `last_page_guards`를 순수 재생한다. 그 다음 기존 typed decoder도 검사하므로 native active 누락10/13이 있으면 **같은 원래 Raw와 보고서를 보존하고 End=Gap**으로 정리한다. 단순히 진단표 합계가 맞는다는 이유로 전체 chain을 수용하지 않는다. 새 profile은 user task window/UserView를 공급하지 않으며 모든 실행·physical·정산 권위 flag는 false다. 이전 Gap의 mode/서명을 바꾸지 않는다.

전송은 기존 `gsp-diagnostic-chunks-v2`·8192byte 조각·signed record524288byte/최대64조각/69sequence와 기존 outer batch 한도 그대로다. 첫 Begin mode와 schema·source/pod/scope/key/session·offset/digest·재조립 원래 서명을 검사한다. 두 진단표도 동일 Raw hash/서명에 포함된다. 31개 u32 ID·62개 u64 miss·sequence/time 상한·false metadata를 사용한 고정형 최대 Raw는518405byte로 기존 한도보다5883byte 작았다. 원문 서명·ACK가 physical/fence나 original-source attestation은 아니다.

## 실제 collector와 LOCAL 제품 경로를 구분

첫 실제 실행은 v2 private20frame+진단표로 원인을 확인했다. 이후 S1 profile 추가 뒤 **최종 고정 소스의22frame collector를 별도 원래 자식에서 실제 확인**했다. 각 실행은 독립 epoch이며 둘의 호출·세대를 합치지 않는다. 최종 실행의 native404/clock808/error0·원래 task4/initiator `[0,1,1,1]`·원래 cut root에 연결된404개, opaque63/인식된 native 비영1을 확인했다. opaque63은 CUDA 실패63건이 아니다.

최종 CUDA25 API(0:22/예상 pending600:3)·16KiB 데이터·자기 정리/exit0·probe miss0다. GPU 이전부터 원래 pidfd를 유지하고 finish→양성 종료/회수→관측 seal/sample→Raw file/dir fsync→SHA ACK 뒤에만 해석했다. 관측된 system34/contiguous32/DMA109세대는 전부phase27이며 부모 FD/cgroup/controller/sibling 복원·자기 빈 cgroup 제거를 확인했다. 전체 typed chain은 여전히 `rm-native-resource-chain`으로 거절된다.

**실제 private fsync ACK는 live 제품 S1/중앙 head/ACK가 아니다.** 원래 양성 user pidfd 종료 증거를 제품 S1/user-window에 결속하는 작업도 아직 남는다. 실제 제품 namespace의 API/worker image는 v0.718이며 이번 변경의 설치/rollout0이다. 기존770 payload/46 regular/22prefix/제품6 Pod와 기존 Unknown/Credit/slot은 보존했다.

LOCAL 원래 S1/actor/SQLite와 synthetic kernel bytes로 커밋 전 해석 금지·동일 재시도·부분/불확실 커밋·철회·stale CAS·fork·Gap/자기 정리를 검증했다. 새 `/tmp` PostgreSQL/API/outbox/archive에서는 원래 End=Gap 원문의 유실 ACK·keyless restart·중복/순서 경쟁·불변 receipt·부분 ACK·현재 철회·비영 Credit/예약/quota/원장 불변을 검증했다. 이것을 실제 allocation/fence·사용자 LWS 정산 수용으로 표시하지 않는다.

## 고정 소스 시험·빌드·보존

source1933 관련38파일1453건을 수집·실행·통과했다(신규195: native guard162/S1 26/중앙 전송7·실패/오류/skip0). literal ID 네 shard의 중복/누락0·364/363/363/363건·590.01/639.04/582.49/499.65초·경고2/4/2/4회다. 준비195/1/26/7·초기 lint35·사적 post의 변경 전 source-guard 거절/compat wrapper TypeError는 별도 보존/가산0이다. 원래 독자 실행 중 코드/기대값 변경·중단/재시작0이다.

정적5exit0·14 source mypy, 기본210+기존pages8 BPF byte·old wire/reference 동일, offline agent344/evidence80/server343 source의 build3/combined import1/new profile import1 exit0을 확인했다. 전체 회귀는 수집/실행0이다. raw295/audit `a0354bb9`/result `abebfa7a`·옛raw238/SQL62/uv.lock/원본11/동결45·기존 설치/제품6 보존·자기 live0이다. DB35 I/O·업무 source/Unknown/Credit/slot/정산 쓰기·Unknown 재조회·설치/rollout0이며 검토/커밋/작업 트리는 같은 사적 root 후속 기록을 따른다.

## 남은 필수 작업

native active 없는 pages의 **원래 task/실행 구간·dispatch 바깥 경로**를 포괄하는 전향적인 소유·세대 계약을 구현·실패/경쟁 시험한다. 누락된 행을 늦게 다른 호출에 붙이거나 무시하지 않는다. 원래 보유 user pidfd의 양성 종료와 종료 후 원문을 동일 S1에 결속하고, 현재 권한 상실/404/handle 교체/재시작/종료 경쟁과 실행용 live 검사 분리를 검증한다.

그 뒤 독립 allocation/end/fence·전체 FD/VMA/위임·opaque/deferred/GSP·whole factory/live source/S1 → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전체 회귀다. 새 project/source로 Unknown 우회·전역 heap0/PID 안정성·선택 기능 확대0이며 첫 팀 사용 배포판은 미완료다.
