# v0.649 — 원래 owner 상실 뒤 이미 commit된 release 원문 복구

기준 `13ba54a` / DB schema062. [검증 증거](../evidence/runtime-release-raw-recovery-v0649-2026-10-16.json).
P1-O3/R2의 **이미 관측·서명·commit된 원문의 전송 복구**다. 원래 owner가 fact를 남기기 전에
사라진 경우의 적격 독립 반환이나 전체 owner 복구 완료가 아니다. 실제 cluster/host/GPU 변경은 없다.

## 결함과 생성·복구 조건 분리

기존 original release issuer의 `recover/flush`도 `_binding`에서 살아 있는 원래 creator/owner를
요구했다. S1에 deadline/fence/physical fact가 이미 commit됐지만 outbox 복사나 ACK 응답이
유실된 경우에도 owner 상실 후에는 전송을 복구할 수 없었다. 새 fact를 생성할 때의 권한/OS
조건은 유지하면서, 이미 commit된 불변 원문 복사만 기존 allocation raw recovery와 분리한다.

`RuntimeReleaseRawRecovery`는 기존 allocation recovery의 read-only bootstrap/S1·writer lock
구현을 `_OriginalRawJournal`로 재사용한다. 새 journal/schema/key/source/epoch/회계기는 없다.
기존 allocation recovery의 외부 입력·wire·Close 원문 복구 계약은 변경하지 않는다.

1. 원래 설치 시 보존한 bootstrap SHA·directory pin·target/binding·journal 공개키를 검증한다.
   기존 `writer.lock`을 생성/교체하지 않고 열어 배타 lock을 획득한다. 원래 writer나 다른 복구자가
   lock을 보유하면 거절한다. lock 해제를 owner 사망/물리 반환으로 해석하지 않는다.
   원래 native 서명 key·binary·bundle·살아 있는 creator는 원문 복사에 필요 없다.
2. 기존 `boundary.sqlite3`만 read-only로 연다. 엄격한 schema/불변 trigger·canonical JSON·서명·
   연속 replay·원래 Close와 선택 capability의 fact를 검사한다. sidecar/hot transaction·변경된
   inode·내용·등록·session·native descriptor를 거절한다. fact가 없으면 새로 관측하지 않는다.
3. **source 자격을 읽기 전에** 최초 source 설치가 보존한 `source.json`의 private owner/mode/
   단일 link·원래 directory pin·canonical 원문·별도 보관한 initializer SHA를 검사한다. 원래
   source 등록과 fact policy를 대조하여 다른 목적지/등록/키/session으로 원문을 옮기지 않는다.
4. 같은 기존 `RuntimeReleaseSource`와 `ReleaseOutbox(create=False)`를 연다. 기존 outbox가
   선택한 S1 fact들의 exact prefix여야 한다. 없는 suffix만 원래 fact/시각 그대로 복사한다.
   앞선/충돌 원문을 덮거나 journal을 고치지 않는다. 응답 유실·재시작도 같은 원문 하나만 남긴다.
5. 명시적 `--flush`는 기존 현재 registration 검사·receipt 조회 후 재전송·ACK/quarantine을
   재사용한다. 모든 remote I/O 전후 원래 native/source 신원을 재검사한다. append는 이미
   S1에 있고 같은 outbox에 보존된 envelope만 허용한다. 원장/정산 UoW를 새로 호출하지 않는다.

## 운영 입력과 실패 처리

운영자가 설치 당시 보존한 신뢰 입력을 private config에 구성한다. profile은
`gpu-platform-runtime-release-raw-recovery/v1`이며 필드는 다음으로 닫혀 있다.

- `directory`, `bootstrap_sha256`: 원래 member의 보존된 설치 경로와 당시 신뢰 SHA.
- `capability`: `independent_deadline`, `launch_fence`, `physical_release` 중 하나.
- `session_id`: 해당 원래 issuer의 session. 새 session으로 바꾸지 않는다.
- `source_declaration_sha256`: 기존 FIRST initializer의 동명 반환 값. 현재 파일의 SHA를 새로
  채택하는 절차가 아니다. 역사적 source에 manifest가 없으면 임의로 만들어 복구하지 않는다.
- `source`: 원래 `source.json`의 전체 선언. token/key 값이 아니라 기존 private 자격 파일 참조다.

