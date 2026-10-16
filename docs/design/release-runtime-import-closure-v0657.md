# v0.657 — offline 설치의 실행·관측·복구 import closure

기준 `2043b35` / schema062. 최종 검증은 동일 증분의 최신 status와 증거에 기록한다.
P1 fresh 공급/P2 offline 설치의 필수 패키징 검증이며, 실제 GPU/정산/첫 배포판 수용이 아니다.

이전 source/wheel/설치 payload 전체 hash 검증은 파일이 존재하고 같은 bytes인지를 검증했다.
하지만 seven package top-level import·CLI help만으로 선택 실행되는 runtime provider의 의존성을
전부 import한 것은 아니었다. 실제 구 image616의 누락된 evidence module 실패와 구분하며,
현재 개발 source가 실제 설치물에 자동 존재한다고 주장하지 않는다.

기존 공식 `release_install_probe.PROBE`가 닫힌 핵심 module15개를 실제 import한다.
원래 fresh site-packages의 정확한 module 경로·bounded source SHA를 반환한다. 임의 plugin/
__main__ 재귀 탐색·host/GPU/native/DB port 호출은 없다. 기존 source/wheel/payload·Python/
architecture/dependency·CLI27 검증은 유지한다. probe의 내부 runtime_imports receipt는 필수이며
누락/추가·path/hash/shape 오류를 거절한다. 이는 공용 서버 API/DB schema 변경이 아니다.

fresh venv·고정 config-ID image 검증 모두, 그 import SHA를 같은 staged/product wheel의
정확한 단일 regular ZIP member와 대조한다. 외부 module·같은 이름의 다른 bytes·중복/누락/
symlink/초과 크기 member는 거절한다. 일반 package의 import 성공이나 해시 하나를 실행권한/
capture 준비·물리 반환·정산으로 승격하지 않는다. CLI/dependency bridge와 완전 offline 모드는
기존처럼 별도로 보고하며 새로운 회계기/source/key/상태 권위는 없다.

최종 고정 source의 관련 시험·offline wheel/image/CPU smoke·미완료 조건은 연결된 증거와
최신 status에 기록한다. 클러스터 import/rollout과 ARM/GPU 실제 수용은 별도다.

다음 P1-O3/R2의 적격 대상 allocation 전체 반환 출처·기존 ALL 호환 경계와 공식 같은 user
capture/S1/GPU/raw/archive/headACK/current→기존 중앙 비영 정산은 미완료다.
다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 장애/복구/
runbook/RC·고정 source 전체 회귀가 뒤따른다. oldGap/Unknown180을 소급 해제하지 않는다.
