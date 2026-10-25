# 진단41 최신 V6 offline 설치물과 중앙 archive 공급

2026-10-25 추가: 같은 중앙 archive의 [workstation1 실제 반입·node ref/content·CPU canary·원래UID5개 정리](storage41-central-node-import.md)도 완료했다. 실제 중앙4개는 아직 기존 이미지이며 Secret/Deployment CAS·DB 전후 fingerprint·GPU/정산/전체P2/RC 수용은 다음 별도 단계다. 완료한 archive/반입을 반복하지 않는다.

2026-10-25 후속: 아래는 공급 준비 시점의 기록이다. 이후 같은 ARM 캡슐의 [최신907 Spark 비활성 설치·설치된 import51/CLI27·UID 정리 뒤 재개방](storage41-arm-inactive-install.md)을 실제 완료했다. 중앙 archive 롤아웃·원래 source/GPU/정산·전체P2/RC 수용은 여전히 별개이며, 완료한 공급/설치를 다음 작업으로 반복하지 않는다.

2026-10-24 · 개발v0.829 후속/schema064 · 소스 기준 `df647e1d`.
[검증](../evidence/release-storage-offline-supply-2026-10-24.json) · [현재 상태](status.md) ·
[직전 설치 선언](release-storage-diagnostic-install.md).

## 결과와 유지한 계약

최신907 payload를 같은 official native pair·V6 캡슐 두 개·중앙 archive에 결속했다.
이번 **제품/scripts/TEST/SQL/lock 수정은0**이다. 기존7 wheel과 정확한 로컬 image는
현재 source 전체 payload가 같음을 확인해 재사용했다. 동일 bytes를 다시 빌드하거나
이전562 시험을 이번 통과 수에 합산하지 않았다.

공식 [generate/build_pair](../../scripts/build_runtime_daemon_overlay.py)에서 AMD64/ARM64
각3개 native를 새 출력에 빌드했다. ELF6 bytes와 native 입력38개는 이전과 모두 동일하다.
새 pair의 전체 Python 입력 결속만897→907이다. upstream1409·build tool161·Go binary pin·
SQL001..064/uv.lock·동결45·원본11·직전 감사321참조는 보존했다.
이는 새 하드웨어 기능/ARM 실행/물리 반환·fence 증거가 아니다.

## 생성한 불변 공급물

새 root는 `/tmp/gp-storage-supply.TiSTdyaZ`다.

배포용 공개 archive3개는 새 보관 위치
`.local/storage41-offline-a1ea3c2237a1`에도 불변 복사했다.
[delivery 메타데이터](../../.local/storage41-offline-a1ea3c2237a1/delivery.json)는 파일명/bytes/SHA·
원래 source/image 결속만 기록하며 권위/설치/RC 승인이 아니다. directory0700·파일0600·
배타적 생성·파일/directory fsync·복사 전후 원본 pin과 전체 SHA를 검증했고 덮어쓰기0이다.
보관본3개+delivery.json의4파일 pin은 같은 /tmp root의 `delivery-result.json`에 결속했다.
그 SHA는 `ef96950ad9198bbb6566fb5ea4615710a603847f338dba78e9500901ff2cb65b`다.
비밀 자격/키/DB 자료0이며 source archive와 실패 사본도 삭제하지 않았다.

| 공급물 | byte | SHA256 |
| --- | ---: | --- |
| AMD64 V6 inputs.tar | 144097280 | `e5e780e451716a43ff3c5f44d310cb19d2403569343c025bf04a13f7850188d1` |
| ARM64 V6 inputs.tar | 138618880 | `9d5a829c0ceb65c28db728156e0f3617a1f971cfd119c7c072ec8bcfeb6a5d5c` |
| 중앙 runtime.tar.gz | 132389374 | `bc4d6ed50349a8fa5a08cd4ccb605325844f645e42b5c0d7bfcd84fe35957c93` |

캡슐은 각각 `capsule-amd64/inputs.tar`·`capsule-arm64/inputs.tar`다.
공식 [prepare](../../scripts/prepare_runtime_pilot_inputs.py)와
[install_files](../../scripts/install_runtime_pilot_inputs.py)의 명시 새 /tmp destination으로
manifest1+artifact45개를 검증·바이트 staging했다. native3·uv·공개 pause image·runtime config·
제품 wheel7·고정 의존31·requirements가 포함되며 자격/키 포함0이다.
기존 정책·고정 digest·manifest/hash·모드·전체907·현재 native/소스 결속을 완화하지 않았다.

payload SHA는 `a1ea3c2237a1906c726755b482ee444292619384045a651792cde7222a40f33f`,
새 설치용 prefix는 `/var/lib/gpu-platform/runtime-pilot-a1ea3c2237a1906c726755b482ee4442`다.
실제 host에 그 prefix를 생성하지 않았다. 기존897 prefix/native-root·원래 DB·역사 Raw/Gap·
Unknown/Credit/slot은 변경하지 않았다.

중앙 공급물은 `central-image/runtime.tar.gz`다. 정확한 기존 로컬 image config ID
`sha256:76e777a875c15f9922a79d2d42efce52d9000a96d07c723296cdf3d09a02d4ba`와 태그를 확인하고
새315492352byte tar로 export했다. tar tag/config SHA와 gzip 전체 roundtrip SHA를 검증했다.
registry manifest digest가 아니며 image 빌드/pull·registry/노드 반입/롤아웃0이다.
직전 nonroot/read-only/network none/host mount0 공식 image 검사는 동일907 bytes의
**이전 실행**으로 결속했고 이번 image CLI27 재실행으로 보고하지 않는다.

## 실제 로컬 설치·실패·경쟁·재시작

