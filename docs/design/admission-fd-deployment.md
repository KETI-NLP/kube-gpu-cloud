# admission FD 보정본의 실제 설치·source6·중앙 정렬

2026-11-02 · 기반 `ac4cf701` · v0.829 후속 / schema066.
[검증](../evidence/admission-fd-deployment-2026-11-02.json) ·
[직전 구현·안전 경계](admission-fd-observation.md).

## 이번에 실제 완료한 범위

같은 개발 전용 W1/TITAN RTX·Spark/GB10와 유효한 기존 자격을 사용했다.
제품 보정2모듈은 직전 커밋이며 이번 제품/script/TEST 추가 변경은 없다.
고정 소스4,800개·기존 감사120참조와 SQL001..066/uv.lock·원본11/동결45를 보존했다.

새 payload933/`2611b96e14fc3ae529e89bd31e0d6f55b447b3a5732cefd94c910a9d6caa74d2`의
7wheel+기존31의존을 offline 빌드했다. 고정161도구·동일 upstream native3종/아키텍처·
각 V6 캡슐45자료/933파일의 원래 입력·모드·해시를 독립 대조했다. 공개9자료는 backup의
`.local/release-admission-fd-2611b96e14fc`에 보존했고 자격/키/DB 데이터는 포함하지 않았다.

두 노드의 현재 boot/helper/권한·새 경로 부재·기존0e14/933·quota0을 먼저 확인했다.
기존 승인과 동일한 hostPID·Unconfined·CAP3·RO host/RW platform-parent·자기 임시 공간으로
각1회 비활성 설치했다. 새 경로는
`/var/lib/gpu-platform/runtime-pilot-2611b96e14fc3ae529e89bd31e0d6f55`다.
각 CLI27/제품933파일·별도 helper의45자료/933파일·기존 manifest39/54개와
원래 source287/288파일을 확인했다. 임시4객체는 원래 UID/RV로 정리했다.

같은 설치에 FIRST layout29/빈 native root·seed2·CNI6·공개도구8을 각각 준비했다.
이 단계는 hostPID 없이 SYS_CHROOT·정확 새 prefix RW로 축소했고 CNI 자격 내용 복사나
CNI/daemon/GPU 실행은 없었다. 별도 helper가 원래 source5/current·세션/retained/ACK0과
준비 결과를 대조했다. FIRST 임시4UID도 정리했다.

원래 source4 ID를 유지하고 기존 v2 material CLI의 **CAS5→6·정확 replay·FIRST16CLI**를
수행했다. 이전 revision5 자격401×4·현재6 등록본문/epoch·새82파일을 독립 대조했다.
gp_api/verify-full TLS·READ ONLY에서도 전후5/6·활성 명령0을 확인했다. 옛575파일·
키/epoch/Gap을 보존했고 source job4UID를 정리했다. 등록·감사 DB쓰기는 실제 발생했지만
관측 session/raw/ACK·할당/fence 권한·회계는 생성하지 않았다. 단기 운영자 자격은 같은
API job의 메모리/자기 임시 공간에서 제거했고 원문 자격을 출력·커밋하지 않았다.

## 중앙도 같은 payload로 실제 전환

기존 공식 offline Containerfile로 로컬 이미지
`gpu-platform-pilot-runtime:local-v0829-operating-2611b96e14fc`를 만들었다.
config ID는 `sha256:070f62ea06c264c753c1b263d89c7186a7cb1bae2658e38df3f38bca1e5f4af4`다.
이는 registry manifest digest가 아니다. 이전130태그/base14층·CLI27/복구help3·모듈54/
933payload·pip check와 gzip roundtrip을 검증했다.

이미 승인된 TLS `10.1.92.1:18766`→W1/32의 새 공개 이미지 반입에서 원래 Pod 성공·
내구 ACK 뒤 원래 TLS 서버 exit0·새 ref/content를 확인했다. no-hostPath/GPU요청0의
CPU smoke는 정확 image/marker·exit0/restart0이며 원래 import/smoke5UID를 정리했다.
CPU smoke와 이미지 반입은 GPU 실행·물리 반환·정산의 증거가 아니다.

원래 설치 이력과 현재 권한·UID/RV를 재확인해 기존 Secret1/Deployment4만 CAS 갱신했다.
server dry-run5/실제replace5·Ready3/사용자 worker0·replay 추가replace0을 확인했다.
비release Secret/route·분리 DB 역할·DB/PVC/RBAC·gateway0/가드2는 보존했다.
새 API의 gp_api·verify-full TLS·READ ONLY와 원래 DB UID Ready/PVC2 Bound·이름 지정
GET4의 원래 UID/rules를 별도 검증했다.

공식 GET4·원문92 SHA·Unknown6/보류180/청구0/GPU예약2와 중앙 이후 source6/옛401×4도
독립 대조했다. 정리한 임시 객체는 설치4/FIRST4/source4/import·smoke5의 **총17UID**다.
원래 journal/원문·보존35DB는 건드리지 않았고 reset/driver/reboot·서비스 중지·GPU/BPF
실행이나 Unknown/회계 변경은 없다.

## 이번 시험과 남은 필수 조건

같은 고정 소스의 서로 겹치지 않는18전체파일 **895수집/895실행/895통과·신규0**다.
설치84/FIRST122/source333/중앙356·별도 중앙collect356/실행0/JUnit 동일 ID·실패/오류/
skip/중복/잔여PG0·소스4,800개/중앙6 SHA를 확인했다. 로컬 DB는 새/tmp PostgreSQL만
사용했다. 경고는 각 묶음2회씩 총8회/2종이며 실패가 아니다. 직전 구현1,082/신규39는
이번 실행에 합산하지 않는다. 제품 변경0이므로 Ruff/mypy 이번 재실행0·현재 프로젝트
전체 수집/전수0이다. 감사519참조 SHA는
`c60c3849ebe91c2494f6565d270b136b0a2faaf462396243408adcfc1833bc7c`다.

**이번 완료는 보정본의 실제 비활성 설치/FIRST·source6·중앙 일치다.** 새 원래 owner/lease의
장착 전 FD/VMA 검사·원래 native/전향적 독립 allocation/반환 제어 인계와 실제 실패/경쟁/
재시작 수용은 아직 남았다. 새 보정이 기존 containerd의 불완전 관측을 해결했다고
선보고하지 않는다. 읽지 못한 FD는 계속 거절하고 반환 strict 검사는 유지한다.

다음 P1-O3/R2는 현재2611/source6에서 실제 원래 owner의 검사와 FD 내부 실패 분기를
확인하고 원래 native/독립 반환 경로를 연결하는 것이다. 완료한 설치/FIRST/source CAS/
중앙 정렬을 다시 티켓으로 반복하지 않는다. 같은 개발 GPU의 적격 LWS/NRI/raw/archive/
headACK/current·기존 중앙 usage/release·원장/Credit의 비영 정산·다중노드→동일 설치P2
공식 API/CLI/worker→P3 장애/복구/배포/RC 및 고정 소스 전체 회귀를 이어간다.
과거 Unknown SQL/timeout 해제·별칭/quota 우회·추가 GPU 필수·선택 기능 확대0이며
첫 배포판은 미완료다.
