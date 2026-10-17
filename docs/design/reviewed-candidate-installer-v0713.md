# v0.713 — 보정 후보712·닫힌 설치자·실제 server dry-run

개발 기준 `83abf448780ffcbf845ffb8927a392e485f0f23f` / schema062다. 후보 제품 source는 전수21492건을 통과한 `4e970bb43c47bae9fd7e4f7ba4133ba49865a950`, 새 후보 image는 `gpu-platform-pilot-runtime:local-v0712`다. [계약·실제 시험·원문 증거](../evidence/reviewed-candidate-installer-v0713-2026-10-17.json). 실제 제품690/수용694·철회697과 구분하며 첫 배포판은 미완료다.

## 최소 구현과 실패/경쟁/재시작 계약

기존 공식 release-only 설치자의 닫힌 목록은690까지였다. 생산 변경은 `scripts/update_release_pilot_runtime.py`에 검토된 **`v0.712` 한 literal 추가**뿐이다. 임의 최신/범위 선택·697 복구·검사 우회·새 installer/권위/회계기0이다. 현재 subject·cluster/namespace/node UID와 boot/Ready 재검사, Secret/Deployment CAS, 응답 유실/재시작의 현재 재대조, 멱등성·불변 영수증·non-release 보존 경계는 변경하지 않았다.

새 양성7건은 response-loss/replay1·same-schema dry-run/apply2·foreign 마지막 target1·쓰기 사이 subject/boot/namespace 상실3이다. 인접711/713·개행712의 외부 I/O 전 거절3건도 추가했다. **수정 전10수집/call/종료·3통과/7실패→후10통과**, 최종 관련14파일 **647수집/647 call/647종료/647통과·실패/오류/skip0**이다. raw collection/JSONL/report/JUnit ID/phase/결과·source1712 전후SHA를 대조했다. 양성 cluster/authority 포트는 TEST이며 fixture Ready를 실제 배포 수용으로 표시하지 않는다.

초기 관련647건의636통과/11실패도 보존했다. 로컬 TEST socket EPERM과 같은 생성 실패에 따른 competitor server 부재가 원인이었다. timeout·코드·기대값을 바꾸지 않고 로컬 합성 TLS를 허용한 새 출력에서 최종647건을 검증했다. 초기636·red/green10·이전 전수/관련 통과를 최종647에 더하지 않는다.

전체 정적10명령(Ruff/서식/mypy680·OpenAPI·podresources/NRI/CRI proto·문서/diff·수집)은 통과했다. 새 전체681파일 **21502개는 수집만·이번 변경 source 전수 실행/통과0**, 신규 case10이다. 제품 source4e970bb의 전수21492 통과는 유지하지만 이번 설치자/TEST 두 파일이 달라졌으므로 최신 전체 source의 통과로 소급하지 않는다. 나머지1710개 SHA·기존 SQL001..062/uv.lock/원본11/보존45는 불변이다.

## 동일 제품의 새 후보와 실제 dry-run

현재 wheel7/756-payload와 ARM whole 입력38은 변경 전후 동일하다. 이전 [ARM ELF3/v6 capsule](fixed-source-regression-arm-v0712.md)을 SHA 그대로 재사용했다. staging711·철회697을 relabel하지 않고 검토된 base0350에 새 정식 후보 태그712만 offline/no-pull 빌드했다. 고정 제품 source label4e970bb·version712, CPU RO/no-network/cap-drop ALL/no-new-privileges/uid10001/host mount0에서 payload756/import39/CLI27/의존31/pip check를 실제 대조했다. 기존 이미지8개를 보존했다. config ID `sha256:bfbf58c584c54b78ddc6f42ca74a0948d9d1ab7a06a5ffc7e635f897e1fc481a`는 registry digest가 아니며 tar/gzip SHA·manifest/config·압축 상한을 확인했다. gzip130993515바이트다. 이는 아직 실제 공급/배포나 RC 승격이 아니다.

실제 GET에서 양 GPU 노드 및 workstation2가 Ready, 기존690 제품4개 Ready/restart0·DB/OIDC Ready/restart0임을 확인했다. 이어 기존 승인 대상 `gpu-platform-pilot-release-v0580`의 **Secret1/Deployment4에만 server dry-run5건을 실제 수행**했다. 과거 수용690 manifest SHA·subject/cluster/namespace/node boot·Secret/Deployment UID를 고정하고 공식 현재 권한 재검사를 그대로 사용했다. runner는 GET/self identity 및 `replace --dry-run=server` 이외를 차단했다. 전후 Secret data/RV·Deployment UID/generation/spec/labels가 동일했다. Secret 원문은 메모리에서만 처리·출력/커밋/파일 저장0이다. server dry-run은 GET-only가 아니라 admission 요청이며 실제 persist0·image import0·Pod 재시작0이다. dry-run 성공은 새 candidate Ready/GPU/정산 증거가 아니다.

## 남은 조건과 다음 개발·시험

현재 설치자 소스를 고정해 전수1회와 같은 build의 공식 배포/설치자 현재 상태를 대조한다. 이후 **P1-O3/R2**의 남은 전달/core-hook 범위를 기존 승인·거절과 대조하고, 거절된 source/단일 ELF 전달을 다른 포장으로 우회하지 않는다. 같은 실제 user GPU/독립 allocation·end·fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit 정산·지원 다중노드/진척·ETA/중지/drain→동일 설치P2 공식 API/CLI/worker/access/복구→P3 지원 범위/장애/backup·restore/RPO·RTO/runbook/RC가 남는다.

원격 source/ELF·진단 반출·host 설치·실제 rollout/운영DB/보존35DB·새 hook/GPU/중앙 회계 효과0이다. 역사적 CRI 원인 미확정·실패 원문/native/서명/dump·oldGap/Unknown180을 보존하며 현재 권한/CAS/멱등성/불변 이력/원자 회계를 유지한다. OS/기존 설치 반복·선택 기능·Unknown 소급 해제를 추가하지 않는다.
