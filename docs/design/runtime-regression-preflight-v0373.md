# v0.373 — 고정 전수 회귀 진행과 CPU 요청·CNI 경로 대조

2026-10-06 KST, 제품/시험 소스 기준 `68d876a`, 제품 v0.371, DB schema062.
[검증](../evidence/runtime-regression-preflight-v0373-2026-10-06.json).
이번은 진단·기록 증분이며 제품/시험/SQL/lock·새 wheel/pair·actual rollout 변경은 없다.

## 고정 전수 회귀와 정적 검사

clean `68d876a`에서 packages/tests/scripts/api와 root pyproject/lock의 1,207파일을 고정했다.
394시험 파일/9,743수집을 겹치지 않는 네 묶음(2,436/2,436/2,436/2,435)으로 나눴다.
09:49 UTC 시작한 원래 supervisor/session73667을 유지한다. fixture는 새 `/tmp` PostgreSQL만
사용하며 기존35DB를 시작/migrate하지 않는다. 이 기록 시점에는 네 원래 Popen handle이 살아
있고 terminal은 없다. 실행/통과 최종 수는 미확정이다. 관측 timeout으로 재시작하거나 growing
로그를 완결된 해시 증거로 고정하지 않는다. **실제 pilot 또는 최종 RC 수용이 아니다.**

전체 Ruff와 format(1,038파일)은 통과했다. 제품 일곱 src root의 mypy(515파일)는
`systemd_deadline.py:117`의 union `replace(binding=...)` arg-type 한 건으로 실패했다.
현재 exact-type 분기는 실행 시 올바른 target을 선택하므로 이것을 실제 실행 실패 재현으로
설명하지 않는다. 기존 closed type/diagnostic 거절을 유지한 임시 narrowing 후보는 별도 타입
검사와 runtime/두 sandbox naming의 원문·hash·deep-detach/subclass 거절 대조를 통과했다.
제품 미적용이며 제품 회귀 통과 수에 더하지 않는다. 원래 전수 cohort terminal 뒤 최소 보정과
관련 최종 시험을 수행한다. 문서 commit은 고정 제품/시험 소스를 바꾸지 않는다.
문서 검증은 요구268/원본11·design link3,804·handoff9파일/1,515link·private 원문21개를 대조했다.
SQL/lock63·baseline SQL53·동결45·고정 source1,207과 diff check를 확인했다. 전체 회귀 종료나
actual 수용/보존35DB 기동을 이 검증으로 대신하지 않는다.

## 실제 요청 자원과 현재 차단

10:21:21 UTC 같은 subject/cluster/namespace·node UID/boot/Ready·API UID/image350·exec 권한을
전후 확인했다. API TLS live/ready200, 두 node Ready, namespace Ready Pod6이다. 기존 gp_api의
password/TLS verify-full·REPEATABLE READ/READ ONLY 거래에서 Unknown 사용자 LWS의 immutable
draft는 **두 node·GPU 요청0**이며 두 고정 node는 workstation1/spark-6bd6다. compiled leader의
hostNetwork/자동 service-account token은 false다. 자격/프로그램/env/Secret 본문은 출력하지 않았다.

이것은 선언된 요청의 증거이며 실제 장치 노출0·물리 반환·future fence·shared risk 격리 증거가
아니다. 기존 Unknown을 미확정 GPU 할당으로 단정하지 않되 CPU/메모리/Credit 위험도 지우지
않는다. 예약/Credit Unknown1씩·적격 LWS0·usage/ledger0·schema62는 현재 확인했다.
독립 source/Owned 등록0과 installed Credit409는 v372의 09:30 진단이며 이번에 재실행한 값으로
표시하지 않는다. 일반 batch recovery를 serving-lws에 적용하지 않는다. 요청 GPU0 또는
API404/기한 경과로 Unknown/hold/slot을 해제하거나 새 DB/tenant로 우회하지 않는다.

## CNI 실행 권한과 기존 검사 위치

고정 upstream/overlay의 non-host-network CRI는 `NewNetNS`/CNI 뒤 podsandbox producer를 호출한다.
그러나 제품 `OriginalSandboxRPC.run`은 **channel IO 전** 기존 creator RPC frame/current/
`preparation.before_store`로 같은 중앙·Pod/LWS graph를 검사한다. Go callback 위치만 보고
별도 pre-CNI 권한 protocol을 추가하지 않는다. 응답 유실·철회는 원래 owner의 불확실성을
보존하며 replay/Ready/물리 반환으로 바꾸지 않는다.

현재 `OriginalDaemonProcess`의 CapE/P/I0·NNP1은 실제 namespace/CNI 생성에 충분하지 않다.
개발 host의 단일 자식에서 Cap0/NNP1·CLONE_NEWNET EPERM·net namespace 불변을 확인했다.
mount/CNI/native/OS/GPU/DB 효과0인 **로컬 거절 진단**이지 실제 pilot CRI 실패나 수용은 아니다.
Version-only 성공도 full CPU 증거가 아니다. 실제 CNI 실행 privilege와 영향은 기존 승인에
대조해 명시적으로 연결해야 하며 무제한 daemon cap·새 helper/권위/회계로 조용히 우회하지 않는다.

## 다음 필수 개발·시험

원래 전수 cohort 종료/실패 분류 → 최소 type narrowing 보정·관련 failure/race/restart 회귀와
문서/검토/commit → P1-O3의 원래 CPU 실행/Owned·현재 중앙 복구와 명시 CNI 실행 privilege 연결이다.
기존 host 조합 승인은 반복하지 않는다. same 적격 LWS 실제 full CPU/복구·독립 GPU allocation/
fence·비영 중앙 정산/멀티노드 → 동일 offline P2 공식 여정 → 실제 P3/RPO/RTO·고정 RC가 남는다.
모든 과거 Unknown 강제 해제를 새 완료 조건으로 만들지 않는다. 다른 첫 설치 전환은 실제
physical/상위 예산 위험 격리·대상 결정을 증명해야 한다. 첫 팀 배포판은 미완료다.
