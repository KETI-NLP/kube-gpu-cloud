# 현재940/source7 원래 실행 준비와 중단 실행의 복구 분리

2026-11-03 KST · 기반 `1396cf00` · v0.829 후속 / schema066 · P1-O3/R2.
[직전 실제 배포](runtime-observation-deployment.md) ·
[이번 검증](../evidence/current-native-handoff-2026-11-03.json).

## 이번 실제 완료

개발 전용 클러스터의 이미 승인된 W1/Spark 범위에서 진행했다. 추가 권한이나 별도
GPU를 요구하지 않았다. 설치/FIRST/source 회전/중앙 rollout을 반복하지 않고, 현재
940파일 설치·source7·새 API의 author/bootstrap/native 입력을 원래 실행 준비에 연결했다.
제품·TEST 소스 변경은 없다.

현재 node UID/boot/helper·PID1/manager/kubelet·인프라·compute mount·MemoryQoS·
원래 경로/manifest·source 네 설정·이미지 입력을 대조했다. template 작성이나 순수
packet 검사는 사용자 실행 허가가 아니며, 과거 LWS의 이름으로 미래 Pod/CID를 만들지 않는다.

두 노드에서 각각 새 원래 startup 프로세스 하나에 전체 입력을 단회 전달했다.
그 프로세스가 인프라 참조와 FD, 향후 frontend의 이미지 준비 자식을 보유한 상태로
`NativeExecutionBootstrapRetained`를 보고했다. 긴 이미지 검사 동안 같은 전송과
프로세스를 계속 관찰했으며 packet 재전송이나 과거 PID/FD의 재채택은 없었다.
두 원래 응답 수명을 확인한 뒤 각각 단회 close·종료 코드0·메모리 자격 정리를 확인했다.

원래 UID/RV 조건으로 holder Pod2·NetworkPolicy2를 정리했다. system quota0다.
별도 기존 helper의 읽기 전용 검사는 두 노드의 원래 manager/kubelet·route 불변,
각45자료/940파일·source7 설정 일치, 빈 native root·S1 operations0·새 daemon log0,
Memory mount 부재·잔여 자격0을 확인했다. 이 증분은 **실제 원래 전체 입력 준비**이며
사용자 member bind·kubelet route 활성화·GPU root 장착·GPU 계산 성공은 아니다.

원래 전송의 metadata/stderr 6파일은 private backup 볼륨에도 동일 SHA로 보존했다.
자격은 같은 승인 목적지의 메모리/Memory에만 한정했고 내용은 출력·커밋하지 않았다.
준비 전에 로컬 stdin이 닫혔던 caller는 원격 create/전송/owner0임을 확인해 종료했다.
원래 결과는 보존하고 새 caller에는 아직 존재하지 않았던 원격 실행만 최초 생성했다.
읽기 전용 collector의 출력명 충돌·CLI wrapper의 상대 경로 오류 역시 원래 실패를
보존하고 새 출력 경로에서 바로잡았다. 실제 효과 요청을 덮어쓰거나 재시도하지 않았다.

## 새 시작 권한과 중단 실행 복구는 다르다

유효한 현재 운영자 인증으로 **현재 API**의 기존 member-resolution 읽기 전용 정책
endpoint를 두 rank에 실제 호출했다. TLS CA/원래 server name을 확인했으며 결과는
각각 HTTP409 `RuntimePermissionChanged`였다. HTTP401/403이나 kubeconfig 권한
상향 요청이 아니다. endpoint 응답 하나가 내부 실패 원인 전부를 식별하는 것은 아니다.

별도 공식 CLI GET4에서 확인한 기존 group은 `ApiAbsent`, deployment는
`ExecutionUnknown` revision6·예약 유지다. 시작 기한과 실행 deadline이 이미 지났다.
현재 NewAdmission 계약은 `Submitted`·현재 LWS UID·시작 기한/실행 deadline·현재
정책·예약/Credit 등을 함께 검사한다. 따라서 예전 template/TTL이나 이번 준비 응답을
새 실행 허가로 삼지 않는다. Owned 정리와 NewAdmission을 혼동하지 않는다.

