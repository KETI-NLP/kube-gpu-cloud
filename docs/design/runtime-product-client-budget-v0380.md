# v0.380 — 제품 CRI client10 경로와 실제 중앙 재확인

2026-10-06 KST, 기준 `04a8e01`, 제품 소스 v0.379 유지, DB schema062.
[검증](../evidence/runtime-product-client-budget-v0380-2026-10-06.json).

## 검증 경계

기존 supply 시험은 TEST raw socket의60초 관측을 사용했다. 새
`test_runtime_cri_production_budget.py`2건은 원래 Go daemon의 자식에서 설치 receipt와 실제
제품 `CRIClient.invoke`를 사용하며 제품 IO10초를 바꾸지 않는다. TEST용 명시 dependency 경로와
정확한 module SHA를 검사한다. interpreter/argv/hash는 실제 코드 권위나 allocation/fence
등록의 증거가 아니다. 합법적 client socket의 connect/send/receive·stdio 전달을 검증한다.

기존 원래 source·record/inode·Begin/Publish/Finish·post-mount factory/node·거절1·journal
sequence0 검사 전체를 유지한다. client 실패만으로 통과하지 않으며 full factory 경로까지
확인한다. TEST-only Current/mount/GPU/provider는 그대로다. receipt 응답을 읽어도 positive
native/GPU 권위는 없어 의도대로 unavailable이며, 예외 context의 TimeoutError를 구분한다.
이는 **제품 client를 사용한 로컬 거절 경로**이며 성공 wire/native/GPU/actual 지연 수용이 아니다.
별도 기존 transport 시험의 positive fixture를 이 경로의 positive 권위로 합치지 않는다.

같은 고정 source1,212에서 진단2/2가8.041·8.049초에 timeout 없이 거절됐으며 동시에 실행한
기존 owner/first72/72도 종료했다. 원래 두 handle/로그/XML/terminal을 보존하고 최종 회귀에
합산하지 않는다. 검증된 v0.379 wheel-only 제품으로 새2/2도8.633·8.009초에 통과했다.
개발 product bridge는 없고 부모가 로드한 제품306 module은 설치 prefix에서 왔다. 새 TEST만
추가됐으므로 제품/script/lock byte가 동일한 기존 설치물을 재사용했으며 새 설치물로 표시하지 않는다.

제품/native/SQL/lock/현재 권한/CAS/멱등성/lease·중앙 usage/release/원장/Credit 변경0이다.
새 권위·source/key/회계기·client 재접속/replay·native 취소·Unknown/Credit/호출 slot 해제 없음이다.
처음 새 TEST의 format 검사는1파일 재정렬을 요구했고 source 고정 전 formatter로 보정했다.

## 실제 읽기 전용 상태

13:42:26.525805 UTC, 동일 subject/cluster/node UID·boot/helper/API350 UID·image pin을 전후
재확인했다. 제품 역할 gp_api로 TLS verify-full/password 연결 뒤 REPEATABLE READ/READ ONLY
transaction에서 집계했다. TLS live/ready200·두 node Ready·Ready Pod6·schema062·적격 LWS0·
Unknown 예약1/Credit1·usage/ledger0다. 원래 Unknown의 선언은 두 node/GPU_per_node0이며
실제 GPU 미노출·반환/fence 또는 공유 pool/예산 격리로 해석하지 않는다.
host/network/RBAC/자격/DB DML·Unknown 변경0·node exec0·보존35DB 시작/migrate0다.
읽기 권한 및 건강 상태는 새 admission이나 actual CPU/GPU 실행 성공이 아니다.

## 다음 필수 개발·시험

최종 고정1,213 source/관련20파일의 비중복316+97+162는 **575 수집/실행/통과**·실패/오류/
skip0·원래 모두 exit0(680.898초)다. 최종 client의 negative 경로는9.260·8.047초이며 IO10은
그대로다. log/XML/terminal·48개 private reference SHA·own fixture 잔류0/signal0을 확인했다.
초기/설치/이전 결과를 최종에 합산하지 않는다. 전체400파일9,854는
수집만이며 전수 통과가 아니다. 이전 v0.379 offline 여정/복구는 모의 runtime/합성 외부 원문으로
actual P2/P3/RPO/RTO/RC가 아니다. actual image350/payload9b8e9c8/pair365는 유지한다.

다음 **P1-O3**: actual 전체 positive CRI/CNI/native 경로의 IO10/Control5/metadata60 지연·과거
Finish/최초 Publish 원인·부하/실패/경쟁/재시작을 검증한다. 원래 적격 독립 source/Owned/current
중앙 복구와 허용된 제한 CNI/caller/service/lease/native/OS 연결이 필요하다. 추가 NET Pod 생성의
기존 자동 검토 거절을 우회하거나 동일 host 승인을 반복 질문하지 않는다. same 실제 LWS CPU/
GPU 독립 allocation/fence·비영 중앙 정산/멀티노드 → 동일 offline P2 공식 여정 → actual P3/
RPO/RTO/고정 RC 전수 순서다. Unknown/새 DB·tenant 우회·선택 기능 없음·첫 배포판 미완료다.
