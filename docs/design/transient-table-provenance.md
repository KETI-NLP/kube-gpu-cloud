# 일시 객체 행과 현재 task 표의 관측 provenance 분리

2026-11-03 KST · 기반 `9ff1dabe` · v0.829 후속 / schema066 · P1-O3/R2.
[직전 계약](late-original-cohort.md) · [검증](../evidence/transient-table-provenance-2026-11-03.json).

## 실제 원래 owner에서 확인한 분기

직전의 별도 probe를 owner 성공으로 취급하지 않고 같은 원래 owner에 값 없는 고정
mm/VMA 실패 분기를 연결했다. 사전 검사1회는 첫 완전 cut과 기존 인프라 FD 권한 심사
7회를 지나 후행 완전 cut까지 도달했다. 78,068ms 뒤 거절한 곳은 mm flags 일치가
아니라 **두 task cut 모두에 없는 직접 관측 행에 FD와 VMA 양쪽을 요구한 조건**이었다.
고정 분기만 바꾼 중간 수명이므로 직전 모든 실패가 해결됐다고 소급하지 않는다.

서로 다른 전역 iterator는 각자 kernel task/file/mm 참조로 행을 읽지만 원자적인
호스트 전체 snapshot은 아니다. 두 task cut 사이에 나타난 행의 상대 종류가 없는
상황을, 현재 살아 있는 task의 불완전 표와 같은 상태로 취급할 필요는 없다. 반대로
이를 종료·비GPU task·빈 상대 표로 선언해도 안 된다. 이번 변경은 그 구분을 자료에
명시하고 **실제 관측한 행을 그대로 보존**한다. 첫 보정 후의 두 번째 원래 owner는
78,103ms 뒤 후행 cut의 `mm-opening-gap`으로 거절했다. 최초 task 목록에만 남는
과거 관측도 현재 task와 분리해야 한다는 같은 수명의 직접 근거를 확보해 최종 보정했다.

## 구현 계약

`Metadata`에 `fd_table_observed`/`vma_table_observed`를 추가했다. 기존 양성 표 및
검증한 NULL/빈 표는 True다. 두 task cut 모두에 없고 한 종류의 양성 직접 행만 있는
incarnation은 관측한 종류만 True, 상대는 False다. opening-only task도 당시의
task 사실과 직접 행을 보존하며, 현재 상대 표를 읽지 못했으면 False를 유지한다.
표가 둘 다 없더라도 양성 opening task 사실은 남는다. 상대 count0은 관측 행 수0이라는
뜻이며 빈 table의 양성 증거가 아니다. task/공유 관계/종료 상태를 발명하지 않는다.

결합기는 모든 framing/session/seq/중복/PID/TID/정확 ns-birth/완전 VMA count·범위,
전체 행 수와 task 상한을 계속 확인한다. **closing task의 양성 표·strict empty FD
reader·mm/VMA coverage**와 원래 late-cohort 인계 조건은 그대로다. 양쪽에 존재하는
task의 신원/flags 동등성도 유지한다. closing 목록은 원래 전역/targeted cut에서 직접
수집하며 별도의 허가 출처가 아니다. 과거 opening-only 자료를 현재 table 약속으로
승격하지 않으며, 미관측 표를 읽은 것으로 대체하지 않는다.

보호 FD/매핑이 하나라도 있으면 closing task 신원과 기존 현재 권한/cgroup 심사가
필수다. 따라서 상대 표가 미관측인 보호 행은 계속 거절한다. 기존 보호 사실 소실·
신원/birth/공유 변경·단회 finish 재시도 금지도 유지한다.

중앙 회계를 호출하지 않는 기존 admission consumer도 두 flag의 정확한 bool 타입,
closing task 부재·보호 행 없음·양성 직접 행 또는 opening task 사실 존재·미관측
종류 count0을 재검사한다. 현재 task의 표를 미관측으로 위장하거나 보호 행을 넣으면 거절한다.
이 분기는 task 허가나 물리 반환 사실을 만들지 않는다. 전역 관측은 현재 보호 객체
심사의 보조 자료일 뿐, driver/kernel/queued backing이나 연속 allocation/fence를
대신하지 않는다. 기존 strict 반환/독립 end 검사·중앙 usage/release/원장/Credit는
변경하지 않았다. 과거 Unknown이나 원래 Gap을 해제/삭제/소급 증명하지 않는다.

6개 고정 mm 실패 code identity도 유지한다. opening/closing/leader/shared/private/NULL
분류만 가능하며 PID/FD/경로/인자/예외 문구/locals는 출력하지 않는다. 분류는 권위가 아니다.

