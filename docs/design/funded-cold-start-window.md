# 새 실행의 기동 시간과 Credit 예약

기준은 `0dc9402`의 실제944/source8/schema066이다. 이 증분은 P1-O3/R2의
새 native/LWS 기동에 필요한 중앙 시간·예산 계약을 보정한다. 실제 GPU 기동이나
원래 Unknown 정산을 완료한 기록은 아니다. [첫 배포판 운영 계약](first-release-operating-contract.md)의
운영 반환을 따르며, 물리 backing 연구를 새 필수 gate로 추가하지 않는다.

## 확인한 결함과 변경

[실제 사전 검사 기록](transient-table-provenance.md)의 118,553ms는 읽기 전용 owner
검사 수용 시간이지 실제 사용자 실행 수용 시간이 아니다. 그러나 중앙 `Policy.admit`의
고정 시작 창 30초보다 길다. 만료 grant를 재사용하거나 현재성 검사를 생략하는 해결은 하지 않는다.
별도 새 `/tmp` PG의 변경 전 재현은 시작 창 입력422와 기본 hold630,000을 확인했다.

가격 binding에 운영자 전용 `start_window_ms`를 추가했다. 생략 시 기존30,000ms,
정수30,000..600,000ms만 허용한다. 사용자 draft가 기동 시간을 임의로 늘리는 API는 아니다.
기존 관리자 인증·현재 권한·If-Match/CAS·Idempotency-Key·원자 감사 경로를 사용한다.

새 Credit 집행 실행의 계산은 다음과 같다.

```
가격 예약 시간 = start_window_ms + remaining_ms + cleanup_margin_ms
start_before = grant 발행 시각 + start_window_ms
hold.valid_until = start_before + remaining_ms + cleanup_margin_ms
```

CPU·GPU·메모리의 기존 `resource_request`/가격 반올림·4scope 예산과6scope quota를
재사용한다. 예를 들어 GPU1·실행600초·정리30초·초당1,000microcredits이면 기본 창30초의
새 hold는660,000, 창300초의 새 hold는930,000이다. 실제 charge는 기존 사용량 원장으로
계산하며 이 최대 예약 시간을 실제 사용량으로 청구하지 않는다. 새 회계기·수집 DB는 없다.

Quote/사용자 preflight/중앙 prepare는 같은 시간을 계산한다. Quote의 30초 유효기간은
가격·가용성 추정의 현재성 기한으로 유지하며 기동 창과 혼동하지 않는다. UTC 월 경계와
grant 발행 후 최종 valid_until을 재검사하고 실패하면 price pin/hold/quota를 함께 원복한다.
LWS는 시작 창과 실행 상한 합계900초를 유지한다. 예산이 충분해도 이를 넘으면
preflight와 실제 예약에서 거절한다. 정리 여유는 이 실행 합계와 별도로 가격 예약에 포함한다.
운영자가 허용한 시작 여유 안의 잠재적 조기 할당 노출까지 모두 예약한다. 사용자가 이 창을
선택하는 것은 아니며, 기존 독립 절대 deadline/현재 권한 검사를 없애거나 타이머를 자동 연장하지 않는다.

사용자 LWS는 중앙이 발행한 같은 grant의 `start_before`를 컴파일러로 전달한다.
컴파일러는 남은 시작 창600초·그 이후 실행 성분의 사용자 상한·전체900초를 함께 검사한다.
이 값이 없는 오래된 순수 compiler 입력은 기존30초 상한만 사용한다. 컴파일 결과 자체가
실행 권한은 아니며 공식 route 재컴파일과 native 현재성 검사는 계속 원래 중앙 그룹을 대조한다.
placement 승인 만료도 그대로 적용하므로, 짧거나 만료된 승인을 긴 시작 창으로 갱신하지 않는다.

SDK 보고자 신규 등록의 기한도 현재 mutable binding 대신 그 producer의 발행 grant를 따른다.
기존 기본30초 등록 관례와 저장된 producer 만료는 유지한다. 보고 권한의 만료 계산은
GPU 종료·반환 증거가 아니며 원래 사용량/정산 심사를 대체하지 않는다.

## 과거 실행과 호환성

SQL067은 기존 `credit_rate_bindings`에 기본30초 열을 추가할 뿐이다. SQL001..066,
grants/start_before, 기존 hold의 initial/valid_until/binding revision, 원장·Unknown·호출 slot,
과거 source 원문과 감사 이력을 바꾸지 않는다. 기존 grant의 연장 API는 만들지 않았다.
Credit 비집행 기존 경로의 시작 창은30초로 유지한다.

