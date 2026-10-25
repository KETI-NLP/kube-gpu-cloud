# 원래 daemon의 관측 제어 수명 연결

2026-10-25 · v0.829 후속 / schema064 · 기준 `0258753c`.
[검증 기록](../evidence/observation-daemon-lifetime-2026-10-25.json) · [직전 수락기](observation-control-owner.md).

## 구현 범위

`OriginalGPUHostExecution`의 선택 설치 입력 `observation_control`을 원래 서비스의
관측 수락기에 연결했다. 기존 GSP observer와 mode41 선택이 있을 때만 허용한다.
기존 bound/pending/independent 입력 검증은 같은 닫힌 선언을 유지하며, 읽기 전용
검증에서는 FD/TLS/source를 열지 않는다. 생략한 기존 실행 경로는 그대로다.

선언 profile은 `gpu-platform-original-observation-control/v1`이며 다음 입력만 받는다.

- `listener`: 이미 listen한 nonblocking TCP FD(2 초과), device/inode, 정확한 address.
- `ca`, `certificate`, `key`: 기존 private 파일의 절대 경로와 SHA256.
- `peer_sha256`: 설치자가 명시적으로 위임한 controller 인증서 DER의 SHA256.
- `workers`: 1..32의 정수. 별도 provider/import/callback/RPC 정책은 받지 않는다.

`OriginalObservationLifetime`을 FD/TLS 열기 전에 원래 execution의 자원 목록에 보존한다.
같은 FD의 duplicate만 소유하고 실제 family/listen/address/O_NONBLOCK를 확인한다.
TLS 파일은 기존 no-symlink/private-file 검사를 거쳐 정확한 해시의 bytes를 기존 sealed
memfd로 읽힌다. 디스크에 plaintext 임시 키를 만들거나 자격을 발급하지 않는다.
TLS1.3·필수 client 인증·ticket 비활성·기존 context 검사를 유지한다.

원래 첫 Create의 CID/Node가 보존된 뒤, Start 전에 같은 서비스 factory로 owner를 시작한다.
eager와 staged Create가 같은 `_create_container` 경로를 사용한다. owner/thread를 다시
만들거나 Create/Start를 재실행하는 복구 경로는 추가하지 않았다. idle은 transport만
검사하며 원래 서비스/Node/source의 현재 권한은 각 요청에서 검사한다.

이는 **실제 main 함수의 실행·정리 코드 연결**이지 실제 pilot daemon 배치 수용은 아니다.
이미 전달된 FD만 소비한다. listener의 bind/listen, 설치 manager의 추가 `pass_fds` 자동
전달, TLS 자격 공급, 실제 실행 이미지 전환은 이번 변경에 포함하지 않았다. 설치자는
원래 listener의 배타적 handoff와 자원 수명을 보유해야 한다. FD/해시는 실행 권위가 아니다.

## 같은 중앙 권한과 원래 종료 순서

인증서 DER 해시와 기존 CRI actor 해시는 다른 신원이다. 인증서 해시를 CRI actor로
대입하거나 기존 `CentralRuntimePermissions`를 새 reader로 감싸지 않는다. 원래 첫 Node의
동일 permissions/remote/peer를 보존하고, 설치자가 승인한 인증서에만 같은 중앙 운영자의
`state`/Owned 조회를 위임한다. 매 요청 기존 현재 운영자 인증·admin/project 권한·nonce
계약을 재사용한다. CA 소속이나 이전 성공만으로 허용하지 않는다.

이는 forensic 관측 위임이며 새 Create, 원래 사용자 재승인, source 자격, allocation/fence
권위가 아니다. 서비스 factory가 `rm-history-finish-exited`/`observation-flush`만 허용하고
기존 원래 graph/현재성·creator metadata→journal 순서·전송 전후 재검사를 유지한다.
새 중앙 API/회계/SQL·source/센서·state/Delete 전제조건은0이다.

