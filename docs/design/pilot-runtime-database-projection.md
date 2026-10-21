# v0.829 후속 — runtime DB 자격 격리와 실제 공급

2026-10-22 / schema062. 기준 `54449a3`. [증거](../evidence/pilot-runtime-database-projection-2026-10-22.json).

## 원인과 이번 변경

이미 승인된 개발 클러스터 범위는 재승인 없이 현재 신원과 영향을 검사해 진행한다. 로컬 실행 sandbox의 소켓 제한,
Kubernetes 객체의 정확한 shape 불일치, 실제 GPU 반환 근거 부족을 구분한다. 하나를 다른 권한 부족으로 보고하거나
GPU 수용 공백 때문에 독립 구현을 모두 중단하지 않는다.

이전 SELECT-only 실제 pilot 검사에서 DB 역할5/schema062는 통과했지만 API UID10001이 migration DSN도 읽을 수 있었다.
SQL 역할 분리와 파일 자격 격리는 별개다. 기존 renderer의 runtime4는 자기 역할의 DSN만 메모리 volume에 복사한다.
관리 migrate/bootstrap/check 작업은 기존 다섯 자격을 유지한다. `cp --no-preserve=mode`와 umask077로 중간 복사에도
DSN0600을 유지하며, foreign DSN/symlink가 이미 있으면 삭제·채택하지 않고 거절한다. 재시작은 같은 자기 입력으로 멱등적이다.

기존 공식 rollout의 `--isolate-runtime-database-role`을 사용한다. 기본값은 False로 기존 호출 계약을 유지한다.
네 Deployment를 모두 검사한 뒤 첫 Secret 쓰기를 수행하고, 현재 subject/cluster/namespace/node UID·boot와
resourceVersion CAS·원래 이력·응답 유실 재개를 재사용한다. 별도 회계기·승인기·journal·GPU 조건은 추가하지 않는다.
기존 init의 알려진 command만 image/release 변경과 함께 교체하고 route sidecar/archive/자원/selector/UID를 보존한다.

실제 Kubernetes는 init에 `resources={}`, `terminationMessagePath=/dev/termination-log`,
`terminationMessagePolicy=File`을 기본 삽입했다. 이 정확한 세 기본값만 비교용 복사에서 정규화하고 요청 원문에는 유지한다.
다른 값·알 수 없는 필드·역할/Secret/volume 불일치·product/sidecar의 직접 Secret mount는 계속 거절한다.

## 실제 검증과 범위

기준 commit의 전체901파일 **27404 수집·실행·통과**, 실패/오류/skip0·82212 phase·원래8driver/coordinator exit0이다.
새 PG pidfile0, 실제 offline cache 입력·JUnit·보호 자료를 감사91자료로 대조했다. 이 결과는 `54449a3`에만 귀속한다.

같은 승인 대상에 새 checker 이미지 `gpu-platform-pilot-runtime:local-v0829-dbrole-54449a3`를 TLS로 반입했다.
서버 원래 PID/birth·소유 LISTEN 선확인 후 Pod를 만들었으며 수신 ACK·원래 Pod Succeeded/exit0/restart0,
node ref/content·nonroot/no-hostPath CPU smoke/exit0를 확인했다. 임시 객체5개는 원래 UID 조건부 정리와 부재 receipt까지
완료했다. 감사120자료이며 이미지 cache는 보존한다. 이 반입만으로 제품 Deployment 활성화나 GPU 반환을 주장하지 않는다.

반입/정리 뒤 본 저장소에 operator2/TEST3 파일을 통합했다. 제품 payload867은 기준 build와 같으므로 native/capsule/image를
다시 만들지 않는다. 최종 관련7파일 **419 수집·실행·통과(신규75/기존344)**, 실패/오류/skip0·1257 phase·exit0이다.
정적4/exit0·새 PG pidfile0·다른 기존2091 source와 보호 자료 보존을 확인했다. 합성 CAS/current/응답 유실5위치·동시/재시작,
실제 새 `/tmp` PostgreSQL을 사용하는 기존 자격 회귀를 포함한다. 커널/GPU 수용이나 최종 RC 전수는 아니다.

첫 본 저장소 실행은419 수집 중408통과/11 setup오류였다. sandbox의 Unix socket bind가 errno1로 거절되고 허용 환경은
성공함을 확인했다. 제품 코드·시험 제외·시간 제한을 바꾸지 않고 새 `/tmp` root에서 같은419를 재실행했다.
첫 실패와 scratch419·red17/12실패·과거402·전체27404를 최종 관련419에 합산하지 않는다.

## 배포·다음 개발과 시험

현재 이 증분의 실제 제품 적용은 아직0이다. 커밋된 통합 소스/관련419와 기준 전수·실제 반입/CPU/정리 봉인을 고정한 뒤,
현재 대상·Secret 비-release material·기존 Deployment UID를 다시 검사해 공식 dry-run→CAS rollout을 진행한다.
실제 새 runtime UID10001의 자기 DSN 가독/다른4 DSN 부재와 설치된 check·관리5역할 경로를 확인한다.
이 operator-only 증분의 관련419를 새 전체 회귀로 부르지 않으며 최종 안정 RC 전체 회귀는 남긴다.

P1-O3/R2-A의 원래 source/S1/current/내구 Raw/archive/headACK·유실/재전송/재시작과 적격 독립 allocation/end/fence/전체 FD-VMA,
같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드 → 동일 설치 P2 사용자/복구 → 고정 P3/RC·RPO/RTO는 미완료다.
새 tenant/project/source·SQL·timeout·fixture로 옛 Unknown/Credit/slot을 우회하지 않는다. DB35 접근0이며
SQL001..062·uv.lock·원본11·동결45·원래 Gap/서명/옛 봉인을 보존한다. **첫 배포판 미완료**다.
