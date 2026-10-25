# 모든 backing alias의 원래 client 저장소 수명 연결

2026-10-25 · v0.829 후속 / schema064 · 기준 `8e907daa`.
[검증 기록](../evidence/client-storage-backing-links-2026-10-25.json) · [앞 사용자 저장소 연결](client-storage-user-window.md).

## 구현

기존 backing 뷰는 foreign·pre-cut·전이 복제 참조를 이미 보존했지만, `ClientStorageUserView.client_storage`는 본인의 선택된 Root만 포함했다. 원문이나 alias가 사라졌던 것은 아니다. 이번에는 **그 backing의 모든 alias와 Root별 저장소 수명을 명시적으로 연결**해, 외부 alias의 미완료 상태가 사용자 Root 필터에 가려지지 않도록 했다.

기존 `runtime_rm_user_backings`의 `ReferenceStorage`는 원래 `Reference`와 같은 해석 결과의 `Storage` 객체를 직접 참조한다. `BackingStorage`는 원래 `Backing` 및 그 전체 참조 순서를 유지한다. `ClientStorageUserView.backing_storage`에만 연결하며, 이전 Root/VMA/context 모드의 뷰 타입·필드와 기존 Backing 필드는 바꾸지 않는다.

같은41 Raw의 `storage.original.original is root_inventory`와 원래 Root 객체 신원을 확인한다. 관측 저장소와 미관측 Root가 전체 Root를 중복·누락·겹침 없이 나누는지 **사용자 필터와 무관하게** 검사한다. 각 참조의 원래 Root를 사용하고 PID·숫자 client handle·주소·시각으로 다른 객체를 채택하지 않는다. Root나 birth 미관측은 각각 별도 사유와 None으로 유지한다. 같은 handle의 새 Root는 이전 저장소를 가져올 수 없다.

native 참조 종료, 저장소 free 진입/반환, Root/firmware 관측, backing/import/FD-VMA/위임은 서로 다른 증거다. 두 clock을 비교해 선형화하지 않고 원래 객체와 각각의 미해결 정보를 보존한다. 새 링크의 physical/accounting flag는 생성 인수로 올릴 수 없는 false다. 전부 native Free됐거나 저장소 반환이 관측돼도 backend·독립 end/fence·정산 권위를 발행하지 않는다.

기존 Raw COMMIT→decode→held-user 선별/current 순서 안에 연결했다. 새 source/key/epoch·센서/hook·mode/profile·wire frame·API·journal·회계기·SQL 변경은 없다. 재전송은 같은 Raw를 사용하며 새 파생 링크를 과거 서명 원문에 삽입하지 않는다.

## 최종 로컬 검증

같은4307파일 SHA의 **관련7전체파일183수집/183실행/183통과(신규33)**, setup/call/teardown549개 통과·원래 pytest/driver exit0이다. pytest wall1798.81초, JUnit case 합1796.373초, 경고3개(FastAPI/Starlette2·명시 fork 시험1)다. 전체 프로젝트 수집/전수는0이며 과거 통과 수를 합산하지 않았다.

신규31개 단위 시험은 foreign source/recipient·열린/종료 native 참조·저장소 미관측/진입/반환·pre-cut·전체 alias·누락/중복/겹침·다른 decode·Root 복사·숫자 handle 재사용·동시8독자·새 interpreter의 동일 Raw 재해석을 다룬다. 새 프로세스의 재해석은 live custody 복구나 물리 권위가 아니다. 나머지 신규2개는 직접/actor 경로에서 Raw COMMIT 뒤 불일치 coverage를 주입해, 원문·Gap·원래 정리는 남고 사용자 뷰는 생성되지 않는지 검증한다.

기존 관련 시험에는 실제 로컬 S1·API(TestClient)·새 `/tmp` PostgreSQL·archive verify/export·중간 응답 유실/keyless outbox 복구와 원장·예약·quota·비영 Credit hold 보존이 포함된다. kernel/OCI/GPU/source 입력은 TEST이며 실제 pilot GPU·같은 사용자 GPU 정산의 증거가 아니다. 최종 PG session fixture1개는 정상 종료했고 해당 fixture 경로의 잔여 postmaster.pid는0이다. 보존35DB는 조회/시작/migrate/신호하지 않았다.

Ruff check/format4파일·제품2모듈 mypy·diff 검사가 통과했다. 초기 예비29개 통과는 최종 소스/숫자에 가산0이다. 이후 cold interpreter 보조 시험2개 중1개가 TEST module 경로 미전달로 실패했다. TEST 자식에 부모 sys.path를 명시하고 최종 전체7파일을 실행했다. 이 예비 출력들은 대화에 있으며 별도 원본 로그 파일로 봉인했다고 주장하지 않는다. 제품 가드를 완화해 고친 실패는 아니다.

감사 `/tmp/gp-alias-storage.EPI0BESN/audit-result.json`, SHA `ce4f62efd2bc618c1f7e80dbb350cdf04d92aa357e953011a6ed73c8e2669c25`의18참조가 collection/phase/JUnit/PID/birth/terminal·전후 소스·정적 검사·현재 환경 읽기를 결속한다. 별도 합성 material 생성 profile1회는 pytest/GPU/DB 시험에 가산0이다. `/tmp` 자료는 영구 backup/RPO 수용이 아니다.

## 현재 환경과 배포 구분

기존 current parent fdfa7ba3…/head810f4fa8…을 사용하고, 실제 subject·namespace UID·node/helper metadata를 두 번 대조했다. **14명령/14 exit0**, workstation1·Spark 모두 Ready/표시 GPU용량1, Spark helper UID5a209c69…/restart3이 기존 기록과 같다. driver label은 각각610.43.02/580.178.04로 표시됐다. 이는 label·metadata 관측이지 실제 loaded module/ABI·exec 권한·설치 무결성·GPU 증거가 아니다.

이번 실제 exec/BPF/arm·GPU/source·DB·설치/중앙 전환 변경0이다. 이번2모듈과 직전 readiness 수정은 아직 배포하지 않았고, 중앙4개·Spark는 이전907 불변 payload를 유지한다. 이번 metadata 읽기를 새 중앙 Ready/DB149 보존 수용으로 재라벨하지 않는다. SQL001..064·uv.lock·원본11·동결45·역사 Raw/Gap·Unknown/Credit/slot을 유지한다.

## 미완료 조건과 다음 개발·시험

**P1-O3/R2:** 이 전체 참조→원래 저장소 연결을 포함해, 같은 실제 user/source/epoch/holder의 source/S1·Raw/archive/headACK·재전송/재시작/current 및 exact580의 allocation/backing/공유·위임/지연/firmware 완료와 독립 end/fence를 적격화해야 한다. 이 파생 링크나 모든 free-return을 적격 inventory로 올리지 않는다. 기존 RM v1은 계속 진단이며 NVML ALL/physical gate는 그대로다.

후속 작업은 새 선택 수집기나 mode 추가가 아니라 **동일 실행의 composite 증거와 현재 중앙 심사의 결합**이다. 완료 actual64·공급/설치/CAS·ALL/reset 반복으로 대체하지 않는다. 기존 중앙 실제 비영GPU/LWS·지원 다중노드 → 같은 P2 공식 offline/TLS/분리 DB/API·CLI·worker/복구 → 고정 P3/RC·최종 안정 소스 전수는 필수 잔여다. **첫 팀 배포판 미완료**다.
