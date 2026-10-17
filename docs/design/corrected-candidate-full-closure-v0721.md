# v0.721 — 후보718 고정 소스의 전체 회귀 실제 종료

제품 소스 `5bdb28375728f9a0d23adef22404dd334d7c72f2` / 구현 `4a64082` / schema062다. [원래 종료 코드·독립 대조·봉인 원문](../evidence/corrected-candidate-full-closure-v0721-2026-10-18.json). 생산/TEST 변경·이번 문서 증분의 신규 pytest0이며 첫 팀 사용 배포판은 미완료다.

## 실제 완료한 검증

원래 coordinator77364가 실제 exit0으로 종료했고 worker8개도 모두 exit0이다. 전체681파일 **21512수집/21512 call 실행/21512종료/21512통과·실패0/오류0/skip0**이다. 오래 걸린 V4 두 사례와 ACK 유실 사례도 원래 같은 실행에서 통과했다. 관측 timeout을 종료로 해석하거나 전수를 재시작·attach/신호·기대값/제한 시간을 변경하지 않았다.

원래 handle의 exit0 관측 후에만 준비된 감사기를 단회 실행했다. 감사92547 actual exit0·raw collection/JSONL/report/JUnit ID·각 setup/call/teardown·원래 shard별 파일 순서·중복/누락 없음·source1713 전후SHA/동결45를 독립 대조했다. 각 worker 통과 수는2378/2601/2631/2725/2773/2781/3060/2563으로 합계21512다. 과거 전수·관련782·단독/순서 진단·부분 통과는 합산하지 않는다. **종료된77364를 다시 poll/재시작하지 않는다.**

원래 실행 명령은 개발용 격리 Python으로 `nice -n19 .../run-full.py 5bdb28375728f9a0d23adef22404dd334d7c72f2`였고, 실행기는 현재681파일/8개 비중복 shard와 새 `/tmp` PostgreSQL fixture만 사용했다. TEST 전용 GOFLAGS=-buildvcs=false와 별도 source SHA 출처를 유지했다. 보존35DB/actual cluster/GPU/중앙 정산 효과0이다. 이 문서 기록을 위해 새 전수를 실행하지 않는다.

## 같은 배포물과 실제 제품의 구분

같은 source의 [후보718·양 아키텍처 native/capsule](fixed-source-offline-candidate-v0719.md)과 [기존5대상 실제 server dry-run](current-candidate-pilot-dryrun-v0720.md)은 준비됐다. 빌드/admission 당시 `pending` 필드는 봉인된 역사 snapshot으로 보존하고 이번 종료 기록이 현재 전수 대기만 종료한다. 과거 metadata나 예전 capsule을 보정된 것처럼 재표기하지 않는다.

실제 제품은 마지막 image690/수용694·697 철회이며 후보718의 실제 전달/host 설치/rollout/GPU/비영 정산0이다. 로컬 전수 통과는 물리 반환/독립 allocation·fence/실제 클러스터 수용의 권위가 아니다. 역사적 Finish/Begin/CRI 정확한 원인 미확정·SQL001..062/uv.lock/원본11/동결45·native/서명/dump·oldGap/Unknown180을 보존한다.

## 다음 개발·시험

reader 실제 종료 뒤 검토·커밋 후 재검토·문서 chain719/720/721의 **9ecbb9d main fast-forward 통합을 완료**했다. [통합 후 독립 대조](../evidence/v0721-main-integration-2026-10-18.json): source1713/보존45·봉인358개 고유 참조·양 작업트리 clean이다. 제품 구현·새 전수·실제 배포 효과0이며 통합 기록의 후속 문서 커밋도 같은 제품 소스를 유지한다.

이어 같은 build의 현재 환경·기존 실제 전달 승인/거절·core-hook 영향 범위를 대조한다. 거절된 source/단일 ELF 전달을 새 capsule로 재포장하거나 우회하지 않는다.

다음 **P1-O3/R2**는 같은 실제 user GPU/독립 allocation/end/fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 usage/release/원장/Credit과 지원 다중노드/진척·ETA/중지/drain이다. 이어 동일 설치P2 공식 offline/TLS/분리DB/migrate→DB-owner bootstrap→check/API·CLI·worker/access/복구와 P3 고정 지원 범위 장애·upgrade·민감 backup/restore/RPO·RTO/runbook/RC를 수용한다. 완료된 OS/빌드/전수를 반복하거나 선택 기능·새 회계기·Unknown 해제를 추가하지 않는다.
