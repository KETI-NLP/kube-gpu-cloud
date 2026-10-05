# CRI handler 조회 전 원래 호출자 인증

2026-10-05 KST, 개발 v0.308, 기준 `69cbc25`, DB schema062. 기존 CRIServer에서 설치 소유 resolver가
호출자 인증보다 먼저 실행되던 순서를 수정한다. [검증 기록](../evidence/runtime-cri-resolution-v0308-2026-10-05.json)은
실제 로컬 kernel/중앙 API 시험, pilot 읽기와 미완료인 실제 GPU 수용을 구분한다. 새 공급자나 회계기를 만들지 않는다.

## 인증과 조회 순서

구체적인 CRIShimAuthorizer 경로는 accepted socket의 SO_PEERPIDFD를 먼저 얻는다. 기존 중앙 권한에 묶인 원래
target의 container ID가 요청과 같아야 하며, 그 target의 원래 journal lease 안에서 shim과 직접 자식 호출자의
PID object·boot/start ticks·UID/GID·ELF·cgroup/namespace·argv를 확인한다. 첫 연결자의 부모를 자동 채택하지 않는다.
원래 current 중앙 권한 검사에 성공한 뒤에만 설치 소유 resolver를 호출한다.

원래 lease와 두 pidfd는 조회 I/O, native 실행과 응답 전 검사까지 유지한다. 조회 결과는 기존 RuntimeHandler의
동일 authority/target/custody여야 한다. 원래 native binding과 closed CRI 옵션을 대조하고, 느린 조회 뒤에도 현재
권한과 프로세스를 재검사한다. 조회 중 shim/호출자 종료·정책 교체·권한 철회·다른 handler·조회 오류는 native 실행
전에 거절한다. 같은 프로세스의 경쟁 호출과 cooperating current writer는 원래 lease를 재사용한다.

이미 조회된 handler용 scope도 같은 경로에 위임한다. 기존 callback port는 호환 보존하지만 kernel 인증 전 조회를
보장하지 않으며, 그 port의 resolver는 효과 없는 조회여야 한다. 실제 설치가 callback을 원래 kernel authorizer의
대체물로 취급해서는 안 된다. wire/console·새 source/key/session·SQL·회계 operation은 추가하지 않는다.

## 이력과 권한의 한계

조회 오류나 응답 전 peer 철회는 원래 Known/Unresolved 이력을 지우지 않는다. 동일 원래 shim 신원의 authorizer를
복원한 뒤에도 Known은 재실행하지 않고 Unresolved는 새 journal로 우회하지 않는다. 원래 source/head/ACK·actual
allocation·independent deadline/device·현재 권한·CAS·멱등성·불변 이력·중앙 usage/release·원장·Credit은 그대로다.

이 변경은 최초 provider/factory를 구현하거나 연결자 신원으로 allocation을 발급하는 기능이 아니다. 중앙 조회의
시점 검사는 분산 독점 lease가 아니며 pidfd/파일 mode·서명·ACK가 실제 allocation/fence/전체 FD/context/DMA 반환
또는 정산 권한은 아니다. Python ELF/argv만으로 설치 코드 provenance를 증명하지 않는다.

## 실제 pilot에서 확인한 범위

기존 승인된 두 read-only toolkit helper를 사용해 cluster/namespace/node boot/helper UID·이미지·container ID·restart와
read-only host mount를 전후 대조했다. 기존 kubeconfig는 FD로만 전달하고 비밀/OCI/config 내용은 출력하지 않았다.
host chroot 안의 Unix seqpacket socketpair에서 SO_PEERPIDFD 지원/CLOEXEC를 확인하고, 해당 helper 자신의
containerd runtime bundle 디렉터리 metadata만 읽었다. 파일 생성·handler 설치·노드/전역 runtime 변경은 없다.

workstation1은 x86_64/kernel6.8.0-134-generic, spark-6bd6는 aarch64/kernel6.11.0-1016-nvidia이며 두 probe가
성공했다. 두 선택된 bundle은 root 소유0700, 상위 runtime 디렉터리는 root 소유0711이었다. 이 socketpair probe는
실제 별도 shim→client 연결이나 product owner service의 설치 수용이 아니다. 실제 GPU open/계산/반환과 DB 연결0이다.
현재 권한이 있다는 이유로 read-only helper의 host mount를 RW로 바꾸지 않는다.

실제 containerd의 최초 shim 신원은 여전히 신뢰할 수 있는 creator 경로에서 공급해야 한다.
[containerd manager](https://raw.githubusercontent.com/containerd/containerd/v2.2.3/cmd/containerd-shim-runc-v2/manager/manager_linux.go)는
listener를 만들어 자식에 전달하므로 socket 생성자 PID를 서비스 shim PID로 단순 치환하지 않는다.
[Task service](https://raw.githubusercontent.com/containerd/containerd/v2.2.3/cmd/containerd-shim-runc-v2/task/service.go)의
Create/Start 사후 이벤트를 pre-effect authority로 삼지 않는다. upstream 코드를 pilot에 설치된 제품 공급자의 증거로 올리지 않는다.

## 검증과 다음 티켓

신규 시험은 실제 local /proc/pidfd/Unix/SCM_RIGHTS/ELF·원래 journal을 사용한다. 중앙 현재 권한의 조회 전 거절은
실제 API/auth/UoW와 새 /tmp PostgreSQL로 확인한다. fixture shim/current/OS/BPF/GPU를 actual 권위로 올리지 않는다.
신규24개를 포함한 최종 관련41파일 수집/실행/통과1,595/1,595/1,595·실패/오류/건너뜀0이다. 비중복16/13/12파일의
575/447/573개가 terminal exit0·경고각2로 통과했다. 전체337파일8,039는 수집만이다. 초기107통과17fixture 실패는
빈 이력의 잘못된 기대를 원래 deadline 이력 보존 비교로 보정했다. focused22/2통과는 합산하지 않는다.
fresh offline console27/module7/wheel7/의존성31·추가 wheel-only module11/payload548·Ruff/format5·mypy2·보호 자료와
최종 실제 호스트 pytest/새 /tmp PG process0·보존35DB 기동/migrate0을 확인했다.
최종 source hash·비중복 cohort·terminal/JUnit·전체 수집과 실제 통과·offline wheel 결과는 연결된 증거를 우선한다.
초기 fixture 실패와 focused 결과는 최종 합계에 더하지 않는다. 저장소 Markdown 형식을 유지하며 rendering은 미검증이다.

다음 P1-O3는 원래 intent/journal의 actual sole creator와 current allocation issuer가 실제 effect/result 및 original
open 원문을 공급하는 경로와 scoped CRI 배포다. 완료한 peer/조회/원문 보존을 다시 만들지 않는다. 기존 승인을 exact
host child·권한·자격 목적지·restart/rollback 영향에 직접 대조하고 같은 범위의 승인은 반복 요청하지 않는다.
actual GPU/우회/기한·단절/재시작·전체 반환·같은 LWS 비영 중앙 정산·다중 노드/진척/ETA/중지/drain을 수용한 뒤,
동일 offline 설치 P2 API/CLI/worker 여정·P3 배포/복구·고정 전체 RC를 완료한다. 첫 팀 배포판은 아직 미완료다.
