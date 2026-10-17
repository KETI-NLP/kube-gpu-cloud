# v0.722 — 후보718 실제 공급·동일 pilot 기동 수용

개발 기준 `8fb82af` / 제품 source `5bdb28375728f9a0d23adef22404dd334d7c72f2` / 구현 `4a64082` / schema062다. [실제 원문·독립 대조](../evidence/candidate718-pilot-acceptance-v0722-2026-10-18.json). 실제 pilot 제품 image는 이제718이며697은 계속 철회다. Spark host의 새 V6 설치·사용자 GPU·중앙 비영 정산과 첫 팀 사용 배포판은 아직 수용하지 않았다.

## 기존 승인 범위와 영향

현재 동일 사용자/cluster/v0580 namespace·양 node UID/boot/Ready·원래 helper/DS·제품4/DB/Bound PVC·쓰기 권한을 최초 및 갱신 전 재검사했다. 기존 승인 TLS10.1.92.1:18766→workstation1 10.1.92.11/32·공식 import4개/CPU smoke1개·원래 Secret1/Deployment4 release-only CAS만 사용했다. 정상 서비스 시작의 운영DB 연결은 있으나 수동 SQL·migrate·보존35DB·새 RBAC/observer/source/key/epoch·Spark host/GPU 변경0이다.

과거 거절된 source/단일 ELF 전달을 재시도하거나 새 capsule로 우회하지 않았다. WS1 CPU image 공급은 별도 미해결 Spark 관측 code 전달/새 전역 core hook을 승인하거나 실행하는 단계가 아니다. 기존 공식 템플릿을 SHA로 검증하고 경로·후보 metadata·현재690→718/version literal/import 수만 정확히 치환했다. 제품/TEST 코드는 바꾸지 않았다.

## 실제 공급·기동·현재 API

같은 [전수21512건 통과 소스](corrected-candidate-full-closure-v0721.md)의 [원래 CPU 후보](fixed-source-offline-candidate-v0719.md)를 재빌드하지 않았다. 일회성 TLS/bearer 전송의 gzip130995000바이트/SHA `4ee16cccfcfda2f250e833d54d36911bd3b80874a53da257acca4336d937a47b`·원래 tar bytes/SHA·ACK를 확인했다. config ID `sha256:4671f91154d7af249897e5d52d13f912810c9e41a794e57d6b8f9cb37aa4c2c6`는 registry digest가 아니다. 원래 서버와 import Pod는 actual exit0·Pod Succeeded/restart0이고 canonical ref/content 검증도 통과했다.

GPU 요청·hostPath 없는 비-root/RO CPU smoke는 같은 image의 marker·Succeeded/exit0/restart0으로 수용했다. import4/smoke1은 원래 UID/current 권한/journal로 정리한 뒤 별도 최종 GET 부재·서버 exit0/listener 부재를 확인했다. 이미지·역사 원문은 보존하고 전송 자격은 재사용하지 않았다. 임시 API 객체 부재나 CPU 종료는 GPU 물리 반환/fence 증거가 아니다.

최종 server dry-run 뒤 기존 설치 Secret의 release material과 Deployment4 image만 CAS 갱신했다. 제품4 Ready/restart0·실제 설치39모듈 SHA·사용자 API TLS GET·멱등 재검증의 동일 Pod/ReplicaSet UID를 대조했다. 같은 원래 실행은 ExecutionUnknown/rev6·예약 active·hold Unknown180µC/Credit held180·차단·source0/report 없음/release false를 유지했다. DB/PVC/Secret non-release·node boot/helper·oldGap/기존 host prefix도 보존한다.

## 초기 거절과 최종 결과 구분

import와 smoke의 초기 정리 영수증은 DELETE 응답 직후 양성 부재 확인 전이어서 거절됐다. 원래 journal의 후속 부재 확인으로 완결했으며 smoke DELETE는 실제1회·재생성/재발행0이다. 정리 영수증이 없는 동안 시작한 최초 release dry-run도 FileNotFoundError로 공식 runtime.run/서버 dry-run/쓰기 전에 중단했다. 초기 오류/원문은 보존하고 통과로 가산하지 않는다. 완결 후 수행한 최종 dry-run/apply/rerun·현재 API 검증·독립 감사는 actual exit0이다. 초기 선행 호출은 불필요했고 이후 단계는 완료 영수증을 확인한 뒤에만 진행한다.

신규 pytest 수집/실행/통과0·생산/TEST 변경0이다. source1713·SQL001..062/uv.lock/원본11/동결45 보존·독립 감사 exit0이며 같은 제품 소스의 이전 전체21512수집/call/종료/통과를 이번 실행으로 합산하지 않는다. 문서만 변경한 증분은 문서 검증·검토·커밋·clean 작업트리로 마무리한다.

## 다음 개발·시험과 미완료 조건

**P1-O3/R2:** 같은 build의 공식 불변 ARM V6 설치·실제 관측 code 전달과4개 추가 hook/5map/17FD/13pin·전역 dma_buf_export/kfree 영향 범위를 기존 승인·거절과 대조한다. 이번 CPU 공급으로 Spark 새 host 설치/권한을 얻었다고 추정하거나 거절된 전달을 재포장하지 않는다. 준비한 ARM/AMD capsule과 공개 ABI 대조는 실제 hook/BPF verifier/free/전체 inventory/authority가 아니다.

같은 실제 user GPU의 독립 allocation/end/fence/전체 inventory/host FD-VMA·S1/raw/archive/headACK/current→기존 중앙 비영 usage/release/원장/Credit·지원 다중노드/진척·ETA/중지/drain을 수용해야 한다. 이어 동일 설치P2 공식 offline/TLS/분리DB/migrate→DB-owner bootstrap→check/API·CLI·worker/access/복구와 P3 고정 지원 범위의 동시 사용자·장애/upgrade/민감 backup·restore/RPO·RTO/runbook/RC가 남는다. 과거 정확한 Finish/Begin/CRI 원인 미확정·oldGap/Unknown180을 보존하며 OS/CPU 반입·전수 반복·선택 기능·새 권위/회계기·Unknown 소급 해제를 추가하지 않는다.
