# 격리 디코더와 로컬 제어 시험의 실패 정리

2026-10-31 · 기준 `499bcf6c` · v0.829 후속 · schema066.
[검증](../evidence/operating-cold-decoder-isolation-2026-10-31.json) ·
[직전 import 경계](operating-current-import-closure.md).

## 변경과 유지한 경계

전체 회귀의 격리 디코더 시험이 출력 비교 함수 하나를 가져오려고 TEST 모듈을 import했고,
그 모듈의 `pytest` 의존성 때문에 실패했다. `-I` 자식은 환경 경로를 무시하므로
부모의 개발 의존성 경로를 추가하는 방법으로 해결하지 않았다.
자식은 제품 모듈과 표준 라이브러리로 같은 원문을 해석하고 같은 요약을 직접 만든다.
TEST 경로를 제거하고 격리 모드·pytest/conftest/TEST 모듈 미사용도 단언한다.
기존 원문·요약 일치·물리 권위/회계 적격성 false·파일 미생성 검사는 유지한다.
자식의 30초 관찰 한도는 TEST 프로세스에만 적용한다.
초기/null/미완료 복제/손자/재사용/미개방의 별도 자식 6개를 추가했다.

같은 전체 실행에서 Go pre-create 시험의 기존 10초 관찰 단언도 실패했다.
실패 뒤 `Finish` 전에 thread pool이 join해 정리가 멈추는 TEST 결함을 확인했다.
원래 제어 수명의 Finish와 결과 확인을 finally로 옮겼다.
부분 준비 상태의 Finish 거절은 정상 종료/물리 반환으로 바꾸지 않는다.
최초 시험 예외가 있을 때만 정리 거절을 그 예외의 note로 보존하며,
최초 예외가 없으면 제어 거절은 그대로 실패한다. 다른 예외를 포괄적으로 무시하지 않는다.
dispatch 전/후 실패 주입 2개는 최초 예외 보존·Finish 시도·원래 Go 프로세스 종료와
자기 pipe 정리를 확인한다. 기존 정상/replay 검사와 10초 한도는 그대로다.

제품·운영 도구·native/ACK 제한 시간·현재 권한·CAS·원래 이력·회계 변경은 없다.
Go의 10초 실패 원인은 미확정이다. 별도 재실행에서는 재현되지 않았으며
이번 TEST 정리 보정만으로 그 원인이 해결됐다고 판단하지 않는다.

## 실제 시험과 실패 기록

최종 관련 **9전체파일 318수집/318실행/318통과**, 실패/오류/skip/잔여 TMP PG0이다.
Python3.12.3의 기존 분리 시험 환경·로컬 Go/Unix socket·합성 원문/커널 입력을 사용했다.
실제 GPU·NRI·클러스터 source·정산 수용은 아니다.
같은4,693파일 SHA·Ruff check/format2파일·diff 검토·기존 TEST AST의 선언된 변경만 확인했다.
전체 **33,847은 수집만**이며 이전33,839 ID를 모두 유지하고 정확히8개를 추가했다.

직전499 전체는 **33,839수집/10,258 call/10,256개 준비·실행·정리 통과/실패2**다.
실패는 위 pytest 의존성1과 Go 관찰10초1이며, 후자의 정리에서 KeyboardInterrupt와
CRIControlRejected도 기록됐다. 자기 worker8의 UID/PID/시작 시각/명령을 대조해
pidfd SIGINT1회로 종료했다. 기본 Python의 pidfd API 부재로 신호 전 실패한 시도도 보존했다.
원래16개 모두 terminal·TMP PG0·수정 전 source 동일·106참조를 보존했다.
첫 관련318실행/316통과/새 실패 시험2개 실패, 별도3개/5개 통과도 별도 보존한다.
어느 중간 결과도 최종318 또는 수정본 전수 통과 수에 합산하지 않는다.
비공개 근거는 `.local/regression-evidence/operating-cold-decoder-isolation-20261031/`이다.

## 보존·미완료·다음

제품933파일 SHA `3ab4e1747590dbb9fe8a0d2a55ca9aab2b5dce4323ea042ebd18a4920c4b4657`·
SQL001..066·uv.lock·원본11·동결45를 보존했다. 보존35DB를 시작/migrate하지 않았다.
실제 cluster/DB/자격/PVC/RBAC/host/GPU/Unknown 변경·metadata 조회·image 반입0이다.

검토·커밋·소스 고정 후 전체33,847 ID를 로컬8개 묶음으로 실행한다.
동시성만16→8로 줄이며 시험 제외·기한 완화·과거 소스 통과 이월은 없다.
이력은 전체 파일의 순서에만 사용하고 파일 내 시험 순서는 유지한다.
실행 중에는 같은 job을 관찰하고 단순 관찰 만료로 다시 시작하지 않는다.
전수 완주와 Go 대기 실패의 재발 여부는 아직 미수용이다.

실제 **P1-O3/R2**는 앞선 scoped 변경 범위 확인 뒤 원래 렌더/UID/current/replay,
같은 Draft/scope/gateway의 member 읽기·placement/catalog·예약 전 소비자 handoff,
실제 NRI/source/raw/archive/headACK/current/유실·재전송·재시작/GPU/LWS/TLS·독립 심사·
기존 비영 원자 정산/다중노드가 남았다. 이후 동일P2 공식 여정 → P3 배포·장애·복구/RC다.
더 높은 kubeconfig·완료 설치 반복·선택 기능을 새 gate로 추가하지 않는다. 첫 배포판은 미완료다.
