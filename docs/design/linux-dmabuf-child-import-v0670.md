# v0.670 — 다른 자기 프로세스의 import와 원래 OS guard 거절

기준 `fd40c51` / 개발 v0.670 / schema062. 제품 source7b63306/image657 유지.
[실제·LOCAL 증거](../evidence/linux-dmabuf-child-import-v0670-2026-10-16.json). 첫 팀 배포판·실제 공식 사용자 GPU·중앙 비영 정산은 미완료다.

## 단순 FD-holder에서 실제 import로

이전 child의 FD 유지 시험과 달리, 자식은 검증된 수신 FD를 새 자기 root/device/subdevice에
class0071/OS_FILE_HANDLE4로 import한 뒤 **수신 FD를 닫고** import 참조만 유지한다. 부모의
root·일반 FD·export 원본/복제 FD가 없어도 자식 import가 backing을 유지하는지를 원래 map으로
대조한다. 부모 reference의 owner/PID/TID/session을 자식으로 변경하거나 임의 FD/root를 채택하지 않는다.

새 `ReceivedDMABufImport`는 closed SCM_RIGHTS receiver에서만 쓰는 운영자 내부 component다.
FD/inode/size/exporter·owner/current·새 control/GPU char-device major/minor/root UID·단일 GPU0/
UUID·지원 mode를 검사한다. 원래 `OwnDMABufImport`와 public Parameters40/class0071/flags0x8000/
PCI/noncontiguous/CACHED·GPU cacheNO·고정16KiB `_allocate_import`를 공유한다. GET whitelist를
넓히지 않고 CPU/GPU VA·mmap·channel·계산을 만들지 않는다. 최초 시도 latch·현재성·원래 root
신원을 고정하고, 응답 유실/metadata/현재 권한/세션 변경에도 같은 root/known FD만 단회 정리한다.
root binding drift에서도 원래 root만 consume-before-free한다. 수신 FD 정리는 receiver가 담당한다.

기존 `OwnDMABufRecipient`는 명시적 opt-in에서만 reviewed source6개/정확한 provider 집합/
각128KiB·전체96KiB 제한/canonical SHA를 private socket으로 보낸다. 이는 신뢰한 설치 입력이며
tenant source/API가 아니다. child는 isolated Python에서 같은 source SHA를 확인해 메모리에서
load하고 원래 boot/cgroup/device/inode/root uid를 검사한다. RM/control/GPU/BPF FD를 상속하지
않고 새 자기 control/GPU FD2개만 연다. 전송/ACK·source·잘못된 PID/TID/FD·수신FD close 실패는
거절하며 재전송/재기동하지 않는다. held ACK는 원래 Popen PID/TID와 원래 input FD namespace를
private으로 고정한다. `child_import_or_compute=true`와 `child_compute=false`를 명시한다.

부모 `RMDMABufImportTrace.sample_for_recipient`는 같은 owner/current의 원래 recipient에만
대조한다. 기존 같은 process importer와 public6번째 output→같은 opaque import의 void release
snapshot 검증을 공유하되 child의 FD/PID namespace를 사용한다. 주소/FD/PID는 보고하지 않는다.
기존 bytecode36개·OS guard·S1/ALL/physical issuer·source/key·usage/release/원장/Credit/SQL 변경0이다.

## 실제 범위와 구분한 결과

기존 helper/node/boot/namespace/현재 exec 권한·Ready4/원래 DB UID·RO host root·kernel7.0.0-1019/
driver580.178.04/module SHA/build-id/srcversion·normal ftrace8을 RO preflight로 대조했다.
기존 자기 child 승인과의 변경분은 같은 helper/cgroup의 child 새 root1/control·GPU FD2/import1이며
기존668의 공개 import/release4hook·15FD를 재사용해 합계75 transient trace FD다. 새 권한·host 파일/
Pod/RBAC/mount/OS/제품/DB 변경0이다. 두 변형 모두16KiB 비연속(flags0x40001010)·부모 root2와
child root1·정상 duplicate1이며 legacy `noncontiguous`/`contiguous`는 정상/SIGKILL 선택자뿐이다.
이번 intent의 contiguous도 둘 다 false로 실제 코드와 대조했다.

