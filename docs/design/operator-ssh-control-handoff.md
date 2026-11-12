# 운영자 터미널의 원래 SSH 연결 확인 인계

2026-11-12 · 기반 `d2ef4838` · [검증](../evidence/operator-ssh-control-handoff-2026-11-12.json).
[기존 sudo 연결 계약](operator-terminal-sudo.md)을 공식 CLI로 연결했다. 아직 실제 sudo/root wrapper 수용이나 kubelet 재시작 수용은 아니다.

## 이번에 실행하는 것

공식 명령은 `python -m scripts.check_original_ssh_control`이다.
기존 `OriginalSSHInstallerTransport`·nonce challenge·터미널 password reader·root/boot/host/prefix/manifest READY를 그대로 사용한다.
새 SSH 구현·native 실행기·회계기·상주 서비스는 없다. root SSH/NOPASSWD·새 키/계정·더 높은 kubeconfig도 요구하지 않는다.

1. 명시 plan SHA·owner-private 파일/parent·기존 identity/host key·SSH/kubectl 실행 파일 SHA를 검사한다.
2. 기존 kubeconfig로 현재 self identity와 지정 Node/namespace/kube-system의 UID·boot·삭제 여부만 조회한다.
   이는 실행 권한이 아니라 부정 신원/철회의 거절 guard다. native·GPU·반환 권한은 발급하지 않는다.
3. 비공개 내구 출력 디렉터리의 단회 intent 뒤 같은 원래 SSH child를 한 번만 기동한다.
4. 실제 sudo challenge가 있을 때 해당 노드의 비밀번호를 운영자 TTY에만 한 번 입력한다.
   READY를 확인하더라도 **native bootstrap packet은 만들거나 보내지 않는다**.
5. 같은 child의 자기 stdin을 닫아 EOF를 전달하고 원래 SSH 종료를 관측한다. 다른 프로세스를 signal/kill/restart하지 않는다.

wrapper가 후속 단계에 도달하면 기존 prefix/state 아래 새 attempt별 응답 원문/intent와 빈 `/run/gp-original-ssh-stage-*`를 만든다.
READY만으로 이 파일의 실제 생성/내구 보존이나 원래 child 기동을 검증한 것으로 표시하지 않는다.
기존 wrapper/launcher의 예상 EOF 경로에서 SSH/wrapper exit1이지만, 이 CLI의 확인 성공은 exit0과
`AuthenticatedNoBootstrap`이다. 이 구분을 뒤집어 정상 native/GPU 성공 또는 실패로 해석하지 않는다.
원격 원래 child의 terminal 파일은 이번 CLI가 다시 읽지 않는다. **SSH 종료값은 그 terminal 영수증이 아니다.**
원문·stage는 보존하며 자동 삭제하지 않는다. 기존 응답 보존의 한도/실패 경계도 그대로다.

## 계획과 공식 사용법

owner-private0700 디렉터리 안의0600 JSON에 다음을 넣는다.

- 최상위 `profile`, `kubectl`, `kubectl_sha256`, `kubeconfig`, `nodes`만 허용한다.
- profile은 `gpu-platform-original-ssh-no-bootstrap-check/v1`이다.
- nodes는 1~2개의 `name`, `plan`, `expected` 객체다. name과 attempt는 중복할 수 없다.
- plan은 기존 SSH transport의 고정12필드이며 nonroot 기존 계정과 `sudo=true`만 허용한다.
  기존 설치의 공개 layout report에서 prefix와 해당 아키텍처 manifest SHA를 가져온다. 키 내용/비밀번호는 넣지 않는다.
- expected는 기존 startup의 cluster/node/boot/namespace UID·executor subject·attempt7필드다.
  `kube-system`은 cluster UID 조회에만 쓰며 사용자 namespace 자리에 넣지 않는다.

먼저 로컬 계획/현재 metadata만 확인한다. 이 명령은 SSH·sudo·원격 파일을 만들지 않는다.

