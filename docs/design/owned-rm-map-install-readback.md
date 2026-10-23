# ARM890 실제 설치·RM map readback 거절·비민감 진단

2026-10-23 KST · 산출물 기준 `9fd8b72` · v0.829 후속 · schema064.
[검증](../evidence/owned-rm-map-install-readback-2026-10-23.json) · [원래 계약](owned-rm-user-mapping.md).

## 이번에 수용한 범위

고정 source4097·도구161에서 제품 wheel7/의존31과 전체 frontend 입력 manifest에 결속한
ARM native3를 offline 빌드했다. 공식 v6 capsule은138,567,680byte이며 SHA는
`8288c31d077edcfa98becef8914ba48732ee8656c090fb89bf90758044d25206`이다.
manifest SHA는 `c52eed03a5dc8d9b1eab222e85ad7ad37f2a267a20cf523468eaaa17c2223c4c`다.
자격·키는 포함하지 않았다. AMD 새 venv에서 CLI27/import42·의존31 offline smoke를 확인했다.

현재 cluster/namespace/node/helper UID·boot·권한과 기존 승인 hostPID/Unconfined·세 capability·
RO host root/RW platform parent 범위를 대조했다. 제품 core4+OIDC5개의 UID/spec/image/Ready를
**설치 전에** 저장했다. 새 temporary installer/deny-network policy2개만 생성하고 공식 installer로
새 불변 prefix `/var/lib/gpu-platform/runtime-pilot-d046e69cbbac5881b5a74c7e7022614d`에 단회 설치했다.
payload890 SHA·artifact45 SHA·CLI27·핵심16 import·Map48/MapFD56/Unmap32·35frame 등록을 확인했다.
native 버전3/config dump와 authority FD 없는 frontend의 예상 exit2를 확인했으며 daemon을 시작하지 않았다.

임시 Pod UID `8bee77ac-09f4-421a-9687-7501ab22ef23`와 policy UID
`262bd10c-1e1c-4a31-b824-b6ca15b10f5f`만 조건부 삭제하고 API 객체 부재를 확인했다.
이 둘은 삭제됐으며 새 설치·공급 산출물·원래26개 prefix와 stage는 보존했다.
같은 새 prefix device66306/inode14289773를 helper에서 다시 열어890 SHA/import16을 검증했다.
이것은 비활성 설치 수용이지 source/hook/사용자 GPU/정산 수용이 아니다.

## 실제 단회 syscall 결과: 성공 아님

