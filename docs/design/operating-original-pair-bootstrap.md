# 원래 양 노드 시작 입력과 현재 관측 이미지 연결

기준 `9b2f3d70` / v0.829 후속 / schema066.
[검증](../evidence/operating-original-pair-bootstrap-2026-10-31.json).
이번 수용은 **양 노드 bootstrap 전송의 로컬 구현과 실제 Spark 관측 이미지 갱신·CPU smoke**다.
실제 원래 native controller·GPU/LWS/사용자 TLS·독립 반환·정산 및 첫 배포판 수용은 아니다.

## 시작 대기를 직렬화하지 않음

직전 실제 cache 재검사는 workstation1 약445.7초, Spark 약199.1초였다.
한쪽의 준비 완료까지 기다린 뒤 다른 쪽에 첫 입력을 보내면 두 시간이 누적되어
기존 단기 실행 자격600초를 넘길 수 있다. 이는 측정된 cache 비용에 근거한 위험이며,
이번에 실제 native 시작이나 자격 만료 실패를 발생시켰다는 뜻은 아니다.

`OriginalInstallerStartup.validate_packet`은 기존 `send`의 동일 loader/code/SHA·node/boot·
namespace/attempt/executor·stage 정책 검사를 쓰기 없이 재사용한다.
권한/현재성 수용이나 자격 소비를 대신하지 않는다. `send`의 현재 권한 callback은 그대로다.

`FirstPilotDriver.bootstrap_pair_once`는 같은 부모/thread의 원래 startup2개를 대상으로 한다.
두 불변 packet을 먼저 만들고 모두 검증한 뒤 같은 observer/capacity preflight를 호출하고
callback 중 정책 변경도 다시 검사한다. 내구 pair intent와 시도 소모를 첫 전송 전에 기록하고,
한 노드의 ready를 기다리지 않고 양쪽에 순서대로 전송한다. 별도 부모/thread·재구성 FD는 없다.
각 pipe write 자체는 기존 bounded/nonblocking 전송이며 원자적 양 노드 트랜잭션이라고 하지 않는다.

부분 전송·write 불확실성·늦거나 조각난 응답은 같은 원래 child/pipe와 pending buffer로 관찰한다.
pair 자동 재전송·새 child 채택·timeout 종료·자동 중앙 예약/환불은 없다.
실제 central admission은 두 원래 startup 확인 이후 기존 순서를 유지한다.
기존 단일 `bootstrap_once` 호환 경로와30초/60초·기존600초 자격 정책은 완화하지 않았다.

## 실제 이미지 불일치와 수정 범위

같은 cluster/node/helper UID·boot·pilot를 확인하고 기존 containerd ref/manifest/config/layer의
SHA와 관측 관련32모듈을 읽기 전용·메모리에서 비교했다. rootfs 추출·lease·컨테이너 생성은 없다.

- workstation1 기존 operating 이미지:32/32 일치. 재빌드/import하지 않았다.
- Spark 기존 `local-v0604-arm64`:28/32 일치.
  `observation_outbox.py`, `nri_s1_install_journal.py`, `nri_s1_pilot_delete_journal.py`가 다르고
  `observation_outbox_backup.py`가 없다. 오래된 outbox 보호 수정이 빠진 채로 실행하지 않는다.

기존933 제품 wheel7개 묶음을 검증하고 그중 관측용4개와 원래 capsule의 동결 ARM 의존성,
같은 `uv.lock`을 재사용했다. 관측 전용 이미지의 제품 payload는552파일이다.
제품933 자체나 Go/native 설치는 재빌드하지 않았다.

기존 Python base의 manifest digest는 `739ba32a…1ed163`으로 고정했다.
옛 tar를 찾지 못해 같은 digest를 익명 공개 registry에서 OCI directory로 취득했다.
이는 builder 밖의 취득 단계이며 완전 offline builder가 registry를 호출한 것은 아니다.
공개 builder에 명시적 `--base-layout` 경로를 추가해 같은 root manifest/config/layer SHA·
선언 크기·폐쇄된 파일 집합·arm64 전체 rootfs를 검증하고 deterministic tar로 인코딩한다.
외부 annotation을 복사하지 않으며 symlink/hardlink/추가 파일/변조/기존 출력 덮어쓰기를 거절한다.

기존 `--base`의 tar SHA `c71aac96…8aed`/47,185,920 bytes 검사는 그대로다.
새 인코딩 tar SHA `d762fc3e…9b48`는 다르며 옛 tar SHA와 같다고 하지 않는다.
실패한 legacy 준비에서 자동 fallback하지 않는다. 엄격한 `opened` 경로 검사도 유지한다.

## 실제 Spark 단회 수용과 정리

새 ref는 `docker.io/library/gpu-platform-nri-observer:local-v0829-933-ceaac8780d3a-arm64`,
config ID는 `sha256:2c01aa3117bc0e260d91e3fff2f9d612b60e4ac5d8e8530e07a4265e53ad23f8`다.
raw OCI93,245,440 bytes / gzip62,140,113 bytes를 원래 secure import/lifecycle로 처리했다.
현재 권한/UID/boot·ref 부재·고정 source/destination·server dry-run4개를 먼저 확인했다.

