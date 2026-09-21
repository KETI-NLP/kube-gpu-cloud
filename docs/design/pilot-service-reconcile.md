# v0.112 pilot systemd reconcile·process health 계약

2026-09-22. v0.111/schema057 host materialization receipt를 service lifecycle에 연결하는 P2-D1 로컬 묶음이다.
[검증 기록](../evidence/pilot-service-reconcile-2026-09-22.json)과 [현재 상태](status.md)를 함께 본다.
실제 개발 host의 systemd bus나 service를 변경·수용한 기록은 아니다.

## 입력과 실행 경계

reconcile은 v0.111과 같은 host-install directory lock을 잡은 채 current materialization receipt, passwd/group,
unit/credential bytes와 mode를 전부 다시 검사한다. desired bundle, expected current running bundle, materialization
receipt SHA와 operation UUID를 request SHA로 묶는다. 실제 `SystemctlManager`는 canonical target `/`, EUID 0,
root 소유·비그룹/기타 writable `/usr/bin/systemctl`에서만 사용할 수 있다. CLI mutation에는 `--execute`도 필요하다.

격리 target의 CLI는 plan/status만 허용한다. Python 시험은 같은 `ServiceManager` port의 내구 fake를 사용해 외부 side
effect 상태 기계를 검증한다. 따라서 시험 receipt의 `service_manager_contacted=true`는 해당 fake adapter 호출 사실이며
실제 systemd 접촉 증거가 아니다. 운영 수용은 승인된 host에서 real adapter로 별도 수행해야 한다.

## 순서와 건강 의미

`reconcile-host-services`는 manifest의 고정 unit 네 개를 다음 순서로 수렴시킨다.

1. API의 반대 순서로 managed unit을 stop한다. real adapter는 not-found를 idempotent inactive로 취급한다.
2. `daemon-reload`를 수행한다.
3. API→common worker→user-serving worker→scope worker 순으로 enable/start한다.
4. 각 unit의 `LoadState=loaded`, persistent enabled, `ActiveState=active`, `SubState=running`, `Result=success`,
   `ExecMainStatus=0`과 fragment SHA를 current materialization에 다시 대조한다.

성공 receipt의 `process_health_validated=true`는 네 process의 systemd 상태만 뜻한다. API `/health/ready`의 현재 DB
schema/TLS 검증, worker의 실제 source/dispatch 가능성, cluster/GPU/authority/fence/release는 검사하지 않으므로
`api_readiness_validated=false`, `cluster_readiness_validated=false`를 유지한다. reconcile은 migration/bootstrap,
작업 재전송, reservation/Credit/slot/Unknown release를 수행하지 않는다.

## 내구 intent·실패·재시작

owner-private service intent와 별도 append-only hash-chain event는 operation/request/deployment/materialization/unit SHA를
고정한다. intent, 전체 stop, daemon reload, 일부 start, 성공 receipt, 성공 event에서 중단되면 recovery가 current
materialization을 다시 검사하고 idempotent reconcile을 반복한다. 성공 event 뒤 intent만 남은 경우 manager를 다시
호출하지 않고 receipt를 검증해 정리한다.

manager 명령이나 unit process-health가 실패하면 managed unit을 모두 역순 stop한다. 첫 설치이면 enable도 되돌린다.
failure receipt와 immutable Failed event에는 bounded error code, safe-stop 완결 여부, previous healthy bundle을 남기고
`current_running_bundle_sha256=null`, `rollback_required=true`로 표시한다. failure receipt 또는 event 직후 중단도
재시작 시 각각 재시도하거나 terminal failure를 보존하며 잃어버리지 않는다. stop이 일부 실패하면 안전 반환을 추정하지
않고 `rollback_stop_complete=false`로 남긴다.

rollback은 자동 file downgrade가 아니다. 운영자가 v0.111 CAS로 schema057-compatible reviewed 이전 bundle을 다시
materialize한 뒤, failure 상태의 current `null`을 expected-current로 새 reconcile operation을 수행한다. last-known-good
receipt는 감사/선택 근거일 뿐 service가 계속 실행 중이라는 주장이 아니다.

## 로컬 검증과 남은 D1

신규 16개는 성공 순서/상태, intent부터 success/failure event까지 여덟 중단 경계, command/health 실패 안전 정지,
8동시 writer 성공1회, replay/conflict, 실패 upgrade 뒤 reviewed bundle rollback, durable 원문 변조와 CLI real-root gate를
검증한다. 확대 관련107개는 새 `/tmp` PostgreSQL 또는 격리 filesystem만 사용한다.

실제 systemd daemon/service 접촉, account 소유 credential 접근과 다른 process credential 거부, API live/ready,
journald redaction·retention·disk-full, restart 중 요청/worker 복구, managed DB/archive backup은 미실행이다. process 종료나
unit inactive만으로 GPU 물리 반환, fence, release, accounting eligibility를 추정하지 않는다. 이 단계는 P2-D1의 실행기
계약을 완성하지만 live host 수용이나 P2-D1 전체 완료는 아니다.
