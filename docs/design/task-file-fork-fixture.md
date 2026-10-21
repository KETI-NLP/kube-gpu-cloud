# v0.829 — 원래 전수 종료·fork FD 시험 경쟁 보정·비활성 설치 기록

기준 `26b278e` / schema062. [증거](../evidence/task-file-fork-fixture-2026-10-21.json) · [현재 상태](status.md). TEST helper 한 곳만 수정하며 제품 payload867/native/capsule/image829는 그대로다. 첫 배포판은 미완료다.

## 원래 전수의 실제 결과

원래 session79083/8driver를 source2093 `8ad815c4`로 고정해 끝까지 유지했다. **901파일27381 수집·실행,27380통과/본문 실패1/오류·skip0·82143 phase**, 7driver exit0/1driver exit1로 실제 종료했다. 별도 read-only observer도 exit0으로 종료했다. 시간/조용함/관측 만료에 따른 시험 신호·중단·재시작0이다.

자식 literal collection/모든 phase/JUnit/exit·부모 파일별 coverage·각 원래 pytest의 offline cache 입력·실제 종료/새 PG pidfile 잔여0을 감사했다. import 시점 UUID parameter11은 자식 자신의 원문으로 대조하며 부모의 다른 UUID를 같은 ID로 꾸미지 않는다. audit result `ed37c0f6`의100자료와 이전 실패/관련/산출물을 보존했다. **이 전수는 실패이며 후속 보정이나193통과로 녹색으로 바꾸지 않는다.**

## 실패 원인과 최소 보정

실패는 `test_runtime_task_file_views.py::test_real_local_dup_and_fork_reference_survives_parent_FD_close`의212행, fork 직후 첫 자식 FD 관측이다. 원래 worker는 부모가 자식 PID를 응답한 뒤 자식에서 control pipe의 writer를 닫을 수 있었다. 전체 FD table을 두 번 읽는 기존 `device_descriptors()`는 이 변화를 불안정한 관측으로 거절한다. 보호 대상 `/dev/null` FD가 그대로라는 이유로 다른 FD의 변화를 무시하지 않는다.

별도 LOCAL 재현은 gate/ready pipe로 **첫 관측과 두 번째 관측 사이**에 자식의 writer close를 강제했다. 원래 close 변형은 정확히 거절되고 writer를 종료까지 유지하는 변형은 안정적으로 관측됐다. 두 변형 모두 dup/fork·부모 FD close 후 자식 참조 유지·실제 자식 wait/종료 후 관측 거절과 worker exit0을 확인했다. 이는 LOCAL 직접 검증2건이며 pytest 통과 수나 GPU/물리/fence 권위가 아니다. private 재현 helper의 동기 loop closure에 대한 ruff B023 지적8건/exit1도 보존하며 제품 정적 성공으로 계산하지 않는다.

TEST worker의 child 분기에서 `os.close(writer)` 한 호출만 없앴다. 부모는 EOF가 아니라 명시 byte를 보내므로 writer를 자식 종료까지 유지해도 종료 프로토콜이 변하지 않는다. 자식은 fork 뒤 FD table을 바꾸지 않고 읽기 대기에 들어가며 실제 exit가 양쪽 pipe를 닫는다. sleep/retry/timeout 증가·예외 삼키기·시험 제외·생산 guard 완화는 없다.

## 최종 관련 시험과 소스

보정 후 같은 source2093 `31528b1e`의 관련4파일 **193수집·실행·통과/실패·오류·skip0·579 phase·driver exit0**을 대조했다. 원래 실패를 포함한 task-file38, mappings62, allocation-end36, kernel-custody57이다. FD slot/metadata 변화·사라진 FD·queued SCM_RIGHTS·thread-private/shared table·종료 task 거절 등 기존 회귀를 유지한다. 신규 pytest case0이며 LOCAL 직접2건·이전362/27380과 합산하지 않는다.

TEST1파일 외 다른2092 source가 같다. `runtime_gpu_mappings.py`와 모든 생산 코드·중앙 usage/release·원장·Credit·권한/CAS/멱등성/원자 감사는 변경0이다. 보정 소스의 **전체901파일27381은 새로 수집만·실행0**이다. 관련 감사15자료와 별도 전체 collection 기록을 보존한다. 보존35DB 시작/접속/migrate/신호0, SQL001..062/uv.lock/원본11/동결45·옛 Raw/Gap/봉인 불변이다.

