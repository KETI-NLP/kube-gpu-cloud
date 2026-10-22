# P2/P3 — 복구 CLI 포함 image의 실제 반입·CPU 검증

2026-10-23 / 제품 source `c34b29e212055272927e6041798e06a44aa32dc5` / 개발 schema064.
[현재 상태](status.md) · [검증](../evidence/pilot-recovery-image-2026-10-23.json) ·
[직전 독립 offline 설치](recovery-offline-install.md).

## 완료 범위와 경계

직전 검증 wheel7을 재빌드하지 않고 **877 payload의 새 로컬 image → TLS 전송 → workstation1 containerd
ref/content 확인 → 같은 image의 실제 no-hostPath/no-GPU CPU Pod → 임시5개 원래 UID 정리**를 수용했다.
실제 제품 Deployment4개는 원래 image85c34049·UID/spec/Ready 그대로이며 제품 rollout0다.
DB/schema·공유 Secret/금융/Unknown 재조회·새 dump·DB35·host 설정·RBAC·GPU 변경0이다.
민감 source365 raw/ACK/key 반출도0이며 기존 승인 부재 문제를 다른 경로로 우회하지 않았다.

새 후보 ref는 `gpu-platform-pilot-runtime:local-v0829-recovery-c34b29e`,
config ID는 `sha256:f542c21eda0bc6076c6260ce0a42ac3db3491f36cba4779a2ef7f756f1e5865e`다.
실제 imported OCI index manifest는
`sha256:322723a5c6d3795000ea06a581c7099729f3391116179f152b59a91d049f3ab8`다.
config ID와 manifest/registry digest는 별개다. 새 image는 node cache의 **후보**이며 제품 전환/RC가 아니다.
문서 커밋 때문에 동일 wheel을 다시 빌드하거나 완료 attempt를 재생성하지 않는다.

## 개발 호스트의 실제 image 검사

공식 Containerfile·검토된 base `local-v0350`의 config/layer prefix·network none/pull false를 사용했다.
context는 wheel7/release.json/Containerfile뿐이다. 이전 local image37개 ref/ID를 빌드 전후와 최종 감사에서 보존 확인했다.
기존 `InvalidDefaultArgInFrom` 경고1은 남았으며 명시 base 검증은 통과했다.

Python3.12.14/amd64·nonroot10001:10001·read-only/cap-drop ALL/NoNewPrivs·network none/host mount0인 실제 image에서
공식 verifier로 제품7/의존31·전체877 payload·import42·console27·복구 help3·pip check를 실행했다.
별도 installed import는 owner gate/current064·reader와 archive read-only/custody API의 존재를 확인했다.
이는 개발 호스트 Docker 실행이다. 클러스터 CPU smoke가 이 명령 전체를 다시 실행한 것으로 표시하지 않는다.

- tar314,611,712 bytes / SHA `24d680f613dba36fa8e8c1972b068b81d794faa7b71010c8c0ea29c21ca55435`.
- gzip132,051,500 bytes / SHA `b04fdcdca414babd8bcb789128daf72677ee1c7df32e948792db87d0aedba563`.

gzip 해제 hash·단일 tag/config·128MiB 이내를 대조했다. 원래 archive와 wheel은 보존했다.

## 실제 cluster 적용·정리

현재 `user-25cp2`·cluster/system/trial/product namespace UID·workstation1 UID/boot/Ready·기존 toolkit
helper96d9acc1/동일 image·RO host root와 현재 권한, 임시 이름4개 부재·제품4 Ready/UID/spec를 먼저 확인했다.
기존 승인과 동일한 코드 image 전송·임시 Secret/ConfigMap/정책/import Pod·CPU·UID 조건부 정리 범위다.
새 host observer/권한·노드 설정·source/issuer rotation은 없다.
전송은 기존10.1.92.1:18766/TLS·수신자10.1.92.11/32·정확 artifact hash/크기·420초 상한이다.
전송용 새 TLS/bearer와 Rancher 입력은 private0700/0600에만 보존했고 출력·커밋하지 않았다.

