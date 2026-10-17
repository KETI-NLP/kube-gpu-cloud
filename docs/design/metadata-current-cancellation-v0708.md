# v0.708 — 원래 current 검사 중 caller 취소 경계 보정

기준 `0be8c04` / DB schema062. [실제 LOCAL 검증 원문](../evidence/metadata-current-cancellation-v0708-2026-10-17.json). 역사적 CRI line194 실패의 발생 원인은 여전히 미확정이며, 이번에 결정적으로 재현한 결함과 구분한다. 첫 팀 배포판은 미완료다.

## 계약과 재현한 결함

원래 Go metadata/control은 context를 확인한 뒤 `current()`로 같은 peer·커널 신원·설치 원문을 다시 검사한다. 이 검사는 실제 I/O를 포함할 수 있다. 그러나 검사 중 caller가 취소되면 검사 직전의 context 확인만으로는 충분하지 않았다.

새 로컬 seqpacket 시험에서 다음 세 가지를 결정적으로 재현했다. sleep으로 운 좋게 경합을 맞추거나 원래 성공 기대값을 넓히지 않았다.

- metadata 응답 후 current callback이 context를 취소했는데 응답이 수용됐다.
- control ACK 후 current callback이 context를 취소했는데 Prepare 성공으로 반환됐다.
- control의 전송 전 current callback이 context를 취소했는데 query가 전송됐다.

생산 변경은 `crihook/control.go`와 `crihook/message.go`의 기존 current 호출 직후 context 재검사 네 곳뿐이다. 기존 취소 사전 검사·동일 current callback·peer/원문 검사·한 번의 전송·응답 digest/sequence/닫힌 스키마를 유지한다. deadline 증가·메시지 재시도·새 reader/권위/회계기는 없다. EINTR 처리나 syscall 수신 구현은 바꾸지 않았다.

실패 시 Prepare의 소비 latch는 유지되고 이미 전송한 sequence를 되돌리지 않는다. 미완료 scope를 Finish 완료로 표시하거나 새 연결로 재시도하지 않는다. 이미 받아들인 native 호출은 기존 owner가 drain하며 취소/반환을 추정하지 않는다. 중앙 usage/release·원장·Credit 및 현재 권한/CAS/불변 이력·원자 감사는 불변이다.

## 실제 검증과 집계

신규 Go 최상위 시험5건은 수정 전 **5실행/5종료·2통과/3실패**, 수정 후5통과다. 취소 전환3건 외에 예상치 못한 SCM_RIGHTS 1개와 ancillary 한도를 넘는32개 수신의 거절·FD 누수0도 확인했다. 실제 owned 연결과 FD만 사용했으며 물리 반환/할당/클러스터 권위가 아니다.

고정 보정 source1712에서 다음을 별도로 종료 대조했다.

- Go 관련3패키지 단위/하위 항목 **384 run/384종료/384통과·실패/skip0**이다. 신규5건이 포함된다.
- 같은3패키지 race 검사는 별도384항목 run/종료/통과다. 앞의384에 가산하지 않는다.
- 기존 Python7파일은 **123수집/123 call 실행/123종료/123통과·실패/오류/skip0**, raw collection/report/JUnit·source1712 전후SHA 일치다. Go 항목과 단독5를 Python 수에 가산하지 않는다. 기존 양성 wire·first factory·Finish 손실·현재성·경쟁/재시작 검사를 유지했다.
- Go 서식/vet·diff 검사 통과다. 전체 Python681파일 **21492건은 수집만·전수 실행/통과0**이며 기존 정규화 case 순서 동일·신규 Python case0이다. Python source와 타입 계약은 바꾸지 않았고 새 mypy 실행을 주장하지 않는다.

source1712 중 기존1709개는 불변이다. SQL001..062/uv.lock·원본11/동결45·과거 native/서명 원문/dump·oldGap/Unknown180을 보존한다. 실제 클러스터/host/GPU·운영 DB/보존35DB 접촉·배포·비영 정산은0이다. 마지막 실제 제품은 image690/source75d4796/수용694이며 후보697 철회를 유지한다.

## 전체 모듈 검사에서 확인한 미완료 조건

관련3패키지의 readonly Go 시험/race는 통과했지만 전체 `./...` 모듈 조회는 go.mod 정리를 요구했다. 새 `/tmp` 검사에서 `go mod tidy -diff`만 수행해 직접/간접 참조와 checksum 누락 차이를 얻었다. actual exit1은 비어 있지 않은 diff이며 Go 전체 시험 실패 수가 아니다. go.mod/go.sum 전후SHA 동일·자동 tidy/업그레이드0·전체 Go 모듈 시험 실행0이다. 관련384건을 전체 Go 통과로 표시하지 않는다.

다음 **CI/P1-O3:** 현재 선택 버전·캐시와 diff를 대조해 Go 모듈 그래프를 최소 정합화하고 readonly 전체 Go build/test를 검증한다. 이어 고정 보정 source의 Python 전체 회귀를 별도 한 번 실행한다. 역사적 일회성 line194 원인을 확정했다고 주장하지 않으며, 정상 결과가 나올 때까지 긴 순서 진단을 반복하지 않는다. 현재 계약과 전체 회귀 결과로 새 source를 심사하고 과거 실패 원문은 유지한다.

그 다음 새 공식 offline 후보/설치자 검토→같은 실제 user GPU의 독립 allocation/end/fence/전체 inventory/host FD-VMA·S1/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지/drain→동일 설치P2/P3/RC다. 완료 기준을 CI나 로컬 fixture 통과로 축소하지 않는다.
