# 같은 설치의 실제 cleanup UID 복구 수용 — v0.577

기준 `18d88f7` / schema062. [직전 구현](user-serving-cleanup-object-recovery-v0576.md)을 같은 `gpu-platform-pilot-release-v0457` 설치에 공급했다. [증거](../evidence/user-serving-cleanup-pilot-acceptance-v0577-2026-10-12.json)는 실제 제품 image **v0.576/source18d88f7**와 이번 운영 도구/검증 기록 v0.577을 구분한다. 첫 배포판·실제 GPU/반환/비영 정산은 아직 미완료다.

## 공급과 영향 범위

source18d88f7의 wheel7/payload708을 exact SHA로 대조하고 검토된 기존 base/layer prefix에서 network-none/pull-false 이미지를 빌드했다. 실제 non-root/read-only/no-host-mount 이미지의 Python3.12.14·제품7·의존성31·CLI27·pip check와 source/lock을 확인했다. 개발 dependency-site bridge 수용과 구분한다. registry digest가 아닌 local config ID는 `sha256:605ee5b48475b38790f35a58204d5317ac7485b7c5ef05ca3519fe7a447fe6d4`다.

승인된 같은 `10.1.92.1:18766` TLS/Bearer·workstation1 한정 수신으로 압축물130,458,433bytes를 전송했다. 원래 head/ACK·import journal에서 Pod Succeeded/exit0와 노드 ref/config/current platform content를 검증하고 임시 ConfigMap/Secret/NetworkPolicy/Pod4를 원래 UID로 정리했다. 전송 ACK만으로 import/GPU/회계 수용을 선언하지 않았다. Pod가 아직 Running인 최초 검증과 완료 전 receipt 거절은 보존하고 실제 완료 후 수용했다. 별도 non-root/no-hostPath/no-GPU CPU smoke1의 exact marker/이미지와 원래 UID 정리도 수용했다. 이미지·원문·journal은 보존한다.

기존 공식 rollout 도구의 closed release 목록이 v0.523까지만 허용해 초기 dry-run/apply 입력을 **replace 전에** 거절했다. 검토한 v0.576 하나만 추가했다. 임의 release 허용·보호 gate 완화0이다. 같은-schema 비-release material 보존의 dry-run/apply, 응답 유실 후 동일 Secret/Deployment CAS replay와 미검토 v0.577의 네트워크 전 거절을 시험했다.

현재 subject/cluster/namespace·노드 UID/boot·helper와 update 권한을 다시 확인해 dry-run→image/release-only CAS→Ready4를 수용했다. 4Deployment UID와 기존 Secret UID·DB/OIDC/API TLS/cursor/catalog/scope/archive 비-release bytes·PVC UID/Bound·DB Pod UID를 보존했다. API/worker Pod UID는 정상 rollout으로 변경됐다. DB migrate/PVC/자격 회전·RBAC/PSA·host observer/native-root/kubelet/GPU·source CAS/epoch 변경0이다. 기존 host570/source13·4 공급을 반복하지 않았다.

## 실제 공식 cleanup과 중앙 회계

기존 배포 `92406351-09d3-45b1-8cc7-f41553574e29`, group `b522e6e5-6d6d-45d6-ba62-5eafbe41a030`만 사용했다. 새 Draft/project/attempt/route/authority·private SQL bind0이다. 실제 현재 owner stop과 비관리자403 뒤 공식 gpuctl `serving recover-object`가 원래 Create `40e5b883-bc66-496e-aff9-dbd4bf840428`/lease1·원래 manifest·같은 고정 transport의 두 GET을 재심사했다. 현재 관리자·CAS·감사·멱등성을 거쳐 **cleanup-only UID** `bd542f2e-9252-43e7-bd52-1cc7280b2af0`를 bind하고 기존 stop/Delete journal로 연결했다. 응답은 revision5, Create Unknown/실행 false/물리 반환 false/예약 해제 false다.

최초 CLI는 read-only `/tmp`에서 임시 credential leaf 준비에 실패해 **POST0**이었다. 승인 범위의 같은 API Pod private `/dev/shm`0700 directory/0600 leaf로 같은 key/body를 실행하고 자기 임시 leaf를 정상 정리했다. 새 writable mount·Secret·API 권한·host 변경0이다. 관리자/사용자 자격은 stdin/private leaf로만 전달하고 출력/커밋0이다.

기존 worker 첫 Delete는 Unknown을 기록했다. 조기 DB 검증의 Done 기대 거절을 보존했다. 기존 `reconcile/retry_delete`가 같은 Delete ID `79d55667-cda9-42d9-bcb7-2a493fac3cce`를 현재 lease로 조정해 **Done/epoch3**로 완료했다. caller driver/SQL로 상태를 강제로 바꾸지 않았다. 원래 Create는 Unknown/epoch1 그대로다. 중앙 group은 ApiAbsent/UID 보존, 배포 ExecutionUnknown6다. 현재 GET의 LWS404/그룹 Pod0는 **API 객체 부재만** 뜻한다. 원래 admission policy UID는 보존한다.

동일 key/body의 실제 CLI replay(정리 전후)는 원래 response와 동일했다. 실제 비관리자403(복구 전후)와 native DB TLS REPEATABLE READ READ ONLY에서 UID event1·감사1·Delete command1·Create Unknown1/Cancelled1, reservation/hold 각각 Unknown1/Released3, allocation/release authority·usage/ledger0을 대조했다. 실제 관리자 철회 시험은 이번에 수행하지 않았으며 로컬 현재 권한/철회/경쟁/재시작29의 증거와 구분한다. timeout/API404·Pod 종료·합성/NRI/ACK만으로 GPU 반환/fence·Unknown/Credit 해제0이다.

## 시험·보존·다음 필수 조건

최종 관련10파일 **320 수집/실행/통과**(신규4·동일 source·fail/error/skip0·경고2)다. 수집/JUnit은316 literal ID를 정확히 대조했고, 매번 임의 key/serial/signature를 생성하는 합성 certificate4는 subject/issuer·유효기간·SAN·BasicConstraints 계약 ID로 고유 대응했다. 원래 PEM bytes까지 같다고 주장하지 않는다. 전체581파일 **16,706 수집만/전수 실행0**이다. 직전 구현의379와 이번320은 중복29가 있으므로 더하지 않는다. 예비316·초기 운영 거절/조기 완료 기대는 보존하며 최종 합산0이다. 새 /tmp PostgreSQL 종료·source1,536 중 운영script/TEST2만 변경·native70·SQL001..062/uv.lock63·원본11/frozen45/서명 receipt·sqlite·직전45증거/private7,807를 대조했다. 기존35DB 접촉0이다.

다음 **P1-O3**는 이 실제 attempt의 독립 allocation/fence/raw/headACK·재전송/current·적격 물리 반환과 기존 중앙 회계 resolution을 연결하는 것이다. APIAbsent와 cleanup UID는 그 권위가 아니다. 이 Unknown 예산을 SQL/timeout으로 없애거나 새 프로젝트/Draft로 우회하지 않는다. 필요한 독립 권위가 충족된 뒤 actual checked/fresh/whole/GPU·다중 노드 학습/추론, 같은 설치 P2 공식 사용자/자격/복구, P3 운영/RC/최종 전수를 수용해야 한다. 선택 UI/HA/지원 확대·같은 승인 반복0이다.
