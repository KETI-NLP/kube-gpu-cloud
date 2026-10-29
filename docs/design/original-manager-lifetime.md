# 원래 제어 프로세스 소실의 pidfd 수명 감시

기준 `a3e62c8b` / v0.829 후속 / DB schema064. [검증](../evidence/original-manager-lifetime-2026-10-29.json). P1-O3/R2에서 **frontend 자식은 살아 있으나 원래 manager 프로세스가 사라진 경우**를 기존 서비스 중지 경로에 연결한다. 전체 host/자식 소실 복구나 실제 GPU 반환/fence 수용은 아니다.

후속 [offline 공급·설치 CPU 검증](original-manager-lifetime-offline.md)과 [실제 Spark ARM 비활성 설치·재개방/CPU 수명](original-manager-arm-inactive-install.md)은 완료했다. 아래 미공급/공급 다음이라는 설명은 이 구현 증분 당시 이력이다. 다음은 자식 자체/host 소실·막힌 IO의 원래 S1/FD/Raw 내구 복구와 적격 실제 allocation/end/fence다.

후속 [기동 내부·admission 경계 보정](original-manager-effect-boundary.md)은 watcher가 있어도 진행 중 `runtime.start()` 내부와 host admission에서 원래 manager를 재검사하지 않던 두 허용을 재현·보정했다. 기존 pidfd/peer를 재사용하고 이미 발행한 SELF/spawn 기록·정리는 유지한다. 관련410은 별도 최신 소스의 로컬 수용이며 아래254/실제 ARM 공급에 소급하지 않는다. 전체 frame/host 장애나 실제 GPU 반환/fence가 완성됐다는 뜻은 아니다.

## 원인과 구현 범위

[직전 EOF 보정](original-installer-eof-guardian.md)은 살아 있는 원격 프레임이 입력 EOF를 읽었을 때만 원래 frontend stop을 요청한다. 프레임 자체가 종료되거나 명령 루프가 막히면 그 분기에 도달하지 못한다. 기존 frontend 자식의 publication은 원래 manager의 신원/pidfd를 검증하지만, ACK 이후에는 그 handle을 바로 닫아 별도 수명 감시가 없었다. 이것은 코드상 종료 공백이며, 기록되지 않은 과거 실제 health 내부 예외의 원인이라고 소급 확정하지 않는다. 불필요했던 Spark Ollama의 정상 중지는 [별도 실제 이력](unneeded-work-and-stop-2026-10-28.md)이다.

agent 2모듈만 변경한다. `runtime_kubelet_manager.OriginalManagerLifetime`은 기존 검증된 `KernelProcessHandle`의 pidfd를 자기 비상속 FD로 복제하고 원래 신원·FD pin을 재확인한다. PID 탐색/재개방이나 신호 전송은 하지 않는다. 별도 스레드가 이 pidfd의 POLLIN/POLLHUP를 관찰하면 **기존 서비스의 stop Event만 설정**한다. 빈 poll/100ms 경과는 아무 의미도 갖지 않는다. 감시 오류는 failed로 거절하고 stop을 요청하지만 owner_exited 사실로 만들지 않는다.

