# v0.653 — 원래 서명 S1·현재 중앙 권한의 보존 capture 읽기

기준 `f79b22f` / schema062. [증거](../evidence/original-capture-read-recovery-v0653-2026-10-16.json).
P1-O3/R2의 보존 receipt 소비 경로를 기존 원문 복구와 연결한다.
**진단용 읽기이며 관측 연속성·독립 GPU 반환·정산·첫 배포판 수용은 아니다.**

## 구현·공식 입력

`packages/agent/src/gpu_platform_agent/runtime_target_capture_recovery.py`의
`RuntimeTargetCaptureRecovery`와 같은 모듈 CLI를 제공한다. 기존
`_OriginalRawJournal`의 bootstrap 서명/별도 보관 hash·directory/file 신원·원래 writer.lock
독점 flock·read-only SQLite/S1 전체 replay를 재사용한다. lock을 얻지 못하면 자격이나
kernel 객체를 열기 전에 거절한다. 이는 협력하는 writer 배제이지 원래 PID의 사망 증거는 아니다.

```sh
python -B -m gpu_platform_agent.runtime_target_capture_recovery --input /승인된/비공개/capture-read.json
```

입력은 다음 닫힌 shape다. 아래는 형식 설명이며 실행할 자격/경로/해시가 아니다.

```json
{
  "profile": "gpu-platform-original-target-capture-read/v1",
  "directory": "/원래/S1/디렉터리",
  "bootstrap_sha256": "별도로 보관한 원래 bootstrap SHA256",
  "permission": {
    "server": "https://원래-승인된-제품-origin",
    "token_file": "/현재/운영자/자격파일",
    "ca_file": "/승인된/CA파일",
    "ca_sha256": "CA SHA256"
  }
}
```

HTTPS는 pinned CA가 필수이며 기존 고정 주소 TLS transport의 선택 `connect_address`를
지원한다. HTTP는 기존 transport 계약의 loopback 시험만 허용한다. source ingest 자격이 아니라
현재 제품 운영자 자격을 사용한다. 자격을 JSON 값/명령행에 넣거나 stdout/commit으로 남기지 않는다.

원래 signed managed GPU bootstrap의 GPUSpec/program·native installation metadata·worker peer·
target/custody/plan·원래 중앙 origin/kind/reference를 교차 검사한다. origin/ref/peer 및
Start(pins필수)→PinIntent→완전 Pins→Ready(hash), 미종료 capture 검사는 자격 읽기 전에 한다.
pin 목적지/token/declaration/객체는 검증된 S1에서만 가져오고 입력으로 받지 않는다.
native installation은 기록의 구조/관계만 해석하며 원래 실행파일·bundle·private key를 읽거나
`bootstrap.load`로 원래 runtime/프로세스를 재구성하지 않는다.

기존 `RuntimePermissionRemote`의 nonce/요청 hash/현재 permission+ownership/false ceiling/
시간 한도를 그대로 재사용한다. 매 kernel I/O 전후에 원래 신원과 현재 `state/Owned` 권한을
재검사한다. 캐시된 허용·새 grant·진단 자체의 정산 권위는 없다. 읽는 동안 바뀐 DB를 다시
replay해서 채택하지 않는다. 첫 완전 replay 뒤 독점 원래 lock과 원래 bootstrap 및 DB의
inode/mode/size/mtime/ctime 불변을 계속 검사하며 hot journal/WAL/SHM은 거절한다.

기존 `OriginalTargetTracePins.restore`를 통해 exact boot/cgroup namespace·기록된 pin inode/
map/program/link ID/tag/관계·누락0을 검사한다. map은 `BPF_F_RDONLY`로 열고 count만 읽는다.
주소·포인터·TGID를 출력하거나 map을 수정하지 않는다. 결과는 원래 S1 head/sequence와 capture/
Pins hash·count를 제공하지만 `continuity_verified`, `all_target_GPU_resources_proven`,
allocation/deadline/release/physical/accounting/settlement/execution 비트는 모두 false다.
새 관측시각/서명/fact·source/key/session/journal/원장·Credit 경로를 만들지 않는다.

## 경쟁·실패·정리

