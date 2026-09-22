# S1 outbox CLI registration 입력 경계 — v0.156

2026-09-22 KST, 기반 `12a1398`, schema057. [검증 JSON](../evidence/nri-s1-outbox-registration-boundary-2026-09-22.json)을 따른다.
v0.153은 보존 SQLite 행과 중앙 head/receipt를 엄격히 해석했으나, 별도
`observation_outbox` CLI의 `--registration`은 일반 `json.loads(read_text())`였다.
원격 ACK와 재시작 검사에 쓰이는 source 신원인 만큼, 같은 엄격한 입력 경계가 필요하다.

CLI는 outbox를 열기 전에 registration 파일을 `O_NOFOLLOW`·비차단 descriptor로
열어 현재 실행 UID 소유의 단일 regular file·owner-only mode·1~32,768바이트인지
검사한다. 제한된 바이트를 UTF-8, 중복 필드 없음, 유한 숫자 조건으로 해석하고
기존 `registration()` 계약을 통과해야만 `ObservationOutbox`를 생성한다. symlink,
hardlink, directory/FIFO, group-readable, 중복 키, NaN/overflow, 깨진 UTF-8/JSON,
과대 파일은 outbox 생성 전 실패한다. 기존 `scope` 비교·immutable batch/ACK·
조회 후 재전송 순서와 중앙 usage/release·원장·Credit은 변경하지 않았다.

두 관련 outbox/archival 파일 61건과 S1 canary·review/image·ingest/archive
다섯 파일 99건은 새 `/tmp` PostgreSQL fixture에서 각각 통과했다. 최종 FIFO·
directory 음성 사례를 추가한 뒤 61건을 다시 실행했다. 전체 4,402건은 수집만
확인했고 이 버전에서 전수 실행하지 않았다. 현재 셸 kubeconfig는 고정 `local`
대신 별도 H200 context뿐이라 실제 target GET/설치·NRI socket·GPU·managed DB에
접촉하지 않았다. 이 검사는 source identity의 파일/JSON 경계이지 현재 등록
authority, 독립 allocation/fence, 물리 반환이나 정산의 증명이 아니다.

기존 v0.154 로컬 이미지는 변경 전 `observation_outbox.py` 해시를 포함한다.
이번 코드의 해시와 다르므로 새 CLI 경계를 그 이미지에서 실행됐다고 주장하지 않는다.
다음 필수 단계는 현재 소스 이미지를 잠금 재료로 다시 빌드·독립 재스캔하고,
승인 범위가 명시된 격리 pilot host·managed DB·registry의 공급망/PSA/RBAC/host
영향을 대조한 뒤 S1 canary와 실제 P1-O3/V1/V2를 수용하는 것이다.
