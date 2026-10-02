# offline image의 목표 manifest와 최신 Client 검증

2026-10-02 KST, 기준 `621fa2c`, 개발·로컬 후보 image v0.259/schema062다.
[증거](../evidence/release-target-manifest-image-v0259-2026-10-02.json)와 [현재 상태](status.md)를 따른다.
개발 호스트의 Python3.12.10이 image manifest에 들어가 실제 image3.12.14와 달라지는 오류를 실제 검사에서 확인했다.
기존 공식 manifest 명령에 목표 metadata를 명시하는 옵션을 추가하고, 최신 Client와 함께 새 amd64 후보를 offline
빌드·검증했다. 후보는 개발 호스트에만 있으며 실제 node 반입·제품 복구/rollout·GPU/정산·P2 수용이 아니다.

## 공식 manifest 계약

[`gpu-platform-deploy manifest`](../../packages/server/src/gpu_platform/entrypoints/deployment.py)는 기존 host
기본값과 wheel7 hash·`gpu-platform-wheel-set/v1` 출력 shape를 유지한다. `--target-python-version`과
`--target-architecture`를 함께 주면 선언한 Python3.12 patch와 x86_64/aarch64 metadata만 변경한다.
누락된 쌍, 잘못된 type·version·architecture·newline은 wheel 조회 전에 거절한다. wheel 파일·lock은 쓰지 않는다.

목표 metadata 선언은 wheel/의존성 호환성이나 실제 설치 증거가 아니다. 기존 deployment config의 실제 Python/
architecture 일치 검사와 exact image의 설치 payload·manifest·dependency 검증은 그대로다. aarch64 옵션이 있어도
arm64 image를 빌드/수용한 것으로 표시하지 않는다. 새 API·DB schema·회계기·권한 source는 없다.

다음은 새 private context의 wheel7을 빌드한 뒤 수행하는 공식 명령이다. 저장소의 개발 venv에 console wrapper가
없다면 같은 모듈 진입점을 쓴다. stdout에는 공개 hash와 선언한 metadata만 나온다.

```bash
umask 077
.venv/bin/python -m gpu_platform.entrypoints.deployment manifest \
  --wheel-dir NEW_PRIVATE_CONTEXT/wheels \
  --target-python-version 3.12.14 --target-architecture x86_64 \
  > NEW_PRIVATE_CONTEXT/release.json
```

[`update_release_pilot_runtime.py`](../../scripts/update_release_pilot_runtime.py)는 v0.259만 추가 허용한다.
current subject/UID/boot·Secret/전체 Deployment CAS·schema062/archive·비자격 자료·응답 유실 재개와 멱등성은 유지한다.
v0.257/v0.258·임의/newline 버전은 거절한다. allowlist는 rollout 승인이나 반입 증거가 아니다.

## 실제 로컬 image와 설치물

기존 [공식 Containerfile](../../deploy/pilot-runtime/Containerfile), cached base와 local uv cache를 재사용한다.
최종 config ID는 `sha256:a0f36585264bdceabf6be37ae3d7d140831980a301882de601d54511e2bc8340`, tag는
`gpu-platform-pilot-runtime:local-v0259`다. base ID `sha256:4b9fbd375c372df0c2f221fb0dcf65c8b346acf9ed57cfd77d006dbe30c8b7eb`와
기존 v0.254 tag/ID는 전후 같다. base14 layer가 최종17 layer의 exact prefix이고 RepoDigests=[]다.
local config ID를 registry manifest digest로 표시하지 않는다. 최초 실패 후보/tag도 보존한다.

image revision label은 `621fa2c82e6821efa312c611abf5eb9df0fcb6c9+worktree`다. 이는 빌드 기준과 작업 소스 표시이며
커밋된 payload라고 주장하지 않는다. 증거의4개 source SHA와 source/wheel/설치512 payload pin으로 실제 검증한 소스를
고정한다. 최종 관련 시험 전후 pin은 같다. uv.lock은 변경하지 않았다.

network-none/pull-false 빌드 뒤 공식 exact image 검사에서 wheel7·source/설치512·manifest·dependency31·pip25.0.1·
pip check·CLI25와 NRI import2단계를 통과했다. probe는 non-root10001:10001/read-only/cap-drop ALL/
no-new-privileges/host-mount0/network-none이다. fresh offline venv·third-party 파일 전체 hash·취약점/license 재수용은 아니다.

