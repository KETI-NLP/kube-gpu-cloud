# 실제 R2 실행 준비·기한 만료와 부분 자원 정리

2026-11-01 · 기반 `57f99d84` · v0.829 후속 / schema066.
[검증](../evidence/operating-r2-deadline-recovery-2026-11-01.json).

## 실제 수용과 실패

workstation1 SSH가 다시 연결되고 세 노드가 Ready이며 이전 boot ID와 같음을 확인했다.
workstation1의6443은 connection refused였지만 현재 Kubernetes Service backend인
workstation2의 API를 통한 인증/조회는 정상이었다. 전원 복구 방식이나 일시 단절 원인은
이번 확인만으로 확정하지 않는다. 추가 재부팅·driver·reset·Rancher 이동은 없었다.

기존 member4/source4/설치본과 cache를 유지했다. 서버 dry-run/용량/NRI socket stat을 확인한
새 명시적 attempt 두 개를 같은 승인 native14·고정 mount/Memory stage에서 시작했다.
각 holder에서 TLS4개를 확인하고 자기 실행 namespace webhook selector 라벨1을 CAS했다.
deny-only route 슬롯2개와 기존 gateway-client 한 개를 정확 inventory로 연결했다.
실제 admission은 기존 경로로 이 세 정책을 CAS했다. 중복 client나 새 회계기는 없다.

같은 원래 caller/Popen/pipe를 유지한 bootstrap2가 실제 실행 계정 SSR/SSAR·현재 GET과
이미지 준비를 통과했다. W1의 승인 사용자 아카이브는8,568,772,608바이트이며 진행 중 읽기
위치/CPU 누적을 읽기 전용으로 확인했다. 원래 image 승인 객체를 metadata로 재구성하지 않았다.
이는 앞선 권한 거절의 사후 성공이 아닌 새 원래 수명의 결과다.

기존 중앙 API의 reserve→prepare→route→start가 실제 성공했고,
group `a910529b-8f6e-45d2-9236-fde6222006e5`, LWS UID
`c805c755-948e-400c-8eaf-280934e6e721`과 각 노드 Pod1개가 생성·배치됐다.
원래 factory가 이 실제 UID graph에 결속한 NRI source2를 등록했다.
관측기 API 객체는 Spark5/W1 4개까지 생성됐지만 stage Job/observer/publisher는 생성 전이었다.

이번 시험 입력의 `max_allocated_seconds=60`, 기존 grant 시작 창30초로
`start_before=10:42:10.802Z`, `deadline=10:43:10.802Z`였다.
admission 호출 전체는45.123초였고 그 뒤 member 조회·원래 현재 검사·두 관측기 준비/생성과
명령 왕복까지 진행하면서 deadline에 도달했다. 원래 `_current_graph`의 시간 검사가
`PairedObservationPreparationRejected`로 중단했다. grant 전 검사 시간도 admission 계측에
포함되므로45.123초 전체를 예약 후 시간으로 해석하지 않는다.
원격 검사/준비와 사람 왕복의 각각 기여도 및 개선 경로는 다음 계측·구현 대상이다.
기한 문제 자체를 이번 진단 보정으로 해결했다고 표시하지 않는다.

native bind/activation/frontend 시작은 요청하지 않았다. 사용자 GPU 프로그램·NRI socket/raw/
archive/headACK·실제 재전송/재시작·독립 allocation/운영 반환·비영 정산은 미수용이다.
Pod의 장치 플러그인 할당 가능성을 조사하지 않고 GPU 물리 할당0이라고 추정하지 않는다.

## 종료·정리와 현재 보존 상태

중앙 중지 요청 도구는 Unknown 회계 영향을 우려한 자동 안전 검토에서 실행 전 거절됐다.
우회하지 않고 읽기 전용으로 기존 worker가 이미 group을 ApiAbsent로 처리했음을 확인했다.
중지 요청은 전송하거나 재시도하지 않았다. 기존 회계/권한 검사를 완화한 것도 아니다.

원래 frame 두 개에 close를 요청해 namespace 복원·임시 자격 제거·자기 FD 종료와 실제 exit0를
관찰했다. 물리 반환이나 정상 route 재설치가 검증됐다고 확대하지 않았다.
원래 관측기 원장으로 부분9UID를 정리하고 그 미사용 NRI source2만 revision1→2 CAS 철회했다.
그 뒤 원래 holder2/egress2를 UID/RV 조건으로 정리했다. system quota 사용0·기존 정책 보존이다.
별도 RO helper는 각 원래 Pod mount/Memory 부재·underlying stage 빈 상태·native root 빈 상태와
S1 원래 header/head/operations0 보존을 확인했다. S1 metadata 생성2는 실제 효과이며 부재로 쓰지 않는다.
관측기 원장의 host-source cleanup은 별도 미검증이며 API 정리를 host/socket 반환으로 확대하지 않는다.