첫 실제 실행은 기존 OS reference snapshot errors guard에서 terminal1이었고 결과 파일이 없다.
실패 stdout/stderr/intent/current를 보존했다. 이어 같은 소스·같은 guard의 두 새 자기 실행에서
ValueError의 **자기 Python traceback**에 남은 이미 주소 비출력 snapshot만 별도 수집했다.
제품 source/bytecode/check를 patch하거나 예외를 성공/Incomplete로 바꾸지 않았다. 원격 terminal은
두 경우 모두1이고 `actual-diagnostic.json`은 진단이지 성공 `actual-result.json`이 아니다.

| 두 실행의 원래 typed snapshot | 부모 참조 모두 종료·child 유지 | child 정상/SIGKILL 종료 뒤 |
| --- | --- | --- |
| page pending / 같은 양성 free | 1 / 0 | 0 / 1 |
| DMA pending / 같은 양성 unmap | 2 / 0 | 0 / 2 |
| 원래 child import pending / 같은 양성 release | 1 / 0 | 0 / 1 |
| 원래 backing exact link / 양성 link | 1 / 0 | 1 / 1 |

각 일곱 typed snapshot 오류0·원래 FD/creator match1·20 hook kernel/BPF missed0이고 마지막
root624 capture2/양성 파괴2·오류0이다. imported SGT의 unlinked1도 그대로 남기며 전체 linked로
정규화하지 않는다. trace75FD/export2FD/recipient socket·pidfd가 닫혔고 원래 child 종료를 확인했다.
각18 module SHA와 child reviewed source6 SHA는 최종 source와 일치한다.

그러나 **전체 probe는 둘 다 거절**이다. 정상은 OS captured170/create-entry171/create-return170/
free169/pending1/errors5, SIGKILL은171/172/171/170/pending1/errors3이다. 오류의 중첩/실패/재사용
등 정확한 원인은 미입증이다. 이를 ABA·cache·누수로 단정하지 않는다. OS errors0·완전 반환·
성공 probe로 보고하거나 원래 guard를 낮추지 않는다. typed 양성과 불완전 전체를 구분한다.
observer 또는 exporter process 상실·전체 preexisting/pool/deferred/peer·hardware drain·원래
S1/end/fence/완전 host FD-VMA·공식 user GPU/중앙 정산·ARM 설치 수용도 아직 아니다.

## 검증·보존

관련33파일 **2077 수집/2077 실행/2077 통과·신규89**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1661 전후SHA 일치/기존1654 불변·전체0다.
신규89는 수신 FD/root의 부분 생성·장치/UUID/mode·권한·응답 유실/재발행 금지·root drift·다른
process/thread·단회 정리, source 집합/크기/변조, private child ACK/FD namespace, 원래 trace와 두
whole-probe 정상/실패 포트다. 기존36 bytecode·원래 same-process ABI 회귀를 함께 확인했다.
초기432통과/1실패(TEST의 사전 권한 복구 시 재시도 가정) 뒤 시도 latch를 명시하고 예비433을
확인했으며 최종에 합산하지 않는다. 실제 전체 probe의 거절은 LOCAL 성공 수와 별도로 기록한다.

정적7개 명령/실제 exit code는 증거 verification에 기록한다. 사후 공식 사용자 TLS GET·Ready4/
restart0/runtime15 SHA·원래 Secret 비release/PVC/DB UID·node boot/helper·Unknown180µC/Credit
차단/예약active·source0/report없음/releasefalse를 확인했다. 보존35DB/운영SQL 접촉0·로컬 DB는
새 /tmp만·SQL001..062/uv.lock/원본11/동결/역사적 서명/민감 dump/oldGap 보존이다. RC source 고정
후 전체 회귀는 남으며 이번 전체 수집/실행0이다.

## 다음 필수 개발·시험

다음 **P1-O3/R2:** 원래 OS 오류5/3와 create-entry/return 불일치의 공개 ABI·중첩/반환 실패/세대 출처를 규명한다. ABA/cache/누수로 추정하거나 guard를 우회하지 않는다. 전체 target preexisting/pool/deferred/peer·exporter/observer 상실/경쟁/재시작→같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수다. 완료한 단순 child/자기 import 반복·oldGap/Unknown 소급 해제0다.
