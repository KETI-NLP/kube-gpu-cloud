# 원래 관측의 현재 읽기 묶음과 기동 전 중단

2026-11-08 · 중앙/gateway `3e2de0ec`, native 설치 `5ec9cace`/986파일, schema068.
[현재 상태](status.md) · [검증](../evidence/original-observation-read-batch-2026-11-08.json).
첫 배포판 완료나 정상 사용자 GPU·비영 정산 수용을 뜻하지 않는다.

## 실제 실행에서 확인한 지연

새 deployment `3693d502-4575-411f-8454-7ecb9a087b52`, group
`29ec9d89-0c3c-4104-bc98-4c392c06f705`, attempt
`6865d783-17d4-4195-9e4b-4642ead5ed7f`를 같은 설치·프로젝트에서 실행했다.
기존 issuer/subject/audience/역할은 유지하고 새 자격만 1,800초로 발급했다.
실행 자격은 준비900+start-window300+할당60+drain120=1,380초를 포괄했다.
제공자 종속·새 RBAC·source 회전·driver/reset 변경은 없다.

변경 NRI 이미지로 실제 observer2와 publisher2가 현재 raw/headACK 장벽을 통과했다.
관측 예산은 Spark439초/workstation1 427초였고 둘 다 정상 제한 수명 종료/exit0이다.
준비15라운드/151.101초 이후 첫 bind intent까지 약156초가 더 걸렸다.
`start_before=16:29:46.152000Z`보다 늦은 `16:30:24.291045Z`에 첫 bind를 요청했고 거절됐다.
서버의 NewAdmission은 `now < start_before`를 요구하므로 이 시간으로는 기동 계약을 만족하지 못한다.
원격 원래 frame은 상세 예외를 노출하지 않아 **그 거절의 유일한 원인**이라고 단정하지 않는다.
같은 실제 Spark에서 해당 member/template의 읽기 전용 compile은 통과했다.

native activation/start·사용자 GPU·정상 비영 정산은0이다. 원래 frame2 exit0/자격 제거,
원래 S1 24,576바이트 불변·NRI 소켓 uid/gid0/mode0755 독립 확인·직접26 UID 정리와
system Pod/quota0을 확인했다. Pod 부재를 물리 반환 증거로 쓰지 않는다.

## 구현 계약

기존 장벽 한 노드·한 라운드에서 NRI 현재 조회가 중첩7회 호출되고, 두 노드·두 라운드로
paired Ready 한 번에28회가 됐다. 이를 원래 source별 전후 현재 조회 한 쌍으로 묶는다.
paired Ready 한 번에4회이며, **두 교차 노드 읽기 라운드는 그대로**다.
helper의 ready/plan 파일·local outbox prefix·publisher 중앙 prefix의 실제 읽기도 그대로다.
실제 Rancher 지연 개선과 새 기동 성공은 별도 실제 시험 전까지 주장하지 않는다.

- `OriginalObservationReadBatch`는 같은 실제 reader/link/API/journal/등록을 가진 원래 인스턴스만 받는다.
  PID/thread·객체/policy pin·불변 event head를 실제 IO 전에 확인한다.
- 시작과 끝에서 원래 NRI source/Pod UID/spec/image·node/boot·현재 subject/GET/log 권한과
  coordinator receipt를 검사한다. 중간 helper/local/publisher IO도 각자의 현재 exec 권한·실제 subject,
  UID/spec/등록·원문/서명/head/ACK·파일과 응답 한도 검사를 수행한다.
- 문맥은 최대2읽기 뒤 종료한다. 오류가 난 문맥은 재사용/finish할 수 없다. 재호출은 새 전후 검사다.
  fork/thread·완료/닫힌 문맥·가짜 boolean 대체를 거절한다. `close`는 읽기 문맥만 닫으며 관측/native를 종료하지 않는다.
