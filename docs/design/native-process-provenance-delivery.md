# v0.780 — 원래 사용자·관측·source 참조의 기존 내구 전달

P1-O3/R2-A의 [원래 사용자/관측 결속](original-user-observation-binding.md)을 기존 observation source·outbox·API·archive/head/ACK·원문 복구로 전달한다. 새로운 source/키/journal/DB 표/회계기·hook/map/host 권한을 만들지 않는다. 기존 중앙 usage/release·원장·Credit 및 현재 권한·CAS·멱등성·불변 원문/감사 경계는 그대로다.

## 생산 계약

`native-process-provenance-v1`은 기존 `NativeDiagnostic` 경로의 한정된 전달 schema다. 원래 서명된 `GSPRelayBound → GPUProcess → GPUDriverProcess` 세 원문을 그대로 담는다. 원래 native journal key의 서명/domain·scope·record ID·payload hash·순서를 검사하고, 사용자 boot/target/custody·process digest·사전 전달 정책의 source 등록/revision/epoch/허용 Pod·같은 capture-ready 참조를 대조한다. source key와 native key도 구분한다. 빠진 전체 capture/intent 이력까지 받았다고 주장하지 않는다.

실제 publisher는 같은 원래 S1을 전부 재생한 뒤, 기존 **Create 이전** 전달 정책에 결속된 등록/목적지/outbox만 사용한다. unbound 옛 이력에는 정책을 소급하지 않으며, 그 때문에 기존 독립 GSP 진단 복사를 막지도 않는다. 원래 key/등록/목적지나 outbox inode 변경을 새 source로 채택하지 않는다.

한 batch의 session ID는 원래 세 서명 원문의 projection에서 결정적으로 유도한다. 새 Start·추가 관측·재시도·수신 시간으로 바꾸지 않는다. 기존 크기 상한을 그대로 지키며 새 envelope만 기존 observer key로 서명한다. native 원문의 재서명·타임스탬프 갱신·프로세스 재발견·관측 재arm은 없다. 기존 GSP session ID와 충돌하면 복사 전에 거절한다.

API는 현재 source 권한 아래 기존 원자 저장·head/ACK·감사·archive를 재사용한다. 한 batch의 `Closed`는 **이 전달 자료가 끝났음**만 의미한다. 사용자/관측 종료·NRI 연속성·물리 반환·재실행 차단을 뜻하지 않는다. 기존 `NativeDiagnostic`과 마찬가지로 source receipt의 신선함과 실제 이벤트 현재성은 별개이고 event freshness/allocation generation은 Unknown이다. 다른 schema가 같은 session을 차지하면 기존 불변 conflict 경로를 따른다.

원래 owner/사용자/관측을 잃은 뒤에도 같은 signed bootstrap/S1과 기존 원문 writer lock·사전 전달 정책을 검증하는 `RuntimeGSPRawRecovery`가 이 자료를 복사한다. native private key·runtime·살아 있는 사용자나 새 관측은 필요하지 않다. outbox에 이미 있는 envelope·ACK·archive witness는 observer signer 없이도 기존 lookup-before-retry로 재검증한다. source 철회는 전달/조회 권한을 되살리지 않는다.

## 증거 수준과 미완료

수신자는 전달된 세 서명 원문의 관계만 검증한다. `native_key_attested`·`native_history_complete`·`physical_authority`와 원래 `process_birth_verified`·`complete_FD_VMA_history`·`accounting_eligible` 등은 모두 false다. 생략된 S1 전체·실제 key custody·모든 사용자 thread/FD/VMA/위임·누적 관측의 이벤트별 소유권을 증명하지 않는다. 기존 exact580 전체 inventory·독립 allocation/end/fence·host FD/VMA와 중앙 적격 심사는 여전히 필요하다.

새 시험은 원래 서명/원문 참조, 두 actor 방식, source/Pod/capture/순서/권위 위조, COMMIT 전후 복사 유실, 기존 중앙 영수증 lookup, 실제 로컬 TLS의 hostname/SNI/CA·POST 응답 유실, archive 읽기, signer 없는 outbox 재시작, native key 없는 원래 S1 복구, 중앙 24경쟁 및 프로토콜 충돌을 다룬다. 활성 Credit/예약/원장/quota가 변하지 않는지도 대조한다. **실제 로컬 ELF·서명·SQLite·새 `/tmp` PostgreSQL·API/archive/TLS**이고 양성 GPU/OS/current는 명시 TEST port다. 실제 pilot TLS·사용자 GPU/LWS·물리/정산 수용이 아니다.

최종 수집/실행/통과·고정 source·준비 실패·package·보존 해시는 [봉인 증거](../evidence/native-process-provenance-delivery-2026-10-20.json)를 따른다. SQL001..062·uv.lock·원본11·동결45·역사적 Raw/서명·보존DB35·Unknown180/source196/oldGap/Credit/slot을 보존한다. 실제 클러스터/제품DB/DB35·노드/RBAC/OS/driver/설치 변경은 없다.

**다음 개발·시험 P1-O3/R2-A:** 이 참조를 실제 사용자 thread/FD/VMA의 dup/fork/shared table/SCM_RIGHTS·위임 수명 및 기존 원래 native/typed 세대에 직접 결속한다. 숫자 PID/FD의 사후 join·Create 완료/worker 신원·ACK로 전체 birth/반환을 대체하지 않는다. 다른 constructor/MIG·exact580 명시적 완전 지원·독립 allocation/end/fence·pool/firmware 지연 완료·원래 live source/S1 실제 수용이 남았다. 이후 같은 실제 사용자 GPU/LWS의 기존 중앙 **비영 정산/지원 다중노드 → 동일 설치 P2 → 고정 P3/RC·최종 안정 source 전수**로 종료한다. 완료한 OS/ALL3/같은 승인 반복·진단 승격·oldGap/Unknown 소급·새 source/project 우회·선택 기능 확대는 없다. **첫 배포판 미완료**다.
