# NRI 관측 세션의 정상 idle 경계 — v0.121

2026-09-22. P1-O1/O2의 로컬 관측 transport 보강이다. 실제 NRI socket 등록이나 cluster 변경은 하지 않았다.

`NriObserverSession.poll(timeout, allow_idle=True)`은 **등록 응답과 마지막 Synchronize가 모두 완료된** 세션에서만 완전한 프레임 입력이 없는 bounded 대기를 `0`으로 반환한다. 세션 ID, sequence, head, 내구 outbox에는 변화가 없다. 운영 호출자가 반복 대기를 선택할 수 있게 한 것으로, workload deadline이나 source 현재성을 증명하는 heartbeat가 아니다. 기존 `allow_idle=False`는 timeout을 Gap으로 기록하고 연결을 닫는 probe 동작을 유지한다.

등록/동기화 중 timeout, 불완전 mux 또는 ttrpc 프레임이 남은 timeout, EOF, 프로토콜 오류와 sink 불확정 결과는 여전히 Gap/닫힘이다. `TimeoutError`라도 callback 저장·응답 처리에서 발생하면 socket idle로 오인하지 않는다. 정상 idle 뒤 다음 callback은 같은 세션에서 내구 append가 확인된 후에만 성공 응답한다. `Decoder.partial`은 내부 버퍼에 잘린 프레임이 있는지만 조회하며 원문을 만들거나 관측 누락을 복원하지 않는다. callback이 없다는 사실로 GPU 반환·fence·회계 적격성을 추정하지 않는다.

로컬 socketpair와 실제 SQLite `ObservationOutbox`를 연결하여 반복 idle, 후속 callback ACK, 재시작 후 head 조회, 민감 필드 제거, 중앙 ACK 0을 시험한다. 이 증거는 S0 로컬 시험이다. S1에는 배포 가능한 image/manifest, 정확한 socket·journal 권한과 영향·rollback, 현재 node/boot 신원, callback 지연 및 runtime 단절의 실제 관측이 여전히 필요하다. 기존 CPU 시험 승인은 NRI plugin 등록 승인이 아니다. S3 allocation/fence/full release는 별개 NoGo다.