6개 quota bucket은 각각 GPU cap2/reserved2이고 Credit은 보류180·청구0·
`exposure_blocked=true`다. 새 프로젝트/별칭·quota 증액·기한 재작성·임의 SQL로
우회하지 않았다. API 부재·Pod 종료·개발 전용이라는 사실만으로 물리 반환을 소급
증명하지도 않는다. 개발 전용 승인은 정상 복구 구현·실제 검증을 진행할 범위이지,
사용량/반환 이력을 꾸며낼 권한으로 해석하지 않는다.

## 시험과 검증 범위

같은 wheel-only 설치940 환경에서 관련21전체파일 **751수집/751실행/751통과**다.
별도 collect751/실행0과 실제 JUnit의 모든 ID를 대조했고, 시험21파일·설치940파일의
전후 SHA가 같다. 제품 source bridge·새 TEST·실패/오류/skip/중복/잔여 PostgreSQL
pidfile0, 기존 deprecation 경고2이며 실행 시간866.34초다. 새 /tmp PostgreSQL
fixture만 사용했다. 로컬 signed journal/Unix gRPC 시험에는 합성 native/BPF port가
있으므로 실제 GPU/물리 권위로 취급하지 않는다. 현재 프로젝트 전수 수집/실행은0이다.

첫 실행의 TEST 임시 경로는 Unix 소켓110바이트로 제품 한도107을 넘었다. 초기 부분
결과는631통과/2실패/29setup오류·이름 없는 KeyboardInterrupt record1·exit2로
보존했다. helper가 이름 없는 중단 record까지 통과로 계산한632는 완결 통과 수가 아니다.
단일 진단의 setup 오류도 별도 기록했다. 제품 한도/TEST 내용은 유지하고 private
임시 경로만 짧게 바꿔 동일21전체파일을 최종 실행했다. 부분/진단·직전2,044 결과는
최종751에 합산하지 않는다. 제품 변경이 없어 Ruff/mypy를 이번에 재실행하지 않았다.

private audit200참조·직전406참조의 SHA를 확인했다. 이는 중첩/중복된 증거 검사이며
고유 전체 시험 수로 더하지 않는다. 커밋에는 요약·설계만 포함하고 private 실행
입력/원문/키/자격/transport metadata는 포함하지 않는다.

## 보존과 미완료

현재 source7 네 ID/등록/epoch/build, 옛 revision6 자격의401×4, 원래 source 파일과
현재 빈 세션/retained/ACK를 독립 대조했다. 공식 GET4·원문92파일·이미 닫힌 원래
owner의 S1/process/unit/cgroup/route·로그8 inode/bytes/SHA·Memory0도 유지했다.
원래 DB Ready/PVC2 Bound·이름 지정 GET4·`gp_api` READ ONLY/TLS `verify-full`,
gateway0/가드2·새 API·중지된 사용자 worker를 보존했다. DB migrate/수동 회계 SQL,
새 RBAC·reset·driver 교체·재부팅·관련 없는 서비스 변경은 없다.

SQL001..066·uv.lock·원본11 hash·동결45·보존35DB 비기동·과거 서명 원문은 유지한다.
이번 실제 준비와 로컬 시험은 독립 allocation/fence/물리 반환 또는 중앙 비영 정산
수용이 아니다. 첫 팀 사용 배포판은 미완료다.

다음 **P1-O3/R2**는 이 현재 설치에서 **중단 실행의 독립 제어·반환 복구 경로**를
구현·검증하는 것이다. 원래 signed history와 현재 host/control 권한을 대조해 실제
fence/반환 근거를 중앙의 기존 심사로 연결하고, 근거가 없는 부분은 Unknown으로
유지한다. 새로운 관측으로 과거 allocation/Gap을 소급 증명하지 않는다. 현재
`Submitted` 사용자 binding·정상 quota/예산의 실행과 복구를 구분해 실패/경쟁/재시작을
검증한다. 방금 끝낸 author/packet/CPU 준비나 기존 배포를 독립 gate로 반복하지 않는다.

이어 같은 개발 GPU의 실제 LWS/NRI/raw/archive/headACK/재전송/현재성·독립 심사·
기존 usage/release/원장/Credit 비영 정산·다중노드→동일 설치 P2 공식 API/CLI/worker
사용자 여정→P3 배포/장애/복구/RC·최종 전체 회귀다. 선택 UI/부가 기능은 추가하지 않는다.
