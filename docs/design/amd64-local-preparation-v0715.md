# v0.715 — 같은 제품의 AMD64 오프라인 설치물 LOCAL 준비

기준 main `5bbf899a6f0ed7ed06832e9ba3b4777f54af124f` / schema062, 제품 payload 소스 `4e970bb43c47bae9fd7e4f7ba4133ba49865a950`다. [실제 빌드·설치·입력 대조 증거](../evidence/amd64-local-preparation-v0715-2026-10-17.json)는 독립 문서 branch에 보존한다. main은 같은 전수10765의 reader 종료 전 변경하지 않는다. 생산/TEST 변경0·신규 pytest0이며 제품690/수용694·후보712 LOCAL/697 철회·첫 배포판 미완료다.

## 순서 변경과 유지한 조건

직전 private 준비 계획은 현재 설치자 전수가 끝나기 전에는 AMD64 빌드도 시작하지 않는 순서였다. source1712를 대조하면 전수 통과 제품 소스와 현재 소스의 차이는 닫힌 설치자 literal 및 해당 TEST 두 파일뿐이며 배포 payload756과 native38은 앞서 검증한 ARM 입력과 같다. 따라서 **미승격 LOCAL 빌드·capsule 준비만 설치자 전수와 병행**했다. 이전 제품 전수21492건을 현재 설치자 전수21502건의 통과로 가져오지 않는다. 후보 승격·실제 배포의 현재 전수 수용 조건은 바꾸지 않았다.

원래 private `step.py`와 `prepared-current.json`은 수정하지 않고 보존했다. 별도 wrapper가 원본 script SHA·원래 제품 전수 종료/대조·변경 두 파일·현재1712파일 SHA를 확인하고 로컬 준비 순서만 분리했다. 빌드 템플릿/overlay·frontend·installer·회계·현재성·권한/CAS·timeout 변경0이다. 개발 호스트16 CPU·가용 메모리/디스크 확인 후 niceness19의 낮은 우선순위로 실행했다. 원래 전수 process에 attach/신호/재시작하지 않았다.

## 실제 LOCAL 결과

같은 SHA 고정 템플릿의 native session9437과 capsule/CPU 설치 session43823은 각각 **실제 exit0**이다. 모듈 캐시만 사용하는 offline `-mod=readonly` 빌드로 AMD64 containerd·shim·frontend3개를 만들고 ELF architecture/header·크기·SHA를 독립 대조했다. upstream1409·native38·payload756이 동일하다. 바이너리의 실제 runtime 기동·host 설치 검증은 아니다.

v6 capsule SHA256은 `5b8a41510fa4342a455c958f1329664941699ec130292e1bf576782a816e7f1a`, 크기는143677440바이트다. LOCAL unpack의 파일45+manifest/총46 regular file SHA·현재 lock export·native pair 일치를 확인했다. AMD64 의존 wheel31의 최소 glibc는 **2.34**, 이전 ARM64의2.27과 다르므로 같다고 가정하지 않는다. 원래 ARM capsule SHA `aa25b137…`는 불변이다. 대상 현재 ABI·기동·회수·복구 수용은 별도다.

공식 `verify_release_install`로 **새 가상환경에 wheel7/의존31을 오프라인 설치**, 제품 모듈7/runtime import39와 CLI27개를 실제 실행했다. 개발 의존 bridge·클러스터/managed DB 접속·DB fixture·GPU·중앙 회계 효과0이다. CPU import/CLI 성공을 runtime serve·실제 사용자 LWS/학습·정산 성공으로 해석하지 않는다. 독립 artifact 감사 session58292도 actual exit0이며 이전 sealed reference265개·보존45·source1712·ARM capsule을 대조했다.

## 현재 전수·미완료·다음 개발과 시험

같은10765는 **전체681파일21502건 수집 후 실행 중**이다. 일부 실행/종료 통과는 전수 최종 수용이 아니며 이 기록은 새 전체 통과를 선언하지 않는다. source/HEAD를 계속 고정하고 실제 coordinator/worker 종료 후 raw collection/JSONL/report/JUnit/source를 대조한다. 실패하면 원문을 보존하고 원인을 보정하며 로컬 artifact 준비를 근거로 배포하지 않는다.

다음 **CI/P1-O3/R2:** 같은 전수 실제 종료·실패/원문/source 대조→같은 build 공식 설치자·현재 환경/권한/영향 및 남은 실제 전달/core-hook 범위 검토→같은 실제 user GPU/독립 allocation·end·fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 usage/원장/Credit·지원 다중노드/진척·ETA/중지/drain이다. 이어 동일 설치P2 API/CLI/worker 공식 여정·제한 자격·복구→P3 장애·backup/restore/RPO·RTO/runbook/RC가 남는다.

Spark source/ELF 반출 거절의 재시도/재포장·새 host hook/원격 전송/실제 설치/RBAC·node 변경/DB35/GPU·정산0이다. 공개 입력의 정적 ABI 일치도 현재 loaded 상태·free receipt·전체 물리 반환/authority는 아니다. SQL001..062/uv.lock/원본11/보존45·과거 서명/native/dump·oldGap/Unknown180은 보존하며 새 회계기·선택 기능·OS/기존 설치 반복·Unknown 소급 해제는 추가하지 않는다.
