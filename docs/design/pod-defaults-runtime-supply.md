# PodSpec 비교 수정의 두 노드 offline 공급·설치본 수용

2026-11-08 · 제품 소스 `a7c501d2` / 중앙·gateway `3e2de0ec` / DB schema068.
첫 배포판과 P1 정상 사용자 GPU·비영 정산은 **미완료**다.
[수정 계약·실제 원인](pod-namespace-default-projection.md) ·
[이번 검증](../evidence/pod-defaults-runtime-supply-2026-11-08.json).

## 완료한 공급과 증거 수준

같은 검증 커밋의 제품 wheel7개·의존 wheel31개·986개 payload를 offline으로 만들었다.
Python 모듈 해시가 native 실행물의 입력 폐쇄에 포함되므로 amd64/arm64 실행물도 같은 payload로 재생성했다.
각 V6 capsule의45자료·해시·모드와 기존 image/uv/의존물을 대조했고 공개 설치물9개를 backup 디스크에 보존했다.
capsule에는 자격·source 키·DB 원문이 없다. 기존 설치물은 덮어쓰지 않았다.

wheel-only 설치본에서 관련9전체파일 **365수집/365실행/365통과**를 확인했다.
실패/오류/skip/중복0·경고2·665.01초이며 새 `/tmp` PostgreSQL fixture는 종료됐다.
실제 import된 모든 제품 모듈은 새 site-packages 안에 있고 원본 package 소스 연결은 없다.
고정2,379 source pin과 설치 payload986을 전후 대조했다. 소스 시험365/신규44와 같은 고유 사례들이며
730개의 서로 다른 시험으로 합산하지 않는다. 이번 추가 시험 사례0, 전체 저장소 수집/실행0이다.

workstation1·Spark의 현재 boot/helper/권한·빈 목적지·원본을 먼저 확인하고 다음 별도 경로에 순차 설치했다.

`/var/lib/gpu-platform/runtime-pilot-8bce3de6c228a28921f92236da29350d`

노드마다986제품 파일·45자료·27진입점과 초기29디렉터리·native seed2개·CNI 복사본6개를 준비했다.
이 키/seed는 새 비활성 경로의 FIRST 준비이며 기존 source 신원·키 회전이나 새로운 실행 권한이 아니다.
별도 helper 읽기로 파일 해시/모드·제품 모듈8개의 실제 위치·빈 native root/FIRST 상태를 검증했다.
같은 새 Python의 CPU 비교는 false 생략을 수용하고 명시적 True/null/0/문자열/배열15개를 각 노드에서 거절했다.
이 CPU 표본2/거절30은 실제 member bind·GPU·allocation/fence·정산 수용이 아니다.

## 보존·영향·검토

기존 승인 hostPID/CAP/AppArmor/RO root/RW platform-parent 조합만 재사용했다.
임시 Pod/NetworkPolicy4개는 원래 UID/RV 조건으로 정리했고 system/trial Pod0·system quota0을 확인했다.
기존967/985/986 payload와 이전 manifest 목록·source119개(63+56)·원래 S1/봉인은 보존됐다.
중앙 READ ONLY35테이블은 공급 전후 동일하다. 실제 설치·노드 boot/helper·중앙/gateway·현재 route3개를 대조했다.
SQL001..068·uv.lock·원본11·동결45·내구92와 보존35DB 비기동을 확인했다.
새 bootstrap/S1·GPU/BPF/CNI 실행·서비스 시작·RBAC/driver/reset·source 회전·예약/정산 변경은0이다.
두 노드 설치는 전체 중앙/노드 동일 후보 P2 설치 수용을 대신하지 않는다.

개인 어댑터의 공개 delivery 영수증 필드 오류는 원격 호출 전에 중단됐다.
최종 읽기 검사도 옛 정책 생성 당시 spec을 참조해 중단됐고, 보존 감사에 고정된 최신 실제 admission 응답3개로
대조 대상을 바로잡았다. 검사 완화·정책 변경·설치 재실행은 없으며 이 중단들은 시험 통과 수에 넣지 않는다.
이번 비공개 감사159참조와 기존473/174참조를 모두 대조했다.

## 바로 다음 필수 티켓

공급·최초 경로 준비·종결 사고를 반복하지 않고 이 설치본을 새 원래 paired 수명에 연결한다.
직전 실제 전체 Ready 한 번42.789초와 첫 bind의 남은 기동 창47.227초를 기록했다.
남은5회가 같은 시간이라면 약213.945초라는 값은 **추정**이지 아직 실행하지 않은 측정 결과가 아니다.
새 정상 실행 전에 준비→bind/activate/start→deadline/drain 전체가 허용 예산에 맞는지 확인·보완한다.
이 공급에서 기동 창·자격·관측 상한을 변경하지 않았으며 과거 시간/해시 수정·권한 캐시·timeout 반환은 금지한다.

P1-O2/O3의 실제 정상 사용자 GPU·독립 raw/headACK·긍정적 종료/차단과 기존 중앙 비영 usage/release·원장·Credit·
예약/claim CAS를 수용한다. 이어 지원 다중노드/학습/LWS/ETA·실패/경쟁/재시작 P1,
같은 설치 offline/TLS/분리DB/migrate→owner bootstrap→check/공식 API·CLI·worker P2,
비영 복원/RPO·RTO/고정RC/전체 회귀/runbook P3로 종료한다. 선택 기능이나 새 회계기는 추가하지 않는다.
