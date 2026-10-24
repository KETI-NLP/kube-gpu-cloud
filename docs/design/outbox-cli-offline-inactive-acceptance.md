# 보정 outbox CLI의 offline 공급·Spark 비활성 설치 수용

2026-10-24 · v0.829/schema064 · 검증 소스 `f1ee56f46d9c447cc4b6d9dfe5ce40c33415dd7b`.
[검증](../evidence/outbox-cli-offline-inactive-acceptance-2026-10-24.json) · [현재 상태](status.md).

## 수용 범위와 실제 영향

공식 wheel7·AMD/ARM V6의 최신897/3d7913d9를 준비하고 Spark 새prefix에 단회 비활성 설치했다. 설치된 ARM outbox CLI의16사례(누락/불완전10거절·정상6성공), 전체897 SHA/CLI27/import15·자기 TEST 파일/FD 정리와 UID 정리 뒤 같은inode14816890/빈stage를 수용했다. 기존36manifest/150parent항목·core5/중앙4Pod/완료parent/Secret 보존이다. agent wheel1개만 변경·다른wheel6/native6 동일이므로 중앙 image 빌드/반입/CAS·62 재장착0이다.

[직전 CLI 보정](observation-outbox-cli-existing-recovery.md)은 status/flush가 원래 outbox를 생성/보정하지 않도록 기존 existing_only 경로를 사용한 변경이다. 이번 제품/TEST/SQL/lock 수정은 없으며 정확 실행측 공급·호환성만 검증했다. 중앙 parser/wire·usage/release/원장/Credit·capture/bytecode는 같아 중앙 image9b591ea4/완료plan64cea37b/head3771f9d5를 유지했다. 이는 해당 비활성 prefix의 CLI가 준비됐다는 근거이지 운영 relay/source 전환·실제 GPU 사용자여정 수용이 아니다.

실제 작업 전 같은 subject/namespace/node/boot/helper UID·현재 권한·완료parent·reader/shared Secret·core5를 새로 대조했다. 임시 installer는 기존 승인과 같은 hostPID/AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root/RW exact platform-parent이며 privileged=false, 권한상승=false, RO rootfs, seccomp RuntimeDefault, token/hostNetwork/hostIPC/GPU request 없음이다. 새 RBAC·host/서비스/driver/reset/reboot·source/관측키·DB 변경은 없다.

## 정확한 설치물과 설치된 동작

- payload897 SHA: `3d7913d95a3d395b6b5c6e9b461614fc86f7aa4e6c3fbe0cc822810f56627f98`
- AMD capsule:144066560 bytes / `6abd092bc2f7fc7c3cda2a0695c48c8f8b42a3ddc4db8adf37908d38cb57343f`
- ARM capsule:138588160 bytes / `6f429a4d4361e6e8eb6ae5ef636c9750c2b9b8817d23480ac499886cb644b0f2`
- ARM manifest:`9f3ce161308cd8db6d42b6dd286cfeac8c14c7f9faf5cf4ee5b58c5916961abe`
- 보존 prefix:`/var/lib/gpu-platform/runtime-pilot-3d7913d95a3d395b6b5c6e9b461614fc`
- 정리 전후 prefix pin:device66306/inode14816890/root/040700.

공식 builder로 최신 전체 payload를 결속했다. agent wheel1개만 달라졌고 다른wheel6/native6은 직전 공급물의 byte/SHA와 같다. native pair metadata는 새 전체897 입력에 결속했으며 실행된 native version/config 확인은 새 prefix의 CPU 설치 점검일 뿐 BPF/arm이 아니다. capsule은 파일45+manifest1·제품7/의존31·자격/운영키0이다. AMD fresh wheel-only는 CLI27/import42/recovery help3·개발 dependency bridge 없음이다.

Spark의 단회 공식 비활성 설치→전체897 SHA/import15/CLI27→설치된 outbox CLI16→native version3/config dump0·권한FD 없는 frontend 예상exit2→원래UID 정리→read-only helper 재개방을 수용했다. daemon·native allocation/fence 권한·source/S1는 생성하지 않았다. 기존 ABI/CFG299·217/35·37wire·declared62는 그대로고 재장착/표본 수집0이다.

설치된 CLI16은 누락directory/DB·빈 DB·scope/선택 archive 표 누락의 status/flush10거절과 absolute/relative의 정상 status(empty/retained2)·flush(empty)6성공이다. 원래 파일 inode/mode/bytes·ACK를 보존하고 잘못된 저장소는 네트워크 전 거절한다. 관측자나 source를 만들지 않는 TEST registration/서명 key는 검사 프로세스 메모리에서만 생성했으며 CLI에는 signing key를 전달하지 않았다. 자기 emptyDir 안의 TEST SQLite/파일과 자기 private Pod network의 loopback TEST GET2만 사용했다. host network namespace와 다름을 확인했고 외부 API/TLS나 운영 source 자격을 사용하지 않았다. 모든 fixture 파일과 자기 FD를 정리했다.

