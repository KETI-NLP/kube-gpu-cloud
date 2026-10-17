# v0.706 — 설치된 Finish 불확실 오류 계약 보강, 전수 실패 미해결

기준 branch `62a2292` / schema062. 새 TEST 파일만 추가하며 생산 Python/Go·기존 fixture/CLIENT·원래 제한 시간·권한·회계는 변경하지 않는다. main `62948bd`의 전수는 같은 실행을 보존한다. [검증 증거](../evidence/installed-finish-uncertainty-v0706-2026-10-17.json)의 진단·관련 시험·전체 수집을 구분한다.

## 원래 실패와 아직 모르는 것

원래 main629/source1710 전수가 실제 종료됐다. [종료 대조 증거](../evidence/integrated-regression-failure-audit-v0706-2026-10-17.json)는 **21490 수집/call/종료·21488 통과/2실패·오류/skip0**, 원래 coordinator74763 exit1과 독립 audit exit0을 구분한다. raw collection/report/JUnit·8개 실제 terminal·source1710 전후SHA를 대조했으며 긴 V4 두 항목도 재시작 없이 통과했다. 원전수가 성공했다는 뜻이 아니며 종료된74763을 다시 poll하거나 결과를 보정 source로 재표기하지 않는다.

원전수의 main reader가 모두 종료된 뒤 완료된 v705/v706 TEST 보정 및 검증 기록을 **e4917da main 정상 fast-forward로 통합 완료**했다. [통합 대조](../evidence/v0706-main-integration-2026-10-17.json)는 source1711의 branch/main 동일 SHA·이전 private 원문·원본11/보존45·SQL001..062/uv.lock을 확인한다. 통합 완료 기록은 문서만 변경했고 보정 source1711은 이전 관련 시험 당시와 동일하다. 원본629의39파일 순서 재현48746은 독립 작업트리 source만 읽으며 통합으로 변하지 않는다. CRI 원인 보정과 보정 source 전수는 여전히 남아 있으므로 후보 승격·새 전수 반복은 하지 않는다.

main 전수에서 `test_installed_client_to_published_original_owner_and_factory`의 `finished-denied` 확인 대신 `{'calls': 2, 'state': 'error'}`가 나왔다. 바깥 `CRIOriginError`만 보지 않고 원래 내부 Assertion 위치와 call 실패를 별도 불변 추출본으로 보존한다. 원래 gRPC deadline 기대값 실패와 합쳐 현재 알려진 전수 실패는 2건이다. v705의 grpc 보정이 이 CRI 실패의 보정이라고 주장하지 않는다.

변경 없는 원래 생산 소스의 별도 4회 진단 중 한 번에 바깥 `CRIOriginError`와 서버의 `control-request`/sequence2/Finish 미수신이 관측됐다. 그 첫 진단은 내부 예외 위치를 수집하지 않았으므로 **원래 line194 Assertion과 동일 원인이라는 증거가 아니다**. 같은 원래 Go 실행물의 예외 위치 포함 대조8회, 단계명·시간만 추가한 일회용 Go 복사본의 4회+8회에서는 실패가 재현되지 않았다. 정상 종료만으로 원래 전수 실패를 통과 처리하거나 원인을 시간 초과·부하·peer 변경 중 하나로 단정하지 않는다.

이 24회는 관측용 harness이며 원래 시험 자체의 결과는 정상23/래핑된 오류1이다. harness의 관측 완료를 제품 시험24통과로 표시하지 않는다. 앞선 sandbox 설정 오류4건과 복사본 VCS stamp 빌드 설정 오류4건도 별도 보존하며 관련 시험에 합산하지 않는다. 진단 복사본에만 `-buildvcs=false`를 사용했고 제품/관련 시험의 원래 VCS stamp는 유지했다. main 소스·원래 worker·기존 원문을 변경/attach/신호/재시작하지 않았다.

## 새 실패 계약 시험

`tests/test_runtime_cri_launch_finish_loss.py`는 원래 설치된 Go client→게시된 같은 original owner/factory 경로에서 다음 두 가지를 주입한다.

- Finish ACK 전송 손실: 서버는 `finish-ack`의 닫힌 진단을 기록하고 client는 `error`로 끝난다.
- 다른 요청 digest의 ACK: ACK는 전송됐지만 client는 거절한다. 서버 진단이 없더라도 client가 ACK를 수용했다고 추정하지 않는다.

두 경우 모두 원래 factory/node/journal 이력·게시 레코드 원문과 inode가 유지되고, native/GPU 실행0·Finish 시도1·동일 helper의 추가 제어 요청 거절을 확인한다. 이미 받아들인 control은 stop 뒤 취소하지 않고 drain한다. **이 명시적인 음성 시험만 `error`를 요구하며, 기존 양성 시험의 `finished-denied` 기대값을 넓히거나 바꾸지 않는다.** 일반 오류는 원래 native 결과의 확인도, physical return/fence/정산 권한도 아니다.

