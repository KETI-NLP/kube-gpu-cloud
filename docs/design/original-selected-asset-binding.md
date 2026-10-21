# P1-O3/R2-A — 원래 기동 입력의 명시 키·이미지 선택 결속

2026-10-22 / 기준 `25804e6` / 개발 v0.829 후속 / schema062.
[현재 상태](status.md) · [검증](../evidence/original-selected-asset-binding-2026-10-22.json).

## 원인과 최소 변경

현재 Spark의 원래 runtime/ELF/kubelet/route 입력을 공식 readonly collector로 읽었다. 과거 operator
template의 키와 이미지는 runtime과 다른 prefix에 있었고 실제 파일도 존재했다. 그러므로 다른 prefix를
누락이나 불법으로 단정하지 않았다. 문제는 공식 frame이 `source_inputs`의 명시된 `keys/pause/user_archive`
선택을 사용하지 않고 template의 runtime prefix 문자열만 치환한다는 점이었다. 실제 원래 치환식을
LOCAL TEST에서 실행해 선택한 키와 이미지를 무시하는 **2수집/2실패**를 재현했다.

생산 script1에 순수 `bind_original_assets(execution, selected)`를 추가했다. detached JSON에서 원래
독립 입력이 선택한 native key2개·pause archive/reference/user policy·사용자 archive 목적지만 연결한다.
절대 경로·서로 다른 key 경로·기존 digest reference/숫자 user 정책을 검사하고 잘못되거나 빠진 선택은
옛 template 경로로 fallback하지 않는다. 외부 공유 image prefix나 같은 archive 사용은 금지하지 않고,
새 prefix로 복사하라는 조건을 만들지 않는다. 키 bytes/hash·이미지 내용·현재성 권위는 이 함수가 만들지 않는다.

공식 `_main`에서는 원래 독립 source 조립 전에 호출1개만 추가했다. 이후 전체 compiler·현재 권한/
custody·v2/v3 preflight·기존 journal·native/S1/driver/FD-VMA·중앙 회계 경로는 그대로다. AST로 그 호출을
제외한 기존 `_main`과 다른 모든 helper가 같음을 대조했다. 새 상태 권위·회계·profile·회전/복구 채택은 없다.

## 실제 입력과 보정 코드 대조

같은 승인 Spark의 node/helper UID·boot·현재 사용자/권한·host23을 먼저 확인했다. 원래 runc/NVML/
CUDA/systemd ELF와 실제 GPU mapping, Kubernetes Pod/DaemonSet binding 및 typed PID1 조회를 사용해
명시 infrastructure 역할3개(device-plugin/DCGM/persistenced)를 대조했다. 다른 GPU FD 소유자를
자동 허용하지 않았다. readonly cgroup namespace 전환은 해당 프로세스 안에서 원복했고 owner 수명이나
물리 권위로 보존하지 않았다. 새 observer/권한/서비스·GPU 계산은 없다.

원래 kubelet PID/birth/pidfd와 현재 configz·MemoryQoS metric0·hugepage/swap·CPU thermal/DNS/
SELinux 사실을 읽어 기존 resource/security 순수 작성기로 검증했다. 첫 임시 harness는 중첩 문자열의
정규식 newline 오류로 remote exec1이었다. stdout/stderr 내용은 저장하지 않고 길이/exit와 원래 script를
보존했다. local compile로 SyntaxError line16/실행 전 실패를 확인했고, 교정본을 별도 기록 경로에서
수행했다. 원래 실패를 성공으로 바꾸거나 원래 actor/FD를 재채택하지 않았다.

고정 최종 frame을 기존 helper 메모리에서만 실행해 새 binder를 실제 선택에 적용했다. 원래 native
journal key2개의 동일 inode/owner/mode/32bytes/hash를 전후 대조했다. 기존 외부 사용자 archive
**47,185,920bytes**의 원래 pin/SHA와 기존 full image verifier의 manifest/tree/config를 대조했다.
현재 prefix pause도 manifest/tree/config를 검증하고 실제 image user를 선택했다. 함수 결과가 이
명시 key/archive/reference/user와 같고 원래 execution 입력을 바꾸지 않음을 확인했다.

host 쓰기/파일 복사·key/source 재생성·새 Pod/정책/RBAC·노드 설정·제품 rollout0이다. payload770/
설치 모듈·image829는 그대로다. host23 및 제품 core4+OIDC1의 UID/spec/Ready5도 직전 기록과 같았다.
이 차례에 사용자 Unknown API를 다시 조회하지 않았으며 직전 `2026-10-21T20:16:07.361589Z` 관측을
현재 신규 조회로 표시하지 않는다. manual SQL/migrate/DB35·Unknown/Credit/slot 쓰기0이다.

이 실제 결과는 입력/이미지 검증과 순수 경로 결속이다. **전체 원래 native frame의 기동·서명 Begin/Ready·
source-S1/Raw/archive/headACK·GPU/반환/정산 수용은 아니다.** 오래된 template 정책을 실제 member나
과거 누락 이력의 증거로 사용하지 않는다. 원래 live frame에서 전체 입력/현재 권한/원래 파일을 다시 검사해야 한다.

## 시험·실패 보존·감사

최종 고정 source2106에서 **관련7파일242 수집·실행·통과(신규21/기존221), 726 phase·31.88초·
실패/오류/skip0·경고2·원래 pytest/driver exit0**다. literal ID/모든 phase/JUnit·원래 PID 종료·전후
소스 불변을 확인했다. 명시 선택/잘못된 입력·no-IO·다른 권위 불변·16경쟁/반복·별도 새 프로세스/
기존 전체 compiler 거절·native startup/키/CNI 부분 쓰기·새 프로세스 비채택을 포함한다.

첫 후보241은240통과/TEST1실패였다. canonical JSON의 tuple→list를 직접 Python equality로 비교한
시험 오류를 canonical 비교로 정정하고 새 프로세스 검증을 추가했다. 생산 코드는 그 후보와 최종이
같다. baseline2·후보240·직전60 등은 최종242에 합산하지 않는다. 전체 프로젝트 수집/실행0이다.

정적4 exit0·새 /tmp fixture/PG pidfile0·SQL001..062/uv.lock/원본11/동결45·다른2104 기존 source·
직전 CNI 봉인58+81+30을 보존했다. manifest SHA
`39c881efb8016a32f66aeb3292b76501216687b29612f37850f8dcff086c6c00`, 감사129+36+33 SHA
`e5570273b7b42394540c23d8745a40d8f32cba0c0e9b29b51fd06c9442cb3809`다.

## 다음 개발·시험

검증한 현재 operator/runtime/kubelet/source/키/layout/CNI/이미지를 하나의 원래 live FIRST frame에
결속해 서명 Begin/Ready→실제 member Create cut/Start current→같은 recorder의 실제 source-S1/
내구 Raw/archive/headACK·응답 유실/재전송/재시작을 수용한다. 새 source/tenant/project로 기존
Unknown을 우회하거나 종료한 준비 프로세스를 재채택하지 않는다. 실제 원래 수명은 현재 다시 소유해야 한다.

적격 Unknown 복구 또는 구체 물리 위험 분리·독립 driver/end/fence/전체 FD-VMA, 같은 사용자
GPU/LWS 비영 중앙 정산·지원 다중노드/진척·ETA/중지/drain→동일 설치P2 사용자/복구→고정P3/RC·
RPO/RTO·최종 안정 소스 전수가 남는다. 완료 source/키/layout/CNI 공급·OS/ALL·같은 승인 질의를
반복하지 않으며 **첫 배포판 미완료**다.