Pod `784512db-8ccb-42cf-aa60-6bd14b6d232d`와 deny-all 정책 `53815a01-c321-4f57-9b98-6ad7c6a732ca`만 UID 조건으로 제거했다. 업로드 복사본은 자기 emptyDir와 함께 사라졌고, 원본 capsule/installer/로그와 새prefix/빈stage는 보존했다. 정리 후 같은 inode·manifest/전체897 SHA를 다시 확인했다. API 부재는 관리 자원 정리 근거이며 GPU 물리 반환/fence 근거가 아니다.

## 로컬 회귀·초기 보조 실패·보존

같은4229 SHA에서 겹치지 않는364+147=**12전체파일511수집/511실행/511통과**·1533phase·각원래pytest/driver exit0이다. 이전168 결과를 더하지 않았고 그 중 CLI16은 이번 관련 범위에서 새로 실행했다. 전체전수/신규TEST/제품수정0이다. AMD fresh wheel-only의 두 cold reader에서도 CLI16씩 검증했다. 초기 보조 검사3실패(PID1 namespace 과잉조회·TEST origin 라벨·자기 SQLite 연결 정리)는 원문 보존·제품 guard 변경 없이 수정했다. 실제 기록456명령/13driver exit0이며 source/S1·GPU/물리/정산 수용이나 운영DB149 재조회는 아니다.

| 실행 | 전체파일 | 수집/실행/통과 | phase | JUnit초 | warning |
| --- | ---: | ---: | ---: | ---: | ---: |
| release/runtime/CLI/wire/CFG | 9 | 364/364/364 | 1092 | 42.748 | 2 |
| installer | 3 | 147/147/147 | 441 | 11.924 | 2 |

nodeid 중복0이며 각 실행 전후와 빌드/actual 전체4229 SHA가 같다. 실제 기록456명령exit0·preflight/operation 원래driver13개exit0은 pytest 수와 합산하지 않는다. AMD 두 cold interpreter의 설치CLI16씩, Spark 설치CLI16도 별도 수준이다. 전체 프로젝트 수집/실행·새 Ruff/mypy는 하지 않았고 문서/공급 무결성을 별도 검토한다. 로컬 fixture는 새/tmp 경로만 사용했으며 운영/보존35DB를 시작·조회·migrate·중지하지 않았다.

초기 설치 보조 검사 실패3개를 그대로 보존했다. v1은 일반 사용자에게 불필요한 `/proc/1/ns/net` 조회 PermissionError였다. v2는 TEST Configure의 origin을 기존 계약과 다르게 만들어 InvalidObservation이었다. v3는 TEST schema 변경용 SQLite 연결을 with-context 종료만으로 닫힌 것으로 오인해 최종 FD 원복 assert가 실패했다. v4는 로컬에서만 불필요한 namespace 조회를 제외하고 실제 ARM의 private-network 검사는 유지했으며, TEST origin과 자기 연결의 명시 close를 고쳤다. 제품/권한/정리 guard는 느슨하게 하지 않았다. 이미 정상 설치된 같은 AMD wheel-only 환경에서 새 v4 reader2개를 검증했고 실제 ARM은 v4로 한 번 실행했다.

기존36설치 manifest/상위150항목 metadata digest·원래 runtime4 Pod/container receipt·core5/parent/Secret·node/helper/current는 전후 일치다. 기존 모든 prefix payload를 다시 읽었다거나 DB149/원장/Credit/Unknown의 새 fingerprint를 측정했다고 주장하지 않는다. source365/키·역사 Raw/Gap·Unknown/Credit/slot 쓰기0이며 SQL001..064/uv.lock/원본11/동결45를 보존했다.

감사 `/tmp/gp-cli-supply.R2gMvD4M/audit-result.json` SHA256 `a1a768be57bb4f2d3aaadac117758d9c35cf2741d45e8e7c685ddc8e83129ec7` /742참조가 capsule/원래시험/초기실패/설치/정리/실제CLI·전후소스를 결속한다. 직전 보정 감사118참조도 byte/SHA 일치를 대조했다. 이 private /tmp 보존은 영구 외부 backup/RPO 수용이 아니다. 비밀을 출력/커밋하지 않았다.

## 다음 개발·시험과 미완료

**다음 필수 P1-O3/R2:** 같은 실제 사용자/source/epoch/holder 실행창의 S1/Raw COMMIT/archive/headACK·유실/재전송·키 없는 재시작/current와 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence를 연결·검증한다. 이번 비활성 CLI 설치를 운영 relay 전환·원래 source/센서 복구로 확대하지 않는다. 독립 backend 적격성 없이 새 LWS/Unknown을 만들거나 옛 Gap을 소급 증명하지 않는다. 기존 중앙 usage/release·원장·Credit의 비영GPU 정산/다중노드→동일P2 공식 API/CLI/worker 사용자여정→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC가 필수 잔여이며 **첫 배포판 미완료**다. 완료 공급/설치/62/CAS는 반복하지 않는다.

현재 권한 재검사/CAS/멱등성/불변 이력/원자 회계·감사를 유지한다. API404/Pod 종료/누락/timeout/합성 fixture·NRI 서명·ACK를 물리 반환/fence로 바꾸지 않는다. 적격 backend 없이 새 LWS/Unknown을 늘리거나 SQL/timeout/새 프로젝트로 옛 Unknown 예약·Credit·호출slot을 해제하지 않는다. 새 보정 prefix가 있다는 사실만으로 원래 holder나 관측 연속성을 복구하지 않는다.