같은 image의 설치 Client/공식 CLI를 native loopback TLS에서도 검사했다. 새 CA 성공·foreign CA 거절 전 HTTP0,
redirect5종 GET5/POST10의 거절·시도당 요청1·같은 caller key·CLI302 exit5를 확인했다. fixture HTTP는 총17개이며
redirect 목적지 요청0이다.8MiB private tmpfs에 합성 cert/key/token만 만들고 종료했다. API 응답은 합성이므로 실제
pilot trust/custody·제품 API·GPU 정산 수용으로 표시하지 않는다. probe는 사용자 운영 절차의 새 의존성이 아니다.

tar282,830,336/gzip120,615,842bytes를 새 private `/tmp/gp259.M4706S`에 export했다. saved manifest/tag/config ID·
SHA와 gzip→tar roundtrip을 대조했으며 파일0600·기존128MiB compressed 한도를 유지한다.
TLS listener·download·containerd import·실제 CPU smoke·제품 rollout은 이번에 시작하지 않았다.

## 실패와 시험

처음 `.venv/bin/gpu-platform-deploy`는 wrapper가 없어 exit127이었다. 공식 모듈 진입점으로 생성한 host-default
manifest3.12.10은 실제 image3.12.14와 달라 exact 검사 exit1로 거절됐다. 실패 image
`sha256:4c29733e60a26fcdbb9ad2d73a296a2b3acef00171da0874ef4720d7882f1429`와 context를 보존한다.
수작업 JSON 수정 대신 공식 target 옵션을 구현하고 별도 최종 tag로 다시 빌드했다. 명시 base가 필요한
InvalidDefaultArgInFrom 경고1은 남지만 제공한 cached base 빌드는 성공했다.

신규29건은 target manifest19와 v0.259 rollout10이다. host 기본값·명시 metadata·hash 보존/반복·쓰기0·부분/잘못된
입력의 I/O 전 거절·공식 CLI, schema/archive/비자격 보존·응답 유실/재개·foreign 마지막 target·쓰기 사이 subject/
boot/namespace drift·미검토/newline 버전을 검사한다. 기존 설치/Client TLS/API CLI/worker 실패·재시작 회귀도 포함한다.
Kubernetes는 합성 runner, DB는 새 `/tmp` PostgreSQL, 사용자 실행은 기존 local fake runtime이다.

최종9파일229/229·117.89초·exit0·실패/오류/건너뜀0·경고2다. 전체5,693 수집만1.36초이며 전수 실행은 아니다.
초기51/19/209통과는 중복이며 최종 합계에 더하지 않는다. 초기 관련 집합 실행 도중 후속 manifest 변경이 있었으므로
최신 안정 소스의 최종 결과로 쓰지 않는다. Ruff/format837·제품 mypy439·변경script scoped1·compileall·OpenAPI/두 proto는
통과했다. 최초 SDK path 오타와 formatter check 실패는 최종 성공과 구분한다.

## 미완료 조건과 다음 필수 작업

이번 실제 cluster/제품 DB·Secret/API CA/trust·PVC·host/Operator·GPU·Unknown 변경0이다. SQL/lock63·동결45·원본11과
보존35DB·보호 source/key/노드 original outbox를 유지한다. 마지막 실제 node image v0.254·제품 GET v0.244는 이력이며
이번 현재 건강 확인이 아니다. 자격/API CA·전체 client trust/custody 복구와 별도 archive 변경 승인은 계속 대기다.

다음 독립 실행은 fresh target/subject/access/disk/helper 확인 뒤 **이미 승인된 최신 image TLS-ACK 반입→독립 node
ref/content→GPU0/hostPath0 CPU smoke→known UID 정리**다. 완료한 v0.254 반입을 다시 완료로 세지 않는다.
actual 자격 복구 승인이 있으면 공식 operator의 회전·옛 자격 거절/TLS/DB5역할·전체 client custody·제품 복귀를 수용하고
같은 최종 image/manifest로 current CAS rollout을 진행한다. 별도 승인 뒤 영속 archive·same-store 재시작·실제 node ACK/
전체 user currentness를 수용한다. 이어 O3 독립 producer/profile 영향/원복 검토·같은 실행의 비영 정산·지원 GPU 두 rank,
같은 설치 P2 사용자 여정·P3 배포/복구·고정 RC 전체 회귀가 남는다. 첫 배포판은 미완료다.