execution close와 main의 실패/finally 경로는 관측 수락을 먼저 중지하고 accepted 작업을
drain한 뒤 서비스·capture·daemon·host/manager/journal을 정리한다. 기다리는 동안 원래
객체와 non-daemon worker를 유지한다. join에 정리 deadline·재시도·취소·새 권위를 넣지
않으며 signal/timeout을 물리 반환이나 Unknown 해제로 바꾸지 않는다. close는 보존한
duplicate만 닫아 잘못 바뀐 pointer로 설치자 원래 socket을 닫지 않는다.

## 실제 시험과 실패 이력

같은 **4328파일 SHA**에서 관련 **13개 전체 파일 350수집/350실행/350통과(신규26)**,
1050phase, 원래 pytest 프로세스2개 exit0을 확인했다. 신규26은 14.28초, 기존324는
760.86초의 pytest 결과이며 부모 wall 시간은 검증 JSON에 별도 보존했다. 경고는 각각2/5다.
전체 프로젝트 수집·전수 실행은0이다. 서로 다른 소스의 이전 결과는 가산하지 않았다.

신규 시험은 실제 로컬 상속 FD/mTLS와 Node/S1/outbox/API/ACK, 닫힌 입력·pending/bound
보존·FD/TLS 실패와 누수·동일 CA의 다른 peer·현재 위임 철회/remote 교체 거절·accepted
drain·정리 pointer drift·실제 main 함수 정상/실패 정리 순서를 다룬다. 긍정 host/service
graph·kernel/GPU·controller scope callback·main의 host/daemon 포트는 명시 TEST다.
기존 회귀는 host 실행92/runtime27/member42+26/GSP19+19/중앙 권한20/kubelet21/
수락기15/서비스13+1/관측 전송29다. 실제 로컬 Go·archive/keyless·유실/경쟁·비영 hold
보존을 포함하지만 실제 클러스터/물리/정산 수용으로 승격하지 않는다.

최초 시험은 상속 FD를 Python socket으로 감싼 뒤 duplicate가 공유 OFD를 blocking으로
바꾸는 결함을 발견했다. `SOCK_NONBLOCK` 메타데이터를 명시해 원래 flag를 유지했다.
후속 TEST는 기존 pre-Create 중앙 reader 위에 새 reader를 중첩해 원래 custody에
거절됐다. 제품 검사를 낮추지 않고 원래 reader/remote를 그대로 사용하는 TEST로 고쳤다.
초기6실행의 call 실패6·정리 오류1과 pytest 전 잘못된 TMPDIR 오류는 별도 보존·최종 가산0이다.

새 `/tmp` PostgreSQL2개 종료·잔여 postmaster.pid0, Ruff check/format6파일·제품5 mypy·
diff 검사를 통과했다. 감사82참조와 collection/phase/JUnit/log/원래 exit/전후 SHA를
검증 JSON에 연결했다. SQL001..064·uv.lock·원본11·동결45를 대조했고 보존35DB 접근0이다.
이번 실제 클러스터 읽기/exec/DB/source/listener/설치/rollout0이며 제품 수정은 미배포다.

## 다음 필수 개발·시험

P1-O3/R2: 같은 실제 primary 설치의 listener/TLS 명시 위임 입력을 공식 FD handoff에
연결하고 실제 원래 daemon/첫 Node/user/source/S1의 종료 Raw→archive/headACK·응답
유실·재전송·재시작/current를 수용한다. 새 권위를 선언하는 대신 기존 exact580의 완전
allocation/backing/공유·위임/지연/firmware·독립 end/fence composite를 검증해야 한다.

기존 중앙 실제 비영GPU/LWS 정산·지원 다중노드 학습/추론→동일P2 공식 offline/TLS/
분리 DB 역할·API/CLI/worker 사용자 여정/복구→고정P3/RC·최종 전체 회귀는 필수 잔여다.
완료 actual64/공급/반입/CAS·ALL/reset 반복이나 과거 Gap/Unknown/Credit/slot 우회로
대체하지 않는다. ACK·Exited·drain·TEST를 물리 반환/권위로 올리지 않는다. **첫 배포판 미완료**다.
