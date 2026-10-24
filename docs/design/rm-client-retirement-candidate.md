# 클라이언트별 지연 정리 요청·반환 해석 후보

2026-10-24 · v0.829 후속 / schema064 · 기준 `6782988e6de3049fd5b664d76a88da2cb04aeddd`.
[검증](../evidence/rm-client-retirement-candidate-2026-10-24.json) · [현재 상태](status.md).

## 필요한 증거와 이번 정적 확인

P1-O3/R2의 RM 대안은 close/PID 부재가 아니라 해당 실행의 원래 클라이언트·공유/위임/지연 자원과 firmware 완료를 연결해야 한다. 공개 580.178.04의 `serverFreeDisabledClients()`는 클라이언트마다 높은 우선순위 자원 처리와 나머지 처리를 구분한다. 내부 `serverFreeResourceTree()`의 개별 반환값을 집계 sweep의 결과로 전파하지도 않는다. 따라서 sweep 반환0·첫 단계0·disable-only·invalidate-only를 전체 정리 성공으로 승격할 수 없다. [공개 구현](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/libraries/resserv/src/rs_server.c)과 [close/지연 callback](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/arch/nvalloc/unix/src/osapi.c)을 대조했다.

기존 봉인 archive SHA와 공개 배포 module SHA를 다시 확인하고 소스4개를 archive bytes와 대조했다. 공개 ELF에서 `serverAllocClient`·`serverFreeResourceTree`·`serverFreeDisabledClients`의 정의를 확인했다. 이는 현재 loaded module·native C ABI/offset·probe 등록 가능성이나 실제 수집 성공의 근거가 아니다. 새 host exec/BPF/관측/GPU/reset/OS/driver/DB/source 작업0이다.

