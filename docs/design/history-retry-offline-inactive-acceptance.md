# history 재호출 보정의 offline 공급·Spark 비활성 설치 수용

2026-10-24 · v0.829 / schema064 · 검증 소스 `274d92fc1fca638ee331627706d945878b9c55dc`.
[검증](../evidence/history-retry-offline-inactive-acceptance-2026-10-24.json) · [현재 상태](status.md).

## 수용 범위

달라진 agent wheel1개와 최신897/b310209f 결속의 공식 AMD/ARM V6를 준비하고 Spark 새prefix에 단회 비활성 설치했다. 다른wheel6/native6은 이전 SHA와 같아 중앙 image 빌드/반입/CAS·62 재장착0이다. 설치897 전체SHA/CLI27/import15·정리 뒤 같은inode11829457·빈stage·기존35manifest/148parent항목·core5/중앙4Pod/완료parent/Secret 보존을 확인했다. 임시 Pod·정책2개만 원래 UID 조건으로 제거하고 새prefix/원본 capsule은 보존했다.

이 증분의 제품/TEST/SQL/lock 수정은 없다. [직전 history 보정](retained-history-object-identity.md)의 실행측 공급과 설치 호환성을 수용했다. 중앙 server/evidence/contracts 등 다른wheel6은 byte-identical이다. 중앙 image `9b591ea4`와 완료plan `64cea37b`/head `3771f9d5`를 유지했다. 이것은 wire 호환 근거이며 실제 중앙 admission/GPU 사용자여정 성공을 뜻하지 않는다. 이전 설치209b6e2e의 실제62link는 이전 증거이며 새prefix에 재장착하지 않았다.

공식 builder로 최신 전체 payload를 결속했으며 native6은 재빌드 결과도 이전과 동일했다. 패키지/의존 wheel7/31, capsule당 파일45+manifest1, 자격/키0이다. 개발 호스트 AMD fresh wheel-only 설치는 CLI27/import42/recovery help3·개발 dependency bridge 없음이다.

## 고정 설치물과 실제 효과

- payload897 SHA: `b310209f1cbcc31105401cfbfa53e6a288eb1064af1b4fe42047df5ea79a0845`
- AMD capsule: 144066560 bytes / `e573ba7df6ff8310c373c3126f15af851204abcc61fcc8b4a40c1e8e8396a149`
- ARM capsule: 138588160 bytes / `e67ca2f40d52c696017b0f52c0e6589169f9d9dea48b071a6615ce9e5cb476a6`
- ARM manifest: `9615b27ce81a59d408a4fa71bbeb9413173142f97f93948d70156385f02e1003`
- Spark 보존 prefix: `/var/lib/gpu-platform/runtime-pilot-b310209f1cbcc31105401cfbfa53e6a2`
- prefix pin: device66306/inode11829457/root/040700. 정리 전후 재개방·manifest/전체897 SHA 일치다.

같은 Spark UID/boot `1c87abbf`·기존 helper UID `5a209c69`/restart3·현재 권한·core5·parent·Secret을 새로 대조했다. 임시 설치 Pod는 기존 승인과 같은 hostPID/AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root/RW platform-parent 조합이며 privileged=false, 권한상승=false, RO rootfs, seccomp RuntimeDefault, token/hostNetwork/hostIPC/GPU request 없음이다. 새 RBAC·host 설정·서비스·driver/reset/재부팅은 없다. 단회62 승인을 arm/sample/source 활성화로 확대하지 않았다.

실제 단회 설치→전체897 SHA/import15/CLI27→native version3/config dump exit0·권위FD 없는 frontend 예상exit2→자기UID 정리→원래RO helper로 재개방을 수용했다. daemon/source/키/native allocation/fence 권한은 생성하지 않았다. native/context ABI·CFG299/217·old35/37 wire도 그대로다.

Pod `b2dd8120-6cf4-4e9f-9c52-93f982785e46`와 deny-all 정책 `9a67e865-ce82-4f7b-a16b-a609a6a02a57`만 UID 조건으로 제거했다. 임시 업로드 복사본은 Pod와 함께 사라졌고 원본 capsule/installer/로그·새prefix/빈stage는 남겼다. API 부재는 관리 자원 정리 근거일 뿐 GPU 물리 반환/fence 근거가 아니다. 기존 설치35개 manifest/상위148항목 metadata digest·원래 runtime4 Pod/container·core5/완료parent/Secret 일치를 확인했다. 기존 설치 전체payload를 다시 읽었다거나 DB149/원장/Credit/Unknown 값의 새 fingerprint를 측정했다고 주장하지 않는다. 보존35DB에 접속/시작/migrate하지 않았다.