생략/명시 기본30초의 관리자 요청 hash는 이전 형식과 같게 유지한다. 오래된 캐시 응답은
저장 이력을 고치지 않고 response schema의 기본값으로 읽는다. 완료 bootstrap의 canonical
문서에서는 기본30초를 생략해 이전 plan hash/replay를 유지하고, 명시 비기본 창만 hash에 고정한다.

## 설치·복구 운용

새 후보는 schema067이며 API/OpenAPI·offline 설치·gateway·DB 여정의 현재 schema를 함께
맞췄다. 기존 actual944/schema066을 이 문서만으로 업그레이드한 것으로 표시하지 않는다.
새 후보 적용 때에는 기존 공식 offline 공급과 분리 DB-owner migrate→bootstrap/check를 사용한다.
보존35DB는 대상이 아니며 이번 DB 시험은 새 `/tmp` PG뿐이다.

기존 실제 설치의066 backup을 잃지 않도록 공식 backup/snapshot CLI와 restore-upgrade 검증에
명시066 입력을 유지한다. 053/062/066 원본을 정확한 SQL checksum으로 확인하고, 복원본에서만
067 migrate 후 역사 상태·원장·Credit·Unknown을 대조한다. 비교에서 새 열은 기본30초인지
먼저 검사한 뒤에만 제외한다. 비기본 값을 숨기거나 source profile을 바꿔 수용하지 않는다.
066→067의 새 table/수명/권한 영수증 생성은0이며 격리·실행 금지 flag도 유지한다.
새066 역사 snapshot은 backup과 같은 UTC로 비교한다. 기존053/062 snapshot의 비교 관례는
바꾸지 않는다. 이전066 도구가 만든 current-schema backup bundle은 보관된 동일066 도구로
먼저 검증·격리 복원하고, 그 복원본에서067 도구의066 upgrade snapshot을 만든 뒤 이행한다.
새066 capture의 역사 snapshot 형식과 과거 current-schema 형식을 같은 원문으로 취급하지 않는다.

운영자는 새 후보가 정상 준비된 다음 현재 binding을 GET하고, 기존 가격·정리 설정을 유지한
PUT에 필요한 시작 창·현재 revision·새 멱등 key·사유를 명시한다. 그 뒤 quote/preflight와 실제
새 grant/hold를 대조한다. 설정 변경은 과거 Unknown을 풀거나 같은 tenant 노출 차단을 우회하지 않는다.
source 신원·원래 실행의 종료/차단/장치 grant 반환과 중앙 독립 심사는 별도로 충족해야 한다.

## 검증과 잔여

실행 결과·고정 설치 SHA·수집/통과 수·실패 이력은
[이 증분의 검증 자료](../evidence/funded-cold-start-window-2026-11-03.json)에 기록한다.
최종946(`195ab52af379`)/schema067의67전체파일은 **2,034수집/2,034실행/2,034통과**다.
새 계약 파일35·별도 수집/JUnit ID 일치·실패/오류/skip/중복/잔여 fixture PG0,
Ruff/format44·mypy20·OpenAPI, TEST/helper1,148 SHA와 audit1,930/이전2,973을 대조했다.
전체35,024는 수집만 했고 전수 실행/통과는0이다. 초기2실패, 미완성 후보의 사용자 LWS
준비1실패, fixture 보정 전 결과와 이미 실행 중인 시험 종료 후 미착수19묶음은 원본을 보존했다.
선택 wiring42통과와 이전 소스의 통과를 최종2,034에 합산하지 않았다. 마지막 소스/설치에서 모두 다시 실행했다.
로컬 positive는 실제 GPU·fence·물리 반환 권한이 아니다. 실제 클러스터에 새 코드·SQL067을
적용하거나 새 GPU/LWS를 실행·정산한 수용은 아직 없다.

다음은 P1-O3/R2 원래 native/독립 제어의 적용 가능한 운영 반환을 실제 수용하고, 필요한
새 후보의 공식 공급과 정상 예산·현재 사용자 binding의 GPU/LWS·관측·중앙 비영 정산·다중노드로
연결하는 일이다. global NVML ALL/전체 firmware backing 연구, 선택 UI나 새 회계기는 추가하지 않는다.
이후 같은 설치의 P2 사용자 여정→P3 복구/운영/RC·고정 전수 회귀를 완료한다.
