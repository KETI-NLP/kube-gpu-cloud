# S1 SQLite outbox 입력 경계 — v0.144

2026-09-22 KST. [v0.143 입력 조건 카탈로그](nri-s1-cve-prerequisite-catalog.md)의
SQL/DB 후속 검토다. S1 canary는 등록 JSON·서명 키를 owner-only/no-follow 파일로 읽고,
고정 TLS Kubernetes API에 현재 principal/cluster/node/boot를 조회한 다음,
로컬 SQLite outbox를 열어 검증한다. 그 뒤에만 한 번 NRI Unix socket에 접속한다.
이 실행 경로에서 tarfile 추출이나 외부 명령 실행 호출은 찾지 못했다. 정적 코드 경로
검토이지 의존성 전체나 미래 배포판의 도달성 증명은 아니다. Kubernetes 응답은 크기
제한을 두고 파싱하지만 그 네트워크/TLS 구현의 취약점 전부를 배제하지 않는다.

기존 outbox는 owner-only 디렉터리와 파일 모드만 확인한 뒤 SQLite를 열어
`CREATE ... IF NOT EXISTS`를 실행했다. 기존 파일에 추가 virtual table/view나
동명으로 바뀐 trigger/table이 있어도 사전 거부하지 않았다. 이제 파일이 현재 UID의
단일 링크 정규 파일인지 검사하고, 연결 직후 `trusted_schema=OFF`를 확인한다.
SQLite 객체의 type/name/table/DDL을 이 버전의 고정 스키마와 대조하여 예상 밖 객체나
변경된 정의를 거부한다. 등록된 원장의 기본 불변 객체가 빠진 경우도 거부한다.
중단된 빈 초기 생성은 나머지 객체를 재생성하고, 과거 형식의 archive 보조 객체만
없는 원장은 기존 tail을 보존하며 보강한다. 이 실패는 NRI socket 연결과 원격 전송
전이며 원장을 자동 삭제하거나
Unknown·Credit·slot을 해제하지 않는다. 중앙 usage/release·회계 경로는 그대로다.

[SQLite 공식 보안 지침](https://www.sqlite.org/security.html)은 신뢰할 수 없는 DB 파일에
`trusted_schema=OFF`를 연결 직후 설정하도록 권고한다. 이 조치는 완전한 SQLite
샌드박스나 FTS5 CVE 수정이 아니다. 특히 SQLite가 기존 파일의 `sqlite_schema`를
읽고 파싱하는 순간의 위험, 같은 UID가 검사와 open 사이에 경로를 교체하는 경쟁,
파일 내용/행 변조에 대한 서명·원격 head 검증의 한계는 별도다. 로컬 snapshot
rollback은 기존 중앙 ACK/head 비교 때 격리하는 계약을 유지한다. 이번 결과로
`CVE-2026-11822`/`11824`나 나머지 34개를 비노출/수용으로 판정하지 않는다.

[검증 기록](../evidence/nri-s1-outbox-input-boundary-2026-09-22.json): 추가 FTS5
virtual table·view·바뀐 trigger/table·누락된 필수 trigger, hardlink/symlink는 합성
`/tmp` 파일에서 거부; 정상 부분 초기화·과거 archive 스키마·서명 tail 재시작은 통과했다.
관련 outbox/archive/canary 56건은 별도 `/tmp` PostgreSQL fixture를 사용해 통과
(경고 2), 전체 4,323건은 수집만 했다.
격리된 개발 환경의 합성 시험이며 고정 v0.139 S1 이미지 재빌드/재스캔이나
실제 cluster/host NRI·보존 DB 변경은 없다. S1 `NotReadyForApproval`, P1-O3/V1/V2
미수용이다.

다음은 이 변경을 반영한 별도 고정 이미지의 독립 스캔과 동일 배포판 수정 가능성,
남은 CVE/first-party license 결정이다. registry pull digest·대상 아키텍처·현재
PSA/RBAC·host 영향은 승인 범위와 대조한 뒤 실제 수용 시험으로 분리한다.
