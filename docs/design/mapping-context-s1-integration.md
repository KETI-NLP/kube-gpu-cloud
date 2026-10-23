# Mapping 생성 경로를 원래 S1·사용자·중앙 원문에 연결

2026-10-24 · v0.829 / schema064 · 기준 b8d5a3cc, 원래 객체 보정 b40eb0bb 재사용.
[검증](../evidence/mapping-context-s1-integration-2026-10-24.json).

후보63ff9ab3를 main의 b40eb0bb 위에 충돌 없이 통합했다. 병합 후 수용된 비문서2225입력의
SHA와 새profile의 순수import/39frame·358992byte 일치를 확인했다. 이 대조는 시험 재실행이
아니며 실제 새 산출물/설치/클러스터 수용도 아니다. 아래 후보/미설치 경계는 그대로 유지한다.

## 구현과 닫힌 형식

별도 공개 ABI/ELF 분석과 로컬 capture 후보를 기존 package에 연결했다. 기존
`rm_vma_custody_capture`와 `rm_vma_mmap_program`에 명시 선택을 추가하며 평행 capture/
회계기나 새 source는 만들지 않는다. 새 파일은 `rm_mapping_context_program`,
`rm_mapping_context_decode`, `rm_mapping_context_custody_decode` 3개다.

새 profile `runtime-original-rm-vma-context-1024/v1`, mode
`rm-native-task-vma-context-1024`는 **39frame/358992byte/62link**다. 기존35/37frame과
54/58link는 그대로다. 원래 Root31+joint6에 context counter64/row3072를 추가했다.
원래 3개 typed resource map(8byte value)·task incarnation·NVFP/file birth generation을
같은 소유 FD/mapID/owner/CPU로 묶는다. 새 context 선택은 joint=True일 때만 허용한다.
기존 mmap bytecode 두 골든과 공식 6/10-program verifier plan은 유지한다.

setter/resolver entry-return은 생성 시점의 원래 resource/task/file 세대를 관측한다.
resolver 반환의 fget 보유 중에만 공개 file.private_data를 확인하며, put 뒤인 setter
반환에서는 file을 다시 역참조하지 않는다. 성공 control-device 분기만 결속하고 다른
경로/누락·실패/중첩·overflow는 unresolved 또는 원래 Gap다. 주소 재사용에는 원래
file final-free 이력과 전체 generation CAS가 필요하며 사후 FD/주소 조회로 채택하지 않는다.
mmap은 entry에서 원래 context token을 선택하고 return에서 같은 세대를 확인한다.

새 private map4개의 value 용량 합은13856byte이고 mmap thread48→56의 추가512byte,
추가 trace 상태128byte를 구분한다. 이는 map value 산술이지 kernel/perf/JIT overhead나
CPU 성능 측정이 아니다. 원문에는 private pointer가 아닌 bounded64개 safe row만 실린다.
새 node-global4지점은 setter/resolver entry/return이며 실제 장착하지 않았다.

## 같은 원문·현재성·사용자 경계

`OriginalRMHistoryCapture`/원래 actor port·native admission/seal·S1 Read intent·Raw COMMIT을
재사용한다. COMMIT 뒤 같은 Root/task/resource/file 객체에서만 순수 해석하고 PID/thread/
현재성 전후 검사를 유지한다. 사용자 view의 mmap/joint/context unresolved tuple은 원래
객체 그대로이며 서로 다른 clock/ordinal 영역을 합치지 않는다. 동등한 별도 graph/task/
file/context/mmap 객체는 원래 참조로 대체할 수 없다. 보유 객체 상실 시 Raw는 보존하고
user view는 발행하지 않으며 같은 Gap/CAS/멱등 경로로 닫는다.

기존 evidence registry·process window·FIRST 사전검사에 명시 형식만 추가했다. v3는
여전히 정확한 ALL을 필수로 하며 실패 뒤 v2로 전환하지 않는다. 전송은 기존 API/archive/
outbox/headACK/서명/부분 chunk 경로다. 원문 조각 완료 전에는 Raw가 없고 완료 후에는
End/Cleanup 조각이 남아도 Raw가 존재할 수 있다. missed 증가는 원문 진단으로 보존하며
감소/소유 신원 교체는 거절한다. 정상 완료에 필요한 miss0 gate는 기존 그대로다.

