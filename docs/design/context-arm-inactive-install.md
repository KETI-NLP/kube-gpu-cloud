# ARM897 문맥 패키지 비활성 설치·동일 inode·소유 정리

2026-10-24 · 개발 v0.829 / schema064 · 기준 `104d4daf`.
[검증](../evidence/context-arm-inactive-install-2026-10-24.json) ·
[직전 중앙 전환](context-central-runtime-rollout.md) ·
[정확 산출물](context-offline-central-supply.md).

## 실제 완료 범위

이미 준비한 공식 ARM V6 캡슐의 **제품897파일**을 Spark에 단회 비활성 설치했다.
새 prefix는 `/var/lib/gpu-platform/runtime-pilot-37a3a524663d409016754c4ec9b604b7`이다.
기존 prefix나 부분 설치를 채택/덮어쓰지 않았고 재설치0이다. 새 build/중앙 image 반입·전환0이다.
이번 파일 설치를 source/S1·할당·물리 반환/fence·GPU 정산 권위로 해석하지 않는다.

현재 subject `user-25cp2`, Spark node/helper UID·boot·driver580.178.04·helper restart3,
system/product namespace UID, 새 공식 완료 parent `411a6f82…`, immutable reader/shared Secret,
중앙 제품4개/OIDC를 실제로 대조했다. 새 prefix/stage와 임시 자원이 없고 기존 설치 manifest32개를
확인한 뒤 진행했다. 사전 조회34명령exit0이며 실제 파일/클러스터 변경은 없었다.

기존 승인 hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root/
정확 RW platform-parent와 별도 emptyDir stage를 그대로 사용했다.
임시 Pod는 privileged=false·allowPrivilegeEscalation=false·read-only root·seccomp RuntimeDefault·
cap-drop ALL 후 위3개만 추가·SA token 자동 mount 없음이며 별도 deny-all 정책으로 격리했다.
새 권한/RBAC·노드/driver/서비스 변경은0이다. BPF 관련 승인을 파일 설치 승인으로 넓히지 않았다.

## 공급·설치 계약

| 항목 | 확인 값 |
| --- | --- |
| ARM capsule | 138588160byte / `fda91cb0cd83c85721694d3997db6016ec7cbbfefdec39c16317652f18320fa3` |
| manifest SHA | `f198508766e3eac914ed574788f9972dd9249db777876d621b248eb3cb554bdb` |
| 내용 | artifact45+manifest1·제품 wheel7·동결 dependency wheel31·키/자격0 |
| 실제 host Python | 3.12.3 / 현재 바이너리 SHA 고정, 공식 arm64/CPython3.12/glibc 검사 |
| prefix 신원 | device66306/inode11809660/owner0/mode0700 |

실행측 host Python과 중앙 image의 Python3.12.14를 구분한다.
TLS kubectl exec로 캡슐과 현재 stdlib 설치기만 원래 Pod의 자기 emptyDir에 전달했다.
각 파일의 O_EXCL·길이/SHA/fsync를 확인했다. 새 runtime daemon이나 source 키를 전달하지 않았다.
공식 `scripts/install_runtime_pilot_inputs.py`의 일반 설치 경로만 실행했으며
prepare-layout/prepare-native-keys/prepare-cni를 호출하지 않았다.

원래 설치 session64151/PID4119600·driver exit0이다. fresh wheel-only 환경의 CLI27,
제품897파일/동결 의존성/원래 pause image 검사를 수용했다. 개발 dependency bridge나 네트워크
설치는 없다. 관리자가 직접 설치할 때도 같은 공식 CLI의 capsule/Python SHA 고정 인자를 쓰며,
이 검증에 사용한 개인 `/tmp` 전송 wrapper 자체를 제품 설치 수단으로 요구하지 않는다.

실제 설치15모듈의 경로/바이트 SHA·39frame/358992byte·선언62link·기존35/37 형식,
FD 집합 복귀·권위 기본false를 확인했다. containerd·shim·uv 버전3개와 config dump는 exit0이고 authority FD
없는 frontend는 예상 exit2였다. `state/keys/native/cni` 부재를 확인했다.
containerd/kubelet/관측 daemon·BPF map/program/장착/arm·GPU/NVML/ioctl·source/S1/키 생성0이다.

## 실패 이력과 TEST 보정

