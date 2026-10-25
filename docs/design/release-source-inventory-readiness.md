# Release source 자격을 열기 전 기존 inventory 검증

2026-10-25 · v0.829 후속 / schema064 · 기준 `f99db05e`.
[직전 실제 중앙 전환](storage41-central-runtime-rollout.md) · [검증 기록](../evidence/release-source-inventory-readiness-2026-10-25.json).

## 구현과 경계

`OriginalGPUReleaseSources`는 기존 driver의 `current()`로 신원만 확인하고 release source 세 개의 자격·outbox를 열 수 있었다. 실제 ALL 조회의 지원 여부는 나중 inventory 호출에서야 드러났다. 현재 Spark의 ALL 거절을 다시 호출해 확인하지 않고, 이 실행 순서의 로컬 구현을 보완했다.

같은 원래 owner의 metadata lock 안에서 source slot 부재를 검사한 뒤 **구체 `OriginalGPUDriverInventory.inventory(driver)`를 먼저 호출**한다. 이어 현재 권한·원래 driver slot·source slot을 재검사하고, 성공해야 기존 세 source를 연다. 인스턴스에 전달된 inventory callback으로 이 검사를 건너뛰지 않는다. 부분 source 설치 뒤 원래 owner slot을 보존하는 기존 동작은 유지한다.

이것은 새 backend·새 권위가 아니라 **기존 필수 조회의 시점 변경**이다. 신원 확인만으로 조회 지원을 추정하지 않는다. 잘못된 architecture·지원 불가/ALL invalid argument·권한·포화/목록/ABI 실패·현재성 상실은 release 자격을 열기 전에 거절된다. 새 profile·wire·source/key/epoch·회계기·SQL 변경은 없다.

시작 시 **quiescent를 요구하지 않는다**. 적격 inventory가 비영 메모리를 보고해도 source 설치는 가능하다. 결과는 저장·캐시하거나 pre-Close witness로 사용하지 않는다. 실제 Close/physical fact의 독립 kernel end·claim·FD/VMA·fence·현재 inventory 재검사는 그대로다. 성공한 조기 조회도 물리 반환·실행 허가·정산 증거가 아니다.

이 위치는 **전체 여정의 중앙 예약/claim 이전 preflight가 아니다**. 이미 존재하는 예약·원래 claim을 조회 실패로 해제하지 않는다. Unsupported backend를 지원되는 것으로 만드는 변경도 아니다. RM USER v1은 계속 진단이며 공식 release 실행의 대체 backend가 아니다.

## 시험 결과와 초기 실패

새 시험 34개는 실제 로컬 ctypes TEST ELF와 lock을 사용한다. device/root/infrastructure·source 입력은 TEST이며 실제 GPU·pilot 수용이 아니다. 지원 오류·구조체/목록·메모리 unavailable·architecture 거절, 비영 inventory 수용, 조회 후 권한/owner slot 변경, callback 우회 거절, 32개 동시 설치 중 한 번의 조회/세 source 열기, metadata close 뒤 새 인스턴스 미채택을 검증했다.

관련 **8개 전체 파일 309수집/309실행/309통과(신규34)**, setup/call/teardown 927개 통과, 원래 pytest/driver exit0이다. 경고2개, pytest wall249.57초, JUnit case 합247.392초다. 전체 프로젝트 수집·전수 실행은 이번에 하지 않았다. 같은 4304파일 SHA를 최종 실행 전후 대조했다. 실제 기존 API·로컬 mTLS·journal/outbox 복구·pre-Close 및 과거 signed shape·RM 진단 거절 회귀를 포함하지만 입력 GPU/kernel 증거는 TEST다.

최종 fresh `/tmp` PostgreSQL session fixture1개는 종료됐고 해당 경로 잔여 `postmaster.pid`는0이다. 보존35DB·실제 DB·cluster/helper·BPF·GPU·서비스·노드·설치/전환 작업은0이다. Ruff check/format3파일·제품1파일 mypy·diff 검사가 통과했다. SQL001..064·uv.lock·원본11·동결45는 보존했다.

초기 결과는 최종 통과에 합산하지 않는다.

- 최초 예비32개는 TEST `target` fixture import 누락으로 setup 오류32개였다. import 보정 뒤 예비32개가 통과했다. 두 예비의 원본 로그는 대화 출력이며 별도 파일로 봉인했다고 주장하지 않는다.
- 최초 관련8파일은309수집,308통과/1실패·exit1이었다. 기존 source 결합 시험의 “조회0회” 기대값을 “자격 열기 전1회”로 바꾸고, fact 원문0·bind/rebind 추가 조회0·원래 claim 보존 검사는 유지했다. 별도 단일 진단1실패도 같은 원인이다.
- 그다음 실행은309수집,212 call 실행 중209통과/3실패, setup 오류97개·exit1이었다. 시험용 상위 디렉터리가0775여서 원래 경로 검사가 거절했다. 앞서 환경변수 문제로 추정한 안내는 정정한다. 보안 검사를 완화하거나 제품 코드를 바꾸지 않고, 새0700 짧은 `/tmp` fixture에서 같은 최종 소스를 다시 실행했다.

관련 세 전체 실행은 각각 source 전후 동일이다. 처음과 이후 소스의 차이는 기존 TEST의 조회 횟수 기대값 하나이며, 환경 오류 실행과 최종 실행의 소스는 동일하다. 초기 전체 실행·환경 오류·최종 실행의 collection/phase/JUnit/PID/birth/terminal/source SHA와 정적 검사는 `/tmp/gp-release-readiness.xX1FRQ4P/audit-result.json`의35참조에 결속했다. 감사 SHA는 `55ec04ca3d9a4ca7b3e060c719ba27268646351c8fb624576a7173ebda799bf1`이다. `/tmp` 보존을 영구 backup/RPO 수용으로 표시하지 않는다.

## 배포 상태·미완료 조건·다음 티켓

이번은 **제품1모듈·TEST2파일의 로컬 변경**이다. 직전 중앙4개·Spark 설치907은 당시 검증된 불변 payload 그대로이며 **이번 코드는 아직 설치/전환하지 않았다**. 이번 새 cluster 현재성 조회도0이므로 직전 DB149 보존·Ready를 새 실측으로 재라벨하지 않는다. 완료한 supply/install/import/actual64/CAS를 반복하지 않았다.

다음 필수 티켓은 계속 **P1-O3/R2**다. exact580의 명시적인 적격 inventory/physical backend와 대상 allocation/backing/공유·위임/지연/end/fence 계약을 닫고, 같은 원래 실제 user/source/epoch/holder의 실행 전 S1·Raw/archive/headACK·응답 유실/재전송·키 없는 재시작/current를 수용해야 한다. 이번 가드만 배포해 unsupported 문제를 해결했다고 하지 않는다. 완료한 probe 확장이나 ALL/reset 재시도도 다음 작업으로 잡지 않는다.

이후 기존 중앙의 실제 비영 GPU/LWS 정산·지원 다중노드 → 같은 P2 공식 offline/TLS/분리 DB/API·CLI·worker/복구 → 고정 P3/RC와 최종 전수 회귀는 필수 잔여다. 역사 Raw/Gap/Unknown·Credit·slot을 새 source/tenant·timeout/SQL로 우회하지 않는다. **첫 배포판은 미완료**다.
