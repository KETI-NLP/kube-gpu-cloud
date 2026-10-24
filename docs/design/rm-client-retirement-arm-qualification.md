# 원래 client 관측의 ARM C·비장착 verifier 적격성

2026-10-24 · v0.829 후속 / schema064 · 기준 `ae193e7114ccc2bb7d7a888f6222f22bef9b4b38`.
[검증](../evidence/rm-client-retirement-arm-qualification-2026-10-24.json) · [수집기](rm-client-retirement-collector.md) · [현재 상태](status.md).

후속 [실제 perf 등록/정책 보정](rm-client-retirement-perf-policy.md)에서 이 kernel의 notrace 보호·EINVAL22를 확인했다. 아래는 당시 ARM/비장착 범위의 이력이며, ftrace 제한 제거 판단에는 perf 정책 조건이 빠져 있었다. 등록 성공이나 현재 source 수용으로 해석하지 않는다.

## 실제 대상·효과와 결과

현재 Rancher subject·cluster/system/product namespace UID·Spark node/helper UID·boot·Ready·helper spec/image/restart와 기존 hostPID/read-only host root 권한을 전후 대조했다. 대상은 기존 `spark-6bd6`/`gpu-operator` helper다. driver580.178.04·kernel7.0.0-1019-nvidia·공개 배포 module SHA/loaded build ID·srcversion과 ARM GCC13도 확인했다. 새 kubeconfig/RBAC/Pod/Secret/PVC·mount·노드 설정·서비스·OS/driver 변경은 없다. 비밀 값·커널 주소·관측 원문을 출력/커밋하지 않았다.

[새 ABI 계약](../../packages/agent/src/gpu_platform_agent/rm_client_retirement_abi.py)은 해시 고정 공개9파일을 한 번의 bounded/no-follow 읽기로 검증한다. 원래 두 struct 전체와 typedef alias·함수 prototype을 추출해 **headerless/ARM64 little-endian LP64 전용** C6565byte/SHA `63e404dad160eecfa63ab2e119905b8d5a43c9590d3fb13f12a04d54f5614dd8`를 만든다. 구현의 public read 길이/offset도 이 계약의 상수를 참조한다. 임의 C 입력·다른 offset·다른 함수를 받거나 compiler를 제품 실행 경로에서 자동 실행하지 않는다.

Spark의 native ARM GCC에 이 공개 C를 **표준입력·syntax-only·nostdinc**로 전달해 두 prototype·12offset·크기/폭의16 assertion을 실제 통과시켰다. 잘못된 offset·pointer 폭·prototype3개는 각각 예상 exit1로 거절됐고 양성은 exit0이었다. 실행파일/헤더 설치나 GPU 프로그램 실행은 없다. 앞 증분의 개발 호스트 LP6414조건과 구분되는 실제 ARM 선언 검증이며, 아직 **실제 사용자 인수 관측·장착/retprobe 적격성·물리 반환 증거는 아니다**.

기존 승인 map27/program14의 **비장착 검증 종류·영향 안에서**, 합성 native map3+새 map6/실제 program4를 한 번 verifier 검사했다. 333/304/308/351명령의4개 모두 실제 BPF_PROG_LOAD에 성공했고 자기 FD13개를 닫아 원래 FD 집합으로 복귀했다. 프로그램은 기준점과 byte-for-byte 같으며 수정 후 생성 결과/실제 적재 입력 SHA도 같다. 실제 JIT 상태는 별도 조회하지 않아 수용으로 주장하지 않는다. **perf event/link 등록·arm·표본·GPU 호출·source/S1·DB/Unknown 작업은0**이다. 이때 native Scope/map은 합성이므로 실제 allocation/fence 권한이 아니다. 완료62 장착을 반복하지 않았다.

## ftrace 목록을 kprobe 등록 가능성으로 쓰던 결함

