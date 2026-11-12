# 양 노드 kubelet 한정 SSH 수명 실제 수용

2026-11-12 · 기반 `b0bb4fb4` · [현재 상태](status.md) ·
[검증 기록](../evidence/kubelet-ssh-actual-acceptance-2026-11-12.json).

## 실제 통과 범위

운영자가 준비된 새 단회 명령을 Spark→workstation1 순서로 실행했다.
두 결과의 `ReplacementObserved`는 실패가 아니라 기존 kubelet의 pidfd 종료와 새 kubelet 관측을 뜻한다.
저장된 14개 파일을 원래 plan/targets SHA와 대조했고 Held→응답→종료 inventory의 hash·실제 wire 길이도 일치했다.
같은 peer PID·원래 SSH exit0·원격 child exit0·두 응답의 내구 종료 검사가 모두 확인됐다.
이것은 **GPU 없는 정확 kubelet 한정 제어 수명의 실제 pilot 수용**이다. 인증/수명 시험을 다시 선행조건으로 반복하지 않는다.

| 노드 | 기존 kubelet PID/start ticks | 새 kubelet PID/start ticks | 유지된 agent / Kubernetes containerd PID |
| --- | --- | --- | --- |
| spark-6bd6 | 2596551 / 32651217 | 2215394 / 71511415 | 2212 / 3330 |
| workstation1 | 2650 / 49107 | 2153872 / 71422413 | 1226 / 2320 |

후속 일반 계정 SSH 각1회에서도 같은 boot·agent/containerd PID/start·부모/cgroup과 위 새 kubelet을 확인했다.
추가 sudo·신호·서비스 재시작·GPU 호출은 하지 않았다. 별도 system containerd를 Kubernetes containerd로 혼동하지 않는다.
현재 metadata는 3노드 Ready, 제품 중앙5/gateway2 Pod Running·Ready, Longhorn10볼륨 attached/healthy다.
Rancher는 기존 Spark/workstation2 배치를 유지한다. 이 snapshot은 지속 가용성·스토리지 복구/RPO나 GPU 반환 증명이 아니다.

`node_ready_metadata_observed=true`와 `node_ready_verified=false`는 모순이 아니다.
Ready metadata 조회는 성공했지만 이를 물리 실행 종료/반환·fence·정산 권한으로 승격하지 않도록 후자는 의도적으로 false다.
native bootstrap/GPU/물리 반환/정산 flag도 모두 false다. 이 진단 child의 종료는 과거 GPU child의 종료 증거가 아니다.
기존 실패 output/attempt·audit53/58·과거 Unknown/retirement·source119/S1/원장은 보존한다.
첫 실패의 정확한 예외 원인은 여전히 미확정이며 후속 성공으로 소급 확정하지 않는다.

## 정상 실행 연결과 회귀

새 CPU 통합 시험은 기존 터미널 인증 후 **두 정확 OriginalInstallerStartup**을 기존 FirstPilotDriver에 연결한다.
같은 Popen 유지·인증 timeout의 같은 gate 재개·두 packet 검증 후 단회 송신을 확인한다.
두 번째 stage/node/attempt/namespace 오류는 첫 packet도 보내기 전에 거절한다.
진단 KubeletControlSession을 native startup으로 채택하는 것도 거절한다.
새 transport/회계기·권한 완화나 필수 진단 gate를 추가하지 않는다. 이 시험은 실제 native/GPU 수용이 아니다.
관련17전체파일 **624수집/624실행/624통과**·신규7부분집합·실패/오류/skip/중복0·경고2다.
pytest70.75초/runner71.70초이며 집중7/직전617은 미합산이다. 전체 저장소 회귀는 미실행이다.
새 `/tmp` PostgreSQL 종료·제거·Ruff/format·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 확인했다.

새 native transport attempt 2개의 로컬 매개변수는 기존 승인된 SSH 계정/키/host key/prefix를 유지해 준비했다.
기존 진단 session/과거 GPU FD를 채택하지 않으며 이는 **실행 가능한 bootstrap 입력이나 운영자 실행 명령이 아니다**.
아직 native packet을 만들거나 보내지 않았고 Draft/예약·Credit/호출 slot·GPU·실제 DB를 변경하지 않았다.

## 다음 필수 작업 — 정상 같은-ID 실행으로 이동

1. 현재 설치본에 맞는 새 Draft/profile/route·기존 observer/operating TLS·노드 입력을 결합한다.
   보존된 과거 packet/token은 그대로 재생하지 않는다. 변경 없는 설치/source 회전을 반복하지 않는다.
2. 기존 운영자 TTY sudo를 사용하는 새 원래 SSH 두 개를 같은 부모 수명에서 유지한다.
   예약 전 실제 원래 S1을 확보하고 기존 FirstPilotDriver/중앙 admission으로 사용자 LWS를 진행한다.
   현재 권한·CAS·멱등성·같은 pending/원문 보존 경계를 유지한다. 더 높은 kubeconfig/root SSH/NOPASSWD를 요구하지 않는다.
3. 같은 실행의 GPU 계산·독립 raw/head/ACK·실제 종료/재실행 차단과 **비영 중앙 정산**, 예약/hold/claim 반환을 수용한다.
   정상 경로를 과거 사고 결정이나 합성 fixture로 대체하지 않는다.
4. 남은 지원 P1 다중노드/장애→같은 설치 P2 사용자 여정→P3 비영 복원/RPO·RTO·고정 RC/최종 전체 회귀로 끝낸다.

이번 제어 수명은 완료됐지만 첫 배포판 전체와 실제 정상 GPU/비영 정산 수용은 미완료다.