```sh
python -m gpu_platform_agent.runtime_release_recovery --input /PRIVATE/original-release-recovery.json
python -m gpu_platform_agent.runtime_release_recovery --input /PRIVATE/original-release-recovery.json --flush
```

첫 명령은 로컬 원문 복사만 하며 network를 호출하지 않는다. 두 번째는 같은 원래 source의 현재
전송 권한이 필요하다. 철회/키·목적지·bootstrap·원문 변경·source 상실은 중단/조사 사유다.
generic provider·caller fact/time·새 source·runtime 재실행·native owner 채택 입력은 없다.
fork는 상속 lock 전에 거절하며, 같은 복구 인스턴스의 thread 호출은 기존 RLock으로 직렬화한다.
복구 실패 때도 원래 journal/Gap/claim/Credit/Unknown을 보존한다. 비밀/원문을 CLI 오류에 출력하지 않는다.

## 검증 수준과 미완료 조건

고정 source1618·관련11파일 **429 수집/실행/통과·신규36**·실패/오류/skip0·경고3·
JUnit1373.44초다. 수집 목록과 JUnit ID exact·전후 SHA 일치·이전1615 SHA 불변이다.
signed bootstrap/S1·SQLite·writer lock·실제 abrupt writer 종료/새 CLI·API/새 /tmp PostgreSQL은
로컬 실제 구현을 사용한다. 중앙 commit 후 응답 유실·복구 인스턴스 재시작 뒤 receipt 조회로
ACK1·POST1회를 확인했고, 철회 뒤 거절·원장/사용 구간 count 불변을 확인했다. live writer·
32호출/8-thread 경쟁·fork·원문 conflict/ahead·잘못된 source·느린 remote I/O 중 신원 변경도 검사했다.
GPU/driver/kernel/end의 긍정 증명은 명시적 TEST다. 실제 GPU 반환/독립 authority 수용으로
합산하지 않는다. 전체 프로젝트 시험 수집/실행0이며 실제 pilot 배포/클러스터 조회0이다.

예비 기존 allocation3pass·신규33개32pass/1fail, 잘못된 TEST signer의 명시 중단(계획36/
JUnit error24), 다음35개34pass/1fail·API 진단1fail·보정2pass는 최종에 합산0이다.
첫 CLI 거절은 이전 fixture가 설치 정보를 메모리에서만 보충한 것이어서 TEST provisioning을
fact 이전 실제 서명 파일로 보존했다. 그 보정에서 allocation signer를 bootstrap signer로
잘못 사용한 예비는 확인 후 정확한 pytest만 중단했다. 관측 timeout 재시작이 아니다.
API 거절은 fixture의 원문 group/attempt가 기존 사용자 DB 실행에 연결되지 않은 것이어서
같은 기존 사용자 여정 fixture로 연결했다. 제품 validator·FK·ALL/반환 검사를 낮추지 않았다.
최종 시험 자식022/parent077·offline Go cache/새 build cache·새 /tmp fixture만 사용했다.
설계 링크/원본11 hash·OpenAPI·CRI proto·Ruff 검사/format·diff 공백·보호 경로 불변의
정적 검사7개도 통과했다. 경고3개는 기존 Starlette/httpx·anyio deprecation과 기존 fork 시험의
multi-threaded fork deprecation이며 제품 조건을 완화하거나 경고를 숨기지 않았다.

`committed_release_raw_recovered`와 ACK는 transport 상태일 뿐이다. allocation/deadline/fence/
physical/settlement/accounting/execution 검증 flag는 계속 false다. DB35·SQL001..062·uv.lock·
원본11·동결/native·역사 signed raw·민감 dump·Unknown180/oldGap을 보존한다.

다음 **P1-O3/R2**는 fact commit 전 owner 상실의 적격 독립 반환/복구, target shared/export/
deferred/DMA·원래 end/fence/전체 host FD-VMA와 같은 실제 user grant 전 capture→GPU/S1/raw/
archive/headACK/current다. 기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은
설치 P2 공식 offline/TLS/분리 역할/API·CLI·worker/복구→P3 runbook/RC·고정 source 전수로
이어간다. 마지막 수용 제품 source `b401f05373078344dc1640d1eb1176426221862b`/image0.616과
개발 v649를 구분한다. 이번 배포/실제 DB 접속/새 실제 GPU 수용0·첫 배포판은 미완료다.