제한 시간을 늘리지 않았다. 새 TEST의 60초는 기존 helper처럼 여러 단계를 기다리는 관측 한도일 뿐 native/RPC deadline이나 effect 취소·Unknown 해제 근거가 아니다. 기존 사용량/release·원장·Credit 경로와 현재 권한/CAS/불변 이력은 그대로다.

## 실제 검증 수준

신규 단독2건은 실제 로컬 Go/Python/kernel 경로에서 수집2/call2/종료2/통과2·실패/오류/skip0이다. 최종 관련5파일은 별도 고정 source1711에서 **73 수집/73 call 실행/73 종료/73 통과·실패/오류/skip0**으로 실제 종료됐다. 비중복2shard/각 worker와 coordinator exit0·collection/report/JUnit exact·source1711 전후SHA를 확인했다. 단독2·관측24·이전 v705 관련170과 합산하지 않는다. 원래 publisher32 CAS·동일 record 재시작 및 control/진단 소비 파일도 포함하며 source1711 중 기존 v705의1710개는 불변이다.

정적9개 관문·mypy680 오류0을 확인했다. 새 전체681파일 **21492개는 수집만·새 source 전체 실행/통과0**이며 원래21490 case 집합과 신규2개를 대조했다. main의 진행 중 부분 통과는 새 branch의 전수 통과가 아니다. 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/정산0·첫 배포판 미완료를 유지한다.

## 다음 개발·시험

후속 문서 기록의 [추가 진단 증거](../evidence/cri-failure-context-diagnostics-2026-10-17.json)는 원인 재현 실패도 그대로 남긴다. production source1710은 보존하고, 일회용 Go 복사본4파일에 단계명·시간만 기록한 고정4×4 harness에서 원래 내부 Assertion과 일치하는 실패는0이었다. native/RPC 제한·권한 검사를 바꾸거나 그 복사본을 배포하지 않았다.

이어 변경 없는 원래 Go/Python에서 full-1 shard의2378건 수집/import 문맥으로 목표1건만 실행하고, 단독 문맥의 같은1건과 대조했다. 둘 다 정상 종료했다. 바로 앞 CRIOwner 모듈→launch-owner 모듈의 원래 순서42건도 정상 종료했다. 이16+2+42를 v706 관련73 또는 최신 전수 통과에 가산하지 않는다. 단순 collection/import 문맥과 직전 두 모듈의 순서만으로는 원인을 설명하지 못했으며, timeout·EINTR·peer drift·원래 factory 실패 중 어느 것도 역사적 원인으로 특정하지 않는다.

다음 범위는 원래 실패까지의 정확한39파일 순서를 원본629의 독립 작업트리에서 **한 번** 재현하는 것이다. 목표 시험에서 original factory의 실제 반환/실패 위치와 node/bound 여부를 비공개 로컬 진단으로 수집한다. 결과에 따라 원래 Finish 전에 발생한 생성 실패인지, 실제 Finish/current 실패인지 구분한다. 작성 시점 session48746/PID3381222는 실행 중이며 결과/통과는 미입력이다. 원전수74763을 중단·재시작한 것이 아니고, main 종료 후에도 독립 진단 소스만 고정하므로 main source reader로 오인하지 않는다. 해당 진단의 새 로컬DB가 필요한 경우 원래 fresh `/tmp` fixture만 사용하며 DB35·클러스터·GPU·원장 변경은 없다.

우선 **CI/P1-O3:** 원래 전수 실제 종료와 모든 실패 원문을 대조하고, CRI 실패의 정확한 조건을 규명·보정한다. 관측 만료로 기존 전수를 다시 시작하거나 좁은 관련 통과로 후보를 승격하지 않는다. main이 읽히는 동안 이 branch만 수정하며, main 및 통합 대상 branch를 읽는 source reader의 실제 종료를 확인한 뒤 통합 가능 여부를 판단한다. 별도 원본 작업트리만 읽는 순서 진단까지 main reader로 간주해 불필요하게 결합하지 않는다.

이어 고정 보정 source 새 전수→새 공식 offline 배포물/설치자 검토→같은 build의 독립 allocation/end/fence/전체 inventory/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→동일 설치 P2 공식 여정/복구→P3 장애·backup/restore·RPO/RTO/runbook·RC다. 완료한 OS/펌웨어·설치를 반복하거나 oldGap/Unknown180을 소급 해제하지 않는다. SQL001..062/uv.lock·원본11/보존45·native·역사적 서명 원문/민감 dump는 보존하며 DB35 접촉0이다.
