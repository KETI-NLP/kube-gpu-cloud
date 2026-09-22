# NRI 관측 canary의 로컬 사전검사·수명 경계 — v0.122

후속 [v0.123 신원·후보 검토](nri-s1-offline-review-contract.md)는 현재 cluster/node UID 조회를 `open_source`의 필수 포트로 추가한다. 아래의 “UID provider 없음”은 v0.122 당시 상태다.

2026-09-22. P1-O1/O2에서 S1 설치를 준비하는 **S0 로컬 실행기**다. [설치 영향 검토](allocation-source-install-review.md)의 S1 승인·실행을 의미하지 않는다.

`nri_canary.open_source`는 연결 이전에 owner-only 정규 registration/key 파일을 읽는다. 최종 경로 symlink·복수 hard link, group/other 권한, 과대 입력·중복 JSON 키를 거절한다. 기존 `nri-observation-v2` 등록 스키마·allowlist·`runtime_events`만 수용하고, 개인키에서 얻은 공개키를 등록값과 비교한다. 등록의 boot ID를 실행 호스트 `/proc/sys/kernel/random/boot_id`와 대조한다. 기존 `ObservationOutbox`의 private 경로·등록 pin·전체 서명/head/receipt 검사에 실패하면 연결을 시작하지 않는다. 상위 경로 symlink·key 원본의 운영 보관 정책과 source 등록의 현재 승인 상태는 이 함수만으로 증명하지 않는다.

`observe`는 **주입된 연결**에 한 세션만 등록하고 최대 300초 뒤 `LocalClose` Gap을 내구 기록한다. 등록·동기화된 정상 idle은 v0.121 규칙을 따른다. EOF·잘못된 callback·outbox 불확정은 실패/Gap이며 자동 재접속·중앙 업로드·usage/release·Credit 정산은 없다. ACK는 sanitised projection의 로컬 SQLite commit 뒤에만 나온다. 원래 NRI RPC byte를 보존했다는 주장이 아니며 `wire_preserved`, `accounting_eligible`, `release_verified`, `execution_enabled`는 false다.

이번 구현에는 host socket dialer/CLI·OCI image digest/SBOM·DaemonSet/Job manifest·현재 cluster/node UID를 독립 조회하는 provider가 없다. 따라서 **배포 가능한 S1 artifact는 아직 없다.** 특히 boot 일치만으로 node UID·source 현재성이나 allocation/fence를 승인할 수 없다. 다음은 현재 cluster/node UID를 제한된 Kubernetes GET으로 재확인하는 port와 실제 image/manifest·권한/영향/rollback의 offline render 검증이다. host socket 접속·plugin 등록·노드 journal 생성 전에는 해당 변경의 정확한 범위와 현재 승인을 다시 대조해야 한다.

[로컬 시험](../../tests/test_nri_canary.py)은 잘못된 키/boot/파일 권한·중복 필드·기존 outbox registration 충돌·손상된 tail의 등록 전 중단, 결정적 fake transport의 내구 callback ACK/기한 Gap/EOF와 재시작 조회를 다룬다. 기존 socketpair/중앙 ingest 회귀와 실제 runtime 관측은 별개의 증거다.
