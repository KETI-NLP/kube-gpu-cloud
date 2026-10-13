# v0.628 — S1 준비 이력을 보존하는 native 종료 응답

기준 `5f8475d` / schema062. [v620](first-bootstrap-durable-journal-v0620.md)는 중앙 발행 전에 실제 S1 header를 준비하고 bootstrap 응답을 바꿨지만, 마지막 `NativeExecutionCredentialsClosed` 응답에는 이전 표현이 남아 있었다. `driver.start_attempted`가 false이면 `no_S1_or_GPU_effects=true`를 출력해, 이미 준비된 S1 원문이 없었던 것처럼 표시했다. 기존 terminal 응답의 `authority=false`와 receiver의 `GPU_return_or_settlement=false` 때문에 회계 권위가 생긴 것은 아니지만, 복구 증거의 의미를 잘못 설명하는 결함이다.

## 구현·계약

`scripts/runtime_original_native_frame.py`의 최종 정상 종료 경로는 반드시 앞선 S1 준비를 통과한다. 따라서 종료 응답에 `bootstrap_journal_prepared=true`, `no_S1_or_GPU_effects=false`를 사용한다. `no_runtime_attempt`는 기존 activation 시도 여부대로 유지한다. frontend 미시작·FD 종료·namespace 복원·자격 제거가 내구 journal 생성 이력을 취소하지 않는다. false는 GPU 실행이 있었다는 양성 증거도 아니다.

기존 packet은 현재 native 소스 전체를 source/SHA로 고정하므로 이 보정도 같은 공식 공급 경로에 포함된다. 새 endpoint/profile/회계기/authority·키/source/host 권한은 만들지 않았다. terminal receiver의 legacy 읽기 호환·pending/timeout·same original handle·불변 cached 결과·false 반환 권위는 그대로다. native 실패/owner loss에서 정상 종료 응답을 새로 발행하거나 기존 S1을 삭제·재사용·재시작하는 경로는 추가하지 않았다.

## 검증 수준

최종 관련5파일은 **159 수집·159 실행·159 통과·신규5**(경고2·fail/error/skip0·JUnit110.01초)다. 최종 수집과 실행 사이 source1589 hash가 같고 JUnit nodeid를 수집 목록과 대조했다. source 기존3파일만 바뀌었으며 나머지1586과 보호자료를 보존했다. 이번 전체 수집/실행0·보존35DB 접촉0이다.

[증거](../evidence/native-closure-prepared-journal-v0628-2026-10-13.json)에서 baseline과 최종 관련 회귀를 구분한다. 실제 private `/tmp` S1 파일을 만들고 원래 reader를 닫은 뒤, privileged frame 전체가 아닌 **현재 코드의 최종 emitter 문장**을 실행했다. driver 없음·bind만·activation 시도/미시작·frontend 시도의 네 TEST 상태에서 표현을 대조하고, 전후 모든 S1 파일 hash 일치와 같은 attempt 재시작 거절을 검사한다. kernel/FD/namespace 선언은 TEST이며 실제 native/GPU 종료 수용이 아니다.

원래 코드에서 신규4는 실패(미시작3의 잘못된 true·시작1의 새 필드 부재)했고 보정 후 통과했다. 기존 CPU Popen/pipe receiver에 새 metadata를 제공하는 추가1은 legacy 읽기와 cached 결과 변조 거절·반환 권위 false를 검증한다. 최종 수집/실행/JUnit·같은 source hash·static 결과는 증거를 따른다. 예비 실행·format 전 수집은 최종에 합산하지 않는다.

실제 pilot은 image616/source `b401f05`를 유지하며 이번 보정은 아직 native 실행에 공급하지 않았다. 실제 API TLS·Ready4·Unknown180/ExecutionUnknown6/예약/exposure block·DB/PVC/Secret 신원을 GET-only로 확인했다. GUI/driver/kernel/reboot/GPU·DB·회계 변경은 없다. SQL001..062·uv.lock·원본11·동결/native/서명 이력을 보존한다.

## 다음 필수 개발·시험

Spark의 같은 boot와 기존 SSH 접속은 확인되지만 `sudo -n true`는 여전히 비밀번호를 요구한다. 앞선 root SSH 거절과 read-only helper 경계를 유지한다. 이미 승인된 OS 유지보수 자체를 반복 승인 요청하지 않고 실제 root 실행 경로 입력을 기다린다. 허용 경로가 마련되면 원문/key 보존·quarantine/실제 factory 원복 → 검토된610/6.17/headers/DKMS install/build/load/필요 boot·GB10 ALL/headless/native/독립 recovery를 진행한다.

이 보정은 부모 전체 상실 후 독립 guardian·적격 physical/fence 복구를 완성하지 않는다. 같은 설치의 실제 P1 NRI/raw/headACK/current/GPU/반환·기존 비영 정산/다중 노드 → P2 공식 사용자/복구 → P3 운영/RC·고정 source 전체 회귀가 남는다. 과거 Unknown을 새 종료 metadata로 해제하거나 local S1/TEST 양성을 실제 권위로 사용하지 않는다. 첫 배포판은 미완료다.
