# v0.829 — 실제 공급 사전 검증과 offline 전수 환경 복구

기준 `55dfcc5`/schema062. [현재 상태](status.md) · [증거](../evidence/candidate-offline-preflight-v0829-2026-10-21.json) · [후보 계약](candidate-rollout-contract-v0829.md).

## 같은 승인 범위의 실제 사전 검증

공식 rollout 도구로 기존 Secret1·Deployment4의 UID를 고정하고 실제 server dry-run replace5건을 수행했다. subject/cluster/namespace/node UID·boot를 재검사했으며 Secret 데이터/RV/비 release 설정과 Deployment UID/generation/spec/labels/annotations의 전후 해시가 같다. 실제 persistent replace·rollout·worker 재시작은0이다. 원래 DSN/OIDC/API TLS/archive/catalog 설정 원문·token·자격은 출력하거나 저장하지 않았다. 이것은 admission/설정 보존 증거이며 실제 source/S1·GPU 정산 수용이 아니다.

같은 승인 Spark helper의 UID/image/restart·node boot·현재 pods/exec 권한을 재검사하고 host 읽기 명령1개를 수행했다. 기존22개 manifest와 parent 메타데이터가 같고 새 payload867의 `/var/lib/gpu-platform/runtime-pilot-97c136058d6f0931768d1dbe7e96aa63` 경로는 비어 있다. 전달/설치/hook 등록·GPU driver 호출·DB 변경은0이다. 새 권한이나 host 변경 승인은 요청하지 않았다. 실제 적용 직전에는 현재 신원과 영향을 다시 확인한다.

private wrapper의 초기 실패도 보존했다. 첫 시도는 kubeconfig FD 전달 누락으로 config read1건이 실패했고, 다른 시도는 read-only `auth can-i create pods/exec`를 생성 명령으로 잘못 분류해 GET/identity8건 뒤 중단했다. 각각 FD 전달과 query 분류만 보정했다. host 실행/지속 쓰기 전의 wrapper 오류이며 Kubernetes 권한 거절이나 제품 guard 결함으로 표시하지 않는다.

## 전수 환경 오류의 실제 재현·종료

소스2093 `e4d3a5ed`의 전체901파일27374건을 수집·실행했으나 private harness가 기존 `GPU_PLATFORM_NATIVE_GO_MODCACHE`와 `GPU_PLATFORM_NATIVE_GO_BUILD_CACHE`를 전달하지 않았다. `test_runtime_gpu_host_metadata.py`의 module oracle이 없는 기본 cache를 사용해 offline Go build에서 실패했다. 전체 종료 결과는 **call330통과·setup 오류27·call 실패/skip0·1049 phase**이며 전수 통과가 아니다. 오류1건의 독립 재현도 setup 오류1/exit1로 보존한다.

같은 Go/소스/`-mod=readonly`에서 기본 module 경로는 `GOPROXY=off` 조회 거절/exit1, 원래 검증된 잠금 module·build cache 경로는 exit0이었다. 네트워크 의존성 취득·제품/TEST/go.mod/go.sum 수정은 없다. build cache 쓰기까지0이라고 주장하지 않는다.

구체적인 필수 입력 누락을 확인한 뒤 정확한 자기 PID/birth·UID·부모·전체 argv를 검사한 pidfd에 SIGINT를 한 번씩 요청했다. 시간/조용함/관측 만료 때문이 아니다. coordinator/foreign/PG/node/GPU/DB35에는 신호0이며 원래 reader 종료까지 소스를 유지했다. pytest8개 exit2, 그 중3driver의 interrupt `tmp_path/StashKey` shutdown 오류/exit1도 보존했다. 모든 원래 driver와 해당 private 경로의 잔여 자식/Go helper 종료, 새 /tmp PG pidfile 잔여0을 확인했다. 중단/미착수·독립 재현을 통과 수에 넣지 않는다.

## 입력만 보정한 관련 시험

같은2093 소스·같은 생산/TEST를 유지하고 원래 cache 경로 두 개만 전달했다. 보정한 원래 metadata 파일27건과 native source/root guard7·새 PostgreSQL bootstrap1의 합계 **35건 수집·실행·통과/실패·오류·skip0**이다. literal child collection/105 setup-call-teardown/JUnit·2driver exit0·실제 종료와 자기 PG 정리를 대조했다. kernel/GPU/OCI 양성은 TEST fixture이며 실제 새 /tmp DB bootstrap과 구분한다. 이35건과 이전 관련588·오류 재현·call330·과거 전수를 합산하지 않는다.

다음 전수 harness는 두 cache 경로를 명시하고 **각 원래 pytest 프로세스의 실제 environ**에서 전달 여부를 확인해 process 기록에 남긴다. 진행 보고도 call 통과만이 아니라 setup/call/teardown 전체 outcome을 기록한다. 전수 전에 실제 native oracle·root guard·새 PostgreSQL 준비를 확인하되 원래 테스트 기대값·권한/현재성/CAS·중앙 회계/Unknown 보호를 바꾸지 않는다.

원래 소스2093·제품 payload867·기존 wheel/native/capsule/CPU image bytes는 같다. SQL001..062·uv.lock·원본11·동결45·기존 Raw/Gap/봉인을 보존했고 보존35DB 시작/접속/migrate/신호0이다. 감사 자료는 관련36·오류 전수127·사전 검증40/65·이전 산출물169/계약70이며 중첩 reference를 고유 시험 수처럼 더하지 않는다.

## 다음 개발·시험

기록 검토·커밋 후 같은 후보829/제품 소스의 전체901파일27374건을 보정 환경에서 고정 실행한다. 소스가 바뀌지 않은 문서 보정 때문에 새 후보 label·재빌드를 만들지 않는다. 실제 종료/모든 outcome·child literal ID/phase/JUnit/exit·원래11개 import UUID parameter의 파일별 coverage·정리/보존을 감사한다. 위 중단 실행을 녹색으로 바꾸거나 관측 만료만으로 원래 실행을 재시작하지 않는다.

이어 P1-O3/R2-A의 같은 공식 설치 실제 원래 source/S1/current·내구 Raw/archive/headACK와 exact580 적격 backend·선행 witness·독립 allocation/end/fence/전체 FD-VMA를 수용한다. 같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드 → 동일 설치P2 offline/TLS·분리 DB 역할·공식 사용자 여정 → 고정P3/RC·복구·최종 안정 source 전수가 남는다. 완료 OS/ALL 거절·bare 진단·새 전역 queue/heap 조건·선택 기능은 반복하지 않는다. **첫 배포판 미완료**다.
