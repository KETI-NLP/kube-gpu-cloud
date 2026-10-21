# P1-O3/R2-A — 실제 kernel의 original capture 결속과 Root 관측 요약

2026-10-22 / 기준 `4785ea4` / 개발 v0.829 후속 / schema062.
[검증](../evidence/kernel-root-free-capture-2026-10-22.json) · [현재 상태](status.md).

## 실제로 진행한 범위

직전의 bare CUDA kernel 검증을 반복한 것이 아니다. 이번에는 GPU 효과 **이전**에 기존 Root-Free capture를 arm하고,
원래 자식의 pidfd/birth·user cut을 보유한 다음 같은 고정 kernel의 allocation·대기·계산·정리·종료를 관측했다.
같은 승인 Spark GB10/580.178.04·kernel7.0.0-1019·원래 node/helper UID·boot/현재 권한을 직전·직후 확인했다.
원래 helper의 기존 dependency prefix에서 현재 모듈101개를 메모리로 실행했다. 전체 제품 신규 설치/rollout은 아니다.

기존 승인 profile의 hook48/map80/observer FD227만 사용했다. 자기 임시 cgroup은 memory2GiB/pids64이며,
신규 hook 종류/권한/RBAC·host 설치·서비스/OS/driver 변경은 없다. GPU 자식은 UID/GID65532·cap5종0·NNP1이다.
기존16KiB 출력·4096값 `3*i+7`이 일치했고, kernel launch1회·CUDA28회(status0 25/예상600 3)·명시 module/context
정리·원래 자식 exit0를 확인했다. 16KiB는 context/module/JIT 내부 전체 영향 상한이 아니다. JIT cache는 껐다.

같은 native404호출/task4의 **단일 Raw31 frame/347408 bytes**를 개발 호스트 private 파일 및 디렉터리에 fsync하고,
ACK를 받은 뒤에도 원래 pidfd를 보유한 채 live current28검사로 해석했다. Free copy12/receipt6·outer close34를 수집했다.
원래 Root4/private2의 고유 TX/RX·기대 consumer와 RX RPC/parameter status0가 연결된다. TX의 `0xffffffff`는
RX 성공 status와 혼동하지 않는다. native reference4/retired0·해석의 unresolved94는 그대로 보존한다.
Root1의 outer return 관측만으로 typed Free를 만들지 않으며 모든 control Root의 Free를 전역 새 필수 조건으로 삼지 않는다.

원래 자기 links/FD/cgroup 정리·부모 FD 집합/기존 cgroup controls·siblings 복원·probe miss0/정리 오류0/exit0이다.
host 기존23manifest/parent·제품4개/Secret/Deployment UID·전체 및 비-release 해시는 전후 같다.
제품 DB/Unknown/Credit/slot·보존35DB 쓰기/접근은 없다.

## 관측 요약 보정의 계약

기존 `rm_root_free_decode`는 원래 Root/outer binding을 먼저 만들고 Free 요청/응답을 별도로 해석했다.
따라서 Root에는 `typed-firmware-root-free-response-unresolved`만 보이고, 이미 같은 Raw에서 연결된 RX/consumer는
copies를 별도로 읽어야 했다. 그 미해결 문구 자체는 **적격 firmware 완료를 입증하지 못했다는 의미로 유효**하다.
이를 지우거나 완료/물리 판정을 뒤집는 대신, 기존 binding을 상속한 불변 `RootObservation`에 관측을 별도로 연결한다.

`matched_responses`는 이미 검증된 같은 Raw의 RX 객체만 참조한다. 원래 invocation과 source/client private 세대가 같고,
엄격한 고유 TX/RX 대응을 통과해야 한다. 다음 세 관측을 분리한다.

- `typed_response_observed`: 고유 대응 RX를 관측했다.
- `expected_consumer_observed`: 그 RX의 원래 consumer를 관측했다.
- `successful_consumed_response_observed`: 그 consumer와 RX의 두 status0를 함께 관측했다.

이는 하나 이상의 **관측**이며 전체 Root/queue/firmware retirement의 전칭 판정이 아니다. 다른 Root/세대의 결과 채택,
가장 가까운 sequence 선택·중복 해소 추정은 없다. 기존 unresolved·copy/receipt·Raw·S1 wire·회계 경로는 바꾸지 않는다.
반환 직전 현재성을 다시 검사하며 inherited firmware/physical/accounting 플래그와 Inventory의 source 인증은 모두 false다.
새 회계기·source 권위·release 조건·필수 GPU 조건을 만들지 않는다.

