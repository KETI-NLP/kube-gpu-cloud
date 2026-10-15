# v0.637 — 승인 유지보수 스케줄링 원복·Longhorn 양 노드 RW 복구

기준 `0c7e60b` / schema062. [실제/로컬 검증 증거](../evidence/spark-scheduling-storage-recovery-v0637-2026-10-16.json). 직전 설명 응답은 진척으로 세지 않고 환경을 재확인했다. Spark 새boot/Ready와 유지보수 cordon, Longhorn instance-manager Unschedulable/error·volume6의 WS1 RW각1을 확인했다. 이 상태는 새 OS 설치 실패나 DB 중단이 아니라 유지 중 cordon이 복귀를 막는 조건이었다.

## 기존 승인 안의 단회 원복

이미 승인된 격리 pilot Spark OS/driver/firmware/reboot 유지보수의 **원래 스케줄링 상태 복원**으로 범위를 대조하고 영향(일반 스케줄러 배치 재허용)을 알렸다. 현재 unbound Pending GPU Pod0·Spark active GPU Pod0, node UID/새boot/Ready·원래 spec·cluster/제품 namespace UID·Rancher4·DB UID/Ready/WS1·patch 권한을 재검사했다. Pod 부재는 물리 반환·재실행 차단 증거로 쓰지 않았다.

server dry-run 후 다시 current/권한을 검사·불변 단회 intent를 보존하고 UID/RV/**새boot/old unschedulable=true** JSON test와 false replace 한 번을 수행했다. Kubernetes의 일반 node controller가 표준 cordon taint를 처리하며, agent는 다른 taint/spec·다른 노드·Longhorn 설정·replica/DB·worker/RBAC/Secret을 수정하지 않았다. 응답 불확정이면 GET-only/no-resend 구조이며 이번 actual 응답과 후속 GET은 성공했다. normal GPU admission·ALL/current·원장/Credit/Unknown180 경계는 변경하지 않았다.

원복 이전 private 진단/adapter 오류도 구분해 보존했다. `inspect.py` 이름이 stdlib inspect를 가린 import 실패, controller가 추가한 표준 cordon taint의 timeAdded, false의 API JSON 생략, private loader text/binary 해시 혼동이다. 이들은 최종 patch intent 이전 중단·실제 효과0이었고 premature readback의 cordon 검사 실패도 복구 실패로 세지 않았다. timeAdded는 원래 관찰한 `2026-10-15T06:30:04Z`만 허용했다. 정상 admission을 완화하지 않았다. 최종 intent 생성 후에는 재실행/재전송하지 않았다.

## 실제 복제 복구

같은 관찰 프로세스의 현재 GET에서 instance-manager running→Spark replica의 WO→RW를 확인했다. **2026-10-15T20:17:11Z(한국10월16일05:17)**에 volume6 모두 WS1/Spark RW각1·engine6 running으로 복구됐고 **20:18:54Z 후속 GET**에서도 유지됐다. engine 모드와 현재 replica UID/node/volume/running/failedAt을 연결해 검증했다. 원래 WS1 engine/copy와 DB를 삭제·salvage하거나 수동 복제 원문을 덮어쓰지 않았다. 관찰 timeout을 작업 종료로 오인해 새 복구를 시작하지 않았다.

목표 replica3·node soft anti-affinity=false는 기존 설정이다. 실제 배치 가능 양 노드의 RW2 상태로 복원됐으므로 volume6의 **degraded 표시는 여전히 유지**된다. 목표 수를2로 낮추거나 세 번째 노드를 추가해 초판 범위를 확대하지 않았다. 이번에 해소한 것은 유지보수 후 WS1 단일 copy 위험이며, 완전 데이터 대조/장애 HA/RPO-RTO/민감 공동 backup-restore 수용은 아니다. 기존 multipath/dm_crypt 조건을 새 kernel 원인으로 단정하거나 host 설정을 바꾸지 않았다.

## 재사용 코드와 관련 실패·경쟁·재시작 시험

`scripts/pilot_node_scheduling_restore.py`에 순수 patch/readback 계약을 추가했다. 네트워크/권한/명령 실행·자동 retry/별도 상태 권위는 없다. caller가 기존 현재 권한/target 검사를 수행하고 기존 `_write_new` 불변 intent 후 단회 효과를 책임진다. 최초 기동/실행 허가와 유지보수 원복의 조건을 구분하되 원래 node UID·current boot·Ready·원래 spec·기존 custom taint를 보존한다.

false 생략/명시를 bool로만 해석하며0/None/문자열/True는 성공으로 받지 않는다. 표준 cordon NoSchedule taint 하나만 정규화하며 선택적 timeAdded는 caller가 고정한 값과 exact 일치해야 한다. 다른 effect/value/time·중복 taint·다른 spec/node/boot·Ready 상실은 거절한다. patch에는 UID/RV/boot/이전 값 CAS가 모두 있다. readback 성공은 효과 발행자를 증명하거나 새 PATCH/환불 권한을 주지 않는다.

최종 관련3파일 **93 수집·93 실행·93 통과, 신규32**, 경고2·실패/오류/skip0·collection/JUnit exact다. synthetic CAS 경쟁·실제 로컬 exclusive intent의 재시작/응답 유실 재발행 거절·deepcopy/taint/Ready/spec/boot 거절을 시험했다. 실제 retained patch와 응답/GET도 저장소 함수로 재검증했으며 **새 cluster patch는 보내지 않았다**. 이 사후 계약 대조를 저장소 CLI의 actual 실행 수용이라고 쓰지 않는다. 별도 private 순수 검사5개는 pytest에 합산하지 않았다.

관련 시험 고정 source1591=기존1589 전체 SHA 불변+새 script/TEST2개다. SQL001..062/uv.lock/원본11/동결/native/서명/과거증거/기존 DB dump SHA 보존·35DB 접촉/새 DB 시험0이다. 이번 전체 수집/실행0·과거 소스 통과/전수 수집 합산0이다. 실제품 image616/source b401f05와 개발 소스·새 boot 진단을 구분한다. 제품 새 공급/실제 GPU/독립 정산은 아직 없다.

## 다음 필수 개발·시험

**P1-O3/R2:** 공식580 새boot에서 남은 ALL3 Invalid Argument를 해결할 관측 계약/적격 독립 recovery 경로를 조사하고 구현·실패/경쟁/재시작 시험한다. 강제 CUDA/driver 재교체·부분 목록 합성·NRI/ACK/404/재부팅의 물리 반환 승격·old source/epoch의 새boot 자동 채택0이다. 원래 Gap/Unknown180을 보존하며 필요한 새boot source 신원과 실제 authority를 전향적으로 검증한다.

이어 실제P1 NRI/raw/archive/headACK/재전송/current/GPU/적격 반환·기존 중앙 비영 usage/원장/Credit/다중노드→동일 설치 P2 공식 API/CLI/worker 여정·offline/TLS/분리역할/복구→P3 지원 범위/운영/RC·고정 source 전수다. 이번 복구를 첫 배포판 완료로 축소하지 않는다.