- Pending은 private IO 없이 false다. 읽는 동안 Ready가 돼도 그 호출은 false이며 다음 호출이 새로 검사한다.
  typed 관측 종료만 false로 처리하고 다른 노드·graph도 검사한다. 권한·전송·UID/head 오류는 감추지 않는다.
- 두 라운드와 모든 source의 끝 검사를 마친 뒤 전체 binding/head와 현재 group/LWS/member/deadline을 재검사한다.
  native 효과마다 이 전체 장벽을 새로 수행한다. 권한/Ready 토큰 캐시나 start-window 연장은 없다.
- legacy 개별 reader/link 경로의 전후 검사는 유지한다. 중복 회계기·allocation/fence/반환 권한은 추가하지 않는다.

변경은 개발 호스트의 공식 실행·읽기 도구다. 이 변경만으로 native986/source4/NRI 이미지의 재설치나
권한 확대가 필요하지 않다. 같은 설치 후보 정렬과 공식 설치/사용자 여정은 P2에서 실제 수용해야 한다.

## 실제 정리 중 publisher 경쟁

원래 UID의 첫 GET 뒤 controller가 객체를 제거해 transport의 두 번째 GET이 부재인 경우를 구분했다.
typed `PublisherAbsentBeforeDelete`는 DELETE 미전송만 나타낸다. 같은 journal의 실제 DeleteIntent/UID/path,
현재 GET 권한·현재 부재와 CAS head를 대조해 `Absent`만 기록한다. 가짜 DeleteReply·DELETE 재시도는 없다.
replacement·권한 철회·전송 오류·다른 writer의 head 변경은 거절한다. 이미 전송한 DELETE의 응답 유실은
기존 원래 결과/재시작 절차에 남기며 이 예외로 바꾸지 않는다. 부재는 native 종료/물리 반환 증거가 아니다.

## 완료 경계와 다음

관련10전체파일449수집/449실행/449통과·신규36, 실패/오류/skip/중복0·경고4·498.60초다.
새 `/tmp` PG 종료·Ruff/format9·mypy7모듈을 확인했다. 초기307/52 PG 오류·실행 중 pin 변경과
다음449/TEST1실패·52 PG 오류는 별도 보존·미합산이다. Unix socket sandbox EPERM과 Pending false의
옛 TEST 단언을 보정한 뒤 전체10파일을 고정 소스로 재검증했다. 전체 저장소 수집/전수는 아직이다.

이번 중단은 기존 공식 custody→원래 S1 재실행 거절/불변 봉인→기존 source의 적격 기동 전 검증→
별도 개발 관리자 계정의 현재 권한/CAS·원자 회계/감사 결정으로만 처리한다.
계정 분리는 독립된 사람의 심사가 아니며, 과거 미측정 Unknown·영구 retirement·물리 반환/정상 정산 false는 유지한다.
최종 실제 결과와 시험 수는 연결 검증 자료를 기준으로 한다. 합성 fixture는 실제 authority가 아니다.
이번 사고 `e029e362-f3e2-4fd0-bdb3-532be93a47af`만 결정 `aae8b88c-4111-4018-9c7f-4f1912ead041`로
종결했다. 예약GPU2/hold780μC·연결quota6만 반환했다. 중앙 복구 CLI40개가 exit0이며 결정 전후35테이블 중
7개만 변경/28개 보존·결정 재생/최종 조회 뒤 추가 쓰기0이다. 기존 source119/과거 S1·GET8/route·노드/설치를 보존했다.

다음은 **이 읽기 묶음을 쓰는 새 원래 실행의 실제 시간·정상 사용자 GPU 결과·독립 raw/headACK·
긍정적 종료/차단·기존 비영 usage/release/원장/Credit/claim CAS**다. 완료한 이미지 공급/GET8·
source 회전·종결 사고·driver/reset은 반복하지 않는다. 지원 P1 다중노드/ETA·실패/경쟁/재시작,
같은 설치 P2 offline/TLS/분리DB/공식 사용자 여정, P3 비영 복원/고정RC/전체 회귀는 계속 필수다.