AMD64 캡슐 준비에서 새 wheel-only Python3.12.3 환경에 제품7/고정 의존31을 설치해
공식 CLI27·import51·복구help3·pip check·41 선언 receipt를 새로 수용했다.
개발 dependency bridge/네트워크/외부DB0이다. ARM64는 ELF/header·dependency tag·glibc2.27·
공개 image/캡슐/전체 payload/hash 검증이며 ARM 실행0이다. AMD 최소 glibc는2.34다.
바이트 staging이나 선언 receipt를 실제 native/source/물리 권위로 해석하지 않는다.

별도 공개 **실제 새 캡슐 복사본**에 아키텍처별8사례를 수행했다.
같은 destination의 새 Python2개 경쟁에서는1개만 staging했고, 완료 directory를
새 독자가 재채택하지 못했다. 두 번째 파일 쓰기 뒤 주입 실패의 partial directory도
보존되며 새 독자가 덮어쓰거나 채택하지 못했다. 틀린 pin·전송1byte 변조·변조한
새 tar SHA를 TEST caller가 제공해도 내부 파일 hash 불일치·entry 중간 잘림은
destination 생성 전에 거절됐다.

총 **16사례·새 child18개·성공한 바이트 staging2·예상 거절16**이다.
원래 두 캡슐과 미리 검증한 staged46파일의 inode/device/mode/bytes/SHA는 보존했다.
실패 사본/partial도 새 /tmp에 보존했다. 이 수는 pytest 통과 수와 합산하지 않는다.
host installer/root 설치·서비스·arm/sample/BPF/GPU/source/키/DB에 접근하지 않았다.

## 관련 시험과 초기 오류

같은4291 source SHA·6전체파일 **311수집/311실행/311통과**·933phase·원래exit0이다.
실패/오류/skip0·JUnit27.383초/pytest wall29.66초·기존 경고2다.
[overlay](../../tests/test_runtime_daemon_overlay.py)·[캡슐](../../tests/test_runtime_pilot_inputs.py)·
[설치/옛062 AST](../../tests/test_runtime_pilot_install.py)·
[whole 공급/실제 ELF CPU IPC](../../tests/test_runtime_whole_artifacts.py)·
[정확 image 계약](../../tests/test_release_runtime_image.py)·
[41 선언](../../tests/test_release_storage_diagnostic_probe.py)의 전체 파일을 실행했다.
CPU IPC는 이번 pair의 실제 AMD64 ELF를 pin으로 결속했으며
권위/동시 feed/원래16MiB event 입력은 TEST다. 실제 GPU/source 수용은 아니다.

최초 같은311수집은309실행/309통과·setup오류2·exit1이었다.
긴 `related/tmp/pytest-of-san/...`의 AF_UNIX 경로가 커널 길이 한도를 넘었다.
제품/TEST 검사를 바꾸거나 잘라내지 않고 새 짧은 `/tmp/gs.p2165ZQ1`을 fixture base로
지정한 뒤 같은6파일 전체를 다시 실행했다. 최초309/이전562는 최종311에 합산하지 않는다.
새PG/DB fixture·전체 프로젝트 수집/실행은0이다.

native/pair·두 캡슐·export·artifact 검사 driver는 모두 원래 terminal exit0·전후 source 동일이다.
새 Ruff/mypy는0이며 직전 제품2모듈 mypy를 이번 검사로 재라벨하지 않는다.
scripts 기존 no-redef2개도 해결/통과로 표시하지 않는다.
감사 `/tmp/gp-storage-supply.TiSTdyaZ/audit-result.json` SHA
`83087c5a5747654fe67997f368aa5039a0d907b8878bd72f39add28b8121fee1`/370참조가
빌드·소스/기존 산출물 pin·실제 캡슐·각 child PID/birth/terminal·최초/최종
collection/phase/JUnit·실패 사본/partial·압축 roundtrip을 결속한다.

문서 후 변경9파일·감사370참조·보관본4파일·나머지 소스 SHA·요구사항268/원본hash11·
상대 링크8174개·fence 균형·diff를 검토했다. 검토 기록은 같은 root의 `review-result.json`,
SHA `dadb43d21587c83d763a46aa1f7bac9b498c84eaf0a959a6736ae55a4e129557`다.

## 다음 필수 개발·시험

공급 준비는 완료했지만 실제 pilot 수용은 아니다. P1-O3/R2의 다음은 정확한 pending 공개
전달물/목적지 승인 경계 확인→새 UID/boot/현재 권한/설치/영향 읽기→단회 새64link의
map-ID/miss/소유 정리/FD 복귀다. [고정 전달물 경계](client-storage-inactive-qualification.md)를
보존하며 기존62 단회 승인이나 이번 archive 생성으로 원격15모듈 전달/arm 권한을
추정하지 않는다. 거절된 전달은 재시도/다른 설치 경로로 우회하지 않았다.
완료62·보호 notrace4·멈춤을 일으킨 reset도 반복0이다.

현재907의 실제 공식 공급/설치와 같은 실제 user/source/S1/Raw/archive/headACK·
응답 유실/재전송/재시작/current, 적격 독립 GSP/backing/공유·위임/deferred/end/fence·
기존 중앙 비영GPU 정산/지원 다중노드가 필수다. 옛897/동결 packet의 누락을 새source로
소급 덮지 않는다. 동일P2 offline/TLS/분리 DB/공식 API·CLI·worker·제한 자격·복구와
P3 고정 지원 범위/동시·in-flight/공동 복구/RPO-RTO/최종 전수·RC는 남는다.
선택 기능/지원 범위는 확대하지 않았으며 **첫 배포판 미완료**다.
