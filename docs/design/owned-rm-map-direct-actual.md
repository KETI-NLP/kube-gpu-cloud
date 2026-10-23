# 자기 RM CPU VMA의 실제 성공·소유 정리 수용

2026-10-23 KST · 제품 source `71baa2e` · v0.829 후속 · schema064.
[검증](../evidence/owned-rm-map-direct-actual-2026-10-23.json) ·
[공개 ABI·로컬 보정](owned-rm-user-mapping.md) · [이전 실패 기록](owned-rm-map-install-readback.md).

## 원인과 보정

기존 generic 거절을 숨기거나 같은 실패를 반복하지 않았다. a6c32b5 진단의 별도 고정 산출물에서
실제 status0/flags03008000·불일치 flags만을 확인했다. [nvos.h](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/common/sdk/nvidia/inc/nvos.h)의
MAPPING16:15/DIRECT1과 [mapping_cpu.c](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/kernel/rmapi/mapping_cpu.c)의
성공 sysmem memMap_IMPL 분기가 bit15를 설정한다. escape.c의 cache DEFAULT 초기화만 대조한
기존 기대값03000000이 불완전했다. driver/AMD/ARM을 근거 없이 원인으로 삼지 않았다.

71baa2e는 입력 flags0·READ-only mmap·원래 소유 신원/현재성/단회 효과·정리 순서를 유지하면서
**응답 전체가03008000과 정확히 같아야** 통과한다. 임의 mask·다른 cache/reflected/unknown bit를
허용하지 않는다. 검증된 원래 flags/token만 Unmap에 결속하고 주소·handle·원문을 내보내지 않는다.
기존 NO_MAP 기본값·source/S1/wire/API/SQL·중앙 usage/release·원장·Credit 변경0이다.

## 실제 공급과 실행

231시험 뒤 제품 코드가 같은 source71baa2e/4100파일을 고정했다. wheel7·의존31·ARM native3를
도구161/원본1409 SHA·전체 frontend manifest로 offline 빌드하고 공식 v6 capsule을 만들었다.
138,567,680byte/SHA `03ad8f167abf7b08d9e95a0d616e5dfd045ddf37b3e31c8334f0e7fb7c8fef8e`,
manifest SHA `f8b5b9aa5456100bf9591af0d2f7ef1d19bad3d7018329668846815f9e258b00`다.
새 prefix `/var/lib/gpu-platform/runtime-pilot-514251c67fcbbeb57fcd3d7efb0a15ae`에 공식 installer로
단회 비활성 설치했다. artifact45·payload890 SHA·핵심16 import·ARM CLI27·native 버전3/config dump와
authority FD 없는 frontend의 예상 exit2를 확인했다. AMD 새 venv offline CLI27/import42도 통과했다.

현재 cluster/namespace/node/helper UID·boot·권한과 기존 승인 hostPID/Unconfined/세 capability·
RO host root/RW platform parent 영향을 전후 대조했다. 기존28개 설치/parent를 보존하고 설치 전
제품 core4+OIDC5개의 UID/spec/image/Ready를 저장했다. 임시 installer Pod
`43c9115d-7fff-4100-ba75-ba33f9ef8684`와 policy `c1fa32bf-792e-44c5-961d-cd7b6f103e41`만
원래 UID로 조건부 삭제하고 부재·같은 prefix device66306/inode14302984 재개방을 확인했다.
새 prefix·산출물·stage는 보존했다. 앞선 진단 설치의 임시2개도 정리했으며 그 prefix도 보존했다.

