# v0.829 후속 — 원래 outbox의 보존·독립 재검증

2026-10-23. 기준 `cf78cd8` / schema064. [archive 복구 검사](restore-observation-archive-audit.md)의
다음 P3-V2 단계다. [검증](../evidence/observation-outbox-custody-2026-10-23.json)은 실제 노드 내부 검사,
로컬 합성 복사·재검증과 **실행되지 않은 실제 반출**을 구분한다.

## 현재 실제 원문과 계보

현재 cluster/주체 `user-25cp2`, product580·과거 product235/system namespace UID, workstation1 UID/boot·Ready와
기존 toolkit DaemonSet/helper UID·image/container·restart1, RO host-root mount와 현재 exec 권한을 확인했다.
기존 helper/호스트 Python만 사용했고 신규 observer/Pod·RBAC·host 설정·mount·GPU 변경은 없다.

원래 source `36538c09-0b09-4b98-8331-0a7a1e5b9255`의 source/key-reference/registration/outbox inode·owner10001·
private mode와 SQLite sidecar 부재를 확인했다. **private.key는 lstat만 했고 내용을 읽거나 내보내지 않았다.**
노드 안에서 기존 `inspect_retained_outbox`로 서명·등록·연속 head·ACK receipt를 검증했고,
원문16/ACK16/archive witness 개수16·DB SHA
`38f50348d886fc60c91743c93fdf2bb9f42c0de17febf6150072fdba1c56faaf`는 과거 수용 값과 같았다.
원래 session `82757bc8-19ff-4b40-adfe-989be38c3e30`의 마지막 **Gap/LocalClose**도 보존됐다.
노드 밖에는 카운터·기존 digest·고정 bool만 반환했으며 raw/envelope/key bytes 반출0이다.

이 source는 [과거235 relay](observation-node-relay-actual-v0275.md) 계보다. 현재580/064 사본의 관측0행을
채우거나 새 사용자 LWS 실행으로 옮기지 않았다. 현재 중앙 등록·키/epoch·철회·archive body 의미를 재수용한 것도
아니다. witness는 이번에 개수만 대조했다. 서명/ACK·같은 파일 digest는 연속 관측·현재 writer 부재·물리 반환/fence가 아니다.

## 실제 반출은 차단됐고 우회하지 않았다

source의 registration871 bytes와 outbox81,920 bytes를
`/tmp/gp-pilot-backup.DvNr1xk7/current062-capture/source365-custody-cf78cd8` 아래0700/0600으로 보존하는 명령은
자동 안전 검토에서 **구체 payload·목적지에 대한 신뢰 가능한 명시 승인 부재**로 거절됐다. 기존 DB 백업 승인을
원문·ACK 이력의 반출 승인으로 확대하지 않았다. 명령 프로세스는 생성되지 않았고 목적지도 생성되지 않았다.
다른 경로/도구로 원문을 반출하지 않았으며 허용된 노드 내부 읽기 검사와 로컬 구현·시험만 계속했다.
관측 원문·ACK에는 workload/cluster 식별 정보가 포함될 수 있어 승인 범위를 확인해야 한다.
private key·bearer·원래 DB/GPU/Unknown 변경은 요청 범위에 포함하지 않는다.

## 독립적으로 완료한 로컬 CLI

`gpu_platform_agent.observation_outbox_backup`의 `capture|verify`는 기존 읽기 전용 outbox 검증기를 재사용한다.
새 SQLite schema/source/key/서명·회계기·네트워크 전송·ACK 쓰기·constructor 초기화를 만들지 않는다.

```bash
python -m gpu_platform_agent.observation_outbox_backup capture \
  --source /PRIVATE/original-outbox --registration /PRIVATE/registration.json \
  --registration-sha256 REVIEWED_REGISTRATION_SHA --outbox-sha256 REVIEWED_OUTBOX_SHA \
  --expected-uid SOURCE_OWNER_UID --output /PRIVATE/new-custody-copy
python -m gpu_platform_agent.observation_outbox_backup verify \
  --directory /PRIVATE/new-custody-copy --receipt-sha256 RECORDED_RECEIPT_SHA
```

