# GPU Platform — Python API/CLI 개발 저장소

## v0.829 후속 현재 중앙과 양 노드966 공급·원래 사고 복구

[실제 범위·다음](docs/design/incident-recovery-deployment.md) · [검증](docs/evidence/incident-recovery-deployment-2026-11-04.json) · [최신 상태](docs/design/status.md).
새966 제품의 설치본347통과·실제 TLS import/CPU smoke·기존5대상 CAS/replay0·Ready3/사용자 worker0를 수용했다.
원래 사고 공식 접수와 동일 receipt replay·단일 이력·중앙 영구 거절/노드 격리를 실제 확인했다.
영수증의 비공개 보존 경로 수정은 관련368통과·신규15·전체35,407수집만이다. GPU예약2/hold180은 보존했다.
후속 [양 노드966 비활성 설치](docs/design/incident-node-installation.md)·[검증](docs/evidence/incident-node-installation-2026-11-04.json)은
각45자료/966파일·기존946/source 원문903 보존·4UID 정리·실제 host 읽기/help6을 수용했다. 새 pytest/전수0이다.
다음은 실제 유지보수/장치 재수용·독립 심사/중앙 사고 종결→실제P1 비영 정산/다중노드→동일P2/P3/RC다.
AwaitingFencing은 실제 반환/정산 완료가 아니다. source9와 보호 자료를 유지하며 첫 배포판은 미완료다.

## v0.829 후속 이력 원래 사고 실행의 영구 재실행 거절

[계약·한계·다음](docs/design/incident-execution-retirement.md) · [검증](docs/evidence/incident-execution-retirement-2026-11-04.json) · [최신 상태](docs/design/status.md).
노드 격리와 별도로 원래 사고 group/attempt의 중앙 새 실행을 영구 거절한다. 기존 정리·State·현재 권한·회계 경계는 유지한다.
관련347통과·신규35·전체35,392수집만이며 실제 cluster/GPU/제품 회계 변경은 없다.
다음은 실제 거절과 장치 재수용 결합→독립 최종 심사·중앙 원자 사고 종결→실제P1 비영 정산/다중노드→동일P2/P3/RC다.
첫 배포판은 미완료다. 완료한 관측·시험·routine 승인을 반복하지 않는다.

## v0.829 후속 이력 source 세대 전환과 driver 입력 연결

[현재 계약·한계·다음](docs/design/incident-source-handover.md) · [검증](docs/evidence/incident-source-handover-2026-11-04.json) · [최신 상태](docs/design/status.md).
불변 source 등록 이력·원래 자격 교체/철회와 현재 driver 서명을 기존 조회의 readmission_cut에 연결했다.
관련184통과·신규25·전체35,357수집만이며 실제 cluster/GPU/회계 변경은 없다. 준비 상태는 fence/반환/정산 권한이 아니다.
다음은 구세대 host 실행 차단·실제 장치 재수용→독립 최종 심사와 중앙 원자 사고 종결→실제P1 비영 정산/다중노드→동일P2/P3/RC다.
첫 배포판 미완료·완료 관측/시험·routine 승인 반복 없이 진행한다.

## v0.829 후속 이력 원래 사고 대상의 실제 admission 검증

[현재 계약·실제 범위·다음](docs/design/incident-admission-observation.md) · [검증](docs/evidence/incident-admission-observation-2026-11-04.json) · [최신 상태](docs/design/status.md).
원래 사고 namespace에서 기존 GPU/runtimeClass guard 거절2건과 전후 동일 guard/node 신원을 실제 확인했다.
검사용 Pod의 PSA restricted 선행 거절을 보정했으며 보안/RBAC·host/GPU/DB 변경은 없다.
관련232통과·신규62·전체35,332수집만이다. 관측은 host fence나 장치 재수용/회계 권한이 아니다.
다음은 구세대 host 실행 차단·장치 재수용 결합→독립 최종 심사/중앙 원자 사고 종결→실제P1 비영 정산/다중노드→동일P2/P3/RC다.
첫 배포판은 미완료이며 완료 조사·관측·routine 승인을 반복하지 않는다.

## v0.829 후속 이력 — 새931 양 노드 설치·예약 전 이미지 준비 실제 검증

[최신 실제 범위·미완료·다음](docs/design/operating-pre-reserve-install-actual.md) · [검증](docs/evidence/operating-pre-reserve-install-actual-2026-10-31.json) · [현재 상태](docs/design/status.md).
workstation1/Spark에 같은931 제품을 전용 경로로 설치·파일을 검증하고 임시4UID를 정리했다. 기존 캐시/pilot·DB는 보존했다.
각 설치본의 같은 원래 child/pidfd로 이미지2개 준비·32회 current·자기 종료를 실제 확인했다. 준비는 약225초/94초이며 예약 전 처리한다.
이는 실제GPU/LWS/중앙정산 완료가 아니다. 직전 관련1,569와 별도 설치1,569통과는 합산하지 않고 전체33,249는 수집만이다.
다음은 완료cold cache의931 실행 연결·총량/전체startup 검증→실제GPU/LWS/raw/기존정산·다중노드→동일P2/P3/RC·고정 전수다. 완료 설치/준비를 반복하지 않으며 첫 배포판은 미완료다.

## v0.829 후속 이력 — GPU 예약 전 같은 실행 child의 이미지 준비 구현

[최신 계약·실패·미완료·다음](docs/design/operating-pre-reserve-original-images.md) · [검증](docs/evidence/operating-pre-reserve-original-images-2026-10-31.json) · [현재 상태](docs/design/status.md).
나중에 실제 실행할 같은 child에서 원래 이미지 전체 검사를 먼저 끝내고, 실제 member/원래 FD를 뒤에 연결한다.
원래 객체/pidfd·현재 권한/CAS/Owned/중앙 회계·30초 시작 창/60초 제한은 유지한다. 가짜 Group·JSON 긍정 권위·새 회계기는 없다.
관련43전체파일1,569통과·별도 새931/bd4 설치1,569통과(합산0)·신규40·같은4,613 SHA다. 전체33,249는 수집만/전수0이다.
실제 양 노드는 읽기 전용 preflight만 했으며 기존930 cache/pilot/worker/source/DB를 보존했다. 새931 host 설치/GPU/LWS/정산은 아직 아니다.
다음은 새931 실제 공급·같은 child 준비→완료 cache 안전 재사용/전체 startup 시간→실제 GPU/LWS/원문·기존정산/다중노드→동일P2/P3/RC·고정 전수다.
선택 기능이나 완료 설치/캐시 준비를 반복하지 않으며 첫 배포판은 미완료다. 세부 개발 기준은 최신 status와 남은 티켓을 우선한다.

## v0.829 후속 이력 — NVIDIA 수출 참조의 종료 누락 보정 / 관련610 통과

[계약·실패·미완료](docs/design/exported-reference-end-guard.md) · [검증](docs/evidence/exported-reference-end-guard-2026-10-30.json). 종료 census/observer_idle의 알려진 `nv_dmabuf` 일반 FD 누락을 보정했다. live admission·출력·중앙 회계는 유지하고 같은4496 SHA·관련14전체파일 **610수집/610실행/610통과(신규30)**·실패/오류/skip0이다. **전체32,270은 수집만/전수0**·부분376/예비26 가산0·개발915/e786 미공급·실제 cluster/GPU/35DB 작업0이다.

새 물리 backend/권위는 아니며 원래 target/native 자원 세대·공유/위임·닫힌 FD/VMA·kernel/대기·지연/GSP 완료의 긍정적 계약/생산자가 다음이다. 이어 같은 후보 실제 P1 GPU/LWS/다중노드 중앙 정산→동일P2/P3/RC·최종 고정 전수다. 완료 설치/CPU 보관·선택 진단 반복 없이 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 GPU 수용의 backend 선행 조건 정정

[현재 두 노드·코드 의존성](docs/design/first-release-backend-applicability-915.md) · [검증](docs/evidence/first-release-backend-applicability-915-2026-10-30.json). 실제915 설치/Root CPU4통과는 완료했지만, 다음 GPU 발행보다 현재 driver/device용 적격 반환 backend의 계약·구현·실제 검증이 먼저다. 새 공개 읽기로 기존 Spark580/WS1-610 library SHA 불변을 확인했고 현 release의 NVML ALL3/architecture 적용 공백도 유지된다. 새 backend 구현/수용은 아직0이다.

이후 같은915 Root/native IO·복구·같은 실행 P1 source/ACK/current·비영GPU/LWS/지원 다중노드 중앙 정산→동일P2/P3/RC·최종 고정 전수다. 완료 설치/CPU 보관을 반복하지 않는다. 이번 제품/script/TEST 변경0·pytest/전체 회귀/GPU/DB0이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 Spark915 설치·Root CPU 4통과

[실제 설치·실패 원인·수용 경계](docs/design/settled-recovery-arm-root-cpu.md) · [검증](docs/evidence/settled-recovery-arm-root-cpu-2026-10-30.json). 사용자 승인 뒤 같은 helper/boot의 공개 읽기를 완료했다. helper의 Python 부재와 자기 emptyDir0777 거절을 보정하되 제품 조건은 유지했다. 기존43 manifest를 보존하고 최신915/8863을 새 prefix에 실제 offline 설치·CLI27/전체 bytes 검증했다. 설치된 코드의 실제 ARM/UID0 CPU 시험 **4수집/4실행/4통과**, 실패/오류/skip0이다. 32경쟁·자기 부모 SIGKILL·새 읽기 CLI·실제 capability 하향을 확인했으며 임시 Pod/정책은 UID 조건부 정리했다.

GPU 호출·source/키/DB/Unknown/Credit 변경0·제품/script/TEST 변경0이다. CPU metadata는 TEST이며 실제 GPU/Root native 권위·P1/P2/P3 수용이 아니다. **다음:** 같은915의 원래 Root/native 진행 중 IO·복구와 적격 allocation/end/fence → 같은 실행 source/ACK/current·비영GPU/LWS/지원 다중노드 중앙 정산 → 동일P2/P3/RC·최종 고정 전수다. 이번 전체 프로젝트 수집/실행0·과거 회귀 합산0이며 첫 배포판 미완료다. 완료한 설치/CPU 보관·승인 질문을 반복하지 않는다.

## v0.829 후속 이력 — 잔여5,133 통과 / 실제 수용 범위 대기

[종료·이력·실제 수용 경계](docs/design/development-regression-exploration-closeout.md) · [검증](docs/evidence/development-regression-exploration-closeout-2026-10-30.json). 같은4489 SHA·고정 도구/native/root 소유 base ELF의 **115묶음·5,133수집/5,133실행/5,133통과**·실패/오류/skip0·runner 종료·새PG0을 감사했다. 제품/script/TEST 변경0·종료 감사1,990참조·중앙 회계/Unknown은 유지다.

6개 종료 감사/plan을 대조해 **여러 소스에 걸친 개발 탐색의 고유32,240 ID**가 이전 전체 목록과 같음을 확인했다. 누적 중복9,692·예비/관련·비정상 부분 통과는 합산0이다. packages/scripts1,192파일 SHA는 같지만 TEST/도구/source cohort가 달라 **최신 단일 소스 전수 수용은 미완료**다. 현재 소스 통과는5,133·이전27,107 가산0·이번 새 전체 수집/전수 실행0이며 최종 전수는 실제 필수 경로 안정화·RC 고정 뒤 수행한다.

별도 실제 API 자기 인증/metadata 읽기는 정상·두 노드 Ready·기존 UID/boot/helper 동일이다. 높은 kubeconfig 부족 판정이 아니며 privileged exec/host 읽기·GPU/지속 리소스/Secret·보존35DB 변경0이다. **다음:** 기존 거절된 같은 Spark helper의 공개 manifest/inode·host Python hash·자기 UID/capability/boot 읽기 범위 해결 → 같은915 실제 Root/IO·복구·적격 allocation/end/fence·같은 실행 GPU/LWS/지원 다중노드 중앙 정산 → 동일P2/P3/RC·고정 전수다. 완료 탐색/공급·관리 이동·선택 기능을 반복하지 않으며 첫 배포판은 미완료다.

## v0.829 후속 이력 — root 소유 ELF의 TEST 가정 보정 / 관련289 통과

[원인·fixture·시험 경계](docs/design/infrastructure-root-elf-test.md) · [검증](docs/evidence/infrastructure-root-elf-test-2026-10-30.json). 잔여 개발 회귀에서 사용자 소유 venv Python을 root 소유 ELF로 가정한 실제 로컬 시험2건이 실패했다. 제품 root-owner 검사는 그대로 두고 실제 root 소유 base Python을 원래 사용자 UID의 자기 CPU child로 실행하도록 두 시험/공유 fixture만 보정했다. 기존 단언3개·나머지 AST를 유지하고 소유권/모드/동일 UID 검사3개를 추가했다.

관련4전체파일 **289수집/289실행/289통과**·실패/오류/skip0·경고2·동일4487 SHA·JUnit28.465초·새PG0이다. **전체32,240은 수집만/전수 실행0**이며 ordered ID는 이전과 같다. 실제 사용자 소유 ELF 거절·FD 불변 진단과 TEST Root/GPU 양성을 구분한다. 이전56묶음 종료·exit0 고유3,331통과·비정상 부분74통과 제외·감사971참조 재대조·새 감사30참조다. 제품915/8863·SQL64/lock/원본11/동결45·보존35DB 유지·실제 cluster/GPU 작업0이다.

**다음:** 명시적 잔여 개발5,133 검증·발견 결함 보정, 미해결 host 읽기 범위 해결 뒤 같은915 실제 Root/IO·컨테이너/host 복구·적격 allocation/end/fence → 같은 실행 비영GPU/LWS/지원 다중노드 중앙 정산 → 동일P2/P3/RC·고정 최종 전수다. 이전 privileged 조회 재시도/우회·과거 Unknown 전체 해제·완료 공급/관리 이동·선택 기능 추가0이며 첫 배포판은 미완료다.

## v0.829 후속 이력 — archive 참조 검토 누락 보정 / 관련126 통과

[원인·검토·시험 경계](docs/design/archive-keeper-reference-review.md) · [검증](docs/evidence/archive-keeper-reference-review-2026-10-30.json). 잔여 개발 회귀에서 기존 FD 보관자의 subprocess import가 명시적 검토 목록에서 빠진 1실패를 확인했다. 제품/probe를 바꾸지 않고 정확한 경로 항목 하나만 추가했으며 나머지 AST·기존 단언을 유지했다. 원래219묶음 종료·exit0 고유8,028통과·비정상 부분126통과 제외·새PG0·동일4485 SHA를 감사했다.

보정 뒤 관련5전체파일 **126수집/126실행/126통과**·실패/오류/skip0·경고6·같은4485 SHA·JUnit198.638초다. **전체32,240은 수집만/전체 실행0**이며 이전 ordered ID와 같다. 실제 새 source probe는486파일·비활성 참조11/활성0·활성 keeper 거절을 확인했고 CVE/설치 권한은 false다. 기존3,821참조 재대조·새 감사30참조·제품915/8863·SQL64/lock/원본11/동결45·보존35DB 유지·실제 cluster/GPU 작업0이다.

**다음:** 명시적 잔여 개발8,464 검증·발견 결함 보정, 미해결 host 읽기 범위 해결 뒤 같은915 실제 Root/IO·컨테이너/host 복구·적격 allocation/end/fence → 같은 실행 비영GPU/LWS/지원 다중노드 중앙 정산 → 동일P2/P3/RC·고정 최종 전수다. 이전 privileged 조회 재시도/우회·과거 Unknown 전체 해제·완료 공급/관리 이동·선택 기능 추가0이며 첫 배포판은 미완료다.

## v0.829 후속 이력 — 공식 실행파일 회귀 환경 보정 / 설치 여정49 통과

[원인·환경·실제 결과](docs/design/installed-journey-regression-cohort.md) · [검증](docs/evidence/installed-journey-regression-cohort-2026-10-30.json). 현재 소스의 개발 회귀는 공식 실행파일이 없는 TEST Python 환경 때문에 사용자 여정1건이 실패해 중지했다. 원래159묶음은 모두 종료했고 **exit0 고유4,437통과**·비정상 묶음 부분129통과 제외·새PG pidfile/프로세스0을 감사했다. 제품·시험을 완화하지 않고 기존 환경을 보존한 별도 회귀 환경에 같은 공식7wheel을 설치했다.

정상 offline 설치 환경과 별도 개발 의존성 연결 환경에서 사용자/채워진 복원/복원 후 차단의 **관련3전체파일 고유49수집/49통과**를 각각 검증했다. 검증98실행/98통과 중 중복49를 제외·각 경고2·동일4483 SHA·설치915파일 대조·제품 src bridge0이다. 별도 도구1004파일/자기 pidfd도 확인했다. 제품/script/TEST 변경0·SQL64/lock/원본11/동결45·보존35DB 유지다. 실제 로컬 API/CLI/worker·새PG와 TEST fake GPU/외부 권위를 구분하며 실제 cluster/GPU 작업0이다.

**전체 회귀는 미완료**이며 이전 소스11,311통과를 현재 전체 수용에 가산하지 않는다. 이번 전체 수집0·기존32,240은 수집 이력이다. **다음:** 보정한 회귀 환경의 잔여 개발 검증·종료 감사, 미해결 host 읽기 범위 해결 뒤 실제 Root/IO·컨테이너/host 복구와 적격 allocation/end/fence → 같은 실행 P1 비영GPU/LWS/지원 다중노드 중앙정산 → 동일P2/P3/RC·최종 전수다. host 조회 거절 재시도/우회·과거 Unknown 전체 해제·관리 이동/선택 기능 추가0이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 관측 handoff 시험 신원 보정 / 관련122 통과

[원인·시험 경계](docs/design/observation-handoff-keeper-test.md) · [검증](docs/evidence/observation-handoff-keeper-test-2026-10-30.json). 전체 회귀에서 TEST native ELF의 쓰기 가능한 상위 경로 거절과, 독립 keeper를 관리 child로 함께 세던 오래된 시험 가정을 확인했다. 공개 ELF는 동일 bytes의 새 private `/tmp` 사본으로 검증했고, 제품을 완화하지 않고 시험 함수 하나만 실제 child 신원별 관리6FD/keeper1FD로 보정했다. 기존 단언 표현10개를 유지하고 keeper 종료·FD 격리를 추가 검사했다.

관련4전체파일 **122수집/122실행/122통과**·실패/오류/skip0·경고6·같은4481파일 SHA 전후 동일이다. 보정 전 단독1실패와 전수 중단2회를 보존했다. 이전 소스의 exit0 batch 고유11,311통과는 개발 탐색 이력이며 비정상 batch의 부분204통과는 제외했다. **현재 전체32,240은 수집만·현재 소스 전체 회귀 미완료**다. 제품915/8863·SQL64/lock/원본11/동결45·중앙 회계 경로는 변경하지 않았고 보존35DB접근/실제 cluster·GPU 작업0이다.

**다음 필수:** 남은 회귀의 원인 확인·현재 소스 최종 전수, 구체 host 읽기 범위 해결 뒤 동일915의 실제 Root/IO·컨테이너/host 복구와 적격 allocation/end/fence → 같은 실제 실행 P1 비영GPU/LWS/지원 다중노드 정산 → 동일 설치 P2/P3/RC 수용이다. 이전 privileged 조회 거절을 우회하지 않으며 더 높은 kubeconfig 요청이 아니다. 과거 Unknown 전체 해제·관리 이동·선택 기능을 새 종료 조건으로 추가하지 않는다. 첫 배포판은 미완료다.

## v0.829 후속 이력 — 복구915/8863 offline 공급 / 설치339·Go117 통과

[고정 공급물·시험·실패 이력](docs/design/settled-recovery-offline-cohort.md) · [검증](docs/evidence/settled-recovery-offline-cohort-2026-10-30.json). 최신 `7eee0867`의915파일을 wheel7/native6·양 아키텍처 V6·별도 설치자3모듈로 고정했다. 이전914 대비 agent wheel/runtime.toml 2artifact만 달라지고 native6 ELF는 실제 재빌드 뒤 모두 이전 bytes와 같았다. 공개 전달8파일은 backup에 보존했다. 실제 host 설치·Root/GPU/정산 수용은 아니다.

설치된 제품의 관련12전체파일 **고유339수집/339실행/339통과**·실패/오류/skip0·경고15·제품 src bridge0·새PG 종료다. TEST 공유 라이브러리3개 누락의42오류를 보존하고 중앙7전체파일181개를 재시험했으며 중복139를 제외했다. 같은4479 소스·단일 TEST 도구 cohort 아님·Go최상위117통과·byte staging16사례·감사197참조다. 이번 전체 수집/실행0·이전32,240은 collect-only·제품/script/TEST 변경0·SQL64/lock/원본11/동결45 유지·보존35DB접근0이다.

현재 정적 인증/TLS·기존 두 노드 UID/boot/Ready/helper metadata·RBAC는 재확인했다. privileged host 조회는 이전 자동 검토 거절로 미실행·구체 읽기 범위 응답 대기·재시도/우회0이며 더 높은 kubeconfig 요청이 아니다. **다음 필수:** 그 범위 해결 뒤 동일915의 실제 Root/IO·컨테이너/host 복구와 선언한 같은 실제 실행의 적격 P1/비영 GPU·LWS/지원 다중노드 정산 → 동일P2/P3/RC·최종 전체 회귀다. 과거 Unknown 전체 해제를 새 완료 조건으로 삼지 않고 원래 권위 없는 claim은 보존한다. 완료 공급/metadata/관리 이동을 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 정산 완료 orphan 메타데이터 회수 / 관련339 통과

[계약·실패·증거 수준](docs/design/settled-orphan-metadata-retirement.md) · [검증](docs/evidence/settled-orphan-metadata-retirement-2026-10-29.json). 기존 원래 claim intent/result가 모두 완료된 경우에만 같은 Owned lease/current/CAS·fresh 중앙 정산 읽기·단회 close/내구 ACK를 재사용한다. 새 claim/회계기·Unknown/Credit/slot 해제는 없다. schema 관측 숫자 변화의 불필요한 거절도 재현·보정했다.

최종 같은4477 SHA·관련12전체파일 **339수집/339실행/339통과(신규40)**·중복/실패/오류/skip0·경고15·새/tmp PG 종료·감사180참조다. **전체32,240은 수집만·전체 실행0**이며 진단383은 가산하지 않는다. 개발915/8863a200은 미공급·기존 TEST/SQL64/lock/원본11/동결45 유지·보존35DB접근0이다. 실제 자기 CPU/SCM/서명 이력·기존 API/새PG와 TEST Root/GPU/graph/중앙 승인 양성을 구분한다.

**다음 필수:** 진행 중/불확실 원래 claim은 기존 CAS·적격 allocation/end/fence로만 복구하고, 실제 Root CLI/IO·컨테이너/host 복구와 필요한 동일 cohort 검증 → 같은P1 비영GPU/LWS/지원 다중노드 정산 → 동일P2/P3/RC·최종 전체 회귀를 수행한다. 이전 privileged host 조회의 자동 검토 거절은 미해결·이번 재시도/우회0이며 높은 kubeconfig 부족 판정이 아니다. 완료 metadata 정리/같은 설치·관리 이동을 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 복구914/87d4 offline 공급 / 설치93·Go117 통과

[공급·시험·미완료 조건](docs/design/orphan-recovery-offline-cohort.md) · [검증](docs/evidence/orphan-recovery-offline-cohort-2026-10-29.json). 최신914파일을 wheel7/native6·양 아키텍처 V6와 별도 설치자3모듈로 고정해 backup에 보존했다. 새 offline 설치 제품의 관련3파일 **93수집/93실행/93통과**·Go6패키지 최상위117통과·byte staging16사례를 검증했다. 동일4473 SHA·제품 src bridge0·감사244참조·이번 전체 수집/실행0·SQL64/lock/원본11/동결45 유지다.

실제 인증/TLS·노드/namespace/helper metadata·RBAC는 확인했지만 host 사전 조회는 자동 검토 거절로 미실행·구체 범위 응답 대기/우회0이다. 실제Root/GPU/host설치·회계 변경0·보존35DB접근0이다. 다음은 **같은914의 실제 Root/IO·컨테이너/host 복구·적격 할당/종료/fence와 기존 claim/CAS → 같은P1 비영 정산/지원 다중노드 → 동일P2/P3/RC·최종 전체 회귀**다. 완료 공급/미할당 회수·관리 이동을 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 미할당 orphan 사본 회수 / 관련485 통과

[계약·복구·실패 경계](docs/design/unissued-orphan-metadata-retirement.md) · [검증](docs/evidence/unissued-orphan-metadata-retirement-2026-10-29.json). 기존 전체 Owned 정리·현재 권한·S1/native CAS에 미할당 원래 사본의 명시 회수를 연결했다. 원래 owner/anchor pidfd·cgroup end와 서명 이력을 확인하고, 내구 metadata/ACK 유실·fsync 실패 뒤 같은 보관자 마무리를 처리한다. 정상 cgroup unlink가 사본 close를 막던 pin 결함도 보정했다. 할당 시도/Unknown은 보존하고 물리 반환·fence·정산 권한을 만들지 않는다.

관련17파일 **고유485수집/485실행/485통과(신규50)**·491검증 실행/6중복 제외·각4471/4473전후 동일·내구 경로49전체·추가 reader7 재시험·keeper 타입 주석 AST 동일·단일 전체 소스 cohort 아님·새/tmp PG pidfile0·감사177참조다. **전체32,200는 수집만/전체 실행0**·개발914/87d4182c 미공급·실제Root/GPU/클러스터 수용0·보존35DB접근0이다. 자기 user cgroup의 실제 unlink/close와 TEST Root 소유권을 구분하며 보존 자료/SQL64/lock/원본11/동결45를 유지했다.

**다음 필수 개발·시험:** 실제 Root CLI/진행 중 IO·컨테이너/host 복구와 기존 claim/CAS에 연결한 할당 사본 회수·적격 실제 allocation/end/fence → 같은P1 비영GPU/LWS/지원 다중노드 정산 → 동일P2/P3/고정RC·최종 전체 회귀다. 완료한 미할당 회수/앱 정리/SELF·설치·Rancher 이동이나 선택 기능을 반복하지 않으며 첫 배포판 미완료다.


## 이전 상태 이력

[최신 상태](docs/design/status.md) · [공식 orphan Owned 정리·새 SELF](docs/design/orphan-owned-control.md) · [검증](docs/evidence/orphan-owned-control-2026-10-29.json).

부모 소실 뒤 옛 PID 선언을 고쳐 쓰지 않고 명시적 새 SELF로 기존 공식 정리를 호출하도록 연결했다. 원래 keeper/S1 결속은 거절 전용이며 현재 권한·lock/CAS/journal·회계를 유지하고 FD pair는 보존한다. 관련14전체파일 **고유407수집/실행/통과(신규25)**·새/tmp PG 종료·개발913/80090906 미공급이다. **전체32,150개는 수집만 했으며 전체 실행0**이다. 제품/나머지4465는 동일하며 EOF TEST helper 초기화2줄 보정 후 영향237을 전부 재시험한 차이를 기록했다.

/tmp 삭제 뒤 증거/도구는 backup·새 용량 guard로 보존한다. 원래 첨부 자격의 현재 TLS 인증과 두 노드 UID/boot·Ready만 읽기 전용 확인했으며 Secret/DB/GPU·실제 변경은 없다. 다음은 독립 FD retirement/keeper 회수·실제 Root/IO/host 복구·적격 P1 비영 정산/지원 다중노드→동일P2/P3/RC·최종 전체 회귀다. 실제 Root/GPU 수용과 **첫 배포판은 미완료**이며 완료 앱 정리/SELF·동일 설치·관리 이동은 반복하지 않는다. 아래는 이전 이력이다.

[최신 상태](docs/design/status.md) · [입력 소실과 원래 pidfd 중지](docs/design/original-input-loss-stop.md) · [검증](docs/evidence/original-input-loss-stop-2026-10-29.json).

막힌 metadata 작업이 종료 요청을 지연하던 결함을 보정했다. 같은 pipe/socket HUP·기존 단회 원래 TERM·pending 진입 gate를 연결하며 원래 FD/불확실성·회계는 유지한다. 관련12전체파일 **389수집/실행/통과(신규52)**·같은4455 SHA·새/tmp PG 종료다. 실제 자기 CPU와 TEST native/GPU를 구분하며 개발911/75ad2b7c·agent1/script2 미공급·전수/실제GPU0이다.

다음은 원래 FD/전체 frame·host 소실 보존/실제 IO·적격 실제 backend→같은P1 비영 GPU/LWS·지원 다중노드 정산→동일P2/P3/고정RC·최종 전수다. **첫 배포판 미완료**이며 완료 중지/입력 감시/같은 설치·Rancher 이동을 반복하지 않는다. 아래는 이전 개발 및 공급 이력이다.

[최신 상태](docs/design/status.md) · [native 복구의 기존 store 보존](docs/design/native-journal-existing-store.md) · [검증](docs/evidence/native-journal-existing-store-2026-10-29.json).

복구 중 대체 lock/DB를 만들거나 원래 파일 교체를 놓치던 결함을 보정했다. 원래 서명 이력·내구 기록·엄격 raw/current·중앙 회계는 유지한다. 관련13전체파일 **589수집/실행/통과(신규21)**·같은4451 SHA·새/tmp PG 종료다. 실제 CPU/SQLite 재시작과 TEST GPU/end를 구분하며 개발911/523b825c·agent1 미공급·전수/실제GPU0이다.

다음은 막힌 frame의 입력 소실/기존 pidfd 독립 중지·원래 FD/전체 frame·host 소실/실제 IO·적격 실제 backend→같은P1 비영 GPU/LWS·지원 다중노드 정산→동일P2/P3/고정RC·최종 전수다. **첫 배포판 미완료**이며 완료 중지/같은 설치·Rancher 이동을 반복하지 않는다. 아래는 이전 개발 및 공급 이력이다.

[최신 상태](docs/design/status.md) · [원래 manager 소실의 후속 효과 차단](docs/design/original-manager-effect-boundary.md) · [검증](docs/evidence/original-manager-effect-boundary-2026-10-29.json).

원래 manager 종료 뒤에도 허용되던 runtime 내부 기동/admission을 보정했다. 기존 pidfd/peer·전체 custody와 이미 발행한 SELF/spawn 기록·원래 정리를 유지한다. 관련13전체파일 **410수집/실행/통과(신규21)**·같은4448 SHA다. 실제 CPU/Unix peer/S1과 TEST Root/GPU를 구분하며 개발911/fbce56d3·agent2 미공급·전체 회귀/실제GPU/새PG0이다.

다음은 불확실 transaction·원래 FD/전체 producer/frame/host 소실의 독립 보존·막힌 IO·적격 실제 allocation/end/fence→같은 P1 비영GPU/LWS·지원 다중노드 정산→동일P2/P3·고정RC·최종 전수다. **첫 배포판 미완료**이며 완료 중지/감시/같은 설치·Rancher 이동을 반복하지 않는다. 아래는 이전 개발 및 공급 이력이다.

[최신 상태](docs/design/status.md) · [공식 원래 parent의 prefix 운반](docs/design/original-parent-prefix-route.md) · [검증](docs/evidence/original-parent-prefix-route-2026-10-29.json).

기존 명시 mode를 같은 installer port/frame/driver/manager/custodian의 원래 raw 복구 경로에 연결했다. 기본 Close/wire·원래 FD/S1/current/effect·Unknown을 유지하고 pending 원래 옵션/늦은 응답을 검증한다. 관련11전체파일 **403수집/실행/통과(신규35)**·같은4445 SHA·새/tmp PG 종료다. 개발911/9ac2d48a·agent3/script3 미공급·전체 프로젝트 회귀/실제GPU0이다.

다음은 불확실 transaction·원래 FD/전체 producer/frame 소실의 독립 보존·제어/막힌 IO·host 복구와 적격 실제 allocation/end/fence→같은 P1 비영 GPU/LWS/지원 다중노드 정산→동일P2/P3/고정RC·최종 전수다. **첫 배포판 미완료**이며 완료 운반/parent 연결/중지/같은 설치·Rancher 이동을 반복하지 않는다. 아래는 이전 개발 및 실제 공급 이력이다.

[최신 상태](docs/design/status.md) · [Close 없는 확정 prefix의 명시적 운반](docs/design/committed-open-prefix-transport.md) · [검증](docs/evidence/committed-open-prefix-transport-2026-10-29.json).

기존 read-only raw 복구기에 `--committed-prefix`를 연결했다. 기본 Close-only와 원래 source/prefix/writer/current/ACK·Unknown은 유지하며, 없는 Close/FD/권위는 만들지 않는다. 관련7전체파일 **329수집/실행/통과(신규35)**·같은4442 SHA·새/tmp PG 종료다. 개발911/b9dd995a 미공급·전체 프로젝트 회귀/실제GPU0이다.

다음은 불확실 native transaction·원래 FD/전체 producer 소실의 독립 보존·제어/막힌 IO·host 복구와 적격 실제 allocation/end/fence→같은 P1 비영 GPU/LWS/지원 다중노드 정산→동일P2/P3/고정RC·최종 전수다. **첫 배포판 미완료**이며 완료 clean prefix 운반/중지/같은 설치·Rancher 이동을 반복하지 않는다. 아래는 이전 개발 및 실제 공급 이력이다.

[최신 상태](docs/design/status.md) · [확정 native 원문의 outbox 선보존](docs/design/native-commit-source-copy-order.md) · [검증](docs/evidence/native-commit-source-copy-order-2026-10-29.json).

기존 publisher에서 native Open/Close의 확정 원문을 같은 outbox에 먼저 복사한 뒤 전송 이력을 기록하도록 보정했다. 일반 관측 commit·원래 prefix/current/lease·중앙 회계·Unknown은 유지한다. 관련11전체파일 **489수집/실행/통과(신규20)**·같은4439 SHA·새/tmp PG 종료이며 미복사 fixture 보정 후 전부 최종 재시험했다. 개발911/1194879d는 미공급·전체 프로젝트 회귀/실제GPU0이다.

다음은 남은 미복사 구간·원래 FD/생산자 전체 소실의 독립 보존·제어/막힌 IO·host 복구와 적격 실제 allocation/end/fence→같은 실행P1 비영 GPU/LWS/지원 다중노드 정산→동일P2/P3/고정RC·최종 전수다. **첫 배포판 미완료**이며 완료 중지/같은 설치·Rancher 이동을 반복하지 않는다. 아래는 이전 개발 및 실제 공급 이력이다.

[최신 상태](docs/design/status.md) · [보존 source 원문의 독립 재전송](docs/design/retained-source-independent-replay.md) · [검증](docs/evidence/retained-source-independent-replay-2026-10-29.json).

개발 v0.829 후속/schema064에서 원래 source outbox에 이미 내구화된 signed 원문을 공식 CLI로 재전송하고 각 RPC 전후 현재성/원문을 검증한다. 새 native 원문·source·권위·회계기는 만들지 않는다. 관련10전체파일481수집/실행/통과(신규58)·같은4436 SHA·실패/오류/skip0이다. 실제 자기 CPU writer/별도 CLI·로컬 TLS·실제 API/새/tmp PG의 유실/재시작·철회를 검증했으며 전체 프로젝트 회귀/실제 GPU0이다. 개발911/8125e3bb·agent3 변경은 미공급이다.

다음은 미복사 native 원문·원래 FD/전체 생산자 소실의 독립 보존·막힌 IO/host 복구와 적격 실제 allocation/end/fence→같은 실행 P1 비영 정산/다중노드→동일P2/P3·고정RC·최종 전수다. **첫 배포판 미완료**이며 완료 outbox 전송/open 정리/중지/같은 설치·Rancher 이동을 반복하지 않는다. 아래는 직전 개발 및 과거 실제 공급 이력이다.

[최신 상태](docs/design/status.md) · [원래 open GPU 목록의 독립 정리](docs/design/owned-original-inventory-cutoff.md) · [검증](docs/evidence/owned-original-inventory-cutoff-2026-10-29.json).

개발 v0.829 후속/schema064에서 부모 객체에 묶여 있던 원래 목록 cutoff를 기존 공식 Owned CLI에 연결했다. 현재 Root/서명/전체 head CAS·기존 중앙/native 권한·잠금·Unknown을 유지하며 물리/fence/정산 권위를 만들지 않는다. 관련10전체파일 고유235수집/235통과(신규23), 수용 실행237(초기 TEST 준비2실패 후 정확2재시험 통과)·중복 pass0이다. 제품/나머지4431 SHA 동일·새/tmp PG 종료이며 전체 프로젝트 회귀/실제 GPU0이다. 개발910/b7aee887·agent3 변경은 미공급이다.

다음은 원래 native FD/Raw 생산자 전체 소실의 독립 보존·막힌 IO/host 복구와 적격 실제 allocation/end/fence→같은 실행 P1 비영 정산/다중노드→동일P2/P3·고정RC·최종 전수다. **첫 배포판 미완료**이며 완료 open 목록 정리/중지/같은 설치·Rancher 이동을 반복하지 않는다. 아래는 직전 개발 및 과거 실제 공급 이력이다.

[최신 상태](docs/design/status.md) · [독립 정리 S1 보존](docs/design/independent-stop-existing-s1.md) · [검증](docs/evidence/independent-stop-existing-s1-2026-10-29.json).

개발 v0.829 후속/schema064에서 기존 독립 정리 CLI가 거절 전 대체 S1을 생성/초기화하던 결함을 existing-only 연결 한 곳으로 보정했다. 관련9전체파일441수집/실행/통과(신규16)·같은4429 SHA·새/tmp PG 종료다. 실제 로컬 CPU 부모 소실/EOF·SQLite writer 보존과 TEST PID1 metadata 복구를 검증했으며 전체 프로젝트 회귀/실제 GPU0이다. 개발910/6b17861a·agent1 변경은 미공급·실제 ARM b0b5/중앙317은 이전 이력이다.

다음은 원래 GPU graph/open inventory·native FD/Raw 생산자 전체 소실의 독립 보존/제어·적격 실제 allocation/end/fence·같은 실행 P1 비영 정산/지원 다중노드→동일P2/P3/고정RC·최종 전수다. **첫 배포판 미완료**이며 완료 metadata 정리/같은 설치/중지·Rancher 이동은 반복하지 않는다. 아래는 직전 개발 및 과거 실제 공급 이력이다.

[최신 개발·미완료 조건](docs/design/status.md) · [부분 생성 실패 정리 계약](docs/design/partial-original-owned-cleanup.md) · [검증](docs/evidence/partial-original-owned-cleanup-2026-10-29.json).

개발 v0.829 후속/schema064에서 누락 native pair·CPU만/closed GPU만/공동 참조의 앱 정리를 기존 Owned와 공식 CLI에 연결했다. 관련20전체파일633수집/실행/통과(신규45)·같은4425 SHA·새/tmp PG 종료이며 전체 프로젝트 회귀/실제 GPU 시험은0이다. 개발 payload910/077cff58·agent4/script2 변경은 미공급이고 실제 ARM b0b5/중앙317은 이전 수용 이력이다. 물리 반환/fence·Unknown/Credit 해제 권위를 만들지 않았다.

다음은 전체 frame 소실/EOF의 기존 독립 Owned·recorded creator/empty-parent stop·Raw 보존과 막힌 IO 내구 제어 검증이다. 적격 실제 allocation/end/fence·같은 실행 P1 비영GPU/LWS/지원 다중노드 정산→동일P2/P3/고정RC·최종 전수가 남으며 **첫 배포판 미완료**다. 완료 중지/같은 설치·Rancher 이동을 반복하지 않는다. 아래는 과거 실제 중앙 전환 및 공급 이력이다.

[최신 실제 전환·보존·다음 개발/시험](docs/design/mapping-ancestry-central-runtime-rollout.md) · [검증](docs/evidence/mapping-ancestry-central-runtime-rollout-2026-10-24.json).

공식 dry-run5 뒤 Secret1+중앙4개 CAS5를 적용했고 새Pod4개·실행7/init7컨테이너의 정확image3912a4e0/Ready/restart0을 수용했다. API pinned TLS health2·자기역할/ACL/PID1 4개·설치15모듈 SHA/계보·DB149객체/원장/Credit/Unknown 전후fingerprint 동일·비release/reader/옛parent 보존이다. 같은4198 SHA의 **5전체파일324수집/324실행/324통과**·972phase·원래exit0/JUnit83.822초·새/tmpPG1 정리/잔여0이며 전체전수/이전결과합산0이다. 초기Ready대기/CAS0·보존보조잠금/로그충돌은 보존했고 최종직렬검사 통과·추가CAS0이다. 새BPF/source-S1/실제GPU정산 수용0이다.

다음 **P1-O3/R2**는 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence·같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드다. 완료한 최신 중앙반입/CAS·Spark 설치·064/uncordon/RW3는 반복하지 않는다. 별도27map/14program 비장착 BPF scope 승인 미수신·우회0이다. 동일P2 공식사용자여정/제한자격/복구→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC·**첫 배포판 미완료**다.

직전 실제 반입 시점의 기록:

[최신 실제 반입·경계·다음 개발/시험](docs/design/mapping-ancestry-central-node-import.md) · [검증](docs/evidence/mapping-ancestry-central-node-import-2026-10-24.json).

새 중앙image3912a4e0를 workstation1에 공식 TLS/journal로 반입했고 ref/content·CPU marker/image/exit0/restart0을 확인했다. 자기 역할4개의 schema064/owner/기대5역할 ACL 읽기 검증·임시UID5개 정리·원래 제품4개/DB Pod/OIDC/parent/Secret 보존이다. 같은4196 SHA의 **8전체파일351수집/351실행/351통과**·1053phase·원래exit0/JUnit35.571초이며 초기 sandbox340통과/11실패·보조 코드/로그 충돌·아직실행중 반입 거절은 보존/합산0이다. 제품/TEST/SQL/새PG/전체전수0·제품롤아웃/새BPF/source-S1/GPU정산 수용0이다.

다음 **P1-O3/R2 공급 단계**는 새 current 권한/UID/parent/Secret/역할·영향 대조와 공식 Secret+제품4개 CAS·실제 image/Ready/API·worker/기존 데이터 보존 검증이다. 완료 반입/CPU/Spark 설치/uncordon/RW3 반복0이다. 적격 독립 allocation/backing/end/fence·같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드→동일P2/P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC는 필수 잔여다. 별도27map/14program 비장착 BPF scope 승인 미수신·우회0·**첫 배포판 미완료**다.

직전 ARM 비활성 설치 시점의 기록:

[최신 계보 ARM 비활성 설치·정리](docs/design/mapping-ancestry-arm-inactive-install.md) · [검증](docs/evidence/mapping-ancestry-arm-inactive-install-2026-10-24.json).

Spark 새prefix0fabe6c6/897payload·CLI27/핵심15 import·전체SHA·임시UID2정리/같은inode·기존33manifest/core5/중앙4Pod 보존을 수용했다. 관련6전체파일260수집·실행·통과/780phase·같은4194 SHA/원래exit0이다. 실제 source-S1/GPU정산·새 중앙image반입/전환·전체전수0이며 다음 P1-O3/R2 적격독립backend/같은 사용자 비영GPU정산·다중노드/정확중앙공급→동일P2/P3·최종전수/RC·**첫 배포판 미완료**다.

직전 공급 준비 시점의 기록:

[최신 계보 offline·로컬 image 준비](docs/design/mapping-ancestry-offline-supply.md) · [검증](docs/evidence/mapping-ancestry-offline-supply-2026-10-24.json).

현재897 payload의 wheel7·AMD/ARM V6·로컬 중앙 image를 준비했다. AMD 새 환경/로컬 image 각각 CLI27/import42/복구help3·설치897 SHA와 합성8조합을 검증했고 관련7전체파일312수집·실행·통과/936phase/원래exit0이다. 기존40image 보존·새 실제 노드 설치/롤아웃/source-S1/GPU정산 수용/전체전수0이다. 다음 P1-O3/R2 실제 독립 backend·같은 사용자 비영GPU 정산/다중노드·정확 공급/current→동일P2/P3/최종전수/RC이며 **첫 배포판 미완료**다.

직전 로컬 계보 구현 시점의 기록:

[사용자 mmap·자식 VMA 계보 연결](docs/design/mapping-context-user-ancestry.md) · [검증](docs/evidence/mapping-context-user-ancestry-2026-10-24.json).

기존 Raw COMMIT/user 선택 경로에서 같은 원래 mmap·문맥·resource 객체를 연결했다. 신규38/관련12전체파일209수집·실행·통과이며 같은4190 SHA의 두 실행193/16을 구분한다. 합성/로컬 시험이며 실제 source-S1/GPU/물리·정산/전체전수 수용은 아니다. 제품2모듈만 변경했고 새 설치/롤아웃0이다. 다음 P1-O3/R2 실제 독립 allocation/backing/end/fence·같은 사용자 비영GPU 정산/다중노드→동일P2/P3/최종전수/RC이며 **첫 배포판 미완료**다.

직전 Raw 복구 시점의 기록:

[정확 Raw cold 복구·다음 개발/시험](docs/design/context-raw-cold-recovery.md) · [검증](docs/evidence/context-raw-cold-recovery-2026-10-24.json).
신규10/관련6전체파일62수집·실행·통과·동일소스/원래exit0·새/tmpPG2 정리다. 실제 로컬 HTTP·키 없는 CLI1/2 복구·철회/archive 장애와 회계 보존이며 제품 변경/실제 source-S1/GPU 수용/전체전수0이다. 다음 P1-O3/R2 실제 독립 권위·같은 사용자 비영GPU 정산/다중노드→동일P2/P3/최종전수/RC·**첫 배포판 미완료**다.

직전 실제 설치 시점의 기록:

[현재 ARM897 설치·다음 개발/시험](docs/design/context-arm-inactive-install.md) · [검증](docs/evidence/context-arm-inactive-install-2026-10-24.json).
공식 ARM897 새 비활성 설치·CLI27/15모듈·소유UID2개 정리/같은inode·기존32manifest/core5/중앙4Pod 보존을 수용했다. 최종6전체파일260수집/실행/통과·780phase/원래exit0·TEST1 보정이며 전체전수0/과거합산0·재설치/새BPF/source/GPU/정산 권위0이다. 다음은 P1 독립 물리 증거와 같은 실제 source/S1/비영GPU 정산·다중노드→동일P2/P3/최종전수/RC이며 **첫 배포판 미완료**다.

직전 중앙 전환 시점의 기록:

[현재 중앙 전환·다음 개발/시험](docs/design/context-central-runtime-rollout.md) · [검증](docs/evidence/context-central-runtime-rollout-2026-10-24.json).
공식5CAS로 제품4개를 context 이미지에 전환했고 새 Pod4개·역할/PID1·TLS health·설치15모듈을 검증했다. 실제 DB149객체/원장/Credit/Unknown fingerprint와 비release/OIDC/reader/parent 보존·완료 이력 재검증 CAS0이다. 관련5전체파일324수집/실행/통과·972phase/원래exit0·새/tmpPG1 정리이며 전체전수0/과거합산0이다. 다음은 실행측 문맥 공급과 같은 실제 source/S1/독립 물리 증거/GPU 비영정산·다중노드→동일P2/P3/최종전수/RC이며 **첫 배포판 미완료**다.

직전 노드 공급 시점의 기록:

[현재 실제 공급·다음 개발/시험](docs/design/context-central-node-import.md) · [검증](docs/evidence/context-central-node-import-2026-10-24.json).
기존 schema064·runtime4역할 읽기 검증과 새 image의 workstation1 반입·공식 CPU marker/image 검증·임시 UID5개 정리를 완료했다. 관련6전체파일351수집/실행/통과·1053phase·원래exit0·새/tmpPG 정리이며 전체전수0/이전312 합산0이다. 제품4개·DB/Secret/parent는 기존 상태다. 다음 P1-O3/R2는 새 current guard의 공식4개 CAS 전환/API·worker·보존 검증이며 migrate/bootstrap 반복0이다. 실제 독립 물리 권위·같은 source/S1/GPU 비영정산/다중노드→동일P2/P3/최종전수/RC는 남아 **첫 배포판 미완료**다.

직전 공급 준비 시점의 기록:

[공급 계약·실제 경계·다음 개발과 시험](docs/design/context-offline-central-supply.md) · [검증](docs/evidence/context-offline-central-supply-2026-10-24.json).

동일 제품897파일을 wheel7·AMD/ARM native 각3개·공식 V6 캡슐과 새 중앙 후보 image에 공급했다. AMD 새 offline 환경과 격리 image에서 각각 CLI27/import42/복구help3을 검증했고 image의 문맥15모듈 SHA·39frame 형식도 확인했다. 실행 클러스터 반입·설치·롤아웃·새 BPF/source/GPU/DB 변경은0이다.

최종 관련 **7전체파일312수집/312실행/312통과**·936phase·원래exit0·정적3파일 통과다. 빌드/시험 source4178은 각각 전후 동일하지만 사이에 TEST3 차이가 있으며 제품897/native/lock은 같다. 최초 환경 실패·204중1/312중3 실패·의도적 압축/대기queue exit143과 부분 파일을 보존했고 정상 압축 최종화는 exit0이다. 이전287/473 등 합산0·전체 프로젝트 전수/DB fixture0이다.

다음은 새 산출물의 현재 권한/UID/boot·parent/Secret·schema/DB역할·4지점 영향 대조와 공식 실제 공급 수용이다. 별도 비장착 BPF scope 승인은 아직 미수신이며 우회0·승인 후에도 새 HEAD/current guard와 동일packet이 필요하다. 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence와 같은 실제 사용자/source/S1/Raw/archive/headACK/재전송·재시작/current·비영 GPU 중앙 정산·다중노드 → 동일P2 → P3 무결성/복구/RPO-RTO/최종전수/RC는 필수 잔여다. SQL001..064/lock/원본11/동결45·보존35DB·역사 Raw/Gap·source365·Unknown/Credit/slot을 유지하며 **첫 배포판 미완료**다.

직전 검증 이력:


[구현·실제 경계·다음 개발과 시험](docs/design/context-unattached-verifier.md) · [검증](docs/evidence/context-unattached-verifier-2026-10-24.json).
기존6/10 plan을 보존한 명시 context27map/14program을 구현했다. 관련6전체파일287수집/실행/통과(신규75)·861phase·원래exit0/JUnit47.240초/경고2/source4176동일·정적2/1 통과·전체프로젝트전수/DB0이다. 모든map/load실패·현재성/변조·동시2/4·cold 재시작 거절을 검증했으며 예비/이전473 합산0이다.
실제 현재권한/UID/boot·parent/Secret/core5 조회27명령exit0 뒤, 공개91074byte 코드의 자기메모리 비장착 BPF 실행은 자동검토가 별도 승인 범위로 판단해 프로세스 생성 전 거절했다. 원격BPF실행/새hook/GPU/설치/운영DB/source 변경0·정확범위 승인 요청·우회0이다. 다음은 승인 후 새HEAD/current/동일packet 단회 검증이며 독립적인 정확offline/중앙39 준비는 계속한다. P1 적격 독립allocation/backing/공유·위임/deferred/GSP/end/fence·같은 실제 source/S1/Raw/headACK/비영GPU정산·다중노드→동일P2→P3 무결성/복구/RPO-RTO/최종전수/RC는 필수 잔여다. Unknown/Credit/source365/보존35DB·SQL001..064/lock/원본11/동결45·역사Raw/Gap 보존·첫 배포판 미완료다. 아래 진행/미공급 표기는 시점 이력이다.

이전 기록:


최신 [mapping-context S1·사용자·중앙 전달 통합](docs/design/mapping-context-s1-integration.md)은 기존 원문/회계 경로에 명시39frame/62link를 연결했고 관련18전체파일 **473수집/473실행/473통과**(새형식194)·1419phase·정적34/15·새/tmpPG 정리를 검증했다. 원래254/219 실행의 TEST3필드 차이를 기록했고 병합 후 비문서2225입력 SHA가 수용된 코드와 같다. 실제 새설치/클러스터/GPU/물리권위/정산 수용0·전체프로젝트전수0이며 **첫 배포판 미완료**다. 다음은 P1-O3/R2 명시context verifier·정확공급/current·같은실제source 연결과 적격 독립backend/비영GPU정산·다중노드→동일P2→P3 복구/무결성/RPO-RTO/최종전수/RC다. [최신 상태](docs/design/status.md)를 따른다.

이전 검증 기록(아래 미병합/진행 중 표기는 해당 시점의 이력):

최신 [원래 resource 객체 결속 보정](docs/design/original-resource-decode-identity.md)은 관련22전체파일 **454수집/454실행/454통과**(신규20)/1362phase/원래exit0·정적4/3·새/tmpPG 정리로 검증했다. 별도 공개 ELF/로컬 full39 후보146·통합 예비166은 main 통과 수나 실제 물리 권위에 합산하지 않는다. 새 명시 형식의 S1/COMMIT/user/API/archive/headACK 통합은 추가87사례85통과/TEST 가정2실패 후 최종 coherent 회귀 중이며 미병합·미설치다. workstation2 uncordon/원래 DB·archive RW3는 이미 완료했다. 다음 P1-O3/R2 coherent 통합→적격 독립 backend·같은실제 source/GPU 비영 정산/다중노드→동일P2→P3/최종전수/RC이며 **첫 배포판 미완료**다. [최신 상태](docs/design/status.md)를 따른다.

직전 검증:

최신 [joint verifier·공식894 공급/실제 Spark 비활성 검증](docs/design/joint-vma-verifier-and-offline-install.md)은 관련12전체파일 **586수집/586실행/586통과**(신규68)·정적3/1, 공식AMD/ARM offline 빌드, Spark 새prefix 단회 비활성 설치, 실제verifier10개/whole58link unarmed·정리/FD복귀를 수용했다. 기존31설치/제품5개를 보존했고 임시Pod/정책은 원래UID로 정리했다. 최초preflight/로그충돌실패는 보존·재설치0이다. 전체전수/DB·실제source-S1/GPU실행/물리반환/정산/중앙image전환0이며 **첫 배포판 미완료**다. 다음은 P1-O3/R2 적격독립backing/allocation/end/fence 생산자와 실패/경쟁/재시작, 정확중앙37frame공급/current CAS·같은실제사용자/source/Raw/headACK/비영GPU정산/다중노드→동일P2→P3 공동복구/무결성/RPO-RTO/최종전수/RC다. [최신 상태](docs/design/status.md)를 따른다.

직전 기록:

최신 [NVML 반환 적격성 누락 보정](docs/design/nvml-physical-architecture-eligibility.md)은 API 적용 범위를 확인하지 않던 FIRST v3/생산자에 architecture/current 검사를 추가했다. 초기4실패 재현 뒤 관련11전체파일 **406수집/406실행/406통과**(신규46)·정적/새/tmp PG 정리를 확인했다. 실제 두 GPU의 metadata만 읽었고 새 guard는 미설치·새 GPU 반환/정산 수용은 아니다. 다음은 현재 driver/device에서 성립하는 적격 독립 backend와 같은 실행 source/S1/Raw/ACK·비영 GPU 중앙 정산·다중노드→동일P2→P3/최종 전체 회귀/RC다. 현재 GPU/다중노드 목표나 Unknown 보호를 줄이지 않으며 [status](docs/design/status.md)를 따른다.

직전 기록:

최신 [ARM891 실제 설치/자기 CPU VMA clone](docs/design/owned-vma-clone-actual.md)은 부모 VMA·RM 자원 정리 뒤 원래 자식 생존→release/exit86·FD3→3를 실제 수용했다. 기존29개 설치/제품5개/parent·Unknown180/quota2/2·DB/archive healthy/RW3를 유지했다. 임시 Pod/정책2개만 원래UID로 정리했고 중앙image/source/키/hook·GPU reset/compute는 바꾸거나 시작하지 않았다. 이번 pytest 수집/실행/통과·전체/DB는0이며 직전475는 재실행/합산하지 않는다. 다음 P1 원래 source/FD 창과 같은 실행 callback/S1/Raw/headACK·독립증거/비영 GPU 정산·다중노드→동일P2→P3 복구/최종 전체 회귀/RC다. [최신 상태](docs/design/status.md)를 따르며 **첫 배포판 미완료**다.

직전 기록:

최신 [실제 DB/archive 복제 복구](docs/design/longhorn-replica-placement-diagnosis.md)는 사용자의 cordon 불필요 확인 후 workstation2 단일 필드 CAS1회로 원래 두 volume을 **healthy/RW3·각3노드**로 복구했다. 설정3/전역 정책·원래UID/core4/parent/Secret·Unknown180/quota2/2를 유지했다. [보정 포함 offline 후보/관련475](docs/design/p1-current-admission-and-corrected-candidate.md)는 475수집/475실행/475통과·fresh AMD CLI/import까지 완료했지만 실제 설치/GPU-S1/전체/DB 시험은0이다. 다음 P1 원래 source/FD 실행창·독립 증거/같은 실행 Raw/headACK·비영 GPU 정산/다중노드→동일P2→P3 실제 무결성/공동 복구/RPO-RTO/최종 전체 회귀/RC이며 [status](docs/design/status.md)를 따른다. healthy metadata를 위 수용으로 치환하지 않으며 **첫 배포판 미완료**다.

앞선 [권한 catalog/실제 사본 로컬 복원 대조](docs/design/pilot-database-privilege-audit.md)는 owner·ACL·기본 ACL과 공식 CLI를 기존 복구 경로에 연결했다. 관련 **고유189수집/189통과**(신규42)·전체0이며 원시192수집=주189(186통과/3TLS skip)+같은 소스 보완3통과다. 실제 current catalog와 보존064 사본의 로컬 복원/재시작·역할5/149지문 일치·원래 제품/Credit/Unknown 보존을 수용했다. [검증](docs/evidence/pilot-database-privilege-audit-2026-10-23.json).

다음은 P1 원래 적격 물리 복구/구체 위험 분리→실제 LWS/GPU 비영 중앙 정산·다중노드/P2 live 사용자 여정과 P3 운영 자격/외부 공동 복구/custody/RPO-RTO·동시/in-flight/최종 전수다. 완료 image 전환/이번 로컬 복원을 반복하지 않으며 **첫 배포판은 미완료**다.

## 직전 reader 이력 결속 runtime 전환 이력

[실제 제품4개 image 전환](docs/design/pilot-access-runtime-transition.md)은 관련444통과/전체0·strict dry-run5/CAS5·Ready4/동일 head 재검증 CAS0을 수용했다. 실제 image f542c21e와 원래 DB/Unknown은 이번에도 보존했다.

## 직전 API-only projection 준비 보정 이력

[정확한 자격 projection/mount 보존 보정](docs/design/pilot-access-runtime-projection.md)은 관련413(신규24)/전체0·현재 입력4개 메모리 준비를 확인한 직전 단계다. 실제 runtime 전환은 위 최신 기록을 따른다.

## 직전 복구 image 반입/CPU 이력

최신 [복구 image 실제 반입·CPU 검증](docs/design/pilot-recovery-image.md)은 기존 wheel7/877 payload의 새 image를 workstation1 containerd에 실제 반입하고 동일 ID의 no-hostPath/no-GPU CPU 시험·임시5개 UID 정리/별도 부재를 수용했다. 관련 **275수집/call/통과**·전체0다. 제품4의 기존 image/UID/spec/Ready·DB/Unknown은 변경하지 않았고 민감 원문 반출0이다. [검증](docs/evidence/pilot-recovery-image-2026-10-23.json).

다음은 명시 반출 승인 후 같은 source365 실제 custody/과거235 공동 복구와 P1/P2 실제 LWS/GPU 비영 정산·다중노드/사용자 여정, P3 장애/운영 공동 복구·최종 전수다. 후보 image는 제품 rollout/RC가 아니며 **첫 배포판 미완료**다.

## 직전 복구 offline 설치 이력

최신 [복구 CLI offline 설치 검증](docs/design/recovery-offline-install.md)은 정확한 deploy dispatcher·현재42import/하위3help를 기존 설치 검사에 연결했다. 실제 새 venv에 제품7/의존31을 offline 설치해27console/3help·877 payload를 대조했다. 관련 **195수집/call/통과**(신규12)·전체0다. 새 image/실제 배포0·실제 source 반출은 자동 검토 거절로 미실행이다. [검증](docs/evidence/recovery-offline-install-2026-10-23.json).

다음은 정확한 두 파일/목적지 반출 승인→같은 source 실제 custody/과거235 공동 복구, 검토 image/CPU·P1/P2 live·P3 장애/최종 전수다. **첫 배포판 미완료**다.

## 직전 outbox 보존 CLI 이력

최신 [원래 outbox 보존 CLI](docs/design/observation-outbox-custody.md)는 기존 서명/ACK 검증과 원본 불변·독립 사본/키 없는 재검증을 재사용한다. 관련 **179수집/call/통과**(신규22)·전체0다. 실제 노드 내부 원문16/ACK16/witness16·Gap/digest 보존은 확인했지만, 민감 원문 반출은 명시 payload/목적지 승인 부재로 자동 거절·미실행이다. 새 CLI는 실제 image 미포함이다. [검증](docs/evidence/observation-outbox-custody-2026-10-23.json).

다음은 명시 승인 후 실제 같은 source custody/과거 DB·archive·epoch/철회 계보 공동 복구, P1 위험 분리·실제 LWS/GPU 비영 정산/P2 live 여정, 검토 공급·P3 장애/custody/RPO-RTO·최종 전수/RC다. **첫 배포판 미완료**다.

## 직전 archive 복구 검사 이력

최신 [관측 archive 복구 검사](docs/design/restore-observation-archive-audit.md)는 생성/수리/쓰기 없는 archive 모드와 공식 CLI에서 기존 DB·서명·등록/receipt 결속을 대조한다. 관련 **164수집/call/통과**(신규25)·전체0다. 실제064/과거062 사본의 관측 행은0이며 외부 원문 복구 성공이 아니다. 새 source는 실제 image 미포함이다. [검증](docs/evidence/restore-observation-archive-audit-2026-10-23.json).

다음은 원래 실제 원문·키 reference/epoch·철회와 DB 계보 공동 복구, P1 물리 위험 분리·실제 LWS/GPU 비영 정산/P2 live 여정, 검토 공급·P3 장애/custody/RPO-RTO·최종 전수/RC다. **첫 배포판 미완료**다.

## 직전 로컬 역할 복원 이력

최신 [실제064 사본의 로컬 역할 복원](docs/design/local-database-role-restore.md)은 새 `/tmp` DB의 소유권/ACL 포함 복원과 기존 역할5·149객체 지문을 실제 로컬 재시작 후까지 검증했다. 관련 **147수집/call/통과**(신규19)·전체0다. 클러스터·원래 DB/Unknown·제품 활성화 변경0이며 운영 DB·외부 원문/키 공동 복구·RPO/RTO 수용은 아니다. [검증](docs/evidence/local-database-role-restore-2026-10-23.json).

다음은 P1 원래 적격 복구/구체 위험 분리→실제 LWS/GPU 비영 정산·다중노드/P2 live 전체 여정과 P3 외부 원문·키/epoch·철회 공동 복구·동시/in-flight·custody/RPO-RTO·최종 전체 회귀/RC다. **첫 배포판은 미완료다.**

## 직전 DB 정상 재시작 이력

최신 [DB 재시작·복구 검증](docs/design/pilot-database-restart.md)은 현재064 사본/격리 복원149지문·DB UID/RV 교체1회·TLS200과 새870초/59표본의 추가 재시작0을 수용했다. 기존 worker restart2는 지우지 않았고, API/worker UID·Secret/PVC·전체149지문/역할5·Credit/Unknown을 보존했다. 관련 **370수집/call/통과**·전체0이다. [검증](docs/evidence/pilot-database-restart-2026-10-23.json).

**Idle·정상 grace DB 재시작은 실제 LWS/GPU·in-flight/전원상실·운영 RPO/RTO 수용이 아니다.** 다음은 원래 적격 복구/구체 위험 분리·LWS/GPU/비영 정산·P2 전체 여정과 P3 지원 범위/동시·in-flight·공동 복구/custody/RPO-RTO다. native token은 만료 상태다. P1/P2/P3·최종 전체 회귀·첫 배포판은 미완료다.

## 직전 같은 pilot 실제064 전환 이력

최신 [같은 pilot 실제064 전환](docs/design/pilot-live064-upgrade.md)은 DB-owner/역할5·공식 migrate→원래 bootstrap `created=false`→check·기존148객체/원장/Credit/Unknown 보존→제품4 CAS/새 이미지 Ready4까지 수용했다. 임시4개는 원래 UID로 정리했고 DB/PVC·Secret 비release 자격은 보존했다. 관련 **348수집/call/통과**·전체0·제품/TEST 코드0·GPU/Unknown 강제 해제0이다. [검증](docs/evidence/pilot-live064-upgrade-2026-10-22.json).

다음은 **같은 설치 API-only 초기 공급의 실제 CREATE/API CAS/verify → 중앙 reader/LWS·공식 사용자 API/CLI 발급/조회/거절/철회/재시작**이다. 완료 image/064 전환을 반복하지 않는다. P1 실제 GPU/독립 증거/비영 정산·다중노드와 P3 최종 수용·전체 회귀·첫 배포판은 남는다.

## 직전 image 실제 공급 이력

최신 [보정 schema064 image 실제 반입](docs/design/pilot-schema064-image.md)은 검증된875 payload image의 TLS/containerd ref·content·같은 ID CPU smoke를 수용했다. 임시5개는 원래 UID로 정리했고 제품4 UID/spec/Ready·기존 ref는 보존했다. 관련 **399수집/call/통과**·전체0·제품/TEST 코드0·실제 DB/제품 rollout/GPU·Unknown 변경0이다. [검증](docs/evidence/pilot-schema064-image-2026-10-22.json).

다음은 **같은 pilot 실제062→064 owner migrate/check → 제품 CAS rollout → API-only 공급 실제 적용·사용자 API/CLI 여정**이다. image 반입은 DB064/실제 GPU·정산 수용이 아니며 P1/P3·최종 전체 회귀·첫 배포판은 남는다.

## 직전 API 초기 공급 구현 이력

최신 [기존 설치 API-only 초기 공급](docs/design/pilot-access-supply.md)은 전용 immutable 접근 Secret+원래 API CAS를 기존 이력/현재 권한에 연결한다. 공유 Secret·worker3개·DB/TLS/release 원본을 보존하며 새 자격·회계·중앙 활성화는 만들지 않는다. 관련 **511수집/call/통과**(신규39)·전체0·정적7·기존wheel7/875payload다. 실제 RO로 Ready 노드2/제품4·image ref5947e17을 확인했으며 운영 적용/DB/Unknown 변경0이다. [검증](docs/evidence/pilot-access-supply-2026-10-22.json).

다음은 **같은 pilot의 보정 image/실제064 owner-check 전환→공식 초기 공급의 실제 CREATE/API CAS/verify→중앙 API/CLI 사용자 여정**이다. P1 실제 GPU/독립 증거/비영 정산·다중노드와 P3 최종 수용·전체 회귀·첫 배포판은 미완료다.

## 직전 중앙 reader 준비 이력

최신 [중앙 LWS reader의 API-only 입력 연결](docs/design/pilot-serving-access-inputs.md)은 기존 provider factory로 원래 target·키/epoch·DB/TLS/bootstrap을 보존해 준비한다. drift/경쟁/실제 child 중단·새 CLI 재시작·LOCAL API 발급/조회/철회·재시작을 검증했다. 관련 **467수집/call/통과**(신규24)·전체0·정적7·기존wheel7/875payload·실제 pilot 변경0이다. [검증](docs/evidence/pilot-serving-access-inputs-2026-10-22.json).

다음은 **기존 installed Secret/API 초기 access CAS**와 worker projection 선행·응답 유실/경쟁 시험, 같은 pilot064 owner/check·보정 image 공급·실제 중앙 사용자 여정이다. 준비·합성 LWS/LOCAL TLS는 실제 적용/GPU 수용이 아니다. P1/P3·최종 전체 회귀·첫 배포판은 미완료다.

## 직전 owner/import 보정 이력

최신 [pilot owner/이전 import 보정](docs/design/pilot-migration-owner.md)은 DDL 전 현재/session DB-owner 검사와 기존 단일 잠금의 DDL/역할 설정을 연결했다. 현재40개 검사를 유지하면서 이전062의 고정39개 import를 분리했고 실제 offline 공식 CLI의062→064/분리역할5·동시 migrate2·Credit 중복0·계획 DB 재시작을 수용했다. 관련 **359수집/call/통과**·전체0·실제 pilot 변경0이다. [검증](docs/evidence/pilot-migration-owner-2026-10-22.json).

다음은 같은 pilot의 보정 image/064 적용·owner/check와 중앙 LWS용 API-only reader 공급·사용자 발급/조회/철회/재시작이다. 실제 GPU/독립 증거/비영 정산·다중노드·P3 최종 수용·첫 배포판은 미완료다.

## 직전 실제062 백업·복원 이력

최신 [실제062 백업·격리 복원](docs/design/pilot-current062-backup-restore.md)은 승인된 pilot의 READ ONLY 동일 snapshot dump **1,389,834bytes**를 새 /tmp DB에 복원해149지문·원장/Credit/Unknown과 계획 재시작 일치를 확인했다. 최초 전달 실패의 부분 파일은 보존하고 같은 승인 목적지 내부 새 출력/기존 SSH·verify-full TLS로 완료했다. 관련 기존2파일 **53수집/call/통과**·전체0·원본 DB/worker/Unknown 변경0·보존35DB 접촉0이다. [검증](docs/evidence/pilot-current062-backup-restore-2026-10-22.json).

다음은 전환 시점 보호/영향 대조→같은 pilot062→064 owner migrate/check→공식 API-only 공급/CAS·중앙 사용자 접근 여정이다. 실제 GPU/비영 정산·지원 다중노드·외부 custody/RPO-RTO·최종 전체 회귀와 첫 배포판은 미완료다.

## 직전 동일 snapshot 수집 구현 이력

최신 [동일 snapshot 공식 백업 수집](docs/design/database-backup-capture.md)은 기존 감사/원장/Credit과 pg_dump를 같은 exported snapshot에 연결한다. 최종 관련10파일 **176수집/176 call/176통과**(신규31·기존145)·528phase·JUnit377.582초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. source3959 전후 동일·새 `/tmp/g95t.IoiDcrub` fixture 종료 pidfile0을 확인했다. 전체 프로젝트 수집/실행0·후보/실패 합산0·정적8 exit0·875payload/서버wheel1+기존6·새 offline 제품7/의존31/CLI27/import40·SQL001..064/lock/원본11/동결45/도구161/직전72·감사396 보존이다. 별도 새 offline 설치의 공식 recovery verifier도 exit0·역할5/schema064/LOCAL TLS36·같은 수집→기존 custody/quarantine→실제 격리 restore/재시작 일치·복구 단계 회계 변경0이었다. 외부 anchor/journal/ENOSPC는 합성이다. Ubuntu client/libpq16.15 두 archive는 keyring→cached InRelease→Packages→deb→native 파일3개를 대조해 /tmp에만 사용·패키지 설치0이다. 번들 도구의 TLS 미지원 때문에 TLS를 끄지 않았다. 이번 actual cluster/API/live DB 재조회·새 민감 dump·실행 host/GPU/Unknown/rollout0이다. 개발 호스트의 공개 APT 자료/임시 도구 검증과 실제 pilot 수용을 구별한다. 기존 거절된 민감 목적지 export는 재시도/우회하지 않았다. 마지막 실제062/image5947e17/867과 개발064/875·LOCAL 테스트를 구별하며 actual custody/RPO-RTO/운영 복구 활성화는 미수용이다. [검증](docs/evidence/database-backup-capture-2026-10-22.json).

**다음 개발·시험:** 승인된 민감 목적지의 최신 실제062 수집→별도 새 /tmp 실제 restore·같은 snapshot의 원장/Credit/Unknown 비교·복구 보호→같은 pilot 실제062→064 owner migrate/check·공식 API-only 공급/CAS·중앙 provider/epoch·같은 설치 공식 사용자 요청/승인/발급/조회·거절/철회·제품 재시작이다. source062 snapshot은 기존 명시 upgrade 검증으로 다루고 current064 custody/quarantine 입력으로 가장하지 않는다. 실제 LWS root UID chain/실행, P1 원래 source-S1/독립 물리 증거/GPU/LWS 비영 중앙 정산·다중노드와 P3 고정 동시/in-flight 장애/외부 custody/RPO-RTO·최종 안정 전체 회귀는 남는다. 완료 reader 공급/인증·OS/과거 archive 복원 반복·DB35/Unknown/새 source-tenant/timeout 우회0·**첫 배포판/RC 미완료**다.

## 직전 native reader 인증 이력

최신 [전용 reader native 인증](docs/design/serving-reader-native-probe.md)은 실제 전용 단기 토큰으로 공식 probe 두 process의 SSR4/SSAR136/허용 목록4회와 원래 UID/권한·이력을 수용했다. 시험 token 파일은 제거했다. 빈 목록/별도 operator LWS 부재를 실제 LWS UID chain·중앙 활성화/사용자 여정·GPU 정산 수용으로 표시하지 않는다. 최종 관련7파일 **201수집/201 call/201통과**(신규22·기존179)·603phase·JUnit249.990초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. source3955 전후 동일·새 `/tmp/g94t.69fQyova` fixture 종료 pidfile0을 확인했다. 전체 프로젝트 수집/실행0·후보22 합산0·정적7 exit0·874payload/기존wheel7 SHA 재사용·재빌드0·보호 SQL001..064/lock/원본11/동결45/직전117·감사72 보존이다. [검증](docs/evidence/serving-reader-native-probe-2026-10-22.json).

**다음 개발·시험:** 최신 backup 목적지 권한/custody·동일 시점 복구 보호→같은 pilot 실제062→064 owner migrate/check→공식 API-only 공급/CAS→중앙 provider/epoch·같은 설치 공식 API/CLI 요청/승인/발급/실조회·비소유자/CA/주소/UID 변경 거절/철회·제품 재시작이다. 실제 LWS root UID chain/사용자 실행도 필요하다. 기존 dump 거절 재시도/우회·완료 reader 공급/인증/OS/과거 archive 복원 반복0이다. P1 원래 source-S1/독립 물리 증거/GPU/LWS 비영 중앙 정산·다중노드와 P3 고정 동시/in-flight 장애/custody/RPO-RTO·최종 안정 전체 회귀는 남는다. DB35/Unknown 우회0·**첫 배포판/RC 미완료**다.

## 직전 reader 공급 이력

최신 [전용 LWS reader 공급](docs/design/serving-reader-supply.md)은 실제 개발 클러스터에 최소 권한 리소스5개를 생성·보존하고 같은 공식 apply 재실행의 중복0·선택 SAR34(허용5/거절29)를 확인했다. 토큰 인증·SSR/SSAR·실제 사용자 여정은 아직 미수용이다. 관련6파일 **179수집/179실행/179통과**(신규44·기존135)·537phase·252.118초·실패/오류/skip0·경고2·원래 pytest/driver exit0다. 전체 수집/실행0·후보41/3/107 합산0·정적8 exit0·874payload/서버wheel1+기존6·SQL001..064/lock/원본11/동결45/직전90·감사117 보존이다. [검증](docs/evidence/serving-reader-supply-2026-10-22.json).

**다음 개발·시험:** 설치 완료 RBAC를 반복하지 않고 실제 SA UID·native endpoint/CA 결속→제한 토큰 공급·현재 신원/SSR+SSAR 검증을 독립 진행한다. 최신 민감 backup 목적지 권한/custody·동일 시점 복구 보호 후 실제062→064 owner migrate/check·공식 API-only 공급/CAS·같은 설치 공식 API/CLI 요청/승인/발급/조회/거절/철회·재시작을 수용한다. 기존 dump 거절 재시도/우회0이다. P1 원래 source-S1/GPU/LWS 비영 중앙 정산·다중노드, P3 고정 동시/in-flight 장애/custody/RPO-RTO·최종 안정 전체 회귀는 남는다. DB35/Unknown 우회0·**첫 배포판/RC 미완료**다.

## 이전 상태 이력

최신 [공식 offline062→064 설치 전환](docs/design/installed-pilot-upgrade.md)은 이전/현재 설치물의 CLI로 새 /tmp DB의 역할5·동시 migration2·기존 bootstrap/Credit 중복0·구버전 check 거절·재시작 보존을 검증한다. 역할 provisioning의 잠금 우회도 기존 migrator 잠금으로 보정했다. 관련10파일 **226수집/226실행/226통과**(신규36)·전체 회귀0·별도 공식 CLI 전환1회·874payload/서버wheel1+기존6이다. 실제 pilot/managed DB 호출·변경0·마지막 실제062/image5947e17/867은 보존했다. [검증](docs/evidence/installed-pilot-upgrade-2026-10-22.json).

다음은 최신 backup/복구 보호→같은 pilot 실제062→064 owner migrate/check·API-only 공급/CAS·전용 LWS reader 발급/실조회/거절/철회·재시작이다. P1 실제 S1/GPU/비영 중앙 정산·다중노드와 P3 고정 장애/custody/RPO-RTO·최종 전체 회귀가 남고 첫 배포판/RC는 미완료다. [최신 status](docs/design/status.md)와 [필수 잔여](docs/handoff/sol-development/04-remaining-work.md)를 우선한다.

### 직전 설치/복원 이력

최신 [schema062→064 복원 upgrade](docs/design/restore-database-upgrade.md)는 기존053 TEST 조건과 실제062 프로필을 분리했다. 승인된 실제 과거 백업을 새 /tmp DB에만 복원·064 전환하고 journal 외148지문·원장/Credit/Unknown·동시 migration/재실행/재시작 보존을 확인했다. 관련9파일 **135수집/135실행/135통과**(신규22)·전체 회귀0·874payload/서버wheel1+기존6/새 offline CLI27이다. 현재 실제 RO11명령의 주체/UID/boot·제품Ready4/image5947e17은 일치했고 DB/Secret/exec/DDL/rollout0·live schema 재조회0다. [검증](docs/evidence/restore-database-upgrade-062-2026-10-22.json).

다음은 최신 backup/복구 보호→같은 pilot 실제062→064 owner migrate/check·API-only 공급/CAS·전용 LWS reader의 공식 발급/실조회/거절/철회·재시작이다. 과거 archive 전환은 최신 backup 일치·실제 비영 정산/activation이 아니다. P1 실제 S1/GPU/비영 중앙 정산·다중노드와 P3 고정 장애/custody/RPO-RTO·최종 전체 회귀가 남고 첫 배포판/RC는 미완료다. [최신 status](docs/design/status.md)와 [필수 잔여](docs/handoff/sol-development/04-remaining-work.md)를 우선한다.

### 직전 구현 이력

최신 [중앙 LWS 전용 reader·세션·native gateway](docs/design/serving-access-reader.md)는 전용 읽기 신원과 현재 UID chain을 기존 provider/승인·세션·단기 자격·API TLS에 연결했다. Pending 실행도 metadata만 진단하며 가짜 agent/source·회계·물리 반환 권위는 만들지 않는다. 관련31파일 **1038수집/1038실행/1038통과**(신규35)·전체 회귀0이다. 실제 로컬 TLS API/CLI·kubectl·재시작/철회와 새 /tmp DB 설치/복구를 검증했다. 개발064/874 payload·client/server wheel2+기존5/새 offline CLI27이고, 실제 재조회/DDL/RBAC/rollout0·마지막 실제062/image5947e17/867은 보존했다. [검증](docs/evidence/serving-access-reader-2026-10-22.json).

다음은 같은 pilot의 현재 주체/UID·기존 승인·backup 목적지 상태를 대조한 실제062→064 전환/복구·DB-owner migrate/check·API-only 공급/CAS와 실제 LWS reader·공식 발급/조회/거절/철회·재시작 수용이다. P1 원래 S1/GPU/비영 중앙 정산·다중노드와 P3 고정 규모/장애/최신 backup/custody/RPO-RTO·최종 전체 회귀도 남는다. 첫 배포판/RC는 미완료다. [최신 status](docs/design/status.md)와 [필수 잔여](docs/handoff/sol-development/04-remaining-work.md)를 우선하며 아래 다음 작업은 기록 당시 이력이다.

### 이전 구현·실제 수용 이력

최신 [중앙 사용자 LWS 접근 대상 연결](docs/design/serving-access-targets.md)은 가짜 agent/source 없이 기존 승인·현재 권한·CAS/감사·local probe와 기록된 LWS/Pod UID 진단을 연결했다. 개발 schema063/전체871 payload·서버 wheel1 재빌드/기존6재사용·새 offline CLI27, 관련21파일790수집/call/통과(신규31)/2370phase·전체0이다. 실제 재조회/DB DDL/rollout0·마지막 실제 schema062/image5947e17/867은 보존하며 **native LWS reader는 미완료**다. 다음은 전용 GET-only 신원의 LWS/StatefulSet/Pod 현재 UID chain·native gateway와 같은 설치의 공식 API/CLI 발급/실제 조회/거절/철회·재시작 수용이다. [검증](docs/evidence/serving-access-targets-2026-10-22.json). P1 실제 S1/GPU/비영 정산·다중노드와 P3/최종 전체 회귀·첫 배포판/RC는 미완료다.

직전 [API 접근 자격 공급·runtime 비밀 격리](docs/design/pilot-api-access-inputs.md)는 기존 bundle/신원을 보존한 private 사본과 역할별 Secret 마운트를 구현했다. 관련8파일463수집/실행/통과(신규41)·전체0·실제 변경0이며 초기 관리자 Job의 full mount는 유지한다. 당시 wheel7/868 payload는 동일해 재빌드하지 않았다. [검증](docs/evidence/pilot-api-access-inputs-2026-10-22.json).

현재 개발 기준과 실제 수용 범위는 [최신 status](docs/design/status.md)와 [남은 필수 티켓](docs/handoff/sol-development/04-remaining-work.md)을 우선한다. v0.829 후속의 현재 pilot은 `local-v0829-authority-5947e17`이다. 실제 TLS/import/CPU smoke·제품4개 CAS/Ready·역할 격리/공식 설치 check·배포 전후 API32/Unknown 보존을 수용했다. [검증](docs/evidence/pilot-authority-rollout-2026-10-22.json). 실제 사용자 GPU/S1·비영 정산·다중노드와 동일P2/P3/RC는 미완료다. 아래 버전별 다음 작업은 과거 이력이며 현재 착수점으로 반복하지 않는다.

최신 개발 소스의 [pilot 접근 gateway TLS 보정](docs/design/pilot-access-gateway-tls.md)은 같은 API cert/key·listener에 결속해 무조건 거절을 제거했다. 생산7/TEST2·관련334수집/실행/통과(신규46)·전체0이며 wheel3재빌드/4재사용·전체868/의존31/CLI27을 검증했다. 현 actual image는 여전히5947e17/867이고 접근 issuer/reader/gateway 미구성·실제 GET3회의 해당 project inventory scope 항목0이다. 실제 발급/rollout/키/RBAC/host/GPU/DB 변경0이다. 다음은 실제 사용자 실행 scope/source/attempt와 제한 접근 target 결속 확인·공식 Kubernetes API-only 공급·같은 설치의 실제 발급/거절/철회/재시작 수용이다.

이전 [실제 rollback/worker 교체](docs/evidence/pilot-rollback-restart-2026-10-22.json)와 [기존 승인 백업의 격리 복원](docs/evidence/pilot-existing-backup-restore-2026-10-22.json)은 보존한다. archive 복원본과 현재 source의6개 지문 차이, 새 private dump 목적지 자동 보안 거절/실행0 때문에 최신 백업/서비스 RPO-RTO·activation 수용은 아니다. 그 승인·동일 시점 복원/외부 custody 및 실제P1/P3/최종 전수는 별도 미완료이며 완료한 공급/rollback/기존 archive 복원을 반복하지 않는다.

## v0.739 이력

[원래 S1의 owned GSP 요청 loader](docs/design/gsp-owned-origin-loader.md): 기존 BPF/perf/link/FD 정리를 재사용하는 내부 port를 구현했다. 두 link가 살아 있어도 Ready 내구 저장 전에는 disarmed이며, 고정 control RUN의 한 word CAS로만 arm한다. 소비 Read/제한 Raw·누락/철회·별도 Cleanup·응답 유실/부분 실패/재설치·타 thread/fork 거절을 시험했다. 실제 syscall IO는 TEST 대체이며 **실제 ARM/Spark 부착 수용은 아직 아니다.**

최종 **관련12파일797수집/실행/통과·신규107 포함·실패/오류/skip0·각 명령 exit0**, 기존5event/strict coverage5조건의 결과·syscall 동일성/원문 감사 exit0다. 전체 **690파일22114는 수집만**이다. lease/journal 장애가 자기 FD 정리를 막던 결함3건을 재현·보정했고 중간793/795는 합산하지 않는다. source1731·이전1723불변/4보정·신규4·보존45/원본11/SQL001..062/uv.lock 유지다. [증거](docs/evidence/gsp-owned-origin-loader-2026-10-19.json).

다음 **P1-O3/R2**는 원래 actor/공식 설치와 이 내부 port 연결·실제 ARM verifier/context/FD 적격화 및 기존 archive/head·ACK·원래 observer 신원/현재성의 재전송·재시작이다. Free 소유/성공/generation·같은 사용자GPU/LWS·독립 전체 증거/중앙 비영 정산·다중노드→동일 설치P2→고정P3/RC·최신 source 고정 전수/새 설치물 수용이 남으며 첫 배포판 미완료다.

## v0.738 이력

최종 **관련11파일660수집/실행/통과·신규116 포함·실패/오류/skip0·각 명령 exit0**다. 전체 **688파일22007은 수집만**이며 최신 source 전수 통과는 아니다. source1727/보존45·원본11/SQL001..062/uv.lock·기존 replay 동일성 원문 감사도 exit0이다.

[원래 S1의 GSP 진단 원문 보존](docs/design/gsp-original-raw-journal.md): 기존 signed journal에 Begin/Ready/소비 Read intent/제한 Raw/End를 연결했다. 해석 전 내구 저장·COMMIT 응답 유실의 동일 바이트 재생·불확실한 읽기의 비재독·CAS/원래 custody 재검사·fork 잠금 전 PID 거절을 구현했다. 새 journal/source/key/table/회계기·실제 hook은 만들지 않았다. [실제 최종 시험 수와 원문](docs/evidence/gsp-original-raw-journal-2026-10-19.json)을 별도 기록한다.

다음 **P1-O3/R2**는 qualified owned loader/실제 context·FD 정리·원래 observer source 인증과 기존 archive/head·ACK의 재전송/재시작 연결이다. 원래 allocation source의 label을 observer 인증·성공/generation/전체 반환으로 승격하지 않는다. 실제 같은 사용자GPU/LWS·독립 전체 증거·기존 중앙 비영 정산·다중노드→동일 설치P2→고정P3/RC와 최신 고정 source 전수/설치물 수용이 남으며 첫 배포판 미완료다.

## v0.737 이력

[원래 cgroup의 GSP 할당 요청 메타데이터 포착](docs/design/gsp-allocation-origin.md): client/parent/object/actor를 수동 seed로 넣지 않고 선택 요청의112byte만 얻는 코드를 구현했다. 사용자 직렬화 인자는 읽지 않고 완료한 단일 요청은 동결한다. 신규95 포함 **관련8파일821수집/실행/통과**, 공개 C 선언/ELF·원문 감사 exit0다. 전체 **685파일21891은 수집만**이다. 실제 같은 Spark 읽기에서 RM core 후보는 notrace라 제외했으며 새 hook/메모리 수집/GPU/정산0이다.

다음 **P1-O3/R2**는 원래 S1/source/cgroup custody의 qualified loader와 기존 내구 raw journal/headACK 연결·실제 context/LR/누락/정리 검증이다. 요청 포착은 source 인증·할당 성공/generation·전체 inventory가 아니다. 같은 사용자GPU/LWS·독립 전체 증거/중앙 비영 정산·다중노드→동일 설치P2→고정P3/RC가 남으며 첫 배포판 미완료다.

## v0.736 이력

[GSP native 제한 수집·다음 개발/시험](docs/design/gsp-free-native-capture.md): 공개 signed ELF의 TX CALL 오류(+500→+292)를 보정하고 실제 명령29/RELA4·첫 element·worker별 진입/반환·4/20/96byte 제한·CAS/철회/GAP을 구현했다. 신규119 포함 **관련7파일726수집/실행/통과**, C ABI/ELF 제어/독립 원문 감사 exit0다. 전체 **684파일21796은 수집만**이다. 실제 hook/GPU/정산·DB35 변경0·물리 권위/queue 현재성 인증은 false다.

다음 **P1-O3/R2**는 원래 사용자 allocation/source 신원→qualified loader/owned link·누락/정리·기존 raw journal/headACK→실제 같은 실행 GPU/LWS·독립 전체 증거/중앙 비영 정산·다중노드→동일 설치P2→고정P3/RC다. 기존 V6/OS/전수 반복·새 회계기·선택 기능 없이 진행하며 첫 배포판 미완료다.

## v0.735 이력

[GSP Free 제한 decoder 구현·다음 개발/시험](docs/design/gsp-free-copy-decoder.md): 정확 ABI/96byte·checksum·dual sequence·실행/generation label·현재성·CAS/재전송/GAP과 타입 우회7사례를 구현·보정했다. 관련14파일 **587수집/실행/통과(신규133 포함)**, C ABI 대조/원문 감사 exit0다. 최신 전체 **683파일21677은 수집만**이며 이전 source 전수21544를 합산하지 않는다. 실제 hook/GPU/정산·DB35 변경0·새 physical profile 미수용이다.

다음은 native collector의 정확 caller/원래 실행·queue 필터·96byte·비소유 미출력/유실·재시작 로컬 검증→현재성/영향 확인 후 실제 수집→같은 사용자GPU/LWS·원래 source/S1·독립 전체 증거/기존 중앙 비영 정산·다중노드→동일 설치P2/P3/RC다. 기존 V6/OS/설치 반복이나 새 회계기 없이 진행하며 첫 배포판은 아직 미완료다.

## v0.734 이력

[P1 새 관측 후보·다음 로컬 구현](docs/design/gsp-queue-copy-boundary.md): 고정 source/공개 ELF의 GSP 큐→OS copy 경로와 동일 Spark의 trace 적격성·helper4 MODEL20통과/ELF 제어5를 확인했다. 실제 hook/메모리 수집/GPU·정산0·새 physical profile 미수용이다. 다음은 실제 ABI/원래 실행 귀속·완전 frame/checksum/dual sequence/결과의 제한 decoder와 실패·경쟁·재시작 시험이다. 신규 collector 영향은 기존 V6 승인과 대조하며 완료한 전수/OS/설치를 반복하지 않는다.

[최신 전수 종료·독립 감사·잔여](docs/design/current-full-closure-v0734.md): source c74f51a·1714 고정10037의682파일 **21544수집/실행/정리/통과·실패/오류/skip0·actual exit0**, 8worker 모두0·감사72478 exit0이다. 원문/순서/JUnit/source 전후SHA를 대조했고 원래 실패·관련353·MODEL22 합산0이다. 종료된 전수 재실행/재poll0·문서만 검토/통합하며 같은 source의 최신 LOCAL 설치물은 재빌드하지 않는다. 실제P1 GPU/LWS/독립 적격 증거/기존 중앙 비영 정산·다중노드→동일 설치P2→고정P3/RC가 남으며 첫 배포판 미완료다.

## v0.734 이력 — 설치물 준비·전수 실행 중

[최신 소스 설치물·시험·다음 필수 작업](docs/design/reopen-fixed-offline-inputs-v0734.md): c74f51a의 wheel7/native6/캡슐2·새 LOCAL CPU732-reopen을 빌드/독립 검증했다. payload756/import39/CLI27/의존31·기존11이미지/캡슐4 보존·실제 host/cluster/GPU·정산 변경0이다. main443d691을 고정한 **682파일21544 전수10037은 실행 중**이며 봉인 부분95는 최종 통과가 아니다. 관련353통과와 원래21525의21524통과/실패1·exit1은 별도 보존한다. 이번 기록은 별도 branch에만 검토/커밋·main reader 종료 전 통합0이다. P1 실제 사용자GPU/LWS·적격 독립 증거/기존 중앙 비영 정산·지원 다중노드→동일 설치P2→고정P3/RC가 남으며 첫 배포판 미완료다.

## v0.733 이력

[최신 수정·관련 시험](docs/design/rollout-version-reopen-v0733.md)과 [원래 전수 실패 보존](docs/design/original-full-closure-v0733.md)을 `c74f51a`까지 main에 정상 통합했다. source1714/보존45/원본11·596고유 원문 참조와 깨끗한 작업 트리를 대조했다. 관련13파일353수집/실행/통과·실패/오류/skip0이며 SQLite 생성/재열기를 분리하고 닫힌v732 literal만 허용했다. 원래 source f6f698f 전수21525실행/21524통과/실패1·exit1은 그대로 보존한다.

최신 **682파일21544는 수집만·최신 전수 통과0**이다. 같은 고정 소스의 새 전체 회귀와 새 payload 설치물을 준비한다. 이전 LOCAL732는 추가 journal 보정 때문에 최신용으로 미수용·역사 보존이며 실제 제품718/cluster·GPU·중앙 정산 변경0이다. P1 실제 사용자GPU/LWS/원래 source/S1·독립 전체 allocation/end/fence/FD-VMA·기존 중앙 비영 정산/다중노드→동일 설치P2→고정P3/RC가 남고 oldGap/Unknown180을 임의 해제하지 않는다. [통합 기록](docs/evidence/v0733-main-integration-2026-10-18.json)·첫 배포판 미완료다.

## v0.731 이력

[현재 pilot·지원 경계 재검증](docs/design/pilot-scope-support-readback-v0731.md): GET-only 총12회(초기 검사기 namespace 가정 오류 보존/보정)로 node UID/boot/Ready·제품718 원래4Pod UID/imageID/Ready/restart0·원래 helper를 확인했다. Secret/DB/host/GPU/변경0·새 구현/pytest0이며 metadata를 GPU 반환 수용으로 표시하지 않는다. 공식 OS8.1은 Spark 지원 upgrade 대안이 아니다.

같은57080/8worker·main/source 고정·21525수집/봉인 부분2157실행·종료·통과는 최종 통과가 아니다. 문서 branch만 검토/커밋·reader 종료 전 통합0이다. 다음은 지원580의 query/대상 완료·독립 증거 적격화와 실제 사용자GPU/LWS/중앙 비영 정산·다중노드→동일 설치P2/P3/RC·같은 전수 종료 감사다. Unknown180/oldGap 보존·첫 배포판 미완료다.

## v0.730 이력

[NVML ALL·RM 범위 재대조](docs/design/nvml-rm-scope-comparison-v0730.md): 서명된 공개610 라이브러리의 non-vGPU ALL3 mapper/정적 table/control은 같은 Subdevice query 후보를 가리킨다. RM의 internal/kernel 제외만으로 ALL보다 열등하다고 단정하지 않는다. 실제 dispatch/exact580/완전 대상 완료는 미확정·기존 physical 거절/독립 증거/중앙 회계 불변이다. 정적24확인·새 production/TEST/pytest/driver·host 변경0이다.

같은57080/8worker·source1713/main f6f698f 고정,681파일21525수집·봉인 부분1552 call/closed/pass는 최종 통과가 아니다. 문서 branch만 검토/커밋·reader 실제 종료 전 main 통합0이다. 다음 P1-O3/R2는 exact580의 명시적 적격 profile·실제 독립 완료 증거→같은 사용자GPU/LWS/기존 중앙 비영 정산/다중노드→동일 설치P2/P3/RC다. V6 전달/4hook/owner-loss 반복·Unknown180 해제0·첫 배포판 미완료다.

## v0.729 이력

[580 inventory 대안 적격성·고정 전수 착수](docs/design/driver-inventory-qualification-v0729.md): 공개 exact580 source/배포 module을 대조해 debug-only allocation API·client/resource 합계·root/close-only를 완전 반환 backend로 채택하지 않았다. 새 권위/회계기·ALL/current/end/fence 완화·driver/권한/source/예약/정산 변경0이다.

고정 source f6f698f/1713의 새 전수57080은 **681파일21525수집·원래8worker 실행 중**이다.113건 부분 call/closed/pass는 최종 통과가 아니며 이전21512/관련442는 합산하지 않는다. main은 고정하고 문서만 별도 작업트리에서 검증/커밋·종료 전 통합0이다. 다음은 같은 전수 종료 감사와 P1 완전 대상/GSP 관측·독립 증거→실제 사용자GPU/LWS/기존 중앙 비영 정산·지원 다중노드→동일 설치P2/P3/RC다. 제품718/Unknown180은 v728의 실제 근거 참조·이번 새 actual cluster0·첫 배포판 미완료다.

## v0.728 이력

[예약 전 driver 오류 보고 보정·실제 노드 대조](docs/design/pre-reserve-driver-status-v0728.md): 공식 probe가 닫힌 NVML API 이름과 숫자 상태만 보고하도록 구현했다. ALL 필수 검사/현재 권한·동일 metadata session 정리는 유지하며 부분 모드 fallback은 없다. 현재 root 조회에서 WS1/610.43.02의 ALL3은0, Spark/580.178.04는2(Invalid Argument)다. 보정 probe는 Spark의 V6 readonly 호환 검사 뒤 ALL에서 정확히 거절했고 예약/S1/사용자GPU/정산0이다. 권한 추가나 source 회전으로 해결됐다고 표시하지 않는다.

관련10파일 **442수집/실행/종료/통과·신규13·실패/오류/skip0**, 정적10명령/mypy680 통과다. 최신 전체681파일 **21525수집만·전수 실행/통과0**이며 이전 소스21512통과는 합산하지 않는다. 실제 제품718/설치39·22prefix/196source·사용자TLS/Unknown180/예약/Credit 보존이다. 다음 P1-O3/R2는 현재 지원 driver의 완전 inventory·독립 end/fence/FD-VMA 적격화→같은 실제 사용자GPU/LWS/중앙 비영 정산·지원 다중노드→동일 설치P2/P3/RC다. 첫 배포판은 미완료다.

## v0.726 이력

[실제 전체 V6 owner-loss·원래 객체 복구](docs/design/installed-v6-owner-loss-acceptance-v0726.md): 기존 승인 helper에서42hook/44map/170FD·128핀을 생성하고 owner 실제 exit0/pidfd 종료 뒤 같은 keyless 영수증으로 재부착 없이 복구했다. 자기16KiB NO_MAP import–SGT–DMA 해제 연결1·exporter-private free-return1·오류/누락0·128핀 명시적 종료/256이름 부재를 확인했다. 임시 Pod/정책2개 정리·기존 helper/22경로/196source·제품718 Ready4/restart0·사용자TLS/Unknown180/예약/Credit 보존이다.

일반 관측 Pod는 CAP_SYSLOG 부재/kptr_restrict1로 exporter 신원 검사에 실제 실패했다. 권한/sysctl을 추가·완화하지 않았고 helper 수용을 일반 Pod나 공식 사용자 S1 수용으로 대신하지 않는다. 생산/TEST·새 pytest0·이전 같은 source 전체21512통과 합산0이다. 다음은 공식 현재 source/key/epoch·전체 inventory/독립 allocation/end/fence/FD-VMA→실제 사용자GPU/LWS·기존 중앙 비영 정산·지원 다중노드→동일 설치P2/P3/RC다. 물리 반환·정산·첫 배포판은 미완료다.

## v0.724 이력

[Spark V6 실제 설치·추가4hook 수용](docs/design/arm-v6-export-private-acceptance-v0724.md): 명시적 사용자 승인 뒤 같은 ARM capsule을 새 불변 경로에 공식 offline 설치했다. 설치39모듈 SHA·기존21경로/196source 보존, 실제4hook/5map/17FD·miss/error0·마지막 자기 참조의 같은 exporter-private 세대 free-return1·자기FD 정리를 확인했다. 임시 Pod/정책2개는 원래 UID로 삭제·부재 확인했고 새 설치는 보존했다. 제품718 Ready4/restart0·사용자TLS·Unknown180/예약/Credit은 불변이다.

이번 새 pytest0이며 같은 source의 이전 전체21512수집/실행/통과를 합산하지 않는다. 짧은 자기 stat 측정은 부착 중 약28.32% 증가했으므로 전체 성능 수용이 아니다. 다음은 같은 승인 범위의 전체 V6 capture/pin·owner-loss·같은 keyless receipt 복구, 이어 실제 사용자GPU/독립 전체 inventory/end/fence/S1·기존 중앙 비영 정산·다중노드→동일 설치P2/P3/RC다. 물리 반환/정산·첫 배포판은 아직 미완료다. 이미 받은 전달/추가hook 승인을 다시 기다리지 않는다.

## v0.722 이력

다음 Spark 변경은 [공식 V6 전달·추가 hook의 명시적 범위 승인](docs/design/spark-v6-approval-scope.md)을 기다린다. 기존 pilot718은 유지하며 자동 목표 재개만으로 새 host 작업을 수행하지 않는다.

[후보718 실제 반입·같은 pilot 기동 수용](docs/design/candidate718-pilot-acceptance-v0722.md): 같은 전수21512건 통과 source5bdb283의 후보718을 공식 TLS→workstation1 import/ref-content→no-hostpath CPU smoke→release-only CAS로 연결했다. 제품4 Ready/restart0·설치39모듈 SHA·사용자 TLS GET·멱등 재검증의 같은 Pod/ReplicaSet UID·DB/PVC/non-release/Unknown180 보존을 확인했다. 임시5개는 원래 UID 정리·최종 부재/서버 종료 확인이다. 실제 제품은718이며 Spark 새 V6 설치/hook·사용자GPU/비영 정산·P2/P3 전체는 아직 미수용이다. 다음은 실제P1 독립 증거/중앙 정산·다중노드→동일 설치P2/P3/RC이며 첫 배포판 미완료다.

## v0.721 이력

[보정 후보718의 전체 회귀 종료](docs/design/corrected-candidate-full-closure-v0721.md): 원래77364와 worker8개 모두 실제 exit0·681파일 **21512수집/실행/종료/통과·실패/오류/skip0**이다. raw collection/JSONL/report/JUnit·source1713/보존45 독립 대조·이전 통과 합산/전수 재시작0이다. 같은 source 후보718/native6/capsule2와 실제 dry-run5건은 준비 완료지만 제품690/수용694·새 배포/GPU/정산0·첫 배포판 미완료다. 다음은 같은 build의 실제 전달/권한·core-hook 범위 대조→실제P1 GPU/중앙 정산·다중노드→동일 설치P2/P3/RC다.

## v0.720 이력

[후보718 실제 server dry-run·현재 저장소](docs/design/current-candidate-pilot-dryrun-v0720.md): 기존 동일 UID의 Secret1/Deployment4 server dry-run5건 성공·전후 data/spec/UID/generation 불변이다. 실제 apply/import/Pod 재시작/host/GPU/정산0이며 제품은690이다. DB/archive는 각 WS1/Spark RW2·기존 desired3/degraded 유지로 단일 copy 회귀가 아니다. 생산/TEST·신규 pytest0·같은77364/21512건 최종 수용 대기·main 고정/문서 branch만 커밋·첫 배포판 미완료다.

## v0.719 이력

[고정 source offline 후보718·ARM/AMD 준비](docs/design/fixed-source-offline-candidate-v0719.md): 동일 source5bdb283의 native6·v6 capsule2·새 LOCAL CPU 후보718을 실제 빌드/대조했다. 각 payload756/native38/의존31·CPU import39/CLI27/pip check·기존 이미지9/capsule2 보존이다. 생산/TEST·신규 pytest0·전수21512건은 같은77364의 최종 수용 대기다. main은 고정하고 문서만 별도 커밋하며 실제 배포/GPU/정산0·첫 배포판 미완료다.

## v0.718 이력

[같은 보정 후보·설치자 버전 계약](docs/design/corrected-candidate-contract-v0718.md): 닫힌 설치자에 정확한718 한 literal과10개 계약만 추가했다. 신규10건 red3통과/7실패→green10통과·관련19파일782수집/call/종료/통과·정적13명령 통과다. 전체681파일21512건은 수집만·새 전수 통과0이다. 후보718 이미지/native capsule은 아직 준비·승격·실제 설치하지 않았다. 같은 source의 전수와 공식 offline 준비 뒤 실제P1/P2/P3/RC가 남으며 첫 배포판 미완료다.

## v0.717 이력

[실제 pidfd EINTR·제한된 읽기 재검사](docs/design/bounded-pidfd-eintr-v0717.md): 자기 kernel probe EINTR8931회를 근거로 같은 held FD의 Poll(0)만 최대3회로 제한했다. Go red10중6실패→green10통과·native664/race664·Python 관련125·정적13명령 통과다. 신원/current·RPC/timeout/회계 경계는 유지한다. 이전 source1712 전수는21502실행/종료·21501통과/1실패로 실제 종료·대조했고 source1713에는 가산하지 않는다. 수정 source 전체21502건은 수집만이며 정확한 과거 원인·실제P1/P2/P3 수용은 남는다. 첫 배포판 미완료다.

## v0.716 이력

[원전수 초기 Finish 실패·제한 진단](docs/design/full-finish-failure-v0716.md): 같은21502건 전수에서 GPU plan 사례의 변조 전 초기 Finish 거절1건을 확인·원문 보존했다. 단독1/직전2 진단은 정상·원인 미재현이며 원전수 통과/실패 해결에 가산하지 않는다. 고정31파일/885선택 순서 진단은 진행 중이다. 생산/TEST·timeout 변경0·후보 승격0이다. 다음은 원인 규명/보정·관련 시험·고정 source 전수→실제P1/P2/P3/RC다. 첫 배포판 미완료다.

## v0.715 이력

[같은 제품 AMD64 offline 설치물 LOCAL 준비](docs/design/amd64-local-preparation-v0715.md): native3/capsule·파일45+manifest·payload756/native38과 공식 fresh offline wheel7/의존31/import39/CLI27을 exit0으로 대조했다. 독립 로컬 준비만 같은 전수와 병행·실제 host 설치/전달/GPU/정산0이다. 현재21502건은 최종 수용 대기이며 main은 고정한다. 다음은 실제 전수 종료 대조→같은 build 실제P1/P2/P3/RC다. 첫 배포판 미완료다.

## v0.714 이력

[공식 공개 드라이버 입력·정적 ABI 대조](docs/design/public-driver-abi-v0714.md): Ubuntu 서명→Packages→정확한 공개 arm64 패키지 사슬을 검증했고 modules의 nvidia.ko 전체 SHA/build ID가 생산 pin/과거694와 일치했다. callback/ops/공개 BTF를 로컬 대조했으며 Spark 반출/설치/새 hook/GPU/회계 효과0이다. 현재 loaded 상태나 물리 반환 증거는 아니다. 같은21502건 전수는 아직 최종 수용 대기이며 main을 유지한다. 다음은 전수 종료 대조→AMD64 설치물→실제P1/P2/P3 수용이다.

## v0.713 이력

[새 후보712·설치자·실제 dry-run](docs/design/reviewed-candidate-installer-v0713.md): 동일 제품 source의 새 후보 image712를 준비하고 닫힌 설치자에712만 추가했다. 신규10건 red7실패→green10통과·최종 관련647통과·정적10명령 통과다. 실제 기존 pilot의 server dry-run5건과 전후 상태 불변을 확인했다. 실제 apply/import/host/GPU/정산0이다. 변경 source 전체21502건은 수집만이며 제품 source의 이전 전수21492 통과와 구분한다. 다음은 고정 설치자 source 전수→같은 build 실제P1/P2/P3 수용이다.

## v0.712 이력

[고정 source 전수·ARM offline 준비](docs/design/fixed-source-regression-arm-v0712.md): 같은44636이 실제 exit0으로 종료했다. 681파일21492수집/실행/종료/통과·실패/오류/skip0이며 raw collection/report/JUnit/source1712 SHA를 독립 대조했다. 이어 동일 source의 ARM native3/v6 capsule·payload756/의존31을 로컬 검증했다. 실제 배포/GPU/정산은 아니며 제품690/수용694·후보697 철회·첫 배포판 미완료다. 다음은 같은 build의 공식 설치자·영향 범위 검토→실제P1 GPU/독립 증거/중앙 정산→동일 설치P2/P3다.

## v0.711 이력

[같은 source CPU 이미지 준비·남은 수용](docs/design/fixed-source-cpu-staging-v0711.md): 새 미승격 로컬 image에서 wheel7/설치 payload756·import39·CLI27 실행·의존31/pip check를 확인했다. 기존 이미지7개와 main/source1712를 보존했고 실제 배포/GPU/정산0이다. 같은21492건 전수 종료 대조→공식 후보/native/ARM/설치자→실제P1/P2/P3는 남아 있다. 전수 종료 전 main 통합/후보 승격0이다.

## v0.710 이력

[고정 source wheel7 준비·남은 수용](docs/design/fixed-source-wheel-staging-v0710.md): source4e970bb의 순수 Python wheel7 빌드와 source↔wheel756파일·metadata/RECORD·진입점27개를 대조했다. 설치·CLI 실행·image/ARM/실제 GPU 수용은 아니다. 같은21492건 전수는 최종 결과 대기 중이며 후보 승격/첫 배포판 완료는 선언하지 않는다.

## v0.709 이력

[모듈 정합화·검증·남은 작업](docs/design/native-module-graph-v0709.md): native 전체10패키지 readonly 조회/빌드/vet·Go654건과 별도 race654건, Python 관련187건 통과다. 기존 require 버전·checksum을 보존하고 원래 해석된 실제 의존587패키지 동일성을 확인했다. 전체 Python21492건은 수집만이며 다음은 고정 소스 전수1회다. 실제P1/P2/P3 수용·첫 배포판은 미완료다.

## v0.708 이력

[취소 경계 보정·검증·남은 작업](docs/design/metadata-current-cancellation-v0708.md): 같은 peer current 검사 도중 caller가 취소되는 세 결함을 보정했다. 관련 Go384·별도 race384·Python123건 통과이며 전체 Python21492건은 수집만이다. 다음은 Go 전체 그래프 정합화와 고정 소스 전체 회귀다. 과거 CRI 원인 미확정·실제P1/P2/P3 수용 잔여·첫 배포판 미완료를 유지한다.

## v0.707 이력

[현재 변경·시험·남은 작업](docs/design/cri-test-interpreter-v0707.md): 별도 작업트리의 CRI stdio 시험 인터프리터 경로만 보정했다. 관련128건 통과·전체21492건 수집만이며, 원래 CRI 실패 원인 미확정·첫 배포판 미완료를 유지한다. 생산/권한/회계·배포 변경0이다.

## v0.706 이력 — 원전수 실패2 보존·보정 main 통합

검토와 커밋 후 재검토를 거쳐 **e4917da main 정상 fast-forward 통합 완료**다. branch/main source1711 SHA·이전 검증 원문과 보존45·SQL001..062/uv.lock을 대조했다. [실제 통합 기록](docs/evidence/v0706-main-integration-2026-10-17.json). 통합은 새 시험 통과·제품 배포가 아니며 CRI 원인 미확정/보정 source 전수 미실행·첫 배포판 미완료를 유지한다.

[실제 종료 대조](docs/evidence/integrated-regression-failure-audit-v0706-2026-10-17.json). 원래 main629/source1710 전수는 **21490 수집/21490 call 실행/21490 종료·21488 통과/2실패·오류/skip0**, 실제 coordinator exit1로 종료했다. 8개 worker와 raw collection/report/JUnit ID·source1710 전후SHA를 독립 대조했다. 긴 V4 두 항목도 재시작 없이 실제 통과했지만 보정 source의 새 통과나 성능 보장으로 소급하지 않는다. **종료된74763은 다시 poll/재시작하지 않는다.**

gRPC 종료 표현은 v705 TEST 보정·관련170건으로 확인했으나 보정 source 전수는 미실행이다. CRI line194 실패의 원인은 아직 미확정이며 v706 실패 계약 관련73건·추가 문맥 진단을 원래 실패 해결로 표시하지 않는다. [계약과 다음 개발/시험](docs/design/installed-finish-uncertainty-v0706.md). 정확한39파일 순서는 원본629의 독립 작업트리/session48746에서 진단 중이고 main 소스를 읽는 전수와 분리한다.

통합된 보정 source1711은 기존 v706 관련 source와 같고 전체681파일 **21492개는 수집만·새 전수 실행/통과0**이다. 이번 통합 완료 기록은 문서만 변경했다. 원래 실패/과거 소스 통과·단독/진단 결과를 새 전수에 가산하지 않는다. SQL001..062/uv.lock·원본11/보존45·native·서명 원문/dump·oldGap/Unknown180을 보존하며 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 독립39파일 순서 진단의 실제 실패 위치로 CRI 원인을 보정한다. 현재 실패가 남은 동안 후보 승격이나 전수 반복을 하지 않는다. 그 뒤 고정 보정 source 새 전수→새 공식 offline 배포물/설치자 검토→같은 build의 독립 allocation/end/fence/전체 inventory/host FD-VMA·같은 실제 user GPU/S1/raw/archive/headACK/current·기존 중앙 비영 정산/다중노드→동일 설치P2/P3/RC다. 완료한 OS/설치 반복·Unknown 소급 해제0이다.

## v0.706 이력 — 설치된 Finish 불확실 오류 계약 검증

[계약·원인 미확정·LOCAL/실제 구분](docs/design/installed-finish-uncertainty-v0706.md). 같은 설치 Go client→원래 owner/factory의 Finish ACK 손실·다른 요청 digest 거절을 신규2건으로 검증했다. 원래 node/journal·게시 원문/inode·시도1·native/GPU 실행0·같은 helper 재요청 거절을 확인했다. 일반 오류를 native 거절 확인으로 인정하지 않으며 기존 양성 시험의 기대값·생산/fixture/CLIENT·제한 시간·권한·회계 변경0이다.

최종 관련5파일 **73 수집/73 call 실행/73 종료/73 통과·신규2·실패/오류/skip0**, collection/report/JUnit exact·source1711 전후SHA/기존 v705 source1710 불변이다. 정적9개 관문·mypy680 오류0이며 새 전체681파일 **21492개는 수집만·전수 실행/통과0**이다. 단독2·관측 harness24·이전170·main 부분 통과를 합산하지 않는다.

main 원전수는 알려진 실패2건을 보존한 같은 실행이다. CRI의 원래 line194 실패 원인은 **미확정**이며 별도 정상 재현은 보정 증거가 아니다. 이번은 실패 계약 TEST 보강이지 원래 실패 해결이 아니다. main 소스/HEAD를 바꾸지 않으며 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 원래 전수 실제 종료·모든 실패 대조와 CRI 원인 보정→source reader 종료 뒤 branch 통합→고정 보정 source 새 전수다. 이어 새 공식 배포물·독립 allocation/end/fence/전체 inventory/host FD-VMA·같은 실제 user GPU/S1/raw/archive/headACK/current·기존 중앙 비영 정산/다중노드·동일 설치P2/P3/RC다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.705 이력 — deadline 취소 경합의 TEST 보정

[계약·진단/실제 구분](docs/design/grpc-deadline-cancellation-oracle-v0705.md). 원래 main 전수에서 deadline 기대값 대신 CANCELLED/RST8이 나온 실패1건을 보존했다. 같은 원래 생산 소스의 별도12회 진단에서 두 표현을 모두 관측하고 전송 오류1회·loss latch·실행 open·효과/호출 증가0·재시도 거절을 확인했다. 고정 grpc-go1.78.0의 deadline RST_CANCEL 경로와 일치한다. TEST 두 함수만 두 종료 표현을 정확히 허용하고 먼저 안전 상태를 검증하도록 보정했다. 생산 코드·fixture/CLIENT·timeout·권한·회계 변경0이다.

최종 관련6파일 **170 수집/170 call 실행/170 종료/170 통과·신규0·실패/오류/skip0**, collection/report/JUnit exact·source1710 전후SHA/기존1708 불변·mypy680 포함 정적9개 관문 통과다. 전체680파일 **21490개는 수집만·보정 source 전수 실행/통과0**이다. 진단12와 원래 main 부분 통과는 가산하지 않는다. 원래 main의 실패1건 전수는 아직 실행 중이며 새 결과로 소급 통과 처리하지 않는다. 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/정산0·첫 배포판 미완료다.

12경로 최종 검토10개 관문·private116/이전138·176개 SHA·보존45개·생산/fixture/timeout 불변도 확인했다. 다음 **CI/P1-O3:** 원래 전수 실제 종료·실패 대조→main 통합→고정 보정 source 새 전수다. 이어 새 공식 배포물·설치자 검토, 같은 build의 독립 allocation/end/fence/전체 inventory/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·backup/restore·RPO/RTO·runbook·RC다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.704 이력 — 새 journal 단일 replay·main 통합

[구현·LOCAL/실제 구분](docs/design/fresh-journal-single-replay-v0704.md). shared journal이 같은 새 원문을 두 번 replay하던 중복만 제거했다. 모든 호출의 새 원문 읽기·완전한 서명/한도/현재 binding 검사와 append의 기존 prospective 검증·SQL은 유지한다. 상태/권한 캐시·ELF 해시 생략·새 회계기0이다. 최종 관련17파일 **540 수집/540 call 실행/540 종료/540 통과·신규15·실패/오류/skip0**, 원래 collection/report/JUnit ID 일치다. 신규15의 수정 전13통과/2실패·보정 후15통과는 별도 기록하며 합산하지 않는다. source1710/기존1708 불변·mypy680 포함 정적14개 관문 통과다. 전체680파일21490개는 **수집만·새 소스 전수 실행/통과0**이다.

원래 e93 전수는 **21468 수집/call/종료·21466 통과/2실패·오류/skip0**으로 끝났다. 두 실패는 v703에서 보정한 패키지 경계·정확한 참조 목록이다. 원래 긴 V4 항목도 재시작 없이 통과했으나 새 소스 통과/성능 보장으로 소급하지 않는다. 별도 한도 진단·현재성을 no-op으로 바꾼 합성 호출 모델의 수용 채택0이다. 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/실제 정산0·첫 배포판 미완료다.

검토10개 관문·커밋 후 재검토를 거쳐 **b935c2f main 통합 완료**다. 통합 source1710과 검증 branch SHA·private176/이전138·SQL001..062/uv.lock/보존45개를 대조했다. 문서 작성 시점 새 전수 통과0이며, 준비된 원래677파일 순서+신규3파일/22건의 새 전수를 별도로 실행한다. 이전 관련/원전수 통과를 가져오지 않는다.

다음 **CI/P1-O3:** 고정 보정 소스21490건 전수다. 이어 같은 build의 독립 allocation/end/fence/전체 inventory/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·backup/restore·RPO/RTO·runbook·RC다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.703 이력 — 영수증 포트·참조 목록

[구현·LOCAL/실제 구분](docs/design/settlement-receipt-port-v0703.md). 애플리케이션의 DB 직접 참조를 기존 repository 포트로 옮기고 같은 UoW 연결의 원래 중앙 reconciler를 재사용했다. 검토된 직접 참조 TEST 목록은 정확한 상대경로3개만 가산해7→10으로 갱신했으며 scanner/CVE·권위 판정은 변경하지 않았다. 같은 Git 저장소의 분리 작업트리에서 관련16파일 **360 수집/360 call 실행/360 종료/360 통과·신규7·실패/오류/skip0**, source1709 전후SHA/기존1703 불변·mypy680 포함14 gate 통과다. 새 전체679파일 **21475개는 수집만·새 소스 전수 실행/통과0**이다. 원래 main의 source1707/HEAD/깨끗한 상태와 진행 중 전수는 별도로 보존하며 통합은 종료 대조 후다. 환경 오류 시도·private 후보·이전 소스 통과는 합산하지 않는다. 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/실제 정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 원래 전수의 실제 종료·모든 실패를 대조한 뒤 수정 branch를 통합하고 고정 보정 소스의 전수를 새로 실행한다. 이어 같은 실제 user GPU/독립 allocation·end·fence·전체 inventory·host FD-VMA/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3/RC다. OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.702 이력 — bootstrap 제어 예외 보존·전수 대기

[구현·LOCAL/실제 구분](docs/design/bootstrap-control-flow-v0702.md). CPU 서비스 생성자가 원래 정리 후 KeyboardInterrupt/SystemExit까지 일반 bootstrap 거절로 감싸던 경로를 보정했다. 기존 creator lease처럼 제어 예외는 같은 객체로 전파하고 일반 오류 비공개 처리·현재 권한·CAS·원래 close/drain·소비 lease는 유지한다. 실제 고정 source 관련10파일 **327 수집/327 call 실행/327 통과·신규6·실패/오류/skip0**, 원래 collection/report/JUnit ID 일치·source1707 전후SHA/기존1705 불변·mypy680 포함14 gate 통과다. 이전 source 순서 재현273통과·분리 후보6통과는 합산하지 않는다. 최신 전체677파일 **21468개는 수집만·전수 실행/통과0**이다. 원래 CPU publication 거절과 과거 RPC bootstrap 실패의 역사적 원인은 미확정이다. 제품690/마지막 수용694·새 배포/GPU/정산0·후보697 철회·첫 배포판 미완료를 유지한다.

다음 **CI/P1-O3:** 커밋 고정 source21468건을 새로 전수 실행하고 원래 CPU publication/bootstrap 거절의 문맥·단계 증거를 대조한다. 관측 만료만으로 재시작하거나 부분 통과로 후보를 승격하지 않는다. 대기 중인 전달 범위와 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3/RC가 남는다. OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.701 이력 — 타입 계약·재생 보정, 전수 미통과

[구현·LOCAL/실제 구분](docs/design/type-contract-replay-repair-v0701.md). 전체 타입 오류178건/29파일을 기존 범위·억제 변경 없이 보정했다. 원래23프로파일188 BPF 출력·8개 MRO/메서드 소유자를31개 시험으로 고정했다. TEST FD 번호 재사용·CLI 정책 시계와 V5/V6 두 번째 서명 관측의 graph 참조 누락을 보정했다. 최종 관련10선택 **244 수집/244 call 실행/244 통과·신규37·실패/오류/skip0**, source1706 전후SHA/기존1672 불변·mypy680 포함14 gate 통과다. 최신 전체676파일 **21462개는 수집만·전수 실행/통과0**이다. 이전 전수는21456 수집/16969통과/3실패, 다음 전수는21460 수집/6653통과/3실패에서 중단했다. CPU metadata/서비스 bootstrap 거절은 원인 미확정이며 단일·파일·16회 반복 통과가 원본 실패를 대신하지 않는다. 실제 제품690/수용694·새 배포/GPU/정산0·후보697 철회 유지·첫 배포판 미완료다.

다음 **CI/P1-O3:** 원래 CPU metadata/서비스 bootstrap 거절의 순서·문맥/단계 진단과 원인 보정→고정 source 전수 완주를 우선한다. 전수 통과 전 새 후보를 승격하지 않는다. 대기 중인 전달 범위와 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 사용자 여정/복구→P3/RC가 남는다. 완료한 OS/설치를 반복하거나 oldGap/Unknown을 소급 해제하지 않는다.

## v0.700 이력 — 실제 original OCI wire 호출 계약 보정

[구현·LOCAL/실제 구분](docs/design/original-oci-real-wire-contract-v0700.md). 전체 CI 점검에서 실제 GPU pre-store OCI 호출의 keyword-only sandbox_id/원래 정책 누락과 CPU 공통 메서드 서명 불일치를 확인해 보정했다. 느슨한 binder 대역을 실제 CRI wire 검증으로 교체하고 CPU GPU-only 입력·현재 wire/재전송·실패 latch 거절을 유지했다. 관련126파일 **4956 수집/4956 통과/0 skip·실패/오류0·신규21**·8개 비중복 shard·source1705 전후SHA/기존1698 불변이다. 전수 pytest는0이며 전체 mypy는180/31파일→178/29파일로 여전히 실패한다. 기존 후보697은 알려진 결함으로 승격 보류·설치자 허용 철회·원문 산출물 보존이며 재빌드0이다. 실제 제품690/마지막 수용694·새 actual GPU/배포/정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 남은29파일178건의 타입 계약을 검사 범위/오류 억제 변경 없이 한 묶음으로 보정하고 고정 source 전수 회귀를 수행한다. 이후 새 보정 후보를 준비한다. 후보697을 보정된 것처럼 재표기하거나 승격하지 않는다. 대기 중인 전달 범위 응답과 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3/RC가 남는다. 완료한 OS/설치 반복·부분 metadata 권위 승격·과거 Gap/Unknown 소급 해제0이다.

## v0.699 이력 — V6 후보 release-only 설치자 LOCAL 준비

[구현·LOCAL/실제 구분](docs/design/v6-release-installer-readiness-v0699.md). 공식 release-only CAS 설치자의 닫힌 목록에 검토된 후보697 한 개만 추가했다. 응답 유실·재시작/멱등성·same-schema/archive/non-release 보존·마지막 target 경쟁·쓰기 사이 권한/boot/namespace 상실 및 미검토696/698/개행 거절을 검증했다. 관련14파일 **643 수집/643 실행/643 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1704 전후SHA 일치/기존1702 불변·전체0이다. 기존 후보697의 payload756/ARM 전체 입력과 v698 private91 SHA가 일치해 재빌드0이다. LOCAL/TEST이며 실제 제품690/마지막 수용694·공급/배포/host/GPU/정산0·첫 배포판 미완료다.

다음 **P1-O3/R2:** 대기 중인 데이터 전달 범위 응답을 확인하고 같은 build의 exporter/peer 마지막 참조·전역 core hook 영향을 검증한다. 준비된 공식 V6 후보와 새 불변 ARM 설치를 같은 원래 capture에 연결하며 설치만 반복하지 않는다. 전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 metadata 권위 승격·과거 Gap/Unknown 소급 해제0이다.

## v0.698 이력 — 통합 V6 offline 후보·ARM capsule LOCAL 준비

[구현·LOCAL/실제 구분](docs/design/v6-offline-candidate-inputs-v0698.md). 고정 sourcee1bcd81의 통합 V6를 wheel7·새 image697/비특권 RO CPU·756-payload ARM native3/v6 capsule에 묶어 검증했다. import39/CLI27/의존31·source1704 SHA·도구161/upstream1409·기존6이미지/host 설치물을 보존했다. 이번은 문서만 변경·신규 pytest/전체0이며 v697 관련3865 고유 항목 통과·신규/확장75는 참조만 한다. 실제 제품690/마지막 수용694·ARM 실행/host 설치/재배포/새 hook/GPU/정산0이다. 데이터 전달 미응답·ALL/RM USER 및 부분 metadata 반환 거절·oldGap/Unknown180 보존·첫 배포판 미완료다.

다음 **P1-O3/R2:** 대기 중인 데이터 전달 범위를 해결한 뒤 같은 build의 exporter/peer 마지막 참조와 전역 core hook 영향을 검증하고, 준비된 공식 V6 image/39-module 새 불변 설치물을 같은 원래 capture에 연결한다. 설치만 반복하지 않는다. preexisting/pool/deferred/firmware·전체 inventory/독립 end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/빌드 반복·과거 Gap/Unknown 소급 해제0이다.

## v0.697 이력 — exporter 원래 capture·S1·128pin 복구

[구현·LOCAL/실제 구분](docs/design/exporter-original-capture-v0697.md). exporter 관측을 명시적 V6의 원래 grant 전 capture·5-port actor·서명 S1·128개 원래 pin·keyless RO 복구에 연결했다. V5 import→SGT→DMA는 재사용하고 별도 RM_exports/4hook만 추가한다. 공개 ABI/ops의 예약 전 RO preflight와 실제 시작 재검사를 유지하며, raw native state와 보고 메서드를 분리했다. 공식 fresh-install import는37→39이다. 관련 **3865 고유 항목 수집/실행/최종 통과·신규·확장75**·실패/오류/skip0·collection/JUnit exact다. 초기10shard의 TEST 기대값1 보정 뒤 해당 파일·공유 fixture 소비 파일33개를 재검증해 대체했다. 보정 source1704 전후SHA/다른1703 불변·기존1683 불변이며 초기 실패/반복·예비 결과는 합산하지 않는다. 이번은 LOCAL/TEST이며 새 실제 hook/GPU/원문 공급/정산0·제품 마지막 image690/수용694·전체 회귀0·첫 배포판 미완료다.

다음 **P1-O3/R2:** 기존 데이터 전달 범위의 미응답 확인 후 같은 build의 exporter/peer 마지막 참조·전역 core hook 영향을 공식 V6/39-module 설치물의 원래 capture와 함께 실제 검증한다. preexisting/pool/deferred/firmware·전체 inventory/독립 end/fence/host FD-VMA→같은 실제 사용자 GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 metadata 권위 승격·완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.696 이력 — 원래 exporter-private 세대·양성 파괴 관측

[구현·LOCAL/실제 구분](docs/design/export-private-generation-v0696.md). 원래 NVIDIA exporter의 공개 ops/priv 신원과 성공 생성→같은 세대 kfree 복귀를 연결하는 명시적 관측을 구현했다. callback 조기 복귀·FD/프로세스 종료는 해제로 세지 않는다. 기존 세대 CAS/불변 이력/owned FD를 재사용하고 V1~V5·ALL/RM USER 거절·S1/중앙 회계를 보존한다. 실제 Spark 공개 BTF와 bpftool 선언의56/16/48 배치를 대조했으며, 새 hook/GPU/S1/물리 반환/정산 수용은0이다. 관련 **3585 수집/3585 실행/3585 통과·신규150**·8개 비중복 shard·collection/JUnit exact다. TEST fixture 보정 뒤 core2818 재검증/다른1701 SHA 불변·최종 source1702 전후SHA 일치/기존1692 불변·전체0이다. 예비 실패/통과·계획 중단한 단일 capture는 합산하지 않는다. 실제 제품 image690/마지막 수용694와 구분하며 첫 배포판 미완료다.

다음 **P1-O3/R2:** 같은 build의 exporter 양성 파괴·peer 참조와 전역 kfree 관측 영향을 검증하고, 적격 보정 묶음으로 원래 grant 전 capture/actor/S1/pin 복구를 연결한다. preexisting/pool/deferred/firmware·지원 전체 inventory/독립 end/fence/host FD-VMA→같은 실제 사용자 GPU/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 관측의 반환 권위 승격·완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.695 이력 — 원래 live anchor/member 종료 경쟁 보강

[구현·LOCAL/실제 구분](docs/design/original-anchor-member-end-v0695.md). 원래 live end의 `/proc` 1회 열거가 늦은 fork/exit 자식을 놓칠 수 있음을 재현하고, 같은 원래 cgroup FD/pidfd에서 anchor 단독·자식 subtree의 양성 empty를 host FD/VMA census 전후 확인하도록 보강했다. retired end·wire·중앙 usage/release/원장/Credit·ALL/RM USER 거절은 그대로다. 관련13파일 **527 수집/527 실행/527 통과·신규56**·경고3·실패/오류/skip0·collection/JUnit exact·source1698 전후SHA 일치/기존1694 불변·전체0이다. 예비 재현/TEST mode 오류·좁은114 통과는 합산하지 않는다. LOCAL/TEST 증거이며 새 actual host/GPU/배포/정산0·제품 마지막 실제 image690/v694·Unknown/oldGap 보존이다. 첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원 driver 전체 inventory·독립 end/fence/host FD-VMA의 적격 경로를 검증하고, 보정 묶음이 고정된 뒤 공식 offline 설치물/같은 실제 사용자 GPU·S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit을 수용한다. ALL 미지원·RM USER-only 거절을 부분 관측으로 우회하지 않는다. 이어 지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/V5 설치/owner 상실 반복·중복 회계기·oldGap/Unknown 소급 해제0이다.

## v0.694 이력 — 공식 V5 원래 pin·owner 상실·SGT/DMA 관측

[설계·실제/LOCAL 구분](docs/design/installed-v5-owner-loss-acceptance-v0694.md). 설치된 공식 V5에서 원래115 pin/38hook/153trace FD를 생성하고 owner의 실제 pidfd 종료 뒤 같은 영수증을 RO 복구했다. 자기16KiB NO_MAP/import의 원래 SGT→DMA 사슬을 관측했으며 최종 미연결 DMA0/SGT0·양성 완결 import/SGT/DMA 사슬1이다. 명시적115pin 종료·자기230이름 부재·원래 Pod/정책 UID 정리·기존 capsule21/source196 SHA·제품690 Ready4/사용자 TLS/Unknown180을 확인했다. 관련11파일 **430 수집/430 실행/430 통과·신규0**·경고2·source1697 불변·전체0이다. 이번 관측을 과거 V4 입력의 소급 증명이나 전체 반환/사용자 S1/비영 정산 권위로 삼지 않는다. 첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원 driver의 전체 inventory와 독립 end/fence/전체 host FD-VMA 실행 가능성을 검증하고, 이번 V5 사슬을 포함한 exporter-peer/preexisting/pool/deferred/firmware 범위를 기존 physical fact issuer에 적격화한다. ALL-driver 미지원·RM USER-only 거절을 부분 typed metadata로 우회하지 않는다. 같은 실제 user GPU/raw/archive/headACK→기존 중앙 비영 usage/원장/Credit·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/설치/단순 owner 상실 반복·새 회계기·oldGap/Unknown 소급 해제0이다.

## v0.693 이력 — ARM offline 설치·공식 V5 import 수용

[설계·실제/LOCAL 구분](docs/design/arm-offline-v5-host-acceptance-v0693.md). 준비된754-payload V5 ARM capsule을 Spark의 새 불변 prefix에 공식 offline 설치하고 dependency31/CLI27/원래 pause archive·핵심 import37 SHA·V5 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID 정리·후속 부재 확인 후 원래 RO helper에서 같은 설치를 재검증했다. 기존 prefix20/source196 SHA·제품690 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap을 보존했다. 제품/설치자/시험 코드 변경0·관련8파일 **350 수집/350 실행/350 통과·신규0**·경고2·실패/오류/skip0·source1697 전후SHA 일치/전체0이다. observer/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V5의 원래 actual capture/115pin/owner 상실·DMA 입력 출처를 fresh build/target/current 권한·hook/map/pin/FD 영향 대조 후 검증하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 원래 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 V5 설치/OS·불필요한 source 등록 반복과 oldGap/Unknown 소급 해제0이다.

## v0.692 이력 — V5 후보 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](docs/design/v5-candidate-pilot-acceptance-v0692.md). 고정 제품 source75d4796/image690을 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import37 SHA·사용자 API TLS GET·멱등 재검증을 수용했다. 개발692는 검토된690 literal/관련 시험만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인·원래 서버 exit0/listener 종료이며 이미지/원문은 보존한다. 관련14파일 **619 수집/619 실행/619 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1697 전후SHA 일치/기존1695 불변·전체0이다. ARM V5 capsule은 LOCAL 준비만·host 설치/actual V5 hooks/GPU/비영 정산0이다. Unknown180/예약/Credit·oldGap/RM USER 및 V5 metadata-only 반환 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 준비된 V5 ARM capsule을 fresh 동일 범위 대조 후 새 불변 prefix에 공식 설치/import37하고 원래 actual V5/pin115/owner 상실·DMA 입력 출처·exporter-peer/preexisting/pool/deferred/firmware·current/end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한690 공급/OS·구 prefix 덮어쓰기·과거 Gap/Unknown 소급 해제0이다.

## v0.691 이력 — 통합 V5 offline 후보·ARM capsule LOCAL 준비

[구현·LOCAL/실제 구분](docs/design/v5-offline-candidate-inputs-v0691.md). 고정 source75d4796의 통합 V5를 wheel7·새 image690/비특권 RO CPU·754-payload ARM native3/v6 capsule에 묶어 검증했다. import37/CLI27/의존31·source1697 SHA·도구161/upstream1409·이전5이미지/기존 설치물을 보존했다. 이번은 문서만 변경·신규 pytest/전체0이며 v690의 관련1925 수집/실행/통과를 새 실행으로 합산하지 않는다. 실제 제품684/마지막 수용688·ARM 실행/host 설치/재배포/observer/GPU/정산0이다. oldGap/Unknown180/예약/Credit·RM USER 및 V5 metadata-only 반환 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** image690를 기존 release-only CAS 설치자에서 검토하고 fresh 동일 target/권한/영향을 기존 승인과 대조해 공식 공급·import·같은 설치 CPU 기동·새 불변 ARM prefix import를 수용한다. 이어 원래 actual V5/pin115/owner 상실·DMA 입력 출처·exporter-peer/preexisting/pool/deferred/firmware·원래 current/end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/독립 SGT 재포장·구 prefix 덮어쓰기·과거 Gap 소급0이다.

## v0.690 이력 — 원래 import→SGT→DMA capture·복구

[구현·LOCAL/실제 경계](docs/design/original-import-sgt-dma-capture-v0690.md). 전향적 SGT backing 세대를 DMA 진입/복귀에 연결하고 명시적 V5의 원래 capture·actor·signed S1·115pin/RO owner 상실 복구를 구현했다. 모호성·재사용/늦은 연결·부분 시작/pin/Ready 응답 유실·권한/이력 경쟁·재시작을 거절한다. 기존 V1~V4/bytecode16·중앙 경로 보존·공식 import closure33→37이다. 관련32파일 **1925 수집/1925 실행/1925 통과·신규175**·4 shard 경고 총8회·실패/오류/skip0·collection/JUnit exact다. TEST2 보정 뒤 core1799 재검증/이전 core는 미합산·생산 포함 나머지1695 불변·기준1676 불변·전체0이다. 실제 kernel/GPU·설치/재배포·중앙 정산0·제품684/마지막 실제 수용688이며 첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 통합 V5의 고정 source로 공식 후보·전체 ARM capsule을 준비하고 fresh 지원 build/target/current 권한·증가분(hook4/map5/pin13/FD17)을 기존 승인과 대조한다. 같은 새 불변 설치의 import37·원래 actual V5/pin115/owner 상실·양성 세대 사슬로 DMA 입력1의 출처를 판별한다. exporter-peer/preexisting/pool/deferred/firmware·원래 current/end/fence/전체 host FD-VMA 적격화→같은 실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/설치 반복·부분 metadata 권위 승격·oldGap/Unknown 소급 해제0이다.

## v0.689 이력 — 원래 import→SGT 등록 세대 연결

[구현·LOCAL/실제 경계](docs/design/original-import-sgt-registration-v0689.md). 고정 NVIDIA580.178.04 공식 archive/file4를 대조하고, 공개 nv_register_sgt/nv_unregister_sgt의 원래 import→등록 신원을 세대 CAS·보존 history·양성 해제로 연결했다. 진입 import stamp의 복귀 재검사·미관측/늦은 주소 연결 거절·partial native 정리·sticky 관측 실패를 구현했다. 기존 V4 resource bytecode12/wire·중앙 경로 보존, 새 경로의 실제 kernel/GPU·설치·S1/pin 통합0이다. 관련23파일 **1501 수집/1501 실행/1501 통과·신규137**·경고2·당시 source1692 전후SHA 일치다. 새 TEST만 서식 변경 후 AST동일/나머지1691 SHA불변·137 수집/실행/통과를 별도 재검증했으며 두 실행을 합산하지 않는다. 기존1684 불변·전체0이다. 실제 제품684/마지막 수용688이며 DMA 입력1의 실제 원인·전체 반환/정산·첫 배포판은 미완료다.

다음 **P1-O3/R2:** 원래 import→SGT→DMA 전체 사슬의 전향적 backing 세대·모호성/해제/재사용 경쟁을 구현하고 새 명시적 capture/actor/pin/RO-owner-loss profile에 묶는다. 통합 후 같은 지원 build의 실제 원래 관측으로 DMA 입력1 출처를 판별한다. 독립 SGT만 재포장/재배포하지 않는다. exporter-peer/preexisting/pool/deferred/firmware·current/end/fence/전체 host FD-VMA 적격화→같은 실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드/ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.688 이력 — 공식 V4 원래 pin·owner 상실 복구 수용

[설계·실제/LOCAL 구분](docs/design/installed-v4-owner-loss-acceptance-v0688.md). 설치된 공식 V4에서 원래102 pin을 생성하고 owner의 실제 pidfd 종료 뒤 같은 영수증을 RO 복구했다. 자기16KiB NO_MAP/import 참조 유지→양성 page free1/DMA unmap2/import release1과 OS154/RW2 종료·오류0을 관측했다. 명시적102pin 종료·자기204이름 부재·원래 Pod/정책 UID 정리·기존 capsule20/source196 SHA·제품684 Ready4/사용자 TLS/Unknown180을 확인했다. 관련7파일 **118 수집/118 실행/118 통과·신규0**·경고2·source1689 불변·전체0이다. DMA 입력1 미연결·전체 반환/실제 사용자 S1/중앙 비영 정산은 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 V4에 남은 미연결 DMA 입력1의 원래 import/backing 출처와 exporter-peer/preexisting/pool/deferred 범위를 규명하고 세대·실패/경쟁/재시작 시험으로 보강한다. 같은 원래 current/end/fence/전체 host FD-VMA와 적격화한 뒤 실제 user GPU/raw/archive/headACK→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수로 진행한다. 완료한 OS/설치/단순 owner 상실 반복·균형 counter의 반환 권위 승격·oldGap/Unknown 소급 해제0이다.

## v0.687 이력 — 보정 ARM offline 설치·공식 V4 import 수용

[설계·실제/LOCAL 구분](docs/design/corrected-arm-offline-v4-host-acceptance-v0687.md). 준비된750-payload V4 ARM capsule을 Spark의 새 불변 prefix에 공식 offline 설치하고 dependency31/CLI27/원래 pause archive·핵심 import33 SHA·V4 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID 정리·후속 부재 확인 후 원래 RO helper에서 같은 설치를 재검증했다. 기존 prefix19/source196 SHA·제품684 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap을 보존했다. 제품/설치자/시험 코드 변경0·관련8파일 **322 수집/322 실행/322 통과·신규0**·경고2·실패/오류/skip0·source1689 전후SHA 일치/전체0이다. observer/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V4의 원래 actual capture/pin/owner 상실을 fresh build/target/current 권한·hook/map/pin/FD 영향 대조 후 검증하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 원래 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 V4 설치/OS·불필요한 source 등록 반복과 oldGap/Unknown 소급 해제0이다.

## v0.686 이력 — V4 후보 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](docs/design/corrected-v4-candidate-pilot-acceptance-v0686.md). 고정 제품 sourcef42659a/image684을 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import33 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발686는 검토된684 literal/관련 시험만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인, 원래 서버 exit0/listener 종료·이미지/원문 보존이다. 관련14파일 **581 수집/581 실행/581 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1689 전후SHA 일치/기존1687 불변·전체0이다. 보정 ARM V4 capsule은 LOCAL 준비만 완료·host 설치/GPU0이다. Unknown180/예약/Credit·oldGap/RM USER-only release 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 준비된 V4 ARM capsule을 fresh 동일 범위 대조 후 새 불변 prefix에 공식 설치/import하고, 원래 V4 actual capture/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한684 공급/OS·자기 컴포넌트 실험 반복과 oldGap/Unknown 소급 해제0이다.

## v0.685 이력 — 콜백 보정 V4 offline 후보 준비

[구현·LOCAL/실제 구분](docs/design/corrected-v4-offline-candidate-inputs-v0685.md). 고정 source f42659a의 콜백 보정을 새 wheel7·image684/RO CPU·전체750-payload ARM native3/v6 capsule에 묶어 검증했다. import33/CLI27/의존31·source1689 SHA·도구161/upstream1409·기존350/657/675/680 이미지·원문을 보존했다. 이번은 문서만 변경·신규 pytest/전체0이며 같은 source의 v684 관련631 수집/실행/통과를 새 실행으로 합산하지 않는다. 실제 제품은680/마지막 ARM 설치v683·보정의 host 설치/재배포/observer/GPU/정산0이다. oldGap/Unknown180/예약/Credit·RM USER-only 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 보정 image684를 기존 release-only CAS 설치자에서 검토하고 같은 승인 범위의 fresh 권한/target 대조 후 공식 공급·import/CPU 기동·새 불변 ARM prefix 설치/import를 수용한다. 이어 실제 V4 선언/pin102/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA→같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/펌웨어·구 capsule 재설치/덮어쓰기·개인 overlay·과거 Gap 소급0이다.

## v0.684 이력 — V4 선언 거절·소유 callback 결함 보정

[설계·실제/LOCAL 구분](docs/design/v4-owned-generation-callback-fix-v0684.md). 실제 설치 V4 actor가 start 뒤 pin 선언에서 거절되어 원래 선언/known pin·GPU 작업은0이었다. 원래 exec terminal1과 자기 pin204이름 부재·원래 Pod/정책 UID 정리·mount/기존 prefix18/source196 보존을 확인했다. 생산 세대 pack에 없는 current를 TEST 대역만 제공한 결함을 native 계약으로 재현하고 OS/RW 소유 trace callback 대조로 수정했다. 제품은 아직 sourcecf9b2d3/image680이며 보정의 실제 재배포/102pin·owner 상실 수용은0이다. 관련16파일 **631 수집/631 실행/631 통과·신규6**·경고2·실패/오류/skip0·source1689 전후SHA 일치/기존1684 불변·전체0이다. 이전 중단/예비 결과는 합산하지 않는다. 제품680 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap/RM USER-only 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 보정 source를 고정해 공식 후보/전체 ARM capsule을 공급하고 같은 승인 범위에서 실제 V4 선언·pin/owner 상실을 다시 검증한다. 구 설치물 덮어쓰기/개인 overlay·과거 Gap 소급0이다. shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA→같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다.

## v0.683 이력 — ARM offline 설치·공식 V4 import 수용

[설계·실제/LOCAL 구분](docs/design/arm-offline-v4-host-acceptance-v0683.md). 준비된750-payload V4 ARM capsule을 Spark의 새 불변 prefix에 공식 offline 설치하고 dependency31/CLI27/원래 pause archive·핵심 import33 SHA·V4 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID 정리·후속 부재 확인 후 원래 RO helper에서 같은 설치를 재검증했다. 기존 prefix18/source196 SHA·제품680 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap을 보존했다. 제품/설치자/시험 코드 변경0·관련8파일 **322 수집/322 실행/322 통과·신규0**·경고2·실패/오류/skip0·source1689 전후SHA 일치/전체0이다. observer/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V4의 원래 actual capture/pin/owner 상실을 fresh build/target/current 권한·hook/map/pin/FD 영향 대조 후 검증하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 원래 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 V4 설치/OS·불필요한 source 등록 반복과 oldGap/Unknown 소급 해제0이다.

## v0.682 이력 — V4 후보 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](docs/design/v4-candidate-pilot-acceptance-v0682.md). 고정 제품 sourcecf9b2d3/image680을 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import33 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발682는 검토된680 literal/관련 시험만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인, 원래 서버 exit0/listener 종료·이미지/원문 보존이다. 관련14파일 **571 수집/571 실행/571 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1689 전후SHA 일치/기존1687 불변·전체0이다. ARM V4 capsule은 LOCAL 준비만 완료·host 설치/GPU0이다. Unknown180/예약/Credit·oldGap/RM USER-only release 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 준비된 V4 ARM capsule을 fresh 동일 범위 대조 후 새 불변 prefix에 공식 설치/import하고, 원래 V4 actual capture/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한680 공급/OS·자기 컴포넌트 실험 반복과 oldGap/Unknown 소급 해제0이다.

## v0.681 이력 — V4 offline 후보·ARM capsule LOCAL 준비

[구현·LOCAL/실제 경계](docs/design/v4-offline-candidate-inputs-v0681.md). 고정 source cf9b2d3의 wheel7·잠금 의존31·payload750/import33/CLI27을 새 offline AMD image680/비특권 RO CPU smoke로 검증했다. 같은 전체 payload750의 ARM native3·v6 capsule을 새 `/tmp` stage에서 검증했고 기존 도구161/upstream1409·base/657/675·prefix/원문을 보존했다. ARM 실행/host 설치/cluster·DB/observer/GPU/정산0·실제 제품675 마지막 수용v678이다. 이번 repo는 문서만 변경·신규 pytest/전체0이며 기존 동일 runtime source1689 SHA의 v680 관련1151 수집/실행/통과는 새 실행으로 합산하지 않는다. oldGap/Unknown180·Credit/예약·RM USER-only release 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 검토된680 release literal/현재 권한·같은 target를 기존 승인과 대조해 공식 공급/import·같은 설치 CPU 기동·새 불변 ARM prefix import를 수용하고, 원래 V4 실제 attach/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·복구/RPO·RTO/runbook/RC·고정 source 전수다. 로컬 포장 성공을 권위로 올리거나 완료한675/OS/빌드를 반복하지 않는다.

## v0.680 이력 — 원래 typed 자원 capture·signed S1·pin 복구

[구현·LOCAL/실제 경계](docs/design/original-resource-capture-recovery-v0680.md). 명시적 V4에만 page/contiguous/DMA/import graph를 grant 전 원래 capture·actor·signed S1·pin102/RO owner 상실 복구에 연결했다. live/RO 공통 decoder와 두 전체 이력 대조·현재 권한·원래 object/zero-miss를 유지한다. partial attach·Ready/부분 pin 응답 유실·동시 호출·private 이력 경쟁·재시작을 검증했으며 새 observer 재기동/과거 Gap 소급0이다. 기존 V1~V3/bytecode·중앙 usage/release/원장/Credit·RM USER-only release 거절은 보존한다. 관련28파일 **1151 수집/1151 실행/1151 통과·신규131**, 경고2·실패/오류/skip0·source1689 전후SHA 일치/기존1666 불변·전체0이다. 예비 오류/실패는 최종에 합산하지 않는다. 실제 observer/GPU/원격host/운영DB 접근·재배포0·cluster GET-only에서 원래 UID/boot·Spark Ready·제품runtime4 Ready/image675 확인이다. 제품 마지막 실제 수용v678·Unknown180/oldGap 변경0·첫 배포판 미완료다.

다음 **P1-O3/R2:** V4 import33의 새 공식 후보·ARM capsule과 원래 V4의 실제 supported-build attachment/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 end/fence/전체 host FD-VMA와 함께 적격화한다. 이어 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·복구/RPO·RTO/runbook/RC·고정 source 전수다. 부분 graph를 반환 권위로 올리거나 완료한 OS/capsule/source 등록을 반복하지 않는다.

## v0.679 이력 — typed page/DMA/import 세대 보존·전향적 graph

[구현·LOCAL/실제 경계](docs/design/typed-resource-generation-graph-v0679.md). system/contiguous page·DMA map·DMA-BUF import의 성공 publication/양성 free 복귀를 세대 CAS·보존 이력으로 묶었다. DMA backing은 map 진입 당시 종류/세대만 고정하고 복귀에 재검사해 늦은 주소 연결·재사용 혼동을 차단한다. 부분 setup 실패는 원래 FD를 정리하고, owner·scope·map·16hook 관측 실패는 sticky 거절하며 원래 owner의 명시적 close까지 FD를 보존한다. 재시작/재채택0이다. 기존56 bytecode·V1/V2/V3 S1·중앙 usage/release/원장/Credit·RM USER-only release 거절을 유지한다. 관련27파일 **1623 수집/1623 실행/1623 통과·신규265**, 경고2·실패/오류/skip0·source1679 전후SHA 일치/기존1675 불변·전체0이다. 예비 sandbox270 setup error는 최종에 합산하지 않는다. 실제 observer/GPU/원격host/cluster/운영DB 접근·재배포0·제품675 마지막 실제 수용v678·Unknown180/oldGap 변경0·첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 전향적 typed graph를 원래 grant 전 capture·actor·signed S1·pin/owner 상실 복구에 연결하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성과 원래 end/fence/전체 host FD-VMA를 검증한다. 이어 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수다. 부분 graph를 반환 권위로 올리거나 완료한 OS/capsule/source 등록을 반복하지 않는다.

## v0.678 이력 — 새boot/V3 source binding CAS·세대 회수 수용

[설계·실제/LOCAL 구분](docs/design/current-boot-v3-source-binding-v0678.md). 같은 Spark source ID4개/principal/device/project를 유지해 새boot·745-payload manifest binding을 기존 중앙 CAS2→3으로 갱신했다. 공식 material/v2 prepare→register/exact replay→빈 FIRST outbox를 사용하고, 정리 후 원래 RO helper에서 current4·중앙 session/raw/ACK0·직전 epoch 자격4개의401·원래168파일 SHA/새28파일을 확인했다. 기존 공개 CA 재사용·관리자 자격은 격리 Pod emptyDir에만 전달·원래 UID 정리/부재 확인이다. 제품675 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap 유지다. 관련7파일 **440 수집/440 실행/440 통과·신규4**·경고2·실패/오류/skip0·source1676 전후SHA 일치/기존1675 불변·전체0이다. 등록/빈 outbox는 GPU·fence/물리 반환·정산 권위가 아니다. RM USER-only release 거절은 유지하며 첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원 target의 shared/import/export/preexisting/pool/deferred/DMA 완전성을 원래 end/fence/완전 host FD-VMA와 묶어 적격 반환 producer를 통합·검증한다. RM 부분 목록·V3 import/등록/균형 counter를 반환 권위로 승격하지 않는다. 이어 같은 실제 사용자 GPU/S1/current/raw/archive/headACK→기존 중앙 비영 정산·지원 다중노드 학습·추론/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수다. 필요 없는 capsule/binding 반복과 oldGap/Unknown 소급 해제0이다.

## v0.677 이력 — ARM offline 설치·공식 V3 import 수용

[설계·실제/LOCAL 구분](docs/design/arm-offline-v3-host-acceptance-v0677.md). 준비된745-payload ARM capsule을 Spark의 새 불변 prefix에 공식 설치하고, dependency31/CLI27/원래 image·핵심 import28 SHA·V3 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID로 정리하고 원래 RO helper에서 같은 설치를 다시 열어 검증했다. 기존 prefix17/source168·제품675 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap 보존이다. 기록 파일 이름 충돌 뒤 설치 재실행 없이 완전 readback으로 결과를 확인했다. 개발677은 오래된 AST 동일성 시험을 보정하고 원래 검사 보존의 가산 검증1개를 추가했다. 관련7파일 **286 수집/286 실행/286 통과·신규1**, 경고2·실패/오류/skip0·source1676 전후SHA 일치/기존1675 불변·전체0이다. daemon 시작/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V3 profile을 fresh node/source binding·원래 실행 권한과 연결해 같은 실제 사용자 GPU/S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 완료한 capsule 재설치·자기 컴포넌트 반복·oldGap/Unknown 소급 해제0이다. 지원 다중노드 학습·추론/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수로 이어간다.

## v0.676 이력 — 후보675 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](docs/design/runtime-candidate-pilot-acceptance-v0676.md). 고정 제품 source8d66ad3/image675를 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고, 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import28 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발676은 설치자 allowlist/TEST만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인, 이미지/원문은 보존했다. 관련13파일 **525 수집/525 실행/525 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1676 전후SHA 일치/기존1674 불변·전체 회귀0이다. ARM native3/745-payload capsule은 LOCAL 준비만 완료·host 설치/GPU0이다. Unknown180/예약/Credit·oldGap 유지·첫 배포판 미완료다.

진단 glob 실수로 임시 artifact 전송 bearer의 Secret 원문이 도구 출력에 포함됐다. 원래 서버 exit0·listener 종료·원래 Secret UID 정리/부재를 확인했고 해당 bearer/서버 재사용0이다. 제품/OIDC/Rancher 자격과 별개이며 비밀 값은 문서·Git에 기록하지 않는다.

다음 **P1-O3/R2:** 준비된 ARM capsule을 새 불변 prefix로 설치/import 검증한 뒤 공식 V3 profile·같은 실제 사용자 GPU/S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 완료한675 공급·자기 컴포넌트 실험 반복/oldGap·Unknown 소급 해제0이다. 다중노드 학습·추론/진척·ETA/중지·drain→같은P2 사용자 여정/복구→P3 장애·복구/runbook/RC·고정 source 전체 회귀로 이어간다.

## v0.675 이력 — V3 설치 import closure·고정 후보 검증

[설계·LOCAL/설치 구분](docs/design/release-generation-import-closure-v0675.md). 기존 공식 설치 probe의 닫힌 import 목록에 V3의 지연 로딩 의존13개를 추가해 핵심28개를 실제 import·fresh 경로/원문 SHA·같은 wheel의 단일 regular member로 검증한다. 재귀 plugin/CLI main 탐색·GPU/host/DB port 호출·새 회계/권위는 없다. wheel7·새 venv의 import28/CLI27을 확인했지만 개발 dependency bridge이며 완전 offline 수용과 구분한다. 고정 source8d66ad3의 새 offline AMD 후보675를 network=none/pull=false로 빌드하고 비특권/RO/no-host-mount CPU smoke에서 payload745·import28·CLI27/의존31을 검증했다. config-ID는 registry digest가 아니며 기존 base/657 이미지·원문을 보존했다. 관련8파일 **271 수집/271 실행/271 통과·신규92**·경고2·실패/오류/skip0·collection/JUnit exact·source1676 전후SHA 일치/기존1674 불변·전체 회귀0이다. 실제 제품657·Unknown180/예약/Credit 유지(마지막 live 확인674)·첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 후보의 지원 ARM host import/공식 V3 실행 profile과 같은 설치 실제 사용자 GPU·원래 S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 제품657 재공급·컴포넌트 귀속 실험 반복·import 성공의 실행/반환 권위 승격·oldGap/Unknown 소급 해제0이다. 이어 다중노드 학습/추론·진척/ETA·중지/drain→같은 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수다.

## v0.674 이력 — 원래 세대 capture·pin·owner 상실 복구

[설계·실제/LOCAL 구분](docs/design/original-generation-capture-recovery-v0674.md). 보정된 OS/RW 세대 이력을 명시적 V3 capture·원래 actor·signed S1 Start/intent/known/Ready·pin50·읽기 전용 복구에 연결했다. V1/V2 wire·기존56 bytecode·중앙 usage/release/원장/Credit은 보존한다. 실제 original actor의 pidfd 종료 뒤 새 자기 RM3/UVM2·OS63/RW3 양성 생성/free·이전 세대26·오류/미종료0을 같은 pin에서 검증하고 명시적 planned stop으로 pin50/FD를 정리·원래 UID의 임시 Pod도 정리했다. 사용자 GPU·전체 target/물리 반환/fence·실제 사용자 S1/중앙 비영 정산 수용은 아니다. 관련43파일 **2646 수집/2646 실행/2646 통과·신규51**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1675 전후SHA 일치/기존1655 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** V3의 새 import closure를 포함한 후보 공급·실행 profile을 검증하고, 지원 target의 shared/import/export/preexisting/pool/deferred 전체 경계와 원래 S1/current/end/fence/완전 host FD-VMA를 연결해 실제 공식 사용자 GPU/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 제품657 재공급·단순 자기 귀속/owner 실험 반복·부분 ALL fallback·host-heap-zero 새 gate·oldGap/Unknown 소급 해제0이다. 이어 실제 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수다.

## v0.673 이력 — 양성 free·세대 CAS 보정 실제 자기 probe 완결

[설계·실제/LOCAL 구분](docs/design/rm-positive-free-correction-v0673.md). 공개 RW free 복귀를 원래 OS 관측에 반영하는 별도 명시적 보정 모드를 구현했다. 세대+상태 단일 word CAS와 write-once 신원/단조 stage 이력으로 key 삭제·과거 오류 지우기 없이 재사용/늦은 free 복귀를 구분한다. 최종 실제 정상175/SIGKILL174 생성·free 진입·free 복귀가 일치·오류/미종료0·이전 세대90/95 보존·두 전체 자기 probe terminal0/component 균형이다. GPU 계산·전체 target/물리 반환·S1·중앙 정산 수용은 아니다. 기존48 bytecode/과거 거절5·3/중앙 경로를 보존했다. 관련36파일 **2421 수집/2421 실행/2421 통과·신규122**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1670 전후SHA 일치/기존1663 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 보정된 세대/history를 기존 OriginalTargetDriverLifecycle·actor/pins·원래 S1 capture에 연결하고 지원 target의 shared/import/export/preexisting/pool/deferred 완전성과 owner 상실/경쟁/재시작을 검증한다. 단순 자기 귀속 실험 반복이나 component 균형의 물리 권위 승격0이다. 같은 원래 current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 진행하며 oldGap/Unknown 소급 해제0다.

이하 v0.672 이하는 이력이다.

## v0.672 이력 — 원래 publication 세대·RW 양성 파괴 연결

[설계·실제/LOCAL 구분](docs/design/rm-publication-generation-v0672.md). 원래 OS 성공 publication에만 private 단회 표식을 붙여 같은 RW 생성 frame/공개 반환/양성 free 복귀를 연결했다. 최종 실제 정상/SIGKILL 각각 실패 뒤 OS 행이 같은 원래 표식의 RW phase3과 연결1·RW 생성2/free2/오류0이다. 같은 module SHA의 기존 compiled free(kfree/vfree·os_free_mem call 없음) 근거와 대조했다. 단 실패 삽입과 뒤 조회의 원자성·전체 GPU 반환은 미입증이다. OS errors5/3와 terminal1 거절·원문을 보존했고 key 강제 삭제/정산 승격0·기존40 bytecode/중앙 경로 유지다. 관련35파일 **2299 수집/2299 실행/2299 통과·신규116**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1667 전후SHA 일치/기존1658 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 확인된 공개 typed free 경계를 원래 OS 수명 관측에 세대 안전하게 반영한다. lookup→delete를 CAS로 간주하지 않고 불변 실패 이력·재사용/겹침/누락/owner 상실/재시작·전체 target probe를 검증한다. 동일 귀속 진단 반복이 아니라 원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 진행한다. oldGap/Unknown 소급 해제0다.

이하 v0.671 이하는 이력이다.

## v0.671 이력 — 원래 OS 삽입 충돌·실패 위치 구분

[설계·실제/LOCAL 구분](docs/design/rm-os-error-provenance-v0671.md). 원래 OS guard의 실패 위치·공개 helper errno·자기 map phase를 분리했다. 실제 정상/SIGKILL은 object-insert -EEXIST1·실패 뒤 같은 key 조회 phase1(mask2)과 nested_create4/2로 오류5/3이 정확히 나뉜다. 전체 probe는 둘 다 terminal1 거절이며, 기존 key를 지우거나 양성 반환/정산으로 올리지 않았다. 원래 자원 종류·해제 경로·세대 동일성·실제 오류 인과 순서는 아직 미입증이다. 기본36 bytecode/중앙 경로를 보존했다. 관련34파일 **2183 수집/2183 실행/2183 통과·신규106**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1664 전후SHA 일치/기존1657 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 같은 충돌 key/원래 세대를 기존 typed 양성 파괴·고정 binary의 공개 free 경로에 연결한다. RW-lock/cache·물리 잔존·free-return gap으로 추정하거나 map 강제 삭제로 통과시키지 않는다. 세대 안전한 실패/경쟁/재시작·전체 target/원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 이어간다. oldGap/Unknown 소급 해제0다.

이하 v0.670 이하는 이력이다.

## v0.670 이력 — child import 양성·전체 OS guard 거절 보존

[설계·실제/LOCAL 구분](docs/design/linux-dmabuf-child-import-v0670.md). 원래 자기 child가 수신 FD를 새 자기 root로 import하고 FD를 먼저 닫는 경로를 구현했다. 실제 정상/SIGKILL 두 순차 실행의 원래 typed 관측은 import1·page1·DMA2 유지→같은 import release1/page free1/unmap2·exact backing link1을 보였으나, 전체 probe는 원래 OS 오류5/3·entry/return 불일치로 둘 다 terminal1 거절이다. 실패를 성공/반환 권위로 올리지 않고 원문·원래 guard·36 bytecode·중앙 경로를 보존했다. 관련33파일 **2077 수집/2077 실행/2077 통과·신규89**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1661 전후SHA 일치/기존1654 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 원래 OS 오류5/3와 create-entry/return 불일치의 공개 ABI·중첩/반환 실패/세대 출처를 규명한다. ABA/cache/누수로 추정하거나 guard를 우회하지 않는다. 전체 target preexisting/pool/deferred/peer·exporter/observer 상실/경쟁/재시작→같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수다. 완료한 단순 child/자기 import 반복·oldGap/Unknown 소급 해제0다.

이하 v0.669 이하는 이력이다.

## v0.669 이력 — 다른 자기 process의 DMA-BUF 참조·양성 해제

[설계·실제/LOCAL 구분](docs/design/linux-dmabuf-child-reference-v0669.md). 원래 자기 child 한 개에만 검증된 DMA-BUF FD를 전달하는 소유권·단회 전송·pidfd barrier를 구현했다. 실제 정상/강제 종료 두 순차 시험에서 부모 root2/일반FD/원본·복제exportFD 종료 뒤에도 child가 page1/DMA1을 유지했고, child 종료 뒤 같은 원래 page free1/unmap1·exact link1을 확인했다(오류/누락0·각60 trace FD/export2FD/child·socket·pidfd 정리). 종료만을 반환 증거로 쓰지 않는다. 원래 OS89/88/pending1·Incomplete/36 bytecode/중앙 경로 보존·전체 target/정산 권위 false다. 관련32파일 **1988 수집/1988 실행/1988 통과·신규100**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1659 전후SHA 일치/기존1655 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 외부 process importer·원래 exporter 상실과 target preexisting/pool/deferred 참조 완전성·원래 observer owner 상실/경쟁/재시작을 검증한다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 단순 child FD-holder 반복·oldGap/Unknown 소급 해제0다.

이하 v0.668 이하는 이력이다.

[v0.668](docs/design/linux-dmabuf-import-release-v0668.md): 같은 GPU의 다른 자기 root로 FD import를 구현하고 같은 opaque import 객체의 양성 release를 관측했다. 두 실제 순서에서 importer-first 해제 뒤에도 exporter가 page1/DMA1을 유지했고, importer-last는 exporter FD2 종료 뒤 page1/DMA2를 유지하다 마지막 import 해제 뒤 모두 반환됐다(오류/누락0·각75 trace FD/export2FD 정리). 초기 실제 관측의 인자 슬롯 오류는 거절·원문 보존 후 공개6번째 인자로 수정했고, 최종 두 실행의 module SHA는 최종 소스와 일치한다. 외부 peer/전체 target 반환·정산 권위 false·원래 OS Incomplete/32 bytecode/중앙 경로 보존이다. 관련31파일 **1888 수집/1888 실행/1888 통과·신규165**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1657 전후SHA 일치/기존1650 불변·전체0다. 제품657/Ready4/Unknown180·Credit/예약 보존·실제 user GPU/전체 반환·정산/P2/P3/RC·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 외부 peer·preexisting/pool/deferred 참조와 원래 target graph 완전성·owner 상실/경쟁/재시작을 검증한다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 exporter/importer 순서 시험 반복·oldGap/Unknown 소급 해제0다.

이하 v0.667 이하는 이력이다.

[v0.667](docs/design/linux-dmabuf-export-lifetime-v0667.md): 연속·비연속 두 순차 자기 메모리에서 실제 Linux DMA-BUF FD와 복제본의 exporter/size/inode 일치·root2/일반 FD/원본 export FD 종료 뒤 page1/DMA1 유지·마지막 복제 FD 뒤 같은 free1/unmap1을 확인했다(오류/누락0·각 trace60FD/export2FD 정리). raw GPU ioctl217/2608 ABI와 기존 FD 소유권·정리를 공유하며, 모호한 출력의 채택/재시도·불완전 setup의 clean report를 거절한다. 실제 module SHA는 최종 소스와 일치한다. importer/peer/전체 target 반환·정산 권위는 false·원래 OS Incomplete/32 bytecode/중앙 경로 보존이다. 관련29파일 **1723 수집/1723 실행/1723 통과·신규87**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1653 전후SHA 일치/기존1648 불변·전체0다. 제품657/Ready4/Unknown180·Credit/예약 보존·실제 user GPU/전체 반환·정산/P2/P3/RC·첫 배포판은 미완료다.

다음 **P1-O3/R2:** 실제 importer/peer·preexisting/pool/deferred 책임과 원래 target graph 완전성·owner 상실/경쟁/재시작을 검증해 적격 반환 출처를 닫는다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 RM/DMA-BUF exporter 실험 반복·oldGap/Unknown 소급 해제0다.

이하 v0.666 이하는 이력이다.

[v0.666](docs/design/rm-export-reference-lifetime-v0666.md): 연속·비연속 두 순차 자기 메모리에서 root2·일반 FD 종료 뒤에도 export FD/복제본이 page1/DMA1을 유지했고, 마지막 복제본 close 뒤 같은 page free1/unmap1을 확인했다(오류/누락0·각 trace60FD/export2FD 정리). Linux DMA-BUF/전체 target 반환·정산 권위는 false다. 실제 overlay 뒤 최종 소스는 마지막 관측 오류 거절 한 줄만 추가했고 해당 오류 주입은 LOCAL로 검증했다. 원래 OS Incomplete·32 bytecode·중앙 경로를 보존한다. 관련28파일 **1636 수집/1636 실행/1636 통과·신규98**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1651 전후SHA 일치/기존1647 불변·전체0다. 제품657/Ready4/Unknown180·Credit/예약 보존·실제 user GPU/전체 반환·정산/P2/P3/RC·첫 배포판은 미완료다.

다음 **P1-O3/R2:** 실제 Linux DMA-BUF/exporter-peer·preexisting/pool/deferred 책임과 원래 target graph 완전성·owner 상실/경쟁/재시작을 확인해 적격 반환 출처를 닫는다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 RM export 실험을 반복하거나 oldGap/Unknown을 소급 해제하지 않는다.

이하 v0.665 이하는 이력이다.

[v0.665](docs/design/rm-page-DMA-lifecycle-v0665.md): noncontiguous/contiguous 두 자기 실험 각각 page1↔DMA1 exact link·마지막 shared root 뒤 page free1/unmap1·누락/오류0·각60FD 정리를 확인했다. imported exporter/전체 target 반환 권위 false·원래 OS Incomplete/28SHA/중앙 경로 유지다. 관련27파일 **1538 수집/1538 실행/1538 통과·신규191**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1649 전후SHA 일치/기존1641 불변·전체0다. 제품657/Ready4/Unknown180·Credit/예약 보존·실제 user GPU/전체 반환·정산/P2/P3/RC·첫 배포판은 미완료다.

다음: imported/exported/preexisting/pool/deferred·같은 S1/current/end/fence/FD-VMA→실제 user GPU/기존 중앙 비영 정산·다중노드·P2/P3/RC다.

이하 v0.664 이하는 이력이다.

[v0.664](docs/design/rm-shared-system-pages-v0664.md): 실제 shared page 객체1은 source root 뒤에도 유지되고 마지막 shared root 뒤 양성 free1로 확인됐다. 정상 hook 누락/오류0·일시45FD 정리·원래 OS Incomplete/24 bytecode/중앙 경로 보존이다. 관련25파일 **1347 수집/1347 실행/1347 통과·신규100**·경고3종(8 shard 총17회)·실패/오류/skip0·collection/JUnit exact·source1646 전후SHA 일치/기존1641 불변·전체0다. 제품657/Ready4/Unknown180·Credit/예약 유지·실제 user GPU/전체 반환·정산/P2/P3/RC·첫 배포판은 미완료다.

다음: 지원 target resource graph의 shared/import/export/deferred/DMA 완전성·원래 S1/current/end/fence/FD-VMA→같은 실제 user GPU/기존 중앙 비영 정산·다중노드·P2/P3/RC다.

이하 v0.663 이하는 이력이다.

[v0.663](docs/design/rm-rwlock-positive-destruction-v0663.md): 관측상 pending2였던 같은 RW-lock2개의 실제 파괴를 확인했고 고정 바이너리의 inline free 경계 차이를 검증했다. 원래 OS 원문·기본20 bytecode·중앙 회계 보존·관련904 수집/실행/통과/new79·전체0다. 제품657/Ready4/Unknown180·Credit/예약 유지·전체 GPU 반환/정산·첫 배포판은 미완료다. 다음은 반복 lock 진단이 아니라 같은 실제 user GPU/필수 target 반환 증거/기존 중앙 비영 정산·다중노드·P2/P3/RC다.

이하 v0.662 이하는 이력이다.

[v0.662](docs/design/rm-lock-call-provenance-v0662.md): 잔여40 bytes×2의 실제 `portSyncRwLockCreate→serverAllocClient` 생성 경로를 확인했다. 주소 비출력·기본16 bytecode 보존·관련825 수집/실행/통과/new80·전체0다. typed 파괴/전체 GPU 반환/정산은 미완료·제품657/Ready4/Unknown180·Credit/예약 보존이다. 다음 P1-O3/R2는 같은 block의 public lock 생성/파괴 양성 대조와 inline/누락/경쟁/재시작→같은 user GPU/기존 비영 정산/다중노드·P2/P3/RC다. 첫 배포판 미완료다.

이하 v0.661 이하는 이력이다.

[v0.661](docs/design/rm-os-request-sizes-v0661.md): 잔여 OS block2개를 공개 요청 크기40 bytes×2로 좁혔다. 주소 비출력·기본12 bytecode SHA 보존·관련745 수집/실행/통과/new82·전체0이다. 크기만으로 자원 귀속/물리 반환을 승인하지 않으며 제품657/Ready4/Unknown180·Credit/예약 보존·첫 배포판 미완료다. 다음 P1-O3/R2는 공개 호출 경계/source/build의 실제 귀속·완전성→같은 user GPU/기존 중앙 비영 정산/다중노드·P2/P3/RC다.

이하 v0.660 이하는 이력이다.

[v0.660](docs/design/rm-shared-owner-exit-v0660.md): 같은 원래 부모 관측에서 자기 프로세스 종료 전후 OS block130/128/pending2가 유지됐다. 종료만으로 반환 처리하지 않았고 관련 **663 수집/실행/통과·신규60**·기존1636 소스 불변·전체 회귀0이다. 제품source7b63306/image657·Ready4·Unknown180/예약/Credit 보존·첫 배포판 미완료다. 다음 P1-O3/R2는 잔여 자원 귀속/완전성→같은 실제 user GPU·기존 중앙 비영 정산/다중노드→같은P2/P3/RC다.

이하 v0.659 이하는 이력이다.

[v0.659](docs/design/rm-shared-lifetime-boundary-v0659.md): 기존 root624/UVM 기본 bytecode8개를 보존하고 명시적 RM OS-block 관측·자기 공유 sysmem probe를 구현했다. 정상 자기 FD 등록과 root/FD의 단회 정리를 시험했다. 실제 자기 root1/1 종료 뒤에도 마지막 FD close 후 OS block69/68·pending1이 남아 **Incomplete로 거절**했다(오류/누락0·자기 정리 완료). 잔여1의 GPU/보조 metadata 구분은 미입증이며 새 제품 반환 gate가 아니다. 최종 관련10파일 **686 수집/686 실행/686 통과·신규125**·경고2·실패/오류/skip0·collection/JUnit exact·source1636 전후SHA 일치/기존1630 SHA 불변·전체 회귀0이다. 후속 제품4 Ready/사용자 TLS·Unknown180/예약/Credit 차단 보존·제품source7b63306/image657 유지·실제 user GPU/물리 반환/비영 정산/RC·첫 배포판은 미완료다.

다음 필수 **P1-O3/R2:** 잔여 OS block의 정체와 target shared/export/deferred/DMA 완전성을 검증해 적격 반환 출처를 정한다. 보조 cache로 추정해 제외하거나 all-host-heap-zero를 새 release 조건으로 삼지 않는다. 같은 원래 user grant 전 capture/GPU/S1/raw/archive/headACK/current·독립 end/fence/host FD-VMA→기존 중앙 비영 정산→실제 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수로 이어간다. oldGap/Unknown 소급 해제·ALL 부분 목록 fallback·완료한657 공급 반복0이다.

이하 v0.658 이하는 이력이다.

[v0.658](docs/design/runtime-candidate-pilot-acceptance-v0658.md): 제품 source7b63306/image657을 재빌드 없이 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고, 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import15 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발658은 설치자 allowlist/TEST만 변경한다. 임시 import4/smoke1은 원래 UID 정리 완료·이미지/원문 보존이다. 관련12파일 **423 수집/423 실행/423 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1632 전후SHA 일치/기존1630 SHA 불변·전체 회귀0이다. non-release Secret/PVC/DB UID·SQL001..062/lock/원본/동결·Unknown180/oldGap 유지·새 GPU/물리 반환/비영 정산/ARM 설치/P2 전체/RC 수용은 아니다. 첫 배포판 미완료다.

다음 필수 **P1-O3/R2:** 지원580의 적격 shared/export/deferred/DMA 전체 반환 출처·원래 end/fence/완전 host FD-VMA와 기존 ALL 호환 경계를 닫고, 같은 user grant 전 capture/GPU/S1/raw/archive/headACK/current→기존 중앙 비영 정산을 실제 수용한다. 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수로 이어간다. 완료한657 공급을 반복하거나 ACK/pin/Pod 종료로 과거 Gap·Unknown을 승격·해제하지 않는다.

이하 v0.657 이하는 이력이다.

[v0.657](docs/design/release-runtime-import-closure-v0657.md): 공식 fresh venv/image 설치 검증에서 실행·관측·복구 핵심 module15개를 실제 import하고 정확한 fresh 경로/원문 SHA를 같은 wheel의 단일 regular member와 대조하도록 구현했다. 누락/의존 오류·외부 shadow·변조/중복/symlink/크기 초과를 거절하며 기존 payload/lock/CLI 검사는 유지한다. 관련7파일 **179 수집/179 실행/179 통과·신규15**·경고2·실패/오류/skip0·collection/JUnit exact·source1632 전후SHA 일치/기존1627 SHA 불변·전체 회귀0이다. source7b63306에서 외부 다운로드 없는 wheel7·새 venv(개발 dependency bridge 명시)·offline AMD 후보657을 만들고 network=none/비특권/RO/no-host-mount에서 payload724·핵심 import15·CLI27/pip check를 수용했다. base/기존 archive 보존·클러스터 import/rollout/GPU/운영DB/35DB 접촉0이다. 실제 ARM·사용자 GPU·반환/정산·P2 동일 설치·RC 수용은 아니다. 제품 마지막 수용 b401f05/image616·SQL/lock/원본/동결/Unknown180/oldGap 유지·첫 배포판 미완료다.

다음 필수 **P1-O3/R2:** 지원580 대상의 shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA의 적격 반환 출처와 기존 ALL 호환 경계를 닫는다. 공식 같은 user grant 전 capture/S1·GPU/raw/archive/headACK/current→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 P2 공식 여정/복구→P3 runbook/RC·고정 source 전수다. 새 offline 후보나 import 성공을 GPU 권위로 승격하거나 oldGap/Unknown을 소급 해제하지 않는다. 이 후보의 target 공급/ARM 설치와 실제 수용은 별도 현재성·영향 검증이 필요하다.

이하 v0.656 이하는 이력이다.

[v0.656](docs/design/target-driver-before-reserve-v0656.md): 공식 native 준비에서 opt-in target 관측의 읽기 전용 kernel/module 호환 검사를 기존 bootstrap ready·중앙 예약 앞으로 연결했다. 기존 exact context/compiled/loaded 검사와 packet SHA를 재사용하며, 뒤의 NVML ALL 및 원래 capture/Ready/grant 검사는 유지한다. 실제 기존 RO Spark helper에서 v1/v2 module SHA/build-id/srcversion·UVM 버전 일치를 확인했다. GPU FD/BPF/Pod/mount/RBAC/OS/제품/DB 효과0이며 실제 capture·ALL·user GPU/S1/반환/정산 수용은 아니다. 관련9파일 **277 수집/277 실행/277 통과·신규22**·경고2·실패/오류/skip0·collection/JUnit exact·source1631 전후SHA 일치/기존1625 SHA 불변·전체 회귀0이다. 예비94pass·초기 import 실패는 최종과 분리·원문 보존했다. 제품 b401f05/image616·35DB/SQL/lock/원본/동결/Unknown180/oldGap 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원580의 대상 shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA의 적격 반환 출처와 기존 ALL 호환 경계를 닫는다. 공식 같은 user grant 전 capture/S1·GPU/raw/archive/headACK/current→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 P2 공식 여정/복구→P3 runbook/RC·고정 source 전체 회귀다. 호환 metadata·pin·계획 정리·부분 목록을 반환 권위로 승격하거나 oldGap/Unknown을 소급 해제하지 않는다.

이하 v0.655 이하는 이력이다.

[v0.655](docs/design/original-pin-planned-retirement-v0655.md): 원래 signed S1의 명시적 관측 종료와 현재 delete/Owned를 요구하는 Known pin 정리 profile을 구현했다(LOCAL). 기존 writer lock/read-only 원문과 no-replace rename을 재사용해 inode 대조·부분/철회/경쟁 보존·기본 read 동작을 유지한다. ACTUAL component는 원래 pin26개 보존→원래 pidfd로 FD owner 종료 확인→그 뒤 새 자기 RM3/빈UVM2 생성·종료의 원래 map counter 3/3/3/3·2/2/2/2, 오류0을 독립 검증했다. Known26 정리·자기 FD close·임시 Pod 원래 UID 정리 후 RO helper에서 original/quarantine52 이름 부재·기존 mount 보존을 확인했다. 실제 user S1/중앙 delete·GPU 계산·deferred/전체 반환·정산 수용은 아니다. 관련6파일 **187 수집/187 실행/187 통과·신규23**·경고 shard별2(총6회/2종)·실패/오류/skip0·collection/JUnit exact·source1629 전후SHA 일치/기존1625 SHA 불변·전체 회귀0이다. 제품 b401f05/image616·35DB/SQL/lock/원본/동결/Unknown180/oldGap 보존·첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 실제 kernel 객체 수명을 공식 user grant 전 capture/S1·동일 GPU 실행·raw/archive/headACK/current에 연결한다. 기존 ALL/first-driver gate와 shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA의 적격 반환→기존 중앙 비영 정산을 수용한다. 이어 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 runbook/RC·고정 source 전체 회귀다. pin 존재/계획된 정리나 새 source로 과거 Gap·Unknown을 승격/해제하지 않는다.

이하 v0.654 이하는 이력이다.

[v0.654](docs/design/boot-scoped-link-mount-v0654.md): 새 boot에서 과거 전용 bpffs가 소실되고 원래 ext4 경로만 남은 것을 확인했다. 기존 stdlib 설치기에 boot UUID로 고정한 opt-in v3 출력만 추가해 과거 출력·같은 boot의 부분/Unknown 이름을 보존했다. 같은 승인 hostPID/Unconfined/CHROOT·PTRACE·ADMIN/RO host root/RW platform-parent 조합으로 Spark 새 전용 mount1/private child를 실제 설치·새 process check·원래 UID의 임시 Pod/ConfigMap 정리·기존 RO helper readback까지 수용했다. 설치 receiver/check exit0·mount6363/private4965892·과거 경로 불변이며 임시 wrapper 실패는 원문 보존·CREATE/mount 재전송0으로 분리했다. 관련6파일 **181 수집/181 실행/181 통과·신규23**·경고2/실패·오류·skip0·collection/JUnit exact·source1627 전후SHA 일치/기존1624 SHA 불변·전체0이다. 실제 BPF pin/owner 상실 연속성/GPU 반환·정산은 아직 아니다. 제품 b401f05/image616·35DB/SQL/lock/원본/동결/Unknown180/oldGap 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 원래 새 boot receipt를 기존 pin port/builder에 공급하고 알려진 객체·명시적 관측 종료의 정리와 실제 pin→FD owner 상실→**그 뒤 새 RM/빈 UVM 생성·종료** 양성 대조를 검증한다. 같은 boot mount 재설치·옛 receipt 채택·pin 존재/누락0만으로 연속성 승격0이다. 이어 실제 user GPU/기존 중앙 비영 정산·다중노드→같은 설치 P2 공식 여정/복구→P3 runbook/RC·고정 source 전수다.

이하 v0.653 이하는 이력이다.

[v0.653](docs/design/original-capture-read-recovery-v0653.md): 원래 signed bootstrap/S1·독점 writer.lock·read-only DB를 재사용해 보존 receipt를 읽는 공식 Python/CLI를 구현했다(LOCAL). 자격 읽기 전 managed GPU/worker/origin/ref·완전 Pins/Ready를 검사하고 매 kernel I/O 전후 원래 신원과 현재 중앙 Owned 권한을 재검사한다. 키·binary·bundle 재구성/새 observer·source·fact·회계기·pin 삭제0·출력의 연속성/반환/정산/실행 권위 false다. 관련6파일 **212 수집/212 실행/212 통과·신규31**, 경고2·실패/오류/skip0·collection/JUnit exact·source1626 전후SHA 일치/기존1623 SHA 불변·전체0이다. 새 /tmp PG만·35DB/SQL/lock/원본/동결/oldGap/Unknown180 보존이다. ACTUAL은 SSH/cluster RO 사전조회뿐이며 Spark 새boot/7.0-1019/580.178/RKE2 active·Node3 Ready·기존 bpffs를 확인했다. host/RBAC/mount/OS/배포/운영 DB 변경0·제품 b401f05/image616 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 private 목적지/helper/권한·쓰기 영향을 기존 승인과 대조한 뒤 원래 객체 pin·owner 상실 **후 새 RM/빈 UVM 생성·종료**로 수명/연속성을 검증한다. 적격 terminal의 알려진 pin 정리·전향적 독립 복구 fact와 같은 실제 user GPU/기존 중앙 비영 정산→다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수는 남는다.

이하 v0.652 이하는 이력이다.

[v0.652](docs/design/target-trace-durable-ready-v0652.md): 기존 공식 runtime의 관측 profile+원래 root pin 목적지를 재사용해 Start(pins필수)→PinIntent→완전 Pins→Ready(hash)→기존 attempt/claim/grant/Open을 연결했다(LOCAL). 순수 object 계약을 공유하고 caller의 원래 lock/현재 권한 검사를 fixed actor 작업의 rendezvous로 수행·actor에 callback/journal/권한 잠금을 보내지 않는다. 권한 검사 밖 취소도 caller finally의 명시적 신호로 같은 worker 정리를 기다린다. 부분 pin/append 응답 유실·철회·취소는 같은 원래 이력/Unknown을 보존·재pin/재채택/새 actor·grant 거절이다. 기존 기록 생략 shape·원장/Credit/ALL/end/fence 경계를 유지한다. source1624·관련11파일 **331 수집/331 실행/331 통과·신규41**·경고2/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/기존1614 SHA 불변·전체0다. 실제 pin/owner 상실 연속성·물리 반환/정산 수용은 아니다. 실행 클러스터/노드·실제 GPU/운영 DB 접근·배포0이다. 다음 **P1-O3/R2:** 원래 read-only bootstrap/S1 lock·현재 권한으로 보존 receipt 소비/owner 상실 복구와 알려진 적격 terminal 정리를 구현·시험한다. fresh 대상/bpffs/승인 영향 대조 후 실제 pin·원래 FD owner 상실 수명을 검증한다. 동일 실제 user GPU/S1/raw/archive/headACK/current·shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수는 남는다. 제품 b401f05/image616·35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v651 이하는 이력이다.

[v0.651](docs/design/original-trace-pin-custody-v0651.md): 기존 private bpffs pin IO를 재사용해 원래 RM/UVM map/program/link22개(v1)/26개(deferred v2)의 닫힌 보존·복구 포트를 구현했다. exact boot/namespace/inode/object·누락0·현재 권한을 I/O 전후 검사하고 map은 readonly로 열어 count만 읽는다. 부분/응답 유실 재시도·재채택/주소 출력/새 observer·source·key·회계기0다. 공식 startup/actor/S1 intent·완전 receipt→Ready/grant 통합과 실제 pin/owner 상실 연속성·GPU 반환/정산은 아직 아니다. LOCAL source1621·관련8파일 **424 수집/424 실행/424 통과·신규69**·경고2/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/기존1618 SHA 불변·전체0이다. 기존 production1개 보정+production/test2개 추가·실제 pin/cluster/DB/GPU 효과0·별도 SSH 환경 RO 확인만 수행했다. 다음 **P1-O3/R2:** 원래 S1의 grant 전 pin intent→완전 receipt→Ready와 원래 전용 actor·읽기 전용 복구 소비/알려진 적격 종료 정리를 연결·시험한다. fresh 대상/bpffs/권한·영향 대조 후 실제 pin/owner 상실 수명을 검증한다. 원래 Gap·ALL/end/fence/완전 host FD-VMA를 유지하고 동일 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수로 진행한다. 제품 b401f05/image616·35DB/Unknown180 보존·첫 배포판 미완료·v650 이하는 이력이다.

[v0.650](docs/design/target-cross-process-observation-v0650.md): 기존 승인 helper의 같은10hook/36FD에서 observer/actor와 다른 CPU19 자식 PID가 자기 RM3/빈UVM2를 생성·종료했고, 살아 있을 때 생성3/2·종료0→종료 후3/2 일치·오류/누락0·FD36 정리/child exit0를 확인했다. create의 perf TID 배치를 사용자 BPF selector로 오인한 초기 판단은 kernel 소스/actual로 정정·제품 코드/권한 변경0이다. 실제 user GPU 계산/원래 pilot S1·전체 shared/deferred/DMA 반환/중앙 정산·owner 상실 수용은 아니다. LOCAL source1619·관련5파일 **309 수집/309 실행/309 통과·신규24**·경고2/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/기존1617 SHA 불변·전체0이다. TEST interpreter1개 확장+새 시험1개이며 실제/합성을 합산하지 않는다. 후속 Rancher Ready4·원래DB Ready·Longhorn6에 WS1/Spark RW각1/degraded 유지·배포/DB/Unknown 변경0이다. 다음 **P1-O3/R2:** 생성 hook 배치의 추측 수정 대신 원래 kernel capture 수명의 내구화·fact commit 전 owner 상실의 적격 독립 반환/복구다. 기존 S1/current·원래 Gap·ALL/end/fence/전체 host FD-VMA를 보존한다. 같은 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current·target shared/export/deferred/DMA→기존 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수는 남는다. 35DB/Unknown180 보존·첫 배포판 미완료·v649 이하는 이력이다.

[v0.649](docs/design/runtime-release-raw-recovery-v0649.md): 원래 owner 상실 뒤 이미 signed S1에 commit된 deadline/fence/physical fact만 같은 release outbox로 복구한다. 기존 allocation recovery의 read-only bootstrap/S1·writer lock을 공유하고, 자격 읽기 전 원래 source.json·FIRST initializer SHA·등록/session/목적지를 검사한다. 기존 현재 등록·lookup-before-retry·ACK/quarantine과 모든 remote I/O 전후 원래 신원 검사를 재사용한다. 새 fact/time/source/key/owner·물리 권위·회계기0이며 fact 전 owner 상실/Gap의 적격 복구는 미완료다. LOCAL source1618·관련11파일 **429 수집/429 실행/429 통과·신규36**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1615 SHA 불변이다. 새 /tmp PG/API·CLI·경쟁/재시작을 검증했으며 GPU/kernel/end 긍정은 TEST·실제 cluster/host/GPU/제품 배포·실제 DB 접속/새 실제 수용0·전체 프로젝트 수집/실행0이다. 다음 **P1-O3/R2:** fact commit 전 owner 상실의 적격 독립 반환/복구, target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA와 같은 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current 수용이다. 기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 offline/TLS/분리 역할/API·CLI·worker/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v648 이하는 이력이다.

[v0.648](docs/design/target-driver-durable-capture-v0648.md): 기존 member signed S1에 Start(관측 FD 이전)/Ready(원래 probe 준비 이후)를 기록하고 profile·creator/GPUMap/device/cgroup·prefix·zero-miss descriptor를 고정했다. 기존 allocator의 claim/attempt·native grant·Open 전에 같은 살아 있는 capture/현재 probe coverage·전후 현재성을 재검사한다. 첫 raw 전 두 메모리 slot 상실도 signed Start로 검출해 재생성·새 grant·Close·physical 승격을 거절한다. Start/Ready는 연속성/반환 권위가 아니며 whole-owner 적격 복구는 미완료다. 기존 Open/Close 원문 복구·과거 replay shape·v647 종료 순서/ALL/end/fence·중앙 usage/release/원장/Credit을 유지한다. S1 kind2개 확장 외 서버 API/SQL/중앙 release wire·새 key/회계기0다. LOCAL source1616·관련21파일 **666 수집/실행/통과·신규40**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1609 SHA 불변·전체0다. 실제 cluster/host/GPU/제품 배포·실제 DB 접속/새 실제 수용0이다. 다음 **P1-O3/R2:** whole-owner 상실 뒤 원래 Gap을 보존한 적격 독립 반환/복구, target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA와 같은 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current 수용이다. 기존 중앙 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v647 이하는 이력이다.

[v0.647](docs/design/target-driver-prospective-close-v0647.md): 기존 producer가 원래 live/명시적 retired end를 재검사하며 완료 nonterminal을 먼저 보존한다. 미완료면 Open·원래 시각·claim·같은 actor/outbox를 유지하고 Close를 기록하지 않는다. 완료 뒤 현재 권한/slot을 재검사해 새 불변 Close→같은 counter의 terminal을 기록한다. 기존 Close/응답 유실은 원문·시각 그대로 복구한다. physical interlock은 완료 raw의 Close 이전/terminal의 이후 순서를 요구하며 early planned end·늦은 완료를 반환 권위로 승격하지 않는다. 기존 ALL/end/fence·중앙 usage/release·원장/Credit/SQL/wire는 유지한다. LOCAL source1615·관련15파일 **473 수집/실행/통과·신규25**(새 파일24+기존 parameter1)·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1609 SHA 불변·전체0다. 실제 cluster/host/GPU/제품 배포·실제 DB 접속/새 실제 수용0이다. 다음 **P1-O3/R2:** grant 이전 durable capture 시작/연속성·전체 owner 상실 복구, target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA 적격 독립 반환이다. 같은 실제 user GPU/S1/raw/archive/headACK/current→기존 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v646 이하는 이력이다.

[v0.646](docs/design/target-driver-post-end-v0646.md): 기존 issuer의 signed Close/원래 end 검사를 먼저 처리하고 미완료 RM/UVM/deferred 관측은 같은 actor에 유지한다. 기존 live-end 또는 명시적 retired-end로 종료 후 현재성을 검사하며 path 부재 fallback/재채택0다. controller lock은 원래 metadata→journal로 맞추고 fork는 lock 전에 거절한다. 기존 physical 경로는 관측의 pending/failed/논리 end만 있음/slot 유실 및 signed 이력과 두 slot 동시 유실을 거절한다. 동일 완료 raw가 Close 이전에 있어야 하며 늦은 완료를 이전 반환시각으로 소급하지 않는다. 이는 deny-only 검사이며 ALL/end/fence·중앙 회계 조건을 대체하지 않는다. LOCAL source1614·관련13파일 **407 수집/실행/통과·신규29**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1608 SHA 불변·전체0다. 실제 cluster/GPU/DB 접속·제품 배포0·과거 actual 재합산0다. 다음 **P1-O3/R2:** 완료 관측과 원래 불변 allocation end 시각의 전향적 연결·grant 이전 durable capture 시작/연속성·전체 owner 상실 복구와 target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA 적격 독립 반환이다. 관측 raw 첫 commit 전 전체 metadata 유실까지 해결했다고 주장하지 않는다. 같은 실제 user GPU/S1/raw/archive/headACK/current→기존 비영 정산/다중노드·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v645 이하는 이력이다.

[v0.645](docs/design/target-uvm-deferred-lifecycle-v0645.md): 명시적 closed v2로 UVM create/destroy/deferred 수명을 기존 원래 actor·signed S1/startup에 연결했다(LOCAL). durable terminal 뒤 과거 멱등 값의 재관측도 조회 전에 거절한다. 기본 v1/필드 생략·원래 권한/lock·claim·중앙 회계는 유지한다. actual helper RM3/UVM2·retired2·deferred0·10hook 누락0·metadata pool2/조회16/36FD 정리다. 실제 deferred 분기/사용자 GPU/원래 pilot S1/전체 shared·export·DMA 반환/중앙 정산 수용은 아니다. 최종 source1613·관련21파일 **1022 수집/실행/통과·net 신규99**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치·이전1600 SHA 불변·전체0다. 다음 **P1-O3/R2:** 지원 target shared/export/deferred/DMA 완전성·원래 end/fence/완전 host FD-VMA의 적격 독립 반환과 동일 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current 수용이다. 기존580 ALL/first-driver gate를 생략하지 않는다. 이어 기존 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 첫 배포판 미완료·35DB/Unknown180/oldGap 보존·v644 이하는 이력이다.

[v0.644](docs/design/target-driver-official-startup-v0644.md): 공식 startup의 grant 전 관측과 기존 S1/control을 연결하고 관측 FD를 원래 전용 스레드에 유지한다(LOCAL). actual helper RM3/UVM2·누락0·pool2/조회16/30FD 정리는 성공·최종 관련1330 수집/실행/통과·신규33·경고3·전체0다. 실제 user GPU/전체 반환/원래 pilot S1·정산 수용은 아니다. 다음 같은 실제 user/GPU/S1·적격 독립 반환→기존 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수다. 첫 배포판 미완료·아래 v643 이하는 이력이다.

[v0.643](docs/design/target-driver-lifecycle-s1-v0643.md): 원래 target cgroup·creator/GPUMap·grant 전 head에 다중 RM/UVM 관측을 기존 signed S1로 연결했다(LOCAL). 실제 helper 자기 RM3/UVM2·다른 CPU/thread·오류/여덟 hook 누락0·30FD 정리와 관련1014 수집/실행/통과/new142·source1608/기존1599 SHA 불변을 확인했다. 전체 회귀0·실제 user GPU/전체 반환/원래 pilot S1·정산 수용은 아니다. 다음 공식 startup 공급·동일 실제 user 수명·적격 독립 반환→기존 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수다. 첫 배포판 미완료·아래 v642 이하는 이력이다.

[v0.642](docs/design/rm-root-class-lifecycle-v0642.md): exact build에서 자기 RM root의 유일 allocation→동일 block free를 실제 연결·생성1/1/해제1/1·오류/누락0·FD 정리와 UVM actual 회귀를 확인했다. 관련9파일640 수집/실행/통과/new88·source1603/기존1600 SHA 불변·전체0다. 전체 사용자 GPU/물리 반환/원래 S1·중앙 정산 수용은 아니다. 다음 원래 실행 전체 RM/UVM target/지연 정리·기존 S1/kernel/FD-VMA 결합→실제P1/기존 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수다. 첫 배포판 미완료·아래 v641 이하는 이력이다.

[v0.641](docs/design/uvm-object-lifecycle-v0641.md): 정확한 새 UVM 객체의 생성→다른 CPU/thread 파괴를 실제 연결했고 네 hook kernel/BPF missed0·자기 FD 정리를 확인했다. 빈 VA 시험으로 RM 전체 반환/사용자 GPU/정산 수용은 아니다. 단일 global event/link·누락 검사·start/FD 경쟁 보정·관련552 수집/실행/통과/new78·source1601/기존1599 SHA 불변·전체0다. 다음 original owner/target·기존 S1 연결과 RM 전체 자원/지연 정리 증거→실제 P1/기존 비영 정산·다중 노드→같은 P2/P3/RC·전수다. 첫 배포판 미완료·아래 v640 이하는 이력이다.

[v0.640](docs/design/rm-cleanup-probe-policy-v0640.md): 제한된 callback 진단/실패 정리·notrace 사전검사를 구현했다. 실제 kernel control 진입·복귀 각1/own FD 정리는 성공했지만 NVIDIA core는 현재 notrace 보호로 거절되며 GPU/반환/정산 수용은 아니다. 관련474 수집·실행·통과/new85·source1599/기존1597 SHA 불변·전체0다. 다음은 보호 우회 없이 지원 OS allocator/worker·UVM과 원래 target의 지연 정리 연결→P1 GPU/기존 비영 정산·다중 노드→같은 P2/P3/RC·전수다. 첫 배포판 미완료·아래 v639 이하는 이력이다.

[v0.639](docs/design/original-rm-observation-v0639.md): 원래 owner/current에 묶인 RM 관측을 기존 S1에 내구 기록하고 동시 조회/idle 경합을 보정했다(LOCAL). 실제 Device 인수의 거절·지원 Subdevice의 client7/비영3 조회를 구분했고, RM을 물리 반환·공식 실행·ALL/v1로 승격하지 않는다. 관련355 수집/실행/통과/new61·source1597·전체0·새 /tmp PG만 사용했다. 다음은 대상 allocation의 vendor 지연 정리/기존 kernel 증거에 기반한 적격 독립 반환→실제 GPU/기존 비영 정산→같은P2/P3/RC·전수다. 첫 배포판 미완료·아래 v638 이하는 이력이다.

[v0.638](docs/design/spark-rm-client-probe-v0638.md): Spark580용 별도 RM 진단 profile을 구현·실제 GB10에서 사용자 client7개/비영 memory row3개·세션 정리를 확인했다. 내부/kernel client 제외·전역 무활동/반환/ALL 권위 아님·기존 중앙 회계/Unknown 유지다. 관련140 수집/실행/통과/new40·source1593/기존1591 불변·전체0·새 /tmp PG만 사용했다. 다음은 기존 retained-original/독립 source 경로 통합·새boot 전향적 신원/실제 GPU·기존 비영 정산→같은P2/P3/RC·전수다. 첫 배포판 미완료·아래 v637 이하는 이력이다.

[v0.637](docs/design/spark-scheduling-storage-recovery-v0637.md): 승인된 Spark 유지보수에서 current/단회 UID·RV·boot CAS로 원래 스케줄링 상태를 복구했다. Longhorn volume6 모두 WS1/Spark RW각1로 복구·후속 유지·목표3/실제2의 degraded 표시는 남는다. taint/timeAdded·false 생략·경쟁/응답 유실/재시작 계약을 재사용 코드로 추가·관련93 수집/실행/통과/new32·source1591/기존1589 불변·전체0이다. 다음580 ALL 관측/독립 recovery 구현·시험→실제P1 GPU/기존 정산→같은P2/P3/RC·전수·첫 배포판 미완료·아래 v636 이하는 이력이다.

[v0.636](docs/design/spark-new-boot-acceptance-v0636.md): 실제 새boot/kernel7.0-1019/driver580.178·firmware3 목표버전/Success·Rancher4/DB/양 nodeReady를 확인했다. 다만 Longhorn6은 WS1 RW각1만 연결·Spark cordon/instance-manager Unschedulable·새boot ALL3 오류2가 남는다. 다음 저장소 복제복구/현재성·GPU 위험격리와580 관측/독립 recovery 계약·시험→실제P1/기존 정산→같은P2/P3/RC·전수다. agent 이번 RO·새pytest/전수0·첫 배포판 미완료·아래 v635 이하는 이력이다.

[v0.635](docs/design/spark-firmware-target-review-v0635.md): metadata 최신 안내와 firmware 최신을 구분·이전 && 조회 생략을 정정했다. 실제 별도 GET에서 NVIDIA EC/SoC/USB-C PD 업데이트3개를 확인했다. 다음 승인된 사용자 `sudo fwupdmgr upgrade`→정상 완료 후 reboot→새boot/실제GPU/기존 정산 검증이다. firmware 설치/새boot 결과 미입력·새pytest/전체0·첫 배포판 미완료·아래 v634 이하는 이력이다.

[v0.634](docs/design/spark-os-install-acceptance-v0634.md): Spark OS7.6/driver580.178/kernel7.0-1019 설치 ii·dpkg/의존 점검 정상·RKE2 active를 실제 확인했다. 실행 kernel6.11/기존 boot로 아직 재부팅 전이다. Rancher4/DB Ready·Spark cordon·Longhorn6 degraded/양 노드 RW각1 유지다. 다음 firmware metadata 조회→필요한 공식 적용/별도 reboot→새boot current/ABI/ALL/runtime·독립 recovery→실제P1 GPU/기존 비영 정산/다중노드→같은P2/P3/RC·전수다. 새pytest/전수0·Unknown/35DB 보존·첫 배포판 미완료·아래 v633 이하는 이력이다.

[v0.633](docs/design/spark-factory-repack-acceptance-v0633.md): 실제 root repack2의 원래9파일/전체 control/dir/header를 검증해 usr-merge 경고의 모듈 누락0을 확인했다. 최초 host temp RO 거절은 공개 deb2의 개발host/tmp 검사로 해결·RO/자격 우회0다. 캐시793 SHA·WS1 TLS2/Rancher4/DB UID/volume6·RW12 재확인 후 승인 유지보수의 단회 UID/RV CAS로 **Spark만 cordon**했다. 다음 사용자 SSH/tmux의 GUI stop→실제 OS 설치 결과는 미입력·아직 OS/GUI/firmware/reboot/GPU0·pytest/전수0다. 이후 새boot/current/독립recovery→실제P1/기존 정산→같은P2/P3/RC·전수·첫 배포판 미완료다. 아래 v632 이하는 이력이다.

[v0.632](docs/design/spark-package-cache-acceptance-v0632.md): 실제 download-only 종료·현재 후보/캐시793개 전체 Size/SHA256/3,578,330,246 bytes를 확인했다. 잠금은 작업 종료로 해소·실제 OS/driver/GPU 변경0·pytest/전수0다. 다음은 승인된 root 터미널에서 공식 소형 dpkg-repack 도구1개와 현재 factory +1000 모듈2개의 원복용 deb 보관·검증이며 결과 미입력이다. 이어 원문key/현재관리·degraded storage·공식 설치/새boot 실제 API·ALL·독립recovery→실제P1/기존 정산→같은P2/P3/RC·전수·첫 배포판 미완료다. 아래 v631 이하는 이력이다.

다운로드 후속: [원래 download-only 작업이 pts/1에서 실행 중](docs/evidence/spark-download-cache-lock-v0631-2026-10-15.json)이다. 같은 PID3582285의 cache lock 때문에 추가 명령들이 거절됐다. **다시 실행하지 말고 처음 다운로드를 시작한 터미널의 완료 출력을 확인한다.** lock 삭제/kill/autoremove는 하지 않는다. 다운로드 전체 완료/설치/재부팅 수용은 아직 아니다.

[v0.631](docs/design/spark-workbench-key-acceptance-v0631.md): 사용자 sudo의 실제 공개 키 복구/strict update 성공·agent의 새 키/원래 백업 SHA/같은 boot 확인이다. 새 모의745/48/2/6·Rancher Ready4/WS1 관리 UID·Longhorn degraded6 유지다. 다음 한 줄 `sudo apt-get --download-only dist-upgrade`는 파일 준비만·결과 미입력이며 실제 설치/재부팅은 아니다. 실제 원복/원문key/현재관리·storage→공식 유지보수/새boot API·ALL·독립recovery→실제P1/기존 비영 정산→같은P2/P3/RC·전수·첫 배포판 미완료다. source1589/과거100/private29/기존dump SHA 보존·새pytest/전체0·OS/GPU/회계 변경0이다. 아래 v630 이하는 이력이다.

[v0.630](docs/design/spark-workbench-key-recovery-v0630.md): 실제 Workbench 만료 공개 키·같은 Spark boot/NTP를 확인하고 공식 동일 전체 지문의 키로 InRelease 서명을 검증했다. 단일 키 백업/교체·strict apt update 블록 제공·실제 결과 대기다. 최신 모의745갱신/48신규/2제거/6보류·OS7.6/580.178/kernel7.0-1019로 구 cached 계획을 대체한다. source1589/과거99/private51/기존dump SHA 보존·새pytest/전수0·실제 OS/GPU0다. 다음 인증 복구→실제원복/원문key/현재관리·스토리지→공식 유지보수/새boot 실제 검증→P1 GPU/기존 정산→같은P2/P3/RC·전수·첫 배포판 미완료다. 아래 v629 이하 내용은 이력이다.

[v0.629](docs/design/spark-official-update-compatibility-v0629.md): 실제580 library/kernel·ARM ABI 일치·부분모드성공/ALL 오류와 exact SDK를 확인했다. Spark 공식 안내도580.159이므로 generic610 강제 교체 대신 공식 Dashboard/CLI 경로를 따른다. 최신 apt 목록/모의계획은 사용자root 실행 요청·실제 설치/GUI/firmware/reboot/GPU0·source1589/새pytest0/전체0·제품/Rancher4/Unknown180 보존이다. 다음 최신계획·실제원복/원문key/관리·스토리지 → 공식 유지보수/새boot 실제API/ALL·독립recovery → P1 GPU/기존 비영 정산 → 같은P2/P3/RC·전수·첫 배포판 미완료다.

[v0.628](docs/design/native-closure-prepared-journal-v0628.md): S1 준비 후 frontend 미시작을 무효과로 표시하던 terminal 응답을 보정했다. 기존 runtime 시도/false authority·원문/재시작 거절 유지·관련159 수집/실행/통과/new5·전체0다. 실제 제품616/Ready4/Unknown180 유지·보정 native 미공급·OS/GPU/회계 변경0다. Spark sudo는 여전히 password required이며 실제 root 경로 → 검토 maintenance/ALL/native/독립 recovery → P1 GPU/기존 비영 정산 → 같은 P2/P3/RC·전수가 남는다. 첫 배포판 미완료다.

[v0.627](docs/design/pilot-maintenance-database-restore-v0627.md): 승인된 실제 pilot DB readonly 백업·새 `/tmp` PG 격리 복원 완료다. schema062/기존 회계 대조/후보 재검증·Unknown180 유지·PG 정리·관련17 수집/실행/통과다. 제품/Rancher4/DB/PVC/Secret·source1589/보호자료 보존·이번 전체0이다. 실제 사용량0·운영 ACL/역할/RPO/RTO/GPU/첫 배포판은 미완료다. 다음 원문/key 보존·root 실행/실제 원복 → 검토된 same-node maintenance/P1 → 같은 P2/P3/RC·전수다.

[v0.626](docs/design/spark-target-package-cohort-v0626.md): 610/6.17 새headers/common 포함actual solver·signed public index·설치후보27/596MB의 전체SHA/deb를 검증했다. private개발host 준비만·source1589/새pytest0·nodecopy/OS/build/boot/GPU/회계0·제품/Rancher4/Unknown180 유지다. currentDB 민감반출/격리restore exact승인 여전히대기·접속/dump/우회0·next 승인/백업/root원복→실제cohort maintenance/P1→same P2/P3/RC·전수·첫배포판 미완료다.

[v0.625](docs/design/spark-signed-rollback-preparation-v0625.md): 원래driver14와 추가kernel/header/common6의 Ubuntu 서명/hash chain을 확인했다. factory모듈2 원본9file/metadata backup·local bytes/mode replay9·기존복구17 수집/실행/통과·freshPG 정리·source불변이다. 제품/Rancher4/Unknown180 유지·GUI/OS/reboot/GPU0다. currentDB 민감반출/newlocal 목적지는 자동검토 실행전 거절·specific 승인 대기·DB접속/dump/restore/우회0이며 독립작업은 진행했다. 다음 민감backup·root원복/coherentmaintenance→same-node P1→same P2/P3/RC·전수·첫배포판 미완료다.

[v0.624](docs/design/spark-maintenance-management-acceptance-v0624.md): 승인된 Spark 유지보수에 착수했다. Rancher 동일UID/RV/CAS replicas3→4·추가WS1 Ready/endpoint·TLS2/2/exact backend2/2·기존제품/Unknown180/DB/PVC 보존을 실제 확인했다. SSH/current boot 및 사용자의 부팅 실패 현장 대응을 연결·원래580 archive SHA/deb 검증/Longhorn degraded6의 원복·백업 준비 진행이다. source불변/새pytest0·GUI/driver/kernel/reboot/GPU0·다음 승인된 유지보수완결→same-node 실제 P1→same P2/P3/RC·전수다. 같은 승인 재질의/새GPU 필수화0·첫배포판 미완료다.

[v0.623](docs/design/spark-maintenance-recovery-plan-v0623.md): 유지보수 전 관리/원복을 실제 조사했다. Rancher3는 Spark에 집중·WS2 cordon·원복 deb cache0이므로 archive/boot 경로와 WS1 실제 Rancher Ready/TLS가 먼저다. 문서 증분·sourceunchanged·새pytest0·OS/rollout/restart0·승인 응답 대기다. 다음은 이 유지보수 수용→same-node 실제 P1/독립 복구·GPU/기존 정산→P2/P3/RC·전수다.

[v0.622](docs/design/same-node-driver-readability-v0622.md): 실제 두 노드에서 TITAN610 ALL 조회 성공·GB10/580 거절과 Xorg/gnome-shell GPU 사용을 확인했다. 발행 전 ABI probe를 연결·147개 수집/실행/통과/new21·actual component AMD 성공/ARM 거절·제품/Unknown 보존이다. 다음은 Spark의 GUI·driver610/kernel6.17 교체·재시작/롤백과 Rancher3 영향 범위 확정→same-node 실제 P1 GPU/반환/기존 정산→P2/P3/RC·전수다. 실제 OS 변경/첫 배포판 완료0이며 H200·새 클러스터는 필수가 아니다.

[v0.621](docs/design/original-failure-central-stop-v0621.md): 원래 실행 확인 실패 후에도 known group의 공식 중앙 stop을 현재 권한/CAS로 수행하도록 연결했다. 관련181개 수집·실행·통과/신규18·응답 유실 no-resend·Issued Unknown 보존·이번 actual 변경0이다. 다음은 같은 두 GPU 노드의 실제 prospective gate/독립 복구→실제 GPU·반환·기존 정산→same P2/P3/RC·전수다. 독립 host guardian과 첫 배포판은 아직 미완료다.

[v0.620](docs/design/first-bootstrap-durable-journal-v0620.md): 중앙 발행 전 attempt 디렉터리·기존 S1 내구 준비 누락을 보정하고 새 original checkpoint/fresh poll을 연결했다. 관련274개 수집·실행·통과/신규38·과거 Unknown 보존·이번 actual 변경0이다. 다음은 같은 TITAN RTX/GB10의 owner-loss guardian/내구 복구와 실제 GPU·반환·기존 정산→그 동일 설치 P2/P3/RC·전수다. 첫 배포판은 미완료이며 새 클러스터는 필수가 아니다.

[v0.619](docs/design/first-admission-recovery-hardening-v0619.md): 기존 TITAN RTX/GB10 두 노드 재사용으로 복구를 재개했다. 원래 holder의1h DeadlineExceeded·journal 미생성 경로를 확인·각 admission effect 전 original current를 보정했다. 관련176/new11 통과·oldUnknown180 유지다. 다음은 same-node guardian/내구 early-failure와 실제 forward gate이며, 다른 클러스터를 필수로 요구하거나 과거 반환/첫 배포판 완료로 표시하지 않는다.

[v0.618](docs/design/terminal-unknown-recovery-applicability-v0618.md): 실제 current Unknown180·native terminal2·원래 S1 journal 부재로 지원 복구 입력이 없음을 확인했다. 기존 거절 시험10 통과·새 구현/권위/환불0이다. 원래 signed 자료 또는 공유 위험 격리 근거를 갖춘 독립 검증 환경 변경 검토가 재개 조건이며 첫 배포판은 미완료다.

[v0.617](docs/design/health-candidate-pilot-acceptance-v0617.md): 같은 설치에 source b401f05/image616의 실제 TLS/import/content/CPU·CAS/Ready4·사용자 API 보정을 수용했다. 관련304/new10 통과·이번 전수/DB0이다. 원래 native2는 terminal137·Unknown180/예약은 유지·GPU/독립 반환/비영 정산·첫 배포판 미완료다. 다음은 해당 Unknown의 적격 독립 복구 경로이며 마친 공급/RBAC를 반복하지 않는다.

후속 v0.616 offline 후보는 code commit `b401f05`의 payload709/CLI27/basic install·동일 health CPU 회귀를 통과했다. 실패615와 base/archive를 보존·클러스터 공급/rollout0이며 actual recovery/GPU/정산과 첫 배포판은 아직 미완료다.

[v0.616](docs/design/unknown-source-audit-snapshot-v0616.md)은 source8 current/원문0·이번 native journal2 부재를 실제 RO 감사해 기존 committed-Close copy 복구 입력이 없음을 확인했다. Unknown180/예약·same live original2는 보존한다. offline 후보의 추가 CPU에서 snapshot alias를 발견·deepcopy로 보정했고 구 recovery172/새 policy136을 각각 통과했다(합산0). 전체17,469은 수집만·target 공급/rollout과 실제 recovery/GPU/정산·첫 배포판은 미완료다.

[v0.615](docs/design/actual-lws-health-policy-v0615.md)은 실제 예약/route/start→LWS 발행·Pod2/Volcano 스케줄까지 진행했으나 health stop 후 ExecutionUnknown/hold180·예약 active가 남았다. 원래 프로세스2/CPU·NP와 Unknown은 보존·검증 GPU/NRI/정산0이다. health의 normal quota RV/status 분리와 safe error-code 감사는 LOCAL 관련181 통과·image586 미배포다. 전체17,466은 수집만/전수 실행0·첫 배포판 미완료다. 다음은 같은 live 원본과 이 실행의 실제 독립 recovery 증거 확인이며 API 부재/metadata/fixture나 새 project로 Unknown을 우회하지 않는다.

[v0.614](docs/design/actual-original-namespace-selection-v0614.md)은 공식 direct parent/native frame2를 실제 유지했으나 새 scope의 LWS webhook namespace 표지 누락으로 예약 전에 중단됐다. 원본 정상 close/terminal0/독립 read/CPU UID4 정리 뒤 같은 namespace 표지1개를 CAS로 보정하고 실제 사전 검사·같은 Draft/예산 유지를 확인했다. 관련196 수집/실행/통과·전체17,451 수집만/전수 실행0·actual user LWS/NRI/GPU/정산과 첫 배포판은 미완료다. 다음은 보정된 같은 namespace/Draft/보존 route 정책에서 실제 한 fresh original 통합 실행이다.

[v0.613](docs/design/original-installer-transport-v0613.md)은 원래 holder/current 권한 검사→직접 binary Popen/공식 startup/same-parent 연결과 실패 no-retry/원본 보존을 구현했다. 실제 승인 RBAC10은 원래 UID/spec로 유지·재설치0이고 holder Pod2/NP2 server dry-run4을 통과했다. 관련196 수집/실행/통과·전체17,428 수집만/전수 실행0·실제 새 native/GPU/정산0이다. 최신 착수점은 이 직접 전송과 factory·실패 원복을 한 실제 실행에 연결하는 것이며 첫 배포판은 미완료다.

개발 최신 상태는 [status](docs/design/status.md)와 [남은 필수 티켓](docs/handoff/sol-development/04-remaining-work.md)을 우선한다. [v0.599](docs/design/runtime-current-original-custody-v0599.md)는 같은 설치의 실제 원본 FD 수명2·native 신원/SSAR44/GET10·예약 전 template/route-plan·조기 activation 거절·정상 close/namespace원복/자격삭제/UID정리를 수용했다. 현재 closed·다음은 한 fresh 원본 수명을 실제 reserve/member/NRI/whole/GPU/기존 정산까지 유지하는 통합 실행이다. 이번 pytest0·source1553 불변/직전315pass·17,087 collect-only 보존·제품 image586/ARM588·goal active·첫 배포판 미완료다. 아래 과거의 다음 작업을 다시 착수점으로 사용하지 않는다.

## v0.578 이력 — 실제 authority 입력 가능성·예산 preflight

[구현·실제 재현](docs/design/user-serving-authority-feasibility-v0578.md)/[검증](docs/evidence/user-serving-authority-feasibility-v0578-2026-10-12.json). 기준 `ce7b7b6` / schema062. 공식 첫 admission 도구가 기존 **비변경·비구속 :preflight**를 예약/placement/네트워크 전에 읽어 deployment/revision/owner·quota/Credit/권위 false를 대조한다. 알려진 tenant Unknown이면 reserve intent 없이 중단하고, positive preview 뒤 Unknown 경쟁은 기존 원자 reserve가 재심사한다. 새 endpoint/회계/SQL·권한/host/GPU 효과0이다.

현재 실제 imagev0.576/source18d88f7·host570/source13·4/같은 Ready4·Secret/API·DB/node/helper를 유지했다. 공식 관측/계량 GET·native DB TLS READ ONLY와 원래 source8 directory/pin/public 등록·SQLite mode=ro에서 **등록2+6/원문·ACK0**을 확인했다. runtime link/계량 source/report/후보/settlement/usage/ledger0·Unknown hold180·기존 tenant CreditExposureUncertain409다. 원래575 frame2는 activation/frontend 미시도·정상 close였으며 재채택0이다. 이 자료를 NeverAllocated/GPU 반환으로 승격하거나 새 source로 과거를 소급하지 않는다.

실제 source8의 binding은 노드 안4개 동일/노드 사이2개 상이하다. 기존 relay pure source-set gate의 **AuthoritySourceScopeMismatch**를 이 public metadata와 명시적 TEST reader로 재현했다. global binding 가정이 prospective 멀티노드 relay/중앙 후보·bridge도 막는다. 이 재현은 actual 원문/권위 수용이 아니다.

최종 관련5파일 **132 수집/실행/통과**(신규11·동일 source/collection-JUnit exact·fail/error/skip0·경고2), 전체581파일 **16,717 수집만/전수 실행0**이다. 예비61의60/TEST placement 누락1·보정 경쟁1·진단 table/row adapter 오류는 보존하고 합산0이다. 새 /tmp PG 종료·기존 source1,536 중script/TEST2만 변경·native70/SQL·lock63/원본11/frozen45/서명 이력·직전46증거/private8,208 보존·35DB 접촉0이다.

**다음 개발·시험:** P1-O3 node-specific authority binding을 닫힌 versioned relay receipt/headACK/재시작→중앙 rank별 runtime/allocation/release candidate→기존 settlement bridge로 일관 연결한다. within-node 신원/boot/device/binding·source/key 독립성·현재성/CAS·원자 회계/감사를 유지하고 legacy raw/receipt는 보존한다. 없는 과거 원문을 이 수정으로 생성하지 않는다. prospective 실제 권위/NRI/계량 publisher/full lifetime→GPU·적격 반환/비영 정산·다중 노드→same-install P2→P3/RC/최종 전수다. 필요 시 이미 승인된 기존 pilot 보존/독립 신규 설치 수용의 대상·민감 목적지·host 변경분을 대조한다. 새project/Credit 우회·같은 승인 재질의·선택 확대0·**첫 배포판과 실제 GPU/반환/정산 미완료**다.

## v0.577 이력 — 같은 설치의 실제 cleanup UID 복구·offline 반영

[실제 범위·계약](docs/design/user-serving-cleanup-pilot-acceptance-v0577.md)/[검증](docs/evidence/user-serving-cleanup-pilot-acceptance-v0577-2026-10-12.json). 기준 `18d88f7` / schema062. 고정 제품source18d88f7의 **imagev0.576**·wheel7/payload708·의존성31/CLI27을 network-none 검사→승인된 TLS 전송/원래 import journal·ref/content→CPU smoke→같은 설치4Deployment/Secret image·release-only CAS/Ready4로 수용했다. closed rollout의 검토된 v0.576만 추가하고 비-release bytes·원래 Deployment/Secret/PVC/DB Pod·node/helper를 보존했다. API/worker Pod는 정상 교체됐다. DB migrate/새 RBAC·host/source/epoch·회계기0이다.

기존 실제 Unknown 하나에서 공식 owner stop→현재 비관리자403→공식 gpuctl recover-object/current twoGET/CAS를 수용했다. 원래 command/lease1·LWS UID의 **cleanup-only** receipt/revision5·동일 key replay를 보존했다. 기존 worker 첫 Delete Unknown→같은 Delete command의 정상 journal 조정→Done/epoch3·group ApiAbsent·배포ExecutionUnknown6이다. 정리 뒤 replay/비관리자403과 native DB TLS READ ONLY에서 UID event1/감사1/Delete1, 원래 CreateUnknown1/Cancelled1·reservation/hold 각각 Unknown1/Released3·authority/usage/ledger0을 확인했다. LWS404/Pod0를 GPU 반환/fence/정산으로 쓰지 않고 admission policy/원문·키·이력을 보존한다. 최초 read-only /tmp CLI 준비 실패는 POST0이며 같은 private tmpfs 자격leaf를 정상 정리했다. 실제 관리자 철회는 미실행/로컬 증거와 구분한다.

최종 관련10파일 **320 수집/실행/통과**(신규4·동일 source·수집/JUnit316 literal ID exact+합성 certificate4 계약 ID 대응·fail/error/skip0·경고2), 전체581파일 **16,706 수집만/전수 실행0**이다. 예비316·초기 closed 입력 거절·조기 import/receipt/DB Done 기대 거절은 보존하며 합산0이다. 직전379와 중복29도 더하지 않는다. 새 /tmp PG 종료·source1,536 중script/TEST2만 변경·native70/SQL·lock63/원본11/frozen45/서명 이력·직전45증거/private7,807 보존·기존35DB 접촉0이다.

**다음 개발·시험:** P1-O3 이 실제 attempt의 독립 allocation/fence/raw/headACK·재전송/current·적격 반환과 기존 중앙 Unknown resolution/비영 정산이다. APIAbsent/cleanup UID를 반환 권위로 대체하거나 새 project/Draft로 우회하지 않는다. 현재 권위 충족 뒤 actual checked/fresh/whole/GPU·다중 노드→같은 설치 P2 사용자/자격/복구→P3 운영/RC/최종 전수다. 같은 승인 재질의·선택 UI/지원 확대0·**첫 배포판과 실제 GPU/반환/정산 미완료**다.

## v0.576 이력 — 취소 Unknown의 공식 cleanup 객체 UID 복구

[계약·현재성 경계](docs/design/user-serving-cleanup-object-recovery-v0576.md)/[검증](docs/evidence/user-serving-cleanup-object-recovery-v0576-2026-10-12.json). 기준 `056f2ee` / schema062. 공식 API/Client/CLI recover-object는 현재 관리자·revision/key·원래 Unknown Create/lease·취소된 실행을 재심사하고, 고정 catalog/원래 manifest의 두 GET과 네트워크 뒤 CAS로 **cleanup용 UID만** 기존 bind_uid/stop_group/Delete journal에 연결한다. Create Unknown/예약·Credit와 불변 이력을 유지한다. Running Unknown 재기동·caller 선택 URL/UID·새 권위/회계기/SQL migration·timeout 환불0이다. 만료 launch/owner submit 조건과 원래 UID 정리를 분리하되 현재 관리자·transport 권한을 replay까지 재검사한다.

최종 관련12파일 **379 수집/실행/통과**(신규29·JUnit601.460초·동일 source/collection-JUnit exact·fail/error/skip0·경고2), 전체581파일 **16,702 수집만/전수 실행0**이다. 초기20의18/TEST2 실패·예비26의25/TEST import1 실패·오류 파일명 exit4/실행0·source drift 관련379 통과는 보존하며 최종 합산0이다. 자체 새 /tmp PG 종료·직전44증거/private7,662·source1,536/native70/SQL·lock63/원본11/frozen45/서명 이력을 보존했다. 고정 source의 wheel7/payload708·새 venv 제품module7/CLI27 bridge 검증은 완전 wheelhouse/실제 pilot 수용이 아니다. 정적·설계/OpenAPI/CRI/diff7 검사를 통과했다.

실제 pilot은 이번 GET/API/events/native DB TLS READ ONLY만 수행했다. 기존 ExecutionUnknown4/group Unknown/LWS UID null·Create Unknown1/Cancelled1·reservation/hold 각 Unknown1/Released3·authority/usage/ledger0·제품4/Secret/API·DB Pod/node/helper를 확인했다. 실제 제품 image523·host570/source13·4를 유지했고 새 recovery는 **미설치/actual 실행0**이다. API404·객체 UID/삭제·fixture를 GPU 반환/fence/정산으로 쓰지 않는다.

**다음 개발·시험:** 고정 source의 같은 설치 offline API/worker 보정 공급→이 실제 Unknown의 공식 recover-object·원래 UID 조건부 Delete/관측·replay/권한 철회 거절과 Unknown 회계 보존→독립 allocation/fence/raw/headACK/재전송/current·적격 반환/기존 비영 정산이다. 현재 권위 충족 뒤 actual member/checked/fresh/whole/GPU·다중 노드→같은 설치 P2 사용자/자격/복구→P3 운영/RC/최종 전수다. 새 Draft/project/source 우회·같은 승인 재질의/선택 확대0·**첫 배포판과 실제 GPU/반환/정산 미완료**다.

## v0.575 이력 — 실제 LWS Create·CPU 수량 대응과 Unknown 보존

[구현·실제 영향](docs/design/user-serving-actual-create-cpu-projection-v0575.md)/[검증](docs/evidence/user-serving-actual-create-cpu-projection-v0575-2026-10-12.json). 기준 `a9bd3e5` / schema062. 같은 사용자·프로젝트·Ready scope3에 새 공식 Draft/배포별 placement1을 구성하고 dependency-check를 수용했다. 양 노드 fresh original FD/manager/primary·native TLS SSR/SSAR22·GET5·current를 예약 전에 유지하고 실제 reserve→prepare→정책 UID/RV/spec CAS→route→사용자 start까지 수용했다. worker Create Unknown1·중앙 ExecutionUnknown4/group Unknown/LWS UID null이다. current GET의 실제 LWS UID와 양 노드 scheduled Pending Pod2를 확인했지만 actual member bind/checked/fresh/whole/SELF/GPU0이다.

실제 원래 manifest와 LWS는 CPU requests/limits 네 필드의 `1000m` 대 `1`만 달랐다. 기존 정확한 수량 파서·128자리 Decimal로 명시적인 CPU 필드만 비교하고 다른 값/metadata/UID/hash/명령/security·리스트 계약은 유지한다. generic projection·원래 manifest/hash·중앙 회계 변경0이다. Create/graph reader가 같은 비교를 재사용한다. 최초 CREATE status/예외 상세는 미보존이므로 당시 예외를 단정하지 않는다. 현재 실제 객체는 보정 비교에서 일치하지만 새 서버 보정은 **미설치**(제품 image523/host570/payload706/source13·4 유지)다. 실제 DTO의 ranks/runtime nodes→관측 Pod UID/독립 boot selector 연결 및 fresh 할당 전 실패의 같은 원래 frame 명시적 restore 시험도 보강했다.

최종 관련18파일 **663 수집/실행/통과**(신규76·JUnit 1175.872초·동일 source/collection-JUnit exact·fail/error/skip0·경고2), 전체580파일 **16,673 수집만/전수 실행0**이다. 예비 소스·source drift396/659 통과·sandbox 부분117 통과/PG setup 오류2는 보존하며 최종 합산0이다. 자체 /tmp PG 종료·직전43증거/private7212·기존source1531 중8파일 외 불변·신규TEST2의 현재source1533/native70/SQL·lock63/원본11/frozen45/서명 이력과 설치570 원문을 보존했다.

원래 frame2 정상 close/FD 종료/namespace 복원/자격 leaf 제거/exit0·독립 old kubelet/defaults/drop-in 부재/root pin·empty를 확인했다. 이번 CPU holder2/CPU policy2만 원래 UID/RV/spec로 정리하고 **Unknown 사용자 LWS/Pod2·admission policy·원문/키/route plan/root를 보존**했다. native DB TLS READ ONLY 최종은 Create Unknown1/Cancelled1·reservation Unknown1/Released3·hold Unknown1/Released3·authority/usage/ledger0이다. 임의 SQL/timeout Unknown 해제·새 프로젝트 우회0이며 현재 객체/CPU 대응은 반환/fence/정산 권위가 아니다.

**다음 개발·시험:** P1-O3 이 실제 Unknown의 원래 command/lease/manifest/current 권한·CAS를 재심사하는 **공식 cleanup용 LWS UID receipt 복구**와 응답 유실/경쟁/재시작 시험이다. Unknown 회계·불변 이력을 유지하고 private driver/SQL bind나 새 Draft 반복으로 우회하지 않는다. 같은 설치 offline 보정 공급→원래 UID 중지/정리·독립 allocation/fence/raw/headACK/재전송/current·적격 반환/기존 비영 정산→현재 권위 충족 뒤 actual member/checked/fresh/whole/GPU·다중 노드→같은 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수다. 같은 승인 재질의/선택 확대0·**첫 배포판과 실제 GPU/반환/정산 미완료**다.

## v0.574 이력 — 실제 첫 admission과 LWS namespace 적용 범위 보정

[계약·실제 영향](docs/design/user-serving-webhook-namespace-preflight-v0574.md)/[검증](docs/evidence/user-serving-webhook-namespace-preflight-v0574-2026-10-12.json). 기준 `6b298af` / schema062. 양 노드 fresh original FD/manager/primary·native TLS SSR/SSAR22·GET5·current를 예약 전에 유지했다. 실제 reserve→prepare→원래 정책 UID/RV CAS 뒤 route가 거절돼 start0이다. 기존 pilot webhook의 UID/hash는 같지만 신규 실행 namespace에 selector 표지가 없음을 확인했고, **해당 namespace 한 개**에 `gpu-platform.dev/serving-test=true`를 UID/RV/labels CAS로 연결했다. 공용 webhook/RBAC/PSA/quota/host/GPU 조건 완화0이다. 같은 installed catalog의 의존 GET24·새 namespace preflight GET3을 수용하되 만료 group의 진단을 현재 admission 권위로 취급하지 않는다.

운영 script는 공식 등록 placement의 `active` 및 알려진 namespace UID/Active·webhook UID/hash/namespace/CREATE rules를 **reserve 전에** 검사한다. 미래 UID/manifest·새 권위/회계기0이며 실제 object selection/full coverage/current/CAS는 기존 서버가 재검사한다. HTTP 정수 status/로컬 allowlist code만 기록하고 원격 message/미지 code/비밀을 제외한다. file-only placement로 조용히 fallback하지 않는다.

최종 관련12파일 **323 수집/실행/통과**(신규10·JUnit645.978초·동일 source/collection-JUnit exact·fail/error/skip0·경고2), 전체578파일 **16,597 수집만/전수 실행0**이다. 예비50의24/26실패 두 차례·49/1 TEST 기대 오류·source drift 관련322/1은 보존하며 최종 합산0이다. 자체 /tmp PG 종료·직전42증거/private6833·현재source1531 중 기존2파일 외 불변·native70/SQL·lock63/원본11/frozen45/서명 이력·설치570/payload706/image523을 보존했다.

실제 기존 worker의 **durable unissued** 검사로 group Stopped·배포 Stopped4·Ready Create1→Cancelled/epoch1·발행0·예약2/hold2 Released를 API/native DB TLS READ ONLY에서 확인했다. Unknown timeout/SQL 강제 해제0·authority/usage/ledger/route/start0이다. owner stop 도구는 이미 Stopped라 POST 전에 거절됐다. 원래 frame2 정상 close/FD 종료/namespace 복원/격리 자격 정리, 독립 old kubelet/config 불변·drop-in 부재·native-root pin/empty와 원래 UID/RV CPU Pod2/정책2·자체 admission 정책1 정리를 확인했다. 표지·원문/키/route plan·empty root·중앙 불변 이력은 보존한다. 실제 checked activation/signal/whole/SELF/GPU/LWS Create·source CAS/회전0이며 물리 반환/비영 정산 완료가 아니다.

**다음 개발·시험:** P1-O3 같은 설치/source/scope를 재사용해 **새 공식 Draft/현재 placement**를 구성한다(기존 Draft는 Stopped4·재예약/폐쇄 owner 채택0). 새 preflight와 예약 전 fresh original FD/자격 수명→actual Submitted LWS/Pod UID bind→checked 전환·독립 fresh pidfd/whole/GPU·원래 실패 원복→독립 allocation/fence/raw/headACK/재전송/current·적격 반환·기존 비영 정산/실제 다중 노드 학습·추론→같은 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수다. 표지/공급/metadata 준비 반복·같은 승인 재질의0이다. **첫 배포판과 실제 GPU·반환·정산은 미완료**다.

## v0.573 이력 — 최초 checked 전환·원래 manager·최소 원복 연결

[구현·운영 계약](docs/design/runtime-first-kubelet-driver-v0573.md)/[검증](docs/evidence/runtime-first-kubelet-driver-v0573-2026-10-12.json). 기준 `b0ee803` / schema062. 신뢰된 같은 live installer의 원래 custody/primary/kubelet을 빌려 기존 checked activation→fresh pidfd handoff→원래 whole manager→최소 원복·별도 정상 Ready 확인을 연결했다. dirfd 독점/fsync 원문과 같은 private FD를 보유하며, 응답 유실 후 재시작·metadata 채택0이다. 옛 FD 소실은 새 기동을 막지만 같은 frame의 원래 frontend 종료/최소 원복을 막지 않는다. 기존 중앙 current/CAS/멱등성/불변 이력/원자 usage·release/원장/Credit는 변경0이다.

최종 관련12파일 **428 수집/실행/통과**(신규25·JUnit 465.17초·동일 source/collection-JUnit exact·fail/error/skip0·경고2), 전체578파일 **16,587 수집만/전수 실행0**이다. 초기12·예비14의12 통과/2 TEST 응답 필드 오류·보정14·중간21/25·source drift 관련424 통과는 보존하며 최종에 합산0이다. 자체 /tmp PostgreSQL 종료·기존source1529/native70·SQL/lock63·원본11/frozen45·서명 이력·직전41증거/private6704를 보존했다. library/TEST2개를 추가한 현재source1531이며 양 노드 설치570/payload706·whole ELF·image523 재공급0이다.

실제 pilot은 공식 API/CLI TLS·native DB TLS READ ONLY 전후 조회만 수행했다. 같은 제품/Secret/API·DB Pod/node boot/helper·Ready3/placement2/Draft1/policy2/Credit·중앙0을 유지했다. 이번 실제 live installer/예약/start/worker Create·Pod/RBAC/host/kubelet signal/GPU/source CAS·새 키/DB 쓰기0이다. 로컬 실제 /tmp route·자기 disposable child의 pidfd TERM/exit/handoff/원복과 TEST bootstrap/root/Ready/manager 양성을 구분한다. 이 결과는 allocation/fence/물리 반환/실제 GPU 수용 권위가 아니다. 보존35DB·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 이 driver를 **예약 전 fresh original live installer에 연결**해 원래 actor/view/PID1 manager/primary/credential 전 수명을 유지한다. 같은 admission→공식 actual Submitted LWS/scheduled Pod UID completion→checked 전환/원래 실패 원복→양 노드 first whole/SELF/GPU→독립 allocation/fence/raw/headACK/재전송/current·적격 반환·기존 비영 정산/실제 다중 노드 학습·추론→같은 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수다. 닫힌569 owner 채택·완료 공급/metadata-only 준비 반복·같은 승인 재질의0이다. **실제 GPU/반환/정산과 첫 배포판은 미완료**다.

## v0.572 이력 — 사용자 LWS 최초 admission 자동화

[구현·운영 순서](docs/design/user-serving-first-admission-v0572.md)/[검증](docs/evidence/user-serving-first-admission-v0572-2026-10-12.json). 기준 `f953ac8` / schema062. 새 운영 스크립트는 기존 사용자 reserve→운영자 prepare→실제 group/binding compiler→원래 policy UID/spec hash·현재 namespace와 UID/RV CAS→route→start를 연속 호출한다. 미래 group/attempt/Pod UID·binding·deadline을 만들지 않고 반환 revision을 사용한다. 새 권위/profile/source/회계기·timeout 연장·자동 retry/refund0이며 중앙 current/CAS/멱등성/원자 quota·Credit/감사/불변 이력은 그대로다. start 의향은 dispatch/실제 GPU 완료가 아니다. private output 독점 생성·ancestor symlink/.. 거절·실패/유실 후 기존 history 조회를 사용한다.

최종 관련9파일 **236 수집/실행/통과**(신규40·JUnit 290.786초·동일 source/collection-JUnit exact·fail/error/skip0·경고2), 전체577파일 **16,562 수집만/전수 실행0**이다. 초기21의14 통과/7 실패·보정26 통과·예비234의233 통과/1 TEST 기대 오류·중간234 통과는 보존하며 최종 합산0이다. 새 /tmp PostgreSQL 종료·기존source1527/native70·SQL/lock63·원본11/frozen45·서명 이력·직전40증거/private6598을 보존했다. 운영 script/TEST2개만 추가해 현재source1529이고 양 노드 설치570/payload706·whole ELF·image523은 재공급0이다.

실제 pilot은 공식 API/CLI TLS·native DB TLS READ ONLY 조회만 수행해 같은 제품/Secret/API·DB Pod/node boot/helper·Ready3/placement2/Draft1/policy2/Credit·중앙0을 전후 대조했다. 이번 실제 policy PATCH/예약/start/worker Create·Pod/RBAC/host/GPU·kubelet signal·source CAS/키/DB 쓰기0이다. 양성 Kubernetes/정책 CAS/Submitted/Unknown은 합성이며 allocation/fence/물리 반환 권위가 아니다. 보존35DB·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 같은 설치570/source13·4/현재 scope3·placement2에서 fresh original actor의 manager/primary/kubelet/credential 전 수명과 checked 전환·exact 실패 원복 driver를 **예약 전에** 준비한다. 이 admission 자동화 뒤 공식 worker의 actual Submitted LWS/scheduled Pod UID member wire→양 노드 first whole/SELF/GPU→독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/실제 다중 노드 학습·추론→같은 설치 P2 사용자/복구→P3 운영/RC/최종 전수다. 닫힌569 owner 채택·완료 공급/metadata 준비 반복·같은 승인 재질의0이다. **실제 GPU/반환/정산과 첫 배포판은 미완료**다.

## v0.571 이력 — 정리·원본 수명 보정의 양 노드 실제 공급

[실제 계약·다음 실행](docs/design/runtime-current-retention-host-supply-v0571.md)/[검증](docs/evidence/runtime-current-retention-host-supply-v0571-2026-10-12.json). 기준 `17bfe26` / schema062. v568 빈 parent 정리와 v570 불확실 drain의 원본 프로세스 보존을 같은 source570의 offline v6 wheel7·payload706·source-bound whole ELF6으로 양 노드의 새 불변 prefix `runtime-pilot-461732e457f0954641bb39256a3313f8`에 공급했다. 실제 CLI27/arch·전체 payload/layout/CNI/archive·옛 설치18/14·원문343/84·원래 키를 검증했다. 같은 source ID/principal/scope/device의 material v2 CAS AMD12→13·ARM3→4 각4, exact replay·FIRST/current·old token401/stale CAS412 각8과 원래 UID 정리 후 독립 current8을 수용했다. 빈 source/ACK는 allocation/fence/물리 반환 권위가 아니다.

최종 관련16파일 **526 수집/실행/통과**(신규0·JUnit 692.308초·동일 source/collection-JUnit exact·fail/error/skip0), 전체576파일 **16,522 수집만/전수 실행0**이다. 앞 sandbox 실행526의 247 통과·35 실패·244 setup 오류는 보존하며 최종에 합산0이다. 같은 kernel inspector의 실제 자기 신원은 sandbox에서 거절/기존 로컬 환경에서 수용됐고 guard 완화0이다. 제품/TEST 소스1527 변경0·native70·SQL/lock63·원본11/frozen45·직전39증거/private5952·서명 이력을 보존했다.

임시 CPU Pod4/정책4만 원래 UID 조건으로 정리했다. 독립 RO helper가 옛 S1 전체 상태/Unknown false·원래 host history 파일과 native-root pin·빈 상태를 재확인했다. 제품 image523·제품4/Secret/API·DB Pod/node/helper·Ready3/placement2/Draft1/policy2/Credit·native DB TLS READ ONLY 중앙0은 유지했다. 설치 코드는 source570이며 개발 기록571과 구분한다. 기존 material v2는 새 epoch별 signing key/token/material/source8을 생성하고 옛 파일·native key는 보존했다. 새 RBAC/native key 회전/CNI ADD·DEL/SELF·S1·native daemon/whole·kubelet route·signal/GPU·사용자 group·예약0, 보존35DB·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 설치570/source13·4와 같은 current scope3/placement2를 재사용한다. 예약 전 자동화와 fresh original manager/primary/kubelet 전 수명 → 공식 actual group/Pod member wire·checked 전환/실패 원복·first whole/SELF/GPU → 독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 공식 사용자/복구 → P3 운영/RC/최종 전수다. 새 결함이 없는 공급/metadata 준비 반복·같은 승인 재질의·새 owner/profile/회계기0이다. 불확실 원본 보유는 복구 완료가 아니다. **실제 GPU·정산과 첫 배포판은 미완료**다.

## v0.570 이력 — 불확실 drain의 원본 프로세스 수명 보존

[구현·증거 경계](docs/design/runtime-uncertain-process-retention-v0570.md)/[검증](docs/evidence/runtime-uncertain-process-retention-v0570-2026-10-12.json). 기준 `652a9cc` / schema062. 최초 whole/기존 Owned frontend의 drain 실패 후 전역 목록에 원본을 넣고 오류를 반환하면 공식 자식의 SystemExit가 FD·객체를 소실시킬 수 있는 경로를 보정했다. 같은 원래 tuple/ExitStack을 현재 프로세스·호출 frame에 유지하고 SIGINT/TERM·interrupt/SystemExit·진단 sink 유실·전역 목록 소실을 종료/반환으로 사용하지 않는다. 새 기동·재시도·timeout 해제·자동 native 정리·새 owner/profile/source/journal/회계기0이다. 정상 종료·기동 전 거절과 기존 현재 권한/CAS/불변 이력/중앙 usage/release·원장·Credit는 유지한다. 보유는 복구·GPU 반환 완료가 아니며 SIGKILL/host loss에도 영속 수명을 보장하지 않는다.

최종 관련9파일 **289 수집/실행/통과**(신규19·JUnit 461.641초·동일 source/collection-JUnit exact·fail/error/skip0), 전체576파일 **16,522 수집만/전수 실행0**이다. 신규19는 실제 로컬 isolated 자식·original pidfd/private FD/원래 stack 미종료를 대조했다. lifecycle/native/permission 양성은 TEST이고 SIGKILL은 정확한 자기 disposable 자식 종료에만 사용했다. 초기31·source drift 예비 관련 실행/16,517 수집은 최종에 합산0이다. source1527 중 기존 제품2/TEST2 수정·TEST1 추가, 다른 기존1522/native70·SQL/lock63·원본11/frozen45·서명 이력·직전38증거/private5896 보존·자체 /tmp PG 잔존0이다.

실제 pilot은 API/CLI TLS·native DB TLS READ ONLY만 수행했다. 제품4/Secret/API·DB Pod/node/helper·같은 Ready3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0을 전후 확인했다. 제품 image523·host source566/payload706은 변경하지 않았다. 보정570은 미설치이며 actual native/whole/GPU 기동·kubelet signal·source CAS/FIRST/rawACK·host/RBAC/Pod 변경0이다. 보존35DB·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 v568/v570 보정을 한 coherent offline 공급물로 연결하되 옛 prefix/원문·키·source ID/이력은 보존한다. 같은 current scope/placement의 예약 전 준비 → 공식 actual group/Pod·원래 manager/primary/fresh kubelet 전 수명·checked 전환/실패 원복·first whole/SELF/GPU → 독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 완료한 metadata/준비 반복·같은 승인 재질의·선택 기능 확대0이다. **실제 GPU·정산과 첫 배포판은 미완료**다.

## v0.569 이력 — 실제 제한 native 자격·예약 전 원본 준비

[실제 범위](docs/design/runtime-native-pre-reservation-custody-v0569.md)/[검증](docs/evidence/runtime-native-pre-reservation-custody-v0569-2026-10-12.json). 기준 `1d545ab` / schema062. 같은 설치566/source12·3에서 AMD/ARM의 fresh original credential FD·manager/primary/kubelet 수명을 유지하며 native TLS SSR, SSAR22(허용8/거절14), 지정 GET5와 current poll 각2를 수용했다. 현재 설치/layout·plugin·kubelet 자원/보안/DNS/mount 입력으로 예약 전 template2를 작성했다. 미래 group/Pod selector·binding·deadline은 만들지 않았고 prepared hash는 실행 권위가 아니다. 기존 작성기/중앙 usage/release·원장·Credit 재사용·제품/시험 소스 변경0·새 profile/source/회계기0이다.

원래 세션2는 자격 만료 전 정상 exit0/FD 종료/namespace 복원했다. 같은 격리 emptyDir의 exact 임시 leaf14(자격10 포함)·원래 UID/RV CPU Pod2/정책2를 정리했다. 승인된 같은 클러스터 native Service443/endpoint6443만 한정 egress에 연결했다. 새 RBAC/Secret/hostNetwork/privileged0이다. current prefix의 native-root0700 두 개는 원래 pin·빈 상태로 보존했다. 독립 RO helper의 직전 S1 불변 이력/Unknown false·source current8·원문28/layout29/키/CNI/archive·제품4/Secret/API·DB Pod/node/helper·Ready3/placement2/Draft1/policy2/Credit·중앙0을 재확인했다. 이번 SELF/S1/native daemon/CRI/CNI/BPF/GPU/route/signal/group/예약0이다. 닫힌 actor를 다음 owner로 채택하지 않는다.

최종 관련6파일 **192 수집/실행/통과**(신규0·JUnit 208.977초·동일 source/collection-JUnit exact·fail/error/skip0), 전체575파일 **16,503 수집만/전수 실행0**이다. source1526/native70·SQL/lock63·원본11/frozen45·서명 이력·직전37증거/private5727 보존·자체 /tmp PG 잔존0이다. 제품 image523·host source566/payload706은 개발569와 구분한다. 보존35DB·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 같은 설치/source/scope/placement에서 공식 actual group/Pod member wire와 fresh original full execution/SELF/whole을 연결하고 원래 kubelet의 checked 전환·실패 원복을 수행한다. 완료한 예약 전 준비/metadata 기동/공급 반복·guard 완화·같은 승인 재질의0이다. actual GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. **실제 GPU·정산과 첫 배포판은 미완료**다.

## v0.568 이력 — 실제 원본 자격·SELF 수명과 중지된 빈 parent 정리

[구현·실제 범위](docs/design/runtime-original-live-custody-empty-parent-v0568.md)/[검증](docs/evidence/runtime-original-live-custody-empty-parent-v0568-2026-10-12.json). 기준 `450edc8` / schema062. AMD/ARM의 실제 한정 자격 private FD·original PID1 manager/primary stream/kubelet pidfd를 같은 actor에 유지하고 native13·현재 bootstrap·SELF·daemon Known·current poll 각2·원래 daemon Exited0/namespace 복원을 수용했다. 같은 승인 Rancher 목적지·격리 emptyDir만 사용·새 RBAC0이다. 중지된 빈 bootstrap parent 정리는 metadata/rootful 두 프로필의 exact host operations·Known/Exited0·현재 invocation/cgroup empty·원래 JobRemoved·CAS/불변 이력을 그대로 요구한다. member/GPU/creator/root/Unknown·fence/물리 반환·Credit 조건은 완화하지 않았다.

양 노드 실제 parent JobRemoved done과 독립 RO helper의 같은 S1/Unknown false·source12/3 TLS current8·원문/키/CNI/archive 유지·임시 Pod/정책 부재/host mountpoint empty를 확인했다. 임시 자격 leaf12·CPU Pod2/정책2만 원래 신원으로 정리했다. 제품 image523·host source566/payload706은 불변이며 보정 cleanup module만 검증 SHA의 메모리에서 실행했다(새 wheel 설치 아님). original actor는 CLOSED·재채택 불가다. 제품4/Secret/API·DB Pod/node/helper·Ready3/placement2/Draft1/policy2/Credit·native DB TLS READ ONLY 중앙0을 유지했다.

최종 관련9파일 **331 수집/실행/통과**(전체 수집 순증31·JUnit 260.660초·경고2·fail/error/skip0·동일 source/collection exact), 전체575파일 **16,503 수집만/전수 실행0**이다. 집중112·source drift 예비300은 합산0이다. source1526의 기존3파일만 변경·native70/SQL·lock63/원본11/frozen45/서명 이력/직전36증거/private5541 보존·자체 /tmp PG 잔존0이다. 수동 SQL·보존35DB·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 같은 설치566/source12·3/Ready3/placement2를 재사용해 official actual group/Pod wire와 한정 native Kubernetes/operator 자격을 **예약 전에** 준비한다. 종료한 actor/S1 owner 채택·완료한 metadata-only 기동 반복 없이 별도 fresh S1 attempt의 한 original full execution+whole frontend+SELF를 연결한다. actual CRI/OCI·조건부 원복·GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 같은 승인 재질의0·선택 기능 확대0·**첫 배포판과 실제 GPU/반환/정산은 미완료**다.

## v0.567 이력 — 최신 kubelet 작성기 양 노드 공급·같은 source 현재성

[실제 범위·다음 절차](docs/design/runtime-coherent-kubelet-host-acceptance-v0567.md)/[검증](docs/evidence/runtime-coherent-kubelet-host-acceptance-v0567-2026-10-12.json). 기준 `e8d6c1c` / schema062. 현재 source566의 wheel7·payload706과 새 whole ELF6을 공식 offline v6로 양 노드의 새 불변 prefix `runtime-pilot-9498dfbeddcfeee9ac3d7ae3fb0b76fe`에 설치했다. 실제 CLI27/arch·전체 payload/layout/CNI/archive·옛 설치17/13·원문315/56·키를 검증했다. 같은 source ID/principal/device/scope의 material v2 CAS AMD11→12·ARM2→3 각4·exact replay·FIRST/current·old token401/stale CAS412 각8을 수용하고 원래 UID 정리 뒤 독립 current8을 재확인했다. source 초기화/빈 ACK는 allocation/fence/반환 권위가 아니다.

이번 관련7파일 **237 수집/실행/통과**(신규0·75.431초·경고2·fail/error/skip0·동일 source/collection-JUnit exact), 전체575파일 **16,472 수집만/전수 실행0**이다. source1526/native70·SQL/lock63·원본11/frozen45·서명 이력·직전35증거/private4953 보존이다. 실제 CPU Pod4/정책4만 알려진 UID로 정리했다. 제품 image523·제품4/Secret/API·DB Pod/node/helper·Ready scope3/placement2/Draft1/policy2/Credit와 native DB TLS READ ONLY 중앙0은 유지했다. 새 RBAC/원래 키/CNI 실행·kubelet signal·GPU·수동 SQL·보존35DB·Unknown/Credit/slot 강제 해제0이다. 과거 scope GET 오류·필수 CLI 인자 누락·다른 설치 Pod 존재 거절은 변경 전에 보존하고 guard를 낮추지 않았다.

**다음 개발·시험:** P1-O3 설치566/source12·3과 같은 Ready3/placement2를 재사용한다. 한정 live Kubernetes/operator 자격 custody·fresh original SELF/caller·manager/primary/kubelet 전 수명 → 공식 실제 group/Pod·full CRI/OCI·first whole/Owned·조건부 원복 → GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 종료한 actor/SELF 채택·완료한 작성기/공급 반복·같은 승인 재질의0이다. **실제 GPU/반환/정산과 첫 배포판은 미완료**다.

## v0.566 이력 — 독립 kubelet 보안·DNS·mount 입력 연결

[구현·실제 경계](docs/design/runtime-independent-kubelet-fields-v0566.md)/[검증](docs/evidence/runtime-independent-kubelet-fields-v0566-2026-10-12.json). 기준 `0146227` / schema062. 기존 compiler에 독립 보안·DNS·known mount 작성기와 `--prepare --kubelet-inputs`를 연결했다. fsGroup 보조 그룹·AppArmor 필드 부재·CPU thermal masked 경로·최종 SELinux 활성 조건을 정확히 작성한다. 기존 정책 덮어쓰기·received CRI/Pod 정책 채택·guard 완화·새 source/profile/권위 journal/회계기0이다.

원래 kubelet PID/start ticks/실행 파일과 pidfd를 유지해 읽은 입력에서 AMD thermal16·ARM0, host search `.`와 양 노드 SELinux 비활성을 확인했다. 최종 owner-root pure 준비2가 통과했다. 영구 image523/host557(payload705·source11/2)·RBAC/Secret/Pod·native/signal/GPU/DB 변경0이며 actor/SELF는 CLOSED다. 실제 full CRI/Allocate/GPU/적격 반환/비영 정산 수용은 아니다.

최종 관련13파일 **670 수집/실행/통과**(신규63·JUnit235.22초·경고3·fail/error/skip0·source1526/collection exact)다. 전체575파일 **16,472 수집만/전수 실행0**이다. 초기196·보정 전662 통과/16,464 수집은 합산0·새 /tmp DB fixture 종료다. 공식 user API/CLI TLS·gp_api native DB TLS READ ONLY의 동일 Ready scope3/placement2/Draft1/policy2/Credit·중앙0·제품4/Secret/API·DB Pod/node/helper 유지다. 다른source1523/native70·SQL/lock63·원본11/frozen45·서명 이력·직전 private4808 보존·보존35DB/Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 한정 live Kubernetes/operator 자격 custody·fresh original SELF/caller·manager/primary/kubelet 전 수명 → 한 coherent 공급/current → 공식 실제 group/Pod·full CRI/OCI·first whole/Owned·조건부 원복 → GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 완료한 resource/CDI/control/security/DNS/mount 작성기 반복 확장·같은 승인 재질의0·첫 배포판 미완료다.

## v0.565 이력 — 독립 plugin 제어 환경·원래 중앙 program 연결

[구현·실제 경계](docs/design/runtime-device-plugin-controls-program-v0565.md)/[검증](docs/evidence/runtime-device-plugin-controls-program-v0565-2026-10-12.json). 기준 `55c3239` / schema062. 독립 세 bool flag로 정확한 `NVIDIA_GDRCOPY/GDS/MOFED=enabled`만 작성하고 기존 manager `gpu.runtime_environment`를 원래 startup·ServingProgram·full CRI·최종 OCI 검사에 연결했다. 받은 요청에서 정책을 만들지 않고 누락/추가/변경/중복·중앙 env 충돌·고정 후 drift를 거절한다. 원래 중앙 draft/intent hash·current/CAS/멱등성·불변 이력·usage/release/원장/Credit·원자 회계/감사 유지·새 source/profile/권위 journal/회계기0이다.

양 노드 원래 plugin PID1 실행 파일/argv·allowlisted flag 환경·동일 바이너리 기본값을 독립 읽어 세 flag=True를 확인했다. 직전 후보의 제어 literal3만 추가한 owner-root pure 준비2가 통과했다. Allocate RPC·RDMA/device/hook/native 권위·실제 GPU/반환/정산 수용은 아니다. 제품 image523/host557(payload705·source11/2) 설치는 그대로이고 original actor/SELF는 종료 상태다. 같은 승인 재질의·plugin DS/host/권한/GPU/DB 쓰기·새 source current 수용0이다.

최종 관련15파일 **625 수집/실행/통과**(507+118·신규61·JUnit511.08초·경고4·fail/error/skip0·source1525/collection exact)다. 전체574파일 **16,409 수집만/전수 실행0**이다. 초기1fail/93pass·보정94pass 합산0·원래 producer 고정 전 TEST 입력 순서만 보정·guard 완화0·새 /tmp DB fixture 종료다. 다른source1518/native70/SQL·lock63/원본11/frozen45/서명 이력/직전 private4720 보존이며, 공식 user TLS·gp_api native DB TLS READ ONLY의 동일 Ready scope3/placement2/Draft1/policy2/Credit·중앙0·제품4/Secret/API·DB Pod/node/helper를 확인했다. 보존35DB·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 남은 독립 security/DNS/mount·full actual CRI/OCI·한정 live Kubernetes 자격 custody를 연결한다. 완료 control/GET/source 공급 반복·새 사용자 Draft/placement 생성0이다. fresh original SELF/manager-primary-kubelet 전 수명과 한 coherent 공급/current → 공식 actual group/Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 선택 기능 확대0·첫 팀 사용 배포판 미완료다.

## v0.564 이력 — 실제 member GET 연결·MOFED metadata 권위 분리

[구현·실제 경계](docs/design/runtime-member-reads-mofed-metadata-v0564.md)/[검증](docs/evidence/runtime-member-reads-mofed-metadata-v0564-2026-10-12.json). 기준 `50970d6` / schema062. 기존 scope/catalog/current·불변 install journal로 실행 SA의 자기 namespace StatefulSet·지정 RuntimeClass **GET-only4개**를 실제 설치·보존했다. reopen POST0·현재 권한/UID 재검사, native TLS SSR1·SSAR22(허용8/거절14)·지정 GET5(200·UID 일치)를 확인했다. list/watch/write·다른 대상·Secret/Pod 생성 권한은 추가하지 않았다. 같은 승인 재질의0이다.

기존 CDI 비교기에 명시적 `mofed_metadata_only=True`의 정확한 ARM 추가 이름 하나만 허용했다. legacy·full GPU UUID/ordered opaque/S1·중앙 환경/usage/release/원장/Credit·현재 권한/CAS/멱등성·불변 이력·원자 회계/감사를 유지했다. 실제 양 노드 pure 정적 준비2가 통과했지만 RDMA/device/hook/mount/env/OCI 권위는 추가0이다. original actor/SELF는 종료 상태이며 제품 image523/host557(payload705·source11/2) 설치 변경0·full actual CRI/OCI/GPU/반환/정산 수용은 아니다.

최종 관련12파일 **448 수집/실행/통과**(434+14·신규55·JUnit306.82초·경고4·fail/error/skip0·source1523/collection exact)다. 전체573파일 **16,348 수집만/전수 실행0**이다. 초기 실패2+3·중간44/51/92pass 합산0·새 /tmp DB fixture 종료다. 다른source1517/native70/SQL·lock63/원본11/frozen45/서명 이력/직전 private4584를 보존했다. 제품4/Secret/API·DB Pod/node/helper·같은 Ready scope3/placement2/Draft1/policy2/Credit·native DB TLS READ ONLY 중앙0을 확인했다. private relay pidfd 종료/port 폐쇄·임시 shm token 정상 정리 확인, host/GPU/DB 쓰기·보존35DB/Unknown/Credit/slot 강제 해제0·이번 fresh source TLS current 수용0이다.

**다음 개발·시험:** P1-O3 device-plugin 제어 환경의 독립 중앙 program 계약·security/DNS/mount·전체 실제 CRI/OCI·한정 live Kubernetes 자격 custody를 연결한다. fresh original SELF/manager-primary-kubelet 전 수명과 한 coherent 공급/current → 공식 actual group/Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 완료 GET/source 공급 반복·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.563 이력 — 실제 device-plugin CDI 계약·실행 계정 TLS 검증

[구현·실제 경계](docs/design/runtime-device-plugin-cdi-access-v0563.md)/[검증](docs/evidence/runtime-device-plugin-cdi-access-v0563-2026-10-12.json). 기준 `3c86f28` / schema062. 원래 CDI 비교기에 명시적 `k8s.device-plugin.nvidia.com/gpu=` qualifier만 추가했다. legacy 기본값·전체 ordered opaque/S1·현재 권한/CAS/멱등성·중앙 usage/release/원장/Credit는 유지·새 profile/source/회계기0이다.

현재 plugin/CDI/GPU mapping을 독립 읽어 AMD pure 정적 준비1을 수용했으나 ARM의 실제 `mofed=all` 추가 class는 기존 guard로 거절했다. 기존 실행 SA의 native TLS SSR1·SSAR13과 named GET4(200·UID 일치)를 확인했다. 지정 RuntimeClass GET403·자기 namespace StatefulSet GET 거절이 남는다. 진단 오류와 임시 shm token 파일1의 정확한 SHA/owner/0600 제거·최종 정상 정리도 보존했다. 제품 image523/host557(payload705·source11/2)·종료한 actor를 구분한다. 새 RBAC·host 쓰기·설치/GPU/예약/DB 변경0이며 실제 first whole/Owned·물리 반환·정산 수용은 아니다.

최종 관련10파일 **558 수집/실행/통과**(신규37·188.00초·경고2·fail/error/skip0·동일 source·collection/JUnit exact)다. 전체571파일 **16,293 수집만/전수 실행0**이다. 초기95·정렬 전558을 합산0·새 /tmp DB fixture 종료·다른source1519/native70/SQL·lock63/원본11/frozen45/서명 이력/직전 private4478 보존이다. 최종 공식 user TLS·gp_api native DB TLS READ ONLY의 같은 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0·제품4/Secret/API·DB Pod/node/helper를 확인했다. 보존35DB·Unknown/Credit/slot 강제 해제0·이번 fresh source TLS current 수용0이다.

**다음 개발·시험:** P1-O3 지정 RuntimeClass·namespace StatefulSet GET-only를 기존 공식 scope/catalog/current/CAS에 연결하고 ARM 추가 CDI의 opaque 비교와 OCI/RDMA/device 권위를 최소 계약으로 분리한다. 남은 독립 security/DNS/mount/full CRI·OCI·live 자격 custody → fresh original SELF/manager-primary-kubelet 전 수명 → 예약 전 검사/공식 actual group·Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 → P3 운영/RC/최종 전수다. 같은 승인 재질의·완료 공급 반복·선택 기능 확대0·첫 팀 사용 배포판 미완료다.

## v0.562 이력 — 독립 Guaranteed 자원 작성

[구현·운영 계약](docs/design/runtime-independent-guaranteed-resources-v0562.md)/[검증](docs/evidence/runtime-independent-guaranteed-resources-v0562-2026-10-12.json). 기준 `f579bcf` / schema062. P1-O3의 독립 Guaranteed 자원 작성과 공식 `--prepare --kubelet-resources`를 연결했다. 여섯 키/네 빈 slot·현재 member/native 심사·중앙 usage/release·원장·Credit를 유지한다. 기존 resource 정책 덮어쓰기·새 profile/source/journal/회계기0이다.

양 노드 실제 configz/MemoryQoS metric/원래 kubelet·host hugepage 순서/swap controller를 독립 읽고, 최종 pure 작성기5개를 stdin 메모리에서만 사용해 owner-root 정적 검사2를 수용했다. 후보 OOM -998→-997·미확인 OOM-group 제거·각 node hugepage zero limit을 보정했다. 제품 image523/host557(payload705·source11/2) 설치 변경0·이전 actor/SELF lifetime은 종료 상태다. 전체 CRI/OCI·first whole/Owned/GPU/적격 반환·비영 정산 수용은 아니다.

최종 관련8파일 **463 수집/실행/통과**(신규82·177.66초·경고2·fail/error/skip0·동일 source·collection/JUnit exact)다. 전체570파일 **16,256 수집만/전수 실행0**이다. 초기66·중간450/462 통과와 최초 CLI 회귀460통과/2시험 예외 오류를 최종에 합산하지 않는다. 기존 guard를 유지하고 시험 예외 기대값을 수정·CPU int64 곱셈 경계를 보강했다. 새 /tmp DB fixture 종료·다른source1517/native70·SQL/lock63·원본11/frozen45/서명 이력·직전 private4342 보존이다. 공식 사용자 TLS·gp_api native DB TLS READ ONLY에서 같은 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0·제품4/Secret/API·DB Pod/node/helper를 확인했다. 이번 source TLS current 새 수용0·host/cluster/DB 변경·보존35DB/Unknown·Credit·slot 강제 해제0이다.

**다음 개발·시험:** 완료한 자원 작성·설치/source 공급은 반복하지 않고 P1-O3 남은 독립 security/DNS/mount/CDI/OCI 호환과 live operator·한정 Kubernetes TLS custody를 연결한다. 같은 scope3/placement2에서 fresh original SELF/caller·manager/primary/kubelet의 전 수명 유지→예약 전 검사→공식 actual group/Pod→first whole/Owned·조건부 원복→실제 GPU·독립 allocation/fence/raw/headACK/current/적격 반환·기존 비영 정산/다중 노드→같은 설치 P2→P3 운영/RC/전수다. 같은 승인 재질의0·첫 팀 사용 배포판 미완료다.

## v0.561 이력 — 양 노드 실제 예약 전 template 준비

[실제 수행·운영 경계](docs/design/runtime-actual-pre-reservation-template-v0561.md)/[검증](docs/evidence/runtime-actual-pre-reservation-template-v0561-2026-10-12.json). 기준 `58ccd79` / 제품 소스560 / schema062. 동일 승인 native13·격리 system namespace의 CPU Pod2에서 양 노드 original PID1 manager/primary stream/kubelet pidfd를 같은 live parent에 보존하고 각3회 current poll했다. source11·2/설치557·caller/layout/driver/infrastructure 입력을 담은 candidate template2가 기존 예약 전 pure API/private-FD 발행을 통과했다. 미래 group/Pod selector/name/binding/deadline/CID0·네 slot은 원래 빈 값이다. operator plan/release session nonce는 권위가 아니다. 새 source/profile/journal/key/회계기0이다.

native root와 shim routing root를 분리해 현재 prefix `state/native-runc`0700 leaf2만 최초 준비·원래 pin/빈 상태로 보존했다. 검증된 개발560 순수 작성기4개는 임시 stdin 입력뿐이며 host/native 설치557 덮어쓰기0이다. 원래 holder2는 정상 FD close/cgroup-view 원복/exit0 했으므로 지금 live lifetime을 주장하지 않는다. 이번 Pod2/NetworkPolicy2만 UID/RV 조건 정리·독립 부재4를 확인했다. source TLS current 준비 전8/정리 후8·원문28/layout29/key2/노드·제품4/Secret/API·DB/node/helper와 같은 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0을 확인했다. 부재·빈 ACK/원문·prepared hash는 물리 권위가 아니다.

**이번 pytest 수집/실행/통과0**·제품source1519/native70 변경0이다. 직전 동일 source 관련1,152 통과/전체16,174 수집만은 이전 결과이며 새 통과로 재표시0이다. 문서/design/OpenAPI/CRI/diff·링크/비밀 검토 및 SQL·lock63/원본11/frozen45/서명 이력/직전 private4224 보존을 확인한다. 초기 AMD namespace-relative cgroup identity 거절은 host 쓰기 전 실패로 보존했고 기존 OriginalCgroupView 진입/원복으로 새 label을 검증했다. guard 완화0이다.

actual CRI/OCI byte/의미 호환·live transport·retained SELF lifetime·first whole/Owned/GPU/반환/정산은 **미완료**다. 후보의 DNS/security/resource/mount/CDI와 아직 공급하지 않은 token/CA 경로를 actual 수용으로 해석하지 않는다. 같은 승인 재질의·source CAS/FIRST/raw/ACK·키/CNI/capsule 재공급·kubelet route/signal/BPF/GPU/reserve·manual DB/보존35DB/Unknown·Credit·slot 강제 해제0이다.

**다음 개발·실제 시험:** P1-O3 같은 scope3(`d6554cc2-8358-4da8-824d-382bb528c0e7`, 만료 `2026-10-12T14:21:25.133645Z`)/placement2/설치557/source11·2에서 독립 actual CRI/OCI 정책·live transport를 완결하고 fresh original parent의 실제 caller/SELF·manager/primary/kubelet를 전체 수명 유지→예약 전 검사→공식 actual group/Pod→first whole/Owned·조건부 원복→GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드다. 종료한 owner/FD metadata를 채택하지 않는다. 그 뒤 같은 설치 P2→P3 운영/runbook·RC/전수다. **첫 팀 사용 배포판은 미완료**다.

## v0.560 이력 — 예약 전 독립 입력 검증·실제 selector 후속 연결

[구현·운영 순서](docs/design/runtime-pre-reservation-member-preparation-v0560.md)/[검증](docs/evidence/runtime-pre-reservation-member-preparation-v0560-2026-10-12.json). 기준 `0e45f7d` / schema062. 기존 compiler에 예약 전 `--prepare`와 실제 `--member` 연결을 추가했다. selector/Pod name은 None·빈 값으로도 만들지 않고 네 빈 slot·원래 operator template을 보존한다. 준비 결과는 기동 선언이 아니며 기존 startup/Owned/member 조회가 거절한다. 실제 selector를 붙일 때 모든 정적 검사를 다시 수행하고 기존 compiler와 byte-exact 같은 unbound 선언을 만든다. 이후 원래 중앙/graph/권한/native 심사를 생략하지 않는다. 새 실행 profile/source/journal/회계기0·기존 Pod-bound termination UUID/path·중앙 usage/release·원장·Credit 유지다.

관련25파일 **1,152 수집/실행/통과**(800+352·신규53·고유 case·동일 source·collection/JUnit exact), fail/error/skip0·경고4·합산720.64초다. 전체569파일 **16,174 수집만/전수 실행0**이다. 초기 시험 alias 오류2·sandbox kernel fixture 오류17·시험명 collection exit4/실행0과 release FIRST에 없는 session 참조 거절은 최종에 합산하지 않는다. 새 /tmp fixture 종료·자체 PostgreSQL 잔존0·source1519 중 기존4 변경/신규test1·다른1514/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private4141 보존이다.

실제 readonly host 입력에서 양 node UID/boot·설치557/manifest/native ELF·원래 kubelet/primary/PID1·driver/GPU mapping·infrastructure3/노드를 확인했다. 같은 AMD source11·ARM2의 실제 TLS current 각4와 원문28/layout29/CNI6/key2/노드·기존 user/pause archive를 검증했다. 공식 user TLS 및 gp_api native TLS READ ONLY에서 같은 Ready scope3/current placement2/Draft1/policy2/Credit·group/예약/hold/authority/usage/ledger0을 확인했다. 제품4 UID/fullspec/Ready1·API/DB Pod/Secret·node/helper 보존이며 scope-worker 원래 Pod 보존은 주장하지 않는다.

제품 image523 / 실제 host557(payload705·source11/2) / 개발560을 구분한다. 새 기능 host 영구 설치·완전 actual first-start template·retained original native lifetime·first whole/Owned·GPU·반환·정산은 미완료다. 이번 cluster/host 쓰기·source CAS/FIRST/append/ACK·capsule/CNI/key 재공급·native/kubelet signal/BPF/GPU/start/reserve0·보존35DB/DB 수동 변경/Unknown·Credit·slot 강제 해제0다. 새 fixture 읽기 token2는 같은 issuer/key/subject·private /tmp뿐이며 제품 자격 회전0이다. 같은 승인 재질의0·읽기/준비/fixture를 물리 권위로 해석0이다.

**다음 개발·실제 시험:** P1-O3 같은 Ready scope3(`d6554cc2-8358-4da8-824d-382bb528c0e7`, 만료 `2026-10-12T14:21:25.133645Z`)/placement2/설치557/source11·2에서 original parent/SELF·manager/primary/kubelet와 독립 actual 입력을 고정→예약 전 검증→공식 actual group/Pod selector→기존 first whole/Owned·조건부 원복→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드다. 이후 같은 설치 P2 사용자/복구→P3 운영/runbook·RC/최종 전수다. operator 작성기만을 이유로 완료 공급/source 회전을 반복하거나 optional 범위를 늘리지 않는다. **첫 팀 사용 배포판은 미완료**다.

## v0.559 이력 — 만료 scope 정리·같은 사용자 placement의 현재 연결

[실제 수용·운영 절차](docs/design/runtime-current-user-scope-placement-v0559.md)/[검증](docs/evidence/runtime-current-user-scope-placement-v0559-2026-10-12.json). 기준 `061750b` / schema062. 공식 TLS/READ ONLY DB에서 이전 scope Absent3·활성/Unknown group/예약/hold0을 확인했다. 같은 프로젝트·두 노드·기존 quota의 공식 새 scope `d6554cc2-8358-4da8-824d-382bb528c0e7`를 최초 생성11회로 Ready3 수용하고 scope-worker 원래 Deployment UID/full spec/Ready1을 복구했다. 새 namespace `gpu-platform-p-e120bd32-d6554cc28358`, 만료 `2026-10-12T14:21:25.133645Z`다. 이전 scope의 만료 연장·새 프로젝트/Unknown 우회0이다.

공식 named4/catalog10 설치·GET-only reopen, 원래 kube-system GET-only2 보존·실제 scoped subject2/worker subject1의 native TLS SSR와 SSAR43을 확인했다. 만료 scope의 잔여 named2/catalog8만 원래 UID/RV로 삭제·전체 target4/10 부재를 확인했다. 과거 private 원본 변경0이며 별도 metadata 사본에서 정리했다. 같은 placement ID `db5d581c-7536-4759-9bc3-8c438e9dc0e9`의 generation1→2 CAS/정확 재전송/Forbidden·stale CAS·키-body 충돌 거절/현재 dependency-check를 실제 수용했다. 기존 Draft1/policy2/Credit·그룹/예약/hold/usage/ledger0을 유지했다. dependency-check는 admission/execution 권한이 아니다.

관련14파일 **264 수집/실행/통과**(202+62·고유 case·동일 source·collection/JUnit exact), 신규0·fail/error/skip0·경고4·697.90초다. 전체568파일 **16,121 수집만/전수 실행0**이다. 최초 sandbox socket 거절(1fail/81pass/120error), 부재 미확인 거절과 relay 참조 날짜 오류는 보존·최종 통과 합산0이다. 새 /tmp fixture DB 종료·자체 잔존0, source1518/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3791 보존이다.

제품 image523와 v558의 host557/payload705/AMD source11·ARM2를 구분한다. 이번 host/source current 새 수용·capsule/CNI/key 공급/CAS/FIRST 반복0·native daemon/kubelet signal/BPF/GPU/start/reserve0이다. scope-worker Pod의 정상 교체는 원래 Pod 보존이나 GPU 반환이 아니다. 효과 전 subject·UID/boot·영향을 동일 승인과 대조했고 같은 승인 재질의0·Secret/DB PVC 변경0·manual SQL/보존35DB/Unknown·Credit·slot 강제 해제0이다. own loopback relay는 원래 pidfd terminal/port 폐쇄를 확인했다.

**다음 개발·실제 시험:** P1-O3 새 Ready3/current placement2와 설치557/source11·2를 재사용해 독립 actual recipes·공식 실제 group/Pod selector와 한 retained original manager/primary/kubelet first whole/Owned·조건부 원복을 연결한다. 효과 직전 source/current scope/권한/UID/boot 재검사→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 비영 정산/다중 노드→같은 설치 P2 사용자/복구→P3 운영/runbook·RC/최종 전수다. 준비 없이 scope를 반복 생성하지 않고 optional 기능을 늘리지 않는다. **first whole/GPU/반환/정산·첫 팀 사용 배포판은 미완료**다.

## v0.558 이력 — 양 노드 GPU 소비 코드 공급·같은 source 현재성 연결

[실제 수용·경계](docs/design/runtime-current-gpu-consumer-host-acceptance-v0558.md)/[검증](docs/evidence/runtime-current-gpu-consumer-host-acceptance-v0558-2026-10-12.json). 기준 `8e9f612` / schema062. 고정 v557 AMD/ARM pair와 현재 wheel7·의존31/arch·payload705를 기존 공식 offline v6 설치물로 공급했다. 새 불변 prefix `runtime-pilot-fa84dc54c1e3783e8c11c0f145cade55`의 설치 CLI27·전체 payload·layout29·CNI6/arch·원래 archive/pause를 실제 검증했다. 기존 ID/principal/device/scope를 유지하여 공식 material v2 CAS AMD10→11·ARM1→2 각4·exact replay·새 epoch source 초기화/current·old token401/stale CAS412 각8을 수용했다. 원래 UID 정리 뒤 독립 helper가 TLS/current8·옛 파일/원문·키·설치와 빈 stage를 재검사했다. **first whole/Owned·실제 GPU·적격 물리 반환·비영 중앙 정산/다중 노드는 아직 미완료**다.

관련6파일 **174 수집/실행/통과**·신규0·fail/error/skip0·경고2·89.48초·같은 source/고유 case/collection-JUnit exact다. 전체568파일 **16,121 수집만/전수 실행0**이다. 이번 새 Go build0·직전 동일 소스 ELF6을 정확히 재사용했다. 제품/시험 source1518 변경0·native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3229를 보존했다. 중간 실패·과거 시험·실제 설치를 pytest 통과에 합산0이다.

양 노드 원래 CNI 자격의 과거 SHA 불일치를 공급 전에 거절했다. 파일 신원/config/ELF는 동일했고 독립 원래 CA·protected API service/Canal SA와 실제 TLS SelfSubjectReview로 현재 principal을 인증했다. 자격 원문 출력/복사·자체 회전0·과거 SHA 기록 수정0이며 새 bounded 공급은 현재 입력을 exact 고정했다. 동일 승인 installer3cap·RO host root/RW exact parent의 임시 CPU Pod4/정책4만 사용·원래 UID 정리했다. 제품 image523와 host source557를 구분하며 제품4/Secret/API·DB Pod/node UID·boot/helper·공식 사용자 Draft/scope/policy/Credit는 전후 보존했다. scope 만료 `2026-10-11T15:08:20.940314Z` 연장0·native daemon/kubelet signal/BPF/CNI ADD/DEL/GPU/group/예약·수동 SQL·보존35DB 시작/migrate·Unknown/Credit/slot 강제 해제0이다. 빈 ACK·등록/CAS·GET 부재를 allocation/fence/반환 권위로 보지 않는다.

**다음 개발·실제 시험:** P1-O3 설치된557/AMD11·ARM2를 재사용해 독립 actual first-start/native recipes·원래 manager/primary/kubelet lifetime→retained first whole/Owned·조건부 원복→실제 CUDA·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 비영 정산/다중 노드다. 효과 직전 현재 scope·권한·UID/boot/source·영향을 승인과 대조한다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 완료 공급/CNI/key/archive/source FIRST 반복·동일 승인 재질의·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.557 이력 — 원래 Go/containerd GPU 생성 전 원문 소비 연결

[구현·경계](docs/design/runtime-original-gpu-oci-consumer-v0557.md)/[검증](docs/evidence/runtime-original-gpu-oci-consumer-v0557-2026-10-11.json). 기준 `3755ac4` / schema062. 원래 full Create protobuf/unknown fields·SandboxStore/CNI·image/config·numeric user와 기존 pinned Python source를 Go 생성부에 연결했다. 같은 연결의 bounded 네 검사에서 현재 Create·중앙 program/환경·원문을 재검사한다. 기본 CDI/spec 대신 원문을 NRI·snapshot·store 전에 연결하고 NRI drift는 고쳐 쓰지 않고 거절한다. 불확실한 name/IO/directory/store/snapshot은 원래 containerd GC lease로 expiration 없이 보존하며 실패 context fallback·lease adoption이 없다. 기존 CPU/일반 처리·full handoff·중앙 usage/release/원장/Credit를 유지한다. **로컬 연결 완료이며 실제 creator/native/GPU·적격 반환·정산/다중 노드 수용은 미완료**다.

관련10파일 **231 수집/실행/통과**(신규19)·fail/error/skip0·경고2·332.10초·동일 최종 source/고유 case/collection-JUnit exact다. 별도 새 Go case event103(실제 client/specopts46×새 프로세스2·full Create/GC lease API11)은 Python 통과에 합산0이다. 실제 로컬 Go/Python kernel peer와 TEST store/snapshot/central/native를 구분한다. 전체568파일 **16,121 수집만/전수 실행0**이다. 초기 실패·보정 전 회귀/빌드는 최종 성공에 합산0이다. 최종 offline AMD/ARM daemon/shim/frontend ELF6·원래 upstream1409 전후 보존·source1518 중 기존2 변경/신규6·다른1510/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3129 보존이다.

이번 fresh cluster/API TLS/host 읽기·설치/source CAS·group/예약·kubelet signal·native/CNI/BPF/GPU 효과0이다. image523/host550 payload703·AMD source10/ARM source1은 이전 설치 증거이지 이번 current 수용이 아니다. 개발 payload705·새 ELF는 미설치다. GC lease/metadata·TEST/ACK를 allocation/fence/물리 반환으로 취급하지 않는다. 새 authority profile/journal/key/회계기·보존35DB 시작/migrate·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·실제 시험:** P1-O3 호환된 source/pair/payload 한 묶음의 공식 offline 공급과 같은 source material CAS/current를 연결한다. 효과 직전 현재 scope·권한/영향·UID/boot/source·원래 manager/primary/kubelet를 승인과 대조한다. retained first whole/Owned·조건부 원복→실제 CUDA/독립 allocation·fence/raw/headACK/current/적격 물리 반환/기존 비영 정산·다중 노드→같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 완료 archive/CNI/키/source FIRST 반복·동일 승인 재질의·scope 연장·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.556 이력 — 원래 GPU 생성 전 Python 원문 source 연결

[구현·경계](docs/design/runtime-original-gpu-oci-source-v0556.md)/[검증](docs/evidence/runtime-original-gpu-oci-source-v0556-2026-10-11.json). 기준 `60e3e2f` / schema062. 같은 원래 execution·GPU plan lease·이미지/CNI·현재 활성 Create 요청에 typed producer를 연결하고 기존 enrollment 채널로 생성 전 OCI 원문을 제공한다. 실제 Pod 전후·중앙 program/환경·Create SHA·numeric user/current를 재검사한다. producer I/O 전에 단 하나의 CID/입력·최초 시도를 보존하며 실패 후 재생성은 거절하고 동일 원문 재전송만 허용한다. store 이후 기존 전체 handoff에 원문 SHA를 대조하며 명시된 SHA를 덮어쓰지 않는다. **Go/containerd GPU 생성부의 소비 연결과 실제 GPU 수용은 아직 미완료**다.

관련22파일 **780 수집/실행/통과**(신규41)·fail/error/skip0·경고2·1414.55초·동일 최종 source/고유 case/collection-JUnit exact다. 실제 로컬 seqpacket/kernel peer·응답 유실·fork와 명시적 TEST execution/lease/central/native 포트를 구분한다. 전체567파일 **16,102 수집만/전수 실행0**이다. 초기 fixture 실패/중간 source-drift 및 집중 시험은 최종 통과에 합산0이다. 새 /tmp PostgreSQL 종료·source1512 중 기존6 변경/신규2·다른1504/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3063 보존이다.

이번 실제 cluster/API TLS/host 읽기·설치/source CAS·Go build·group/예약·native/CNI/BPF/GPU 효과0이다. image523/host550 payload703·AMD source10/ARM source1은 이전 설치 증거를 이어온 상태이지 이번 fresh current 수용이 아니다. 개발 payload705는 미설치다. 기존 중앙 usage/release·원장·Credit와 old bound/readonly/Owned 조건은 유지·새 profile/권위/회계기·보존35DB 시작/migrate·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 원래 Go/containerd GPU pre-store consumer를 연결한다. full Create protobuf SHA·현재 SandboxStore/image/config/CNI/user·pinned source를 대조하고 받은 원문을 실제 store 입력으로 연결하며 NRI 변경은 store 전에 거절한다. 부분 실패/응답 유실/재시작의 원래 시도 보존·동결 native70 보존·고정 upstream overlay/AMD·ARM paired build 및 실제 SpecOpts/transport 시험을 묶는다. 호환성 확보 후 한 번의 coherent 공급/current→retained first whole/Owned·조건부 원복→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환/기존 비영 정산·다중 노드→동일 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수다. 완료 archive/CNI/키/source FIRST 반복·동일 승인 재질의·scope 연장·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.555 이력 — 원래 GPU OCI 생성기 공통화·기존 발행 guard 유지

[구현·남은 연결](docs/design/runtime-original-gpu-oci-renderer-v0555.md)/[검증](docs/evidence/runtime-original-gpu-oci-renderer-v0555-2026-10-11.json). 기준 `1cdd819` / schema062. 독립 GPUSpec/DeadlinePlan/ServingProgram의 pure OCI 생성기를 기존 `prepare_bundle`과 공통화했다. 이전 commit과 발행 bytes/정책이 같고, 손상된 hook·추가 GID·namespace·환경·프로그램·자원·장치 rule은 기존 전체 spec 검사에서 파일 생성 전에 거절한다. 이미지/current/lease·원래 발행/cleanup·중앙 usage/release·원장·Credit는 유지한다. **GPU pre-store source/creator 연결과 실제 CUDA 수용은 아직 미완료**다.

관련12파일 **518 수집/실행/통과**(신규27)·fail/error/skip0·경고2·424.58초·동일 최종 source/고유 case/collection-JUnit exact다. 전체566파일 **16,061 수집만/전수 실행0**이다. 중간 source drift 회귀509/집중 시험은 최종 통과 수에 합산0이다. 새 /tmp PostgreSQL 종료·source1510 중 기존1 변경/신규 test1·다른1508/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3018 보존이다.

이번 fresh cluster/API TLS/host 읽기·source CAS·설치·group/예약·native/CNI/BPF/GPU 효과0이다. image523/host550 payload703·AMD source10/ARM source1은 이전 증거를 이어온 상태이지 이번 current 수용이 아니다. 개발 payload704·이번 함수는 미설치이며 v554 ELF6을 이번 소스의 빌드로 재표시하지 않는다. 새 권위/회계기·보존35DB 접촉·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 원래 GPU pre-store source/creator transport에 actual CID/accepted Create·이미지/CNI/retained lease/current를 동일 생성 시도로 연결하고 sole-first/원자 claim·불일치·응답 유실/재전송/경쟁/새 프로세스 재시작 경계를 검증한다. 호환성 확보 후 한 번의 coherent 공급/source current→실제 retained first whole/Owned·조건부 원복→GPU/독립 allocation·fence/raw/headACK/current/적격 반환/기존 비영 중앙 정산·다중 노드다. 이어 동일 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수다. 같은 승인 재질의·완료 archive/CNI/키/source FIRST 반복·scope 연장0·첫 배포판 미완료다.

## v0.554 이력 — 최초 사용자 OCI namespace 생성 연결

[구현·경계](docs/design/runtime-original-application-namespaces-v0554.md)/[검증](docs/evidence/runtime-original-application-namespaces-v0554-2026-10-11.json). 기준 `6fbcddd` / schema062. 고정 containerd의 전용 application 최초 spec 생성에서 private IPC/UTS와 원래 sandbox CNI 경로를 작성한다. 받은 OCI/CRI 원문을 바꾸거나 namespace·GPU 권위를 채택하지 않는다. 새 unbound compiler는 독립 Run/Create namespace ABI를 조회·효과 전에 거절/검사하며 old bound/Owned/current 조건·중앙 usage/release·원장·Credit는 그대로다. 일반 런타임·동결 native70/SQL·lock/원본11/동결45/직전 private2870 보존이다.

신규45 포함 관련17파일 **792 수집/실행/통과**·fail/error/skip0·경고2·254.56초·동일 source/고유 case/collection-JUnit exact다. 전체565파일 **16,034 수집만/전수 실행0**이다. 별도 실제 Go SpecOpts27 case를 새 프로세스2에서 시험했으며 Python 통과 수에 합산0이다. 동일 원문1409 전후 보존·AMD64/ARM64 daemon/shim/frontend ELF6 offline 빌드 성공은 cluster/native/GPU 수용이 아니다.

실제 양 노드의 원래 GPU infrastructure3씩·typed PID1 읽기·driver610.43.02/580.95.05·mapping/보호 major·CDI3/4·Pod/DS binding·configz/UID/boot/제품4/Secret/API·DB Pod를 읽고 전후 대조했다. FD는 진단 후 닫았으며 retained native lifetime이 아니다. 제품 image523/host550 payload703·source AMD10/ARM1은 이전 공급 기준으로 유지·이번 source CAS/host 설치/group/예약/native/GPU 효과0이다. 개발 payload704·namespace 수정은 아직 미설치다. 실제 CDI metadata의 hook·추가 장치/GID/env는 기존 closed GPU OCI와 맞지 않으며 실제 사용자 OCI 관측으로 표시하지 않는다.

**다음 개발·시험:** P1-O3의 남은 CUDA/CDI 최초 OCI 생성 경로를 독립 정책으로 닫고 임의 hook/graphics/장치 권한 확대 없이 기존 fullwire/current/CAS/S1를 보존한다. 호환성이 갖춰진 한 묶음으로 coherent 공급/source current→실제 group/Pod selector·원래 manager/primary/kubelet의 retained first whole/Owned·조건부 원복→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환·기존 비영 정산/다중 노드를 검증한다. 이어 동일 설치 P2 사용자/복구→P3 운영/RC/최종 전수다. 같은 승인 재질의·완료 source FIRST/CNI/키/archive 반복·scope 연장·Unknown/Credit/slot 임의 해제0·첫 배포판 미완료다.

## v0.553 이력 — ARM source FIRST·원래 FD 시작 준비 실제 수용

[실제 준비·경계](docs/design/runtime-arm-source-original-preparation-v0553.md)/[검증](docs/evidence/runtime-arm-source-original-preparation-v0553-2026-10-11.json). 기준 `4939915` / schema062. 승인된 AMD native13 CPU Pod에서 기존 typed manager/primary/kubelet kernel FD5를 한 세션으로 유지·current2회·close/원래 cgroup namespace 복구했다. 이 준비 세션은 native owner/accepted caller/first whole lifetime lease가 아니다. 양 노드의 실제 anchor/caller ELF·원래 PID1/kubelet 입력을 독립 수집했다.

ARM source4를 최신 host551 manifest/payload703에 공식 material v1 FIRST CAS0→1·exact replay·빈 source initialize/current reopen으로 처음 연결했다. stale CAS412×4·추가 변경0·정리 후 독립 TLS current8(AMD10/ARM1)·AMD 원문287/ARM 새28·capsule16/12/layout29/CNI6/key2/archive/parent pin 보존이다. 임시 CPU Pod2/정책2는 원래 UID 정리·실제 부재 확인, 제품4/Secret/API·DB Pod/node UID·boot/공식 사용자/scope/policy/Credit 보존이다. 빈 retained=ACK0·central session0을 allocation/fence/GPU/물리 반환 권위로 해석하지 않는다.

관련13파일 **669 수집/실행/통과**·신규0·fail/error/skip0·경고7·354.98초·동일 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**·source1504 변경0다. 효과 전 private 이미지 대조/전체-stat 비교 실패와 이전 입력 probe 실패를 보존했고 제품 guard/old Gap 완화·수정0이다. 새 회계기/권위0·보존35DB/수동 SQL/Unknown·Credit·slot 강제 해제0다.

**다음 개발·시험:** P1-O3 AMD source10/ARM source1·이미 공급된 compiler/CNI/키/archive를 재사용한다. 남은 독립 ARM infrastructure/native 선언·actual first-start recipes를 조합하고 공식 actual group/Pod selector→원래 manager/primary/kubelet를 실제 first whole 동안 유지하는 checked startup/Owned·조건부 원복→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 중앙 정산/다중 노드를 검증한다. 이어 동일 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 완료한 공급/source FIRST/준비 세션 반복은 다음 작업이 아니다. 첫 배포판 미완료·scope 만료 연장0·동일 승인 재질의0·효과 직전 현재 권한/UID/boot/source/영향 대조는 유지한다.

## v0.552 이력 — 최신 manifest에 기존 source4 실제 연결

[실제 연결·경계](docs/design/runtime-current-manifest-source-acceptance-v0552.md)/[검증](docs/evidence/runtime-current-manifest-source-acceptance-v0552-2026-10-11.json). 기준 `3a05e34` / schema062. 기존 AMD source ID4·principal/device/scope를 유지하고 공식 material v2 CAS9→10으로 host551의 payload703/current manifest에 연결했다. exact replay/FIRST/current reopen4·old token401×4/stale CAS412×4·원래 UID Pod/정책 정리 후 독립 TLS current4가 실제 통과했다. 옛 원문259+새28·옛 capsule16/layout29/CNI6/key2/user archive·parent/link·제품4/Secret/API·DB Pod/node UID·boot·공식 사용자/scope/policy/Credit 보존이다.

관련14파일 **686 수집/실행/통과**·신규0·fail/error/skip0·경고2·370.09초·동일 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**이다. 제품·시험 source1504 변경0·새 회계기/상태 권위/원래 Gap 수정0이다. 빈 retained=ACK0·central session0은 실제 allocation/fence/GPU/물리 반환·정산 권위가 아니다. 제품 image523/실제 host source550·AMD source10과 ARM source 미수용을 구분한다. 같은 설치물 재공급·동일 source 재회전은 다음 작업이 아니다.

**다음 개발·시험:** P1-O3 공급된 compiler/CNI/key/archive/source10으로 독립 actual first-start 입력·원래 caller/native anchor·ARM source/infrastructure·한 retained original manager/primary/kubelet FD lifetime/조건부 원복→공식 actual group/Pod selector·checked first whole/Owned→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환·기존 비영 중앙 정산/다중 노드다. 이어 동일 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 첫 배포판 미완료·scope 만료 연장0·효과 직전 current 권한/UID/boot/source와 영향 대조·동일 승인 재질의/Unknown·Credit·slot 강제 해제/새 프로젝트 우회0이다.

## v0.551 이력 — 최신 코드의 양 노드 실제 offline 공급

[실제 설치·경계](docs/design/runtime-current-offline-host-acceptance-v0551.md)/[검증](docs/evidence/runtime-current-offline-host-acceptance-v0551-2026-10-11.json). 기준 `cf3cd0c` / schema062. 제품·시험 source1504 변경0이며 source550의 CDI/Options/metadata/compiler를 기존 v6 capsule/공식 installer로 실제 양 노드에 공급했다. 각 payload703/CLI27/layout29/CNI6·설치된 RO 사용자 archive/pause 검증·원래 UID 정리/독립 readback을 수용했다. 키/Calico 자격/옛 capsule15·11/AMD 원문259·원래 layout/parent/link·제품4/Secret/API·DB Pod/node UID·boot·공식 TLS 사용자/scope/policy/Credit 보존·새 권위/회계기0이다.

관련21파일 **1,042 수집/실행/통과**·신규0·fail/error/skip0·경고2·329.20초·같은 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**이다. 설치된 양 아키텍처 공식 compiler의 TEST 선언2 성공/재시작 거절4는 실제 first-start/member/native/GPU 수용이 아니다. 원래 root owner guard의 TEST 거절1과 private driver 실패를 보존·guard 완화0이다. source9 TLS current 전후 fresh·CAS0이며 아직 host544 manifest binding이다. 제품 image523·host source550의 실제 설치와 개발/사용자 수용 수준을 구분한다.

**다음 개발·시험:** P1-O3 같은 ID4의 새 manifest 공식 CAS9→10·replay/FIRST/current/old token/stale CAS 거절·옛 Gap/원문 보존→이미 공급된 compiler/CNI/키/archive로 독립 actual first-start 입력·caller/native anchor·ARM source/infrastructure·한 retained original manager/primary/kubelet FD lifetime/조건부 원복→actual group/Pod selector·checked first whole/Owned→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환·기존 비영 중앙 정산/다중 노드다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 첫 배포판 미완료·scope 만료 연장0·효과 직전 current/권한/UID/boot/source와 host/CNI 영향 대조·동일 승인 재질의/완료 공급 반복/Unknown·Credit·slot 강제 해제/새 프로젝트 우회0이다.

## v0.550 이력 — 공식 offline member compiler·기동/복구 경계

[구현·경계](docs/design/runtime-member-offline-compiler-v0550.md)/[검증](docs/evidence/runtime-member-offline-compiler-v0550-2026-10-11.json). 기준 `4dba313` / schema062. 독립 설치 config·CRI 설정을 기존 unbound 선언의 빈4 slot에만 작성하는 공식 CLI를 연결했다. 같은 원래 caller predicate는 새 member 조회 전에만 적용하고 bound/readonly/Owned에는 새 gate를 넣지 않는다. 원래 exact fullwire/S1/current/lease/CAS·중앙 usage/release/원장/Credit 유지·새 profile/journal/source/권위/회계기0다.

신규56 포함 관련21파일 **1,082 수집/실행/통과**·실패/오류/skip0·경고2·300.35초·동일 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**이다. 실제 양 노드 설치 config/manifest/ELF3를 RO 대조하고 같은 설정으로 개발 호스트 공식 CLI의 TEST 선언2/새 프로세스 재시작 거절2를 실행했다. 실제 first-start/member/native/GPU 수용이 아니다. AMD source9 네 개의 공식 TLS current는 이번 fresh 읽기·새 token/key/CAS0다. 초기 오류·53/56 집중·변경 전1,034 통과는 최종 합산0이다.

**다음 개발·시험:** P1-O3 공식 compiler로 독립 실제 first-start 입력 조합·남은 caller/native anchor·ARM source/infrastructure·한 retained original manager/primary/kubelet FD lifetime/조건부 원복→새547..550 포함 coherent 설치/source current→공식 actual group/Pod selector·checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 중앙 비영 정산/다중 노드다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544 payload699/source9 유지·새 코드 미설치·이번 공식 사용자 API/CLI 새 읽기0·첫 배포판 미완료다. 같은 승인/CNI/key/archive 재사용·Unknown/Credit/slot 임의 해제/새 프로젝트 우회0·효과 직전 현재 권한/source/scope/UID/boot/version 및 영향 대조는 유지한다. 과거 다음 작업이나 TEST/GET/TLS를 실제 수용으로 대체하지 않는다.

## v0.549 이력 — 독립 첫 Create metadata 작성

[구현·경계](docs/design/runtime-member-container-metadata-v0549.md)/[검증](docs/evidence/runtime-member-container-metadata-v0549-2026-10-11.json). 중앙 preparation·현재 Pod로 첫 실행 metadata/log만 작성한다. 기존 exact fullwire/S1/current/CAS·중앙 usage/release·원장·Credit는 유지·새 profile/journal/source/권위/회계기0이다.

신규60 포함 관련19파일 **907 수집/실행/통과**·실패/오류/skip0·경고2·388.90초·동일 최종 source/고유 case/collection-JUnit exact다. 전체562파일 **15,933 수집만/전수 실행0**이다. 실제 양 노드 v1.35.5+rke2r2·UID/boot 및 기존 API Pod hash2의 로컬 Go equality는 호환성 진단이며 사용자 Create/native/GPU 수용이 아니다.

**다음 개발·시험:** P1-O3 독립 first-start 선언 조합·남은 opaque/native/caller·ARM source/infrastructure·한 retained original manager/primary/kubelet FD와 조건부 원복→새547..549 포함 coherent 설치/source current→공식 actual group/Pod selector·checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드다. 이어 같은 설치 P2 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544/source9 유지·새 코드 미설치·source9 최신 실제 TLS current는 직전547·이번 공식 사용자 CLI/source TLS 읽기0·첫 배포판 미완료다. 같은 승인/CNI/key/archive 재사용·Unknown/Credit/slot 강제 해제0·효과 직전 current 권한/source/scope/UID/boot/version과 영향 대조는 유지한다.

## v0.548 이력 — native 옵션 작성·양 노드 입력 검증

[구현·경계](docs/design/runtime-native-options-authoring-v0548.md)/[검증](docs/evidence/runtime-native-options-authoring-v0548-2026-10-11.json). 기존 실행 준비의 수작업 protobuf를 순수 Options writer로 대체했다. 원래 CPU/GPU decoder·권한·S1·중앙 회계 경계는 유지한다.

신규36 포함 관련10파일 **600 수집/실행/통과**·실패/오류/skip0·경고2·481.99초·동일 최종 source/고유 case/collection-JUnit exact다. 전체561파일 **15,873 수집만/전수 실행0**·초기26 중복 합산0이다. 양 노드의 기존 설치 config에서 독립 Options2개를 로컬 작성하고 원래 upstream bytes 전체/CPU·GPU validator4회가 수용했다. 이것은 실제 입력 custody/오프라인 검증이며 native Task/Create나 GPU 수용이 아니다.

**다음 개발·시험:** P1-O3 남은 Create fixed opaque·ARM source/infrastructure·원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결한다. 새547/548 구현을 포함한 coherent 설치/source current를 실제 효과 전에 확인→공식 actual group/Pod selector와 checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 중앙 비영 정산/다중 노드다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544 payload699 유지·새 코드 미설치·source9의 최신 실제 current는 직전547 증거·이번 공식 사용자 CLI/source TLS 읽기0이다. 이미 공급한 CNI/키/archive는 재사용하며 동일 승인 재질의·Unknown/Credit/slot 강제 해제0다. 효과 직전 현재 환경·권한·source/scope/UID/boot와 영향을 기존 승인과 재대조한다. 첫 배포판은 미완료다.

## v0.547 이력 — CDI 실행 요청 검증 구현

[구현·경계](docs/design/runtime-cdi-create-policy-v0547.md)/[검증](docs/evidence/runtime-cdi-create-policy-v0547-2026-10-11.json). 기존 실행 경로에 선택적 CDI 검증을 연결했다. 독립 승인 GPU 목록·순서와 exact value를 확인하고 무작위 UUID key 한 개만 비교 copy에서 제거한다. 원래 전체 요청/S1·현재 권한/CAS·중앙 usage/release·원장·Credit는 보존한다.

최종 관련28파일 **1,405 수집/실행/통과**·신규58 포함·실패/오류/skip0·동일 최종 source/고유 case/collection-JUnit exact다. 겹치지 않는 두 실행은 507통과(578.00초·경고2)와 898통과(595.72초·경고2)다. 전체560파일 **15,837 수집만/전수 실행0**·이전 실패/중복 통과 합산0이다. SQL001..062/uv.lock63/native70/원본11/동결45/서명 이력·직전 private1895를 보존했다.

**다음 개발·시험:** P1-O3 남은 독립 Create fixed/native 입력·ARM source/infrastructure·원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결한다. 새 CDI 구현을 포함한 coherent 설치/source current를 실제 효과 전에 확인→공식 actual group/Pod selector와 checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 비영 정산/다중 노드다. 이어 같은 설치 P2 사용자·복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544 payload699/source9 유지·새547 코드 미설치·첫 whole/GPU/반환/정산/첫 배포판 미완료다. 이미 공급한 CNI/키/archive 반복·같은 승인 재질의·Unknown/Credit/slot 강제 해제0이다. 효과 직전 현재 환경·권한·scope·UID/boot/source와 영향 범위를 기존 승인과 재대조한다.

## v0.546 이력 — ARM 실행 필수 입력 실제 준비

[실제 준비·경계](docs/design/runtime-arm-native-input-preparation-v0546.md)/[검증](docs/evidence/runtime-arm-native-input-preparation-v0546-2026-10-11.json). 기준 `3393465` / schema062. 기존 host544 ARM prefix에 공식 installer로 CNI ELF5/config1·native journal 키2를 최초 공급했다. 원본 CNI 자격 복사/ADD·DEL/native daemon/GPU0·키 원문 export0·새 source/CAS0다. 원래 UID 임시 CPU Pod1/deny-all 정책1 정리·실제 부재·독립 RO inode/full SHA·capsule11/layout29/old layout29/user archive/parent·link pin 보존을 확인했다. AMD source9 네 개의 공식 TLS current·제품4/Secret/API·DB Pod/양 node·helper·기존 공식 사용자 Draft1/placement1/Ready scope5/policy2/Credit 유지다. 사용자 읽기는 공급 후와 직전545 읽기의 대조이며 이번 공급 전 사용자 읽기라고 표시하지 않는다.

관련10파일 **464 수집/실행/통과**·fail/error/skip0·경고2·60.82초·고유 case/최종 source/JUnit exact·신규0다. 전체559파일 **15,779 수집만/전수 실행0**이다. 잘못된 시험명 collection exit4/실행0·RO exec URI414 실행 전 거절·private wrapper 변환 assertion을 보존하고 통과에 합산하지 않았다. source1492 변경0/SQL·lock63/native70/원본11/동결45/서명 이력/직전 private1792 보존·새 /tmp DB 종료/자체 잔존0이다. image523/host544/source9·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0·보존35DB/수동 SQL/old product API·DB 접촉0다. 기존 snapshot의 old namespace UID GET-only는 구분한다.

실제 nvidia-device-plugin 설정은 `cdi-annotations,cdi-cri` / UUID이며 클러스터 설정 변경0·실제 사용자 Create 수신/GPU allocation 관측0이다. CDI 이름과 임의 request UUID를 미래 수신 packet에서 자체 승인하지 않는다. native FD lifetime/ARM source/first whole/GPU/반환/비영 정산·첫 배포판은 미완료다. 다음 P1-O3 개발·시험은 실제 CDI-only(annotations+CRI) 설정에 맞는 독립 Create 검증 연결이다. 독립 승인 device 목록과 일치하는 UUID annotation만 비교하고 원래 전체 wire/S1/current/native·중앙 usage/release·원장·Credit를 유지한다. 이어 ARM source/infrastructure·원래 caller incarnation·한 retained original manager/primary/kubelet FD와 조건부 원복→공식 actual group/Pod selector→checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·비영 정산/다중 노드다. 동일 설치 P2 사용자·복구→P3 운영/RC/최종 전수 실행 순서와 첫 배포판 종료 조건을 유지한다.

## v0.545 이력 — 실제 source current 연결

[현재 상태](docs/design/status.md)/[실제 검증](docs/design/runtime-coherent-source-current-v0545.md)/[증거](docs/evidence/runtime-coherent-source-current-v0545-2026-10-11.json). same-ID CAS8→9/exact replay/FIRST/current reopen4·old-token401×4/stale-CAS412×4·정리 후 독립 원문259/기존 pin 검증·같은 PID1 authenticated typed stream unit 조회를 실제 확인했다. 관련839 수집/실행/통과·전체15,779 수집만·image523/host shadow544/source9다. native lifetime lease/first whole/GPU/반환/비영 정산은 미완료다. P1-O3: source9/host544와 이미 공급한 원문·CNI·layout·키를 재사용한다. 남은 독립 Create fixed policy/native CRI·원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결하고, 공식 actual group/Pod selector→checked first whole/Owned를 검증한다. ARM 원래 CNI·키/source 준비와 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 usage/release·원장·Credit 비영 정산/다중 노드는 필수다. 이어 동일 설치 P2 공식 사용자·재시작/복구→P3 운영/runbook·RC·최종 전수 실행이다. first whole/GPU/반환/정산·첫 배포판 미완료다. 같은 승인 재질의·완료 공급/회전 반복·fixture/GET/ACK/Pod 종료를 권위로 해석·Unknown/Credit/slot 강제 해제·새 프로젝트 우회·선택 기능/종료 조건 축소0이다.

## v0.544 이력 — 최신 실행 코드의 양 노드 실제 설치

[현재 상태](docs/design/status.md)/[실제 설치·경계](docs/design/runtime-coherent-host-supply-v0544.md)/[검증](docs/evidence/runtime-coherent-host-supply-v0544-2026-10-11.json). 기존 공식 offline 경로로 AMD64·ARM64에 payload699/CLI27·layout29를 공급·원래 UID 임시 자원 정리/독립 RO 검증했다. 기존 사용자 원문·native 키 재사용·중앙 회계 유지다. 관련1,573 실행/통과·전체15,779 수집만·image523/host shadow544/source8(old536 binding)다. 다음은 same-ID source8→9/원래 FD 연결→first whole/GPU·독립 반환·비영 정산이며 P2/P3/첫 배포판은 미완료다. 같은 승인 범위를 재질의하지 않는다.

## v0.543 이력 — native journal 키 공식 준비·실제 생성

[현재 상태](docs/design/status.md)/[구현·경계](docs/design/runtime-native-journal-key-preparation-v0543.md)/[검증](docs/evidence/runtime-native-journal-key-preparation-v0543-2026-10-11.json). 기존 installer에서 원래 설치 신원을 재검사해 독립 native journal 키2만 새로 생성·기존/부분 원문 보존·권위/회계 경계 유지다. 실제 AMD 생성/독립 RO 검증·임시 자원 원래 UID 정리·source8/CNI/제품/node 보존이다. 관련348 실행/통과·신규28·전체15,779 수집만이다. 다음은 남은 native/fixed policy/원래 FD·coherent 연결→actual selector·조건부 원복/first whole다. GPU/반환/비영 정산/P2/P3·첫 배포판 미완료·같은 승인 범위는 재질의하지 않는다.

## v0.542 이력 — 실제 member의 Create 경로 연결

[현재 상태](docs/design/status.md)/[구현·경계](docs/design/runtime-member-create-policy-v0542.md)/[검증](docs/evidence/runtime-member-create-policy-v0542-2026-10-11.json). 실제 중앙/Pod graph로 scratch·hosts 경로 두 개만 연결·독립 runtime policy/기존 종료 파일 검증/중앙 회계 경로는 유지한다. 신규53·전체15,751 수집만·관련21파일 최종 실행은 증거를 따른다. 실제 RO 제품/node/runtime pin 전후 보존이다. first whole/GPU/반환/정산과 첫 배포판은 미완료·다음은 남은 fixed/native/원래 FD 입력→coherent 연결·actual selector/조건부 복구의 최초 실행이다. 같은 승인 범위는 재질의하지 않는다.

최종 관련21파일 **1,110 실행/통과**·신규53·경고2·430.42초·전체15,751 수집만이다.

## v0.541 이력 — 실제 member와 독립 sandbox 정책 연결

[현재 상태](docs/design/status.md)/[구현·경계](docs/design/runtime-member-sandbox-policy-v0541.md)/[검증](docs/evidence/runtime-member-sandbox-policy-v0541-2026-10-11.json). 실제 중앙/Pod graph의 member 종속 값만 닫힌 recipe로 연결하고 독립 runtime 정책·기존 권한/회계 경로를 유지한다. 신규55 포함 관련924 실행/통과·전체15,698 수집만이다. 실제 RO 양 노드 설정/source8/CNI·공식 TLS 사용자 전후를 대조했다. image523/host536/source8 유지·first whole/GPU/정산과 첫 배포판은 미완료다. 다음은 남은 Create/native/원래 FD 입력과 coherent 연결→actual selector·조건부 복구의 checked first whole/Owned다. 같은 승인 범위는 재질의하지 않는다.

## v0.540 이력 — 독립 실행 입력의 조회 전 검증

[현재 상태](docs/design/status.md)/[구현·경계](docs/design/runtime-independent-input-preflight-v0540.md)/[검증](docs/evidence/runtime-independent-input-preflight-v0540-2026-10-11.json). 기존 bound 정적 검사를 미해석 선언에도 재사용해 잘못된 native/source/layout/device/driver/release 입력을 중앙 조회 전에 거절한다. 신규109 포함 관련705 실행/통과·전체15,643 수집만이다. 실제 RO node/runtime/source8/CNI·공식 TLS 사용자 읽기 보존을 확인했고 미래 사용자 정책·실행 권위로 채택하지 않았다. image523/host536/source8 유지·first whole/GPU/정산과 첫 배포판은 미완료다. 다음은 남은 독립 입력·verifier539/preflight540의 coherent 연결→실제 selector·원래 FD/조건부 복구의 checked first whole/Owned다. 같은 승인 범위는 재질의하지 않는다.

## v0.539 이력 — read-only 검증 보정·양 노드 사용자 원문 공급

[현재 상태](docs/design/status.md)/[구현·경계](docs/design/runtime-readonly-image-inputs-v0539.md)/[검증](docs/evidence/runtime-readonly-image-inputs-v0539-2026-10-11.json). 숨은 임시 디스크 의존성을 제거하고 두 실제 노드에 기존 승인 사용자 OCI 원문을 공급·독립 RO helper로 대조했다. 관련435 실제 통과·전체15,534 수집만이다. image523/host536/source8 유지·새 verifier의 coherent host 설치/first whole/GPU/정산과 첫 배포판은 미완료다. 다음은 공급 원문 재사용·나머지 독립 실행 입력→실제 selector·원래 FD/조건부 복구의 checked first whole/Owned다.


## v0.538 이력 — 원래 기동 자격·실제 TLS 사전검사

[현재 상태](docs/design/status.md)/[구현·경계](docs/design/runtime-startup-credentials-current-v0538.md)/[검증](docs/evidence/runtime-startup-credentials-current-v0538-2026-10-11.json). 기존 자격 추출의 교체 경쟁을 보정하고 실제 cluster API의 bootstrap 현재성을 확인했다. 관련349 실행/통과·전체15,515 수집만이다. image523/host536/source8과 이미 공급한 CNI를 유지하며 실제 first whole/GPU/정산과 첫 배포판은 아직 미완료다. 다음은 남은 독립 실행 입력→실제 group/Pod selector→원래 FD·조건부 복구의 checked first whole/Owned다.

## v0.537 이력 — 원래 Canal 입력 공급과 source8 실제 연결

[계약·구현](docs/design/runtime-canal-inputs-source-binding-v0537.md)/[실제 source/CNI·최종 회귀](docs/evidence/runtime-canal-inputs-source-binding-v0537-2026-10-11.json). 기준 `29ba490` / v0.536 / schema062다.
P1-O3 준비된 전용 경로에 기존 공식 installer의 `prepare-cni`를 구현했다. 원래 current prefix/manifest·CNI 디렉터리 inode와 보호된 original Canal 설정/ELF5/자격 메타데이터를 검사해 exact bytes6만 exclusive copy/fsync한다. 원래 Calico kubeconfig 경로는 유지·자격 복사/위임0·CNI ADD/DEL/daemon/native/host network 효과0이다. 기존/부분 생성은 보존·재시작/채택/자동 복구 거절·Owned/read/cleanup의 새 조건/새 journal/회계기0이다.
**실제 workstation1**에서 기존 source ID4·principal/device/scope를 유지하고 공식 source CAS7→8을 host536 manifest/prefix에 연결했다. 각 exact replay/FIRST/current reopen4·old-token401×4/stale-CAS412×4가 통과했다. 기존 원문203/새28·material/source leaf8·old capsule14·parent/link/mount를 보존했다. retained/head ACK0·central session0은 allocation/fence/물리 반환 권위가 아니다.
같은 승인3-cap/hostPID/Unconfined/RO host root/RW exact parent 임시 CPU Pod1/API-IP TCP8443 egress 정책1을 사용했다. official installer SHA를 검증하고 AMD prefix `runtime-pilot-cdb7d5ee61934db68708d5eb723487de`의 CNI ELF5/설정1을 실제 공급했다. 원래29 디렉터리 pin·copied6 inode/SHA·원본 CNI/자격과 다른 빈 구조를 원래 UID 정리 전후 independent RO helper로 대조했다. system Pod0·Calico 자격/원문/Unknown/기존 제품은 보존했다. **ARM CNI 공급/실제 CNI 실행은 아직0**이다.
신규25 포함 관련12파일 **628 수집/실행/통과**·fail/error/skip0·경고2·최종 source/고유 case/collection-JUnit exact다. 전체556파일 **15,470 수집만/전수 실행0**이다. 32 경쟁·부분 실패/새 프로세스 재시작 거절·원본/복사 bytes drift·directory 교체·malformed pin/profile/ELF/link를 시험했다. 초기사례18/보강21/변경 중 회귀488은 중복 합산0이다. Ruff/format2·mypy1·설계/OpenAPI/CRI descriptor/diff 통과다.
source1486 중 installer1 변경·다른1485/native70·SQL/lock63·원본11/frozen45/signed history·직전 private209+98+46+42+343 보존·새 /tmp 시험 PostgreSQL 잔존0이다. source1487·신규 test1·package payload697/host wheel/capsule/native ELF 변경0·새 build/rollout0이다. 최초 fixture 부모0775 거절3은 TEST private0700으로 보정·제품 guard 완화0이다. CNI metadata 경로 추정 실패3/FD 사전 guard 실패1/감사 필드명 오류를 기록했다. 실제 CRI info로 original CNI 기본 경로를 확인·FD guard 변경 없이 독립 같은 inode/bytes/actor 확인 뒤 최초 copy만 실행했다. FD 실패 원인은 미확정이다.
공식 TLS CLI 전후 제품4 UID/spec/Ready1·API/DB Pod/Secret hash·node/boot/helper·Draft1/placement1/Ready scope5/policy2/Credit 유지다. 기존 fixture read token2 재사용·새 token/제품/Rancher/CNI 자격·scope 연장0·만료 `2026-10-11T15:08:20.940314Z`다. 제품 image523/host 공급536 유지·source8·CNI 공급기537이며 host write는 실제다. 새로운 user group/예약/GPU/first whole/기존 비영 정산·kubelet 신호/device BPF·수동 DB/보존35DB/old pilot 접촉0이다.
**완전한 독립 입력·checked first whole/Owned·실제 GPU·독립 물리 반환·기존 비영 중앙 정산·첫 배포판 미완료**다. copy/source 등록/빈 ACK/Pod 부재를 native/fence/반환/회계 권위로 해석0이다.
**다음 P1-O3 개발·시험:** 이번 prefix/source8/AMD CNI 실제 pin을 유지·다음 capsule/source 공급을 반복하지 않는다. first whole에 필요한 sealed bootstrap/permission 자격·완전한 독립 opaque/native·actual group/Pod selector·원래 manager FD 수명/조건부 복구를 연결한다. 효과 직전 source/scope/권한/UID/boot/primary feature·실제 Canal의 credential/IPAM/log/cache/host route·NP 영향을 기존 승인과 대조→checked first whole/Owned다. static 준비 없는 Unknown/일회성 SELF probe0이다.
이어 ARM original CNI/실제 CNI-NP·GPU/독립 allocation-fence/raw/headACK/current/물리 반환·기존 usage/release/원장/Credit 비영 정산/멀티노드→같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·선택 기능/종료 조건 축소0이다.

## v0.536 이력 — 전용 빈 디렉터리 준비와 양 노드 실제 설치

[계약·구현](docs/design/runtime-private-layout-host-supply-v0536.md)/[실제 두 노드·최종 회귀](docs/evidence/runtime-private-layout-host-supply-v0536-2026-10-11.json). 기준 `7391bef` / v0.535 / schema062다.
P1-O3 explicit private layout을 기존 offline installer의 `prepare-layout`으로 구현했다. 원래 prefix inode/manifest·기존 capsule 전체 hash를 검사하고 고정 빈 디렉터리29만 exclusive mkdir/FD pin/fsync로 만든다. 기존·부분 생성은 보존/재실행 거절·자동 채택/복구/정리0이다. Owned 복구의 새 조건이나 새 journal·권위·회계기를 만들지 않는다.
개발533/534/535를 포함한 coherent offline ELF6·제품 wheel7·의존31/arch·payload697을 새 prefix `runtime-pilot-cdb7d5ee61934db68708d5eb723487de`로 **workstation1/AMD64와 spark-6bd6/ARM64에 실제 설치**했다. 공식 CLI27/파일46·payload697·native version/config dump·원래 FD 없는 frontend exit2를 검증했다. 노드별29개의 실제 원래 inode/빈 구조를 임시 자원 정리 전후 대조했다. 이는 실제 host write이며 first native/GPU 수용은 아니다.
기존 승인3-cap installer/hostPID/AppArmor Unconfined/RO host root/RW exact parent 범위다. 임시 CPU Pod2/label deny-all 정책2만 만들고 원래 UID 조건으로 정리했다. old capsule13/9·AMD 원문203·parent/link/mount/defaults/99 부재와 제품4 UID/spec/Ready1·API/DB Pod/Secret hash·node/boot/helper를 보존했다.
신규30 포함 관련8파일 **274 수집/실행/통과**·fail/error/skip0·경고2·최종 source/고유 case/collection-JUnit exact다. 전체555파일 **15,445 수집만/전수 실행0**이다. 32 경쟁 단일 승자·mkdir/fsync 부분 실패/재실행·기존 파일/dir/link의 새 격리 프로세스 거절12·prefix 교체/manifest 변조를 시험했다. 집중30/보강 전274를 중복 합산0·Ruff/format2·mypy1·설계/OpenAPI/CRI descriptor/diff 통과다.
source1485 중 기존 installer1만 변경·다른1484/native70·SQL/lock63·원본11/frozen45/signed history·직전 private98+46+42+343 보존·새 /tmp 시험 PostgreSQL 잔존0이다. source1486·신규 test1이다. 초기 존재하지 않는 시험 선택 exit4/실행0·typing1·시스템 Python import 실패2는 기록·제품 guard 완화0이다.
공식 TLS CLI 전후 Draft1/placement1/Ready scope5/policy2/Credit 유지다. 같은 issuer/key/subject의 1시간 fixture 읽기 token2만 사용·제품/Rancher 자격 회전/범위 연장0·만료 `2026-10-11T15:08:20.940314Z`다. 제품 image523 유지·host supply536·source 마지막 revision7 유지/**이번 CAS0**다. 원문·journal 내용·키·CNI 실행 설정·daemon·kubelet 신호/device BPF·새 예약/group/GPU·수동 DB/보존35DB/old pilot 접촉0이다.
**완전한 독립 입력·checked first whole/Owned·실제 GPU·독립 물리 반환·기존 비영 중앙 정산·첫 배포판 미완료**다. 빈 디렉터리/설치/ACK/Pod 정리를 allocation/fence/반환/회계 권위로 해석0이다.
**다음 P1-O3 개발·시험:** 이번 원래 pin을 유지하고 actual CNI/밀봉 자격/완전 독립 opaque·native 선언을 준비→같은 공식 source CAS7→8을 이번 manifest/prefix에 연결·replay/old-token/stale-CAS/current reopen→actual group/Pod selector/원래 manager FD 수명/조건부 복구→checked first whole/Owned다. 완료 공급 반복·static 준비 없는 Unknown/일회성 SELF probe0이다.
이어 실제 GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 usage/release/원장/Credit 비영 정산/멀티노드→같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·선택 기능/종료 조건 축소0이다.

## v0.527 이력 — 실제 serving handler 결함 보정과 첫 기동 사전 검증

[최신 상태](docs/design/status.md)/[설계](docs/design/runtime-serving-handler-current-v0527.md)/[검증](docs/evidence/runtime-serving-handler-current-v0527-2026-10-11.json). 기준 `9f2be2c` / schema062·제품 image523 유지다.
실제 승인 RuntimeClass handler `gpu-platform-scoped`와 기존 전용 containerd의 `gpu-platform`/`runc` 두 handler가 맞지 않는 원인을 확인했다. 원래 Run handler 전달·고정 upstream lookup을 대조했다.
같은 backend/path/제한 options의 고정 alias만 installer에 추가하고, 공식 FIRST 경로가 원래 private config의 FD/inode/bytes SHA와 현재 member handler를 listener/S1/native 전에 검사하도록 보정했다. legacy 해독·Owned/read/cleanup 경계는 유지한다.
신규36 포함 관련15파일 **531 수집/실행/통과**·fail/error/skip0·동일 source/고유 nodeid/collection-JUnit exact·317.52초·경고2다. 전체549파일 **15,153 수집만/전수 실행0**이다.
보정 wheel7/dependency31/arch/whole ELF6/capsule2/payload695를 offline 빌드·양 node에 실제 설치했다. 새 prefix는 `runtime-pilot-ca632d9a3a1521010abe57a6206b9fe0`이다.
installed CLI27/artifact46/현재 handler 정책/native config dump·원래 FD 없는 frontend exit2/정리 전후 readback을 검증했다. 동일 source4 공식 CAS5→6/replay4/FIRST4/current reopen4/old-token401×4/stale-CAS412×4가 통과했다.
workstation1 기존 원문147/새28·capsule12와 ARM capsule8·원래 parent/mount/link pin/defaults inode·bytes/99 부재를 보존했다. 임시 Pod3/정책3은 원래 UID 조건 정리·system Pod0·emptyDir 물리 삭제나 GPU 반환으로 해석0이다.
actual device-plugin은 CDI annotations/CRI·UUID·PASS_DEVICE_SPECS=true다. 추측한 NVIDIA 환경변수 allowance는 추가하지 않았다. 실제 사용자 private user-spec은 공식 TLS CLI로 비공개 읽기만 했다.
같은 Draft1/placement1/Ready scope5/policy2/Credit 유지·제품 image523 유지·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다. source 등록/빈 retained·ACK0/session0은 actual allocation/fence 증거가 아니다.
source1478 중 기존4 변경/신규 test1·native70·SQL/lock63·원본11/frozen45·signed history·직전private358 보존이다. 보존35DB/기존 pilot DB/수동 SQL·kubelet 설정/신호·새 예약/group/GPU0이다.
**first whole/Owned endpoint/GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판은 미완료**다. 이번 공급은 실제 handler 결함 수정이며 완료 공급/rollout을 대체 작업으로 반복하는 것이 아니다.
**다음 P1-O3 개발·시험:** 이 prefix/source revision6를 사용해 독립 나머지 opaque/native·실제 group/Pod selector·원래 manager FD 수명→효과 직전 current scope/UID/boot/권한/primary feature/공유 Pod 영향→workstation1 checked first whole/조건부 원복·Owned 복구다.
static 준비 없이 새 Unknown을 만들거나 incoming packet/fixture를 자기 승인하지 않는다. 이어 양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 usage/release·원장·Credit 비영 정산/멀티노드→같은 P2 사용자/복구→P3 운영/runbook/RC/최종 전수 실행이다. 동일 범위 재승인·Unknown 강제 해제·새 회계기·선택 기능·종료 조건 축소0이다.

## v0.526 이력 — 최신 host 설치와 기존 source의 실제 CAS 연결

[최신 상태](docs/design/status.md)/[설계](docs/design/runtime-current-host-source-supply-v0526.md)/[검증](docs/evidence/runtime-current-host-source-supply-v0526-2026-10-11.json).
개발525 manager/termination 조합을 양 node에 실제 offline 설치하고 기존 source4를 같은 manifest로 공식 CAS4→5 결속했다. CLI/readback·replay/current reopen·old-token/stale-CAS 거절·original UID 정리가 통과했다.
관련700 실제 실행/통과·전체15,117 수집만·제품 image523 유지·kubelet 신호/새 예약/GPU0이다. **first whole/GPU/독립 반환/기존 비영 정산·첫 배포판 미완료**다.
다음은 새 supply 반복 없이 독립 입력/actual selector/원래 manager FD→승인 workstation1 checked first whole/원복·Owned 복구→P1 GPU/정산·같은 P2 사용자/복구·P3 RC/전수 실행이다. 동일 승인 범위는 다시 묻지 않는다.

## v0.525 이력 — 현재 kubelet termination 파일의 제한적 late binding

[최신 상태](docs/design/status.md)/[설계](docs/design/runtime-termination-mount-v0525.md)/[검증](docs/evidence/runtime-termination-mount-v0525-2026-10-11.json).
P1-O3 첫 기동의 임의 termination-log 경로를 제한적 opt-in·현재 Pod/원본 inode로 검증한다. 나머지 opaque/current/native·기존 S1/Unknown/회계 경계는 유지한다.
관련 **859 실행/통과**·신규63·전체 **15,117 수집만**이다. 실제 image523 유지·개발525/첫 whole/GPU/중앙 비영 정산은 미완료다.
다음은 coherent capsule/source·actual selector/원래 manager FD→승인 workstation1 first whole/조건부 원복·Owned 복구→GPU·독립 증거·중앙 정산이다. 동일 범위 재승인은 반복하지 않는다.

## v0.524 이력 — 부모 manager와 현재 member 해석 연결

[설계·계약](docs/design/runtime-manager-member-resolution-v0524.md)/[검증](docs/evidence/runtime-manager-member-resolution-v0524-2026-10-11.json). 기준 `240ba3a` / schema062·actual 제품 image523 유지다.
manager가 승인된 완전 SELF·원래 kubelet/primary FD를 먼저 확인하고 기존 공식 현재 member 해석을 직접 호출한다. caller의 binding/attempt/generation/시간 재조립·새 권위/회계기0이다.
기존 중앙→실제 Pod/LWS graph→중앙/graph 재검사와 private credential/current를 재사용·해석은 detached 입력·기존 signed S1/원문/Unknown/first-attempt 경계 유지다.
신규16은 실제 로컬 Unix/pidfd/private 파일·격리 제품 child/publication·32 경쟁/실패/새 reader 재검사다. 중앙/Pod/opaque/native 긍정은 TEST·실제 native preflight 거절은 수용 성공이 아니다.
관련17파일 **602 수집/실행/통과**·fail/error/skip0·동일 final source/고유 case/collection-JUnit602 exact·fresh /tmp PG 종료/제거다. 집중31 통과·초기30 통과/1 TEST tuple-list 비교 실패는 중복 합산0이다.
전체547파일 **15,054 수집만/전수 실행0**·source1475/기존1473/native70·SQL/lock63·원본11/frozen45/history/직전private164 보존이다.
actual owner/cluster/양 노드 UID·boot/helper·제품4 Ready1/Secret UID·원래 kubelet ELF/argv/start-ticks·defaults inode/bytes/99 부재 재확인이다. configz endpoint는 원래 primary다.
RO helper로 기존 capsule10/source119·원래 parent/link-pin mount·빈 stage를 SHA/inode/mode 대조했다. 보존 확인은 현재 source/fence 권위나 새 설치 수용이 아니다.
featureGates 미표시만으로 추정0·같은 보유 ELF의 `--help` 기본 EventedPLEG=false와 원래 argv override0을 대조했다. 진단 PID는 실행 권위가 아니며 효과 직전 재검사는 필수다.
같은 installed TLS 사용자/운영자 Draft1/placement1/Ready scope5/policy2/Credit 금액 유지·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다.
**개발524 연결 미설치·new whole host prefix/manager native·GPU/독립 물리 반환/중앙 비영 정산·첫 배포판 미완료**다. host 설정/원래 kubelet signal/source CAS/새 예약·group/dispatch/수동 DB·보존35DB/기존 pilot DB 접촉0이다.
**다음 P1-O3 개발·시험:** actual group/Pod selector·독립 opaque/native 입력·같은 capsule/source·원래 manager FD 수명을 연결→효과 직전 scope/UID/boot/권한/feature/영향→workstation1 checked first whole/조건부 원복·Owned endpoint 복구다.
완료 image import/rollout·standalone helper 반복이나 fixture UID/Run 자기승인으로 대체0·양 arch CNI-NP/GPU·allocation/fence/raw/headACK/current/물리 반환·기존 비영 중앙 정산/멀티노드→같은 P2 사용자/복구→P3 운영/runbook/RC/최종 전수 실행이다. 동일 승인 재질문/Unknown 강제 해제/선택 기능·종료 조건 축소0이다.

## v0.523 이력 — 최신 manager/Owned 경로의 offline 공급과 실제 제품 갱신

[설계·공급·경계](docs/design/runtime-product-manager-supply-v0523.md)/[검증](docs/evidence/runtime-product-manager-supply-v0523-2026-10-11.json).
제품 source `140a571`의 wheel7·현재 payload694·amd64/arm64 whole ELF6/v6 capsule2를 offline 빌드·로컬 stage했다. host prefix/manager native 기동은 아직 아니다.
새 `local-v0523` image의 원래 base/layer·source label·payload694·console27/pip check를 검증했다. capsule은 credential/key0·ARM native 실행0이다.
actual owner/cluster/node UID·boot·helper/제품4·Secret·scope를 재확인→승인 TLS 전송→same original import Pod Succeeded/exit0/marker·durable ACK/native ref/content 수용→CPU smoke 성공이다.
임시 import4/smoke1은 original UID 조건으로 정리했다. smoke 첫 receipt는 API 부재 미관측으로 거부→같은 journal/UID GET으로 완결·실제 DELETE1/재발행0이다. 이미지·원문·이력은 보존했다.
기존 공식 updater의 current 권한·4대상 prevalidate·UID/RV CAS로 release-only Secret1/제품4를 갱신·같은 입력 rerun 수용·새 Pod/image ID/current spec/Ready1 재확인했다.
제품 UID/SA·PVC2 UID/Bound·DB Pod UID·비release Secret/DB역할·OIDC/TLS/archive/catalog/scope 자격·dependency UID/노드 boot/helper는 보존했다. 과거 worker full-spec/Pod-pin receipt 재사용0이다.
같은 installed TLS API/CLI의 Draft1/placement1/Ready scope5/policy2/Credit 금액 전후 동일·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다.
관련16파일 **588 수집/실행/통과**·신규10·fail/error/skip0·경고2·326.37초·같은 final source SHA·fresh /tmp PG 종료/제거다. focused95 통과는 중복 합산0이다.
전체547파일 **15,038 수집만/전수 실행0**·source1475/기존1473 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private48 보존이다.
collection/JUnit584 nodeid exact·random TEST 인증서4는 동일 source·subject/issuer/SAN/CA/validity/algorithm/변형으로 대조·제품/시험 guard 완화0이다.
**actual 제품 image523 설치 완료·new whole host prefix/manager first native/GPU/물리 반환/중앙 비영 정산 미완료·첫 배포판 미완료**다. 이번 source CAS/host 설정 변경/kubelet signal/GPU/수동DB접속0이다.
**다음 P1-O3 개발·시험:** actual group/Pod selector·독립 opaque/native 입력과 같은 capsule/source/manager original FD 수명 연결→효과 직전 scope/UID/boot/current 권한/primary feature/영향 검사→workstation1 checked first whole/조건부 원복·전체 endpoint/Owned 복구다.
완료 image import/제품 rollout·standalone helper만 반복하지 않고 양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드→같은 P2 사용자/복구→P3 운영/runbook/RC/전수 실행으로 진행한다.
동일 승인 재질문·보존35DB/기존 pilot DB 접속/기동/migrate·Unknown 강제 해제·추가 회계기/SQL/권한·선택 기능/종료 조건 축소0이다.

## v0.522 이력 — 원래 frontend의 부모 manager와 제품 자식 기동

[설계·계약](docs/design/runtime-kubelet-manager-v0522.md)/[검증](docs/evidence/runtime-kubelet-manager-v0522-2026-10-11.json).
승인된 부모 SELF가 원래 kubelet/primary FD를 보유하고 고정 제품 자식을 gate로 기동하는 내부 Python API를 연결했다.
own Popen child의 실제 pidfd/신원·NoNewPrivs/capability envelope를 검증하고 private 입력 fsync 후 공식 first serve→v521 publication을 실행한다.
원래 signed S1/creator/원문·현재 권한·회계는 그대로다. 첫 시도/ACK 유실/unknown signal 재시도0·live/uncertain custody 폐기0·원래 leaf/borrowed FD 보존이다.
신규15는 actual 로컬 Unix/kernel/pidfd/SCM_RIGHTS·isolated 제품 child/공식 first serve·32 경쟁/실패/변조 시험이다. 실제 unprivileged native preflight가 첫 writable S1 전에 거부한다.
bootstrap/native 선언·primary backend/sleeping producer는 TEST·metadata publication/child exit는 native readiness·물리 반환·GPU 정산이 아니다.
관련16파일 **544 수집/실행/통과**·최종 fail/error/skip0·세 분할 같은 final source SHA/고유 case·각 경고2다. PostgreSQL fixture 의존성/기동/접속0이다.
전체547파일 **15,028 수집만/전수 실행0**·source1475/기존1472 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private99 보존이다.
초기14 passed/fixture teardown error2와 focused14 통과는 보존·최종 수 합산0·제품 guard 약화0이다.
이번 actual cluster GET/mutation·host exec/변경·kubelet signal·GPU·제품DB 연결/source CAS0·마지막 actual v513/image512와 구분한다.
**개발 v522 미설치·실제 installed manager 수명/whole endpoint·GPU/독립 물리 반환/중앙 비영 정산 미완료·첫 배포판 미완료**다.
**다음 P1-O3 개발·시험:** coherent offline wheel/capsule 공급·actual group/Pod selector/독립 opaque와 installed manager original FD 수명을 연결한다.
같은 승인 범위에서 효과 직전 scope/UID/boot/current 권한/primary feature/영향 대조→workstation1 checked first whole/조건부 원복→양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드다.
그 뒤 같은 P2 offline/API·CLI·worker 사용자/장애·복구→P3 운영/runbook/RC/최종 전수 실행·동일 승인 재질문/보존35DB 접촉/Unknown 강제 해제/추가 회계기/선택 기능/종료 조건 축소0이다.

## v0.521 이력 — 원래 frontend 자원의 manager 전달

[설계·계약](docs/design/runtime-kubelet-fd-custody-v0521.md)/[검증](docs/evidence/runtime-kubelet-fd-custody-v0521-2026-10-11.json).
원래 listener·kubelet pidfd·primary 서버 pidfd를 이미 알고 있는 manager에 SCM_RIGHTS로 전달하는 구현을 추가했다.
양쪽 실제 kernel peer/독립 보유 원래 객체·closed metadata를 확인하고 copies를 ACK 전에 보존한다. ACK 유실·32 경쟁은 재전달/새 producer 채택0이다.
공식 v4 first serve는 최초 writable S1/native startup 전에 publication/current를 확인한다. inspect/check/checked activation은 publication0·inherited 복구 설정은 first-start hook 제거다.
원래 producer 종료 후 받은 FD로 기존 v520 recovery 입력/같은 원래 primary 서버의 새 wire를 구성한다. 원래 signed creator/원문·현재 권한·회계 경로는 그대로다.
신규38은 실제 로컬 Unix/SCM_RIGHTS/kernel/pidfd·자체 TEST producer 종료·ACK 유실/변조·32 경쟁·FD flags/변조/거부와 공식 순서 시험이다. bootstrap/native/current 긍정·CLI lifecycle/publication 성공 seam은 TEST다.
관련15파일 **529 수집/실행/통과**·최종 fail/error/skip0·세 분할 동일 최종 source SHA/고유 case 중복0·각 경고2다. PostgreSQL fixture 의존성/기동/접속0·임시 DB 잔존0이다.
전체546파일 **15,013 수집만/전수 실행0**·source1473/기존1470 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private81 SHA 보존이다.
초기 identity JSON 배열/tuple 비교 결함·TEST primary mode 실패·ACK boolean/integer 검토 보강 전 실행은 보존·최종 수 합산0이다.
실제 pilot readonly 재확인: 원래 cluster/subject/노드 UID·boot/제품4 UID·spec·Ready1/Secret UID·data SHA/dependency UID 동일·actual image512 유지다. Secret 출력0·제품 DB 연결/클러스터 mutation/host exec·변경/GPU/source CAS0이다.
**실제 installer manager launcher/FD 전달 설치·actual 전체 endpoint/GPU·독립 물리 반환·중앙 비영 정산은 미완료**·개발 v521 미설치·첫 배포판 완료 아님이다.
**다음 P1-O3 개발·시험:** 실제 launcher의 original FD publication/상속 연결→actual group/Pod selector·독립 opaque/coherent offline 공급이다.
동일 승인 범위에서 효과 직전 scope/UID/boot/권한/primary feature/영향 재검사→workstation1 checked first whole/조건부 원복→양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드다.
이어 같은 P2 offline/API·CLI·worker 사용자/장애·복구→P3 운영/runbook/RC/최종 전수 실행이다. 동일 승인 재질문·보존35DB/기존 pilot DB 접속·Unknown 강제 해제·추가 회계기·선택 기능·종료 조건 축소0이다.

## v0.520 이력 — 원래 signed Owned의 whole unary endpoint 복구

[설계·계약](docs/design/runtime-kubelet-recovery-v0520.md)/[검증](docs/evidence/runtime-kubelet-recovery-v0520-2026-10-11.json).
v518 scoped broker·v519 요청 단위 native worker와 기존 sealed Go/whole ingress를 같은 원래 signed S1·CPU/GPU 공동 Owned로 연결했다.
원래 manager listener/kubelet pidfd·primary 서버 pidfd/socket pin을 보존하고 새 recovery SELF·own metadata child만 검증/종료한다.
이미 소비된 HTTP/2 wire 재사용 결함을 실제 로컬 프로세스 종료 시험으로 발견·수정했다. successor는 같은 원래 server에 새 metadata wire만 만들고 SO_PEERPIDFD/전후 original socket pin을 확인·numeric PID 채택/요청 replay0이다.
original signed image alias·fresh 현재 권한·native flock 해제 후 RPC/ACK·Known 멱등 receipt 유지·Run/Create/Start/native admission/새 journal/추가 회계기0이다.
공식 --serve-owned-kubelet의 private 입력/FD 상속·SIGTERM/INT own metadata stop·accepted drain·최종 fresh Owned 검사·기존 deny-only uncertain custody 보존을 연결했다.
원래 listener 공유 OFD flags를 고치지 않고 보존·보호 domain 실패는 primary-only 성공으로 우회하지 않는다.
실제 로컬 kernel/pidfd·Unix·sealed Go·Python owner 종료/successor 재시작과 별도 signed joint SQLite/native IPC·flock·기존 receipt 결합을 검증했다.
메타데이터 프로세스 시험의 signed/native/current ports와 joint 긍정 OS/native/current/daemon mapping은 TEST다. CLI 종료 seam도 TEST·이를 실제 production/GPU authority나 완전 subprocess E2E로 합치지 않는다.
GetContainerEvents/Evented PLEG stream은 이 복구 mode에서 FAILED_PRECONDITION·실제 kubelet feature 요구는 pilot 적용 전에 확인한다.
관련28파일 **873 수집/실행/통과**·신규58·최종 fail/error/skip0·세 분할 동일 최종 source SHA/고유 case 중복0·각 경고2·fresh /tmp PG 종료/제거다.
전체545파일 **14,975 수집만/전수 실행0**·source1471/기존1463 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private125 SHA 보존이다.
초기 consumed HTTP/2/STREAM-peer helper 결함과 TEST message/status/예외/fixture 위치 오류·검토 중 source 변경 실행은 보존·최종 회귀에 합산0이다.
**실제 manager의 원래 FD publication/전달·actual endpoint 복구/first GPU는 여전히 남음**·개발 v520 미설치·이번 actual cluster/host/GPU/source CAS/제품DB mutation0이다.
마지막 실제 v513/image512와 구분·실제 물리 반환/정산·첫 배포판 완료를 주장하지 않는다.
**다음 P1-O3 개발·시험:** 같은 manager FD publication/전달·actual group/Pod selector·독립 opaque/coherent offline 공급을 연결한다.
승인 scope/UID/boot/권한/primary feature/영향 대조→workstation1 checked first whole/조건부 원복→양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드다.
같은 P2 offline/API·CLI·worker 사용자/장애·복구→P3 운영/runbook/RC/최종 전수 실행 회귀·기존 승인 재질문/보존35DB·기존 pilot DB 접촉/Unknown 강제 해제/선택 기능·종료 조건 축소0이다.

## v0.519 이력 — 원래 native worker의 요청 단위 Owned 복원

[설계·계약](docs/design/runtime-host-owned-cri-worker-v0519.md)/[검증](docs/evidence/runtime-host-owned-cri-worker-v0519-2026-10-11.json).
원래 retained shim pidfd·listening FD와 signed CPU/GPU 공동 Owned를 사용해 native worker를 요청 단위로 복원한다.
kernel caller를 native 복원 전에 인증하고 원래 CID의 state/terminate/kill/delete만 허용·create/start/admission0이다.
idle native flock0·효과와 최종 native/current 검사까지 원래 lease 유지·모든 native flock 해제 뒤 ACK다.
ACK는 원래 permission reference의 fresh 중앙 Owned·kernel/private custody 검사만 사용·긍정 grant 캐시/전체 native 재복원0·기존10초 유지다.
공식 --serve-owned-native-cri는 원래 FD 복제본만 사용·공유 OFD 비차단 flags 보존·종료 시 accepted drain/최종 fresh 권한 검사·자동 native cleanup0이다.
실제 로컬 signed SQLite/별도 프로세스 flock/Unix IPC/FD flags·32 제안 경쟁/새 worker reopen·철회/Unknown/ACK 유실을 검증했다.
새 joint 긍정 held/caller/native/current는 TEST·원래 fixture shim 종료·real kernel prefix/외부 parent 음성 검사와 기존 실제 peer 회귀는 별도다.
관련18파일 **579 고유 사례 검증**·신규27다. 최초579 실행은577 통과/TEST 연결 실패2·실제 CLI HTTP 철회 연결 보정 뒤 영향 파일27 수집/실행/통과다.
제품/다른 시험 SHA·공유 fixture/기타 AST 불변을 대조했다. 회귀 실제606 실행/604 통과·초기 실패2 보존·고유 사례 중복 통과 합산0·각 실행 경고2·fresh /tmp PG 종료/제거다.
전체543파일 **14,917 수집만/전수 실행0**·source1468/기존1463 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private55 SHA 보존이다.
초기 typed routing/ACK-flock·IPC budget/shared OFD 결함과 TEST Unknown/경쟁 기대 오류·검토 중 source 변경 실행은 보존·회귀 수 합산0이다. TEST 보정 뒤18파일 전수 재실행은 하지 않았다.
**whole frontend/Go ingress와 native worker의 전체 endpoint 프로세스 복구는 여전히 남음**·개발 v519 미설치·이번 actual cluster/host/GPU/source CAS/제품DB mutation0이다.
마지막 실제 v513/image512와 구분하며 실제 GPU/물리 반환/정산·첫 배포판 완료를 주장하지 않는다.
**다음 P1-O3 개발·시험:** 원래 manager의 frontend listening FD/kubelet pidfd publication·Go ingress를 이 worker와 v518 scoped broker에 연결해 전체 endpoint 장애/재시작을 검증한다.
같은 actual group/Pod selector·독립 opaque/coherent offline 공급→승인 workstation1 checked first whole/조건부 원복→실제 CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 비영 중앙 정산/멀티노드다.
같은 P2 offline/API·CLI·worker 사용자/장애·복구→P3 운영/배포/runbook/RC/최종 전수 회귀·동일 승인 재질문/보존35DB·기존 pilot DB 접촉/Unknown 강제 해제/추가 회계기/선택 기능·종료 조건 축소0이다.

## v0.518 이력 — 원래 signed Owned의 scoped CRI 조회·중지

[설계·계약](docs/design/runtime-host-owned-cri-v0518.md)/[검증](docs/evidence/runtime-host-owned-cri-v0518-2026-10-11.json).
기존 readonly S1/최초 원문·signed CPU/GPU 공동 Owned·현재 중앙/native 권한을 사용해 8개 scoped 조회·중지를 연결했다.
원래 복구 flock은 외부 containerd RPC 전에 완전히 닫고, 호출 앞뒤 새 reader로 현재 권한·서명·같은 S1 원문을 재검사한다.
Start ACK 유실은 signed CID의 조회·중지를 허용하지만 Unknown/result/history는 그대로·생성/Start 재전송0이다.
공식 --invoke-owned-cri는 private 입력/token/CA/승인 actor custody와 daemon pidfd·socket pin을 확인하고 SHA만 출력한다.
실제 로컬 signed SQLite·별도 프로세스 flock·Unix gRPC·pidfd·32 경쟁/새 reader reopen·철회/응답 유실/변조 시험이다.
host/native/current 긍정과 joint daemon mapping은 TEST·실제 kernel listener TEST snapshot도 native 권위로 사용하지 않는다.
관련10파일 **306 수집/실행/통과**·신규32·최종 fail/error/skip0·세 batch 같은 source SHA/고유 사례 중복0·각 경고2다.
전체542파일 **14,890 수집만/전수 실행0**·fresh /tmp PG 종료/제거·source1466/기존1460 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private70 SHA 보존이다.
초기 TEST 디렉터리 모드 실패·검토 중 source 변경 preflight/초기 수집은 보존·최종 통과 수에 합산0이다.
**whole frontend/native worker 전체 프로세스 복구는 아직 미완료**·개발 v518 미설치·실제 cluster/host/GPU/source CAS/제품DB mutation0이다.
v513 마지막 실제 image512와 구분하며 GPU 물리 반환·정산·첫 배포판 완료를 주장하지 않는다.
**다음 P1-O3 개발·시험:** 원래 frontend listening FD/kubelet pidfd publication·native worker의 Owned 복원을 이 scoped broker에 연결해 실제 전체 endpoint 장애/재시작을 검증한다.
actual group/Pod selector·독립 opaque/coherent offline whole/current source→승인 workstation1 checked 전환/first whole/조건부 원복이다.
실제 양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 비영 중앙 정산/멀티노드→같은 P2 설치/API·CLI·worker 사용자/복구→P3 runbook/RC/최종 전수 회귀다.
동일 승인 범위 재질문·보존35DB/기존 pilot DB 접속·Unknown 강제 해제·추가 회계기·선택 기능/종료 조건 축소0다.

## v0.517 이력 — 현재 중앙 member 해석·효과 전 공식 기동 연결

[설계·계약](docs/design/runtime-current-member-resolution-v0517.md)/[검증](docs/evidence/runtime-current-member-resolution-v0517-2026-10-11.json).
기존 operator-only member 조회·같은 잠금/권한/예약/Credit 검사로 실제 binding/attempt/generation/시간을 읽어 수작업 중복 입력을 제거했다.
공식 opt-in whole 기동은 private 입력/credential·실제 pre-entry SELF pidfd/boot→현재 중앙 member→기존 실제 Namespace/Node/RuntimeClass/LWS/Pod graph 앞뒤 대조를 host/S1 효과 전에 수행한다.
기존 deferred Run/Create·독립 opaque·S1 내구 원문·효과 직전 creator/native 검사 유지·중앙 결과는 Pod/boot/allocation grant가 아니다.
두 rank·철회·exact 시간 경계/Stop·응답 변조·32 경쟁/새 reader 재시작·graph/404/central-after·설정/token/CA 교체·유실·SELF 실패를 시험했다.
관련39파일 **1,573 수집/실행/통과**·신규68·최종 fail/error/skip0·세 batch 같은 source SHA/고유 case 중복0·각 경고2·fresh /tmp PG 종료/제거다.
전체541파일 **14,858 수집만/전수 실행0**·source1464/기존1456 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private73 SHA 보존이다.
초기 TEST import/기대 실패와 중앙 UTC 변환 결함·검토 중 source 변경 실행은 보존·최종 통과 수에 합산0이다.
**실제 group/Pod UID selector·독립 runtime opaque·전체 endpoint 프로세스 Owned 복구·coherent offline 실제 공급은 남음**·개발 v517 미설치다.
이번 실제 cluster/host/GPU/source CAS/제품DB mutation0·v513 마지막 실제 image512 기록과 구분·첫 배포판 미완료다.
**다음 P1-O3 개발·시험:** 같은 Draft의 실제 group/Pod 관측/첫 기동 순서와 기존 signed S1/raw의 whole endpoint scoped 조회·중지 복구를 연결한다.
coherent offline whole/current source→승인 workstation1 checked 전환/first whole/조건부 원복→양 arch CNI-NP/GPU·독립 raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드다.
그 뒤 같은 P2 공식 offline/API·CLI·worker 사용자/장애·재시작→P3 배포/복구/runbook/RC/최종 전수 회귀다.
동일 승인 재질문·완료 catalog 반복·보존35DB/기존 pilot DB 접속·Unknown 강제 해제·추가 회계기·목표 축소0다.

## v0.516 이력 — 미래 full Run 선요구 제거·현재 member와 첫 원문 결속

[설계·계약](docs/design/runtime-deferred-run-v0516.md)/[검증](docs/evidence/runtime-deferred-run-v0516-2026-10-11.json).
명시적 opt-in으로 미래 Run protobuf 없이 인증된 첫 실제 Run을 현재 member/Pod·중앙 프로그램·독립 opaque와 대조한다.
Run 이전 Status/이미지/domain 조회는 불변 Python 신원만 사용·가짜 Run/config/CID/native 권위는 없다.
현재 Pod 앞뒤 검사→actual canonical Run pin→기존 RPC·S1 intent/current 재검사·최초 field-order 원문/Unknown 무재전송을 재사용한다.
실제 로컬 Go/Unix/gRPC/pidfd·S1·새 /tmp PG·실패/철회/32 경쟁/worker 재시작 시험이며 host/native/권한/Pod 긍정은 TEST다.
관련29파일 **1,231 수집/실행/통과**·신규64·최종 fail/error/skip0·세 batch 같은 source SHA/중복 case ID0·각 경고2다.
최종 분할 회귀: 599 passed, 2 warnings in 431.89s (0:07:11) / 358 passed, 2 warnings in 439.06s (0:07:19) / 274 passed, 2 warnings in 447.37s (0:07:27)·fresh /tmp PG 최종 종료/제거다.
전체539파일 **14,790 수집만/전수 실행0**·source1460/기존1453 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private61 SHA 보존이다.
초기 기대 실패3·harness 긴 Unix 경로 setup error19·검토 보강 중 이전 회귀 source 변경은 보존·최종 수에 합산0이다.
**actual group/attempt/Pod UID 선요구·전체 endpoint 프로세스 Owned 복구는 남음·개발 v516 미설치**·실제 cluster/host/GPU/source CAS/DB mutation0이다.
v513 마지막 실제 image512 기록과 이번 로컬 검증을 구분한다. 실제 GPU/물리 반환/정산·첫 배포판 완료는 아니다.
**다음 P1-O3 개발·시험:** 실제 member/Pod UID의 효과 전 결속·whole 첫 기동 순서·독립 runtime opaque와 기존 내구 원문/signed Owned의 endpoint 조회·중지 복구를 연결한다.
coherent offline whole/current source→승인 workstation1 checked 전환/first whole/조건부 원복→양 arch CNI-NP/GPU·독립 raw/headACK/current/물리 반환·기존 비영 정산/멀티노드다.
그 뒤 같은 P2 공식 offline/API·CLI·worker 사용자·장애·재시작→P3 배포/복구/runbook/RC/최종 전수 회귀다.
동일 승인 재질문·완료 catalog 반복0·보존35DB/기존 pilot DB 접속0·Unknown 강제 해제·추가 회계기·목표 축소0다.

## v0.515 이력 — 첫 CRI 원문 내구 보존·기존 signed Owned 대조

[설계·계약](docs/design/runtime-host-cri-custody-v0515.md)/[검증](docs/evidence/runtime-host-cri-custody-v0515-2026-10-11.json).
명시적 opt-in으로 최초 Run/Create/Start wire·응답을 **기존 S1 SQLite**에 원자 보존한다.
원래 intent commit→현재 RPC 권한 재검사→한 번 전달·field-order 최초 bytes 유지·응답/ACK 유실 Unknown 무재전송이다.
별도 프로세스 raw reopen·fork/파일 교체/불변 chain·32 worker 경쟁과 실제 로컬 Go/gRPC/pidfd·concrete lease/source를 시험했다.
기존 signed CPU/GPU 공동 Owned 복구에서 actual member/CID·양쪽 현재 중앙 권한을 재검사하고 공식 CLI는 SHA만 출력한다.
host/native/Pod/권한 긍정은 TEST이며 actual cluster/host/GPU/물리 반환/정산·전체 CRI endpoint 복구 수용은 아니다.
관련31파일 **1,169개 고유 사례 검증**·신규56다. 최초1,169 실행은1,168 통과/1 실패였고 TEST fixture1줄 보정 후 영향70 수집/실행/통과다.
제품 코드/다른 시험 불변 SHA·AST와 case ID를 대조했다. 실제1,239 실행/1,238 통과·초기 실패1 보존·중복 통과 합산0·각 실행 경고2·fresh /tmp PG 종료/제거다.
전체538파일 **14,726 수집만/전수 실행0**·source1458/기존1443 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private38 SHA 보존이다.
초기 TEST import/fixture parameter/tuple-list 오류와 누락 no-custody 필드 실패를 보존한다. fixture 보정 뒤31파일 전체 재실행은 하지 않았다.
**full Run 및 actual group/attempt/Pod UID 선요구는 남음·개발 v515는 아직 미설치**·이번 실제 cluster/host/source CAS/DB/GPU mutation0이다.
**다음 P1-O3 개발·시험:** 인증된 최초 Run/actual member의 효과 전 결속·full Run 선요구 제거·실패/경쟁/재시작과 독립 runtime opaque 검증이다.
이번 내구 원문/Owned view를 전체 endpoint scoped 조회·중지 복구로 연결하고 coherent offline whole/current source를 공급한다.
승인 workstation1 checked 전환/first whole/조건부 원복→양 arch CNI-NP/GPU·독립 raw/headACK/current/물리 반환·기존 비영 정산/멀티노드다.
그 뒤 같은 P2 공식 offline/API·CLI·worker 사용자·장애·재시작→P3 배포/복구/RC/최종 전수 회귀다.
승인 범위 재질문·완료 catalog/설치 반복0·보존35DB/기존 pilot DB 접속0·Unknown 강제 해제·추가 회계기·목표 축소0·첫 배포판 미완료다.

## v0.514 이력 — 미래 Create 선요구 제거·현재 프로그램과 opaque 검증

[설계·계약](docs/design/runtime-deferred-create-v0514.md)/[검증](docs/evidence/runtime-deferred-create-v0514-2026-10-11.json).
명시적 deferred 모드로 미래 full Create 대신 독립 승인 opaque residue와 기존 중앙 프로그램·현재 Pod 검사를 연결했다.
원래 Run CID 뒤 실제 canonical Create를 보관·pin하고 기존 native RPC를 한 번 전달한다. legacy full-wire 경로는 유지다.
준비 단계는 receipt 전 before_store·Create 단계는 기존 accepted Run receipt/current graph로 분리했다.
Create 이전 조회는 가짜 config/CID 없이 기존 verified image로 수행·응답 유실/경쟁/worker 재시작·Unknown 보호 유지다.
실제 로컬 Go/gRPC/Unix/pidfd 및 기존 concrete lease/source 경로·fresh /tmp PG 중앙 재검사 시험이다. native/Pod/authority 긍정은 TEST다.
관련21파일 **927 수집/실행/통과**·신규41·927 passed, 2 warnings in 846.81s (0:14:06)·fail/error/skip0·경고2·fresh /tmp PG 종료/제거다.
전체535파일 **14,670 수집만/전수 실행0**·source1454/기존1438 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private163 SHA 보존이다.
초기 fixture 비교/포트 연결/인자 오류·Go cache build 실패를 보존·초기 통과는 최종 수에 합산하지 않는다.
**actual group/attempt/Pod UID와 full Run 선요구는 남음·개발 v514는 아직 미설치**·이번 cluster/host/GPU/DB mutation0이다.
**다음 P1-O3 개발·시험:** 인증된 최초 Run 원문·actual member/Pod UID의 효과 전 결속과 실패/경쟁/재시작/원문 보존을 연결한다.
기존 custody/journal을 통한 실제 Create view·전체 프로세스 재시작/Owned 복원과 실제 runtime opaque 독립 승인은 아직 미완료다.
완전 입력/coherent offline whole/current source→승인 workstation1 checked 전환/first whole/조건부 원복→양 arch CNI-NP/GPU·독립 raw/headACK/current/물리 반환·기존 비영 정산/멀티노드다.
그 뒤 같은 P2 공식 offline/API·CLI·worker 사용자·장애·재시작→P3 배포/복구/RC/최종 전수 회귀다.
보존35DB/기존 pilot DB 접속0·완료 catalog/승인 반복0·Unknown 강제 해제·추가 회계기·목표 축소0·첫 배포판 미완료다.

## v0.512 이력 — 새 계약 실제 공급·동일 사용자 배치 게시·catalog 자격 잔여

[설계·절차](docs/design/runtime-product-offline-delivery-v0512.md)/[검증](docs/evidence/runtime-product-offline-delivery-v0512-2026-10-11.json).
오프라인 wheel7/image512·whole ELF6/capsule2/각 dependency31·현재 payload685를 검증했다. whole은 로컬 준비만·node 신규 설치/source CAS0이다.
실제 TLS/native import·CPU smoke·original UID 정리·독립 제품4/release-only Secret CAS·same UID/desired-spec/Ready1/reopen을 수용했다.
첫 import 조기 정리 오류는 성공으로 세지 않음·실패 원문 보존·현재 native blob/config 검증 뒤 같은 SHA 비GPU 멱등 import 별도 시도 성공이다.
새 installed API/CLI의 미래 attempt/deadline 없는 계약·same Draft1/정책2/scope Ready5·placement generation1 게시/replay·권한/CAS/멱등 충돌 거절이다.
**placement-check는 실패**: 실제 catalog subject product-route SA의 정확한 GET10 모두403·ServingScopeUnavailable·scope/executor/worker 권한을 빌리지 않았다.
Draft/scope/정책/Credit 금액 유지·reserve/start/GPU/정산0·새 RBAC/host 설정/kubelet signal0·기존 pilot/보존35DB 접속·시작·migrate0이다.
관련11파일 **472 수집/실행/통과**·신규10·321.33초·fail/error/skip0·경고2·fresh /tmp PG 종료/제거다.
전체533파일 **14,598 수집만/전수 실행0**·source1451/변경2/기존1449/native70·SQL/lock63/원본11/frozen45/서명 이력/직전private25 SHA 보존이다.
**다음 P1-O3 개발·시험:** 동일 Ready scope의 정상 제한 catalog/API/user-worker 자격 결속·현재 subject/UID/권한·CAS/회전/철회/실패/경쟁/재시작·위 GET10/placement-check 실제 수용.
그 뒤 actual Pod UID/full Run/Create 최초 순서→완전한 입력의 coherent node/current source 결속→승인 workstation1 checked 전환/first whole/조건부 원복이다.
실제 GPU/양 arch CNI-NP·독립 raw/headACK/current/물리 반환·same-user 기존 비영 정산/멀티노드→같은 P2/P3/RC/최종 전체 회귀다.
이미 완료 공급/게시/승인 반복0·owner 자격/범용 권한/미래 wire fixture/Unknown 강제 해제/종료 조건 축소0·첫 배포판 미완료다.

## v0.511 이력 — 배치 승인·실제 실행 신원과 수명 분리

[설계·계약](docs/design/serving-placement-lifetime-v0511.md)/[검증](docs/evidence/serving-placement-lifetime-v0511-2026-10-11.json).
배치 승인에서 아직 없는 attempt/deadline 필수 입력을 분리했다. legacy 값은 불변 이력/호환일 뿐 실행 권위가 아니다.
기존 원자 admission의 실제 attempt/deadline만 사용·실행 만료는 min(원래 승인 만료, 실제 deadline)·사용자60초/tenant 보호 유지다.
실제 native/compiler WorkloadBinding은 attempt/deadline 필수·approval 타입 거절·새 authority/source/회계/SQL0이다.
관련8파일 **299 수집/실행/통과**·신규9·314.91초·fail/error/skip0·경고2·fresh /tmp PG 종료/제거·보존35DB0이다.
전체533파일 **14,588 수집만/전체 실행0**·source1451/변경4/신규1/기존1446/native70·SQL/lock63/원본11/frozen45/history/직전private78 SHA 보존이다.
실제 installed gpuctl/TLS·schema 조회에서 Draft1/정책2/scope Ready5/placement0·구 API의 attempt/deadline 필수 요구를 확인했다.
**개발 v511 계약은 아직 미설치**·제품4 UID/spec/Ready1·node boot/helper/endpoint/RuntimeClass UID 유지·직접 DB 접속/cluster·host/GPU mutation0이다.
**다음 P1-O3 개발·시험:** 새 approval/checked native를 coherent offline 제품·whole로 공급하고 같은 현재 Draft/scope placement/engine·실제 group/attempt/Pod UID를 연결한다.
full Run/Create 원문 선요구와 actual authenticated kubelet/중앙 프로그램/opaque 필드·native 효과 순서를 해결·실패/경쟁/재시작·승인 workstation1 전환/first whole/원복 수용이다.
양 arch CNI/NP·지원 GPU/독립 raw/headACK/current/물리 반환·same-user 기존 비영 정산/멀티노드→같은 P2/P3/RC/최종 전체 회귀를 유지한다.
승인 반복/미래 UID·wire fixture 대체/Unknown 강제 해제/선택 기능/목표 축소0·첫 배포판 미완료다.

## v0.510 이력 — 실제 RuntimeClass 선택자 설치

[설계·명령](docs/design/runtime-class-install-v0510.md)/[실제 검증](docs/evidence/runtime-class-install-v0510-2026-10-11.json).
공식 owner 설치기로 `gpu-platform-scoped` RuntimeClass1을 생성·원래 UID `9aba8580-3e6b-4b5c-aa3f-4c5c77996a4f`를 보존했다.
POST1/DELETE0·완료 reopen POST0/DELETE0·선택자 metadata만 수용하며 node handler/GPU/fence/정산 권위는 아니다.
관련7파일 **172 수집/실행/통과**·신규33·289.90초·fail/error/skip0·경고2·fresh /tmp PG 종료/제거·보존35DB0이다.
전체532파일 **14,579 수집만/전체 실행0**·source1450/기존1448/native70/SQL·lock63/원본11/frozen45/history/직전private143 SHA 보존이다.
제품4 UID/full-spec/Ready1·두 node boot/helper/원래 endpoint 유지·RBAC/host/kubelet signal/DB 접속/source CAS/GPU 요청0이다.
같은 Draft1/정책2/Ready scope·만료2026-10-11T15:08:20.940314Z/사용자60초 유지·scope 반복 생성/삭제0이다.
현재 whole은 실제 Pod UID/full Run/Create 입력과 원래 prepared execution을 요구한다. 최초 LWS 생성 순서와의 연결은 미완료다.
**다음 P1-O3 개발·시험:** 같은 Draft의 현재 placement/engine·실제 group/attempt/Pod UID/full CRI wire와 first startup 순서를 구현·실패/경쟁/재시작 시험으로 연결한다.
완전한 원래 source/native 입력→공식 whole/current 결속→승인 workstation1 checked 전환/first whole/조건부 원복이다.
양 arch CNI/NP·지원 GPU/독립 raw/headACK/current/물리 반환·same-user 기존 비영 정산/멀티노드→같은 P2/P3/RC/최종 전체 회귀를 유지한다.
동일 승인 반복/fixture 미래 UID·wire 대체/Unknown 강제 해제/선택 기능/목표 축소0·첫 배포판 미완료다.

## v0.509 이력 — 실제 사용자 실행 scope·원래 worker 연결

[상태](docs/design/status.md)/[설계](docs/design/user-execution-scope-pilot-v0509.md)/[검증](docs/evidence/user-execution-scope-pilot-v0509-2026-10-11.json).
같은 사용자 Draft1/정책2에 정상 scope Ready5·공식 owner11객체·원래 worker 이름 한정 권한4/actual UID를 연결했다.
초기 중지 경합 Failed 이력은 같은 scope 정상 Reconcile로 복구·새 프로젝트/SQL/Unknown 해제0이다.
actual 제한 SA 권한15·원래 worker GET11/권한28·제품4/기존pilot/node 보존·관련 **99 수집/실행/통과**다.
이번 전체 수집/실행0·fresh /tmp PG 종료/제거·보존35DB0·source1448/SQL·lock/native/원본·동결/history 유지다.
다음 이번 scope/같은 Draft의 placement/RuntimeClass/실제 Pod UID/full wire/startup→승인 한 node checked 전환·원복→GPU/독립 반환/기존 비영 정산이다.
같은 P1 멀티노드→P2/P3/RC·첫 배포판 미완료·같은 승인 반복0이다.

## v0.508 이력 — 예약 없는 공식 사용자 배치 검사

[상태](docs/design/status.md)/[설계·명령](docs/design/serving-placement-check-v0508.md)/[검증](docs/evidence/serving-placement-check-v0508-2026-10-11.json).
placement-check API/CLI/client는 기존 승인·권한·참조를 예약 없이 검사·새 권위/회계/필수 gate0이다.
실제 동일 Draft1/정책2·과거 scope2 Absent·중앙 READ ONLY/회계0·NVIDIA 장치 metadata2 확인·actual GPU/정산 수용 아님이다.
관련7파일130 실제 통과·신규22·fresh /tmp PG 종료/제거·전체14,546/531파일 수집만·보존35DB0이다.
다음 동일 사용자/원문과 fresh 실제 scope/placement/Pod UID/full wire→완전한 startup/whole/current source/승인 한 node checked 전환·원복이다.
같은 P1 실제 GPU/독립 반환/기존 비영 정산·멀티노드→P2/P3/RC·첫 배포판 미완료·Unknown 강제 해제0이다.

## v0.507 이력 — 실제 사용자 이미지·정책·Draft 입력 연결

[상태](docs/design/status.md)/[설계](docs/design/user-serving-offline-inputs-v0507.md)/[검증](docs/evidence/user-serving-offline-inputs-v0507-2026-10-11.json).
기존 전체 OCI/planner/정상 API·CLI·CAS/멱등/감사로 실제 amd64/arm64 이미지 원문·같은 사용자 Draft를 연결했다.
관련7파일230 실제 통과·신규35·전체14,524/530파일 수집만·fresh /tmp PG 종료/제거·보존35DB0이다.
실제 정책 CAS1→2/Draft revision1·예약/dispatch/GPU/정산0·node 전환/완전한 native startup는 미완료다.
다음 동일 Draft/이미지→정상 scope/placement/LWS·실제 Pod UID/full wire→완전한 startup/공식 공급/current source/승인된 한 node checked 전환·조건부 원복이다.
이후 실제 GPU/반환/LWS 비영 정산·멀티노드→같은 P2/P3/RC·최종 전체 회귀·첫 배포판 미완료다.

## v0.483 이력 — 전체 runtime 신규 offline 공급·기존 pilot 보존

[상태](docs/design/status.md)/[설계](docs/design/runtime-whole-artifacts-v0483.md)/[검증](docs/evidence/runtime-whole-artifacts-v0483-2026-10-09.json).
신규 capsule v6/pair v3로 전체 package 원문/data와 native 입력을 빌드·공급 전후 대조·과거8-module 계약 유지다.
관련9파일 **317 수집/실행/통과**(신규38·최종 고정 source·28.02초·fail/error/skip0·기존 경고2)다.
실제 offline amd64/arm64 ELF6·현재 wheel7·amd64 v6 capsule46파일·payload683/native38·dependency31·불변 로컬 stage·새 wheel-only CLI27을 검증했다.
전체517파일 **14,024 수집만/전수 실행0**·이번 Go race/installed node pytest/DB 시험0·새 /tmp PG parent empty다.
실제 node 설치/whole route/GPU/정산 수용 아님·기존 pilot/독립 설치/Unknown·중앙 회계 보존이다.
다음 arm64 capsule→fresh target/승인 대조·설치/readback→actual route/GPU/LWS 정산·멀티노드→same P2/P3/RC·전체 회귀다.
선택 기능/목표 축소/근거 없는 완료율·완성 날짜 확정 없음·첫 배포판 미완료다.

## v0.482 이력 — 원래 두 runtime 이벤트 feed·현재성·동시 Stop 연결

[상태](docs/design/status.md)/[설계](docs/design/runtime-kubelet-events-v0482.md)/[검증](docs/evidence/runtime-kubelet-events-v0482-2026-10-09.json).
GetContainerEvents→원래 primary/same owner/scoped socket·기존 current/Owned read·GPCRID05다.
짧은 IPC·bounded queue·원래 bytes/신원/late 권한·양쪽 종료/취소/재시작·동시 Stop·fallback/새 회계0이다.
ordinary16MiB/scoped32KiB·legacy 계약/원래 primary·기존 pilot/독립 설치/Unknown 보존이다.
관련27파일 **897 수집/실행/통과**(신규44=정책28/연결15/Owned1·단일 최종 source·696.32초·fail/error/skip0·기존 deprecation 경고2)다.
포함 Go race35(helper1)/101·신규3/15·2패키지·Python 수에 미가산·amd64/arm64 offline compile만이다.
전체516파일 **13,986 수집만/전수 실행0**·installed node pytest/DB 시험0·새 /tmp PG parent empty다.
이번 소스 미배포·실제 cluster/GPU/DB 접촉0·whole-route/actual GPU/비영 정산 수용은 잔여다.
다음 current inventory/pair/capsule/tamper→actual route/GPU·LWS 정산·멀티노드→same P2 설치/사용자/복구·P3/RC·전체 회귀다.
선택 기능/목표 축소/근거 없는 완료율·완성 날짜 확정 없음·첫 배포판 미완료다.

## v0.481 이력 — 공통 상태·통계·metrics·이미지 조회 연결

[상태](docs/design/status.md)/[설계](docs/design/runtime-kubelet-unary-v0481.md)/[검증](docs/evidence/runtime-kubelet-unary-v0481-2026-10-09.json).
기존 원래 primary/same Python owner/query/Owned로 공통 unary9·exact stats2를 연결했다.
health AND·원래 attributes/샘플/descriptor·config-ID→검증 ref·공통 이미지 충돌/late 권한 심사·fallback0이다.
GPCRID04·기존 인덱스/strict 생성/descriptor 유지·새 권위/회계0·기존 pilot/독립 설치/Unknown 보존이다.
관련25파일 **853 수집/실행/통과**(신규94=정책65/연결29·단일 최종 source·638.79초·fail/error/skip0)다.
포함 Go race32(helper1)/86·신규1/9·2패키지·Python 수에 미가산·amd64/arm64 offline compile만이다.
전체514파일 **13,942 수집만/전수 실행0**·installed node pytest/DB 시험0·새 /tmp PG parent empty다.
이번 소스 미배포·cluster/GPU/DB 접촉0·whole-route/actual GPU/비영 정산 수용은 잔여다.
다음 장기 이벤트·취소/철회/동시 Stop→current inventory/pair/capsule→actual route/GPU·LWS 정산·멀티노드→same P2/P3/RC·전체 회귀다.
선택 기능/목표 축소/근거 없는 완료율·날짜 확정 없음·첫 배포판 미완료다.

## v0.480 이력 — 원래 primary와 같은 owner의 공통 목록·현재성 통합

[상태](docs/design/status.md)/[설계](docs/design/runtime-kubelet-views-v0480.md)/[검증](docs/evidence/runtime-kubelet-views-v0480-2026-10-09.json).
sandbox/container/image 공통 목록을 기존 query/Owned·same Python owner·원래 primary FD에 연결했다.
GPCRID03/same nonce 두 단계·metadata 보류·충돌/필터/short-ID/이미지 alias·최종 current 검사·교착 보정이다.
새 source/회계/primary fallback/재연결0·기존 pilot/독립 설치/Unknown·ordinary16MiB/scoped32KiB 승인 유지다.
관련 **759 수집/실행/통과**(신규56·단일 최종 source·fail/error/skip0)·포함 Go race31(helper1)/77 미가산이다.
전체512파일 **13,848 수집만/전수 실행0**·installed node pytest/DB/cluster 접촉0·이번 코드 미배포다.
common Status/stats/metrics/events·whole-route/actual GPU·비영 정산 수용은 잔여·실제 primary 활성화0이다.
다음 공통 나머지 view/stream·경쟁/철회→current inventory/pair/capsule→actual route/GPU·LWS 정산·멀티노드→same P2/P3/RC·전체 회귀다.
목표 축소/선택 기능/근거 없는 완료율·날짜 확정 없음·첫 배포판 미완료다.

## v0.479 이력 — 같은 owner의 whole CRI 전송과 원래 primary FD 연결

[상태](docs/design/status.md)/[설계](docs/design/runtime-kubelet-routed-v0479.md)/[검증](docs/evidence/runtime-kubelet-routed-v0479-2026-10-09.json).
명시 Go mode/CLI v3·sealed frontend→같은 Python owner 분류·기존 scoped/current/Owned 또는 원래 primary FD를 연결했다.
일반16MiB 분할/최초 원문·scoped32KiB 승인 유지·유실/거절의 fallback·재연결·새 회계0이다.
관련 **703 수집/실행/통과**(신규46·단일 최종 source·fail/error/skip0)·포함 Go race29(helper1)/73 미가산이다.
전체510파일 **13,792 수집만/전수 실행0**·installed node pytest/DB/cluster 접촉0·이번 코드 미배포다.
현재 merge는 명시 거절·whole-route/actual GPU·비영 정산 수용 아님·기존 pilot/독립 설치/Unknown 보존이다.
다음 공통 view/충돌/실패·재시작→current release inventory/pair/capsule→actual route/GPU·사용자 LWS 정산·멀티노드→same P2/P3/RC·전체 회귀다.
목표 축소/선택 기능/완료율·날짜 확정 없음·첫 배포판 미완료다.

## v0.478 이력 — 원래 member domain 분류와 기존 scoped 호출 연결

[상태](docs/design/status.md)/[설계](docs/design/runtime-kubelet-domains-v0478.md)/[검증](docs/evidence/runtime-kubelet-domains-v0478-2026-10-09.json).
기존 pilot 보존·독립 설치457/schema062·image455/node471 유지·이번 코드 미배포다.
원래 signed member/검증 image identity→CRI35 primary/scoped/merge·Unknown/응답 유실/short-ID 보호·동일 ingress→기존 current/Owned 정리다.
새 source/registry/권위/journal/회계 없음·primary fallback0·일반 원문/기존 scoped 승인 보존이다.
관련 **657 수집/실행/통과**(신규158·단일 최종 source·fail/error/skip0)·포함 Go race25(helper1)/61 미가산이다.
전체507파일 **13,746 수집만/전수 실행0**·installed node pytest/DB/cluster 접촉0·actual GPU/정산 수용 아님이다.
다음 기존 Go→같은 원래 Python owner IPC/primary FD·공통 view/충돌/실패·재시작→actual route/GPU·사용자 LWS 비영 기존 중앙 정산·멀티노드→same P2/P3/RC·전체 회귀다.
독립 신규 설치 기준 승인 적용·기존 pilot/Unknown/목표 유지·선택 기능/완료율·날짜 확정 없음·첫 배포판 미완료다.

## v0.459 이력 — 새 사용자 scope 실제 생성·제한 권한·worker 재시작

[설계](docs/design/runtime-independent-scope-v0459.md)/[검증](docs/evidence/runtime-independent-scope-v0459-2026-10-08.json).
기존 설치457에 공식 CLI/owner command로 격리 namespace·quota/default-deny·SA/RBAC·Volcano Queue11개를 생성했다. Ready revision3·각 UID/owner/spec를 actual 대조했다.
일반 사용자 관리자403·stale CAS412·same key plan/apply replay와 실제 scope-worker 재시작 뒤 current Ready를 확인했다. 실제 제한 SA2/native SSR·SSAR15개도 수용했다.
제품 SA에 광역 create를 주거나 kubeconfig를 Pod에 복사하지 않았다. 기존 pilot/source437/Unknown/원문 보존·임시 relay/proxy 종료다.
구현/시험 변경0·관련 **65 수집/실행/통과**·전체/installed 실행0이다. 다음 signed first host bootstrap/pre-pin/native v3와 이 scope/출처 연결→사용자 LWS 실제 GPU·비영 중앙 정산/멀티노드→same P2/P3/RC다. 첫 배포판 미완료다.

## v0.458 이력 — 새 설치의 네 독립 출처 실제 공급·등록

[설계](docs/design/runtime-independent-sources-v0458.md)/[검증](docs/evidence/runtime-independent-sources-v0458-2026-10-08.json).
새 설치에 allocation/fence/deadline/physical 네 출처를 기존 installed CLI로 공급·등록하고 동일 요청 재전송·FIRST·current reopen을 actual 검증했다.
독립 키/토큰/신원4·중앙 등록/불변 이력/감사/멱등 각4·중복0·원문/ACK0이다. 등록은 실제 GPU 권위나 반환 증거가 아니다.
기존 pilot/source437/Unknown 예약·hold1 보존·임시 Pod/정책 UID 정리 완료·source/key/outbox 보존이다. 구현/시험 변경0·기존 관련 **348 수집/실행/통과**다.
이번 전체 수집/실행0·직전12,908은 수집만이다. 다음 새 사용자 LWS/current scope·원래 pre-pin/native→actual GPU/비영 중앙 정산·멀티노드→같은 설치 P2/P3/RC다. 첫 배포판 미완료다.

## v0.457 이력 — 승인된 독립 신규 설치의 실제 기초 수용

[설계](docs/design/runtime-independent-install-v0457.md)/[검증](docs/evidence/runtime-independent-install-v0457-2026-10-08.json).
기존 pilot/Unknown을 보존한 독립 신규 설치 수용으로 기준 변경을 승인받았다. same-install은 새 설치 안에서 P1→P2→P3를 연결한다.
새 namespace/DB·archive PVC·OIDC·공식 migrate→DB-owner bootstrap→check·API/worker3 Ready·TLS200·실제 운영자/사용자 `gpuctl whoami`를 확인했다.
renderer release/label 바인딩과 administrative projected identity를 보정했다. 기존 중앙 회계·권한 경계/SQL/lock/package 불변이다.
신규12·관련4파일 **143 수집/실행/통과**·전체482파일12,908은 **수집만**이다. 최초 migration 실패/보정 Job 성공·scope worker restart1을 숨기지 않는다.
기존 자원8개/중앙 RO 전후 집계 동일·Unknown 예약/hold1 유지다. 다음 새 설치의 실제 authority/GPU/LWS 비영 정산→전체 P2 여정→P3/RC·최종 회귀다. 첫 배포판 미완료다.

## v0.456 이력 — 실제 복구 gate 판정

[설계](docs/design/runtime-original-unknown-gate-v0456.md)/[검증](docs/evidence/runtime-original-unknown-gate-v0456-2026-10-08.json).
제품454/API·worker/node455 유지·현재 두 노드/제품6Pod 정상이다. 이번은 actual RO 진단·기존 회귀·문서 증분이며 구현/재배포0이다.
원래 CPU Unknown의 중앙 allocation/release/usage·정산 입력0·Credit guard409다. 추가 host 승인이나 Pending/API 부재로 해제하지 않는다.
기존 관련4 수집/실행/통과·새 /tmp PG/합성 LWS·전체/installed 실행0이다. 직전12,896은 이전 전체 수집만이다.
다음 원래 적격 원문/provenance 확보→기존 정상 복구/actual GPU·LWS 정산→same P2→P3/RC다. 입력 없이 배포/권한 확인을 반복하지 않는다. 첫 배포판 미완료다.

## v0.455 이력 — 최신 API/worker·노드의 같은 pilot 실제 배포

[설계](docs/design/runtime-current-pilot-rollout-v0455.md)/[검증](docs/evidence/runtime-current-pilot-rollout-v0455-2026-10-08.json).
기준 `19378c2`/제품454/schema062. 실제 API·worker3개 image455 Ready·정상 CAS/멱등 검증·노드663 payload/27 CLI 설치와 UID 정리를 완료했다.
최신 중앙 receipt endpoint 무자격401/불완전422·TLS200·원문/키/outbox 보존을 확인했다. byte/CPU smoke는 GPU 권위나 비영 정산 수용이 아니다.
신규10·관련13파일 source/새 prefix 각각384 수집/실행/통과다. 전체12,896은 수집만이다. Unknown 예약/hold1·적격0·usage/ledger0 유지다.
다음 original 증거/정상 복구/current 적격→actual v3/root/GPU/LWS 정산·claim/멀티노드→same P2→P3/RC다. 첫 배포판 미완료다.

## v0.454 이력 — 기존 S1·원래 claim 정상 lifecycle

[설계](docs/design/runtime-gpu-claim-release-v0454.md)/[검증](docs/evidence/runtime-gpu-claim-release-v0454-2026-10-08.json).
기존 중앙 수용 읽기·original native/독립 원문을 S1 intent→현재성 재검사→claim CAS→result에 연결했다. 새 회계·Unknown 해제·GPU 물리 반환 추정 없음이다.
신규31·관련27파일776의 최종 양쪽 실제 결과는 검증 JSON이다. 전체12,886은 수집만이다. 실제 GPU/중앙 E2E와 TEST를 구분한다.
다음 same-target actual P1/root/GPU/LWS 비영 정산·claim 수용·멀티노드→same P2 공식 여정→P3/RC다. 첫 배포판 미완료다.

## v0.453 이력 — 중앙 정산 수용 receipt·원래 실행 바인딩

[설계](docs/design/runtime-settlement-receipt-v0453.md)/[검증](docs/evidence/runtime-settlement-receipt-v0453-2026-10-08.json).
기존 bridge 검증·원장/Credit을 재사용한 operator-only 읽기 API와 agent reader를 구현했다. 새 회계/SQL/source/key 없음이다.
원래 allocation/현재 source·head·reviewer·nonce와 닫힌 응답을 대조하며 native CEILING 여섯 bit는 모두 false다. receipt만으로 claim을 해제하지 않는다.
신규86·고정1,366·관련21파일516 case의 최종 source/새 prefix 결과는 검증 JSON을 따른다. 전체12,855는 수집만이다.
다음 S1/journal intent/result·원래 claim CAS·실패/경쟁/재시작 복구→actual GPU/LWS 비영 정산·멀티노드→same P2/P3다. 첫 배포판 미완료다.

## v0.452 이력 — 최신 offline node 설치·현재 중앙 적격

[설계](docs/design/runtime-offline-node-current-v0452.md)/[검증](docs/evidence/runtime-offline-node-current-v0452-2026-10-08.json).
최신 고정 소스의 공식 capsule을 같은 pilot 노드에 설치하고 659 payload/27 CLI·세 observer 모듈 해시를 확인했다.
임시 Pod는 UID 조건부 정리했고 기존 source/key/outbox/S1·새 설치물은 보존했다. API/worker435는 변경하지 않았다.
현재 두 노드·API는 정상이며 Unknown 예약/hold1씩·적격 group0·usage/ledger0이다. 권한 고장이나 GPU 반환 수용으로 해석하지 않는다.
신규 pytest 실행0·직전 동일 소스 source/새 prefix 각각1,064 통과/전체12,769 수집만은 이전 증거다.
다음 원래 Unknown 증거/정상 복구·현재 중앙 적격→v3 실제 집행/GPU 전체 반환·비영 정산→same P2/P3다. 첫 배포판 미완료다.

## v0.451 이력 — original observer의 기존 배치·session 종료 검사

[현재 상태](docs/design/status.md)/[설계](docs/design/runtime-gpu-observer-boundary-v0451.md)/[검증](docs/evidence/runtime-gpu-observer-boundary-v0451-2026-10-08.json).
새 observer/root 예외 없이 기존 pre-pin SELF 배치를 driver에 연결했다. session 외부의 private FD/VMA·불확실 종료를 deny한다.
신규29·관련28파일 source/새 offline prefix 각각 **1,064 수집/실행/통과**다. 전체12,769은 수집만이다.
같은 실제 pilot의 최신 SELF FD/VMA reader가 성공했다. 실제 root device 접근/GPU 반환·정산·P2/P3/첫 배포판 수용은 아니다.
다음 공식 v3 배치/현재 중앙 적격·독립 source·actual root/member 집행→GPU 전체 반환·비영 중앙 정산이다. 동일 승인 재질문/Unknown 우회 없음이다.

## v0.450 이력 — original ALL driver·독립 physical 원문·세 source 배선

[현재 상태](docs/design/status.md)/[설계](docs/design/runtime-gpu-physical-fact-v0450.md)/[검증](docs/evidence/runtime-gpu-physical-fact-v0450-2026-10-08.json).
기존 original creator·kernel end·독립 source를 signed journal/outbox/head/ACK·중앙 경로에 연결했다. v3 시작은 원래 Open 뒤 세 issuer를 묶는다.
신규90·관련27파일 source/새 offline prefix 각각 **1,035 수집/실행/통과**·fail/error/skip0이다. 전체12,740은 수집만이다.
실제 현재 pilot 신원/API/exec 권한은 읽기 전용 재확인했지만 실제 반환·정산·P2/P3/RC/첫 배포판은 미수용이다.
다음은 original observer의 root device 접근·수명 경계 구현/시험→공식 실제 집행·GPU 반환/중앙 정산이다. 동일 승인 재질문/Unknown 우회 없음이다.

## v0.449 이력 — GPU FD close 뒤 VMA 검사

[현재 상태](docs/design/status.md)/[설계](docs/design/runtime-gpu-mappings-v0449.md)/[검증](docs/evidence/runtime-gpu-mappings-v0449-2026-10-08.json).
기존 GPU admission/end에 모든 task의 실제 file-backed mapping rdev 검사를 연결했다. unreadable/경쟁/누락은 반환이 아니다.
같은 TITAN RTX/driver610.43.02의 ALL 조회와 VMA metadata 검사를 실제 확인했다. H200 없이 해당 경로를 진행할 수 있다.
신규62·관련 source/새 offline prefix 각각667 수집/실행/통과다. 전체12,650은 수집만이다.
실제 물리 반환·LWS 비영 정산·공식 최신 배포·P2/P3/RC는 미수용이며 첫 배포판은 미완료다.
다음은 original driver ALL inventory·독립 physical-release issuer→공식 설치/실제 GPU와 중앙 정산 수용이다.

## v0.448 이력 — original GPU 인프라·kernel/FD 호환성 연결

[설계](docs/design/runtime-gpu-infrastructure-v0448.md)/[검증](docs/evidence/runtime-gpu-infrastructure-v0448-2026-10-08.json).
기준 `75e242ef5c9d8df7033934f7dd366e0a2e7f00f7`/개발448/schema062.
명시 original GPU 인프라를 trusted host 실행·kernel policy·admission/end FD census·기존 signed journal에 연결했다.
device plugin/DCGM/persistence의 같은 pidfd·cgroup/ELF FD, Pod/container/image/DaemonSet UID 또는 PID1 invocation을 대조한다.
원래 creator metadata slot CAS·I/O 전후 current 권한/신원·서비스 교체/철회/FD 이동/재시작 실패를 유지한다.
root/name/PID wildcard·자식/descendant·추가 minor·인프라 mknod 허용은 없다. generic shim64MiB/legacy policy는 보존했다.
kernel TGID/cgroup/rdev branch만으로 완전한 process 수명·driver 반환을 증명하지 않는다. 더 강한 신원 검사는 원래 held custody가 담당한다.
신규126(새 infrastructure113+기존 journal13)·고정1,350·관련41파일 source/새 prefix 각각 **1,984 수집/실행/통과**·fail/error/skip0이다.
원래7 Popen씩 terminal과 비중복 case ID를 대조했다. 7제품31의존성 offline wheel·TEST bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,186/mypy577·전체473파일 **12,588은 수집만**·최종 전체 회귀 실행0이다. 예비 실패/format 전 cohort는 합산하지 않는다.
실제 같은 workstation1/helper/boot/exec 권한과 세 관리 process·Pod/서비스 원래 신원을 재확인했다.
Linux6.8에서66 instructions 미부착 BPF load 성공→FD close다. managed parent 부재로 verifier 전용 TEST ancestor를 썼다.
actual kernel 임시 load1이며 완전한 read-only/커널 작업0은 아니다. root/member attach0·노드/서비스/자격/DB 변경0이다.
actual allocation/fence/deadline/물리 반환·LWS 비영 정산·공식 최신 배포는 미수용이다. 제품435/node436은 보존 이력이다.
SQL/lock63·원본11/동결45/native62/history·직전447 private31 보존·보존35DB 접촉0·Unknown/Credit/quota/slot 변경0이다.
다음 P1-O3는 공식 trusted installation/current 중앙 적격·실제 root/member enforcement와 독립 driver 모든 context/VMA·부분/종료 후 반환 생산자다.
이어 같은 actual LWS/GPU 전체 반환·비영 중앙 정산·멀티노드→같은 P2 offline TLS/split DB/migrate-owner-bootstrap-check/API·CLI·worker→P3 운영/복구/RC·최종 전체 회귀다.
완료한 compatibility/FD 출처/로컬 deadline·fence·committed raw 복구를 반복하지 않는다. 첫 배포판 미완료·같은 승인 재질문/NET 확대/SQL·timeout 해제/새 tenant 우회 없음이다.

## v0.447 이력 — actual GPU 인프라 FD 출처·필수 호환성 보정

[설계](docs/design/runtime-gpu-system-holder-provenance-v0447.md)/[검증](docs/evidence/runtime-gpu-system-holder-provenance-v0447-2026-10-08.json).
기준/제품 소스 `78035b655151ba7fc86ef82e82fee89ca235a029`/개발447/schema062·actual 제품435/node436은 보존 이력이다.
446 구현 뒤 같은 승인된 기존 workstation1/helper/RO host와 Kubernetes 선택 메타데이터를 읽었다. 신규 node exec2·서비스/정책/DB 변경0이다.
보호 FD 보유자3: NVIDIA device plugin·DCGM exporter·host `nvidia-persistenced`다. executable SHA/원래 start ticks/cgroup을 재대조했다.
앞2개는 current Pod UID→container ID/image digest→original DaemonSet UID, 뒤1개는 systemd MainPID/InvocationID/cgroup/active와 연결됐다.
task2,306·FD stat50,085·thread FD 참조386·race1·unreadable0이다. shared FD 중복이며 unique FD/GPU 작업386개가 아니다.
선별 NVIDIA VMA metadata0도 driver context/allocation/물리 반환 증명은 아니다. args/environ/FD 내용/Secret/DB는 열지 않았다.
현재 권한/노드 문제가 아니라 **정상 GPU 인프라와 전역 protected FD=0/root deny 계약의 호환성**을 실제로 식별했다.
현재 신원은 미래 trust/lifetime 권위가 아니다. PID/root/name whitelist·서비스 정지·root/member policy 완화·Unknown 변경은 하지 않았다.
필수 다음 P1-O3는 exact original 인프라 참여/현재 권한/lifetime·재시작/철회 실패 계약의 구현·시험, driver 모든 context/VMA·부분 반환 생산자다.
완료한 FD 출처 점검·deadline/fence 로컬 생산자·committed raw 복구를 반복하지 않는다. 공식 설치/중앙 적격→actual same LWS/GPU/전체 반환/비영 정산·멀티노드→P2/P3/RC다.
제품1,346 source hash 불변·447 신규 관련/전체 시험 실행0이다. 직전446 source/새 prefix 각각1,000 통과·전체12,462 수집만은 보존한 이전 시험이다.
447은 actual 증거/문서 증분이며 문서·OpenAPI·링크·원문 hash·비밀 미노출을 검증한다. SQL/lock63·원본11/동결45/native62/history·v446 private83 유지다.
host/resource/credential/권한/Unknown/Credit/quota/slot 변경·DB 접속/보존35DB 접촉·actual 배포/authority/물리 반환/정산 수용0·첫 배포판 미완료다.
동일 승인 범위 재질문/NET 확대·임의 whitelist/foreign kill·SQL/timeout·새 tenant/project 우회 없이 기존 중앙 회계/CAS/멱등/불변 이력/원자 감사 유지다.

## v0.446 이력 — original live launch-fence 사실·actual 읽기 전용 출처 점검

[설계](docs/design/runtime-gpu-fence-fact-v0446.md)/[검증](docs/evidence/runtime-gpu-fence-fact-v0446-2026-10-08.json).
기준 `eacbd75a436ca857852d91154a57d208b08c2429`/개발446/schema062·actual 제품435/node436은 보존 이력이다.
원래 Closed allocation·retained claim·root/member deny·PID1 deadline과 현재 protected FD census를 독립 source 원문에 연결했다.
deadline/fence 두 concrete class만 공유 private journal→기존 outbox/lookup-before-retry/ACK를 사용한다. generic provider/새 회계기 없음이다.
현재 권한/등록/ownership/descriptor/kernel을 native·remote I/O 뒤 다시 확인한다. safe census churn은 허용하고 마지막 새 census를 기록한다.
fence ID는 원래 allocation/generation/kernel의 안정적 digest이며 시각은 현재 관측이다. live 정상 Close·deadline 전만 fresh 발행한다.
committed raw 복구·same creator source 재열기는 새 census/시각/regrant 없이 동일 원문만 재전송한다. deadline 기존 계약은 유지한다.
신규36·고정1,346·관련23파일 source/새 offline prefix 각각 **1,000 수집/실행/통과**·fail/error/skip0이다.
원래4 Popen씩 terminal·551.208/516.378초·raw ID997/기존 import-time UUID3 정규화 후1,000 동일·차이 원문 보존이다.
7제품31의존성 offline wheel·제품 module385는 새 prefix다. TEST 의존성/scripts bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,182/mypy574·전체472파일 **12,462는 수집만**·최종 전체 회귀 실행0(관련1,000 별도)이다.
실제 로컬 signed SQLite/outbox/경쟁/fork/mTLS와 새 /tmp PG API ACK/철회를 시험했다. root PID1/GPU/kernel/BPF 양성은 TEST다.
actual scope/현재 두 노드·helper 신원/exec 권한을 읽기 전용 확인하고 기존 workstation1 helper에서 host 명령2개를 실행했다.
task2,308·FD stat50,427·보호 FD 참조386(195:286/238:100)이 선언 parent 밖에 있다. 스레드별 shared FD 중복이므로 작업/프로세스386개가 아니다.
race1·unreadable0·FD 내용/args/environ/Secret 미열람·driver context/VMA/holder 출처·서비스 수명은 미검증이다.
host/resource/credential/DB/Unknown/Credit/quota/slot 변경0·DB 접속/보존35DB 접촉0·actual 배포/authority/물리 반환/정산 수용0이다.
SQL/lock63·원본11/동결45/native62/history·v445 private82를 대조했다. actual 원래44/root mount/partial 자료도 보존한다.
다음 P1-O3 **실제 FD holder 출처·소유권/명시 trusted 서비스 수명**→physical-release 모든 context/VMA·부분 반환/종료 후 독립 사실·공식 설치/중앙 적격이다.
이어 공식 최신 rollout→same LWS/GPU/전체 반환/비영 중앙 정산·멀티노드→same P2/P3/RC·최종 전체 회귀다.
첫 배포판 미완료·현재 권한/CAS/멱등/불변 이력/원자 감사 유지·동일 host 승인 재질문/NET 확대·임의 whitelist/foreign kill·SQL/timeout·새 tenant 우회 없음이다.

## v0.445 이력 — original GPU deadline 사실·기존 독립 source

[설계](docs/design/runtime-gpu-deadline-fact-v0445.md)/[검증](docs/evidence/runtime-gpu-deadline-fact-v0445-2026-10-08.json).
기준 `bb65ab87c32c21a4a5cd7eb28f9dd21ad7d73dbb`/개발445/schema062·actual 제품435/node436은 보존 이력이다.
다른 source ID/principal/key의 기존 release source로 original root PID1/held GPU timer의 현재 deadline 사실을 발행한다.
현재 권한·등록·original boot/creator/claim/kernel/OS readback을 native/HTTP 뒤 다시 확인한다. 새 launch window와 구분하고 절대 deadline은 유지한다.
signed journal→기존 release outbox/lookup-before-retry/ACK다. committed raw 복구와 same creator source 재시작에는 새 deadline sample/시각이 없다.
fresh positive는 deadline 전의 원래 armed kernel만 지원한다. 종료된 kernel/whole-owner 유실·부재를 긍정 사실로 만들지 않는다.
신규39·고정1,342·관련20파일 source/새 offline prefix 각각 **875 수집/실행/통과**·fail/error/skip0이다.
원래4 Popen씩 terminal·460.227/472.124초·raw ID872/기존 import-time UUID3 정규화 후875 동일·원래 차이 보존이다.
7제품31의존성 offline wheel·제품 module382는 새 prefix다. TEST 의존성/scripts bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,178/mypy571·전체471파일 **12,426은 수집만**·최종 전체 회귀 실행0(관련875 별도)이다.
로컬 signed SQLite/outbox/경쟁/fork/mTLS와 새 /tmp PG의 실제 API ACK·등록 철회를 시험했다. root PID1/GPU/kernel/BPF 양성은 TEST다.
예비 fixture cleanup/API group FK/mTLS 호출을 교정했다. 원래 예비와 예비 source 고정 기록은 보존하고 최종 수에 합산하지 않는다.
actual cluster/host/resource/credential/DB 연결·변경0·Unknown/Credit/quota/slot 변경0·보존35DB 접촉0·445 actual 배포0이다.
SQL/lock63·원본11/동결45/native62/history·v444 private72를 대조했다. deadline ACK는 실제 fence/물리 반환/정산 수용이 아니다.
다음 P1-O3 original launch-fence/physical-release producer·종료 후 독립 사실·공식 설치 연결/중앙 적격→actual same LWS/GPU/전체 반환/비영 정산·멀티노드→P2/P3/RC다.
첫 배포판 미완료·기존 중앙 usage/release/원장/Credit 재사용·동일 host 승인 재질문/NET 확대·SQL/timeout·새 tenant/project 우회 없음이다.

## v0.444 이력 — owner 유실 뒤 committed Close 원문 복구

[설계](docs/design/runtime-allocation-raw-recovery-v0444.md)/[검증](docs/evidence/runtime-allocation-raw-recovery-v0444-2026-10-08.json).
기준 `df85abbf12935d5924393ea78abf5aaf5f672e2b`/개발444/schema062·actual 제품435/node436은 보존 이력이다.
원래 bootstrap/public key·exclusive noncreating lock으로 native journal을 읽기 전용 검증한다.
이미 committed된 Close 원문만 원래 source/outbox에 복사하고 기존 publisher/lookup-before-retry/ACK/중앙 회계를 재사용한다.
미커밋 Close·owner/handle 부재·deadline으로 종료나 반환을 만들지 않는다. claim/Unknown/Credit/quota/slot 유지다.
신규33·고정1,339·관련19파일 source/새 offline prefix 각각 **651 수집/실행/통과**·fail/error/skip0이다.
원래4 Popen씩 terminal·699.566/690.991초·raw ID648/기존 import-time UUID3 정규화 후651 동일·원래 차이를 보존한다.
7제품31의존성 offline wheel·제품 module374는 새 prefix다. TEST 의존성/scripts bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,175/mypy569·전체470파일 **12,387은 수집만**·최종 전체 회귀 실행0(관련651 별도)이다.
예비 JSON text/bytes·bootstrap inode 검사와 ACK 기대 오류를 보정했다. 원래 예비9 중8통과/1실패·보정 tail7통과는 최종 수에 합산하지 않는다.
actual cluster/host/resource/credential/DB 연결·변경0·보존35DB 접촉0·444 actual 배포0이다.
SQL/lock63·원본11/동결45/native62/history·v443 private72를 대조했다. 실제 GPU 반환/fence/정산 수용은 아니다.
다음 P1-O3 독립 launch-fence/deadline/physical-release producer/원래 중앙 적격→공식 rollout/same LWS·GPU·전체 반환·비영 정산·멀티노드→P2/P3/RC다.
첫 배포판 미완료·동일 승인 host 조합 재질문/NET 확대·SQL/timeout·새 tenant/project 우회 없음이다.

**개발 인계:** [GPT-5.6-Sol High 상세 인계서](docs/handoff/sol-development/README.md)에서 전체 구조·현재 계약·구현 위치·남은 티켓·시험/환경 복구 안내를 읽는다. 기준 인계는 `bae0e6a` / v0.93 / schema053이고, 최신 구현은 status 상단과 `git log -1`을 따른다.

이력 개발 v0.443/schema062: [원래 pidfd·cgroup kernel 종료 복구](docs/design/runtime-gpu-allocation-retired-v0443.md).
같은 creator의 retained pidfd exit와 kernel inode unlink/Empty를 검증하며 기존 Close/outbox/회계를 재사용한다. claim/Credit은 해제하지 않는다.
신규68 포함 관련 source/새 offline prefix 각각693 수집/실행/통과·fail/error/skip0이다. 원래 terminal은 [검증](docs/evidence/runtime-gpu-allocation-retired-v0443-2026-10-08.json)이다.
전체12,354 수집만·actual 연결/배포0·제품435/node436은 직전 이력이다. 실제 GPU 반환/whole-owner handle 유실 복구는 남아 있다.
다음 original retained custody/독립 release→공식 최신 rollout/same LWS/GPU/전체 반환/비영 정산·멀티노드→P2/P3/RC다.
[최신 status](docs/design/status.md)를 따른다. 첫 배포판 미완료·동일 승인 범위 재질문 없음이다.

이력 개발 v0.442/schema062: [원래 GPU allocator 정상 종료](docs/design/runtime-gpu-allocation-close-v0442.md).
원래 live anchor/root BPF/member deny와 task/thread/FD를 현재 재검증하고 불변 Close를 기존 journal/outbox/head/ACK에 연결한다.
claim과 기존 중앙 회계를 유지하며 physical-return/fence/Credit 해제 권위는 만들지 않는다. 관련 source/새 prefix 각각593 수집/실행/통과·신규79는 포함이다.
원래 terminal·실패/오류/skip0·TEST 증거의 한계는 [검증](docs/evidence/runtime-gpu-allocation-close-v0442-2026-10-08.json)을 따른다.
전체12,286 수집만·actual 연결/배포0·제품435/node436은 직전 이력이다. deadline 이후/whole-owner 종료 recovery와 독립 release producer는 남아 있다.
다음 그 필수 P1-O3→공식 최신 rollout/same LWS/GPU/전체 반환/비영 정산·멀티노드→same P2/P3/RC·전체 회귀다.
[최신 status](docs/design/status.md)를 따른다. 첫 배포판 미완료·동일 승인 host 범위 재질문 없음이다.

이력 개발 v0.441/actual AMD node capsule436·제품 image435/schema062: [bounded LWS 중앙 정산 보정](docs/design/bounded-serving-metering-v0441.md).
현재 compiler의 임시 저장소·GPU0 표기를 기존 중앙 metering과 동일 자원 계약으로 검증한다. 정확 비교·기존 3 meter/원장/Credit은 유지한다.
신규71의 소스/새 offline prefix 시험이 통과했다. 관련 회귀 최종 결과는 [검증](docs/evidence/bounded-serving-metering-v0441-2026-10-08.json)을 따른다.
전체12,207은 수집만이다. actual GET/LIST와 원래 CPU 자료 대조만 수행했고441 실제 배포/권위/정산 수용은 아니다.
다음 원래 GPU allocation Close·독립 release producer→현재 중앙 적격/same 사용자 LWS/GPU/비영 정산·멀티노드→same P2/P3/RC다.
[최신 status](docs/design/status.md)를 따른다. 첫 배포판 미완료·기존 Unknown/hold 유지·동일 host 승인 재질문 없음이다.

이력 개발 v0.440/actual AMD node capsule436·제품 image435/schema062: [원래 allocation의 현재 관측](docs/design/runtime-gpu-allocation-observe-v0440.md).
같은 원래 GPU issuer의 live continuation·mTLS allocation-observe를 기존 journal/outbox/head/ACK에 연결했다. 새 할당/Close/반환/회계는 없다.
관련 source/새 offline prefix 각각398 수집/실행/통과·신규31·전체12,136은 수집만이다. 첫 배포판 미완료다.
actual RO에서 과거 Unknown은 GPU0 CPU pilot·동일 Pod1 Pending·권위 원문 없음임을 대조했다. 미실행/반환 증명은 아니다.
다음 원래 CPU Unknown의 member/집행 이력과 중앙 복구 적격 조건·별도 original GPU custody/독립 release→actual P1→same P2/P3/RC다.
[최신 status](docs/design/status.md)/[검증](docs/evidence/runtime-gpu-allocation-observe-v0440-2026-10-08.json)을 따른다.

이력 개발 v0.439/actual AMD node capsule436·제품 image435/schema062: [독립 release 원문의 FIRST·기존 이력 재개](docs/design/runtime-release-source-v0439.md).
기존 ReleaseOutbox/relay·공유 FIRST 엔진으로 existing-only/current·운영 status/flush CLI를 연결했다. metadata/ACK는 native 권위가 아니다.
관련 source/새 offline prefix 각각581 수집/실행/통과·신규186다. 전체12,105 수집만·첫 배포판 미완료다.
actual RO는 같은 tenant Unknown 노출1/eligible0·release source0·원래 key/source/S1/pin 보존이다. 새 실제 배포/권위/정산 수용0이다.
다음 원래 독립 issuer/custody/집행과 실행 증거의 공식 연결·중앙 심사→적격 signed custody/LWS→actual P1→same P2/P3/RC다.
[최신 status](docs/design/status.md)/[검증](docs/evidence/runtime-release-source-v0439-2026-10-08.json)을 따른다.

이력 개발 v0.438/actual AMD node capsule436·제품 image435/schema062: [독립 release source 자격 공급](docs/design/runtime-release-material-v0438.md).
같은 밀봉 material 엔진·기존 중앙 CAS/멱등·감사로 release 키/token/고정 요청을 공급한다. metadata는 native 권위가 아니다.
관련 source/새 offline prefix 각각369 수집/실행/통과·신규135다. 전체11,919 수집만·첫 배포판 미완료다.
actual RO에서 같은 tenant Unknown Credit 노출1/eligible group0·release source0·원래 source/S1/pin 보존을 확인했다.
다음 release existing-only/FIRST·원래 독립 집행/중앙 심사→적격 signed custody/LWS→actual P1→same P2/P3/RC다.
[최신 status](docs/design/status.md)/[검증](docs/evidence/runtime-release-material-v0438-2026-10-08.json)을 따른다.

이력 검증 v0.437/actual AMD node capsule436·제품 image435/schema062: [실제 source 등록·FIRST 연결](docs/design/runtime-allocation-first-pilot-v0437.md).
기존 공식 CLI·중앙 CAS/멱등·감사로 source1/등록1/멱등1/감사1을 수용했다. 재열기·중복 초기화 거절·미등록 자격401이다.
관련119 수집/실행/통과·전체11,784 수집만·이번 새 prefix 시험0이다. 빈 outbox와 metadata는 native 권위가 아니다.
임시 Pod/정책은 known UID로 정리했고 내구 key/token/원문·원래 S1/pin을 보존했다. Unknown/hold1씩은 그대로다.
다음 signed first/restore custody→적격 사용자 LWS→actual GPU/fence/전체 반환/중앙 정산·멀티노드→same P2/P3/RC다.
[최신 status](docs/design/status.md)/[검증](docs/evidence/runtime-allocation-first-pilot-v0437-2026-10-08.json)을 따른다. 첫 배포판은 미완료다.

이력 개발 v0.436/actual AMD node capsule436·제품 image435/schema062: [내구 source 자격 공급](docs/design/runtime-allocation-material-v0436.md).
기존 중앙 CAS/멱등·감사를 재사용해 키/token/고정 등록 요청과 FIRST를 연결했다. metadata는 GPU 권위가 아니다.
source/새 offline prefix 각각207 통과·신규79·전체11,784 수집만이다.
같은 승인 host 조합으로 새637payload 설치·모듈SHA/격리 CLI 조회·known UID 정리·기존 이력 보존을 확인했다.
actual source0·Unknown/hold1씩·GPU/정산·P2/P3/RC는 미완료다. 다음 원래 binding/material 등록/FIRST→signed custody/적격 LWS다.
[최신 status](docs/design/status.md)/[검증](docs/evidence/runtime-allocation-material-v0436-2026-10-08.json)을 따른다.

이력 개발 및 actual 제품 image v0.435/schema062: [최신 source 경로의 실제 pilot 배포](docs/design/runtime-source-pilot-rollout-v0435.md).
같은 API/worker4개를 기존 CAS/공유 release manifest로 갱신해 Ready/restart0·멱등 같은 UID를 확인했다.
non-release 설정/PVC·S1/history/pin을 보존하고 actual import/ref-content/CPU smoke0·등록 GET2 미등록 자격401을 검증했다.
관련 source/새 offline prefix 각각358/358·전체11,705는 수집만이다. node capsule433/source0·Unknown/hold1씩은 유지한다.
실제 source/custody/GPU/정산과 same P2/P3/RC는 미완료다. 다음 original 공급/FIRST/signed custody·적격 LWS→actual P1→P2/P3다.
[최신 status](docs/design/status.md)/[검증](docs/evidence/runtime-source-pilot-rollout-v0435-2026-10-08.json)을 따른다.

이력 개발 v0.434/schema062: [최초 source 공급과 인증 등록 조회](docs/design/runtime-allocation-source-install-v0434.md).
FIRST CLI가 기존 등록/키·중앙 현재 auth·원래 outbox를 재사용하며 기존/부분 이력과 existing-only loader를 보존한다.
관련 source/새 offline prefix 각각481/481·신규41·전체11,702는 수집만이다.
actual RO는 API350 새 route/custody 부재 확인이다. 실제 source/GPU/정산·DB/rollout0이다.
다음 같은 API 보정 배포·original 공급·signed custody/사용자 LWS→actual P1→same P2→P3/RC다.
[최신 status](docs/design/status.md)/[검증](docs/evidence/runtime-allocation-source-install-v0434-2026-10-08.json)을 따른다.

이력 개발 v0.433/schema062: [실행 TLS 보정과 실제 Rancher 연결](docs/design/runtime-execution-tls-v0433.md).
source/운영자/Kubernetes의 선택 literal TLS·Rancher proxy 경로를 연결했고 원래 TLS/권한/회계 경계는 유지한다.
관련 source/새 offline 설치본 각각366/366·신규54·전체11,661은 수집만이다.
actual 새635payload의 Rancher GET5·hostname/token 부재 거절·known UID 임시 대상 정리·네 S1/log/prefix 보존이다.
GPU/user LWS/반환/비영 정산은 미완료다. 다음 original source/session/signed custody 공급·적격 LWS→actual P1→same P2→P3/RC다.
[최신 status](docs/design/status.md)/[검증](docs/evidence/runtime-execution-tls-v0433-2026-10-08.json)을 따른다.

이력 개발 v0.432/schema062: [정식 host cgroup/TLS 환경과 실제 metadata 수용](docs/design/runtime-host-environment-v0432.md).
정식 host CLI actual 준비 응답/exit0·view 복원·Owned Exited0·token 부재 원래 parent job done을 검증했다.
임시 driver setns/DNS·hosts mount 없이 같은 승인 범위를 사용했고 원문/pin 보존·known UID 임시 Pod/정책 정리 완료다.
관련 source/새 offline 설치본 각각363/363·신규42·전체11,607은 수집만이다. GPU/LWS/반환/비영 정산 수용은 미완료다.
다음 적격 original source/session/custody/user LWS → actual P1 → same P2→P3/RC다.
[최신 status](docs/design/status.md)/[검증](docs/evidence/runtime-host-environment-v0432-2026-10-08.json)을 따른다.

이력 개발 v0.431/schema062: [canonical module entry와 실제 metadata 기동 수용](docs/design/runtime-canonical-bootstrap-v0431.md).
실제 -m/canonical class 중복을 수정했고 exact type/권한/CAS/중앙 회계 검사는 유지했다.
최종 source/새 offline 설치본 각각306/306·신규15·전체11,565는 수집만이다.
actual metadata 준비 응답/CLI exit0·Owned Exited0·Unknown false, S1/로그/pin 보존·known UID Pod/정책 정리 완료다.
GPU/LWS/fence/반환/비영 정산 수용은 미완료다. 다음 정식 entrypoint 환경과 적격 GPU 연결 → same P2→P3/RC다.
[최신 status](docs/design/status.md)/[검증](docs/evidence/runtime-canonical-bootstrap-v0431-2026-10-08.json)을 따른다.

이력 개발 v0.430/schema062: [metadata-only node parent 실제 종료와 닫힌 기동 진단](docs/design/runtime-node-parent-cleanup-v0430.md).
기존 S1/원래 PID1 job 엔진으로 GPU 참조 없는 exact empty parent만 정리하며 GPU cleanup 전제는 그대로다.
actual 원래 v429 parent StopUnit1/JobRemoved done·CLI exit0·새 S1 Unknown false, 새 daemon/GPU/정산0이다.
최신632 payload를 새 host leaf에 설치하고 임시 Pod만 known UID로 정리했다. 원문·이력·pin은 보존했다.
관련12파일 source/새7제품31의존성 prefix 각각372/372·신규44 양쪽 통과·전체11,550은 수집만이다.
정적/보호/history 통과·예비 실패 별도·API350/worker/DB rollout0이다. 최초 거절 원인은 소급 확정하지 않는다.
[검증](docs/evidence/runtime-node-parent-cleanup-v0430-2026-10-08.json)/[최신 status](docs/design/status.md)를 따른다.
다음 actual fresh bootstrap 단계 진단/정식 환경 계약 → 원래 적격 GPU/fence/반환/중앙 정산·멀티노드 → same P2→P3/RC다.
첫 배포판 미완료이며 동일 host 승인은 재질문하지 않는다.

이력 개발 v0.429/schema062: [payload-addressed 설치와 실제 host 최초 기동/Owned abort](docs/design/runtime-pilot-content-bootstrap-v0429.md).
capsule v4·전체 payload hash/고정128bit leaf·기존/부분 출력 거절로 현재 소스를 실제 새 host leaf에 설치했다.
실제 parent/creator/daemon은 Known, 이후 current 거절·CLI exit1·Owned daemon Exited0·새 S1 Unknown false다.
Ready/GPU/반환/정산은 미완료이며 원인 미확정이다. 임시 Pod/정책은 known UID로 정리하고 host S1/log/parent는 보존했다.
관련10파일 source/새7제품31의존성 prefix 각각401/401·신규26 양쪽 통과·전체11,506은 수집만이다.
631payload/module373·정적/보호/history 통과·예비 진단 보존·API350/DB/worker rollout0이다.
[검증](docs/evidence/runtime-pilot-content-bootstrap-v0429-2026-10-08.json)/[최신 status](docs/design/status.md)를 따른다.
다음 post-Known/current 원인 확정·metadata-only Owned 수명/정식 entrypoint → 적격 원래 GPU/fence/반환/정산·멀티노드
→ same P2→P3/RC/최종 전체 회귀다. 첫 배포판 미완료이며 같은 host 승인은 다시 묻지 않는다.

이력 개발 v0.428/schema062: [node 초기 기동과 observer/user 실행 조건 분리](docs/design/runtime-gpu-node-bootstrap-v0428.md).
명시 node-bootstrap/startup v4에서 기존 S1 엔진·현재 TLS/권한/UID/boot·token FD·원래 전송 신원을 재사용한다.
legacy CREATE·닫힌 live7을 채택하지 않고 생성 효과와 원래 응답/Owned 정리를 분리하며 중앙/native/회계 경계를 유지한다.
관련21파일 source/새7제품31의존성 prefix 각각703/703·신규64 양쪽 통과·전체11,480은 수집만이다.
631payload/module385·정적/보호/history 통과·초기 실패/진단 별도 보존이다.
actual 두 node/API350·host/pin을 RO 대조하고 최종 새 설치 제품의 실제 scope 검사를 통과했지만 host/GPU 기동은0이다.
[검증](docs/evidence/runtime-gpu-node-bootstrap-v0428-2026-10-08.json)/[최신 status](docs/design/status.md)를 따른다.
다음 같은 승인 pilot의 actual node 최초 기동·응답 유실/Owned 종료 → 적격 원래 source/custody·GPU/독립 fence/반환/정산·멀티노드
→ same P2→P3/RC/최종 전체 회귀다. 첫 배포판은 미완료이며 같은 host 승인은 다시 묻지 않는다.

이력 개발 v0.427/schema062: [원래 GPU host 실행의 명시적 기동](docs/design/runtime-gpu-host-execution-v0427.md).
닫힌 execution/startup 설정에서 원래 source·별도 운영자 자격·same owner/lease/service/native와 Sandbox→Create→Start RPC를 연결한다.
기존 metadata 명령은 유지하며 단일 시도·부분 보존·동일 worker 재시작·중앙/native/CRI/mount 검사와 Owned cleanup을 유지한다.
관련22파일 source/새 offline7제품31의존성 prefix 각각776/776·신규110 양쪽 통과·전체11,416은 수집만이다.
630payload/module387·정적/보호/history 통과·초기 실패/진단 보존이다. 실제 pilot scope는 RO 재확인했고 mutation/host exec/rollout0이다.
[검증](docs/evidence/runtime-gpu-host-execution-v0427-2026-10-08.json)/[최신 status](docs/design/status.md)를 따른다.
다음 같은 pilot의 원래 source/S1/custody·운영 입력을 명시 실행 CLI로 실제 수용 → actual GPU/독립 fence/반환/정산·멀티노드 → same P2→P3/RC다.
첫 배포판은 미완료이며 동일 host 승인은 다시 묻지 않는다. TEST 실행 연결을 actual GPU 수용으로 표시하지 않는다.

이력 개발 v0.426/schema062: [운영 설정에서 원래 allocation source를 재사용](docs/design/runtime-allocation-source-v0426.md).
기존 등록/키/pin/session/SQLite/transport를 새로 만들지 않고 같은 native head/signed bootstrap/기존 publisher에 공급한다.
원래 원문/ACK·경로 신원·connection cap·authority lease를 유지하며 source 열기 자체는 HTTP/실행 권위가 아니다.
관련14파일 source/새 offline7제품31의존성 prefix 각각418/418·신규62 양쪽 통과·전체11,306은 수집만이다.
629payload/module371·정적/보호/history 통과·예비/UUID raw 차이/cap 교정을 별도로 보존한다.
이번 actual 접촉/rollout/Unknown 변경0이며 첫 배포판은 미완료다.
[검증](docs/evidence/runtime-allocation-source-v0426-2026-10-08.json)/[최신 status](docs/design/status.md)를 따른다.
다음 전체 공식 기동 설정에서 원래 source/S1·signed custody·late mount/mapping·same CNI와 기존 service/원래 RPC를 묶는다.
이어 actual GPU/독립 fence/반환/정산·멀티노드 → same P2→P3/RC다. GPU CLI는 metadata-only이며 같은 host 승인은 다시 묻지 않는다.

이력 개발 v0.425/schema062: [동일 sandbox CNI를 원래 GPU handoff에 연결](docs/design/runtime-gpu-host-network-v0425.md).
기존 CNI·같은 accepted application graph의 CID/Pod/store hash를 대조해 경로를 late 공급한다.
원래 FD/준비 객체/current와 기존 native/signed custody를 유지하며 OCI path 자동 승인·새 CNI·회계기는 없다.
관련15파일 source/새 offline7제품31의존성 prefix 각각382/382·신규20 양쪽 통과·전체11,244는 수집만이다.
628payload/module365·정적/보호/history 통과다. 예비 실패·TEST dependency/peer import를 별도 기록했다.
이번 actual 접촉/rollout/Unknown 변경0이며 첫 배포판은 미완료다.
[검증](docs/evidence/runtime-gpu-host-network-v0425-2026-10-08.json)/[최신 status](docs/design/status.md)를 따른다.
다음 original source/S1·signed custody와 독립 승인된 late mount/mapping·same CNI를 공식 GPU startup에 공급한다.
이어 actual GPU/반환/정산·멀티노드 → same P2→P3/RC다. GPU startup CLI는 metadata-only이며 같은 host 승인은 다시 묻지 않는다.

이력 개발 v0.424/schema062: [원래 GPU shim 수신 OCI의 hash 확정](docs/design/runtime-gpu-host-oci-v0424.md).
정확한 원래 managed GPU creation/plan lease 안에서 수신 원문 hash를 확정하고 기존 의미적/current/권한 검사를 유지한다.
active RPC의 plan bind→동일 source/session head→기존 first claim/signed custody를 재사용하며 mount/netns 자동 승인은 없다.
관련11파일 source/새 offline7제품31의존성 prefix 각각341/341·신규21 양쪽 통과·전체11,224는 수집만이다.
628payload/module374·정적/보호/history 통과다. 예비 실패·TEST dependency/peer import를 별도 기록했다.
이번 actual 접촉/rollout/Unknown 변경0이다. GPU/정산·첫 배포판은 미완료다.
[검증](docs/evidence/runtime-gpu-host-oci-v0424-2026-10-08.json)/[최신 status](docs/design/status.md)를 따른다.
다음 original source/S1·signed custody와 독립 승인된 late mount/netns/mapping을 공식 GPU startup·CNI/native OS에 공급한다.
이어 actual GPU/반환/정산·멀티노드 → same P2→P3/RC다. GPU startup CLI는 metadata-only이며 같은 host 승인은 다시 묻지 않는다.

이력 개발 v0.423/schema062: [원래 source/session의 최종 GPU bundle head 연결](docs/design/runtime-gpu-host-head-v0423.md).
CID 이전 source 정책을 같은 원래 lease/native inputs·final OCI의 기존 head reader와 signed custody에 연결했다.
member/factory·원문/ACK는 보존하며 새 source/키/대체 journal/회계·실행/fence/반환 권위는 만들지 않는다.
관련13파일 source/새 offline7제품31의존성 prefix 각각468/468·신규32 양쪽 통과·전체11,203은 수집만이다.
628payload/module365·정적/보호/history 통과다. 예비 실패·UUID parameter raw ID 차이를 보존한다.
이번 actual 접촉/rollout/Unknown 변경0이다. GPU/정산·첫 배포판은 미완료다.
[검증](docs/evidence/runtime-gpu-host-head-v0423-2026-10-08.json)/[최신 status](docs/design/status.md)를 따른다.
다음 original source/S1·signed custody의 공식 GPU startup·CNI/native OS 연결 → actual GPU/반환/정산·멀티노드 → same P2→P3/RC다.
GPU startup CLI는 metadata-only이며 같은 승인 host 조합은 다시 묻지 않는다.

이력 개발 v0.422/schema062: [원래 GPU enrollment의 metadata 현재성](docs/design/runtime-gpu-host-metadata-v0422.md).
같은 service/lease·원래 plan/receipt에서 현재 중앙 권한·actual Pod graph를 검증하며 metadata callback 의존을 줄인다.
metadata allocation/source/deadline은 항상 false·launch는 fenced이며 native/fence/반환/회계 권위가 아니다.
관련15파일 source/새 offline7제품31의존성 prefix 각각504/504·신규27 양쪽 통과·전체11,171는 수집만이다.
628payload/module381·정적/보호/history 통과·실제 cluster/host/pilot 제품 API/managed DB 접촉·rollout/Unknown 변경0이다.
[검증](docs/evidence/runtime-gpu-host-metadata-v0422-2026-10-08.json)/[최신 status](docs/design/status.md)를 따른다.
다음 동일 original source/session final-target head·signed custody의 운영 설정 연결 → actual GPU/반환/기존 중앙 비영 정산·멀티노드 → same P2→P3/RC다.
startup CLI 자동 GPU service·첫 배포판은 미완료이며 동일 승인 host 조합은 재요청하지 않는다.

이력 개발 v0.421/schema062: [동일 GPU member의 운영 서비스](docs/design/runtime-gpu-host-service-v0421.md).
같은 runtime/lease/member/source를 네 원래 listener·enrollment CAS·준비 확인·worker drain/재시작에 연결했다.
관련18파일 source/새 offline7제품31의존성 prefix 각각573/573·신규19 양쪽 통과·전체11,144는 수집만이다.
627payload/module384·정적/보호/history 통과·실제 cluster/host/제품 API/managed DB 접촉·rollout/Unknown 변경0이다.
[검증](docs/evidence/runtime-gpu-host-service-v0421-2026-10-08.json)/[최신 status](docs/design/status.md)를 따른다.
다음 original source/admission/S1·signed custody의 공식 설치/startup 연결 → actual GPU/반환/기존 중앙 비영 정산·멀티노드 → same P2→P3/RC다.
startup CLI 자동 GPU service·첫 배포판은 미완료이며 동일 승인 host 조합은 재요청하지 않는다.

이력 개발 v0.420/schema062: [실제 설치 조건 대조·원래 입력 신원 고정](docs/design/runtime-gpu-host-input-identity-v0420.md).
bool/int·equal pin/clock/opener 치환 결함을 재현하고 exact type/original identity/reference retention으로 보완했다.
source/새 offline7제품31의존성 prefix 각각346/346·신규14 양쪽 통과·전체11,125는 수집만이다.
현재 두 node/boot/helper/API350·같은 project LWS0·원래 trial/S1·host source/custody metadata를 RO 확인했다.
host RO exec2·host/cluster mutation·GPU·managed DB/제품 API 접촉0이며 기존 Unknown은 그대로다.
[검증](docs/evidence/runtime-gpu-host-input-identity-v0420-2026-10-08.json)/[최신 status](docs/design/status.md)를 따른다.
다음 actual 공식 설치/source/admission/S1·signed custody 연결 → GPU/반환/중앙 비영 정산·멀티노드 → same P2→P3/RC다.
실제 GPU/정산·첫 배포판은 미완료이며 같은 승인 host 조합은 재요청하지 않는다.

이력 개발 v0.419/schema062: [기존 GPU member/source의 운영 조립](docs/design/runtime-gpu-host-assembly-v0419.md).
원래 listener/lease·중앙 준비 조회·graph/endpoint/member/source를 기존 GPU builder에 공급한다. 새 회계기/권위/journal은 없다.
최종 source/새7제품31의존성 prefix 각각332/332·신규24 양쪽 통과·전체11,111은 수집만이다. 예비/최초 실패도 보존한다.
이번 actual 접촉0이며 image350/node capsule416과 개발419를 구분한다. 실제 GPU/정산·첫 배포판은 미완료다.
[검증](docs/evidence/runtime-gpu-host-assembly-v0419-2026-10-08.json)/[최신 status](docs/design/status.md)를 따른다.
다음 actual same 적격 LWS/source/S1·signed custody/설치 연결 → GPU/반환/중앙 비영 정산·멀티노드 → same P2→P3/RC다.

이력 개발 v0.418/schema062: [원래 private pin의 운영 시작 입력·실제 admission 거절](docs/design/runtime-gpu-host-startup-v0418.md).
startup v2로 같은 original pin/session을 연결하고 pin/schema 쓰기 전 검사와 mount 소실 후 readonly/cleanup을 분리했다.
관련 source/새 설치본 각각475/475·신규30 양쪽 통과·전체11,087은 수집만이다.
실제 두 pin RO 대조·동일 tenant/project CreditExposureUncertain 예약 거절·예약 없는 자신의 Draft 중지/멱등성을 검증했다.
기존 Unknown은 보존하며 actual daemon/GPU/정산·첫 배포판은 미완료다. actual image350/node capsule416과 개발418은 구분한다.
[검증](docs/evidence/runtime-gpu-host-startup-v0418-2026-10-07.json)/[최신 status](docs/design/status.md)를 따른다.
다음 same 중앙 LWS/source/S1/custody·builder 실제 연결 → GPU/반환/중앙 비영 정산·멀티노드 → same P2 → P3/RC다.

이력 검증 v0.417/제품 소스 v0.416/schema062: [실제 Spark ARM 완전 offline 설치](docs/design/runtime-pilot-arm-install-v0417.md).
변경하지 않은 소스의7wheel/625payload와 lock-pinned ARM31deps/uv·original pause/ELF 쌍을 실제 Spark에 설치했다.
27entrypoint help·625payload·ARM version-only가 통과했고 임시 Pod UID 정리 뒤 동일44SHA/inode를 RO 대조했다.
이번 제품 소스/script/test 변경0·pytest 실행0이다. 이전382/382·전체11,057 수집만을 ARM 시험 통과로 올리지 않는다.
[검증](docs/evidence/runtime-pilot-arm-install-v0417-2026-10-07.json)/[최신 status](docs/design/status.md)를 따른다.
다음 두 설치의 same 중앙 LWS/source/S1·original custody/CNI/native OS/pin builder startup → 실제 GPU/반환/정산·멀티노드 → 같은 P2 → P3/RC다.
ARM 파일 설치 조건은 닫았지만 실제 daemon/GPU·첫 배포판은 미완료다. 같은 승인 조합은 재요청하지 않는다.

이력 개발 v0.416/schema062: [이전 출력 보존·최신 실제 workstation offline 설치](docs/design/runtime-pilot-fresh-install-v0416.md).
실제 새 host prefix에7wheel/31dependency/625payload·27entrypoint를 설치하고 Pod 정리 뒤 동일44SHA/inode를 확인했다.
첫 symlink 실패/부분 출력은 보존하고 Python 선검사를 출력 생성 전에 수행한다. 새 source/key/journal/회계/GPU 권위는 없다.
관련 source/새 설치본 각각382/382·신규33 양쪽 통과·전체11,057은 수집만이다.
[검증](docs/evidence/runtime-pilot-fresh-install-v0416-2026-10-07.json)/[최신 status](docs/design/status.md)를 따른다.
다음 same 중앙 LWS/source/S1·원래 signed custody/CNI/native OS/pin builder의 actual startup·ARM offline 설치 → 실제 GPU/반환/정산·멀티노드 → 같은 P2 → P3/RC다.
파일 설치는 GPU/daemon 권위가 아니며 product image는350이다. 첫 배포판은 미완료고 동일 승인은 재요청하지 않는다.

이력 개발 v0.415/schema062: [짧은 stdin 전송·실제 Spark host mount](docs/design/runtime-link-mount-stdin-v0415.md).
실제 Spark install/check·임시 installer 소실 뒤 original mount3484/private163292026을 수용했다. 이전 Unknown/원문/경로는 보존했다.
관련 source/새 설치본 각각325/325·신규18/mount 전체68 양쪽 통과·전체11,024는 수집만이다.
[검증](docs/evidence/runtime-link-mount-stdin-v0415-2026-10-07.json)/[최신 status](docs/design/status.md)를 따른다.
다음 official source/S1·최신 actual runtime/capsule/pin builder → 실제 GPU/owner 소실/반환/중앙 정산·멀티노드 → 같은 P2 → P3/RC다.
mount는 GPU 권위가 아니며 첫 배포판은 미완료다. 같은 승인 범위는 재요청하지 않는다.

이력 개발 v0.414/schema062: [실제 ARM PID1 birth0 호환·전송 실패 보존](docs/design/runtime-link-mount-arm-v0414.md).
관련 source/새 설치본 각각307/307·신규6/mount 전체50 양쪽 통과·전체11,006은 수집만이다.
실제 Spark 승인 parent는 생성했지만 mount 요청은 HTTP414/Unknown으로 보존하고 같은 출력을 재시도하지 않았다.
[검증](docs/evidence/runtime-link-mount-arm-v0414-2026-10-07.json)/[최신 status](docs/design/status.md)를 따른다.
다음 짧은 exec/STDIN·별도 새 mount 출력 → actual runtime/GPU/전체 반환/중앙 정산·멀티노드 → 같은 P2 → P3/RC다.
첫 배포판은 미완료이며 같은 승인 조합은 재요청하지 않는다.

이력 개발 v0.413/schema062: [초기 Known pin 실패의 기존 전체 정리 제어](docs/design/runtime-gpu-installation-cleanup-v0413.md).
Program/Ready를 보충하지 않고 현재 모든 중앙 Owned·원래 raw/S1로 parent→exact root detach 정리만 허용한다.
고정 소스·새 설치본 각각 관련1,039/1,039·신규18 양쪽 통과·전체11,000은 수집만이다.
[검증](docs/evidence/runtime-gpu-installation-cleanup-v0413-2026-10-07.json)/[최신 status](docs/design/status.md)를 따른다.
실제 RO/FD 조회·Spark ARM64/PID1 birth0·server dry-run을 확인했고 host/GPU/DB 변경은 없다.
다음 birth0 경계 정정·실제 Spark 설치/공식 최신 runtime → actual P1 GPU/반환/중앙 정산·멀티노드 → 같은 P2 → P3/RC다.
첫 팀 배포판은 미완료이며 같은 승인 범위는 재요청하지 않는다.

이력 개발 v0.412/schema062: [승인된 전용 host-lifetime bpffs 실제 설치](docs/design/runtime-link-mount-v0412.md).
workstation1 전용 bpffs/private0700을 설치하고 임시 installer Pod 소실 뒤 같은 mount ID/inode를 확인했다.
첫 권한 설정 실패의 Unknown/부분 출력은 보존했다. 기존 capsule/shared bpffs/DB/Secret/GPU·중앙 회계를 변경하지 않았다.
고정 소스·새 설치본 각각 관련301/301 통과·신규44 양쪽 통과다. 전체10,982는 수집만이다.
[검증](docs/evidence/runtime-link-mount-v0412-2026-10-07.json)/[최신 status](docs/design/status.md)를 따른다.
다음 초기 Known pin 설치 실패 제어·실제 builder/owner·GPU/전체 반환/중앙 정산·Spark/멀티노드 → 같은 P2 → P3/RC다.
mount는 GPU 권위가 아니며 첫 팀 배포판은 미완료다. 같은 승인 host 범위는 재요청하지 않는다.

이력 개발 v0.411/schema062: [부모 Known 뒤 원래 root 정리 전용 복구](docs/design/runtime-gpu-root-recovery-v0411.md).
기존 전체 signed 원문·현재 중앙 Owned·원래 pin·S1을 재사용하며 사라진 parent 재열기와 native/State 양성을 분리한다.
고정 소스·새 설치본 각각 관련977/977 통과·신규11 양쪽 통과다. 전체10,938은 수집만이다.
[검증](docs/evidence/runtime-gpu-root-recovery-v0411-2026-10-07.json)/[최신 status](docs/design/status.md)를 따른다.
다음 초기 pin 설치 실패 제어·승인된 지속 mount/실제 owner·GPU 검증 → actual P1 → 같은 P2 → P3/RC다.
동일 승인 범위는 재요청하지 않는다. 실제 GPU 반환/정산·첫 팀 배포판은 미완료다.

이력 개발 v0.410/schema062: [전체 Owned·부모 Known 뒤 원래 pin root 해제](docs/design/runtime-gpu-root-detach-v0410.md).
기존 signed 원문·현재 모든 중앙 Owned·S1 CAS·원래 FD를 재사용하며 새 회계기/Unknown 재효과/물리 반환 승격은 없다.
고정 소스·새 설치본 각각 관련966/966 통과·신규40 양쪽 통과다. 첫966 실행/964통과/구형 TEST mock2실패·예비 원문도 보존한다.
전체10,927은 수집만이다. [검증](docs/evidence/runtime-gpu-root-detach-v0410-2026-10-07.json)/[최신 status](docs/design/status.md)를 따른다.
다음 whole-owner control-only 복구·승인된 persistent mount provisioning → actual P1 → 같은 P2 → P3/RC다.
동일 host 승인은 다시 묻지 않는다. 실제 GPU 반환/정산·첫 팀 배포판은 미완료다.

이력 개발 v0.409/schema062: [원래 root link 내구 pin·제어 전용 재열기](docs/design/runtime-gpu-pinned-link-v0409.md).
같은 journal의 pin intent/Known receipt와 원래 inode를 쓰며 Program/Ready 보충·경로 채택·새 회계기는 없다.
고정 source·새 설치본 각각 관련758/758 통과·신규77 양쪽 통과·전체10,887은 수집만이다.
전체 현재 Owned/S1 내구 detach·운영 builder/host provisioning·실제 GPU 반환/정산·첫 배포판은 미완료다.
[검증](docs/evidence/runtime-gpu-pinned-link-v0409-2026-10-07.json)/[최신 status](docs/design/status.md)를 따른다.
첫 실패/불완전 실행·원인 미확정 graph 종료도 보존한다. 같은 승인 host 조합은 재요청하지 않는다.
다음 전체 root 제어/운영 연결과 유실·철회·경쟁·재시작 시험 → actual P1 → 같은 P2 → P3/RC다.

이력 개발 v0.408/schema062: [원래 root link 설치·원문·native 정리](docs/design/runtime-gpu-original-link-v0408.md).
기존 installer/journal·현재 custody를 재사용하며 legacy 소급 변환·새 회계/store/key·Unknown 재실행은 없다.
고정 source·새 설치본 각각 관련681/681 통과·전체10,810은 수집만이다.
내구 whole-owner custody·중앙 Owned/S1 detach·운영 builder 및 실제 GPU 반환/정산·첫 배포판은 미완료다.
[검증](docs/evidence/runtime-gpu-original-link-v0408-2026-10-07.json)/[최신 status](docs/design/status.md)를 따른다.
같은 승인 host 조합은 재요청하지 않는다. 다음 root 제어 완결 → actual P1→같은 P2→P3/RC다.

이력 개발 v0.407/schema062: [전체 original app 정리와 exact parent 종료](docs/design/runtime-gpu-app-parent-cleanup-v0407.md).
기존 closed S1 목록·전체 original flock/leases·현재 중앙 Owned와 원래 invocation/Receipt·signed heads를 재사용한다.
parent는 같은 원래 PID1 stream/job으로 기존 S1에 기록한다. Unknown 재실행·새 store/key/current provider/회계는 없다.
고정 source·새 설치본 각각 관련576/576 통과·전체10,766은 수집만이다.
상세 결과는 [검증](docs/evidence/runtime-gpu-app-parent-cleanup-v0407-2026-10-07.json)/[최신 status](docs/design/status.md)를 따른다.
다음 original root detach/control 복구·지원 커널 경쟁 경계 → actual P1 → 같은 actual P2 → P3/RC다.
실제 GPU 반환/정산·첫 배포판은 미완료이며 [최신 status](docs/design/status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.239: **[owner-mediated exact scope operator](docs/design/release-pilot-scope-owner-operator-v0239.md)를 구현했다.** 제품 SA에
cluster create를 위임하지 않고 DB의 단일 승인 command와 재렌더된11개 manifest/path/hash만 owner-private kubeconfig UDS
proxy로 실행한다. 로컬 기존+신규29/29과 actual pilot subject/cluster GET1회가 통과했고 mutation0이다. 다음은 제품 API로
CPU scope를 만들어 실제11객체·route·사용자 LWS와 기존 중앙 정산을 수용하는 작업이다.

아래는 이전 단계 기록이다.

v0.238: **[scope provisioner 신원 격리](docs/design/release-pilot-scope-identity-v0238.md)를 구현·실측했다.** 전용
automount-off SA로 scope worker를 route/runtime 신원과 분리하고 실제 token의34개 권한이 모두 거부됨을 확인했다. 제품
Deployment4개는 Available/restart0이고 위험한 transient ClusterRole은 정책 검토에서 거절돼 생성0이다. 다음은 owner
kubeconfig를 제품 Pod에 위임하지 않는 중앙 DB exact-plan one-shot operator와 실제 CPU LWS/기존 중앙 정산 여정이다.

아래는 이전 단계 기록이다.

v0.97: **[DB-owner offline 운영 초기 구성](docs/design/operating-bootstrap.md)을 구현했다.** fixture token/UUID 없이 tenant·관리자/OIDC mapping·project/membership·전체 quota·기존 Credit 가격/지갑/기간/예산/초기 지급·user policy·agent route를 한 트랜잭션에서 준비한다. 완료 receipt/audit, 동일 입력 replay, 경합 직렬화, 부분 실패 rollback과 비밀 비출력을 새 임시 DB에서 검증했다. 실제 SSO credential 수명은 P2-A2, 설치/DB TLS는 P2-D1로 남는다. [현재 상태](docs/design/status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.96: **[사용자 추론 실행 scope 내구 provisioning](docs/design/serving-scope-provisioning.md)을 구현했다.** 결정적 plan과 UID/spec/owner 기반 apply/reconcile/delete, 응답 유실·worker lease 복구, 제한 namespace와 분리 SA/RBAC를 연결했다. 합성 Kubernetes 수용이며 실제 cluster-scoped 권한은 아직 승인/검증하지 않았다.

아래는 이전 단계 기록이다.

v0.95: **[사용자 추론 engine profile 내구 registry](docs/design/serving-engine-profile-registry.md)를 구현했다.** 운영자 API/Python/CLI의 불변 generation, 현재 승인/lease와 private CA trust pin을 기존 backend·양 rank witness에 연결했다. profile 게시만으로 호출하지 않으며 갱신은 새 backend 승인이 필요하다. 철회/만료/CA drift·stale cache/private fallback을 차단하고 호출 중 교체 결과는 Withheld로 보존한다. 로컬 합성 수용이며 P1 실제 authority/GPU와 P2-R2는 남는다. [현재 상태](docs/design/status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.94: **[사용자 LWS 관측 source·내구 원문·head/ACK 연결](docs/design/user-serving-observation-links.md)을 구현했다.** NRI runtime 관측을 group/rank/Pod/container와 source epoch/revision/boot·보존 batch/head에 pin하고 API/Python/CLI에서 현재성을 재검사한다. O3 사전 assessment는 부족한 capability를 표시하되 usage/release를 만들지 않는다. 기존 outbox/receipt/archive를 재사용하며 회계·실행·release 권한은 만들지 않는다. 실제 callback/host 설치와 적격 O3/V1/V2는 남으며 [현재 상태](docs/design/status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.93: **[사용자 LWS 자원량·UID 이력과 중앙 Credit 정산](docs/design/user-serving-metering.md)을 연결했다.** CPU-only/GPU 승인 자원에 맞춘 사용량, 누락·지연·중복 보고와 독립 승인/원자 반환을 검증한다. 합성 증거 시험이며 실제 독립 관측/fence·GPU 정산 수용은 남는다. **[첫 팀 사용판의 완료 기준](docs/design/pilot-release-plan.md)을 P1 추론 완결 → P2 설치/사용자 여정 → P3 배포 수용으로 고정했다.** [현재 상태](docs/design/status.md)의 증거와 미완료 경계를 따른다.

아래는 이전 단계 기록이다.

v0.92: **[진행 중 요청 drain·현재 의존 객체/양 rank 관측·재시작 복구](docs/design/user-serving-drain-recovery.md)를 구현했다.** API/Python/CLI의 불변 drain 기한, 새 호출 차단·기존 호출의 조건부 완료와 worker 중지를 연결한다. 권한 철회·기한·graph 이상은 즉시 중지가 우선하며 전송된 Credit은 독립 반환 증거 전까지 Unknown이다. [현재 상태](docs/design/status.md)에서 실제 검증과 남은 범위를 확인한다.

아래는 이전 단계 기록이다.

v0.91: **[내구 placement 승인 registry·API/Python/CLI](docs/design/serving-placement-registry.md)를 연결했다.** 승인 세대 CAS·불변 이력·철회·기한/승인자 재검사와 원자 quota/Credit 준비를 지원한다. 프로필 등록 뒤 API 재시작 없이 실행 준비하며 철회는 기존 중지 경로로 이어진다. graceful drain·독립 사용량/전체 반환/GPU 정산과 운영 배포는 남으며 [현재 상태](docs/design/status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.90: **[control-plane TLS와 실제 제품 API·worker·멀티노드 CPU 흐름](docs/design/serving-control-plane.md)을 연결했다.** 별도 두 scope에서 사용자 프로그램 결과20/60, 단일 invocation/replay·frontend 차단·중단 후 Unknown Credit 보류를 확인했다. 운영 OIDC/DB·registry/drain·독립 반환/GPU 정산은 남으며 [현재 상태](docs/design/status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.89: **[운영 placement resolver·prepare API/Python/CLI](docs/design/user-serving-placement.md)를 연결했다.** 현재 참조·권한/정책·CAS와 원자 quota/Credit 교체, 중복 요청·조회 중 철회 및 합성 cluster/engine을 사용한 제품 API 전체 흐름을 검증한다. 실제 클러스터 control/data-plane 배포·GPU/독립 반환 정산은 남으며 [현재 상태](docs/design/status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.88: **[사용자 gateway NetworkPolicy·TLS 바인딩](docs/design/user-serving-gateway-network.md)을 구현하고 실제 두 노드 CPU HTTPS 결과20/60과 잘못된 label/namespace 차단을 확인했다.** 전체69bootstrap 객체·executor를 정리하고 기존 controller/webhook·35DB를 보존했다. 제품 API 전체 클러스터 여정·운영 resolver·GPU/Credit은 남으며 [현재 상태](docs/design/status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.87: **[사용자 실행 경로 등록·공개 실험 start·인증된 JSON gateway](docs/design/user-serving-dispatch-gateway.md)를 API/Python/CLI와 전용 worker에 연결했다.** 현재 권한·승인 세대·양 Pod UID, 응답 유실/중지 뒤 재전송·결과 차단을 새 DB와 loopback TLS에서 검증했다. 실제 클러스터 gateway ingress/TLS·자동 참조 resolver·사용자 GPU/Credit 수용은 남으며 [현재 상태](docs/design/status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.86: **[사용자 LWS 실행 어댑터·현재 의존 객체/webhook 검사](docs/design/user-serving-runtime.md)를 구현하고 실제 두 노드 CPU 통신을 확인했다.** 양 rank 계산20/60, 응답 유실·중복 생성/타 UID 삭제 방지와 전용 scope 회수를 검증했다. 공개 start·인증된 HTTP gateway·사용자 GPU/Credit 실측은 남으며 [현재 상태](docs/design/status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.85: **[사용자 LWS 추론 명세·API/CLI·원자 quota/Credit 예약·compiler·내부 그룹 준비](docs/design/user-serving-contract.md)를 연결했다.** 현재 정책/권한 재검사, 미전송 중지/반환과 전송 불확실성의 Unknown 보존을 검증한다. 공개 start·사용자 gateway·실제 LWS/GPU 수용은 남으며 [현재 상태](docs/design/status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.84: **[일반 사용자 두 GPU 학습·checkpoint 저장·복원](docs/design/user-gpu-checkpoint-live-validation.md)을 실제 CUDA/NCCL로 수용했다.** 양 rank baseline/복원1.875, 잔여41초, SDK 보고/Restorable·전체 반환과 GPU/CPU Credit267,000μC를 대조했다. 사용자 LWS 추론·운영 OIDC/배포/HA·장기 실행은 남으며 [현재 상태](docs/design/status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.83: **[OIDC 제공자 독립 인증](docs/design/oidc-access-token-contract.md)과 [사용자 CPU checkpoint 실제 저장·복원](docs/design/user-checkpoint-live-validation.md)을 연결했다.** 서명·명시 신원 매핑·현재 권한 검사와 CLI 인증을 검증했고, 두 노드의 baseline/save/restore·SDK 보고·잔여41초·Credit을 수용했다. 첫 DNS 지연 동반 timeout은 보존하고 ClusterIP rendezvous로 보완했다. 실제 SSO·사용자 GPU 학습/추론·운영 배포/HA는 남으며 [현재 상태](docs/design/status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.82: **[사용자 학습의 종료 판정·실제 CPU 장애/재시작](docs/design/user-training-fault-validation.md)을 보완했다.** 취소·기한 초과·rank1 예외·시작 확인 후 agent 재시작을 전체 반환/보고/Credit까지 검증했다. 조기 재시작의 StartWindowExpired는 별도 실패 경계로 보존했다. GPU·CSI checkpoint·운영 장애/HA 수용은 남으며 [현재 상태](docs/design/status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.81: **[일반 사용자 CPU 멀티노드 학습 수용](docs/design/user-training-live-validation.md)을 완료했다.** 실제 Volcano·torchrun/DDP/Gloo로 두 사용자 입력의 수치 결과, SDK 보고 ACK·retirement, 전체 반환과 CPU Credit 정산을 검증했다. 초기 실패를 포함한 전용 scope4개를 정리했다. 실제 GPU·CSI checkpoint·장애 조합·실행 중 ETA 수용은 남으며 [현재 상태](docs/design/status.md)를 따른다.

아래는 이전 단계의 기록이다.

v0.80: **[사용자 checkpoint·명시 복원](docs/design/user-checkpoints.md)을 SDK/agent/API/Python/CLI에 연결했다.** 양 rank manifest·진척·종료 증거를 결합하고, 새 자식 작업에 남은 시간·현재 정책·quota/Credit을 다시 적용한다. 중앙은 artifact bytes를 직접 읽지 않으며 복원 SDK가 재검증한다. 실제 CSI·torchrun/GPU 수용은 남는다. [검증 JSON](docs/evidence/user-checkpoints-2026-09-21.json)과 [현재 상태](docs/design/status.md)를 따른다.

아래 버전 설명은 당시 이력이다.

v0.79: **[사용자 학습 SDK·collector·ETA](docs/design/user-training-reporting.md)를 API/Python/CLI에 연결했다.** 명시적 reporting route, rank 신원 고정, 내구 ACK·종료 watermark·만료/보존을 지원하며 보고는 quota/Credit/실행 기한을 바꾸지 않는다. 실제 torchrun/CSI/GPU와 checkpoint/restore는 후속이다. [검증 JSON](docs/evidence/user-training-reporting-2026-09-21.json)과 [현재 상태](docs/design/status.md)를 따른다.

v0.78: **[사용자 학습의 rank별 저장소·Secret](docs/design/user-training-references.md)을 API/CLI·route 선택·실행·취소·회계에 연결했다.** 공유 mode와 양 rank 권한·UID를 검증하고 참조/출력은 삭제하지 않는다. 초기 실패의 양 rank 미실행 반환도 보완했다. SDK/checkpoint는 [후속 계약](docs/design/user-training-reporting-plan.md)이며 legacy 보고 우회 등록을 차단한다. 실제 CSI/GPU 수용은 남는다. [검증 JSON](docs/evidence/user-training-references-2026-09-20.json)을 따른다.

v0.77: **[사용자 멀티노드 학습 API·quota/Credit](docs/design/user-training-execution.md)을 연결했다.** 전용 training agent 등록·사용자 API/Python/CLI 시작·취소·전체 rank 반환/정산·복구를 로컬 통합 검증한다. 범위는2노드·60초·참조/report/checkpoint 없는 실험 capability이며 실제 torchrun/GPU 수용은 후속이다. [현재 상태](docs/design/status.md)에서 이어간다. 아래 버전 설명은 당시 이력이다.

v0.76: **[사용자 torchrun 학습 실행 커널](docs/design/user-training-kernel.md)을 구현했다.** Volcano Queue/PodGroup·두 rank의 suspended 생성 barrier·조건부 활성화·전체 중지·자원 구간 집계·재시작/UID 정리를 연결했다. 공개 runtime 등록/start 및 중앙 quota/Credit 정산은 아직 연결하지 않았고422 차단을 검증한다. 다음은 UW-TRAIN-API/ACCOUNT를 함께 연결하는 작업이다. 실제 클러스터/GPU 실행0이며 [검증 JSON](docs/evidence/user-training-kernel-2026-09-20.json)을 따른다.

v0.75: [실행 agent 선택·고정 바인딩](docs/design/agent-routing.md)을 추가했다. 같은 프로젝트에 기존 Volcano 시험 agent와 여러 CPU route를 등록하고, 조건이 맞는 단일 후보만 시작한다. 운영자 route 생성/등록 CLI·장애 시 재전송 방지·업그레이드 검증을 포함한다. 실제 storage 환경 관측과 다음 작업은 [현재 상태](docs/design/status.md)를 따른다.

v0.74: [도메인 계약 분리와 승인된 사용자 저장소·Secret 실행](docs/design/user-cpu-references.md)을 구현했다. 기존 계층 의존성 문제를 해결하고 PVC/PV·Secret 신원 검사를 CPU 실행/취소/회계 흐름에 연결했다. 이번 검증은 로컬 통합 시험이며 실제 저장소 수용·일반 Volcano 학습 연결은 남아 있다. [현재 상태](docs/design/status.md)에서 이어간다.

v0.73: [일반 사용자 CPU 실행](docs/design/user-cpu-execution.md)을 API/CLI부터 실제 클러스터 실행·취소·시간 제한·quota/Credit 정산까지 연결했다. 사용자 프로그램2개와 취소/시간 초과 수용을 완료했다. [현재 상태](docs/design/status.md)에서 범위·검증·남은 작업을 확인한다.

v0.72: [일반 작업 quota·내부 Credit 예약/회수](docs/design/user-workload-reservations.md)를 API/Python/CLI·worker에 연결했다. 원자 보류·현재 권한/정책 재검사·취소/만료/철회 회수·Unknown 보존을 제공한다. 실행 전 회계 준비이며 일반 클러스터 dispatch는 후속이다. [현재 상태](docs/design/status.md)에서 이어간다.

v0.71: [일반 작업 서버 제출·정책·예산 사전 점검](docs/design/user-workload-submissions.md)을 API/Python/CLI로 구현했다. 불변 명세 저장·조회·취소, 운영자 정책 이력과 현재 quota/내부 Credit 비교를 제공한다. 상태는 AwaitingAdmission이며 실제 예약/dispatch는 후속이다. [현재 상태](docs/design/status.md)에서 이어간다.

v0.70: [사용자 작업 compiler·실행 바인딩](docs/design/user-workload-compiler.md)을 구현했다. 단일 컨테이너/Volcano 멀티노드 학습의 suspended Job·rank·참조 UID·자원/기한·네트워크 계획, snapshot 대조와 별도 운영자 CLI를 제공한다. 관련226시험 통과이며 일반 제출/admission/실제 실행은 아직 미연결이다. [현재 상태](docs/design/status.md)에서 이어간다.

v0.69: [사용자 작업 명세·정책 비교·자원 계획](docs/design/user-workload-contract.md)을 공용 contracts 패키지와 Python/CLI로 구현했다. 사용자 image/argv/data/model을 오프라인 검증하며 아직 예약/실행하지 않는다. [예제](examples/user-workloads/README.md)와 [현재 상태](docs/design/status.md)를 따른다.

v0.68: [사용자 정의 작업의 제품 범위](docs/design/user-workloads.md)를 명확히 하고, 모델명과 독립적인 [rank별 텐서 측정·세대/서명 검증·offline CLI](docs/design/tensor-measurement-contract.md)를 구현했다. CPU 실제 바이트 검증이며 일반 사용자 작업 제출·PyTorch/vLLM 원격 hook·GPU 추론은 아직 미완료다. 검증과 다음 큰 묶음은 [현재 상태](docs/design/status.md)를 따른다.

v0.67: [전용 reader·observer HTTPS provider](docs/design/serving-provider-contract.md), 신원/권한 재검사, 미설치 RBAC 명세·offline CLI/probe를 기존 witness·catalog·호출에 연결했다. 실제 원격 측정기·내구 request fence·GPU 수용은 남는다. 검증과 다음 구현은 [현재 상태](docs/design/status.md)를 따른다.

v0.66: [독립 live witness·전체 UID graph](docs/design/serving-witness-contract.md) 검증과 운영 key/epoch 회수, offline 검토 CLI를 기존 catalog·등록·호출 경로에 연결했다. 실제 모델 측정 observer와 내구 request fence의 운영 수용은 남아 있으며 기본 실행 gate는 유지한다. 검증과 다음 구현은 [현재 상태](docs/design/status.md)에 기록했다.

v0.65: [독립 종료 증거·미확정 호출 복구](docs/design/invocation-recovery-contract.md)를 API/Python/CLI와 DB에 연결했다. 원래 Unknown/Withheld와 Credit/원장을 보존하고, 수용된 요청별 종료·내구 fence 증거로만 호출 slot을 해제한다. 실제 엔진 provider는 없으며 기본 복구는 비활성이다. [현재 상태](docs/design/status.md)에 검증과 인계를 기록했다.

v0.64: [수용 자료 검증·파일 catalog](docs/design/serving-catalog-contract.md)를 구현했다. 검토자 서명/epoch·현재 승인 bundle·원본과 설정/노드 UID/CA/credential을 대조하고, offline schema/review CLI 및 기존 등록/호출에 연결한다. 실제 GPU 자료·운영 live witness는 없으며 기본 활성화는 계속 차단한다. 검증 결과와 다음 작업은 [현재 상태](docs/design/status.md)를 따른다.

v0.63: [backend 등록/회수·전용 호출 credential](docs/design/serving-backends-contract.md)을 API/Python/CLI와 DB에 연결했다. 현재 cluster/node/group 신원·등록 교체·60초 token 회전과 잠금 후 재인증을 검사한다. 신뢰 catalog의 운영 구현과 실제 GPU 수용은 후속이며 기본 실행 gate는 유지한다. 최종 결과와 다음 작업은 [현재 상태](docs/design/status.md)를 따른다.

v0.62: [호출 철회·결과 삭제·복원](docs/design/serving-invocation-disposition-contract.md)을 API/Python/CLI로 추가했다. 현재 권한·중복 실행 방지·미확정 회계를 유지한다. [노드 역할/재등록 인계](docs/design/workstation1-rebuild-handoff.md)에서 workstation1 워커, workstation2 control-plane·etcd를 실측 확인했다. 실제 GPU 추론은 디스크 건강 gate 이후다. 검증과 다음 작업은 [현재 상태](docs/design/status.md)를 따른다.

v0.61: [추론 호출 API·Python/CLI·내구 요청](docs/design/serving-invocations-contract.md)을 추가했다. 현재 권한·그룹/Pod 신원과 기한을 재검사하고, 응답 유실·재시작 때 중복 추론을 방지한다. 고정 HTTPS transport를 제공하지만 실제 엔진 등록은 비활성이며 GPU 수용은 남아 있다. workstation1 공간 재측정과 다음 작업은 [현재 상태](docs/design/status.md)를 따른다. 아래 버전별 설명은 당시 이력이다.

v0.60: [관측 archive·삭제 기록·수집기 호환성](docs/design/observation-archive-contract.md)을 구현했다. 전용 local archive의 쓰기/read-back 검증 후 현재 철회·보존기간·hold를 재검사해 DB 원문 바이트만 비운다. 기존 receipt·원문 export·작업별 조회를 유지하고 수집기의 archive 상태 역행을 탐지한다. 운영 설정은 기본 비활성이며 실제 클러스터/보존DB에는 적용하지 않았다.

v0.59: [관측 현재 판정·작업 연결·조사 보존](docs/design/observation-review-contract.md)을 구현했다. 현재 권한·수신 최근성/Gap 판정, 중앙 Pod UID/rank와 관측 연결, 관리자 원문 조회·철회된 source의 독립 증거 보존, 보존기간·hold·삭제 가능성 조회를 API/Python/CLI로 제공한다. 실제 원문 삭제는 archive/tombstone 호환성을 먼저 구현하는 다음 단계다.

v0.58: [관측 원본·session·중앙 ACK](docs/design/observation-retention-contract.md)를 구현했다. source 등록/회전/철회, 서명 검증·원자 receipt, API/client/CLI와 내구 outbox를 연결했다. 응답 유실·재시작·저장본 rollback·현재 권한과 Credit 불변을 검증했다. 실제 node 설치 없이 개발 호스트의 임시 PostgreSQL·HTTP에서 시험했으며 다음은 현재 유효성·v2 binding·조사 보존 정책이다.

v0.57: [Volcano 실제 checkpoint 저장·복원](docs/design/volcano-checkpoint-live-validation.md)을 두 노드에서 수용했다. 전용 볼륨 CPU 쓰기/재마운트4건 후 GPU baseline/save/restore3건을 통과했다. 모델·optimizer·scheduler·RNG, 보고 ACK·38초 잔여시간·Credit 정산을 대조했고 시험 자원52개와 볼륨 하위 객체를 정리했다. 관련139시험 최종 통과, 다음은 관측 원본·session·중앙 ACK 경로다.

v0.56: [Volcano checkpoint·보고·복원](docs/design/volcano-checkpoint-contract.md)을 template v3와 명시 capability로 API/CLI·agent·Credit에 연결했다. 양 rank 저장 증거·UID·재시작/ACK·복원 계보와 잔여시간을 격리 통합 시험으로 검증한다. 실제 새 볼륨/GPU 저장·복원 수용은 [다음 시험 계획](docs/design/volcano-checkpoint-live-review.md)이며 이번에는 저장소를 읽기 전용으로 조사했다.

v0.55: [GPU 준비 후 rank1 장애 진단](docs/design/volcano-fault-probe.md)을 구현하고 실제 rank1 손실을 수용했다. 명시적 template v2·agent capability, 기존60초/내부 Credit 규칙을 유지한다. 양 rank exit137·Failed/ReleaseVerified, 관련321시험 최종 통과, 임시21객체 정리를 확인했다. 종료 후 로그 확보는 미완료로 기록했다.


v0.53: [Volcano 미배치 취소 복구](docs/design/volcano-nonexecution-recovery.md)를 구현했다. 이전 실제 잔여 사건의 GPU 예약과 Credit 보류를 0청구로 해제하고 자원19개·단기 token 정리까지 확인했다. 삭제/바인딩 경합·UID·전체 rank 증거를 검증하며 다음은 실제 장애 조합 수용이다.

v0.52 이력: [Volcano 학습 agent·실제2GPU 수용](docs/design/volcano-agent-live-validation.md)을 추가했다. 전용 SA 권한·정상 학습·실행 중 취소와 Credit 정산을 검증하고 실제 관측 호환성 오류2개를 수정했다. 최초 미배치 취소 실패는 증거/hold를 보존하며 복구 티켓으로 남긴다.

v0.51: [Volcano 학습 rank Job CPU 수용](docs/design/volcano-training-cpu-validation.md)을 실제 두 노드에서 통과했다. gang 대기·해제·양 rank 완료·대기 취소·rank 손실과 UID 정리를 검증했다. 추가 RBAC4개는 서버 dry-run만 수행했다. 실제 GPU 학습/agent 연결은 후속이다.

v0.50: [Volcano 멀티노드 학습 제어](docs/design/volcano-training-control-contract.md)를 기존 API/CLI·worker·권한·quota/Credit에 연결했다. 명시 smoke profile·PodGroup UID 복구/취소·전체 rank 종료 확인을 로컬에서 검증하며, 실제 클러스터 gang 학습은 후속 수용 단계다.

v0.49: [Python NRI 관측 통신](docs/design/nri-observer-protocol-contract.md)과 [학습용 Volcano manifest compiler](docs/design/training-volcano-compiler-contract.md)를 구현했다. 공식 Go 모의 런타임과 wire 호환성을 검증했으며 실제 NRI 배포·학습 backend 전환은 후속이다.


v0.48: [할당 v2·callback 내구 복구·권한 조합](docs/design/allocation-lifecycle-v2-contract.md)을 Python으로 구현했다. 로컬 fixture/관측 기반이며 실제 GPU 반환/정산은 아직 연결하지 않았다. Volcano는 학습·추론 공통 scheduler다. 현재 학습은 Job 기반 DDP이며 [학습 Volcano 통합](docs/design/volcano-training-integration.md)은 후속이다.


2026-09-18 최신 v0.47: [실제 allocation source 검토](docs/design/allocation-source-review.md)에서 두 노드의 NRI/DRA 상태·고정 원본 코드를 대조했다. [설치 영향·복구 검토](docs/design/allocation-source-install-review.md)와 [Python lifecycle v2 설계](docs/design/allocation-lifecycle-v2-design.md)를 작성했다. 다음 구현은 할당/컨테이너 세대 분리·콜백 멱등 처리이며 실제 authority 배포는 후속이다.

2026-09-18 v0.46 이력: [할당 경계 이벤트·내구 복구](docs/design/boundary-journal-contract.md)의 Python port·서명 journal·fixture CLI를 구현했다. 응답 유실 뒤 lookup-only 재개, 역순/공백·별도 witness·저장 실패를 검증한다. 실제 source/fence·중앙 ACK·GPU 모델 수용은 후속이다.

2026-09-18 v0.45 이력: [장치 checkpoint UID·체크섬 검증](docs/design/device-checkpoint-contract.md)을 Python/CLI에 추가했다. upstream Go 비교와 실제 두 노드 조회를 검증했다. 오래된 UID·소유자 충돌은 Unknown으로 보존하며 [할당 경계 이벤트](docs/design/allocation-boundary-contract.md)는 후속 구현 계약으로 분리했다.

2026-09-18 v0.44 이력: [GPU 장치 관측·원본 검증](docs/design/device-observer-contract.md)을 구현했다. 두 노드의 PodResources·CRI·NVIDIA를 실제 조회하고 서명 journal에 보존했다. 현재 snapshot은 UID 기반 할당 경계가 아니므로 과금/반환 증거로 사용하지 않는다. 실제 allocation journal·독립 fencing·모델 수용은 후속이다.

2026-09-18 v0.43 이력: [노드 런타임 관측·원본 보존·서명 검증](docs/design/node-observer-contract.md)을 agent/CLI에 추가했다. 실제 두 노드의 기존 컨테이너 CRI 조회와 journal 재시작을 검증했다. 재시작·다중 컨테이너는 Unknown으로 보존하며, GPU 할당·반환 증거로 자동 변환하지 않는다. 공개 실행 gate는 계속 닫혀 있다.

2026-09-18 v0.42 이력: [서명된 추론 사용 증거·독립 정산 검토](docs/design/serving-metering-contract.md)를 API/client/CLI에 연결했다. 기존 정수 원장·Credit을 재사용하며 전체 rank 종료·별도 반환 증거·독립 승인 뒤 보류를 원자 반환한다. 실제 node 관측기/물리 fencing·GPU 모델 수용은 미완료이고 기본 실행 gate는 닫혀 있다.

2026-09-18 v0.41 이력: [추론 GroupAttempt·전용 실행 명령](docs/design/serving-groups-contract.md)을 구현했다. 이전 예약에서 새 실행 주체로 원자 전환하고, UID 기반 생성/삭제·응답 유실/기한·구조 관측·API/CLI 조회를 연결했다. 기본 실행 gate는 닫혀 있으며 실제 GPU 엔진·물리 반환/정산·gateway 수용은 후속이다.

2026-09-18 v0.40 이력: [추론 quota·Credit 원자 예약과 실행 경계](docs/design/serving-reservations-contract.md)를 구현했다. 내부 예약·미전송 중지/만료·권한 철회·Unknown 보존을 기존 회계와 연결했다. 공개 추론 활성화와 실제 GPU 모델 수용은 후속이다.

2026-09-18 v0.39 이력: [실제 분산 추론 수용 실행기](docs/design/inference-trial-contract.md)를 추가했다. 읽기 전용 환경 gate·서버 dry-run·모델 파일/rank/인증/복구/정리 검증을 구현했으며 실제 GPU 실행은 workstation1 디스크 준비 대기다.
2026-09-18 v0.38 이력: [추론 배포 초안·quota/Credit 사전 점검](docs/design/serving-drafts-contract.md)을 API/client/CLI로 구현했다. 초안 저장·조회·중지·예산 점검이 가능하며 실제 추론 실행·예약은 아직 열지 않았다. v0.37의 Volcano/LWS 설치·두 노드 CPU gang/복구 결과를 유지한다.
공용 GPU 플랫폼의 로컬 개발 버전이다. **현재 지원: 개발 인증, API/CLI 제출·조회·취소, 계층별 GPU/CPU/RAM quota, 모의 할당·시간 제한·사용량 정산, 내구 worker, 계정·멤버십 관리, 감사·작업 진단, 독립 로컬 agent의 내구 명령·관측 전송, 관측 오류 격리와 미확정 사용량 조사 API/CLI, 내부 Credit 가격·지급·예산 설정/견적·조회와 명시적으로 활성화한 tenant의 원자 예산 예약·정산, 기간별 지급/만료 대조와 두 관리자 승인 기반 금액 정정, 독립 서명 증거 기반 미확정 사용량 복구·회계 대조.** 실험용 CPU Job adapter의 실제 클러스터 정상 완료·취소·생성 응답 유실 복구를 검증했다. 관측 시각과 Pod 종료 증거 보존 결함을 수정했으며 미확정 회계 조사·격리/장애 gate는 남아 있다. 고정 단일 GPU smoke adapter의 실제 CUDA·실행 중 취소·Pod 실패·프로세스 장애·Credit 정산·독립 서명 복구를 지정 클러스터에서 검증했다. TITAN RTX(AMD64)와 GB10(ARM64)의 고정2-rank CUDA DDP 학습·취소·부분 실패·agent 재시작·Credit 정산을 추가했다. 전체 rank 독립 서명 복구와 로컬 SDK 보고 큐·API/CLI 진행률·phase ETA를 추가했다. 고정 DDP template v2의 실제 Pod SDK 보고·별도 수집기·단절 재전송·credential 회수를 검증했다. 고정 DDP template v3의 전체 rank checkpoint와 새 실행 복원·잔여 시간·Credit 정산을 실제 두 노드에서 검증했다. v4의 Pod 보고·복원 기준점·단계 ETA와 부모/자식 시간·사용량·Credit API/CLI를 구현했다. v4의 DNS 지연·시간초과 이력을 보존하고, v5에서 연결 방식을 개선해 실제 checkpoint 저장·복원·보고·수집기 장애 복구를 한 여정으로 검증했다. 수집기의 만료·격리·credential 회수·미확인 보고 보존·수동 GC를 API/CLI로 지원한다. opt-in 중앙 inventory scope 조사·권한 검토·agent ACK 기반 격리 해제와 API/CLI 이력 조회를 추가했다. 중앙 검토·승인 응답 유실 복구·실제 CPU 실행/취소·Credit 정산과 SA 철회를 새 scope에서 연결 검증했다. scope와 등록 실행의 조사 참고 연결·불변 snapshot·양방향 API/CLI·진단 조회를 추가했다. AccessLease 요청·승인·거절·갱신·회수·이력 API/CLI와 만료/권한 변경 검사를 추가했다. 승인은 cluster 접근 metadata다. v0.28은 opt-in 개발용 단기 credential 발급·현재 권한 gate·키/epoch 회전·CLI probe를 제공하며, 이 credential은 전용 probe에만 사용할 수 있다. v0.29는 실행 Job/Pod UID 증거의 불변 저장과 owner/project별 조회 API/CLI, 내부 제한 조회 구성요소를 추가했다. v0.30은 고정 TLS upstream·전용 읽기 계정 검증과 provider 활성화/회수 API/CLI를 추가했다. 지정 테스트 클러스터에서 전용 SA의 권한과 회수까지 검증했다. v0.31은 별도 cluster audience·사용자 세션 Provisioning/Active·단기 토큰과 허용 Job/Pod snapshot API/CLI를 연결했다. 실제 전용 SA와 임시 중앙 DB에서 세션 발급·회수도 검증했다. v0.32는 개발용 loopback TLS의 제한 Kubernetes 조회와 token 없는 kubeconfig·CLI exec를 추가했다. 실제 kubectl의 Pod/Job 조회·재시작·회수를 로컬 TLS 환경에서 검증했다. v0.33은 지정 테스트 클러스터의 실제 두 사용자 CPU 작업을 TLS agent/API·kubeconfig로 연결해 소유권·위임·회수/만료·UID 교체·DB 장애·Credit 불변을 검증했다. v0.34는 권한을 주기적으로 재검사하는 상태 연속 조회 API/CLI와 전송량·연결 제한을 추가했다. 실제 CPU 상태 스트림의 연결 중 회수·UID 교체도 검증했다. v0.35는 별도 watcher 신원·실제 Kubernetes watch·범위별 cursor·410/재연결·kubectl·연결 중 회수/UID 교체를 추가했다. v0.36은 명시 로그 승인·전용 logger·Pod UID/container 고정·bounded API/CLI·실행 중 회수를 추가하고 실제 CPU에서 검증했다. v0.37은 Volcano/LWS 설치와 실제2노드 CPU gang·그룹 복구, 추론 계획 API/CLI·고정 모델 compiler를 추가했다. 실제 GPU 모델 추론·지속 serving/Credit 연결은 미완료다. 범용 학습·보고 강제·자동 선점·OIDC·운영 gateway는 아직 지원하지 않는다. `/api/v1/capabilities`에 이를 표시한다. UI 없이 실행한다.

- 시작 설계: [v0.3 구현 계약](docs/design/implementation-contract.md)
- quota 계약: [v0.4 quota·시간·회계 계약](docs/design/quota-accounting-contract.md)
- 권한 계약: [v0.5 권한·감사·진단 계약](docs/design/identity-diagnostics-contract.md)
- agent 계약: [v0.6 agent 전송 계약](docs/design/agent-transport-contract.md) · [실제 CPU 통합 준비](docs/design/cpu-integration-preparation.md)
- 이번 단계: [v0.37 Volcano/LWS 통합](docs/design/volcano-lws-integration.md) · [v0.36 Pod 로그](docs/design/pod-log-contract.md) · [v0.35 native watch](docs/design/native-watch-contract.md) · [v0.34 연속 상태 조회](docs/design/stream-follow-contract.md) · [v0.33 실제 두 사용자 접근 수용](docs/design/gateway-live-contract.md) · [v0.32 Kubernetes gateway·kubeconfig·exec](docs/design/kubernetes-gateway-contract.md) · [v0.31 사용자 세션·전용 인증·제한 조회](docs/design/cluster-session-contract.md) · [v0.30 TLS provider·검증·활성화](docs/design/reader-provider-contract.md) · [v0.29 실행 객체 신원·제한 조회](docs/design/execution-objects-contract.md) · [v0.28 개발용 발급자·현재 권한 gate](docs/design/access-issuer-contract.md) · [v0.27 AccessLease 관리](docs/design/access-lease-contract.md) · [v0.26 scope·attempt 조사 연결](docs/design/inventory-links-contract.md) · [v0.25 중앙 inventory·실제 CPU·Credit](docs/design/inventory-live-contract.md) · [v0.24 중앙 inventory 조사·검토·적용](docs/design/inventory-control-contract.md) · [v0.23 수집기 만료·격리·보존/GC](docs/design/collector-retirement-contract.md) · [v0.22 장애 격리·inventory·재연결](docs/design/failure-boundaries-contract.md) · [v0.21 연결 지연 수정·실제 통합 수용](docs/design/rendezvous-contract.md) · [v0.20 checkpoint 보고·재개 진행률·계보 조회](docs/design/checkpoint-reporting-contract.md) · [v0.19 checkpoint·새 실행 복원](docs/design/checkpoint-restore-contract.md) · [v0.18 실제 Pod 보고·수집기 장애 복구](docs/design/pod-reporting-contract.md) · [v0.17 전체 rank 복구·로컬 SDK 보고·ETA](docs/design/group-recovery-reporting-contract.md) · [v0.16 2노드 DDP 실행·회계 계약](docs/design/multinode-training-contract.md) · [실제2노드 검증](docs/design/multinode-cluster-validation.md) · [v0.15 실제 GPU·Credit·독립 복구 검증](docs/design/gpu-cluster-validation.md) · [v0.14 독립 증거 복구·대조·GPU 기반](docs/design/release-recovery-and-gpu-contract.md) · [v0.13 Credit 기간·금액 정정](docs/design/credit-corrections-contract.md) · [v0.12 Credit 원자 승인·정산](docs/design/credit-execution-contract.md) · [v0.11 Credit 관리 API/CLI](docs/design/credit-management-contract.md) · [v0.10 Credit 가격·저장 기반](docs/design/credit-foundation-contract.md) · [v0.9 관측 격리·조사 계약](docs/design/observation-investigation.md) · [내부 Credit 예산 설계](docs/design/credit-budget.md)
- 실제 cluster 이력: [v0.8 CPU 검증](docs/design/cpu-cluster-validation.md) · [CPU Job 계약](docs/design/cpu-job-contract.md)
- 전체 진행 현황: [기능별 구현·테스트와 남은 범위](docs/design/development-progress.md)
- 현재 상태·다음 작업: [status](docs/design/status.md)
- 구현 증거와 요구사항별 남은 범위: [개발 검증 기록](docs/design/development-evidence.md)
- 전체 설계: [문서 색인](docs/design/README.md)

## 로컬 실행

검증 환경은 Linux amd64/Python 3.12다. 의존성은 uv.lock에 고정했다. 새 shell에서 작업 디렉토리를 이 저장소로 지정한 뒤 실행한다.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install uv==0.12.15
.venv/bin/uv sync --all-packages --frozen --cache-dir .uv-cache
.venv/bin/python scripts/local_postgres.py
.venv/bin/gpu-platform-server init
```

로컬 PostgreSQL은 pgserver 배포물의 PostgreSQL 16.2 바이너리를 사용한다. 외부 TCP를 열지 않고 소유자 전용 디렉토리의 Unix socket만 사용한다. 이 바이너리는 개발 시험 전용이며 운영 DB 지원 버전의 결정이 아니다. Docker나 기존 Conda 환경을 변경하지 않는다. DB/config/token은 Git에서 제외된 `.local/`에 저장한다. 기본 개발 신원 alice/bob은 서로 다른 프로젝트에 속한다. operator는 로컬 정책 관리자다. init은 기존 계정을 재활성화하거나 credential을 회전하지 않는다.

터미널 1:

```bash
.venv/bin/gpu-platform-server api
```

터미널 2:

```bash
.venv/bin/gpu-platform-server worker
```

API는 `127.0.0.1:8000`에만 bind한다. 운영 profile은 아직 시작할 수 없다. CLI 기본 credential은 `.local/alice.token`이며 명령행에 token 원문을 넣지 않는다.

```bash
.venv/bin/gpuctl whoami
.venv/bin/gpuctl capabilities
.venv/bin/gpuctl projects
.venv/bin/gpuctl workload submit examples/fake-workload.json --key example-001
.venv/bin/gpuctl workload list 11111111-1111-4111-8111-111111111111
.venv/bin/gpuctl usage 11111111-1111-4111-8111-111111111111
.venv/bin/gpuctl quota show 11111111-1111-4111-8111-111111111111
```

제출 응답의 ID로 이어간다.

```bash
.venv/bin/gpuctl workload status WORKLOAD_ID
.venv/bin/gpuctl operation wait OPERATION_ID --timeout 30
.venv/bin/gpuctl workload cancel WORKLOAD_ID --revision 1 --key cancel-001
```

`submit operation Succeeded`는 **준비 의도 적용 완료**다. worker가 quota를 예약하고 별도 Authorize를 처리하면 Running으로 바뀌지만 `execution_mode=fake`이며 GPU 연산은 수행하지 않는다. 기본 모의 물리 용량은 GPU 2 units이고 실제 테스트 클러스터 용량과 독립이다. 한도 부족은 `QuotaUnavailable`로 대기한다. 사용량은 모의 할당 구간의 정수 GPU-ms/CPU-millicore-ms/memory-byte-ms다. 취소 operation은 모든 할당 종료와 fake fencing 증거 후 완료된다. worker가 없으면 Accepted가 유지된다. 네트워크 응답 유실 시 같은 입력과 `--key`를 재사용한다. wait timeout은 취소가 아니다. 취소 재시도는 원래 revision/key를 함께 사용한다.

시간 제한은 내장 fake는 worker, 독립 simulator는 agent의 관측 주기에서 집행한다. 해당 실행 프로세스 전체 중단 중 독립 종료 보장은 아직 없으며 `offline_deadline=false`다. 반환이 불명확하면 quota를 유지한다. `time.consumed_ms`는 rank/attempt 할당 시간의 합집합, `overrun_ms`는 제한 후 반환 지연이다. 내장 fake의 자연 완료와 전체 runtime의 재개는 미지원이다. 진행률 조회와 제한된 phase ETA는 별도 로컬 SDK 보고 경로로 지원한다. 실험용 CPU adapter의 자연 완료는 아래 별도 계약을 따른다.

quota 변경은 `quota show`에서 얻은 tenant 범위 bucket ID/revision으로 수행한다. `--cpu`는 millicores, `--memory`는 bytes다. physical bucket은 이 API로 수정할 수 없다.

```bash
.venv/bin/gpuctl --token-file .local/operator.token quota set BUCKET_ID \
  --project 11111111-1111-4111-8111-111111111111 \
  --gpu 2 --cpu 32000 --memory 68719476736 --max-elapsed-ms 3600000 \
  --revision 1 --key quota-001 --reason "local policy adjustment"
```

cap 축소는 기존 예약을 없애지 않고 신규 승인부터 적용한다. 기존 개발 DB는 API/worker를 중지한 상태에서 위 `init` 명령으로 migration 031까지 적용한다. 보존용 과거 시험 DB는 자동 전환하지 않는다. 다운그레이드와 old/new worker 동시 실행은 지원하지 않는다.

## 권한 관리·감사·진단

정책 관리자만 기존 계정의 활성 상태/관리자 권한과 프로젝트 멤버십을 변경할 수 있다. 아래 ID/revision은 먼저 조회한 값을 사용한다. 신규 membership의 revision은 0이며, 변경 사유와 재시도용 key가 필요하다. 관리자가 자신의 principal 상태를 바꾸는 작업은 거절한다.

```bash
.venv/bin/gpuctl --token-file .local/operator.token principal list
.venv/bin/gpuctl --token-file .local/operator.token principal show PRINCIPAL_ID
.venv/bin/gpuctl --token-file .local/operator.token principal set PRINCIPAL_ID \
  --disabled --no-policy-admin --revision 1 --key disable-001 --reason "access revoked"
.venv/bin/gpuctl --token-file .local/operator.token membership list PROJECT_ID
.venv/bin/gpuctl --token-file .local/operator.token membership set PROJECT_ID PRINCIPAL_ID \
  --active --role researcher --revision 1 --key membership-001 --reason "restore membership"
.venv/bin/gpuctl --token-file .local/operator.token audit list --project PROJECT_ID
.venv/bin/gpuctl workload events WORKLOAD_ID
.venv/bin/gpuctl workload diagnostics WORKLOAD_ID
```

계정 복구는 `principal set --enabled`와 최신 revision/key로 요청한다. 관리자 권한은 `--policy-admin` 또는 `--no-policy-admin`을 명시한다. 복구해도 철회 대상이었던 기존 작업은 다시 실행되지 않으며 새로 제출해야 한다. 권한 변경 성공은 실행 종료 완료가 아니다. worker가 Stop을 처리하고 반환을 확인할 때까지 quota를 유지한다. worker 중단 중 발생한 철회도 DB에 남는다.

tenant 감사는 정책 관리자, 프로젝트 감사는 해당 manager도 조회할 수 있다. 프로젝트 구성원은 workload 이벤트·진단을 조회한다. 진단은 대기 사유, 반환 상태, 최근 명령과 예약을 보여준다. ETA와 worker liveness는 아직 `unknown`이다. 원시 token/hash나 명령 payload는 조회 응답에 포함하지 않는다. 운영 OIDC는 verifier port 계약만 있으며 capability=false다.

## 독립 로컬 agent

API/worker를 실행한 상태에서 agent 신원·내구 journal을 초기화하고 operator로 project에 등록한다. 아래 cluster UID/namespace는 **로컬 simulator 식별값**이며 실제 클러스터에 접근하지 않는다. project당 agent 하나만 등록할 수 있고 등록 이후의 새 작업부터 해당 agent에 고정된다.

```bash
.venv/bin/python -m gpu_platform_agent.main init --directory .local/agent
.venv/bin/gpuctl --token-file .local/operator.token agent register .local/agent \
  --project 11111111-1111-4111-8111-111111111111 \
  --cluster-uid local-simulator --namespace simulated-project-a \
  --key register-agent-001 --reason "local agent development"
.venv/bin/python -m gpu_platform_agent.main run --directory .local/agent
```

다른 터미널에서 기존 `workload submit/status/cancel` 명령을 그대로 사용한다. agent는 Prepare/Authorize/Stop을 받아 SQLite journal에 모의 효과와 관측을 함께 저장하고 중앙에 전송한다. `--once`는 한 번만 처리한다. API는 loopback HTTP만 지원한다. `init`은 기존 디렉토리 내용을 덮어쓰지 않으며 재시작에는 `run`을 사용한다. journal을 지우고 같은 신원으로 초기화하지 않는다.

```bash
.venv/bin/gpuctl --token-file .local/operator.token agent show AGENT_ID
.venv/bin/gpuctl --token-file .local/operator.token agent set AGENT_ID \
  --disabled --revision 1 --key disable-agent-001 --reason "maintenance"
```

재활성화는 최신 revision과 새 key로 `--enabled`를 사용한다. 비활성화는 실행 종료가 아니다. agent 관측이 오래되거나 비활성화되면 quota를 유지하며, 기존 작업을 다른 runtime으로 자동 이전하지 않는다. 등록 이전의 작업은 내장 fake에서 계속 관리한다. 이 절의 로컬 simulator는 Kubernetes/CPU/GPU 작업을 실행하지 않는다.

## 실험용 CPU Job adapter

[CPU Job 계약](docs/design/cpu-job-contract.md)에 실제 실행 준비·등록·취소·정리 명령이 있다. `cpu-smoke`는 GPU0/1 node/250m CPU/256Mi RAM/60초 이하의 고정 Job이다. 지정 test cluster에서 실제 정상 완료·취소·생성 응답 유실 복구를 검증했다. [시험 결과](docs/design/cpu-cluster-validation.md)의 한계와 최초 실패의 Unknown 예약을 확인한다. `cpu_job_adapter=experimental-cpu-smoke-tested`는 한정된 이력이며 `kubernetes=false`는 유지한다.

[작업 예제](examples/cpu-workload.json), [agent 설정 예제](examples/cpu-agent-config.example.json), [최소 권한 bootstrap manifest](deploy/cpu-smoke-bootstrap.json)를 제공한다. 지정 cluster 식별·제한 SA의 인증/RBAC·immutable Python image digest를 먼저 채워야 하며 placeholder 설정은 실행을 거절한다. 첨부 관리자 kubeconfig를 runtime credential로 사용하지 않는다. 이번 검증에서는 전용 자원을 생성·시험한 후 전부 정리했다. 재실행에는 새로운 namespace UID와 단기 credential 검증이 필요하다.

CPU agent는 별도 directory에 `init --backend kubernetes-cpu-experimental`로 초기화하고 `run --kubernetes-config PATH`로 선택한다. 기존 local agent가 등록된 project의 runtime을 자동 교체하지 않는다. 신규/미등록 project에서 관리자로 등록한 뒤 CPU 예제를 제출한다. GPU 사용량이 0이어도 CPU/RAM quota와 자원시간을 예약·정산한다. 자연 완료는 Succeeded/Failed, 취소는 모든 종료 증거 확인 후 Finished로 처리한다. Pod finalizer가 증거를 보존하며 cleanup에 자기 namespace pods/patch 권한이 필요하다.

프로세스는 Ctrl-C로 종료하고 DB는 다음으로 중지한다. 데이터는 남는다.

```bash
.venv/bin/python scripts/local_postgres.py stop
```

## 검증과 패키지

```bash
.venv/bin/ruff check packages scripts tests
.venv/bin/ruff format --check packages scripts tests
.venv/bin/mypy packages/evidence/src packages/server/src packages/agent/src packages/client/src packages/cli/src packages/training-sdk/src
.venv/bin/python scripts/openapi.py --check
.venv/bin/pytest -q
```

pytest는 임시 PostgreSQL database/Unix socket과 loopback HTTP/TLS 서버를 만들고 종료 후 정리한다. TLS·exec 통합 검사에는 PATH의 openssl과 kubectl이 필요하며 이번에는 kubectl v1.35.3으로 검증했다. 기존 DB·클러스터를 사용하지 않는다. 네트워크/socket이 제한된 실행 환경에서는 해당 로컬 실행 권한이 필요하다. OpenAPI 변경은 `scripts/openapi.py`로 생성해 검토한다. CI workflow는 같은 검사를 정의하며 원격 실행 결과는 아직 없다.

`packages/server`의 module port/application과 DB/runtime adapter를 분리했다. `agent`는 서버/DB 라이브러리 없이 Python 표준 라이브러리의 HTTP·SQLite로 로컬 전송을 구현한다. `training-sdk`는 진행 값 타입만 있으며 실제 보고 전송은 후속이다. CPU adapter는 명시적인 Kubernetes HTTPS·CA 검증을 구현했다. 운영 신원·원격 agent public TLS는 아직 없다. 단일 GPU smoke adapter는 지정 cluster의 제한된 실제 검증을 통과했으며 독립 관측자 서명용 evidence/cryptography 의존성을 추가했다. CLI/client와 SDK는 각각 서버/Kubernetes 없이 독립 설치 검증했다.

실제 테스트 클러스터 대상은 기존 합의한 test_cluster.yaml의 local context다. 첨부 kubeconfig는 저장소에 포함하지 않는다. 기본 KUBECONFIG를 자동 사용하지 않는다. 실제 설치·권한·GPU/시간 범위와 runtime 호환/종료 증거를 검증한 다음 Kubernetes adapter를 연결한다.

## 미확정 사용량 조사와 Credit 설계

잘못된 시각·수량·UID/예약 범위의 runtime 증거는 해당 attempt만 Unknown으로 보류하고 worker는 다음 명령을 처리한다. 조사 사건·검토 이력은 PostgreSQL에 남으며 전체 runtime 반환 증거가 확인돼야 Recovered가 된다. diagnostics에도 조사 정보와 실제 execution_mode가 포함된다.

```bash
.venv/bin/gpuctl investigation list PROJECT_ID
.venv/bin/gpuctl investigation show WORKLOAD_ID
.venv/bin/gpuctl investigation events WORKLOAD_ID
.venv/bin/gpuctl --token-file .local/operator.token investigation open WORKLOAD_ID --reason "종료 증거 조사" --key investigation-open-001
.venv/bin/gpuctl --token-file .local/operator.token investigation review WORKLOAD_ID --kind EvidenceUnavailable --reason "Pod 종료 시각 유실" --revision 1 --key investigation-review-001
```

위 ID는 실제 접근 가능한 project/Unknown workload 값으로 바꾼다. review revision은 show 결과를 사용한다. 자료를 남기는 RecordEvidence에는 `--evidence-ref`와 `--evidence-sha256`도 필요하다. review는 quota 반환·종료 시각 확정·원장 정정이 아니다. 운영자 권한·현재 객체 접근·멱등성·If-Match를 검사한다. 기존 DB는 API/worker 중지 후 init의010 migration까지 적용한다.

[Credit 설계](docs/design/credit-budget.md)는 사용자 요청에 따라 **내부 사용 예산**으로 확정했다. 자원별 차감률, 사용자·팀·project 기간 한도, 원자 예산 예약과 실제 사용 정산, 미확정 예약 보존을 정의한다. CR-01 가격/원장 기반, CR-02 관리 API/CLI, CR-03 quota와 원자 예산 예약·정산을 구현했다. `credit_management=true`, `credit_admission_supported=true`이며 `credit_budget/period_budget`은 현재 tenant의 명시적 활성화 여부를 표시한다. 기본값은 비활성이다. `physical_spending_ceiling=false`, `manual_accounting_adjustments=false`다. 연구자는 본인, project manager/운영자는 허용된 project 계정 정보를 조회한다. 활성화 뒤에는 held/provisional을 표시하고, manager/운영자에게 예약을 제외한 available을 제공한다. 미확정 반환·예약 기한 경과·해결 전 과거 월 채무가 있으면 available=null로 신규 승인을 보류한다. CR-04a 기간·만료·승인 기반 금액 정정을 연결했으며 `credit_corrections=true`다. CR-04b의 서명된 독립 종료 증거·별도 승인 복구와 읽기 전용 회계 대조도 구현했다. 실제 단일 GPU/독립 복구 실측을 완료했고 일반적인 과거 원시 구간 재작성과 운영 gate는 남아 있다. [v0.14 계약](docs/design/release-recovery-and-gpu-contract.md)을 따른다.


```bash
.venv/bin/gpuctl credit enforcement
.venv/bin/gpuctl credit rates show PROJECT_ID
.venv/bin/gpuctl credit quote examples/fake-workload.json
.venv/bin/gpuctl credit balance PROJECT_ID
.venv/bin/gpuctl credit budget show principal PRINCIPAL_ID
.venv/bin/gpuctl credit entries PROJECT_ID
```

가격 미설정 quote는 Unpriced를 반환한다. 운영자용 가격 게시/bind·grant·budget set의 JSON/권한/If-Match 계약은 [CR-02](docs/design/credit-management-contract.md)를 따른다. 금액 옵션은 Credit 자체가 아닌 정수 microcredit(1Credit=1,000,000μC)이며 실제 단가와 배정량을 임의로 기본 설정하지 않는다.

집행을 켜려면 미종료·미확정 기존 작업을 먼저 해결하고 관리자 계정으로 다음을 실행한다. tenant 전체에 영구 적용되며 이후 새 제출만 대상으로 한다. 가격 binding·유효 지급과 tenant/principal/team/project 네 예산 설정이 없으면 승인을 보류한다. 실제 로컬 DB에는 가격/예산 설정이나 집행 활성화를 하지 않았다.

```bash
.venv/bin/gpuctl --token-file .local/operator.token credit enable \
  --revision 0 --key enable-credit-001 --reason "internal budget enforcement"
```

상세 전환·실패 복구·잔액 의미는 [CR-03 계약](docs/design/credit-execution-contract.md)을 따른다. 기존 실제 CPU 실패의 Unknown 예약을 이 명령으로 해제할 수 없다.

## 기간 대조와 승인 기반 Credit 정정

project manager/정책 관리자는 `credit period PROJECT_ID --start 2026-09-01T00:00:00Z`와 `credit allocations PROJECT_ID --start 2026-09-01T00:00:00Z`로 기간 순비용·채무와 지급별 소비/예약/만료 projection을 조회한다. `--start`는 확인할 실제 UTC 월 시작으로 바꾼다. 만료한 지급은 이월되지 않으며 미확정 hold는 계속 보존한다.

`credit entries PROJECT_ID`의 group_id로 정정 JSON을 작성한다. direction은 Debit(추가 비용) 또는 Credit(상쇄), amount_microcredits는 양의 정수 문자열이고 reason/evidence_ref/evidence_sha256을 포함한다. 가격화·반환이 끝난 작업만 대상으로 한다. 요청자와 다른 현재 정책 관리자가 승인해야 한다.

```bash
.venv/bin/gpuctl --token-file REQUESTER_TOKEN_FILE credit correction request correction.json --revision 0 --key correction-001
.venv/bin/gpuctl --token-file REVIEWER_TOKEN_FILE credit correction show CORRECTION_ID
.venv/bin/gpuctl --token-file REVIEWER_TOKEN_FILE credit correction decide CORRECTION_ID \
  --decision Approved --reason "증빙 대조 완료" --revision 1 --key approval-001
```

반려는 `--decision Rejected`다. 요청·결정·원장은 삭제/덮어쓰지 않는다. 정정액은 원래 기간/소속의 예산에 반영하고 실제 GPU 사용량·물리 예약을 바꾸지 않는다. 로컬 실제 DB의 관리자 추가/역할 변경이나 정정은 실행하지 않았다. [CR-04a 계약](docs/design/credit-corrections-contract.md)에 API·검증 경계를 기록했다.


추론 준비 계획은 `gpuctl serving validate examples/serving-plan.json`으로 확인한다. 현재 project 제출 권한이 필요하며 GPU 예약·Credit 차감·서비스 생성 없이 PlannedNotAdmitted를 반환한다. 실제 serving 지원 여부는 false로 유지한다.
