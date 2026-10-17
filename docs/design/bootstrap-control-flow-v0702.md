# v0.702 — bootstrap 제어 예외 보존과 원래 정리

기준 `d76085d4f5a4a9c0fc9b3ab9d07d02fdfd4eadee` / DB schema062. CPU 서비스 생성자가 원래 정리 후 KeyboardInterrupt/SystemExit까지 일반 bootstrap 거절로 감싸던 경로를 보정했다. 기존 creator lease처럼 제어 예외는 같은 객체로 전파하고 일반 오류 비공개 처리·현재 권한·CAS·원래 close/drain·소비 lease는 유지한다. 실제 고정 source 관련10파일 **327 수집/327 call 실행/327 통과·신규6·실패/오류/skip0**, 원래 collection/report/JUnit ID 일치·source1707 전후SHA/기존1705 불변·mypy680 포함14 gate 통과다. 이전 source 순서 재현273통과·분리 후보6통과는 합산하지 않는다. 최신 전체677파일 **21468개는 수집만·전수 실행/통과0**이다. 원래 CPU publication 거절과 과거 RPC bootstrap 실패의 역사적 원인은 미확정이다. 제품690/마지막 수용694·새 배포/GPU/정산0·후보697 철회·첫 배포판 미완료를 유지한다.

## 구현 계약

OriginalSandboxService 생성자의 기존 BaseException 정리는 그대로 실행한다. 정리가 성공한 뒤 일반 Exception만 기존 SandboxServiceError from None으로 감싼다. KeyboardInterrupt/SystemExit 등 제어 예외는 bare raise로 같은 객체·종료 의미를 전파한다. 원래 creator lease의 예외 처리와 일치하며 기존 lost/closed를 되돌리지 않는다. close가 거절되는 경우의 기존 동작은 바꾸지 않았고 성공 정리·반환을 추정하지 않는다.

AST 대조는 이 exception 선택 분기만 바뀌었음을 확인했다. 기존 현재 권한·신원·CAS·lease·close/drain·서명/원문 보존·native 효과의 조건은 그대로다. 소켓 경로 재사용·unlink·새 관측/권위·원장·회계기·quota/Credit 변경을 추가하지 않았다.

## 실패·소유권·재시작 시험

새6개 계약은 등록된 listener2개 단계와 owner/plan을 포함한4개 완성 단계 각각에서 KeyboardInterrupt/SystemExit/일반 오류를 주입한다. 원래 소유 FD만 닫기·socket/원문 inode와 bytes 보존·빌린 creator/daemon pidfd 유지·원래 lease lost·닫힌 서비스 재시작 거절·멱등 close를 확인한다. 일반 오류의 private 문자열은 비공개로 유지한다. 실제 신호나 native 작업 취소는 하지 않는다.

저장소를 바꾸기 전 private 계약6개는4실패/2통과였다. 제어 예외4건이 일반 거절로 바뀌는 실패임을 원본 traceback에서 확인했다. 첫 분리 후보 시도는 EOF 개행1바이트의 strict preflight 오류로 시험0이었고 원본을 보존했다. byte-exact 분리 후보6통과는 예비 결과다. 실제 저장소 적용 뒤에는 서비스/RPC/creator lease·직접 소비자·CPU launch·BPF/MRO10파일327개를4개 비중복 shard에서 새로 검증했다. 예비6/이전273을327에 합산하지 않는다.

## 원래 실패와 구분

이전 v701 고정 source의 원래 앞선8파일273개는273통과·오류/skip0·1769.79초였다. 원래 CPU unwind[publish] 거절은 재현되지 않았다. JUnit/source-case 대조는 기존 source-proven UUID display 규칙만 사용했고 runtime 신원이나 증거를 정규화하지 않았다. 이273은 이번1707 source의 통과가 아니다.

초기 중단 뒤 RPC[nan]의 실제 오류는 nan 주입/RPC 전 서비스 생성 거절이었다. 제어 예외가 같은 일반 거절로 변환되는 동작은 controlled TEST에서 입증했지만, 당시 원본 예외 문맥이 없어 역사적 원인이라고 단정하지 않는다. 원래 CPU publication의 rejected=True 원인도 미확정으로 유지한다. 이후 전수에서는 실제 실패 문맥을 보존하고 재실행 통과로 원본을 덮지 않는다.

## 실제 수용·보존

LOCAL/TEST·새 `/tmp` PostgreSQL만 사용했으며 실제 cluster/host/GPU/배포·민감 전달·중앙 정산·보존35DB 변경0이다. 실제 제품은image690/마지막 수용694이고 철회한697은 재표기·승격하지 않는다. SQL001..062·uv.lock·원본11·동결45·native·역사 서명/원문·기존 dump·Unknown180/예약/Credit/slot/oldGap을 보존했다. API404·관측 누락·Pod 종료·timeout·fixture/ACK를 물리 반환이나 fence로 해석하지 않는다.

현재327 관련 시험과 정적14관문은 닫힌 결과다. 전체21468은 수집만 완료했으며 전수 통과·실제P1/P2/P3/RC 수용이 아니다. 상세 원문 SHA 참조는 [증거](../evidence/bootstrap-control-flow-v0702-2026-10-17.json)에 둔다.

## 닫힌 최종 검토

실제 review process exit0·10개 관문 통과·source1707 SHA 동일·변경12경로 및 기존406개/이번136개 private SHA 참조를 확인했다. 비밀 패턴 검사도 통과했다. 검토 원문은 증거의 closed_review에 기록한다. 이전 원인 미확정 실패를 해소하거나 전수·실제 GPU/정산·첫 배포판 완료로 판정한 것은 아니다.

다음 **CI/P1-O3:** 커밋 고정 source21468건을 새로 전수 실행하고 원래 CPU publication/bootstrap 거절의 문맥·단계 증거를 대조한다. 관측 만료만으로 재시작하거나 부분 통과로 후보를 승격하지 않는다. 대기 중인 전달 범위와 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3/RC가 남는다. OS/설치 반복·oldGap/Unknown 소급 해제0이다.
