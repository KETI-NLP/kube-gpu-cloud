# 보정본의 같은 두 개발 노드 비활성 설치 수용

2026-11-02 · 기반/구현 `789d6632` · v0.829 후속 / schema066.
[구현·577 회귀](operating-early-infrastructure.md) ·
[이번 실제 증거](../evidence/operating-early-infrastructure-install-2026-11-02.json).

## 수행과 실제 영향

현재 환경을 읽기 대조한 뒤 기존 승인 범위로 W1(amd64)/Spark(arm64)에 정식 V6를
각1회 설치했다. 신원/boot/helper·현재 제품/중지 소비자/가드·새 경로 부재·기존933파일·
남은 공간·격리 namespace quota를 전후 확인했다. 추가 GPU나 다른 클러스터를 요구하지 않았다.
기존 hostPID·승인 CAP3개·Unconfined·RO host root/RW platform-parent 조합을 재사용했다.

새 경로는 `/var/lib/gpu-platform/runtime-pilot-d51aa019bdbf60afd76896c66513c459`다.
공개 capsule2개·기존 installer를 전송/해시 대조하고 배타 설치·각 CLI27/933파일을 검증했다.
GPU 장치 호출·BPF·daemon/서비스 시작·driver/reset/reboot·source CAS·중앙 image/업무DB 변경은0이다.
기존 실행 설정은5dc8/source revision3이며 새 경로 설치가 실행 전환은 아니다.

각 installer Pod/NetworkPolicy 총4개를 원래 UID/RV 조건으로 정리·system quota 사용0을
확인했다. 새 설치물과 이전 prefix/이력은 보존한다. 임시 emptyDir 전송물은 Pod 정리와 함께
사라졌으며 같은 공개 원본은 backup에 보존되어 있다. DB/PVC·Unknown/Credit은 변경하지 않았다.

## 독립 대조와 오류 구분

installer 정리 후 기존 별도 RO helper가 각45artifact/933파일의 내용·모드·소유권·
manifest/prefix inode를 대조했다. 이전 manifest W1 37/Spark52개와 이전933파일도 유지했다.
기존 source 파일은 W1 205/Spark206개, 총411개를 원래 parent pin/전체 SHA로 대조했다.

초기 읽기 전용 대조1건은 private 검사에서 모든 source parent가 platform-parent의
바로 아래라는 오래된 가정 때문에 거절되었다. 이미 이전 공식 build에서 source 디렉터리는
검증된 기존 prefix 안에도 중첩되어 있었다. 초기 실패/전달 코드/오류는 그대로 보존했다.
원래 manifest로 검증한 prefix의 정확한 하위 parent·inode·전체 파일 해시를 대조하도록
private readback만 수정했다. 설치 재시도·제품 코드/검사 조건 완화·사후 성공 소급은 없다.

공식 CLI GET4·현재 source4 revision3·옛 자격401×4·원문92파일을 확인했다.
Unknown은 ExecutionUnknown revision6/예약 활성·보류180/청구0·quota GPU2를 유지한다.
제품 API/DB/PVC·gateway replica0·가드2·기존 지정 조회 권한도 유지한다.
설치/원문 보존 조회를 물리 fence·반환·비영 정산 증거로 쓰지 않는다.

## 시험과 다음 필수 작업

현재 소스의 installer 관련3전체파일 **84수집/84실행/84통과·신규0**,
실패/오류/skip/잔여 `/tmp` PG0·source4787 전후 일치를 확인했다.
직전 구현577통과/신규23은 같은 구현 pin을 재확인했으며 이번84에 합산하지 않는다.
이번 제품/script/TEST 변경0·Ruff/mypy 재실행0·프로젝트 전체 수집/전수0다.
audit80은 직전156참조 audit의 SHA와 실제 설치/정리/독립 대조/공식 조회 증거를 연결한다.
SQL001..066·uv.lock·원본11/동결45·보존35DB 유지·첫 배포판 미완료다.

다음 P1-O3/R2는 **같은 새 설치**의 FIRST/native root·키/CNI/도구 준비,
원래 source ID build CAS·중앙 동일 payload다. 이후 원래 native/전향적 물리 제어 인계와
실제 실패/경쟁/재시작→현재 적격 범위/정상 quota·예산의 같은 개발 GPU 실제 LWS/NRI/
raw/archive/headACK·독립 allocation/반환 심사·기존 중앙 비영 정산·다중노드,
동일P2 공식 사용자 여정→P3 배포/장애/복구/고정RC 전수를 수용한다.
완료 설치 반복·Unknown 임의 해제·새 DB/quota/별칭 우회·반복 승인·선택 기능 확대는 하지 않는다.