이 명령은 **명시된 로컬 파일**만 다룬다. 원격/민감 반출 승인을 대신하지 않는다. 사전 hash·서명/ACK 검사 뒤
registration과 최대128MiB의 고정 `observation.sqlite`만 새 private directory에 O_EXCL/fsync로 저장한다.
원래 inode/mode/size/mtime/ctime와 signed head·ACK가 전후 같아야 한다. source 내부/상위로의 output 겹침·symlink/
hardlink·sidecar·FIFO·input 변경을 거절한다. FIFO 교체도 NONBLOCK open 뒤 regular-file 검사로 거절한다.
기존 서명/등록/head/ACK 검사와 source 전후 비교·사본 재검증 뒤 마지막 canonical receipt를 만든다.

원문을 재서명하거나 Gap을 Close로 바꾸지 않는다. public key의 fingerprint 참조만 남기며 비밀 키 파일은 입력도
출력도 아니다. 실패/exit73 뒤 partial directory는 보존하고 재시도는 이를 채택/덮지 않고 새 output을 요구한다.
독립 `verify`는 원래 source·키·network 없이 같은 사본을 검사한다. 이 receipt는 서명된 독립 운영 출처가 아니며
writer quiescence·현재 등록·DB 계보 결합·private key 복구·공동 복구·GPU/정산·activation/issuance/dispatch/
Unknown-release/support는 모두 false다. byte 검사와 장기/off-host custody·RPO/RTO를 혼동하지 않는다.

## 검증·보존·배포 구분

새 TEST22는 Gap·ACK 보존/원래 파일 불변, 독립 inode와 키 없는 새 CLI process,4경쟁자 한 복사, ENOSPC/fsync/
source drift·변조/sidecar/hardlink·입력 거절, source/output 겹침·FIFO 교체, 실제 child exit73/partial 거절/새 capture를
시험했다. canonical receipt의 false/0·정수/float 타입 교체도 새 digest를 제공해도 거절한다.
서명·원문·ACK는 합성 fixture이며 실제 노드 반출 성공으로 세지 않는다.

최신 관련6파일 **179수집/179 call/179통과**(신규22/기존157),537phase·JUnit153.226초·실패/오류/skip0·경고2·
원래 pytest/driver exit0·source4013 동일·새 `/tmp/gsc-test.9KQ06nXC` PG pidfile0다. 전체 수집/실행0이다.
초기 bytes를 SQLite text 전용 decoder에 넘긴 후보2통과/14실패는 strict bytes decoder로 보정했다. 중간17통과도
이전177 및 최종179에 합산하지 않았다. 최종 검토의 객체 동등성 대신 canonical bytes 비교 보정 뒤179를 다시 실행했다.
기존 retained decoder/schema/안전 조건을 완화하지 않았다.

최신 private 감사 `/tmp/gp-source-custody.Ifw1LflE/audit-strict-result.json`은115자료,
SHA `641f1735c394c109f103dce1b607a92b75d52678cc5f29583e357b701dc34eee`다.
이전89자료 감사와 직전29/외부6을 hash 대조했다. Ruff/format2·mypy1·설계268요구/원본11hash/7412링크·
OpenAPI `--check`·diff의 여섯 정적 검사는 exit0다.
생산1/TEST1 추가이며 SQL001..064·uv.lock·원본11·동결·역사 signed raw·DB35는 보존한다.
wheel/image·배포 변경0이며 실제 image85c34049/host 설치에는 새 CLI가 들어 있지 않다.

## 다음 개발·시험

명시 반출 승인 뒤 같은 원래 source/현재 helper/권한과 원문 hash를 다시 대조하고, 승인 목적지에서 독립 custody
capture/verify를 실제 수용한다. 그 뒤 **해당 과거235 DB 계보**와 archive·최신 epoch/철회/미결 명령을 공동 복구한다.
현재580의 빈 관측 DB나 새로운 source로 대신하지 않는다. P1 적격 원래 복구 또는 구체 위험 분리→같은 사용자
LWS/GPU 비영 중앙 정산·다중노드/P2 live 여정, 검토 공급·P3 동시/in-flight·운영 자격/custody/RPO-RTO·최종 전수/RC는
여전히 필요하다. 이미 완료한 ACK/재시작을 새 수용으로 반복하지 않으며 **첫 배포판 미완료**다.