## 실제 로컬 시험과 실패 이력

원래2개 실행의 중복 없는18전체파일 **473수집/473실행/473통과**(새 형식194),
1419phase·pytest/driver exit0다. 신규 경로12파일254/JUnit792.246초와 기존 호환/
verifier6파일219/JUnit224.551초를 구분하며 경고는 각각2개다.
각 source4171 SHA는 자기 실행 전후 같다. 두 실행 사이 차이는 수동 TEST3파일의
mapping_context=False 추가뿐이며 제품15모듈과 앞12파일 TEST SHA는 동일하다.
**두 전체 저장소 SHA가 같거나 단일 명령473인 것으로 주장하지 않는다.**
Ruff/format34파일·mypy15모듈·diff 통과·각 새/tmp PG 정리/잔여0이다. 기존 격리
subprocess 시험은 이전 형식 decoder의 원래 객체 재구성을 검사하고 새 profile의 실제
클러스터 재시작 수용은 아니다. 별도 로컬 API·archive/ACK 유실·keyless outbox 재시작·
부분 철회·동시 중복/순서 뒤바뀜·비영 Credit/예약/원장 불변을 검증했다. 유실 주입은
기존 sequence4 배치 ACK이며 새 Raw의 첫 조각 ACK를 특정 주입한 시험이라고 하지 않는다.

최초87사례는85통과/2실패였다. 새 TEST의 Raw/종료 조각 위치 가정과 missed 증가 거절
가정을 바로잡고 증가 보존1건을 추가했다. 별도 기존102는96통과/6실패, verifier117은
115통과/2실패였고 모두 수동 SimpleNamespace의 새 필드 누락 AttributeError다. 실제
생성자의 기본 False를 시험 모형에 명시했으며 제품 guard/default를 완화하지 않았다.
단일 wire 재현1실패·위 실패·예비166/146·main454는 최종473에 합산하지 않는다.
문서 전 감사 `/tmp/gp-context-integration.eESKkhrR/audit-result.json` SHA
`cbdc30638de15b67d33638b232d72c9b677582ba65be9907bbf044f9166b3d5c`/108참조가 원래 source/terminal/phase/JUnit/정적/실패를 결속한다.

## 실제 수용과 다음 개발·시험

이번 실제 cluster/host/BPF/GPU/서비스/DB·source/key/설치 변경0·전체 프로젝트 전수0다.
모든 physical/accounting/complete-lifetime flag는 false다. mapping 생성 연결이나 VMA
close는 전체 backing/end/fence가 아니며 API404·관측 부재·합성 Raw·ACK로 Unknown을
해제하지 않는다. SQL001..064/lock/원본11/동결45·보존35DB·역사 Raw/Gap/source365를
보존하고 새 회계기/timeout 해제/새 project 우회는 없다. 기존 중앙 usage/release·원장/
Credit만 사용한다. 실제 이전 중앙 image에는 새39 parser가 아직 공급되지 않았다.

다음 **P1-O3/R2**는 기존 공식 verifier의 명시 context plan/실패·소유 정리 시험,
정확 offline/중앙39 공급·현재 권한/UID/boot·4지점 영향 대조, 실제 원래 source/S1/Raw/
archive/headACK/유실·재전송·재시작/current 연결이다. 적격 독립 backing/allocation/
공유·위임/pool/deferred/GSP/end/fence와 실제 같은 사용자 LWS/GPU 비영 중앙 정산·
다중노드는 계속 필수다. 이어 동일 설치P2→P3 공동복구/무결성/RPO-RTO/동시·in-flight/
최종 전체 회귀/RC이며 **첫 배포판은 미완료**다. 완료된 cordon 질의/복제 복구나 단독
metadata/기존 설치를 다음 작업으로 반복하지 않는다.