같은 Spark node UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`, boot
`740756ad-e5bb-4547-8f43-85c3dba85604`, driver580.178.04와 기존 helper UID
`5a209c69-1b17-49fe-bf2c-6e3d564e8750`에서 **설치 제품 probe를 한 번** 실행했다.
자기 새 FD/root·16KiB sysmem의 문맥 없는 mmap EINVAL → 정확 RM 문맥/응답 → READ-only CPU mmap
→ VMA close → 원래 token RM Unmap → 자기 root Free/FD close가 성공 report와 외부 exit0으로 끝났다.
데이터를 읽거나 쓰지 않았으며 원래 FD 집합3→3·현재성·동일 prefix inode를 확인했다.
설치 전→probe 후 제품5개 UID/spec/image가 같고 모두 Ready1이다.

## 시험·증거 수준

보정 제품 코드의 최종 관련4개 전체 TEST 파일은 **231수집/231실행/231통과**(신규32/기존199),
693phase·JUnit1.085초·원래 pytest/driver exit0·실패/오류/skip0·경고2다.32개 bit 각각을 뒤집은
응답 거절·소유 정리·재시도/report 차단과 기존 client/shared/mapping/probe의 실패/경쟁/현재성을
포함한다. Ruff/format2파일·mypy1모듈 통과다. 시험 전후4099소스·도구161은 동일했고,
문서 checkpoint 뒤4100소스 산출물의 제품/TEST SHA가 그 최종 시험과 같음을 별도 확인했다.
뒤의 설치 수용 증분은 제품 코드 변경0·신규 pytest0이다. 이전199/734 또는 CLI를 합산하지 않는다.
전체 프로젝트 수집/실행0·새 PG/DB fixture0·보존35DB 접속/시작0이다.

진단 감사 `/tmp/gp-map-diag-capsule.Dt14Fhcz/audit-result.json`
SHA `ff3a61e61283afac7d1c829e28a9efd6535ec5b2a3525cd4e20c6f4408e71427`의420참조는
원래 진단 실패(exit1)를 보존한다. 로컬 보정 감사 `/tmp/gp-map-direct.p7vdQEv0/audit-result.json`
SHA `acf18b26f83967b48ee2daab5a44dfa4a4d96f1e4d8d4f2388dbde6998eb000c`는22참조다.
실제 성공 감사 `/tmp/gp-map-direct-capsule.WgqiWARH/audit-result.json`
SHA `2fe44b440196ca0480e044dc57e7be54b827ef44462eb2a41b1da4718e4c7f63`는420참조를 결속한다.
진단/성공 각각 cluster271명령exit0이며 별도 probe 외부 exit1/0을 구분한다.
이번 두 pipeline의 원래 Popen/terminal과 정리 사후조회도 exit0으로 보존했다.

## 남은 필수 조건·다음 개발/시험

이 성공은 **단독 helper의 자기 syscall/소유 정리**다. 새 BPF/perf/hook·arm/seal·source/epoch/holder·
Raw COMMIT/archive/head/ACK·실제 callback 관측·clone/open/외부 alias·GPU 연산/물리 반환·정산 수용0이다.
RM Unmap/root Free/FD 집합 복귀만으로 전체 backing/GSP 종료나 fence를 증명하지 않는다.
실제 DB catalog는 이번에 재조회하지 않았으며 운영자 DB/Unknown/Credit/slot 쓰기0이다.
SQL001..064·uv.lock·원본11·동결45·서명 Raw/Gap·source365를 보존했다.
중앙 CPU888/config9443·완료 parent0a63e6d2/head026a3f42는 변경하지 않았다.

**다음 P1-O3/R2:** 완료된 공급/단독 probe를 반복하지 않고 원래 observer를 arm한 뒤 알려진
작업자의 새 file birth·이 성공 VMA/close를 실제 수집해 같은 사용자/source/epoch/holder·native
seal/Raw COMMIT·archive/head/ACK/재전송/current로 연결한다. 초기 mmap은 clone/open과 구분하고
별도 clone/외부 alias 수명을 검증한다. 만료 reader는 정식 generation 절차로만 처리하며
source365 자격/원문 반출·기존 FD 재채택·새 source의 과거 Gap 소급 증명·Unknown 우회0이다.
이어 독립 allocation/backing·GSP end/fence·승인된 위험 분리→같은 실제 LWS/GPU 비영 중앙 정산·
지원 다중노드→P2 동일 설치 사용자 여정→P3 공동 복구/동시·in-flight·최종 전수/runbook/RC다.
**첫 배포판은 미완료**다.