[Linux iterator 구현](https://raw.githubusercontent.com/torvalds/linux/v6.8/kernel/bpf/task_iter.c)의
순차 열거·참조/lock 수명과 제품의 공개 BTF/완전 decoding 경계를 대조했다. 이번 변경은
프로그램/ABI/권한/서비스/노드 설정을 추가하지 않고 기존 metadata 자원을 재사용한다.

## 초기 생성 조건 검토

root device boundary 설치는 원래 cgroup root에서 외부 GPU 접근에 영향을 준다.
현재 사용 주체를 확인하는 사전 검사를 없애는 방법은 채택하지 않았다. 초기 metadata
daemon/소유 parent 정상 종료와 실제 GPU grant/물리 반환 조건은 계속 분리한다.
새로운 더 높은 kubeconfig나 routine 재승인은 요구하지 않는다.

## 검증 기록

최종29전체파일 **1,442수집/1,442실행/1,442통과·신규24**다. 별도collect1,442/실행0과
JUnit ID가 일치한다. 제품 TEST1,434/운영자8·43 SHA·370.65초·실패/오류/skip/중복/
잔여PG0·경고2종·Ruff check/format5파일/mypy 제품3파일이다. 현재 프로젝트 전수는
미실행이다. 초기151/161/166 및 이전 코드의 관련1,437통과는 최종 수에 더하지 않는다.

새24 TEST는 고정 실패 분류, closing 보호 행 거절·위조 provenance/행 수/flag 거절,
전역 raw decoding을 지나는 일시 행·opening-only 양성 사실과 미관측 표의 보존을
확인한다. BTF/Root/BPF 응답은 명시 TEST이며 실제 로컬 CPU pidfd/경쟁/재시작을
포함하는 기존 전체 파일도 재실행했다. 새 /tmp fixture만 사용·보존35DB 시작/접근0다.
원래 custody 클래스/사전 검사 AST와 기존 permission 본문(추가 provenance guard 제외)을
대조해 strict 반환·현재 권한 경로의 불변을 별도로 확인한다.

공개 메모리 검증 코드의 첫 로컬 빌드는 중간 보고서 이름과 O_EXCL 충돌2회가 있었다.
host 효과 전 오류이며 이미 생성한 공개 파일2개를 같은 재생성 바이트와 대조했다.
기존 자료 덮어쓰기·실제 효과 재전송은 없었다. 이 기록도 성공 시험 수에 가산하지 않는다.

중간 코드의 통과나 metadata 검사만으로 첫 배포판 완료를 선언하지 않는다.

## 최종 실제 원래 owner 수용과 미완료 범위

같은 승인 W1 boot/helper·system namespace/native14·Memory stage/2611 prefix를
대조했다. 설치된933 중 불변929 root/mode/SHA와 변경11 원문/SHA를 결속해 전체
유효 Python940을 원래 새 owner 메모리에서 실행했다. 최종 공개 코드 압축119,044바이트/
SHA를 검증했다. 실제 node940 설치나 source/중앙 payload 갱신으로 표시하지 않는다.

최종 코드의 사전 검사 **1회가 118,553ms 뒤 `accepted_readonly`**다. 첫 완전 cut·
기존 FD 권한7회·후행 완전 cut·최종 holder/current까지 통과했다. 고정 code identity
계측의 collect0.646초/finish3.564초·ELF hash10,087회/누적85.013초는 중첩 포함이며
합산하거나 별도 통제 성능 수용으로 주장하지 않는다. 만료된 원래 plan은 metadata
심사용일 뿐 현재 사용자 실행 허가로 사용하지 않았다.

중간 서로 다른 코드의 두 원래 수명은78,068/78,103ms 거절·최종 하나만 사전 검사
수용이다. 중간/최종의 slot/claim0·journal 불변·GPU/사용자 호출0을 확인했다.
실제 root boundary 장착·native 사용자 실행·독립 allocation/fence/반환·비영 정산은
이번 수용 범위가 아니다. 기존 strict 반환이나 Unknown의 해제를 대체하지 않는다.

세 원래 수명 모두 daemon exit0/parent JobRemoved(done)·Memory 자격0·Pod/NetworkPolicy
각2개, 총6개 UID/RV 조건부 정리·제어 세션 exit0을 확인했다. 각 별도 helper에서
원래 S1/process/unit/cgroup/route/빈 native root와 당시 기존 로그5/6/7개 inode·bytes·
SHA를 독립 대조했다. 마지막 총 로그8개를 보존했다. 공식GET4/source6/옛401×4/
원문92·Unknown 보류180/청구0/GPU예약2·원래 API/DB/PVC/Ready3/user-worker0/가드를
유지했다. SQL66/uv.lock/원본11/동결45/보존35DB와 이전333 private 참조 검사를 보존했다.

다음 **P1-O3/R2: 보정 전체940의 필요한 공식 offline 공급·같은 승인 범위 실제 적용과
원래 native/독립 제어 인계**다. 이번에 수용한 단독 사전 검사를 또 독립 gate로 반복하지
않고, 현재 실행 binding/권한·독립 allocation/fence/반환→실제 GPU/LWS·기존 중앙 비영
정산/다중노드→동일P2 공식 여정→P3 배포·장애·복구/RC와 최종 전수로 이어간다.
더 높은 kubeconfig·추가 GPU 필수·Unknown SQL/timeout·별칭/quota 우회·선택 기능
확대 없이 첫 팀 사용 배포판의 기존 종료 조건을 유지한다.
