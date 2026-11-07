# 원래 S1 실제 수용과 관측 API 목적지 중단

2026-11-07 · 기반 `1599b948` / v0.829 후속 / schema068.
[현재 상태](status.md) · [검증](../evidence/original-observer-endpoint-cut-2026-11-07.json).

후속 [이번 중단의 공식 사고 종결](observer-interruption-disposition.md)을 완료했다.
해당 GPU예약2/hold780μC·연결quota6개는 기존 원자 결정으로 반환했고 원래 retirement/미측정 Unknown은 보존했다.
아래 Unknown 유지/복구 대기는 이 증분 당시 기록이다. 현재 다음은 새 원래·관측 수명의 정상 사용자 GPU/비영 정산이다.

## 실제 결과와 미완료 경계

노드986 설치·기존 source4/revision10·GET-only8개를 유지했다. 새 원래 caller에서 두 bootstrap을
각1회 전송하고 실제 S1/이미지 준비 응답2개를 수용했다. 예약 전에 원문2개 **24,576바이트**를
내구 보관했으며 정상 종료 뒤에도 같은 inode/header/head·0 operation과 원문 SHA가 유지됐다.
직전 TLS writer 수정은 실제 원래 수명에서 통과했다. 이것은 allocation/fence 권위가 아니다.

같은 Draft `7fc3769c`의 공식 reserve→prepare→route→start가 group
`27becae2-ee19-4bc2-842b-688b962c37c2`, attempt `5000875d-de9d-4c9c-8b17-59aca4c39227`를 만들었다.
양 노드 실제 사용자 Pod 신원으로 독립 NRI source2개와 각 lifecycle7객체를 준비했다.
stage Job2는 exit0이지만 observer2는 최초 Kubernetes identity 요청의 TCP timeout으로 exit1이었다.
32회 준비 진행은 `ObserverPending`으로 끝났고 **native bind/activation/frontend·GPU·비영 정산은0**이다.
실패한 관측기를 재시작하거나 이를 사용자 GPU 성공으로 표시하지 않았다.

공식 Stop 뒤 group은 ApiAbsent, deployment는 ExecutionUnknown이다.
새 GPU예약2와 Credit **780μC Unknown**을 그대로 보존했다. 0 provisional/finalized는
측정된 0 사용량·반환 증명이 아니며 SQL/timeout/Pod 부재로 보류를 해제하지 않았다.
이것은 이번 새 실행의 중단이며 11월6일에 종결한 사고를 다시 연 것이 아니다.

## API 연결 원인과 실제 분리 검증

실패한 observer는 `https://10.43.0.1:443`과 같은 IP/port만 허용하는 NetworkPolicy를 사용했다.
현재 원래 Kubernetes Service/EndpointSlice는 이 요청을 `10.1.92.12:6443`으로 변환한다.
원래 observer 오류는 HTTP401/403이나 GPU/driver 실패가 아니라 TCP connect timeout이다.

같은 두 노드·캐시 이미지의 별도 non-root CPU Pod2에 **backend /32와 TCP6443만** 허용한
NetworkPolicy2를 적용했다. token·API 요청·host mount·NRI/GPU 없이 각 backend와 Service IP의
TLS1.3·동일 CA·IP SAN 검증, 총4연결이 통과했다. Service-IP-only 정책의 변환 후 목적지 누락과
정확 backend 정책의 통과를 구분했다. 전체 CIDR/egress 허용이나 권한 상향은 없다.

다음 관측 계획은 기존 renderer의 `--api-server https://10.1.92.12:6443`을 사용한다.
이는 현재 EndpointSlice에서 독립 확인한 값이지 모든 클러스터의 고정 주소가 아니다.
다른 설치에서는 현재 Service/EndpointSlice·CA·IP SAN과 정확한 egress/TLS를 먼저 대조한다.
실패한 기존 계획/Pod/영수증을 수정해 Ready로 바꾸지 않으며 새 source로 과거 사실을 증명하지 않는다.
publisher의 별도 API/DB/source 목적지는 해당 기존 계약으로 별도 검증해야 한다.

## 종료된 관측기와 boolean barrier

`observe_session_ready`는 같은 계획/UID/spec·권한·target·journal head를 전후 검증한 뒤,
현재 observer 종료나 Failed/Succeeded Pod를 `ObserverExitedBeforeReady`로 구분한다.
sidecar 때문에 Pod가 Running인 동안 observer만 종료한 경우도 포함한다.
실행 준비 driver는 이를 즉시 표면화하고 추가 Pending round·native launch를 수행하지 않는다.
원문/terminal/restore 기록·재시작·정리·해제 권한을 생성하지 않는 deny-only 진단이다.