두 함수는 실제 Spark의 `available_filter_functions`에는 없었지만, `/proc/kallsyms`에서 정확한 `[nvidia]` text symbol로 하나씩 존재했고 읽은768개 kprobe 금지 범위에도 들지 않았다. [ftrace 계약](https://docs.kernel.org/trace/ftrace.html)은 이 목록을 ftrace가 처리·추적할 수 있는 함수 목록으로 정의한다. [kprobes 계약](https://docs.kernel.org/trace/kprobes.html)은 별도로 symbol name 해석과 blacklist 기반 등록 거절을 설명한다. **따라서 ftrace 목록 부재만으로 kprobe 불가능을 확정하던 사전조건은 잘못된 가정이었다고 판단했다.** 반대로 심볼 존재/금지목록 제외만으로 등록 성공을 확정하지도 않는다.

기존 공통 trace의 목록 검사를 `validate_functions()`로 그대로 추출해 **모든 기존 profile의 정책은 유지**했다. 정확한 새 client trace만 고정 compiled/loaded build·ARM/version·정확한 두 text symbol/module/유일성/정렬·읽을 수 있는 비어 있지 않은 blacklist·현재성 전후 검사를 사용한다. private address는 판단에만 사용하고 반환/출력하지 않는다. 다른 함수·offset·모듈·subclass를 받아들이거나 kptr 제한/blacklist를 변경하지 않는다. 읽기 실패·hidden/중복/foreign symbol·금지 범위는 map 생성 전에 거절한다. 최종 등록은 커널이 결정하며, 새4지점의 trap/return-probe 영향은 기존 ftrace 경로와 비교해 실제 수용해야 한다.

이번 제품의 `_compiled_profile`·`_loaded_profile`·`kprobe_sites`·`_abi` 네 함수도 공개 코드 SHA `3aee43ac85d404b3ef27831be5d57325b83900a88e237578f57e2ed3a963a0cb`로 같은 helper 메모리에서 직접 실행해 통과·자기 FD 복귀를 확인했다. 새 모듈을 host에 설치한 것은 아니며 실제 prefix3d7913d9/중앙9b591ea4에 이번 코드가 공급됐다는 뜻도 아니다.

## 로컬 회귀·기록·보존

최종 동일4250파일 SHA에서 **17전체파일532수집·532실행·532통과(신규32)**·1596phase·JUnit 합136.168초·pytest/driver exit0·실패/오류/skip0·기존 경고2다. 신규 시험은 bounded public file/읽기 경쟁·해시·symlink/FIFO/상한, 선언의 누락/중복/include 주입 거절, ARM 전용 C 생성, 정확한 symbol/module/정렬·blacklist 경계·현재성·주소 비출력·closed override를 다룬다. 기존4 bytecode/34·42 해석/39 수집/VMA/context/Root/close/common trace와 기존 S1 wire를 회귀했다. Ruff/format6파일·mypy4모듈·diff4검사도 통과했다.

새 test 추가 patch의 문맥 불일치 후 파일이 없던 예비 명령은 exit4/실행0이었다. 다음255는254통과/1실패였으며 ABI 검사가 공통 loader의 cleanup 보호 안으로 이동한 뒤 `started/closed` 상태를 더 정확히 검사하도록 기대를 고쳤다. 이후 안정 소스로 전체 관련532를 실행했고 예비/과거 수를 합산하지 않았다. 기본 실행 경계의 첫 인증 조회 실패1도 보존했고, 승인된 네트워크 실행 경계에서 현재 신원을 확인한 뒤 진행했다. 원래 기록은82명령/81 exit0/1 exit1이며, 이 중 성공한 실제5단계는각16명령이다. 예상 gcc 음성3의 exit1은 pytest 실패나 위 command 실패 수가 아니다.

감사 `/tmp/gp-client-arm.bzTDhpoi/audit-result.json` SHA256 `409b79022314bf6821cfaef7d96a4b364266781f6c61e1bbbef0b50c0c4d81d9`/117참조가 실제 current/컴파일/metadata/비장착/제품 사전조건·bytecode 동일성·원래 collection/phase/JUnit/exit/소스 SHA를 결속한다. `/tmp`를 영구 외부 backup/RPO로 수용하지 않는다. 전체 프로젝트 수집/전수·새PG·source/DB/Unknown/Credit/slot·중앙 회계·공급/설치/rollout·GPU/reset은0이며 SQL001..064/uv.lock/원본11/동결·역사 Raw/Gap·35DB를 보존했다.

## 다음 필수 개발·시험

**P1-O3/R2:** 적격 공개 두 함수의 새4link를 현재 대상/권한·trap/return 영향·고정 코드와 기존 승인 범위에 대조해 단회 비활성 실제 등록·miss·자기 FD 정리를 수용한다. 이번 비장착9/4를 실제4link/66link 수용으로 올리지 않으며 완료62를 자동 반복하지 않는다. 원래 Scope 없는 합성 native map으로 관측/회계 권위를 만들지 않는다.

그 다음 qualified collector42의 공식 source/S1/Raw COMMIT/archive/headACK/유실·재전송/재시작/current와 **같은 실제 사용자/source/epoch/holder**의 target deferred free/GSP·독립 allocation/backing/공유·위임/FD-VMA/end/fence를 연결한다. 적격 중앙 심사·기존 usage/release/원장/Credit 비영GPU 정산·지원 다중노드/진척·ETA/stop/drain→동일P2 공식 offline/TLS/분리 DB/API·CLI·worker 사용자여정/복구→P3 동시/in-flight·민감 공동 복구/RPO-RTO·안정 소스 최종전수/RC는 모두 필수 잔여다. 404/Pod 종료/누락/timeout/fixture/서명/ACK/호출0·새 source로 옛 Gap이나 Unknown/Credit/slot을 보정하지 않는다. **첫 배포판은 미완료**다.
