# 보호된 native CPU 실행과 응답 유실 검증

2026-10-04 KST, 기준 `f41c93d`, 개발 이력 v0.285다. 기존 opt-in CPU probe를 보호된 Create/Start와
같은 signed dispatch journal의 재시작에 연결했다. 정상 실행과 실제 Start 이후 Receipt 유실을 개발 호스트에서
검증했다. [최신 상태](status.md)와 [검증 기록](../evidence/scoped-native-launch-v0285-2026-10-04.json)을 함께 읽는다.
제품 모듈이나 배포 이미지를 바꾸지 않았으며 실제 allocation/source 권한·GPU 반환·LWS 정산 수용은 아니다.

## 실행 계약

`tests/oci_deadline_cpu_probe.py --verify-native-launch`는 State 검증도 포함한다. Create와 Start를 서로 다른
user-manager child에서 실행하고 기존 ScopedRunc·RuntimeDispatchAuthority·signed journal을 그대로 사용한다.
child는 자신의 PID만 해당 시험의 guardian cgroup으로 옮긴다. 새 journal engine·중앙 authority·회계기·SQL은 없다.

시험 metadata는 private0600·no-follow·1MiB 한도·중복 JSON 키 거절·닫힌 필드 집합으로 읽는다. 최초 root/bundle
pin·target/custody·새 진단 서명 key를 저장하고 이후 process에서도 그대로 연다. 재시작 때 변경된 key/target/pin을
새 기준으로 채택하지 않는다. fixture의 key는 출력·반환·커밋하지 않고 원래 source key/Secret은 읽지 않는다.

launch용 reader의 긍정 allocation/source/deadline boolean은 **시험 전용**이다. 실제 OS timer/guardian InvocationID·
boot·원래 deadline 확인도 필요하지만 이것이 실제 등록 source/allocation 권한을 만들지는 않는다. 기본 reader는
allocation/source/독립 deadline=false와 launch_fenced=true로 유지한다. 이 probe를 생산 node provider로 설치하지 않는다.

정상 Create/Start 뒤 journal은 Dispatch/Receipt4건이다. 같은 key/target/custody로 재개한 Known Create/Start는
native를 다시 호출하지 않는다. Running State·같은 lease의 원래 PID pin·재시작 후 fresh State·기한 뒤 stopped/PID0은
기존 State 경로를 사용하고 journal 기록을 추가하지 않는다. owned Delete가2건을 더해 최종6건이 된다.

`--lose-start-receipt`는 `--verify-native-launch`와 함께만 허용한다. 실제 native Start 성공 이후 진단 journal
인스턴스의 Start Receipt append만 실패시킨다. 제품 failure mode나 journal schema를 바꾸지 않는다. controller 실패
뒤에도 CPU는 running이고 journal은 Create2건+Start Dispatch1건이다. 같은 원문으로 재개한 Start는
ReconciliationRequired로 거절하며 native를 다시 실행하지 않는다. 원래 OS 기한 종료 뒤 owned Delete2건을 추가해도
Start의 exit_code는 None으로 남는다. 중앙 Unknown 예약·Credit·호출 slot은 건드리지 않는다.

## 실제 개발 호스트 검증

uid1000·runc1.3.5·rootless user namespace·user systemd·cgroup v2와 private0700 임시 경로를 먼저 확인했다.
최종 정상 시험과 응답 유실 시험은 각각 CPU container1개·process2개·서로 다른 process group2개·user unit5개다.
두 시험 모두 sealed ELF의 Create/Start가 실제 실행됐고 bundle FD를 전달한 뒤 native State의 bundle은 원래 real
bundle 경로와 일치했다. 이 동작은 개발 호스트의 해당 runc에서 확인한 것이며 다른 node/architecture로 일반화하지 않는다.

각 시험의 Create/Start controller2개는 원래45초 deadline 전에 종료됐다. 원래 pidfd2개는 deadline에 종료했고
helper는 성공했다. 정상 시험의 helper 지연29,198us, 유실 시험의35,375us는 개별 측정이지 SLA가 아니다.
각 시험에서 sealed State3회·State 기록 추가0·stopped/Delete·runtime root entry0을 확인했다. 마지막 정확한
unit5개씩 총10개는 LoadState=not-found다. 선행 prototype의 별도5개도 not-found이며 최종 시험 수에 합산하지 않는다.

threaded leaf·종료 뒤 events ENODEV19는 그대로 기록한다. populated_zero=null이지 빈 cgroup이나 모든 generation/
thread·GPU 물리 반환이 아니다. rootfs·진단 원문/key/journal·Persistent timer stamp는 보존한다.
실제 cluster/node/system-manager config·GPU·managed DB·source 등록/GET/ACK·중앙 회계 변경은 이번에 없었다.
v0.284의 head16/Gap GET은 이전 증거이지 이번 fresh source 검증으로 재사용하지 않는다.

## 시험 결과와 다음 작업

신규25개는 metadata 비밀/한도/핀 불일치·Known의 현재 권한·OS 확인 실패·Receipt 유실/재개·명시적 opt-in과 고정
operation을 검증하며 자동으로 실제 systemd/container를 만들지 않는다. 최종 관련18파일854건 수집/실행/통과,
실패/오류/건너뜀0·경고2·94.05초다. 신규 focused25건은1.60초 통과했다. 전체6,674건은1.50초 수집만이고 실행/통과0이다.
초기 focused20통과/1실패와24통과/1실패, 중간 관련853통과/1실패는 fixture 보정 전 결과로 보존하고 합산하지 않는다.
실패 원인은 duplicate JSON의 기존 ProtocolError 기대 누락과 Start 전에 Create 성공 이력을 만들지 않은 fixture였다.
제품의 엄격한 JSON/Start 선행 조건을 낮추지 않고 시험을 보정했다.

Ruff/format2파일을 검증했다. 제품 source 변경이 없어 이번 mypy는 실행하지 않았다. DB 회귀는 새 /tmp PostgreSQL만
사용하고 보존35DB는 기동/migrate하지 않는다. SQL/lock63·원본11·동결45·원래 capture를 보존한다.
package v0.263·실제 image v0.259·schema062는 유지하며 고정 전체 RC·첫 배포판은 아직 미완료다.

다음 P1-O3는 실제 allocation/source current reader를 같은 custody에 연결하고 node system-manager handler의
설치 권한·지속성·config/reload/rollback 영향과 실제 containerd/OCI 호출 연결을 기존 격리 pilot 승인에 대조하는 것이다.
완료한 개발 호스트 sealed Create/Start bundle FD 검증은 다시 미완료로 열지 않는다. 이어 GPU 장치 허용·직접 우회·
단절·재시작·manager/clock 장애·모든 generation/thread 반환, 같은 사용자 LWS의 기존 비영 중앙 정산, 지원 GPU
다중 노드, 동일 설치 P2/P3·고정 전체 RC를 수행한다. 같은 승인/읽기/ACK/설치나 선택 기능으로 종료를 미루지 않는다.
