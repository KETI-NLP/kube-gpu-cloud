# v0.779 — 원래 사용자 프로세스와 관측 창의 prospective 결속

P1-O3/R2-A의 [원래 GPU Create 프로세스](original-gpu-process-custody.md)를 같은 원래 `OriginalTargetDriverLifecycle` 관측 창에 연결한다. 사용자 init과 관측 worker는 다른 신원이다. 기존 signed dispatch journal·원래 creator/관측 actor·현재 권한·CAS/멱등성·중앙 usage/release/원장/Credit을 재사용하며 새로운 source/key/journal/표/회계기는 없다.

## 생성과 새 Start

관측 창이 있는 새 GPU Create는 기존 프로세스 profile과 함께 `process_observation_profile=original-gpu-observation-process/v1`을 **효과 전 intent**에 기록한다. 순서는 `Dispatch(create) → GPUProcess → GPUDriverProcess → Receipt(create) → Start`다. `GPUDriverProcess`는 같은 target/custody의 원래 사용자 원문, 원래 capture-start 및 capture-ready를 각각의 SHA로 참조한다. 기존 deadline anchor의 정확한 container 자식 경로·다른 cgroup inode/같은 device를 대조하며 live producer는 이미 보유한 실제 OCI CID·pidfd·cgroup FD도 검사한다.

같은 고정 native transport의 성공한 최초 Create 완료 frame 안에서만 결속할 수 있다. 잘못된 callback은 시도를 소모하지 않는다. 결속 발행 유실·저장 누락·부분 완료는 원래 Create를 Unknown으로 남기며, 원래 원문을 새 프로세스로 보충하거나 Create를 다시 실행하지 않는다. 성공 Receipt는 필수 결속 없이 성립하지 않는다.

새 Start 전에는 원래 reader·동일 allocation issuer/관측 객체·같은 보유 사용자 신원·actor/coverage/module 현재성·불변 결속 원문을 기존 lease 아래 재검사한다. 프로세스 exit/재사용·관측 종료/권한 상실·객체/핀 교체는 새 Start를 거절한다. Known 결과와 기존 Owned kill/delete 등 정리는 살아 있는 사용자/관측 창을 새로 요구하지 않는다. 정리가 GPU 물리 반환이나 fence·Credit 해제라는 뜻은 아니다.

## 관측과 과거 호환

이후 **같은 원래 target-capture profile**의 `GPUDriverObservation`에는 `process_binding_sha256`을 넣는다. 순서/참조 누락·교체·미래 결속 참조는 서명이 유효한 LOCAL TEST 복사본에서도 거절된다. 결속 이전 원문을 수정하거나 소급 주석하지 않는다. 다른 기존 독립 legacy 진단을 이 사용자 관측으로 자동 채택하지 않으며, 그 진단/복구 경로를 새 결속 조건으로 막지도 않는다.

관측 카운터는 기존 누적 창 그대로다. 이 참조는 원래 사용자와 관측 **domain의 연관**이지 모든 누적 이벤트/FD의 사용자 소유, 모든 thread/fork/공유 FD table·SCM_RIGHTS, 전체 process birth/FD-VMA 또는 완전 GPU 반환의 증명이 아니다. 새 원문의 `process_birth_verified`·`complete_FD_VMA_history`·`physical_authority`·`accounting_eligible`는 false다. 기존 exact580 ALL3·독립 allocation/end/fence·완전 inventory 경계도 유지한다.

옛 Create/관측에 새 필수 표지를 소급하지 않는다. 이전 commit의 LOCAL fixture journal 1,240개를 읽기 전용 SQLite로 열어 원래 public key/서명 원문을 기준 parser와 현재 parser로 재생했고 결과와 파일 bytes가 같았다. 이것은 **로컬 역사적 fixture 호환성**이며 실제 클러스터 authority의 증거가 아니다. CPU 원문/record ID와 기본40프로그램 byte도 별도로 대조한다.

## 검증·범위·다음

새10사례는 두 actor 방식, 발행/응답 유실·저장 누락, 원래 frame 외 비소모, 새 Start 재검사·Owned 정리, 위조/누락/순서/옛 원문, 관측 참조와32경쟁을 다룬다. 양성 GPU/OS/current는 명시 TEST port이며 실제 ELF·서명 journal·로컬 pidfd/원문 I/O만 사용한다. 준비 fixture의 reader 순서·합성 OS 범위·미ACK·import/closure/format 보정은 보존하며 이전 source 통과를 최종에 합산하지 않는다. 최종 수집/실행/통과·전후 source·package·보존 해시는 [봉인 증거](../evidence/original-user-observation-binding-2026-10-19.json)를 따른다.

새 hook/map·host 권한·노드/RBAC/OS/driver/제품 설치/제품DB·DB35 변경이나 실제 pilot/GPU 시험은 없다. SQL001..062·uv.lock·원본11·동결45·역사적 Raw/서명·Unknown180/source196/oldGap/Credit/slot을 보존한다. 새 kind의 **실제 source/archive/headACK 전달 및 원래 live source 수용은 아직 완료하지 않았다**. 기존 GSP/archive 전달 회귀를 그 증명으로 대체하지 않는다.

**다음 개발·시험 P1-O3/R2-A:** 이 원래 사용자/관측 참조를 기존 source/S1·archive/headACK/유실·재전송·keyless 복구에 전달하고, 사용자 thread/FD/VMA·dup/fork/shared table/위임의 실제 수명과 결속한다. 다른 constructor/MIG·exact580 완전 지원·독립 allocation/end/fence·pool/firmware 지연 완료도 남았다. 이어 실제 사용자 GPU/LWS의 기존 중앙 **비영 정산/지원 다중노드 → 동일 설치 P2 → 고정 P3/RC·최종 안정 source 전수**로 닫는다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·새 source/project 우회·선택 기능 확대는 없다. **첫 배포판 미완료**다.
