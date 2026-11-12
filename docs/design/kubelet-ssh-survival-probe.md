# GPU 없는 kubelet 한정 SSH 수명 시험

2026-11-12 · 기반280fd1ce · [현재 상태](status.md) · [검증](../evidence/kubelet-ssh-survival-probe-2026-11-12.json).
이 문서는 개발 클러스터의 통신 진단이다. native 설치·사용자 실행·GPU 반환·정산 수용이 아니다.

## 확인한 현재 상태

운영자가 기존 명령을 실행한 저장 결과에서 workstation1/Spark 모두 `AuthenticatedNoBootstrap`·SSH exit1이었다.
nonce READY 뒤 native packet 없이 EOF를 보낸 예상 결과다. 비밀번호는 저장하지 않았고,
이전 remote terminal은 읽지 않았다. root/boot/host/Python/manifest 선행 확인과 실제 child 종료를 구별한다.
이로써 기존 계정의 터미널 sudo 실행 경로가 확인됐다. root SSH/NOPASSWD/상위 kubeconfig를 다시 요구하지 않는다.

이어 같은 일반 계정의 읽기 전용 SSH 각1회에서 다음 metadata를 확인했다.

| 노드 | rke2-agent PID/start ticks | Kubernetes containerd PID/start ticks | kubelet PID/start ticks |
| --- | --- | --- | --- |
| workstation1 | 1226 / 1178 | 2320 / 48694 | 2650 / 49107 |
| spark-6bd6 | 2212 / 1041 | 3330 / 1375 | 2596551 / 32651217 |

모두 같은 boot이고 kubelet/containerd의 부모는 해당 agent다. 별도 system containerd는 대상이 아니다.
rke2-server inactive는 두 worker의 고장 증거가 아니다. `/proc` 전체 argv·환경·자격은 기록하지 않았다.
현재 Kubernetes v1.35.5+rke2r2·3노드 Ready와 Longhorn10볼륨 attached/healthy metadata를 확인했다.
현재 제품 API/worker/OIDC/DB와 gateway는 workstation1, Rancher는 Spark2개/workstation2 2개에 배치돼 있다.
과거 pilot의 일부 worker 미준비/Failed holder 이력도 그대로다. 이 snapshot은 미래 건강/재시작 성공 보장이 아니다.

## 구현 계약

`OriginalSSHInstallerTransport`의 기본 native 동작은 유지한다. 닫힌 `kubelet-control` 목적만 추가하고
고정 stdlib peer를 같은 root wrapper/원래 SSH/비밀번호 gate/내구 응답 store로 실행한다.
별도의 `KubeletControlSession`이므로 `OriginalInstallerStartup`으로 소비하거나 FirstPilotDriver에 넣을 수 없다.
새 listener·상주 daemon·unit·RBAC·키·sudo 정책·회계기는 없다. 중앙 회계/CAS/멱등 이력은 건드리지 않는다.

peer는 명시 boot/PID/start ticks에 한정해 root UID·부모·정확 comm·rke2-agent cgroup·ELF inode/hash/보호 상태를 검증하고
새 진단 pidfd3개를 보유한다. 과거 GPU 소유자의 FD를 찾거나 복원하지 않는다. 반복 검사는 ELF의 불변 metadata를 대조한다.
고정된 Held 응답 hash를 결합한 `close` 또는 `restart-once` 중 하나만 받는다. 임의 명령/코드 입력은 없다.

재시작은 전용0700 sibling intent 디렉터리와 O_EXCL/fsync 기록 뒤, 세 원래 신원을 다시 확인하고
지정 kubelet pidfd에 SIGTERM을 **한 번** 보낸다. agent/containerd/systemd/다른 프로세스에는 신호를 보내지 않는다.
원래 pidfd exit와 같은 agent의 새 kubelet(같은 ELF·cgroup·새 PID/start)을 최대45초 관측한다.
그 사이 agent/containerd 신원이 바뀌면 실패다. 기존 RKE2 감독자의 새 child 생성을 관측하는 것이지
새 kubelet을 직접 실행하거나 전체 rke2-agent 재시작으로 대체하지 않는다.