같은 Spark node UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`, boot
`740756ad-e5bb-4547-8f43-85c3dba85604`, driver580.178.04에서 기존 helper UID
`5a209c69-1b17-49fe-bf2c-6e3d564e8750`와 설치된 원래 제품 probe를 사용했다.
새 FD/root/자기16KiB sysmem·고정 문맥 없는 mmap 거절→RM 문맥 요청의 단회 검사다.
새 권한·hook/BPF/perf·source·키·원문 반출·서비스/driver·GPU VA/channel/compute는 없다.

문맥 없는 mmap의 알려진 EINVAL 이후 Map 응답 equality gate(설치본202행)가 **ValueError로 거절**했다.
정식 positive mmap까지 진행하지 않았고 반복하지 않았다. 원래 probe 외부 exit1을 보존했다.
소유 정리 경로 뒤 원래 FD 집합3→3 복귀와 현재 권한/UID/boot·기존26개 prefix/parent 보존을 확인했다.
이는 RM Unmap 성공·callback 수집·모든 backing/alias 종료·물리 반환/fence의 증거가 아니다.
실제 제품5개는 설치 전→검사 후 UID/spec/image가 같고 모두 Ready1이다.

기존 generic error에는 어느 readback 필드가 달랐는지와 status가 없다. 따라서 **원인은 미확정**이다.
[공개 dispatch](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/arch/nvalloc/unix/src/escape.c)는
MapMemory 호출 전에 cache DEFAULT를 설정하고 이후 응답을 사용한다. 이 사실만으로 실제 마지막
flags/status가 무엇이었는지 추정하지 않는다. cache 조건 완화·driver 교체·동일 실패 반복은 하지 않았다.

## 로컬 구현·최종 시험

동일 equality gate에 실패한 **고정 필드명**과32bit 공개 status/flags만 표시하는 bounded 진단을 추가했다.
Root/device/memory handle·FD값·offset/length값·RM 주소 token·원문은 메시지/args/별도 속성에 넣지 않는다.
수용 조건·정리 순서·단회 effect·현재성·소유 신원·실패 report 거절은 유지한다.
실제 실패의 값을 소급 생성하지 않으며 이 진단 변경은 **개발 소스에만 있고 설치본에는 없다**.
payload 개수가 같더라도 SHA가 다르므로 설치9fd8b72를 새 코드로 relabel하지 않는다.

코드 형식 정리 뒤4개 전체 TEST 파일은 **199수집/199실행/199통과**(신규8/기존191),
597phase·JUnit0.994초·원래 pytest/driver exit0·실패/오류/skip0·경고2다.
8개 필드 각각의 비민감 진단·거절·positive mmap/Unmap 미진행·소유 정리·재시도/report 차단을 검사했다.
기존 mapping/client/shared/probe의 실패/경쟁/현재성/foreign PID·TID/FD 교체 시험도 포함한다.
Ruff/format2파일·mypy1모듈·diff 통과다. 최종 시험 중source4097/도구161은 동일했다.
DB fixture/실제 DB/cluster 시험 호출0·전체 프로젝트 수집/실행0이다.
형식 정리 전199·직전734를 합산하지 않는다. 초기 잘못된 Ruff 경로127/format check1은 최종 성공이 아니다.

설치 감사 `/tmp/gp-own-map-capsule.Eg1EU1xk/audit-result.json`
SHA `93d798872cb8d530bf555d2f2a2e6c537039e32f255ddda2946c158e5e4921ce`는342참조를,
로컬 감사 `/tmp/gp-map-readback.zzokzQJ6/audit-result.json`
SHA `82420f005bd119e6b21c6b3d4ac6539d55d993c1daba2f3ec94bc54ccdb472f4`는34참조와 앞선 감사를 결속한다.
cluster256명령 exit0과 probe 외부 exit1을 구분한다. compaction으로 post-cleanup 원래 외부 terminal은
재획득하지 못했으므로 그 exit0을 주장하지 않는다. 완료 receipt·하위26명령 exit0·소유 객체 부재와
설치 재개방 결과를 확인했으며 사후 파일만 보고 같은 phase를 재실행하지 않았다.
초기 cleanup-status wrapper의 import 오류는 읽기 전용이며 새 독립 조회로 부재를 확인했다.

## 다음 필수 개발·시험

P1-O3/R2는 **정확한 진단 변경 산출물 공급과 현재성 검사 아래 공개 readback 필드/status 확정**,
공개 ABI/동작에 근거한 보정과 실패/경쟁/정리 회귀가 먼저다. 근거 없이 gate를 풀지 않는다.
이후 원래 arm 뒤 알려진 작업자의 새 file birth·실제 성공 VMA/close·별도 clone/open/외부 alias를
같은 사용자/holder/source/epoch·native seal/Raw COMMIT·archive/head/ACK/재전송/current에 결속한다.
진단용 helper를 실제 LWS/source 권위로 바꾸거나 만료 reader·옛 FD·과거 Gap을 재채택하지 않는다.
중앙 mode/CPU image 공급·CAS는 이미 완료됐으므로 자동 반복하지 않는다.

이어 독립 allocation/backing·GSP end/fence·위험 분리→같은 실제 LWS/GPU 비영 중앙 정산·
지원 다중노드→P2 동일 설치 사용자 여정→P3 공동 복구/동시·in-flight·최종 전수/runbook/RC다.
보존35DB·SQL001..064·uv.lock·원본11·동결45·서명 Raw/Gap·Unknown/Credit/slot은 보존했고
source365 반출0·DB 쓰기0이다. **첫 배포판은 미완료**다.
