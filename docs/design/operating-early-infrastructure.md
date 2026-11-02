# 인프라 실패를 lease 전에 검사하고 자기 정리 오류를 분리

2026-11-02 · 기반 `a87afbab` · v0.829 후속 / schema066.
[검증](../evidence/operating-early-infrastructure-2026-11-02.json) ·
[직전 기존 코드 실제 owner 연결](operating-infrastructure-control.md).

## 구현

기존 `OriginalGPUHostExecution._prepare`는 sandbox lease·이미지/CNI·sandbox service와
GPU plan lease를 만든 다음 실제 owner의 `OriginalGPUInfrastructure`를 구성했다.
원래 인프라의 읽기/신원 실패를 그보다 먼저 발견하도록 같은 구성·원래 객체 보유와
전체 current 검사를 맨 앞으로 옮겼다. 이전 예약 전 읽기 전용 준비 객체를 native owner로
채택하지 않는다. 후속 policy/native/current는 같은 인프라 객체를 계속 재검사한다.
기존 legacy에서 인프라를 조용히 버리는 downgrade도 lease 준비 전에 거절한다.

`OriginalGPUInfrastructure.close`는 읽기 전용 핸들 하나의 close 실패 때문에 나머지를
남기지 않는다. 닫힌 상태를 먼저 고정·자기6개 핸들을 각1회 정리 시도하고 첫 오류를 전달한다.
재시도·새 핸들 채택·owner slot/claim 해제·서비스 중지·GPU 반환은 없다.
부분 구성 중 정리 오류가 발생해도 생성자는 원래 공개 domain 거절을 유지한다.

실행 close는 기존 observation/service/RPC drain 순서를 유지한다. 그 뒤 인프라 핸들
close만 실패한 경우 남은 release-source/driver/allocation-source metadata 정리를 진행한
다음 오류를 전달한다. active worker drain 실패를 무시하거나 backing resources를 강제로
닫는 경로를 만들지 않았다. cleanup에 새 생성 권한 gate를 붙이지 않았다.
제품 변경은 agent2모듈이며 중앙 usage/release·원장·Credit·CAS·멱등/불변 이력·SQL 변경0이다.

## 최종 시험과 발견한 fixture 조건

관련11전체파일 **577수집/577실행/577통과·신규23**·별도 수집577/실행0·경고2,
실패/오류/skip/중복/잔여 임시PG0·source14 SHA/같은 literal test ID를 확인했다.
Ruff check/format5파일·mypy2모듈(import 추적 제외) 통과다. 새 `/tmp` fixture만 사용했다.
프로세스·PID1·BPF·GPU 양성의 TEST projection은 실제 물리 권위가 아니다.

검사 실패 시 lease/CNI/서비스/RPC가 시작되지 않음, 32 동시 prepare의 단일 객체,
동일 worker 재시작의 객체 유지/원래 RPC 미재전송, 준비 후 인프라 손실의 다음 RPC 거절,
legacy downgrade 거절을 확인했다. 자기6개 close 위치×OSError/중단 예외,
부분 생성/close 동시 실패, drain 이후 source/driver 정리와 원래 오류 전달을 검증했다.

초기124통과/9오류는 TEST fixture의 tuple/JSON 비교와 sandbox의 root ELF UID remap 문제였다.
JSON 정규화를 맞추고 정상 호스트 소유권 뷰에서 중간133통과를 확인했다.
넓힌 회귀의415통과/73준비오류와572통과/5실패는 이미지 fixture의 디렉터리 모드 문제였다.
증거 디렉터리를 보호하는 umask077 아래 `mkdir(mode=0755)`는 실제0700이 된다.
같은 archive·같은 파일의 bin 모드만 명시0755로 바꾸면 기존 제품 검사 그대로 통과했다.
fixture3지점에 의도한0755를 명시하고022/077 회귀2개를 추가했다.
제품 `ImageRootfs`의 내용/모드/소유권 검사는 바꾸지 않았다.
첫 진단의 Go cache 환경 누락도 별도 보존했다. 중간 결과·직전629를 최종에 합산하지 않는다.

## 공급물과 실제 배포의 구분

| 범위 | 이번 증거 | 아직 하지 않은 일 |
| --- | --- | --- |
| 새 구현·로컬 | source14 고정·577통과/새23 | 실제 GPU/권위·비영 정산 |
| 새 offline 공급물 | 933/d51aa·각45artifact·공개9자료 보존 | node/중앙 배포·source build CAS |
| 실제 기존 pilot | 933/5dc8/source3 보존 조회 | 새 보정 코드의 actual 수용 |

고정161도구로 제품7wheel+기존31의존을 offline 빌드했다. 이전933파일에서 바뀐 payload는
agent2모듈뿐이며 추가/삭제0이다. 같은 전체 payload에 양 아키텍처 native3개씩을 공식 빌더로
결합했다. 기존 고정1409 upstream/캐시는 유지한다. 기존 공식 V6 capsule의 각45artifact와
933 Python bytes·원래 이미지/모드/의존성을 독립 검증했다. 공개9자료를 backup의 새
`release-early-infrastructure-d51aa019bdbf`에 보존했다. 자격·키·DB 데이터는 포함하지 않는다.

audit156/직전 audit189 SHA 연결·공식 CLI GET4/source4 revision3/옛 자격401×4·92파일
SHA를 확인했다. 실제 중앙/노드는933/5dc8이고 source CAS·새 설치/중앙 image 배포는0이다.
Unknown6/예약 활성·보류180/청구0·각 quota GPU2·제품 API/DB/PVC·중지0/가드2/GET4·
SQL001..066/uv.lock·원본11/동결45·보존35DB를 유지한다. 이번 host/GPU/서비스/업무DB 변경0,
현재 프로젝트 전체 수집/전수0·첫 배포판 미완료다.

## 다음 필수 실제 수용

P1-O3/R2는 **이 보정본**의 같은 승인 범위 실제 V6 설치/독립 readback·원래 source ID의
build CAS·중앙 동일 payload 수용을 이어간다. 변경 없는 이전5dc8의 metadata 수명을 반복하거나
이번 새 코드의 actual 증거로 소급하지 않는다. 이어 원래 native/전향적 물리 제어 인계와 실제
실패·경쟁·재시작, 현재 적격 사용자 범위/권한/정상 quota·예산에서 같은 개발 GPU의 실제
LWS/NRI/raw/archive/headACK·독립 allocation/반환 심사·기존 중앙 비영 정산·다중노드를 수용한다.
동일 설치의 P2 공식 API/CLI/worker 여정과 P3 배포/장애/복구/RC 전수가 남았다.
Unknown 강제 해제·timeout/SQL·새 DB/quota/물리 별칭 우회·추가 GPU 필수 요구·reset·
반복 승인·선택 기능 확대 없이 전체 목표를 유지한다.
