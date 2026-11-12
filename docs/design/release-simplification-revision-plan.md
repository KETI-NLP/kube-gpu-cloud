# 공용 GPU 플랫폼 개발과 복구 절차 수정계획

2026-11-12 현재: [정상 native SSH/pair 구현](native-ssh-pair-handoff.md).
native가 요구하는 기존 capability/NNP를 새 SSH child에서 맞추는 공백과 개인 pair 연결을 공식화했다. 권한/검사를 완화하지 않는다.
관련668통과·관리/실행 신원 분리는 로컬 구현이며 실제6조회/compile만 수용했다. 새 선행 진단 gate/회계기나 상위 권한을 추가하지 않는다.
다음은 현재 native 입력·원래 S1→정상 같은-ID GPU·비영 정산 P1→같은P2/P3·전체 회귀다. 아래는 이전 이력이다.

2026-11-12 현재: [양 노드 실제 수명 시험 완료](kubelet-ssh-actual-acceptance.md).
두 노드의 실제 kubelet 교체·같은 SSH/peer/내구 terminal을 수용했다. 완료한 선행 시험·인증 승인을 반복하지 않는다.
기존 native pair 연결 회귀624통과·새 transport 매개변수2개만 준비했다. 실제 GPU/정산이나 실행 가능한 packet 준비로 과장하지 않는다.
다음은 현재 새 native 입력/원래 S1→정상 같은-ID GPU/비영 정산 P1→같은P2/P3·최종 전체 회귀다. 선택 기능/새 회계기 없이 마친다.
아래는 이전 이력이다.

2026-11-12 최신: [원래 명령 실패의 안전 단계 기록](kubelet-ssh-failure-diagnostics.md).
종전 실행 예외를 숨긴 진단 결함을 보완했다. 그 실행의 정확한 원인은 미확정이며 현재 기존 SSH/sudo prompt·reader는 정상이다.
권한/신원·단회 요청을 완화하지 않고 실패 위치/안전 상태·불변 기록만 추가했다. 원래 output/attempt는 보존한다.
새 실제 수명 시험→정상P1/같은P2/P3로 진행하며 선택 기능·새 회계기·인증 승인 재요청을 추가하지 않는다.

2026-11-12 최신: [GPU 없는 kubelet 한정 SSH 수명 진단](kubelet-ssh-survival-probe.md).
운영자 인증 결과2건을 확인해 기존 터미널 sudo 경로 확인을 끝냈다. 새 권한/인증 재요청을 반복하지 않는다.
현재 정확 대상·DB/Rancher/스토리지 배치를 읽고 기존 transport/원문/검사기를 재사용하는 단회 진단과 순차 운영자 명령을 준비했다.
실제 재시작은 아직이며 그 결과→정상 P1/비영 정산→같은P2→P3/RC·최종 전체 회귀다. 선택 기능/새 회계기 없이 전체 목표를 유지한다.

2026-11-12 현재: [공식 운영자 SSH 인계](operator-ssh-control-handoff.md)·관련554수집/실행/통과·신규38부분집합이다.
기존 transport/TTY/current guard를 native 미송신 단회 CLI로 연결하고 현재 metadata8조회·같은 boot/UID/subject를 확인했다.
원래 root/terminal·재시작/GPU/정산 수용은 아니며 새 키/권한/서비스/실제DB 변경0이다. 실제 운영자 명령 결과는 아직이다.
다음은 해당 결과·정확 kubelet 영향/원복→GPU 없는 실제 수명→정상P1/같은P2/P3다. 기존 범위의 재승인은 요구하지 않는다.

2026-11-12 현재: [기존 sudo 터미널 연결](operator-terminal-sudo.md)·관련516수집/실행/통과·신규47부분집합이다.
운영자 UID0/같은 boot/active agent로 관리 방식은 확정했다. 자동화 SSH는 비밀번호 필요라 기존 transport의 명시적 인증 연결을 구현했다.
상위 kubeconfig/root SSH/NOPASSWD를 요구하지 않는다. 현재 권한·같은 원래 handle·기존 회계 경계를 유지하며 서비스/GPU/실제DB 변경0이다.
다음은 운영자 터미널 실행 인계·정확 kubelet 영향/원복→GPU 없는 실제 수명→정상P1/같은P2/P3다. 실제 공급/수용은 아직이다.
아래 승인/관리 방식 미확정은 과거 이력이며 완료한 사고/driver/source 회전을 반복하지 않는다.

## 현재 착수점 — 2026-11-08

2026-11-12 [승인된 root SSH id 확인](../evidence/approved-root-id-2026-11-12.json)은 각1회/모두 인증 거절·원격 실행0이다.
아래 승인 미확정은 해소됐다. 이미 사용 중인 관리 접속 방식/기존 키 파일 경로가 다음 입력이며 자격 재탐색·정책 변경은 하지 않는다.
실제 GPU 없는 제어 수명→정상 P1→동일P2/P3의 전체 종료 조건은 유지한다.

현재는 [관리 실행 경로 확인 차단](../evidence/management-execution-blocker-2026-11-08.json)이다.
같은 조건이 세 증분 동안 미확정이며 독립 로컬 구현·관련 시험·필수 설치 준비는 완료했다.
root id-u 조회만의 명시적 승인 또는 이미 허용된 비대화형 관리 수단이 필요하다. 새 권한 정책/상위 kubeconfig·접근 우회로 대체하지 않는다.
실제 GPU 없는 수명→정상 P1→같은P2/P3 순서·전체 목표는 유지하며 아래는 이전 진전이다.

[필수 실행 계정 두 조회 계획](executor-read-install-plans.md)의 공식 조립·durable 출력/기존 설치 순서를 관련250통과로 검증했다.
실제 metadata에서 Spark Rancher2/Longhorn14와 제품5개 workstation1 배치를 확인했지만 서비스/권한 변경0이다.
P2 독립 준비이며 실제 다음은 관리 실행 수단·kubelet 한정 영향/원복→GPU 없는 SSH 수명 수용이다. 아래469는 직전 증분이다.

[보존 응답의 공식 재시작 검사](retained-installer-stream-inspection.md)·내구 claim/terminal 결합·소비 연결 재사용 차단을 관련469통과로 수용했다.
로컬 신규48부분집합이며 실제 SSH/kubelet/GPU·전체 회귀는 아니다. 다음은 관리 실행 수단에서 GPU 없는 실제 재시작 수용이다.
아래421과 당시 다음은 이전 증분이다. 첫 배포판 종료 조건과 정상 P1→같은P2/P3 순서는 유지한다.

[독립 제어·응답 선보존](kubelet-independent-installer-control.md)을 로컬 구현·관련421통과로 검증했다.
실제 SSH 계정2개는 UID1000이며 sudo 비밀번호가 필요하다. root 조회는 안전 검토로 미실행이다.
다음은 명시된 관리 실행 수단 확인과 실제 GPU 없는 재시작 수용이다. 더 높은 kubeconfig나 새 root 계정을 필수화하지 않는다.
그 뒤 정상 P1→동일P2/P3이며 아래 당시 다음은 이력이다.

[유실 사고의 실제 종결](incident-original-terminal-loss-disposition.md)에서 같은 c9fd만 공식 원자 결정0f4366dc로 처리했다.
과거 Unknown/영구 retirement·정상 정산 false를 유지한다. 다음은 kubelet 재시작 독립 제어 수명의 로컬/실제 GPU 없는 수용이며,
그 뒤 정상 GPU/비영 정산 P1→같은 설치 P2→P3다. 아래의 미종결/다음 표기는 이력이고 [status](status.md)·04 맨 위를 우선한다.

## 현재 원복 통신의 수명 결함 — 2026-11-08

[현재 원인·구현·검증·다음](route-interruption-control.md). 자기 kubelet 재시작을 같은 kubelet 경유 exec로 제어하던 결함을 실제 확인했다.
원래 inode/이력 보존·단회 원복 뒤 Spark terminal은 유실됐으며 현재 정상 kubelet/Ready를 종료 증거로 꾸미지 않는다.
기존 사고/격리/GPU2·hold1,020μC와 중앙35는 유지한다. 관련477/별도39 통과·S1/source119 보존은 정상 GPU/정산 수용이 아니다.
알려진 종속 통신을 새 예약 전에 막았다. 같은 사고의 terminal 유실 복구와 재시작 독립 제어 수명을 먼저 구현·시험한다.
권한 확대나 driver/source 회전이 해결책이라고 반복하지 않는다. 실제 GPU 없는 재시작으로 먼저 수용한 뒤 정상 P1→같은P2/P3다.
첫 배포판 목표/종료 조건은 축소하지 않는다. 아래는 이전 이력이다.

## 현재 route 발행 실패와 같은 원래 복구 — 2026-11-08

[현재 범위·근거·다음](route-mount-activation.md). 양 bind/Ready3회 뒤 실제 mount 경계 EXDEV를 별도 재현했다.
새 frame의 같은-mount 저장/정상 FAILED 응답을 관련536통과로 검증했지만 현재 거절된 원래 port에는 적용하지 않았다.
사고c9fd7a63은 접수/영구 retirement·node 격리만 완료했고 GPU2/Credit1,020μC는 유지한다.
이번 같은 원래 실행의 제한된 공식 원복·종결을 먼저 구현·수용한다. 원문/실행 owner를 잃거나 flag 초기화/임의 SQL로 우회하지 않는다.
그 뒤 정상 GPU/비영 정산 P1→지원 P1→동일P2/P3다. 선택 기능 없이 전체 목표를 유지한다. 아래는 이전 이력이다.

## 현재 runtime 경로 사전검사 — 2026-11-08

[원인·계약·검증](runtime-path-preflight.md). 잘못된 독립 upstream 소켓 선언을 실제 bind 전에 교차 검사한다.
host packet과 원격 frame 모두 private 쓰기/host 동작 전에 거절하며 자동 경로 수정/실패 재전송은 없다.
관련488통과·이번 실행만의 공식 복구 결과는 [status](status.md)를 따른다. 정상 사용자 GPU/비영 정산은 남는다.
새 author의 정확한 선언→정상 P1→지원 P1→동일P2/P3를 진행한다. node 공급/driver/source 회전을 추가하지 않는다.
전체 목표와 종료 조건은 축소하지 않는다. 아래는 이전 증분 이력이다.

## 현재 publisher 준비의 일시적 NotReady 처리 — 2026-11-08

[실제 원인·좁은 계약·검증](publisher-ready-pending.md). 원래 live nonterminal NotReady를 전체 실패 대신 효과 없는 대기로 구분한다.
생성 intent/POST 전·같은 publisher journal일 때만 적용하며 매 호출의 현재 권한/신원·사용자 graph·deadline은 유지한다.
새4d051c61의 원래 종료/원문/source119·23UID 정리를 확인했고 공식 복구와 관련 회귀의 결과는 [status](status.md)를 따른다.
정상 사용자 GPU·비영 정산/P2/P3는 남는다. host 도구2개만 바뀌며 노드 설치/source/driver/권한을 불필요하게 변경하지 않는다.
전체 목표와 종료 기준을 축소하지 않는다. 아래는 이전 증분 이력이다.

## 직전 공식 복구·변경 agent 공급 수용 — 2026-11-08

[실제 결과·검증·다음](member-policy-runtime-supply.md). 이번63adf05f만 기존 원자 결정b183cf84로 종결했다.
예약GPU2/hold1,020μC·quota6 반환, 과거 Unknown/retirement·물리 반환/정상 정산 false와 중앙 이력 보존이다.
제품a9bb9961/986을 양 노드 새03531b09 경로에 offline 공급하고 설치본947수집/실행/통과·새 PG 종료·임시4UID 정리를 수용했다.
소스947와 합산하지 않는다. 이번 추가 사용자 GPU/정산0·전체 회귀는 아직이다. 기존 중앙35/source119/S1/설치·보호자료를 보존했다.
다음은 **새 독립 recipe의 같은 정상 GPU/비영 정산 P1-O2/O3**→지원 P1→같은 설치 P2→P3다.
P2의 필수 개인 glue 공식화와 전체 RC 수용은 남는다. 종결 사고/공급·source/driver 회전은 반복하지 않는다. 아래는 이전 이력이다.

## 현재 실제 Pod/runtime 변환과 새 case — 2026-11-08

[계약·검증·다음](member-pod-runtime-policy.md). 기존 funded 모델의 사전 CAS로 새 기동 창420초를 설정했다.
새63adf05f의 전체 Ready1회32.082초는 통과했지만 첫 sandbox bind가 거절돼 GPU/비영 정산0이다.
실제 입력으로 자원량 비교 경로 손실과 LWS/Volcano annotation 누락을 재현하고 좁은 계약을 구현했다.
관련18전체파일947수집/실행/통과·신규75·새 PG 종료이며 수정 agent의 실제 양 노드 공급은 아직이다.
frame2 exit0·S1/source119·26 UID 정리 뒤에도 이번 GPU예약2/Credit1,020μC Unknown을 유지한다.
이번 새 case만 공식 복구→검증된 수정 agent/새 recipe 공급→정상 P1→지원 P1→동일P2/P3로 진행한다.
과거 사고/driver/source 회전을 반복하거나 선택 기능을 추가하지 않는다. 아래 당시 현재/다음은 이력이다.

## 현재 publisher metadata 전송 보완 — 2026-11-08

[계약·검증·다음](publisher-metadata-read-transport.md).
원래 현재 권한/UID/boot/spec·원문/두 교차 라운드를 유지하고 기존 private UDS proxy로 반복 명령 기동 비용을 줄였다.
관련467수집/실행/통과·새 PG 종료, 실제 metadata3회2.365→0.468초·중앙35 동일이다. 전체 Ready/GPU/정산 수용은 아니다.
이전461·예비는 합산하지 않는다. 노드986/양 native 폐쇄는 같아 재설치하지 않는다.
기존 기동/예산 모델의 실제 준비/전체 효과·deadline/drain/자격/관측 설정 대조→정상 P1→지원 P1→동일P2/P3를 진행한다.
완료한 공급·사고/source/driver를 반복하지 않는다. [최신 status](status.md)는 짧게 유지하고 이전 본문은 별도 보존했다.

## 현재 두 노드 공급 완료와 남은 정상 실행 — 2026-11-08

[공급·검증·다음](pod-defaults-runtime-supply.md) · [검증](../evidence/pod-defaults-runtime-supply-2026-11-08.json).
a7c501d2/986의 새 비활성8bce3de6 경로·양 아키텍처·독립 FIRST와 설치본365수집/실행/통과·새 PG 종료를 수용했다.
소스365와 합산하지 않는다. 임시4UID 정리·중앙35/source119/S1/기존 설치/보호자료 보존이며 추가 GPU/정산0이다.
현재 다음은 준비/기동 전체 시간 보완과 새 원래 paired 수명의 정상 사용자 GPU/비영 정산 P1→지원 P1→같은 설치 P2/P3다.
직전 Ready42.789초와 남은 기동 창47.227초는 실제이며 남은5회의 같은 속도213.945초는 추정으로 구분한다.
이번에는 제한/시각/권한을 바꾸지 않았다. 완료한 공급·종결 사고·source/driver를 반복하지 않는다. 아래는 이전 이력이다.

## 현재 실제 Pod graph 원인과 좁은 보완 — 2026-11-08

[계약·실제/로컬·다음](pod-namespace-default-projection.md) · [검증](../evidence/pod-namespace-default-projection-2026-11-08.json).
새 제한 진단이 기동 창 전47.227초의 bind 거절을 member-graph291로 좁혔다. 원래 중앙 manifest와 실제 사전 Pod2에서
세 false namespace 필드만 빠졌음을 확인했다. 정확한 이 값 표현만 비교하고 권한/해시/UID/owner·전후 raw spec 검사는 유지한다.
관련365수집/실행/통과·신규44·새 PG 종료를 확인했고 이번 사고a4881051만 기존 원자 결정83f83f60으로 종결했다.
Unknown 이력/retirement·정상 정산 false·native986/source119를 보존한다. 이전382는 합산하지 않았다.
agent 변경이므로 다음은 검증된 새 배포물·양 노드 공급→정상 GPU/비영 정산 P1→지원 P1→같은 설치 P2/P3다.
packet만 바꿔 적용됐다고 표시하지 않는다. source 회전/권한/driver/reset을 반복하지 않는다. 아래는 이전 이력이다.

## 현재 실제 지연 감소와 원래 bind 거절 — 2026-11-08

[현재 계약·실제/로컬·다음](original-operation-failure-diagnostic.md).
publisher 보완 뒤 실제 Ready43.168/41.626초·bind까지95.314초로 줄었다. 기동 제한보다6.021초 앞선 bind도
거절돼 시간 초과만을 원인으로 단정하지 않는다. 정상 사용자 GPU/비영 정산0이며 기존 실패를 재기동하지 않았다.
고정 공개 위치만 남기는 제한된 원격 진단과 첫 효과 전 중복 Ready 제거를 구현했다. 매 효과의 새 전체 Ready,
현재 권한·두 교차 라운드·source/raw/headACK·CAS/멱등성/불변 이력·중앙 회계는 유지한다.
관련382수집/실행/통과·신규21·새 PG 종료를 확인했고 초기/보완 전363은 미합산이다. 이번 사고c4555bf2만
기존 별도 계정 원자 결정36e92722로 종결하며 Unknown 이력/retirement·정상 정산 false를 보존했다.
다음은 새 원래 packet의 거절 위치→정상 GPU·비영 정산 P1→지원 P1→같은 설치 P2/P3·전체 회귀다.
완료한 공급/source/GET8/driver·종결 사고를 반복하지 않는다. 아래는 이전 증분 이력이다.

## 현재 실제 대조와 publisher 읽기 보완 — 2026-11-08

[계약·실제/로컬·다음](original-publisher-read-batch.md) · [검증](../evidence/original-publisher-read-batch-2026-11-08.json).
새 group80db9f99는 실제 새 batch를 썼지만 준비161.047초 뒤 bind까지156.602초로 개선되지 않았다.
원래 caller/CLI/helper 개별 측정은 짧았으나 전체 지연의 단독 원인을 단정하지 않는다. 정상 GPU/비영 정산0이다.
이번 사고1a830e7c만 원래 봉인·기존 source/별도 계정 원자 결정8edbc8cf로 종결했다. Unknown 이력/retirement는 보존한다.
publisher 전후 검사를 묶어12→4회로 줄였고 NRI4·두 교차 라운드·실제12 IO·현재 권한/원문/headACK·매 효과 새 검사는 유지한다.
다음은 실제 단계별 시간·정상 GPU/비영 정산 P1→지원 P1→같은 설치 P2/P3·전체 회귀다. 실제 개선/완료는 아직이다.
완료한 사고·공급/source 회전/GET8·driver를 반복하지 않는다. 아래는 이전 증분 이력이다.

## 직전 실제 기동 창 지연과 읽기 묶음 — 2026-11-08

[계약·실제/로컬·다음](original-observation-read-batch.md) · [검증](../evidence/original-observation-read-batch-2026-11-08.json).
새 자격 수명·실제 긴 NRI/publisher의 현재 rawACK는 통과했지만 중첩 읽기로 첫 bind가 기동 창 뒤 거절됐다.
실제 원래 종료/원문 보존·이번 사고e029e362만 기존 원자 결정으로 종결했으며 정상 GPU/비영 정산은0이다.
권한·UID/head·두 교차 라운드·매 효과 전 새 검사를 유지하면서 NRI 중첩7회를 전후2회로 묶는다.
publisher 정리 중 두 GET 사이 소멸도 가짜 DELETE 응답 없이 현재 부재/CAS만 기록한다.
다음은 이 경로의 새 실제 시간과 정상 사용자 GPU·비영 정산→지원 P1→같은 설치 P2/P3·전체 회귀다.
완료한 공급/GET8·source 회전·사고/driver 작업은 반복하지 않는다. 아래는 이전 증분 이력이다.

## 현재 관측 수명 보완과 실제 공급 — 2026-11-08

[관측 예산](observation-capture-budget.md)의 관련426통과 후 [두 노드 변경 이미지 공급](observer-capture-image-acceptance.md)을 완료했다.
공식 TLS import2/CPU smoke2·UID10 정리·중앙35/source119/과거 S1/GET8 보존이며 새 pytest0·426 미합산이다.
publisher는 plan embedded code이므로 옛 image150 때문에 공급이 필요하다는 설명을 정정했다. native/source4/driver 변경0이다.
groupba699ceb 사고cfe56c54도 기존 별도 계정 결정으로 종결했고 Unknown 이력/retirement·물리 반환/정상 정산 false는 유지한다.
현재 다음은 새 packet 자격 수명 대조→같은 새 사용자 GPU/raw·headACK/긍정적 종료·차단/비영 중앙 정산 P1,
지원 다중노드/ETA·장애·경쟁·재시작→같은 설치 P2→P3/RC/전체 회귀다. 공급·사고·source 회전/GET8·driver는 반복하지 않는다.
아래 당시 현재/다음은 이전 증분의 이력이다. 전체 첫 배포판은 미완료다.

## v0.829 후속 현재 사고 종결과 정상 사용자 GPU 수용

최신 [이번 관측 중단 공식 종결](observer-interruption-disposition.md)을 완료했다. 원래 자료·현재 원래 root/불변 봉인·
실제 source 각4기록과 기존 별도 관리자·원자 회계/감사로 해당 예약GPU2/hold780μC·quota6개만 반환했다.
원래 retirement/미측정 Unknown은 유지하며 물리 반환/정상 정산을 주장하지 않는다. 재생 추가 쓰기0·원본/source119/설치를 보존했다.
현재 필수는 검증한 backend/정확 egress의 새 원래·관측 수명에서 정상 사용자 GPU·비영 정산 P1→같은 설치 P2→P3/RC다.
종결 사고/probe/봉인·source 회전·공급/GET8·driver 작업을 반복하지 않는다. 아래 복구 대기 표현은 직전 증분 기록이다.

최신 [실제 원래 S1·관측 API 중단](original-observer-endpoint-cut.md)에서 예약 전 원문24,576바이트·이미지 준비2개를
수용했다. observer2 API TCP timeout으로 native/GPU 전 중단했고 이번 새 GPU2/Credit780μC Unknown은 보존한다.
실제 backend-only CPU TLS4연결·원래 lease 원복/22 UID 정리를 확인했다. 다음은 이번 새 중단의 기존 공식 복구/
독립 결정→검증한 backend의 새 수명→같은 실제 GPU/비영 정산이다. 종료된 observer를 Pending으로 소모하지 않되
진단만으로 재시작·반환·회계 권한을 만들지 않는다. 이전 종결 사고를 다시 열지 않으며 아래 당시 다음을 반복하지 않는다.

최신 [원래 TLS-stage 연결](original-control-credential-stage.md)은 native 권한/인프라 준비를 통과한
새 frame의 S1/예약 전 파일명 거절을 보완했다. 정확한 PEM10개/각64KiB와 원래 안전 writer를 결합했고
관련317통과·이번4UID 정리·중앙35/source119 보존이다. 전송 frame만 변경해 노드986 재공급은 필요하지 않다.
[실행 계정 GET-only8개](current-executor-native-reads.md)도 수용했다. 다음은 새 caller/attempt/stage의 실제 S1→GPU/비영 정산이다.

[실제 원문 보존과 중앙 결정](incident-pre-native-installed-probe.md)으로 원래 기동 전 사고를 종결했다.
원래 GPU예약2/Credit보류780μC와 연결quota6개만 반환하고 과거 Unknown·grant·영구 retirement는 보존했다.
이전에 완료한 로컬457·후보509 설치본795·HTTP 수정 소스94/설치본94는 서로 다른 검증이며 합산하지 않는다.
[실행 중단 뒤 공식 조회](admission-restart-inspection.md)는 별도 process에서 원래 기록과 현재 API를 GET-only로
대조하고 응답 유실·404를 실행 부재나 반환 권한으로 바꾸지 않는다. 새 회계기·자동 재시도/해제는 없다.
11월7일 원래 guard2의 UID/RV 철회와 새 scope11객체 설치를 완료했다.
후속 [실제 gateway 복귀와 새 사용자 초안](gateway-current-scope-activation.md)에서 현재 runtime2 Ready/restart0,
제한 권한10개·옛 잔존8 UID 철회·정책 기한4→5·새 미예약 Draft/배치 검사를 수용했다.
후속 [원래 운영 반환 제어 연결](original-operating-control.md)에서 실제 시작 입력/holder/TLS 검증 중
호출 통로 누락을 예약 전에 발견하고 구현했다. 임시4객체는 정리했고 새 bootstrap/S1·GPU·예약은0이다.
이어 [실제 두 노드 공급/준비](original-operating-control-installation.md)에서5ec9cace/986파일·새85543c92 경로와
wheel-only808통과·새 layout/native root/seed/CNI·독립 FIRST를 수용했다. 임시4UID·중앙35테이블/원본 보존을 확인했다.
현재 필수 순서는 **이번 설치/준비 경로의 원래 수명·운영 TLS·예약 전 S1→정상 비영 GPU/다중노드 P1**→
같은 설치 P2→P3/고정RC다. 완료한 공급/최초 prefix 준비·차단 철회·gateway 인계·권한 설치/철회와 사고/driver 연구를 반복하지 않는다.

## v0.829 후속 이력 원래 파일 차단 뒤 현재 재수용 연결

[실제 공급과 차단](incident-original-S1-installed-fence.md)에서977파일의 두 노드 설치·원래 S1 inode2개
차단·공식 명령4회/별도 재생2회를 완료했다. 설치본304수집/실행/통과·신규0이며 원문/이력/source/회계를 보존했다.
다음은 현재 실행 종료·자원/장치 재수용의 적격 근거와 기존 독립 중앙 결정이다.
파일 차단·설치·driver/reset/reboot를 반복하거나 이를 정상 GPU/비영 정산 수용으로 바꾸지 않는다.

## v0.829 후속 이력 실제 거절 뒤 현재 재수용 연결

[실제 공급과 다음](incident-native-installed-denial.md) · [검증](../evidence/incident-native-installed-denial-2026-11-06.json).
현재976파일을 두 노드에 비활성 설치하고 원래 S1 표식2개·공식 명령8회·별도 프로세스 재생을 수용했다.
설치본263수집/실행/통과·신규0이며 원래967/source119/S1 bytes·중앙35테이블과 Unknown을 보존했다.
새 설치의 지원 S1 거절은 모든 옛/커널 경로의 fence나 현재 종료/장치 재수용이 아니다.
다음은 적격 기동 전 중단 복구 생산자/검증기·현재 자원/장치 재수용·기존 독립 중앙 사고 결정이다.
이후 정상 비영 GPU·다중노드 P1→동일P2→P3/고정RC로 마친다. 완료한 설치/접수/표식과 driver 연구를 반복하지 않는다.
현재 상태/티켓은 짧게 유지하고 이전 장기 이력·상세 계약을 원문 bytes 그대로 별도 파일에서 참조한다.

## v0.829 후속 이력 원래 S1 새 실행 거절과 실제 적용 연결

[계약·다음](incident-native-retirement.md) · [검증](../evidence/incident-native-retirement-2026-11-06.json).
원래 S1과 현재 사고/custody를 결속한 deny-only 표식을 새 host intent와 동일 writer lock으로 연결했다.
관련263통과/신규44·실제 원문2개24,576바이트 read-only 대조이며 새 코드 노드 공급/표식은0이다.
거절·부분 실패 보존은 과거 종료/GPU 반환을 증명하지 않는다. GPU2/Credit780μC Unknown·기존 회계/guard는 유지한다.
다음은 같은 source-bound 설치 공급/실제 거절·적격 현재 자원/장치 재수용·기존 독립 중앙 결정이다.
이후 정상 비영 GPU·다중노드 P1→동일P2→P3/고정RC로 마친다. 이전 접수/중앙 공급·driver 연구를 반복하지 않는다.

## v0.829 후속 이력 보존 API 실제 공급 뒤 반환 근거 연결

[실제 공급과 다음](incident-custody-installed-supply.md) · [검증](../evidence/incident-custody-installed-supply-2026-11-06.json).
참조 API/CLI를 같은 중앙에 공급하고 원래 참조 보존·같은 key 재생을 수용했다. 기존4 Deployment/Secret UID와
release 외 자격/설정·gateway2/binding·guard2를 보존했다. 설치본6파일443통과와 실제 CPU 공급/정리를 구분한다.
GPU 예약량2/Credit780μC Unknown은 유지한다. 다음은 custody SHA와 현재 사고/차단을 적격 기동 전 종료·현재 자원
회수/장치 재수용 생산자/검증기·기존 독립 중앙 결정에 연결하는 것이다. 완료한 공급/접수/retirement는 반복하지 않는다.
참조·빈 S1·Pod 부재를 반환/정산 권한으로 쓰지 않는다. 첫 배포판은 아직 미완료다.

## v0.829 후속 이력 이번 사고 접수와 보존 참조

[계약](incident-pre-native-custody.md) · [검증](../evidence/incident-pre-native-custody-2026-11-06.json).
기존 공식 사고 접수로 이번 원래 attempt 영구 거절·중앙 quarantine을 확인했고 GPU2/Credit780μC Unknown은 유지했다.
참조 API/CLI는 기존 journal·CAS·멱등성·감사를 재사용하며 로컬 구현했다. 참조와 terminal을 원문/물리 fence로 승격하지 않는다.
다음은 같은 설치 공급·보존과 실제 현재 자원 회수/장치 재수용 생산자·심사 연결이다. 완료 접수/retirement와
과거 종결 사고·driver/reset/reboot를 반복하거나 참조 보존만으로 보류를 해제하지 않는다.

## v0.829 후속 이력 유지보수 사전 검사와 종료 조회

[계약](maintenance-admission-exit.md) · [검증](../evidence/maintenance-admission-exit-2026-11-06.json).
이미 있던 유지보수 차단을 예약 전에 놓치지 않도록 중앙/정책 효과 전 현재 목록 검사를 연결하고,
원래 기록 기반 종료 확인·서버 dry-run 명령을 제공한다. 실제 사전 거절은 확인했지만 guard2 철회는
자동 안전 검토가 실행 전에 거절해 정확한 전역 범위 확인을 요청했다. 독립적인 기동 전 중단의 중앙 복구 구현은 계속한다.
GPU2/Credit780μC Unknown을 timeout/SQL/빈 S1로 해제하지 않고 이전 종결 사고·driver/reset/reboot는 반복하지 않는다.

## v0.829 후속 이력 실제 S1과 유지보수 종료 누락

2026-11-06 · [계약과 실패](original-bootstrap-maintenance-cut.md) · [검증](../evidence/original-bootstrap-maintenance-cut-2026-11-06.json).
실제 원래 child2개에서 전체 이미지/S1을 예약 전에 확보했지만, 남아 있던 유지보수 정책의 GPU Pod 거절을
예약 전 검사하지 못했다. 새 권한이나 GPU가 필요한 문제가 아니다. 공식 Stop/원래 종료와 원문 보존을 확인했고
새 GPU2/Credit780μC Unknown은 유지했다. 내구 namespace 준비와 pending-close의 최초 표식/양쪽 선검사를 보정했다.
다음은 공식 유지보수 종료·기동 전 중단의 중앙 복구→같은 GPU 정상 비영 정산·다중노드P1→동일P2→P3/RC다.
이전 사고/설치/source/driver 작업을 반복하거나 빈 S1·Pod 부재로 보류를 해제하지 않는다.

## v0.829 후속 이력 내구 기록과 원래 시작 입력

2026-11-06 · [계약](runtime-durable-evidence.md) · [검증](../evidence/runtime-durable-evidence-2026-11-06.json).
내구 저장소를 사용하지 못하던 원래 실행5경로의 불필요한 `/tmp` 출력 강제를 공통 생성기로 보정했다.
exclusive/경로 pin·child/부모 fsync·부분 기록 보존과 현재 권한/CAS·원자 회계는 유지한다.
두 노드의 실제 빈 boot별 bpffs·현재 인프라/전체 packet을 준비했지만 native/S1/GPU 정산 성공으로 표시하지 않는다.
관련 최종 고유486/신규20을 검증했고 fixture 재검증18·예비/중단 결과를 중복 합산하지 않았다. 이번 전수 실행은0이다.
다음은 한 원래 paired bootstrap/관측 수명과 내구 S1→같은 GPU 비영 중앙 정산·지원 다중노드P1→동일P2→P3/RC다.
완료 layout/키/CNI·빈 mount 최초 설치·source 회전·사고/driver/재승인/gateway 복귀를 다시 gate로 만들지 않는다.

## v0.829 후속 이력 양 노드 실행 입력과 source 연결 준비 완료

2026-11-06 · [계약](source-transport-preparation.md) · [검증](../evidence/source-transport-preparation-2026-11-06.json).
source 조회 시간 초과를 자격/권한 문제로 확대하지 않고 교체 전 Pod IP와 현재 Service/endpoint를 대조했다.
새 원래 수명용 연결 입력만 준비하며 source ID·키·epoch·원문과 기존 live 객체는 보존한다. 실제 GET12개·파일119개 불변이다.
같은 설치2개의 layout/native 키/CNI 최초 준비·임시 객체4개 UID 정리와 관련432통과를 완료했다.
다음은 원래 paired bootstrap/관측 S1·이미지/접근→같은 GPU 비영 중앙 정산·지원 다중노드P1→동일P2→P3/고정RC다.
완료된 최초 입력 준비나 사고/source/driver·재승인/gateway 복귀를 다음 gate로 반복하지 않는다. 실제 GPU 정산 수용은 남아 있다.

## v0.829 후속 이력 같은 gateway 복귀와 배치 승인 완료

2026-11-06 · [복귀 계약](completed-gateway-maintenance-resume.md) · [검증](../evidence/gateway-partial-successor-2026-11-06.json).
같은 Deployment/원래 부분 발행 이력을 보존해 현재 schema 설정과 제한된 기동 예산으로 복귀했다.
실제 서버·TLS/인증·CLI·제한 권한과 새 미예약 Draft의 배치 승인을 확인했다. workstation1의 GPU 가용량도
기존 validator Pod1 정상 재검증으로 복구했으며 driver/reset/reboot·source 회전은 하지 않았다.
다음은 예약 전 새 원래 journal/이미지·접근 준비와 같은 GPU의 정상 비영 정산·지원 다중노드P1→동일P2→P3/고정RC다.
CPU/운영자 CUDA smoke·사고 처리·배치 승인은 사용자 GPU 정산 수용을 대신하지 않는다.

## v0.829 후속 이력 같은 scope owner와 gateway 승인 연결

2026-11-06 · [계약](serving-scope-approval.md) · [검증](../evidence/normal-p1-owner-gateway-2026-11-06.json).
기존 공식 reconcile/owner 경로로 같은 scope Ready6·원래11 UID/spec을 확인했고 별도 소유권이나 namespace는 만들지 않았다.
gateway의 불변 CREATE/TLS 이력을 보존하면서 현재 DB 명시 재승인만 재조회하도록 연결했다. 회계·Unknown·retirement는 그대로다.
다음은 같은 gateway의 현재 CPU/peer 복귀·새 placement→새 GPU 정상 비영 정산/다중노드P1→동일P2→P3/고정RC다.
완료 중앙 공급/재승인·owner 검토/source/driver를 반복하거나 GPU backing 연구·선택 기능을 종료 조건에 더하지 않는다.

## v0.829 후속 이력 실제 공급과 원래 scope 재승인 완료

2026-11-06 · 제품 `f6f4b9d8` · [수용 기록](../evidence/scope-readmission-supply-2026-11-06.json).
같은 후보를 원래 설치에 공급하고 원래 scope CAS3→4를 수용했다. worker 중지/두 worker0 공급/명시 재승인/새 worker만 복귀로
namespace 만료 정리 경쟁을 피했으며 현재11 UID·33테이블/회계·원문을 보존했다. 설치본105통과와 실제CLI9성공은 이전316/78과 합산하지 않는다.
다음은 현재 같은 owner/placement/gateway와 원래 수명의 reserve 전 준비→같은 GPU 정상 비영 정산·지원 다중노드P1→동일P2→P3/RC다.
완료 공급·재승인·source/사고/driver/reboot/reset은 반복하지 않는다.

## v0.829 후속 이력 공식 종결 이후 활동 분류 보정

2026-11-06 · [분류 계약과 공급 순서](incident-scope-activity.md) · [검증](../evidence/incident-scope-activity-2026-11-06.json).
공식 종결된 옛 group이 다음 실행 준비를 막던 scope/gateway 조회를 수정했다. 원래 retirement·예약/hold 반환을 확인하고
미종결 Unknown과 호출 slot은 계속 보호한다. 관련316통과·전체35,652수집만이며 실제 READ ONLY 후보 조회에서10테이블을 보존했다.
다음은 scope-worker CAS 중지→같은 후보 공급→원래 scope 명시 재승인→새 worker 복귀와 현재 owner 연결이다.
실제 GPU 정상 비영 정산·다중노드P1→동일P2→P3/RC는 남아 있다. 완료된 사고/driver/source 연구를 반복하지 않는다.

## v0.829 후속 이력 같은 scope 재승인과 정상 실행 준비

2026-11-06 · [재승인·공급 순서](serving-scope-approval.md) · [검증](../evidence/normal-p1-readmission-2026-11-06.json).
원래 사고 종결 뒤 같은 설치의 만료된 scope를 매번 삭제/재생성하지 않도록 기존 불변 계획과 새 현재 승인을 분리했다.
공식 관리자/CAS/불변 이력·감사를 유지하고 과거 실행/회계를 연장하지 않는다. 관련295통과·별도 offline 설치78통과(미합산),
전체35,631수집만이다. 실제 정책·시작 창300초·새 미예약 초안/예산 사전 검사를 준비했고 scope 코드는 아직 실제 미공급이다.
다음은 동일 후보 공급/명시 재승인, 이미 공식 종결된 원래 group까지 활성으로 세는 scope/gateway 분류 보정과 실제 정상 GPU 정산이다.
미종결 Unknown·다른 실행 보호는 유지하며 새 namespace/source·재부팅/driver 진단을 다음 작업으로 반복하지 않는다.
같은 GPU 비영 정산·다중노드P1→동일P2→P3/RC가 남아 있다.

## v0.829 후속 이력 schema068 실제 중앙 공급과 현재성 조회 완료

2026-11-04 · [실제 배포·복원·도구](incident-disposition-supply.md) · [검증](../evidence/incident-disposition-supply-2026-11-04.json).
기존 설치의 공식067→068 migrate와 격리 복원·재시작/역할5·원래 역사 객체150 보존을 확인했다.
중앙3 Ready/사용자 worker0·원래 UID를 유지하고 catalog 계정에 이름 제한 metadata GET-only2객체만 연결했다.
자체 GET4와 사고 조건 조회 성공·고유261관련 통과·전체35,591수집만이다. GPU/source·계정/최종 심사·재무 해제는 없다.
남은 것은 실제 정식 별도 플랫폼 관리자 심사와 원래 사고 종결, 이어 P1→동일P2→P3/고정RC다.
더 높은 kubeconfig나 완료 공급/유지보수 반복을 요구하지 않는다.

## v0.829 후속 이력 최종 사고 결정·중앙 원자 처리 로컬 완료

2026-11-04 · [최종 계약·도구·다음](incident-disposition.md) · [검증](../evidence/incident-disposition-2026-11-04.json).
schema068에서 기존 journal/Credit/예약/slot·감사를 원자 연결하고 정상 정산과 사고 처리의 경쟁을 분리한다.
새 /tmp DB 관련36전체파일 고유1,267통과·신규41(사고40/migration1)·최종 실패/skip/중복0이다.
전체35,570수집만이며 같은 SHA 사례 보존과 매개변수 수정/시험 환경 보완 재실행을 구분했다. 예비 결과는 미가산이다.
실제 pilot은067·미공급이다. 실제 심사자는 플랫폼 계정이며 더 높은 kubeconfig가 아니다.
원래 이력은 유지하고 필요한 중앙 공급·실제 최종 결정 후 P1→같은P2→P3/RC를 진행한다.

## v0.829 후속 이력 신원 등록과 별도 심사자 연결 로컬 완료

2026-11-04 · [등록 계약·운영 순서·다음](principal-registration.md) · [검증](../evidence/principal-registration-2026-11-04.json).
관리자 전용 principal 등록과 실제 DB-owner만 허용하는 기존 OIDC 결속을 연결했다.
자격/역할/membership·quota/Credit 자동 발급 없이 현재 관리자·absence CAS·멱등/원자 감사를 유지한다.
로컬 별도 신원 driver 심사·철회 재검사/실제 CLI·HTTP·분리 DB 역할을 관련186통과/신규34로 검증했다.
전체35,529수집만이며 실제 pilot 공급·계정/최종 심사·회계/GPU 변경은 없다.
다음은 현재 증거와 기여자 분리를 지키는 최종 사고 결정·기존 중앙 원자 처리와 실제 수용이다.
등록 자체를 독립 심사나 사고 종결로 승격하지 않고 완료 source/유지보수/진단·변경 없는 node 설치를 반복하지 않는다.
이후 실제P1→동일P2→P3/RC를 유지한다.

## v0.829 후속 이력 양 GPU 실제 source 서명 driver 기록·중앙 보존

2026-11-04 · [실제 공급·수용·다음](incident-source-driver-acceptance.md) · [검증](../evidence/incident-source-driver-acceptance-2026-11-04.json).
968 설치본 관련375통과/개발 bridge0·기존 중앙 CAS·양 노드 비활성 공급 뒤 실제 TITAN RTX/GB10의
공식 source-only 서명 journal2·자기4KiB 검증/정리와 기존 중앙 DriverProbeRetained/current/cut을 수용했다.
source10을 그대로 쓰며 관리자 token 목적지를 넓히지 않았다. 기존 source9/10·실패 Dispatch·예약2/hold180/slot0은 보존했다.
이는 독립 심사나 사고/정상 정산이 아니다. 다음은 정식 신원 등록·기여자 분리된 최종 심사와 기존 중앙 원자 사고 종결이다.
완료한 source 회전·Before/reboot·공급/driver 진단을 새 gate로 반복하지 않는다. 실제P1→동일P2→P3/RC까지 유지한다.

## v0.829 후속 이력 driver 입력의 source 전용 읽기 구현

2026-11-04 · [구현·실행 순서·다음](incident-driver-source-read.md) · [검증](../evidence/incident-driver-source-read-2026-11-04.json).
관리자 자격 복사를 없애기 위해 기존 source bearer에 자기 node 현재 입력만 읽는 5분 위임을 연결했다.
매번 현재 source·위임자 역할/revision·최신 불변 위임·입력 SHA·만료를 재검사하고 기존 journal·독립 심사·원자 기록을 재사용한다.
관련375통과/신규34·전체35,495수집만이며 host/CUDA는 TEST·실제 공급/회계 변경0이다.
다음은 필요한 offline 공급→실제 적격 source10 driver journal/중앙 보존→독립 최종 심사/기존 중앙 원자 사고 종결이다.
이 읽기 위임은 새 GPU/fence/회계 권한이 아니며 완료한 source 회전·Before/reboot·백업/진단을 다시 요구하지 않는다.
이어 실제P1→동일P2→P3/RC까지 전체 목표를 유지한다.

## v0.829 후속 이력 source 전환과 양 GPU 진단

2026-11-04 · [구현·실제 결과·다음](incident-source-transition-current-probe.md) · [검증](../evidence/incident-source-transition-current-probe-2026-11-04.json).
원래 source4개9→10·구 자격 거절·원래 After2의 중앙 보존과 현재 입력을 연결했다.
비GPU helper의 실제 장치 EPERM을 확인해 Dispatch 전 FD 검사를 보정·관련199통과/신규14·전체35,461수집만이다.
workstation1의 복구 전 driver 탐지 실패에 묶인 toolkit Pod1은 원래 DaemonSet의 정상 재검증으로 복귀했다.
자격/키 없는 별도 CUDA 진단은 양 GPU의 자기 context·4KiB 검증/정리에 성공했다. 이를 적격 driver journal이나
사고/정상 정산으로 바꾸지 않는다. 실패 Dispatch 보존·guard 유지·원래 예약2/hold180/slot0·자기11UID 정리다.
다음은 적격 실제 journal/독립 최종 심사/기존 중앙 원자 사고 종결이며 관리자1개를 자기 승인으로 우회하지 않는다.
그 뒤 실제P1 비영 정상 정산/다중노드→동일P2→P3/고정RC다. 완료 source 회전·유지보수·진단/백업 반복 gate0이다.

## v0.829 후속 이력 양 노드 실제 After와 workstation1 복구

2026-11-04 · [실제 범위·원인·복구](incident-kernel-transitions.md) · [검증](../evidence/incident-kernel-transitions-2026-11-04.json).
원래 Prepared에서 양 노드 단회 정상 reboot와 원래 journal의 실제 After2를 연결했다.
workstation1은 삭제된 실행 커널136 모듈 때문에 overlayfs/RKE2 복귀가 지연됐다. 사용자 root 실행으로
같은 Ubuntu 모듈/headers와 같은 NVIDIA610.43.02를 복원·같은 boot에서 복귀시켰다. 추가 reboot/reset은 없다.
자동 교체된 API/DB Pod를 원래 컨트롤러·PVC로 검증하고 예약2/hold180/slot0·source9 보존을 실제 대조했다.
이번 pytest0·이전185 미가산·Ruff F13·감사340참조·임시8UID 부재/자기 quota0다.
다음은 source 전환/중앙 After observe·driver 재수용과 독립 최종 심사/중앙 원자 사고 종결,
실제P1 비영 정산/다중노드→동일P2→P3/고정RC다. 완료 reboot·Before·백업을 반복하지 않는다.

## v0.829 후속 이력 실제 Before와 중앙 Prepared

2026-11-04 · [실제 범위·다음](incident-maintenance-before.md) · [검증](../evidence/incident-maintenance-before-2026-11-04.json).
기존 키 decoder 수정967을 양 노드에 실제 공급하고 공식 CLI Before와 status 재열기를 수용했다.
새 임시 작업을 추가하지 않고 설치 세션 안에서 사전 기록을 남긴 뒤 자기4UID를 정리했다.
설치본185통과·신규ID0이며 과거/source/실패 예비 결과와 더하지 않는다. 중앙 제품 bytes는 같아 재배포하지 않았다.
원래 두 Before·현재 plan·검증한 백업을 참조한 순차 영향 계획이 공식 Prepared/current로 연결됐다.
원래 재무/source9·이전 설치/원문은 보존했고 arm·reboot·반환/사고 회계는 아직 없다.
다음은 원래 영수증/journal의 실제 유지보수·After/source/driver 재수용→독립 심사/중앙 원자 사고 종결,
실제P1 비영 정산/다중노드→동일P2→P3/고정RC다. 완료 공급·Before·준비를 반복 gate로 삼지 않는다.

## v0.829 후속 이력 기존 키 호환과 유지보수 복원 준비

2026-11-04 · [구현·실제 범위·다음](incident-maintenance-readiness.md) · [검증](../evidence/incident-maintenance-readiness-2026-11-04.json).
실제 원래 source 키가32바이트인데 새 사고 CLI가 ASCII만 요구한 불일치를 수정했다.
원래 파일을 변환/재생성하지 않고 공통 decoder를 적용·기존 private/FD/영속성 검사를 유지했다.
관련185통과·신규40·전체35,447수집만이다. 실제 키4개의 영속성/공개 키/원본 SHA와
보존 pilot DB5개의 읽기 전용 백업·새 `/tmp` 격리 복원/재시작·archive5개/21파일 대조를 마쳤다.
과거 만료 DB 인증서는 변경하거나 검증을 끄지 않았다. 임시64MiB 제한과 namespace schema 가정,
psql JSON 줄바꿈 등 보조 스크립트 오류를 실제 규모/응답에 맞춰 보정하고 실패 기록을 보존했다.
백업·키 확인을 새 반환 권한으로 취급하지 않으며, 필요한 노드 공급/실제 장치 재수용과 독립 심사/
중앙 원자 사고 종결로 이어간다. 완료 준비·공급·routine 승인을 반복 gate로 만들지 않는다.
그 뒤 실제P1 비영 정산/다중노드→동일P2→P3/고정RC까지 전체 목표를 유지한다.

## v0.829 후속 이력 중앙과 양 노드966 공급·원래 사고 복구

2026-11-04 · [공급·한계·다음](incident-recovery-deployment.md) · [검증](../evidence/incident-recovery-deployment-2026-11-04.json).
중앙966을 실제 공급하고 원래 사고를 공식 접수해 영구 거절/노드 격리에 연결했다. 설치347·도구368통과는 별도다.
첫 /tmp 전용 영수증 경로 거절은 변경 전 실패였다. 기존 owner0700 보존 디렉터리와 dirfd/fsync를 허용해
불필요한 저장 위치 조건을 제거하고 덮어쓰기·권한·경쟁/실패 검사는 유지했다. 신규15·전체35,407수집만이다.
실제 CAS5/replay0·Ready3/worker0·원래 요청1·동일 receipt·예약2/hold180 보존을 확인했다.
후속 [양 노드966 공급](incident-node-installation.md)·[검증](../evidence/incident-node-installation-2026-11-04.json)은
검증한 동일 wheel을 재사용·원래 승인 mount/caps·새 비활성 prefix만 사용했다. 각966/45자료·기존946/
source 원문903 보존·4UID 정리·실제 host 읽기/help6이며 새 pytest/전수0·현재 감사96참조다.
다음은 실제 유지보수/장치 재수용→독립 심사/기존 중앙 원자 사고 종결→실제P1→동일P2→P3/RC다.
AwaitingFencing을 종료/반환/정산 성공으로 표시하거나 완료 공급·접수·routine 승인을 반복하지 않는다.

## v0.829 후속 이력 원래 사고 실행의 영구 재실행 거절

2026-11-04 · [계약·범위·다음](incident-execution-retirement.md) · [검증](../evidence/incident-execution-retirement-2026-11-04.json).
새 host 저장소·migration 없이 최초 불변 사고 요청을 기존 중앙 runtime 권한 검사에 결속했다.
향후 노드 격리 해제와 원래 실행의 부활 방지를 구분하고 정리·State와 현재 권한은 유지한다.
관련11전체파일347통과·신규35·전체35,392수집만이다. 실제 cluster/GPU/회계 변경은 없다.
다음은 실제 거절/장치 재수용 결합·독립 최종 심사·기존 중앙 원자 사고 처리와 필요한 공급/보존 자료 복구 준비다.
이어 실제P1→동일P2→P3/RC를 수용하며 중앙 거절을 물리 반환이나 예약 해제로 바꾸지 않는다.
완료한 gate·routine 승인을 반복하거나 추가 backing 연구를 출시 조건으로 삼지 않는다.

## v0.829 후속 이력 source 이력과 driver의 현재 입력 결합

2026-11-04 · [구현·한계·다음](incident-source-handover.md) · [검증](../evidence/incident-source-handover-2026-11-04.json).
불변 source 등록 이력과 현재 행을 대조해 단순 boot 편집을 세대 교체로 승인하지 않는다.
공식 등록/회전/철회와 현재 driver 서명·원래 유지보수의 로컬 연결을 완료했다. 관련184통과/신규25·전체35,357수집만이다.
진단 자체 probe에는 새 gate를 만들지 않으며 현재 cut과 역사 receipt를 구분한다. 실제 cluster/GPU/회계 변경은 없다.
다음은 구세대 host 실행 차단·실제 장치 재수용과 독립 최종 심사·기존 중앙 원자 사고 처리다.
필요한 공급과 보존 자료 복구 준비를 묶어 실제P1→동일P2→P3/RC로 진행하고 완료 관측/시험·승인을 반복하지 않는다.

## v0.829 후속 이력 — 실제 차단 검증의 PSA 선행 거절 보정

2026-11-04 · [계약·실제 범위·다음](incident-admission-observation.md) · [검증](../evidence/incident-admission-observation-2026-11-04.json).
읽기 관측에 원래 생성 journal/변경 권한을 요구하지 않고 알려진 guard UID와 현재 의미를 대조한다.
실제 사고 namespace의 PSA restricted 거절 원인을 검사용 Pod 보안 사양으로 보정했으며 정책 완화는 없다.
원래 guard 거절2건·전후 동일 UID/spec/RV/boot를 실제 수용했다. 관련232통과/신규62·전체35,332수집만이다.
이번 현재 관측은 기존 실행 종료/장치 재수용이나 중앙 회계 권한이 아니다. 다음 구세대 host 실행 차단·
장치 재수용 결합·최종 독립 심사·기존 중앙 원자 사고 처리에 연결하고 완료 관측을 반복하지 않는다.
이어서 실제P1 비영 정상 정산/다중노드→동일P2→P3/RC를 수용한다. 선택 연구/승인 반복 gate는 추가하지 않는다.

## v0.829 후속 이력 — 미확정 호출 실행 신원을 사고 계획에 포함

2026-11-04 · [구현·한계·다음](incident-invocation-cut.md) · [검증](../evidence/incident-invocation-cut-2026-11-04.json).
현재 점유 호출/원래 backend 신원·실제 상태를 같은 사고 cut에 고정했다. 늦은 확정/독립 종료의
재조회·원래 intent→backend 잠금을 검증하고 응답 철회·사후 backend 철회는 불필요한 재유지보수
조건에서 제외했다. 사용자 추론 no-store 누락도 기존 미들웨어로 보정했다.
고정 관련12전체파일311통과·신규20·정확 ID/2,306 SHA·Ruff5/mypy3·전체35,270수집만이다.
예비 실패/부분·중단은 미가산·새 PG/API의 로컬 양성/장치 합성 구분·실제 cluster/GPU/회계0이다.
다음은 실제 장치 재수용 결합·호출 cut을 포함한 독립 최종 심사·중앙 운영 부담/hold/quota/slot
원자 사고 종결/별도 projection과 필요한 공급/내구 key/보존 자료 복구다. 실제P1→동일P2→P3/RC와
보호 자료를 유지하며 원래 Unknown/hold를 임의 해제하지 않는다. 완료 gate·routine 승인 반복0이다.

## v0.829 후속 이력 — 현재 driver의 자체 context 검증을 공식 복구 기록에 연결

2026-11-04 · [구현·실제 한계·다음](incident-driver-probe.md) · [검증](../evidence/incident-driver-probe-2026-11-04.json).
기존 maintenance After/head와 현재 source/키·장치·library에 결속한 별도 journal·내구 Dispatch·
고정 자체 context/4KiB buffer 동작·자기 정리·공식 API/client/CLI 보존/독립 검토를 연결했다.
최종 관련9전체파일258통과·신규41·정확 ID/2,304 SHA·Ruff11/mypy10·전체35,250수집만이다.
CUDA/host 합성·실제 자기 CPU 부모/자식 종료1건·실제 cluster/GPU/회계0·원래 원문/Unknown/hold 유지다.
자체 probe를 전체 GPU 반환으로 확대하지 않으며 다음은 실제 guard/발행 명령/구세대 경로와 유지보수
신원의 장치 재수용 결합→독립 최종 심사·중앙 운영 부담/hold/quota/slot 원자 종결과 필요한 공급/
내구 key/보존 자료 복구 준비다. 이후 실제P1 새GPU/비영 정산·다중노드→동일P2→P3/RC 목표를 유지한다.
완료 조회·공급·전수/routine 승인 반복이나 backing/firmware 연구를 새 출시 조건으로 추가하지 않는다.

## v0.829 후속 이력 — 불변 사고 기록을 중앙 새 실행 거절에 연결

2026-11-04 · [구현·실제 경계·다음](incident-launch-quarantine.md) · [검증](../evidence/incident-launch-quarantine-2026-11-04.json).
새 회계기/SQL 없이 원래 사고 target의 cluster/node와 transaction lock을 사용자 추론 prepare/start/
worker/runtime 권한 검사에 연결·다른 namespace/source/Owned 우회 거절·종료/deny/state와 다른 Delete
진행을 유지했다. 고정14전체파일328통과·신규37·정확 ID/2,298 SHA·Ruff7/mypy6·전체35,209수집만이다.
fixture 실패/부분 통과 미가산·기존 Unknown Credit/placement/runtime 보호 완화0·실제 공급/GPU/회계0이다.
다음은 실제 driver 재수용·독립 최종 심사·중앙 운영 부담/hold/quota/호출 slot 원자 사고 종결과 필요한
공급/내구 key/보존 자료 복구 준비다. 중앙 거절을 분산 fence나 반환으로 승격하지 않는다.
같은 장치 실제 복구→실제P1 새GPU/비영 정상 정산·다중노드→동일P2/P3/RC 목표와 보호 자료를 유지한다.

## v0.829 후속 이력 — 원래 유지보수의 단회 정상 재부팅 제어

2026-11-04 · [구현·실제 한계·다음](incident-reboot-control.md) · [검증](../evidence/incident-reboot-control-2026-11-04.json).
기존 사건/멱등/감사·signed journal의 단회 intent에 중앙 최초 응답만의 실행권과 현재 권한/기한/
nonce/철회 확인·고정 systemctl ELF FD 실행을 연결했다. 재발행/응답 유실 자동 재호출·GPU reset·
가짜 반환/정산·새 회계기는 없다. 고유 관련180통과(불변137+ID만 보정한 파일43재실행)·신규43·
정확 ID/17 SHA·Ruff11/mypy10·전체35,172수집만이다. 중복/이전 파일43가산0이다.
실제는 양 노드 ELF/filesystem 읽기뿐·key/journal/dispatch 접근·서비스/reboot/GPU/DB 쓰기/설치0이다.
다음은 현재 quarantine·driver/runtime 재수용·독립 최종 심사·중앙 운영 부담/hold·quota 원자 처리와
내구 key/보존 DB·원문 복구 준비를 묶은 실제 사고 종결이다. 이어 실제 새GPU·비영 정상 정산·
다중노드→동일P2→P3/RC를 마친다. 요청 exit0/boot만을 반환으로 삼거나 backing 연구·routine 승인/
완료 공급·전수 반복을 새 gate로 추가하지 않는다. 보호 자료·전체 목표 active를 유지한다.

## v0.829 후속 이력 — 사전 유지보수 pin과 커널 전환 원문·독립 검토

2026-11-04 · [구현·영향·다음](incident-maintenance-history.md) · [검증](../evidence/incident-maintenance-history-2026-11-04.json).
기존 journal/중앙 사건·감사를 재사용한 prospective pin·내구 단회 intent/재개·원래 prefix의 커널 전환·현재 기여자 분리 검토를 API/client/CLI로 구현했다.
고정6전체파일170수집/실행/통과·신규36·17 SHA/정확 ID·Ruff12/mypy11·전체35,129수집만이다.
실제 양 노드 reader 읽기 통과/현재 보존 DB·스토리지·Rancher 배치를 확인했으나 hardware/DB 쓰기0·새 설치0이다.
다음은 실제 유지보수 제어와 현재 quarantine/driver 재수용·독립 최종 심사·기존 중앙 운영 부담/hold/quota 원자 처리다.
정상 정산에 가짜 사용량을 넣지 않고 커널 이력 검토를 반환으로 승격하지 않는다. 전체 실제P1→동일P2→P3/RC 목표와 보호 자료를 유지한다.

## v0.829 후속 이력 — 실제 장치 신원을 고정하고 같은 사고의 재계획을 지원

2026-11-04 · [구현·실제 범위·다음](incident-device-scope.md).
기존 source4와 양 노드 kernel proc 장치 UUID/boot를 실제 READ ONLY로 대조하고 scope 고정·source 등록/회전 경쟁·
rank별 수량·처음 장치 baseline 보존·같은 사고 ID 재계획을 API/client/CLI에 연결했다. 관련3전체파일64수집/실행/통과·신규25·전후10 SHA/정확 ID/JUnit·Ruff8/mypy7·전체35,093수집만이다. [검증](../evidence/incident-device-scope-2026-11-04.json).
원래92자료를 backup 볼륨에도 비공개 복사/fsync하고 원본·복사 SHA를 대조했다. 원본 변경/삭제·key/FD 재구성0이다.
현재 GPU 관리 parent/root 장치 program0·Pod/등록만으로 종료·재수용을 주장하지 않는다. 실제 회계/host/GPU 쓰기0이다.
다음은 이 기준에 연결한 사고용 유지보수 제어·긍정 종료/장치 재수용·독립 심사/중앙 운영 부담과 원자 회계다.
새 native owner로 과거 graph를 채택하거나 완료 조회/공급을 반복하지 않는다. 실제P1→동일P2→P3/RC 목표·보호 자료를 유지한다.

## v0.829 후속 이력 — 승인된 사고 복구 계약을 공식 접수·현재 실제 검증에 연결

2026-11-04 · [계약·구현·잔여](lost-evidence-incident-intake.md).
새 사용자 목표가 원문 유실 사고와 운영 측 부담 정책을 명시 채택했다. 이전 blocked/미승인은 역사 기록이다.
기존 journal/멱등/감사/권한·예약 잠금을 쓰는 계획 GET·접수 POST/client/CLI를 구현했다.
새 회계기·SQL 이행·정상 사용량 위장은 없고 요청의 반환/정산 권한은 모두 false다. 관련5전체파일87수집/실행/통과·신규16·실패/오류/skip0·Ruff8/mypy7·전체35,068수집만이다. [검증](../evidence/lost-evidence-incident-intake-2026-11-04.json).
기존 guard의 GPU/runtimeClass 서버 dry-run2거절과 원래 R2의 gp_api READ ONLY 계획 적용을 실제 확인했다.
새 Kubernetes 실행 차단과 기존 실행 종료/장치 회수는 구분한다. 다음은 실제 증거 생산자·현재 독립 심사·
운영 부담/hold·quota 원자 처리와 실패/경쟁/재시작, 이어 실제P1→동일P2→P3/RC다.
완료 설치/source/전수·routine 재승인을 반복하지 않으며 전체 출시 조건·보호 자료를 보존한다.

## v0.829 후속 이력 — 복구 입력 결손 연속3회·이전 goal blocked·당시 계약 제안 미승인

[현재 적용성·변경 제안](current-recovery-applicability.md) · [실제 조회](../evidence/current-recovery-applicability-2026-11-03.json).
[연속3회 차단 감사](../evidence/current-recovery-blocked-audit-2026-11-03.json).
현재946/source9·중앙 연결은 완료 상태를 유지한다. 실제 같은 R2의 원래 signed S1은 존재하지만0연산/header·head 불변·원래 owner/FD 종료이며 중앙 적격6종 근거0·공유GPU2/2 예약·Unknown180 유지다. 현재 권한 부족이나 새 설치로 해결할 결함이 아니다. 마지막 공급 진전 `b86f2f04` 뒤 세 연속 goal turn이 같은 조건의 no progress이며 세 번째의 실제 READ ONLY·quota6 cap2/reserved2·현재 권한/노드/boot/helper/가드/2,407소스 불변을 확인했다. goal tool은 **blocked**를 반환했고 전체 목표는 전후 동일하다. 제품/TEST·실제 쓰기/GPU·새pytest0·이전35,052/230 ID 참조만·설치/전체 회귀 반복0이다.
현재 과거 Unknown 소급 금지 계약 안에서는 없던 원래 근거를 만들 수 없다. 같은 개발 GPU 재사용을 위한 관리자 원문 유실 사고·내부 예산 손실 처리와 실제 자원 차단·재수용 계약을 **별도 제품 결정안**으로 제시했으며 승인·구현·적용은 하지 않았다. 새 source의 과거 증명·정상 측정 사용량 위장·임의 SQL/timeout/별칭 우회·중복 회계는 제안에 포함하지 않는다. 결정 후 기존 중앙 원자 회계·감사와 실패/경쟁/재시작 시험·실제 긍정 근거를 요구한다. 완료 공급/전수 반복0·P1→동일P2→P3/RC 전체 목표와 보호 자료를 유지한다.

## v0.829 후속 이력 — 필요한 연결 완료·실제 복구/사용자 수용으로 진행

[실제 범위·잔여](response-runtime-connection.md) · [검증](../evidence/response-runtime-connection-2026-11-03.json).
개발 전용 클러스터의 기존 승인 범위를 적용해 FIRST2·같은 source4 CAS8→9/current/옛401·중앙946(`180021bb6977`)/067 실제 TLS 반입/CPU smoke·원래5UID CAS/Ready3·사용자 worker0·replay 추가교체0을 완료했다. 기존821/새82 source·원문92·원래 DB/PVC/노드/가드 보존·임시13UID 정리·system Pod/quota0이다. 새pytest0·같은 제품/script/TEST2,407파일의 기존 전체35,052통과 참조만·private23 Ruff다.
보관 helper/개발 검증 경로 오류 때문에 성공한 image 생성이나 중앙 교체를 반복하지 않고 미완료 읽기 검증만 재개했다. 허용 host 쓰기는 새 prefix와 새 image 반입으로 명시·DB 이행/역할/RBAC/호스트 서비스/GPU/BPF/driver/reset/reboot 변경0·Unknown180/GPU예약2 유지다.
다음은 P1-O3/R2 원래 정리/독립 제어·적격 반환·재부팅/관측 유실 복구 수용과 실제 사용자 GPU-LWS·기존 비영 원자 정산/지원 다중노드→동일P2/P3/RC다. 필수 복구 부적용을 구현/계약 결손으로 구체화하되 임의 해제·별칭·과거 합성/중복 회계로 대체하지 않는다. 완료 설치/FIRST/source/중앙·DB·전수·routine 승인 반복/선택 확대0·보호 자료/보존35DB 유지·첫 배포판 미완료다.

## v0.829 후속 이력 — 필요한 node 응답 보정만 공급·FIRST/source/중앙 연결로 진행

[실제 설치·한계·다음](response-runtime-deployment.md) · [검증](../evidence/response-runtime-install-2026-11-03.json).
중앙946 대비 응답2파일이 바뀌어 필요한 node 공급만 수행했다. 기존7wheel/31의존·원본1,409·도구161을 재사용·새 native pair와 V6 독립45자료씩 검증·같은 승인 범위의 새 비활성 prefix946을 두 노드에 설치했다. 기존 prefix/manifest99/source821 보존·임시4UID 조건 정리/DB Ready/PVC2 Bound/system Pod0/quota0·제품/TEST/4,890소스 불변이다. 새pytest0·같은 코드의35052통과 참조/미가산·private9 Ruff·이전 source8/중앙946(`195ab52af379`)/067 유지다.
아직 FIRST/source 현재 연결·중앙 보정 image 공급·실제 GPU/LWS/반환/비영 정산은 수용하지 않았다. 다음은 이 필요한 연결부터 P1 원래 복구/적격 반환·현재 사용자 실행/지원 다중노드→동일P2/P3/RC다. 기존 DB067 이행/설치2/전수를 추가 gate로 반복하지 않고 routine 재승인·Unknown 소급·SQL/timeout/별칭 우회·선택 확대0·보호 자료/보존35DB 유지·첫 배포판 미완료다.

## v0.829 후속 이력 — 수정본 고정 전체35,052통과·실제 필수 수용만 남김

[종료 결과·경계·다음](response-offline-install.md#수정본-고정-전수-완료) · [검증](../evidence/response-fixed-full-2026-11-03.json).
main `7b1a74b8`/설치946(`180021bb6977`)/067을 고정한 전체35,052수집/실행/통과·실패/오류/skip/중복/전역 제외/임시PG0·8worker/원래 세션 exit0·4,889소스/HEAD/설치 SHA 동일을 종료 감사했다. 원래35,036+신규16·원래25실패의 이번 전수 통과를 대조·이전/관련 통과 미가산·경고80건/옛 실패 원문은 보존한다. 분할의 다른 worker 위임을 전역 제외로 취급하지 않았다.
이번 새 제품/공개script/TEST·build/설치/DB 이행·실제 변경0이며 실제 GET-only3명령의 인증/노드3/제품5 Ready는 GPU·반환/정산 수용이 아니다. 실제 중앙946(`195ab52af379`)/067·노드944/source8과 구분·보호 자료/보존35DB 유지·RC/첫 배포판 미완료다.
다음은 필요한 공식 공급과 P1 실제 원래 복구/적격 반환·사용자 GPU-LWS/기존 비영 정산/지원 다중노드→동일P2 공식 여정→P3 복구/운영/RC다. 끝난 고정 전수·설치/DB 준비·봉인/성능 prototype을 새 필수 gate로 반복하지 않으며 routine 재승인·Unknown 우회·선택 확대0이다.

## v0.829 후속 이력 — 원래 전수 종료 감사 후 필요한 보정만 main 통합

[결과·보정 대조·다음](response-offline-install.md#원래-전수-종료-감사와-보정본-통합) · [검증](../evidence/response-full-integration-2026-11-03.json).
원래35,036 전부 실행·35,011통과/25실패·오류/skip/중복/잔여PG0·4,876소스/HEAD 동일을 종료 감사했다. 25실패는 현재 수집/관련 정확 ID 세 단계 통과와 대조했고 별도 worktree7커밋을 main `41e2ce2d`로 fast-forward 통합했다. 원래 전수의 source 동결을 감사 후 닫았으며 기존 이력/원문은 보존한다. 제품946(`180021bb6977`)/067·기존 설치 bytes 동일·새 build/설치·DB/실제 cluster/GPU 변경0이다.
통합 직후 기록 시점의 보정본35,052는 수집만/전수실행0·원래35,036보존/신규16·이전 통과 가산0이다. 다음 고정 commit의 검증 설치 prefix/private `/tmp` helper·기존8worker 전체 회귀를 새 실행하고, 필요한 공급/P1 실제 원래 복구/적격 반환·사용자 GPU-LWS·기존 비영 정산/다중노드→동일P2/P3/RC로 이어간다. 완료 설치/DB·봉인 prototype을 추가 gate로 만들지 않으며 routine 승인·Unknown 우회·선택 확대0·보호 자료/보존35DB 보존·첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 전수 유지·부분 실패 대조·진단을 gate로 추가하지 않음

[진행·증거 수준·다음](response-offline-install.md#원래-전수의-부분-종료와-긴-pin-시험-진단) · [검증](../evidence/pin-current-cost-2026-11-03.json).
원래 네 worker0/1/6/7의17,518수집/실행·17,506통과/12실패·오류/skip/임시PG0를 실제 종료 자료로 대조했다. 남은2/3/4/5는 원래 부모와 같은 namespace/PID-start에서 실행 중·snapshot전체34,299통과/실패 보고25는 최종 전수 수용이 아니다. main4,876소스/HEAD는 유지·기존 candidate 보정은 아직 통합하지 않는다.
긴 pin 시험만 별도90초씩 linked/같은 bytes 봉인 진단을 했다. 각각본문 진입/완료 보고0/통과0·자기 진단만 정상 SIGINT/exit2·원래 전수 중단0이며 원래 ELF hash/서명 재검증 위치를 관측했다. 봉인 kernel10검사/venv 유지만 검증했고 시험 완료·속도 개선·다음 launcher 변경0이다. 제품 조건/회계·제품/공개script/TEST·새 실제 cluster/GPU/DB 변경0·보호 자료 유지다.
진단 prototype을 새 필수 작업·설치/권위로 승격하지 않는다. 직전110통과·35,052수집만/이전 통과 미가산·다음 원래 전수 종료 감사/필요 통합·고정 회귀와 P1 실제 원래 복구/적격 반환·사용자 GPU-LWS/기존 비영 정산/다중노드→동일P2/P3/RC·routine 승인/Unknown 우회/선택 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 설치 검증기 양 실행 모드 유지·타입 오류2해소

[변경·실제 수준·다음](release-journey-imports.md) · [검증](../evidence/release-journey-imports-2026-11-03.json).
직전 잔여 mypy2개만 직접 실행 import alias로 해소·원래 모듈/직접 실행 분기·지연 import·호출·반환/실패와 엄격 설치 조건을 유지했다. HEAD shadow2오류/현재0·Ruff/format2·설치본 관련2전체파일110수집/실행/통과·기존102+신규TEST8·실패/오류/skip/중복/잔여PG0이다. 제품946/067·SQL/lock·재빌드/재설치·새 실제 조회/변경/GPU 수용0·보호 자료 보존이다.
전체35,052수집만/전수실행0·기존35,044 ID 유지·이전 통과 미가산·main 원래35,036/4,876소스 전수 유지/snapshot33,769통과/실패 보고25는 종료 전이다. 다음 launcher의 원래 종료 감사 전 거절/spawn import 무효과를 검증·새 전수 worker0이다.
다음 원래 전수 종료/모든 실패·소스 감사→보정 통합·검증 prefix/private helper 고정 회귀와 필요 공급/P1 실제 원래 복구·적격 반환·사용자 GPU-LWS/기존 비영 정산/다중노드→동일P2/P3/RC다. 완료 준비 반복·routine 승인·Unknown SQL/timeout/별칭 우회·선택 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 전수 보존·설치본64검증·개발 클러스터 정상

[기록·실제 범위](response-offline-install.md#후속-전체-회귀-실행-준비와-실제-환경-확인) · [검증](../evidence/response-full-harness-2026-11-03.json).
같은946/067 설치 prefix·같은 helper SHA의 private `/tmp` 경로에서 기존 두 전체파일64수집/실행/통과를 확인했다. 원래 실행기 main guard/기록 외 AST를 보존하고 즉시 실패 기록만 추가·의도한 진단2실패/exit1은 그대로 유지·제품 통과 미가산이다. 제품/공개script/추적TEST·lock/SQL 변경0·새 전수 worker0·완료 설치/DB 여정 반복0이다.
전용 개발 범위의 실제 GET-only 자격·노드3 Ready/기존 boot·제품5 Pod Ready/system 임시 Pod0을 확인했다. 더 높은 kubeconfig·다른 클러스터·routine 승인을 요구하지 않는다. API/Pod 상태를 Unknown 원인/물리 반환으로 확대하지 않으며 실제 변경/DB내용 조회·쓰기/GPU 수용0이다. main 원래35,036/4,876소스를 유지·snapshot32,877통과/실패 보고25는 실행 중 결과다.
다음 원래 전수 종료 감사/필요 보정 통합·검증 prefix/private helper 고정 회귀와 P1 실제 원래 복구/적격 반환·사용자 GPU-LWS·기존 비영 정산/다중노드→동일P2/P3/RC다. Unknown SQL/timeout/별칭 우회·선택 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — offline 설치본 검증·help의 개발 의존 분리

[구현·검증 수준·다음](response-offline-install.md) · [검증](../evidence/response-offline-install-2026-11-03.json).
제품 코드가 바뀐 응답 보정본946(`180021bb6977`)/067만 새7 wheel로 준비·31의존/946 bytes 일치·설치본 transport103통과·공식 CLI27/runtime54/복구help3 smoke를 검증했다. 제품 source bridge·lock/DB 이행·노드/source 재설치 반복0이다. 실제 user journey나 GPU 수용으로 확대하지 않는다.
추가 전수 실패인 격리 help의 packaging 의존을 metadata 함수 내부로 분리·기존 strict parser/hash 조건은 유지했다. 최종 관련102수집/실행/통과·신규1·Ruff2·전체35,044수집만/전수실행0·각 묶음/이전 통과 미가산이다. 기존 조건부 import 타입 오류2개는 baseline과 동일·신규0이나 미통과로 남긴다.
main 원래35,036 전수·소스/HEAD는 보존·분리 worktree에서 보정하며 기록 시점31,508통과/실패 보고25는 최종 집계가 아니다. 실제 중앙946(`195ab52af379`)/067·노드944/source8 유지·새 실제 조회/변경·GPU/정산0·보호 자료 보존이다. 다음 원래 전수 종료 감사/통합·새 설치 prefix 고정 회귀와 필요한 공급/P1 실제 복구·적격 반환·사용자 GPU-LWS/기존 비영 정산/다중노드→동일P2/P3/RC·routine 재승인/Unknown 우회/선택 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 요청/원래 처리 응답 분리·관측120통과

[구현·근거·다음](control-response-wait.md) · [검증](../evidence/control-response-wait-2026-11-03.json).
TLS flush의 원래 예외 체인에서 request/response10초 혼용 TimeoutError를 확인하고 처리 응답만60초로 분리했다. 현재 peer/source/graph·잠금/전후 current·grant/native/sensor·기존 회계는 유지하며 실제 로컬 TLS의 짧은 IO/긴 처리 응답과 timeout 뒤 같은 원래 journal/Known 단일 효과를 검증했다. 관련4전체파일120수집/실행/통과·신규2·Ruff2/mypy1·전체35,043수집만/전수실행0·이전 통과 미가산이다.
후보946(`180021bb6977`)/067·실제 중앙946(`195ab52af379`)/067·노드944/source8 구분·새 build/실제 공급·조회/변경·GPU/정산0·보호 자료 보존이다. main 원래35,036 전수와 소스/HEAD는 보존하며 같은 저장소 분리 worktree에서 구현·시험했다. 기록 시점30,005통과/실패 보고24는 최종 집계/수용이 아니다.
다음은 원래 전수 종료 감사·필요 보정 통합/고정 회귀와 필요한 공급/P1 실제 원래 복구·적격 반환/사용자 GPU-LWS/기존 비영 정산/다중노드→동일P2/P3/RC다. routine 재승인·완료 준비 반복 gate·Unknown SQL/timeout/별칭 우회·새 권위/회계기·선택 확대 없이 첫 배포판 종료 범위를 유지한다.

## v0.829 후속 이력 — 무관한 FD 변화와 원래 정리의 분리·78통과

[재현·보정·잔여](journal-owned-cleanup-regression.md) · [검증](../evidence/journal-owned-cleanup-regression-2026-11-03.json).
전역 FD 번호 집합이 아니라 constructor의 정확 소유 lock/SQLite 연결 종료와 불변 신원/이력을 검사하도록 TEST1파일을 강화했다. 원래21개19통과/2실패·무관 SQLite GC 중에도 소유 자원 닫힘을 재현했고 제품 정리/권한/회계는 불변이다. 신규 FD 열기/닫기2·관련2전체파일78수집/실행/통과·Ruff1·전체35,041수집만/전수실행0·이전 통과 미가산이다.
main 원래35,036 전수의 소스/HEAD를 보존하며 같은 저장소 분리 worktree에서 검증했다. 후보946(`0a2719f8a6d7`)/067·이번 제품/SQL/공급/실제 조회·변경·GPU 수용0·보호 자료 보존이다. 관측 원래 파일34개는33통과/flush1실패로 재현·단일 읽기 전용 진단1실패에서 요청/응답10초 혼용의 응답 read TimeoutError를 확인했다.
다음은 관측 원래 제어 경로의 구체적 결함 보정·관련 시험과 원래 전수 종료 감사/통합·고정 회귀→P1 실제 복구/적격 반환·사용자 GPU-LWS/기존 비영 정산/다중노드→동일P2/P3/RC다. routine 승인·완료 준비 반복·Unknown SQL/timeout/별칭 우회·선택 기능 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — CRI 요청/처리 대기 분리·140통과·전수는 별도 진행

[구현·실패/환경 구분·다음](cri-response-wait.md) · [검증](../evidence/cri-response-wait-2026-11-03.json).
처리 시간이 길다는 이유로 현재 권한/ELF 검사를 생략하지 않고 요청 IO10초와 처리 응답60초를 분리했다. native/grant 기한·원래 journal/FD·peer·중앙 회계는 유지하며 유실 뒤 Known 재접속 단일 효과와 TEST 정리 오류의 원래 원인 보존을 검증했다. 관련4전체파일140수집/실행/통과·신규3·Ruff4/mypy1·후보35,039수집만/전수실행0이다. Go VCS/namespace UID·보관 helper의 실행 경로 문제는 시험 환경에서 보정하고 과거 실패/진단은 보존했다.
이미 승인된 전용 개발 범위는 반복 재질문하지 않는다. main35,036 전수의 원래 코드/HEAD를 보호하려고 같은 저장소 분리 worktree에서 구현·시험했으며, 감사 snapshot25,689통과/실패 보고24·8worker 실행 중은 최종 전수 통과가 아니다. 후보946(`0a2719f8a6d7`)/067과 실제 중앙946(`195ab52af379`)/067·노드944/source8을 구분·새 실제 조회/쓰기/GPU/정산0·보호 자료 보존이다.
다음은 원래 전수 종료 감사·잔여 journal/관측 실패 보정/통합·고정 소스 회귀 및 P1 실제 원래 복구/적격 반환·사용자 GPU-LWS/기존 비영 정산/다중노드→동일P2/P3/RC다. Unknown SQL/timeout/별칭 우회·새 회계기·완료 준비/공급 반복 gate·선택 확대 없이 첫 배포판 종료 범위를 유지한다.

## v0.829 후속 이력 — pinned builder TEST 포트 누락 제거·285통과

[수정·실제 수준·다음](pinned-builder-preflight-regression.md) · [검증](../evidence/pinned-builder-preflight-regression-2026-11-03.json).
전수35,035수집/17,024실행/17,023통과/1실패를 보존했다. synthetic lease/host를 사용하는 pin 전달 시험의 사전 검사 포트 누락을 9개 전체 재현(8통과/1실패) 뒤 TEST1파일에만 보정했다. 정확한5원래객체·검사→설치 순서와 거절 시 무효과 신규1·관련8전체파일285수집/실행/통과·별도collect/JUnit 동일·실패/오류/skip/중복/잔여PG0·Ruff/format1이다. FD/VMA/현재 권한을 우회하거나 제품 타입 검사를 완화하지 않았다.
현재 전체35,036수집/전수실행0·기존35,035 ID 보존·이전17,023/347/재현8 미가산이다. 첫 자동 검토 시간 초과는 프로세스 생성 전 종료·UNIX bind 제약 확인 뒤 같은 로컬 범위 재시도로 실행했다. 제품946/067/공개script/SQL/설치물 변경0·새 실제 조회/변경/GPU 수용0·직전 실제 중앙946/067·노드944/source8 구분/보호 자료 보존이다.
다음 전수는 같은8동시 범위에서 ID를 균형 분할·원래 분할 내 순서 유지·전체 집합 누락0/중복0을 검증하고 실패를 모아 진단한다. 이전 실행의 통과를 재사용하지 않는다. 이어 원래 P1 native/독립 제어·적격 운영 반환/사용자 GPU/LWS/기존 비영 정산·다중노드→동일P2/P3/RC다. 완료 공급/DB 이행 반복·Unknown 소급/별칭 우회·새 회계기·선택 확대·routine 재승인0·첫 배포판 미완료다.

## v0.829 후속 이력 — 전수에서 드러난 옛 TEST 계약 보정·관련347통과

[수정·실패/최종 구분·다음](batch-funded-start-regression.md) · [검증](../evidence/batch-funded-start-regression-2026-11-03.json).
전체35,029수집/547실행/546통과/1실패로 실제 전수를 시작했고, 시작 창까지 예약하는 제품과 옛 배치 TEST의 불일치11사례를 재현했다. 제품 회계를 완화하지 않고 TEST7파일만 정렬·300초 시작 창의 성공/실패/취소6사례와 실제 사용 정산 불변을 검증했다. 14전체파일347수집/실행/통과·별도collect/JUnit 동일·실패/오류/skip/중복/잔여PG0·Ruff/format7이다. 현재 전체35,035수집/전수실행0·이전546/426/2,034 미가산이다. 원래 full8프로세스는 공유 fail-fast로 정상 종료/강제 signal·자동재시작0·전후4,872소스 동일이다.
제품/공개script/SQL/설치물 변경0이므로 공급/DB 이행·노드 설치/source 회전을 반복하지 않았다. 실제 중앙946/schema067·노드944/source8과 원래 환경을 GET-only로 재확인·새 실제 DB조회/쓰기·GPU/LWS/반환/정산 수용0다. 기존 Unknown/보류180/GPU2와 보호 자료 유지·합성 수용을 실제 권위로 승격하지 않는다.
다음 새 고정35,035 전수와 원래 P1 native/독립 제어·적격 운영 반환/사용자 GPU/LWS/기존 비영 정산·다중노드→동일P2/P3/RC다. 개발 전용 클러스터의 기존 승인 범위 재질문·선택 확대·Unknown/별칭 우회·global backing 연구 필수화0·첫 배포판 미완료다.

## v0.829 후속 이력 — 기동 창 중앙 실제 적용·066 업그레이드 누락 제거

[실제 완료·다음](funded-start-deployment.md) · [검증](../evidence/funded-start-deployment-2026-11-03.json).
검증된946을 기존 설치에 실제 적용했고 원래 DB backup→새 `/tmp` 격리 복원/5역할/재시작→owner migrate/bootstrap/check→원래5UID CAS/Ready3·사용자worker0·replay 추가교체0을 완료했다. 기존066을 허용하지 않던 배포 도구2조건만 보정·426관련 전체통과/전체35,029수집만이다. 원장/Credit/Unknown/source150객체를 독립 실제 READ ONLY로 대조했다. 중앙946/schema067·노드944/source8 구분·새 grant/GPU/비영 정산0·기존 예약/보호 자료 유지다.
새 GPU·상향 kubeconfig·routine 승인을 요구하지 않고, agent 변경 없는 증분의 노드 설치/FIRST/source 회전을 다시 gate로 붙이지 않았다. 상세 snapshot 재전송 계획은 안전 검토 거절 뒤 실행하지 않았고 해시만 전달했다. RKE2 연결 종료·검증 어댑터 실패는 원문을 남겨 실제 성공과 분리했다. 임시8UID 정리·system quota0다.
다음 원래 native/독립 제어·적격 운영 반환→정식 사용자 binding/정상 quota·예산/시작 창의 GPU/LWS·관측/기존 비영 정산·다중노드→같은 P2/P3/RC·최종 고정 전수다. 완료한 중앙 공급/DB 이행 반복·global backing 연구 필수화·Unknown 별칭/SQL 해제·선택 기능 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 기동 비용에 맞춘 새 grant 계약·로컬2,034통과

[변경·실제/로컬 구분·다음](funded-cold-start-window.md) · [검증](../evidence/funded-cold-start-window-2026-11-03.json).
118,553ms 사전 검사와 고정30초 기동 창, 시작 여유가 빠진 Credit 최대 예약을 구체적 결함으로 보정했다. 기존 중앙 경로와 원래 grant의 `start_before`를 재사용해 운영자 창·LWS 컴파일·SDK 보고자까지 연결했다. 새 권위/회계기·타임아웃 해제·과거 grant 연장은 만들지 않았다. 기존 기본30초/이력/replay를 보존하고 새 opt-in 창도600초·LWS 합계900초 안에서만 수용한다.
946(`195ab52af379`)/schema067의 관련67전체파일 **2,034수집/실행/통과**·별도collect/JUnit/설치 SHA·실패/오류/skip/중복/잔여PG0·Ruff44/mypy20·audit1,930/이전2,973이다. 초기 실패·fixture/UTC 보정·추가 LWS 결함 재현으로 미착수한19묶음·선택42통과는 최종 수에 더하지 않았다. **전체35,024수집은 전수 통과가 아니다.**
실제944/source8/schema066은 보존했고 GET-only 환경 확인 외 실제 DB/Unknown/host/GPU 변경·새 GPU/LWS/정산 수용0이다. 다음은 원래 native/독립 제어·적격 운영 반환의 실제 수용과 필요한 새 후보 공식 공급·사용자 GPU/LWS/관측/기존 중앙 비영 정산/다중노드다. 운영 반환을 global NVML ALL/전체 firmware backing 연구의 하위 gate로 되돌리지 않는다. 같은 설치 P2→P3/RC·고정 전수로 종료하며 이미 승인된 개발 범위를 반복 승인하거나 선택 기능으로 확대하지 않는다. 첫 배포판은 미완료다.

## v0.829 후속 이력 — 복구 보정 전체944의 실제 적용·정렬 완료

[실제 수용·실패 처리·다음](owned-control-deployment.md) · [검증](../evidence/owned-control-deployment-2026-11-03.json).
개발 전용 클러스터의 기존 승인 안에서 보정944의 두 노드 설치·FIRST·원래 source ID CAS7→8/replay/옛401×4·같은 중앙944/CPU smoke·원래5대상 CAS/Ready3/사용자 worker0/replay 교체0을 완료했다. 임시17UID 조건 정리·이전 설치/source/원문/Unknown/DB/PVC 보존이다. 제품/TEST 추가 변경·GPU/reset/driver/reboot·새 회계기0다.
새 설치본 관련35전체파일1,047수집/실행/통과·별도collect동일·JUnit/ID/944설치·시험 SHA/실패·오류·skip·중복·잔여PG0·audit2,973/이전206이다. 전체34,978수집은 전체 통과가 아니다. 첫 sandbox 제한·system Python 의존 누락·동시 system quota·private 어댑터 사전 오류·초기 집계 경로 오류는 원본과 생성효과 유무를 남기고, 이미 발행한 효과를 자동 재전송하지 않았다. 새 실제 JUnit/ID와 현재 바이트로 최종 결과만 집계했다. 직전472/초기 격리 통과는 더하지 않았다.
다음은 공급/등록/metadata 준비 반복이 아니라 **이944/source8의 원래 native·독립 제어/적격 prospective physical 경계 실제 수용**이다. 과거 Unknown 이력을 소급 생성하거나 namespace/DB/physical 별칭으로 예약을 우회하지 않는다. 현재 사용자/정상 예산 GPU/LWS·관측·기존 비영 정산/다중노드→동일P2/P3/RC·고정 전체 회귀로 진행하며 첫 배포판은 미완료다. routine 재승인·선택 확대0다.

## v0.829 후속 이력 — 초기 실패 공동 정리와 정상 실행 조건 분리 완료·로컬472 통과

[구현·경계·다음](initial-joint-cleanup.md) · [검증](../evidence/initial-joint-cleanup-2026-11-03.json).
GPU 초기 설치가 Known pin에서 멈췄을 때 CPU 정리까지 정상 GPU Ready에 묶이던 입구를 분리했다. 원래 control-only graph/CPU handler/중앙 Owned·journal을 재사용하며 GPU 실행 권한이나 새 상태/회계기를 만들지 않는다. 기존 `--cleanup-owned`가 signed 상태로 경로를 선택한다. 부모를 먼저 정지하거나 CPU 미완료/Unknown을 무시하지 않는다.
제품4(신규1)/TEST2·최종 관련22전체파일472수집/실행/통과·신규30·별도collect동일·Ruff6/mypy4/audit206/이전175·현재 전수0다. 보정 전 wire/거절 subtype 가정과 선택·직전 통과는 미가산했다. 개발944/agent wheel439와 실제940/source7을 구분하며 새 실제 배포/GPU/반환/정산0·GET4/원문/Unknown180/GPU2/보호 자료 유지다.
다음은 필요한 전체 보정944의 공식 공급·현재 원래 native/독립 제어 실제 수용이다. 완료 CPU/author/packet·별도 metadata gate를 반복하지 않는다. 누락 이력 소급·Unknown/quota 별칭 우회 없이 적격 prospective physical/native 경계·현재 사용자 GPU/LWS/관측/기존 비영 정산/다중노드→동일P2/P3/RC/최종 전수·첫 배포판 종료 범위를 유지한다. routine 재승인·선택 확대0이다.

## v0.829 후속 이력 — 부모 종료·승인 계보의 공식 연결과 남은 초기 실패 정리

[구현·검증·잔여](original-parent-control-cli.md) · [증거](../evidence/original-parent-control-cli-2026-11-03.json).
기존 부모 종료에 필요하던 비공식 Python 조작과 부모→root 사이 수동 snapshot 해시 갱신을 제거했다. 원래 S1/StopUnit·현재 권한/lock/CPU 정리를 재사용하며 정확히 완료한 부모3/root2 계보만 허용한다. Unknown/임의 조상/부재를 권위로 승격하지 않는다. 제품5(신규2)/TEST 신규2·기존1 강화·관련15전체파일280수집/실행/통과·신규22·별도collect동일·Ruff8/mypy5/audit175/이전160·현재 전수0다.
개발943/agent wheel438과 실제940/source7을 구분한다. 새 실제 CLI/GPU/반환/정산0·공식 GET4/원문/Unknown180/GPU2/보호 자료 유지다. 보정 전 fixture/경합 예외와 강화 전/직전 통과는 더하지 않았다.
다음은 GPU 초기 실패와 CPU 정리 미완료가 결합돼 기존 공동 cleanup의 정상 Ready 조건에 막히는 필수 복구 연결이다. 원래 Known pin·빈 GPU app 이력·현재 CPU/GPU 권한과 기존 handler를 묶어 control-only로 정리하며, 미완료 CPU를 무시하거나 부모를 먼저 정지하지 않는다. 실패/경쟁/재시작→필요한 공급/실제 독립 물리 제어와 사용자 GPU/LWS/관측/비영 정산/다중노드→동일P2/P3/RC/최종 전수·첫 배포판 종료 범위를 유지한다. 새 회계기·routine 승인·완료 CPU 준비 반복·Unknown/quota 우회·선택 확대0이다.

## v0.829 후속 이력 — 기존 root 복구의 공식 CLI 연결·정확 replay

[구현·시험·실제 경계](original-root-recovery-cli.md) · [검증](../evidence/original-root-recovery-cli-2026-11-03.json).
필수 root 정리에 별도 Python 조작이 필요하던 연결 누락을 기존 `restore_root_detach`/S1/현재 Owned/원래 kernel 경로를 재사용한 CLI로 보정했다. 다른 상태 권위나 회계기를 만들지 않았다. 출력만 잃은 Known은 정확한 Intent/Result 두 사건의 승인 계보와 현재 권한을 검사해 동일 입력으로 이력 replay하며, Unknown/임의 조상은 거절한다.
제품3모듈/TEST2파일·개발941/agent wheel436·관련12전체파일235수집/실행/통과·신규20·별도collect동일·Ruff5/mypy3/audit160·현재 전수0다. 실제940/source7/원문/Unknown180/GPU2는 유지·새 CLI 실제 실행0이다. root 정리 metadata를 물리 반환이나 새 사용자 실행 권한으로 승격하지 않는다.
다음은 원래 creator/부모 종료와 root 정리의 남은 공식 운영·snapshot 인계 및 적격 독립 물리 제어를 연결하는 것이다. 완료 CPU 준비를 반복하거나 과거 Unknown을 지워 통과시키지 않는다. 필요한 변경 공급/실제 수용→현재 사용자 GPU/LWS/관측/기존 비영 정산/다중노드→동일P2/P3/RC/최종 전수·첫 배포판 종료 조건을 유지한다. 선택 확대·새 회계기·routine 재승인0이다.

## v0.829 후속 이력 — 원래 전체 준비 수용·새 시작과 중단 복구 분리

[이번 실제 결과·다음](current-native-handoff.md) · [검증](../evidence/current-native-handoff-2026-11-03.json).
전용 개발 클러스터의 현재940/source7/새 API 입력으로 원래 두 startup·이미지 준비 자식/FD·Ready/current/원래 close exit0·독립 대조를 수용했다. 4임시UID/자격 정리·S1 operations0/Memory0·751수집/실행/통과·새0·현재 전수0다. 제품/TEST·기존 배포/source 회전은 반복하지 않았다.
유효한 현재 인증의 두 member 정책 읽기는409이며 group ApiAbsent/시작·실행 기한 경과·quota6개 cap2/reserved2·Credit exposure blocked를 확인했다. 높은 kubeconfig·반복 승인으로 해결할 문제가 아니다. CPU 준비 조건을 새 사용자 실행 허가로 바꾸거나 Unknown을 임의 해제하지 않는다.
다음은 **같은 설치에서 중단 실행의 독립 제어·fence/반환 복구 구현과 기존 중앙 심사 연결**이다. 원래 이력/현재 host 권한·실제 근거를 유지하고, 현재 Submitted 사용자 binding/정상 예산의 새 실행과 Owned 정리를 구분해 실패/경쟁/재시작을 검증한다. 완료한 author/packet/CPU 준비를 다음 반복 gate로 만들지 않는다. 실제 GPU/LWS/비영 정산/다중노드→동일P2→P3/RC/최종 전수·첫 배포판 종료 조건을 유지하며 선택 기능·새 회계기·Unknown/quota 우회는 없다.

## v0.829 후속 이력 — 변경940 실제 공급·source7/중앙 정렬 완료

[실제 결과·다음 경계](runtime-observation-deployment.md) · [검증](../evidence/runtime-observation-deployment-2026-11-03.json).
직전 사전 검사 수용 뒤 단독 관측 gate를 반복하지 않고 필요한 전체940 공급·두 노드 실제 설치/독립 대조/FIRST·원래4ID CAS6→7/옛401×4·동일 중앙 image 실제 import/CPU smoke/원래5대상 CAS/replay replace0·Ready3/사용자 worker0을 완료했다. 새 설치본 관련2,044수집/실행/통과·신규0·17임시UID 정리·기존 자료/Unknown/DB/PVC 보존이다. 등록/빈 ACK/CPU 기동을 물리 권위로 승격하지 않았다.
다음 같은 설치/source7/새 API의 현재 author·bootstrap/native 입력을 원래 실행 수명에 인계·실패/경쟁/재시작→현재 사용자 실제 GPU/LWS/독립 allocation/fence/반환·기존 비영 정산/다중노드→동일P2/P3/RC/최종 전수다. 끝난 설치/FIRST/source/중앙·metadata 반복 gate·routine 재승인·Unknown/quota 우회·선택 확대 없이 첫 배포판 종료 조건을 유지한다. 새940 native/root/GPU/반환/정산 수용은 아직0·첫 배포판 미완료다.

## v0.829 후속 이력 — 현재 task와 historical 관측 분리·원래 사전 검사 수용

[변경 근거·계약·다음](transient-table-provenance.md) · [검증](../evidence/transient-table-provenance-2026-11-03.json).
실제 원래 owner의 후행 cut에서 직접 행 상대 표 조건과 opening-mm gap을 차례로 확인·현재 closing task와 과거 관측을 구분했다. 모든 실제 행·opening 사실/미관측 flag를 보존하며 현재 task와 보호 행의 기존 요구는 유지한다. root 장착은 호스트 GPU 접근에 영향을 주므로 사전 검사를 삭제하는 단순화는 채택하지 않았다. 반환/권한·중앙 회계도 변경하지 않았다.
관련1,442통과/신규24·실제 원래 owner 최종 사전 검사118.553초 통과·세 수명 정상 종료/6UID 정리/원래 자료 보존이다. 이는 GPU/물리 반환/정산이나 새 전체 설치가 아니다. 다음 필요한 변경 전체940 공식 공급/실제 적용을 원래 native·독립 제어 인계와 묶는다. 단독 probe/완료 공급 반복 gate·Unknown/quota 우회·routine 재승인 없이 실제P1→동일P2/P3/RC·첫 배포판 종료 조건을 유지한다.

## v0.829 후속 이력 — 늦은 task의 양성 원래 인계·원래 owner 잔여 분리

[구현·실제 한계·다음](late-original-cohort.md) · [검증](../evidence/late-original-cohort-2026-11-03.json).
closing-only 새 leader의 빠진 VMA를 임의로 허용하지 않고 원래 pidfd/정확 ns-birth 아래 완전 targeted 표로 보완한다. 기존 세 프로그램 재사용·과거 보호 사실 보존·총45초/16cohort/누적 행 상한·관련1,418통과/신규19다. 실제 원인 분류1건은 새 사용자 task였지만, 실제 원래 owner는59.588초 mm/VMA coverage 거절로 전체 해결이 아니다. 별도 probe의 불일치0을 원래 수명/권위로 대체하지 않는다.
개발 전용 클러스터의 기존 승인 범위는 재질문하지 않는다. 다음 원래 owner 안의 잔여 coverage 종류를 고정 분기로 분리·양성 완전 수집/실패·경쟁·재시작과 실제 인계를 보정한다. 빈 VMA/누락/Unknown 우회·기본 probe/완료 공급 반복 gate·새 회계기는 만들지 않는다. 기존 종료/2UID 정리·원문/Unknown/DB/PVC 보존을 확인했고 실제P1→동일P2/P3/RC·첫 배포판 종료 범위는 유지한다.

## v0.829 후속 이력 — 전체 task 동결 대신 두 완전 cut·실제 mm/VMA 잔여

[변경 계약·실제 구분](host-cut-join.md) · [검증](../evidence/host-cut-join-2026-11-03.json).
모든 행을 읽고 두 task cut/양성 FD·VMA와 결합해 관련 없는 task 집합 동결을 제거했다. 권한 검사 뒤에도 전체 file/VMA를 재관측해 GPU 보유자·identity·birth 변경을 거절하며 단회 finish 실패 재시도0·기존 권한/strict 반환/회계 유지다. 관련1,399통과/신규36·실제 W1은 이전 opening membership 조건을 지났지만 첫 cut의 mm/VMA coverage에서59.308초 거절했다. 정확 원인 미확정·전체 owner/GPU/정산 완료가 아니다.
다음 원래 수명/NULL·개별·공유 mm와 iterator coverage를 대조한 양성 수집 보정·실패/경쟁/재시작을 필요한 전체 owner/native 인계와 묶는다. 빈 VMA 허용/누락 무시·임의 PID fallback·비GPU whitelist·Unknown 우회나 완료 공급/단독 CPU 반복 gate는 만들지 않는다. 실제P1→동일P2/P3/RC·첫 배포판 종료 조건을 유지한다.

## v0.829 후속 이력 — 불변 바이트의 중복 해시만 제거·현재 검사는 유지

[구현·시험·실제 구분](sealed-executable-pin.md) · [검증](../evidence/sealed-executable-pin-2026-11-03.json).
원래 pidfd 아래 완전 봉인 ELF의 읽기 전용 inode pin을 구현했다. 최초 전체 hash1회 후에도 seal/file identity와 현재 프로세스·허가 검사를 유지하고 linked ELF/독립 inspector는 매번 hash한다. 같은 PID/birth/bytes의 실제 exec 교체·fork·32경쟁/종료/정리 오류를 거절·정리한 관련592통과/신규36이다. TEST root 투영은 실제 검사 뒤 명시 연결했으며 제품 fallback/기존 회계 변경0이다.
이번 실제 작업은 GET-only 환경 확인뿐이며 전체 owner 성능 개선·GPU/정산 수용으로 보고하지 않는다. 다음 task 수명/완전 coverage·실패/경쟁/재시작을 보정해 필요한 전체 owner/native 실제 인계에 pin/진단을 함께 싣는다. 관측 누락 무시·whitelist·Unknown 해제나 완료 공급/단독 CPU 반복 gate를 만들지 않고 실제P1→동일P2/P3/RC·첫 배포판 종료 조건을 유지한다.

## v0.829 후속 이력 — 실제 task-row 결합 실패·반복 ELF 비용을 근거로 보정

[전체 의존·실제 비용·다음](complete-owner-handoff.md) · [검증](../evidence/complete-owner-handoff-2026-11-03.json).
940 전체 Python 의존(변경10/불변930)을 실제 원래 owner에서 검사해 첫 file/VMA 쌍의 task-row/coverage 신원·birth 조건 거절을 확인했다. 78.342초 중 ELF hash5,276회/누적62.144초·owner current58회/71.536초이며 inclusive 값은 합산하지 않는다. 완전940 offline 공급과 정상 종료/2UID 정리·135관련 시험·기존 제품/Unknown 보존을 수용했다. GPU/반환/정산·새 전체 배포는 아니다.
다음은 단독 관측/공급 반복이 아니라 task 수명 결합과 완전 봉인 ELF의 원래 pin 후보 보정이다. immutable bytes의 비용과 현재 역할·권한 검사를 분리하되 mutable ELF/current를 cache하거나 없애지 않는다. 새 task/재사용·종료·공유 table의 양성 coverage와 실패/경쟁/재시작·FD 정리를 검증한 변경본만 원래 native/독립 반환으로 인계한다. 아직 구현된 개선으로 보고하지 않는다. 기존 회계/Unknown·첫 배포판 종료 범위를 유지한다.

## v0.829 후속 이력 — 전역 참조 관측·비GPU cgroup 동결 제거·owner 인계 잔여

[변경 계약·실제 수준](global-host-census.md) · [검증](../evidence/global-host-census-2026-11-03.json).
PID 열거/재개방을 전역 보유 참조 관측으로 바꾸고, 실제 GPU 보유자와 무관한 일반 task의 cgroup 동결 조건만 제거했다. 모든 task의 양성 coverage·birth/공유 사실·보호 두 cut·최종 보호 holder 신원/기존 권한·strict 반환·중앙 회계를 유지했다. 관련1,327통과/신규68·실제 두 노드 전체 metadata 수용이다. 실제 W1 원래 owner는 거절·진단 closure 누락으로 정확 원인 미확정이며 GPU/반환/정산으로 승격하지 않는다. 원래 종료/2UID 정리·제품/Unknown180/GPU2/원문92 보존이다.
다음은 관측 단독 gate 재검증이 아니라 완전940/add2 의존·진단 closure를 갖춘 원래 owner/current/native 실제 인계와 필요한 공급/적용이다. 같은 수명의 실패 분기·관측/권한 검사 비용·경쟁/재시작을 확인한 뒤 근거 있는 조건 보정만 한다. 미수집 원인을 추측해 membership/권한 검사를 삭제하거나 새 권위/회계기를 만들지 않는다. 이어 독립 반환/실제P1/비영 정산/다중노드→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 관측 핸들과 실행 권한 분리·일반 host reader 연결 완료

[구현·실제 범위·다음](host-task-census.md) · [검증](../evidence/host-task-census-2026-11-03.json).
일반 host metadata-only pidfd를 커널 reader에 연결하고 PID별 한 번 수집한다. 살아 있어야 하는 권한 핸들과 달리 직접 고정한 원래 zombie도 완전 관측할 수 있지만 HUP/reap/전환/누락은 거절·빈 table 자동 추정0·기존 GPU 허용/strict 반환/중앙 회계 유지다. BTF 캐시는 전체 bytes의 불변 decode뿐이며 관측/권한 cache가 아니다. 관련1,259통과/신규32·실제 CPU zombie2/Spark 전체 metadata 수용/W1 취득 거절·audit51·기존 제품/Unknown180/GPU2/원문92 보존이다.
다음은 전체 host 관측 세션의 원래 task 수명/coverage와 enumerate→pidfd 경쟁 보정이다. 일반 reader·CPU/zombie·부분 수용을 다시 독립 gate로 반복하거나 현 한계 그대로 설치/source 회전/중앙 rollout하지 않는다. 실제 실패/경쟁/재시작·원래 owner/native 인계와 필요한 전체 공급/적용→실제P1/독립 반환/기존 비영 정산/다중노드→동일P2/P3/RC를 묶는다. 누락 무시/반복 통과·허용 목록/Unknown 우회·새 회계기/선택 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 실패 경로까지 관측 reader 연결 범위 보정

[실제 원인·후속](task-file-infrastructure.md) · [검증](../evidence/task-file-infrastructure-2026-11-02.json).
새 reader의 실제 인프라6/RKE2 1 관측은 모두 수용됐지만 현재 제품 연결은 인프라3개 한정이라 이전 실패 RKE2는 기존 reader를 쓴다. 전체 membership도 W1에서 별도 경쟁 거절이다. 따라서 한정 연결을 그대로 설치/source 회전/중앙 정렬한 뒤 같은 실패를 재현하는 gate를 만들지 않는다.
다음 일반 host 원래 metadata-only 핸들과 GPU 허용 목록을 분리해 연결·전체 membership 경쟁 보정/완전 coverage·실패/경쟁/재시작·원래 owner/native 실제 수용과 필요한 전체 공급/적용을 묶는다. RKE2/root whitelist·누락 무시/반복 통과·Unknown 우회/새 회계기0·실제P1/비영 정산/다중노드→동일P2/P3/RC다. 이번 제품/TEST 변경0·pytest0/직전1,159 미가산·실제7관측/audit21·원문92/Unknown180/GPU2 보존·첫 배포판 미완료다.

## v0.829 후속 이력 — task/table 관측 연결·한 census의 중복 검사 축소

[구현·실제 경계·다음](task-file-census.md) · [검증](../evidence/task-file-census-2026-11-02.json).
원래 보유 인프라만 task birth/file cut·공유/비공유/양성 빈 테이블 관측으로 연결했다. 한 census의 동일 PID/cgroup/device 허용 검사를 중복 제거하되 최종 current·TID/cgroup/전체 host/VMA·strict 반환은 유지한다. 별도 whitelist/회계기/새 승인 gate0·관련1,159통과/새61·Ruff11/mypy6/audit29·실제 자기 CPU4수집/빈·private/shared/churn 중첩2회다. 전체 host/인프라 admission·GPU/반환/정산0·새 실제 배포0·현재 전수0·Unknown180/GPU2/원문92 보존이다.
다음은 연결된 전체의 원래 인프라/host census·native 인계 실제 수용이다. 전체 task 변동 거절은 아직 남아 있어 해결됐다고 보고하지 않는다. 필요한 고정 전체 공급/실제 적용은 이 인계와 한 묶음으로 수행하며 기본 CPU/구성요소만 별도 설치·완료 FIRST/source CAS 반복 gate는 만들지 않는다. 이후 독립 반환/실제P1/기존 비영 정산/다중노드→동일P2/P3/RC·Unknown 우회/선택 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 커널 file 참조 관측의 두 노드 실제 수용

[구현·실제 경계·다음](task-file-observation.md) · [검증](../evidence/task-file-observation-2026-11-02.json).
이름 열거/stat 소실을 건너뛰지 않고 커널 보유 file 참조를 읽는 제품2모듈을 구현했다. 서로 다른 W1/Spark 공개 BTF·원래 pidfd의 자기 CPU 수집4회/FD 복구/자식 exit0을 실제 수용·관련323수집/실행/통과·새91·Ruff4/mypy2·audit35·현재 전수0다. 전체 host/private table coverage·admission/물리 권위·GPU/정산0·Unknown180/GPU2/원문92 보존이다.
다음은 원래 task 및 공유/비공유/빈 table coverage를 결합해 admission에 연결하는 것이다. 새 구성요소만 별도 공급/설치/FIRST/source 회전/중앙 rollout하거나 이번 기본 CPU 시험을 반복 gate로 만들지 않는다. 누락 무시·빈 EOF 양성·RKE2 중지/whitelist·retry-until-green·Unknown 우회0이다. 이후 원래 native/독립 반환→실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 권한 추가가 아닌 실제 관측 경쟁 조건 보정

[실제 원인·제품 진단·다음](admission-census-failure.md) · [검증](../evidence/admission-census-failure-2026-11-02.json).
현재2611/source6 실제 원래 검사2회는 W1 stat 경로 소실·Spark 전후 task 집합 불일치로 거절했다. 같은 개발 승인 안에서 정상 서비스 원복/원래4UID 정리·독립 대조를 완료했다. 제품2모듈에 bounded 실패 종류를 연결·관련1,007수집/실행/통과·새 제품23·Ruff4/mypy2·audit121·현재 전수0·새 진단 미배포다. Unknown180/GPU2/원문92 보존·물리 권위/정산0이다.
다음은 경쟁 자체를 다루는 관측 보정이며, 이번 진단만 공급/설치·source 회전/중앙 rollout한 뒤 동일 거절을 재현하는 반복 gate를 만들지 않는다. 커널 보유 참조 기반 후보의 실제 host 영향·coverage·실패/경쟁/재시작을 기존 승인과 대조해 검증한다. PID/FD 소실 무시·retry-until-green·RKE2 중지/whitelist·Unknown 우회는 하지 않는다. 이후 원래 native/독립 반환→실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — FD 보정본 실제 배포·source6/중앙 일치 완료

[실제 수용·잔여](admission-fd-deployment.md) · [검증](../evidence/admission-fd-deployment-2026-11-02.json).
직전 admission 보정933/2611을 같은 개발 W1/Spark에 실제 설치·독립 전체 대조/FIRST·원래 source4 ID CAS5→6/replay/16CLI·중앙 동일 payload/TLS import/CPU exit0/5대상 CAS/Ready3/user-worker0/replay 추가replace0까지 연결했다. 임시17UID 정리·기존 manifest93/source575/새82/원문92/Unknown180/GPU2/DB/PVC 보존·관련895수집/실행/통과·새0/audit519·현재 전수0·제품 추가 변경0이다. 이 완료 단계들을 다시 다음 gate로 반복하지 않는다.
다음은 현재2611/source6의 실제 원래 owner/lease 검사·FD 내부 실패 분리와 원래 native/독립 allocation/반환 인계·실제 실패/경쟁/재시작→적격 GPU/LWS/관측/기존 비영 정산/다중노드→같은 설치P2/P3/RC다. 현재 등록/빈 ACK/CPU smoke를 물리 권위로 승격하지 않고, 불완전 관측 거절·반환 strict 경로·현재 권한/CAS/불변 이력/중앙 회계는 유지한다. 새 gate/회계기·Unknown 우회·추가 GPU 필수·선택 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 불필요한 비보호 FD 동일성만 admission에서 분리

[구현·실제 수준·다음](admission-fd-observation.md) · [검증](../evidence/admission-fd-observation-2026-11-02.json).
같은 전용 개발 클러스터/기존 승인으로 Spark gdm/Ollama 정상 중지·원복과 원래 두 수명 종료·4UID 정리를 수행했다. 실제 설치0e14/source5는 두 노드 RKE2 containerd FD reader에서 거절2·정확한 내부 분기 미확정이다. 코드 검토에서 GPU와 무관한 완전 관측 FD까지 동일해야 하는 조건을 admission 전용으로 좁혔다. 모든 FD 해석·보호 identity·현재 권한/원래 owner/task/VMA·반환 strict 경로는 유지했다. 중첩 비용 계측을 근거로 current/ELF 검사를 삭제하거나 캐시하지 않았다.
관련17파일1,082수집/실행/통과·새39·Ruff3/mypy2·audit120·현재 전수0·보정본 실제 미배포다. 새 gate/권위/회계기·RKE2/Xorg whitelist·Unknown 강제 해제/별칭 우회0·원문/Unknown180/GPU2 보존이다. 다음 변경 소스 offline/실제 FD 분기 수용→원래 native/독립 반환·실제P1/기존 비영 정산/다중노드→동일P2/P3/RC다. 완료 quiesce/계측을 다시 티켓으로 반복하지 않으며 첫 배포판은 미완료다.

## v0.829 후속 이력 — 설치 반복 없이 실제 사전 검사·구체적인 점유 원인 확인

[실제·잔여](native-owner-preflight.md) · [검증](../evidence/native-owner-preflight-2026-11-02.json).
현재 원래 owner의 장착 전 검사2회는 W1 /proc 변동·Spark Xorg 장치 FD로 거절했다. 같은 원래 journal/slot/claim0·종료/Owned 정리를 실제 확인했고, 잘못된 private 시간 타입1은 기존 정리 경로로 복구했다. 새 설치/source CAS/중앙 rollout·물리 권위·회계 변경0·관련922수집/실행/통과·신규0·audit129·현재 전수0·원문/Unknown180/GPU2 보존이다.
다음은 새로운 안전 gate나 Xorg whitelist가 아니라, 이미 승인한 Spark 정상 quiesce/원복을 현재 점유와 연결하고 W1 비간섭 census·원래 current 포함 검사 비용을 계측하는 것이다. 완료한 예전 RM 진단/설치/중앙 정렬을 반복하지 않는다. 이어 원래 native/독립 반환·실제P1/중앙 정산→동일P2/P3/RC·새 reset/driver/reboot·Unknown SQL/기한 해제/선택 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 보정본 실제 적용 완료·기존 개발 승인 안에서 계속 진행

[실제 완료·잔여](native-preflight-deployment.md) · [검증](../evidence/native-preflight-deployment-2026-11-02.json).
새933/0e14 두 노드 설치/FIRST·기존 source4 CAS4→5·중앙 동일 payload/CPU exit0/Ready3·user-worker0/replay 교체0을 실제 수용했다. 관련18파일895수집/실행/통과·신규0·audit477·임시17UID 정리·원문/DB/PVC/Unknown180/GPU2 유지·현재 전수0다. 완료 설치/준비/중앙 정렬은 다시 다음 gate로 만들지 않는다.
사용자가 제공한 동일 클러스터는 개발 전용이며 기존 승인 범위의 구현/시험을 재질문 없이 수행한다. 이를 과거 물리 상태를 새로 증명할 수 있다는 뜻으로 확대하지 않는다. 이전 R2의 준비 기한 초과·원래 allocation/return 근거 부재는 실제 기록과 구분한다. 다음은 현재 원래 owner/native·독립 반환/Unknown 정상 복구·실제 실패/경쟁/재시작→실제P1 GPU/기존 정산/다중노드→동일P2/P3/RC다. 추가 GPU 필수·새 회계기·선택 기능·반복 승인0·첫 배포판 미완료다.

## v0.829 후속 이력 — 이미 알 수 있는 FD/VMA 실패를 root 장착 앞으로 이동

[구현·안전 경계·다음](native-pre-effect-census.md) · [검증](../evidence/native-pre-effect-census-2026-11-02.json).
W1 RO 사전 진단은 FD 단계 불완전 관측 거절·Spark는 전체 cut 일치였다. 이를 물리 권위로 삼지 않고, 기존 strict census 본문을 AST 동일하게 공유해 실제 원래 lease/current/root 검증 아래 root slot/program 효과 전에 검사한다. 장착 후 검사를 빼거나 새로운 권한/회계/기본 양성은 만들지 않았다. 실패 시 slot을 잡지 않아 원래 metadata 종료가 가능하다. 관련922수집/실행/통과·새18·audit146·현재 전수0·새0e14 offline 양 아키텍처 공급 완료·실제 새 설치/전환0·기존 d51aa/source4/Unknown180/GPU2/원문 유지다. 다음 변경 보정본 실제 수용·원래 native/독립 물리 인계→실제P1→동일P2/P3/RC·선택 확대/반복 승인0·첫 배포판 미완료다.

## v0.829 후속 이력 — 같은 설치 준비/source4·중앙 일치 실제 수용 완료

[완료·잔여·다음](operating-early-infrastructure-alignment.md) · [검증](../evidence/operating-early-infrastructure-alignment-2026-11-02.json).
같은 d51aa 설치의 FIRST/독립 대조·원래 source4 CAS3→4/replay/FIRST16CLI·중앙 offline검사/TLS import/CPU smoke·원래 Secret1/Deployment4 CAS/Ready3·user-worker0/재실행replace0을 수용했다. 관련15파일811수집/실행/통과·새0·audit415·현재 전수0·제품 변경0이다. 초기 PG sandbox socket 오류를 재현·정상 호스트 사용자권한의 새/tmp DB333통과와 구분했다. 기존 source411/새82/원문92·Unknown180/GPU2·DB/PVC/가드/권한/이력 보존이다. 끝난 설치/FIRST/CAS/중앙 정렬을 또 다음 gate로 반복하지 않는다. 다음 현재 d51aa/source4의 원래 native/전향적 물리 인계·실제 실패/경쟁/재시작→실제P1·기존 비영 정산/다중노드→동일P2/P3/RC·추가 GPU 필수/Unknown 임의 해제·반복 승인/선택 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 같은 두 노드 보정본 실제 설치 완료

[실제·오류·다음](operating-early-infrastructure-install.md) · [검증](../evidence/operating-early-infrastructure-install-2026-11-02.json).
보정933/d51aa를 같은 두 개발 노드 새 경로에 공식 단회 설치·각45자료/933파일 독립 대조·4UID 정리했다. 이전 manifest89개/source411파일·공식GET4/source3/92파일/Unknown180/GPU2 유지다. 관련84수집/실행/통과·새0·audit80·직전577/새23 미가산·현재 전수0다. private 대조의 오래된 source 경로 가정 실패는 보존·원래 prefix/inode/해시 기준으로 검사만 보정했다. 제품/새 source CAS/중앙 전환/GPU/회계 변경0이며 다음은 같은 설치 FIRST·source build CAS·중앙 일치→native/물리 인계·실제P1→동일P2/P3/RC다. 완료 설치 반복·추가 GPU 요구·Unknown 임의 해제·반복 승인/선택 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 늦은 인프라 실패 선행·자기 정리 오류 분리

[구현·수준·다음](operating-early-infrastructure.md) · [검증](../evidence/operating-early-infrastructure-2026-11-02.json).
같은 기존 owner의 전체 인프라 검사를 lease/CNI/서비스 준비 전에 수행하고 후속 current/native 검사는 유지했다. 읽기 전용 close 실패가 다른 자기 핸들·이미 drain한 source/driver 정리를 막지 않게 했다. 새 권위/회계·Unknown 해제0다. 관련577수집/실행/통과·새23·audit156·현재 전수0·새933/d51aa 양 아키텍처 offline 공급 완료·실제 배포/GPU/정산0·현재5dc8/source3/Unknown180/GPU2/원문 보존이다. 다음은 이 보정본 실제 설치/source build CAS/중앙 일치→native/전향적 물리 인계→실제P1→동일P2/P3/RC다. 이전 버전 수용 반복·반복 승인/별칭 우회·선택 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 원래 owner/인프라 실제 연결·공식 오류 정리

[실제 수용·남은 경계](operating-infrastructure-control.md) · [검증](../evidence/operating-infrastructure-control-2026-11-02.json).
기존 API로 실제 원래 owner/인프라를 두 노드 각2수명 연결했다. Ready/current4·daemon exit0/원래 parent 정리4·runner 정상3/오류1·오류 후 기존 공식 Owned 복구1·독립 readback4/총12UID 정리다. private 실패를 제품 성공이나 물리 권위로 바꾸지 않았고, 현재 관리 owner 연결을 다시 다음 작업으로 반복하지 않는다. 관련629수집/실행/통과·새0·audit189·현재 전수0·제품/script/TEST/GPU/회계 변경0·Unknown180/GPU2/원문 보존이다. 다음 원래 native/전향적 물리 제어 인계·실제 실패/경쟁/재시작→실제P1→동일P2/P3/RC·반복 승인/별칭 우회/선택 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 현재 입력 연결·전체 CPU 준비 수명 수용

[실제 수용·권한 구분·다음](operating-current-native-packet.md) · [검증](../evidence/operating-current-native-packet-2026-11-02.json).
현재5dc8/source3를 기존 author/packet으로 연결·두 노드 전체 원래 프레임 Ready/current/close/exit0·자격 제거/4UID 정리·독립 S1 작업0/기존 route·빈 native root를 수용했다. 만료 사용자 선언을 실행 허가로 쓰지 않고 현재 운영자 CPU bootstrap 권한과 분리·공개 만료 gate 변경0이다. 관련380수집/실행/통과·새0·audit142·현재 전수0·GPU/member/정산0·Unknown180/GPU2/원문 보존이다. 다음은 원래 관리 daemon/creator와 native/인프라 제어 인계·실제 실패/경쟁/재시작→실제P1→동일P2/P3/RC다. 완료 입력/설치 반복·반복 승인·별칭 우회/선택 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 핸들 실패도 예약 전 준비로 이동

[구현·실제 수준·다음](operating-infrastructure-custody.md) · [검증](../evidence/operating-infrastructure-custody-2026-11-02.json).
후속 owner에서야 열던 원래 인프라 핸들을 기존 시작 프레임이 예약 전에 보유·재검사한다. 원래 PID1/unit·same FD/namespace/64KiB 상한·부분 정리/fork 거절을 유지하며 새로운 owner·물리 권위를 만들지 않았다. 관련375수집/실행/통과·새29·두 노드 실제 최종 클래스 구성요소 수용·audit56·현재 전수0·전체 native startup 재실행0이다. 다음 현재5dc8/source3 packet 연결→전체 native 수명/원래 제어 인계→실제P1→동일P2/P3/RC다. 완료 설치/중앙 정렬 반복·old45e/source2 packet 혼용·Unknown 우회·반복 승인/선택 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 예약 뒤 권한 실패를 앞당겨 차단·최소 GET 실제 수용

[구현·실제 수용·다음](operating-infrastructure-access.md) · [검증](../evidence/operating-infrastructure-access-2026-11-02.json).
native 사전 검사와 나중 인프라 읽기의 불일치를 고쳐 중앙 예약 전에 정확한 선언/UID·권한을 검사한다. 별도 회계/상위 kubeconfig 대신 기존 owner·DB 역할·renderer/원장으로 이름 지정 GET4만 실제 설치·replay0·자기 계정 각34SSAR/10GET을 수용했다. 광범위 읽기·exec·쓰기 거절/원래 FD 검사는 유지한다. 관련147수집/실행/통과·새29·audit80·현재 전수0·GPU/host/정산0·Unknown180/GPU2/원문 보존이다. 다음은 같은 두 노드의 원래 native/인프라 제어·FD 인계·실제 실패/경쟁/재시작→실제P1→동일P2/P3/RC다. 완료 사전 검사/설치/중앙 정렬 반복·추가 GPU 필수/반복 승인·선택 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 중지 유지 갱신 실제 수용·중앙 정렬 완료

[실제 수용·다음](operating-central-diagnostics-acceptance.md) · [검증](../evidence/operating-central-diagnostics-acceptance-2026-11-02.json).
보정933/5dc8 중앙 offline 빌드/공식검사/기존 TLS import·CPU smoke/5UID 정리와 실제4 Deployment/Secret 기존 CAS·Ready3/중지0·정확 replay replace0을 수용했다. 새 회계/권한·Unknown180/GPU2/원문 변경0·audit168·관련356 동일 코드/이번 재실행0·현재 전수0이다. 완료 중앙 정렬을 다시 gate로 삼지 않고 원래 native/인프라 인계→실제P1 GPU/관측/기존 비영 정산→동일P2/P3/RC로 진행한다. 같은 개발 두 노드·반복 승인/선택 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 갱신과 재가동 분리·중지 소비자 보존

[구현·다음](operating-paused-runtime-rollout.md) · [검증](../evidence/operating-paused-runtime-rollout-2026-11-02.json).
이미지 갱신 때문에 중지 worker 재가동이 필수가 되던 독립 제약을 명시 preserve-paused 옵션으로 제거했다. 현재 정수0·UID/RV CAS·Secret/DB 역할·권한/대상 검사는 유지하며 실제 Ready와 중지 설정 영수증을 구분한다. 관련5파일356수집/실행/통과·신규32·실제 rollout0·현재 전수0다. 다음 offline 중앙933/5dc8 정렬과 원래 native/인프라 인계→실제P1→동일P2/P3/RC·Unknown180/GPU2/원문 보존·같은 개발 두 노드 사용·반복 승인/선택 기능 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 보정본 실제 다음 실행 수용·완료 gate 반복 금지

[실제 수용·남은 조건](operating-native-diagnostics-acceptance.md) · [검증](../evidence/operating-native-diagnostics-acceptance-2026-11-02.json).
같은 두 노드에 보정933/5dc8를 설치하고 원래 source4의 CAS2→3·같은 설치의 새 creator 수명 두 번씩을 실제 수용했다. 첫 로그를 지우거나 과거 Ready/owner를 채택하지 않았다. 각 daemon/CLI exit0·원래 parent done·로그/자격 제거 독립 확인과20UID 정리·1,055수집/실행/통과·새0·audit351이다. 제품/script/TEST 변경0·현재 전수0·GPU/물리 권위/회계0·Unknown180/GPU2/원문 유지다.
완료 설치/FIRST/source CAS/metadata 단회 시험을 다시 개발 gate로 삼지 않는다. 다음은 실제 원래 native/인프라 prospective 인계·실패/경쟁/재시작·중앙 payload 일치→실제P1→동일P2/P3/RC다. 이미 종료한 owner를 재구성하거나 source 등록/정상 CPU 종료로 GPU 반환을 대체하지 않는다. 추가 GPU·반복 승인·새 회계/선택 기능 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 진단 보존과 다음 실행 분리·공용 로그 결함 보정

[구현·시험·공급·다음](operating-native-daemon-diagnostics.md) · [검증](../evidence/operating-native-daemon-diagnostics-2026-11-02.json).
진단 로그를 삭제하거나 새 prefix만으로 피하지 않고 이미 S1에 기록되는 원래 creator 신원으로 실행별 이름을 결정했다. 정상 새 caller는 자기 로그를 만들되 같은 creator 재시도/활성 저장소 우회는 거절·기존 권한/FD/원장·회계 변경0이다. 관련11전체파일669수집/실행/통과·새16·audit77·새933/5dc8 양 아키텍처 V6 공급/공개9자료 backup 보존 완료·실제 새 설치0·현재 전수0다.
다음은 준비된 보정 capsule의 같은 노드 설치/원래 source build CAS·실제 다음 수명/native prospective 인계→실제P1/중앙 image 일치→동일P2/P3/RC다. 불필요한 로그 gate는 제거했지만 로그·로컬 재기동 양성을 GPU 반환/Unknown 해제 근거로 쓰거나 새 회계·선택 기능을 추가하지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 공식 관리 수명 수용·다음 실행 제약 명시

[실제 수용·실패·다음](operating-native-control-acceptance.md) · [검증](../evidence/operating-native-control-acceptance-2026-11-02.json).
개발 전용 같은 두 노드·이미 승인된 native14 범위에서 기존 공식 CLI를 실제 실행했다. parent/creator·자기 containerd Ready/current/정상 종료와 자격 제거 후 원래 S1/InvocationID의 StopUnit/JobRemoved(done)2·독립 readback·임시 성공4/실패2UID 정리를 수용했다. 새 제품 기능/권한/회계0·관련7전체파일500수집/실행/통과·새0·audit108·현재 전수0다. 초기 wrapper 실패는 별도 기록·기존 Unknown180/GPU2와 원문/설치 이력을 보존한다.
다음은 완료 bootstrap 시험을 반복하지 않고 정상 종료 이력에 연결된 다음 daemon 진단 경로와 native/인프라 prospective 인계→실제P1/중앙 image 일치→동일P2/P3/RC다. 고정 O_EXCL 로그가 다음 실행을 막는 제약을 숨기거나 로그 삭제/새 prefix·회계 우회로 해결하지 않는다. 추가 클러스터·반복 승인·선택 기능을 종료 조건에 추가하지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 준비와 admission 분리·중복 검사 제거·종료 지연 보정

[구현·실제 수용·다음](operating-native-bootstrap-acceptance.md) · [검증](../evidence/operating-native-bootstrap-acceptance-2026-11-02.json).
개발 전용 동일 두 노드의 이미 승인된 native14 범위로 원래 bootstrap/이미지 child/FD Ready2→current/close/exit0/자격 제거·4UID 정리를 수용했다. 중지 gateway에 의존하는 과거 Draft 시험 조합을 재사용하지 않고 원래 불변 사용자 명세를 준비 선언으로만 사용했다. Unknown/admission/현재 권한 검사를 우회하지 않았다. 실제 child가 수행하는 전체 이미지 검증은 유지하고 앞단의 중복 전체 캐시 스캔만 제거했다.
예약 전 close 응답 지연에서 같은 원래 응답 관찰과 후속 노드 종료가 막히던 결함을 기존 port/버퍼/불변 intent로 보정했다. 새로운 owner/권한/회계기·close 재전송·예약 이후 복구 계약 변경0이다. 관련8파일370수집/실행/통과·새9·audit174·별도 실제 S1 operations0/route 보존/source4/247·82·92파일·Unknown180/GPU2 유지·현재 전수0다. 다음은 native prospective 인계·실제 GPU/관측/기존 비영 정산/중앙 image 일치→동일P2/P3/RC이며 완료 준비·설치·source CAS를 반복 gate로 삼거나 선택 기능을 추가하지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 정식 FIRST 준비와 같은 source ID의 build CAS 완료

[실제 수용·경계·다음](operating-native-first-source-cas.md) · [검증](../evidence/operating-native-first-source-cas-2026-11-02.json).
완료 설치를 반복하지 않고 같은 두 노드45e866c0의 FIRST layout/root/seed/CNI/도구를 정식 준비했다. source ID4를 유지한 v2 CAS1→2/정확 replay/FIRST16CLI·독립 현재4/옛 자격401×4·중앙 RO 본문 검증까지 이어갔다. 옛 키/epoch/Gap/source247파일·Unknown180/GPU2/원래92파일·제품 API/DB/PVC/gateway0/가드2 유지다. 정상 source 등록/감사쓰기 외 회계·GPU/BPF/CNI/daemon0·임시8UID/RV 정리·관련455수집/실행/통과·새0·audit157·제품/script/TEST 변경0다.
새 등록/빈 ACK·키를 live custody/물리 반환으로 승격하지 않는다. 다음은 같은 준비본/revision2의 원래 bootstrap/live FD와 prospective native 인계→실제P1→동일P2/P3/RC다. 중앙 image 일치도 잔여·추가 GPU/새 회계/강제 환불/선택 기능 확대0·현재 전수0·첫 배포판 미완료다.

## v0.829 후속 이력 — 같은 두 노드 보정본 정식 설치·기존 이력 보존

[실제 수용·다음](operating-native-capsule-install.md) · [검증](../evidence/operating-native-capsule-install-2026-11-02.json).
추가 승인/다른 GPU를 요구하지 않고 준비된 capsule을 같은 W1/Spark 새45e866c0 prefix에 각1회 배타 설치했다. 정식 CLI27/933파일씩·별도 RO helper의45artifact/933bytes·옛 설치와 source247파일 보존·임시4UID/RV 정리/system quota0을 수용했다. 제품/공개 script/TEST 변경0·관련84수집/실행/통과·audit86다. 이는 비활성 설치이며 중앙 image·실행 설정/source binding·BPF/GPU·회계 전환은 하지 않았다. Unknown180/GPU2·제품 API/DB/PVC·gateway0/가드2 유지다.
다음은 설치 반복 없이 같은 새 prefix의 공식 FIRST/native 입력·사전 source build CAS·원래 prospective 인계→실제P1→동일P2/P3/RC다. 새 회계·강제 환불·추가 GPU/선택 기능으로 범위를 넓히지 않는다. 현재 전체 수집/전수0·첫 배포판 미완료다.

## v0.829 후속 이력 — 버전 추정 대신 실제 native 태그 결함 보정·공급 완료

[실제 재현·구현·다음](operating-native-program-tags.md) · [검증](../evidence/operating-native-program-tags-2026-11-02.json).
같은 개발 전용 W1/Spark로 계속 진행했다. 실제 비장착 FD 검사에서 SHA-1/SHA-256 차이를 확인해 정상 Spark 프로그램까지 거절하던6비교를 공통 함수로 보정했다. 허용 compiler3종/원래 ID·owner·시각·FD/link/불변 이력/현재 권한을 유지하고 새 회계·driver/reset·다른 GPU를 요구하지 않는다. 초기 namespace 거절2건은 미확정 실패로 보존·최종 새 검사6FD 일치는 비장착 호환성 수용뿐이다.
관련516수집/실행/통과·신규37·audit93·새933/45e866c0의 offline wheel/양 아키텍처 capsule 각45자료와 공개9자료 backup 보존 완료다. 실제 새 node 설치/중앙 image 배포/GPU 실행/정산0·원래 Unknown180/GPU2/92파일·기존 설치·gateway0/가드2·SQL/lock/보존 자료 유지다. 다음은 같은 두 노드의 새 정식 capsule 설치/현재 readback·native prospective 인계→실제P1→동일P2/P3/RC이며 종료 조건을 늘리지 않는다. 현재 프로젝트 전수0·첫 배포판 미완료다.

## v0.829 후속 이력 — 같은 개발 승인으로 기존 실행 권한 철회·중복 삭제 보정

[계약·실제 수용·다음](operating-maintenance-revocation.md) · [검증](../evidence/operating-maintenance-revocation-2026-11-02.json).
추가 승인/다른 GPU를 개발 재개 조건으로 두지 않았다. 기존 catalog의 같은 원장/원래 UID로 실제 DELETE10·재실행0·자기 계정 정상 인증/거절6·Pod list403을 수용했다. 유실 DELETE의 재전송 결함만 보정하고 기존 현재 권한·UID/RV·binding 우선·불변 이력·중앙 회계를 유지한다. 원래 설치23파일·92파일·Unknown180/GPU2·제품 API/DB/PVC·가드2 보존·GPU/host/업무DB 변경0·관련5파일114통과/새12·audit76/직전116참조다.
다음은 같은 노드 native/인프라 원래 소유권과 prospective physical gate 인계/실패·경쟁·재시작→실제P1→동일P2/P3/RC다. 권한 철회를 GPU 물리 반환/차단으로 승격하거나 별도 회계·강제 환불·선택 기능을 추가하지 않는다. 전체 종료 조건과 첫 배포판 미완료는 유지한다.

## v0.829 후속 이력 — 생성과 CPU 중지 조건을 실제 결함에 한해 분리

[실제 원인·수정·다음](operating-gateway-maintenance.md) · [검증](../evidence/operating-gateway-maintenance-2026-11-02.json).
실제 CPU 유지보수 준비가 활성/Unknown 그룹의 생성 전용 조건과 정상 post-launch 정책의 초기 spec 비교에서 거절됐다. 이 중지 전용 경로만 분리했다. 현재 owner/승인/UID·기존 CREATE/activation·가드·CAS/불변 이력·TLS/자기 역할 DB 검증은 유지하고 정책 변경·생성/재개·회계 권한은 추가하지 않는다. 원래 생성/재개 경로는 그대로 거절한다.
실제 CAS2/CPU replica0·CPU census2/대상0·두 DB 역할 연결0·새 CLI replay추가0·관련11파일440통과/새27·audit116이다. 현재 gateway만 유지보수 중지·원래 API/DB/PVC/원문/가드/Unknown180/GPU2 유지·물리 fence/정산 false다. 다음은 같은 노드의 scoped 권한 철회·실제 native 인계→실제P1→동일P2/P3/RC다. 추가 GPU/새 회계기·무조건 복구·선택 기능 확대0이며 종료 조건은 유지한다.

## v0.829 후속 이력 — 개발 전용 동일 노드 유지보수로 진행 재개

[구현·영향·원복·다음](operating-same-node-maintenance.md) · [검증](../evidence/operating-same-node-maintenance-2026-11-02.json).
기존 v0.619 계획의 기본안대로 같은 workstation1/Spark를 재사용한다. 다른 GPU/H200/클러스터를 필수 조건처럼 둔 판단은 정정한다. 개발 전용 승인 아래 원래 Unknown/DB/PVC/원문을 보존하면서 실제 유지보수 경계를 만든다. 새 DB/namespace/physical 별칭만 바꾸거나 옛 예약을 환불하는 경로가 아니다.
기존 Installer/현재 SSR·SSAR/FD·불변 원장으로 admission 가드2개·타입 검사 선행 binding·정확 UID/RV 원복/no resend를 구현했다. 실제 CPU dry-run 허용/GPU·init·scoped3 거절·추가CREATE0·첫 경고 세대 철회·관련4파일151통과/새44·audit66이다. 물리 fence/정산은 아직 false이며 이 가드를 선택 기능으로 확대하지 않는다. 다음은 동일 노드 실제 physical/native 제어 인계→정상 분리 수용 세대 실제P1→동일P2/P3/RC다. 첫 배포판 종료 조건은 유지한다.

## v0.829 후속 이력 — 중복 복구 API가 아닌 실제 원문/공유 물리 예약 차단

[계약·실제 결과·필요 조건](operating-r2-recovery-closure.md) · [검증](../evidence/operating-r2-recovery-closure-2026-11-01.json).
직전의 새 정식 복구 구현 필요 여부를 기존 코드/양성·실패 시험과 대조했다. 기존 LWS metering→독립 review→공통 accounting 경로가 이미 있고, 원래 이력이 없는 경우를 무조건 해제하는 API는 추가하지 않았다. 관련6전체파일110수집/실행/통과·신규0/audit20·제품/시험 소스 변경0다.
실제 같은 attempt의 증거6종0·원래 source4 session/retained/ACK0·공유 physical GPU quota2/2다. 다른 팀 선택만으로 해결되지 않으며 그 질문은 철회했다. 실제 기존 보류180/GPU2·원문/역사/보존 경계를 유지한다. 현재P1 실제 차단을 조건 생략·새 DB/tenant/physical ID/동일 GPU 별칭·quota 증액으로 우회하지 않는다. 다음은 원래 적격 자료 또는 실제 독립 수용 자원/정상 admission 대상 확인→실제P1→동일P2/P3/RC이며 종료 조건을 축소하지 않는다.

## v0.829 후속 이력 — 검사 생략 없이 실제 왕복 비용 축소

[변경·실제 비교·남은 조건](operating-r2-publisher-transport.md) · [검증](../evidence/operating-r2-publisher-transport-2026-11-01.json).
기존 SSAR를 같은 transport의 고정 API 주소로 호출한다. 매번 권한/신원/current 검사는 유지하고 generic create의 부가 조회만 제거했다. 실제 A/B 각6회 current 중앙값1,665.67→482.27ms·새 캐시/재시도/권한/회계기0·관련9전체파일357통과/새8·audit26다. 전체 준비 기한/GPU 수용은 아직 아니다.
기존 batch 복구는 LWS를 거절하며 조사 의견은 예약을 해제하지 않는다. 새/tmp PG의 경쟁/worker 재시작 보호4개를 재검증·실제 GET4/4/보류180·GPU2 유지·영속 객체 변경0이다. 다음은 동일 Unknown의 원래 근거 부재를 다룰 정식 복구 계약·구현/검증→실제P1→동일P2/P3/RC다. 사후 pin/새 프로젝트·예약 우회나 종료 조건 축소0이다.

## v0.829 후속 이력 — 기존 단계의 제한된 연속 호출·권위/회계 조건 유지

[구현·사용·남은 조건](operating-r2-bounded-progress.md) · [검증](../evidence/operating-r2-bounded-progress-2026-11-01.json).
기존 driver/sequence/observer journal을 재사용해 member→관측기 두 노드→기존 fresh launch를 명시 횟수 안에서 연속 진행한다. 별도 명령 왕복을 줄이는 연결이며 Ready/권한/current/deadline 생략·새 worker/회계기·재시작/자동 환불0이다. 관련7전체파일290통과/새33·Ruff2/mypy1·audit23·현재 전수0·실제 기한 내 성능 수용은 아직0이다.
실제 같은 Unknown에는 운영 pin/return·allocation/release fact가 각각0이었다. 기존 회수 근거가 없음을 확인한 것이며 이를 새 source/pin으로 소급하거나 API 부재로 대신하지 않는다. 실제 GET4/4/보류180·GPU2 유지·이번 cluster 쓰기0이다. 다음은 기존 복구 계약의 안전 경로·계측과 새 연속 호출의 실제P1 수용→동일P2/P3/RC다. 첫 배포판 종료 조건을 축소하지 않는다.

## v0.829 후속 이력 — 실제 실행 준비의 기한 실패·Unknown 보존과 구체적 진단

[실제 결과·수정·다음](operating-r2-deadline-recovery.md) · [검증](../evidence/operating-r2-deadline-recovery-2026-11-01.json).
기존 경로로 실제 bootstrap 준비2·LWS1/배치2·NRI source2를 연결했으나 90초 시험 창 안에서 관측기 준비가 끝나지 않았다. 더 높은 kubeconfig 문제가 아니며 기한·회계 조건을 완화하지 않았다. 구체적 deadline 예외와 부분5/4객체의 정확 UID 정리/상대 보존 TEST5만 추가·관련9파일368통과/Ruff2/mypy1·audit152다. 초기 TEST/중단/래퍼 오류는 숨기거나 최종에 더하지 않는다.
자기 임시13UID 정리·source2 철회/이력 보존·원래 exit0/Memory 자격 정리·기존 worker의 ApiAbsent를 확인했다. R2 Unknown 예약/보류180·GPU2는 유지하며 중앙 중지 요청은 안전 검토 거절 뒤 미전송이다. 실제 보정 재실행·GPU/원문/정산 성공 주장은0이다. 다음은 동일 attempt의 적격 회수와 계측에 근거한 준비/실행 경로 개선부터다. 새 프로젝트/예약·무근거 기한 연장·선택 기능 추가로 우회하지 않는다. 이후 기존 P1→동일P2/P3/RC 종료 조건을 유지한다.

## v0.829 후속 이력 — 현재 실행 계정의 누락 GET만 기존 member4로 연결

[실제 결과·경계·다음](operating-r2-native-access.md) · [검증](../evidence/operating-r2-native-access-2026-11-01.json).
실제 원래 packet2는 현재 executor 권한 검사에서 exit1/ready0이었다. 정확22요청 대조로 부족한 GET2를 분리했고 기존 member-only4 renderer·owner/scope-current catalog를 재사용해 POST4/정확 replay0·같은UID·후속 SAR22의 허용8/거절14를 확인했다. 관리자 kubeconfig 확대·native/회계 gate 완화·새 권위/제품 코드0이다. 원래 임시4UID/메모리 자격 정리·기존 source/DB/PVC/Unknown 유지·관련12파일501통과/새0·audit182/직전175참조·현재 전수0다.
실패한 packet을 재전송하거나 권한 추가만으로 native 준비 성공을 선언하지 않는다. 최초 replay 도구 거절은 공개 verify와 완료 GET-only 분기 증명 뒤 같은 명령을 재검토받아 해결했다. 조건/도구 우회0·나머지 초기 래퍼 오류도 보존했다.
다음은 현재 권한과 새 명시적 원래 수명·자기 namespace webhook 라벨1/route 슬롯2/기존 client의 정확 inventory→실제 이미지/GPU/LWS/NRI/raw·독립 심사·기존 비영 정산/claim·다중노드→동일P2/P3/RC다. 완료 설치/member4/source4 반복·선택 기능 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 정책 재사용·현재 R2 전체 실행 입력 수용

[실제 결과·실패 구분·다음](operating-r2-template-acceptance.md) · [검증](../evidence/operating-r2-template-acceptance-2026-11-01.json).
기존 API/CLI placement CAS·현재 의존성·원래 template/compiler/packet·closed mount v3를 재사용했다. 현재 R2에 비어 있던 placement1/정확 replay·현재 boot/source4/인프라6·같은 cache/compute/LWS/TLS의 전체 입력2·설치 UID0 검사를 수용했다. 빈 bpffs2·독립 영수증2·임시4UID 정리·GPU/native/정산0다. 새 권위/회계기·제품/TEST 코드 추가0·관련15파일584통과/신규0·audit175/직전64참조·제품/보존 경계 유지·현재 전수0다.
과거 restartCount0을 요구한 private 준비 조건은 현재 원래 컨테이너 ID/image/상태/횟수의 전후 동일 검사로 바로잡았다. 과거 이력을 지우거나 실행 중 재시작 허용으로 바꾸지 않았다. sandbox ELF 소유권 거절은 원래 개발 호스트에서 동일 시험/조건으로 해소·stdin/CLI/최종 assertion 오류는 보존·미가산이다.
다음은 현재 observer capacity/목적지·원래 installer/Go child/live FD의 이미지 준비→실제 GPU/LWS/NRI/raw/headACK/current/재전송·재시작·독립 심사·기존 비영 정산/claim·다중노드→동일P2/P3/RC다. 완료 입력/source/설치 반복·선택 기능 확대0·첫 배포판 종료 조건은 유지한다.

## v0.829 후속 이력 — 기존 material/FIRST로 현재 R2 source4 연결

[실제 결과·보존·다음](operating-r2-source-connection.md) · [검증](../evidence/operating-r2-source-connection-2026-11-01.json).
새 회계/권위·공개 도구를 추가하지 않았다. 읽기 전용 진단으로 R2 source0/설치933/옛 source SHA를 확인하고 기존 material/FIRST의 revision0 CAS·정확 등록 replay로 현재 R2/node/boot/설치 manifest의 새 source4를 같은 프로젝트에 연결했다. 실제16CLI·독립 TLS 현재4/session·retained·ACK0·임시4UID 정리·옛 source/키/원문 보존이다. 관련6파일409통과/새0·같은4,731SHA/임시PG0·audit64/직전113참조·제품/보존 경계 유지·현재 전수0이다.
source-only 작업은 hostPID 없음/CHROOT1cap·API 전용 통신으로 기존 승인보다 축소했다. 진단 속성/sandbox/false 생략 wrapper 오류는 보존·같은 원래 UID에서 자격 전달 전 재개·추가CREATE0이다. source 등록을 GPU·원문/head·정산 성공으로 바꾸지 않는다.
다음은 새 source4/R2/현재 boot를 완전 template·원래 child/FD에 연결한 실제 GPU/LWS/NRI/raw/ACK/current·독립 심사·기존 비영 정산/claim·다중노드→동일P2/P3/RC다. 완료 설치/중앙 인계/source 등록 반복·선택 기능 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 CPU/내구 CAS 재사용·중앙 소비자 인계 수용

[구현·실제 결과·미완료](operating-user-worker-handoff.md) · [검증](../evidence/operating-user-worker-handoff-2026-11-01.json).
새 상태 권위/회계기 없이 기존 CPU capture/pidfd·전체 census·원래 CREATE/정상 rollout·현재 scope/catalog·내구 CAS를 재사용했다. 공개 prepare/pause/verify로 중앙 user-worker 한 개만 실제 CAS1/replica0·CPU2 종료/옛 Pod 자기 역할 DB1→0을 수용하고 공유 역할의 정상 gateway 연결1은 보존했다. 정확 replay 추가CAS0/새watcher0·기존 gateway UID/키/DB/PVC/RBAC 유지·GPU/정산 권위 false다.
관련8전체파일506통과/새60·같은4,729SHA/임시PG0·audit113/직전293참조·제품/보존 경계 유지·현재 전수0이다. 초기 fixture 오류14씩 두 번·운영 wrapper/인터프리터 오류·마지막 출력 경로 오류를 보존하고 개별 검사 성공을 전체 wrapper 성공으로 바꾸지 않았다.
다음은 단일 gateway에서 실제 source/NRI/GPU/LWS/독립 심사·기존 비영 정산/다중노드→동일P2/P3 활성 세대 반복 복구/고정RC전수다. 완료 중앙 인계·권한 설치 반복/obsolete replica1 자동 복구·선택 기능 확대0·첫 배포판 종료 조건은 유지한다.

## v0.829 후속 이력 — 기존 current/원장 재사용으로 첫 실제 복구 수용

[구현·실제 결과·미완료](operating-live-gateway-recovery.md) · [검증](../evidence/operating-live-gateway-recovery-2026-11-01.json).
기존 코어 CAS/Installer·원래 CREATE·분리 DB read-only/current owner·catalog current/UID를 재사용한 live CLI를 구현했다. 소비자 hash를 완화하지 않고 최종 CAS spec을 정상 catalog로 pin·실제 CPU/DB 종료0·CAS5·scoped10·새 UID 설정2/replay0·옛8철회/2부재·실제 child/TLS/CLI/제한 접근을 수용했다. 독립 회계·새 host observer·GPU reset/기한 완화0이다.
관련8파일292통과/새55·audit293·원래/tmp/backup18·제품/보존 경계/직전113참조 유지·현재 전수0이다. 중간 소스 변경/오류·TLS forward 종료·미발행 후보/대기 CPU Pod 교체·Ready/child 차이·wrapper 출력 오류는 숨기지 않는다. 발행된 설정의 반복 세대 복구는 P3 잔여다.
다음은 중앙 user-worker 실제 종료/단일 소비자 handoff→실제P1 source/GPU/LWS/기존 비영 정산/다중노드→동일P2/P3/고정RC전수다. 완료 scope/engine3/권한·첫 복구를 반복하지 않고 첫 배포판 종료 조건은 유지한다.

## v0.829 후속 이력 — 원래 원장 재사용·engine3 연결과 복구 준비 수용

[구현·실제 결과·미완료](operating-scope-destinations.md) · [검증](../evidence/operating-scope-destinations-2026-11-01.json).
새 회계/권위 대신 기존 renderer/Installer·owner snapshot/현재 승인·분리 DB read-only/verify-full로 canonical3개만 연결하는 공개 CLI를 구현했다. 실제 CREATE3/replay추가0·같은 UID와 원래 두 원장+새3 원장으로 후속 scope 복구 준비를 수용·과거 namespace/설정을 덮어쓰지 않는다. 관련7파일270통과/새31·audit113·제품/보존 경계/직전164참조 유지·현재 전수0이다. 초기TEST/fixture 경로 충돌·부분110통과/오류5·중단 정리 예외를 숨기거나 최종에 가산하지 않는다.
다음은 route/catalog 새 목적지와 consumer CAS 계보·공식 live 복구·실제 gateway CPU/DB 종료·새 UID 활성화/유실/no resend/replay다. 완료 scope/engine3 생성·준비 반복0·CPU 제어 연결을 GPU 반환/정산으로 확대하지 않는다. 실제P1→동일P2/P3/고정RC전수의 첫 배포판 종료 조건은 그대로다.

## v0.829 후속 이력 — CPU 종료 양성·정상 후속 scope 실제 Ready

[변경·실제 결과·미완료](operating-scope-owner-successor.md) · [검증](../evidence/operating-scope-owner-successor-2026-11-01.json).
API 부재 대신 실제 CPU pidfd2 종료와 원래 역할 TLS DB 소비 연결1→0/명령0을 확인해 앞선 종료유예 경쟁을 막았다. 같은 프로젝트 정상 API/공식 owner 후속3a782eca/Ready3·11객체·named4/current replay0·원래 worker UID/전체 spec 복구/새 Pod Ready/restart0·자체4허용6거절이다. oldAbsent134·Draft1/정책3/예약0/가용1M/held0 유지·GPU/회계/gateway 변경0이다. 관련6파일175통과/새36·audit164·제품/보존 경계/직전94참조 유지·현재 전수0이다.
다음은 현재 새 scope의 route/catalog/engine3 CREATE·공식 live 복구/완료 CAS/후속 세대·gateway 실제 소비자 종료/새 UID 활성화/유실/replay다. 완료 scope/권한 설치를 되풀이하지 않으며 CPU 제어면에 Credit 양성이나 GPU 물리 반환 gate를 추가하지 않는다. 진단 입력2실패/URI414·비공개 bundle 조회 실수와 잘린 출력 키/DSN10후보 일치0/백엔드 미검증도 보존한다. 실제P1→동일P2/P3/RC의 종료 조건은 그대로다.

## v0.829 후속 이력 — 후속 scope 연결 코어·정상 운영 API 적용

[구현·검증·다음](operating-scope-handoff-core.md) · [검증](../evidence/operating-scope-handoff-core-2026-11-01.json).
원래 scopeAbsent134/11Absent와238이벤트를 실제 API로 확인하고 같은 tenant/project/cluster·기존 정책의 후속 Ready scope engine 설정3개만 옮기는 코어를 기존 복구에 통합했다. 추가 current guard 필수·기존 CAS/권한/종료/no resend 유지·관련8파일266통과/신규38·4,711SHA/임시PG0·audit94·제품/보존 경계 유지다. 초기25는 미가산·전체 전수0이다.
실제 CLI27중25성공/입력실패2 보존·정상grant CAS1→2(11월가용1M/held0/tenant한도/enforcement 유지)·정상정책CAS2→3(허용 범위/원래 scope TTL 유지)을 수용했다. self-null을 계정 부재로 단정하지 않는다. 새scope/gateway/GPU/비영 사용량 정산은 아직 미수용이다.
다음 P1-O3/R2는 실제 scope worker runtime/DB 종료·정상 owner 후속scope·현재승인/정책3/예산·named route/catalog/engine3 목적지/CREATE와 live CLI 연결이다. 보존본/완료 CAS/후속 세대/catalog current·새 UID 활성화/유실/replay→실제P1→동일P2/P3/RC다. CPU 제어면 복구에 가용 Credit 양성 gate 추가0·scope TTL/SQL/Unknown 우회0·첫 배포판 종료 조건 축소0이다.

## v0.829 후속 이력 — 준비 조회 CLI와 실제 실행영역 수명주기 구분

[구현·실제 거절·다음](operating-gateway-recovery-preparation.md) · [검증](../evidence/operating-gateway-recovery-preparation-2026-11-01.json).
기존 신원/원장/복구 코어를 재사용해 GET 전용 prepare/오프라인 verify-plan을 구현·두 원래 read-only journal/current owner/PVC·비공개 출력 FD/중단/replay를 검증했다. 관련6파일257수집/실행/통과·신규44·동일4,707SHA/임시PG0·audit26·제품/보존 경계 유지·실제 변경0이다. 전체33,847은 옛6ead 이력이며 이번 전수0이다.
실제 인증 정상·원래 실행 namespace 부재로 명시적 준비 거절·원래 두 원장 SHA 불변이다. 마지막 scope 만료 시각은 지났지만 DB 상태/삭제 원인은 미조회다. 이를 상위 kubeconfig 요구나 GPU 반환으로 바꾸지 않는다. 다음 P1-O3/R2는 정상 owner 수명주기/예산·같은 프로젝트의 합법적 실행영역 전환/gateway 연결과 실제 CREATE/CAS/후속 세대/catalog current·소비자 종료/새 설정 활성화다. TTL/namespace/SQL/새project 우회0·이후 실제P1→동일P2/P3/RC·첫 배포판 종료 조건 축소0이다.

## v0.829 후속 이력 — 원래 신원 검사 재사용·새 설정 세대의 복구 코어

[구현·수용 수준·다음](operating-gateway-recovery-core.md) · [검증](../evidence/operating-gateway-recovery-core-2026-11-01.json).
기존 current-binding 검사 본문을 그대로 공유하고, 최초 설치 이력을 덮어쓰지 않는 새 설정 이름·다섯 단계 CAS/내구 intent·응답 유실 재전송 금지·현재 권한/디렉터리/경쟁 검사를 구현했다. 원래 TLS/역할·정상 최초 설치 경로/회계는 유지한다. 관련249통과/새44·actual0·933/3ab/보존 경계 유지·수정 소스 전수0이다.
로컬 코어만 수용했다. 다음은 원래 CREATE/CAS 및 후속 세대 계보·현재 peer/TLS/권한·실제 runtime/DB 소비자 종료를 검증하는 어댑터/CLI·create-only 새 설정 활성화/복구 replay다. 새 소비자 spec/catalog current·scope 만료/예산을 정상 경로로 연결하며 기존 검사 완화/임의 연장/Unknown 해제0이다. 실제 P1→동일P2/P3/RC의 종료 조건은 그대로다.

## v0.829 후속 이력 — 승인된 RBAC 교체 완료·최초 기동과 복구 분리가 다음

[수용·실패 구분·다음](operating-r2-scoped-access-acceptance.md) · [검증](../evidence/operating-r2-scoped-access-acceptance-2026-11-01.json).
같은 R2의 원래 StatefulSet/PVC에서 DB·중앙6Pod Ready를 관찰하고 공식 scoped10 POST/기존 미사용10 UID/RV DELETE·양쪽 replay0을 완료했다. 어제의 incidental Pod/boot 전체 일치를 RBAC 권위로 만들지 않고 현재 scope/승인/만료/SA/Deployment UID/spec을 그대로 재검사했다. 명시 SAR8허용8거절·Rancher --as 관리자 신원 첫9개는 미가산·관련125통과/전수 재실행0·제품 변경0이다.
gateway는 새Pod와 옛 immutable manifest UID가 달라 안전하게 시작 거절 중이다. 다음 필수 구현은 같은 gateway의 새 설정 세대/현재 peer·Pod 신원·원래 역할/TLS·소비자 종료·CAS/불변 복구 이력·실패/경쟁/유실·재개 경로다. 옛 설정 덮어쓰기/최초 bind 강제 재실행/신원 완화·Unknown 해제0이며 이후 실제P1→동일P2/P3/RC를 수용한다.

## v0.829 후속 이력 — 승인 재요청 없이 연결 장애와 권한 교체 분리

[진단·보존·다음](operating-r2-node-outage.md) · [검증](../evidence/operating-r2-node-outage-2026-11-01.json).
같은 scoped10 설치/검증→이번 미사용 generic10 UID 철회는 명시 승인됐다. 더 높은 자격/반복 승인이 다음 조건이 아니다. 실제 현재성 확인에서 workstation1 연결 불가와 R2 DB/gateway Ready 상실을 발견·새10/철회0이다. 독립 로컬 정책 비교는 통과·구현 변경 없이 실제 GET28/새10 부재/기존10 UID 보존을 기록했다.
노드 연결·원래 DB/PVC 복구 후 교체 Pod 공식 신원/current·scope 만료/예산을 재검사하고 승인된 공식 RBAC 교체를 잇는다. stale Running/Bound를 현재 실행/안전한 detach/물리 반환으로 해석하거나 임의 이주/강제 삭제/Unknown 해제0이다. 완료한 전체 로컬33,847을 반복하지 않고 실제 P1→동일P2/P3/RC를 마친다.

## v0.829 후속 이력 — 고정 소스 전체 회귀 수용·실제 종료 조건 유지

[검증·보존·미완료·다음](operating-full-regression-acceptance.md) · [검증](../evidence/operating-full-regression-acceptance-2026-10-31.json).
6ead2f77/4,695 SHA의 전체33,847개 수집/실제 실행/세 단계 통과·실패/오류/skip/누락0·8개 정상 종료/임시 PG0·audit58이다. 현재 전체 ID·기한·파일 내 순서를 유지했고 과거 통과/관련318을 더하지 않았다. 이전 실패 이력은 보존하며 Go10초 원인 확정으로 확대하지 않는다.
제품/도구/TEST·회계·실제 cluster/GPU 변경0·933/3ab/SQL66/lock/원본11/동결45/보존35DB 유지다. 전수 수용은 실제 GPU/정산·첫 배포판/RC 완료가 아니다. 다음은 P1-O3/R2 앞선 scoped 범위 확인·현재 UID/replay·같은 실행영역/소비자 handoff → 실제 source/GPU/기존 비영 정산/다중노드 → 동일P2/P3/RC다. 완료 준비 반복·선택 기능 확대·차단 우회0이다.

## v0.829 후속 이력 — TEST 의존성과 실패 정리를 제품 권위에서 분리

[변경·실패 구분·검증·다음](operating-cold-decoder-isolation.md) · [검증](../evidence/operating-cold-decoder-isolation-2026-10-31.json).
격리 디코더는 TEST 모듈을 가져오지 않고 같은 원문 요약을 직접 대조한다. 실패한 로컬 Go 관찰도 원래 Finish를 시도하되 부분 상태 거절은 최초 예외에 보존·정상 실패는 유지한다. 안전 조건/제품/운영 도구/기한/회계를 바꾸지 않는다.
관련9파일318통과/새8·전체33,847수집 확인/완주 미수용·직전10,256통과/실패2와 첫 관련316/실패2 보존/미가산이다. Go10초 원인은 미확정·다음 전수는 동시성만 로컬16→8, 전체ID 선택·기한/파일 내 순서 유지·이월0이다. 933/3ab/SQL66/lock/원본11/동결45/보존35DB 유지·실제 변경0이다.
P1-O3/R2 앞선 scoped 범위 확인·원래 UID/current/replay·같은 scope/gateway/소비자 handoff → 실제 GPU/관측/기존 비영 정산/다중노드 → 동일P2/P3/RC가 남았다. 완료 준비 반복·선택 기능 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 생산 import 경계는 유지·낡은 TEST 목록 보정

[변경·실패·실제 검증·다음](operating-current-import-closure.md) · [검증](../evidence/operating-current-import-closure-2026-10-31.json).
제품54개를옛TEST51개로줄이지않고이미존재하는운영심사3개를TEST현재전용목록에명시했다. 과거062의39/현재54·원래validator/wheel/current/회계는변경0이다. 관련7파일443통과/새21·전체33,839수집만/새소스전수0·직전전수1,965/기대실패1은보존/미가산·933/3ab/SQL66/lock/원본11/동결45/보존35DB유지·실제변경0이다.
다음고정소스전수는전체ID를선택·과거이력은정렬만/통과이월0이다. P1-O3/R2 앞선scoped범위확인·원래UID/current/replay·같은scope/gateway연결/소비자handoff → 실제GPU/관측/기존 비영정산/다중노드 → 동일P2/P3/RC잔여다. 완료설치반복·선택기능gate추가0·첫배포판미완료다.

## v0.829 후속 이력 — 유지보수 schema 고정 제거·정확한 migration 기대

[구현·실패·검증·다음](operating-maintenance-current-schema.md) · [검증](../evidence/operating-maintenance-current-schema-2026-10-31.json).
제품migration066은유지·시험완료064기대만현재역할/정확journal로보강했다. 자격/archive 준비의옛064도공통066에연결·나머지operator AST/current/UID/CAS/이력/분리역할/회계는유지다. TEST자식경로는상속보존만추가·관련11파일408통과/새14·전체33,818수집만/새소스전수0이다. 직전전수3,981/실패1과첫관련407/실패1은보존/미가산·933/3ab/SQL66/lock/원본11/동결45/보존35DB유지·실제변경0이다.
다음전수는미검증파일을먼저보되전체ID선택/파일내순서는유지하고이전소스통과를이월하지않는다. P1-O3/R2 앞선scoped범위확인·원래UID/current/replay/같은scope·gateway연결/소비자handoff → 실제GPU/관측/기존 비영정산/다중노드 → 동일P2/P3/RC잔여다. 완료설치반복·선택기능gate추가0·첫배포판미완료다.

## v0.829 후속 이력 — 현재 schema를 공통 기준에 연결

[구현·회귀·실패/수용 구분·다음](operating-access-supply-current-schema.md) · [검증](../evidence/operating-access-supply-current-schema-2026-10-31.json).
초기 공급/직접 런타임 전환의 오래된064 조건만 공통066에 연결해 정상 설치 입력 거절을 고쳤다. CAS/current/원래 이력·분리 역할·회계/안전 조건은 유지한다. 관련11파일400통과/새13·전체33,804수집만/새소스전수0·초기363/31오류 및 이전f90 합집합4,986은보존/최신에미가산이다. 제품933/3ab·SQL66/lock/원본11/동결45/보존35DB 유지·실제26metadata확인/변경0이다.
다음은 고정소스 전체 회귀와 P1-O3/R2 앞선scoped범위확인 후 원래렌더/UID·현재성/replay·같은scope/gateway의placement/member읽기/원래소비자handoff → 실제GPU/관측/기존 비영정산/다중노드 → 동일P2/P3/RC다. 완료설치 반복·선택기능 gate 추가0·첫배포판미완료다.

## v0.829 후속 이력 — 공개 코드와 비밀 입력의 소유자 조건 분리

[보정·검증·중간실패 구분·다음](operating-gateway-public-code-owner.md) · [검증](../evidence/operating-gateway-public-code-owner-2026-10-31.json).
이미신뢰한 공개코드까지 운영자소유를 요구하던 불필요한 장벽을 제거했다. 비밀입력 owner0700/0600/current/NOFOLLOW·기존 설치/권한/UID 경로는 유지·새회계기/자격/DB/이미지0이다. 관련7파일205통과/신규3·전체33,791수집만/보정소스전수0이다. 직전f1 회귀실제call1005와 JUnit1010을 구분·소스수정용 원래8개terminal/PG0·중간실패/정리예외보존·최종미가산이다.
다음은 고정소스 전수재개와 P1-O3/R2 scoped범위확인 후 기존렌더/UID 연결·현재성/replay → 같은Draft/scope/gateway의member읽기/placement·원래소비자handoff → 실제GPU/원문/정산/다중노드 → 동일P2/P3/RC다. 실제cluster/DB/RBAC/host/GPU변경0·첫배포판미완료다.

## v0.829 후속 이력 — 임시 gateway 입력 준비를 공식 offline 명령으로 통합

[구현·사용법·실패/경쟁·다음](operating-gateway-preparation-cli.md) · [검증](../evidence/operating-gateway-preparation-cli-2026-10-31.json).
원래 operator에 prepare/verify-prepared를 추가했다. 기존 projection·역할·설치/current/UID 경로를 재사용하며 새 회계기·자격·DB·이미지를 만들지 않는다. 부분 출력은 보존/덮어쓰기 금지·경쟁/파일교체 거절·실제 Python CLI를 검증했다. 관련7파일202통과/신규29·전체33,788수집만·이번 실제 cluster/DB/RBAC/host/GPU 변경0이다.
P2 로컬 준비만 완료했다. 다음 P1-O3/R2는 앞선 scoped 권한 교체 범위 확인 후 기존렌더/UID 연결 → 같은Draft/scope/gateway의placement/member읽기·원래소비자handoff → 실제 source/GPU/raw/current/비영정산/다중노드 → 동일P2/P3/RC·전수다. 완료 gateway/image/host 준비 반복·선택기능 gate 추가0·첫배포판미완료다.

## v0.829 후속 이력 — 같은 R2 실제 gateway 수용·scoped 권한 교체 범위 확인

[실제 진척·실패 구분·권한 차이·다음](operating-r2-gateway-acceptance.md) · [검증](../evidence/operating-r2-gateway-acceptance-2026-10-31.json).
기존image/DB역할로gateway22/기존canonical10·실제TLS/OIDC/설치CLI·제한신원/격리를 수용했다. 새image/host/DB/원장경로를 만들지 않았다. 처음연결한nvidia 조회권한과 현재native의gpu-platform-scoped 간 차이는 GET대상1rule이며 scoped10설치·이번미사용10UID철회는 자동안전검토의범위차단으로 미실행·명시확인을요청했다. 상위kubeconfig/노드교체나별도backing연구가 새gate는아니다. 차단우회0·제안10부재다.
관련5파일125통과/소스변경0·전체33,759는직전수집만·audit186·기존Unknown180/현재R2예약0보존이다. 다음은 해당권한정합성 → 같은Draft/scope/gateway의placement/실행자읽기·원래소비자handoff → 실제P1 source/GPU/raw/정산/다중노드 → 동일P2/P3/RC다. 완료준비반복·선택기능추가0·첫배포판미완료다.

## v0.829 후속 이력 — 같은 R2 scope 실수용·종료 장벽 실패의 원래 명령 복구

[실제 진척·복구·시험·다음](operating-r2-user-foundation.md) · [검증](../evidence/operating-r2-user-foundation-2026-10-31.json).
같은 R2 project의 정책2/TLS Draft1·scope11/named RBAC4·제한 worker Ready15를 수용했다. replica0만으로 중지 완료로 판단한 초기 유지보수 장벽은 부족했다. 생성 전 identity 실패9/Unknown11을 이력 그대로 두고 worker Pod/DB 소비 연결 부재 확인 후 **같은 scope의 공식 CAS reconcile**로 복구했다. 새 scope/SQL/회계기/Unknown 예산 해제는 없으며 상시 worker는 원래 UID/spec/replica1로 복구했다.
실제 SSR1/SSAR4허용6거절·15UID/projection·기존 Unknown180 보존·관련7파일146통과/새TEST2·33,759수집만이다. 다음은 이미 만든 Ready15 scope/Draft1/정책2에 gateway/route/catalog/placement/source/current를 연결해 실제 P1 GPU/원문/정산/다중노드 → 동일P2/P3/RC·최종 전수다. 준비 반복·선택 연구 gate 추가0·첫 배포판 미완료다.

## v0.829 후속 이력 — 같은 R2 수정본 반영 완료·사용자/관측 연결이 다음

[실제 결과·시험·보존·다음](operating-r2-current-rollout.md) · [검증](../evidence/operating-r2-current-rollout-2026-10-31.json).
기존 R2의 Secret release-only/4Deployment image·marker만 현재 UID/RV CAS로 반영했다. 실제933/3ab·b573/설치4모듈 SHA/manifest·TLS/CLI/4새Pod Ready/restart0·DB/PVC/OIDC/자격 보존을 확인했다. 서버4파일만 달라 node native/agent/contracts/evidence 설치는 반복하지 않았다. 기존 Unknown180·6 quota GPU2/2 유지다.
제품 허용 기준은 그대로 두고 오래된 schema064 정상 fixture를 현재066으로 정정·구버전/미래 거절6건을 보강했다. 최종6파일 양 환경 각362통과·33,757수집만·audit295다. 다음은 같은 R2의 gateway/사용자 scope/source/current 연결과 실제 GPU/LWS/raw/독립 심사·비영 정산/다중노드 → 동일P2/P3/RC·최종 전수다. 공급/설치/준비 반복·Unknown 소급·선택 연구로 종료 지연0·첫 배포판 미완료다.

## v0.829 후속 이력 — 독립 R2 설치 실제 수용·회귀 경계 결함 보정

[실제 수용·변경·시험·다음](operating-independent-r2-acceptance.md) · [검증](../evidence/operating-independent-r2-acceptance-2026-10-31.json).
후속 승인을 적용해 기존 pilot/Unknown을 보존한 **gpu-platform-pilot-release-v0829-r2**를 공식 create-only로 설치했다. migrate→owner bootstrap→check/schema066/DB5역할·API/worker3·TLS/설치 CLI 실제 수용, 기존 GET5의 quota6개 GPU2/2·Unknown180은 보존이다. 독립 기준 전환이며 기존 예산/SQL/새 project 우회가 아니다.
전수 시도의33,739수집/387실행/386통과/1실패에서 application→PG 직접 import2개를 발견·기존 저장소 port로 보정했다. 중앙 current/retain·같은 UoW/lock·원자 회계/감사는 유지한다. 최종 소스/설치8전체파일 각112통과/별도 자식6미가산·새12포함, 설치/반입11파일247통과·33,751수집만이다.
실제 새 설치933/ceaac와 수정 후 로컬933/3ab를 구분한다. 다음은 같은 R2의 수정본 CAS반영·실제 source/GPU/LWS/raw/심사·비영 정산/다중노드 → 동일P2/P3/RC·최종 전수다. 완료 node 설치/FIRST/cache·새 기준 반복·선택 backing 연구를 새 gate로 만들지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 예산 차단의 실제 원인 확인·현재 설치본의 원래 S1 정산 통합

[구현·실제 진단·시험·다음](operating-pair-installed-readiness.md) · [검증](../evidence/operating-pair-installed-readiness-2026-10-31.json).
같은 pilot의6 quota GPU2/2와 tenant Unknown180 집행 차단을 실제 조회했다. 더 높은 권한/재설치 반복으로 해결하지 않는다. 원래 두 S1 operations0·종료/반환 원문 부재를 다시 확인했다. 승인한 v4 운영 기준은 유지하며 내부 backing 연구를 되돌려 gate로 만들지 않는다. 과거 Unknown의 새 source/빈 S1/timeout/SQL 정산·예산/새 project 우회0이다.
최신 별도 설치본의 자식 pytest 경로 누락은 TEST 부모와 같은 import 순서·5제품 경로/SHA 대조로 수정했다. 원래 통합/actor 시험 본문 AST·제품/회계 유지·4전체파일 소스/설치 각56통과·별도 자식6각통과/미가산·전체33,739 수집만이다. 로컬 S1/HTTP/PG/심사/정산·claim과 TEST GPU/native를 실제 수용으로 혼동하지 않는다.
기존 pilot/Unknown/원문을 보존한 독립 신규 설치 수용으로 기준을 전환할지 사용자 답변이 필요하다. 답변 전 새 설치/tenant/project/예약/source/실행0이다. 승인 뒤 같은 실제 P1 관측/GPU/운영 정산/다중노드 → 동일P2/P3/RC·최종 전수 범위를 유지하며 선택 기능으로 종료를 미루지 않는다.

## v0.829 후속 이력 — 독립 관측과 native 효과 검사 분리·정적 주소 오류의 조기 거절

[실제 원인·구현·시험·정리·다음](operating-observer-independent-advance.md) · [검증](../evidence/operating-observer-independent-advance-2026-10-31.json).
metadata 한 단계마다 양 native pipe를 반복 poll하던 결합만 제거했다. 같은 owner·관측 Group/source/권한·예약 및 각 native bind/activate/start 전 current/Ready는 유지한다. 실제 속도 개선은 아직 측정하지 않았다. 정적 NRI IPv4 주소 계약도 양 노드 provider IO/키/예약 전에 검사해 구성 오류를 늦게 발견하지 않도록 했다. DNS/시간/CAS/회계/권한 예외는 추가하지 않았다.
실제 중앙 route/start·LWS/member2까지 수용했으나 hostname 입력 오류로 관측 준비가 거절됐다. 정상 stop/원래 두 exit0·자기4UID 정리·route3복원 뒤 issued 배포는 ExecutionUnknown/Group ApiAbsent·Unknown hold180/정산0으로 보존한다. API 부재를 환불 권위로 올리지 않았다. source/NRI/native GPU/비영 정산0·기존 IP의 양 노드 실제 TLS만 보완 확인이다.
최종4전체파일 양 환경 각133통과·신규26·전체33,737 수집만/전수0·audit276다. 다음 P1-O3/R2는 독립 증거/현재 예산 확인과 보정 주소의 실제 관측/GPU/기존 정산·다중노드 → 동일P2/P3/RC·최종 전수다. Unknown 강제 해제·새 project 우회·완료 설치 반복 없이 첫 배포판 종료 조건을 유지한다.

## v0.829 후속 이력 — 실제 누락 읽기만 보완·잘못된 정책 집합은 예약 전에 거절

[실제 원인·구현·시험·복구·다음](operating-route-admission-current.md) · [검증](../evidence/operating-route-admission-current-2026-10-31.json).
실제 중앙 reserve/prepare/정책 CAS 뒤 gateway 자체 LIST403으로 route가 거절됐다. 자기 namespace NetworkPolicy get/list만 별도 Role/Binding2로 보완·실제 GET25/허용2·거절6을 확인했다. 중복 client를 추가 허용하지 않고 원래 bootstrap client를 CAS 대상으로 사용한다. exact inventory를 첫 reserve 전에 검사하되 기존 서버/current/CAS/회계·시간 계약은 유지한다.
미전송 Group은 기존 중앙 unissued 경로로 Stopped·hold Released/finalized0이며 물리 반환 증거가 아니다. 원래 두 close/exit0/S1보존·자기4UID 정리·슬롯2복원·중복자기1UID정리·기존 baseline/Role/회계 이력 보존이다. 같은 project의 후속 Draft a3c6ce13/placement83711072만 준비·미예약이며 Unknown 우회가 아니다.
관련10전체파일 최신 양 환경 각362통과·새25·전체33,711 수집만/전수0·audit351다. 다음은 새 원래 실제 member/GPU/LWS/NRI/독립 증거/기존 비영 정산·다중노드 → 동일P2/P3/RC·최종 전수다. 완료 설치/권한 보완을 반복하거나 선택 기능을 추가하지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 독립 TLS 선언 보존·설치 준비는 자격 발급 전에 완료

[구현·실제/로컬 경계·다음](operating-leader-tls-template.md) · [검증](../evidence/operating-leader-tls-template-2026-10-31.json).
전체 mount를 지우던 재작성 결함을 고쳤다. 원래 완전 계약 전후 검사·생성 mount3개만 교체·독립 TLS와 승인 mount 정확 보존으로 새 허용/권위를 만들지 않는다. 실제 양쪽 원래 bootstrap/이미지 준비/current/정상 exit0을 확인했다. 사용자 GPU/LWS/예약/정산은 아직이다.
기존 LWS webhook의 전용 namespace 선택 누락을 기존 CAS 라벨1개로 보완하고 비활성 deny-only route 슬롯3개를 보존했다. 준비 중 제한 자격600초가 만료 시점에 도달해 admission하지 않았다. 다음에는 이 설치 입력의 현재 검증을 자격 발급 전에 완료·같은 원래 수명에서 실행한다. 시간 계약 완화나 자격 교체·닫힌 FD 채택으로 우회하지 않는다.
관련33전체파일 양 환경 각1,248통과·새24·전체33,686 수집만/전수0·audit285다. 자기4UID 정리·양쪽 S1 이력/기존 회계 보존·완료 설치/이미지 반복0이다. 다음 P1 실제 중앙/원래 member/GPU/LWS/관측·독립 증거/비영 정산/다중노드 → 동일P2/P3/RC·최종 전수이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 필요한14cap과 관찰3cap 분리·생성 전 선언 거절

[구현·실제 수용/다음 결함·시험](operating-native-parent-envelope.md) · [검증](../evidence/operating-native-parent-envelope-2026-10-31.json).
기존 native-image/GPU parent14 계약과 holder13 선언 불일치를 FSETID1개로 보정했다. 장치 관찰3cap은 유지하되 native 생성에 쓰지 않으며 정확한14 이외는 Popen/intent/자격 전 거절한다. native/현재 권한 검사를 풀거나 옛 Pod/FD를 다시 쓰지 않는다.
실제 새14cap 시도에서 Spark 원래 bootstrap/S1 metadata/Go child 이미지 준비/current/정상 close·exit0을 수용했다. W1의 다음 TLS mount 재작성 결함은 별도 잔여이며 사용자 GPU/LWS/정산 수용으로 올리지 않는다. 자기8UID 정리·Spark 원래 S1 이력 보존·기존 pilot/회계 유지다.
관련27전체파일 양 환경 각902수집/실행/통과·새20·전체33,662는 수집만/전수0·audit330이다. 다음은 리더 TLS 독립 선언 보존/전체 재작성 시험 → 실제 원래 양쪽 member/GPU/LWS/TLS/독립 증거·기존 비영 정산/다중노드 → 동일P2/P3/RC·최종 전수다. 완료 설치/이미지 반복·선택 기능 추가 없이 첫 배포판 목표를 유지한다.

## v0.829 후속 이력 — 정상 CNI 상태와 선언 권한 분리·현재 주소만 egress 연결

[실제 원인·보정·시험·정리·다음](operating-holder-network-current.md) · [검증](../evidence/operating-holder-network-current-2026-10-31.json).
실제 CREATE 뒤 CNI가 쓰는 상태3개까지 선언 metadata와 무조건 동일해야 했던 거절을 보정했다. 현재 PodStatus와 검증·첫 snapshot을 고정하며 선언 label/보안 annotation·UID/spec/권한·원래 FD 경계는 유지한다. 기존3정책/전체 namespace를 열지 않고 현재 Service/Endpoint/Pod UID·exact holder selector의 TCP만 계획한다. 새 권위/회계기·높은 kubeconfig·driver/reset이 해법이 아니다.
실제 holder/capacity/preflight·pair packet2까지 진행했고 초기 API 통신 실패로 두 원래 exec exit1을 확인했다. 현재 egress 보정 뒤 같은 두 holder의 TLS3peer 각각 통과·자기4UID 정리·기존 pilot/정책/quota/중앙 Draft 유지다. 이 TLS 결과를 S1/Go/GPU/반환/정산 수용으로 올리지 않는다.
관련27전체파일 소스/별도933 설치 각각882수집/실행/통과·새50·전체33,642는 수집만/전수0이다. 다음은 완료 준비 재생성 없이 현재 endpoint/CNI 기반 새 명시적 원래 installer/Go lifetime의 실제 GPU/LWS/독립 증거·기존 비영 정산/다중노드 → 동일P2/P3/RC·최종 전수다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 같은 원래 수명으로 병렬 준비·필요한 관측 이미지만 갱신

[구현·실제/로컬 결과·복구·다음](operating-original-pair-bootstrap.md) · [검증](../evidence/operating-original-pair-bootstrap-2026-10-31.json).
두 노드의 느린 cache 대기가 누적되는 위험을 입력 선검증·동일 preflight/정책 재검사·두 전송 후 ready 관찰로 줄였다. 자격 시간 연장·권한/증거 완화·새 child/회계기는 없다. 부분 전송/timeout은 원래 handle을 보존한다.
내용이 현재와 다른 Spark 관측 이미지만 기존933/동결 wheel·같은 base digest로 보정해 실제 TLS import·CPU smoke·32/32내용·임시5UID 정리했다. W1 현재32/32 이미지와 기존 제품 설치/quota/원문/DB/Unknown은 재사용·보존했다. 명시적 OCI layout 인코딩은 옛 tar SHA guard를 대체하거나 자동 fallback하지 않는다.
관련25전체파일 소스/별도933 설치 각각777수집/실행/통과·새28·전체33,592는 수집만/전수0이다. 다음은 실제 원래 controller의 GPU/LWS/사용자 TLS/독립 증거·기존 비영 정산/다중노드 → 동일P2/P3/RC·최종 전수다. 완료 준비를 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 부족한 system 예산만 최소 보정·기존 회계 유지

[구현·실제 결과·실패·복구·다음](operating-support-capacity.md) · [검증](../evidence/operating-support-capacity-2026-10-31.json).
보조6Pod의 실제 renderer/상주 init/16phase를 연결하고 같은 namespace/quota UID에 현재 CAS·dry-run·실제 PATCH1회로 pods6/limits5CPU·3584Mi만 수용했다. requests1CPU·1Gi·tenant/중앙 회계·Unknown은 유지하며 새로운 예약/카운터/회계기는 없다. holder dry-run2·전체 spec 동일·실제 생성/exec/GPU/정산0이다.
관련14전체파일 소스/별도933 설치 각각435수집/실행/통과·같은4,654 SHA·합산0·새48·전체33,564는 수집만/전수0이다. 제품933/SQL66/lock/원본11/동결45/보존35DB 유지다.
원래 transport guard는 실제 관측 생성 전/예약 전 deny-only 검사다. 후속 실제 controller에 명시 연결하되 이를 상주 회계·미래 admission/물리 반환 권위로 확장하지 않는다. 완료 quota/설치/준비 반복 없이 같은 원래 FD의 실제 사용자 실행/관측/비영 정산·다중노드 → 동일P2/P3/RC·최종 전수로 진행한다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 입력 재사용·잘못된 시작 목적지는 효과 전에 거절

[설계·실패·수용 경계·다음](operating-actual-first-inputs.md) · [검증](../evidence/operating-actual-first-inputs-2026-10-31.json).
기존933 양 노드 actual template/시작 선언을 설치 UID0에서 연결·검증하고, 기존 TLS 정책으로 hostname/None을 private 쓰기 전에 거절했다. Spark 새 boot mount만 공식 단회 복구·임시2UID 정리했고 닫힌 owner/옛 receipt를 실행 권위로 채택하지 않았다.
관련34전체파일은 소스/별도 설치본 각각1,113통과·전체33,516는 수집만/전수0·새19다. 제품/SQL66/lock/원본11/동결45/보존35DB 유지·실제 native/GPU/정산은 미수용이다.
다음 P1-O3/R2는 원래 holder/NRI/publisher 최소6동시 Pod와 현재 system quota2의 예산 정합성·실제 manifest peak/현재 CAS/dry-run preflight다. 완료 설치/FIRST/mount/입력 연결 반복·권한 완화·새 회계기 없이 같은 원래 FD의 실제 사용자 실행/정산 → 동일P2/P3/RC·최종 전수로 진행한다.

## v0.829 후속 이력 — 완료한933 설치/준비는 재사용·실제 종단 경로로 진행

[실제 설치·정리·복구 경계·다음](operating-final-pair-install-actual.md) · [검증](../evidence/operating-final-pair-install-actual-2026-10-31.json).
이번에는 workstation1을 직전 Spark와 같은933/ceaac로 최초 설치·FIRST 준비했다. 제품/operator/TEST 소스·SQL·lock·공급물 변경/재빌드0이다.
현재 process/설정 소비자 참조0·빈 runtime 상태와 동일 원본 capsule을 확인한 자기 code-only 사본41b/bd4 두 개만 원래 inode/NOREPLACE/fd-relative 정리하고, 남은 자기 uv-cache 한 곳만 공식 offline uv로 정리했다. 원본 capsule·이미지/cache·키/journal·source·DB는 보존했다.
새 설치1회 exit0·45입력/933파일/CLI27·남은34 manifest·공식 layout29/root1/seed2/CNI6·독립 새8파일/source 이력83파일/현재 caller/PID1/kubelet/RuntimeClass를 검증했다. SYS_CHROOT1cap·자기 임시4UID 정리·기존 pilot/worker/quota 유지다.
현재 설치 후 실행 공간 계획도 들어가며5% floor/512MiB/남은operator allowance를 유지했다. 예약/미래 admission 보장은 아니다. 첫 Go daemon/native/GPU 시도는 미소비다.
이번 local 파일동작 fixture5실행/5통과·제품pytest/전체수집·전수/Go0이다. 직전 동일코드913/별도913·33,497 collect-only는 이력·미가산이다. SQL66/lock/원본11/동결45·직전615 전체참조·보존35DB 경계 유지다.

다음 P1-O3/R2: 완료 설치/FIRST를 반복하지 말고 완전 actual template·독립 compute/member LWS/TLS/Pod recipe/같은 store 설정 → 현재 실행 자격/source/pin/공간 → 같은 원래 installer/Go child/live FD의 실제 startup/GPU/LWS/TLS·raw/headACK/current·유실/재전송/재시작·기존 원자정산/지원 다중노드 → 동일P2/P3/RC·최종 전수다.
파일 부재·fixture·CLI·빈 root·ACK를 allocation/fence/물리 반환 권위로 올리지 않는다. 첫 배포판 미완료·physical_backing_verified=false다.

## v0.829 후속 이력 — 같은 store 설정 재사용·불명확 응답은 독립 파일 검증

[설계·실패·경계·다음](operating-first-store-config.md) · [검증](../evidence/operating-first-store-config-2026-10-31.json).
첫 native frame과 원래 daemon이 같은 명시적 image_store 파생 설정을 사용하도록 수정했다. Pod recipe의 독립 root/pin은 검사만 하며 바꿔 맞추지 않는다. 제품933/ceaac·중앙 회계·SQL·lock 불변이다.
관련27전체파일은 소스/별도 기존933 설치 환경에서 각각 **913수집/913실행/913통과**·같은4,645 SHA·합산0이다. 전체 **33,497는 수집만/전수0**·신규22와 Run 경계1경우 추가·기존1 ID만 두 경우로 분리했다.
Spark 새933 설치를1회 수행한 뒤 wrapper의33자리 경로 오류를 확인했다. 재설치 없이 실제 manifest32자리 경로의45입력/933파일/CLI27·기존49 manifest/cache 보존을 독립 검증했다. 원래 실패 응답을 성공으로 바꾸거나 native owner로 채택하지 않았다.
같은 Spark933의 공식 FIRST layout29/빈 root1/seed2/CNI6 최초 준비·별도45입력/새8파일/source 이력84파일·현재 caller/PID1/kubelet/RuntimeClass를 검증했다. SYS_CHROOT1cap·정확한 새prefix만RW·자기 임시 총4UID 정리·첫 Go daemon/native/GPU 시도는 미소비다.
초기 두 환경 각912실행/906통과/6실패는 TEST 이미지 객체/child pytest 경로 누락으로 분리 보존·최종 미가산이다. Ruff/format5·scoped mypy2 통과·새 build/Go 시험0·SQL66/원본11/동결45/보존35DB 경계 유지다.

다음 P1-O3/R2: 완전 actual template·현재 자격/source/pin/공간 → 같은 원래 installer/Go child/live FD의 실제 startup/GPU/LWS/TLS·raw/headACK/current·유실/재전송/재시작·기존 원자정산/지원 다중노드 → 동일P2/P3/RC·최종 전수다.
workstation1은 마지막 측정에서 새 설치와 active 포함 계획보다 약532.5MB 부족·이번 삭제0이다. 완료한 설치/캐시를 무조건 반복하거나 floor/30초/60초·Unknown 경계를 완화하지 않는다. 실제 GPU/LWS/정산 및 첫 배포판 미완료·physical_backing_verified=false다.

## v0.829 후속 이력 — 생성/정리 분리·원래 Pod FD로 writable 연결

[계약·실패·시험·다음](operating-pod-native-mounts.md) · [검증](../evidence/operating-pod-native-mounts-2026-10-31.json).
일반 writable source 거절은 유지하고 해당 원래 Pod 객체만 연결했다. 기존 종료 로그 FD를 빌리고 기존 OCI/GPUSpec/인계를 재사용한다. 새 회계기·source·journal·hook/RBAC 권한은 없다.
관련63전체파일과 별도 새933/ceaac offline 설치본이 각각2,514수집/실행/통과·합산0·같은4,642 SHA·신규39다. 전체33,474는 수집만/전수0·직전33,435 ID 유지다.
고정7wheel/31의존성·paired6·v6 capsule각45입력/공개9공급물·audit329/직전107 전체참조·SQL66/lock/원본11/동결45·보존35DB 경계를 유지했다.
실제 현재 cluster/node/helper/boot/권한은 metadata로 확인했다. 이번 host 설치·native/GPU/LWS/TLS/정산0·첫 배포판 미완료·physical_backing_verified=false다.

다음 P1-O3/R2: 완전 actual template에 독립 compute·member LWS/TLS·Pod recipe를 연결하고 필요한 최종 공급/현재 공간·권한·source/pin을 확인한다. 같은 원래 installer/Go child/live FD의 실제 startup/GPU/LWS/TLS·raw/headACK/current·유실/재전송/재시작·기존 원자정산/지원 다중노드 → 동일P2/P3/RC·최종 전수다. 완료 준비를 무조건 반복하거나 가짜 Group/FD·Unknown 강제 해제로 우회하지 않는다.

## v0.829 후속 이력 — 기존 OCI 작성기 재사용·불필요한 CDI/hook 권한 확대0

[구현·시험·실제/로컬 경계·다음](operating-native-compute-mounts.md) · [검증](../evidence/operating-native-compute-mounts-2026-10-31.json).
원래 전용 overlay가 CDI/defaults를 생략함을 대조했다. 새 hook·MPS/persistence socket·그래픽/RDMA·loader env를 열지 않고 계산용 원래 입력만 명시했다. 새 회계기/상태 권위는 없다.
관련13전체파일과 별도 기존932/a1c 설치 환경이 각각636수집/실행/통과·합산0·같은4,638 SHA·신규48이다. 전체33,435는 수집만/전수0·기존33,387 ID 유지다. audit107·직전232 전체참조/SQL66/lock/원본11/동결45·보존35DB 유지다.
제품932/a1c 불변·새 build/host 설치0·operator 코드는 저장소에서 검증했다.
다음 P1-O3/R2는 실제 Pod scratch/hosts/종료 로그의 native 연결이다. 기존 current graph·OriginalTerminationMount의 원래 FD를 재사용하고 일반 writable source 허용으로 우회하지 않는다. 완전 actual template·현재 라이브러리/source/권한·필요한 공급 → 같은 원래 installer/Go child/live FD의 실제 startup/GPU/LWS/TLS·raw/headACK/current·유실/재전송/재시작·기존 원자정산/다중노드 → 동일P2/P3/RC·최종 전수다. 첫 배포판 미완료·physical_backing_verified=false다.

## v0.829 후속 이력 — 기존 멤버 연결에 TLS 통합·불필요한 다른 계층 조건 제거

[계약·실패·다음](operating-member-program-fields.md) · [검증](../evidence/operating-member-program-fields-2026-10-31.json).
새 endpoint/RBAC/상태 권위/회계기 없이 기존 중앙 member 준비와 actual Pod graph를 재사용했다. 미래 값을 만들거나 전체 env whitelist를 풀지 않았다.
TLS 검사에 다른 저장소의 부분 source 조건을 섞던 오류를 기존6시험으로 확인해 바로잡았다. 실제 전체 mount source 검증은 원래 GPUSpec가 유지·시간 한도/기존 단언 완화0이다.
관련55전체파일과 별도 새932/a1c offline 설치가 각각2,186수집/실행/통과·합산0·같은4,634 SHA·신규60·전체33,387은 수집만/전수0이다. audit232·직전178/SQL66/lock/원본11/동결45·보존35DB 유지다.
새 공급물은 로컬 검증만 완료·host 설치/실제 workload/GPU/정산0이다. 완료한 기존 공급/캐시/FIRST 준비를 진단용으로 반복하지 않는다.
다음 P1-O3/R2는 독립 native base/driver mount 정책을 포함한 완전 actual template → 필요한 최종 공급/현재 권한·source·pin·공간 → 같은 원래 installer/Go child/live FD의 실제 startup/GPU/LWS/TLS·원문/headACK/current/유실·재전송·재시작/기존 원자정산·다중노드 → 동일P2/P3/RC·최종 전수다. 첫 배포판 미완료·physical_backing_verified=false다.

## v0.829 후속 이력 — 독립 이미지 선택 보정·기존 TLS 실행 계약 연결이 다음

[구현·실패·다음](operating-first-image-selection.md) · [검증](../evidence/operating-first-image-selection-2026-10-31.json).
금지 CRI image 필드 조회를 명시적 원래 image selection으로 대체·같은 원래 child/full OCI/current/중앙 회계 유지다. 제품931/6bf 재빌드/재설치·완료 준비 반복0이다.
관련79전체파일과 별도931/6bf offline 설치가 각각2,904수집/실행/통과·합산0·같은4,630 SHA·신규32·전체33,327은 수집만/전수0이다. audit178·직전187/111/188·SQL66/lock/원본11/동결45·보존35DB 유지다.
실제 두 노드 읽기 검사는 native/GPU/LWS/정산 수용이 아니다. 다음은 기존 compiler/agent의 leader TLS·실제 LWS member/env/mount 계약 보정과 실패/경쟁/재시작 시험이다.
새 권한/회계기/상태 권위를 만들지 않고 기존 중앙 prepared template·actual Pod graph를 재사용한다. 이후 실제 원래 native lifetime/startup·같은 GPU/원문/기존정산·다중노드 → 동일P2/P3/RC다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 새 FIRST 준비 수용·실제 계정 검증, 불필요한 권한 확대 없음

[실제 준비·실패·권한·다음](operating-first-runtime-inputs-actual.md) · [검증](../evidence/operating-first-runtime-inputs-actual-2026-10-31.json).
검증931/6bf와 기존 공식 FIRST 작성기를 재사용·새 설치본 양 노드 layout29/native root/seed2/CNI6 준비·45artifact/새8파일/source83·84파일 독립검증·원래4UID 정리다.
관리 proxy의 다른계정 요청은 실제 subject가 관리 계정이었다. 전 항목 허용 응답을 이유로 더 높은 kubeconfig나 RBAC 변경을 요구하지 않았다.
기존 executor 단기 token으로 원래 직접 API TLS/실제 subject·허용8/거절14·UID5 통과·RBAC 변경0·자기 tmpfs 정리다. 첫 wrapper 실패/최종 통과와 실행 시 자격 재검사 경계를 보존했다.
관련/별도 설치 각각258통과·전체/Go 이번0·audit187/직전111·188·제품/TEST 변경0·SQL66/lock/원본11/동결45·보존35DB 유지다.
다음은 완전 실제 operating-v4 template/actual LWS member와 같은 원래 installer/Go child/FD·native active/전체 startup·실패 원복이다. 완료 파일 준비나 진단용 daemon 기동·종료를 반복하지 않는다.
같은 현재권한/CAS/Owned·5%floor/512MiB/30초/60초·Unknown/기존 중앙회계 유지 → 실제GPU/LWS/raw/headACK/정산·다중노드 → 동일P2/P3/RC·최종 전수다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 검증 공급물 실제 설치·캐시 연결·필요 최소 공간 정리 완료

[현재 실제 수용·복구·다음](operating-viewless-install-actual.md) · [검증](../evidence/operating-viewless-install-actual-2026-10-31.json).
같은931/6bf 공급물을 재사용해 양 노드 설치45/931/CLI27·설치 Python/shim의 원래2이미지 full cache 검사를 수용했다. 제품/TEST 수정·재빌드·이번pytest0이다.
프로그램 보존과 모든 임시 후보의 영구 보존은 구분했다. runtime/키/상태가 없는 자기 ac45 후보1개만 동일 원본 capsule/manifest를 남겨 retirement하고, 검증된 다운로드 cache8곳 중 필요한7곳만 공식 uv로 정리했다.
다른35/ARM48 설치·현재6bf·원본930 cache·이미지/wheelhouse·키/journal/DB/Unknown은 보존했다. SYS_CHROOT1cap 파일 정리·NOREPLACE/fd-relative·local fixture5통과·원래6UID 정리다.
두 노드 현재 active+5%floor+headroom 계획은 들어간다. 공간 예약이나 native/GPU 권위는 아니며 새 효과 전 검사한다. audit111/직전188·SQL66/lock/원본11/동결45·보존35DB 유지다.
다음은 새6bf의 첫 실제 operating-v4/LWS 실행에서 원래 creator/Go daemon/FD를 유지한 native active/전체 startup 검증이다. 진단용 기동·종료로 첫 lifetime을 쓰거나 완료 설치/준비를 반복하지 않는다.
그 뒤 같은 실제GPU/LWS/raw/headACK/current·기존정산/지원 다중노드 → 동일P2/P3/RC·최종 고정 전수다. 현재 권한/CAS/Owned·30초/60초·Gap/Unknown 보존·첫 배포판 미완료를 유지한다.

## v0.829 후속 이력 — 검사 자체가 남기던 View 쓰기 제거·보존과 권위 분리

[현재 구현·실제/로컬 경계·다음](operating-viewless-cache.md) · [검증](../evidence/operating-viewless-cache-2026-10-31.json).
캐시 확인을 위해 만들던 임시 View/lease와 fs-verity probe 쓰기를 제거했다. 별도 cleanup/GC 상태기계나 새 권한 대신 공식 committed ReadOnly 조회를 쓴다.
기존 View는 엄격히 분류해 그대로 보존·보고하며 원래 ACK/소유권을 소급 증명하지 않는다. Unknown/Active/작업·미완료 ingest 거절과 현재 권한/CAS/Owned/중앙 회계는 유지다.
관련/새 오프라인 설치 환경 각각2,731통과·Go334/137·전체33,295수집만이다. 실제 두 노드의 새 paired shim RAM 검사에서 각4이미지/2Committed/2View 보존·두 DB/root 주요 metadata 불변을 확인했다.
새 host6bf 설치·설치 Python 연결·native active/GPU/LWS/정산은 아직0이다. 초기 driver/fixture/sandbox 실패와 최종 결과·audit188·보존 경계는 구분 보존했다.
다음은 필요한 실제 공급·설치본 store 연결·현재 공간/native active/전체 startup → 같은 실제GPU/LWS/raw/headACK/기존정산·다중노드 → 동일P2/P3/RC·최종 고정 전수다.
5% floor·30초/60초·원문/Unknown 보존 유지·AMD active 공간 부족을 숨기지 않는다. 새 driver/GPU/Rancher 이동·선택 기능으로 범위를 늘리지 않는다. 첫 배포판은 미완료다.

## v0.829 후속 이력 — 실제 cache 연결에서 확인한 View 수명 보정이 먼저

[현재 실제 결과·원인 대조·다음](operating-image-store-actual-rejection.md) · [검증](../evidence/operating-image-store-actual-rejection-2026-10-31.json).
구현f9efc2f1의 새931/ac45 AMD 설치45/931/CLI27을 수용했으나 기존store inventory는1회 거절·연결 미수용이다. Spark 새 설치/실패 반복0이다.
공식 ReadOnly 조회에서 logical Committed2/native Committed2+View2를 확인·두 DB SHA 동일·공식 API 로컬 race1에서 metadata Remove/native 수명 차이를 재현했다.
완료 API 응답과 backend 잔존의 차이를 먼저 보정한다. View2 귀속/완료 ACK 없이 자기 객체로 채택하거나 무조건 GC·조건 삭제로 통과시키지 않는다.
임시2UID 정리·원본/cache/기존pilot/DB 유지·현재 AMD active 계획526.6MB 부족·cache 정리0·audit92다. 같은 제품의 직전2,727/별도2,727·Go311/137·전체33,291수집만은 이력이다.
다음은 명시적 View 수명/복구·실패/경쟁/재시작 → 필요한 공급·현재 공간·store/원래 Go FD/native active/전체 startup → 실제GPU/LWS/raw/headACK/기존정산·다중노드 → 동일P2/P3/RC다.
5% floor·30초/60초·현재 권한/CAS/Owned/중앙 회계·Unknown 보존 유지·첫 배포판 미완료다. 새 권한/driver/Rancher 이동·선택 기능을 해법으로 추가하지 않는다.

## v0.829 후속 이력 — 큰 base 재작성 없이 명시적 store 연결 구현

[현재 계약·실패·미완료](operating-explicit-image-store.md) · [검증](../evidence/operating-explicit-image-store-2026-10-31.json).
버전별 프로그램/state와 보존 cache root를 분리·닫힌 pin/helper SHA·원래 설정의 root만 sealed 파생·같은 root FD/flock·기존 S1/권한/CAS/회계를 유지했다.
공식 containerd inventory는 외부/미해결 metadata를 보존·거절하는 deny-only 검사이며 실제 image/native/GPU 권위가 아니다.
관련75전체파일2,727통과·별도 새931/ac45 설치 환경2,727통과·전체33,291수집만·같은4,618 SHA·Go race311/일반137·초기 실패/보정 이력과 audit276을 보존했다.
공개9artifact/capsule각45입력 준비·실제 양 노드는 읽기 전용 확인만 했다. 새 host 설치/GPU/LWS/정산0이다.
다음은 현재 범위/공간 → 새 설치본의 두 노드 공급·보존930 cache inventory/설정 연결 → 필요 최소 재생성 cache 공식 정리 → 원래 Go FD/store·native active/전체 startup 검증이다.
5% floor·30초/60초를 유지하고 완료 base/준비시험을 반복하지 않는다. 그 뒤 같은 실제GPU/LWS/raw/headACK/기존정산·지원 다중노드 → 동일P2/P3/RC·고정 최신 전수다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 구현75c29700을 양 노드 설치·원래 child 준비까지 실제 수용

[현재 실제 범위·다음](operating-pre-reserve-install-actual.md) · [검증](../evidence/operating-pre-reserve-install-actual-2026-10-31.json).
새931을 양 노드 전용 경로에 설치·각45입력/931payload/CLI27을 확인했다. 원래image-only child의 OCI각2개·32current·자기 종료 수용·임시4UID 정리다.
준비224.958초/94.247초는 reserve 전 비용이다. 실제 전체GPU startup/정산 수용으로 바꾸지 않는다. 제품 변경/이번pytest0·기존 cache/pilot/DB 보존이다.
직전 관련/별도 설치 각각1,569통과·전체33,249수집은 이력이며 실제 증거를 대신하지 않는다.
다음은 완료930 cache의 같은931 실행 연결·현재 총량/native active/전체startup 시간 검증이다. 완료한 새931 설치/이미지 준비를 반복하지 않는다.
5% floor·30초/60초 제한 유지·큰 base 중복 작성/가짜 Group/새 회계기 없이 실제GPU/LWS/raw/기존정산·다중노드→동일P2/P3/RC·고정 전수로 닫는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 예약 전 원래 실행 프로세스의 준비 연결 완료

[최신 구현·실패·실제 수용 경계](operating-pre-reserve-original-images.md) · [검증](../evidence/operating-pre-reserve-original-images-2026-10-31.json).
실제 예약 뒤 큰 이미지 full scan을 하던 경로를 같은 미래 child의 예약 전 준비로 옮겼다. 원래 객체는 유지하고 실제 member/FD만 뒤에 연결한다.
다른 프로세스의 JSON 성공·가짜 Group·cache ACK를 권위로 삼지 않는다. 기존 현재 권한/CAS/Owned/회계와30초/60초 제한은 그대로다.
관련/별도 설치 각각1,569통과·같은4,613 SHA·신규40·전체33,249 collect-only·중간 실패는 따로 보존했다.
새931/bd4·7wheel/31의존성/native6/capsule각45입력·공개9artifact는 backup에 있고 host 미설치다. 실제 양 노드는 읽기 전용 재확인만 했다.

다음은 기존 승인/환경·공간 대조→새931 공급·같은 실제 child 준비→기존 cold cache 안전 재사용·native active/전체 startup 시간 수용이다.
이미 완료한 두 노드930 설치/seed·이번 순서 보정을 다시 만들지 않는다. 큰 base 중복 복사나 시간 연장으로 문제를 숨기지 않는다.
그 뒤 실제 operating-v4/제한 GET/live FD·같은GPU/LWS/raw/headACK/중앙정산·지원 다중노드→동일P2/P3/RC·고정 전수로 닫는다.
전체 실제 startup/GPU/정산·첫 배포판은 미완료다. 선택UI·새GPU/driver/Rancher 이동·새회계기·Unknown 강제해제는 추가하지 않는다.

## v0.829 후속 이력 — 설치·캐시 실제 수용, 남은 실행 순서 보정

[실제 범위·실패·다음](operating-native-cache-actual.md) · [검증](../evidence/operating-native-cache-actual-2026-10-31.json).
완료한 메타데이터/총량 구현을 두 노드 새930 설치와 vendor+pause native cache 준비·새 프로세스 재검사로 닫았다.
quota 확장 대신 순차 실행했고, 실제 5% 디스크 floor를 유지하며 재생성 가능한 다운로드 cache 27개만 공식 명령으로 비웠다.
원본 입력/기존 설치/pilot·중앙 DB/source·보존 경계는 유지했다. 공개 전달물은 backup 보존·임시4UID 정리다.
이번 제품/script/TEST 변경·pytest 실행0이다. 캐시 검증은 GPU/LWS/정산 수용이 아니다.

다음은 기존 preflight/route barrier를 다시 만드는 일이 아니라, 실제 child의 무거운 full image 준비가 예약 뒤에 남은 순서를 보정하는 구현이다.
원래 프로세스·객체/live FD를 유지하고 실제 member binding 뒤 현재 권한·pin을 재검사한다. 실패/경쟁/재시작 시험을 함께 완료한다.
시작 창/실행 시간을 늘리거나 직렬화한 긍정 판정으로 대체하지 않는다. 실제 GPU timeout 발생으로 추정하지도 않는다.
이후 같은 실제 GPU/LWS/raw/headACK/기존정산·지원 다중노드 → 동일 P2/P3/RC·최종 전수로 종료한다.
완료 설치/캐시 seed 반복·선택 UI·새 GPU/driver/Rancher 이동·새 회계기·Unknown 강제 회수는 추가하지 않는다.

## v0.829 후속 이력 — 큰 작성 전 파일 메타데이터·전체 총량 실패를 먼저 검출

[구현·범위·다음](operating-image-native-preflight.md) · [검증](../evidence/operating-image-native-preflight-2026-10-31.json).
CNI3의 누락된 이미지 복사 권한은 기존 프로필을 바꾸지 않고 명시적7cap/원래 parent14로 분리했다. 원래 UID/GID/set-ID/xattr를 버리거나 새 회계기를 만들지 않았다.
batch 전체 base/active/archive/metadata/여유와 ELF를 큰 staging 작성 전에 검사·작성 중 free 감소도 재검사한다. 공간 조회를 예약/권위로 올리지 않는다.
관련1,624/신규190·새930/cbf579f8 설치1,624재검증·Go race297/일반137·전체33,209 수집만이다. 실제 양 노드 자기 RAM 메타데이터 동작만 추가 확인했다.
불필요한 pause 원문 반출은 자동거절 후 중단·집계 숫자만 조회했다. offline capsule은 기존 개발 공개 입력으로 준비·검증했다.
총량 AMD52.19GB/ARM41.17GB 계획·새 capsule 별도520MB/511MB 계획을 기록했다. 실제 host 전개/새 권한설정/GPU/정산0·보존 경계 유지다.

다음은 이번 capsule/원래 이미지의 필요한 공급·현재 환경/승인/용량 재검사→실제 cache seed·reserve 전 준비/60초 실행·완전 template/원래 FD/현재 권한/사전policy/pin/NRI→
같은 실제GPU/LWS/원문/기존정산/claim·다중노드→동일P2/P3/RC·최종 고정전수다. 완료 보정/전환·무관한 회전을 반복하지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 같은 최종 파일을 기존 native 저장소에 연결

[구현·범위·다음](operating-image-native-cache.md) · [검증](../evidence/operating-image-native-cache-2026-10-31.json).
최종 inode를 다시 통째로 복사하지 않고 기존 shim/공식 containerd2.2.3 API에 연결했다. compressed layer 재복사0·원래 이미지/ref/config/ChainID/full verifier를 유지한다.
새 observer·snapshotter·회계기 없이 GC/active 복사·실패/경쟁/재시작·완료 cache 재검증을 구현했다. cache ACK·복구를 source/current/native 권위로 올리지 않는다.
관련731/신규 Python44·새930/68ecce3a 설치731재검증·Go race297/일반137통과·양 아키텍처 paired3종·전체33,019 수집만이다.
시험 도구 누락은 TEST packaging만 보충·실패를 보존·18전체파일을 다시 통과시켰다. 제품 의존성/lock 변경0이다.
현재 설치 verifier로 실제 vendor2의 같은 tree/origin/mtime를 확인했다. host/RBAC/서비스/source/DB/Unknown/GPU 변경0이며 실제 종단 수용은 아니다.

다음은 archive/base/active/pause/capsule/metadata 총량과 원래 UID/GID/mode/set-ID/xattr caller를 확인하는 필수 보정이다.
실제 vendor 각 non-root UID6/GID20항목에 대해 현재3cap CNI 수용을 그대로 native 복사 수용으로 해석하지 않고, 기존 승인 범위와 영향을 대조한다. 이번 권한 확대0이다.
필요한 보정 공급·reserve 전 준비/60초 실행·완전 template/원래 FD/현재 권한/사전policy/pin/NRI→같은 실제GPU/LWS/원문/기존정산/claim·다중노드→동일P2/P3/RC·최종 고정전수를 유지한다.
완료 worker 전환/준비나 무관한 회전을 반복하지 않고 선택 기능·새 GPU/driver/Rancher 이동으로 종료 조건을 늘리지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 불필요한 중간 이미지 복사 제거 구현

[구현·범위·다음](operating-final-image-preparation.md) · [검증](../evidence/operating-final-image-preparation-2026-10-31.json).
같은 검증기의 최종 원문 위치/mtime로 최종 파일만 새 child에 쓴다. 새로운 이미지·snapshotter·회계기 없이 원래 full rootfs/current 검사를 유지했다.
부족한 실제 inode와 hardlink 경로 수를 구분했고, 비공개 host parent 안의 container root0755·mtime 보존으로 사용자 실행 동작을 준비했다.
관련523/신규70·최종1e1e42f7 설치523재검증·전체32,975 수집만·실제 vendor2의 같은 verifier origin/mtime 조회다. host/native/GPU/DB/Unknown 변경0이다.

아직 containerd/native에 연결하지 않았다. 다음은 추가 전체 복사 없는 원래 image/config/ChainID cache 등록·총용량/caller/current/FD·실패/경쟁/재시작·reserve 전 준비/60초 실행 연결이다.
필요한 보정 공급·완전 template/현재 권한/원래 FD·사전policy/pin/NRI→같은 실제GPU/LWS/원문/기존정산/claim·다중노드→동일P2/P3/RC·고정전수를 유지한다.
실제805GB 문제 해결·첫 배포판 완료로 확대하지 않고, 완료 회전/worker 전환 반복이나 새 GPU/driver/Rancher 이동을 조건으로 늘리지 않는다.

## v0.829 후속 이력 — native 이미지 전개의 불필요한 전체 복사 비용 확인

[실측/계산·구현·다음](operating-image-storage-preflight.md) · [검증](../evidence/operating-image-storage-preflight-2026-10-31.json).
기존 full verifier에 저장량 보고를 추가해 실제 FS geometry와 대조했다. 작은 TAR를 근거로 큰 native unpack을 바로 실행하지 않았다.
workstation1의 cold regular copy805.06GB/inode10,933,813은 available56.33GB/8,465,611을 넘는다. host 쓰기·GPU/DB/Unknown 변경0이다.
더 높은 kubeconfig·새 GPU·driver 교체·Rancher 이동·강제 삭제를 새 조건으로 늘리지 않았다.
관련453/신규49·새5e3887df 설치453재검증·전체32,905 수집만·개발 interpreter -11 실패와 system Python 정상 재검증을 구분했다.

다음 구현은 같은 승인 이미지/reference/config/tree·원래 native/current/회계 검사를 보존한 bounded 이미지 준비다.
불필요한 중간 full-copy 저장 비용을 줄이는 필수 설치 보정이며, 아직 구현/수용된 기능이나 다른 snapshotter 지원 확대가 아니다.
구현/실패·경쟁·재시작/용량/실행시간 시험→필요한 보정 공급·완전 template/원래 FD/제한 현재 권한·사전policy/pin/NRI→
같은 실제GPU/LWS/원문/기존정산/claim·다중노드→동일P2/P3/RC·고정전수다. 기존자료/tenant/Unknown 경계를 유지하고 완료 단계 반복 없이 이어간다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 이미지 전송 결함과 검증 반복 비용 보정

[구현·실제 범위·다음](operating-gpu-image-supply.md) · [검증](../evidence/operating-gpu-image-supply-2026-10-31.json).
추가 관측기/회계기 대신 기존 공식 offline 이미지 경로를 연결했다. stdout exit0 잘림·helper tail의4GiB 초과 거절을 실제 확인했다.
원래 파일/partial SHA를 결속하고64KiB·명시 세션 종료·최종 전체 SHA로 필요한 tail만 복구했다. 무조건 재수출/덮기·timeout 성공 추정은 없다.
검증 중 새 파일마다 전체 tree를 훑던 결함을 index로 보정했다. hash/diffID/whiteout/hardlink·FD 현재성·크기 상한은 유지했다.
공용 backup 조상0775를 chmod하지 않고 자기0700 staging을 사용했다. 공식 원문2/복사본2 완전 검증·마지막 미승인 marker를 수용했다.
관련404/신규93·새928/c6b6a34b 설치404재검증·전체32,856 수집만·실제 GPU/native/LWS/정산0이다.

다음은 이번 검증 이미지의 실제 용량과 필요한 보정 제품 공급·완전 template/원래 startup FD·제한 현재 권한/사전policy/pin/NRI→
같은 실제GPU/LWS/TLS/원문/기존정산/claim·지원다중노드→동일P2/P3/RC·고정전수다.
새 빌드를 옛 host18c에 설치된 것으로 보고하지 않는다. 완료 소비자 전환·무관한 설치/회전 반복·선택 기능 확대 없이 필수 잔여만 연결한다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 실측 환경을 기존 정책/manager에 연결

[구현·실제 범위·다음](operating-first-environment-inputs.md) · [검증](../evidence/operating-first-environment-inputs-2026-10-30.json).
추가 설치/회전 대신 같은 노드의 kubelet/커널/GPU 값을 기존 자원/보안 작성기에 넣었다.
고정 kubelet과 DNS 해석을 일치시켰고, 원래 PID1/운영3종 입력은 기존 readonly manager/infrastructure 계약으로 검증했다.
상속된 helper loader 환경만 자기 child에서 제거했다. 기존 공식 transport가 이미 제공하는 처리이며 새 권한/서비스 변경을 추가하지 않았다.
관련510통과/신규52·설치510재검증·전체32,763 수집만·실행 Pod/LWS/GPU 계산/정산0이다.

다음은 원래 캐시 GPU 이미지의 OCI 공급·완전 template/원래 startup FD·제한 현재 권한/사전policy/pin/NRI 연결이다.
이어 같은 실제GPU/LWS/TLS/완전정책·원문/기존정산/claim·지원다중노드→동일P2/P3/RC·고정전수다.
독립 snapshot을 owner 권위로 올리거나, 완료 파일 준비·환경 조회·설치/회전을 반복 gate로 만들지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 공식 준비 절차의 실제 연결·단일 소비자

[실제 범위·공식 순서·다음](operating-single-consumer-first-inputs.md) · [검증](../evidence/operating-single-consumer-first-inputs-2026-10-30.json).
다른 catalog의 구 worker를 유휴 상태의 원래 CAS로 중지·새 gateway 소비자1을 유지했다. 새 분산 owner/HA·회계기를 만들지 않았다.
미실행 layout 단계를 재설치 문제로 해석하지 않고 기존 공식 CLI의 layout/root/native seed/CNI 공급을 양 노드에서 수용했다.
권한은 hostPID false/SYS_CHROOT만·RW prefix 축소·deny-all이며 자격 복사·source 회전·driver/서비스/GPU 변경0이다.
관련255통과/설치255재검증·원래45artifact·source83/84/회계 유지·이번 전수0·직전32,711은 collect-only다.

다음은 준비 입력을 원래 bootstrap/live FD·현재 trusted template/GPU·자원 mapping/사전policy/pin/NRI에 연결하고 같은 실제Group/GPU/LWS·
원문/기존정산/claim·완전정책/다중노드→동일P2/P3/RC·고정전수를 수용하는 것이다.
완료 소비자 전환/입력 공급/설치/회전을 반복하거나 파일 영수증을 열린 FD/권위로 올리지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 설치물과 실제 선택 경로의 불일치 보정

[구현·실제 범위·다음](operating-gateway-scoped-placement.md) · [검증](../evidence/operating-gateway-scoped-placement-2026-10-30.json).
일반 nvidia 선택과 이미 설치된 scoped handler의 불일치를 기존 RuntimeClass/제한 RBAC·placement CAS로 해결했다.
collector도 선택한 handler를 검사하도록 연결·옛 계약/이력/회계 유지·드라이버/host 수정·재설치/회전0이다.
실제 양 노드 선택 검증·관련194통과/신규11·설치11재검증·전체32,711 수집만·GPU/정산0이다.

다음은 같은 generation2/TLS Draft의 단일 소비자 인계·원래 중앙 runtime 권한 v2 호환성과 bootstrap/live FD/사전policy/pin/NRI다.
같은 실제GPU/LWS 원문/기존정산/claim·완전 runtime 정책/다중노드→동일P2/P3/RC·고정전수다.
별도 gateway/HA·새 회계기·추가 host alias를 만들지 않고 완료 placement/설치/회전을 반복하지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 같은 DB/회계의 전용 gateway 실제 연결

[구현·실제 범위·다음](operating-pilot-gateway-install.md) · [검증](../evidence/operating-pilot-gateway-install-2026-10-30.json).
공식 create-only journal을 재사용해 새 gateway API/worker와 UID 봉인 입력을 실제 설치했다.
같은 scope의 다른 소비자가 기존 RBAC 이름에 충돌하는 결함은 이름만 분리·기존 권한/UID/rules는 보존했다.
광역 권한 대신 자기 namespace GET·지정 TLS Secret GET만 추가했고 실제 자기 신원/거절·외부 TLS/OIDC/DB 사용자 조회를 검증했다.
관련231통과/신규37·offline36재검증·전체32,700은 수집만이다. 기존 중앙/archive/source4/host·Unknown/Credit을 우회하지 않았다.

다음은 같은 TLS Draft의 v2 placement·원래 중앙 호환성/단일 소비자·bootstrap/live FD/사전policy/pin/NRI를 연결하는 것이다.
실제GPU/LWS raw/기존정산/claim·실제 group runtime 정책/다중노드→동일P2/P3/RC·고정전수다.
gateway 설치·초안/회전은 완료 범위로 넘기고 반복하지 않는다. bootstrap CNI나 Ready를 GPU/정산 수용으로 대체하지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 pilot 인증에 필요한 gateway 연결 보정

[구현·실제 범위](operating-pilot-gateway-tls.md) · [검증](../evidence/operating-pilot-gateway-tls-2026-10-30.json).
로컬 전용 설정과 pilot 분리 역할/TLS의 단절, CPU 정책의 필수 OIDC egress 누락을 보정했다.
DB/회계 재사용·worker API 개인키0·v2 고정 identity peer/Host/SNI/CA·완전정책 검사이며 v1을 느슨하게 확장하지 않았다.
관련327통과/신규76·offline설치76재검증·전체32,663는 수집만이다. 실제 공개 JWKS GET1은 새 gateway 배포 수용이 아니다.

다음은 같은 TLS Draft/scope/route/source4를 유지해 공식 단계별 gateway 설치·제한 자격 materialize/refresh·지정 Secret GET과 실제 CLI/거절을 연결하는 것이다.
원래 bootstrap/FD/사전policy/pin/NRI→실제GPU/LWS/원문/기존정산/claim·다중노드→동일P2/P3/RC·고정전수다.
완료 설치·회전·초안 생성을 되풀이하거나 새 회계기를 만들지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 사용자 프로그램 TLS·원문을 보존한 새 초안

[구현·실제 범위](operating-user-program-tls.md) · [검증](../evidence/operating-user-program-tls-2026-10-30.json).
기존 gateway compiler의 leader 전용 TLS 입력을 실제 프로그램 수신에 연결·내부 등록 포트만 분리했다.
계약 상한/권한을 넓히지 않았고 새 회계기/SQL/Unknown 우회0이다. 관련211통과/신규42·전체32,587는 수집만이다.
같은 프로젝트에 공식 TLS Draft1/정확 replay·CLI16exit0를 기록·원래 Draft/scope/정책/profile/quota/Credit을 보존했다.

다음은 완료 scope/route/source4를 유지해 공식 pilot gateway/TLS·새 TLS Draft placement를 연결하는 것이다.
현재 중앙 API의 init/두 container를 기존 전용 gateway 계약으로 재표시하지 않는다.
원래 bootstrap/FD/사전policy/pin/NRI→같은 실제GPU/LWS/원문/기존정산/claim·다중노드→동일P2/P3/RC·고정전수다.
로컬 TLS·합성 partial·미예약 초안은 실제 사용자 API 추론/반환 수용이 아니다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 완료 재확인의 접근 조회 분리·실제 route/profile 연결

[구현·실제 범위](operating-user-route-placement.md) · [검증](../evidence/operating-user-route-placement-2026-10-30.json).
완료 Reconcile을 실행 재생 방지와 같이 취급해 권한 연결 조회까지 막던 결함을 분리했다.
기존 실행/prepare supersession·원래 계획/UID·현재 승인/TTL 유지·Failed 이력 보존·마지막 Done/현재 Ready가 필요하다.
같은 scope route10/profile1·실제 consumer 자격/placement-check·관련197수집/실행/통과(신규16)·전체32,545는 수집만이다.
새 authority/회계기/schema·SQL/Unknown 우회0·실제 GPU/정산은 미완료다.

다음은 완료 scope/route를 반복하지 않고 필수 공식 gateway/TLS/사용자 프로그램 TLS·원래 bootstrap/FD/사전policy/pin/NRI를 연결하는 것이다.
같은 실제GPU/LWS 원문/심사/기존정산/claim·다중노드→동일P2/P3/RC·고정전수이며 위치 승인/metadata를 실행 수용으로 대체하지 않는다.

## v0.829 후속 이력 — 원래 scope 실제 생성·제한 worker 연결

[실제 수용·복구](operating-user-scope-acceptance.md) · [검증](../evidence/operating-user-scope-acceptance-2026-10-30.json).
기존 owner/journal로11객체·GET/DELETE 전용4RBAC·실제 worker 재확인 Ready5를 수용했다. 새 권위/회계기/SQL 우회0이다.
idle scope worker 한 개만 임시 중지·원래 spec/1/Ready1 복구·자기 자격 SSR/SSAR·15UID를 확인했다.
관련64수집/실행/통과·전체32,529는 직전 수집 이력·예약/GPU/정산0이다.

다음은 같은 Ready5 scope/Draft1/정책2/source4의 canonical route/placement·제한 executor·원래 bootstrap/FD/사전 policy/pin/NRI다.
같은 실제GPU/LWS 원문/심사/기존정산/claim·다중노드→동일P2/P3/RC·고정전수이며 완료 생성을 반복하거나 안전 경계를 낮추지 않는다.

## v0.829 후속 이력 — 같은 설치의 사용자 LWS 정책·초안·scope 계획

[실제 범위·경계](operating-user-lws-foundation.md) · [검증](../evidence/operating-user-lws-foundation-2026-10-30.json).
실제 캐시 이미지로 정책2/사용자 Draft1/scope11객체 계획1·정확 replay3을 같은 프로젝트의 공식 경로에 기록했다.
quota/Credit/기존 source/host 불변·예약/GPU/정산0·관련230수집/실행/통과·전체32,529는 수집만이다.
작은 GPU 선형모델 검증 workload는 사용자 argv이며 플랫폼/회계 기능이나 LLM 엔진을 추가하지 않는다.

다음은 같은 Draft/scope/정책/source로 기존 owner 실제 실행영역/제한 자격·원래 host bootstrap/사전 운영policy/pin/NRI를 연결하는 것이다.
같은 실제GPU/LWS 원문/독립심사/기존정산/claim·지원다중노드→동일P2/P3/RC·고정전수다. 완료 설치/회전/초안·선택 기능/반복 승인을 새 gate로 세우지 않는다.

## v0.829 후속 이력 — source ID4 유지·새build용 epoch/revision2 실제 연결

[실제 범위·경계](operating-source-epoch-connection.md) · [검증](../evidence/operating-source-epoch-connection-2026-10-30.json).
기존 v2 material/CAS1→2·같은source ID4·새epoch/키/18c45577 binding·공식CLI16/정확replay4·옛token401을 실제 확인했다.
옛/새파일 SHA와 current를 독립 대조·임시4객체 UID정리·quota0·원래이력/Unknown 유지·실제GPU/NRI/정산0이다.
TEST import1줄로 운영반환15사례를 추가·같은4550 SHA·관련333수집/실행/통과·전체32,512은 수집만이다.

다음은 같은 v0829/18c45577·이번source/epoch/키로 원래bootstrap/사전운영policy/pin/NRI/live custody를 실제사용자LWS와 연결하는 것이다.
같은 실제GPU/LWS 원문/독립심사/기존정산/claim·지원다중노드→동일P2/P3/RC·고정전수이며 완료 공급/회전·backing연구·반복승인을 다시 gate로 세우지 않는다.

## v0.829 후속 이력 — member 보정본18c45577 두 노드 실제 공급

[실제 수용·경계](operating-member-host-supply.md) · [검증](../evidence/operating-member-host-supply-2026-10-30.json).
같은 중앙을 유지·새927/18c45577을 양 노드에 공식 비활성 설치·각CLI27/45artifact/전체bytes·공개script4개와 원래 UID 정리를 확인했다.
별도 helper의 옛32/45 manifest/source42/43 SHA·현재 등록4/session0·quota0·관련134수집/실행/통과다.
원래source는 옛41b8353f binding 그대로·새build 권위로 바꾸어 쓰지 않았다. 실제GPU/NRI/정산0·전체32,497은 직전 수집만이다.

다음은 같은 v0829/새host의 기존 v2 CAS 사전 epoch/build 연결→원래 bootstrap/사전 운영policy/pin/NRI/live custody·전체 공식 입장 모드 대조다.
이어 같은 실제GPU/LWS 원문/독립 심사/기존 정산/claim·지원 다중노드→동일P2/P3/RC·고정 전수다.
옛 키/epoch/Gap·Unknown을 보존하며 완료 중앙 설치/노드 공급·backing 연구·반복 승인을 되풀이하지 않는다.

## v0.829 후속 이력 — 운영 v4의 공식 사용자 실행 템플릿 연결 보정

[구현·실제 구분](operating-member-execution-path.md) · [검증](../evidence/operating-member-execution-path-2026-10-30.json).
member prepare/현재 결합·원래 frame·whole-template 사전검사의 v4 누락을 보정했다.
v3 필수 ALL·v2 관측과 원래 권한/native/graph를 보존·새 회계기/SQL/모드 fallback0이다.
관련499수집/실행/통과(신규28)·같은4546 SHA·새927/18c45577 공식offline 설치/로컬TLS 여정 통과다.
전체32,497은 수집만·실제 중앙/host927/41b8353f·원래 source4/키/epoch 유지·이번 실제GPU/NRI/정산0이다.

다음은 같은 v0829 중앙을 보존한 수정 실행물/설치 script 공급·원래 source/설치 build binding 대조,
원래 bootstrap·기동 전 운영 policy/pin·NRI/live custody→같은 실제GPU/LWS 원문/독립 심사/기존 정산/claim·지원 다중노드다.
이어 동일P2/P3/RC·고정 전수이며 선언 검사 통과를 실제 권위로 올리거나 완료 중앙 설치·backing 연구·반복 승인을 되풀이하지 않는다.

## v0.829 후속 이력 — 두 노드927·같은 중앙 source4 연결 완료

[실제 범위·다음](operating-host-source-connection.md) · [검증](../evidence/operating-host-source-connection-2026-10-30.json).
AMD 같은927 공식 설치·ARM 기존927 유지·같은 v0829에 allocation/운영 source4 등록/replay/FIRST·정상CLI16exit0이다.
원래 키/epoch 보존·별도 helper current/hash 대조·임시4객체 UID 정리·quota 사용0·관련407수집/실행/통과다.
실제 raw/S1·GPU계산/정산은0이며 전체32,469은 직전 수집만·이번 전수0·제품/script/TEST·SQL66/보호 자료 유지다.

다음은 **같은 설치와 네 source를 재사용**하는 원래 host bootstrap·grant 전 운영 policy/pin·NRI/live custody,
실제 비영GPU/LWS의 원문/headACK/current·유실/재전송/재시작·기존 독립 심사/원자 정산/정산 후 claim·지원 다중노드다.
이어 동일P2/P3/RC·고정 전수이며 FIRST pending을 양성 head로 올리거나 완료 설치/등록·backing 연구·반복 승인을 새 gate로 만들지 않는다.

## v0.829 후속 이력 — 같은927의 독립 중앙066 설치·기본 TLS/CLI 완료

[실제 수용·경계](operating-central-independent-install.md) · [검증](../evidence/operating-central-independent-install-2026-10-30.json).
같은 이미지로 새 v0829 제품/trial32객체를 공식 경로에 설치·원래3Job/schema066/5DB역할·4Pod Ready/restart0·
실제 TLS/live/ready·설치 gpuctl 운영자/사용자 인증을 검증했다. 기존7namespace/중앙4 metadata와 기존DB/Unknown을 보존했다.
관련4전체파일112수집/실행/통과·같은4541 SHA·실패/오류/skip0·제품/script/TEST 변경0이다.
전체32,469은 직전 수집 이력·이번 전수0·실제GPU/LWS/정산과 전체P2/P3는 미완료다.

다음은 **이 같은 v0829 설치**와 최신927 host의 사전 source/policy/pin·원래 S1/raw/headACK/current,
실제GPU/LWS 비영 원자 정산/claim·지원 다중노드→동일P2/P3/RC·최종 고정 전수다.
완료한 설치/반입을 반복하거나 내부 backing 연구·반복 승인을 새 gate로 늘리지 않는다.

## v0.829 후속 이력 — 같은 중앙927의 실제 반입·CPU 실행 완료

[실제 수용·경계](operating-central-node-import.md) · [검증](../evidence/operating-central-node-import-2026-10-30.json).
준비한 이미지의 workstation1 단회 TLS-ACK 반입·별도 ref/content·정확 config ID의 CPU smoke를 통과했다.
원래 UID의 임시5객체 정리·서버 종료·기존 중앙4 metadata/이미지 보존을 확인했다.
관련7전체파일135수집/실행/통과·같은4539 SHA·실패/오류/skip0·제품/script/TEST 변경0이다.
전체32,469은 직전 수집 이력·이번 전수0·실제GPU/LWS/정산·신규 중앙 설치는 미완료다.

다음은 반입한 같은 이미지로 현재066 공식 독립 신규 중앙 설치·TLS/분리 DB 역할/migrate→owner bootstrap→check,
같은 실제GPU/LWS의 원래 source/pin/S1/current·비영 원자 정산/claim·지원 다중노드→동일P2/P3/RC·고정 전수다.
기존 pilot/Unknown을 보존하고 완료 빌드/반입/ARM 설치·내부 backing 연구·반복 승인을 새 gate로 늘리지 않는다.

## v0.829 후속 이력 — 중앙 이미지927·066 접근 결합 경로 연결

[실행물·계약·경계](operating-central-image-and-access.md) · [검증](../evidence/operating-central-image-and-access-2026-10-30.json).
공식 offline recipe로 현재927 중앙 이미지·CLI27/import54/전체 bytes·dependency31·기존 전송 한도와 원래 base/태그를 검증했다.
추가064 고정은 기존 API/LWS 2실패로 재현해 같은066 상수/정확 int/원래 receipt 일치로 보정했다.
관련150수집/실행/통과·신규8·전체32,469은 수집만이다. 기존 TLS/DB/OIDC/키/역할 원문·원자 회계는 유지했다.
실제 노드 반입·중앙 rollout·GPU/P2/P3 수용으로 확대하지 않는다.

다음은 같은 이미지의 승인된 TLS-ACK 반입·원래 ref/content·CPU smoke/UID 정리와 현재066 공식 신규 설치다.
이어 같은 실제 GPU/LWS의 원래 source/S1·비영 정산/claim·지원 다중노드→동일P2/P3/RC·고정 전수로 종료한다.
완료 이미지/ARM 설치·내부 backing 연구·반복 승인을 새 gate로 늘리지 않는다.

## v0.829 후속 이력 — 실제927 설치와 공식 설치 schema 연결 결함 해소

[실제 증거·보정](operating-pilot-install-and-schema.md) · [검증](../evidence/operating-pilot-install-and-schema-2026-10-30.json).
동일 승인 범위에서 실제 Spark 새927를 배타 설치·offline CLI27/전체 bytes·옛44 manifest 보존·UID 정리를 완료했다.
중앙 생성기066/설치 도구064 불일치를 기존1실패로 재현해 상수 일치와 정확 int 검사로 고쳤다.
관련4전체파일112수집/실행/통과·신규8·전체32,461은 수집만이다. 제품/회계/SQL 변경0·script1개 변경이다.
실제 GPU·중앙 rollout/DB migration·P2/P3 수용으로 확대하지 않는다.

다음은 현재 중앙 cohort/공식 신규 설치 연결과 같은 실제 GPU/LWS 비영 정산·원래 source/S1·claim/지원 다중노드→동일P2/P3/RC·고정 전수다.
완료 설치/CPU 보관·선택 기능·내부 backing 연구·반복 승인을 새 gate로 늘리지 않는다.

## v0.829 후속 이력 — 원래 두 S1과 실제 로컬 중앙 정산·claim 통합

[구현·경계](operating-original-pair-integration.md) · [증거](../evidence/operating-original-pair-integration-2026-10-30.json).
중앙 이력/receipt 양성 대체 없이 서로 다른 두 원래 owner가 실제 로컬 HTTP·새PG의
source/pin/raw/headACK·독립 심사·기존 원자 정산·정산 후 claim CAS를 통과했다.
정상/응답 유실·API 재시작/승인 전 source 철회를 검증했으며 제품·script·회계·SQL 변경0이다.
같은4533 SHA의 관련55수집/실행/통과·별도 자식6통과·전체32,453은 수집만이다.
GPU/root/systemd/BPF/NRI 양성은 TEST·실제 pilot 수용은 아니다.

최신927 AMD64/ARM64 V6의 로컬 공급 준비와 각46파일 bytes/mode 검증·backup 보존도 완료했다.
다음은 준비한 같은 실행물의 실제 전달·설치 뒤 GPU/LWS 비영 정산·지원 다중노드→동일P2/P3/RC·고정 전수다.
완료한 로컬 통합/내부 backing 연구/반복 승인을 새 gate로 늘리지 않으며 첫 배포판은 미완료다.

## v0.829 후속 이력 — 운영 중앙 심사·정산·정산 후 claim CAS 연결

[구현·검증·한계](operating-central-settlement.md) · [증거](../evidence/operating-central-settlement-2026-10-30.json).
승인한 운영 계약을 기존 독립 심사·원자 회계·Credit·감사와 원래 claim CAS에 연결했다.
물리/운영 body와 receipt/profile을 구분하며, 새 회계기·Unknown 소급 변경·SQL 변경은 없다.
같은4529 SHA·관련29전체파일754수집/실행/통과·신규38·전체32,450은 수집만이다.
새927 offline 설치·로컬TLS/5DB역할 여정은 통과했으나 실제 pilot 수용은 아니다.

다음은 같은 두 rank 원래 S1→중앙→claim의 통합 검증과 현재 환경·승인 범위 확인 후 최신 공급/실제 GPU/LWS·지원 다중노드 수용이다.
중앙/native 양성의 서로 다른 TEST 포트를 실제 단일 실행 증거로 합산하지 않는다.
이후 동일P2/P3/RC·고정 전수로 종료하며 완료한 중앙 연결·내부 backing 연구·반복 승인을 새 gate로 늘리지 않는다.

## v0.829 후속 이력 — 중앙 원문 연결·schema066 / 정산 경로는 다음 필수

[구현·결과](operating-central-history.md) · [증거](../evidence/operating-central-history-2026-10-30.json).
원래 grant 전에 중앙에 source/signer prefix를 고정하고, 운영 영수증 본문·현재 raw/head를 같은 원래 이력으로 대조한다.
이를 물리 권한이나 새 회계기로 바꾸지 않았으며 기존 Unknown/hold/claim을 보존한다.
관련28전체파일940수집/937실행·통과/3skip·신규23·같은 제품926의 두 source 묶음과 전체32,412 수집만을 구분한다.
offline 설치·새TMP TLS/5DB역할 여정은 로컬 시험이며 실제 GPU/pilot 수용이 아니다.

다음은 이번 보관 원문을 기존 독립 심사/원자 정산과 정산 후 claim CAS의 명시적 운영 분기에 연결하는 것이다.
그 뒤 실제 GPU/LWS/지원 다중노드·동일P2/P3/RC·고정 전수다. 내부 backing 연구나 선택 기능·반복 승인을 새 종료 조건으로 늘리지 않는다.

## v0.829 후속 이력 — 운영 반환 생산자와 공식 host 모드 연결

[구현·검증](operating-return-producer.md) · [증거](../evidence/operating-return-producer-2026-10-30.json). 별도 v4 host 모드가 기동 전 원래 source 선택과 운영 Close/영수증 생산을 연결한다. global ALL/backing 연구를 운영 backend로 붙이지 않고, 원래 pidfd/member/grant의 긍정적 종료와 현재 권한·원문 이력을 유지한다. 기존 물리 경로는 보존했다.

동일4517 SHA·관련23전체파일836수집/실행/통과·신규39·전체32,389은 수집만이다. 새923 offline 설치·키 없는 설치 CLI 원문 복구를 확인했으나 실제 GPU/pilot 수용은 아니다. 다음은 명시적 중앙 운영 심사·기존 원자 정산과 정산 뒤 claim CAS 연결→실제 GPU/LWS/지원 다중노드→동일P2/P3/RC·고정 전수다. 새 회계기·Unknown 소급 해제·기존 생산자 반복을 만들지 않는다.

## v0.829 후속 이력 — 운영 기준의 기동 전 고정 구현

[구현·검증·다음](operating-policy-before-grant.md) · [증거](../evidence/operating-policy-before-grant-2026-10-30.json). 기존 원래 journal/creator lease에 운영 basis·독립 source/session을 Attempt 전에 고정하고 재시작·철회·사후 변경/legacy 우회·물리 혼합을 검증했다. 같은4509 SHA의 관련13전체파일497수집/실행/통과·신규42, 전체32,350은 수집만이다. 새919 offline 설치는 통과했으나 실제 반환·정산·pilot 수용은 아니다.

다음은 원래 운영 end/fence/장치 grant CAS 영수증 생산과 중앙 원자 정산 연결이다. grant 권한 회수와 정산 뒤 예약/Credit 해제를 분리해 순환을 만들지 않는다. 이전 Unknown 소급 해제·새 회계기·추가 내부 backing 연구를 만들지 않고, 실제 GPU/LWS/지원 다중노드→동일P2/P3/RC·최종 고정 전수를 따른다.

## v0.829 후속 이력 — 운영 수용과 독립 backing 연구 분리 승인·구현 착수

[승인한 기준과 구현](first-release-operating-contract.md) · [검증](../evidence/operational-release-intake-2026-10-30.json). 사용자가 운영 수용을 첫 배포 기준으로 삼고 독립 물리 backing 연구를 분리하는 방향을 승인했다. 목표 결정 대기는 해소됐고 `operational_release`의 계약·기존 내구 수집/API·SQL065를 구현했다. 물리 증명 이름만 바꾸거나 옛 Unknown/정산을 소급 변경한 것이 아니다.

관련646수집/643실행·통과/직접TLS도구 fixture3skip·신규38 통과·전체32,308은 수집만이다. 새917/7wheel·31의존성 공식offline 설치와 로컬TLS/schema065/5DB역할 여정도 검증했다. 다음은 원래 운영 반환 생산자·명시 중앙 심사의 기존 원자 정산 연결→같은 실제 GPU/LWS/지원 다중노드→동일P2/P3/RC·최종 고정 전수다. 실제 GPU/pilot 수용은 아직 아니며 선택 진단/내부 backing 연구·동일 승인 재요청을 반복하지 않는다.

## v0.829 후속 이력 — 반환 계약의 미해결을 목표 결정으로 명시

[차단 판단·선택지](release-backend-feasibility-decision.md) · [검증](../evidence/release-backend-feasibility-decision-2026-10-30.json). 반복 승인이 아니라 현 GPU/driver용 생산 반환 계약이 미확보다. 새 공개580의 descriptor 지연 해제 분기로 Root-Free 성공만을 전체 반환으로 구현할 수 없음을 확인했다. 관련4전체파일131수집/실행/통과·제품/script/TEST 변경0·실제GPU/전수0이다.

지원 완료 계약을 확보하거나 독립 물리 backing 증명 연구와 첫 배포 운영 수용의 분리를 사용자와 결정해야 한다. 이번에 후자를 승인받거나 목표/정산 조건을 바꾼 것은 아니다. 선택 진단/거절 검사 증분의 자동 반복을 중단하고, 계약 확정 뒤 같은 실제P1→동일P2/P3/RC·고정 전수로 재개한다. 기존 Unknown/Credit·물리 반환/fence의 추정 금지·보존 자료는 유지하며 첫 배포판 미완료다.

## v0.829 후속 이력 — NVIDIA 수출 참조의 종료 누락 보정 / 관련610 통과

[계약·실패·미완료](exported-reference-end-guard.md) · [검증](../evidence/exported-reference-end-guard-2026-10-30.json). 문자 장치 목록과 다른 알려진 수출 참조의 누락을 보정했다. 새 authority/회계기·global queue/heap0 조건이 아니라 종료 관측의 거절 검사이며 live admission/wire는 유지한다. source4496·관련14전체파일610수집/실행/통과·신규30·전체32,270은 수집만이다. 첫 부분376/예비26은 가산0·개발915/e786 미공급·실제 GPU/35DB 작업0이다.

거절 검사 통과를 긍정적인 반환 backend의 완성으로 바꾸지 않는다. 다음은 원래 target/자원 세대/source/current·공유/위임/닫힌 FD/VMA·kernel/대기/지연/GSP 완전성 계약과 독립 생산자→같은 실행 P1 GPU/LWS/지원 다중노드 중앙 정산→동일P2/P3/RC·최종 고정 전수다. 완료 설치/CPU 보관/선택 진단을 늘리지 않고 첫 배포판 미완료를 유지한다.

## v0.829 후속 이력 — 실제 GPU 수용의 backend 선행 조건 정정

[판단·수행·정정](first-release-backend-applicability-915.md) · [검증](../evidence/first-release-backend-applicability-915-2026-10-30.json). 직전 실제915 설치/Root CPU4통과를 다음 실제 GPU 실행의 준비 완료로 취급하지 않는다. 새 현재 공개 SHA·공식 문서·현 코드 대조에서 기존 backend의 Spark ALL3/WS1 architecture 적용 공백이 그대로임을 확인했다. 새 GPU 발행보다 현재 두 GPU에 대한 적격 반환 backend 계약·구현·실제 검증이 먼저다. 새 backend는 아직0이며 임의 연구 양성/승인/단순 컴포넌트 통과로 대체하지 않는다.

이 정정은 목표 축소나 새 전역 queue/heap/장비 조건 추가가 아니다. 기존 중앙/원래 source/current·allocation/end/fence/FD-VMA·공유/지연/GSP 경계를 유지하며 같은915 실제 P1→동일P2/P3/RC·최종 고정 전수로 간다. 완료 설치·CPU 보관/ALL 재시도·OS/reset·선택 기능은 반복하지 않는다. 이번은 진단/문서 증분·제품/script/TEST 변경0·새 pytest/전수/GPU/DB0·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 Spark915 설치·Root CPU 4통과

[실제 설치·실패 원인·수용 경계](settled-recovery-arm-root-cpu.md) · [검증](../evidence/settled-recovery-arm-root-cpu-2026-10-30.json). 같은 승인 범위를 재질문하지 않고 기존 helper의 공개 읽기, 격리 Pod의 새915/8863 offline 설치, 설치된 코드의 실제 ARM/UID0 CPU 시험 **4수집/4실행/4통과**를 완료했다. helper Python 부재/자기 emptyDir0777 거절만 보정하고 제품 guard·회계는 유지했다. 기존43 manifest/전체915 bytes 불변·임시 Pod/정책 UID 조건부 정리·GPU/source/키/DB 변경0이다.

이 수용은 CPU FD 보관·capability 하향·경쟁·자기 부모 소실/새 읽기 CLI에 한정된다. 전체 Root/native·물리 반환·비영 정산/P2/P3를 완료 처리하지 않는다. 다음은 같은915 원래 Root/IO·복구·적격 allocation/end/fence→같은 실행 P1 GPU/LWS/지원 다중노드 중앙 정산→동일P2/P3/RC·최종 고정 전수다. 완료한 설치/CPU 보관·로컬 탐색·선택 기능을 반복하지 않고 첫 배포판 미완료를 유지한다.

## v0.829 후속 이력 — 잔여5,133 통과 / 실제 수용 범위 대기

[종료·이력·실제 수용 경계](development-regression-exploration-closeout.md) · [검증](../evidence/development-regression-exploration-closeout-2026-10-30.json). 같은4489 SHA·고정 도구/native/root 소유 base ELF의 **115묶음·5,133수집/5,133실행/5,133통과**·실패/오류/skip0·runner 종료·새PG0을 감사했다. 제품/script/TEST 변경0·종료 감사1,990참조·중앙 회계/Unknown은 유지다.

6개 종료 감사/plan을 대조해 **여러 소스에 걸친 개발 탐색의 고유32,240 ID**가 이전 전체 목록과 같음을 확인했다. 누적 중복9,692·예비/관련·비정상 부분 통과는 합산0이다. packages/scripts1,192파일 SHA는 같지만 TEST/도구/source cohort가 달라 **최신 단일 소스 전수 수용은 미완료**다. 현재 소스 통과는5,133·이전27,107 가산0·이번 새 전체 수집/전수 실행0이며 최종 전수는 실제 필수 경로 안정화·RC 고정 뒤 수행한다.

별도 실제 API 자기 인증/metadata 읽기는 정상·두 노드 Ready·기존 UID/boot/helper 동일이다. 높은 kubeconfig 부족 판정이 아니며 privileged exec/host 읽기·GPU/지속 리소스/Secret·보존35DB 변경0이다. **다음:** 기존 거절된 같은 Spark helper의 공개 manifest/inode·host Python hash·자기 UID/capability/boot 읽기 범위 해결 → 같은915 실제 Root/IO·복구·적격 allocation/end/fence·같은 실행 GPU/LWS/지원 다중노드 중앙 정산 → 동일P2/P3/RC·고정 전수다. 완료 탐색/공급·관리 이동·선택 기능을 반복하지 않으며 첫 배포판은 미완료다.

## v0.829 후속 이력 — root 소유 ELF의 TEST 가정 보정 / 관련289 통과

[원인·fixture·시험 경계](infrastructure-root-elf-test.md) · [검증](../evidence/infrastructure-root-elf-test-2026-10-30.json). 잔여 개발 회귀에서 사용자 소유 venv Python을 root 소유 ELF로 가정한 실제 로컬 시험2건이 실패했다. 제품 root-owner 검사는 그대로 두고 실제 root 소유 base Python을 원래 사용자 UID의 자기 CPU child로 실행하도록 두 시험/공유 fixture만 보정했다. 기존 단언3개·나머지 AST를 유지하고 소유권/모드/동일 UID 검사3개를 추가했다.

관련4전체파일 **289수집/289실행/289통과**·실패/오류/skip0·경고2·동일4487 SHA·JUnit28.465초·새PG0이다. **전체32,240은 수집만/전수 실행0**이며 ordered ID는 이전과 같다. 실제 사용자 소유 ELF 거절·FD 불변 진단과 TEST Root/GPU 양성을 구분한다. 이전56묶음 종료·exit0 고유3,331통과·비정상 부분74통과 제외·감사971참조 재대조·새 감사30참조다. 제품915/8863·SQL64/lock/원본11/동결45·보존35DB 유지·실제 cluster/GPU 작업0이다.

**다음:** 명시적 잔여 개발5,133 검증·발견 결함 보정, 미해결 host 읽기 범위 해결 뒤 같은915 실제 Root/IO·컨테이너/host 복구·적격 allocation/end/fence → 같은 실행 비영GPU/LWS/지원 다중노드 중앙 정산 → 동일P2/P3/RC·고정 최종 전수다. 이전 privileged 조회 재시도/우회·과거 Unknown 전체 해제·완료 공급/관리 이동·선택 기능 추가0이며 첫 배포판은 미완료다.

## v0.829 후속 이력 — archive 참조 검토 누락 보정 / 관련126 통과

[원인·검토·시험 경계](archive-keeper-reference-review.md) · [검증](../evidence/archive-keeper-reference-review-2026-10-30.json). 잔여 개발 회귀에서 기존 FD 보관자의 subprocess import가 명시적 검토 목록에서 빠진 1실패를 확인했다. 제품/probe를 바꾸지 않고 정확한 경로 항목 하나만 추가했으며 나머지 AST·기존 단언을 유지했다. 원래219묶음 종료·exit0 고유8,028통과·비정상 부분126통과 제외·새PG0·동일4485 SHA를 감사했다.

보정 뒤 관련5전체파일 **126수집/126실행/126통과**·실패/오류/skip0·경고6·같은4485 SHA·JUnit198.638초다. **전체32,240은 수집만/전체 실행0**이며 이전 ordered ID와 같다. 실제 새 source probe는486파일·비활성 참조11/활성0·활성 keeper 거절을 확인했고 CVE/설치 권한은 false다. 기존3,821참조 재대조·새 감사30참조·제품915/8863·SQL64/lock/원본11/동결45·보존35DB 유지·실제 cluster/GPU 작업0이다.

**다음:** 명시적 잔여 개발8,464 검증·발견 결함 보정, 미해결 host 읽기 범위 해결 뒤 같은915 실제 Root/IO·컨테이너/host 복구·적격 allocation/end/fence → 같은 실행 비영GPU/LWS/지원 다중노드 중앙 정산 → 동일P2/P3/RC·고정 최종 전수다. 이전 privileged 조회 재시도/우회·과거 Unknown 전체 해제·완료 공급/관리 이동·선택 기능 추가0이며 첫 배포판은 미완료다.

## v0.829 후속 이력 — 공식 실행파일 회귀 환경 보정 / 설치 여정49 통과

[원인·환경·실제 결과](installed-journey-regression-cohort.md) · [검증](../evidence/installed-journey-regression-cohort-2026-10-30.json). 현재 소스의 개발 회귀는 공식 실행파일이 없는 TEST Python 환경 때문에 사용자 여정1건이 실패해 중지했다. 원래159묶음은 모두 종료했고 **exit0 고유4,437통과**·비정상 묶음 부분129통과 제외·새PG pidfile/프로세스0을 감사했다. 제품·시험을 완화하지 않고 기존 환경을 보존한 별도 회귀 환경에 같은 공식7wheel을 설치했다.

정상 offline 설치 환경과 별도 개발 의존성 연결 환경에서 사용자/채워진 복원/복원 후 차단의 **관련3전체파일 고유49수집/49통과**를 각각 검증했다. 검증98실행/98통과 중 중복49를 제외·각 경고2·동일4483 SHA·설치915파일 대조·제품 src bridge0이다. 별도 도구1004파일/자기 pidfd도 확인했다. 제품/script/TEST 변경0·SQL64/lock/원본11/동결45·보존35DB 유지다. 실제 로컬 API/CLI/worker·새PG와 TEST fake GPU/외부 권위를 구분하며 실제 cluster/GPU 작업0이다.

**전체 회귀는 미완료**이며 이전 소스11,311통과를 현재 전체 수용에 가산하지 않는다. 이번 전체 수집0·기존32,240은 수집 이력이다. **다음:** 보정한 회귀 환경의 잔여 개발 검증·종료 감사, 미해결 host 읽기 범위 해결 뒤 실제 Root/IO·컨테이너/host 복구와 적격 allocation/end/fence → 같은 실행 P1 비영GPU/LWS/지원 다중노드 중앙정산 → 동일P2/P3/RC·최종 전수다. host 조회 거절 재시도/우회·과거 Unknown 전체 해제·관리 이동/선택 기능 추가0이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 관측 handoff 시험 신원 보정 / 관련122 통과

[원인·시험 경계](observation-handoff-keeper-test.md) · [검증](../evidence/observation-handoff-keeper-test-2026-10-30.json). 전체 회귀에서 TEST native ELF의 쓰기 가능한 상위 경로 거절과, 독립 keeper를 관리 child로 함께 세던 오래된 시험 가정을 확인했다. 공개 ELF는 동일 bytes의 새 private `/tmp` 사본으로 검증했고, 제품을 완화하지 않고 시험 함수 하나만 실제 child 신원별 관리6FD/keeper1FD로 보정했다. 기존 단언 표현10개를 유지하고 keeper 종료·FD 격리를 추가 검사했다.

관련4전체파일 **122수집/122실행/122통과**·실패/오류/skip0·경고6·같은4481파일 SHA 전후 동일이다. 보정 전 단독1실패와 전수 중단2회를 보존했다. 이전 소스의 exit0 batch 고유11,311통과는 개발 탐색 이력이며 비정상 batch의 부분204통과는 제외했다. **현재 전체32,240은 수집만·현재 소스 전체 회귀 미완료**다. 제품915/8863·SQL64/lock/원본11/동결45·중앙 회계 경로는 변경하지 않았고 보존35DB접근/실제 cluster·GPU 작업0이다.

**다음 필수:** 남은 회귀의 원인 확인·현재 소스 최종 전수, 구체 host 읽기 범위 해결 뒤 동일915의 실제 Root/IO·컨테이너/host 복구와 적격 allocation/end/fence → 같은 실제 실행 P1 비영GPU/LWS/지원 다중노드 정산 → 동일 설치 P2/P3/RC 수용이다. 이전 privileged 조회 거절을 우회하지 않으며 더 높은 kubeconfig 요청이 아니다. 과거 Unknown 전체 해제·관리 이동·선택 기능을 새 종료 조건으로 추가하지 않는다. 첫 배포판은 미완료다.

## v0.829 후속 이력 — 복구915/8863 offline 공급 / 설치339·Go117 통과

[고정 공급물·시험·실패 이력](settled-recovery-offline-cohort.md) · [검증](../evidence/settled-recovery-offline-cohort-2026-10-30.json). 최신 `7eee0867`의915파일을 wheel7/native6·양 아키텍처 V6·별도 설치자3모듈로 고정했다. 이전914 대비 agent wheel/runtime.toml 2artifact만 달라지고 native6 ELF는 실제 재빌드 뒤 모두 이전 bytes와 같았다. 공개 전달8파일은 backup에 보존했다. 실제 host 설치·Root/GPU/정산 수용은 아니다.

설치된 제품의 관련12전체파일 **고유339수집/339실행/339통과**·실패/오류/skip0·경고15·제품 src bridge0·새PG 종료다. TEST 공유 라이브러리3개 누락의42오류를 보존하고 중앙7전체파일181개를 재시험했으며 중복139를 제외했다. 같은4479 소스·단일 TEST 도구 cohort 아님·Go최상위117통과·byte staging16사례·감사197참조다. 이번 전체 수집/실행0·이전32,240은 collect-only·제품/script/TEST 변경0·SQL64/lock/원본11/동결45 유지·보존35DB접근0이다.

현재 정적 인증/TLS·기존 두 노드 UID/boot/Ready/helper metadata·RBAC는 재확인했다. privileged host 조회는 이전 자동 검토 거절로 미실행·구체 읽기 범위 응답 대기·재시도/우회0이며 더 높은 kubeconfig 요청이 아니다. **다음 필수:** 그 범위 해결 뒤 동일915의 실제 Root/IO·컨테이너/host 복구와 선언한 같은 실제 실행의 적격 P1/비영 GPU·LWS/지원 다중노드 정산 → 동일P2/P3/RC·최종 전체 회귀다. 과거 Unknown 전체 해제를 새 완료 조건으로 삼지 않고 원래 권위 없는 claim은 보존한다. 완료 공급/metadata/관리 이동을 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 정산 완료 orphan 메타데이터 회수 / 관련339 통과

[계약·실패·증거 수준](settled-orphan-metadata-retirement.md) · [검증](../evidence/settled-orphan-metadata-retirement-2026-10-29.json). 기존 원래 claim intent/result가 모두 완료된 경우에만 같은 Owned lease/current/CAS·fresh 중앙 정산 읽기·단회 close/내구 ACK를 재사용한다. 새 claim/회계기·Unknown/Credit/slot 해제는 없다. schema 관측 숫자 변화의 불필요한 거절도 재현·보정했다.

최종 같은4477 SHA·관련12전체파일 **339수집/339실행/339통과(신규40)**·중복/실패/오류/skip0·경고15·새/tmp PG 종료·감사180참조다. **전체32,240은 수집만·전체 실행0**이며 진단383은 가산하지 않는다. 개발915/8863a200은 미공급·기존 TEST/SQL64/lock/원본11/동결45 유지·보존35DB접근0이다. 실제 자기 CPU/SCM/서명 이력·기존 API/새PG와 TEST Root/GPU/graph/중앙 승인 양성을 구분한다.

**다음 필수:** 진행 중/불확실 원래 claim은 기존 CAS·적격 allocation/end/fence로만 복구하고, 실제 Root CLI/IO·컨테이너/host 복구와 필요한 동일 cohort 검증 → 같은P1 비영GPU/LWS/지원 다중노드 정산 → 동일P2/P3/RC·최종 전체 회귀를 수행한다. 이전 privileged host 조회의 자동 검토 거절은 미해결·이번 재시도/우회0이며 높은 kubeconfig 부족 판정이 아니다. 완료 metadata 정리/같은 설치·관리 이동을 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 누적 복구914의 같은 offline cohort 고정

[공급·실패·검증 경계](orphan-recovery-offline-cohort.md) · [검증](../evidence/orphan-recovery-offline-cohort-2026-10-29.json). 완료한 미할당/Owned 구현을 더 확장하지 않고 최신914를 양 아키텍처 V6·현재 설치자3모듈로 고정했다. 기존 공식 offline 설치와 설치 제품의 관련3파일93수집/실행/통과·Go최상위117통과·byte staging16사례를 수행했다. 개인 TEST 도구 경로/긴 socket 임시 경로 실패만 보정하고 제품 gate·회계·Unknown을 유지했다. 이번 제품/script/TEST 변경0·전체 회귀0·감사244참조다.

실제 인증/TLS·metadata/RBAC 조회와 Root/host/GPU 수용을 구분한다. privileged host 조회는 자동 검토 거절로 미실행·구체 범위 응답 대기/우회0이며 높은 kubeconfig 부족 판정이 아니다. 다음은 같은914 실제 Root/진행 중 IO·컨테이너/host 복구·기존 할당 claim/CAS/적격 allocation/end/fence→같은P1 비영GPU/LWS/지원 다중노드→동일P2/P3/고정RC·최종 전수다. 완료 공급/미할당 회수·동일 설치·관리 이동을 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 미할당 orphan 사본 회수 / 관련485 통과

[계약·복구·실패 경계](unissued-orphan-metadata-retirement.md) · [검증](../evidence/unissued-orphan-metadata-retirement-2026-10-29.json). 기존 전체 Owned 정리·현재 권한·S1/native CAS에 미할당 원래 사본의 명시 회수를 연결했다. 원래 owner/anchor pidfd·cgroup end와 서명 이력을 확인하고, 내구 metadata/ACK 유실·fsync 실패 뒤 같은 보관자 마무리를 처리한다. 정상 cgroup unlink가 사본 close를 막던 pin 결함도 보정했다. 할당 시도/Unknown은 보존하고 물리 반환·fence·정산 권한을 만들지 않는다.

관련17파일 **고유485수집/485실행/485통과(신규50)**·491검증 실행/6중복 제외·각4471/4473전후 동일·내구 경로49전체·추가 reader7 재시험·keeper 타입 주석 AST 동일·단일 전체 소스 cohort 아님·새/tmp PG pidfile0·감사177참조다. **전체32,200는 수집만/전체 실행0**·개발914/87d4182c 미공급·실제Root/GPU/클러스터 수용0·보존35DB접근0이다. 자기 user cgroup의 실제 unlink/close와 TEST Root 소유권을 구분하며 보존 자료/SQL64/lock/원본11/동결45를 유지했다.

**다음 필수 개발·시험:** 실제 Root CLI/진행 중 IO·컨테이너/host 복구와 기존 claim/CAS에 연결한 할당 사본 회수·적격 실제 allocation/end/fence → 같은P1 비영GPU/LWS/지원 다중노드 정산 → 동일P2/P3/고정RC·최종 전체 회귀다. 완료한 미할당 회수/앱 정리/SELF·설치·Rancher 이동이나 선택 기능을 반복하지 않으며 첫 배포판 미완료다.


## v0.829 후속 이력 — 새 운영자 SELF와 기존 정리 경로 재사용

[계약](orphan-owned-control.md) · [검증](../evidence/orphan-owned-control-2026-10-29.json). 재시작 운영자의 PID를 임시 driver로 고쳐 넣지 않도록 명시적 `current-self`를 기존 공식 cleanup에 연결했다. 원래 keeper 결속은 거절 전용이며 새 권한 제공자/회계기/정리 journal을 만들지 않는다. 기존 Root/권한·S1/전체 CAS·writer lock·단계별 기록은 유지하고 FD 사본은 정리 성공 뒤에도 보존한다.

관련14전체파일 고유407통과(신규25)·각4466전후 동일/제품·나머지4465동일·기존EOF TEST helper 초기화2줄만 보정하고 영향237 전부 재시험했다. 전체32,150수집/전체 실행0·개발913/80090906 미공급이다. 실제 인증/노드 식별의 읽기 전용 확인을 Root/GPU·배포 수용으로 올리지 않는다. 다음은 독립 metadata retirement/keeper 수명·실제 Root/IO·host 복구·적격 P1→동일P2/P3/RC·최종 전수다. 완료 앱 정리/SELF·선택 기능을 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 보관과 실행·정산 권한의 분리

[계약](original-native-fd-keeper.md) · [검증](../evidence/original-native-fd-keeper-2026-10-29.json). 원래 부모의 FD만 별도 프로세스에 선보관하고, 현재 권한·native 실행·중앙 회계는 기존 경로에 남겼다. 새 보관자는 첫 pair ACK 전 capability를 낮추며 원문/키·source·GPU 호출을 취급하지 않는다. 부모 소실 뒤 새 CLI는 불변 영수증의 원래 보관자 metadata만 읽고 FD나 Root 권위를 채택하지 않는다. 정리 ACK 뒤에도 기존 current/CAS를 재검사한다.

관련15전체파일437통과(신규47)·전체32,125수집/전체 실행0·개발912/8e062188 미공급이다. 현재 권한을 갖춘 원래 orphan 제어·실제 IO/컨테이너/host 복구·적격 backend와 같은P1→동일P2/P3/RC·최종 전수는 남는다. 프로세스 보관을 실제 GPU 수용으로 승격하거나 완료 보관/JSON/중지·선택 기능을 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 FD 보존과 출력용 JSON 분리

[계약](runtime-frontend-metadata-wire.md) · [검증](../evidence/runtime-frontend-metadata-wire-2026-10-29.json). 전체 frame 복구 연결 중 확인한 선행 start 응답 실패를 먼저 고쳤다. live 객체를 문자열 변환/채택하지 않고 전후 current·비권위 요약만 출력하며 원래 FD/Owned/Raw/회계는 유지한다. 관련13전체파일421수집/실행/통과(신규32)·개발911/08157f73 미공급이다. 삭제된 /tmp 원문은 소급 복구하지 않고 이번 환경/증거를 backup·새 실행 용량 예산으로 관리한다.

다음 필수는 원래 FD/전체 producer/frame 소실 독립 보존·제어·실제 IO/host 복구·적격 backend→같은P1 비영 정산/지원 다중노드→동일P2/P3/RC·최종 전수다. 별도 keeper는 아직 제품 연결/수용하지 않았으며 완료 JSON/중지/설치·관리 이동을 반복하지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 종료 요청과 막힌 metadata 작업의 잠금 분리

[계약](original-input-loss-stop.md) · [검증](../evidence/original-input-loss-stop-2026-10-29.json). 같은 입력 FD의 HUP를 읽기 없이 감시하고 기존 원래 pidfd 단회 TERM만 별도 직렬화한다. 새 시작은 차단하되 원래 FD/Unknown·명시 restore·Owned/Raw/회계는 보존한다. 새 keeper/권위/회계기나 강제 native 취소는 없다. 같은4455 SHA·관련12전체파일389수집/실행/통과(신규52)·개발911/75ad2b7c·agent1/script2 미공급이다.

다음은 원래 FD/전체 producer/frame·host 소실의 독립 보존/실제 IO·적격 실제 allocation/end/fence→같은P1 비영 정산/지원 다중노드→동일P2/P3/RC·최종 전수다. 완료 입력 감시/중지·같은 설치·관리 이동을 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — native 생성과 기존 재개방의 조건 분리

[계약](native-journal-existing-store.md) · [검증](../evidence/native-journal-existing-store-2026-10-29.json). S1에서 이미 분리한 생성/복구 원칙을 공통 native 저장소에도 적용했다. 기존 재개방은 lock/DB를 만들거나 모드를 변환하지 않고 원래 pin·signed scope를 검증한다. 이미 commit된 원문과 불확실 응답을 보존하며 새 복구기/권위/회계기를 만들지 않는다. 엄격 raw sidecar/Close/fact/current 및 기존 native 정리는 유지한다.

관련13전체파일589수집/실행/통과(신규21)·같은4451 SHA·감사79참조·예비217 가산0·기존 TEST 변경0이다. 개발911/523b825c 미공급·실제GPU/전수/35DB접근0이다. 다음은 막힌 frame의 입력 소실→기존 pidfd 독립 중지와 원래 FD/전체 frame·host 소실/실제 IO·적격 backend→같은P1 비영 정산/다중노드→동일P2/P3/RC·최종 전수다. 완료 중지/검사/설치·선택 기능을 반복하지 않는다.

## v0.829 후속 이력 — 새 효과와 이미 발행된 기록·원래 정리의 조건 분리

[계약](original-manager-effect-boundary.md) · [검증](../evidence/original-manager-effect-boundary-2026-10-29.json). 기존 pidfd watcher/출판 연결을 재사용해 manager 소실 뒤 신규 기동/admission만 거절한다. 이미 발생한 SELF 배치의 결속·daemon 응답 기록과 기존 stop/close/Owned·Raw에는 생존 조건을 추가하지 않았다. 전환 중 전체 current를 반복하던 초기 거절은 parent-only 검사를 분리하되 전체 custody/peer guard를 유지해 보정했다. 새 guardian/권위/회계기는 없다.

같은4448 SHA·관련13전체파일410수집/실행/통과(신규21)·감사77참조·예비158 가산0·기존 TEST 변경0이다. 개발911/fbce56d3 미공급·실제GPU/전수/새PG/35DB접근0이다. 전체 producer/frame/host 소실의 독립 보존·막힌 IO/불확실 transaction·적격 실제 backend→같은 P1 비영 정산/다중노드→동일P2/P3/RC·최종 전수는 남는다. 완료 검사/운반/중지/설치·선택 기능을 반복하지 않는다.

## v0.829 후속 이력 — 기존 운반 mode의 공식 parent 복구 연결

[계약](original-parent-prefix-route.md) · [검증](../evidence/original-parent-prefix-route-2026-10-29.json). 새 keeper/복구기 대신 같은 원래 port/frame/driver/manager/custodian에 이미 구현한 명시 mode를 연결했다. 기본 wire/Close·원래 FD/S1/현재성/양성 종료/effect·release fact는 유지한다. pending options/늦은 응답을 보존하고 권위 marker 승격을 거절한다. Root actor/PID custody를 다른 프로세스의 객체로 채택하는 우회는 없다.

관련11전체파일403수집/실행/통과(신규35)·같은4445 SHA·감사57참조·진단113 가산0·기존 TEST 변경0이다. 개발911/9ac2d48a 미공급·실제GPU/전체 회귀/35DB접근0이다. 다음은 불확실 transaction·원래 FD/전체 producer/frame 소실·독립 제어/막힌 IO·host 복구와 적격 실제 backend→같은 P1 비영 정산/다중노드→동일P2/P3/RC·최종 전수다. 완료 운반/parent 연결/중지/설치·선택 기능을 반복하지 않는다.

## v0.829 후속 이력 — 기본 Close 복구와 확정 prefix 운반의 조건 분리

[계약](committed-open-prefix-transport.md) · [검증](../evidence/committed-open-prefix-transport-2026-10-29.json). 별도 복구기 대신 기존 read-only raw 복구기의 명시적 mode로 clean 원래 Open/관측만 운반한다. 기본 Close-only·release fact·writer/서명/현재성/ACK·Unknown은 유지하며 Close 없는 결과는 false다. 새 상태/종료/FD/권위/source·회계기는 없다.

관련7전체파일329수집/실행/통과(신규35)·같은4442 SHA·감사56참조·진단117 가산0·기존 TEST 변경0이다. 개발911/b9dd995a 미공급·실제GPU/전체 회귀/35DB접근0이다. 다음은 불확실 native transaction·원래 FD/전체 생산자 소실·독립 제어/막힌 IO·host 복구와 적격 실제 backend→같은 P1 비영 정산/다중노드→동일P2/P3/RC·최종 전수다. 완료 운반/중지/설치/관리 이동·선택 기능을 반복하지 않는다.

## v0.829 후속 이력 — 확정 원문 복사를 막던 추가 기록의 순서 보정

[계약](native-commit-source-copy-order.md) · [검증](../evidence/native-commit-source-copy-order-2026-10-29.json). 기존 commit에 있는 원문을 보존하기 전에 전송용 mirror 쓰기를 요구하던 순서를 보정했다. 같은 `raw.projected`/outbox와 기존 publisher 재개·source CLI를 사용하며 새 guardian/권위/회계기는 없다. 일반 관측의 원래 commit·current/lease/prefix·미복사 원문의 strict native recovery·Unknown은 유지한다.

관련11전체파일489수집/실행/통과(신규20)·같은4439 SHA·감사76참조다. 첫 관련10실패로 무효화된 미복사 TEST fixture를 발견해 source 쓰기 장애로 옮기고 기존 단언·제품 조건 변경 없이 전부 새 고정 소스에서 재시험했다. 진단647실행 가산0·개발911/1194879d 미공급·실제GPU/전체 회귀/35DB접근0이다. 다음은 남은 미복사·원래 FD/생산자 전체 소실·막힌 native IO/host 복구와 실제 적격 backend→같은 P1 비영 정산/다중노드→동일P2/P3/RC·최종 전수다. 완료 기록/중지/설치/관리 이동·선택 기능을 반복하지 않는다.

## v0.829 후속 이력 — 원문 전송과 native 증거 생산의 조건 분리

[계약](retained-source-independent-replay.md) · [검증](../evidence/retained-source-independent-replay-2026-10-29.json). 이미 원래 source outbox에 내구화된 signed row의 전송에는 사라진 native FD/journal을 요구하지 않는다. 기존 source·relay/ACK만 쓰며 미복사 native 원문에는 기존 strict copy 조건을 유지한다. RPC 전후 원래 custody/고정 원문·명시 current 등록을 검증하고 현재성 변경 뒤 ACK 공백을 보정했다. 새 source·관측·정산 권위나 회계기는 없다. 엄격 타입 검사는 canonical main 위임으로 유지했다.

관련10전체파일481수집/실행/통과(신규58)·같은4436 SHA·자기 CPU writer/공식 CLI/로컬 TLS/실제 API·새PG 유실/재시작/철회 수용·감사85참조·개발911/8125e3bb 미공급이다. 전체 회귀/실제GPU/35DB접근0이며 ledger/usage 행 수 검사를 실제 비영 정산으로 올리지 않는다. 다음은 미복사 원문·native FD/생산자 전체 소실·막힌 IO/host 복구 잔여와 적격 실제 backend→같은 실행 P1 비영 정산/다중노드→동일P2/P3/RC·최종 전수다. 완료 재전송/중지/설치/관리 이동·선택 기능을 반복하지 않는다.

## v0.829 후속 이력 — 기존 cutoff를 독립 Owned 정리에 재사용

[계약](owned-original-inventory-cutoff.md) · [검증](../evidence/owned-original-inventory-cutoff-2026-10-29.json). 새 복구기 대신 기존 S1 cutoff와 공식 CLI를 연결했다. 원래 signed 목록·현재 명시 Root/파일 custody·expected snapshot·전체 head/inventory CAS, 정확한 마지막 cutoff successor 재개만 허용한다. 실제 정리는 기존 current 중앙/native 권한·flock/lease·Unknown을 유지한다. 참조 등록 닫기를 물리 반환·재실행 차단·정산 권위로 올리지 않는다.

관련10전체파일 고유235통과(신규23)·수용 실행237(초기 TEST 준비2실패/정확2재시험 통과 보존)·중복 pass0·감사76참조·개발910/b7aee887 미공급이다. 제품/나머지4431 SHA 동일·새/tmp PG 종료·실제 변경/35DB접근/전수0이다. 다음은 native FD/Raw 전체 생산자 소실·막힌 IO/host 복구 잔여와 적격 실제 backend·같은 실행 P1 비영 정산/다중노드→동일P2/P3/RC·최종 전수다. 완료 open 목록 정리/중지/설치/관리 이동·선택 기능을 반복하지 않는다.

## v0.829 후속 이력 — 기존 독립 정리기의 원래 store만 사용

[계약](independent-stop-existing-s1.md) · [검증](../evidence/independent-stop-existing-s1-2026-10-29.json). 새 guardian/정리기 대신 기존 creator/empty-parent CLI를 재사용하고 S1 writer에 existing-only keyword 하나만 연결했다. 거절 전 missing/empty 대체파일을 생성/초기화하던4실패를 보정했으며 현재 Root/PID1·원래 job·empty·pin/snapshot/CAS·Unknown 검사는 유지한다. 실제 CPU 부모 SIGKILL/EOF와 writer 대기·독립 CLI/경쟁/유실을 기존 감시/EOF helper에 연결해 검증했다. Root/native 양성 TEST와 실제 GPU 수용은 구분한다.

관련9전체파일441수집/실행/통과(신규16)·같은4429 SHA·새/tmp PG 종료·감사57참조·개발910/6b17861a 미공급이다. 예비/직전633 가산0·actual GPU/전체 회귀/35DB접근0이다. 다음은 원래 GPU open inventory·native FD/Raw 전체 생산자 소실의 독립 보존/제어·적격 실제 backend·같은 실행 P1 비영 정산/다중노드→동일P2/P3/RC·최종 전수다. 완료 metadata 정리/같은 설치/중지/관리 이동이나 선택 기능을 반복하지 않는다.

## v0.829 후속 이력 — 부분 생성 실패를 기존 정리 조건으로 분리

[계약](partial-original-owned-cleanup.md) · [검증](../evidence/partial-original-owned-cleanup-2026-10-29.json). 새 정리기 대신 기존 joint CPU loop를 공통화하고 원래 S1의 실제 참조에서 CPU만/closed GPU만/공동 정리를 유도한다. 공식 CLI의 명시 승인 현재 actor·권한/lease·서명 journal을 유지하며 새 flag·손상 참조 무시·빈 inventory·없는 pair/end/fact·source/회계기를 만들지 않는다. 원래 frame의 pre-effect RO reader는 ACK 전에 빌려 전달한다. 마지막 느린 S1 이후 권한 공백도 재현·보정했다.

관련20전체파일633수집/실행/통과(신규45)·같은4425 SHA·새/tmp PG 종료·감사106참조·개발910/077cff58+script2 미공급이다. 예비/초기 실패는 가산0·actual GPU/전체 회귀/35DB접근0이다. 다음은 전체 frame/EOF에서 기존 독립 Owned·recorded creator/empty-parent stop·Raw 보존과 막힌 IO 내구 제어를 검증/보완하는 것이며 기존 metadata 정리기를 재구현하지 않는다. 적격 실제 backend·같은 실행 P1 비영 정산/다중노드→동일P2/P3/RC·최종 전수는 유지한다. 완료 중지/설치/관리 이동·선택 기능으로 종료 조건을 늘리지 않는다.

## v0.829 후속 이력 — 생성 조건과 원래 부모의 정리/복구 조건 분리

[계약](native-parent-owned-recovery.md) · [검증](../evidence/native-parent-owned-recovery-2026-10-29.json). 새 Ready/admission을 요구하지 않고 원래 producer의 positive pidfd exit와 기존 S1/FD/서명 자료로 같은 부모의 Owned 정리·원래 source Raw 복구를 연결했다. inventory는 기존 cutoff CAS로만 닫고 actual cleanup에는 기존 현재 권한/native/공동 lease를 유지한다. SQLite existing-only writer는 없는 store를 만들거나 초기화/DDL/migrate하지 않는다. end read 뒤 같은 native head/S1 재대조와 미발행 metadata 정리를 추가했으며 물리 반환·Credit 해제는 아니다.

관련15전체파일516수집/실행/통과(신규64)·같은4421 SHA·새/tmp PG 종료·감사97참조·개발910/9cc074f6+script3 미공급이다. 변경 전 중단/예비·재현은 가산0·actual GPU/전체 회귀/35DB접근0이다. 다음은 원래 pair/CPU reference 전 부분 실패와 전체 부모/host/막힌 IO 독립 복구·적격 실제 backend·같은 실행 P1 비영 정산/다중노드→동일P2/P3/RC·최종 전수다. 새 상태 권위·owner/source·회계기로 단순화하지 않고 완료 중지/설치/관리 이동을 반복하지 않는다.

## v0.829 후속 이력 — 원래 FD 전달을 기존 grant/정리에 연결

[계약](native-parent-fd-publication.md) · [검증](../evidence/native-parent-fd-publication-2026-10-29.json). 기존 manager publication wire·S1/bootstrap/dispatch replay·원래 kernel handles를 재사용해 grant 전에 부모 사본 보존을 확인한다. 새 내부 메시지는 metadata retain/retire뿐이며 새 권위/source/회계기/SQL은 없다. 정상 retire는 기존 중앙/native 심사와 claim CAS/result 뒤에만 연결하고 ACK 유실/자식 종료에는 사본을 유지한다. 관련468수집/실행/통과(신규40)·실제 GPU/전체 회귀0·개발910/1f7b7bcf 미공급이다.

다음은 보존 FD의 기존 Owned 정리·원래 source/raw 복구 연결과 미발행/실패 metadata 정리를 최초 생성 조건에서 분리하는 것이다. 현재 권한·불변 이력·원래 scope/FD를 유지하고 missing Close/fact를 만들지 않는다. 실제 적격 backend·같은 실행 P1 비영GPU/LWS/지원 다중노드→동일P2/P3/고정RC·최종 전수는 그대로다. 실제 변경/35DB 접근0·완료 공급/서비스 중지·관리 이동을 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 필요한 native FD 연결을 위한 최초 사본 보존

[계약](native-deadline-cgroup-fd-custody.md) · [검증](../evidence/native-deadline-cgroup-fd-custody-2026-10-29.json). 불필요한 별도 복구기 대신 기존 CgroupHandle/CPU·GPU anchor 캡처를 보완했다. 최초 열린 cgroup FD의 연속성과 자기 copy 중단 정리를 확보했지만 부모 publication·전체 guardian은 아직 아니다. 관련8전체파일 고유242통과(신규21)·같은4412 SHA다. 최초238통과/Go fixture4오류→같은소스4재실행4통과, 실제 이벤트246/준비오류4 보존·중복 pass0·새/tmp PG 종료·감사94참조다. 제품 gate·원문·중앙 회계는 유지한다.

코드 전 실제 GET8/200·K8s16/exit0에도 Unknown/held180/quota2/2/Ineligible는 그대로다. 개발909/285a7bde 미공급·실제 mutation/host/GPU/35DB접근/전수0이다. 다음은 원래 native anchor/cgroup FD를 원래 S1/member/peer와 대조해 ACK 전 보존·grant 전 연결하고 전체 자식 소실을 시험하는 것이다. 이어 적격 실제 backend·같은 실행 P1/비영GPU/LWS/지원 다중노드→동일P2/P3/고정RC·최종 전수다. v620 준비/완료 공급/서비스 중지나 Rancher 이동을 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 복구 전송의 검사 공백 보정

[원인·계약](allocation-recovery-transport-guard.md) · [검증](../evidence/allocation-recovery-transport-guard-2026-10-29.json). 전체 flush 바깥 검사만 있던 allocation raw 복구에 기존 release의 RPC 전후 guard를 적용했다. 원래 projection/서명/보존 envelope와 existing current·outbox·ACK/중앙 회계만 사용한다. 신규 프로토콜/권위/회계기를 만들지 않았다. 관련242수집/실행/통과(신규25)·새/tmp PG 종료·같은4409 SHA·감사49참조·보존자료 유지다. 초기 제품16재현과 시험 연결/FK2+2실패·예비25는 합산하지 않았다.

개발909/616695aa 미공급·실제 ARM b0b5/중앙317은 이전 이력·이번 실제 재조회/변경/35DB접근/전수0이다. 이 보정은 이미 committed raw의 전송만 보호하며 전체 자식/host 소실·막힌 native IO·실제 allocation/end/fence를 완성하지 않는다. 다음은 그 잔여 구현/실측→같은 실행 P1 source/headACK/current·비영GPU/LWS/지원 다중노드→동일P2/P3/고정RC·최종 전수다. 완료 공급/중지/진단이나 Rancher 이동을 반복하지 않고 새 보정을 후보 공급에 포함한다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 ARM 수용과 전체 소실/물리 증거를 분리

[실제 설치](original-manager-arm-inactive-install.md) · [검증](../evidence/original-manager-arm-inactive-install-2026-10-29.json). 보정 b0b5를 새 prefix에 단회 설치하고 ARM CPU/pidfd17·TEST 복구 정리8·UID 정리 뒤 독립 재개방을 수용했다. 기존 current/Secret/parent guard는 SHA 그대로 재사용했고 새로운 authority·회계기·프로토콜은 없다. 333명령/11driver exit0·기존254 동일 소스 재사용·새pytest/PG/전수/35DB접근0이다.

완료 공급/같은 설치를 반복하지 않는다. 원래 frontend 자식 자체/host 소실·막힌 IO의 원래 S1/FD/Raw 내구 복구·적격 실제 allocation/end/fence와 같은 실행 P1/비영GPU/LWS/지원 다중노드→동일P2/P3/고정RC·최종 전수를 다음 필수로 유지한다. 이번 ARM CPU/Pod 정리를 물리 반환·과거 Unknown 해제·첫 배포판 완료로 바꾸지 않는다. Rancher 이동·선택 기능 확대도 없다.

## v0.829 후속 이력 — 수정 소스와 실제 설치의 경계 유지

[공급](original-manager-lifetime-offline.md) · [검증](../evidence/original-manager-lifetime-offline-2026-10-29.json). 기존 pidfd/stop/drain/retention 보정을 공식 offline909/b0b5에 반영하고 설치 CPU 수명17·복구 정리8·staging 실패/경쟁/재시작16사례를 확인했다. 새 권위·회계기·프로토콜이나 선택 기능은 없다. 초기 출력 위치 오류는 제품 /tmp-only 검사를 유지해 helper 경로만 바로잡았고 성공한 wheel/native 빌드는 반복하지 않았다.

직전254는 동일 소스 재사용·이번 새pytest/PG/전체 회귀0이다. 다음은 기존 승인/현재 신원 대조 후 새 ARM 실제 비활성 설치·재개방/CPU 수명이며, 실제 전체 소실/막힌 IO 내구 복구·적격 allocation/end/fence→같은 실행 P1/비영GPU/LWS/지원 다중노드→동일P2/P3/고정RC·최종 전수는 여전히 필수다. 현재 공급을 GPU/정산 수용으로 올리거나 과거26f4 설치를 새b0b5 수용으로 표시하지 않는다. 실제 변경·35DB접근0·첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 pidfd·기존 중지/보존 경로 재사용

[계약](original-manager-lifetime.md) · [검증](../evidence/original-manager-lifetime-2026-10-29.json). 별도 owner 채택/회계기/프로토콜 대신 이미 전달된 manager process pidfd와 서비스 stop Event를 재사용한다. ACK 뒤 감시 준비를 S1 쓰기 전에 확인하고 기존 drain/실패 retention으로 연결했다. 빈 poll·부분 스레드 종료·감시 오류를 물리 반환/fence로 올리지 않는다. 자식 자체/host 상실·진행 중 native IO의 강제 취소는 미해결이다.

관련254수집/실행/통과(신규18)·초기/예비 가산0·실제 변경/35DB접근/전체 회귀0이다. 개발909/b0b5는 agent2모듈 변경으로 **새 공식 공급이 필요**하며 이전26f4 설치/중앙317 수용과 다르다. 다음은 그 공급·설치 CPU 수명→전체 소실/막힌 IO 내구 복구·적격 실제 backend→같은 실행 P1/비영GPU/LWS/다중노드→동일P2/P3/고정RC·최종 전수다. 완료 EOF·v620 준비·Ollama 중지·Rancher 이동/선택 기능으로 종료 조건을 늘리지 않는다.

## v0.829 후속 이력 — EOF 중지와 미확정 원래 custody 보존을 분리

[계약](original-installer-eof-guardian.md) · [검증](../evidence/original-installer-eof-guardian-2026-10-28.json). 기존 EOF retention은 유지하면서 원래 frontend 단회 stop 요청만 먼저 연결했다. 중지 성공도 GPU 반환/정산이 아니며 실패/중단에는 같은 원래 FD/stack을 보존한다. 기존 stop의 현재 소유/pidfd/단회 검사와 중앙 회계 경로를 재사용하고 새 authority·저널·회계기를 만들지 않는다. 설치자1파일·신규16·관련389수집/실행/통과·초기/예비 가산0·실제 변경/35DB 접근0이다.

반복 공급은 하지 않는다: package909/26f4는 불변이며 새 코드가 필요한 곳은 기존 공식 packet의 embedded 프레임이다. 실제 전송/host 기동0·전체 회귀0이다. 원격 프레임 자체 소실/막힌 in-flight·독립 실제 allocation/end/fence와 같은 실행 P1/비영 정산·다중노드→동일P2/P3/RC·최종 전수를 다음 필수로 유지한다. 단순 EOF/프로세스 종료를 반환 증거로 바꾸거나 v620 준비를 반복하지 않는다.

## v0.829 후속 이력 — 보정 ARM 실제 공급 완료 / 이미 구현한 준비는 반복하지 않음

[실제 설치](raw-recovery-arm-inactive-install.md) · [검증](../evidence/raw-recovery-arm-inactive-install-2026-10-28.json). 현재 공식26f4 ARM 입력을 재빌드하지 않고 기존 승인/현재parent·권한에 맞춰 새 prefix에 단회 설치했다. 설치909/CLI27·독립 재개방2·installed TEST cleanup8·UID 임시2객체 정리·기존40 manifest/중앙5 보존을 수용했다. 명시333명령/11driver exit0·4397 SHA·감사434참조·직전331 재사용/새pytest·PG·전수·35DB접근0이다. GPU/source/Unknown/Credit 변경0이며 이 설치를 실제 정산 수용으로 올리지 않는다.

v620의 발행 전 S1 내구 metadata/checkpoint는 이미 구현돼 있다. 새로 만드는 계획으로 반복하지 않고 **발행 후/관측 준비 중 원래 owner 전체 소실의 guardian/내구 복구·적격 실제 allocation/end/fence**를 다음 필수로 유지한다. 같은 실행 P1 source/S1/Raw/headACK 장애/current·기존 비영GPU/LWS/다중노드→동일P2/P3/RC·최종 전수는 남는다. 완료 공급/진단 반복·Rancher 이동·Unknown 우회·선택 기능 확대 없이 첫 배포판 목표를 유지한다.

## v0.829 후속 이력 — 보정 소스의 실제 공급 범위를 분리

[입력](observation-control-offline-inputs.md) · [검증](../evidence/raw-recovery-offline-inputs-2026-10-28.json). 45efc383의 복구 보정을 새 offline909/26f4c963에 반영하고 새 설치 bytes/TEST8·캡슐 staging 실패/경쟁/재시작으로 검증했다. 같은 소스331은 재사용·새 pytest/새PG/전체 회귀0이며 실제 host/cluster·GPU/원래 source/S1 수용으로 올리지 않는다. 기존 산출물/원문/Unknown을 보존하고 완료 공급 반복 없이 적격 실제 backend·원래 복구/위험 격리·같은 실행 P1/비영GPU/LWS/다중노드→동일P2/P3/RC·최종 전수로 잇는다. Rancher 이동·Unknown 강제 해제·선택 확대는 없다.

## v0.829 후속 이력 — 실패한 복구자의 자기 자원과 원문 권위를 분리

[계약](raw-recovery-interruption-cleanup.md) · [검증](../evidence/raw-recovery-interruption-cleanup-2026-10-28.json). 기존 raw 복구의 생성자 중단/정리 오류가 다음 복구를 막는 잠금 누수를 4모듈/5메서드에서 보정했다. 자신의 FD·connection만 정리하고, 기존 signed 원문/권한/current·headACK·중앙 회계 검사는 유지한다. 정리 성공을 반환 권위로 올리거나 누락 원문을 만들지 않는다. 관련331수집/실행/통과(신규18)·초기/예비 가산0·실제 변경/35DB 접근0이다.

개발909/26f4c963의 공식 공급과 실제 적격 backend/부모 전체 상실 복구·같은 실행 P1/정산·동일P2/P3/RC·최종 전수가 남는다. 기존 5f35f904 공급이나 이전 통과를 새 소스 수용으로 표시하지 않는다. Rancher 이동·Unknown 우회·선택 기능 확대 없이 원래 목표를 유지한다.

## v0.829 후속 이력 — 생성 성공과 취소 대상 수신 조건을 분리

[계약](partial-admission-central-stop.md) · [검증](../evidence/partial-admission-central-stop-2026-10-28.json). 전체 admission 성공 receipt를 중앙 취소의 불필요한 전제조건으로 삼던 설치자 공백을 실제 로컬 API에서 재현하고 보정했다. prepare/group 수신의 조기 내구 기록으로 같은 sequence의 명시적 stop만 연결한다. 현재 권한/CAS/멱등성·중앙 Unissued 취소/Issued Unknown 회계는 그대로다. 별도 회계기·새 권위·과거 자료 소급·owner 재채택은 없다.

중복 없는105+68의 관련173수집/실행/통과(신규18)·초기/예비 가산0·실제 변경/35DB 접근0이다. 실제 P1 barrier는 미해결이지만 이를 이유로 독립적인 필수 복구 공백 수정을 중단하지 않는다. 적격 실제 backend·부모 전체 상실 복구·같은 실행 P1/비영GPU/LWS·다중노드→동일P2/P3/RC·최종 전수는 여전히 필수다. Rancher 이동·완료 공급 반복·Unknown 강제 해제를 선행 조건으로 만들지 않는다.

## v0.829 후속 이력 — 실제 외부 barrier와 구현 진행을 구분

[검증](../evidence/current-recovery-fence-access-2026-10-28.json). 새 API GET8에서도 Unknown/Credit/quota·LWS 부적격이 유지되고, 기존 복구 코드의 적용 범위로는 원래 누락된 signed 원문/live FD를 만들 수 없다. 두 node의 local IPMI interface/device 부재는 확인했지만 외부 BMC/PDU 부재를 추정하지 않는다. 전원/장치/네트워크·자격 탐색이나 변경은 하지 않았다.

같은 barrier가5822c194/b543e6dd/432180e1 동안 유지됐고 독립 reader 보정/새 offline 공급은 마쳤다. 다른 쉬운 합성 검사/공급 반복을 실제 P1 진전으로 대체하지 않는다. 원래 복구 원문 또는 실제 독립 물리 종료/fence·격리 제어 경로가 재개 입력이다. 기존 목표/클러스터 승인 범위를 축소하거나 보호를 낮추지 않으며, 재개 후 적격 backend 구현·실측과 같은 실행 P1/비영 정산·다중노드→동일P2/P3/RC·최종 회귀를 이어야 한다. 이번 제품 변경/새 pytest/새PG0·보존35DB 유지·첫 배포판 미완료다.

## v0.829 후속 이력 — 보정 소스의 공급 누락 해소 / 이미 통과한 관련 회귀 재사용

[검증](../evidence/nvml-required-output-offline-2026-10-28.json). 제품 코드를 다시 바꾸거나 같은481을 반복 실행하지 않고 고정b543e6dd의 wheel7/전체909·양 아키텍처 V6와 별도 FIRST 공개 소스를 공급했다. 실제 설치된 Python bytes/미기입 거절4경우·native6 동일·staging16사례/child18로 산출물을 검증했다. 같은 제품/scripts/TEST SHA의 이전481/1443phase는 재사용임을 명시하고 새 pytest/새PG/전수0으로 기록한다.

이번 로컬 공급은 실제 backend 지원 공백을 해결하지 않으며 host/source/중앙·Rancher/Unknown 변경0이다. OS8.1 기술 미리보기의 미지원 OS7 업그레이드를 즉시 해결책으로 쓰지 않는다. 다음은 적격 실제 생산 경로와 적법한 실행 조건·같은 실행 P1/비영 중앙 정산·다중노드→동일P2/P3/고정RC다. 변경 없는 옛 캡슐이나 추가 선택 진단을 반복 공급하지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 반환 reader의 실제 코드 결함에 집중

[검증](../evidence/nvml-required-memory-output-2026-10-28.json). 같은 outbox/ALL 재조회 대신 생산 reader를 대조해 미기입 memory 출력이 초기0으로 수용되는 결함을 TEST ELF에서 재현했다. 기존 unavailable sentinel/숫자 계약을 재사용하고 FIRST의 보고된 필드 가용성도 확인하도록 보정했다. 실제 empty/비영 readability는 유지하며 새 센서/profile/상태 권위·회계기·fallback을 추가하지 않았다.

관련11전체파일481수집/실행/통과(신규15)·초기4실패/집중10 가산0·실제GPU/새 공급/전수0이다. 개발909/5f35f904와 실제 중앙909/317ef965를 구분한다. 이 보정 자체를 현재 장비의 적격 backend 확보로 표시하지 않는다. 다음 P1-O3/R2 실제 생산 경로·같은 실행 P1-O2/비영 정산·다중노드→동일P2/P3/고정 후보 공급·최종 회귀/RC는 남으며 Unknown/tenant 보호·보존자료 유지·첫 배포판 미완료다.

## v0.829 후속 이력 — 중앙/로컬 원문 부재의 증거 범위 분리

[검증](../evidence/current-source-outbox-readiness-2026-10-28.json)에서 중앙 session/raw0만으로 노드 미전송 원문0을 추정하지 않고 원래 outbox8을 별도 읽기 전용 검사했다. 지정8개 각각 retained/ACK/quarantine0·원래 pin/등록 digest·전후 DB bytes 일치를 확인했다. 전역 원본 부재나 NeverAllocated 증명으로 확대하지 않는다. Spark 등록 boot 불일치는 새 epoch로 과거 Gap을 지울 이유가 아니다.

실행할 자료가 없는 flush·같은 설치/GET 반복은 다음 구현에서 제외한다. P1-O3/R2의 실제 allocation·전체 backing 종료·재실행 차단 backend와 적법한 현재 실행 조건을 먼저 해결하고, 같은 실행의 P1-O2 내구 원문/재전송·비영 중앙 정산→동일P2→P3/RC를 수용한다. 이는 새 gate/회계기가 아니라 기존 필수 계약의 미수용 부분이다. Rancher 이동·GPU reset·Unknown/tenant 예산 우회0이다. 이번 제품/TEST 변경과 새 pytest/새PG0·DB26/host16명령 exit0·DB149 지문 직전 완료와 같음·보존자료 유지·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 중앙 전환 수용 / 같은 회귀 재실행 축소

[전환 결과](observation-snapshot-central-image.md) · [검증](../evidence/observation-snapshot-central-rollout-2026-10-28.json). 완료한 node 공급을 반복하지 않고 공식 공동 CAS5로 실제 중앙4의 설치909·역할/TLS·DB149 전후 보존·GET14를 수용했다. 제품/scripts/TEST 변경0·직전459통과와 bytes 동일을 확인해 재사용했으며 새 pytest/새PG/전체 회귀를 실행했다고 하지 않는다. 최종 RC 소스 고정 뒤 전수는 별도다.

같은 local history를 병렬 읽은 첫 설치 verifier의 잠금 거절은 원격0이며 원래 replay 종료 후 순차 실행했다. 잠금/권한 검사를 낮추거나 새 계획/CAS/Pod를 만들지 않았다. 새 완료 부모를 계승하며 이제 같은 공급/전환 대신 실제 P1 source/S1/Raw/ACK·재시작/current·독립 allocation/end/fence·기존 비영 정산→동일P2→P3/RC를 진행한다. 새 API에서도 Unknown/held/quota·만료 scope/부적격이 유지돼 이 안전 경계를 우회하지 않는다. Rancher 이동·선택 진단 추가·35DB 접근0·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 이미지 공급과 중앙 공동 전환 분리

[계약·결과](observation-snapshot-central-image.md) · [검증](../evidence/observation-snapshot-central-image-2026-10-28.json). Rancher 이동 없이 새909/317ef965 image의 공식 Python3.12.14 검증→기존 승인 TLS import/ref-content→실제 CPU canary→원래 UID 정리를 완료했다. image122·원래 설치/이력은 보존했다. 관련12전체파일459수집/실행/통과·1377phase·초기 소켓/PG 오류와 옛 pass 가산0이며 실제 GPU/정산 수용은 아니다.

공유 release Secret 계약 때문에 API 한 개만 바꾸는 임시 경로를 만들지 않는다. 중앙4는 아직 이전907이고 다음은 기존 완료 부모·queue/읽기 전용 DB149 보호를 갖춘 공식 공동 CAS/설치909/TLS/역할/replay다. 동일 import 반복·불필요한 migration/새 gate/선택 관리 작업은 추가하지 않는다. 실제 P1 독립 증거/중앙 비영 정산→동일P2→P3/고정RC 최종 회귀는 필수로 남는다. Unknown/tenant 예산·Gap 보존·35DB 접근0·첫 배포판 미완료다.

## v0.829 후속 이력 — 변경 소스의 공급 갱신 / 호스트 umask 설치 결함 해결

[검증](../evidence/observation-snapshot-offline-2026-10-28.json). 관측 조회 보정이 포함된 새909/317ef965 wheel7·V6 양 아키텍처를 만들고, 초기 보조 `-I` 검사기의 local helper 의존을 stdlib-only로 제거했다. 격리를 낮추거나 성공한 wheel/native를 다시 만들지 않았다. 이어 발견된 실제 installer의 caller umask077→0700 결함은 새 FD exact chmod로 보정했다. 특정 개발 호스트의 umask를 바꿔 통과시키지 않았다.

최종 관련6파일316수집/실행/통과·948phase·신규5와16별도 손상/경쟁/재시작 사례를 구분한다. 초기311 중310통과/1실패·옛66/311과 전체 전수 이력은 최종 수용에 더하지 않는다. 보정 installer는 capsule payload와 별도로 hash 고정·전달해 선언0755/0600과 실제 파일 모드가 같도록 했다. 원래 입력/부분 실패·키/Raw·SQL64/lock/원본11/동결45는 보존한다. 실제 host/ARM/GPU/정산·RC 수용은 아니며 Rancher 이동은 계속 제외한다. 다음은 실제 P1→동일P2→P3/후보 최종 회귀/RC이며 선택 관리/진단을 새 완료 조건으로 늘리지 않는다.

## v0.829 후속 이력 — 제품 계약과 개발 클러스터 관리 배치 분리

사용자 결정에 따라 Rancher 이동을 취소하고 현 배치를 유지한다. 이전의 CPU 관리 이동 계획/승인 대기·workstation1 유지보수 준비는 현재 필수 경로에서 제외한다. 이는 실제 GPU 독립 증거/회계 보호를 낮추는 결정이 아니며 다른 클러스터에서도 필요한 플랫폼 계약과 특정 개발 환경의 운영 선택을 구분하는 것이다. 실제 배치/전원/저장소 변경은 하지 않았다.

[P1-O2 조회 스냅샷](../evidence/observation-read-snapshot-2026-10-28.json) 보정은 동시 철회/세션 변경 중 서로 다른 커밋 상태를 합성하던 결함에 한정한다. 기존 중앙 snapshot/UoW/권한 retry를 재사용해 목록·원문·assessment를 같은 DB view에 고정하고, 새 요청에서는 철회를 다시 읽는다. SQL/회계기·센서/권위·새 gate/클러스터 종류별 조건을 추가하지 않는다. 관련 실패/경쟁/새 service 재조회·Unknown 보호 결과와 초기 fixture 오류는 검증 기록에 분리한다. 완료한 전수/진단·Rancher 승인 질문을 반복하지 않고 실제 P1→동일P2→P3/RC를 잇는다. 이전31,468은 과거 소스의 결과이며 이번 변경 후 전수 수용은 아니다.

## v0.829 후속 이력 — 동일 소스 전수 검증 / 반복 용량 중단 원인 보완

[최신 결과](status.md) · [전수 검증](../evidence/full-development-regression-2026-10-28.json) · [실제 선행](current-node-cohort.md).

기준477f9cb8 후속은 새 제품 기능이 아닌 순수 local CAS 모형20사례를 수집/실행/통과했다. [검증](../evidence/management-placement-feasibility-2026-10-28.json)의 응답 유실/intent 재시작/전체 spec·UID·generation·RV 경쟁/affinity 원복·digest 유지/재호출 거절을 확인했고 old-looking GET도 자동 재전송 근거가 아니다. 외부 요청/실제 executor/서버 dry-run/변경·제품 pytest0이며 원래 preview11과 구분한다. 옛 transport 패턴은 읽기만 하고 재생하지 않았다. 이로써 독립 로컬 준비를 닫고, 이미 질문한 새 관리 배치 범위 확인 후 actual guard/rollout/접속 검증으로 잇는다. 추가 모형·반복 조회·문서만 누적해 종료를 미루지 않는다.

10월28일13:59 KST [metadata26/exit0](../evidence/management-placement-feasibility-2026-10-28.json)로 관리·저장소의 실제 단일 노드 집중을 확인했다. Rancher4/Ready endpoint 전부와 Longhorn6 engine이 workstation1에 있다. healthy3RW라도 instance-manager PDB0을 우회하지 않는다. 현재 구현/전수 재실행 대신 Rancher 하나의 affinity→CPU workstation2·동일 digest 고정, 직접2필드 안을 준비했다. replica4/기존 전략·node 조건 보존·합성 preview11통과·서버 dry-run/실제 변경/pytest0이다. cache/metrics를 실제 배치/무중단 보장으로 승격하지 않는다. 이전 Spark 승인과 다른 관리 변경 범위를 확인한 뒤 fresh guard/dry-run/CAS/실제 Ready·endpoint·인증 TLS·실패 시 affinity CAS 원복/digest 유지로 진행한다. node/전원·DB/PVC/저장소·GPU·Unknown/Credit·RBAC/Secret 변경은 포함하지 않으며 새 gate/회계/권위를 만들지 않는다. 이 관리 준비와 이후 물리 위험 분리·P1/P2/P3/RC 수용은 구분한다.

10월28일 [원래 자료·전원 사실·영향](../evidence/original-archive-and-node-impact-2026-10-28.json)을 한정 확인했다. 고정 응답20/원래 metadata657은 누락 history를 복구하지 못했으며 전역 부재 증명도 아니다. 사용자 확인은 Spark만 완전 OFF/ON이고 workstation1/과거 release/fence로 확대하지 않는다. 현재 workstation1에는 Rancher4·pilot3 DB/API 등을 포함한 비종료 Pod63/PVC참조6이 있어 전원을 바로 조작하지 않는다. 별도 적격 원본 또는 보존·현재 가용성을 갖춘 구체 물리 위험 분리가 다음이다. 생성 discovery cache69의 상대 경로 오류는 복구 보관·명시 cache-dir로 보정했고 제품 gate/회계/원문을 바꾸지 않았다.

10월28일13:40 KST의 [중앙 GET14](../evidence/actual-central-current-2026-10-28.json)에서 인증 다음 단계를 완료했다. metadata16/exit0·loopback tunnel 종료·영구 변경0이며 Unknown6/held180/exposure blocked·6 quota2/2·만료 Ready5·원래 관측/정산 부적격이 유지된다. cleanup-only UID 복구는 현재 ApiAbsent/기지 UID에 적용되지 않고 물리 반환/예약 해제도 아니다. 허용적 미조회 값을 가정한 로컬 계약 거절은 DB 사실/실제 복구 요청/pytest가 아니다. 아래 중앙 재조회 대기는 당시 이력이며 같은 GET/진단·설치 반복으로 대신하지 않는다.

10월28일13:35 KST의 [새 자격 검증](../evidence/replacement-credential-authentication-2026-10-28.json)에서 같은 endpoint/CA·다른 토큰·기존 principal 인증을 복구했다. 권한4·GET7·기존 namespace/Node/API UID 일치와 Ready를 확인했고 영구 변경/application GET/새 pytest0이다. 신원/권한 review POST와 GET을 구분한다. 옛 Unauthorized 원인은 미확정이지만 더 높은 자격으로 우회한 것이 아니다. 해결된 인증 차단·완료한 전수를 반복하지 않고 기존 GET-only 제품 API의 중앙 현재성 재조회부터 잇는다.

eade442a·4372 SHA에서 고유31,468개/94,404phase·872 exit0묶음의 로컬 검증을 완료했다. 원래 exit0 20,738개와 명시 재개10,730개는 중복0이며, 용량 중단3묶음 전체를 재실행하고 이전 중복13통과를 제외했다. 다른 소스 pass를 승격하지 않았고 단일 무중단 전수 exit0라고 하지 않는다. 전체 수집4회는 본문0·정적5 각 시도·모든 원래 실행 종료·새/tmp PG 잔여0이다.

제품 조건이 아닌 외부 실행기의 Go 파생 캐시 누적이 원인이었다. 공개 Go 작업만 private workspace GOTMPDIR로 분리하고, 큰 캐시 묶음 단독·종료 캐시의 전체 tar/파일 신원 검증·복구 가능한 중복본 제거를 적용했다. 보관기의 실패/경쟁/부분 중단/재시작 합성12검사는 제품 pytest에 더하지 않는다. 원래 중단/기록 부재를 보존하고 용량 기준·current/CAS/권한·원장/Credit·Gap/Unknown 보호는 낮추지 않았다. 새 상태 권위나 회계기·제품 gate는 없다.

완료한 로컬 전수·인증 복구·중앙 GET14를 다시 현재 미완료로 반복하지 않는다. 다음은 원래 allocation/end/fence·전체 backing의 적격 P1-O3/R2 복구 또는 구체 물리 위험 분리·적법한 현재 scope/tenant Credit/quota→원래 source/S1/headACK·실제 비영GPU/LWS/다중노드→동일P2/P3/RC다. 실제 RC/후보 변경 후 검증은 별도로 수행한다. 동일 진단/설치·새 프로젝트·Unknown 임의 해제로 우회하지 않는다. 제품/scripts/TEST·실제 변경/35DB 접근0·SQL64/lock/원본11/동결45/909b0cb 유지·첫 배포판 미완료다.

## v0.829 후속 이력 — 개발 탐색 종료 / 인증과 권한 확대를 분리

[최신 결과](status.md) · [개발 검증](../evidence/development-priority-regression-2026-10-27.json) · [실제 현재성 경계](current-node-cohort.md).

기존24,009개 우선목록을 중복 재시작하지 않고 완료했다. 기준86467d3e·고정4370 SHA·24,009수집/실행/통과·72,027phase·392 exit0·정적5·감사5642참조·원래 작업 종료·정확한 새/tmp PG 잔여0이다. 옛 pass는 순서 결정에만 썼고 최신 통과에 가산0이다. 전체31,468 수집2회를 최종 전수 실행으로 바꾸지 않는다.

실제 재조회는 Unauthorized에서 거절됐다. 추가 RBAC 승인·새 관리자 자격이나 인증 우회가 필요한 것으로 해석하지 않는다. 동일 자격의 별도 확인·마지막 첨부의 server/CA/token 일치를 확인했고 GET/tunnel0이다. 만료/철회/Rancher 측 원인은 아직 미확정이며 이전07:20Z 상태는 이력이다. 유효한 같은 개발 클러스터 자격으로 현재 대상/UID/TLS/권한을 다시 확인하는 것이 다음 실제 단계다.

다음 로컬 작업은 후보 고정 전체31,468 회귀다. 실제 적격 원래 복구/물리 위험 분리·현재 scope/tenant Credit/quota→원래 source/S1/headACK·유실/재전송/재시작/current·실제 비영GPU/LWS/다중노드→동일P2/P3/RC는 그대로 필수다. 모든 역사 Unknown 강제 해제·같은 진단/설치 반복·source/새 프로젝트 우회로 대신하지 않는다. 종료된 공개 ELF/파생 cache만 복구 보관해 반복 용량 중단 위험을 줄였으며 권한 검사·제품 gate·회계 경로는 바꾸지 않았다. 제품/scripts/TEST 변경0·SQL64/lock/원본11/동결45/909b0cb·보존35DB 유지·첫 배포판 미완료다.

## v0.829 후속 이력 — 보호 API 밖의 TEST 조회 보정 / 탐색 우선순위 유지

[결과](status.md) · [계약](exited-client-storage-retention.md) · [검증](../evidence/terminal-cas-concurrency-2026-10-27.json).

전수7,471선택수집·call7,378통과/1실패와 원래178작업 종료를 보존했다. 동시 TEST의 worker별 무보호 head 조회를 사전 단일 head로 바꾸고 stale 선행 거절/정상 원래 owner 단일 Read·Raw2사례를 추가했다. 제품 CAS/권한/회계/게이트를 바꾸지 않는다. 비허용 thread 분기의 같은 helper 누락은 초기 집중5통과/1실패에서 발견해 보정했다.

고정4369 SHA·5전체파일162수집/실행/통과·486phase·3 exit0·정적5다. 집중6/초기5/옛 전수 pass는 가산0이다. 독립31,468 수집2회는 기존 ID·순서 유지/신규2이며 최종 전수는 아니다. 다음은 옛 완료를 일정 순서에만 쓰는24,009개 개발 탐색 우선목록→후보 고정 전수다. 관련162와 옛 완료의 중복81을 명시하며 다른 소스 pass를 최신 수용으로 합산하지 않는다.

실제 적격 P1 선행→원래 source/S1/headACK·실제 비영GPU/LWS/다중노드→동일P2/P3/RC는 그대로다. 완료한 actual64·설치를 반복하거나 source 회전/새 프로젝트/Unknown 임의 해제로 우회하지 않는다. 실제 변경/35DB 접근0·보존자료/909b0cb 유지·첫 배포판 미완료다.

## v0.829 후속 이력 — 잔여 개발 탐색 완료 / 전체 회귀와 실제 P1 분리

[현재 결과](status.md) · [로컬](../evidence/remaining-development-regression-2026-10-27.json) · [실제 GET](../evidence/actual-startup-recheck-2026-10-27.json).

고정4367 SHA·지정5,099수집/실행/통과·15,297phase·80 exit0·원래 실행 모두 종료·새/tmp PG 잔여0이다. 이전 소스13,850개와 별도 CPU 계측의0통과는 가산0이며 전체31,466 실행 수용은 아니다. 계측에서 반복 해시/서명 검증 비용을 확인했지만 권한 검사나 새로운 cache/권위/gate를 추가하지 않았다. 제품/scripts/TEST 변경0이다.

현재성은 별도 실제 GET14/metadata16으로 갱신했다. Unknown6/held180·노출 차단·GPU6범위2/2·만료 scope와 적격 정산 증거 부재가 유지된다. Spark Ready/boot와 API 부재는 물리 반환 권위가 아니다. source 등록·host GPU·전체 DB snapshot을 다시 수용했다고 하지 않는다. 임시 tunnel1 종료·명시 변경 요청0이다.

다음은 변경 없는909/b0cb 제품코드 후보의 전체 회귀를 독립 수행한다. 실제 P1 적격 원래 복구/물리 위험 분리·현재 실행 scope와 tenant Credit/quota 보호→실제 source/S1/headACK·유실/재전송/재시작/current·비영GPU/LWS/다중노드→동일P2/P3/RC는 별도 필수다. 선택 성능 기능·같은 실제 진단/설치나 Unknown 우회로 종료를 미루지 않는다. 보존35DB·SQL64/lock/원본11/동결45 유지·실제 source/회계/설치 변경 요청0·첫 배포판 미완료다.

## v0.829 후속 이력 — 입력은 유지하고 시험 식별자만 축소

[결과](status.md) · [검증](../evidence/bounded-test-identities-2026-10-27.json).

회귀 중 대용량 입력의 자동 표시 ID가 세션 종료 환경 변수까지 커져 `pg_ctl` 실행을 E2BIG로 막았다. 제품 종료/권한 검사를 바꾸거나 실패 사례를 제외하지 않고 TEST11파일의 ID12개만 고쳤다. 새 param 포장만 벗긴 AST가 기준과 같고 입력 크기·본문·fixture·거절 조건은 그대로다. 고정4366 SHA·11전체파일572수집/실행/통과·1716phase·exit0·정적5다. 실제 새/tmp PG를 먼저 시작하고 대용량 사례를 마지막에 둔 별도2개도 통과했으며572에 가산0이다. 최초2개 CPU-only smoke와 감사 오류는 DB 수용으로 올리지 않는다.

전체31,466 독립 수집2회의 고유 ID/순서가 같고 표시 ID12개 외 변경0·최대32,868byte다. 기준60f의 개발 탐색13,850개 완료와 원래 종료/용량 중단2회·마지막teardown1오류를 보존하며 최신 전수 성공으로 재라벨하지 않는다. 파생 Go cache의 검증된 workspace 보관/원래 경로 링크로/tmp 누적을 줄였다. 실제 Raw/DB/키·고정 tool/module/native·동결 자료는 옮기지 않았다. 새 회계기/권위/gate·실제 변경0이다.

다음은 ID 변경을 명시 매핑한 잔여5,099개 개발 탐색과 발견 결함 보정, 후보 고정 뒤 최종 전체 회귀다. 실제 적격 P1 원래 복구/물리 위험 분리·현재 scope→source/S1/headACK·유실/재전송/재시작/current·실제 비영GPU/LWS/지원 다중노드→동일P2/P3/RC는 유지한다. 같은 자기 진단/설치·source 회전/Unknown 우회로 대신하지 않는다. 제품/scripts·SQL64/lock/원본11/동결45·현재909/b0cb·보존35DB 유지·첫 배포판 미완료다.

## v0.829 후속 이력 — 재호출 계약 누락 보정과 회귀 반복 축소

[결과](status.md) · [검증](../evidence/joint-replay-stable-collection-2026-10-27.json).

직전 전체 회귀의 joint TEST 실패는 두 번째 decode를 기대하던 양성2함수의 누락이었다. 기존 공통 helper로 원래 graph 재사용·Raw/저널/이벤트 불변·첫 COMMIT 뒤1회 해석을 확인한다. 제품·권위·회계·gate를 바꾸지 않는다. `*s1*`에 한정하지 않고 전체1030 TEST 모듈의 retain/len2 후보11함수를 확인해 실제2회 기록/실패 주입 기대는 보존했다.

다섯 TEST 파일의 무작위 UUID11개는 입력 값이 아닌 표시 ID만 고정했다. 독립31,466 수집2회의 순서/고유 ID가 일치하고 정규화 AST가 기존과 같다. TEST6파일 변경·신규0·고정4365 SHA·관련8전체파일466수집/실행/통과·1398phase·4 exit0·정적5다. 원래 전수12,566 call통과/1실패·중간96·수집 전 외부 `inspect.py` 이름 충돌 오류는 보존·최종 가산0이다.

다음은 미완료573전체파일/18,949사례의 개발 탐색이다. 이미 완료한 옛 소스의 파일은 우선순위에만 쓰며 최신 전수 통과로 승격하지 않는다. 수정할 때는 원래 실행 종료·같은 소스 관련 실패/경쟁/재시작 검증·커밋을 먼저 완료하고, 최종 후보 전수 수용은 별도로 수행한다. 반복 전수 재시작이나 TEST만 변경한 뒤 동일909 캡슐 재생성으로 종료 시점을 늘리지 않는다. 실제 P1 적격 원래 복구/물리 위험 분리·현재 scope와 원래 source/S1·실제 비영GPU/LWS/다중노드→동일P2/P3/RC는 그대로다. 실제 환경/보존35DB 접근0·보존자료 유지·첫 배포판 미완료다.

## v0.829 후속 이력 — 보정 코드를 실제 읽는 offline 입력 갱신

[공급·검증](observation-control-offline-inputs.md) · [증거](../evidence/recovery-offline-current-inputs-2026-10-27.json).

기존 설치를 현재 코드라고 재라벨하지 않았다. 새909/b0cb wheel7·V6 양 아키텍처와 전체 staging/새 Python 환경의 CLI27/import51/복구help3를 검증했고 native6/의존성/lock을 보존했다. 실패·경쟁·재시작16사례는 별도이며 새 센서/권위/회계/gate는 없다. source4364 고정·6전체파일311수집/실행/통과·933phase·exit0·정적5·감사573참조·제품/TEST 변경0이다. 직전626/옛311과 전체31,466 collect-only를 이번 통과 수에 합산하지 않는다.

다음은 이 current native pair를 입력으로 현재 전체 회귀다. 실제 원래 적격 복구 또는 물리 위험 분리·현재 scope→source/S1/ACK·실제 비영GPU/LWS/다중노드→동일P2/P3/RC 조건은 같다. 실제 설치/관측 반복으로 우회하지 않는다. 새 private/tmp 검증 공개98파일 bytes만 workspace 보관·복구 경로를 남겼고 실제 Raw/키/DB/정규native·동결자료는 옮기지 않았다. 실제 환경/Unknown/Credit/slot·보존35DB 접근0·첫 배포판 미완료다.

## v0.829 후속 이력 — 제품 조건 변경 없는 S1 재호출 시험 보강

[검증](../evidence/s1-retained-graph-regression-2026-10-27.json).

두 번째 decode를 기대하던24개 양성 함수를 기존 원래 graph 재사용 계약에 맞췄다. 공통 TEST helper로 stale/current head 재호출의 원문·저널·센서 이벤트 불변과 모든 graph 객체 동일성을 검사한다. 첫 decode의 COMMIT 이후 순서/정확1회와 기존 권한 철회·외부 graph/Raw 거절·fork·동시 reader·모호한 COMMIT·불변 Gap/정리는 유지한다. fixture/나머지 TEST 함수의 AST 동일·제품/scripts 변경0·신규 센서/회계/권위/gate0이다.

고정4363 SHA·관련29전체파일626수집/실행/통과·1878phase·4 exit0·직접50사례·정적5·감사228참조다. 최초 전수의2실패와 중단, sandbox fixture 준비 실패, 병렬 분할 전 부분 실행은 별도·가산0이다. 전체31,466 수집은 전수 수용이 아니다. 경고는 작업별10/9/10/9이고 dependency deprecation/의도적인 threaded fork 거절 시험에서 나왔다.

다음은 현재 소스의 전체 회귀·공식 offline909/b0cb 검증이다. 이전711233 대비 agent3파일 차이는 앞선 수정이며 새 캡슐/실제 배포는 아직 없다. 실제 P1의 적격 원래 복구/물리 위험 분리·현재 scope와 원래 source/S1·실제 비영GPU/LWS/다중노드→동일P2/P3/RC는 유지한다. 로컬 성공을 실제 수용으로 올리거나 같은 진단/설치·Unknown 우회로 대신하지 않는다. 보존자료/35DB·실제 환경 변경0·첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 local backup 입력 결함 보정

[검증](../evidence/local-backup-optional-password-2026-10-27.json).

새 백업기나 회계기를 만들지 않았다. 기존 exported snapshot/capture 앞에서 password key를 무조건 요구하던 lookup 한 곳만 보정해 기존 Unix socket fixture를 받는다. explicit empty/password는 유지하고 ambient 자격은 복사하지 않는다. 기존 profile=local과 Unix transport·private/O_EXCL staging·capture 실패 뒤 덮어쓰기/재시도 거절을 그대로 검사한다. 실제 pilot TLS 요구나 정상 복구 gate를 완화한 것이 아니다.

고정4362 SHA·관련6전체파일107수집/실행/통과·321phase·exit0·정적5·감사46참조다. 신규3의 동시2·실패 재호출은 사례 안에 포함·예비3/직전918 가산0이다. installed API/CLI/worker와 기존 local-simulated 회계가 채운 실제 새/tmp DB의 dump/restore·재시작을 검사했고, synthetic 외부 권위와 quarantine/disposition의 닫힌 gate를 유지했다. 실제 GPU·provider/RPO/RTO·지원 수용으로 승격하지 않는다.

전체31,466 수집과 최종 전수 성공은 다르다. 다음은 현재 소스/입력의 개발 기준 전체 회귀와 공식 offline 산출물이다. 원래 P1의 적격 증거/물리 위험 분리와 source/S1·실제 GPU/LWS/다중노드→동일P2/P3/RC 선행·완료 조건은 유지한다. 코드/TEST2파일 외 실제 환경 변경0·35DB 접근0·보존자료 유지·첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 복구 경로의 실패와 검증 환경을 분리

[검증](../evidence/release-regression-recovery-2026-10-27.json) · [시험 조건](../handoff/sol-development/05-test-runbook.md).

중앙 회계기를 추가하지 않았다. agent-local journal은 COMMIT 뒤 이미 닫힌 트랜잭션에 ROLLBACK하지 않고 원래 실패를 호출자에게 돌려준다. COMMIT 전 실패/후 응답 상실, 동시 두 번째 작성자 거절, 같은 이력 재개와 명시적 재전달을 새4사례로 검증했다. 자동 재시도·물리 반환/정산 성공 추정은 없다. 실제 pilot 역할 검증 코드의 숫자062 고정은 기존 migration/hash 검증과 공통 release schema 상수로 바꾸고 누락/동일 개수 checksum 변조/추가 이력의 거절·비수정을 새3사례로 확인했다. 이 증거는 새/tmp의 TLS/SCRAM이며 실제 pilot 역할 변경/수용이 아니다.

두 관측 모듈의 import 이름만 분리해 mypy8오류를 해소했다. 정규화 AST 동일·32개 CPU 분기 조합은 새 지원 profile/센서/권위가 아니다. 과거 TEST의 중복 decode 기대를 원래 graph/원문·journal 불변 검사로, 옛 행 길이 기대를 SQL063 추가 serving 대상2열 null+모든 기존 열 보존 검사로 대체했다. drain TEST 객체도 실제 인터페이스·정리 순서를 검사하도록 보강했다.

고정4361 SHA·관련22전체파일918수집/실행/통과·2754phase·exit0·정적5·감사338참조다. 현재 전체31,463 수집은 전수 통과가 아니다. 초기 full 시도의 fixture/캐시/기록기 문제와 실제 코드/TEST 결함, 초기892의888/4 TEST 오류를 별도 보존했다. 현재 결과에 이전 pass를 가산하지 않는다. SQL64/lock/원본11/동결45/보존35DB·실제 Unknown/Credit/slot과 실제 설치/서비스/source는 그대로다.

다음은 이미 재현한 기존 local backup helper의 password 없는 Unix socket 입력과 실제 로컬 installed 회계/복구 여정이다. 실제 P1 선행 차단은 아래 날짜의 기록이며 새 GET으로 갱신한 것이 아니다. 원래 적격 증거/물리 위험 분리 뒤 source boot/epoch/CAS·실제 user/S1·비영GPU/LWS·다중노드와 동일P2/P3/RC·최종 전수를 완료한다. 같은 실제 진단/설치·source 회전 반복이나 Unknown 임의 해제로 대신하지 않는다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 실행 불가 상태에서 기동/회전을 반복하지 않음

[실제 원인·선행 조건](current-node-cohort.md) · [검증](../evidence/actual-startup-current-blockers-2026-10-26.json).

과거 실행 차단을 새 실제 GET24로 재검사했다. Unknown6/held180·exposure blocked·6범위 GPU2/2와 만료 Ready5·기존 group의 적격 중앙 연결 부재가 유지된다. 원래4 source는 중앙 등록과 일치하지만 이전 boot라 현재 host scope가 아니다. 모듈/권한·설치/자기 진단/로컬 전달이 부족해서 계속 실패한다는 판단과 구분한다.

다음 단계는 실제 실행 가능한 scope와 원래 Unknown의 적격 복구 또는 구체 물리 위험 분리다. 이를 얻기 전에는 source/키 회전·scope 만료 갱신·새 owner를 열었다 닫는 시험을 반복하지 않는다. 기존 원장/Credit/Unknown 보호를 임의 해제하거나 새 프로젝트/TEST 서명으로 우회하지 않는다. 조건 확보 뒤 원래 source의 전향적 boot/epoch/CAS·실제 한 frame/S1·중앙 비영GPU/LWS/다중노드→동일P2/P3/RC·최종전수를 완료한다. 고정4359 SHA·감사175참조·제품/TEST/pytest/전수/새PG/35DB 접근·실제 변경0·첫 배포판 미완료다.

## v0.829 후속 이력 — 새 전송기 없이 실제 bytes의 중앙 경로 대조

[기존 실제 결과·후속 경계](client-storage-active-window.md) · [검증](../evidence/client-storage-content-central-2026-10-26.json).

실제 미인증 원문을 운영 source로 재서명하지 않았다. 같은41frame bytes를 TEST S1/신원으로 기존 chunk/outbox/API/새/tmpPG/archive에 대조해68batch·COMMIT 응답 유실·키 없는 재시작·68archive 검증과 비영 Credit hold/원장/예약/quota 불변을 확인했다. 새 source/journal/회계 제품 경로·wire/제품 예외는 없다. TEST 신원은 실제 원래 user/source/S1·물리 반환/fence가 아니다.

외부 임시1수집/실행/통과·고정4358 SHA·감사28참조·새/tmpPG2 종료다. 초기 TEST의 base64/hex 기대 오류1실패는 보존·가산0이며 제품/scripts/저장소 TEST 변경·실제 변경/전수/35DB 접근0이다. 다음은 실제 원래 primary/daemon/첫 Node/user/source/S1의 현재 신원/위임·Raw/archive/headACK·유실/재전송/재시작/current다. 같은 진단·설치 반복/TEST 소급 인증·선택 gate/Unknown 우회 없이 적격 backend·기존 중앙 정산/다중노드→동일P2/P3/RC·최종전수를 유지한다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 센서·기존 해석기로 실제 원래 자식 수용

[실제 단회·잔여](client-storage-active-window.md) · [검증](../evidence/client-storage-observed-child-actual-2026-10-26.json).

새 shared 함수의 공식 ARM711233을 기존 설치 보존/현재parent·권한 대조 후 새 불변 prefix에 단회 설치했다. 자기UID 정리 후 독립 재개방과 승인된 같은64·Root2/16KiB 원래 자식1회를 완료했다. 초기 재개방 오류는 기존 wrapper의 multiline literal 들여쓰기를 로컬 재현/보정해 읽기 전용으로 해결했고 재설치·제품 예외·인가 완화0이다. 부모-only overlay·사후 task 채택·새 sensor/mode/권위/회계 경로는 없다.

응답732633byte를 private/tmp fsync/재읽기한 뒤 기존 decoder로 Root/storage2·Free 진입/반환2를 읽었다. 원격exit0·19.267초·64link/miss0·capture/FD 복귀와 typed firmware0/미인증 source/미해결 전체 backing·end/fence를 함께 기록한다. 진단 성공은 물리/S1/정산 완료가 아니다. 관련14전체파일601수집/실행/통과·각exit0·감사636참조·전체전수/새PG/35DB 접근0이다.

다음은 같은 진단이나 설치 반복이 아니라 실제 원래 user/source/S1의 Raw/archive/headACK·유실/재전송/재시작/current, 적격 전체 backend·기존 중앙 비영GPU/LWS 정산·지원 다중노드→동일P2/P3/RC·최종전수다. 기존 Unknown·Credit·slot을 임의 해제하거나 선택 진단을 새 필수 gate로 올리지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 새 exec가 실제 읽을 wheel을 공식 경로로 공급

[공급·검증·잔여](observation-control-offline-inputs.md) · [검증](../evidence/client-storage-child-offline-2026-10-26.json).

부모-only overlay를 새 exec에 있다고 가정하지 않고 새 shared 함수가 든 공식909 wheel7/V6 양 아키텍처를 생성했다. 동일 native ELF6/고정 dependency31/tool161/upstream1409를 재사용·검증하며 기존 설치/보관본을 고치거나 새 source/회계/권한 조건을 추가하지 않았다. wheel-only 검증과 새 프로세스 설치 함수 import·캡슐 실패/경쟁/재시작16사례를 수행했다.

관련6전체파일311수집/실행/통과·고정4356 SHA·감사428참조다. 최초2 setup 오류는 sandbox IPC 권한 문제로 같은 소스를 재실행했고 초기/과거 결과는 가산0이다. 실제 설치/ARM/GPU/source/DB·전체전수/새PG/35DB 접근0이다. 다음은 현재 승인/대상·영향 대조와 새 ARM prefix 설치/재개방, 실제 원래 자식 관측이다. 선택 진단을 새 필수 gate로 늘리지 않으며 적격 backend/user/source/S1/정산·다중노드→동일P2/P3/RC·최종전수 조건은 유지한다.

## v0.829 후속 이력 — 기존 자식 선택 계약에 실행을 맞춤

[구현·시험·배포 잔여](client-storage-active-window.md) · [검증](../evidence/client-storage-observed-child-2026-10-26.json).

새 센서나 task 채택 예외 대신 arm 이후 원래 실행 자식의 기존 initial-wake/current/held boundary/양성 종료 계약을 사용하도록 고정 workload를 연결했다. 임의 command/provider 포트·부모 BPF/자격 FD 상속은 없으며 기존 저수준 workload/정리 본문을 shared 모듈로 이동해 동일성을 검증했다. 자기 정리는 새 권한 확인에 종속하지 않고, 원래 Raw/거절·source/물리 경계와 중앙 회계는 보존한다.

고정4355 SHA·관련8전체파일290수집/실행/통과(신규40)·870phase·exit0·정적검사·감사47참조다. 최초49/1 TEST cgroup 구성 오류와 중간21/29/38은 보존/가산0·실제 효과/전체전수·새PG/35DB 접근0이다. 새 exec가 부모 overlay를 상속한다고 가정하지 않아 새 shared 함수의 공식 offline 설치물 갱신/CPU 검증이 다음이다. 이는 변경 코드 배포이지 완료된 옛 설치의 동일 반복이나 새 필수 진단 gate가 아니다. 적격 전체 backend·실제 user/source/S1/정산·다중노드→동일P2/P3/RC·최종전수 조건은 그대로며 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 음성 원문으로 진단 실행 구성 보정

[실제 결과·원인·다음 작업](client-storage-active-window.md) · [검증](../evidence/client-storage-active-actual-2026-10-26.json).

승인된 기존64/고정 자기 할당을 Spark에서1회 실행하고 전체 응답을 개발 host private/tmp에 내구 보존했다. 원격exit0/miss0/자기 정리 성공과 의미 decoder 거절을 분리했다. native/task/storage birth0·system-pages generic guard1을 빈 성공으로 덮지 않는다. 현재 관측자 자신에게 workload를 실행시킨 구성과 기존 arm 이후 initial-wake 자식 선택 계약이 맞지 않았다. generic guard의 정확한 내부 분기는 아직 확정하지 않는다.

새 hook/mode/driver/setter·회계/SQL·설치 조건으로 대응하지 않는다. 다음 진단 수정은 기존 원래 실행 자식/current/보유 종료·실패 정리 경로를 재사용하는 것이며 같은 관측자 직접 실행을 반복하지 않는다. 선택 진단을 첫 배포판의 새 필수 gate로 올리지 않는다. 적격 전체 backend·실제 user/source/S1/중앙 정산·다중노드→동일P2/P3/RC·최종전수 조건은 그대로다.

원래 준비물은 보존하고 전송 전 main adapter만 보정했다. 외부 임시39수집/실행/통과·관련6전체파일229수집/실행/통과(신규6)·exit0·감사94참조다. 초기 TEST 기대 오류는 보존/가산0·제품/scripts 변경0·TEST1파일 보강·전수/새PG/35DB 접근0·보존 자료 유지다. 실제1회 뒤 자동 재전송/서비스·DB/Unknown/Credit/slot 변경0·첫 배포판 미완료다.

## v0.829 후속 이력 — 현재 계약에 없는 API를 추가하지 않음

[전체 공개 원본 대조·초기 오류 정정·잔여](nvml-physical-architecture-eligibility.md) · [검증](../evidence/nvml-contract-version-review-2026-10-26.json).

최신 cgroup 한도 API를 조사했으나 현재580 고정 header에는 없고615/고정 main에는 있다. 웹 find 부재와 checker의 잘못된 기대2건은 전체 원본으로 정정·원본/실패를 보존했다. 한도값/새 header가 현재 전체 backing/firmware·지속 fence를 증명하지 않으므로 새 선택 probe/fallback/setter·driver 교체를 추가하지 않는다.

고정4352 repo SHA·공개 원본8개·정적 감사13참조/문서 검증·제품/scripts/tests 변경/pytest/전수/실제 효과/새PG/35DB 접근0·보존 자료 유지다. 다음은 별도 활성 범위 확정/현재 대상·영향 대조→준비된 고정 packet 단회→private/tmp 원문 보존/기존 해석이다. 필수 실제 user/source/S1·적격 backend/중앙 정산·다중노드→동일P2/P3/RC·최종전수는 유지하며 첫 배포판 미완료다.

## v0.829 후속 이력 — 재설치 없이 고정 전달물·내구 원문 인수

[고정 입력·실패 시험·다음 실제 작업](client-storage-active-window.md) · [검증](../evidence/client-storage-active-packet-2026-10-26.json).

완료 actual64/909 설치를 반복하지 않고 공개130,678바이트 단회 입력을 고정했다. 제품2해석기만 메모리 overlay하고 host에 추가 파일을 설치하지 않는 설계다. 개발 host의 원문은 기존 exclusive writer·파일/디렉터리 fsync·전체 재읽기 이후에만 해석한다. 별도 source/journal/회계·물리 권위는 만들지 않는다.

고정4351 repo SHA/10임시 입력·외부 임시 TEST1파일33수집/실행/통과·99phase·원래exit0·정적검사·감사33참조다. 초기23/3 TEST 오류와 직전223은 별도/가산0·제품/scripts/tests 변경0·실제 효과/전수·새PG/35DB 접근0·보존자료 유지다. 다음은 활성 범위 확정/현재 환경·영향 확인→고정 입력 단회→private/tmp 원문 보존/해석이다. 필수 실제 user/source/S1·적격 backend/중앙 정산·다중노드→동일P2/P3/RC·최종전수를 유지하며 선택 센서/권한 조건을 추가하지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 새 센서 없이 기존64 자기 할당 원문 수집

[계약·구현·검증·다음 실제 작업](client-storage-active-window.md) · [검증](../evidence/client-storage-active-window-2026-10-26.json).

이미 완료한 비활성64 검사를 되풀이하지 않고 같은 collector/고정 저수준 ABI의 자기 Root2·16KiB 공유 할당/복제/해제·FD 종료 단회 경로를 구현했다. 새 hook/mode/source/회계/SQL0·재시도0·남은 자기 정리 지속이다. 검토에서 조기 decode를 제거해 호출자가 전체 Raw를 내구 보존한 뒤 기존 decoder를 사용하도록 분리했고 별도 host journal은 만들지 않았다.

고정4349 SHA·6전체파일223수집/실행/통과(신규34)·669phase·원래exit0·정적검사·감사29참조다. 초기192/4 TEST 실패·중간223통과는 보존·가산0이며 최종 전체를 재실행했다. 실제 효과/전수·새PG/35DB 접근0·미배포·보존 자료 유지다. 다음은 활성 범위/current 대조→단회 자기 원문/비공개 보존/해석이며 물리/S1 권위가 아니다. 필수 적격 backend·실제 user/source/정산·다중노드→동일P2/P3/RC·최종전수까지 완료 기준을 유지한다. Unknown 우회·ALL/reset 반복·선택 센서 확장0·첫 배포판 미완료다.

## v0.829 후속 이력 — 추가 센서 없이 기존 원문 안의 파일·close 연결

[구현·검증·잔여](original-root-lineage.md) · [검증](../evidence/root-file-close-links-2026-10-25.json).

새 선택 probe/profile을 더하지 않고 기존 한 Raw의 원래 파일/close 객체를 Root source/OS-info와41 사용자 계보에 연결했다. 복사본/다른 decode·번호/중복을 원래 객체로 채택하지 않으며, private 정리와 파일 반환·firmware/물리 반환을 혼합하지 않는다. 새 권위·회계·SQL·실행/정리 gate는0이다.

고정4346 SHA·12전체파일221수집/실행/통과(신규25)·정적검사·새/tmpPG2/잔여0·감사104참조다. 초기219/2실패는 직전 두 모듈에서도 재현된 TEST 기대값이며 제품 동작을 바꾸지 않고 효과 없는 첫 뷰 재사용 검사로 보강·최종 전부 재실행했다. 실제 metadata8명령/8 exit0은 GPU/exec/source 수용이 아니고 초기 helper 실패는 API 전0·공식 JSON reader 재사용/lock 변경0이다. 실제909·중앙 image 그대로·전체전수0이다.

다음은 실제 원래 source/S1·적격 allocation/backing/firmware/end/fence·중앙 비영GPU/LWS/다중노드→동일P2/P3/RC·최종전수다. 완료 설치/actual64/CAS·ALL/reset 반복·Unknown 우회 없이 첫 배포판 미완료를 유지한다.

## v0.829 후속 이력 — 기존 TLS 실패를 효과 전에 발견

[구현·검증·잔여](observation-primary-frame.md) · [검증](../evidence/observation-tls-preflight-2026-10-25.json).

새 인증서 provider나 더 좁은 CA/수명 조건을 추가하지 않고, 기존 TLS가 실제 요청에서 수행할 검증을 같은 context의 메모리 handshake로 앞당겼다. 잘못된 CA/hostname·만료·용도5건을 listener 전에 거절하며 실제 요청의 current/mTLS 위임은 유지한다. 새 네트워크·자격/source/센서/회계·SQL·정리 gate는0이다. 불완전 staging은 기존 소유권대로 보존하며 timeout/환불/재시도를 만들지 않는다.

같은4344 snapshot·14전체파일377수집/실행/통과(신규15)·정적검사·새/tmpPG2/잔여0·감사49참조다. 초기5실패와 예비5/15통과는 별도 보존·가산0이다. 실제909/중앙 image는 그대로이며 새 actual/전체전수0이다. 다음은 같은 실제 원래 Node/source/S1와 적격 physical backend·중앙 비영GPU/LWS/다중노드→동일P2/P3/RC·최종전수이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 새 guard 없이 기존 완료parent 검증으로909 실제 설치

[실제 설치·검증·미완료](observation-control-arm-inactive-install.md) · [검증](../evidence/observation-control-arm-inactive-install-2026-10-25.json).

기존 `previous/completed/_views`가 현재 worker spec을 이미 반환함을 확인해 새 guard를 만들지 않았다. 최신 완료parent/pin과 검증된909 capsule을 기존 공식 installer에 연결해 실제 Spark 새 불변 prefix 설치/독립 재개방을 수용했다. 기존 승인된 security/mount·원래UID 정리만 사용하고 옛prefix·38manifest·parent/core5를 보존했다. 새 상태 권위/권한/회계·센서/키/GPU/DB·서비스/중앙 전환0이다.

같은4341 SHA·6전체파일311수집/실행/통과·실제371명령/371 exit0·driver12 exit0·감사477참조·새PG0/잔여0이다. 최초 TMPDIR 오기는 pytest 생성 전 실패로 별도 보존했다. 제품/scripts/TEST/SQL/lock 수정0이며 declaration을 실제 Node/physical 권위로 올리지 않는다. 다음은 완료909 설치를 반복하지 않은 실제 원래 Node/user/source/S1과 적격 exact580 physical composite·중앙 비영GPU/LWS/다중노드→동일P2/P3/RC·최종전수이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 변경된909 코드만 새 공식 offline 입력에 결속

[공급·검증·미완료](observation-control-offline-inputs.md) · [검증](../evidence/observation-control-offline-inputs-2026-10-25.json).

완료907 설치를 반복하거나 기존 prefix를 수정하지 않고, 이후 agent18개 변경을909 새 wheel7/양 아키텍처 V6 캡슐에 결속했다. native6 ELF bytes/고정 dependency31·도구161/upstream1409는 동일하며 새 installer/센서/권위·회계·SQL·호스트 변경은0이다. 같은 wheel의 CLI smoke를 캡슐 준비에서 중복 실행/보고하지 않았다.

같은4339 SHA·6전체파일311수집/실행/통과·캡슐 복사본16사례(child18) 별도·감사427참조다. 최초 helper의 기존 pin 중복 생성 실패는 보존하고 새 helper에서 pin 대조로 보정했다. 실제 cluster/ARM/host 설치/GPU/source/DB/중앙 image·전수0이며 제품/scripts/TEST 수정0·새PG0/잔여0이다. 다음은 현재 완료parent/desired view 검증 경로→909 실제 Spark 새 prefix 설치·동일 Node/user/source/S1과 적격 exact580 physical composite·중앙 비영GPU/LWS/다중노드→동일P2/P3/RC·최종전수이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 같은 첫 Node의 해시를 기존 제어 경로에서 조회

[구현·검증·미완료](observation-original-binding.md) · [검증](../evidence/observation-original-binding-2026-10-25.json).

별도 discovery/전달기 대신 기존 mTLS·현재 state 위임·원래 primary/pipe를 재사용해, 추측한 target/custody 해시 없이 기존 관측 명령을 호출한다. selector/FD 채택·새 listener/자격 발급/source/센서/회계/SQL·정리 gate는0이다. 공개 해시는 권위가 아니며 매 후속 명령에서 원래 graph/current를 다시 검사한다.

제품5/TEST2 변경·같은4337 SHA·13전체파일362수집/실행/통과(신규43)·정적검사·새/tmpPG2/잔여0·감사56참조다. 중간의 불투명 종료 응답1실패는 보존하고 제품 timeout을 넓히지 않은 명시 유실/완료/Planned 재조회 계약으로 검증했다. 로컬 Raw/ACK 양성·root/host/GPU 인가는 TEST·실제 metadata/권한8조회/8 exit0·exec/GPU/DB/설치/전수0·미배포다. 다음 필수는 갱신 공식 설치물의 실제 같은 Node/user/source/S1과 적격 exact580 physical composite·중앙 비영GPU/LWS/다중노드→동일P2/P3/RC·최종전수이며 완료 actual64/동일공급/반입/CAS·ALL/reset 반복으로 대체하지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 primary/pipe로 관측 입력과 명령 연결

[구현·검증·미완료](observation-primary-frame.md) · [검증](../evidence/observation-primary-frame-2026-10-25.json).

별도 runner/전달기를 만들지 않고 공식 private bootstrap 입력·tmpfs writer/custody·원래 pipe와 기존 TLS/Node 제어기를 재사용했다. 선택 입력일 때 loopback 임시 포트만 열며 종료 원문/중앙 전송 두 명령·전후 current·같은 pending 응답을 유지한다. 새 외부 endpoint 선택/키 발급/source/센서/회계/SQL·Ready/자격 정리 gate는0이다.

제품4/TEST3 변경·같은4334 SHA·12전체파일319수집/실행/통과(신규34)·정적검사·새/tmpPG2/잔여0·감사52참조다. 중간 AST 기대값1실패는 별도 보존·가산0이다. 로컬 TLS/Node/S1/API/ACK 양성·root/host/GPU 인가는 TEST·완전 root frame/실제 cluster/설치·전수0·미배포다. 다음 필수는 갱신 공식 설치물의 실제 primary/daemon/Node/user/source/S1과 적격 exact580 physical composite·중앙 비영GPU/LWS/다중노드→동일P2/P3/RC·최종전수다. 완료 actual64/공급/반입/CAS·ALL/reset 반복으로 대체하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 공식 설치의 관측 FD 전달과 정리 경쟁 보정

[구현·검증·미완료](observation-installer-handoff.md) · [검증](../evidence/observation-installer-handoff-2026-10-25.json).

기존 first-start preflight/custody와 gated child를 재사용해 동일 listener duplicate/TLS를 전달한다. spawn 중 close가 FD를 버리던 경쟁을 재현하고 기존 start/stop lock을 정리에도 사용했다. 새 상태/권위·Ready/자격 정리 gate·listener 생성/키 발급/source/센서/회계/SQL은0이다. 관측 TLS 경로만 중복 보존을 막고 기존 custody/current와 파일 정체성은 유지한다.

제품3/TEST1 변경·같은4331 SHA·10전체파일304수집/실행/통과(신규13)·정적검사·새/tmpPG1/잔여0·감사58참조다. 초기 TEST 기대값2실패·이전303통과·실제 경쟁1실패는 보존·최종 가산0이다. 실제 로컬 gated child metadata·Native/host 진입 음성이며 실제 cluster/source/설치·전수0·미배포다. 다음 필수는 실제 primary 입력 공급·원래 daemon/Node/user/source/S1과 적격 exact580 physical composite·중앙 비영GPU/LWS/다중노드→동일P2/P3/RC·최종전수다. 완료 actual64/공급/반입/CAS·ALL/reset 반복으로 대체하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 daemon 수명과 관측 제어 연결

[구현·검증·미완료](observation-daemon-lifetime.md) · [검증](../evidence/observation-daemon-lifetime-2026-10-25.json).

기존 실행의 선택 private 입력과 첫 Create Node에 상속 listener/TLS를 연결했다. 인증서 DER/CRI actor를 혼동하지 않고 원래 pre-Create 중앙 reader/remote/current를 재사용하며 main 정상/실패/finally에서 관측 accepted 작업부터 drain한다. 새 listener 생성/자격/source/센서/회계/SQL·state/Delete gate 없이 기존 경로를 유지한다.

제품5/TEST1 변경·같은4328 SHA·13전체파일350수집/실행/통과(신규26)·정적검사·새/tmpPG2/잔여0·감사82참조다. 초기 nonblocking 결함과 TEST 중첩 reader 실패를 보존하고 보정했다. 긍정 host/GPU/controller scope·main host 포트는 TEST·실제 cluster/source/listener/설치·전수0·미배포다. 다음 필수는 공식 FD handoff/TLS 입력과 실제 원래 daemon/Node/user/source/S1·적격 exact580 physical composite·중앙 비영GPU/LWS/다중노드→동일P2/P3/RC·최종전수다. 완료 actual64/공급/반입/CAS·ALL/reset 반복으로 대체하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 scheduler 재사용과 원래 관측 제어 drain

[구현·검증·미완료](observation-control-owner.md) · [검증](../evidence/observation-control-owner-2026-10-25.json).

별도 accept/drain 상태기를 만들지 않고 기존 `_ListenerOwner` scheduler/registry를 재사용했다. 원래 TCP listener의 duplicate와 같은 service/server/Node/TLS/인가만 사용하고 stop은 새 수락을 막되 accepted 작업은 취소하지 않는다. 새 bind/listen/자격/센서/회계·정리 전제조건은 없다. idle에 creator/journal 잠금을 더하지 않으며 매 요청 current와 잠금 밖 전송을 유지한다.

제품3/TEST2 변경·같은4324 SHA·8전체파일210수집/실행/통과(신규16)·초기실패0·정적검사 통과·새/tmpPG2/잔여0다. 실제 metadata8읽기/8 exit0·같은 신원/boot·세 node Ready이며 실제 exec/GPU/DB/source/listener/설치·전수0·미배포다. 다음은 같은 실제 설치의 원래 listener/TLS/current-peer·main daemon lifecycle·첫 Node/user/source/S1과 적격 exact580 physical composite·중앙 비영GPU/LWS/다중노드→동일P2/P3/RC·최종전수다. TEST graph/drain을 물리로 승격하거나 완료 actual64/공급/반입/CAS·ALL/reset 반복으로 대체하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 첫 Create의 원래 Node와 관측 제어 결속

[구현·검증·미완료](service-observation-control.md) · [검증](../evidence/service-observation-control-2026-10-25.json).

원래 GPU 서비스가 보존한 첫 Create graph/Node만 기존 controller에 연결한다. 요청 경로/CID로 새 provider/holder를 발견·채택하지 않고 인가 전후 같은 graph/current를 재검사한다. 수집·전송 두 명령만 허용하며 새 listener/자격/센서/회계기·정리 전제조건은 없다. service/execution mutex 대신 기존 creator→journal 순서와 잠금 밖 전송을 유지한다.

제품1/TEST3 변경·같은4319 SHA·6전체파일146수집/실행/통과(신규14)·정적검사 통과·새/tmpPG2/잔여0다. 초기 Go setup20오류/call13통과를 보존하고 캐시 지정 뒤 전체 재실행했다. 긍정 host/service graph는 TEST·실제 cluster/GPU/source/listener/설치·전수0·미배포다. 다음 필수는 같은 실제 설치의 원래 서비스 accept/scheduler·TLS/current-peer·첫 Node/user/source/S1과 적격 exact580 physical composite·중앙 비영GPU/LWS/다중노드→동일P2/P3/RC·최종전수다. 완료 actual64/공급/반입/CAS·ALL/reset 반복으로 대체하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 관측 전송의 인증 제어 연결

[구현·검증·미완료](observation-controller-delivery.md) · [검증](../evidence/observation-controller-delivery-2026-10-25.json).

원래 actor의 내부 relay.flush를 기존 private controller 명령으로 연결했다. 새 source/센서/회계기나 정리 전제조건 대신 같은 outbox/headACK/archive를 재사용하고 중앙 전송 중 원래 잠금을 해제했다. 전후 graph/current·현재 peer 인가를 재검사하며 ACK/Hot·ArchiveVerified·물리 반환을 구분한다. 원문·자격은 응답하지 않고 권위 flag는 모두 false다.

제품2/TEST1 변경·같은4316 SHA·6전체파일158수집/실행/통과(신규29)·정적검사 통과·새/tmpPG2/잔여0다. 초기 TEST 정리5오류·archive 기대값1실패/옛129통과는 별도 보존했다. 로컬 mTLS/S1/API·archive intent/verify/export·keyless/비영 hold 불변이며 실제 cluster/GPU/source/listener/설치·전수0·미배포다. 다음 필수는 같은 실제 daemon/controller/user/source/S1과 적격 exact580 physical composite·중앙 비영GPU/LWS/다중노드→동일P2/P3/RC·최종전수다. 완료 actual64/공급/반입/CAS·ALL/reset 반복으로 대체하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 private controller의 명시 종료 관측

[구현·검증·미완료](exited-history-controller.md) · [검증](../evidence/exited-history-controller-2026-10-25.json).

내부 원래 actor 함수에만 있던 mode41 종료 수집을 기존 인증 controller 명령으로 연결했다. 새 provider/센서/회계기 대신 원래 source/S1·Planned End/Cleanup·bound outbox를 사용한다. metadata→journal 잠금 순서를 고치고 미기록 End/Gap/ScopeLost 승격을 막았다. 원문/자격은 응답하지 않고 모든 권위 flag는 false이며 state/Delete에 새 필수 조건을 더하지 않았다.

제품3/TEST3 변경·같은4313 SHA·5전체파일+선택2의130수집/실행/통과(신규30)·초기 TEST 기대값 실패 보존·정적검사 통과다. 실제 로컬 mTLS/S1·API/archive/headACK·keyless/비영 hold 불변이고 실제 cluster/GPU/source/listener/설치·전수0·제품 미배포다. 실제 원래 daemon/controller/user 수용과 적격 exact580 physical composite·중앙 비영GPU/LWS/다중노드→동일P2/P3/RC·최종전수는 남는다. 완료 actual64/공급/설치/CAS·ALL/reset을 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 생성/live와 명시 종료 관측의 조건 분리

[구현·검증·남은 조건](exited-client-storage-retention.md) · [검증](../evidence/exited-client-storage-retention-2026-10-25.json).

기존 mode41의 최초 종료 관측이 사용자 init의 live 검사를 요구하던 누락을 보완했다. 원래 pidfd의 양성 Exited와 같은 cgroup/cut/current를 사용하는 명시 경로이며 일반 live/Create/Start는 그대로다. 소멸/404·진단·ACK를 물리 반환/정산 권위로 바꾸지 않고 새 센서/mode/회계기를 추가하지 않았다. 같은 S1/Raw·archive/headACK·재시작과 ScopeLost/소유 FD 정리를 유지한다.

제품3/TEST3 변경·8전체파일205실행203통과/2 TEST fork 준비 실패·제품 SHA 동일 TEST 함수1개 보정 뒤 최종17수집/실행/통과·정적검사 통과다. 서로 다른 TEST 소스를 최신 전체205통과로 합산하지 않는다. 실제 cluster/GPU/source/DB/설치·전환·전체전수0이며 제품은 미배포다.

다음은 같은 P1-O3/R2의 실제 source/S1/current·명시 종료 원문과 적격 exact580 allocation/backing/firmware/end/fence, 기존 중앙 비영GPU/LWS·다중노드→동일P2/P3/RC·최종전수다. 생성 조건을 종료/복구에 잘못 강제하는 결함만 분리하며 physical gate·Unknown/Credit/slot을 완화하지 않는다. 완료 actual64/공급/설치/CAS·ALL/reset을 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 전체 backing alias의 저장소 수명 연결

[구현·검증·남은 조건](client-storage-backing-links.md) · [검증](../evidence/client-storage-backing-links-2026-10-25.json).

기존 전체 backing 참조와 같은 Raw의 원래 Root/저장소를 연결해 foreign·pre-cut alias의 미완료 상태를 유지한다. 새 probe/mode/권위/회계기는 없다. 제품2/TEST2 변경·7전체파일183수집/실행/통과(신규33)·Raw COMMIT 뒤 Gap/복구·정적검사 통과다. 실제metadata14/14 exit0은 환경 읽기일 뿐 GPU/source/DB/설치·정산 수용이 아니며 제품은 미배포다.

다음 P1-O3/R2는 원래 실제 user/source/S1/current와 exact580 allocation/backing/firmware/end/fence의 적격 composite다. 이 링크나 free-return을 physical로 올리지 않고 새 선택 수집기를 늘리지 않는다. 기존 중앙 비영GPU/LWS·지원 다중노드→같은P2/P3/RC/최종전수는 필수 잔여이며 첫 배포판 미완료다.

## v0.829 후속 이력 — release source 자격 전 inventory 검사

[구현·시험·남은 조건](release-source-inventory-readiness.md) · [검증](../evidence/release-source-inventory-readiness-2026-10-25.json).

기존 필수 inventory 조회를 source 세 자격 열기 앞으로 옮겨 지원 불가·현재성 상실을 일찍 거절한다. 새 조건/권위/회계기는 없고 비영 관측 허용·원래 claim 보존·Close/physical의 새 조회는 유지한다. 제품1/TEST2 변경·8전체파일309수집/실행/통과(신규34)·초기 실패 보존·정적검사 통과다. 실제 cluster/GPU/source/설치/전환·전체전수0이며 직전907 배포본은 변경하지 않았다.

다음 P1-O3/R2는 적격 exact580 backend와 원래 실제 source/S1/Raw/headACK/current·재시작 수용이다. 완료 probe/공급/설치/CAS·ALL/reset 반복으로 대체하지 않는다. 기존 중앙 비영GPU/LWS·지원 다중노드→동일P2/P3/RC/최종전수는 필수 잔여다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 최신907 중앙4개 CAS·DB149 보존 수용 / 실제 source·GPU 잔여

[실제 전환·보존·새 current·다음 개발/시험](storage41-central-runtime-rollout.md) · [검증](../evidence/storage41-central-runtime-rollout-2026-10-25.json).

공식 prepare-live→dry-run→공용 Secret1+기존 Deployment4 CAS5→Ready/replay로 **실제 중앙4개를907/76e777a8로 전환**했다. 새Pod4/실행7·init7의 정확ID/restart0·새4역할 자기DSN/PID1·API TLS1.3 health2·설치51모듈/전체907SHA/41frame 선언/FD복귀를 수용했다. 실제DB149 객체의 전후 snapshot·테이블/sequence·원장·Credit·Unknown/graph·역할·명령 fingerprint는 동일하고 전환전 대기명령0이다. migrate/bootstrap/GRANT·source/키/GPU/host/RBAC 변경0이다.

새 current parent는 /tmp/gp-storage-rollout.2UZi4Sng/live-plan/plan.private.json, plan fdfa7ba3…681ed44/head810f4fa8…c8ddb4다. 옛64cea37b/3771f9d5는 보존 이력이지 새live current guard가 아니다. 최초apply의 Readyfalse를 완료로 추정하지 않고 같은전환을관측해 공식Ready를기록했으며 replay 추가CAS0이다. 기존Deployment UID·OIDC·비release/reader 자격·옛parent 보존이다.

같은4301 SHA·5전체파일 **324수집/324실행/324통과**·972phase·원래exit0·경고2·초기실패0이다. 실제943명령/943 exit0·감사1042참조·새/tmpPG fixture1/잔여pidfile0·제품/scripts/tests/SQL/lock 변경0·전체전수0·원본11/동결45/보존35DB·역사Raw/Gap/Unknown/Credit/slot 보존이다. 정상전환/역할·CPU 선언을 실제GPU/정산·전체P2/RC로 올리지 않는다.

**다음 P1-O3/R2:** 완료한 최신907 공급/ARM설치/반입/CPU/CAS/DB보존/actual64를 반복하지 않고 새current로 같은 실제 user/source/epoch/holder 실행 전 S1/Raw/archive/headACK/유실·재전송·재시작/current와 적격 exact580 allocation/backing/end/fence를 닫는다. 기존 중앙 실제 비영GPU/LWS·지원 다중노드→같은P2 공식여정/복구→고정P3/RC 최종전수는 필수 잔여이며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신907 중앙 node 반입·CPU 수용 / 당시 실제 중앙 CAS·GPU 여정 잔여

[실제 반입·보존·실패 이력·다음 개발/시험](storage41-central-node-import.md) · [검증](../evidence/storage41-central-node-import-2026-10-25.json).

같은4299 source/907의 준비된 이미지76e777a8을 기존 승인 TLS·공식 secure-import journal로 workstation1에 반입했다. 다운로드1회/내구ACK·원래server exit0·같은import Pod Succeeded·node ref/content·정확 CPU canary image ID/marker/Succeeded/exit0/restart0을 수용하고 원래UID5개를 정리·부재 확인했다. 기존 중앙4개/DB/OIDC/parent/reader/shared Secret·node신원은 전후 같다. **중앙 실행은 여전히 기존9b591ea4이며 Secret/Deployment CAS0**·GPU/source/DB쓰기/새권한/host설정0이다.

관련8전체파일 **351수집/351실행/351통과**·1053phase·원래exit0·경고2다. 최초 제한환경의subject읽기1실패는 journal생성 전 실패로 보존하고 같은attempt로 허용환경에서 최초생성했다. 반입후 자기파일조회1거절도 별도 기록·재전송0이다. metadata/역할257기록/256 exit0/1 exit1·감사453참조·옛370/485/496·제품/scripts/tests/SQL/lock 변경0·새PG/전체전수0·원본11/동결45/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2 중앙 단계:** 완료한 ARM설치/반입/CPU/actual64를 반복하지 않고 같은 공식prepare-live→dry-run→Secret1+Deployment4 CAS→정확 실행ID/Ready/멱등 완료·실제DB 전후 fingerprint/원장·Credit·Unknown·역할 보존을 수용한다. 적격 exact580 physical backend·같은 실제 user/source/S1/Raw/headACK/재시작/current·비영GPU/LWS/지원 다중노드→같은P2/P3·고정RC 최종전수는 그대로 필수다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신907 Spark 비활성 설치·ARM import51 수용 / 당시 실제 GPU·중앙 여정 잔여

[실제 설치·보존·실패 이력·다음 개발/시험](storage41-arm-inactive-install.md) · [검증](../evidence/storage41-arm-inactive-install-2026-10-25.json).

기존 V6 전달/새경로 설치 승인과 installer/native/의존성 동일·공개 변경23을 대조해 최신907을 Spark 새 불변prefix에 **단회 비활성 설치**했다. CLI27·설치된 import51/41frame 선언·전체907/46파일 SHA·ARM CPU 점검·FD복귀와 UID 정리 뒤 같은inode14823489를 수용했다. 기존37manifest/152parent항목·중앙5 Deployment/parent/Secret은 보존했다. 자기 임시Pod/정책만 UID조건으로 삭제·부재 확인했으며 daemon·capture/arm/GPU/source/DB·중앙롤아웃0이다.

같은4297 SHA·6전체파일 최종 **311수집/311실행/311통과**·933phase·원래exit0·경고2다. 최초 캐시 환경/소켓 제약의30실패·279통과·setup오류2, 준비 KeyError와 별도 readback1실패를 보존·가산0이다. 임시 시험/읽기 보조 코드만 보정했으며 제품/scripts/tests/SQL/lock 변경0·실제389명령/388 exit0/1 exit1·감사485참조·옛370/742/71·SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2:** 최신907 ARM 비활성 설치와 actual64는 완료했으므로 반복하지 않는다. 적격 exact580 physical backend의 완전 allocation/backing/end/fence, 같은 실제 user/source/S1/Raw/archive/headACK/유실·재전송·재시작/current 및 필요한 중앙907 전환의 CAS/데이터·역할 보존을 수용한다. 기존 중앙 실제 비영GPU/LWS·지원 다중노드→같은P2 공식 여정/복구→고정P3/RC 최종전수는 필수 잔여다. 이번 설치 component를 전체P2·물리/정산 권위로 올리지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — Spark 실제 비활성64 단회 통과 / 당시 P1 물리 backend·사용자 수용 잔여

[Spark 실제 단회 검증·실패 이력·다음 개발/시험](client-storage-actual64.md) · [검증](../evidence/client-storage-actual64-2026-10-25.json).

승인된 최신23모듈의 고정 원문으로 사전 읽기1회와 **새 비활성64link1회가 실제 Spark에서 통과**했다. 전후 subject/namespace·node/helper UID/boot/spec/image/권한·기존897 설치물 보존,64 ID/tag·miss0·비활성 guard·자기 전체 FD303개 정리/원래 집합 복귀를 확인했다. 총32명령/32 exit0·원격 exec2이며 arm/표본/GPU/source/DB/설치·노드 변경0이다. synthetic scope이며 물리/정산 권위가 아니다.

관련10전체파일 최종 **375수집/375실행/375통과**·1125phase·원래exit0·경고2다. 최초 기록기 Path.open 모킹 충돌은286 call 통과 뒤 INTERNALERROR/exit1이었다. 임시 기록기만 고쳐 새 전체 실행했으며 초기/이전 결과는 가산0·실제 Spark 반복0이다. 제품/scripts/tests/SQL/lock 변경0·같은4295 SHA·감사71참조·옛77/63·동결45/원본11/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2:** 비활성64 항목은 완료했으므로 반복하지 않는다. 최신907 공식 실제 설치와 같은 실제 user/source/S1/Raw/archive/headACK/응답 유실·재전송·재시작/current, 특히 아직 해결되지 않은 적격 exact580 physical backend의 완전 allocation/backing/end/fence를 닫고 기존 중앙 비영GPU/LWS·지원 다중노드→같은P2/P3/고정 RC 최종전수로 간다. 추가 선택 hook 확장·NVML ALL/reset 반복으로 미루지 않는다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신907·23모듈 전달물 보정 / 당시 실제64 범위 확인 대기

[현재 읽기·고정 전달물·로컬 검증·필요한 실제 범위](client-storage-current-packet-approval.md) · [검증](../evidence/client-storage-current-packet-2026-10-24.json).

읽기7명령은 exit0이며 현재 subject/namespace3·Spark UID/boot/Ready·helper UID/spec/image/재시작3이 동결 시점과 같다. K8s상 Ready이며 GPU/host/prefix 재검증은 아니다. 옛 transport는 b21d3b12/906/15 agent-only를 강제해 최신 코드에서 실행 불가였다. 이를 보존하고 현재907의 정확한 공개23파일 allowlist로 로컬 전달물만 보정했다. host 차이는 수량/폐쇄 목록뿐이고 동일 finder AST·qualifier는 그대로다. **새 전송·원격 exec·probe/GPU/source/DB 작업0**이다.

새 고정 wire는 preflight208688byte/SHA a9f758fd…391b3d8, qualify208686byte/SHA 5a36f916…cfd3a5이며 전체 SHA·23파일·목적지는 연결 문서에 있다. 검증 구간45초는 앞뒤 hash/import/readback을 포함한 전체 exec wall 상한이 아니다. 실제 기존897 wheel을 새 /tmp에 설치하고 동일 finder+23 overlay의 새 독자4개에서 정상2회/기대 거절2회를 검증·설치897과 FD집합을 보존했다. 이는 source/S1/physical 권위가 아니다.

같은4293 SHA·10전체파일 **375수집/375실행/375통과**·1125phase·원래exit0·경고2다. 최초 CPU 누락 wire의 ImportError 분류 오류는 TEST helper만 보정했고 초기2/이전311·562는 가산0이다. 제품/scripts/TEST/SQL/lock 변경0·새PG/전수/Ruff/mypy0·감사77참조·옛63/동결45/원본11/35DB·Unknown/Credit/slot 보존이다.

**다음 필수 실제 단계:** 위 최신23 두 전달물의 동일 helper root-memory 전달·unarmed64 단회 범위 확인→승인된 원문 그대로 최신 current/UID/boot/exec 권한·source907/code/hash/prefix 검사→사전 읽기 성공 시 새64/miss/map-ID/소유 FD 복귀다. 62 승인이나 옛15 packet을 확대·우회하지 않는다. 독립 로컬 S1/TLS/최신 공급·이번 준비를 완료했지만 실제 단계 승인은 미수신이다. 실제 user/source/S1/headACK/재시작/current·적격 완전 allocation/backing/end/fence·중앙 비영GPU/다중노드→같은P2/P3/고정 RC 최종전수는 필수 잔여이며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 진단41 최신 V6·중앙 archive 공급 / 관련311 통과

[공식 공급·실제 artifact 실패/경쟁/재시작·다음 개발/시험](release-storage-offline-supply.md) · [검증](../evidence/release-storage-offline-supply-2026-10-24.json).

같은907 payload의 AMD64/ARM64 native pair·V6 캡슐2개·중앙 image archive를 준비했다. native6 ELF와 native 입력38개는 이전과 동일하며 전체 Python 입력만 최신으로 결속했다. wheel7·정확 image ID는 동일 source bytes를 검증해 재사용했다. AMD 새 offline 환경의 CLI27/import51/복구help3/pip check와 두 캡슐의 manifest1/artifact45·전체907을 수용했다. **개발 호스트 공급 준비이며 실제 host 설치/ARM 실행/GPU/source 권위/RC 수용은 아니다.**

제품/scripts/TEST/SQL/lock 변경0·같은4291 SHA·6전체파일 **311수집/311실행/311통과**·933phase·원래exit0이다. 최초311의309통과/소켓 경로 setup오류2는 짧은 새/tmp fixture에서 전체 재실행해 해결·가산0이다. 별도 실제 캡슐 복사본16사례/새 child18개는 바이트 staging2·예상 거절16이며 pytest 수에 합산하지 않는다. 경쟁·완료/partial 재시작 미채택·pin/내부 변조/잘림 거절·원래46파일 보존을 확인했다. 감사370참조·직전321·SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2 실제 단계:** 정확한 pending 공개 전달물/목적지 승인 경계→새 current/UID/boot/권한·영향 읽기→새64 단회 link/miss/map-ID/FD 복귀다. 현재907 공식 실제 공급/설치·같은 실제 user/source/S1/Raw/headACK/재전송/재시작/current·적격 독립 GSP/backing/end/fence·기존 중앙 비영GPU/다중노드→같은P2/P3/고정 RC 최종전수는 필수 잔여다. 거절된 원격 전달을 설치로 우회하거나 옛897/동결 packet을 최신 수용으로 올리지 않는다. 이번 실제 cluster/BPF/GPU/DB·새PG/전체 전수·완료62/notrace4/reset 반복0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 진단41 공식 설치 선언·offline907·로컬 이미지 / 관련562 통과

[구현·실제 설치/이미지·실패 이력·다음 개발/시험](release-storage-diagnostic-install.md) · [검증](../evidence/release-storage-diagnostic-install-2026-10-24.json).

현재 공식 필수 import를42→51로 확장하고 명시41 mode/profile/v4 window·frame/무권위 선언을 실제 설치 코드에서 검사한다. 과거 schema062의39 import·생성 probe 전체 bytes/출력 계약과 기존 패키지/의존성/전체 payload 검사는 보존했다. 새 source/회계기/권위 경로는 없으며 등록된 개발 profile을 실제 source/GPU 권위로 올리지 않는다.

제품2모듈/scripts1/TEST8 변경·같은4289 SHA·10전체파일 **562수집/562실행/562통과(신규114)**·1686phase·원래exit0·정적4통과다. 새 wheel7/고정 의존31의 실제 offline 환경에서 CLI27/import51/복구help3/pip check·전체907 설치 바이트·cold 독자 정상→변조 거절→복구를 검증했다. 같은907 로컬 후보 image도 network none/nonroot/read-only/cap-drop/host mount0에서 공식 검사를 통과했고 기존 image42개는 보존했다. 실제 클러스터/ARM/GPU/source/DB/노드 설치·RC 승격/전수0이다.

초기 KINDS 검사1실패와 AST 추가 범위2실패·예비114/2는 보존·최종 가산0이다. 제품2모듈 mypy는 통과했으나 scripts의 기존 no-redef2개는 기준점에도 동일 재현됐으며 통과로 보고하지 않는다. 감사321참조·이전63/51/97/42참조·SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2 공급 준비:** 최신907 payload로 기존 native pair/V6 manifest·AMD/ARM 캡슐·중앙 archive를 결속하고 공식 offline/설치 실패·재시작을 검증한다. 별도 정확한 승인 범위의 실제64 단회 link/miss/map-ID/FD 복귀와 같은 실제 user/source/S1/Raw/headACK/current/재시작·적격 독립 GSP/backing/end/fence·기존 중앙 비영GPU/다중노드→같은P2/P3/고정 RC 최종전수는 필수 잔여다. 옛897 설치/동결 packet을 최신 전체 release로 올리지 않으며 거절된 원격 재시도·완료62/notrace4/reset 반복0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 같은 사용자41 S1의 TLS relay 종료·복구 / 관련22 통과

[계약·로컬 복구·초기 반례·다음 개발/시험](client-storage-tls-recovery.md) · [검증](../evidence/client-storage-tls-recovery-2026-10-24.json).

같은 held-user41 S1의 원래 Root/child mapping/storage graph에서 실제 로컬 TLS relay를 중간 Raw의 중앙 COMMIT 뒤 SIGKILL하고 새 keyless 공식 CLI2개의 경쟁·복구를 수용했다. source 철회401·잘못된 CA pin·archive 원문 유실503/동일 원문 복구를 직접/actor 두 경로8사례로 검증했다. Raw/서명·원래 S1·중앙 receipt·비영 Credit/예약/quota/원장은 보존했다. **native/OCI/GPU/source 입력은 TEST이며 실제 pilot·센서/GPU 재시작·물리/정산 권위는 아니다.**

TEST3파일만 변경·제품/scripts/SQL/lock 변경0이다. 같은4285 SHA·3전체파일 **22수집/22실행/22통과(신규8)**·66phase·두 원래exit0·정적3통과·새/tmpPG 정상 종료/잔여0이다. 초기2의1통과/1실패는 기본 ACK 전달 CLI에 archive read-back 옵션을 빠뜨린 TEST 준비 오류였다. 제품 기본값을 바꾸지 않고 첫 relay부터 기존 `--verify-archives`를 명시해 수정 확인1과 최종22를 분리했다. 초기/예비1·이전497은 합산0이고 과거 ACK를 현재 archive 원문/권위로 올리지 않는다. 동결 감사63/51/97참조·원본11/동결45/35DB·Unknown/Credit/slot 보존·실제 원격/BPF/GPU/source/설치·완료62/notrace4/reset 반복0이다.

**다음 P1-O3/R2 공급 준비:** 현재 공식 driver 중심42 import probe에서 빠진 새 storage/history/사용자 구간의 설치 import·명시41 profile/mode/frame/무권위 검사를 최신 경로에 결속하고 schema062 과거 계약은 보존한다. 새 offline wheel-only/정확 payload 검증→별도 정확한 승인 범위의 실제64 단회 link/miss/FD 복귀·최신 공식 공급·같은 실제 user/source/S1/Raw/headACK/재시작/current·qualified 독립 GSP/backing/end/fence·기존 중앙 비영GPU/다중노드→같은P2/P3/고정 RC 최종전수는 필수 잔여다. 동결 packet은 최신 전체 release 증거가 아니며 첫 배포판은 미완료다.

## v0.829 후속 이력 — 진단41의 같은 actor·사용자 구간 / 관련497 통과

[계약·로컬 검증·실패 이력·다음 개발/시험](client-storage-user-window.md) · [검증](../evidence/client-storage-user-window-2026-10-24.json).

명시41 진단 프로파일을 기존 같은 actor·Raw COMMIT 뒤 동일 Root/typed-retain·원래 held-user cut·공식 VMA/mapping ABI 사전 검사에 연결했다. 새 user view는 원래 선택된 Root의 저장소 행/누락만 유지하며 기존 current/CAS·멱등성·불변 Raw/Gap·소유 정리를 재사용한다. 기존32 profile/19 window 매핑·wire bytes·옛 v1 payload 의미는 보존했다. **개발 소스의 진단 연결이며 실제 source/GPU/물리·정산 수용은 아니다.**

수정 뒤 같은4282 SHA·19전체파일 **497수집/497실행/497통과(신규76)**·1491phase·두 원래exit0·정적4통과다. 새/tmpPG 정상 teardown/잔여0이다. 최초31의13통과/18setup오류와 Create 뒤 binding을 시도한 TEST 준비 오류2사례의 두 실행 실패, 예비31/80/61/444/2는 보존·합산0이다. 제품 검사를 풀지 않고 binding 순서를 수정해 전체 관련을 다시 수용했다. 앞 동결 감사63/전달 감사51참조도 보존·재검증했고 실제 원격 재시도0이다. 동결 packet은 최신 wire/profile/actor 전체 release 증거가 아니다.

**다음 P1-O3/R2:** 같은 사용자41 S1의 TLS 중간 Raw COMMIT 뒤 실제 relay 종료·새 keyless CLI 경쟁/철회·archive 복구 연속 시험, 별도 정확한 승인 범위의 단회 실제64/miss/map-ID/자기 FD 복귀→최신 공식 공급·같은 실제 user/source/S1/Raw/headACK/재시작/current·qualified 독립 GSP/backing/end/fence·기존 중앙 비영GPU/다중노드다. 동일P2/P3/고정 RC 최종전수는 필수 잔여다. SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 보존·실제 cluster/BPF/GPU/source/설치·완료62/notrace4/reset 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 진단41의 기존 S1·중앙 전달 / 관련265 통과

[계약·로컬 검증·다음 개발/시험](client-storage-s1-delivery.md) · [검증](../evidence/client-storage-s1-delivery-2026-10-24.json).

기존 공용 진단 계약1모듈에 명시41 frame/361104byte·getter 뒤 free2를 포함한64link를 추가했다. 기존 source/S1/CAS·Raw COMMIT·publisher/outbox·API·archive/headACK를 재사용하고 같은 원문·서명·Root parse·응답 유실·재전송·current 철회·비영 Credit 불변을 로컬로 검증했다. **live capture profile/actor·CLI는 활성화하지 않았으며 실제 source/GPU/물리·정산 수용은 아니다.**

동일4278 SHA·14전체파일 **265수집/265실행/265통과(신규41)**·795phase·JUnit534.703초·원래exit0·경고3·정적4통과다. 새/tmpPG 정상 teardown/잔여0·기존34 mode bytes/검사 결과 동일이다. 제한 환경 최초34의16통과/18setup오류와 예비35/2/5·이전 수는 보존·합산0이다. 원격15-module packet/component bytes·이전 감사63참조는 보존했고 승인 미수신/실제 전달0이다. 그 동결 packet에는 이번 wire가 없으므로 최신 전체 release 증거로 승격하지 않는다.

**다음 P1-O3/R2:** closed41 profile/actor/typed-retain·같은 held-user/current/CAS/Root·실패·재시작 로컬 구현, 별도 승인 범위의 단회 실제64/miss/소유 정리→최신 wire 공식 공급·같은 실제 source/S1/Raw/headACK/복구·qualified GSP/독립 backing/end/fence·중앙 비영GPU/다중노드다. 동일P2/P3/최종전수/RC 유지·SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 보존·62/notrace4/reset/원격작업0·첫 배포판 미완료다.

## v0.829 후속 이력 — 비활성64 고정 검증 함수 / 관련375 통과·실제 장착0

[구현·검증·전달 승인 경계·다음 작업](client-storage-inactive-qualification.md) · [검증](../evidence/client-storage-inactive-qualification-2026-10-24.json).

새 고정 내부 함수는 실제 같은39/storage 수집기를1회 열고64link metadata/native arm0·miss·FD 복귀를 검사·정리하며 arm/sample/GPU/source/DB를 호출하지 않는다. 같은4271 SHA·10전체파일 **375수집/375실행/375통과(신규34)**·1125phase·JUnit21.614초·원래exit0·정적4통과다. 예비33/34·직전868은 합산0이며 실제 로컬 cold process도 이전 양성 metadata를 scope/권한으로 채택하지 못한다.

같은 Spark/helper/UID/boot/kernel/driver의 읽기 확인16명령은 통과했다. 최초 sandbox subject 조회1실패를 포함한 실제 기록은18명령/17 exit0/1 exit1이다. **새15모듈을 원격 root 메모리에 전달하는 단계는 전체 payload/목적지의 명시 승인 확인 부족으로 자동 검토가 프로세스 생성 전 거절**했다. 우회/재시도·원격 코드 전달/새 장착0이며 기존62 단회 승인을 확대하지 않았다. 상세 문서의173473/173471byte 두 전달물과 SHA/동일 helper·45초·무설치/비활성 경계를 고정했다.

**다음 P1-O3/R2:** 정확한 전달물/목적지 승인→새 current/같은 코드·사전 읽기→새64 단회 비활성 link/miss/자기 정리·FD 복귀다. 같은 실제 source/S1/Raw/archive/headACK/재시작/current·deferred GSP/독립 backing/end/fence·기존 중앙 비영GPU/다중노드·동일P2/P3/최종전수/RC는 필수 잔여다. 보존35DB/SQL64/lock/원본11/동결45/역사 Raw/Unknown·Credit·slot 유지·새PG/설치/62/notrace4/reset 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 같은39의 저장소 collector·명시41 해석 / 관련868 통과

[계약·로컬 검증·다음 개발/시험](rm-client-storage-collector.md) · [검증](../evidence/rm-client-storage-collector-2026-10-24.json).

같은 원래39의 native에 저장소6 map/free2와 단일 getter의 opt-in binding을 연결하고 명시 로컬41 frame/같은 Root parse를 구현했다. owner/map-ID/current/seal/read-once·부분 실패/역순 정리·fork/thread·새 인스턴스 미채택·누락/세대 interval을 시험했다. 소유 정리는 권한 상실 뒤에도 가능하다. 저장소 관측이며 source/S1/physical/정산 권위는 아니다.

동일4267 SHA·27전체파일 **868수집/868실행/868통과(신규110)**·2604phase·JUnit189.215초·원래exit0·정적4통과다. 초기 TEST 필드명32setup오류/정리 기대1실패·예비/조기 감사는 보존·합산0이다. 이번 새 실제 cluster/BPF/GPU/source/DB/설치·새PG·전수0이며 SQL64/lock/원본11/동결45/35DB·원래 prefix/중앙·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2:** 같은 current/승인·추가 free2 영향 대조→새 경로 실제 비활성 link/miss/자기 정리→전향적 같은 사용자/source/S1/Raw/archive/headACK/재전송·재시작/current·deferred GSP/독립 backing/end/fence·기존 중앙 비영GPU/다중노드다. 동일P2/P3/최종전수/RC는 필수 잔여이며 완료62/notrace4/reset 반복·Unknown/옛 Gap 우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 양성 저장소 세대 CAS·불변 이력 / 관련675 통과

[계약·검증·다음 개발/시험](rm-client-storage-generations.md) · [검증](../evidence/rm-client-storage-generations-2026-10-24.json).

긍정 birth/free-return·원래 신원/이전 행·현재성/세대 CAS로 정상 주소 재사용을 허용하고 private/public 이력을 불변 보존했다. 진행 중/Gap/경쟁 패배·stale return은 새 세대를 완료하지 못하며 full RM/GSP/physical·회계 권위는 없다. 동일4259 SHA·20전체파일675수집/실행/통과(신규28)·2025phase·원래exit0·정적4통과·예비53/81/보조1 합산0이다. 같은 Spark map13/program6 실제 비장착 verifier/FD19 복귀·16명령exit0이며 실제 장착/source/DB/설치/62/notrace4/reset/전수0이다. 다음은 소유39의6-map collector/명시 frame·같은 Root parse/실패·정리·재시작·현재성→비활성 actual link/miss/정리→적격 source/S1/headACK/current·deferred GSP/독립 backing/end/fence·중앙 비영GPU/다중노드·동일P2/P3/최종전수/RC다. Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 getter→client 저장소 수명 producer / 관련647 통과

[계약·검증·다음 개발/시험](rm-client-storage-carrier.md) · [검증](../evidence/rm-client-storage-carrier-2026-10-24.json).

기존 getter 동일 callback의 원래 신원을 OS free entry/return에 결속하는 비장착 producer를 구현했다. 기본 getter4 bytes 보존·sticky 신원/중첩/CAS/누락 유지이며 저장소 반환을 full tree/ref/GSP/physical 권위로 올리지 않는다. 동일4256 SHA·19전체파일647수집/실행/통과(신규53)·1941phase·원래exit0·정적4통과·초기34 실패/예비34·83 합산0이다. 같은 Spark의 map12/program6 실제 비장착 verifier/FD18 복귀·16명령exit0이며 실제 장착/사용자/source/DB/설치/62/notrace4/reset/전수0이다. 다음은 정상 storage 세대 재사용 CAS/불변 이력·경쟁→소유39 collector/새 명시 계약·비활성 actual link/miss/정리→적격 source/S1/headACK/current·deferred GSP/독립 backing/end/fence·중앙 비영GPU/다중노드→동일P2/P3/최종전수/RC다. Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — perf notrace 실제 원인 확인·생성 전 거절 보정 / 관련558 통과

[실제 실패·보정·다음 개발/시험](rm-client-retirement-perf-policy.md) · [검증](../evidence/rm-client-retirement-perf-policy-2026-10-24.json).

새4 등록은 perf EINVAL22/link0으로 중단·자기 FD10 정리·잔존 probe0이다. 현재 config/거절 메시지로 perf notrace 보호를 확인했고 직전 ftrace 판단의 누락을 고정 config SHA·생성 전 거절로 보정했다. 동일4252 SHA·17전체파일558수집/실행/통과(신규26)·1674phase·원래exit0·정적4통과·예비/과거 합산0이다. 실제90/89 exit0/1 read-only helper 실패는 별도 보존하며 등록/physical 수용이 아니다. 다음은 같은4 재시도 대신 기존 OS carrier7/공개 compiled callsite의 같은 client generation·target deferred free/GSP producer와 실패/경쟁/재사용/누락→적격 source/S1/Raw/headACK/current·독립 backing/end/fence·기존 중앙 비영GPU/다중노드→동일P2/P3/최종전수/RC다. 보호 해제/새 회계기/Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 ARM C16·비장착4 verifier 수용 / 관련532 통과

[범위·사전조건 보정·다음 개발/시험](rm-client-retirement-arm-qualification.md) · [검증](../evidence/rm-client-retirement-arm-qualification-2026-10-24.json).

같은 Spark/helper/current의 공개 ARM C16·양성0/음성3×1, 비장착 map9/program4 실제 verifier·소유 FD13 복귀와 제품 사전조건4함수를 수용했다. ftrace 목록만으로 kprobe 불가능을 판단하던 가정은 새 closed 경로에서 고정 build·정확한 symbol/blacklist 검사로 바꾸고 다른 profile은 보존했다. 실제4link 등록/표본/GPU/source/DB 수용은 아니다. 동일4250 SHA·17전체파일532수집/실행/통과(신규32)·1596phase·원래exit0·정적4통과·예비/과거 합산0이다. 실제 기록82/81 exit0/1 exit1·설치/62/전수0이며 다음은 새4link 단회 비활성 등록/miss/정리→같은 실제42 source/S1/headACK·target GSP/독립 backing/end/fence·중앙 비영GPU/다중노드→동일P2/P3/최종전수/RC다. Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 같은 native seal의39+3 진단 수집기 / 관련500 통과

[구현·실제 경계·다음 개발/시험](rm-client-retirement-collector.md) · [검증](../evidence/rm-client-retirement-collector-2026-10-24.json).

기존39를 유지한 진단42 collector/해석2모듈과 원래34 내부 helper를 연결했다. 소유 map/FD·단회 읽기/부분 실패/fork/thread·같은 Root 객체를 고정하며 실제 S1/source/physical 활성화는 아니다. 동일4246 SHA·16전체파일500수집/실행/통과(신규86)·1500phase·원래exit0·정적4통과다. 최초 수집 오류2/실행0·예비82/129·C 보조 alias 오류는 보존·합산0이며 공개9파일/native LP6414조건은 ARM 수용이 아니다. 새 실제 BPF/GPU/cluster/DB·공급/설치/62/전수0이다. 다음 P1-O3/R2는 parameter ARM/compiled 적격성·새4지점 실제 비활성 verifier/소유 정리→전향42 S1/Raw/headACK/current·target GSP/독립 backing/end/fence·중앙 비영GPU/다중노드→동일P2/P3/최종전수/RC다. Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 client 신원의 지연 worker 수집 bytecode / 관련540 통과

[구현·검증 경계·다음 개발/시험](rm-client-retirement-bytecode.md) · [검증](../evidence/rm-client-retirement-bytecode-2026-10-24.json).

비장착 생성기1모듈은 원래 Root 요청·generation/server/client를 지연 worker의 free 시도까지 결속하고 중첩·범위 밖 키 재사용·입력 변화·두 status를 보존한다. 동일4240 SHA의14전체파일540수집/실행/통과(신규72)·1620phase·원래exit0·정적4통과다. 초기 실패/58/67/535는 보존·합산0이며 최종은 요청 resource 대조5사례 보강 뒤 다시 실행했다. 실제 ABI/verifier/collector·source/S1/42frame 수용·새 cluster/GPU/DB/설치/62/전수0이다. 다음 P1-O3/R2는 소유 map/FD·단회 읽기 collector 실패/재시작·기존39+3 전향적 source/headACK·target GSP·독립 backing/end/fence·비영GPU 중앙 정산/다중노드→동일P2/P3/최종전수/RC다. Unknown/옛 Gap 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 클라이언트별 지연 정리 해석 후보 / 관련154 통과

[구현·증거 수준·다음 개발/시험](rm-client-retirement-candidate.md) · [검증](../evidence/rm-client-retirement-candidate-2026-10-24.json).

로컬 후보1모듈은 원래 Root와 client birth/free의 세 요청 flag·두 status·누락/중첩을 구분하며 전체 트리 호출0도 반환 권위로 쓰지 않는다. 같은4236 SHA의6전체파일154수집/실행/통과(신규43)·462phase·원래exit0·정적4통과다. 예비42 합산0·실제 producer/S1·새 cluster/GPU/DB·공급/설치/62/전수0이다. 다음 P1-O3/R2는 원래 server/client 생성 신원→지연 worker의 target free/GSP producer·실패/경쟁/재사용·기존39 VMA/context 보존·실제 source/S1/headACK/복구·적격 독립 backing/end/fence·중앙 비영GPU 정산/다중노드다. 동일P2→P3/최종전수/RC·첫 배포판은 미완료이며 Unknown/옛 Gap을 우회하지 않는다.

## v0.829 후속 이력 — prefix 현재성의 동시 격리 재검사 / 관련238종 최종 통과

[결함·보정·검증 수준·다음 개발/시험](observation-prefix-current-quarantine.md) · [검증](../evidence/observation-prefix-current-quarantine-2026-10-24.json).

공유 prefix 현재성 함수가 중앙 조회 중 다른 relay의 내구 격리를 놓치는 경쟁8건을 로컬로 재현하고, 마지막 quarantine/원문/ACK/tail을 하나의 새 읽기 snapshot으로 재확인하도록 제품1모듈을 보정했다. 원격 I/O 중 lock0·로컬 원문/ACK/회계 쓰기0·상위 publisher 재검사는 유지한다. 실제 pilot 실행 허용 사고나 독립 physical/fence 수용으로 주장하지 않는다.

같은 4232파일 SHA의 **10전체파일 고유238종 최종 통과(신규12)**다. 첫238수집/232call/231통과/1실패/6setup오류·exit1 뒤 시험 child umask만077→022로 맞춰 실패·미실행7종을7수집/실행/통과·exit0으로 확인했다. 실제 합계245수집/239call/238통과/1실패/6setup오류이며 단일 all-pass나 과거511 합산이 아니다. red10실패/샌드박스setup10오류도 별도 보존, 전체 프로젝트 전수0이다. 두 GPU 노드의 현재 메타데이터만 조회했고 새 arm/sample/GPU/source/DB/클러스터 변경0이다. 보정은 개발 소스이며 직전3d7913d9/중앙9b591ea4에 공급한 것으로 표시하지 않는다.

**다음 P1-O3/R2:** 보정 currentness의 실제 실행측 결속과 원래 실제 user/source/S1/Raw/archive/headACK/복구·적격 독립 backing/GSP/end/fence·기존 중앙 비영GPU 정산/다중노드 검증이다. 완료 비활성 설치/62 반복·Unknown/옛 Gap 우회0이며 동일 P2→P3/최종전수/RC는 계속 필수로 **첫 배포판 미완료**다.

## v0.829 후속 이력 — outbox CLI 보정본 실제 ARM 비활성 수용 / 관련511 통과

[공급·설치된 CLI 검증·경계·다음 개발/시험](outbox-cli-offline-inactive-acceptance.md) · [검증](../evidence/outbox-cli-offline-inactive-acceptance-2026-10-24.json).

공식 wheel7·AMD/ARM V6의 최신897/3d7913d9를 준비하고 Spark 새prefix에 단회 비활성 설치했다. 설치된 ARM outbox CLI의16사례(누락/불완전10거절·정상6성공), 전체897 SHA/CLI27/import15·자기 TEST 파일/FD 정리와 UID 정리 뒤 같은inode14816890/빈stage를 수용했다. 기존36manifest/150parent항목·core5/중앙4Pod/완료parent/Secret 보존이다. agent wheel1개만 변경·다른wheel6/native6 동일이므로 중앙 image 빌드/반입/CAS·62 재장착0이다.

같은4229 SHA에서 겹치지 않는364+147=**12전체파일511수집/511실행/511통과**·1533phase·각원래pytest/driver exit0이다. 이전168 결과를 더하지 않았고 그 중 CLI16은 이번 관련 범위에서 새로 실행했다. 전체전수/신규TEST/제품수정0이다. AMD fresh wheel-only의 두 cold reader에서도 CLI16씩 검증했다. 초기 보조 검사3실패(PID1 namespace 과잉조회·TEST origin 라벨·자기 SQLite 연결 정리)는 원문 보존·제품 guard 변경 없이 수정했다. 실제 기록456명령/13driver exit0이며 source/S1·GPU/물리/정산 수용이나 운영DB149 재조회는 아니다.

**다음 필수 P1-O3/R2:** 같은 실제 사용자/source/epoch/holder 실행창의 S1/Raw COMMIT/archive/headACK·유실/재전송·키 없는 재시작/current와 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence를 연결·검증한다. 이번 비활성 CLI 설치를 운영 relay 전환·원래 source/센서 복구로 확대하지 않는다. 독립 backend 적격성 없이 새 LWS/Unknown을 만들거나 옛 Gap을 소급 증명하지 않는다. 기존 중앙 usage/release·원장·Credit의 비영GPU 정산/다중노드→동일P2 공식 API/CLI/worker 사용자여정→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC가 필수 잔여이며 **첫 배포판 미완료**다. 완료 공급/설치/62/CAS는 반복하지 않는다.

## v0.829 후속 이력 — CLI 재개에서 원래 outbox 생성·보정 차단 / 관련168 통과

[결함·보정·검증 수준·다음 개발/시험](observation-outbox-cli-existing-recovery.md) · [검증](../evidence/observation-outbox-cli-existing-recovery-2026-10-24.json).

공식 outbox CLI의 status/flush가 원래 저장소를 생성 가능한 mode로 열어 누락·빈 DB·scope/선택 archive schema 유실을 빈 정상 상태로 보정하는 결함을 실제 CLI red10으로 재현했다. 기존 existing_only 경로를 사용해 저장소/원문/등록/schema를 생성·수리하지 않고 로컬 실패를 중앙 통신 전에 거절하도록 제품1모듈만 보정했다. 상대 CLI 경로와 명시적 writer bootstrap·정상 빈 outbox는 유지했다. 새 권위·wire·schema·회계기·physical gate는 없다.

고정4227파일 SHA의 **9전체파일168수집/168실행/168통과(신규16)**·504phase·중복 없는42×4·원래pytest/driver4 exit0·정적5 통과다. 긴 ID의 OS argv 제한으로 미기동한 분할1/4만 같은 ID를 파일로 선택했고 이미 실행 중인2/3은 재시작하지 않았다. 원래 coordinator exit1/E2BIG·red16중10실패/6통과·예비16통과를 보존하고 최종 수에 가산하지 않았다. 전체전수0·새/tmpPG 정상 teardown/잔여0·실제 cluster/GPU/source/DB149 작업0이다.

**다음 개발·시험:** payload897 중 outbox CLI1모듈만 달라진 새3d7913d9의 공식 실행측/relay 공급·설치 호환성을 영향에 맞게 수용한다. 기존 Spark b310209f/중앙9b591ea4는 보정 전이며 중앙 parser/wire·회계/장착 코드는 같아 CAS/62를 자동 반복하지 않는다. 필수 P1-O3/R2의 같은 실제 사용자/source/epoch/holder S1/Raw/archive/headACK/복구·적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence·기존 중앙 비영GPU 정산/다중노드→동일P2 공식 사용자여정→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC가 남는다. Unknown/옛 Gap 우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 같은 S1 조각의 relay 강제종료·새 CLI/TLS 복구 수용(로컬)

[새 프로세스 검증·경계·다음 개발/시험](mapping-context-relay-process-restart.md) · [검증](../evidence/mapping-context-relay-process-restart-2026-10-24.json).

새 TEST1파일/6사례로 중앙의 중간 Raw 조각 COMMIT 직후 자기 relay 자식만 SIGKILL하고, signing key/관측 FD 없는 새 공식 CLI 두 개의 경쟁 재전송·lookup-before-retry·archive byte 복원·비영 Credit/원장 불변을 검증했다. source 철회 뒤 새 CLI는401, 잘못된 CA pin은 네트워크 전 거절되며 local ACK/원문과 중앙 prefix가 보존된다. 직접/설치 actor의 kernel/OCI/current/사용자 S1 양성은 TEST이고, TLS bridge는 실제 local socket→TEST proxy→실제 API TestClient/새/tmpPG다. 실제 pilot/source/GPU·물리/정산 수용은 아니다.

동일4224파일 SHA의 중복 없는1+18+18+17+17 분할로 **6전체파일71수집/71실행/71통과(신규6)**·213phase·원래pytest5/driver5 exit0을 확인했다. 앞서 시작한 단일1은 같은 소스로 나머지70과 중복 없이 포함했고 예비/과거85·495를 더하지 않았다. 전체 프로젝트 수집/전수 실행0·정적4 통과·새/tmpPG 정상 teardown/잔여0이다. 제품897/b310209f·기존TEST·wire·SQL64/lock 변경0이므로 공급/설치/중앙CAS/62를 반복하지 않았다.

**다음 필수 P1-O3/R2:** 같은 실제 사용자/source/epoch/holder 실행창의 원래 S1/Raw/archive/headACK/유실·재전송·재시작/current와 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence를 연결·검증한다. relay exec 복구를 원래 센서/holder 복구로 확대하지 않는다. 독립 backend 적격성 없이 새 LWS/Unknown을 만들거나 옛 Gap을 소급 증명하지 않는다. 기존 중앙 비영GPU 정산/다중노드→동일P2 공식 API/CLI/worker 여정→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC가 필수 잔여이며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — history 보정본 offline 공급·Spark 비활성 설치 수용 / 관련495 통과

[공급·실제 설치·경계·다음 개발/시험](history-retry-offline-inactive-acceptance.md) · [검증](../evidence/history-retry-offline-inactive-acceptance-2026-10-24.json).

달라진 agent wheel1개와 최신897/b310209f 결속의 공식 AMD/ARM V6를 준비하고 Spark 새prefix에 단회 비활성 설치했다. 다른wheel6/native6은 이전 SHA와 같아 중앙 image 빌드/반입/CAS·62 재장착0이다. 설치897 전체SHA/CLI27/import15·정리 뒤 같은inode11829457·빈stage·기존35manifest/148parent항목·core5/중앙4Pod/완료parent/Secret 보존을 확인했다. 임시 Pod·정책2개만 원래 UID 조건으로 제거하고 새prefix/원본 capsule은 보존했다.

같은4221 SHA에서 겹치지 않는 두 원래 실행348+147=**11전체파일495수집/495실행/495통과**·1485phase·각pytest/driver exit0이다. 단일명령/전체전수·신규TEST·새PG0·이전85 합산/재실행0이다. 새 AMD wheel-only 두 cold reader의 실제 설치 history `retain()` 합성8조합과 Spark 설치 helper의 TEST identity3은 실제 원래 S1/사용자/GPU/정산 증거가 아니다. 최초 로컬 검사기의 fixture bytes 변이 TypeError를 보존하고 공개 입력 deep copy만 보정해 두 새 reader로 검증했다. 기록416명령/12driver exit0·새 arm/sample/GPU/source/DB149조회/Unknown·Credit·slot 변경0이다.

**다음 필수 P1-O3/R2:** 같은 실제 사용자/source/epoch/holder 실행창의 S1/Raw COMMIT/archive/headACK·유실/재전송·키 없는 재시작/current와 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence를 연결·검증한다. 독립 backend 자격 없이 새 LWS/Unknown을 만들거나 과거 Gap을 소급 증명하지 않는다. 기존 중앙 usage/release·원장·Credit의 비영GPU 정산/다중노드→동일P2 공식 API/CLI/worker 사용자여정→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC는 필수 잔여다. 완료 공급/설치/62/중앙 CAS를 반복하지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 재전송의 원래 그래프 보존·영향에 맞는 공급

[보정·검증 수준·다음 개발/시험](retained-history-object-identity.md) · [검증](../evidence/retained-history-object-identity-2026-10-24.json).

같은 Raw 재호출의 사용자/typed 그래프 혼합을 red2로 확인하고 기존 history1모듈만 보정했다. 새 권위/cache 저장소·센서/회계기 대신 이미 검증한 객체 관계를 보존하며 current/권한/원문 재검사를 유지한다. 같은4219 SHA/관련85수집·실행·통과(신규16)/255phase·새/tmpPG2 종료·정적4 통과·전체전수/새실제작업0이다. 초기 실패/중단은 별도 보존했다.

다음은 달라진 history의 실행측 공식 공급/호환 수용이다. 새 payload b310209f는 미공급이며 중앙 parser/wire·장착 코드는 같다. 배포 결속과 실제 영향을 대조해 불필요한 중앙 CAS나 완료62 재장착을 자동 반복하지 않는다. 같은 실제 source/S1/사용자·독립 backing/end/fence·기존 중앙 비영GPU 정산/다중노드→동일P2→P3/최종전수/RC 종료조건은 유지하고 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 승인된 실제62link 단회 수용·기존 경로 유지

[실제 효과·결과·다음 개발/시험](context-unarmed62-actual.md) · [검증](../evidence/context-unarmed62-actual-2026-10-24.json).

추가4지점 응답을 받은 뒤 기존 `_VMACapture`와 설치897/중앙9b591ea4를 그대로 사용해 실제 unarmed62를 한 번 수용했다. miss0·소유 추가FD291개 정리/원래집합 복귀·current/설치/ABI/core5/parent/Secret 전후 보존·63명령 exit0이다. 같은4217 SHA/3전체파일133수집·실행·통과/399phase·새PG/신규TEST/제품수정/전체전수0이다. 별도 observer/회계기·재빌드/재설치/반입/CAS·옛58 반복은 없다.

승인 미수신 차단은 해소됐지만 단회 unarmed는 arm/표본/source 활성화·물리 권위가 아니다. 다음 P1-O3/R2의 같은 실제 사용자/source/epoch/holder 실행창/S1/Raw/archive/headACK/복구·독립 backing/end/fence·기존 중앙 비영GPU 정산/다중노드→동일P2→P3/최종전수/RC 조건을 유지한다. 완료62를 다시 진척으로 반복하거나 새tenant/source/Unknown 해제로 종료조건을 바꾸지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 승인 대기와 독립 로컬 S1 자식 검증을 분리

[로컬 수용·다음 개발/시험](mapping-context-child-s1-delivery.md) · [검증](../evidence/mapping-context-child-s1-delivery-2026-10-24.json).

추가4지점 응답 대기 중 제품을 재설치하거나 같은 사전검사를 반복하지 않았다. 문서에 남은 빈 joint S1 fixture 공백을 TEST1파일로 보완해, 같은 S1 자식 Raw/사용자 선택·holder 상실/잘못된 부모 보존·중간Raw 조각 ACK 유실/키 없는 재개/archive/Credit 불변을 신규8사례로 확인했다. 같은4215 SHA/중복 없는8+63=71수집·실행·통과/213phase·새/tmpPG2 정리·정적3이다. 제품/회계기/SQL/공급/CAS 변경0·새 실제수용/전체전수0이다.

직접/설치 actor 양성과 API는 로컬 TEST이며 keyless reopen도 같은 OS process다. 실제62link 응답→새current/단회검증·같은 실제 source/S1/독립 backing/end/fence·비영GPU 중앙정산/다중노드→동일P2→P3/RC가 남는다. 선택 기능·새tenant/source/Unknown 해제로 종료조건을 바꾸지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 다음 실제효과를 새4지점으로 한정

[실제읽기·효과대조·다음개발/시험](context-unarmed62-preflight.md) · [검증](../evidence/context-unarmed62-preflight-2026-10-24.json).

완료한 중앙4개 전환을 반복하지 않고 같은 Spark 설치897/공개context ABI·새완료parent/current를 읽기30명령으로 수용했다. 새observer/회계기 대신 기존 `_VMACapture`의 명시context 선택을 사용하도록 공개4425byte/SHA b013debe·45초unarmed62를 준비했다. 기존58+setter/resolver4지점은 비장착 승인/옛 다른4hook과 구분해 직접응답 요청·미수신이며 실제장착0이다. 로컬compile2/AST·shape산술·새pytest/전수/PG0·DB149재조회0이다.

응답 후 새HEAD/current/정확코드·설치로 단회 실행하며 완료 사전검사/옛58/비장착/설치/CAS를 반복하지 않는다. 실제 같은 사용자/source/S1/Raw/headACK/복구·독립backing/end/fence·비영GPU 중앙정산/다중노드→동일P2→P3/RC 조건은 그대로다. 추가reset/권한우회·Unknown해제·선택기능 확대0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 공식 제품전환·DB149 보존 수용

[실제 전환·경계·다음 개발/시험](context-cfg-central-runtime-rollout.md) · [검증](../evidence/context-cfg-central-runtime-rollout-2026-10-24.json).

기존공식journal/current/CAS/Ready를 재사용해 보정image9b591ea4의Secret1+Deployment4 CAS5·실제Ready/멱등CAS0·자기역할4개/API TLS2/설치CFG·DB149/원장/Credit/Unknown fingerprint 보존을 수용했다. 초기Ready대기는 같은전환의관찰로 처리·재적용/수동Pod재생성0이다. 같은4210 SHA/관련324수집·실행·통과/972phase·새/tmpPG1종료이며 새제품·TEST·회계기/전체전수0이다.

완료보정공급/ARM/반입/CPU/CAS/비장착/064/uncordon/RW3를 반복하지 않는다. 다음은 같은 실제사용자/source/epoch/holder 실행창과 적격독립 allocation/backing/공유·위임/deferred/GSP/end/fence·S1/Raw/headACK/복구·비영GPU 중앙정산/다중노드다. 새완료plan64cea37b/head3771f9d5로 현재성을 대조하고 추가효과를 기존승인과 비교한다. 동일P2→P3 실제무결성/공동복구/RPO-RTO/동시/최종전수/RC 종료기준을 유지하며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 공식 반입·CPU 수용 후 제품 전환 대기

[실제 반입·경계·다음 개발/시험](context-cfg-central-node-import.md) · [검증](../evidence/context-cfg-central-node-import-2026-10-24.json).

새공급기/회계기 없이 공식TLS/내구journal/node검증·CPU smoke로 정확image9b591ea4를 반입했다. 자기역할4개/064·원래UID5개정리·기존중앙4개/DB Pod/OIDC/parent/Secret을 보존했다. 같은4208 SHA/관련351수집·실행·통과/1053phase·초기실패0이며 제품/TEST/SQL 추가0·제품롤아웃/source-S1/GPU정산/전체전수0이다.

다음은 current/영향 대조 후 공식Secret+중앙4개 CAS·image/Ready/API·worker·DB 데이터/원장/Credit/Unknown 보존 수용이다. 완료반입/CPU/ARM/비장착/064/uncordon/RW3 반복0과 P1 실제독립backend/같은사용자 GPU정산·다중노드→동일P2→P3 무결성/공동복구/RPO-RTO/최종전수/RC 종료 기준을 유지한다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 정확 CFG 보정본의 ARM 단회 수용

[실제 수용·다음 개발/시험](context-cfg-arm-inactive-install.md) · [검증](../evidence/context-cfg-arm-inactive-install-2026-10-24.json).

보정1모듈을 포함한897/209b6e2e를 같은 공식installer로 Spark 새prefix에 단회 비활성 설치했다. 보정CFG/전체SHA/CLI/native·자기UID2개 정리·기존34manifest/core5/중앙4Pod 보존을 수용했다. 같은4206 SHA/관련296수집·실행·통과·제품/TEST/회계기/SQL 추가0이며 새BPF/source-S1/GPU정산/전체전수0이다.

다음은 새중앙image9b591ea4의 current/영향 대조와 공식반입/CPU·데이터 보존/CAS 수용이다. 완료ARM/비장착/옛공급을 반복하지 않고 P1 적격독립backend/같은 사용자 정산·다중노드→동일P2→P3 실제 공동복구/무결성/RPO-RTO/최종전수/RC 종료 기준을 유지한다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 달라진1모듈만 최신 공급물로 결속

[공급 준비·경계·다음 개발/시험](context-cfg-offline-supply.md) · [검증](../evidence/context-cfg-offline-supply-2026-10-24.json).

기존 설치0fabe6c6를 반복하지 않고 보정1모듈을 담은897/209b6e2e의 공식wheel7·두V6·새로컬image9b591ea4를 준비했다. native6개 바이트는 같고 최신manifest 결속·새AMD설치/중앙image의 보정CFG 검증·기존41image 보존을 수용했다. 같은4204 SHA/관련348수집·실행·통과/1044phase이며 새제품·TEST/회계기·SQL 변경0·실제새host설치/반입/롤아웃/source-S1/GPU정산/전체전수0이다.

다음은 현재 영향/권한/UID/boot/parent 대조 후 정확 ARM 새prefix 비활성 설치·자기UID 정리와 새 중앙image의 공식 반입/CPU/역할·데이터 보존/CAS 수용이다. P1 적격 독립 backend와 같은 실제 사용자 정산/다중노드→동일P2→P3 실제 공동복구/무결성/RPO-RTO/최종전수/RC 종료 기준은 유지한다. 준비를 실제 수용이나 물리 권위로 올리지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 실제 resolver 거절을 최소 CFG 보정으로 해소

[원인·구현·다음 개발/시험](context-unattached-verifier.md) · [검증](../evidence/context-verifier-cfg-correction-2026-10-24.json).

직전 실제errno22 뒤 생성기의 중복 exit 점프 한 줄을 제거해 도달 불가 두 명령을 없앴다. 새 진단/log 기능·권한/driver 변경 없이 같은 범위의 실제27map/14비장착 load를 수락했다. 다른12개 program/27map·6/10 plan·현재성/FD정리·중앙 회계는 유지하며 과거 실패 원문도 보존한다. 같은4203 SHA의7전체파일323수집·실행·통과(신규36)/969phase·정적4명령·전후current/Secret/core5 보존이다. 실제source/S1/물리 반환/fence/비영GPU정산·전체전수는 아니다.

다음은 변경1모듈의 정확 offline/ARM·중앙 공급물 준비·검증/현재 영향 대조·공식 수용이다. 기존0fabe6c6/중앙3912a4e0는 보정 전으로 구분하고 옛 설치/CAS를 진행 실적으로 반복하지 않는다. P1 적격 독립 backend와 같은 실제 사용자 정산/다중노드→동일P2→P3 공동복구/무결성/RPO-RTO/최종전수/RC라는 종료 기준은 그대로다. 비장착 성공을 장착 권한·물리 권위로 올리지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신 중앙4개 CAS·DB149 보존 / 관련324 통과

[최신 실제 전환·보존·다음 개발/시험](mapping-ancestry-central-runtime-rollout.md) · [검증](../evidence/mapping-ancestry-central-runtime-rollout-2026-10-24.json).

공식 dry-run5 뒤 Secret1+중앙4개 CAS5를 적용했고 새Pod4개·실행7/init7컨테이너의 정확image3912a4e0/Ready/restart0을 수용했다. API pinned TLS health2·자기역할/ACL/PID1 4개·설치15모듈 SHA/계보·DB149객체/원장/Credit/Unknown 전후fingerprint 동일·비release/reader/옛parent 보존이다. 같은4198 SHA의 **5전체파일324수집/324실행/324통과**·972phase·원래exit0/JUnit83.822초·새/tmpPG1 정리/잔여0이며 전체전수/이전결과합산0이다. 초기Ready대기/CAS0·보존보조잠금/로그충돌은 보존했고 최종직렬검사 통과·추가CAS0이다. 새BPF/source-S1/실제GPU정산 수용0이다.

다음 **P1-O3/R2**는 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence·같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드다. 완료한 최신 중앙반입/CAS·Spark 설치·064/uncordon/RW3는 반복하지 않는다. 별도27map/14program 비장착 BPF scope 승인 미수신·우회0이다. 동일P2 공식사용자여정/제한자격/복구→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신 중앙 이미지 실제 반입·CPU 수용 / 관련351 통과

[최신 실제 반입·경계·다음 개발/시험](mapping-ancestry-central-node-import.md) · [검증](../evidence/mapping-ancestry-central-node-import-2026-10-24.json).

새 중앙image3912a4e0를 workstation1에 공식 TLS/journal로 반입했고 ref/content·CPU marker/image/exit0/restart0을 확인했다. 자기 역할4개의 schema064/owner/기대5역할 ACL 읽기 검증·임시UID5개 정리·원래 제품4개/DB Pod/OIDC/parent/Secret 보존이다. 같은4196 SHA의 **8전체파일351수집/351실행/351통과**·1053phase·원래exit0/JUnit35.571초이며 초기 sandbox340통과/11실패·보조 코드/로그 충돌·아직실행중 반입 거절은 보존/합산0이다. 제품/TEST/SQL/새PG/전체전수0·제품롤아웃/새BPF/source-S1/GPU정산 수용0이다.

다음 **P1-O3/R2 공급 단계**는 새 current 권한/UID/parent/Secret/역할·영향 대조와 공식 Secret+제품4개 CAS·실제 image/Ready/API·worker/기존 데이터 보존 검증이다. 완료 반입/CPU/Spark 설치/uncordon/RW3 반복0이다. 적격 독립 allocation/backing/end/fence·같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드→동일P2/P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC는 필수 잔여다. 별도27map/14program 비장착 BPF scope 승인 미수신·우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 정확 새 ARM 비활성 설치 수용

[실제 수용·미완료·다음 개발/시험](mapping-ancestry-arm-inactive-install.md) · [검증](../evidence/mapping-ancestry-arm-inactive-install-2026-10-24.json).

기존 승인·동일 공식installer로 새prefix0fabe6c6/ARM897을 단회 설치하고 임시UID2개를 정리했다. 제품/TEST/회계기/SQL 추가0·기존33manifest/core5/원래 중앙4Pod 보존·관련260수집·실행·통과/같은4194 SHA다. 새중앙image 반입/전환·source-S1/물리/GPU정산·전체전수0이다. 완료 설치/uncordon/RW3/Raw 행렬을 반복하지 않고 P1 적격독립backend/같은 사용자 정산·다중노드/정확중앙공급→동일P2→P3 공동복구/무결성/RPO-RTO/최종전수/RC 종료 기준을 유지한다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 변경된 payload만 새 공급물로 준비

[산출물·경계·다음 개발/시험](mapping-ancestry-offline-supply.md) · [검증](../evidence/mapping-ancestry-offline-supply-2026-10-24.json).

이미 설치한37a3a524를 다시 실행하지 않고 달라진2모듈/현재897의 새 wheel7·두 V6·로컬 image를 공식 경로로 준비했다. nativeELF6은 동일·새 manifest 결속·기존40image 보존이며 related312통과/같은4192 SHA·초기 cache 실패2/task tmp 보정을 구분한다. 새 제품/TEST/회계기/SQL0·실제 노드 공급/설치/source-S1/GPU정산/전체전수0이다. 준비를 실제 수용으로 올리지 않고 P1 적격 독립 backend/같은 사용자 정산·다중노드/정확 current 공급→동일P2→P3 공동복구/무결성/RPO-RTO/최종전수/RC 종료 기준을 유지한다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 기존 사용자 경로의 원래 계보 연결

[구현·검증 수준·다음 개발/시험](mapping-context-user-ancestry.md) · [검증](../evidence/mapping-context-user-ancestry-2026-10-24.json).

새 source/회계기 대신 기존 Raw COMMIT·사용자 ResourceLink를 재사용한 제품2모듈 보정이다. 같은4190 SHA·두 원래 실행193/16·관련209통과/신규38·전체전수0이다. 부분 계보/공개 free를 allocation/backing/end/fence로 승격하지 않는다. 새 설치/실제 source-S1/GPU정산0·완료 uncordon/RW3·단독 공급/Raw 행렬 반복0이다. P1 적격 독립 backend·같은 사용자 비영GPU 정산/다중노드→동일P2→P3 공동복구/무결성/RPO-RTO/최종전수/RC 종료 기준을 유지하며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 기존 경로의 정확 Raw 복구 경계 수용

[계약·로컬/실제 경계·다음 개발/시험](context-raw-cold-recovery.md) · [검증](../evidence/context-raw-cold-recovery-2026-10-24.json).
새 queue/회계기/설치 확대 없이 기존 outbox·archive·공식 CLI의 실제 로컬 복구10사례를 보강했다. 관련6전체파일62수집·실행·통과/186phase·동일4187 SHA·새/tmpPG2 정리이며 제품 변경/실제 source-S1/GPU/전체전수0이다. 완료 공급·중앙 CAS·064·uncordon/RW3/이번 로컬 행렬을 반복하지 않는다. P1 적격 독립 물리 증거와 같은 사용자 비영GPU 정산·다중노드→동일P2→P3 공동복구/무결성/RPO-RTO/최종전수/RC라는 종료 기준은 그대로다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — ARM897 비활성 설치·정리 완료 / 관련260 통과

[실제 설치·경계·다음 개발/시험](context-arm-inactive-install.md) · [검증](../evidence/context-arm-inactive-install-2026-10-24.json).

기존 승인 범위의 Spark 새prefix37a3a524에 공식 ARM897을 단회 비활성 설치했다. CLI27·전체artifact/payload SHA·설치15모듈/39형식·native버전/config·권위FD 없는 frontend 예상exit2를 수용했다. 임시 UID2개 부재·정리 전후 같은inode/빈stage·기존32manifest/parent항목·core5/원래 중앙4Pod/컨테이너 영수증을 보존했다. 새 BPF/장착/arm/source/키/daemon/GPU/DB 변경0이다.

최종 **6전체파일260수집/260실행/260통과**·780phase·원래exit0/JUnit23.226초·정적1파일 통과다. 초기178중2실패는 명시 old062 AST 계약을 반영하도록 TEST1만 보정했다. 추가readback namespace 오류/exit1·안전진단도 보존하고 정확 namespace로 전체검사를 통과했다. 각4184 SHA 전후동일·cohort 사이 TEST1차이/제품897·native·installer·lock동일·재설치0/전체전수0/과거합산0이다.

다음 **P1-O3/R2**는 적격 독립 allocation/backing/end/fence·실제 원래 실행창과 같은 source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드다. 별도 비장착 BPF scope 승인은 미수신·우회0·수신 후 새 HEAD/current·동일packet이 필요하다. 완료한 ARM897/중앙반입/4CAS/064/uncordon/RW3 반복0이며 동일P2→P3 무결성/공동복구/RPO-RTO/최종전수/RC가 남아 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 중앙4개 CAS 전환·DB149 보존 / 관련324 통과

[실제 전환·경계·다음 개발/시험](context-central-runtime-rollout.md) · [검증](../evidence/context-central-runtime-rollout-2026-10-24.json).

공식 내구 전이로 Secret1+제품4개 UID/RV CAS5건을 적용했다. 새 Pod4개·실행7/init7컨테이너의 정확 image/restart0·자기 DB역할4개/PID1·API TLS health2·설치15모듈/39형식을 수용했다. 실제 DB149객체·원장/Credit/Unknown/graph/역할/명령 fingerprint 전후동일·원래 OIDC/reader/비release/옛 parent 보존·재검증 같은 완료head/CAS0이다. 새 BPF/source/S1/GPU/정산 수용은 아니다.

관련 **5전체파일324수집/324실행/324통과**·972phase·원래exit0/JUnit183.279초/source4182동일·새/tmpPG1 정리/잔여0이다. API역할의 전체snapshot 거절·사후 adapter 잠금/상속view 실패를 보존하고 권한/Guard 완화0·전체전수0·이전351/312 합산0이다.

다음 **P1-O3/R2**는 실행측 정확 문맥 공급/current·적격 독립 allocation/backing/end/fence와 같은 실제 source/S1/Raw/archive/headACK/유실·재전송·재시작/비영GPU 중앙정산·다중노드다. 완료한 중앙반입/4CAS/064 migrate/bootstrap/uncordon/RW3는 반복하지 않는다. 별도 비장착 BPF scope 승인은 미수신·우회0이며 이후에도 새 HEAD/current·동일packet이 필요하다. 동일P2→P3 무결성/공동복구/RPO-RTO/동시/in-flight/최종전수/RC는 남고 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 실제 노드 image·CPU 수용 / 관련351 통과

[실제 공급·경계·다음 개발/시험](context-central-node-import.md) · [검증](../evidence/context-central-node-import-2026-10-24.json).
기존 schema064·runtime4역할/5역할 ACL을 읽기 검증했고 새 image를 workstation1에 반입했다. 공식 CPU smoke의 marker/새 image ID·exit0/restart0과 임시 UID5개 부재를 수용했다. artifact ACK는 source/S1 ACK나 물리 권위가 아니다. 제품4개는 기존 이미지·Secret/DB/parent 보존·롤아웃0이다.
관련 **6전체파일351수집/351실행/351통과**·1053phase·원래exit0/JUnit327.034초·source4180동일·새/tmpPG 정리/잔여0이다. 초기 adapter 역할1실패·즉시부재 가정2실패·추가빈정리 거절을 보존하며 전체전수0/이전312 합산0이다.
다음 **P1-O3/R2**는 새 current guard의 공식 Secret+제품4개 CAS 전환·Ready/image/API/worker·보존 검증이다. 이미064인 migrate/bootstrap·완료한 uncordon/RW3/반입을 반복하지 않는다. 별도 비장착 BPF 승인은 미수신·우회0이다. 적격 독립 backing/end/fence와 같은 실제 source/S1/Raw/headACK/비영GPU 중앙정산/다중노드→동일P2→P3 복구/무결성/RPO-RTO/최종전수/RC가 남고 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 897파일 offline·중앙 image 준비 / 관련312 통과

[공급 계약·실제 경계·다음 개발과 시험](context-offline-central-supply.md) · [검증](../evidence/context-offline-central-supply-2026-10-24.json).

동일 제품897파일을 wheel7·AMD/ARM native 각3개·공식 V6 캡슐과 새 중앙 후보 image에 공급했다. AMD 새 offline 환경과 격리 image에서 각각 CLI27/import42/복구help3을 검증했고 image의 문맥15모듈 SHA·39frame 형식도 확인했다. 실행 클러스터 반입·설치·롤아웃·새 BPF/source/GPU/DB 변경은0이다.

최종 관련 **7전체파일312수집/312실행/312통과**·936phase·원래exit0·정적3파일 통과다. 빌드/시험 source4178은 각각 전후 동일하지만 사이에 TEST3 차이가 있으며 제품897/native/lock은 같다. 최초 환경 실패·204중1/312중3 실패·의도적 압축/대기queue exit143과 부분 파일을 보존했고 정상 압축 최종화는 exit0이다. 이전287/473 등 합산0·전체 프로젝트 전수/DB fixture0이다.

다음은 새 산출물의 현재 권한/UID/boot·parent/Secret·schema/DB역할·4지점 영향 대조와 공식 실제 공급 수용이다. 별도 비장착 BPF scope 승인은 아직 미수신이며 우회0·승인 후에도 새 HEAD/current guard와 동일packet이 필요하다. 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence와 같은 실제 사용자/source/S1/Raw/archive/headACK/재전송·재시작/current·비영 GPU 중앙 정산·다중노드 → 동일P2 → P3 무결성/복구/RPO-RTO/최종전수/RC는 필수 잔여다. SQL001..064/lock/원본11/동결45·보존35DB·역사 Raw/Gap·source365·Unknown/Credit/slot을 유지하며 **첫 배포판 미완료**다.

이번 로컬 병목은 recipe의 nice19였으며 소유 압축/대기 queue만 확인·중지하고 부분/exit143을 보존했다. 제품 권위·최종 native exit0·source/설치 검사는 유지했으며 native/이미지 재빌드나 GPU reset은 반복하지 않았다.

## v0.829 후속 이력 — context verifier287·현재성27 확인·실제 BPF 승인 대기

[구현·실제 경계·다음 개발과 시험](context-unattached-verifier.md) · [검증](../evidence/context-unattached-verifier-2026-10-24.json).
기존6/10 plan을 보존한 명시 context27map/14program을 구현했다. 관련6전체파일287수집/실행/통과(신규75)·861phase·원래exit0/JUnit47.240초/경고2/source4176동일·정적2/1 통과·전체프로젝트전수/DB0이다. 모든map/load실패·현재성/변조·동시2/4·cold 재시작 거절을 검증했으며 예비/이전473 합산0이다.
실제 현재권한/UID/boot·parent/Secret/core5 조회27명령exit0 뒤, 공개91074byte 코드의 자기메모리 비장착 BPF 실행은 자동검토가 별도 승인 범위로 판단해 프로세스 생성 전 거절했다. 원격BPF실행/새hook/GPU/설치/운영DB/source 변경0·정확범위 승인 요청·우회0이다. 다음은 승인 후 새HEAD/current/동일packet 단회 검증이며 독립적인 정확offline/중앙39 준비는 계속한다. P1 적격 독립allocation/backing/공유·위임/deferred/GSP/end/fence·같은 실제 source/S1/Raw/headACK/비영GPU정산·다중노드→동일P2→P3 무결성/복구/RPO-RTO/최종전수/RC는 필수 잔여다. Unknown/Credit/source365/보존35DB·SQL001..064/lock/원본11/동결45·역사Raw/Gap 보존·첫 배포판 미완료다. 아래 진행/미공급 표기는 시점 이력이다.

## v0.829 후속 이력 — 기존 S1/회계 재사용 mapping 통합473

[계약·실제 경계·다음 개발과 시험](mapping-context-s1-integration.md) · [검증](../evidence/mapping-context-s1-integration-2026-10-24.json).
새 source/회계기나 물리 권위 대신 기존 capture/mmap·원래resource/task/file·native seal/S1/COMMIT/user/중앙전달을 재사용했다. 원래값 동등성 문제는 b40eb0bb로 보정했고 후보63ff9ab3/관련473통과·정적34/15·전용tmpPG 정리를 통합했다. 이전35/37/bytecode/verifier 골든·unknown/current/원문·Credit 보호는 유지한다. 두 TEST 가정과 수동모형3곳을 고치되 제품 guard를 완화하지 않았다. 실제 설치/클러스터/GPU/물리/정산수용0·전체전수0이며 목표를 진단/census/loader 성공으로 축소하지 않는다.
다음은 P1-O3/R2 생성생산자의 명시context verifier/실패·소유정리·정확공급/current·같은실제source 연결과 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence·비영GPU정산/다중노드다. 이어 동일P2→P3 공동복구/무결성/RPO-RTO/최종전수/RC를 유지한다. 완료cordon 질의/복제복구·기존 단독설치 반복/새project·SQL·timeout 우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 원래 객체 보정454·필수 생성 경로 통합 중

[구현·증거 경계·다음 개발/시험](original-resource-decode-identity.md) · [검증](../evidence/original-resource-decode-identity-2026-10-24.json).
중복 해석 객체의 동등성을 원래 custody로 취급하지 않도록 보정하고454통과/신규20·정적4/3·원래terminal0/4157SHA/새tmpPG 정리를 수용했다. 실제 metadata/공개ELF와 별도146 capture 후보·통합 예비166/추가87사례85통과/TEST 가정2실패 후 최종 coherent 회귀 중는 실제 물리/정산 양성이나 main454 합산으로 바꾸지 않는다. 신규 source/회계기/SQL·Unknown 우회0이다. 다음 coherent 통합은 기존35/37과 S1/COMMIT/현재성/실패·재시작·중앙 Credit 보존을 검증한다. 이어 P1 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence·정확 공급·같은 실제 사용자/source 정산/다중노드→동일P2→P3/최종전수/RC 종료 기준은 그대로다. 완료 cordon/복제 질의와 단독 metadata/설치를 반복하지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 정확894 공급/unarmed58 완료·종료 기준 유지

[구현·실제/로컬 경계·다음 개발/시험](joint-vma-verifier-and-offline-install.md) · [검증](../evidence/joint-vma-verifier-and-offline-install-2026-10-24.json).
새 observer/회계기 없이 기존 operator joint18/10·snapshot/변조/current를 보강하고586통과/신규68·정적3/1을 수용했다. 공식AMD/ARM894·Spark 단회 비활성 설치·실제 verifier10/unarmed58·소유 정리/FD복귀는 완료했으므로 단독 공급/장착을 반복하지 않는다. 최초preflight/로그충돌은 보존·재설치0이다. 실제 source/S1/물리backend/비영GPU정산·다중노드/중앙37frame전환은 미완료다. 다음 P1-O3/R2 적격 독립 backing/allocation/공유·위임/pool/deferred/GSP/end/fence와 실패/경쟁/재시작·정확중앙공급/current CAS·같은실제실행 Raw/headACK/정산→동일P2→P3 공동복구/RPO-RTO/최종전수/RC 종료 기준을 유지한다. Unknown 우회/목표 축소/모든 역사Unknown=0 조건 추가0·첫 배포판 미완료다.

## v0.829 후속 이력 — main 통합514 완료·실제 종료 기준 유지

[통합 구현·경계·다음 개발/시험](joint-vma-main-integration.md) · [검증](../evidence/joint-vma-main-integration-2026-10-24.json).
원래495/후보 분리 대기를 끝내고 기존 불확실성/15시험을 보존한 통합514통과·정적32/15·새/tmpPG 정리를 수용했다. 과거 통과 수 합산이나 로컬/ABI/894입력의 실제 권위 승격0이다. 다음 P1-O3/R2 적격 독립 backend·정확 공급/현재 영향 대조·같은 실제 source/GPU 정산·다중노드→동일P2/P3의 첫 배포판 종료 기준은 줄이지 않는다. 아래 병합 대기는 시점 이력이다.

## v0.829 후속 이력 — 순수 해석 보정·종료 기준 유지

[계약·실패/계측·다음 개발/시험](joint-vma-pure-decode-scope.md) · [검증](../evidence/joint-vma-pure-decode-scope-2026-10-24.json).
불필요한 반복 읽기는 순수 해석의 live 전후 경계 안에서만 제거했다. cache/권한 완화/물리권위 추가0·로컬149통과/신규17이다. main 원래495 감사/커밋→후보 병합/combined 검증이 먼저고 실제 독립 backend·같은 source/GPU 정산/다중노드→동일P2/P3 종료 기준은 줄이지 않는다. 단일 계측 성능·ABI 성공을 실제 수용으로 올리지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 joint ABI 공백 해소·같은 종료 기준

[실제 사전조건/미수용·다음 작업](original-vma-joint-s1.md) · [검증](../evidence/original-vma-joint-abi-2026-10-24.json).
로컬 후보를 단순 성공표시하지 않고 같은 승인 Spark helper 자기 메모리에서 공개 생산 사전조건을 실행했다. 두 builtin 원형·정확 module/current의 실제 공백은28명령exit0으로 해소했고 새 설치/권한/observer/GPU/DB 변경0·pytest/전체0·과거463 합산0이다. 공개 ABI 성공을 complete FD/VMA·backing/allocation/end/fence나 GPU 정산으로 확대하지 않는다. main 원래495를 유지한 뒤 원래감사/보정 커밋·후보 병합/combined 검증을 잇는다. P1 적격 독립 backend/같은 실제 source와 정산·다중노드→동일P2/P3 전체 종료 기준은 그대로다.

## v0.829 후속 이력 — 기존 S1 재사용 joint 후보·완료 기준 유지

[계약·실제/로컬 경계·다음 개발/시험](original-vma-joint-s1.md) · [검증](../evidence/original-vma-joint-s1-2026-10-24.json).
필요한 복제/객체 수명 구성요소를 기존 Root/file/native actor·S1/Raw COMMIT/user cut과 중앙 API/archive에 연결했다. 새 source/회계기/복구 상태 권위를 만들지 않았고 기존35frame을 수정하지 않고 새37frame을 명시한다. 원래 불확실성/Gap·현재성·비영 Credit hold는 유지한다. 로컬406+최종57/중복 없는463과 정적29/15·새/tmp PG 정리는 수용했지만 실제 source/물리 backend/클러스터 수용은 아니다.
main 원래495/4132SHA를 보존하는 별도 같은 Git 후보이며 미병합이다. 원래terminal→감사/문서/커밋→기존15시험을 보존한 병합/combined검증을 먼저 한다. 이어 P1-O3/R2 적격 독립 backing/allocation/end/fence·정확한 산출물/실제 source·비영GPU 정산·다중노드→동일P2→P3 공동 복구/RPO-RTO/최종 전수/RC를 유지한다. 이 부분 graph나 완료된 공급/metadata 재검사를 더 늘려 목표를 대체하지 않는다. Unknown 우회나 모든 과거Unknown=0 조건 추가0이다.

## v0.829 후속 이력 — 필수 보정의 공급까지 완료·다음 적격 backend

[실제 공급/사전 거절/실패 이력](nvml-architecture-gate-actual-install.md) · [검증](../evidence/nvml-architecture-gate-actual-install-2026-10-23.json).
개발 소스에만 있던 gate를 공식 산출물로 양 노드의 새 비활성 prefix에 단회 공급했다. 같은 CLI27/payload891·정리 후 inode/기존 환경 보존·TITAN actual arch6/ALL 전 거절을 수용했고 새 observer/진단 profile/중앙 회계기는 만들지 않았다. 초기 검증기/실행 문맥 실패는 보존하며 순수 guard나 helper metadata를 실제 반환/정산 양성으로 올리지 않는다. 원래 두 volume healthy/RW3·이번 pytest/전체/DB0·직전406 합산0이다.
다음 우선순위 **P1-O3/R2 적격 독립 반환 backend**는 그대로다. 완료 설치/단독 VMA 반복보다 현재 driver/device의 allocation/end/fence·공유/위임·FD/VMA·지연 완료를 닫는 계약·생산자·실패/경쟁/재시작 검증이 필요하다. 현재 두 GPU/다중노드 목표는 유지하고 partial/quiet/reset/Unknown 우회로 종료 조건을 바꾸지 않는다. 이어 같은 실행 source/S1/Raw/ACK·실제 비영GPU 정산·동일P2→P3 공동 복구/최종 회귀/RC다.

## v0.829 후속 이력 — 단독 진단 확대 대신 필수 반환 backend의 적격성

[실제 현재 조건·누락 보정·다음 작업](nvml-physical-architecture-eligibility.md) · [검증](../evidence/nvml-physical-architecture-eligibility-2026-10-23.json).
API 적용 범위 밖 GPU의 ALL 호출 성공을 완전한 반환 적격성으로 쓰지 않도록 FIRST v3/생산자에 architecture9/10·전후 동일성/current 검사를 넣었다.4실패 재현 뒤 관련406/406(신규46)·정적/새/tmp PG 정리·실제 metadata38명령exit0을 수용했다. 새 guard는 미설치이며 v2/RM 진단·wire/중앙 회계·Unknown 보호는 그대로다.
실제 Spark는 arch10이나 같은 R580 library의 ALL3 거절이 남고, TITAN은 arch6으로 현재 NVML v1의 입증 적용 범위 밖이다. 따라서 **P1-O3/R2 적격 독립 반환 backend 확정·구현·검증**을 같은 단독 VMA 진단/재설치보다 앞세운다. 현재 두 GPU/다중노드 목표를 삭제하거나 문서 지원 범위를 녹색화하지 않는다. 부분 census·quiet·새 source/프로젝트·추가 reset으로 우회하지 않는다. 이후 같은 실행 source/S1/Raw/ACK·독립 증거/실제 비영GPU 정산·다중노드→동일P2→P3 복구/최종 전체 회귀/RC를 유지한다.

## v0.829 후속 이력 — 준비된 후보의 실제 clone 수용·반복 공급 금지

[실제 설치/수명 검증](owned-vma-clone-actual.md) · [검증](../evidence/owned-vma-clone-actual-2026-10-23.json).
직전 검증 후보의 제품/TEST SHA가 현재와 같으므로 native/wheel/475 시험을 반복하지 않고 정확 ARM891을 승인된 새 prefix에 단회 설치했다. 실제 부모 VMA/Unmap/root/FD 정리 뒤 자식 생존→exit86·FD 복귀를 수용했다. 기존29개 prefix/제품/parent·Unknown180/quota2/2·storage RW3를 보존했고 source/S1/물리권위는 생성하지 않았다.403명령exit0·이번 pytest/전체/DB0이며 이전475를 새 실행으로 표시하지 않는다.
다음은 완료 설치/자기 probe 반복 대신 정상 admission/원래 source FD 창·독립 증거/위험 분리→같은 실행 callback/S1/Raw/ACK/current·실제 GPU 중앙 정산·다중노드다. tenant 보호를 새 프로젝트/timeout/SQL로 우회하거나 모든 과거 Unknown=0을 새 완료 조건으로 만들지 않는다. 동일P2와 P3 실제 공동 복구/RPO-RTO/최종 전체 회귀/RC를 유지한다.

## v0.829 후속 이력 — 확인된 cordon만 해제·3복제 기준 유지

[실제 복구·영향](longhorn-replica-placement-diagnosis.md) · [검증](../evidence/longhorn-third-replica-restoration-2026-10-23.json) · [P1 현재 계약/보정 후보·475](p1-current-admission-and-corrected-candidate.md).
사용자의 cordon 불필요 답변 후 workstation2 단일 필드 CAS1회로 기존 두 volume healthy/RW3를 복구했다. replica3→2/전역 정책 변경·새 권한 확대 대신 원래 설정/UID를 유지했다. 일반 Pod scheduling 및 자동 block 복사 영향은 실제 범위로 기록했다. 최초 dry-run의 false 생략 비교 실패는 live0이며 이력 보존·생략 boolean만 정규화했다. 사후API/Unknown180/quota2/2 보호는 유지됐다.
실제 group ApiAbsent/knownUID에 cleanup-only 복구를 잘못 적용하거나 새 프로젝트로 tenant 보호를 회피하지 않는다. 오래된 후보에 빠진 clone 보정을 포함한 offline891·관련475/475는 준비됐지만 미설치다. 모든 역사 Unknown=0을 새 배포 조건으로 추가하지 않는다. 다음 P1 같은 원래 source/S1/Raw/ACK·독립 증거/비영 GPU 정산·다중노드→동일P2→P3 실제 무결성/공동 복구/RPO-RTO/최종 전체 회귀/RC를 유지한다. healthy metadata를 그 수용으로 치환하지 않는다.

## v0.829 후속 이력 — 저장소 제약의 실제 원인과 지원 범위 분리

[진단·미실행 대안의 영향](longhorn-replica-placement-diagnosis.md) · [검증](../evidence/longhorn-replica-placement-diagnosis-2026-10-23.json).
3 replica 대비2개인 장애는 디스크 부족이 아니라 기존 control-plane/etcd cordon과 현재 Longhorn 배치 정책의 제약으로 확인했다. 더 높은 GPU/새 observer 권한을 요구할 문제가 아니다. 그렇다고 control-plane uncordon·클러스터 전역 정책·replica3→2를 임의 적용하지 않는다. cordon 의도와 명시 지원 범위를 먼저 확인하며 기존 두 volume 가용성을 전체 건강/무결성으로 올리지 않는다. 실제92명령exit0·코드/pytest/전체/DB/외부 변경0이다. P1 실제 연결/정산·동일P2·P3 복구/최종 회귀/RC 잔여를 이 진단으로 축소하지 않는다.

## v0.829 후속 이력 — 수집 전송 제약 보정·권위 조건 유지

[계약·실제 검증·다음 개발/시험](first-input-stdin-transport.md) · [검증](../evidence/first-input-stdin-transport-2026-10-23.json).
긴 공개 코드를 exec URL에 넣던 전송 결함은 expected SHA를 고정한 짧은 launcher/stdin으로 해결했다. nginx/권한/host 변경·중앙 image/capsule 재설치·새 회계기는0이다. 시험 임시 경로117바이트도 제품 소켓 한도107을 완화하지 않고 basetemp만 줄였다. 같은5전체파일157통과·실제 ARM890 새 boot 읽기 수집 exit0을 확보했지만 원래 live FD/source/S1/GPU 정산 권위로 올리지 않는다. 다음 P1 정상 admission/원래 실행창의 실제 source·독립 증거/정산→동일P2→P3 storage/복구/최종 전수/RC이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 operand 원복과 전체 저장소 수용 분리

[실제 원복·경계·다음 개발/시험](spark-recovery-and-operand-restore.md) · [검증](../evidence/spark-recovery-and-operand-restore-2026-10-23.json).
새 boot에서 GPU identity query·서비스/current·중앙 제품을 확인하고, 기존 승인된 세 라벨만 CAS로 원복해 operand3 Ready를 수용했다. 원복에 불필요한 모든 volume healthy 전제는 실제 attached/running/RW2 가용 상태와 구분했으며 **degraded/설정3의 전체 건강·무결성/RPO/RTO를 수용하지 않았다**. 스토리지 쓰기/replica 축소·새 권위/회계기·추가 reset0이다. 접근 차단은 해소됐지만 옛 reset 결과/receipt는 새 boot의 source/fence가 아니다. 다음 원래 current/source·전향 실행창의 P1 실제 연결/정산→동일P2→P3 storage scheduling/복구·최종 전수/RC다. 새 pytest/전체/DB0·첫 배포판 미완료다.

## v0.829 후속 이력 — 불필요 clone 매핑 효과 선행 제거·복구 우선 유지

[계약·관련427·다음 복구/개발/시험](vma-clone-effect-free-preflight.md) · [검증](../evidence/vma-clone-effect-free-preflight-2026-10-23.json).
clone을 할 수 없는 호출자가 먼저 GPU 매핑을 만들던 순서를 보정했다. 기존 thread/pidfd API 조건을 명시 clone의 매핑 전에 재사용하고 실제 fork 직전 current/소유 검사와 재검사는 낮추지 않는다. 기본 경로·새 권위/회계기0·7전체파일427통과·신규6·전체/DB/실제GPU0·미설치다. Spark는 Ready Unknown·현장 복구/원복 미확인이므로 추가 reset 없이 복구/영향/원래 라벨 CAS를 우선하고 이후 P1 실제 source/S1/Raw/ACK·정산→동일P2→P3를 잇는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 reset backend 미수용·복구 우선

[실제 실패·다음 복구/개발/시험](spark-gpu-reset-interruption.md) · [검증](../evidence/spark-gpu-reset-interruption-2026-10-23.json).
승인된 Spark 한정 operand3/서비스3 중지 뒤 공식 reset1회에서 반환·health·원복 terminal을 얻지 못했다. Ready Unknown·SSH timeout이며 전송 exit0을 성공으로 쓰지 않고 driver exit1로 거절했다. 추가 reset/sysfs/bus/자동 reboot·회계/Unknown 변경0이다. 해당 backend를 제품 권위로 구현/활성화하거나 같은 시험을 반복하지 않는다. 현장 복구→실제 GPU/서비스/스토리지/제품 확인·원래 라벨 CAS 원복이 우선이다. 이후 기존 P1 원래 실행창/source-S1-Raw-ACK·독립 증거/GPU 정산→동일P2→P3를 잇는다. 신규 pytest/전체/DB0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 공급 위치 구분·불필요 재배포 방지

[후보·151건·다음 개발/시험](vma-offline-startup-candidate.md) · [검증](../evidence/vma-offline-startup-candidate-2026-10-23.json).
공식 사전검사 보정은 startup packet의 현재 소스/SHA 봉인으로 전달하며 host capsule/중앙 image 재배포와 구분한다. 미공급 clone을 포함한 ARM891 후보는 기존 공식 offline 경로로 조립·AMD 설치/CLI27·startup151통과를 검증했지만 실제 설치/source 수용은 아니다. 완료 공급을 반복하지 않고 유효한 원래 window/독립 증거·위험 분리와 같은 source/S1/Raw/ACK 실제 연결을 다음으로 유지한다. 새 권위/회계기·Unknown 우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 이미 지원한 VMA의 공식 진입 연결

[계약·관련303·다음 개발/시험](first-vma-observation-preflight.md) · [검증](../evidence/first-vma-observation-preflight-2026-10-23.json).
공식 v2가 하위에서 지원한 VMA를 거절하는 불필요한 연결 조건을 보정했다. 관측에 필요한 공개 ABI/current는 예약 전에 검사하고, 반환용 v3 ALL·원래 권한/CAS/회계 조건은 유지한다. 새 profile/회계기0·13전체파일303통과·전체0·실제 작업0·미설치다. 다음은 유효한 원래 window/적격 독립 증거·구체 위험 분리→같은 사용자/source/S1/Raw/ACK 실제 연결과 GPU 정산이며, 완료 metadata/helper 검사를 반복하지 않는다. 동일P2→P3/최종 전수/RC와 **첫 배포판 미완료**를 유지한다.

## v0.829 후속 이력 — 원래 실행창 현재 조회·clone 수명 로컬 구현

[계약·현재/로컬 경계·다음 개발/시험](owned-vma-clone-lifetime.md) · [검증](../evidence/owned-vma-clone-lifetime-2026-10-23.json).

완료 parent/Secret/reader SA·core4 UID/spec/Ready와 원래 binding의 현재 API를 읽기 확인했다. reader 만료·LWS 부재·해당 namespace StatefulSet0/Pod0이며52명령exit0·외부 변경0이다. 이는 native/S1 owner 부재·물리 반환/fence의 증거가 아니다. 원래 보유 객체/Close를 확보하지 않고 옛 S1 재구성·arm·TokenRequest/Secret/CAS·Unknown 우회를 하지 않았다. 논리 plan identity0a63e6d2와 file SHA f69f6ecf를 구분한다.

독립적으로 필요한 고정 clone/open 수명 제공자를 구현했다. 기존 자기 Mapping의 단회 fork·원래 pidfd/pipe 신원·Ready 뒤 부모 정리/자식 생존→원래 exit86/단회 wait를 사용한다. 초기/직전 thread·현재성 전후 mapping/부모 close·foreign PID/TID/FD교체·유실 효과/새 wrapper 재시도를 거절하고, 자기 child 강제 정리는 실패로 남긴다. 명시 clone=True·기본 False·자식의 명시 GPU ioctl/데이터 접근·새 source/회계기/SQL/API0이다. 실제 callback/backing/물리/정산 flags는 false다.

최종5개 전체 TEST 파일 **270수집/270실행/270통과**(신규39/기존231)·810phase·JUnit1.726초·원래 pytest/driver exit0·실패/오류/skip0·경고2·정적검사 통과다. IPC 정리를 mapping admission과 분리하고 원래 fork receipt만 wait하도록 보강했다. 실제 로컬 fork/IPC/pidfd와 TEST mapping이며 실제 GPU clone/source-S1 수용이 아니다. 보정 전9파일393통과·후보124/138/145/중간268은 별도 보존/합산0·전체 프로젝트0·DB fixture0·source4106/도구161 동일이다. **새 clone 코드 미설치·이번 실제 GPU/관측 작업0**이다.

다음 **P1-O3/R2**는 유효한 원래 보유 객체/독립 allocation/fence 또는 구체 위험 분리·정확한 새 산출물로 prospective 실행창을 확보한 뒤 **arm 후 새 file birth·mmap/clone/open/close→같은 사용자/source/epoch/holder·native seal/Raw COMMIT/archive/head/ACK/유실/재전송/current**다. 단독 helper/만료 reader 갱신을 source 수용으로 대신하지 않는다. 적격 backing/GSP end/fence·같은 LWS/GPU 비영 정산/다중노드·P2 동일 설치·P3 복구/in-flight/최종 전수/RC가 남으며 **첫 배포판 미완료**다. 보존35DB/SQL/lock/원본·동결/Raw/Gap·Unknown/Credit/slot·source365를 보존했다.

## v0.829 후속 이력 — 자기 CPU VMA 실제 성공·소유 정리 수용

[실제/로컬 경계·다음 개발/시험](owned-rm-map-direct-actual.md) · [검증](../evidence/owned-rm-map-direct-actual-2026-10-23.json).

실제 진단 status0/flags03008000·불일치 flags만과 NVIDIA sysmem DIRECT bit15 분기를 대조해 cache-only 기대값을 정확03008000으로 보정했다. 임의 mask·다른값 허용·재시도·회계 변경0이다. 보정71baa2e/source4100·ARM890 공식 offline 설치/CLI27/import16·native smoke·임시UID2정리·같은 inode 재개방·기존28설치/제품5개 UID/spec/image/Ready 보존을 확인했다. 별도 앞선 진단 임시2개도 정리했고 각 prefix/산출물은 보존했다.

설치 제품의 단회 **실제 EINVAL negative→정식 문맥/READ-only mmap→VMA close·원래 token Unmap·자기 root/FD 정리**가 외부exit0으로 성공했고 원래 FD 집합3→3·현재성을 확인했다. 새 hook/BPF/perf·arm/seal/source/S1/Raw COMMIT·실제 callback/clone·GPU 연산/물리 반환/정산 수용은 아니다.

보정 코드 최종4전체파일231수집/231실행/231통과(신규32/기존199)·693phase·원래 pytest/driver exit0·정적검사 통과다. 시험 중4099소스/도구161 동일, 문서 checkpoint 후4100 산출물의 제품/TEST SHA가 최종 시험과 같다. 이후 제품 변경/추가 pytest0·전체 프로젝트0·DB fixture0·이전199/734 합산0이다. 진단/성공 감사 각420참조·각 cluster271명령exit0과 probe 외부exit1/0을 구분한다.

다음 **P1-O3/R2**는 완료 공급/단독 probe 반복이 아니라 **원래 arm 뒤 알려진 작업자의 새 file birth·실제 성공 VMA/close·별도 clone/open/alias→같은 사용자/source/epoch/holder·native seal/Raw COMMIT/archive/head/ACK/재전송/current**다. 이어 독립 backing/GSP end/fence→같은 실제 LWS/GPU 비영 정산/다중노드→P2 동일 설치→P3 공동 복구/in-flight/최종 전수/RC가 남는다. 보존35DB/SQL/lock/원본·동결/Raw/Gap·Unknown/Credit/slot·source365 보존·첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 공식 공급 재사용·실제 거절 원인 분리

[계약·실제 결과·다음 개발/시험](owned-rm-map-install-readback.md) · [검증](../evidence/owned-rm-map-install-readback-2026-10-23.json).

새 회계기/권위를 만들지 않고9fd8b72 ARM890을 기존 공식 offline 설치·UID 정리 경로로 공급했다. 실제 단회 자기 매핑은 Map readback gate에서 거절됐고 positive mmap/정산은 수용하지 않았다. 현재성·FD3복귀·제품5개와 기존26prefix 보존을 확인했다. 불일치의 원인을 추정해 gate를 풀지 않고 비민감 필드 진단만 로컬 추가했다. 관련199수집/199실행/199통과(신규8)·전체0·직전734 합산0·진단 미설치다.

다음은 정확한 진단 공급·공개 readback/status 확정/보정→원래 post-arm 성공 VMA/close·clone/open과 같은 source/S1/Raw/ACK/current다. 완료 중앙 mode/CPU rollout 반복·단순 실패/FD close를 실제 반환으로 승격하지 않는다. 독립 backing/GSP end/fence·실제 LWS/GPU 비영 정산/다중노드·P2 동일 설치·P3 복구/최종 전수/RC 순서와 첫 배포판 미완료를 유지한다.

## v0.829 후속 이력 — 같은 RM/정리 경로의 고정 CPU VMA 제공자

[계약·실제/로컬 경계·다음 개발/시험](owned-rm-user-mapping.md) · [검증](../evidence/owned-rm-user-mapping-2026-10-23.json).

임의 FD/주소/flags나 새 상태 권위를 추가하지 않고 기존 client/NO_MAP 할당/정확한 ARM profile을 재사용한 자기16KiB sysmem VMA 제공자2모듈을 구현했다. 알려진 문맥 없는 거절 뒤에만 정식 문맥의 성공 매핑을 시도하며, 현재성 상실에도 원래 소유 자원만 정리한다. ambiguous 효과는 재실행하지 않고 물리/정산 권위는 false다. 관련18파일734수집/734실행/734통과·신규70·source4095 동일·새 /tmp fixture 정리·전체 프로젝트0이다.

새 모듈의 실제 공급/driver/GPU 실행0이며 현재 실제 CPU/ARM888을 새 코드 수용으로 relabel하지 않는다. 다음은 정확한 ARM 공급·원래 post-arm file birth의 실제 mmap 거절/성공/release→같은 S1/Raw COMMIT·source/head/ACK/current와 별도 clone/open 수명이다. 완료한 중앙 mode 지원/CAS를 반복하거나 단순 mmap 실패·합성 helper·새 source로 실제 사용자/과거 Gap을 대체하지 않는다. 이후 독립 증거·같은 LWS/GPU 정산/다중노드→P2 동일 설치→P3 복구·최종 전수/RC 순서를 유지한다.

## v0.829 후속 이력 — VMA 중앙 이미지 실제 반입·CAS 수용

[현재 계약·공급 parent·다음 개발/시험](vma-central-runtime-rollout.md) · [검증](../evidence/vma-central-runtime-rollout-2026-10-23.json).

이미 준비한 같은 CPU888 산출물을 기존 공식 TLS/ref-content/CPU smoke/UID 정리와 parent 결속 CAS로 실제 공급했다. core4 새 이미지 Ready/restart0·기존OIDC 포함5 Ready, 실제 API VMA parser 등록을 확인했다. 분리 DSN/TLS·DB149객체/역할5·명령 상태/DB/PVC·비release Secret·기존 OIDC와 reader UID를 보존했다. 새 기능/회계기·reader 발급/활성화·DB migrate·Unknown 우회0이다.

관련15파일537수집/537실행/537통과·source4089 동일·새 /tmp fixture 정리·전체 프로젝트0이다. 다음은 **원래 post-arm 성공 file birth·적격 RM map-memory/소유 정리의 구현/실패·경쟁·재시작과 실제 VMA→같은 seal/Raw COMMIT·source/head/ACK/current**다. 완료 공급/loader 반복이나 합성 fixture의 실제 권위 승격으로 대신하지 않는다. 이후 독립 backing/GSP end/fence→같은 LWS/GPU 비영 중앙 정산/다중노드→P2 동일 설치→P3 복구·in-flight·최종 전수/RC 순서를 유지하며 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제54link loader·API 미지원 확인·CPU888 후보

[실제/후보 경계·다음 개발/시험](vma-loader-and-central-parser-candidate.md) · [검증](../evidence/vma-loader-and-central-parser-candidate-2026-10-23.json).

설치된 정확한 VMA 생산 수집기의 **실제54link·miss0·추가FD255의 소유 정리/원래 FD 집합 복귀**를 수용했다. 기존 helper/권한/node/boot·888개 설치 SHA 전후 확인·29명령 모두exit0다. 미등록 합성 Scope labels의 **unarmed component** 검증이며 arm/seal/sample·VMA/GPU·원래 source/S1/Raw COMMIT·정산 수용0이다. planned close를 관측 연속성이나 물리 반환으로 바꾸지 않는다.

실제 API product 컨테이너의 기존 recovery-c34b29e parser는 VMA mode/상수가 없다. Pod/이미지/spec/restart 전후 동일·33명령exit0의 설치 parser 조회이며 실제 새 관측 HTTP 전송0이다. 초기 api 이름 가정 wrapper는 exec 전exit1/15read로 보존했다. 같은 payload888/wheel7을 재사용한 CPU 후보 `local-v0829-vma-2398b1e`(local config9443c83b)에서 offline/비특권/RO·의존31/CLI27/import42/핵심14·새 mode 등록을 확인했다. gzip132,145,979byte/SHAa61a235b·기존이미지38 보존·**node import/제품 rollout0**이다. 신규 pytest/전체/DB 시험·새 PG0·이전490 재실행/합산0·DB/Unknown/Credit/slot·source365 반출0이다.

다음 P1-O3/R2는 **현재 공식 dry-run→같은 CPU 후보 WS1 반입/ref-content→공식 CAS rollout/분리 DSN·TLS·제품 보존**, 이어 원래 arm 이후 성공 file birth/적격 RM mapping context의 실제 자기 VMA 성공·실패/callback→같은 native seal/Raw COMMIT·source/head/ACK/재전송/current다. 단순 devctl mmap 실패·이전 FD 채택이나 완료 loader/설치 반복으로 대신하지 않는다. 이후 독립 allocation/backing·GSP end/fence·위험 분리→같은 실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 동일 설치→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신 VMA ARM 고정 설치888·실제 비활성 수용

[공급·실제/로컬 경계·다음 개발/시험](vma-custody-immutable-arm-install.md) · [검증](../evidence/vma-custody-immutable-arm-install-2026-10-23.json).

고정 source8967759/4085파일의 wheel7·ARM native3·payload888·의존31을 offline 조립하고 공식 v6 capsule(138,557,440byte/SHA1fead56e)을 새 불변 prefix `runtime-pilot-f292f3f987ed5e5822a5e3df61fd3dbf`에 단회 비활성 설치했다. ARM CLI27·설치 핵심14모듈 SHA/35frame 등록·native 버전3/config dump·FD 없는 frontend 거절을 실제 확인했다. 임시 Pod/정책은 원래 UID로 정리하고 같은 새 inode/manifest/payload를 다시 열었으며 기존25설치/parent를 보존했다. 제품 core4+기존OIDC5개 Ready·설치 후→정리 후 UID/spec/image가 같다. **원래 capture/hook/VMA/GPU/source-S1/정산 수용은 아니다.** 기존 CPU image는 recovery-c34b29e 그대로다.

새 AMD venv offline smoke도 통과했다. 신규 pytest/전체/DB 시험·새 PG0, 이전490 재실행/합산0이다. 초기 공용 uv cache 읽기전용 조립exit1은 전용/tmp cache를 쓴 새 driver로 해결했고 native/wheel 재빌드0다. 과거 전체 Deployment4 가정의 조회 wrapper exit1도 보존했으며 설치 전 snapshot은 저장되지 않았으므로 사후 비교로 소급 증명하지 않는다. DB/Unknown/Credit/slot·source365 반출0이다.

다음 P1-O3/R2는 **이 설치물의 전체 원래 parent48link/추가6hook loader·부착→arm 이후 원래 성공 file birth의 실제 자기 VMA 표본→동일 seal/Raw COMMIT/current·miss/소유 정리**다. 기존 열린 FD의 뒤늦은 채택·이번 설치/미부착 verifier 반복으로 대신하지 않는다. 중앙 수용 전 기존 CPU API의 새 profile 지원과 같은 source 공식 image/CAS 공급 필요성을 대조한다. 이어 독립 allocation/backing·GSP end/fence·위험 분리→같은 실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 같은 설치 여정→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 실제 미부착 VMA verifier6·관련490

[구현·실제/로컬 경계·다음 개발/시험](unattached-vma-verifier-qualification.md) · [검증](../evidence/unattached-vma-verifier-qualification-2026-10-23.json).

같은 Spark helper의 현재 권한/node/UID/boot·compiled/loaded module을 전후 확인해 빈 private 의존 map14개와 새 VMA 프로그램6개의 **실제 kernel verifier 수용·소유 FD 정리**를 완료했다. 고정40,843byte/SHA5112d919 코드·29명령 모두exit0다. 합성 Scope의 미부착 시험이며 hook/perf/link/pin·실제 VMA 표본·GPU 호출0, 제품 설치/호스트 파일/서비스/DB/Unknown 변경0·source365 반출0이다. 원래 source/S1·실제 capture·독립 allocation/end/fence·정산 수용이 아니다.

production builder를 재사용한 운영자 전용 고정 시험과 실패/현재성/소유 정리를 구현했다. 코드 안정 뒤9개 전체 TEST 파일 **490수집/490실행/490통과**(신규49/기존441)·1470phase·JUnit113.826초·source4083 동일·원래 pytest/driver exit0·실패/오류/skip0·경고2다. DB/새 PG·전체 프로젝트 수집/실행0·후보49/직전 결과 합산0이다. 초기 plugin 환경 누락·수집 전exit1은 보존했다.

다음 P1-O3/R2는 고정 제품 산출물의 전체 원래 parent48link와 추가6hook loader/부착·**arm 이후 원래 성공 file birth에서 실제 자기 VMA 표본→동일 native seal/Raw COMMIT/current·miss/소유 정리** 수용이다. 이전에 열린 actor FD를 나중에 채택하지 않고 필요 공급은 기존 불변 설치/CAS를 쓴다. 이번 미부착 검사를 반복하거나 GPU 반환으로 승격하지 않는다. 이어 독립 allocation/backing·GSP end/fence·위험 분리→동일 실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 같은 설치 여정→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 같은 native seal·VMA Raw COMMIT/사용자 연결·고유408

[구현·실제/로컬 경계·다음 개발/시험](original-vma-custody-integration.md) · [검증](../evidence/original-vma-custody-integration-2026-10-23.json).

기존의 정확한 Root 수집기/native/file maps를 합성하는 명시 VMA 프로파일을 연결했다. 기본/옛 profile은 유지하며 같은 S1 arm/seal/read·Raw COMMIT 뒤 해석·원래 사용자 객체와 기존 API/archive/head/ACK·키 없는 재전송을 재사용한다.35frame/351,632byte·54link이고 새 source/회계기/API/SQL0이다. clone 부모/backing·전체 FD/VMA·물리/회계 권위는 부여하지 않는다.

주 회귀19대상(전체17파일·기존 함수2/4case)408수집/408통과 뒤 제품 코드 변경 없이 API TEST의 비영 hold 비교만 보강해2수집/2통과했다. 최신 수용은 변경 없는406+최신API2=**고유408통과**(신규69/기존339), 원시410수집/410실행/410통과·전체 프로젝트0이다. 주1224phase/1123.698초·보강6phase/50.374초·각 source4079 동일/원래 exit0·실패/오류/skip0·경고 각2·새 /tmp PG 정리다. 비영 hold는 별도 합성 실행 보호이며 실제 같은 GPU 정산이 아니다. 초기 수집 오류/샌드박스 소유자 setup 거절·후보45/18은 보존/합산0이다.

실제 cluster·BPF/perf/hook/VMA/GPU·옛 DB/Unknown 변경0·실제 TLS/mTLS0다. 다음 P1-O3/R2는 현재 환경/권한·추가6hook/10map 영향과 기존 승인 범위를 대조한 실제 loader/map/verifier·최소 자기 VMA 표본 적격성이다. 필요 제품 공급은 기존 고정 산출물/CAS 경로로 하고 로컬 통과를 옛 pilot 수용으로 바꾸지 않는다. 이어 독립 allocation/backing·GSP completion/end/fence·위험 분리→동일 실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 같은 설치 여정→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 완료 ABI·로컬 COMMIT 연결·driver/서비스/미지원 hook 재시도·SQL/새 tenant Unknown 우회를 반복하지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 원래 VMA callback 세대·주소 재사용 로컬 구현·관련921

[구현·실패/경쟁/재시작 경계·다음 개발/시험](original-vma-callback-generations.md) · [검증](../evidence/original-vma-callback-generations-2026-10-23.json).

원래 file/NVFP·VMA의 open/close paired 관측과 같은 native admission/seal/Gap·전체 stamp CAS를 재사용했다. open은 부모/backing 미확인의 독립 세대이며 mmap/open/미결속 close를 구분한다. close 반환은 저장한 원래 세대만 완료하고 VMA를 재역참조하지 않는다. 앞선 close 반환 뒤에만 퇴역 주소를 새 mmap/open 세대로 예약/CAS 게시하며 원래 행은 보존한다. 알려진 VMA의 변경 file을 다른 file로 무시하던 새 후보의 검사 순서도 보정했다.

고정 source4068의 관련25개 전체 TEST 파일 **921수집/921실행/921통과**(신규111/기존810)·2763phase·JUnit148.823초·실패/오류/skip0·경고2·원래 pytest/driver exit0다. 초기61수집/13통과/1실패/47미실행(TEST frame 겹침), 보정 중61수집/34통과/1실패/26미실행(변경 file 읽기 순서), 후보61/160통과는 보존/합산0이다. 전체 프로젝트 수집/실행0·DB 시험/새 PG0·실제 cluster 작업0이다. 직전 실제 ABI 검증 이력은 보존하되 이번 실제 hook/BPF/VMA/GPU 수용으로 쓰지 않는다. 새 loader/capture/wire/source/API/SQL/중앙 회계 변경0·Unknown 변경0이다.

다음 P1-O3/R2는 같은 원래 native capture의 arm/seal/read·current/holder·Raw COMMIT에 mmap/callback 표를 통합하고 기존 사용자 backing 뷰에 원래 객체 신원으로 연결하는 것이다. 부분 read·누락/경쟁·응답 유실·holder/current 상실·재시작에서 Raw/Gap 보존을 시험하며 opaque pointer로 clone/backing을 추정하지 않는다. 이어 실제 loader 적격성/승인 범위 대조→독립 allocation/backing·GSP completion/end/fence·위험 분리→동일 실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 같은 설치 여정→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 완료 ABI·driver/서비스/미지원 hook·SQL/새 tenant Unknown 우회를 반복하지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 실제 ABI 코드 검증 완료·초기 mmap 로컬 구현·관련499

[구현·실제/로컬 경계·다음 개발/시험](original-vma-mmap-attempts.md) · [검증](../evidence/original-vma-mmap-attempts-2026-10-23.json).

사용자가 승인한 정확14,599byte/SHA709c34cd 코드의 기존 Spark helper 자기 메모리 검증을 완료했다. current 권한/UID/boot 전후·공개 VMA/file/mm/ops 타입·고정 module pin 검사29명령 모두exit0다. 이전 거절/pending 요청은 이력으로 보존하며 현재 승인 대기가 아니다. 새 hook/BPF/perf/VMA 표본·GPU/설치/서비스/제품/DB/Unknown 변경0·source365 반출0이다.

원래 live file/NVFP 전체 stamp·held file/mm 신원과 기존 native admission/seal/Gap를 재사용한 초기 mmap entry/성공·실패 반환 바이트코드 및 pointer 없는 행 판독기를 로컬 구현했다. 실패/pending/외부 작업자·NULL/opaque-private는 미확인으로 보존하고 CAS/한도/재사용/현재성 실패를 Gap로 남긴다. loader/capture/wire/source/중앙 회계 변경0이다. 관련17개 전체 TEST 파일 **499수집/499실행/499통과**(신규74/기존425)·1497phase·JUnit100.775초·source4062 동일·DB 시험0·전체0·후보41/직전378 합산0이다.

다음 P1-O3/R2는 원래 VMA open/close paired generation·clone/외부 이력과 fork/FD 전달/주소 재사용·NUMA/peer_io/지연·실패/CAS/holder-current/재시작 시험이다. 같은 opaque pointer만으로 backing을 채택하지 않는다. 이어 같은 native seal/Raw COMMIT/사용자 backing 연결·실제 loader 적격성→독립 backing/GSP completion/end/fence·위험 분리→동일 실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 같은 설치 여정→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 완료 ABI 승인·driver/서비스/미지원 hook·SQL Unknown 우회를 반복하지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 공개 BTF/기존 module pin 재사용·수집 선행조건

[구현·실제 선언/미실행 경계·다음 개발/시험](public-vma-abi-precondition.md) · [검증](../evidence/public-vma-abi-precondition-2026-10-23.json).

기존 bounded 공개 BTF 판독기와 compiled/loaded module pin을 재사용해 VMA192·file/mm/ops pointer·const·void open/close 타입·세 공개 함수 존재를 검사하는 내부 사전조건을 구현했다. 기본 export/file/task/Unix 모드·Raw/source/중앙 회계·물리 gate는 유지한다. 관련 **378수집/378실행/378통과**(신규64)/전체0·source4056 동일·DB 시험0·후보61/직전281 합산0이다.

실제 Spark의 현재 권한/UID/boot 전후 확인 뒤 module SHA/build·공개 BTF 선언을 조회했다(exit0/29명령). NVIDIA module BTF는 없으므로 private offset은 추정하지 않는다. 이 선언 조회와 새 production 코드 직접 검증은 다르다. 후자는 자동 검토의 구체 소스 반출 승인 부족으로2회 거절/실행0·14,599byte/SHA709c34cd·기존 Spark helper 자기 메모리 목적지 승인 대기다. 우회하지 않았으며 로컬 수집기 구현은 계속 가능하다. VMA 표본/hook/BPF/GPU 호출·권한/서비스/driver/DB/Unknown 변경0이다.

다음 P1-O3/R2는 승인 대기 중인 정확 코드/목적지의 자기 메모리 검증과 별개로, 원래 mmap 진입/성공 반환·open/close의 paired frame·VMA generation·원래 file/NVFP stamp 결속 수집기를 구현하는 것이다. 최초 mmap은 open과 별개로 관측하고 peer_io/private NULL·NUMA/지연 해제는 미확인으로 보존한다. FD 전달/재사용·동시/CAS·누락/오류·holder/current 상실·재시작을 시험한다. 이후 독립 backing/GSP completion/end/fence·승인된 물리/제어/예산 분리→동일 실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 완료된 SCM 양상/Root/backing/getter·미지원 내부 hook/ALL·서비스 중지·driver 교체·같은 방향 재승인·Unknown 우회를 반복하지 않으며 첫 배포판은 미완료다.

## v0.829 후속 이력 — 기존 file/getter 수명 재사용·공개 VMA 수집으로 진행

[구현·경계·실패/경쟁/재시작·다음 작업](original-user-import-backing-lifetimes.md) · [검증](../evidence/original-user-import-backing-lifetimes-2026-10-23.json).

같은 원래 DMA-BUF getter/birth/file/exporter 객체를 기존 사용자 backing 의무와 연결했다. 외부/pre-cut/실패·미관측 birth를 보존하며 같은 file을 공유해도 native origin 의무는 합치지 않는다. file/exporter/callback 반환을 전체 FD/VMA·위임·물리 반환으로 승격하지 않고 기존 COMMIT/current/holder·Raw/Gap·중앙 회계를 유지한다. 관련 **281수집/281실행/281통과**(신규40)/전체0·source4052 동일·새 /tmp fixture 정리·후보66 합산0이다. 새 원문의 로컬 API(TestClient)/archive/ACK·비영 hold 보호를 검증했으며 실제 TLS/mTLS/GPU 정산 수용은 아니다.

실제 Spark의 기존 승인 helper·현재 권한·node/boot를 전후 대조한 읽기 조회에서 공개 VMA 함수3개는 정확한 목록 항목이 있고 내부2개는 없다. BPF/perf·VMA 표본·GPU ioctl·권한/서비스/노드/DB/Unknown 변경0이며 현재 ABI/BTF/attach·전체 반환 검증이 아니다.

다음 P1-O3/R2는 목록에서 확인한 공개 VMA 세 지점의 실제 ABI/BTF 적격성과 초기 mmap·peer_io·NUMA·지연 해제 분기 계약을 확정하고 원래 generation 수집/연결을 구현·시험하는 것이다. FD 전달/재사용·누락/실패·CAS/현재성/holder 상실·재시작을 검증한다. 이어 독립 backing/GSP completion/end/fence·승인된 물리/제어/예산 분리→같은 실제 사용자 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 완료 getter/file 연결·미지원 hook/ALL/서비스 중지·방향 재승인·새 tenant/SQL Unknown 우회를 반복하지 않으며 첫 배포판은 미완료다.

## v0.829 후속 이력 — 기존 callback graph/의무 재사용·외부 수명 잔여

[구현·실패/경쟁/재시작·다음 개발/시험](original-user-resource-selection.md) · [검증](../evidence/original-user-resource-selection-2026-10-23.json).

기존 page/import/SGT/DMA graph와 정밀 reference/BackingObligation을 같은 원래 invocation/generation으로 연결했다. 외부 alias·task-only/미결속/실패를 버리지 않고 원래 객체·COMMIT/current/holder·Raw/Gap·archive/ACK/기존 회계를 유지한다. 관련292통과(신규34)/전체0·새 원문의 로컬 API/archive/ACK/비영 hold 보호·실제 cluster/제품/Unknown 변경0·새 source/hook/권위0다. 실제 TLS/mTLS 전송·GPU 정산/반환 수용으로 세지 않는다.

다음 P1은 원래 getter/birth/file/exporter 수명과 외부 FD/VMA/위임/지연 완료 연결·누락/재사용/실패/현재성/재시작 및 적격 실제 수집 지점 확인이다. 이어 독립 backing/GSP completion/end/fence·승인된 물리/제어/예산 분리→실제 LWS/GPU 비영 중앙 정산·다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 완료 callback 연결·미지원 hook/ALL/서비스 중지·동일 방향 재승인·새 tenant/SQL 우회를 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 backing 의무 재사용·외부 alias 보존

[구현·실패/경쟁/재시작·다음 개발/시험](original-user-backing-selection.md) · [검증](../evidence/original-user-backing-selection-2026-10-23.json).

기존 원래 Root/cut과 정밀 copied-policy replay의 BackingObligation을 재사용해 사용자 뷰를 연결했다. 외부/pre-cut/전이 alias·실패 descriptor·전체 native unresolved를 버리지 않고 legacy UserView/원문/Gap·COMMIT/current/holder·archive/ACK/Credit를 유지한다. 새 source/hook/권한/API/SQL/회계/권위0·관련302통과(신규33)/전체0·실제 cluster/제품 변경0다. 초기 합성 callback 누락 실패는 보존하고 제품 검사를 약화시키지 않았다.

다음 P1은 같은 원래 invocation/generation과 기존 system/contiguous-pages·import/SGT/DMA callback graph 연결/미결속·외부 alias·다중 resource·퇴역/지연·현재성·재시작 시험이다. 이어 독립 backing/전체 FD-VMA·GSP completion/end/fence·승인된 물리/제어/예산 분리→실제 LWS/GPU 비영 중앙 정산·다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 완료 Root/backing 선별·미지원 hook/ALL/서비스 중지·동일 방향 재승인·새 tenant/SQL 우회를 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 원래 사용자 cut/Root 연결 완료

[구현·실패/재시작·다음 개발/시험](original-user-root-selection.md) · [검증](../evidence/original-user-root-selection-2026-10-23.json).

새 관측기/권한 없이 기존 원래 pidfd/cut·동일 decoded Raw/lineage의 cut 이후 Root를 사용자 뷰에 연결했다. 다른 mode 형식·원문/Gap·기존 COMMIT/현재성/CAS·archive/ACK/Credit 보존·관련209통과(신규35)/전체0·실제 cluster/제품 변경0다. source birth/PID/다른 decode로 helper를 채택하지 않고, 선별 도중 holder 상실 시 새 뷰를 남기지 않는다. 완료한 Root 선별을 다시 다음 작업으로 반복하지 않는다.

다음 P1은 원래 Root/client와 기존 allocation/reference/BackingObligation 연결 및 pre-existing/외부·공유/export alias·실패/재시작 시험이다. 이어 완전성 입증 가능한 backing/전체 FD-VMA·GSP completion/end/fence·승인된 물리/제어/예산 분리→실제 LWS/GPU 비영 중앙 정산·다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 새 tenant/SQL 우회·부분 RM 권위 승격·미지원 hook/ALL/완료 서비스 중지·동일 방향 재승인 반복0이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 새 관측기 없이 기존 S1 계보 연결

[구현·의미·다음 개발/시험](original-root-lineage.md) · [검증](../evidence/original-root-lineage-2026-10-23.json).

원래 Root/task/private-file/native-reference를 같은 Raw에서 파생 연결했다. 새 hook/원문/profile/API/SQL/회계·전역 gate0·기존 S1 COMMIT/전송/archive/ACK/Credit 경로 재사용·관련124통과(신규18)/전체0다. native Free와 Unix close/firmware 완료를 혼동한 초기 기대값 실패를 보존하고 각각 분리했다. 실제 GPU 수용으로 표시하지 않는다. 다음은 원래 pidfd/process cut UserView의 동일 Raw/cut 이후 Root 선별과 독립 backing/FD-VMA/GSP/end/fence·승인된 물리/제어/예산 분리다. 미지원 hook/ALL/서비스 중지·동일 방향 승인 요청을 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 승인 방향 구현 착수·실제 미적격을 숨기지 않음

[후보 구현·실제 지점 적격성·분리 설계·다음 작업](gb10-locked-client-candidate.md) · [검증](../evidence/gb10-locked-client-candidate-2026-10-23.json).

기존 pilot 보존·위험 분리 새 수용/GB10 독립 backend 방향 승인은 완료됐다. 기존 owned FD/current/miss/정리와 RM probe를 재사용한 bounded client 순회 건수 후보·관련321통과(신규104)/전체0다. 실제 Spark 후보 세 함수는 trace 가능 목록 일치0이므로 설치/실행하지 않았다. 조건을 더 추가하거나 미지원 지점을 강행하지 않으며 이 후보를 반환 backend 완료로 표시하지 않는다. 물리/제어/예산 분리와 원래 공개 wrapper의 client/객체/backing/FD-VMA·GSP/end/fence 경로 연결을 다음 P1 작업으로 유지한다. 동일 방향 재승인·ALL/서비스 중지·새 설치 우회 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 복구/수용 범위와 GB10 증거 호환성 분리

[현재 root 대조·경계·다음 조건](spark-headless-quiesce-acceptance.md) · [검증](../evidence/spark-headless-quiesce-acceptance-2026-10-23.json).

현재 root에서 WS1/610의 ALL0·4행/memory0과 Spark/580.178의 ALL2를 같은 ABI로 재확인했다. 서비스 중지/driver 교체 반복·생산/TEST/DB/source 변경0·pytest0/직전160 합산0이다. (A) 원래 적격 입력 또는 구체 위험 분리/새 수용 범위와 (B) GB10의 완전성 입증 경로/지원 실행 범위는 별개 조건이다. 부분 RM profile 승격·새 설치·SQL로 둘을 덮지 않는다. 이 재확인을 새 구현이나 물리 반환 수용으로 세지 않으며 첫 배포판은 미완료다.

## v0.829 후속 이력 — 승인된 두 서비스 quiesce/원복 실측·재승인 반복 해소

[실제 수용·경계·다음 개발/시험](spark-headless-quiesce-acceptance.md) · [검증](../evidence/spark-headless-quiesce-acceptance-2026-10-23.json).

Spark gdm/Ollama만 정상 중지→graphics2/0·기존 RM client4/memory0·자기 session 정리→정상 원복/graphics2를 실제 수용했다. node drain/reboot·driver/reset·runtime/storage/DB·새 권한/Pod/회계0·제품/DB149지문/Unknown1·180 보존·관련160통과/전체0다. 이 완료 승인을 다시 묻거나 같은 진단/driver 준비를 반복하지 않는다.

다음 P1-O3/R2는 독립 allocation/inventory/end/fence·전향적 S1/custody 및 원래 적격 입력 또는 구체 위험 분리/수용 범위 결정이다. 이번 제한 진단을 전체 반환·미래 실행 차단·기존 Unknown 복구로 확대하지 않고, 같은 실제 LWS/GPU 비영 정산·다중노드/P2 live→P3 최종 수용 순서를 유지한다. 첫 배포판은 미완료다.

## v0.829 후속 이력 — P1 원인/실제 영향 확정·우회 작업 반복 금지

[실측·회귀·재개 결정·다음 개발/시험](p1-current-admission-boundary.md) · [검증](../evidence/p1-current-admission-boundary-2026-10-23.json).

현재 두 GPU 노드는 정상이며 Unknown1/180µCredit의 tenant 전체 차단이 실제 원인이다. 예산 추가/다른 프로젝트도 해결하지 못함을 신규4/관련20통과·전체0으로 고정했다. 실제 중앙 raw/usage/정산0·원래 DB/제품 보존·mutation0이다. workstation1 비종료62/PVC Pod6·Spark 비종료14이므로 유지보수·재진입 차단·수용 대상 변경의 실제 영향을 먼저 확정해야 한다. 노드 GPU 요청0을 물리 반환으로 쓰지 않는다.

다음은 원래 적격 signed 복구 입력 또는 구체 위험 분리 운영 결정이며, 또 새 설치/tenant·보조 검증기/공급 반복으로 대체하지 않는다. 그 뒤 예약 전 S1/custody와 동일 실행의 실제 LWS/GPU 비영 정산·다중노드/P2 live→P3 최종 수용 순서를 유지한다. 이번은 회귀/진단 증분이지 차단 해제·첫 배포판 완료가 아니다.

후속 실제 영향 조사에서 Rancher4 모두WS1·Longhorn6의양노드복제/PDB중단허용0·Spark graphics2를 확인해, 두 노드 전체 중단이 아니라 Spark gdm/Ollama만의 정상 quiesce/원복 창을 먼저 검토하도록 좁혔다. RKE2/runtime/storage/DB·drain/재부팅 제외·실제중지0·pytest0/직전20합산0이다. 불필요한 driver 교체나 광역 disruption을 추가하지 않으며, 이 축소 범위도 Unknown 복구/독립 fence를 대신하지 않는다.

## v0.829 후속 이력 — R4 기존 역할 복원의 직접 catalog 대조·개인 호출 제거

[구현·실제 결과·다음 개발/시험](pilot-database-privilege-audit.md) · [검증](../evidence/pilot-database-privilege-audit-2026-10-23.json).

기존 역할/backup/격리 복원/재시작을 재사용해 owner·ACL·default ACL을 직접 대조하고 공식 CLI를 연결했다. 새 회계/권위나 운영 DB 수리0이다. DB 자체 ACL만 새 자기 fixture에 복원하고 object/default ACL 차이는 거절한다. PGHOSTADDR/PGSERVICE의 접속 우회와 전역 /tmp TEST의 타 작업 오인을 분리했다. 관련 고유189통과(주186+TLS 보완3)/원시192수집/전체0·실제 current catalog/보존본 로컬 복원·재시작/역할5/149지문 일치·원래 제품/Credit/Unknown 보존이다.

운영 password/membership·외부 원문/key/epoch/custody/RPO-RTO와 GPU 수용으로 확대하지 않는다. 다음은 P1 원래 적격 복구/구체 위험 분리→실제 LWS/GPU 비영 중앙 정산·다중노드/P2 live, P3 고정 규모/동시/in-flight·운영 공동 복구·최종 전수/RC다. 완료 공급/이번 로컬 복원을 반복하지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — R4 기존 공급 이력을 재사용한 실제 runtime 전환

[계약·실제 결과·다음 개발/시험](pilot-access-runtime-transition.md) · [검증](../evidence/pilot-access-runtime-transition-2026-10-23.json).

새 자격/회계/권위를 만들거나 원래 공급의 정확한 source/spec 검사를 느슨하게 하지 않고, 완료 parent/head/Secret UID에 image-only 전환을 결속했다. 기존 Installer/lock/내구 intent/CAS/Ready를 재사용했고 후속 reader 세대가 새 완료 부모를 받아들이도록 연결했다. 관련444(신규31)/전체0·실제 dry-run5/CAS5·새 Ready4/재검증 CAS0·DB149객체/역할5·Secret 비release/Unknown 보존을 수용했다. 과거 원본 수정·반복 build/import·강제 재시작0이다.

초기 NotReady는 성공으로 올리지 않고 같은 이력으로 검증을 재개했다. 완료 image 전환을 반복하지 않는다. 다음은 P1 원래 적격 물리 복구/구체 위험 분리·실제 LWS/GPU 비영 중앙 정산/다중노드/P2 live 여정, 필요한 공식 reader 재공급과 P3 동시/in-flight·운영 공동 복구/custody/RPO-RTO·최종 전수/RC다. 기존 signed Close/FD 공백·Unknown 차단을 새 source/tenant/SQL로 우회하지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — R4 실제 API-only upgrade 준비 결함 보정

[실제 원인·보정/미실행 경계·다음 개발/시험](pilot-access-runtime-projection.md) · [검증](../evidence/pilot-access-runtime-projection-2026-10-23.json).

현재 제품의 읽기 대조에서 worker3 준비는 성공하고 API만 기존 API-only materializer를 인식하지 못해 거절하는 결함을 확인했다. 초기 공급의 정확한 merge/copy helper를 재사용해 API-only Secret projection/mount를 보존하도록 보정했고, 같은 현재 입력의4개 메모리 준비 성공을 확인했다. 임의 구문·다른/중복 Secret·RW/노출 mount·worker/sidecar/init 직접 접근은 거절한다. 실제 서버 dry-run/CAS/Secret/제품·DB/GPU/Unknown·민감 원문 변경0이다.

새 권위/회계기 대신 기존 helper·CAS/공급 이력을 재사용한다. 관련413(신규24)/전체0이며 suffix bytes와 packaged877을 보존해 image 재빌드0다. 다음은 완료 reader 공급의 원래 parent/head/Secret UID에 runtime release 전환을 결속하고, 정확한 CAS·유실 재조정/경쟁/재시작·후속 reader 세대/Ready를 검증하는 것이다. 기존 plan의 source/spec/image 결속을 완화하거나 과거 이력을 편집하지 않으며 이 연결 전 실제 제품 전환은 하지 않는다. 이후 같은 설치의 서버 dry-run/공식 rollout·역할/Unknown 보존을 수용한다. source365 명시 반출 승인/과거235 공동 복구·P1 실제 LWS/GPU 비영 중앙 정산·다중노드/P2 live 여정·P3 운영 공동 복구/custody/RPO-RTO·최종 전수/RC는 남는다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — R4/R5 복구 CLI 후보 image 실제 반입/CPU

[실제 수용·경계·다음 개발/시험](pilot-recovery-image.md) · [검증](../evidence/pilot-recovery-image-2026-10-23.json).

직전 wheel7을 재빌드하지 않고 새877 image f542c21e를 offline으로 검증·TLS 전송한 뒤 workstation1 실제 containerd ref/content와 동일 image의 no-hostPath/no-GPU CPU smoke를 수용했다. 개발 호스트 image에서는 제품7/의존31/import42/console27/복구 help3을 검사했고, cluster CPU는 기존 canary import/동일 ID marker다. 제품4의 옛 image85c34049·UID/spec/Ready는 보존했다. 임시 전송 Secret1 CREATE/정리와 별개로 제품 rollout·제품 DB/Secret·GPU/Unknown 변경 및 민감 source365 반출은0이다.

기존 검증 wheel7·동일 공식 import/CPU/정리 journal을 재사용해 새 권위/회계기·과거 Gap 보정0이다. 관련275/전체0·기존 image37 보존·임시5개 UID 정리/별도 부재·감사152다. 다음은 정확 두 파일/지정 목적지의 명시 반출 승인→source365 실제 custody·같은 과거235 DB/archive/key reference·epoch/철회 계보 공동 복구다. 자동 목표 계속을 반출 승인으로 취급하지 않는다. 필요한 제품 전환은 현재 공급 head/역할/schema064/Unknown과 후보 image를 대조한 기존 공식 CAS 경로다. 완료 image 반입/CPU를 반복하지 않는다. P1 적격 원래 복구/구체 위험 분리→실제 LWS/GPU 비영 중앙 정산·다중노드/P2 live 여정과 P3 동시/in-flight·운영 공동 복구/custody/RPO-RTO·최종 전수/runbook/RC는 남으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 실제 R3 분리·현재064/DB 복구·새870초

[구현·실제 수용·보정·다음 개발/시험](pilot-database-restart.md) · [검증](../evidence/pilot-database-restart-2026-10-23.json).

DB 정상 grace 재시작 뒤 Ready인 worker restart2를 최초 기동0으로 거절하는 실제 결함에 R3를 적용했다. 기본 최초 검사는 유지하고 복구만 정확한 현재 count/컨테이너ID·원래 UID/controller/spec/image·새870초/표본 gap≤30/추가 변화0을 검사했다. 불변 StatefulSet template와 정확한 자동 SA admission 대조로 Pod별 이름 차이도 분리했다. 원래 intent 재DELETE0·새 회계/상태 권위0이다.

현재064 사본/격리 복원·종료 후149지문/역할5·API/worker/Secret/PVC·Unknown 보존·최신370통과/전체0다. 중단 로그503과 나중 TLS200의 공백·원래 부분 관찰을 숨기지 않는다. 실제 처리 중/GPU·전원상실/RPO-RTO·운영역할/외부공동 복구는 미수용이다. 다음 P1/P2 실제 실행/비영 정산·P3 지원 범위/동시/in-flight/custody/최종 전체 회귀/RC는 남으며 첫 배포판 미완료다. 완료한 정상 재시작/구간을 반복하지 않는다.

## v0.829 후속 이력 — 원래 intent 재사용 worker 복구·P1 차단 우회 없음

[구현·실제 결과·다음 개발/시험](pilot-worker-recovery.md) · [검증](../evidence/pilot-worker-recovery-2026-10-22.json).

P1의 원래 signed Close/FD 부재를 새 source/tenant로 우회하지 않고 독립 P3 idle worker3 복구를 수용했다. 기존 공급 guard/lock/journal·정확 UID/RV DELETE1회·같은 intent 읽기 전용 재개를 재사용한다. 새 Ready는 기존 조건을 만족해 restart 정책을 완화하지 않았다. 제품 API/Secret/DB/PVC·금융18테이블 보존·최신322통과/전체0다. LOCAL child crash/replay와 actual idle 교체를 실제 in-flight·GPU 정산·DB 장애 수용으로 확대하지 않는다.

완료 접근/세대/API·idle worker 교체를 반복하지 않는다. P1 적격 복구/구체 공유 위험 분리·실제 LWS/GPU 비영 정산·다중노드/P2 전체 사용자 여정, P3 지원 범위/동시·in-flight·DB/worker 장애·민감 복구/custody/RPO-RTO·최종 전체 회귀/RC는 남는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 우회 없는 client-go·실제 초기화 결함의 같은 대상 복구

[구현·실제 결과·다음 개발/시험](pilot-client-go.md) · [검증](../evidence/pilot-client-go-2026-10-22.json).

기존 image/공식 CLI·installer/guard/journal을 재사용해 정상 Service DNS/TLS/client-go와 CA/주소/UID 경계를 실제 수용했다. 새 권위·회계/host/RBAC·제품 spec 변경0이다. 빈 ingress의 API 생략과 fsGroup SGID 초기화를 필요한 위치에서만 보정했고 private 모드·matcher를 낮추지 않았다. 실패를 숨기거나 새 Pod/lease/tenant로 대체하지 않고 같은 대상으로 재개했다. 임시2개 UID 정리·제품/금융18테이블 보존·최신196통과/전체0다.

완료된 client-go/경계·동일 MAC/API 재시작을 반복하지 않는다. native token 만료 뒤 재공급은 기존 bounded 운영 경로로 처리한다. P1 적격 물리 복구/구체 위험 분리·실제 LWS/GPU/비영 정산·다중노드, P2 live 요약 성공, P3 고정 장애/복구·최종 전체 회귀/첫 배포판은 남는다. discovery를 실제 실행/반환/정산 권위로 승격하지 않는다.

## v0.829 후속 이력 — 만료/장애와 철회 거절을 분리한 동일 MAC/API 재시작 수용

[구현·실제 결과·다음 개발/시험](pilot-same-mac-restart.md) · [검증](../evidence/pilot-same-mac-restart-2026-10-22.json).

새 권위/DB 우회 없이 기존 SDK/중앙 감사·공급 guard/lock/intent로 동일 메모리 MAC의 만료 전403을 철회 직후와 새 API에서 실제 검증했다. API Pod1개 UID/RV DELETE만 수행하고 Deployment spec/Secret/worker/DB·금융18테이블을 보존했다. 조건을 느슨하게 하지 않으며 401/만료·503·연결/TLS 실패는 성공이 아니다. 관련198통과/전체0·새 package/image/SQL0다. API-only 검증을 GPU/DB/worker 장애 수용으로 확대하지 않는다.

다음은 P1 적격 물리 복구/구체 위험 분리와 실제 LWS/GPU/비영 정산·다중노드, P2 native/client-go·CA/주소/UID 거절과 P3 고정 장애/복구·최종 전체 회귀다. 완료 세대 공급·동일 MAC/API 재시작을 다시 개발하지 않는다. 첫 배포판/RC 미완료다.

## v0.829 후속 이력 — 기존 CREATE/CAS 재사용으로 reader 세대 재공급

[구현·실제 적용·경계·다음 개발/시험](pilot-reader-generation.md) · [검증](../evidence/pilot-reader-generation-2026-10-22.json).

새 권위/회계/임의 Secret 수정 대신 완료된 부모 plan/head와 원래 Secret UID를 결속하고 새 immutable Secret/API 참조1곳만 전환한다. token/새 epoch 외 키·대상·CA·reader ID·worker/공유 Secret은 보존한다. 이전 token 만료/API NotReady에도 복구 준비를 허용하되 불명 CREATE·CAS rebase 보호는 유지한다. 관련295통과·실제 같은 pilot 재공급/Ready·중앙 verify/activate·API 교체 후 기존 철회 lease 발급403·금융18테이블 보존을 수용했다. 새 image/SQL/host/RBAC·DB35/Unknown 변경0이다.

동일 옛 MAC의 재시작 후 거절·native/client-go/LWS/GPU·비영 정산·P3/전체 회귀/첫 배포판은 남는다. 원래 signed Close/FD 공백을 새 서명·반복 검색으로 채우지 않으며 P1 적격 복구 또는 구체 위험 분리를 먼저 해결한다. 완료 초기 공급/이번 세대 재공급은 반복하지 않는다.

## v0.829 후속 이력 — 원본 Secret export 제거·실제 API-only 공급/중앙 연결

[구현·실제 여정·한계·다음 개발/시험](pilot-access-actual.md) · [검증](../evidence/pilot-access-actual-2026-10-22.json).

`prepare-live`로 원래 DB/TLS/bootstrap Secret 사본을 만들지 않고 기존 현재 권한/prepare/CAS를 연결했다. 별도 상태 권위/회계 없이 같은 설치의 전용 Secret/API CAS·Ready·중앙 issuer/reader·원래 사용자 요청/승인/자격/철회/거절을 실제 수행했다. 금융18테이블/Unknown·공유 Secret/worker3/DB/PVC 보존·429관련 통과/전체0다. 최초-only 공급/새 키 생성을 반복하지 않는다.

native 요약은503·원래 LWS는 부재이므로 실제 UID chain/GPU/사용자 완결을 주장하지 않는다. proof300초/token3600초도 무한 활성으로 취급하지 않는다. 다음은 P1 원래 복구/물리 위험 경계와 실제 LWS/GPU/정산, P2 native/client-go·철회 후 제품 재시작·현재 token/epoch 공식 재공급이다. 관측 부재/과거 receipt를 권위로 승격하거나 새 tenant/source로 우회하지 않는다. P3/최종 전체 회귀/첫 배포판은 남는다.

## v0.829 후속 이력 — 원래 설치를 유지한 실제064·다음은 API-only 공급

[실제 전환·영향·다음 개발/시험](pilot-live064-upgrade.md) · [검증](../evidence/pilot-live064-upgrade-2026-10-22.json).

현재149지문이 복원 수용한 백업과 같아 새 dump를 만들지 않고, 기존 renderer/CREATE 이력·owner migrate/원래 bootstrap/check·updater CAS를 재사용해 같은 pilot 실제062→064와 제품4 Ready를 수용했다. 새 설치/tenant/회계·권위0·재build/import0·worker quiescence를 새 전제/완료 주장으로 만들지 않았다. Job3/공개 ConfigMap1은 원래 UID 정리·Secret 비release/DB/PVC/Unknown 보존·관련348통과/전체0이다.

다음은 같은 설치 API-only 초기 공급 실제 CREATE/API CAS/verify·중앙 reader/LWS/사용자 API/CLI 여정이다. 완료 image/064/backup/OS/reader 인증은 반복하지 않는다. P1 물리 증거/GPU/비영 정산·다중노드, P3 장애/key·epoch 회수/custody/RPO-RTO·최종 전체 회귀·첫 배포판은 남는다.

## v0.829 후속 이력 — 보정 image 실제 반입 수용·완료 build/import 반복 없이 DB 전환

[실제 수용·경계·다음 개발/시험](pilot-schema064-image.md) · [검증](../evidence/pilot-schema064-image-2026-10-22.json).

기존 wheel/Containerfile·전송/import/CPU/UID 정리 lifecycle을 재사용해875 image의 실제 공급을 끝냈다. local이전 이미지36 보존·실제 node ref/content·동일 ID CPU exit0·임시5개 정리/제품4 보존·관련399통과·전체0다. 새로운 권위/회계/host observer/노드 설정·제품/DB/Unknown 변경0이다. ACK와 CPU 성공은 물리 반환/실제 GPU·DB064/제품 rollout 수용이 아니다.

다음은 같은 pilot의 현재 source/backup·owner/5역할·영향/원복 대조 후 공식 CLI062→064 migrate/check·원래 bootstrap 보존, 제품 CAS·API-only 공급 실제 수용·같은 설치 사용자 여정이다. 완료 image/backup/OS/reader 인증을 이유 없이 반복하거나 새 source/tenant/SQL로 Unknown을 해제하지 않는다. P1/P3·최종 전체 회귀·첫 배포판 미완료다.

## v0.829 후속 이력 — 공유 Secret 키 발행/worker 재시작 대신 API-only 초기 공급

[설계 판단·구현·시험·다음 개발/시험](pilot-access-supply.md) · [검증](../evidence/pilot-access-supply-2026-10-22.json).

실제 RO 확인에서 네 역할 모두 공유 입력 full mount였다. Pod API 부재를 물리 종료로 해석하며 공유 Secret에 키를 발행하지 않는다. 접근 파일/설정 조각만 전용 immutable Secret으로 분리하고 원래 API1개 CAS·기존 materializer에 연결했다. 공유 Secret/worker3개/DB/TLS/release 원본은 그대로이며 불필요한 worker 정지/복구 조건을 추가하지 않는다. DB/TLS/release 원본은 매 기동 다시 읽으므로 자격 사본을 만들지 않는다. 기존 CREATE 이력/단일 writer·CAS intent/hash-chain을 재사용하며 새 권위/회계/키·중앙 활성화는 없다.

관련511통과·전체0·정적7·875payload/재빌드0·실제 RO7/Ready 노드2·제품4/image ref5947e17이다. 실제 CREATE/API CAS 수용은 아니다. 다음은 같은 pilot 보정 image/064 owner-check 실제 전환→이 공식 공급 실제 적용→중앙 사용자 여정이다. P1 실제 GPU/독립 증거/비영 정산·다중노드와 P3 외부 key/epoch 회수·장애/복구/최종 전체 회귀·첫 배포판은 남는다. 완료 작업/승인 반복·선택 기능 확장0이다.

## v0.829 후속 이력 — 기존 중앙 reader 재사용으로 설치 준비의 불필요한 agent 한정 제거

[계약·로컬 검증·다음 개발/시험](pilot-serving-access-inputs.md) · [검증](../evidence/pilot-serving-access-inputs-2026-10-22.json).

새 계층/회계기 대신 기존 provider factory에 공식 입력 준비를 연결했다. 중앙 LWS target에 가짜 agent/source를 요구하지 않고 원래 key/epoch·DB/TLS/bootstrap을 보존한다. 준비 성공은 실제 권한·LWS/GPU 수용이 아니며 API-only/현재성·CAS 경계를 줄이지 않는다. 입력 drift7/단일 생성 winner/실제 child 중단·새 CLI 재시작·LOCAL API3회 재구성/철회 후 거절을 확인했다. 최종467통과·전체0·정적7·wheel 재빌드0/875payload다.

다음은 installed 초기 Secret/API 공급 CAS다. worker full mount에 새 접근 키가 노출되지 않도록 projection 선행과 Secret→API 순서·원래 UID/응답 유실/경쟁을 기존 이력으로 처리한다. 같은 pilot064 owner/check·보정 image 공급과 실제 중앙 사용자 여정도 남는다. 완료 준비/backup 반복·선택 기능 확장0·P1/P3·최종 전체 회귀·첫 배포판/RC 미완료다.

## v0.829 후속 이력 — 정상 upgrade를 막는 owner 검사 순서·이전 import 계약 보정

[계약·재현/경쟁/재시작·설치물·다음 개발/시험](pilot-migration-owner.md) · [검증](../evidence/pilot-migration-owner-2026-10-22.json).

owner 거절이 DDL 뒤에 발생하는 실패를 재현하고 기존 잠금/검사/SQL 재사용으로 앞당겼다. 정상 prefix 재개·파일별 transaction은 유지한다. 현재40개 검사는 그대로이며 이전062에는 확인된 고정39개 import를 적용해 불필요한 현재 모듈 요구를 제거했다. 새 상태 권위/회계/force/지원 범위 확대가 아니다. 최종359통과·전체0·정적8·별도 offline 공식062→064/역할5·TLS72·Credit 중복0/DB 재시작을 수용했다.

다음은 같은 pilot 실제064 적용·owner/check와 공식 API-only `restricted-serving-reader-v1` 준비/키·epoch·namespace·CAS·재시작 연결, 같은 설치 사용자 여정이다. 이번 실제 cluster/DB/host/Unknown/DB35 변경·접촉0이다. P1 실제 GPU/독립 증거/비영 정산·다중노드와 P3 최종 수용·첫 배포판은 남는다. 완료 backup/이 보정 반복이나 새 agent/source/tenant 우회0이다.

## v0.829 후속 이력 — 최신 실제062 data-only 백업/복원 수용

[실제 범위·전송 실패/복구·결과·다음 개발/시험](pilot-current062-backup-restore.md) · [검증](../evidence/pilot-current062-backup-restore-2026-10-22.json).

최신 실제062의 동일 snapshot dump1,389,834bytes·새 /tmp149지문/원장/Credit/Unknown·계획 재시작 일치를 수용했다. 실패한 port-forward 부분2파일은 보존하고 동일 승인 목적지의 새 출력/기존 unprivileged SSH·원래 DNS/CA TLS로 완료했다. 관련53수집/call/통과·전체0·원본 DB/worker/Unknown/host/권한 변경0·DB35 접촉0이다. 새 기능 추가가 아니라 기존 공식 수집/복원 경로의 실제 검증이며 off-host custody/RPO-RTO/운영 활성화는 아니다.

다음은 같은 pilot062→064 owner migrate/check·역할 보존→API-only 공급/CAS·중앙 사용자 여정이다. 적용 시점의 현재성·쓰기 영향/원복·승인 범위를 대조하고, 완료한 data-only 복원을 이유 없이 반복하지 않는다. P1 실제 source-S1/GPU/비영 정산·다중노드와 P3 장애/custody/최종 회귀는 남는다. 첫 배포판/RC 미완료다.

## v0.829 후속 이력 — 독립 snapshot/dump 경쟁을 기존 경로 재사용으로 제거

[계약·실행·실제 한계·다음 개발/시험](database-backup-capture.md) · [검증](../evidence/database-backup-capture-2026-10-22.json).

공식 `capture-database-backup`/`verify-database-backup`과 기존 recovery journey를 같은 exported MVCC snapshot에 연결했다. 기존 snapshot·원장/Credit/balance/risk 검사를 재사용하고 새 회계/권위/SQL은 없다. 명시062/current064만 허용·source/CA/도구 drift 거절·새 private 출력5파일/최종 manifest·동시 한 winner·불완전 출력 보존/비재시도다. sequence 전후 차이는 거절하지만 동결/실제 복원 일치·WAL/RPO로 추정하지 않는다.

운영자가 별도 개인 dump driver를 조립하는 대신 기존 deploy CLI/공식 recovery journey를 사용한다. source profile와 최초 수집/실패 검증을 구분하고 민감 export 권한이나 정상 process 시작 조건을 낮추지 않는다.

별도 새 offline 설치의 공식 recovery verifier도 exit0·역할5/schema064/LOCAL TLS36·같은 수집→기존 custody/quarantine→실제 격리 restore/재시작 일치·복구 단계 회계 변경0이었다. 외부 anchor/journal/ENOSPC는 합성이다. Ubuntu client/libpq16.15 두 archive는 keyring→cached InRelease→Packages→deb→native 파일3개를 대조해 /tmp에만 사용·패키지 설치0이다. 번들 도구의 TLS 미지원 때문에 TLS를 끄지 않았다.

이번 actual cluster/API/live DB 재조회·새 민감 dump·실행 host/GPU/Unknown/rollout0이다. 개발 호스트의 공개 APT 자료/임시 도구 검증과 실제 pilot 수용을 구별한다. 기존 거절된 민감 목적지 export는 재시도/우회하지 않았다. 마지막 실제062/image5947e17/867과 개발064/875·LOCAL 테스트를 구별하며 actual custody/RPO-RTO/운영 복구 활성화는 미수용이다.

최종 관련10파일 **176수집/176 call/176통과**(신규31·기존145)·528phase·JUnit377.582초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. source3959 전후 동일·새 `/tmp/g95t.IoiDcrub` fixture 종료 pidfile0을 확인했다. 전체 프로젝트 수집/실행0·후보/실패 합산0·정적8 exit0·875payload/서버wheel1+기존6·새 offline 제품7/의존31/CLI27/import40·SQL001..064/lock/원본11/동결45/도구161/직전72·감사396 보존이다.

**다음 개발·시험:** 승인된 민감 목적지의 최신 실제062 수집→별도 새 /tmp 실제 restore·같은 snapshot의 원장/Credit/Unknown 비교·복구 보호→같은 pilot 실제062→064 owner migrate/check·공식 API-only 공급/CAS·중앙 provider/epoch·같은 설치 공식 사용자 요청/승인/발급/조회·거절/철회·제품 재시작이다. source062 snapshot은 기존 명시 upgrade 검증으로 다루고 current064 custody/quarantine 입력으로 가장하지 않는다. 실제 LWS root UID chain/실행, P1 원래 source-S1/독립 물리 증거/GPU/LWS 비영 중앙 정산·다중노드와 P3 고정 동시/in-flight 장애/외부 custody/RPO-RTO·최종 안정 전체 회귀는 남는다. 완료 reader 공급/인증·OS/과거 archive 복원 반복·DB35/Unknown/새 source-tenant/timeout 우회0·**첫 배포판/RC 미완료**다.

## v0.829 후속 이력 — 기존 provider/공급 이력을 재사용한 실제 reader 인증

[계약·실제 결과·한계·다음 개발/시험](serving-reader-native-probe.md) · [검증](../evidence/serving-reader-native-probe-2026-10-22.json).

기존 provider의 fixed TLS/SSR/SSAR와 installer의 원래 잠금·완결 CREATE 이력을 재사용한 probe 운영 명령을 추가했다. 새 권한/SQL/회계/상태 권위·별도 namespace 생성0이다. 전용 reader의 실제 native bearer 인증을 공식 probe 두 process로 검증했다. SSR4·SSAR136(각 round 허용5/거절29)·namespace GET8·bounded LIST4가 통과했고, 원래 공급 UID5개/정확 권한·11event/head는 유지됐다. TokenRequest1회/600초 probe 자격은 private 파일에만 공급한 뒤 파일을 제거했다(서버 철회/실제 만료 검증 주장은 없음). 목록은 StatefulSet0/Pod0, 별도 operator의 원래 이름 LWS GET도 부재다. 실제 금지 API 요청/모든 권한·LWS UID chain·중앙 provider 활성화/사용자 여정은 아직 미수용이다.

제품 Deployment4 UID/image ref/Ready 보존·DB/Secret/기존 workload/host/GPU/Unknown/회계 변경0·live schema/이미지 payload/중앙 binding 재조회0·마지막 실제062/image5947e17/867이다. 부재나 probe 성공을 GPU 반환/fence/Unknown 해제로 해석하지 않는다.

최종 관련7파일 **201수집/201 call/201통과**(신규22·기존179)·603phase·JUnit249.990초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. source3955 전후 동일·새 `/tmp/g94t.69fQyova` fixture 종료 pidfile0을 확인했다. 전체 프로젝트 수집/실행0·후보22 합산0·정적7 exit0·874payload/기존wheel7 SHA 재사용·재빌드0·보호 SQL001..064/lock/원본11/동결45/직전117·감사72 보존이다.

**다음 개발·시험:** 최신 backup 목적지 권한/custody·동일 시점 복구 보호→같은 pilot 실제062→064 owner migrate/check→공식 API-only 공급/CAS→중앙 provider/epoch·같은 설치 공식 API/CLI 요청/승인/발급/실조회·비소유자/CA/주소/UID 변경 거절/철회·제품 재시작이다. 실제 LWS root UID chain/사용자 실행도 필요하다. 기존 dump 거절 재시도/우회·완료 reader 공급/인증/OS/과거 archive 복원 반복0이다. P1 원래 source-S1/독립 물리 증거/GPU/LWS 비영 중앙 정산·다중노드와 P3 고정 동시/in-flight 장애/custody/RPO-RTO·최종 안정 전체 회귀는 남는다. DB35/Unknown 우회0·**첫 배포판/RC 미완료**다.

## v0.829 후속 이력 — backup과 독립적인 전용 reader 공급 수용

[계약·운영·실제 경계·다음 개발/시험](serving-reader-supply.md) · [검증](../evidence/serving-reader-supply-2026-10-22.json).

SA UID/토큰을 먼저 요구하던 최초 공급의 순환 의존을 분리했다. 기존 RBAC factory/installer·정확 권한 일치·원래 이력 재생을 재사용하며 새 회계/SQL/권위는 없다. 공식 create-only 공급으로 전용 ServiceAccount/Role/RoleBinding/ClusterRole/ClusterRoleBinding **5개를 실제 생성·보존**했다. 기존 installer의 현재 권한/대상·불변 CREATE 이력/잠금을 재사용하고, 재실행 새 intent0·원래 UID/head를 확인했다. 선택 SubjectAccessReview34는 허용5/거절29 모두 일치했다. 토큰 발급/reader 인증·SSR/SSAR/모든 권한·실제 금지 요청 수용은 아니다. 제품 Deployment4의 UID/image ref/Ready 보존·DB/Secret/기존 workload/host/GPU/Unknown/회계 변경0이며 live schema/이미지 payload 재조회0·마지막 실제062/image5947e17/867이다.

관련6파일 **179수집/179실행/179통과**(신규44·기존135)·537phase·252.118초·실패/오류/skip0·경고2·원래 pytest/driver exit0다. 전체 수집/실행0·후보41/3/107 합산0·정적8 exit0·874payload/서버wheel1+기존6·SQL001..064/lock/원본11/동결45/직전90·감사117 보존이다.

**다음 개발·시험:** 설치 완료 RBAC를 반복하지 않고 실제 SA UID·native endpoint/CA 결속→제한 토큰 공급·현재 신원/SSR+SSAR 검증을 독립 진행한다. 최신 민감 backup 목적지 권한/custody·동일 시점 복구 보호 후 실제062→064 owner migrate/check·공식 API-only 공급/CAS·같은 설치 공식 API/CLI 요청/승인/발급/조회/거절/철회·재시작을 수용한다. 기존 dump 거절 재시도/우회0이다. P1 원래 source-S1/GPU/LWS 비영 중앙 정산·다중노드, P3 고정 동시/in-flight 장애/custody/RPO-RTO·최종 안정 전체 회귀는 남는다. DB35/Unknown 우회0·**첫 배포판/RC 미완료**다.

## v0.829 후속 이력 — 개인 upgrade driver 대신 기존 공식 설치 경로 재사용

[구현·실제 한계·다음 개발/시험](installed-pilot-upgrade.md) · [검증](../evidence/installed-pilot-upgrade-2026-10-22.json).

기존 verifier의 `--upgrade-from-wheel-dir`로 이전062/현재064를 각각 offline 설치하고 같은 DB의 공식 migrate/bootstrap/check·역할·Credit 중복 방지·구버전 거절·재시작을 수용했다. 별도 migrator/회계/권위 대신 기존 snapshot/verifier와 세션 잠금을 재사용한다. 잠금 밖 역할 provisioning red1을 보정했으며 전체 CLI 단일 transaction이나 actual 운영 DB 수용으로 확대하지 않는다. 고정 진단 단계만 공개하고 DSN/argv/원문 stderr는 출력하지 않는다.

관련10파일226수집/call/통과(신규36)/678phase/347.887초/exit0·전체0, 별도 공식 installed CLI 전환1회·역할5/경쟁2/LOCAL TLS76·source3946/874payload·서버wheel1+기존6/정적8·보호 자료/감사90이다. 이번 actual 호출/변경/rollout0·마지막 실제062/image5947e17/867 보존이다. 다음은 최신 backup 보호→실제 owner migrate/check·API-only 공급/CAS·같은 설치 LWS reader 여정이며, P1 실제 S1/GPU/비영 정산·다중노드와 P3 고정 장애/custody/RPO-RTO/최종 전수는 남는다. 완료 archive/같은 승인 반복·DB35/Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — TEST 전용 populated 조건과 실제062 복원 프로필 분리

[최소 구현·실제 경계·다음 시험](restore-database-upgrade.md) · [검증](../evidence/restore-database-upgrade-062-2026-10-22.json).

시험용 graph11범주를 실제 백업에 강요하지 않는다. 기존053 기본값/조건은 유지하고 정확한062 checksum 프로필만 명시 선택한다. 임의 버전/추정 fallback·새 migration/회계/권위 없이 기존 migrator와 table/sequence·원장/Credit/Unknown 보존 검사를 재사용한다. 실제 기존 archive의 새 /tmp062→064·동시 migration/재실행/계획 재시작과148지문 보존을 확인했다. quarantine·미활성화 경계는 유지하며 과거 archive를 최신backup/운영역할/RPO-RTO·비영 정산 수용으로 승격하지 않는다.

관련9파일135수집/call/통과·신규22/405phase/341.533초/exit0·전체0·정적6·874payload/서버wheel1+기존6/offline CLI27이다. 현재 RO11명령의 주체/UID/boot·Ready4/image5947e17 일치·운영 DB/Secret/exec/DDL/rollout0·live schema 재조회0이다. 다음은 최신 backup 보호→실제062→064 owner migrate/check·공식 공급/CAS·같은 설치 실제 LWS reader 여정이다. P1 실제 S1/GPU/비영 정산·지원 다중노드와 P3 고정 장애/custody/RPO-RTO/최종 전수는 남는다. 완료 복원/같은 승인 반복·DB35/Unknown 우회0·첫 배포판/RC 미완료다.

## v0.829 후속 이력 — 기존 수명에 연결한 전용 LWS native reader

[구현·경계·다음 개발/시험](serving-access-reader.md) · [검증](../evidence/serving-access-reader-2026-10-22.json).

새 상태 권위나 회계기 대신 기존 provider/epoch/CAS/불변 이력·승인/세션/단기 자격/API TLS를 재사용했다. 전용 신원·SSAR34·현재 LWS/StatefulSet/Pod UID chain·응답 전후 권한을 검증하고 metadata만 공개한다. 임의 namespace 접두사는 제거하되 등록된 중앙 target·정확한 UID와 reserved namespace 경계는 유지한다. Pending 진단을 admission/할당·반환 권위로 승격하지 않는다. SQL064는 기존 provider의 배타적 대상만 추가하며 가짜 agent/source0이다. 미설치 RBAC5·SSAR 음성표는 실제 grant나 금지 요청 수용이 아니다.

관련31파일1038수집/call/통과(신규35)/3114phase/1738.444초/exit0·전체0, source3941/874payload·wheel2재빌드+기존5/새 offline CLI27·보호 자료/감사116이다. 실제 로컬 API/CLI/kubectl·재시작/철회·역사053→064 TEST와 마지막 실제062/image5947e17/867을 구별한다. actual 재조회/DDL/RBAC/host/GPU/rollout0이다. 다음은 현재 대상/기존 승인·backup 목적지 상태→실제062→064 전환/복구·owner migrate/check·공식 공급/CAS·같은 설치의 실제 reader/UID chain·API/CLI 발급/실조회/거절/철회·재시작이다. P1 실제 S1/GPU/비영 정산·다중노드와 P3 고정 규모/장애/최신 backup/custody/RPO-RTO·최종 안정 전체 회귀·첫 배포판/RC는 미완료다. 완료 작업/같은 승인 반복·DB35/Unknown 우회0이다.

## v0.829 후속 이력 — 가짜 agent 없는 중앙 LWS 접근 대상 연결

[구현·경계·다음 개발/시험](serving-access-targets.md) · [검증](../evidence/serving-access-targets-2026-10-22.json).

agent 필수 계약에 중앙 LWS를 억지로 맞추지 않고 기존 lease/현재 권한·CAS/멱등/감사·local probe에 중앙 group/attempt/LWS UID를 결속했다. SQL063은 기존 테이블의 배타적 대상/불변 pin만 추가하며 새 회계기/권위/가짜 source0이다. 기록된 최신 Pod 목록(빈 목록 포함)과 실시간 존재를 구별한다. 기존 Job/Pod native session을 잘못 열지 않도록 중앙 대상503·native LWS reader 미완료를 명시한다. 관련21파일790수집/call/통과(신규31)/2370phase/exit0·전체0·871payload/서버wheel1+기존6/새 offline CLI27을 검증했다. 실제 조회/DDL/rollout0·마지막actual062/image5947e17/867 보존이다.

다음은 전용 GET-only LWS/StatefulSet/Pod 현재 UID chain·native gateway와 같은 설치 공식 API/CLI 발급/실조회/거절/철회·재시작이다. 실제063 전환은 기존 승인/대상/영향·DB-owner migrate/check와 대조한다. 초기 실패·확인된 결함 뒤 중단과 최종 통과를 분리하며 반복 준비/승인이나 합성 fixture를 실제 수용으로 치환하지 않는다. P1 실제 S1/GPU/비영 정산·다중노드와 P3 최신 backup/custody·고정 장애/RPO-RTO·최종 안정 전체 회귀·첫 배포판/RC는 미완료다. DB35/Unknown/새 source-tenant 우회0이다.

## v0.829 후속 이력 — 신원 재생성 없이 접근 입력 공급·worker 비밀 격리

[구현·운영 경계](pilot-api-access-inputs.md) · [검증](../evidence/pilot-api-access-inputs-2026-10-22.json).

기존 bundle을 다시 render하는 대신 원래 bootstrap/DB/TLS/OIDC·보조 key/token을 그대로 보존한 private 사본에 기존 접근 어댑터만 붙인다. 새 key/agent/source/RBAC/authority/회계0이다. runtime4개는 자기 DSN, API만 접근 파일·개인 키를 mount하며 초기 관리자 Job의 full mount는 유지한다. 기존 updater는 legacy/정확한 projection을 보존한다. 관련8파일463수집/call/통과·신규41/1389phase/exit0·전체0·실제 변경0·runtime868/기존wheel7·보호 자료 보존이다. 초기 sandbox 실패는 별도 기록한다.

다음은 agent-backed Job/Pod 제한 접근과 별도인 중앙 LWS scope/attempt/member UID target 연결→같은 설치 공급/CAS·전용 reader 현재 신원/권한·공식 발급/거절/철회·재시작이다. 가짜 agent·새 tenant·Unknown 해제로 연결하지 않는다. P1 실제 GPU/S1·비영 정산·다중노드와 P3 최신 백업/custody·고정 장애/RPO-RTO·최종 전수는 별도 미완료다. 기존 승인/완료 공급 반복 없이 진행하며 첫 배포판 미완료다.

## v0.829 후속 이력 — P2의 무조건 gateway 거절을 실제 TLS 결속으로 대체

[계약·구현·다음 수용](pilot-access-gateway-tls.md) · [검증](../evidence/pilot-access-gateway-tls-2026-10-22.json).

실제 pilot의 issuer/reader/gateway 미구성·GET3회의 해당 project inventory scope0과 LOCAL의 무조건 거절을 구별했다. 기존 API의 cert SHA/키/listener를 그대로 사용하는 pilot gateway도 차단하던 조건을 구체 TLS 결속으로 대체했다. 새 issuer/회계/권한 권위는 없고 현재 owner/세션/철회/CAS·exact 서버/CA·중앙 usage/release를 유지한다. API 이외 process의 키 읽기/설정 전파를 분리하고 계정 projection은 이미 있는 API key 자격을 재사용한다. 제품 API 터널 연결 옵션을 client-go에 전달한 것처럼 보이는 export는 명시 거절한다.

관련9파일334수집/실행/통과·신규46/1002phase/exit0·전체0, 현재 wheel3 재빌드/원래4재사용·868 payload/31의존/27CLI를 검증했다. 실제 제품 변경·RBAC/키/host/GPU/정산0이며 원래 Unknown 문제를 이 변경으로 해결했다고 표시하지 않는다. 다음은 공식 Kubernetes API-only 공급과 전용 read-only 신원·같은 설치의 요청/승인/발급/거절/철회/재시작 실제 수용이다. P1/P3의 적격 증거·최신 백업/custody/고정 장애/최종 전수를 반복 문서나 합성 통과로 대체하지 않는다. 첫 배포판은 미완료다.

## v0.829 후속 이력 — 기존 승인 데이터 복구는 진행·현재성/승인 경계 분리

[실제 절차·잔여](pilot-authority-default.md#후속-기존-승인-백업의-실제-데이터-격리-복원) · [검증](../evidence/pilot-existing-backup-restore-2026-10-22.json).

새 민감 목적지의 자동 보안 거절을 제품/Kubernetes 권한 부족으로 설명하지 않는다. 새 live dump는 실행하지 않았지만 이미 승인된719449byte archive의 새 /tmp 실제 복원·schema062/149지문·재시작 지속성·손상 헤더 거절을 완료했다. 기존 감사/원장/Credit 경로만 재사용했고 원본 READ ONLY 전후2개149지문·Unknown 및 Ready4/PG UID·PVC/비release/OIDC를 보존·임시 UID4 정리했다. 관련5파일56수집/실행/통과·168 phase/exit0·전체0다.

이 archive는 현재 DB와 source 등록/감사/멱등성6개 지문이 다르다. 오래된 실제 데이터의 성공적인 로컬 복원, 최신 source와 일치하는 백업, 외부 custody/권한 회전, 서비스 복구 활성화/RPO-RTO를 각각 구별한다. 추가 조건을 만들어 P1 실행을 대신하지 않으며 TEST fixture의 source/키/anchor를 실제 수용에 끼우지 않는다. 다음은 새 목적지 명시 승인 후 최신 READ ONLY dump/별도 새 /tmp restore·동일 시점 지문 대조 및 실제 외부 custody다. P1 적격 복구/구체 공유 물리 위험 분리·실제 source-S1/GPU/비영 정산/다중노드·동일P2 공식 사용자·고정P3 장애/최종 전수는 남는다. 완료 작업 반복/Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 같은 설치 rollback·재적용/idle worker 보존 완료

[실제 범위·운영 절차](pilot-authority-default.md#후속-실제-rollback과-worker-pod-교체-보존) · [검증](../evidence/pilot-rollback-restart-2026-10-22.json).

이미 cache에 있는 두 image로 공식 rollback→재적용 CAS10/각 Ready4·같은 요청 replay 쓰기0을 검증했다. idle control-worker3개 교체·실제 역할12/API64·143table/6sequence를 포함한 READ ONLY DB snapshot4개의 전체 hash/원장/Credit·Unknown 보존과 임시 UID8개 정리를 확인했다. 재빌드/반입0·새 authority/회계0이다. private 어댑터의 생성/관찰 release pin을 원래 UID 정리에 무조건 적용하지 않게 분리했고 LOCAL 조건6개로 현재 권한/boot·UID/비release 보호를 확인했다. 제품 pytest/전체0·이전350 합산0이며 in-flight crash/GPU fence/RTO-SLA 수용은 아니다.

다음 독립 P3는 같은 managed DB의 민감 backup/private 목적지 대조→새 /tmp PG 격리 restore·원장/Credit/Unknown/외부 source·격리/RPO-RTO다. live DB중단·migrate·복구 activation을 앞세우지 않는다. P1 원래 적격 복구/구체 공유 물리 위험 분리·실제 source-S1/GPU/비영 정산/지원 다중노드와 동일P2 공식 사용자/복구·고정P3 동시/in-flight 장애/최종 전수는 남는다. 완료 rollback/공급/OS/ALL/같은 승인 반복·Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 과거 Unknown과 독립적인 실제 공급/CAS 배포 완료

[실제 범위·다음 검증](pilot-authority-default.md#후속-실제-반입과-공식-cas-배포-수용) · [검증](../evidence/pilot-authority-rollout-2026-10-22.json).

추가 승인/원래 Unknown 복구를 공급 선행조건으로 늘리지 않고 실제 TLS/import/ref-content/CPU smoke→공식 dry-run5/CAS5/Ready4→실제 DSN 격리4/설치 check5/schema062→전후 API32/Unknown 보존과 임시 UID7개 정리를 끝냈다. 기존 중앙 보호/현재 주체/UID/RV·비release/OIDC·DB35는 유지했다. private wrapper는 기존 공식 transport/lifecycle/CAS/installer 함수를 호출하며 제품 코드 overlay나 새 권위/회계는 없다. 최초 조회 추정/이른 terminal·부재 확인 실패는 보존했다.

다음 독립 수용은 같은 설치의 기존 공식 rollback→재적용·worker 재시작 때 역할/설정·Unknown/원장/Credit 보존이다. 같은 공급/준비/OS/ALL/승인을 반복하거나 이를 P1 GPU 완료로 바꾸지 않는다. P1 적격 원래 복구/구체 공유 물리 위험 분리·실제 source-S1/GPU/비영 정산/다중노드, 동일P2 공식 사용자/복구와 고정P3 동시·장애·backup/RPO-RTO/최종 안정 전수는 남는다. 선택 기능 확대·Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 완료한 탐색 종료·독립 배포 공급 경로 계속

[범위·후속 계획](pilot-authority-default.md#후속-offline-이미지와-양-노드-보존-journal-확인) · [검증](../evidence/pilot-authority-image-2026-10-22.json).

양 노드의 명시 보존 journal108/282행에서 원래 실행 UUID를 찾지 못했다. 이 범위의 같은 탐색을 반복하거나 새 서명을 과거 증거로 만들지 않는다. 추가 승인 문제가 아닌 P1의 원래 적격 증거/구체 공유 물리 위험 분리 문제와 독립적인 서버 공급을 구분한다.

직전 수정의 현재 wheel7/867·기존 base만으로 offline image `local-v0829-authority-5947e17`를 완성하고 전체 설치 payload/dependency31/CLI27·설치된 기본값·관련350 수집/call/통과·1050 phase/exit0를 확인했다. 기존 image35/source2107·보호 자료/직전114 봉인 보존, 첫 runner 경로 setup 오류는 별도다. 생산/TEST 변경0·전체/반입/rollout/RC0이다.

다음은 P1 과거 복구를 선행조건으로 추가하지 않고 기존 승인 TLS/containerd import/ref-content/CPU smoke→공식 Secret/제품4개 CAS rollout→실제 역할/check/API/CLI/worker·UID/Unknown 보존을 수용한다. P1 실제 source-S1/GPU/비영 정산·다중노드→동일P2 사용자/복구→고정P3/RC·최종 안정 전수는 별도 미완료다. 같은 승인/완료 준비·OS/ALL 반복, 새 회계·선택 기능·Unknown/DB35 우회0이다.

## v0.829 후속 이력 — 설정 누락에 의한 중앙 증거 검증 비활성화 제거

[최소 보정·실제 경계](pilot-authority-default.md) · [검증](../evidence/pilot-authority-default-2026-10-22.json).

새 설정 조건을 늘리지 않고 pilot의 누락/null도 기존 Postgres current-head 검증기를 기본 사용하게 했다. local fixture는 유지하며 미지원 선택만 외부 구성 전에 거절한다. LOCAL200 실패2→생산2/신규TEST1·관련210/신규46·630 phase/exit0·정적5·서버 wheel1+기존6/전체867·새 offline CLI27이다. 기존 현재 권한/CAS/독립 source/원자 회계·서명 이력은 같다.

실제 원래 group의 publisher/사용 보고/link/settlement 공백은 단순 재전송의 근거가 아니며, 새 source로 소급 증명하지 않는다. 현재 image829는 이미 명시적 중앙 provider여서 이 결함이 현 차단의 원인이라고 주장하지 않는다. 실제 변경/rollout·Unknown 해제0이다. 다음은 적격 원래 driver/end/fence·전체 FD-VMA/위임 수명에 의한 복구 또는 구체 공유 물리 위험 분리→현재 scope/한 원래 live frame의 source-S1/GPU/LWS 비영 중앙 정산/다중노드→동일P2/P3/RC·최종 안정 전수다. 완료 설치/OS/ALL·같은 승인·새 tenant 우회·선택 기능 확대0·첫 배포판 미완료다.

## v0.829 후속 이력 — 기동 설정 불일치 해소와 중앙 실행 차단 구분

[실제 결과·다음 작업](current-node-cohort.md#후속-새-current-prefix의-first-준비와-전체-설정-결속) · [검증](../evidence/current-startup-binding-2026-10-22.json).

이미 승인된 범위로 새 current prefix에 공식30dir/CNI6를 준비·보존하고 UID2개를 정리했다. 기존 source/key/archive를 재사용한 실제 full operator/resource/kubelet compiler가 통과했으며 관련110/330 phase/exit0·정적4다. 공급/키 재발급·권한 증설·같은 승인 질문 없이 옛770 참조 문제를 해소했다. 생산/TEST 변경0·전체0·기존 host24/제품4+OIDC1/image829/보호 자료 보존이다.

최신 GET9의 Unknown6/held180·차단·quota2/2와 만료 Ready5는 설정 검사와 별개다. 기동 준비가 됐다고 중앙 admission을 우회하지 않으며, 실행 가능 조건 없이 새 native owner를 열었다 닫는 검증도 반복하지 않았다. 다음은 원래 적격 driver/end/fence·전체 FD-VMA/위임 수명으로 중앙 복구 또는 구체 공유 물리 위험 분리→현재 scope·하나의 원래 live frame에서 actual source-S1/사용자 GPU/LWS 비영 정산/다중노드→동일P2/P3/RC·최종 전수다. 새 선택 기능/회계/강제 해제0·첫 배포판 미완료다.

## v0.829 후속 이력 — 옛 조립 대상과 최신 source cohort 불일치 해소

[실제 원인·현재 설치·다음 작업](current-node-cohort.md) · [검증](../evidence/current-node-cohort-2026-10-22.json).

legacy770의 필수 모듈 부재와 별도 보존867/current12파일 차이를 실제 manifest로 대조했다. 부분 모듈 패치나 옛 prefix 덮어쓰기 대신 current867 전체를 두 architecture로 offline build·검증하고 Spark의 새 content prefix에 FIRST 설치했다. 관련226/678 phase/exit0·최종 정적4, 원래 UID2개 정리·독립 full SHA/import9·ARM CPU smoke·기존 host24/제품4+OIDC1/키·원문 보존이다. 새 권한/Source·S1/GPU/회계·image829 rollout0다. 초기 namespace 혼동/옛scope GET/timeout·imports/정적 명령 실패는 별도 보존한다.

다음은 이 새 current prefix의 필수 FIRST 경로/CNI에 원래 source/key/외부 archive를 결속한 같은 원래 live startup/Begin/Ready·member/source-S1/Raw/archive/ACK와 적격 독립 반환·같은 사용자 정산/다중노드→동일P2/P3/RC다. 만료 Ready/Unknown을 새 namespace/source/project/tenant로 우회하지 않는다. 완료 cohort/옛 prefix 공급/OS/ALL·같은 승인/닫힌 owner 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 명시 입력을 무시하던 기동 조립 누락 보정

[원인·최소 보정·실제 검증](original-selected-asset-binding.md) · [검증](../evidence/original-selected-asset-binding-2026-10-22.json).

옛 외부 파일이 존재하는 것을 확인하고 다른 prefix를 막는 조건을 만들지 않았다. 공식 frame의 prefix 치환만으로는 별도 명시 key/image 선택이 연결되지 않아2실패를 재현했다. 기존 선택을 순수 결속하는 생산1/호출1개만 추가했고 전체 compiler/current/custody/native/중앙 회계는 유지한다. 관련242/신규21·exit0·정적4다. 실제 현재 runtime/infrastructure/kubelet·원래 key2/이미지2 검증과 최종 binder 메모리 적용은 host 쓰기/복사·기동·권위0이다. 임시 harness/TEST 오류는 별도 보존한다.

다음은 이 현재 입력을 같은 원래 live FIRST frame의 Begin/Ready·member/source-S1/Raw/archive/ACK와 적격 반환·같은 사용자 중앙 정산/다중노드에 연결하는 것이다. 완료 source/키/layout/CNI 공급·OS/ALL·같은 승인·옛 owner 채택을 반복하지 않고 Unknown 우회0·동일P2/P3/RC·최종 전수까지 목표를 유지한다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 승인으로 실제 CNI FIRST 공급 진행

[실제 범위·다음 작업](original-cni-first-supply.md) · [검증](../evidence/original-cni-first-supply-2026-10-22.json).

동일 승인 안에서 현재 Canal CA/native TLS를 인증하고 기존 공식 CLI로 비활성 prefix에 CNI6파일을 공급했다. 새 권한/자격 복사·공급 CNI 실행/네트워크 설정·서비스·회계 변경0이며 정확한 prefix RW/cap1/통신 차단·원래 UID2개 정리와 독립 RO pin 검증을 완료했다. 생산/TEST 변경0·기존 관련60/180 phase/exit0·정적4다. 소스/보호 자료/옛 봉인·host23/제품4+OIDC1 보존·전체0다.

다음은 원래 operator/runtime/kubelet/source/키/layout/CNI의 actual startup/S1·Raw/archive/ACK 결속과 적격 독립 반환·같은 사용자 정산/다중노드→동일P2/P3/RC다. 완료 source/키/layout/CNI 공급·OS/ALL·동일 승인은 반복하지 않으며 Unknown과 누락 이력은 새 tenant/project/source로 우회하지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 현재성 누락 보정·신규 source 대신 기존 신원 재사용

[계약](allocation-source-current.md) · [검증](../evidence/allocation-source-current-2026-10-22.json).

기존 allocation current의 file/key/token 교체 누락을 보정하고 공식 명시 GET-only 점검을 연결했다. local current/close에 네트워크 조건을 추가하지 않았고 count를 Ready/head/ACK 권위로 쓰지 않는다. 관련296/신규33·별도 기존 native-key28·각 exit0·정적4다. 실제 기존 boot source4개를 찾아 새 등록/회전0·allocation revision3/TLS GET3·196파일을 보존했다. 정확한 prefix/outbox만 RW·cap1/API-only의 승인 범위에서 native journal 키2개만 준비하고 UID2개를 정리했다. source 키·등록은 불변이다.

다음은 기존 source/원래 key/layout의 필수 입력→원래 startup/S1·실제 Raw/ACK와 적격 반환·같은 사용자 중앙 정산이다. 완료 공급/등록/키 준비를 반복하지 않는다. 기존 Unknown은 새 source/project/tenant로 우회하지 않고 동일P2/P3/RC·최종 전수까지 첫 배포판 목표를 유지한다.

## v0.829 후속 이력 — source 조립의 남은 순환 의존 제거·실제 설치 준비

[계약](first-observation-preflight.md#공식-source-조립과-실제-first-준비-후속) · [검증](../evidence/original-observation-source-binding-2026-10-22.json).

v2에도 반환 source3개를 요구하던 공식 조립 loop를 기존 v2/v3에 맞췄다. v3 선언/driver/독립 source·전체 compiler/current/ALL·중앙 회계는 그대로다. 관련264/신규19와 별도 기존 준비50·각 exit0·정적4다. 실제 Unknown 차단과 read-only host mount를 구분했다. 같은 승인보다 좁은 prefix RW·cap1·통신 차단으로 공식 빈 디렉터리30개를 준비하고 UID2개를 정리했다. 최종 readonly가30 pin·host23·제품4+OIDC1/UID/spec/Ready5 보존을 확인했다. wrapper의5/4 계수 실패와 readonly 실패는 별도 보존한다.

추가 승인·권한 증설 없이 독립 구현과 실제 FIRST 준비를 진행했다. 다음은 원래 source/startup·실제 Raw/archive/ACK와 적격 반환·중앙 LWS 정산이다. 빈 경로나 새 source를 Unknown 우회·권위로 사용하지 않는다. 동일P2/P3/RC·최종 전수는 남으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 관측 준비에 반환용 ALL을 중복 요구하던 공식 경로 분리

[구현·검증 범위](first-observation-preflight.md) · [검증](../evidence/first-observation-preflight-2026-10-22.json).

새 실행/driver/권위 profile을 늘리지 않고 기존 v2/v3 계약을 재사용했다. 전체 operator template를 다시 검사해 v2는 명시 관측 readonly compatibility, v3는 기존 필수 ALL이다. 새 readonly 보고 tag는 실행 모드가 아니다. 실패 fallback·diagnostic 승격·admission/권한/물리/회계 완화0이다. 관측 준비가 물리 반환 권위에 먼저 의존하는 순환을 공식 startup 한 곳에서 분리했다.

관련245/신규27·735 phase/exit0·정적4, 혼합 TEST 정책+실제 ARM metadata의 GSP/V6·current27·효과0·host/제품 보존을 대조했다. 실제 source-S1/사용자 정산은 아직0이다. 후보/loader/owner 실패·감사80+44+44+43·다른2099/보호 자료/옛34를 보존한다. 다음은 실제 독립 operator 입력→원래 source/S1/Raw/ACK·적격 반환·같은 사용자 중앙 정산→동일P2/P3/RC다. v2를 첫 배포판 종료 조건의 대체물로 삼지 않는다.

## v0.829 후속 이력 — 종료한 원래 실행에 live timer를 요구하던 조건 분리

[구현·검증 범위](original-retired-launch-fence.md) · [검증](../evidence/original-retired-launch-fence-2026-10-22.json).

생성과 종료 조건 분리를 기존 fence에 적용했다. immutable Retired Close만 양성 원래 pidfd/cgroup 종료를 사용하고 live는 기존 armed 검사를 유지한다. 원래 full kernel custody/Root/current/claim·권한·journal/outbox/회계는 그대로며 live 실패 fallback·유효기간 연장·물리 반환 추정0이다. v2 readback null과 기존 v1 원래 digest replay를 분리했다.

LOCAL2실패 재현 뒤 생산3/신규TEST1·관련230/신규41·690 phase/exit0·정적4다. 시험 뒤 class 설명 한 문장만 정정·실행 로직 변경0을 대조했다. 감사34/다른2098 source·보호 자료/옛124+67 보존·전체/actual GPU0·image829/host/제품/DB35/Unknown 변경0이다. 다음은 원래 적격 driver/end/fence와 실제 source-S1·중앙 GPU/LWS 정산→동일P2→고정P3/RC다. 불필요한 live 조건은 제거하되 안전 경계·완료 범위는 유지하며 첫 배포판은 미완료다.

## v0.829 후속 이력 — 삭제 객체를 nlink0으로만 판정하던 가정 보정

[변경·실제 범위·한계](original-cgroup-deleted-end.md) · [검증](../evidence/original-cgroup-deleted-end-2026-10-22.json).

현재 kernel의 unlink 뒤 nlink2·같은 held FD의 커널 삭제 표시를 실제 진단했다. 기존 nlink0은 보존하고 원래 cgroup2/inode/정확한 표시·FD/policy 전후 일치로만 Retired를 읽는다. 경로 부재·실패를 양성으로 채우거나 새 MainPID/경로를 채택하지 않는다. 생산1/TEST2·최종 관련253/신규23·759 phase/exit0·정적4다. 실제 자기 cgroup/제한 자식에서 live→Empty→Retired·경로/FD 교체 거절과 원복을 수용했다.

첫 trial의 단언 실패/controller1과 조기 terminal0 오류·LOCAL1실패는 별도 보존한다. 감사124+67·다른2098 source/보호 자료/옛106+91·host23/제품4/Secret 보존·전체0·image829 변경0이다. 다음은 original claim/current·원래 driver/end/fence 결속→실제 source-S1/중앙 정산/다중노드→동일P2→고정P3/RC다. 완료 metadata/retired 판독·ALL/OS/공급 반복·Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 census를 막은 kernel tick0 가정 보정

[변경·실제 범위·한계](host-census-kernel-birth.md) · [검증](../evidence/host-census-kernel-birth-2026-10-22.json).

전체 host에 generic runtime의 비-PID1 tick0 거절을 적용하던 결함을 실제 거절/원인 진단·2실패로 확인했다. host 전용 parser는 같은 stat의 PF_KTHREAD를 확인해0을 보존하고 일반 runtime 정책·현재 권한/커널/회계는 유지한다. 생산4/신규TEST1·최종429/신규42·1287 phase/exit0·정적4다. 같은 승인 Spark에서 task2132/FD51230/VMA113338·전후 cut 일치·선택 major195/499 링크601/399를1.121140초에 확인했다. 고유 자원/물리 반환 증거가 아니며 역할/허용 범위를 자동 확장하지 않는다.

감사106+91·다른2095 source/보호 자료/옛57 봉인·host23/제품4/Secret 보존·전체0·image829 변경0이다. 이미 끝난 metadata census·ALL/OS/kernel/공급을 새 선행조건으로 반복하지 않는다. 다음은 적격 원래 driver/end/fence→실제 source-S1/중앙 정산/다중노드→동일P2→고정P3/RC다. Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 진단 추가 대신 제품 host census 경쟁 보정

[변경·비용·한계](host-census-membership.md) · [검증](../evidence/host-census-membership-2026-10-22.json).

late process/thread 누락4실패를 두 제품 경로에서 재현해 원래 membership/birth/cgroup 전후 cut을 공유했다. 소멸을 exit로 채우지 않고 FD/VMA·인프라 현재성까지 대조한다. metadata 비용/churn 거절을 명시하며 자동 재시도나 새 권위0이다. 두 cut은 원자 history·짧은 fork/ABA·queued 위임/물리 반환 증거가 아니다.

생산3/TEST3(신규파일1)·최종 관련341/신규32·1023 phase·실패/오류/skip0·exit0·정적4다. 좁은 proc의 real child/pidfd 포함1·full-host/GPU 수용0이다. 초기4실패·251/5/57·중간338·첫 감사 오류는 보존·합산0, 감사57/다른2093 source/보호 자료/옛 actual211+failed201 유지·전체0·image829 변경0이다. 다음은 원래 host/driver/end/fence 적격화→실제 source-S1/중앙 정산/다중노드→동일P2→고정P3/RC다. 완료 ALL/OS/진단 반복·Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 시험의 불필요한 watchdog0 조건 제거·제출/종료 실제 사례 수용

[최소 구현·실패 보존·다음 경로](queued-kernel-exit-qualification.md) · [검증](../evidence/queued-kernel-exit-qualification-2026-10-22.json).

실제 kernel의 기존 pending이 CPU callback gate였다는 공백을 구분했다. 같은 도구에 고정4M LCG·CPU gate0·같은16KiB/4096값만 추가했다. 초기 watchdog0 강제가 metadata5호출 성공 뒤 막던 시험 가정임을 확인해 노드 설정 변경 대신 알려진0/1을 정보로 기록한다. unknown은 context 전 거절하고 자동 fallback·제품/물리 gate 완화는 없다. 실패2와 수정 전94를 별도201자료로 보존했다. 최종96/신규24·288 phase·exit0·정적4, 같은 승인 실제 정상405/자식0/값/SDK 정리와 실패284/자식86/SDK 완료 없음의 두 Raw31·current28·자기 정리/host·제품 보존을 감사211로 확인했다. 다른2096 source/제품867/보호 자료·옛26 봉인·전체0·image829 변경0이다.

다음은 원래 Root/descriptor·위임/지연 수명·독립 end/fence/전체 FD-VMA를 대조한 적격 backend 연결→기존 공식 실제 source-S1/Raw/archive/headACK·유실/재전송/재시작→같은 사용자 비영 GPU/LWS 정산/지원 다중노드→동일P2 사용자/복구→고정P3/RC·RPO/RTO·최종 안정 source 전수다. event600/Root Free/SDK 정리를 물리·source 권위로 바꾸거나 원래 Open/current·ALL 검사를 우회하지 않는다. 완료 사례/OS/ALL/공급·같은 승인 재요청·새 회계/선택 기능/Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 kernel/capture 실제 결속·관측과 권위의 표시 분리

[구현·다음 필수 경로](kernel-root-free-capture.md) · [검증](../evidence/kernel-root-free-capture-2026-10-22.json).

같은 승인으로 GPU 전 원래 capture/user cut·pidfd부터 실제 kernel1/4096값·native404/Raw31·private fsync/current28·Root4 Free RX/consumer/status0와 자기 정리/host·제품 보존을 확인했다. 추가 hook 종류/권한/host 설치/OS/제품 공급·DB35/Unknown 변경0이다. 생산1/TEST3에서 기존 미해결을 지우지 않고 같은 Raw의 Root별 RX/consumer/성공 status 관측만 분리했다. **최종 관련8파일127 수집·실행·통과/신규9·381 phase·실패·오류·skip0·exit0·정적4**이며 지정9파일/231 deselect와 옛65/후보16·18/전체 회귀를 합산하지 않는다. 다른2093 source·새 PG 정리·실제108/최종26자료 감사·새 전체0·image829 미반영이다.

다음은 기존 공식 source/S1 Begin/Ready→원래 Create의 cut→Start current→동일 recorder retain/relay·archive/headACK·유실/재전송/재시작의 실제 수용이다. 가짜 marker/소급 인증·SDK 정리의 물리 승격·새 회계기/모든 전역 Root/heap0 조건을 추가하지 않는다. 적격 독립 allocation/end/fence/full FD-VMA·같은 사용자 비영 GPU/LWS 정산/다중노드→동일P2 사용자/복구→고정P3/RC/RPO-RTO·최종 안정 source 전수 범위는 유지하며 첫 배포판 미완료다.

## v0.829 후속 이력 — 반복 진단 대신 미검증 kernel 실행 경로 수용

[최소 구현·실제 경계](cuda-kernel-qualification.md) · [검증](../evidence/cuda-kernel-qualification-2026-10-22.json).

기존 memset/복사 시험을 다시 전체 GPU 실행으로 부르지 않는다. 같은 stream 도구의 명시 bool kernel 경로에만 module/launch ABI4·고정 PTX/4096값·원래 단회 정리를 연결했다. 기본19 ABI·상한16KiB·원래 오류/권한/cleanup 경계·기존 회계/physical guard를 유지한다. 최종 관련72/신규21·216 phase·실패/오류/skip0·정적4/exit0와 같은 승인 Spark 실제 kernel1회·4096값·자식 exit0/자기 정리·전후 host/제품 보존을 수용했다. 새 hook/권한/OS/설치/공급·DB35/Unknown 변경0이다.

다음은 GPU 전 original capture/user cut부터 같은 kernel의 native/GSP 세대·실제 source/S1/current/Raw/archive/headACK·적격 독립 allocation/end/fence/전체 FD-VMA 결속이다. 이번 bare kernel 반복·옛 Raw 소급 인증·모든 전역 Root/queue/heap0이라는 새 조건은 없다. 같은 사용자 비영 GPU/LWS 정산/다중노드→동일P2 사용자/복구→고정P3/RC/RPO-RTO·최종 안정 source 전수 범위를 유지하며 첫 배포판 미완료다.

## v0.829 후속 공급 이력 — 같은 승인으로 실제 제품·자격/관리 검사 수용

[실제 결과·다음 필수 작업](pilot-runtime-database-projection.md) · [감사](../evidence/pilot-runtime-database-rollout-2026-10-22.json).

통합917b487/419·기준27404와 실제 반입을 고정해 dry-run5/기존 CAS replace5·Ready4와 UID/non-release 보존, runtime4 자기 DSN·설치 checker/schema062 및 관리 CLI5역할/원래 Job·Pod exit0를 완료했다. 첫 private wrapper의 기존 route 투영 누락은 실패로 보존·원래 UID 정리 뒤 공식 구성으로 보정했으며 새 권한/DB 변경은 없었다. 이번 임시 UID9/tunnel 정리·감사264/exit0·API GET7의 기존 Unknown/Credit/quota 유지까지 확인했다. 공급 신규 pytest0이며 완료 전수/반입/자격 검사를 반복하지 않는다.

실제 P1 원래 source/S1/current/Raw/archive/headACK·적격 독립 allocation/end/fence/전체 FD-VMA·같은 사용자 비영 GPU/LWS 정산/다중노드→동일P2 전체 사용자/복구→고정P3/RC·RPO/RTO/최종 안정 전수는 남는다. 이 안전 경계와 로컬 sandbox/검증 wrapper 오류를 구분하고 동일 승인 재요청으로 중단하지 않는다. 선택 기능/새 회계·GPU 조건0·DB35/보호 자료 보존·첫 배포판 미완료다.

## v0.829 후속 통합 이력 — 같은 승인으로 실제 반입·독립 자격 격리 통합

[계약·결과](pilot-runtime-database-projection.md) · [증거](../evidence/pilot-runtime-database-projection-2026-10-22.json).

기준901/27404 전수와 같은 승인 actual TLS/import/ref-content·CPU/원래 UID5 정리를 끝냈다. API의 관리 DSN 노출을 기존 renderer·official CAS로 최소 보정해 본 저장소 관련419/신규75·실패/오류/skip0·1257 phase·정적4/exit0를 수용했다. Kubernetes 정확한 기본값3개만 비교 정규화·요청 보존하고 새 journal/회계/GPU 조건은 만들지 않는다. 첫 sandbox PG11오류는 제품/클러스터 권한 실패와 구분하며 소켓 허용 환경의 새 /tmp 시험을 사용했다. 같은 승인 범위는 반복 질문하지 않는다.

제품867이 같으므로 native/capsule/image를 재빌드하거나 끝난 기준 전수를 반복하지 않는다. 통합 source2096의419를 기준27404와 합산/새 전수로 부르지 않는다. 다음 커밋→현재 대상 dry-run/official CAS rollout→실제 자격 격리/설치 check·관리5역할이며 최종 안정 RC 전수는 유지한다. 실제 P1 원래 source/S1/독립 물리/같은 사용자 비영 정산·다중노드→동일P2→고정P3/RC는 남고 Unknown/DB35 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 외부 수용과 독립 개발의 중단 범위 분리

[구현과 검증](pilot-database-role-check.md) · [증거](../evidence/pilot-database-role-check-2026-10-21.json).

Unknown의 적격 복구 근거 부족을 프로젝트 전체의 구현 중단으로 확장하지 않는다. 기존 R4/R5·P2-D1/P3-V2 안에서, 권한을 잃어도 schema-only `check`가 성공하던 실제 결함을 재현·보정했다. 별도 도구 대신 기존 check/migrate 후 검사를 재사용하고 읽기 전용 현재 credential/owner/역할·기존 권한 계약만 대조한다. 자동 수리·새 회계·물리 조건/선택 기능 확대0이다.

최종 관련143/429 phase/exit0·정적4·감사68·새 PG 정리를 수용했다. 전체901/27404는 collect-only이며 이전27381 전수·중간48·재현/환경 실패를 합산하지 않는다. 제품 source2/TEST1 외2090 source·보호 자료/옛 봉인을 보존했고 실제 제품829에는 후속 소스를 아직 반영하지 않았다. 다음 고정 전수→검토된 공급과 실제 P1→동일P2→고정P3/RC 종료 범위를 유지한다. Unknown의 새 tenant/project/source 우회는 허용하지 않는다. **첫 배포판 미완료**다.

## v0.829 공급 이력 — 같은 산출물 실제 공급·부분 정리와 성공 조건 분리

[실제 결과·실패 보존·다음 시험](candidate829-live-supply.md) · [증거](../evidence/candidate829-live-supply-2026-10-21.json).

고정2657/source2093의 전수901/27381·3phase82143/8driver·coordinator·observer exit0를 끝까지 유지·감사했다. 같은 이미지829를 재빌드/재label 없이 실제 TLS/import/ref-content·CPU smoke·원래 UID9 정리 후 최신 dry-run5/공식 CAS replace5로 제품 Ready4/일반7·init7/restart0에 반영했다. 원래 UID와 DB/OIDC/TLS/archive 비-release 설정을 보존했다. 공급 신규 pytest0·생산/TEST bytes 변경0이다.

기존 공식 부분 생성 정리는 성공한 import receipt가 아니라 원래 journal/current authority/알려진 UID/head CAS를 근거로 한다. private adapter의 불필요한 성공 전제만 제거했고 UnknownCreate·교체 보호는 그대로다. 첫 서버/Pod 순서 오류를 실패로 보존·알려진 UID 정리 후, 새 attempt에서 자기 서버 LISTEN을 확인하고 실행했다. 조기 검증/receipt·완료 뒤 추가 정리 거절·로컬 기록 오류도 남긴다. bare 종료/404·LOCAL11/40·실제 공급312자료를 물리/fence/정산 권위로 승격하지 않는다.

새 API GET7 현재 Unknown rev6/held180µC·tenant 차단·quota6범위2/2/만료 Ready·원래 signed 복구 입력 공백은 공급 성공으로 풀리지 않는다. 다음 P1-O3/R2-A 적격 원래 입력/위험 분리 복구·실제 source-S1/독립 증거·같은 사용자 GPU/LWS 비영 정산/지원 다중노드→동일P2→고정P3/RC·복구/최종 안정 source 전수 범위를 유지한다. 새 source/project/tenant/SQL/timeout 우회·완료 OS/ALL·설치/전수 반복·선택 기능 확대는 없다. **첫 배포판 미완료**다.

## v0.829 이력 — TEST 준비 경쟁만 보정·실제 설치와 제품 수용 구분

[실제 결과·최소 보정·다음 시험](task-file-fork-fixture.md) · [검증](../evidence/task-file-fork-fixture-2026-10-21.json).

원래27381 전수는27380통과/TEST1실패·오류/skip0으로 끝까지 유지·감사했다. fork 후 child가 pipe를 닫는 TEST 준비 경쟁을 LOCAL에서 강제 재현하고 해당 close 한 호출만 없앴다. timeout/retry·시험 제외·생산 관측 거절/현재성/CAS·중앙 회계 완화0이다. 관련193/579 phase가 통과했고 보정 전체27381은 수집만이다. TEST1 외2092 source·제품867/기존 산출물 bytes를 유지하며 새 후보 label/재빌드는 하지 않는다.

이미 승인된 비활성 Spark 새 prefix의 실제 설치·재개방·원래 UID 정리는 완료했다. 기존 전체23manifest와 역사22 subset을 구분하고 private wrapper 오류2·제품 당시 image718/Ready4 불변을 보존했다. 비활성 설치281자료와 다음 import의 LOCAL 준비9자료를 actual source-S1/물리·fence/LWS 정산 또는 배포 완료로 쓰지 않는다. 기존 prefix 재설치/완료 OS·ALL 반복은 하지 않는다.

이 보정 커밋→같은 코드 전수27381 실제 종료 감사→전수 통과 뒤 현재 UID/CAS·non-release 보존의 기존 이미지 반입/API·worker 반영을 진행한다. Unknown/Credit/quota/slot·원래 signed 입력 공백을 새 source/project/tenant/SQL/timeout으로 우회하지 않는다. 실제 P1→동일P2→고정P3/RC·복구/최종 안정 source 전수의 범위는 그대로이며 **첫 배포판 미완료**다.

## v0.829 이력 — 전수 실패의 최소 보정·비활성 설치와 활성화 분리

[실제 결과·원인·계약·다음 시험](runtime-class-lock-publication.md) · [검증](../evidence/runtime-class-lock-publication-2026-10-21.json).

원래27374 전수를 중단/재시작하지 않고 끝까지 유지해27373통과/생산 lock 경쟁 실패1·오류/skip0을 감사했다. `O_EXCL` 뒤 빈 inode를 권위 원문처럼 거절한 한 곳만 고쳤으며 공통 guard·현재 권한/CAS·이력/회계·Unknown은 바꾸지 않았다. 신규7을 포함한 관련362/1086 phase가 통과했고 최종27381은 수집만이다. 옛 전수 실패를 녹색으로 바꾸거나 관련 결과를 합산하지 않는다.

제품867/native/capsule/image bytes가 같고 수정 script는 capsule 밖이다. 따라서 새 고정 전수와 **승인된 비활성 불변 prefix의 전달/offline 설치만 독립 병행**해 불필요한 대기를 줄인다. 현재 신원/UID/boot·helper/쓰기 경로·기존 설치 보존 검사는 유지한다. 기존 runtime/config·API/worker/observer 활성화·source/key 생성·GPU 실행은 병행 범위가 아니며 **API/worker rollout은 새 전수 통과 후**다. 부분 설치를 재호출/덮어쓰지 않는다. 새 label/재빌드는 하지 않는다.

실제 GET7의 Unknown6/held180·6범위 GPU quota2/2·만료 Ready와 원래 signed S1 공백은 이 수정으로 풀리지 않는다. 기존 적격 증거/복구·현재 admission 조건 없이 새 source/project/tenant/SQL/timeout으로 우회하지 않는다. P1 실제 원래 source/S1·독립 물리 증거/같은 사용자 비영 정산·지원 다중노드→동일P2→고정P3/RC·복구/최종 안정 source 전수의 완료 범위를 유지한다. **첫 배포판 미완료**다.

## v0.829 이력 — 실제 사전 검증·offline 필수 입력 복구

[실제 결과·환경 원인·다음 시험](candidate-offline-preflight-v0829.md) · [검증](../evidence/candidate-offline-preflight-v0829-2026-10-21.json).

같은 승인 범위에서 공식 server dry-run5·Spark host 읽기1을 수행해 Secret1/Deployment4 설정·UID와 기존22개 manifest/새 경로 부재를 확인했다. 실제 적용/설치/GPU/업무/DB35 변경0이다. 권한을 다시 요청하거나 wrapper 준비 실패를 cluster 권한 거절로 표시하지 않는다.

27374 전수의 call330통과·setup 오류27은 private harness의 원래 offline Go cache 입력 누락이었다. 구체적인 빌드 대조 뒤 자기8driver 정상 중단 요청·실제 종료와 interrupt shutdown 오류3도 보존했다. 입력만 복구한 관련35건/105 phase·2driver exit0을 수용했으며 생산/TEST guard와 source2093·payload867은 같다. 전수 시작 전 실제 native oracle·root guard·새 PG를 확인하고 원래8pytest의 실제 cache 입력 전달 및 setup/call/teardown 전체 outcome을 기록한다. 시간/조용함만으로 재시작하지 않는다.

같은 후보829/제품 소스의 보정 전수 종료 감사→동일 설치 실제 P1→동일P2→고정P3/RC·복구/최종 안정 source 전수 순서를 유지한다. 관련35/이전588·중단330·독립 재현을 새 전수 통과로 합산하지 않는다. 문서 갱신만으로 새 후보 label/재빌드를 만들지 않는다. **첫 배포판 미완료**다.

## v0.829 공급 계약 보정 이력 — 실제 공급 계약을 먼저 닫기

[계약 누락·최소 보정·실제 결과](candidate-rollout-contract-v0829.md) · [검증](../evidence/candidate-rollout-contract-v0829-2026-10-21.json).

최신 후보829가 기존 공식 rollout의 닫힌 집합 밖인 것을 공급 준비에서 재현했다. 정확한 한 literal만 추가하고 현재 권한/UID/boot/CAS·멱등·비 release 보존은 유지한다. 관련588/신규10 수집·실행·통과이며 제품867/native는 같다. 원래27364 전수는 이 계약 누락 때문에 명시 중단했고 call181과 interrupt shutdown 오류4를 보존한다. 시간/조용함 때문에 다시 시작한 것이 아니며 최신 전수 성공으로 바꾸지 않는다.

후보829 공급에 필요한 계약·문서를 **먼저** 커밋한 동일 source로27374 전수를 고정하고 종료 감사 후 actual 공급한다. LOCAL 산출물과 실제 설치/source-S1·physical/fence·비영 정산은 분리한다. 이 보정 뒤 완료 OS/ALL 거절·bare 진단·새 전역 queue/heap 조건/선택 기능 반복 없이 P1 실제 GPU/같은 사용자 정산·지원 다중노드→동일P2→고정P3/RC·복구·최종 안정 source 전수로 종료한다. **첫 배포판 미완료**다.

## v0.828 이력 — 필수 Root provenance의 한 S1·기존 회계/전송 재사용

[계약·실제 결과·다음 시험](original-root-free-s1.md) · [검증](../evidence/original-root-free-s1-2026-10-21.json).

원래 native/task/file/client-Root를 보존한 명시 profile을 단일 S1/current·기존 cut/publisher/API/archive/headACK에 연결했다. 별도 control/queue 진단과 옛 Raw/Gap은 유지하고 사후 절단·압축/한도 확대·용량 축소·중복 회계기는 도입하지 않는다. 관련983·TEST만 추가한 동일 생산 소스의 API11을 별도로 수집·실행·통과했고 전체27364은 수집만이다. 실제 단일 Raw fsync 뒤 live28검사·Root4 pair/consumer·자기 원복은 설치된 제품 source/S1·physical/fence·LWS 정산 수용과 다르다.

다음은 동일 공식 설치의 실제 원래 source/S1/current/archive/headACK와 적격 backend·선행 witness·독립 allocation/end/fence/전체 FD-VMA를 수용하는 것이다. 이어 같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드→동일 P2→고정P3/RC·복구·최종 안정 source 전수로 종료한다. 미해결299/옛621 전체·모든 child Free·전역 queue/heap 완전성을 새 배포 gate로 만들지 않는다. 완료 OS/같은 ALL 거절·bare 진단/선택 기능 반복은 없다. **첫 배포판 미완료**다.

## v0.827 이력 — 중복 return probe 제거·기존 hook에서 대상 증거 연결

[계약·실제 결과·다음 시험](original-close-bound-root-free.md) · [검증](../evidence/original-close-bound-root-free-2026-10-21.json).

별도 return probe가 기존 관측을 Gap으로 만든 후보를 보존하고 같은50hook에서 관측을 합쳤다. native admission·기존 guard·회계 경로를 유지했고 실제 Free94/poll47 중 Root4/private2 pair/consumer/status0·기존 native 오류0을 확인했다. 관련496통과·전체27296수집만이다. 추가 표의 Scope-label 해석을 제품 S1/live source·physical/fence·정산 수용으로 쓰지 않는다. 다음은 기존 S1/current/내구 전송에 이 대상별 관측을 연결하는 단계다. 진단231/621개나 모든 Root/child Free를 새 전역 수용 조건으로 추가하지 않으며 P1→동일P2→고정P3/RC 종료 범위를 유지한다. **첫 배포판 미완료**다.

## v0.826 이력 — 기존 승인 안에서 외부 close34/34·Root 연결

[계약·실제 결과·다음 시험](original-outer-close-root.md) · [검증](../evidence/original-outer-close-root-2026-10-21.json).

반복 승인이나 모든 전역 queue/heap 관측이라는 새 조건 없이 원래 file/private 쌍의 외부 close를 구현했다. 같은 승인 Spark에서34/34 진입·반환과 Root1/2 연결을 확인했으며 기존 callback12/미관측22·원래 미해결621·Unknown은 보존한다. 반환 당시 상태와 실제 status를 유지해 반환0을 deferred/firmware 완료로 쓰지 않는다. 관련849수집·실행·통과/실패·오류·skip0, 전체27234수집만이다. 제품 설치/source/S1·physical/fence·정산 수용은 아니다. 다음은 typed firmware Root-Free 요청/기대 응답/consumer/status의 원래 generation 결속이며 P1→동일P2→고정P3/RC 종료 범위를 바꾸지 않는다. **첫 배포판 미완료**다.

## v0.825 이력 — 기존 승인 안에서 대상 close와 원문 전송 보정

[계약·실제 결과·다음 시험](original-private-close-span.md) · [검증](../evidence/original-private-close-span-2026-10-21.json).

추가 승인 대기나 전역 관측 조건을 만들지 않고 원래 private 세대의 공개 close2hook·새 mode의 Ready/End 분할을 구현했다. 실제12/34 close와 Root1/2 미관측을 구분하고 원래 Raw/Gap/Unknown을 유지한다. 관련710은709통과/TEST1실패로 종료한 뒤 TEST1파일만 고쳐 제품13/다른2074소스가 같은 최종 source에서 영향15건이 통과했다. 두 결과를 합산하지 않으며 전체27098은 최종 source 수집만이다. 내구 ACK/close 반환을 실제 source/S1·physical/fence·LWS 정산으로 쓰지 않는다. 다음은 control Root의 원래 file/private 연결·typed firmware 응답이고 기존 P1→동일P2→고정P3/RC 종료 범위를 바꾸지 않는다. **첫 배포판 미완료**다.

## v0.824 이력 — 이벤트 생략 없이 같은 전송 한도의 실제 용량 보정

[계약·실제 결과·다음 시험](compact-original-queue-capture.md) · [검증](../evidence/compact-original-queue-capture-2026-10-21.json).

기존46hook/권한으로 pending exit86을 native/GSP에 연결하니 unbound574개가 v1의512개 한도를 넘겨 sticky Gap이었다. 같은4096byte의 명시 v2(1024×4)와 전체 TX/RX 파생 뷰를 구현했다. v1 바이트·옛 Raw/Gap·기존 actor/S1/전송·중앙 회계를 유지한다. 새 hook·권한/host 설치·rollout·업무/Unknown/Credit/slot·DB35 변경0이다.

새 실제 Spark는 **native283/task4·bound copy148·unbound574·receipt74·control metadata27**, 원문 file+directory fsync 뒤 해석·오류/miss0·자기 FD/cgroup/controls/siblings 원복을 확인했다. **미해결621·native reference4/퇴역0은 유지**한다. private-file34 정리 반환·ACK·exit86은 전체 firmware/GPU 반환/fence·제품 source/S1·LWS 정산 수용이 아니다.

고정 source2067 SHA `6f3284cc`에서 **관련451 선택·수집·실행·통과(신규89)/실패·오류·skip0**다. 계획619 중 다른 기존 derived 변형168은 이번 선택 범위 밖이다. 전체884파일26970은 수집만·전수 실행0이다. 준비157/36통과·unsafe interpreter/umask 오류·반복 결과를 합산하지 않는다. offline wheel3/source byte/import1·정적검사/mypy10파일을 확인했고 설치0이다. 생산10/TEST10파일·다른2047 source 및 SQL62/lock/원본11/동결45/옛179·20·211·106을 보존했다. 종료327+이전90자료/audit `3f405ed7`/result `cca039e7`이다.

**다음 P1-O3/R2-A:** 원래 Root/client·private-file을 대상별 close/deferred 구간·typed firmware Root-Free 응답에 결속한다. 공개 함수 존재만 읽었으며 새 hook 등록/적격화는 아직0이다. 이어 exact580 적격 backend·원래 source/S1/current/Raw/archive/headACK·선행 witness·독립 allocation/end/fence/전체 FD-VMA → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수다. bare exit/census·이번 용량 보정·완료 OS/ALL 거절 반복이나 진단 승격·새 전역 queue/heap 조건은 없다. **첫 배포판 미완료**다.

## v0.823 이력 — 기존 승인으로 실패 경계 검증·권위 승격 없음

[계약·실제 결과·다음 시험](cuda-stream-completion-qualification.md) · [검증](../evidence/pending-stream-abrupt-exit-2026-10-21.json).

생산 `9e6d4f9`/schema062를 유지하고 TEST1파일에 중단 회귀2건을 추가했다. 같은 승인 Spark580.178.04에서 GPU 전 원래 pidfd/birth를 보유한 UID65532 자기 자식을 pending event600 상태에서 의도적으로 exit86시켰다. unreaped 상태의 이후 RM6조회에서 자기 PID가 없었고 원래 waitpid86·부모 자기 Root/FD 정리 오류0·기존22prefix 보존을 확인했다. **RM PID 부재·비정상 종료는 firmware 완료/physical/fence·원래 제품 source/S1·LWS 정산 수용이 아니다.** 새 hook·권한/host 설치·rollout·업무/Unknown/Credit/slot·DB35 변경0이다.

최종 관련1파일 **51수집·실행·통과(신규2)/실패·오류·skip0·정적4통과**, 다른2064 source·SQL62/lock/원본11/동결45/옛179·20·211봉인을 보존했다. 이번 전체 수집/실행0이며 옛 전수를 새 녹색으로 표시하지 않는다. 초기49통과/2실패·GPU 전 준비 오류·반복51을 분리 보존했다. 종료106자료/audit `963fbcf4`/result `149935f7`이다.

**다음 P1-O3/R2-A:** 같은 abrupt 실행을 기존 원래 native/GSP capture·대상별 deferred cleanup/firmware 완료에 결속하고 exact580 적격 backend·원래 source/S1/current/Raw/archive/headACK·선행 witness·독립 allocation/end/fence/전체 FD-VMA를 수용한다. bare exit/census 반복·진단 승격·새 전역 queue/heap 조건은 없다. 이어 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드→동일 설치P2→고정P3/RC·최종 안정 source 전수다. **첫 배포판 미완료**다.

## v0.822 이력 — 원래 전수 감사·보정 통합·안전 경계 유지

[구현과 경계](task-file-capacity-fixture.md) · [검증](../evidence/task-file-capacity-fixture-2026-10-21.json) · [현재 상태](status.md).

추가 승인 없이 원래 전수를 끝까지 유지하고 TEST adapter 누락만 별도 작업트리에서 보정했다. 원래 생산 capacity guard와 다른2064 source는 같다. main `d15e757`의 **882파일26878수집·실행은26876통과/TEST2실패·오류/skip0**으로 종료·감사했다. watcher도 종료하고 닫힌 원문179개를 봉인·실패 ID 대조한 뒤 `2963b82`를 main에 통합했다. 통합 main의 원래 TEST8건(신규 거절1)/정적3통과·새 감사20자료와 이전211/보존 자료/정리0을 대조했다. 조용함/소요 시간에 따른 재시작·전체 미종료 중 통합·옛 실패의 녹색 재표기0이다.

보정 source 전체882파일26879는 수집만·전수 실행0이다. 반복8을 원래 전수에 합산하지 않는다. 전수 감사/TEST 통합·관련 재검증은 완료했으며 다음은 P1-O3/R2-A 실제 backend·원래 source/S1/current/Raw/archive/headACK/선행 witness·독립 allocation/end/fence/전체 FD-VMA·GPU/LWS 비영 중앙 정산/지원 다중노드→동일 P2→고정P3/RC·최종 안정 source 전수다. 이미 승인된 환경 관측15read를 GPU 수용으로 쓰지 않으며 새 observer/권한/회계기·완료 OS/ALL 거절·선택 진단 반복은 없다. **첫 배포판 미완료**다.

## v0.821 이력 — 승인 범위의 독립 offline 준비·지원 경계 유지

[현재 산출물과 잔여](current-source-offline-candidate-v0821.md) · [검증](../evidence/current-source-offline-candidate-2026-10-21.json) · [현재 상태](status.md).

반복 승인 없이 독립적으로 가능한 최신 source `9e6d4f9`의 wheel7/native6/capsule2/LOCAL CPU 이미지 준비를 완료했다. payload858·의존31·현재 lock·ELF/tar/stage SHA, AMD fresh offline/CPU image 각각 import39·CLI27과 핵심5 installed import를 확인했다. 생산/TEST 변경·새 pytest·ARM 실행·actual cluster/host/GPU/정산·DB35 접근0이다. 이전394통과와 전체26878수집만 결과를 새 통과로 합산하지 않으며 후보는 미승격이다.

공식 Spark의 R580 지원 범위를 다른 제품의 최신 driver 권고로 대체하지 않는다. 추가 공개0xd05 조회는 caller-client 자식 범위이므로 전체 allocation/물리 완료를 증명하지 않는다. 새 driver·reset·observer·hook·queue/GSP 전역 조건·회계기를 추가하지 않았고 기존 Unknown/과거 Raw/Gap을 보존했다. LOCAL 준비는 막힌 실제 수용을 숨기는 대체 완료가 아니다.

다음은 P1-O3/R2-A exact580 적격 backend와 원래 실제 source/S1/current/Raw/archive/headACK/선행 witness·독립 end/fence/FD-VMA→같은 사용자 GPU/LWS 비영 정산/지원 실제 다중노드→동일 설치P2→고정P3/RC·최종 안정 source 전수다. 후보 공급·승격 전 같은 제품 소스 전수와 현재 환경·권한·영향 대조를 수행한다. 완료 OS/ALL 거절·선택 진단·이번 빌드의 relabel 반복으로 종료를 미루지 않는다. **첫 배포판 미완료**다.

## v0.820 이력 — 기존 Close/S1에 선행 driver 증거 결속

[계약](runtime-gpu-physical-fact-v0450.md) · [검증](../evidence/preclose-driver-witness-2026-10-21.json) · [현재 상태](status.md).

Close 전에 원래 ALL 관측을 읽고 같은 Close에 witness/종료 시각을 원자 기록한다. 새 physical v2·fresh claim CAS는 그 witness와 현재 독립 증거를 요구하며, late inventory/옛 Close를 소급 반환으로 쓰지 않는다. logical end/legacy raw 회수와 fresh 반환 권한을 분리한다. 이미 committed된 원문을 새로 관측하거나 고치지 않으며 기존 중앙 회계/권한/CAS/감사를 유지한다. 새 host observer·hook·전역 GSP/queue 조건·회계기는 없다.

고정 source2065·생산5/TEST3파일, 관련14파일394수집·실행·통과(신규25)/실패·오류·skip0·정적5/mypy5 통과다. 전체882파일26878는 수집만이다. actual cluster/GPU/정산 수용0이며 이전/예비 결과와 합산하지 않는다. 다음은 exact580 적격 backend·원래 실제 source/S1/선행 witness/독립 end·fence·FD-VMA→사용자 GPU/LWS 비영 정산/지원 다중노드→동일 P2→고정 P3/RC·최종 안정 source 전수다. **첫 배포판 미완료**다.

## v0.819 이력 — 원래 guard를 제거하지 않고 정상 claim 회수 연결 보정

[계약](runtime-gpu-claim-release-v0454.md) · [검증](../evidence/claim-release-native-guard-2026-10-21.json) · [최신 status](status.md).

`claim-release`의 옛 직접 reader 가정을 실제 중앙→원래 native guard→같은 installed reader 구성으로 보정했다. 기존 현재 권한·독립 증거·중앙 receipt·불변 intent/CAS/result는 유지한다. 생산1/TEST1파일, 최종 관련9파일235수집·실행·통과(신규14)/실패·오류·skip0·정적5통과다. 전체880파일26853는 수집만이며 구형163/후보45 통과와 실패 재현을 합산하지 않는다. 실제 cluster/GPU/정산 수용은0이다.

다음 필수 P1-O3/R2-A는 LOCAL에서 드러난 반환 시각 선행 증거 공백이다. 늦은 inventory로 이미 기록된 논리 Close 시각을 물리 반환 시각으로 소급하지 않도록 같은 원래 실행의 선행 관측/S1·재시작·실패/경쟁을 결속한다. 옛 서명 이력은 보존한다. 선택 queue/GSP 관측을 모든 실행의 새 조건으로 바꾸지 않는다. 이어 exact580 적격 backend/독립 end·fence·FD-VMA/원래 source-S1→실제 사용자 GPU/LWS 비영 정산/지원 다중노드→동일 P2→고정 P3/RC·최종 안정 source 전수다. 반복 승인·새 프로젝트/SQL/예산 우회로 대체하지 않는다. **첫 배포판 미완료**다.

## v0.818 이력 — 새 조건 대신 기존 native guard와 복구 구성 순서 보정

[최신 status](status.md) · [필수 잔여](../handoff/sol-development/04-remaining-work.md) · [복구 계약](runtime-gpu-cri-recovery-v0401.md) · [검증](../evidence/first-release-regression-2026-10-21.json).

GPU CRI 복구가 기존 원래 native guard를 인식하지 못하던 연결과 Unknown의 guard/bind 순서 결함을 보정했다. 중앙 mask는 한 개이며 기존 구체 guard·lease·current/pin을 유지한다. 새로운 승인·host/관측 조건·상태 권위·회계기를 추가하거나 guard를 지워 성공시키지 않는다. 생산3/TEST1파일·source2063 SHA `22ca1d15`, 나머지2059파일은 동일하다.

관련7파일227건(신규18)을 안정 source에서 실제 실행·통과했고 실패/오류/skip0이다. 구형 source의 전수는 확인된 두 생산 결함 때문에 부분20337통과/17실패 뒤 명시 종료했다. 지연만으로 재시작한 것이 아니며 원래 결과·초기 오류·후보 보고기 파일명 충돌을 보존하고 반복을 합산하지 않는다. 새 전체880파일26839는 수집만이다. 실제 GPU/독립 전체 증거·사용자 LWS 비영 정산·same-install P2/P3·최종 RC 전수는 아직 별도 미완료다.

실제 read-only에서 확인한 원래 Ineligible·증거0과 기존 Unknown180µC/6scope GPU2/2를 보존한다. 전체 과거 Unknown 강제 해제를 종료 조건으로 추가하거나 새 source/프로젝트로 우회하지 않는다. **다음 필수 개발·시험:** P1-O3/R2-A exact580 적격 inventory/physical backend·원래 source/S1/current/내구 Raw/archive/headACK·독립 allocation/end/fence → 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 P2 → 고정P3/RC·최종 안정 source 전수다. 이번 metadata 복구·완료 OS/ALL 거절·선택 진단을 반복하지 않는다. **첫 팀 사용 배포판 미완료**다.

## v0.817 이력 — 선택 기능 확대 없이 공식 사용자 연결 누락 보정

[구현 계약](derived-user-window-binding.md) · [검증 기록](../evidence/derived-user-window-binding-2026-10-21.json).

기존 page guard부터 control queue까지9개 파생 관측이 공식 Create callback의 원래 사용자 cut에 연결되지 않던 누락을 보정했다. native Create 전 명시 v2 intent, 원래 pidfd/task를 유지한 callback 안의 v4 cut COMMIT, 새 Start의 현재성 재검사, Raw COMMIT 이후 사용자 뷰를 기존 source/S1·publisher/outbox/API/archive/headACK 경로로 연결했다. 구버전 cut 누락 이력은 보존하고 새 Start만 거절하며 Owned 정리는 유지한다. 새 hook·Raw mode·source·회계기는 없다.

생산코드가 고정된 넓은 회귀는 **132파일4629건 수집·실행, 4625통과/4건 TEST fixture 실패, 오류/skip0**이다. 파생 fixture 안의 `material` 지역 import가 구형 task-file 생성 함수를 가린 이름 충돌이었다. 이후 변경은 TEST1파일의 import/호출 이름 두 곳뿐이고 다른2062파일·생산9파일은 같다. 수정 후 **영향5파일96건 수집·실행·통과, 별도 동일 실행 LOCAL 통합1건 통과**, 실패/오류/skip0이다. 기존 실패4 literal nodeid를 모두 재실행했다. 신규 전용205건(계약37/S1 162/전송6)은 넓은 회귀에서 모두 통과했고 재실행과 합산하지 않는다. **새 최종 source에서4629건 전부 녹색 또는 전체 회귀 완료라고 주장하지 않는다. 전체 수집/실행0**이다.

정적4+영향 수집1/mypy9·기존 BPF/wire/reference 호환268·구형 window27·동일 생산 bytes의 offline build3/import2·signed Raw520273/524288(여유4015)를 확인했다. 먼저 발견한 무결속 진단의 공통 뷰 노출 회귀는 producer에서 수정했다. 초기 후보723통과/13실패의 부분 실행·명시 SIGINT 취소, TEST capacity helper와 고정3묶음 전송 기대값 보정, 재현 실패·준비 로그는 보존하고 최종 통과에 가산하지 않았다.

실제 클러스터 작업은 같은 Spark/helper·권한/mount·기존 설치/제품의 **읽기 전용22+27명령**이다. 제품6/image718·payload770/regular46/기존22prefix·옛 봉인445/SQL62/uv.lock/원본11/동결45를 보존했다. 새 GPU/hook/host 설치·설정/RBAC·제품 rollout·업무 source/Unknown/Credit/slot/정산 쓰기·Unknown 재조회·DB35 접근0이다. LOCAL의 Ready→Create→v2/v4 binding→Start→32-frame Raw→사용자 뷰→API ACK 유실/keyless 재시작·window archive·비영 Credit 불변은 실제 GPU 반환/fence·제품 source/S1·LWS 정산 수용이 아니다. 구형 image718을 새 v2/v4 설치 수용으로 재표기하지 않는다.

최종 source2063 SHA `3e046061`(넓은 회귀 `82e67a8c`)·봉인602개/audit `5751b6ca`/result `b9936428`이다. private `/tmp/gp817-window.l5jEz682`에 source pin·literal nodeid/JUnit·준비/실패/취소·검토·커밋 후 대조를 구분해 보존한다. 자기 시험 live0이다.

**다음 P1-O3/R2-A 개발·시험:** exact580 적격 inventory/physical backend의 미해결 효과·공유/위임/지연·전체 FD/VMA와 독립 allocation/end/fence를 닫고, 같은 공식 설치의 원래 source/S1/current·native 실행 경계·내구 Raw/archive/headACK를 실제 수용한다. 이어 같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전체 회귀다. 이번9모드 연결·완료 OS/같은 ALL 거절을 반복하거나 선택 진단을 추가하지 않는다. 공용 queue birth를 모든 실행의 새 필수로 강제하지 않는다. **첫 팀 사용 배포판 미완료**다.

## v0.816 이력 — 반복 승인 없이 실행·출력 metadata 오판 보정·필수 경로 유지

[구현 계약](original-control-queue-receipt.md) · [검증 기록](../evidence/original-control-queue-receipt-2026-10-20.json).

원래 native/task·공개 copy120에 private MQI ordinal·직접 CPU expected-poll을 연결했다. 새 명시 mode를 기존 actor/S1 COMMIT 후 해석·archive/headACK·재전송·철회/CAS·불변 Gap에 통합했다. 전역 guard2hook은 기존7개 LR-only site를 재사용하며 queue birth·모든 reset 부재를 인증하지 않는다. 직접 sample의 첫 추가 head read 실패도 시도를 소비하게 보강했다. 기본 profile·Core19·회계·옛 Raw/Gap은 유지한다.

고정 source2059에서 **관련113파일3880건 수집·실행·통과, 실패/오류/skip0**이다. 주 회귀112파일3875건의8개 literal shard/JUnit과 별도 필수 경계1파일5건을 대조했다. 신규 전용123건(program21/decode41/capture19/codec10/S1 18/delivery14)과 기존 copy의 초기 read-failure1건을 추가했다. 정적4+주 수집1/mypy9·기존 byte 호환268·offline build3/import2·최대 signed Raw520273/524288(여유4015) 통과다. **전체 수집/실행0**이며 준비/취소 결과와 과거 회귀를 합산하지 않는다.

새 최종 실제 Spark: native404/task4·copy240·관측 MQI1·bound poll120·control 응답 metadata32다. call34의 TX9/RX10/receipt5와 RPC/control status0·반환 rmctrlFlags66056/accessRight0을 연결했다. 공개 rpc.c의 TX zero 초기화/RX 반환 cache metadata 사용을 대조해 잘못된 출력-field 동등 비교를 고쳤다. 입력 scalar·paramsSize·rmapiRpcFlags 비교는 유지하고 출력 metadata를 권한/조회/무효과로 해석하지 않는다. unbound448(TX151/RX151/poll146)과 다른 function receipt88은 미해결이다. 첫 후보 Raw와32건 거절, 준비/중단 로그를 보존했다.

CUDA25(0:22/예상600:3)/16KiB·원래 pidfd 양성 Exited/waitpid exit0 뒤 seal·private Raw file+directory fsync ACK 후 해석·오류/miss0·자기 FD/cgroup/controls/siblings 원복을 확인했다. source92모듈 memory overlay이며 제품 source/S1·중앙 ACK·payload 전체/queue incarnation·firmware/GPU 반환·독립 fence·LWS 정산 수용이 아니다. 제품6/image718·설치770/46/22prefix·이전520/SQL62/uv.lock/원본11/동결45를 보존했다. DB35·host 설정/RBAC/권한·제품 rollout·업무 source/Unknown/Credit/slot/정산 쓰기·Unknown 재조회0이다.

봉인445개/audit `36242e0a`/result `4a51774c`·source2059 SHA `80fa45a7`를 감사 종료 후 재대조한다. private `/tmp/gp816-queue.UcXwJYE9`에 literal nodeid/JUnit·준비/취소·원문·ABI·정리·최종 검토와 커밋 후 상태를 구분해 보존한다. 자기 시험 live0이다.

**다음 P1-O3/R2-A 개발·시험:** exact580 inventory/physical backend의 원래 효과·unbound/payload 공백과 native 실행 전 실제 source/S1/current를 결속한다. 이번 CPU consumer 연결을 반복하지 않는다. 공용 queue birth는 선택 backend의 구체 공백에 필요할 때만 요구하며 모든 사용자 실행의 새 선행 조건으로 추가하지 않는다(기존 경계5건 재확인). 독립 allocation/end/fence·FD/VMA → 같은 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수를 완결한다. 선택 진단 확대·완료 OS/같은 ALL/RPC 거절 반복으로 종료를 미루지 않는다. **첫 팀 사용 배포판 미완료**다.

## v0.815 이력 — 같은 승인 범위의 실제 공개 복사·미해결 관측 분리

[구현 계약](original-control-copy-prefix.md) · [검증 기록](../evidence/original-control-copy-prefix-2026-10-20.json).

같은 Spark/helper/boot/module·기존 caps/mount 범위를 재확인하고 반복 승인 없이 공개 복사2hook/CUDA16KiB를 검증했다. 실제240건의 원래 호출 연결과 unbound302를 분리했다. 원래 native 밖인 entry는 header/payload를 읽거나 완료로 채택하지 않고, 기존 binding 손실은 계속 Gap으로 거절한다. 초기 실패·실제 최종 성공과 제품 수용을 구분한다. RPC errno22 우회·더 높은 권한·새 회계기·Unknown 해제는 없다.

고정 source2050에서 관련106파일3751건 수집·실행·통과, 실패/오류/skip0이다. 8개 literal shard/JUnit을 대조했고 준비3208통과/542setup오류/1실패를 합산하지 않았다. 정적5/mypy8·호환262·offline build3/import2·wire516031/524288·실제 ARM64 ABI12 통과다. 제품6/image718와 설치770/46/22prefix는 보존했다. 실제 private fsync ACK는 제품 source/S1·중앙 ACK·GPU 반환/fence·사용자 LWS 정산의 대체가 아니다. 전체 수집/실행0이며 첫 배포판 전수 수용은 남는다.

다음은 P1-O3/R2-A의 원래 queue incarnation/reply consumer/payload·unbound 효과 검증과 실제 원래 source/S1/내구 Raw/headACK·독립 allocation/end/fence·같은 사용자 LWS 비영 중앙 정산/지원 다중노드다. 이어 동일 설치P2와 고정P3/RC·전수를 마친다. 새 선택 기능·완료 OS/같은 설치 반복으로 범위를 늘리지 않는다. **첫 팀 사용 배포판 미완료**다.

## v0.814 이력 — 같은 승인 범위의 실행·RPC 거절/공개 복사 비교

[구간 계약](firmware-control-interval.md) · [검증 기록](../evidence/firmware-control-interval-2026-10-20.json).

반복 승인 없이 동일 개발 클러스터·helper/boot/module 범위를 확인하여 진행했다. 기존 native/actor/S1·전송/archive/headACK를 재사용하는 명시 BinaryApi 구간 진단을 로컬 구현하고, 원래 current·closed type·설치 전 거절을 보강했다. 새 회계기/기본 제품 profile·과거 Raw/Gap/Unknown 변경0이다. 최종17파일469건 수집/실행/통과(신규93), 정적5/mypy10·호환262·offline build3/import2이며 준비100파일3626통과와 분리한다. 전체 수집/실행0이다.

불필요한 조건인지 확인하기 위해 ftrace 목록 누락과 kprobe 금지를 구분하고 실제 symbol·blacklist768범위·동일 자기 PID 등록을 대조했다. RPC 비활성 entry는 errno22 거절, 공개 `os_mem_copy` entry/return은 성공 후 FD 정리됐다. enable/BPF/GPU·영구 host/권한/RBAC·제품 rollout·업무 source/정산 쓰기0이다. 커널 거절은 우회하지 않는다. LOCAL/실제 RPC ABI5와 LOCAL 공개 prefix ABI12를 구분하며 후자의 실제 ARM642 timeout은 성공으로 세지 않는다.

다음 필수 작업은 실제 등록 가능한 공개 복사 경로의120byte prefix와 원래 호출·queue 수명 연결 및 실패/경쟁/재시작·wire/실제 수집이다. 이어 같은 공식 설치 source/S1/내구 Raw/headACK → 독립 allocation/end/fence → 같은 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·전수를 완결한다. 선택 기능으로 범위를 늘리지 않으며 **현재 진단 모드 실제 수집과 첫 배포판은 미수용**이다.

## v0.813 이력 — Subdevice6·기존 경로와 엄격 실패 경계

[Subdevice Core 계약·우회 차단](subdevice-core-queries.md) · [검증 기록](../evidence/subdevice-core-queries-2026-10-20.json).

원래 live class0x2080와 정확한 ABI에 결속한 6계약을 기존 native/policy replay·S1 COMMIT·전송/archive/headACK에 연결했다. 명시 replay의 class/ABI 거절 뒤 legacy READS fallback도 차단했다. 전역 READS·별도 legacy record와 기존 Core13 tuple은 보존한다. **BUS_GET_INFO_V2의 CLEAR selector와 불명확한 BinaryApi를 조회로 허용하지 않는다.** GID 캐시 초기화·FB/GPU_INFO의 선택 HAL/firmware 출력 미관측을 명시했다. 새 source·회계기·hook·wire·host/권한 변경0이다.

고정 source2033에서 **관련14파일585건 수집·실행·통과, 신규157(Core60/Subdevice65/S1 18/전송14), 실패·오류·skip0**이다. 8개 literal shard의 JUnit과 선택 nodeid를 대조했다. 정적6/mypy3·offline build3/import2·기존 BPF/wire/reference256 비교·최대 signed Raw522603/524288(여유1685) 통과다. 전체 수집/실행0이며 v0.812의3378건을 최신 통과 수에 합산하지 않는다. 준비257통과/2실패와 별도 focused17통과/2실패는 legacy 비교 기대값 오류로 보존/가산0이다. 새 /tmp PG/API/archive에서 재전송·ACK 유실·키 없는 재시작·동시 중복·철회·불변 Gap·비영 Credit/예약/quota 불변을 검증했다.

공개 archive30파일과 LOCAL/같은 Spark ARM64 C ABI19단언을 대조했다. ARM64는 읽기 전용 stdin syntax 검사이며 local fallback 보강 전 수행됐다. 같은 preprocessed SDK bytes를 사용하며 새 GPU/BPF 수집은 아니다. 현재 환경·권한/mount와 제품6/image718·payload770/regular46/기존22prefix 해시 보존을 확인했다. DB35·Unknown 재조회·제품 rollout/RBAC·업무 source/Unknown/Credit/slot/정산 쓰기0이다.

**봉인 v0.811 실제 Raw의 파생 재생**에서 Core12→16(FB30/31·GID32·기존 Device33)을 확인했다. reference4/퇴역 확정0·Free15 의무1/missing-object1·외부 수신자2·opaque/failed63·uncertain309은 남는다. 다음 미분류는 **call34/class0x2081/control0x20810108/992byte BinaryApi**다. 나머지 신규4계약의 실제 실행, 전체 FD/GPU/fence·제품 source/S1/중앙 ACK·LWS 비영 정산 수용은 주장하지 않는다. 원본 Raw/닫힌 Gap을 변경하지 않았다. raw271/audit `d20ad968`/result `e2a2abe7`·옛295/SQL62/uv.lock/원본11/동결45 보존·자기 live0이다.

**다음 P1-O3/R2-A 개발·시험:** BinaryApi call34의 원래 입력 출처·payload/dispatch·공개/firmware 경계를 검증한다. 미확인 효과는 건너뛰지 않고 BUS CLEAR도 원래 selector 없이 승격하지 않는다. FD alias/held reference·동시 등록/close·rollback·OS-event/map·Host HAL/output 및 전체 cached-client/GSP 수명도 잔여다. 이어 같은 공식 설치 source/S1/내구 Raw/headACK·user cut/pidfd 종료 → 독립 allocation/end/fence → 같은 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**다.

## v0.812 이력 — Device6 묶음·기존 경로 재사용·실제/합성 구분

[Device Core 계약·예외](device-core-queries.md) · [검증 기록](../evidence/device-core-queries-2026-10-20.json).

원래 live Device class0x80와 정확한 NVOS54/32byte header·6개 command/payload ABI·성공/입력 불변 조건을 **기존 native/policy replay·actor/S1 COMMIT·전송/archive/headACK**에 연결했다. 전역 READS/새 source·회계기·hook·host 설치·권한·과거 Raw/닫힌 Gap 변경0이다. Core 참조 의미만 분류하며 출력/전체 GPU 수명을 추정하지 않는다. class-list 캐시 초기화, channel invalid-ID 성공 및 Host SOC의 sizeof(pointer) 초기화 예외를 명시한다. 실제 모듈 SOC 길이8은 정적 확인했으나, 실제 HAL/출력 backing 범위/안전성은 미관측이다.

**관련92파일 3378건 수집·실행·통과, 신규143(Core60/Device51/S1 18/전송·wire14), 실패/오류/skip0**이다. source2030은 8개 literal shard·원문 재생·offline build에서 고정됐다. 정적5/mypy1·offline build3/import2·기존226+정책18+등록6+파일6 byte 호환·최대 signed Raw522603/524288(여유1685)을 통과했다. 기존 Core7 tuple 보존과 자동 parameter ID 순서 변경을 별도 검사했다. 준비229/초기 TEST descriptor·tuple/oracle·sandbox mapping·사적 helper 오류는 보존/가산0이며 **전체 수집/실행0**이다.

LOCAL 합성으로 6계약의 class/ABI/실패·퇴역·재사용·겹친 정책·duplicate 참조, S1 COMMIT/CAS·철회·fork·commit 불확실성·닫힌 Gap을 검사했다. 새 /tmp PG/API/archive에서 ACK 유실·키 없는 재시작·동시 중복·비영 Credit hold/예약/quota 불변을 검증했다. SDK/header/dispatch/handler26파일·의존 header11개와 LOCAL/현재 Spark ARM64 C ABI 단언19개를 대조했다.

**새 실제 CUDA 수집이 아니라 v0.811 봉인 실제 Raw의 재해석**이다. Core7→12는 Device call21/22/23 및 뒤의 기존 root query24/26이며, 원래 생성 call28/29를 처리해 진단 reference2→4(세대7/20/28/29)다. 퇴역 확정0·Free15 의무1/missing-object1·외부 수신자2·opaque/failed63·uncertain313·다음 미분류 call30/0x20801303/1028byte는 남는다. 실제 나머지 Device3계약·제품 source/S1·중앙 ACK·전체 FD/GPU allocation/end/fence·LWS 비영 정산 수용을 주장하지 않는다.

현재 환경·권한·설치 해시의 읽기 전용 재검사와 제품6/image718·payload770/regular46/기존22prefix 보존을 확인했다. 새 GPU/BPF 실행·host/권한·업무 source/Unknown/Credit/slot/정산 쓰기·Unknown 재조회·DB35 접근0이다. Raw24frame256528byte·기존41hook/66map/FD192 형식은 그대로다. raw295/audit `a8f052c9`/result `cc9861b1`·옛438/SQL62/uv.lock/원본11/동결45 보존·자기 live0이다.

**다음 P1-O3/R2-A 개발·시험:** Subdevice call30의0x20801303부터 이어지는 조회/상태 변경을 묶어 ABI·handler·GSP 경로·실패/경쟁/재시작을 검증한다. FD alias/held reference·실패 rollback/동시 등록/close·OS-event/map·Host HAL/output 미확인도 유지한다. 이어 같은 공식 설치 source/S1/내구 Raw/headACK·user cut/pidfd 종료 → 독립 전체 allocation/end/fence → 같은 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**다.

## v0.811 이력 — 저장 필드 결속·기존 회계/원문 경로 재사용

[원래 client 출처 계약](original-client-context.md) · [검증 기록](../evidence/original-client-context-2026-10-20.json).

명시 client-context mode를 기존 actor/S1 COMMIT·v2 전송/archive/headACK에 연결했다. 보호된 constructor를 우회하지 않고 공개 getter 4hook에서 **실제로 저장된 ProcID와 clientOSInfo**를 원래 native/root/task/start 및 private-file 세대에 결속한다. 중첩 depth/선택·phase CAS, 재검사, 실패·누락·변조 Gap과 늦은 채택 금지를 유지한다. 새 source/회계기·host 설치/RBAC/권한·전역 READS 확대·옛 Raw/닫힌 Gap 변경0이다.

**관련89파일 3235건 수집·실행·통과, 신규104(program36/decode22/resolver·profile14/S1 18/전송·wire14), 실패/오류/skip0**이다. source2027은 8개 literal shard·실제 수집68modules·offline build에 걸쳐 고정됐다. 정적5/mypy10·offline build3/import2·기존226+정책18+등록6+파일6 byte 호환을 통과했다. Raw24frame256528byte는 그대로이며,41hook/66map/FD192·map-value866464byte(커널 오버헤드 제외)·private active80→128이다. 최대 signed Raw522603/524288(여유1685)다. 준비 실패/부분 성공·초기 ABI/VM/oracle/mypy·sandbox build 오류는 보존/가산0, **전체 수집/실행0**이다.

새 실제 Spark CUDA25(0:22/예상600:3)/16KiB에서 root 생성1/4의 저장된 PID가 원래 worker와 일치하고, pOSInfo/source가 각각 private 세대1/2에 결속됨을 확인했다. native404/task4·private34/정리 반환34·등록9·Core7·copied 정책2·miss0이다. 원래 pidfd 양성 종료/exit0 뒤 private Raw file+directory fsync ACK 후 해석했다. 자기 FD/cgroup/controller/sibling 원복과 제품6/image718·설치770/46regular/기존22prefix 해시 보존을 확인했다.

LOCAL 합성 S1 COMMIT/CAS·철회·fork·commit 불확실성·닫힌 Gap과 새 /tmp PG/API/archive의 ACK 유실·키 없는 재시작·동시 중복·비영 Credit hold/예약/quota 불변을 검증했다. **실제 private ACK와 cached 필드 관측은 제품 source/S1·중앙 ACK·전체 cached-client/FD/GPU 수명·독립 fence·사용자 LWS 정산 완료가 아니다.** reference2/퇴역 확정0·Free15 미확인 의무1/missing-object1·미분류 call21/control0x801402/3byte를 유지한다. DB35·업무 source/Unknown/Credit/slot/정산 쓰기·Unknown 재조회0이다.

raw438/audit `5ac35371`/result `5cde9726`·옛447/SQL62/uv.lock/원본11/동결45 보존·자기 live0이다.

**다음 P1-O3/R2-A 개발·시험:** 정확한 Device class0x80/control0x801402의 양쪽 handler·inline3byte ABI·wrapper와 실패/퇴역/재사용/경쟁 replay를 검증하고, FD alias/held reference·실패 rollback/동시 등록/close·OS-event/map 수명을 연결한다. 이어 같은 공식 설치물 source/S1/내구 Raw/headACK·원래 user cut/pidfd 종료 → 독립 전체 allocation/end/fence → 동일 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**다.

## v0.810 이력 — 원래 파일 세대 연결·기존 권위/회계 경계 유지

[파일 세대·정리 반환 계약](original-unix-file-generations.md) · [검증 기록](../evidence/original-unix-file-generations-2026-10-20.json).

명시 Unix private-file mode를 **기존 actor/S1 COMMIT·v2 전송/archive/headACK**에 연결했다. 원래 성공 open만 새 세대를 만들고, 같은 공개 최종 정리 entry/return·전체 세대 CAS·재사용·held file 일치 및 모든 native 호출 출처를 연결한다. FD 숫자/kernel 주소를 내보내거나 늦게 객체를 채택하지 않는다. 공개4hook 추가로37hook/64map/FD178, map-value816224byte(커널 오버헤드 제외), private active64→80, Raw24frame256528byte다. 새 source/회계기·host 설치/RBAC/권한·전역 READS 확대·옛 Raw/닫힌 Gap 변경0이다.

**관련84파일 3131건 수집·실행·통과, 신규111(program40/decode28/layout11/S1 18/전송·wire14), 실패/오류/skip0**이다. 고정 생산 source에서 주72파일2359건을 실행한 뒤, 해당 cohort 밖의 오래된 공유 TEST fixture 기본값만 보완하고 12파일772건을 추가 실행했다. 생산 구현·실제 수집65modules는 두 snapshot에서 동일하며, 보완한 helper의 native 함수는 주 cohort에서 호출하지 않는다. 초기37실패/65통과를 BASE에서도 그대로 재현했다. 최종 source2019, 정적5/mypy12·offline build3/import2·기존226+정책18+등록6 byte 호환·최대 signed Raw521802/524288(여유2486) 통과다. 준비 실행·초기 producer/VM/fixture/mapping/사적 검증 실패는 봉인하고 가산0이다. **전체 수집/실행0**, 첫 배포판 전수 수용은 남는다.

LOCAL 합성 native로 S1 COMMIT/CAS·철회·fork·commit 불확실성·원래 Gap을, 새 `/tmp` PG/API/archive로 ACK 유실·키 없는 재시작·동시 중복·partial/revoked/missing/reorder/early-end·비영 Credit hold/예약/quota 불변을 검증했다. 합성 증거는 실제 source/fence/회계 권위가 아니다.

같은 승인 Spark의 공개 archive7파일·BTF/file184/private_data+24·실제 최종 free disassembly를 대조했다. **새 실제 CUDA25(0:22/예상600:3)/16KiB**에서 native404/task4·private 세대34/최종 정리 반환34·native 출처404/404·등록9건/target세대2·miss0을 관측했다. 원래 pidfd를 GPU 전에 보유하고 양성 종료/exit0 뒤 private Raw file+directory fsync ACK를 받았다. 자기 FD/cgroup/controller/sibling 원복과 제품6/image718·설치770/46regular/기존22prefix 해시 보존을 다시 확인했다. 보호된 rm_cleanup 지점은 disabled errno22 거절을 보존하며 우회0이다.

**private 저장소 정리 반환은 전체 Unix FD alias/참조 수명·cached ProcID·GPU 물리 반환·독립 fence·제품 source/S1·중앙 ACK·사용자 정산 완료가 아니다.** native reference2/퇴역 확정0·Free15 미확인 의무1/missing-object1·외부 수신자2·미분류 call21/control0x801402/3byte를 유지한다. DB35·제품 rollout/RBAC/host 설치·업무 source/Unknown/Credit/slot/정산 쓰기·Unknown 재조회0이다.

raw447/audit `72a9c15c`/result `946852fd`·옛391/SQL62/uv.lock/원본11/동결45 보존·자기 live0이다.

**다음 P1-O3/R2-A 개발·시험:** 이번 native/private 출처를 원래 root client 생성·clientOSInfo 선택·cached ProcID에 연결하고, FD alias/held reference·실패 rollback/동시 등록/close·OS-event/map·정확한0x801402를 검증한다. 이어 공식 같은 설치 source/S1/내구 Raw/headACK·원래 user cut/pidfd 종료 → 독립 전체 allocation/end/fence → 동일 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**다.

## v0.809 이력 — 같은 관측 경로의 최소 등록 확장·물리/정산 경계 유지

[원래 등록 연결 계약](original-unix-registration.md) · [검증 기록](../evidence/original-unix-registration-2026-10-20.json).

정확한 root class0x41/0x202/40바이트 조회를 기존 native replay에 연결하고, **명시 Unix registration mode**를 기존 actor/S1 COMMIT·v2 전송/archive/headACK에 연결했다. 원래 kernel nvfp/argcopy의 entry/return에서 selector 분류·ctl/held file 존재·type·정확한 경계값 일치만 보존한다. FD 숫자/포인터를 내보내거나 늦게 FD를 채택하지 않는다. 기존33hook/57map/FD159·22frame255440byte이며 private active 값만32→64(+32768byte), map-value794560byte(커널 오버헤드 제외)다. 새 권한/host 설치/source/회계기·전역 READS 확대·옛 원문/닫힌 Gap 변경0이다.

고정 source2011에서 **관련67파일2248건 수집·실행·통과, 신규75(program16/decode24/S1 18/전송7/Core10)와 기존 추가 회귀26, 실패/오류/skip0**이다. 합성 S1 COMMIT/CAS·철회·fork·commit 불확실성·불변 Gap, 새 /tmp PG/API/archive의 ACK 유실·키 없는 재시작·동시 중복·비영 Credit hold/예약/quota 불변을 검사했다. 정적5/mypy12·offline build3/import2·기존226 BPF/wire/reference 비교·최대 signed Raw518800/524288(여유5488)도 통과했다. 준비2248·121/51/1과 worker oracle 형식 조기 거절 보강·초기 VM/MODE fixture·sandbox mapping/cache·사적 검증 예상 참조 수 오류는 별도 보존/가산0이다. **전체 수집/실행0**이며 first-release 전수 수용은 남는다.

공개 archive7파일·실제 module/disassembly와 LOCAL/실제 ARM64 C ABI 단언7개를 대조했다. **새 실제 Spark 단일 CUDA25(0:22/예상600:3)/16KiB**에서 source62modules·native404/task4·등록 연결9건·Core7·copied 정책2와 probe miss0을 검증했다. 원래 pidfd를 GPU 전에 보유하고 양성 종료/exit0 뒤 private Raw file+dir fsync ACK를 받았다. 자기 FD/cgroup/controller/sibling 원복과 제품6/image718·설치770/46/22prefix 보존을 확인했다.

관측 native reference2/퇴역 확정0·Free15 미확인 의무1/missing-object1·외부 수신자2·opaque-or-failed63/uncertain321을 유지한다. **등록9건은 완전한 FD generation/close-deferred·cached ProcID 증거가 아니며**, 다음 미분류는 call21/control0x801402/3바이트다. native release/프로세스 종료/private ACK는 제품 live source/S1·중앙 ACK·전체 GPU/독립 fence·사용자 정산 수용이 아니다. DB35·제품 rollout/RBAC/host 설치·업무 source/Unknown/Credit/slot/정산 쓰기·Unknown 재조회0이다.

raw391/audit `119edf5b`/result `18505194`· 옛150/SQL62/uv.lock/원본11/동결45 보존·자기 live0이다.

**다음 P1-O3/R2-A 개발·시험:** 원래 Unix FD generation/open-close/held reference/deferred cleanup·clientOSInfo/cached ProcID·OS-event/map과 정확한0x801402 계약을 연결하고 실패/rollback·동시 등록/close·FD 재사용·재시작/현재성·필요한 실제 수집을 검증한다. 이어 공식 같은 설치 source/S1/내구 Raw/headACK·원래 user cut/pidfd 종료 → 독립 전체 allocation/end/fence → 동일 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**다.

## v0.808 이력 — 미관측 Free의 불필요한 오염 분리·물리/정산 경계 유지

[미관측 Free 계약](unobserved-native-free.md) · [검증 기록](../evidence/unobserved-native-free-2026-10-20.json).

기존 copied-policy mode의 같은 native replay에서 **성공한 미관측 NVOS00 Free를 별도 미확인 의무로 기록**한다. 원래 live client·정확한0x29/16바이트·성공 status 두 개·불변 scalar·nonroot 조건에만 적용한다. 기존 `missing-object`는 삭제하지 않으며, 앞선 퇴역 generation은 후보일 뿐 현재 객체로 채택하지 않는다. 나중 root Free 뒤에도 의무가 남는다. 실패·입력 변경·이전 opaque·겹친 변경은 기존 차단을 유지한다. 미관측 Free만으로 무관한 관측 참조 전체를 오염시키지 않되, 캐시 무효화 가능성이 있으므로 read/no-op·객체 부재·물리 반환으로도 취급하지 않는다. 전역 READS/Raw/wire·새 source/회계기·과거 원문/Gap 변경0이다.

고정 source2004에서 **관련62파일2147건 수집·실행·통과, 신규65(Free58/전송7), 실패/오류/skip0**이다. 같은 합성 S1 COMMIT/CAS·철회·commit 불확실성·fork·닫힌 Gap, 전송/API/archive의 ACK 유실·키 없는 재시작·동시 중복·비영 Credit hold/예약/quota 불변을 새 /tmp fixture로 시험했다. 별도 합성 변형4096/삽입 Free85930은 native generation/parent/origin/퇴역 시계와 잔여 의무를 대조했으며 pytest 수에 가산0이다. 정적5·mypy2·offline build3/import2·기존226 BPF/wire/reference 비교·signed Raw518804/한도524288도 통과했다. 준비193/7·초기 mypy tuple/set 변수명 충돌을 별도 보존하며 **전체 수집/실행0**이다.

공개 archive7파일의 NVOS00 wrapper·compatibility NULL-resource 분기·object별 캐시 무효화를 대조했다. **새 실제 수집이 아닌 v0.807 Spark 원문의 재해석**에서 call15 의무1과 기존 missing-object1을 보존하고 call16 재생 뒤 **다음 미분류 call17/0x202/40바이트**를 확인했다. 관측 참조1/퇴역 확정0·Core6·외부 수신자2·후속 uncertain324/opaque-or-failed63을 유지한다. 실제 source/S1/headACK·cached ProcID·Unix FD·전체 GPU/독립 fence·정산 수용이 아니다. 이번 cluster GET/쓰기·설치/rollout/host/RBAC·업무 source/Unknown/Credit/slot/정산 쓰기·DB35 접근0이며 제품 live 상태는 재조회하지 않았다.

raw150/audit `49ecf44b`/result `8c2d5fb8`· 옛310/SQL62/uv.lock/원본11/동결45 보존·자기 live0이다.

**다음 P1-O3/R2-A 개발·시험:** 정확한0x202 class/ABI/handler, REGISTER_FD/OS-event/map과 실제 Unix FD generation·refcount/실패 rollback·close-deferred·cached ProcID 출처를 연결하고 실패·경쟁·재사용·재시작·필요한 새 실제 수집을 시험한다. 이어 공식 같은 설치 source/S1/내구 Raw/headACK·사용자 cut/원래 pidfd 종료 → 독립 전체 allocation/end/fence → 동일 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**다.

## v0.807 이력 — Core와 Unix 변경 경계 분리·idempotent Free 다음

[Core/Unix FD 경계 설계](core-control-fd-boundary.md) · [검증 기록](../evidence/core-control-fd-boundary-2026-10-20.json).

원래 live root/object generation과 정확한 class/control/payload ABI에 결속한 **Core6건의 query/ID-validation 분류**를 기존 native replay에 연결했다. 전역 READS를 늘리지 않고 실패·입력 변경·퇴역/늦은 채택·겹친 정책·이전 불확실성을 보존한다. 여섯 명령은 RmGetDeviceFd의 기본 skip 경로이며 별도 device-ref 명령0xfd0104/0xe00101과 구분한다. Core0x215 검증은 Unix0xd4의 실제 FD 부착이 아니다. 기존 FD/REGISTER_FD 링크·close/deferred·cached ProcID·physical/accounting 권위는 여전히 미확립이다.

고정 source2002에서 **관련60파일2082건 수집·실행·통과, 신규76(Core S1 4 포함), 실패/오류/skip0**이다. 정적5·mypy3·offline build3/import2·기존226 BPF/wire/reference 비교도 통과했다. SDK archive13파일/실제 C header ABI6개를 대조했다. 최대 signed Raw518804/한도524288·여유5484byte는 그대로다. 준비154 두 번/초기 include·fixture 메타데이터·로그 충돌은 보존하고 최종 통과에 가산0, **전체 수집/실행0**이다.

같은 승인 Spark/node/helper/boot/module·권한/mount를 재확인한 **새 실제 실행**에서 source59 modules·기존33hook/57map/FD159·map-value761792byte·CUDA25(0:22/예상600:3)/16KiB를 검증했다. 원래 pidfd를 GPU 전에 보유하고 양성 종료/exit0 뒤 Raw22frame255440byte·private file+directory fsync ACK 후 해석했다. 자기 FD/cgroup/controller/sibling 원복·정확한 자기 빈 cgroup 제거와 제품6/image718·설치770/46/기존22prefix 보존을 확인했다. 초기 두 준비 시도는 로그 이름 충돌로 GPU 전 종료됐다. 제품 source/S1/중앙 ACK·물리 반환·비영 정산 수용은 아니다.

native404/task4·정책2건과 Core6건(call8..13)을 결속했다. **관측 reference1/퇴역 확정0**이며 call15 성공 Free의 `missing-object`·후속 uncertain326/opaque-or-failed63을 보존한다. descriptor18/참조0·virtual route18/참조0·system44/contiguous45/DMA109의 native release 표시는 전체 GPU/물리 권위가 아니다. Unix disabled qualification에서는 open/close/dev_get/dev_put와 outer `nvidia_unlocked_ioctl`의 entry/return 등록·FD 정리가 성공했다. 정확한 이름 nvidia_ioctl/RmGetDeviceFd는 symbol/ftrace에 없었다. 추가 Unix BPF/link/활성 sample·FD 수집은0이다.

raw310/audit `33c0364b`/result `7ff4a8fb`·옛157/SQL62/lock/원본11/동결45 보존·자기 live0·DB35/제품 설치/rollout/RBAC/새 host service/업무 source/Unknown/Credit/slot/정산 쓰기0이다.

**다음 P1-O3/R2-A 개발·시험:** 공개 build RS_COMPATABILITY_MODE=1의 미관측/idempotent Free(call15)를 모델링한다. 없는 resource도 NV_OK일 수 있으므로 상태 성공을 부재/물리 반환으로 해석하지 않되, 관측 참조와 미확인 외부 의무를 분리해 불필요한 전체 오염도 줄인다. 중복 Free·재사용·실패·경쟁·현재성·재시작·원래 Gap을 시험한다. 이어 정확한0x202/REGISTER_FD/OS-event/map·실제 Unix FD generation/rollback/close-deferred·cached ProcID와 필요한 새 실제 수집 → 공식 같은 설치 source/S1/Raw/headACK·user cut/원래 pidfd 종료 → 독립 전체 allocation/end/fence → 같은 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**다.

## v0.806 이력 — 정책 변경과 참조 이력 분리·물리/정산 권위 미확립

[PID 정책·참조 계약](inherited-policy-replay.md) · [검증 기록](../evidence/inherited-policy-replay-2026-10-20.json).

원래 성공한 copied-policy mode에서만 PID 상속 목록의 교체·COMPOSE·REQUIRE·REVOKE를 해석하고 **기존 native reference replay**에 연결했다. 초기 미관측 목록은 빈 목록과 구분하며, target 숫자는 수신 PID가 아니다. REQUIRE는 권리를 부여하지 않고 조건부 allow mask도 실제 권한은 아니다. 알려진 목록 변경과 native 생성/duplicate/retirement를 분리하되 실패·미지원·이전 opaque·겹친 변경의 불확실성은 유지한다. 원래 root 호출의 task generation/start 출처를 기록하지만 cached ProcID·process birth를 증명하지 않는다. `0xd04` READS 추가/새 회계기/새 hook·host 설치/과거 Raw·닫힌 Gap 변경0이다.

고정 source2000에서 **관련59파일2006건 수집·실행·통과, 신규93(정책/참조59·모델링된 S1 34), 실패/오류/skip0**이다. 정적5·mypy3·offline wheel build3/import2·기존226 BPF/wire/reference 비교도 통과했다. 준비117/153 및 초기 수집 오류·C harness 초기 빌드 오류·sandbox cache 접근 실패는 보존하되 최종 통과 수에 가산하지 않았다. **전체 수집/실행0**이다.

공개 archive8파일·함수 본문8개를 대조한 성공 경로 C/Python 비교16384회 중 알려진 목록16141회가 일치했고, 미확인 초기 상속243회는 미확인으로 유지했다. 권한/컨테이너 stub을 사용하는 로컬 비교이지 실제 커널 실행은 아니다. 같은 원래 S1의 COMMIT/CAS·철회·commit 불확실성·재시작·fork·원래 Gap 보존은 합성 native fixture로 검증했다.

**새 실제 수집이 아닌 v0.805 Spark 원문의 재해석**에서 call5/6의 PID allow mask1→5와 client generation4의 변경을 확인했다. legacy client2/reference0은 그대로 보존하고 refined client2/reference1(퇴역 미확인)·외부 수신자 unresolved2를 별도로 보고한다. 다음 call8 `SYSTEM_GET_FEATURES(0x1f0)`부터 여전히 미분류/불확실하며 descriptor18/참조0·virtual route18/참조0을 유지한다. cached ProcID·global/cached rights·외부 위임/FD/VMA·전체 GPU·실제 source/S1/headACK·물리/fence·비영 정산 수용은 아니다.

raw157/audit `9a523da8`/result `2e6e20e8`·옛315/SQL62/lock/원본11/동결45 보존·자기 live0이다. 이 증분의 cluster GET/쓰기·설치/rollout·host 권한 변경·DB35·업무 source/Unknown/Credit/slot/정산 쓰기0이다. 기존 제품 live 상태는 재조회하지 않았다.

**다음 P1-O3/R2-A 개발·시험:** 정확한 control ABI/구현과 원래 client/process 관측을 연결한다. call8의 조회 후보를 근거로 분류하고, call11 **Core0x215의 ID 검증과 실제 FD 부착 Unix0xd4를 구분한다.** Core 반환/0xd4 누락으로 부착 부재나 fence를 추정하지 않는다. 부착/분리·참조/지연 수명·실패 원복과 cached ProcID 출처를 모델링하고 실패·경쟁·재사용·재시작·필요한 새 실제 수집을 검증한다. 이어 공식 같은 설치 source/S1/Raw/headACK·user cut/원래 pidfd 종료 → 독립 전체 allocation/end/fence/whole live source → 같은 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**다.

## v0.805 이력 — 정확한 공개 복사 경계로 실제 수용·PID target 오해 금지

[복사·S1 계약/실제/잔여](inherited-policy-kernel-copy.md)·[봉인 검증](../evidence/inherited-policy-kernel-copy-2026-10-20.json). 실제 등록 가능한 공개 os_memcpy_from_user를 원래 NVOS54 control/source주소/길이/slot에 결속하고 성공 반환 뒤 kernel 목적지11바이트(8+3, padding 제외)만 수집한다. 실패 copy는 payload 부재·중첩/누락/현재성/CAS는 Gap·사용자 포인터는 비교만 한다. 기존 descriptor tag3/private active·22frame255440byte를 재사용하고 명시 개발 profile을 **기존 FD actor/S1·원문 COMMIT/해석·v2 전송/archive/headACK**에 연결했다. 새 회계기/권위0·옛 mode/Raw/닫힌 Gap 불변이다.

고정 source1997 **관련57파일1913수집/실행/통과·신규116(program58/decode19/S1 32/전송7)·실패/오류/skip0·정적5/mypy12·offline build3/import2 exit0·기존226 BPF/wire/reference 동일·전체 수집/실행0**이다. 준비58/16/4/116 가산0·최종 reader 중 source 변경/중단0이다. 최대 signed Raw518804byte/한도524288/여유5484byte·33link/66 miss counter 상한도 통과했다. LOCAL S1/새 `/tmp` PG/API/archive/headACK의 native는 합성이다.

새 실제 Spark 33hook/57map/FD159·map-value761792byte에서 **원래 정책 요청2건의 성공한 kernel copy**를 수집했다. native404/error0/task4·system44/contiguous45/DMA109·typed 구성요소·CUDA25(0:22/예상600:3)/16KiB·probe miss0·GPU 전 보유한 원래 pidfd 양성 종료/exit0 뒤 private Raw file+dir fsync ACK·자기 FD/cgroup/controller/sibling 정리를 확인했다. 실패한 초기 타입 연결/시험 FD 집계 두 시도는 GPU 전 종료/정리됐으며 별도 보존·가산0이다.

두 요청은 원래 call5/6의 **PID type4·mask1/action0, mask4/action4**, copy/control status 모두0이다. 공개 source는 type4의 target 정수를 수신 PID로 쓰지 않고 source/destination RM client cached ProcID(특정 kernel destination은 current process)를 비교한다. target 숫자를 worker/cut PID에 매칭하거나 control0xd04를 READS로 넣지 않는다. **위임/소유권은 미완료**로 client2/reference0·unclassified-control1/후속 uncertain336/opaque-or-failed63·18 route 참조None·task출처23/DMA 미관측 backing20을 보존한다. 실제제품 source/S1·중앙 ACK·user window/종료 결속·물리/fence·LWS 비영 정산/다중노드 수용은 아니다.

raw315/audit `418e8232`/result `a89e685e`·옛312/SQL62/lock/원본11/동결45·770/46/22prefix/제품6/image718 보존·자기 live0·DB35/업무 source/Unknown/Credit/slot/정산 쓰기0·Unknown 재조회/제품 설치/rollout0이다.

**다음 P1-O3/R2-A:** 공개 PID 정책의 권리/action/REQUIRE/COMPOSE/REVOKE와 원래 RM client/process 신원을 모델링하고 native 참조 생성/duplicate/retirement와 미해결 외부 위임을 분리·실패/경쟁/재시작/같은 Raw/S1·실제2정책을 검증한다. 이어 공식 설치물의 원래 source/S1/headACK·user cut/각 자원 구간/원래 pidfd 종료 → 독립 전체 allocation/end/fence/whole live source → 동일 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. Unknown 우회·선택 확대0·**첫 팀 사용 배포판 미완료**다.

## v0.804 이력 — 정책 관측 구현·정확한 지점 제약과 실행 가능한 대안 분리

[계약·로컬 구현·실제 지점](inherited-policy-observation.md)·[봉인 검증](../evidence/inherited-policy-observation-2026-10-20.json). 기존 native 호출/descriptor/private active 공간으로 kernel-owned 공유 정책11바이트(8+3, padding 제외)·반환을 결속하는 명시 진단 수집/해석을 구현했다. 1024 원래 호출·22frame/255440byte 그대로이며 CAS/현재성/누락/중첩/입력·반환 변경은 Gap·원래 Raw/닫힌 Gap 불변이다. control0xd04는 READS가 아니며 위임/참조·물리/회계 권위는 false다. **새 진단은 제품 source/S1 profile에 미등록**이다.

source1990(기존 소스 집합에 metadata/example/lock40 추가 검증+신규 Python5) **관련53파일1797수집/실행/통과·신규75(program60/decode15)·실패/오류/skip0·정적5/mypy7·offline build3/import2 exit0·기존226 BPF/wire/reference 동일·전체 수집/실행0**이다. 준비53/15/75 가산0·최종 reader 중 source 변경/중단0이다.

**실제 payload·새 BPF verifier 수용은 미완료**다. 같은 승인 Spark/module의 정확한 handler는 kallsyms에 있으나 ftrace에는 없고, disabled entry/return 등록도 각각 errno22로 거절됐다. 같은 속성의 기존 os_lock_user_pages는 모두 등록/정리에 성공했다. 따라서 ftrace 부재만을 근거로 막은 것이 아니라 실제 지점 제약을 대조했다. 공개 **os_memcpy_from_user는 ftrace 존재·disabled entry/return 등록/정리 모두 성공**했다. 이 시험은 BPF/link/enabled event/GPU/payload0이며 성공 사본이나 제품 source/S1·정산 증거가 아니다. 임의 offset·비슷한 함수·사용자 포인터 읽기 우회0이다.

raw312/audit `f6e6ff0a`/result `fadbdd01`·옛296/SQL62/lock/원본11/동결45·770/46/22prefix/제품6/image718 보존·자기 live0·DB35/업무 source/Unknown/Credit/slot/정산 쓰기0·Unknown 재조회/제품 설치/rollout0이다. 계획 hook2/map1(64byte)/FD7은 새 정책 수집의 계획 영향이며 실제 설치 수치가 아니다.

**다음 P1-O3/R2-A:** 실제 등록 가능한 공개 복사 경계의 원래 source/목적지/길이/slot을 entry에 private 결속하고 성공 반환 뒤 kernel-owned 목적지만 읽는다. 실패/부분 복사·다른 입력·중첩·세대/현재성/CAS·재시작·fresh actual payload를 검증한다. 이어 원래 source/S1·내구 Raw·head/ACK → 위임 이력 → user cut/각 자원 구간·원래 pidfd 종료·독립 전체 allocation/end/fence/whole live source → 동일 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**이며 새 프로젝트/timeout/SQL Unknown 우회·선택 확대0이다.

## v0.803 이력 — 생성 출력 계약 보정·정책 변경/원래 위임 미해결 분리

[계약·실제·잔여](public-root-class-normalization.md)·[봉인 검증](../evidence/public-root-class-normalization-2026-10-20.json). 정확한 NVOS21/64 root 생성의 클래스0/1/0x41→0x41 출력 정규화를 원래 소유권 재생에 반영했다. 비교용 tuple만 바꾸고 원문·다른 입력·실패/overlap/live 재사용/duplicate·기존 생성 handle INOUT을 보존한다. 정확한 build-version query header만 비변경으로 구분하며 **공유 정책 변경0xd04는 READS에 넣지 않는다**. 새 hook/map/profile/전송/권한/회계기·설치0이다.

고정 source1945 **관련51파일1722수집/실행/통과·신규81(root/query44·S1 30·전송7)·기존 backing/S1/startup 추가 회귀55·실패/오류/skip0·정적5/mypy1·offline build3/import2 exit0·기존226 BPF/wire/reference 동일·전체 수집/실행0**이다. 준비78통과/1실패(TEST 중복 clock)·79/85/55건은 가산0이다. 원래 reader 실행 중 source 변경/중단0·Raw 한도/최대518406byte/여유5882byte 그대로다.

새 실제 Spark CUDA25(0:22/예상600:3)/16KiB에서 root client 세대1/4 두 개와 초기 client의 native retirement를 인식했다. native404/error0·task4/root404·system44/contiguous45/DMA109·virtual18/import0·typed 해석·probe miss0·원래 pidfd 양성 종료/exit0 뒤 private Raw fsync ACK·자기 FD/cgroup/controller/sibling 정리를 확인했다. 기존31hook/56map/FD152·22frame255440byte 그대로이며 다른 epoch와 합치지 않는다.

**참조·위임/전체 GPU 수용은 아직 미완료**다. 공유 정책 control1/그 후 uncertain-client336/opaque-or-failed63·reference0·18 route의 참조None·task출처23/DMA 미관측 backing20을 유지한다. 실제0xd04/12byte 요청은 client의 상속 공유 정책을 바꾸며 payload 대상/동작은 아직 관측하지 않았다. 성공/header/누락만으로 이를 무해한 query나 위임 종료로 해석하지 않는다. native Free·phase27·PID 종료/private ACK도 물리/fence·제품 source/S1·중앙 ACK·사용자 정산이 아니다.

LOCAL S1/새 `/tmp` PG/API/archive/headACK는 synthetic native이며, 보정된 순수 replay로 원래 닫힌 S1 Gap을 재개·재작성하지 못하도록 검증했다. raw296/audit `990cc3bb`/result `9808592f`·옛265/SQL62/lock/원본11/동결45·770/46/22prefix/제품6/image718 보존·자기 live0·DB35/업무 source/Unknown/Credit/slot/정산 쓰기0·Unknown 재조회/설치/rollout0이다.

**다음 P1-O3/R2-A:** 동일 원래 호출의 kernel-owned 공유 정책 payload·반환·현재성을 전향적으로 관측하고 기존 위임 이력과 연결·실패/경쟁/재시작 시험한다. user 포인터나 query whitelist로 우회하지 않는다. 이어 원래 user cut/각 자원 구간·원래 pidfd 종료의 동일 제품 S1 → 독립 전체 allocation/end/fence/whole live source → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. Unknown 우회·전역 heap0·선택 확대0·**첫 팀 사용 배포판 미완료**다.

## v0.802 이력 — 공개 요청 경로 보정·소유권/물리 증거 분리

[계약·실제·잔여](nvos02-os-descriptor-routing.md)·[봉인 증거](../evidence/nvos02-os-descriptor-routing-2026-10-20.json). 공개580.178.04 source7파일/원 archive를 대조해 command0x27/56byte/kind4/클래스0x71의 **가상 주소 등록 요청**과 DMA-BUF import 의무를 분리했다. wrapper FD/포인터 존재만으로 backing를 동일시하지 않는다. 같은 task-page mode의 정확한 ABI만 분류하고, 다른 ABI/옛 mode의 import 완전성·알려진 경로의 모순/Gap은 유지한다. 참조 세대 미확립은None·기존 미해결 사유를 보존하며 새 실행/물리/fence/회계 권위·profile·권한·설치0이다.

고정 source1942 **관련44파일1586수집/실행/통과·신규77(route40/S1 30/전송7)·실패/오류/skip0·정적5/mypy2·offline build3/import2 exit0·기존226 BPF/wire/reference 동일·전체 수집/실행0**이다. 준비37통과/2실패 두 회·39/51건과 새 참조 guard 순수 재생 거절은 별도 보존/가산0이다. 원래 독자 실행 중 source 변경/중단0·Raw 최대518406byte/여유5882byte 그대로다. LOCAL S1/새 `/tmp` PG/API/archive/headACK는 synthetic native이며, 고친 decoder로도 원래 닫힌 S1 Gap을 재개·재작성하지 못하도록 시험했다.

새 source의 실제 단일 CUDA25(0:22/예상600:3)/16KiB에서 **typed 관측 구성요소 해석이 통과**했다. native404/error0·task4/root404·system44/contiguous45/DMA109·virtual-request18/import0·관측 세대 모두phase27·probe miss0·원래 pidfd 양성 종료/exit0 뒤 private Raw fsync ACK와 자기 정리를 확인했다. 기존31 hook/56map/FD152·22frame255440byte 그대로이며 옛 epoch와 합치지 않는다. phase27/종료/private ACK는 물리 반환·제품 source/S1·중앙 ACK·정산 수용이 아니다.

**native 소유권과 전체 GPU 증거는 아직 미완료**다. 실제18 route의 참조 세대는None, client/reference0·changed-input2/uncertain-client339/opaque-or-failed63을 보존한다. sequence1/4 root 요청의 클래스0→0x41 정규화와 생성 handle 출력을 입력 변경으로 판정하고 있다. 공개 Unix source는 userspace root 클래스0/1/0x41을0x41로 정규화한다. task 출처23/DMA 미관측 backing20·user cut/양성 종료의 동일 제품 S1·독립 allocation/end/fence·사용자 LWS 비영 정산/다중노드는 이 typed 수용만으로 증명되지 않는다.

raw265/audit `a059deb4`/result `4eb1b5fe`·옛295/SQL62/lock/원본11/동결45·770/46/22prefix/제품6/image718 보존·자기 live0·DB35/업무 source/Unknown/Credit/slot/정산 쓰기0·Unknown 재조회/설치/rollout0이다.

**다음 P1-O3/R2-A:** 정확한 공개 root 클래스 정규화·생성 handle INOUT 계약을 원래 소유권 재생에 반영하고 임의 입력/클래스 변경·경쟁·재사용·실패/opaque·같은 Raw/S1/재시작/현재성을 시험한다. 이어 원래 user cut/각 자원 구간·원래 pidfd 종료의 동일 제품 S1 → 독립 전체 증거/whole live source → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. Unknown 우회·전역 heap0·선택 확대0·**첫 팀 사용 배포판 미완료**다.

## v0.801 이력 — native 미관측 사실을 보존하는 task 세대·완전성 Gap 분리

[계약·실제·잔여](original-task-page-origins.md)·[봉인 증거](../evidence/original-task-page-origins-2026-10-20.json). 새 명시 profile만 native 진입 출처와 기존 initial-wake의 정확한 task/birth 출처를 구분한다. task 진입·반환은 같은 ordinal/start/worker와 native 부재를 재검사하고, 기존 세대 CAS/실패·Gap을 유지한다. `invocation=None`·`native-invocation-not-observed`를 남기며 UserView/physical/fence/정산 권위는 추가하지 않는다. 기존31 hook/56 map/FD152·22frame255440byte·새 권한/설치/회계기0이다.

고정 source1938 **관련41파일1509수집/실행/통과·신규56(세대21/S1 28/전송7)·실패/오류/skip0·정적5/mypy16·offline build3/import2 exit0·기존226 BPF/wire/reference 동일·전체 수집/실행0**이다. 준비21/35·초기 collection/VM fixture 오류·lint7·원격 import 준비 실패/GPU0는 별도 보존/가산0이다. 원래 독자 실행 중 source 변경/중단0·v2 고정 최대 Raw518406byte/여유5882byte다.

같은 승인 Spark의 실제 단일 CUDA25(0:22/예상600:3)/16KiB·native404/error0·task4/root404에서 system44(native34/task1 출처10)·contiguous45(native32/task1 출처13)·DMA109·pages guard error0·관측 세대 모두phase27·probe miss0을 확인했다. 원래 pidfd 양성 종료/exit0 후 Raw fsync ACK·자기 FD/cgroup/controller/sibling 복원이다. 과거 epoch와 합치지 않으며 phase27/종료는 물리 반환이 아니다.

**전체 typed chain은 여전히 import 완전성 조건에서 거절**된다. kind4/클래스0x71 후보18개·import0개이며, 같은 Raw의18 descriptor는 pointer-present/FD-absent다. 클래스만으로 DMA-BUF import라고 단정하거나 검사 제거로 성공 처리하지 않는다. 실제 private ACK는 제품 source/S1·중앙 head/ACK가 아니고, LOCAL S1/새 `/tmp` DB 전송은 synthetic native다. 사용자 LWS 비영 정산/전체 제품 수용도 아니다.

raw295/audit `e9a394f6`/result `c61f750f`·옛295/SQL62/lock/원본11/동결45·770/46/22prefix/제품6/image718 보존·자기 live0·DB35/업무 source/Unknown/Credit/slot/정산 쓰기0·Unknown 재조회/설치/rollout0이다.

**다음 P1-O3/R2-A:** OS_DESCRIPTOR의 공개 pointer/FD backing와 실제 import 경로를 구분하는 완전성 계약·실패/경쟁 시험 → 원래 user cut/각 자원 구간·원래 pidfd 양성 종료의 동일 제품 S1 결속/재시작·현재성 경쟁 → 독립 전체 allocation/end/fence·whole live source/S1 → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. Unknown 우회·전역 heap0·선택 확대0·**첫 배포판 미완료**다.

## v0.800 이력 — 진입 guard의 실제 원인 확인·중복 회계 없는 원문 결속

[구현·한계·다음](native-page-guard-s1.md)·[봉인 증거](../evidence/native-page-guard-s1-2026-10-20.json). 실제 pages10/13은 해당 thread의 native active 행이 없는 진입이었다. 정상 경로/미관측 여부나 전체 소유권까지 단정하지 않는다. 새 명시 진단의 두 표를 기존 actor/원래 S1·archive/headACK에 같은22frame로 보존하고 기존 typed 검사가 실패하면 같은 Raw·End=Gap을 유지한다. 새로운 회계기/source/key·실행/physical 권위·권한/host 설치·전역 heap0 조건은 없다.

기존31 hook/56 map/FD152·명시128행/guard6144byte, 기존512KiB v2 전송 그대로다. 최대 fixed-shape signed Raw518405byte로 상한을 늘리지 않았다. source1933 관련38파일1453수집/실행/통과·신규195·정적5/build3/import2 exit0·기본218 vector byte 동일·전체 수집/실행0이다. 두 실제 실행은 분리했고 최종22frame collector의 종료 후 원문/자기 정리와 LOCAL S1/DB 전송만 각각 수용했다. 실제 사용자 LWS 정산/물리/전체 제품 수용은 아니다.

다음은 같은 원인 실험 반복이 아니라 active 없는 pages의 원래 task/실행 구간·전향적 소유/세대 계약과 원래 user pidfd 양성 종료 증거의 동일 S1 결속이다. 현재 권한 상실/404/handle 교체·복구/종료 경쟁은 실행용 live 검사와 구분한다. 후속 독립 전체 증거/whole live source → 사용자 GPU/LWS 비영 정산·다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. raw295/옛238·보존 자료/기존 제품6·Unknown 불변·rollout0·첫 배포판 미완료다.

## v0.799 이력 — 추가 권한 없이 진입 오류/양성 종료 분리

[구현·실제·잔여](typed-page-guard-postexit.md)·[봉인 검증](../evidence/typed-page-guard-postexit-2026-10-20.json). 기존 OS guard와 native admission 정리를 재사용하고 같은31 hook에 map2/3072byte·FD2만 추가했다. 원래 pidfd로 양성 종료를 확인한 뒤 관측기를 닫기 전에 Raw를 보존한다. Start/live 권위·제품 source/S1·중앙 회계는 바꾸지 않았고 종료/phase27을 physical/fence로 올리지 않는다. 새 권한/host 설치·DB·global heap/PID 조건·선택 기능0이다.

실제 pages10/13은 모두 create-entry/unclassified로, 반환 상태와 구분됐지만 정확한 guard는 아직 미분류다. 종료 후 관측한34/32/109세대는 전부phase27이며 전체 typed chain은 계속 거절한다. 다음은 같은 용량/드라이버 교체 반복이 아니라 native active/scope/worker/ordinal-row/세대-CAS의 실제 계약 불일치 세분화·보정과 같은 제품 source/S1의 종료 증거 결속이다. 후속 사용자 GPU/LWS 비영 정산·지원 다중노드→동일 설치P2→고정P3/RC·안정 source 전수를 유지한다.

관련34파일1176수집/실행/통과·신규43·정적5/wheel4exit0·기본210 byte 동일·전체 수집/실행0이다. raw238/옛364·SQL62/lock/원본11/동결45·기존770/46/22prefix/제품6/image718 보존·자기 live0·DB35/Unknown/Credit/slot/정산 쓰기0·Unknown 재조회/rollout0·첫 배포판 미완료다.

## v0.798 이력 — 한 profile로 typed/S1 이식·실제 Gap과 수용 경계 구분

[구현·실제/LOCAL·다음](typed-native-lineage-capacity.md)·[봉인 증거](../evidence/typed-native-lineage-capacity-2026-10-20.json).1024 native를 typed/file/task와 기존 원래 S1/현재성·archive/head/ACK로 연결했다. 기본256과 이전 wire는 유지하고 새 profile만 고정용량을 함께 선언한다. 새 회계기/SQL·권한/hook/host 설치·자동 fallback·global heap0 조건은 없다. 관련26파일622수집/실행/통과·신규86·정적5/wheel4exit0·기본210 BPF byte 동일·전체 수집/실행0이다.

실제 CUDA/native404/task4/Raw20·249296byte와 자기 정리는 확인했으나 pages10/13 오류로 전체 typed chain은 거절됐다. 정상 음성 반환인지 관측 결함인지 현재 카운터로 발명하거나 Pod 종료/누락·private ACK로 GPU 반환/제품 source/S1/정산을 추정하지 않는다. 다음 최소 범위는 기존 guard provenance의 재사용과 원래 pidfd 종료 뒤 최종 Raw 순서다. 큰 권한을 다시 요청하거나 동일 용량 실험을 반복할 단계가 아니다.

raw364/audit `1575a32d`/result `e88dcc78`·기존770/46/22prefix/제품6/image718·이전254/199/239/218/SQL62/lock/원본11/동결45·자기 live0·DB35/Unknown/Credit/slot 쓰기0·이번 Unknown 재조회0·rollout0이다. 초기 실패는 봉인 자료에 남겼다. 후속은 독립 allocation/end/fence·whole live source/S1 → 같은 사용자 GPU/LWS 비영 중앙 정산/다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전체 회귀이며 **첫 팀 사용 배포판 미완료**다.

## v0.797 이력 — 실제 native 용량 병목 보정·기존 안전/호환 경계 유지

[구현·실제/LOCAL·다음](cuda-native-interval-capacity.md)·[봉인 증거](../evidence/cuda-native-interval-capacity-2026-10-20.json). 실제 CUDA 첫 할당 전의 native256 포화를 확인한 뒤, 기존 completion1024로404개 규모를 측정하고 새 명시1024 interval lane에서404개를 수용했다. opaque63은 실제 실패63건이 아니며 첫256 Gap을 고쳐 쓰지 않았다. 기본/typed24 BPF vector는 byte 동일이다. **typed/task/GSP·공식 source/S1 선택은 아직 기존 경계**이고 새 회계기·권한·hook point/host 설치나 전역 heap/PID 안정성 조건은 없다.

고정 source1920 관련374수집/실행/통과·신규37·경고4·정적5/wheel2exit0·전체 수집/실행0이다. 실제 private fsync ACK·원래 비특권 child/pidfd·자기 cgroup2GiB/64PID 정리/위치·FD복원은 제품 source/S1·exit callback·물리/정산 수용이 아니다. raw254/audit `9284e015`/result `092162b7`·770/46/22prefix/sibling/제품6/image718·이전199/239/218/SQL62/lock/원본11/동결45·자기 live0·DB35/Unknown/Credit/slot 쓰기0다. 준비37/타입3/사적 wheel 준비 오류는 별도 보존/가산0이다.

**다음:** 완료한 세 CUDA/native 실험 반복 대신1024 용량을 typed 이력/같은 원래 source/S1 bounded frame·chunk에 이식한다. opaque mapping/등록·원래 pidfd 종료/Raw 순서·GPU kernel/deferred/GSP·전체 FD/VMA/위임·독립 allocation/end/fence·whole factory/live 관측 → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전체 회귀다. Unknown 우회·선택 확대0·**첫 팀 사용 배포판 미완료**다.

## v0.796 이력 — 추가 승인·전역 안정성 조건 없이 실제 CUDA 지연 검증

[구현·실제/LOCAL·다음](cuda-stream-completion-qualification.md)·[봉인 증거](../evidence/cuda-stream-completion-qualification-2026-10-20.json). 이미 승인된 Spark/helper에서 자기 원래 비특권 자식/pidfd만 사용해 pending recorded event destroy0≠후속 stream 완료를 실제 확인했다. 이어 gate 명시 진행·event0·16KiB 데이터 일치·자기 cleanup/exit0/부모 FD복원이다. 새 hook/권한/서비스/설치·global heap0·전체 PID 무변화 조건을 더하지 않았다. 명시적 시험 도구이지 새 제품 권위/회계기/source나 자동 fallback이 아니다.

고정 source1919/기존1917동일·관련386수집/실행/통과·신규49·경고2·정적5exit0·전체 수집/실행0·build/rollout0이다. sandbox 소유권 때문에 생긴 초기374통과/12 setup 오류·재현12오류는 source/기대값/검사 완화 없이 원래 host 환경에서386건 전부 재검증했다. raw199/audit `87d0397b`/result `d1a0307b`·770/46/22prefix/제품6/image718·이전239/103/218/SQL62/lock/원본11/동결45·자기 live0·DB35/Unknown/Credit/slot 쓰기0다. 실제 CUDA API25회와 pytest 수는 구분한다.

**다음:** 완료한 OS/V6/ALL·동기 CUDA/IPC/event 시험 반복이 아닌 exact580 composite inventory/원래 native capture의 GPU kernel·driver deferred/GSP·전체 FD/VMA/위임·독립 allocation/end/fence·원래 whole factory/live source/S1 → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전체 회귀다. Unknown 우회·선택 확대0·**첫 배포판 미완료**다.

## v0.795 이력 — 잘못된 Device 선택지 제거·실제 클래스 범위로 판단

[계약·실제/TEST·다음](rm-public-class-query-scope.md)·[봉인 증거](../evidence/rm-public-class-query-scope-2026-10-20.json). 범용 내부 함수의 Device 분기를 공개 ioctl 기능으로 해석하지 않는다. 실험 선택지를 제거하고 기존 Subdevice 요청의 닫힌 입력 guard만 보완했다. 같은 승인 Spark·원래 비특권 자식/pidfd·같은16KiB NO_MAP 유지 중 클래스 추가 전후의 false/false/true/false 가시성을 확인했지만 CUDA/전체 physical·정산으로 올리지 않는다. 불필요한 global heap0 조건이나 새 승인/hook/source/회계기는 추가하지 않는다.

최종309수집/실행/통과·신규23·경고2·정적5/wheel2exit0·전체 수집/실행0이다. 실험321과 Model/실험 exit1·단계 미수집·사적 build 실패는 별도/최종 가산0이다. 자기 정상 정리/exit0·770/46/22prefix/sibling·제품6 이전 기준 보존·image718/rollout0·raw239/audit `09e7fb93`/result `c873497c`·이전103/218/SQL62/lock/원본11/동결45·DB35/Unknown/Credit/slot 쓰기0다.

**다음:** Device80/같은 ALL·OS/준비 반복이 아닌 exact580 지원 범위의 composite inventory·FD/VMA/위임·실제 CUDA/지연 완료·독립 allocation/end/fence·원래 whole factory/live source/S1 → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전체 회귀다. Unknown 우회·선택 확대0·**첫 배포판 미완료**다.

## v0.794 이력 — 추가 승인/서비스 없이 상속된 live source 어댑터 거절

[계약·LOCAL/실제 한계·다음](original-observer-process-owner.md)·[봉인 증거](../evidence/original-observer-process-owner-2026-10-20.json). 기존 paired controller는 이미 소유자 검사가 있었고 하위 구체 어댑터5개에 원래 PID 거절만 보완했다. source 파일/연결/journal 잠금/host exec 전에 거절하며 Known UID 정리의 live source 독립·같은 등록 key/CAS/audit·원격 payload·중앙 회계를 유지한다. 새 승인 단계/source/key/epoch/권위/회계기·thread 제한0이다.

LOCAL fork22·새 `/tmp` DB/API·SQLite의 관련378수집/실행/통과·신규20/보강2·경고6·정적5exit0·전체 수집/실행0·build/rollout0이다. Kubernetes/Ready/host는 TEST이고 실제 pilot/GPU/정산 수용은 아니다. 준비20·기존 타입3/lint5·동적 UUID 선택 exit4/실행0·사적 감사 AST 보정은 별도 보존/가산0이다. 실행 중 source·기대값/다른 live 시험은 유지했다. raw103/audit `8cced19c`/result `ca8157bf`·이전218/SQL62/lock/원본11/동결45·DB35/실제 클러스터 I/O0·Unknown/Credit/slot 변경0이다.

**다음:** 완료한 PID/SCM/Memory/ALL/준비 반복 대신 원래 whole factory Create·anchor·Start/exit·재시작·live 제품 source/S1·전체 FD/VMA/위임·지원 inventory/지연 완료·독립 allocation/end/fence → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전체 회귀다. 기존 Unknown 우회·선택 확대0·**첫 배포판 미완료**다.

## v0.793 이력 — 기존 수집/회계를 재사용한 사용자 import 수명 연결

[계약·실제/LOCAL·다음](original-user-import-lifetimes.md)·[봉인 증거](../evidence/original-user-import-lifetimes-2026-10-20.json). 기존 사용자 선택 view에 같은 원래 세대의 file/exporter callback을 불변 참조로 연결했다. 새 hook/profile/Raw 형식/source/key/table/회계기·승인 단계는 추가하지 않는다. 미해결 null·세대 불일치/역순 거절과 기존 원래 pidfd/cut·Raw COMMIT/재전송·중앙 회계를 유지한다. 같은 Spark의 독립 자기 SCM 큐 두 실행은 GPU/DMA FD 부재와 callback 반환의 차이를 확인하지만 전체 위임/물리/fence·비영 정산 권위는 아니다.

관련249수집/실행/통과·신규16·경고11·정적5/wheel2exit0·전체 수집/실행0이다. 사적 interpreter/umask 오류를 보정한 최종 결과만 집계했다. 실제2건 정상 정리·Spark770/46/22prefix/sibling·제품6 이전 기준 동일·image718/rollout0·raw218/audit `c0e73686`/result `0f1e47dc`·이전 원문/SQL62/lock/원본11/동결45 보존·DB35/중앙/Unknown/Credit/slot 쓰기0이다. Unknown 업무 재감사·최신 전체 설치 수용은 하지 않았다.

**다음:** 완료된 SCM/Memory/ALL/준비를 반복하지 않고 원래 whole factory Create·anchor·Start/exit·재시작·live 제품 source/S1·전체 FD/VMA/위임·지원 inventory/지연 완료·독립 allocation/end/fence → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전체 회귀다. 기존 Unknown 우회·선택 기능 확대0·**첫 배포판 미완료**다.

## v0.792 이력 — 예약 전 현재 권한 확인과 명시 정리의 조건 분리

[계약·실제/로컬·다음](original-native-current-access.md)·[봉인 증거](../evidence/original-native-current-access-2026-10-20.json). 초기와 같은 제한 SSAR/UID 정책을 원래 poll에 연결했다. 활성화 전 bootstrap current를 앞뒤로 검사하되 활성화 후 계획된 handoff와 close를 새 생성 권한으로 막지 않는다. 기존 중앙 회계/현재 권한/CAS를 재사용한다. 신규25 CPU/AST의 철회/경쟁/정리 시험을 포함해 관련9파일300수집/실행/통과·경고2·정적5exit0·전체 수집/실행0이다. 실제 원래 초기/poll SSAR22/GET5·정상 close/exit0을 확인했고 실제 RBAC 철회/확대는 하지 않았다.

기존 Unknown180/exposure block/quota2/2·WS1 원문4의0건/원래 host S1 부재를 확인했고 committed-copy recovery/새 사실/정산은 실행하지 않았다. handle missing과 빈 native root를 물리 권위로 읽지 않는다. 자기 UID 정리·825/46/28prefix/제품6/업무 상태 보존·image718/rollout0·raw305/audit `853d8edd`/result `7010ec44`·이전 원문/SQL62/lock/원본11/동결45·DB35 I/O0다.

**다음:** 이번 감사/Memory/ALL/준비 반복이 아닌 whole native factory의 Create·anchor·Start/exit·재시작·live 관측 source/S1·전체 FD/VMA/위임·지원 inventory/지연 완료·독립 allocation/end/fence → 같은 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. 적격 복구 입력 없는 과거 Unknown 해제·새 source/project 우회·선택 확대0·**첫 배포판 미완료**다.

## v0.791 이력 — 실제 S1 헤더 계약 수정, 준비와 사용자 실행 수용 구분

[계약·실제/로컬·실패·다음](original-bootstrap-header-scope.md)·[봉인 증거](../evidence/original-bootstrap-header-scope-2026-10-20.json). S1 헤더 최상위 scope3개와 target 전체를 펼치던 startup 해시의 불일치를 수정했다. 전체 선언/digest는 유지하며 검사를 완화하지 않았다. 관련8파일275수집/실행/통과·신규5·경고2·정적5exit0·전체 수집/실행0이다. 실제 source4 현재/session0, 수정 후 원래 PID1/kubelet/primary·SSAR22/GET5/ALL3 준비→같은 poll/명시 close→FD/namespace 복원/자격 제거→원래 exit0을 확인했다. 첫 실제 헤더 거절/원래 입력 종료는 정상 close로 가산하지 않았다. underlay/미조회 flag 한계도 명시했다.

자기 UID Pod1/정책1 정리·빈 S1 2개/native root/underlay 보존·825/46/28prefix/제품6/중앙 업무 상태 보존·image718/rollout0·raw508/audit `b3841384`/result `95657b91`·이전 원문/SQL62/lock/원본11/동결45 보존·DB35 I/O0다. 준비 checkpoint는 최신 전체 설치/whole factory/live 관측 source/S1·사용자 GPU/물리/정산/P2/P3 수용이 아니다.

**다음:** 기존 Unknown의 원래 S1·독립 allocation/end/fence 적격 복구 근거 대조와 현재 권한/scope를 구분한 whole native 사용자 Create·anchor·Start/exit·재시작·live 관측 source/S1 → 전체 FD/VMA/위임·지원 inventory/지연 완료·같은 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수다. 완료된 준비/Memory 반복·Unknown/만료/404·새 source/project 우회·선택 확대0·**첫 배포판 미완료**다.

## v0.790 이력 — 자격 stage 선언과 실제 커널 저장소 검사 연결

[계약·실제/TEST·다음](original-memory-credential-stage.md)·[봉인 증거](../evidence/original-memory-credential-stage-2026-10-20.json). 기존 stage의 medium만 바꾸는 순수 계획과 공식 launch의 Memory/admitted spec 검사, 실제 pipe 첫 바이트 전 현재 Pod/RuntimeClass·SSAR·현재 readback을 연결했다. 원격 main은 모든 자격 파일 전에 root:root/0700·실제 tmpfs를 검사하고 원래 FD를 보유해 단회 쓰기 전후 pin/fstatfs를 확인한다. 경로 교체가 디스크 쓰기로 이어지지 않으며 부분 쓰기·Unknown·기존 중앙 회계는 우회하지 않는다.

같은 WS1/승인 native13/mount에서 Memory Pod1·deny-all 정책1만 사용했다. 실제 커널 tmpfs 쓰기/읽기·중복 거절·정리/FD복원과 디스크 main의 쓰기 전 거절, 공식 transport→send→원격 frame의 **단회 TEST 파일5개/0600**을 확인했다. manager 입력을 의도적으로 생략한 **예상 exit1은 native Ready가 아니다**. 실제 자격/CA 전송·새 source/key/S1/runtime/GPU/제품 DB/Secret/예약/Unknown/Credit/slot/정산 쓰기0다. 자기 UID Pod1/정책1 정리·빈 underlay1/설치/원문 보존·825/46/기존28prefix/sibling/제품6 Pod UID/image/Ready/restart 전후 동일·**image718/rollout0·최신 전체 설치/whole factory/live source/S1·GPU/비영 정산 미완료**다.

최종 source1913 **8파일270수집/실행/통과·신규35·경고2·실패/오류/skip0**·정적5exit0·**이번 전체 수집/실행0**이다. 준비 lint/타입 오류는 보정/별도 보존·과거 통과 가산0·raw259/audit `4a028e86`/result `d9f66ae8`·이전338/657/22·SQL62/lock/원본11/동결45 보존·자기 자격 사용 live0·DB35 I/O0다. **과거 디스크 stage의 잔존 원문 제거/회전과 tmpfs swap/hibernation 부재는 검증하지 않았다.** 검토/커밋/main clean은 같은 root 기록을 따른다.

**다음 P1-O3/R2-A:** 완료된 Memory 검사/공급/ALL/독립 bootstrap 반복이 아니라 현재 권한/scope/source와 기존 Unknown의 적격 복구 근거를 구분한 **whole native factory/primary/Create·anchor·Start/exit·재시작·live 관측 source/S1**, 독립 allocation/end/fence·전체 FD/VMA/위임·지원 inventory/지연 완료 → 같은 사용자 LWS **비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수**다. Unknown·만료/404·새 source/project 우회·선택 확대0·**첫 배포판 미완료**다.

## v0.789 이력 — 초기 기동과 기록된 creator 복구 후 빈 parent 정리 분리

[계약·실제/TEST·실패·다음](bootstrap-orphan-parent-recovery.md)·[봉인 증거](../evidence/bootstrap-orphan-parent-recovery-2026-10-20.json). WS1의 공식 layout29·원래 PID1 stream/native13·자기 parent/creator/containerd Known/Ready를 실제 확인했다. non-TTY 입력 상실 후 기존 S1의 정확한 creator StopUnit JobRemoved(done)로 복구했고, 완결 creator 결과+독립 효과 직전 empty 검사로 **빈 자기 bootstrap parent만** 정리하도록 보완했다. 기존 Exited0·CAS/멱등·불변 이력은 유지한다. GPU/root/member 이력·불완전 job·populated는 거절하며 daemon Exited0·물리/fence·정산을 만들지 않는다.

실제 creator815350/parent815476 done·stage 자격 먼저 제거·자기 Pod1/정책1 UID 정리·빈 underlay1/설치/S1 보존이다. 수정 모듈은 새 복구 프로세스 메모리에만 적재했다. payload825/regular46·기존28prefix/sibling·제품6 Pod UID/image/Ready/restart 전후 동일·**image718/rollout0·최신 전체 설치/whole factory/live 관측 source/S1·사용자 GPU/비영 정산은 미완료**다. 현재 API의 ExecutionUnknown6·만료 Ready scope5는 강제 변경하지 않았다.

최종 source1912 **관련8파일466수집/실행/통과·경고2·실패/오류/skip0**, 정적5exit0·**이번 전체 수집/실행0**이다. 타입 선언 전466통과/사적 실패는 가산0·raw338/audit `abad60c2`/result `d6836268`·이전657/22·SQL62/lock/원본11/동결45 보존·자기 자격 사용 live 프로세스0·DB35 및 제품DB/Secret/source/key/예약/Credit/slot/정산 쓰기0다. 검토/커밋/main clean은 같은 root 기록을 따른다.

**자격 stage 주의:** 실제 emptyDir medium은 미지정(디스크)이며 Memory가 아니다. 파일 제거·Pod 정리와 저장매체 잔존 원문 제거·회전은 다르다. 다음 자격 전달 전에 Memory 선언/현재 admitted spec 강제 검사를 우선 보완한다.

**다음 P1-O3/R2-A:** 공급/ALL/독립 host bootstrap 반복이 아니라 기존 Unknown의 적격 복구 근거·현재 권한과 구분한 원래 **whole factory/primary/Create·anchor·Start/exit·재시작·live 관측 source/S1**, 독립 allocation/end/fence·전체 FD/VMA/위임·지원 inventory/지연 완료 → 같은 사용자 LWS **비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수**다. Unknown·만료/404·새 source/project 우회·선택 확대0·**첫 배포판 미완료**다.

## v0.788 이력 — CPU 설치와 GPU bootstrap의 장치 접근 조건 분리

[원인·계약·실제 범위](original-bootstrap-gpu-device-view.md)·[봉인 근거](../evidence/original-bootstrap-gpu-device-view-2026-10-20.json). WS1 CPU installer의 GPU open4 EPERM/init999를 확인했다. 같은 최신 설치의 helper 및 **지정 UUID/현재 nvidia RuntimeClass holder는 ALL3 성공/current21/session 종료/FD복원**이었다. host mount만으로 GPU 접근을 추정하지 않고 기존 capability/mount를 보존하는 공개 계획·현재 class UID/handler/SSAR 전후 검사로 연결했다. all/index/다중 UUID·추가 cap·GPU resource request 거절, 기존 native/S1/current·중앙 회계와 CPU-only 호출 유지다. 새 authority/회계기·재설치 단계 추가0이다.

package source99dde11의825파일/wheel7/native3/의존31을 WS1 새 불변 prefix `0054fe1c80da3149c4d299e9885e0a34`에 설치·CLI27/825·46·모듈12/정리 뒤 해시 검증했다. 기존28prefix 보존·실제 제품 image718/Ready4/rollout0이다. operator 변경만 있으므로 package 재빌드는 반복하지 않았다. 현재 FIRST metadata는 읽고 닫았고 원래 native 수명·full factory/live source/S1·GPU 실행·물리/정산으로 올리지 않는다.

최종 검토에서 미허용 NVIDIA_* 제어를 거부했다. 최종 계획은 실제 요청/archived spec과 같지만 새 live 기동/current는 아니다. 보강 전 actual657/205통과·초기61통과/TEST 기대1실패·사적 실패/NP UID receipt 누락 한계는 별도 보존/최신 가산0이다. **최종 관련211수집/실행/통과·신규55·경고2·정적5/build10exit0·source1912**다. 이번 전수 수집/실행0·이전24344 수집은 이력이다. 자기 Pod2/정책2 정리·빈 underlay2/새 설치/원문 보존·actual657/audit `76adfe96`/result `f03c5e0b`·최종22/audit `7b6fa46d`/result `d29ed27a`·옛272/SQL62/lock/원본11/동결45 유지·DB35/제품DB·source/key/예약/정산 변경0이다.

**다음 P1-O3/R2-A 개발·시험:** 마친 공급/ALL 대신 원래 native13 공식 bootstrap/manager/primary/Create·anchor·Start/exit·재시작·live source/S1, 독립 allocation/end/fence·전체 FD/VMA/위임·지원 inventory/지연 완료다. 이어 같은 사용자GPU/LWS **비영 중앙 정산·지원 다중노드 → 동일 설치P2 공식 여정 → 고정P3/RC·안정 source 최종 전수**다. Spark580 부분 fallback·Unknown 소급·새 source/project 우회·선택 확대0·첫 배포판 미완료다.

## v0.787 이력 — 같은 관측 경로로 fork worker 연결, 권한·설치 단계 추가0

[계약·실제 영향·잔여](original-user-task-lineage.md)·[봉인 증거](../evidence/original-user-task-lineage-2026-10-20.json). init TGID만 고르던 실제 사용자 관측 누락을 기존 wake hook·불변 initiator 세대·원래 pidfd/origin cut으로 보완했다. 기존 source/S1·Raw COMMIT·전달/복구·중앙 회계를 재사용하고 새 source/key/table/journal/회계기·권한/hook·재설치 단계를 추가하지 않는다. 새 명시 profile만 사용하며 기존 형식과 CPU/bytecode/과거 LOCAL 서명은 유지한다.

같은 승인 Spark의 실제 비특권 init1→GPU fork 자식7 native14/file birth1/import1, 원래 wake31/origin14/native0/clock0/task25 cut·동일 pidfd·자기 자원 정리·기존 controls/prefix 보존을 확인했다. 38body·31hook/54map/value574336byte/FD150·Raw92624byte/24조각29batch다. 실제 구성요소와 LOCAL 서명 재생을 공식 full factory/live 제품 source/S1·LWS·물리/fence·비영 정산 수용으로 올리지 않는다. 이동 syscall 독립 관측0·권위 flags=false다.

관련2294개 첫 실행2293통과/기대값1실패→모두 종료 뒤 독립 기대 한 줄만 교정→해당6개 통과다. **고유2294 최종 통과 증거·실제2300실행/2299통과/초기1실패/미해결0**, 생산14파일 불변이며 단일 시험 source snapshot 전부 통과라고 주장하지 않는다. 정적6exit0·wheel3build/3import·과거1240 동일·전체24344수집만/최신 전수0다. 원문272/audit `7a489d32`/result `14b85fb7`·옛777/SQL62/lock/원본11/동결45 보존·자기 잔여/DB35 I/O0·Unknown/Credit/slot 쓰기0다.

**다음 개발·시험 P1-O3/R2-A:** 공식 Create/anchor/Start/exit·재시작/live source/S1와 전체 FD/VMA/위임·지원 inventory·독립 allocation/end/fence·지연 완료, 이어 같은 사용자GPU/LWS의 기존 중앙 **비영 정산·지원 다중노드 → 동일 설치P2 공식 여정 → 고정P3/RC·안정 source 최종 전수**다. 기존 필수 ALL 검사는 우회하지 않고 같은 실패/OS/승인을 반복하지 않는다. 선택 확대·Unknown 소급·새 source/project 우회0·첫 배포판 미완료다.

## v0.786 이력 — 실제 OCI 기동 결함 교정, 새 경로·재설치 없이 기존 계약 유지

[계약·비용·실패/복구](original-task-object-incarnations.md)·[봉인 결과](../evidence/original-task-object-incarnations-2026-10-20.json). 정상적인 task 주소 재사용을 잘못 거절하던 pointer-only key를 원래 object/start pair로 교정했다. 새 source/인증 key/회계기·임의 subclass/provider·새 관측 hook을 추가하지 않는다. 기존 정확한 pidfd/cut·현재 권한·CAS·불변 이력·부분/중복/포화 Gap·기존 한도를 유지하며 private key 저장량만2048byte 증가한다.

동일 승인 Spark에서 실제 runc Create 이전 arm→target cgroup에 배치된 원래 init pidfd 보유→native0/clock0/task23 cut→Start→동일 pidfd 생존 중 Raw 읽기를 확인했다. UID/GID65532·capability5종0·NoNewPrivs1·원래 wake29/사용자task1/native14/file birth1/import1·Root2 단회 Free·33program load·31link/miss0·부모/사용자FD복원·정리 오류0이다. 자기16KiB NO_MAP export/dup/import이며 CUDA kernel 실행은 아니다. runc5명령과 전후 검사22명령exit0·기존22prefix/Pod/helper controller/sibling 보존·자기 cgroup/fixture/tmpfs 제거를 확인했다. 기존31hook/54map/value572288byte/관측FD150는 같고 private task key만2048byte 증가한다(kernel overhead 제외).

populated helper leaf의 controller 변화와 Create pipe 상속 timeout은 자기 init/3bits에 한정해 복구했고 이후 자기 빈 sibling branch/regular stderr를 사용한다. 원래 empty 추론과 최종 byte 직접 검사를 구분한다. 같은 권한·OS/driver 재승인/재설치 반복이나 새 source/project 우회 없이 같은 기존 경로를 고쳤다. 실제 OCI 구성요소·LOCAL cut/재생은 공식 full factory/live source/S1·LWS·물리/정산 수용이 아니다.

고정 source1903 **관련71파일2204수집/실행/통과·신규26·실패/오류/skip0·경고29**·276×4+275×4다. 정적6exit0·offline wheel338/80/343source의3build/3import exit0·기존 CPU 원문/record ID·기본40/window4/buffer6/file8/옛wake1 byte·과거 LOCAL 서명1240 재생/파일 동일이다. **전체798파일24254는 수집만·최신 전수 실행0**이다.

사적 root `/tmp/gp786-oci-window.xjeqx49P`의 원문777·audit `217c248c`/result `4c1ebf9c`를 봉인했다. 옛 Raw265/SQL62/uv.lock/원본11/동결45 불변·자기 시험/PG/OCI 잔여0·DB35 I/O0·Unknown180/source196/oldGap/Credit/slot 보존이다. 검토/커밋/main clean은 같은 root의 review/postcommit 기록을 따른다.

**다음 개발·시험 P1-O3/R2-A:** 이번 실제 OCI 구성요소를 원래 공식 GPUProcess/GPUDriverProcess Create·anchor·Start/exit·재시작·live 제품 source/S1로 수용한다. 전체 FD/VMA·dup/fork/shared table·SCM queue/위임·지원 inventory/다른 constructor/MIG·독립 allocation/end/fence·지연 완료도 잔여다. 이어 같은 사용자GPU/LWS의 기존 중앙 **비영 정산·지원 다중노드 → 동일 설치P2 공식 여정 → 고정P3/RC·안정 source 최종 전수**다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·새 source/project 우회·선택 확대0·**첫 배포판 미완료**다.

## v0.785 이력 — 같은 source/S1의 원래 보유 사용자창, 재채택·중복 경로 없음

[계약·비용·한계](original-user-task-window.md)·[봉인 결과](../evidence/original-user-task-window-2026-10-20.json). 기존 Create 완료·GPUProcess/GPUDriverProcess·task/file/typed·source/S1을 선택 native cut으로 연결했다. 새 record kind/source/key/table/journal/회계기나 별도 상시 observer를 만들지 않는다. 새 Start/Raw 해석의 현재성은 같은 원래 보유 pidfd로 확인하되 Known/Owned 정리·옛 CPU/비선택 경로·과거 원문 재전송에는 새 사용자 채택 조건을 추가하지 않는다. kernel ns와 proc ticks 근사 결합이나 관측 worker=사용자 추정도 하지 않는다.

고정 source1902 관련70파일 **2178수집/실행/통과·신규44·실패/오류/skip0·경고29**·정적6/offline3build3import exit0·옛 서명1240 불변이다. 전체797파일24228은 수집만·전수 실행0이다. 같은 승인 Spark에서 기존31hook/54map/150관측FD와 별도 IPC4FD/pidfd1로 GPU 전 cut부터 Raw까지 원래 자기 자식을 보유해 이후14호출·같은 task/file/import/typed 관계·정리를 확인했다. 읽기22+actual22명령exit0·36body·miss0·current573/32·FD복원/정리 오류0·지속 host/권한/설치/제품DB 변경0이다. 첫 옛 의존 import 실패는 생산/host 변경 없이 사적 메모리 의존성만 보정했고 원문을 보존했다.

사적 root `/tmp/gp785-user-task.objaPpQX`의 원문265/audit `adf6b7dc`/result `732ce06e`·SQL62/lock/원본11/동결45/옛 Raw249 불변·자기 fixture 잔여0·DB35 I/O0·Unknown/Credit/slot 보존이다. **다음 P1-O3/R2-A 개발·시험:** 같은 공식 OCI 생성/anchor 이동/Start·exit/재시작·원래 live source/S1 실제 수용 및 지원 inventory/독립 allocation/end/fence·전체 FD/VMA/위임·지연 완료를 닫는다. 이후 같은 사용자GPU/LWS의 **비영 중앙 정산·지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 전수**다. helper/LOCAL 증거를 물리 권위로 승격하거나 같은 승인/ALL3/OS를 반복하지 않는다. **첫 배포판 미완료**다.

## v0.784 이력 — 원래 task/file/typed의 단일 창·기존 한도/수명 유지

[계약·비용·한계](original-task-file-custody.md)·[검증 결과](../evidence/original-task-file-custody-2026-10-20.json). 원래 task 객체/start ns의 최초 기동을 같은 파일 생성·실제 get/import·typed/native 세대와 하나의 원래 native seal에 결속했다. 파일 생성자와 import 호출자는 별도로 보존하고 다르면 표시하며, 관측 worker/PID/FD/inode로 사용자 소유나 전달 종료를 추정하지 않는다. 기존 actor/S1 Raw COMMIT/current·archive/headACK·중앙 usage/release·원장·Credit을 재사용하고 새 source/key/table/journal/회계기0이다. 새 상시 수집기나 별도 회계를 추가하지 않고 기존 worker-only 프로파일은 유지한다.

같은 승인 Spark의 읽기22+actual22명령exit0·최신33body로 **자식 task 기동1→같은 task의 file birth1/get/import slot12→typed5→동일 file/buffer callback 반환**을 확인했다. native14/참조5·첫 FD 등록201/4 보존·31link/miss0·33program load·부모current561/자식32·자기Root2 단회 Free/정확한 자식 회수/부모·자식FD복원/정리 오류0이다. 임시31hook·54map/value572288byte(커널 overhead 제외)·관측FD150(기존 file141+9)이며 새 capability/상주 observer·지속 host/노드/RBAC/OS/driver/서비스/설치/제품DB 변경0·22prefix 보존이다.

고정 source1896 **관련63파일2057수집/실행/통과·신규44 포함·실패/오류/skip0·경고29**·258+257×7이다. 정적6exit0·wheel337/79/343source의3build/2import exit0·CPU wire/기본40/window4/buffer6/file8/wake1프로그램 byte 동일·실제 Raw20frame90576byte의 LOCAL TEST 재생2회 동일을 확인했다. 전송은 실제23조각/28batch로 기존24조각 상한을 유지했다. **전체793파일24184는 수집만·최신 전수 실행0**이다.

초기 수집1오류·TEST import17실패/53통과→CPU70통과·integration41통과/조각 기대1실패·타입9오류·정렬1오류·sandbox offline cache의 build 이전 거절을 보존했다. 첫 actual은 perf FD 기대149/실제150 차이로 arm/GPU 이전 중단·정상 정리 후 private 기대만 보정했다. 첫 로컬 재생의 합성/실제 cgroup 불일치는 원문/decoder를 바꾸지 않고 wrapper만 보정했다. 준비 통과의 최종 가산·실행 중 source 변경·시험 중단/재시작0이다.

실제 helper 자식은 원래 OCI 사용자/LWS가 아니며 LOCAL TEST 재생은 원래 live 제품 source/S1 인증이 아니다. 같은 task·file·typed callback 관계도 전체 FD/VMA·SCM 수명 종료, 물리/fence 또는 비영 정산/다중노드·동일 설치P2/P3 수용은 아니다. 권위 flags는 고정 false다. 사적 root `/tmp/gp784-task-file.qW9Rqt4T`의 원문249·audit18556093/resulteba796d9·옛 Raw347/SQL62/lock/원본11/동결45 불변·자기 시험/PG/helper 잔여0·DB35 I/O0이다. Unknown180/source196/oldGap/Credit/slot 보존·검토/커밋/main clean은 같은 root의 review/postcommit 기록을 따른다.

**다음 개발·시험 P1-O3/R2-A:** 이 단일 task/file/typed 창을 원래 GPUProcess/GPUDriverProcess의 보유 신원·namespace/cgroup·현재 권한·source/S1에 결속하고 실제 OCI 사용자 생성/이동/재시작의 관측 범위를 검증한다. dup/fork/shared table·SCM queue/위임·VMA의 누락/경쟁/재시작·지원 inventory/독립 allocation/end/fence·지연 완료·원래 live source 실제 수용도 잔여다. 이어 같은 사용자GPU/LWS의 기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수**다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·새 source/project 우회·선택 기능 확장0·**첫 배포판 미완료**다.

## v0.783 이력 — 같은 수집 경로의 원래 task 생성·native 연결

[계약·범위·비용](original-kernel-task-generations.md)·[봉인 결과](../evidence/original-kernel-task-generations-2026-10-20.json). 원래 kernel task 초기 기동을 공개 BTF의 실제 task 객체/start_boottime ns와 함께 수집하고 native 진입·반환의 같은 생성 ordinal에 결속했다. 숫자 PID/늦은 snapshot으로 관측 이전 task를 채택하지 않으며 pointer 재사용·부분 발행·누락·포화는 Gap이다. 명시 opt-in profile이며 기존 기본 경로는 그대로다. 기존 actor/S1 Raw COMMIT/current·archive/headACK와 중앙 usage/release·원장·Credit을 재사용한다. **file/typed·원래 OCI 사용자/live source와의 최종 통합 및 physical/정산 권위는 아직 아니다.** 새 source/key/table/journal/회계기나 외부 승인 단계는 추가하지 않는다.

같은 승인 Spark의 읽기22+actual22명령exit0·최신30body·**자기 자식의 초기 task 기동1 → 같은 task/start ns → 원래 native14호출**을 확인했다. 첫 opaque FD 등록201/4도 보존·import slot12/참조5·3link/miss0·5program load·current44+32·관측FD20(별도pipe2/native2)·자기Root2 단회 Free·정확한 자식 회수/부모·자식FD복원·정리 오류0이다. native profile에 임시wake hook1개를 더한 총3hook·9map/value67464byte(kernel overhead 제외)이며 새 capability/상주 observer·지속 host/노드/RBAC/OS/driver/서비스/설치/제품DB 변경0·22prefix 보존이다.

고정 source1889 **관련59파일2013수집/실행/통과·신규60 포함·실패/오류/skip0·경고27**이다.252×5+251×3의 terminal/JUnit/동일 ID/전후SHA·정적6exit0·offline wheel334/79/343source의3build/2import exit0·CPU wire/기본40/buffer6/native window4프로그램 byte 동일을 확인했다. 실제 Raw4frame/54512byte·14조각/19batch의 LOCAL TEST 재생2회는 동일했고 원래 live source 인증과 구분한다. **전체789파일24140은 수집만·최신 전수 실행0**이다.

초기 관련2013의2001통과/12실패는 TEST map 보조 필드와 기존 GSP map의 이름/행 모양 충돌이었다. 모든 handle 종료 뒤 두 TEST 파일만 수정하고 동일2013 전부를 다시 통과시켰다. 생산30body/wheel byte는 동일하며 준비/확인75·옛 통과는 가산0이다. 앞선 실제 wrapper의 child scope 오기와13/14 기대 실패도 정리/원문과 함께 보존한다. 실행 중 source 변경·시험 중단/재시작0이다.

사적 root `/tmp/gp783-task-birth.KAEkv3RJ`의 원문347·audit8bf72d09/result84fb932c·옛 Raw189/SQL62/lock/원본11/동결45 불변·자기 시험/PG/helper 잔여0·DB35 I/O0이다. Unknown180/source196/oldGap/Credit/slot 보존·검토/커밋/main clean은 같은 root의 review/postcommit 기록을 따른다.

**다음 개발·시험 P1-O3/R2-A:** 새 task 생성 map/native slot을 기존 file/typed 원래 세대와 같은 수집 창에 통합하고 원래 GPUProcess/GPUDriverProcess 보유 신원·권한/current·source/S1에 결속한다. dup/fork/shared table·SCM queue/위임·VMA의 누락/경쟁/재시작·완전 지원 inventory/독립 allocation/end/fence·pool/firmware 지연 완료·원래 live source 실제 수용이 잔여다. 이어 같은 사용자GPU/LWS의 기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수**다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·새 source/project 우회·선택 기능 확장0·**첫 배포판 미완료**다.

## v0.782 이력 — 같은 native/source 경로의 파일 세대 결속·실제 검증

[계약·실제/로컬 한계·다음](original-file-description-custody.md)·[봉인 증거](../evidence/original-file-description-custody-2026-10-20.json). 원래 공개 DMA-BUF file 객체를 buffer/native/typed import 세대에 직접 결속했다. 숫자 FD/inode join 없이 공개 BTF file pointer만 검증하고 file release와 NVIDIA buffer release를 구분한다. 동일 pointer 재사용은 이전 같은 세대의 두 callback 반환 뒤에만 허용하며 부분 발행·교체·누락·seal 경쟁은 Gap이다. 기존 actor/S1 Raw COMMIT/current·archive/headACK·중앙 usage/release·원장·Credit을 재사용한다.

같은 승인 Spark의 읽기22+actual22명령exit0·최신27body·**file/buffer birth1→실제 get→원래 native import slot11→SGT/DMA→같은 file/buffer callback 반환**을 확인했다. native13/참조5/typed5·30link/miss0·32program load·current567·관측FD141·자기Root2 단회 Free/부모FD복원·오류0이다. 이전28hook보다2hook/4map/15,428valuebyte/10FD 증가한 임시30hook·48map/value558,396byte(커널 overhead 제외)이며 새 capability/상주 observer·지속 host/노드/RBAC/OS/driver/설치/제품DB 변경0·22prefix 보존이다.

고정 source1881 **관련54파일1953수집/실행/통과·신규54·실패/오류/skip0·경고27**,245+244×7·정적6exit0·wheel331/79/343source/5exit0·CPU wire/기본40/buffer6 byte 동일·실제 Raw81228byte/21조각/26batch의 LOCAL TEST 재생2회 동일이다. 초기56/26/보정27은 가산0·TEST 오류5와 타입/캐시 거절을 보존했다. 원문189/auditcbf43b9c/resultffcbe80e·옛 Raw131/SQL62/lock/원본11/동결45·자기 fixture 잔여0이다. **전체784파일24080은 수집만·최신 전수 실행0**이다.

같은 파일 callback은 전체 사용자 process birth/FD/VMA·SCM 위임/독립 backing·physical/fence·원래 live 제품 source/S1이나 사용자GPU/LWS 비영 정산/다중노드·동일 설치P2/P3 수용이 아니다. 고정 authority flags false·DB35/Unknown180/source196/oldGap/Credit/slot 보존·검토/커밋/main clean은 같은 root 기록을 따른다.

**다음 개발·시험 P1-O3/R2-A:** 이 원래 파일 세대를 원래 사용자 process/native/관측 source/S1에 결속하고 dup/fork/shared table·SCM queue/위임·VMA의 누락/경쟁/재시작을 닫는다. 지원 FD-export 제한·다른 constructor/MIG·완전 inventory/독립 allocation/end/fence·지연 완료·live source 실제 수용 뒤 같은 사용자GPU/LWS의 기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수**다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·새 source/project 우회·선택 기능0·**첫 배포판 미완료**다.

## v0.781 이력 — 새 observer 대신 기존 host FD/VMA 경로의 일관성 보강

[계약·비용·실제 한계·다음](task-file-view-consistency.md)·[봉인 증거](../evidence/task-file-view-consistency-2026-10-20.json). admission/End/observer의 기존 proc 읽기를 재사용해 열거 후 FD 손실과 같은 VMA 주소의 backing 변경을 거절한다. 새 hook/권한/source/key/journal/회계기·timeout/자동 해제는 없다. 기존 한도·FD-export 제한을 유지하고 두 transient metadata sweep의 비용을 명시한다. 권한/CAS/원래 root·member·pidfd 및 중앙 회계는 그대로다.

고정 source1874 **관련18파일736수집/실행/통과·신규38·실패/오류/skip0·경고18**·8×92·정적6/wheel328/79/343/5exit0·CPU wire/40프로그램 동일·옛 Raw120/원문131·auditd326d4b0/result94e9e3c0다. 실제 로컬 OS6사례는 dup/fork/thread FD table·SCM queue·동일 slot 재사용/close이며 actual GPU/source/physical/정산 수용은 아니다. 예비214/7 가산0·전체24026수집만/최신 전수0·DB35/클러스터/제품DB·host 변경0·Unknown/Credit/slot 보존이다.

빈 task FD view에도 SCM queue 참조가 생존하므로 메타데이터 일치를 전체 수명/반환으로 승격하지 않는다. **다음 P1-O3/R2-A:** 원래 process/open-file-description birth·dup/fork/shared table/queue/위임 사건과 native/typed/source 결속, 완전 inventory/다른 constructor/MIG·독립 end/fence·지연 완료·live source 수용이다. 이어 **실제 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수**로 닫는다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·선택 기능0·**첫 배포판 미완료**다.

## v0.780 이력 — 같은 source·내구 전달/복구 재사용, 실제 FD/VMA·물리 경계 보존

[계약·범위·다음](native-process-provenance-delivery.md)·[봉인 증거](../evidence/native-process-provenance-delivery-2026-10-20.json). 사전 서명 source 정책·원래 사용자/관측 참조를 기존 observation outbox/API/archive/headACK·유실 재전송·keyless 복구로 전달했다. 새 source/key/표/journal/회계기·hook/host 권한은 없으며 기존 중앙 회계/현재 권한/불변 이력을 재사용한다. 새 결속이 없는 독립 옛 진단에는 전체 S1 조건을 추가하지 않는다.

고정 source1873 **관련20파일496수집/실행/통과·신규35·실패/오류/skip0·경고17**·8×62·정적6/wheel328/79/343/4exit0·CPU wire/40기본프로그램 동일·옛 Raw164/원문120/준비137·auditaf629047/resulta91a789a를 대조했다. 최초407call통과/89실패/teardown1오류는 helper 계약과 runner 종료 순서 보정 뒤 같은496을 전부 재실행했고 이전 통과는 합산0이다. 전체23988수집만/최신 전수0·실제 클러스터/제품DB/DB35·host 변경0·Unknown/oldGap/Credit/slot 보존이다.

로컬 TLS/API/새 `/tmp` PG/archive·서명/복구의 수용이며 actual pilot/live source·전체 native history·physical/fence·GPU 비영 정산/다중노드는 미완료다. **다음 P1-O3/R2-A:** 실제 사용자 thread/FD/VMA·dup/fork/shared table/SCM_RIGHTS·위임과 원래 native/typed 세대의 직접 결속, 완전 inventory/다른 constructor/MIG·독립 end/fence·지연 완료·원래 source 실제 수용이다. 이어 **실제 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수**로 닫는다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·선택 기능0·**첫 배포판 미완료**다.

## v0.779 이력 — 원래 사용자/관측 창을 같은 journal로 연결

[계약·범위·다음](original-user-observation-binding.md)·[봉인 증거](../evidence/original-user-observation-binding-2026-10-19.json). P1-O3/R2-A의 원래 GPU Create 신원과 기존 관측 창의 start/ready를 prospective 참조로 결속했다. 새 Start에서 같은 사용자/actor/coverage/module/핀을 재검사하고 Unknown·불변 이력·단회 생성·Known/Owned 정리와 독립 진단을 보존한다. 새 source/key/journal/회계기·hook/map·실제 권한/노드 변경은 없으며 기존 중앙 usage/release/원장/Credit을 재사용한다.

고정 source1871 **관련42파일1471수집/실행/통과·신규10 포함·실패/오류/skip0·경고18**·184×7/183·정적6/wheel328/78/3exit0·CPU wire/record ID 및40기본프로그램 동일·옛 LOCAL1240서명 재생/파일 동일·이전 원문142 보존을 대조했다. 준비 보정/실패와 예비2/8/2는 가산0이다. 원문164/auditf0689e92/resultda736f19·SQL001..062/lock/원본11/동결45 보존·자기 fixture 잔여0이며 **전체778파일23953은 수집만/최신 전수0**다. 실제 GPU/source/S1·신규 kind archive/headACK·physical/비영 정산/다중노드 수용0·DB35/Unknown/Credit/slot 보존이며 검토/커밋/clean은 같은 root 기록을 따른다.

관측 domain 참조를 모든 누적 이벤트의 사용자 소유나 전체 process birth/FD-VMA 증명으로 바꾸지 않는다. **다음 P1-O3/R2-A:** 참조의 기존 source/S1·archive/headACK/재전송/keyless 전달과 사용자 thread/FD/VMA·dup/fork/shared table/위임의 실제 수명, 다른 constructor/MIG·완전 지원·독립 allocation/end/fence·지연 완료다. 이어 실제 사용자GPU/LWS의 기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수**를 닫는다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·새 source/project 우회·선택 기능0·**첫 배포판 미완료**다.

## v0.778 이력 — 기존 CPU 구현을 GPU 원래 사용자 process에 재사용

[계약·로컬 범위·다음](original-gpu-process-custody.md)·[봉인 증거](../evidence/original-gpu-process-custody-2026-10-19.json). P1-O3/R2-A에서 관측 worker와 실제 사용자 init을 구분했다. 같은 원래 Create 완료 안의 pidfd/cgroup·승인 nonroot UID·GID/namespace를 기존 signed dispatch journal에 기록하고 새 Start 전에 다시 검사한다. CPU 원문/record ID·기본40프로그램 byte·설치/current/중앙 AND·Known/Unknown·Owned 정리·중앙 usage/release/원장/Credit을 재사용한다. 새 회계기·source·표·journal·상주 observer나 실제 권한/노드 변경은 없다.

source1869 관련27파일 **1000고유사례 통과·신규34 포함**이다. 996통과/4Go cache setup오류 뒤 같은 source4재통과다. 중간2setup오류/진단 로그 internal-error1까지 보존하며 총1008선택·사례 기록1006·JUnit1007·경고21·**단일1000 all-green 아님**을 명시한다. 이전 source의945/51CPU분기실패/4cache setup오류·대표2·예비 수는 합산0이다. 정적6·wheel328/77/3exit0·원문142/준비90·옛 Raw165·SQL001..062/lock/원본11/동결45 보존을 대조했다. **전체777파일23943은 수집만/최신 전수0**다. 새 실제 GPU/pilot·whole 설치/live source/S1·physical/fence·비영 정산/다중노드 수용0·DB35/Unknown180/source196/oldGap/Credit/slot 보존이며 검토/커밋/clean은 같은 root 기록을 따른다.

**다음 P1-O3/R2-A:** 원래 사용자 프로세스를 관측 provenance/source/S1/current와 FD/VMA·dup/fork/shared table/위임 수명에 직접 연결한다. 다른 constructor/MIG·exact580 완전 지원·독립 allocation/end/fence·지연 완료 뒤 실제 사용자GPU/LWS·기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수**를 닫는다. 관측 worker나 Create 완료를 전체 process birth로 승격하지 않으며 같은 승인/ALL3/OS 반복·Unknown 소급·새 source/project 우회·선택 UI/부가 기능0·**첫 배포판 미완료**다.

## v0.777 이력 — 원래 DMA-BUF birth/lookup과 기존 process pidfd·S1 재사용

[계약·실제/로컬 구분·다음](original-buffer-custody.md)·[봉인 증거](../evidence/original-buffer-custody-2026-10-19.json). exact580의 공개 DMA-BUF 생성 반환→실제 import lookup→원래 typed/native 세대를 결속하고 기존 process incarnation/pidfd로 관측 worker를 pin한다. 같은 native seal counter·원래 actor/S1 Raw COMMIT 후 decode/current·archive/headACK/재전송/재시작·중앙 회계를 재사용한다. 종류별1024/native256 상한을 줄이지 않은4byte typed safe map·Raw77000byte/20조각/25batch·기존40프로그램 byte 동일이다. 새 source/key/table/회계기0·physical/ALL 경계 보존이다.

같은 승인 Spark 읽기22+actual22명령exit0·current516·**buffer birth1→lookup1→같은 import/native slot11→SGT/DMA·같은 buffer release callback 반환**을 확인했다. native13/참조5/typed5세대·28link/miss0·30program load·FD131(own pidfd1 포함)·자기Root2단회Free/FD원복이다. 이전22hook 대비6hook/29FD 증가·23body 사적 메모리 실행·지속 host/RBAC/OS/driver/서비스/설치/제품DB 변경0·22prefix 불변이다. **관측 worker pin은 사용자 process birth/위임 custody가 아니며 whole 설치·원래 live 제품 source/S1·완전 GPU/physical/fence·GPU 비영 정산/다중노드 수용도 아니다.**

최종 source1867 **관련49파일1853수집/실행/통과·신규64 포함·실패/오류/skip0·warning17(3/3/4/7)**·464/463/463/463 terminal/JUnit/node ID/전후SHA·정적6/회귀4exit0·auditb6ff454b/result079b0a57/raw165다. 준비 실패/오류·stack key 보정·가짜 group LOCAL 재생 거절을 보존하며 준비 통과 수는 가산0이다. 실제원문 LOCAL TEST 재생2회·wheel328/76source/import3exit0·실제23body 생산 byte도 최종과 같다. **전체776파일23909는 수집만·최신 전수0**이다. SQL001..062/lock/원본11/동결45/옛 Raw137·서명·DB35/Unknown180/source196/oldGap/Credit/slot 보존·자기 pytest/fixture PG 잔여0이다. 검토/커밋/main clean은 같은 root 기록을 따른다.

**다음 개발·시험 P1-O3/R2-A:** 실제 FD/VMA 참조 수명을 dup/close·fork/shared table·SCM_RIGHTS/위임·재시작까지 닫고 사용자 실행의 원래 process birth·source/S1/current에 직접 결속한다. 관측 worker나 callback을 사용자 출처로 승격하지 않는다. 다른 constructor/MIG·독립 allocation/end/fence·pool/firmware 지연 완료 뒤 실제 사용자GPU/LWS·기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수**다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·선택 기능0·**첫 배포판 미완료**다.

## v0.776 이력 — 기존5종 typed/native 생산 연결과 실제 교정

[생산 계약·실제/로컬 구분·다음](original-native-resource-chains.md)·[봉인 증거](../evidence/original-native-resource-chains-2026-10-19.json). exact580 기존5종 typed 세대를 원래 native 실행에 결속했다. page/import는 동일 active slot/arg-copy/worker를, SGT/DMA는 진입의 원래 부모 세대 stamp를 반환에서도 재검사한다. 같은 seal counter·원래 actor/S1 Raw COMMIT 후 decode/current·내구 전달/재시작·중앙 회계를 재사용한다. 종류별1024상한을 유지한 safe1025×8·Raw90904byte/23조각/28batch·기본20프로그램 byte 동일이며 새 source/key/table/회계기0·physical/ALL 경계 보존이다.

동일 승인 Spark 읽기19+actual22명령exit0·current362·**native13/참조5·system-page1→DMA1, import1→SGT1→DMA2**·다섯 원래 자원 해제 반환·22link/miss0·tracingFD102·자기Root2단회Free/FD원복이다. contiguous-page 실제0은 CPU 양성과 구분한다. 기존5종 observer의 임시 통합이며 이전6hook/FD30 대비16hook/72FD 증가·19body private-memory 실행이다. 지속 host/RBAC/OS/driver/서비스/설치/제품DB 변경0·22prefix 불변이다. **whole 설치·원래 live product source/S1·외부 backing/process birth·physical/fence·GPU 비영 정산/다중노드 수용은 아니다.**

최종 고정 source1859 **관련43파일1659수집/실행/통과·신규72 포함·실패/오류/skip0·warning17(3/3/3/8)**·415/415/415/414 terminal/JUnit/node ID/전후SHA·정적6/회귀4exit0·audit345c5a0d/resultcaf49edb/raw137다. 준비45/46/9 가산0·offline wheel324/76source/import3exit0·실제원문 LOCAL TEST 재생2회·실제19body byte도 최종과 같다. **전체772파일23845는 수집만·최신 전수0**이다. SQL001..062/lock/원본11/동결45/옛 Raw193·서명·DB35/Unknown180/source196/oldGap/Credit/slot 보존·자기 pytest/fixture PG 잔여0이다. 검토/커밋/main clean은 같은 root 기록을 따른다.

**다음 개발·시험 P1-O3/R2-A:** 외부 FD 객체 birth·process birth·dup/import/위임 custody와 원래 typed/native 세대·source/S1/current 결속이다. PID/FD 재사용·close/dup/전달 경쟁·누락/실패/포화·재시작, 다른 constructor/MIG·독립 allocation/end/fence/FD-VMA·pool/firmware 지연 완료도 잔여다. 이후 실제 사용자GPU/LWS·기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수**다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·선택 기능 확장0·**첫 배포판 미완료**다.

## v0.775 이력 — 기존 import 생산 세대·원래 native 호출·S1 결속과 실제 교정

[계약·실제/로컬 구분·다음](original-native-import-generations.md)·[봉인 근거](../evidence/original-native-import-generations-2026-10-19.json). exact580 기존 typed import tracker를 재사용해 원래 native slot/arg-copy/worker를 진입부터 결속/반환 재검사한다. 같은 seal callback counter·원래 S1 COMMIT 후 decode/current·기존 내구 전달/재시작/중앙 journal·회계를 유지하며 새 추상 provider나 회계기로 대체하지 않았다. 선택6hook/FD30·전체 safe map 복사·기존 상한 안21조각/26batch·기본 import bytecode/physical/ALL 경계를 보존한다.

동일 승인 Spark에서 자기16KiB NO_MAP/DMA-BUF export/dup/import를 native13/참조5/import1/원래 slot11·같은 import 해제 반환·6link/miss0·Root2단회Free/FD원복으로 교정했다. 읽기19+actual22명령exit0·current87·지속 설정/RBAC/서비스/설치/DB 변경0이다. 이는 whole 설치·원래 제품 live source/S1·외부 backing/process birth·physical/fence·GPU 비영 정산/다중노드 수용이 아니다. 로컬 실제원문 재생2회·wheel321/76source/import3exit0·실제18body도 최종 생산 byte와 대조한다.

최종 source1852 **관련1587수집/실행/통과·신규61 포함·실패/오류/skip0·warning15**·정적6/회귀4exit0·auditf6dda592/result69c221cf/raw193다. 첫1365통과/222fixture 초기화누락 실패는 모두 종료/보존 후 TEST3줄 보정, 별도520·준비시험 가산0이다. 전체23773은 수집만이며 SQL001..062/lock/원본11/동결45/옛 Raw76/DB35/Unknown/oldGap/Credit/slot·자기 fixture 종료를 대조했다.

다음 필수 **P1-O3/R2-A**는 원래 import와 기존 prospective SGT/DMA 생성 세대의 직접 결합 및 외부 FD 객체/process birth·복제/import/위임 custody·원래 source/current다. 누락/실패/MIG/경쟁/재시작·독립 allocation/end/fence/FD-VMA·pool/firmware 완료 후 실제 사용자GPU/LWS·중앙 비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수로 끝낸다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·선택 기능0·**첫 배포판 미완료**다.

## v0.774 이력 — 기존 경로의 import 미해결 누락 보정·새 진단/회계기 없이 복제 연결

[구현·증거 수준·다음](native-backing-obligations.md)·[봉인 근거](../evidence/native-backing-obligations-2026-10-19.json). exact580 일반 allocation constructor에서도 메모리 backing 미해결을 표시하고 같은 original Raw의 origin/alias 참조 구간을 연결했다. exporter Free가 수신 참조를 없애지 않으며 descriptor 부재·모든 관측 native 참조 종료도 외부 backing/물리 완료가 아니다. 원래 S1/current·전달/재시작·중앙 journal/회계를 재사용한다. 새 hook/map/mode/source/key/회계기0·producer/physical/ALL guard와 옛 Raw/서명 불변이다.

고정 source1845 **관련715수집/실행/통과·신규34 포함·실패/오류/skip0·warning15**·정적6/회귀4exit0·audit4738b558/resulta237d460/raw76·초기34 가산0·offline cache 거절 보존·wheel318/76source/import3exit0다. 전체23712는 수집만이다. 이전 실제 원문 native13/descriptor1/참조2를 로컬 TEST 두 interpreter에서 재생했으며 새 클러스터 명령/설치/원래 live source/S1·backing/physical/정산 수용은0이다. SQL001..062/lock/원본11/동결45/옛 Raw152/DB35/Unknown/oldGap/Credit/slot과 자체 fixture 종료를 대조했다.

다음 필수 **P1-O3/R2-A**는 기존 import/SGT/DMA의 실제 생성 세대와 원래 native active slot·process/FD birth의 prospective 결속이다. 사후 숫자 join이나 새 추상 provider로 대체하지 않는다. 다른 constructor/위임·실패/경쟁/재시작·독립 allocation/end/fence/FD-VMA·대상 pool/firmware를 닫은 뒤 실제 사용자GPU/LWS·중앙 비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수로 종료한다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·선택 기능0·**첫 배포판 미완료**다.

## v0.773 이력 — 원래 descriptor 수집과 기존 내구/복구 경로의 실제 교정

[구현·검증 범위·다음](exact580-allocation-descriptors.md)·[봉인 근거](../evidence/exact580-allocation-descriptors-2026-10-19.json). 필수 자원 inventory 구성 요소로 NVOS02 descriptor를 같은 native call/참조 세대·원래 S1 COMMIT 후 경로에 결속했다. 기존 두 지점·추가16KiB map·포인터/FD 존재 bit·limit만 사용하며 주소/FD lookup·사용자 메모리·새 회계기/source는 없다. 공용 queue birth를 새 필수 조건으로 만들지 않고 기존 선택 선언/기본 bytecode/옛 Raw·서명/한도·physical/ALL 경계를 유지한다.

같은 승인 Spark에서 자기16KiB NO_MAP/복제1개를 13native호출/descriptor1·current47·2link/miss0·12tracingFD/2nativeFD·자기Root2 단회정리/FD원복으로 검증했다. 최초 준비 NameError는 GPU/hook 전에 중단·보존/보정했다. whole 설치·원래 제품 source/S1·backing 신원/physical·정산 수용으로 올리지 않는다. 최종 source1844 **관련681수집/실행/통과·신규59 포함·실패/오류/skip0·warning14**·네 disjoint 묶음/전후SHA·정적6/회귀4exit0·audit/raw152다. 초기75/7/39 및 TEST2실패/fixture1오류는 가산하지 않으며 전체23678는 수집만이다. wheel318/76source·실제원문 로컬 TEST 재생2회·보존 SQL/lock/원본11/동결45/DB35/Unknown/oldGap/Credit도 대조했다.

다음 필수 **P1-O3/R2-A**는 외부 backing 객체/FD 세대·process birth·dup/import/위임 소유권, 다른 allocation descriptor/경로 포괄성과 실패/경쟁/재시작 및 원래 source/S1/current·독립 end/fence/FD-VMA·대상 firmware/pool/deferred 완료다. 이어 실제 사용자GPU/LWS·중앙 비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수로 끝낸다. 이미 허용된 같은 범위의 승인을 반복하지 않고 ALL3/OS/완료 설치도 반복하지 않는다. 진단 승격·Unknown 소급·새source 우회·선택 기능0·**첫 배포판 미완료**다.

## v0.772 이력 — 진단 mode 확장 대신 소유 관계 inventory 구성 요소 구현

[구현·잔여·다음 시험](exact580-native-reference-inventory.md)·[봉인 근거](../evidence/exact580-native-reference-inventory-2026-10-19.json). exact580의 Root/객체 세대와 복제 계보를 기존 Raw에서 읽는 구성 요소를 생산 S1 COMMIT 후 경로에 연결했다. exporter Free 뒤 수신 참조 유지·재사용·slot/boundary clock 역전·INOUT·미확인 backing/위임/경쟁/재시작을 시험했다. 새 hook/GET API/observation mode/source/키/회계기는 없고 기존 physical/ALL 경계는 byte 그대로다. 파생 inventory는 현재 backend 적격성이 없으며 부분 목록/Free0/조용한 큐로 반환을 허가하지 않는다.

최종 source1836 **관련447수집/실행/통과·신규45 포함·실패/오류/skip0·warning12**·네 disjoint 묶음/전후SHA·정적6/회귀4exit0·audit298853ca/resulta10b9cf4/raw142다. 초기 snapshot440과 단위23/24/private41은 가산0이다. 전체23619는 수집만이며 최종 wheel315/76source와 이전 실제 원문의 두 새 interpreter 재생은 신규 실제 클러스터/설치/physical/정산 수용이 아니다. 기존 SQL001..062/lock/원본11/동결45/옛 서명/22prefix·DB35/Unknown/oldGap/Credit/slot을 보존한다.

다음 필수 **P1-O3/R2-A**는 원래 allocation descriptor·외부 backing/dup/import 신원과 prospective source/S1/current를 결속하는 producer, 완전 지원 범위·누락/실패/포화/MIG/PID birth·경쟁/재시작 및 독립 end/fence/FD-VMA·대상 firmware 완료다. 적격성 전 실행 거절을 유지하고 같은 승인·ALL3·OS·완료 설치를 반복하지 않는다. 이후 실제 사용자GPU/LWS·중앙 비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전체 회귀라는 첫 배포판 종료 범위를 유지한다. 선택 기능·Unknown 소급·새source 우회0·**첫 배포판 미완료**다.

## v0.771 이력 — 불필요한 공용 queue-birth 선행 조건 분리

[배포 필수 경로](first-release-critical-path.md)·[봉인 근거](../evidence/first-release-critical-path-2026-10-19.json). 사용자 실행마다 공용 GPU engine queue가 새로 생성된다고 전제하지 않는다. 현재 Spark의 persistence/GUI 등 GPU FD 보유와 공개580의 engine→RPC→queue 소유 경로를 대조했다. birth 양성을 위해 서비스 중지/reset을 먼저 요구하지 않는다. 실제 현재 library는 동일 R580 SHA이며 GUI 중지/재승인/같은 ALL3 반복으로 미지원 입력을 지원시킬 수 없다. 역할 이름의 자동 신뢰·FD 부재를 반환으로 보는 해석도 하지 않는다.

기존 공식 선언은 GSP/RM history를 선택 항목으로 두며 physical driver·독립 source/end/fence는 그대로 필수다. 생산 경계를 완화하지 않고 새 회귀5건으로 이 구분을 고정했다. 관련252수집/실행/통과·전체23574수집만·source1833/기존1832불변·생산 수정0·실제 읽기44명령exit0·권한/host/DB/Unknown 변경0이다. 초기 TEST 항목명 오기2실패/3통과는 보존/가산0이다.

**바로 다음 P1-O3/R2-A는 exact580 명시적 적격 inventory/소유권 계약과 구체 생산 경로**다. 원래 실행 신원·효과 이전 S1/current, 공유/복제/import/위임/지연/GSP·실패/상한 및 독립 allocation/end/fence/host FD-VMA가 충족되기 전에는 실행/physical backend를 활성화하지 않는다. 후보의 구체적인 공백과 무관한 진단 profile 확대는 필수 작업을 대신하지 않는다. 이후 실제 사용자GPU/LWS·중앙 비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수라는 원래 전체 범위는 유지한다. ALL 삭제/partial fallback·진단 승격·oldGap/Unknown 소급·새source/project 우회·선택 기능0·첫 배포판 미완료다.

## v0.770 이력 — 같은 hook·권한으로 관측 storage birth와 실행/S1 결속

[구현·실제/로컬 구분·다음](gsp-observed-storage-incarnations.md)·[봉인 근거](../evidence/gsp-observed-storage-incarnations-2026-10-19.json). 같은7hook/기존 권한에서 private MQI key·관측 초기화/정리 entry와 copy/receipt를 CAS/불변 원문으로 연결했다. 기존 S1·현재 lease/CAS·Raw COMMIT 후 decode·archive/headACK·유실/keyless 복구·중앙 회계를 재사용한다. 새 observer 권한/설치/OS 승인을 반복하지 않았고 기존 mode/bytecode/서명·한도·보존 자료를 유지한다.

고정 source1832 관련52파일 **1011수집/실행/통과·신규112 포함**, 실패/오류/skip0·warning17·전체23569는 수집만이다. 초기40/비고정trial50/중간67 가산0·trial 중 receipt bracket 보완 명시·offline wheel314/75source 및 원문90464byte의23조각/28batch·두 새 interpreter 재생을 대조했다. 같은 승인 Spark 단일15/36/18·두 thread8/24/12·7link/miss0·FD39/복원을 확인했지만 실제 storage birth0·incarnation54/36미해결이며 qualified 해석은 None이다. 로컬 양성 storage birth를 실제 큐 생성·물리/정산 권위로 승격하지 않는다.

다음은 실제 큐 생성 이전의 원래 source/S1 연속성·성공 protocol 초기화·간접 allocator/reset/비동기/공유/위임/지연·exact580 완전 지원과 독립 allocation/end/fence/FD-VMA다. 이어 같은 사용자 GPU/LWS의 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 소스 전수**로 끝낸다. 같은 승인/OS/ALL3 반복·partial 합집합/진단 승격·Unknown/oldGap 소급·새source/project 우회·선택 기능 확장0·첫 배포판 미완료다.

## v0.769 이력 — 같은 승인에서 전역 전이의 원문 보존·Gap 연결

[구현·실제 증거·다음](gsp-queue-transition-window.md)·[봉인 근거](../evidence/gsp-queue-transition-window-2026-10-19.json). OS entry2hook·집계 ARRAY32byte로 선택한 큐 전이가 다른 cgroup에서 일어나도 Raw를 보존하고 Gap으로 닫는다. 다른 worker의 PID·데이터 포인터·payload는 수집하지 않으며 기존5hook/6frame/서명/한도·원래 S1·전달·중앙 회계를 보존한다. 실제7hook/FD35·단일18/두 thread12건/overlap5·정리 오류0·같은 안정 소스 관련899수집/실행/통과를 한 증분으로 검증했다. 신규76은 그899에 포함하며 전체23457은 수집만이다. 신규 raw80224byte·20조각/25batch·offline wheel 검증도 재사용 경로다.

조용한 구간을 출생 세대나 완전 reset 부재로 승격하지 않는다. 다음 필수는 birth-bearing incarnation·재초기화·파괴/receipt와 원래 source/current/S1·내구 전달·exact580 완전 지원·독립 allocation/end/fence/FD-VMA, 이어 같은 사용자GPU/LWS·중앙 비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 소스 전수다. 같은 승인/OS/ALL3 반복·partial 합집합·진단 승격·Unknown/oldGap 소급·새source/project 우회·선택 기능 확장 없이 첫 배포판 종료 조건을 유지한다.

## v0.768 이력 — 같은 승인 범위에서 인식 receipt의 직접 큐 결속

[현재 구현·검증·잔여](gsp-direct-receipt-queue.md)·[봉인 근거](../evidence/gsp-direct-receipt-queue-2026-10-19.json). 같은5hook·기존 권한에서 고정 프레임/공개 필드16byte와 private ARRAY1개로 인식의 큐를 직접 결속했다. 새로운 observer/설치/권한 승인을 반복하거나 기존 mode를 조용히 바꾸지 않았다. 실제18/12건·원래 S1·기존 전달/복구·실패/경쟁 시험을 같은 증분으로 검증했다. 관련823건 최초821통과/TEST2실패·TEST만 한 줄 보정 후2재통과이며 단일 최종 스냅샷823 all-green으로 과장하지 않는다. 실제 다중 큐·queue lifetime·fullGPU·물리/정산 수용으로 승격하지 않는다.

다음 필수는 실제 queue 생성/파괴/reset·재사용·비동기/공유/위임/지연·원래 source/S1/current와 exact580 완전 지원·독립 allocation/end/fence/FD-VMA, 이어 같은 사용자GPU/LWS·기존 중앙 비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 소스 전수다. 선택 기능·새 회계기·새source 우회·ALL 삭제/partial 합집합 없이 첫 배포판의 종료 범위를 유지한다.

## v0.767 이력 — 같은 hook·권한에서 실제 MQI 결속, 큐별 오결속 방지

[MQI 결속 계약](gsp-queue-custody.md)·[실제/로컬 봉인 검증](../evidence/gsp-queue-custody-2026-10-19.json). 실제 copy slot의 MQI 인자를 고정 x20/x21에서 사적인 ordinal로 결속하고 기존 RPC pending/sequence·remote client 수명을 큐 domain별로 해석한다. MQI 포인터 역참조/주소 출력·새 payload 읽기는0이며 기본 mode bytecode는6개 고정 baseline hash와 같다. 새 closed queue profile을 같은 원래 actor/S1·Raw COMMIT/현재 lease·기존20조각/25batch 전달·유실/철회/keyless 복구에 연결했다. 기존 mode/서명/한도·mandatory ALL/전체 적격성·중앙 회계는 유지한다.

같은 승인 Spark에서 실제 단일 **native15/copy36·MQI 결속36/인식18**, 두 worker **native8/copy24·결속24/인식12·overlap5쌍**을 수용했다. 각각 관측 MQI 그룹1·미해결/정리 오류0·관측FD27/native3/4·자기Root3/2단회Free/FD복원·5link/miss0·preflight18+actual각22명령exit0다. 새 hook0(총5), map7→10/value96624byte·raw79136byte다. **두 worker는 한 노드 두 thread, 여러 실제 큐/다중노드·원래 제품 source/S1·fullGPU/physical/정산 수용은 아님**을 구분한다.

최종 고정 source1804의 **관련34파일752수집/실행/통과·신규72 포함·실패/오류/skip0·warning10(3+7)**, 겹치지 않는376/376 terminal/JUnit/nodeid·전후SHA·정적8/관련4명령exit0·auditd01f32/result99049f/raw220을 대조했다. **전체738파일23310수집만·최신 전수 실행0**이다. 초기 collection/TEST 음수 비교 실패·절대 경로 oracle 보정에 따른 명시 중단exit130/부분 통과·중간202는 보존/가산0·생산 보호 완화0이다. 초기 자기 `/tmp` PG2개만 정상 종료·data 보존·DB35 변경0이다.

실제15component는 최종 production byte와 같고, 원문의 로컬 TEST 재생은20조각/25batch 뒤 byte 동일·fresh interpreter2회다. agent307/evidence75source offline wheel byte/import3exit0·기존1787/SQL001..062/uv.lock/동결45/원본11/옛 서명 보존이다. 새 host권한/RBAC/OS/driver/whole설치/제품DB/Unknown/Credit/slot·production source/key/journal/table/회계기 변경0이다. 큐 그룹을 queue 생성 세대·주소 재사용 배제·전체 수명으로 승격하지 않는다.

다음 **P1-O3/R2**: 실제 queue 생성/파괴/reset·주소 재사용·직접 인식 귀속/동일 호출 다중 MQI fanout·비동기/공유/위임/지연을 원래 source/S1/current에 결속하고 exact580 명시적 완전 지원·독립 allocation/end/fence/FD-VMA를 닫는다. 이어 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/지원 다중노드 → 동일 설치P2 공식 여정 → 고정P3/RC·최종 안정 소스 전수다. source/queue/전체GPU/physical/정산 권위는 false·첫 배포판 미완료이며 같은 승인/완료OS/ALL3 반복·partial/진단 승격·Unknown/oldGap 소급·새source 우회·선택 기능0이다.

## v0.766 이력 — 새 회계/복구기를 만들지 않고 같은 S1·내구 경로 연결

[원래 응답 인식 S1](original-recognition-s1.md)·[봉인 검증](../evidence/original-recognition-s1-2026-10-19.json). 새 명시 profile `runtime-original-rm-gsp-recognized-copies/v1`을 기존 원래 actor/S1에 연결했다. 원래 Begin의 source/revision/attempt/cgroup에서 scope를 유도하고 Ready→arm→Read intent→단회 seal/sample→Raw COMMIT→현재 lease/scope 재검사 뒤 응답 인식·기존 수명 해석을 수행한다. 기존8KiB fragment20개/총25batch·outbox/API/archive/headACK·유실/철회·원래 key 없는 복구를 재사용한다. 기본 opt-in/old mode bytes·서명·크기·ALL/전체 적격성 gate·중앙 회계를 유지한다.

고정 source1795의 **관련24파일512수집/실행/통과·신규79 포함·실패/오류/skip0·warning9(3+6)**다. 겹치지 않는256/256 실제 terminal/JUnit/nodeid·전후SHA·정적7/관련4명령exit0·audit04cb54/result5afb86/raw66을 대조했다. **전체732파일23238수집만·최신 전수 실행0**이다. 중간79통과/초기 runner 파일명 assertion은 보존·최종 가산0·생산 보호 완화0이다.

원래 S1/SQLite/actor/API/새 `/tmp` PostgreSQL/archive/복구는 실제 로컬이며 kernel/driver/권한 입력은 TEST다. 보존 actual78096byte·18건 인식은 **로컬 TEST 서명/라벨 재생**에서20조각/25batch byte 동일·fresh interpreter2회이며 새 live source/S1·GPU/physical/정산 수용이 아니다. agent305/evidence75source offline wheel byte/import3exit0·기존1785source/SQL001..062/uv.lock/동결45/원본11/옛 서명 보존·cluster/host/권한/OS/driver/설치/DB35/Unknown/Credit/slot 변경0·새 source/key/journal/table/회계기0이다.

다음 **P1-O3/R2**: 같은 승인 pilot의 prospective 원래 source/S1/current·새 fixed mode 실제 내구 전달 수용, exact580 명시적 완전 지원·queue 수명/비동기/공유/위임/지연·독립 allocation/end/fence/FD-VMA다. 이어 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/지원 다중노드 → 동일 설치P2 공식 여정 → 고정P3/RC·최종 안정 소스 전수로 종료한다.9개 source/queue/firmware/params/linearization/generation/전체GPU/physical/정산 권위는 false·첫 배포판 미완료다. 같은 승인/완료OS/ALL3 반복·partial fallback/진단 승격·Unknown/oldGap 소급·새source 우회·선택 기능0이다.

## v0.765 이력 — 같은 승인 안 실제 응답 인식까지, 기존 원문 경로 재사용이 다음

[기대 응답 인식 계약](gsp-expected-response-recognition.md)·[실제 봉인 증거](../evidence/gsp-expected-response-recognition-2026-10-19.json). 같은 승인 Spark의 적격 `os_get_system_time`에 고정 witness1개를 더해 RX copy 뒤 드라이버의 현재 기대 function/sequence 인식을 원래 active native invocation에 결속했다. 내부 notrace 함수 attach/보호 우회·private queue/history struct·가변 params/user memory 읽기는 없다. 원래 clock/3frame은 보존하고 recognition frame만 추가한다. 앞선 history/async 완료나 semantic RPC success를 추정하지 않는다.

실제 단일 native15/copy36의 **응답 인식18/18**, 두 worker native8/copy24의 **12/12·실제 overlap5쌍**, 미해결/정리 오류0·FD복원·자기Root3/2단회Free·관측FD24/native3/4다. preflight/적격확인66+actual22+22명령exit0이며 두 worker는 **한 노드의 두 thread, 다중노드 아님**이다. 기존4→5hook/7map/value94568byte·raw78096byte의 같은 승인 독립 메모리 실행이다. 새 host권한/RBAC/OS/driver/whole설치/제품DB/DB35/Unknown/Credit/slot 변경0·새 source/key/journal/table/회계기0·기존1783/SQL001..062/uv.lock/동결45/원본11/옛 서명 보존이다.

고정 source1790의 **관련10파일335수집/실행/통과·새사례50 포함·실패/오류/skip0·warning2**, **전체727파일23159수집만·최신 전수 실행0**이다. 실제 terminal/JUnit/nodeid/전후SHA·정적8/관련2명령exit0·auditf27deb/result eae065/raw192·offline agent305source byte/import2exit0·fresh interpreter2회 동일 로컬 재해석을 대조했다. 초기 TEST byte-substring 우연 충돌1실패/중간50통과는 보존·최종 가산0·생산 보호 완화0이다.

다음 **P1-O3/R2**: 이 fixed mode를 prospective 원래 actor/source/S1/current·Raw-before-decode·기존 chunk/outbox/API/archive/headACK·owner loss/유실/철회/서명자 없는 재시작에 연결한다. 새 mode의 **원래 S1 연결은 아직 잔여이고 기존 S1 unknown-mode 거절을 유지**한다. exact580 명시적 완전 지원·queue/비동기/공유/위임/지연·독립 allocation/end/fence/FD-VMA를 닫은 뒤 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 소스 전수다.9개 source/queue/firmware/params/linearization/generation/전체GPU/physical/정산 권위는 false·첫 배포판 미완료다. 같은 승인/완료OS/ALL3 반복·진단 승격/partial fallback·Unknown/oldGap 소급·새source 우회·선택기능0이다.

## v0.764 이력 — 같은 원문에서 서로 다른 수명 분리·불필요한 TEST 실패 보정

[native/remote 수명 계약](gsp-native-remote-lifetimes.md)·[실제 로컬 검증](../evidence/gsp-native-remote-lifetimes-2026-10-19.json). 기존 native lineage·원래 invocation·같은 S1/Raw COMMIT/현재 lease를 재사용했다. 숫자 재사용/lazy remote 재생성은 별도 token 도메인으로 구분하고 누락/부분·공유 overlap/queue wrap은 미해결로 남긴다. metadata closed는 전체 GPU/physical·정산 권위가 아니다. source/key/journal/table/회계기나 새 cluster/host/권한/OS/driver 변경은0이다.

새사례49 포함 관련279수집/실행/통과·실패/오류/skip0·전체23109수집만이다. 초기 공개 오류 정규화 기대2실패는 기존 보호 계약에 맞췄고, 기존 TEST가 Python 객체 주소의 우연한 숫자를 handle 노출로 판정한1실패를 변경 전 코드에서도 재현해 표현 방식 검사로 보정했다. 생산 조건 완화0·중간/명시 중단 통과 가산0·고정 소스140/139 두 구간/JUnit/hash/raw164 대조·offline agent303source byte/import 수용이다.

다음은 같은 승인 pilot의 실제 원래 source/S1·명시적 완전580지원/queue·독립 allocation/end/fence/FD-VMA, 이어 같은 사용자GPU/LWS·중앙 비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 소스 전수다. 같은 승인/완료 OS/ALL3 반복·진단 승격/partial fallback·Unknown/oldGap 소급·새source 우회·선택 기능 확장 없이 첫 배포판 종료 조건을 따른다. 첫 배포판은 아직 미완료다.

## v0.763 이력 — 새 회계/전달기를 만들지 않고 원래 actor/S1·중앙 경로 재사용

[원래 joint S1 연결](original-gsp-joint-s1.md)·[실제 로컬 검증](../evidence/original-gsp-joint-s1-2026-10-19.json). 기존 history 포트/actor·원래 source/attempt/cgroup·S1의 단회 Raw·기존 chunk/outbox/API/archive/headACK/복구를 재사용했다. 새 명시 profile만 선택하며 old mode/서명/한도/ALL·현재 권한/CAS는 유지한다. 새 source/key/thread/table/journal/회계기·현재 cluster/host/OS/권한 변경0이다.

관련802건(같은 소스·겹치지 않는85/717) 실제 수집/실행/통과·신규85 포함·전체23060수집만·raw81·offline agent/evidence wheel377source byte/import3exit0다. 초기 type/PG sandbox 오류·중간 통과는 보존하고 가산하지 않는다. 보존한 actual의 로컬 재생과 원래 source/S1 live 수용을 구분하며, native와 remote client의 서로 다른 lazy RPC 수명을 다음 모델에서 분리한다. 생성/Free RPC·ACK를 물리 반환으로 올리지 않는다.

다음은 그 독립 세대/object/queue·새 mode 실제 원래 S1·명시적 완전580지원/독립 end/fence다. 이어 같은 사용자GPU/LWS·중앙 비영 정산/다중노드→같은 설치P2→고정P3/RC·최종 고정소스 전수로 종료한다. 같은 승인/완료 OS/ALL3 반복·ALL 삭제/partial fallback·Unknown/oldGap 소급·새source 우회·선택 기능0이다.

## v0.762 이력 — 같은 승인에서 실제 GSP 결속까지 전진, 원래 수명 연결이 다음

[같은 커널 호출/GSP 결속](gsp-native-call-binding.md)·[검증 근거](../evidence/gsp-native-call-binding-2026-10-19.json). 같은 개발 Spark/helper/권한에서 기존 native2hook에 승인된 copy2hook을 결합했다. 임시 map value86344byte/FD19·고정 prefix만 읽고 자기 메타데이터를 정리했다. 실제 native15개에 GSP36개(TX18/RX18)를 원래 active slot으로 결속했고 102clock·FD복원·exit0를 확인했다. 같은 승인/완료 OS를 다시 묻거나 설치하지 않았다.

관련700수집/실행/통과·신규111·최신 전체22975수집만·raw135·wheel302source byte/import2exit0다. 초기 slot/scratch 충돌은 경쟁/상한 시험에서 찾아 actual 전에 보정했다. 이 제한 관측을 원래 source/S1·queue 수명·전체GPU/physical/비영 정산으로 승격하지 않는다. 다음은 원래 actor/S1의 새 명시 mode·기존 원문/전달/복구와 queue/전체지원/독립 end/fence이며, 같은 사용자GPU/LWS·중앙 비영 정산/다중노드→같은 설치P2→고정P3/RC·최종 고정소스 전수로 종료한다. ALL 삭제/partial fallback·Unknown/oldGap 소급·새source 우회·선택기능0이다.

## v0.761 이력 — 같은 실제 kernel call로 전후 결속, 시간/handle 추정은 제외

[커널 호출 구간](rm-kernel-call-windows.md)·[봉인 증거](../evidence/rm-kernel-call-windows-2026-10-19.json). 기존 완료 순번만으로 GSP/세대를 주장하지 않고 같은 public wrapper의 입력·출력/worker/arg_copy를 묶는 bounded 내부 collector를 추가했다. 별도 source·journal·회계기·권한·OS 변경 없이 단일 worker15쌍과 두 worker4쌍/실제 overlap2쌍·자체 정리/FD복원을 검증했다. 관련589통과·신규63·전체22864수집만·raw139·agent wheel299source byte/import2명령exit0이며 기존1767은 모두 그대로다.

이는 GSP/queue나 original source/S1·물리/정산 권위의 대체물이 아니다. 다음 P1-O3/R2에서 **같은 활성 kernel invocation에 GSP copy를 실제 stamp**하고, asynchronous/unmatched·queue/client/object 수명·유실/위임/지연과 새 explicit S1 mode의 원문/복구를 닫는다. 기존 ALL gate 삭제/부분fallback이나 handle/TID/time-only join으로 쉽게 보이는 성공을 만들지 않는다. 명시적 완전 지원 범위/독립 allocation/end/fence→같은 사용자GPU/LWS·기존 중앙 비영 정산/다중노드→동일 설치P2→고정P3/RC·최종 고정 소스 전수 순서를 유지한다. 같은 승인/완료 OS 반복·Unknown/oldGap 소급·선택기능0이다.

## v0.760 이력 — 같은 actor/S1·공통 정리 재사용, 적격성 gate는 유지

[원래 history actor 연결](original-rm-history-actor.md). 새 worker/source/회계기를 만들지 않고 기존 actor/mailbox·원래 호출자의 권한 rendezvous·원래 S1의 CAS/원문/정리·기존 relay를 사용한다. 기본 설정은 새 hook0, 명시적 opt-in만 Create 전에 arm하며 Read intent 뒤 seal/sample·Raw commit 뒤 decode한다. 미commit Ready의 link를 종료 기록으로 만들지 않는 공통 정리 보정은 실제 신뢰 경계를 줄이지 않고 불필요한 정리 실패를 해소한다.

최종 고정 소스 관련507건이 실제 수집/실행/통과했고 전체22801건은 수집만이다. [봉인 증거](../evidence/original-rm-history-actor-2026-10-19.json)는 정적7+관련2명령exit0·raw81·offline agent wheel297source byte/import2명령exit0와 초기/중간 결과 가산0을 구분한다. 로컬 구현/TEST sensor를 실제 source/전체GPU·physical/정산 권위로 승격하지 않는다. 다음 P1-O3/R2의 실제 original S1·GSP/queue causal 결속·완전 범위/독립 end/fence를 먼저 닫고, 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/다중노드→동일 설치P2→고정P3/RC·최종 안정 소스 전수로 종료한다. 동일 승인/완료 OS 반복·ALL 삭제/부분fallback·Unknown/oldGap 소급·선택기능0이다.

## v0.759 이력 — 기존 S1/전달/복구 재사용·큰 원문의 크기 경계 해소

[S1 원문과 분할 전달](rm-history-s1-chunks.md)·[봉인 증거](../evidence/rm-history-s1-chunks-2026-10-19.json). 같은 original S1에서 source/attempt/cgroup labels를 유도하고 큰 Raw를 온전히 먼저 commit한다. 기존32768byte envelope를 키우지 않고8KiB조각→전체 원래 서명 검증으로 같은 outbox/API/archive/headACK·원래 key 없는 recovery를 재사용했다. 새 table/journal/회계기·임의 source 회전·Unknown/oldGap 변경0이다. partial ACK는 transport이며 key/history/physical authority를 올리지 않는다.

관련531통과·신규37·전체22734수집만이다. 기존 두 mode의 byte/signature 비교·과거 actual raw의 로컬 재생과 새 actual source 수용은 구별한다. 기준1751/22448전수의8구간 actual terminal/전체통과·감사 뒤에만 대기 v758까지 main을 통합했다. 최신1762 전수 성공이 아니며 실제 새 actor/S1·GSP causal/전체580 적격성·독립 end/fence→같은 사용자GPU/LWS·비영중앙정산/다중노드→동일설치P2→고정P3/RC·최종 고정소스 전수가 남는다. 같은 ALL3/OS/재승인 반복·진단 승격/선택기능0·첫 배포판 미완료다.

## v0.758 이력 — 승인 범위 내 연속 이력 수용·기존 전달 경로의 크기 경계 명시

[연속 native 이력/재사용 세대](rm-native-dispatch-history.md)·[봉인 검증](../evidence/rm-native-dispatch-history-2026-10-19.json). 같은 dedicated 개발 Spark/helper/권한에서 영향 차이를1hook 유지·map64KiB 추가·관측FD5→7/nativeFD3으로 구체화해 반복 승인 없이 진행했다. 여러 자기 root/object의15개 kernel 결과·재사용 세대를 실제 검증했고 정리/FD복원을 확인했다. 기존 collector 소유권/현재성/단회 arm/정리를 재사용하고 새 회계기나 강제 해제는 만들지 않았다.

관련904통과·신규59·최신22697수집만·전체 원래22448 reader 유지다. 현재 source/S1가 이 batch를 수용한다고 표시하지 않는다. raw65616byte는 기존32768byte 서명 envelope를 넘으므로 다음 구현은 기존 journal/outbox/archive/headACK의 원문/원래 서명·순서 보존 chunk와 유실/중복/철회/재시작이다. 크기 제한 상향·진단 authority 승격·과거 Gap 소급이나 새source 우회는 없다. causal/전체 범위/독립 end/fence→동일 사용자GPU/LWS·비영정산/다중노드→동일설치P2→고정P3/RC·최종전수라는 첫 배포판 종료 범위를 유지하며 미완료다.

## v0.757 이력 — mutable 결과 재독 제외 유지·커널 결과 출처의 실제 수용

[커널 RM 완료 witness](rm-kernel-dispatch-witness.md)·[봉인 기록](../evidence/rm-kernel-dispatch-witness-2026-10-19.json). v737의 사용자 버퍼 경로 제외를 재대조하고, 실제 커널 결과가 아직 user-copy 전인 공개 wrapper+1492를 exact ELF/C ABI로 특정했다. 같은 승인 환경에서 비활성 offset2개 등록·FD복원을 먼저 확인한 뒤 hook1·kernel scalar24byte로 자기 native root의 성공을 실제 포착했다. notrace/core 보호·권한/OS를 바꾸거나 단일 root/Free0을 전체 authority로 올리지 않았다.

기존 emitter/owned FD·단회 arm/정리를 재사용하고 기본 offset0은 유지했다. 관련845통과·신규101·전체22638수집만·이전692/중간81 가산0이다. 실제 observer source/S1/원래 실행/전체 이력·generation/end/fence 수용은 남아 있으며 기존 중앙 회계·journal과 Unknown 경계는 같다. 다음 완전 bounded native 이력/원래 source/GSP/queue·기존 전달→사용자GPU/LWS·비영정산/다중노드→동일설치P2→고정P3/RC·최종안정소스전수로 닫는다. 같은580 ALL3·OS·단일 root/설치 반복/재승인·선택 기능0·첫 배포판 미완료다.

## v0.756 이력 — 승인 범위 안 실제 Free 수집·성공 generation의 다음 경로 확인

[실제 Free TX/RX](gsp-free-actual-capture.md)·[봉인 근거](../evidence/gsp-free-actual-capture-2026-10-19.json). 같은 dedicated 개발 클러스터 승인/observer envelope를 대조해 동일2hook·관측FD8·단회arm을 유지하고 map328→400/자기 Free96+96byte 차이를 구체화한 뒤 실행했다. 같은 범위의 승인·OS·설치를 반복하지 않았다. 자기 정상 native root의 실제 양방향 checksum/sequence/RX status0·FD복원을 확인했지만 caller generation/queue/source label을 인증하거나 정산 권위를 만들지는 않는다.

다음 원래 실행 성공 generation 연결은 공개/실제 eligible인 `nvidia_unlocked_ioctl` boundary에서 native return과 parameter status를 함께 관찰하는 경로로 구체화했다. 이번에는 목록만 읽고 추가 hook은 붙이지 않았다. 다른 allocation/transfer/공유/지연·coverage·원래 source/S1/기존 raw 전달과 독립 전체 end/fence를 닫기 전 legacy diagnostic 승격/ALL삭제·부분fallback은 없다. 생산/TEST 수정·새 pytest0·기존692통과/22537수집 가산0·원래 기준22448전수 유지·main freeze/별도 branch 검토/커밋이다. 사용자GPU/LWS·비영중앙정산/다중노드→동일설치P2→고정P3/RC·최종안정소스전수라는 종료 범위/Unknown·DB35·중앙 회계 경계를 유지하며 첫 배포판 미완료다.

## v0.755 이력 — 기존 Free/FD/raw 경로 재사용·정리 receipt의 불필요한 오염 보정

[Free owned-loader](gsp-free-owned-loader.md)·[봉인 기록](../evidence/gsp-free-owned-loader-2026-10-19.json). 기존 parser/emitter/400byte ABI/projection과 같은 Origin FD/link/current/단회 arm/정리를 재사용해 내부 port를 연결했다. source/S1·세대·전체 반환/정산을 caller label로 대체하지 않는다. 타 thread/fork의 거절된 close가 원래 receipt를 바꾸는 결함만 소유권 검사 순서로 보정·자기 실제 실패의 sticky false는 보존했다. 기존328byte arm의32입력 bytes는 같다.

관련14파일692통과·신규89, 새source1753의705파일22537은 수집만이다. 실제 새400byte map/216명령 arm의 verifier load만 수용·FD2/복원·hook/RUN/GPU/host 설치0이므로 완료 V6/OS/같은 payload를 반복하지 않았다. 기준1751/22448 원래8partition 전수는5141 닫힌통과/관측실패0의03:05:11UTC snapshot이며 새소스 전수로 가산0이다. reader의 main 고정 경계를 지켜 별도 구현 branch 검토/커밋·terminal 뒤만 통합한다.

다음P1-O3/R2는 원래 성공 allocation/세대/queue custody의 실제 Free쌍·source/S1/raw/headACK/archive·적격580 전체관측/독립 end/fence다. 이어 동일 사용자GPU/LWS·비영중앙정산/다중노드→동일설치P2→고정P3/RC·최종안정소스전수다. 새로운 회계/선택기능·ALL삭제/부분fallback·같은승인 재질문/완료 OS 반복·Unknown/DB35 변경0·첫 배포판 미완료다.

## v0.754 이력 — 달라진 payload만 설치·불가능한 같은 ALL 재시험 종료

[현재 ARM 설치/버전 입력 제한](current-arm-r580-mode-diagnosis.md)·[봉인 근거](../evidence/current-arm-r580-mode-diagnosis-2026-10-19.json). actor/root decoder가 달라진 현재source1751의 새770payload를 같은 승인 범위에 실제 설치·정리 뒤 SHA 확인·기존22prefix 보존했다. API/worker rollout·source/S1·physical 수용으로 과장하지 않는다. 동일 범위의 재승인이나 빈 stage의 새cleanup 작업은 추가하지 않았다.

실제 Spark와 **동일 NVML SHA의 서명 공개580**에서 mode>2가 GPU별 dispatch 전에 오류2가 되는 입력 분기를28정적 assertion/공식header ABI로 확인했다. 같은580 ALL3를 권한·OS·hook 반복으로 해결하려는 경로는 중단한다. 기존 diagnostic 승격/부분mode 합집합/ALL삭제 대신 명시적580 적격 범위와 독립 allocation/end/fence·원래 source/S1를 함께 검증한다. 첫 배포판 범위·중앙 회계·Unknown 경계는 낮추지 않는다.

Go 일반/race 각각 고유664통과, Python704파일22448은 동일 원래8partition 실제 실행 중이다. 02:41:33UTC1587 닫힌통과·실패/skip0은 snapshot이고 최종전수가 아니다. main reader의 fixedHEAD/clean/source/frozen guard 때문에 문서 전용 작업트리에 먼저 검증·커밋하고 terminal 전 통합하지 않는다. 다음 P1-O3/R2 원래 source/S1·적격 전체관측→동일 사용자GPU/LWS·비영중앙정산/다중노드→동일설치P2→고정P3/RC·전수최종감사이며 선택 기능0·첫 배포판 미완료다.

## v0.753 이력 — 승인된 실제 수집 실행·발견된 decoder 한 곳만 보정

[실제2hook 수집/보정](gsp-root-request-actual-capture.md)·[봉인 기록](../evidence/gsp-root-request-actual-capture-2026-10-19.json). 사용자의 승인으로 미확정 범위를 해소하고 실제 같은 Spark/helper에서 실행했다. 실제 원문은 포착됐지만 root class0을 가정하지 못한 decoder가 거절해, 공개580 ABI와 닫힌 root 형태만 한정 보정했다. 관측 bytecode/권한·기존 회계는 그대로고 실제 재시험에서224byte 일치/miss0/FD복원·자기CUDA 정리를 확인했다. 동일 범위의 승인 재요청·readonly/OS 반복을 하지 않는다.

현재 decoder 함수만 메모리에서 검증했으므로 최신 whole 배포/원래 source/S1·전체 GPU object/generation/end/fence/정산 완료라고 표시하지 않는다. 다음 실제 source/S1/기존 raw/headACK/archive·철회/유실/재시작과 적격 전체 inventory→사용자GPU/LWS/중앙 비영 정산/다중노드→동일 설치P2→고정P3/RC·최종 전수/같은 설치 수용으로 종료한다. ALL 삭제/부분 fallback·Unknown 소급·보호 우회·선택 기능은 없다.

## v0.752 이력 — 미수용 opt-in만 실제 확인·당시 capture 영향 구분

[공식 GSP/V6 readonly 실제 검증](gsp-v6-readonly-actual-preflight.md)·[봉인 원문](../evidence/gsp-v6-readonly-actual-preflight-2026-10-19.json). 앞선 driver-only actual과 구분해 미검증 opt-in만 단회 확인했다. GSP/V6 호환은 통과했지만 기존 ALL2 거절·Ready/source/물리 권위 false는 그대로다. 현재와 같은8모듈을 사용하고 actor1의 설치/current 차이와 생성0을 명시해 불필요한 whole rebuild·설치를 하지 않았다. 새 생산/TEST/pytest/전수0·기존274/22438가산0이다.

독립 IPC/actor 보정/이번 readonly는 완료했다. 다음 실제 OS-copy2global hook/328byte/최대8FD/단회 RUN/선택 prefix112byte 전후 수집은 기존4hook과 다른 영향으로, 세 연속 작업에서 미확정 승인 범위를 재대조했다. 새 admin config/OS·더 많은 합성으로 실제 수용을 대신하지 않고 필요한 추가 영향만 확인받는다. Unknown/oldGap·권한/CAS·기존 중앙 회계·ALL gate는 낮추지 않는다. 원래 source 실제capture/전체 독립 증거·사용자GPU/LWS/비영 정산/다중노드→동일 설치P2→고정P3/RC·안정 source 전수/달라진 payload/같은 설치 수용이라는 종료 범위를 유지하며 첫 배포판 미완료다.

## v0.751 이력 — 새 복구기 없이 원래 terminal 결과의 경쟁만 보정

[원래 actor/S1 인계](actor-terminal-cleanup-handoff.md)·[봉인 기록](../evidence/actor-terminal-cleanup-handoff-2026-10-19.json): 종료된 actor를 재기동하거나 관측을 재시도하는 대신, 같은 mutex/원래 thread의 실제 종료 뒤 확정된 links/close만 반환한다. 마지막 trace 응답과 finally 완료를 구분해 처리되지 않을 mailbox 요청을 남기지 않는다. failed cleanup을 true로 바꾸거나 기존 Gap/Unknown을 지우지 않으며 Planned 관측 종료를 GPU 반환으로 확대하지 않는다. FD-thread/live mailbox·원래 source/권한/CAS/회계 경로는 같다.

신규16 포함 관련274통과/전체22438수집만·생산1/TEST2보정·source1751/보존45/원본11/SQL001..062/uv.lock 유지·이번 actual cluster/hook/GPU/DB35/제품 정산 접근0이다. 원래 source 실제capture/적격 범위·독립 전체 end/fence·사용자GPU/LWS/비영 정산/다중노드→동일 설치P2→고정P3/RC·안정 source 전수/달라진 payload/같은 설치 수용이라는 종료 범위를 유지한다. 새 조건/회계기/선택 기능·완료 V6/OS 반복·ALL 삭제/fallback0·첫 배포판 미완료다.

## v0.750 이력 — 필수 공유 양성 확인·중복 합산/새 권위 없이 기존 경로 유지

[실제 IPC 검증](rm-cuda-ipc-sharing.md)·[봉인 기록](../evidence/rm-cuda-ipc-sharing-2026-10-19.json): 완료 V6/OS/같은 설치를 반복하지 않고 기존 미완료 범위인 프로세스 간 공유만 자기2context/2MiB로 확인했다. importer memSharedDuped와 exporter memSharedOwned를 실제 IPC byte 일치와 대조하되 둘을 더한 새 사용량/회계기·물리 권위를 만들지 않는다. importer Close 전에 exporter Free를 금지하고 자기 FD/context 정리와 제품 전체 end/fence를 분리한다.

기존 생산 codec이 경계를 지켜 생산변경0/TEST1보강·합성8/관련210통과·전체22422수집만이다. sandbox12setup오류는 소스/검사를 낮추지 않고 같은12ID의 정상환경 통과로 대체했다. 원래 source/S1 실제capture·exact580 명시적 포괄 범위/독립 전체 allocation/end/fence·사용자GPU/LWS/비영 정산/다중노드→동일 설치P2→고정P3/RC·안정 source 전수라는 종료 범위를 유지한다. 새 조건/선택 기능·Unknown/source 우회·ALL 삭제/fallback0·첫 배포판 미완료다.

## v0.749 이력 — 구형 설치 반복 대신 현재 bytes 설치·actor 경계 유지

[새 ARM 설치 수용](current-arm-offline-preflight-install.md)은 이전 설치물의 GSP 모듈 부재를 고정 source1751/770payload의 새 공식 설치로 해소했다. 패키지 bytes가 달라져 whole frontend ARM3를 새로 빌드했으며 이전 ELF/capsule을 relabel하지 않았다. source/TEST 변경·새 pytest0·이전252/22414가산0·[실제 증거](../evidence/current-arm-offline-preflight-install-2026-10-19.json)다. 실제 CLI27/14신규모듈/정리 뒤770SHA는 테스트 합성이나 GPU 정산 수용과 구분한다.

설치 Pod의 device EPERM1/init999와 기존 승인 metadata helper의 ALL status2/부모FD 복원을 분리했다. GPU 권한·노드 변경으로 덮지 않았다. Kubernetes의 false readOnly 생략은 같은 유효 bit로만 비교하고, 정리 후 staging 부재라는 불필요한 조건 대신 원래 공식 empty-directory/owner/비쓰기 기준을 확인해 빈 디렉터리를 보존했다. source/key/Unknown/물리 권위는 낮추지 않았다. 현재 source의 설치는 완료로 반복하지 않으며 다음 원래 source/독립 전체 증거·사용자GPU/LWS/비영 정산/다중노드→동일 설치P2→고정P3/RC·최종 안정 source 전수를 유지한다. 제품 rollout·새 hook/driver/OS/회계기·선택 기능0·첫 배포판 미완료다.

## v0.748 이력 — 원래 권한은 유지하고 metadata 정리만 프로세스로 분리

[NVML 수명 보정](nvml-preflight-process-lifetime.md)은 shutdown0을 모든 FD 정리로 간주하지 않고 전용 자기 metadata child exit와 부모 FD 복원을 요구한다. 원래 현재 권한/custody callback은 caller thread에 그대로 두며 ALL gate/오류/ABI·report AST는 같고 새 authority/회계기는 없다. 임의 FD 닫기·reset·fallback·과거 Unknown/source 우회는 하지 않는다. [봉인 증거](../evidence/nvml-preflight-process-lifetime-2026-10-19.json).

관련252통과/신규23·전체22414수집만·source1751/보존45/원본11/SQL001..062/uv.lock 유지다. 긴 TEST socket의119byte/107상한 문제는 제품 제한을 바꾸지 않고 같은 소스의 짧은 새 `/tmp`28통과로 해결했다. 실제 Spark 직접 port는 ALL status2 거절·부모FD 복원이며 구형 capsule GSP 모듈 부재 실패를 전체 기동 성공으로 꾸미지 않는다. 다음 새 고정 payload·원래 source/독립 전체 증거·사용자GPU/LWS/비영 정산/다중노드→동일 설치P2→고정P3/RC라는 종료 범위를 유지한다. 새 hook/host설치/OS/driver/권한/applicationGPU/DB 변경0·완료 V6 반복/선택 기능0·첫 배포판 미완료다.

## v0.747 이력 — 완료 V6 반복 없이 최소 실제 CUDA 양성 대조

[실제 memory 대조](rm-cuda-memory-visibility.md): 승인 V6 전달/추가4hook·전체 복구는 이미 완료됐으므로 반복하지 않았다. 현재 미완료인 실제 memory 양성만 자기 context1개/16KiB 왕복으로 확인했다. context 내부 부하는16KiB로 제한된다고 주장하지 않으며 Free0·PID 생존·memory0·전체 end/fence를 분리한다. index1은 memSharedOwned 통계이고 실제 IPC 공유 수용이 아니다.

기존 생산 codec이 이 경계를 이미 지켜 생산변경0/합성TEST20 추가만 했다. 관련202통과·전체22391수집만·이전source1749불변/현재1750·보존45/원본11/SQL001..062/uv.lock 유지다. [봉인 증거](../evidence/rm-cuda-memory-visibility-2026-10-19.json). 새 조건/회계기·diagnostic 승격/ALL 삭제/fallback·새 hook/host 설치/OS/DB/Unknown 변경은 없다. 다음 exact580 적격 범위·원래 source/S1 capture·독립 전체 end/fence/FD-VMA·같은 사용자GPU/LWS/비영 정산/다중노드→동일 설치P2→고정P3/RC라는 종료 범위를 유지한다. 첫 배포판 미완료·선택 기능0이다.

## v0.746 이력 — API 이름 대신 실제 누락 양성·metadata와 물리 권위 분리

[실제 scope 대조](rm-contextless-client-visibility.md): 같은 child PID/birth를 유지해 CLASS/Subdevice의 metadata 전/중/후 없음→있음→없음과 부분 NVML3mode의 성공/미검출을 확인했다. 따라서 부분 목록 합집합으로 조건을 낮추지 않는다. 동시에 ALL이라는 이름만으로 현재 지원 exact580 CLASS/Subdevice 후보를 무조건 배제하지 않고 새 명시적 계약의 포괄 범위·독립 end/fence/FD-VMA를 심사한다. legacy RM diagnostic 승격·ALL 삭제/자동 fallback·global heap0 추가는 없다.

[봉인 기록](../evidence/rm-contextless-client-visibility-2026-10-19.json). NVML shutdown0 뒤 FD6개가 남은 실제 관측을 숨기지 않고 임시 process 격리·자기 root/FD와 부모FD집합 복원·child exit0으로 metadata 수명을 다뤘다. 사용자GPU 반환과는 구별한다. 생산/TEST source1749 불변·새pytest0·보존45/원본11/SQL001..062/uv.lock 유지·newhook/applicationGPU/host설치/DB35/Unknown/정산 변경0이다. 다음 명시적 exact580 적격화/공식 preflight FD수명·원래 source/S1 실제capture/기존 전달·같은 사용자GPU/LWS/비영 정산/다중노드→동일 설치P2→고정P3/RC를 유지한다. 완료 V6/OS/전수 반복·선택 기능0·첫 배포판 미완료다.

## v0.745 이력 — 잠금 초기화/세션 재구성 없이 원래 PID 경계 보정

[실제 fork 재현](gsp-free-session-process-owner.md)으로 기존 offline Free TX/RX 세션의 부모 요청 채택/상속 mutex 대기를 확인했다. 원래 PID 검사만 잠금 전·current callback 전후에 추가하고 자식의 inherited 상태/GAP 변경을 거절한다. 잠금 강제 초기화·부모 TX 채택·자동 resync·새 epoch/source/table/회계기를 만들지 않는다. 같은 PID의 worker 경쟁/CAS·정확 재전송·기존 decoder/wire는 유지한다.

[봉인 기록](../evidence/gsp-free-session-process-owner-2026-10-19.json): 신규8/관련570통과·전체22371수집만·동일 PID36조건/다른 선언 AST·기존 ARM5template bytes 동일·source1749/보존45/원본11/SQL001..062/uv.lock 유지다. 이번 actual cluster/host/GPU/DB35/정산0·완료 ARM/V6/OS/과거 전수 반복0이다. 추가 영향 범위의 실제 capture/기존 전달·지원 ALL/독립 전체 증거·같은 사용자GPU/LWS/비영 정산/다중노드→동일 설치P2→고정P3/RC라는 종료 범위와 Unknown/oldGap 보존을 유지한다. 첫 배포판 미완료·선택 기능0이다.

## v0.744 이력 — 실제 verifier 선행으로 죽은 명령1개만 보정

[ARM 실제 결과](gsp-arm-load-verifier.md): 완료 V6 설치/4hook·OS를 반복하지 않고 attach/RUN 없는 최소 kernel-load부터 검사했다. CPU event interpreter가 놓친 Free return dead182를 실제 거절과 local CFG red로 재현하고 jump1개만 제거했다. 새 production validator/backend/권한/회계기·조건을 추가하지 않았다. 변경하지 않은4template은 재로드하지 않고 보정1개만 수용·owned FD 정리했다.32seed/64도달 CFG·entry bytes 동등성과 관련530통과/전체22363수집만을 구분한다.

[봉인 원문](../evidence/gsp-arm-load-verifier-2026-10-19.json). source1748/보존45/원본11/SQL001..062/uv.lock 유지·actual GPU/host 설치/정산 변경0다. 다음 os_mem_copy2global hook·328byte/최대8FD/112byte/control RUN은 완료 V6와 다른 영향으로 구체화했고 답변을 임의로 가정하지 않는다. 원래 current/source/S1/module·driver ALL/독립 전체 증거·같은 사용자GPU/LWS/비영 정산/다중노드→동일 설치P2→고정P3/RC라는 종료 범위는 유지한다. verifier/copy/FD cleanup을 physical 권위로 바꾸거나 선택 기능을 추가하지 않는다.

## v0.743 이력 — 같은 observer descriptor·worker 연결·로컬/네트워크 분리

[공식 observer 연결](gsp-official-observer-binding.md)은 기존 recovery descriptor와 S1/outbox/headACK/archive를 재사용한다. 새 source/epoch/DB/회계기를 만들지 않고 같은 bootstrap/Open·actor에 결속한다. worker 사이 SQLite 연결을 넘기지 않으며 로컬 내구 보존과 명시적 network flush를 분리해 네트워크 장애를 hook/FD 정리의 새 조건으로 만들지 않는다. native Create 전 Begin/Ready local copy·현재 파일 검사는 유지하고 terminal outbox 장애보다 모든 owned observing FD 정리가 먼저다. 물리/정산 조건은 낮추지 않는다.

[검증 원문](../evidence/gsp-official-observer-binding-2026-10-19.json): 관련15파일429통과·신규23 포함·실패/오류/skip0·21명령/audit d189c2 exit0·전체22356수집만이다. 원래 native class/기본 close AST·공통 recovery descriptor79조건·source1747/이전1738불변·7보정·신규2·보존45/원본11/SQL001..062/uv.lock을 대조했다. metadata/SSAR4명령 외 실제 exec/host/hook/GPU/DB35/정산 변경0이다. 다음 실제 ARM/원래 source/ALL·같은 사용자GPU/독립 전체 증거/비영 정산·다중노드→동일 설치P2→고정P3/RC·최신 전수/새 payload/같은 설치 수용이 남으며 완료 V6/OS/과거 전수 반복·선택 기능0·첫 배포판 미완료다.

## v0.742 이력 — 미복사 원문 복구와 실행 권한 복구 분리

[원래 GSP raw 복구](gsp-original-raw-recovery.md)는 기존 signed bootstrap/S1의 읽기 전용 core·기존 observer outbox/서명/epoch·headACK/archive를 재사용한다. native key/센서/관측 timestamp나 없는 Raw/End를 만들지 않는다. source 일치를 잃은 뒤 같은 Pod라는 이유로 새 observer를 골라 복구하지 않고, 원래 owner가 소비 전에 결속한 전달 정책만 따른다. 이는 새 물리/정산 권위가 아니라 사후 신원 선택을 없애는 최소 정책이다.

추가 bpffs pin/센서/현재 GPU 권한을 단순 원문 복사의 선행 조건으로 요구하지 않는다. TEST도 관계없는 kernel-capture pin adoption fixture와 분리했으며 실제 생산 소유권/서명/불변 이력/현재 source 검사·Unknown/oldGap 보존은 낮추지 않았다. 기존 중앙 비영 정산 경로는 변경하지 않는다. 검증 수는 최신 status를 따르며 공식 observer 설정/실제 ARM·사용자GPU/독립 전체 증거·다중노드→동일 설치P2→고정P3/RC·최종 고정 전수/같은 설치 수용이 남는다. 선택 기능·완료 V6/OS/전수 반복0·첫 배포판 미완료다.

[검증 원문](../evidence/gsp-original-raw-recovery-2026-10-19.json): 최종 관련491통과·신규83 포함·실패/오류/skip0·최종 선택21명령/audit771dc9 exit0·전체22333수집만이다. 초기 TEST 실패와 불필요한 TEST pin fixture/서식 보정 중단을 보존하고 가산하지 않는다. 변경이 없는14파일 입력을 대조해 새 recovery 모듈과 TEST만 재검증했으며 과거 전수를 반복하지 않았다. source1745/이전1737불변·4보정·신규4·보존45/원본11/SQL001..062/uv.lock을 유지한다.

## v0.741 이력 — FD actor 재사용·초기 진단과 상태 polling/복구 분리

[원래 actor/공식 설치](gsp-original-actor-install.md)는 새 worker/source/key/journal/회계기 대신 기존 retained FD 스레드와 rendezvous를 재사용한다. S1/현재 권한을 FD thread로 옮겨 lock을 뒤집지 않고 요청별 current 연결만 유지한다. 같은 선언에서 예약 전 읽기 전용 호환성을 확인하되 필수 ALL/실제 verifier·물리 조건을 낮추지 않는다. durable Open 후/native Create 전 arm하고, 이른 빈 관측을 자동 polling으로 소비하지 않는다.

명시적 원문 읽기와 exact-owner terminal 정리는 다르다. journal/권한 발행 장애도 자기 observing FD 정리를 막지 않으며 기록하지 못한 성공을 만들지 않는다. worker restart는 원래 actor를 재사용하고 전체 owner-loss는 다른 recovery다. 기존 raw/relay·중앙 경로를 유지하며 실제 변경은 아직 없고 현재 cluster 메타데이터 읽기4개 명령만 수행했다. 최종 검증 수는 status를 따르고, 미복사 S1 recovery/실제 ARM·같은 사용자GPU/독립 whole/end/fence/기존 중앙 비영 정산·다중노드→동일 설치P2→고정P3/RC·최신 전수/새 payload 수용이 남는다. 선택 기능/완료 V6·OS·전수 반복/보호 우회/Unknown 해제0·첫 배포판 미완료다.

[검증 원문](../evidence/gsp-original-actor-install-2026-10-19.json): 최종 관련20파일640통과·신규40 포함·실패/오류/skip0·26명령 exit0·원문/source/legacy 감사31b412 exit0이다. 전체697파일22250은 수집만이며 실제 kernel/GPU 수용이나 전수 통과가 아니다. source1741/기존1728불변·8보정·신규5·보존45/원본11/SQL001..062/uv.lock을 유지한다.

## v0.739 이력 — 기존 owned loader 재사용·전체 map 재쓰기 경쟁 제거

[내부 loader/원래 S1 연결](gsp-owned-origin-loader.md)은 새 회계기/source/journal/table 없이 기존 BPF/perf/link/FD cleanup을 사용한다. 관측 중 전체 map을 재초기화하는 경쟁을 없애고, 사전1회 초기화→내구 Ready→고정 control의 한 word CAS로만 arm한다. 기존 End는 그대로 두고 Cleanup을 append하며 실패한 numeric FD를 재시도하지 않는다. scope loss 뒤 End COMMIT까지 실패해도 같은 원래 owner의 새 wrapper가 loss를 지우지 못한다.

신규107 포함 **관련797통과·실패/오류/skip0·18명령 exit0**·기존 event/strict coverage/원문 감사0·전체22114수집만·source1731/보존45/원본11/SQL001..062/uv.lock 유지다. lease/journal 소실이 자기 FD 정리를 막던 결함3건을 재현해 local cleanup과 signed receipt admission을 분리했으며 이전793/795는 합산하지 않는다. 아직 IO는 TEST 대체이며 실제 source/성공/generation/physical 권위 false다. 다음은 공식 actor/설치 연결·실제 ARM문맥/FD·기존 archive/head·ACK/observer 현재성→실제 같은 사용자GPU/LWS/독립 whole 증거/기존 중앙 비영 정산/다중노드→동일 설치P2→고정P3/RC다. 새 실제 OS-hook/control 영향은 승인과 대조하며 완료한 V6/OS/전수·선택 기능·보호 우회0·첫 배포판 미완료다.

## v0.738 이력 — 내구 경로 재사용·독립 진단과 기존 probe 건강 분리

신규116 포함 **관련660통과·실패/오류/skip0·각 명령 exit0**·legacy/raw/JUnit/source 감사 exit0다. 전체22007은 수집만이며 source1727/보존45/원본11/SQL001..062/uv.lock 유지다. 초기 fixture/fork red와 이전 source의 통과를 합산하지 않는다.

[원래 S1 raw 구현](gsp-original-raw-journal.md)은 기존 signed journal/table/key/CAS를 사용하며 새 회계기/collector source를 추가하지 않는다. 원문을 해석 전에 보존하고 불확실한 읽기를 재시도하지 않으며 응답만 잃은 COMMIT은 같은 bytes를 돌려준다. 원래 PID를 inherited lock 전에 검사해 fork deadlock을 보정했다. GSP 독립 진단에 관계없는 예전 RM/UVM probe 건강을 요구하지 않되 원래 custody/module/중앙 Owned와 oldGap은 유지한다. 불필요한 결합 제거와 physical 조건 완화는 다르다.

원래 allocation source label을 observer 인증/현재 head·성공/generation으로 쓰지 않으며 모든 권위 false다. 다음 qualified owned loader·실제 context/FD 정리·원래 source/S1/NRI와 기존 archive/head·ACK/재전송/재시작→실제 같은 사용자GPU/LWS·독립 전체 증거/기존 중앙 비영 정산/다중노드→동일 설치P2→고정P3/RC다. 최신 source 고정 뒤 전수/새 payload/같은 설치 수용이 남는다. 이번 새 실제 hook/GPU/host/DB35/중앙 정산/Unknown/source 조회·변경0·완료 V6/OS/전수 반복/선택 기능0·첫 배포판 미완료다.

## v0.737 이력 — 수동 핸들 선행 요구 제거·보호 경계 유지

[원래 cgroup 요청 포착](gsp-allocation-origin.md)은 수동 client/object seed 대신 kernel의 실제 TX metadata 후보를 얻는다. 현재 notrace인 RM core 후보를 제외하고 mutable user ioctl readback을 독립 결과로 쓰지 않았다. 기존 OS 경계/cgroup helper·112byte metadata만 사용하고 params[]는 제외한다. 완료한 단일 요청을 동결해 다음 RPC 전에 detach해야 하는 경주를 없앴지만, 이를 연속 관측이나 allocation/generation 인증으로 확대하지 않는다.

신규95 포함 관련821/C 원문/ELF/Free byte동일성/raw감사 exit0·전체21891수집만·실제 새hook/GPU/정산0이다. 다음은 원래 source/S1/cgroup custody의 qualified loader·기존 내구 raw journal/headACK·실제 context/LR/누락/정리다. 기존 중앙 usage/release/원장/Credit·독립 전체 증거·Unknown/source/oldGap을 유지하며 실제P1 사용자GPU/LWS/비영 정산/다중노드→동일 설치P2→고정P3/RC로 끝낸다. 완료한 V6/OS/전수·새 회계기/선택 기능/보호 우회를 추가하지 않는다. 첫 배포판 미완료다.

## v0.736 이력 — 필요한 제한 수집 구현·수동 queue 선행 요구 제거

[native 구현·시험·잔여](gsp-free-native-capture.md). 공유 queue/workspace/번호를 capture 전에 수동 취득하도록 요구하지 않고 같은 TX 인수를 관측해 연결했다. 지연 cleanup도 가능하도록 단일 원래TID 필터 대신 exact caller/첫 element/대상·worker별 진입/반환을 쓴다. 관측 번호를 독립 현재성 anchor로 되넣지 않으며 권위 false/독립 인증 조건은 그대로다. 공개 ELF 인수 대조로 TX292와 CC500의 이전 분류 오류를 보정하고 명령29/RELA4·변조3·C ABI·관련726(신규119 포함)/raw감사를 확인했다. 전체21796은 수집만이다.

다음은 원래 사용자 allocation/source 신원과 qualified loader/기존 raw journal/headACK 연결, 실제 문맥/누락/정리 적격화다. 새 고빈도 OS hook/RPC read는 실제 직전 현재 영향과 승인 범위를 대조한다. 새 회계기/선택 기능·완료한 V6/OS/전수 반복 없이 실제P1 동일 실행GPU/LWS·독립 전체 증거/기존 중앙 비영 정산·다중노드→동일 설치P2→고정P3/RC를 유지한다. 실제 부착/host/GPU/DB35/Unknown 변경0·첫 배포판 미완료다.

## v0.735 이력 — 실제 후보의 최소 parser 구현·회계/권위 분리

[제한 decoder 구현·시험](gsp-free-copy-decoder.md)은 새 DB/프로토콜/회계기를 만들지 않고 필요한 Free96byte만 검사한다. label 인증/physical 완료는 주장하지 않으며 실제 backend에 연결하지 않았다. 재전송 타입 우회7사례를 보정한 신규133/관련587통과·C ABI 대조/원문 감사 exit0이고 전체21677은 수집만이다. 기존 전수21544·중간580을 최신 source 전수로 합치지 않는다.

다음은 같은 P1-O3/R2 native caller/실행·queue 필터/유실·재시작 로컬 검증→정확 영향·현재성 확인 후 실제 수집이다. 완료한 V6/OS/owner-loss나 보존 설치물을 반복·재명명하지 않는다. 기존 중앙 usage/release·원장·Credit 및 Unknown/source/oldGap 보존, 실제 사용자GPU/LWS·독립 전체 증거/비영 정산·다중노드→동일 설치P2→고정P3/RC라는 첫 배포판 종료 범위를 유지한다. UI/선택 기능·전역 heap0 같은 조건을 추가하지 않는다.

## v0.734 이력 — 고정 전수 통과·반복 없는 실제 수용으로 이동

**관측 가능한 경계로 한정:** [GSP queue-copy 검증](gsp-queue-copy-boundary.md)은 보호 core 함수를 재부착하지 않고 공개 source/ELF의 OS 복사 경로·현재 Spark 적격성·helper4 MODEL20/ELF 제어5를 대조했다. 이 단계는 새 observer·physical source가 아니다. 다음은 실제 ABI/원래 실행 귀속·완전 frame/checksum/dual sequence/결과의 제한 decoder와 유실·경쟁·재시작 거절이다. generic copy/consume0을 반환으로 승격하거나 무제한 데이터 수집·기존 V6 승인 범위 확대를 추정하지 않는다. 완료한 전수/설치물/OS 반복과 새 회계기 없이 같은 실제 P1→동일 설치P2→고정P3/RC를 유지한다.

[최종 전수·독립 감사·다음 필수 작업](current-full-closure-v0734.md). main443d691/source c74f51a·1714 고정10037은21544수집/실행/정리/통과·실패/오류/skip0·actual exit0이며 raw/순서/JUnit/8exit/source를 감사72478 exit0으로 대조했다. 원래 실패와 관련353·MODEL22를 보존하고 가산하지 않는다. 전수 대기 조건은 해소됐고 같은 source의 최신 LOCAL 설치물을 문서 갱신 때문에 다시 빌드하지 않는다.

문서 검토·커밋·정상 통합 후 P1-O3/R2 공식 관측 가능한 완료 출처/동일 실행 귀속과 실제 사용자GPU/LWS·원래 source/S1·독립 전체 증거/기존 중앙 비영 정산·다중노드→동일 설치P2→고정P3/RC를 진행한다. notrace 우회·완료한 V6/OS/owner-loss 반복·Unknown/source/프로젝트 우회0·새 회계기/선택 기능0·첫 배포판 미완료다. 아래 부분 전수·대기 수치는 당시 이력이다.

## v0.734 이력 — 수정 소스 1회 고정 검증·완료된 관측 반복 방지

**추가 실행 가능성 판정:** [GSP 모델·현재 보호 경계](gsp-completion-source-cases.md). free/drain 균형을 성공으로 간주하는 불필요한 낙관 대신 원문 helper5/1macro의22CPU 사례로 실제 필요한 오류 구분을 검증했다. 같은 Spark의 read-only3회/양성14·공개 exact symbol7 대조에서 후보7개가 notrace 보호 조건에 해당하므로 이 hook 개발/반복 승인·권한 확대/보호 우회는 진행하지 않는다. 새 권위/회계기·전역 heap0 조건도 추가하지 않는다. 다음은 현재 공식 지원 범위의 다른 실행 귀속·완료 출처 적격화와 같은10037 최종감사이며, 부분795/과거 결과를21544최종 통과로 바꾸지 않는다. 실제P1/동일 설치P2/고정P3 종료 조건은 그대로다.

[같은 소스 설치물·진행 중 전수·잔여](reopen-fixed-offline-inputs-v0734.md). 재열기 보정 payload가 달라진 설치물만 새 immutable variant로 빌드했다. source1714/wheel7/native6/캡슐2·LOCAL CPU/AMD fresh import39·CLI27을 독립 대조했고 이전11이미지/캡슐4는 보존했다. 닫힌v732 계약 재구현·host 설치·실제GPU/정산·새 pytest0다.

main443d691을 고정한 최신 전수10037/21544는 아직 실행 중이며 부분95를 최종 통과로 가산하지 않는다. 원래21525/실패1은 별도 보존·전수 중 main 변경0이다. 다음은 같은 실행의 실제 최종감사와 P1-O3/R2의 실행 귀속 GSP/위임·공유·지연 성공/실패 적격화다. 완료한 V6 전달/추가4hook/owner-loss를 반복하거나 전역 heap0을 새 조건으로 더하지 않는다. 기존 whole allocation/end/fence/FD-VMA·실제 사용자GPU/LWS·중앙 비영 정산·지원 다중노드→동일 설치P2→고정P3/RC를 완료하며 새로운 권위/회계기나 선택 기능을 추가하지 않는다.

## v0.733 이력 — 최초 생성과 검증된 재열기의 조건 분리

**검토된 변경 통합 완료:** `f6f698f→c74f51a` 정상 main fast-forward와 [source/보존 자료/원문 대조](../evidence/v0733-main-integration-2026-10-18.json)를 마쳤다. 원래 reader 종료 조건 때문에 더 기다릴 필요는 없다. 기록 후 최신 소스를 고정해21544 전수·새 payload 설치물을 병행 준비하며 이전 LOCAL732/과거 통과는 채택하지 않는다. 실제 제품718·GPU/정산/새 source 변경0이며 P1→동일 설치P2→고정P3/RC와 안전 경계는 불변이다.

**원래 reader 대기 종료:** [full57080 실제 종료·실패 보존](original-full-closure-v0733.md). source f6f698f의21525실행/21524통과/실패1·actual exit1을 all8 raw/JUnit/source와 대조했다. 최신353통과로 소급 통과시키지 않는다. main을 고정하던 원래 reader는 끝났으므로 이제 검토·커밋/정상 통합·고정 최신 전수·새 payload 설치물로 진행하며 불필요한 원래 전수 재시작은 하지 않는다.

[추가 재현·보정·검증](rollout-version-reopen-v0733.md). 기존 초기화 EX를 모든 재열기에 적용하면 유효한 두 writer의 동시 open도 거절할 수 있음을 관련 시험/결정적2사례로 확인했다. 최초 파일 생성만 EX·재열기는 SH로 구분하고 기존 SQLite/CAS/불변 이력/Unknown 처리는 바꾸지 않았다. 중단351은 수용하지 않고 코드 보정 후353통과/최신21544수집만을 기록한다. 닫힌 rollout732 literal 외 임의 버전 허용0이다. 최신 payload가 달라 이전 LOCAL732는 역사 보존/미수용·새 설치물이 필요하다. 원래57080/소스는 실제 종료까지 유지·이전 통과 소급/실제 제품 변경0이다. 고정 최신 전수·설치물 뒤 P1 실제GPU/독립 증거/중앙 비영 정산/다중노드→동일 설치P2/P3/RC를 완결하며 안전 경계나 목표를 낮추지 않는다.

## v0.732 이력 — 관측된 journal 초기화 경쟁을 최소 보정

**반복을 줄인 필수 준비:** [고정 source의 LOCAL offline 산출물](fixed-journal-offline-inputs.md). 원래 전수를 유지한 채 수정된 payload1파일로 wheel7/ELF6/캡슐2·CPU LOCAL v732를 준비·독립 대조했다. native source가 같아도 whole payload 입력이 달라 실제 새 빌드가 필요했으며, 이후 operator-only 변경은 payload 동등성을 확인해 재사용할 수 있다. 현재는 공식v732 rollout allowlist 미수용·RC/실제 배포 미승격이며 단일 닫힌 계약과 실패/경쟁/재시작 시험을 다음 구현으로 삼는다. 과거 전수 통과·LOCAL help/import·부분 capture를 실제 사용자GPU/물리 반환/정산/전체 제품 수용으로 합치지 않는다. main은 원래 reader 종료까지 고정한다.

[결정적 재현·구현·시험](delete-journal-initialization-v0732.md). 같은 scope 오류2건을 재현하고 기존 private directory의 비차단 초기화 lock만 추가했다. 새 잠금 파일/daemon·sleep/retry·API/SQL/회계·Unknown 경로 변경0이다. 신규7/관련148통과·수정 소스21532수집만이며 원래57080의 실제 실패1을 소급 통과시키지 않는다. main 원래 reader를 그대로 유지한 격리 branch 구현·검토/커밋 후 최종8worker 감사→수정 통합/새 고정 전수·설치물로 이어간다. 미초기화 crash 원문은 그대로 실패/보존하고 자동 복구로 권위를 만들지 않는다. P1 실제 사용자GPU·독립 적격 증거/중앙 비영 정산·다중노드→동일 설치P2/P3/RC와 첫 배포판 종료 조건은 불변이다.

## v0.731 이력 — 실제 지원 경계를 확인하고 불필요한 OS 작업 제외

**추가 실제 근거·CI 우선순위:** [동일 실행 V6/census](paired-v6-census-comparison.md)에서 승인된42hook/170FD·자기16KiB로 census0과 held pending1→closed private free1/SGT-DMA chain1을 연결했다. 실제 exit0·원래 FD/설치 보존·새 권한/함수/pin0이며 whole inventory/사용자GPU/중앙 정산 승격0이다. 원래 전체57080은 봉인 부분14184 call 중14183통과/실패1로 무실패 상태가 아니다. 경쟁 reader가 schema 전 파일을 볼 수 있는 delete-journal publication 경로를 원래 stack으로 확인했으며 결정적 재현은 미완료다. main/source 고정·원래 reader 실제 종료/전체 감사 후 이 경쟁/재시작 보정을 먼저 수행한다. sleep·예외 무시·조건 완화로 통과시키지 않고 DELETE 최대1회·Unknown 비재시도를 유지한다. 완료한 OS/설치/owner-loss를 반복하지 않는다.

[새 실제 대조](rm-census-import-live-comparison.md)는 같은 승인 helper·같은 자기16KiB에서 census와 import root 수명을 한 실행으로 비교했다. source root 종료 뒤6필드0이면서 import root를 아직 유지하는 단계를 관측했다. 새 hook/OS/권한·source/회계기0·기존22prefix/196source/제품718 보존이다. 이 결과를 실제 backing 잔존/물리 반환이나 사용자GPU 수용으로 과장하지 않고, 같은 실행 원래 source·독립 완료 출처의 결합을 다음 구현 조건으로 유지한다. 과거 capture로 이번 실행의 빈 증거를 메우지 않는다.

[추가 실행 근거](rm-census-source-cases.md): 정확580 helper5개를 수정 없이 CPU MODEL에 연결해10사례를 최종 sanitizer 유지 환경에서 통과시켰다. PID 누락/클래스 제외/duped와 owned 구분은 query0/이름만으로 반환을 만들 수 없는 구체적 경계다. 모델을 실제 driver 잔존이나 모든 대안 불가능으로 과장하지 않고, unrelated kernel/global heap0을 추가하지 않는다. 초기 adapter/LSan 거절을 보존했고 기존 diagnostic/회계 경계·main source·원래 전수는 불변이다. 진행 수치만을 위한 새 버전/전수·OS 재시작0이다.

[실제 현재성·공식 지원 근거](pilot-scope-support-readback-v0731.md). 원래 helper namespace를 잘못 가정한 GET 검사기를 기존 gpu-operator 범위로 보정했다. 초기 exit1은 노드/helper 장애가 아니고 총12 GET·보정 exit0에서 원래 node boot/제품718/원래 helper 유지다. 제품/TEST·host/GPU/DB/Secret 변경0이다. 공식 OS8.1 preview/지원 대상/7.x upgrade 미지원과 NVML API 지원 범위를 대조해 임의 Spark upgrade나 WS1 status0의 전체 반환 승격을 하지 않는다.

같은57080/8worker·source1713/main 고정·21525수집/봉인 부분2157통과는 최종 전수 통과가 아니다. 문서 branch만 검토/커밋·reader 종료 전 통합0이다. 다음은 지원580 query/오류·대상/GSP/공유/지연 완료·독립 증거 적격화/실제P1 중앙 비영 정산·다중노드→동일 설치P2/P3/RC·같은 전수 종료 감사다. Unknown/source 우회·완료한 OS/설치 반복0이다.

## v0.730 이력 — API 이름 대신 실제 조회 범위로 판단

[공개 NVML·RM 대조](nvml-rm-scope-comparison-v0730.md). 서명된610 공개 ELF의 non-vGPU ALL3 mapper/정적 table/control에서 기존 RM Subdevice query 후보와의 연결을 확인했다. internal/kernel 제외만으로 ALL보다 더 약하다고 단정하거나 unrelated kernel/global heap0 조건을 추가하지 않는다. 반대로 실제 dispatch/exact580 동등성·대상/GSP/공유/지연 완료를 입증하지 않은 채 기존 RM diagnostic을 physical로 승격하지도 않는다. 정적24확인·생산/TEST/pytest/driver/host 변경0이다.

같은57080/8worker·main f6f698f/source1713 고정·21525수집/봉인 부분1552실행·종료·통과는 최종 전수 통과가 아니다. 문서 branch만 검토/커밋·reader 종료 전 통합0이다. 다음은 exact580 명시적 profile의 범위/실패/경쟁/공유/지연 계약·독립 실제P1 증거/중앙 비영 정산·다중노드→동일 설치P2/P3/RC다. 완료한 V6/OS/설치 반복·Unknown/source 회전 우회0이다.

## v0.729 이력 — 부적격 대안 반복을 줄이고 고정 전수 수행

[새 정적 근거·진행](driver-inventory-qualification-v0729.md). debug-only FB allocation API·client/resource 합계·root/close 복귀만을 whole inventory/firmware 정리로 확대하는 대안을 제외했다. 전처리5/symbol5는 정적 확인이지 actual API/GPU/권위 수용이 아니다. 기존 ALL/current/독립 end/fence/전체 FD-VMA·중앙 회계·Unknown 보존은 불변이다. 구체적 지원 대상/GSP·공유/지연 완료 경계는 아직 필요하며 모든580 대안 불가능을 증명했다고 표시하지 않는다.

직전 보정 source f6f698f/1713을 고정하고 새 전수57080/21525건을 시작했다. 기존681파일8분할/순서와 원래 phase/JUnit을 유지한다.113건 부분 call/closed/pass는 최종 통과가 아니다. 문서는 별도 작업트리만 검증/커밋·source reader 종료 전 main 통합/승격0이다. 실제P1/비영 중앙 정산/지원 다중노드→동일 설치P2→고정P3/RC를 축소하지 않으며 새 권위/회계기·driver 교체·설치 반복0이다.

## v0.728 이력 — 권한·지원 계약 실패 구분, 불필요한 재시도 방지

[구현·실제 근거](pre-reserve-driver-status-v0728.md). 같은 root에서도 WS1/610 ALL3=0·Spark/580 ALL3=2임을 확인하고 공식 예약 전 probe가 실패한 닫힌 API/숫자 상태만 안전하게 보고하도록 보정했다. ALL 필수 검사·현재 권한/ELF/ABI/metadata 정리·RM 부분 관측의 physical source 거절은 유지한다. 예약/S1/source 회전/새 권한·driver·설치·중앙 회계 변경0이며 package756/native 입력은 같다. 관련442/신규13·정적10명령/mypy680 통과, 최신 전체21525수집만/전수0이다. 이전 소스21512/예비35는 합산하지 않는다.

현재 지원 driver의 완전 inventory·독립 end/fence 적격화가 실제P1의 선행 조건이다. capsule/epoch/owner-loss 반복이나 부분 목록 합성·권한 확대·임의 driver 교체로 대신하지 않는다. WS1 읽기 성공만으로 전체 다중노드 목표를 줄이지 않고 실제 사용자GPU/LWS/기존 중앙 비영 정산→지원 다중노드→동일 설치P2→고정 범위P3/RC를 유지한다. helper metadata/균형 counter·404/Pod 종료·timeout으로 Unknown을 해제하지 않는다.

## v0.726 이력 — 권한을 늘리지 않고 기존 helper의 전체 복구 경로 검증

[실제 근거·다음 단계](installed-v6-owner-loss-acceptance-v0726.md). 일반 Pod의 V6 exporter 신원 검사가 CAP_SYSLOG 부재로 거절되는 실행 환경 차이를 읽기 대조했다. 권한/커널 설정을 완화하거나 실패 actor를 재시작하지 않고, 이미 승인된 기존 helper에서 별도 원래 전체42hook/128pin owner-loss·keyless 같은 receipt 복구·자기 import 해제 연결/private free·명시적 retire/정리를 실제 수용했다. 이 경로를 일반 Pod나 공식 사용자 S1 수용으로 대체하지 않는다. 초기 harness/기본값 처리 실패도 보존·통과 가산0이며 새 product/TEST·pytest0·기존 source1713/동결45/중앙 회계/Unknown180 불변이다.

다음은 공식 prospective source/key/epoch/S1와 독립 whole inventory/allocation/end/fence/FD-VMA·실제 사용자GPU/LWS→기존 중앙 비영 정산·지원 다중노드→동일 설치P2→고정 범위P3/RC다. helper 진단의 균형 counter로 물리 반환을 추정하거나 정상 결과를 얻기 위한 OS/설치/전수/owner-loss 반복·새 권한 자동 추가·Unknown 소급 해제를 하지 않는다.

## v0.724 이력 — 같은 공식 설치물의 실제 검증으로 승인 대기 해소

[실제 근거·다음 단계](arm-v6-export-private-acceptance-v0724.md). 명시적 사용자가 승인한 동일 ARM capsule/새 prefix 설치·추가4hook을 현재 환경/권한 재검사 뒤 단회 실행했다. 실제 설치39 SHA·기존21prefix/196source·자기 duplicate-held/마지막 참조의 exporter-private free-return1·miss/error0·자기17FD 정리·임시2객체 원래 UID 정리/부재·제품718/사용자TLS/Unknown180/예약/Credit 보존을 확인했다. 새 production/TEST·pytest0·이전 전수21512 합산0이다. 자가stat28.32% 증가는 숨기지 않으며 전체 성능/물리 반환 수용으로 표시하지 않는다.

동일 범위를 다시 승인 대기로 돌리거나 OS/설치/CPU/전수를 반복하지 않는다. 다음은 전체 V6 capture/128pin·owner-loss·keyless 같은 receipt 복구→실제 사용자GPU/독립 whole/end/fence/FD-VMA/S1/current·기존 중앙 비영 정산·지원 다중노드→동일 설치P2→고정 범위P3/RC다. exporter-private 메타데이터 free를 backing/client/device/전체 inventory 반환이나 Unknown 해제로 확대하지 않고 첫 배포판 종료 조건을 유지한다.

## v0.722 이력 — 재빌드 없이 같은 후보의 공식 공급·동일 설치 갱신

[Spark V6의 정확한 다음 변경](spark-v6-approval-scope.md)을 기존 승인/거절과 분리해 기록한다. 새 전역 hook/관측 코드 전달의 명시적 답변을 자동 목표 재개로 대신하지 않는다. 대기 중 완료한 CPU 반입/OS/전수·설치 준비나 선택 기능을 반복해 진척으로 세지 않는다. 승인 뒤 실제P1 GPU/독립 증거/중앙 정산·동일 설치P2/P3의 원래 종료 조건을 유지한다.

[실제 근거·남은 단계](candidate718-pilot-acceptance-v0722.md). 같은 전수21512건 통과 source/후보718을 재빌드하지 않고 기존 승인 TLS/WS1 import·CPU smoke·Secret1/Deployment4 release-only CAS/멱등 재검증에 연결했다. Ready4/restart0·설치39 SHA/사용자TLS·DB/PVC/non-release/Unknown180·임시5 정리·서버 종료를 확인했다. DELETE 응답과 부재 확인을 분리하고 초기 영수증/선행 dry-run 거절을 숨기지 않았으며 조건 완화/조기 apply/재생성/DELETE 재발행0이다. 실제 제품718·새 pytest/제품TEST 변경0·새 Spark 코드/설치/hook/GPU/비영 정산0이다. 다음은 별도 전달/core-hook 영향 범위와 실제P1 독립 증거/중앙 정산·다중노드→동일 설치P2/P3/RC이며 거절 우회·OS/반입 반복·Unknown 해제 없이 첫 배포판 미완료를 유지한다.

## v0.721 이력 — 고정 전수1회 종료·같은 준비물로 실제 수용 진행

[실제 근거·다음 단계](corrected-candidate-full-closure-v0721.md). 같은77364/source5bdb283/21512건을 재시작하거나 timeout/조건을 바꾸지 않고 actual exit0·전건 통과로 마쳤다. worker8/raw/collection/JUnit/source1713/보존45 독립 감사도 exit0이다. reader 실제 종료 후 문서를 통합하며 문서만을 이유로 전수/OS/빌드를 반복하지 않는다. 같은 후보718/native6/capsule2·기존5대상 dry-run을 재사용하되 실제 전달 승인/거절/core-hook 영향 범위→실제P1 GPU/중앙 정산·다중노드→동일 설치P2/P3/RC는 별도 수용한다. 새 권위/회계기·거절 우회·Unknown 소급 해제0·제품690/수용694·첫 배포판 미완료다.

## v0.720 이력 — 현재 설치 경로와 복제 상태를 비영속으로 확인

[실제 근거·구분](current-candidate-pilot-dryrun-v0720.md). 같은77364/main source5bdb283을 유지하며 후보718의 기존 승인 Secret1/Deployment4 server dry-run5건과 현재 node/Pod/volume를 대조했다. 실제 apply·전달/host/GPU/정산 없이 전후 불변·WS1/Spark RW2를 확인했다. 기존 desired3/degraded만 보고 replica 복구/목표 변경·세 번째 노드를 추가하지 않으며 data/HA/RPO·RTO는 별도 수용이다. 생산/TEST·새 pytest0·reader 종료 전 main 통합/승격0이고 전수 최종 수용→실제P1/P2/P3 순서·현재 권한/CAS/중앙 회계를 유지한다. 거절 전달 재포장·OS/설치 반복·Unknown 우회0이다.

## v0.719 이력 — 고정 소스 전수와 미승격 LOCAL 준비 병행

[실제 결과·변경하지 않은 조건](fixed-source-offline-candidate-v0719.md). 같은 source5bdb283/77364를 보존하고 공식 offline native ARM/AMD각3·capsule각1·CPU 후보718 준비만 병행했다. 각 실제 exit0·독립 source/payload/native/lock/CLI/image 대조를 완료했지만 전수 최종 수용/승격/실제P1/P2/P3 선후 조건은 유지한다. 생산/TEST·신규 pytest0·새 authority/회계기·실제 host 설치/전달/GPU/정산0이다. 문서 기록만 별도 커밋·reader 종료 전 main 통합0이며 정상 결과를 얻기 위한 무변경 전수 반복·OS/설치 반복·거절 전달 우회·Unknown 해제는 추가하지 않는다.

## v0.718 이력 — 후보/설치자 버전을 함께 고정해 전수 반복 축소

[구현·검증 수준·다음 단계](corrected-candidate-contract-v0718.md). 보정 native를 새 후보로 묶기 전에 닫힌 설치자의718 literal과10개 기존 양성/거절 계약만 추가했다. 원래 현재 권한/CAS/불변 이력·non-release 보존/중앙 회계는 불변이다. 신규10건 red7실패→green10통과·정적13명령·최종 관련19파일782수집/call/종료/통과·원문/source 대조 완료다. 전체21512건은 수집만이다. 관련 검증·검토/커밋/통합 뒤 source 고정 전수1회와 같은 source 공식 offline 준비를 진행한다. 미승격 LOCAL 준비와 실제 승격/P1/P2/P3 수용은 구분하며 과거 통과 소급·정상 결과를 얻기 위한 무변경 전수 반복·OS/설치 반복·Unknown 우회0이다.

## v0.717 이력 — 일시적 읽기 오류 보정과 RPC 재실행 분리

[실제 근거·보정·검증](bounded-pidfd-eintr-v0717.md). 살아 있는 자기 pidfd의 실제 EINTR를 확인하고 부작용 없는 같은0-timeout syscall만 최대3회로 제한했다. 무한 재시도·RPC 재전송/재연결·lease/timeout 연장·current/신원/CAS/중앙 회계 완화는 없다. Go red6실패→green10통과·native664/race664·Python125·정적13명령 통과다. 초기 fixture VCS 오류는 source/TEST 변경 없이 도구 환경만 교정·원문 보존했다.

원래 Finish 실패와 순서 진단의 별도 Begin 실패의 정확한 errno는 미확정이며 이번 보정으로 해결됐다고 선언하지 않는다. 이전 source1712 전수는 actual exit1·21502실행/종료·21501통과/1실패로 끝났고 raw/JUnit/source/보존45를 대조했다. 정상 결과로 대체하거나 수정 source1713에 가산하지 않는다. 후보/native/닫힌 설치자 버전 계약을 함께 안정화해 RC 전수1회로 연결하고 준비와 실제 수용을 분리한다. 이후 실제P1/P2/P3/RC를 유지한다. OS/설치 반복·정상 결과를 얻기 위한 무변경 전수 반복·Unknown 우회·새 권위/회계기는 추가하지 않는다.

## v0.716 이력 — 실패 단계와 TEST 주입 범위 구분

[원래 실패·진단 근거](full-finish-failure-v0716.md). 같은21502건 전수에서 관측된1실패는 allocation 변조 전 초기 Finish 거절이다. allocation 검증 결함/timeout/EINTR/부하로 추정 보정하지 않는다. 원래 실패를 보존하고 단독1/직전2 진단의 정상 결과도 원인 미재현으로 기록했다. 원전수 통과/실패 해결 가산0·생산/TEST·timeout·권한/회계 변경0이며 고정31파일/885선택 진단은 진행 중이다. 다음은 원전수/진단 실제 종료·모든 실패 대조→원인과 결정적 재현/보정·관련 시험→고정 보정 source 전수→실제P1/P2/P3/RC다. 정상 결과를 얻기 위한 긴 전수 반복·준비물만으로 후보 승격·OS/설치 반복·Unknown 우회를 하지 않는다.

## v0.715 이력 — 독립 로컬 준비와 실제 수용의 순서 분리

[실제 실행·유지한 조건](amd64-local-preparation-v0715.md). 이미 전수 통과한 제품 payload756/native38이 현재 설치자 변경과 독립임을 SHA로 대조하고, **미승격 AMD64 빌드/capsule·공식 CPU 설치만 전수와 병행**했다. 원래 private 계획/script를 보존하고 낮은 우선순위로 실행했다. native3/파일46·wheel7/의존31/import39/CLI27·독립 감사 exit0이다. 현재 설치자 전수21502건 최종 수용/후보 승격/실제 배포의 선후 조건·생산/TEST·현재성·권한/CAS·timeout·중앙 회계는 변경하지 않았다. 새 pytest/실제 host 설치/전달/GPU/정산0·reader 종료 전 main 통합0이다. 다음은 같은 전수 실제 종료 대조→같은 build 실제P1/P2/P3/RC이며 선택 기능·Unknown 우회는 추가하지 않는다.

## v0.714 이력 — 공개 입력 재사용·실제 권위와 정적 모델 분리

[공식 공개 입력·실제 분석](public-driver-abi-v0714.md). 거절된 private source/ELF 반출 대신 독립적인 Ubuntu 공개 서명 입력에서 고정 module 전체 SHA/build ID 일치를 확인했다. release/ops/export ABI를 로컬 대조했으며 공개 C의 잠재 분기를 그 빌드의 실행 분기로 추정하지 않는다. 정적 모델을 새 authority/free receipt로 만들거나 기존 독립 free 관측/현재성 검사를 제거하지 않았다. 생산/TEST 변경·신규 pytest·새 host/반출/설치/hook/GPU/회계 효과0이다. 같은10765/main5bbf899 전수를 유지하며 문서 기록은 별도 커밋·종료 전 통합0이다. 다음은 전수 종료 대조→같은 source AMD64→실제P1/P2/P3/RC이며 선택 기능·Unknown 우회는 추가하지 않는다.

## v0.713 이력 — 같은 제품 후보712·닫힌 설치자·실제 dry-run

[구현·시험·다음 단계](reviewed-candidate-installer-v0713.md). 검증된 동일 product source4e970bb/wheel7/ARM capsule을 새 후보712와 연결하고 설치자는 닫힌 literal1개만 추가했다. 신규10건 red7실패→green10통과·관련647통과·정적10명령·실제 기존 namespace server dry-run5건/전후 불변이다. 기존 자격/CAS/non-release 보존을 완화하지 않았고 apply/import/host/GPU/정산0이다. 현재 설치자source 전체21502건은 수집만이며 이전 제품source21492 통과를 소급하지 않는다. 다음은 고정 현재 source 전수→같은 build 실제P1/P2/P3/RC다. 남은 전달/core-hook 경계를 우회하거나 OS/기존 설치 반복·선택 기능·Unknown 해제를 추가하지 않는다.

## v0.712 이력 — 같은 전수 종료·동일 source offline ARM 준비

[실제 종료·증거·다음 단계](fixed-source-regression-arm-v0712.md). 같은44636/source4e970bb를 재시작/변경하지 않고 681파일21492수집/실행/종료/통과·실패/오류/skip0·실제 exit0으로 마쳤다. 독립 raw collection/report/JUnit/source1712 대조 후에만 기존 공식 ARM native3/v6 capsule·payload756/의존31을 빌드/로컬 검증했다. 생산/TEST 코드·회계·권한 불변·실제 배포/GPU/정산0이다. 다음은 같은 build 공식 설치자·현재 환경/권한/영향·남은 전달/core hook 범위 검토→실제P1/P2/P3/RC다. 과거 거절 우회·OS/기존 설치 반복·선택 기능 확장·Unknown 해제0·첫 배포판 미완료다.

## v0.711 이력 — LOCAL CPU 준비만 병행·승격 조건 유지

[실제 결과·순서 변경 범위](fixed-source-cpu-staging-v0711.md). 같은44636/main source4e970bb를 보존하고 독립 LOCAL CPU 준비만 전수 종료 전에 병행했다. 새 미승격 staging image의 설치756·import39/CLI27/의존31/pip check·기존 이미지7개 보존을 확인했다. 전수 종료 대조·공식 후보 승격·ARM native/capsule·실제 설치/배포 순서는 유지한다. 별도 문서 branch만 검토/커밋·전수 종료 전 main 통합0·실제GPU/회계효과0이다. 다음은 같은 전수 최종 대조→동일 source 공식 후보→실제P1/P2/P3/RC이며 기능/수용 조건 확장·재설치·Unknown 우회0이다.

## v0.710 이력 — 같은 전수 유지·독립 wheel 준비

[실제 빌드·검증·미완료](fixed-source-wheel-staging-v0710.md). 같은44636 전수와 main source4e970bb를 유지한 채 순수 Python wheel7 준비만 새 `/tmp`에서 진행했다. source1712·도구161 SHA 보존과 source/wheel756파일·RECORD/metadata/진입점27개 대조를 완료했다. 생산/TEST 구현·의존 잠금·권한·회계 변경0이며 설치/image/ARM/GPU 수용이 아니다. 전수 실제 종료 전 기록 branch 통합/후보 승격은 하지 않는다. 다음은 동일 source 전수 원문 대조→새 공식 후보 실행·설치 검증→실제P1/P2/P3/RC이며 선택 기능·범위 확대·Unknown 우회는 추가하지 않는다.

## v0.709 이력 — 기존 의존 입력 정합화와 고정 전수

[계약·실제 LOCAL 증거](native-module-graph-v0709.md). 누락된 Go 참조/checksum만 보정하고 기존 require 버전·과거checksum·생산/TEST 구현·중앙 회계를 보존했다. 부분 그래프 불변 가정 실패를 숨기지 않고 원래 완전 해석587패키지 동일성을 확인했다. 전체 native Go654/별도race654·Python 관련187건 통과이며 전체21492건은 수집만이다. 다음은 검토·커밋된 고정 source 전수1회→새 공식 후보·실제P1 GPU/독립 증거/비영 정산·다중노드→동일 설치P2/P3/RC다. 원래 CRI 원인 미확정/이력·Unknown을 보존하며 통과할 때까지 반복·OS 재설치·선택 기능 확장을 하지 않는다.

## v0.708 이력 — 결정적 취소 경계 보정과 전체 검증 순서

[구현·증거·미완료 조건](metadata-current-cancellation-v0708.md). 일회성 CRI 실패를 통과할 때까지 반복하지 않고, 같은 peer current 검사 중 취소 경계를 결정적 시험으로 분리해 세 결함을 보정했다. context 재검사 네 곳 외에 정책·deadline·retry·native drain·회계는 바꾸지 않았다. 관련 Go384·race384·Python123건은 각각 통과했으나 전체 Python21492건은 수집만이다. 과거 line194 원인을 확정했다고 선언하지 않는다.

다음은 readonly diff가 확인한 Go 모듈 그래프를 현재 선택 버전으로 최소 정합화한 뒤 전체 Go 시험·고정 소스 Python 전수1회다. 이것은 과거 실패의 소급 통과가 아니라 현재 source의 독립 수용이다. 그 뒤 실제P1 GPU/독립 권위/중앙 비영 정산·동일 설치P2·P3/RC 종료 조건을 유지하며 선택 기능·범위 확대·Unknown 우회는 추가하지 않는다.

## v0.707 이력 — TEST 환경 의존 한 곳 제거

[실제 결과와 경계](cri-test-interpreter-v0707.md). CRI stdio 시험이 별도 작업트리의 `.venv`를 강제하지 않도록 현재 실행 인터프리터를 사용한다. 실제 ELF/journal·권한·회계·성공 기대값은 그대로이며 관련128건 통과·전체21492건 수집만이다. 원본 순서 진단48746은1160수집/call/종료·1159통과/환경 오류1로 종료했고 목표 factory/Finish는 정상이다. 실행기 마지막 항목 가정 오류는 별도 보존하고 종료된48746은 다시 실행하지 않는다. 실패-only 고정8회 진단도 모두 정상이며 원래 CRI 실패 원인은 미확정이다. 다음은 같은 원래 peer의 수신 중단·deadline/current/FD 정리를 분리 재현해 원인을 보정하는 것이다. 고정 소스 전수와 실제P1/P2/P3 종료 기준을 유지하며 선택 기능·긴 순서 반복·재설치·Unknown 우회를 추가하지 않는다.

## v0.706 이력 — 원전수 실패2 보존·보정 main 통합

검토와 커밋 후 재검토를 거쳐 **e4917da main 정상 fast-forward 통합 완료**다. branch/main source1711 SHA·이전 검증 원문과 보존45·SQL001..062/uv.lock을 대조했다. [실제 통합 기록](../evidence/v0706-main-integration-2026-10-17.json). 통합은 새 시험 통과·제품 배포가 아니며 CRI 원인 미확정/보정 source 전수 미실행·첫 배포판 미완료를 유지한다.

[실제 종료 대조](../evidence/integrated-regression-failure-audit-v0706-2026-10-17.json). 원래 main629/source1710 전수는 **21490 수집/21490 call 실행/21490 종료·21488 통과/2실패·오류/skip0**, 실제 coordinator exit1로 종료했다. 8개 worker와 raw collection/report/JUnit ID·source1710 전후SHA를 독립 대조했다. 긴 V4 두 항목도 재시작 없이 실제 통과했지만 보정 source의 새 통과나 성능 보장으로 소급하지 않는다. **종료된74763은 다시 poll/재시작하지 않는다.**

gRPC 종료 표현은 v705 TEST 보정·관련170건으로 확인했으나 보정 source 전수는 미실행이다. CRI line194 실패의 원인은 아직 미확정이며 v706 실패 계약 관련73건·추가 문맥 진단을 원래 실패 해결로 표시하지 않는다. [계약과 다음 개발/시험](installed-finish-uncertainty-v0706.md). 정확한39파일 순서는 원본629의 독립 작업트리/session48746에서 진단 중이고 main 소스를 읽는 전수와 분리한다.

통합된 보정 source1711은 기존 v706 관련 source와 같고 전체681파일 **21492개는 수집만·새 전수 실행/통과0**이다. 이번 통합 완료 기록은 문서만 변경했다. 원래 실패/과거 소스 통과·단독/진단 결과를 새 전수에 가산하지 않는다. SQL001..062/uv.lock·원본11/보존45·native·서명 원문/dump·oldGap/Unknown180을 보존하며 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 독립39파일 순서 진단의 실제 실패 위치로 CRI 원인을 보정한다. 현재 실패가 남은 동안 후보 승격이나 전수 반복을 하지 않는다. 그 뒤 고정 보정 source 새 전수→새 공식 offline 배포물/설치자 검토→같은 build의 독립 allocation/end/fence/전체 inventory/host FD-VMA·같은 실제 user GPU/S1/raw/archive/headACK/current·기존 중앙 비영 정산/다중노드→동일 설치P2/P3/RC다. 완료한 OS/설치 반복·Unknown 소급 해제0이다.

## v0.706 이력 — 설치된 Finish 불확실 오류 계약 검증

[계약·원인 미확정·LOCAL/실제 구분](installed-finish-uncertainty-v0706.md). 같은 설치 Go client→원래 owner/factory의 Finish ACK 손실·다른 요청 digest 거절을 신규2건으로 검증했다. 원래 node/journal·게시 원문/inode·시도1·native/GPU 실행0·같은 helper 재요청 거절을 확인했다. 일반 오류를 native 거절 확인으로 인정하지 않으며 기존 양성 시험의 기대값·생산/fixture/CLIENT·제한 시간·권한·회계 변경0이다.

최종 관련5파일 **73 수집/73 call 실행/73 종료/73 통과·신규2·실패/오류/skip0**, collection/report/JUnit exact·source1711 전후SHA/기존 v705 source1710 불변이다. 정적9개 관문·mypy680 오류0이며 새 전체681파일 **21492개는 수집만·전수 실행/통과0**이다. 단독2·관측 harness24·이전170·main 부분 통과를 합산하지 않는다.

main 원전수는 알려진 실패2건을 보존한 같은 실행이다. CRI의 원래 line194 실패 원인은 **미확정**이며 별도 정상 재현은 보정 증거가 아니다. 이번은 실패 계약 TEST 보강이지 원래 실패 해결이 아니다. main 소스/HEAD를 바꾸지 않으며 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 원래 전수 실제 종료·모든 실패 대조와 CRI 원인 보정→source reader 종료 뒤 branch 통합→고정 보정 source 새 전수다. 이어 새 공식 배포물·독립 allocation/end/fence/전체 inventory/host FD-VMA·같은 실제 user GPU/S1/raw/archive/headACK/current·기존 중앙 비영 정산/다중노드·동일 설치P2/P3/RC다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.705 이력 — deadline 취소 경합의 TEST 보정

[계약·진단/실제 구분](grpc-deadline-cancellation-oracle-v0705.md). 원래 main 전수에서 deadline 기대값 대신 CANCELLED/RST8이 나온 실패1건을 보존했다. 같은 원래 생산 소스의 별도12회 진단에서 두 표현을 모두 관측하고 전송 오류1회·loss latch·실행 open·효과/호출 증가0·재시도 거절을 확인했다. 고정 grpc-go1.78.0의 deadline RST_CANCEL 경로와 일치한다. TEST 두 함수만 두 종료 표현을 정확히 허용하고 먼저 안전 상태를 검증하도록 보정했다. 생산 코드·fixture/CLIENT·timeout·권한·회계 변경0이다.

최종 관련6파일 **170 수집/170 call 실행/170 종료/170 통과·신규0·실패/오류/skip0**, collection/report/JUnit exact·source1710 전후SHA/기존1708 불변·mypy680 포함 정적9개 관문 통과다. 전체680파일 **21490개는 수집만·보정 source 전수 실행/통과0**이다. 진단12와 원래 main 부분 통과는 가산하지 않는다. 원래 main의 실패1건 전수는 아직 실행 중이며 새 결과로 소급 통과 처리하지 않는다. 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/정산0·첫 배포판 미완료다.

12경로 최종 검토10개 관문·private116/이전138·176개 SHA·보존45개·생산/fixture/timeout 불변도 확인했다. 다음 **CI/P1-O3:** 원래 전수 실제 종료·실패 대조→main 통합→고정 보정 source 새 전수다. 이어 새 공식 배포물·설치자 검토, 같은 build의 독립 allocation/end/fence/전체 inventory/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·backup/restore·RPO/RTO·runbook·RC다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.704 이력 — 새 journal 단일 replay·main 통합

[구현·LOCAL/실제 구분](fresh-journal-single-replay-v0704.md). shared journal이 같은 새 원문을 두 번 replay하던 중복만 제거했다. 모든 호출의 새 원문 읽기·완전한 서명/한도/현재 binding 검사와 append의 기존 prospective 검증·SQL은 유지한다. 상태/권한 캐시·ELF 해시 생략·새 회계기0이다. 최종 관련17파일 **540 수집/540 call 실행/540 종료/540 통과·신규15·실패/오류/skip0**, 원래 collection/report/JUnit ID 일치다. 신규15의 수정 전13통과/2실패·보정 후15통과는 별도 기록하며 합산하지 않는다. source1710/기존1708 불변·mypy680 포함 정적14개 관문 통과다. 전체680파일21490개는 **수집만·새 소스 전수 실행/통과0**이다.

원래 e93 전수는 **21468 수집/call/종료·21466 통과/2실패·오류/skip0**으로 끝났다. 두 실패는 v703에서 보정한 패키지 경계·정확한 참조 목록이다. 원래 긴 V4 항목도 재시작 없이 통과했으나 새 소스 통과/성능 보장으로 소급하지 않는다. 별도 한도 진단·현재성을 no-op으로 바꾼 합성 호출 모델의 수용 채택0이다. 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/실제 정산0·첫 배포판 미완료다.

검토10개 관문·커밋 후 재검토를 거쳐 **b935c2f main 통합 완료**다. 통합 source1710과 검증 branch SHA·private176/이전138·SQL001..062/uv.lock/보존45개를 대조했다. 문서 작성 시점 새 전수 통과0이며, 준비된 원래677파일 순서+신규3파일/22건의 새 전수를 별도로 실행한다. 이전 관련/원전수 통과를 가져오지 않는다.

다음 **CI/P1-O3:** 고정 보정 소스21490건 전수다. 이어 같은 build의 독립 allocation/end/fence/전체 inventory/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·backup/restore·RPO/RTO·runbook·RC다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.703 이력 — 영수증 포트·참조 목록

[구현·LOCAL/실제 구분](settlement-receipt-port-v0703.md). 애플리케이션의 DB 직접 참조를 기존 repository 포트로 옮기고 같은 UoW 연결의 원래 중앙 reconciler를 재사용했다. 검토된 직접 참조 TEST 목록은 정확한 상대경로3개만 가산해7→10으로 갱신했으며 scanner/CVE·권위 판정은 변경하지 않았다. 같은 Git 저장소의 분리 작업트리에서 관련16파일 **360 수집/360 call 실행/360 종료/360 통과·신규7·실패/오류/skip0**, source1709 전후SHA/기존1703 불변·mypy680 포함14 gate 통과다. 새 전체679파일 **21475개는 수집만·새 소스 전수 실행/통과0**이다. 원래 main의 source1707/HEAD/깨끗한 상태와 진행 중 전수는 별도로 보존하며 통합은 종료 대조 후다. 환경 오류 시도·private 후보·이전 소스 통과는 합산하지 않는다. 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/실제 정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 원래 전수의 실제 종료·모든 실패를 대조한 뒤 수정 branch를 통합하고 고정 보정 소스의 전수를 새로 실행한다. 이어 같은 실제 user GPU/독립 allocation·end·fence·전체 inventory·host FD-VMA/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3/RC다. OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.702 이력 — bootstrap 제어 예외 보존·전수 대기

[구현·LOCAL/실제 구분](bootstrap-control-flow-v0702.md). CPU 서비스 생성자가 원래 정리 후 KeyboardInterrupt/SystemExit까지 일반 bootstrap 거절로 감싸던 경로를 보정했다. 기존 creator lease처럼 제어 예외는 같은 객체로 전파하고 일반 오류 비공개 처리·현재 권한·CAS·원래 close/drain·소비 lease는 유지한다. 실제 고정 source 관련10파일 **327 수집/327 call 실행/327 통과·신규6·실패/오류/skip0**, 원래 collection/report/JUnit ID 일치·source1707 전후SHA/기존1705 불변·mypy680 포함14 gate 통과다. 이전 source 순서 재현273통과·분리 후보6통과는 합산하지 않는다. 최신 전체677파일 **21468개는 수집만·전수 실행/통과0**이다. 원래 CPU publication 거절과 과거 RPC bootstrap 실패의 역사적 원인은 미확정이다. 제품690/마지막 수용694·새 배포/GPU/정산0·후보697 철회·첫 배포판 미완료를 유지한다.

다음 **CI/P1-O3:** 커밋 고정 source21468건을 새로 전수 실행하고 원래 CPU publication/bootstrap 거절의 문맥·단계 증거를 대조한다. 관측 만료만으로 재시작하거나 부분 통과로 후보를 승격하지 않는다. 대기 중인 전달 범위와 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3/RC가 남는다. OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.701 이력 — 타입 계약·재생 보정, 전수 미통과

[구현·LOCAL/실제 구분](type-contract-replay-repair-v0701.md). 전체 타입 오류178건/29파일을 기존 범위·억제 변경 없이 보정했다. 원래23프로파일188 BPF 출력·8개 MRO/메서드 소유자를31개 시험으로 고정했다. TEST FD 번호 재사용·CLI 정책 시계와 V5/V6 두 번째 서명 관측의 graph 참조 누락을 보정했다. 최종 관련10선택 **244 수집/244 call 실행/244 통과·신규37·실패/오류/skip0**, source1706 전후SHA/기존1672 불변·mypy680 포함14 gate 통과다. 최신 전체676파일 **21462개는 수집만·전수 실행/통과0**이다. 이전 전수는21456 수집/16969통과/3실패, 다음 전수는21460 수집/6653통과/3실패에서 중단했다. CPU metadata/서비스 bootstrap 거절은 원인 미확정이며 단일·파일·16회 반복 통과가 원본 실패를 대신하지 않는다. 실제 제품690/수용694·새 배포/GPU/정산0·후보697 철회 유지·첫 배포판 미완료다.

다음 **CI/P1-O3:** 원래 CPU metadata/서비스 bootstrap 거절의 순서·문맥/단계 진단과 원인 보정→고정 source 전수 완주를 우선한다. 전수 통과 전 새 후보를 승격하지 않는다. 대기 중인 전달 범위와 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 사용자 여정/복구→P3/RC가 남는다. 완료한 OS/설치를 반복하거나 oldGap/Unknown을 소급 해제하지 않는다.

## v0.700 이력 — 실제 original OCI wire 호출 계약 보정

[구현·LOCAL/실제 구분](original-oci-real-wire-contract-v0700.md). 전체 CI 점검에서 실제 GPU pre-store OCI 호출의 keyword-only sandbox_id/원래 정책 누락과 CPU 공통 메서드 서명 불일치를 확인해 보정했다. 느슨한 binder 대역을 실제 CRI wire 검증으로 교체하고 CPU GPU-only 입력·현재 wire/재전송·실패 latch 거절을 유지했다. 관련126파일 **4956 수집/4956 통과/0 skip·실패/오류0·신규21**·8개 비중복 shard·source1705 전후SHA/기존1698 불변이다. 전수 pytest는0이며 전체 mypy는180/31파일→178/29파일로 여전히 실패한다. 기존 후보697은 알려진 결함으로 승격 보류·설치자 허용 철회·원문 산출물 보존이며 재빌드0이다. 실제 제품690/마지막 수용694·새 actual GPU/배포/정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 남은29파일178건의 타입 계약을 검사 범위/오류 억제 변경 없이 한 묶음으로 보정하고 고정 source 전수 회귀를 수행한다. 이후 새 보정 후보를 준비한다. 후보697을 보정된 것처럼 재표기하거나 승격하지 않는다. 대기 중인 전달 범위 응답과 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3/RC가 남는다. 완료한 OS/설치 반복·부분 metadata 권위 승격·과거 Gap/Unknown 소급 해제0이다.

## v0.699 이력 — V6 후보 release-only 설치자 LOCAL 준비

[구현·LOCAL/실제 구분](v6-release-installer-readiness-v0699.md). 공식 release-only CAS 설치자의 닫힌 목록에 검토된 후보697 한 개만 추가했다. 응답 유실·재시작/멱등성·same-schema/archive/non-release 보존·마지막 target 경쟁·쓰기 사이 권한/boot/namespace 상실 및 미검토696/698/개행 거절을 검증했다. 관련14파일 **643 수집/643 실행/643 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1704 전후SHA 일치/기존1702 불변·전체0이다. 기존 후보697의 payload756/ARM 전체 입력과 v698 private91 SHA가 일치해 재빌드0이다. LOCAL/TEST이며 실제 제품690/마지막 수용694·공급/배포/host/GPU/정산0·첫 배포판 미완료다.

다음 **P1-O3/R2:** 대기 중인 데이터 전달 범위 응답을 확인하고 같은 build의 exporter/peer 마지막 참조·전역 core hook 영향을 검증한다. 준비된 공식 V6 후보와 새 불변 ARM 설치를 같은 원래 capture에 연결하며 설치만 반복하지 않는다. 전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 metadata 권위 승격·과거 Gap/Unknown 소급 해제0이다.

## v0.698 이력 — 통합 V6 offline 후보·ARM capsule LOCAL 준비

[구현·LOCAL/실제 구분](v6-offline-candidate-inputs-v0698.md). 고정 sourcee1bcd81의 통합 V6를 wheel7·새 image697/비특권 RO CPU·756-payload ARM native3/v6 capsule에 묶어 검증했다. import39/CLI27/의존31·source1704 SHA·도구161/upstream1409·기존6이미지/host 설치물을 보존했다. 이번은 문서만 변경·신규 pytest/전체0이며 v697 관련3865 고유 항목 통과·신규/확장75는 참조만 한다. 실제 제품690/마지막 수용694·ARM 실행/host 설치/재배포/새 hook/GPU/정산0이다. 데이터 전달 미응답·ALL/RM USER 및 부분 metadata 반환 거절·oldGap/Unknown180 보존·첫 배포판 미완료다.

다음 **P1-O3/R2:** 대기 중인 데이터 전달 범위를 해결한 뒤 같은 build의 exporter/peer 마지막 참조와 전역 core hook 영향을 검증하고, 준비된 공식 V6 image/39-module 새 불변 설치물을 같은 원래 capture에 연결한다. 설치만 반복하지 않는다. preexisting/pool/deferred/firmware·전체 inventory/독립 end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/빌드 반복·과거 Gap/Unknown 소급 해제0이다.

## v0.697 이력 — exporter 원래 capture·S1·128pin 복구

[구현·LOCAL/실제 구분](exporter-original-capture-v0697.md). exporter 관측을 명시적 V6의 원래 grant 전 capture·5-port actor·서명 S1·128개 원래 pin·keyless RO 복구에 연결했다. V5 import→SGT→DMA는 재사용하고 별도 RM_exports/4hook만 추가한다. 공개 ABI/ops의 예약 전 RO preflight와 실제 시작 재검사를 유지하며, raw native state와 보고 메서드를 분리했다. 공식 fresh-install import는37→39이다. 관련 **3865 고유 항목 수집/실행/최종 통과·신규·확장75**·실패/오류/skip0·collection/JUnit exact다. 초기10shard의 TEST 기대값1 보정 뒤 해당 파일·공유 fixture 소비 파일33개를 재검증해 대체했다. 보정 source1704 전후SHA/다른1703 불변·기존1683 불변이며 초기 실패/반복·예비 결과는 합산하지 않는다. 이번은 LOCAL/TEST이며 새 실제 hook/GPU/원문 공급/정산0·제품 마지막 image690/수용694·전체 회귀0·첫 배포판 미완료다.

다음 **P1-O3/R2:** 기존 데이터 전달 범위의 미응답 확인 후 같은 build의 exporter/peer 마지막 참조·전역 core hook 영향을 공식 V6/39-module 설치물의 원래 capture와 함께 실제 검증한다. preexisting/pool/deferred/firmware·전체 inventory/독립 end/fence/host FD-VMA→같은 실제 사용자 GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 metadata 권위 승격·완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.696 이력 — 원래 exporter-private 세대·양성 파괴 관측

[구현·LOCAL/실제 구분](export-private-generation-v0696.md). 원래 NVIDIA exporter의 공개 ops/priv 신원과 성공 생성→같은 세대 kfree 복귀를 연결하는 명시적 관측을 구현했다. callback 조기 복귀·FD/프로세스 종료는 해제로 세지 않는다. 기존 세대 CAS/불변 이력/owned FD를 재사용하고 V1~V5·ALL/RM USER 거절·S1/중앙 회계를 보존한다. 실제 Spark 공개 BTF와 bpftool 선언의56/16/48 배치를 대조했으며, 새 hook/GPU/S1/물리 반환/정산 수용은0이다. 관련 **3585 수집/3585 실행/3585 통과·신규150**·8개 비중복 shard·collection/JUnit exact다. TEST fixture 보정 뒤 core2818 재검증/다른1701 SHA 불변·최종 source1702 전후SHA 일치/기존1692 불변·전체0이다. 예비 실패/통과·계획 중단한 단일 capture는 합산하지 않는다. 실제 제품 image690/마지막 수용694와 구분하며 첫 배포판 미완료다.

다음 **P1-O3/R2:** 같은 build의 exporter 양성 파괴·peer 참조와 전역 kfree 관측 영향을 검증하고, 적격 보정 묶음으로 원래 grant 전 capture/actor/S1/pin 복구를 연결한다. preexisting/pool/deferred/firmware·지원 전체 inventory/독립 end/fence/host FD-VMA→같은 실제 사용자 GPU/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 관측의 반환 권위 승격·완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.695 이력 — 원래 live anchor/member 종료 경쟁 보강

[구현·LOCAL/실제 구분](original-anchor-member-end-v0695.md). 원래 live end의 `/proc` 1회 열거가 늦은 fork/exit 자식을 놓칠 수 있음을 재현하고, 같은 원래 cgroup FD/pidfd에서 anchor 단독·자식 subtree의 양성 empty를 host FD/VMA census 전후 확인하도록 보강했다. retired end·wire·중앙 usage/release/원장/Credit·ALL/RM USER 거절은 그대로다. 관련13파일 **527 수집/527 실행/527 통과·신규56**·경고3·실패/오류/skip0·collection/JUnit exact·source1698 전후SHA 일치/기존1694 불변·전체0이다. 예비 재현/TEST mode 오류·좁은114 통과는 합산하지 않는다. LOCAL/TEST 증거이며 새 actual host/GPU/배포/정산0·제품 마지막 실제 image690/v694·Unknown/oldGap 보존이다. 첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원 driver 전체 inventory·독립 end/fence/host FD-VMA의 적격 경로를 검증하고, 보정 묶음이 고정된 뒤 공식 offline 설치물/같은 실제 사용자 GPU·S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit을 수용한다. ALL 미지원·RM USER-only 거절을 부분 관측으로 우회하지 않는다. 이어 지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/V5 설치/owner 상실 반복·중복 회계기·oldGap/Unknown 소급 해제0이다.

## v0.694 이력 — 공식 V5 원래 pin·owner 상실·SGT/DMA 관측

[설계·실제/LOCAL 구분](installed-v5-owner-loss-acceptance-v0694.md). 설치된 공식 V5에서 원래115 pin/38hook/153trace FD를 생성하고 owner의 실제 pidfd 종료 뒤 같은 영수증을 RO 복구했다. 자기16KiB NO_MAP/import의 원래 SGT→DMA 사슬을 관측했으며 최종 미연결 DMA0/SGT0·양성 완결 import/SGT/DMA 사슬1이다. 명시적115pin 종료·자기230이름 부재·원래 Pod/정책 UID 정리·기존 capsule21/source196 SHA·제품690 Ready4/사용자 TLS/Unknown180을 확인했다. 관련11파일 **430 수집/430 실행/430 통과·신규0**·경고2·source1697 불변·전체0이다. 이번 관측을 과거 V4 입력의 소급 증명이나 전체 반환/사용자 S1/비영 정산 권위로 삼지 않는다. 첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원 driver의 전체 inventory와 독립 end/fence/전체 host FD-VMA 실행 가능성을 검증하고, 이번 V5 사슬을 포함한 exporter-peer/preexisting/pool/deferred/firmware 범위를 기존 physical fact issuer에 적격화한다. ALL-driver 미지원·RM USER-only 거절을 부분 typed metadata로 우회하지 않는다. 같은 실제 user GPU/raw/archive/headACK→기존 중앙 비영 usage/원장/Credit·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/설치/단순 owner 상실 반복·새 회계기·oldGap/Unknown 소급 해제0이다.

## v0.693 이력 — ARM offline 설치·공식 V5 import 수용

[설계·실제/LOCAL 구분](arm-offline-v5-host-acceptance-v0693.md). 준비된754-payload V5 ARM capsule을 Spark의 새 불변 prefix에 공식 offline 설치하고 dependency31/CLI27/원래 pause archive·핵심 import37 SHA·V5 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID 정리·후속 부재 확인 후 원래 RO helper에서 같은 설치를 재검증했다. 기존 prefix20/source196 SHA·제품690 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap을 보존했다. 제품/설치자/시험 코드 변경0·관련8파일 **350 수집/350 실행/350 통과·신규0**·경고2·실패/오류/skip0·source1697 전후SHA 일치/전체0이다. observer/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V5의 원래 actual capture/115pin/owner 상실·DMA 입력 출처를 fresh build/target/current 권한·hook/map/pin/FD 영향 대조 후 검증하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 원래 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 V5 설치/OS·불필요한 source 등록 반복과 oldGap/Unknown 소급 해제0이다.

## v0.692 이력 — V5 후보 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](v5-candidate-pilot-acceptance-v0692.md). 고정 제품 source75d4796/image690을 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import37 SHA·사용자 API TLS GET·멱등 재검증을 수용했다. 개발692는 검토된690 literal/관련 시험만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인·원래 서버 exit0/listener 종료이며 이미지/원문은 보존한다. 관련14파일 **619 수집/619 실행/619 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1697 전후SHA 일치/기존1695 불변·전체0이다. ARM V5 capsule은 LOCAL 준비만·host 설치/actual V5 hooks/GPU/비영 정산0이다. Unknown180/예약/Credit·oldGap/RM USER 및 V5 metadata-only 반환 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 준비된 V5 ARM capsule을 fresh 동일 범위 대조 후 새 불변 prefix에 공식 설치/import37하고 원래 actual V5/pin115/owner 상실·DMA 입력 출처·exporter-peer/preexisting/pool/deferred/firmware·current/end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한690 공급/OS·구 prefix 덮어쓰기·과거 Gap/Unknown 소급 해제0이다.

## v0.691 이력 — 통합 V5 offline 후보·ARM capsule LOCAL 준비

[구현·LOCAL/실제 구분](v5-offline-candidate-inputs-v0691.md). 고정 source75d4796의 통합 V5를 wheel7·새 image690/비특권 RO CPU·754-payload ARM native3/v6 capsule에 묶어 검증했다. import37/CLI27/의존31·source1697 SHA·도구161/upstream1409·이전5이미지/기존 설치물을 보존했다. 이번은 문서만 변경·신규 pytest/전체0이며 v690의 관련1925 수집/실행/통과를 새 실행으로 합산하지 않는다. 실제 제품684/마지막 수용688·ARM 실행/host 설치/재배포/observer/GPU/정산0이다. oldGap/Unknown180/예약/Credit·RM USER 및 V5 metadata-only 반환 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** image690를 기존 release-only CAS 설치자에서 검토하고 fresh 동일 target/권한/영향을 기존 승인과 대조해 공식 공급·import·같은 설치 CPU 기동·새 불변 ARM prefix import를 수용한다. 이어 원래 actual V5/pin115/owner 상실·DMA 입력 출처·exporter-peer/preexisting/pool/deferred/firmware·원래 current/end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/독립 SGT 재포장·구 prefix 덮어쓰기·과거 Gap 소급0이다.

## v0.690 이력 — 원래 import→SGT→DMA capture·복구

[구현·LOCAL/실제 경계](original-import-sgt-dma-capture-v0690.md). 전향적 SGT backing 세대를 DMA 진입/복귀에 연결하고 명시적 V5의 원래 capture·actor·signed S1·115pin/RO owner 상실 복구를 구현했다. 모호성·재사용/늦은 연결·부분 시작/pin/Ready 응답 유실·권한/이력 경쟁·재시작을 거절한다. 기존 V1~V4/bytecode16·중앙 경로 보존·공식 import closure33→37이다. 관련32파일 **1925 수집/1925 실행/1925 통과·신규175**·4 shard 경고 총8회·실패/오류/skip0·collection/JUnit exact다. TEST2 보정 뒤 core1799 재검증/이전 core는 미합산·생산 포함 나머지1695 불변·기준1676 불변·전체0이다. 실제 kernel/GPU·설치/재배포·중앙 정산0·제품684/마지막 실제 수용688이며 첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 통합 V5의 고정 source로 공식 후보·전체 ARM capsule을 준비하고 fresh 지원 build/target/current 권한·증가분(hook4/map5/pin13/FD17)을 기존 승인과 대조한다. 같은 새 불변 설치의 import37·원래 actual V5/pin115/owner 상실·양성 세대 사슬로 DMA 입력1의 출처를 판별한다. exporter-peer/preexisting/pool/deferred/firmware·원래 current/end/fence/전체 host FD-VMA 적격화→같은 실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/설치 반복·부분 metadata 권위 승격·oldGap/Unknown 소급 해제0이다.

## v0.689 이력 — 원래 import→SGT 등록 세대 연결

[구현·LOCAL/실제 경계](original-import-sgt-registration-v0689.md). 고정 NVIDIA580.178.04 공식 archive/file4를 대조하고, 공개 nv_register_sgt/nv_unregister_sgt의 원래 import→등록 신원을 세대 CAS·보존 history·양성 해제로 연결했다. 진입 import stamp의 복귀 재검사·미관측/늦은 주소 연결 거절·partial native 정리·sticky 관측 실패를 구현했다. 기존 V4 resource bytecode12/wire·중앙 경로 보존, 새 경로의 실제 kernel/GPU·설치·S1/pin 통합0이다. 관련23파일 **1501 수집/1501 실행/1501 통과·신규137**·경고2·당시 source1692 전후SHA 일치다. 새 TEST만 서식 변경 후 AST동일/나머지1691 SHA불변·137 수집/실행/통과를 별도 재검증했으며 두 실행을 합산하지 않는다. 기존1684 불변·전체0이다. 실제 제품684/마지막 수용688이며 DMA 입력1의 실제 원인·전체 반환/정산·첫 배포판은 미완료다.

다음 **P1-O3/R2:** 원래 import→SGT→DMA 전체 사슬의 전향적 backing 세대·모호성/해제/재사용 경쟁을 구현하고 새 명시적 capture/actor/pin/RO-owner-loss profile에 묶는다. 통합 후 같은 지원 build의 실제 원래 관측으로 DMA 입력1 출처를 판별한다. 독립 SGT만 재포장/재배포하지 않는다. exporter-peer/preexisting/pool/deferred/firmware·current/end/fence/전체 host FD-VMA 적격화→같은 실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드/ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.688 이력 — 공식 V4 원래 pin·owner 상실 복구 수용

[설계·실제/LOCAL 구분](installed-v4-owner-loss-acceptance-v0688.md). 설치된 공식 V4에서 원래102 pin을 생성하고 owner의 실제 pidfd 종료 뒤 같은 영수증을 RO 복구했다. 자기16KiB NO_MAP/import 참조 유지→양성 page free1/DMA unmap2/import release1과 OS154/RW2 종료·오류0을 관측했다. 명시적102pin 종료·자기204이름 부재·원래 Pod/정책 UID 정리·기존 capsule20/source196 SHA·제품684 Ready4/사용자 TLS/Unknown180을 확인했다. 관련7파일 **118 수집/118 실행/118 통과·신규0**·경고2·source1689 불변·전체0이다. DMA 입력1 미연결·전체 반환/실제 사용자 S1/중앙 비영 정산은 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 V4에 남은 미연결 DMA 입력1의 원래 import/backing 출처와 exporter-peer/preexisting/pool/deferred 범위를 규명하고 세대·실패/경쟁/재시작 시험으로 보강한다. 같은 원래 current/end/fence/전체 host FD-VMA와 적격화한 뒤 실제 user GPU/raw/archive/headACK→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수로 진행한다. 완료한 OS/설치/단순 owner 상실 반복·균형 counter의 반환 권위 승격·oldGap/Unknown 소급 해제0이다.

## v0.687 이력 — 보정 ARM offline 설치·공식 V4 import 수용

[설계·실제/LOCAL 구분](corrected-arm-offline-v4-host-acceptance-v0687.md). 준비된750-payload V4 ARM capsule을 Spark의 새 불변 prefix에 공식 offline 설치하고 dependency31/CLI27/원래 pause archive·핵심 import33 SHA·V4 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID 정리·후속 부재 확인 후 원래 RO helper에서 같은 설치를 재검증했다. 기존 prefix19/source196 SHA·제품684 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap을 보존했다. 제품/설치자/시험 코드 변경0·관련8파일 **322 수집/322 실행/322 통과·신규0**·경고2·실패/오류/skip0·source1689 전후SHA 일치/전체0이다. observer/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V4의 원래 actual capture/pin/owner 상실을 fresh build/target/current 권한·hook/map/pin/FD 영향 대조 후 검증하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 원래 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 V4 설치/OS·불필요한 source 등록 반복과 oldGap/Unknown 소급 해제0이다.

## v0.686 이력 — V4 후보 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](corrected-v4-candidate-pilot-acceptance-v0686.md). 고정 제품 sourcef42659a/image684을 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import33 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발686는 검토된684 literal/관련 시험만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인, 원래 서버 exit0/listener 종료·이미지/원문 보존이다. 관련14파일 **581 수집/581 실행/581 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1689 전후SHA 일치/기존1687 불변·전체0이다. 보정 ARM V4 capsule은 LOCAL 준비만 완료·host 설치/GPU0이다. Unknown180/예약/Credit·oldGap/RM USER-only release 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 준비된 V4 ARM capsule을 fresh 동일 범위 대조 후 새 불변 prefix에 공식 설치/import하고, 원래 V4 actual capture/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한684 공급/OS·자기 컴포넌트 실험 반복과 oldGap/Unknown 소급 해제0이다.

## v0.685 이력 — 콜백 보정 V4 offline 후보 준비

[구현·LOCAL/실제 구분](corrected-v4-offline-candidate-inputs-v0685.md). 고정 source f42659a의 콜백 보정을 새 wheel7·image684/RO CPU·전체750-payload ARM native3/v6 capsule에 묶어 검증했다. import33/CLI27/의존31·source1689 SHA·도구161/upstream1409·기존350/657/675/680 이미지·원문을 보존했다. 이번은 문서만 변경·신규 pytest/전체0이며 같은 source의 v684 관련631 수집/실행/통과를 새 실행으로 합산하지 않는다. 실제 제품은680/마지막 ARM 설치v683·보정의 host 설치/재배포/observer/GPU/정산0이다. oldGap/Unknown180/예약/Credit·RM USER-only 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 보정 image684를 기존 release-only CAS 설치자에서 검토하고 같은 승인 범위의 fresh 권한/target 대조 후 공식 공급·import/CPU 기동·새 불변 ARM prefix 설치/import를 수용한다. 이어 실제 V4 선언/pin102/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA→같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/펌웨어·구 capsule 재설치/덮어쓰기·개인 overlay·과거 Gap 소급0이다.

## v0.684 이력 — V4 선언 거절·소유 callback 결함 보정

[설계·실제/LOCAL 구분](v4-owned-generation-callback-fix-v0684.md). 실제 설치 V4 actor가 start 뒤 pin 선언에서 거절되어 원래 선언/known pin·GPU 작업은0이었다. 원래 exec terminal1과 자기 pin204이름 부재·원래 Pod/정책 UID 정리·mount/기존 prefix18/source196 보존을 확인했다. 생산 세대 pack에 없는 current를 TEST 대역만 제공한 결함을 native 계약으로 재현하고 OS/RW 소유 trace callback 대조로 수정했다. 제품은 아직 sourcecf9b2d3/image680이며 보정의 실제 재배포/102pin·owner 상실 수용은0이다. 관련16파일 **631 수집/631 실행/631 통과·신규6**·경고2·실패/오류/skip0·source1689 전후SHA 일치/기존1684 불변·전체0이다. 이전 중단/예비 결과는 합산하지 않는다. 제품680 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap/RM USER-only 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 보정 source를 고정해 공식 후보/전체 ARM capsule을 공급하고 같은 승인 범위에서 실제 V4 선언·pin/owner 상실을 다시 검증한다. 구 설치물 덮어쓰기/개인 overlay·과거 Gap 소급0이다. shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA→같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다.

## v0.683 이력 — ARM offline 설치·공식 V4 import 수용

[설계·실제/LOCAL 구분](arm-offline-v4-host-acceptance-v0683.md). 준비된750-payload V4 ARM capsule을 Spark의 새 불변 prefix에 공식 offline 설치하고 dependency31/CLI27/원래 pause archive·핵심 import33 SHA·V4 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID 정리·후속 부재 확인 후 원래 RO helper에서 같은 설치를 재검증했다. 기존 prefix18/source196 SHA·제품680 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap을 보존했다. 제품/설치자/시험 코드 변경0·관련8파일 **322 수집/322 실행/322 통과·신규0**·경고2·실패/오류/skip0·source1689 전후SHA 일치/전체0이다. observer/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V4의 원래 actual capture/pin/owner 상실을 fresh build/target/current 권한·hook/map/pin/FD 영향 대조 후 검증하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 원래 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 V4 설치/OS·불필요한 source 등록 반복과 oldGap/Unknown 소급 해제0이다.

## v0.682 이력 — V4 후보 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](v4-candidate-pilot-acceptance-v0682.md). 고정 제품 sourcecf9b2d3/image680을 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import33 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발682는 검토된680 literal/관련 시험만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인, 원래 서버 exit0/listener 종료·이미지/원문 보존이다. 관련14파일 **571 수집/571 실행/571 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1689 전후SHA 일치/기존1687 불변·전체0이다. ARM V4 capsule은 LOCAL 준비만 완료·host 설치/GPU0이다. Unknown180/예약/Credit·oldGap/RM USER-only release 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 준비된 V4 ARM capsule을 fresh 동일 범위 대조 후 새 불변 prefix에 공식 설치/import하고, 원래 V4 actual capture/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한680 공급/OS·자기 컴포넌트 실험 반복과 oldGap/Unknown 소급 해제0이다.

## v0.681 이력 — V4 offline 후보·ARM capsule LOCAL 준비

[구현·LOCAL/실제 경계](v4-offline-candidate-inputs-v0681.md). 고정 source cf9b2d3의 wheel7·잠금 의존31·payload750/import33/CLI27을 새 offline AMD image680/비특권 RO CPU smoke로 검증했다. 같은 전체 payload750의 ARM native3·v6 capsule을 새 `/tmp` stage에서 검증했고 기존 도구161/upstream1409·base/657/675·prefix/원문을 보존했다. ARM 실행/host 설치/cluster·DB/observer/GPU/정산0·실제 제품675 마지막 수용v678이다. 이번 repo는 문서만 변경·신규 pytest/전체0이며 기존 동일 runtime source1689 SHA의 v680 관련1151 수집/실행/통과는 새 실행으로 합산하지 않는다. oldGap/Unknown180·Credit/예약·RM USER-only release 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 검토된680 release literal/현재 권한·같은 target를 기존 승인과 대조해 공식 공급/import·같은 설치 CPU 기동·새 불변 ARM prefix import를 수용하고, 원래 V4 실제 attach/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·복구/RPO·RTO/runbook/RC·고정 source 전수다. 로컬 포장 성공을 권위로 올리거나 완료한675/OS/빌드를 반복하지 않는다.

## v0.680 이력 — 원래 typed 자원 capture·signed S1·pin 복구

[구현·LOCAL/실제 경계](original-resource-capture-recovery-v0680.md). 명시적 V4에만 page/contiguous/DMA/import graph를 grant 전 원래 capture·actor·signed S1·pin102/RO owner 상실 복구에 연결했다. live/RO 공통 decoder와 두 전체 이력 대조·현재 권한·원래 object/zero-miss를 유지한다. partial attach·Ready/부분 pin 응답 유실·동시 호출·private 이력 경쟁·재시작을 검증했으며 새 observer 재기동/과거 Gap 소급0이다. 기존 V1~V3/bytecode·중앙 usage/release/원장/Credit·RM USER-only release 거절은 보존한다. 관련28파일 **1151 수집/1151 실행/1151 통과·신규131**, 경고2·실패/오류/skip0·source1689 전후SHA 일치/기존1666 불변·전체0이다. 예비 오류/실패는 최종에 합산하지 않는다. 실제 observer/GPU/원격host/운영DB 접근·재배포0·cluster GET-only에서 원래 UID/boot·Spark Ready·제품runtime4 Ready/image675 확인이다. 제품 마지막 실제 수용v678·Unknown180/oldGap 변경0·첫 배포판 미완료다.

다음 **P1-O3/R2:** V4 import33의 새 공식 후보·ARM capsule과 원래 V4의 실제 supported-build attachment/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 end/fence/전체 host FD-VMA와 함께 적격화한다. 이어 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·복구/RPO·RTO/runbook/RC·고정 source 전수다. 부분 graph를 반환 권위로 올리거나 완료한 OS/capsule/source 등록을 반복하지 않는다.

## v0.679 이력 — typed page/DMA/import 세대 보존·전향적 graph

[구현·LOCAL/실제 경계](typed-resource-generation-graph-v0679.md). system/contiguous page·DMA map·DMA-BUF import의 성공 publication/양성 free 복귀를 세대 CAS·보존 이력으로 묶었다. DMA backing은 map 진입 당시 종류/세대만 고정하고 복귀에 재검사해 늦은 주소 연결·재사용 혼동을 차단한다. 부분 setup 실패는 원래 FD를 정리하고, owner·scope·map·16hook 관측 실패는 sticky 거절하며 원래 owner의 명시적 close까지 FD를 보존한다. 재시작/재채택0이다. 기존56 bytecode·V1/V2/V3 S1·중앙 usage/release/원장/Credit·RM USER-only release 거절을 유지한다. 관련27파일 **1623 수집/1623 실행/1623 통과·신규265**, 경고2·실패/오류/skip0·source1679 전후SHA 일치/기존1675 불변·전체0이다. 예비 sandbox270 setup error는 최종에 합산하지 않는다. 실제 observer/GPU/원격host/cluster/운영DB 접근·재배포0·제품675 마지막 실제 수용v678·Unknown180/oldGap 변경0·첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 전향적 typed graph를 원래 grant 전 capture·actor·signed S1·pin/owner 상실 복구에 연결하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성과 원래 end/fence/전체 host FD-VMA를 검증한다. 이어 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수다. 부분 graph를 반환 권위로 올리거나 완료한 OS/capsule/source 등록을 반복하지 않는다.

## v0.678 이력 — 새boot/V3 source binding CAS·세대 회수 수용

[설계·실제/LOCAL 구분](current-boot-v3-source-binding-v0678.md). 같은 Spark source ID4개/principal/device/project를 유지해 새boot·745-payload manifest binding을 기존 중앙 CAS2→3으로 갱신했다. 공식 material/v2 prepare→register/exact replay→빈 FIRST outbox를 사용하고, 정리 후 원래 RO helper에서 current4·중앙 session/raw/ACK0·직전 epoch 자격4개의401·원래168파일 SHA/새28파일을 확인했다. 기존 공개 CA 재사용·관리자 자격은 격리 Pod emptyDir에만 전달·원래 UID 정리/부재 확인이다. 제품675 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap 유지다. 관련7파일 **440 수집/440 실행/440 통과·신규4**·경고2·실패/오류/skip0·source1676 전후SHA 일치/기존1675 불변·전체0이다. 등록/빈 outbox는 GPU·fence/물리 반환·정산 권위가 아니다. RM USER-only release 거절은 유지하며 첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원 target의 shared/import/export/preexisting/pool/deferred/DMA 완전성을 원래 end/fence/완전 host FD-VMA와 묶어 적격 반환 producer를 통합·검증한다. RM 부분 목록·V3 import/등록/균형 counter를 반환 권위로 승격하지 않는다. 이어 같은 실제 사용자 GPU/S1/current/raw/archive/headACK→기존 중앙 비영 정산·지원 다중노드 학습·추론/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수다. 필요 없는 capsule/binding 반복과 oldGap/Unknown 소급 해제0이다.

## v0.677 이력 — ARM offline 설치·공식 V3 import 수용

[설계·실제/LOCAL 구분](arm-offline-v3-host-acceptance-v0677.md). 준비된745-payload ARM capsule을 Spark의 새 불변 prefix에 공식 설치하고, dependency31/CLI27/원래 image·핵심 import28 SHA·V3 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID로 정리하고 원래 RO helper에서 같은 설치를 다시 열어 검증했다. 기존 prefix17/source168·제품675 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap 보존이다. 기록 파일 이름 충돌 뒤 설치 재실행 없이 완전 readback으로 결과를 확인했다. 개발677은 오래된 AST 동일성 시험을 보정하고 원래 검사 보존의 가산 검증1개를 추가했다. 관련7파일 **286 수집/286 실행/286 통과·신규1**, 경고2·실패/오류/skip0·source1676 전후SHA 일치/기존1675 불변·전체0이다. daemon 시작/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V3 profile을 fresh node/source binding·원래 실행 권한과 연결해 같은 실제 사용자 GPU/S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 완료한 capsule 재설치·자기 컴포넌트 반복·oldGap/Unknown 소급 해제0이다. 지원 다중노드 학습·추론/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수로 이어간다.

## v0.676 이력 — 후보675 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](runtime-candidate-pilot-acceptance-v0676.md). 고정 제품 source8d66ad3/image675를 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고, 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import28 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발676은 설치자 allowlist/TEST만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인, 이미지/원문은 보존했다. 관련13파일 **525 수집/525 실행/525 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1676 전후SHA 일치/기존1674 불변·전체 회귀0이다. ARM native3/745-payload capsule은 LOCAL 준비만 완료·host 설치/GPU0이다. Unknown180/예약/Credit·oldGap 유지·첫 배포판 미완료다.

진단 glob 실수로 임시 artifact 전송 bearer의 Secret 원문이 도구 출력에 포함됐다. 원래 서버 exit0·listener 종료·원래 Secret UID 정리/부재를 확인했고 해당 bearer/서버 재사용0이다. 제품/OIDC/Rancher 자격과 별개이며 비밀 값은 문서·Git에 기록하지 않는다.

다음 **P1-O3/R2:** 준비된 ARM capsule을 새 불변 prefix로 설치/import 검증한 뒤 공식 V3 profile·같은 실제 사용자 GPU/S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 완료한675 공급·자기 컴포넌트 실험 반복/oldGap·Unknown 소급 해제0이다. 다중노드 학습·추론/진척·ETA/중지·drain→같은P2 사용자 여정/복구→P3 장애·복구/runbook/RC·고정 source 전체 회귀로 이어간다.

## v0.675 이력 — V3 설치 import closure·고정 후보 검증

[설계·LOCAL/설치 구분](release-generation-import-closure-v0675.md). 기존 공식 설치 probe의 닫힌 import 목록에 V3의 지연 로딩 의존13개를 추가해 핵심28개를 실제 import·fresh 경로/원문 SHA·같은 wheel의 단일 regular member로 검증한다. 재귀 plugin/CLI main 탐색·GPU/host/DB port 호출·새 회계/권위는 없다. wheel7·새 venv의 import28/CLI27을 확인했지만 개발 dependency bridge이며 완전 offline 수용과 구분한다. 고정 source8d66ad3의 새 offline AMD 후보675를 network=none/pull=false로 빌드하고 비특권/RO/no-host-mount CPU smoke에서 payload745·import28·CLI27/의존31을 검증했다. config-ID는 registry digest가 아니며 기존 base/657 이미지·원문을 보존했다. 관련8파일 **271 수집/271 실행/271 통과·신규92**·경고2·실패/오류/skip0·collection/JUnit exact·source1676 전후SHA 일치/기존1674 불변·전체 회귀0이다. 실제 제품657·Unknown180/예약/Credit 유지(마지막 live 확인674)·첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 후보의 지원 ARM host import/공식 V3 실행 profile과 같은 설치 실제 사용자 GPU·원래 S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 제품657 재공급·컴포넌트 귀속 실험 반복·import 성공의 실행/반환 권위 승격·oldGap/Unknown 소급 해제0이다. 이어 다중노드 학습/추론·진척/ETA·중지/drain→같은 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수다.

## v0.674 이력 — 원래 세대 capture·pin·owner 상실 복구

[설계·실제/LOCAL 구분](original-generation-capture-recovery-v0674.md). 보정된 OS/RW 세대 이력을 명시적 V3 capture·원래 actor·signed S1 Start/intent/known/Ready·pin50·읽기 전용 복구에 연결했다. V1/V2 wire·기존56 bytecode·중앙 usage/release/원장/Credit은 보존한다. 실제 original actor의 pidfd 종료 뒤 새 자기 RM3/UVM2·OS63/RW3 양성 생성/free·이전 세대26·오류/미종료0을 같은 pin에서 검증하고 명시적 planned stop으로 pin50/FD를 정리·원래 UID의 임시 Pod도 정리했다. 사용자 GPU·전체 target/물리 반환/fence·실제 사용자 S1/중앙 비영 정산 수용은 아니다. 관련43파일 **2646 수집/2646 실행/2646 통과·신규51**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1675 전후SHA 일치/기존1655 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** V3의 새 import closure를 포함한 후보 공급·실행 profile을 검증하고, 지원 target의 shared/import/export/preexisting/pool/deferred 전체 경계와 원래 S1/current/end/fence/완전 host FD-VMA를 연결해 실제 공식 사용자 GPU/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 제품657 재공급·단순 자기 귀속/owner 실험 반복·부분 ALL fallback·host-heap-zero 새 gate·oldGap/Unknown 소급 해제0이다. 이어 실제 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수다.

## v0.673 이력 — 양성 free·세대 CAS 보정 실제 자기 probe 완결

[설계·실제/LOCAL 구분](rm-positive-free-correction-v0673.md). 공개 RW free 복귀를 원래 OS 관측에 반영하는 별도 명시적 보정 모드를 구현했다. 세대+상태 단일 word CAS와 write-once 신원/단조 stage 이력으로 key 삭제·과거 오류 지우기 없이 재사용/늦은 free 복귀를 구분한다. 최종 실제 정상175/SIGKILL174 생성·free 진입·free 복귀가 일치·오류/미종료0·이전 세대90/95 보존·두 전체 자기 probe terminal0/component 균형이다. GPU 계산·전체 target/물리 반환·S1·중앙 정산 수용은 아니다. 기존48 bytecode/과거 거절5·3/중앙 경로를 보존했다. 관련36파일 **2421 수집/2421 실행/2421 통과·신규122**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1670 전후SHA 일치/기존1663 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 보정된 세대/history를 기존 OriginalTargetDriverLifecycle·actor/pins·원래 S1 capture에 연결하고 지원 target의 shared/import/export/preexisting/pool/deferred 완전성과 owner 상실/경쟁/재시작을 검증한다. 단순 자기 귀속 실험 반복이나 component 균형의 물리 권위 승격0이다. 같은 원래 current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 진행하며 oldGap/Unknown 소급 해제0다.

## v0.672 이력 — 원래 publication 세대·RW 양성 파괴 연결

[설계·실제/LOCAL 구분](rm-publication-generation-v0672.md). 원래 OS 성공 publication에만 private 단회 표식을 붙여 같은 RW 생성 frame/공개 반환/양성 free 복귀를 연결했다. 최종 실제 정상/SIGKILL 각각 실패 뒤 OS 행이 같은 원래 표식의 RW phase3과 연결1·RW 생성2/free2/오류0이다. 같은 module SHA의 기존 compiled free(kfree/vfree·os_free_mem call 없음) 근거와 대조했다. 단 실패 삽입과 뒤 조회의 원자성·전체 GPU 반환은 미입증이다. OS errors5/3와 terminal1 거절·원문을 보존했고 key 강제 삭제/정산 승격0·기존40 bytecode/중앙 경로 유지다. 관련35파일 **2299 수집/2299 실행/2299 통과·신규116**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1667 전후SHA 일치/기존1658 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 확인된 공개 typed free 경계를 원래 OS 수명 관측에 세대 안전하게 반영한다. lookup→delete를 CAS로 간주하지 않고 불변 실패 이력·재사용/겹침/누락/owner 상실/재시작·전체 target probe를 검증한다. 동일 귀속 진단 반복이 아니라 원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 진행한다. oldGap/Unknown 소급 해제0다.

## v0.671 이력 — 원래 OS 삽입 충돌·실패 위치 구분

[설계·실제/LOCAL 구분](rm-os-error-provenance-v0671.md). 원래 OS guard의 실패 위치·공개 helper errno·자기 map phase를 분리했다. 실제 정상/SIGKILL은 object-insert -EEXIST1·실패 뒤 같은 key 조회 phase1(mask2)과 nested_create4/2로 오류5/3이 정확히 나뉜다. 전체 probe는 둘 다 terminal1 거절이며, 기존 key를 지우거나 양성 반환/정산으로 올리지 않았다. 원래 자원 종류·해제 경로·세대 동일성·실제 오류 인과 순서는 아직 미입증이다. 기본36 bytecode/중앙 경로를 보존했다. 관련34파일 **2183 수집/2183 실행/2183 통과·신규106**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1664 전후SHA 일치/기존1657 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 같은 충돌 key/원래 세대를 기존 typed 양성 파괴·고정 binary의 공개 free 경로에 연결한다. RW-lock/cache·물리 잔존·free-return gap으로 추정하거나 map 강제 삭제로 통과시키지 않는다. 세대 안전한 실패/경쟁/재시작·전체 target/원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 이어간다. oldGap/Unknown 소급 해제0다.

## v0.670 이력 — child import 양성·전체 OS guard 거절 보존

[설계·실제/LOCAL 구분](linux-dmabuf-child-import-v0670.md). 원래 자기 child가 수신 FD를 새 자기 root로 import하고 FD를 먼저 닫는 경로를 구현했다. 실제 정상/SIGKILL 두 순차 실행의 원래 typed 관측은 import1·page1·DMA2 유지→같은 import release1/page free1/unmap2·exact backing link1을 보였으나, 전체 probe는 원래 OS 오류5/3·entry/return 불일치로 둘 다 terminal1 거절이다. 실패를 성공/반환 권위로 올리지 않고 원문·원래 guard·36 bytecode·중앙 경로를 보존했다. 관련33파일 **2077 수집/2077 실행/2077 통과·신규89**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1661 전후SHA 일치/기존1654 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 원래 OS 오류5/3와 create-entry/return 불일치의 공개 ABI·중첩/반환 실패/세대 출처를 규명한다. ABA/cache/누수로 추정하거나 guard를 우회하지 않는다. 전체 target preexisting/pool/deferred/peer·exporter/observer 상실/경쟁/재시작→같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수다. 완료한 단순 child/자기 import 반복·oldGap/Unknown 소급 해제0다.

## v0.669 이력 — 다른 자기 process의 DMA-BUF 참조·양성 해제

[설계·실제/LOCAL 구분](linux-dmabuf-child-reference-v0669.md). 원래 자기 child 한 개에만 검증된 DMA-BUF FD를 전달하는 소유권·단회 전송·pidfd barrier를 구현했다. 실제 정상/강제 종료 두 순차 시험에서 부모 root2/일반FD/원본·복제exportFD 종료 뒤에도 child가 page1/DMA1을 유지했고, child 종료 뒤 같은 원래 page free1/unmap1·exact link1을 확인했다(오류/누락0·각60 trace FD/export2FD/child·socket·pidfd 정리). 종료만을 반환 증거로 쓰지 않는다. 원래 OS89/88/pending1·Incomplete/36 bytecode/중앙 경로 보존·전체 target/정산 권위 false다. 관련32파일 **1988 수집/1988 실행/1988 통과·신규100**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1659 전후SHA 일치/기존1655 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 외부 process importer·원래 exporter 상실과 target preexisting/pool/deferred 참조 완전성·원래 observer owner 상실/경쟁/재시작을 검증한다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 단순 child FD-holder 반복·oldGap/Unknown 소급 해제0다.

## v0.668 이력 — DMA-BUF importer 양성 해제·두 참조 순서

[설계·실제/LOCAL 구분](linux-dmabuf-import-release-v0668.md)/[증거](../evidence/linux-dmabuf-import-release-v0668-2026-10-16.json). 같은 GPU의 다른 자기 root로 FD import를 구현하고 같은 opaque import 객체의 양성 release를 관측했다. 두 실제 순서에서 importer-first 해제 뒤에도 exporter가 page1/DMA1을 유지했고, importer-last는 exporter FD2 종료 뒤 page1/DMA2를 유지하다 마지막 import 해제 뒤 모두 반환됐다(오류/누락0·각75 trace FD/export2FD 정리). 초기 실제 관측의 인자 슬롯 오류는 거절·원문 보존 후 공개6번째 인자로 수정했고, 최종 두 실행의 module SHA는 최종 소스와 일치한다. 외부 peer/전체 target 반환·정산 권위 false·원래 OS Incomplete/32 bytecode/중앙 경로 보존이다. 관련31파일 **1888 수집/1888 실행/1888 통과·신규165**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1657 전후SHA 일치/기존1650 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 외부 peer·preexisting/pool/deferred 참조와 원래 target graph 완전성·owner 상실/경쟁/재시작을 검증한다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 exporter/importer 순서 시험 반복·oldGap/Unknown 소급 해제0다.

## v0.667 이력 — Linux DMA-BUF exporter·마지막 복제 FD

[설계·실제/LOCAL 구분](linux-dmabuf-export-lifetime-v0667.md)/[증거](../evidence/linux-dmabuf-export-lifetime-v0667-2026-10-16.json). 연속·비연속 두 순차 자기 메모리에서 실제 Linux DMA-BUF FD와 복제본의 exporter/size/inode 일치·root2/일반 FD/원본 export FD 종료 뒤 page1/DMA1 유지·마지막 복제 FD 뒤 같은 free1/unmap1을 확인했다(오류/누락0·각 trace60FD/export2FD 정리). raw GPU ioctl217/2608 ABI와 기존 FD 소유권·정리를 공유하며, 모호한 출력의 채택/재시도·불완전 setup의 clean report를 거절한다. 실제 module SHA는 최종 소스와 일치한다. importer/peer/전체 target 반환·정산 권위는 false·원래 OS Incomplete/32 bytecode/중앙 경로 보존이다. 관련29파일 **1723 수집/1723 실행/1723 통과·신규87**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1653 전후SHA 일치/기존1648 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 importer/peer·preexisting/pool/deferred 책임과 원래 target graph 완전성·owner 상실/경쟁/재시작을 검증해 적격 반환 출처를 닫는다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 RM/DMA-BUF exporter 실험 반복·oldGap/Unknown 소급 해제0다.

## v0.666 이력 — RM export 참조·마지막 복제 FD 뒤 양성 해제

[설계·실제/LOCAL 구분](rm-export-reference-lifetime-v0666.md)/[증거](../evidence/rm-export-reference-lifetime-v0666-2026-10-16.json). 연속·비연속 두 순차 자기 메모리에서 root2·일반 FD 종료 뒤에도 export FD/복제본이 page1/DMA1을 유지했고, 마지막 복제본 close 뒤 같은 page free1/unmap1을 확인했다(오류/누락0·각 trace60FD/export2FD 정리). Linux DMA-BUF/전체 target 반환·정산 권위는 false다. 실제 overlay 뒤 최종 소스는 마지막 관측 오류 거절 한 줄만 추가했고 해당 오류 주입은 LOCAL로 검증했다. 원래 OS Incomplete·32 bytecode·중앙 경로를 보존한다. 관련28파일 **1636 수집/1636 실행/1636 통과·신규98**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1651 전후SHA 일치/기존1647 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 Linux DMA-BUF/exporter-peer·preexisting/pool/deferred 책임과 원래 target graph 완전성·owner 상실/경쟁/재시작을 확인해 적격 반환 출처를 닫는다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 RM export 실험을 반복하거나 oldGap/Unknown을 소급 해제하지 않는다.

## v0.665 이력 — 같은 페이지↔DMA·contiguous 양성 반환

[설계·실제/LOCAL 경계](rm-page-DMA-lifecycle-v0665.md)/[증거](../evidence/rm-page-DMA-lifecycle-v0665-2026-10-16.json). 두 순차 자기 실험 각각 page1↔DMA1 exact backing link·첫 root 뒤 유지·마지막 shared root 뒤 page free1/unmap1·누락/오류0·각60FD 정리다. imported exporter/전체 target 반환 권위는 false·원래 OS Incomplete/28SHA/중앙 경로 보존이다. 관련27파일 **1538 수집/1538 실행/1538 통과·신규191**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1649 전후SHA 일치/기존1641 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** target의 imported/exported/preexisting/pool/deferred 참조와 exporter 책임을 실패/경쟁/재시작에서 검증하고, 같은 원래 S1/current/end/fence/완전 FD-VMA·실제 user GPU→기존 중앙 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 page/DMA 실험·OS/lock 진단을 반복하거나 부분 ALL/관측만으로 oldGap·Unknown을 소급 해제하지 않는다.

## v0.664 이력 — 공유 페이지의 마지막 참조 뒤 양성 해제

[설계·실제/LOCAL 경계](rm-shared-system-pages-v0664.md)/[증거](../evidence/rm-shared-system-pages-v0664-2026-10-16.json). 정상 public page wrapper의 같은 opaque 객체 생성/양성 free를 구현했다. 실제 page1은 source root 종료 뒤 pending1, 마지막 shared root 종료 뒤 free1/pending0·오류/누락0·일시45FD 정리다. 원래 OS69/68/pending1·Incomplete를 보존하며 전체 GPU 반환/정산 권위 false다. 관련25파일 **1347 수집/1347 실행/1347 통과·신규100**·경고3종(8 shard 총17회)·실패/오류/skip0·collection/JUnit exact·source1646 전후SHA 일치/기존1641 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** target의 contiguous/import/export/preexisting/pool/deferred/DMA 지원 경계·같은 원래 signed S1/current/end/fence/완전 FD-VMA를 연결하고 실제 user GPU→기존 중앙 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수를 수용한다. 부분 ALL fallback·host-heap-zero 새 gate·oldGap/Unknown 소급 해제0다.

## v0.663 이력 — false pending 원인 확인·lock 진단 종료

[실제/LOCAL 결과·경계](rm-rwlock-positive-destruction-v0663.md). 원래 OS pending2는 같은 typed lock의 양성 free2와 exact pointer 일치·고정 wrapper binary의 kfree/vfree 경계로 설명됐다. 원문을0으로 덮지 않았고 lock/cache 임의 제외·새 반환 gate도 없다. 기본20SHA/중앙 경로 유지·관련904 수집/실행/통과/new79·전체0·제품657/Unknown180 보존이다. 다음 P1-O3/R2는 실제 GPU target/shared/export/deferred/DMA와 같은 user capture/S1/필수 반환→기존 비영 정산/다중노드·P2/P3/RC다. 자기 lock 진단을 반복하지 않으며 첫 배포판 미완료다.

## v0.662 이력 — 생성 출처 확인·별도 파괴 대조 필요

[최신 실제/LOCAL 경계](rm-lock-call-provenance-v0662.md). 잔여40 bytes×2의 client RW-lock 생성 경로를 확인했다. 부재 callback을 leak로 단정하거나 lock/cache 제외·host-heap-zero 새 gate로 처리하지 않는다. 다음 P1-O3/R2는 정상 공개 lock wrapper의 typed output/같은 block free 진입·복귀와 compiled inline/중복/누락/경쟁/재시작을 검증한다. 기본16SHA/중앙 경로 보존·관련825 수집/실행/통과/new80·전체0·제품657/Unknown180 유지·실제 user GPU/비영 정산·P2/P3/RC·첫 배포판 미완료다.

## v0.661 이력 — 요청 크기는 진단·새 반환 gate 아님

[설계·실제/LOCAL 구분](rm-os-request-sizes-v0661.md). 기존12 bytecode와 중앙 경로를 유지하고 opt-in 요청 크기별 개수만 추가했다. actual 잔여40 bytes×2·관련745 수집/실행/통과/new82·전체0다. 보조 metadata/cache 제외·GPU 누수 단정·host-heap-zero 새 gate를 만들지 않는다. 다음 P1-O3/R2는 공개 호출/source/build의 실제 귀속·shared/export/deferred/DMA 완전성→같은 user GPU/기존 비영 정산·다중노드·P2/P3/RC다. 제품657/Unknown180 보존·첫 배포판 미완료다.

## v0.660 이력 — 종료 대기 반복 대신 자원 귀속 검증

[실제/LOCAL 대조와 다음](rm-shared-owner-exit-v0660.md). 자기 child의 실제 종료 전후 동일 부모 map130/128/pending2·누락/오류0으로 종료 시 해제 가설을 수용하지 않았다. 새 운영자 도구만 추가·기존1636 소스 불변·관련663 수집/실행/통과/new60·전체0다. host-heap-zero를 새 gate로 만들거나 임의 timeout/cache 예외를 더하지 않는다. 다음 P1-O3/R2는 공개 allocator/source/build의 잔여 자원 귀속·GPU/shared/export/deferred/DMA 완전성→동일 실제 user/중앙 비영 정산/다중노드→같은P2/P3/RC다. 제품657/Unknown180 보존·첫 배포판 미완료다.

## v0.659 이력 — 공유 RM 수명·root 종료 뒤 잔여 관측

[계약·실제/로컬 경계](rm-shared-lifetime-boundary-v0659.md)/[증거](../evidence/rm-shared-lifetime-boundary-v0659-2026-10-16.json). 기존 root624/UVM 기본 bytecode8개를 보존하고 명시적 RM OS-block 관측·자기 공유 sysmem probe를 구현했다. 정상 자기 FD 등록과 root/FD의 단회 정리를 시험했다. 실제 자기 root1/1 종료 뒤에도 마지막 FD close 후 OS block69/68·pending1이 남아 **Incomplete로 거절**했다(오류/누락0·자기 정리 완료). 잔여1의 GPU/보조 metadata 구분은 미입증이며 새 제품 반환 gate가 아니다. 최종 관련10파일 **686 수집/686 실행/686 통과·신규125**·경고2·실패/오류/skip0·collection/JUnit exact·source1636 전후SHA 일치/기존1630 SHA 불변·전체 회귀0이다. 후속 제품4 Ready/사용자 TLS·Unknown180/예약/Credit 차단 보존·제품source7b63306/image657 유지·실제 user GPU/물리 반환/비영 정산/RC·첫 배포판은 미완료다.

다음 필수 **P1-O3/R2:** 잔여 OS block의 정체와 target shared/export/deferred/DMA 완전성을 검증해 적격 반환 출처를 정한다. 보조 cache로 추정해 제외하거나 all-host-heap-zero를 새 release 조건으로 삼지 않는다. 같은 원래 user grant 전 capture/GPU/S1/raw/archive/headACK/current·독립 end/fence/host FD-VMA→기존 중앙 비영 정산→실제 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수로 이어간다. oldGap/Unknown 소급 해제·ALL 부분 목록 fallback·완료한657 공급 반복0이다.

## v0.658 이력 — runtime657 같은 설치 실제 공급·기동 수용

[계약·실제/로컬 경계](runtime-candidate-pilot-acceptance-v0658.md)/[증거](../evidence/runtime-candidate-pilot-acceptance-v0658-2026-10-16.json). 제품 source7b63306/image657을 재빌드 없이 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고, 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import15 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발658은 설치자 allowlist/TEST만 변경한다. 임시 import4/smoke1은 원래 UID 정리 완료·이미지/원문 보존이다. 관련12파일 **423 수집/423 실행/423 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1632 전후SHA 일치/기존1630 SHA 불변·전체 회귀0이다. non-release Secret/PVC/DB UID·SQL001..062/lock/원본/동결·Unknown180/oldGap 유지·새 GPU/물리 반환/비영 정산/ARM 설치/P2 전체/RC 수용은 아니다. 첫 배포판 미완료다.

다음 필수 **P1-O3/R2:** 지원580의 적격 shared/export/deferred/DMA 전체 반환 출처·원래 end/fence/완전 host FD-VMA와 기존 ALL 호환 경계를 닫고, 같은 user grant 전 capture/GPU/S1/raw/archive/headACK/current→기존 중앙 비영 정산을 실제 수용한다. 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수로 이어간다. 완료한657 공급을 반복하거나 ACK/pin/Pod 종료로 과거 Gap·Unknown을 승격·해제하지 않는다.

## v0.657 이력 — offline runtime import closure·새 고정 소스 CPU 후보

[계약·로컬/실제 경계](release-runtime-import-closure-v0657.md)/[증거](../evidence/release-runtime-import-closure-v0657-2026-10-16.json). 공식 fresh venv/image 설치 검증에서 실행·관측·복구 핵심 module15개를 실제 import하고 정확한 fresh 경로/원문 SHA를 같은 wheel의 단일 regular member와 대조하도록 구현했다. 누락/의존 오류·외부 shadow·변조/중복/symlink/크기 초과를 거절하며 기존 payload/lock/CLI 검사는 유지한다. 관련7파일 **179 수집/179 실행/179 통과·신규15**·경고2·실패/오류/skip0·collection/JUnit exact·source1632 전후SHA 일치/기존1627 SHA 불변·전체 회귀0이다. source7b63306에서 외부 다운로드 없는 wheel7·새 venv(개발 dependency bridge 명시)·offline AMD 후보657을 만들고 network=none/비특권/RO/no-host-mount에서 payload724·핵심 import15·CLI27/pip check를 수용했다. base/기존 archive 보존·클러스터 import/rollout/GPU/운영DB/35DB 접촉0이다. 실제 ARM·사용자 GPU·반환/정산·P2 동일 설치·RC 수용은 아니다. 제품 마지막 수용 b401f05/image616·SQL/lock/원본/동결/Unknown180/oldGap 유지·첫 배포판 미완료다.

다음 필수 **P1-O3/R2:** 지원580 대상의 shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA의 적격 반환 출처와 기존 ALL 호환 경계를 닫는다. 공식 같은 user grant 전 capture/S1·GPU/raw/archive/headACK/current→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 P2 공식 여정/복구→P3 runbook/RC·고정 source 전수다. 새 offline 후보나 import 성공을 GPU 권위로 승격하거나 oldGap/Unknown을 소급 해제하지 않는다. 이 후보의 target 공급/ARM 설치와 실제 수용은 별도 현재성·영향 검증이 필요하다.

## v0.656 이력 — 공식 예약 전 target 관측 호환성 검사

[계약·실제/로컬 경계](target-driver-before-reserve-v0656.md)/[증거](../evidence/target-driver-before-reserve-v0656-2026-10-16.json). 공식 native 준비에서 opt-in target 관측의 읽기 전용 kernel/module 호환 검사를 기존 bootstrap ready·중앙 예약 앞으로 연결했다. 기존 exact context/compiled/loaded 검사와 packet SHA를 재사용하며, 뒤의 NVML ALL 및 원래 capture/Ready/grant 검사는 유지한다. 실제 기존 RO Spark helper에서 v1/v2 module SHA/build-id/srcversion·UVM 버전 일치를 확인했다. GPU FD/BPF/Pod/mount/RBAC/OS/제품/DB 효과0이며 실제 capture·ALL·user GPU/S1/반환/정산 수용은 아니다. 관련9파일 **277 수집/277 실행/277 통과·신규22**·경고2·실패/오류/skip0·collection/JUnit exact·source1631 전후SHA 일치/기존1625 SHA 불변·전체 회귀0이다. 예비94pass·초기 import 실패는 최종과 분리·원문 보존했다. 제품 b401f05/image616·35DB/SQL/lock/원본/동결/Unknown180/oldGap 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원580의 대상 shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA의 적격 반환 출처와 기존 ALL 호환 경계를 닫는다. 공식 같은 user grant 전 capture/S1·GPU/raw/archive/headACK/current→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 P2 공식 여정/복구→P3 runbook/RC·고정 source 전체 회귀다. 호환 metadata·pin·계획 정리·부분 목록을 반환 권위로 승격하거나 oldGap/Unknown을 소급 해제하지 않는다.

## v0.655 이력 — 원래 pin 계획 정리·owner 상실 뒤 새 이벤트 실제 검증

[계약·실제/로컬 경계](original-pin-planned-retirement-v0655.md)/[증거](../evidence/original-pin-planned-retirement-v0655-2026-10-16.json). 원래 signed S1의 명시적 관측 종료와 현재 delete/Owned를 요구하는 Known pin 정리 profile을 구현했다(LOCAL). 기존 writer lock/read-only 원문과 no-replace rename을 재사용해 inode 대조·부분/철회/경쟁 보존·기본 read 동작을 유지한다. ACTUAL component는 원래 pin26개 보존→원래 pidfd로 FD owner 종료 확인→그 뒤 새 자기 RM3/빈UVM2 생성·종료의 원래 map counter 3/3/3/3·2/2/2/2, 오류0을 독립 검증했다. Known26 정리·자기 FD close·임시 Pod 원래 UID 정리 후 RO helper에서 original/quarantine52 이름 부재·기존 mount 보존을 확인했다. 실제 user S1/중앙 delete·GPU 계산·deferred/전체 반환·정산 수용은 아니다. 관련6파일 **187 수집/187 실행/187 통과·신규23**·경고 shard별2(총6회/2종)·실패/오류/skip0·collection/JUnit exact·source1629 전후SHA 일치/기존1625 SHA 불변·전체 회귀0이다. 제품 b401f05/image616·35DB/SQL/lock/원본/동결/Unknown180/oldGap 보존·첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 실제 kernel 객체 수명을 공식 user grant 전 capture/S1·동일 GPU 실행·raw/archive/headACK/current에 연결한다. 기존 ALL/first-driver gate와 shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA의 적격 반환→기존 중앙 비영 정산을 수용한다. 이어 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 runbook/RC·고정 source 전체 회귀다. pin 존재/계획된 정리나 새 source로 과거 Gap·Unknown을 승격/해제하지 않는다.

## v0.654 이력 — 새 boot 전용 bpffs 실제 설치·원래 출력 보존

[계약·실제/로컬 경계](boot-scoped-link-mount-v0654.md)/[증거](../evidence/boot-scoped-link-mount-v0654-2026-10-16.json). 새 boot에서 과거 전용 bpffs가 소실되고 원래 ext4 경로만 남은 것을 확인했다. 기존 stdlib 설치기에 boot UUID로 고정한 opt-in v3 출력만 추가해 과거 출력·같은 boot의 부분/Unknown 이름을 보존했다. 같은 승인 hostPID/Unconfined/CHROOT·PTRACE·ADMIN/RO host root/RW platform-parent 조합으로 Spark 새 전용 mount1/private child를 실제 설치·새 process check·원래 UID의 임시 Pod/ConfigMap 정리·기존 RO helper readback까지 수용했다. 설치 receiver/check exit0·mount6363/private4965892·과거 경로 불변이며 임시 wrapper 실패는 원문 보존·CREATE/mount 재전송0으로 분리했다. 관련6파일 **181 수집/181 실행/181 통과·신규23**·경고2/실패·오류·skip0·collection/JUnit exact·source1627 전후SHA 일치/기존1624 SHA 불변·전체0이다. 실제 BPF pin/owner 상실 연속성/GPU 반환·정산은 아직 아니다. 제품 b401f05/image616·35DB/SQL/lock/원본/동결/Unknown180/oldGap 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 원래 새 boot receipt를 기존 pin port/builder에 공급하고 알려진 객체·명시적 관측 종료의 정리와 실제 pin→FD owner 상실→**그 뒤 새 RM/빈 UVM 생성·종료** 양성 대조를 검증한다. 같은 boot mount 재설치·옛 receipt 채택·pin 존재/누락0만으로 연속성 승격0이다. 이어 실제 user GPU/기존 중앙 비영 정산·다중노드→같은 설치 P2 공식 여정/복구→P3 runbook/RC·고정 source 전수다.

## v0.653 이력 — 원래 signed S1·현재 권한의 보존 capture 읽기

[계약·CLI·경계](original-capture-read-recovery-v0653.md)/[증거](../evidence/original-capture-read-recovery-v0653-2026-10-16.json). 원래 signed bootstrap/S1·독점 writer.lock·read-only DB를 재사용해 보존 receipt를 읽는 공식 Python/CLI를 구현했다(LOCAL). 자격 읽기 전 managed GPU/worker/origin/ref·완전 Pins/Ready를 검사하고 매 kernel I/O 전후 원래 신원과 현재 중앙 Owned 권한을 재검사한다. 키·binary·bundle 재구성/새 observer·source·fact·회계기·pin 삭제0·출력의 연속성/반환/정산/실행 권위 false다. 관련6파일 **212 수집/212 실행/212 통과·신규31**, 경고2·실패/오류/skip0·collection/JUnit exact·source1626 전후SHA 일치/기존1623 SHA 불변·전체0이다. 새 /tmp PG만·35DB/SQL/lock/원본/동결/oldGap/Unknown180 보존이다. ACTUAL은 SSH/cluster RO 사전조회뿐이며 Spark 새boot/7.0-1019/580.178/RKE2 active·Node3 Ready·기존 bpffs를 확인했다. host/RBAC/mount/OS/배포/운영 DB 변경0·제품 b401f05/image616 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 private 목적지/helper/권한·쓰기 영향을 기존 승인과 대조한 뒤 원래 객체 pin·owner 상실 **후 새 RM/빈 UVM 생성·종료**로 수명/연속성을 검증한다. 적격 terminal의 알려진 pin 정리·전향적 독립 복구 fact와 같은 실제 user GPU/기존 중앙 비영 정산→다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수는 남는다.

## v0.652 이력 — 원래 S1 pin 이력·관측 스레드·grant 전 준비 연결

[계약·구현·경계](target-trace-durable-ready-v0652.md)/[증거](../evidence/target-trace-durable-ready-v0652-2026-10-16.json). 기존 공식 runtime의 관측 profile+원래 root pin 목적지를 재사용해 Start(pins필수)→PinIntent→완전 Pins→Ready(hash)→기존 attempt/claim/grant/Open을 연결했다(LOCAL). 순수 object 계약을 공유하고 caller의 원래 lock/현재 권한 검사를 fixed actor 작업의 rendezvous로 수행·actor에 callback/journal/권한 잠금을 보내지 않는다. 권한 검사 밖 취소도 caller finally의 명시적 신호로 같은 worker 정리를 기다린다. 부분 pin/append 응답 유실·철회·취소는 같은 원래 이력/Unknown을 보존·재pin/재채택/새 actor·grant 거절이다. 기존 기록 생략 shape·원장/Credit/ALL/end/fence 경계를 유지한다. source1624·관련11파일 **331 수집/331 실행/331 통과·신규41**·경고2/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/기존1614 SHA 불변·전체0다. 실제 pin/owner 상실 연속성·물리 반환/정산 수용은 아니다. 실행 클러스터/노드·실제 GPU/운영 DB 접근·배포0이다.

다음 **P1-O3/R2:** 원래 read-only bootstrap/S1 lock·현재 권한으로 보존 receipt 소비/owner 상실 복구와 알려진 적격 terminal 정리를 구현·시험한다. fresh 대상/bpffs/승인 영향 대조 후 실제 pin·원래 FD owner 상실 수명을 검증한다. 동일 실제 user GPU/S1/raw/archive/headACK/current·shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수는 남는다. 제품 b401f05/image616·35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v651 이하는 이력이다.

## v0.651 이력 — 원래 관측 객체 pin 보존·읽기 전용 복구 포트

[계약·구현·경계](original-trace-pin-custody-v0651.md)/[증거](../evidence/original-trace-pin-custody-v0651-2026-10-16.json). 기존 private bpffs pin IO를 재사용해 원래 RM/UVM map/program/link22개(v1)/26개(deferred v2)의 닫힌 보존·복구 포트를 구현했다. exact boot/namespace/inode/object·누락0·현재 권한을 I/O 전후 검사하고 map은 readonly로 열어 count만 읽는다. 부분/응답 유실 재시도·재채택/주소 출력/새 observer·source·key·회계기0다. 공식 startup/actor/S1 intent·완전 receipt→Ready/grant 통합과 실제 pin/owner 상실 연속성·GPU 반환/정산은 아직 아니다. LOCAL source1621·관련8파일 **424 수집/424 실행/424 통과·신규69**·경고2/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/기존1618 SHA 불변·전체0이다. 기존 production1개 보정+production/test2개 추가·실제 pin/cluster/DB/GPU 효과0·별도 SSH 환경 RO 확인만 수행했다.

다음 **P1-O3/R2:** 원래 S1의 grant 전 pin intent→완전 receipt→Ready와 원래 전용 actor·읽기 전용 복구 소비/알려진 적격 종료 정리를 연결·시험한다. fresh 대상/bpffs/권한·영향 대조 후 실제 pin/owner 상실 수명을 검증한다. 원래 Gap·ALL/end/fence/완전 host FD-VMA를 유지하고 동일 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수로 진행한다. 제품 b401f05/image616·35DB/Unknown180 보존·첫 배포판 미완료·v650 이하는 이력이다.

## v0.650 이력 — 별도 PID target 생성·종료 실제 대조·불필요한 변경 배제

[실제/LOCAL 경계·다음](target-cross-process-observation-v0650.md)/[증거](../evidence/target-cross-process-observation-v0650-2026-10-16.json). 기존 승인 helper의 같은10hook/36FD에서 observer/actor와 다른 CPU19 자식 PID가 자기 RM3/빈UVM2를 생성·종료했고, 살아 있을 때 생성3/2·종료0→종료 후3/2 일치·오류/누락0·FD36 정리/child exit0를 확인했다. create의 perf TID 배치를 사용자 BPF selector로 오인한 초기 판단은 kernel 소스/actual로 정정·제품 코드/권한 변경0이다. 실제 user GPU 계산/원래 pilot S1·전체 shared/deferred/DMA 반환/중앙 정산·owner 상실 수용은 아니다. LOCAL source1619·관련5파일 **309 수집/309 실행/309 통과·신규24**·경고2/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/기존1617 SHA 불변·전체0이다. TEST interpreter1개 확장+새 시험1개이며 실제/합성을 합산하지 않는다. 후속 Rancher Ready4·원래DB Ready·Longhorn6에 WS1/Spark RW각1/degraded 유지·배포/DB/Unknown 변경0이다.

다음 **P1-O3/R2:** 생성 hook 배치의 추측 수정 대신 원래 kernel capture 수명의 내구화·fact commit 전 owner 상실의 적격 독립 반환/복구다. 기존 S1/current·원래 Gap·ALL/end/fence/전체 host FD-VMA를 보존한다. 같은 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current·target shared/export/deferred/DMA→기존 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수는 남는다. 35DB/Unknown180 보존·첫 배포판 미완료·v649 이하는 이력이다.

## v0.649 이력 — owner 상실 뒤 commit된 release 원문만 복구

[계약·구현·복구 입력](runtime-release-raw-recovery-v0649.md)/[증거](../evidence/runtime-release-raw-recovery-v0649-2026-10-16.json). 원래 owner 상실 뒤 이미 signed S1에 commit된 deadline/fence/physical fact만 같은 release outbox로 복구한다. 기존 allocation recovery의 read-only bootstrap/S1·writer lock을 공유하고, 자격 읽기 전 원래 source.json·FIRST initializer SHA·등록/session/목적지를 검사한다. 기존 현재 등록·lookup-before-retry·ACK/quarantine과 모든 remote I/O 전후 원래 신원 검사를 재사용한다. 새 fact/time/source/key/owner·물리 권위·회계기0이며 fact 전 owner 상실/Gap의 적격 복구는 미완료다. LOCAL source1618·관련11파일 **429 수집/429 실행/429 통과·신규36**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1615 SHA 불변이다. 새 /tmp PG/API·CLI·경쟁/재시작을 검증했으며 GPU/kernel/end 긍정은 TEST·실제 cluster/host/GPU/제품 배포·실제 DB 접속/새 실제 수용0·전체 프로젝트 수집/실행0이다.

다음 **P1-O3/R2:** fact commit 전 owner 상실의 적격 독립 반환/복구, target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA와 같은 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current 수용이다. 기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 offline/TLS/분리 역할/API·CLI·worker/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v648 이하는 이력이다.

## v0.648 이력 — grant 전 capture 시작·준비의 내구 이력

[계약·구현·잔여](target-driver-durable-capture-v0648.md)/[증거](../evidence/target-driver-durable-capture-v0648-2026-10-16.json). 기존 member signed S1에 Start(관측 FD 이전)/Ready(원래 probe 준비 이후)를 기록하고 profile·creator/GPUMap/device/cgroup·prefix·zero-miss descriptor를 고정했다. 기존 allocator의 claim/attempt·native grant·Open 전에 같은 살아 있는 capture/현재 probe coverage·전후 현재성을 재검사한다. 첫 raw 전 두 메모리 slot 상실도 signed Start로 검출해 재생성·새 grant·Close·physical 승격을 거절한다. Start/Ready는 연속성/반환 권위가 아니며 whole-owner 적격 복구는 미완료다. 기존 Open/Close 원문 복구·과거 replay shape·v647 종료 순서/ALL/end/fence·중앙 usage/release/원장/Credit을 유지한다. S1 kind2개 확장 외 서버 API/SQL/중앙 release wire·새 key/회계기0다. LOCAL source1616·관련21파일 **666 수집/실행/통과·신규40**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1609 SHA 불변·전체0다. 실제 cluster/host/GPU/제품 배포·실제 DB 접속/새 실제 수용0이다.

다음 **P1-O3/R2:** whole-owner 상실 뒤 원래 Gap을 보존한 적격 독립 반환/복구, target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA와 같은 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current 수용이다. 기존 중앙 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v647 이하는 이력이다.

## v0.647 이력 — 완료 raw를 먼저 보존한 뒤 새 불변 Close

[계약·구현·잔여](target-driver-prospective-close-v0647.md)/[증거](../evidence/target-driver-prospective-close-v0647-2026-10-16.json). 기존 producer가 원래 live/명시적 retired end를 재검사하며 완료 nonterminal을 먼저 보존한다. 미완료면 Open·원래 시각·claim·같은 actor/outbox를 유지하고 Close를 기록하지 않는다. 완료 뒤 현재 권한/slot을 재검사해 새 불변 Close→같은 counter의 terminal을 기록한다. 기존 Close/응답 유실은 원문·시각 그대로 복구한다. physical interlock은 완료 raw의 Close 이전/terminal의 이후 순서를 요구하며 early planned end·늦은 완료를 반환 권위로 승격하지 않는다. 기존 ALL/end/fence·중앙 usage/release·원장/Credit/SQL/wire는 유지한다. LOCAL source1615·관련15파일 **473 수집/실행/통과·신규25**(새 파일24+기존 parameter1)·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1609 SHA 불변·전체0다. 실제 cluster/host/GPU/제품 배포·실제 DB 접속/새 실제 수용0이다.

다음 **P1-O3/R2:** grant 이전 durable capture 시작/연속성·전체 owner 상실 복구, target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA 적격 독립 반환이다. 같은 실제 user GPU/S1/raw/archive/headACK/current→기존 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v646 이하는 이력이다.

## v0.646 이력 — 원래 end 후 관측 유지·반환 모순 거절

[계약·구현·잔여](target-driver-post-end-v0646.md)/[증거](../evidence/target-driver-post-end-v0646-2026-10-16.json). 기존 issuer의 signed Close/원래 end 검사를 먼저 처리하고 미완료 RM/UVM/deferred 관측은 같은 actor에 유지한다. 기존 live-end 또는 명시적 retired-end로 종료 후 현재성을 검사하며 path 부재 fallback/재채택0다. controller lock은 원래 metadata→journal로 맞추고 fork는 lock 전에 거절한다. 기존 physical 경로는 관측의 pending/failed/논리 end만 있음/slot 유실 및 signed 이력과 두 slot 동시 유실을 거절한다. 동일 완료 raw가 Close 이전에 있어야 하며 늦은 완료를 이전 반환시각으로 소급하지 않는다. 이는 deny-only 검사이며 ALL/end/fence·중앙 회계 조건을 대체하지 않는다. LOCAL source1614·관련13파일 **407 수집/실행/통과·신규29**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1608 SHA 불변·전체0다. 실제 cluster/GPU/DB 접속·제품 배포0·과거 actual 재합산0다.

다음 **P1-O3/R2:** 완료 관측과 원래 불변 allocation end 시각의 전향적 연결·grant 이전 durable capture 시작/연속성·전체 owner 상실 복구와 target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA 적격 독립 반환이다. 관측 raw 첫 commit 전 전체 metadata 유실까지 해결했다고 주장하지 않는다. 같은 실제 user GPU/S1/raw/archive/headACK/current→기존 비영 정산/다중노드·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v645 이하는 이력이다.

## v0.645 이력 — 지원 함수로 지연 수명 연결·원래 종료 이력 우선

[계약·구현·경계](target-uvm-deferred-lifecycle-v0645.md)/[증거](../evidence/target-uvm-deferred-lifecycle-v0645-2026-10-16.json). 명시적 closed v2로 UVM create/destroy/deferred 수명을 기존 원래 actor·signed S1/startup에 연결했다(LOCAL). durable terminal 뒤 과거 멱등 값의 재관측도 조회 전에 거절한다. 기본 v1/필드 생략·원래 권한/lock·claim·중앙 회계는 유지한다. 보호된 함수/주소 우회·host suspend/power 변경·새 권위/회계기0다. deferred-entry 누락을 counter만으로 검출한다고 주장하지 않고 zero-miss coverage를 유지한다.

actual helper RM3/UVM2·retired2·deferred0·10hook 누락0·metadata pool2/조회16/36FD 정리다. 실제 deferred 분기/사용자 GPU/원래 pilot S1/전체 shared·export·DMA 반환/중앙 정산 수용은 아니다. 최종 source1613·관련21파일 **1022 수집/실행/통과·net 신규99**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치·이전1600 SHA 불변·전체0다.

다음 **P1-O3/R2:** 지원 target shared/export/deferred/DMA 완전성·원래 end/fence/완전 host FD-VMA의 적격 독립 반환과 동일 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current 수용이다. 기존580 ALL/first-driver gate를 생략하지 않는다. 이어 기존 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 첫 배포판 미완료·35DB/Unknown180/oldGap 보존·v644 이하는 이력이다.

## v0.644 이력 — 기존 권한/원장 유지·관측 FD 소유 스레드만 분리

[설계·실제/LOCAL 경계](target-driver-official-startup-v0644.md)/[증거](../evidence/target-driver-official-startup-v0644-2026-10-16.json). 공식 worker에서 main-thread 진단을 호출하던 구조 차이를 고정 관측 mailbox로 해결했다. authority/current/S1는 같은 원래 lock에 남고 actor는 고정 kernel read/close만 수행한다. 설정은 closed 설치 선언·명시적 opt-in이며 기존 ALL/first-driver·반환/정산 조건을 낮추지 않는다. metadata worker restart/응답 지연 때 같은 actor를 유지·dead actor 재생성/새 source/key/회계기0다. actual helper RM3/UVM2·누락0·pool2/조회16/30FD 정리·최종 관련1330 수집/실행/통과·신규33·경고3·전체0다. 다음 같은 실제 user/GPU/S1/적격 반환·기존 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수·첫 배포판 미완료·v643 이하는 이력이다.

## v0.643 이력 — 기존 S1/owner 재사용·target RM/UVM 수명 연결

[구현·경계·다음](target-driver-lifecycle-s1-v0643.md)/[증거](../evidence/target-driver-lifecycle-s1-v0643-2026-10-16.json). 단일 객체 진단을 원래 member subtree의 다중 RM 후보/UVM capture로 확장하고 기존 owner metadata lock/authority lease·signed `GPUDriverObservation`을 재사용했다. 새 source/key/상태 권위/회계기0·현재성/멱등/불변 원문·close/재시작 재채택 거절을 유지한다. LOCAL original/S1와 실제 helper RM3/UVM2/누락0/30FD 정리는 구분하며 논리 종료/빈 VA·후보 수를 전체 반환으로 승격하지 않는다.

관련1014 수집/실행/통과/new142·source1608/이전1599 SHA 불변·전체0다. offline Go cache 환경 누락은 runner만 보정해 같은 source/전체 관련 시험으로 확인했다. 다음 공식 startup grant 전 공급·동일 실제 user GPU/S1·shared/deferred/DMA 적격 반환·기존 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수다. 선택 확대/추가 OS 강제교체0·35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v642 이하는 이력이다.

## v0.642 이력 — 기존 UVM backend 재사용·RM root 유일 allocation/free 실제 연결

[계약·실제/로컬 구분](rm-root-class-lifecycle-v0642.md)/[증거](../evidence/rm-root-class-lifecycle-v0642-2026-10-16.json). 추가 OS 교체/보호 우회 없이 지원 OS allocator/free와 exact loaded build의 유일성으로 자기 RM class block 수명을 실제 연결했다. 기존 trace/link/current/FD custody 재사용·새 source/권위/회계기0·actual root1/1/free1/1·누락0와 UVM 회귀 성공·관련640pass/new88·전체0다. sandbox owner 매핑은 실제 host 시험으로 분리·제품 guard 완화0이다.

다음 P1-O3/R2는 원래 실행의 전체 RM/UVM target·shared/export/지연 정리→기존 original S1/kernel/FD-VMA 결합·실패/경쟁/재시작→실제 GPU/기존 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수다. 자기 root1개/FD close를 전체 반환으로 승격하지 않으며 Unknown180/oldGap·기존 중앙 회계를 유지한다. 선택 기능 확대0·첫 배포판 미완료·v641 이하는 이력이다.

## v0.641 현재 — 정확한 UVM 객체·다른 CPU/thread 파괴 실제 성공·관련552pass

[구현·실제/로컬 구분·다음](uvm-object-lifecycle-v0641.md)/[증거](../evidence/uvm-object-lifecycle-v0641-2026-10-16.json). 공개 ABI의 성공한 create output으로 자기 새 UVM 객체만 선택하고 다른 thread의 정확한 destroy 진입·복귀를 연결했다. 최종 같은 소스 actual은 빈 VA1개·create1/1/destroy1/1·CPU0 anchor/CPU19 close·오류0·네 hook의 kernel/BPF missed0·own FD 정리다. 초기 per-CPU 중복 BPF19오류는 거절·별도 보존 후 함수당 단일 global event/link로 보정했다. 새 source/key/회계기·notrace 우회는 없다.

최종8파일 **552 수집/실행/통과·신규78**, collection/JUnit exact·source1601/기존1599 SHA 불변·전체 회귀0다. 원래 thread/boot/namespace/driver/current·device·CPU/link 신원과 누락을 검사하고 start 중단/늦은 worker·timeout에도 같은 FD를 재차 닫지 않는다. 실제 ARM/로컬 공개 UAPI assertion13개씩은 pytest 수에 더하지 않는다. 기존 helper 승인 범위·자기 일회용 thread affinity만 사용·신규 CAP/RBAC/host 파일/배포/DB·Unknown/원장 변경0이며 Rancher4/원래 DB Pod Ready/volume6 양 node RW각1·degraded 유지다.

**아직 실제 사용자 GPU·RM 전체 반환·kernel deferred 분기·original S1/중앙 정산 수용은 아니다.** 다음 P1-O3/R2는 이 UVM 관측의 original owner/target·기존 S1 연결과 지원 OS allocation/free/worker 경계의 RM root/전체 자원·지연 정리 증거를 닫고 현재성·실패/경쟁/재시작을 검증하는 것이다. 기존 kernel/pidfd/cgroup·전체 host FD/VMA 결합→실제 P1 GPU/기존 비영 정산·다중 노드→같은 P2/P3/RC·고정 source 전수다. UVM 하나/control/wrapper return을 전체 반환으로 승격하거나 oldGap/Unknown180을 소급 해제하지 않는다. 첫 배포판 미완료다.

## v0.640 이력 — 실제 kernel control·NVIDIA notrace 거절·관련474pass

[구현·실제 반례·다음](rm-cleanup-probe-policy-v0640.md)/[증거](../evidence/rm-cleanup-probe-policy-v0640-2026-10-16.json). 자기 main thread·고정 함수의 bounded BPF/perf callback 진단과 부분 실패/권한 상실 시 own FD 정리를 구현했다. 최신 소스 실제 kernel control은 진입1/복귀1/depth0/error0·정리 성공이다. 그러나 **NVIDIA destructor 수용은 아니다**. core 함수는 현재 notrace 보호/ftrace 비노출로 EINVAL이며 kernel/wrapper 대조군 생성은 성공했다. 보호 설정/주소·offset 우회 없이 현재 config SHA·whitelist 사전검사로 GPU FD/root 생성 전에 거절한다.

최종7파일 **474 수집/실행/통과·신규85**, collection/JUnit exact·source1599/기존1597 SHA 불변·전체 회귀0다. 기존 승인 helper/권한만 사용·새 CAP/RBAC/host 파일/제품 배포·DB/Unknown/원장 변경0이다. 후속 Rancher4/원래 DB Pod Ready/volume6 양 node RW각1 유지·desired3/actual2 degraded는 남는다. 직전 답변의 OS 재확인 요청과 달리 새boot/스케줄링 복구는 이미 수용된 이력이다.

다음 **P1-O3/R2:** 보호된 core probe 재시도/추가 OS 교체를 반복하지 않고 지원 OS allocator/worker·UVM 경계와 원래 target RM root/지연 정리의 전향적 연결을 정확한 source/ABI·실제 관측으로 검증한다. 기존 kernel/pidfd/cgroup·전체 host FD/VMA와 결합하는 적격 독립 반환/실패·경쟁·재시작→실제 P1 GPU/기존 비영 정산·다중 노드→같은 P2/P3/RC·고정 source 전수다. control/wrapper return·FD 누락을 물리 반환으로 승격하거나 oldGap/Unknown180을 소급 해제하지 않는다. 첫 배포판 미완료다.

## v0.639 이력 — 원래 RM/S1 관측·조회 경합 보정·반환 승격 거절

[구현·실제 반례·다음](original-rm-observation-v0639.md)/[증거](../evidence/original-rm-observation-v0639-2026-10-16.json). RM component를 공유 agent 구현으로 옮기고 원래 creator/GPUMap/current·source inode/SHA에 묶어 기존 signed S1 `GPUDriverObservation`에 기록한다. content 멱등·불변 replay·현재 권한/claim 재검사·닫힌 driver의 기존 raw 읽기와 새 관측을 구분한다. 동시 조회의 GPU metadata FD와 idle 검사가 겹치는 경합을 같은 owner RLock으로 보정했다. **이 연결은 LOCAL이며 actual original-owner/S1·중앙 archive/headACK 수용은 아직 아니다.**

실제 Device class 진단은 목록/자기 PID 검사에서 거절됐고, 공개 handler가 해당 class를 Device iterator로 연결하지 않음을 확인했다. 별도로 명시한 지원 Subdevice 조회는 client7/비영 memory row3·자기 session 정리 성공·Rancher4/원래DB Ready/volume6 RW각2 유지다. 이를 전역 완전성·물리 반환으로 확대하지 않고, RM의 공식 실행/preflight/release-source·quiescence와 ALL/v1 선언 laundering을 거절한다. 미배포 physical 승격 prototype은 폐기·private 보존·기존 반환/원장/Credit/Unknown 해제0이다.

관련10파일 **355 수집/실행/통과·신규61**, source1597/기존1584 SHA 불변·명시9보정+새4·collection/JUnit exact·새 /tmp PG만·35DB/SQL/lock/원본/동결 보존·전체0다. 예비/폐기 prototype 통과는 최종에 합산하지 않았다. 다음 **P1-O3/R2**는 기존 kernel/pidfd/cgroup·완전 FD/VMA와 vendor 지연 client 정리의 **대상 allocation 수명**을 닫는 적격 독립 증거/실제 검증이다. 관련 없는 모든 kernel client 부재·전역 GPU free를 새 조건으로 강제하지 않는다. 이어 실제P1 GPU/기존 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수·첫 배포판 미완료다.

## v0.638 이력 — Spark580 RM 관측 후보 실제 성공·관련140pass

[계약·실제 관측·잔여](spark-rm-client-probe-v0638.md)/[증거](../evidence/spark-rm-client-probe-v0638-2026-10-16.json). 공식580.178.04 RM ABI의 별도 진단 profile을 구현하고 같은 새boot GB10에서 사용자 client7개/비영 memory row3개·own metadata session 정리 성공을 확인했다. internal/kernel client는 제외되므로 전역 GPU 무활동·반환/fence/기존 ALL inventory로 승격하지 않는다. 기존 root/hostPID·RO helper와 정상 GPU FD만 사용·새 CAP/RBAC/mount/상주 observer·회계기0이다.

관련4파일 **140 수집/실행/통과·신규40**, collection/JUnit exact·source1593/기존1591 SHA 불변·전체0·새 /tmp PG만 사용·35DB 보존이다. 초기102pass/38setup error 두 실행은 private runner의 umask077 상속으로 기존 rootfs0755가0700이 된 문제였다. 기존 fixture만077 실패/022 성공 재현 후 시험 자식만022로 지정·보안/제품/기존 TEST 변경0·예비/분리 통과 중복 합산0이다. 로컬/실제ARM ABI assertion24개씩은 pytest에 더하지 않는다. 후속 volume6 RW각2/Rancher4/원래DB Ready·목표3의 degraded 유지다.

다음 **P1-O3/R2**는 명시적 RM profile→retained-original kernel/current·기존 독립 release-source 통합과 실패/경쟁/재시작·새boot 전향적 source 신원 검증이다. 아직 물리 반환/실제 사용자 GPU/기존 비영 정산/멀티노드 수용은 미완료·oldGap/Unknown180 보존이다. 이어 같은 설치 P2 공식 API/CLI/worker·offline/TLS/분리 역할/복구→P3 runbook/RC·고정 source 전수다. 추가 OS 강제교체·선택 확대 없이 첫 배포판은 아직 미완료다.

## v0.637 이력 — 단회 스케줄링 원복·양 노드 RW 복구·관련93pass

[계약·실제 복구·잔여](spark-scheduling-storage-recovery-v0637.md)/[증거](../evidence/spark-scheduling-storage-recovery-v0637-2026-10-16.json). 기존 승인 Spark 유지보수에서 새boot/Ready·현재 권한·대기/active GPU0·원래 spec을 재검사하고 server dry-run/불변 intent/UID·RV·boot·old-value CAS로 unschedulable만 true→false 원복했다. controller의 instance-manager running→WO→**volume6 모두 WS1/Spark RW각1 복구·후속 GET 유지**를 확인했다. 목표3/실제2로 degraded는 기존대로 남으며 HA/RPO-RTO 수용은 아니다. Longhorn 설정/수동 replica/DB/회계/Unknown 변경0이다.

false 생략·표준 taint timeAdded 처리를 순수 저장소 계약으로 추가·기존 custom taint/spec/Ready/신원/현재성·no-resend 유지다. 관련3파일 **93 수집/실행/통과·신규32**, collection/JUnit exact·source1591/기존1589 SHA 불변·전체0·35DB 보존이다. actual retained patch/응답/GET 대조는 추가 PATCH0이며 새CLI 실행/물리 권위가 아니다. 다음 P1-O3/R2는580 ALL 호환 관측/적격 독립 recovery 계약·구현·시험과 새boot 전향적 신원 검증→실제P1 GPU/기존 비영 정산/다중노드→동일P2/P3/RC·전수다. 첫 배포판 미완료·oldGap/Unknown180 보존이다.

## v0.636 이력 — 새boot/firmware3 성공·저장소 복제/ALL 잔여

[실제 진단·다음 티켓](spark-new-boot-acceptance-v0636.md)/[증거](../evidence/spark-new-boot-acceptance-v0636-2026-10-15.json). 같은 Spark UID/새boot740756ad·kernel7.0-1019/driver580.178/RKE2 active·fwupd 현재버전/이력 EC/SoC/USB-C PD 목표3개 일치·Success/error없음을 확인했다. Rancher Ready4/원래 WS1 관리 UID·DB UID/Ready·양 nodeReady다. OS/firmware 재부팅 확인은 완료지만 첫 배포판/GPU 수용은 아니다.

**현재 Longhorn6은 WS1 RW각1/단일 copy·degraded이며 Spark replica CR0이다.** Longhorn node/disk Ready이나 cordon으로 instance-manager가 Unschedulable/error임을 확인·자동 uncordon/설정변경0이다. 새boot NVML 비특권 uid1000 조회는 mode0/1/2 성공·ALL3/invalid4 오류2로 ALL 미해결·부분합성/반환권위0이다. 다음 P1-O3/R2는 저장소 복제 복구/현재성·GPU 위험격리/스케줄링 원복 범위 확인과580 관측/적격독립 recovery 계약·시험→실제P1 GPU/기존 비영 정산/다중노드→동일P2/P3/RC·전수다. source1589/35DB/Unknown 보존·이번 agent RO only·새pytest 수집/실행/통과0/0/0·전체0다.

## v0.635 이력 — refresh no-op 해석 정정·실제 firmware3 대상 확인

[원인·실제 후보·다음 명령](spark-firmware-target-review-v0635.md)/[증거](../evidence/spark-firmware-target-review-v0635-2026-10-15.json). metadata 최신 안내는 firmware 최신이 아니다. fwupd2.0.20의 refresh NOTHING_TO_DO/nonzero로 이전 안내의 && 뒤 조회가 건너뛰어진다. 별도 GET/JSON exit0에서 EC→0x03000508·SoC→0x02009b0b·USB-C PD→0x00000516, stable LVFS/trusted metadata·signed-payload/require-ac/needs-reboot를 확인했다. CAB 검증/실제 설치·새boot 완료는 아니다. v634 cached 업데이트 없음은 당시 이력이며 새 cluster/DB 수용 주장은 없다.

다음 기존 승인 범위의 사용자 `sudo fwupdmgr upgrade`→정상 완료 후 reboot→새boot 장치 적용/API/ABI/ALL/runtime·현재 관리/storage/독립 recovery다. 전원 유지·강제/검사우회/자동 -y0·보고 업로드N·actual 결과 미입력이다. 이어 실제P1 GPU/기존 중앙 비영 정산/다중노드→동일P2/P3/RC·전수·첫 배포판 미완료다. source1589/35DB/Unknown 보존·agent firmware/OS/cluster/회계 변경0·새pytest 수집/실행/통과0/0/0·전체0다.

## v0.634 이력 — OS 7.6 설치 확인·firmware 조회/재부팅 다음

[실제 결과·다음 명령](spark-os-install-acceptance-v0634.md)/[증거](../evidence/spark-os-install-acceptance-v0634-2026-10-15.json). 실제 Spark OS7.6/driver580.178/kernel7.0-1019 패키지5개 ii·dpkg audit/의존 점검 exit0·APT/DPKG 부재·새 kernel/initrd·RKE2 active다. 현재 실행 kernel6.11/기존 boot·reboot-required는 재부팅 전 상태다. Rancher Ready4/원래 WS1 관리 UID·DB UID/Ready·Spark cordon 유지·현재 engine6에 양 노드 RW각1·volume6 degraded다. 중단 중 WS1 단일 copy 위험은 남는다.

cached firmware 조회는 업데이트 없음/exit2지만 fresh metadata 수용은 아니다. 다음 사용자 `sudo fwupdmgr refresh && fwupdmgr get-updates`→성공 후 업데이트 없음이면 별도 reboot·있으면 대상 검토 후 공식 적용이다. 이후 **P1-O3/R2** 새boot current/API/ABI/ALL/runtime·관리/storage·적격 독립 recovery→실제P1 GPU/기존 중앙 비영 정산/다중노드→같은P2/P3/RC·전수다. 실제 firmware/reboot·GPU/회계 수용0·자동 uncordon/Unknown 해제0·source1589/SQL/lock/원본/동결/native/서명/35DB 보존·새pytest 수집/실행/통과0/0/0·전체0·첫 배포판 미완료다.

## v0.633 이력 — 실제 repack 검사·기존 RO 유지·설치 단계 연결

[실제 결과·설치 명령](spark-factory-repack-acceptance-v0633.md)/[증거](../evidence/spark-factory-repack-acceptance-v0633-2026-10-15.json). 사용자 root의 factory +1000/arm64 deb2에서 원래 모듈/문서9개 전체 bytes/SHA/mode/uid/gid·control 전체·원래 dir/root0755를 확인했다. usr-merge 경고는 diversion 표시 줄이며 모듈 누락0다. 최초 dpkg-deb temp 생성은 기존 RO에서 거절·공개 deb2만 새 개발host /tmp로 복사해 검사·RO 우회/키·사용자데이터 반출0이다. 로컬 repack은 vendor 서명/실제 boot 원복이 아니다.

캐시793 full SHA 재검증·WS1 CA/SNI TLS2/cluster UID·Rancher Ready4/원래 WS1 UID·DB UID/Ready·engine6에 양 노드 RW각1을 확인했다. **승인된 Spark 유지보수의 UID/RV CAS·dry-run·단회 intent로 Spark만 cordon(false→true)**·eviction/drain/worker/Longhorn 설정/다른 노드 변경0·자동 uncordon0다. 일반 admission preflight 완화·GPU fence/반환/Unknown180 해제0다. 다음은 SSH/tmux 안에서 GUI stop 성공 후 `sudo apt-get --no-download dist-upgrade`의 사용자 실제 결과이며 아직 설치/GUI/firmware/reboot0이다. 이후 새boot API·ABI·ALL/runtime/독립 recovery→실제P1 GPU/기존 정산/다중노드→같은P2/P3/RC·전수다. source1589/SQL/lock/원본/동결/native/서명/35DB 보존·새pytest 수집/실행/통과0/0/0·전체0·첫 배포판 미완료다.

## v0.632 이력 적용 — 캐시 수용·공식 소형 보관 도구로 원복 준비

[실제 검증·다음 블록](spark-package-cache-acceptance-v0632.md)/[증거](../evidence/spark-package-cache-acceptance-v0632-2026-10-15.json). 사용자 download-only 완료·APT/DPKG 종료를 확인하고 같은 Spark에서 현재 후보793개와 캐시793개/3,578,330,246 bytes의 전체 Size/SHA256을 대조했다. 메모리 APT 표시만·commit/install0·pytest793pass로 세지 않는다. no-download 모의745/48/2/6·실제580.95/6.11/OS7.2.3·기존 boot 유지다. 앞선 cache lock은 작업 종료로 해소·삭제/kill/autoremove0다.

다음 P1-O3/R2는 삭제 예정 factory +1000 모듈2개를 원래 설치 상태의 deb로 보관·검증하는 것이다. 공식 dpkg-repack=1.52의 모의는0갱신/1신규/0제거·의존 추가0이며 승인된 root 터미널용 단일 블록을 제공·실행 결과 미입력이다. 로컬 repack을 vendor 서명/실제 boot 원복으로 승격하지 않는다. 이어 원문key/quarantine·현재 degraded storage/관리→공식 설치/새boot API·ABI·ALL/runtime/독립 recovery→실제P1 GPU/기존 비영 정산/다중노드→같은P2/P3/RC·전수다. source1589/SQL/lock/원본/동결/native/서명/35DB/Unknown 보존·새pytest 수집/실행/통과0/0/0·전체0·첫 배포판 미완료다.

## v0.631 이력 적용 — 인증 복구 수용·다운로드만 먼저

[실제 결과·다음 명령](spark-workbench-key-acceptance-v0631.md)/[증거](../evidence/spark-workbench-key-acceptance-v0631-2026-10-15.json). 사용자 sudo의 공개 키 교체/strict apt update가 오류 없이 완료됐고 agent도 같은 boot의 새 키/원래 백업 SHA·미변경580.95/6.11을 확인했다. cp 호환성 경고는 실패가 아니다. 새 모의745갱신/48신규/2제거/6보류·Rancher Ready4/원래 WS1 UID 유지·Longhorn6은 모두WS1 attached/degraded/양 노드 running replica각6·Spark47/Running42다. 키 복구 대기는 해소됐으나 OS/GPU/회계 변경0이다.

다음 사용자 명령은 `sudo apt-get --download-only dist-upgrade` 한 줄이며 **파일 다운로드만·실제 결과 미입력**이다. 설치/firmware/reboot와 구별한다. 이어 P1-O3/R2 실제 원복/원문key/quarantine·현재 관리/저장소→승인된 공식 유지보수/새boot API·ABI·ALL/runtime/독립 recovery→실제 P1 GPU/기존 비영 정산/다중노드→같은P2/P3/RC·전수다. source1589/직전private29/과거100/기존dump SHA 보존·새pytest 수집/실행/통과0/0/0·전체0·35DB 불변·Unknown180 해제0·첫 배포판 미완료다.

## v0.630 이력 적용 — 저장소 인증은 키 한 파일로 복구·범위 확대 억제

[실제·수정방향](spark-workbench-key-recovery-v0630.md)/[증거](../evidence/spark-workbench-key-recovery-v0630-2026-10-15.json). 사용자 apt 결과의 정확한 만료 키 오류를 공식 NVIDIA 공지와 대조하고 동일 전체 지문/실제 InRelease 서명을 확인했다. 키 복구만을 위해 전체 OS나 저장소 설정5개를 갱신하지 않고 공개 키 한 파일 백업/교체·strict update 블록을 제공·결과 대기다. 새 실제 모의745/48/2/6·OS7.6/580.178/7.0-1019를 기준으로 구 cached 계획을 대체한다. 610강제·서명우회·부분 inventory 합성·새 권위/회계기/선택확대0·source1589/pytest0·실제 OS/GPU0다. 다음 인증 복구→실제원복/원문key/현재관리·storage→공식 유지보수·새boot 실제 API/ALL·독립recovery→P1/기존 비영 정산→같은P2/P3/RC·전수·첫 배포판 미완료다.

## v0.629 이력 적용 — 호환성 원인 분리·범용610 대신 Spark 공식 경로

[실제/수정방향](spark-official-update-compatibility-v0629.md)/[증거](../evidence/spark-official-update-compatibility-v0629-2026-10-14.json). 사용자 이의에 따라 ARMABI/library/kernel/mode를 실제 분리검사했다. ABI 일치·580 부분모드성공/ALL 오류·exact580헤더의ALL부재 및 공식 Spark 최신driver580.159를 확인해 generic610 강제 교체를 기본에서 제외했다. 원인을 GPU고장/AMD로 단정하지 않으며 공식 업데이트만의ALL해결 보장0다. 새 상태권위/회계기/guard완화·단순부분목록 합성0·source1589/새pytest0·제품/Unknown 유지다. 사용자root의 latest apt 계획 → 원문key·quarantine/실제factory원복/관리·스토리지 → 공식 유지보수/새boot API·ABI·ALL/독립recovery → 실제P1/기존비영정산 → 같은P2/P3/RC·전수다. 승인 반복질의/RO우회/선택확대0·첫 배포판 미완료다.

## v0.628 이력 적용 — 복구 표현 결함만 보정·권위/회계 확대 없음

[결함·검증](native-closure-prepared-journal-v0628.md)/[증거](../evidence/native-closure-prepared-journal-v0628-2026-10-13.json). 외부 root 경로가 막힌 동안 독립적인 필수 종료 표현 결함을 보정했다. S1 준비 후 frontend 미시작을 무효과로 표시하지 않고 기존 runtime 시도/false authority/원문 보존을 유지한다. 새 guardian/프로필/회계기/권한0·관련159pass/new5·source3변경/1586보존·실제 제품616/Unknown180 유지·actual OS/GPU0다. 기존 SSH sudo는 여전히 password required·RO 우회0다. 다음 실제 root/원복/원문key → 검토된 actual maintenance/ALL/native/독립 recovery → P1 GPU/기존 비영 정산 → 같은 P2/P3/RC·전수다. 마친 백업/공급/RBAC 반복·선택 확대0·첫 배포판 미완료다.

## v0.627 이력 적용 — 승인된 DB 준비 수행·기존 감사기 재사용

[수용 범위](pilot-maintenance-database-restore-v0627.md)/[증거](../evidence/pilot-maintenance-database-restore-v0627-2026-10-13.json). exact DB 반출/격리 복원 승인으로 해당 대기를 해소했다. 기존 LocalPostgres/restore_database_audit 재사용·새 회계기/권위/복구 프레임워크0·actual pilot local restore/schema062/대조 일치/Unknown180·quarantine·관련17/17pass·전체0다. source1589/제품/보호자료 유지·사용량0/운영 ACL·역할/RPO/RTO/GPU 수용 승격0다. 다음 원문/key 보존·승인된 root 유지보수/실제 원복 → actual ALL/native/독립 recovery → P1 GPU/기존 비영 정산 → 같은 P2/P3/RC·전수다. 완료한 백업/로컬 복원·public archive를 반복하지 않는다.

## v0.626 이력 적용 — 필요한headers만 보정·public자료와 민감반출 권한 분리

[실제cohort](spark-target-package-cohort-v0626.md)/[증거](../evidence/spark-target-package-cohort-v0626-2026-10-13.json). 기존driver/커널 제안에 새headers/common을 명시·real solver exit0/27을 확인했다. 실제installed pubkey와 signed fresh/cached index에서 exact27로 고정하고 개발host private/tmp에 deb27 전체해시를 확인·newhost key/OS/권위0다. 불필요한 latest후보 전환·현재DB 승인거절 우회·같은질문재전송0·source1589/pytest0·제품/Unknown 유지다. 다음 민감backup/격리restore·root원복/허용운영→actual exactcohort build/load/boot·same-node P1→same P2/P3/RC·전수이며 public archive를 완전offline/GPU수용으로 승격하지 않는다.

## v0.625 이력 적용 — 기존 public archive/복구 도구 재사용·민감목적지는 분리

[실제 원복 준비](spark-signed-rollback-preparation-v0625.md)/[증거](../evidence/spark-signed-rollback-preparation-v0625-2026-10-13.json). private/new authority 대신 trusted Ubuntu chain으로 원래driver14+kernel/header/common6을 확인·20개 보존했다. 공개exact +1000 vendor archive와 current factory파일 백업/localreplay를 분리하고 +4 대체/boot원복 승격0다. 기존복구2파일17pass/freshPG 정리·source1589/제품/Rancher4/Unknown180 유지다. 일반OS 승인과 새로운 실제DB 민감payload/localdestination 승인을 구분해 자동검토 거절을 우회하지 않고 specific 질문을 했다. DB접속/dump0·불필요 선택확대0·다음 승인된 민감backup/격리restore·root/coherentmaintenance→same-node P1→same P2/P3/RC·전수·첫배포판 미완료다.

## v0.624 이력 적용 — 받은 유지보수 승인으로 실제 접속 보호 착수

[실제 수용·잔여](spark-maintenance-management-acceptance-v0624.md)/[증거](../evidence/spark-maintenance-management-acceptance-v0624-2026-10-13.json). 사용자 승인/부팅 실패 현장 대응을 연결·Rancher 동일 UID/RV CAS replicas3→4·WS1 실제 Ready/endpoint/TLS2/2/exact backend2/2를 수용했다. 새HA 기능 없이 기존 Deployment/template 재사용·WS2 uncordon/새RBAC0다. old580 archive를 공식 build/Snapshot의 전체SHA/deb로 검증하고 degraded Longhorn6/SSH sudo 요구를 실제 남은 준비로 기록한다. 같은 승인 재질의·partial을 원복성공으로 취급0·source1589/pytest0·GUI/driver/reboot/GPU0다. 다음 승인된 유지보수 원복/백업/root 경로완결→same-node P1→same P2/P3/RC·전수·첫배포판 미완료다.

## v0.623 이력 적용 — updater 실행보다 관리 접속/원복을 먼저 확보

[구체 계획·actual 결과](spark-maintenance-recovery-plan-v0623.md)/[증거](../evidence/spark-maintenance-recovery-plan-v0623-2026-10-13.json). Rancher3 모두Spark/PDB0와WS2 cordon·원복deb cache0를 확인했다. replica3·kernel 파일만으로 가용성/rollback을 승인하지 않고 정확한 archive/boot 경로·workstation1 actual Ready/TLS를 먼저 확보한다. 새 유지보수 승인 응답 없음·OS/uncordon/rollout0·문서/sourceunchanged/pytest0다. 이후 same-node actual P1/독립 복구/기존 정산→same P2/P3/RC·전수이며 선택 기능/새 HA제품을 추가하지 않는다.

## v0.622 이력 적용 — 실제 호환성 실패를 발행 전에 발견

[구현·실제·영향](same-node-driver-readability-v0622.md)/[증거](../evidence/same-node-driver-readability-v0622-2026-10-13.json). AMD610 ALL 통과/ARM580 ALL 거절·GUI 소비자를 actual 진단했다. partial fallback이나 root/desktop whitelist로 완화하지 않고 기존 ABI/hash/current의 non-authority preflight를 ready/발행 전에 연결했다. actual component AMD/ARM 결과·local147/new21pass·제품/SQL/회계 변경0다. 다음 Spark의 GUI·driver/kernel/firmware 교체/필요재시작·Rancher3/47Pod 영향과 롤백 범위를 승인에 연결→same-node actual P1/독립 복구/기존 정산→same P2/P3/RC·전수다. 기존 CAP/mount 승인을 OS disruption으로 확대하지 않고 actual 변경0·oldUnknown/원문 유지·첫 배포판 미완료다.

## v0.621 이력 적용 — 새 실행 조건과 중앙 복구 조건을 분리

[구현·남은 경계](original-failure-central-stop-v0621.md)/[증거](../evidence/original-failure-central-stop-v0621-2026-10-13.json). original current 실패는 새 native 진행을 막지만 known receipt의 기존 중앙 stop은 현재 사용자 권한/CAS/멱등으로 가능하게 연결했다. exclusive/fsync 단회 intent·응답 유실 GET-only·same-port 관찰/같은 native 원복·Unknown 보존이다. 새 authority/accountant/host observer·자동 stop/refund0·181/new18pass·actual/전수0이다. 부모 전체 상실 independent guardian·physical recovery를 완료했다고 하지 않는다. 다음 same-node actual current 제어/qualified prospective gate·독립 recovery→old pilot 보존 수용 경계의 실제 P1→그 동일 설치 P2/P3/RC·전수다. 마친 공급/준비 반복·선택 확대0다.

## v0.620 이력 적용 — 기존 S1 준비 누락을 발행 전에 보정

[구현·남은 경계](first-bootstrap-durable-journal-v0620.md)/[증거](../evidence/first-bootstrap-durable-journal-v0620-2026-10-13.json). 새 authority/회계기 없이 기존 S1 attempt 디렉터리/header를 original 프레임에서 exclusive/fsync 준비한다. 새 versioned checkpoint/fresh poll을 통합 admission에 요구·구형 읽기 호환/새 발행 거절·old/partial 기록 보존이다. 관련274/new38pass·전수0·actual 변경0·oldUnknown180 소급 해제0다. 이번 준비는 early owner-loss guardian이나 물리 반환의 대체가 아니다. 다음 R2 owner-loss 복구/current forward gate→같은 두 노드 실제 P1/기존 정산→그 동일 설치 P2/P3/RC·전수다. 완료 공급 반복·새 GPU 필수화·선택 추가 없이 진행한다.

## v0.619 이력 적용 — 동일 노드 재개·발행 직전 current와 실패 구간 분리

[원인/계획/구현](first-admission-recovery-hardening-v0619.md)/[증거](../evidence/first-admission-recovery-hardening-v0619-2026-10-13.json). 사용자가 복구/위험격리로 재개·기존 TITAN RTX/GB10 재사용을 지정했다. 다른 GPU/클러스터/H200을 필수로 요구하지 않는다. actual DeadlineExceeded·journal 미생성과 정확한 health 예외 부재를 구분하고 original 단회검사의 경합을 각 admission/NP effect 전 same-current로 보정했다. 기존 중앙 Unissued stop/release vs Issued Unknown 경계를 유지·관련176/new11 통과·oldUnknown180/원문/보호 자료 보존이다.

다음 R2는 same-node current 제어 provenance/guardian·내구 early-owner-loss 경로를 기존 S1/authority로 보정한 뒤 독립 예산/자격·forward physical/native gate를 실제 검증하는 것이다. 단순 namespace/tenant 변경·metadata/404·소급원문·자동reset/refund로 해결하지 않고, 불필요한 새 GPU 요구나 마친 공급 반복도 하지 않는다. 새 수용 설치의 P1→그 동일설치 P2/P3/RC·최종 전수 목표는 유지한다.

## v0.618 이력 적용 — 존재하지 않는 복구 입력을 구현으로 조작하지 않는다

[실제 적용성 감사](terminal-unknown-recovery-applicability-v0618.md)/[증거](../evidence/terminal-unknown-recovery-applicability-v0618-2026-10-12.json). current Unknown180·native terminal2·원래 S1 journal 부재와 기존 복구5경로의 필수 입력을 대조했다. 거절 시험10 통과·새 권위/회계/host 변경0이다. 단순 조건 완화/자료 소급/프로젝트 우회를 하지 않고 실제 원래 signed 복구 자료 또는 공유 위험 격리를 입증하는 수용 환경 변경 검토가 필요하다. 기존 GPU/P2/P3/RC 목표는 유지하며 공급/RBAC/완료 로컬 구현 반복으로 첫 배포판 종료를 미루지 않는다.

## v0.617 이력 적용 — 준비물 반복 없이 실제 보정 공급·Unknown 보존

[실제 수용](health-candidate-pilot-acceptance-v0617.md)/[증거](../evidence/health-candidate-pilot-acceptance-v0617-2026-10-12.json). 완료 후보616을 재빌드하지 않고 same-install current/TLS/import/ref-content/CPU/known UID 정리·기존 image-only CAS/Ready4로 소비했다. 설치자 검토 allowlist만 추가·관련304/new10 통과·현재 사용자 GET/Unknown180/예약·non-release 설정 보존이다. original native2 terminal137을 실제 관찰해 더 이상 live로 표시하지 않으며 재기동/FD 재채택·physical 추정0이다. 다음은 terminal/no-Close Unknown의 적격 독립 recovery·실제 P1/정산→same P2/P3/RC이며 마친 공급/RBAC 반복·소급 source/예산 우회0·첫 배포판 미완료다.

## v0.616 이력 적용 — 원문 없는 복구 거절·snapshot 값 분리

[실제 감사·보정](unknown-source-audit-snapshot-v0616.md)/[증거](../evidence/unknown-source-audit-snapshot-v0616-2026-10-12.json). existing raw-copy가 새 Close를 만들지 않는 경계를 실제 source8/raw0/journal2 부재로 확인했고 Unknown·원래 수명을 보존했다. snapshot의 mutable policy alias는 offline 후보 CPU에서 재현해 deepcopy로 분리·기존 health/launch/CAS/회계 경계는 유지했다. 구 recovery172/새 policy136 합산0·failed 후보 보존·target 공급/rollout0·새 authority/SQL/계량0이다. 다음은 corrected 후보 검증과 current independent recovery→actual P1/비영 정산→same P2/P3/RC이며 no-Close를 metadata/empty history/소급 source/예산 우회로 처리하지 않는다. 첫 배포판 미완료다.

## v0.615 현재 적용 — launch와 health의 자원 경합 분리·Unknown 보존

[실제·LOCAL 경계](actual-lws-health-policy-v0615.md)/[증거](../evidence/actual-lws-health-policy-v0615-2026-10-12.json). 실제 LWS/Pod 스케줄 후 health stop·Unknown180을 기록했고 API 부재/미활성화를 물리 반환으로 바꾸지 않았다. 당시 예외 code가 없으므로 정확한 원인 단정0이다. 독립 LOCAL 정상 quota RV/status false-positive를 재현해 health 정책/신원 pin으로 분리하되 최초 launch의 사용량/full 경합·current 권한/UID/CAS/회계/감사를 유지했다. closed internal code만 원자 이력에 추가·비밀/원격본문 배제·새 SQL/권위/회계0이다. related181/new15 pass·actual image586 미배포·Unknown 및 frame2/CPU·NP 보존·close 거절 우회0이다. 다음은 현재 원래 수명·실제 independent recovery 증거, 보정 실제 공급/관측 준비창→actual P1/비영 정산→same P2/P3/RC·전수다. 첫 배포판 미완료다.

## v0.614 현재 적용 — 새 scope의 실제 선택 조건·명시 설치자 보정

[실제 시도·경계](actual-original-namespace-selection-v0614.md)/[증거](../evidence/actual-original-namespace-selection-v0614-2026-10-12.json). 실제 direct original2에서 reserve 전 namespace 선택 불일치를 확인했다. v574의 옛 표지를 새 scope에 이미 적용했다고 가정하지 않는다. universal pilot label이나 공용 webhook 완화 대신 current owner namespace/pinned selector·명시 승인 label의 원래 CAS/불변 intent·응답 유실 GET-only로 연결했고 실제 같은 namespace 표지1개·preflight/placement를 수용했다. native 수명은 같은 handles로 정상 close/독립 read/원래 UID 정리·closed owner 재채택0이다. same Draft/source8/이미지/NP/권한 보존·새 회계/권위/SQL0·related196/new23 통과·GPU/정산과 첫 배포판 미완료다. 다음은 보정된 같은 준비의 한 fresh original 통합→same P2/P3/RC이며 마친 표지/RBAC/공급/standalone 수용 반복0이다.

## v0.613 현재 적용 — 이미 승인한 RBAC 유지·wrapper 없는 직접 전송

[구현·실제 경계](original-installer-transport-v0613.md)/[증거](../evidence/original-installer-transport-v0613-2026-10-12.json). 승인10의 원래 UID/spec를 GET-only로 확인하고 중복 설치0·동일 승인 재질의0이다. 기존 holder/exec 권한의 current 검사와 original child를 공식 startup/same-parent에 직접 연결했다. 중간 private wrapper/closed frame 채택·실패 재기동·자동 종료·새 회계/권위0이다. 기존 승인 host/mount/caps/egress 범위의 Pod2/NP2 server dry-run4·Ready5/policy3/placement2/Draft1 유지·related196/new14 통과다. 준비 증거를 실제 native/GPU/정산으로 승격하지 않는다. 다음은 실제 한 original 통합/독립 정산→same P2/P3/RC·전수이며 마친 공급/권한/standalone 준비 반복0이다.

## v0.612 현재 적용 — 같은 부모에 기존 단계 통합·current 입력만 재수집

[구현·실제 수준](same-parent-current-inputs-v0612.md)/[검증](../evidence/same-parent-current-inputs-v0612-2026-10-12.json). startup/admission/member/observer/native/원복을 기존 port와 순서에 연결하고 private wire를 transcript에 복사하지 않는다. native bootstrap 일부가 미확정이면 새 프로세스/닫힌 owner로 바꾸지 않는다. 실제 새 current 입력에서 양쪽 외부 CNI credential 회전을 원래 CA/native TLS 뒤 SHA 한 필드로만 projection·원문/키/source8 보존이다. related243/new8 통과·actual native frame/GPU/독립 정산 미완료다. 다음은 이 입력과 공식 same-parent의 실제 한 original 통합→same P2/P3/RC이며 공급/권한/standalone 수용 반복0이다.

## v0.611 현재 적용 — 실제 graph에서 기존 관측 준비 경로 재사용

[계약·실제 범위](scheduled-observer-preparation-v0611.md)/[검증](../evidence/scheduled-observer-preparation-v0611-2026-10-12.json). source 등록/CAS/멱등/원자 감사·NRI/publisher journal/UID·원래 reader를 재사용하고 별도 권위/회계/endpoint/SQL을 만들지 않았다. 등록 receipt와 current source 인증, 중앙 operation replay와 unknown Kubernetes no-rePOST, explicit 준비 효과와 read-only Ready, 생성과 known UID 정리를 구분한다. verified transport를 다시 초기화하지 않고 실제 snapshot 두 번을 재읽으며 current project/tenant/graph를 보존한다. related304/new17 통과·실제 pilot GET만·GPU/독립 정산 미완료이며 다음은 공식 한 original 실제 통합→same P2/P3/RC다.

## v0.610 현재 적용 — private 기동 코드 의존 제거·같은 부모 수명 유지

[구현·실제 수준](original-installer-startup-v0610.md)/[증거](../evidence/original-installer-startup-v0610-2026-10-12.json). 기존 검증 native 기동 원문 SHA를 확인해 저장소로 옮기고 고정 대상값을 current 입력/fresh attempt로 연결했다. 현재 코드 exact wire와 기존 OriginalInstallerPort를 같은 Popen/pipe에 묶어 timeout에 wrapper/새 owner를 만들지 않는다. partial write/늦은 준비 응답/identity drift를 구분하며 자동 restart/terminate/환불·새 권위/회계0이다. related298/new34 통과·actual helper import/compile·native main/GPU/정산 미완료다. 다음은 실제 observer preparation/reader·한 original 통합 P1 실행→same P2/P3/RC이고 준비 수용 반복0이다.

## v0.609 현재 적용 — 파일 소유권 유지·승인된 RO helper 읽기 재사용

[계약·실제 범위](original-observer-ready-files-v0609.md)/[검증](../evidence/original-observer-ready-files-v0609-2026-10-12.json). root plan0600을 비root observer/publisher에서 읽게 하거나 coordinator 재시작/파일 mode 변경을 요구하지 않는다. 이미 승인된 RO host helper에서 지정 ready/plan만 원래 dirfd/hash/current UID로 읽고 기존 publisher/barrier callback에 전달한다. 별도 key/export/권한/NP/회계0·실제 helper2 import/compile·related224/new33 통과·GPU/독립 정산 미완료다. 다음은 같은 준비물의 한 original 통합 실제 실행→same P2/P3/RC이며 준비 수용 반복0이다.

## v0.608 현재 적용 — 관측 로컬 읽기와 중앙 읽기의 기존 격리 유지

[구현·경계](original-outbox-publisher-current-v0608.md)/[검증](../evidence/original-outbox-publisher-current-v0608-2026-10-12.json). 기존 observer 정책은 native Kubernetes API만 허용하므로 platform API8443·DNS 허용을 더하지 않았다. 초기화는 observer 내부 원래 signed SQLite/ready 파일에서, 중앙 head/ACK/current는 publisher의 자기 기존 token/CA에서 읽는다. 기존 수명/UID/CAS·barrier callback을 재사용하며 새 회계/권위/권한/host 변경0이다. related450/new14 통과·full17,322 collect-only·actual GPU/정산 미완료다. 다음은 같은 준비물의 한 original 실제 통합 실행→same P2/P3/RC이며 반복 승인/공급·standalone 준비 수용0이다.

## v0.607 현재 적용 — NodeScope와 user scope 분리·기존 journal 재사용

[구현·실제 수용](live-publisher-custody-native-reuse-v0607.md)/[검증](../evidence/live-publisher-custody-native-reuse-v0607-2026-10-12.json). native source8의 실제 등록/authority_binding에 user namespace·policy generation이 없음을 확인해 v606의 선언 재연결 제안을 불필요한 source/key/epoch 회전으로 구현하지 않았다. NodeScope·장치·설치·product UID/principal이 같고 current인 기존8을 재사용한다. actual group/Pod binding을 요구하는 NRI source와 구분한다. 새 executor에는 기존 최소 GET4만 연결했고 publisher4는 새 회계/권위 대신 기존 relay current/CAS/UID 이력을 공유했다. Running/정리와 prefix/물리 권위를 분리한다. 관련436 통과·실제 GPU/정산 미완료이며 다음은 실제 adapter·one-original 통합→same P2/P3/RC다.

## v0.606 이력 적용 — 같은 Draft 유지·광역 권한 대신 공식 scope owner 복구

[실제 수용·실패](current-scope-catalog-acceptance-v0606.md)/[검증](../evidence/current-scope-catalog-acceptance-v0606-2026-10-12.json). 이미 설치된 RBAC10을 미설치로 반복하지 않고 현재8/만료 namespace 소속2 부재를 구분했다. 동일 프로젝트의 공식 새 immutable scope와 기존 exact owner/worker-access·catalog journal로 Ready5/승인10을 수용했다. worker 광역 CREATE·옛 TTL 수정/Unknown 우회0이다. 정책 갱신은 같은 Draft의 불변 계획을 바꾸지 않는 기존 계약을 확인해 Draft 재생성0·policy3/placement2만 current CAS로 연결했다. API/worker 자체 GET/SSAR·dependency/preflight·READ ONLY 중앙0을 확인했으나 실행/물리 권위로 승격하지 않았다. 다음은 새 executor 최소 GET/source 선언 연결→한 original 통합 GPU/독립 정산→same P2/P3/RC이며 마친 scope/RBAC/image 공급 반복0이다.

## v0.605 이력 적용 — 이미지 공급과 만료 사용자 admission 범위 분리

[실제 수용·경계](live-publisher-image-acceptance-v0605.md)/[검증](../evidence/live-publisher-image-acceptance-v0605-2026-10-12.json). user namespace GET 실패를 helper mount 문제로 해석하지 않고 exact URL·actual Absent152/placement inactive를 확인했다. 별도 system/trial image 공급만 current검사를 수행해 완료 후보2를 실제 소비·original UID10 정리·ref/content/CPU를 수용했고 user Ready/물리 반환으로 승격0이다. 비동기 DELETE reply/부재·cursor 완료 후 추가 호출 거절을 보존하고 authoritative snapshot을 읽는 cleanup loop로 수작업 반복을 줄였다. token 만료와 grant변경, readonly 결과 기록 유실과 성공을 구분한다. 제품 source 불변/이번pytest0·이전529pass/17,291 collect-only·source8r2/제품/Unknown 유지다. 다음은 같은 프로젝트의 기존 공식 새 scope/policy/Draft/placement 유효 수명·승인 영향 대조→actual original P1/독립 정산→same P2/P3/RC이며 TTL/SQL/프로젝트 우회·공급/standalone 준비 반복0이다.

## v0.604 이력 적용 — 종료형 재조회와 live 게시·생성과 소비 분리

[계약·실제 경계](live-observation-publisher-v0604.md)/[검증](../evidence/live-observation-publisher-v0604-2026-10-12.json). closed relay의 고정 SHA/기존 central receipt 재조회 계약을 live 원문 POST로 바꾸지 않는다. 기존 flush·원문/archive/ACK 경로에 생성/repair/signing 없는 consumer·bounded publisher를 연결하고 signing key/host root/GPU/RBAC 없는 exact outbox CPU plan으로 영향 범위를 제한한다. 실제 환경/TLS/Draft/Ready13·CNI 외부 SHA 회전 읽기와 local529/신규32·전수17,291 수집만·offline 후보2를 구분한다. 같은 완료 archive의 helper/verifier 오류만 정정·재빌드/guard 완화0이다. 다음은 준비한 후보의 actual 공급·같은 current original 실행/독립 정산→same P2/P3/RC이며, 만료 scope를 arbitrary TTL/Unknown 해제/project 우회로 해결하지 않는다.

## v0.603 이력 적용 — 새 권위 없이 원래 실행·게시 관측 경로 연결

[계약·실패·실제 경계](runtime-serving-original-barrier-v0603.md)/[검증](../evidence/runtime-serving-original-barrier-v0603-2026-10-12.json). 기존 native driver/sequence·lifecycle·outbox/중앙 경로를 직접 연결하고 별도 회계기/authority/endpoint/SQL을 만들지 않았다. timeout은 원래 pending 응답 관찰과 미확정 전송을 구분·효과 재발행/자동 close·refund0이다. 원래 live 관측/ready/plan SHA와 게시 prefix를 사용자 member에 묶되 정상 Running/RV·callback tail을 불필요한 새 source/전체 ACK 조건으로 만들지 않는다. 최종497/신규83 통과·전체17,259 수집만·실제 새 GPU/정산0이다. 다음은 공급/권한/standalone 수명 준비 수용 반복 없이 실제 한 original 수명의 P1→same P2/P3/RC다.

## v0.602 이력 적용 — 준비한 공급물 소비·비동기 정리와 반환 분리

[실제 수용·다음 연결](nri-paired-image-acceptance-v0602.md)/[검증](../evidence/nri-paired-image-acceptance-v0602-2026-10-12.json). 후보2를 재빌드하지 않고 기존 공식 current/권한/TLS/import/ref-content/CPU smoke/UID cleanup으로 소비했다. ARM 비동기 Delete cursor를 같은 original UID 관찰로 이어가고 receipt/부재를 확인하기 전 완료로 표시하지 않았다. CPU/객체 정리를 사용자 반환·정산의 대체로 쓰지 않으며 source8/제품/Unknown·원문/키를 유지한다. source 불변/이번pytest0·다음은 공급된 이미지와 same-original 실제 publisher/NRI/native/GPU·독립 정산 연결→P2/P3/RC이고 새 준비·공급/권한/소스 회전 반복0이다.

## v0.601 이력 적용 — renderer 수용과 실제 canary 진입 분리·움직이는 tail 허용

[구현·검증·경계](nri-live-identity-prefix-v0601.md)/[검증](../evidence/nri-live-identity-prefix-v0601-2026-10-12.json). renderer-only node-v2 수용과 실제 shared-only 신원 거절의 간극을 명시적 프로필/node UID/등록 principal/current API로 닫는다. 기존 게시된 Synchronize prefix의 원문·ACK·current 중앙 검사를 재사용하며 정상 callback 대기를 전체 tail 동결 조건으로 확대하지 않는다. Gap/철회/권위 경계는 낮추지 않는다. related319 통과/전체17,176 수집만·coherent offline 후보2 준비/클러스터 공급0이다. 준비한 후보를 다시 만들지 않고 공식 공급→same-original 실제 P1 실행/독립 정산→P2/P3/RC로 진행한다. 새 회계/SQL/권한/host/source 회전0이다.

## v0.600 이력 적용 — 준비·실행·종료 검사의 순서 연결

[구현·시험·경계](runtime-first-serving-sequence-v0600.md)/[검증](../evidence/runtime-first-serving-sequence-v0600-2026-10-12.json). 기존 admission/API/worker/native·중앙 회계를 재사용해 원래 live frame2와 실제 member/paired Ready/첫 실행 순서를 연결한다. terminal 관측 종료를 첫 Create 전 전제조건으로 삼지 않고 별도 read-only in-flight operational Ready 검사를 추가했다. 중앙 publisher/source 현재성·권위 조건은 낮추지 않는다. 읽기 재관측과 효과 재시도·신규 실행과 같은 원본의 최소 원복을 구분하며 중복 rollback/restart/자동 refund0이다. related353 통과/전체17,150 수집만·실제 통합 GPU/정산 미완료다. 과거 private reference 전체 반복 rehash 대신 이번 변경 외 source·SQL/lock/원본/frozen/native·서명과 tracked 증거를 검증하고 역사 원문은 수정하지 않는다. 다음은 이 순서의 실제 source/publisher/headACK·NRI/native 연결→same P1 실제 GPU/독립 정산→P2/P3/RC이며 권한/공급/standalone custody 준비를 반복하지 않는다.

## v0.599 이력 적용 — 같은 설치 original 수명 검증·일회성 준비와 통합 실행 분리

[실제 수명·다음 실행](runtime-current-original-custody-v0599.md)/[검증](../evidence/runtime-current-original-custody-v0599-2026-10-12.json). 실제 원래 FD frame2와 제한자격/current/template·member 없는 조기 activation 거절·원본 유지·close/namespace원복/credential삭제/UID정리를 수용했다. 아직 사용자 예약/whole/NRI/GPU/정산0·이번pytest0·제품소스 불변이다. 현재 closed metadata를 미래 owner로 채택하지 않고 단순 준비 수용을 반복하지 않는다. 다음은 같은 계약에서 fresh 원본 수명 하나를 reserve→actual member/NRI Ready→whole/GPU→독립 반환/기존 정산까지 유지하는 통합 실행·same P2/P3/RC다. CPU 정리를 Unknown 사용자 정산에 종속시키지 않으며 물리 권위를 낮추지 않는다.

## v0.598 이력 적용 — 외부 CNI 자격 회전과 immutable 원문/owner 분리

[공식 구현·실제 수용](runtime-current-cni-projection-v0598.md)/[검증](../evidence/runtime-current-cni-projection-v0598-2026-10-12.json). 기존 CNI v1 shape/원래 identity/config/ELF/CA/UID·native TLS SSR를 유지하며 credential SHA 한 필드만 read-only 사본에 projection한다. 자격 변경·복사·키/epoch/권한/회계기0이다. actual source8 입력 조합·related315/신규35 통과·전체17,087 수집만·snapshot/live owner/권위 분리다. 다음은 이번 current 입력으로 fresh 원본 FD 수명/원복→actual LWS/NRI/GPU/기존 정산→same P2/P3/RC다. stale 입력이나 완료한 공급/root를 반복하지 않는다.

## v0.597 이력 적용 — 누락 root의 최초 준비와 원래 실행 권위 분리

[구현·실제 검증](runtime-native-root-first-acceptance-v0597.md)/[검증](../evidence/runtime-native-root-first-acceptance-v0597-2026-10-12.json). 같은 승인 platform RW를 exact state로 좁혀 빈 native-runc2를 최초 준비·fsync/current pin·existing/partial/응답 유실 보존/restart 거절을 수용했다. 실제 CPU Pod2 terminal0/독립 전후 read4/UID cleanup4·related239/신규20 통과·전체17,052 수집만이다. 첫 NP dry-run의 빈 배열 생략만 같은 deny-all 표준 표현으로 정정·허용 rule/권한/회계 확대0이다. root 설치 receipt와 actual FD custody/물리 권위를 분리했고 다음은 같은 원본 수명/실패 원복→actual LWS/NRI/GPU/기존 정산→same P2/P3/RC다. 완료한 생성/공급/권한을 반복하지 않는다.

## v0.596 이력 적용 — 역사 private 입력 reader를 공식 읽기 수집기로 대체

[구현·실제 수준](runtime-first-input-collector-v0596.md)/[검증](../evidence/runtime-first-input-collector-v0596-2026-10-12.json). 정상 읽기의 atime와 내용/신원 변경을 구분하되 기존 SHA·owner/mode/link/size/mtime/ctime·dirfd/조상 symlink·원래 kernel 신원 검사는 유지한다. 관련207/신규26 통과·actual 양 노드 입력 성공·native-runc 부재2·전체17,032 수집만·제품/host/권한/회계 변경0이다. 같은 issuer token의 만료와 현재 인가 재검사를 분리했다. 다음은 same-prefix root 최초 준비·fresh FD/원복→actual LWS/NRI/GPU/기존 정산→same P2/P3/RC다. 완료한 RBAC/공급/프로젝트를 반복하지 않고 snapshot/빈 root를 실행·반환 권위로 승격하지 않는다.

## v0.595 이력 적용 — 승인된 기존 권한 계약 실제 공급·동일 설치 유지

[수용·실패 구분](catalog-native-permission-acceptance-v0595.md)/[검증](../evidence/catalog-native-permission-acceptance-v0595-2026-10-12.json). 명시 catalog RBAC10 승인으로 기존 plan/current 검사를 재사용해 설치·재개0·own GET20/SSAR20·CLI non-binding 성공을 수용했다. native GET2 누락은 기존 v564 member-graph-only4/독립 설치 승인 대조·검토 허용 뒤 공급·GET5/SSAR13 수용했다. 최종 wrapper 정리 exit1과 원래 task credential leaf 별도 제거 exit0을 구분한다. 같은 Draft/Ready13/source8r2/image/host·Unknown/중앙0 유지·새 제품 코드/SQL/회계기0·related150 통과·이번 전수0이다. 이전 승인 차단 해소/goal active·다음은 fresh original custody/실패 원복→actual LWS/NRI/GPU·독립 반환/기존 비영 정산→same P2/P3/RC/전수다. 이미 공급한 권한/준비물을 반복하거나 같은 승인을 재질의하지 않는다.

## v0.594 이력 적용 — known catalog 거절은 reserve 전에·관측과 실행 분리

[구현·실패 검증](user-serving-catalog-pre-reservation-v0594.md)/[검증](../evidence/user-serving-catalog-pre-reservation-v0594-2026-10-12.json). 기존 first-admission에 이미 있는 non-binding placement GET을 reserve 앞에 연결해 active 등록·관리자 GET을 catalog 자체 GET 권한으로 오인하지 않는다. 새 정책/권위/회계/permission/endpoint·30초 연장0·positive 뒤 prepare/worker/native 각 current 재심사 유지다. TEST query 누락을 보정·related178/신규16 통과·전체17,006 수집만·actual RO503/예약0이다. 같은 RBAC10 특정 승인 뒤 기존 plan/current·같은 metadata/설치·original custody/member/observer·P1 actual→same P2/P3/RC/전수다. 대기 권한을 우회하거나 승인 없는 grant를 만들지 않는다.

## v0.593 이력 적용 — 공식 metadata 실제 게시·revision 혼동 제거

[실제 등록·새 승인 경계](official-user-serving-foundation-v0593.md)/[검증](../evidence/official-user-serving-foundation-v0593-2026-10-12.json). 이전 정책 승인 대기를 해소해 기존 installed gpuctl로 policy2/Draft1/placement1을 게시했다. profile expected Reserved2와 current Draft1/registry generation0→1의 구분만 help/TEST2에 명시·검증/회계 조건 완화0이다. 실제 own projected route SA GET20=403의 권한 누락은 기존 canonical catalog/current owner plan으로 준비·새 권한 정책을 만들지 않았다. RBAC10 execute는 정확한 영속 권한 승인 부재로 실행 전 거절되어 우회0·grant0이다.

same-install/metadata/image/source/parent를 재사용하며 해당 승인 후 original plan/current execute·actual dependency-check→original custody/member/observer·P1 actual→same P2/P3/RC/전수다. source1547/관련239 통과·전체16,990 수집만·실제 GPU/정산 미수용·Unknown/Credit/quota 변경0이다. 권한 문제가 GPU종류/전원 문제라는 해석이나 관리자 kubeconfig 복사로 단순화하지 않는다. 같은 허용 범위를 재질의하지 않되 다른 영속 권한 묶음을 기존 승인으로 간주하지 않는다.

## v0.592 이력 적용 — 중복 도구 대신 설치된 공식 CLI 재사용

[준비 경로](official-user-serving-cli-preparation-v0592.md)/[검증](../evidence/official-user-serving-cli-preparation-v0592-2026-10-12.json). 이미 존재한 metadata 준비 CLI help6/actual TLS GET4·관련134를 검증해 private mutation driver 대신 공식 경로를 runbook으로 연결했다. 새 제품 도구/코드·정책/권한/예산/host 변경0이다. 승인 대기 쓰기를 우회하지 않고 같은 특정 승인을 기다리며, 이후 기존 same-install original custody/member·NRI/GPU/중앙 정산→P2/P3/RC를 진행한다.

## v0.591 이력 적용 — paired 충돌/필수60초 창만 보정·불필요 예산 변경0

[버전 계약·정정·승인 차단](nri-node-scoped-identity-v0591.md)/[검증](../evidence/nri-node-scoped-identity-v0591-2026-10-12.json). shared 계정 자동 채택/권한 union 대신 닫힌 node-UID 계정 receipt2·100초 관측/150초 Pod를 구현하고 기존8 artifact/Gap·socket 복원을 유지했다. related306/전체16,988 수집만이다. 숨김 Credit/조회 주체별 quota를 재확인해 이미 정상인 예산을 다시 설정하지 않았다. 정책범위 변경은 자동 검토가 프로세스 전에 거절했고 특정 승인을 기다리며, 그 외 로컬 구현/회귀는 완료했다. 다음은 승인된 same-install actual member/observer/GPU/기존 정산→P2/P3/RC다.

## v0.590 이력 적용 — 실제 ARM 차단 원인만 해소·기존 image/root 재사용

[보정·host 범위 대조](arm-live-session-preconditions-v0590.md)/[검증](../evidence/arm-live-session-preconditions-v0590-2026-10-12.json). 실제 GET으로 import와 달리 lifecycle이 ARM을 거절하는 누락을 보정했고, absent journal parent를 같은 승인 exact RW platform-parent 안에서 mkdir1/known UID 정리·독립 stat로 준비했다. 기존/partial 재채택·socket lease·source/epoch/제품 변경0이다. 관련215 통과/전체16,971 수집만·NRI/GPU/정산 미완료다. 다음은 이 existing image/parent를 재사용해 original custody/actual member·first Create 전 observer Ready→실제 관측/GPU/기존 정산→same P2/P3/RC/전수다.

## v0.589 이력 적용 — 타입 오류 보정·공급물 재실행 금지

[타입·실패 계약 보정](arm-offline-typed-streams-v0589.md)/[검증](../evidence/arm-offline-typed-streams-v0589-2026-10-12.json). 타입 오류5 보정·related409/target5 mypy 통과·기존 artifact bytes/readonly 결과를 확인했다. 새 공급·source/epoch/host 변경·cluster 요청0이다. 다음은 same-install original custody/actual admission/member·observer Ready→실제 GPU/raw/headACK/기존 정산→same P2/P3/RC/전수다. 마친 공급/타입 보정을 반복하지 않는다.

## v0.588 이력 적용 — ARM 누락 경로만 versioned 연결·현재 공급물 재사용

[구현·수용 경계](arm-observer-offline-acceptance-v0588.md)/[검증](../evidence/arm-observer-offline-acceptance-v0588-2026-10-12.json). 기존 AMD/legacy v2 조건을 낮추지 않고 ARM offline/v3 current/common validator를 연결했다. ROOT private와 runtime nonroot 읽기 모드를 분리하고 실제 cache canonical ref 누락만 같은 digest alias로 보정했다. 실패 Pod/receipt를 성공으로 바꾸지 않고 새 CPU attempt/원래 UID 정리·같은 제품/source/Unknown을 유지했다. 관련405/전체16,943 수집만이며 NRI/GPU/정산 미완료다.

builder 타입 오류5 보정 후 이미 실제 공급한 ARM image와 same-install/current/source8r2를 재사용해 original custody/actual admission/member/observer Ready→GPU/raw/headACK/기존 정산→same P2/P3/RC를 진행한다. 불필요한 재빌드/회전/별도 설치·안전 경계 완화·선택 확대0이다.

## v0.587 이력 적용 — 준비된 image 소비·기존 공식 CAS 재사용

[실제 수용·다음 필수 경로](prospective-image-pilot-acceptance-v0587.md)/[검증](../evidence/prospective-image-pilot-acceptance-v0587-2026-10-12.json). 검토된 release586만 closed rollout에 연결하고 이미 준비한 image를 재빌드하지 않은 채 같은 설치에 TLS/import/CPU smoke·공식 CAS/Ready/멱등으로 공급했다. 비-release/원래 UID·source8/Unknown·중앙 경계는 유지한다. related364 통과/전체16,885 수집만·actual 관측/GPU/정산0이다. 기존 인증서 TEST의 무작위 이름은 조건 변경 없이 고정 case 이름으로 교정했다.

다음은 같은 image586/Ready13/a762/source8 revision2의 ARM NRI observer 공급→original custody/actual admission/member/observer Ready→GPU/raw/headACK/current·독립 반환/기존 비영 정산→same P2/P3/RC다. AMD 공급물 재빌드·동일 source 회전/별도 설치 반복·안전 경계 완화/선택 확대 없이 진행한다.

## v0.586 이력 적용 — 필요한 공급·같은 신원 CAS만 실행

[실제 수용·미완료 조건](prospective-host-source-acceptance-v0586.md)/[검증](../evidence/prospective-host-source-acceptance-v0586-2026-10-12.json). 필요한 parser/node pin을 payload709의 coherent offline wheel/ELF로 같은 설치의 양 노드 a762에 공급했다. 바뀐 build/manifest만 기존 ID8 CAS1→2로 연결하고 옛 키/epoch/이력·Unknown은 보존했다. actual replay/403/412/401·독립 current·원래 UID 정리·native DB READ ONLY 중복0을 수용했다. 관련479 통과/전체16,875 수집만이며 제품image579/관측·GPU·정산0을 구분한다. 이미 승인된 같은 범위는 재질의하지 않았다.

다음은 준비한 AMD image를 재빌드하지 않고 공식 공급하며 ARM observer를 coherent offline 공급→original custody/같은 설치 admission/member/observer Ready→first actual GPU/raw/headACK/current·독립 반환/기존 비영 정산→same P2/P3/RC다. producer 불변에서 epoch 회전·별도 설치/scope/source ID 반복·역사 backfill/안전 조건 완화·선택 확대 없이 첫 배포판 필수 경로를 진행한다. **첫 배포판 미완료**다.

## v0.585 이력 적용 — strict live 보존·별도 scheduled prospective

[구현·연결](nri-prospective-source-v0585.md)/[검증](../evidence/nri-prospective-source-v0585-2026-10-12.json). 미래 CID를 요구하던 live 계약을 느슨하게 하지 않고 별도 prospective/v1의 현재 scheduled UID/node pin·CID 미포함·history/물리/회계 false를 구현했다. 기존 private creator·wire/stage/outbox/중앙 intake/ACK를 재사용하고 TEST callback의 실제 CID/raw5·유실/재시작/중복0을 확인했다. 관련453 통과·전체16,875 수집만·actual 신규observer/GPU/정산 미수용이다. 다음은 이 필요한 코드 보정의 coherent 공급과 실제 build가 바뀔 때만 same-ID CAS·원문 보존→same-install original custody/admission/observer Ready/first GPU/raw/headACK/기존 정산→P2/P3다. source ID/설치/scope를 반복하거나 old ELF hotpatch/과거 Start로 우회하지 않는다.

## v0.584 이력 적용 — 사전 node pin과 pre-start/post-start 관측 분리

[보정·코드 의존성](nri-prior-node-pin-v0584.md)/[검증](../evidence/nri-prior-node-pin-v0584-2026-10-12.json). fixed workstation1 대신 prior node name/UID/boot/runtime을 현재 exact 대조하고 pin 없는 자동 채택을 거절한다. 기존 Running/Ready/CID live bundle은 유지한다. first Create/Start 관측 전에는 별도 versioned prospective scheduled graph/Pod UID·사전 node pin 준비가 필요하다. 미래CID나 과거 이벤트를 만들지 않고 source8/같은 설치를 재사용한다. 관련262 통과·전체16,812 수집만·actual observer/GPU/정산 미수용이다. 기본 mypy import51오류를 target-only 통과와 구분한다. 다음은 prospective 계약→original custody/같은 설치 admission→observer Ready/first whole/GPU/raw/headACK/기존 정산→same P2/P3다. 조건 완화·새 source/legacy CPU 별도namespace·선택 확대0이다.

## v0.583 이력 적용 — 같은 설치의 FIRST와 권위 생성 분리

[실제 수용](independent-source-first-acceptance-v0583.md)/[검증](../evidence/independent-source-first-acceptance-v0583-2026-10-12.json). 같은 v580/Ready13/a33에 기존 공식 CLI/중앙 경로로 fresh 독립 source8를 최초 준비·등록/replay·빈 outbox/current 수용했다. 옛 source/누락을 새 DB에 소급하거나 source 회전/재설치로 우회하지 않았다. 실제 current-admin-before-replay403×8·staleCAS412×8·등록/감사/멱등중복0·원래 UID Pod-first 정리·독립 전후 reopen을 확인했다. 빈 FIRST는 allocation/fence/raw/GPU/정산 권위가 아니다. 관련385 통과·전체16,787 수집만이다. 다음은 **이 source8와 같은 설치/prefix**의 prospective NRI/observer/publisher·original full lifetime·실제 raw/headACK/current/GPU/기존 정산→same P2/P3이며 준비/회전/재공급 반복·선택 확대·동일 승인 재질의0·첫 배포판 미완료다.

## v0.582 이력 적용 — 준비물 재사용·한 번의 host 공급과 분리된 권위

[실제 수용](independent-host-acceptance-v0582.md)/[검증](../evidence/independent-host-acceptance-v0582-2026-10-12.json). 같은 v580/Ready13·이미 준비한 capsule을 재빌드 없이 양 노드 a33 prefix에 공식 공급했다. 설치·layout/CNI/archive readback과 원래 UID 임시 정리를 완료했다. 기존 CNI 자격 외부 회전은 원래 identity/config/CA·actual TLS principal을 확인한 뒤 기대 SHA만 갱신하고 복사하지 않았다. host 공급을 native/GPU/정산 권위로 승격하거나 옛 source를 새 DB에 backfill하지 않는다. 관련311 통과·전체16,787 수집만이다. 다음은 **이 설치·이미 설치한 prefix**의 fresh source8/NRI/publisher·full lifetime·GPU/기존 정산→same P2/P3이며 재공급/새설치/선택 확대/같은 승인 질의0·첫 배포판 미완료다.

## v0.581 이력 적용 — 같은 scope의 공식 복구·안전한 로컬 진단

[실제 복구·제한 자격](independent-scope-recovery-v0581.md)/[검증](../evidence/independent-scope-recovery-v0581-2026-10-12.json). 종료중 worker와 Apply 경쟁의 원래 Failed/Unknown을 보존하고 같은 scope를 현재 관리자 reconcile/공식 owner로 Ready13 수용했다. root 조건을 완화하거나 SQL/새scope/예산 우회하지 않는다. 알려진 로컬 Problem code만 출력해 현재 상태 원인을 식별하고 비밀/원격/미지 상세는 숨긴다. scoped GET/DELETE worker 접근과 실제 SSR2/SSAR15를 수용했다. 현재73 회귀 통과·전체16,787 수집만이며 host capsule은 준비/실제설치0이다. 다음은 같은 설치/Ready13/준비물의 host/source/NRI/실제 GPU·정산 연결→P2/P3, 새설치/선택 확대0·첫 배포판 미완료다.

## v0.580 이력 적용 — 독립 설치 수용·불확실 CREATE 재발행 금지

[실제 수용](create-only-independent-install-v0580.md)/[검증](../evidence/create-only-independent-install-v0580-2026-10-12.json). 승인된 별도 v0580 설치에 고정 제품v579를 공급해 실제 migrate→owner bootstrap→check/5역할·Ready4/TLS·설치 CLI 신원을 수용했다. 공식 도구는 create-only/current 권한·UID·불변 journal을 재사용하고 intent+부재를 자동 재CREATE하지 않는다. 기존 두 pilot/Unknown/source/원문은 보존하며 새 회계/SQL/physical 권위0이다. 관련78 통과·전체16,775 수집만이다. 다음은 **같은 v0580 설치**의 scope/host/source/NRI/publisher→실제 GPU/독립 증거/기존 정산/다중 노드→같은 P2/P3이며 또 재설치/준비 반복으로 대체하지 않는다. 첫 배포판 미완료다.

## v0.579 이력 적용 — 서로 다른 신원 영역의 정확한 연결

[구현·실제 범위](node-authority-bindings-v0579.md)/[검증](../evidence/node-authority-bindings-v0579-2026-10-12.json). native bootstrap binding은 노드별, NRI binding은 live observation bundle별이다. 서로 다른 값이라는 이유만으로 거절하던 조건을 제거하되 원래 불변 NRI pin·exact boot/실행 신원·within-node native scope/devices/binding과 독립 source/key를 강화했다. closed v2/legacy v1 보존·같은 중앙 원자 정산·현재성/CAS/감사 재사용·새 회계/SQL/권위0이다. 관련239 실행/통과·전체16,744 수집만이며 실제 보정 미설치/raw0/Unknown 보존이다. 다음은 이미 승인된 기존 pilot 보존/독립 신규 설치의 대상·민감 목적지·host 변경분 대조와 coherent 공급→prospective 실제 native/NRI/계량/full lifetime·GPU/정산/다중 노드→same-install P2/P3다. 과거 누락 소급·새project 예산 우회·선택 확대0, 첫 배포판 미완료다.

## v0.578 이력 적용 — 현재성의 진짜 입력·노드별 native binding

[실제 가능성·예산 gate](user-serving-authority-feasibility-v0578.md)/[검증](../evidence/user-serving-authority-feasibility-v0578-2026-10-12.json). 원래 source8의 등록/pin은 current이지만 raw/ACK0이며 기존 tenant Unknown409를 확인했다. 권한/부재/새source로 과거를 보완하지 않는다. 첫 admission은 기존 비변경 예산 미리보기를 예약/네트워크 전에 검사하고 실제 reserve의 현재 심사를 유지한다. 실제 native binding은 per-node인데 relay/중앙 usage/bridge가 global equality를 요구하는 불일치를 재현했다. 다음 필수 구현은 within-node exact 결합을 유지하는 node-binding map·닫힌 versioned receipt와 기존 중앙 원자 경로의 일관 연결이다. old receipt/이력·Unknown 보존·선택 확대0이며 실제 GPU/반환/비영 정산·same P2/P3는 남는다.

## v0.577 이력 적용 — 같은 설치의 실제 공식 cleanup

[실제 범위](user-serving-cleanup-pilot-acceptance-v0577.md)/[검증](../evidence/user-serving-cleanup-pilot-acceptance-v0577-2026-10-12.json). 제품imagev0.576/source18d88f7을 offline·TLS/import/ref/content·CPU smoke·기존4Deployment/Secret CAS/Ready로 공급했다. 실제 기존 Unknown의 공식 owner stop·관리자 cleanup UID 복구/CLI replay·비관리자403, 기존 Delete journal의 Unknown→Done/epoch3와 중앙 ApiAbsent/ExecutionUnknown6·Unknown 예약/Credit 보존을 수용했다. API404/Pod0와 cleanup UID는 물리 반환/fence/정산이 아니다. 현재 attempt 독립 authority/raw/headACK/current·적격 기존 정산→GPU/다중 노드→같은 설치 P2→P3가 남는다. 새 Draft/project/source 우회·선택 확대0이다.

## v0.576 이력 적용 — cleanup와 새 기동 분리

현재 구현/실제 상태는 [status](status.md)와 [공식 Unknown 객체 UID 복구](user-serving-cleanup-object-recovery-v0576.md)를 우선한다. 취소된 Unknown의 cleanup UID와 기존 조건부 Delete를 연결하되 Create Unknown/물리 반환/회계는 별도로 유지한다. 만료 launch 조건을 cleanup에 요구하지 않고, 현재 관리자·명령 lease·원래 manifest/namespace·두 GET·네트워크 뒤 CAS·멱등 감사는 보존한다. 실제 API/worker 공급과 해당 원래 실행 수용 후 독립 적격 반환/정산을 검증한다. 아래 과거 다음 작업/공급 완료를 반복하거나 새 Draft/source로 우회하지 않는다.

## v0.571 이력 — 정리·원본 수명 보정의 양 노드 실제 공급

[실제 계약·다음 실행](runtime-current-retention-host-supply-v0571.md)/[검증](../evidence/runtime-current-retention-host-supply-v0571-2026-10-12.json). 기준 `17bfe26` / schema062. v568 빈 parent 정리와 v570 불확실 drain의 원본 프로세스 보존을 같은 source570의 offline v6 wheel7·payload706·source-bound whole ELF6으로 양 노드의 새 불변 prefix `runtime-pilot-461732e457f0954641bb39256a3313f8`에 공급했다. 실제 CLI27/arch·전체 payload/layout/CNI/archive·옛 설치18/14·원문343/84·원래 키를 검증했다. 같은 source ID/principal/scope/device의 material v2 CAS AMD12→13·ARM3→4 각4, exact replay·FIRST/current·old token401/stale CAS412 각8과 원래 UID 정리 후 독립 current8을 수용했다. 빈 source/ACK는 allocation/fence/물리 반환 권위가 아니다.

최종 관련16파일 **526 수집/실행/통과**(신규0·JUnit 692.308초·동일 source/collection-JUnit exact·fail/error/skip0), 전체576파일 **16,522 수집만/전수 실행0**이다. 앞 sandbox 실행526의 247 통과·35 실패·244 setup 오류는 보존하며 최종에 합산0이다. 같은 kernel inspector의 실제 자기 신원은 sandbox에서 거절/기존 로컬 환경에서 수용됐고 guard 완화0이다. 제품/TEST 소스1527 변경0·native70·SQL/lock63·원본11/frozen45·직전39증거/private5952·서명 이력을 보존했다.

임시 CPU Pod4/정책4만 원래 UID 조건으로 정리했다. 독립 RO helper가 옛 S1 전체 상태/Unknown false·원래 host history 파일과 native-root pin·빈 상태를 재확인했다. 제품 image523·제품4/Secret/API·DB Pod/node/helper·Ready3/placement2/Draft1/policy2/Credit·native DB TLS READ ONLY 중앙0은 유지했다. 설치 코드는 source570이며 개발 기록571과 구분한다. 기존 material v2는 새 epoch별 signing key/token/material/source8을 생성하고 옛 파일·native key는 보존했다. 새 RBAC/native key 회전/CNI ADD·DEL/SELF·S1·native daemon/whole·kubelet route·signal/GPU·사용자 group·예약0, 보존35DB·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 설치570/source13·4와 같은 current scope3/placement2를 재사용한다. 예약 전 자동화와 fresh original manager/primary/kubelet 전 수명 → 공식 actual group/Pod member wire·checked 전환/실패 원복·first whole/SELF/GPU → 독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 공식 사용자/복구 → P3 운영/RC/최종 전수다. 새 결함이 없는 공급/metadata 준비 반복·같은 승인 재질의·새 owner/profile/회계기0이다. 불확실 원본 보유는 복구 완료가 아니다. **실제 GPU·정산과 첫 배포판은 미완료**다.

## v0.570 이력 — 불확실 drain의 원본 프로세스 수명 보존

[구현·증거 경계](runtime-uncertain-process-retention-v0570.md)/[검증](../evidence/runtime-uncertain-process-retention-v0570-2026-10-12.json). 기준 `652a9cc` / schema062. 최초 whole/기존 Owned frontend의 drain 실패 후 전역 목록에 원본을 넣고 오류를 반환하면 공식 자식의 SystemExit가 FD·객체를 소실시킬 수 있는 경로를 보정했다. 같은 원래 tuple/ExitStack을 현재 프로세스·호출 frame에 유지하고 SIGINT/TERM·interrupt/SystemExit·진단 sink 유실·전역 목록 소실을 종료/반환으로 사용하지 않는다. 새 기동·재시도·timeout 해제·자동 native 정리·새 owner/profile/source/journal/회계기0이다. 정상 종료·기동 전 거절과 기존 현재 권한/CAS/불변 이력/중앙 usage/release·원장·Credit는 유지한다. 보유는 복구·GPU 반환 완료가 아니며 SIGKILL/host loss에도 영속 수명을 보장하지 않는다.

최종 관련9파일 **289 수집/실행/통과**(신규19·JUnit 461.641초·동일 source/collection-JUnit exact·fail/error/skip0), 전체576파일 **16,522 수집만/전수 실행0**이다. 신규19는 실제 로컬 isolated 자식·original pidfd/private FD/원래 stack 미종료를 대조했다. lifecycle/native/permission 양성은 TEST이고 SIGKILL은 정확한 자기 disposable 자식 종료에만 사용했다. 초기31·source drift 예비 관련 실행/16,517 수집은 최종에 합산0이다. source1527 중 기존 제품2/TEST2 수정·TEST1 추가, 다른 기존1522/native70·SQL/lock63·원본11/frozen45·서명 이력·직전38증거/private5896 보존·자체 /tmp PG 잔존0이다.

실제 pilot은 API/CLI TLS·native DB TLS READ ONLY만 수행했다. 제품4/Secret/API·DB Pod/node/helper·같은 Ready3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0을 전후 확인했다. 제품 image523·host source566/payload706은 변경하지 않았다. 보정570은 미설치이며 actual native/whole/GPU 기동·kubelet signal·source CAS/FIRST/rawACK·host/RBAC/Pod 변경0이다. 보존35DB·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 v568/v570 보정을 한 coherent offline 공급물로 연결하되 옛 prefix/원문·키·source ID/이력은 보존한다. 같은 current scope/placement의 예약 전 준비 → 공식 actual group/Pod·원래 manager/primary/fresh kubelet 전 수명·checked 전환/실패 원복·first whole/SELF/GPU → 독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 완료한 metadata/준비 반복·같은 승인 재질의·선택 기능 확대0이다. **실제 GPU·정산과 첫 배포판은 미완료**다.

## v0.569 이력 — 실제 제한 native 자격·예약 전 원본 준비

[실제 범위](runtime-native-pre-reservation-custody-v0569.md)/[검증](../evidence/runtime-native-pre-reservation-custody-v0569-2026-10-12.json). 기준 `1d545ab` / schema062. 같은 설치566/source12·3에서 AMD/ARM의 fresh original credential FD·manager/primary/kubelet 수명을 유지하며 native TLS SSR, SSAR22(허용8/거절14), 지정 GET5와 current poll 각2를 수용했다. 현재 설치/layout·plugin·kubelet 자원/보안/DNS/mount 입력으로 예약 전 template2를 작성했다. 미래 group/Pod selector·binding·deadline은 만들지 않았고 prepared hash는 실행 권위가 아니다. 기존 작성기/중앙 usage/release·원장·Credit 재사용·제품/시험 소스 변경0·새 profile/source/회계기0이다.

원래 세션2는 자격 만료 전 정상 exit0/FD 종료/namespace 복원했다. 같은 격리 emptyDir의 exact 임시 leaf14(자격10 포함)·원래 UID/RV CPU Pod2/정책2를 정리했다. 승인된 같은 클러스터 native Service443/endpoint6443만 한정 egress에 연결했다. 새 RBAC/Secret/hostNetwork/privileged0이다. current prefix의 native-root0700 두 개는 원래 pin·빈 상태로 보존했다. 독립 RO helper의 직전 S1 불변 이력/Unknown false·source current8·원문28/layout29/키/CNI/archive·제품4/Secret/API·DB Pod/node/helper·Ready3/placement2/Draft1/policy2/Credit·중앙0을 재확인했다. 이번 SELF/S1/native daemon/CRI/CNI/BPF/GPU/route/signal/group/예약0이다. 닫힌 actor를 다음 owner로 채택하지 않는다.

최종 관련6파일 **192 수집/실행/통과**(신규0·JUnit 208.977초·동일 source/collection-JUnit exact·fail/error/skip0), 전체575파일 **16,503 수집만/전수 실행0**이다. source1526/native70·SQL/lock63·원본11/frozen45·서명 이력·직전37증거/private5727 보존·자체 /tmp PG 잔존0이다. 제품 image523·host source566/payload706은 개발569와 구분한다. 보존35DB·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 같은 설치/source/scope/placement에서 공식 actual group/Pod member wire와 fresh original full execution/SELF/whole을 연결하고 원래 kubelet의 checked 전환·실패 원복을 수행한다. 완료한 예약 전 준비/metadata 기동/공급 반복·guard 완화·같은 승인 재질의0이다. actual GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. **실제 GPU·정산과 첫 배포판은 미완료**다.

## v0.568 이력 — 실제 원본 자격·SELF 수명과 중지된 빈 parent 정리

[구현·실제 범위](runtime-original-live-custody-empty-parent-v0568.md)/[검증](../evidence/runtime-original-live-custody-empty-parent-v0568-2026-10-12.json). 기준 `450edc8` / schema062. AMD/ARM의 실제 한정 자격 private FD·original PID1 manager/primary stream/kubelet pidfd를 같은 actor에 유지하고 native13·현재 bootstrap·SELF·daemon Known·current poll 각2·원래 daemon Exited0/namespace 복원을 수용했다. 같은 승인 Rancher 목적지·격리 emptyDir만 사용·새 RBAC0이다. 중지된 빈 bootstrap parent 정리는 metadata/rootful 두 프로필의 exact host operations·Known/Exited0·현재 invocation/cgroup empty·원래 JobRemoved·CAS/불변 이력을 그대로 요구한다. member/GPU/creator/root/Unknown·fence/물리 반환·Credit 조건은 완화하지 않았다.

양 노드 실제 parent JobRemoved done과 독립 RO helper의 같은 S1/Unknown false·source12/3 TLS current8·원문/키/CNI/archive 유지·임시 Pod/정책 부재/host mountpoint empty를 확인했다. 임시 자격 leaf12·CPU Pod2/정책2만 원래 신원으로 정리했다. 제품 image523·host source566/payload706은 불변이며 보정 cleanup module만 검증 SHA의 메모리에서 실행했다(새 wheel 설치 아님). original actor는 CLOSED·재채택 불가다. 제품4/Secret/API·DB Pod/node/helper·Ready3/placement2/Draft1/policy2/Credit·native DB TLS READ ONLY 중앙0을 유지했다.

최종 관련9파일 **331 수집/실행/통과**(전체 수집 순증31·JUnit 260.660초·경고2·fail/error/skip0·동일 source/collection exact), 전체575파일 **16,503 수집만/전수 실행0**이다. 집중112·source drift 예비300은 합산0이다. source1526의 기존3파일만 변경·native70/SQL·lock63/원본11/frozen45/서명 이력/직전36증거/private5541 보존·자체 /tmp PG 잔존0이다. 수동 SQL·보존35DB·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 같은 설치566/source12·3/Ready3/placement2를 재사용해 official actual group/Pod wire와 한정 native Kubernetes/operator 자격을 **예약 전에** 준비한다. 종료한 actor/S1 owner 채택·완료한 metadata-only 기동 반복 없이 별도 fresh S1 attempt의 한 original full execution+whole frontend+SELF를 연결한다. actual CRI/OCI·조건부 원복·GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 같은 승인 재질의0·선택 기능 확대0·**첫 배포판과 실제 GPU/반환/정산은 미완료**다.

## v0.567 이력 — 최신 kubelet 작성기 양 노드 공급·같은 source 현재성

[실제 범위·다음 절차](runtime-coherent-kubelet-host-acceptance-v0567.md)/[검증](../evidence/runtime-coherent-kubelet-host-acceptance-v0567-2026-10-12.json). 기준 `e8d6c1c` / schema062. 현재 source566의 wheel7·payload706과 새 whole ELF6을 공식 offline v6로 양 노드의 새 불변 prefix `runtime-pilot-9498dfbeddcfeee9ac3d7ae3fb0b76fe`에 설치했다. 실제 CLI27/arch·전체 payload/layout/CNI/archive·옛 설치17/13·원문315/56·키를 검증했다. 같은 source ID/principal/device/scope의 material v2 CAS AMD11→12·ARM2→3 각4·exact replay·FIRST/current·old token401/stale CAS412 각8을 수용하고 원래 UID 정리 뒤 독립 current8을 재확인했다. source 초기화/빈 ACK는 allocation/fence/반환 권위가 아니다.

이번 관련7파일 **237 수집/실행/통과**(신규0·75.431초·경고2·fail/error/skip0·동일 source/collection-JUnit exact), 전체575파일 **16,472 수집만/전수 실행0**이다. source1526/native70·SQL/lock63·원본11/frozen45·서명 이력·직전35증거/private4953 보존이다. 실제 CPU Pod4/정책4만 알려진 UID로 정리했다. 제품 image523·제품4/Secret/API·DB Pod/node/helper·Ready scope3/placement2/Draft1/policy2/Credit와 native DB TLS READ ONLY 중앙0은 유지했다. 새 RBAC/원래 키/CNI 실행·kubelet signal·GPU·수동 SQL·보존35DB·Unknown/Credit/slot 강제 해제0이다. 과거 scope GET 오류·필수 CLI 인자 누락·다른 설치 Pod 존재 거절은 변경 전에 보존하고 guard를 낮추지 않았다.

**다음 개발·시험:** P1-O3 설치566/source12·3과 같은 Ready3/placement2를 재사용한다. 한정 live Kubernetes/operator 자격 custody·fresh original SELF/caller·manager/primary/kubelet 전 수명 → 공식 실제 group/Pod·full CRI/OCI·first whole/Owned·조건부 원복 → GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 종료한 actor/SELF 채택·완료한 작성기/공급 반복·같은 승인 재질의0이다. **실제 GPU/반환/정산과 첫 배포판은 미완료**다.

## v0.566 이력 — 독립 kubelet 보안·DNS·mount 입력 연결

[구현·실제 경계](runtime-independent-kubelet-fields-v0566.md)/[검증](../evidence/runtime-independent-kubelet-fields-v0566-2026-10-12.json). 기준 `0146227` / schema062. 기존 compiler에 독립 보안·DNS·known mount 작성기와 `--prepare --kubelet-inputs`를 연결했다. fsGroup 보조 그룹·AppArmor 필드 부재·CPU thermal masked 경로·최종 SELinux 활성 조건을 정확히 작성한다. 기존 정책 덮어쓰기·received CRI/Pod 정책 채택·guard 완화·새 source/profile/권위 journal/회계기0이다.

원래 kubelet PID/start ticks/실행 파일과 pidfd를 유지해 읽은 입력에서 AMD thermal16·ARM0, host search `.`와 양 노드 SELinux 비활성을 확인했다. 최종 owner-root pure 준비2가 통과했다. 영구 image523/host557(payload705·source11/2)·RBAC/Secret/Pod·native/signal/GPU/DB 변경0이며 actor/SELF는 CLOSED다. 실제 full CRI/Allocate/GPU/적격 반환/비영 정산 수용은 아니다.

최종 관련13파일 **670 수집/실행/통과**(신규63·JUnit235.22초·경고3·fail/error/skip0·source1526/collection exact)다. 전체575파일 **16,472 수집만/전수 실행0**이다. 초기196·보정 전662 통과/16,464 수집은 합산0·새 /tmp DB fixture 종료다. 공식 user API/CLI TLS·gp_api native DB TLS READ ONLY의 동일 Ready scope3/placement2/Draft1/policy2/Credit·중앙0·제품4/Secret/API·DB Pod/node/helper 유지다. 다른source1523/native70·SQL/lock63·원본11/frozen45·서명 이력·직전 private4808 보존·보존35DB/Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 한정 live Kubernetes/operator 자격 custody·fresh original SELF/caller·manager/primary/kubelet 전 수명 → 한 coherent 공급/current → 공식 실제 group/Pod·full CRI/OCI·first whole/Owned·조건부 원복 → GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 완료한 resource/CDI/control/security/DNS/mount 작성기 반복 확장·같은 승인 재질의0·첫 배포판 미완료다.

## v0.565 이력 — 독립 plugin 제어 환경·원래 중앙 program 연결

[구현·실제 경계](runtime-device-plugin-controls-program-v0565.md)/[검증](../evidence/runtime-device-plugin-controls-program-v0565-2026-10-12.json). 기준 `55c3239` / schema062. 독립 세 bool flag로 정확한 `NVIDIA_GDRCOPY/GDS/MOFED=enabled`만 작성하고 기존 manager `gpu.runtime_environment`를 원래 startup·ServingProgram·full CRI·최종 OCI 검사에 연결했다. 받은 요청에서 정책을 만들지 않고 누락/추가/변경/중복·중앙 env 충돌·고정 후 drift를 거절한다. 원래 중앙 draft/intent hash·current/CAS/멱등성·불변 이력·usage/release/원장/Credit·원자 회계/감사 유지·새 source/profile/권위 journal/회계기0이다.

양 노드 원래 plugin PID1 실행 파일/argv·allowlisted flag 환경·동일 바이너리 기본값을 독립 읽어 세 flag=True를 확인했다. 직전 후보의 제어 literal3만 추가한 owner-root pure 준비2가 통과했다. Allocate RPC·RDMA/device/hook/native 권위·실제 GPU/반환/정산 수용은 아니다. 제품 image523/host557(payload705·source11/2) 설치는 그대로이고 original actor/SELF는 종료 상태다. 같은 승인 재질의·plugin DS/host/권한/GPU/DB 쓰기·새 source current 수용0이다.

최종 관련15파일 **625 수집/실행/통과**(507+118·신규61·JUnit511.08초·경고4·fail/error/skip0·source1525/collection exact)다. 전체574파일 **16,409 수집만/전수 실행0**이다. 초기1fail/93pass·보정94pass 합산0·원래 producer 고정 전 TEST 입력 순서만 보정·guard 완화0·새 /tmp DB fixture 종료다. 다른source1518/native70/SQL·lock63/원본11/frozen45/서명 이력/직전 private4720 보존이며, 공식 user TLS·gp_api native DB TLS READ ONLY의 동일 Ready scope3/placement2/Draft1/policy2/Credit·중앙0·제품4/Secret/API·DB Pod/node/helper를 확인했다. 보존35DB·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 남은 독립 security/DNS/mount·full actual CRI/OCI·한정 live Kubernetes 자격 custody를 연결한다. 완료 control/GET/source 공급 반복·새 사용자 Draft/placement 생성0이다. fresh original SELF/manager-primary-kubelet 전 수명과 한 coherent 공급/current → 공식 actual group/Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 선택 기능 확대0·첫 팀 사용 배포판 미완료다.

## v0.564 이력 — 실제 member GET 연결·MOFED metadata 권위 분리

[구현·실제 경계](runtime-member-reads-mofed-metadata-v0564.md)/[검증](../evidence/runtime-member-reads-mofed-metadata-v0564-2026-10-12.json). 기준 `50970d6` / schema062. 기존 scope/catalog/current·불변 install journal로 실행 SA의 자기 namespace StatefulSet·지정 RuntimeClass **GET-only4개**를 실제 설치·보존했다. reopen POST0·현재 권한/UID 재검사, native TLS SSR1·SSAR22(허용8/거절14)·지정 GET5(200·UID 일치)를 확인했다. list/watch/write·다른 대상·Secret/Pod 생성 권한은 추가하지 않았다. 같은 승인 재질의0이다.

기존 CDI 비교기에 명시적 `mofed_metadata_only=True`의 정확한 ARM 추가 이름 하나만 허용했다. legacy·full GPU UUID/ordered opaque/S1·중앙 환경/usage/release/원장/Credit·현재 권한/CAS/멱등성·불변 이력·원자 회계/감사를 유지했다. 실제 양 노드 pure 정적 준비2가 통과했지만 RDMA/device/hook/mount/env/OCI 권위는 추가0이다. original actor/SELF는 종료 상태이며 제품 image523/host557(payload705·source11/2) 설치 변경0·full actual CRI/OCI/GPU/반환/정산 수용은 아니다.

최종 관련12파일 **448 수집/실행/통과**(434+14·신규55·JUnit306.82초·경고4·fail/error/skip0·source1523/collection exact)다. 전체573파일 **16,348 수집만/전수 실행0**이다. 초기 실패2+3·중간44/51/92pass 합산0·새 /tmp DB fixture 종료다. 다른source1517/native70/SQL·lock63/원본11/frozen45/서명 이력/직전 private4584를 보존했다. 제품4/Secret/API·DB Pod/node/helper·같은 Ready scope3/placement2/Draft1/policy2/Credit·native DB TLS READ ONLY 중앙0을 확인했다. private relay pidfd 종료/port 폐쇄·임시 shm token 정상 정리 확인, host/GPU/DB 쓰기·보존35DB/Unknown/Credit/slot 강제 해제0·이번 fresh source TLS current 수용0이다.

**다음 개발·시험:** P1-O3 device-plugin 제어 환경의 독립 중앙 program 계약·security/DNS/mount·전체 실제 CRI/OCI·한정 live Kubernetes 자격 custody를 연결한다. fresh original SELF/manager-primary-kubelet 전 수명과 한 coherent 공급/current → 공식 actual group/Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 완료 GET/source 공급 반복·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.563 이력 — 실제 device-plugin CDI 계약·실행 계정 TLS 검증

[구현·실제 경계](runtime-device-plugin-cdi-access-v0563.md)/[검증](../evidence/runtime-device-plugin-cdi-access-v0563-2026-10-12.json). 기준 `3c86f28` / schema062. 원래 CDI 비교기에 명시적 `k8s.device-plugin.nvidia.com/gpu=` qualifier만 추가했다. legacy 기본값·전체 ordered opaque/S1·현재 권한/CAS/멱등성·중앙 usage/release/원장/Credit는 유지·새 profile/source/회계기0이다.

현재 plugin/CDI/GPU mapping을 독립 읽어 AMD pure 정적 준비1을 수용했으나 ARM의 실제 `mofed=all` 추가 class는 기존 guard로 거절했다. 기존 실행 SA의 native TLS SSR1·SSAR13과 named GET4(200·UID 일치)를 확인했다. 지정 RuntimeClass GET403·자기 namespace StatefulSet GET 거절이 남는다. 진단 오류와 임시 shm token 파일1의 정확한 SHA/owner/0600 제거·최종 정상 정리도 보존했다. 제품 image523/host557(payload705·source11/2)·종료한 actor를 구분한다. 새 RBAC·host 쓰기·설치/GPU/예약/DB 변경0이며 실제 first whole/Owned·물리 반환·정산 수용은 아니다.

최종 관련10파일 **558 수집/실행/통과**(신규37·188.00초·경고2·fail/error/skip0·동일 source·collection/JUnit exact)다. 전체571파일 **16,293 수집만/전수 실행0**이다. 초기95·정렬 전558을 합산0·새 /tmp DB fixture 종료·다른source1519/native70/SQL·lock63/원본11/frozen45/서명 이력/직전 private4478 보존이다. 최종 공식 user TLS·gp_api native DB TLS READ ONLY의 같은 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0·제품4/Secret/API·DB Pod/node/helper를 확인했다. 보존35DB·Unknown/Credit/slot 강제 해제0·이번 fresh source TLS current 수용0이다.

**다음 개발·시험:** P1-O3 지정 RuntimeClass·namespace StatefulSet GET-only를 기존 공식 scope/catalog/current/CAS에 연결하고 ARM 추가 CDI의 opaque 비교와 OCI/RDMA/device 권위를 최소 계약으로 분리한다. 남은 독립 security/DNS/mount/full CRI·OCI·live 자격 custody → fresh original SELF/manager-primary-kubelet 전 수명 → 예약 전 검사/공식 actual group·Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 → P3 운영/RC/최종 전수다. 같은 승인 재질의·완료 공급 반복·선택 기능 확대0·첫 팀 사용 배포판 미완료다.

## v0.562 이력 — 독립 Guaranteed 자원 작성

[구현·운영 계약](runtime-independent-guaranteed-resources-v0562.md)/[검증](../evidence/runtime-independent-guaranteed-resources-v0562-2026-10-12.json). 기준 `f579bcf` / schema062. P1-O3의 독립 Guaranteed 자원 작성과 공식 `--prepare --kubelet-resources`를 연결했다. 여섯 키/네 빈 slot·현재 member/native 심사·중앙 usage/release·원장·Credit를 유지한다. 기존 resource 정책 덮어쓰기·새 profile/source/journal/회계기0이다.

양 노드 실제 configz/MemoryQoS metric/원래 kubelet·host hugepage 순서/swap controller를 독립 읽고, 최종 pure 작성기5개를 stdin 메모리에서만 사용해 owner-root 정적 검사2를 수용했다. 후보 OOM -998→-997·미확인 OOM-group 제거·각 node hugepage zero limit을 보정했다. 제품 image523/host557(payload705·source11/2) 설치 변경0·이전 actor/SELF lifetime은 종료 상태다. 전체 CRI/OCI·first whole/Owned/GPU/적격 반환·비영 정산 수용은 아니다.

최종 관련8파일 **463 수집/실행/통과**(신규82·177.66초·경고2·fail/error/skip0·동일 source·collection/JUnit exact)다. 전체570파일 **16,256 수집만/전수 실행0**이다. 초기66·중간450/462 통과와 최초 CLI 회귀460통과/2시험 예외 오류를 최종에 합산하지 않는다. 기존 guard를 유지하고 시험 예외 기대값을 수정·CPU int64 곱셈 경계를 보강했다. 새 /tmp DB fixture 종료·다른source1517/native70·SQL/lock63·원본11/frozen45/서명 이력·직전 private4342 보존이다. 공식 사용자 TLS·gp_api native DB TLS READ ONLY에서 같은 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0·제품4/Secret/API·DB Pod/node/helper를 확인했다. 이번 source TLS current 새 수용0·host/cluster/DB 변경·보존35DB/Unknown·Credit·slot 강제 해제0이다.

**다음 개발·시험:** 완료한 자원 작성·설치/source 공급은 반복하지 않고 P1-O3 남은 독립 security/DNS/mount/CDI/OCI 호환과 live operator·한정 Kubernetes TLS custody를 연결한다. 같은 scope3/placement2에서 fresh original SELF/caller·manager/primary/kubelet의 전 수명 유지→예약 전 검사→공식 actual group/Pod→first whole/Owned·조건부 원복→실제 GPU·독립 allocation/fence/raw/headACK/current/적격 반환·기존 비영 정산/다중 노드→같은 설치 P2→P3 운영/RC/전수다. 같은 승인 재질의0·첫 팀 사용 배포판 미완료다.

## v0.561 이력 — 양 노드 실제 예약 전 template 준비

[실제 수행·운영 경계](runtime-actual-pre-reservation-template-v0561.md)/[검증](../evidence/runtime-actual-pre-reservation-template-v0561-2026-10-12.json). 기준 `58ccd79` / 제품 소스560 / schema062. 동일 승인 native13·격리 system namespace의 CPU Pod2에서 양 노드 original PID1 manager/primary stream/kubelet pidfd를 같은 live parent에 보존하고 각3회 current poll했다. source11·2/설치557·caller/layout/driver/infrastructure 입력을 담은 candidate template2가 기존 예약 전 pure API/private-FD 발행을 통과했다. 미래 group/Pod selector/name/binding/deadline/CID0·네 slot은 원래 빈 값이다. operator plan/release session nonce는 권위가 아니다. 새 source/profile/journal/key/회계기0이다.

native root와 shim routing root를 분리해 현재 prefix `state/native-runc`0700 leaf2만 최초 준비·원래 pin/빈 상태로 보존했다. 검증된 개발560 순수 작성기4개는 임시 stdin 입력뿐이며 host/native 설치557 덮어쓰기0이다. 원래 holder2는 정상 FD close/cgroup-view 원복/exit0 했으므로 지금 live lifetime을 주장하지 않는다. 이번 Pod2/NetworkPolicy2만 UID/RV 조건 정리·독립 부재4를 확인했다. source TLS current 준비 전8/정리 후8·원문28/layout29/key2/노드·제품4/Secret/API·DB/node/helper와 같은 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0을 확인했다. 부재·빈 ACK/원문·prepared hash는 물리 권위가 아니다.

**이번 pytest 수집/실행/통과0**·제품source1519/native70 변경0이다. 직전 동일 source 관련1,152 통과/전체16,174 수집만은 이전 결과이며 새 통과로 재표시0이다. 문서/design/OpenAPI/CRI/diff·링크/비밀 검토 및 SQL·lock63/원본11/frozen45/서명 이력/직전 private4224 보존을 확인한다. 초기 AMD namespace-relative cgroup identity 거절은 host 쓰기 전 실패로 보존했고 기존 OriginalCgroupView 진입/원복으로 새 label을 검증했다. guard 완화0이다.

actual CRI/OCI byte/의미 호환·live transport·retained SELF lifetime·first whole/Owned/GPU/반환/정산은 **미완료**다. 후보의 DNS/security/resource/mount/CDI와 아직 공급하지 않은 token/CA 경로를 actual 수용으로 해석하지 않는다. 같은 승인 재질의·source CAS/FIRST/raw/ACK·키/CNI/capsule 재공급·kubelet route/signal/BPF/GPU/reserve·manual DB/보존35DB/Unknown·Credit·slot 강제 해제0이다.

**다음 개발·실제 시험:** P1-O3 같은 scope3(`d6554cc2-8358-4da8-824d-382bb528c0e7`, 만료 `2026-10-12T14:21:25.133645Z`)/placement2/설치557/source11·2에서 독립 actual CRI/OCI 정책·live transport를 완결하고 fresh original parent의 실제 caller/SELF·manager/primary/kubelet를 전체 수명 유지→예약 전 검사→공식 actual group/Pod→first whole/Owned·조건부 원복→GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드다. 종료한 owner/FD metadata를 채택하지 않는다. 그 뒤 같은 설치 P2→P3 운영/runbook·RC/전수다. **첫 팀 사용 배포판은 미완료**다.

## v0.560 이력 — 예약 전 독립 입력 검증·실제 selector 후속 연결

[구현·운영 순서](runtime-pre-reservation-member-preparation-v0560.md)/[검증](../evidence/runtime-pre-reservation-member-preparation-v0560-2026-10-12.json). 기준 `0e45f7d` / schema062. 기존 compiler에 예약 전 `--prepare`와 실제 `--member` 연결을 추가했다. selector/Pod name은 None·빈 값으로도 만들지 않고 네 빈 slot·원래 operator template을 보존한다. 준비 결과는 기동 선언이 아니며 기존 startup/Owned/member 조회가 거절한다. 실제 selector를 붙일 때 모든 정적 검사를 다시 수행하고 기존 compiler와 byte-exact 같은 unbound 선언을 만든다. 이후 원래 중앙/graph/권한/native 심사를 생략하지 않는다. 새 실행 profile/source/journal/회계기0·기존 Pod-bound termination UUID/path·중앙 usage/release·원장·Credit 유지다.

관련25파일 **1,152 수집/실행/통과**(800+352·신규53·고유 case·동일 source·collection/JUnit exact), fail/error/skip0·경고4·합산720.64초다. 전체569파일 **16,174 수집만/전수 실행0**이다. 초기 시험 alias 오류2·sandbox kernel fixture 오류17·시험명 collection exit4/실행0과 release FIRST에 없는 session 참조 거절은 최종에 합산하지 않는다. 새 /tmp fixture 종료·자체 PostgreSQL 잔존0·source1519 중 기존4 변경/신규test1·다른1514/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private4141 보존이다.

실제 readonly host 입력에서 양 node UID/boot·설치557/manifest/native ELF·원래 kubelet/primary/PID1·driver/GPU mapping·infrastructure3/노드를 확인했다. 같은 AMD source11·ARM2의 실제 TLS current 각4와 원문28/layout29/CNI6/key2/노드·기존 user/pause archive를 검증했다. 공식 user TLS 및 gp_api native TLS READ ONLY에서 같은 Ready scope3/current placement2/Draft1/policy2/Credit·group/예약/hold/authority/usage/ledger0을 확인했다. 제품4 UID/fullspec/Ready1·API/DB Pod/Secret·node/helper 보존이며 scope-worker 원래 Pod 보존은 주장하지 않는다.

제품 image523 / 실제 host557(payload705·source11/2) / 개발560을 구분한다. 새 기능 host 영구 설치·완전 actual first-start template·retained original native lifetime·first whole/Owned·GPU·반환·정산은 미완료다. 이번 cluster/host 쓰기·source CAS/FIRST/append/ACK·capsule/CNI/key 재공급·native/kubelet signal/BPF/GPU/start/reserve0·보존35DB/DB 수동 변경/Unknown·Credit·slot 강제 해제0다. 새 fixture 읽기 token2는 같은 issuer/key/subject·private /tmp뿐이며 제품 자격 회전0이다. 같은 승인 재질의0·읽기/준비/fixture를 물리 권위로 해석0이다.

**다음 개발·실제 시험:** P1-O3 같은 Ready scope3(`d6554cc2-8358-4da8-824d-382bb528c0e7`, 만료 `2026-10-12T14:21:25.133645Z`)/placement2/설치557/source11·2에서 original parent/SELF·manager/primary/kubelet와 독립 actual 입력을 고정→예약 전 검증→공식 actual group/Pod selector→기존 first whole/Owned·조건부 원복→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드다. 이후 같은 설치 P2 사용자/복구→P3 운영/runbook·RC/최종 전수다. operator 작성기만을 이유로 완료 공급/source 회전을 반복하거나 optional 범위를 늘리지 않는다. **첫 팀 사용 배포판은 미완료**다.

## v0.559 이력 — 만료 scope 정리·같은 사용자 placement의 현재 연결

[실제 수용·운영 절차](runtime-current-user-scope-placement-v0559.md)/[검증](../evidence/runtime-current-user-scope-placement-v0559-2026-10-12.json). 기준 `061750b` / schema062. 공식 TLS/READ ONLY DB에서 이전 scope Absent3·활성/Unknown group/예약/hold0을 확인했다. 같은 프로젝트·두 노드·기존 quota의 공식 새 scope `d6554cc2-8358-4da8-824d-382bb528c0e7`를 최초 생성11회로 Ready3 수용하고 scope-worker 원래 Deployment UID/full spec/Ready1을 복구했다. 새 namespace `gpu-platform-p-e120bd32-d6554cc28358`, 만료 `2026-10-12T14:21:25.133645Z`다. 이전 scope의 만료 연장·새 프로젝트/Unknown 우회0이다.

공식 named4/catalog10 설치·GET-only reopen, 원래 kube-system GET-only2 보존·실제 scoped subject2/worker subject1의 native TLS SSR와 SSAR43을 확인했다. 만료 scope의 잔여 named2/catalog8만 원래 UID/RV로 삭제·전체 target4/10 부재를 확인했다. 과거 private 원본 변경0이며 별도 metadata 사본에서 정리했다. 같은 placement ID `db5d581c-7536-4759-9bc3-8c438e9dc0e9`의 generation1→2 CAS/정확 재전송/Forbidden·stale CAS·키-body 충돌 거절/현재 dependency-check를 실제 수용했다. 기존 Draft1/policy2/Credit·그룹/예약/hold/usage/ledger0을 유지했다. dependency-check는 admission/execution 권한이 아니다.

관련14파일 **264 수집/실행/통과**(202+62·고유 case·동일 source·collection/JUnit exact), 신규0·fail/error/skip0·경고4·697.90초다. 전체568파일 **16,121 수집만/전수 실행0**이다. 최초 sandbox socket 거절(1fail/81pass/120error), 부재 미확인 거절과 relay 참조 날짜 오류는 보존·최종 통과 합산0이다. 새 /tmp fixture DB 종료·자체 잔존0, source1518/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3791 보존이다.

제품 image523와 v558의 host557/payload705/AMD source11·ARM2를 구분한다. 이번 host/source current 새 수용·capsule/CNI/key 공급/CAS/FIRST 반복0·native daemon/kubelet signal/BPF/GPU/start/reserve0이다. scope-worker Pod의 정상 교체는 원래 Pod 보존이나 GPU 반환이 아니다. 효과 전 subject·UID/boot·영향을 동일 승인과 대조했고 같은 승인 재질의0·Secret/DB PVC 변경0·manual SQL/보존35DB/Unknown·Credit·slot 강제 해제0이다. own loopback relay는 원래 pidfd terminal/port 폐쇄를 확인했다.

**다음 개발·실제 시험:** P1-O3 새 Ready3/current placement2와 설치557/source11·2를 재사용해 독립 actual recipes·공식 실제 group/Pod selector와 한 retained original manager/primary/kubelet first whole/Owned·조건부 원복을 연결한다. 효과 직전 source/current scope/권한/UID/boot 재검사→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 비영 정산/다중 노드→같은 설치 P2 사용자/복구→P3 운영/runbook·RC/최종 전수다. 준비 없이 scope를 반복 생성하지 않고 optional 기능을 늘리지 않는다. **first whole/GPU/반환/정산·첫 팀 사용 배포판은 미완료**다.

## v0.558 이력 — 양 노드 GPU 소비 코드 공급·같은 source 현재성 연결

[실제 수용·경계](runtime-current-gpu-consumer-host-acceptance-v0558.md)/[검증](../evidence/runtime-current-gpu-consumer-host-acceptance-v0558-2026-10-12.json). 기준 `8e9f612` / schema062. 고정 v557 AMD/ARM pair와 현재 wheel7·의존31/arch·payload705를 기존 공식 offline v6 설치물로 공급했다. 새 불변 prefix `runtime-pilot-fa84dc54c1e3783e8c11c0f145cade55`의 설치 CLI27·전체 payload·layout29·CNI6/arch·원래 archive/pause를 실제 검증했다. 기존 ID/principal/device/scope를 유지하여 공식 material v2 CAS AMD10→11·ARM1→2 각4·exact replay·새 epoch source 초기화/current·old token401/stale CAS412 각8을 수용했다. 원래 UID 정리 뒤 독립 helper가 TLS/current8·옛 파일/원문·키·설치와 빈 stage를 재검사했다. **first whole/Owned·실제 GPU·적격 물리 반환·비영 중앙 정산/다중 노드는 아직 미완료**다.

관련6파일 **174 수집/실행/통과**·신규0·fail/error/skip0·경고2·89.48초·같은 source/고유 case/collection-JUnit exact다. 전체568파일 **16,121 수집만/전수 실행0**이다. 이번 새 Go build0·직전 동일 소스 ELF6을 정확히 재사용했다. 제품/시험 source1518 변경0·native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3229를 보존했다. 중간 실패·과거 시험·실제 설치를 pytest 통과에 합산0이다.

양 노드 원래 CNI 자격의 과거 SHA 불일치를 공급 전에 거절했다. 파일 신원/config/ELF는 동일했고 독립 원래 CA·protected API service/Canal SA와 실제 TLS SelfSubjectReview로 현재 principal을 인증했다. 자격 원문 출력/복사·자체 회전0·과거 SHA 기록 수정0이며 새 bounded 공급은 현재 입력을 exact 고정했다. 동일 승인 installer3cap·RO host root/RW exact parent의 임시 CPU Pod4/정책4만 사용·원래 UID 정리했다. 제품 image523와 host source557를 구분하며 제품4/Secret/API·DB Pod/node UID·boot/helper·공식 사용자 Draft/scope/policy/Credit는 전후 보존했다. scope 만료 `2026-10-11T15:08:20.940314Z` 연장0·native daemon/kubelet signal/BPF/CNI ADD/DEL/GPU/group/예약·수동 SQL·보존35DB 시작/migrate·Unknown/Credit/slot 강제 해제0이다. 빈 ACK·등록/CAS·GET 부재를 allocation/fence/반환 권위로 보지 않는다.

**다음 개발·실제 시험:** P1-O3 설치된557/AMD11·ARM2를 재사용해 독립 actual first-start/native recipes·원래 manager/primary/kubelet lifetime→retained first whole/Owned·조건부 원복→실제 CUDA·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 비영 정산/다중 노드다. 효과 직전 현재 scope·권한·UID/boot/source·영향을 승인과 대조한다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 완료 공급/CNI/key/archive/source FIRST 반복·동일 승인 재질의·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.557 이력 — 원래 Go/containerd GPU 생성 전 원문 소비 연결

[구현·경계](runtime-original-gpu-oci-consumer-v0557.md)/[검증](../evidence/runtime-original-gpu-oci-consumer-v0557-2026-10-11.json). 기준 `3755ac4` / schema062. 원래 full Create protobuf/unknown fields·SandboxStore/CNI·image/config·numeric user와 기존 pinned Python source를 Go 생성부에 연결했다. 같은 연결의 bounded 네 검사에서 현재 Create·중앙 program/환경·원문을 재검사한다. 기본 CDI/spec 대신 원문을 NRI·snapshot·store 전에 연결하고 NRI drift는 고쳐 쓰지 않고 거절한다. 불확실한 name/IO/directory/store/snapshot은 원래 containerd GC lease로 expiration 없이 보존하며 실패 context fallback·lease adoption이 없다. 기존 CPU/일반 처리·full handoff·중앙 usage/release/원장/Credit를 유지한다. **로컬 연결 완료이며 실제 creator/native/GPU·적격 반환·정산/다중 노드 수용은 미완료**다.

관련10파일 **231 수집/실행/통과**(신규19)·fail/error/skip0·경고2·332.10초·동일 최종 source/고유 case/collection-JUnit exact다. 별도 새 Go case event103(실제 client/specopts46×새 프로세스2·full Create/GC lease API11)은 Python 통과에 합산0이다. 실제 로컬 Go/Python kernel peer와 TEST store/snapshot/central/native를 구분한다. 전체568파일 **16,121 수집만/전수 실행0**이다. 초기 실패·보정 전 회귀/빌드는 최종 성공에 합산0이다. 최종 offline AMD/ARM daemon/shim/frontend ELF6·원래 upstream1409 전후 보존·source1518 중 기존2 변경/신규6·다른1510/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3129 보존이다.

이번 fresh cluster/API TLS/host 읽기·설치/source CAS·group/예약·kubelet signal·native/CNI/BPF/GPU 효과0이다. image523/host550 payload703·AMD source10/ARM source1은 이전 설치 증거이지 이번 current 수용이 아니다. 개발 payload705·새 ELF는 미설치다. GC lease/metadata·TEST/ACK를 allocation/fence/물리 반환으로 취급하지 않는다. 새 authority profile/journal/key/회계기·보존35DB 시작/migrate·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·실제 시험:** P1-O3 호환된 source/pair/payload 한 묶음의 공식 offline 공급과 같은 source material CAS/current를 연결한다. 효과 직전 현재 scope·권한/영향·UID/boot/source·원래 manager/primary/kubelet를 승인과 대조한다. retained first whole/Owned·조건부 원복→실제 CUDA/독립 allocation·fence/raw/headACK/current/적격 물리 반환/기존 비영 정산·다중 노드→같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 완료 archive/CNI/키/source FIRST 반복·동일 승인 재질의·scope 연장·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.556 이력 — 원래 GPU 생성 전 Python 원문 source 연결

[구현·경계](runtime-original-gpu-oci-source-v0556.md)/[검증](../evidence/runtime-original-gpu-oci-source-v0556-2026-10-11.json). 기준 `60e3e2f` / schema062. 같은 원래 execution·GPU plan lease·이미지/CNI·현재 활성 Create 요청에 typed producer를 연결하고 기존 enrollment 채널로 생성 전 OCI 원문을 제공한다. 실제 Pod 전후·중앙 program/환경·Create SHA·numeric user/current를 재검사한다. producer I/O 전에 단 하나의 CID/입력·최초 시도를 보존하며 실패 후 재생성은 거절하고 동일 원문 재전송만 허용한다. store 이후 기존 전체 handoff에 원문 SHA를 대조하며 명시된 SHA를 덮어쓰지 않는다. **Go/containerd GPU 생성부의 소비 연결과 실제 GPU 수용은 아직 미완료**다.

관련22파일 **780 수집/실행/통과**(신규41)·fail/error/skip0·경고2·1414.55초·동일 최종 source/고유 case/collection-JUnit exact다. 실제 로컬 seqpacket/kernel peer·응답 유실·fork와 명시적 TEST execution/lease/central/native 포트를 구분한다. 전체567파일 **16,102 수집만/전수 실행0**이다. 초기 fixture 실패/중간 source-drift 및 집중 시험은 최종 통과에 합산0이다. 새 /tmp PostgreSQL 종료·source1512 중 기존6 변경/신규2·다른1504/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3063 보존이다.

이번 실제 cluster/API TLS/host 읽기·설치/source CAS·Go build·group/예약·native/CNI/BPF/GPU 효과0이다. image523/host550 payload703·AMD source10/ARM source1은 이전 설치 증거를 이어온 상태이지 이번 fresh current 수용이 아니다. 개발 payload705는 미설치다. 기존 중앙 usage/release·원장·Credit와 old bound/readonly/Owned 조건은 유지·새 profile/권위/회계기·보존35DB 시작/migrate·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 원래 Go/containerd GPU pre-store consumer를 연결한다. full Create protobuf SHA·현재 SandboxStore/image/config/CNI/user·pinned source를 대조하고 받은 원문을 실제 store 입력으로 연결하며 NRI 변경은 store 전에 거절한다. 부분 실패/응답 유실/재시작의 원래 시도 보존·동결 native70 보존·고정 upstream overlay/AMD·ARM paired build 및 실제 SpecOpts/transport 시험을 묶는다. 호환성 확보 후 한 번의 coherent 공급/current→retained first whole/Owned·조건부 원복→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환/기존 비영 정산·다중 노드→동일 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수다. 완료 archive/CNI/키/source FIRST 반복·동일 승인 재질의·scope 연장·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.555 이력 — 원래 GPU OCI 생성기 공통화·기존 발행 guard 유지

[구현·남은 연결](runtime-original-gpu-oci-renderer-v0555.md)/[검증](../evidence/runtime-original-gpu-oci-renderer-v0555-2026-10-11.json). 기준 `1cdd819` / schema062. 독립 GPUSpec/DeadlinePlan/ServingProgram의 pure OCI 생성기를 기존 `prepare_bundle`과 공통화했다. 이전 commit과 발행 bytes/정책이 같고, 손상된 hook·추가 GID·namespace·환경·프로그램·자원·장치 rule은 기존 전체 spec 검사에서 파일 생성 전에 거절한다. 이미지/current/lease·원래 발행/cleanup·중앙 usage/release·원장·Credit는 유지한다. **GPU pre-store source/creator 연결과 실제 CUDA 수용은 아직 미완료**다.

관련12파일 **518 수집/실행/통과**(신규27)·fail/error/skip0·경고2·424.58초·동일 최종 source/고유 case/collection-JUnit exact다. 전체566파일 **16,061 수집만/전수 실행0**이다. 중간 source drift 회귀509/집중 시험은 최종 통과 수에 합산0이다. 새 /tmp PostgreSQL 종료·source1510 중 기존1 변경/신규 test1·다른1508/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3018 보존이다.

이번 fresh cluster/API TLS/host 읽기·source CAS·설치·group/예약·native/CNI/BPF/GPU 효과0이다. image523/host550 payload703·AMD source10/ARM source1은 이전 증거를 이어온 상태이지 이번 current 수용이 아니다. 개발 payload704·이번 함수는 미설치이며 v554 ELF6을 이번 소스의 빌드로 재표시하지 않는다. 새 권위/회계기·보존35DB 접촉·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 원래 GPU pre-store source/creator transport에 actual CID/accepted Create·이미지/CNI/retained lease/current를 동일 생성 시도로 연결하고 sole-first/원자 claim·불일치·응답 유실/재전송/경쟁/새 프로세스 재시작 경계를 검증한다. 호환성 확보 후 한 번의 coherent 공급/source current→실제 retained first whole/Owned·조건부 원복→GPU/독립 allocation·fence/raw/headACK/current/적격 반환/기존 비영 중앙 정산·다중 노드다. 이어 동일 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수다. 같은 승인 재질의·완료 archive/CNI/키/source FIRST 반복·scope 연장0·첫 배포판 미완료다.

## v0.554 이력 — 최초 사용자 OCI namespace 생성 연결

[구현·경계](runtime-original-application-namespaces-v0554.md)/[검증](../evidence/runtime-original-application-namespaces-v0554-2026-10-11.json). 기준 `6fbcddd` / schema062. 고정 containerd의 전용 application 최초 spec 생성에서 private IPC/UTS와 원래 sandbox CNI 경로를 작성한다. 받은 OCI/CRI 원문을 바꾸거나 namespace·GPU 권위를 채택하지 않는다. 새 unbound compiler는 독립 Run/Create namespace ABI를 조회·효과 전에 거절/검사하며 old bound/Owned/current 조건·중앙 usage/release·원장·Credit는 그대로다. 일반 런타임·동결 native70/SQL·lock/원본11/동결45/직전 private2870 보존이다.

신규45 포함 관련17파일 **792 수집/실행/통과**·fail/error/skip0·경고2·254.56초·동일 source/고유 case/collection-JUnit exact다. 전체565파일 **16,034 수집만/전수 실행0**이다. 별도 실제 Go SpecOpts27 case를 새 프로세스2에서 시험했으며 Python 통과 수에 합산0이다. 동일 원문1409 전후 보존·AMD64/ARM64 daemon/shim/frontend ELF6 offline 빌드 성공은 cluster/native/GPU 수용이 아니다.

실제 양 노드의 원래 GPU infrastructure3씩·typed PID1 읽기·driver610.43.02/580.95.05·mapping/보호 major·CDI3/4·Pod/DS binding·configz/UID/boot/제품4/Secret/API·DB Pod를 읽고 전후 대조했다. FD는 진단 후 닫았으며 retained native lifetime이 아니다. 제품 image523/host550 payload703·source AMD10/ARM1은 이전 공급 기준으로 유지·이번 source CAS/host 설치/group/예약/native/GPU 효과0이다. 개발 payload704·namespace 수정은 아직 미설치다. 실제 CDI metadata의 hook·추가 장치/GID/env는 기존 closed GPU OCI와 맞지 않으며 실제 사용자 OCI 관측으로 표시하지 않는다.

**다음 개발·시험:** P1-O3의 남은 CUDA/CDI 최초 OCI 생성 경로를 독립 정책으로 닫고 임의 hook/graphics/장치 권한 확대 없이 기존 fullwire/current/CAS/S1를 보존한다. 호환성이 갖춰진 한 묶음으로 coherent 공급/source current→실제 group/Pod selector·원래 manager/primary/kubelet의 retained first whole/Owned·조건부 원복→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환·기존 비영 정산/다중 노드를 검증한다. 이어 동일 설치 P2 사용자/복구→P3 운영/RC/최종 전수다. 같은 승인 재질의·완료 source FIRST/CNI/키/archive 반복·scope 연장·Unknown/Credit/slot 임의 해제0·첫 배포판 미완료다.

## v0.553 이력 — ARM source FIRST·원래 FD 시작 준비 실제 수용

[실제 준비·경계](runtime-arm-source-original-preparation-v0553.md)/[검증](../evidence/runtime-arm-source-original-preparation-v0553-2026-10-11.json). 기준 `4939915` / schema062. 승인된 AMD native13 CPU Pod에서 기존 typed manager/primary/kubelet kernel FD5를 한 세션으로 유지·current2회·close/원래 cgroup namespace 복구했다. 이 준비 세션은 native owner/accepted caller/first whole lifetime lease가 아니다. 양 노드의 실제 anchor/caller ELF·원래 PID1/kubelet 입력을 독립 수집했다.

ARM source4를 최신 host551 manifest/payload703에 공식 material v1 FIRST CAS0→1·exact replay·빈 source initialize/current reopen으로 처음 연결했다. stale CAS412×4·추가 변경0·정리 후 독립 TLS current8(AMD10/ARM1)·AMD 원문287/ARM 새28·capsule16/12/layout29/CNI6/key2/archive/parent pin 보존이다. 임시 CPU Pod2/정책2는 원래 UID 정리·실제 부재 확인, 제품4/Secret/API·DB Pod/node UID·boot/공식 사용자/scope/policy/Credit 보존이다. 빈 retained=ACK0·central session0을 allocation/fence/GPU/물리 반환 권위로 해석하지 않는다.

관련13파일 **669 수집/실행/통과**·신규0·fail/error/skip0·경고7·354.98초·동일 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**·source1504 변경0다. 효과 전 private 이미지 대조/전체-stat 비교 실패와 이전 입력 probe 실패를 보존했고 제품 guard/old Gap 완화·수정0이다. 새 회계기/권위0·보존35DB/수동 SQL/Unknown·Credit·slot 강제 해제0다.

**다음 개발·시험:** P1-O3 AMD source10/ARM source1·이미 공급된 compiler/CNI/키/archive를 재사용한다. 남은 독립 ARM infrastructure/native 선언·actual first-start recipes를 조합하고 공식 actual group/Pod selector→원래 manager/primary/kubelet를 실제 first whole 동안 유지하는 checked startup/Owned·조건부 원복→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 중앙 정산/다중 노드를 검증한다. 이어 동일 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 완료한 공급/source FIRST/준비 세션 반복은 다음 작업이 아니다. 첫 배포판 미완료·scope 만료 연장0·동일 승인 재질의0·효과 직전 현재 권한/UID/boot/source/영향 대조는 유지한다.

## v0.552 이력 — 최신 manifest에 기존 source4 실제 연결

[실제 연결·경계](runtime-current-manifest-source-acceptance-v0552.md)/[검증](../evidence/runtime-current-manifest-source-acceptance-v0552-2026-10-11.json). 기준 `3a05e34` / schema062. 기존 AMD source ID4·principal/device/scope를 유지하고 공식 material v2 CAS9→10으로 host551의 payload703/current manifest에 연결했다. exact replay/FIRST/current reopen4·old token401×4/stale CAS412×4·원래 UID Pod/정책 정리 후 독립 TLS current4가 실제 통과했다. 옛 원문259+새28·옛 capsule16/layout29/CNI6/key2/user archive·parent/link·제품4/Secret/API·DB Pod/node UID·boot·공식 사용자/scope/policy/Credit 보존이다.

관련14파일 **686 수집/실행/통과**·신규0·fail/error/skip0·경고2·370.09초·동일 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**이다. 제품·시험 source1504 변경0·새 회계기/상태 권위/원래 Gap 수정0이다. 빈 retained=ACK0·central session0은 실제 allocation/fence/GPU/물리 반환·정산 권위가 아니다. 제품 image523/실제 host source550·AMD source10과 ARM source 미수용을 구분한다. 같은 설치물 재공급·동일 source 재회전은 다음 작업이 아니다.

**다음 개발·시험:** P1-O3 공급된 compiler/CNI/key/archive/source10으로 독립 actual first-start 입력·원래 caller/native anchor·ARM source/infrastructure·한 retained original manager/primary/kubelet FD lifetime/조건부 원복→공식 actual group/Pod selector·checked first whole/Owned→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환·기존 비영 중앙 정산/다중 노드다. 이어 동일 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 첫 배포판 미완료·scope 만료 연장0·효과 직전 current 권한/UID/boot/source와 영향 대조·동일 승인 재질의/Unknown·Credit·slot 강제 해제/새 프로젝트 우회0이다.

## v0.551 이력 — 최신 코드의 양 노드 실제 offline 공급

[실제 설치·경계](runtime-current-offline-host-acceptance-v0551.md)/[검증](../evidence/runtime-current-offline-host-acceptance-v0551-2026-10-11.json). 기준 `cf3cd0c` / schema062. 제품·시험 source1504 변경0이며 source550의 CDI/Options/metadata/compiler를 기존 v6 capsule/공식 installer로 실제 양 노드에 공급했다. 각 payload703/CLI27/layout29/CNI6·설치된 RO 사용자 archive/pause 검증·원래 UID 정리/독립 readback을 수용했다. 키/Calico 자격/옛 capsule15·11/AMD 원문259·원래 layout/parent/link·제품4/Secret/API·DB Pod/node UID·boot·공식 TLS 사용자/scope/policy/Credit 보존·새 권위/회계기0이다.

관련21파일 **1,042 수집/실행/통과**·신규0·fail/error/skip0·경고2·329.20초·같은 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**이다. 설치된 양 아키텍처 공식 compiler의 TEST 선언2 성공/재시작 거절4는 실제 first-start/member/native/GPU 수용이 아니다. 원래 root owner guard의 TEST 거절1과 private driver 실패를 보존·guard 완화0이다. source9 TLS current 전후 fresh·CAS0이며 아직 host544 manifest binding이다. 제품 image523·host source550의 실제 설치와 개발/사용자 수용 수준을 구분한다.

**다음 개발·시험:** P1-O3 같은 ID4의 새 manifest 공식 CAS9→10·replay/FIRST/current/old token/stale CAS 거절·옛 Gap/원문 보존→이미 공급된 compiler/CNI/키/archive로 독립 actual first-start 입력·caller/native anchor·ARM source/infrastructure·한 retained original manager/primary/kubelet FD lifetime/조건부 원복→actual group/Pod selector·checked first whole/Owned→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환·기존 비영 중앙 정산/다중 노드다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 첫 배포판 미완료·scope 만료 연장0·효과 직전 current/권한/UID/boot/source와 host/CNI 영향 대조·동일 승인 재질의/완료 공급 반복/Unknown·Credit·slot 강제 해제/새 프로젝트 우회0이다.

## v0.550 이력 — 공식 offline member compiler·기동/복구 경계

[구현·경계](runtime-member-offline-compiler-v0550.md)/[검증](../evidence/runtime-member-offline-compiler-v0550-2026-10-11.json). 기준 `4dba313` / schema062. 독립 설치 config·CRI 설정을 기존 unbound 선언의 빈4 slot에만 작성하는 공식 CLI를 연결했다. 같은 원래 caller predicate는 새 member 조회 전에만 적용하고 bound/readonly/Owned에는 새 gate를 넣지 않는다. 원래 exact fullwire/S1/current/lease/CAS·중앙 usage/release/원장/Credit 유지·새 profile/journal/source/권위/회계기0다.

신규56 포함 관련21파일 **1,082 수집/실행/통과**·실패/오류/skip0·경고2·300.35초·동일 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**이다. 실제 양 노드 설치 config/manifest/ELF3를 RO 대조하고 같은 설정으로 개발 호스트 공식 CLI의 TEST 선언2/새 프로세스 재시작 거절2를 실행했다. 실제 first-start/member/native/GPU 수용이 아니다. AMD source9 네 개의 공식 TLS current는 이번 fresh 읽기·새 token/key/CAS0다. 초기 오류·53/56 집중·변경 전1,034 통과는 최종 합산0이다.

**다음 개발·시험:** P1-O3 공식 compiler로 독립 실제 first-start 입력 조합·남은 caller/native anchor·ARM source/infrastructure·한 retained original manager/primary/kubelet FD lifetime/조건부 원복→새547..550 포함 coherent 설치/source current→공식 actual group/Pod selector·checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 중앙 비영 정산/다중 노드다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544 payload699/source9 유지·새 코드 미설치·이번 공식 사용자 API/CLI 새 읽기0·첫 배포판 미완료다. 같은 승인/CNI/key/archive 재사용·Unknown/Credit/slot 임의 해제/새 프로젝트 우회0·효과 직전 현재 권한/source/scope/UID/boot/version 및 영향 대조는 유지한다. 과거 다음 작업이나 TEST/GET/TLS를 실제 수용으로 대체하지 않는다.

## v0.549 이력 — 수신 정책 채택 없이 Create metadata 준비 제거

[구현·경계](runtime-member-container-metadata-v0549.md)/[검증](../evidence/runtime-member-container-metadata-v0549-2026-10-11.json). 중앙·Pod로 결정되는 metadata만 기존 recipe에서 작성하고 다른 opaque는 그대로 exact 비교한다. hash를 이미지·GPU 권위로 사용하지 않는다. 선택 기능/새 profile·journal/종료 조건 축소/같은 승인 재질의0이다.

신규60 포함 관련19파일 **907 수집/실행/통과**·실패/오류/skip0·경고2·388.90초·동일 최종 source/고유 case/collection-JUnit exact다. 전체562파일 **15,933 수집만/전수 실행0**이다. 실제 양 노드 v1.35.5+rke2r2·UID/boot 및 기존 API Pod hash2의 로컬 Go equality는 호환성 진단이며 사용자 Create/native/GPU 수용이 아니다.

**다음 개발·시험:** P1-O3 독립 first-start 선언 조합·남은 opaque/native/caller·ARM source/infrastructure·한 retained original manager/primary/kubelet FD와 조건부 원복→새547..549 포함 coherent 설치/source current→공식 actual group/Pod selector·checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드다. 이어 같은 설치 P2 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544/source9 유지·새 코드 미설치·source9 최신 실제 TLS current는 직전547·이번 공식 사용자 CLI/source TLS 읽기0·첫 배포판 미완료다. 같은 승인/CNI/key/archive 재사용·Unknown/Credit/slot 강제 해제0·효과 직전 current 권한/source/scope/UID/boot/version과 영향 대조는 유지한다.

## v0.548 이력 — 수작업 native 옵션 준비 제거

[구현·경계](runtime-native-options-authoring-v0548.md)/[검증](../evidence/runtime-native-options-authoring-v0548-2026-10-11.json). 독립 설치 입력을 protobuf로 직접 작성하는 수작업을 기존 config 검사+순수 writer로 대체했다. incoming request를 스스로 승인하거나 독립 native 효과를 우회하지 않는다. 종료 조건 축소/선택 기능 확장/같은 승인 재질의0이다.

신규36 포함 관련10파일 **600 수집/실행/통과**·실패/오류/skip0·경고2·481.99초·동일 최종 source/고유 case/collection-JUnit exact다. 전체561파일 **15,873 수집만/전수 실행0**·초기26 중복 합산0이다. 양 노드의 기존 설치 config에서 독립 Options2개를 로컬 작성하고 원래 upstream bytes 전체/CPU·GPU validator4회가 수용했다. 이것은 실제 입력 custody/오프라인 검증이며 native Task/Create나 GPU 수용이 아니다.

**다음 개발·시험:** P1-O3 남은 Create fixed opaque·ARM source/infrastructure·원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결한다. 새547/548 구현을 포함한 coherent 설치/source current를 실제 효과 전에 확인→공식 actual group/Pod selector와 checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 중앙 비영 정산/다중 노드다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544 payload699 유지·새 코드 미설치·source9의 최신 실제 current는 직전547 증거·이번 공식 사용자 CLI/source TLS 읽기0이다. 이미 공급한 CNI/키/archive는 재사용하며 동일 승인 재질의·Unknown/Credit/slot 강제 해제0다. 효과 직전 현재 환경·권한·source/scope/UID/boot와 영향을 기존 승인과 재대조한다. 첫 배포판은 미완료다.

## v0.547 이력 — 무작위 metadata만 분리하고 실행 권위는 유지

[구현·경계](runtime-cdi-create-policy-v0547.md)/[검증](../evidence/runtime-cdi-create-policy-v0547-2026-10-11.json). 실제 plugin의 무작위 request UUID 때문에 독립 고정 bytes 비교가 정상 요청까지 거절할 수 있는 결함을 보정했다. 받는 요청을 스스로 승인하거나 plugin 전역 설정을 바꾸지 않고 기존 rpc의 닫힌 opt-in만 사용한다. 같은 승인 재질의·선택 기능 확장·완료 기준 축소 없이 진행한다.

최종 관련28파일 **1,405 수집/실행/통과**·신규58 포함·실패/오류/skip0·동일 최종 source/고유 case/collection-JUnit exact다. 겹치지 않는 두 실행은 507통과(578.00초·경고2)와 898통과(595.72초·경고2)다. 전체560파일 **15,837 수집만/전수 실행0**·이전 실패/중복 통과 합산0이다. SQL001..062/uv.lock63/native70/원본11/동결45/서명 이력·직전 private1895를 보존했다.

**다음 개발·시험:** P1-O3 남은 독립 Create fixed/native 입력·ARM source/infrastructure·원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결한다. 새 CDI 구현을 포함한 coherent 설치/source current를 실제 효과 전에 확인→공식 actual group/Pod selector와 checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 비영 정산/다중 노드다. 이어 같은 설치 P2 사용자·복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544 payload699/source9 유지·새547 코드 미설치·첫 whole/GPU/반환/정산/첫 배포판 미완료다. 이미 공급한 CNI/키/archive 반복·같은 승인 재질의·Unknown/Credit/slot 강제 해제0이다. 효과 직전 현재 환경·권한·scope·UID/boot/source와 영향 범위를 기존 승인과 재대조한다.

## v0.546 이력 — 이미 승인된 실행 의존성을 한 번 준비

[실제 준비·경계](runtime-arm-native-input-preparation-v0546.md)/[검증](../evidence/runtime-arm-native-input-preparation-v0546-2026-10-11.json). 기준 `3393465` / schema062. 기존 host544 ARM prefix에 공식 installer로 CNI ELF5/config1·native journal 키2를 최초 공급했다. 원본 CNI 자격 복사/ADD·DEL/native daemon/GPU0·키 원문 export0·새 source/CAS0다. 원래 UID 임시 CPU Pod1/deny-all 정책1 정리·실제 부재·독립 RO inode/full SHA·capsule11/layout29/old layout29/user archive/parent·link pin 보존을 확인했다. AMD source9 네 개의 공식 TLS current·제품4/Secret/API·DB Pod/양 node·helper·기존 공식 사용자 Draft1/placement1/Ready scope5/policy2/Credit 유지다. 사용자 읽기는 공급 후와 직전545 읽기의 대조이며 이번 공급 전 사용자 읽기라고 표시하지 않는다.

관련10파일 **464 수집/실행/통과**·fail/error/skip0·경고2·60.82초·고유 case/최종 source/JUnit exact·신규0다. 전체559파일 **15,779 수집만/전수 실행0**이다. 잘못된 시험명 collection exit4/실행0·RO exec URI414 실행 전 거절·private wrapper 변환 assertion을 보존하고 통과에 합산하지 않았다. source1492 변경0/SQL·lock63/native70/원본11/동결45/서명 이력/직전 private1792 보존·새 /tmp DB 종료/자체 잔존0이다. image523/host544/source9·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0·보존35DB/수동 SQL/old product API·DB 접촉0다. 기존 snapshot의 old namespace UID GET-only는 구분한다.

실제 nvidia-device-plugin 설정은 `cdi-annotations,cdi-cri` / UUID이며 클러스터 설정 변경0·실제 사용자 Create 수신/GPU allocation 관측0이다. CDI 이름과 임의 request UUID를 미래 수신 packet에서 자체 승인하지 않는다. native FD lifetime/ARM source/first whole/GPU/반환/비영 정산·첫 배포판은 미완료다. 다음 P1-O3 개발·시험은 실제 CDI-only(annotations+CRI) 설정에 맞는 독립 Create 검증 연결이다. 독립 승인 device 목록과 일치하는 UUID annotation만 비교하고 원래 전체 wire/S1/current/native·중앙 usage/release·원장·Credit를 유지한다. 이어 ARM source/infrastructure·원래 caller incarnation·한 retained original manager/primary/kubelet FD와 조건부 원복→공식 actual group/Pod selector→checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·비영 정산/다중 노드다. 동일 설치 P2 사용자·복구→P3 운영/RC/최종 전수 실행 순서와 첫 배포판 종료 조건을 유지한다.

## v0.545 이력 — 준비된 host에 source 현재성 연결

[현재 상태](status.md)/[실제 검증](runtime-coherent-source-current-v0545.md)/[증거](../evidence/runtime-coherent-source-current-v0545-2026-10-11.json). same-ID CAS8→9/exact replay/FIRST/current reopen4·old-token401×4/stale-CAS412×4·정리 후 독립 원문259/기존 pin 검증·같은 PID1 authenticated typed stream unit 조회를 실제 확인했다. 관련839 수집/실행/통과·전체15,779 수집만·image523/host shadow544/source9다. native lifetime lease/first whole/GPU/반환/비영 정산은 미완료다. 기존 공식 CAS/current·manager만 사용·제품 변경/새 profile/journal/권위/회계기0·same source/device/scope 유지/새 manifest binding digest 변경이다. 완료 공급/회전 반복·같은 승인 재질의0이다. P1-O3: source9/host544와 이미 공급한 원문·CNI·layout·키를 재사용한다. 남은 독립 Create fixed policy/native CRI·원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결하고, 공식 actual group/Pod selector→checked first whole/Owned를 검증한다. ARM 원래 CNI·키/source 준비와 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 usage/release·원장·Credit 비영 정산/다중 노드는 필수다. 이어 동일 설치 P2 공식 사용자·재시작/복구→P3 운영/runbook·RC·최종 전수 실행이다. first whole/GPU/반환/정산·첫 배포판 미완료다. 같은 승인 재질의·완료 공급/회전 반복·fixture/GET/ACK/Pod 종료를 권위로 해석·Unknown/Credit/slot 강제 해제·새 프로젝트 우회·선택 기능/종료 조건 축소0이다.

## v0.544 이력 — 준비된 기능을 기존 offline 설치로 함께 공급

[현재 상태](status.md)/[실제 설치·경계](runtime-coherent-host-supply-v0544.md)/[증거](../evidence/runtime-coherent-host-supply-v0544-2026-10-11.json). host536의 구 코드로 first whole을 시도하지 않고 image539/preflight540/member541·542/native installer543을 기존 v6 공급으로 한 번 연결했다. 제품 소스 변경/새 profile·journal·권위·회계기0·중앙 경계 유지·양 노드699 payload/CLI27·원래 UID 정리/RO 원문·키 검증·관련1,573 통과·전체15,779 수집만이다. image523/host shadow544/source8 old536 binding이다.

같은 source ID4를 이번 manifest/prefix에 공식 CAS8→9로 연결·exact replay/FIRST/current reopen·old-token/stale-CAS 거절을 시험한다. 새 source/프로젝트로 우회하거나 source 등록을 native 권위로 취급하지 않는다. 남은 독립 Create fixed policy/native CRI·원래 caller incarnation·한 retained original manager/primary/kubelet FD 및 조건부 원복→공식 actual group/Pod selector→checked first whole/Owned다. 완료 공급 반복·같은 승인 재질의0이다. 효과 직전 current/영향 대조와 P1 actual GPU/정산·P2 같은 설치 공식 사용자/복구·P3 RC/전수·첫 배포판 종료 조건을 유지·선택 기능/종료 조건 축소0이다.

## v0.543 이력 — native 키 수작업을 기존 installer로 연결

[현재 상태](status.md)/[계약·구현](runtime-native-journal-key-preparation-v0543.md)/[검증](../evidence/runtime-native-journal-key-preparation-v0543-2026-10-11.json). 기존 설치 계약/원래 FD/current·exclusive write를 재사용해 native journal 키2 준비를 공식화한다. source/OIDC/Rancher 키 재사용·새 profile/journal/권위/회계기0이다. 실제 AMD 생성·독립 readback/원래 UID 정리·관련348 통과/신규28·전체15,779 수집만이다. 기존/부분 원문은 보존·자동 재생성하지 않는다. 남은 fixed/native·원래 infrastructure/caller FD→필요한 coherent/source current 연결→actual selector·retained manager/primary/kubelet FD/조건부 원복·first whole→GPU/독립 반환/중앙 비영 정산·다중 노드→동일 P2→P3다. 이미 준비한 키·원문 공급/회전 반복·같은 승인 재질의·선택 기능/종료 조건 축소0·첫 배포판 미완료다.

## v0.542 이력 — 미래 Pod 경로 수작업 제거

[현재 상태](status.md)/[계약·구현](runtime-member-create-policy-v0542.md)/[검증](../evidence/runtime-member-create-policy-v0542-2026-10-11.json). 같은 실제 중앙/Pod graph로 scratch·hosts path 두 개만 연결해 미래 UID 발명/다른 Pod 경로 복사를 제거한다. 독립 runtime bytes·기존 termination class/full bound/current/lease/S1/native/중앙 usage/release·원장·Credit 유지·새 profile/journal/권위/회계기0이다. 신규53·전체15,751 수집만·관련21파일 최종은 증거를 따른다. 실제 RO 환경 pin 전후 보존·실제 user Create/GPU 수용은 아니다.

다음은 두 recipe·공급 원문/static pin 재사용·나머지 fixed policy/native/journal/caller/anchor·원래 infrastructure FD lease→필요한 coherent/source current 연결→actual selector·한 retained manager/primary/kubelet FD·조건부 원복→first whole/Owned다. current/host/CNI 영향과 기존 승인 대조·같은 승인 재질의/완료 공급·회전 반복/준비 전 SELF probe·Unknown0이다. P1 실제 GPU/독립 반환/비영 정산·P2 같은 설치 공식 사용자/복구·P3/RC/전수와 첫 배포판 종료 조건 유지·미완료·선택 기능/종료 조건 축소0이다.

최종 관련21파일 **1,110 실행/통과**·신규53·경고2·430.42초·전체15,751 수집만이다. 기존 정확한 수량 비교를 재사용·source drift 중간 결과는 최종에 합산0이다.

## v0.541 이력 — 미래 값 발명 없이 실제 member 정책 연결

[현재 상태](status.md)/[구현·실제 경계](runtime-member-sandbox-policy-v0541.md)/[증거](../evidence/runtime-member-sandbox-policy-v0541-2026-10-11.json). 기존 unbound 작성 과정의 미래 Pod/group/UID/deadline 수작업 의존을 닫힌 recipe로 제거한다. 실제 중앙/같은 Pod graph를 전후 검사해 member 종속 필드만 작성하고 독립 DNS/security/resources/mount·기존 current/native/lease/S1/CAS/usage/release·원장·Credit를 유지한다. incoming/다른 Pod 정책 채택·새 profile/journal/권위/회계기0이다. 신규55/관련924 통과·전체15,698 수집만이며 실제 RO 설정/source8/CNI/공식 TLS 사용자 전후를 보존했다. base 후보와 실제 user Run 수용은 구분한다.

다음은 후보/static/공급 원문 재사용·남은 Create/native/journal/caller/anchor와 원래 infrastructure FD lease→필요한 coherent code539/540/541/source current 연결→공식 actual selector·한 retained original manager/primary/kubelet FD·조건부 복구→first whole/Owned다. 효과 직전 current/host/CNI 영향 대조·같은 승인 재질의·완료 공급/회전 반복·준비 전 SELF probe/Unknown0이다. P1 실제 GPU/독립 반환/기존 비영 정산·P2 동일 설치 공식 사용자/복구·P3/RC/최종 전수와 첫 배포판 종료 조건은 유지·미완료다. 선택 기능/종료 조건 축소0이다.

## v0.540 이력 — 정적 검사 공유로 늦은 실패 제거

[현재 상태](status.md)/[구현·실제 검증](runtime-independent-input-preflight-v0540.md)/[증거](../evidence/runtime-independent-input-preflight-v0540-2026-10-11.json). 기존 bound 정적 검사를 공유해 미해석 native/source/layout/GPU/Kubernetes/V2-V3 오류를 중앙 조회 전에 거절한다. 새로운 조건 체계/profile/journal/authority/accountant·가짜 target/SHA는 만들지 않는다. 신규109/관련705 통과·전체15,643 수집만이다. 실제 RO node/runtime/source8/CNI·공식 TLS 사용자 보존을 대조했고 같은 설치·원문·자격을 유지한다. 기존 API Pod 진단은 미래 user opaque 정책으로 채택하지 않는다. code539/540 coherent host 설치·실제 first whole/GPU/독립 반환·비영 정산 수용은 미완료다.

다음은 이번 private static 입력 재사용·나머지 독립 opaque/native/infrastructure FD 협력→필요한 coherent code539/540/source current 연결→공식 actual selector·한 retained manager/primary/kubelet FD와 조건부 복구→first whole/Owned다. 준비 전 SELF probe/Unknown이나 완료 공급/회전 반복0·같은 승인 재질의0이다. 효과 직전 현재성/실제 host·CNI 영향 검사와 P1 실제 GPU/정산·P2 동일 설치 공식 사용자/복구·P3/RC/최종 전수/첫 배포판 종료 조건을 유지한다. 선택 기능·종료 조건 축소0이다.

## v0.539 이력 — 숨은 scratch 조건 제거·기존 원문 재사용

[현재 상태](status.md)/[구현·실제 검증](runtime-readonly-image-inputs-v0539.md)/[증거](../evidence/runtime-readonly-image-inputs-v0539-2026-10-11.json). 실제 RO 실패를 확인하고 기존 verifier의 임시 디스크 의존성을 제거했다. 새 scratch mount/권한/profile/journal/회계기나 선택 기능은 추가하지 않았다. cache 이름이 없다는 이유로 새 pull/import를 하지 않고 v507 사용자 원문을 양 노드에 처음 공급·원래 UID 정리/독립 RO 검증했다. 관련435 통과·전체15,534 수집만이다. code539 operator 검증과 host536/source8의 installed/native 수용은 구분한다.

다음은 공급 원문을 재사용하고 보정 verifier·나머지 독립 실행 입력의 coherent 연결→실제 selector·retained original manager FD/조건부 복구→first whole/Owned/GPU·독립 반환·기존 중앙 비영 정산/멀티노드다. 효과 직전 현재 검사와 영향 대조는 유지하고 같은 승인 범위를 재질의하지 않는다. P2/P3/RC·최종 전수 실행과 첫 배포판 종료 조건을 축소하지 않는다.


## v0.538 이력 — 기존 기동 자격 경로 재사용

[현재 상태](status.md)/[구현·실제 검증](runtime-startup-credentials-current-v0538.md)/[증거](../evidence/runtime-startup-credentials-current-v0538-2026-10-11.json). 기존 materializer의 입력 교체 경쟁만 보정하고 기존 bootstrap의 실제 TLS 현재성을 확인했다. 새 profile/자격 서비스/회계기나 배포 조건을 만들지 않는다. materializer의 한 추출 중 현재성 검사는 기존 poll 사이 자격 회전을 제한하지 않는다. 관련349 통과·전체15,515 수집만이며 host536/source8/CNI 공급은 반복하지 않았다.

다음은 남은 독립 실행 입력→actual group/Pod selector→retained original manager FD·조건부 복구→first whole/Owned/GPU·독립 반환·기존 중앙 비영 정산/멀티노드다. 효과 직전 현재 검사와 승인 영향 대조는 유지하고 같은 범위를 재질의하지 않는다. P2 동일 설치의 공식 사용자/복구와 P3 수용/RC/최종 회귀를 축소하거나 선택 기능으로 미루지 않는다. 첫 배포판은 미완료다.

## v0.537 이력 — 원래 Canal 입력 공급과 source8 실제 연결

[계약·구현](runtime-canal-inputs-source-binding-v0537.md)/[실제 source/CNI·최종 회귀](../evidence/runtime-canal-inputs-source-binding-v0537-2026-10-11.json). 기준 `29ba490` / v0.536 / schema062다.
P1-O3 준비된 전용 경로에 기존 공식 installer의 `prepare-cni`를 구현했다. 원래 current prefix/manifest·CNI 디렉터리 inode와 보호된 original Canal 설정/ELF5/자격 메타데이터를 검사해 exact bytes6만 exclusive copy/fsync한다. 원래 Calico kubeconfig 경로는 유지·자격 복사/위임0·CNI ADD/DEL/daemon/native/host network 효과0이다. 기존/부분 생성은 보존·재시작/채택/자동 복구 거절·Owned/read/cleanup의 새 조건/새 journal/회계기0이다.
**실제 workstation1**에서 기존 source ID4·principal/device/scope를 유지하고 공식 source CAS7→8을 host536 manifest/prefix에 연결했다. 각 exact replay/FIRST/current reopen4·old-token401×4/stale-CAS412×4가 통과했다. 기존 원문203/새28·material/source leaf8·old capsule14·parent/link/mount를 보존했다. retained/head ACK0·central session0은 allocation/fence/물리 반환 권위가 아니다.
같은 승인3-cap/hostPID/Unconfined/RO host root/RW exact parent 임시 CPU Pod1/API-IP TCP8443 egress 정책1을 사용했다. official installer SHA를 검증하고 AMD prefix `runtime-pilot-cdb7d5ee61934db68708d5eb723487de`의 CNI ELF5/설정1을 실제 공급했다. 원래29 디렉터리 pin·copied6 inode/SHA·원본 CNI/자격과 다른 빈 구조를 원래 UID 정리 전후 independent RO helper로 대조했다. system Pod0·Calico 자격/원문/Unknown/기존 제품은 보존했다. **ARM CNI 공급/실제 CNI 실행은 아직0**이다.
신규25 포함 관련12파일 **628 수집/실행/통과**·fail/error/skip0·경고2·최종 source/고유 case/collection-JUnit exact다. 전체556파일 **15,470 수집만/전수 실행0**이다. 32 경쟁·부분 실패/새 프로세스 재시작 거절·원본/복사 bytes drift·directory 교체·malformed pin/profile/ELF/link를 시험했다. 초기사례18/보강21/변경 중 회귀488은 중복 합산0이다. Ruff/format2·mypy1·설계/OpenAPI/CRI descriptor/diff 통과다.
source1486 중 installer1 변경·다른1485/native70·SQL/lock63·원본11/frozen45/signed history·직전 private209+98+46+42+343 보존·새 /tmp 시험 PostgreSQL 잔존0이다. source1487·신규 test1·package payload697/host wheel/capsule/native ELF 변경0·새 build/rollout0이다. 최초 fixture 부모0775 거절3은 TEST private0700으로 보정·제품 guard 완화0이다. CNI metadata 경로 추정 실패3/FD 사전 guard 실패1/감사 필드명 오류를 기록했다. 실제 CRI info로 original CNI 기본 경로를 확인·FD guard 변경 없이 독립 같은 inode/bytes/actor 확인 뒤 최초 copy만 실행했다. FD 실패 원인은 미확정이다.
공식 TLS CLI 전후 제품4 UID/spec/Ready1·API/DB Pod/Secret hash·node/boot/helper·Draft1/placement1/Ready scope5/policy2/Credit 유지다. 기존 fixture read token2 재사용·새 token/제품/Rancher/CNI 자격·scope 연장0·만료 `2026-10-11T15:08:20.940314Z`다. 제품 image523/host 공급536 유지·source8·CNI 공급기537이며 host write는 실제다. 새로운 user group/예약/GPU/first whole/기존 비영 정산·kubelet 신호/device BPF·수동 DB/보존35DB/old pilot 접촉0이다.
**완전한 독립 입력·checked first whole/Owned·실제 GPU·독립 물리 반환·기존 비영 중앙 정산·첫 배포판 미완료**다. copy/source 등록/빈 ACK/Pod 부재를 native/fence/반환/회계 권위로 해석0이다.
**다음 P1-O3 개발·시험:** 이번 prefix/source8/AMD CNI 실제 pin을 유지·다음 capsule/source 공급을 반복하지 않는다. first whole에 필요한 sealed bootstrap/permission 자격·완전한 독립 opaque/native·actual group/Pod selector·원래 manager FD 수명/조건부 복구를 연결한다. 효과 직전 source/scope/권한/UID/boot/primary feature·실제 Canal의 credential/IPAM/log/cache/host route·NP 영향을 기존 승인과 대조→checked first whole/Owned다. static 준비 없는 Unknown/일회성 SELF probe0이다.
이어 ARM original CNI/실제 CNI-NP·GPU/독립 allocation-fence/raw/headACK/current/물리 반환·기존 usage/release/원장/Credit 비영 정산/멀티노드→같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·선택 기능/종료 조건 축소0이다.

## v0.536 이력 — 전용 빈 디렉터리 준비와 양 노드 실제 설치

[계약·구현](runtime-private-layout-host-supply-v0536.md)/[실제 두 노드·최종 회귀](../evidence/runtime-private-layout-host-supply-v0536-2026-10-11.json). 기준 `7391bef` / v0.535 / schema062다.
P1-O3 explicit private layout을 기존 offline installer의 `prepare-layout`으로 구현했다. 원래 prefix inode/manifest·기존 capsule 전체 hash를 검사하고 고정 빈 디렉터리29만 exclusive mkdir/FD pin/fsync로 만든다. 기존·부분 생성은 보존/재실행 거절·자동 채택/복구/정리0이다. Owned 복구의 새 조건이나 새 journal·권위·회계기를 만들지 않는다.
개발533/534/535를 포함한 coherent offline ELF6·제품 wheel7·의존31/arch·payload697을 새 prefix `runtime-pilot-cdb7d5ee61934db68708d5eb723487de`로 **workstation1/AMD64와 spark-6bd6/ARM64에 실제 설치**했다. 공식 CLI27/파일46·payload697·native version/config dump·원래 FD 없는 frontend exit2를 검증했다. 노드별29개의 실제 원래 inode/빈 구조를 임시 자원 정리 전후 대조했다. 이는 실제 host write이며 first native/GPU 수용은 아니다.
기존 승인3-cap installer/hostPID/AppArmor Unconfined/RO host root/RW exact parent 범위다. 임시 CPU Pod2/label deny-all 정책2만 만들고 원래 UID 조건으로 정리했다. old capsule13/9·AMD 원문203·parent/link/mount/defaults/99 부재와 제품4 UID/spec/Ready1·API/DB Pod/Secret hash·node/boot/helper를 보존했다.
신규30 포함 관련8파일 **274 수집/실행/통과**·fail/error/skip0·경고2·최종 source/고유 case/collection-JUnit exact다. 전체555파일 **15,445 수집만/전수 실행0**이다. 32 경쟁 단일 승자·mkdir/fsync 부분 실패/재실행·기존 파일/dir/link의 새 격리 프로세스 거절12·prefix 교체/manifest 변조를 시험했다. 집중30/보강 전274를 중복 합산0·Ruff/format2·mypy1·설계/OpenAPI/CRI descriptor/diff 통과다.
source1485 중 기존 installer1만 변경·다른1484/native70·SQL/lock63·원본11/frozen45/signed history·직전 private98+46+42+343 보존·새 /tmp 시험 PostgreSQL 잔존0이다. source1486·신규 test1이다. 초기 존재하지 않는 시험 선택 exit4/실행0·typing1·시스템 Python import 실패2는 기록·제품 guard 완화0이다.
공식 TLS CLI 전후 Draft1/placement1/Ready scope5/policy2/Credit 유지다. 같은 issuer/key/subject의 1시간 fixture 읽기 token2만 사용·제품/Rancher 자격 회전/범위 연장0·만료 `2026-10-11T15:08:20.940314Z`다. 제품 image523 유지·host supply536·source 마지막 revision7 유지/**이번 CAS0**다. 원문·journal 내용·키·CNI 실행 설정·daemon·kubelet 신호/device BPF·새 예약/group/GPU·수동 DB/보존35DB/old pilot 접촉0이다.
**완전한 독립 입력·checked first whole/Owned·실제 GPU·독립 물리 반환·기존 비영 중앙 정산·첫 배포판 미완료**다. 빈 디렉터리/설치/ACK/Pod 정리를 allocation/fence/반환/회계 권위로 해석0이다.
**다음 P1-O3 개발·시험:** 이번 원래 pin을 유지하고 actual CNI/밀봉 자격/완전 독립 opaque·native 선언을 준비→같은 공식 source CAS7→8을 이번 manifest/prefix에 연결·replay/old-token/stale-CAS/current reopen→actual group/Pod selector/원래 manager FD 수명/조건부 복구→checked first whole/Owned다. 완료 공급 반복·static 준비 없는 Unknown/일회성 SELF probe0이다.
이어 실제 GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 usage/release/원장/Credit 비영 정산/멀티노드→같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·선택 기능/종료 조건 축소0이다.

## v0.535 이력 — 실제 kubelet·CNI 주석의 닫힌 비교 계약

[계약·구현](runtime-kubelet-annotation-contract-v0535.md)/[실제 읽기·로컬 회귀](../evidence/runtime-kubelet-annotation-contract-v0535-2026-10-11.json). 기준 `713ebfe` / schema062다.
P1-O3 actual 입력 수집에서 기존 API Pod의 kubelet-local 진단2와 API-only CNI 결과3의 차이를 확인·닫힌 opt-in 비교 계약을 구현했다. 미래 timestamp/RPC를 만들거나 incoming/주석을 정책·native 권위로 채택0이다.
deferred Run/Create+original custody에만 적용·same-frame 선언/독립 opaque를 RPC 직전 재검사·immutable 정책 고정이다. 받은 first raw/canonical 실제 Run/sandbox config/S1과 full Pod 전후 검사를 보존한다. 일반주석/network 입력·hostpath/security/device·current 권한/중앙 graph/native·회계 검사 완화0·legacy exact 그대로다.
신규80 포함 관련14파일 **693 수집/실행/통과**·fail/error/skip0·경고2·같은 최종 source/고유 case/collection-JUnit exact다. 전체554파일 **15,415 수집만/전수 실행0**·집중76/초기59·97/중단84 중복 합산0이다.
초기 집중2·다음 fixture4 실패와 검토 보강 전 회귀 exit2 중단을 보존했다. tuple/list assertion·Start 누락·시험 loop 위치를 보정·제품 current/kernel/native guard 완화0이다. 최종 Ruff/format6·mypy4·설계/OpenAPI/CRI descriptor/diff 검사 통과다.
실제 GET·공식 TLS CLI 전후 제품4 UID/spec/Ready1·API/DB Pod/Secret hash·node UID/boot/helper·Draft1/placement1/Ready scope5/policy2/Credit 보존이다. 같은 기존 fixture read token2 재사용·새 token/만료 연장0이다.
양 노드 configz와 AMD 기존 RO helper로 host532 payload695/hash·GPU mapping1/CDI3/driver/file/directory pin·known primary API sandbox config를 읽었다. host exec는 실제·host write/새 resource/source CAS/group/예약/GPU/first native·kubelet 신호/device BPF·수동 DB/보존35DB/old pilot 접촉0이다.
처음 access 인자 오류·crictl status NotFound2·direct Python quoting 실패·사용자 읽기 참고 경로 오류를 보존했다. typed actual Pod UID selector+same sandbox Status 및 보정된 공식 CLI 읽기가 성공했다. NotFound를 Pod 부재/반환으로 해석0이다.
기존 source1483 중 제품3/test1 변경·다른1479/native70·SQL/lock63·원본11/frozen45/history·직전 private46+42+343 보존·새 /tmp fixture 종료/자체 PostgreSQL 잔존0이다. 신규 제품1/test1·source1485다.
현재 image523/AMD host532·마지막 source7·개발535 미설치다. **완전한 독립 입력·checked first whole/Owned/GPU/물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다. 새 prefix native/state/netns 부재를 보존·미래 inode/PID/Pod/receipt 작성0이다.
**다음 P1-O3 개발·시험:** 기존 승인 RW parent의 explicit private layout 준비→실제 pin/나머지 독립 opaque/native·actual group/Pod selector·원래 manager FD 유지/조건부 복구→이번 필요한 변경을 한 coherent 공식 offline 설치/source current CAS로 묶어 checked first whole/Owned를 실행한다. 완료한 공급만 반복·static 준비 없는 Unknown/일회성 SELF probe0이다.
이어 실제 GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 usage/release/원장/Credit 비영 정산/멀티노드→같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·목표 축소0이다.

## v0.534 이력 — 독립 런타임 opaque 정책의 닫힌 작성 경로

[계약·구현](runtime-cri-policy-authoring-v0534.md)/[로컬·실제 읽기 검증](../evidence/runtime-cri-policy-authoring-v0534-2026-10-11.json).
기준 `237dee1` / schema062다. 독립 runtime 잔여 필드 dict를 원래 opaque bytes로 작성하는 `runtime_cri_policy.sandbox_policy/create_policy`를 제품 Python 패키지에 추가했다. 미래 full RPC/member/CID/program을 만들거나 전송0이다.
동결 descriptor·기존 opaque 검사를 재사용하고 unknown/alias/null/coercion·금지된 member/program/중앙 resource 필드는 empty/default여도 거절한다. 반복 순서·message presence·나머지 runtime/security/mount/device/annotations를 보존한다. 자동 승인 출처·새 source/profile/API/console·journal·회계기0이다.
신규52 포함 관련7파일 **354 수집/실행/통과**·fail/error/skip0·경고2·같은 source/고유 case/collection-JUnit exact다. 전체553파일 **15,335 수집만/전수 실행0**·초기 집중50 중복 합산0이다. 32 경쟁과 두 새 프로세스의 작성/원본 보존을 시험했다.
기존 source1481 전부/native70·SQL/lock63·원본11/frozen45/history·직전 private42+343 보존·새 /tmp fixture 종료/자체 PostgreSQL 잔존0이다. 새 제품1/test1·source1483이며 기존 ingress/중앙 current/native/회계 코드 변경0이다.
실제 GET·공식 TLS CLI로 제품4 UID/spec/Ready1·API/DB Pod/Secret hash·node UID/boot/helper·Draft1/placement1/Ready scope5/policy2/Credit 전후를 보존했다. 같은 fixture issuer/key/subject 1시간 읽기 token2만 private 발급·제품 자격/범위 만료 연장0이다.
actual cluster resource 변경·pilot host exec/write·source CAS/새 group/예약/GPU·kubelet 신호/device BPF·수동 DB/보존35DB/old pilot DB 접촉0이다. 제품 image523/current 읽기와 마지막 host532/source7 검증을 구분·이번 host prefix/source readback0/개발534 host 설치0이다.
**완전한 실제 opaque/native 선언·first whole/Owned/GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다. 작성 성공·TEST literal·hash를 native/반환 승인으로 해석0이다.
**다음 P1-O3 개발·시험:** 이번 제품 함수를 operator-side 준비에 사용해 실제 독립 runtime 값으로 완전한 정책/native 입력을 준비하고 actual group/Pod selector·원래 manager FD 유지/조건부 original 복구→coherent prefix `runtime-pilot-f08b9ecbfab824c91bf9c0d8f4cf67ed`/source7의 한 retained owner checked first whole/Owned를 연결한다. 작성기만을 위한 완료 공급/rollout 반복·static 준비 없는 Unknown·일회성 SELF probe0이다.
효과 직전 current scope/권한/UID/boot/primary feature/공유 Pod 영향→실제 GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 usage/release/원장/Credit 비영 정산/멀티노드→같은 P2 사용자/복구→P3 운영/RC/최종 전수 실행이다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·목표 축소0이다.

## v0.533 이력 — 미해석 자원·RPC의 중앙 조회 전 거절

[계약·구현](runtime-member-input-preflight-v0533.md)/[로컬 검증](../evidence/runtime-member-input-preflight-v0533-2026-10-11.json).
기준 `be7d5e2` / schema062다. P1-O3 미해석 선언의 device/자원·RPC 검사가 중앙 멤버 조회 뒤였던 순서를 보정했다. 기존 intent/RPC 검사를 공통 순수 함수로 재사용해 조회·operator 자격 보유 전에 거절한다.
미래 Binding/attempt/generation/time/Pod/native 권위를 생성0·중앙 current/graph/실제 Pod·effect-time/lease/S1/CAS·기존 usage/release/원장/Credit 경계는 그대로다. 모든 나머지 static 입력 준비나 실제 first 수용을 완료했다고 표시0이다.
신규45 포함 관련14파일 **585 수집/실행/통과**·fail/error/skip0·경고2·고유 case/같은 source/collection-JUnit exact다. 전체552파일 **15,283 수집만/전수 실행0**·집중163 중복 합산0이다.
초기 baseline45 실패와 sandbox 집중30 실패/133 통과를 보존했다. 선언 JSON tuple/list 비교22는 TEST assertion을 보정·기존 kernel 신원 거절8은 같은 제품 검사를 실행 호스트에서163 통과로 검증했다. 제품 kernel/native guard 완화0이다.
source1481 중 기존 제품3 변경/신규 test1·기존 다른1477/native70·SQL/lock63·원본11/frozen45/history·직전 private343+69 보존·새 /tmp PostgreSQL fixture 종료/자체 잔존0이다.
이번 실제 cluster 읽기/변경·pilot host exec/write·source CAS/새 예약/GPU·kubelet 신호/device BPF·수동 DB/보존35DB/old pilot DB 접촉0이다. 마지막 실제 image523/host532/source7을 이번 current snapshot으로 표시0·개발533 미설치다.
**첫 whole/Owned/실제 GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다.
**다음 P1-O3 개발·시험:** coherent prefix `runtime-pilot-f08b9ecbfab824c91bf9c0d8f4cf67ed`/source7을 유지하고 나머지 독립 opaque/native·실제 group/Pod selector·원래 manager FD 유지/조건부 original 복구→한 retained owner의 workstation1 checked first whole/Owned를 연결한다. 공급/rollout 반복·static 준비 없는 Unknown/일회성 SELF probe0이다.
효과 직전 current 권한/scope/UID/boot/primary feature/공유 Pod 영향 재검사→GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드→같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·새 회계기·fixture/ACK/Pod 종료로 실제 수용 추정0이다.

## v0.532 이력 — 현재 FIRST 검사의 양 노드 설치와 source CAS 연결

[공급·계약·영향](runtime-current-guard-host-supply-v0532.md)/[실제·로컬 검증](../evidence/runtime-current-guard-host-supply-v0532-2026-10-11.json).
기준 `bc52b45` / schema062·source1480/native70 변경0이다. installed host527에 없던 개발528/529 native floor·전환 전 FIRST 검사를 기존 공식 offline 경로로 양 node에 실제 설치했다.
wheel7/dependency31/arch·whole ELF6·paired manifest2/v6 capsule2·현재 payload695/lock export를 offline 빌드/대조했다. selected native builder input38과 repository native70은 별도 수다.
새 prefix `runtime-pilot-f08b9ecbfab824c91bf9c0d8f4cf67ed`의 fresh Python/CLI27/artifact46·handler·native version/config dump·원래 FD 없는 frontend exit2·같은 현재 guard 모듈을 검증했다. 원래 UID 정리 후 같은 readback이다.
기존 install3-cap/hostPID/Unconfined/RO root/RW exact parent/NNP 설정/RuntimeDefault·privileged=false/hostNetwork=false·SA token0 경계다. installer3을 actual native parent13/CNI child 실행으로 표시0이다.
같은 source ID4/principal/profile/capability/device/scope의 공식 TLS CAS6→7·exact replay4/FIRST4/current loader4·old-token401×4/stale-CAS412×4가 통과했다. 새 raw/retained·ACK0/central session0은 allocation/fence/반환 권위가 아니다.
기존 원문175/Gap/key/outbox/history·AMD 과거 capsule12/ARM8·원래 parent/mount/pin을 보존했다. 새 source leaf8/file28·총203이다. 임시 Pod3/정책3 original UID 정리·system Pod0·정리 후 source4 current TLS reopen이다.
초기 source preflight는 local private directory0775를 거부·외부 효과0/실패 보존 후0700 보정·제품 guard 완화0이다. 새 prefix/stage/source leaf 쓰기는 실제 host 영향이며 host write0이라고 표시하지 않는다.
관련4파일 **128 수집/실행/통과**·fail/error/skip0·경고2·74.95초·같은 source/고유 case/collection-JUnit exact다. 전체551파일 **15,238 수집만/전수 실행0**·신규0·이전349/449 중복 합산0이다.
제품4 UID/spec/Ready1·API/DB Pod·Secret hash·node UID/boot/helper·공식 TLS Draft1/placement1/Ready scope5/policy2/Credit 금액 전후 보존·만료 `2026-10-11T15:08:20.940314Z` 연장0이다.
SQL/lock63·원본11/frozen45/history·직전 private69+371 보존·이번 DB fixture 기동/잔존0이다. 수동 DB/보존35DB/old pilot DB·기존 host 설정/kubelet 신호/device BPF·제품 rollout·새 group/예약/GPU/native facts0이다.
installed image523/host532/source7이다. **현재 host/source 공급 완료·첫 whole/Owned/실제 GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다.
**다음 P1-O3 개발·시험:** 이번 coherent prefix/source7을 다시 공급하지 않고 독립 나머지 opaque/native·실제 group/Pod selector·원래 manager FD 수명/조건부 복구를 연결한다. static 준비 없이 Unknown을 만들거나 일회성 SELF probe로 parent/S1을 소비하지 않는다.
한 retained owner에서 효과 직전 current scope/권한/UID/boot/primary feature/공유 Pod 영향→workstation1 checked first whole/조건부 원복·Owned 복구→실제 GPU/독립 allocation·fence/raw/headACK/current/물리 반환·기존 usage/release·원장·Credit 비영 정산/멀티노드다.
이어 같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 동일 승인 질의·Unknown/Credit/slot 강제 해제·중복 회계기·fixture/ACK/Pod 종료로 실제 수용 추정·선택 기능/종료 조건 축소0이다.

## v0.531 이력 — 실제 GPU device 거절 원인과 SELF 기동 순서 검증

[계약·실제 원인](runtime-device-policy-cause-v0531.md)/[실제·로컬 검증](../evidence/runtime-device-policy-cause-v0531-2026-10-11.json).
기준 `b0c397e` / schema062다. 기존 승인13을 같은 workstation1 전용 Pod에 적용·동일 권한 재승인0이다. privileged=false/hostPID/RO host root/RW exact parent/hostNetwork=false 경계다.
실제 root→SELF cgroup5의 원래 FD·identity·direct/effective IDs를 전후 대조했다. 상위4에는 program0·container leaf에는9581/9585 두 개가 있고 원문55/64 instructions를 보존했다.
BPF13/15/16 읽기만·load/attach/detach/test-run0·원래 cgroup view 복원이다. 실제 /dev/null 읽기 성공·NVIDIA3 open EPERM과 offline12 contexts/24 evaluations가 일치한다. write/mknod syscall0이다.
두 leaf device 정책은 GPU 거절의 충분한 원인·추가 capability는 device 허가가 아니다. 다른 LSM/driver 배제나 배치 뒤 접근 성공·root/ancestor의 미래 허가를 증명하지 않는다. 임의 filter 변경/privileged 우회0이다.
기존 제품 순서는 parent Known→creator Known→원래 SELF custody→원래 handle→daemon/owner→GPU driver다. unplaced Pod의 진단 실패와 실제 전체 경로의 성공/실패를 구분한다.
정상·parent/creator 응답 유실·SELF/handle 실패의 신규5는 원래 local pidfd/S1/child를 사용·PID1/배치는 TEST다. 실패 후 daemon intent/spawn·같은 session 재시도0·S1 pending 보존이다.
관련5파일 **349 수집/실행/통과**·fail/error/skip0·경고2·64.88초·같은 source/고유 case/collection-JUnit exact다. 전체551파일 **15,238 수집만/전수 실행0**·집중5 중복 합산0이다.
초기 offline context 집계 AssertionError와 잘못된 시험 경로 exit4/실행0을 보존·제품 guard 완화0이다. source1480 중 시험1만 변경·제품/native70·SQL/lock63·원본11/frozen45/history·직전 private71+77+94 보존이다.
Pod1/정책1 original UID 정리·제품4 UID/spec/Ready1·Secret hash·API/DB Pod/node/helper 전후 보존이다. 현재 공식 TLS Draft1/placement1/Ready scope5/policy2/Credit은 직전530 종료 snapshot과 대조·이번 시험 전 snapshot으로 표시0이다.
DB fixture 기동/잔존0·수동 DB/보존35DB/old pilot DB·host 파일 쓰기/process 이동/kubelet 신호/S1/새 예약/GPU/source CAS0이다. API 부재/Pod 종료/ACK를 반환으로 해석0이다.
installed image523/host527/source6 유지·개발529 미설치다. **first whole/Owned/실제 GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다.
**다음 P1-O3 개발·시험:** 확인한 leaf 원인 진단·완료 제품 rollout 반복 대신 개발529 coherent 설치 조합과 독립 opaque/native/source·실제 group/Pod selector·원래 manager FD/조건부 복구를 준비한다. 일회성 SELF probe로 parent/S1을 소비하지 않는다.
한 retained whole owner에서 효과 직전 current scope/권한/UID/boot/primary feature/공유 Pod 영향을 재확인→checked first/조건부 원복·Owned→실제 GPU/독립 allocation·fence/raw/headACK/current/물리 반환·기존 usage/release·원장·Credit 비영 정산/멀티노드다.
이어 같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 동일 승인 반복 질의·Unknown/Credit/slot 강제 해제·중복 회계기·선택 기능·종료 조건 축소0이다.

## v0.530 이력 — 승인13의 실제 전달과 원래 FD 준비 검증

[계약·실제 영향](runtime-native-parent-envelope-acceptance-v0530.md)/[검증](../evidence/runtime-native-parent-envelope-acceptance-v0530-2026-10-11.json).
추가7 변경분 승인·workstation1 실제13-cap 전달과 원래 kubelet/primary FD 준비·원복을 검증했다. GPU 장치 open EPERM·실제 first whole/GPU/반환/비영 정산은 미완료다.
관련111 수집/실행/통과·전체15,233 수집만·source1480 변경0·원래 UID 정리·제품/DB 보존이다. 동일7 재승인 없이 device 접근/기존 creator·S1 순서→P1 실제 수용→같은 P2→P3/전수 실행으로 진행한다.

## v0.529 이력 — FIRST native 사전 검사와 전환·bind 이전 거절

[설계·계약](runtime-kubelet-native-preflight-v0529.md)/[로컬 검증](../evidence/runtime-kubelet-native-preflight-v0529-2026-10-11.json).
동일 기존 검사와 FIRST 공통 frame을 재사용해 예상 가능한 부족을 node 전환/listener 생성 전 거절한다. 새 helper authority/회계기/권한/mask0·생성과 read/cleanup 분리 유지다.
관련449 실제 통과·15,233 수집만·actual host/cluster/GPU0·첫 배포판 미완료다. 위7 변경분 확정 후 실제 first whole/GPU/독립 증거/기존 비영 정산→P2→P3이며 metadata TEST 성공을 대체 완료로 삼지 않는다.

## v0.528 이력 — 실제 native capability 차이 확인과 S1 이전 거부

[설계·계약](runtime-native-launch-envelope-v0528.md)/[실제·로컬 검증](../evidence/runtime-native-launch-envelope-v0528-2026-10-11.json).
기존 native 요구를 늘리는 제안이 아니라 실제 승인6과 기존 mask13의 불일치 수정이다. FIRST writable S1 이전의 deny-only 검사로 불필요한 실패 intent를 피하고 read/Owned 경계를 유지한다.
553 실제 통과·15,198 수집만·새 host grant0·actual GPU/비영 중앙 정산 미완료다. 새7 변경분 확정 뒤 current 조합의 actual first whole을 수행하고 선택 helper로 완료 조건을 대체하지 않는다.

## v0.527 이력 — 실제 serving handler 결함 보정과 첫 기동 사전 검증

[설계](runtime-serving-handler-current-v0527.md)/[검증](../evidence/runtime-serving-handler-current-v0527-2026-10-11.json). 기준 `9f2be2c` / schema062·제품 image523 유지다.
실제 승인 RuntimeClass handler `gpu-platform-scoped`와 기존 전용 containerd의 `gpu-platform`/`runc` 두 handler가 맞지 않는 원인을 확인했다. 원래 Run handler 전달·고정 upstream lookup을 대조했다.
같은 backend/path/제한 options의 고정 alias만 installer에 추가하고, 공식 FIRST 경로가 원래 private config의 FD/inode/bytes SHA와 현재 member handler를 listener/S1/native 전에 검사하도록 보정했다. legacy 해독·Owned/read/cleanup 경계는 유지한다.
신규36 포함 관련15파일 **531 수집/실행/통과**·fail/error/skip0·동일 source/고유 nodeid/collection-JUnit exact·317.52초·경고2다. 전체549파일 **15,153 수집만/전수 실행0**이다.
보정 wheel7/dependency31/arch/whole ELF6/capsule2/payload695를 offline 빌드·양 node에 실제 설치했다. 새 prefix는 `runtime-pilot-ca632d9a3a1521010abe57a6206b9fe0`이다.
installed CLI27/artifact46/현재 handler 정책/native config dump·원래 FD 없는 frontend exit2/정리 전후 readback을 검증했다. 동일 source4 공식 CAS5→6/replay4/FIRST4/current reopen4/old-token401×4/stale-CAS412×4가 통과했다.
workstation1 기존 원문147/새28·capsule12와 ARM capsule8·원래 parent/mount/link pin/defaults inode·bytes/99 부재를 보존했다. 임시 Pod3/정책3은 원래 UID 조건 정리·system Pod0·emptyDir 물리 삭제나 GPU 반환으로 해석0이다.
actual device-plugin은 CDI annotations/CRI·UUID·PASS_DEVICE_SPECS=true다. 추측한 NVIDIA 환경변수 allowance는 추가하지 않았다. 실제 사용자 private user-spec은 공식 TLS CLI로 비공개 읽기만 했다.
같은 Draft1/placement1/Ready scope5/policy2/Credit 유지·제품 image523 유지·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다. source 등록/빈 retained·ACK0/session0은 actual allocation/fence 증거가 아니다.
source1478 중 기존4 변경/신규 test1·native70·SQL/lock63·원본11/frozen45·signed history·직전private358 보존이다. 보존35DB/기존 pilot DB/수동 SQL·kubelet 설정/신호·새 예약/group/GPU0이다.
**first whole/Owned endpoint/GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판은 미완료**다. 이번 공급은 실제 handler 결함 수정이며 완료 공급/rollout을 대체 작업으로 반복하는 것이 아니다.
**다음 P1-O3 개발·시험:** 이 prefix/source revision6를 사용해 독립 나머지 opaque/native·실제 group/Pod selector·원래 manager FD 수명→효과 직전 current scope/UID/boot/권한/primary feature/공유 Pod 영향→workstation1 checked first whole/조건부 원복·Owned 복구다.
static 준비 없이 새 Unknown을 만들거나 incoming packet/fixture를 자기 승인하지 않는다. 이어 양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 usage/release·원장·Credit 비영 정산/멀티노드→같은 P2 사용자/복구→P3 운영/runbook/RC/최종 전수 실행이다. 동일 범위 재승인·Unknown 강제 해제·새 회계기·선택 기능·종료 조건 축소0이다.

## v0.526 이력 — 최신 host 설치와 기존 source의 실제 CAS 연결

[설계](runtime-current-host-source-supply-v0526.md)/[검증](../evidence/runtime-current-host-source-supply-v0526-2026-10-11.json).
새 helper/권위가 아니라 기존 offline installer·공식 source CLI/CAS를 재사용해 actual host 조합2/source4 연결을 완료했다. server 변경0이므로 완료 image import/제품 rollout 반복0이다.
관련700 실행/통과·전체15,117 수집만·제품 image523/기존 중앙 회계/Unknown 보존이다. 다음은 supply를 다시 대체 작업으로 하지 않고 실제 first whole/원래 manager FD·조건부 원복/Owned→GPU/독립 증거/기존 비영 정산이다. 동일 승인 재질문/종료 조건 축소0이다.

## v0.525 이력 — 현재 kubelet termination 파일의 제한적 late binding

[설계](runtime-termination-mount-v0525.md)/[검증](../evidence/runtime-termination-mount-v0525-2026-10-11.json).
불가능한 미래 임의 파일명 사전 승인을 한 필드의 닫힌 class로 교체했다. current Pod/원래 ingress·독립 root pin/O_PATH를 재사용하고 다른 opaque/native는 exact 유지다.
같은 S1 원문·Unknown/무재전송·중앙 회계 유지·생성 검사와 metadata close/Owned/read/result 분리다. 신규63·관련859 실행/통과·전체15,117 수집만이다.
실제 제품 image523 유지·host 변경/새 예약/GPU0·개발525 미설치·첫 배포판 미완료다. 다음은 이미 승인된 coherent host first whole/Owned 복구·GPU/독립 반환/기존 비영 정산이다. 완료 supply/standalone probe를 대체 작업으로 반복하지 않는다.

## v0.524 이력 — 부모 manager와 현재 member 해석 연결

[설계·계약](runtime-manager-member-resolution-v0524.md)/[검증](../evidence/runtime-manager-member-resolution-v0524-2026-10-11.json). 기준 `240ba3a` / schema062·actual 제품 image523 유지다.
manager가 승인된 완전 SELF·원래 kubelet/primary FD를 먼저 확인하고 기존 공식 현재 member 해석을 직접 호출한다. caller의 binding/attempt/generation/시간 재조립·새 권위/회계기0이다.
기존 중앙→실제 Pod/LWS graph→중앙/graph 재검사와 private credential/current를 재사용·해석은 detached 입력·기존 signed S1/원문/Unknown/first-attempt 경계 유지다.
신규16은 실제 로컬 Unix/pidfd/private 파일·격리 제품 child/publication·32 경쟁/실패/새 reader 재검사다. 중앙/Pod/opaque/native 긍정은 TEST·실제 native preflight 거절은 수용 성공이 아니다.
관련17파일 **602 수집/실행/통과**·fail/error/skip0·동일 final source/고유 case/collection-JUnit602 exact·fresh /tmp PG 종료/제거다. 집중31 통과·초기30 통과/1 TEST tuple-list 비교 실패는 중복 합산0이다.
전체547파일 **15,054 수집만/전수 실행0**·source1475/기존1473/native70·SQL/lock63·원본11/frozen45/history/직전private164 보존이다.
actual owner/cluster/양 노드 UID·boot/helper·제품4 Ready1/Secret UID·원래 kubelet ELF/argv/start-ticks·defaults inode/bytes/99 부재 재확인이다. configz endpoint는 원래 primary다.
RO helper로 기존 capsule10/source119·원래 parent/link-pin mount·빈 stage를 SHA/inode/mode 대조했다. 보존 확인은 현재 source/fence 권위나 새 설치 수용이 아니다.
featureGates 미표시만으로 추정0·같은 보유 ELF의 `--help` 기본 EventedPLEG=false와 원래 argv override0을 대조했다. 진단 PID는 실행 권위가 아니며 효과 직전 재검사는 필수다.
같은 installed TLS 사용자/운영자 Draft1/placement1/Ready scope5/policy2/Credit 금액 유지·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다.
**개발524 연결 미설치·new whole host prefix/manager native·GPU/독립 물리 반환/중앙 비영 정산·첫 배포판 미완료**다. host 설정/원래 kubelet signal/source CAS/새 예약·group/dispatch/수동 DB·보존35DB/기존 pilot DB 접촉0이다.
**다음 P1-O3 개발·시험:** actual group/Pod selector·독립 opaque/native 입력·같은 capsule/source·원래 manager FD 수명을 연결→효과 직전 scope/UID/boot/권한/feature/영향→workstation1 checked first whole/조건부 원복·Owned endpoint 복구다.
완료 image import/rollout·standalone helper 반복이나 fixture UID/Run 자기승인으로 대체0·양 arch CNI-NP/GPU·allocation/fence/raw/headACK/current/물리 반환·기존 비영 중앙 정산/멀티노드→같은 P2 사용자/복구→P3 운영/runbook/RC/최종 전수 실행이다. 동일 승인 재질문/Unknown 강제 해제/선택 기능·종료 조건 축소0이다.

## v0.523 이력 — 최신 manager/Owned 경로의 offline 공급과 실제 제품 갱신

[설계·공급·경계](runtime-product-manager-supply-v0523.md)/[검증](../evidence/runtime-product-manager-supply-v0523-2026-10-11.json).
제품 source `140a571`의 wheel7·현재 payload694·amd64/arm64 whole ELF6/v6 capsule2를 offline 빌드·로컬 stage했다. host prefix/manager native 기동은 아직 아니다.
새 `local-v0523` image의 원래 base/layer·source label·payload694·console27/pip check를 검증했다. capsule은 credential/key0·ARM native 실행0이다.
actual owner/cluster/node UID·boot·helper/제품4·Secret·scope를 재확인→승인 TLS 전송→same original import Pod Succeeded/exit0/marker·durable ACK/native ref/content 수용→CPU smoke 성공이다.
임시 import4/smoke1은 original UID 조건으로 정리했다. smoke 첫 receipt는 API 부재 미관측으로 거부→같은 journal/UID GET으로 완결·실제 DELETE1/재발행0이다. 이미지·원문·이력은 보존했다.
기존 공식 updater의 current 권한·4대상 prevalidate·UID/RV CAS로 release-only Secret1/제품4를 갱신·같은 입력 rerun 수용·새 Pod/image ID/current spec/Ready1 재확인했다.
제품 UID/SA·PVC2 UID/Bound·DB Pod UID·비release Secret/DB역할·OIDC/TLS/archive/catalog/scope 자격·dependency UID/노드 boot/helper는 보존했다. 과거 worker full-spec/Pod-pin receipt 재사용0이다.
같은 installed TLS API/CLI의 Draft1/placement1/Ready scope5/policy2/Credit 금액 전후 동일·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다.
관련16파일 **588 수집/실행/통과**·신규10·fail/error/skip0·경고2·326.37초·같은 final source SHA·fresh /tmp PG 종료/제거다. focused95 통과는 중복 합산0이다.
전체547파일 **15,038 수집만/전수 실행0**·source1475/기존1473 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private48 보존이다.
collection/JUnit584 nodeid exact·random TEST 인증서4는 동일 source·subject/issuer/SAN/CA/validity/algorithm/변형으로 대조·제품/시험 guard 완화0이다.
**actual 제품 image523 설치 완료·new whole host prefix/manager first native/GPU/물리 반환/중앙 비영 정산 미완료·첫 배포판 미완료**다. 이번 source CAS/host 설정 변경/kubelet signal/GPU/수동DB접속0이다.
**다음 P1-O3 개발·시험:** actual group/Pod selector·독립 opaque/native 입력과 같은 capsule/source/manager original FD 수명 연결→효과 직전 scope/UID/boot/current 권한/primary feature/영향 검사→workstation1 checked first whole/조건부 원복·전체 endpoint/Owned 복구다.
완료 image import/제품 rollout·standalone helper만 반복하지 않고 양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드→같은 P2 사용자/복구→P3 운영/runbook/RC/전수 실행으로 진행한다.
동일 승인 재질문·보존35DB/기존 pilot DB 접속/기동/migrate·Unknown 강제 해제·추가 회계기/SQL/권한·선택 기능/종료 조건 축소0이다.

## v0.522 이력 — 원래 frontend의 부모 manager와 제품 자식 기동

[설계·계약](runtime-kubelet-manager-v0522.md)/[검증](../evidence/runtime-kubelet-manager-v0522-2026-10-11.json).
승인된 부모 SELF가 원래 kubelet/primary FD를 보유하고 고정 제품 자식을 gate로 기동하는 내부 Python API를 연결했다.
own Popen child의 실제 pidfd/신원·NoNewPrivs/capability envelope를 검증하고 private 입력 fsync 후 공식 first serve→v521 publication을 실행한다.
원래 signed S1/creator/원문·현재 권한·회계는 그대로다. 첫 시도/ACK 유실/unknown signal 재시도0·live/uncertain custody 폐기0·원래 leaf/borrowed FD 보존이다.
신규15는 actual 로컬 Unix/kernel/pidfd/SCM_RIGHTS·isolated 제품 child/공식 first serve·32 경쟁/실패/변조 시험이다. 실제 unprivileged native preflight가 첫 writable S1 전에 거부한다.
bootstrap/native 선언·primary backend/sleeping producer는 TEST·metadata publication/child exit는 native readiness·물리 반환·GPU 정산이 아니다.
관련16파일 **544 수집/실행/통과**·최종 fail/error/skip0·세 분할 같은 final source SHA/고유 case·각 경고2다. PostgreSQL fixture 의존성/기동/접속0이다.
전체547파일 **15,028 수집만/전수 실행0**·source1475/기존1472 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private99 보존이다.
초기14 passed/fixture teardown error2와 focused14 통과는 보존·최종 수 합산0·제품 guard 약화0이다.
이번 actual cluster GET/mutation·host exec/변경·kubelet signal·GPU·제품DB 연결/source CAS0·마지막 actual v513/image512와 구분한다.
**개발 v522 미설치·실제 installed manager 수명/whole endpoint·GPU/독립 물리 반환/중앙 비영 정산 미완료·첫 배포판 미완료**다.
**다음 P1-O3 개발·시험:** coherent offline wheel/capsule 공급·actual group/Pod selector/독립 opaque와 installed manager original FD 수명을 연결한다.
같은 승인 범위에서 효과 직전 scope/UID/boot/current 권한/primary feature/영향 대조→workstation1 checked first whole/조건부 원복→양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드다.
그 뒤 같은 P2 offline/API·CLI·worker 사용자/장애·복구→P3 운영/runbook/RC/최종 전수 실행·동일 승인 재질문/보존35DB 접촉/Unknown 강제 해제/추가 회계기/선택 기능/종료 조건 축소0이다.

## v0.521 이력 — 원래 frontend 자원의 manager 전달

[설계·계약](runtime-kubelet-fd-custody-v0521.md)/[검증](../evidence/runtime-kubelet-fd-custody-v0521-2026-10-11.json).
원래 listener·kubelet pidfd·primary 서버 pidfd를 이미 알고 있는 manager에 SCM_RIGHTS로 전달하는 구현을 추가했다.
양쪽 실제 kernel peer/독립 보유 원래 객체·closed metadata를 확인하고 copies를 ACK 전에 보존한다. ACK 유실·32 경쟁은 재전달/새 producer 채택0이다.
공식 v4 first serve는 최초 writable S1/native startup 전에 publication/current를 확인한다. inspect/check/checked activation은 publication0·inherited 복구 설정은 first-start hook 제거다.
원래 producer 종료 후 받은 FD로 기존 v520 recovery 입력/같은 원래 primary 서버의 새 wire를 구성한다. 원래 signed creator/원문·현재 권한·회계 경로는 그대로다.
신규38은 실제 로컬 Unix/SCM_RIGHTS/kernel/pidfd·자체 TEST producer 종료·ACK 유실/변조·32 경쟁·FD flags/변조/거부와 공식 순서 시험이다. bootstrap/native/current 긍정·CLI lifecycle/publication 성공 seam은 TEST다.
관련15파일 **529 수집/실행/통과**·최종 fail/error/skip0·세 분할 동일 최종 source SHA/고유 case 중복0·각 경고2다. PostgreSQL fixture 의존성/기동/접속0·임시 DB 잔존0이다.
전체546파일 **15,013 수집만/전수 실행0**·source1473/기존1470 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private81 SHA 보존이다.
초기 identity JSON 배열/tuple 비교 결함·TEST primary mode 실패·ACK boolean/integer 검토 보강 전 실행은 보존·최종 수 합산0이다.
실제 pilot readonly 재확인: 원래 cluster/subject/노드 UID·boot/제품4 UID·spec·Ready1/Secret UID·data SHA/dependency UID 동일·actual image512 유지다. Secret 출력0·제품 DB 연결/클러스터 mutation/host exec·변경/GPU/source CAS0이다.
**실제 installer manager launcher/FD 전달 설치·actual 전체 endpoint/GPU·독립 물리 반환·중앙 비영 정산은 미완료**·개발 v521 미설치·첫 배포판 완료 아님이다.
**다음 P1-O3 개발·시험:** 실제 launcher의 original FD publication/상속 연결→actual group/Pod selector·독립 opaque/coherent offline 공급이다.
동일 승인 범위에서 효과 직전 scope/UID/boot/권한/primary feature/영향 재검사→workstation1 checked first whole/조건부 원복→양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드다.
이어 같은 P2 offline/API·CLI·worker 사용자/장애·복구→P3 운영/runbook/RC/최종 전수 실행이다. 동일 승인 재질문·보존35DB/기존 pilot DB 접속·Unknown 강제 해제·추가 회계기·선택 기능·종료 조건 축소0이다.

## v0.520 이력 — 원래 signed Owned의 whole unary endpoint 복구

[설계·계약](runtime-kubelet-recovery-v0520.md)/[검증](../evidence/runtime-kubelet-recovery-v0520-2026-10-11.json).
v518 scoped broker·v519 요청 단위 native worker와 기존 sealed Go/whole ingress를 같은 원래 signed S1·CPU/GPU 공동 Owned로 연결했다.
원래 manager listener/kubelet pidfd·primary 서버 pidfd/socket pin을 보존하고 새 recovery SELF·own metadata child만 검증/종료한다.
이미 소비된 HTTP/2 wire 재사용 결함을 실제 로컬 프로세스 종료 시험으로 발견·수정했다. successor는 같은 원래 server에 새 metadata wire만 만들고 SO_PEERPIDFD/전후 original socket pin을 확인·numeric PID 채택/요청 replay0이다.
original signed image alias·fresh 현재 권한·native flock 해제 후 RPC/ACK·Known 멱등 receipt 유지·Run/Create/Start/native admission/새 journal/추가 회계기0이다.
공식 --serve-owned-kubelet의 private 입력/FD 상속·SIGTERM/INT own metadata stop·accepted drain·최종 fresh Owned 검사·기존 deny-only uncertain custody 보존을 연결했다.
원래 listener 공유 OFD flags를 고치지 않고 보존·보호 domain 실패는 primary-only 성공으로 우회하지 않는다.
실제 로컬 kernel/pidfd·Unix·sealed Go·Python owner 종료/successor 재시작과 별도 signed joint SQLite/native IPC·flock·기존 receipt 결합을 검증했다.
메타데이터 프로세스 시험의 signed/native/current ports와 joint 긍정 OS/native/current/daemon mapping은 TEST다. CLI 종료 seam도 TEST·이를 실제 production/GPU authority나 완전 subprocess E2E로 합치지 않는다.
GetContainerEvents/Evented PLEG stream은 이 복구 mode에서 FAILED_PRECONDITION·실제 kubelet feature 요구는 pilot 적용 전에 확인한다.
관련28파일 **873 수집/실행/통과**·신규58·최종 fail/error/skip0·세 분할 동일 최종 source SHA/고유 case 중복0·각 경고2·fresh /tmp PG 종료/제거다.
전체545파일 **14,975 수집만/전수 실행0**·source1471/기존1463 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private125 SHA 보존이다.
초기 consumed HTTP/2/STREAM-peer helper 결함과 TEST message/status/예외/fixture 위치 오류·검토 중 source 변경 실행은 보존·최종 회귀에 합산0이다.
**실제 manager의 원래 FD publication/전달·actual endpoint 복구/first GPU는 여전히 남음**·개발 v520 미설치·이번 actual cluster/host/GPU/source CAS/제품DB mutation0이다.
마지막 실제 v513/image512와 구분·실제 물리 반환/정산·첫 배포판 완료를 주장하지 않는다.
**다음 P1-O3 개발·시험:** 같은 manager FD publication/전달·actual group/Pod selector·독립 opaque/coherent offline 공급을 연결한다.
승인 scope/UID/boot/권한/primary feature/영향 대조→workstation1 checked first whole/조건부 원복→양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드다.
같은 P2 offline/API·CLI·worker 사용자/장애·복구→P3 운영/runbook/RC/최종 전수 실행 회귀·기존 승인 재질문/보존35DB·기존 pilot DB 접촉/Unknown 강제 해제/선택 기능·종료 조건 축소0이다.

## v0.519 이력 — 원래 native worker의 요청 단위 Owned 복원

[설계·계약](runtime-host-owned-cri-worker-v0519.md)/[검증](../evidence/runtime-host-owned-cri-worker-v0519-2026-10-11.json).
원래 retained shim pidfd·listening FD와 signed CPU/GPU 공동 Owned를 사용해 native worker를 요청 단위로 복원한다.
kernel caller를 native 복원 전에 인증하고 원래 CID의 state/terminate/kill/delete만 허용·create/start/admission0이다.
idle native flock0·효과와 최종 native/current 검사까지 원래 lease 유지·모든 native flock 해제 뒤 ACK다.
ACK는 원래 permission reference의 fresh 중앙 Owned·kernel/private custody 검사만 사용·긍정 grant 캐시/전체 native 재복원0·기존10초 유지다.
공식 --serve-owned-native-cri는 원래 FD 복제본만 사용·공유 OFD 비차단 flags 보존·종료 시 accepted drain/최종 fresh 권한 검사·자동 native cleanup0이다.
실제 로컬 signed SQLite/별도 프로세스 flock/Unix IPC/FD flags·32 제안 경쟁/새 worker reopen·철회/Unknown/ACK 유실을 검증했다.
새 joint 긍정 held/caller/native/current는 TEST·원래 fixture shim 종료·real kernel prefix/외부 parent 음성 검사와 기존 실제 peer 회귀는 별도다.
관련18파일 **579 고유 사례 검증**·신규27다. 최초579 실행은577 통과/TEST 연결 실패2·실제 CLI HTTP 철회 연결 보정 뒤 영향 파일27 수집/실행/통과다.
제품/다른 시험 SHA·공유 fixture/기타 AST 불변을 대조했다. 회귀 실제606 실행/604 통과·초기 실패2 보존·고유 사례 중복 통과 합산0·각 실행 경고2·fresh /tmp PG 종료/제거다.
전체543파일 **14,917 수집만/전수 실행0**·source1468/기존1463 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private55 SHA 보존이다.
초기 typed routing/ACK-flock·IPC budget/shared OFD 결함과 TEST Unknown/경쟁 기대 오류·검토 중 source 변경 실행은 보존·회귀 수 합산0이다. TEST 보정 뒤18파일 전수 재실행은 하지 않았다.
**whole frontend/Go ingress와 native worker의 전체 endpoint 프로세스 복구는 여전히 남음**·개발 v519 미설치·이번 actual cluster/host/GPU/source CAS/제품DB mutation0이다.
마지막 실제 v513/image512와 구분하며 실제 GPU/물리 반환/정산·첫 배포판 완료를 주장하지 않는다.
**다음 P1-O3 개발·시험:** 원래 manager의 frontend listening FD/kubelet pidfd publication·Go ingress를 이 worker와 v518 scoped broker에 연결해 전체 endpoint 장애/재시작을 검증한다.
같은 actual group/Pod selector·독립 opaque/coherent offline 공급→승인 workstation1 checked first whole/조건부 원복→실제 CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 비영 중앙 정산/멀티노드다.
같은 P2 offline/API·CLI·worker 사용자/장애·복구→P3 운영/배포/runbook/RC/최종 전수 회귀·동일 승인 재질문/보존35DB·기존 pilot DB 접촉/Unknown 강제 해제/추가 회계기/선택 기능·종료 조건 축소0이다.

## v0.518 이력 — 원래 signed Owned의 scoped CRI 조회·중지

[설계·계약](runtime-host-owned-cri-v0518.md)/[검증](../evidence/runtime-host-owned-cri-v0518-2026-10-11.json).
기존 readonly S1/최초 원문·signed CPU/GPU 공동 Owned·현재 중앙/native 권한을 사용해 8개 scoped 조회·중지를 연결했다.
원래 복구 flock은 외부 containerd RPC 전에 완전히 닫고, 호출 앞뒤 새 reader로 현재 권한·서명·같은 S1 원문을 재검사한다.
Start ACK 유실은 signed CID의 조회·중지를 허용하지만 Unknown/result/history는 그대로·생성/Start 재전송0이다.
공식 --invoke-owned-cri는 private 입력/token/CA/승인 actor custody와 daemon pidfd·socket pin을 확인하고 SHA만 출력한다.
실제 로컬 signed SQLite·별도 프로세스 flock·Unix gRPC·pidfd·32 경쟁/새 reader reopen·철회/응답 유실/변조 시험이다.
host/native/current 긍정과 joint daemon mapping은 TEST·실제 kernel listener TEST snapshot도 native 권위로 사용하지 않는다.
관련10파일 **306 수집/실행/통과**·신규32·최종 fail/error/skip0·세 batch 같은 source SHA/고유 사례 중복0·각 경고2다.
전체542파일 **14,890 수집만/전수 실행0**·fresh /tmp PG 종료/제거·source1466/기존1460 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private70 SHA 보존이다.
초기 TEST 디렉터리 모드 실패·검토 중 source 변경 preflight/초기 수집은 보존·최종 통과 수에 합산0이다.
**whole frontend/native worker 전체 프로세스 복구는 아직 미완료**·개발 v518 미설치·실제 cluster/host/GPU/source CAS/제품DB mutation0이다.
v513 마지막 실제 image512와 구분하며 GPU 물리 반환·정산·첫 배포판 완료를 주장하지 않는다.
**다음 P1-O3 개발·시험:** 원래 frontend listening FD/kubelet pidfd publication·native worker의 Owned 복원을 이 scoped broker에 연결해 실제 전체 endpoint 장애/재시작을 검증한다.
actual group/Pod selector·독립 opaque/coherent offline whole/current source→승인 workstation1 checked 전환/first whole/조건부 원복이다.
실제 양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 비영 중앙 정산/멀티노드→같은 P2 설치/API·CLI·worker 사용자/복구→P3 runbook/RC/최종 전수 회귀다.
동일 승인 범위 재질문·보존35DB/기존 pilot DB 접속·Unknown 강제 해제·추가 회계기·선택 기능/종료 조건 축소0다.

## v0.517 이력 — 현재 중앙 member 해석·효과 전 공식 기동 연결

[설계·계약](runtime-current-member-resolution-v0517.md)/[검증](../evidence/runtime-current-member-resolution-v0517-2026-10-11.json).
기존 operator-only member 조회·같은 잠금/권한/예약/Credit 검사로 실제 binding/attempt/generation/시간을 읽어 수작업 중복 입력을 제거했다.
공식 opt-in whole 기동은 private 입력/credential·실제 pre-entry SELF pidfd/boot→현재 중앙 member→기존 실제 Namespace/Node/RuntimeClass/LWS/Pod graph 앞뒤 대조를 host/S1 효과 전에 수행한다.
기존 deferred Run/Create·독립 opaque·S1 내구 원문·효과 직전 creator/native 검사 유지·중앙 결과는 Pod/boot/allocation grant가 아니다.
두 rank·철회·exact 시간 경계/Stop·응답 변조·32 경쟁/새 reader 재시작·graph/404/central-after·설정/token/CA 교체·유실·SELF 실패를 시험했다.
관련39파일 **1,573 수집/실행/통과**·신규68·최종 fail/error/skip0·세 batch 같은 source SHA/고유 case 중복0·각 경고2·fresh /tmp PG 종료/제거다.
전체541파일 **14,858 수집만/전수 실행0**·source1464/기존1456 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private73 SHA 보존이다.
초기 TEST import/기대 실패와 중앙 UTC 변환 결함·검토 중 source 변경 실행은 보존·최종 통과 수에 합산0이다.
**실제 group/Pod UID selector·독립 runtime opaque·전체 endpoint 프로세스 Owned 복구·coherent offline 실제 공급은 남음**·개발 v517 미설치다.
이번 실제 cluster/host/GPU/source CAS/제품DB mutation0·v513 마지막 실제 image512 기록과 구분·첫 배포판 미완료다.
**다음 P1-O3 개발·시험:** 같은 Draft의 실제 group/Pod 관측/첫 기동 순서와 기존 signed S1/raw의 whole endpoint scoped 조회·중지 복구를 연결한다.
coherent offline whole/current source→승인 workstation1 checked 전환/first whole/조건부 원복→양 arch CNI-NP/GPU·독립 raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드다.
그 뒤 같은 P2 공식 offline/API·CLI·worker 사용자/장애·재시작→P3 배포/복구/runbook/RC/최종 전수 회귀다.
동일 승인 재질문·완료 catalog 반복·보존35DB/기존 pilot DB 접속·Unknown 강제 해제·추가 회계기·목표 축소0다.

## v0.516 이력 — 미래 full Run 선요구 제거·현재 member와 첫 원문 결속

[설계·계약](runtime-deferred-run-v0516.md)/[검증](../evidence/runtime-deferred-run-v0516-2026-10-11.json).
명시적 opt-in으로 미래 Run protobuf 없이 인증된 첫 실제 Run을 현재 member/Pod·중앙 프로그램·독립 opaque와 대조한다.
Run 이전 Status/이미지/domain 조회는 불변 Python 신원만 사용·가짜 Run/config/CID/native 권위는 없다.
현재 Pod 앞뒤 검사→actual canonical Run pin→기존 RPC·S1 intent/current 재검사·최초 field-order 원문/Unknown 무재전송을 재사용한다.
실제 로컬 Go/Unix/gRPC/pidfd·S1·새 /tmp PG·실패/철회/32 경쟁/worker 재시작 시험이며 host/native/권한/Pod 긍정은 TEST다.
관련29파일 **1,231 수집/실행/통과**·신규64·최종 fail/error/skip0·세 batch 같은 source SHA/중복 case ID0·각 경고2다.
최종 분할 회귀: 599 passed, 2 warnings in 431.89s (0:07:11) / 358 passed, 2 warnings in 439.06s (0:07:19) / 274 passed, 2 warnings in 447.37s (0:07:27)·fresh /tmp PG 최종 종료/제거다.
전체539파일 **14,790 수집만/전수 실행0**·source1460/기존1453 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private61 SHA 보존이다.
초기 기대 실패3·harness 긴 Unix 경로 setup error19·검토 보강 중 이전 회귀 source 변경은 보존·최종 수에 합산0이다.
**actual group/attempt/Pod UID 선요구·전체 endpoint 프로세스 Owned 복구는 남음·개발 v516 미설치**·실제 cluster/host/GPU/source CAS/DB mutation0이다.
v513 마지막 실제 image512 기록과 이번 로컬 검증을 구분한다. 실제 GPU/물리 반환/정산·첫 배포판 완료는 아니다.
**다음 P1-O3 개발·시험:** 실제 member/Pod UID의 효과 전 결속·whole 첫 기동 순서·독립 runtime opaque와 기존 내구 원문/signed Owned의 endpoint 조회·중지 복구를 연결한다.
coherent offline whole/current source→승인 workstation1 checked 전환/first whole/조건부 원복→양 arch CNI-NP/GPU·독립 raw/headACK/current/물리 반환·기존 비영 정산/멀티노드다.
그 뒤 같은 P2 공식 offline/API·CLI·worker 사용자·장애·재시작→P3 배포/복구/runbook/RC/최종 전수 회귀다.
동일 승인 재질문·완료 catalog 반복0·보존35DB/기존 pilot DB 접속0·Unknown 강제 해제·추가 회계기·목표 축소0다.

## v0.515 이력 — 첫 CRI 원문 내구 보존·기존 signed Owned 대조

[설계·계약](runtime-host-cri-custody-v0515.md)/[검증](../evidence/runtime-host-cri-custody-v0515-2026-10-11.json).
명시적 opt-in으로 최초 Run/Create/Start wire·응답을 **기존 S1 SQLite**에 원자 보존한다.
원래 intent commit→현재 RPC 권한 재검사→한 번 전달·field-order 최초 bytes 유지·응답/ACK 유실 Unknown 무재전송이다.
별도 프로세스 raw reopen·fork/파일 교체/불변 chain·32 worker 경쟁과 실제 로컬 Go/gRPC/pidfd·concrete lease/source를 시험했다.
기존 signed CPU/GPU 공동 Owned 복구에서 actual member/CID·양쪽 현재 중앙 권한을 재검사하고 공식 CLI는 SHA만 출력한다.
host/native/Pod/권한 긍정은 TEST이며 actual cluster/host/GPU/물리 반환/정산·전체 CRI endpoint 복구 수용은 아니다.
관련31파일 **1,169개 고유 사례 검증**·신규56다. 최초1,169 실행은1,168 통과/1 실패였고 TEST fixture1줄 보정 후 영향70 수집/실행/통과다.
제품 코드/다른 시험 불변 SHA·AST와 case ID를 대조했다. 실제1,239 실행/1,238 통과·초기 실패1 보존·중복 통과 합산0·각 실행 경고2·fresh /tmp PG 종료/제거다.
전체538파일 **14,726 수집만/전수 실행0**·source1458/기존1443 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private38 SHA 보존이다.
초기 TEST import/fixture parameter/tuple-list 오류와 누락 no-custody 필드 실패를 보존한다. fixture 보정 뒤31파일 전체 재실행은 하지 않았다.
**full Run 및 actual group/attempt/Pod UID 선요구는 남음·개발 v515는 아직 미설치**·이번 실제 cluster/host/source CAS/DB/GPU mutation0이다.
**다음 P1-O3 개발·시험:** 인증된 최초 Run/actual member의 효과 전 결속·full Run 선요구 제거·실패/경쟁/재시작과 독립 runtime opaque 검증이다.
이번 내구 원문/Owned view를 전체 endpoint scoped 조회·중지 복구로 연결하고 coherent offline whole/current source를 공급한다.
승인 workstation1 checked 전환/first whole/조건부 원복→양 arch CNI-NP/GPU·독립 raw/headACK/current/물리 반환·기존 비영 정산/멀티노드다.
그 뒤 같은 P2 공식 offline/API·CLI·worker 사용자·장애·재시작→P3 배포/복구/RC/최종 전수 회귀다.
승인 범위 재질문·완료 catalog/설치 반복0·보존35DB/기존 pilot DB 접속0·Unknown 강제 해제·추가 회계기·목표 축소0·첫 배포판 미완료다.

## v0.514 이력 — 미래 Create 선요구 제거·현재 프로그램과 opaque 검증

[설계·계약](runtime-deferred-create-v0514.md)/[검증](../evidence/runtime-deferred-create-v0514-2026-10-11.json).
명시적 deferred 모드로 미래 full Create 대신 독립 승인 opaque residue와 기존 중앙 프로그램·현재 Pod 검사를 연결했다.
원래 Run CID 뒤 실제 canonical Create를 보관·pin하고 기존 native RPC를 한 번 전달한다. legacy full-wire 경로는 유지다.
준비 단계는 receipt 전 before_store·Create 단계는 기존 accepted Run receipt/current graph로 분리했다.
Create 이전 조회는 가짜 config/CID 없이 기존 verified image로 수행·응답 유실/경쟁/worker 재시작·Unknown 보호 유지다.
실제 로컬 Go/gRPC/Unix/pidfd 및 기존 concrete lease/source 경로·fresh /tmp PG 중앙 재검사 시험이다. native/Pod/authority 긍정은 TEST다.
관련21파일 **927 수집/실행/통과**·신규41·927 passed, 2 warnings in 846.81s (0:14:06)·fail/error/skip0·경고2·fresh /tmp PG 종료/제거다.
전체535파일 **14,670 수집만/전수 실행0**·source1454/기존1438 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private163 SHA 보존이다.
초기 fixture 비교/포트 연결/인자 오류·Go cache build 실패를 보존·초기 통과는 최종 수에 합산하지 않는다.
**actual group/attempt/Pod UID와 full Run 선요구는 남음·개발 v514는 아직 미설치**·이번 cluster/host/GPU/DB mutation0이다.
**다음 P1-O3 개발·시험:** 인증된 최초 Run 원문·actual member/Pod UID의 효과 전 결속과 실패/경쟁/재시작/원문 보존을 연결한다.
기존 custody/journal을 통한 실제 Create view·전체 프로세스 재시작/Owned 복원과 실제 runtime opaque 독립 승인은 아직 미완료다.
완전 입력/coherent offline whole/current source→승인 workstation1 checked 전환/first whole/조건부 원복→양 arch CNI-NP/GPU·독립 raw/headACK/current/물리 반환·기존 비영 정산/멀티노드다.
그 뒤 같은 P2 공식 offline/API·CLI·worker 사용자·장애·재시작→P3 배포/복구/RC/최종 전수 회귀다.
보존35DB/기존 pilot DB 접속0·완료 catalog/승인 반복0·Unknown 강제 해제·추가 회계기·목표 축소0·첫 배포판 미완료다.

## v0.513 이력 — 같은 scope catalog 권한·실제 철회/재설치 수용

[설계·명령](serving-catalog-scope-access-v0513.md)/[검증](../evidence/serving-catalog-scope-access-v0513-2026-10-11.json).
기존 canonical v2 route 정책·owner Ready snapshot·exact transport·내구 intent/UID pin/조건부 cleanup을 재사용한 공식 설치기를 추가했다.
실제 동일 Ready5/제품 route SA/API·user-worker에 RBAC10 설치→original UID 철회→새 journal/UID 재설치·최종 보존을 수용했다.
각 단계 두 consumer GET20/SSAR20·200→403→200·같은 placement-check 성공→ServingScopeUnavailable→성공이다.
완료 reopen POST0/DELETE0·실제 경쟁 한쪽 flock 거절·Secret/owner 자격 제품 전달/범용 권한0이다.
동일 Draft1/정책2/scope5/placement1/Credit·제품4 image512 UID/full spec/Ready1·Secret hash·node boot/helper·기존 worker 권한 유지다.
중앙 gp_api verify-full/READ ONLY·source4 revision4/등록16·예약/group/workload/hold/session/fact/usage/ledger0·relay 원래 pidfd 종료다.
관련10파일 **256 수집/실행/통과**·신규31·439.45초·fail/error/skip0·경고2·fresh /tmp PG 종료/제거다.
전체534파일 **14,629 수집만/전수 실행0**·source1453/기존1451/native70·SQL/lock63/원본11/frozen45/history/직전private258 SHA 보존이다.
**다음 P1-O3 개발·시험:** 같은 Draft의 actual group/attempt/Pod UID와 authenticated full Run/Create 최초 효과 순서·opaque 필드/중앙 프로그램 승인·실패/경쟁/재시작을 연결한다.
완전 입력/coherent whole/current source→승인 workstation1 checked 전환/first whole/조건부 원복·양 arch CNI-NP/GPU·독립 raw/headACK/current/물리 반환·기존 비영 정산/멀티노드다.
그 뒤 같은 P2 공식 offline/API·CLI·worker 사용자·장애·재시작→P3 배포/복구/RC/최종 전수 회귀다.
이번 reserve/start/GPU/host/kubelet signal/source CAS/DB DML0·보존35DB/기존 pilot DB0·완료 공급/게시/catalog 반복·Unknown 강제 해제·종료 조건 축소0·첫 배포판 미완료다.

## v0.512 이력 — 새 계약 실제 공급·동일 사용자 배치 게시·catalog 자격 잔여

[설계·절차](runtime-product-offline-delivery-v0512.md)/[검증](../evidence/runtime-product-offline-delivery-v0512-2026-10-11.json).
오프라인 wheel7/image512·whole ELF6/capsule2/각 dependency31·현재 payload685를 검증했다. whole은 로컬 준비만·node 신규 설치/source CAS0이다.
실제 TLS/native import·CPU smoke·original UID 정리·독립 제품4/release-only Secret CAS·same UID/desired-spec/Ready1/reopen을 수용했다.
첫 import 조기 정리 오류는 성공으로 세지 않음·실패 원문 보존·현재 native blob/config 검증 뒤 같은 SHA 비GPU 멱등 import 별도 시도 성공이다.
새 installed API/CLI의 미래 attempt/deadline 없는 계약·same Draft1/정책2/scope Ready5·placement generation1 게시/replay·권한/CAS/멱등 충돌 거절이다.
**placement-check는 실패**: 실제 catalog subject product-route SA의 정확한 GET10 모두403·ServingScopeUnavailable·scope/executor/worker 권한을 빌리지 않았다.
Draft/scope/정책/Credit 금액 유지·reserve/start/GPU/정산0·새 RBAC/host 설정/kubelet signal0·기존 pilot/보존35DB 접속·시작·migrate0이다.
관련11파일 **472 수집/실행/통과**·신규10·321.33초·fail/error/skip0·경고2·fresh /tmp PG 종료/제거다.
전체533파일 **14,598 수집만/전수 실행0**·source1451/변경2/기존1449/native70·SQL/lock63/원본11/frozen45/서명 이력/직전private25 SHA 보존이다.
**다음 P1-O3 개발·시험:** 동일 Ready scope의 정상 제한 catalog/API/user-worker 자격 결속·현재 subject/UID/권한·CAS/회전/철회/실패/경쟁/재시작·위 GET10/placement-check 실제 수용.
그 뒤 actual Pod UID/full Run/Create 최초 순서→완전한 입력의 coherent node/current source 결속→승인 workstation1 checked 전환/first whole/조건부 원복이다.
실제 GPU/양 arch CNI-NP·독립 raw/headACK/current/물리 반환·same-user 기존 비영 정산/멀티노드→같은 P2/P3/RC/최종 전체 회귀다.
이미 완료 공급/게시/승인 반복0·owner 자격/범용 권한/미래 wire fixture/Unknown 강제 해제/종료 조건 축소0·첫 배포판 미완료다.

## v0.511 이력 — 운영 승인과 실행 deadline의 의존 분리

[설계·계약](serving-placement-lifetime-v0511.md)/[검증](../evidence/serving-placement-lifetime-v0511-2026-10-11.json).
배치 승인에서 아직 없는 attempt/deadline 필수 입력을 분리했다. legacy 값은 불변 이력/호환일 뿐 실행 권위가 아니다.
기존 원자 admission의 실제 attempt/deadline만 사용·실행 만료는 min(원래 승인 만료, 실제 deadline)·사용자60초/tenant 보호 유지다.
실제 native/compiler WorkloadBinding은 attempt/deadline 필수·approval 타입 거절·새 authority/source/회계/SQL0이다.
관련8파일 **299 수집/실행/통과**·신규9·314.91초·fail/error/skip0·경고2·fresh /tmp PG 종료/제거·보존35DB0이다.
전체533파일 **14,588 수집만/전체 실행0**·source1451/변경4/신규1/기존1446/native70·SQL/lock63/원본11/frozen45/history/직전private78 SHA 보존이다.
실제 installed gpuctl/TLS·schema 조회에서 Draft1/정책2/scope Ready5/placement0·구 API의 attempt/deadline 필수 요구를 확인했다.
**개발 v511 계약은 아직 미설치**·제품4 UID/spec/Ready1·node boot/helper/endpoint/RuntimeClass UID 유지·직접 DB 접속/cluster·host/GPU mutation0이다.
**다음 P1-O3 개발·시험:** 새 approval/checked native를 coherent offline 제품·whole로 공급하고 같은 현재 Draft/scope placement/engine·실제 group/attempt/Pod UID를 연결한다.
full Run/Create 원문 선요구와 actual authenticated kubelet/중앙 프로그램/opaque 필드·native 효과 순서를 해결·실패/경쟁/재시작·승인 workstation1 전환/first whole/원복 수용이다.
양 arch CNI/NP·지원 GPU/독립 raw/headACK/current/물리 반환·same-user 기존 비영 정산/멀티노드→같은 P2/P3/RC/최종 전체 회귀를 유지한다.
승인 반복/미래 UID·wire fixture 대체/Unknown 강제 해제/선택 기능/목표 축소0·첫 배포판 미완료다.

## v0.510 이력 — 수동 선택자 생성 대신 원래 UID 공식 설치

[설계·명령](runtime-class-install-v0510.md)/[실제 검증](../evidence/runtime-class-install-v0510-2026-10-11.json).
공식 owner 설치기로 `gpu-platform-scoped` RuntimeClass1을 생성·원래 UID `9aba8580-3e6b-4b5c-aa3f-4c5c77996a4f`를 보존했다.
POST1/DELETE0·완료 reopen POST0/DELETE0·선택자 metadata만 수용하며 node handler/GPU/fence/정산 권위는 아니다.
관련7파일 **172 수집/실행/통과**·신규33·289.90초·fail/error/skip0·경고2·fresh /tmp PG 종료/제거·보존35DB0이다.
전체532파일 **14,579 수집만/전체 실행0**·source1450/기존1448/native70/SQL·lock63/원본11/frozen45/history/직전private143 SHA 보존이다.
제품4 UID/full-spec/Ready1·두 node boot/helper/원래 endpoint 유지·RBAC/host/kubelet signal/DB 접속/source CAS/GPU 요청0이다.
같은 Draft1/정책2/Ready scope·만료2026-10-11T15:08:20.940314Z/사용자60초 유지·scope 반복 생성/삭제0이다.
현재 whole은 실제 Pod UID/full Run/Create 입력과 원래 prepared execution을 요구한다. 최초 LWS 생성 순서와의 연결은 미완료다.
**다음 P1-O3 개발·시험:** 같은 Draft의 현재 placement/engine·실제 group/attempt/Pod UID/full CRI wire와 first startup 순서를 구현·실패/경쟁/재시작 시험으로 연결한다.
완전한 원래 source/native 입력→공식 whole/current 결속→승인 workstation1 checked 전환/first whole/조건부 원복이다.
양 arch CNI/NP·지원 GPU/독립 raw/headACK/current/물리 반환·same-user 기존 비영 정산/멀티노드→같은 P2/P3/RC/최종 전체 회귀를 유지한다.
동일 승인 반복/fixture 미래 UID·wire 대체/Unknown 강제 해제/선택 기능/목표 축소0·첫 배포판 미완료다.

## v0.509 이력 — 실제 사용자 scope 연결·정상 같은-scope 실패 복구

[설계](user-execution-scope-pilot-v0509.md)/[검증](../evidence/user-execution-scope-pilot-v0509-2026-10-11.json).
기존 정상 API/CLI/owner/named worker 경로를 같은 Draft/정책에 연결·새 실행 authority/profile/회계0이다.
운영 scope는 API 상한 안의 TTL23시간으로 고정·사용자 프로그램60초 상한 유지·짧은 준비 만료 반복/자동 연장0이다.
pause 부재 확인 전 Apply 접수 순서 오류/Failed 원문 보존→정상 같은-scope Reconcile/공식 owner Ready5 수용이다.
새 scope나 수동 SQL로 실패를 숨기지 않음·원래 worker full spec/Ready1·same-key replay/reopen·actual 최소 권한·현재 UID 검사 유지다.
관련99 실제 통과·fresh /tmp PG 종료/제거·이번 전체 수집/실행0·제품source1448/원본·동결/history/기존pilot 보존이다.
다음은 이번 Ready scope 반복 생성/삭제가 아니라 같은 Draft placement/RuntimeClass·실제 Pod UID/full wire와 최초 startup 의존 순서 연결이다.
완전한 입력/공식 whole/current source·승인 한 node checked 전환/원복·실제 GPU/독립 반환/기존 비영 정산→P1 멀티노드/P2/P3/RC를 유지한다.
승인 반복/미래UID·wire fixture 대체/Unknown 강제 해제/목표 축소/선택 기능0·첫 배포판 미완료다.

## v0.508 이력 — 예약 창 밖의 공식 입력 검사·수작업 조사 감소

[설계](serving-placement-check-v0508.md)/[검증](../evidence/serving-placement-check-v0508-2026-10-11.json).
기존 registry/resolver/권한·정책을 예약 없는 API/CLI placement-check에 연결했다.
30초 예약을 만든 뒤 오류를 수작업으로 조사하는 의존을 줄임·새 필수 gate/receipt/cache/권위/회계0·원래 prepare/worker/native 재검사 유지다.
실제 같은 Draft1/정책2/placement0·과거 scope2 Absent·중앙 READ ONLY/회계0/source 보존·NVIDIA metadata2 확인이다.
과거 Ready를 현재 scope/실행 권한으로 쓰지 않음·다음 actual startup 입력과 함께 fresh TTL scope를 생성·TTL 만료 준비 반복을 줄인다.
관련7파일130 수집/실행/통과·신규22·fresh /tmp PG 종료/제거·전체14,546 수집만·보존35DB0이다.
같은 source/원문/current/whole 공급·승인 한 node 전환/원복·실제 GPU/독립 반환/LWS 비영 정산→같은 P2/P3/RC를 유지한다.
검사 metadata만으로 목표 완료/안전 경계 완화/선택 기능/Unknown 강제 해제/동일 승인 반복0·첫 배포판 미완료다.

## v0.507 이력 — fixture 입력 대신 실제 사용자 이미지·정책·Draft 연결

[설계](user-serving-offline-inputs-v0507.md)/[검증](../evidence/user-serving-offline-inputs-v0507-2026-10-11.json).
기존 planner/전체 OCI verifier/정상 API·CLI·현재 권한/CAS/멱등/감사로 실제 양 arch 원문·같은 사용자 Draft를 연결했다.
새 실행 권한 profile/source/회계0·원래 argv/정책 상한 보존·partial/경쟁/재시작 거절·artifact≠native authority다.
관련7파일230 통과·전체14,524 수집만·fresh /tmp PG 종료/제거·보존35DB0·원본/동결/source/history 보존이다.
실제 정책 CAS1→2/Draft1/정확 replay·403/412/409/감사 each1·예약/GPU0·node 전환은 아직 아니다.
다음 동일 사용자 입력→정상 scope/placement/실제 Pod UID/full wire/native startup→공식 공급/동일 source CAS/승인된 한 node checked 전환을 함께 수용한다.
승인 반복/메타데이터-only 최종 대체/단독 helper 공급/목표 축소/선택 기능/Unknown 강제 해제0·같은 P1→P2→P3/RC·첫 배포판 미완료다.

## v0.506 이력 — 별도 검사 결과 전달 대신 같은 과정의 checked activation

[설계](runtime-kubelet-checked-activation-v0506.md)/[검증](../evidence/runtime-kubelet-checked-activation-v0506-2026-10-10.json).
기존 profile/route/private custody/current/held pidfd로 whole 입력 검사→원래 activate를 같은 과정에서 연결·새 lease/profile/journal/회계0이다.
원래 exit/live inspection 경쟁은 same held FD의 실제 event만 최대50ms 관측·timeout/권한 오류만으로 종료 권위 생성0이다.
pending host delta 승인 해소·실제 workstation1의6caps/NNP/seccomp/cgroup view 복원/kernel FD/SO_PEERPIDFD 준비 검사를 수용했다.
임시 Pod/정책 원래 UID 정리·제품/defaults/pin/capsule10/source119 보존·실제 새 CLI 공급/전환/GPU/정산0이다.
관련16파일501 실제 통과·신규26·전체14,489 수집만·source1445/보호/history 보존·PostgreSQL/보존35DB0이다.
다음은 approval 반복이 아니라 완전한 actual user/native startup 준비와 공식 조합 공급/current CAS/한 node checked 전환/first whole/실패 원복 수용이다.
단독 helper 공급·완료 identity/worker/RBAC/CAS 반복0·같은 P1→P2→P3/RC 목표 유지·선택 기능/Unknown 강제 해제0·첫 배포판 미완료다.

## v0.505 이력 — 실제 전환 전의 예방 가능한 입력 실패 분리

[설계](runtime-kubelet-preflight-v0505.md)/[검증](../evidence/runtime-kubelet-preflight-v0505-2026-10-09.json).
기존 first-start v4/bootstrap/current/actor·primary/parent/ELF 검사를 사전 check와 실제 시작이 공유한다.
새 profile/source/회계/lease 없이 잘못된 입력을 재기동 전 거절·검사 성공을 미래 native/GPU 권한으로 쓰지 않는다.
복제 FD constructor 실패/interrupt 정리를 기존 serve에도 적용·borrowed 연결/flags/foreign inode/uncertain frame 보존이다.
관련15파일475 실제 통과·신규34·전체14,463 수집만·actual GET-only2 UID·정책 유지·host/source/DB/GPU 변경0이다.
설치 v504와 개발 v505를 구분·다음 입력/현재 결속/사전 검사/한 node 전환/실패 원복/first whole을 하나의 실제 수용 묶음으로 한다.
새 RW/caps/한 node 재기동/공유 영향 변경분만 응답 대기·기존 동일 SYS/mount/RBAC 재질문·완료 작업/단독 helper 공급/CAS 반복0이다.
지원 GPU/독립 원문/반환/LWS 비영 정산·멀티노드→같은 P2/P3/RC 목표 유지·Unknown 강제 해제/선택 기능0·첫 배포판 미완료다.

## v0.504 이력 — 안정 조합 한 번 공급·기존 source4/CAS 재사용

[설계](runtime-stable-supply-binding-v0504.md)/[검증](../evidence/runtime-stable-supply-binding-v0504-2026-10-09.json).
transition/handoff/SELF의 실제 설치 차이를 기존 whole/wheel/v6 capsule/installer로 한 번 묶어 AMD/ARM 새 prefix에 공급했다.
같은 source4 공식 material v2/CAS3→4/FIRST/loader·replay/current/401/412·과거 등록12 보존/신규4·회계0이다.
제품/scripts/tests/native/SQL/lock/profile/회계 불변·기존 capsule/source91/Gap·새 file28 보존·UID 임시 Pod/정책 정리다.
관련21파일985 실제 통과·전체14,429 수집만·old pilot/제품4/node/endpoint 유지·actual GPU/정산 미수용이다.
같은 SYS/mount/RBAC 재질문/중간 helper 공급/완료 CAS 반복0·다음 새 host 변경분 대조→한 node actual/fresh FD/whole/실패 원복이다.
지원 GPU/독립 원문/물리 반환/LWS 비영 정산·멀티노드→같은 P2/P3/RC 목표 유지·Unknown 강제 해제/선택 기능0·첫 배포판 미완료다.

## v0.503 이력 — 기존 Known SELF 응답 재사용·원래 actor 선언 보존

[설계](runtime-actor-self-custody-v0503.md)/[검증](../evidence/runtime-actor-self-custody-v0503-2026-10-09.json).
SELF로 cgroup이 바뀌어 정상 기동이 거절되는 결함을 기존 plan.response/S1 Known creator/SAME pidfd로 한 번 연결했다.
cgroup 검사 생략·actor/wire 재작성·Unknown/새 PID 인수 없이 정확 incarnation/현재 권한을 유지·별도 profile/journal/회계0이다.
current와 host callback의 역순 mutex 대기를 피하고 기존 uncertain stack을 유지·최초 기동과 Owned 검사 경계 유지다.
local SELF/root/systemd 긍정은 TEST·actual GET만·GET-only2 원래 UID·정책 유지·실제 서비스/권한/source/GPU 변경0이다.
관련18파일657 실제 통과·신규 SELF44/stage parameter1·전체14,429 수집만·보존35DB 접속/시작/migrate0이다.
다음 안정된 조합만 whole/wheel/v6 공급/동일 source4 current CAS·중간 helper별 반복 공급/완료 GET-only 재설치0이다.
같은 승인 SYS/mount/RBAC 재질문0·새 host 영향 대조→한 node actual→GPU/LWS 정산·멀티노드→같은 P2/P3/RC 목표 유지·첫 배포판 미완료다.

## v0.502 이력 — transport Ready 순환 분리·새 profile 없이 기존 v4/FD 재사용

[설계](runtime-kubelet-handoff-v0502.md)/[검증](../evidence/runtime-kubelet-handoff-v0502-2026-10-09.json).
현재 original route/exited 기록/held fresh FD·private actor/connected primary guard로 기존 v4 first whole 경로를 연결했다.
일반 bootstrap Ready=True/현재 권한/native 심사 유지·concrete guarded transport만 False/Unknown 허용·namespace entry-only를 host에서 거절한다.
새 source/profile/journal/회계/SQL0·uncertain original stack/FD 보존·listener/PID 인수/primary reconnect0이다.
관련530/14파일 통과·신규49·전체14,384 수집만·실제 GET만·host/권한/source/DB/GPU 변경0이다.
추가 검토: 실제 SELF 배치로 cgroup이 바뀌면 현재 pre-placement actor custody가 거절될 수 있다·TEST lifecycle 성공을 실제 기동으로 표시0이다.
다음 필수 수정은 기존 S1 Known creator 응답/held SAME SELF와 custody의 한 번뿐인 연결·모호함/foreign/경쟁/재시작 시험이다.
이후 안정 조합만 official 공급/current source CAS·중간 helper별 반복 설치0·같은 SYS/mount/RBAC 승인 재질문0이다.
새 host 경로/caps/공유 영향 대조→한 node actual→GPU/LWS 정산·멀티노드→같은 P2/P3/RC 목표 유지·첫 배포판 미완료·선택 기능/Unknown 강제 해제0이다.

## v0.501 이력 — 새 실행 승인과 최소 운영 원복 분리·기존 file/FD 계약 재사용

[설계](runtime-kubelet-transition-v0501.md)/[검증](../evidence/runtime-kubelet-transition-v0501-2026-10-09.json).
기존 route operation/immutable 기록·concrete bootstrap/현재 권한·원래 held pidfd로 전환/원복을 연결·별도 journal/source/회계0이다.
새 실행은 intent 전후 권한 재검사·최소 rollback은 DB/creator/새 admission/Ready와 분리·defaults 변경 시 unsafe reload 거절이다.
SIGTERM1회/유실 자동 재전송0·원래 bytes 보존·fresh endpoint/Ready 현재 조회·metadata/exit를 native/GPU 권위로 올리지 않는다.
관련387 통과·신규35·전체14,335 수집만·RO 실제 version2/공식 source 대조·host writes0·제품/node/회계 유지다.
다음 fresh original kubelet/connected primary FD→기존 same-creator v4 최초 whole 연결·안정된 조합 official 공급/source binding 묶음이다.
중간 helper마다 공급/CAS 반복0·같은 승인 SYS/mount/RBAC 재질문0·새 host 범위/공유 영향은 실제 적용 전 대조한다.
GPU/LWS 정산·멀티노드/같은 P2/P3/RC 목표 유지·첫 배포판 미완료·선택 기능/Unknown 강제 해제0이다.

## v0.500 이력 — 기존 source material/중앙 CAS 재사용·새 설치 차이만 연결

[설계](runtime-route-source-binding-v0500.md)/[검증](../evidence/runtime-route-source-binding-v0500-2026-10-09.json).
same source4 ID/principal/scope/device·공식 v2/CAS2→3·새 epoch/key/token·replay/current/401/412·원래 등록8/원문/Gap 보존이다.
별도 observer/회계/SQL/제품 코드0·등록/감사/멱등 각12·회계0·UID 임시 Pod/정책 정리·제품/node 유지다.
관련404 실제 통과·전체14,300 수집만·new pytest0·fresh /tmp PG 종료·동일 승인 SYS/mount/RBAC 재질문0이다.
이번 새 manifest 결속이 native/GPU 권위를 자동 인수하지 않는다·빈 outbox/current≠실제 raw/반환/정산 수용이다.
다음 operator 전환/실패 운영 원복 통합·로컬 실패/경쟁/재시작→새 host 범위 대조/actual fresh FD/whole다.
완료 공급/source CAS/identity/named worker 반복0·GPU/LWS 정산·멀티노드/같은 P2/P3/RC 목표 유지·첫 배포판 미완료다.

## v0.499 이력 — 별도 설치 프로필 없이 existing full payload 공급 경로 재사용

[설계](runtime-route-node-supply-v0499.md)/[검증](../evidence/runtime-route-node-supply-v0499-2026-10-09.json).
새 route module의 전체 payload 차이를 기존 whole builder/wheel/v6 capsule/installer로 수용·프로필/회계/제품 변경0이다.
actual AMD/ARM 새 immutable prefix once-only·route import/help/full readback·knownUID 임시 Pod/정책 정리·source63/old 설치물 유지다.
관련857 실제 통과·전체14,300 수집만·신규0·새 /tmp PG 종료·기존 승인 SYS/mount/설치 재질문0이다.
새 공급을 기존 source 권위의 자동 인수로 간주하지 않는다·current epoch old manifest/99 leaf 부재·kubelet/GPU/정산 변경0이다.
다음 새 manifest와 동일 source ID4 official current CAS 결속→operator actual 전환/실패 원복/fresh FD/whole다.
이번 공급/설치 재반복0·GPU/LWS 정산/멀티노드/같은 P2/P3/RC 목표 유지·첫 배포판 미완료다.

## v0.498 이력 — 단일 파일 발행/철회 구현·actual 전환과 분리

[설계](runtime-kubelet-route-v0498.md)/[검증](../evidence/runtime-kubelet-route-v0498-2026-10-09.json).
원래 defaults/containerd/NVIDIA 수정 대신 고정99 완전 body 최초 노출/원래 inode·bytes 철회를 구현했다.
정리는 원래 pin/intent를 유지하면서 새 실행 조건/daemon/DB 가용성과 분리·유실/프로세스 종료 후 원래 기록만 재개다.
기존 nofollow/DirectoryPin/strict JSON 재사용·filesystem custody 기록을 source/실행/중앙 회계 권위로 만들지 않는다.
비협조 privileged writer 보상/양 bytes 보존을 원자 inode CAS로 과장0·부재 재생성/철회 후 되살림0이다.
관련210 실제 통과·전체14,300 수집만·신규41·actual host/DB/클러스터 변경0·installed capsule/image 변경0이다.
다음 공급/source binding·operator 전환/실패 원복→새 writable/capability/공유 영향 대조·한 node actual/fresh FD/whole다.
동일 승인 재질문0·완료 identity/worker lifetime/과거 설치/source CAS 반복0·GPU/LWS 정산/멀티노드/P2/P3/RC 목표 유지·첫 배포판 미완료다.

## v0.497 이력 — 노드 전체 재구성 대신 정확 kubelet drop-in 전환 대상 규명

[설계](runtime-live-route-preflight-v0497.md)/[검증](../evidence/runtime-live-route-preflight-v0497-2026-10-09.json).
actual main/import dump/live CRI와 kubelet config-dir를 대조해 다음 변화가 필요한 위치를 확인했다.
whole frontend가 scoped 요청을 처리하므로 원래 containerd/NVIDIA handler를 수정할 필요를 새 조건으로 만들지 않는다.
원래00 defaults 보존·단일99 drop-in 최초 내구 발행/조건부 원복·재기동 후 fresh original FD로 공식 v4 연결을 다음 구현으로 좁혔다.
actual host writable 대상은 기존 platform-parent 밖의 kubelet.conf.d이며 Pod30/42 공유 경로·추가3caps 범위는 적용 전 해소한다.
기존 승인 범위 반복 질문0·새 범위를 조용히 적용0·whole RKE2/containerd 재시작/자동 listener adoption0이다.
이번은 실제 RO 진단/문서 검증·pytest0·제품/회계/host/서비스/권한/GPU 변경0이다.
완료 identity/worker lifetime/설치/source CAS/옛 회수 반복0·GPU/독립 증거/LWS 정산·멀티노드/P2/P3/RC 목표 유지·첫 배포판 미완료다.

## v0.496 이력 — GPU launch와 독립적인 control-plane worker 실제 수용

[설계](scope-worker-lifetime-pilot-v0496.md)/[검증](../evidence/scope-worker-lifetime-pilot-v0496-2026-10-09.json).
native/GPU 준비가 필요한 작업과 독립적인 worker 정책 관측/정리 시험을 분리해 같은 project GPU0 단기 scope로 실제 수용했다.
정상 API/owner/named 내구 설치→원래 worker SA TLS→정상 Delete/자동 UID 정리→임시 권한 철회·새 제품 코드/회계/CREATE 우회0이다.
동일 승인 범위 반복 질문0·다른 대상/권한 확대는 현재 환경·영향과 기존 승인을 대조한다. 추가 NET/SETPCAP/host 적용0이다.
관련149/7파일 통과·전체14,259 수집만·고유 UID11/삭제72·새 이력253/옛114 exact·원래 제품4/oldpilot8/GET-only2 보존이다.
실제 control-plane 완료를 GPU/독립 증거/비영 정산·첫 배포판 완료로 확대하지 않는다. launch TTL 선소모0이다.
다음 fresh FD/native/whole/RuntimeClass·양 arch CNI/NP/정확 host 영향·backup/rollback·추가 capability 범위 대조→GPU/독립 증거/LWS 정산·멀티노드→같은 설치 P2/P3/RC다.
완료 identity/정책 CLI/이번 lifetime/설치/source CAS/옛 회수 반복0·Unknown 예약/Credit/slot 임의 해제/목표 축소/선택 기능/근거 없는 날짜0이다.

## v0.495 이력 — 수동 named RBAC 대신 기존 정책/내구 UID 경로 재사용

[설계](scope-worker-reconcile-access-v0495.md)/[검증](../evidence/scope-worker-reconcile-access-v0495-2026-10-09.json).
worker-access의 파일 생성만으로 실제 설치/복구가 완결되지 않던 공백을 공식 prepare/execute/verify/revoke로 연결했다.
기존 정책/내구 pin/UID·중앙 current scope 심사를 재사용·새 command/상태/회계/worker CREATE0이다.
생성과 정리 조건을 분리: 설치는 current 승인/TTL/Ready/11개 UID/worker 신원, 철회는 current Kube owner/원래 UID만·DB/만료/worker 부재가 정리를 막지 않는다.
관련149/7파일 실제 통과·신규32·전체14,259 수집만·actual GET-only 보존 확인·새 외부 변경0이다.
다음 launch-ready 같은 project scope/이번 공식 CLI actual worker lifetime·fresh FD/native/whole/CNI/host 영향·추가 승인 대조→GPU/독립 증거/LWS 정산·멀티노드→같은 설치 P2/P3/RC다.
GET-only2 승인으로 새 DELETE/NET/SETPCAP 확대0·기존 승인 재질문0·완료 CLI/설치/source CAS/회수 반복0·첫 배포판 미완료다.

## v0.494 이력 — 승인 범위 반복 질문 없이 기존 공식 신원 경로 실제 수용

[설계](scope-worker-identity-pilot-v0494.md)/[검증](../evidence/scope-worker-identity-pilot-v0494-2026-10-09.json).
구체적 GET-only2 생성/원래 UID 철회/재설치/보존 승인을 받아 기존 공식 CLI로 실제 TLS403→200→403→200/금지5를 수용했다.
완료 receipt 재개 POST/DELETE0·첫 원문/새 plan/새 UID·최종2보존·제품4/pilot8/node/helper 보존이다.
관련117/6파일 실제 통과·전체14,227 수집만·제품/native/SQL/lock/회계 변경0·실제 DB/host/GPU 변경0이다.
동일 승인 대상·권한·영향 범위는 반복 질문하지 않는다. 다른 대상/권한 확대는 현재 환경과 기존 승인 범위를 대조한다.
scope TTL 선소모/광범위 CREATE/bind/escalate/새 회계/목표 축소0·추가 NET/SETPCAP는 이번 적용0이다.
다음 launch-ready 같은 project scope/named worker lifetime·fresh FD/native/whole/CNI/host 영향 대조→GPU/독립 증거/LWS 정산·멀티노드→같은 설치 P2/P3/RC다.
완료 identity/설치/source CAS/옛 scope 회수 반복0·선택 기능/근거 없는 날짜0·첫 배포판 미완료다.

## v0.493 이력 — scope와 초기 신원 준비 분리·공식 UID 철회/복구 CLI

[설계](scope-worker-identity-v0493.md)/[검증](../evidence/scope-worker-identity-v0493-2026-10-09.json).
launch 준비 전 scope TTL을 먼저 소모하지 않고 original worker의 cluster GET 신원만 준비한다.
공식 CLI/기존 private reader·owner proxy 재사용·current UID/spec/subject·내구 plan/pin/receipt·원래 UID 철회/유실 복구·새 권위/회계0이다.
관련117/6파일 통과·전체14,227 수집만·실제 worker TLS403/거절5·owner prepare/dry-run exact policy 수용이다.
실제 영속 RBAC 생성은 자동 검토가 구체적 승인 미확인으로 차단·Role/Binding404·생성0·우회0·해당 GET-only2 범위 질문 후 응답 대기다.
다음 정확한 승인 응답/실제 identity 수용→launch-ready same project scope/named reconcile·native/GPU/LWS 정산·멀티노드→P2/P3/RC다.
기존 pilot 보존·이미 완료한 CLI/설치/source CAS/회수 반복0·목표 축소/선택 기능/근거 없는 날짜0·첫 배포판 미완료다.

## v0.492 이력 — 최초 구성과 worker lifetime 권한 분리·기존 CLI 재사용

[설계](scope-worker-named-access-v0492.md)/[검증](../evidence/scope-worker-named-access-v0492-2026-10-09.json).
독립 신규 설치 수용/기존 pilot 보존 기준 유지·공식 scope owner CLI에 현재성 재검사 후 이름 한정 GET/DELETE 권한 생성 경로를 추가했다.
최초 구성은 기존 owner·이후 worker 관측/UID 정리·광범위 CREATE/bind/escalate나 새 회계기를 만들지 않는다.
관련93/5파일 통과·전체14,203 수집만·실제 GET-only 보존 확인·이번 RBAC/host/DB/Pod 변경0이다.
파일/TEST 정책은 실제 권한 설치나 lease/GPU 수용 아님·다음 실제 worker TLS 수용→native/GPU/LWS 정산·멀티노드→P2/P3/RC다.
이번 CLI/기존 공급·설치·회수·source CAS 완료 반복0·기존 승인 재질문/선택 기능/목표 축소·근거 없는 날짜0·첫 배포판 미완료다.

## v0.491 이력 — 기존 중앙·sealed material 경로로 실제 source manifest 연결

[설계](runtime-source-rotation-v0491.md)/[검증](../evidence/runtime-source-rotation-v0491-2026-10-09.json).
same source4 ID·기존 공식 material v2/initializer·실제 관리자/current CAS1→2로 현재 v490 manifest에 연결했다.
옛 source/key/outbox/raw/Gap·등록4는 보존하고 새 epoch/key/token·빈 outbox4·불변 등록4만 추가했다.
정확 replay/old token401/stale CAS412·READ ONLY 전후 감사/멱등8·회계0·UID 정리/원래 pilot 보존이다.
관련404/6파일 통과·전체14,177 수집만·제품/native/SQL/lock 불변·actual allocation/fence/GPU/정산 수용은 아니다.
다음 same-project 정상 scope/fresh held FD·actual startup/whole/CNI·native custody/독립 증거/GPU/LWS 정산·멀티노드→P2/P3/RC다.
이미 완료한 공급/설치/회수/source CAS 반복·기존 승인 재질문·선택 기능·목표 축소·근거 없는 날짜0·첫 배포판 미완료다.

## v0.490 이력 — 새 builder 없이 기존 공식 경로로 v2를 양 node에 설치

[설계](runtime-rotation-node-supply-v0490.md)/[검증](../evidence/runtime-rotation-node-supply-v0490-2026-10-09.json).
v489 구현 변경을 공식 whole pair/wheel/capsule/installer로 실제 두 node 새 prefix에 공급했다.
기존 pilot/source/raw/history·primary 유지·fresh v4/v2/CLI27/payload683·UID 정리 후 readback 동일이다.
관련816/17파일 통과·전체14,177 수집만·actual source rotation/daemon/GPU/비영 정산 수용0이다.
다음 같은 source의 기존 공식 v2 prepare/register·중앙 CAS/current를 현재 manifest에 연결한다.
수동 SQL/old binding 자동 인수/새 source·project로 우회0·기존 완료 설치 반복0이다.
같은 project 실행 범위/actual whole/CNI/GPU/LWS 정산·멀티노드→P2/P3/RC·최종 전체 회귀가 남았다.
기존 승인 재질문/선택 기능/목표 축소/근거 없는 완료율·날짜 없음·첫 배포판 미완료다.

## v0.489 이력 — 수동 source 교체 대신 기존 material engine의 명시 v2

[설계](runtime-material-rotation-v0489.md)/[검증](../evidence/runtime-material-rotation-v0489-2026-10-09.json).
중앙 CAS rotation은 있으나 FIRST-only 준비기 때문에 current manifest binding을 못 바꾸던 공백을 명시 v2로 연결했다.
v1을 소급 확장/새 source로 우회하지 않고 같은 source/new epoch/key/token·기존 sealed custody/중앙 현재 권한/CAS/replay/current를 재사용한다.
public 이전 선언은 metadata만·철회로 늘어난 current revision은 중앙 CAS 심사·기존 파일/원문/Gap/Unknown·회계 보존이다.
관련404/신규56 통과·전체14,177 수집만·fresh /tmp PG·actual local 파일/process loss·TEST 외부 권위 구분이다.
현재 node/primary/제품 spec/Ready1·v487 설치 유지·actual source 교체0·기존 native/SQL/lock/history/직전 private91 보존이다.
다음 이번 새 source의 공식 공급/target 설치/manifest→v2 actual CAS/current binding·same project scope→actual whole/CNI/GPU/LWS 정산·멀티노드→P2/P3/RC다.
v488 scope 회수/옛 source 설치 완료 반복0·기존 승인 재질문/선택 기능/목표 축소/근거 없는 날짜 없음·첫 배포판 미완료다.

## v0.488 이력 — 기존 공식 owner 경로로 실제 만료 Unknown scope 회수

[설계](scope-expired-owner-recovery-v0488.md)/[검증](../evidence/scope-expired-owner-recovery-v0488-2026-10-09.json).
새 상태 권위/회계/광범위 worker grant 없이 정상 현재 API Delete→기존 exact owner prepare/execute/verify를 실행했다.
동일 scope Unknown13→Absent58·11 path 부재·과거36/전체114 이력 보존·worker 원래 spec 복원·제품4 Ready1이다.
worker native403은 유지하므로 owner 정상 회수를 자동 worker 권한 수용으로 표시하지 않는다.
기존 pilot8 SHA/제품/native/SQL/lock/역사/직전 private156 보존·관련67/신규2 통과·전체14,121 수집만이다.
scope 재생성/TTL 연장/새 project 우회/수동 SQL DML/GPU·예약·Credit 해제0·이미 완료한 정리 반복0이다.
다음 Absent 수용 후 같은 project의 정상 현재 scope 준비→공식 current source CAS→fresh FD/actual whole/CNI/GPU/LWS 정산·멀티노드→P2/P3/RC다.
기존 SYS/mount 재질문0·추가 SETPCAP/NET 미답변/적용0·목표 축소/선택 기능/근거 없는 날짜 없음·첫 배포판 미완료다.

## v0.487 이력 — 현재 공식 공급/설치 완료, 실제 입력 실패부터 정상 복구

[설계](runtime-v4-node-supply-v0487.md)/[검증](../evidence/runtime-v4-node-supply-v0487-2026-10-09.json).
별도 builder/installer/provider/회계 없이 기존 공식 경로로 현재 ELF6/wheel7·양 capsule·실제 v4 양 node 설치를 수용했다.
기존 pilot/source/manifest/mount 보존·임시 Pod/정책 UID 정리·daemon/primary/Unknown 변경0이다.
관련412 통과/신규0·전체14,119 수집만·actual GPU/비영 정산/첫 배포판 미완료다.
실제 입력은 source old binding4 불일치·SETPCAP/NET 부재·scope Unknown13/만료·worker identity GET403이다.
공급/설치를 반복하거나 scope 재생성/새 tenant/임의 SQL/광범위 RBAC로 우회하지 않는다.
다음 기존 bounded 정상 scope identity/lifecycle 복구와 공식 current CAS source epoch binding→fresh FD/실제 whole/CNI→same GPU/LWS 정산/멀티노드→P2/P3/RC다.
기존 SYS/mount 승인 재질문0·추가 SETPCAP/NET 질문 적용0·node-global 변경으로 확대0·선택 기능/목표 축소/근거 없는 날짜 없음이다.

## v0.486 이력 — 수동 whole listener FD 준비를 기존 공식 시작 경로에 연결

[설계](runtime-kubelet-whole-resources-v0486.md)/[검증](../evidence/runtime-kubelet-whole-resources-v0486-2026-10-09.json).
첫 listener v2가 scoped v1만 내보내던 공백을 명시 whole startup v4→기존 v3로 연결했다.
별도 launcher/provider/source/회계 없이 기존 custody/kernel handle/primary pin/bind/owner/supervisor/Owned 재사용이다.
이미 connected primary/peer pidfd를 빌리며 기존 inode 인수/삭제·reconnect·flag 변경·원래 FD close0이다.
관련386/신규42 통과·전체14,119 수집만·실제 local Unix/pidfd/Go·TEST source/native/중앙 구분이다.
기존 pilot/독립 설치457·두 node v485·actual primary 유지·이번 v4 미배포·동일 승인 재질문0이다.
다음 현재 source supply/manifest/binding→fresh FD·actual whole route/CNI/NP·fresh 영향/rollback/authority→
same GPU/LWS 비영 기존 정산·멀티노드→same P2/P3/RC·최종 전체 회귀다. 목표 축소/선택 기능/날짜 확정 없음·첫 배포판 미완료다.

## v0.485 이력 — 같은 공식 installer·두 node 실제 설치/UID 정리 수용

[설계](runtime-whole-node-install-v0485.md)/[검증](../evidence/runtime-whole-node-install-v0485-2026-10-09.json).
새 installer/provider/회계 없이 두 node의 새 immutable prefix에 기존 공식 offline installer를 한 번씩 실행했다.
기존 AMD5/ARM1 capsule/source35/mount/partial 보존·양 installed CLI27/payload683·정리 전후 전체 SHA/readback 동일이다.
Pod2/정책2 actual UID 정리·실제 부재 확인 뒤 empty mountpoint만 보존·지속 prefix와 Unknown/source binding은 건드리지 않았다.
RO 연결 준비에서 endpoint CLI 명시와 namespace List/UID를 혼동한 private 진단만 보정·원문 보존·설치/삭제 반복0이다.
실제 original kubelet/primary connected peer pidfd 지원·RPC0/current metadata·닫힌 FD는 다음 실행 권위가 아니다.
관련370 통과/전체14,077 수집만·제품 source1430 불변·동일 승인 반복 질문/primary 변경0이다.
다음 official same-owner startup/full packet·fresh held FD/현재 binding·actual route/CNI/NP·fresh node-global 영향/backup/rollback/authority→
same GPU/LWS 비영 기존 중앙 정산·지원 멀티노드→same P2/P3/RC·최종 전체 회귀다. 첫 배포판/목표 유지·선택 기능/날짜 확정 없음이다.

## v0.484 이력 — 기존 설치기 target 검사·두 CPU 고정 재료 재사용

[설계](runtime-dependency-target-v0484.md)/[검증](../evidence/runtime-dependency-target-v0484-2026-10-09.json).
기존 v6/v3·wheel manifest·ELF 검사로 target CPU/CP312/ABI/glibc/uv·entry 바인딩을 연결했다.
새 provider/registry/source/회계·legacy 소급 변경0·현재 권한/Unknown/원래 immutable 설치 유지다.
실제 두 arch offline capsule/stage·잠금 arm wheel·동일 image digest·기존 SHA 고정 uv 재사용이다.
초기 arm capsule의 amd64 uv를 배포 전에 발견·거절/원문 보존·새 output으로 재검증했다.
관련10파일 **370 수집/실행/통과**·신규53·전체14,077 수집만·amd64 fresh wheel CLI27이다.
실제 RO host Python3.12.3/glibc2.39·새 prefix 부재·AMD 기존 capsule/source35 SHA 보존·새 설치/primary 변경0이다.
다음 fresh arm old runtime/source/path 대조·두 target 공식 설치/readback→actual route/GPU/LWS 비영 기존 중앙 정산·멀티노드→same P2/P3/RC·전체 회귀다.
동일 승인 재질문/선택 기능/목표 축소/근거 없는 날짜·완료율 없음·첫 배포판 미완료다.

## v0.483 이력 — 기존 전체 source walk 재사용·현재 공급과 역사 계약 분리

[설계](runtime-whole-artifacts-v0483.md)/[검증](../evidence/runtime-whole-artifacts-v0483-2026-10-09.json).
별도 discovery/provider/registry/회계 없이 기존 wheel/source walk를 공유해 전체 package helper/data를 같은 pair에 묶었다.
신규 capsule v6/pair v3·명시 whole flag·legacy8-module 목록 유지·source/hash 전후 재검토다.
기존 오류 메시지 계약 보정·exclusive lock/실패 partial 보존·현재성/정산·Unknown 경계 유지다.
관련9파일 **317 수집/실행/통과**(신규38·최종 고정 source·28.02초·fail/error/skip0·기존 경고2)다.
실제 offline amd64/arm64 ELF6·현재 wheel7·amd64 v6 capsule46파일·payload683/native38·dependency31·불변 로컬 stage·새 wheel-only CLI27을 검증했다.
전체517파일 **14,024 수집만/전수 실행0**·이번 Go race/installed node pytest/DB 시험0·새 /tmp PG parent empty다.
초기 집중37·관련315/1·최초 actual build/capsule/CLI는 최종 source 통과로 가산하지 않는다.
316pass 뒤 독립 직접 실행 결함도 보정·회귀1 추가·새 review output/source317 통과만 최종 수용이다.
이번 actual node/primary 변경0·기존 pilot/독립 설치 보존·arm64 compile만·actual GPU/정산 수용 잔여다.
다음 arm64 capsule·fresh target/승인 대조·설치/readback→actual route/두 arch/CNI/NP·fresh 영향/backup/rollback→GPU/LWS 비영 기존 중앙 정산·멀티노드→same P2/P3/RC·전체 회귀다.
동일 승인 재질문/역사 계약 조용한 확장/목표 축소/선택 기능/완료율·날짜 확정 없음·첫 배포판 미완료다.

## v0.482 이력 — 같은 owner/current/Owned 재사용·장기 조회와 effect 조건 분리

[설계](runtime-kubelet-events-v0482.md)/[검증](../evidence/runtime-kubelet-events-v0482-2026-10-09.json).
GetContainerEvents 두 feed를 기존 original owner/primary FD/scoped socket으로 연결·새 source/provider/journal/회계0이다.
native 수신/대기를 shared owner lock에서 분리하고 capacity1 queue·짧은 IPC로 동시 Stop/worker 재시작을 허용한다.
조회 종료/취소와 native 정리·GPU 반환·Unknown/Credit/slot 해제는 구분한다. 같은 원래 read-close만 멱등 ACK다.
constructor의 원래 불확실성은 sanitized refusal로 보내며 transport 유실과 혼동해 정상 unary까지 막지 않는다.
GPCRID05·primary control/입력/원래 bytes·poll/close phase 검사·legacy8/15/35/strict 생성/동결 descriptor·원래 primary/custody 유지다.
관련27파일 **897 수집/실행/통과**(신규44=정책28/연결15/Owned1·단일 최종 source·696.32초·fail/error/skip0·기존 deprecation 경고2)다.
포함 Go race35(helper1)/101·신규3/15·2패키지·Python 수에 미가산·amd64/arm64 offline compile만이다.
전체516파일 **13,986 수집만/전수 실행0**·installed node pytest/DB 시험0·새 /tmp PG parent empty다.
26/8·단일 재현3·35/2·36/1·37/42/43·phase 보강 전 관련 실행은 최종 미가산이다.
실제 primary/노드 변경0·기존 pilot/Unknown/독립 설치 보존·whole-route/GPU/정산 수용과 구분한다.
다음 current inventory/pair/capsule/tamper→actual route/두 arch/CNI/NP·fresh 영향/backup/rollback→GPU·같은 사용자 LWS 비영 중앙 정산·멀티노드→same P2/P3/RC·전체 회귀다.
반복 승인 질문/역사 계약 조용한 확장/선택 기능/목표 축소/완료율·날짜 확정 없음·첫 배포판 미완료다.

## v0.481 이력 — 기존 query/Owned 재사용·상태/샘플 의미와 이미지 선검사 보정

[설계](runtime-kubelet-unary-v0481.md)/[검증](../evidence/runtime-kubelet-unary-v0481-2026-10-09.json).
별도 executor/provider/cache/registry/회계 없이 기존 original owner/query/Owned·primary FD와 공통 unary9를 연결했다.
건강은 양쪽 AND·stats 샘플 시각 차이는 신원 충돌과 구분·live metric0은 정상 의미·cached 모순은 거절한다.
이미지 alias는 기존 검증 config ID→원래 ref로 IO 전에 좁히며 foreign 이름/spec은 snapshot 전에 caller 오류로 거절한다.
metrics는 같은 현재 소켓의 descriptor를 기존 단일 timeout 안에서 확인·새 장기 캐시/불필요한 schema 교체0이다.
GPCRID04로 old03 primary-only health와 혼합 거절·8/15 인덱스/strict 생성 wire·원래 primary/custody/retry 유지다.
관련25파일 **853 수집/실행/통과**(신규94=정책65/연결29·단일 최종 source·638.79초·fail/error/skip0)다.
포함 Go race32(helper1)/86·신규1/9·2패키지·Python 수에 미가산·amd64/arm64 offline compile만이다.
전체514파일 **13,942 수집만/전수 실행0**·installed node pytest/DB 시험0·새 /tmp PG parent empty다.
초기294/15·보정320·첫 관련851/2는 보정 전 결과라 최종 미가산이다. 실제 노드/primary 변경0·기존 pilot/Unknown/독립 설치 보존이다.
다음 장기 events·동시 Stop/취소/철회/재시작·장기 lock0→current inventory/pair/capsule/tamper→actual route/GPU/같은 사용자 LWS 비영 중앙 정산·멀티노드→same P2/P3/RC·전체 회귀다.
동일 승인 재질문/역사 계약 조용한 확장/목표 축소/선택 기능/완료율·날짜 확정 없음·첫 배포판 미완료다.

## v0.480 이력 — 원래 query/Owned 공유·공통 목록·잠금/혼합 프로토콜 보정

[설계](runtime-kubelet-views-v0480.md)/[검증](../evidence/runtime-kubelet-views-v0480-2026-10-09.json).
공통 sandbox/container/image 목록을 기존 original owner/dispatch/query/Owned와 primary relay로 연결했다.
별도 registry/provider/회계0·full original scope/권한 유지·ID/이미지 충돌과 late current는 거절·partial/fallback0이다.
non-reentrant execution lock을 중첩하던 교착은 snapshot만 짧게 잡도록 보정했다. 기존 Owned 심사는 같은 본문을 공유한다.
단일 단계 GPCRID02와 두 단계 GPCRID03을 명시 분리·old/new phase를 다른 method request로 읽지 않는다.
관련759/신규56·단일 최종 source 통과·Go race31(helper1)/77 미가산·전체13,848 수집만이다.
이번 실제 primary/노드 변경0·whole-route/actual GPU/정산 수용 아님·기존 pilot/독립 설치/Unknown 보존이다.
다음 common Status health·stats/metrics/events·실패/취소/철회/경쟁·장기 lock0→current inventory/pair/capsule/tamper→
actual route/GPU/같은 사용자 LWS 비영 기존 중앙 정산·멀티노드→same P2/P3/RC·전체 회귀다.
동일 승인 재질문/역사 profile 조용한 확장/목표 축소/선택 기능/완료율·날짜 확정 없음·첫 배포판 미완료다.

## v0.479 이력 — 별도 executor 없이 같은 owner와 원래 primary 전송 연결

[설계](runtime-kubelet-routed-v0479.md)/[검증](../evidence/runtime-kubelet-routed-v0479-2026-10-09.json).
Go whole mode/CLI v3·같은 Python owner로 원래 분류/dispatch/primary FD를 재사용·새 source/authority/journal/회계0이다.
일반16MiB를 작은 단일 packet으로 보내던 경계를 bounded framing으로 연결·scoped32KiB 승인과 native gate는 그대로다.
원문·same nonce/offset·부모/peer IO current·유실 latch/재발행0·borrowed FD 보존이다.
관련703/신규46·단일 최종 source 통과·Go race29(helper1)/73 미가산·전체13,792 수집만이다.
현재 merge 거절·common view/production whole-route 미수용·실제 primary 전환0·기존 모드/설치 보존이다.
다음 공통 Status/list/image/stats/events·충돌/실패/철회/재시작→current release inventory/pair/capsule/tamper→actual route/GPU/정산·멀티노드→P2/P3/RC·전체 회귀다.
역사8-module contract 조용한 확장/목표 축소/선택 기능/완료율·날짜 확정 없음·첫 배포판 미완료다.

## v0.478 이력 — 별도 registry 없이 원래 member 분류·기존 정리 경로 연결

[설계](runtime-kubelet-domains-v0478.md)/[검증](../evidence/runtime-kubelet-domains-v0478-2026-10-09.json).
기존 original signed member resolver/확인된 이미지 객체·authenticated ingress/dispatch/Owned current 권한을 재사용했다.
응답 유실/Unknown을 primary 미발행으로 해석하지 않고 short-ID·algorithm 없는 config digest의 우회와 AND 필터 오류를 보정했다.
관련657/신규158·단일 최종 source 통과·포함 Go race25(helper1)/61 미가산·전체13,746 수집만이다.
새 source/권위/registry/journal/회계·Go 운영 IPC/상속 profile 변경0·기존 pilot/Unknown/독립 설치 유지다.
다음 기존 Go→원래 Python owner 분류 IPC/primary FD·공통 Status/list/image/stats/events·충돌/실패/재시작→actual release/route/GPU/정산이다.
same-install 멀티노드→P2/P3/RC·전체 회귀가 남았다. 로컬 분류가 실제 whole-route 수용이 아니다.
독립 신규 설치 기준 승인은 적용됐다. 목표 축소/선택 기능/부분 primary 전환/날짜 확정 없음·첫 배포판 미완료다.

## v0.477 이력 — 기존 primary 유지에 필요한 whole 전송·재전송 의미 보정

[설계](runtime-primary-relay-v0477.md)/[검증](../evidence/runtime-primary-relay-v0477-2026-10-09.json).
부분15개를 primary로 바꾸지 않고 원래 FD/custody·whole CRI35/events/raw를 전달하는 코드를 구현했다.
일반16MiB/scoped32KiB 분리·DisableRetry만으로 자동 replay가 꺼졌다고 추정하지 않는다.
local HTTP2 빈 요청 대조군2회/제품1회·관련175/Go race25(helper1)/61·전체13,588 수집만이다.
새 source/권위/journal/회계 없이 original peer/borrowed FD flags/중앙 회계 보존이다.
main/공식 startup/domain 미연결·actual whole-route/복구/GPU 수용 아님이다.
다음 domain/Unknown/Owned·기존15+whole35 연결 실패·재시작→actual release/route/GPU/정산·멀티노드→P2/P3/RC다.
기존 pilot/목표 유지·node-global 영향/rollback 미준비·부분 primary 전환/선택 기능/날짜 확정 없음이다.

## v0.476 이력 — 이미지 참조/해석 ID 구분·불필요한 schema 교체 배제

[설계](runtime-member-image-v0476.md)/[검증](../evidence/runtime-member-image-v0476-2026-10-09.json).
실제 v1.35.5 소스는 HTTPS로 수집 가능·동결 CRI schema와 byte/SHA 동일했다. cache miss/버전 차이를 불필요한 교체 조건으로 쓰지 않는다.
원래 중앙 참조·기존 full archive verifier와 같은 application image 객체로 config ID를 바인딩·self-reported 필드 신뢰로 완화하지 않는다.
준비/원래 RPC current·full bytes/native/rootfs/Unknown·기존 중앙 회계 유지·새 source/verifier/회계/primary 변경0이다.
관련490/신규20·단일 최종 source 통과·전체13,585 수집만·actual GPU/정산 수용과 구분한다.
다음 원래 primary 보존 전체 연결 계약/실패·재시작·current release/full request·실제 route/두 architecture/CNI/NP→
same-install GPU/비영 기존 중앙 정산·멀티노드→P2/P3/RC·전체 회귀다. 첫 배포판/기존 pilot/목표 유지·선택 기능/날짜 확정 없음이다.

## v0.475 이력 — 중앙 승인 재사용·quantity 표기를 자원 변경으로 혼동하던 결함 보정

[설계](runtime-member-requests-v0475.md)/[검증](../evidence/runtime-member-requests-v0475-2026-10-09.json).
새 API/회계/첫 요청 factory 대신 기존 pre-CID 중앙 template/graph/Secret reader/원래 RPC frame을 연결했다.
실제 server-dry-run의 cpu1000m→1을 quantity 필드만 exact value로 보정·labels/env/argv/전체 승인/native/current는 유지한다.
last verified Pod snapshot과 중앙 resource key set을 보정·해석 뒤 같은 request metadata/spec·철회/Unknown 재검토다.
관련550pass/신규81·단일 최종 source·전체13,565 수집만·actual 새 설치6 Ready·실제 GPU/정산 수용은 잔여다.
node-global 변경은 당시 Pod30/42와 기존 pilot/Longhorn에 잠재 영향·namespace 분리를 host 격리로 추정하지 않는다.
actual kubelet1.35.5와 참조1.34.1/동결 descriptor를 구분·backup/rollback 미준비·primary 변경/새 소스 재배포0이다.
다음 current release/production full packet·실제 kubelet/FD/effective scoped route/두 architecture/CNI/NP→
same-install GPU/비영 기존 중앙 정산·멀티노드→P2/P3/RC·전체 회귀다. 기존 pilot/목표 유지·조건 우회/선택 기능/날짜 확정 없음이다.

## v0.474 이력 — 직렬화 순서를 실행 권한 조건으로 혼동하던 결함 보정

[설계](runtime-cri-request-order-v0474.md)/[검증](../evidence/runtime-cri-request-order-v0474-2026-10-09.json).
고정 Go 기본 codec은 map 순서를 보장하지 않는다. field/map 순서만 보정해 의미가 같은 원래 요청을 기존 실행기에 연결했다.
전체 승인 field/값·strict signed/template decode·fresh 권한/Unknown 경계는 유지·최초 raw/기존 replay tuple을 덮어쓰지 않는다.
CID metadata/descriptor 타입을 정리 권한으로 혼동한 기존 시험1개도 baseline 재현 후 현재 Owned 계약에 맞게 바로잡았다.
관련581 고유 수용(main580pass/1fail→정확한1pass·단일581-green 아님)/신규63·전체13,484 수집만이다.
기존 pilot 보존·독립 설치457·node471/image455 유지·클러스터 접촉0·actual GPU/정산 수용은 잔여다.
다음 actual member/중앙 program·자원→전체 CRI 입력·current release/실제 kubelet/FD·effective scoped route/두 architecture/CNI/NP→
same-install GPU/비영 기존 중앙 정산·멀티노드→P2/P3/RC·전체 회귀다. 조건 우회/새 권위/회계/선택 기능/날짜 확정 없음이다.

## v0.473 이력 — FD 수작업 조립 제거·실제 kubelet 크기 호환 보정

[설계](runtime-kubelet-resources-v0473.md)/[검증](../evidence/runtime-kubelet-resources-v0473-2026-10-09.json).
기존 CLI에서 명시 원래 process/private parent를 받아 first pidfd/listener를 기존 실행기로 연결했다.
discovery/기존 inode 인수·자동 retry/새 source/current provider/회계 없이 custody와 기존 불확실 참조를 유지한다.
actual RO에서 kubelet84,279,520 bytes와 scoped handler 부재를 확인·kernel metadata128MiB만 보정·source64MiB 보존이다.
관련368pass/신규47·전체13,421 수집만·node471/image455 유지·새 소스 actual GPU/정산 수용은 아니다.
다음 current release와 actual member/실제 원래 kubelet·effective scoped route/두 architecture/CNI/NP→GPU/비영 정산·멀티노드→same P2/P3/RC다.
기존 pilot 보존·독립 설치457·조건 우회/primary 전환/선택 기능/목표 축소·날짜 확정 없음이다.

## v0.472 이력 — 같은 새 frontend 설치물을 실제 node에 수용

[설계](runtime-kubelet-node-install-v0472.md)/[검증](../evidence/runtime-kubelet-node-install-v0472-2026-10-09.json).
새 도구나 source/회계 대신 기존 v471 공식 capsule/설치기를 한 번 실행해 actual 새 prefix를 수용했다.
이전 pilot/node455·source437/458 35파일·원래 mount/Unknown 보존·source binding 재인수/primary 전환0이다.
actual host Python3.12.3·674payload/세 ELF/현재8모듈 SHA/도움말27·관련215pass·전체13,374 수집만이다.
knownUID 임시 Pod/정책 정리·내용0의 정확한 host stage mountpoint는 보존·CNI/GPU/중앙 정산 수용은 아니다.
다음 actual member/FD·current source binding/effective kubelet handler·두 architecture/CNI/NP→실제 GPU/비영 정산·멀티노드→same P2/P3/RC다.
기존 pilot 보존·독립 설치457·image455 유지·선택 기능/조건 우회/목표 축소·날짜 확정 없음이다.

## v0.471 이력 — 빠진 frontend ELF를 기존 offline 설치 경로에 포함

[설계](runtime-kubelet-artifacts-v0471.md)/[검증](../evidence/runtime-kubelet-artifacts-v0471-2026-10-09.json).
개발 fixture ELF를 실제 설치물로 혼동하지 않고 기존 세 도구의 pair v2/capsule v5로 연결했다.
같은 creator overlay·native/Python/wheel pin·architecture ELF·불변 output·기존 content prefix만 사용한다.
실제 offline6 ELF/674 payload/7 wheel/31 dependency/새 capsule staging·fresh CLI 도움말27·관련215pass·전체13,374 수집만이다.
actual primary 기존 containerd/scoped class Absent·scoped native/GPU 수용은 잔여·actual image/node455 유지다.
다음 actual Pod/member/FD provision/effective kubelet route/CNI/NP·두 architecture node→actual GPU/비영 정산·멀티노드→same P2/P3/RC다.
기존 pilot 보존·독립 설치457 유지·전역 partial primary 설치/조건 우회/선택 기능/목표 축소 없음이다.

## v0.470 이력 — fixture 조립을 기존 공식 상속 실행 경로로 연결

[설계](runtime-kubelet-launcher-v0470.md)/[검증](../evidence/runtime-kubelet-launcher-v0470-2026-10-09.json).
기존 startup/runtime/execution/ingress·private custody·상속 FD와 sealed ELF만 조합한다.
prepare와 실제 kubelet 요청을 분리하여 GPU 작업을 선행하지 않는다. 한 번의 원래 child·caps0/NNP1·IO drain이다.
새 source/journal/key/SQL/회계·자동 retry/Unknown 해제 없음·불확실한 종료의 원래 참조를 deny-only로 유지한다.
관련483 pass(신규37 포함·단일 최종 실행)·전체13,342 수집만·actual 설치/whole-CRI/GPU 수용 아님이다.
다음 actual Pod/member/상속 FD provision/effective scoped runtime/두 architecture/CNI→actual GPU/비영 정산·멀티노드→same P2/P3/RC다.
기존 pilot 보존·독립 설치457 유지·전역 partial primary 설치/조건 우회/선택 기능/목표 축소 없음이다.

## v0.469 이력 — 원래 CRI 거절 의미를 구분·native 오류를 권위로 승격하지 않음

[설계](runtime-kubelet-outcome-v0469.md)/[검증](../evidence/runtime-kubelet-outcome-v0469-2026-10-09.json).
기존 원래 실행 단계/요청 계약/중앙 Owned 검토를 재사용하여 잘못된 요청과 failed/retiring/순서 오류·검증된 negative 권한을 구분한다.
source/current/native/전송 불확실성은 그대로 unavailable·첫 실패 뒤 재발행/새 복구 권위·store/journal/회계 추가 없음이다.
status0/1 보존·2..4 strict empty error frame·실제 현재 peer/nonce·잘못된 frame loss latch와 native lock 순서 유지다.
관련335 pass(신규25 포함·단일 최종 실행)·Go race15최상위/20subcase 별도·전체13,305 수집만·actual 설치/whole-CRI/GPU 수용 아님이다.
다음 actual Pod/member·상속 launcher/caps/NNP/effective scoped runtime/두 architecture/CNI→actual GPU/비영 정산·멀티노드→same P2/P3/RC다.
기존 pilot 보존·독립 설치457 유지·전역 partial primary 설치/조건 우회/선택 기능/목표 축소 없음이다.

## v0.468 이력 — 기존 공동 복구기를 공식 운영 CLI로 연결

[설계](runtime-host-owned-command-v0468.md)/[검증](../evidence/runtime-host-owned-command-v0468-2026-10-09.json).
새 fixture CLI/회계/journal/자격 발급기 대신 기존 공식 host-runtime의 Owned 전용3개 명령으로 연결했다.
원래 read-only S1/signed refs/closed graph·원래 중앙 permission origin/kind와 기대 snapshot을 고정하고,
private 입력/token/CA·명시 승인 actor의 identity를 deny-only current guard로 검토한다.
inspect는 metadata-only·check는 현재 Owned·cleanup은 기존 GPU 뒤 CPU 정리만·Unknown/물리/정산 경계 유지다.
관련162 수집/실행/통과(신규23 포함·단일 최종 실행·fail/error/skip0·539.95초)·중간 수 미가산이다.
전체13,280 수집만/전수 실행0·실제 설치/whole-CRI/GPU 수용 아님·PG/API/UoW 실행0이다.
다음 CRI 복구/오류·actual Pod/member·상속 launcher/caps/NNP/effective scoped runtime/CNI→actual GPU/비영 정산·멀티노드→same P2/P3/RC다.
기존 pilot 보존·독립 설치457 유지·전역 partial primary 설치/조건 우회/선택 기능/목표 축소 없음이다.

## v0.467 이력 — 원래 두 정리기를 조합·각 효과 양쪽 Owned 권한 검토

[설계](runtime-host-owned-v0467.md)/[검증](../evidence/runtime-host-owned-v0467-2026-10-09.json).
기존 S1/원래 signed refs·closed GPU graph/CPU recovery와 각 journal/lease/handler만 조합한다.
별개 유효 실행 혼합은 거절·부분 flocks 해제·GPU 앱 prerequisites 뒤 CPU·각 효과 전후 양쪽 Owned 재검토다.
새 source/admission/creator/provider/accountant/journal/SQL 없이 부분 실패/ACK 유실·Unknown·경쟁/재시작을 보존한다.
관련119 수집/실행/통과(신규23 포함·단일 실행·fail/error/skip0)·확장15pass/8deselect 별도·전체13,257 수집만·actual 설치/GPU/CRI 수용 아님이다.
새 /tmp PG 종료/임시 DB 제거·parent empty·원래 SQL/lock/문서/동결/native/history/직전 private50 보존이다.
다음 원래 복구 운영 진입점/CRI 오류·actual Pod/member/상속 launcher/caps/NNP/effective runtime/CNI→actual GPU/비영 정산·멀티노드→same P2/P3/RC다.
기존 pilot 보존·독립 설치457 유지·새 metadata 반복/전역 partial primary 설치·조건 우회/선택 기능/목표 축소 없음이다.

## v0.466 이력 — original CPU 참조 연결·정리 복구에 죽은 생성 lease 재요구 제거

[설계](runtime-sandbox-host-recovery-v0466.md)/[검증](../evidence/runtime-sandbox-host-recovery-v0466-2026-10-09.json).
메모리의 CPU first receipt를 원래 최초 factory가 deadline/native 전에 기존 S1에 내구 기록한다.
새 store/key/journal/회계 없이 원래 signed bootstrap/receipt·CAS/claim/불변 이력을 재사용·검색/소급 인수/자동 retry 없음이다.
signed recovery-only에서 죽은 생성 lease만 분리·원래 dispatch flock/mutex/installed actor/native access/중앙 Owned mask는 유지한다.
신규47 pass·관련 고유557 수용(475+정확한82 재실행; 단일557-green 아님)·실제 configz RO primary/systemd 확인·변경0이다.
다음 CPU+기존 closed GPU graph 공동 복구·original actual wire/상속 런처/caps/NNP/effective runtime·CNI→actual GPU/비영 정산·멀티노드→same P2/P3/RC다.
기존 pilot 보존·독립 설치457 유지·과거 Unknown 소급 복구/전역 partial primary 변경·조건 우회/선택 기능/목표 축소 없음이다.

## v0.465 이력 — 생성 조건 없이 original Owned 정리·native 잠금 분리

[설계](runtime-kubelet-owned-v0465.md)/[검증](../evidence/runtime-kubelet-owned-v0465-2026-10-08.json).
기존 중앙 Owned/원래 signed nodes·native journals를 재사용해 same-owner Stop/Remove·철회/Unknown 상태를 연결했다.
새 생성 source를 정리에 요구하지 않고 원래 current/ownership을 IO 전후 검사·outer native lease는 daemon IO 전에 해제해 BinaryName lock inversion을 피한다.
retiring은 새 생성만 차단·정리 권한/상태 권위가 아니다. cache/자동 retry·새 observer/accountant/journal/SQL 없음이다.
신규64/관련406 pass·추가 중앙/복구/Owned3파일72 pass 별도·Go race14최상위(helper1)/13subcase·actual 전역/cluster/host 설치 변경0이다.
다음 whole-owner signed 복구/오류 응답·actual kubelet/member/런처/CNI→GPU 비영 중앙 정산/멀티노드→same P2/P3/RC다.
기존 pilot 보존·독립 설치457 유지·metadata 반복/선택 기능 확대/부분 primary 설치·첫 배포판 완료 선언 없음이다.

## v0.464 이력 — 원래 daemon 조회 재사용·정리 경로 분리

[설계](runtime-kubelet-queries-v0464.md)/[검증](../evidence/runtime-kubelet-queries-v0464-2026-10-08.json).
같은 creator/native socket의 조회8개를 기존 실행 lock/current에 연결했다. 별도 daemon/store/accountant/journal/SQL 없음이다.
ID/image를 IO 전에 한정·native 응답은 fresh parsed 의미만·unknown/debug/foreign·무시된 duplicate wire 전달 없음이다.
active 조회와 철회/Unknown의 Owned 상태/Stop/Remove를 분리한다. 생성 권한 검사로 회수를 막거나 새 조회/absence를 물리 권위로 쓰지 않는다.
신규54/관련342 pass·race14최상위(helper1)/13subcase 별도·actual 전역 설정/cluster/host 설치 변경0이다.
다음 필수 Owned lifecycle/복구·actual kubelet/member/런처·CNI/native→GPU 비영 중앙 정산/멀티노드→same P2/P3/RC다.
기존 pilot 보존·독립 신규 설치457 기준 유지·metadata 반복/선택 기능 확대·부분 server primary 설치·첫 배포판 완료 선언 없음이다.

## v0.463 이력 — 기존 owner를 재사용하는 인증 진입점·관측 중단 보정

[설계](runtime-kubelet-ingress-v0463.md)/[검증](../evidence/runtime-kubelet-ingress-v0463-2026-10-08.json).
원래 creator gate를 root UID로 완화하지 않고 사전 고정 kubelet pidfd/상속 listener→같은 Python owner의3단계만 연결했다.
새 allocator/accountant/source/journal/SQL/provider 없음이다. 확정 응답만 fresh current로 재조회하고 원래 native 유실은 Unknown/native 재발행0이다.
SIGURG 관측 중단을 신원 상실로 처리하던 결함을 보정했다. 같은 FD의 poll/미수신 reply만 최대8회·원래 절대70초 관측·native/Send 재시도 없음이다.
신규50/관련288 pass·race14최상위(helper1)/13subcase 별도·actual 전역 설정/cluster/host 설치 변경0이다.
다음 필수 same-owner CRI lifecycle/Owned 복구·실제 kubelet/member/상속 런처·CNI/native→GPU 비영 중앙 정산/멀티노드→same P2/P3/RC다.
기존 pilot 보존·독립 신규 설치 기준 유지·완료한 설치/metadata 반복·선택 기능 확대·첫 배포판 완료 선언 없음이다.

## v0.462 이력 — 원래 owner의 단계별 CRI 실행 연결

[설계](runtime-kubelet-stages-v0462.md)/[검증](../evidence/runtime-kubelet-stages-v0462-2026-10-08.json).
원래 실행 조정기의 단계들을 재사용해 kubelet 연결 지점을 구현했다. 새 incoming allocator/회계/원문 엔진/Go overlay를 만들지 않았다.
원래 creator pidfd ingress는 보존한다. RuntimeClass 생성/권한 확대를 실제 kubelet/CNI/GPU 연결로 대체하지 않는다.
신규50/관련359 pass·actual 전역 설정/클러스터 변경0이다. 다음 인증 진입점/CRI 상태·종료·Owned 복구와 실제 설치/CNI 연결이 필수다.
기존 pilot 보존·독립 신규 설치 수용→같은 사용자 GPU 비영 중앙 정산/멀티노드→same P2/P3/RC를 유지한다. 첫 배포판 미완료다.

## v0.461 이력 — 기존 route/cleanup 재사용·metadata와 actual handler 구분

[설계](runtime-route-class-read-v0461.md)/[검증](../evidence/runtime-route-class-read-v0461-2026-10-08.json).
기존 route RBAC renderer/원래 UID cleanup에 특정 RuntimeClass/get 입력만 연결했다. 새 RBAC 엔진/observer/회계 없음·v1 bytes/legacy custody 보존이다.
class가 없어도 Owned RBAC 정리는 가능하고 새 admission/handler 검사로 회수를 막지 않는다. class GET/UID/handler와 실제 kubelet/native 집행은 구분한다.
actual class Absent·두 노드 정상·local 신규31/관련99 pass·resource/host/GPU 변경0이다. 완료한 metadata/bootstrap나 단독 routing을 실제 LWS/GPU로 바꾸지 않는다.
다음 실제 지원 handler 설치/host 영향 대조·같은 새 scope의 policy/image/placement/route/source/LWS 비영 정산→same P2/P3/RC다. 첫 배포판 미완료다.

## v0.459 이력 — owner의 단일 command·native 제한 권한 증거 재사용

[설계](runtime-independent-scope-v0459.md)/[검증](../evidence/runtime-independent-scope-v0459-2026-10-08.json).
새 사용자 scope를 기존 CLI→불변 plan/현재 admin/CAS→공식 owner 단일 command/11객체→worker 복구/current replay로 actual 수용했다.
제품 SA에 cluster-wide create를 위임하거나 kubeconfig를 Pod로 보내지 않았다. 기존 scope-worker 역할과 native TLS/password DB 경로만 사용했다.
Rancher impersonation은 제한 SA의 실제 인증 증거로 바꾸지 않는다.600초 SA TokenRequest의 native SSR/SSAR15개를 별도 실제 증거로 검증했다.
기존65회귀·제품/시험 변경0·별도 native driver/accountant/observer0이다. scope Ready/SA 권한은 GPU 권위나 원문·정산이 아니다.
다음 같은 새 scope의 signed first host bootstrap/pre-pin/native v3·실제 사용자 실행/비영 정산→멀티노드→same P2/P3/RC다. 완료한 설치/키/scope를 반복하지 않는다.

## v0.458 이력 — 공식 출처 공급 재사용·과거 Unknown과 신규 실행 분리

[설계](runtime-independent-sources-v0458.md)/[검증](../evidence/runtime-independent-sources-v0458-2026-10-08.json).
승인된 새 설치 안에서 기존 installed material/register/source-FIRST/current 경로만 사용했다. 별도 native driver·회계기·SQL·observer/권한 확대0이다.
네 독립 키/토큰/principal·같은 요청 replay·빈 outbox reopen과 중앙 audit/멱등4를 actual 검증했다. 과거 source437/Unknown을 adopt·회수·소급 증명하지 않는다.
임시 자격은 emptyDir만 사용하고 known UID 정리 뒤 부재를 확인했다. 독립 키/outbox와 빈 host mountpoint는 보존했다.
기존348 회귀 통과·이번 구현 변경0이다. 다음 새 사용자 scope/LWS·원래 pre-pin/native/GPU/비영 정산→멀티노드→같은 P2/P3/RC다.
완료한 키 공급·빈 source 검사를 반복하거나 등록을 실제 물리 권위로 승격하지 않는다. 첫 배포판 미완료·근거 없는 날짜 약속 없음이다.

## v0.457 이력 — 승인된 독립 설치 수용 기준을 적용

[설계](runtime-independent-install-v0457.md)/[검증](../evidence/runtime-independent-install-v0457-2026-10-08.json).
기존 pilot/DB/Unknown/원문/자원을 보존하고 새 설치의 처음 구성부터 P1→P2→P3를 수용한다는 사용자 결정을 적용한다.
same-install은 새 설치 내부의 연속 증거이며 기존 tenant의 Credit 우회나 과거 Unknown 복구 주장이 아니다. 과거 원문 확보를 새 설치의 선행조건으로 반복하지 않는다.
기존 official renderer/image/중앙 회계를 재사용했다. release projection·migration/check projected identity만 보정하고 RBAC/host/native·안전 조건을 낮추지 않았다.
실제 새 DB migration/owner bootstrap/5역할 check·API/worker·TLS/두 gpuctl 인증 읽기를 완료했다. 실패한 원래 Job과 초기 restart는 별도 보존한다.
다음 실제 새 source/원래 실행/GPU·비영 중앙 정산→같은 새 설치의 전체 P2 사용자 여정→P3/RC다. 선택 기능 추가·근거 없는 일정 약속·목표 완료 선언은 하지 않는다.

## v0.456 이력 — 권한 승인과 누락 증거 구분·무익한 반복 제거

[설계](runtime-original-unknown-gate-v0456.md)/[검증](../evidence/runtime-original-unknown-gate-v0456-2026-10-08.json).
현재 실제 노드/API·worker와 권한은 정상이다. 원래 Unknown의 중앙 증거0과 기존 RO Credit guard409를 상세 판정했다.
기존 batch recovery/미발행 환불/Owned cleanup을 새 LWS 허가로 바꾸지 않는다. 추가 host 승인으로 과거 원문을 대체하지 않는다.
기존 회귀4 pass·제품/도구 구현 변경0·문서 보정이다. 원래 적격 원문/provenance 입력 없이는 같은 배포/권한/부재 확인을 반복하지 않는다.
다음 입력 확보 뒤 기존 정상 복구/actual GPU·LWS 정산→same P2→P3/RC다. 안전 경계/목표 축소·Unknown/새 tenant 우회 없음이다.

## v0.455 이력 — 공식 최신 배포·같은 도구/설치물 재사용

[설계](runtime-current-pilot-rollout-v0455.md)/[검증](../evidence/runtime-current-pilot-rollout-v0455-2026-10-08.json).
이미 승인한 같은 scope에 공식 TLS import·CPU smoke·rollout/CAS/멱등·offline installer를 재사용해 제품454를 image/node455에 actual 배포했다.
운영도구 승인455 등록과 실패/응답 유실/철회/보존10 case만 추가했다. 권한·회계·Unknown 경계 완화/새 도구 없음이다.
반입 객체와 installer는 같은 namespace에서 순서대로 다루고 original terminal/known UID를 사용한다. build는 Containerfile을 명시한다.
actual 중앙 Unknown/hold1·적격0 유지·관련 양쪽384 final pass·전체12,896 수집만이다.
다음은 완료한 배포 반복이 아니라 original 증거/current 적격·actual GPU/root/member/중앙 정산·claim→same P2→P3/RC다. 첫 배포판 미완료다.

## v0.454 이력 — 정상 정산 후 claim 정리·동일 journal 재사용

[설계](runtime-gpu-claim-release-v0454.md)/[검증](../evidence/runtime-gpu-claim-release-v0454-2026-10-08.json).
이미 수용된 동일 실행의 정상 claim 해제를 기존 central reader·S1/creator index로 처리한다. 새 allocator/회계기·Unknown bypass 없음이다.
생성과 정상 정리/history replay를 분리한다. 완료 result를 읽기 위해 stopped driver를 재기동하지 않으며 current 중앙/binding은 재검사한다.
미완료 intent의 missing은 fresh native/central 증거로만 batch repair한다. 로컬 signed raw/absence·timeout을 실제 반환으로 바꾸지 않는다.
다음 same actual P1 GPU/LWS/claim→same P2→P3/RC다. 완료한 local lifecycle 반복·선택 기능·동일 승인 재질문 없음이다.

## v0.453 이력 — 기존 검증 함수 재사용·금액과 native 신원 경계 분리

[설계](runtime-settlement-receipt-v0453.md)/[검증](../evidence/runtime-settlement-receipt-v0453-2026-10-08.json).
중앙 receipt는 기존 bridge/회계 검증의 동일 함수를 재사용한다. 새 원장·회계기·상태 권위·DB/source/key를 만들지 않는다.
금액 decoder는 기존 Credit numeric(38)을 보존한다. native machine-word 상한으로 이미 유효한 금액의 복구를 막는 조건은 제거했다.
Approved projection은 native grant가 아니다. 여섯 native bit false·원래 claim 유지·현재 권한/원문/반환 증거 경계를 낮추지 않는다.
다음 기존 S1/journal 정상 claim CAS·실패/경쟁/재시작→same actual P1→P2→P3/RC다. 선택 기능·완료한 byte 설치/observer 반복·동일 승인 재질문 없음이다.

## v0.452 이력 — 승인 재질문 없이 기존 offline 도구로 실제 설치

[설계](runtime-offline-node-current-v0452.md)/[검증](../evidence/runtime-offline-node-current-v0452-2026-10-08.json).
같은 승인 보안 사양/namespace/노드/host parent에서 기존 공식 prepare/install만 재사용했다. 새로운 observer/회계기/SQL/key/NET 권한은 없다.
최신 소스의 byte 설치와 root/member/GPU 실제 권위·반환·정산을 구분한다. Unknown 정상 증거 복구/current 중앙 적격 gate는 예산 증액/새 tenant로 우회하지 않는다.
완료한 byte 설치/O1/O2/local observer를 반복하거나 선택 기능으로 범위를 늘리지 않는다. same actual P1→P2→P3/RC의 첫 배포판 종료 조건을 유지한다.

## v0.451 이력 — 기존 pre-pin 배치 재사용·SELF 검사 자체 결함 보정

[설계](runtime-gpu-observer-boundary-v0451.md)/[검증](../evidence/runtime-gpu-observer-boundary-v0451-2026-10-08.json).
원래 SELF는 기존 PID1/S1 경로에서 managed parent 아래로 배치한 뒤 pin한다. driver에 이 전제를 강제해 별도 observer/root 예외 확대를 피했다.
SELF listdir의 자기 closed FD 문제는 held scandir로 고쳤다. 실제 소실을 무조건 skip하거나 실패를 정상 반환으로 바꾸지 않았다.
session 외부의 private FD/VMA/identity·unknown shutdown latch는 기존 중앙 경로를 보호하는 필수 실행 경계다. 새 회계/SQL/key/선택 기능 없음이다.
actual standalone SELF reader와 공식 placement/root device 접근·GPU 반환/정산은 구분한다. 다음 actual P1→same P2→P3/RC의 종료 조건은 유지한다.

## v0.450 이력 — 기존 원문 엔진·공식 시작 경로 재사용

[설계](runtime-gpu-physical-fact-v0450.md)/[검증](../evidence/runtime-gpu-physical-fact-v0450-2026-10-08.json).
original ALL driver/end/independent physical source를 기존 journal/outbox/head/ACK·중앙 경로에 연결하고 v3 시작에서 Open 뒤 세 issuer를 묶었다.
새 회계기/DB/schema/key·일반 observer 사업·선택 기능을 만들지 않았다. source/새 prefix 각각1,035 통과·전체12,740 수집만이다.
global framebuffer used/free0이나 whole-host census freeze를 요구하지 않는다. incomplete/unsupported/신원 교체는 성공으로 바꾸지 않는다.
실제 root 정책 아래 original observer 접근/수명은 아직 미수용이다. 이 필수 실행 경계를 구현·시험하며 wildcard/creator adoption/Unknown 우회로 단순화하지 않는다.
다음 최소 original observer 접근→실제 공식 GPU 집행/반환·중앙 정산→same P2→P3/RC다. 동일 승인 범위는 재질문하지 않고 종료 조건은 유지한다.

## v0.449 이력 — 불완전한 FD-only 종료 검사 보완

[설계](runtime-gpu-mappings-v0449.md)/[검증](../evidence/runtime-gpu-mappings-v0449-2026-10-08.json).
기존 경로의 필수 VMA 검사를 연결했다. 새로운 회계기·권위·일반 observer 사업·권한 확대가 아니다.
closed FD 뒤 mapping/권한/경쟁 실패를 기존 현재 custody에서 처리한다. 원래 claim/CAS/불변 이력/중앙 경로는 유지한다.
TITAN RTX/driver610.43.02에서 ALL mode3의 실제 지원을 확인했으므로 H200을 불필요한 전제 조건으로 두지 않는다.
이 확인을 전체 반환으로 과장하지 않고 concrete original driver ALL inventory·독립 physical-release issuer에 이어 쓴다.
완료한 호환성/FD 출처/VMA 경로/probe는 반복하지 않는다. same actual P1→same P2→P3/RC·최종 회귀 종료 조건은 유지한다.

## v0.448 이력 — original GPU 인프라·kernel/FD 호환성 연결

[설계](runtime-gpu-infrastructure-v0448.md)/[검증](../evidence/runtime-gpu-infrastructure-v0448-2026-10-08.json).
기준 `75e242ef5c9d8df7033934f7dd366e0a2e7f00f7`/개발448/schema062.
명시 original GPU 인프라를 trusted host 실행·kernel policy·admission/end FD census·기존 signed journal에 연결했다.
device plugin/DCGM/persistence의 같은 pidfd·cgroup/ELF FD, Pod/container/image/DaemonSet UID 또는 PID1 invocation을 대조한다.
원래 creator metadata slot CAS·I/O 전후 current 권한/신원·서비스 교체/철회/FD 이동/재시작 실패를 유지한다.
root/name/PID wildcard·자식/descendant·추가 minor·인프라 mknod 허용은 없다. generic shim64MiB/legacy policy는 보존했다.
kernel TGID/cgroup/rdev branch만으로 완전한 process 수명·driver 반환을 증명하지 않는다. 더 강한 신원 검사는 원래 held custody가 담당한다.
신규126(새 infrastructure113+기존 journal13)·고정1,350·관련41파일 source/새 prefix 각각 **1,984 수집/실행/통과**·fail/error/skip0이다.
원래7 Popen씩 terminal과 비중복 case ID를 대조했다. 7제품31의존성 offline wheel·TEST bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,186/mypy577·전체473파일 **12,588은 수집만**·최종 전체 회귀 실행0이다. 예비 실패/format 전 cohort는 합산하지 않는다.
실제 같은 workstation1/helper/boot/exec 권한과 세 관리 process·Pod/서비스 원래 신원을 재확인했다.
Linux6.8에서66 instructions 미부착 BPF load 성공→FD close다. managed parent 부재로 verifier 전용 TEST ancestor를 썼다.
actual kernel 임시 load1이며 완전한 read-only/커널 작업0은 아니다. root/member attach0·노드/서비스/자격/DB 변경0이다.
actual allocation/fence/deadline/물리 반환·LWS 비영 정산·공식 최신 배포는 미수용이다. 제품435/node436은 보존 이력이다.
SQL/lock63·원본11/동결45/native62/history·직전447 private31 보존·보존35DB 접촉0·Unknown/Credit/quota/slot 변경0이다.
다음 P1-O3는 공식 trusted installation/current 중앙 적격·실제 root/member enforcement와 독립 driver 모든 context/VMA·부분/종료 후 반환 생산자다.
이어 같은 actual LWS/GPU 전체 반환·비영 중앙 정산·멀티노드→같은 P2 offline TLS/split DB/migrate-owner-bootstrap-check/API·CLI·worker→P3 운영/복구/RC·최종 전체 회귀다.
완료한 compatibility/FD 출처/로컬 deadline·fence·committed raw 복구를 반복하지 않는다. 첫 배포판 미완료·같은 승인 재질문/NET 확대/SQL·timeout 해제/새 tenant 우회 없음이다.

정상 세 인프라의 보호 FD까지 0이어야 한다던 조건을 원래 typed custody에서 명시 분류했다. 이름/PID/root 발견 신뢰와 전역 wildcard는 도입하지 않았다.
새 관측 사업이나 권한 확대가 아니라 기존 첫 배포판 root/member 정책·census의 필수 호환성 보정이다. independent driver 반환과 실제 수용을 여전히 분리한다.

## v0.447 이력 — actual GPU 인프라 FD 출처·필수 호환성 보정

[설계](runtime-gpu-system-holder-provenance-v0447.md)/[검증](../evidence/runtime-gpu-system-holder-provenance-v0447-2026-10-08.json).
기준/제품 소스 `78035b655151ba7fc86ef82e82fee89ca235a029`/개발447/schema062·actual 제품435/node436은 보존 이력이다.
446 구현 뒤 같은 승인된 기존 workstation1/helper/RO host와 Kubernetes 선택 메타데이터를 읽었다. 신규 node exec2·서비스/정책/DB 변경0이다.
보호 FD 보유자3: NVIDIA device plugin·DCGM exporter·host `nvidia-persistenced`다. executable SHA/원래 start ticks/cgroup을 재대조했다.
앞2개는 current Pod UID→container ID/image digest→original DaemonSet UID, 뒤1개는 systemd MainPID/InvocationID/cgroup/active와 연결됐다.
task2,306·FD stat50,085·thread FD 참조386·race1·unreadable0이다. shared FD 중복이며 unique FD/GPU 작업386개가 아니다.
선별 NVIDIA VMA metadata0도 driver context/allocation/물리 반환 증명은 아니다. args/environ/FD 내용/Secret/DB는 열지 않았다.
현재 권한/노드 문제가 아니라 **정상 GPU 인프라와 전역 protected FD=0/root deny 계약의 호환성**을 실제로 식별했다.
현재 신원은 미래 trust/lifetime 권위가 아니다. PID/root/name whitelist·서비스 정지·root/member policy 완화·Unknown 변경은 하지 않았다.
필수 다음 P1-O3는 exact original 인프라 참여/현재 권한/lifetime·재시작/철회 실패 계약의 구현·시험, driver 모든 context/VMA·부분 반환 생산자다.
완료한 FD 출처 점검·deadline/fence 로컬 생산자·committed raw 복구를 반복하지 않는다. 공식 설치/중앙 적격→actual same LWS/GPU/전체 반환/비영 정산·멀티노드→P2/P3/RC다.
제품1,346 source hash 불변·447 신규 관련/전체 시험 실행0이다. 직전446 source/새 prefix 각각1,000 통과·전체12,462 수집만은 보존한 이전 시험이다.
447은 actual 증거/문서 증분이며 문서·OpenAPI·링크·원문 hash·비밀 미노출을 검증한다. SQL/lock63·원본11/동결45/native62/history·v446 private83 유지다.
host/resource/credential/권한/Unknown/Credit/quota/slot 변경·DB 접속/보존35DB 접촉·actual 배포/authority/물리 반환/정산 수용0·첫 배포판 미완료다.
동일 승인 범위 재질문/NET 확대·임의 whitelist/foreign kill·SQL/timeout·새 tenant/project 우회 없이 기존 중앙 회계/CAS/멱등/불변 이력/원자 감사 유지다.

수정 대상은 필수 실제 호환성을 막는 전역 FD=0 gate다. 정상 시스템 client와 사용자 allocation 반환을 구분해야 한다.
current provenance 확인을 automatic trust로 바꾸지 않는다. 명시 TCB 참여·원래 cgroup/pidfd·Pod/service 수명/권한 철회와 새 driver 사실을 함께 검증한다.
기존 root/member kernel 조건과 중앙 회계를 동시에 수정·시험해야 하며, collector에서 PID/name만 skip하거나 무조건 정상 반환으로 처리하지 않는다.

## v0.446 이력 — original live launch-fence 사실·actual 읽기 전용 출처 점검

[설계](runtime-gpu-fence-fact-v0446.md)/[검증](../evidence/runtime-gpu-fence-fact-v0446-2026-10-08.json).
기준 `eacbd75a436ca857852d91154a57d208b08c2429`/개발446/schema062·actual 제품435/node436은 보존 이력이다.
원래 Closed allocation·retained claim·root/member deny·PID1 deadline과 현재 protected FD census를 독립 source 원문에 연결했다.
deadline/fence 두 concrete class만 공유 private journal→기존 outbox/lookup-before-retry/ACK를 사용한다. generic provider/새 회계기 없음이다.
현재 권한/등록/ownership/descriptor/kernel을 native·remote I/O 뒤 다시 확인한다. safe census churn은 허용하고 마지막 새 census를 기록한다.
fence ID는 원래 allocation/generation/kernel의 안정적 digest이며 시각은 현재 관측이다. live 정상 Close·deadline 전만 fresh 발행한다.
committed raw 복구·same creator source 재열기는 새 census/시각/regrant 없이 동일 원문만 재전송한다. deadline 기존 계약은 유지한다.
신규36·고정1,346·관련23파일 source/새 offline prefix 각각 **1,000 수집/실행/통과**·fail/error/skip0이다.
원래4 Popen씩 terminal·551.208/516.378초·raw ID997/기존 import-time UUID3 정규화 후1,000 동일·차이 원문 보존이다.
7제품31의존성 offline wheel·제품 module385는 새 prefix다. TEST 의존성/scripts bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,182/mypy574·전체472파일 **12,462는 수집만**·최종 전체 회귀 실행0(관련1,000 별도)이다.
실제 로컬 signed SQLite/outbox/경쟁/fork/mTLS와 새 /tmp PG API ACK/철회를 시험했다. root PID1/GPU/kernel/BPF 양성은 TEST다.
actual scope/현재 두 노드·helper 신원/exec 권한을 읽기 전용 확인하고 기존 workstation1 helper에서 host 명령2개를 실행했다.
task2,308·FD stat50,427·보호 FD 참조386(195:286/238:100)이 선언 parent 밖에 있다. 스레드별 shared FD 중복이므로 작업/프로세스386개가 아니다.
race1·unreadable0·FD 내용/args/environ/Secret 미열람·driver context/VMA/holder 출처·서비스 수명은 미검증이다.
host/resource/credential/DB/Unknown/Credit/quota/slot 변경0·DB 접속/보존35DB 접촉0·actual 배포/authority/물리 반환/정산 수용0이다.
SQL/lock63·원본11/동결45/native62/history·v445 private82를 대조했다. actual 원래44/root mount/partial 자료도 보존한다.
다음 P1-O3 **실제 FD holder 출처·소유권/명시 trusted 서비스 수명**→physical-release 모든 context/VMA·부분 반환/종료 후 독립 사실·공식 설치/중앙 적격이다.
이어 공식 최신 rollout→same LWS/GPU/전체 반환/비영 중앙 정산·멀티노드→same P2/P3/RC·최종 전체 회귀다.
첫 배포판 미완료·현재 권한/CAS/멱등/불변 이력/원자 감사 유지·동일 host 승인 재질문/NET 확대·임의 whitelist/foreign kill·SQL/timeout·새 tenant 우회 없음이다.

불필요한 whole-host census hash 동결을 제거했다. 각 새 census의 안전 조건과 original boundary/deny/anchor/OS 신원은 유지한다.
마지막 remote I/O 이후의 새 census만 서명한다. deadline/fence 전송 중복을 private exact-class 엔진으로 합쳤으며 caller capability/factory는 거절한다.
actual386 FD 참조의 출처를 확인하기 전 root policy를 넓히거나 무조건 monitor로 취급하지 않는다. 기존 사용자 보호 조건과 단순화는 구분한다.

## v0.445 이력 — original GPU deadline 사실·기존 독립 source

[설계](runtime-gpu-deadline-fact-v0445.md)/[검증](../evidence/runtime-gpu-deadline-fact-v0445-2026-10-08.json).
기준 `bb65ab87c32c21a4a5cd7eb28f9dd21ad7d73dbb`/개발445/schema062·actual 제품435/node436은 보존 이력이다.
다른 source ID/principal/key의 기존 release source로 original root PID1/held GPU timer의 현재 deadline 사실을 발행한다.
현재 권한·등록·original boot/creator/claim/kernel/OS readback을 native/HTTP 뒤 다시 확인한다. 새 launch window와 구분하고 절대 deadline은 유지한다.
signed journal→기존 release outbox/lookup-before-retry/ACK다. committed raw 복구와 same creator source 재시작에는 새 deadline sample/시각이 없다.
fresh positive는 deadline 전의 원래 armed kernel만 지원한다. 종료된 kernel/whole-owner 유실·부재를 긍정 사실로 만들지 않는다.
신규39·고정1,342·관련20파일 source/새 offline prefix 각각 **875 수집/실행/통과**·fail/error/skip0이다.
원래4 Popen씩 terminal·460.227/472.124초·raw ID872/기존 import-time UUID3 정규화 후875 동일·원래 차이 보존이다.
7제품31의존성 offline wheel·제품 module382는 새 prefix다. TEST 의존성/scripts bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,178/mypy571·전체471파일 **12,426은 수집만**·최종 전체 회귀 실행0(관련875 별도)이다.
로컬 signed SQLite/outbox/경쟁/fork/mTLS와 새 /tmp PG의 실제 API ACK·등록 철회를 시험했다. root PID1/GPU/kernel/BPF 양성은 TEST다.
예비 fixture cleanup/API group FK/mTLS 호출을 교정했다. 원래 예비와 예비 source 고정 기록은 보존하고 최종 수에 합산하지 않는다.
actual cluster/host/resource/credential/DB 연결·변경0·Unknown/Credit/quota/slot 변경0·보존35DB 접촉0·445 actual 배포0이다.
SQL/lock63·원본11/동결45/native62/history·v444 private72를 대조했다. deadline ACK는 실제 fence/물리 반환/정산 수용이 아니다.
다음 P1-O3 original launch-fence/physical-release producer·종료 후 독립 사실·공식 설치 연결/중앙 적격→actual same LWS/GPU/전체 반환/비영 정산·멀티노드→P2/P3/RC다.
첫 배포판 미완료·기존 중앙 usage/release/원장/Credit 재사용·동일 host 승인 재질문/NET 확대·SQL/timeout·새 tenant/project 우회 없음이다.

새 실행 admission의 start_before/허가 만료와 이미 owned된 release 관측의 조건을 분리했다. current 관측 권한/ownership·절대 deadline·원래 OS timer 검사는 유지한다.
내구 raw 복구에 fresh deadline metadata sample을 강제하지 않되, 원래 creator/source/claim/prefix 검사는 유지한다. 중복 회계기나 새 긍정 fallback은 없다.

## v0.444 이력 — owner 유실 뒤 committed Close 원문 복구

[설계](runtime-allocation-raw-recovery-v0444.md)/[검증](../evidence/runtime-allocation-raw-recovery-v0444-2026-10-08.json).
기준 `df85abbf12935d5924393ea78abf5aaf5f672e2b`/개발444/schema062·actual 제품435/node436은 보존 이력이다.
원래 bootstrap/public key·exclusive noncreating lock으로 native journal을 읽기 전용 검증한다.
이미 committed된 Close 원문만 원래 source/outbox에 복사하고 기존 publisher/lookup-before-retry/ACK/중앙 회계를 재사용한다.
미커밋 Close·owner/handle 부재·deadline으로 종료나 반환을 만들지 않는다. claim/Unknown/Credit/quota/slot 유지다.
새 종료 사실 발행과 이미 커밋된 원문 재전송 조건을 분리했다. 재전송에 살아 있는 runtime/binary/bundle/private native key를 요구하지 않는다.
original installation hash·public signature·기존 private lock/schema/source policy/current credential과 중앙 relay 검사는 유지한다.
중복 회계기/임시 SQL/새 권위·owner/handle adoption 없이 기존 publisher/outbox/ACK를 공유한다.
신규33·고정1,339·관련19파일 source/새 offline prefix 각각 **651 수집/실행/통과**·fail/error/skip0이다.
원래4 Popen씩 terminal·699.566/690.991초·raw ID648/기존 import-time UUID3 정규화 후651 동일·원래 차이를 보존한다.
7제품31의존성 offline wheel·제품 module374는 새 prefix다. TEST 의존성/scripts bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,175/mypy569·전체470파일 **12,387은 수집만**·최종 전체 회귀 실행0(관련651 별도)이다.
예비 JSON text/bytes·bootstrap inode 검사와 ACK 기대 오류를 보정했다. 원래 예비9 중8통과/1실패·보정 tail7통과는 최종 수에 합산하지 않는다.
actual cluster/host/resource/credential/DB 연결·변경0·보존35DB 접촉0·444 actual 배포0이다.
SQL/lock63·원본11/동결45/native62/history·v443 private72를 대조했다. 실제 GPU 반환/fence/정산 수용은 아니다.
다음 P1-O3 독립 launch-fence/deadline/physical-release producer/원래 중앙 적격→공식 rollout/same LWS·GPU·전체 반환·비영 정산·멀티노드→P2/P3/RC다.
첫 배포판 미완료·동일 승인 host 조합 재질문/NET 확대·SQL/timeout·새 tenant/project 우회 없음이다.

## v0.443 이력 — 종료 뒤 사라진 unit/program 재검사 강제 제거

[설계](runtime-gpu-allocation-retired-v0443.md)/[검증](../evidence/runtime-gpu-allocation-retired-v0443-2026-10-08.json).
명시 retired 종료는 원래 held pidfd의 양성 exit·원래 cgroup2 inode unlink/Empty를 사용한다. pathname 부재 fallback이 아니다.
실제 native signed capture/root/creator/current 권한은 유지한다. Empty는 여전히 exact deny·Retired는 원래 unlink와 root gate다.
같은 engine이 Open/resources/claim·Close journal/outbox/head/ACK·기존 중앙 회계를 보존한다. 새 source/회계기/claim 해제 없음이다.
신규68 포함 관련 source/새 prefix 각각693 수집/실행/통과·전체12,354 수집만·actual 연결/변경0이다.
다음 original whole-owner/retained custody recovery·독립 release→공식 최신 rollout/current 적격/same GPU·LWS·전체 반환·정산·멀티노드→P2/P3/RC다.
실제 retired FD 호환성·driver 반환은 미수용이며 첫 배포판 미완료·동일 승인 재질문/NET 확대·SQL·새 tenant 우회 없음이다.

## v0.442 이력 — 정상 종료와 복구·물리 반환 분리

[설계](runtime-gpu-allocation-close-v0442.md)/[검증](../evidence/runtime-gpu-allocation-close-v0442-2026-10-08.json).
같은 original issuer의 Close를 기존 journal/outbox로 연결했다. 새 원문 발행은 실제 native readback/현재 권한을 요구한다.
committed Close 복구·재전송은 원문 그대로이며 새 effect/current 권위로 승격하지 않는다. GPU claim/Credit을 해제하지 않는다.
live anchor 정상 종료만 구현했다. deadline 중지 후/whole-owner recovery와 독립 physical-return/fence는 필수 미완료다.
신규79 포함 관련 source/새 prefix 각각593 수집/실행/통과·전체12,286 수집만·actual 연결/변경0이다.
다음 original 종료 recovery/독립 release producer→공식 최신 rollout/current 중앙 적격/same GPU·LWS·전체 반환·정산·멀티노드→P2/P3/RC다.
같은 승인 host 조합 재질문·NET 확대·SQL/timeout·새 tenant 우회 없음·첫 배포판 미완료다.

## v0.441 이력 — 중복 수량 계산 제거·정확 검증 유지

[설계](bounded-serving-metering-v0441.md)/[검증](../evidence/bounded-serving-metering-v0441-2026-10-08.json).
완료한 v243 namespace 자원 계약 제안을 반복하지 않고, 현재 bounded compiler와 중앙 metering 사이의 새 확인된 불일치를 수정했다.
같은 pure contract를 공유해 임시 저장소/GPU0를 검증한다. extra resource를 무시하거나 새 임시 저장소 회계기를 만들지 않는다.
immutable admitted 3 meter·원장/Credit·현재 권한/CAS/멱등/원자 감사와 legacy 정상 출력은 유지한다.
신규71 source/새 offline prefix 통과·관련 최종 결과는 연결 원문·전체12,207 수집만이다.
actual metadata/원래 CPU 자료는 node/container 신원 복구나 반환 증거가 아니다. Unknown/hold·host/resource/DB 변경0이다.
다음 original GPU allocation Close·독립 release producer→same 기존 중앙 적격/사용자 LWS/GPU/비영 정산·멀티노드→P2/P3/RC다.
실제 수용 전 최신 묶음을 기존 공유 release/CAS/공식 설치로 배포한다. 첫 배포판 미완료·동일 승인 재질문/SQL·새 tenant 우회 없음이다.

## v0.440 이력 — 원래 issuer 관측·과거 CPU 실행의 복구 분리

[설계](runtime-gpu-allocation-observe-v0440.md)/[검증](../evidence/runtime-gpu-allocation-observe-v0440-2026-10-08.json).
head max_age를 늘리거나 ACK를 allocation으로 삼지 않고 같은 original issuer의 실제 current 재검사로 연속 관측을 발행한다.
기존 creator/journal/outbox/head/ACK를 재사용하며 원래 Open·resources·시작 시각을 바꾸지 않는다. 별도 회계기/키/daemon은 없다.
같은-time replay·pending 원문 복구·metadata restart를 분리하고, fresh 관측에는 원래 kernel/claim/현재 권한이 다시 필요하다.
source/새 offline prefix 각각398 통과·신규31·전체12,136 수집만이다. TEST GPU/root/BPF와 actual 수용은 분리한다.
actual same RO에서 원래 Unknown은 GPU0 CPU pilot임을 역사 자료와 대조했다. 기존 GPU source로 과거 CPU 누락을 채우지 않는다.
Pending/GPU0/빈 원문·Create/Delete Done을 미실행/반환으로 해석하지 않는다. Unknown/hold1씩·원래 source/S1/pin 보존이다.
다음 CPU original member/집행 증거와 기존 중앙 복구 조건, 별도 GPU custody/독립 Close-release→actual P1→same P2/P3/RC다.
과거 완료한 자원 계약 수정·material/FIRST·동일 승인 질문을 반복하지 않는다. guard 완화·새 tenant/project·SQL 우회는 없다.

## v0.439 이력 — 공유 FIRST와 원문 재개의 분리

[설계](runtime-release-source-v0439.md)/[검증](../evidence/runtime-release-source-v0439-2026-10-08.json).
별도 설치기/회계기 대신 같은 FIRST 엔진과 ReleaseOutbox/relay를 재사용한다.
자동 생성 default를 운영 복구로 사용하지 않고 명시 FIRST와 create=False 기존 원문 재개를 분리했다.
키/등록/원문/pin/ACK·현재 중앙 심사를 유지하고 부분/유실 이력을 metadata로 수리하지 않는다.
release FIRST에 아직 없는 실행 session이나 임의 freshness 입력을 추가하지 않았다. 실제 fact/head의 시간·적격성은 기존 중앙 책임이다.
source/새 offline prefix 각각581 통과·신규186·전체12,105는 수집만이다.
actual same RO에서 Unknown Credit 노출1/eligible0·원래 source/S1/pin 보존·release source0을 확인했다.
다음 원래 독립 issuer/custody/집행과 해당 실행 증거의 공식 연결/현재 중앙 심사
→same 적격 signed custody/LWS→actual P1→same P2/P3/RC다. guard 완화·새 tenant/project·SQL 우회는 없다.

## v0.438 이력 — 공급 엔진 재사용·원래 적격 조건 확인

[설계](runtime-release-material-v0438.md)/[검증](../evidence/runtime-release-material-v0438-2026-10-08.json).
별도 키 저장기/회계기 대신 같은 material 엔진에 닫힌 release profile·wrapper를 연결했다.
allocation bytes/default는 그대로다. 독립 capability의 key/token/CAS 요청을 분리하고 metadata/등록 ACK를 권위로 채택하지 않는다.
신규135·관련 source/새 offline prefix 각각369 수집/실행/통과·전체11,919 수집만이다.
actual RO는 Credit 집행1/tenant Unknown 노출1·eligible0·release source0·원래 key/S1/pin 보존이다.
적격 group 없이 가짜 custody를 생성하지 않는다. 다음 release existing-only/FIRST·원래 독립 집행/중앙 심사
→ same tenant 적격 signed custody/LWS→actual P1→same P2/P3/RC다. 새 tenant/project·SQL·권한 확대 우회는 없다.

## v0.437 이력 — 실제 공급 수용·원래 권위와 분리

[설계](runtime-allocation-first-pilot-v0437.md)/[검증](../evidence/runtime-allocation-first-pilot-v0437-2026-10-08.json).
새 공급기/회계기를 만들지 않고 기존 공식 CLI·중앙 CAS/멱등·감사로 actual source 등록/FIRST를 수용했다.
source1/등록1/멱등1/감사1·session0·retained/ACK0이며 metadata binding은 native 권위가 아니다.
관련119 통과·전체11,784 수집만·이번 fresh prefix 시험0·실제 동일 POST replay와 로컬 응답 유실 시험을 구분한다.
same 승인 임시 Pod/좁은 정책·공식 OIDC 갱신·known UID 정리, key/token/원문·S1/pin 보존을 확인했다.
Unknown/hold1씩은 그대로다. 다음 signed first/restore custody·적격 LWS→actual P1→same P2/P3/RC다.
완료한 source/키/FIRST 생성·동일 승인 질문을 반복하지 않는다. 권위 guard·현재 권한·회계는 완화하지 않는다.

## v0.436 이력 — 내구 공급과 원래 중앙 등록 재사용

[설계](runtime-allocation-material-v0436.md)/[검증](../evidence/runtime-allocation-material-v0436-2026-10-08.json).
FIRST 키/token/고정 요청 공급을 기존 중앙 admin/CAS/멱등·감사와 연결했다. 별도 회계기/ACK journal/SQL 우회는 없다.
부분 root 보존·운영자/source 자격 분리·current 등록/빈 catalog를 유지한다. metadata는 native/GPU 권위가 아니다.
source/새 offline prefix 각각207 통과·신규79·전체11,784 수집만이다.
same 승인 host 조합에서 새637payload 설치·모듈SHA/격리 CLI 조회·UID 정리·원래 이력 보존을 확인했다.
source0·Unknown/hold1씩은 그대로다. 다음 actual 원래 binding/material 등록/FIRST→signed custody/적격 LWS→actual P1→same P2/P3/RC다.
같은 승인을 다시 묻거나, 완료한 API 보정 배포·선택 기능을 반복하지 않는다.

## v0.435 이력 — 같은 실제 릴리스로 배포

[설계](runtime-source-pilot-rollout-v0435.md)/[검증](../evidence/runtime-source-pilot-rollout-v0435-2026-10-08.json).
공유 manifest의 API/worker 불일치를 피하도록 기존 공식 release-only CAS를 재사용해 same 제품4개 image435를 배포했다.
non-release Secret·PVC·DB/OIDC/TLS/archive/scope와 현재 권한/중앙 회계는 유지했다. 별도 설치기/회계기/SQL 우회는 없다.
source/새 offline prefix 각각358 통과·전체11,705 수집만·actual import/CPU smoke0·4 Ready/restart0·멱등 동일 UID다.
새 GET2의 실제 미등록 자격401은 확인했으나 source 등록·custody/GPU/정산은 미수용이다.
same central RO에서 source0·Unknown/hold1씩·eligible0을 확인하고 S1/history/pin을 보존했다.
다음 original 공급/FIRST/signed custody·적격 사용자 LWS→actual P1→same P2/P3/RC다.
완료된 API 보정 배포·동일 승인을 반복하거나 선택 기능을 늘리지 않는다.

## v0.434 이력 — 최초 source 공급과 원래 이력 복구 분리

[설계](runtime-allocation-source-install-v0434.md)/[검증](../evidence/runtime-allocation-source-install-v0434-2026-10-08.json).
기존 원문 loader를 자동 생성기로 바꾸지 않고 명시 FIRST 빈 outbox 공급을 추가했다.
현재 중앙 등록/자격·기존 키·원래 schema/원문 엔진을 재사용하며 기존/부분/중앙 이력은 거절·보존한다.
현재 auth/CAS·signed custody·native/usage/release/원장/Credit은 유지한다. 새 상태 권위/회계기·가짜 snapshot은 없다.
source/새 prefix 각각481/481·신규41·전체11,702 수집만·actual RO는 API350 새 route/custody 부재 확인이다.
다음 같은 API 보정 배포·original 공급·signed custody/사용자 LWS → actual P1 GPU/정산·멀티노드
→ same P2→P3/RC·최종 전체 회귀다. 동일 승인 재질문·선택 기능 추가 없이 필수 범위를 진행한다.

## v0.433 이력 — 실제 목적지 호환성 보정·권한 경계 유지

[설계](runtime-execution-tls-v0433.md)/[검증](../evidence/runtime-execution-tls-v0433-2026-10-08.json).
실제 승인 Rancher proxy 경로를 거절하던 root-only 실행 입력을 닫힌 proxy 문법으로 보정했다.
같은 TLS primitive의 선택 literal 목적지를 source/운영자/Kubernetes 전송에 연결하고 DNS/hosts 수작업을 없앴다.
TLS hostname/CA·자격 분리·source 현재성·CAS/중앙 usage/release/원장/Credit은 낮추지 않는다.
소스/새 설치본 각각366/366·신규54·전체11,661 수집만·actual Rancher GET5/hostname·자격 부재 거절이다.
known UID 임시 대상 정리·네 S1/log/prefix/pin 보존, 새 daemon/source/S1·DB/rollout0이다.
다음 original source/session/signed custody 공급·적격 사용자 LWS → actual P1 GPU/정산·멀티노드
→ same P2→P3/RC·최종 전체 회귀다. 선택 기능·반복 승인으로 범위를 늘리지 않는다.

## v0.432 이력 — 임시 환경 driver를 정식 경로로 통합

[설계](runtime-host-environment-v0432.md)/[검증](../evidence/runtime-host-environment-v0432-2026-10-08.json).
Pod cgroup/DNS view와 host 실행물의 결합을 닫힌 host envelope·기존 original view primitive·고정 TLS 목적지로 처리했다.
개인 driver의 setns/DNS·hosts mount 없이 정식 CLI 실제 준비 응답/exit0·원래 view 복원·Owned Exited0을 확인했다.
token 부재의 원래 empty parent job done·복원, UID 정리 후 네 S1/log/prefix·원래 pin을 보존했다.
현재 권한·boot/UID·원래 FD/CAS/중앙 회계 검사는 유지한다. 새 source/key/provider/회계기나 SQL 우회는 없다.
source/새 offline 설치본 각각363/363·신규42·전체11,607은 수집만이다. GPU/사용자 LWS/정산·공식 여정은 미완료다.
다음 적격 original source/session/custody/user LWS → actual GPU/whole-owner/fence/반환/정산·멀티노드
→ same P2→P3/RC·최종 전체 회귀다. 동일 승인 재질문/선택 기능 추가 없이 첫 배포판 필수 범위를 진행한다.

## v0.431 이력 — module class 중복 수정·실제 metadata 기동 수용

[설계](runtime-canonical-bootstrap-v0431.md)/[검증](../evidence/runtime-canonical-bootstrap-v0431-2026-10-08.json).
실패를 권한 부족으로 추정하지 않고 actual admission line12를 확인해 -m entry를 canonical main으로 위임했다.
exact type/current/회계 검사를 완화하지 않고 새 bootstrap 준비 응답·CLI exit0·Owned Exited0을 수용했다.
닫힌 검사 위치는 code object identity만 사용하고 exception text/locals/caller·무한 context를 배제한다.
source/새 offline 설치본 각각306/306·신규15·전체11,565는 수집만, GPU/정산/공식 여정은 미완료다.
원래 S13/job/로그/pin을 보존하고 Pod/정책은 known UID로 정리했다. API/worker/DB rollout0이다.
다음 정식 cgroup/TLS entrypoint 환경·적격 source/session/custody/user LWS → actual GPU/정산·멀티노드
→ same P2→P3/RC·최종 전체 회귀다. 첫 배포판 미완료·동일 승인 범위는 재질문하지 않는다.

## v0.430 이력 — metadata-only node parent 정리와 기동 실패 단계 구분

[설계](runtime-node-parent-cleanup-v0430.md)/[검증](../evidence/runtime-node-parent-cleanup-v0430-2026-10-08.json).

GPU 참조 없는 node 설치가 GPU graph/creator job 조건 때문에 정리되지 않는 결합을 명시 종료 경로로 분리했다.
동일 S1/CAS/hash chain·원래 PID1/StopUnit/JobRemoved를 재사용하고 exact Known/Exited0/empty FD를 요구한다.
기존 GPU parent cleanup의 member/head/중앙 Owned 전제는 유지하며 새 회계기·가짜 GPU 참조·Unknown 우회는 없다.
진단은 닫힌 product 단계·authority false만 출력하고 Owned abort를 막지 않는다. v429 원인을 소급 확정하지 않는다.
관련 source/새7제품31의존성 prefix 각각372/372·신규44 양쪽 통과·전체11,550은 수집만·예비 실패 별도다.
actual 원래 v429 parent의 job done·새 S1 Unknown false를 기록했고 새 daemon/GPU/정산은0이다.
최신 source632 payload 설치·known UID 임시 Pod 정리, 원문/이력/pin 보존·API350/DB/worker rollout0이다.
다음 actual fresh bootstrap 단계 진단·정식 cgroup/TLS 환경 계약 → 원래 적격 GPU/fence/반환/중앙 정산·멀티노드
→ same P2→P3/RC·최종 전체 회귀다. 첫 배포판 미완료·같은 host 승인은 재질문하지 않는다.
CNI 두 net cap은 이 승인에 포함된 것으로 추정하지 않는다.

## v0.429 이력 — payload-addressed 설치와 실제 node 기동 문제 분리

[설계](runtime-pilot-content-bootstrap-v0429.md)/[검증](../evidence/runtime-pilot-content-bootstrap-v0429-2026-10-08.json).

v4의 제품 payload hash·고정128bit leaf는 버전마다 기존 설치물을 덮어쓰는 결합을 없앤다.
전체 manifest SHA256·원래 tar/native/config/image 검증과 O_EXCL/nofollow/fsync/부분 보존은 유지한다.
hostPID와 cgroup view, host loopback resolver와 Pod network를 구분하고 승인된 조합 안에서 actual 환경을 대조했다.
실제 새 설치/parent/creator/daemon Known 이후 current 거절·CLI exit1·Owned daemon Exited0·새 S1 Unknown false다.
Ready/실제 GPU 수용은 아니다. CNI warning을 원인으로 단정하지 않고 구체 post-Known 원인을 다음에 확정한다.
임시 Pod/정책/private 자격은 known UID로 정리했고 host S1/log/Known parent는 보존했다.
관련 source/새7제품31의존성 prefix 각각401/401·신규26 양쪽 통과·전체11,506은 수집만·예비 진단 별도다.
다음 metadata-only Owned parent/creator 수명과 정식 entrypoint 환경 계약을 같은 S1 엔진으로 처리한다.
GPU claims 없는 cleanup에 가짜 참조를 만들거나 원래 owner를 재시작/채택하지 않는다.
이어 적격 원래 GPU/fence/반환/중앙 정산·멀티노드 → same P2→P3/RC/최종 전체 회귀다.
첫 배포판 미완료·같은 host 승인은 재질문하지 않으며 CNI 두 net cap은 별도 승인과 대조한다.

## v0.428 이력 — node 초기 설치와 user 실행, 생성과 원래 응답 조건 분리

[설계](runtime-gpu-node-bootstrap-v0428.md)/[검증](../evidence/runtime-gpu-node-bootstrap-v0428-2026-10-08.json).

legacy observer 8/10 CREATE가 unrelated node 기동을 막던 결합을 명시 node-bootstrap과 기존 S1 엔진으로 분리했다.
live7/legacy8 Known·새 source/key·새 상태 권위/회계·기존 Unknown/Credit 우회는 없다.
새 unit/daemon 효과는 현재 scope/subject/access를 다시 검사하되 이미 받은 원래 응답과 Owned 조회/정리를 막지 않는다.
이전 bootstrap 허가는 현재 user LWS·source/head/signed custody·중앙/native GPU 권한을 대신하지 않는다.
strict self-review kind/spec·private token FD·opaque identity·불변 이력/CAS와 legacy wire를 유지한다.
관련 source/새7제품31의존성 prefix 각각703/703·신규64 양쪽 통과·전체11,480은 수집만이다.
초기605/636·22실패/9오류를 보존하고 원래8 Popen 종료 뒤 TEST fixture3곳과 경계 검사를 교정해 최종본을 다시 검증했다.
actual host metadata와 최종 새 설치 제품의 실제 TLS/scope는 확인했지만 host/GPU/DB/cluster resource 변경0이다.
다음 같은 승인 pilot의 actual 최초 node 기동·동일 시도 실패/Owned 종료 → 적격 original source/custody·GPU/독립 fence/
반환/정산·멀티노드 → same P2→P3/RC/최종 전체 회귀다. 첫 배포판은 미완료이며 같은 host 승인은 재질문하지 않는다.

## v0.427 이력 — 원래 실행 연결을 명시적 운영 CLI에 통합

[설계](runtime-gpu-host-execution-v0427.md)/[검증](../evidence/runtime-gpu-host-execution-v0427-2026-10-08.json).

수작업 객체 조립을 줄이기 위해 닫힌 execution/startup과 명시 실행 CLI에서 기존 source/service/native/RPC를 연결했다.
기존 metadata CLI는 유지하며 same owner/lease/FD·원문/시도·worker 재시작·Owned cleanup을 보존한다.
source ingest와 현재 운영자 자격을 분리하고 기존 중앙/native/CRI/mount 검사·회계/감사를 재사용한다. 새로운 권위/회계기는 없다.
관련 source/새 offline7제품31의존성 prefix 각각776/776·신규110 양쪽 통과·전체11,416은 수집만이다.
초기771 중770/help1 실패·타입/fixture/편집 진단은 합산하지 않으며 원래 프로세스 종료 뒤 교정본을 다시 검증했다.
실제 scope/subject/node UID·boot/API350는 RO 재확인했고 mutation/host exec/GPU/제품 API/managed DB/rollout0이다.
다음 실제 same pilot 입력/source/S1/custody와 명시 실행 CLI를 연결·수용 → actual GPU/독립 fence/반환/정산·멀티노드 → same P2→P3/RC다.
첫 배포판은 미완료다. 같은 승인 조합은 재질문하지 않고 TEST Known·새 tenant/project로 조건을 대체하지 않는다.

## v0.426 이력 — 기존 source를 새로 만들지 않고 운영 설정에 연결

[설계](runtime-allocation-source-v0426.md)/[검증](../evidence/runtime-allocation-source-v0426-2026-10-08.json).

운영 설정이 기존 AllocationOutbox create 기본값을 이용해 유실 이력을 새로 만들 수 있는 위험을 분리했다.
닫힌 source record를 I/O 전에 검증하고 create=False로 원래 등록/키/pin/session/SQLite/transport를 재사용한다.
schema/scope/ACK 수리·새 source/key/journal/회계 없이 같은 native head/signed bootstrap/기존 publisher로 연결한다.
기존 connection cap은 재열기 때 사라지는 것을 probe로 확인·교정했으며 원문/DB 바이트는 그대로다.
관련 source/새 offline7제품31의존성 prefix 각각418/418·신규62 양쪽 통과·전체11,306은 수집만이다.
예비 오류와 초기 양쪽417·cap probe 실패를 최종 수에 합산하지 않는다. 실제 접촉/rollout/Unknown 변경0이다.
다음 이 source loader·original admission/S1·signed first/restore custody·late mount/mapping·same CNI를
전체 공식 설정과 기존 sandbox/GPU service·원래 Sandbox→Create→Start RPC로 묶는다. GPU CLI는 metadata-only다.
이어 actual GPU/독립 fence/반환/정산·멀티노드 → same P2→P3/RC다. 첫 배포판은 미완료다.
동일 host 조합의 승인은 다시 묻지 않으며 fixture Known·새 tenant/project로 조건을 대체하지 않는다.

## v0.425 이력 — 원래 sandbox CNI에서 GPU namespace 입력을 공급

[설계](runtime-gpu-host-network-v0425.md)/[검증](../evidence/runtime-gpu-host-network-v0425-2026-10-08.json).

CID 이전에 아직 없는 namespace path 대신 기존 OriginalSandboxCNI를 선언한다.
같은 assembly의 accepted application graph와 원래 sandbox/CNI의 CID/Pod/store hash·held FD/pin/current를 연결한다.
incoming OCI를 승인 근거로 사용하거나 새 CNI/권위/회계기를 만들지 않는다. 기존 static 입력과 signed Owned 복구는 유지한다.
source/새 offline7제품31의존성 prefix 각각382/382·신규20 양쪽 통과·전체11,244는 수집만이다.
예비 TEST setup 오류·타입 지적을 보존했다. 이번 실제 접촉/rollout/Unknown 변경0이다.
다음 original source/S1·signed custody와 독립 승인된 late mount/mapping·same CNI의 공식 startup 공급 →
actual GPU/반환/정산·멀티노드 → same P2→P3/RC다. GPU CLI·첫 배포판은 여전히 미완료다.
같은 host 승인 조합은 재질문하지 않으며 fixture Known·새 tenant/project로 조건을 대체하지 않는다.

## v0.424 이력 — 원래 shim 수신 시점에 최종 OCI hash를 확정

[설계](runtime-gpu-host-oci-v0424.md)/[검증](../evidence/runtime-gpu-host-oci-v0424-2026-10-08.json).

CID/OCI 이전의 운영 설정에 최종 raw hash를 요구하는 순환 의존을 제거했다.
정확한 원래 managed GPU creation/plan lease에서 동일 descriptor의 hash를 확정한다.
명시 expected hash는 그대로 비교하며 기존 의미적 승인·권한/current·active RPC plan bind/head/first claim/signed custody는 유지한다.
raw mount/netns 자동 승인·새 source/key/journal/회계기는 없다. 경쟁/교체/응답 유실은 원래 시도와 bytes를 보존한다.
source/새 offline7제품31의존성 prefix 각각341/341·신규21 양쪽 통과·전체11,224는 수집만이다.
예비 plan 실패는 TEST 입력과 active RPC 계약을 바로잡았고 제품 gate는 낮추지 않았다. 실제 접촉/rollout/Unknown 변경0이다.
다음 original source/S1·signed custody와 독립 승인된 late mount/netns/mapping의 공식 startup 공급 →
CNI/native OS·actual GPU/반환/정산·멀티노드 → same P2→P3/RC다. GPU CLI·첫 배포판은 여전히 미완료다.
같은 host 승인 조합은 재질문하지 않으며 fixture Known·새 tenant/project로 조건을 대체하지 않는다.

## v0.423 이력 — 원래 source 정책과 최종 head의 순환 의존 제거

[설계](runtime-gpu-host-head-v0423.md)/[검증](../evidence/runtime-gpu-host-head-v0423-2026-10-08.json).

CID/spec 이전에는 기존 outbox/transport·registration/session/max_age/clock만 선언한다.
같은 원래 handoff가 최종 OCI를 제공한 뒤 기존 reader/claim/signed custody로 연결한다. fixture의 사전 final bundle에 의존하지 않는다.
새 상태 권위/회계·source/키/대체 journal을 만들지 않으며 두 정책은 자동 선택/fallback하지 않고 거절한다.
현재 host/scope/origin·원래 시도와 bytes 보존·raw/ACK/head·signed restore 정책은 유지한다.
source/새 offline7제품31의존성 prefix 각각468/468·신규32 양쪽 통과·전체11,203은 수집만이다.
예비/정적/helper 실패·UUID parameter3개 raw ID 차이를 보존한다. 실제 접촉/rollout/Unknown 변경0이다.
다음 original source/S1·signed custody의 공식 startup 공급 → CNI/native OS·actual GPU/반환/정산·멀티노드 → same P2→P3/RC다.
GPU startup CLI·첫 배포판은 미완료다. 같은 승인 조합은 재질문하지 않으며 fixture Known이나 새 tenant/project로 대체하지 않는다.

## v0.422 이력 — 원래 enrollment에서 pre-native 현재성을 연결

[설계](runtime-gpu-host-metadata-v0422.md)/[검증](../evidence/runtime-gpu-host-metadata-v0422-2026-10-08.json).

원래 service/plan/lease/receipt에 기존 중앙 준비 조회·actual Pod graph를 연결해 metadata callback 의존을 줄인다.
constructor 전 graph 조회와 실제 enrollment 소비를 분리하되 현재 권한/ownership은 매번 다시 검증한다.
중앙/Pod I/O 전후 original host 검사는 유지하고 같은 검사의 중복 poll을 줄였다. 초기 positive cache/fallback은 없다.
metadata는 allocation/source/deadline false·launch gate fenced이며 실제 native/fence/반환/정산 권위가 아니다.
관련 source/새 offline7제품31의존성 prefix 각각504/504·신규27 양쪽 통과·전체11,171는 수집만이다.
예비/첫 회귀 fixture 실패·중간 source manifest 차이·setup 오류를 보존하고 최종 green에 합산하지 않는다.
이번 actual 접촉/rollout/Unknown 변경0이며 같은 승인 조합을 다시 묻지 않았다.
다음 동일 original source/session final-target head·signed custody의 운영 설정 연결 → CNI/native OS·actual GPU/반환/정산·멀티노드 → same P2→P3/RC다.
CLI 자동 GPU service·첫 배포판은 미완료다. fixture Known이나 새 tenant/project로 이 조건을 대체하지 않는다.

## v0.421 이력 — 동일 GPU member의 운영 수명 주기 연결

[설계](runtime-gpu-host-service-v0421.md)/[검증](../evidence/runtime-gpu-host-service-v0421-2026-10-08.json).

기존 concrete assembly를 네 원래 listener·enrollment CAS·actual local 준비 확인·worker drain/재시작에 묶었다.
별도 실행기/회계기/lease/source grant를 만들지 않고 기존 runtime/creator/member/source를 재사용한다.
첫 I/O 전에 서비스/시도를 고정하며 부분 실패는 원래 FD/이력을 보존하고 재설치·rebind하지 않는다.
metadata close와 signed Owned cleanup의 조건을 분리하되 close/ACK를 물리 반환이나 Credit 해제로 삼지 않는다.
source/새 offline7제품31의존성 prefix 각각573/573·신규19 양쪽 통과·전체11,144는 수집만이다.
이번 actual 접촉/rollout/Unknown 변경0이며 같은 승인 조합을 다시 묻지 않았다.
다음 original source/admission/S1·signed custody의 공식 설치/startup 연결 → actual GPU/반환/중앙 비영 정산·멀티노드 → same P2→P3/RC다.
startup CLI 자동 GPU service·첫 배포판은 여전히 미완료다. fixture Known이나 새 tenant/project로 이 조건을 대체하지 않는다.

## v0.420 이력 — 등록/실행 조건 분리와 원래 입력 identity 보완

[설계](runtime-gpu-host-input-identity-v0420.md)/[검증](../evidence/runtime-gpu-host-input-identity-v0420-2026-10-08.json).

관측 source 등록 API 자체의 admin/project/CAS와 current user LWS binding/member 준비를 구분했다.
legacy node 초기 metadata를 새 사용자 실행/first-restore custody로 승격하거나 live7을 legacy8로 복제하지 않는다.
실제 현재 scope·같은 project LWS0·원래 trial/구형 S1·두 host source/custody metadata를 RO 확인했다.
같은 승인 조합은 재요청하지 않았고 추가 객체/source/key/journal/회계·host/cluster mutation0이다.
callback 조립 입력을 일반 equality가 아닌 exact type·opaque original identity/reference retention으로 고정한다.
수정 전9중8실패·최종 source/새7제품31의존성 prefix 각각346/346·신규14 양쪽 통과·전체11,125는 수집만이다.
v419 최초 pre-builder 거절은12회 미재현·원인 미확정이며 이번 별도 결함으로 원인 해결을 주장하지 않는다.
다음 actual 설치 입력/source/admission/S1/custody·builder/service → GPU/반환/기존 중앙 비영 정산·멀티노드 → same P2→P3/RC다.
첫 배포판은 미완료이며 완료한 파일 설치·예약 거절만 반복하거나 보호 조건을 낮추지 않는다.

## v0.419 이력 — callback 의존을 기존 concrete 조립으로 연결

[설계](runtime-gpu-host-assembly-v0419.md)/[검증](../evidence/runtime-gpu-host-assembly-v0419-2026-10-08.json).

별도 accountant/권위/키/journal 없이 기존 host builder에 원래 listener·중앙 member 준비·graph/endpoint/member/source를 조립한다.
아직 없는 bundle leaf/OCI를 사전 metadata 조건으로 올리지 않으며 최초 intent는 중앙 I/O 전에 분리·검증한다.
같은 lease loss/COMPLETE host·시도 소비·부분 보존·owner 재시작/불변 record를 유지한다.
최종 source/새7제품31의존성 prefix 각각332/332·신규24 양쪽 통과·전체11,111은 수집만이다.
예비·첫 pre-builder 거절 원인 미확정·최소 prefix/driver 실패를 보존하며 green으로 삭제/원인 해결 승격하지 않는다.
actual 접촉0이고 파일 설치나 기존 Unknown 거절을 반복하지 않았다. 같은 승인 host 조합은 재요청하지 않는다.
다음 actual 적격 same LWS/source/S1·signed custody/설치 연결 → GPU/전체 반환/기존 중앙 비영 정산·멀티노드 → same P2→P3/RC다.
startup 자동 service·actual GPU·첫 배포판은 미완료며 선택 기능을 추가하지 않는다.

## v0.418 이력 — 원래 운영 입력 연결과 실제 tenant guard를 분리

[설계](runtime-gpu-host-startup-v0418.md)/[검증](../evidence/runtime-gpu-host-startup-v0418-2026-10-07.json).

기존 runtime typed API의 private pin을 운영 startup v2에 전달한다. 잘못된 pin/schema는 S1 쓰기 전에 거절하되,
inspect/recorded cleanup은 mount 소실을 새 admission 조건으로 삼지 않는다. v1 wire·기존 journal/회계는 유지한다.
관련 source/새 설치본 각각475/475·신규30 양쪽 통과·전체11,087은 수집만이다.
actual 같은 tenant/project에서 CreditExposureUncertain preflight/예약 거절·예약 없는 자신의 Draft 중지/멱등 재생을 확인했다.
기존 Unknown과5 GET은 그대로이며 권한 확대·새 tenant/project로 이를 우회하지 않는다.
actual 두 original pin의 RO 검사도 파일/권위/daemon/GPU 수용으로 올리지 않는다. 완료된 offline 설치/ACK를 반복하지 않는다.
다음 same 실제 source/S1/current/first-restore custody·builder → actual GPU/반환/기존 중앙 비영 정산·멀티노드 → same P2→P3/RC다.
같은 승인 조합은 재요청하지 않으며 선택 기능 없이 첫 배포판 미완료 조건에 집중한다.

## v0.417 이력 — ARM 조건을 실제 완료하고 다음 기동 연결로 집중

[설계](runtime-pilot-arm-install-v0417.md)/[검증](../evidence/runtime-pilot-arm-install-v0417-2026-10-07.json).

별도 installer/회계기/새 key/journal 없이 기존 preparer/stdlib installer로 Spark 완전 offline 설치를 수용했다.
동일 제품 소스의7wheel·ARM31dependency/uv/image/native를 사용했고 Pod 정리 뒤44SHA/625payload/inode를 대조했다.
기존 workstation 설치/실패·두 private mount·Unknown은 보존한다. source/script/test 변경0·pytest 실행0이다.
ARM 설치 미완료 조건은 닫고 다시 설치/rollout을 반복하지 않는다. 다음은 두 설치의 same 중앙 LWS/source/S1·
original custody/CNI/native OS/pin builder startup/stop/recovery와 실제 GPU 집행/반환/중앙 정산·멀티노드다.
같은 actual P2 → P3/RC·최종 회귀 전 첫 배포판은 미완료다. version/help/파일 receipt를 실행/정산 권위로 만들지 않는다.
같은 승인 조합은 재질문하지 않으며 새 선택 기능으로 완료 시점을 늘리지 않는다.

## v0.416 이력 — 입력 선검사·이전 출력 보존·실제 최신 offline 설치

[설계](runtime-pilot-fresh-install-v0416.md)/[검증](../evidence/runtime-pilot-fresh-install-v0416-2026-10-07.json).

기존 preparer/stdlib installer와 offline probes를 재사용하고 prefix/config/listener 정책을 공유했다.
도움말에서 build-only packaging을 가져오지 않고 입력 경로는 명시적으로 열거한다.
첫 actual `python3` symlink 거절을 보존하고 regular interpreter/host architecture를 출력 소비 전에 검사한다.
v1/v2 wire/경로를 보존하면서 v3는 별도 고정 ready 출력만 허용한다. 부분 채택/Unknown 재효과·새 key/journal/회계는 없다.
실제 workstation 최신7wheel/31dependency/625payload/27entrypoint 설치와 Pod 정리 뒤 동일44SHA/inode를 수용했다.
관련 source/새 설치본 각각382/382·신규33 양쪽 통과·전체11,057은 수집만이다. 예비/실패는 최종 통과 수에 합산하지 않는다.
다음 official same 중앙 LWS/source/S1·원래 signed custody/CNI/native OS/pin builder startup·ARM offline 설치,
actual GPU/owner 소실/전체 반환/기존 중앙 비영 정산·멀티노드 → 같은 P2 → P3/RC다.
파일 설치·Pod 소실은 GPU 권위가 아니다. 첫 배포판은 미완료이며 같은 승인 조합/선택 기능으로 종료 조건을 늘리지 않는다.

## v0.415 이력 — 짧은 전송과 별도 출력으로 실제 설치 실패를 분리

[설계](runtime-link-mount-stdin-v0415.md)/[검증](../evidence/runtime-link-mount-stdin-v0415-2026-10-07.json).

v1 경로/원문과 v414 Unknown을 보존하면서 고정 v2 출력에만 새로운 환경 mount를 설치했다.
짧은 URI1,500bytes와 bounded pinned source/input stdin으로 actual Spark install/check·installer 소실 뒤 original mount3484를 수용했다.
새 key/journal/schema/회계·GPU 권위는 없다. profile/point/current 검사를 유지하고 -O에서도 전송 검사를 생략하지 않는다.
관련 source/새 설치본 각각325/325·신규18/mount 전체68 양쪽 통과·전체11,024는 수집만이다.
다음 official source/S1/최신 actual runtime/capsule/pin builder → 실제 GPU/owner 소실/전체 반환/기존 중앙 비영 정산·멀티노드 → 같은 P2 → P3/RC다.
같은 승인 범위는 재요청하지 않는다. 실제 GPU·첫 배포판은 미완료이며 선택 기능은 추가하지 않는다.

## v0.414 이력 — root PID1 숫자 경계 정정과 전송 실패 보존

[설계](runtime-link-mount-arm-v0414.md)/[검증](../evidence/runtime-link-mount-arm-v0414-2026-10-07.json).

기존 root PID1 계약의 birth0을 mount에도 적용하고 다른 held/current/namespace 조건은 유지했다.
관련 source/새 설치본 각각307/307·신규6/mount 전체50 양쪽 통과·전체11,006은 수집만이다.
실제 Spark parent는 생성됐으나 긴 exec URI의 HTTP414/Unknown을 보존하고 same 출력은 재시도하지 않았다.
다음은 짧은 exec/STDIN·별도 새 exclusive mount 출력의 actual 수용이다. 새 source 권위/회계기·Unknown 해제를 만들지 않는다.
같은 승인 조합은 재요청하지 않으며 실제 GPU/정산·P2→P3/RC·첫 배포판은 미완료다.

## v0.413 이력 — 생성 Ready를 원래 초기 설치 객체의 정리 조건에서 분리

[설계](runtime-gpu-installation-cleanup-v0413.md)/[검증](../evidence/runtime-gpu-installation-cleanup-v0413-2026-10-07.json).

Known pin/link·Known creator·원래 모든 raw/heads·현재 모든 중앙 Owned를 기존 S1 parent/root 제어에 연결한다.
새 current/native 양성·Program/Ready 보충·Unknown 재효과·새 회계기는 없다. 느린 IO 뒤 모든 원문을 대조한다.
고정 소스·새 설치본 각각 관련1,039/1,039·신규18 양쪽 통과·전체11,000은 수집만이다. 예비 TEST 입력 실패도 보존한다.
actual RO/FD census는 권위가 아니다. Spark의 실제 root PID1 birth0과 mount의 양수 조건 불일치를 host 효과 전에 확인했다.
승인된 host 조합의 server dry-run은 통과했으며 다음에는 기존 PID1 계약에 맞는 숫자 경계 정정과 실제 Spark 설치를 수행한다.
같은 승인 범위를 다시 묻거나 선택 기능을 추가하지 않는다. 실제 GPU 반환/중앙 정산·actual P2→P3/RC·첫 배포판은 미완료다.

## v0.412 이력 — 실제 host mount 수용과 GPU 권위를 분리

[설계](runtime-link-mount-v0412.md)/[검증](../evidence/runtime-link-mount-v0412-2026-10-07.json).

승인된 세 capability로 새 전용 host bpffs/private0700을 실제 설치하고 installer Pod 소실 뒤 원래 inode를 대조했다.
사전 namespace 진입/원복 probe와 exclusive 새 경로를 쓰며 기존 capsule/shared bpffs·새 key/journal/회계기는 건드리지 않는다.
첫 설정의 SYS_CHROOT 누락·exit1/Unknown/부분 경로를 보존했고 다른 새 출력에서만 진행했다.
설치 receipt는 GPU allocation/fence/물리 반환/정산 권위가 아니다. 기존 runtime builder/원래 signed custody와
현재 모든 중앙 Owned·S1/CAS를 재사용한다. Unknown 경로/과거 원문을 채택·보충하지 않는다.
고정 소스·새 설치본 각각 관련301/301 통과·신규44 양쪽 통과·전체10,982는 수집만이다.
첫 source297/301/TEST PID1 접근4실패·예비·과거 미확정 부채도 보존한다.
다음 초기 Known pin 제어·actual builder/owner/GPU/전체 반환/중앙 비영 정산·Spark/멀티노드 → 같은 P2 → P3/RC다.
같은 승인 조합은 재요청하지 않는다. 첫 팀 배포판은 미완료이며 선택 기능을 추가하지 않는다.

## v0.411 이력 — 신규 실행의 부모 조건을 owner 소실 뒤 root 정리 복구에서 분리

[설계](runtime-gpu-root-recovery-v0411.md)/[검증](../evidence/runtime-gpu-root-recovery-v0411-2026-10-07.json).

기존 bootstrap/journal/flock·현재 모든 중앙 Owned·원래 pin·S1을 재사용한다. 사라진 parent는 다시 열지 않는다.
trusted cleanup mode는 모든 native/State 양성을 거부하고 기존 exact root detach만 허용한다.
느린 OBJ_GET 전후 전체 raw/actor/권한을 대조한다. Known parent·fixed member heads 조건을 낮추지 않는다.
root Unknown을 새 controller에서 재허용하지 않는다. 새 상태 권위/store/key/회계기는 없다.
고정 소스·새 설치본 각각 관련977/977 통과·신규11 양쪽 통과다. 전체10,938은 수집만이다.
예비 TEST import/빈 borrower record 기대값 실패와 XML·과거 미확정 부채는 별도 보존한다.
더 이른 Known pin/Program·Ready 소실 단계는 별도로 연결하며 기존 signed proof를 제거·보충하지 않는다.
다음 승인된 지속 mount/실제 owner·GPU 검증 → actual P1 → 같은 P2 → P3/RC·최종 회귀다.
같은 승인 범위는 다시 묻지 않으며 첫 배포판은 미완료다.

## v0.410 이력 — 부모 생존 조건과 같은 원래 세션의 root 정리 제어를 분리

[설계](runtime-gpu-root-detach-v0410.md)/[검증](../evidence/runtime-gpu-root-detach-v0410-2026-10-07.json).

기존 전체 Owned·signed 원문·S1 CAS를 재사용하고 parent Known 뒤 같은 원래 FD만 해제한다.
이미 소실된 parent를 신규 실행과 같은 조건으로 재열지 않는다. root 제어가 native 재실행/provider를 재허용하지 않는다.
지속 pin 목적지는 runtime 최초 입력이며 아직 없는 final target은 실제 member binding 뒤에만 계산한다.
새 회계기/store/key/schema·Unknown 재효과/physical return 승격은 없다. 결과 bool CAS도 canonical JSON으로 대조한다.
고정 소스·새 설치본 각각 관련966/966 통과·신규40 양쪽 통과다. 전체10,927은 수집만이다.
첫966 실행/964통과·구형 TEST mock2실패와 모든 예비 원문을 별도 보존한다.
다음은 whole-owner 소실의 control-only 복구/Unknown Program·Ready 조건 분리와 실제 승인 mount provisioning이다.
이어 actual P1 → 같은 P2 → P3/RC·최종 전체 회귀이며 첫 배포판은 미완료다. 동일 승인 조합을 다시 묻지 않는다.

## v0.409 이력 — 생성 Ready와 원래 Known 객체의 제어 복구를 분리

[설계](runtime-gpu-pinned-link-v0409.md)/[검증](../evidence/runtime-gpu-pinned-link-v0409-2026-10-07.json).

같은 기존 journal의 original pin intent/Known receipt를 쓰고 새 store/key/schema/회계기를 만들지 않는다.
Known pin 뒤 Program/Ready 유실은 정확한 원래 inode를 제어용으로만 재열며 Program/Ready를 보충하지 않는다.
이는 생성 수용을 낮추지 않고 원래 객체의 정리 가능성을 분리하는 수정이다. 경로만 있으면 계속 Unknown이다.
full current 중앙 Owned/S1 제어는 이 포트가 대체하지 않으며 아직 연결해야 한다.
실제 host mount 수명과 private directory를 고정하고 승인된 platform-parent 범위에만 provisioning을 연결한다.
같은 승인 조합을 반복 요청하거나 실제 지원을 문서·TEST 양성으로 대신하지 않는다.
관련 source·새 설치본 각각758/758 통과, 전체10,887은 수집만이다. 첫 실패/불완전 실행도 보존한다.
legacy graph JUnit 없는 종료는 원인 미확정이며 진단 dump300초 조정은 제품 제한·시험 단언 완화가 아니다.
다음 전체 Owned/S1 detach/운영 builder → actual P1 → 같은 actual P2 → P3/RC·최종 회귀를 유지한다.

## v0.408 root 정리를 mode 조회가 아닌 original link 객체로 연결

[설계](runtime-gpu-original-link-v0408.md)/[검증](../evidence/runtime-gpu-original-link-v0408-2026-10-07.json).

새 typed native port와 원래 installer/journal·현재 custody를 재사용하고 legacy 소급 변환·새 상태 권위/회계기를 만들지 않는다.
같은 FD가 남은 worker context 재시작과 whole-owner 소실을 구분한다. FD 없는 restore를 legacy 양성으로 낮추지 않는다.
whole-owner 내구 custody·현재 전체 중앙 Owned/S1 detach 제어·운영 builder 연결은 다음 필수 구현이다.
이번은 root 정리 선행 bundle이며 실제 GPU/전체 반환/중앙 정산이 아니다. 기본 배포 경로도 아직 legacy다.
같은 host 승인 조합을 반복 요청하거나 선택 UI/부가 기능을 추가하지 않는다. actual P1→같은 P2→P3/RC를 유지한다.

## v0.407 기존 앱 정리와 parent 제어를 물리 반환에서 분리

[설계](runtime-gpu-app-parent-cleanup-v0407.md)/[검증](../evidence/runtime-gpu-app-parent-cleanup-v0407-2026-10-07.json).

원래 intent가 없는 member의 효과를 보충하지 않고 전체 app의 원래 device/native/unit Receipt만 확인한다.
원래 전체 flocks/borrower→root leases·현재 중앙 Owned·기존 installer와 S1 CAS를 재사용한다.
whole actor restart의 Unknown은 unit 부재로 복구하지 않으며 과거 Known job 조회는 current provider가 아니다.
parent 종료 뒤에는 사라진 parent를 다시 열거나 신규 allocation 양성을 만들지 않는 control-only 기록을 쓴다.
worker의 원래 SQLite thread 경계 문제는 같은 pin의 기존 파일/자신의 연결로 보정하고 새 store/schema를 만들지 않는다.
root detach의 attachment-mode 경쟁은 지원 커널/소유 경계를 실제 검증할 필수 조건이며 query만으로 해결했다고 하지 않는다.
같은 승인 host 조합을 다시 묻거나 선택 기능을 추가하지 않는다. 실제 GPU/전체 반환/중앙 정산 → 같은 P2 → P3/RC가 남는다.

## v0.406 같은 original graph·기존 Owned 경로 재사용

[설계](runtime-gpu-owned-graph-v0406.md)/[검증](../evidence/runtime-gpu-owned-graph-v0406-2026-10-07.json).

새 복구 store/회계기·creator·tag 발견 없이 기존 closed S1 전체 목록과 original signed journals를 연결한다.
root 이력을 borrower에 복제하지 않고 원래 root lease 아래 읽기 참조한다. 모든 member의 기존 중앙 Owned mask와
native/device/deadline 멱등 경로를 사용한다. graph-wide mutex 대신 borrower→root lease 순서를 유지한다.
원문 누락은 계속 거절하되 OS path 오류를 안전한 기존 거절로 정규화한다. 제품 권한 조건은 완화하지 않는다.
이 단계는 모든 member의 Owned 단계 복구이며 parent/root/전체 물리 반환·정산은 아니다.
다음 전체 original app prerequisite·parent/root 정리 → actual P1 → 같은 P2 → P3/RC·최종 회귀다.
같은 승인 반복·선택 기능·TEST 실제 수용 승격으로 필수 완료를 미루지 않는다.

## v0.405 process-local 목록을 기존 내구 이력의 exact 참조로 대체

[설계](runtime-gpu-host-references-v0405.md)/[검증](../evidence/runtime-gpu-host-references-v0405-2026-10-07.json).

최초 GPU 효과 전 기존 S1 events에 전체 original member/root bootstrap 참조를 보존한다.
새 회계기/store/table/key·디렉터리 발견·이름/tag matching·creator 교체는 없다.
worker의 같은 파일 rw connection과 BEGIN IMMEDIATE로 참조 경쟁·exact inventory closure CAS를 직렬화한다.
bootstrap의 핀 재구성만으로 native root 현재성이 검증되지 않는 누락도 최초 효과 전 검사로 보정한다.
closed 이력은 신규 admission만 막으며 물리 반환/fence/정산 권위는 아니다. Unknown과 원문은 유지한다.
이 단계는 공유 graph 복구의 내구 inventory 선행 부분이다. 다음은 같은 원래 signed root journal·
현재 중앙 Owned 권한으로 공유 member/app·parent/root 정리를 연결하는 필수 구현이다.
이어 actual P1 GPU/전체 반환/적격 중앙 정산/멀티노드 → 같은 actual P2 → P3/RC·최종 회귀다.
승인 부족으로 같은 host 조합을 반복 요청하거나 TEST 통과를 실제 GPU 수용으로 승격하지 않는다.

## v0.404 metadata 준비와 최초 native 현재성의 입력 시점 분리

[설계](runtime-gpu-host-inputs-v0404.md)/[검증](../evidence/runtime-gpu-host-inputs-v0404-2026-10-07.json).

zero-spec enrollment에서 아직 없는 final spec/shim을 요구하거나 metadata 양성으로 native 권한을 대신하지 않는다.
설치 입력은 member 구성 전에 선언하고, accepted handoff 뒤 최초 node 전에 기존 concrete reader로 검증한다.
pinned map 사후 변경·양성 callback·새 권위/store/회계기 없이 현재 권한·CAS/원자 회계·Unknown을 유지한다.
승인 부족이 아니라 필수 운영 입력 연결 누락을 보정했다. 같은 host 승인 조합은 재요청하지 않는다.
다음 내구 전체 original member/root reference·공유 graph → actual P1 → 동일 actual P2 → P3/RC·최종 회귀다.
RO pilot/FD 표본과 TEST host/kernel·로컬 회계 여정을 분리한다. 첫 배포판은 미완료다.

## v0.403 승인 조건을 늘리지 않고 실제 unit write 누락 연결

[설계](systemd-deadline-private-v0403.md)/[검증](../evidence/systemd-deadline-private-v0403-2026-10-07.json).

원래 private PID1 stream과 기존 installer/journal의 닫힌 plan write·original invocation stop을 연결했다.
별도 callback/상태 권위/회계기/키/store·범용 argv·새 bus·Unknown 재시도는 없다.
최초 설치와 Owned 정리를 분리하며 accepted job과 실제 done/readback을 구분한다.
첫 TEST 통과가 Timer.Unit 쓰기의 실제 API 수용을 증명하지 못함을 원문 검토로 발견하고 보정했다.
원래 모든 Popen 종료 뒤 새 source/설치본을 검증하고 첫 원문·manifest/JUnit을 별도 보존한다.
다음 운영 builder concrete 입력·내구 original 공유 graph → actual P1 GPU/전체 반환/기존 중앙 정산·멀티노드 →
동일 actual P2 → P3/RC·최종 전체 회귀다. 같은 승인 반복·선택 기능·TEST 수용 승격으로 종료를 미루지 않는다.

## v0.402 owner 소실 뒤 원래 member의 정리와 실제 write 누락 구분

[설계](runtime-gpu-owned-v0402.md)/[검증](../evidence/runtime-gpu-owned-v0402-2026-10-07.json).

원래 creator/shim 생존과 Owned 정리를 분리하고 같은 signed root 프로그램/inode·현재 중앙 권한·기존 native/device 경로를 연결했다.
새 creator/권위/store/회계기·Unknown 재시도는 없다. 닫힌 복구 mode는 신규 실행과 미지원 unit 효과를 dispatch 전 차단한다.
기존 실제 private manager의 deadline unit write가 없고 TEST가 OS write를 대체한다는 점을 확인했다.
이를 더 엄격한 승인 부족으로 해석하지 않는다. 실제 unit write 연결은 필수 구현이며 동일 승인 반복 없이 진행한다.
현재 경로는 root 설치 이력을 보존한 member만 지원한다. 전체 member/root reference와 공유 parent/root 정리는 남았다.
다음 실제 private PID1 unit write·운영 builder 입력·내구 전체 graph → actual P1 GPU/전체 반환/적격 중앙 정산·멀티노드 →
동일 actual P2 → P3/RC·최종 전체 회귀다. 선택 기능/TEST 실제 수용 승격으로 종료를 미루지 않는다.

## v0.401 기존 GPU 중앙 mask를 운영 복구 adapter에 재사용 이력

[설계](runtime-gpu-cri-recovery-v0401.md)/[검증](../evidence/runtime-gpu-cri-recovery-v0401-2026-10-07.json).

누락된 명시적 중앙 입력과 중복 wrapping을 같은 bootstrap/reader로 보정한다. 새 provider/권위/회계기를 만들지 않는다.
manager/bind I/O 뒤 원래 signed origin과 대조하고, 초기 중앙 I/O에서 바뀐 정책을 새 정상값으로 채택하지 않는다.
기존 current/CAS/Unknown/원장·Credit 경계를 유지한다. 같은 owner의 CRI 복원은 전체 owner 소실 후 정리가 아니다.
최종 소스/설치본/실제 read-only pilot 대조의 검증 수준과 최초 TEST CID 실패는 연결된 자료를 따른다.
기존 TEST peer 일부의 repo transport import와 제품 service 주 interpreter의 새 wheel provenance를 구분한다.
다음 전체 original owner/Owned graph·trusted 운영 builder → actual GPU 집행/전체 반환/적격 중앙 정산·멀티노드 →
동일 actual P2 → P3/RC·최종 전체 회귀다. 동일 승인 반복·선택 기능·fixture 수용 승격으로 종료를 미루지 않는다.

## v0.400 concrete GPU current의 최초 연결과 남은 원래 graph 복구

[설계](runtime-gpu-current-v0400.md)/[검증](../evidence/runtime-gpu-current-v0400-2026-10-07.json).

원래 runtime/lease/manager·signed bootstrap/journal과 중앙 origin/head를 재사용하는 concrete GPU current를 연결했다.
allocation/driver-FD는 기존 issuer만 담당한다. 별도 observer/권위/DB/키/회계기나 CPU authority fallback은 없다.
느린 I/O 뒤 current와 origin을 재검사하며 Owned reader의 fresh admission 조건과 정리 검증을 분리했다.
현재 권한·CAS·원래 이력/Unknown·중앙 회계 유지다. 같은 metadata 복원은 전체 owner/Owned 복구가 아니다.
관련26파일 source942/942·새 wheel-only942/942·추가35건 양쪽 통과다. 전체10,548은 수집만이다.
새 /tmp PG offline 재시작6/dump restore·정적/보호 통과·이번 actual/보존35DB 접촉0이다.
first source940통과/2실패에서 head 오류 계약은 보정했고 creator/finish 실패 원인은 미확정으로 보존한다.
다음 전체 original owner/Owned graph와 trusted 운영 builder 입력 적용 → actual P1 집행/전체 반환/적격 중앙 정산·멀티노드 →
동일 actual P2 → P3/RC·최종 전체 회귀다. 같은 승인 반복·선택 기능·fixture 수용 승격으로 종료를 미루지 않는다.

## v0.399 필수 GPU deadline producer와 남은 운영 연결

[설계](runtime-gpu-deadline-kernel-v0399.md)/[검증](../evidence/runtime-gpu-deadline-kernel-v0399-2026-10-07.json).

기존 signed dispatch journal/OS installer/pidfd·cgroup mechanics에 원래 GPU deadline producer를 연결했다.
별도 observer/권위/회계기를 만들거나 CPU/fixture 양성으로 GPU current를 대체하지 않는다.
최초 효과 전 trusted 원래 host/runtime/shim과 같은 private stream을 확인하며 과거 unmarked 이력을 승격하지 않는다.
현재 권한·CAS·원래 handles/Unknown·중앙 회계는 유지한다. metadata 복원은 전체 owner 복구가 아니다.
같은 관련21파일 source732/732·새 wheel-only732/732·추가32건 양쪽 통과다. 전체10,513은 수집만이다.
새 /tmp PG offline 재시작6/dump restore·정적/보호 검사 통과다. 이번 actual/보존35DB 접촉0이다.
다음 concrete GPU native-current/source/deadline·기존 issuer driver-FD 연결과 전체 owner/Owned 복구다.
이후 actual P1 집행/전체 반환/적격 중앙 정산·멀티노드 → 동일 actual P2 → P3/RC·최종 전체 회귀다.
과거 미확정 실패는 보존한다. 같은 승인 반복·진단 부가 기능·fixture 수용 승격으로 필수 완료를 미루지 않는다.

## v0.398 원래 경로의 최초 실패 관측과 다음 필수 구현

[설계](runtime-source-diagnostic-v0398.md)/[검증](../evidence/runtime-source-diagnostic-v0398-2026-10-07.json).

별도 observer/권위/DB/회계기 대신 기존 source owner의 최초 실패를 제한된 로컬 snapshot으로 보존한다.
원문 오류/비밀을 내보내지 않고 permission/fence/물리 반환/정산 판단에 사용하지 않는다.
현재 권한·CAS·기존 제한·원래 자원/Unknown·중앙 회계는 유지한다.
관련11파일 source287/287·새 wheel-only287/287·추가31건 양쪽 통과다. 전체10,481은 수집만이다.
이전 실패는 미재현·원인 미확정으로 보존하며 새 통과가 과거 실패 해결을 뜻하지 않는다.
다음은 반복 진단 부가 기능이 아니라 운영 native-current/driver-FD와 전체 owner/Owned 복구다.
이어 actual P1 GPU/적격 중앙 정산·멀티노드 → 동일 actual P2 → P3/고정 RC·전체 회귀로 종료한다.
같은 승인 반복/Unknown 우회/TEST의 actual 승격/선택 범위 확대는 하지 않는다.

## v0.397 시작과 검증 완료를 기존 신호로 구분

[설계](runtime-accept-readiness-v0397.md)/[검증](../evidence/runtime-accept-readiness-v0397-2026-10-07.json).

running lock 뒤 최초 검증이 끝나기 전에 member 준비 검사를 하는 경합을 재현하고,
다섯 시작 경로를 이미 있는 accept_ready 신호에 연결했다. 새 단계/권위/DB/회계기 없이 기존 5초 제한을 유지한다.
관련 source 18파일472건 통과다. 과거 종료 실패의 원인은 미확정이며 원문을 보존한다.
새 시작 경합의 증명과 과거 종료 원인 추정을 구분하고 예비/반복/설치 수를 합산하지 않는다.
설치본186건은185통과/1실패로 전체 수용되지 않았다. 단일 진단 통과로 source publication 거절을 덮지 않는다.
다음은 설치본 publication 거절의 단계 진단·보정 → 운영 native-current/driver-FD·전체 owner/Owned 복구 → 실제 GPU/적격 중앙 정산·멀티노드 → 동일 P2 → P3/RC다.
동일 승인 반복·fixture의 실제 GPU 수용 승격·선택 기능 추가 없이 첫 배포판 필수 순서를 유지한다.

## v0.396 운영 member 공급의 단일 원래 경로

[설계](runtime-gpu-host-member-v0396.md)/[검증](../evidence/runtime-gpu-host-member-v0396-2026-10-07.json).

기존 원래 creator/lease/store enrollment를 재사용하는 typed 공급 API를 연결했다. 새 allocator/current/driver/소유 store는 만들지 않았다.
실제 GPU/물리 반환/중앙 정산 대신 metadata와 fixture를 수용하는 조건 완화는 없다. 선택 기능을 추가하지 않는다.
현재 source metadata 수명 회귀 실패는 미해결이며 설치 통과로 대체하지 않는다. 다음은 metadata 수명 실패 진단·보정 후 운영 native-current/driver-FD와 전체 owner 복구 및 actual P1→same P2→P3/RC다.

## v0.395 첫 native 연결과 원래 Unresolved 복구 분리

[설계](runtime-gpu-host-native-v0395.md)/[검증](../evidence/runtime-gpu-host-native-v0395-2026-10-07.json).

기존 node/bootstrap/root/deadline/issuer를 동일 host/creator의 첫 native worker에 연결한다.
S1 worker 읽기는 원래 writable thread를 공유하는 대신 same S1 read-only view로 해결한다. 새 DB/상태 권위/회계기는 없다.
잠금 역순·살아 있는 node rebind·보존된 Unresolved 읽기에 새 admission을 요구하는 결함을 보정한다.
동일 fresh 효과에는 intent 뒤 현재성을 계속 요구하고 Known/Unresolved/Owned에는 원래 이력/권한을 유지한다.
운영 provider·전체 owner/parent/root/app 복구·actual GPU 집행/반환·same 중앙 정산→동일 P2→P3/RC는 남았다.
이 증분은 필수 P1-O3 연결이며 선택 기능이 아니다. 같은 host 승인 반복/새 tenant/회계기 우회는 하지 않는다.

## v0.394 원래 owner 소실과 creator 종료 결과의 분리 이력

[설계](runtime-gpu-host-stop-v0394.md)/[검증](../evidence/runtime-gpu-host-stop-v0394-2026-10-07.json).

원래 owner를 요구하지 않는 cleanup actor를 별도로 두되 새 original daemon 채택/키/DB/회계기를 만들지 않는다.
같은 S1의 종료 intent/job/result와 original PID1 stream만 사용한다. 새 host request v2에 TERM/no SIGKILL을
명시하고 v1 의미는 정확히 보존한다. intent Unknown을 retry/404/metadata matching으로 지우지 않는다.
creator job done과 parent/root/app/GPU 전체 수명/물리 반환/정산은 분리한다. 독립 native/member fence는 미완료다.
이 복구는 필수 P1-O3의 한 경로이며 선택 기능이 아니다. 실제 unit stop은 아직 실행하지 않았다.
다음 운영 provider/기존 Owned 전체 수명→actual P1 GPU/중앙 정산→동일 P2→P3/RC이며 기존 승인은 반복하지 않는다.

## v0.393 원래 시작과 owned 종료의 조건 분리 이력

[설계](runtime-gpu-host-runtime-v0393.md)/[검증](../evidence/runtime-gpu-host-runtime-v0393-2026-10-07.json).
새 host 배치가 먼저 끝난 뒤 원래 creator/daemon을 잡고 기존 owner/root installer/issuer를
조립한다. 같은 S1 journal에 daemon 시작·종료 intent/result를 남겨 새 DB/키/소유 store를 피한다.
owned metadata 종료에는 새 admission/현재 PID1 승인을 요구하지 않지만 held original child만
SIGTERM할 수 있고 GPU claim/root installer slot은 해제하지 않는다. timeout 뒤 재신호/Unknown
재생성/metadata matching 채택이 없다. startup Unknown의 원래 child abort도 Unknown을 지우지 않는다.
private module CLI 조회는 무효과이며 serve는 metadata 감독일 뿐 실제 kubelet/GPU 권위가 아니다.
다음 전체 owner 소실/host unit 정리 복구·운영 member/CRI와 actual P1→같은 P2→P3/RC가 남았다.
이미 승인된 host 조합은 반복 요청하지 않는다. 선택 기능이나 보존35DB/Unknown 우회는 없다.

## v0.392 설치 순서와 기존 journal 재사용

[설계](runtime-gpu-host-install-v0392.md)/[검증](../evidence/runtime-gpu-host-install-v0392-2026-10-07.json).

CID 전 host 효과는 기존 S1 journal에 기록해 나중 target/CID 소급·새 DB/키/회계기를 피했다.
parent 생성 후 새 installer SELF만 creator scope에 배치하며 캡처한 creator/daemon은 이동하지 않는다.
최초 single-threaded/childless 조건과 Known read-only 복구를 분리했다. Unknown의 matching unit
채택·재생성·timeout 해제는 없다. 기존 Kube-only 정리가 host 수명을 무시하지 못하게 했다.
이는 공식 startup/전체 owner 복구/실제 GPU 수용을 대신하지 않는다. 다음은 그 조립·수명 경로이며
옵션 기능이 아니다. 기존 host 승인 반복 없이 actual P1→동일 P2→P3/RC로 진행한다.

## v0.391 이력 — 읽기 경로의 실제 허용 누락 보정

[설계](systemd-gpu-parent-v0391.md)/[검증](../evidence/systemd-gpu-parent-v0391-2026-10-07.json).
TEST reader 직접 호출과 인증된 private PID1 adapter의 차이에서 발생한 GPU Service.Slice 거절을
재현·보정했다. 임의 bus 표면 대신 exact managed anchor/parent의 읽기만 추가하고 CPU는 승격하지 않는다.
같은 기존 deadline gate에 parent 전후 검사를 연결하며 닫힌 응답 계약은 바꾸지 않는다.
metadata의 현재 일치가 최초 설치 provenance/creator placement/할당/반환을 대신하지 않는다.
고정 관련1,678/1,678·새 wheel-only299/299·공식 로컬 offline 여정/복구·정적/보호 검사 통과다.
전체10,272는 수집만·actual GET-only/exec0·초기/예비/설치 수는 최종에 합산하지 않는다.
다음 최초 parent/creator 설치·placement 기록·전체 owner 복구/공식 wiring과 actual GPU/중앙 정산/
멀티노드→동일 P2/P3/RC다. 첫 배포판 미완료·기존 host 승인은 반복하지 않는다.

## v0.390 이력 — 동일 root 설치기의 생성·Known 복구 분리

[설계](runtime-gpu-kernel-install-v0390.md)/[검증](../evidence/runtime-gpu-kernel-install-v0390-2026-10-07.json).
원래 journal에 효과 전 Attempt·정확한 Program·Ready를 남기고 불확실 효과를 재부착하지 않는다.
내구 Program이 있는 Ready 보완/Known 조회는 새 GPU grant/launch가 아니며 node owner와 첫 member
생성 조건을 구분한다. 같은 creator의 deny-only 설치기 reference와 기존 중앙/source/회계를 재사용한다.
전체 owner/held FD 소실을 metadata rebind로 대체하지 않는다. 다음 original parent/creator 설치/
placement·전체 복구·공식 wiring과 actual 집행/반환·same 정산/멀티노드→동일 P2/P3/RC다.
root 신규 open 제한의 기존 이용자 영향을 대조하고 동일 host 조합 승인을 반복하지 않는다. 첫 배포판 미완료다.
고정 관련1,536/1,536·새 wheel-only157/157·공식 로컬 offline 여정/복구·정적/보호 검사를 통과했다.
전체10,226은 수집만이며 예비·설치 수를 최종 관련 통과 수에 합산하지 않는다.

## v0.389 이력 — 전용 경로를 기존 설치·controller에 연결

[설계](runtime-gpu-slice-v0389.md)/[검증](../evidence/runtime-gpu-slice-v0389-2026-10-07.json).
새 managed GPU plan만 전용 slice/compiler/OCI/handoff/복구로 연결하고 기존 CPU/legacy 원문은 유지한다.
controller는 원래 allocator transaction을 재사용하며 별도 권위/회계기를 만들지 않는다.
효과 후 응답 계약 실패를 mTLS로 재현·보정했고 Owned deny/복구는 새 GPU admission과 분리한다.
고정 관련1,503/1,503·새 wheel-only124/124와 로컬 공식 offline 여정/복구·정적/보호 검사를 통과했다.
전체10,193은 수집만이며 별도 설치·예비 수를 관련 통과 수에 합산하지 않는다.
최초 TEST namespace 설치 수집 오류와 예비 실패는 보존하며 로컬 결과를 실제 GPU 수용으로 올리지 않는다.
다음 원래 parent/creator/root installer·실패 보존/원래 복구·actual composition/집행/물리 반환과
같은 중앙 비영 정산/멀티노드→동일 actual P2/P3/고정 RC다. 첫 배포판 미완료를 유지한다.

## v0.388 이력 — 원래 grant/Open과 Owned 복구 조건의 분리

[설계](runtime-gpu-allocation-v0388.md)/[검증](../evidence/runtime-gpu-allocation-v0388-2026-10-07.json).
같은 creator·journal·source/permission 경로에서만 grant/Open을 발급하고 불확실 효과를 재실행하지 않는다.
GPU proof 손실은 allocation false이며 Known 결과 조회·Owned 정리를 새 admission으로 막지 않는다.
slow GPU proof가 실패해도 기존 중앙 권한을 다시 읽는다. Unknown/원래 Open/claim은 그대로 보존한다.
일반 system.slice는 독점 경계가 아니므로 전용 scope-bound slice만 허용한다. FD-export 정책을 몰래
OCI에 추가하거나 Ray/FD-sharing/멀티노드 호환성을 시험 없이 수용하지 않는다.
현재 실제 GPU FD 사용자(persistence/Pod/UID126 세션 포함)를 읽기 전용으로 식별했으며 종료하지 않았다.
고정 관련986/986·새 설치98/98·fresh offline 공식 로컬 여정/복구·정적/보호 검사를 통과했다.
전체10,167은 수집만이며 TEST GPU positive/읽기 전용 actual census를 실제 GPU 수용으로 올리지 않는다.
다음 전용 GPU anchor routing·original installer/controller/native/OS/CRI composition과 실제 영향 처리/
GPU 집행·물리 반환·같은 중앙 비영 정산/멀티노드 → 동일 actual P2/P3·고정 RC다.
이 하위 경로의 로컬 구현을 actual allocator 또는 첫 배포판 완료로 올리지 않는다. 기존 host 승인은 유지한다.

## v0.387 이력 — actual GPU allocator의 kernel 경계 prerequisite

2026-10-07 KST, 기준 `c7d8049`.
[설계](runtime-device-boundary-v0387.md)/[검증](../evidence/runtime-device-boundary-v0387-2026-10-07.json).
추가 sender 대신 actual allocator에 필요한 관리 parent ancestry device boundary와 원래 program의
member effective readback을 구현했다. 기존 kernel loader/query를 재사용하며 새 소유 DB/키/회계기/
default-positive current·자동 전역 설치는 없다. 관련659/659·새 설치96/96·전체10,069 수집만이다.
actual TITAN RTX/GB10 및 미부착 kernel verifier4는 실제 allocator/access/fence/반환 수용이 아니다.
전역 GPU 경계는 기존 Operator/plugin/exporter·host clients에 영향을 주므로 exact parent/원래 context와
실패 보존/복구를 먼저 설계·구현하고 기존 승인과 대조한다. host caps를 사용자 실행 권한으로 해석하지 않는다.
다음 P1-O3 original namespace/parent·실제 exclusive issuer/current·운영 CRI와 actual 집행/반환·동일
중앙 비영 정산/멀티노드 → 동일 P2/P3·고정 RC다. 선택 기능 확대/Unknown 우회 없이 첫 배포판 미완료를 유지한다.

## v0.386 이력 — original GPU Create → Start와 transport 시작 경합

2026-10-07 KST, 기준 `df741b5`/개발 v0.386/DB schema062.
[설계](runtime-gpu-create-start-v0386.md)/[검증](../evidence/runtime-gpu-create-start-v0386-2026-10-07.json).
원래 승인 Create 원문/sandbox config→같은 pre-CID plan/creator lease의 CID→Start를 연결했다.
원래 CID/sandbox/Pod/destination·단일 IO·worker 재시작·유실/timeout/변조 거절을 유지한다.
`running` lock과 최초 검사 완료를 구분한 transport `accept_ready`/no-IO preflight를 보강했다.
이 표시는 native Ready/GPU/current 권위가 아니며 원래 source/full OCI/중앙/native/회계는 그대로다.
고정 source1,219·관련13파일 **320 수집/실행/통과**·실패/오류/skip0·비중복159/161 원래
두 Popen exit0·source 전후 동일·566.239초다. 전체404파일 **9,973은 수집만**이다.
새 wheel-only47/47·제품 module321 새 prefix·offline7/31/entrypoint27/payload593·공식 로컬
API/CLI/worker 재시작6/dump restore·clean mypy517/Ruff·format1,050·보호63/11/45/native62/
history/원래 CRI proto·descriptor를 확인했다. 초기/임시/진단/설치 수는 최종320에 합산하지 않는다.
초기37의 helper3실패→37/37·첫 임시289의 선언 변조 teardown1실패/mypy2오류를 보정했다.
후속289의 기존 IO10 최초 source Begin1실패·독립 진단2/2·제어된 준비 경합2/2도 따로 보존한다.
단일 source 거절의 정확한 원인은 미재현이며 준비 경합이 그 원인이라고 단정하지 않는다.
실제 RC에서 source 시작 반복 안정성을 검증할 조건에 남긴다. TEST Python gRPC server는 held Go
daemon 자체가 아니며 foreign receipt는 합성 guard다. 같은 Create/Start→원래 Go source→full
factory의 TEST native 거절 proof는 wrapper 밖에서 확인한다. 실제 GPU/운영 kubelet/P2/P3/
RPO/RTO/RC 수용·첫 배포판 완료가 아니다.
actual pilot GET은 16:48 UTC 승인 UID/boot·두 노드 Ready·helper 신원만 재확인했다.
GPU allocator/current/반환/중앙 정산은 재확인하지 않았다. actual exec/변경/DB·보존35DB 접촉0·
image350/payload9b8e9c8/pair365 유지다. 다음 **P1-O3 실제 GPU issuer/current·원래 생성 경로의
운영 설치/kubelet 진입점 구현/실패·경쟁·재시작 시험** → same 독립 GPU 집행/물리 반환·비영
중앙 usage/release/원장/Credit·멀티노드 → 동일 actual P2/P3·고정 RC다.
Unknown/새 DB·tenant 우회/새 회계기/동일 승인 반복/선택 기능 없음이다.

## v0.385 이력 — original GPU Start sender

[설계](runtime-gpu-start-rpc-v0385.md)/[검증](../evidence/runtime-gpu-start-rpc-v0385-2026-10-07.json).
원래 plan/creator/lease/source에 GPU StartContainer 전송을 조립했다. worker 전 no-IO와 실제 전송
불확실성을 구분하고, 같은 plan의 두 client/32호출이 원래 RPC queue에 중복 들어가지 않게 한다.
기존 journal/중앙 회계·원문/current와 full factory는 유지한다. 빈 응답/소켓/metadata가 GPU/
v5/운영 kubelet 권위라는 조건으로 바꾸지 않는다. 관련244/244·새 설치24/24 통과·전체9,926 수집만·
첫 배포판 미완료다. 실제 issuer/current provider·승인된 CreateContainer→운영 설치/kubelet CRI
연결 → same 독립 GPU 집행/비영 정산/멀티노드 → 동일 P2/P3/고정 RC를 이어간다.
Unknown/새 DB·tenant 우회·선택 기능·동일 host 승인 반복 없이 진행한다.

## v0.384 이력 — original 계획/store/bundle 조립

[설계](runtime-gpu-plan-creator-v0384.md)/[검증](../evidence/runtime-gpu-plan-creator-v0384-2026-10-07.json).
같은 creator의 CPU/GPU RPC 조정을 원래 pre-CID 계획·인증된 store receipt·검증된 최초 OCI bundle까지
재사용했다. target 교체·유실 후 새 builder/lease를 허용하지 않으며 기존 current/journal/회계 경로를 쓴다.
독립 allocator/current 권위·운영 kubelet CRI 미구현은 여전히 필수다. fixture를 실제 수용으로 올리거나
단순 handler append/권한 상향으로 코드 누락을 해결했다고 하지 않는다. 관련295/295·새 설치16/16 통과·
전체9,902는 수집만·첫 배포판 미완료다. 다음 실제 P1→동일 P2→actual P3/고정 RC를 이어간다.
Unknown/새 DB·tenant 우회·선택 기능·동일 host 승인 반복 없이 진행한다.

## v0.383 이력 — original creator 조정 재사용

[설계](runtime-gpu-creator-lease-v0383.md)/[검증](../evidence/runtime-gpu-creator-lease-v0383-2026-10-07.json).
GPU application에 별도 daemon/lock/회계기를 만들지 않고 CPU의 원래 creator RPC/callback 조정을
공유했다. same held handle/typed target/응답 유실 거절·현재 권한/journal/중앙 경로를 유지한다.
조정기를 실제 allocation/current/fence 권위로 올리지 않는다. post-CID typed lease와 미구현인
pre-CID/store 설치 조립·실제 issuer·운영 CRI 연결을 구분한다. 코드 누락을 권한 부족으로 돌리지 않는다.
이전 소스 전수9,854 통과는 원래 종료/불변성을 확인했고 새 소스 관련140 통과와 합산하지 않는다.
새 전체9,886은 수집만·로컬 offline/복구/설치32는 actual RC가 아니다. 첫 배포판은 미완료다.
다음 필수 실제 P1→동일 P2→actual P3/고정 RC를 이어가며 Unknown/DB·tenant 우회/선택 기능 없음이다.

## v0.382 이력 — 실제 실행 진입점과 권한의 분리

[설계](runtime-declared-handler-audit-v0382.md)/[검증](../evidence/runtime-declared-handler-audit-v0382-2026-10-07.json).
생성 TOML/imports뿐 아니라 실제 CRI info에서도 플랫폼 native runtime 선언이 없음을 확인했다.
원래 Python creator pidfd/전체 등록/lease/current가 필요한 native를 기존 RKE2 handler append만으로
연결하지 않는다. 필수 실제 allocation issuer/current provider·운영 CRI 진입점 구현을 진행하며
missing software를 host 권한 부족으로 표현하지 않는다. source/journal·중앙 회계는 재사용한다.
global RKE2/kubelet/endpoint 변경은 새로운 영향을 구체화해 기존 승인과 대조하고 같은 임시 host
조합을 반복 질문하지 않는다. 새 DB/tenant/Unknown 소급/중복 실행·회계/positive provider 없음이다.
원래9,854 전수는 source 고정·실행 중·최종 수 미확정·새 pytest0다. 첫 배포판 미완료이며 실제
P1→동일 P2→actual P3/고정 RC 순서를 유지한다.

## v0.381 이력 — 권한·전송 계약과 실제 GPU issuer의 분리

[설계](runtime-current-provider-full-regression-v0381.md)/[검증](../evidence/runtime-current-provider-full-regression-v0381-2026-10-06.json).
실제 node/API 정상과 중앙 적격0/source·원문0/Unknown1을 READ ONLY로 재확인했다.
GPU current provider의 실제 구현·배포가 supplied 계약으로 남은 부분을 host 승인 부족으로
표현하지 않는다. CPU concrete reader·publisher/head/ACK·device open 제한/OS readback만으로
실제 allocation/deadline/fence/physical release를 발급하지 않는다. 다음 필수 구현은 원래
실제 effect를 기존 custody/journal/중앙 경로로 잇는 cooperating allocator/current provider다.
소급 원문/새 회계기/Unknown·새 DB·tenant 우회·반복 host 승인/선택 기능 없음이다.
source1,213/400파일9,854 전수4묶음은 실행 중·최종 결과 미확정·재시작0이다. 진행 관측을
actual 수용/RC/완료로 올리지 않고 원래 terminal 확인/결함 보정 뒤 같은 실제 P1→P2→P3를 진행한다.

## v0.380 이력 — TEST 관측과 제품 client budget 증거의 분리

[설계](runtime-product-client-budget-v0380.md)/[검증](../evidence/runtime-product-client-budget-v0380-2026-10-06.json).
기존 raw TEST socket60 통과를 제품 IO10 수용으로 올리지 않고 같은 source/factory 경로에 실제
제품 client2회귀를 추가했다. full factory/node·source/불변 journal 검사를 유지하며 조기 오류를
통과로 취급하지 않는다. 로컬 negative 결과/작은 관측 범위를 actual positive native/GPU/권위로
올리지 않는다. 제품/native/회계/timeout 변경0·동일 기존 wheel 제품을 재사용한다.
actual13:42:26 UTC READ ONLY는 적격0/Unknown1이며 권한·health만으로 중앙 차단을 해제하지 않는다.
다음 P1-O3 actual source/Owned/current 복구·허용 CNI/native·positive 전체 지연/과거 실패 원인 →
same CPU/GPU 비영 정산/멀티노드 → 동일 P2/P3/RC다. 선택 기능/새 DB·tenant 우회 없음이다.

## v0.379 원래 전체 bytes·현재성 유지와 메모리 비용 분리

[설계](runtime-executable-digest-v0379.md)/[검증](../evidence/runtime-executable-digest-v0379-2026-10-06.json).
기존 inspector가 매번 전체 ELF 두 벌을 할당하던 비용만 bounded full SHA256으로 줄인다.
캐시/부분 sampling·권한/lease/기한 조건 완화 없이 원래 file/seal/boot/ticks/pidfd 검사를 유지한다.
같은 실제 host의 이전 inspector memory assertion 실패와 수정/새 wheel-only53 통과를 구분한다.
microbenchmark의 작은 시간 개선을 실제 CRI10 budget/전체 pipeline·과거 실패 해결로 올리지 않는다.
기존 중앙 회계/원문/Unknown·보존 자료를 유지하며 actual/host/network/DB 변경0이다.
다음 P1-O3 전체 지연/부하·과거 실패 원인 → 원래 source/Owned/current·허용 actual CNI/native →
same CPU/GPU 비영 중앙 정산/멀티노드 → 동일 P2/P3/RC다. 선택 기능/새 DB·tenant 우회 없음이다.

## v0.378 관측 한계 정합성과 ACK 수명 분리

[설계](runtime-control-observation-v0378.md)/[검증](../evidence/runtime-control-observation-v0378-2026-10-06.json).
first factory7.476초/제어 worker10.361초 계측으로 TEST client60초보다 먼저 만료하는 완료10초를
보정했다. 이는 제품 CRI10/Control5/metadata60 조건의 완화가 아니다. 실제 지연 적합성은 남는다.
별도 재현된 control ACK send의 무한대기를5초 이하로 제한하고 동일 idle/짧은/nonblocking 상태를
복원한다. 기존 원래 current/lease/native/중앙 회계·실패 이력·Unknown을 유지하며 새 권위나
replay/취소/정산 경로가 없다. 초기 실패와 새13 baseline4 실패/9 통과를 보존한다.
다음 P1-O3 실제 지연 비용/조건 보존 보정·부하 회귀 → 원래 source/Owned/current·허용 actual
CNI/native → same CPU/GPU 정산 → 동일 P2/P3/RC다. 선택 기능/우회/같은 승인 반복 없음이다.

## v0.377 메시지 사이 생명주기와 응답 전송의 분리

[설계](runtime-daemon-reply-budget-v0377.md)/[검증](../evidence/runtime-daemon-reply-budget-v0377-2026-10-06.json).
accepted metadata의 idle silence는 계속 무기한 허용하지만 각 ACK send에는 원래5초 한계를
복원한다. 읽기를 멈춘 peer의 무한 drain만 방지하며 native 취소/lease 연장/재접속·replay/
Unknown·Credit·중앙 slot 해제는 없다. 별도 계측으로 확인한 결함이며 이전 Finish/최초 Publish
실패의 원인 해결이라고 단정하지 않는다. baseline3 실패·보정/설치 각각3 통과를 보존한다.
기존 TEST는 더 앞선 assertion을 KeyError로 가리지 않게 보정하고 순수 거절3을 추가했다.
관련 부하 실패는 여전히 필수 미완료이며 전체9,786은 수집만이다. 실제/권한/DB/Unknown 변경0다.
같은 host 승인은 반복하지 않으며 자동 검토에서 거절된 추가 NET 생성은 우회하지 않는다.
다음 P1-O3 부하 원인 → 원래 source/Owned/current·제한 actual CNI → same CPU/GPU → P2/P3/RC다.

## v0.376 환경 확인과 실패의 원인 미확정 보존

[설계](runtime-cni-preflight-load-v0376.md)/[검증](../evidence/runtime-cni-preflight-load-v0376-2026-10-06.json).
제품 v0.375를 유지하며 실제 Python pidfd 지원·고정 환경/입력·server dry-run을 확인했다.
추가 NET 권한의 actual Pod 생성은 자동 검토에서 거절됐고 우회하지 않았다. 기존 승인 조합을
반복 질문한 것이 아니라 새 NET 범위를 설명했으며 응답 전 실제 trial0이다. 독립 병렬74 실행/
73 통과·1 Finish 실패와 단독 trace1/1을 별도로 보존했다. 제품 조건/timeout/회계/권위를 완화하거나
단독 통과를 부하 문제 해결로 올리지 않는다. 실제 source/Owned/current·same CPU/GPU → P2/P3/RC
순서와 첫 배포판 미완료를 유지하며 선택 기능/새 회계기/Unknown 우회 없이 원인을 추적한다.

## v0.375 무권한 진단과 실제 CNI 실행 권한의 분리

[설계](runtime-daemon-cni-privilege-v0375.md)/[검증](../evidence/runtime-daemon-cni-privilege-v0375-2026-10-06.json).
Cap0 Version 성공을 full CNI로 올리지 않고 기존 기동기에 고정 rootful-cni3cap/정확 bounding/
I/A0·NNP1 프로파일을 연결했다. 기본 Cap0·native/현재성/회계 유지·임의 mask/재기동 없음이다.
최종 관련346/346·fresh offline 공식 로컬 여정/복구·wheel-only TEST namespace/exec가 통과했다.
전체9,780은 수집만·actual full CPU/GPU/설치 수용 아님이다. 초기 실패와 최초 Publish 원인도 남긴다.
fresh actual READ ONLY는 적격0/Unknown1이며 NET 권한을 pilot에 적용하지 않았다. 같은 승인은
반복하지 않되 추가 네트워크 효과는 기존 native11cap과 구분해 대조한다. 원래 적격 source/Owned/
중앙 복구·actual CNI/native/OS → 같은 CPU/GPU 정산 → 동일 P2/P3/RC 순서를 유지한다.

## v0.374 회귀 종료·계약 유지 보정

[설계](runtime-regression-corrections-v0374.md)/[검증](../evidence/runtime-regression-corrections-v0374-2026-10-06.json).
원래 전수9,743 실행/9,736 통과·7 실패/중복 teardown 오류1을 raw/terminal 그대로 보존했다.
TEST helper의 exact pidfd 보조 종료를 수용/물리 권한으로 올리지 않는다. 제품 타입 narrowing만
보정하고 TEST 종료·60초 metadata 관측·닫힌 import 기대값을 맞췄다. product timeout/회계/
현재성 gate 완화 없음이다. 최종 관련331/331·mypy515/format1,039·fresh offline7/31/27/591의
로컬 여정/복구를 검증했다. 전체9,748은 수집만·actual 설치 수용/최초 병렬 Publish 원인 해결 아님이다.
같은 host 조합 승인 반복 없이 영향 대조하되 기존 Unknown은 원래 적격 증거/중앙 복구로 처리한다.
다음 P1-O3 원래 source/Owned/현재 복구·명시 CNI 제한 권한/부하 → same actual CPU/GPU 정산 →
동일 P2/P3/고정 RC다. 새 회계기/DB·tenant 우회/선택 기능 없음·첫 배포판 미완료다.

## v0.373 고정 전수 회귀·CNI 중복 검사 방지

[설계](runtime-regression-preflight-v0373.md)/[검증](../evidence/runtime-regression-preflight-v0373-2026-10-06.json).
고정 source1,207/394파일9,743의 원래 네 시험 handle을 유지하며 terminal은 아직 없다.
Ruff/format1,038 통과·전체 제품 mypy515 오류1은 원래 cohort 종료 후 최소 보정한다.
제품 RPC의 channel IO 전 current/Pod-LWS 검사는 이미 있어 별도 pre-CNI protocol을 만들지 않는다.
Cap0 daemon에 실제 CNI 실행 privilege를 명시 연결해야 하며 Version/local EPERM은 실제 CPU가 아니다.
actual READ ONLY Unknown 요청은 두 node/GPU0다. 미확정 GPU 할당으로 단정하지 않으나 실제
노출/반환/fence·공유 예산 격리로도 올리지 않는다. 현재 Unknown1/적격0/usage·ledger0 보호를 유지한다.
제품/시험/SQL/lock/rollout 변경0이며 고정 회귀 종료 → type 보정 → 원래 CPU Owned/현재 복구/
CNI privilege → 같은 적격 LWS 실제 GPU 정산/멀티노드 → 동일 P2/P3/RC 순서를 유지한다.

## v0.372 실제 실패 원인과 다음 진입점 분리

[설계](runtime-current-admission-audit-v0372.md)/[검증](../evidence/runtime-current-admission-audit-v0372-2026-10-06.json).
같은 host 조합 승인은 반복하지 않는다. 실제 node/API 정상·최소 적격 LWS0·설치된 READ ONLY
CreditExposureUncertain409·독립 원문/일반 복구 등록0를 확인했다. 더 높은 Kubernetes/host 권한이나
동일 helper 재설치가 이 중앙 차단을 해결하지 않는다. 일반 batch 복구를 사용자 LWS 정산에 쓰지
않으며 기존 serving source/candidate/challenge/attest/decide/원장/Credit을 유지한다.
기존4시험 원형 보존·별도4보강·초기 variant213/213·최종 집중8/8·전체9,743 수집만이다.
다음 P1-O3의 적격 원래 원문/Owned/현재 복구 근거 → same LWS 실제 CPU/GPU → 동일 P2/P3다.
별도 설치 전환은 기존 미확정 실행과 공유 physical pool/상위 예산 위험 격리·대상 결정을 먼저 한다.
단순 namespace/DB/tenant 우회·Unknown 강제 환급·선택 기능/새 회계기 추가 없음이다.

## v0.371 private 기동 절차를 제품 경로로 이동

[설계](runtime-original-daemon-process-v0371.md)/[검증](../evidence/runtime-original-daemon-process-v0371-2026-10-06.json).
기존 creator/held child와 sealed bytes를 재사용해 단발 기동을 제품 Python에 연결했다. preexec_fn/
자동 재기동·발견/채택·새 권위/회계 없음이다. fresh current가 철회돼도 own pidfd 정리는 별도이며
timeout/종료는 반환이 아니다. 관련573/573·offline7/31/27/591·local v5 Version 수용이다.
전체9,739 수집만·첫 병렬570/572 보존·actual pilot/CPU/GPU 수용 없음이다. tenant Unknown
Credit 보호는 유지하며 현재 중앙/적격 복구 증거 → same LWS 실제 CPU/GPU → 동일 P2/P3/RC다.

## v0.370 준비 metadata와 native 제어 예산 분리

[설계](runtime-original-metadata-budget-v0370.md)/[검증](../evidence/runtime-original-metadata-budget-v0370-2026-10-06.json).
권한 검사를 덜지 않고 original metadata의5초 고정 IO만 caller deadline/취소·60초 상한으로
분리했다. native 제어/launch5초·실행 기한/중앙/lease/원장 유지다. native101/101(525)·병렬 관련
Python266/266·새 두 arch pair/offline7/31/27/590이며 실제 부하/CPU/GPU 수용은 아니다.
actual current 적격 LWS0/독립 source0/Unknown1 유지다. 다음 독립 source/Owned/current/same
LWS full CPU/실패·복구·실제 부하 → GPU 정산/멀티노드 → 동일 offline P2 → 실제 P3/전체 RC다.

## v0.369 기존 서비스에 단발 caller 연결

[설계](runtime-original-sandbox-rpc-v0369.md)/[검증](../evidence/runtime-original-sandbox-rpc-v0369-2026-10-06.json).
새 조건/관리자/회계기 대신 기존 creator lease·source/receipt·current/Pod-LWS를 단발 CRI 호출에서
재사용한다. 요청은 독립 installer 승인 bytes/SHA이며 incoming adoption/자동 retry/stop/remove는
없다. close는 metadata만·worker restart/기존 Owned 복구 유지·관련484/484·offline7/31/27/590다.
전체9,698 수집만·실제 full CPU/GPU 미수용이다. 첫 병렬482/484의 두 Begin 거절은 보존하고 동일
소스 rpc55 단독 통과와 구분한다. 기존 metadata5초 제한은 바꾸지 않았으며 실제 부하/IO 예산
계측이 남는다. actual/Unknown 변경0·같은 승인 반복 없음이다. 다음 source/Owned/current/same
LWS full CPU → GPU 중앙 정산/멀티노드 → 동일 offline P2 → 실제 P3/전체 RC다.

## v0.368 기존 native 조건 유지·실제 접근 준비 완료

[설계](runtime-native-access-live-v0368.md)/[검증](../evidence/runtime-native-access-live-v0368-2026-10-06.json).
native mask를 낮추지 않고 같은 isolated pilot의 명시11cap/RO host root/RW parent에서 actual 접근/
세 effective cap 거절/복원·original view/FD 복원을 검증했다. 추가8cap 영향을 기존 승인과 대조했고
새 source/key/journal/회계·native task/unit/GPU·host 쓰기는 없다. UID Pod1 정리/원문 보존이다.
제품/TEST 변경0·v367429/429는 이전 동일 소스 증거·이번 localpytest/전체RC0·실제 CPU/GPU 미수용이다.
다음 same 중앙/source/Owned/LWS full CPU 연결/복구 → GPU 정산/멀티노드 → 동일 offline P2 → P3/RC다.

## v0.367 같은 graph 검사의 시점 보정

[설계](runtime-prestore-member-graph-v0367.md)/[검증](../evidence/runtime-prestore-member-graph-v0367-2026-10-06.json).
새 조건/receipt/Ready/권위/회계 대신 기존 Pod/LWS 검사를 원래 store 전에도 재사용한다. same lease/
중앙 전후검사/lost·기존 CNI 후검사/Owned 보존·관련429/429·전체9,643 수집만·offline7/31/27/585다.
기존 CNI 생성은 먼저일 수 있다. actual Unknown user-LWS 독립 source/연결0·usage/ledger0·두 node
지정 custody metadata 부재는 반환/fence가 아니다. 노출 보호/Unknown 유지·실제 CPU/GPU 미수용이다.
다음 P1-O3 source/Owned/current/same LWS 실제 full CPU·실패/복구 → GPU 비영 정산/멀티노드 →
동일 offline P2 → 실제 P3/RC. 같은 승인 반복/선택 기능 추가 없음·첫 배포판 미완료다.

## v0.366 RPC 대기와 source callback lock 분리

[설계](runtime-creator-source-lease-v0366.md)/[검증](../evidence/runtime-creator-source-lease-v0366-2026-10-06.json).
동일 kernel creator/daemon·member lease를 재사용하면서 RPC IO 중 metadata lock을 놓아 cross-thread
callback 교착을 피했다. 응답 유실 뒤 fresh replay 거절/서비스 첫 bind 동일 held object/동일 worker
restart·metadata-only close이며 새 journal/회계/권위가 아니다. 관련354/354·전체9,623 수집만·offline
7/31/27/585다. actual READ ONLY 중앙 집계는 Unknown1/Cancel·기한 경과 LWS2/usage·ledger0이며
새 admission 수용이 아니다. 기존 승인은 반복하지 않고 실제 독립 출처·Owned 복구/current 중앙/
같은 LWS full CPU 연결 → GPU 비영 정산/멀티노드 → 동일 offline P2 → P3/RC 순서를 유지한다.

## v0.365 같은 Root 허용 대신 원래 held creator 입구 연결

[설계](runtime-original-creator-v0365.md)/[검증](../evidence/runtime-original-creator-v0365-2026-10-06.json).
새 key/journal/회계 없이 trusted launch의 원래 pidfd를 explicit v5 daemon에 연결했다. incoming PID/
첫 요청을 채택하지 않고 gRPC/TTRPC에서 peer/kernel 현재성을 확인한다. 기존 v3/v4·CRI in-memory/
native59 원본·source/native/OS/서명/Owned 경계를 유지한다. Python141/141·native race95/95(515),
전체9,604 수집만·offline 두 arch pair다. 승인된 actual Cap0 daemon의 missing FD 거절·원래 creator
Version3회/same Root foreign 거절/exit0·UID cleanup/원문 보존을 수용했다. full CPU/GPU 권위는 아니다.
다음 같은 LWS/source/creation lease/CNI/native/OS/signed full CPU·복구 → GPU 정산/멀티노드 → P2/P3다.

## v0.364 늦은 접근 실패를 최초 source 생성 전 확인

[설계](runtime-installer-admission-access-v0364.md)/[검증](../evidence/runtime-installer-admission-access-v0364-2026-10-06.json).
기존 native Root/capability/ELF/root pin 검사를 same creator lease의 첫 service bind 전에 재사용했다.
별도 authority/회계/key/journal이나 새로운 grant 조건이 없고 Owned cleanup/metadata restart를 fresh
admission으로 막지 않는다. 관련335/335·전체9,595 수집만·실제 RO helper의 효과 없는 접근/거절 수용이다.
v363 original-view 승인/daemon 성공은 그대로이며 아직 full CPU/native/OS/GPU 수용은 아니다.
다음 same LWS/source/creator/native/OS/signed 복구/full CPU → GPU 비영 정산/멀티노드 → P2/P3/RC다.

## v0.363 승인 해소·실제 original-view/daemon 입력 수용

[설계](runtime-original-view-live-v0363.md)/[검증](../evidence/runtime-original-view-live-v0363-2026-10-06.json).
사용자의 exact 조합 승인 뒤 실제 cgroup 진입/복원·installer kernel capture·Cap0 daemon/Version·같은
peer pidfd·original exit0를 통과했다. 신원 검증 완화·새 key/journal/회계·helper 권한 우회는 없다.
기존 actual image350/nodepayload9b8e9c8에서 최신 두 wheel module을 메모리 실행한 결과다.
새 root/state/log/receipt는 보존하고 known UID Pod만 정리했다. 관련164/164·전체9,577 수집만이다.
다음 same LWS/source/sole creator/CNI/native/OS/signed 복구/full CPU → GPU 비영 중앙 정산/멀티노드
→ 동일 offline P2 → 실제 P3/고정 전체 RC. 첫 배포판은 미완료이며 같은 승인 반복은 하지 않는다.

## v0.362 원래 kernel 신원의 수작업 조립 제거

[설계](runtime-sandbox-kernel-capture-v0362.md)/[검증](../evidence/runtime-sandbox-kernel-capture-v0362-2026-10-06.json).
명시적인 original view에서 실제 PID1/controller를 전후 확인해 기존 installer를 구성한다. 새로운
service/current authority/key/journal/회계나 자동 진입/승격 대신 기존 constructor/fields/서명/중앙 경로를
그대로 사용한다. 관련341/341·전체9,577 수집만·offline7/31/27/584다. actual 읽기는 metadata만이며
SYS_ADMIN 추가 조합은 아직 auto-review 차단/승인 대기다. 같은 승인 반복 없이 이미 허용된 local
구현/시험은 계속했다. actual entry/daemon/same LWS/source/sole creator/CNI/native/OS/signed 복구/full
CPU → GPU/LWS 비영 정산/멀티노드 → 동일 offline P2 → 실제 P3/전체 RC가 남는다.

## v0.361 검증 조건 완화 대신 원래 kernel 입력 view 준비

[설계](runtime-cgroup-view-v0361.md)/[검증](../evidence/runtime-cgroup-view-v0361-2026-10-06.json).
private cgroup view가 만든 실제 PID1 `..`를 normalize하지 않고 원래 namespace FD/독립 boot·ELF SHA·
Root/type/current/한 thread 복원 primitive를 구현했다. syscall 중단 예외도 복원한다. 기존 signed 신원/
custody·creator lease·중앙 usage/release를 재사용하며 새 key/journal/회계/positive provider는 없다.
actual 진단 Pod3은 UID 정리/빈 host staging 보존, SYS_ADMIN 추가 조합은 create 자동 보안검토 차단/
실제 실행0다. 같은 승인 반복은 없으나 새 권한 조합의 차단을 우회하지 않는다. 기존 helper는 readOnly
같은 view의 exact wheel module 검사만 했다. 관련300/300·전체9,561 수집만·actual image350/node359다.
다음 P1-O3 actual 원래 view·daemon·same LWS/source/sole creator/CNI/native/OS/signed 복구/full CPU →
GPU/LWS 비영 중앙 정산/멀티노드 → 동일 offline P2 → P3 실제 복구/전체 RC, 첫 배포판 미완료다.

## v0.360 기존 설치 재사용·실제 node와 Pod 설치 분리

[설계](runtime-pilot-node-install-v0360.md)/[검증](../evidence/runtime-pilot-node-install-v0360-2026-10-06.json).
동일 v359 installer/capsule을 실제 workstation1의 새 전용 경로에 설치했다. 또 다른 설치기/회계기/
authority journal/key를 만들지 않고 offline7/31/27/583·원래 image·재호출 거절/파일 보존을 검증했다.
hostPath2/RW platform-parent·SYS_CHROOT라는 실제 영향을 명시하며 ordinary runtime/CNI/unit/DB/GPU는
변경하지 않는다. known UID Pod만 정리하고 actual node 설치·빈 staging placeholder를 보존했다.
원래 PID1 socket의 SO_PEERPIDFD77/held kernel handle·독립 SHA OS codec 로딩을 확인했으나 OS deadline/
native 권위로 바꾸지 않는다. 관련125/125·전체9,528 수집만·actual 제품350·제품/TEST 변경0이다.
다음 P1-O3은 same LWS/concrete source/sole creator/CNI/native/OS/기존 signed first/restore actual 연결·
full CPU → GPU/LWS 비영 정산/멀티노드 → P2 → P3다. 같은 승인 반복·선택 기능 없음이다.

## v0.359 offline bootstrap과 실제 설치 실패 해소

[설계](runtime-pilot-install-v0359.md)/[검증](../evidence/runtime-pilot-install-v0359-2026-10-06.json).
기존 probes를 AST/상수 그대로 wheel에 묶어 개발 script/packaging을 노드 설치에 넘기지 않는다.
STDIN bootstrap과 installer 전용 TMPDIR로 실제414/검증 import/읽기 전용 임시 경로 실패를 해결했다.
immutable capsule·private Root prefix·O_EXCL/fsync·부분 보존·재호출 거절·원래 image/payload 검증을 유지한다.
실제 restricted nohost/GPU0 Pod offline7/31/27/583 설치는 통과했지만 creator/native/OS 권위는 아니다.
upstream `/run/containerd` hard-code는 host 공유 대신 Pod-local16Mi emptyDir로 격리하여 같은 source의
실제 설치/재호출 거절·paired daemon serve/Version RPC·cap0/NoNewPrivs1·원래 pidfd child exit0을 검증했다.
관련309/309·전체9,528 수집만·actual 제품 image350·첫 팀 배포판 미완료다. 다음 필수 P1-O3은 실제
sole creator/source/LWS/CNI/native/OS/signed 복구 → full CPU → GPU/LWS 정산/멀티노드 → P2 → P3다.
같은 승인 반복 없이 진행하며 불필요한 dependency·새 권위/회계·선택 기능을 추가하지 않는다.

## v0.358 설치 입력 검증과 runtime 실행 권위 구분

[설계](runtime-pilot-inputs-v0358.md)/[검증](../evidence/runtime-pilot-inputs-v0358-2026-10-06.json).
실제 store의 selected layer 누락을 확인하고 원래 bytes/digest를 보존한 offline 입력물로 보완했다.
build cache 읽기를 runtime private custody와 혼동하던 입력 준비 조건만 분리했다. 기존 runtime/dep
권한 조건·중앙 회계/Unknown은 유지한다. capsule 검증·config dump·console27을 실제 native/OS/GPU
수용으로 올리지 않는다. 다음은 동일 중앙 LWS member·sole creator/source owner·CNI/native/OS/
signed 복구를 전용 runtime 실제 설치에 연결하는 필수 P1-O3이며 같은 승인을 반복하지 않는다.
관련276/276·전체9,495 수집만·actual image350·첫 팀 배포판 미완료다.

## v0.357 host Root와 승인된 sandbox process user 분리

[설계](runtime-sandbox-user-v0357.md)/[검증](../evidence/runtime-sandbox-user-v0357-2026-10-06.json).
비root image/Pod를 UID0-only 선언에 맞추려고 root로 재작성하지 않는다. 숫자 승인 정책과 original
store metadata를 같은 source/current/lease와 기존 exact Spec·signed policy/복구에 연결한다.
host Root/native/controller gate를 sandbox process UID와 분리하며 기존 중앙 회계/Unknown을 유지한다.
다음 P1-O3은 approved image/content/rootfs·concrete 전용 sole-creator 실제 설치/full CPU native·OS다.
이후 실제 GPU/LWS 비영 정산/멀티노드 → 동일 offline P2 공식 여정 → P3 실제 복구/RPO/RTO·전체 RC다.
actual image350·개발357/local TEST·실제 build/read·실제 수용을 구분하고 같은 승인을 반복하지 않는다.

## v0.356 이력 — 원래 image store와 승인 archive 연결

[설계](runtime-sandbox-image-v0356.md)/[검증](../evidence/runtime-sandbox-image-v0356-2026-10-06.json).
기존 전체 archive 검증을 재사용해 수작업 config 복사/재인코딩 없이 original bytes와 승인 ref를 같은
CRI store/source/current에 연결한다. 조건을 지우거나 incoming image/OCI를 승인값으로 채택하지 않는다.
actual pause의 User65535:65535와 Pod user10001:10001/group10001은 기존 root-only profile과 다르다.
다음 P1-O3은 독립 승인된 원래 sandbox의 닫힌 숫자 user → 전용 sole-creator 설치/full CPU native·OS다.
host Root controller와 내부 process user를 분리하고 legacy UID0 bytes·중앙 회계/Unknown을 유지한다.
실제 GPU/LWS 비영 정산/멀티노드 → 동일 offline P2 공식 여정 → P3 실제 복구/RPO/RTO·전체 RC가 남는다.
actual image350과 개발356·local TEST/실제 build/read/실제 수용은 구분한다. 같은 승인 반복 없음이다.

## v0.355 이력 — 원래 CNI의 순환 없는 설치 입력

[설계](runtime-sandbox-cni-v0355.md)/[검증](../evidence/runtime-sandbox-cni-v0355-2026-10-06.json).
설치 정책과 원래 runtime metadata를 분리해 불가능한 사전 leaf 요구를 없앴다. 승인 조건 삭제·incoming
OCI 채택·별도 권위/회계 대신 기존 source/current/creator lease에 원래 metadata를 연결한다.

다음 P1-O3은 **승인 image/content/rootfs와 concrete 전용 sole-creator 설치**다. 별도 daemon의
canonical state/netns에만 netns_mounts_under_state_dir를 명시하고 ordinary runtime/전역 CNI를 바꾸지
않는다. 현재 승인 pilot의 대상/host 영향/복구와 대조해 full CPU/native·absolute OS·단절/전체 manager
crash/Root 복원·철회/경쟁/부하를 수용한다. 이어 실제 GPU allocation/fence/Open·같은 사용자 LWS 비영
중앙 정산·멀티노드 결과/진척·ETA/중지/drain → 동일 offline P2 공식 API/CLI/worker 여정 → P3 실제
장애/복구/RPO/RTO·고정 전체 RC다. 첫 팀 배포판 미완료·같은 승인 반복 없음이다.

## v0.354 실제 생성 호출 연결

[설계](runtime-sandbox-cri-producer-v0354.md)/[검증](../evidence/runtime-sandbox-cri-producer-v0354-2026-10-06.json).
원래 source/current/중앙 회계를 재사용해 실제 CRI pre-snapshot 호출과 설치 신원을 연결한다.
기존 승인 조건 삭제·incoming 승인값 채택·새 journal/회계 대신 exact original 입력과 기존 Unknown을
보존한다. optional overlay/default 호환과 실제 offline 두 architecture pair를 검사했으며 실제 설치는 남는다.

다음 P1-O3은 **원래 CNI metadata·승인 image/rootfs의 실제 설치 입력 연결과 전용 sole-creator
설치**다. 사전 고정 경로와 실제 CNI 생성 시점을 연결하고 full CPU/native·absolute OS·단절/전체
manager crash/Root 복원·철회/경쟁/부하를 수용한다. 이후 실제 GPU allocation/fence/Open·같은 사용자
LWS 비영 중앙 정산·멀티노드 결과/진척·ETA/중지/drain → 같은 offline P2 공식 API/CLI/worker 여정 →
P3 실제 장애/복구/RPO/RTO·고정 전체 RC다. 첫 팀 배포판 미완료·기존 같은 승인 반복 없음이다.


## v0.353 생성 전 전달 연결

[설계](runtime-sandbox-oci-transport-v0353.md)/[검증](../evidence/runtime-sandbox-oci-transport-v0353-2026-10-06.json).
기존 승인/신원/현재성/회계를 재사용하고 원래 CPU 생성 전 입력을 같은 bounded enrollment에 연결했다.
생성 후 receipt CID를 대조하며 응답 유실은 metadata만 재전송한다. 아직 실제 CRI 설치/실행 수용은 아니다.

소스7 고정·관련14파일 **415 수집/415 실행/415 통과**·실패/오류/건너뜀0이다. 신규12는 한 번만
포함하며 original106/87/124/98은 모두 terminal exit0다. native 전체 offline race는 상위74 실행/74
통과(하위 포함425 통과·Python 합계와 별도)다. 전체378파일 **9,383 수집만**이며 전체 RC는 미실행이다.
초기106의 TEST setup 오류12/기존94 통과와 초기 native74 통과는 보존하고 최종 합계에서 제외한다.
나머지6파일은 그대로 두고 원래 pytest/native 종료 뒤 Python TEST의 fixture 호출/외부 peer 닫힘 관측만
보정했다. Ruff/format4·mypy3·fresh
offline7wheel/31dependency/27console/wheel-only579payload·보호63/11/45/기존 native47/history를 확인했다.
실제 cluster/host/GPU/managed DB 변경0·보존35DB 기동/migrate0다. 실제 CRI/native/OS/GPU 수용은 아니다.

다음 P1-O3은 고정 containerd **실제 pre-store CRI 호출 지점과 설치 입력**의 공식 build overlay 연결/
검증과 전용 sole-creator 설치다. full CPU/native·절대 OS deadline·단절/전체 manager crash/Root 복원·
철회/경쟁/부하 → 실제 GPU allocation/fence/Open·같은 사용자 LWS 비영 중앙 정산·멀티노드 결과/
진척·ETA·중지/drain → 동일 offline P2 공식 API/CLI/worker 여정 → P3 실제 장애/복구/RPO/RTO·고정
전체 RC를 수용해야 한다. 첫 팀 배포판은 미완료이며 기존 승인 범위는 반복해서 묻지 않는다.

## v0.352 원래 생성 입력의 순환 해소

[설계](runtime-sandbox-original-oci-v0352.md)/[검증](../evidence/runtime-sandbox-original-oci-v0352-2026-10-06.json).
guard를 삭제하지 않고 원래 store 생성 순환과 Go 원문 재인코딩 문제를 해소했다. 기존 이름은 보존하고
새 이름은 명시한다. source/CNI/creator transport의 실제 연결·설치와 CPU/GPU/P2/P3 수용은 남는다.

제품·build manifest8 고정·관련15파일 **598 수집/598 실행/598 통과**·실패/오류/건너뜀0이다.
신규 Python23은 한 번만 포함한다. 원래94/124와 같은 제품 closure의204/124/52 terminal을 대조했다.
마지막 TEST2만 종료 뒤 보정했고 무관한14 TEST는 byte 동일하다. Go native 전체 offline race는
상위73/73 통과(하위 포함408 통과·Python 합계에 미합산)다. 전체377파일 **9,371 수집만**이며
전체 RC는 미실행이다. 초기 dependency/TEST 누락/native/service 거절·중복 시험은 보존/최종 합계 제외다.
service 병렬 거절 원인은 미확정·단독 통과를 actual 부하 수용으로 바꾸지 않는다.
Ruff/format6·mypy5·fresh offline7wheel/31dependency/27console/wheel-only579payload·보호63/11/45/
원래 native43·history를 확인했다. actual cluster/host/GPU/managed DB 효과0·보존35DB 기동/migrate0다.

다음 P1-O3은 pre-store original producer의 인증 transport·실제 전용 CRI 생성 호출/sole creator 설치,
full CPU native/절대 OS·단절/전체 manager crash/Root 복원·철회/경쟁/부하다. 이후 actual GPU allocation/
fence/Open·같은 사용자 LWS 비영 중앙 정산·멀티노드/진척·ETA/중지/drain → 동일 offline P2 공식
API/CLI/worker 여정 → P3 actual 장애/복구/RPO/RTO·고정 전체 RC다. 첫 배포판 미완료·동일 승인 반복 없음.

## v0.351 이력

2026-10-06 v0.351 [사전 OCI 정책·원래 CID 뒤 기대 hash](runtime-sandbox-oci-approval-v0351.md)/
[검증](../evidence/runtime-sandbox-oci-approval-v0351-2026-10-06.json): CID를 알아야 만드는 spec의 hash를
CID 이전 service 조립에 요구하던 결합을 해소했다. 명시 typed 정책을 original receipt/creator lease/
현재 preparation으로 resolve하고 같은 installer/capture/legacy·signed history·중앙 회계를 재사용한다.
관측한 actual 기본 CRI와 현재 bounded profile의 차이를 숨기거나 unsafe incoming spec를 승인 template로
채택하지 않는다. 실제 source producer/독립 OS cgroup 연결은 다음 필수 작업이며 전체 CPU 수용은 아니다.
새 authority/key/journal/회계/Unknown 해제나 반복 반입/승인을 만들지 않는다.

고정 source4·관련12파일/4shard **457 수집/457 실행/457 통과**·실패/오류/건너뜀0·원래71/75/187/
124 모두 terminal exit0다. 전체376파일 **9,348 수집만**이며 전체 RC 회귀는 실행하지 않았다.
신규33은 포함하고 초기26/19/TEST7·집중33은 중복 합계 제외다. Ruff/format4·mypy3·fresh offline7wheel/
31dependency/27console·wheel-only579payload/typed 계약·보호63/11/45/native43/history를 확인했다.
같은 fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0·보존35DB 기동/
migrate0다. actual full CPU/native/OS/GPU/전체 RC는 미수용이다.

다음 P1-O3은 original CRI producer의 승인 OCI/profile·독립 OS cgroup 연결과 actual sole creator 설치/
full CPU first·client/agent/whole manager crash/Root 복원·철회/경쟁/부하다. 이후 actual GPU allocation/
fence/Open·같은 사용자 LWS 비영 중앙 정산/멀티노드/진척·ETA/중지/drain → 같은 offline P2 공식 여정 →
P3 actual 장애/복구/RPO/RTO·고정 전체 RC다. 동일 승인 반복 없음·첫 배포판 미완료다.

## v0.350 이력

2026-10-06 v0.350 [최신 제품 이미지의 실제 pilot 갱신](release-runtime-candidate-v0350.md)/
[검증](../evidence/release-runtime-candidate-v0350-2026-10-06.json): 최신 CPU 준비/복원 코드와 실제
API·worker의 v0.259 배포 간격을 같은 공식 offline/CAS 경로로 해소했다. allowlist에 검토v0.350만
추가하고 인접/개행버전은 거절하며 권한/UID/boot/CAS·비release/archive/회계·Unknown 조건을 유지한다.
Ready4·동일 rerun·설치6module SHA·current TLS health를 실제 확인했다. 불필요한 재승인/기존 반입
반복·새 진단 권위를 만들지 않는다. private adapter 오류를 제품 계약 완화로 해결하지 않았다.

관련6파일/2shard **202 수집/202 실행/202 통과**·실패/오류/건너뜀0·원래 terminal exit0다.
전체375파일 **9,315 수집만**이며 전체 RC 회귀는 실행하지 않았다. static2/mypy1·offline7wheel/
31dependency/27console/578payload·보호63/11/45/native43/역사 raw·같은 fixture host 잔여0을 확인했다.
무관한 pytest 관측1/변경0·보존35DB 기동/migrate0다. 실제 fault 주입/CPU full first/GPU 수용과 다르다.

다음 P1-O3은 actual sole creator/source-control 설치·정상 CRI 승인 OCI/full installed CPU first·native/
absolute OS·client/agent/whole manager crash/Root 복원·철회/경쟁/부하 → actual GPU allocation/fence/Open·
같은 사용자 LWS 비영 중앙 정산/멀티노드/진척·ETA/중지/drain → 같은 offline P2 공식 API/CLI/worker →
P3 actual 장애/복구/RPO/RTO·고정 전체 RC다. 첫 배포판 미완료·동일 승인 반복 없음.

## v0.349 이력

2026-10-06 v0.349 [서명 CPU 소유권의 정리 전용 복원](runtime-sandbox-recovery-v0349.md)/
[검증](../evidence/runtime-sandbox-recovery-v0349-2026-10-06.json): Owned 정리를 종료된 original controller와
새 source/NewAdmission 준비에 의존시키던 결합을 해소한다. 같은 signed bootstrap에 원래 receipt raw를
보존하고 기존 preparation/current/journal에 명시 독립 승인 Root recovery controller를 연결한다.
현재 중앙 AND/native 접근·기존 CAS/회계·Unknown·원래 signed descriptor 불변을 유지하고 새 실행을
금지한다. 새 key/journal/권위·namespace 진입은 없다. 관련682/전체9,305 수집만과 actual/TEST/초기
실패를 구분한다. actual full CPU first/whole manager/native/OS와 GPU/LWS/P2/P3·전체 RC는 남는다.
첫 배포판 미완료·동일 승인 반복 없음·v0.348 최초 관측 실패 부하 원인 미확정을 유지한다.

## v0.348 이력

2026-10-06 v0.348 [원래 source/control 서비스 수명](runtime-sandbox-service-v0348.md)/
[검증](../evidence/runtime-sandbox-service-v0348-2026-10-06.json): 기존 조립을 explicit 원래 handles/layout의
listener4·enrollment/source/launch 수명 객체로 연결한다. 실제 containerd bundle 부모0711과 private
leaf를 구분해 잘못된 조건을 고치되 private pin/current/회계·Unknown 조건을 삭제하지 않는다. 새 회계/
key/journal·namespace 진입은 없다. 관련254 수집·전체9,272 수집만과 actual 결과/TEST 초기 실패를 구분한다.
같은 worker 재시작/metadata RLock를 전체 manager 복구/sole creator 수용으로 바꾸지 않는다. 다음 actual
sole creator 설치/CPU native·독립 OS·단절/복구/부하 → actual GPU/LWS → 같은 offline P2/P3·전체 RC다.
첫 배포판 미완료·같은 승인/완료 diagnostic 반복 없음. 최초10초 관측 실패의 부하 원인은 미확정이다.

## v0.347 이력

2026-10-06 v0.347 [원래 source 게시·CPU 설치 조립](runtime-sandbox-installation-v0347.md)/
[검증](../evidence/runtime-sandbox-installation-v0347-2026-10-06.json): concrete reader가 필요한 신원이
아직 없는 pre-CID 단계의 순환 의존성을 고쳤다. typed installer를 existing original Source.Publish의
accepted receipt/CID·held Connect·bundle pin으로 resolve하고 같은 factory/capture/control/launch를
재사용한다. 가짜 target/양성 callback·first-request 채택·새 key/journal/회계·namespace 진입은 없다.
source unbound 정리와 bind 후 원래 manager custody를 같은 lock으로 분리하며 안전 조건은 유지한다.
관련417 수집·전체9,247 수집만과 실제 terminal·초기 TEST 실패 제외를 검증에 기록한다. 같은 승인/
완료 diagnostic을 반복하지 않는다. 다음 actual sole creator 설치/CPU native·독립 OS·단절/복구 →
actual GPU/LWS 비영 정산/멀티노드 → 같은 offline P2/P3·전체 RC며 첫 배포판은 미완료다.

## v0.346 이력

2026-10-06 v0.346 [원래 실행 worker view·최초/서명 복구](runtime-original-worker-view-v0346.md)/
[검증](../evidence/runtime-original-worker-view-v0346-2026-10-06.json): 최초 실행의 원래 shim view와 설치자
controller view의 상충 조건을 명시 사전 입력·기존 signed original shim으로 해소한다. 새 incoming view 채택,
권한/회계/journal/key·host namespace 진입은 없다. Root/PID1/boot/PID·user/ELF/peer pidfd·현재 중앙 AND와
I/O 중 교체 거절·Known/Owned/Unresolved·Unknown을 유지한다. 관련681 수집·전체9,224 수집만과 실제 결과를
구분한다. TEST-only 보완52 전체 재실행·변경 없는629의 같은 제품4/시험 source 대조와 초기 실패 원문을 기록한다.
첫 팀 배포판 미완료며 다음 실제 sole creator source/control 조립·CPU native/absolute OS/단절 복구 → actual
GPU/LWS 비영 중앙 정산/멀티노드 → 같은 offline P2/P3·전체 RC다. 안전 조건을 삭제하거나 metadata lock를
sole creator 권위로 바꾸지 않는다. 동일 승인·완료한 diagnostic을 반복하지 않는다.

## v0.345 이력

2026-10-06 v0.345 [실제 PID1·controller view·CPU 기한](systemd-manager-pilot-v0345.md)/
[검증](../evidence/systemd-manager-pilot-v0345-2026-10-06.json): 안전 조건을 임의 삭제하지 않고 실제 두
node에서 확인한 잘못된 동일 mount 요구와 ARM PID1 tick0 거절을 보정했다. 원래 signed controller view/
Root/PID·user/boot/ELF·actual thread·same-stream pidfd·현재 중앙 AND/원래 source·회계/Unknown은 유지한다.
inherited parent lock 대기는 owner PID precheck로 막는다. 실제 신원/loader/codec primitive와 원래 CPU
disconnect/timeout/조건부 unit 정리를 확인했지만 source capsule을 full installed first/restore/native/
absolute OS/agent crash·manager 복구/GPU 수용으로 바꾸지 않는다. source8·관련869 수집·전체9,204 수집만·
최종 실제 결과는 검증을 따른다. 이전810 및 초기 TEST/actual 실패는 보존·제외다. 보존35DB 변경0다.
다음 same source/control lifetime의 actual CPU first/restore/native/absolute OS/agent·manager 수용 →
actual GPU/LWS·같은 offline P2/P3·고정 전체 RC다. 새 회계/상태 권위·선택 기능을 만들거나 같은 승인을
반복하지 않는다. 첫 팀 배포판은 미완료다.

v0.345 최종 관련 수집/실행/통과869/869/869·실패/오류/건너뜀0·8shard exit0다. static8/4·fresh offline/
wheel-only·보호/문서·같은 actual fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/
변경0을 확인했다. 전체9,204는 collection-only며 실제 GPU/같은 설치 P2/P3/전체 RC로 올리지 않는다.

## v0.344 이력

2026-10-06 v0.344 [설치된 CPU current producer·최초/서명 복구](runtime-sandbox-current-v0344.md)/
[검증](../evidence/runtime-sandbox-current-v0344-2026-10-06.json): callback boolean을 실제 원래 설치
controller/PID1·UID/GID/capability/native/root·source·인증 OS stream/원래 unit receipt/kernel 조건으로 대체한다.
기존 source/creator lease·State guard·중앙 AND/회계를 공유하며 same credential-free descriptor를 원래 bootstrap에
서명한다. NewAdmission unit 설치와 Known/Owned를 분리하고 writer lock 순서·caller auth 뒤 OS 연결·claim 전
입력 대조를 유지한다. source6·관련19파일/7shard790 수집·전체9,173 수집만·최종 실제 결과는 검증을 따른다.
초기 product9/TEST1/TEST2 실패는 보존·합계 제외다. Root/PID1/OS/native positive를 actual CPU OS 집행/
GPU/pilot 수용으로 올리지 않는다. 첫 배포판 미완료다. 다음 actual CPU OS/agent 중단/원래 manager 복구·
client lifetime/철회/부하/자연 Begin/Finish → actual GPU/LWS·같은 offline P2/P3·고정 전체 RC다.
동일 승인/완료한 descriptor 조립은 반복하지 않는다.

최종 관련 수집/실행/통과790/790/790·실패/오류/건너뜀0·7shard exit0다. static/fresh offline/wheel-only/
보호/문서와 같은 actual fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0을
확인했다. 전체9,173은 수집만이며 actual CPU OS/GPU/pilot/P2/P3 수용으로 올리지 않는다.

## v0.343 이력

2026-10-06 v0.343 [원래 PID1 동일 연결 판독](systemd-private-manager-v0343.md)/
[검증](../evidence/systemd-private-manager-v0343-2026-10-06.json): 별도 소켓 검증+다른 busctl 연결이 아니라
원래 검증한 stream/peer-pidfd와 동일 FD의 OS sd-bus를 기존 deadline reader에 연결한다. 새 D-Bus stack/
unit 변경 API/권한 mint/회계·journal·key를 만들지 않는다. 기존 helper 읽기와 정확한 NoSuchUnit를
transport failure와 분리해 다른 Known/Owned 읽기를 막지 않되 원래 pin·현재 peer·반환/fence 경계는 유지한다.
source2·관련18파일/6shard·전체9,136 수집만·최종 실제 결과는 검증을 따른다. 최초748통과·초기 TEST
오류/보완은 보존·최종 합계 제외다. actual local codec/stream/FD와 fixture root/PID1/unit/native 양성을
분리한다. 첫 팀 배포판 미완료이며 전송 의존성을 전체 provider로 바꾸지 않는다. 다음 signed same-first/
restore 설치 descriptor·concrete native permission/ownership/source·실제 독립 OS/client/manager/철회/
부하/자연 Begin·Finish → actual GPU/LWS·같은 offline P2/P3·전체 RC다. 동일 승인/완료한 조립은 반복하지 않는다.

최종 관련 수집/실행/통과753/753/753·실패/오류/건너뜀0·6shard exit0며 새71은 포함한다.
static/fresh offline/보호·같은 actual fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest
관측1/변경0을 확인했다. 전체9,136 수집만을 전체 RC나 실제 독립 OS 집행 수용으로 올리지 않는다.

## v0.342 이력

2026-10-06 v0.342 [CPU native State·원래 process](runtime-sandbox-process-v0342.md)/
[검증](../evidence/runtime-sandbox-process-v0342-2026-10-06.json): same first/restore와 기존 중앙 AND/
signed journal에 필수 native State 연결을 조립했다. 최초 code-zero Create에서만 original process
marker/원문/receipt를 보존하고 Start/복구는 같은 pidfd·kernel incarnation·cgroup inode/State를 대조한다.
State 재귀를 분리하며 exec/익명 실행 파일을 PID 재사용으로 해석하지 않는다. Known/Owned는 live PID/
새 source를 요구하지 않고 유실은 원래 Unresolved다. 현재 권한/독립 native bit·회계/Unknown을 유지한다.
새 권위·key·회계·양성 provider가 없다. source10·관련17파일/5shard·전체9,065 수집만·실제 결과는 검증을
따른다. 초기64/48/TEST 호출 이름 실패16·보완28통과는 보존·합계 제외다. actual read-only kernel과
fixture positive CPU child/OS/native rights를 구분하며 실제 pause/runc/독립 집행/GPU/pilot 수용은 아니다.
첫 팀 배포판 미완료다. 다음 actual native producer/독립 OS 집행·same client/manager 복구·철회/부하/
자연 Begin/Finish → actual GPU allocation/fence/Open/LWS 정산·다중 노드 → 같은 offline P2/P3·전체 RC다.
필수 dependency를 목표의 좁은 대안으로 바꾸지 않으며 같은 승인/완료한 연결을 반복하지 않는다.
최종 source10·관련 수집/실행/통과682/682/682·실패/오류/건너뜀0·5shard exit0며 새28은 포함한다.
static/fresh offline/보호·같은 actual fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest
관측1/변경0을 확인했다. 전체9,065 수집만을 전체 회귀나 actual 독립 집행 수용으로 올리지 않는다.

## v0.341 이력

2026-10-06 v0.341 [CPU 최초 kernel capture](runtime-sandbox-kernel-capture-v0341.md)/
[검증](../evidence/runtime-sandbox-kernel-capture-v0341-2026-10-06.json): 기존 first/OS installer가 새 CPU
intent의 kernel 신원 필수를 보존하고 원래 첫 효과의 anchor 신원을 같은 signed journal에 기록한다.
anchor→timer는 같은 held handle을 이전하며 원문 없이는 성공 receipt를 쓰지 못한다. 복구에 새로운
capture/신원 채택·새 원장/key/회계·임의 긍정 native bit를 넣지 않는다. 현재 권한/회계/Unknown을 유지한다.
source9·관련11파일/3shard·전체9,037 수집만·실제 결과/static/offline/보호/종료는 증거를 따른다.
초기55통과·새14/10/TEST 이름 실패4·보완4통과는 보존·합계 제외다. actual read-only kernel을 fixture
CPU OS capture/독립 집행/pilot 수용으로 올리지 않는다. 첫 팀 배포판 미완료다.
다음 concrete CPU native State/caller/CID/receipt/permission/ownership/source·State 재귀 분리·실제 독립
OS 집행/복구/부하 → actual GPU/LWS·같은 offline P2/P3·전체 RC다. 완료한 최초 capture·같은 승인은 반복하지 않는다.
최종 관련 수집/실행/통과442/442/442·실패/오류/건너뜀0·3shard terminal exit0며 새14는 포함한다.
static/fresh offline/보호·같은 actual fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest
관측1/변경0을 확인했다. 전체9,037 수집만을 전체 회귀 통과나 실제 독립 집행 수용으로 올리지 않는다.

## v0.340 이력

2026-10-06 v0.340 [원래 CPU kernel 신원 내구 연결](runtime-sandbox-kernel-custody-v0340.md)/
[검증](../evidence/runtime-sandbox-kernel-custody-v0340-2026-10-06.json): 같은 signed journal에 원래 CPU
anchor/cgroup2 snapshot을 단일 observation으로 보존하고 기존 복구/launch gate에서 의무 대조한다.
unit 이름/MainPID/같은 경로 문자열로 새 신원을 채택하거나 native 효과 뒤 소급 기록하지 않는다.
새 회계/원장/key/SQL 없이 원래 current auth/creator lease/중앙 mask·독립 native bit를 유지한다.
source9·관련10파일/3shard·전체9,023 수집만·실제 결과/static/offline/보호/종료는 증거를 따른다.
초기 focused44/52 통과는 보존·합계 제외다. actual read-only kernel과 fixture unit/native rights를 구분한다.
kernel 기록은 실제 독립 집행/실행 권한/물리 반환/fence/정산이 아니다. 첫 팀 배포판 미완료다.
다음 원래 snapshot의 first installer wiring·native State/caller/CID/receipt·CPU concrete permission/
ownership/source·실제 독립 OS 집행/복구/부하 → actual GPU/LWS·같은 offline P2/P3·전체 RC다.
완료한 kernel 원장/gate 조립과 동일 승인은 반복하지 않는다.
최종 관련 수집/실행/통과428/428/428·실패/오류/건너뜀0·3shard terminal exit0며 새54는 포함한다.
static/fresh offline/보호·같은 actual fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest
관측1/변경0을 확인했다. 전체9,023 수집만과 구분하고 actual 독립 집행/CPU/GPU grant를 주장하지 않는다.

## v0.339 이력

2026-10-06 v0.339 [원래 CRI control 실패 진단](runtime-cri-control-diagnostic-v0339.md)/
[검증](../evidence/runtime-cri-control-diagnostic-v0339-2026-10-06.json): generic Finish `error`만 반복 재시험하지
않도록 같은 consumed session의 첫 고정 단계/시간을 local frozen record로 보존한다. 원문/예외/PID/자격은 담지 않고
읽기만 한다. 권한/처리 결과/5초 timeout·원장·회계를 유지한다. 진단을 native 권위나 durable history로 올리지 않는다.
source2·관련8파일/3shard·전체8,969 수집만·최종 실제 결과와 초기 실패/overlay/보완 진단은 증거를 따른다.
처음 Begin 실패·Finish 역사 원인은 해결되지 않았다. 다음 concrete CPU native/kernel/OS reader 연결과
자연 실패의 실제 단계·client lifetime/manager 복구/부하 → actual GPU/LWS → 같은 offline P2/P3·전체 RC다.
첫 팀 배포판은 미완료이고 actual host runtime/GPU/보존35DB 변경0·완료한 조립/같은 승인은 반복하지 않는다.
최종 관련 수집/실행/통과171/171/171·실패/오류/건너뜀0·3shard exit0다. static/fresh offline/보호와 actual
fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0을 확인했다. 새14는 포함한다.
전체8,969건은 수집만이며 기존 자연 Begin/Finish 원인 해결을 의미하지 않는다.

## v0.338 이력

2026-10-06 v0.338 [CPU OS deadline·준비/실행 분리](runtime-sandbox-deadline-install-v0338.md)/
[검증](../evidence/runtime-sandbox-deadline-install-v0338-2026-10-06.json): claim 전 독립 deadline과 journal 후
OS installer의 순환을 효과 없는 준비 custody와 실제 Create/Start로 분리했다. 원래 CPU plan/exact OCI cgroup·
같은 OS reader/installer/gate/서명 bootstrap/원장을 재사용하며 실제 native 독립 bit는 계속 필수다.
first node/receipt를 효과 전에 보유하고 resolver 전 같은 gate를 연결한다. 손실/교체는 Unresolved를 유지한다.
권한 완화·별도 회계/key/원장·자동 OCI rewrite는 없다. legacy policy hash/record와 현재 중앙 auth를 보존한다.
source16·관련49파일/10shard·전체8,955 수집만·최종 실제 결과/static/offline/보호/actual-host 종료는 증거를 따른다.
초기 TEST 오류와 제품 gate 연결 순서 결함/진단은 보존·제외한다. 실제 OS/pilot 수용이나 GPU 정산은 아니다.
다음 concrete CPU native State/caller/CID/receipt/kernel/OS invocation·독립 집행/실패/철회/재시작 → 실제
client/manager/역사 실패 RC → actual GPU/LWS → 같은 offline P2/P3·고정 전체 RC다. 첫 배포판은 미완료다.
현재 대상/OS 영향/승인 범위를 실제 설치 전 대조하며 동일 승인은 반복하지 않는다.
재검증 반영 관련 수집/실행/통과2,014/2,014/2,014·실패/오류/건너뜀0·10shard exit0다. 첫 고정본은
2,013통과/Go Finish 실패1이며 같은 source 단독 launch27 재시험27통과를 함께 기록한다. 원인/반복 부하 검증은
미완료다. static/fresh offline/보호·actual fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest
관측1/변경0을 확인했다. 새 OS42는 관련135에 포함하며 전체8,955 수집만과 구분한다.

## v0.337 이력

2026-10-06 v0.337 [CPU 최초 중앙 조회·서명 복구](runtime-sandbox-central-install-v0337.md)/
[검증](../evidence/runtime-sandbox-central-install-v0337-2026-10-06.json): 같은 first factory/authority/handler/source
입력·signed bootstrap를 연결한다. 별도 회계/key/journal 없이 원래 member/peer/reference와 credential 없는
목적지를 보존한다. 복구 중 목적지 변경 경쟁은 wrapper 후 signed descriptor 재대조로 거절한다.
같은 목적지의 자격 회전은 허용하되 현재 auth/native/caller를 검사하며 중앙 policy를 OS/fence 권위로 올리지 않는다.
source7·관련18파일·전체8,908 수집만·최종 실제 결과/초기 실패/offline/보호/실제 host 종료 범위는 증거를 따른다.
이전 v0.336 ordinary 종료 점검은 isolated shell 범위였고 raw를 수정하지 않은 채 현재 actual-host 재확인으로 보완한다.
다음 CPU allocation-free deadline plan/exact cgroup과 기존 OS reader/installer/서명 custody·준비/실행 분리다.
claim 전 deadline과 journal 후 installer의 순환을 권한 완화나 별도 journal로 해결하지 않는다.
concrete native/OS·실제 client 수명/manager 복구/역사 실패 RC 부하 → actual GPU/LWS → 같은 offline P2/P3·
전체 RC는 미완료다. 첫 팀 배포판 미완료이며 완료한 central first/restore와 동일 승인은 반복하지 않는다.
최종 관련 수집/실행/통과757/757/757·실패/오류/건너뜀0·6shard exit0다. static/fresh offline/보호·같은 실제
fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0을 확인했다.

## v0.336 이력

2026-10-06 v0.336 [CPU 최종 중앙 권한](runtime-sandbox-permissions-v0336.md)/
[검증](../evidence/runtime-sandbox-permissions-v0336-2026-10-06.json): CPU는 별도 service/회계/journal이 아닌
같은 permission API·중앙 current mask·기존 custody/guard를 사용한다. 원래 member와 execution hash를 구분하고
중앙 policy를 OS deadline/fence로 승격하지 않는다. Known/Owned에 vanished NewAdmission을 재요구하지 않고
현재 operator 권한은 계속 검사한다. pending intent는 Owned로 낮추지 않으며 no-store 누락도 보완했다.
source7·관련17파일/6shard·전체8,877 수집만·최종 결과/초기 실패/보호/offline/종료는 연결된 증거를 따른다.
최종 관련 수집/실행/통과726/726/726·실패/오류/건너뜀0·6shard exit0다. 초기 focused45/38/실패7과 별도
진단1실패는 보존·제외한다. 이번 pytest/새 /tmp PG/native fixture 잔여0·무관한 pytest 관측0/변경0이다.
다음 원래 최초 installer/restore의 CPU central+concrete native current·실제 cgroup/독립 OS deadline/kernel 연결,
실제 reply/caller 수명·원래 manager 복구/역사 실패 RC 부하 → actual GPU-LWS/같은 offline P2/P3·고정 전체 RC다.
같은 승인·완료한 adapter를 반복하지 않으며 actual pilot/host/GPU/보존35DB 변경0·첫 배포판 미완료다.

## v0.335 이력

2026-10-06 v0.335 [CPU source→최초 실행](runtime-sandbox-launch-v0335.md)/
[검증](../evidence/runtime-sandbox-launch-v0335-2026-10-06.json): 별도 factory/회계/authority 없이 기존 first/
precreate/control/launch owner/claim/bootstrap/journal을 재사용한다. 구성된 CPU Publish만 metadata를 ACK하고
미구성 source는 거절한다. admission/Owned/Known과 원래 lease→metadata mutex를 구분한다. 새27 통과·관련41파일/
전체8,820 수집만·offline/보호/초기 실패·종료 결과는 증거를 따른다. ACK/exit는 반환/fence/Unknown 해제가 아니다.
다음 concrete CPU 권한/독립 OS deadline/kernel installer·실제 native reply/caller 수명/원래 manager 복구·
역사 enrollment/Finish 실패 RC 부하 → 실제 GPU-LWS/같은 offline P2/P3·고정 전체 RC다. 첫 배포판 미완료이며
실패의 재검증을 근본 원인 해결로 표시하지 않는다. 동일 승인·완료한 source/first 조립을 반복하지 않는다.
최종 source10 관련 수집/실행/통과1,636/1,636/1,636·실패/오류/건너뜀0·8shard exit0다.
초기 source8의1,636실행/1,635통과/실패1(관측10초)과 보완 focused2는 제외한다. TEST client/관측 cap만60초로
보완하고 실패 cleanup에 정상 Finish를 넣었으며, 제품 deadline·권한/current은 유지한다.
이번 pytest/새 /tmp PG/native fixture 잔여0·무관한 pytest 관측1/변경0이다.

## v0.334 이력

2026-10-06 v0.334 [CPU first custody·기존 bootstrap/journal](runtime-sandbox-provision-v0334.md)/
[검증](../evidence/runtime-sandbox-provision-v0334-2026-10-06.json): 기존 CPU/GPU one-shot claim/key/서명 bootstrap/
dispatch를 공유한다. source 등록/ACK와 native 권한을 분리하고 부분 실패 원문/Known/Unresolved/current/복구-only를
유지한다. 중복 회계/journal/SQL·양성 provider·새 PID adoption을 만들지 않는다. 동일 metadata 검사는 shared
policy binding으로 이동했고 Owned에 vanished image/source를 새 입장 조건으로 붙이지 않는다.
다음 CPU post-Start/image/OCI·post-mount 최초 authorizer/deferred inputs → 같은 factory/precreate/control/launch
owner/source Publish·운영 CPU permission/독립 OS deadline/kernel·원래 manager 전체 복구/역사 실패 RC 부하다.
actual GPU/LWS/P2/P3·고정 전체 RC는 여전히 필수다. local first factory가 실제 pause/GPU 수용은 아니다.
최종 관련·전체8,793 수집만·offline/보호·종료 결과는 증거를 따른다. 같은 승인/완료한 first custody는 반복하지 않는다.
최종 관련40파일 수집/실행/통과1,609/1,609/1,609·실패/오류/건너뜀0·7shard exit0다.
이번 fixture pytest/새 /tmp PG/native controlfixture 잔여0·무관한 pytest 관측1/변경0을 확인했다.
v0.333 CPU Finish 및 역사 간헐 실패의 원인은 미확정이며 이번 독립 구현의 통과로 면제하지 않는다. 첫 배포판 미완료다.

## v0.333 이력

2026-10-05 v0.333 [CPU 원래 source 등록](runtime-sandbox-source-v0333.md)/
[검증](../evidence/runtime-sandbox-source-v0333-2026-10-05.json): 기존 enrollment/source/record CAS·worker/drain을
재사용한다. CPU 원래 receipt·Pod UID·실제 CID를 GPU allocation으로 위장하지 않는다. ACK 유실/소모된 Begin/
원문/권한 검사를 유지한다. CPU Publish는 endpoint metadata 보존 뒤 거절하며 native 준비 완료가 아니다.
다음은 CPU image/OCI·post-mount first factory/launch owner·concrete current/독립 deadline/kernel·기존 복구다.
actual GPU/LWS/P2/P3/RC 부하와 역사 실패는 미완료이며 전체8,744 수집은 전체 통과가 아니다. 같은 승인은 반복하지 않는다.
이번 최초 고정 core277/276/실패1(CPU Finish ACK 거절)의 원문과 분리 진단1통과를 구분하며 근본 원인은 미확정이다.
독립 CPU factory 조립을 계속할 수 있으나 실제 설치/RC 부하·지연/manager 복구 수용 조건은 그대로 유지한다.
동일 source 재검증 후 최종 관련1,431/1,431/1,431·실패/오류/건너뜀0이며 최초 실패를 성공으로 소급하지 않는다.

## v0.332 이력

2026-10-05 v0.332 [CPU CRI 실행·kernel 인증 연결](runtime-sandbox-cri-v0332.md)/
[검증](../evidence/runtime-sandbox-cri-v0332-2026-10-05.json)은 기존 CPU target/ScopedRunc/guard/dispatch/journal을
재사용한다. GPU allocation/provider를 CPU에 위장하지 않는다. NEW의 phase를 같은 호출의 Known 뒤 낮추지 않고,
후속 Known/Owned에는 vanished graph를 재요구하지 않되 현재 권한 철회는 계속 거절한다.
CPU handler는 일반 callback을 금지하고 original held pidfd/caller 인증을 resolver 전에 수행한다. 새 회계/journal/SQL은 없다.
다음은 original sandbox source/Pod UID plan·post-mount CPU first factory/launch owner의 운영 조립과 concrete CPU
current/독립 deadline/kernel custody다. 이번 이미 bound handler 인증을 최초 provisioning 권한으로 올리지 않는다.
완료한 CRI 연결·동일 승인을 반복하지 않으며 actual GPU/LWS/P2/P3/전체 manager 복구/RC 부하와 역사 실패는 미완료다.
최종 관련35파일 수집/실행/통과1,406/1,406/1,406·실패/오류/건너뜀0을 확인했다.
전체8,719 수집은 전체 통과가 아니고 local C ELF/fixture native 권한은 실제 runc/GPU 수용이 아니다. 첫 배포판은 미완료다.

## v0.331 이력

2026-10-05 v0.331 [Finish ACK 유실·drain 검증](runtime-finish-loss-v0331.md)/
[검증](../evidence/runtime-finish-loss-v0331-2026-10-05.json): 제품 current/5초 deadline/중앙 회계/journal은
유지한다. 이미 받은 metadata Finish의 ACK timeout이 native 취소/재실행/반환 권위가 아님을 실행 시험으로
확인한다. 같은 member worker 재시작도 소모된 Begin을 재개하지 않는다. 근본 원인 미확정인 역사 실패는 보존한다.
진단 36/250의 통과를 원인 해결로 표시하지 않는다. 원본 관련 회귀의 최종 수는 새 증거를 따른다.

진행 조건을 구분한다. 독립 CPU owner/plan/installer의 로컬 조립은 계속하며, 간헐 실패의 원인·부하/지연·
원래 manager 수명/복구는 actual 설치/RC 수용의 gate로 남긴다. 재현되지 않는 동일 진단의 무기한 반복이나
독립 구현 전체 대기는 추가 완료 조건으로 만들지 않는다. 이것은 검증 면제/current 완화가 아니다.
actual GPU/LWS/P2/P3·최종 전체 RC는 여전히 필수이며 첫 팀 배포판은 미완료다. 동일 승인은 반복하지 않는다.

## v0.330 이력

2026-10-05 v0.330 [원래 pause source 연결](runtime-pause-source-v0330.md)/
[검증](../evidence/runtime-pause-source-v0330-2026-10-05.json)은 원래 store의 역할을 같은 기존 transport/compiler에
연결한다. GPU 앱과 pause의 identity/current/role을 분리하되 새 등록·회계·journal이나 default runc 권한은 없다.
완료한 native producer/store selector·같은 paired build와 동일 승인은 반복하지 않는다. 다음은 독립 CPU Python
owner/Pod UID plan/installer·원래 image/config/OCI·concrete native current/deadline/kernel custody의 조립과 actual
scoped CPU 수용이다. 이어 기존 manager 복구/GPU provider/실제 GPU-LWS/P2/P3·최종 전체 RC를 마친다.
전체 수집/관련 실행·로컬 fixture/실제 pilot을 구분하며 첫 배포판은 미완료다.
최신 관련1,189실행/1,187통과·실패2로 회귀는 미수용이다. 먼저 원래 metadata Finish/Owned 종료/stop 경쟁을
재현·수정하고 같은 회귀를 수용한다. 독립 idle 재실행의 통과로 초기 실패를 숨기거나 current/timeout을
완화하지 않는다. 그 뒤 CPU owner/installer를 이어간다.

## v0.329 이력

2026-10-05 v0.329 [pause CPU 실행 연결](runtime-sandbox-execution-v0329.md)/
[검증](../evidence/runtime-sandbox-execution-v0329-2026-10-05.json)은 가짜 GPU allocation 없이 별도 CPU/image/OCI
policy를 같은 original member/creator lease·기존 guard/ScopedRunc/signed journal에 연결한다. 신규 positive reader/
회계/journal/SQL 없이 intent→I/O→result의 한 시도와 Owned/Known/Unresolved 복구를 유지한다.
CPU profile의 mounts/capability 없는 지원 범위와 실제 upstream 기본 OCI/production hook 미연결을 구분한다.
이미 승인된 동일 범위는 다시 묻지 않으며 latest status의 다음 필수만 이어간다. actual GPU/LWS/P2/P3와 전체
manager/독립 native provider 수용이 남았고 첫 배포판은 미완료다. 전체8,667 수집은 전체 통과가 아니다.

## v0.328 이력

2026-10-05 v0.328 [pause 중앙 준비·원래 sandbox 신원](runtime-sandbox-member-v0328.md)은 GPU 앱의 allocation/CID를
pause 준비의 순환 조건으로 쓰지 않는다. 닫힌 typed target/profile과 같은 중앙 current/권한/예약/Credit/locks·
원래 store와 TLS owner graph·동일 lease를 유지하고 양성 CPU/native default를 만들지 않는다. 실패 latch의 lock 안
고정·원문 보존을 시험한다. [검증](../evidence/runtime-sandbox-member-v0328-2026-10-05.json)의 최종 결과와 초기
sandbox EPERM/focused/전체 수집을 구분한다. native pause 설치/실행 권한·bounded CPU/OCI/image와 전체 manager
기존 bootstrap/journal 복구→실제 GPU/LWS/P2/P3가 남는다. 동일 승인은 반복하지 않으며 첫 배포판은 미완료다.

## v0.327 이력

2026-10-05 v0.327 [GPU 앱 CID-owned shim·같은 build pair](runtime-grouping-v0327.md)는 daemon과 shim의 두
grouping 지점을 함께 분리한다. 앱이 pause endpoint/lifetime을 재사용하는 결합을 분리한다.
원래 SandboxID/OCI·current/graph/lease/first factory/중앙 회계는 유지하고 pause GPU0/default runc 권한은 만들지 않는다.
공식 offline paired 빌드로 private 수작업에 의존하는 artifact 불일치를 줄인다.
[검증](../evidence/runtime-grouping-v0327-2026-10-05.json)의 native/upstream/fresh offline·전체 수집/실제 회귀를 구분한다.
다음 pause 독립 준비/current/CPU OCI/image/권한·운영 installer/native provider·manager 기존 bootstrap/journal 복구·
RC 부하→실제 GPU/LWS 비영 정산/다중 노드→같은 offline P2/P3다. 동일 승인은 반복하지 않는다. 첫 배포판은 미완료다.

## v0.326 이력

2026-10-05 v0.326 [원래 Pod UID 계획→실제 CID 등록](runtime-daemon-enrollment-v0326.md)은 생성 전에 아직 없는
CID를 요구하던 순환을 없앤다. 독립 plan/필수 installer builder·same lease/current/graph/CAS를 유지하며
fake CID/새 양성 권위/중복 회계기를 만들지 않는다. 기존 stale CID record는 새 등록으로 우회하지 않는다.
[검증](../evidence/runtime-daemon-enrollment-v0326-2026-10-05.json)의 최종 관련 회귀/전체 수집/native/offline을 구분한다.
actual pilot/GPU/보존35DB 변경0이다. 다음 필수는 sandbox/app 권한 분리·실제 installer/native provider/manager
held resources·기존 bootstrap/journal 복구/RC 부하→실제 GPU/같은 LWS 비영 정산/다중 노드→같은 offline P2/P3다.
동일 승인을 반복하지 않고 선택 기능으로 종료를 미루지 않는다. 첫 배포판은 미완료다.

## v0.325 이력

2026-10-05 v0.325 [원래 store와 현재 member 연결](runtime-member-identity-v0325.md)은 P1-O3/R2/R5의 로컬 증분이다.
중앙 준비 자료↔원래 CID/sandbox/Pod receipt↔현재 LWS/Pod owner를 같은 기존 member에 연결한다. Ready를
pre-Create 조건으로 삼지 않으며 최초 factory/claim의 current와 기존 Owned 진단/정리를 분리한다.
권한/current/CAS/중앙 회계/불확실한 원래 이력 보존은 완화하지 않는다. exact 최종 시험/native/offline 수준은
[검증](../evidence/runtime-member-identity-v0325-2026-10-05.json)을 우선한다. actual pilot/GPU/보존35DB 변경0이다.
다음 운영 CID enrollment·sandbox/app 구분·전체 manager 복구/RC 부하→allocation/Open/scoped 설치→실제 GPU/
같은 LWS 비영 정산/다중 노드→동일 offline P2/P3·전체 RC다. 동일 승인은 반복하지 않으며 첫 배포판은 미완료다.

## v0.324 이력

2026-10-05 v0.324 [중앙 member 준비·source idle 분리](runtime-member-preparation-v0324.md)는 생성 전 준비에서
이미 실행된 Ready/CID 관측을 요구하는 순환을 피하고 기존 권한/예약/Credit/locks의 원래 LWS UID/rank template을
읽는다. 준비 자료를 실제 Pod/CID 인증이나 native 양성 권위로 바꾸지 않는다. source idle polling만 member lock/lease와
분리하고 요청/publication의 full current·held handle/record pin·accepted metadata Finish는 유지한다. 안전 경계는 낮추지 않는다.
기준 행동 실패2와 최종 수·offline/hash는 [검증](../evidence/runtime-member-preparation-v0324-2026-10-05.json)을
우선한다. 최종 관련492통과·offline console27/wheel-only26module/561payload이며 전체8,417은 수집만이다.
native unchanged/이번 재시험0·pilot/GPU/보존35DB 변경0다. 과거 병렬 지연의 전체
원인 해결은 아니다. 다음 원래 container store CID/role/sandbox↔현재 실제 Pod owner UID/rank→같은 installer·
sandbox/app·전체 manager 복구·RC 부하 수용→allocation/Open/scoped 설치→실제 GPU/같은 LWS 정산/다중 노드→
동일 offline P2/P3·고정 전체 RC다. 준비 read/idle 분리·동일 승인은 반복하지 않는다. 선택 기능으로 종료를 미루지 않는다.

## v0.323 이력

2026-10-05 v0.323 [원래 ShimInstance receipt](runtime-daemon-endpoint-v0323.md)는 Start 뒤에만 존재하는
endpoint를 같은 경로로 전달하여 설치 전 filesystem/opaque callback 의존을 없앴다. 독립 정책·same lease/current·
원래 bootstrap/socket identity·전후 receipt 검사는 유지한다. v2는 필수이며 discovery/재채택/중복 회계는 없다.
최종 수·중간 실패는 [검증](../evidence/runtime-daemon-endpoint-v0323-2026-10-05.json)을 우선한다. 전체8,387은 수집만,
actual pilot/GPU/보존35DB 변경0다. driver Finish 보완/재실행 통과를 병렬 정체 원인 해결로 올리지 않는다.
다음 중앙 UID/CID 운영 enrollment·sandbox/app 분리·전체 manager 수명/복구·부하 재현→allocation/Open/scoped 설치→
실제 GPU/동일 LWS 정산/다중 노드→동일 offline P2/P3·전체 RC다. 선택 기능·동일 승인을 반복하지 않는다.

## v0.322 이력

2026-10-05 v0.322 [원래 daemon 공급 통신→같은 Python owner](runtime-daemon-bridge-v0322.md)는
고정 plugin의 LocalSource·원래 kernel-pinned 통신·기존 중앙 program/archive capture와 first owner를 연결한다.
새 양성 권한 provider/allocator/회계/key/journal/SQL/console은 없고 기존 CAS/current/lease/one-attempt를 유지한다.
준비 중간 owner 가시성과 metadata→creator lease 잠금 순서를 barrier 시험으로 검사했다.
metadata 침묵/Finish/ACK/pidfd를 GPU 반환/Unknown 해제로 올리지 않는다. source owner 교체는 같은 process/member다.
native 검증 leaf261/race·upstream 연결 leaf10·두 architecture static daemon/shim·offline console27/wheel-only
23module/558payload·전체8,357 수집만과 관련 회귀의 최종 결과는
[검증](../evidence/runtime-daemon-bridge-v0322-2026-10-05.json)을 우선한다. actual pilot/GPU/보존35DB 변경0다.
다음은 원래 운영 member enrollment/endpoint receipts·sandbox/app grouping/권한·전체 manager 수명/복구→
allocation/Open/offline scoped 설치→실제 GPU/같은 LWS 정산/다중 노드→동일 offline P2/P3·고정 전체 RC다.
완료한 transport/capture/same-owner 조립·동일 승인은 반복하지 않으며 선택 기능으로 종료를 미루지 않는다.

## v0.321 이력

2026-10-05 v0.321 [원래 daemon 공급 hook·생성 불확실성 보존](runtime-daemon-supply-v0321.md)은
실제 TaskManager 생성 단계에 기존 compiler/owner를 연결하고 생성 오류의 무조건 정리/downgrade 재전송을
전용 source session에서 분리한다. 동일 current/원래 lease/one-attempt·기존 journal/중앙 회계를 유지한다.
새 allocator/권위/key/journal/회계/SQL/console은 없다. 관련165·native 검증 leaf237/race·upstream 연결 leaf9·
전체 daemon/shim 두 architecture static ELF·전체8,333 수집만은
[검증](../evidence/runtime-daemon-supply-v0321-2026-10-05.json)에 있다. actual pilot/GPU/보존35DB 변경0다.
운영 Source 미등록 daemon은 GPU fail-closed이며 fixture/current/Task RPC를 권위/정산/전체 crash 수용으로 올리지 않는다.
다음 실제 Source/Session↔Python owner·sandbox/app 분리/grouping·manager lifetime→allocation/Open/offline
scoped 설치→실제 GPU/같은 LWS 정산/다중 노드→동일 offline P2/P3·고정 전체 RC다.
완료한 hook/보존/같은 승인·metadata를 반복하거나 선택 기능/fixture로 첫 배포판 종료 기준을 낮추지 않는다.

## v0.320 이력

2026-10-05 v0.320 [원래 mount 뒤 인증된 최초 실행 준비](runtime-cri-mount-inputs-v0320.md)는
고정 upstream 생성 순서를 확인해 불필요한 pre-mount rootfs 준비 선행 조건을 없앴다. 이미지 검증 자체는
같은 authenticated held caller의 최초 호출로 이동하며 기존 current/lease/atomic claim/accounting과 one-attempt는 유지한다.
worker mount-view 검사 없이 다른 namespace의 stale tree를 original mounted root로 올리지 않는다.
새 mounter/권위/회계/key/journal/SQL/의존성/console은 없다. 관련991·신규38·native 검증 leaf203/race·offline
console27/wheel-only22module/557payload·전체8,321 수집만은
[검증](../evidence/runtime-cri-mount-inputs-v0320-2026-10-05.json)에 있다. actual pilot/GPU/보존35DB 변경0다.
다음 actual daemon port/원래 OCI·launch owner·sandbox/app 분리·original manager lifetime→allocation/Open/offline
scoped 설치→실제 GPU/같은 LWS 비영 정산/다중 노드→동일 offline P2/P3·고정 전체 RC다.
완료한 post-mount first 연결·동일 승인/metadata를 반복하거나 fixture로 첫 배포판 종료 기준을 낮추지 않는다.

## v0.319 이력

2026-10-05 v0.319 [중앙 원래 실행 내용·CRI 프로그램/이미지 준비](runtime-cri-inputs-v0319.md)는 기존 중앙
현재 권한/정책/plan/예약/Credit과 원래 creator lease/current/bundle·ServingProgram/ImageRootfs를 재사용한다.
가짜 custody hash/실행 grant·새 권위/회계/key/journal/SQL/의존성/console은 없다. 관련943·신규47·native 검증
leaf203/race·offline console27/wheel-only21module/556payload·전체8,283 수집만은
[검증](../evidence/runtime-cri-inputs-v0319-2026-10-05.json)에 있다. actual pilot/GPU/보존35DB 변경0·첫 배포판 미완료다.
다음 actual daemon post-activation 공급 port/handoff/launch owner·sandbox/app 분리·original manager listener/held
handle/custody 수명→독립 allocation/Open/offline scoped 설치→실제 GPU/같은 LWS 비영 정산/다중 노드→동일 offline
P2/P3·고정 전체 RC다. 완료한 중앙 draft/image 준비·같은 승인을 반복하지 않는다. point-in-time 준비를 분산 fence/
actual sole creator/전체 manager crash/GPU 수용으로 올리거나 선택 기능으로 첫 배포판 종료를 미루지 않는다.

## v0.318 이력

2026-10-05 v0.318 [원래 daemon CreateOpts의 전체 요청 공급](runtime-original-create-v0318.md)은 기존
OriginalLaunch/NewNative/current/factory/journal·중앙 회계 경로를 유지한다. 원래 공식 생성 규칙/별도 옵션 정책·
mount/stdio/unknown·불변 snapshot/경쟁/불확실성과 sandbox 자동 등록 거절을 검사한다.
관련111·native 검증 leaf203/race·offline 두 architecture shim ELF/amd64 version·전체8,236 수집만은
[검증](../evidence/runtime-original-create-v0318-2026-10-05.json)에 있다. 실제 pilot/GPU/보존35DB 변경0다.
실제 daemon 공급 port/승인 program/image·sandbox/app 준비·manager 수명 조립은 미완료이며 compiler를
실제 authority/GPU 수용으로 올리지 않는다. 다음 이 실제 조립→allocation/Open/offline scoped 설치→실제 GPU/
같은 LWS 정산/다중 노드→동일 offline P2/P3·고정 전체 RC다. 완료한 compiler/late owner/publisher/wire·같은 승인과
metadata를 반복하지 않고 선택 기능·fixture로 첫 팀 배포판 종료 기준을 낮추지 않는다.

## v0.317 이력

2026-10-05 v0.317 [원래 signed bootstrap late CRI owner 복원](runtime-cri-recovery-v0317.md)은
기존 handler/GPU gate/중앙 권한/held shim/listener/journal을 조립하고 새 key/권위/회계/SQL/console을 만들지 않는다.
Known/Unresolved 재실행 없음·권한 교체·32경쟁·source 단절·stop/drain·원래 shim 사망·inspect→dup 경쟁을 검사했다.
관련778·native 검증 leaf166/race·offline console27/wheel-only19module/554payload·전체8,236 수집만은
[검증](../evidence/runtime-cri-recovery-v0317-2026-10-05.json)에 있다. actual pilot/GPU/보존35DB 변경0·첫 배포판 미완료다.
동일 process 서비스 재기동을 전체 manager crash/실제 GPU 수용으로 올리지 않는다.
다음 actual 승인 program/image·원래 CRI 입력의 독립 native request/sole creator/sandbox/app/manager 조립→독점 allocation/
Open·offline scoped 설치→실제 GPU/같은 LWS 정산/다중 노드→동일 offline P2/P3·고정 전체 실행 RC다.
동일 승인/완료한 조립을 반복하거나 선택 기능/fixture로 첫 팀 배포판 종료 기준을 낮추지 않는다.

## v0.316 이력

2026-10-05 v0.316 [원래 launch 서비스/record 원자 발행](runtime-original-launch-owner-v0316.md)은 기존 scheduler/
원래 kernel creator/lease·installed client/control/factory를 재사용하고 새 승인/권위/회계/journal/key/SQL/console을 만들지 않는다.
현재성과 exact metadata CAS·목적지 사전 검사·stop/drain을 검증했다. 관련273·native 검증 leaf166/race(보조1별도),
offline console27/wheel-only18module/553payload·전체8,216 수집만은
[증거](../evidence/runtime-original-launch-owner-v0316-2026-10-05.json)에 있다. actual pilot/host/자격/GPU 변경0·첫 배포판 미완료다.
동일process 서비스 재기동을 full manager crash/GPU 수용으로 올리지 않는다. 다음 실제 approved program/CRI 입력의
독립 승인 request/actual creator 조립·signed bootstrap late lifecycle 복원/sandbox/app 준비→독점 allocation/Open·
offline bundle/scoped 설치→실제 GPU/같은 LWS 정산/다중 노드→동일 offline P2/P3·고정 전체 실행 RC다.
동일 승인/완료한 scheduler/publisher/wire를 반복하거나 선택 기능·fixture로 종료 기준을 낮추지 않는다.

## v0.315 이력

2026-10-05 v0.315 [runnable original-manager shim/설치 연결 입력](runtime-installed-shim-v0315.md)은 원래 Task/
manager/Group/control/회계 경로를 재사용하며 incoming request 승인/default fallback·새 journal/권위/회계기를 만들지 않는다.
고정 private record·원래 kernel peer/current·shutdown 정리를 검사한다. 관련 Python78·native 검증 leaf166/race(보조1별도),
offline runnable static ELF 두 architecture/amd64 version·전체8,203 수집만은
[증거](../evidence/runtime-installed-shim-v0315-2026-10-05.json)에 있다. actual pilot/host/runtime/자격/GPU 변경0·첫 배포판 미완료다.
다음 actual creator의 승인/group origin/control 수명·record 공급/원래 복원·sandbox/app 준비→독점 allocation/Open·
checksummed offline native bundle/scoped 설치→실제 GPU/같은 LWS 비영 정산/다중 노드→동일 offline P2/P3·고정 전체 RC다.
같은 승인/완료한 entrypoint/lookup/metadata를 반복하지 않고 선택 기능·fixture로 종료 기준을 낮추지 않는다.

## v0.314 이력

2026-10-05 v0.314 [원래 승인 전달·CID별 생성/공유 origin](runtime-cri-original-launch-v0314.md)은 original upstream startup/
grouping 계약을 따르며 InitFn의 이른 Connect·first-client snapshot 채택과 shared lease/native mutex 교착을 피한다.
기존 factory/owner/중앙 권한/journal/회계를 재사용하고 같은 kernel pidfd를 보존하며 새 권위/회계/authority lock을 만들지 않는다.
최종 관련224·native leaf123/race·전체8,203 수집만·offline console27·source/초기 실패 구분은
[검증](../evidence/runtime-cri-original-launch-v0314-2026-10-05.json)에 있다. actual pilot 접촉/변경0·첫 배포판 미완료다.
다음 actual creator의 original approval/group origin/control/custody·runnable entrypoint/복원·sandbox/app 준비·allocation/Open·
scoped 설치→실제 GPU/같은 LWS 비영 정산/다중 노드→동일 offline P2/P3·고정 전체 실행 RC다. 동일 승인과 완료한 lookup/
handoff/control/metadata를 반복하지 않는다. 선택 기능이나 fixture로 첫 팀 배포판 종료 기준을 낮추지 않는다.

## v0.313 이력

2026-10-05 v0.313 [실제 Task API/plugin·원래 owner 연결](runtime-cri-native-owner-v0313.md)은 기존 Task service/manager를
대체하지 않고 original request 전체와 원래 연결/peer/owner를 사용한다. default BinaryName 실행을 최초 factory 뒤의 검사로
미루지 않으며 native 지연을 무활동 timeout으로 종료하지 않는다. 원래 journal/현재 권한/중앙 회계와 실패·복원 경로는 유지한다.
관련 Python196·native leaf87/race 통과와 전체8,175 수집만·offline console27·실제/fixture 구분은 검증 JSON에 있다.
이번 actual pilot 접촉/변경0이며 library/oracle/metadata ACK가 실제 GPU 수용은 아니다.
다음 actual creator launch/request/control handoff·production entrypoint·grouped CID/원래 복원→독점 allocation/Open/scoped 설치다.
같은 승인/완료한 decoder/plugin/control/hook/metadata를 반복하지 않는다. exact 영향/권한/자격 목적지/restart/rollback을 기존 승인과
대조한 뒤 실제 GPU 전체 반환/같은 LWS 정산/다중 노드→동일 offline P2 공식 여정→P3 배포/장애/upgrade/복구/RPO/RTO·고정
전체 RC를 수용한다. 선택 기능 없이 첫 팀 배포판 목표를 유지하며 아직 미완료다.

## v0.312 이력

2026-10-05 v0.312 [native pre-Create hook/Python 소유 수명](runtime-cri-precreate-hook-v0312.md)은 upstream Task method를
교체하지 않고 생성 전에 원래 origin을 준비한다. 원래 lease를 다른 worker 대기 동안 잡지 않으며 기존 auth/factory/journal/
중앙 경로를 재사용한다. Python 관련185·native leaf37/race 통과·전체8,164 수집만이며 실제 권위/GPU/정산 수용은 아니다.
승인된 GET으로 제품4개 Deployment의 선언 v0259/Ready1을 확인하고 최신 문서의 과거 v0244 표기를 정정했다. 변경0이다.
다음은 production decoder/plugin 등록과 원래 owner 제어 연결·grouped CID/복원→독점 allocation/Open/scoped 설치다.
같은 승인/hook/metadata를 반복하지 않고 기존 승인에 exact 변경 영향/자격 목적지/restart/rollback을 대조한다.
실제 GPU 전체 반환/같은 LWS 비영 정산·다중 노드→동일 offline P2 공식 사용자 여정→P3 배포/장애/upgrade/복구/RPO/RTO·
고정 전체 RC의 첫 팀 배포판 범위는 유지한다. compiled archive/fixture로 실제 수용을 대신하지 않는다. 첫 배포판은 미완료다.

## v0.311 이력

2026-10-05 v0.311 [최초 CRI 인증과 factory 연결](runtime-cri-first-create-v0311.md)은 이미 있는 journal을 요구하던
인증기의 최초 생성 순환 의존을 해소한다. kernel caller/closed routing을 handoff/claim 전에 검증하고 기존 factory 내부에서도
중앙 I/O 전후 caller/origin/policy를 검사하며 같은 journal/중앙 reader의 기존 인증기로 전환한다. 새 권위/store/key/회계는 없다.
관련45파일1,713통과·신규43·전체341파일8,157 수집만·offline console27/wheel-only14module/549payload·보호 자료/최종 process0이다.
actual pilot 접촉/변경0이며 fixture creator/current/정책/OS/BPF/GPU를 실제 설치·allocation/fence/반환/LWS 정산으로 올리지 않는다.
다음 actual pre-Create hook·승인 OCI/rootfs/mount/CNI·독점 allocation effect/result/Open/scoped CRI → 실제 GPU/전체 반환/같은
LWS 비영 정산·다중 노드·동일 설치 P2 공식 여정·P3 배포/장애/upgrade/복구/RPO/RTO·고정 전체 RC다. 정확한 영향/권한/
product operator 자격 목적지/rollback을 기존 승인에 대조하며 같은 승인은 반복 요청하지 않는다. 첫 팀 배포판은 아직 미완료다.

## v0.310 이력

2026-10-05 v0.310 [최초 CRI shim 신원 연결](runtime-cri-origin-v0310.md)은 original manager의 pre-Create endpoint를
기존 handoff/factory/중앙 권한에 연결하고 같은 signed bootstrap에 원래 identity를 보존했다. Create 중 Connect를 피하고
재시작 시 새 PID를 채택하지 않는다. 새 권위/store/key/회계는 없으며 원래 Unknown/usage/release/원장/Credit을 유지한다.
관련44파일1,670통과·신규58 포함·전체340파일8,114 수집만·offline console27/wheel-only14module/549payload다.
actual 두 helper의 자기 default shim 진단2exec/source excerpt2exec는 전체 origin/manager/CRI 설치나 GPU 수용이 아니다.
초기 실패5회 포함9exec/Connect5·변경0과 [원래 증거](../evidence/runtime-cri-origin-v0310-2026-10-05.json)를 구분한다.
다음 actual pre-Create hook·최초 caller 인증/OCI·독점 allocation/Open/scoped CRI → 실제 GPU 전체 반환·같은 LWS 비영 정산/
다중 노드·사용자 P2 여정·P3 장애/배포/복구·고정 전체 RC로 진행한다. exact 영향/권한/자격 목적지/rollback을 기존 승인에
대조하며 같은 승인은 반복 요청하지 않는다. 첫 팀 배포판 범위는 유지하고 아직 미완료다.

## v0.309 이력

2026-10-05 v0.309 [최초 중앙 권한 연결](runtime-initial-permissions-v0309.md)은 신규 intent-v2 claim 전의 중앙
조회와 journal 뒤 기존 reader를 연결한다. 최초 phase를 복구에 강제하지 않고 Known/Owned·Unknown/중앙 회계·자격
분리를 유지한다. 신규17·관련1,612통과·전체8,056 수집만·offline console27/module12/payload548·보호 자료/최종 process0이다.
actual pilot 접촉/변경0이고 positive provider/GPU는 fixture다. 다음은 실제 sole creator/current allocation issuer의
effect/result·원래 Open과 scoped CRI 배포다. 완료한 최초 중앙 연결/peer/조회/원문 보존·같은 진단/승인을 반복하지 않는다.
exact creator origin/host child/권한/자격 목적지/restart/rollback을 기존 승인에 직접 대조한다. 실제 GPU/전체 반환/같은 LWS
정산·다중 노드·동일 설치 P2/P3·고정 전체 RC까지 첫 배포판 범위를 유지한다. 첫 팀 배포판은 미완료이며 아래는 당시 이력이다.

2026-10-05 v0.308 [CRI 조회 전 인증](runtime-cri-resolution-v0308.md)은 원래 lease/중앙 권한/kernel 검사를 조회
앞까지 연결한다. 새 권위/store/회계를 만들지 않고 두 pidfd와 원래 이력을 보존한다. 신규24·관련1,595통과와 전체8,039
수집만·offline console27/module11/payload548·실제/fixture를 구분했다. 동일 RO helper2exec의 kernel/bundle 읽기는
제품 GPU 수용이 아니다. host/자원/GPU/DB 변경0·보존35DB 기동/migrate0이다. 다음은 실제 sole creator/current issuer의
effect/result·원래 Open 공급과 scoped CRI 배포다. 완료한 조회/peer/원문 보존·같은 진단/승인을 반복하지 않는다.
exact 영향/자격 목적지/restart/rollback은 기존 승인에 직접 대조한다. 실제 GPU/전체 반환/같은 LWS 비영 정산·다중 노드·
동일 설치 P2/P3·고정 전체 RC까지 첫 배포판 범위를 유지한다. 첫 팀 배포판은 미완료이며 아래는 당시 이력이다.

2026-10-05 v0.307 [원래 할당 원문 보존·재전송](runtime-allocation-publication-v0307.md)은 동일 native journal과
기존 outbox/relay·head/ACK를 재사용한다. 최초 open 시각/자원과 journal last raw/head의 exact 일치·현재 권한/boot/clock을
유지한다. 기한 경과로 held allocation/Unknown을 해제하지 않는다. 신규41·관련1,571통과·전체8,015 수집만·offline
console27/payload548·actual pilot 접촉/변경0을 구분했다. 실제 issuer/creator/CRI 배포와 첫 팀 배포판은 미완료다.

2026-10-05 v0.306 [할당 전 실행 준비](runtime-allocation-intent-v0306.md)는 실제 시작 시각을 미리 요구하는
순환 의존을 신규 intent-v2에서 분리한다. 시작/종료 시각 없는 신원으로 원래 journal/bootstrap을 먼저 보존하고 실제
원문은 기존 outbox로 연결한다. 구형 snapshot-v1·현재 권한·native launch/Unknown·불변 원문 시각과 중앙 회계는
유지한다. 준비 때만 allocation/head 선행 조건을 분리하며 실행 조건을 낮추거나 source capability를 승격하지 않는다.
신규52·최종 관련1,530통과와 전체7,974 수집만·offline console27/payload547·실제/fixture 증거를 구분했다.
actual pilot 접촉/변경0이며 실제 provider·첫 팀 배포판은 미완료다. 다음은 같은 원래 journal의 실제 할당 effect/result·
원래 source 발행과 sole CRI creator/current provider의 scoped 배포·GPU/반환/LWS 비영 정산이다. exact 영향/자격 목적지/
restart/rollback은 기존 승인에 직접 대조하고 같은 승인·완료한 준비/peer/IPC/FD/metadata는 반복하지 않는다.
다중 노드·동일 설치 P2/P3·고정 전체 RC의 첫 배포판 범위는 유지한다. 아래는 당시 이력이다.

2026-10-05 v0.305 [원래 CRI shim 신원](runtime-cri-peer-v0305.md)은 peer 주입 포트를 실제 kernel 검사로 연결한다.
숫자 PID 대신 accepted socket의 원래 PID object를 유지하고 기존 중앙 권한/lease/불변 Known/Unresolved를 재사용한다.
새 store/회계/key/권위·자동 shim 채택·미지원 fallback·global runtime 변경은 없다. interpreter/argv를 코드 provenance나
GPU/fence/반환으로 승격하지 않는다. local kernel/fixture와 실제 pilot 수용을 분리한다.
신규48·최종 관련1,417통과와 전체7,922 수집만·offline console27·payload546을 구분하고 보강 전1,410통과는 제외했다.
다음은 actual sole creator/current provider·immutable launcher/kernel 지원·원래 OCI/cgroupfs/image/Secret/mount/CNI·source/
별도 운영자 권한·owner/handler의 scoped 배포다. exact 영향/자격 목적지/restart/rollback은 기존 승인에 직접 대조하고
같은 승인·완료한 peer/IPC/FD/metadata는 반복하지 않는다. actual GPU/전체 반환/같은 LWS 비영 정산·다중 노드·동일 설치
P2/P3·고정 전체 RC의 종료 조건을 유지한다. 아래는 당시 이력이다.

2026-10-05 v0.304 [CRI 소유 서비스](runtime-cri-owner-v0304.md)는 service가 원래 listener/receipt를 보존해
재시작할 수 있게 한다. 새 권위/store/회계 대신 원래 journal·provider를 재사용하며 capacity 제한과 drain을 실제 local
FD/별도 process로 검사한다. head reader PID 보호를 지우지 않고 keyless 원래 outbox 재개로 복구한다.
신규29·최종 관련1,369통과와 전체7,874 수집만·offline console27 및 wheel-only module5를 구분해 기록했다.
원문 SystemdCgroup=true 선언을 무시하거나 global runtime을 변경하지 않는다. 다음은 전용 handler cgroup/첫 OCI/원래 image/Secret/
mount/CNI·실제 sole creator/current provider·production peer와 owner unit의 scoped 배포다. 기존 승인에 exact 영향/권한/
자격 목적지/restart/rollback을 직접 대조하며 같은 승인·완료한 owner/IPC/FD/bundle/명령/TERM/KILL·metadata를 반복하지 않는다.
로컬 service 시험을 actual GPU/전체 반환/같은 LWS 정산으로 축소 해석하지 않으며 다중 노드·동일 설치 P2/P3·고정 전체
RC의 첫 배포판 범위를 유지한다. 아래는 당시 이력이다.

2026-10-05 v0.303 [별도 CRI 호출 연결](runtime-cri-unix-v0303.md)은 매번 journal을 다시 여는 불가능한 경로 대신
기존 영속 owner/handler에 private Unix IPC로 위임한다. 표준 입출력은 호출 context에만 묶고 원래 key/journal/current
권한·Known/Unresolved를 유지한다. 별도 회계/권위/provider·자동 host 설치는 없고 실제 GPU/fence/정산 조건을 낮추지 않는다.
신규54·최종 관련1,340통과와 전체7,845 수집만 및 offline console27을 구분해 기록했다. 임시 경로0775의 거절은 새
0700 경로에서 재검증했으며 원래 검사/복구 조건을 완화하지 않았다.
다음은 실제 sole creator/current exclusive provider·영속 owner service/listener·scoped BinaryName과 지원 OCI/cgroup/
image/Secret/mount/CNI를 연결한 배포다. 기존 승인과 exact 영향/권한/자격 목적지/재시작/rollback을 직접 대조하고 같은
승인·완료한 IPC/FD/bundle/명령/TERM/KILL·metadata/CPU diagnostic을 반복하지 않는다. actual GPU/전체 반환·같은 LWS
비영 중앙 정산·지원 다중 노드·동일 offline 설치 P2/P3·고정 전체 RC의 첫 배포판 범위는 유지한다. 아래는 당시 이력이다.

2026-10-05 v0.302 [기존 CRI bundle 연결](runtime-cri-bundle-v0302.md)은 최초 factory와 shim의 bundle 소유 차이를
원래 custody/claim/journal/bootstrap 경로에서 해소한다. OCI/rootfs/CNI·두 번째 컨테이너·권위/회계/key/SQL을 추가하지
않는다. 원문 JSON과 환경 순서는 실행 의미가 같으면 보존하되 원래 명령/Secret/image/mount/기한·현재 권한/Unknown을
완화하지 않는다. 구형 absolute-root bytes를 보존하고 새 relative-root reader의 downgrade 가능성을 주장하지 않는다.
신규38·최종 관련1,194통과·전체7,791 수집만 및 완전 offline 설치를 확인했으며 실제 provider/CRI/GPU 수용은 아니다.
다음은 실제 sole CRI creator/provider·설치 소유 BinaryName·listener/stdio/lifecycle·원래 current/exclusive generation과
지원 spec/cgroup 모드의 scoped 배포다. exact 영향·권한·자격 목적지/재시작/rollback을 기존 승인에 직접 대조하며 같은
승인·완료한 bundle/명령/TERM/KILL·metadata/CPU diagnostic은 반복하지 않는다. 로컬 fixture로 actual GPU/전체 반환/
같은 LWS 비영 정산을 대신하지 않으며 다중 노드·동일 offline 설치 P2/P3·고정 전체 RC의 첫 배포판 범위를 유지한다.
아래는 당시 이력이다.

2026-10-05 v0.301 [LWS 명령 일치와 SIGTERM 복구](runtime-cri-lifecycle-v0301.md)는 기존 watchdog·중앙 승인·
handler/custody/bootstrap/journal을 재사용하며 새 회계/권위/key/SQL·자동 runtime 배포를 만들지 않는다. 새 실행과
원래 복구 조건을 분리하고 TERM/KILL 결과를 별도 불변 작업으로 보존한다. 구형 record는 자동 업그레이드하지 않는다.
로컬 fixture/CPU 종료를 actual GPU/전체 반환/정산으로 대체하지 않는다. 다음은 동일 CRI sole creator/provider와
BinaryName·실제 shim bundle/PID/FD/rootfs/mount/CNI·선택 cgroup 모드의 scoped 배포다. exact 영향·권한·자격 목적지/
재시작·타 workload 영향/rollback을 기존 승인과 직접 대조하며 같은 승인·완료한 명령/TERM/KILL·metadata는 반복하지 않는다.
이어 actual GPU/전체 반환·같은 LWS 비영 중앙 정산·지원 다중 노드·동일 offline 설치 P2/P3·고정 전체 RC까지 유지한다.
선택 기능으로 첫 배포판 종료 조건을 미루지 않으며 아래는 당시 이력이다.

2026-10-05 v0.300 [동일 CRI native 호출과 PID 입출력](runtime-cri-native-io-v0300.md)은 원래 handler/guard/
bootstrap/journal을 재사용한다. 새 source/key/권위/회계/SQL·자동 배포나 중복 runc는 없다. caller 옵션을 닫고 같은
Create의 PID fsync·non-TTY stdio를 연결하며 Known/Unresolved와 현재 권한/clock·owned cleanup 분리를 유지한다.
전체 shim 호환성·독립 allocation/fence·GPU/정산을 로컬 시험으로 대체하지 않는다. 다음은 실제 sole CRI provider와
BinaryName·inline watchdog/ServingProgram/CRI OCI·mount/CNI·cgroup 모드·SIGTERM→KILL 연결의 scoped 배포와
actual GPU/전체 반환·같은 LWS 비영 정산이다. exact 영향/rollback을 기존 승인과 직접 대조하며 동일 승인/metadata나
완료한 PID/stdio 연결을 반복하지 않는다. 다중 노드·동일 offline 설치 P2/P3·고정 전체 RC의 종료 조건은 유지한다.
아래는 당시 이력이다.

2026-10-05 v0.299 [사용자 LWS 지정 CRI 선택](user-lws-cri-routing-v0299.md)은 원래 placement/route/worker/중앙
회계를 재사용한다. class 신원과 양 rank 선택만 연결하며 새 authority/회계/journal·자동 runtime 설치를 만들지 않는다.
NRI callback만으로 fail-closed 집행을 주장하지 않고 동일 ordinary CRI의 native 호출에 기존 custody를 연결한다.
metadata RV만의 변화는 불필요하게 차단하지 않으며 실제 class 교체/handler 변경·기한·Unknown은 보존한다.
동일 pilot 승인은 직접 읽고 대조하고 선택된 native 설치의 실제 영향/rollback을 구체화한다. 다음은 actual scoped
Create/Start 집행과 cooperating provider·GPU/전체 반환/LWS 비영 정산이며 class 선택/같은 diagnostic을 반복하지 않는다.
지원 다중 노드·동일 offline 설치 P2/P3·고정 전체 RC의 첫 배포판 범위를 유지한다. 아래는 당시 이력이다.

2026-10-05 v0.298 [최초 OCI와 custody 공급](runtime-initial-provision-v0298.md)은 기존 program/image·source head·guard·
signed journal/bootstrap을 조립하며 새 권위 store/key/회계·SQL·CLI/UI를 만들지 않는다. 최초 공급과 원래 복원을 분리하고
partial/Unknown을 fresh journal로 우회하지 않는다. 원래 provider의 creation lease가 필수이며 standalone RLock/합성
provider를 actual allocation으로 승격하지 않는다. same approved scope는 직접 읽고 대조한다. 다음은 실제 sole creator/CRI·
현재 native provider 연결과 scoped GPU/장애/전체 반환·같은 LWS 비영 정산이다. 다중 노드·동일 offline 설치 P2/P3·고정
전체 RC까지 첫 배포판 범위를 유지하며 completed initial factory나 동일 diagnostic을 반복하지 않는다. 아래는 당시 이력이다.

2026-10-05 v0.297 [이미지와 실제 rootfs 검증](runtime-image-rootfs-v0297.md)은 기존 GPU spec/custody/bootstrap에
내용 검사를 추가하며 새 권위 store·journal/key·SQL·회계·UI를 만들지 않는다. containerd/CRI unpack을 재구현하거나
호스트 전체 런타임을 수정하지 않는다. 원래 v1/v2와 Known/owned 복구를 보존하되 새 실제 factory는 program/image를
필수 공급해야 한다. 같은 pilot 승인은 직접 읽고 대조하여 반복 요청하지 않는다. 다음 실제 producer/worker/CRI의 scoped
배포·GPU/전체 반환·같은 LWS 비영 중앙 정산·지원 다중 노드·동일 offline 설치 P2/P3·고정 전체 RC의 범위를 유지한다.
파일 hash·fixture 통과를 allocation/fence·immutable snapshot·실제 클러스터 수용으로 축소 해석하지 않는다. 아래는 당시 이력이다.

2026-10-05 v0.296 [사용자 프로그램 연결](runtime-user-program-v0296.md)은 기존 native 검사·bootstrap·중앙 조회에 원래
사용자 draft/options를 연결한다. 새로운 승인 store·key/journal·SQL·회계·UI를 추가하지 않는다. 이미 승인한 pilot 범위는
정확한 대상/영향을 제가 직접 읽고 대조하며 동일 승인을 다시 요청하지 않는다. 실제 producer/worker/CRI에 이 program과
verified image/rootfs·Secret/mount/network custody를 필수 공급하는 배포가 다음 작업이다. 이어 실제 GPU/전체 반환·같은 LWS
비영 중앙 정산·다중 노드·동일 설치 P2/P3·고정 전체 RC의 첫 배포판 범위를 유지한다. 아래는 당시 이력이다.

2026-10-05 v0.295 [중앙 현재 권한 연결](runtime-central-permissions-v0295.md)은 기존 사용자 정책·Credit 보호·handler와
원래 journal을 재사용한다. 중앙 조회/nonce를 새 권위·회계·grant store로 만들지 않는다. pending Dispatch는 실행 전후의 신규
정책 검사를 유지하고, Known/owned 복구는 사용자 launch 철회/시간 손실과 현재 운영자 권한을 구분한다. 이 분리는 불필요한
복구 차단을 줄이지만 native ownership/allocation/source/deadline/fence를 완화하지 않는다. 다음 실제 exclusive producer/
current provider·worker/CRI의 scoped 배포와 GPU/전체 반환·같은 LWS 비영 중앙 정산·동일 설치 P2/P3·고정 RC를 수행한다.
로컬 API/TLS/ELF 결과로 실제 수용 범위를 축소하거나 선택 기능을 추가하지 않는다.

2026-10-05 v0.294 [GPU controller 상호 TLS](runtime-control-transport-v0294.md)는 기존 journal/handler에 인증된 요청을
연결한다. 현재 controller 권한과 Known/Unresolved·owned 복구 조건을 분리하여 보존하며 별도 store/회계/default authority는
없다. 다음은 actual exclusive producer/current provider·API/worker/CRI의 scoped 배포와 GPU/LWS·동일 설치 P2/P3·고정 RC다.
로컬 TLS 성공을 actual 배포/전체 반환 수용으로 축소하거나 선택 기능을 추가하지 않는다.

2026-10-05 v0.293 [GPU node 복원과 실제 집행 시험](runtime-gpu-node-v0293.md)은 기존 bootstrap/handler/installer만 조립하는
GPU 전용 controller port다. CPU descriptor를 GPU로 올리거나 caller 권한 bool을 받지 않고 같은 원래 정책을 재개한다.
actual 두 node의 원래 cgroup에서 새 device open 허용/거절과 deny-all을 확인하여 미부착 verifier 단계를 넘겼다.
이 diagnostic을 exclusive allocation/전체 GPU 반환/정산으로 낮춰 수용하지 않는다. 다음은 실제 producer/provider와
API/worker/CRI 연결·scoped 배포·GPU/LWS·동일 설치 P2/P3·고정 RC며 별도 회계/store나 선택 기능은 추가하지 않는다.

2026-10-05 v0.292 [GPU 매핑과 실행 spec 제한](runtime-gpu-spec-v0292.md)은 기존 custody/bootstrap/DeviceInstaller에 원래
mapping과 OCI 의미 검사만 연결한다. 별도 회계/권위/store를 만들지 않고 legacy CPU와 Known/owned 복구 조건을 보존한다.
exact runtime 초기 rwm과 app non-root/빈 capability/권한 상승 금지를 분리하여 불필요한 초기화 차단은 줄이되 wildcard/
host mount/다른 GPU 권한을 열지 않는다. actual mapping·미부착 verifier를 actual 집행/반환으로 승격하지 않는다.
다음은 필수 actual producer/provider·API/worker/CRI scoped 배포와 GPU/LWS, 동일 설치 P2/P3·고정 RC다. 완료한 로컬
매핑/spec이나 같은 metadata/승인 질문을 반복하고 선택 기능을 추가해 첫 배포판 종료를 미루지 않는다.

2026-10-05 v0.291 [원래 device 정책](runtime-device-policy-v0291.md)은 privileged bpftool/별도 daemon·store 대신 고정 UAPI와
기존 journal/lease를 재사용한다. caller bytecode·wildcard·override/재시도는 받지 않고 원래 program을 fresh 검사한다.
device deny와 Known/owned 복구는 source/만료로 불필요하게 막지 않으며 현재 권한과 원래 pin은 유지한다. 실제 두 node의
미부착 verifier8개를 실제 device 집행/allocation/GPU 반환/정산으로 승격하지 않는다. 다음은 exact GPU mapping·privilege/
spec 제한·exclusive producer/provider·API/worker/CRI 연결과 scoped actual 배포·GPU/LWS·동일 설치 P2/P3·RC다.
같은 metadata/승인 질문이나 선택 기능으로 첫 배포판의 필수 종료 조건을 바꾸지 않는다.

2026-10-05 v0.290 [custody 복원과 설치 검사](runtime-bootstrap-v0290.md)는 기존 journal/handler를 그대로 재사용한다.
key/store/회계기를 새로 만들지 않고 원래 pin과 source 정책을 보존했다. CLI 검사·offline 설치를 실제 allocation/GPU 권한으로
승격하지 않는다. 다음은 실제 device custody/provider·API/worker/CRI 연결과 scoped node handler 배포·GPU/LWS·동일 설치
P2/P3·고정 RC다. 반복 metadata/승인 질문이나 선택 기능으로 첫 배포판 종료를 미루지 않는다.

2026-10-05 v0.289 [노드 실행 경로 조립](runtime-handler-v0289.md)은 따로 준비된 기존 journal·installer·head·OCI/native를
하나의 진입점으로 연결한다. 새 회계/store/authority를 만들지 않고 신규 launch와 Known/Unresolved·owned 복구/State의
조건을 분리한다. 현재 권한/CAS/원래 pin과 기한 검사는 재사용하며 metadata/ACK로 실제 권한을 올리지 않는다.
신규43·관련1,118/1,118·전체6,898 수집만·실제 node stat 읽기와 로컬 ELF/API/DB를 구분했다. 완료한 로컬 조립/metadata를
닫고 다음은 executable/bootstrap/offline artifact·분리 runtime child·실제 producer/API/worker/CRI 연결과 scoped pilot
설치·재시작/단절/clock·GPU 우회/전체 반환·LWS 기존 비영 정산이다. exact host 영향/주체/지속성/rollback을 기존 승인에
대조하고 같은 질문/읽기/ACK를 반복하지 않는다. 지원 GPU 다중 노드·동일 설치 P2/P3·고정 RC의 첫 배포판 종료 조건을 유지한다.

2026-10-04 v0.288 [설치와 재시작 복구](systemd-deadline-install-v0288.md)는 기존 signed journal/custody와
OS 계획을 재사용한다. 새 store/authority/회계기를 만들지 않고 원래 InvocationID를 Receipt 전 보존하여 응답 유실 뒤
재설치하지 않으며 원래 pin으로만 정리한다. 마지막 OS 조회 뒤 권한 재검사는 필수 경계로 유지한다.
신규51·관련1,075/1,075·전체6,855 수집만이고 최종 dev CPU 정상/유실2시험은 실제 node/GPU 수용과 구분한다.
완료한 dev unit 설치를 닫고 다음은 actual producer/node handler·current-head/native transport 조립과 전용 pilot 배포·
실제 manager/restart/단절/clock·GPU 우회/전체 반환·LWS 기존 비영 정산으로 좁힌다. exact host 영향/비밀/지속성/rollback은
기존 승인에 대조하며 같은 읽기/ACK/승인 질문을 반복하지 않는다. 이어 지원 다중 노드·동일 설치 P2/P3·고정 RC의 필수
종료 조건을 유지하고 선택 기능이나 CPU 증거 대체로 첫 배포판 종료를 미루지 않는다.

2026-10-04 v0.287 [원래 OS 기한 연결](runtime-native-deadline-v0287.md)은 기존 typed readback과 runtime custody에
명시적 gate만 연결한다. 새로운 store/authority/회계를 만들지 않고 원래 unit 신원과 기한을 검증한다. OS 뒤 source age·
현재 provider·clock을 재검사하며 Known/owned 복구/State를 launch timer 단절로 막지 않는다. 실제 두 노드 도구/Manager
읽기는 완료했으므로 같은 읽기나 도구 부재를 다음 대기 이유로 쓰지 않는다. unit 설치·실제 allocation/fence/GPU 수용과는
구분한다. 다음은 scoped unit/native 설치 transaction·actual allocation/node handler·GPU/LWS·동일 설치 P2/P3·고정 RC다.
host 영향/비밀/지속성/rollback은 기존 pilot 승인에 구체 대조하며 선택 기능으로 종료를 미루지 않는다.

2026-10-04 v0.286 [현재 head 연결](runtime-allocation-head-v0286.md)은 기존 allocation outbox/remote·runtime guard/
signed journal을 재사용한다. 새 회계/store/authority를 만들지 않고 신규 launch에만 current source I/O를 요구한다.
Known/owned 복구/State는 단절된 launch source 때문에 막지 않으며, 느린 조회의 시작 기한 연장과 native 효과 뒤
성공 Receipt 합성을 차단한다. provider 권한/소유/할당/deadline/fence도 중앙 I/O 뒤 다시 읽어 철회를 잡는다.
신규91·관련985/985·전체6,765 수집만이다. 실제 dev CPU2시험과 로컬 API/DB 증거는
actual node/GPU 수용과 분리한다. 다음은 actual allocation custody producer/node handler·이번 reader 실제 조립·
우회/장애/전체 GPU 반환·LWS 비영 정산, 이어 다중 노드·동일 설치 P2/P3·고정 RC다. 선택 기능이나 완료한 읽기/ACK/
설치 반복으로 종료를 미루지 않고 현재 필수 안전 경계를 유지한다.

2026-10-04 v0.285 [보호된 native 실행](scoped-native-launch-v0285.md)은 제품 모듈/회계/store를 추가하지 않고
기존 opt-in CPU probe를 sealed Create/Start·signed journal 재개·응답 유실 복구 검증에 연결했다. 실제 dev CPU의
정상/Start Receipt 유실2시험을 수용했고 launch 권한은 시험 전용으로 분리했다. 신규25·관련854/854·전체6,674 수집만이다.
완료한 dev bundle FD 검증은 닫고 다음은 actual allocation/source reader·같은 custody·node handler/실제 OCI 연결로
좁힌다. 같은 읽기/ACK/설치나 승인 질문을 반복하지 않고 GPU/LWS 비영 중앙 정산·동일 설치 P2/P3·고정 RC의 필수
종료 조건을 유지한다. CPU 진단으로 실제 source/GPU 수용을 대체하거나 선택 기능을 늘리지 않는다.

2026-10-04 v0.284 [native State와 PID 연결](native-runtime-state-v0284.md)은 기존 reader·guard·signed journal을
재사용해 native State의 closed 출력과 원래 PID consumer만 연결했다. 별도 회계/권위/store engine을 만들지 않는다.
신규43·관련829/829·전체6,649 수집만이며 실제 dev CPU의 sealed State/재시작·기한 종료와 pilot head16/Gap GET을
구분한다. 둘을 positive allocation/source나 GPU 반환으로 승격하지 않는다. 다음은 필수 actual current reader와
node handler·sealed Create/Start 확인, 이어 GPU/LWS 비영 중앙 정산·지원 다중 노드·동일 설치 P2/P3·고정 RC다.
완료한 조회/ACK/설치와 같은 승인 질문을 반복하지 않고 첫 배포판 종료 조건을 유지한다.

2026-10-04 v0.283 [OCI 기한 연결](oci-deadline-v0283.md)은 실제 CPU 실행을 가로막는 spec/resource hash 순환을 제거했다.
full spec/anchor/native custody SHA는 유지하고 기존 중앙 권위/회계·journal·SQL은 변경하지 않는다. Native에 선택
cgroup gate를 붙이고 kernel pidfd/boot/start/exe 및 threaded의 정상 읽기 의미를 구현했다. actual rootless CPU
Create/Start·OS 종료·stopped/Delete를 수용하되 events ENODEV를 빈 cgroup/GPU 반환으로 합성하지 않는다.
신규43·관련523/523·전체6,606 수집만이다. 다음은 actual source head/custody current reader/native State/PID·node
handler 영향/권한/지속성·GPU 허용·우회/단절/restart/manager/clock fault/모든 generation/thread 검증이다.
같은 승인/읽기/ACK를 반복하지 않고 GPU/LWS 비영 정산·동일 설치 P2/P3·고정 전체 RC의 종료 조건을 유지한다.

2026-10-04 v0.282 [OS 절대 기한](systemd-deadline-v0282.md)은 기존 target/deadline의 OS timer/readback만 구현한다.
새 권위·회계·SQL·journal engine을 만들지 않는다. dev host 실제 user-manager CPU2개와 호출자 종료 후 기한 집행은
로컬 수용했지만 node/container/GPU·생산 권한 수용은 아니다. 신규70·관련480/480·전체6,563 수집만이다.
다음은 actual allocation/source head·기존 custody·CPU OCI cgroup/process/exe와 launch 직전 OS 확인·우회/단절/
restart/manager 장애/모든 generation이다. 같은 승인/읽기/ACK를 반복하지 않고 실제 GPU/LWS 기존 비영 정산·동일
설치 P2/P3·고정 source 전체 RC로 잇는다. diagnostic을 production으로 낮춰 수용하거나 선택 기능을 추가하지 않는다.

2026-10-04 v0.281 [내구 dispatch 연결](runtime-dispatch-journal-v0281.md)은 새 회계/중앙 권위/store engine 없이
기존 signed journal schema·불변 trigger·EXTRA/fsync/flock을 native guard에 재사용한다. synthetic profile과 native
intent/result의 서명 domain을 분리하고 모든 authority flag는 false다. Start 순서와 owned recovery/fresh State 분리는
필수 실행/복구 경계이지 scope 밖 direct runtime까지 막는 physical fence 수용이 아니다. 신규55·관련410/410·전체
6,493 수집만이다. 다음은 actual current allocation/source head와 custody·독립 OS deadline·CPU container 우회/단절/
재시작·FD/cgroup/전체 generation이다. 같은 승인/읽기/ACK/설치 반복 없이 GPU/LWS·기존 비영 정산·P2/P3·RC로 잇는다.

2026-10-04 v0.280 [고정 native 연결](scoped-native-runc-v0280.md)은 guard를 실제 ELF process에 연결하며 기존 provider
lease·재개/실패 경계를 유지한다. 새 journal/권위/회계·임의 argv/기본 live grant를 만들지 않는다. 준비 뒤 현재성과
원래 시작 기한을 다시 확인하며 Kill/Delete/State에는 vanished launch bundle을 불필요하게 요구하지 않는다.
신규69·관련256/256·전체6,438 수집만이며 dev runc State2회는 actual fence/GPU/정산이 아니다.
다음은 기존 불변 dispatch의 실제 custody/head·독립 OS deadline 및 CPU Create/Start·우회/단절/재시작·FD 검증이다.
host 변경 영향은 concrete diff로 기존 pilot 승인에 대조하되 같은 승인 질문/읽기/ACK/설치를 반복하지 않는다.
선택 기능 없이 실제 GPU/LWS·기존 비영 정산·동일 설치 P2/P3·고정 전체 RC의 첫 배포판 종료 조건을 유지한다.

2026-10-04 v0.279 [사용자 runtime guard](scoped-runtime-guard-v0279.md)는 R1/R4의 신규 launch와 owned 복구 조건을
provider 호출 경계에 적용한다. 새 grant/중앙 권위/회계기/journal schema는 없다. Known 무재실행·Unresolved
무재시도·fresh read의 journal capacity 불필요와 fixed binding/현재성 검사를 유지한다. native/source 없는 현재
기본 실행은 거절하며, 로컬 긍정 fixture를 actual GPU/정산으로 승격하지 않는다.
신규82·관련187/187·전체6,369 수집만이다. 다음은 필수 actual native adapter·기존 journal/head·독립 OS deadline
연결과 CPU 우회/단절/재시작·전체 GPU 반환/기존 비영 정산이다. 같은 읽기/설치 반복이나 선택 기능으로 종료를 미루지 않는다.

2026-10-04 v0.278 [실제 imports 조사](release-pilot-runtime-import-actual-v0278.md)는 사용자 지시로 읽기 대기를
해소하고 같은 승인 질문 없이 현재 UID/권한의 실제 imports8/root4를 수행했다. 읽기를 위한 새 daemon/observer/
merge engine은 추가하지 않고 기존 capture와 parser를 native/private transport에서도 공유했다.
신규36·관련250/250·전체6,287 수집만이다. NVIDIA handler 설정을 독립 fence/반환으로 취급하지 않는다.
다음은 필수 실제 producer·우회/연결 소실/기한/재시작/전체 반환·LWS 정산이다. 전역 runtime 변경의 사용자/
system Pod 영향은 기존 격리 pilot 승인과 대조하되 준비되지 않은 포괄 승인이나 같은 읽기 질문은 반복하지 않는다.
기존 중앙 회계/Unknown·O2/O3/GPU/P2/P3/RC 종료 조건은 유지하며 아래는 당시 이력이다.

2026-10-04 v0.277 [imports 제한 읽기](release-pilot-runtime-import-read-v0277.md)는 외부 응답 대기 동안 필수 local
한도/FD/경합/비밀 제외를 완료했다. 기존 parser/projection을 공유하며 일반 config merge engine·재귀 collector나
새 observer/회계기를 만들지 않았다. 생성/삭제나 설치/ACK를 반복하지 않고 imports 조사에 필요한 범위만 구현했다.
관련214/214·전체6,251 수집만·actual 접촉/변경0이며 기존 추가 읽기 질문은 pending이다. 다음 actual/native 집행과
LWS 전체 현재성·기존 비영 정산·GPU·동일 설치 P2/P3·고정 RC 완료 조건은 낮추지 않는다. 아래는 당시 이력이다.

2026-10-04 v0.276 [사용자와 runtime 범위](release-pilot-user-runtime-scope-v0276.md)는 완료한 relay/설치를 반복하지
않고 실제 사용자 API 상태와 O3 미해결 imports 경로를 확인했다. 같은 승인 인증 갱신은 자동 진행했고 기존 검사기만
고정 문자열 분류로 보완했다. 새 parser/merge engine/회계기나 전역 정책 변경은 없다. 관련165/165·전체6,202 수집만,
실제 ExecutionUnknown/ApiAbsent·hold Unknown/정산0은 보존한다. 추가 host 읽기는 정확한 config-v3.toml.d 범위로
따로 제안했으며 아직 응답은 없다. 이 조사로 실제 집행/반환·비영 정산·P2/P3/RC 완료 조건을 완화하지 않는다.
다음은 해당 범위 확인과 native 집행 검토·LWS 전체 현재성/정산·GPU·동일 설치 P2/P3이며 아래는 당시 이력이다.

2026-10-04 v0.275 [실제 원본 relay](observation-node-relay-actual-v0275.md)는 R1/R4의 approved 실제 경로를
완료했다. system 목적지 변경 승인 뒤 현재 대상/PSA/source/capture를 확인하고 native mount false 생략만 좁게
보정했다. 계획/guard·journal/CAS/중앙 회계는 유지하며 namespace 정책을 낮추지 않았다. 실제 ACK/witness16·
두 번째 전달/제출0·같은 SHA·known UID 정리5/5를 수용했다. 신규28·관련395/395·전체6,177 수집만이다.
같은 승인 질문이나 완료한 설치/ACK를 반복하지 않는다. 다음은 LWS 전체 현재성·독립 O3 증거/비영 정산·지원
GPU·동일 설치 P2/P3·source 고정 RC다. 종료된 Gap/ACK를 fence로 승격하거나 과거 Unknown을 우회하지 않는다.
선택 기능·중복 회계기를 추가하지 않으며 첫 배포판은 미완료다. 아래는 당시 이력이다.

2026-10-03 v0.274 [relay/API namespace 신원 분리](observation-relay-namespaces-v0274.md)는 R1/R4의 실제 baseline
hostPath 거절을 해소할 필수 로컬 구현이다. 제품 namespace 전체 PSA를 낮추지 않고 relay만 별도 신원으로 배치한다.
생성/관측은 두 현재 UID를 검사하고 known UID 정리는 해당 namespace만 확인한다. 새 자격 전달 flag는 v2 생성에
필요하지만 이미 소유한 객체 관측/정리를 불필요하게 막지 않는다. v1 같은 SHA/guard bytes·journal schema와 중앙
회계를 유지한다. 신규58·관련367/367·전체6,149 수집만이며 실제 자격 목적지 변경/ACK는0이다. 다음은 이미 제시한
목적지 변경 범위 확정 뒤 fresh 실제 검증이다. 추가 선택 도구/기능이나 이전 설치 재실행으로 종료를 미루지 않는다.
O2/O3/GPU/P2/P3/RC 완료 조건은 유지한다. 아래는 당시 이력이다.

2026-10-03 v0.273 [실제 relay admission 거절](observation-relay-admission-v0273.md)은 R1/R4의 승인된 actual
실행을 시도한 결과다. 제품 namespace의 baseline이 outbox hostPath를 거절했으며 RBAC/노드/인증 장애가 아니다.
승인 대기는 해소됐고 실제 영속 객체/ACK 변경0이다. 필요한 hostPath 하나를 위해 제품 namespace 전체 PSA를
낮추지 않는다. 기존 격리 system namespace에 relay Secret1·Pod2·egress1만 배치하고 API ingress1은 제품에
유지하는 최소 변경분을 분리한다. 목적지 범위 확정 뒤 두 namespace 신원 계약/회귀와 actual ACK·동일 원본
재시작·UID 정리가 다음 필수 작업이다. 새 observer/RBAC/회계기/선택 기능은 추가하지 않는다.
신규 admission 거절/재시작5·관련230/230·전체6,091 수집만이며 O2/O3/GPU/P2/P3/RC 완료를 대신하지 않는다.
기존 승인 범위는 반복 승인하지 않는다. 아래는 당시 이력이다.

2026-10-03 v0.272 [전체 로컬 회귀 결과](../evidence/local-full-regression-v0272-2026-10-03.json)는 R5의 누적
변경 검증을 끝냈다. 초기8개 묶음6,085건은6,084통과/월 fixture1실패이며, unchanged6,040건과 수정 후 관련46건의
비중복 수용 집합은 현재6,086건과 일치한다. 제품/다른 시험 bytes·공용 helper AST와 JUnit ID를 대조했고, 난수
UUID/인증서12개는 해당5개 시험의 조건만 보존해 연결했다. 초기 실패나 겹치는 관련 사례를 중복 합산하지 않는다.
이 결과는 한 번의 최신 전체/고정 RC·actual pilot 수용이 아니다. 다음은 추가 준비 도구가 아니라 필수 actual
O2 ACK/재시작/UID 정리·LWS 전체 현재성·O3 독립 증거/비영 정산·GPU·같은 설치 P2/P3다. 아래는 당시 이력이다.

2026-10-03 v0.271 [Credit 월 구분 회귀](../evidence/credit-month-regression-v0271-2026-10-03.json)는 R5의 누적
변경 검증에서 확인된 fixture 결함이다. 제품의 월 경계를 완화하지 않고 고정9월 입력을 내구 지급 시각에 맞추며
현재/이전 월 두 사례를 검증한다. 관련46/46·제품 source 변경0이다. 초기6,085건 전체 실행은 같은8개 handle에서
계속되며 수정 후6,086은 수집만이다. 최종 종료 결과와 변경 파일의 현재 SHA/수용 범위를 대조하기 전 전체 통과나
최종 RC를 선언하지 않는다. 다음 actual O2/O3·GPU·같은 설치 P2/P3와 첫 배포판 종료 조건은 유지한다. 아래는 이력이다.

2026-10-03 v0.270 [관리 capture 범위 검증](observation-capture-check-v0270.md)은 R4의 original Secret/key 재조회와
임시 이력 검증을 줄인다. 기존 readonly scope/events/snapshot과 같은 schema bytes를 재사용하고 폐기된 trial의
건강을 system 조회 조건으로 요구하지 않는다. 실제 receipt/head·현재3 identity/source Pod list2의 부재·원래
이력 bytes 불변을 수용했지만 호스트 전체 writer 부재/후속 쓰기 승인/fence/반환은 false다.
신규43·관련304/304·전체6,085 수집만이며 다음은 구체 범위 응답 뒤 fresh node 원본·ACK/재시작/UID 정리다.
같은 승인은 반복하지 않으며 LWS 전체 현재성·O3/GPU·같은 설치 P2/P3·고정 RC 완료 조건을 유지한다. 아래는 이력이다.

2026-10-03 v0.269 [source 사전 확인](observation-source-check-v0269.md)은 R4의 임시 source 진단 의존을 공식
읽기 전용 CLI로 줄였다. 기존 등록·TLS·source GET만 재사용하며 새 write permit·lease·회계기는 없다.
실제 metadata16/source38·receipt/archive16·같은 head/store/Gap을 수용했다. node 원본 조회/ACK·Secret 전달·
클러스터 객체 변경0이며 closed-writer 범위는 미검증이다. 신규43·관련263/263·전체6,042 수집만이다.
다음은 구체 범위 응답 뒤 fresh writer/원본·node ACK/재시작/UID 정리이며 같은 승인은 반복하지 않는다.
사용자 LWS 전체 현재성·O3/GPU·같은 설치 P2/P3·고정 RC 종료 조건은 유지한다. 아래는 이력이다.

2026-10-03 v0.268 [노드 relay 내구 lifecycle](observation-relay-lifecycle-v0268.md)은 R1/R4의 공식 재개/정리 공백을
구현했다. 현재 node/boot/Ready는 생성 조건이고 known UID 정리는 노드/API 건강에 불필요하게 막히지 않는다.
기존 SQLite schema bytes/이력/CAS를 공유하며 새 회계기/권위는 없다. plan 삽입 순서의 재로드 결함도 보정했다.
신규77·관련314/314·전체5,999 수집만이며 actual 접촉/변경·host ACK/자격 전달0이다. 다음은 새 영향 범위 응답 뒤
실제 CLI node ACK/재시작/UID 정리·전체 사용자 현재성·O3/GPU·같은 설치 P2/P3/고정 RC다. 같은 승인 작업을 반복
승인하지 않는다. 첫 배포판은 미완료이며 아래는 이력이다.

2026-10-03 v0.267 [노드 원본 ACK 재개](observation-node-relay-v0267.md)는 R1/R4의 다음 필수 O2 증분이다.
정상 ACK가 SQLite bytes를 바꾸는데도 초기 SHA를 반복 요구하는 불필요한 재시작 장벽을 제거했다. 대신 같은
등록/서명 원문/head·연속 ACK/witness와 현재 중앙 receipt/archive를 검증해 부분 commit을 재개한다. 이력을
삭제하거나 회계 권한을 완화하지 않는다. 기존 image/중앙 경로를 재사용하고 새 observer/key/RBAC/회계기는 없다.
actual metadata GET9개와 private 준비만이며 host ACK/자격 전송·dry-run/create는0이다. 새 host 쓰기/자격 전달의
범위 응답은 미수신이다. 같은 승인 범위의 개발·시험·재시도는 반복 승인 없이 진행한다. 다음은 actual lifecycle/
node ACK 재시작·전체 사용자 현재성·O3/GPU·같은 설치 P2/P3·고정 RC다. 첫 배포판은 미완료다. 아래는 당시 이력이다.

2026-10-02 v0.266 [실제 원문 보관과 동일 PVC 재시작](release-pilot-archive-restart-v0266.md)은 R1/R4의 실제
archive 수용이다. JWKS 승인 대기를 해소했고 공식 CLI raw16 보관/readback/witness와 같은 PVC의 새 API에서도
내용/신원·Gap·Unknown/회계 불변을 대조했다. 관련104/104·전체5,860 수집만이다. 두 config의 메모리 projection은
imports1 미해결이며 독립 fence/반환/비영 정산을 대신하지 않는다. 다음은 node-side ACK/전체 user currentness·
O3 실제 집행/독립 증거·지원 GPU·같은 설치 P2/P3/고정 RC다. 같은 대상/영향의 일반 개발·시험·재시도와 동일
pilot/issuer/주체/1시간 TTL의 공식 공개 JWKS 갱신은 반복 승인 없이 진행한다. 새 대상·권한/host 영향·삭제·
민감 데이터 목적지 확대만 변경분을 대조하며 안전 경계를 낮추지 않는다. 완료한 보관/설치/rollout을 반복하거나
선택 기능으로 첫 배포판 종료를 미루지 않는다. 아래는 당시 이력이다.

2026-10-02 v0.265 [runtime 설정의 제한된 로컬 검사](release-pilot-runtime-inspection-v0265.md)는 R4/R5의 필수
O3 조사에서 임시 원문 출력/정규식 의존을 줄인다. 기존 private FD·SHA·bounded TOML의 고정 field/value projection과
실패/경쟁/재시작을 구현했다. 신규68·관련125/125·전체5,860 수집만이며 actual 접촉/변경0이다. 생략/defaults/imports를
확정하거나 config를 fence 권위로 승격하지 않는다. 현재 인증/raw16 보관·same-PVC 재시작·정확한 O3 host/민감 입력
범위 대조·실제 source/비영 정산·지원 GPU/동일 설치 P2/P3·고정 RC를 유지한다. 새 회계기·권위·선택 기능은 없으며
완료한 설치/rollout을 반복하지 않는다. 공개 JWKS 회전 승인 응답은 대기이고 아래는 당시 이력이다.

2026-10-02 v0.264 [실제 runtime 구성과 O3 범위](release-pilot-authority-inventory-v0264.md)는 R5/R6의 독립 실제
조사다. DRA v1 discovery와 DeviceClass/ResourceSlice/제품 claim0을 구분하고 기존 GPU Operator/RuntimeClass를
실제 fence/반환으로 승격하지 않는다. actual 변경·node exec/DB 연결·pytest 실행0이며 직전156/156·5,792 수집만은
이전 기록이다. 공개 JWKS 회전 승인 응답은 대기이고 다음 current 인증·공식 raw16 보관/동일 PVC 재시작을 유지한다.
O3의 정확한 host 읽기 범위/영향을 기존 승인과 대조한 뒤 실제 profile을 확인한다. 완료한 설치를 반복하거나 새로운
권위/회계기·선택 기능을 추가하지 않으며 동일 설치 P1/P2/P3와 고정 RC 종료 조건을 유지한다. 아래는 당시 이력이다.

2026-10-02 v0.263 [공식 CLI TLS 연결과 archive 여정](release-operator-cli-loopback-tls-v0263.md)은 R4의 임시 TLS
client 의존을 기존 Client/고정 origin 계약으로 대체했다. 관련156/156·전체5,792 수집만이며 local4건 보관/응답 유실/
same-store 두 API PID·witness/회계 불변과 actual 만료 자격 거절·독립401을 구분한다. actual archive 쓰기/OIDC 회전0,
공개 JWKS 회전의 추가 승인 응답은 대기다. 다음은 current operator 인증→공식 CLI raw16 intent/verify/witness→같은
PVC/API 재시작이다. 이를 위해 image rollout을 반복하지 않는다. actual node ACK/user currentness·O3/GPU·P2/P3와
고정 RC 회귀를 유지하며 새 필수 기능·권위·회계기를 추가하지 않는다. 아래는 당시 이력이다.

2026-10-02 v0.262 [영속 archive 설치와 운영자](release-pilot-archive-operator-v0262.md)는 R1/R4의 실제 저장소
연결과 수작업 재개 공백에 적용했다. 명시 승인 뒤 전용1GiB Bound/PV·Secret/API-only CAS를 설치하고 native default
생략을 보정해 같은 plan 추가 patch0·현재4개 Ready/restart0을 수용했다. 관련178/178·전체5,752 수집만이며 source
HTTPS의 head16/Gap·Hot16·ArchiveVerified0을 구분한다. operator current 인증을 위한 공개 JWKS 회전의 추가 승인
응답은 대기다. 다음 raw16 intent/verify·same-store 재시작·node ACK/전체 user currentness·O3/GPU/P2/P3와 최종 RC를
유지하고 새 권위/회계기나 선택 기능은 추가하지 않는다. 완료한 회전/image rollout/PVC 설치는 반복하지 않는다.
아래 최초 검토 및 과거 후속 기록의 다음 작업은 당시 이력이다.

2026-10-02 KST. 검토 기준은 `8b40338`, 개발 소스 v0.245, 실제 pilot image v0.244, DB schema062다.
이 문서는 사용자와 검토한 수정 방향을 실행 가능한 계획으로 정리한다. 문서 저장은 구현이나 실제 검증의 완료를
의미하지 않으며, 새로운 호스트 변경·권한 확대·민감 데이터 반출을 포괄적으로 승인하는 문서도 아니다.

2026-10-02 v0.260 [최신 image 실제 반입](release-pilot-latest-image-v0260.md)은 R4/R5의 승인된 준비 단계를
기존 공식 도구와 내구 journal로 수용했다. fresh 환경/권한14·dry-run4/4·TLS ACK·독립 ref/content·CPU0 smoke·
임시5 UID 정리/receipt/listener0을 확인했다. 관련135/135·전체5,693 수집만이며 제품 rollout·사고 복구·GPU·정산은
아니다. actual 복구와 별도 archive 승인은 대기다. 다음은 공식 자격/API trust·전체 client custody/제품 복귀 수용과
이번 image CAS rollout이며 완료한 반입을 반복하지 않는다. 같은 설치 P1/P2/P3와 첫 배포판 종료 조건은 유지한다.

2026-10-02 v0.259 [목표 manifest와 최신 image](release-target-manifest-image-v0259.md)는 R4/R5의 실제
배포 준비 결함에 적용했다. host/image Python 불일치를 기존 exact 검사가 거절했고 공식 manifest에 명시 target 쌍을
추가해 수작업 JSON 수정을 없앴다. 최신 Client와 함께 amd64 image/wheel/설치512·CLI25·native TLS를 local 수용했다.
관련229/229·전체5,693 수집만이며 actual 반입/배포/복구·GPU·정산은 아니다. 다음은 승인된 최신 image의 fresh
환경/권한/disk/helper 뒤 반입/ref-content/CPU0 smoke/UID 정리다. 실제 자격/trust와 별도 archive 승인을 확대하지
않고 같은 설치 P1/P2/P3를 유지한다. target aarch64 선언은 실제 arm64 지원 수용이 아니다.

2026-10-02 v0.258 [현재 pilot과 authority 범위](release-pilot-authority-scope-v0258.md)는 R5/R6의 실제
환경 대조다. 두 노드 Ready/GPU1 광고·지정8권한 허용을 확인했으므로 과거 H200/낮은 권한 문제를 현재 장애로
반복하지 않는다. CUDA·독립 authority/host 집행·정산은 미수용이며 RBAC 허용을 변경 승인으로 확대하지 않는다.
제품/시험 소스 변경0·pytest 수집/실행0이다. 기존8source 계약은8명 운영자나8노드 요구가 아니다. 실제 독립
producer/profile과 같은 실행의 비영 정산, 최신 Client를 포함한 아키텍처별 artifact·지원 GPU/P2/P3를 수용해야 한다.
actual 자격/API trust·전체 client custody 복구와 별도 archive 승인은 대기다. 새 회계기·필수 기능을 늘리지 않는다.

2026-10-02 v0.257 [사용자 CLI TLS와 재시작](release-cli-tls-recovery-v0257.md)은 R4/R5의 실제 사용자 경로
검증 공백과 확인된 Client 결함에 적용했다. native local TLS에서3xx JSON 오인 성공을 재현하고2xx-only로 보정한다.
새 CA/옛 trust 거절·redirect 재전송 부재·같은 DB의 공식 HTTPS 여정/재시작 불변을 검증했다. 신규17·관련60/60·전체
5,664 수집만이며 실제 pilot 복구/전체 client custody·GPU 정산은 아니다. actual 승인 응답은 대기이고 최신 Client는
기존 node image v0.254에 없다. 다음 actual 복구·최신 artifact 대조/rollout·P1/P2/P3를 유지하며 새 필수 기능을 늘리지 않는다.

2026-10-02 v0.256 [관측 보정 image 실제 반입](release-pilot-relay-image-v0256.md)은 R1/R4/R5의 승인된
배포 준비를 실제 수용했다. current 권한/대상/boot·helper/disk 재검사 뒤 TLS ACK·독립 ref/content·CPU0 smoke와
임시5 UID 정리/receipt·listener0을 확인했다. 관련135/135·전체5,647 수집만이며 제품 rollout/자격·trust/PVC·GPU/정산0이다.
actual 복구 승인은 계속 대기이고 다음은 전체 client custody와 공식 제품 복귀 수용, 이번 image rollout·별도 archive/
P1/P2/P3다. 완료한 반입이나 과거 다음 작업을 반복하지 않는다. 실제 GPU·O3 및 첫 배포판 종료 조건은 유지한다.

2026-10-02 v0.255 [offline 후보 image](release-runtime-relay-image-v0255.md)는 R1/R4/R5의 실제 배포 전 artifact를
기존 recipe/cache/base/검사기로 준비했다. ACK/witness 보정의 source/wheel/설치512와 image 내부 native20relay를 local
수용했고 rollout의 명시 v0.254 허용에 기존 보존/CAS/권한·실패/재개 시험을 적용했다. 관련169/169·전체5,647 수집만이며
actual 자격/trust와 별도 archive 승인·노드 반입/배포/ACK·O3/GPU/P2/P3는 남는다. 새 필수 기능이나 회계 권위를
추가하지 않으며 local 성공을 실제 수용으로 표시하지 않는다.

2026-10-02 v0.254 [관측 relay 경쟁 보정](observation-outbox-concurrency-v0254.md)은 R1/R4/R5의 node-side
재개에 필요한 기존 ACK/witness 경쟁을 해결한다. 새 상태 권위나 protocol을 추가하지 않고 현재 quarantine·receipt/
witness 비교·저장을 기존 SQLite에서 직렬화한다. 신규20·전체5,638 수집만이며 실제 수용 조건을 낮추지 않는다.
actual 자격/trust 복구와 별도 storage/API 승인은 대기다. 기존 대상 UID/boot/Ready read-only 대조는 실제 node ACK나
GPU 정산이 아니다. 최신 artifact 포함 검증 뒤 필수 P1/P2/P3를 잇고 지원 범위·종료 조건을 늘리지 않는다.

2026-10-02 v0.253 [TLS와 역할 검사](release-pilot-credential-checks-v0253.md)는 R4/R5의 실제 복구 후 검사 경로다.
기존 operator·private plan·schema/loopback TLS와 native libpq를 재사용한다. 통신 실패를 인증 거절로 세지 않고28P01/
42501·고정 leaf/CA·current 입력/대상을 대조한다. 새 인증/회계 권위를 만들지 않으며 local TLS/DB 관련268/268·전체
5,618 수집만이다. actual 변경/회전0·승인 대기이고 전체 client trust/custody와 실제 수용은 남는다. 지원 범위·첫 배포판
종료 조건을 늘리지 않는다.

2026-10-02 v0.252 [공식 자격 복구 운영자](release-pilot-credential-operator-v0252.md)는 R4의 수작업 native DB/
Secret/runtime 함수를 명시 단계와 재개 CLI로 연결했다. 기존 plan·CAS·runtime 검사·private intent를 재사용하고
새 회계 권위를 만들지 않는다. current 권한/FD·대상/spec·Pod0와 부분 완료/응답 유실·옛 Pod/RS 거절을 로컬 검증했다.
관련240/240·전체5,590 수집만이며 actual 회전/API CA·trust와 별도 storage/API 승인은 대기다. 실제 적용과 TLS·역할/
client trust·제품 복귀 수용은 남는다. 첫 배포판의 P1/P2/P3 종료 조건이나 조건부 R2/R3의 범위를 늘리지 않는다.

2026-10-02 v0.251의 [pilot 자격 회전 준비와 부분 완료 복구](release-pilot-credential-recovery-v0251.md)는
R4/R5의 다음 필수 사고 복구 준비다. 기존 private 파일·schema·Secret CAS를 재사용하며 새 회계기/상태 권위를 만들지
않는다. DB5역할 원자 회전·응답 유실 대조·세션 부분 회수/별도 부재 조회와 CLI의 일반/사고 복구 모드를 로컬 검증했다.
같은 CA 일반 회전을 옛 노출 인증서 철회로 수용하지 않는다. actual 자격/API CA·trust 승인은 대기이고 실제 변경0이다.
현재 권한·제품 Pod0·고정 plan·Secret CAS·trust·제품 복귀의 공식 operator 통합/실제 수용은 남는다. 관련189/189·
전체5,539 수집만을 구분한다. 과거 작업이나 중복 시험을 새 완료로 세지 않으며 첫 배포판 종료 기준은 유지한다.

2026-10-02 v0.250의 [실제 image 반입과 배포 준비](release-pilot-current-image-v0250.md)는 R4/R5의 승인된 기존
TLS 반입/node ref-content/CPU0 smoke·UID 정리를 완료했다. rollout의 v0.248 허용·private 비교/public SHA 구분을
보정하고 실패/경쟁/재개를 시험했다. preflight 요약에서 pilot 비밀이 도구 출력에 포함된 사고 때문에 실제 rollout0이다.
DB5역할/API 개인키/cursor 회전 범위의 승인 응답을 기다리며 같은 승인 범위의 일반 image 교체와 별도 archive PVC/API
설치를 혼합하지 않는다. 이 기록은 O3 권한·GPU 정산이나 첫 배포판 완료가 아니다.

2026-10-02 v0.249의 [공식 image 검증](release-runtime-image-verification-v0249.md)은 R4/R5의 임시 검사 의존을 기존
설치 검증 CLI의 exact image 모드로 옮겼다. wheel/source/설치512·manifest·dependency31·CLI25를 실제 local 수용했으며
공개 image manifest 권한 결함을 보정했다. node 반입/제품 rollout·archive 실제 수용은 남는다. 새 회계기/필수 기능을
늘리지 않으며 신규 storage/API 변경 승인을 기다리는 동안 이미 승인된 image 반입을 이어간다.

2026-10-02 v0.248의 [영속 archive 설치 계약](release-pilot-archive-storage-v0248.md)은 R1/R4의 다음 필수 중앙 보존
경로다. 기존 store·intent/verify·receipt를 재사용하는 API-only PVC/설치 CAS를 구현했다. marker 유실 원문을 새 신원으로
재등록하지 않으며 config load나 snapshot prepare는 실제 owner/custody를 수용하지 않는다. current 권한/server dry-run은
확인했고 신규 storage/API 변경 승인은 대기다. systemd shared owner guard나 Credit tenant 경계를 낮추지 않는다.
다음 actual 설치·archive 재시작 readback은 최신 image와 동일 대상/승인 범위에서 수행한다.

2026-10-02 v0.247 후속은 [실제 원문과 중앙 ACK 연결](release-observation-central-relay-v0247.md)을 따른다. R1의 실제
보존 원문16/head/중앙 ACK16과 client 실패 뒤 새 공식 CLI 재개·멱등성을 수용했다. R4는 기존 outbox CLI에 pinned
CA/loopback TLS를 추가한 범위이며 전체 P2 사용자 절차 완료가 아니다. 원래 Gap/currentness Unknown·권한false를
유지한다. archive는 비활성이고 node 원본 ACK0·전체 user group 연결·O3 독립 source/정산은 남는다. 다음은 기존
archive의 영속 identity/ownership·설치/backup/재시작과 node-side ACK/전체 사용자 현재성이다. 아래 최초 계획의
미완료 중앙 수신을 반복하지 않으며 새로운 상태 권위나 회계기는 만들지 않는다.

2026-10-02 후속 적용은 [v0.246 fresh capture와 정리 복구](release-pilot-fresh-capture-v0246.md)를 따른다.
R1의 v0.245 observer image 계획 종료는 fresh actual accepted=true로 수용했으며 중앙 연결은 남아 있다.
R2는 실제 trial namespace 정상 종료가 system knownUID 정리를 막는 결함에만 적용했다. DeleteNext의 동일 UID 종료/404
허용과 기존 권한·CAS·불변 이력·원복 경계를 로컬/실제 재개로 검증했다. 노드 건강이나 Unknown quarantine의 조건을
광역 완화하지 않았다. 아래 표의 상태는 최초 계획 당시 판단이며 최신 결과는 이 후속 기록을 우선한다.

결론은 제품 목표와 안전 경계를 유지하면서 반복 작업, 수작업 의존, 서로 무관한 검증 조건의 결합을 줄이는 것이다.
기존 P1 추론 완결 → P2 설치와 사용자 여정 → P3 배포 수용 순서와 종료 조건은 유지한다.
정리·재시작 조건 변경은 첫 배포판의 복구나 수용을 막는 경우에 우선 적용하며, 선택 기능으로 범위를 늘리지 않는다.

[현재 상태](status.md), [첫 배포판 완료 기준](pilot-release-plan.md),
[기존 티켓](../handoff/sol-development/04-remaining-work.md),
[최근 실제 검증](release-pilot-approved-recovery-source-v0245.md)을 함께 따른다.
상충할 경우 최신 구현과 검증 범위를 대조하고, 과거 문서의 다음 작업을 현재 작업으로 반복하지 않는다.

## 유지할 제품 목표와 안전 경계

Python 중심의 API/CLI 배포판을 완성한다. 사용자는 허용된 이미지·명령·자원·저장소로 자신의 프로그램을 실행한다.
사용자·팀·프로젝트 권한, quota, 시간 제한, 진척·ETA, 제한된 클러스터 접근을 같은 설치에서 제공한다.
실제 다중 노드 GPU 학습·추론을 지원하고 Volcano는 배치, LWS는 추론 그룹 수명을 담당한다.
Credit은 결제가 없는 내부 사용 예산이며 OIDC는 제공자 독립적으로 유지한다. 웹 UI는 필수 완료 조건이 아니다.

다음 경계는 수정 대상이 아니다.

- API404, Pod 종료, 관측 누락, 시간 제한 만료만으로 GPU 물리 반환이나 재실행 차단을 추정하지 않는다.
- 합성 fixture, 서명된 NRI 원문, ACK를 실제 allocation/fence 권한으로 승격하지 않는다.
- Unknown 예약·Credit·호출 slot을 timeout, 임의 SQL, 새 프로젝트 생성으로 해제하거나 우회하지 않는다.
- 현재 권한 재검사, CAS, 멱등성, 불변 이력, 원자 회계·감사를 유지한다.
- 기존 중앙 usage/release·원장·Credit·journal을 재사용한다. 별도 회계기나 새로운 상태 권위를 만들지 않는다.
- 보존35DB를 시작하거나 migrate하지 않는다. 로컬 DB 시험은 새 `/tmp` PostgreSQL fixture만 사용한다.
- SQL001..062, uv.lock, 원본11문서 hash, 동결45자료와 기존 서명 원문·역사적 계약을 보존한다.
- 개발 호스트와 실행 클러스터를 구분한다. 비밀 자격과 민감 원문은 출력·커밋하지 않는다.
- 실제 작업 전 현재 대상과 승인 범위를 확인한다. 이미 승인된 같은 범위의 다음 단계는 반복 승인 없이 진행한다.
  대상·권한·호스트 영향·민감 데이터 목적지가 바뀌면 변경분을 기존 승인과 대조한다. 안전 검토를 우회하지 않는다.
- 외부 단계가 막혀도 독립 가능한 로컬 구현과 관련 시험은 계속한다.

## 확인된 사실과 개선 후보

다음 사실은 [v0.245 검증 기록](release-pilot-approved-recovery-source-v0245.md)과
[v0.244 자원 계약](release-pilot-resource-contract-v0244.md)을 근거로 한다.

| 구분 | 확인 내용 | 계획에 반영할 판단 |
| --- | --- | --- |
| 확인된 계약 불일치 | 제한 시간 종료는 Gap/LocalClose인데 기존 lifecycle은 Closed/no Gap만 수용했다 | 원문을 바꾸지 않고 계획 종료와 연속성을 구분한다 |
| 확인된 설정 결함 | 두 Pod 각각 default2Gi와 namespace 전체2Gi가 충돌했다 | 이미 수정한 자원 계약을 재사용하고 새 실제 실행으로 검증한다 |
| 확인된 표현 차이 | 동일 복원 데이터의 timestamp 표현이 세션 시간대에 따라 달랐다 | 이미 구현한 감사 트랜잭션 내부 UTC 정규화를 유지한다 |
| 확인된 미완료 | 실제 중앙 upload/head/ACK/재전송/currentness와 동일 실행의 정산이 미수용이다 | 조건 완화가 아니라 실제 통합과 증거 확보가 필요하다 |
| 개선 후보 | 생성과 삭제가 같은 노드 건강 조건을 요구한다 | 작업별 최소 조건을 검토하되 최근 실패 원인으로 단정하지 않는다 |
| 개선 후보 | 일반 rollout도 누적 restartCount 0을 요구한다 | 최초 기동과 장애 복구 판정을 구분할 필요를 검증한다 |

coordinator restart2는 관측값이며 최근 실패의 단독 원인으로 확인되지 않았다.
큰 문서나 많은 검사 자체만으로 과도한 설계라고 판정하지 않는다. 실제 실패, 반복 비용, 보호하는 경쟁 조건을 대조한다.

## 수정 항목과 채택 판단

아래 R1부터 R6은 이 계획 안의 추적 번호다. 기존 P1/P2/P3 티켓을 대체하거나 새 필수 기능 묶음을 추가하지 않는다.

| 항목 | 판단 | 기존 작업 연결 | 현재 상태 |
| --- | --- | --- | --- |
| R1 계획된 관측 종료와 관측 연속성 구분 | 채택 | P1-O1/O2 | 로컬 보정 완료, 새 image 실제 검증 필요 |
| R2 생성과 진단·정리 조건 분리 | 조건부 채택 | P1 복구 및 P2 운영 | 작업별 위험 분석과 구현 필요성 판단 전 |
| R3 최초 기동과 장애 복구의 재시작 판정 분리 | 조건부 채택 | P2 배포 및 P3 장애 수용 | 정책과 관찰 기간 미확정 |
| R4 수작업 흐름을 재개 가능한 공식 CLI 절차로 정리 | 채택 | P2 설치와 사용자 여정 | 기존 도구와 제품 경로의 차이 분석 필요 |
| R5 시험 순서와 완료 증거 정리 | 채택 | P1/P2/P3 공통 | 이후 변경 묶음에 적용 |
| R6 지원 범위와 첫 배포판 종료 조건 고정 | 채택 | P1-V1/V2 및 P2/P3 | 실제 수용한 지원 범위를 기록하며 진행 |

Credit 차단을 tenant에서 프로젝트 단위로 단순 축소하는 안은 보류한다.
공유 상위 예산과 신뢰 가능한 미확정 사용량 상한이 증명되지 않았으며, 첫 배포판에 새 위험 정책을 추가하지 않는다.

## R1 계획된 관측 종료와 중앙 연결

현재 로컬 보정은 Synchronize 완료, 부분 frame 없음, 계획된 시간 만료, 내구 terminal 저장, sequence/head 일치를
확인한 경우에만 DurationElapsed를 보고한다. 기존 Gap/LocalClose, 서명 원문, 권한 false를 유지한다.
이를 다시 설계하지 않고 새 image에서 실제로 수용한다.

30초 canary는 유한한 관측 시험이지 사용자 실행 전체의 관측기가 아니다. 현재 사용자 LWS의 60~870초 계약과
구분한다. 종료된 자료의 업로드/ACK는 해당 자료의 보존·수신 근거이지 현재 관측기의 생존이나 GPU 반환 증거가 아니다.

구현과 검증은 기존 archive/head/ACK·재전송 경로를 재사용한다. 실행 전체에 필요한 관측 범위와 source 신원·epoch·
session·rank·Pod UID 연결을 확인하고 과거 자료 수신과 현재성 판단을 분리한다. 새 source가 과거 누락을 소급 증명하지 않는다.

수용 조건은 fresh target/source의 계획 종료 수용, 원문 보존, 독립 소켓 원복, known UID 정리, 중앙 내구 수신과 ACK다.
응답 유실 후 재전송, 중복·순서 변경, 오래된 head/epoch, 철회, 재시작, Gap에서 안전한 거절 또는 Unknown 보존을 검증한다.
Sync 전 만료·부분 frame·sink 실패·EOF·SIGTERM·불시 Shutdown을 계획 종료 성공으로 처리하지 않는다.
이 단계 완료도 독립 allocation/fence나 회계 수용으로 표시하지 않는다.

## R2 작업별 진단과 정리 조건

[현재 목표 검사](../../scripts/nri_s1_live_session_lifecycle.py)는 생성·관찰·삭제에서 공통으로 노드 건강과 신원을 검사한다.
노드 장애 때문에 필요한 복구 작업까지 막힐 수 있는 구조적 위험이 있지만, 무조건적인 force-cleanup으로 바꾸지 않는다.

| 작업 | 제안하는 조건 | 허용하지 않을 해석 |
| --- | --- | --- |
| 생성과 socket lease 시작 | 현재 신원·boot/runtime·건강·권한 전체 검사 | 과거 정상 상태로 신규 변경 승인 |
| 실패 조회와 증거 보존 | 현재 대상·권한 확인, 건강 저하를 결과에 기록 | 오래된 조회를 현재 상태로 표시 |
| 지정 API 권한 회수와 일부 known UID 정리 | 현재 권한, exact UID, 의존 관계, CAS와 불변 이력 | API 부재를 host 중단이나 물리 반환으로 표시 |
| host 변경 구성요소 정리 | 추가 host 변경 가능성 차단 또는 유효한 격리·복구 증거 | Secret/RBAC 삭제만으로 실행 중 자격 소멸 추정 |
| 소켓 원복과 자원 반환 판정 | 각각의 독립 적격 증거와 중앙 심사 | 정리 성공을 반환·Credit 해제 근거로 재사용 |

대상 신원과 가용성 검사를 개념적으로 분리하되 기존 boot에 묶인 복구 receipt를 새 boot에 그대로 적용하지 않는다.
생성 응답 불명, replacement UID, stale head, 동시 worker, 소켓 재변경 가능성은 계속 차단한다.
독립 복구 증거와 기존 cleanup journal을 재사용하고 보호 원문·key·outbox는 승인 없이 삭제하지 않는다.

시험은 같은 대상의 NotReady·cordon·pressure에서 허용된 읽기/정리와 금지된 생성을 구분한다.
동시에 권한 철회·UID 교체·boot 변경·응답 유실·경쟁·재시작·복구 증거 변조를 검증한다.
실제 host 쓰기 또는 미확인 자원 반환이 가능하면 해당 단계는 계속 차단한다.

## R3 재시작 판정의 목적 분리

[현재 rollout](../../scripts/update_release_pilot_runtime.py)의 누적 restartCount 0 조건은 최초의 깨끗한 기동 시험에 유지할 수 있다.
장애 복구 수용에서는 과거 재시작 횟수와 현재 안정성을 분리한다. 단일 NRI observer의 관측 연속성 정책은 별도로 유지한다.

복구 판정에는 정확한 image/imageID, Deployment와 ReplicaSet의 현재 소유 관계·revision, 완전한 container 상태,
readiness, init 완료, 단조 시계로 측정한 안정 구간 동안의 추가 재시작 없음이 필요하다.
관찰 기간은 실제 지원 시간과 장애 시험으로 정하며, 임의의 짧은 창으로 통과시키지 않는다.
Pod UID가 바뀌면 관찰 구간을 이어 붙이지 않고 새 구간으로 시작한다. 현재성 및 CAS 검사는 생략하지 않는다.

시험은 1회 재시작 뒤 안정화, 지속 재시작, 순간 readiness, 상태 배열 누락, 잘못된 image,
동시 rollout·Pod 교체·권한 철회·검증 프로세스 재시작을 포함한다. 단일 observer restart를 정상 연속 관측으로 수용하지 않는다.
이 수정이 현재 배포/복구 수용을 막지 않으면 별도 정책 확장보다 필수 P1 연결을 우선한다.

## R4 기존 경로를 사용하는 공식 CLI와 재개

기존 공식 API/CLI와 도구를 먼저 조사한다. 새 상태 저장소나 회계기를 추가하지 않고 기존 journal/head/CAS·
멱등 key·중앙 명령으로 상태 조회, 실행, 결과 대조, 재개, 정리를 제공한다.
명령 이름과 API 추가 여부는 현재 공개 계약을 검토한 뒤 확정한다. 이 문서의 제안을 이미 있는 endpoint로 표시하지 않는다.

사용자는 완료·미완료·결과 불명을 구분하고 다음 가능한 작업과 필요한 근거를 확인할 수 있어야 한다.
응답 유실 후 reconcile 없이 POST/외부 실행을 반복하지 않는다. 이미 완료한 archive/import/복원은 후속 보고 실패로 재실행하지 않는다.
경쟁하는 worker를 멈춰야 한다면 기존 CAS와 실제 worker Pod0 barrier를 유지한다. 이는 GPU 반환 증거가 아니다.

서명 key, token, DB 자격을 인자·로그·저장소에 노출하지 않는다. 긴 외부 I/O를 DB transaction 안에서 기다리지 않는다.
이미 승인된 범위의 진행과 변경된 범위의 확인을 구분하며 매 변이 단계의 현재 권한 재검사를 유지한다.
반복 조회 최적화는 경쟁 창을 분석한 뒤 수행한다. 두 번 같은 GET 결과는 클러스터 전체의 원자 snapshot이나 fence가 아니다.

시험은 create/delete/정산 응답 유실, 각 내구 단계 전후 종료와 재시작, 같은 명령의 동시 실행,
stale head/revision, 권한 철회, 실제 대상 교체, 부분 완료에서 중복 효과와 중복 차감이 없음을 확인한다.
P2 수용은 같은 배포에서 DB 수동 편집이나 개인 임시 driver 없이 문서와 공식 절차만으로 사용자 여정과 복구를 수행하는 것이다.

## R5 변경 묶음별 검증과 증거

각 묶음은 계약·구현·실패/경쟁/재시작 시험·문서를 함께 완료한다.
소스가 안정화된 뒤 최종 관련 시험을 실행하고, 실제 통합이 필요한 부분은 실제 환경에서 별도로 검증한다.
후보 소스가 고정되면 전체 회귀를 수행한다. 문서만 바뀐 작업은 문서 링크·해시·diff 검증이면 충분하다.

수집·실행·통과·실패·오류·건너뜀 수, 대상 commit 또는 source hash, 실행 중 변경 여부를 구분한다.
겹치는 관련 시험 수를 합산하지 않는다. 이전 commit의 전체 통과를 변경 후 전체 통과로 표시하지 않는다.
개발 호스트의 합성 fixture와 실제 클러스터 검증, 실행 당시 관측과 현재 상태도 구분한다.

기준 기록의 5,340건은 전체 수집 수다. 5,318 전수 통과는 최신 보정 전 결과이며, 최종 source 집중 시험은 81/81이다.
이 수치는 계획 작성으로 새로 실행한 시험 결과가 아니다. 향후 결과는
[시험 절차](../handoff/sol-development/05-test-runbook.md)와 최신 증거에 기록한다.

## R6 지원 범위와 배포 종료 조건

첫 배포판은 실제 수용한 노드·런타임·GPU·규모·실행시간·이미지·저장소 범위를 고정한다.
H200만을 요구하지 않으며 현재 관측기 지원 아키텍처와 CPU 진단의 다중 아키텍처 참여를 구분한다.
지원 범위를 늘리는 새 GPU/아키텍처·무제한 규모·장시간 상시 서비스·UI·HA/SLA는 필수 결함이 아니라면 후속으로 분류한다.
OIDC 제공자 독립 개발은 계속하되 시험 issuer를 실제 사내 SSO 수용으로 표시하지 않는다.

P1 수용은 같은 실행의 원시 증거·독립 allocation/fence·현재 심사·멱등 원자 usage/release·원장·Credit,
실제 지원 GPU 두 rank 결과·진척/ETA·drain/정산이다. CPU 시험, NRI 서명, API 삭제만으로 대체하지 않는다.
정산 후 hold/quota 0은 적격 증거로 정산한 해당 실행에 적용한다. 모든 과거 Unknown을 무조건 지우는 조건이 아니다.
과거 Unknown이 공유 예산에 영향을 주면 합법적인 복구 또는 공유 위험 격리 근거 없이 새 프로젝트/tenant로 우회하지 않는다.

P2는 같은 설치에서 운영자 구성, 사용자 학습·추론, 제한 credential 발급·거절·철회, 중지·정산과 재개를 검증한다.
P3는 정한 규모·시간의 동시 사용자, DB/worker 장애, upgrade·backup/restore, 외부 source/key/epoch 회수와 격리 복구를 수용한다.
usage/ledger0인 backup의 데이터 일치는 비영 정산 복구, managed role/ACL, 외부 보관, 운영 RPO/RTO를 대체하지 않는다.
복원 후 과거 실행·자격이 부활하거나 이중 실행·차감되지 않아야 한다. 불확실 상태는 격리를 유지한다.

## Credit 차단 범위를 보류하는 이유

[현재 Credit 검사](../../packages/server/src/gpu_platform/adapters/postgres/credit_execution.py)는 tenant 범위에서 Unknown·
기한이 지난 미해제 hold와 과거 초과 사용 위험을 확인한다. 예산도 tenant·principal·team·project 네 계층을 공유한다.
프로젝트 A가 계속 실행되는지 모르는 상태에서 B를 승인하면 같은 상위 예산을 초과할 수 있다.
hold의 예상액과 max runtime은 신뢰 가능한 실제 미확정 사용량 상한이나 실행 중단 증거가 아니다.

따라서 프로젝트별 단순 필터, timeout 환불, 월 변경에 따른 부채 소멸, 수동 SQL 해제를 도입하지 않는다.
차단 이유와 영향 범위·복구 절차의 사용자 설명은 개선할 수 있지만 기존 개인정보·다른 주체 예산 노출 제한을 유지한다.
위험 상한과 공유 예산의 원자 보장이 필요한 새로운 완화 정책은 첫 배포판 후속 검토로 남긴다.

## 구현 순서와 미완료 조건

1. P1-O1/O2의 이미 구현한 보정을 offline build/import/ref-content/CPU smoke 뒤 fresh source에서 실제 수용한다.
   현재 node boot/socket inode·owner·source 신원을 재검사하고 기존 승인 범위의 수명 관리와 독립 원복·UID 정리를 검증한다.
2. 기존 중앙 archive/head/ACK·응답 유실 재전송·재시작·현재성 경로를 실제로 연결한다.
   동시에 P1-O3의 신뢰 주체·allocation/fence 출처·동일 attempt 이력·중앙 심사와 과거 Unknown 처리의 실행 가능성을 점검한다.
   이 사전 점검은 O1/O2 완료 없이 실제 회계 수용을 선언하거나 미승인 host 변경을 시작하라는 뜻이 아니다.
3. 적격 동일 실행의 P1-O3 중앙 usage/release·원장·Credit을 비영 사용량으로 수용한다.
   필요한 정리 조건 수정만 R2로 묶고, 과거 누락 자료가 없으면 Unknown을 유지한다.
4. P1-V1/V2의 제품 API/CLI 실제 CPU 및 지원 GPU 사용자 실행·결과·진척/ETA·drain/정산을 완료한다.
5. P2에서 R4를 기존 도구와 제품 경로에 통합하고 문서만으로 설치·자격 관리·사용자 여정·복구를 검증한다.
   R3는 필요한 배포/장애 수용 묶음에 포함한다. 독립 로컬 준비는 앞선 외부 단계가 막혀도 계속할 수 있다.
6. P3에서 지원 범위의 장애·업그레이드·민감 backup/restore·격리·독립 복구 승인·RPO/RTO와 최종 전체 회귀를 수용한다.

각 단계는 현재 상태, 실제 증거, 미완료 조건, 다음 개발·시험을 남기고 관련 변경을 검토·커밋한 뒤 작업 트리를 확인한다.
완료 비율·날짜를 근거 없이 선언하지 않는다. R1 capture 완료를 P1 전체 완료로 표시하지 않으며,
R2/R3나 보류한 새 정책을 불필요하게 확장해 첫 배포판 종료 시점을 미루지 않는다.

## 계획 저장의 검증 범위

이번 변경은 이 계획과 현재 상태·티켓 문서의 연결만 저장한다. 제품 코드·image·DB·cluster·goal 상태는 변경하지 않는다.
실제 작업의 과거 증거 JSON은 수정하지 않는다. 문서 검증 결과는 이번 커밋의 작업 기록을 따르며,
제품 회귀나 실제 클러스터 시험을 새로 실행한 것으로 보고하지 않는다.

계획 저장 검증은 실제 실행했다. `check_design.py`의 요구사항268행·원본11hash·내부 링크3,033개·코드 fence 균형,
인계9문서의 내부 링크528개, baseline의 동결45 SHA 일치, `git diff --check`를 통과했다.
새 계획의 중국어 문자0을 확인했다. 제품 시험 수집·실행0, 실제 DB/cluster 작업0이며 제품·SQL·lock 변경0이다.
