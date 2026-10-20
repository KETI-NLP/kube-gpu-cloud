# v0.803 — 공개 RM root 출력 정규화·기존 공유 정책 미해결 보존

기준 `bebc9a3`/v0.802/schema062. [검증 기록](../evidence/public-root-class-normalization-2026-10-20.json). P1-O3/R2-A의 실제 root 생성 입력/출력 계약을 보정한다. 여기서 root는 NVIDIA RM client 객체이며 Linux root 권한을 부여하는 기능이 아니다.

## 정확한 공개 계약

검증한580.178.04 원 archive와6개 공개 파일을 byte 단위 대조했다. Unix `RmIoctl/NV_ESC_RM_ALLOC`은 NVOS21/32byte와 NVOS64/48byte만 허용하고, userspace의 root 클래스0/1/0x41을 `NV01_ROOT_CLIENT(0x41)`로 강제 정규화한다. 클래스 외 scalar를 임의 변경하는 계약은 아니다.

기존 원래 native 소유권 재생에서 성공한 kind1/2·command0x2b·각32/48byte·진입/반환 owner/parent 모두0·진입 클래스0/1/0x41·반환 클래스0x41인 경우만 비교용 local tuple의 클래스 필드를 정규화한다. 생성 handle은 기존 INOUT 계약대로 입력0이면 생성 출력을 허용하고, 명시 handle은 계속 고정한다. 원래 `Call.before/after`·Raw·서명은 수정하지 않는다.

실패/opaque·overlap poisoning은 정규화보다 먼저 적용된다. child/non-root·다른 ABI·임의 클래스·owner/parent/명시 handle/aux/flags 변경, live handle 재사용과 불명확 duplicate는 기존 거절을 유지한다. client/reference 세대·duplicate 원본·자유/재사용 이력도 기존 재생기를 재사용한다. 새 상태 권위나 회계기는 없다.

초기 client에서 관측된 `SYSTEM_GET_BUILD_VERSION(0x101)`은 정확한 NVOS54/0x2a·32byte·root object·flags0·payload40byte header만 비변경 query로 구분한다. 포인터나 version payload는 읽지 않는다. 다른 크기/flags/object/명령은 허용하지 않는다. 특히 `CLIENT_SET_INHERITED_SHARE_POLICY(0xd04)`는 공개 source에서 client 공유 정책을 변경하는 명령이며 **READS에 추가하지 않는다**. 실제 정책 payload/대상/동작을 모르는 현재 상태는 계속 미해결이다.

## 원문·실제·LOCAL의 구분

옛 실제 Raw의 로컬 순수 재생과 새 source의 실제 실행을 구분한다. 보정 재생이 이전 signed Gap이나 그 source를 소급 수용하지 않는다. 같은 원래 S1에 이미 닫힌 Gap/cleanup이 있으면 보정 decoder로도 재개·재서명·새 genesis를 만들지 못하도록 시험했다.

같은 승인 Spark/helper의 기존31 hook/56map/152 observer FD·map-value761728byte(커널 부가 메모리 제외)·같은22frame255440byte를 사용했다. 자기 cgroup2GiB/64PID·UID65532/cap5종0 자식·CUDA25(0:22/예상600:3)/16KiB 범위이며 새 hook/map/권한/host 설치·제품 rollout은 없다.

새 실행의 native404/error0·task4/root404·system44/contiguous45/DMA109·virtual-request18/import0와 typed 구성요소 해석을 확인했다. 원래 user pidfd를 GPU 이전부터 보유해 양성 종료/exit0 뒤 seal/sample→private file/dir fsync ACK→해석하고 자기 FD/cgroup/controller/sibling과 빈 자기 group을 정리했다. phase27·client native Free·PID 종료/private ACK는 물리 반환·독립 fence·제품 source/S1·정산 권위가 아니다.

두 client 세대1/4가 인식된다. 초기 client1의 native retirement와 main client4의 미해결 수명은 구분한다. 현재 reference0·공유 정책 control 미해결1/그 후 uncertain-client336/opaque-or-failed63을 유지한다. 같은18개 virtual route의 참조 세대는 여전히None이다. `0xd04`를 query로 숨겨 참조/정산을 만들지 않는다. task 출처23·DMA 미관측 backing20·opaque63의 불완전성도 유지한다.

LOCAL S1/SQLite·새 `/tmp` PostgreSQL/API/outbox/archive/headACK는 synthetic native byte를 사용한다. Root INOUT·변경/실패·경쟁/재사용/duplicate와 원래 커밋 불확실성·철회/CAS/fork·유실 ACK/keyless 재시작·불변 receipt·비영 Credit 불변을 시험한다. 관련 수집·실행·통과 수와 source/shard·빌드·보존 수치는 검증 기록을 따른다. 준비78통과/1실패(중복 TEST clock)·79/85/55건은 최종 합계에 가산하지 않는다.

## 다음 필수 개발·시험

다음 P1-O3/R2-A는 `0xd04` 공유 정책의 **동일 원래 호출·kernel-owned payload·반환·현재성**을 전향적으로 수집해 기존 소유권/위임 이력과 연결하는 것이다. user 포인터를 읽거나 header/성공/관측 누락만으로 정책 대상·권리·자원 반환을 추정하지 않는다. 추가 관측 지점이 필요하면 실제 host 영향과 기존 승인 범위를 대조하고, 독립적인 로컬 구현/실패·경쟁 시험은 계속한다.

이어 원래 user cut/각 task 출처 자원 구간·원래 pidfd 양성 종료/종료 후 Raw의 동일 제품 S1 결속, 독립 allocation/end/fence·전체 FD/VMA/위임/deferred/GSP·whole factory/live source를 수용한다. 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 offline/TLS/분리 DB 역할/API/CLI/worker/복구 → 고정P3 운영/배포/복구/RC·안정 source 전체 회귀를 유지한다. DB35·Unknown/Credit/slot·SQL001..062/lock/원본11/동결45·역사적 원문과 기존 설치/제품6을 보존하며 **첫 팀 사용 배포판은 미완료**다.
