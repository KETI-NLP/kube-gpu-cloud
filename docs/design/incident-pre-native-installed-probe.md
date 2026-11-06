# 기동 전 실제 source 검증과 원문 전송 한도 수정

2026-11-06 · 제품 코드 `3e2de0ec` / v0.829 후속 / DB schema068.
[현재 상태](status.md) · [원래 계약](incident-pre-native-probe.md) ·
[실제 공급 검증](../evidence/incident-pre-native-installed-probe-2026-11-06.json) ·
[HTTP 수정 검증](../evidence/incident-pre-native-body-limit-2026-11-06.json) ·
[최종 실제 결정](../evidence/incident-pre-native-disposition-2026-11-06.json).

두 노드의 실제 원문·현재 원래 루트·파일 차단·자기 context 검증을 완료했다.
중앙 보존은 실제 원문 요청 153,608바이트가 공통 HTTP 한도 65,536바이트를 넘어 413으로 거절됐다.
해당 보존 POST만 기존 계약상 상한 266,240바이트로 전달하도록 수정하고 관련94개 시험을 통과했다.
수정의 설치본94개도 재검증해 중앙에 공급했고 동일 원래 journal/body/key를 GPU 재호출 없이 보존했다.
기존 별도 관리자·원자 회계/감사로 해당 GPU2/Credit780μC 보류와 node quarantine을 해소했다.
이는 제한된 기동 전 사고 처리이며 정상 사용자 GPU·비영 측정 정산 수용은 아직 남아 있다.

## 실제 공급과 노드 검증

고정 후보 `50967912`의 제품985파일을 offline wheel7개·의존31개로 구성하고,
설치본에서 관련16전체파일795수집/실행/통과·신규0을 확인했다. 제품 소스 bridge와 실제 GPU 시험은 구분했다.
두 아키텍처의 native 바이너리3개와 자료45개씩을 대조해 새 비활성 경로에 설치했다.
중앙 이미지는 고정 로컬 base를 `--network=none --pull=false`로 빌드해 기존146태그를 보존했다.
승인된 TLS 전송·containerd ref/content·CPU smoke와 임시9개 객체의 원래 UID 조건 정리를 완료했다.
중앙4 Deployment UID와 분리 DB 역할을 보존했고3 Ready/사용자 worker0, gateway는 기존 `f6f4b9d8`다.

기존 source에 자기 노드 입력 GET만5분 위임하고 운영자 자격은 노드에 보내지 않았다.
workstation1과 Spark에서 실제 설치본의 공식 `plan/run/status`와 별도 metadata 재생을 실행했다.
원래 S1/ready/종료 bytes·같은 원래 root inode·read lease·immutable/EPERM과 현재 boot/장치/ELF를 대조했다.
각 노드는 내구 Dispatch 뒤 자기 CUDA context에서4KiB A5 패턴을 읽어 확인하고 free/destroy했다.
네 번째 적격 기록까지 노드별4기록을 보존했으며 status/재생은 원래 bundle과 같고 GPU를 반복 호출하지 않았다.

전후 독립 readback에서 새985/45자료, 기존 설치와 source119파일, 원래 S1 총24,576바이트·이력·차단이 같았다.
새 source/key/epoch·원래 S1 flag 변경·driver/reset/reboot·BPF·SQL migration은 없다.
이 자기 context 진단은 정상 사용자 LWS 실행·과거 GPU 물리 반환·측정 사용량 정산의 수용이 아니다.

## 실제 크기에서 발견한 HTTP 오류

원래 자료가 작은 TEST fixture는 통과했지만 실제 원문 두 개가 포함된 요청은153,608바이트였다.
최종 검증기는 journal별131,072바이트·요청266,240바이트를 허용했으나 공통 middleware는65,536바이트에서 먼저 거절했다.
413 뒤 공식 조회와 READ ONLY35테이블을 대조해 보존·청구·부분 회계가 없음을 확인했다.
추가된 행은 이미 성공한 위임2건의 event/audit/idempotency뿐이다.

공통 한도를 올리지 않고 정규 UUID의 정확한 보존 POST에만 명시적으로 요청 상한을 적용한다.
다른 경로·GET/PUT·`:review`·`:delegate-source-read`는 기존64KiB다.
스트리밍 body 실제 누계로 상한을 검사하므로 거짓 Content-Length로 우회할 수 없다.
JSON 중복 key/비정상 상수, 인증·서명·현재성·CAS·멱등성·불변 event·원자 감사 검사는 그대로다.
한도는 계약 모듈에서 공유해 signed journal·최종 소비자·HTTP가 서로 다른 상수를 갖지 않게 했다.

## 실제 원자 사고 처리와 재생

사고 `0cd14f4c-a948-416f-8b8f-c7006296eaac`의 현재 source·계획·원문4기록·cluster/node/boot와
재무 cut을 기존 최종 소비자가 수용했다. 기존 별도 개발 관리자 계정은 접수·source·관측 contributor와 달랐다.
공식 `incident-resolve`가 CAS·멱등성·Credit·quota·감사를 한 transaction으로 처리했다.
선택35테이블 대조에서 원래 예약/hold와 연결quota6개만 반환되고 비청구 표식·사고 event·감사·멱등 기록이 각각1개 추가됐다.
같은 body/key의 별도 CLI 재생과 그 뒤 조회는35테이블을 바꾸지 않았다.
일반 사용자의 관리자 전용 사고 조회403도 확인했으며 권한을 올리지 않고 기존 심사 계정으로 readback했다.

원래 workload/attempt Unknown·grant와 영구 retirement는 그대로다. `unmeasured_usage=Unknown`,
운영 부담/상한 NULL·물리 반환/정상 정산 false를 보존했다. kernel-transition 영수증을 대입하지 않았고,
장치 재수용은 완전한 원래 기동 전 비취득 근거에 대한 명시적 운영 부담 정책으로 한정한다.
계정 분리는 독립된 사람의 심사가 아니다. node source/key/epoch·원래 S1/차단을 바꾸지 않았고 추가 GPU 호출은0이다.

## 시험과 다음 작업

수정 전 큰 원문 HTTP 시험1개가413을 재현했고, 수정 뒤 관련4전체파일은94수집·94실행·94통과·신규25다.
실패/오류/skip/중복0·경고2,2,488 code SHA·Ruff/format5·mypy4·새 `/tmp` PG 종료를 확인했다.
큰 원문의 무자격401·변조409·정상 보존/재생, 정확한 상한과 초과, chunk·disconnect·다른 경로 제한을 검증했다.
이 TEST 서명·host 자료는 실제 권한으로 승격하지 않는다. 같은 후보의 설치본94수집/실행/통과·신규0도 확인했다.
소스94와 설치본94를188로 더하지 않으며 직전 후보795와도 합산하지 않는다. 전체 수집/전수는 아직 실행하지 않았다.

다음은 새 정상 실행 ID에서 GPU 계산→원문/headACK→실제 종료/차단→비영 정산을 완결하는 P1 수용이다.
전역 임시 GPU/scoped Pod 차단2개는 아직 유지하며 원래 UID 조건 철회 범위 확인이 남아 있다.
완료한 사고/source 검증·보존/결정·파일 차단·source 회전·driver/reset/reboot는 반복하지 않는다.
그 뒤 지원 다중노드/ETA/장애 P1, 같은 설치의 P2, P3 운영·복원·고정 RC/전수 회귀를 마친다.
