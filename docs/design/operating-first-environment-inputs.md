# 실제 FIRST 환경·정책·시스템 관리자 입력 연결

2026-10-30 · 기준 `4ef575d2bef0057d2b0b6476c36a73abe8a5f939` · v0.829 후속 / schema066 유지.
[검증](../evidence/operating-first-environment-inputs-2026-10-30.json) · [현재 상태](status.md) ·
[완료된 단일 소비자·파일 준비](operating-single-consumer-first-inputs.md).

## 이번 완료 범위

두 실제 노드의 독립 환경 값을 기존 자원·보안 정책 작성기에 연결했다. 새 회계기나 제품 package 변경은 없다.
공개 operator script `scripts/probe_runtime_first_environment.py`와 TEST 파일 하나를 추가했다.
기존 host18c/중앙41b8353f/gateway fa36542f·단일 worker·같은 TLS Draft/profile generation2를 유지했다.
재설치·source/epoch 회전·RBAC/노드 설정 변경은 하지 않았다.

수집기는 닫힌 선언/32KiB 입력, 원래 manifest·runtime config SHA, root-owned no-follow 파일 FD와 경합 검사를 사용한다.
원래 PID1/boot 및 kubelet pidfd를 검사하고 자기 thread의 cgroup view만 진입·원복한다.
kubelet의 실제 root/cgroup에서 CPU·hugepage·swap controller·resolver·SELinux 상태를 읽는다.
기존 pinned NVIDIA XML inventory를 두 번 읽고 장치 inode/rdev를 대조한다. GPU 계산/reset·새 장치 open은 하지 않는다.
실패 응답은 고정 오류만 출력하며 자격/키/argv 원문을 포함하지 않는다.

| 실제 노드 | inventory GPU 수 | hugepage 원래 순서 | thermal throttle CPU 경로 | swap controller 경로 |
| --- | ---: | --- | ---: | --- |
| workstation1 / amd64 | 1 | 2MB, 1GB | 16 | 있음 |
| spark-6bd6 / arm64 | 1 | 2MB, 32MB, 64KB, 1GB | 0 | 있음 |

swap 경로 존재는 swap 사용 승인이나 GPU 반환이 아니다. MemoryQoS는 configz의 필드 부재에서 추정하지 않고 실제 feature metric의0을 읽었다.
configz를 최종 재대조한 뒤 같은 실제 Draft의 노드별1000m/1GiB와 placement의 UID/GID65532·현재 namespace를
기존 `guaranteed_resources`, `user_kubelet_fields`, opaque 작성기와 application namespace ABI 검사에 넣어 양쪽 모두 통과했다.
원래 kubelet version `v1.35.5+rke2r2`·cgroup v2·CPU manager none·100ms quota를 유지한다.

## 실제 값에서 찾은 DNS 해석 차이

두 host resolver의 `search .`를 그대로 정책에 넣으면 실제 kubelet과 달라진다.
수집기를 고정 Kubernetes 구현과 맞춰 root search 제외·마지막 search 우선·trailing dot 하나 제거·domain 무시로 보정했다.
inline 주석을 임의 제거하지 않는다. 잘못된 search 항목은 기존 정책 작성기가 거절한다.
재현 시험2실패 뒤 보정했으며 최종 DNS search는 실행 namespace의 svc 경로·svc.cluster.local·cluster.local 세 개다.
보정 전 실제 조회2개는 보존하되 최종 정책 입력에 사용하지 않았다.