## 검증 수준과 남은 조건

보정 후 source2097의 **실제8파일127 수집·실행·통과(신규9)**·실패/오류/skip0·381 phase·원래 pytest/driver exit0와
정적4/exit0를 대조했다. 지정9파일의 필터 제외231개는 통과에 더하지 않는다. 다른2093 source·새 `/tmp` PG 정리와
literal ID/phase/JUnit을 대조했고 DB35/실제 GPU·cluster에 접근하지 않은 로컬 시험이다. native 입력은 합성이며
PG·서명/S1/outbox·API/archive는 로컬 fixture 경로다. 경고3은 기존 의존성2/의도적인 fork 경계 TEST1이다.
다른 private 후보16/18과 수정 전 같은 source의65/195 phase·옛 전수를 합산하지 않는다. 이번 전체 수집/실행은0이다.

실제 capture/수정 전65를 포함한108자료 감사 SHA는
`7fa186a28cfd801782866332ec0b53bc6eb3c789e962f1f0ae27369ebef28e0c`이며, 보정 소스/최종127/CPU 재해석의
별도26자료 감사 SHA는 `4257112359a76d0d093592f8d0f549cb8cdcce15600d8ad5fa81eb19435c4ae7`다.
원래 전체 source/도구·SQL001..062·uv.lock·원본11/동결45·이전 봉인은 지정4파일 변경 외 보존했다.

실제 capture는 위 기준 커밋의 기존 decoder로 수행했다. 보정 후 동일 원문을 CPU로 다시 해석한 결과는 **저장 Raw 재해석**이며,
새 live current·새 actual GPU 실행·제품 S1 인증으로 표시하지 않는다. 원문 hash와 unresolved94를 유지하고 Root4의 관측과
Root1의 미관측을 분리한다. 로컬 S1/전송/API/archive 시험의 native 입력은 합성 fixture다.
생산 모듈1/TEST3만 바뀐 개발 소스이며 현재 제품 image829에는 이 요약 보정이 아직 반영되지 않았다.
새 kernel/trace/capsule/image를 다시 공급하거나 완료한 DB 자격 격리·OS 검사를 반복하지 않았다.

이번 실제 scope의 source/execution 값은 **unqualified capture label**이다. GPU 전 cut을 잡았다는 사실과 제품의
원래 signed Begin/Ready/Create/Start 및 현재 source 신원 결속은 다르다. private fsync ACK는 제품 archive/headACK가 아니다.
SDK cleanup/정상 종료·Root Free 응답을 full FD/VMA·지연 작업·독립 end/fence·물리 반환이나 중앙 정산 권위로 승격하지 않는다.
옛 Unknown의 누락된 signed 원문/수명도 이 새 capture로 소급 채우지 않는다.

**다음 개발·시험:** 이미 검증된 kernel/capture를 반복하지 않고, GPU 전 원래 product source/S1 Begin/Ready와 user cut·현재
holder를 같은 실행에 결속하고 기존 내구 Raw→archive/headACK·응답 유실/재전송/재시작을 실제 경로에서 검증한다.
기존 `runtime_gpu_host_runtime`의 `rm_history_observation` 선택→`OriginalRMHistoryCapture.start`의 Begin/Ready/arm→
원래 `scoped_runc` Create 완료에서 `runtime_target_driver.bind_process`/`process_window`→Start 전
`check_process_window(live_window=True)`→`retain_rm_history`/동일 recorder의 relay 경로를 재사용한다.
새 fork wrapper가 가짜 Begin/Ready·Create 완료 marker를 만들어 이 경로를 대체해서는 안 된다.
적격 독립 allocation/end/fence/전체 FD-VMA와 현재 중앙 심사→같은 사용자 GPU/LWS 비영 정산·지원 실제 다중노드/
진척·ETA·중지/drain→동일 설치 P2 공식 사용자·복구→고정 P3/RC·RPO/RTO·최종 안정 source 전수 순서는 유지한다.
동일 승인 재요청·새 tenant/project/source/SQL/timeout 우회·완료 OS/ALL/DB 공급 반복은 하지 않는다. **첫 배포판 미완료**다.
