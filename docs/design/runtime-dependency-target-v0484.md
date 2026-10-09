# v0.484 — 두 CPU의 offline 설치 재료와 target 호환 검증

기준 `6bd8a50f2c300935b6d78490b8a5546bfc069784`/schema062.
[현재 상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-dependency-target-v0484-2026-10-09.json).
기존 pilot 보존·독립 설치457 기준을 유지한다. 이번 새 node 설치·primary 활성화0이다.

## 실제 결함과 최소 변경

v483의 전체 payload683/native38 공급을 그대로 재사용한다. 이전 dependency manifest는
요구사항의 wheel 해시를 검증했지만 target CPU·Python ABI·libc와 연결하지 않았다.
amd64 개발 호스트의 wheelhouse를 arm64 pair에 묶어도 포장이 가능했던 결함이다.
추가 검토에서는 `bin/uv`에도 같은 CPU 혼합이 가능함을 실제 arm64 capsule에서 발견했다.
이 capsule은 노드에 설치하지 않았으며 최종 v6 검사로 거절된다. 원문과 부분 출력은 보존한다.

새 source/provider/registry/회계기 대신 기존 capsule v6/pair v3·dependency manifest를 사용한다.
stdlib-only installer helper가 CPython3.12/Linux GNU target의 wheel tag를 검사한다.
universal·CP312·이전 CPython abi3·compressed tags를 허용하고, 각 wheel의 호환 tag 중
최저 glibc를 선택한 뒤 전체 wheel의 최대 요구 버전을 계산한다.
foreign CPU/Python/ABI/OS, musllinux/nonportable linux, 불명 libc를 정상 target으로 해석하지 않는다.
manylinux2014와 x86의 이전 alias를 유지한다. 미래 glibc floor를 임의 상한으로 잘라내지 않으며
실제 설치 host의 glibc가 이를 만족해야 한다. 이번 재료의 floor는 amd64 2.34/arm64 2.27이다.

v6의 manifest package count·filename 집합·SHA는 원래 archive dependency entry와 정확히 묶는다.
타 CPU를 설명하는 metadata·누락/추가·해시 바꿔치기는 목적지 leaf를 소비하기 전에 거절한다.
uv도 기존 ELF64 little-endian CPU 검사로 포장 전/설치 leaf 전 검사한다.
native host의 CPU·Python3.12와 glibc를 files/python 설치 전 확인한다.
legacy capsule v1..v5는 새 target/libc/uv 규칙으로 소급 변경하지 않는다.
외부 capsule pin·원래 파일 크기/해시/모드·immutable leaf·실패 partial 보존은 그대로다.
tag/ELF/libc metadata는 공급 호환 정보이며 실행·allocation/fence/물리 반환 권위가 아니다.

## 실제 두 CPU 설치 재료

기존 lock export와 requirements 원문이 같다. arm64 dependency31개 중25개 universal은
기존 고정 wheel을 사용했고6개 native wheel은 동일 잠금 version의 공개 PyPI/파일 원문으로 준비했다.
원래 requirements의 SHA와 크기를 검증했다. 준비 단계의 공개 network 사용과 offline 설치는 구분한다.
dependency version·uv.lock·기존 환경을 변경하지 않았다.

pause image는 같은 고정 root digest의 원래 index bytes를 보존하고 arm64 manifest/config/layer를
공개 레지스트리에서 정확한 digest/size로 준비했다. 기존 full product image verifier를 통과했다.
익명 registry token은 메모리에만 두며 redirect에는 Authorization을 전달하지 않았다.
캐시된 v417의 SHA 고정 uv0.12.15 arm64 ELF를 재사용했다. 개발 호스트 uv도0.12.15이다.
새 image/verifier/source 권한이나 cluster image import는 만들지 않았다.

최종 capsule은 각각46 regular file·제품 wheel7/dependency31·전체 payload683/native38이다.

| target | capsule bytes | capsule SHA256 | 로컬 staging | native target 실행 |
| --- | ---: | --- | --- | --- |
| amd64 | 143,390,720 | `b3bc1a3b4f9acf698dd66a2f745100425612c86897a31d9a37511b41049fa16e` | 검증 | 이번 node 실행0 |
| arm64 | 137,953,280 | `b5bd1bd31814c6044b6ba62095c80acf83f97e0df1a957e3a2106297cb8904dd` | 검증 | release ELF/wheel 실행0 |