## 시험과 증거 수준

같은4221 SHA에서 겹치지 않는 두 원래 실행348+147=**11전체파일495수집/495실행/495통과**·1485phase·각pytest/driver exit0이다. 단일명령/전체전수·신규TEST·새PG0·이전85 합산/재실행0이다. 새 AMD wheel-only 두 cold reader의 실제 설치 history `retain()` 합성8조합과 Spark 설치 helper의 TEST identity3은 실제 원래 S1/사용자/GPU/정산 증거가 아니다. 최초 로컬 검사기의 fixture bytes 변이 TypeError를 보존하고 공개 입력 deep copy만 보정해 두 새 reader로 검증했다. 기록416명령/12driver exit0·새 arm/sample/GPU/source/DB149조회/Unknown·Credit·slot 변경0이다.

| 실행 | 전체파일 | 수집/실행/통과 | phase | JUnit초 | warning |
| --- | ---: | ---: | ---: | ---: | ---: |
| build/release/wire/CFG 관련 | 8 | 348/348/348 | 1044 | 33.697 | 2 |
| installer 관련 | 3 | 147/147/147 | 441 | 13.687 | 2 |

두 nodeid 집합은 중복0이며 원래 session32821/75300의 exit0을 보존했다. 실제 command receipt416개 exit0과 preflight/operation 원래driver12개 exit0은 pytest 수에 합산하지 않는다. 새 전체 프로젝트 수집/실행·mypy/Ruff는 하지 않았다. 이전85는 직전 제품 보정의 증거이며 이번495에 합산하거나 재실행했다고 표시하지 않는다.

AMD 두 독립 installed interpreter는 실제 설치 `retain()`에 TEST S1/current/holder/kernel port를 제공해 합성 fixture/cut8조합에서 같은 그래프/재decode 없음/current 재검사/외부 그래프 거절을 검증했다. Spark TEST3은 실제 설치 모듈의 guard만 호출하며 원래 capture/S1/holder를 만들지 않았다. 처음 보조 검사는 앞선 selector loop가 공개fixture의 hex frames를 bytes로 바꾼 탓에 TypeError로 exit1이었다. 원본 실패와 로그를 남기고 새 v2 보조 검사의 deep copy만 고쳤으며 제품 경계를 느슨하게 하지 않았다.

감사 `/tmp/gp-history-supply.QA7sxlOH/audit-result.json`의 SHA는 `ce5f8e5038be706d8d696b090a48fe44294331963c02f10073d64f703155d4f1`, 참조685개다. 검증 전후 같은4221 tracked 파일 SHA이며 캡슐·시험·설치·정리·실패 원문을 결속한다. 이 private /tmp 보존은 영구 외부 백업/RPO 수용이 아니다. 비밀은 출력/커밋하지 않았다.

## 미완료와 다음 개발·시험

**다음 필수 P1-O3/R2:** 같은 실제 사용자/source/epoch/holder 실행창의 S1/Raw COMMIT/archive/headACK·유실/재전송·키 없는 재시작/current와 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence를 연결·검증한다. 독립 backend 자격 없이 새 LWS/Unknown을 만들거나 과거 Gap을 소급 증명하지 않는다. 기존 중앙 usage/release·원장·Credit의 비영GPU 정산/다중노드→동일P2 공식 API/CLI/worker 사용자여정→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC는 필수 잔여다. 완료 공급/설치/62/중앙 CAS를 반복하지 않으며 **첫 배포판 미완료**다.

현재 unarmed62 성공은 독립 backend 자격이나 실제 source 활성화 권한이 아니다. 다음 활성화의 실제 효과/권한/정확 대상은 당시 환경과 기존 승인 범위에 대조한다. 기존 중앙 경로/현재 권한 재검사/CAS/멱등성/불변 이력/원자 회계·감사를 유지하며 API404/관측 누락/합성 fixture/timeout 또는 임의 SQL로 Unknown 예약·Credit·호출slot을 풀지 않는다.
