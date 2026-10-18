# v0.733 — 원래 f6f698f 전수의 실제 종료·실패 보존

2026-10-18 KST·[원문·독립 감사](../evidence/original-full-closure-v0733-2026-10-18.json). 원래 coordinator57080과8worker가 모두 실제 종료했다. source f6f698f/1713개·681파일 **21525수집/21525 call/21525 teardown·21524통과/실패1/오류0/skip0·원래 actual exit1**이다. 마지막 full6은 exit0이며 worker 순서의 exit는0/0/0/0/0/0/1/0이다. 종료된57080은 다시 poll/재시작하지 않는다.

실패는 `tests/test_nri_s1_pilot_rollback.py::test_same_head_competitors_issue_only_one_delete[0]`의 scope 테이블 미생성 경쟁이다. 원래 source의 실패를 그대로 보존한다. [수정/재열기 호환 보정의 최신353통과](rollout-version-reopen-v0733.md)는 다른 소스의 로컬 관련 시험이며 원래 전수의 통과로 가산하지 않았다.

독립 audit83930 actual exit0은 **결과 일관성 감사 성공**이지 전수 성공이 아니다. 각 worker의 실제 collection·원래 파일/파일 내부 순서·start events·setup/call/teardown 원문·report·JUnit ID/outcome·기존 runner result를 별도로 재계산해 대조했다. 원래 source1713 전후SHA·main f6f698f clean/frozen·보존45/원본11도 확인했다. source-proven11개의 UUID4 TEST display 규칙만 사용했고 selection/outcome/timeout을 바꾸지 않았다.

오래 걸린 full6의 non-threaded V4 callback 사례는 변경 없이1731.888899초 뒤 call 통과했고, 해당 worker도 끝났다. 기존5bdb283 실행의1720.631605초는 대기 진단 참고일 뿐 현재 통과로 대신 쓰지 않았다. 원래 process에 신호/ptrace/재시작0이다. 별도로 교착해 종료한 최신 related351/PID140703과 혼동하지 않는다.

이 종료 감사로 **원래 reader 때문에 main을 고정하던 조건만 해소**됐다. 최신 source1714/682파일21544는 수집만·최신 전수 통과0이고 실제 제품718/사용자GPU/비영 중앙 정산·첫 배포판은 미완료다. 다음은 최신353통과·닫힌 계약/재열기 코드와 이 기록을 검토·커밋하고 정상 fast-forward 통합→source/보존 자료/작업 트리 재검증→고정 최신 전수와 새 payload 설치물 준비다. 실제 수용은 P1의 동일 사용자GPU/LWS/source/S1·독립 적격 전체 allocation/end/fence/FD-VMA/기존 중앙 비영 정산·다중노드→동일 설치P2→고정P3/RC 순서다.