```sh
python -m scripts.check_original_ssh_control --plan /absolute/private/plan.json --plan-sha256 PLAN_SHA256 --validate-only
```

실제 운영자 TTY에서 새 내구 출력 이름을 골라 실행한다. 비밀번호를 stdin pipe·argv·env·채팅·파일로 전달하지 않는다.

```sh
python -m scripts.check_original_ssh_control --plan /absolute/private/plan.json --plan-sha256 PLAN_SHA256 --directory /absolute/private/new-run
```

예시의 PLAN_SHA256은 실제 plan bytes의 SHA256으로 바꾼다. 준비된 이번 클러스터용 명령은 비공개 evidence의
`run-operator.sh`에 단순 인자로만 보관한다. 필수 구현은 공식 CLI 안에 있으며 이 shortcut에 숨겨진 동작은 없다.
현재 plan/자격/host key/UID/boot가 바뀌면 중단하고 현재 결과부터 확인한다. 기존 output 이름을 지우거나 새 이름으로 자동 재시도하지 않는다.

현재성 조회는 named metadata GET과 self identity뿐이다. raw API/자격/오류문을 결과에 담지 않는다.
kubectl discovery cache는 plan 부모 아래 owner-private `kubectl-cache`에 한정하고 pin한다.
cache는 재사용 가능한 조회 최적화 자료일 뿐 단회 intent/원문/현재 권한이 아니다. cwd나 개발 호스트의 다른 경로에 쓰지 않는다.
최초 확인에서 생긴 로컬 cache69파일/852KiB는 새 작업 자료임을 확인하고 비공개 증거 디렉터리로 이동해 보존했다. 삭제하지 않았다.

## 지연·거절·결과

인증/종료 관측이 지연되면 같은 원래 handle에서 대기한다. 새 SSH·비밀번호 재전송·다른 키/계정 fallback은 없다.
권한/UID/boot/파일/cache 교체, 두 번째 prompt, 예상 밖 stdout/exit, 입력 취소는 `Rejected`다.
실패한 첫 노드 뒤에는 다른 노드로 계속 진행하지 않는다. 결과 원문은 비공개0600 파일이고 공개 출력은 metadata뿐이다.
원격 예상 밖 출력은 bounded chunk로 배출하되 저장/출력하지 않아 stdout backpressure로 종료 관측을 막지 않는다.
READY도 남은 길이까지만 묶어 읽으므로 다음 installer byte를 소비하지 않고 글자별 현재 API 조회를 반복하지 않는다.

현재 클러스터에서 validate-only 두 번의 metadata8조회가 통과했다. SSH/sudo/native/GPU/DB/서비스 변경은0이다.
실제 password 입력·root wrapper·원격 원문 확인은 운영자 명령 결과를 받은 뒤 판정한다.
다음은 그 결과와 현재 정확 kubelet/서비스·DB/Rancher/스토리지 영향·원복을 결합한 **GPU 없는 같은 원래 SSH 재시작 수명 수용**이다.
`systemctl restart rke2-agent`를 kubelet만의 시험으로 대신하지 않는다. 이어 정상 같은-ID GPU/비영 정산 P1→같은P2→P3/RC·전체 회귀다.

## 시험

최종 관련14전체파일554수집/실행/통과·신규38부분집합(CLI37/인증 API 비용1)·실패/오류/skip/중복0·경고2다.
pytest74.33초/runner75.18초이며 고정 소스·수집/JUnit 집합·새 `/tmp` PG 종료/제거를 확인했다.
초기180/178통과/2실패는 strict JSON 거절 예외의 TEST 예상형,551/533통과/18오류는 group-writable 개발 Python의 kernel 신원 거절,
554/553통과/1실패는 private umask 아래 public-cache TEST 준비 문제다. 제품 검사를 완화하지 않고 전용 시험 Python/명시 fault를 사용했다.
초기 결과·직전516과 최종554는 합산하지 않는다. 전체 저장소 회귀·실제 root wrapper/kubelet/GPU 수용은 아직이다.
