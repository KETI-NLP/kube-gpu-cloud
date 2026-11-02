# native 태그 보정본의 두 개발 노드 실제 설치

2026-11-02 · 기반 `d2f15c4b` · v0.829 후속 / schema066.
[검증](../evidence/operating-native-capsule-install-2026-11-02.json) ·
[보정 구현·비장착 검사](operating-native-program-tags.md).

## 완료한 실제 설치

같은 개발 전용 workstation1(amd64/TITAN RTX)·spark-6bd6(arm64/GB10)에 준비된 정식 V6 capsule을
기존 `install_runtime_pilot_inputs.py`로 각각 한 번 배타 설치했다. 새 prefix는 양 host의
`/var/lib/gpu-platform/runtime-pilot-45e866c02fae97e62b37179c5f3256af`다.
기존 경로를 덮어쓰거나 과거 부분 설치를 채택하지 않았다. 제품·공개 script·TEST·SQL 변경0이다.

각 설치의 새 격리 Python에서 정식 CLI **27개**·product wheel7/기존 dependency31·제품 파일933개·
원래 sandbox image를 검증했다. 임시 installer를 정리한 뒤 **별도 기존 helper의 RO host root**에서
새 설치 Python으로 원래 prefix pin/manifest SHA,45artifact의 전체 bytes/모드·소유권과 제품933파일을
독립 대조했다. 설치된 tag 함수의 순수 SHA-1/SHA-256 비교도 노드당2개 확인했다. BPF LOAD/장착은 없다.

| 대상 | 독립 검증된 새 manifest SHA256 | 기존 자료 보존 |
| --- | --- | --- |
| workstation1 | `e9698fe755361b65b38cf8e0d0d755189db5177e4bf70e961833c9ce68a46eb9` | 옛 manifest35개·옛 제품933파일·원래 source123파일 |
| Spark | `9db194809911d021d219d9fc85267cb5b14a1708da28abd45b2f63ef5d4bf151` | 옛 manifest50개·옛 제품933파일·원래 source124파일 |

공통 payload는933/`45e866c02fae97e62b37179c5f3256afc19eade1539b2cbae57b670467c21f4d`다.
이전 node933/`ceaac878...`와 중앙 image933/`3ab4e174...`는 그대로 보존했다.
새 prefix는 **비활성 설치물**이며 기존 실행 설정·source의 build binding을 자동 전환하지 않았다.
같은 source/키/epoch·원문·Gap을 보존하며 옛 등록을 새 build의 권위로 재표시하지 않는다.

## 실제 영향·정리·복구 경계

효과 전 현재 사용자·cluster/namespace/node/helper UID·boot·Ready·가드2·gateway0·catalog 권한10 부재,
새 prefix 부재·host Python SHA·공간과 기존 system quota 사용0을 확인했다.
승인된 같은 hostPID/AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root와
정확 platform-parent RW mount 범위의 임시 Pod/NetworkPolicy를 노드별로 순차 생성했다.
GPU 요청0·SA token 비장착·API8443 한정 egress·host network/IPC 비공유다.
공개 installer와 capsule만 자기 emptyDir에 전송했고, 그 `/tmp`만 같은 inode의1777로 준비했다.
host `/tmp`, kubeconfig/비밀/키/원문 목적지는 변경하지 않았다.

서버 dry-run4·실제 CREATE4와 원래 UID/RV 조건부 DELETE4를 수행했다. 매 효과 전후 현재 신원과
원래 객체/설정·불변 intent/결과를 확인했고 재전송/재생성은 없었다. 최종 임시 객체0·system quota 사용0이다.
삭제 부재는 임시 CPU 자원 정리 증거일 뿐 GPU 반환 근거가 아니다.
새 prefix/설치물·원래 이력은 보존하며 자동 삭제/원복·기존 prefix 재설치를 하지 않는다.

GPU 호출·계산/reset·BPF LOAD/장착/pin·새 daemon/unit·driver·상주 서비스·업무 DB 쓰기0이다.
공식 CLI GET4/4·제품 API/scope-worker/DB/PVC·central user-worker replica0·gateway0/가드2·
원래92파일을 재확인했다. ExecutionUnknown revision6/예약 활성·보류180/청구0·각 quota GPU2는 그대로다.
새 native 권한·물리 fence/반환·정산·추가 GPU 실행 수용은 **아니다**.

최종 GET wrapper는 처음 pidfd 미지원 개발 venv에서 import 단계로만 실패했다. 공식 GET/효과 전이다.
기존 고정 pidfd 지원 시험 interpreter로 같은 코드를 실행해 완료했다. 제품 조건을 완화하거나
그 실패를 실제 CLI 성공 수에 더하지 않았다. 설치 두 건은 첫 원래 시도로 완료했다.

## 관련 시험·증거·다음 필수 티켓

고정4758파일 SHA·겹치지 않는 관련3전체파일 **84수집/84실행/84통과·신규0**다.
공식 V6 입력·배타/부분 설치와 content prefix·닫힌 compiler 태그 검사를 포함한다.
실패/오류/skip/중복/잔여 임시PG0·별도 collect-only84/실행0·Ruff check/format4·mypy1(import 추적 제외) 통과다.
외부 양성 fixture는 TEST이며 실제 설치/CLI54개와 합산하지 않는다. 직전516을 이번84에 더하지 않았다.
현재 프로젝트 전체 수집/전수0·첫 배포판 미완료다.

비공개 audit86참조(SHA `22537ec370f5f135051a8ad587d48cb45957a22a2eb191e5961fdc23fa53fba0`)와
직전93참조·SQL001..066·uv.lock·원본11·동결45·보존35DB·`pilot_gateway_cpu.py`를 대조했다.
보존35DB는 기동/migrate하지 않았다. 새/tmp 시험만 사용했고 자격/키/원문을 공개 기록에 넣지 않았다.

**다음 P1-O3/R2:** 완료한 두 노드 설치를 반복하지 않는다. 새 설치의 공식 FIRST layout/native root·
원래 native signing 입력/CNI·도구 준비와 현재 boot/인프라 소유권을 연결하고, 새 build용 source binding은
기존 사전 CAS 경로로만 검증한다. 원래 native prospective 제어 인계/실패·경쟁·재시작 후 정상 적격
수용 세대의 실제 GPU/LWS/NRI/raw/archive/headACK/current·유실/재전송/재시작·독립 allocation/반환 심사·
기존 비영 원자 usage/release/원장/Credit/claim·다중노드를 검증한다. 중앙 image도 새 payload에 맞춘다.
이어 **동일 설치** P2 공식 API/CLI/worker 여정→P3 장애/upgrade/backup·restore/RPO·RTO/runbook/고정RC전수다.
추가 GPU/H200·더 높은 kubeconfig를 필수로 요구하거나 옛 Unknown을 임의 환불/별칭으로 우회하지 않는다.