TLS `10.1.92.1:18766`→Spark `.13/32`에만 전달하고 server 원래 Popen exit0·내구 ACK·
import Pod `872efd0e-d908-4f8a-8ae4-b56bf363e67c`의 Succeeded/exit0/restart0·
현재 node ref/content를 공식 verifier로 확인했다. Secret은 짧은 artifact 전송 자격이며
기존 관리 자격 파일을 복사하거나 source/OIDC 키를 바꾼 것이 아니다.

기존 격리 trial namespace의 CPU smoke Pod `146799b5-4373-45a5-a6ea-cf7f3a43bc4c`도
원래 UID·정확한 config ID·marker·exit0/restart0으로 통과했다.
hostPath/GPU/관리 token이 없는 CPU 시험이다. 그 뒤 새 Spark 이미지도32/32모듈 일치를 확인했다.
import 임시4객체와 smoke1Pod는 원래 UID 조건부 DELETE·부재 확인으로 정리했다.
이는 임시 API 객체 정리이지 GPU 물리 반환이나 fence 증거가 아니다.

기존 Spark 이미지·W1 이미지·제품 설치·source/원문/키·DB/PVC·Unknown/Credit·
system/tenant quota와 원래 Failed Pod는 보존했다. 현재 pilot metadata·node/helper/boot는 같고
system quota spec은 그대로/used0다. NRI socket 접속·관측 session/publisher 생성·native/GPU/LWS/
사용자 TLS/중앙 정산 시도0, driver/reset/reboot/Rancher/RBAC 변경0이다.

## 시험·실패 기록·보존

최종25전체파일은 같은4,656 소스 SHA에서 소스/별도 기존933 설치 환경 각각
**777수집/777실행/777통과**, JUnit 사례 일치·실패/오류/skip/잔여TMP PG0·합산0이다.
새28은 pair 전송/두 번째 입력 거절/부분 실패/정책 경합/지연·분할 응답의 같은 handle 재관찰과
OCI encoding·변조/arch/링크/추가 파일/CLI·동시 생성 거절을 포함한다.
이 양성 CPU fixture가 실제 live FD·allocation/fence/반환 권위는 아니다.
전체 **33,592는 수집만/전수 실행0**·기존33,564 ID 보존이다.
Ruff/format6·원래 package map의 scoped mypy3·diff 검사 통과다.

예비88중87통과/1실패는 TEST glob이 pair intent를 node intent로 읽은 오류였으며 수정했다.
그 뒤 예비88통과·ARM builder 예비53통과는 최종 수에 가산하지 않는다.
초기 mypy는 기존 optional sequence narrowing6곳을 거절했고 기존 check 뒤 assert로 보완했다.
W1 첫 reader는 선택적 descriptor.platform 누락을 잘못 거절했다. content-SHA로 검증한 child
config의 arch/os를 읽되 모순/중복을 거절하는 읽기 전용 reader로 고쳐 통과했다.
첫 취득 wrapper는 OCI directory를 tar로 열어 실패했다. 이후 backup 경로에서 full verifier가
거절한 원인은 group-writable 상위 경로이며 sandbox나 base 내용 실패로 해석하지 않는다.
상위 사용자 디렉터리를 chmod하거나 guard를 완화하지 않고 새 private /tmp에서 검증·빌드했다.

SQL001..066/uv.lock·원본11/동결45/서명 이력·보존35DB 유지, 로컬 DB는 새 /tmp만 사용했다.
audit198과 직전184/이전288/781 SHA를 대조했다. 자격/Secret 원문은 audit 선택 집합과 커밋에서 제외했다.

## 다음 필수 개발·시험과 복구

P1-O3/R2: 완료한 quota/설치/FIRST/mount·이번 이미지 import/CPU smoke는 반복하지 않는다.
W1 기존 검증 이미지와 Spark 새 검증 config를 명시 연결하고 현재 실행 자격/source/pin/공간을 확인한다.
같은 실제 CREATE UID의 원래 holder/installer2→Go child/live FD controller에
예약 전 capacity guard와 pair 전송을 연결한다. 원래 handle을 유지해 startup과 실패 원복을 검증한다.
실제 GPU/LWS/사용자 TLS·독립 allocation/반환·raw/headACK/current·유실/재전송/재시작·
기존 중앙 비영 원자 정산·지원 다중노드가 여전히 필수다. 이후 동일P2 공식 사용자 여정 →
P3 배포/장애/복구/RC·고정 소스 전수다. 첫 배포판 미완료·physical_backing_verified=false다.

응답 유실은 같은 journal/UID로 먼저 읽어 판단하고 CREATE/import를 자동 반복하지 않는다.
완료 이미지와 과거 ref는 보존한다. 새 ref가 있다는 이유로 현재 boot·권한·내용을 생략하지 않으며,
원래 pair의 부분 실패에서도 새 child나 과거 metadata를 원래 lifetime으로 채택하지 않는다.
