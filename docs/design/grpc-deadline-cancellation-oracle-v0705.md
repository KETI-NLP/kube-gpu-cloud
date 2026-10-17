# v0.705 — gRPC deadline 취소 경합의 TEST 기대값 보정

기준 `62948bda4765bf5a4cb5ef007d35804c143c7a80` / DB schema062. 별도 작업트리의 TEST 두 함수만 보정한다. 생산 Python/Go·공유 fixture/CLIENT·통신 구현·timeout·권한·회계는 변경하지 않는다. main의 원래 전수는 같은 HEAD/source1710으로 계속 실행하며 그 실패를 보존한다.

## 확인된 실패와 원인 근거

원래 전수의 `test_lost_whole_reply_latches_transport_preserves_original_execution_and_no_retry`는 기대한 `DEADLINE_EXCEEDED` 대신 `CANCELLED`를 받아 call 단계에서 실패했다. 오류 코드 assertion이 앞에 있어 뒤의 latch·보존·재시도 검사는 실행되지 않았다. 따라서 원전수의 그 실패를 안전 상태 통과로 해석하지 않는다.

같은 원래 생산 소스의 별도 소유 fixture 12회에서 deadline 코드11회와 cancellation 코드1회를 실제 관측했다. cancellation 상세는 `RST_STREAM` 오류 코드8이며 관측 시간은 약1초였다. 모든12회에 전송 오류 주입1회·loss latch·같은 실행 open·backend 호출0·효과 이력 불변·후속 요청 거절·같은 primary FD 보존을 독립 확인했다. 진단12회는 전수/보정 소스 통과 수에 합산하지 않는다.

고정 의존 grpc-go1.78.0의 `internal/transport/http2_server.go` 622~636행에서 deadline timer가 `closeStream(..., http2.ErrCodeCancel, ...)`을 호출한다. 파일 SHA256은 `b545bca599b5d223f6deb1be1cd53150fe99af8314ccccb48a29e1660bc51a8b`이다. 이는 관측한 RST8의 같은 구현 경로와 일치하며 서버 timer와 클라이언트 alarm의 순서에 따라 종료 코드가 달라질 수 있다. [공식 deadline 설명](https://grpc.io/docs/guides/deadlines/)과 [취소 설명](https://grpc.io/docs/guides/cancellation/)도 참고한다. 라이브러리를 업그레이드하거나 오류 코드를 생산 경로에서 강제 정규화하지 않는다.

## 보정 계약과 유지할 경계

응답 손실 시험은 반환 코드를 검사하기 전에 전송 시도 정확히1회·loss latch와 pin·동일 execution open·추가 backend/native 효과0·다음 요청 거절을 검증한다. 정확히 `{"error":"DEADLINE_EXCEEDED"}` 또는 `{"error":"CANCELLED"}`만 허용한다. raw 성공, 빈 결과, 추가 필드나 다른 오류로 일반화하지 않는다.

이미 확인된 원래 효과의 클라이언트 응답 유실 시험도 먼저 원래 결과 보존·다음 metadata 재생 성공·원래 실행1회/실패 latch 없음부터 확인한 뒤 동일한 두 종료 표현을 검사한다. 실제1초 client timeout·원래5/10초 결과 관측과 close/drain·이미 존재하던 TEST 진단 신호 조건은 변경하지 않는다. retry·grant·refund·새 owner/연결·물리 반환·정산 권한을 추가하지 않는다.

AST 대조는 두 test 함수 외 모든 모듈 문장·함수·fixture·CLIENT·인수/parametrization이 같음을 확인한다. source1710 중1708개는 그대로다. 기존 SQL001..062/uv.lock·원본11/보존45·native·서명 원문/덤프·oldGap/Unknown180/예약/Credit/slot을 보존한다. 원래 전수 worker에 attach·신호·재시작하지 않았다.

## 검증 수준과 다음

[검증 증거](../evidence/grpc-deadline-cancellation-oracle-v0705-2026-10-17.json)는 닫힌 관련/정적 결과·별도 진단·원전수 실패의 불변 추출본과 private116개 원문 경로/크기/SHA를 고정한다. 실행 중 원전수의 append 로그 전체를 SHA로 동결하지 않는다. [grpc-go 버전 고정 원문](https://github.com/grpc/grpc-go/blob/v1.78.0/internal/transport/http2_server.go#L622)도 같은 deadline RST 경로를 제공한다.

최종 관련6파일은 **170 수집/170 call 실행/170 종료/170 통과·신규0·실패/오류/skip0**으로 실제 종료됐다. 두 worker/coordinator 모두 exit0이고 원래 collection/report/JUnit ID 및 source1710 전후SHA가 일치한다. source1708 불변·fixture/생산 코드 불변과 현재 main의 원래 source1710/HEAD/깨끗한 상태도 대조했다. 별도12회 진단과 원래 source 통과는 합산하지 않는다.

정적9개 관문·mypy680 오류0·새 전체 **21490개/680파일 수집만·새 source 전수 실행/통과0**이다. canonical case 집합도 원래 전수와 같으며 새 사례는0이다. 실제 원전수는 알려진 기대값 실패1건을 보존한 채 아직 실행 중이며 닫힌 부분 통과를 보정 source 전수로 채택하지 않는다. 실제 제품/GPU/정산과 첫 배포판은 미완료다.

최종12경로 검토10개 관문도 실제 exit0이다. private116·이전138/176개 SHA·보존45개·원본11·자격 패턴·전체 생산 경로와 source1710/기존1708 불변을 확인했다.

다음 **CI/P1-O3:** 원래 전수 실제 종료/실패 원문 대조 후 보정 branch 통합과 고정 보정 source의 새 전수다. 이어 새 공식 배포물/설치자 검토와 같은 build의 독립 allocation/end/fence/전체 inventory/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·backup/restore·RPO/RTO·runbook·RC다. 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/정산0을 유지한다. 완료한 OS/설치 반복과 oldGap/Unknown 소급 해제0이다.
