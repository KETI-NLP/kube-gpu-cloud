# v0.290 노드 custody 복원과 설치 검사

2026-10-05 KST, 기준 `5d48f79`. [기존 handler](runtime-handler-v0289.md)의 원래 key·target·native pin·OS plan·
source 정책을 보존/복원하는 로컬 구현이다. [검증 기록](../evidence/runtime-bootstrap-v0290-2026-10-05.json)을 함께 읽는다.
실제 allocation producer, host 실행기 배포, CRI 연결이나 GPU 수용이 완료됐다는 문서가 아니다.

## 보존과 복원 계약

`runtime_bootstrap.retain(handler, key_file=...)`는 이미 provision된 handler와 기존 journal의 lease 아래에서
`runtime-bootstrap.json` 한 파일만 보존한다. 원래 private owner raw32 key를 기존 journal key의 public key와 대조한다.
새 key·journal·directory·SQL·회계기를 만들지 않는다. 비밀 없는 descriptor에 별도 domain으로 원래 key가 서명한다.
서명은 설치 신원만 검증하며 allocation/fence/물리 반환 권한을 부여하지 않는다.

원래 journal directory device/inode/owner/mode와 live writer.lock inode를 대조한다. target 전체·native binary SHA·
root/bundle의 원래 DirectoryPin·production plan SHA·head registration/session/max_age를 보존한다. temporary 파일 fsync→
no-overwrite link 공개→directory fsync를 사용한다. 같은 bytes만 재시도하며 다른 경로/정책은 덮어쓰지 않는다.
installer는 반환된 bootstrap SHA를 별도 신뢰하는 설치 Receipt에 보존해야 한다. 변경된 descriptor를 다시 hash해 그 값을
승인하는 방식은 원래 설치 pin을 대체하지 못한다.

`restore(directory, expected_sha256, current_reader=..., head_reader=...)`는 원래 SHA·canonical/unique JSON·서명·key·
경로/pin을 검증하고 기존 RuntimeDispatchAuthority/RuntimeHandler를 `create=False`로 연다. native pin을 새로 capture하지
않는다. 신뢰하는 node provisioner가 current provider를 주입해야 하며 사용자 JSON/fixture flags를 읽는 기본 positive
provider는 없다. head 정책도 정확히 같아야 한다. 기존 OS→source→provider→clock·권한 재검사·intent-before-effect·
Known 무효과/Unresolved 무재실행을 재사용한다.

source 단절 때 명시적 `recovery_only=True`는 head 없이 Known/Unresolved·owned Kill/Delete/fresh State를 복원하지만
모든 새 Create/Start는 거절한다. 복원만으로 unit/native 효과를 일으키지 않는다. wrong OS plan 등 복원 실패 때 새 authority를
닫아 원래 소유자에게 lock을 반환한다.

## 검사 CLI와 시험

설치된 다음 명령은 원래 lock으로 signed 이력·sequence/Known/Unresolved만 검증한다.

```sh
gpu-platform-runtime-custody check \
  --directory ORIGINAL_PRIVATE_JOURNAL_DIRECTORY \
  --bootstrap-sha256 ORIGINAL_INSTALL_RECEIPT_SHA256
```

live owner가 있으면 거절하고 재시작/lock 탈취를 하지 않는다. caller argv/provider import·비밀·private exception을 받거나
출력하지 않는다. execution/physical release/settlement projection은 false이고 검사 성공은 현재 실행 승인이 아니다.

신규36·기존 설치57의 focused93 수집/실행/통과를 확인했다. 실제 ELF transport fixture·32경쟁·별도 process lock·원래
key/target/journal 재개·응답 유실·권한 철회5종·source 정책 변경3종·key 유실/교체/공개/hardlink/symlink·descriptor 변조·
directory 교체·fsync 실패·누락 파일 무재생성·OS plan 실패 후 lock 반환을 검증한다. positive currentness/OS는 시험용이다.
native pin 손실은 효과가 없어도 기존 intent를 남겨 sequence7/Unresolved로 보존한다. 이를 sequence6으로 기대한 중간
assertion2개를 보정했으며 경계는 완화하지 않았다. sandbox owner 매핑·launcher/import/build cache 문제와 중간 통과 수는
최종 집계에 합산하지 않는다.

network 없는 제품 wheel7 빌드·source/wheel payload524 대조와 기존 lock-bound 의존성31/제품7의 새 venv 완전 offline 설치를
수용했다. module7·console26·dependency check를 확인했다. scripts·설치 verifier·metadata 계약을 함께 갱신했다.
schema062·SQL001..062·uv.lock은 유지한다. 최종 관련29파일 수집/실행/통과1,211/1,211/1,211·336.34초·실패/오류/건너뜀0·
경고2다. 전체6,934는1.53초 수집만이다. Ruff/format4·mypy1·SQL/lock63·원본11·동결45·원래 capture/raw·기존 journal 계약을
대조했고 잔여 시험/fixture PG/native process는0이다. focused/중간 결과를 최종에 합산하지 않는다.

## 장애 보존과 다음 티켓

key/descriptor/DB 손실·directory 교체를 자동 생성·새 source/tenant로 우회하지 않는다. publish 결과 불명은 원래 bytes를
대조한다. 강제 종료가 link 공개와 temporary unlink 사이에 걸리면 hardlink를 보존하며 검사 거절을 자동 재생성으로
해석하지 않는다. 원래 pin과 정확한 잔여 파일을 확인한 운영 복구가 필요하다. 실제 cluster/host/unit/GPU/Secret/managed DB/
중앙 정산·Unknown 변경0이다.

다음 P1-O3는 실제 device custody/current provider와 API/worker/CRI 실행에 bootstrap을 연결한 scoped node handler 배포다.
exact child0700/key0600·원래 artifact/SHA·system-manager/native mount와 주체·rollback/타 workload 영향을 기존 pilot 승인에
대조하고 같은 읽기/승인은 반복하지 않는다. 이어 실제 장애/clock·GPU 우회/전체 generation/thread 반환·같은 LWS 기존 중앙
비영 정산·지원 GPU 다중 노드·동일 offline 설치 P2/P3·고정 전체 RC다. 검사 CLI나 CPU/합성 증거로 첫 배포판을 수용하지 않는다.
