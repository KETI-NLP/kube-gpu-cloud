# v0.600 — 사용자 admission과 원래 실행 수명의 통합 순서

기준 `bc36ecf` / DB schema062. [직전 실제 원본 수명](runtime-current-original-custody-v0599.md), [검증 기록](../evidence/runtime-first-serving-sequence-v0600-2026-10-12.json), [현재 상태](status.md). P1-O1/O2/O3의 통합 실행에 필요한 로컬 구현이다. 직전 closed actor/FD를 재사용하거나 원본 준비 수용을 다시 실제 GPU 진척으로 표시하지 않는다.

## 구현 계약

`scripts/runtime_first_serving.py`의 `OriginalServingSequence`는 신뢰된 설치자가 **이미 유지하고 있는 서로 다른 두 노드의 원래 실행 frame**을 연결하는 라이브러리다. 독립적으로 재시작하는 CLI나 FD/PID 발견·재채택 도구가 아니다. 노드 adapter는 기존 `OriginalFirstKubelet`과 같은 original driver/manager/primary/kubelet/credential 수명을 사용하고, 거절·응답 유실을 예외로 보고해야 한다. fresh kubelet pidfd 획득과 실제 transition/restore 검사는 기존 native 계약에 위임한다.

순서는 다음과 같다.

1. 두 원래 frame의 current 검사와 실제 관측기 공급·전송 사전 검사를 **첫 reserve 전에** 수행한다.
2. 기존 `admit_user_serving.admit`을 그대로 호출한다. 현재 권한·예산 preview·catalog 자체 의존성·webhook namespace 검사 → reserve → prepare → 정확한 NetworkPolicy CAS → route 등록 → start 요청이다. 새로운 API/예약/회계기를 만들지 않는다.
3. 실제 API group과 실제 scheduled Pod2를 읽어 기존 `submitted_members`로 rank/node UID/boot/namespace/Pod UID를 대조한다. Pending·Pod 미관측·미배치는 대기이며 예약 재발행·반환 추정이 아니다. Submitted와 실제 LWS UID를 얻기 전에는 관측 source를 준비하지 않는다.
4. actual graph의 사본으로 관측기 prepare를 한 번 수행한다. 두 publisher/observer의 현재 Ready barrier를 native bind/activation/start **각 효과 직전** 재검사한다. 모든 bind → 두 checked activation/관찰 → 첫 frontend start 순서다. Ready adapter는 같은 사용자 group/Pod/node 및 source·publisher를 현재 읽기로 대조해야 하며 캐시된 Pod Ready만 반환해서는 안 된다.
5. frontend 함수 반환은 native Ready/GPU 검증/정산 성공이 아니다. 실행 후 검증·독립 allocation/release/fence와 중앙 비영 정산은 기존 경로에서 별도로 수행해야 한다.

PID/TID·원래 adapter 객체·node/boot map·clock 객체 신원을 고정한다. actual graph의 변경을 거절하고 adapter에는 사본만 전달한다. deadline을 늘리지 않는다. 로컬 transcript는 새 private `/tmp` 디렉터리를 독점 생성하고 각 intent/결과를 exclusive 0600 파일과 fsync로 기록한다. 기존 transcript에서 생성자 재시작은 remote callback 전에 거절한다. 이 transcript는 원래 native journal/관측 원문/중앙 불변 이력을 대체하지 않는다.

## 비종료 관측 검사

기존 `nri_s1_live_session_lifecycle.ObserveSession`은 bounded observer가 **종료한 뒤** terminal/복원 보고를 검증한다. 이것을 첫 Create/Start 전 Ready barrier로 기다리면 관측창 종료와 실행 순서가 뒤바뀐다.

추가한 `ObserveReady` / `--observe-ready`는 해당 원래 plan/journal의 Pod UID·spec·이미지·실제 Running observer·재시작0·containerID와 exact source/node/boot/attempt/registration에 묶인 coordinator 동기화·socket 복원 보고를 현재 GET/log 권한으로 대조한다. log 읽기 뒤 같은 Pod/container·target/node boot와 journal head를 다시 검사한다. 원격 오류·replacement·head 변경은 거절하고 미준비·종료·재시작은 Ready가 아니다. terminal 기록·POST/DELETE/host 효과는 만들지 않는다. 기존 terminal 검사는 여전히 완료 exit0를 요구한다.