현재 native/package 입력이 그대로임을 대조한 v483의 두 pair를 재사용했다. 이번 신규 ELF 빌드0이다.
새 amd64 wheel-only 환경의 공식 CLI27개를 offline 검증했다. arm64 import/CLI/native 수용으로 가산하지 않는다.
최종 raw/pin/stage와 이전 거절 대상 출력은 `/tmp/gp484.UmIvVcEN`에서 별도 보존한다.

## 실제 현재 환경과 보존

2026-10-09 01:00:52 UTC metadata에서 두 node는 Ready/schedulable·원래 UID/boot/helper UID/container가 같다.
독립 namespace457 UID와 제품4 deployment UID/Ready1을 확인했다. primary는 양쪽
`unix:///run/k3s/containerd/containerd.sock`/cgroupDriver=systemd이고 scoped RuntimeClass는 없다.
nonterminal Pod는 workstation1 30/spark-6bd6 42개이며 기존 pilot·Longhorn 등의 잠재 영향 범위다.
namespace 격리는 host/primary 격리의 증거가 아니다.

01:10:45 UTC에는 기존 정확한 RO `/host` toolkit helper로 두 host를 읽기만 했다(Pod exec2).
둘 다 실제 `/usr/bin/python3.12`는3.12.3·glibc2.39이고 새 prefix는 없다.
workstation1의 old455/471 capsule 전체45/46파일과 source437/458 35파일 SHA를 검증했다.
arm64의 기존 parent inventory는 읽었으나 old runtime 전체 byte hash를 검증한 것으로 표시하지 않는다.
host interpreter 실행은 arm64 release ELF/wheel 실행 수용과 별개다.
기존 source458의 old455 binding을 새 prefix로 인수/재기준화하지 않는다.
새 Pod/권한/host 파일/DB/GPU/source·자격 변경0·보존35DB 접촉0이다.

최초 metadata 마지막 assertion 실패는 별도 보존했다. 그 원인이 helper 비교인지 full fstat의 어느
필드인지 원문에서 확정할 수 없으므로 atime 때문이었다고 단정하지 않는다.
읽기 전용 FD의 device/inode/mode/owner/link/size/mtime/ctime와 helper UID/container 검사는 유지하고
읽기에 따라 변하는 atime을 제외한 새 독립 조회를 수용했다. API 권한·node 장애로 해석하지 않는다.

## 시험·잔여 필수 단계

최종 고정 source의 관련10파일 **370 수집/실행/통과**·신규53·28.34초·fail/error/skip0·기존 경고2다.
CPU/ABI/libc/tag·metadata entry 바인딩·wrong/script/truncated uv·leaf 미소비와 기존
tamper/경쟁/실패/재시작·실제 로컬 bundled amd64 IO3개를 포함한다. 후자는 TEST 중앙/native 포트다.
whole fixture는 명시 TEST ELF header를 쓰며 native 실행 권위가 아니다.
초기 focused47/중간364pass·첫 capsule/staging/CLI는 최종 source 수에 합산하지 않는다.
전체518파일 **14,077 수집만/전수 실행0**·이번 Go race/DB 시험0·새 /tmp PG parent empty다.
Ruff/format4·changed-script-only mypy2·descriptor 및 SQL/lock63·원본11/frozen45·native70/
제품 runtime/중앙 회계·서명 이력·직전 private276 보존을 검증했다.

다음 **P1-O3**는 fresh exact arm64 기존 runtime/source/path SHA와 설치 영향/승인 대조,
두 target의 기존 공식 설치·whole release readback이다. 기존 leaf/부분 출력은 인수하지 않는다.
actual original kubelet/effective whole route·두 arch/CNI/NP가 잔여이며 node-global 변경이 필요하면
당시 정확한 영향/backup/rollback과 authority를 먼저 대조한다. 같은 승인 범위를 반복 질문하지 않는다.
NET_ADMIN/NET_RAW 추가 미답변/적용0이다.
same-install 실제 GPU/독립 source/raw/archive/head-ACK/current/철회·반환→같은 사용자 LWS 비영
기존 중앙 usage/release·원장/Credit/claim·멀티노드→same P2 사용자/실패/복구→P3 운영/upgrade/
restore/RPO/RTO/RC·최종 전체 회귀가 필요하다. 첫 배포판 미완료이며 근거 없는 날짜/완료율을 확정하지 않는다.