동일 인스턴스의 sample은 mutex로 직렬화한다. 후보 FD callback은 같은 읽기 thread에서만
허용하며 내부 retained lock에서 상위 mutex를 얻지 않아 잠금 역전을 만들지 않는다.
fork는 상속 lock 이전에 거절한다. competing reader는 원래 flock을 빼앗을 수 없다.
부분 GET/권한 철회·응답 유실/취소·pin/원문 교체는 후보 자기 FD만 닫고 원래 pin/S1/Unknown을
유지한다. close 실패는 sticky 오류이며 원래 writer lock은 finally에서 해제한다.
CLI는 정리까지 성공한 뒤에만 출력하고 실패 문구는 고정해 내부 오류의 자격/경로 유출을 막는다.
원래 signed terminal capture를 새 관측으로 부활시키지 않는다.

## 실제 환경·효과 경계

이번 SSH 읽기 전용 조회는 Spark boot `740756ad-e5bb-4547-8f43-85c3dba85604`,
커널 `7.0.0-1019-nvidia`, GB10/driver `580.178.04`, RKE2 active를 확인했다.
Rancher cluster UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`와 실제 **Node3개**의 Ready를
확인했다. 과거 문서의 `Ready4` 표현을 네 Node 수로 해석하지 않는다.
OS 재부팅/스케줄링 복구는 이미 수용된 이력이며 다시 OS 교체를 요구하지 않는다.

`/sys/fs/bpf`는 이미 bpf/rw이고 root 소유 mode1700이다. 이는 port가 요구하는 기존 private
목적지 exact0700과 같지 않다. 전역 bpffs root를 chmod하거나 새 디렉터리/mount/pin을 만들지
않았다. 실제 pin 전 목적지/helper/현재 권한·기존 승인과 write 영향의 대조는 남는다.
이번 host/RBAC/mount/OS/firmware/배포/운영 DB/Unknown·Credit 변경0이다.

## 검증·미완료 조건

최종 관련6파일 **212 수집/212 실행/212 통과·신규31**·경고2·실패/오류/skip0다.
JUnit 1585.707초·수집/JUnit exact·source1626 전후 SHA 일치·기존1623 SHA 불변이다.
예비23pass와 초기 sandbox/setup·TEST assertion 실패는 별도 기록하며 합산하지 않는다.
전체 프로젝트 수집/실행0이다. 실제 GPU/pin/owner 상실·반환/정산 시험과 구분한다.
설계 링크·원본11 hash/OpenAPI/CRI proto/Ruff/format/diff/보호 경로 불변의 정적 검사7개도 통과했다.

최종 수집/실행/통과 수와 source manifest는 연결된 증거를 기준으로 한다. 새 시험의 서명 S1,
원래 lock/파일/FD/thread·CLI는 실제 로컬 구현이며 GPU/BPF/bpffs·central 양성은 TEST다.
별도 기존 중앙 권한 API/원문 복구 회귀는 새 `/tmp` PostgreSQL fixture를 사용한다.
보존35DB·SQL001..062·uv.lock·원본11·동결 자료/역사 서명 원문·민감 dump를 보존한다.

다음 **P1-O3/R2**: 실제 원래 객체 pin과 FD owner 상실 **후** 새 자기 RM/빈 UVM 생성·종료의
양성 대조를 포함한 수명 검증, 적격 종료를 확인한 알려진 pin 정리와 전향적 복구/독립 fact
연결이다. 단지 pin이 존재하거나 count/누락이 변하지 않는다는 이유로 연속성을 선언하지 않는다.
기존 Gap·ALL/end/fence/완전 host FD-VMA·shared/export/deferred/DMA 경계는 유지한다.

동일 실제 사용자 GPU/S1/raw/archive/headACK/current→기존 중앙 비영 정산·다중노드 학습/추론·
진척/ETA·중지/drain→같은 설치 P2 공식 offline/TLS/분리 역할/API·CLI·worker/복구→P3 운영/
장애·복구/RC·고정 source 전체 회귀는 남는다. 새 source로 oldGap을 소급 증명하거나 Unknown180을
임의 해제하지 않는다. 마지막 실제 수용 제품은 source `b401f05`/image0.616이며 개발653과 구분한다.
