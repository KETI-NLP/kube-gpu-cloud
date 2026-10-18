# v0.724 — 승인된 Spark V6 설치·exporter-private 실제 검증

2026-10-18 KST. 제품 source `5bdb28375728f9a0d23adef22404dd334d7c72f2`/구현4a64082/schema062·CPU 제품718은 그대로다. [실제 봉인 증거](../evidence/arm-v6-export-private-acceptance-v0724-2026-10-18.json), [승인 범위와 과거 대기 기록](spark-v6-approval-scope.md). **첫 배포판 완료나 전체 GPU 반환 수용이 아니다.**

## 승인·환경·영향

인간 사용자의 명시적 Spark V6 capsule 전달·새 경로 설치·추가4hook 검증 승인을 받았다. 예전 자동 목표 재개나 WS1 CPU 반입 승인을 대신 근거로 삼지 않았다. 실제 시작 전과 각 변경 시 기존 namespace/UID·권한·node UID/boot·helper/DS·module 전체 SHA/build/BTF/ops/current·제품4 Ready/restart0·기존 경로/source를 재검사했다.

Spark는 ARM64/GB10·kernel7.0.0-1019-nvidia/driver580.178.04·기존 boot740756ad-e5bb-4547-8f43-85c3dba85604였다. OS/driver/firmware/reboot·기존 runtime/RBAC/CNI 교체·ELF/비밀 반출·DB35/수동 SQL·source/key/epoch 소급 바인딩·oldGap/Unknown180 해제는 하지 않았다. hostPID/AppArmor Unconfined/기존 capability·RO host root/RW 정확한 platform-parent의 기존 승인 envelope 안에서 GPU요청0·SA token 없음·deny-all 임시 installer를 사용했다. 추가 전역 kfree 관측은 짧은 자기 진단 구간에만 부착했다.

## 같은 공식 offline 설치물의 실제 설치

capsule138209280바이트·SHA256 `2a8bad96b2d074eafe0bfdef57feba600a8b963bbe2c31c8f2f74fef97d10e8b`를 재빌드하지 않고 전달했다. manifest SHA256 `10119a167f574eaca5585a9827dc9ad0c403de1963ed2d20c1794ef4553c2a00`·공식 installer SHA256 `e5e33a476caaebe0cff7f2b9ab868cda0f94fd7c049a2e4909b4b204d8c182a4`를 고정했다.

새 불변 prefix `/var/lib/gpu-platform/runtime-pilot-82264f3a8039fea0956e519055a0290d`에 공식 설치자를 단회 실행했다. payload756/wheel7/의존31/CLI27·regular46(45+manifest)·빈 layout/pin29·설치39모듈 SHA·V6 profile을 실제 대조했다. ARM native containerd/shim/uv 버전과 config dump exit0·private FD 없는 frontend 거절 exit2를 확인했고 daemon/runtime은 시작하지 않았다.

임시 installer Pod `runtime-whole-install-v0724-arm64`와 deny-all 정책을 원래 UID 조건으로 삭제하고 최종 GET 부재를 확인했다. 원래 RO helper로 새 prefix를 독립 재개방해 같은 설치 결과를 확인했다. 기존21prefix/196source·parent/Python inode/SHA·node boot/helper는 불변이며 stage는 비었다. **새 prefix와 원문은 보존했다.** 삭제한2개 임시 객체는 보존 대상이 아니며 필요하면 새 UID의 별도 검증 객체로 생성해야 한다.

## 실제 추가4hook — 좁은 수용

설치된 원래 모듈의 trace/context/compiled-profile/current/BTF/ops 경로를 사용했다. production overlay/TEST port/monkeypatch·실패 관측 재부착0이다. `dma_buf_export`/`kfree` 진입·복귀 **4hook/5map/17trace FD/새pin0**을 실제 kernel에 부착했다. 마지막 참조가 다른 thread에서 닫힐 수 있어 destroy는 원래 전역 dispatch이며 각 CPU에 중복 부착하지 않았다.

자기16KiB NO_MAP sysmem export1개만 사용했다. GPU compute/channel/VA/mmap 시험이 아니다.

| 실제 시점 | create entry/return | destroy entry/return | pending private 세대 |
| --- | --- | --- | --- |
| 원래 export FD 유지 | 1/1 | 0/0 | 1 |
| 원래 FD close·duplicate 유지 | 1/1 | 0/0 | 1 |
| 마지막 자기 duplicate close | 1/1 | 1/1 | 0 |