공식 최종 CLI GET5/5가 확인한 R2 상태는 배포 ExecutionUnknown/revision6·예약 활성,
group ApiAbsent·Credit 보류180 microcredits/청구0·exposure blocked,
6개 quota bucket 각각 GPU2/CPU2000m/메모리2GiB 예약이다. 수동 해제·환불·SQL0이다.
다른 과거 Unknown은 별개 이력으로 보존한다. API 부재/원래 close/미활성화는 반환 권위가 아니다.

자기 namespace selector 라벨과 실제 route 정책2/기존 client의 반영 상태는 보존한다.
기존 member4와 allocation/release source4·키/epoch·단일 gateway·중앙 replica0·DB/PVC를 유지했다.
원래 private `/tmp` 기록92파일은 같은 SHA로 보존하고 새 NRI 키/token 사본은 만들지 않았다.
이 기록이나 사본은 live FD/권한을 재구성하는 수단이 아니다.

## 로컬 수정과 시험

공개 `runtime_paired_observation_prepare`의 기존 시간 비교를 그대로 유지하면서
`PreparationDeadlineExceeded(ValueError)`와 deadline/observed_at을 제공한다.
조건 완화·기한 갱신·자동 재시도/중지/환불·추가 상태 권위0이다.
이미 강제한 non-null 검사 뒤 타입 좁힘을 추가해 기존 mypy 오류4도 해소했다.
TEST5는 정확 경계/1ms·1초 경과, 두 노드5/4·4/5 부분 생성 후 시간 거절·불변 이력,
중앙 ApiAbsent/Pod 부재 뒤 자기 UID 정리와 상대 UID 보존·원장/Credit 권위 false를 검사한다.

최종 같은4,737SHA의 관련9전체파일 **368수집/368실행/368통과**, 새5·실패/오류/skip/중복/
잔여 임시PG0·Ruff check/format2·mypy1 통과다. 새5 단독 선택 통과는 포함 관계라 합산하지 않는다.
실제 CPU pipe/pidfd·새 `/tmp` PostgreSQL과 합성 Kubernetes/관측 fixture다.
수정 소스의 실제 클러스터 재실행은 하지 않았고 제품 runtime image도 교체하지 않았다.
현재 프로젝트 전체 수집/전수는0이며 이전501/옛33,847을 최신 통과로 이월하지 않는다.

초기 새 TEST는 공유 API inventory 전체가 첫 노드 정리 뒤 비어야 한다고 잘못 요구해42실행/
40통과/2실패였다. 정확 자기 UID 제거와 상대 inventory 보존으로 보정했다.
중간 잘못된 snapshot path 필드도 검토 중 발견해 수정했다. 실행 중이던 자기 pytest 두 개만
원래 PID/start-ticks·pidfd 검증 후 SIGINT·fixture 정상 정리했다. 부분 JUnit28/6을 전수 수집이나
최종 통과에 가산하지 않는다. 최초 private 래퍼 별칭 충돌·마지막 출력 인자와 audit 조립 오류도
보존·성공으로 바꾸지 않았다. 모두 실제 자격/중앙 재전송이나 조건 우회로 처리하지 않았다.

비공개 audit152참조 SHA `fe22f19a11eae7644cb197aae4e1bfdd10e691353aa9fe898b1b056a042019d7`,
직전182참조·중앙933/3ab·host933/ceaac·SQL001..066·uv.lock·원본11/동결45·보존35DB를 유지했다.

## 다음 필수 P1-O3/R2

이번 동일 attempt의 독립 allocation/운영 차단 출처와 기존 중앙 적격 심사·정산/정당한 회수를
먼저 해결한다. 현재 Unknown을 새 예약/프로젝트로 우회하거나 임의 기한 연장·SQL로 해제하지 않는다.
준비/원격 검사/명령 왕복을 분리 계측하고 공식 연속 실행 경로를 개선한다.
그 다음 실제 GPU/LWS/NRI/raw/headACK/current·유실/재전송/재시작·같은 실행의 비영 원자 정산/
claim·다중노드→동일P2 공식 여정→P3 장애/반복 복구/RPO·RTO/runbook/고정RC전수다.
완료 설치·member4/source4/이미지 준비를 반복 gate로 만들지 않으며 첫 배포판은 아직 미완료다.
