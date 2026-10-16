# v0.676 — 후보675 실제 공급·같은 설치 기동 수용

기준 `a8b677c` / schema062. [검증 증거](../evidence/runtime-candidate-pilot-acceptance-v0676-2026-10-16.json). 개발676은 기존 공식 release-only CAS 설치자의 검토된 `v0.675` literal과 관련 시험만 추가한다. 실제 제품은 고정 source `8d66ad3`의 image675이며 개발676을 제품 소스라고 표시하지 않는다. v675의 offline AMD packaging을 이번 실제 공급과 구분한다.

## 계약·환경·허용 영향

기존 cluster `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 사용자 `user-25cp2`, v0580 제품 namespace와 기존 system/trial namespace, workstation1/Spark node UID·boot·원래 helper/DS 신원을 현재 GET/권한 검사로 대조했다. DB Pod UID·PVC2개 Bound·제품4 Ready와 schema062 설정을 확인했다. 스키마 변경/수동 SQL·35DB 접촉은 없다. 정상 제품 기동·API 조회의 운영DB 연결을 'DB 접촉0'으로 표시하지 않는다.

기존 승인 artifact TLS endpoint `10.1.92.1:18766`·workstation1 IP 제한·임시 Secret/ConfigMap/NetworkPolicy/import Pod→containerd import/ref-content→CPU smoke→기존 Secret release material와 Deployment4 image CAS 갱신을 수행했다. 새 RBAC/host mount/OS/observer/source/key/epoch·GPU 권한을 추가하지 않았다. non-release Secret·CA·DB/보존 PVC·기존 이미지/호스트 prefix를 유지한다. 매 단계 현재 권한·target UID/boot·CAS·원래 journal/알려진 UID 정리를 재사용한다.

## 실제 공급·정리·같은 설치 검증

고정 candidate `gpu-platform-pilot-runtime:local-v0675`의 config-ID는 `sha256:bb0fbb063662b4854695423ac0d4458c1eaa97ebcb96ceab6893208d4f23e7b9`다. config-ID와 실제 import manifest digest를 혼동하지 않는다. 원래 tar/gzip/manifest SHA와 TLS ACK를 검증했다. 원래 import Pod UID `f0b82c10-4057-400a-aedd-fc4acbad2d48`의 Succeeded/exit0/restart0 뒤 canonical ref/content를 별도 검증했다. CPU smoke UID `f7cecb00-5835-403a-a270-5256b5d83fb8`는 no-hostpath·GPU 요청 없음·Succeeded/exit0/restart0·marker를 확인했다. 이는 실제 사용자 GPU 검증이 아니다.

원래 import4개와 smoke1개는 현재 권한·원래 UID 조건으로 정리했다. DELETE 응답만으로 정리를 완료하지 않고 journal의 후속 GET absence receipt를 확보했다. 후속 읽기 전용 검사에서도5개 이름이 없고 전송 listener18766이 없었다. 이미지와 원문은 보존한다. API 객체 부재는 물리 반환/fence 증거가 아니다.

공식 server dry-run 뒤 image-only rollout이 성공했다. API/worker/user-serving-worker/serving-scope-worker4개 Ready/restart0·같은 candidate config-ID를 확인했고, 멱등 재실행의 Pod/ReplicaSet UID는 적용 receipt와 같았다. 설치 핵심 import28개의 실제 파일 SHA를 현재 source와 대조했다. 기존 사용자 자격으로 같은 API TLS를 검증해 원래 deployment `ExecutionUnknown`/rev6·예약 active, hold Unknown180µC·Credit held180/차단·meter source0/report 없음/release false를 확인했다. 기존 Gap/Unknown을 새 source나 포장 성공으로 해제하지 않았다.

처음 import verifier는 Pod가 아직 Running이어서 exit1로 거절했다. 같은 원래 Pod의 terminal을 관찰한 뒤 다시 검증했으며 import를 재시작하지 않았다. terminal/DeleteIntent 뒤 불필요한 Observe와 absence receipt 전 rollout dry-run도 각각 exit1로 거절했다. 원래 실패 기록을 보존했고, 같은 정리 journal의 후속 GET으로 absence를 완결한 뒤 dry-run/적용했다. 관찰 실패를 effect 재실행 허가로 쓰지 않았다.

## 임시 전송 자격 출력 사고와 대응

agent 진단의 과도한 glob가 Secret manifest까지 읽어 **임시 artifact 전송 bearer의 base64 원문을 도구 출력에 포함했다**. agent의 실수이며 '비밀 출력0'으로 기록하지 않는다. 제품/OIDC/Rancher 자격과는 별개의 artifact 전송 자격이다. 값은 문서·증거·Git에 복사하지 않는다.

원래 서버 프로세스는 이미 정상 exit0으로 종료돼 있었고, 동일 프로세스 신원 확인 과정에서 부재를 확인했다. 다른 프로세스를 종료하지 않았다. listener18766 부재, 원래 Secret UID `68562ce5-e50e-434a-965c-af280e0583d6`의 journal 정리·후속 이름 부재를 확인했다. bearer 재사용·서버 재시작0이다. 과거 private 원문을 지우거나 제품 자격을 임의 회전하지 않았다. 이후에는 raw plan/Secret/glob를 출력하지 않고 명시적 허용 필드만 읽는다. private 자료는 접근 제한된 기존 `/tmp/gp676.Ofpxc2Gg`에 보존하며 공개 증거에는 경로·크기·SHA만 남긴다.

## LOCAL ARM 준비와 실제 수용 경계

고정 upstream1409 SHA를 보존해 기존 공식 overlay의 ARM64 containerd/shim/frontend3개를 offline 빌드했다. 같은 source의 product wheel7·dependency31·payload745와 새 pair를 v6 capsule로 준비·로컬 unpack/검증했다. capsule SHA `429b352c05ed3d67e5d1a3a08b536c202afc60b52ba600091d2b1489a38b629a`, 새 불변 prefix `/var/lib/gpu-platform/runtime-pilot-7e532bf3855d5e0eafe75e3b12da465f`다. credentials/keys 포함0·ARM 실행0·host 설치0이다. 기존 v586 prefix를 덮어쓰거나 현행 daemon/CNI/노드 설정을 바꾸지 않았다. 로컬 capsule 검증을 ARM fresh offline install/사용자 GPU 수용으로 승격하지 않는다.

## 최종 시험·보존·다음 필수 티켓

관련13파일 **525 수집/525 실행/525 통과·신규10**, 경고2·실패/오류/skip0·collection/JUnit 정확 일치다. same-schema/archive/non-release 보존, 응답 유실·재시작, 쓰기 전 마지막 target drift·쓰기 사이 권한/boot/ns 상실, 미검토 release/개행 거절과 공급/import/smoke 회귀를 포함한다. source1676의 시험 전후 SHA 일치·변경2/기존1674 불변이다. 최종 소스의 전체 프로젝트 수집/실행0이며 이전 source의 전체 통과를 합산하지 않는다. 로컬 DB는 새 `/tmp`만 사용했다. SQL001..062/uv.lock/원본11/동결45/역사 서명/native/upstream/dump/기존 이미지·prefix/oldGap/Unknown180을 유지한다.

다음 **P1-O3/R2**는 준비된 ARM capsule을 새 불변 prefix에 공식 설치·fresh offline import 검증하고, 공식 V3 profile의 같은 원래 사용자 GPU/S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK를 기존 중앙 비영 정산에 연결하는 것이다. 실제 allocation/fence·전체 GPU 반환·사용자 GPU 실행/다중노드·중앙 비영 정산/P2 전체/P3/RC는 아직 미완료다. 완료한675 공급이나 자기 컴포넌트 실험을 반복하지 않는다. 이어 지원 다중노드 학습·추론/진척·ETA/중지·drain→같은 설치 공식P2 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수이며 첫 팀 배포판은 미완료다.