기존 boolean `serving_observation_ready`는 이 특정 종료 진단만 false로 처리한다.
다른 노드와 마지막 graph/current 검사를 계속하며 권한·UID·head·boot·전송 오류는 숨기지 않는다.
일반 Pending·미Ready·관측 Gap을 종료 또는 반환으로 승격하지 않는다.

관련5전체파일 최종 **304수집/304실행/304통과·신규9**, 실패/오류/skip/중복0·경고4·343.10초다.
초기304실행의303통과/boolean barrier1실패는 보존했다. 위의 좁은 boolean 처리 보완 후 전체5파일을
새 `/tmp` PG fixture로 다시 검증했고 잔여 PG pidfile0을 확인했다. Ruff/check·format3파일과 mypy2모듈도 통과했다.
예비·중복 실행과 직전317/808은 최종 고유 수에 합산하지 않는다. 전체 저장소 회귀는 아직이다.

## 실제 원복과 보존

같은 원래 프레임2개는 no-runtime-attempt·exit0·FD/namespace 복귀·Memory 자격 제거로 종료했다.
observer 오류 때 sidecar의 최종 출력이 없어서 기존 내구 NRI lease의 만료 TimedOut 결정을 복구했다.
원래 inode/boot/등록/journal을 확인하고 기존 자기 holder의 RW mount에서만 원래 socket 권한을 복귀했다.
새 apply/Ready·GPU 동작은 없고, 별도 공식3-stat씩으로 root:root/0755와 원래 inode를 재검증했다.
복구 영수증을 기존 lifecycle에 결속한 뒤 observer14객체·holder/egress4·CPU TLS probe4,
총 **22개 직접 생성 객체**만 원래 UID/RV 또는 기존 UID journal로 정리했다. source 원문/키·S1은 보존했다.

system Pod0/quota0·기존 정책 inventory·GET8 UID·원래 route2 UID·중앙/gateway·node boot/helper는 유지됐다.
공식 admission이 route spec을 변경했으므로 기존 spec과 같다고 주장하지 않는다.
중앙35테이블 중14개는 이번 공식 실행·예약/중지/감사에 따라 변경됐다. 나머지21개에는
원장·priced usage·usage intervals·Credit postings·과거 settlement·allocation/release source가 포함된다.
관측 source2개의 새 등록은 별도이며 기존4source/키/epoch 회전이 아니다.
원래 source119·은퇴 S1/불변 차단·SQL001..068·lock·원본11/동결/내구92·보존35DB 비기동을 유지한다.

개인 어댑터의 변수 shadow, 경로/필드/집계 오류와 RO mount의 EROFS는 원래 오류를 보존했다.
첫 중앙 HTTP 전 실패는 미전송을 입증하고 같은 원래 child/pipe·미사용 키로 별도 첫 제출 coordinator를 만들었다.
이전 실패 marker를 초기화하거나 packet·불명확한 HTTP/DELETE를 재전송하지 않았다.
완료된 원복/UID 정리는 반복하지 않고 미요청 suffix/기록만 재개했다.
P2에는 이 필수 절차의 공식 도구 통합과 개인 `exec` wrapper 제거가 남아 있다.

## 다음 개발·시험

1. 이번 보존된 S1/원래 종료·source/회계 이력으로 **이번 새 기동 전 중단**을 기존 공식 복구·독립 결정 경로에
   연결한다. 종결된 이전 사고는 다시 열지 않으며 Unknown을 새 Draft/namespace/SQL로 우회하지 않는다.
2. 현재 검증한 API backend 목적지를 쓰는 새 명시적 관측/원래 수명에서 정상 GPU 계산·독립 raw/headACK·
   긍정적인 종료/재실행 차단·기존 중앙 비영 usage/원장/Credit·예약/claim 반환을 같은 실행으로 수용한다.
   같은 설치/GET8 재공급·source 회전·driver/reset/reboot를 반복하지 않는다.
3. 남은 지원 다중노드·중단/경쟁/재시작 P1, 같은 설치의 완전 offline/TLS/분리DB/API·CLI·worker P2,
   비영 원장 포함 복원·고정RC/전체 회귀·운영 runbook P3를 마친다. 첫 배포판은 아직 미완료다.
