# v0.700 — 실제 original OCI wire 호출 계약 보정

기준 `d384fe405ad8c51f5fd35e0b6efa3746ec363c6b` / schema062. [증거](../evidence/original-oci-real-wire-contract-v0700-2026-10-17.json). 실제 제품 source75d4796/image690·마지막 실제 수용694는 유지한다. 이번은 LOCAL 구현·시험이며 실제 GPU/배포/물리 반환/중앙 정산 수용이 아니다. 첫 배포판 미완료다.

## 전체 CI에서 발견한 결함

전수 pytest 전에 CI의 전체680 source 타입 검사를 수행했다. mypy가180건/31파일을 보고했고 다른8개 정적 검사(Ruff/서식/OpenAPI/podresources/NRI/CRI proto/문서/diff)는 통과했다. 이를 더 작은 검사나 오류 억제로 green 처리하지 않았다.

GPU pre-store의 실제 `bind_create_template(raw, *, sandbox_id, **policy)`에 위치 인자를 넘기고 원래 sandbox 정책도 빠뜨린 호출이 있었다. 실제 함수는 TypeError를 발생시키고 바깥 경로는 EnrollmentError로 거절했다. 기존 시험은 두 위치 인자를 받는 lambda 대역과 TEST 문자열 wire를 써서 차이를 가렸다. 이 결함을 GPU 드라이버나 노드 종료로 해석하지 않는다. CPU subclass의 original_oci는 공통 메서드보다 인자 하나가 부족했으나 실제 CPU packet은 애초 GPU-only original_create를 금지한다. 두 계약을 구분해 보정했다.

## 구현과 실패 경계

GPU 호출은 같은 원래 execution target·sandbox wire에서 기존 `_rpc_policy`를 재사용하고 sandbox_id를 keyword로 전달한다. 별도 validator/권위/회계기를 만들지 않았다. 원래 template/요청 SHA·sandbox/CNI/CID·현재 creator/lease·Pod 전후 대조·중앙 프로그램·image/user·accepted store/native handoff 조건은 그대로다. 잘못된 첫 producer는 원래 metadata latch를 소비하며 재무장하지 않는다.

CPU 메서드는 공통 서명에 맞는 optional 인자를 받되 non-null GPU create 입력은 current 검사 뒤, metadata latch/producer I/O 전에 거절한다. 외부 CPU packet은 필드가 null이어도 존재 자체를 계속 거절한다. 기존 네 인자 CPU 경로·단일 CID·재전송·worker 재시작 계약은 보존한다.

GPU fixture는 실제 canonical Run/Create와 기존 keyword-only binder를 사용한다. 현재 target의 UID/GID/privileged/rootfs/no-new-privileges·Pod UID/handler를 어긴 양쪽 wire와 request/hash를 서로 일치시키더라도 실제 validator가 거절해야 한다. 비교-only 대역으로 결과를 만들지 않는다. 중앙/native 권한 port는 TEST이며 이 시험을 물리 반환이나 실제 allocation/fence로 승격하지 않는다.

## 실행한 검증과 아직 실패하는 gate

최종 관련126파일은 fixture 역참조101파일과 직접 호출/설치·전송 경계를 포함한다. 4956 수집/4956 통과/0 skip·실패/오류0·신규21이며8개 비중복 shard의 collection/JUnit이 정확히 일치한다. 이번 최종 실행에는 skip이 없으며 증거의 skip_records도 빈 목록이다. source1705 SHA는 최종 실행 전후 동일하고 이전1698개는 불변이다. 전수 프로젝트 pytest 수집/실행0이다.

처음 실제 계약 재현9개가 실패했다. 보정 후 예비58개는 통과했지만 Go module cache를 명시하지 않은22개는 GOPROXY=off 상태의 setup 오류였다. 기존 보존 캐시를 명시한 최종 실행에서 다시 검증했으며 예비 통과/실패/오류를 최종 수에 더하지 않는다. 다운로드나 검증 완화로 우회하지 않았다.

전체 mypy는 두 계약 오류가 제거된178건/29파일로 여전히 exit1이다. source680개 검사 범위·pyproject/CI 설정·오류 억제는 바꾸지 않았다. 현재 전체 CI 또는 RC 통과를 주장하지 않는다. 남은 파일 목록과 원래 출력은 증거에 고정한다.

## 후보 승격 보류와 보존

미배포 후보697에는 이 알려진 결함이 포함되므로 설치자의 새 허용 literal을 철회하고 외부 I/O 전 거절을 시험했다. 후보의 wheel/image/ARM capsule을 삭제·수정·relabel하거나 재빌드하지 않았다. v698 private91개 SHA는 보존됐지만 현재 payload756의 두 수정 module hash는 이전 것과 다르다. 이전 후보를 수정된 source로 표현하지 않는다. 전체 CI 보정 뒤 새 고정 source로 다시 후보를 만들어야 한다. 기존 실제 pilot에 rollout/rollback하지 않았다.

SQL001..062/uv.lock/원본11·동결45/native·기존 evidence wire·signed raw/dump·oldGap/Unknown180/예약/Credit/slot을 보존했다. 원격 전달·클러스터·runtime host·운영DB/보존35DB·새 hook/GPU·정산0이며 이전 데이터 전달 요청은 미응답이다. 거절된 작업을 우회/재시도하지 않았다.

다음 **CI/P1-O3:** 남은29파일178건의 타입 계약을 검사 범위/오류 억제 변경 없이 한 묶음으로 보정하고 고정 source 전수 회귀를 수행한다. 이후 새 보정 후보를 준비한다. 후보697을 보정된 것처럼 재표기하거나 승격하지 않는다. 대기 중인 전달 범위 응답과 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3/RC가 남는다. 완료한 OS/설치 반복·부분 metadata 권위 승격·과거 Gap/Unknown 소급 해제0이다.