[공식 NVML 계약](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html)은 현재 사용한 process-detail API를 Hopper 이상 fully supported 장치로 한정하며, [ALL 정의](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceStructs.html)는 세 부분 목록 외 다른 유형도 포함한다. [Spark release notes](https://docs.nvidia.com/dgx/dgx-spark/release-notes.html)의 조회 시점 스택은 OS7.6.0/driver580.178.04다. 이 문서 조회를 새 host 검증/업데이트나 ALL 문제 해결로 표시하지 않는다. 부분 목록 합치기·TITAN의 성공 코드만으로 지원 범위를 넓히거나 Spark driver를 강제 변경하지 않았다.

## 구현한 로컬 계약과 경계

[후보 해석기](../../packages/agent/src/gpu_platform_agent/rm_client_retirement_decode.py)는 새 명시 `rm-native-client-retirement-candidate-1024` 복합 입력만 받는다. 기존31-frame Root-Free를 내부에서 그대로 해석하고, 별도3frame의 원래 클라이언트 birth 최대64개·클라이언트별 free 시도 최대128개를 결속한다. 합계34frame/355152byte다. 실제 producer·S1의 accepted mode에는 추가하지 않았다. 기존31/35/37/39 입력·역사 Raw를 이 후보로 relabel하거나 사후 보완하지 않는다.

phase·중복 snapshot·count/clock·남는 bytes·원래 Root ordinal·birth 성공/반환 전후·각 시도 경계를 검사한다. 한 decode 내부의 원래 Root 객체만 참조하고 PID/숫자 handle/가까운 시간·별도 decode·옛 capture로 빈 신원을 채우지 않는다. birth 누락 Root도 원래 객체로 남긴다. pending status는0이 아니라 None이며 실패·중첩 시도·세 요청 flag와 free_state/free_flags·반환 register/parameter status를 모두 보존한다. 같은 후보 clock의 순서만 비교하며 기존 native/Root/GSP clock과 합치지 않는다.

`full_tree_call_returned_zero`는 세 제한 요청 flag가 없고 두 관측 status가0인 **호출 관측**일 뿐이다. 요청의 다른 state/flag 의미, 내부 child 실패, target GSP 완료, alias/backing 반환이나 native reference 퇴역을 증명하지 않는다. 기존 Root의 matched response·미해결 이유·reference 이력도 고치지 않는다. 현재성은 해석 전후 재검사하지만 시험 양성 callback은 TEST이며 실제 source 인증이 아니다. S1 통합/source 인증/firmware 완료/physical/accounting 및 native reference 퇴역 권위는 생성 인수로 올릴 수 없는 false다. 새 journal·SQL·회계기·중앙 보고/정산 경로는 없다.

## 실행한 시험·보존

안정 소스4236파일의 **6전체파일154수집/154실행/154통과(신규43)**·462phase·JUnit194.782초·오류/실패/skip0·기존 경고2·원래 pytest/driver exit0이다. 신규43은 세 flag/두 status 조합20, 누락/pending4, 두 단계/중첩1, 잘못된 count/clock/원래 Root/상태/꼬리/부모 원문16, 권한 상실/4동시 재생1, 새 isolated Python process 재생1이다. 마지막 시험은 합성 bytes의 cold 해석이지 센서/holder/source 복구가 아니다.

기존 Root/close/Free/client-context/Root-lineage를 회귀했다. 초기 후보42통과는 가산하지 않았고, 초기 mypy의 빈 list 타입 주석2개를 보완한 뒤 최종 관련 전체를 실행했다. 최종 실행 전후 source SHA가 같고 Ruff/format2파일·mypy1모듈·diff4검사 통과다. 실제 cluster/GPU/DB·전체 프로젝트 수집/전수 실행0이며 SQL001..064/uv.lock/원본11/동결45·옛 Raw/Gap·보존35DB는 변경/접촉하지 않았다.

감사 `/tmp/gp-client-retire.1IqhbqH7/audit-result.json` SHA256 `f993ff252db798f01c171a2a045d766d7527216d2f424be8cb04c955ba546adf`/19참조가 원래 시험/소스/공개 입력을 결속한다. `/tmp`는 영구 외부 backup/RPO 수용이 아니다. 새 wheel/capsule/설치/중앙 image/CAS·62 재장착은0이며 직전 prefix3d7913d9/중앙9b591ea4가 이 후보 또는 직전 currentness 보정을 포함한다고 표시하지 않는다.

## 다음 필수 구현·시험

**P1-O3/R2:** 다음은 원래 native Root 생성 창의 server/client 신원을 지연 worker까지 CAS로 보유하는 실제 producer다. 위 두 public 경계의 entry/return 후보와 generation 재사용·동시 호출·실패/불명 반환·누락/상한을 검증하고 target별 GSP 요청/응답/consumer를 같은 실행에 연결해야 한다. 공개 ELF symbol 존재를 현재 probe 가능성으로 바꾸지 않는다. 새로운 node-global probe/수집 효과는 현재 대상·권한·영향과 기존 승인을 대조하고, 기존 단회 unarmed62 승인을 새 지점/arm/sample 승인으로 확대하지 않는다.

후보34는 로컬 Root 계약 시험용이며 **실제 수용에서 기존39-frame VMA/context 범위를 버리지 않는다**. producer와 wire를 통합할 때 기존39+새3=42frame/명목366736byte의 전체 provenance·원래 source/S1/Raw COMMIT/archive/headACK·유실/재전송/재시작/current를 유지해야 한다. 아직 이42형식의 native/ABI/수집/전송 구현 또는 수용이 있다는 뜻이 아니다. 독립 allocation/backing/전체 FD-VMA/공유·위임/deferred/GSP/end/fence가 적격해지기 전에는 새 LWS/Unknown을 늘리지 않는다.

이후 같은 실제 사용자 GPU/LWS의 기존 중앙 usage/release·원장·Credit 비영 정산과 지원 다중노드/진척·ETA/중지/drain→동일 설치P2 공식 API/CLI/worker 여정/복구→고정P3 지원 범위·동시/in-flight·민감 공동 복구/RPO-RTO·최종 안정 source 전수/RC가 필수다. API404/Pod 종료/누락/timeout/fixture·서명·ACK·호출0으로 물리 반환/fence를 추정하거나 Unknown/Credit/slot을 SQL·새 tenant로 우회하지 않는다. **독립 반환 backend와 첫 배포판은 미완료**다.
