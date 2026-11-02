# 완전 Python 의존 결속·실제 owner 거절 위치와 비용 확인

2026-11-03 KST · 기반 `90eafcfa` · v0.829 후속 / schema066.
[직전 실제 한계](global-host-census.md) · [검증](../evidence/complete-owner-handoff-2026-11-03.json).

## 완료한 공급과 실행 의존 검증

현재940파일/add2 payload 전체를 새7 wheel/31의존과 고정161 빌드 도구로 offline 빌드했다.
기존 정확한 public containerd 소스1,409파일의 별도 복사본에서 양 아키텍처 native3개씩을
빌드하고 공식 V6 두 캡슐을 만들었다. 각45자료·940파일·bytes/mode를 독립 대조했다.
캡슐2개와 기존 공개 도구7개를 새 backup delivery9자료에 보존했다. 기존 공급물·lock·
캐시 원문은 덮어쓰지 않았으며 새 실제 설치·source 회전·중앙 rollout은0이다.

기존933/2611과 현재940을 대조하니 변경은 **10모듈**, 불변은930파일이었다.
직전 메모리6개에 빠진 legacy 진단3개뿐 아니라 host runtime의 진단 변경1개도 포함된다.
새 wheel에서 변경10개의 원문/SHA를 추출하고 실제 원래 설치의 불변930파일은 root 소유/
비쓰기 mode·전체 SHA로 검사했다. 새 Python 프로세스의 명시적 import loader가 변경10개를
lazy import해, 먼저 구버전 모듈이 들어오는 혼합 로딩을 막았다. 프로세스·역할/허가를
이 loader로 만들지 않으며 실제 원래 owner/lease/핸들 검사는 기존 API가 수행한다.
전체940의 **유효 Python 실행 의존 검증**이지 새 native/노드 설치의 수용은 아니다.

공개 코드269,917바이트는 단일 argv 한도를 넘었다. 실제 전달 전 로컬 오류로 분리하고,
공개 코드만103,356바이트로 압축 전송해 원문 길이/SHA를 검사했다. 자격·관측 원문은
포함하지 않는다. 원래 자격 전달은 기존 Memory stage로 분리하며 새 host 파일 설치는 없다.
로컬 cold import는 파일 소유권을 명시 TEST 포트로 분리했고 실제 root 권위로 해석하지 않았다.

## 실제 원래 owner 검사와 확인된 거절

같은 W1 boot/helper·계정/exec·system namespace/native14·2611 prefix·인프라를 확인하고
원래 owner1수명에서 사전 검사1회를 수행했다. 유효940/불변930/변경10을 실제 확인했다.
78,342ms 뒤 root boundary slot/claim·GPU 실행 전에 거절했고 검사 중 journal은 불변이었다.

닫힌 product code/line 진단은 `decode_tables`의 **행의 task가 opening coverage에 존재하고
같은 ns-birth여야 하는 조건**을 가리킨다. 첫 file/VMA 쌍의 수집 중 발생했으며 최종
`finish()`나 FD 허용 심사에는 도달하지 않았다. 이번 기록만으로 새 task와 PID 재사용 중
어느 쪽인지, 첫 file과 VMA 중 어느 stream인지까지 단정하지 않는다. 권한 부족·GPU 부재·
물리 반환으로 해석하지 않는다. 이전처럼 진단 의존 누락으로 위치가 빈 결과는 아니다.

고정 함수 code identity의 자기 스레드 시간만 기록했으며 args/locals/PID/원문은 수집하지 않았다.
주요 inclusive 값은 아래와 같다. 서로 중첩하므로 합산하지 않는다.

| 함수 | 호출 수 | 누적 wall 초 |
| --- | ---: | ---: |
| preflight | 1 | 78.333 |
| original_handles | 1 | 50.323 |
| infrastructure.current | 3 | 73.468 |
| owner current | 58 | 71.536 |
| host admission | 58 | 65.173 |
| ELF 전체 hash | 5,276 | 62.144 |
| kernel process identity | 2,814 | 24.540 |
| global collect | 1 | 0.473 |