마지막 같은 private 세대의 positive free-return1·errors0·초기/최종4link coverage 동일·kernel_probe_missed/BPF_recursion_missed0을 확인했다. 실제 trace 구간0.635610718초·자기17FD close 후 각각 EBADF 확인·재부착0이다. 자기 process의 제한된 deadline/affinity는 복원했으며 기존 pilot/pytest process에 attach/신호/재시작하지 않았다. 주소/driver ELF를 밖으로 내보내지 않았다.

**수용은 exporter-private 메타데이터의 실제 같은 세대 free 관측뿐이다.** backing/client/device cleanup·whole target completeness·physical release·accounting/execution authority는 원래 report의 false를 유지했다. 균형 counter·API404·Pod 종료·ACK·합성 fixture로 독립 allocation/end/fence/물리 반환을 만들지 않았다.

## 짧은 성능 진단과 제품 보존

같은 자기 CPU의 `/proc/self/stat` stat3batch×2000ops에서 중앙값은 전871.938ns/op·부착1118.883ns/op·후874.802ns/op였다. 부착/전 **1.283213944배(약28.32%, 약247ns/op 증가)**다. 짧은 자기 microbenchmark이며 대표 사용자 부하·노드 전체 성능/SLA 통과가 아니다. 장기/전체 V6 성능 수용에는 별도 고정 부하/현재성/누락 검증이 필요하다.

후속 실제 같은 사용자 TLS GET·설치39 SHA·제품718의 원래4Pod/Deployment UID Ready/restart0·node boot/helper·DB/PVC/non-release 보존을 확인했다. 기존 ExecutionUnknown/rev6·예약active·Unknown180µC/Credit held180/차단·source0/report없음/releasefalse가 그대로다. 새 회계기/중앙 mutation/Unknown 해제0이다.

## 실제 종료·시험 집계·원문

private root `/tmp/gp724-spark-v6.uEVad2MR`의 preflight29847/deploy65961/running-ready5641/advance39729/component8680/close77925/current25250은 모두 actual exit0이다. token 준비·독립 `audit.py`도 exit0이며 하위 actual terminal38개가 exit0이다. 원래 종료 handle/writer는 재poll/재실행하지 않는다. 봉인 JSON은 안전한 component/설치 집계와 참조별 path/bytes/SHA만 공개하며 자격/key/원래 API 응답 원문은 공개·커밋하지 않는다.

생산/TEST 수정0·새 pytest 수집/실행/통과0이다. 같은 source의 이전 고정 전체681파일 **21512수집/call/종료/통과·실패/오류/skip0**는 [이전 수용](corrected-candidate-full-closure-v0721.md)의 결과이며 이번 실행 수에 합산하지 않는다. source1713·SQL001..062/uv.lock·원본11/동결45를 보존한다. 문서와 봉인 원문은 별도 검토·커밋 후 재검토한다.

## 미완료 조건·다음 개발과 시험

1. **P1-O3/R2:** 같은 승인 범위로 전체 V6 42hook/44map/170trace FD/128pin의 원래 capture·owner-loss·keyless 같은 receipt 복구를 실제 검증한다. 기존 source196/oldGap를 새 payload에 자동 소급 바인딩하지 않는다. verifier/current/zero-miss·실패/재시작·원래 자기FD/pin 정리와 성능을 구분해 수용한다. 이번4hook/새pin0은 그 전체 시험이 아니다.
2. 같은 실제 사용자 GPU/LWS·독립 allocation/end/fence/전체 inventory/host FD-VMA·S1/raw/archive/headACK/replay/current를 기존 중앙 **비영** usage/release/원장/Credit에 연결하고 지원 다중노드 학습/추론·진척/ETA/중지/drain을 수용한다. 자기16KiB 진단을 사용자GPU/비영 정산으로 세지 않는다.
3. 동일 설치의 P2 공식 offline/TLS/분리 DB역할/migrate→DB-owner bootstrap→check/API/CLI/worker 사용자 여정·복구, 고정 범위 P3 장애/upgrade/backup·restore/RPO·RTO/runbook/RC를 끝낸다.

동일 승인 재요청·OS/완료한 설치/CPU/전수 반복·선택 기능을 추가하지 않는다. 제품718/697 철회·oldGap/Unknown180 보존·과거 정확한 Finish/Begin/CRI 원인 미확정·첫 배포판 미완료를 유지한다.
