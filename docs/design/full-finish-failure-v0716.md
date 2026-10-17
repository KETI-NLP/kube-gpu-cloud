# v0.716 — 원전수 초기 Finish 실패 보존·독립 순서 진단

기준 main `5bbf899a6f0ed7ed06832e9ba3b4777f54af124f` / schema062 / source1712다. [원래 실패·실제 진단·미완료 증거](../evidence/full-finish-failure-v0716-2026-10-17.json). 같은 coordinator10765는 살아 있으며 전체681파일21502건의 최종 종료 집계는 아직 없다. **실제 실패가 관측됐으므로 현재 전수 수용·후보 승격·배포는 하지 않는다.** 별도 문서 branch만 검토/커밋하며 main/source reader를 보존한다.

## 원래 실패가 증명하는 것과 증명하지 않는 것

full-7의 `test_runtime_gpu_plan_creator.py::test_final_bundle_rejects_unvalidated_or_changed_handoff[allocation]`은 setup 통과→call 실패→teardown 통과다. 기존 reporter의 원래 exception chain은 `CreatorLeaseError` 아래 `AssertionError`를 보존했다. 위치는 TEST272의 초기 `finish`→TEST67의 `supply-finish == {rejected: False}` 확인이다. 기존 RPC의 개인정보 보호 경계가 감싼 내부 assertion을 그대로 구분했다.

이는 **allocation 변조 주입/최종 bundle 확인 전에 발생한 초기 Finish 거절**이다. allocation 검증의 실패·통과나 원래 source의 ACK 손실/timeout/EINTR/부하/peer drift/factory 오류 중 어느 것도 이 원문만으로 특정하지 않는다. source.failure의 당시 값은 원전수 reporter에 없으며, 종료된 TEST의 로컬 객체를 ptrace/GDB/attach로 읽거나 새 값으로 재구성하지 않았다.

진행 중 raw 파일을 불변 전체 파일이라고 참조하지 않고, newline까지 완성된 progress/exception **byte prefix snapshot**을 private `/tmp`에 새로 보존했다. 크기/SHA·원본의 동일 prefix 여부·같은 항목의 세 phase와 exception frame을 대조했다. 원문/기존 결과·실패 수·outcome을 수정하지 않았다. 원래 worker/coordinator를 중단하거나 재시작하지 않았다.

## 고정된 별도 진단 결과

동일 source에서 단독1건 session4503과 직전 `[type]`→`[allocation]` 순서2건 session77545를 각각 **한 번만** 실행했고 모두 실제 exit0이다. 각 collection/report/JUnit·source1712 전후SHA를 대조했다. 총 진단 호출3회/고유 node ID2개이며 원전수·관련·전체 통과 또는 실패 해결로 **가산0**이다. 신규 TEST case/생산/TEST source 변경0이다.

별도 TEST process의 원래 `OriginalDaemonOwner.handle`과 fixture command에 관측 wrapper만 씌웠다. 원래 호출/반환/예외는 그대로 전달하고 단계명·enum operation·sequence·경과 시간·기존 bounded SourceFailure만 기록했다. raw request·FD 주소·자격·private exception 문구·권한을 수집하지 않았다. 모든 진단의 초기 Finish는 거절되지 않았고 source.failure도 없었다. 정상 초기 Finish 후 cleanup의 두 번째 Finish 거절은 원래 closed/단일 시도 경계이며 초기 실패로 바꾸어 세지 않았다.

단독/직전 두 사례만으로 원래 실패를 재현하지 못했다. timeout·RPC/native deadline·기대값·현재성·CAS/권한·원래 중앙 회계를 완화하거나 추정 보정하지 않았다. 관측 wrapper의 실행은 별도 진단이지 원전수의 당시 실행 내용을 증명하지 않는다.

## 다음 원인 규명과 실제 수용

원래 full-7의 실패까지 **정확한31파일/885개 원래 순서**를 별도 session40805에서 한 번 진단 중이다. 원래 raw setup 순서·display UUID 정규화기만 집합/순서 대조에 쓰며 결과/outcome은 바꾸지 않는다. 이885는 계획된 선택 수이고 최종 실행/통과 수가 아니다. 낮은 우선순위19·기존 offline 캐시·fresh `/tmp` fixture만 사용하며 실제 클러스터 KUBECONFIG는 주지 않았다. 완료 결과는 아직 미입력이다.

다음 **CI/P1-O3:** 같은 원전수와 고정 순서 진단의 실제 종료·모든 실패/원문/source 대조→실제 실패 단계와 조건 규명·결정적 재현→필요한 최소 보정·실패/경쟁/재시작 관련 시험→고정 보정 source 전수1회다. 미재현의 정상 결과나 기존647건·이전 제품21492건 통과를 현재 실패 해결로 사용하지 않는다. 원전수의 나머지 실패도 종료 전 누락하지 않는다.

이후 같은 build의 공식 배포물/설치자·현재 환경/권한/전달/core-hook 영향→같은 실제 user GPU/독립 allocation·end·fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 usage/원장/Credit·지원 다중노드/진척·ETA/중지/drain→동일 설치P2 공식 여정/복구→P3 장애·backup/restore/RPO·RTO/runbook/RC가 남는다. 제품690/수용694·후보712 LOCAL/697 철회·oldGap/Unknown180·첫 배포판 미완료를 유지한다.

이번 실제 host 설치/원격 code·ELF 전달/새 hook/클러스터·RBAC·GPU·회계 효과0이다. 과거 전달 거절을 재시도/우회하지 않았다. SQL001..062/uv.lock/원본11/동결45·native/서명/dump·ARM/AMD64 준비물은 보존하고 DB35는 접촉하지 않는다. 실패를 이유로 OS/설치 반복·새 source/프로젝트·Unknown 소급 해제·선택 기능을 추가하지 않는다.