원래 SSH와 같은 peer PID의 뒤 응답·기존 store의 전달 전 fsync를 유지한다. relay가 원래 child 종료를 기록한 뒤
기존 `inspect_retained_installer_stream`을 같은 wrapper 안에서 재사용해 hash/count/종료 metadata만 전달한다.
로컬에서 실제 받은 두 응답의 inventory hash와 결합하고 exit0/부분·유실 없음/원래 directory pin을 검사한다.
JSON 재직렬화가 아니라 원래 수신 bytes를 결합하므로 공백/키 순서 차이로 원문 hash를 바꾸지 않는다.
신호 intent는 별도 sibling이라 기존 stream 검사 schema와 원문을 변경하지 않는다.

timeout은 같은 pending/부분 buffer만 이어 읽는다. 부분 송신·잘못된 응답·철회·변조는 poisoned 상태이며
재송신/새 SSH/자격 fallback/이전 owner adoption은 없다. 신호 뒤 불명확하면 intent/원문을 보존하고 중단한다.
현재 Node Ready metadata는 전후 관측하되 새 heartbeat·GPU 물리 반환·fence·정산 증거로 승격하지 않는다.

## 실제 명령과 영향·복구

저장소 호스트의 운영자 TTY에서만 실행하며 비밀번호는 그 터미널에 입력한다.
공식 명령은 `python -B -m scripts.check_kubelet_ssh_survival --plan ABS --plan-sha256 SHA
--targets ABS --targets-sha256 SHA --directory NEW_ABS --restart-kubelet-once`다.
마지막 옵션이 없으면 신호 없이 hold/close만 한다. private shortcut은 이 매개변수만 묶는다.
소비한 이전 plan/attempt/output을 재사용하지 않는다. target이 바뀌면 신호 전에 거절하고 새 현재성 대조 후 판단한다.

이번 준비 순서는 Spark→workstation1이다. 첫 노드가 불명확하거나 현재 Ready가 아니면 다음 노드로 진행하지 않는다.
DB/PVC·Rancher 배치·기존 worker·host 설정·GPU 호출/할당·Unknown/Credit은 변경하지 않는다.
kubelet 중단 동안 해당 노드의 관리·상태 보고/exec·probe/Pod 수명 처리가 지연될 수 있다.
실행 컨테이너와 스토리지 무중단을 보장하지 않으며 전체 서비스 재시작·이동·drain은 하지 않는다.

정상 경로의 복구는 기존 감독자가 만든 새 kubelet을 관측하는 것이다. 새 프로세스가 없거나 agent/containerd가
바뀌면 자동 추가 신호/직접 재실행/서비스 재시작/재부팅 없이 원래 intent·응답·현재 상태로 원인을 분석한다.
이번 진단은 GPU를 만들지 않으므로 실패를 GPU 반환/Unknown 해제로 처리할 이유도 없다.

## 수용 범위와 다음

최종 관련15전체파일 **595수집/595실행/595통과**·신규41부분집합·실패/오류/skip/중복0·경고2다.
pytest75.53초/runner76.40초·새 `/tmp` PG 종료/제거·정적 검사와 보호자료/보존35DB 비기동을 확인했다.
전체 저장소 회귀는 아직이며 기존 결과나 집중26/직전590을 합산하지 않는다.

실제 완료는 기존 sudo 인증과 현재 metadata 조회다. 새 진단의 로컬 실패·경쟁·부분 전달·timeout·재사용 거절,
실제 CPU pidfd/원래 pipe·응답 보존/terminal 검사 시험은 연결된 검증 자료를 따른다.
로컬 CPU fixture는 실제 kubelet 재시작 수용이 아니다. **실제 새 진단 명령의 재시작 결과는 아직이다.**
595 중594통과/1실패였던 두 후보는 각각 stdin 종료 순서·JSON 재인코딩 hash 결함이었다.
원래 로그를 보존하고 검증을 완화하지 않은 수정본으로 전체 관련 파일을 다시 실행했다. 후보/집중/직전 통과 수를 더하지 않는다.
wire 후보595/584·11실패는 기존 cleanup view의 메서드 차용 호환 문제여서 reader 호출을 보완했다.
기존 복구 권한/실패 검사는 완화하지 않았고 후보 로그도 보존했다.

다음은 이 명령의 실제 결과/내구 응답·종료·전후 현재 상태를 수용한 뒤 정상 같은-ID GPU/raw/headACK/end/fence/비영 정산 P1,
같은 설치 P2 사용자 여정, 비영 복원·RC·최종 전체 회귀 P3다. 첫 배포판은 미완료다.
