# v0.416 — 이전 runtime 보존과 최신 전용 offline 설치

기준 `54f54ba4ea3fa6d20ccbb7cfdf9db7d18880ccd0`, schema062.
[검증](../evidence/runtime-pilot-fresh-install-v0416-2026-10-07.json).

## 계약과 구현

workstation의 기존 v360 `runtime-pilot`에는 이전 wheel/native 원문이 남아 있다.
기존 설치를 최신 원문으로 덮어쓰거나 부분 출력/Unknown을 채택하지 않는다.
v1 capsule의 wire와 고정 경로는 보존하고 v2만 별도 고정
`/var/lib/gpu-platform/runtime-pilot-v0416`을 허용한다. 첫 실제 실패 원문과 v2 binding도 보존하고,
v3만 별도 고정 `runtime-pilot-v0416-ready`를 허용한다. 요청자가 host 경로를 고르지 않는다.

기존 preparer와 stdlib installer를 확장했다. v2/v3 manifest의 contract/prefix와
root/state/GRPC/TTRPC/CNI/guarded shim/native/Python 경로를 같은 계약으로 검사한다.
TTRPC와 GRPC owner는 실제 정수 root0이고 bool은 거절한다. imports/TCP/debug/metrics
접근 및 ordinary runc fallback은 허용하지 않는다. builder/installer의 정책을 한 함수로 공유한다.
설치 CLI는 완전히 검증한 capsule에서 목적지를 정하며 다른 출력 인자를 받지 않는다.
명시적인 로컬 byte staging helper는 runtime 기동이나 host/native 권위가 아니다.

설치 CLI는 host Python의 nofollow regular/owner/mode/link-count/SHA를 **출력 생성 전에**
검사한다. 실제 `python3`는 symlink이고 승인한 regular `python3.12`와 구분한다.
host architecture/Python3.12도 tar의 목적지 소비 전에 검사한다. staging 뒤 install_python의
같은 입력 재검사·최종 SHA 재검사는 유지한다. 잘못된 입력은 기존 출력 소비/재진입 권한이 아니다.

전체 tar hash/regular layout/모든 entry SHA/mode/owner와 설정을 출력 소비 전에 검사한다.
기존 nofollow·O_EXCL·fsync·private0700·부분 출력 보존과 재진입 거절은 유지한다.
install_python은 원래 host Python SHA/architecture와 같은 manifest/prefix를 다시 검사하고,
기존 offline dependency/product 설치·wheel-only payload·entrypoint/image probe를 재사용한다.
새 key/journal/schema/source/native/fence/회계기는 만들지 않는다.

기존 build 전용 `packaging` import는 preparer 실행 내부로 옮겼다. 도움말은 제품 설치본에서
개발 site 없이 실행할 수 있다. 입력 경로를 locals 전체에서 추출하지 않고 명시적으로 열거한다.
이는 기존 설치·현재성을 우회하는 단순화가 아니라 실제 설치를 막은 경로/의존성 결함의 분리다.

## 시험과 실제 영향의 경계

TEST opaque ELF/wheel/image의 파일/정책/경쟁/실패는 actual source/S1/GPU 권위가 아니다.
두 architecture의 원래 offline ELF 쌍 컴파일은 actual ARM 실행 수용과 구분한다.
실제 설치에는 원래 AMD64 pause archive, 현재 소스와 대조한 전체7wheel/31dependency,
동일 overlay의 실제 containerd/shim 쌍과 독립 installer/host Python/capsule SHA를 쓴다.
config dump는 daemon serve가 아니다. 이전 build 뒤 installer 보완과는 native 입력이 같음을 별도로 대조한다.

같은 승인 cluster/system namespace/workstation UID·boot·Rancher subject·helper/권한/부모를
현재 재검사한다. 임시 Pod는 Never cached image350, root, hostPID, Unconfined,
ALL drop+SYS_CHROOT/SYS_PTRACE/SYS_ADMIN, RuntimeDefault, RO root/host, RW platform-parent다.
privileged/hostNetwork/SA token/GPU 요청은 없다. private staging은 bounded emptyDir다.
기존 설치와 mount/Unknown/외부 GPU FD·보존35DB는 변경하지 않는다.