이 계측은 해당 실패 수명의 실제 비용이다. 성공 경로나 두 노드 전체 비용·성능 수용,
개선 후 속도를 뜻하지 않는다. mutable ELF/current 검사를 생략할 근거도 아니다.

## 종료·보존·로컬 시험

원래 daemon exit0·parent JobRemoved(done)·자기 Pod/NetworkPolicy2개의 UID/RV 정리/
system quota0·Memory 자격0을 확인했다. 별도 읽기 전용 helper에서 S1·원래 process/
unit/cgroup 종료·route·빈 native root·이전 로그2개의 inode/bytes/SHA 보존을 재확인했다.
GPU/서비스 중지/reset/driver/reboot·노드/RBAC/DB/PVC·Unknown 회계 변경0이다.

새 설치940 환경의 관련4전체파일 **135수집/135실행/135통과**(기존 제품115/새 운영자20),
별도collect135/실행0/JUnit 동일 ID·실패/오류/skip/중복/잔여PG0·경고2종이다.
20개는 전체 의존/소유권/누락·변조/혼합·기존 import/압축 결속의 명시 TEST 포트다.
이번 제품/script/저장소 TEST 변경0·제품 Ruff/mypy 재실행0·직전1,327은 재실행하지 않고
관련38 SHA만 불변 검증했으며 이번135에 더하지 않는다. 현재 프로젝트 전체 수집/전수0다.
초기 로컬 변경 수9개 가정 실패와 argv E2BIG는 실제 효과 전 오류로 보존했고,
실제 공급/검사에는 검증된10개와 길이/SHA 결속만 사용했다.

공식GET4/source6/옛401×4·원문92·Unknown6/보류180/청구0/GPU예약2·원래 API/DB/PVC/
Ready3/user-worker0/가드·실제933/2611을 보존한다. SQL001..066/uv.lock·원본11/동결45와
보존35DB는 유지하며 새 실제 GPU/독립 반환/비영 정산 수용은0이다.
기반4,829파일·직전 audit99참조·이번 private audit150참조를 불변 검증했다.

## 다음 필수 구현·시험 — 제안이며 아직 구현되지 않음

P1-O3/R2의 전역 stream task 수명 결합과 반복 ELF 비용을 보정한다.
task-row가 새로 나타남/재사용됨·실행 중/종료·공유/비공유 table을 양성 원래 신원과
완전 coverage에 연결하고, 보호 FD/VMA·현재 권한을 누락하거나 CPU task라는 허용 목록으로
우회하지 않는다. 전역 관측을 선형화된 snapshot이나 물리 권위로 승격하지 않는다.

해시 비용은 기존 원래 핸들과 kernel이 불변을 보장하는 **완전히 봉인된 ELF**에 한정한
읽기 전용 pin 재사용 후보부터 검토한다. 현재 PID 객체/birth/UID/cgroup/namespace·file identity/
seal·fork/교체/close 검사는 계속 새로 수행하고 mutable/unsealed ELF는 계속 전체 hash해야 한다.
역할·권한/current 양성을 cache하거나 새 회계·상태 권위를 만들지 않는다. 실제5276회 모두가
이 후보의 대상이라고 주장하지 않는다. 실패/경쟁/재시작·FD 정리 시험과 실제 원래 인계를 묶는다.

이번940 공급/단독 관측을 또 독립 gate로 반복하지 않고, 필요한 변경본의 전체 공급/적용을
원래 native·독립 allocation/fence/반환 인계와 결합한다. 이어 실제 GPU/LWS/관측/기존 비영
정산/다중노드→동일P2 공식 사용자 여정→P3 배포/복구/runbook/RC·고정 전체 회귀다.
과거 Unknown/Gap을 소급 해제하거나 새 예약·quota·같은 GPU 별칭으로 우회하지 않는다.
첫 배포판 미완료다.