기존 materialize/renderer·서버 dry-run·내구 lifecycle/현재 권한·CAS/UID-RV·node verifier·CPU lifecycle을 재사용했다.
dry-run4 지속0 → 새 attempt 임시4 CREATE → 정확 TLS ACK·**원래 Popen 자연 종료 exit0** →
원래 importer UID `4cb9a62b-ed61-4bb0-8783-00ae63aca133`의 Succeeded/exit0/restart0 →
별도 helper ref/platform-content 확인을 구분했다.
Running 동안 같은 원래 Pod만 조회했고 timeout을 이유로 재전송/재생성하지 않았다.
진행 로그는 bounded private 보존·bool만 반환했다. tail에 hash 줄이 없는 것은 hash 실패나 성공의 증거로 사용하지 않았다.

CPU Pod UID `52558f0f-69df-4f2c-ac80-565731d0fe92`는 같은 config ID·Succeeded/exit0/restart0·완료 marker를 수용했다.
이 기존 smoke는 **canary module import와 image marker**이며 live 복구 데이터 처리·사용자 LWS·GPU 시험이 아니다.
임시5개를 원래 UID/RV로 정리하고 별도 GET13회로 부재·현재 주체/대상·제품4 UID/spec/Ready/옛 image ref를 확인했다.
node cache image·원문/자격/계획/journal을 보존했다. API 부재는 논리 정리이며 GPU 반환/fence가 아니다.

## 관련 시험·감사

최종 고정 source4015에서 기존11파일 **275수집/275 call/275통과**·825phase·JUnit37.86초·
실패/오류/skip0·경고2·원래 pytest/driver exit0·source 전후 동일이다.
최초 관련119·직전195는 합산0·전체 프로젝트 수집/실행0·생산/TEST 코드 변경0·신규 TEST0·새 wheel 빌드0다.
이미지/고정 help·역사062 호환, TLS/정확 artifact·인증/크기/hash/재전송 거절,
import/CPU의 유실·현재 권한/UID·경쟁/재시작·known UID 정리 시험과 actual 적용을 구분한다.
새 `/tmp/grimaget.G35UiHCU`의 PG pidfile0이며 보존35DB는 접촉하지 않았다.

원래 command/collection/phases/JUnit/terminal은 `/tmp/gp-recovery-image.GO3fY0GM/final`,
build/export는 `image-current`, 실제 전송/import/CPU/정리는 `supply`에 있다.
감사 `/tmp/gp-recovery-image.GO3fY0GM/audit-result.json` SHA
`e760a0bdce64360b681840ea42bd4e542967a32ee09a530c6e4be5e2d95bbc3a`/152자료다.
직전146/외부31·도구161/원래wheel7·SQL/lock/원본11·동결45를 보존한다.

## 다음 필수 개발·시험

이번 후보 image의 반입/CPU는 완료했다. 완료 절차를 반복하지 않고 보존된 ref/config/manifest/receipt를 재사용한다.
source365 두 파일·지정 목적지의 **명시 반출 승인**과 현재 재검사 → 실제 custody·같은 과거235
DB/archive/key reference·epoch/철회 계보 공동 복구가 남는다. 자동 목표 계속은 반출 승인으로 취급하지 않는다.
제품4 전환이 필요하면 현재 공급 head/Secret/역할/Unknown·schema064와 새 image를 대조하고 기존 공식 CAS 경로로 한다.
이번 기록은 제품 전환·운영 복구/장기 보관·실제 RPO/RTO를 수용한 것이 아니다.

P1 적격 원래 물리 복구 또는 구체 공유 위험 분리 → 같은 실행의 source-S1/독립 allocation·fence·
사용자 LWS/GPU 비영 중앙 정산·다중노드, P2 live 전체 여정과 P3 고정 동시/in-flight·운영 공동 복구/
custody/RPO-RTO·최종 전수/runbook/RC는 여전히 남는다. 새 tenant/source/SQL로 Unknown을 우회하지 않는다.
**첫 배포판 미완료**다.
