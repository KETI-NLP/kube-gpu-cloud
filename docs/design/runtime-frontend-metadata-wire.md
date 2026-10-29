# 공식 start 응답의 FD 보존과 JSON 메타데이터 경계

기준 `3bc775ce73548cb1bb3ca58a56539614c78fb5dd` / v0.829 후속 / schema064. [검증](../evidence/runtime-frontend-metadata-wire-2026-10-29.json). 전체 frame 소실 복구 연결 중 발견한 공식 시작 응답의 선행 결함을 보정했다. 별도 FD keeper는 아직 제품에 연결·공급·수용하지 않았다.

## 실제로 재현한 원인

`OriginalKubeletManager.start()`는 원래 자식의 SCM_RIGHTS를 받아 부모에 보존한 `RetainedFrontendResources` 객체를 반환한다. `OriginalFirstKubelet.start()`도 그 객체를 유지해 반환하지만 공식 frame은 이를 `original_FD_metadata`에 그대로 넣어 `json.dumps`로 출력했다. 기존 installer TEST는 이 값을 dict로 대신해 실제 객체의 직렬화 실패를 놓쳤다.

실제 자기 CPU 자식·pidfd·Unix SCM·원래 FD 객체를 만들고, 제품 `_main`의 start 응답 문장을 실행해 `TypeError: Object of type RetainedFrontendResources is not JSON serializable` 1실패를 확인했다. 이후 최종 시험은 제품 응답 문장과 중첩 `answer` writer 본문까지 실행한다. privileged prelude/route는 TEST adapter로 분리했으며 전체 Root frame을 실행한 것은 아니다. 이 결함을 과거 실제 cluster health 내부 예외의 확정 원인으로 소급하지 않는다.

## 계약·구현

공통 FD custody 모듈의 `metadata_summary()`는 **정확한 원래 객체 타입**만 받고 원래 `current()`를 읽기 전후에 검사한다. 부모가 보존한 객체와 FD는 그대로 두고 다음 6필드의 분리된 JSON 값만 반환한다.

- `profile=gpu-platform-original-frontend-metadata/v1`
- 원래 resource record의 `resources_sha256`
- `metadata_only=true`
- `native_ready=false`, `physical_release_verified=false`, `settlement_authorized=false`

FD 번호·PID·경로·새 owner·복원 입력은 출력하지 않는다. 해시는 복제 가능한 메타데이터 결속이지 allocation/fence/정산 권위가 아니다. 읽기 도중 record가 바뀌거나 원래 객체가 닫혔으면 응답을 쓰기 전에 거절하며 보존 사본을 자동 폐기하지 않는다.

공식 frame은 이 projection만 기존 start 응답에 넣는다. installer port는 같은 공통 계약으로 정확한 키·profile·SHA256·엄격 bool을 검사한다. 빈 legacy dict·누락/추가 FD/PID/path·숫자 bool·참인 권위 플래그는 거절한다. 잘못된 응답은 기존 transport-rejected/pending 상태를 유지하며 재동기화/재전송/새 프로세스 채택은 없다. 관측 timeout만 발생하면 같은 pending 요청의 늦은 원래 응답을 `receive_pending()`으로 받는다.

원래 FD 클래스·manager/driver의 반환 객체와 수명·SCM publication/ACK·Owned/Raw/stop/restore·native journal·중앙 사용량/원장/Credit은 변경하지 않았다. 기존 TEST 함수도 그대로이며 pipe peer의 start fixture 1줄만 새 비권위 요약으로 바꿨다. 새 source/권위/회계기/SQL은 없다.

## 시험과 보존 수준

같은4458 SHA·관련 **13전체파일 421수집/421실행/421통과(신규32)**다. 중복 없는282+139·실패/오류/skip0·경고6·JUnit 합418.311초이며 병렬 wall time이 아니다. 정확한 collection/JUnit ID·각 source 전후를 대조했고 새/tmp PG teardown 뒤 pidfile0이다. 전체 프로젝트 수집/회귀·실제 GPU 시험0이다.

신규 시험은 실제 CPU/SCM 객체→실제 frame 응답 문장/writer→실제 installer pipe의 응답을 연결한다. 응답 유실 뒤 같은 pending 수신/두 번째 start0·분리된 dict 변경 시 원래 record 불변·21종 손상/위조 응답·원래 타입 아닌 객체5종·record 선변경/해시 읽기 도중 변경·닫힌 원래 객체를 검증한다. 기존 EOF/32경쟁/감독 실패·FD/custodian·prefix raw/로컬 TLS/API·새PG 회귀도 포함한다. Root/native/GPU/end 양성은 TEST이며 실제 비권한 native preflight 거절은 유지된다.

예비89통과·제품 TypeError 재현1실패·처음 복구한 시험 Python에 `os.pidfd_open`이 없던 환경1실패는 최종421에 가산하지 않는다. 제품을 fallback/완화하지 않고 `/usr/bin/python3.12`의 별도0755 사본 환경으로 교정했다. lint/format5·type3·diff/design·SQL64/uv.lock·원본11/동결45·범위 밖 AST/기존 TEST 함수 보존을 확인했다.

## /tmp 삭제 뒤 환경·증거와 공급

사용자의 `/tmp` 전체 삭제 뒤 기존 `/tmp`의 비공개 감사·fixture·도구/자격 경로는 재사용하거나 복구했다고 표시하지 않는다. Git에 커밋된 과거 증거 요약은 남지만 과거 원문의 현재 재대조는 불가능하다. 이번 새 source/수집/JUnit/감사67참조는 backup의 `.local/regression-evidence/native-frame-wire`에 보존했다. [환경 복구 지침](../handoff/sol-development/06-environment-recovery.md)을 우선한다.

Python 사본·고정 Go 의존성/빌드 cache·Go 작업 공간도 backup에 있다. Go 의존성은 기존 go.mod/go.sum readonly와 공개 프록시 checksum 검증으로 재확보했고 시험 중에는 GOPROXY/GOSUMDB off다. 짧은 Unix socket 경로 및 새 PG만 실행기 소유의 무작위 `/tmp/gp-rg.*`를 사용한다. 실행기는 루트 여유10GiB·등록된 누적 fixture4GiB 미만을 새 실행 전에 요구한다. 이는 진행 중 native 작업을 취소하는 timeout이 아니며 미등록 자료를 삭제하지 않는다. 새 PG 정상 teardown 뒤 이번 다섯 phase의 등록 fixture는 총167,923,712byte로 보존했다. 기존 자료 추가 삭제0이다.

개발 payload **911 / 08157f734ff66677af7085ceb2c3bccbd563871a148688750f93e068c19af4fc**, agent1/script2 변경·미공급이다. 실제 ARM b0b5/중앙317은 이전 이력이다. 이번 실제 cluster/host service/GPU/기존 DB/source/Unknown/Credit 조회·변경·보존35DB 접근0이다. 새 Root helper·관측/권한·노드 설정 변경0이다.

다음 필수는 원래 FD의 전체 producer/frame 소실 독립 보존·제어, 불확실 native transaction/실제 in-flight IO·host 복구와 적격 실제 allocation/end/fence다. 이어 같은 실행 P1 source/S1/Raw/archive/headACK·재전송/current·기존 중앙 비영GPU/LWS/지원 다중노드 정산→동일 설치 P2 공식 사용자 여정→P3 고정 장애/복구/RC·최종 전수를 수용한다. 완료 JSON 경계/입력 중지·같은 설치·Rancher 이동을 반복하지 않으며 첫 배포판 미완료다.