프로세스 pidfd는 마지막 스레드가 종료된 뒤 읽기 가능해진다. 생성 스레드 종료를 전체 부모 종료로 취급할 수 있는 PR_SET_PDEATHSIG는 사용하지 않는다. 이는 새 권한 요구나 특정 GPU 조건이 아니라 이미 전달된 원래 process pidfd의 사용이다. 근거: [pidfd_open(2)](https://man7.org/linux/man-pages/man2/pidfd_open.2.html), [PR_SET_PDEATHSIG(2const)](https://man7.org/linux/man-pages/man2/PR_SET_PDEATHSIG.2const.html).

`runtime_kubelet_command.run`은 실제 자원 publication/ACK 후 기존 ExitStack에 원래 handle과 감시자를 유지하고 **첫 writable S1 설정 전에 감시 준비/current를 확인**한다. 실행 구성·start/prepare/frontend 시작·ingress 요청·관측 루프에서도 current를 확인하며, owner 소실을 정상 종료 성공으로 보고하지 않는다. publication 없는 기존 경로에는 새 조건이 없다. 새 wire/CLI/profile/SQL·native hook·회계기는 없다. 기존 manager/serve/bootstrap와 run 밖의 AST는 기준과 같다.

중지는 기존 ingress drain·execution/service 종료 경로를 사용한다. 정리에 실패하거나 진행 중 native IO가 남으면 기존 `stack.pop_all`/retention으로 같은 자원과 감시자를 보존한다. 강제 FD 회수·원래 자료 채택·자동 restart/route restore·중앙 취소/환급은 추가하지 않는다. 감시자 close는 lock으로 직렬화하고 자기 스레드 종료를 확인한 뒤 **자기 duplicate만** 닫는다. 살아 있는 manager를 cleanup 전제조건으로 요구하지 않으며 FD가 바뀌었으면 외부 FD를 대신 닫지 않는다.

## 명확한 한계

감시 스레드는 ingress/관측 루프와 별도로 동작하지만 **같은 frontend 자식 인터프리터/host** 안에 있다. 이 자식 자체의 SIGKILL·host loss·GIL 정지/비중단 커널 작업을 견디는 별도 fault-domain guardian은 아니다. 이미 발행한 native IO를 강제로 취소하거나 경쟁 없는 즉시 중단을 보장하지 않는다. pidfd 종료는 그 원래 프로세스 종료만 뜻하며 native 자원·전체 GPU backing 반환·미래 실행 fence·정산을 증명하지 않는다.

기존 권한 재검사·CAS·멱등성·S1/raw/Gap·중앙 usage/release/원장/Credit 경로는 그대로다. 과거 Unknown/held/slot을 해제하지 않는다. 별도 프로세스가 원래 FD/owner를 채택하거나 누락된 signed 원문을 만드는 기능도 아니다.

## 로컬 검증과 실패 기록

신규17개는 실제 CPU/Popen/KernelProcessHandle/pidfd로 전체 프로세스 종료(좀비/회수 후), 일부 worker/생성 스레드 종료, 빈 poll, 동시 close32회, 시작 중단3종, 감시 오류, FD 교체, PID 재개방/신호 부재, 죽은 owner 재감시 거절 등을 확인한다. 신규1개는 publication 성공 뒤 감시 준비가 실패하면 첫 writable S1에 도달하지 않음을 확인한다. 기존 publication 순서 시험은 publish→watch→configured→watch.close를 확인한다. 이 두 orchestration 시험의 callback/서비스는 명시적 TEST이며 실제 GPU/권위 수용이 아니다.

안정된 동일4403파일 SHA의 **9전체파일238 + 기존 EOF1파일16 = 중복 없는10파일254수집/254실행/254통과(신규18)**다. 실패/오류/skip0·각 묶음 경고2·JUnit 합389.374초·literal collection/JUnit exact다. 새 짧은0700 `/tmp`의 PG fixture만 사용했고 teardown 뒤 그 범위 postmaster.pid0이다. 대상 lint/format/type·diff/design·허용 외 AST·원본11/동결45·SQL64/lock을 확인했다. 감사67참조를 보존했다. 전체 프로젝트 회귀는 실행하지 않았다.

초기 관련238은237통과/1실패였다. 기존 helper가 전역 Thread/Event를 비실행 대역으로 바꿔 실제 감시자 준비가 거절된 시험 충돌이었다. **그 기존 positive 시험 안에서만** 명시 TEST 감시자를 분리하고 실제 manager.inspect와 순서/정리 검사를 유지했다. 제품 감시/신원 gate를 완화하거나 실패 사례를 제외하지 않았다. 예비 집중17·대조2·이전 소스 EOF16은 최종254에 더하지 않는다. 감사 첫 호출의 system Python 의존성 오류는 저장소 venv로 실행해 바로잡았고 제품/시험 소스를 바꾸지 않았다. 공용 Python의 파일 mode도 변경하지 않았다.

## 공급과 다음 티켓

개발 payload는909파일/SHA `b0b5caecaa752ec92ae9923dfdc2b2f9366dee06f91e3b8a119d1e81a1f330e2`이며 직전 공급26f4 대비 위 agent 2모듈만 바뀌었다. 새 wheel/캡슐/host/중앙 공급은 아직 하지 않았다. 실제 ARM26f4 비활성 설치·중앙317ef965는 이번 감시자를 포함하지 않는 이전 수용이다. 실제 클러스터 재조회/변경·GPU/source/키/Unknown/Credit 변경·보존35DB 접근은0이다.

다음은 **새909/b0b5의 공식 offline 공급 및 설치 CPU 수명 검증**, 이어 자식 자체/host 소실과 막힌 in-flight의 내구 복구·적격 실제 allocation/end/fence 생산 경로다. 같은 실행 P1 source/S1/Raw/archive/headACK 유실·재전송/재시작/current·기존 중앙 비영GPU/LWS/지원 다중노드 정산→동일 설치 P2 사용자/복구 여정→P3 배포/운영·고정RC·최종 전수는 남는다. 완료한 EOF·v620 준비·Ollama 중지·진단을 반복하거나 Rancher 이동/선택 기능을 새 필수 조건으로 추가하지 않는다. 첫 배포판 미완료다.