## 같은 전수 중 완료한 실제 비활성 ARM 설치

이 항목은 별도 실제 작업 시점의 기록이며 이번 TEST 변경의 pytest 수치가 아니다. 승인된 같은 Spark/원래 helper/보안 범위에서 새 불변 prefix `/var/lib/gpu-platform/runtime-pilot-97c136058d6f0931768d1dbe7e96aa63`에 공식 V6 capsule을 한 번 offline 설치했다. payload867·의존31·CLI27·46regular/핵심 import9·native version3/config dump를 확인했다. 실제 GPU/NVML/CUDA 호출0이며 source/key/observer·runtime 활성 설정/API/worker·GPU/업무/Unknown/Credit/slot/DB35는 바꾸지 않았다.

처음 private 비교는 역사적22-manifest/parent123 subset을 전체 inventory로 잘못 간주해 실패했다. 같은22/123 subset의 원래 hash는 일치했고, 별도로 수집한 **전체 기존23-manifest/parent125**는 설치·정리 후 그대로였다. 다른 private wrapper는 기존 sidecar2/2/2/1을 단일 container로 가정해 실패했다. 원래 GET을 보존하고 로컬 해석만 수정해 Secret UID/RV/data/non-release와4 Deployment spec·Ready4/container7/image718 불변을 확인했으며 GET을 반복해 결과를 바꾸지 않았다.

외부246명령은 모두 exit0이며 성공 parent 실행10개와 위 read-only wrapper exit1 두 개를 구분한다. 원래 nonce/UID를 가진 임시 Pod1/NetworkPolicy1만 UID 조건부 삭제하고 API 부재를 확인했다. 같은 helper로 설치 prefix의 동일 inode13645699를 독립 재개방했다. capsule/새 prefix·기존 설치와 root-owned 빈 stage는 보존했다. 설치 감사281자료/result `c71236a0`이며 **제품 source-S1·물리 반환/fence·GPU/LWS 정산·P2/P3 수용은 아니다**. 기존 prefix에 재설치/덮어쓰기/무조건 재호출하지 않는다.

## 다음 P1-O3/R2-A

같은 CPU image829 archive/manifest와 공식 materializer/renderer/journal/TLS import 절차의 입력5개를 로컬에서 고정했다. private 준비 검사3건/9자료는 network·cluster·credential/journal/server 생성0, pytest0이다. 당시 adapter는 source26b와 실패한 원래 전수에 엄격히 결속돼 있으므로 **새 소스에서 그대로 실행하거나 녹색으로 우회하지 않는다**. 산출물 bytes를 재빌드/재label하지 않고 새 고정 전수의 실제 결과에 맞춰 guard만 다시 결속한다.

이 증분을 검토·커밋한 같은 코드의 전체27381을 고정 실행하고 원래 결과/종료/정리를 감사한다. 새 전수 통과 뒤 현재 cluster/node/boot/subject·제품 UID/CAS·non-release 자격/DB/archive 보존을 다시 확인해 이미 승인된 이미지 반입/ref-content/CPU smoke/원래 UID 정리와 공식 API/worker 반영을 진행한다. 완료된 Spark 비활성 설치·OS/ALL 거절·bare 진단은 반복하지 않는다.

[기존 GET7·복구 경계](runtime-class-lock-publication.md)의 `2026-10-21T01:29:08.247452Z` 관측은 Unknown6/held180µC·tenant 차단·GPU quota6범위2/2·Ready 만료이며 이후 현재 admission으로 재사용하지 않는다. [원래 signed bootstrap/S1 journal](terminal-unknown-recovery-applicability-v0618.md)의 별도 archive는 미확인이다. 새 source/project/tenant·fixture·SQL/timeout·API404/Pod 종료/관측 누락으로 이를 복구하거나 해제하지 않는다.

이어 실제 원래 source/S1/current·내구 Raw/archive/headACK/재전송·적격 독립 allocation/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 중앙 정산/지원 실제 다중노드 → 동일 설치P2 offline/TLS·분리 DB/migrate→owner bootstrap→check/API·CLI·worker → 고정P3/RC·장애/backup·restore/RPO·RTO·최종 안정 source 전수다. 새 회계기·전역 queue/heap gate·선택 기능으로 범위를 늘리지 않는다.