설치·임시 Pod UID 조건부 정리 뒤 읽기 검증과 daemon/source/GPU 기동은 별개다.
첫 팀 배포판은 실제 P1 GPU 집행/전체 반환/적격 기존 중앙 비영 정산·지원 멀티노드,
같은 actual P2 공식 사용자 여정, P3 장애/복구/RPO/RTO·고정 RC·최종 전체 회귀가 남는다.
동일 승인 조합을 다시 묻거나 선택 기능을 추가하지 않는다.

## 실제 결과와 최종 검증

첫 actual Pod UID `dab19d3c-d52c-4337-b1bd-f4dafbc1a13d`의 install은 symlink input 때문에 exit1이었다.
v2 prefix inode1868686/44파일·원래 intent/exit/manifest를 남겼다. read-only로 같은 원래 validator의 거절을 확인했다.
Python/cache/tmp 부재는 표본이며 전체 효과 없음·GPU 반환·재시도 허가로 승격하지 않았다.

선검사 보완 뒤 새 Pod UID `a7fb2103-eb94-405d-a373-7dab9f980fd9`에서 v3 capsule
SHA4538a3…a942를 별도 ready 출력에 설치했다. install exit0·27entrypoint/625payload/image 검증이 통과했다.
prefix inode1868738·Python inode1868789·manifest8f8039…a380을 installer 정리 뒤 original helper에서 동일하게 대조했다.
실패 v2/44원문·이전 v1/44원문/원래 mount4635/부분1868683을 함께 보존했다.
임시 Pod2개만 UID precondition으로 삭제했다. host prefix2·emptyDir placeholder2와 ready Python/cache/tmp는 보존한다.
정확한 전체 storage 사용 byte는 미측정이다. ordinary runtime/CNI/unit/RBAC/Secret/DB/GPU 변경0이며 daemon serve도 하지 않았다.

최종 source1,286·관련11파일은 source382/382(106.159초)·fresh installed382/382(108.182초)다.
신규33 양쪽 통과·동일 사례·원래 Popen/exit/JUnit·실패/오류/skip0·source 전후 불변·source/offline/wheel 비중복을 확인했다.
새 /tmp PG 공식 offline API/CLI/worker 재시작6/dump restore와7wheel/31dependency/27entrypoint/625payload를 수용했다.
주 interpreter 제품 module366는 새 prefix이며 TEST peer repo imports는 남는다. all-child wheel-only는 주장하지 않는다.
전체437파일11,057은 수집만이고 최종 전체 실행/통과는0이다. Ruff/format1,117·mypy549·보호63/11/45/native62/history·이전 private96 SHA 대조가 통과했다.

첫 source364 통과와 installed362/364 도움말2실패, 보완 source323/368(실패7/오류38)의
locals 경로 열거 회귀, 중간368/368과 예비72/76/90은 별도 원문이다. 최종382에 합산하지 않는다.
중간 v2 실패를 현재 코드의 설치 성공으로 바꾸지 않는다. v414/v412·v409/v400/v397/v396 부채도 보존한다.

다음은 이번 actual latest 설치를 공식 source 등록/admission/S1·same 중앙 LWS member·원래 signed first/restore,
canonical CNI/native OS/private pin builder의 startup/stop/recovery에 연결하는 P1-O3이다.
ARM에는 uv/dependency/image 포함 architecture-complete offline 설치가 남는다. 같은 AMD 자료/fixture를 ARM/actual 권위로 쓰지 않는다.
actual GPU 집행/전체 반환/적격 기존 중앙 비영 정산·멀티노드 → 같은 actual P2 → P3/RC·최종 전체 회귀 전 첫 배포판은 미완료다.