최초4전체파일178사례는176통과/2실패·원래exit1이었다. 두 AST 시험은 이미 검토된
`5aada06`의 명시 schema062 import 프로필 추가 이전 함수 모양을 가정했다.
**TEST1만** 보정해 해당 검토본의 template/validator를 고정하고 정확한 keyword/selector 추가만
정규화한 뒤 기존 package/dependency AST와 비교한다. 설치기·제품 검증기·과거 profile을
완화하지 않았다. 과거/현재 프로필의 변조 거절 전체 시험도 최종 묶음에 포함했다.

설치 후 첫 추가 readback은 ModuleNotFoundError로 실패했다. 임시 검사 코드가
`runtime_task_process_window`를 agent namespace로 잘못 적었다. 안전한 예외 종류/줄번호만
반환한 읽기 진단과 원래 exit1을 보존했다. manifest에는 해당 파일이 evidence namespace로
있고 전체897파일 해시 검사는 그대로였다. 정확한 namespace만 고친 전체 읽기 검사가
통과했다. **설치 파일 수정·재설치·누락 검사 생략0**이다.

## 소유 정리와 사후 보존

임시 Pod UID `f6f9a8e0-ea0f-4160-bd5a-48db0229a991`, 정책 UID
`a7d786b6-73d9-4f87-8f29-c716fe4b7b7b`만 현재 권한/원래 UID 조건으로 정리했다.
두 자원의 API 부재를 확인했고 임시 staging 입력은 제거됐다. 캡슐·설치기·증거와 새 prefix는
보존했으므로 staging 입력의 원본은 남아 있다. 빈 host stage 디렉터리도 보존했다.
API 부재는 GPU 물리 반환·fence나 Unknown 해제 근거가 아니다.

정리 후 기존 helper의 RO host root에서 다시 읽어 **정리 전후 동일 inode/owner/mode·전체
manifest/payload SHA·15모듈·FD 복귀**를 확인했다. 기존32개 manifest SHA/parent 항목 신원도
그대로다. 모든 옛 설치 payload를 새로 전수 해시한 것으로 주장하지 않는다.
양 노드 현재 UID/boot·원래 중앙4개 Pod/컨테이너의 공식 Ready 영수증·core5/Secret/완료 parent를
사후 대조했다. 이번 DB fingerprint 재조회0이며 직전149객체 보존 증거를 새 시험으로 더하지 않는다.

## 최종 관련 시험·감사

최종 **6전체파일260수집/260실행/260통과**·780phase·원래session48253/PID4117029·
pytest/driver exit0·JUnit23.226초·경고2다. 실패/동시 설치/부분·기존 output 채택 거절·입력
변조·stdin startup·명시 과거/현재 probe를 포함한다. Ruff/format1·diff 통과, 새 mypy/전체
프로젝트 전수/로컬 DB fixture0이다. 최초178/이전324/351/312를 합산하지 않는다.
초기/최종4184파일은 각각 전후 동일하나 두 cohort 사이 TEST1만 다르다.
제품897/native/설치기/uv.lock은 동일하므로 capsule/image를 다시 빌드하지 않았다.

실제 기록410명령=409exit0/1exit1이며 한 실패는 추가 readback이다. 진단 명령 exit0을
긍정 readback 수용으로 바꾸지 않는다. 문서 전 단회 감사
`/tmp/gp-context-arm-install.g14tfeCQ/audit-result.json` SHA
`d28f11a9adc598a8eb320673083be3b22cfab4bdd10e92f8b46cb96e237c76f2`/519참조가
원래 시험/실패·단회 설치·inode·소유 정리·사후 보존을 결속한다.

## 다음 필수 개발·시험

완료한 ARM897 설치·중앙 반입/4CAS·064 migrate/bootstrap·uncordon/RW3를 반복하지 않는다.
**P1-O3/R2**의 실제 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence와 원래
실행창/source 신원·내구 원문을 수용해야 한다. [별도 비장착 BPF scope](context-unattached-verifier.md)
승인은 여전히 미수신·우회0이며, 수신 후에도 새 HEAD/current·동일 packet이 필요하다.
설치/버전/형식 성공으로 그 승인이나 실제 권위를 대신하지 않는다.

동일 실제 사용자/source/epoch/holder의 S1/Raw COMMIT/archive/headACK·유실/재전송·재시작/
현재성·기존 중앙 비영GPU 정산·다중노드 → 동일P2 공식 API/CLI/worker 사용자 여정 →
P3 무결성/공동복구/RPO-RTO·동시/in-flight/최종전수/RC가 남는다.
source365 키/원문 읽기·반출0, 보존35DB 접근/시작/migrate0, SQL001..064/lock/원본11/동결45·
역사 Raw/Gap·Unknown/Credit/slot 보존·추가reset/reboot0·**첫 배포판 미완료**다.
