# 원래 publisher 현재성 검사의 메타데이터 전송

이 문서는 metadata 전송 증분 기록이다. 후속 실제 실행/Pod 변환·947검증·새 Unknown 상태는
[현재 계약](member-pod-runtime-policy.md)과 [최신 status](status.md)를 우선한다.

2026-11-08 · 개발 기준6ff338b3 후속 / 중앙·gateway3e2de0ec / 설치 제품a7c501d2·986 / schema068.
첫 배포판·정상 사용자 GPU·비영 정산 P1은 **미완료**다.
[검증](../evidence/publisher-metadata-read-transport-2026-11-08.json) · [전체 남은 범위](../handoff/sol-development/04-remaining-work.md).

## 계약·실제 원인

직전 전체 Ready42.789초의 전송 명령164회가34.465초를 사용했다.
publisher `running`의 기존 namespace/node/권한/객체 검사를 유지하고 반복 kubectl 기동 대신 기존
`KubectlProxyAPI`의 owner-private UDS 전송을 해당 읽기 범위에서만 재사용한다.
`RelayKubernetes.metadata_reads`/`OriginalMetadataReadScope`는 새 권한·owner·회계기가 아니다.
스코프 밖의 create/delete/exec 수명과 원래 journal·UID/CAS/멱등성은 바꾸지 않는다.

명시된 원래 자격 FD의 소유권/모드/내용 신원을 확인해 자기 duplicate만 proxy에 상속한다.
경로·다른 PID/owner를 탐색하거나 자격 bytes를 파일/노드/출력으로 내보내지 않는다.
원래 FD는 닫지 않고 자기 proxy process·duplicate FD·socket만 정리한다.
부모 PID/thread·target·경로/메서드 표·현재 자격·같은 살아 있는 proxy를 매 요청 전후 검사한다.
실패/완료 문맥 재사용·fork/thread의 부모 FD 정리·오류 후 fallback·자동 proxy 재시작은 없다.

GET은 같은 target의 kube-system/원래 namespace/relay namespace·node·정확한 journal 객체 경로만 허용한다.
POST는 신원 SSR와 get 권한 SSAR의 고정 endpoint/형식만 전달한다. 객체/권한 응답 캐시는 없다.
exec/변경 요청·범위 밖 경로·추가 query/옵션은 전송 전에 거절한다.
실제 두 review는201을 반환했다. 동기 review200/201을 처리하고 GET201/202·review202/204는 현재 응답으로 취급하지 않는다.
선택적 정확 객체의404만 기존 부재 표현이며 물리 반환/차단 권한이 아니다.

원래 subject/SSAR·namespace UID·node UID/boot/Ready·객체 UID/spec·삭제 표식·image/restart/init/status·
두 Pod 조회 동일성·journal head 검사는 그대로다. NRI/helper·로컬/중앙 raw/headACK의 두 교차 라운드,
Pending 미승격과 매 native 효과의 새 전체 Ready도 유지한다.
package986·양 native 입력을 바꾸지 않아 노드 재설치는 필요하지 않다. P2 공식 offline 운영 도구 폐쇄에는 이 host 도구도 포함한다.

## 시험·실제 읽기 증거

관련10전체파일467수집/실행/통과·신규50, 실패/오류/skip/중복0·경고4·494.88초다.
고정 소스·새 `/tmp` PG 종료/보존35DB 비기동·Ruff/format5·mypy4를 확인했다.
HTTP 실패/timeout/응답 유실·현재 권한/subject/자격/target/정책/boot/Pod 변화·fork/thread·FD 정리,
문맥 종료/재시작·매번 새 조회와 실제 publisher 검사 연결을 포함한다.
보완 전10파일461통과, 예비 TEST43의39통과/Journal TEST 정리4실패는 최종467에 합산하지 않는다.
후자는 기존 close API로 TEST만 보정했다. 전체 저장소 회귀는 아직이다.

실제 같은 설치/노드/helper의 metadata·현재 권한 검사를 각3회 비교했다.
기존21 subprocess는2.365241초, scoped GET15/POST6은0.467765초다.
별도 proxy1/초기 whoami1을 제외한 질의 전달 subprocess는0이며 시작/정리 시간도 후자에 포함했다.
같은 helper UID/spec·현재 cluster/namespace/node UID/boot와 원래 FD 보존·자기 proxy/FD/socket 정리를 확인했다.
중앙 READ ONLY35와 설치/노드/boot/helper는 전후 같다. 새 K8s 객체·exec·GPU/BPF·DB 쓰기는 없다.
이 표본을 전체 Ready 속도·실제 bind/GPU·종료/fence·정산 수용으로 외삽하지 않는다.

첫 실제 읽기는 정상 review201을 새 전송이200만 허용해 거절했다. 원래 caller/proxy는 종료됐다.
고정 SSR/SSAR 진단으로 실제201·kind·현재 subject/get 허가를 확인해 좁게 수정했다.
개인 어댑터의 하위 증거 경로도 READ ONLY35 도구의 sibling 경로 가정 때문에 metadata 전송 전에 중단됐다.
로그를 보존하고 올바른 별도 경로에서 읽기 비교만 수행했다. 객체·설치·native 요청 재생은 없다.

SQL001..068·uv.lock·원본11/동결45/내구92·서명/Unknown/retirement·기존 감사159/473/174를 보존한다.
source119는 직전 공급의 보존 증거를 유지하며 이번에는 node exec/write/source 회전이 없다.
이 읽기 표본을 새 source 현재성/물리 반환 근거로 바꾸지 않는다. 이번 감사는39참조다.

## 다음 필수 수용

공급·사고를 반복하지 않고 기존 funded start-window 모델로 새 원래 실행의 실제 준비·모든 bind/activate/start·
deadline/drain·자격/관측 예산을 대조하고 필요한 사전 설정만 적용한다. 과거 시간 변경·권한 캐시·Unknown timeout 반환은 없다.
같은 실제 정상 GPU/rawACK/긍정적 종료·차단/비영 중앙 정산 P1 → 지원 다중노드/학습/LWS/ETA·실패/경쟁/재시작 P1 →
같은 설치 공식 offline/TLS/분리DB/API·CLI·worker P2 → 비영 복원/RPO·RTO/고정RC/전체 회귀/runbook P3를 완료한다.
선택 UI·추가 GPU/backing 연구는 추가하지 않는다.