근거는 [고정 kubelet DNS parser](https://raw.githubusercontent.com/kubernetes/kubernetes/v1.35.5/pkg/kubelet/network/dns/dns.go),
[kubelet 자기 cgroup의 swap 검사](https://raw.githubusercontent.com/kubernetes/kubernetes/v1.35.5/pkg/kubelet/kuberuntime/kuberuntime_container_linux.go),
[원래 readdir 순서를 사용하는 hugepage 구현](https://raw.githubusercontent.com/kubernetes/kubernetes/v1.35.5/vendor/github.com/opencontainers/cgroups/utils.go)이다.
새로운 DNS/자원 지원 범위를 넓힌 것이 아니라 현재 지원 버전의 독립 입력을 맞춘 것이다.

## 원래 시스템 관리자·운영 프로세스 읽기

양쪽 원래 PID1 private stream/SO_PEERPIDFD와 SHA 고정 OS libsystemd로 persistence unit의 고정 GET을 검증했다.
현재 gpu-operator namespace/Pod/DaemonSet UID·containerID/imageID에 연결한 device-plugin·DCGM과 persistence,
노드별3종의 원래 process/cgroup·이미 열린 보호장치 FD rdev를 기존 infrastructure 선언으로 검증했다.
자기 조회 FD는 모두 닫고 cgroup view를 원복했다. 이는 원래 native bootstrap의 지속 FD custody나 전체 host GPU census가 아니다.

처음 거절은 helper에서 상속된 `LD_LIBRARY_PATH`였다. 원래 loader gate를 유지하고 자기 조회 child에서만
LD_PRELOAD/LD_LIBRARY_PATH/LD_AUDIT를 제거했다. 기존 공식 `runtime_installer_transport.py`는 이미 이 처리를 한다.
host/Pod 설정을 바꾸거나 더 높은 Kubernetes 권한을 요구하지 않았다.
workstation1의 정확한 plugin cgroup에는9개 PID가 있었다. 이름·root UID만으로 허용하지 않고,
정확한 container cgroup 안에서 보호 FD를 보유한 PID가 하나임을 확인한 뒤 그 신원만 선언했다.
조회 래퍼의 단일 PID 가정·임시8후보 상한·JSON 직렬화 전 tuple 검사 거절도 보존했다.
제품의3-role/원래 PID·cgroup/rdev 계약은 완화하지 않았고 어떤 기존 프로세스도 종료하지 않았다.

## 이미지와 실제 실행의 남은 경계

같은 prefix의 원래 pause OCI archive 두 개는 기존 config/layer/tree 검증기로 실제 확인했다.
한정 경로 목록 조회에서 기존 archive 후보34/47개를 찾았으나, 옛 CPU용 user archive는 현재 PyTorch digest와 일치하지 않았다.
그 archive를 GPU 이미지로 대체하지 않았다. 목록 조회를 모든 host 파일/캐시의 부재 증명으로 사용하지 않는다.
현재 GPU 이미지의 OCI archive 검증·공급은 남았다. 이번 이미지 읽기는 추출·다운로드·이미지/GPU 실행이 아니다.

비공개 노드별 independent-input index는 실제 환경/기존 정책 출력·infrastructure snapshot·pause 입력을 결속한다.
완전 member template나 실행 가능한 startup packet이 아니며 실제 Group/Pod/FD 소유권을 만들어 넣지 않았다.
실제 user Pod/LWS0·native bootstrap/GPU 계산·CNI/BPF·서비스 변경·정산/claim0이다.
API404/Pod 종료·inventory·준비 파일·이번 읽기 FD를 allocation/fence/물리 반환 권위로 올리지 않는다.

## 시험·보존·다음

동일4,581 파일 SHA의 관련11전체파일 **510수집/510실행/510통과(신규52)**·실패/오류/skip0·경고2다.
같은928/fa36542f offline7wheel/31의존성 설치에서도 같은510개를 제품 source bridge 없이 재검증했다.
공개 operator script/TEST helper는 별도 source이며 제품 wheel을 바꾸었다고 보고하지 않는다.
새TMP 격리·잔여 PG pidfile0·보존35DB 미접촉이다. 실패/경쟁/병렬 읽기·fresh-process 재시작 거절을 포함한다.
전체 **32,763은 수집만/전수 실행0**·기존32,711 ID 유지+신규52다. 재검증·중간51/52통과를 가산하지 않는다.

installed CLI11회는10성공·사용자의 운영자 호출1예상거절이며 Draft1/Ready5/정책2/profile2/quota/Credit/옛 이력이 같다.
own 임시 JWT2만 inode 조건 정리했다. SQL001..066·uv.lock·원본11·동결45·기존 audit215/247참조 SHA를 재대조했다.
이번 private audit123참조 SHA는 `b6735048c13a2f7c7c2b33a6e1766888f14c6ad079009523ad1dec6eea6454e7`이다.
원문은 `.local/regression-evidence/operating-first-template-20261030/`에 보존한다.

다음 필수 P1-O3/R2는 같은 캐시 GPU 이미지2개의 OCI 원문 검증·공급→이번 실측 입력의 완전 operating-v4 template·
제한 executor 현재 GET 권한·원래 startup/live FD→grant 전 policy/pin/NRI·실제 Group 권한 연결이다.
같은 실제 GPU/LWS 사용자 TLS·완전 runtime 정책·raw/archive/headACK/current/유실·재전송·재시작→
기존 독립심사/원자 usage·원장·Credit 정산/정산 후 claim·지원 다중노드→동일P2/P3/RC·최종 고정 전수가 남았다.
완료 worker 전환/layout/root/keys/CNI/환경 조회·설치/회전을 반복하지 않는다. 첫 팀 배포판은 미완료다.