**이 검사는 on-node 관측기 operational barrier의 한 부분이다.** 중앙 source 현재성·publisher/head/ACK 확인이나 original native 권위 검사를 대신하지 않는다. Pod Running·동기화 보고·socket 복원만으로 allocation/fence·GPU 반환·회계 권위를 부여하지 않는다. 실제 통합 adapter에는 기존 source/publisher의 현재 검사를 함께 연결해야 한다.

## 실패·경쟁·원복

읽기 응답 유실은 같은 라이브 객체에서 read-only 재관측할 수 있다. admission/관측 prepare/native 효과를 한 번이라도 시도한 뒤 응답이 유실되면 해당 효과를 자동 재발행하거나 original frame을 닫지 않는다. 원래 참조와 partial 이력을 유지한다. 오류의 원격 message/자격은 transcript에 쓰지 않는다.

명시적 rollback은 같은 원본으로 attempted node를 역순 stop → restore → restored-ready한다. 관측 Ready·신규 admission 조건·만료한 실행 자격을 원복의 추가 전제조건으로 요구하지 않는다. rollback 응답 유실 후 이 coordinator의 두 번째 rollback은 거절한다. 원래 native journal/동일 frame의 기존 관찰·복구 경로로 결과를 확인해야 하며 signal을 재발행하지 않는다. 복원 확인 전 close를 거절하고 partial close도 자동 재호출하지 않는다. close/CPU 정리는 사용자 GPU 반환·Unknown/Credit/slot 해제가 아니다.

## 검증 수준·운영 영향

로컬 시험은 원본/observer TEST port의 순서·Ready 경쟁·응답 유실·명시 원복·재시작/신원 변경 거절과 **새 `/tmp` PostgreSQL의 실제 API/worker** 연계를 검증한다. Kubernetes/NRI/native/GPU 양성은 TEST이며 실제 클러스터 authority가 아니다. 기존 중앙 호출4·worker의 LWS POST1을 재사용하고 native TEST 원복 후에도 Submitted group/예약을 유지하며 usage/settlement를 새로 만들지 않는 것을 확인한다. 최종 수집/실행/통과 수와 예비 실패는 연결된 검증 JSON을 따른다.

실제 작업은 GET-only다. 같은 제품4/API·DB Pod·Secret UID와 Ready를 확인했고, 승인된 catalog RBAC10의 원래 UID/spec을 현재 GET10으로 대조했다. 재설치/POST/DELETE·새 권한·예약·실제 LWS/NRI/GPU·host 신호·DB 연결/DML0이다. SQL001..062/uv.lock·원본11/frozen45/native70·서명 이력과 기존 tracked source의 변경 외 파일은 hash로 보존했다. 역사 private 원문/키를 수정하지 않았으며 수천 개 과거 private reference 전체의 반복 rehash는 이번에 수행하지 않는다.

## 다음 필수 개발·시험

P1-O1/O2/O3: 이 순서에 **기존 실제 source/publisher/head/ACK 현재 검사와 node-observer-v2 lifecycle, 같은 original native protocol adapter**를 연결한다. 준비가 끝난 뒤 한 fresh 원래 수명을 reserve → 같은 Draft의 actual Submitted/scheduled member → paired publisher/observer Ready → checked whole/Create/Start/GPU → 독립 반환·기존 비영 정산까지 유지한다. 이후 raw/ACK 응답 유실·재전송·재시작/current와 다중 노드 수용 → 같은 설치 P2 사용자/제한 자격/복구 → P3 장애/backup/restore/RC·고정소스 전수 실행이다. 완료한 RBAC·image/root/source 등록이나 standalone original 준비를 반복하지 않는다. **첫 배포판과 실제 통합 GPU·정산은 미완료**다.
