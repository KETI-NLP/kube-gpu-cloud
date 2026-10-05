# v0.347 — 원래 source 게시에서 CPU 설치 입력 조립

2026-10-06 KST, 기준 `a203520`, DB schema062.
[상태](status.md), [남은 작업](../handoff/sol-development/04-remaining-work.md),
[검증](../evidence/runtime-sandbox-installation-v0347-2026-10-06.json)을 함께 본다.

## 실제로 고친 의존성

원래 Source.Begin의 builder에는 accepted store receipt/CID가 있지만 post-Start shim endpoint는 아직 없다.
기존 launch 입력은 이때 이미 callable current reader를 요구했다. concrete `InstalledSandboxCurrent`는
원래 bundle/root pin·member/receipt/CID·승인 OCI와 원래 shim을 요구하므로 정상 설치 조립이 순환했다.
가짜 CID/zero hash·첫 incoming caller 채택·양성 callback으로 이 의존성을 메우지 않는다.

`OriginalSandboxInstaller`는 설치자가 지정한 원래 controller/PID1 정책·native ELF/hash·runtime root/pin만
보존하는 닫힌 typed 입력이다. callable reader나 grant가 아니다. constructor에서 Root/controller policy와
같은 boot/PID·user namespace를 검사하고 owner PID와 원래 immutable policy를 고정한다. 이 단계에서
PID1 연결·controller handle·source 조회·OCI/image materialization·claim·새 journal/key는 만들지 않는다.

기존 `OriginalSandboxLaunchInputs.prepare()`가 original Source.Publish에서 post-Start endpoint의 실제
Connect/held original shim을 먼저 확보한다. 같은 original creator lease/typed preparation의 현재 중앙 준비와
원래 accepted receipt digest/CID를 대조한 뒤 실제 endpoint bundle/pin으로 `SandboxNativeInstallation`과
`InstalledSandboxCurrent(original_shim=...)`를 만든다. native Root/kernel/ELF/pin 접근과 원래 source·shim을
I/O 전후 재검사한다. 새로운 request factory/discovery/namespace 진입·입력 재채택은 없다.

기존 factory의 local copy에 이 reader를 연결하고 같은 capture → precreate control → launch owner로 넘긴다.
선언한 installer 입력은 바뀌지 않는다. typed 입력은 같은 preparation remote/absolute deadline anchor를
필수로 요구하며 외부 os_reader·native 경로/hash/root/pin 교체는 거절한다. unresolved installer를 직접
image capture/current callback으로 쓰는 것도 거절한다. 기존 명시 callable 경로/legacy signed bytes는 유지한다.
OS 연결·first claim·absolute timer 설치는 여전히 authenticated first caller 이후 기존 경로가 담당한다.

## 자원 수명과 기존 권위

source member의 기존 ExitStack은 새 reader의 `close_unbound()`만 등록한다. 게시/이미지 capture/control 조립
실패나 미사용 member 종료는 새 controller handle을 정리한다. accepted publication·ACK 유실은 같은 attempt,
원래 source/launch record와 신원을 보존하고 재생성하지 않는다. metadata ACK는 native 준비/실행 권한이 아니다.

`InstalledSandboxCurrent.bind()`와 `close_unbound()`는 같은 reader RLock으로 원자 소유권 이전을 직렬화한다.
기존 native authority에 bind된 뒤 source 종료는 reader/controller/PID1 연결·journal을 닫지 않는다. 기존 manager가
원래 authority/custody 수명을 끝낸다. foreign owner PID는 lock 전에 거절한다. 새 authority journal/key/accountant를
만들지 않고 current 중앙 AND·CAS·멱등성·불변 이력·usage/release·원장/Credit·Known/Owned/Unresolved를 유지한다.

## 검증 수준과 남은 실제 수용

새 23건은 actual local Go original source/Connect·held kernel/pidfd·store bytes·ELF·immutable metadata와
TEST Root/capability·central/Pod/native 양성을 구분한다. factory 신원 교체·receipt/CID/boot/잘못된 origin/
closed origin·정책 교체·post-I/O 유실·게시 실패·ACK 유실·원자 bind/정리 경쟁·foreign PID를 검사한다.
소유권 경쟁의 양성 authority/OS barrier는 명시 TEST projection이며 실제 OS/native grant는 아니다.

같은 고정 source5의 관련11파일/4개 비중복 shard와 전체373파일 collection, 실제 terminal/JUnit/hash·static·
fresh offline install/wheel-only·보호·종료 결과는 검증 JSON을 따른다. 초기 focus21/18/TEST3은 original Go
fixture 미연결, focus23/22/TEST1은 TEST Finish 누락이었다. 후자는 알려진 fixture에 metadata Finish만 전달해
drain했으며 native 취소/자원 반환은 하지 않았다. 두 초기 실행과 집중 보완23은 최종 회귀 합계에 중복 합산하지
않는다. private wheel check의 metaclass `__call__` 기대 오류도 제품 실행/설치 실패와 구분한다.
원래 pytest가 terminal인 뒤에만 TEST를 보완했고 final live 회귀 중 제품/시험 source 편집이나 재시작은 없다.

현재 pilot 두 노드의 original UID/boot/Ready/helper/readOnly host-root mount를 읽기 전용 전후 대조했다.
Secret/node/helper/권한/managed DB/GPU·host unit/namespace 변경은 없다. 개발 host의 네트워크 제한에 따른
첫 sandbox read 거절과 승인된 read-only 재실행을 분리한다. SQL001..062/uv.lock·원본11·동결45·native43·
역사 raw를 보존하고 보존35DB는 시작/migrate하지 않는다. DB 시험은 새 `/tmp` PostgreSQL만 사용한다.

최종 관련 수집/실행/통과417/417/417·실패/오류/건너뜀0·75/52/154/136 원래 terminal exit0다.
제품4/TEST1 같은 고정본에서 모두 재실행했다. Ruff/format5·mypy4·fresh offline7wheel/31dependency/
27console·wheel-only577payload/typed 설치 계약·보호·같은 fixture host 잔여0·무관한 pytest0 관측/변경0을
확인했다. 전체9,247는 수집만이며 실제 CPU/GPU/같은 P2/P3/전체 RC 수용은 아니다.

다음 P1-O3은 이 조립을 실제 sole creator/source-control 설치에 사용해 actual CPU native/armed absolute OS·
client/agent 단절·원래 manager 재개·자연 Begin/Finish/철회/경쟁/부하를 수용하는 것이다. metadata RLock/
callable lease를 ordinary CRI 전체 경쟁의 sole creator 권위로 올리지 않는다. 이어 actual GPU allocation/
fence/Open·사용자 LWS 비영 중앙 정산·멀티노드/진척·ETA/중지/drain → 같은 offline P2 공식 API/CLI/worker →
P3 actual 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC다. 첫 팀 배포판은 아직 미완료다.
이미 승인한 같은 pilot/relay 범위는 저장소와 환경·구체적인 영향을 대조해 진행하며 같은 승인을 반복하지 않는다.
