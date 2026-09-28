# v0.235 dedicated Kubernetes pilot database and runtime

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/release-pilot-kubernetes-database-v0235-2026-09-28.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 구현 범위

`release_pilot_kubernetes_bundle.py`가 새 owner-private `/tmp` directory에 단계별 Kubernetes JSON을 O_EXCL로
생성한다. phase는 namespace → TLS/SCRAM PostgreSQL+Longhorn PVC → schema migration → offline operating bootstrap →
schema/role check → API와 worker3개/NetworkPolicy 순서다. 제품·PostgreSQL image는 `imagePullPolicy: Never`와
`workstation1`에 고정한다. 제품 입력은 Secret volume에서 UID/GID10001 `emptyDir`로 복사해 private 파일0600,
공개 CA/certificate/manifest0644로 materialize하며 hostPath와 GPU 요청은 없다.

DB는 migration/API/common worker/user-serving worker/scope worker가 서로 다른 SCRAM principal과
`sslmode=verify-full` DSN을 쓴다. DB server certificate는 Service DNS SAN에 고정한다. runtime serving catalog/scope는
별도 current Kubernetes CA를 고정하며 DB CA를 cluster CA처럼 재사용하지 않는다. renderer receipt에는 Secret 원문,
password, DSN, key, token을 넣지 않는다. bootstrap은 기존 operating bootstrap과 Credit/원장 저장 경로만 호출하며
별도 회계기를 만들지 않는다.

## 실제 pilot 결과

Rancher current subject `user-25cp2`, cluster UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`의 새 namespace
`gpu-platform-pilot-release-v0235`에서 실행했다. current controller pin은 Kubernetes `v1.35.5+rke2r2`, Volcano
`v1.15.2`, LWS `v0.10.0`이다. 반입한 제품 image config ID `4b9fbd…8b7eb`과 PostgreSQL config ID
`fff359…020`을 모든 실제 Pod에서 확인했다. PVC `postgres-data`는 Longhorn 5GiB로 Bound됐다.

첫 migration Pod는 Pod-level non-root 상속 때문에 init container 생성 전에 fail-closed, 두 번째는 CHOWN capability를
제거한 materializer가 복사 뒤 소유권 변경에서 실패했다. 두 Job은 schema/DB write0을 확인하고 current GET 뒤 exact UID
DeleteOptions precondition으로 정리했다. 최종 구현은 fsGroup10001과 non-root init copy를 사용해 restricted admission
경고 없이 실행됐다. 최종 migration receipt는 schema061/runtime role4, check는 distinct role5를 확인했다.

bootstrap 첫 실행은 `created=true/database_writes=true`, 같은 immutable input replay는 같은 plan/completed_at으로
`created=false/database_writes=false`였다. API와 worker3개는 모두 Available이 됐고 rollout restart 뒤 복구했다.
PostgreSQL를 실제 0 replica로 내린 동안 pinned TLS API는 live200/ready503을 반환했다. 세 worker는 연결 단절 동안 각각
3회 재시작한 뒤 DB/PVC 복구 후 Ready로 회복했고 API는 restart0을 유지했다. DB 재시작 뒤 ready200과 별도 schema061/
role5 check를 다시 통과했다. 마지막 current cluster CA Secret CAS와 runtime rollout 뒤 네 Pod는 Ready, restart0이다.

## 경계와 다음 작업

이는 dedicated cluster PostgreSQL/PVC와 제품 process의 P2 일부 수용이다. PostgreSQL operator나 managed provider가 없어
managed DB, off-host backup custody, RPO/RTO, HA, P3 restore를 수용하지 않는다. 현재 catalog의 route token은 renderer가
만든 비권한 placeholder이므로 user-serving worker에 cluster 권한을 주지 않았고 LWS/GPU/중앙 production accounting을
실행하지 않았다. placeholder를 cluster-owner credential로 바꾸면 안 된다.

다음 티켓은 이 namespace의 provider-independent 시험 issuer와 전용 최소권한 route ServiceAccount/token을 별도 현재
권한 검토로 만들고, 같은 API/CLI 설치에서 operator bootstrap identity → 사용자 인증 → CPU user workload/LWS → 진행/ETA →
중지/정산 → 제한 kubeconfig 발급·철회를 수행하는 것이다. 그 뒤 현재 지원 GPU P1/P2 연결과 managed backup/P3 수용을
진행한다. source signing private key가 필요한 NRI actual session은 별도의 구체 승인 경계를 유지한다.

## 시험

신규 renderer 3/3, pilot deployment·installed database/process 관련 묶음의 최종 허용 환경 실행은 **49/49** 통과
(경고2)했다. 직전 제한 sandbox 반복은 로컬 PostgreSQL 시작 실패로 43통과·3실패·setup error3였고, 잔존 process/
fixture0 확인 뒤 fresh `/tmp`를 쓴 재실행 결과와 구분해 보존한다. Ruff/format과 compileall도 통과했다. v0.234의
5,157/5,157은 이번 변경 전 전체 결과이며 v0.235 뒤 full rerun은 하지 않았다.
