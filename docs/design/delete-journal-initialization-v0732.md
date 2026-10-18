# v0.732 — DELETE journal 초기화 경쟁 직렬화

2026-10-18 KST·기준 f383146/제품 소스f6f698f·schema062. [실제 시험·원문 감사](../evidence/delete-journal-initialization-v0732-2026-10-18.json). 기존 실행 중인 main 전수는 건드리지 않고 별도 작업트리에서 구현했다. 제품718/기존 Spark 설치·권한·driver·source·예약/회계/Unknown/35DB의 실제 변경0이다.

## 원인·계약·최소 수정

원래 전체57080의 rollback 경쟁 사례에서 발생한 `OperationalError: no such table: scope`와 같은 경로를 결정적으로 재현했다. writer가 O_EXCL로 빈 `s1-pilot-delete.sqlite`를 노출한 직후 정지시키고 status/step reader를 실행하면 두 경우 모두 schema 생성 전 read-only `_validate`에 진입한다. 단순 시간 부족이나 PostgreSQL·실제 Kubernetes 삭제 실패가 아니다.

기존 private journal 디렉터리를 O_DIRECTORY/O_NOFOLLOW/O_CLOEXEC로 열어 **초기 파일 생성 전부터 schema/scope commit·검증까지** 비차단 flock을 유지한다. read-only는 shared, mutable constructor는 exclusive이며 잠겨 있으면 `S1PilotDeleteInitializationBusy`로 즉시 거절한다. 디렉터리 private 검사와 held/named dev/inode를 재대조하고 모든 종료에서 자기 directory FD를 닫는다. 새 lock 파일/daemon·sleep/poll/retry·API/SQL 경로·잡힌 오류를 성공으로 바꾸는 처리는 없다. 파일만 만든 뒤 file lock을 거는 방식은 이미 노출된 빈 파일의 경주를 막지 못하므로 사용하지 않았다.

lock은 constructor 초기화만 보호하며 DELETE 또는 외부 통신 전체를 둘러싸지 않는다. 이후 현재 권한·원래 UID·SQLite/CAS·최대1 DELETE·불변 이력·Unknown 응답 비재시도는 기존 경로 그대로다. 기존8journal 스키마/내용·SQL001..062/uv.lock·보존45/원본11은 변경하지 않았다. Linux local flock 계약이며 서로 다른 구버전 writer가 이 새 lock을 따르지 않는 혼합 버전 동시 접근까지 안전하다고 주장하지 않는다.

프로세스가 초기화 중 죽으면 kernel이 자기 lock을 놓지만, 이미 노출된 빈 journal은 **그대로 보존하고 read-only/step이 계속 실패하도록 둔다**. 손상된 원문을 없는 작업으로 간주하거나 자동 복구/삭제/SQL 초기화하지 않는다. 완전히 commit한 뒤 외부 호출 전 실패한 경우는 새 status의 operation/head를 사람이 명시적으로 채택해 재개할 수 있다. 예전 -1 CAS로 재개하는 것은 여전히 거절된다. 이 수정은 crash-safe atomic rename이나 모든 손상 자동 복구를 구현한 것이 아니다.

## 실제 시험 결과

- 최초 sandbox 2건은 fixture Unix socket bind 거절로 끝났으며 제품 경쟁 재현으로 가산하지 않는다. 같은 수정 전 2사례를 로컬 socket 허용 환경에서 실행해 **scope 테이블 경쟁2건/actual exit1**을 재현했다.
- 최소 수정 뒤 같은2건 통과/exit0. 추가7건 중 처음6통과/1실패는 재시작 시험의 오래된 -1 CAS 사용을 기존 제품이 거절한 결과다. 제품 CAS를 완화하지 않고 시험에서 새 status를 확인하도록 바로잡았다.
- 최종 신규 **7수집/7실행/7통과·실패/오류/skip0**: status/step 초기화 경쟁2, busy writer의 파일/transport0, commit 뒤 실패·명시적 fresh-CAS 재시작, creator 프로세스 종료·lock 해제/불완전 원문 보존, flock I/O 실패·FD 정리, shared read-only 무변경/외부 호출 전 mutable 거절.
- 관련 pilot **12파일148수집/148실행/148통과·실패/오류/skip0·actual exit0**. 기존 같은 head 경쟁3회·응답 유실/Unknown 비재시도·UID/권한/정리 이력 계약도 포함한다. 위7건은148에 포함되며 더하지 않는다. 관련 시험은 새 `/tmp` SQLite/Unix socket·fake API만 사용했다.
- ruff/format/mypy1 source/전체 collection 4명령 exit0. 수정 소스 **682파일21532수집만**이며 수정 소스 전수 실행/통과0이다. 이전 main의21525·관련148·v734 MODEL6/실제 GPU metadata 관측을 새 전수 통과로 가산하지 않는다.

생산 변경은 journal1파일23줄 추가·새 TEST1파일7사례다. 기존1713개 source 중 나머지1712개의 SHA는 같고 새 source1714개다. 실행별 source 전후 SHA·collection/JUnit/actual exit를 대조했으며 비밀/실제 DB·클러스터 자격을 주지 않았다.

## 원래 전수·통합·다음 개발/시험

원래 main f6f698f 전수57080은 계속 유지했다. 이 증분의 봉인 snapshot은 **21525수집·부분18874 call/18874 teardown·call 통과18873/실패1**이며 최종 결과 파일은 아직 없다. full7은 실제 exit1이고 원래 scope 오류를 그대로 보존했다. 독립 재현·수정 관련148통과로 원래 실패를 지우지 않는다.

main은 마지막 원래 reader 종료까지 고정한다. 문서 및 구현 branch를 각각 검토·커밋하고 작업 트리를 깨끗하게 유지한다. 다음은 같은57080의 최종8worker/raw collection/report/JUnit/source 감사→검토된 수정 통합→새 고정 소스의 최종 전체 회귀와 같은 입력 공식 설치물 준비다. 기존 native 입력은 바뀌지 않았지만 Python payload는 변경됐으므로 새 설치물/기존 pilot 적용 수용을 완료했다고 표시하지 않는다.

P1-O3/R2는 [직전 동일 실행 V6/census 증거](paired-v6-census-comparison.md)를 원래 사용자 source/S1·독립 allocation/end/fence/전체 대상/FD-VMA와 적격하게 연결해 실제 사용자GPU/LWS·기존 중앙 비영 usage/release/원장/Credit/지원 다중노드를 수용해야 한다. 이후 동일 설치P2 공식 여정/복구→고정P3 장애/upgrade/민감 backup·restore/source revoke/RPO·RTO/runbook/RC다. 부분 참조 종료/metadata0/fixture를 whole physical 반환·fence·전체 제품 완료로 승격하지 않는다. 첫 배포판 미완료다.
