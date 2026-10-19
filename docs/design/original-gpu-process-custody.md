# v0.778 — GPU 사용자 실행의 원래 Create 프로세스 결속

P1-O3/R2-A의 [DMA-BUF·관측 worker 결속](original-buffer-custody.md)을 이어, 관측 worker와 **사용자 GPU 실행의 원래 runc init 프로세스**를 구분한다. CPU 실행에서 사용하던 pidfd·cgroup 보유 및 원래 Create 완료 경로를 공통 구현으로 재사용했다. 새 회계기·DB 표·source·키·별도 journal은 없다. 기존 중앙 usage/release·원장·Credit과 source/current 권한 판정은 바꾸지 않는다.

## 생성·시작 계약

실제 설치 GPU factory는 기존 `InstalledGPUCurrent.bind` 다음, 중앙 권한 AND wrapper 이전에 `OriginalNativeCurrentReader`를 연결한다. 원래 설치 reader → 원래 프로세스 reader → 중앙 권한 wrapper의 결속을 매 lease에서 대조한다. CPU의 기존 공개 이름은 같은 구현의 alias이며, CPU 원문 형식과 기존 읽기 순서는 유지한다. 임의 PID/provider를 선택하는 요청 인자는 추가하지 않는다.

새 GPU Create intent에는 `original-gpu-native-process/v1` 표지를 먼저 내구 기록한다. 같은 고정 native transport의 **성공한 최초 Create 완료 frame 안에서만**, Receipt 전에 고정 State로 원래 PID를 얻는다. PID/start_ticks/boot/UID/GID/cgroup/7개 namespace를 읽고 같은 pidfd와 cgroup FD를 보유한 뒤 State·기존 현재 권한·보유 신원을 다시 검사한다. GPU UID/GID는 CPU pause의 root가 아니라 원래 `WorkloadBinding.run_as_user/run_as_group`와 정확히 같아야 한다. cgroup은 검색 결과가 아니라 기존 승인 OCI/deadline의 정확한 container 경로와 대조한다.

`GPUProcess` 원문은 기존 signed dispatch journal의 같은 잠금·순번·이전 hash·불변 record ID 경로에만 COMMIT한다. GPU/CPU snapshot profile과 record kind를 구분하며 한 Create에는 한 원래 snapshot만 허용한다. 표지 있는 Create의 code-zero Receipt와 새 Start는 이 원래 snapshot 없이는 성립하지 않는다. native 실패는 성공한 프로세스 기록을 만들지 않고, State/현재성/원문 발행 실패는 원래 intent를 Unknown으로 남긴다.

새 Start는 같은 lease 안에서 보유 신원·고정 native State·기존 privileged current를 재검사한다. PID 재사용·exit·namespace/UID/GID/cgroup 교체는 새 Start를 거절한다. 정상 init exec/reparent를 새 출생으로 오해하지 않으며 executable/image 승인은 기존 OCI 정책의 별도 책임이다.

## 재시작·정리 경계

복구는 원래 서명 원문의 PID incarnation만 다시 보유한다. fresh State를 genesis로 삼거나 새로운 프로세스로 교체하지 않는다. 원문/Receipt 유실 뒤 Create 재실행·Unknown 완료 추정은 없다. 과거 표지 없는 Known Create를 원래 snapshot으로 소급 보충하지 않으며 새 Start를 거절한다. 원래 Known 결과는 현재 소유 권한 검사를 거쳐 프로세스가 사라져도 재실행 없이 반환할 수 있다.

기존 `OwnedGPUCurrent`의 닫힌 정리 전용 모드는 살아 있는 옛 사용자·creator·source를 요구하지 않는다. 이 모드는 원래 서명·현재 중앙 Owned·원래 OS/device 권한 아래 기존 kill/delete/deadline 정리만 수행하며 새 Start는 계속 거절한다. 새 Known/Unknown 프로세스 표지가 이 기존 정리를 막지 않도록 시험했다. PID/State/404/exit는 물리 반환·fence 권한이 아니며 Unknown·Credit·호출 slot을 해제하지 않는다.

## 증거 수준과 잔여

이번 묶음은 생산 계약·설치/복구 연결 및 **로컬 시험**이다. 실제 ELF 호출·원래 signed journal I/O와 로컬 pidfd 시험을 사용하지만 GPU/OS/current의 양성 조건은 명시 TEST fixture다. 새 실제 pilot 시험·GPU launch·노드 설치·상주 observer·hook·권한·OS/driver/RBAC·제품DB/보존35DB 변경은 없다. 이전 실제 Spark 원문과 설치22prefix를 새 사용자 프로세스 증거로 승격하지 않는다.

이 기록은 원래 Create 완료 시점의 init incarnation이지 커널 fork 이전부터의 전체 출생 관측, FD/VMA·dup/fork/shared table/SCM_RIGHTS 위임 수명 또는 사용자 GPU/LWS의 원래 live source/S1/headACK 수용 완료가 아니다. 기존 buffer 해석기의 `process_birth_verified`·완전 GPU/physical/accounting 적격성은 계속 false다. exact580 ALL3 거절·독립 allocation/end/fence·pool/firmware 지연 완료 경계도 완화하지 않았다.

검증 수·실패 보존·고정 source·package/해시 검토는 [봉인 증거](../evidence/original-gpu-process-custody-2026-10-19.json)를 따른다. 전체 수집을 전수 통과로 계산하지 않는다. SQL001..062·uv.lock·원본11·동결45·옛 Raw/서명과 DB35/Unknown180/source196/oldGap/Credit/slot을 보존한다.

**다음 개발·시험 P1-O3/R2-A:** 이 원래 GPU 사용자 프로세스 기록을 기존 실행 cgroup의 관측 provenance·source/S1/current에 직접 결속하고 FD/VMA·dup/fork/공유 table·위임·재사용/재시작의 수명을 검증한다. 관측 worker pin을 사용자 process birth로 대체하지 않는다. 다른 constructor/MIG·완전 지원·독립 allocation/end/fence/지연 완료도 잔여다. 이어 실제 사용자 GPU/LWS의 기존 중앙 **비영 정산/지원 다중노드 → 동일 설치 P2 → 고정 P3/RC·최종 안정 source 전수**로 종료한다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·새 source/project 우회·선택 UI/부가 기능 확대는 없다. **첫 배포판은 미완료**다.
