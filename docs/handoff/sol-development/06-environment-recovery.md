# 06 — 환경·보존·실제 시험·장애 복구 인계

## 2026-11-12 현재 — 실제 수명 수용 뒤 정상 native 연결

[직전 실제 수명](../../design/kubelet-ssh-actual-acceptance.md) · [새 연결/영향](../../design/native-ssh-pair-handoff.md).
workstation1/Spark의 GPU 없는 kubelet 한정 SSH 수명은 완료했다. 기존 sudo TTY/키·kubeconfig를 사용하며 상위 권한을 새로 요구하지 않는다.
이번 실제6조회는 같은 관리자 신원·지정 UID/boot/namespace·양 노드 Ready metadata만 확인했다. SSH/sudo/host·서비스/GPU/실제DB 변경0이다.
SSH native child의 권한 축소는 새 프로세스 자신에게만 적용할 구현이며 기존 host 정책/RBAC·wrapper·source119/S1을 바꾸지 않는다.
그 권한 축소·native/S1/GPU는 아직 실제 실행하지 않았다. 합성 syscall/CPU pipe668통과를 실제 노드/GPU 수용으로 해석하지 않는다.
양쪽 인증 실패/지연은 원래 객체를 보존하고 자동 kill/재전송·재기동/정산하지 않는다. 진단 owner·과거 retired FD/packet을 입양하지 않는다.
보존35DB 비기동·새 `/tmp` PG만 사용/종료·제거와 SQL68/lock/원본11/동결45/내구92·직전 audit53/이번26참조를 확인했다.
다음은 현재 native 선언/원래 S1→정상 사용자 LWS GPU·비영 중앙 정산이다. 아래는 이전 이력이다.

## 직전 — 2026-11-07 관측 중단 사고 종결 완료

[실제 범위/회계·다음](../../design/observer-interruption-disposition.md) ·
[최신 검증](../../evidence/observer-interruption-disposition-2026-11-07.json).
이번 group27becae2/attempt5000875d만 사고4e9388bb로 종결했다. 예약2/hold780μC·연결quota6개는 공식 반환됐고
node 사고 quarantine은 해소됐다. 원래 attempt 영구 retirement·미측정 Unknown·물리 반환/정상 정산 false는 유지한다.
같은 중앙/gateway3e2de0ec/schema068·노드5ec9cace/986·boot/helper·GET8/route bound spec·system Pod0/quota0을 확인했다.
기존 source119와 기존/이번 S1 raw/history/불변 봉인을 보존했다. 기존 S1을 풀거나 root/FD/키를 재구성하지 않는다.
새 K8s 객체·RBAC·host 설정·driver/reset/reboot/서비스·source 회전0이다. 별도 계정 심사는 독립된 사람의 심사가 아니다.
다음은 현재 EndpointSlice·CA/IP SAN·정확 egress를 대조해 native backend를 쓰는 새 원래/관측 수명의 정상 GPU/비영 정산이다.
종결한 사고·source probe/봉인·공급/GET8·driver 작업을 반복하지 않는다. 아래 Unknown 유지/복구 대기는 당시 이력이다.

## 직전 — 원래 S1 수용·관측 API 중단 원복

[실제 현재 조건/다음](../../design/original-observer-endpoint-cut.md) · [검증](../../evidence/original-observer-endpoint-cut-2026-11-07.json).
중앙/gateway는3e2de0ec/schema068, 두 노드는5ec9cace/986 설치를 유지한다. 원래 S1/이미지 준비2개·
예약 전 원문24,576바이트를 수용했으나 observer2 API TCP timeout으로 native/GPU 전 중단했다.
새 group27becae2/attempt5000875d의 GPU2/Credit780μC Unknown은 보존하며 과거 종결 사고와 구분한다.
원래 frame2 exit0/자격 제거·NRI 원래 socket lease 공식 복구/독립 stat·22 UID 정리/system quota0을 수용했다.
원래 source119·새/은퇴 S1/불변 차단·GET8/route UID·노드 boot/helper·보존35DB 비기동을 유지한다.
CPU TLS probe는 정확 backend10.1.92.12:6443만 허용해 양 노드 backend/Service TLS1.3을 수용했다.
다음 계획은 현재 Service/EndpointSlice·CA/SAN을 다시 대조해 기존 `--api-server`에 검증한 backend를 지정한다.
전체 egress·cluster-admin·새 host 권한을 추가하지 않는다. 기존 실패 계획/Pod는 수정·재생하지 않는다.
다음은 이번 새 중단의 기존 공식 복구/독립 결정→새 수명의 GPU/비영 정산이며 이전 사고/공급/driver는 반복하지 않는다.
아래의 설치940/source7·각 현재/다음은 당시 환경 이력이다. 최신은 status/04의 맨 위를 우선한다.

## v0.829 후속 이력 — 두 노드940/source7/중앙 정렬·17임시UID 정리

[현재 환경·실제 경계·다음](../../design/runtime-observation-deployment.md) · [검증](../../evidence/runtime-observation-deployment-2026-11-03.json).
동일 개발 W1/Spark의 원래 UID/boot/helper·권한을 확인해 새 `/var/lib/gpu-platform/runtime-pilot-3a107d6a0ea726a6459ad3ca8bb44579`에 각45자료/940파일을 공식 단회 설치·별도 helper로 옛933/manifest40·55/source328·329까지 대조했다. FIRST/layout/key/CNI 공개자료 준비·원래4ID CAS6→7/옛401×4·중앙 image `local-v0829-operating-3a107d6a0ea7` 실제 TLS import/CPU smoke/원래5대상 CAS·Ready3/사용자 worker0을 수용했다. 새 API Pod는 `gpu-platform-api-75d4d98cf8-5wpzm`/UID `775ce060-7ba2-4fb2-b5a4-a040cff60c50`이며 후속 current 입력을 갱신한다. 과거 API pin을 재사용하지 않는다.
설치4/FIRST4/source4/import·smoke5=17원래 임시UID 정리/system quota0·source657/새82·원문92·과거 닫힌 owner/S1/프로세스/unit/cgroup/route/빈 native root/Memory0·로그8 inode·bytes·SHA 보존이다. 원래 DB/PVC/분리gp_api verify-full READONLY·GET4/가드2/gateway0·Unknown180/청구0/GPU2·SQL66/lock/원본11/동결45/보존35DB 비기동 유지·관련2,044통과/현재 전수0·audit406이다. 새 RBAC·reset/드라이버/재부팅/서비스중지0·새940 native/root/GPU/반환/정산 수용0이다. 다음 같은 새 설치/source7/새 API의 현재 원래 author/native 실행 인계·실패/경쟁/재시작→실제P1→동일P2/P3/RC·첫 배포판 미완료다. routine 재승인·완료 gate 반복·Unknown/quota 우회는 없다.

## v0.829 후속 이력 — 원래 사전 검사 통과·세 수명 종료/6UID 정리 수용

[영향·실제 범위·다음](../../design/transient-table-provenance.md) · [검증](../../evidence/transient-table-provenance-2026-11-03.json).
동일 승인 W1 boot/helper/system namespace/native14/Memory stage/2611 prefix를 매 수명 대조·유효940/변경11/불변929를 원래 owner 메모리에서 검사했다. metadata program3/link 최대6/map·pin0·같은112MiB 버퍼/기존 기한·행 상한이며 프로그램/ABI/권한/서비스/노드 변경0이다. 코드3종 각1회 중 최종118.553초 사전 검사만 통과·중간2거절은 별도다. root boundary slot/claim0/journal 불변·GPU/사용자 호출0·세 daemon exit0/parent done·총6UID/RV 정리/Memory0/제어 exit0을 확인했다.
각 별도 helper의 S1/process/unit/cgroup/route/빈 native root/기존 로그5·6·7 inode·bytes·SHA를 대조·최종 로그8 보존이다. GET4/source6/옛401×4/원문92·Unknown180/청구0/GPU2·원래 API/DB/PVC/Ready3/user-worker0/가드·SQL66/lock/원본11/동결45/이전333참조 검사 보존이다. 관련1,442통과/신규24·현재 전수 미실행·설치933/2611/source6 그대로·새 전체 설치/중앙 전환/GPU/반환/정산0이다. 다음 보정 전체940의 필요한 공식 공급/실제 적용·원래 native/독립 제어 인계→실제P1→동일P2/P3/RC·첫 배포판 미완료다. 기존 승인 범위의 routine 재질문/단독 관측 gate 반복은 하지 않는다.

## v0.829 후속 이력 — 늦은 원래 cohort 인계·단회 owner 종료/2UID 정리 수용

[영향·실제 한계·다음](../../design/late-original-cohort.md) · [검증](../../evidence/late-original-cohort-2026-11-03.json).
개발 전용 기존 승인 W1 boot/helper/system namespace/native14/Memory stage/2611 prefix를 대조·유효940/변경11/불변929를 원래 owner 메모리에서 검사했다. 기존 metadata program3/global link3를 재사용하며 새 cohort당 원래 pidfd1/link3만 일시 추가·동시 link 최대6/map·pin0·각4 session/총45초·같은112MiB CPU 버퍼다. 실제 targeted 경로 실행 수용은 미확정·GPU/서비스/드라이버/reset/재부팅/RBAC/DB 변경0이다.
원래 owner1회59.588초 mm/VMA coverage 거절·slot/claim0/journal 불변·daemon exit0/parent done·2UID/RV 정리/Memory0/제어 세션 exit0·별도 S1/process/unit/cgroup/route/빈 native root/기존 로그4 inode·bytes·SHA 보존을 확인했다. GET4/source6/옛401×4/원문92·Unknown180/청구0/GPU2·원래 API/DB/PVC/Ready3/user-worker0/가드·SQL66/lock/원본11/동결45/이전246참조 보존이다. 단독 probe2,960 task/불일치0은 원래 owner 수용이 아니다. 관련1,418통과/신규19·현재 전수 미실행·새 전체 설치/중앙 전환/GPU/반환/정산0이다. 다음 원래 owner 수명 안의 잔여 mm/VMA 양성 coverage 인계·실패/경쟁/재시작→독립 반환/실제P1→동일P2/P3/RC·첫 배포판 미완료다. 기존 승인 범위는 routine 재질문 없이 진행한다.

## v0.829 후속 이력 — 두 완전 cut 원래 owner 단회·종료/2UID 정리 수용

[영향·잔여 조건](../../design/host-cut-join.md) · [검증](../../evidence/host-cut-join-2026-11-03.json).
같은 W1 boot/helper/system namespace/native14/Memory stage/2611 prefix에서 불변929 root/mode/SHA·변경11 원문/SHA의 유효940을 원래 새 owner 메모리에 결속했다. metadata program/link 각3·map/pin0·같은112MiB CPU 버퍼·순차8 iterator(기존 대비 task-only2 추가) 외 host hook/권한/서비스·GPU 호출·source/DB/Unknown 변경0이다. 첫 cut mm/VMA coverage59.308초 거절·root slot/claim0/journal 불변·원래 daemon exit0/parent done·2UID/RV 정리/Memory0·제어 세션 exit0을 확인했다. 별도 helper의 S1/process/unit/cgroup/route/빈 native root·이전 로그3개 inode/bytes/SHA도 보존됐다.
공식GET4/source6/옛401×4/원문92·Unknown 보류180/청구0/GPU예약2·원래 API/DB/PVC/Ready3/user-worker0/가드·SQL66/lock/원본11/동결45/보존35DB/직전173참조를 보존·검증했다. 관련1,399통과/새36·현재 전수0·새 전체 설치/중앙 전환/GPU/반환/정산0다. 다음 원래 task/mm 수명과VMA coverage의 NULL·개별·공유 구분/양성 수집 보정·실패/경쟁/재시작→필요한 전체 owner/native 인계·실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 봉인 ELF pin 로컬 검증·기존 클러스터 GET-only 확인

[영향·미완료 조건](../../design/sealed-executable-pin.md) · [검증](../../evidence/sealed-executable-pin-2026-11-03.json).
이번 변경은 원래 kernel pidfd의 완전 봉인 CPU ELF 읽기 전용 pin이며 추가 FD는 해당 핸들과 함께 닫는다. 부모 pin을 fork 자식/재시작한 다른 프로세스로 인계·재결속하지 않는다. exe close 오류에서도 자기 pidfd 정리를 수행하고 GPU FD·hook/서비스/host 설정·권한·DB/Unknown/Credit는 변경하지 않는다. 실제 로컬 CPU 실패/경쟁/exec/fork/종료/FD 복구와 기존 응답 유실·재시작 관련592통과/신규36·현재 전수0다.
실제 인증/노드3 Ready·원래 W1/Spark boot/API·DB UID·제품5 Pod Ready/PVC2 Bound·system quota Pod0만 GET-only로 확인했다. owner/BPF/GPU 기동·새 설치/source/중앙 전환0·실제933/2611/source6/기존940-add2 공급물 유지다. 이전150 private 참조·SQL66/lock/원본11/동결45/보존35DB를 보존했고 이번에 민감 DB/원문을 새로 검증한 것으로 표시하지 않는다. 다음 task 수명/완전 coverage 보정과 필요한 전체 owner/native 실제 인계·실제P1→동일P2/P3/RC이며 전체 owner 성능/GPU 수용은 잔여다.

## v0.829 후속 이력 — 완전 Python940 실행 검증·원래 종료/이전 로그2 보존

[정확한 영향·다음](../../design/complete-owner-handoff.md) · [검증](../../evidence/complete-owner-handoff-2026-11-03.json).
같은 W1 boot/helper/권한·system namespace/native14·2611 prefix에서 원래 owner1수명을 검사했다. 불변930 root 소유/mode/SHA와 새 wheel의 변경10모듈을 자기 메모리에서 확인·전체940 Python 의존만 수용했다. 공개269917바이트/SHA를 argv 한도 때문에103356바이트로 압축·원문 길이/해시 검사·자격은 기존 Memory stage 분리다. 새 파일 설치/전체 node 공급 적용·GPU/root boundary 장착·서비스/reset/driver/reboot·노드/RBAC/DB/Unknown 변경0이다.
실제 preflight78.342초 거절·slot/claim0/journal 불변·원래 daemon exit0/parent done·자기2UID/RV 정리/system quota0/Memory0·별도 원래 process/unit/cgroup/S1/route/빈 native root와 이전 로그2개 inode/bytes/SHA 보존을 확인했다. 첫 table 쌍 task-row/coverage 신원·birth 거절과 ELF hash5276/62.144초를 진단했다. PID/args/locals/원문은 계측하지 않았으며 정확 새 task/PID 재사용·stream 종류는 미확정이다.
새 V6 각45자료/940파일·고정161도구/원래 public Go1409 복사·backup 공개9자료는 로컬 공급 수용이며 기존 설치933/2611/source6는 불변이다. 공식GET4/옛401×4/원문92·Unknown6/보류180/청구0/GPU예약2·원래 API/DB/PVC/Ready3/user-worker0/가드와 SQL66/lock/원본11/동결45/보존35DB를 유지했다. 관련135통과/새 운영자20·직전1,327 미가산/현재 전수0·첫 배포판 미완료다. 다음 task 수명 결합/불변 ELF 비용 후보의 current·실패/경쟁/재시작과 필요한 변경본 원래 인계이며, 이번 공급/관측을 반복 gate로 삼지 않는다.

## v0.829 후속 이력 — 전역 관측·원래 owner 종료/2UID 정리·기존 설치 보존

[영향·검증 수준·잔여](../../design/global-host-census.md) · [검증](../../evidence/global-host-census-2026-11-03.json).
기존 승인 helper/boot/계정 아래 전체 전역 관측 각1회·program3/link3/iterator6씩/동시1/map·pin0·CPU buffer117,440,624바이트·일시 file/mm 참조와 mmap read lock 영향을 대조했다. W1/Spark 모두 전체 metadata와 자기 FD 복구 수용·GPU 호출/FD복제·서비스/reset/driver/reboot·RBAC/노드/DB 변경0이다.
같은 승인 system namespace/native14에서 W1 원래 owner1수명의 CPU daemon/parent와 임시 Pod·NetworkPolicy2개를 사용했다. 새 공개6모듈은 메모리만·설치933은 불변이다. preflight90,922ms 거절·slot/claim0·journal 불변·원래 daemon exit0/parent JobRemoved done·Memory 자격0·2UID/RV 정리/system quota0·별도 process/unit/cgroup/S1/이전 로그/route/빈 native root를 확인했다. 세부 진단은 미수집이며 기존 설치의 legacy3모듈 부재를 확인·거절 원인과 구분했다. 기존 report의 kernel load/attach false 필드는 root boundary 한정으로 정정 해석하며 읽기 전용 metadata BPF까지0이었다고 주장하지 않는다.
초기 로컬 제어는 stdin 닫힘으로 dry-run3자료만/실제 생성0·자기 SIGINT exit130·새 retained-stdin 수명으로만 실제 수행했다. 종료 뒤 추가 receive의 EOF 거절1은 로컬 진단에 보존·효과 재시도0이다. 공식GET4/source6/옛401×4/원문92·Unknown6/보류180/청구0/GPU예약2·원래 API/DB/PVC/Ready3/user-worker0/가드·933/2611·SQL66/lock/원본11/동결45/보존35DB를 보존한다. 다음 완전940/add2 의존·진단 closure의 원래 owner/current/native 인계와 필요한 공급/적용·실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 일반 host metadata 수명 정리·Spark 전체/W1 부분 구분

[영향·정리·잔여](../../design/host-task-census.md) · [검증](../../evidence/host-task-census-2026-11-03.json).
원래 두 노드 boot/helper/계정/exec 권한을 전후 대조·공개5모듈을 자기 메모리에서 실행했다. 최종 소스의 자기 CPU zombie2/양성 빈 table/원래 child.wait exit0·Spark554 process/2,873 task 전체 metadata·W1 516 process/2,893 task 뒤 pidfd_open 거절/own FD 정리다. 최종 순차program/link2,144/iterator4,288·최대동시2/map/pin0·일시 file 참조 영향과 총량을 기존 승인과 대조했다. GPU호출/FD복제/reset/driver/reboot·서비스/host파일/노드/RBAC/DB 변경0·새 설치/source 회전/중앙 rollout0이다. 이전 소스 RKE2/부분 sweep은 최종 수용에 합산하지 않는다.
공식GET4/source6/옛401×4/원문92·Unknown6/보류180/청구0/GPU예약2·원래 API/DB/PVC/Ready3/user-worker0/가드·933/2611·SQL66/lock/원본11/동결45/보존35DB 보존·관련1,259통과/신규32/audit51·현재 전수0다. metadata 핸들은 권한 핸들이 아니며 zombie/POLLIN도 GPU 반환이 아니다. 다음 전체 task 수명/coverage와 취득 경쟁 보정·실제 owner/native 인계→실제P1→동일P2/P3/RC·Unknown 우회/반복 reader gate0·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 인프라/RKE2 관측 종료·원래 서비스/제품 보존

[영향·잔여](../../design/task-file-infrastructure.md) · [검증](../../evidence/task-file-infrastructure-2026-11-02.json).
현재 W1/Spark 원래 boot/helper/계정/exec 권한 아래 공개4모듈을 메모리 실행·원래 인프라6/RKE2 1의 보유 pidfd metadata7관측/자기 FD 복구7을 확인했다. 총 program/link14/iterator28·map/pin/상시 hook0·일시 file 참조 영향을 기존 승인과 대조했다. GPU 호출/FD복제/reset/driver/reboot·서비스/host파일/노드/RBAC/DB 변경0·새 설치/source 회전/중앙 rollout0다.
전체 host membership6호출 중 W1 3거절/1완료·Spark2완료/동일이다. FD나 membership 양성은 owner 전체 census/물리 반환/정산이 아니다. 공식GET4/source6/옛401×4/원문92·Unknown6/보류180/청구0/GPU예약2·원래 API/DB/PVC/Ready3/user-worker0/가드·933/2611·SQL66/lock/원본11/동결45/보존35DB 보존·audit21·이번 pytest0/직전1,159 미가산·현재 전수0다. 다음 허용과 별개인 일반 host 원래 metadata reader 연결·membership 경쟁 보정/실제 owner/native 수용→실제P1→동일P2/P3/RC·현 한정 연결 재배포/Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 helper의 task/table CPU 검증·자기 수명 정리

[실제 영향·잔여](../../design/task-file-census.md) · [검증](../../evidence/task-file-census-2026-11-02.json).
원래 W1/Spark boot/helper/계정/exec 권한을 전후 확인·제품4모듈을 자기 메모리에서 실행했다. 자기 CPU 자식1개씩/4 TID·자기 thread2개 CLONE_FILES unshare·안정/FD 변동4수집·원래 child exit0/자기 FD 집합 복구·churn 중첩2회다. 총 program8/익명 link8/iterator16·map/pin/상시 hook0·GPU/host파일/서비스/노드/RBAC/DB 변경0·새 설치/source 회전/중앙 rollout0이다. file callback의 일시 참조가 실제 GPU의 마지막 fput을 늦출 수 있음을 다음 실제 영향 범위에 포함하며 이번에는 자기 CPU FD만 사용했다.
공식GET4/source6/옛401×4/원문92·Unknown6/보류180/청구0/GPU예약2·중앙 Ready3/user-worker0·원래 API/DB/PVC/가드·실제933/2611 보존이다. 관련1,159통과/신규61·audit29·현재 전수0·SQL66/lock/원본11/동결45/보존35DB 유지다. 로컬 admission 연결은 완료했지만 실제 전체 host/인프라/native·GPU/반환/정산은 미수용·전체 task 변동 거절은 남는다. 다음 이 실제 인계·실패/경쟁/재시작과 필요한 고정 전체 공급/적용→실제P1→동일P2/P3/RC·Unknown 강제 해제/기본 CPU 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 같은 helper의 익명 task_file CPU 관측 종료

[실제 영향·정리·다음](../../design/task-file-observation.md) · [검증](../../evidence/task-file-observation-2026-11-02.json).
현재 W1/Spark boot/helper/계정/exec 권한을 재검사·공개 제품2모듈을 자기 메모리에만 전달했다. 공개 BTF를 읽고 원래 pidfd CPU 자식1개씩에서 각2회 수집했다. 실제 program4/익명 link4·자기 FD 집합 복구4/원래 자식 exit0·map/pin/상시 hook0이다. GPU·host파일/서비스/노드/RBAC/DB 변경0·설치/FIRST/source 회전/중앙 rollout0이다. 빈 transport를 coverage나 반환으로 삼지 않았고 실제 admission은 여전히 기존 backend다.
공식GET4/source6/옛401×4·원문92·Unknown6/보류180/청구0/GPU예약2·실제933/2611/Ready3/user-worker0·DB/PVC/가드를 보존했다. 관련323통과/새91·audit35·현재 전수0·SQL66/lock/원본11/동결45/보존35DB 유지다. 다음 원래 task·공유/비공유/빈 FD table coverage·admission 연결→native/독립 반환/실제P1→동일P2/P3/RC·추가 GPU 필수/Unknown 강제 해제/기본 CPU 시험 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 현재2611/source6 원래 검사 종료·서비스 원복

[실제 영향·진단·다음](../../design/admission-census-failure.md) · [검증](../../evidence/admission-census-failure-2026-11-02.json).
기존 개발 승인 native14/정확 prefix·원래 helper/boot/권한 아래 원래 두 수명을 새로 검사했다. W1 FD stat 소실·Spark 전후 task 집합 불일치로 root slot/claim/커널 장착 전 거절했다. 원래 daemon exit0/parent JobRemoved(done)2·4UID/RV 정리/system quota0·Memory 자격0·별도 S1/원래 프로세스·unit/cgroup 종료/로그1씩/route·빈 native root를 확인했다. Spark gdm/Ollama만 정상 stop/start·원래 파일/enable과 RKE2 등4unit 보존·이전 GUI 세션 내용 복원은 아니다. reset/driver/reboot/RBAC/DB/PVC 변경0이다.
공식GET4/source6/옛401×4·원문92·Unknown6/보류180/청구0/GPU예약2·중앙 Ready3/user-worker0·DB/PVC/가드 보존이다. 제품 오류 진단2모듈만 로컬 보정·관련1,007통과/새23·audit121·현재 전수0·새 실제 배포0다. 다음 관측 경쟁 조건 보정을 동일 원래 인계/독립 반환에 연결하며, 소실 무시·새 예약/별칭/quota·Unknown SQL/timeout 해제·추가 GPU 필수/완료 설치 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 새2611/source6·중앙 일치/원래17UID 정리

[실제 영향·복구 경계](../../design/admission-fd-deployment.md) · [검증](../../evidence/admission-fd-deployment-2026-11-02.json).
같은 개발 노드/원래 boot/helper에서 새 `/var/lib/gpu-platform/runtime-pilot-2611b96e14fc3ae529e89bd31e0d6f55`에 공식 V6를 각1회 비활성 설치했다. 기존 manifest39/54개·source287/288파일/옛 키/epoch/Gap을 보존·FIRST layout29/native 빈root/seed2/CNI6/도구8과 원래4 source ID CAS5→6/새82파일/16CLI/옛401×4를 독립 대조했다. source 등록·감사 DB쓰기 외 회계/Unknown 변경0이다.
중앙 `gpu-platform-pilot-runtime:local-v0829-operating-2611b96e14fc`의 TLS 반입/CPU smoke 뒤 원래 Secret1/Deployment4만 CAS·Ready3/user-worker0·replay replace0이다. 비release Secret/route/분리 DB 역할·원래 DB UID Ready/PVC2 Bound/GET4·gateway0/가드2/원문92·Unknown6/보류180/청구0/GPU예약2를 유지한다. 설치4/FIRST4/source4/import·smoke5의 총17UID 조건 정리/system quota0·offline 공개9자료 backup 보존·관련895/신규0/audit519·현재 전수0다. 보존35DB·SQL66/lock/원본11/동결45 불변·서비스 중지/reset/driver/reboot·GPU/BPF/daemon 실행0이다.
다음은 완료 설치/준비/source CAS/중앙 정렬 반복이 아니라 현재2611/source6의 실제 원래 owner/FD 검사·원래 native/독립 반환 인계/실패·경쟁·재시작→실제P1·동일P2/P3/RC다. 등록/빈 ACK나 Pod 정리를 물리 반환으로 취급하지 않으며 Unknown 강제 해제/별칭/quota 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — Spark 승인2unit 정상 원복·원래2수명/4UID 정리

[영향·복구 경계·다음](../../design/admission-fd-observation.md) · [검증](../../evidence/admission-fd-observation-2026-11-02.json).
현재 boot/helper/unit 파일·enable·greeter를 대조해 기존 승인한 gdm/Ollama만 정상 stop1/start1씩 수행·active/running 원복·원래 helper exit0을 확인했다. GUI 세션 내용 복구까지 주장하지 않는다. RKE2-agent/docker/containerd/persistenced4unit의 원래 PID/InvocationID·파일/enable은 그대로다. 새 reset/driver/reboot·해당4unit 중지·host 설정 변경0이다.
설치0e14/source5에서 새 원래 metadata owner2수명의 장착 전 검사2회가 두 노드 RKE2 containerd FD reader에서 거절했다. journal 불변/root slot·claim0/실제 GPU·BPF 호출0·daemon exit0/Owned parent done2·Memory 자격0/원래4UID/RV 정리/system quota0·별도 S1/종료/native root/route와 이전 로그 보존 확인이다. source5/옛401×4/원문92·Unknown6/보류180/청구0/GPU예약2·중앙 Ready3/user-worker0·DB/PVC와 SQL001..066/lock/원본11/동결45/보존35DB를 유지한다.
제품2모듈의 admission 보정은 로컬1,082회귀/신규39/audit120이며 실제 새 공급/설치는 아직0이다. 일반 FD 변동 허용을 물리 반환에 재사용하거나 읽지 못한 FD를 건너뛰지 않는다. 다음 변경 소스 offline/같은 범위 실제 수용·FD 분기 확인→원래 native/독립 반환→실제P1·동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 원래3수명 Owned 정리·현재 Spark Xorg 점유 확인

[영향·복구·다음](../../design/native-owner-preflight.md) · [검증](../../evidence/native-owner-preflight-2026-11-02.json).
설치/중앙/source를 바꾸지 않고 기존 hostPID/native14·Memory stage/승인 mount 범위에서 새 원래 metadata parent/creator/containerd3수명을 만들었다. private 시간 타입 오류1은 원래 daemon exit0 확인 뒤 자격 제거·공식 Owned parent 정리·UID/RV2정리·독립 PID/cgroup/Memory 부재를 확인했다. 오류 이력/로그를 보존한 새 명시적 수명과 Spark 수명은 실제 사전 검사 거절 뒤 정상 종료/Owned 정리했다. 총 daemon exit0·parent JobRemoved(done)3/6UID 정리/system quota0다. private 조립 오류·도구의 생성 전 거절2는 원문과 구분·기존477참조 불변이다.
현재 Spark Xorg PID2555/start1131/session-c1이195:255 등을 보유한다. 이는 원래 허용 인프라3개 밖의 실제 점유이며 임의 허용하지 않는다. W1은 /proc 앞뒤 집합 불일치·특정 원인 프로세스 미확정이다. 이번 서비스 중지·GPU/BPF/reset/driver/reboot·DB쓰기0·payload0e14/source5/Ready3/user-worker0·DB/PVC·원문92/Unknown6/보류180/청구0/GPU예약2·SQL66/lock/원본11/동결45/보존35DB 유지다. 관련922통과/신규0/audit129·현재 전수0·새 물리 권위/정산0이다. 다음 기존 Spark 정상 quiesce/원복 승인과 현재 unit·Xorg를 연결·비간섭 census/비용 계측→원래 native/독립 반환·실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 두 노드/중앙0e14·source5 실제 적용·원문 보존

[영향·복구·다음](../../design/native-preflight-deployment.md) · [검증](../../evidence/native-preflight-deployment-2026-11-02.json).
같은 개발 W1/Spark 새 prefix `/var/lib/gpu-platform/runtime-pilot-0e1435d6afd7ceb9423cd5d6dba4c4e1`에 공식 보정933/0e14를 설치했다. 기존 source4 ID CAS4→5·원래 키/epoch/Gap·기존493/새82파일을 유지한다. FIRST 준비는 hostPID 없이 SYS_CHROOT·정확 prefix RW만 사용·CNI 자격 복사0이다. 중앙 image `gpu-platform-pilot-runtime:local-v0829-operating-0e1435d6afd7`의 반입/CPU smoke 뒤 원래 Secret1/Deployment4만 CAS·Ready3/user-worker0·replay 추가 교체0이다. 설치4/FIRST4/source4/import·smoke5의 총17UID 조건 정리·system quota0다.
DB 원래 UID Ready/PVC2 Bound·현재 API gp_api/verify-full TLS·READ ONLY 검사·GET4/가드2/중지 gateway/원문92·Unknown6/보류180/청구0/GPU예약2를 보존했다. source 등록/감사 DB쓰기·기존 중앙 rollout 외 회계/Unknown/driver/reset/재부팅/서비스/GPU/BPF 변경0이다. SQL001..066/lock/원본11/동결45/보존35DB 유지·관련895통과/신규0/audit477·현재 전수0다. 이전 Unknown은 실행 준비 기한 초과·원래 반환 근거 부재로 남아 있으며 이번 배포 성공으로 해제하지 않는다. 다음 실제 원래 owner/native·독립 반환/정상 복구·실패/경쟁/재시작→실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 d51aa/source4 유지·root 사전 census 보정 공급

[영향·정리 경계·다음](../../design/native-pre-effect-census.md) · [검증](../../evidence/native-pre-effect-census-2026-11-02.json).
같은 기존 RO helper/boot/노드·설치된 runtime_gpu_mappings SHA를 대조해 호스트 task/FD/VMA 메타데이터만 각1회 읽었다. W1 FD 단계 불완전 관측 거절·Spark 전체 cut 일치·GPU 장치 open/BPF/서비스/host 파일 쓰기0·원래 owner/custody/물리 권위0이다. 실제933/d51aa/source4·옛401×4/92파일·API/DB/PVC/중지0/가드2/GET4·Unknown6/보류180/청구0/GPU2·SQL66/lock/원본11/동결45/보존35DB 유지다.
로컬 보정은 기존 strict census를 root installer/slot/program 효과 전으로 옮긴 것이다. 실패해도 slot을 잡지 않아 원래 metadata 종료는 가능하지만, 기존 S1 선행 reference는 지우지 않으며 장착 뒤나 Unknown 효과의 정리 조건을 바꾸지 않는다. 새933/0e14 제품7wheel+31의존/고정161도구·native 양 아키텍처3씩/V6 각45자료/공개9자료 backup 보존 완료·실제 새 설치/중앙 전환/회계0·관련922통과/새18/audit146·현재 전수0다. 다음 변경 보정본 실제 수용·원래 native/독립 물리 제어 인계→실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 두 노드 d51aa/source4·중앙 동일 image 실제 정렬

[영향·증거·다음](../../design/operating-early-infrastructure-alignment.md) · [검증](../../evidence/operating-early-infrastructure-alignment-2026-11-02.json).
같은 새 d51aa prefix를 재설치하지 않고 FIRST layout29/빈 native root/seed2/CNI6/도구8씩을 준비·독립 대조했다. hostPID 없는 SYS_CHROOT CPU job의 RW는 정확한 prefix만, CNI 자격 복사0이다. 원래 source4 ID build CAS3→4·기존키/epoch/Gap/원문 유지·새 키는 같은 노드에만 보존·운영자 단기 자격 제거/8UID 정리했다. 새82파일·기존411파일을 독립 대조했다. 등록·감사 DB쓰기는 발생했으나 회계/Unknown 변경0이다.
기존 승인 TLS18766→W1 공개 image124658804바이트 import/ref/content/CPU smoke exit0·5UID 정리 뒤 원래 Secret1/Deployment4만 현재 CAS로 갱신·Ready3/user-worker0/replay replace0이다. image `gpu-platform-pilot-runtime:local-v0829-operating-d51aa019bdbf`, config ID `sha256:f7809ae9d7cc9ee25252a1f0a198401c0cc4b17be7d3cfcd6c8e5a6ec9c168cd`·노드 설치/중앙933/d51aa·source4 현재 revision4다. API Pod 교체 외 노드/helper/boot·이전 pilot·DB/PVC/GET4/중지0/가드2·Unknown6/보류180/청구0/GPU2·원문92·SQL66/lock/원본11/동결45/보존35DB 유지다.
실제 GPU/BPF/driver/reset/서비스·native daemon 실행/비영 정산0·관련811통과/새0·audit415·현재 전수0다. 새/tmp PG sandbox socket 오류/정상 호스트 재실행은 별도 보존했다. 다음 완료 설치/FIRST/CAS/중앙 정렬 반복 없이 현재 d51aa/source4의 원래 native/전향적 물리 인계·실제 실패/경쟁/재시작→실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — d51aa 두 노드 비활성 설치·원래5dc8 실행 설정 유지

[설치 영향·오류·후속](../../design/operating-early-infrastructure-install.md) · [검증](../../evidence/operating-early-infrastructure-install-2026-11-02.json).
기존 승인 CAP/host mount·격리 namespace에서 새 `/var/lib/gpu-platform/runtime-pilot-d51aa019bdbf60afd76896c66513c459`에 V6 각1회 설치했다. 원래 UID/RV의 Pod/NetworkPolicy4개 정리·system quota0·각45자료/933파일·기존 manifest89/source411파일 보존·공식GET4/source3/옛401×4/92파일/Unknown180/GPU2/API/DB/PVC/중지0/가드2 유지다. 초기 RO 대조 실패는 기존 source가 원래 prefix 아래 중첩된 구조를 누락한 private 검사 가정이며, 설치 변경/재실행 없이 원래 prefix/inode/전체 해시로 다시 대조했다.
새 경로 파일 쓰기만 실제 수행·GPU/BPF/reset/driver/daemon/source CAS/중앙 image/업무DB 변경0·새 설치 FIRST/native 준비 미실행이다. 관련84통과/새0·audit80·직전 구현577통과 미가산·현재 전수0·SQL66/lock/원본11/동결45/보존35DB 유지다. 다음 같은 설치 FIRST/native 준비·원래 source build CAS·중앙 일치→native/물리 인계→실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 보정 d51aa 공급·실제5dc8/source3 유지

[환경·정리 경계·다음](../../design/operating-early-infrastructure.md) · [검증](../../evidence/operating-early-infrastructure-2026-11-02.json).
로컬 보정본은933/d51aa019bdbf이며 기존 공개 V6 도구로 새7wheel+31의존·양 아키텍처 native3씩/각45자료를 검증·공개9자료를 backup에 보존했다. 아직 설치/중앙 image/source build 변경0이다. 실제 두 노드·중앙은933/5dc8/source4 revision3·옛401×4/원래92파일·API/DB/PVC/지정 GET4·중지0/가드2·Unknown6/보류180/청구0/GPU2 그대로다. SQL66/lock/원본11/동결45/보존35DB 유지·host/GPU/BPF/reset/driver/서비스/업무DB 변경0이다.
보정은 기존 owner의 인프라 검사 선행과 자기 읽기 전용 close 실패 시 나머지 metadata 정리이며, 정리에 새로운 생성 권한 검사를 붙이거나 owner slot/claim을 해제하지 않는다. 관련577통과/새23·audit156·현재 전수0·이전5dc8 실제 수명4는 이번 코드의 actual 증거가 아니다. 다음 보정본 실제 설치/독립 readback·원래 source build CAS·중앙 일치→native/전향적 물리 인계→실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 원래 owner/인프라·오류 후 공식 Owned 정리 수용

[실제 영향·복구·다음](../../design/operating-infrastructure-control.md) · [검증](../../evidence/operating-infrastructure-control-2026-11-02.json).
같은933/5dc8 prefix·기존 승인 native14/system namespace에서 실제 metadata parent/creator/containerd와 인프라 읽기 전용 검사를 각 노드2수명 연결했다. daemon4/parent4 종료·runner 정상3/오류1·오류 후 자격 제거/기존 공식 Owned parent 정리1·독립 S1/이전 로그/종료·Memory0/기존 route·빈 native root 대조4다. 원래 namespace Pod/NetworkPolicy는 정상8+daemon 전 실패4=총12UID/RV 정리·system quota0·S1/로그/실패 이력 보존이다. 이전 owner/FD 복구·설치 파일 patch·서비스/GPU/BPF/reset/driver/DB 변경0이다.
기존 source4 revision3/옛401×4·92파일/GET 권한4/API/DB/PVC/중지0/가드2·Unknown6/보류180/청구0/GPU2·SQL66/lock/원본11/동결45/보존35DB 유지·관련629통과/새0·audit189·현재 전수0다. 시험용 API 조합이며 공식 사용자 CLI/물리 fence/비영 정산 수용이 아니다. 다음 원래 native/전향적 물리 제어 인계·실제 실패/경쟁/재시작→실제P1→동일P2/P3/RC·완료 관리 연결 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 전체 준비 정상 종료·원문/현재 설치 보존

[실제 영향·정리·다음](../../design/operating-current-native-packet.md) · [검증](../../evidence/operating-current-native-packet-2026-11-02.json).
같은 W1/Spark933/5dc8/source3 전체 원래 프레임을 새 요청으로 시작·Ready/current 후 원래 close1회씩/exit0·자격 제거했다. 임시 Pod/NetworkPolicy4개는 원래 UID/RV로 정리·system quota0다. S1 header/route 계획과 원래 transport 원문은 비공개 보존·S1 작업0/새 runtime owner0·별도 RO helper의 원래 프로세스 종료/Memory mount0/기존 route·빈 native root 확인이다. 비장착 stage 자리표시자는 root0755/빈 host 디렉터리로 보존했다.
현재 packet은5dc8/source3이며 옛45e/source2 packet 혼용0·설치/FIRST/source CAS 재실행0이다. 만료 사용자 선언의 TTL 변경0·사용자 실행 권위0·현재 운영자 CPU bootstrap만 수용했다. source4/옛401×4·GET 권한4/API/DB/PVC/중지0/가드2·92파일/Unknown6/보류180/청구0/GPU2·SQL66/lock/원본11/동결45/보존35DB 유지·GPU/reset/driver/서비스 변경0·관련380통과/새0·audit142·현재 전수0다. 다음 원래 관리 daemon/creator·native/인프라 제어 인계/실제 실패·경쟁·재시작→실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 읽기 전용 원래 핸들 준비·현재 설치/원문 유지

[환경·경계·다음](../../design/operating-infrastructure-custody.md) · [검증](../../evidence/operating-infrastructure-custody-2026-11-02.json).
예약 전 준비 객체는 원래 PID1 private stream·프로세스/cgroup 핸들만 보유하며 자기 읽기 전용 핸들만 닫는다. 프로세스/관리자 교체 시 재구성·서비스 중지·owner/GPU 권위 부여0이다. 같은 W1/Spark RO helper에서 최종 원문·각 인프라3개·같은 핸들 current/틀린 unit 신원 거절을 실제 검증했으나 전체 native startup 재실행은0이다.
현재 실제 설치/중앙933/5dc8·source4 revision3/옛401×4·GET 권한4/제품 API/DB/PVC/중지0/가드2·원문92파일·Unknown6/보류180/청구0/GPU2 보존·host/GPU/BPF/driver/reset/DB 변경0·관련375통과/새29·audit56·현재 전수0다. 기존 전체 bootstrap 입력은45e/source2라 현재 시험에 혼용하지 않는다. 다음은 현재 설치 입력을 기존 author/packet에 연결→전체 native 수명/원래 제어 인계→실제P1→동일P2/P3/RC·완료 설치/FIRST/source CAS 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 이름 지정 인프라 GET4 보존·원래 환경/Unknown 유지

[영향·정리·다음](../../design/operating-infrastructure-access.md) · [검증](../../evidence/operating-infrastructure-access-2026-11-02.json).
기존 agent-execution에 gpu-operator namespace1/Pod4/DaemonSet2의 이름 지정 GET만 허용하는 Role/Binding·ClusterRole/Binding4를 원래 owner/현재 DB 역할/UID 원장으로 설치·보존했다. replay 생성/삭제0·독립 verify·자기 계정 두 노드 전체 사전 검사 통과다. Secret/list/watch/exec/쓰기 거절·원래 FD/cgroup 검사는 유지한다. 정리는 기존 catalog의 원래 UID 조건 철회 경로이며 이름만으로 지우지 않는다.
중앙/노드933/5dc8·API/DB/PVC·user-worker0/gateway0/가드2·source3/옛401×4·원문92파일·Unknown6/보류180/청구0/GPU예약2 유지다. 단기 토큰3은 메모리만 사용·저장/출력0·host/GPU/BPF/driver/reset/재부팅/DB 쓰기0다. 관련147통과·새29·audit80·현재 전수0·이번 권한 수용은 물리 인계/반환 권위가 아니다. 다음 원래 native/인프라 제어·FD 인계/실제 실패·경쟁·재시작→실제P1→동일P2/P3/RC·완료 설치 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 중앙/node933/5dc8 일치·user-worker0 실제 유지

[환경·영향·다음](../../design/operating-central-diagnostics-acceptance.md) · [검증](../../evidence/operating-central-diagnostics-acceptance-2026-11-02.json).
제품 중앙 image는 `gpu-platform-pilot-runtime:local-v0829-operating-5dc8eb4f902a`/config ID `sha256:94b19cd2f3e2fea1aa8da5c7d138a45e31ffade8ee84160b8bd2a9e500029196`로 실제 갱신됐다. 원래4 Deployment UID/Secret 비-release 자료·분리 역할 유지·Ready3/user-worker0·replay replace0·노드 source3/옛401×4/92파일·Unknown180/GPU2/gateway0/가드2 보존이다. import/CPU smoke 원래5UID는 정리·새 image/원문은 보존했다. API 등 CPU Pod가 교체됐으므로 과거 Pod UID를 현재 대상으로 채택하지 않는다. DB/PVC·RBAC·GPU/driver/reset/reboot 변경0·audit168·관련356 동일 코드/이번 재실행0·현재 전수0다. 다음 원래 native/인프라 인계→실제P1→동일P2/P3/RC·완료 중앙 정렬 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — user-worker0 유지한 중앙 image 갱신 경로

[구현·환경·다음](../../design/operating-paused-runtime-rollout.md) · [검증](../../evidence/operating-paused-runtime-rollout-2026-11-02.json).
실제 노드933/5dc8/source3·중앙933/3ab·user-worker0/gateway0/가드2·Unknown6/보류180/청구0/GPU2/원문은 그대로다. 중앙 갱신 CLI의 명시 `--preserve-paused-deployment gpu-platform-user-serving-worker`가 이미지 설정을 바꾸더라도0을 유지한다. 중지 대상은 실행 image ID 수용으로 표시하지 않는다. 이번은 로컬 구현/관련356통과·새32·실제 rollout/host/GPU/DB 변경0·현재 전수0이다. 다음 기존 보정7wheel offline 이미지 빌드/검사/import·현재 대상 CAS와 원래 native/인프라 인계→실제P1→동일P2/P3/RC다. 정상 기존 절차와 원문/SQL66/lock/보존35DB는 보존하며 자동 재가동·Unknown 강제 해제·GPU reset0이다.

## v0.829 후속 이력 — 실제5dc8/source3·정상 수명 종료/원래 이력 보존

[환경·영향·다음](../../design/operating-native-diagnostics-acceptance.md) · [검증](../../evidence/operating-native-diagnostics-acceptance-2026-11-02.json).
같은 W1/Spark에 `/var/lib/gpu-platform/runtime-pilot-5dc8eb4f902a52090ca2eaead01fc6aa`를 정식 설치·FIRST/layout29/root/seed2/CNI6/tools8·원래 source ID4의 새 build CAS2→3을 완료했다. source parent는 새 prefix의 `prospective-sources`다. 옛 source329/새82파일·키/epoch/Gap과 옛45e S1/로그·metadata, 이전 설치 manifests를 보존한다. 현재 등록3/직전 자격401×4·중앙 TLS READ ONLY 본문/명령0이며 session/retained/ACK0을 권위로 쓰지 않는다. 중앙 image933/3ab는 아직 미전환이다.
각 새 prefix의 원래 creator 두 번씩은 모두 정상 종료/parent StopUnit done이며 S1 네 이력·로그2개씩을 보존한다. 현재 원래 프로세스/cgroup 부재·Memory mount/자격0·빈 native root/기존 kubelet route·20UID/RV 정리/system quota0이다. 빈0755 host mountpoint는 남는다. 과거 Ready/FD를 새 owner로 재구성하거나 같은 creator/옛 S1을 재실행하지 않는다. 새 RBAC/기존 서비스/driver/reset/재부팅·사용자 GPU/회계 변경0·Unknown6/보류180/청구0/GPU2/92파일·제품 API/DB/PVC/gateway0/가드2·SQL66/lock/원본11/동결45/보존35DB 유지다. 관련1,055통과/새0·audit351·현재 전수0·다음 원래 native 인계/중앙 payload 일치→실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 실행별 진단 보정본 공급·실제 설치본/원래 로그 보존

[환경·실제 영향·다음](../../design/operating-native-daemon-diagnostics.md) · [검증](../../evidence/operating-native-daemon-diagnostics-2026-11-02.json).
새 소스는 원래 creator 전체 신원의 canonical SHA256으로 `original-daemon-<hash>.private.log`를 정한다. 기존 S1 creator 응답에서 유도할 수 있지만 파일명/로그는 권위가 아니다. 같은 creator의 다른 wrapper도 O_EXCL 충돌·활성 저장소 flock 유지·과거 공용/실행별 로그 삭제/덮어쓰기0·자동 재시작0이다. worker 재시작은 원래 session/FD를 유지한다.
새933/5dc8eb4f 설치물은 `.local/release-native-diagnostics-5dc8eb4f902a`의 공개9자료로 backup에 보존·자격/키/DB/원문0·양 아키텍처 capsule 각45자료/933bytes 검증 완료다. **실제 node933/45e866c0·중앙933/3ab는 아직 그대로**다. RO helper2가 이전 S1/로그/종료/Memory0/기존 route를 대조·공식GET4/4/92파일/Unknown6/보류180/청구0/GPU2·제품 API/DB/PVC/gateway0/가드2·SQL66/lock/원본11/동결45/보존35DB 유지다. 관련669통과/새16·audit77·현재 전수0·다음 같은 노드 보정본 설치/source build CAS/실제 다음 수명·prospective 인계→실제P1/중앙 image 일치→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 관리 daemon 종료·parent 정리·진단 이력 보존

[환경·실제 영향·다음](../../design/operating-native-control-acceptance.md) · [검증](../../evidence/operating-native-control-acceptance-2026-11-02.json).
같은 W1/Spark/UID/boot·설치933/45e866c0에서 공식 CLI의 실제 자기 containerd·parent/creator를 정상 종료·원래 S1/InvocationID·빈 cgroup의 StopUnit/JobRemoved(done)2로 정리했다. 현재 원래 프로세스/cgroup 부재·Memory mount/자격0·기존 kubelet route·빈 native root·system quota0이다. 성공4객체와 초기 실패2객체를 원래 UID/RV로 정리했다. 기존 native14/Memory256Mi 범위·한정 API egress만 사용·새 RBAC/기존 서비스/driver/reset/재부팅/GPU/회계 변경0이다.
각 `state/journal/host/<attempt>` 최종4종 응답·원래 daemon log/containerd 자체 metadata·빈0755 stage mountpoint를 보존한다. 고정 `original-daemon.private.log`의 O_EXCL 때문에 같은 prefix의 다음 시작은 현재 거절된다. 로그를 삭제/덮어쓰거나 종료 영수증으로 새 owner를 구성하지 말고, 다음 P1 구현에서 원래 정상 종료/S1과 다음 진단 경로를 연결한다. 이 제약은 GPU 반환/옛 Unknown 해제 권위가 아니다. source4/옛401×4/247·82·92파일·Unknown180/GPU2·제품 API/DB/PVC/gateway0/가드2·SQL66/lock/원본11/동결45/보존35DB 유지다. 관련500통과/새0·audit108·현재 전수0·다음 prospective 인계/실제P1/중앙 image 일치→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 bootstrap/이미지 child 종료·자격 제거·준비 이력 보존

[환경·영향·복구·다음](../../design/operating-native-bootstrap-acceptance.md) · [검증](../../evidence/operating-native-bootstrap-acceptance-2026-11-02.json).
같은 W1/Spark/UID/boot·설치933/45e866c0·source revision2로 실제 startup2/이미지 준비 child/원래 FD를 검증하고 같은 caller에서 current/close/exit0·자격 제거를 완료했다. 승인된 native14·hostPID/Unconfined·ROhostroot/RWplatform-parent·고정 kubelet drop-in/Memory256Mi·한정 API egress만 사용·새 RBAC/driver/reset/서비스 변경0이다. 임시4UID/RV 정리/system quota0·Memory mount/자격0·원래 actor 종료·빈 native root·기존 kubelet route를 별도 RO helper로 확인했다. 빈0755 host mountpoint는 잔류 디렉터리이지 활성 stage나 자격이 아니다. live Memory stage0700 계약은 그대로다.
각 새 `state/journal/host/<attempt>`의 빈 S1 이력과 `state/journal/route-<attempt>` 계획을 보존한다. host 쓰기0이나 물리 fence/반환으로 기록하지 않는다. 원래 private/tmp transport 메타데이터는 backup의 같은 SHA 보존본으로 복사했으나 과거 FD/Ready의 재구성·owner 채택은 불가다. 예약 전 close timeout은 같은 caller/port로 명시 재호출해 원래 pending close 응답만 관찰·미전송 노드만 종료한다. EOF/다른 pending/owner 변경은 거절·재전송0·예약 이후 복구는 기존 계약 그대로다.
source4/옛401×4/247·82·92파일·Unknown6/보류180/청구0/GPU예약2·제품 API/DB/PVC/gateway0/가드2·SQL66/lock/원본11/동결45/보존35DB 유지·관련370통과/새9·audit174·현재 전수0다. 다음은 같은 노드 prospective native 인계·실제P1/중앙 image 일치→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 새45e866c0 FIRST 준비·원래 source4 revision2 유지

[환경·실제 영향·복구·다음](../../design/operating-native-first-source-cas.md) · [검증](../../evidence/operating-native-first-source-cas-2026-11-02.json).
같은 node/helper UID·boot의 W1/Spark 새45e866c0 prefix에 layout29/빈state/native-runc·keys의 native journal seed2/CNI6/tools8씩을 배타 준비했다. 새 source parent는 각 prefix의 `prospective-sources`다. 같은 원래 ID4를 material v2 CAS1→2로 새 build에 연결·replay/FIRST16CLI/정리 뒤 독립 현재등록4/옛 자격401×4/새82파일·중앙 TLS READ ONLY 본문/revision2/명령0을 확인했다. 이전 source 키/epoch/Gap·247파일/옛 설치와 중앙933/3ab·92파일은 보존한다. 옛 토큰은 더 이상 현재 자격이 아니며 옛 파일을 새 권위로 채택하거나 회전을 재발행하지 않는다.
임시8객체는 hostPIDfalse/SYS_CHROOT만/ROhostroot·정확 새prefixRW·GPU/SAToken0 범위다. FIRST는 egress0/source CAS는 같은 API8443만·원래8UID/RV 정리/system quota0다. operator600초 자격은 자기 job 메모리/emptyDir 후 제거·source rawkey/token/native seed와 CNI credential 반출0이다. 정상 source 등록/감사 DB쓰기 외 회계/Unknown·GPU/BPF/CNI/driver/reset/서비스 변경0·공식GET4/4/제품 API/DB/PVC/gateway0/가드2/Unknown180/GPU2 유지다. 관련455통과/새0·audit157·SQL66/lock/원본11/동결45/보존35DB 유지·현재 전수0다. 다음은 완료 준비/CAS 반복 없이 원래 live FD/bootstrap·prospective native 인계→실제P1/중앙 image 일치→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 새45e866c0 두 노드 비활성 설치·원래 이력 보존

[실제 환경·정리·복구·다음](../../design/operating-native-capsule-install.md) · [검증](../../evidence/operating-native-capsule-install-2026-11-02.json).
현재 같은 node/helper UID·boot의 W1/Spark 양 host에 `/var/lib/gpu-platform/runtime-pilot-45e866c02fae97e62b37179c5f3256af`를 각1회 배타 설치했다. 정식 CLI27/제품933파일씩·정리 뒤 별도 기존 RO helper45artifact/933bytes/원래 pin·manifest SHA를 대조했다. 옛 manifest35/50·node933/ceaac·원래 source123/124파일/키/epoch·중앙933/3ab·92파일 보존이다. 새 prefix는 비활성이며 실행 설정/source build binding·중앙 image를 전환하지 않았다. 원래 prefix·설치물을 자동 삭제/재설치하거나 보존 영수증으로 native custody를 재구성하지 않는다.
임시 설치 Pod/정책은 기존 승인 caps/hostPID/Unconfined/RO host root·정확 platform-parent RW 범위로 순차 생성해 원래4UID/RV 정리·system quota0이다. 자기 emptyDir만1777/host tmp 유지·GPU/BPF/reset/driver/서비스/업무DB 쓰기0·공식GET4/4·제품 API/DB/PVC·gateway0/가드2/Unknown180/GPU2 유지다. 개발 venv의 pidfd import 실패는 공식GET 전·원래 고정 interpreter로 같은 검사 완료다. 관련84통과/새0·audit86·SQL66/lock/원본11/동결45/보존35DB 유지·현재 전수0다. 다음은 완료 설치 반복 없이 공식 FIRST/native 입력·사전 source build CAS·원래 prospective 인계→실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 설치본 보존·새 양 아키텍처 capsule 공급 완료

[환경·실제 영향·실패·다음](../../design/operating-native-program-tags.md) · [검증](../../evidence/operating-native-program-tags-2026-11-02.json).
같은 현재 node UID/boot/helper에서 설치933/ceaac 전체 bytes를 검증했다. 공개 공통 검사 함수906바이트만 기존 helper 검사 프로세스 메모리에 전달해 비장착 LOAD/원래 FD 정책3개씩을 대조했다. W1 SHA-1/Spark SHA-256의6개 일치·FD 종료/namespace 복원이며 guard는 그대로다. 초기 Spark namespace 거절2건은 미확정 실패로 보존했다. LOAD는 실제 kernel 효과지만 장착/pin/새 unit·GPU/reset/driver/서비스/업무DB 변경0이고 물리 권위는 아니다.
새 소스933/45e866c0의 정식 wheel·native binary pair·V6 capsule2/각45자료·공개9자료는 `.local/release-native-tags-45e866c02fae`에 보존했다. 새 prefix는 `/var/lib/gpu-platform/runtime-pilot-45e866c02fae97e62b37179c5f3256af`이며 **아직 설치하지 않았다**. 원래 node933/ceaac/중앙933/3ab·source/키/Unknown180/GPU2·제품 API/DB/PVC·gateway0/catalog10부재/가드2·공식GET4/4/원래92파일 유지다. 지워진/tmp upstream은 보존 원본1409파일 SHA 일치의 새/tmp 사본으로만 복구·기존 cache/manifest 검사 우회0다. 관련516통과/새37·audit93·SQL66/lock/원본11/동결45/보존35DB 유지·현재 전수0다. 다음은 새 정식 capsule 실제 설치/readback·원래 native 인계→실제P1→동일P2/P3/RC이며 첫 배포판 미완료다.

## v0.829 후속 이력 — gateway replica0·catalog 실행 권한10 부재·가드2 유지

[현재 영향·원장·복구·다음](../../design/operating-maintenance-revocation.md) · [검증](../../evidence/operating-maintenance-revocation-2026-11-02.json).
동일 개발 클러스터의 gateway API/worker는 replica0/Pod0이며 기존 scoped catalog RBAC10도 원래 UID/RV로 철회했다. 원래 catalog23파일은 보존하고 delete intent10/result10/철회 영수증1만 추가했다. 같은 공개 CLI replay DELETE0·원래 SA 정상 인증/거절6·Pod list403이다. 옛 UID로 원복하거나 과거 영수증으로 자동 생성하지 않는다. 재설치가 필요하면 기존 renderer/현재 권한/새 명시 catalog 세대·새 UID가 필요하며 지금 재개하지 않는다. 검사 전용600초 token1은 메모리에서만 사용했다.
제품 원래 API·scope-worker·DB/PVC·central replica0·원래 정책·member GET4/engine TLS GET3·admission 가드2 유지다. 공식GET4/4·Unknown6/보류180/청구0/GPU2·원래92파일 보존·완전 장치 FD census2/보유3·6·parent inactive는 물리 반환/차단 권위 false다. GPU/reset/driver/host/서비스/업무DB 변경0·관련5파일114통과/새12·audit76/직전116참조·933/SQL66/lock/원본11/동결45/보존35DB 유지·현재 전수0다. 다음은 같은 두 노드 native/물리 제어 인계/실패·경쟁·재시작→실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 활성 gateway CPU 두 개 유지보수 중지·원래 제품 유지

[현재 영향·원인·이력·다음](../../design/operating-gateway-maintenance.md) · [검증](../../evidence/operating-gateway-maintenance-2026-11-02.json).
같은 개발 전용 두 노드/UID/boot에서 현재 gateway API/worker만 원래 UID/RV CAS2로 replica0·Pod0다. 해당 gateway 접속은 유지보수 중 사용할 수 없다. 제품 원래 API·scope-worker·DB/PVC·central user-worker replica0·admission 가드2·원래 정책/키/source는 유지한다. CPU census2×587/대상0·원래 gp_api/gp_user_serving_worker의 퇴역 Pod 주소 TLS READ ONLY 연결0·새 CLI replay추가0을 확인했다. 다른 역할/주소의 정상 연결을 종료하지 않았다.
원래 `/tmp/gpgatewaymaintenance.dcw6ke_y`의 plan/intent/완료 기록과 같은 SHA 보존본을 유지한다. 과거 replica1을 자동 복구하거나 보존본을 새 custody로 채택하지 않는다. 공식GET4/4·Unknown6/보류180/청구0/GPU2·원래92파일/933/SQL66/lock/원본11/동결45/보존35DB 유지·GPU/host/driver/reset/업무DB 변경0·관련440통과/새27·audit116다. 다음은 scoped 권한 철회·실제 native 인계/physical gate→실제P1→동일P2/P3/RC이며 CPU 종료는 GPU 반환 권위가 아니다. 추가 GPU 필수 아님·첫 배포판 미완료다.

## v0.829 후속 이력 — 개발 전용 동일 노드·유지보수 admission 가드 유지

[영향·원래 UID 철회·다음](../../design/operating-same-node-maintenance.md) · [검증](../../evidence/operating-same-node-maintenance-2026-11-02.json).
기존 v0.619 기본안처럼 workstation1/Spark를 사용한다. 추가 GPU/H200/별도 클러스터는 필수가 아니다. 현재 같은 UID/boot·GPU 요청 Pod0/FD 프로세스3·6·전용 parent inactive를 진단했으며 반환 권위가 아니다. 관리 서비스/host/driver/reset/재부팅/DB/PVC 변경0·기존 central replica0 유지다.
현재 세대 eb8d43f5의 admission policy/binding2개가 전체 namespace의 새 NVIDIA 자원/scoped RuntimeClass Pod를 차단한다. CPU dry-run은 허용·GPU/init/scoped3 거절이며 가드만으로 새 GPU 실행을 발행하지 않는다. 원래 `/tmp/gp-maintenance-eb8d43f5-daff-453e-aaf4-21aef5585e7f` 원장·같은 SHA 보존본을 유지한다. 철회는 같은 plan SHA/원래 원장과 현재 권한 아래 공개 CLI `remove`의 정확 UID/RV 조건으로만 한다. 이력/디렉터리를 지우거나 다른 객체를 채택하지 않는다. 첫 CEL 경고 세대2UID는 철회 완료·최종 가드2UID는 유지다.
관련151통과/새44·audit66·933/SQL66/lock/원본11/동결45/보존35DB/원래92파일·공식GET4/4/Unknown6/보류180/GPU2 유지다. 다음은 이 가드 아래 실제 physical/native 제어 인계·정상 분리 수용 세대 적격성→실제P1→동일P2/P3/RC다. namespace/DB 별칭만 바꾸는 우회나 과거 Unknown 강제 해제0·첫 배포판 미완료다.

## v0.829 후속 이력 — 노드/권한 정상·원래 이력0/공유 physical quota2/2 차단

[환경·기존 복구 조건·다음](../../design/operating-r2-recovery-closure.md) · [검증](../../evidence/operating-r2-recovery-closure-2026-11-01.json).
같은 node UID/boot/helper/API·central replica0·member4를 유지했다. 기존 API 역할 verify-full/READ ONLY·공식GET4/4와 같은 helper/설치 prefix의 source4 원문 존재 여부만 확인·source/key/session 등록/flush·host/BPF/GPU/DB/RBAC 변경0이다. 원래 source40파일씩/옛 source·보관92파일/close2 이력 SHA 동일·session/retained/ACK0·Unknown6/보류180/청구0/6quota GPU2 유지다. 공유 physical bucket도 tenant null/cap2/reserved2라 다른 팀만으로 해결되지 않는다. 앞선 별도 팀 질문은 철회됐다.
관련6파일110수집/실행/통과·새/tmp PG만/잔존0·신규0·audit20·933/SQL66/lock/원본11/동결45/보존35DB 보존·현재 전수0다. 현재P1 실제 차단은 더 높은 kubeconfig나 꺼진 노드 문제가 아니다. 재개 전 원래 적격 자료 또는 실제 독립 GPU 수용 자원/정상 quota·Credit·권한을 확인해야 한다. 같은 GPU의 새 namespace/DB/tenant/physical ID·임의 증액/환불은 복구가 아니다. 전체P1→동일P2/P3/RC 목표와 첫 배포판 미완료를 유지한다.

## v0.829 후속 이력 — 연결 복구 확인·같은 transport 계측·Unknown 보존

[환경·실제 결과·다음](../../design/operating-r2-publisher-transport.md) · [검증](../../evidence/operating-r2-publisher-transport-2026-11-01.json).
workstation1 SSH·세 노드 Ready/같은 UID/boot·기존 API/helper·central replica0를 확인했다. 같은 개발 호스트→기존 Rancher API/기존 kubeconfig로 SSR/SSAR·현재 UID/Ready만 A/B 비교했다. 고정 SSAR 주소 외 자격/목적지/권한 변경0·Secret/Pod/source 재생성·GPU/host 변경0·새/tmp PG만 사용·보존35DB 미기동이다.
실제 GET4/4·Unknown6/예약 활성·보류180/청구0/각 quota GPU2 유지·system quota 사용0·원래 원문/빈 S1/정리/자격 보존 이력 유지다. 관련9파일357통과/새8·audit26/직전23참조·933/SQL66/lock/원본11/동결45 보존·현재 전수0이다. batch 복구·조사 의견·원래 이력 없는 사후 pin으로 회수하지 않는다. 다음은 정식 동일 Unknown 복구 계약·구현/검증→개선 경로 실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 live 수명만 연속 진행·실제 관측 없는 회수 거절 유지

[환경·사용 경계·다음](../../design/operating-r2-bounded-progress.md) · [검증](../../evidence/operating-r2-bounded-progress-2026-11-01.json).
새 경로는 같은 caller/PID/thread·원래 sequence/두 Startup/pipe를 유지해야 한다. `progress_prepared`의 횟수 소진/Pending은 종료가 아니며 같은 살아 있는 객체에서만 명시 재개한다. 저장된 진행 기록·이전 exit0·Pod 부재를 새 소유권/권한으로 채택하지 않는다. 예외·부분 결과에서 자동 생성 재전송/rollback/close/환불0·기존 journal의 별도 복구만 허용한다.
이번 실제 작업은 기존 API 역할의 verify-full·SET TRANSACTION READ ONLY 조회와 공식 GET4/4뿐이다. same boot/helper/API·원래 central replica0 유지, 운영 pin/return·allocation/release fact 각각0/Unknown6·보류180/GPU2 보존·cluster/host/DB/PVC/RBAC/GPU 쓰기0다. 새/tmp PG 시험290통과/새33·audit23/직전152참조·933/SQL66/lock/원본11/동결45/보존35DB 유지다. 기존 실제13UID 정리/Memory 부재·S1 빈 이력 증거도 보존한다. 다음은 기존 복구 계약의 원래 이력 부재 처리·시간 계측/실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 연결 복구·원래 exit0/임시13UID 정리·Unknown 보존

[환경·수명·남은 조건](../../design/operating-r2-deadline-recovery.md) · [검증](../../evidence/operating-r2-deadline-recovery-2026-11-01.json).
W1 SSH 연결·세 노드 Ready/같은 boot·현재 W2 API backend를 확인했다. 같은 승인 native14/hostPID/AppArmor·고정 mount/Memory256Mi·기존 quota를 사용했다. 자기 webhook 라벨1·route 슬롯2/기존 gateway-client를 기존 CAS 경로에 연결했다. 원래 bootstrap2/이미지/current 준비·LWS 배치2 후 기한 만료·GPU 활성화/사용자 프로그램 실행 미수용이다. reset/driver/재부팅/Rancher/DB/PVC 변경0이다.
두 원래 frame의 close/namespace 복원/임시 자격 정리·exit0를 확인하고 관측기 부분9UID·holder/egress4UID만 원래 UID/RV/원장으로 정리했다. 실제 NRI stage/observer/publisher/socket 연결0이다. 그 실행 전용 NRI source2만 revision1→2 CAS 철회·키/등록 이력/원래 private/tmp 기록은 보존·키 사본0이다. 기존 allocation/release source4·member4·단일 gateway·중앙 replica0 유지다. 별도 RO helper가 mount/Memory 부재·native root 빈 상태/S1 원래 빈 header/head를 검증했다. 자기 route2/기존 client의 실제 route 반영 상태와 namespace selector 라벨은 보존한다.
현재 R2 group ApiAbsent/배포 ExecutionUnknown6·예약 활성/보류180/청구0/각 quota GPU2다. 중앙 중지 요청은 안전 검토 거절 뒤 미전송·정상 worker의 만료 삭제만 관찰했다. Pod/FD 종료를 물리 반환으로 확대하지 않는다. 관련368통과/새5·audit152/직전182참조·933/SQL66/lock/원본11/동결45/보존35DB 유지·현재 전수0다. 다음은 동일 attempt의 독립 적격 회수와 준비 시간 경로→실제P1/동일P2/P3/RC이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 거절 수명 정리·현재 member4/원래 자료 보존

[환경·실제 결과·다음](../../design/operating-r2-native-access.md) · [검증](../../evidence/operating-r2-native-access-2026-11-01.json).
기존 승인 native14/두 노드·hostPID/AppArmor·고정 mount/Memory256Mi·기존6Pod quota를 유지했다. 원래 holder/egress4UID와 각TLS4·NRI 이미지32/현재 socket stat3씩을 확인·packet2 실제 전송 뒤 원래 권한 검사 exit1을 확인했다. 더 높은 관리자 자격이 아니라 새 executor의 누락 GET2였고 기존 owner/current catalog로 member4만 연결했다. 현재4UID/replay추가0·SAR22 기대 일치·새 Secret/목록/변경 권한0다.
원래 child2 terminal1/자기 pipe/forward 종료·자기4UID 조건 정리·별도 helper의 해당 Pod mount/Memory 자격 부재·underlying stage 빈 상태/S1 attempt 부재/native root 빈 상태를 검증했다. bootstrap에서 임시 자격5개씩은 실제 작성됐으나 삭제된 자기 Memory volume에만 있었고 자격 파일 사본/토큰 철회 주장은0이다. 원래/tmp 기록과 backup의 같은 SHA 사본·member 공용 render3파일 보존·사본의 권위 대체0다. member4는 현재 scope용 보존·만료/종료 시 원래 catalog UID revoke를 사용한다.
source/키/epoch/원문·DB/PVC·Unknown·중앙 replica0·933/3ab·node933/ceaac·SQL66/lock/원본11/동결45/보존35DB·직전175참조 유지·관련501통과/audit182다. 다음은 새 명시적 원래 수명/현재 자체 SSAR·자기 webhook/정확 route inventory→실제P1→동일P2/P3/RC다. 실패 packet 재전송·종료 child 채택·물리 반환/정산 추정0·첫 배포판 미완료다.

## v0.829 후속 이력 — 현재 boot의 빈 mount2·전체 R2 실행 입력 보존

[환경·실제 결과·다음](../../design/operating-r2-template-acceptance.md) · [검증](../../evidence/operating-r2-template-acceptance-2026-11-01.json).
현재 같은 W1/Spark UID·boot/helper·R2 API·중앙 user-worker replica0를 확인했다. 기존 승인 hostPID/AppArmor Unconfined/CHROOT·PTRACE·ADMIN/host root RO/platform-parent RW·같은 cached digest·system namespace에서 새 boot용 빈 bpffs1개/두 디렉터리씩만 설치했다. SA token/egress 없음·기존 quota/RBAC·DB/PVC·driver/서비스 변경0·BPF 객체0다. 원래 임시Pod/정책4UID만 조건 삭제·부재 확인·mount/source/원문/과거 자료는 보존했다.
두 원래 영수증을 별도 RO helper로 mount ID/inode/BPF_FS_MAGIC/현재PID1/빈 디렉터리까지 확인했다. 현재 전체 template/packet2의 설치 UID0 검사·기존 native key는 노드 내 hash만 대조/원문 반출0·같은 image_store 유지다. 저장된 영수증·nonce는 live FD/실행 권위를 대체하지 않는다. 부팅 변경·부분 결과는 자동 채택/unmount/재전송하지 않는다. 중앙933/3ab·node933/ceaac·SQL66/lock/원본11/동결45/보존35DB·직전64참조 유지·관련584통과/audit175다.
다음은 현재 observer capacity/목적지와 같은 원래 installer/Go child/live FD의 실제 이미지 준비→사용자 GPU/LWS/NRI/raw/headACK/current·재전송/재시작·기존 비영 정산/claim·다중노드→동일P2/P3/RC다. 완료 전체 입력/source/설치 반복0·GPU/native/정산은 아직 미수용·첫 배포판 미완료다.

## v0.829 후속 이력 — R2 source4·옛 host 자료·단일 gateway 보존

[환경·실제 결과·다음](../../design/operating-r2-source-connection.md) · [검증](../../evidence/operating-r2-source-connection-2026-11-01.json).
같은 개발 클러스터/세 노드 Ready·현재 W1/Spark UID·boot/helper·R2 API/중앙 user-worker replica0를 대조했다. 기존 system namespace의 빈 quota 안에서 노드별 Pod1/정책1을 직렬 사용·hostPID=false/CHROOT1cap·SA token 없음·host root RO/platform-parent RW·API8443 전용이다. R2 source4의 키/token은 각 노드 새 root0700 parent에서만 생성·보존했다. 단기 원래 R2 운영자 JWT는 보호 stdin/자기 emptyDir에서만 사용·정리했고 Kube token 반출0이다.
새 source40파일씩·원래83/84파일은 별도 RO helper 검증 전후 같은 SHA다. 예전 중앙/boot source를 새 실행에 채택하거나 회전/소급하지 않았다. source parent와 FIRST outbox는 보존·원래 임시4UID만 조건 삭제·부재 확인했다. default false 생략 wrapper 실패 뒤에도 같은 두 UID를 유지해 생성 재전송0이다. 노드 설치933/ceaac·중앙933/3ab·SQL66/lock/원본11/동결45/보존35DB·직전113참조 보존이다.
다음은 이번 source4와 현재 R2/boot의 완전 operating-v4 template·원래 installer/Go child/live FD·실제 NRI/GPU/LWS/raw/headACK/current·기존 비영 정산/claim/다중노드→동일P2/P3/RC다. 새 파일/등록·빈 ACK를 GPU 반환/fence로 쓰지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 중앙 user-worker 퇴역·gateway 단일 소비자 유지

[환경·운영 복구·다음](../../design/operating-user-worker-handoff.md) · [검증](../../evidence/operating-user-worker-handoff-2026-11-01.json).
세 노드 Ready/W1 같은 UID·boot를 확인했다. 기존 승인 hostPID/RO toolkit helper에서 공개 코드만 메모리 실행해 원래 CPU 컨테이너2의 pidfd 종료·완전 census 잔존0과 자기 역할 옛 Pod DB 연결1→0을 확인했다. 중앙 user-worker Deployment efee8455는 같은 UID/원래 spec의 replica만0·gateway 두 UID/restart0·DB 연결1·API/범위 worker/DB/PVC는 유지다. GPU/reset/reboot/host 설정/RBAC/DB 데이터/Unknown/Credit 변경0이다.
원래 handoff /tmp0700·계획0600과 backup 마운트의 같은 SHA 사본1·원래 내구 intent/done·CPU/DB 증거를 보존했다. 사본은 원래 디렉터리/현재 권위를 대체하지 않는다. verify/정확 replay 추가CAS0·새 watcher0이다. 효과가 불명확하면 원래 intent/현재 UID/spec를 확인하며 자동 재전송하거나 옛 중앙 replica1을 복구하지 않는다. 모든 자기 TLS forward/임시 DSN/CA 정리·시험 PG 잔여0·933/3ab/SQL66/원본11/동결45/보존35DB/직전293참조 유지다.
다음은 동일 gateway의 실제 source/NRI/GPU/LWS/독립 권위·기존 비영 정산/다중노드→동일P2/P3 활성 세대 반복 복구/고정RC전수다. CPU 종료를 GPU 물리 반환·fence로 확대하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — gateway 새 UID 복구·원래/미발행 이력 보존

[환경·운영 복구·다음](../../design/operating-live-gateway-recovery.md) · [검증](../../evidence/operating-live-gateway-recovery-2026-11-01.json).
현재 자격/세 노드 Ready/W1 같은 UID·boot/SSH 정상·원래 R2 DB/PVC/worker 유지다. 승인된 기존 hostPID/RO helper에 공개 CPU 코드만 메모리 실행·host/GPU/reset/reboot/Unknown 수동 변경0이다. 실제 CPU/자기 역할 TLS DB 종료0→CAS5→같은 정책 새 scoped10→새 UID 설정2·child2/restart0/실제 TLS/제한 접근/정확 replay를 수용했다. 중앙 user-worker replica1이므로 다음은 실제 종료/단일 소비자 handoff이며 GPU 명령은 아직 발행하지 않는다.
첫 미발행 후보는 설정2 부재/원장 Session1·CREATE intent/Created0 확인 후 원래 잠금/SHA/체인 아래 별도 보존했다. 대기 CPU Pod2만 정확UID로 교체·실제 CPU/DB 종료0 후 새 UID에 발행·발행 이력 덮어쓰기0이다. 원래/tmp와 backup18파일0700/0600·같은SHA 보존·사본은 현재 권위가 아니다. 자기 DSN/CA/forward 정리·보존35DB 시작/migrate0·933/3ab/SQL66/lock/원본11/동결45/원장3개·직전113참조 유지·관련292통과/audit293다.
TLS 진단 연결/별도 catalog pool 종료가 공유 port-forward를 끊은 실패는 같은 읽기 전용 연결 재사용으로 보정·현재 권한/기한/역할 완화0이다. worker Ready는 config/child보다 먼저 true일 수 있어 실제 config/child1을 따로 확인했다. 활성 세대 반복 복구는 P3 잔여이며 이번 첫 세대 수용으로 대체하지 않는다. 다음은 단일 소비자→실제P1→동일P2/P3/RC다.

## v0.829 후속 이력 — engine3 CREATE 원장·후속 범위 복구 계획 보존

[현재 상태·보존·다음](../../design/operating-scope-destinations.md) · [검증](../../evidence/operating-scope-destinations-2026-11-01.json).
현재 인증/세 노드 Ready·같은 R2·새 namespace a5e8e020를 확인했다. scope3a782eca/Ready3·옛Absent134·정책3/quota예약0/Credit1M/held0·원래 worker 전체 spec/DB Pod UID/PVC/boot는 전후 동일하다. 새 engine immutable Secret/GET Role/Binding3개 CREATE와 같은 UID 재실행추가0·원래 키 bytes 보존을 수용했다. host/GPU/Unknown 변경0이다.
공식 GET-only 복구 준비는 두 원래 설치 원장 SHA와 새3 원장46bf2446을 고정·현재 DB 승인/11UID·peer를 검증했다. 계획cff642f7의 원래 `/tmp`0700/0600 출력과 backup 마운트의 같은 SHA 사본을 보존했다. 사본/저장된 계획은 현재 권위나 원래 디렉터리 대체물이 아니다. 모든 자기 TLS-forward/임시 DSN/CA는 정리·로컬 PG 잔여0이다. gateway CAS/새 설정 활성화/소비자 종료·GPU/정산 미수용이다.
관련270통과/새31·audit113·933/3ab/SQL66/lock/원본11/동결45/보존35DB·직전164참조·두 원래 원장 유지다. 초기fixture오류5/부분110통과와 자기중단 정리 예외는 보존/미가산이다. 다음은 route/catalog consumer CAS 계보·공식 live 복구/CPU·DB 종료/새 UID 활성화·유실/replay→실제P1→동일P2/P3/RC다. 완료3개를 재생성하거나 과거 Unknown을 우회하지 않는다.

## v0.829 후속 이력 — CPU 양성 종료 후 같은 프로젝트 후속 실행영역 복구

[현재 환경·증거·다음](../../design/operating-scope-owner-successor.md) · [검증](../../evidence/operating-scope-owner-successor-2026-11-01.json).
현재 인증/세 노드 Ready·W1 같은 UID/boot를 확인했다. 기존 승인 hostPID helper·host Python만 사용·설치/권한/host/GPU 변경0이다. 원래 scope-worker만 CAS1→0/두 kernel pidfd 종료/원래 역할 verify-full 읽기 전용 DB 연결1→0·명령0→정상 owner 후속3a782eca/Ready3·11객체/named4→CAS0→1로 복구했다. 원래 Deployment UID/전체 spec·새 Pod4b185f59 Ready/restart0·자체4허용6거절이다.
새 namespace gpu-platform-p-13be347a-3a782eca9c7a/UIDa5e8e020·만료11-02 07:29:46Z·oldAbsent134·Draft1/정책3/6quota예약0·Credit가용1M/held0/charged0 유지다. 원래 두 설치 원장 SHA·933/3ab/SQL66/lock/원본11/동결45/보존35DB·직전94참조 보존·관련175통과/임시PG0·audit164다. gateway/engine3/GPU/정산 미수용이다.
실제 intent는 fsync 후 backup 마운트에도 보존·유실 자동 재전송0이다. 새 scope 생성/권한 설치를 다시 하지 않고 현재 승인/TTL을 재확인해 route/catalog/engine3 CREATE·gateway 복구/종료/새 UID 활성화/유실/replay를 잇는다. 비공개 bundle 전체 조회 진단 실수·잘린 대화 출력 키/DSN10후보 일치0/백엔드 보존 미검증은 배포 자격/로그 점검에 포함한다. 비밀 값은 재출력/커밋하지 않는다. 이후 실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 정상 회수 확인·후속 실행영역 연결 코어

[구현·실제 상태·보존](../../design/operating-scope-handoff-core.md) · [검증](../../evidence/operating-scope-handoff-core-2026-11-01.json).
현재 같은 R2 원래 scope는 Absent134/11Absent다. 공식 CLI로 원래 plan 재렌더·이벤트1..238/TTL 회수→Absent를 확인·과거 ObjectUnknown/실패 보존이다. 이는 GPU 반환/소비자 종료 권위가 아니다. self-null 계정 부재 추정은 관리자 조회로 정정했다. 같은 project 정상grant CAS1→2로11월가용1M/held0·tenant/project 한도/enforcement 유지, 정상정책CAS2→3/허용 범위 그대로/만료11-02 07:29:46Z다. 원래 scope TTL/Unknown·Kube/RBAC/host/GPU는 변경0이다.
old Absent11→같은 정책의 new Ready11/현재owner·engine 설정3개만 이동하는 코어를 기존 복구에 연결·관련266통과/신규38·audit94·4,711SHA/임시PG0·933/3ab/SQL66/lock/원본11/동결45/보존35DB 유지다. 실제 새scope 생성/활성화·후속 세대/소비자 종료 어댑터는 미완료다.
다음은 원래 scope worker 실제 runtime/DB 종료/CAS·정상 owner의 같은 project 후속 scope·현재 승인/정책/예산·named route/catalog/engine3의 새 목적지와 원래/새 CREATE 계보다. 보존본·완료 CAS/후속 세대/catalog current·실제 새 UID 활성화/유실/replay를 수용한다. Credit 부족을 CPU 복구 차단으로 확대하거나 original TTL/SQL/Unknown을 우회하지 않는다.

## v0.829 후속 이력 — 준비 조회 CLI·원래 실행영역 부재

[구현·보존·실제 거절](../../design/operating-gateway-recovery-preparation.md) · [검증](../../evidence/operating-gateway-recovery-preparation-2026-11-01.json).
실제07:10:45 UTC `user-25cp2` 인증 정상·원래 `gpu-platform-p-13be347a-c8829f0a56fe` GET0/부재를 확인했다. 마지막 scope 만료06:52:24 UTC는 경과했지만 현재 DB 상태/삭제 원인은 미조회다. 준비 CLI는 명시적 부재로 거절·원래 두 설치 원장 SHA 유지·Secret GET/exec/DB/자원 변경/계획 발행0이다. 부재를 GPU 반환이나 더 높은 kubeconfig 필요로 해석하지 않는다.
GET 전용 준비/오프라인 검증·원래 read-only journal/shared lock·current owner/PVC·비공개 출력 FD/부분 기록/replay를 구현·관련257통과/신규44·audit26·동일4,707SHA/임시PG0·제품933/3ab/SQL66/lock/원본11/동결45/보존35DB 유지다. 실제 pause/CAS/활성화·runtime/DB 종료 양성은 미구현이다.
다음은 정상 scope DB/owner 수명주기·승인/예산과 같은 프로젝트의 합법적 실행영역 전환/gateway 연결·원래 CREATE/완료 CAS/후속 세대/catalog current·소비자 종료/새 설정 활성화다. TTL 임의 연장/namespace 수동 복제/SQL/Unknown 우회·완료 RBAC 반복0이다. `/tmp` 계획만 실제 효과의 보존본/종료 증거로 사용하지 않는다.

## v0.829 후속 이력 — 원래 설정 보존·새 세대 로컬 복구 코어

[코어·안전 경계·실제 적용 잔여](../../design/operating-gateway-recovery-core.md) · [검증](../../evidence/operating-gateway-recovery-core-2026-11-01.json).
원래 projection/receipt/TLS/역할은 보존하고 새 설정 이름·다섯 단계 내구 UID/RV CAS·유실 재전송 금지·권한/이력/경쟁/디렉터리 검사·fresh Pod 설정 코어를 구현했다. 기존 owner0700 /tmp staging+원래 디렉터리 FD를 사용하며 실제 어댑터는 별도 보존본/원래 이력 계보를 연결해야 한다. 임의 /tmp 삭제·동명 디렉터리 재채택0이다.
실제 어댑터/CLI·원래 runtime/DB 소비자 종료 확인·후속 세대 CREATE/CAS 계보·새 설정 생성/활성화는 미구현이다. 따라서 이번 실제 cluster/DB/RBAC/Secret/host/GPU/Unknown 변경0이며 gateway 복구 완료를 주장하지 않는다. API-zero/TEST/옛 S1/FD는 물리 반환/회계 권위가 아니다. 관련249통과/새44·원래2실행 exit0/임시PG0·audit19·933/3ab/SQL66/lock/원본11/동결45/보존35DB·직전113참조 유지·수정 소스 전수0이다.
다음 실제 current/peer/TLS/권한·종료 확인·catalog 소비자 spec·scope 만료/승인/예산을 정상 절차로 연결한 뒤 같은 gateway 실제 복구/단일 소비자→P1 source/GPU/독립 심사/기존 비영 정산→동일P2/P3/RC를 수용한다. 최초 bind 강제 재실행/임의 TTL/SQL/새project 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 노드/중앙 R2 재기동 관찰·gateway 신원 복구 잔여

[복구 관찰·실제 변경·다음](../../design/operating-r2-scoped-access-acceptance.md) · [검증](../../evidence/operating-r2-scoped-access-acceptance-2026-11-01.json).
workstation1 접속·세 노드 Ready/Lease와 현재boot50813e25를 확인했다. Kubernetes가 같은 StatefulSet/PVC에서 postgres새UID054774fe를 생성했고 최종 R2 API/worker3/OIDC/DB 6Pod Ready다. worker 재시작 이력·관찰 중 Longhorn attached/degraded는 남아 있으며 데이터 무결성/전체 복제/지속 안정성/RPO/RTO·GPU 반환 수용이 아니다. 이번 수동 reboot/reset/강제 Pod 삭제/PVC detach/이주/DB/Unknown 변경0이다.
승인된 scoped10 POST/replay0/verify→기존 미사용10 UID/RV DELETE/replay0·명시 SAR8허용8거절을 완료했다. 원래 설정 Secret2 UID/본문은 보존됐지만 gateway 새Pod2 UID와 옛 manifest가 불일치해 Ready가 아니다. 다음은 최초 설치와 구분한 명시적 새 설정 세대/재기동 복구 구현·CAS/불변 이력·소비자 종료·실패/경쟁/유실·재개 시험이다. 원래 projection/receipt·TLS/분리 역할·옛 source/S1/FD를 덮어쓰기/새 부팅 실행으로 채택하지 않는다.
관련125통과/임시PG0·audit113·제품/도구/TEST 변경0·전체33,847 이력 유지/이번 재실행0·933/3ab/SQL66/lock/원본11/동결45/보존35DB 유지다. 이후 현재 scope/만료/예산/단일 소비자→실제P1→동일P2/P3/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — workstation1 연결 장애·원래 DB/신원 보존

[현재 장애·복구 경계·다음](../../design/operating-r2-node-outage.md) · [검증](../../evidence/operating-r2-node-outage-2026-11-01.json).
11월1일 관찰에서 workstation1 Ready Unknown/ARP FAILED·SSH22/API6443 No route to host다. 마지막 기록된 Lease는 한국시간04:13:28·unreachable taint 기록은13:30:19로 구분한다. 다른 두 노드는 Ready/Lease 갱신·W2 TCP6443 성공이다. R2 DB/API/worker/gateway는 원래 Pod 삭제 중/Ready False·대체 Pod 같은 nodeName Pending·DB/archive PVC Bound이며 데이터 정상/프로세스 종료/물리 반환은 미확정이다.
같은 RBAC10 교체/기존 미사용10 UID 철회는 승인됐지만 쓰기 전 현재성 실패로 실제 생성/철회0이다. 사용자에게 전원·화면·랜 상태 확인을 요청·자동 reset/reboot/강제 Pod 삭제/taint 제거/이주/PVC detach/Unknown 해제0이다. 보존35DB 시작/migrate0·제품933/3ab/SQL66/lock/원본11/동결45 유지·개발 호스트 루트14% 사용이다.
연결 복구 후 원래 DB/PVC와 실제 소비자 상태·새 Pod 공식 UID/current·scope 만료/예산을 확인한다. 원래 receipt 덮어쓰기/과거 UID 채택/TTL 임의 연장 없이 이미 승인된 RBAC 교체/replay→P1 실제 증거·정산→동일P2/P3/RC를 잇는다. 전수33,847 통과 이력은 보존·이번 재실행0·첫 배포판 미완료다.

## v0.829 후속 이력 — 전체 회귀 정상 종료·원래 실패 이력 보존

[정확한 결과·보존·미완료·다음](../../design/operating-full-regression-acceptance.md) · [검증](../../evidence/operating-full-regression-acceptance-2026-10-31.json).
6ead2f77의 원래 로컬8개 묶음이 모두 exit0·전체33,847개 수집/실제 실행/세 단계 통과·실패/오류/skip0·4,695 SHA 동일·임시 PG PID 파일0으로 종료됐다. 관찰 대기 때문에 재시작하거나 새 신호를 보내지 않았다. 비공개 `operating-full-cold-decoder-20261031/`의58참조와 직전 관련52/실패106참조를 보존·검증했다.
이전 자기 worker8 pidfd SIGINT1/최초 무신호 실패·이전 전수10,256통과/실패2 및 첫 관련316/실패2를 지우거나 이번 통과에 더하지 않는다. 이번 원래 실패 ID는 모두 통과했지만 당시 Go10초 원인은 미확정이다. 제품933/3ab/SQL66/lock/원본11/동결45/보존35DB·기존 Unknown·원장/Credit 경계는 유지한다.
전수 관찰 중 실제 인증/metadata26회만 확인·Secret/exec/실제 변경0이다. 앞선 scoped10/미사용generic10 UID 철회 차단은 재시도/우회하지 않았다. 다음은 해당 범위 확인 후 같은 R2 현재성/원래 UID/소비자 handoff·실제 source/GPU/독립 심사/기존 비영 정산/다중노드 → 동일P2/P3/RC다. 전체 로컬 회귀는 수용했으나 첫 배포판은 미완료다.

## v0.829 후속 이력 — 원래 회귀 실패/정리 이력 보존

[변경·실패·검증·다음](../../design/operating-cold-decoder-isolation.md) · [검증](../../evidence/operating-cold-decoder-isolation-2026-10-31.json).
직전499 전체33,839수집/10,258 call/10,256통과/실패2를 보존했다. Go10초 단언 뒤 자기 시험 정리가 대기해 worker8의 UID/PID/시작 시각/명령을 대조한 pidfd SIGINT1회로 종료했다. 기본 Python의 pidfd API 부재로 신호 전 실패한 시도·KeyboardInterrupt/CRIControlRejected도 보존한다. 원래16개 terminal·TMP PG0·source 동일·106참조다. 임의 프로세스/클러스터/서비스 중단0이다.
TEST 격리/원래 Finish 정리를 보정·최종318통과/새8·전체33,847수집 확인/완주 미수용이다. 첫 관련316/실패2·별도3/5통과를 최종에 더하지 않는다. 부분 Finish 거절은 최초 예외의 note이며 반환/정산 권위가 아니다. 비공개 근거 `.local/regression-evidence/operating-cold-decoder-isolation-20261031/`의52참조를 보존한다.
933/3ab·SQL66/lock/원본11/동결45/보존35DB 유지·실제 DB/자격/PVC/RBAC/host/GPU/Unknown 변경0이다. 다음 고정 소스 전수는 로컬8개 묶음/전체ID·기한 유지/이월0이며, 실제 P1 연결→동일P2/P3/RC는 별도 미완료다. 완료 설치를 반복하지 않는다.

## v0.829 후속 이력 — import 기대값 보정·원래 전수 실패 보존

[원인·보존·검증·다음](../../design/operating-current-import-closure.md) · [검증](../../evidence/operating-current-import-closure-2026-10-31.json).
생산54개/과거062의39개는그대로두고옛TEST51기대/현재전용목록만보정·관련443통과/새21·전체33,839수집만/새소스전수0이다. 원래33d8 전수33,818수집/1,966call/1,965통과/실패1·16worker terminal/PG0·source동일/106참조를보존하고최신통과로이월하지않는다. setup-only/JUnit수로대체0·private `.local/regression-evidence/operating-current-import-closure-20261031/` audit19참조를보존한다.
제품/운영도구0변경·933/3ab·SQL66/lock/원본11/동결45·보존35DB유지·실제cluster/자격/PVC/DB/RBAC/host/GPU변경0이다. 다음고정소스전수와앞선scoped범위확인후실제P1→동일P2/P3/RC잔여·완료설치반복0·첫배포판미완료다.

## v0.829 후속 이력 — 유지보수 보정·원래 실패/복구 이력 보존

[원인·보존·검증·다음](../../design/operating-maintenance-current-schema.md) · [검증](../../evidence/operating-maintenance-current-schema-2026-10-31.json).
제품migration066/SQL은유지하고시험의완료064기대만정확journal/현재역할로보강했다. 자격/archive준비의064조건을공통066에연결·과거plan/Unknown재기준화0이다. TEST자식PYTHONPATH상속보존·exit77/같은intent복구유지·최종408통과/새14·전체33,818수집만/새소스전수0이다.
원래9c전수33,804수집/3,982call/3,981통과/실패1·16worker terminal/PG0·source동일/105참조와첫관련408/407통과/자식경로실패1을보존/최종미가산이다. private `.local/regression-evidence/operating-migration-owner-expectations-20261031/` audit34참조·933/3ab·SQL66/lock/원본11/동결45·보존35DB유지·실제cluster/자격/PVC/DB/RBAC/host/GPU변경0이다. 다음고정소스전수와앞선scoped범위확인후실제P1→동일P2/P3/RC잔여·완료설치반복0·첫배포판미완료다.

## v0.829 후속 이력 — 현재 schema 보정·실패한 회귀 원래 이력 보존

[원인·보존·검증·다음](../../design/operating-access-supply-current-schema.md) · [검증](../../evidence/operating-access-supply-current-schema-2026-10-31.json).
초기 공급/전환의옛064고정을공통066에연결했으며과거plan/journal·Secret·DB를다시쓰지않는다. 관련400통과/신규13·전체33,804수집만/새소스전수0·초기363/31오류보존/미가산이다. 직전f90 전체/재개의phase log·정확한합집합4,986·마지막schema준비오류1·8worker모두terminal/PG0·source동일근거를보존했다. /tmp전체삭제나관측timeout으로같은시험을재시작하지않는다.
이번실제인증/metadata26으로원래3namespace/2gateway Pod Ready·restart0/RuntimeClass UID·scoped10부재/generic10 UID보존을확인·Secret/exec/쓰기0이다. 앞선scoped범위차단재시도/우회0·933/3ab·SQL66/lock/원본11/동결45·보존35DB유지다. 비공개근거 `.local/regression-evidence/operating-access-supply-schema-20261031/`·audit26참조를보존한다. 다음고정소스전수와같은R2의P1→동일P2/P3/RC잔여·완료설치반복0·첫배포판미완료다.

## v0.829 후속 이력 — 공개 코드 소유자 보정·원래 회귀/클러스터 보존

[보정·중단근거·검증수준·다음](../../design/operating-gateway-public-code-owner.md) · [검증](../../evidence/operating-gateway-public-code-owner-2026-10-31.json).
공개코드 소유자가 달라도 OS읽기/고정경로/NOFOLLOW/current pin을 유지해 읽는다. 비밀입력 owner0700/0600·운영자소유는그대로다. 관련205통과/새3·전체33,791수집만/보정소스전수0·원래933/3ab·SQL66/lock/원본11/동결45/보존35DB유지·이번실제cluster/DB/RBAC/host/GPU변경0이다.
직전f1 병렬회귀는 소스결함 재현 뒤 자기8pytest만 pidfd SIGINT각1회로 종료·모두terminal/PG0이다. 실제call1005와 JUnit1010의setup-only5개를구분하고 group7 pytest StashKey정리예외도보존했다. 원래결과/키/원문/Unknown을삭제하거나통과수합산하지않는다. private `.local/regression-evidence/operating-gateway-public-code-owner-20261031/`에근거를보존한다. 다음은고정소스전수재개와 앞선scoped범위확인 후 실제P1→동일P2/P3/RC다. 완료gateway/image/host재설치0·첫배포판미완료다.

## v0.829 후속 이력 — 입력 준비 중단 복구·기존 R2 gateway 보존

[명령·보존·검증수준·다음](../../design/operating-gateway-preparation-cli.md) · [검증](../../evidence/operating-gateway-preparation-cli-2026-10-31.json).
prepare/verify-prepared는네트워크/DB접속없는공식입력준비명령이다. owner0700/0600·원래파일inode/바이트·exclusive출력을검사한다. 중단한부분출력은삭제/덮어쓰기/자동재개하지않고보존하며성공receipt SHA로만로컬검증한다. 기존R2 gateway22·bundle/key/journal/DB/PVC·Unknown180·node/native는이번작업으로재생성/재설치하지않는다. receipt는현재권한/물리반환/정산권위가아니다.
관련202통과/새29·전체33,788수집만/전수0·원래933/3ab·SQL66/lock/원본11/동결45/보존35DB유지·이번실제cluster/DB/RBAC/host/GPU변경0이다. 증거는private `.local/regression-evidence/operating-gateway-preparation-cli-20261031/`에보존한다. scoped 권한교체차단범위확인은잔여다. 이후같은렌더/UID와Draft/scope/gateway를연결해실제P1→동일P2/P3/RC·전수로진행한다. /tmp전체삭제·과거Unknown/FD소급·완료준비반복0·첫배포판미완료다.

## v0.829 후속 이력 — R2 gateway 보존·scoped 보안 변경 승인 경계

[실제32객체·현재신원·보존·차단범위](../../design/operating-r2-gateway-acceptance.md) · [검증](../../evidence/operating-r2-gateway-acceptance-2026-10-31.json).
현재gateway `gpu-platform-serving-gateway-v0829-r2` UID **0a999940-1b9c-474c-9320-e09984a6a8dc**, API Pod7efe7917/worker Poda11db62e·원래UID Ready/restart0/단일container·무init·자기DSN만이다. 기존image3ab/933·공식gateway22와generic nvidia GET용canonical10을보존한다. 실제frontend10.1.92.1→10.1.92.11:31444·CA/SNI 고정TLS/인증·제한자격/격리를수용했다. R2중앙/API/worker원래UID·scopeReady15/Draft1/정책2/예약0·DB/PVC/기존Unknown180·node/helper/boot/native는보존했다. 중앙user worker는아직유휴replica1이며단일소비자handoff완료아니다.
native용RuntimeClass **gpu-platform-scoped UID9aba8580**는기존설치그대로다. 제안scoped10은private렌더만/현재모두부재이며새설치·이번미사용generic10 UID철회는자동안전검토가차단·명시범위확인을요청했다. 다른도구우회·새kubeconfig요구·노드/handler변경0이다. 응답뒤같은렌더/원래receipt/UID로연결하며gateway나기존scope를새로만들지않는다.
private `.local/regression-evidence/operating-r2-gateway-20261031/`에bundle/key/불변journal·catalogreceipt·실제검증·차단기록을보존했다. 자기DBforward3은terminal·/tmp DSN/CA6개inode정리·제품token메모리/stdin/자기tmpfs정리·관리자token반출0이다. 관련125통과/직전33,759수집만·audit186·SQL66/lock/원본11/동결45/보존35DB유지다. 다음은권한정합성/소비자handoff후실제P1GPU/관측/정산/다중노드→동일P2/P3/RC다. 첫배포판미완료다.

## v0.829 후속 이력 — 같은 R2 scope Ready15·worker 원복/제한 권한 수용

[실제 상태·실패/복구·시험·다음](../../design/operating-r2-user-foundation.md) · [검증](../../evidence/operating-r2-user-foundation-2026-10-31.json).
현재 R2는 원래UID d3729620의 같은 설치이며 policy2/Draft63059bb3 rev1 미예약·scope c8829f0a **Ready15**다. 실행 namespace `gpu-platform-p-13be347a-c8829f0a56fe` UID **bef57105-0173-4fe6-b595-2c02867a0148**·scope11/named worker RBAC4를 보존한다. gateway `gpu-platform-serving-gateway-v0829-r2`는 계획명일 뿐 아직 생성하지 않았다.
scope worker Deployment UID45b124f8/spec/replica1은 복구됐고 generation4다. 새 Pod be08f7be Ready/restart0·다른worker/API/DB/PVC/OIDC/node/helper/boot/native는 보존됐다. 최초 replica0의 controller 상태만으로 종료를 판단한 장벽이 부족했으며, Apply가30초 종료유예 안에 들어갔다. 최초 command9실패/Unknown11을 SQL로 고치거나 Apply재전송하지 않고 원래 worker Pod/DB 소비 연결 부재 확인 뒤 같은 scope 공식 CAS reconcile로 복구했다. 정확한 소비PID는 미기록이다. 앞으로 owner 최초 생성 handoff 전 두 종료 조건을 확인하되 GPU 반환으로 해석하지 않는다.
자기 local forward는 모두 원래 handle terminal 확인·DSN/CA는 inode 확인 후 정리했다. 원래 bundle/키·과거 S1/부분source키·기존 Unknown180/6quota GPU2/2·SQL66/lock/원본11/동결45/보존35DB 보존이다. private `.local/regression-evidence/operating-r2-user-foundation-20261031/` audit255참조·146통과/33,759수집만이다. 다음은 같은 Ready15 scope/Draft1/정책2의 gateway/route/source/current 연결 → 실제 P1 GPU/정산/다중노드 → 동일P2/P3/RC다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 같은 R2 수정본 반영·원래 자격/DB/Unknown 보존

[현재 설치·실제 검증·다음](../../design/operating-r2-current-rollout.md) · [검증](../../evidence/operating-r2-current-rollout-2026-10-31.json).
현재 R2 UID **d3729620-5208-4260-83f1-9a830a6b6174**에933/3ab·b573 config를 공식 CAS반영했다. 원래4Deployment UID/spec(이미지·marker 제외)·Secret UID/비 release 데이터/config·DB Pod/PVC/volume/OIDC/TLS/cursor/archive/catalog/scope/자격을 보존했다. 새4Pod Ready/restart0·실제 설치4모듈 SHA/manifest·API단독DSN·TLS/CLI2/자기 tmpfs 정리를 확인했다. receipt SHA82f3fe2c, private `.local/regression-evidence/operating-r2-rollout-20261031/`의 원래 import/rollout 증거를 보존한다.
node933/ceaac native 설치/FIRST/cache·두 helper/boot·기존 v0829 Unknown180/6 quota GPU2/2는 보존했다. 원래 bundle/key는 이전 독립 설치의 소유자 전용 backup에 그대로 있고 현재 Secret에서 release 부분만 달라졌다. 이전 install Job은 역사적 d87 수용이며 새 b573 Job으로 재실행한 것이 아니다. 새 DB migration·자격 회전·source/GPU/원래 FD 변경0이다.
최종6파일 소스/설치 각362통과·33,757수집만·audit295다. 다음은 같은 R2 gateway/사용자 scope/source/current 연결과 실제 GPU/LWS/관측/비영 정산/다중노드 → 동일P2/P3/RC다. 완료 공급/설치 반복·옛 Unknown/S1/FD의 소급0·첫 배포판 미완료다.

## v0.829 후속 이력 — 독립 R2 설치 보존·기존 Unknown 보존/수정본 반영 잔여

[현재 실제 설치·보존·시험·다음](../../design/operating-independent-r2-acceptance.md) · [검증](../../evidence/operating-independent-r2-acceptance-2026-10-31.json).
새 수용 기준은 **gpu-platform-pilot-release-v0829-r2 / UID d3729620-5208-4260-83f1-9a830a6b6174**다. trial UID97ba89c3·공식 create-only journal/원래 Job3의exit0/schema066/DB5역할·별도5Gi/1Gi PVC·API/worker3 Ready·실제 TLS/CLI를 수용했다. 기존14namespace와 새 trial UID 보존을 검사했다. 새 bundle/key/receipt/history는 소유자 전용 `.local/regression-evidence/operating-independent-r2-20261031/install/`에 보존·비밀 출력/커밋0이다. `/tmp` 삭제로 새 key/bootstrap을 재생성하거나 외래 객체를 채택하지 않는다.
실제 image933/ceaac·d87 config의 기존 승인 TLS 반입/ref/content/CPU smoke·원래 자기5UID 정리 완료다. node/helper/boot/host933/FIRST/cache는 보존했다. 기존 v0829의 GET5로 ExecutionUnknown rev6/ApiAbsent·예약 active/미반환 검증·Unknown180/정산0·6 quota GPU2/2를 다시 확인했다. 부분 source키/과거 S1 채택·소급 정산·SQL/timeout 해제0이다.
전체 회귀의 import경계 실패를 기존 repository port로 수정했고 소스/별도 설치 각112통과·설치/반입247통과·별도 자식6미가산이다. 최신 수정본933/3ab는 로컬 설치만 검증·실제 R2 rollout은 아직0이다. 다음은 같은 R2의 수정본 UID/CAS 반영 및 실제 source/GPU/LWS/비영 정산/다중노드 → 동일P2/P3/RC다. 새 설치 반복·과거 native FD 채택·더 높은 권한/backing 연구 gate 추가0·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 예산 잠금/원문 부재 재확인·기존 Unknown과 pilot 보존

[실제 진단·로컬 검증·보존·다음](../../design/operating-pair-installed-readiness.md) · [검증](../../evidence/operating-pair-installed-readiness-2026-10-31.json).
원래 cluster/node/helper/boot/pilot·system quota spec/used0·기존3정책·자기4UID 부재·원래 부분 source키 보존을 확인했다. 공식 CLI의 명시 pool GET5회로6 quota GPU2/2, 자기 Credit Unknown180/exposure차단, a3c6ce13/rev6 ExecutionUnknown·Group91ab869c/ApiAbsent·예약 active/미반환 검증/정산0/source0을 확인했다. 최초 기본pool생략 UnsupportedPool은 보존했으며 권한 문제로 확대하지 않았다.
양 노드의 같은 원래 S1을 readonly로 다시 읽어 header/head/operations0·알려진 Pod mount 부재/빈 stage를 확인했다. 기존 v4 운영 설정은 유지하되 이미 기록된 fact/AllocationClose 없는 raw복구로 종료·반환을 만들어내지 않는다. 부분 source key/token은 직전 비공개 /tmp에 그대로 있다. 삭제/복사/등록/새 owner 채택0이며 원래 /tmp를 임의 삭제하지 않는다. API 부재/빈 S1/닫힌 FD는 반환·예산 해제 권위가 아니다.
설치본 TEST 자식의 pytest 경로 누락을 수정한 뒤 최신4파일 양 환경 각56통과·별도 자식6각/미가산·전체33,739 수집만·audit138/직전276 SHA다. 초기 자기 TEST만 검증 후 SIGINT·새PG 모두 정리했으며 실제 사용자/native 프로세스는 종료하지 않았다. 실제 설치/DB/PVC/RBAC/host/driver/reset/reboot·새예약/source/GPU 작업0이다. SQL66/lock/원본11/동결45/보존35DB 유지다.
다음 실제 진행에는 기존 pilot/Unknown/원문을 보존한 **독립 신규 설치 수용의 기준 전환 여부**에 대한 사용자 답변이 필요하다. 승인 전 새 project/tenant/설치나 예산/Unknown 우회를 하지 않는다. 승인 뒤 정확한 대상·역할·source/자격 목적지·host 범위를 대조해 P1 실제 관측/GPU/운영 반환·정산/다중노드 → 그 같은 설치의 P2 공식 여정 → P3 복구/RC·최종 전수다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 issued LWS의 Unknown 보존·두 원래 정상 종료/부분 source 보존

[실제 실패·복구·구현·시험·다음](../../design/operating-observer-independent-advance.md) · [검증](../../evidence/operating-observer-independent-advance-2026-10-31.json).
실제 deployment a3c6ce13/Group91ab869c는 route/start·LWS9c06149c/member2가 발행됐다. 관측 prepare가 hostname/IP 계약에 거절돼 source 등록/원격 NRI/publisher/native bind·activate·start/Run/GPU/비영 정산0이다. 정상 stop1 후 LWS/member API는 부재지만 현재 **rev6 ExecutionUnknown·Group ApiAbsent·예약 active·미반환 검증·Unknown hold180/정산0**이다. 이전 미전송 Stopped/Released와 구분하며 SQL/timeout/404/빈 S1/close로 해제하지 않는다.
두 원래 close 후 namespace/FD/단기 자격 정리·exec exit0을 확인했다. 자기 holder2/egress2만 UID/RV 정리·해당 Pod mount 부재/빈 stage·S1 원래 header/head/operations0 readonly 보존이다. user정책2+원래 bootstrap client1의 spec만 UID/RV/full-spec test·dry-run·CAS로 복원했다. 기존3 system 정책·Failed Pod·RBAC·pilot·node/helper/boot·quota spec/used0 유지다. system 지원 quota0은 tenant Unknown 예약0을 뜻하지 않는다.
부분 source key/token은 **원래 비공개 /tmp**에만 남겼다. 위치는 `.local/regression-evidence/operating-user-start-20261031/retained-local-source-material.json`에 있다. 원래 /tmp를 임의 삭제하지 않는다. source 등록 intent/응답·NRI/publisher journal/원격 전송0이며 복사/삭제/새 owner 채택0이다. 자격 없는 operator receipt만 별도 보존했다. 원래 caller/proxy는 종료했고 설치된 공식 CLI GET5회로 Unknown/이전 Stopped·tmpfs 자격 제거를 확인했다.
실패 뒤 양 노드 NRI API 주소를 예약 전 검사하도록 보완했고 다음 입력은 기존 승인10.43.0.1:443/기존 native CA다. 같은 두 helper의 TLS SAN/CA 검증만 수행·새 자격/source/실행/권한/host 변경0이다. 최종4파일 양 환경 각133통과·전체33,737 수집만·audit276/직전351 SHA다. 다음은 P1-O3/R2 독립 증거/중앙 수용·예산 대조와 보정 주소의 실제 관측/GPU/비영 정산/다중노드 → 동일P2/P3/RC·최종 전수다. 보존35DB는 계속 금지다.

## v0.829 후속 이력 — 미전송 Group 이력·두 정상 종료·보정 route/읽기 권한 보존

[실제 수명·중앙 복구·보존·다음](../../design/operating-route-admission-current.md) · [검증](../../evidence/operating-route-admission-current-2026-10-31.json).
이전 배포 b82a1639/Group7aedd0cd는 실제 중앙 unissued 경로의 Stopped rev4·hold Released/finalized0·release_verified=false다. reserve/prepare/route503/TimedOut 이력은 보존·수동 stop1회 AlreadyStopped/409·재전송/SQL/Unknown 환불0이다. start/LWS/native GPU/NRI 생성은 없었다.
원래 두 port close각1회/exec exit0·FD 종료/namespace 복원/자격 제거·두 S1 header/head/operations0 readonly 보존·자기 holder2/egress2 UID정리를 확인했다. no_S1_or_GPU_effects=false·normal_route_restoration_checked=false이며 반환/fence 증거가 아니다. 잘못 추가한 자기 client1UID만 정리·사용자 슬롯2만 CAS복원했다. **기존 gateway-client UID/spec·baseline·system 정책3·Failed Pod·quota used0·pilot·source/key/원문·과거 Unknown은 보존**했다.
추가 get/list Role/Binding2·namespace 라벨·사용자 deny-only 슬롯2·원래 bootstrap client를 보존한다. 다음 pin/hash는 private operating-central-pair-20261031/next-independent-route-pins.json 및 next-route-policy-before-hashes.json이다. 원래 installer replay로 active route의 합법적 CAS를 옛 bootstrap spec으로 덮지 않는다. 과거 receipt는 이력이며 새 native owner가 아니다.
후속 실제 Draft a3c6ce13/rev1 미예약·placement83711072/gen1은 같은 project/프로그램/60초이며 current-check 통과다. 이전 Stopped를 부활시키거나 Unknown을 새 project로 우회하지 않았다. private audit351·원래 operator transcript/기록된/tmp·S1 이력을 보존한다. 자격/Secret 내용·키·node Memory/private packet은 출력·개발 호스트로 반출·커밋하지 않았다.
관련10파일 양 환경 각362통과·전체33,711 수집만/전수0·SQL66/lock/원본11/동결45/보존35DB 유지다. 다음은 새 원래 실제 member/GPU/LWS/NRI/독립 증거/비영 정산·다중노드 → 동일P2/P3/RC·최종 전수다. 완료 준비/권한 보완 반복 없이 진행한다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 양쪽 정상 close·S1 보존·route3/namespace 라벨 보존

[실제 수명·정리·경계·다음](../../design/operating-leader-tls-template.md) · [검증](../../evidence/operating-leader-tls-template-2026-10-31.json).
이번 실제 holder는 Spark332e8abf-91f9-4df4-8ae6-c59a33c5b053/W1f825a293-981f-4a02-bc87-ae4ea10b0132다. 양 노드 원래 bootstrap/이미지 준비/current 뒤 같은 원래 port close각1회·자격 제거/namespace 복원/FD 종료·exec exit0을 확인했다. no_runtime_attempt=true·no_S1_or_GPU_effects=false·normal_route_restoration_checked=false다. 두 S1 원래 header/head/operations0은 readonly 대조·보존했다. GPU 실행 후 복구/반환 증거는 아니다.
자기 holder2/egress2만 UID/RV 정리·해당 Pod Memory mount 부재/빈 stage를 확인했다. **비활성 deny-only route 정책3개와 전용 사용자 namespace의 gpu-platform.dev/serving-test=true 라벨은 의도적으로 보존**했다. 원래 UID/spec은 비공개 retained-installation-route-inputs.json에 있다. 다음 연결 전 현재 UID/spec/coverage를 검사하고 다른 객체/중앙 Group에 무조건 채택하지 않는다. 기존 system 정책3/quota used0/Failed Pod/pilot/Draft rev1 미예약·source/key/epoch/원문·DB/PVC/Unknown/Credit 유지다.
제한 자격600초 만료 무렵이라 admission0·자격 연장/교체/재전송0이다. 다음은 설치 입력 검증을 발급 전에 끝낸 새 명시적 원래 실행이다. 비공개 operating-leader-tls-20261031/audit285·원래 operator transcript/기록된/tmp 위치를 보존하고 자격/키/Memory/private packet은 복사·커밋하지 않는다.
관련33전체파일 양 환경 각1,248통과·전체33,686 수집만/전수0·SQL66/lock/원본11/동결45/보존35DB 유지다. 이후 P1 실제 중앙/member/GPU/LWS/관측/독립 증거/비영 정산·다중노드 → 동일P2/P3/RC·최종 전수다. 완료 설치/이미지·만료 자격/종료 child/과거 S1을 반복/채택하지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — Spark 원래 정상 close·S1 준비 이력 보존·자기8UID 정리

[실제 수명·정리·경계·다음](../../design/operating-native-parent-envelope.md) · [검증](../../evidence/operating-native-parent-envelope-2026-10-31.json).
13cap 첫 시도는 두 실제 exit1 뒤 정리했다. 새14cap 명시적 시도의 Spark는 원래 bootstrap/S1 metadata/미래 Go child 이미지 준비/current 양성·W1은 리더 TLS template 재작성 실패 exit1이었다. Spark만 준비됐으므로 중앙 admission/activation/GPU 사용자/LWS/예약/정산0이다.
Spark는 같은 원래 port close1회와 followup의 FD 종료/namespace 원복/자격 제거·exec exit0을 확인했다. no_runtime_attempt=true지만 no_S1_or_GPU_effects=false·normal_route_restoration_checked=false다. 원래 S1 journal은 readonly header/head/operations0을 대조해 보존했다. 이를 S1 이력 부재·실행 후 route 복구·물리 반환으로 표시하지 않는다.
두 시도의 holder4/정책4만 원래 UID/RV로 정리·node metadata에서 해당 Pod mount 부재/빈 stage를 확인했다. 기존3정책/quota spec used0/pilot/중앙 Draft rev1 미예약·source/key/epoch/원문·DB/PVC/Unknown/Credit 유지다. 비공개 증거는 operating-network-bootstrap-20261031와 operating-native14-bootstrap-20261031에 보존·audit330이다. 자격/키/Memory/private packet은 복사·커밋하지 않았다.
관련27전체파일 양 환경 각902통과·전체33,662 수집만/전수0·SQL66/lock/원본11/동결45/보존35DB 유지다. 다음은 리더 TLS_ROOT 재작성 보존/실패 시험 → 새 명시적 원래 양쪽 실제 GPU/LWS/TLS·독립 증거·기존 비영 정산/다중노드 → 동일P2/P3/RC·최종 전수다. 종료 child/과거 S1 채택이나 완료 설치/이미지 반복 없이 진행한다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 초기 bootstrap 두 원래 exit1 보존·자기4UID 정리 완료

[실제 실패/수정·복구·경계·다음](../../design/operating-holder-network-current.md) · [검증](../../evidence/operating-holder-network-current-2026-10-31.json).
실제 holder UID Spark `70114c06-e22b-49f1-9794-7c8b70d0b02b`/W1 `e4efe78a-ace3-4103-924e-3329af28b385`에서 원래 packet2를 전송했으나 첫 HTTPS bootstrap 신원 확인에서 timeout·원래 exec2 실제 exit1이었다. S1/namespace/Go 진입 전 trace를 보존했다. 관찰 timeout이나 API404로 종료/반환을 추정하지 않았고 정상 native close/restore receipt를 만들지 않았다.
현재 CNI 상태3개 수용·현재 Service/Endpoint/Pod UID의 exact egress 정책2를 수용하고 같은 holder 각각 TLS3peer를 확인했다. token은 읽거나 보내지 않았다. 원래 child terminal 확인 후 local pipe와 자기 tunnel만 닫고 holder2/정책2를 UID/RV로 정리했다. 노드에서 해당 Pod kubelet 디렉터리/Memory mount 부재·빈 stage·해당 초기 host journal 부재를 metadata만 확인했다. 이는 GPU 반환/fence/정산 권위가 아니다.
원래3정책 UID/spec·최소 quota/used0·pilot·중앙 Draft rev1/미예약·source/key/epoch/원문·DB/PVC·Unknown/Credit은 유지다. 비공개 transcript는 `.local/regression-evidence/operating-live-controller-20261031/`에 보존·자격/키/Memory stage/private packet은 복사·커밋하지 않았다. `/tmp`의 operator transcript도 원래 위치 그대로 보존했다.
관련27전체파일 소스/별도933 설치 각각882수집/실행/통과·새50·전체33,642는 수집만/전수0·SQL66/lock/원본11/동결45/보존35DB 유지다. 다음은 완료933 설치/FIRST/cache/mount/quota/이미지 반복 없이 현재 CNI/endpoint·새 명시적 installer attempt/실제 CREATE UID·현재 자격/source/pin/공간 → 같은 원래 부모/Go FD의 실제 GPU/LWS/TLS/독립 증거·기존 비영 정산/다중노드 → 동일P2/P3/RC·최종 전수다. 종료한 옛 child/packet은 재사용하지 않는다. 첫 배포판 미완료·physical_backing_verified=false다.

## v0.829 후속 이력 — 새 Spark 관측 이미지 보존·임시5UID 정리 완료

[실제 수용·실패·복구·다음](../../design/operating-original-pair-bootstrap.md) · [검증](../../evidence/operating-original-pair-bootstrap-2026-10-31.json).
Spark 새 ref `docker.io/library/gpu-platform-nri-observer:local-v0829-933-ceaac8780d3a-arm64`/config `sha256:2c01aa3117bc0e260d91e3fff2f9d612b60e4ac5d8e8530e07a4265e53ad23f8`를 보존한다. 실제 TLS import·공식 ref/content·CPU smoke·32/32내용 수용 후 임시4객체+smoke1Pod를 원래 UID로 정리했다. 기존 Spark/W1 이미지·933 설치·source/키/원문·DB/PVC·Unknown/Credit·quota·원래 Failed Pod는 유지했다. node/helper/boot·pilot 동일·현재 quota used0다.
기존 credential 파일은 복사하지 않았고 artifact 전송 Secret만 원래 승인 system namespace에서 사용·정리했다. 새 RBAC/driver/reset/reboot/Rancher/Go/native/GPU 효과0이다. import 응답 유실이면 원래 journal/UID로 읽어 판단하며 새 CREATE/import를 자동 반복하지 않는다. 이미지 존재·ACK·CPU smoke·임시 부재는 GPU 반환/fence 권위가 아니다.
같은 digest OCI layout은 private /tmp에서 기존 guard로 검증·빌드했다. backup의 group-writable 상위 경로를 chmod하거나 `opened`를 완화하지 않았다. 옛 tar SHA 검사는 유지·새 인코딩 SHA와 구분한다. 자격/Secret 원문은 커밋·선택 audit에서 제외했다.
관련25전체파일 소스/별도933 설치 각각777수집/실행/통과·새28·전체33,592는 수집만/전수0이다. SQL66/lock/원본11/동결45/보존35DB 유지다. 다음은 현재 자격/source/pin/공간·같은 원래 controller의 capacity/pair 시작/검증 이미지2 연결 → 실제 GPU/LWS/TLS/독립 증거·기존 비영 정산/다중노드 → 동일P2/P3/RC·최종 전수다. 완료 quota/설치/FIRST/mount/import를 반복하지 않는다. 첫 배포판 미완료·physical_backing_verified=false다.

## v0.829 후속 이력 — 최소 system quota 보존·원래 실행/회계는 변경하지 않음

[실제 변경·복구·경계·다음](../../design/operating-support-capacity.md) · [검증](../../evidence/operating-support-capacity-2026-10-31.json).
같은 gpu-platform-pilot-system-v0201/bounded UID에서 CAS·dry-run 후 PATCH1회한 pods6/limits5CPU·3584Mi를 보존한다. requests1CPU·1Gi/tenant quota·DB·Unknown·Credit 유지·현재 used0/계획 fits 확인이다. 원래 Failed Pod UID도 보존했고 holder dry-run2/전체 spec 동일·실제 생성/exec/host/GPU/정산0이다.
응답 유실이면 원래 intent/UID/spec/RV를 GET-only 대조한 뒤 판단하고 자동 PATCH를 반복하지 않는다. 원복도 현재 권한·사용량·필요 예산을 확인한 별도 명시 CAS로만 한다. used/Unknown SQL 수정·사용 중 한도 축소·dry-run UID 채택0이다. Spark mount8389·W1 원래 mount와 옛 전체 receipt PID1 SHA 거절·원문/key/cache는 직전 기록 그대로다.
관련14전체파일 소스/별도933 설치 각각435수집/실행/통과·같은4,654 SHA·새48·합산0·전체33,564는 수집만/전수0이다. SQL66/lock/원본11/동결45/보존35DB 유지다.
다음 P1-O3/R2: 현재 자격/source/pin/공간 → 같은 원래 실제 holder/installer→Go child/live FD controller에 예약 전 guard 명시 연결·GPU/LWS/TLS/raw/headACK/current/유실·재전송·재시작/독립 증거·기존 비영 원자 정산/다중노드 → 동일P2/P3/RC·최종 전수다. 완료 quota/설치/FIRST/mount/입력 준비를 반복하지 않는다. 첫 배포판 미완료·physical_backing_verified=false다.

## v0.829 후속 이력 — Spark 현 boot mount 보존·옛 receipt/원래 owner와 구분

[설치·복구 경계·실패·다음](../../design/operating-actual-first-inputs.md) · [검증](../../evidence/operating-actual-first-inputs-2026-10-31.json).
Spark 현 boot의 고정 boot UUID 경로를 공식 v3로1회 설치했다. mount8389/device1048716/private inode52339964/root0700·install/check exit0·임시2UID 조건부 정리 뒤 원래 helper readback 완료다. 과거 경로는 보존·같은 boot 재설치/채택/자동 unmount0이다.
W1 원래 mount4635/private170930924는 그대로다. 과거 전체 receipt verify는 현재 PID1 SHA가 달라 거절됐고 고쳐 쓰지 않았다. 원래 mount metadata와 현재 FIRST PID1을 따로 대조한 것만 수용한다. kernel 객체/닫힌 FD·물리 반환 권위가 아니다.
관련34전체파일 소스/별도933 설치 각각1,113통과·전체33,516는 수집만/전수0·새19다. 원문/source/key/SQL66/lock/원본11/동결45/보존35DB 유지·실제 native/GPU/정산 미시도다.
다음 P1-O3/R2는 원래 holder/NRI/publisher 최소6동시 Pod 대 현재 system quota2의 실제 자원/peak·승인 영향·최소 bounded 예산/현재 CAS/dry-run capacity → 같은 원래 FD의 사용자 실행/관측/정산·다중노드 → 동일P2/P3/RC·최종 전수다. 완료 설치/FIRST/mount/입력 연결을 반복하지 않는다.

## v0.829 후속 이력 — 양 노드933/원문 보존·정확한 미사용2코드 사본만 정리

[실제 설치·정리·복구 경계·다음](../../design/operating-final-pair-install-actual.md) · [검증](../../evidence/operating-final-pair-install-actual-2026-10-31.json).
이번에는 workstation1을 직전 Spark와 같은933/ceaac로 최초 설치·FIRST 준비했다. 제품/operator/TEST 소스·SQL·lock·공급물 변경/재빌드0이다.
현재 process/설정 소비자 참조0·빈 runtime 상태와 동일 원본 capsule을 확인한 자기 code-only 사본41b/bd4 두 개만 원래 inode/NOREPLACE/fd-relative 정리하고, 남은 자기 uv-cache 한 곳만 공식 offline uv로 정리했다. 원본 capsule·이미지/cache·키/journal·source·DB는 보존했다.
새 설치1회 exit0·45입력/933파일/CLI27·남은34 manifest·공식 layout29/root1/seed2/CNI6·독립 새8파일/source 이력83파일/현재 caller/PID1/kubelet/RuntimeClass를 검증했다. SYS_CHROOT1cap·자기 임시4UID 정리·기존 pilot/worker/quota 유지다.
현재 설치 후 실행 공간 계획도 들어가며5% floor/512MiB/남은operator allowance를 유지했다. 예약/미래 admission 보장은 아니다. 첫 Go daemon/native/GPU 시도는 미소비다.
이번 local 파일동작 fixture5실행/5통과·제품pytest/전체수집·전수/Go0이다. 직전 동일코드913/별도913·33,497 collect-only는 이력·미가산이다. SQL66/lock/원본11/동결45·직전615 전체참조·보존35DB 경계 유지다.

다음 P1-O3/R2: 완료 설치/FIRST를 반복하지 말고 완전 actual template·독립 compute/member LWS/TLS/Pod recipe/같은 store 설정 → 현재 실행 자격/source/pin/공간 → 같은 원래 installer/Go child/live FD의 실제 startup/GPU/LWS/TLS·raw/headACK/current·유실/재전송/재시작·기존 원자정산/지원 다중노드 → 동일P2/P3/RC·최종 전수다.
파일 부재·fixture·CLI·빈 root·ACK를 allocation/fence/물리 반환 권위로 올리지 않는다. 첫 배포판 미완료·physical_backing_verified=false다.

## v0.829 후속 이력 — Spark933 실제 경로 검증·원래 실패/캐시 보존

[설계·실패·경계·다음](../../design/operating-first-store-config.md) · [검증](../../evidence/operating-first-store-config-2026-10-31.json).
첫 native frame과 원래 daemon이 같은 명시적 image_store 파생 설정을 사용하도록 수정했다. Pod recipe의 독립 root/pin은 검사만 하며 바꿔 맞추지 않는다. 제품933/ceaac·중앙 회계·SQL·lock 불변이다.
관련27전체파일은 소스/별도 기존933 설치 환경에서 각각 **913수집/913실행/913통과**·같은4,645 SHA·합산0이다. 전체 **33,497는 수집만/전수0**·신규22와 Run 경계1경우 추가·기존1 ID만 두 경우로 분리했다.
Spark 새933 설치를1회 수행한 뒤 wrapper의33자리 경로 오류를 확인했다. 재설치 없이 실제 manifest32자리 경로의45입력/933파일/CLI27·기존49 manifest/cache 보존을 독립 검증했다. 원래 실패 응답을 성공으로 바꾸거나 native owner로 채택하지 않았다.
같은 Spark933의 공식 FIRST layout29/빈 root1/seed2/CNI6 최초 준비·별도45입력/새8파일/source 이력84파일·현재 caller/PID1/kubelet/RuntimeClass를 검증했다. SYS_CHROOT1cap·정확한 새prefix만RW·자기 임시 총4UID 정리·첫 Go daemon/native/GPU 시도는 미소비다.
초기 두 환경 각912실행/906통과/6실패는 TEST 이미지 객체/child pytest 경로 누락으로 분리 보존·최종 미가산이다. Ruff/format5·scoped mypy2 통과·새 build/Go 시험0·SQL66/원본11/동결45/보존35DB 경계 유지다.

다음 P1-O3/R2: 완전 actual template·현재 자격/source/pin/공간 → 같은 원래 installer/Go child/live FD의 실제 startup/GPU/LWS/TLS·raw/headACK/current·유실/재전송/재시작·기존 원자정산/지원 다중노드 → 동일P2/P3/RC·최종 전수다.
workstation1은 마지막 측정에서 새 설치와 active 포함 계획보다 약532.5MB 부족·이번 삭제0이다. 완료한 설치/캐시를 무조건 반복하거나 floor/30초/60초·Unknown 경계를 완화하지 않는다. 실제 GPU/LWS/정산 및 첫 배포판 미완료·physical_backing_verified=false다.

## v0.829 후속 이력 — 새933/ceaac offline 보존·기존 host/FIRST/cache 불변

[계약·실패·시험·다음](../../design/operating-pod-native-mounts.md) · [검증](../../evidence/operating-pod-native-mounts-2026-10-31.json).
공급물은 backup의 .local/release-pod-mounts-ceaac8780d3a에 보존했다. 새 노드 설치는0이다. 결함 소스 중간8묶음은 미집계·TEST catch가 SIGINT를 삼킨1개는 원래 PID 확인 후 종료/그 새 TMP PG만 정상 중지·파일 보존이다. 기존35DB·Unknown/Credit·source·host 권한은 변경하지 않았다. /tmp 전체 삭제나 닫은 native probe 재채택은 하지 않는다.
관련63전체파일과 별도 새933/ceaac offline 설치본이 각각2,514수집/실행/통과·합산0·같은4,642 SHA·신규39다. 전체33,474는 수집만/전수0·직전33,435 ID 유지다.
고정7wheel/31의존성·paired6·v6 capsule각45입력/공개9공급물·audit329/직전107 전체참조·SQL66/lock/원본11/동결45·보존35DB 경계를 유지했다.
실제 현재 cluster/node/helper/boot/권한은 metadata로 확인했다. 이번 host 설치·native/GPU/LWS/TLS/정산0·첫 배포판 미완료·physical_backing_verified=false다.

다음 P1-O3/R2: 완전 actual template에 독립 compute·member LWS/TLS·Pod recipe를 연결하고 필요한 최종 공급/현재 공간·권한·source/pin을 확인한다. 같은 원래 installer/Go child/live FD의 실제 startup/GPU/LWS/TLS·raw/headACK/current·유실/재전송/재시작·기존 원자정산/지원 다중노드 → 동일P2/P3/RC·최종 전수다. 완료 준비를 무조건 반복하거나 가짜 Group/FD·Unknown 강제 해제로 우회하지 않는다.

## v0.829 후속 이력 — 기존932/a1c·FIRST/cache 보존, 실제 공개 입력만 읽기

[구현·시험·실제/로컬 경계·다음](../../design/operating-native-compute-mounts.md) · [검증](../../evidence/operating-native-compute-mounts-2026-10-31.json).
같은 helper/boot/권한에서 CDI/runtime 공개 구조와 ELF각5개만 읽었다. dependency 설치·driver/host/RBAC/source/DB/service/GPU 변경0이다. 원래 stdin carrier로 URL414만 보정했다. 제품 package/paired/capsule/기존 FIRST·cache 재작성0이다.
관련13전체파일과 별도 기존932/a1c 설치 환경이 각각636수집/실행/통과·합산0·같은4,638 SHA·신규48이다. 전체33,435는 수집만/전수0·기존33,387 ID 유지다. audit107·직전232 전체참조/SQL66/lock/원본11/동결45·보존35DB 유지다.
제품932/a1c 불변·새 build/host 설치0·operator 코드는 저장소에서 검증했다.
다음 P1-O3/R2는 실제 Pod scratch/hosts/종료 로그의 native 연결이다. 기존 current graph·OriginalTerminationMount의 원래 FD를 재사용하고 일반 writable source 허용으로 우회하지 않는다. 완전 actual template·현재 라이브러리/source/권한·필요한 공급 → 같은 원래 installer/Go child/live FD의 실제 startup/GPU/LWS/TLS·raw/headACK/current·유실/재전송/재시작·기존 원자정산/다중노드 → 동일P2/P3/RC·최종 전수다. 첫 배포판 미완료·physical_backing_verified=false다.

## v0.829 후속 이력 — 새932/a1c offline 보존·실제 host 미설치

[현재 구현·복구·수용 경계](../../design/operating-member-program-fields.md) · [검증](../../evidence/operating-member-program-fields-2026-10-31.json).
새932/a1c 공급물7wheel/31의존성·paired native6·capsule각45입력·공개9artifact는 backup 보존·키/자격/DB 자료0이다. 예비560a/4ca와 중단 로그도 보존하되 최종/실제 설치로 세지 않는다.
이 작업의 실제 클러스터 동작은 LWS Deployment 버전metadata GET1뿐이다. 기존6bf FIRST/930cache/source/epoch·원래DB/worker·Unknown은 변경하지 않았다. 시험 종료 확인 뒤 자기TMP PG6만 fast stop·데이터/로그 보존·최종잔여0이다.
관련55전체파일과 별도 새932/a1c offline 설치가 각각2,186수집/실행/통과·합산0·같은4,634 SHA·신규60·전체33,387은 수집만/전수0이다. audit232·직전178/SQL66/lock/원본11/동결45·보존35DB 유지다.
새 공급물은 로컬 검증만 완료·host 설치/실제 workload/GPU/정산0이다. 완료한 기존 공급/캐시/FIRST 준비를 진단용으로 반복하지 않는다.
다음 P1-O3/R2는 독립 native base/driver mount 정책을 포함한 완전 actual template → 필요한 최종 공급/현재 권한·source·pin·공간 → 같은 원래 installer/Go child/live FD의 실제 startup/GPU/LWS/TLS·원문/headACK/current/유실·재전송·재시작/기존 원자정산·다중노드 → 동일P2/P3/RC·최종 전수다. 첫 배포판 미완료·physical_backing_verified=false다.

## v0.829 후속 이력 — 기존6bf 보존·첫 image 선택 보정·실제 환경 조회

[현재 구현·복구·다음](../../design/operating-first-image-selection.md) · [검증](../../evidence/operating-first-image-selection-2026-10-31.json).
양 노드 원래6bf prefix/manifest·FIRST layout29/root/seed2/CNI6·930cache·source/epoch·기존 DB/worker 유지다. 제품 package/SQL/lock 변경·재빌드/재설치/준비 반복0이다.
실제 원래 환경·각3participant·RKE2 runc/Pod root/archive pin과 새 pure helper의 설치package 호환성만 확인했다. 자기 cgroup view 복원/FD 종료·native lifetime/daemon/GPU 계산/reset/LWS/정산0이다.
관련79전체파일과 별도931/6bf offline 설치가 각각2,904수집/실행/통과·합산0·같은4,630 SHA·신규32·전체33,327은 수집만/전수0이다. audit178·직전187/111/188·SQL66/lock/원본11/동결45·보존35DB 유지다.
full frame에는 명시적 application_image archive/ref/architecture가 필수·누락은 첫 쓰기 전에 거절한다. metadata-only packet 호환은 full startup 승인이나 image 권위가 아니다.
부분 로그/실패·의도적8묶음 중단 이력은 보존했다. 원래 시험PID 종료를 확인하고 정확한 자기 /tmp PG4개만 fast stop·데이터는 보존·보존35DB 접근0이다. 최종 새8묶음의 TMP PG잔여0이다.
공식 user-spec 자기 gateway tmpfs 자격 파일은 정리·bytes 출력/커밋0이다. 조회 FD나 정리 사실을 GPU 반환·토큰 철회·native 권위로 채택하지 않는다.
다음은 기존 compiler/agent TLS/member/env/mount 연결 보정과 실패/경쟁/재시작 → effect-time 현재 자격/source/policy/NRI/pin/공간 재검사·원래 Go child/FD의 실제 startup/GPU/기존정산·다중노드 → 동일P2/P3/RC다. 30초/60초·Unknown 보존·첫 배포판 미완료 유지다.

## v0.829 후속 이력 — 새6bf FIRST 준비 보존·실제 executor의 직접 API 확인

[현재 준비·권한·복구·다음](../../design/operating-first-runtime-inputs-actual.md) · [검증](../../evidence/operating-first-runtime-inputs-actual-2026-10-31.json).
양 노드 기존6bf prefix/manifest는 유지·공식 layout29/native-runc root/독립 journal seed2/CNI6파일 최초 준비 완료다. 별도 RO helper의45artifact/새8파일·source83/84 해시 검증·기존source키/epoch 유지다.
첫 Go daemon 시도는 여전히 미소비·실제 native lifetime FD 없음·완전 operating-v4 template 미완료다. layout/키/CNI는 재발행/삭제하지 말고 원래 pin/intent를 재검사·부분 결과도 보존한다.
다음 실제 installer frame은 같은 원래 creator/Go child/FD를 유지해야 한다. 닫은 진단 probe·이전18c FD/키를 새 실행 권위로 채택하지 않는다.
임시 Pod2/deny-all 정책2는 원래4UID 정리·부재 확인·SYS_CHROOT1cap/hostPID=false/hostrootRO/새prefix만RW·기존quota 유지였다. CNI실행/서비스/노드/driver/GPU/DB/Unknown/RBAC 변경0이다.
관리 proxy의 --as 리뷰는 실제관리 subject였으므로 실행 계정 증거에서 제외했다. 기존 agent-execution600초 token으로 직접 Kubernetes service TLS/실제 SSR·허용8/거절14/UID5가 최종 통과·추가 권한 필요 없음이다.
TokenRequest2회·첫 wrapper 실패/자기 tmpfs 정리/최종v2 통과·만료시각을 private 영수증에 보존했다. bytes는 메모리/stdin·자기 gateway tmpfs에만 전달·파일 정리를 토큰 철회라고 하지 않는다. 실제 frame은 자기 자격/현재 권한을 재검사한다.
파일 준비는 기존operator128MiB에서 한 번 차감·5%floor/512MiB 유지·AMD available29,669,576,704B/남은계획29,590,753,690B·Spark3,624,287,797,248B/221,961,461,965B·예약0이다.
원래 source/운영 session·930 cache/원본 이미지·bd4/18c/기존설치·central/gateway/worker/DB 보존·관련/별도설치 각각258통과·이번 전체/Go0다.
audit187 SHAb4660ef451236d71d79d0863534e4c459f981dd71b5c63c6048cb5716775f499·직전111·188/SQL66/lock/원본11/동결45 재검증·보존35DB 미접촉이다.
다음은 완전 template·실제 LWS/원래 FD/native active/전체 startup·실패 원복 → 같은 실제GPU/raw/기존정산·다중노드 → 동일P2/P3/RC·최종 전수다. 30초/60초·Unknown 보존·첫 배포판 미완료 유지다.

## v0.829 후속 이력 — 양 노드6bf 보존·자기 ac45 후보만 retirement·실행 공간 확보

[현재 설치·복구 계약·실제 경계](../../design/operating-viewless-install-actual.md) · [검증](../../evidence/operating-viewless-install-actual-2026-10-31.json).
양 노드 `/var/lib/gpu-platform/runtime-pilot-6bf3564ec55daf7713cfc13298860d2d`의45입력/931payload/CLI27을 설치·재검증했다. 설치 Python/shim의2이미지 full cache 검사는 통과·설정/원래 committed inode/archive pin·두 cache DB/root metadata 보존이다.
AMD manifest SHA8fd15f94d21e4e0a107bb5134fc66339be12af89901e8947448c25339813fb85·ARM5a1807bfc022b69aa482e3d8f4a7456a9042219bd6b3d8af05623cc2a5cec60b다.
첫 runtime layout/키/daemon 시도는 아직 소비하지 않았다. 진단용으로 기동했다 닫고 그 probe를 실제 Group에 채택하지 않는다. 다음 실제 경로에서 같은 원래 프로세스/FD를 유지해야 한다.
대체된 자기 미기동 ac45 후보1개만 원래 pin/manifest·상태/키 없음·empty tmp·파일/참조를 다시 확인하고 NOREPLACE rename/fd-relative 정리했다. 다른35개 기존 설치·ARM48·현재6bf·930/cbf cache·bd4/18c·중앙/pilot/DB/Unknown은 보존했다.
ac45 원본 capsule은 `.local/release-image-store-offline-ac45d4910a75/amd64-inputs.tar`에 보존·내부 manifest SHA는 원래 설치c2fd62aa501f809f03e92bf3fbe67d523f09d5d9c095223171c7ce5f8c8e2658와 같다. 복구는 offline 새 설치/pin 검증이며 옛 live 권위 재채택이 아니다.
검증된 다운로드 cache8곳 중 필요한7곳만 공식 uv로 비웠다. 원본 image/wheelhouse/설치 파일·키/journal·DB는 미삭제·과거27 재실행0이다. cache는 보존 wheelhouse에서 재생성 가능하다.
최종AMD available29,759,234,048B 대 active/floor/headroom 계획29,678,870,938B·Spark도 현재 들어간다. 5%floor·512MiB·operator128MiB·30초/60초 유지·예약/미래 보장0·새 효과 전 재검사한다.
설치/파일정리 자기 Pod3·정책3은 원래6UID로 정리·부재 확인했다. driver/노드/서비스·RBAC/quota·source/키·중앙 DB/Unknown/GPU 변경0이며 종료를 물리 반환으로 보지 않는다.
제품/TEST 수정·이번pytest0·local파일 fixture5통과·직전 같은 코드2,731/별도2,731·Go334/137·전체33,295수집만은 이력이다.
audit111 SHA00a134cedc7c05f767d5c6a15050d9bd37c79bd5986dcbcd2e81caf329a98983·직전188·SQL66/lock/원본11/동결45·보존35DB 유지다. 다음은 첫 실제 operating-v4/LWS·원래 Go FD/native active/전체 startup → 실제GPU/raw/기존정산·다중노드 → 동일P2/P3/RC·최종 전수다. 첫 배포판 미완료다.

## v0.829 후속 이력 — View 보존한 ReadOnly 검사·새 공급물 보관

[현재 복구 계약·실제 경계](../../design/operating-viewless-cache.md) · [검증](../../evidence/operating-viewless-cache-2026-10-31.json).
새931/6bf 공개9artifact/manifest는 `.local/release-image-store-offline-6bf3564ec55d/`에 있다. 제품 SHA는6bf3564ec55daf7713cfc13298860d2de80d4666a5d72e66bfd59978400f3a53·새 host prefix 설치는 아직0이다.
기존930/cbf cache·bd4/18c·AMD ac45·중앙41b/gateway fa365/worker/source/DB는 보존한다. 새 paired shim의 실제 두 노드 RAM inventory만 수행했고 새 Kubernetes 리소스/host 파일/권한/서비스/GPU 변경0이다.
각 기존 View2는 보존·미채택·미삭제·GC0이다. canonical key/기존 committed parent/자체 rootfs 부재 등은 읽기 전용 캐시 분류일 뿐 원래 요청/ACK·GPU 반환 권위가 아니다.
완료 cache check/recover는 이제 ReadOnly다. 첫 seed의 ACK 유실·partial/비기한 lease는 기존대로 보존하며 timeout/SQL로 해제하지 않는다. cache ACK와 관측 source headACK는 다르다.
초기 전송 driver 문법/timeout은 성공으로 세지 않았다. 로컬 compile 검증·원래 코드 SHA의 잔여 프로세스0·현재 UID/boot/권한을 대조하고 수정된 새 읽기 전용 질의만 수용했다.
실제 두 DB SHA/root 주요 metadata·AMD35+ac45/ARM48 manifest와 pilot은 전후 같다. 실제 native active/GPU/LWS/정산·물리 반환은 미수용이다.
다음 큰 쓰기 전 현재 available·5% floor와 전체 계획을 다시 대조한다. AMD active 포함 공간 부족은 남았고 이번 cache/download 정리·설치/원문 삭제는0이다.
관련/별도 설치 각각2,731통과·Go334/137·전체33,295수집만·audit188 SHA765002c66d637c691e46e3a957329654c01edb5d4e95dc2e1b992bef820bcae0·직전92/276/95/174·SQL66/lock/원본11/동결45·보존35DB 유지다.
다음은 필요한 실제 설치/설치본 store 연결·원래 Go FD/store/native active/전체 startup → 실제GPU/LWS/raw/기존정산·다중노드 → 동일P2/P3/RC·최종 고정 전수다. 첫 배포판은 미완료다.

## v0.829 후속 이력 — AMD 새 설치본 보존·View2 미채택·자기 임시2UID 정리

[실제 상태·실패·복구 경계](../../design/operating-image-store-actual-rejection.md) · [검증](../../evidence/operating-image-store-actual-rejection-2026-10-31.json).
AMD의 새ac45 prefix/931·45입력·CLI27을 보존한다. Spark에는 새ac45가 없다. 기존930/cbf/bd4/18c·중앙41b/gateway fa365/worker/source/DB는 유지다.
기존store 연결은1회 거절·재발행0이다. logical Committed2/native Committed2+View2를 ReadOnly로 확인했지만 원래 key/ACK/parent 귀속 없이 채택·GC·삭제하지 않는다.
container/lease0·metadata Remove·API 객체 부재를 native 정리나 GPU 반환으로 해석하지 않는다. 캐시와 실제 실행 권위의 복구 조건은 구분한다.
자기 Pod e277caf6-28ad-4544-9ac8-706855e2c0ef/정책 d3f2fe76-d75f-4e41-b60c-1e6d0a377a98는 원래 UID 조건으로 정리·부재 확인했다.
최종AMD35/ARM48 옛 manifest·AMD931·node/helper/boot/pilot 재대조·현재 AMD active 포함 계획526.6MB 부족·cache 정리0이다.
다음은 producer View 수명·응답 유실/경쟁/재시작/기존 잔존 항목의 명시적 복구 보정이다. 새 공급/큰 복사 전 공간을 다시 검사하며 Unknown은 SQL/timeout으로 해제하지 않는다.
audit92·직전276 SHA·SQL66/lock/원본11/동결45·보존35DB 유지·실제 store/Go daemon/GPU/정산과 첫 배포판 미완료다.

## v0.829 후속 이력 — 새 명시적 store 공급물 보존·기존 노드와 cache 미변경

[계약·복구 경계·다음](../../design/operating-explicit-image-store.md) · [검증](../../evidence/operating-explicit-image-store-2026-10-31.json).
새931/ac45 공개9artifact/manifest는 `.local/release-image-store-offline-ac45d4910a75/`에 보존했다. 예정ac45 prefix는 실제 노드에 아직 없다.
기존bd4 설치·930/cbf cache·18c·중앙41b/gateway fa365/worker/source/DB 유지·실제 두 노드 UID/boot·old store pin/manifest를 읽기 전용 재확인했다.
AMD의 향후 active 포함 계획은 약196.7MB 부족·cache7곳 regular 약589.7MB는 조회만/삭제0이다. 기존27 정리를 재실행하거나 원본/설치를 무조건 삭제하지 않는다.
store 선택은 기존 S1 불변 header에 묶는다. lock/helper 시도·응답 불명확은 재발행/다른 store 채택하지 않고 원래 상태·FD를 보존한다.
root pin/flock·metadata inventory는 native/물리 반환 권위가 아니다. stop/known-terminal close는 원래 owned 객체로 처리하고 Unknown은 SQL/timeout으로 해제하지 않는다.
다음 effect 전에 환경/범위·공간을 다시 확인한다. 실제 Go FD/store·전체 startup/GPU/LWS/정산과 첫 배포판은 미완료다.
audit276·직전95/174 SHA·SQL66/lock/원본11/동결45·보존35DB 경계 유지다. 아래 실제bd4 설치 수용은 이력이며 ac45 수용으로 읽지 않는다.

## v0.829 후속 이력 — 새931 양 노드 보존·자기 임시4UID 정리

[현재 설치·복구 경계·다음](../../design/operating-pre-reserve-install-actual.md) · [검증](../../evidence/operating-pre-reserve-install-actual-2026-10-31.json).
`/var/lib/gpu-platform/runtime-pilot-bd4e70b77a63112cbad41de97dcda2ec`에 같은931/각45입력/CLI27을 양 노드 보존한다.
옛 manifest AMD34/ARM47·930 cold cache·18c·중앙41b/gateway fa365/worker/source/DB는 유지했다. 설치/검사 명령을 자동 재실행하지 않는다.
순차 설치Pod2/정책2는 자기 UID 조건으로 정리·부재 확인했다. image-only probe는 같은child/pidfd32회 current 후 자기 종료를 확인했고 다음 Group에 채택하지 않는다.
GPU/native owner·물리 반환·fence/정산 권위는 얻지 않았다. 새 cache/GPU/서비스/권한/Unknown 변경0·SQL66/lock/원본11/동결45·보존35DB 유지다.
공개9artifact와 audit95참조는 backup 보존이다. 다음 effect 전 현재 총량/여유와930 cache/931 실행 계약을 다시 대조·큰 base를 무조건 중복 작성하지 않는다.
전체 startup/GPU/LWS/정산·첫 배포판은 미완료다. 아래 로컬 미설치 표시는 과거 이력이다.

## v0.829 후속 이력 — 새931 로컬 공급물·원래 child의 불명확 상태 보존

[준비/복구 계약·시험·미완료](../../design/operating-pre-reserve-original-images.md) · [검증](../../evidence/operating-pre-reserve-original-images-2026-10-31.json).
새931/bd4e70b7 공개9artifact/manifest1개는 `.local/release-pre-reserve-images-bd4e70b77a63/`에 보존했다. 자격/키/DB dump는 없다.
양 capsule각45입력·7wheel/31의존성·native6/931 closure 검증·별도 설치1,569통과다. 예정bd4 prefix는 실제 노드에 아직 없다.
실제 양 helper hostPID/자기proc PID·node/helper UID/boot·old manifest/vendor archive identity·설치만의 여유를 읽기 전용 확인했다.
기존930/cbf cache·18c·중앙41b/gateway fa365/worker/source/DB 유지·새 host 쓰기/RBAC/서비스/GPU0·옛 다운로드 cache 정리 반복0이다.
준비/descriptor ACK 유실은 원래 child/state/FD를 보존하며 재발행하지 않는다. 준비 중 HUP는 자기 원래 pidfd의 image-only child만 중지한다.
run 시도 뒤에는 임의 image-only 종료/폐기 대신 기존 manager/Owned 경로를 따른다. timeout/프로세스 종료를 GPU 물리 반환으로 보지 않는다.
probe child를 닫았다면 다음 실제 Group에 채택하지 않는다. 새 Group은 실제로 보존한 같은 준비 child를 사용해야 한다.
private audit174·이전128/163 SHA·SQL66/lock/원본11/동결45 유지·보존35DB 미접촉이다. 무조건 prefix/원문/cache 삭제나 Unknown SQL 해제는 없다.
다음 공급 전 공간을 다시 검사하고 완료 cold cache를 안전 보존/재사용한다. 큰 base 중복 복사·시작 제한 연장으로 우회하지 않는다.
아래930 설치·27cache 정리 기록은 완료 이력이며 재실행 지시가 아니다. 전체 startup/GPU/LWS/정산·첫 배포판은 미완료다.

## v0.829 후속 이력 — 새930 설치/cache 보존과 UID 정리 완료

[현재 설치·보존·복구 계약](../../design/operating-native-cache-actual.md) · [검증](../../evidence/operating-native-cache-actual-2026-10-31.json).
양 노드 새 prefix `/var/lib/gpu-platform/runtime-pilot-cbf579f8ba4fe8bfe5d614d05907b328`에 45입력/930payload/CLI27과 vendor+pause cache를 보존한다.
옛18c 설치·중앙41b/gateway fa365·worker·source/DB는 유지했다. 캐시 검증은 GPU/정산·살아 있는 owner 복구 권위가 아니다.
설치 Pod/NetworkPolicy 총4UID는 조건부 정리·부재 확인했다. 완료 명령을 재생성/재실행하지 않는다.
공개 8artifact/2manifest와 private 증거는 backup에 보존했다. `/tmp`에만 의존하지 않는다. 전달물에는 자격/키/DB dump가 없다.
AMD 원본과 무관한 옛 uv 다운로드 cache 27개만 공식 명령으로 비웠다. 보존 wheelhouse로 재생성 가능하며 원본·키·journal은 삭제하지 않았다.
실제 kubelet 5% floor·향후 active 사본/512MiB/128MiB를 포함한 계획이 마지막 조회에서 들어갔다. 다음 효과 전 available을 다시 확인한다.
공간/권한/종료를 추정하지 말고 원래 manifest·archive identity·공식 `check`/`recover` 계약을 확인한다. 자동 prefix 삭제나 Unknown 해제는 하지 않는다.
제품/script/TEST 변경·이번 pytest/새 PostgreSQL0·보존35DB 미접촉·SQL001..066/lock/원본11/동결45 유지다.
다음은 reserve 전 같은 child의 준비 연결·실패/경쟁/재시작 시험이며, 아래915/권한 대기 항목은 과거 이력이다.

## v0.829 후속 이력 — 복구915/8863 offline 공급 / 설치339·Go117 통과

[고정 공급물·시험·실패 이력](../../design/settled-recovery-offline-cohort.md) · [검증](../../evidence/settled-recovery-offline-cohort-2026-10-30.json). 최신 `7eee0867`의915파일을 wheel7/native6·양 아키텍처 V6·별도 설치자3모듈로 고정했다. 이전914 대비 agent wheel/runtime.toml 2artifact만 달라지고 native6 ELF는 실제 재빌드 뒤 모두 이전 bytes와 같았다. 공개 전달8파일은 backup에 보존했다. 실제 host 설치·Root/GPU/정산 수용은 아니다.

설치된 제품의 관련12전체파일 **고유339수집/339실행/339통과**·실패/오류/skip0·경고15·제품 src bridge0·새PG 종료다. TEST 공유 라이브러리3개 누락의42오류를 보존하고 중앙7전체파일181개를 재시험했으며 중복139를 제외했다. 같은4479 소스·단일 TEST 도구 cohort 아님·Go최상위117통과·byte staging16사례·감사197참조다. 이번 전체 수집/실행0·이전32,240은 collect-only·제품/script/TEST 변경0·SQL64/lock/원본11/동결45 유지·보존35DB접근0이다.

새 `/tmp` 자료2,106,712,064byte·예산4GiB·루트 guard10GiB·여유 약1.5TB/backup547GB다. 추가 삭제/이동0·옛/tmp 원문/자격 복구0이며 큰 입력/로그/감사와 공개 전달8파일은 backup0700에 보존한다.

현재 정적 인증/TLS·기존 두 노드 UID/boot/Ready/helper metadata·RBAC는 재확인했다. privileged host 조회는 이전 자동 검토 거절로 미실행·구체 읽기 범위 응답 대기·재시도/우회0이며 더 높은 kubeconfig 요청이 아니다. **다음 필수:** 그 범위 해결 뒤 동일915의 실제 Root/IO·컨테이너/host 복구와 선언한 같은 실제 실행의 적격 P1/비영 GPU·LWS/지원 다중노드 정산 → 동일P2/P3/RC·최종 전체 회귀다. 과거 Unknown 전체 해제를 새 완료 조건으로 삼지 않고 원래 권위 없는 claim은 보존한다. 완료 공급/metadata/관리 이동을 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 정산 완료 orphan 메타데이터 회수 / 관련339 통과

[계약·실패·증거 수준](../../design/settled-orphan-metadata-retirement.md) · [검증](../../evidence/settled-orphan-metadata-retirement-2026-10-29.json). 기존 원래 claim intent/result가 모두 완료된 경우에만 같은 Owned lease/current/CAS·fresh 중앙 정산 읽기·단회 close/내구 ACK를 재사용한다. 새 claim/회계기·Unknown/Credit/slot 해제는 없다. schema 관측 숫자 변화의 불필요한 거절도 재현·보정했다.

최종 같은4477 SHA·관련12전체파일 **339수집/339실행/339통과(신규40)**·중복/실패/오류/skip0·경고15·새/tmp PG 종료·감사180참조다. **전체32,240은 수집만·전체 실행0**이며 진단383은 가산하지 않는다. 개발915/8863a200은 미공급·기존 TEST/SQL64/lock/원본11/동결45 유지·보존35DB접근0이다. 실제 자기 CPU/SCM/서명 이력·기존 API/새PG와 TEST Root/GPU/graph/중앙 승인 양성을 구분한다.

루트 여유 약1.5TB·backup 약547GB다. 로그/수집/JUnit/runner/감사는 backup0700에 보존했다. 추가 삭제/이동0이며 옛 `/tmp` 원문/자격·FD/SQLite를 복구했다고 표시하지 않는다.

**다음 필수:** 진행 중/불확실 원래 claim은 기존 CAS·적격 allocation/end/fence로만 복구하고, 실제 Root CLI/IO·컨테이너/host 복구와 필요한 동일 cohort 검증 → 같은P1 비영GPU/LWS/지원 다중노드 정산 → 동일P2/P3/RC·최종 전체 회귀를 수행한다. 이전 privileged host 조회의 자동 검토 거절은 미해결·이번 재시도/우회0이며 높은 kubeconfig 부족 판정이 아니다. 완료 metadata 정리/같은 설치·관리 이동을 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — /tmp 소실 뒤 최신914 공급·설치 코드 수용

[복원 입력·증거 수준·다음 단계](../../design/orphan-recovery-offline-cohort.md) · [검증](../../evidence/orphan-recovery-offline-cohort-2026-10-29.json). 큰 빌드/cache/로그와 공개 전달8파일을 backup의 새0700 경로에 보존했다. 새 `/tmp`의 공개 capsule/TEST fixture만 사용·등록 자료2,023,059,456byte·root guard10GiB/임시 예산4GiB 미만·추가 삭제/이동0이다. 고정 공개 Go152와 보존 capsule의 공개 ARM 입력만 복원했으며, 삭제된 역사적 원문/자격·FD/SQLite를 재구성하지 않았다.

최신914·wheel7/native6·양 V6 각45+manifest·별도 설치자3모듈을 고정했다. 설치 제품 관련3파일93수집/실행/통과·Go최상위117통과·byte staging16사례·감사244참조·동일4473전후 SHA다. 새PG/보존35DB접근/전체 회귀0·제품/script/TEST·SQL64/lock/원본11/동결45 유지다. 기존 자격 TLS/metadata/RBAC 조회만 수행했고 privileged host 조회는 자동 검토가 실행 전에 거절해 구체 범위 응답 대기·우회0이다. 다음은 같은914 실제 Root/IO·컨테이너/host 복구·기존 할당 claim/CAS/적격 P1→동일P2/P3/RC·최종 전수이며 새 GPU reset/관리 이동은 없다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 미할당 orphan 사본 회수 / 관련485 통과

[계약·복구·실패 경계](../../design/unissued-orphan-metadata-retirement.md) · [검증](../../evidence/unissued-orphan-metadata-retirement-2026-10-29.json). 기존 전체 Owned 정리·현재 권한·S1/native CAS에 미할당 원래 사본의 명시 회수를 연결했다. 원래 owner/anchor pidfd·cgroup end와 서명 이력을 확인하고, 내구 metadata/ACK 유실·fsync 실패 뒤 같은 보관자 마무리를 처리한다. 정상 cgroup unlink가 사본 close를 막던 pin 결함도 보정했다. 할당 시도/Unknown은 보존하고 물리 반환·fence·정산 권한을 만들지 않는다.

관련17파일 **고유485수집/485실행/485통과(신규50)**·491검증 실행/6중복 제외·각4471/4473전후 동일·내구 경로49전체·추가 reader7 재시험·keeper 타입 주석 AST 동일·단일 전체 소스 cohort 아님·새/tmp PG pidfile0·감사177참조다. **전체32,200는 수집만/전체 실행0**·개발914/87d4182c 미공급·실제Root/GPU/클러스터 수용0·보존35DB접근0이다. 자기 user cgroup의 실제 unlink/close와 TEST Root 소유권을 구분하며 보존 자료/SQL64/lock/원본11/동결45를 유지했다.

**다음 필수 개발·시험:** 실제 Root CLI/진행 중 IO·컨테이너/host 복구와 기존 claim/CAS에 연결한 할당 사본 회수·적격 실제 allocation/end/fence → 같은P1 비영GPU/LWS/지원 다중노드 정산 → 동일P2/P3/고정RC·최종 전체 회귀다. 완료한 미할당 회수/앱 정리/SELF·설치·Rancher 이동이나 선택 기능을 반복하지 않으며 첫 배포판 미완료다.


## v0.829 후속 이력 — 새 SELF의 공식 앱 정리·현재 자격 확인

[공식 입력/순서·실패/잔여](../../design/orphan-owned-control.md) · [검증](../../evidence/orphan-owned-control-2026-10-29.json). 원래 private recovery 선언에 keeper receipt/승인 record SHA와 명시적 `current-self`를 넣고 기존 cleanup을 호출한다. 원래 actor/FD를 채택하거나 입력을 고치지 않는다. writer가 살아 있으면 원래 flock이 거절하고, 필요한 creator 중지는 기존 signed S1/unit/JobRemoved 절차로만 수행한다. 앱 정리 성공도 keeper pair/Unknown·Credit·slot을 자동 해제하지 않는다.

이번 증거/runner·각 source 전후·수집/JUnit·감사129참조는 backup의 `.local/regression-evidence/orphan-owned-control/`에 있다. 관련14전체파일 고유407통과·전체32,150수집/전체 실행0·새PG pidfile0이다. EOF TEST helper2줄만 보정한 차이를 기록하고 영향237 전체를 재시험했다. 추가 삭제/이동·보존35DB 접근0·옛/tmp 원문 재구성0이다.

원래 첨부 kubeconfig는 현재 정적 인증/TLS 검증으로 인증과 기존 namespace·두 노드 UID/boot·Ready 조회에 성공한다. 자격 값을 새 파일에 보관하거나 출력/커밋하지 않았다. Secret/DB/GPU·노드 mutation0이며 추가 Root/native 실행 권한은 실제 작업 전 별도로 구체 검사한다. 선택 YAML 의존성을 추가하지 않았다. 다음은 독립 metadata retirement/keeper 회수·실제 Root/IO·컨테이너/host 복구·적격 P1→동일P2/P3/RC·최종 전체 회귀다.

## v0.829 후속 이력 — 독립 보관자의 복구 조회와 영향 경계

[계약·복구 CLI·한계](../../design/original-native-fd-keeper.md) · [검증](../../evidence/original-native-fd-keeper-2026-10-29.json). 같은 원래 부모가 선기동한 keeper는 pair/자기 capability 하향 ACK 뒤 사본을 보존하고, 첫 ACK 전에 남긴 원래 private 영수증으로 부모 소실 후 metadata만 조회한다. 조회를 Root/FD 채택이나 GPU 반환·정산·새 정리 ACK로 쓰지 않는다. 원래 orphan 제어와 전체 컨테이너/host 복구는 미완료이며 Unknown·예약·Credit·slot을 해제하지 않는다.

이번 원문/실행기·소스 전후/전체 수집/JUnit·감사92참조는 backup의 `.local/regression-evidence/native-fd-keeper/`에 보존한다. 기존 고정 `native-frame-wire/run.py` SHA를 검증한 wrapper로 새 용량 guard·safe Python/Go cache·자기/tmp fixture를 재사용한다. 관련15전체파일437통과·전체32,125수집/전체 실행0·새PG pidfile0이다. 추가 삭제/이동·옛/tmp 원문/자격 복구·보존35DB 접근0이다. 실제 공급은 추가 프로세스/private 파일·Root capability 하향 영향과 현재 환경/자격/UID/boot를 먼저 대조하며 GPU reset을 반복하지 않는다.

## v0.829 후속 이력 — /tmp 전체 삭제 뒤 새 로컬 시험 환경·증거

[현재 계약](../../design/runtime-frontend-metadata-wire.md) · [새 검증](../../evidence/runtime-frontend-metadata-wire-2026-10-29.json). 사용자 정리 뒤 루트는 약1.5TiB 여유/14%였다. 기존 `/tmp/gp374…/devsafe`, `/tmp/gp313.SOURCE/go-mod`, 비공개 감사/fixture·자격 경로는 더 이상 전제로 삼지 않는다. 옛 증거 요약이 Git에 남아도 소실된 원문/credentials를 복구하거나 재대조했다고 표시하지 않는다. 보존35DB를 찾거나 시작/migrate하지 않았다.

새 시험용 interpreter는 `/usr/bin/python3.12 -m venv --copies --without-pip .local/regression-python-system`으로 만든 별도0755 사본이다. 기존 `.venv`/원본 executable 모드는 바꾸지 않았다. 그 site-packages의 `project-tests.pth`는 기존 저장소 `.venv/lib/python3.12/site-packages`를 `site.addsitedir`로 연결한다. 단순 Miniforge 사본은 `os.pidfd_open`이 없어 예비1실패였으며 제품 fallback으로 우회하지 않았다. 정상 환경에서 원래 CPU/pidfd·실제 자식/SCM·공식 start 응답 실패를 다시 재현했다.

Go는 보존 `.local/serving-v045/research/go/bin/go`를 쓰고 기존 go.mod/go.sum readonly·공개 프록시 checksum으로 모듈을 재확보했다. `GPU_PLATFORM_NATIVE_GO_MODCACHE=.local/regression-cache/go-mod`, `GPU_PLATFORM_NATIVE_GO_BUILD_CACHE=.local/gp-native-fd-go-cache.e3T0skCz/cache`, `GOTMPDIR=.local/regression-cache/go-work`의 **실제 환경 값은 절대 경로**다. 시험은 GOPROXY/GOSUMDB off·GOENV off·GOTOOLCHAIN local·GOMAXPROCS2로 수행했다.

새 실행기와 원문 증거는 `.local/regression-evidence/native-frame-wire/`에 보존한다. 해당 실행기 `run.py`를 저장소 cwd에서 phase명과 전체 TEST 파일 인자로 호출한다. phase별 runner 소스/Python 해시·전체 소스 전후·정확 수집/JUnit·stdout/stderr·새PG teardown을 기록한다. 짧은 Unix socket 경로와 새PG만 자기 무작위0700 `/tmp/gp-rg.*`를 쓰며, 새 실행 전 루트10GiB 여유·등록 fixture 누적4GiB 미만을 요구한다. 다른 `/tmp` 자료를 삭제/채택하지 않는다. 관련13전체파일421수집/실행/통과(신규32)·같은4458 SHA·새PG pidfile0·감사67참조다.

이는 로컬 개발 환경/증거 복구이지 새 완전 offline 제품 설치·Root frame/GPU·실제 cluster 자격 수용이 아니다. 실제 작업은 현재 kubeconfig/권한/UID/boot/영향 범위를 다시 확인한다. 다음은 전체 frame/원래 FD 독립 보존·실제 IO/적격 backend와 같은P1→동일P2/P3/RC·최종 전수이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 로컬 전수 종료·자원 복구 / 실제 인증은 미복구

[현재 결과](../../design/status.md) · [전수 검증](../../evidence/full-development-regression-2026-10-28.json) · [실제 선행](../../design/current-node-cohort.md).

eade442a·4372 SHA의 로컬 고유31,468개는 원래 exit0 20,738+재개10,730·수용94,404phase·통합 감사13,237참조로 검증했다. 첫/tmp 용량 중단657묶음/3 exit2를 보존했고 원래 실행 모두 종료·새/tmp PG pidfile/프로세스 잔여0이다. 공개 파생 캐시4개의909,809,624byte를 전체 tar 멤버 대조 후 보관·중복본만 제거했지만 정리가 중단보다 늦었음을 기록한다. 재개는 공개 Go 작업만 workspace로 분리하고 종료 캐시를 묶음마다 검증 보관해 기준을 낮추지 않고 완료했다.

공개 ELF116개와 캐시9개는 복구 가능하게 남겼다. 캐시 원래 디렉터리는 비어 있고 tar 추출은 bytes 복구일 뿐 inode/물리 권위가 아니다. 실제 Raw/Gap/DB/키·공용 Go cache·정규native·동결45/원본11/SQL64/lock은 그대로이며 보존35DB를 시작/조회/migrate하지 않았다. 제품/scripts/TEST 변경0이다.

실제 인증은 새로 성공하지 않았다. 마지막 Unauthorized와 이전10월27일07:20Z GET14·907/UID/Ready/boot/Unknown/quota는 서로 다른 시점의 이력이다. 유효한 같은 개발 클러스터 자격→현재 대상/UID/TLS/권한 재검사→적격 원래 복구/물리 위험 분리·현재 scope/tenant 보호→실제P1→동일P2/P3/RC가 남는다. 로컬 통과/공간 복구·새 boot/404로 GPU 반환이나 Unknown 해제를 추정하지 않는다. 실제 변경/GPU reset0·첫 배포판 미완료다.

## v0.829 후속 이력 — 개발 탐색 종료·실제 인증 거절 / 과거 상태와 구분

[현재 실제 조건](../../design/current-node-cohort.md) · [인증 거절](../../evidence/actual-authentication-rejection-2026-10-27.json) · [개발 검증](../../evidence/development-priority-regression-2026-10-27.json).

10월27일13:06Z 감사에서 기존 kubeconfig의 auth whoami가 Unauthorized로 거절됐고 동일 자격의 별도 확인도 같았다. config view는 로컬 해석 성공일 뿐 인증 성공이 아니다. 마지막 사용자 첨부도 같은 server/CA/token이다. 다른 관리자/host 자격을 찾아 쓰거나 RBAC·인증 설정을 바꾸지 않았다. 만료/철회/Rancher 측 원인은 미구분이며 더 높은 권한 필요를 증명하지 않는다.

이번 application GET/tunnel0·원래 reader 종료다. 아래 실제907/UID/Ready/boot·Unknown/Credit/quota는 이전 성공 조회의 이력이며 새 현재 상태가 아니다. 마지막 성공한 실제 GET14는 `2026-10-27T07:20:13.536317Z`다. 같은 개발 클러스터에서 받아들여지는 자격을 확보한 뒤 대상/UID/TLS/현재 권한을 다시 확인한다. 그 자체로 과거 Unknown·물리 위험·현재 실행 scope 보호가 해제되지 않는다.

독립 로컬24,009 개발 탐색은 기준86467d3e·4370 SHA에서 전부 통과·392 exit0·원래 작업 종료·새/tmp PG 잔여0이다. 전수31,468은 별도 필수다. 공개 ELF 복제본84개와 종료된 파생 Go 캐시2개만 검증 보관했고 bytes 원복 경로를 남겼다. 실제 Raw/DB/키·공용 캐시·정규 native/보존35DB·동결자료는 옮기거나 시작하지 않았다. 실제 GPU/reset/서비스·source/회계·설치 변경0·첫 배포판 미완료다.

## v0.829 후속 이력 — 최신907 중앙4개 CAS·DB149 보존 수용 / 실제 source·GPU 잔여

[실제 전환·보존·새 current·다음 개발/시험](../../design/storage41-central-runtime-rollout.md) · [검증](../../evidence/storage41-central-runtime-rollout-2026-10-25.json).

공식 prepare-live→dry-run→공용 Secret1+기존 Deployment4 CAS5→Ready/replay로 **실제 중앙4개를907/76e777a8로 전환**했다. 새Pod4/실행7·init7의 정확ID/restart0·새4역할 자기DSN/PID1·API TLS1.3 health2·설치51모듈/전체907SHA/41frame 선언/FD복귀를 수용했다. 실제DB149 객체의 전후 snapshot·테이블/sequence·원장·Credit·Unknown/graph·역할·명령 fingerprint는 동일하고 전환전 대기명령0이다. migrate/bootstrap/GRANT·source/키/GPU/host/RBAC 변경0이다.

새 current parent는 /tmp/gp-storage-rollout.2UZi4Sng/live-plan/plan.private.json, plan fdfa7ba3…681ed44/head810f4fa8…c8ddb4다. 옛64cea37b/3771f9d5는 보존 이력이지 새live current guard가 아니다. 최초apply의 Readyfalse를 완료로 추정하지 않고 같은전환을관측해 공식Ready를기록했으며 replay 추가CAS0이다. 기존Deployment UID·OIDC·비release/reader 자격·옛parent 보존이다.

같은4301 SHA·5전체파일 **324수집/324실행/324통과**·972phase·원래exit0·경고2·초기실패0이다. 실제943명령/943 exit0·감사1042참조·새/tmpPG fixture1/잔여pidfile0·제품/scripts/tests/SQL/lock 변경0·전체전수0·원본11/동결45/보존35DB·역사Raw/Gap/Unknown/Credit/slot 보존이다. 정상전환/역할·CPU 선언을 실제GPU/정산·전체P2/RC로 올리지 않는다.

**다음 P1-O3/R2:** 완료한 최신907 공급/ARM설치/반입/CPU/CAS/DB보존/actual64를 반복하지 않고 새current로 같은 실제 user/source/epoch/holder 실행 전 S1/Raw/archive/headACK/유실·재전송·재시작/current와 적격 exact580 allocation/backing/end/fence를 닫는다. 기존 중앙 실제 비영GPU/LWS·지원 다중노드→같은P2 공식여정/복구→고정P3/RC 최종전수는 필수 잔여이며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신907 중앙 node 반입·CPU 수용 / 당시 실제 중앙 CAS·GPU 여정 잔여

[실제 반입·보존·실패 이력·다음 개발/시험](../../design/storage41-central-node-import.md) · [검증](../../evidence/storage41-central-node-import-2026-10-25.json).

같은4299 source/907의 준비된 이미지76e777a8을 기존 승인 TLS·공식 secure-import journal로 workstation1에 반입했다. 다운로드1회/내구ACK·원래server exit0·같은import Pod Succeeded·node ref/content·정확 CPU canary image ID/marker/Succeeded/exit0/restart0을 수용하고 원래UID5개를 정리·부재 확인했다. 기존 중앙4개/DB/OIDC/parent/reader/shared Secret·node신원은 전후 같다. **중앙 실행은 여전히 기존9b591ea4이며 Secret/Deployment CAS0**·GPU/source/DB쓰기/새권한/host설정0이다.

관련8전체파일 **351수집/351실행/351통과**·1053phase·원래exit0·경고2다. 최초 제한환경의subject읽기1실패는 journal생성 전 실패로 보존하고 같은attempt로 허용환경에서 최초생성했다. 반입후 자기파일조회1거절도 별도 기록·재전송0이다. metadata/역할257기록/256 exit0/1 exit1·감사453참조·옛370/485/496·제품/scripts/tests/SQL/lock 변경0·새PG/전체전수0·원본11/동결45/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2 중앙 단계:** 완료한 ARM설치/반입/CPU/actual64를 반복하지 않고 같은 공식prepare-live→dry-run→Secret1+Deployment4 CAS→정확 실행ID/Ready/멱등 완료·실제DB 전후 fingerprint/원장·Credit·Unknown·역할 보존을 수용한다. 적격 exact580 physical backend·같은 실제 user/source/S1/Raw/headACK/재시작/current·비영GPU/LWS/지원 다중노드→같은P2/P3·고정RC 최종전수는 그대로 필수다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신907 Spark 비활성 설치·ARM import51 수용 / 당시 실제 GPU·중앙 여정 잔여

[실제 설치·보존·실패 이력·다음 개발/시험](../../design/storage41-arm-inactive-install.md) · [검증](../../evidence/storage41-arm-inactive-install-2026-10-25.json).

기존 V6 전달/새경로 설치 승인과 installer/native/의존성 동일·공개 변경23을 대조해 최신907을 Spark 새 불변prefix에 **단회 비활성 설치**했다. CLI27·설치된 import51/41frame 선언·전체907/46파일 SHA·ARM CPU 점검·FD복귀와 UID 정리 뒤 같은inode14823489를 수용했다. 기존37manifest/152parent항목·중앙5 Deployment/parent/Secret은 보존했다. 자기 임시Pod/정책만 UID조건으로 삭제·부재 확인했으며 daemon·capture/arm/GPU/source/DB·중앙롤아웃0이다.

같은4297 SHA·6전체파일 최종 **311수집/311실행/311통과**·933phase·원래exit0·경고2다. 최초 캐시 환경/소켓 제약의30실패·279통과·setup오류2, 준비 KeyError와 별도 readback1실패를 보존·가산0이다. 임시 시험/읽기 보조 코드만 보정했으며 제품/scripts/tests/SQL/lock 변경0·실제389명령/388 exit0/1 exit1·감사485참조·옛370/742/71·SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2:** 최신907 ARM 비활성 설치와 actual64는 완료했으므로 반복하지 않는다. 적격 exact580 physical backend의 완전 allocation/backing/end/fence, 같은 실제 user/source/S1/Raw/archive/headACK/유실·재전송·재시작/current 및 필요한 중앙907 전환의 CAS/데이터·역할 보존을 수용한다. 기존 중앙 실제 비영GPU/LWS·지원 다중노드→같은P2 공식 여정/복구→고정P3/RC 최종전수는 필수 잔여다. 이번 설치 component를 전체P2·물리/정산 권위로 올리지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — Spark 실제 비활성64 단회 통과 / 당시 P1 물리 backend·사용자 수용 잔여

[Spark 실제 단회 검증·실패 이력·다음 개발/시험](../../design/client-storage-actual64.md) · [검증](../../evidence/client-storage-actual64-2026-10-25.json).

승인된 최신23모듈의 고정 원문으로 사전 읽기1회와 **새 비활성64link1회가 실제 Spark에서 통과**했다. 전후 subject/namespace·node/helper UID/boot/spec/image/권한·기존897 설치물 보존,64 ID/tag·miss0·비활성 guard·자기 전체 FD303개 정리/원래 집합 복귀를 확인했다. 총32명령/32 exit0·원격 exec2이며 arm/표본/GPU/source/DB/설치·노드 변경0이다. synthetic scope이며 물리/정산 권위가 아니다.

관련10전체파일 최종 **375수집/375실행/375통과**·1125phase·원래exit0·경고2다. 최초 기록기 Path.open 모킹 충돌은286 call 통과 뒤 INTERNALERROR/exit1이었다. 임시 기록기만 고쳐 새 전체 실행했으며 초기/이전 결과는 가산0·실제 Spark 반복0이다. 제품/scripts/tests/SQL/lock 변경0·같은4295 SHA·감사71참조·옛77/63·동결45/원본11/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2:** 비활성64 항목은 완료했으므로 반복하지 않는다. 최신907 공식 실제 설치와 같은 실제 user/source/S1/Raw/archive/headACK/응답 유실·재전송·재시작/current, 특히 아직 해결되지 않은 적격 exact580 physical backend의 완전 allocation/backing/end/fence를 닫고 기존 중앙 비영GPU/LWS·지원 다중노드→같은P2/P3/고정 RC 최종전수로 간다. 추가 선택 hook 확장·NVML ALL/reset 반복으로 미루지 않는다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신907·23모듈 전달물 보정 / 당시 실제64 범위 확인 대기

[현재 읽기·고정 전달물·로컬 검증·필요한 실제 범위](../../design/client-storage-current-packet-approval.md) · [검증](../../evidence/client-storage-current-packet-2026-10-24.json).

읽기7명령은 exit0이며 현재 subject/namespace3·Spark UID/boot/Ready·helper UID/spec/image/재시작3이 동결 시점과 같다. K8s상 Ready이며 GPU/host/prefix 재검증은 아니다. 옛 transport는 b21d3b12/906/15 agent-only를 강제해 최신 코드에서 실행 불가였다. 이를 보존하고 현재907의 정확한 공개23파일 allowlist로 로컬 전달물만 보정했다. host 차이는 수량/폐쇄 목록뿐이고 동일 finder AST·qualifier는 그대로다. **새 전송·원격 exec·probe/GPU/source/DB 작업0**이다.

새 고정 wire는 preflight208688byte/SHA a9f758fd…391b3d8, qualify208686byte/SHA 5a36f916…cfd3a5이며 전체 SHA·23파일·목적지는 연결 문서에 있다. 검증 구간45초는 앞뒤 hash/import/readback을 포함한 전체 exec wall 상한이 아니다. 실제 기존897 wheel을 새 /tmp에 설치하고 동일 finder+23 overlay의 새 독자4개에서 정상2회/기대 거절2회를 검증·설치897과 FD집합을 보존했다. 이는 source/S1/physical 권위가 아니다.

같은4293 SHA·10전체파일 **375수집/375실행/375통과**·1125phase·원래exit0·경고2다. 최초 CPU 누락 wire의 ImportError 분류 오류는 TEST helper만 보정했고 초기2/이전311·562는 가산0이다. 제품/scripts/TEST/SQL/lock 변경0·새PG/전수/Ruff/mypy0·감사77참조·옛63/동결45/원본11/35DB·Unknown/Credit/slot 보존이다.

**다음 필수 실제 단계:** 위 최신23 두 전달물의 동일 helper root-memory 전달·unarmed64 단회 범위 확인→승인된 원문 그대로 최신 current/UID/boot/exec 권한·source907/code/hash/prefix 검사→사전 읽기 성공 시 새64/miss/map-ID/소유 FD 복귀다. 62 승인이나 옛15 packet을 확대·우회하지 않는다. 독립 로컬 S1/TLS/최신 공급·이번 준비를 완료했지만 실제 단계 승인은 미수신이다. 실제 user/source/S1/headACK/재시작/current·적격 완전 allocation/backing/end/fence·중앙 비영GPU/다중노드→같은P2/P3/고정 RC 최종전수는 필수 잔여이며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 진단41 최신 V6·중앙 archive 공급 / 관련311 통과

배포용 공개 archive3개와 delivery.json은 `.local/storage41-offline-a1ea3c2237a1`에 directory0700/파일0600으로도 보관했다. 원래 /tmp 증거·실패/partial은 보존하며 실제 node prefix/35DB에는 접근하지 않았다.

[공식 공급·실제 artifact 실패/경쟁/재시작·다음 개발/시험](../../design/release-storage-offline-supply.md) · [검증](../../evidence/release-storage-offline-supply-2026-10-24.json).

같은907 payload의 AMD64/ARM64 native pair·V6 캡슐2개·중앙 image archive를 준비했다. native6 ELF와 native 입력38개는 이전과 동일하며 전체 Python 입력만 최신으로 결속했다. wheel7·정확 image ID는 동일 source bytes를 검증해 재사용했다. AMD 새 offline 환경의 CLI27/import51/복구help3/pip check와 두 캡슐의 manifest1/artifact45·전체907을 수용했다. **개발 호스트 공급 준비이며 실제 host 설치/ARM 실행/GPU/source 권위/RC 수용은 아니다.**

제품/scripts/TEST/SQL/lock 변경0·같은4291 SHA·6전체파일 **311수집/311실행/311통과**·933phase·원래exit0이다. 최초311의309통과/소켓 경로 setup오류2는 짧은 새/tmp fixture에서 전체 재실행해 해결·가산0이다. 별도 실제 캡슐 복사본16사례/새 child18개는 바이트 staging2·예상 거절16이며 pytest 수에 합산하지 않는다. 경쟁·완료/partial 재시작 미채택·pin/내부 변조/잘림 거절·원래46파일 보존을 확인했다. 감사370참조·직전321·SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2 실제 단계:** 정확한 pending 공개 전달물/목적지 승인 경계→새 current/UID/boot/권한·영향 읽기→새64 단회 link/miss/map-ID/FD 복귀다. 현재907 공식 실제 공급/설치·같은 실제 user/source/S1/Raw/headACK/재전송/재시작/current·적격 독립 GSP/backing/end/fence·기존 중앙 비영GPU/다중노드→같은P2/P3/고정 RC 최종전수는 필수 잔여다. 거절된 원격 전달을 설치로 우회하거나 옛897/동결 packet을 최신 수용으로 올리지 않는다. 이번 실제 cluster/BPF/GPU/DB·새PG/전체 전수·완료62/notrace4/reset 반복0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 진단41 공식 설치 선언·offline907·로컬 이미지 / 관련562 통과

[구현·실제 설치/이미지·실패 이력·다음 개발/시험](../../design/release-storage-diagnostic-install.md) · [검증](../../evidence/release-storage-diagnostic-install-2026-10-24.json).

현재 공식 필수 import를42→51로 확장하고 명시41 mode/profile/v4 window·frame/무권위 선언을 실제 설치 코드에서 검사한다. 과거 schema062의39 import·생성 probe 전체 bytes/출력 계약과 기존 패키지/의존성/전체 payload 검사는 보존했다. 새 source/회계기/권위 경로는 없으며 등록된 개발 profile을 실제 source/GPU 권위로 올리지 않는다.

제품2모듈/scripts1/TEST8 변경·같은4289 SHA·10전체파일 **562수집/562실행/562통과(신규114)**·1686phase·원래exit0·정적4통과다. 새 wheel7/고정 의존31의 실제 offline 환경에서 CLI27/import51/복구help3/pip check·전체907 설치 바이트·cold 독자 정상→변조 거절→복구를 검증했다. 같은907 로컬 후보 image도 network none/nonroot/read-only/cap-drop/host mount0에서 공식 검사를 통과했고 기존 image42개는 보존했다. 실제 클러스터/ARM/GPU/source/DB/노드 설치·RC 승격/전수0이다.

초기 KINDS 검사1실패와 AST 추가 범위2실패·예비114/2는 보존·최종 가산0이다. 제품2모듈 mypy는 통과했으나 scripts의 기존 no-redef2개는 기준점에도 동일 재현됐으며 통과로 보고하지 않는다. 감사321참조·이전63/51/97/42참조·SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2 공급 준비:** 최신907 payload로 기존 native pair/V6 manifest·AMD/ARM 캡슐·중앙 archive를 결속하고 공식 offline/설치 실패·재시작을 검증한다. 별도 정확한 승인 범위의 실제64 단회 link/miss/map-ID/FD 복귀와 같은 실제 user/source/S1/Raw/headACK/current/재시작·적격 독립 GSP/backing/end/fence·기존 중앙 비영GPU/다중노드→같은P2/P3/고정 RC 최종전수는 필수 잔여다. 옛897 설치/동결 packet을 최신 전체 release로 올리지 않으며 거절된 원격 재시도·완료62/notrace4/reset 반복0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 같은 사용자41 S1의 TLS relay 종료·복구 / 관련22 통과

[복구 계약·검증 수준·다음 작업](../../design/client-storage-tls-recovery.md) · [검증](../../evidence/client-storage-tls-recovery-2026-10-24.json).

같은 사용자41 S1의 실제 로컬 TLS/relay SIGKILL·새 keyless CLI 경쟁/복구·철회401·CA pin 거절·archive 유실503/동일 원문 복원을 두 소유 경로8사례로 수용했다. native/OCI/GPU/source 입력은 TEST다. TEST3파일만 변경·제품/scripts/SQL/lock 변경0이며 같은4285 SHA·3전체파일22수집/실행/통과(신규8)·66phase·두 원래exit0·정적3통과·새/tmpPG 정상 종료/잔여0이다. 기본 ACK 모드에 원문 재검증 옵션이 없던 초기1실패는 보존했고 기존 --verify-archives를 첫 relay부터 명시했다. 예비/이전497 합산0·ACK의 물리/정산 권위 승격0이다.

실제 cluster/BPF/GPU/source/설치·원래 DB 작업0·동결 감사63/51/97참조/원본11/동결45/35DB·역사 Raw/Gap/Unknown/Credit/slot 보존이다. 다음은 최신 release import/41 profile/mode/frame/무권위 검사·schema062 과거 계약 보존과 offline wheel-only/정확 payload 수용이다. 별도 정확한 승인 범위의 실제64 단회/miss/map-ID/FD 복귀·최신 공식 공급·실제 같은 user/source/S1/headACK/current/재시작·독립 GSP/backing/end/fence·비영GPU/다중노드→같은P2/P3/최종전수/RC는 남는다. 동결 packet의 최신 전체 release 승격·거절된 원격 재시도·62/notrace4/reset 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 진단41의 같은 actor·사용자 구간 / 관련497 통과

[구현·검증 경계·다음 개발/시험](../../design/client-storage-user-window.md) · [검증](../../evidence/client-storage-user-window-2026-10-24.json).

명시41 진단 프로파일을 기존 같은 actor·Raw COMMIT 뒤 같은 Root graph/typed-retain·held-user 구간·공식 사전 검사에 연결했다. 같은 사용자 S1의 API/archive/headACK·중간 Raw 응답 유실/keyless 복구와 비영 Credit 보존은 로컬 수용이다. 최종 같은4282 SHA·19전체파일497수집/실행/통과(신규76)·1491phase·두 원래exit0·정적4통과이며 새/tmpPG 정상 종료/잔여0이다. 초기 setup 오류·Create 뒤 binding TEST 준비 오류의 두 실행·source가 달랐던 예비 결과는 보존·합산0이다. SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot은 보존했다.

이번 실제 cluster/BPF/arm/GPU/source/설치·DB/노드 변경0이다. 동결 packet/qualifier·감사63/51참조는 보존했고 승인 미수신/재전달0이다. 그 packet은 최신 wire/profile/actor 전체 release 증거가 아니다. 다음은 같은 사용자41 TLS 중간 COMMIT 뒤 실제 relay 종료·새 keyless CLI 경쟁/철회·archive 복구, 별도 정확한 승인 범위의 단회 실제64/miss/map-ID/FD 복귀다. 최신 공식 공급·같은 실제 source/S1/headACK/재시작/current·독립 GSP/backing/end/fence·중앙 비영GPU/다중노드→동일P2/P3/최종전수/RC는 남는다. 완료62/notrace4/reset 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 진단41의 기존 S1·중앙 전달 / 관련265 통과

[구현·검증 수준·다음 작업](../../design/client-storage-s1-delivery.md) · [검증](../../evidence/client-storage-s1-delivery-2026-10-24.json).

명시41 frame/64link를 기존 S1·Raw journal·outbox·API·archive/headACK에 연결했다. 같은 원문/서명·응답 유실/재전송·현재성 철회·비영 Credit 불변을 로컬로 검증했다. 동일4278 SHA·14전체파일265수집/실행/통과(신규41)·795phase·원래exit0·정적4통과다. 새/tmp PostgreSQL 정상 종료/잔여0이며 최초34의16통과/18setup오류·예비35/2/5·이전 수는 보존·합산0이다. 기존35DB/SQL64/lock/원본11/동결45·Unknown/Credit/slot은 보존했다.

live41 profile/actor·CLI는 아직 비활성이고 이번 실제 원격/BPF/GPU/source/설치 작업0이다. 동결15-module packet/qualification·이전 감사63참조는 보존했고 승인 미수신/전달0이다. 이 packet에는 새 wire가 없어 최신 전체 release 증거가 아니다. 다음은 closed41 profile/actor/typed-retain·같은 held-user/current/CAS/Root·실패/재시작 로컬 결속, 별도 정확한 승인 범위의 실제64 단회 비활성/miss/FD 정리다. 실제 source/S1/headACK/복구·독립 GSP/backing/end/fence·비영GPU/다중노드→동일P2/P3/최종전수/RC는 필수 잔여다. 완료62/notrace4/reset 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 비활성64 고정 검증 함수 / 관련375 통과·실제 장착0

[구현·검증·전달 승인 경계·다음 작업](../../design/client-storage-inactive-qualification.md) · [검증](../../evidence/client-storage-inactive-qualification-2026-10-24.json).

현재 같은 Spark/helper UID/boot/Ready/spec/image/restart·커널7.0.0-1019-nvidia/driver580.178.04·compiler stat 읽기16명령이 통과했다. 초기 sandbox subject 조회 실패까지 보존해 실제 전체18명령/17 exit0/1 exit1이다. 새15모듈의 root 메모리 전달은 자동 검토가 프로세스 생성 전 차단했고 원격 전달/장착/arm/표본·GPU/source/DB/설치 변경0이다. 원격 전체897 prefix와 새 compiled ABI는 이번에 재검사한 것으로 표시하지 않는다.

로컬 고정 검증 함수/실패·cold-process 시험은 동일4271 SHA·10전체파일375수집/실행/통과(신규34)·1125phase·원래exit0이며 예비33/34·직전868 합산0이다. SQL64/lock/원본11/동결45/역사 Raw/35DB/Unknown·Credit·slot 보존·새PG0이다. 다음은 문서의 정확한173473/173471byte 전달물·같은 helper/목적지 승인→새 current/읽기 사전 검사·단회 비활성64/miss/정리→원래 source/S1/headACK/복구·적격 독립 GSP/backing/end/fence·비영GPU/다중노드·동일P2/P3/최종전수/RC다. 완료62/notrace4/reset 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 같은39의 저장소 collector·명시41 해석 / 관련868 통과

[계약·로컬 검증·다음 개발/시험](../../design/rm-client-storage-collector.md) · [검증](../../evidence/rm-client-storage-collector-2026-10-24.json).

이번은 개발 소스의 로컬 진단41 collector/해석과 TEST syscall·VM·실제 로컬 fork/thread 시험이다. 원격 cluster/host/BPF/arm/GPU/source/DB/설치 변경·새PG는0이며 기존 Spark prefix3d7913d9/중앙9b591ea4에는 새 구현을 공급하지 않았다. 권한 상실 뒤 자기 정리·중복 close가 유지되도록 보정했다. 동일4267 SHA·27전체파일868수집/실행/통과(신규110)·2604phase·원래exit0·예비/초기 실패 합산0이다.

SQL64/lock/원본11/동결45/역사 Raw/Gap/35DB·Unknown/Credit/slot을 보존했다. 다음은 같은 helper/UID/boot/current/build/config·추가 free2 영향/승인 대조와 새 비활성 실제 link/miss/정리·원래 FD 복귀다. 이어 적격 source/S1/headACK/current·deferred GSP/독립 backing/end/fence·비영GPU/다중노드·동일P2/P3/최종전수/RC가 남는다. 옛62/notrace4/reset 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 양성 저장소 세대 CAS·불변 이력 / 관련675 통과

[현재 환경·실제 영향·다음 개발/시험](../../design/rm-client-storage-generations.md) · [검증](../../evidence/rm-client-storage-generations-2026-10-24.json).

같은 Spark/helper UID/boot/spec/image/권한·compiled/loaded build/config의 map13/program6 비장착 verifier 통과·자기 FD19 복귀/16명령exit0을 확인했다. 입력 native/task/file/Scope/callsite는 합성이며 실제 장착/arm/GPU/source/DB/설정/설치0이다. 양성 storage 세대 CAS/불변 이력은 동일4259 SHA·20전체파일675수집/실행/통과(신규28)·2025phase·원래exit0·예비/보조 합산0이며 기존 getter4 기본bytes도 보존했다. SQL64/lock/원본11/동결45/역사 Raw/Gap/35DB·prefix3d7913d9/중앙9b591ea4는 그대로다. 다음은 같은39 collector/명시 frame/소유·정리·재시작·현재성→비활성 actual link/miss/정리→적격 source/S1/headACK/current·deferred GSP/독립 backing/end/fence·비영GPU/다중노드·동일P2/P3/최종전수/RC다. 62/notrace4/reset/전수 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 getter→client 저장소 수명 producer / 관련647 통과

[현재 환경·검증 영향·다음 개발/시험](../../design/rm-client-storage-carrier.md) · [검증](../../evidence/rm-client-storage-carrier-2026-10-24.json).

같은 Spark/helper UID/boot/spec/image/권한·compiled/loaded build/config의 map12/program6 비장착 verifier 통과·자기 FD18 복귀/16명령exit0을 확인했다. native/task/file/Scope/callsite 입력은 합성이며 실제 장착/arm/GPU/source/DB/설정/설치0이다. 기존 getter bytes를 유지한 새 opt-in 저장소 producer는 동일4256 SHA·19전체파일647수집/실행/통과(신규53)·1941phase·원래exit0·초기/예비 합산0이다. 현재 주소 재사용은 sticky 거절이므로 최종 수용으로 표시하지 않는다. SQL64/lock/원본11/동결45/역사 Raw/Gap/35DB·prefix3d7913d9/중앙9b591ea4를 보존했다. 다음은 양성 세대 CAS/불변 이력·경쟁→소유39 collector/새 계약·비활성 link/miss/정리→적격 source/S1/headACK/current·deferred GSP/독립 backing/end/fence·비영GPU/다중노드·동일P2/P3/최종전수/RC다. 62/notrace4/reset/전수 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — perf notrace 실제 원인 확인·생성 전 거절 보정 / 관련558 통과

[현재 환경·실제 효과·다음 개발/시험](../../design/rm-client-retirement-perf-policy.md) · [검증](../../evidence/rm-client-retirement-perf-policy-2026-10-24.json).

같은 Spark/helper UID/boot/spec/image/권한의 새4 등록은 perf EINVAL22/link0·자기 FD10 정리·잔존 probe0이다. 현재 kernel config의 DYNAMIC_FTRACE=y/ON_NOTRACE=n과 정확한 거절 메시지를 확인해 보정했다. 고정 config SHA로 전체39 생성 전 거절을 같은 helper에서 실행했고 kernel/driver/서비스/설정·보호 해제/설치/62/reset 반복0이다. 동일4252 SHA·17전체파일558수집/실행/통과(신규26)·1674phase·원래exit0·예비/과거 합산0, 실제90/89 exit0/1 read-only helper 실패는 별도 보존이다. SQL64/lock/원본11/동결45/역사 Raw/Gap/35DB와 prefix3d7913d9/중앙9b591ea4는 그대로다. 다음은 기존 OS carrier7의 원래 client generation·지연 target free/GSP producer/실패·경쟁·재사용·누락→적격 source/S1/headACK/current·독립 backing/end/fence·중앙 비영GPU/다중노드·동일P2/P3/최종전수/RC이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 ARM C16·비장착4 verifier 수용 / 관련532 통과

[현재 환경·실제 효과·다음 개발/시험](../../design/rm-client-retirement-arm-qualification.md) · [검증](../../evidence/rm-client-retirement-arm-qualification-2026-10-24.json).

현재 Spark/helper UID/boot/spec/image/권한·ARM GCC13·580.178.04/7.0.0-1019/loaded build를 전후 확인했다. ARM 공개 C16·비장착 map9/program4 실제 verifier·자기 FD13 복귀와 읽기 전용 제품 사전조건4함수를 수용했고 새 hook/arm/GPU/source/DB/설정 변경은0이다. 실제 기록82/81 exit0/1 exit1·로컬17전체파일532수집/실행/통과(신규32)·1596phase·원래exit0이며 예비/과거 합산0이다. 기존 ftrace 정책은 보존하고 새 client 경로만 정확한 symbol/blacklist로 구분했다. SQL64/lock/원본11/동결/역사 Raw/Gap/35DB·원래 prefix3d7913d9/중앙9b591ea4를 보존했으며 공급/설치/완료62/전수 반복0이다. 다음은 새4link 단회 비활성 등록/miss/정리→같은 실제42 source/S1/headACK/current·target GSP/독립 backing/end/fence→비영GPU 중앙 정산/다중노드·동일P2/P3/최종전수/RC이며 첫 배포판은 미완료다.

## v0.829 후속 이력 — 같은 native seal의39+3 진단 수집기 / 관련500 통과

[진단 구현·실제 경계·다음 개발/시험](../../design/rm-client-retirement-collector.md) · [검증](../../evidence/rm-client-retirement-collector-2026-10-24.json).

이번 수집기는 원래39+새3·공통 native seal/owner/map-ID를 보존하는 로컬 진단 구현이다. 동일4246 SHA·16전체파일500수집/실행/통과(신규86)·1500phase·원래exit0이며 최초 수집 오류2/실행0·예비82/129는 합산0이다. 공개9파일/native LP6414조건과 실제 fork/thread 위의 TEST FD 거절만 검증했고 실제 ARM ABI/BPF/perf/GPU/cluster/source/DB·새PG 작업0이다. SQL64/lock/원본11/동결/역사 Raw/Gap/35DB·원래 prefix3d7913d9/중앙9b591ea4 보존·공급/설치/62/reset 반복0이다. 다음은 ARM/compiled parameter 적격성·새4지점 실제 비활성 verifier/소유 정리, 전향42 source/S1/headACK/current·target GSP/독립 backing/end/fence·기존 중앙 비영GPU/다중노드→동일P2/P3/최종전수/RC이며 첫 배포판은 미완료다.

## v0.829 후속 이력 — 원래 client 신원의 지연 worker 수집 bytecode / 관련540 통과

[로컬 구현·실제 경계·다음 개발/시험](../../design/rm-client-retirement-bytecode.md) · [검증](../../evidence/rm-client-retirement-bytecode-2026-10-24.json).

새 생성기는 비장착4프로그램/6map shape의 로컬 후보이며 실제 노드/FD/map/BPF/source/DB 작업은0이다. 동일4240 SHA·14전체파일540수집/실행/통과(신규72)·1620phase·원래exit0이며 초기 실패/58/67/535를 보존·합산하지 않았다. 공개 archive/module/source/symbol 대조는 loaded ABI/verifier 수용이 아니다. 원래 prefix3d7913d9/중앙9b591ea4·SQL64/lock/원본11/동결·역사 Raw/Gap/35DB를 보존했고 공급/설치/62/reset 반복0이다. 다음 P1-O3/R2는 새 소유 map/FD·단회 읽기·부분 실패/fork/restart/current collector, 기존39+3의 실제 같은 사용자/source/S1/headACK·target GSP·독립 backing/end/fence다. 이어 비영GPU 중앙 정산/다중노드·동일P2/P3/최종전수/RC가 남으며 첫 배포판은 미완료다.

## v0.829 후속 이력 — 클라이언트별 지연 정리 해석 후보 / 관련154 통과

[정적 입력·로컬 계약·실제 경계](../../design/rm-client-retirement-candidate.md) · [검증](../../evidence/rm-client-retirement-candidate-2026-10-24.json).

새 지연 정리 후보는 로컬 해석1모듈/신규43·관련154수집/실행/통과이며 실제 producer/S1/physical backend·공급/설치 수용이 아니다. 공개 archive/module SHA와 소스4개/정의symbol3개만 새로 대조했고 이번 cluster/host/GPU/source/DB 작업은0이다. 원래 prefix3d7913d9/중앙9b591ea4 및 옛 Raw/Gap을 보존한다. 다음 P1-O3/R2는 원래 client 생성 신원과 지연 worker/target GSP의 연결·기존39 VMA/context 보존·같은 source/S1/Raw/headACK/복구와 독립 backing/end/fence다. 완료62/설치/미지원ALL/reset 반복·Unknown/35DB 우회0이며 비영GPU 정산/다중노드/P2/P3/최종전수/RC는 필수 잔여다.

## v0.829 후속 이력 — prefix 현재성의 동시 격리 재검사 / 관련238종 최종 통과

[결함·보정·검증 수준·다음 개발/시험](../../design/observation-prefix-current-quarantine.md) · [검증](../../evidence/observation-prefix-current-quarantine-2026-10-24.json).

공유 prefix 현재성 함수가 중앙 조회 중 다른 relay의 내구 격리를 놓치는 경쟁8건을 로컬로 재현하고, 마지막 quarantine/원문/ACK/tail을 하나의 새 읽기 snapshot으로 재확인하도록 제품1모듈을 보정했다. 원격 I/O 중 lock0·로컬 원문/ACK/회계 쓰기0·상위 publisher 재검사는 유지한다. 실제 pilot 실행 허용 사고나 독립 physical/fence 수용으로 주장하지 않는다.

같은 4232파일 SHA의 **10전체파일 고유238종 최종 통과(신규12)**다. 첫238수집/232call/231통과/1실패/6setup오류·exit1 뒤 시험 child umask만077→022로 맞춰 실패·미실행7종을7수집/실행/통과·exit0으로 확인했다. 실제 합계245수집/239call/238통과/1실패/6setup오류이며 단일 all-pass나 과거511 합산이 아니다. red10실패/샌드박스setup10오류도 별도 보존, 전체 프로젝트 전수0이다. 두 GPU 노드의 현재 메타데이터만 조회했고 새 arm/sample/GPU/source/DB/클러스터 변경0이다. 보정은 개발 소스이며 직전3d7913d9/중앙9b591ea4에 공급한 것으로 표시하지 않는다.

**다음 P1-O3/R2:** 보정 currentness의 실제 실행측 결속과 원래 실제 user/source/S1/Raw/archive/headACK/복구·적격 독립 backing/GSP/end/fence·기존 중앙 비영GPU 정산/다중노드 검증이다. 완료 비활성 설치/62 반복·Unknown/옛 Gap 우회0이며 동일 P2→P3/최종전수/RC는 계속 필수로 **첫 배포판 미완료**다.

## v0.829 후속 이력 — outbox CLI 보정본 실제 ARM 비활성 수용 / 관련511 통과

[공급·설치된 CLI 검증·경계·다음 개발/시험](../../design/outbox-cli-offline-inactive-acceptance.md) · [검증](../../evidence/outbox-cli-offline-inactive-acceptance-2026-10-24.json).

공식 wheel7·AMD/ARM V6의 최신897/3d7913d9를 준비하고 Spark 새prefix에 단회 비활성 설치했다. 설치된 ARM outbox CLI의16사례(누락/불완전10거절·정상6성공), 전체897 SHA/CLI27/import15·자기 TEST 파일/FD 정리와 UID 정리 뒤 같은inode14816890/빈stage를 수용했다. 기존36manifest/150parent항목·core5/중앙4Pod/완료parent/Secret 보존이다. agent wheel1개만 변경·다른wheel6/native6 동일이므로 중앙 image 빌드/반입/CAS·62 재장착0이다.

같은4229 SHA에서 겹치지 않는364+147=**12전체파일511수집/511실행/511통과**·1533phase·각원래pytest/driver exit0이다. 이전168 결과를 더하지 않았고 그 중 CLI16은 이번 관련 범위에서 새로 실행했다. 전체전수/신규TEST/제품수정0이다. AMD fresh wheel-only의 두 cold reader에서도 CLI16씩 검증했다. 초기 보조 검사3실패(PID1 namespace 과잉조회·TEST origin 라벨·자기 SQLite 연결 정리)는 원문 보존·제품 guard 변경 없이 수정했다. 실제 기록456명령/13driver exit0이며 source/S1·GPU/물리/정산 수용이나 운영DB149 재조회는 아니다.

**다음 필수 P1-O3/R2:** 같은 실제 사용자/source/epoch/holder 실행창의 S1/Raw COMMIT/archive/headACK·유실/재전송·키 없는 재시작/current와 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence를 연결·검증한다. 이번 비활성 CLI 설치를 운영 relay 전환·원래 source/센서 복구로 확대하지 않는다. 독립 backend 적격성 없이 새 LWS/Unknown을 만들거나 옛 Gap을 소급 증명하지 않는다. 기존 중앙 usage/release·원장·Credit의 비영GPU 정산/다중노드→동일P2 공식 API/CLI/worker 사용자여정→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC가 필수 잔여이며 **첫 배포판 미완료**다. 완료 공급/설치/62/CAS는 반복하지 않는다.

## v0.829 후속 이력 — CLI 재개에서 원래 outbox 생성·보정 차단 / 관련168 통과

[결함·보정·검증 수준·다음 개발/시험](../../design/observation-outbox-cli-existing-recovery.md) · [검증](../../evidence/observation-outbox-cli-existing-recovery-2026-10-24.json).

공식 outbox CLI의 status/flush가 원래 저장소를 생성 가능한 mode로 열어 누락·빈 DB·scope/선택 archive schema 유실을 빈 정상 상태로 보정하는 결함을 실제 CLI red10으로 재현했다. 기존 existing_only 경로를 사용해 저장소/원문/등록/schema를 생성·수리하지 않고 로컬 실패를 중앙 통신 전에 거절하도록 제품1모듈만 보정했다. 상대 CLI 경로와 명시적 writer bootstrap·정상 빈 outbox는 유지했다. 새 권위·wire·schema·회계기·physical gate는 없다.

고정4227파일 SHA의 **9전체파일168수집/168실행/168통과(신규16)**·504phase·중복 없는42×4·원래pytest/driver4 exit0·정적5 통과다. 긴 ID의 OS argv 제한으로 미기동한 분할1/4만 같은 ID를 파일로 선택했고 이미 실행 중인2/3은 재시작하지 않았다. 원래 coordinator exit1/E2BIG·red16중10실패/6통과·예비16통과를 보존하고 최종 수에 가산하지 않았다. 전체전수0·새/tmpPG 정상 teardown/잔여0·실제 cluster/GPU/source/DB149 작업0이다.

**다음 개발·시험:** payload897 중 outbox CLI1모듈만 달라진 새3d7913d9의 공식 실행측/relay 공급·설치 호환성을 영향에 맞게 수용한다. 기존 Spark b310209f/중앙9b591ea4는 보정 전이며 중앙 parser/wire·회계/장착 코드는 같아 CAS/62를 자동 반복하지 않는다. 필수 P1-O3/R2의 같은 실제 사용자/source/epoch/holder S1/Raw/archive/headACK/복구·적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence·기존 중앙 비영GPU 정산/다중노드→동일P2 공식 사용자여정→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC가 남는다. Unknown/옛 Gap 우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 같은 S1 조각의 relay 강제종료·새 CLI/TLS 복구 수용(로컬)

[새 프로세스 검증·경계·다음 개발/시험](../../design/mapping-context-relay-process-restart.md) · [검증](../../evidence/mapping-context-relay-process-restart-2026-10-24.json).

새 TEST1파일/6사례로 중앙의 중간 Raw 조각 COMMIT 직후 자기 relay 자식만 SIGKILL하고, signing key/관측 FD 없는 새 공식 CLI 두 개의 경쟁 재전송·lookup-before-retry·archive byte 복원·비영 Credit/원장 불변을 검증했다. source 철회 뒤 새 CLI는401, 잘못된 CA pin은 네트워크 전 거절되며 local ACK/원문과 중앙 prefix가 보존된다. 직접/설치 actor의 kernel/OCI/current/사용자 S1 양성은 TEST이고, TLS bridge는 실제 local socket→TEST proxy→실제 API TestClient/새/tmpPG다. 실제 pilot/source/GPU·물리/정산 수용은 아니다.

동일4224파일 SHA의 중복 없는1+18+18+17+17 분할로 **6전체파일71수집/71실행/71통과(신규6)**·213phase·원래pytest5/driver5 exit0을 확인했다. 앞서 시작한 단일1은 같은 소스로 나머지70과 중복 없이 포함했고 예비/과거85·495를 더하지 않았다. 전체 프로젝트 수집/전수 실행0·정적4 통과·새/tmpPG 정상 teardown/잔여0이다. 제품897/b310209f·기존TEST·wire·SQL64/lock 변경0이므로 공급/설치/중앙CAS/62를 반복하지 않았다.

**다음 필수 P1-O3/R2:** 같은 실제 사용자/source/epoch/holder 실행창의 원래 S1/Raw/archive/headACK/유실·재전송·재시작/current와 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence를 연결·검증한다. relay exec 복구를 원래 센서/holder 복구로 확대하지 않는다. 독립 backend 적격성 없이 새 LWS/Unknown을 만들거나 옛 Gap을 소급 증명하지 않는다. 기존 중앙 비영GPU 정산/다중노드→동일P2 공식 API/CLI/worker 여정→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC가 필수 잔여이며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — history 보정본 offline 공급·Spark 비활성 설치 수용 / 관련495 통과

[공급·실제 설치·경계·다음 개발/시험](../../design/history-retry-offline-inactive-acceptance.md) · [검증](../../evidence/history-retry-offline-inactive-acceptance-2026-10-24.json).

달라진 agent wheel1개와 최신897/b310209f 결속의 공식 AMD/ARM V6를 준비하고 Spark 새prefix에 단회 비활성 설치했다. 다른wheel6/native6은 이전 SHA와 같아 중앙 image 빌드/반입/CAS·62 재장착0이다. 설치897 전체SHA/CLI27/import15·정리 뒤 같은inode11829457·빈stage·기존35manifest/148parent항목·core5/중앙4Pod/완료parent/Secret 보존을 확인했다. 임시 Pod·정책2개만 원래 UID 조건으로 제거하고 새prefix/원본 capsule은 보존했다.

같은4221 SHA에서 겹치지 않는 두 원래 실행348+147=**11전체파일495수집/495실행/495통과**·1485phase·각pytest/driver exit0이다. 단일명령/전체전수·신규TEST·새PG0·이전85 합산/재실행0이다. 새 AMD wheel-only 두 cold reader의 실제 설치 history `retain()` 합성8조합과 Spark 설치 helper의 TEST identity3은 실제 원래 S1/사용자/GPU/정산 증거가 아니다. 최초 로컬 검사기의 fixture bytes 변이 TypeError를 보존하고 공개 입력 deep copy만 보정해 두 새 reader로 검증했다. 기록416명령/12driver exit0·새 arm/sample/GPU/source/DB149조회/Unknown·Credit·slot 변경0이다.

**다음 필수 P1-O3/R2:** 같은 실제 사용자/source/epoch/holder 실행창의 S1/Raw COMMIT/archive/headACK·유실/재전송·키 없는 재시작/current와 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence를 연결·검증한다. 독립 backend 자격 없이 새 LWS/Unknown을 만들거나 과거 Gap을 소급 증명하지 않는다. 기존 중앙 usage/release·원장·Credit의 비영GPU 정산/다중노드→동일P2 공식 API/CLI/worker 사용자여정→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC는 필수 잔여다. 완료 공급/설치/62/중앙 CAS를 반복하지 않으며 **첫 배포판 미완료**다.

## 이력 — history 재호출 보정은 당시 개발 소스에만 존재

[원래 객체 보존·다음 개발/시험](../../design/retained-history-object-identity.md) · [검증](../../evidence/retained-history-object-identity-2026-10-24.json).

개발897 중 history1모듈만 기존 설치209b6e2e와 다르고 새 payload는 b310209f다.
중앙9b591ea4/완료plan64cea37b/head3771f9d5·실제62link 수용은 직전 이력으로 유지한다.
이번 실제 cluster/GPU/source/DB149 작업·설치/반입/CAS0이며 개발 보정을 설치된 것으로
표시하지 않는다. 실행측 공식 공급/호환 수용이 다음이고 중앙 parser/wire·장착 코드가 같아
중앙 CAS/완료62를 자동 반복하지 않는다. 같은 실제 사용자/source/S1·독립 end/fence·정산은 미완료다.

원래 capture 안의 decode pin은 이미 성공한 Raw와 객체 관계뿐이다. 새로운 process가 복구하거나
원래 holder/current/관측 창을 채택할 수 없다. 첫 사용자 뷰의 live-holder guard와 기존 불확실한
Raw 처리·Owned cleanup은 그대로다. 감사 `/tmp/gp-retained-graph.seK6IVpS/audit-reviewed.json`/
133참조와 같은4219 SHA/85통과·새/tmpPG2 정상 teardown/잔여0를 보존했다. 초기 오류/중단
원문도 유지하며 이 ba6c78a0용 시험 driver는 커밋 뒤 최신 소스 시험으로 재생/재라벨하지 않는다.
SQL64/lock/원본11/동결45·역사 Raw/Gap/보존35DB·source365·Unknown/Credit/slot 보호를 유지한다.

## 이력 — 실제62link 단회 종료·소유FD 정리 완료

[실제 결과·다음 개발/시험](../../design/context-unarmed62-actual.md) · [검증](../../evidence/context-unarmed62-actual-2026-10-24.json).

사용자의 추가4지점 포함 직접 응답으로 같은 Spark/helper/prefix의 unarmed62를 단회 검증했다.
62개 수용·miss0·자기 추가FD291개 정리/원래FD집합 복귀·원래driver 종료/exit0이다.
전후 boot1c87abbf/helper UID/restart3·설치897/inode11822858/ABI·제품4/OIDC·완료
plan64cea37b/head3771f9d5·reader/shared Secret은 같다. 새 host 파일/pin/daemon·서비스/
노드/driver/reset·source/키/원문·DB149/보존35DB 접근이나 Unknown/Credit/slot 쓰기0이다.
따라서 이번 효과에 대한 별도 host 원복은 없고 기존 설치·parent는 그대로 보존한다.

감사 `/tmp/gp-context62-actual.vKNyw3AZ/audit-result.json`/108참조에 승인 고정 코드4425byte/
SHA b013debe·원래 PID/birth/session·63명령·실제 결과와 같은4217 SHA/관련133통과가 결속돼 있다.
이 e61f1b74용 일회 guard는 문서 커밋 뒤 재생하지 않는다. 단회 승인은 소진됐으며 과거 pending
false 파일·승인 대기/실패/Raw/Gap은 이력 그대로다. 62 성공을 source 활성화/표본·실제사용자/
물리 반환/fence·정산 권위로 승격하지 않는다. 다음은 기존 source/epoch/holder의 같은 실행과
독립 backing/end/fence·S1/Raw/headACK/복구·비영GPU 중앙정산/다중노드→동일P2/P3다.
완료62/58/비장착/설치/CAS 반복·Unknown 우회0·SQL64/lock/원본11/동결45 보존을 유지한다.

## 이력 — 제품897 유지·로컬 자식 S1 수용·당시 추가4지점 미장착

[실제/로컬 경계·다음 개발/시험](../../design/mapping-context-child-s1-delivery.md) · [검증](../../evidence/mapping-context-child-s1-delivery-2026-10-24.json).

새 TEST1파일 외 제품897·중앙9b591ea4·Spark prefix209b6e2e·완료plan64cea37b/head3771f9d5는
바뀌지 않았다. 이번 실제 cluster/current·DB149 재조회0이며 과거30읽기/DB149를 새실적으로
반복하지 않는다. 로컬 같은 S1 자식 계보71통과는 실제 source/GPU/물리/정산 권위가 아니다.
두 새/tmpPG fixture는 정상 정리됐고 원래 signed Raw/Gap·보존35DB/SQL/lock/동결 자료는 보존한다.
추가4지점 공개4425byte/SHA b013debe/45초 unarmed62 응답은 미수신·실제시도0이다.
응답 후 새HEAD/current/정확한 같은 설치·코드로 진행하고 완료 사전검사/옛58/비장착/설치/CAS는
반복하지 않는다. 새 TEST는 제품 공급물 재빌드 이유가 아니며 1a561958의 일회 TEST driver도
문서커밋 뒤 최신 소스 시험으로 재라벨하지 않는다. Unknown/Credit/slot·역사 Gap 보호는 같다.

## 이력 — Spark897/context ABI 읽기수용·추가4지점 미장착

[정확범위·다음개발/시험](../../design/context-unarmed62-preflight.md) · [검증](../../evidence/context-unarmed62-preflight-2026-10-24.json).

새완료plan64cea37b/head3771f9d5·중앙9b591ea4는그대로다. 같은Spark/helper/current와
prefix209b6e2e/device66306/inode11822858/0700·전체897 SHA·공개context ABI/loaded build·
자기FD복귀를읽기30명령으로확인했다. source365 host키/원문/보존35DB·DB149조회0이다.
옛58/비장착은재실행하지않았다. 새62는setter/resolver4지점의node-global추가장착으로
직접응답요청·미수신/실제시도0이다. 공개4425byte/SHA b013debe/45초unarmed·소유정리·
arm/sample/GPU/source/DB변경0을고정했으며옛V6의다른4hook승인으로대체하지않는다.
응답후에도새HEAD/current/같은코드·설치를대조하고c7dd0a50의/tmp일회guard는재생하지않는다.
완료사전검사/설치/CAS반복·reset재시도/새tenant/SQL/timeoutUnknown우회는하지않는다.

## 이력 — 보정 중앙4개 Ready·새 완료parent와 DB149 보존

[실제 전환·다음 개발/시험](../../design/context-cfg-central-runtime-rollout.md) · [검증](../../evidence/context-cfg-central-runtime-rollout-2026-10-24.json).

중앙4개는9b591ea4/새Pod4·실행/init7·7·Ready/restart0이며 공식CAS5/재검증CAS0이다.
새완료plan `/tmp/gp-cfg-rollout.6EyBHYIw/live-plan/plan.private.json`의논리SHA
`64cea37b8177058cf339ce37346a543787514e01a26a87d30678490432f7a7ea`, 완료head
`3771f9d5e1099be290ef64697c0ad5d3de9d209cdbe2352669c12f2bc6031cda`와 같은디렉터리
runtime-ready.private.json을 다음current 기준으로 사용한다. 옛완료parent/head는 보존한다.
`rotation.previous`가 반환한 상속view를 strict Guard에 넘기지 말고 `checked_plan`의 원래
plan을 사용한다. 읽기감사/보존검사도 Installer잠금을 공유하므로 직렬화·고유로그명을 유지한다.

실제DB149객체/원장/Credit/Unknown/역할/명령 fingerprint 전후동일·대기명령0·원래DB Pod/
OIDC/immutable reader/비release 보존이다. 자기터널2개는 종료했고 DB 쓰기·Unknown해제0이다.
관련324통과는 실제 GPU·source/S1·물리정산·P2사용자여정/P3복구 수용이 아니다.
4210 SHA 기준의/tmp 일회guard는 문서커밋 뒤 재생하지 않는다. 새HEAD/current/승인영향 대조로
같은실행의독립증거/중앙정산을 진행하며 완료공급/CAS/ARM/064/uncordon/RW3는 반복하지 않는다.
보존35DB·SQL001..064/lock/원본11/동결45/역사Raw·Gap/Unknown·Credit·slot 보호를 유지한다.

## 이력 — 새 중앙image 노드 보존·임시UID5개 정리 완료

[실제 반입·정리·다음 공급](../../design/context-cfg-central-node-import.md) · [검증](../../evidence/context-cfg-central-node-import-2026-10-24.json).

새9b591ea4 ref/content는 workstation1에 반입·CPU 수용된 상태로 보존한다. 임시import4개와
smoke1개는 원래UID/내구intent로 정리·API 부재/unknown delete0을 확인했다. 임시Secret/
ConfigMap/정책/Pod만 제거했으며 새node image·옛ref/로컬tar/gzip/저널은 보존·prune0이다.
임시자원 재사용/대체UID 삭제0·artifact ACK/API404의 물리 권위 해석0이다. 임시TLS/pilot
자격은 전용/tmp0700·파일0600의 기존목적지에만 보관하고 원문/자격을 출력·커밋하지 않았다.

전후 중앙4개/DB Pod/OIDC/parent/reader/shared Secret·현재신원은 원래snapshot과 같고
중앙4개는3912a4e0/CAS0이다. DB fingerprint/잔액은 조회하지 않았다. 관련351통과는
source-S1/물리/GPU정산·P3복구 수용이 아니다. /tmp/gp-cfg-central.WMYlKtRZ의bb35001a
guard는 문서 커밋 뒤 재생하지 않는다. 다음 제품CAS/DB보존은 새HEAD/current/역할·영향을
대조하고 완료반입/CPU/ARM/비장착/064/uncordon/RW3는 반복하지 않는다. 보존35DB·SQL001..064/
lock/원본11/동결45·역사Raw/Gap·Unknown/Credit/slot 보호와 P1→동일P2→P3/최종전수/RC를 유지한다.

## 이력 — 보정 ARM 새prefix 보존·임시UID 정리 완료

[실제 설치·정리](../../design/context-cfg-arm-inactive-install.md) · [검증](../../evidence/context-cfg-arm-inactive-install-2026-10-24.json).

Spark의 새prefix209b6e2e/ARM897은 비활성 설치 상태로 보존한다. 자기 Pod/정책 원래UID2개를
조건부 정리/부재 확인했고 ephemeral 업로드 복사본만 제거했다. 원본캡슐·installer는 개발호스트,
새prefix/빈stage는 Spark에 남는다. RO helper의 재개방에서 같은device66306/inode11822858/
root0700·전체SHA/보정CFG·기존34manifest/146parent항목·core5/중앙4Pod/parent/Secret을
확인했다. source365키/원문·보존35DB 접근·새BPF/장착/daemon/GPU/DB/Unknown 변경0이다.
관련296통과는 실제source-S1/물리/GPU정산·P3 복구 수용이 아니다.

/tmp/gp-cfg-arm.nIlDIxQr의9de40ab3 guard는 문서 커밋 뒤 재생하지 않는다. 다음 중앙9b591ea4
공식반입/CPU·역할/보존/CAS는 새HEAD/current와 원래parent/Secret·현재 영향을 대조한다.
중앙3912a4e0는 아직 보정 전이며 완료 설치/uncordon/RW3·비장착 검증을 반복하지 않는다.
SQL001..064/lock/원본11/동결45·역사Raw/Gap·Unknown/Credit/slot 보호와 P1→동일P2→P3/
최종전수/RC 종료 기준을 유지한다.

## 이력 — 새 공급물 보존·실제 설치본은 보정 전

[산출물·다음 실제 공급 조건](../../design/context-cfg-offline-supply.md) · [검증](../../evidence/context-cfg-offline-supply-2026-10-24.json).

/tmp/gp-cfg-offline.h8CZitV1의 AMD/ARM V6·중앙tar/gzip·원래감사/terminal을 보존한다.
새prefix209b6e2e는 실행 호스트에 생성하지 않았으며 기존0fabe6c6/중앙3912a4e0·DB/
source365/Unknown을 변경하지 않았다. 개발호스트 기존image41개도 보존했다.
새AMD wheel-only/중앙image의 보정CFG299/217·전체897 SHA·관련348통과는 실제ARM/
source-S1·GPU 반환/정산·P3 복구 수용이 아니다. 이 cd861b7d용 빌드 guard는 문서 커밋 뒤
재생하지 않는다. 다음 실제 ARM 설치/공식 중앙반입은 새HEAD/current·권한/UID/boot/
parent/Secret·기존 설치 영향과 정확 산출물 해시를 대조한다. 보존35DB·SQL001..064/lock/
원본11/동결45·역사Raw/Gap·Unknown/Credit/slot을 유지하며 첫 배포판은 미완료다.

## 이력 — CFG 보정의 실제 비장착 수락·설치본과 분리

[보정 결과](../../evidence/context-verifier-cfg-correction-2026-10-24.json)와
[원인·다음 개발/시험](../../design/context-unattached-verifier.md)을 먼저 확인한다.
같은 승인 효과 범위로 두 resolver의 중복 점프만 제거한 새91042byte/SHA8b9b82e7을
기존 Spark helper 자기 메모리에서 단회 검증했다. 실제27map/14program 수락·모든 자기FD
close/원래4→4·같은 UID/boot/helper/core5/parent/reader·공용Secret 전후 동일이다.
장착/arm·GPU/host설치/서비스/노드/DB/source365 변경0으로 별도 host 원복은 없다.
원래errno22 packet/감사와 새 수락 증거는 모두 보존한다. 추가 verifier 로그는 수집하지 않았다.

현재 설치prefix0fabe6c6/중앙3912a4e0는 이 제품1모듈 보정 전이다. 새 정확 offline/ARM·
중앙 공급·설치 검증/현재 영향 대조가 다음이며, 원격 메모리 검증을 영구 설치/실제 source
수용으로 부르지 않는다. /tmp/gp-context-cfg.XoXDHMBG의83e91025 guard는 문서 커밋 뒤
재생하지 않는다. source/S1·적격 독립 backing/end/fence·같은 사용자 비영GPU 정산/
다중노드→동일P2/P3·최종전수/RC는 미완료이며 보존35DB·SQL001..064/lock/원본11/
동결45·역사Raw/Gap·Unknown/Credit/slot을 유지한다.

## 이력 — 비장착 실제 거절 후 자기 FD 정리 완료

[실제 검증](../../evidence/context-verifier-actual-2026-10-24.json)과
[정확 결과·다음 진단](../../design/context-unattached-verifier.md)을 먼저 확인한다.
직접 사용자 승인으로 기존91074byte packet을 단회 실행했고 map27개/앞12개 load 수락 후
`resolver:return` errno22에서 중단했다. `resolver:entry`는 미시도이며, 자기FD close와 원래4→4,
같은 Spark/helper UID·boot·core5/완료parent·reader/공용Secret 메모리 일치를 전후 확인했다.
장착/arm/update/pin·GPU호출/reset·서비스/노드/설치/DB/source365 변경이 없어 이 단계에
별도 host 원복은 필요하지 않다. 실패/정리 결과와 원래 packet·terminal은 보존한다.

/tmp/gp-context-actual.47aVu5CB의7950576b용 일회 guard는 이 문서 커밋 뒤 재생하지 않는다.
errno만으로 원인을 단정하지 않으며 제한된 verifier 진단과 원인 기반 보정이 다음 작업이다.
변경된 packet은 기존 승인 바이트와 구분하고 범위/current를 새로 대조한다. 승인이나 부분 load
수락도 source/S1·물리 반환/fence·GPU 정산·후속 장착 권위가 아니다. 보존35DB와
SQL001..064/uv.lock/원본11/동결45·역사Raw/Gap·Unknown/Credit/slot을 유지한다.

## 이력 — 비장착 BPF 직접 승인 대기

[새 사전 검사](../../evidence/context-verifier-current-preflight-2026-10-24.json)와
[정확 범위·재개 조건](../../design/context-unattached-verifier.md)을 먼저 확인한다.
66개 조회는 읽기 증거이고 실제 BPF 결과가 아니다. 별도 범위 승인 전 kernel 동작/다른 helper
우회·새 설치·source/키 회전·GPU reset을 하지 않는다. 승인이 오면 새 HEAD/current guard를
만들며 /tmp/gp-context-current.3ujqKVwh의 e9f5b934용 guard를 재생하지 않는다.
승인 자체도 source/S1·allocation/fence·GPU 정산·후속 장착 권위가 아니다.

## v0.829 후속 이력 — 최신 중앙4개 CAS·DB149 보존 / 관련324 통과

[최신 실제 전환·보존·다음 개발/시험](../../design/mapping-ancestry-central-runtime-rollout.md) · [검증](../../evidence/mapping-ancestry-central-runtime-rollout-2026-10-24.json).

공식 dry-run5 뒤 Secret1+중앙4개 CAS5를 적용했고 새Pod4개·실행7/init7컨테이너의 정확image3912a4e0/Ready/restart0을 수용했다. API pinned TLS health2·자기역할/ACL/PID1 4개·설치15모듈 SHA/계보·DB149객체/원장/Credit/Unknown 전후fingerprint 동일·비release/reader/옛parent 보존이다. 같은4198 SHA의 **5전체파일324수집/324실행/324통과**·972phase·원래exit0/JUnit83.822초·새/tmpPG1 정리/잔여0이며 전체전수/이전결과합산0이다. 초기Ready대기/CAS0·보존보조잠금/로그충돌은 보존했고 최종직렬검사 통과·추가CAS0이다. 새BPF/source-S1/실제GPU정산 수용0이다.

다음 **P1-O3/R2**는 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence·같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드다. 완료한 최신 중앙반입/CAS·Spark 설치·064/uncordon/RW3는 반복하지 않는다. 별도27map/14program 비장착 BPF scope 승인 미수신·우회0이다. 동일P2 공식사용자여정/제한자격/복구→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신 중앙 이미지 실제 반입·CPU 수용 / 관련351 통과

[최신 실제 반입·경계·다음 개발/시험](../../design/mapping-ancestry-central-node-import.md) · [검증](../../evidence/mapping-ancestry-central-node-import-2026-10-24.json).

새 중앙image3912a4e0를 workstation1에 공식 TLS/journal로 반입했고 ref/content·CPU marker/image/exit0/restart0을 확인했다. 자기 역할4개의 schema064/owner/기대5역할 ACL 읽기 검증·임시UID5개 정리·원래 제품4개/DB Pod/OIDC/parent/Secret 보존이다. 같은4196 SHA의 **8전체파일351수집/351실행/351통과**·1053phase·원래exit0/JUnit35.571초이며 초기 sandbox340통과/11실패·보조 코드/로그 충돌·아직실행중 반입 거절은 보존/합산0이다. 제품/TEST/SQL/새PG/전체전수0·제품롤아웃/새BPF/source-S1/GPU정산 수용0이다.

다음 **P1-O3/R2 공급 단계**는 새 current 권한/UID/parent/Secret/역할·영향 대조와 공식 Secret+제품4개 CAS·실제 image/Ready/API·worker/기존 데이터 보존 검증이다. 완료 반입/CPU/Spark 설치/uncordon/RW3 반복0이다. 적격 독립 allocation/backing/end/fence·같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드→동일P2/P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC는 필수 잔여다. 별도27map/14program 비장착 BPF scope 승인 미수신·우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신 ARM 비활성 설치와 소유 UID 정리

[설치·정리·실제 경계·다음 개발/시험](../../design/mapping-ancestry-arm-inactive-install.md) · [검증](../../evidence/mapping-ancestry-arm-inactive-install-2026-10-24.json).

Spark 새prefix0fabe6c6/ARM897은 설치된 상태로 보존한다. 임시 Pod/정책 원래UID2개는 조건부 정리/부재 확인했고 ephemeral 업로드 복사본만 제거했다. 로컬 원본캡슐·installer는 보존하며 빈stage/동일설치inode·전체SHA·기존33manifest/144parent항목·core5/원래 중앙4Pod·parent/Secret을 확인했다. 새 daemon/source/BPF/GPU/DB/Unknown 변경0·source365/보존35DB 접근0이다. 같은4194 SHA/관련260통과·전체전수0이며 새중앙image 반입/전환·P1 실제GPU/정산·P2/P3 복구/최종전수/RC는 미완료다. workstation2 cordon 불필요 답변은 확인했지만 uncordon/RW3는 이미 완료해 중복 변경하지 않는다.

## v0.829 후속 이력 — 최신 준비 산출물과 실행 호스트를 분리

[산출물 경로·SHA·실제/로컬 경계](../../design/mapping-ancestry-offline-supply.md) · [검증](../../evidence/mapping-ancestry-offline-supply-2026-10-24.json).

새 /tmp의 AMD/ARM V6·local image gzip을 보존했다. 새 content prefix0fabe6c6은 **실제 노드에 생성하지 않았고**, 기존37a3a524/중앙 pilot 설치·DB/source365/Unknown을 변경하지 않았다. 로컬 Docker의 기존40image ID도 보존했다. 기본 uv HOME cache 읽기 전용 실패2는 원문을 유지하고 task /tmp cache에서 새 accepted 실행으로 수용했다. 부분 output 채택/기존 archive 덮어쓰기/권한 확대0이다. 관련312통과는 실제 source 재시작·GPU 반환/정산·P3 복구 수용이 아니다. P1 실제 독립 backend/같은 사용자 비영GPU정산·다중노드/정확 current 공급→동일P2/P3/최종전수/RC·첫 배포판 미완료다.

## v0.829 후속 이력 — 사용자 계보 재해석과 실제 복구의 경계

[구현·검증 수준·다음 개발/시험](../../design/mapping-context-user-ancestry.md) · [검증](../../evidence/mapping-context-user-ancestry-2026-10-24.json).

cold Python2개는 같은 합성 Raw를 각각 원래 객체 graph로 재해석했다. 과거 객체/cache를 현재 source·권위로 채택하지 않는다. 로컬 S1 holder 상실 시 view를 거절하고 Raw/Gap을 보존했으며 관련209통과·전체전수/새PG/실제 cluster/source365/Unknown 변경0이다. 개발897 payload 중2모듈은 기존 설치물과 다르며 새 설치/롤아웃0이다. workstation2 uncordon/원래 두 volume healthy/RW3는 이미 완료한 이력으로 반복하지 않는다. 실제 P1 독립 backend·같은 사용자 GPU 정산/다중노드→동일P2/P3 공동복구·무결성/RPO-RTO/최종전수/RC는 미완료다.

## v0.829 후속 이력 — Raw ACK 유실의 로컬 복구 경계

[복구 계약·실제/로컬 구분·다음 개발/시험](../../design/context-raw-cold-recovery.md) · [검증](../../evidence/context-raw-cold-recovery-2026-10-24.json).
commit 후 ACK 유실은 원래 outbox·자격·영수증 조회로 재개한다. source 철회401/archive503을 빈 영수증·정상 ACK·물리 반환으로 해석하지 않는다. 로컬10사례에서 원문/ACK/비영 hold를 보존했고 archive의 같은 파일을 복구한 뒤 재개했다. 관련62통과·새/tmpPG2 최종 정리이며 실제 설치/서비스/DB/source365·Unknown 변경0이다. workstation2 uncordon/RW3는 완료 이력으로 반복하지 않는다. P1 실제 독립 권위/같은 사용자 GPU 정산→동일P2/P3/최종전수/RC는 미완료다.

## v0.829 후속 이력 — ARM897 비활성 설치·정리 완료 / 관련260 통과

[실제 설치·경계·다음 개발/시험](../../design/context-arm-inactive-install.md) · [검증](../../evidence/context-arm-inactive-install-2026-10-24.json).

기존 승인 범위의 Spark 새prefix37a3a524에 공식 ARM897을 단회 비활성 설치했다. CLI27·전체artifact/payload SHA·설치15모듈/39형식·native버전/config·권위FD 없는 frontend 예상exit2를 수용했다. 임시 UID2개 부재·정리 전후 같은inode/빈stage·기존32manifest/parent항목·core5/원래 중앙4Pod/컨테이너 영수증을 보존했다. 새 BPF/장착/arm/source/키/daemon/GPU/DB 변경0이다.

최종 **6전체파일260수집/260실행/260통과**·780phase·원래exit0/JUnit23.226초·정적1파일 통과다. 초기178중2실패는 명시 old062 AST 계약을 반영하도록 TEST1만 보정했다. 추가readback namespace 오류/exit1·안전진단도 보존하고 정확 namespace로 전체검사를 통과했다. 각4184 SHA 전후동일·cohort 사이 TEST1차이/제품897·native·installer·lock동일·재설치0/전체전수0/과거합산0이다.

다음 **P1-O3/R2**는 적격 독립 allocation/backing/end/fence·실제 원래 실행창과 같은 source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드다. 별도 비장착 BPF scope 승인은 미수신·우회0·수신 후 새 HEAD/current·동일packet이 필요하다. 완료한 ARM897/중앙반입/4CAS/064/uncordon/RW3 반복0이며 동일P2→P3 무결성/공동복구/RPO-RTO/최종전수/RC가 남아 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 중앙4개 CAS 전환·DB149 보존 / 관련324 통과

[실제 전환·경계·다음 개발/시험](../../design/context-central-runtime-rollout.md) · [검증](../../evidence/context-central-runtime-rollout-2026-10-24.json).

공식 내구 전이로 Secret1+제품4개 UID/RV CAS5건을 적용했다. 새 Pod4개·실행7/init7컨테이너의 정확 image/restart0·자기 DB역할4개/PID1·API TLS health2·설치15모듈/39형식을 수용했다. 실제 DB149객체·원장/Credit/Unknown/graph/역할/명령 fingerprint 전후동일·원래 OIDC/reader/비release/옛 parent 보존·재검증 같은 완료head/CAS0이다. 새 BPF/source/S1/GPU/정산 수용은 아니다.

관련 **5전체파일324수집/324실행/324통과**·972phase·원래exit0/JUnit183.279초/source4182동일·새/tmpPG1 정리/잔여0이다. API역할의 전체snapshot 거절·사후 adapter 잠금/상속view 실패를 보존하고 권한/Guard 완화0·전체전수0·이전351/312 합산0이다.

다음 **P1-O3/R2**는 실행측 정확 문맥 공급/current·적격 독립 allocation/backing/end/fence와 같은 실제 source/S1/Raw/archive/headACK/유실·재전송·재시작/비영GPU 중앙정산·다중노드다. 완료한 중앙반입/4CAS/064 migrate/bootstrap/uncordon/RW3는 반복하지 않는다. 별도 비장착 BPF scope 승인은 미수신·우회0이며 이후에도 새 HEAD/current·동일packet이 필요하다. 동일P2→P3 무결성/공동복구/RPO-RTO/동시/in-flight/최종전수/RC는 남고 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 실제 노드 image·CPU 수용 / 관련351 통과

[실제 공급·경계·다음 개발/시험](../../design/context-central-node-import.md) · [검증](../../evidence/context-central-node-import-2026-10-24.json).
기존 schema064·runtime4역할/5역할 ACL을 읽기 검증했고 새 image를 workstation1에 반입했다. 공식 CPU smoke의 marker/새 image ID·exit0/restart0과 임시 UID5개 부재를 수용했다. artifact ACK는 source/S1 ACK나 물리 권위가 아니다. 제품4개는 기존 이미지·Secret/DB/parent 보존·롤아웃0이다.
관련 **6전체파일351수집/351실행/351통과**·1053phase·원래exit0/JUnit327.034초·source4180동일·새/tmpPG 정리/잔여0이다. 초기 adapter 역할1실패·즉시부재 가정2실패·추가빈정리 거절을 보존하며 전체전수0/이전312 합산0이다.
다음 **P1-O3/R2**는 새 current guard의 공식 Secret+제품4개 CAS 전환·Ready/image/API/worker·보존 검증이다. 이미064인 migrate/bootstrap·완료한 uncordon/RW3/반입을 반복하지 않는다. 별도 비장착 BPF 승인은 미수신·우회0이다. 적격 독립 backing/end/fence와 같은 실제 source/S1/Raw/headACK/비영GPU 중앙정산/다중노드→동일P2→P3 복구/무결성/RPO-RTO/최종전수/RC가 남고 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 897파일 offline·중앙 image 준비 / 관련312 통과

[공급 계약·실제 경계·다음 개발과 시험](../../design/context-offline-central-supply.md) · [검증](../../evidence/context-offline-central-supply-2026-10-24.json).

동일 제품897파일을 wheel7·AMD/ARM native 각3개·공식 V6 캡슐과 새 중앙 후보 image에 공급했다. AMD 새 offline 환경과 격리 image에서 각각 CLI27/import42/복구help3을 검증했고 image의 문맥15모듈 SHA·39frame 형식도 확인했다. 실행 클러스터 반입·설치·롤아웃·새 BPF/source/GPU/DB 변경은0이다.

최종 관련 **7전체파일312수집/312실행/312통과**·936phase·원래exit0·정적3파일 통과다. 빌드/시험 source4178은 각각 전후 동일하지만 사이에 TEST3 차이가 있으며 제품897/native/lock은 같다. 최초 환경 실패·204중1/312중3 실패·의도적 압축/대기queue exit143과 부분 파일을 보존했고 정상 압축 최종화는 exit0이다. 이전287/473 등 합산0·전체 프로젝트 전수/DB fixture0이다.

다음은 새 산출물의 현재 권한/UID/boot·parent/Secret·schema/DB역할·4지점 영향 대조와 공식 실제 공급 수용이다. 별도 비장착 BPF scope 승인은 아직 미수신이며 우회0·승인 후에도 새 HEAD/current guard와 동일packet이 필요하다. 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence와 같은 실제 사용자/source/S1/Raw/archive/headACK/재전송·재시작/current·비영 GPU 중앙 정산·다중노드 → 동일P2 → P3 무결성/복구/RPO-RTO/최종전수/RC는 필수 잔여다. SQL001..064/lock/원본11/동결45·보존35DB·역사 Raw/Gap·source365·Unknown/Credit/slot을 유지하며 **첫 배포판 미완료**다.

사용 가능한 gzip은 /tmp/gp-context-supply.PfkvYBci/image-finalization/runtime.tar.gz(SHA a6c67d08...,132259456byte)이다. image-current/runtime.tar.gz는 의도적 중지143의 미완성 보존 파일이므로 반입하지 않는다. 원래 native19503은 중단 없이 exit0, 대기queue34517은 자식 생성 전143, 이미지 최종화21966은 exit0이다. 기존 설치·parent/source365·Unknown·두 PVC·클러스터는 변경0이다.

## v0.829 후속 이력 — context verifier287·현재성27 확인·실제 BPF 승인 대기

[구현·실제 경계·다음 개발과 시험](../../design/context-unattached-verifier.md) · [검증](../../evidence/context-unattached-verifier-2026-10-24.json).
기존6/10 plan을 보존한 명시 context27map/14program을 구현했다. 관련6전체파일287수집/실행/통과(신규75)·861phase·원래exit0/JUnit47.240초/경고2/source4176동일·정적2/1 통과·전체프로젝트전수/DB0이다. 모든map/load실패·현재성/변조·동시2/4·cold 재시작 거절을 검증했으며 예비/이전473 합산0이다.
실제 현재권한/UID/boot·parent/Secret/core5 조회27명령exit0 뒤, 공개91074byte 코드의 자기메모리 비장착 BPF 실행은 자동검토가 별도 승인 범위로 판단해 프로세스 생성 전 거절했다. 원격BPF실행/새hook/GPU/설치/운영DB/source 변경0·정확범위 승인 요청·우회0이다. 다음은 승인 후 새HEAD/current/동일packet 단회 검증이며 독립적인 정확offline/중앙39 준비는 계속한다. P1 적격 독립allocation/backing/공유·위임/deferred/GSP/end/fence·같은 실제 source/S1/Raw/headACK/비영GPU정산·다중노드→동일P2→P3 무결성/복구/RPO-RTO/최종전수/RC는 필수 잔여다. Unknown/Credit/source365/보존35DB·SQL001..064/lock/원본11/동결45·역사Raw/Gap 보존·첫 배포판 미완료다. 아래 진행/미공급 표기는 시점 이력이다.
대상은 기존Spark/helperUID5a209c69/boot1c87abbf/restart3이며 추가권한/노드변경0이다. 요청효과는 빈map27/value359944byte·비장착load14/임시FD41 정리뿐이고 kernel/JIT/CPU 부가비용은 미측정이다. 실제 실행은 승인 수신 및 새current 확인 전 시작하지 않는다. 완료cordon/복제복구 질의·추가reset은 반복하지 않는다.

## v0.829 후속 이력 — mapping 통합473·실제 환경은 보존

[구현·실제 경계·다음 개발/시험](../../design/mapping-context-s1-integration.md) · [검증](../../evidence/mapping-context-s1-integration-2026-10-24.json).
같은Git 후보63ff9ab3의 로컬S1/user/중앙 전달·473통과/정적34/15/전용tmpPG 정리를 수용해 b40eb0bb 위에 통합했다. 새39 parser/생산자의 실제 설치·BPF/4지점 장착·GPU/NVML/ioctl/서비스/권한/운영DB/PVC/source 변경0이며 기존설치894/중앙image는 그대로다. 실제 end/fence/정산을 수용한 것이 아니다. 다음효과전에는 새current/UID/boot/권한/정확산출물과 setter/resolver4지점·추가value13856/mmapthread512/trace128byte·미측정kernel/CPU영향을 기존승인과 대조한다.
workstation2 uncordon/원래 DB·archive healthy/RW3는 완료 이력으로 중복변경0·무결성/RPO-RTO 수용과 구분한다. 보존35DB 접근/시작/migrate0·SQL001..064/lock/원본11/동결45·역사Raw/Gap/Unknown·Credit·slot/source365 보존·키/원문반출0이다. 로컬증거는 `/tmp/gp-context-integration.eESKkhrR`에 있고 문서 전감사/두원래terminal·실패를 보존한다. P1 적격독립backend/실제같은source/GPU정산/다중노드→동일P2/P3/최종전수/RC는 여전히 필수다.

## v0.829 후속 이력 — main454 보정·추가 실제 변경 없음

[실제/로컬 경계·후보·다음 개발/시험](../../design/original-resource-decode-identity.md) · [검증](../../evidence/original-resource-decode-identity-2026-10-24.json).
원래454/1362phase/exit0/4157SHA동일·새/tmpPG 정리·정적4/3 뒤 main 보정을 기록했다. 별도 실제 읽기3조회108명령exit0·공개module3184byte/796명령 분석이며 새BPF/GPU/NVML/ioctl/서비스/권한/설치/DB/PVC 변경0이다. 기존 승인 helper의 UID/boot1c87abbf/restart3/module/parent·Secret/core5를 대조했지만 이것은 원래source/S1·물리/정산 수용이 아니다.
workstation2 cordon 유지 불필요 답변은 이미 처리해 원래 DB/archive healthy/RW3·3노드이며 중복 uncordon/복제 정책 변경0이다. 무결성/RPO-RTO 수용과 구분한다. 공개 후보 백업은 ignored `.local/development-candidates/context-capture-v0829-b2790516/`이고 새 모드 coherent 통합은 `/tmp/gp-context-integration.eESKkhrR/HANDOFF.md`를 따른다. source365키/원문 읽기·반출0·보존35DB 접근/시작/migrate0·SQL001..064/lock/원본11/동결45/역사Raw·Gap/Unknown·Credit·slot 보존이다. 다음 실제 효과 전 새current/권한/UID/boot/정확 산출물과 setter/resolver4지점·map/CPU영향을 기존 승인과 대조한다. P1 실제 정산/다중노드→동일P2/P3/최종전수/RC는 남는다.

## v0.829 후속 이력 — Spark 새894 비활성 설치·임시58 정리 완료

[실제 영향·실패/복구·다음 개발/시험](../../design/joint-vma-verifier-and-offline-install.md) · [검증](../../evidence/joint-vma-verifier-and-offline-install-2026-10-24.json).
현재권한·같은Spark/helperUID·boot1c87abbf/restart3/kernel7.0.0-1019/driver580.178.04·module·parent/Secret/core5를 전후 대조하고 기존승인 hostPID/AppArmor Unconfined/CAP3/RO root/정확RW parent 범위로 공식ARM894를 새prefix0400295b에 단회 비활성 설치했다. 임시PodUID68504c27/정책UID0e5a0172는 원래UID 조건부 정리/부재·prefix와 빈stage 보존이다. 두 inode일치는 모두 정리 후 관측이며 정리 전 pin은 없다. 기존31설치/제품5개 UID/spec/image/Ready/parent는 유지했다.
실제18map/10program unattached 수용 뒤 설치prefix whole58을 unarmed로 장착/검증/정리·원래FD집합 복귀했다. 신규node-global4지점·추가value24128+trace128byte는 기존승인과 대조했고 총kernel/perf/JIT/CPU비용 측정은 아니다. source/key/daemon·GPUcompute/NVML/ioctl/reset·driver/service/node/RBAC/DB/PVC/Unknown/Credit/slot 변경0·중앙image전환0이다. 최초빈이름/O_EXCL로그충돌을 보존하고 기존helper 사후읽기로 마쳤으며 재설치/loader재시도0이다. SQL001..064/lock/원본11/동결45/보존35DB·역사Raw/Gap/source365 보존·source365키/원문 읽기/반출0이다. workstation2 uncordon/RW3는 완료이력으로 반복하지 않았다.
다음 효과 전에는 새current/UID/boot와 정확중앙37frame공급/CAS·독립backend 영향을 대조한다. P1 같은원래source/S1/Raw/headACK/적격end/fence/비영GPU정산/다중노드→동일P2→P3 공동복구/무결성/RPO-RTO/최종전수/RC는 미완료다. unarmed/새boot를 물리반환·fence·과거Unknown해제로 사용하지 않는다.

## v0.829 후속 이력 — main 통합 완료·실제 환경 변경 없음

[통합/보존·다음 개발/시험](../../design/joint-vma-main-integration.md) · [검증](../../evidence/joint-vma-main-integration-2026-10-24.json).
원래495 감사/커밋 뒤 후보를 통합했고 같은4151SHA의514통과·정적32/15·새/tmpPG1 정리/잔여0을 수용했다. 이번 cluster/host/GPU/BPF/권한/설치 변경0·전수0이며894payload 입력은 빌드/설치 증거가 아니다. workstation2 uncordon/원래DB·archive RW3와 공개ABI는 완료 이력으로 반복하지 않았다. 보존35DB/SQL001..064/lock/원본11/동결45·역사Raw/Gap/source365/Unknown/Credit/slot 보존이다. 다음 실제 효과 전에는 현재 환경/권한/UID/boot/정확894산출물과 node-global4지점 영향을 기존 승인과 대조하고, 같은 사용자/source/GPU 정산·다중노드/P2/P3를 검증한다. 아래 미병합 표기는 이력이다.

## v0.829 후속 이력 — 순수 해석 실패 경계·환경 보존

[보정/시험·다음 단계](../../design/joint-vma-pure-decode-scope.md) · [검증](../../evidence/joint-vma-pure-decode-scope-2026-10-24.json).
실제 cluster/host/GPU/BPF/PG 쓰기 없이 순수 decode_joint만 보정했다. 전후 live current/PID/thread/수명·원래Raw/불확실성을 유지한다. 로컬149통과·계측 SIGSEGV 원인 미확정/재시도0이다. 보존35DB/SQL001..064/lock/원본11/동결45·source365/Unknown/Credit/slot 보존이다. workstation2 uncordon/RW3·실제 dup/free ABI는 완료 이력으로 반복하지 않는다. main 원래495 감사 전 main변경0·이후 병합/combined검증 및 실제 backend/source/GPU/P2/P3는 남는다.

## v0.829 후속 이력 — 기존 helper RO 검사·환경과 원래 회귀 보존

[실제 사전조건/영향·다음 작업](../../design/original-vma-joint-s1.md) · [검증](../../evidence/original-vma-joint-abi-2026-10-24.json).
같은 승인 Spark UID3b7cf6ae/helperUID5a209c69·boot1c87abbf/restart3·kernel7.0.0-1019/driver580.178.04·parent/Secret/core4와 현재권한을 전후 대조했다. 새 목적지/권한 없이 공개 검사만 자기 Python 메모리에서 실행했고 host파일/서비스·BPF/map/hook·GPU/NVML·운영DB/Unknown/source키/원문 변경0이다. dup/free BTF 원형과 moduleSHAb6ec4003/build5a0ca94e를 실제 수용했지만 새 후보 설치·source/S1/물리권위는 아니다. 이번 pytest/전체/PG0·보존35DB0·후보/main SHA 보존이다. workstation2/RW3 조치는 반복하지 않았다. main 원래495 terminal/감사/커밋 뒤 후보를 합쳐 검증하고 적격 독립 backend와 실제 같은 source/GPU 정산/다중노드/P2/P3를 이어간다.

## v0.829 후속 이력 — 같은 Git의 joint 후보·실제 환경 무변경

[후보/영향/미완료·다음 작업](../../design/original-vma-joint-s1.md) · [검증](../../evidence/original-vma-joint-s1-2026-10-24.json).
후보 작업 트리는 `/tmp/gp-vma-dup.tajEnoK9/worktree`, 로컬 브랜치는 `codex/vma-joint-s1-20261024`다. 새 프로젝트/agent/git init·실제 node/helper·클러스터/driver/서비스·BPF load/hook·운영DB 변경0이다. 새 source365 key/raw 반출·Unknown/Credit/slot·역사 서명 Raw/Gap 변경0·SQL001..064/lock/원본11/동결45/보존35DB를 보존했다. 로컬 API/archive 시험의 최종PG1/사전2는 새/tmp Unix-socket fixture만 쓰고 모두 정리했다.
main은 원래495 회귀가 고정한4132SHA/보정3파일·HEAD를 유지하므로 후보 미병합이다. 원래terminal/감사 후 그 보정 커밋→후보 병합/기존15시험 보존·combined검증을 먼저 한다. 후보의 clean은 main clean이 아니다. `/tmp` 산출물을 임의 삭제하지 않는다.
실제 workstation2 uncordon·원래 DB/archive healthy/RW3는 이전 수용 그대로이며 이번 변경/재검사0이다. 새 joint 모드 실제 공급·원래 source·전향 실행창은 아직 수용 전이다. 신규 node-global dup/free4지점의 map값 증가24128byte/추가 trace128byte와 별도 커널 overhead·ABI/현재권한/UID/boot를 기존 승인과 대조해야 하며 이를 GPU backing/end/fence 권위로 취급하지 않는다. 적격 독립 backend/같은 GPU 정산·다중노드/P2/P3가 남는다.

## v0.829 후속 이력 — 양 노드 새 gate 비활성 설치·원래 환경 보존

[정확 산출물/영향/실패와 정리](../../design/nvml-architecture-gate-actual-install.md) · [검증](../../evidence/nvml-architecture-gate-actual-install-2026-10-23.json).
현재 e7ab293 산출물은 양 노드 각각 prefix75d7d814에 **실제 설치**됐다. AMD capsule d672d289/manifest d9d4a2a3/device64512/inode2401297, ARM capsule4032cc5c/manifest6372f80b/device66306/inode11796482다. 각 root0700·artifact45/payload891 SHA·같은 inode 재개방을 확인했다. 기존 workstation29/Spark30설치/parent·중앙 제품5개/core4/완료parent/reader Secret을 보존했고 중앙image/source binding/primary 설정·daemon/source/key/hook0이다. 임시 Pod/정책4개 원래UID 삭제/부재·emptyDir 전송 복사본 제거, 로컬 capsule/installer 및 새 prefix·빈 stage는 보존했다.
TITAN 실제 arch6은 원래 privileged RO helper에서 ALL 전 거절/metadata 종료했고 비privileged 설치 Pod 실패를 원인 확정/권한 요구로 바꾸지 않았다. Spark NVML/ALL·compute/reset/driver/서비스·reboot0이다. workstation2 Ready/uncordon 및 원래 DB/archive UID/spec·engine/replica의 healthy/RW3를 GET-only 재확인했다. 이번 DB/보존35DB 접근·Unknown/Credit/slot 변경·source365 반출0이며 새 Credit 잔액 조회0이다. 다음은 적격 독립 backend/원래 source 실행창·같은 GPU 정산/다중노드→동일P2→P3 실제 무결성/공동 복구/RPO-RTO/최종 전수/RC다.

## v0.829 후속 이력 — 두 GPU metadata·새 반환 gate는 개발 소스만

[정확 현재 조건/실제 경계](../../design/nvml-physical-architecture-eligibility.md) · [검증](../../evidence/nvml-physical-architecture-eligibility-2026-10-23.json).
기존 승인 두 helper의 현재 node/helper UID/boot/spec/status·권한과 완료 parent/Secret/core4를 대조해 NVML version/count/architecture만 읽었다. Spark580.178.04 arch10/library73708070·TITAN610.43.02 arch6/library2dc828b3·metadata session 종료/원래 driver exit0·38명령exit0이다. ALL 재호출/새 실행·compute/reset·source key/raw 반출·host/배포/운영DB 변경0이며 이번 Credit 잔액 재조회0이다.
새 architecture9/10·ALL 전후/current gate는 개발 소스에만 있다. 기존 실제 ARM891 prefix9f9ca35e/중앙image를 새 검사 통과로 표시하지 않는다. Spark의 같은 exact R580 ALL 한계와 TITAN의 현 NVML v1 적용 범위 밖 조건은 더 높은 권한/자동 OS 교체/추가 reset으로 해결됐다고 하지 않는다. 다음 적격 독립 backend와 정상 admission/원래source FD 창·같은 실행 정산/다중노드를 먼저 수용한다. 보존35DB/SQL001..064/lock/원본·동결·역사 Raw·Gap/Unknown/Credit/slot/source365는 그대로다.

## v0.829 후속 이력 — 새 boot ARM891 비활성 설치·원래 환경 보존

[정확 대상·설치/정리/실제 clone 경계](../../design/owned-vma-clone-actual.md) · [검증](../../evidence/owned-vma-clone-actual-2026-10-23.json).
같은 Spark node/helper UID·boot1c87abbf/restart3·현재 권한/승인 hostPID·CAP·RO root/RW parent·완료 parent/Secret/core4를 대조했다. 후보 SHA34d6d91f/manifest2993f992의 prefix9f9ca35e는 이제 **실제 설치**됐다(device66306/inode11665410). 기존29개 prefix/parent와 중앙image/generation19를 유지했고 새 daemon/source/키/hook0이다. 임시 Pod/정책2개 원래UID 삭제/부재·빈 stage·동일 inode 재개방을 확인했다.
실제 자기 clone에서 부모 정리 후 자식 생존→exit86/FD3→3를 수용했지만 원래 actor/source/callback/GPU 반환/fence는 아니다. 추가reset/reboot/driver·서비스/DB/Unknown 변경0·source365 반출0·보존35DB/SQL001..064/lock/원본/동결/서명 원문 보존이다. 사후 원래 두 volume healthy/RW3·제품5개/Unknown180/quota2/2를 확인했다. 다음 P1 원래source FD 창/독립증거·같은 실행 Raw/ACK/GPU 정산·다중노드→동일P2→P3 실제 무결성/공동 복구/RPO-RTO/최종 전체 회귀/RC다.

## v0.829 후속 이력 — workstation2 uncordon·원래 두 volume 복제 복구

[실제 변경/원래UID/실패 이력](../../design/longhorn-replica-placement-diagnosis.md) · [검증](../../evidence/longhorn-third-replica-restoration-2026-10-23.json).
사용자가 cordon 불필요를 확인했고 node UIDac30ad63/current권한/Ready/RV/fullspec CAS로 unschedulable 한 필드만 해제했다. 일반 Pod scheduling도 열리며 Longhorn이 기존disk에 자동 block 복사했다. direct taint/host/DB SQL/PVC/전역 정책/replica 수 변경0·설정3 유지다. 원래 DB/archive UID/spec·engine·기존4replica와 core4/parent/Secret·control-plane Pod UID/상태를 보존해 healthy/RW3/각3노드를 확인했다. 사후API 읽기에서도 Unknown180/quota2/2는 유지됐다. 옛 cordon 질의/해당 degraded 상태는 이력이지 현재 장애가 아니다.
[최신 보정 offline 후보](../../design/p1-current-admission-and-corrected-candidate.md)는 /tmp/gpf.VIDipszx/capsule-arm64/inputs.tar(SHA34d6d91f/manifest2993f992)이고 계산prefix9f9ca35e는 host에 생성하지 않았다. 실제 ARM890/중앙image는 그대로다. source365 반출/추가reset/GPU/Unknown 쓰기0·보존35DB/SQL001..064/lock/원본/동결/서명 원문 보존이다. 실제 데이터/archive end-to-end·backup/복구/RPO-RTO와 P1 원래source/FD 창·독립 증거/비영GPU 정산→동일P2/P3는 남는다.

## v0.829 후속 이력 — workstation2 기존 cordon·복제 배치 경계

[정확 node/volume·원인·조치 영향](../../design/longhorn-replica-placement-diagnosis.md) · [검증](../../evidence/longhorn-replica-placement-diagnosis-2026-10-23.json).
workstation2의 Kubernetes UIDac30ad63/Longhorn UIDb33f4731·control-plane/etcd·Ready지만 spec.unschedulable=true/NoSchedule은6월11일 기록이다. disk 여유/allowScheduling/Ready가 있어도 cordon 제외=true와 node anti-affinity가 세 번째 replica를 막는다. 사용자에게 기존 의도를 질의했고 cordon/taint/Longhorn 전역/replica 수·디스크·host·DB/PVC 변경0이다. uncordon은 일반 Pod, 전역 정책 변경은 다른 volume와 etcd I/O에도 영향이 있으므로 두 PVC만의 원복으로 취급하지 않는다. 두 volume RW2/degraded·무결성 미수용·보존35DB 접근0·원본/lock/서명 원문/Unknown 보존이다. 이번 admission/current Credit 재조회0이다.

## v0.829 후속 이력 — 새 boot 설치 파일 읽기 대조·전송 경로 보정

[실제 읽기·환경/권위 경계](../../design/first-input-stdin-transport.md) · [검증](../../evidence/first-input-stdin-transport-2026-10-23.json).
새 boot1c87abbf에서 기존 helper/현재 exec 권한과 ARM890 prefix의 manifest/payload890·현재 PID1/kubelet·core4/parent/Secret 전후 보존을 읽기 확인했다. 긴 exec 코드의 nginx414는966바이트 SHA 고정 launcher/stdin으로 해결했으며 nginx/RBAC/host/PVC/DB/설치 변경0이다. `state/native-runc` 없음은 owner/FD가 아니며 옛 receipt·원래 Close/물리 반환/fence를 재구성하지 않는다. 설치 clone 보정/ARM891 공급0·source365 반출0·보존35DB 접근0·SQL001..064/lock/원본/동결/Raw·Gap·Unknown 변경0이다. 직전 storage RW2/degraded는 전체 건강·무결성 미수용으로 유지한다. 다음 정상 admission 가능한 원래 FD 보유/source 실행창과 P1 실제 연결·P3 storage/복구 검증이다.

## v0.829 후속 이력 — 새 boot 복구·원래 operand3 원복 완료

[현재 복구·실제/미수용 경계](../../design/spark-recovery-and-operand-restore.md) · [검증](../../evidence/spark-recovery-and-operand-restore-2026-10-23.json).
기존 SSH/같은 Spark UID·Ready True·실제 새 boot1c87abbf에서 GPU580.178.04 identity query와 서비스4 active를 확인했다. 직접 reboot/reset·서비스 restart 없이 원래3라벨 CAS 원복/새 operand3 Ready·core4/parent/Secret 보존을 검증했다. 옛 reset 결과는 여전히 미확정이며 옛 boot/프로세스/서명 receipt를 새 boot에 채택하지 않는다. root binary SHA는 같지만 설치 prefix 전체 재검증/새 clone 코드 공급은 하지 않았다.
DB/archive volume은 기존 UID·Bound·workstation1 attached·각 RW2이지만 degraded(설정3), Scheduled=False 디스크 가용 실패 조건이다. replica/디스크/PVC/DB 직접 변경0·무결성/RPO/RTO 미수용이다. 보존35DB/SQL/lock/원본·동결·역사 원문·Unknown을 변경하지 않았고 source365 반출0·새 PG/ARM891 설치0이다. 다음은 새 boot current/source·전향 실행창의 P1 실제 연결과 P3 storage scheduling/복구 수용이다.

## v0.829 후속 이력 — Spark 현장 복구 필요·operand3 중지 상태

[정확 대상·미원복 상태·복구 순서](../../design/spark-gpu-reset-interruption.md) · [검증](../../evidence/spark-gpu-reset-interruption-2026-10-23.json).
승인된 공식 reset1회 intent 뒤 실제 terminal 없이 Spark Ready Unknown·10.1.92.13 SSH timeout이다. 자동 reboot·직접 sysfs/bus reset·driver 교체·추가 reset은 하지 않는다. 현장 화면/전원·복구 결과를 사용자에게 요청했다. gdm/Ollama/persistenced는 마지막 확인에서 inactive이며 restart 미확인이다. device-plugin/GFD/DCGM exporter의 원래 true 라벨3개는 현재 false·원복 미시도다. root-owned 원래 명령·UID/RV·운영 이력은 `/tmp/gp-spark-reset.iMNJsIQl`에 보존했다.
접근 복구 후 실제 boot/driver/GPU·RKE2/스토리지/제품 영향을 확인하고 필요한 서비스 원복과 원래 라벨 CAS/operand3 Ready를 검증한다. 과거 reported boot·Pod 부재·새 부팅을 원래 handle/물리 반환/fence로 쓰지 않는다. 중앙 core4/parent/Secret 사후 API 보존은 확인했지만 DB/volume 무결성 수용은 아니다. 보존35DB/SQL/lock·역사 원문 변경0·source365 반출0·새 DB/ARM891 설치0이다.

## v0.829 후속 이력 — 후보891은 개발 호스트 /tmp에만 보존

[정확 산출물·현재/실제 경계](../../design/vma-offline-startup-candidate.md) · [검증](../../evidence/vma-offline-startup-candidate-2026-10-23.json).
고정 ARM891 후보는 `/tmp/gp-vma-frontier.8oapBQmT/capsule-arm64/inputs.tar`에 있고 실제 host에는 설치하지 않았다. 후보 prefix0671e649는 계산값일 뿐 생성/채택하지 않았다. 공식 startup은 현재 probe 소스를 packet으로 봉인하므로 이 보정만을 위한 중앙/host 재설치는 불필요하다. source4109/도구161/upstream1409·보존35DB/SQL/lock/원본·동결/서명 Raw/Gap·Unknown을 보존했고 실제 cluster/GPU/source365 반출0이다. 다음 실제 입력/window·독립 증거/위험 분리와 단회 공급을 현재 권한/영향 범위로 대조한다.

## v0.829 후속 이력 — 공식 VMA 진입 보정·환경 경계

[현재 구현·보존·다음 실제 조건](../../design/first-vma-observation-preflight.md) · [검증](../../evidence/first-vma-observation-preflight-2026-10-23.json).
관련303통과는 로컬 TEST metadata/native/VMA와 원래 로컬 journal 회귀다. 기존 root-owned devsafe Python을 사용했고 production 소유자/current 검사를 낮추거나 실행파일을 chown하지 않았다. 실제 cluster/host/GPU/source·DB·Unknown/Credit/slot 변경0·새 코드 미설치·source365 반출0이다. 보존35DB/SQL001..064/uv.lock/원본11/동결45·기존 서명 Raw/Gap을 유지했다. 다음 실제 작업은 현재 권한·유효한 원래 실행창/적격 독립 증거·위험 분리와 정확한 산출물을 대조하며, 옛 S1 재구성/만료 reader 갱신으로 대신하지 않는다.

## v0.829 후속 이력 — 원래 실행창 현재 조회·clone 수명 로컬 구현

[계약·현재/로컬 경계·다음 개발/시험](../../design/owned-vma-clone-lifetime.md) · [검증](../../evidence/owned-vma-clone-lifetime-2026-10-23.json).

완료 parent/Secret/reader SA·core4 UID/spec/Ready와 원래 binding의 현재 API를 읽기 확인했다. reader 만료·LWS 부재·해당 namespace StatefulSet0/Pod0이며52명령exit0·외부 변경0이다. 이는 native/S1 owner 부재·물리 반환/fence의 증거가 아니다. 원래 보유 객체/Close를 확보하지 않고 옛 S1 재구성·arm·TokenRequest/Secret/CAS·Unknown 우회를 하지 않았다. 논리 plan identity0a63e6d2와 file SHA f69f6ecf를 구분한다.

독립적으로 필요한 고정 clone/open 수명 제공자를 구현했다. 기존 자기 Mapping의 단회 fork·원래 pidfd/pipe 신원·Ready 뒤 부모 정리/자식 생존→원래 exit86/단회 wait를 사용한다. 초기/직전 thread·현재성 전후 mapping/부모 close·foreign PID/TID/FD교체·유실 효과/새 wrapper 재시도를 거절하고, 자기 child 강제 정리는 실패로 남긴다. 명시 clone=True·기본 False·자식의 명시 GPU ioctl/데이터 접근·새 source/회계기/SQL/API0이다. 실제 callback/backing/물리/정산 flags는 false다.

최종5개 전체 TEST 파일 **270수집/270실행/270통과**(신규39/기존231)·810phase·JUnit1.726초·원래 pytest/driver exit0·실패/오류/skip0·경고2·정적검사 통과다. IPC 정리를 mapping admission과 분리하고 원래 fork receipt만 wait하도록 보강했다. 실제 로컬 fork/IPC/pidfd와 TEST mapping이며 실제 GPU clone/source-S1 수용이 아니다. 보정 전9파일393통과·후보124/138/145/중간268은 별도 보존/합산0·전체 프로젝트0·DB fixture0·source4106/도구161 동일이다. **새 clone 코드 미설치·이번 실제 GPU/관측 작업0**이다.

다음 **P1-O3/R2**는 유효한 원래 보유 객체/독립 allocation/fence 또는 구체 위험 분리·정확한 새 산출물로 prospective 실행창을 확보한 뒤 **arm 후 새 file birth·mmap/clone/open/close→같은 사용자/source/epoch/holder·native seal/Raw COMMIT/archive/head/ACK/유실/재전송/current**다. 단독 helper/만료 reader 갱신을 source 수용으로 대신하지 않는다. 적격 backing/GSP end/fence·같은 LWS/GPU 비영 정산/다중노드·P2 동일 설치·P3 복구/in-flight/최종 전수/RC가 남으며 **첫 배포판 미완료**다. 보존35DB/SQL/lock/원본·동결/Raw/Gap·Unknown/Credit/slot·source365를 보존했다.

## v0.829 후속 이력 — 자기 CPU VMA 실제 성공·소유 정리 수용

[실제/로컬 경계·다음 개발/시험](../../design/owned-rm-map-direct-actual.md) · [검증](../../evidence/owned-rm-map-direct-actual-2026-10-23.json).

실제 진단 status0/flags03008000·불일치 flags만과 NVIDIA sysmem DIRECT bit15 분기를 대조해 cache-only 기대값을 정확03008000으로 보정했다. 임의 mask·다른값 허용·재시도·회계 변경0이다. 보정71baa2e/source4100·ARM890 공식 offline 설치/CLI27/import16·native smoke·임시UID2정리·같은 inode 재개방·기존28설치/제품5개 UID/spec/image/Ready 보존을 확인했다. 별도 앞선 진단 임시2개도 정리했고 각 prefix/산출물은 보존했다.

설치 제품의 단회 **실제 EINVAL negative→정식 문맥/READ-only mmap→VMA close·원래 token Unmap·자기 root/FD 정리**가 외부exit0으로 성공했고 원래 FD 집합3→3·현재성을 확인했다. 새 hook/BPF/perf·arm/seal/source/S1/Raw COMMIT·실제 callback/clone·GPU 연산/물리 반환/정산 수용은 아니다.

보정 코드 최종4전체파일231수집/231실행/231통과(신규32/기존199)·693phase·원래 pytest/driver exit0·정적검사 통과다. 시험 중4099소스/도구161 동일, 문서 checkpoint 후4100 산출물의 제품/TEST SHA가 최종 시험과 같다. 이후 제품 변경/추가 pytest0·전체 프로젝트0·DB fixture0·이전199/734 합산0이다. 진단/성공 감사 각420참조·각 cluster271명령exit0과 probe 외부exit1/0을 구분한다.

다음 **P1-O3/R2**는 완료 공급/단독 probe 반복이 아니라 **원래 arm 뒤 알려진 작업자의 새 file birth·실제 성공 VMA/close·별도 clone/open/alias→같은 사용자/source/epoch/holder·native seal/Raw COMMIT/archive/head/ACK/재전송/current**다. 이어 독립 backing/GSP end/fence→같은 실제 LWS/GPU 비영 정산/다중노드→P2 동일 설치→P3 공동 복구/in-flight/최종 전수/RC가 남는다. 보존35DB/SQL/lock/원본·동결/Raw/Gap·Unknown/Credit/slot·source365 보존·첫 배포판 미완료다.

## v0.829 후속 이력 — ARM890 불변 설치 보존·실제 readback 거절

[실제 설치·소유 정리·다음 개발/시험](../../design/owned-rm-map-install-readback.md) · [검증](../../evidence/owned-rm-map-install-readback-2026-10-23.json).

현재 새 설치는 `/var/lib/gpu-platform/runtime-pilot-d046e69cbbac5881b5a74c7e7022614d`/9fd8b72 ARM890이다. 기존26설치·parent와 source/자격/원문을 보존했고 임시 Pod/정책2개만 원래 UID로 삭제했다. 같은 device66306/inode14289773·manifest c52eed03·payload890을 재개방 검증했다. 제품5개는 실제 설치 전→검사 후 UID/spec/image 동일·Ready5다. 중앙CPU888/config9443·parent0a63e6d2/head026a3f42는 변경하지 않았다.

현재 Spark/helper UID/boot/권한·정확한 driver profile을 전후 확인한 자기16KiB 검사1회가 Map readback gate에서 거절(exit1)됐다. 원래 FD3복귀는 확인했지만 positive mmap·Raw/S1·물리 반환/정산으로 해석하지 않는다. 기존 generic 오류에 실제 status/불일치 필드가 없어 원인은 미확정이다. 공개 status/flags·필드명만 남기는 로컬 진단을 추가했고 관련199통과·전체0이며 **아직 설치하지 않았다**. 동일 개수 payload를 새 SHA로 relabel하거나 불변 prefix에 덮어쓰지 않는다.

다음은 진단 변경의 정확한 공급/공개 원인 확정·보정 뒤 원래 post-arm VMA/close/clone과 같은 source/S1/Raw/ACK/current다. hook/서비스/driver/RBAC/노드 설정·DB/Unknown/Credit/slot 변경0·보존35DB 접속/시작0·source365 반출0이다. API 부재나 FD복귀로 Unknown을 풀지 않는다. stage/산출물은 보존됐으며 임시 API 객체 삭제는 prefix 삭제가 아니다.

## v0.829 후속 이력 — 새 RM VMA 제공자는 로컬만·실제 환경 변경0

[고정 계약·실제 공급 전 영향 대조·다음 개발/시험](../../design/owned-rm-user-mapping.md) · [검증](../../evidence/owned-rm-user-mapping-2026-10-23.json).

새 자기 sysmem16KiB CPU VMA/정리 제공자2모듈은 최종 관련734통과의 개발 소스이며 아직 wheel/capsule 설치·실제 cluster/driver/mmap/GPU 실행0이다. 기존 CPU888/9443 image·ARM888 설치·완료 공급 parent 0a63e6d2/head026a3f42는 직전 실제 수용 기록이지 이번 새 코드의 실제 검증이 아니다. 보존35DB 접속/시작·실제 DB/Unknown/Credit/slot·RBAC/host/서비스/driver 변경0·source365 반출0이다.

다음 실제 단계 전 현재 helper/namespace/node UID·boot·권한·정확한 kernel/module profile과 기존 승인 범위를 다시 대조한다. 새 효과는 자기 새 FD/root/16KiB sysmem의 READ-only CPU VMA 생성/정리이며 데이터 접근·GPU VA/channel/compute/reset·노드 설정은 없다. 실제 callback/같은 source의 Raw COMMIT와 별개이며 close/exit/fixture를 물리 반환으로 올리지 않는다. 고정 ARM payload/전체 frontend manifest로 공급하고 과거 설치에 파일을 덮어쓰거나 옛 native를 새 cohort로 relabel하지 않는다.

## v0.829 후속 이력 — VMA 중앙 runtime 공급 이력과 복구 기준 보존

[공식 계약·현재 plan/head·실제/미완료 경계](../../design/vma-central-runtime-rollout.md) · [검증](../../evidence/vma-central-runtime-rollout-2026-10-23.json).

현재 core4 image는 `gpu-platform-pilot-runtime:local-v0829-vma-2398b1e`, config ID9443c83b다. 같은 pilot의 공식 공급/CAS 이력을 이어가며 기존 reader UID/Secret·분리 DB/TLS·DB149객체/역할5·명령 상태/DB/PVC·비release Secret·OIDC UID/spec를 보존했다. 임시 import/CPU smoke5개만 원래 UID로 정리했고 image·manifest/journal/receipt를 보존했다. 보존35DB 접속/시작·DB migrate·새 reader/TokenRequest/활성화·host 서비스/GPU·Unknown/Credit/slot 변경0이다.

후속 현재 parent는 `/tmp/gp-vma-rollout.xq4gjZOX/live-plan/plan.private.json`, SHA `0a63e6d2d1ecc9b0736fc3c933c0321beeb663c83abd361c50b2e286b14b5d21`, head `026a3f427e946042f12e016d02d60eaf66abdcb9d8ff87f18cdba0c4bf079e41`다. 직전32e2fe5c/8ca52004 이력은 보존한다. 옛 plan/source/spec를 현재 상태로 편집하거나 만료 reader token을 새 활성 자격으로 취급하지 않는다. 실제 새 Raw/S1·VMA/GPU/정산·in-flight 공동 복구/최종 전수/RC는 여전히 미완료다.

## v0.829 후속 이력 — 현재 권한 snapshot·실제 사본 로컬 복원 보존

[공식 명령·현재 pin·미완료 조건](../../design/pilot-database-privilege-audit.md) · [검증](../../evidence/pilot-database-privilege-audit-2026-10-23.json).

제품580/image f542c21e/완료 runtime 부모32e2fe5c/head8ca52004는 보존했다. 현재 catalog를 기존 owner 자격으로 TLS READ ONLY 수집하고, 이전 보존064 manifest d24909d8/dump14770355를 공식 CLI로 새 /tmp DB에 복원했다. 재시작 뒤 owner/ACL/default ACL·역할5·149지문 일치와 원래 catalog/DB UID06a7eb90·제품 UID/spec/Ready4·Secret/source/Unknown 보존을 확인했다. 운영 DB/권한/host/GPU·새 live dump/자격 사본/원문 반출0이다.

catalog `/tmp/gp-privilege-audit.oPRxwgxb/current-privileges.json` SHA `91c138f369b023eaa9e1b36e58e36a72259e6569ee6e65a3810235124d8c97f4`, 최종 로컬 receipt는 같은 root의 `actual-local-hardened-restore.json`이다. DB1/schema3/관계150/열1189/루틴54/type1/default ACL3을 비교했다. 이 현재 정책을 옛 dump와 같은 MVCC 시점의 증거로 쓰지 않는다. 전역 password/membership/TLS 자격·외부 source/key 복원·운영 activation은 미수용이다.

PGHOSTADDR/PGSERVICE가 있으면 도구는 접속/새 fixture 생성 전에 거절한다. 실패 intent를 지우거나 재채택하지 않고 새 output/새 fixture로 재시도한다. 자기 fixture만 정리하며 다른 /tmp 경로를 전역 비교/삭제하지 않는다. 관련 고유189통과(주186+TLS3)/원시192수집/전체0·감사294/직전903/31 보존이다. 다음 P1 적격 원래 복구/구체 위험 분리→LWS/GPU/비영 정산·P2 live와 P3 운영 자격/외부 공동 복구/custody/RPO-RTO·동시/in-flight/최종 전수/RC가 남으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 실제 제품 image 전환·새 완료 부모 보존

[전환·복구 명령·현재 pin·미완료 조건](../../design/pilot-access-runtime-transition.md) · [검증](../../evidence/pilot-access-runtime-transition-2026-10-23.json).

제품 namespace580/원래 Deployment UID4개에서 image `gpu-platform-pilot-runtime:local-v0829-recovery-c34b29e`/config f542c21e로 실제 CAS5·Ready4를 수용했다. 새 API Pod a5e1d388·worker a8555727·user-serving400da52a·scope16880674, init/sidecar/제품 restart0이다. DB Pod06a7eb90/container·PVC/role5·149객체·Secret 비release/Unknown은 전후 동일하다. DB/host/RBAC/GPU 변경·원문 반출·새 자격/활성화0이다.

현재 완료 부모는 `/tmp/gp-runtime-link.IRMTHoZM/live-plan/plan.private.json` SHA `32e2fe5c774f1f6ad0d69ef7c7654fb08cf94dc796de546804efb58d6c30b492`/head `8ca52004111ba5542e8ae1499ed81027cbbfdb99f3b721a2da6219a9222db5b8`이다. 부모 reader20b36550/head2c701b90/Secret UID70a62758는 과거 원본으로 보존한다. 이후 세대 공급은 새 완료 부모에서 시작하며 과거 직접 guard를 새 spec/image에 강제로 맞추지 않는다. current token은 만료됐고 필요 시 기존 공식 bounded 재공급 절차를 따른다.

CAS 유실/중단은 같은 plan/journal/intent로만 읽기 재조정하고 RV 재기준화·history 삭제·blind rollout undo/강제 Pod 재시작·Unknown 해제를 하지 않는다. 이번에는 initial NotReady 후 추가 클러스터 쓰기 없이 verify 완료·동일 head 재검증했다. private 감사903/직전78/152/reader223 보존·관련444/전체0이다. 다음은 source365 명시 반출/과거235 공동 복구, P1 적격 복구/구체 위험 분리·실제 LWS/GPU/P2 live와 P3 운영 공동 복구/동시/in-flight/최종 전수다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 현재 API-only 입력 준비 보정·제품 전환0

[실제 원인·보정/미실행 경계·다음 개발/시험](../../design/pilot-access-runtime-projection.md) · [검증](../../evidence/pilot-access-runtime-projection-2026-10-23.json).

현재 제품의 읽기 대조에서 worker3 준비는 성공하고 API만 기존 API-only materializer를 인식하지 못해 거절하는 결함을 확인했다. 초기 공급의 정확한 merge/copy helper를 재사용해 API-only Secret projection/mount를 보존하도록 보정했고, 같은 현재 입력의4개 메모리 준비 성공을 확인했다. 임의 구문·다른/중복 Secret·RW/노출 mount·worker/sidecar/init 직접 접근은 거절한다. 실제 서버 dry-run/CAS/Secret/제품·DB/GPU/Unknown·민감 원문 변경0이다.

현재 reader plan20b36550·원래 spec/shared data digest는 보존됐으며 new release-parent 결속은 미구현이다. 실제 제품85c34049와 노드 후보f542c21e는 그대로다. 새 scripts는 packaged877을 바꾸지 않아 image를 재빌드/반입하지 않았다. 감사78/직전152·관련413/전체0·DB35 접촉0이다. 다음은 완료 reader 공급의 원래 parent/head/Secret UID에 runtime release 전환을 결속하고, 정확한 CAS·유실 재조정/경쟁/재시작·후속 reader 세대/Ready를 검증하는 것이다. 기존 plan의 source/spec/image 결속을 완화하거나 과거 이력을 편집하지 않으며 이 연결 전 실제 제품 전환은 하지 않는다. 이후 같은 설치의 서버 dry-run/공식 rollout·역할/Unknown 보존을 수용한다. source365 명시 반출 승인/과거235 공동 복구·P1 실제 LWS/GPU 비영 중앙 정산·다중노드/P2 live 여정·P3 운영 공동 복구/custody/RPO-RTO·최종 전수/RC는 남는다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 복구 image 실제 반입/CPU·제품 보존

[실제 수용·경계·다음 개발/시험](../../design/pilot-recovery-image.md) · [검증](../../evidence/pilot-recovery-image-2026-10-23.json).

직전 wheel7을 재빌드하지 않고 새877 image f542c21e를 offline으로 검증·TLS 전송한 뒤 workstation1 실제 containerd ref/content와 동일 image의 no-hostPath/no-GPU CPU smoke를 수용했다. 개발 호스트 image에서는 제품7/의존31/import42/console27/복구 help3을 검사했고, cluster CPU는 기존 canary import/동일 ID marker다. 제품4의 옛 image85c34049·UID/spec/Ready는 보존했다. 임시 전송 Secret1 CREATE/정리와 별개로 제품 rollout·제품 DB/Secret·GPU/Unknown 변경 및 민감 source365 반출은0이다.

code image는 `local-v0829-recovery-c34b29e`/config f542c21e·실제 OCI index322723a5다. archive/전송 자격/원문/journal은 `/tmp/gp-recovery-image.GO3fY0GM` private에 보존했고 임시5개는 UID 정리·별도 부재다. 코드 gzip 전송은 민감 관측 원문 반출과 다르며 source365 raw/ACK/key 이동0이다. 관련275/전체0·감사152/직전146/외부31 보존·DB35 접촉0이다. 다음은 정확 두 파일/지정 목적지의 명시 반출 승인→source365 실제 custody·같은 과거235 DB/archive/key reference·epoch/철회 계보 공동 복구다. 자동 목표 계속을 반출 승인으로 취급하지 않는다. 필요한 제품 전환은 현재 공급 head/역할/schema064/Unknown과 후보 image를 대조한 기존 공식 CAS 경로다. 완료 image 반입/CPU를 반복하지 않는다. P1 적격 원래 복구/구체 위험 분리→실제 LWS/GPU 비영 중앙 정산·다중노드/P2 live 여정과 P3 동시/in-flight·운영 공동 복구/custody/RPO-RTO·최종 전수/runbook/RC는 남으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 복구 offline wheel 보존·실제 반출 미실행

[구현·증거 구분·다음 개발/시험](../../design/recovery-offline-install.md) · [검증](../../evidence/recovery-offline-install-2026-10-23.json).

기존 설치/image 검사에 current42import·정확한 deploy dispatcher/하위 help3개를 연결했다. 실제 새 venv에 제품7/의존31을 offline 설치해42import/27console/3help·pip check를 수용했고, source/wheel877 payload·RECORD/metadata가 일치했다. agent/server2만 재빌드·다른5 재사용·옛06239/27 보존·새 image/실제 배포0다.

현재 같은 helper/source365 pin은 일치했지만 일반 승인이 정확한 원문/목적지 승인으로 인정되지 않아 export는 자동 검토에서 실행 전 거절·목적지 미생성이다. 우회·키 내용 읽기·DB/GPU/Unknown/보존35DB 변경0다. 다음은 registration871B/outbox81920B의 지정 목적지 보존·독립 검증에 대한 명시 승인→같은 source 실제 custody/과거235 DB·archive·epoch/철회 공동 복구, 검토된 wheel의 image 반영·CPU 검증이다. P1 적격 원래 복구/구체 위험 분리→같은 LWS/GPU 비영 정산·다중노드/P2 live 여정, P3 장애/운영 공동 복구/custody/RPO-RTO·최종 전수/runbook/RC는 남는다. **첫 배포판 미완료**다.

wheel은 `/tmp/gp-recovery-offline.ywl0pnRx/wheels-final`에 보존했다. 감사146/외부31 SHA `c7d51a2f9ec1586a9f114d33d00336a0392c9a561c245997bb54191b04c9708f`, 직전115/89·archive29/6·도구161/옛wheel7 보존·관련195/전체0다.

## v0.829 후속 이력 — 원래 source 보존·반출은 미실행

[현재 대상·공식 로컬 보존/미수용 조건·다음 개발/시험](../../design/observation-outbox-custody.md) · [검증](../../evidence/observation-outbox-custody-2026-10-23.json).

workstation1 UID/boot·기존 helper96d9acc1/같은 image/container/restart1·RO host root·현재 exec를 확인했다. `/var/lib/gpu-platform/boundary-observer/36538c09-0b09-4b98-8331-0a7a1e5b9255`의 owner10001/private key-reference metadata·registration/outbox pin은 같고 기존 노드 내부 검사에서 원문16/ACK16/witness16·SHA38f50348/Gap이 보존됐다. private key는 lstat만 했고 raw/envelope/key 반출0다. 이는 과거235 계보이며 현재580에 채택하지 않았다.

실제 반출 대상 두 파일/목적지의 명시 승인 부재로 copy는 자동 거절·명령 미실행이다. `/tmp/gp-pilot-backup.DvNr1xk7/current062-capture/source365-custody-cf78cd8`도 미생성이다. 다른 도구/목적지로 우회하지 않는다. 승인 뒤 현재 pin/hash/권한부터 재검사하며 옛 guard를 새 HEAD에 강제로 맞춰 재사용하지 않는다. private 감사 `/tmp/gp-source-custody.Ifw1LflE/audit-strict-result.json` SHA `641f1735c394c109f103dce1b607a92b75d52678cc5f29583e357b701dc34eee`/115자료·이전89/직전29/외부6 보존·관련179/전체0·새 PG 종료다. 기존 DB/host 설정/GPU/권한·Unknown·보존35DB 변경0이다. 다음은 실제 같은 source custody→과거 DB/archive/epoch/철회 공동 복구, P1/P2 실제 실행·비영 정산과 검토 공급·P3 장애/custody/RPO-RTO·최종 전수/RC다.

## v0.829 후속 이력 — 실제 사본0행·원문을 만들지 않는 복구 검사

[안전 경계·공식 검사/미수용 조건·다음 개발/시험](../../design/restore-observation-archive-audit.md) · [검증](../../evidence/restore-observation-archive-audit-2026-10-23.json).

이번 live cluster/host/권한/원래 DB 변경0이다. 실제064 manifest d24909d8/snapshot f1de0f85와 과거062 완료 state7d5dfe7d/file951ae992·dump7bc468b1/receipt를 읽었다. 두 사본의 관측6table0행은 원래 source journal/key 부재나 외부 복원 성공이 아니다. 같은 실제 DB를 새로 dump/restore하거나 원문/키를 생성하지 않았다. protected host/source 자료는 보존한다.

복구 검사에는 새 CLI와 `LocalObservationArchive(read_only=True)`를 사용해 존재하는 root/store-id만 읽는다. marker가 없으면 정상 생성자로 수리하지 말고 보존본 계보를 확인한다. pending intent도 재생/확정하지 않는다. 실제 image85c34049는 새 source 미포함이며 공급/실제 CLI 수용은 후속이다. private 감사 `/tmp/gp-archive-audit.uBGZuqjf/audit-result.json` SHA `caa5f701e51ac3947dca1f98789ee8992804198f5f256eee258a620f76d65e42`/29raw+외부6·직전31/이전426+14 보존·관련164/전체0다. 새 PG는 종료됐다. 다음은 원래 실제 원문/키 reference·epoch/철회/미결 명령과 DB 계보 공동 복구, P1/P2 실제 실행/비영 정산·검토 공급·P3 in-flight/custody/RPO-RTO·최종 전수/RC다. 보존35DB·Unknown은 건드리지 않는다.

## v0.829 후속 이력 — 실제 사본의 격리 역할 복원·운영 환경 변경0

[복원 계약·미수용 조건·다음 개발/시험](../../design/local-database-role-restore.md) · [검증](../../evidence/local-database-role-restore-2026-10-23.json).

이번 클러스터 조회/변경0이며 아래 DB UID06a7eb90·worker restart2는 직전 실제 기록이다. 새 현재성 증명으로 갱신하지 않았다. 보존된 실제064 capture manifest d24909d8/dump14770355를 새 private `/tmp` Unix-socket fixture에만 소유권/ACL 포함 복원했고 역할5/149지문·실제 로컬 stop/start 재검증 뒤 종료·fixture 제거했다. 원본 capture와 직전 raw426/외부14참조는 hash 동일하다. 원래 DB·보존35DB·자격/전역 membership·Unknown 변경0이다.

성공 receipt `/tmp/gp-acl-restore.SekpJw4g/actual-receipt.json`과 intent는 보존한다. 완료 `actual.py`를 재실행하지 않는다. 새 필요 시 검토된 동일 capture/배포 역할명을 입력으로 새 private output을 쓰며, 기존 실패/성공 intent를 지우거나 같은 복원 DB를 임의 채택하지 않는다. 감사31자료 SHA `7bcf1802107fbbd6dfc35f07b2da0e42867e0d8099b9310c574d7dcfe0630f75`·관련147/전체0다. 이 receipt는 제품/issuer/worker 재개 권한이 아니다. 다음은 원래 P1 위험 분리/물리 증거·LWS/GPU/P2 여정 및 P3 외부 원문·키/epoch·철회 공동 복구·in-flight·운영 자격/custody/RPO-RTO·최종 전수/RC다.

## v0.829 후속 이력 — DB 새 UID/같은 PVC·worker restart2/870초 복구

[현재 환경·같은 intent 조정·실제 범위·다음 개발/시험](../../design/pilot-database-restart.md) · [검증](../../evidence/pilot-database-restart-2026-10-23.json).

같은064/image85c34049·API b6a74479·worker 일반1275e504/사용자f81fc94f/scope7a2c8d16·공급 plan20b36550/head2c701b90/Secret/reader5/Service/정책6은 유지다. **DB Pod acafc568는 역사이며 현재06a7eb90-61f7-4551-914d-e369a769847e**다. 같은 StatefulSet/spec/PVC·DB image·새 container/restart0이고, worker제품은 현재restart2/Ready다. 최초 기동0 검사를 복구의 과거 재시작 제거에 쓰지 않는다. 새870.55초/59표본의 추가 변화0을 확인했다.

현재064 사본과 원문은 기존 승인 `/tmp/gp-pilot-backup.DvNr1xk7/current062-capture/current064-before-db-restart-400c14b`에0600/parent0700으로 보존한다. 과거062사본을 덮지 않았다. 새 `/tmp/gp-db-restart.iG3Qrf0C/restore-fixture`는149지문/계획 재시작 일치 후 종료됐고, 역할/ACL·제품/자격을 활성화하지 않았다. 전후/구간 종료149지문·역할5/원장/Credit/명령/Unknown 보존이며 소유 전송/observer는 종료됐다.

원래 `/tmp/gp-db-restart.iG3Qrf0C/actual/restart/intent-postgres-pod-restart.json`을 유지한다. 직접 DELETE1회뿐이며 기존 intent에서는 observe 모드만 쓴다. API 부재·timeout·Pod별 자동 SA volume 이름으로 새 DELETE/RV rebase/물리 반환을 추정하지 않는다. 정확한 원래 StatefulSet spec/CA·token·mount/현재권한·동일 PVC 검사를 생략하지 않는다. 완료 어댑터는 당시 HEAD/source를 pin하므로 재실행하지 않는다.

감사 `/tmp/gp-db-restart.iG3Qrf0C/audit-result.json` SHA `62432e283d387791e1ded86458e7ef9a796f73eaf006faefa079f5826a0ae83e`/426+외부14·직전165/도구161·최신370/fixture 종료다. HTTP중단 로그503 뒤 최종200은 별도 새TLS이고 RPO/RTO가 아니다. native reader token은 만료 상태/직접 재공급0이며 다음 reader 작업은 기존 공식 세대 절차가 필요하다. P1 실제 물리 복구/실행/정산·P2 전체 여정·P3 in-flight/운영 역할·외부 공동 복구/custody/RPO-RTO/전체 회귀는 남는다. DB35/host/GPU/새 권한·수동 DML/DDL·Unknown 강제 해제0이다.

## v0.829 후속 이력 — worker3 새 Pod·동일 intent 읽기 재개

[실제 범위·원래 intent 복구·다음 개발/시험](../../design/pilot-worker-recovery.md) · [검증](../../evidence/pilot-worker-recovery-2026-10-22.json).

같은064/image85c34049·원래 API Pod b6a74479/공급 plan20b36550/head2c701b90·Secret/reader5/Service/정책6/DB/PVC는 같다. worker Pod만 일반3bf95ca1→1275e504·사용자4838cb3c→f81fc94f·scope6ae3e099→7a2c8d16으로 바뀌었고 같은 Deployment/ReplicaSet/spec/image·Ready4/old UID3 부재다. 새 Pod는 현재 제품이며 삭제/원복 대상이 아니다. 금융18테이블/원장/Credit/Unknown·명령3종 상태 수는 보존했다.

각 원래 `intent-worker-pod-restart.json`은 `/tmp/gp-worker-recovery.pCdQCleI/actual/{worker,user-serving-worker,serving-scope-worker}`에 있다. 응답 유실·관찰 기한/프로세스 종료는 새 DELETE를 허용하지 않는다. 기존 공급 plan/UID/current 권한을 다시 확인해 같은 intent의 observe 모드로 읽기만 한다. 효과 미발행/원래 Pod 잔존도 재DELETE 근거가 아니다. source 검증 어댑터는 종료 당시 HEAD/소스를 pin하므로 완료 attempt를 다시 실행하지 않는다. API404/Pod 부재를 GPU 반환·Unknown 해제 증거로 쓰지 않는다.

감사 `/tmp/gp-worker-recovery.pCdQCleI/audit-result.json` SHA `6fba7b0b816c84c042b25e1c36d3a7afb0311ef341d816f4d2b5c6f2706e3e8b`/165참조·직전646/도구161·최신322/source3995/새 fixture 종료다. 소유 READ ONLY transport2개 종료·새 dump/자격/키·RBAC/host/GPU/DB 재시작/SQL 쓰기/DB35 접촉0이다. native reader token은 만료 상태/이번 재공급0이며 다음 reader 작업 전에 기존 공식 세대 절차가 필요하다. 다음 P1 적격 복구/구체 위험 분리·실제 실행/정산·P2 전체 여정·P3 in-flight/DB·worker 장애·custody/RPO-RTO/전체 회귀는 남는다.

## v0.829 후속 이력 — client-go probe 정리·같은 Pod/lease 복구·bounded token 만료

[실제 범위·복구/만료·다음 개발/시험](../../design/pilot-client-go.md) · [검증](../../evidence/pilot-client-go-2026-10-22.json).

같은064/image85c34049·API Pod b6a74479/공급 plan20b36550/head2c701b90·원래 키/Secret·worker3/reader5/Service/정책6/DB/PVC·금융18테이블을 보존했다. 임시 CPU Pod d1c93a7f/정책bdc53bad는 원래 UID/RV로 정리·별도 부재다. RAM 실행 상태는 백업 복구 대상으로 삼지 않고 manifest/5event CREATE headbfed1a51·정리 intent/이력은 `/tmp/gp-clientgo.YQYviyxt/actual/corrected`에 보존한다. 같은 원래 사용자/LWS 진단 lease0b4cdf6a는 Revoked다.

최초 dry-run의 ingress 생략 실패는 생성 전이었다. 이후 fsGroup2700 실패는 credential 파일 쓰기 전이어서 원래 Pod/도구를 유지했고, 소유자/private700/2700 확인→RAM SGID만 제거하는 보정 후 같은 lease/session을 현재 revision으로 재구성해 성공했다. 부분 출력/옛 plan·오류를 지우거나 새 Pod/lease로 우회하지 않는다. 새 시도라며 기존 CREATE/cleanup intent를 덮지 말고 원래 UID/현재 객체부터 읽는다. API 부재/관찰 timeout은 GPU 물리 반환이 아니다.

native token14:14:59Z는 기록 시 이미 만료됐고 수용 시 proof 만료14:16:22Z와 별개다. 다음 실제 reader 작업에는 기존 공식 세대 재공급→현재 native/중앙 검증이 필요하다. 원래 SA/키/완료 부모 plan을 보존하며 새 issuer/source로 대신하지 않는다. 이번 source 검증/생성·정리 adapter는 종료 당시 HEAD/입력을 pin하므로 완료 attempt를 다시 실행하지 않는다.

감사 `/tmp/gp-clientgo.YQYviyxt/audit-result.json` SHA `1d489329ed22757c80d31e3f4ba4041ce877a86ac36f0084badec2bf46efe923`/646참조·최신196/source3991/fixture 종료·직전151/도구161 보존이다. 관리자/native reader/DB 자격·키를 probe에 공급하지 않았고 bounded user OIDC만 RAM에서 사용·제거했다. MAC은 공식 exec가 발급해 client-go 내부 pipe로만 소비했다. host OIDC4파일 제거/소유 tunnel 종료는 서버 OIDC 철회 증거가 아니다. 제품 spec/새 RBAC/host/GPU/수동 SQL·Unknown 해제/DB35 접촉0이다. 다음은 P1 물리 복구/LWS/GPU/정산·P2 live 요약·P3 장애/복구·최종 전체 회귀/첫 배포판이다.

## v0.829 후속 이력 — 같은 공급 세대/새 API Pod·동일 MAC 철회 수용

[실제 적용·복구·다음 개발/시험](../../design/pilot-same-mac-restart.md) · [검증](../../evidence/pilot-same-mac-restart-2026-10-22.json).

같은064/image85c34049·generation17의 API Pod UID는 b6a74479이며 원래 Deployment/ReplicaSet UID·공급 plan20b36550/head2c701b90·이전/새 Secret/키/epoch·worker3/reader5/DB/PVC·금융18테이블은 보존한다. 원래 사용자/LWS 대상 진단 lease2bfb2c5a는 최종 Revoked다. 동일 메모리 MAC가 철회 직후/새 API에서 만료 전403, 신규 발급403이었다. 기존 lease871b592e를 재활성화하거나 그 과거 MAC를 복원하지 않았다. 원래 LWS 부재/ApiAbsent·예약 미해제는 그대로다.

`/tmp/gp-mac-restart.rXOD4hpv/actual/journey/restart`의 원래 Pod UID/RV DeleteOptions intent와 공급 부모 이력을 보존한다. 기존 intent가 있거나 DELETE 응답/관찰 기한이 유실되면 재DELETE하지 말고 원래 UID·Deployment/ReplicaSet·현재 Ready를 읽기 전용으로 조정한다. timeout은 terminal이 아니며 자격 만료는 시험 미수용이지 product 실패/철회 성공이 아니다. 이번 확인13:38:00.174852Z는 MAC 만료13:38:39.371471Z 전이다. proof13:42:36Z/token14:14:59Z는 당시 값이며 현재성은 다시 확인한다.

감사 `/tmp/gp-mac-restart.rXOD4hpv/audit-result.json` SHA `7f791aa53b0e4792e2294b8e45bddfecf943a60eb80fdae3855d8da6de1b7aac`/151참조·관련198/source3987/fixture 종료·직전223/도구161 보존이다. 임시 OIDC2파일 제거/소유 old/new/DB-read tunnel 종료·MAC 원문 파일0이다. 새 TokenRequest/키/Secret/host/RBAC/GPU/Unknown 변경·DB/worker 재시작·수동 SQL 쓰기0·DB35 접촉0이다. 중앙 reader proof/진단 접근 metadata·감사만 기존 API로 의도해 변경했다. 완료 attempt/옛 HEAD guard는 다시 실행하지 않는다. 다음은 P1 실제 물리 복구/LWS/GPU/정산·다중노드, P2 native/client-go, P3 DB/worker 장애/복구·최종 전체 회귀·첫 배포판이다.

## v0.829 후속 이력 — 새 reader 세대/부모 이력 보존·API 교체 후 철회 유지

[실제 적용·복구·다음 개발/시험](../../design/pilot-reader-generation.md) · [검증](../../evidence/pilot-reader-generation-2026-10-22.json).

현재 같은064/image85c34049 API는 새 immutable Secret UID70a62758·새 Pod UID07bd9558/generation17을 수용했다. 원래 issuer key/epoch·reader ID/binding/CA·이전 접근 Secret UID18529736/이력·공유 Secret/worker3/reader5/DB/PVC·금융18테이블은 보존한다. 원래 lease871b592e는 API 교체 후에도 Revoked/신규 발급403이며 동일 MAC 시험을 대신하지 않는다. 원래 LWS 부재/ApiAbsent·예약 미해제는 그대로다.

`/tmp/gp-reader-rotation.maS2AA1a/actual`의 새 identity/plan/history/CAS intent와 부모 `/tmp/gp-access-actual.QsHxsExS/supply`를 함께 보존한다. 새 plan SHA20b36550·head2c701b90·reader epoch5b956617/revision6이다. proof 만료13:22:27Z/token 만료14:14:59Z는 수용 시점 값이며 현재성을 다시 확인한다. 다음 세대는 이번 완료 plan을 부모로 같은 공식 rotation CLI를 쓰며 원래 Secret/이력을 지우지 않는다. 불명 CREATE는 부재만으로 재생성하지 않고, 미완료 세대/원래 CAS RV를 먼저 조정한다. 옛 SA bearer의 즉시 서버 철회나 자동 갱신은 수용하지 않았다.

감사 `/tmp/gp-reader-rotation.maS2AA1a/audit-result.json` SHA `c513a348e51654bf642a1387e63d4cb899b27633bd03f723b2ca33e836bb5a26`/223참조·관련295/source3983/fixture 종료·직전358/도구161 보존이다. 임시 OIDC 파일1개 제거/소유 tunnel 종료·원본 DB/TLS/bootstrap 사본 export0·새 dump/SQL/DB35/host/RBAC/GPU/Unknown 변경·접촉0이다. 완료 attempt/옛 HEAD guard는 재실행하지 않는다. 다음은 원래 적격 물리 복구/구체 위험 분리와 실제 LWS/GPU/정산·native/client-go/동일 MAC 재시작 거절·P3/전체 회귀/첫 배포판이다.

## v0.829 후속 이력 — API-only 접근 Secret/이력·기한부 자격 보존·원래 실행 미해제

[실제 수용·복구/만료 경계·다음 개발/시험](../../design/pilot-access-actual.md) · [검증](../../evidence/pilot-access-actual-2026-10-22.json).

같은064/image85c34049 설치의 전용 immutable 접근 Secret UID18529736·원래 API CAS/Ready·동일 plan/head 재생을 보존한다. 공유 Secret UID/data·worker3 UID/spec·DB Pod/container/restart/PVC·reader5 UID/exact RBAC는 그대로다. 원래 user lease871b592e는 Revoked/신규 발급403이며 원래 group은 ApiAbsent/예약 미해제다. native 요약503을 반환/fence로 쓰지 않는다. 금융18테이블/원장/Credit은 기존062 백업과 동일하다.

`/tmp/gp-access-actual.QsHxsExS`의 identity/plan/불변 history/CAS intent·원래 raw/실패를 보존한다. audit-result SHA `ceabc47a04020d24d5bed2cbf3eb7f53fd20d14113464a7f991e6bac26c8b899`/358참조·최종429/source3979/새 fixture 종료·직전840/도구161 보존이다. source DB/TLS/bootstrap Secret 파일 export0·임시 OIDC 파일7개 제거/소유 tunnel 종료·원래 reader/native 자격/key는 private 보존이다. reader proof300초·native token 만료 `2026-10-22T13:33:44+00:00`를 확인하고 후속 만료를 무한 Active로 오인하지 않는다. 현재 proof 재검증은 기존 공식 API를 쓰며 token/epoch 회전은 초기-only Secret operator의 임의 덮어쓰기/재생성으로 대체하지 않는다.

완료 image/064/초기 공급/issuer 초기화·옛 HEAD guard/종료 attempt를 재실행하지 않는다. 다음은 원래 실행/물리 위험 복구·실제 LWS/GPU/정산, 제품 재시작과 native/current credential 재공급이다. SQL/Unknown·tenant 보호를 우회하지 않는다. P3/전체 회귀/첫 배포판은 미완료다.

## v0.829 후속 이력 — 실제064/제품4 수용·원래DB/백업/이력 보존

[실제 전환·복구 경계·다음 개발/시험](../../design/pilot-live064-upgrade.md) · [검증](../../evidence/pilot-live064-upgrade-2026-10-22.json).

같은 pilot은 실제 schema064/image85c34049·원래 Deployment4 UID/Ready4다. 원래 postgres-0 UID/container/restart/PVC·공유 Secret 비release 자격을 보존했고 원래 bootstrap은 `created=false`였다. 현재149지문이 기존062 백업과 같아 새 dump를 만들지 않았으며, 승인된 기존 백업 root 내부 새 private child에만 전후 읽기 자료/자격을 두었다. rollout 전148객체/원장/Credit/Unknown·role flags가 같았고 risk blocker3은 남았다. 이번 성공 Job3/그 Pod·공개 ConfigMap1은 원래 UID/RV 정리·별도 부재다. image/계획/불변 이력/CAS intent/receipt는 보존했다.

감사 `/tmp/gp-live064.9OU4lG8k/audit-result.json` SHA `2b69f6ad3706c61c328fdbcf7b4784b1545841947cc8a6bbd8c319c06da03745`/840참조·관련348통과/source3976/새 fixture 종료·직전 image133/백업191·도구161 보존이다. 종료된 adapter는 옛 HEAD/상태를 고정하므로 재실행하지 않는다. schema064에서 이전062 image로 무조건 되돌리거나 down-migrate/restore/SQL journal·Unknown을 편집하지 않는다. 현재 prefix/owner/자격/CAS를 보존하고 명시 forward repair·복구 접근을 판단한다. 실제 DB 재시작/운영 rollback·새 RBAC/host/GPU·보존35DB 접촉0이다.

다음은 같은 설치 API-only 전용 Secret/원래 API CAS·reader/LWS·사용자 API/CLI 여정이다. 완료 image/064/backup/OS를 반복하지 않는다. P1/P3·최종 전체 회귀·첫 배포판/RC는 남는다.

## v0.829 후속 이력 — 보정 image/ref/원문 보존·임시5 정리·같은 pilot DB 전환 잔여

[실제 범위·image/manifest·다음 개발/시험](../../design/pilot-schema064-image.md) · [검증](../../evidence/pilot-schema064-image-2026-10-22.json).

sourcef1f40f3의 `local-v0829-schema064-f1f40f3`은875 payload·config ID85c34049·OCI index manifest da0c7231로 실제 반입/CPU 수용됐다. `/tmp/gp064-image.fKRBDHk2/image-current`의 tar314564096bytes/gzip132036842bytes·release.json·검증, `supply`의현재 target/transfer/import/CPU/원래 UID 정리 이력을 보존한다. 임시5개는 조건부 정리/독립 부재이며 image·원문/journal·local이전36개는 삭제하지 않았다. 원래 server는 자연 종료0·재시작0이다. 옛 source guard/완료 attempt를 다시 실행하지 않는다.

감사 `/tmp/gp064-image.fKRBDHk2/audit-result.json` SHA `4ac0cc9044c66dec28d1f50c01a9d9cf69e8e525492451a45b7db46c5138ee4a`/133참조·관련399통과·source3974/fixture 종료·직전130/SQL001..064/lock/원본11/동결45/도구161 보존이다. 현재 제품4 UID/spec/Ready/옛 ref는 유지됐고 제품 DB/schema/Secret·제품 rollout/GPU/Unknown/DB35 변경·접촉0이다. 마지막 실제062/867과 후보064/875를 구분한다. 다음은 같은 pilot backup 현재성/owner/역할·쓰기 영향/원복 대조→공식062→064 migrate/check·원래 bootstrap→제품 CAS·API-only 공급 실제 수용/사용자 여정이며 P1/P3·첫 배포판은 남는다.

## v0.829 후속 이력 — 전용 접근 Secret/원래 API CAS·불명 CREATE/부분 이력 보존

[구현·명령·복구 경계·다음 개발/시험](../../design/pilot-access-supply.md) · [검증](../../evidence/pilot-access-supply-2026-10-22.json).

새 공식 operator는 기존 공유 Secret/worker3개를 건드리지 않고 같은 namespace의 immutable `gpu-platform-api-access-inputs` CREATE와 원래 API CAS만 수행한다. 접근 파일+설정 조각만 분리하고 DB/TLS/release는 기존 원본에서 읽는다. history/plan/intent를 보존하고 불명 CREATE의 API 부재를 이유로 재생성하지 않는다. CAS 유실은 정확한 UID/desired spec·원래 hash-chain을 읽으며 before-effect 유실은 같은 resourceVersion만 명시 재전송한다. 새 버전 rebase/foreign 이력 채택/자동 delete·rollback/Unknown 해제0이다. 읽기 전용 verify의 native Ready는 별도이며 중앙 활성화/사용자 수용을 대신하지 않는다.

최종511통과·source3974/새 fixture 종료·정적7·기존wheel7/875payload·새 offline CLI27/import40이다. private `/tmp/gp-access-supply.Mt2BS0tZ/release/audit-result.json` SHA `1931550bf78714bf1257e52383999636e61b4c5f84de5cd2b18aa287e2a63556`/130참조·직전81/도구161/보호 SQL001..064/lock/원본11/동결45 보존이다. 실제 RO7은 Ready 노드2/제품4·원래 UID/image ref5947e17/full mount4를 확인했지만 Secret/DB/exec/schema·image content 검증/운영 apply/rollout·host/GPU/Unknown/DB35 변경·접촉0이다. 마지막 실제062/867·개발064/875를 구별한다. 다음은 같은 pilot image/064 owner-check 전환·이 공급 실제 적용·중앙 사용자 여정, P1/P3·최종 전체 회귀·첫 배포판이다.

## v0.829 후속 이력 — 중앙 reader 입력 사본·부분 출력 보존과 installed CAS 잔여

[계약·경계·다음 개발/시험](../../design/pilot-serving-access-inputs.md) · [검증](../../evidence/pilot-serving-access-inputs-2026-10-22.json).

기존 prepare CLI에 중앙 reader 입력을 공급하되 기존 bundle/bootstrap/DB/TLS/OIDC·키/epoch를 재생성하지 않는다. 새 /tmp 사본만 create-only·입력/원본 재검사·receipt 마지막 발행이다. drift/중단 출력은 지우거나 덮어쓰지 않고 별도 새 출력에서 재시작한다. 준비 성공은 실제 권한/활성화·installed Secret/API 적용이 아니다. worker full mount가 남은 공유 Secret에 접근 키를 먼저 추가하지 않는다. 역할별 projection 선행·Secret/API CAS/UID·응답 유실/경쟁을 기존 updater/불변 이력으로 연결하는 것이 다음 티켓이다.

최종467수집/call/통과·새 /tmp DB 종료/LOCAL TLS/합성 LWS graph·실제 materializer/API3회 재구성/철회 거절·전체0이다. private `/tmp/gp-serving-stage.PtjVlNyy/audit-result.json` SHA `aca2f8b2e90a131826998537cc7eafaf1f8b71cc17a3588e1bd1fa34ab4fcb32`/81참조·직전174/도구161/보호 SQL001..064/lock/원본11/동결45 보존이다. 제품 package 변경·wheel 재빌드0·기존7/875payload·새 offline CLI27/import40이다. 실제 DB/host/GPU/Unknown/DB35·rollout 접촉/변경0·마지막 실제062/image5947e17/867이다. 같은 pilot064 owner/check·보정 image 공급·실제 사용자 여정과 P1/P3·첫 배포판/RC는 남는다.

## v0.829 후속 이력 — owner 선검사·부분 prefix/명시 재시작·보정 wheel 보존

[계약·실패/경쟁/재시작·다음 개발/시험](../../design/pilot-migration-owner.md) · [검증](../../evidence/pilot-migration-owner-2026-10-22.json).

기존 `gpu-platform-server migrate --config PRIVATE_CONFIG`를 쓴다. 현재/session DB-owner·5role flags·설치 SQL의 정확한 연속 prefix를 DDL 전에 검사하고 기존 하나의 advisory-lock 세션으로 DDL/역할 설정을 수행한다. SQL 파일별 transaction이므로 실패 뒤 유효063/064 prefix가 남을 수 있다. 원래 journal/Unknown을 SQL로 지우거나 init/새 DB/새 tenant로 우회하지 않고 현재 owner를 대조한 명시 재실행으로 기존 멱등 경로를 검증한다. 전체 transaction·runtime quiescence·운영 rollback/restore activation으로 해석하지 않는다.

최종 wheel은 `/tmp/gp-owner-migrate.bA3NGJxU/release/wheels-final`의7개다. server658565bytes/SHA `376272814db956c44e88a834ba8efc0544df2a301b186927269e2e7a95858d83`·기존6개 동일·875payload/현재40개 import, 이전062 branch만 원래39개/같은 wheel 바이트 검증이다. 공식 offline installed 전환 exit0·TLS72/역할5/동시2·Credit 중복0·계획 DB 재시작은 로컬 증거다. 실제 pilot image 반입/DB migration·host/RBAC/Unknown/DB35 접촉0이다. 마지막 실제062/image5947e17/867을 유지하며 보존 백업을 덮어쓰지 않았다.

private 감사174참조/SHA·정확한 경로와 초기 실패는 연결 설계/검증에 있다. 직전 실제 backup 감사191/SQL001..064/lock/원본11/동결45/도구161 보존이다. 다음은 현재성/쓰기 영향/원복·기존 승인 대조 후 같은 pilot064 owner/check·API-only 중앙 reader 공급/키·epoch/CAS·사용자 여정이다. P1/P3·외부 custody/RPO-RTO·최종 전체 회귀·첫 배포판/RC는 미완료다.

## v0.829 후속 이력 — 실제062 새 백업 보존·격리 복원 완료

[실제 범위·실패/복구·보존·다음 작업](../../design/pilot-current062-backup-restore.md) · [검증](../../evidence/pilot-current062-backup-restore-2026-10-22.json).

승인된 목적지 `/tmp/gp-pilot-backup.DvNr1xk7/current062-capture`에는 첫 port-forward 실패의 intent/빈 passfile을 그대로 보존했다. 완결 bundle5파일은 같은 목적지 내부의 새 `tls-ssh-attempt-2`다. 새 dump1,389,834bytes/SHA `00cfa5be2501ba4ecc4c9974a7eca5aa0b0001c3ce20494def37b5950fef81f2`·manifest SHA `5390968d26653b8f91810c2eb37804a3f6310c6f917b173f386c1978f059ee22`다. parent0700/민감 파일0600·원래 부분2파일 불변·기존 archive 불변이며 자격/원문 출력·커밋/외부 전송0이다.

`/tmp/gp-current062.9DkNYj8y/restore-fixture`에만 data-only 복원062/149지문·원장/Credit/Unknown·계획 재시작 일치를 검증하고 정상 종료/pidfile0·private 데이터를 보존했다. 원래 LOGIN/owner/ACL·운영 서비스는 복원/활성화하지 않았다. 직접 소유한 임시 전달 process만 종료했고 원본 DB/PVC/worker·host/RBAC/Unknown·DB35는 변경하지 않았다. 실제 DB TLS1.3/verify-full·현재 신원은 전후 일치했다. private 감사191참조/SHA와 정확한 경로는 연결 설계/검증에 있다.

이는 /tmp data-only 복원 수용이며 외부 custody/WAL/PITR/실제 RPO-RTO·운영 원복 전체 수용이 아니다. 다음은 전환 시점 backup freshness·쓰기 영향/원복 접근·해당 승인 대조 후 실제062→064 owner/check·API-only CAS/중앙 사용자 여정이다. 완료 수집/복원을 반복하거나 부분 bundle을 resume/덮어쓰지 않는다. P1/P3·최종 전체 회귀·첫 배포판/RC는 미완료다.

## v0.829 후속 이력 — 공식 capture/verify·부분 출력 보존과 도구/TLS 경계

[계약·실행·실제 한계·다음 개발/시험](../../design/database-backup-capture.md) · [검증](../../evidence/database-backup-capture-2026-10-22.json).

승인된 source/private 목적지에 deploy capture-database-backup의 database-credential/pg-bin/source-schema-version/output을 명시한다. 기본 pilot은 verify-full/CA·password, local은 새 /tmp socket만 허용한다. 출력은 intent/dump/snapshot/빈 일반 empty.pgpass/최종 bundle.json의 owner-private5파일이다. verify-database-backup은 bundle SHA/파일·불허 flags를 검증하고 DB에 접속하지 않는다. 중단된 디렉터리를 삭제/덮어쓰기/자동 재시도하지 않으며 원래 process 종료 여부는 실제 handle로 확인한다. source062를 current064 custody/quarantine으로 바꾸거나 이 파일을 migration/Unknown 해제 권위로 사용하지 않는다.

별도 새 offline 설치의 공식 recovery verifier도 exit0·역할5/schema064/LOCAL TLS36·같은 수집→기존 custody/quarantine→실제 격리 restore/재시작 일치·복구 단계 회계 변경0이었다. 외부 anchor/journal/ENOSPC는 합성이다. Ubuntu client/libpq16.15 두 archive는 keyring→cached InRelease→Packages→deb→native 파일3개를 대조해 /tmp에만 사용·패키지 설치0이다. 번들 도구의 TLS 미지원 때문에 TLS를 끄지 않았다.

이번 actual cluster/API/live DB 재조회·새 민감 dump·실행 host/GPU/Unknown/rollout0이다. 개발 호스트의 공개 APT 자료/임시 도구 검증과 실제 pilot 수용을 구별한다. 기존 거절된 민감 목적지 export는 재시도/우회하지 않았다. 마지막 실제062/image5947e17/867과 개발064/875·LOCAL 테스트를 구별하며 actual custody/RPO-RTO/운영 복구 활성화는 미수용이다.

최종 관련10파일 **176수집/176 call/176통과**(신규31·기존145)·528phase·JUnit377.582초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. source3959 전후 동일·새 `/tmp/g95t.IoiDcrub` fixture 종료 pidfile0을 확인했다. 전체 프로젝트 수집/실행0·후보/실패 합산0·정적8 exit0·875payload/서버wheel1+기존6·새 offline 제품7/의존31/CLI27/import40·SQL001..064/lock/원본11/동결45/도구161/직전72·감사396 보존이다.

**다음 개발·시험:** 승인된 민감 목적지의 최신 실제062 수집→별도 새 /tmp 실제 restore·같은 snapshot의 원장/Credit/Unknown 비교·복구 보호→같은 pilot 실제062→064 owner migrate/check·공식 API-only 공급/CAS·중앙 provider/epoch·같은 설치 공식 사용자 요청/승인/발급/조회·거절/철회·제품 재시작이다. source062 snapshot은 기존 명시 upgrade 검증으로 다루고 current064 custody/quarantine 입력으로 가장하지 않는다. 실제 LWS root UID chain/실행, P1 원래 source-S1/독립 물리 증거/GPU/LWS 비영 중앙 정산·다중노드와 P3 고정 동시/in-flight 장애/외부 custody/RPO-RTO·최종 안정 전체 회귀는 남는다. 완료 reader 공급/인증·OS/과거 archive 복원 반복·DB35/Unknown/새 source-tenant/timeout 우회0·**첫 배포판/RC 미완료**다.

## v0.829 후속 이력 — native CA/원래 reader 이력과 시험 자격 수명

[계약·실제 결과·한계·다음 개발/시험](../../design/serving-reader-native-probe.md) · [검증](../../evidence/serving-reader-native-probe-2026-10-22.json).

전용 reader의 실제 native bearer 인증을 공식 probe 두 process로 검증했다. SSR4·SSAR136(각 round 허용5/거절29)·namespace GET8·bounded LIST4가 통과했고, 원래 공급 UID5개/정확 권한·11event/head는 유지됐다. TokenRequest1회/600초 probe 자격은 private 파일에만 공급한 뒤 파일을 제거했다(서버 철회/실제 만료 검증 주장은 없음). 목록은 StatefulSet0/Pod0, 별도 operator의 원래 이름 LWS GET도 부재다. 실제 금지 API 요청/모든 권한·LWS UID chain·중앙 provider 활성화/사용자 여정은 아직 미수용이다.

native endpoint/CA는 공개 ConfigMap·endpoint에서 현재 재검사했다. 기존 Rancher proxy CA와 구별한다. 원래 공급 이력 /tmp/gp-reader-supply.3R1wVpa9/history는 보존했고 새 감사 사본은 /tmp/gp-reader-auth.vYgPFnYt/audit-install-history.sqlite다. 같은 receipt/target/현재 subject·완결11event·원래 UID/정확 권한이 없으면 probe를 거절하며 생성/복구/채택하지 않는다. 이번 reader.token 파일은 제거됐으므로 같은 config를 운영 자격으로 재사용하지 않는다. 새 단기 자격은 승인 대상/SA UID·native TLS를 재검사해 별도 공급한다. 장기 Secret/기존 route 쓰기 자격·새 namespace로 바꾸지 않는다. 두 process 재실행은 probe CLI만이며 제품 restart 수용이 아니다.

제품 Deployment4 UID/image ref/Ready 보존·DB/Secret/기존 workload/host/GPU/Unknown/회계 변경0·live schema/이미지 payload/중앙 binding 재조회0·마지막 실제062/image5947e17/867이다. 부재나 probe 성공을 GPU 반환/fence/Unknown 해제로 해석하지 않는다.

최종 관련7파일 **201수집/201 call/201통과**(신규22·기존179)·603phase·JUnit249.990초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. source3955 전후 동일·새 `/tmp/g94t.69fQyova` fixture 종료 pidfile0을 확인했다. 전체 프로젝트 수집/실행0·후보22 합산0·정적7 exit0·874payload/기존wheel7 SHA 재사용·재빌드0·보호 SQL001..064/lock/원본11/동결45/직전117·감사72 보존이다.

**다음 개발·시험:** 최신 backup 목적지 권한/custody·동일 시점 복구 보호→같은 pilot 실제062→064 owner migrate/check→공식 API-only 공급/CAS→중앙 provider/epoch·같은 설치 공식 API/CLI 요청/승인/발급/실조회·비소유자/CA/주소/UID 변경 거절/철회·제품 재시작이다. 실제 LWS root UID chain/사용자 실행도 필요하다. 기존 dump 거절 재시도/우회·완료 reader 공급/인증/OS/과거 archive 복원 반복0이다. P1 원래 source-S1/독립 물리 증거/GPU/LWS 비영 중앙 정산·다중노드와 P3 고정 동시/in-flight 장애/custody/RPO-RTO·최종 안정 전체 회귀는 남는다. DB35/Unknown 우회0·**첫 배포판/RC 미완료**다.

## v0.829 후속 이력 — 실제 reader UID·원래 CREATE 이력 보존

[계약·운영·실제 경계·다음 개발/시험](../../design/serving-reader-supply.md) · [검증](../../evidence/serving-reader-supply-2026-10-22.json).

공식 create-only 공급으로 전용 ServiceAccount/Role/RoleBinding/ClusterRole/ClusterRoleBinding **5개를 실제 생성·보존**했다. 기존 installer의 현재 권한/대상·불변 CREATE 이력/잠금을 재사용하고, 재실행 새 intent0·원래 UID/head를 확인했다. 선택 SubjectAccessReview34는 허용5/거절29 모두 일치했다. 토큰 발급/reader 인증·SSR/SSAR/모든 권한·실제 금지 요청 수용은 아니다. 제품 Deployment4의 UID/image ref/Ready 보존·DB/Secret/기존 workload/host/GPU/Unknown/회계 변경0이며 live schema/이미지 payload 재조회0·마지막 실제062/image5947e17/867이다.

운영 이력은 /tmp/gp-reader-supply.3R1wVpa9/history, 감사의 read-only 사본은 같은 root의 audit-install-history.sqlite다. 11events/head와 원래 리소스 UID5개는 설계에 기록했다. 같은 private bundle/receipt SHA/target/주체/history로만 apply 재생한다. 새 history로 기존 객체 채택·이력 삭제·불명 CREATE 부재만으로 재POST·자동 patch/delete/cleanup은 하지 않는다. SA automount=false·Secret/imagePullSecret 참조 없음·토큰 미발급이다. 향후 철회는 현재 권한/원래 UID를 대조한 별도 제한 절차로 수행하며 이번 철회 명령은 없다. 보존35DB·원래 archive·기존 Unknown/회계는 변경하지 않았다.

관련6파일 **179수집/179실행/179통과**(신규44·기존135)·537phase·252.118초·실패/오류/skip0·경고2·원래 pytest/driver exit0다. 전체 수집/실행0·후보41/3/107 합산0·정적8 exit0·874payload/서버wheel1+기존6·SQL001..064/lock/원본11/동결45/직전90·감사117 보존이다.

**다음 개발·시험:** 설치 완료 RBAC를 반복하지 않고 실제 SA UID·native endpoint/CA 결속→제한 토큰 공급·현재 신원/SSR+SSAR 검증을 독립 진행한다. 최신 민감 backup 목적지 권한/custody·동일 시점 복구 보호 후 실제062→064 owner migrate/check·공식 API-only 공급/CAS·같은 설치 공식 API/CLI 요청/승인/발급/조회/거절/철회·재시작을 수용한다. 기존 dump 거절 재시도/우회0이다. P1 원래 source-S1/GPU/LWS 비영 중앙 정산·다중노드, P3 고정 동시/in-flight 장애/custody/RPO-RTO·최종 안정 전체 회귀는 남는다. DB35/Unknown 우회0·**첫 배포판/RC 미완료**다.

## v0.829 후속 이력 — 공식 offline upgrade 절차·실제 pilot 적용 경계

[운영·재현·결과](../../design/installed-pilot-upgrade.md) · [검증](../../evidence/installed-pilot-upgrade-2026-10-22.json) · [남은 작업](04-remaining-work.md).

공식 설치 verifier의 기존 wheel/uv/python/project-root/dependency-requirements/dependency-wheelhouse/output 인자에 `--upgrade-from-wheel-dir`의 보존062 wheel set만 추가한다. 다른 journey depth와 배타적이며 새 /tmp DB·test TLS·분리역할5를 생성한다. 제품 migrate/bootstrap/check·snapshot/verifier는 실제 이전/현재 설치물의 CLI만 실행한다. 기존 Credit을 새로 생성하지 않고 구버전 check·계획 DB 재시작/지문·역할 보존을 검사한다. actual DSN/키/DB 주소를 이 fixture 명령에 넣지 않는다.

provision_pilot_roles는 기존 migrator의 세션 잠금을 재사용한다. owner/role 검사를 건너뛰거나 check에서 권한을 수리하지 않는다. DDL/GRANT 각각의 직렬화이며 CLI 전체 단일 transaction·복구 activation이 아니다. 관련226통과/전체0·별도 installed CLI 전환1회·보호 자료/직전83봉인·감사90 보존이다. 이번 실제 클러스터/host/live DB 재조회·변경·새 dump/반입/rollout0·마지막 실제062/image5947e17/867이다. 직전 승인 실제 archive/그064 격리 복원 데이터는 재시작/덮어쓰기하지 않았다.

다음은 최신 backup/custody·동일 시점 복구 보호→같은 pilot 실제062→064 owner migrate/check·API-only 공급/CAS·실제 LWS reader 발급/실조회/거절/철회·재시작이다. 기존 민감 dump 목적지 거절은 재시도/우회하지 않는다. P1 실제 source-S1/GPU/비영 정산·다중노드와 P3 고정 장애/외부 custody/RPO-RTO/최종 전체 회귀는 남는다. DB35 시작/접속/migrate/신호·Unknown SQL/timeout 해제0·첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 archive의064 전환 수용·live 전환과 분리

[운영·복원 계약·결과](../../design/restore-database-upgrade.md) · [검증](../../evidence/restore-database-upgrade-062-2026-10-22.json) · [남은 작업](04-remaining-work.md).

기존 승인 /tmp/gp625.27xsvzI5/maintenance-database.dump는719449bytes/0600/원래SHA 그대로다. 새0700 /tmp/gp-up62db.JMhvJC2U의 Unix-only PostgreSQL에만 원래 LOGIN 역할/owner/ACL 없이 복원했다. 공식 source62 snapshot→기존 migrator 동시2개→schema64/check→재실행/계획 재시작·변조 거절 뒤 journal 외148지문/원장/Credit/Unknown이 같았다. fixture 기본 read-only·migration 연결만 명시 owner override이며 최종 정상 종료/pidfile 없음/데이터 private 보존이다. API/worker/issuer·복구 자격/epoch를 활성화하지 않는다. 운영 분리 역할 수용이나 실제 비영 정산이 아니다.

현재 RO11명령의 endpoint/CA/주체·namespace UID/노드 boot·제품Ready4/image5947e17이 일치했다. DB/Secret/exec·운영 DDL/host/GPU/Unknown/rollout0·live schema 재조회0·마지막 실제062/867이다. 과거 archive와 현재 source의 이전6지문 차이를 지우지 않으며 최신 backup 일치/RPO-RTO/custody를 주장하지 않는다. 새 민감 dump 목적지의 기존 자동 보안 거절은 재시도/우회하지 않았다.

다음은 최신 backup/동일 시점 복구 보호→같은 pilot 실제062→064 DB-owner migrate/check·공식 API-only 공급/CAS·전용 reader 신원/실제 UID chain·API/CLI 발급/실조회/거절/철회·재시작이다. 관련135통과/전체0·보호 자료 보존이며 P1 실제 source-S1/GPU/비영 정산·다중노드와 P3 고정 장애/외부 custody/최종 전수·첫 배포판/RC는 미완료다. 완료 복원/같은 승인 반복·DB35 시작/접속/migrate/신호·Unknown SQL/timeout 해제0이다.

## v0.829 후속 이력 — 개발064 전용 reader·실제062 전환/복구 잔여

[운영·복원·다음 검증](../../design/serving-access-reader.md) · [검증](../../evidence/serving-access-reader-2026-10-22.json) · [남은 작업](04-remaining-work.md).

실제 클러스터/API/live DB 재조회·DDL·키/RBAC/host/GPU/Unknown/rollout0이다. 마지막 실제062/imageauthority-5947e17/867은 이번 재조회값이 아니다. 새 source064/874·wheel2+기존5/새 offline CLI27 및 실제 로컬 TLS API/CLI/kubectl·재시작/철회를 검증했지만 실제 설치 수용은 아니다. API-only 공급/worker 비밀 분리·issuer/server/CA pin과 현재 권한은 유지한다. 전용 access-serving-reader/SSAR34와 미설치5RBAC 제안을 실제 grant/물리 권위로 취급하지 않는다.

실제 전환 전 현재 주체/UID·기존 승인·민감 backup 목적지 상태를 대조하고 **실제062→064 전환/복구·DB-owner migrate→check**와 공식 공급/CAS를 검증한다. updater는 설정만061/062/063/064→064로 표현하며 DB migration을 하지 않는다. 새 민감 dump 목적지 거절은 우회/재시도하지 않았고 기존 archive·원문·키·보존35DB는 보존했다. 053→064 TEST의11개 append·역사 reader 열 COPY/NULL 비교·기존 lease sequence 보존은 actual062 archive 수용이 아니다. 일반 감사는 새 열까지 hash한다.

새 /tmp PG만 사용한 관련1038통과/전체0·소스3941 전후·보호SQL63/lock/원본11/동결45·직전140/감사116 보존·종료 pidfile0이다. 다음은 같은 설치 전용 신원/실제 UID chain·공식 API/CLI 발급/실조회/거절/철회·재시작과 P1 실제 source-S1/GPU/비영 정산·다중노드, P3 고정 규모/장애/최신 backup/custody/RPO-RTO·최종 전체 회귀다. 동일 승인/완료 작업 반복·DB35/Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 개발schema063와 실제062를 분리한 LWS 접근 대상

[운영·복원·다음 검증](../../design/serving-access-targets.md) · [검증](../../evidence/serving-access-targets-2026-10-22.json) · [남은 작업](04-remaining-work.md).

이번 실제 클러스터/API/live DB 조회·DDL·자격/키/RBAC/host/GPU/Unknown 변경0이다. 마지막 실제 설치는 schema062/imageauthority-5947e17/payload867이며 재조회한 값이 아니다. 새 소스는063/871payload·서버wheel1+기존6을 검증했지만 반입/rollout0이다. 기존062 bundle을 최신 수용으로 재사용하지 않는다. 실제 변경 전 현재 주체/대상 UID·영향과 기존 승인을 대조하고 승인된 DB-owner migrate→check로063을 확인해야 한다. runtime updater는061/062/063→063 설정을 표현할 뿐 DB migration을 수행하지 않는다. API-only/자기 DSN projection은 유지한다.

053→063 복원 TEST는10개 append와 원래 열/identity sequence를 비교한다. 역사 비교만 새 대상 열 두 개의 모든 NULL을 먼저 확인해 제외하고, 새 중앙 대상이 있으면 거절한다. 일반 전체 감사는 새 열까지 hash한다. 합성 fixture 통과는 실제 archive/최신 백업·activation 수용이 아니다. 보존35DB·기존 승인 archive·옛 원문/키·새 민감 목적지 보안 거절은 그대로며 우회0이다. 모든 DB TEST는 새 /tmp만 사용·종료 pidfile0·790통과·전체0이다.

원래 LWS 승인/기록 조회는 기존 이력 진단용이며 admission/scope가 만료되어도 물리 반환/재실행 허가가 아니다. native session은 중앙 대상503을 유지한다. 다음은 전용 GET-only 현재 LWS/StatefulSet/Pod chain·native gateway와 같은 설치 공식 발급/실조회/거절/철회·재시작이다. P1 실제 S1/GPU/비영 정산·다중노드와 P3 최신 backup/custody·고정 장애/RPO-RTO·최종 전체 회귀·첫 배포판은 미완료다.

## v0.829 후속 이력 — 기존 신원 보존 접근 공급과 runtime 마운트 경계

[운영 명령·경계](../../design/pilot-api-access-inputs.md) · [검증](../../evidence/pilot-api-access-inputs-2026-10-22.json) · [남은 작업](04-remaining-work.md).

prepare_pilot_access_bundle은 검증된 기존 bundle·기존 issuer/reader JSON과 키/token을 새 private /tmp 사본에 붙인다. source·bootstrap/DB/TLS/OIDC/key/token 원문·만료는 그대로고 새 key/agent/source/RBAC 생성/활성화·실제 적용0이다. 경로 우회/기존 목적지를 거절하고 receipt를 마지막에 쓴다. 중단된 사본을 덮어쓰지 말고 새 목적지에서 재시작한다. 이미 설치된 namespace에 사본을 재설치해 현재 상태를 덮어쓰지 않는다. 초기 attach는 키 회전이나 live Secret/Deployment CAS 적용의 대체가 아니다.

runtime은 자기 DSN만 받고 API만 접근 파일5/7개·개인 키를 마운트한다. 초기 migrate/bootstrap/check 관리자 Job의 전체 mount는 유지한다. 기존 updater는 legacy/정확한 projection을 보존하며 실제 등록/GET-only reader 권한은 기존 중앙 심사가 필요하다. 실제 운영 DB/DB35·host/GPU/Unknown 변경0, 새 dump 목적지 우회0이다. 관련463통과·전체0·868 payload/기존wheel7 일치·보호 자료/감사56은 로컬 구현 검증이며 실제 LWS/GPU 수용이 아니다. 다음은 LWS scope/attempt/member UID target 연결과 같은 설치 공급/CAS·발급/거절/철회·재시작이다. P1/P3/RC·첫 배포판은 미완료다.

## v0.829 후속 이력 — 제한 접근 gateway는 기존 pilot API TLS를 그대로 사용

[운영 계약·잔여](../../design/pilot-access-gateway-tls.md) · [검증](../../evidence/pilot-access-gateway-tls-2026-10-22.json) · [남은 작업](04-remaining-work.md).

pilot의 gateway_tls는 고정 정규 HTTPS origin과 ca_file/cert_file/key_file을 갖는다. cert_file/key_file은 기존 api_tls의 certificate_file/private_key_file과 같고 cert SHA와 listener port를 결속한다. 별도 loopback TLS로 API cert/listener를 덮어쓰지 않는다. 주소 SAN/CA/hostname의 정상 TLS 검증을 생략하지 않는다. 공개 CA/인증서는 non-writable root/owner를 허용하지만 private key·reader token의 owner-private 조건은 낮추지 않는다. API 외 process는 gateway 설정/키를 읽지 않으며 계정 분리 bundle은 API의 기존 key 자격을 재사용한다.

CLI client-go export는 서버 descriptor와 고정 HTTPS origin/CA를 정확 대조한다. 제품 API 전용 connect-address는 kubectl에 승계되지 않으므로 그 옵션을 넣은 kubeconfig export를 명시 거절한다. 임의 proxy-url/tls-server-name/insecure·issuer credential 내장/전달을 허용하지 않는다. local의 기존 loopback 경로는 유지된다.

현재 actual pilot은 issuer/reader/gateway 미구성이며 실제 image5947e17/867·기존 Secret/키/RBAC/host·Unknown을 변경하지 않았다. 보정된 소스는 관련334통과·새 wheel7/868·31의존/27CLI까지 LOCAL 수용이다. 다음은 공식 Kubernetes API-only material 공급과 전용 reader/current 권한·같은 설치의 실제 발급/거절/철회/재시작이다. dump 새 목적지의 자동 보안 거절은 우회하지 않으며 DB35/운영 Unknown을 SQL/timeout으로 풀지 않는다. 첫 배포판/RC는 미완료다.

## v0.829 후속 이력 — 기존 승인 archive의 격리 복원과 최신 백업 미수용

[실제 운영 절차·경계](../../design/pilot-authority-default.md#후속-기존-승인-백업의-실제-데이터-격리-복원) · [검증](../../evidence/pilot-existing-backup-restore-2026-10-22.json) · [남은 작업](04-remaining-work.md).

기존 /tmp/gp625.27xsvzI5/maintenance-database.dump는719449bytes/mode0600/SHA227ec33e9dc692d89d1036effc252f58ec6da9593ceab87fce1cab6c51791f20로 보존했다. 새 /tmp/gp-restore.YT03dG7A에만 Unix socket/0700·원래 role/ACL/owner 미복원으로 실제 복원했다. schema062/149지문·원장/Credit/Unknown·계획 재시작 지속성과 손상 헤더 거절을 검증하고 정상 종료·private 데이터 보존했다. 이 fixture를 운영 API/worker/issuer에 연결하거나 과거 epoch/자격을 활성화하지 않는다. 외부 키·원문/archive/spool/cursor/TLS/OIDC custody·서비스 RPO/RTO는 미수용이다.

실제 원본 전후 READ ONLY snapshot2개는149지문 동일·PG Pod/container/PVC UID·제품Ready4/원래 Pod/Secret 비release/OIDC 보존이며 임시 UID4 정리·별도 부재 확인이다. archive 복원본과 현재 source는6개 등록/감사/멱등성 지문이 달라 최신 복구 일치가 아니다. 현재 DB의 /tmp/gp-pilot-backup.DvNr1xk7/database.dump 반출은 자동 보안 검토의 새 목적지 명시 승인 요구로 실행 전 거절·파일 없음이며 우회하지 않았다. 기존 승인 복원은 독립 진행했다.

다음은 새 목적지 명시 승인 후 동일 source UID의 READ ONLY dump·별도 새 /tmp restore/동일 시점 지문 대조와 실제 외부 custody다. 도구 sandbox의 Unix socket 생성 제한은 해당 새 fixture만 호스트 실행으로 해소했고 최초 실패도 보존했다. 보존35DB를 시작/접속/migrate/신호하거나 Unknown/Credit을 SQL/timeout으로 풀지 않는다. 관련5파일56통과/전체0·원문/보호 자료/DB35 보존·첫 배포판 미완료다.

## v0.829 후속 이력 — 현재 이미지와 실제 rollback/worker 교체 수용 경계

[최신 실제 복구 범위](../../design/pilot-authority-default.md#후속-실제-rollback과-worker-pod-교체-보존) · [검증](../../evidence/pilot-rollback-restart-2026-10-22.json) · [남은 작업](04-remaining-work.md)을 우선한다. 현재 pilot image는 `gpu-platform-pilot-runtime:local-v0829-authority-5947e17`이다. 아래의 이전 image/다음 작업은 이력이다.

같은 namespace/기존 DB/schema062에서 이미 반입된 이전 image rollback→현재 image 재적용을 공식 CAS10/각 Ready4로 확인했다. 같은 요청 replay는 쓰기0이다. idle control-worker Pod3개만 원래 UID/RV로 교체했고 API Pod·같은 Deployment/ReplicaSet·비release/OIDC를 보존했다. 이것은 실행 중 명령의 crash 복구·GPU fencing이 아니다. 운영자는 생성/관찰의 release pin을 옛 release의 원래 UID 정리에 불필요하게 요구하지 않되 현재 권한/namespace/boot·원래 UID·비release pin은 유지한다.

읽기 전용 DB 감사4개는143table/6sequence 지문과 원장/Credit/state hash가 같고 Unknown180/차단도 유지했다. 정산/restore activation·새 source 회전·DB migrate/GRANT/호스트·GPU 변경0이다. 임시 Job/Pod8 UID 정리·독립 부재 및 최종 Ready4를 확인했다. source2107 중 README문서1 외2106·제품867/보호 자료·DB35를 보존한다. 다음은 동일 managed DB의 민감 backup 목적지를 기존 승인과 대조한 뒤 새 /tmp PG에만 격리 restore·custody/원장/Credit/Unknown/외부 source·RPO-RTO를 검증하는 것이다. 보존35DB를 시작·접속·migrate·신호하지 않는다.

## v0.829 후속 이력 — 실제 runtime 자격 격리와 관리 검사 경계

[현재 상태](../../design/status.md) · [실제 공급/복구 검사 증거](../../evidence/pilot-runtime-database-rollout-2026-10-22.json)를 우선한다. 아래706 등 과거의 다음 작업을 현재 작업으로 반복하지 않는다.

실제 제품은 `gpu-platform-pilot-runtime:local-v0829-dbrole-54449a3`, schema062·Ready4/일반7/init7/restart0이다. 기존 product namespace/Secret/Deployment UID와 DB/OIDC/TLS/archive 비-release material을 유지했다. runtime4의 `/runtime`에는 자기 역할 DSN0600만 있고 다른4개는 없다. runtime API에서 관리5역할 check를 실행하거나 관리 DSN을 복사해 넣지 않는다.

관리 migrate/bootstrap/check는 기존 별도 관리 spec의 다섯 자격 경로를 사용한다. 현재 private serving catalog가 있는 관리 check에는 공식 `_prepare_check_route_identity`의 기존 `gpu-platform-route` 투영도 필요하며 perpetual sidecar는 없다. 첫 private wrapper의 투영 누락 구성 exit2·원래 UID2 정리, 기존 공식 구성의 새 Job/Pod exit0·역할5/schema062와 UID2 정리를 실제 확인했다. 이를 권한 부족으로 해석해 새 RBAC/host 권한을 만들거나 check 대신 migrate/GRANT로 우회하지 않는다.

기준54449 전수27404·통합917b487 관련419/기존 제품867 불변·실제 반입UID5/관리UID4 정리와264자료 봉인을 보존한다. 완료 DB/OS/이미지 반입/자격 검사를 반복하지 않는다. DB35는 시작·접속·migrate·신호하지 않으며 로컬 DB는 새 /tmp fixture만 사용한다. 기존 Unknown6/held180·charged0/차단·quota6범위2/2는 API GET7 시점에도 유지됐다. 실제 GPU 물리/fence·원래 source/S1·같은 사용자 비영 정산/다중노드→동일P2/P3·RPO/RTO·최종 안정 전수는 별도 미완료다.

## v0.706 통합 이력 — 원전수 실패2 보존·보정 main 통합

검토와 커밋 후 재검토를 거쳐 **e4917da main 정상 fast-forward 통합 완료**다. branch/main source1711 SHA·이전 검증 원문과 보존45·SQL001..062/uv.lock을 대조했다. [실제 통합 기록](../../evidence/v0706-main-integration-2026-10-17.json). 통합은 새 시험 통과·제품 배포가 아니며 CRI 원인 미확정/보정 source 전수 미실행·첫 배포판 미완료를 유지한다.

[실제 종료 대조](../../evidence/integrated-regression-failure-audit-v0706-2026-10-17.json). 원래 main629/source1710 전수는 **21490 수집/21490 call 실행/21490 종료·21488 통과/2실패·오류/skip0**, 실제 coordinator exit1로 종료했다. 8개 worker와 raw collection/report/JUnit ID·source1710 전후SHA를 독립 대조했다. 긴 V4 두 항목도 재시작 없이 실제 통과했지만 보정 source의 새 통과나 성능 보장으로 소급하지 않는다. **종료된74763은 다시 poll/재시작하지 않는다.**

gRPC 종료 표현은 v705 TEST 보정·관련170건으로 확인했으나 보정 source 전수는 미실행이다. CRI line194 실패의 원인은 아직 미확정이며 v706 실패 계약 관련73건·추가 문맥 진단을 원래 실패 해결로 표시하지 않는다. [계약과 다음 개발/시험](../../design/installed-finish-uncertainty-v0706.md). 정확한39파일 순서는 원본629의 독립 작업트리/session48746에서 진단 중이고 main 소스를 읽는 전수와 분리한다.

통합된 보정 source1711은 기존 v706 관련 source와 같고 전체681파일 **21492개는 수집만·새 전수 실행/통과0**이다. 이번 통합 완료 기록은 문서만 변경했다. 원래 실패/과거 소스 통과·단독/진단 결과를 새 전수에 가산하지 않는다. SQL001..062/uv.lock·원본11/보존45·native·서명 원문/dump·oldGap/Unknown180을 보존하며 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 독립39파일 순서 진단의 실제 실패 위치로 CRI 원인을 보정한다. 현재 실패가 남은 동안 후보 승격이나 전수 반복을 하지 않는다. 그 뒤 고정 보정 source 새 전수→새 공식 offline 배포물/설치자 검토→같은 build의 독립 allocation/end/fence/전체 inventory/host FD-VMA·같은 실제 user GPU/S1/raw/archive/headACK/current·기존 중앙 비영 정산/다중노드→동일 설치P2/P3/RC다. 완료한 OS/설치 반복·Unknown 소급 해제0이다.

## v0.706 이력 — 설치된 Finish 불확실 오류 계약 검증

[계약·원인 미확정·LOCAL/실제 구분](../../design/installed-finish-uncertainty-v0706.md). 같은 설치 Go client→원래 owner/factory의 Finish ACK 손실·다른 요청 digest 거절을 신규2건으로 검증했다. 원래 node/journal·게시 원문/inode·시도1·native/GPU 실행0·같은 helper 재요청 거절을 확인했다. 일반 오류를 native 거절 확인으로 인정하지 않으며 기존 양성 시험의 기대값·생산/fixture/CLIENT·제한 시간·권한·회계 변경0이다.

최종 관련5파일 **73 수집/73 call 실행/73 종료/73 통과·신규2·실패/오류/skip0**, collection/report/JUnit exact·source1711 전후SHA/기존 v705 source1710 불변이다. 정적9개 관문·mypy680 오류0이며 새 전체681파일 **21492개는 수집만·전수 실행/통과0**이다. 단독2·관측 harness24·이전170·main 부분 통과를 합산하지 않는다.

main 원전수는 알려진 실패2건을 보존한 같은 실행이다. CRI의 원래 line194 실패 원인은 **미확정**이며 별도 정상 재현은 보정 증거가 아니다. 이번은 실패 계약 TEST 보강이지 원래 실패 해결이 아니다. main 소스/HEAD를 바꾸지 않으며 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 원래 전수 실제 종료·모든 실패 대조와 CRI 원인 보정→source reader 종료 뒤 branch 통합→고정 보정 source 새 전수다. 이어 새 공식 배포물·독립 allocation/end/fence/전체 inventory/host FD-VMA·같은 실제 user GPU/S1/raw/archive/headACK/current·기존 중앙 비영 정산/다중노드·동일 설치P2/P3/RC다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.705 이력 — deadline 취소 경합의 TEST 보정

[계약·진단/실제 구분](../../design/grpc-deadline-cancellation-oracle-v0705.md). 원래 main 전수에서 deadline 기대값 대신 CANCELLED/RST8이 나온 실패1건을 보존했다. 같은 원래 생산 소스의 별도12회 진단에서 두 표현을 모두 관측하고 전송 오류1회·loss latch·실행 open·효과/호출 증가0·재시도 거절을 확인했다. 고정 grpc-go1.78.0의 deadline RST_CANCEL 경로와 일치한다. TEST 두 함수만 두 종료 표현을 정확히 허용하고 먼저 안전 상태를 검증하도록 보정했다. 생산 코드·fixture/CLIENT·timeout·권한·회계 변경0이다.

최종 관련6파일 **170 수집/170 call 실행/170 종료/170 통과·신규0·실패/오류/skip0**, collection/report/JUnit exact·source1710 전후SHA/기존1708 불변·mypy680 포함 정적9개 관문 통과다. 전체680파일 **21490개는 수집만·보정 source 전수 실행/통과0**이다. 진단12와 원래 main 부분 통과는 가산하지 않는다. 원래 main의 실패1건 전수는 아직 실행 중이며 새 결과로 소급 통과 처리하지 않는다. 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/정산0·첫 배포판 미완료다.

12경로 최종 검토10개 관문·private116/이전138·176개 SHA·보존45개·생산/fixture/timeout 불변도 확인했다. 다음 **CI/P1-O3:** 원래 전수 실제 종료·실패 대조→main 통합→고정 보정 source 새 전수다. 이어 새 공식 배포물·설치자 검토, 같은 build의 독립 allocation/end/fence/전체 inventory/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·backup/restore·RPO/RTO·runbook·RC다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.704 이력 — 새 journal 단일 replay·main 통합

[구현·LOCAL/실제 구분](../../design/fresh-journal-single-replay-v0704.md). shared journal이 같은 새 원문을 두 번 replay하던 중복만 제거했다. 모든 호출의 새 원문 읽기·완전한 서명/한도/현재 binding 검사와 append의 기존 prospective 검증·SQL은 유지한다. 상태/권한 캐시·ELF 해시 생략·새 회계기0이다. 최종 관련17파일 **540 수집/540 call 실행/540 종료/540 통과·신규15·실패/오류/skip0**, 원래 collection/report/JUnit ID 일치다. 신규15의 수정 전13통과/2실패·보정 후15통과는 별도 기록하며 합산하지 않는다. source1710/기존1708 불변·mypy680 포함 정적14개 관문 통과다. 전체680파일21490개는 **수집만·새 소스 전수 실행/통과0**이다.

원래 e93 전수는 **21468 수집/call/종료·21466 통과/2실패·오류/skip0**으로 끝났다. 두 실패는 v703에서 보정한 패키지 경계·정확한 참조 목록이다. 원래 긴 V4 항목도 재시작 없이 통과했으나 새 소스 통과/성능 보장으로 소급하지 않는다. 별도 한도 진단·현재성을 no-op으로 바꾼 합성 호출 모델의 수용 채택0이다. 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/실제 정산0·첫 배포판 미완료다.

검토10개 관문·커밋 후 재검토를 거쳐 **b935c2f main 통합 완료**다. 통합 source1710과 검증 branch SHA·private176/이전138·SQL001..062/uv.lock/보존45개를 대조했다. 문서 작성 시점 새 전수 통과0이며, 준비된 원래677파일 순서+신규3파일/22건의 새 전수를 별도로 실행한다. 이전 관련/원전수 통과를 가져오지 않는다.

다음 **CI/P1-O3:** 고정 보정 소스21490건 전수다. 이어 같은 build의 독립 allocation/end/fence/전체 inventory/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·backup/restore·RPO/RTO·runbook·RC다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.703 이력 — 영수증 포트·참조 목록

[구현·LOCAL/실제 구분](../../design/settlement-receipt-port-v0703.md). 애플리케이션의 DB 직접 참조를 기존 repository 포트로 옮기고 같은 UoW 연결의 원래 중앙 reconciler를 재사용했다. 검토된 직접 참조 TEST 목록은 정확한 상대경로3개만 가산해7→10으로 갱신했으며 scanner/CVE·권위 판정은 변경하지 않았다. 같은 Git 저장소의 분리 작업트리에서 관련16파일 **360 수집/360 call 실행/360 종료/360 통과·신규7·실패/오류/skip0**, source1709 전후SHA/기존1703 불변·mypy680 포함14 gate 통과다. 새 전체679파일 **21475개는 수집만·새 소스 전수 실행/통과0**이다. 원래 main의 source1707/HEAD/깨끗한 상태와 진행 중 전수는 별도로 보존하며 통합은 종료 대조 후다. 환경 오류 시도·private 후보·이전 소스 통과는 합산하지 않는다. 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/실제 정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 원래 전수의 실제 종료·모든 실패를 대조한 뒤 수정 branch를 통합하고 고정 보정 소스의 전수를 새로 실행한다. 이어 같은 실제 user GPU/독립 allocation·end·fence·전체 inventory·host FD-VMA/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3/RC다. OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.702 이력 — bootstrap 제어 예외 보존·전수 대기

[구현·LOCAL/실제 구분](../../design/bootstrap-control-flow-v0702.md). CPU 서비스 생성자가 원래 정리 후 KeyboardInterrupt/SystemExit까지 일반 bootstrap 거절로 감싸던 경로를 보정했다. 기존 creator lease처럼 제어 예외는 같은 객체로 전파하고 일반 오류 비공개 처리·현재 권한·CAS·원래 close/drain·소비 lease는 유지한다. 실제 고정 source 관련10파일 **327 수집/327 call 실행/327 통과·신규6·실패/오류/skip0**, 원래 collection/report/JUnit ID 일치·source1707 전후SHA/기존1705 불변·mypy680 포함14 gate 통과다. 이전 source 순서 재현273통과·분리 후보6통과는 합산하지 않는다. 최신 전체677파일 **21468개는 수집만·전수 실행/통과0**이다. 원래 CPU publication 거절과 과거 RPC bootstrap 실패의 역사적 원인은 미확정이다. 제품690/마지막 수용694·새 배포/GPU/정산0·후보697 철회·첫 배포판 미완료를 유지한다.

다음 **CI/P1-O3:** 커밋 고정 source21468건을 새로 전수 실행하고 원래 CPU publication/bootstrap 거절의 문맥·단계 증거를 대조한다. 관측 만료만으로 재시작하거나 부분 통과로 후보를 승격하지 않는다. 대기 중인 전달 범위와 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3/RC가 남는다. OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.701 이력 — 타입 계약·재생 보정, 전수 미통과

[구현·LOCAL/실제 구분](../../design/type-contract-replay-repair-v0701.md). 전체 타입 오류178건/29파일을 기존 범위·억제 변경 없이 보정했다. 원래23프로파일188 BPF 출력·8개 MRO/메서드 소유자를31개 시험으로 고정했다. TEST FD 번호 재사용·CLI 정책 시계와 V5/V6 두 번째 서명 관측의 graph 참조 누락을 보정했다. 최종 관련10선택 **244 수집/244 call 실행/244 통과·신규37·실패/오류/skip0**, source1706 전후SHA/기존1672 불변·mypy680 포함14 gate 통과다. 최신 전체676파일 **21462개는 수집만·전수 실행/통과0**이다. 이전 전수는21456 수집/16969통과/3실패, 다음 전수는21460 수집/6653통과/3실패에서 중단했다. CPU metadata/서비스 bootstrap 거절은 원인 미확정이며 단일·파일·16회 반복 통과가 원본 실패를 대신하지 않는다. 실제 제품690/수용694·새 배포/GPU/정산0·후보697 철회 유지·첫 배포판 미완료다.

다음 **CI/P1-O3:** 원래 CPU metadata/서비스 bootstrap 거절의 순서·문맥/단계 진단과 원인 보정→고정 source 전수 완주를 우선한다. 전수 통과 전 새 후보를 승격하지 않는다. 대기 중인 전달 범위와 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 사용자 여정/복구→P3/RC가 남는다. 완료한 OS/설치를 반복하거나 oldGap/Unknown을 소급 해제하지 않는다.

## v0.700 이력 — 실제 original OCI wire 호출 계약 보정

[구현·LOCAL/실제 구분](../../design/original-oci-real-wire-contract-v0700.md). 전체 CI 점검에서 실제 GPU pre-store OCI 호출의 keyword-only sandbox_id/원래 정책 누락과 CPU 공통 메서드 서명 불일치를 확인해 보정했다. 느슨한 binder 대역을 실제 CRI wire 검증으로 교체하고 CPU GPU-only 입력·현재 wire/재전송·실패 latch 거절을 유지했다. 관련126파일 **4956 수집/4956 통과/0 skip·실패/오류0·신규21**·8개 비중복 shard·source1705 전후SHA/기존1698 불변이다. 전수 pytest는0이며 전체 mypy는180/31파일→178/29파일로 여전히 실패한다. 기존 후보697은 알려진 결함으로 승격 보류·설치자 허용 철회·원문 산출물 보존이며 재빌드0이다. 실제 제품690/마지막 수용694·새 actual GPU/배포/정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 남은29파일178건의 타입 계약을 검사 범위/오류 억제 변경 없이 한 묶음으로 보정하고 고정 source 전수 회귀를 수행한다. 이후 새 보정 후보를 준비한다. 후보697을 보정된 것처럼 재표기하거나 승격하지 않는다. 대기 중인 전달 범위 응답과 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3/RC가 남는다. 완료한 OS/설치 반복·부분 metadata 권위 승격·과거 Gap/Unknown 소급 해제0이다.

## v0.699 이력 — V6 후보 release-only 설치자 LOCAL 준비

[구현·LOCAL/실제 구분](../../design/v6-release-installer-readiness-v0699.md). 공식 release-only CAS 설치자의 닫힌 목록에 검토된 후보697 한 개만 추가했다. 응답 유실·재시작/멱등성·same-schema/archive/non-release 보존·마지막 target 경쟁·쓰기 사이 권한/boot/namespace 상실 및 미검토696/698/개행 거절을 검증했다. 관련14파일 **643 수집/643 실행/643 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1704 전후SHA 일치/기존1702 불변·전체0이다. 기존 후보697의 payload756/ARM 전체 입력과 v698 private91 SHA가 일치해 재빌드0이다. LOCAL/TEST이며 실제 제품690/마지막 수용694·공급/배포/host/GPU/정산0·첫 배포판 미완료다.

다음 **P1-O3/R2:** 대기 중인 데이터 전달 범위 응답을 확인하고 같은 build의 exporter/peer 마지막 참조·전역 core hook 영향을 검증한다. 준비된 공식 V6 후보와 새 불변 ARM 설치를 같은 원래 capture에 연결하며 설치만 반복하지 않는다. 전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 metadata 권위 승격·과거 Gap/Unknown 소급 해제0이다.

## v0.698 이력 — 통합 V6 offline 후보·ARM capsule LOCAL 준비

[구현·LOCAL/실제 구분](../../design/v6-offline-candidate-inputs-v0698.md). 고정 sourcee1bcd81의 통합 V6를 wheel7·새 image697/비특권 RO CPU·756-payload ARM native3/v6 capsule에 묶어 검증했다. import39/CLI27/의존31·source1704 SHA·도구161/upstream1409·기존6이미지/host 설치물을 보존했다. 이번은 문서만 변경·신규 pytest/전체0이며 v697 관련3865 고유 항목 통과·신규/확장75는 참조만 한다. 실제 제품690/마지막 수용694·ARM 실행/host 설치/재배포/새 hook/GPU/정산0이다. 데이터 전달 미응답·ALL/RM USER 및 부분 metadata 반환 거절·oldGap/Unknown180 보존·첫 배포판 미완료다.

다음 **P1-O3/R2:** 대기 중인 데이터 전달 범위를 해결한 뒤 같은 build의 exporter/peer 마지막 참조와 전역 core hook 영향을 검증하고, 준비된 공식 V6 image/39-module 새 불변 설치물을 같은 원래 capture에 연결한다. 설치만 반복하지 않는다. preexisting/pool/deferred/firmware·전체 inventory/독립 end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/빌드 반복·과거 Gap/Unknown 소급 해제0이다.

## v0.697 이력 — exporter 원래 capture·S1·128pin 복구

[구현·LOCAL/실제 구분](../../design/exporter-original-capture-v0697.md). exporter 관측을 명시적 V6의 원래 grant 전 capture·5-port actor·서명 S1·128개 원래 pin·keyless RO 복구에 연결했다. V5 import→SGT→DMA는 재사용하고 별도 RM_exports/4hook만 추가한다. 공개 ABI/ops의 예약 전 RO preflight와 실제 시작 재검사를 유지하며, raw native state와 보고 메서드를 분리했다. 공식 fresh-install import는37→39이다. 관련 **3865 고유 항목 수집/실행/최종 통과·신규·확장75**·실패/오류/skip0·collection/JUnit exact다. 초기10shard의 TEST 기대값1 보정 뒤 해당 파일·공유 fixture 소비 파일33개를 재검증해 대체했다. 보정 source1704 전후SHA/다른1703 불변·기존1683 불변이며 초기 실패/반복·예비 결과는 합산하지 않는다. 이번은 LOCAL/TEST이며 새 실제 hook/GPU/원문 공급/정산0·제품 마지막 image690/수용694·전체 회귀0·첫 배포판 미완료다.

다음 **P1-O3/R2:** 기존 데이터 전달 범위의 미응답 확인 후 같은 build의 exporter/peer 마지막 참조·전역 core hook 영향을 공식 V6/39-module 설치물의 원래 capture와 함께 실제 검증한다. preexisting/pool/deferred/firmware·전체 inventory/독립 end/fence/host FD-VMA→같은 실제 사용자 GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 metadata 권위 승격·완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.696 이력 — 원래 exporter-private 세대·양성 파괴 관측

[구현·LOCAL/실제 구분](../../design/export-private-generation-v0696.md). 원래 NVIDIA exporter의 공개 ops/priv 신원과 성공 생성→같은 세대 kfree 복귀를 연결하는 명시적 관측을 구현했다. callback 조기 복귀·FD/프로세스 종료는 해제로 세지 않는다. 기존 세대 CAS/불변 이력/owned FD를 재사용하고 V1~V5·ALL/RM USER 거절·S1/중앙 회계를 보존한다. 실제 Spark 공개 BTF와 bpftool 선언의56/16/48 배치를 대조했으며, 새 hook/GPU/S1/물리 반환/정산 수용은0이다. 관련 **3585 수집/3585 실행/3585 통과·신규150**·8개 비중복 shard·collection/JUnit exact다. TEST fixture 보정 뒤 core2818 재검증/다른1701 SHA 불변·최종 source1702 전후SHA 일치/기존1692 불변·전체0이다. 예비 실패/통과·계획 중단한 단일 capture는 합산하지 않는다. 실제 제품 image690/마지막 수용694와 구분하며 첫 배포판 미완료다.

다음 **P1-O3/R2:** 같은 build의 exporter 양성 파괴·peer 참조와 전역 kfree 관측 영향을 검증하고, 적격 보정 묶음으로 원래 grant 전 capture/actor/S1/pin 복구를 연결한다. preexisting/pool/deferred/firmware·지원 전체 inventory/독립 end/fence/host FD-VMA→같은 실제 사용자 GPU/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 관측의 반환 권위 승격·완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.695 이력 — 원래 live anchor/member 종료 경쟁 보강

[구현·LOCAL/실제 구분](../../design/original-anchor-member-end-v0695.md). 원래 live end의 `/proc` 1회 열거가 늦은 fork/exit 자식을 놓칠 수 있음을 재현하고, 같은 원래 cgroup FD/pidfd에서 anchor 단독·자식 subtree의 양성 empty를 host FD/VMA census 전후 확인하도록 보강했다. retired end·wire·중앙 usage/release/원장/Credit·ALL/RM USER 거절은 그대로다. 관련13파일 **527 수집/527 실행/527 통과·신규56**·경고3·실패/오류/skip0·collection/JUnit exact·source1698 전후SHA 일치/기존1694 불변·전체0이다. 예비 재현/TEST mode 오류·좁은114 통과는 합산하지 않는다. LOCAL/TEST 증거이며 새 actual host/GPU/배포/정산0·제품 마지막 실제 image690/v694·Unknown/oldGap 보존이다. 첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원 driver 전체 inventory·독립 end/fence/host FD-VMA의 적격 경로를 검증하고, 보정 묶음이 고정된 뒤 공식 offline 설치물/같은 실제 사용자 GPU·S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit을 수용한다. ALL 미지원·RM USER-only 거절을 부분 관측으로 우회하지 않는다. 이어 지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/V5 설치/owner 상실 반복·중복 회계기·oldGap/Unknown 소급 해제0이다.

## v0.694 이력 — 공식 V5 원래 pin·owner 상실·SGT/DMA 관측

[설계·실제/LOCAL 구분](../../design/installed-v5-owner-loss-acceptance-v0694.md). 설치된 공식 V5에서 원래115 pin/38hook/153trace FD를 생성하고 owner의 실제 pidfd 종료 뒤 같은 영수증을 RO 복구했다. 자기16KiB NO_MAP/import의 원래 SGT→DMA 사슬을 관측했으며 최종 미연결 DMA0/SGT0·양성 완결 import/SGT/DMA 사슬1이다. 명시적115pin 종료·자기230이름 부재·원래 Pod/정책 UID 정리·기존 capsule21/source196 SHA·제품690 Ready4/사용자 TLS/Unknown180을 확인했다. 관련11파일 **430 수집/430 실행/430 통과·신규0**·경고2·source1697 불변·전체0이다. 이번 관측을 과거 V4 입력의 소급 증명이나 전체 반환/사용자 S1/비영 정산 권위로 삼지 않는다. 첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원 driver의 전체 inventory와 독립 end/fence/전체 host FD-VMA 실행 가능성을 검증하고, 이번 V5 사슬을 포함한 exporter-peer/preexisting/pool/deferred/firmware 범위를 기존 physical fact issuer에 적격화한다. ALL-driver 미지원·RM USER-only 거절을 부분 typed metadata로 우회하지 않는다. 같은 실제 user GPU/raw/archive/headACK→기존 중앙 비영 usage/원장/Credit·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/설치/단순 owner 상실 반복·새 회계기·oldGap/Unknown 소급 해제0이다.

## v0.693 이력 — ARM offline 설치·공식 V5 import 수용

[설계·실제/LOCAL 구분](../../design/arm-offline-v5-host-acceptance-v0693.md). 준비된754-payload V5 ARM capsule을 Spark의 새 불변 prefix에 공식 offline 설치하고 dependency31/CLI27/원래 pause archive·핵심 import37 SHA·V5 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID 정리·후속 부재 확인 후 원래 RO helper에서 같은 설치를 재검증했다. 기존 prefix20/source196 SHA·제품690 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap을 보존했다. 제품/설치자/시험 코드 변경0·관련8파일 **350 수집/350 실행/350 통과·신규0**·경고2·실패/오류/skip0·source1697 전후SHA 일치/전체0이다. observer/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V5의 원래 actual capture/115pin/owner 상실·DMA 입력 출처를 fresh build/target/current 권한·hook/map/pin/FD 영향 대조 후 검증하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 원래 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 V5 설치/OS·불필요한 source 등록 반복과 oldGap/Unknown 소급 해제0이다.

## v0.692 이력 — V5 후보 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](../../design/v5-candidate-pilot-acceptance-v0692.md). 고정 제품 source75d4796/image690을 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import37 SHA·사용자 API TLS GET·멱등 재검증을 수용했다. 개발692는 검토된690 literal/관련 시험만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인·원래 서버 exit0/listener 종료이며 이미지/원문은 보존한다. 관련14파일 **619 수집/619 실행/619 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1697 전후SHA 일치/기존1695 불변·전체0이다. ARM V5 capsule은 LOCAL 준비만·host 설치/actual V5 hooks/GPU/비영 정산0이다. Unknown180/예약/Credit·oldGap/RM USER 및 V5 metadata-only 반환 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 준비된 V5 ARM capsule을 fresh 동일 범위 대조 후 새 불변 prefix에 공식 설치/import37하고 원래 actual V5/pin115/owner 상실·DMA 입력 출처·exporter-peer/preexisting/pool/deferred/firmware·current/end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한690 공급/OS·구 prefix 덮어쓰기·과거 Gap/Unknown 소급 해제0이다.

## v0.691 이력 — 통합 V5 offline 후보·ARM capsule LOCAL 준비

[구현·LOCAL/실제 구분](../../design/v5-offline-candidate-inputs-v0691.md). 고정 source75d4796의 통합 V5를 wheel7·새 image690/비특권 RO CPU·754-payload ARM native3/v6 capsule에 묶어 검증했다. import37/CLI27/의존31·source1697 SHA·도구161/upstream1409·이전5이미지/기존 설치물을 보존했다. 이번은 문서만 변경·신규 pytest/전체0이며 v690의 관련1925 수집/실행/통과를 새 실행으로 합산하지 않는다. 실제 제품684/마지막 수용688·ARM 실행/host 설치/재배포/observer/GPU/정산0이다. oldGap/Unknown180/예약/Credit·RM USER 및 V5 metadata-only 반환 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** image690를 기존 release-only CAS 설치자에서 검토하고 fresh 동일 target/권한/영향을 기존 승인과 대조해 공식 공급·import·같은 설치 CPU 기동·새 불변 ARM prefix import를 수용한다. 이어 원래 actual V5/pin115/owner 상실·DMA 입력 출처·exporter-peer/preexisting/pool/deferred/firmware·원래 current/end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/독립 SGT 재포장·구 prefix 덮어쓰기·과거 Gap 소급0이다.

## v0.690 이력 — 원래 import→SGT→DMA capture·복구

[구현·LOCAL/실제 경계](../../design/original-import-sgt-dma-capture-v0690.md). 전향적 SGT backing 세대를 DMA 진입/복귀에 연결하고 명시적 V5의 원래 capture·actor·signed S1·115pin/RO owner 상실 복구를 구현했다. 모호성·재사용/늦은 연결·부분 시작/pin/Ready 응답 유실·권한/이력 경쟁·재시작을 거절한다. 기존 V1~V4/bytecode16·중앙 경로 보존·공식 import closure33→37이다. 관련32파일 **1925 수집/1925 실행/1925 통과·신규175**·4 shard 경고 총8회·실패/오류/skip0·collection/JUnit exact다. TEST2 보정 뒤 core1799 재검증/이전 core는 미합산·생산 포함 나머지1695 불변·기준1676 불변·전체0이다. 실제 kernel/GPU·설치/재배포·중앙 정산0·제품684/마지막 실제 수용688이며 첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 통합 V5의 고정 source로 공식 후보·전체 ARM capsule을 준비하고 fresh 지원 build/target/current 권한·증가분(hook4/map5/pin13/FD17)을 기존 승인과 대조한다. 같은 새 불변 설치의 import37·원래 actual V5/pin115/owner 상실·양성 세대 사슬로 DMA 입력1의 출처를 판별한다. exporter-peer/preexisting/pool/deferred/firmware·원래 current/end/fence/전체 host FD-VMA 적격화→같은 실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/설치 반복·부분 metadata 권위 승격·oldGap/Unknown 소급 해제0이다.

V5 복구는 원래115 pin/영수증만 RO로 열고 매 I/O 전후 current/object 및5범위 전체 이력을 재검사한다. 원래 owner 상실 뒤 새 observer·hook·map·source로 과거 Gap을 재구성하지 않는다. 기존 V4의102 pin과 혼용하지 않는다. 실제 복구 수용은 아직 v688의 V4이며 새 V5는 LOCAL이다.

## v0.689 이력 — 원래 import→SGT 등록 세대 연결

[구현·LOCAL/실제 경계](../../design/original-import-sgt-registration-v0689.md). 고정 NVIDIA580.178.04 공식 archive/file4를 대조하고, 공개 nv_register_sgt/nv_unregister_sgt의 원래 import→등록 신원을 세대 CAS·보존 history·양성 해제로 연결했다. 진입 import stamp의 복귀 재검사·미관측/늦은 주소 연결 거절·partial native 정리·sticky 관측 실패를 구현했다. 기존 V4 resource bytecode12/wire·중앙 경로 보존, 새 경로의 실제 kernel/GPU·설치·S1/pin 통합0이다. 관련23파일 **1501 수집/1501 실행/1501 통과·신규137**·경고2·당시 source1692 전후SHA 일치다. 새 TEST만 서식 변경 후 AST동일/나머지1691 SHA불변·137 수집/실행/통과를 별도 재검증했으며 두 실행을 합산하지 않는다. 기존1684 불변·전체0이다. 실제 제품684/마지막 수용688이며 DMA 입력1의 실제 원인·전체 반환/정산·첫 배포판은 미완료다.

다음 **P1-O3/R2:** 원래 import→SGT→DMA 전체 사슬의 전향적 backing 세대·모호성/해제/재사용 경쟁을 구현하고 새 명시적 capture/actor/pin/RO-owner-loss profile에 묶는다. 통합 후 같은 지원 build의 실제 원래 관측으로 DMA 입력1 출처를 판별한다. 독립 SGT만 재포장/재배포하지 않는다. exporter-peer/preexisting/pool/deferred/firmware·current/end/fence/전체 host FD-VMA 적격화→같은 실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드/ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.688 이력 — 공식 V4 원래 pin·owner 상실 복구 수용

[설계·실제/LOCAL 구분](../../design/installed-v4-owner-loss-acceptance-v0688.md). 설치된 공식 V4에서 원래102 pin을 생성하고 owner의 실제 pidfd 종료 뒤 같은 영수증을 RO 복구했다. 자기16KiB NO_MAP/import 참조 유지→양성 page free1/DMA unmap2/import release1과 OS154/RW2 종료·오류0을 관측했다. 명시적102pin 종료·자기204이름 부재·원래 Pod/정책 UID 정리·기존 capsule20/source196 SHA·제품684 Ready4/사용자 TLS/Unknown180을 확인했다. 관련7파일 **118 수집/118 실행/118 통과·신규0**·경고2·source1689 불변·전체0이다. DMA 입력1 미연결·전체 반환/실제 사용자 S1/중앙 비영 정산은 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 V4에 남은 미연결 DMA 입력1의 원래 import/backing 출처와 exporter-peer/preexisting/pool/deferred 범위를 규명하고 세대·실패/경쟁/재시작 시험으로 보강한다. 같은 원래 current/end/fence/전체 host FD-VMA와 적격화한 뒤 실제 user GPU/raw/archive/headACK→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수로 진행한다. 완료한 OS/설치/단순 owner 상실 반복·균형 counter의 반환 권위 승격·oldGap/Unknown 소급 해제0이다.

## v0.687 이력 — 보정 ARM offline 설치·공식 V4 import 수용

[설계·실제/LOCAL 구분](../../design/corrected-arm-offline-v4-host-acceptance-v0687.md). 준비된750-payload V4 ARM capsule을 Spark의 새 불변 prefix에 공식 offline 설치하고 dependency31/CLI27/원래 pause archive·핵심 import33 SHA·V4 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID 정리·후속 부재 확인 후 원래 RO helper에서 같은 설치를 재검증했다. 기존 prefix19/source196 SHA·제품684 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap을 보존했다. 제품/설치자/시험 코드 변경0·관련8파일 **322 수집/322 실행/322 통과·신규0**·경고2·실패/오류/skip0·source1689 전후SHA 일치/전체0이다. observer/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V4의 원래 actual capture/pin/owner 상실을 fresh build/target/current 권한·hook/map/pin/FD 영향 대조 후 검증하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 원래 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 V4 설치/OS·불필요한 source 등록 반복과 oldGap/Unknown 소급 해제0이다.

## v0.686 이력 — V4 후보 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](../../design/corrected-v4-candidate-pilot-acceptance-v0686.md). 고정 제품 sourcef42659a/image684을 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import33 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발686는 검토된684 literal/관련 시험만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인, 원래 서버 exit0/listener 종료·이미지/원문 보존이다. 관련14파일 **581 수집/581 실행/581 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1689 전후SHA 일치/기존1687 불변·전체0이다. 보정 ARM V4 capsule은 LOCAL 준비만 완료·host 설치/GPU0이다. Unknown180/예약/Credit·oldGap/RM USER-only release 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 준비된 V4 ARM capsule을 fresh 동일 범위 대조 후 새 불변 prefix에 공식 설치/import하고, 원래 V4 actual capture/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한684 공급/OS·자기 컴포넌트 실험 반복과 oldGap/Unknown 소급 해제0이다.

## v0.685 이력 — 콜백 보정 V4 offline 후보 준비

[구현·LOCAL/실제 구분](../../design/corrected-v4-offline-candidate-inputs-v0685.md). 고정 source f42659a의 콜백 보정을 새 wheel7·image684/RO CPU·전체750-payload ARM native3/v6 capsule에 묶어 검증했다. import33/CLI27/의존31·source1689 SHA·도구161/upstream1409·기존350/657/675/680 이미지·원문을 보존했다. 이번은 문서만 변경·신규 pytest/전체0이며 같은 source의 v684 관련631 수집/실행/통과를 새 실행으로 합산하지 않는다. 실제 제품은680/마지막 ARM 설치v683·보정의 host 설치/재배포/observer/GPU/정산0이다. oldGap/Unknown180/예약/Credit·RM USER-only 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 보정 image684를 기존 release-only CAS 설치자에서 검토하고 같은 승인 범위의 fresh 권한/target 대조 후 공식 공급·import/CPU 기동·새 불변 ARM prefix 설치/import를 수용한다. 이어 실제 V4 선언/pin102/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA→같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/펌웨어·구 capsule 재설치/덮어쓰기·개인 overlay·과거 Gap 소급0이다.

## v0.684 이력 — V4 선언 거절·소유 callback 결함 보정

[설계·실제/LOCAL 구분](../../design/v4-owned-generation-callback-fix-v0684.md). 실제 설치 V4 actor가 start 뒤 pin 선언에서 거절되어 원래 선언/known pin·GPU 작업은0이었다. 원래 exec terminal1과 자기 pin204이름 부재·원래 Pod/정책 UID 정리·mount/기존 prefix18/source196 보존을 확인했다. 생산 세대 pack에 없는 current를 TEST 대역만 제공한 결함을 native 계약으로 재현하고 OS/RW 소유 trace callback 대조로 수정했다. 제품은 아직 sourcecf9b2d3/image680이며 보정의 실제 재배포/102pin·owner 상실 수용은0이다. 관련16파일 **631 수집/631 실행/631 통과·신규6**·경고2·실패/오류/skip0·source1689 전후SHA 일치/기존1684 불변·전체0이다. 이전 중단/예비 결과는 합산하지 않는다. 제품680 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap/RM USER-only 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 보정 source를 고정해 공식 후보/전체 ARM capsule을 공급하고 같은 승인 범위에서 실제 V4 선언·pin/owner 상실을 다시 검증한다. 구 설치물 덮어쓰기/개인 overlay·과거 Gap 소급0이다. shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA→같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다.

## v0.683 이력 — ARM offline 설치·공식 V4 import 수용

[설계·실제/LOCAL 구분](../../design/arm-offline-v4-host-acceptance-v0683.md). 준비된750-payload V4 ARM capsule을 Spark의 새 불변 prefix에 공식 offline 설치하고 dependency31/CLI27/원래 pause archive·핵심 import33 SHA·V4 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID 정리·후속 부재 확인 후 원래 RO helper에서 같은 설치를 재검증했다. 기존 prefix18/source196 SHA·제품680 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap을 보존했다. 제품/설치자/시험 코드 변경0·관련8파일 **322 수집/322 실행/322 통과·신규0**·경고2·실패/오류/skip0·source1689 전후SHA 일치/전체0이다. observer/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V4의 원래 actual capture/pin/owner 상실을 fresh build/target/current 권한·hook/map/pin/FD 영향 대조 후 검증하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 원래 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 V4 설치/OS·불필요한 source 등록 반복과 oldGap/Unknown 소급 해제0이다.

## v0.682 이력 — V4 후보 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](../../design/v4-candidate-pilot-acceptance-v0682.md). 고정 제품 sourcecf9b2d3/image680을 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import33 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발682는 검토된680 literal/관련 시험만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인, 원래 서버 exit0/listener 종료·이미지/원문 보존이다. 관련14파일 **571 수집/571 실행/571 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1689 전후SHA 일치/기존1687 불변·전체0이다. ARM V4 capsule은 LOCAL 준비만 완료·host 설치/GPU0이다. Unknown180/예약/Credit·oldGap/RM USER-only release 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 준비된 V4 ARM capsule을 fresh 동일 범위 대조 후 새 불변 prefix에 공식 설치/import하고, 원래 V4 actual capture/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한680 공급/OS·자기 컴포넌트 실험 반복과 oldGap/Unknown 소급 해제0이다.

## v0.681 이력 — V4 offline 후보·ARM capsule LOCAL 준비

[구현·LOCAL/실제 경계](../../design/v4-offline-candidate-inputs-v0681.md). 고정 source cf9b2d3의 wheel7·잠금 의존31·payload750/import33/CLI27을 새 offline AMD image680/비특권 RO CPU smoke로 검증했다. 같은 전체 payload750의 ARM native3·v6 capsule을 새 `/tmp` stage에서 검증했고 기존 도구161/upstream1409·base/657/675·prefix/원문을 보존했다. ARM 실행/host 설치/cluster·DB/observer/GPU/정산0·실제 제품675 마지막 수용v678이다. 이번 repo는 문서만 변경·신규 pytest/전체0이며 기존 동일 runtime source1689 SHA의 v680 관련1151 수집/실행/통과는 새 실행으로 합산하지 않는다. oldGap/Unknown180·Credit/예약·RM USER-only release 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 검토된680 release literal/현재 권한·같은 target를 기존 승인과 대조해 공식 공급/import·같은 설치 CPU 기동·새 불변 ARM prefix import를 수용하고, 원래 V4 실제 attach/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·복구/RPO·RTO/runbook/RC·고정 source 전수다. 로컬 포장 성공을 권위로 올리거나 완료한675/OS/빌드를 반복하지 않는다.

## v0.680 이력 — 원래 typed 자원 capture·signed S1·pin 복구

[구현·LOCAL/실제 경계](../../design/original-resource-capture-recovery-v0680.md). 명시적 V4에만 page/contiguous/DMA/import graph를 grant 전 원래 capture·actor·signed S1·pin102/RO owner 상실 복구에 연결했다. live/RO 공통 decoder와 두 전체 이력 대조·현재 권한·원래 object/zero-miss를 유지한다. partial attach·Ready/부분 pin 응답 유실·동시 호출·private 이력 경쟁·재시작을 검증했으며 새 observer 재기동/과거 Gap 소급0이다. 기존 V1~V3/bytecode·중앙 usage/release/원장/Credit·RM USER-only release 거절은 보존한다. 관련28파일 **1151 수집/1151 실행/1151 통과·신규131**, 경고2·실패/오류/skip0·source1689 전후SHA 일치/기존1666 불변·전체0이다. 예비 오류/실패는 최종에 합산하지 않는다. 실제 observer/GPU/원격host/운영DB 접근·재배포0·cluster GET-only에서 원래 UID/boot·Spark Ready·제품runtime4 Ready/image675 확인이다. 제품 마지막 실제 수용v678·Unknown180/oldGap 변경0·첫 배포판 미완료다.

다음 **P1-O3/R2:** V4 import33의 새 공식 후보·ARM capsule과 원래 V4의 실제 supported-build attachment/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 end/fence/전체 host FD-VMA와 함께 적격화한다. 이어 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·복구/RPO·RTO/runbook/RC·고정 source 전수다. 부분 graph를 반환 권위로 올리거나 완료한 OS/capsule/source 등록을 반복하지 않는다.

## v0.679 이력 — typed page/DMA/import 세대 보존·전향적 graph

[구현·LOCAL/실제 경계](../../design/typed-resource-generation-graph-v0679.md). system/contiguous page·DMA map·DMA-BUF import의 성공 publication/양성 free 복귀를 세대 CAS·보존 이력으로 묶었다. DMA backing은 map 진입 당시 종류/세대만 고정하고 복귀에 재검사해 늦은 주소 연결·재사용 혼동을 차단한다. 부분 setup 실패는 원래 FD를 정리하고, owner·scope·map·16hook 관측 실패는 sticky 거절하며 원래 owner의 명시적 close까지 FD를 보존한다. 재시작/재채택0이다. 기존56 bytecode·V1/V2/V3 S1·중앙 usage/release/원장/Credit·RM USER-only release 거절을 유지한다. 관련27파일 **1623 수집/1623 실행/1623 통과·신규265**, 경고2·실패/오류/skip0·source1679 전후SHA 일치/기존1675 불변·전체0이다. 예비 sandbox270 setup error는 최종에 합산하지 않는다. 실제 observer/GPU/원격host/cluster/운영DB 접근·재배포0·제품675 마지막 실제 수용v678·Unknown180/oldGap 변경0·첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 전향적 typed graph를 원래 grant 전 capture·actor·signed S1·pin/owner 상실 복구에 연결하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성과 원래 end/fence/전체 host FD-VMA를 검증한다. 이어 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수다. 부분 graph를 반환 권위로 올리거나 완료한 OS/capsule/source 등록을 반복하지 않는다.

## v0.678 이력 — 새boot/V3 source binding CAS·세대 회수 수용

[설계·실제/LOCAL 구분](../../design/current-boot-v3-source-binding-v0678.md). 같은 Spark source ID4개/principal/device/project를 유지해 새boot·745-payload manifest binding을 기존 중앙 CAS2→3으로 갱신했다. 공식 material/v2 prepare→register/exact replay→빈 FIRST outbox를 사용하고, 정리 후 원래 RO helper에서 current4·중앙 session/raw/ACK0·직전 epoch 자격4개의401·원래168파일 SHA/새28파일을 확인했다. 기존 공개 CA 재사용·관리자 자격은 격리 Pod emptyDir에만 전달·원래 UID 정리/부재 확인이다. 제품675 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap 유지다. 관련7파일 **440 수집/440 실행/440 통과·신규4**·경고2·실패/오류/skip0·source1676 전후SHA 일치/기존1675 불변·전체0이다. 등록/빈 outbox는 GPU·fence/물리 반환·정산 권위가 아니다. RM USER-only release 거절은 유지하며 첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원 target의 shared/import/export/preexisting/pool/deferred/DMA 완전성을 원래 end/fence/완전 host FD-VMA와 묶어 적격 반환 producer를 통합·검증한다. RM 부분 목록·V3 import/등록/균형 counter를 반환 권위로 승격하지 않는다. 이어 같은 실제 사용자 GPU/S1/current/raw/archive/headACK→기존 중앙 비영 정산·지원 다중노드 학습·추론/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수다. 필요 없는 capsule/binding 반복과 oldGap/Unknown 소급 해제0이다.

## v0.677 이력 — ARM offline 설치·공식 V3 import 수용

[설계·실제/LOCAL 구분](../../design/arm-offline-v3-host-acceptance-v0677.md). 준비된745-payload ARM capsule을 Spark의 새 불변 prefix에 공식 설치하고, dependency31/CLI27/원래 image·핵심 import28 SHA·V3 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID로 정리하고 원래 RO helper에서 같은 설치를 다시 열어 검증했다. 기존 prefix17/source168·제품675 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap 보존이다. 기록 파일 이름 충돌 뒤 설치 재실행 없이 완전 readback으로 결과를 확인했다. 개발677은 오래된 AST 동일성 시험을 보정하고 원래 검사 보존의 가산 검증1개를 추가했다. 관련7파일 **286 수집/286 실행/286 통과·신규1**, 경고2·실패/오류/skip0·source1676 전후SHA 일치/기존1675 불변·전체0이다. daemon 시작/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V3 profile을 fresh node/source binding·원래 실행 권한과 연결해 같은 실제 사용자 GPU/S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 완료한 capsule 재설치·자기 컴포넌트 반복·oldGap/Unknown 소급 해제0이다. 지원 다중노드 학습·추론/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수로 이어간다.

## v0.676 이력 — 후보675 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](../../design/runtime-candidate-pilot-acceptance-v0676.md). 고정 제품 source8d66ad3/image675를 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고, 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import28 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발676은 설치자 allowlist/TEST만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인, 이미지/원문은 보존했다. 관련13파일 **525 수집/525 실행/525 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1676 전후SHA 일치/기존1674 불변·전체 회귀0이다. ARM native3/745-payload capsule은 LOCAL 준비만 완료·host 설치/GPU0이다. Unknown180/예약/Credit·oldGap 유지·첫 배포판 미완료다.

진단 glob 실수로 임시 artifact 전송 bearer의 Secret 원문이 도구 출력에 포함됐다. 원래 서버 exit0·listener 종료·원래 Secret UID 정리/부재를 확인했고 해당 bearer/서버 재사용0이다. 제품/OIDC/Rancher 자격과 별개이며 비밀 값은 문서·Git에 기록하지 않는다.

다음 **P1-O3/R2:** 준비된 ARM capsule을 새 불변 prefix로 설치/import 검증한 뒤 공식 V3 profile·같은 실제 사용자 GPU/S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 완료한675 공급·자기 컴포넌트 실험 반복/oldGap·Unknown 소급 해제0이다. 다중노드 학습·추론/진척·ETA/중지·drain→같은P2 사용자 여정/복구→P3 장애·복구/runbook/RC·고정 source 전체 회귀로 이어간다.

## v0.675 이력 — V3 설치 import closure·고정 후보 검증

[설계·LOCAL/설치 구분](../../design/release-generation-import-closure-v0675.md). 기존 공식 설치 probe의 닫힌 import 목록에 V3의 지연 로딩 의존13개를 추가해 핵심28개를 실제 import·fresh 경로/원문 SHA·같은 wheel의 단일 regular member로 검증한다. 재귀 plugin/CLI main 탐색·GPU/host/DB port 호출·새 회계/권위는 없다. wheel7·새 venv의 import28/CLI27을 확인했지만 개발 dependency bridge이며 완전 offline 수용과 구분한다. 고정 source8d66ad3의 새 offline AMD 후보675를 network=none/pull=false로 빌드하고 비특권/RO/no-host-mount CPU smoke에서 payload745·import28·CLI27/의존31을 검증했다. config-ID는 registry digest가 아니며 기존 base/657 이미지·원문을 보존했다. 관련8파일 **271 수집/271 실행/271 통과·신규92**·경고2·실패/오류/skip0·collection/JUnit exact·source1676 전후SHA 일치/기존1674 불변·전체 회귀0이다. 실제 제품657·Unknown180/예약/Credit 유지(마지막 live 확인674)·첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 후보의 지원 ARM host import/공식 V3 실행 profile과 같은 설치 실제 사용자 GPU·원래 S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 제품657 재공급·컴포넌트 귀속 실험 반복·import 성공의 실행/반환 권위 승격·oldGap/Unknown 소급 해제0이다. 이어 다중노드 학습/추론·진척/ETA·중지/drain→같은 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수다.

## v0.674 이력 — 원래 세대 capture·pin·owner 상실 복구

[설계·실제/LOCAL 구분](../../design/original-generation-capture-recovery-v0674.md). 보정된 OS/RW 세대 이력을 명시적 V3 capture·원래 actor·signed S1 Start/intent/known/Ready·pin50·읽기 전용 복구에 연결했다. V1/V2 wire·기존56 bytecode·중앙 usage/release/원장/Credit은 보존한다. 실제 original actor의 pidfd 종료 뒤 새 자기 RM3/UVM2·OS63/RW3 양성 생성/free·이전 세대26·오류/미종료0을 같은 pin에서 검증하고 명시적 planned stop으로 pin50/FD를 정리·원래 UID의 임시 Pod도 정리했다. 사용자 GPU·전체 target/물리 반환/fence·실제 사용자 S1/중앙 비영 정산 수용은 아니다. 관련43파일 **2646 수집/2646 실행/2646 통과·신규51**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1675 전후SHA 일치/기존1655 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** V3의 새 import closure를 포함한 후보 공급·실행 profile을 검증하고, 지원 target의 shared/import/export/preexisting/pool/deferred 전체 경계와 원래 S1/current/end/fence/완전 host FD-VMA를 연결해 실제 공식 사용자 GPU/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 제품657 재공급·단순 자기 귀속/owner 실험 반복·부분 ALL fallback·host-heap-zero 새 gate·oldGap/Unknown 소급 해제0이다. 이어 실제 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수다.

## v0.673 이력 — 양성 free·세대 CAS 보정 실제 자기 probe 완결

[설계·실제/LOCAL 구분](../../design/rm-positive-free-correction-v0673.md). 공개 RW free 복귀를 원래 OS 관측에 반영하는 별도 명시적 보정 모드를 구현했다. 세대+상태 단일 word CAS와 write-once 신원/단조 stage 이력으로 key 삭제·과거 오류 지우기 없이 재사용/늦은 free 복귀를 구분한다. 최종 실제 정상175/SIGKILL174 생성·free 진입·free 복귀가 일치·오류/미종료0·이전 세대90/95 보존·두 전체 자기 probe terminal0/component 균형이다. GPU 계산·전체 target/물리 반환·S1·중앙 정산 수용은 아니다. 기존48 bytecode/과거 거절5·3/중앙 경로를 보존했다. 관련36파일 **2421 수집/2421 실행/2421 통과·신규122**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1670 전후SHA 일치/기존1663 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 보정된 세대/history를 기존 OriginalTargetDriverLifecycle·actor/pins·원래 S1 capture에 연결하고 지원 target의 shared/import/export/preexisting/pool/deferred 완전성과 owner 상실/경쟁/재시작을 검증한다. 단순 자기 귀속 실험 반복이나 component 균형의 물리 권위 승격0이다. 같은 원래 current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 진행하며 oldGap/Unknown 소급 해제0다.

## v0.672 이력 — 원래 publication 세대·RW 양성 파괴 연결

[설계·실제/LOCAL 구분](../../design/rm-publication-generation-v0672.md). 원래 OS 성공 publication에만 private 단회 표식을 붙여 같은 RW 생성 frame/공개 반환/양성 free 복귀를 연결했다. 최종 실제 정상/SIGKILL 각각 실패 뒤 OS 행이 같은 원래 표식의 RW phase3과 연결1·RW 생성2/free2/오류0이다. 같은 module SHA의 기존 compiled free(kfree/vfree·os_free_mem call 없음) 근거와 대조했다. 단 실패 삽입과 뒤 조회의 원자성·전체 GPU 반환은 미입증이다. OS errors5/3와 terminal1 거절·원문을 보존했고 key 강제 삭제/정산 승격0·기존40 bytecode/중앙 경로 유지다. 관련35파일 **2299 수집/2299 실행/2299 통과·신규116**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1667 전후SHA 일치/기존1658 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 확인된 공개 typed free 경계를 원래 OS 수명 관측에 세대 안전하게 반영한다. lookup→delete를 CAS로 간주하지 않고 불변 실패 이력·재사용/겹침/누락/owner 상실/재시작·전체 target probe를 검증한다. 동일 귀속 진단 반복이 아니라 원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 진행한다. oldGap/Unknown 소급 해제0다.

## v0.671 이력 — 원래 OS 삽입 충돌·실패 위치 구분

[설계·실제/LOCAL 구분](../../design/rm-os-error-provenance-v0671.md). 원래 OS guard의 실패 위치·공개 helper errno·자기 map phase를 분리했다. 실제 정상/SIGKILL은 object-insert -EEXIST1·실패 뒤 같은 key 조회 phase1(mask2)과 nested_create4/2로 오류5/3이 정확히 나뉜다. 전체 probe는 둘 다 terminal1 거절이며, 기존 key를 지우거나 양성 반환/정산으로 올리지 않았다. 원래 자원 종류·해제 경로·세대 동일성·실제 오류 인과 순서는 아직 미입증이다. 기본36 bytecode/중앙 경로를 보존했다. 관련34파일 **2183 수집/2183 실행/2183 통과·신규106**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1664 전후SHA 일치/기존1657 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 같은 충돌 key/원래 세대를 기존 typed 양성 파괴·고정 binary의 공개 free 경로에 연결한다. RW-lock/cache·물리 잔존·free-return gap으로 추정하거나 map 강제 삭제로 통과시키지 않는다. 세대 안전한 실패/경쟁/재시작·전체 target/원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 이어간다. oldGap/Unknown 소급 해제0다.

## v0.670 이력 — child import 양성·전체 OS guard 거절 보존

[설계·실제/LOCAL 구분](../../design/linux-dmabuf-child-import-v0670.md). 원래 자기 child가 수신 FD를 새 자기 root로 import하고 FD를 먼저 닫는 경로를 구현했다. 실제 정상/SIGKILL 두 순차 실행의 원래 typed 관측은 import1·page1·DMA2 유지→같은 import release1/page free1/unmap2·exact backing link1을 보였으나, 전체 probe는 원래 OS 오류5/3·entry/return 불일치로 둘 다 terminal1 거절이다. 실패를 성공/반환 권위로 올리지 않고 원문·원래 guard·36 bytecode·중앙 경로를 보존했다. 관련33파일 **2077 수집/2077 실행/2077 통과·신규89**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1661 전후SHA 일치/기존1654 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 원래 OS 오류5/3와 create-entry/return 불일치의 공개 ABI·중첩/반환 실패/세대 출처를 규명한다. ABA/cache/누수로 추정하거나 guard를 우회하지 않는다. 전체 target preexisting/pool/deferred/peer·exporter/observer 상실/경쟁/재시작→같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수다. 완료한 단순 child/자기 import 반복·oldGap/Unknown 소급 해제0다.

## v0.669 이력 — 다른 자기 process의 DMA-BUF 참조·양성 해제

[설계·실제/LOCAL 구분](../../design/linux-dmabuf-child-reference-v0669.md). 원래 자기 child 한 개에만 검증된 DMA-BUF FD를 전달하는 소유권·단회 전송·pidfd barrier를 구현했다. 실제 정상/강제 종료 두 순차 시험에서 부모 root2/일반FD/원본·복제exportFD 종료 뒤에도 child가 page1/DMA1을 유지했고, child 종료 뒤 같은 원래 page free1/unmap1·exact link1을 확인했다(오류/누락0·각60 trace FD/export2FD/child·socket·pidfd 정리). 종료만을 반환 증거로 쓰지 않는다. 원래 OS89/88/pending1·Incomplete/36 bytecode/중앙 경로 보존·전체 target/정산 권위 false다. 관련32파일 **1988 수집/1988 실행/1988 통과·신규100**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1659 전후SHA 일치/기존1655 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 외부 process importer·원래 exporter 상실과 target preexisting/pool/deferred 참조 완전성·원래 observer owner 상실/경쟁/재시작을 검증한다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 단순 child FD-holder 반복·oldGap/Unknown 소급 해제0다.

## v0.668 이력 — same-GPU DMA-BUF importer·두 해제 순서

[설계](../../design/linux-dmabuf-import-release-v0668.md)/[증거](../../evidence/linux-dmabuf-import-release-v0668-2026-10-16.json). 같은 승인 helper/RO host/current·자기 root2/16KiB·FD import1이다. 기존60FD에15 transient FD/공개4hook을 추가했고 각75FD/export2FD를 정리했다. 외부 peer·GPU 계산/VA/mmap·새 host/Pod/RBAC/mount/OS/제품/DB 변경0·초기 거절 원문 보존이다. 같은 GPU의 다른 자기 root로 FD import를 구현하고 같은 opaque import 객체의 양성 release를 관측했다. 두 실제 순서에서 importer-first 해제 뒤에도 exporter가 page1/DMA1을 유지했고, importer-last는 exporter FD2 종료 뒤 page1/DMA2를 유지하다 마지막 import 해제 뒤 모두 반환됐다(오류/누락0·각75 trace FD/export2FD 정리). 초기 실제 관측의 인자 슬롯 오류는 거절·원문 보존 후 공개6번째 인자로 수정했고, 최종 두 실행의 module SHA는 최종 소스와 일치한다. 외부 peer/전체 target 반환·정산 권위 false·원래 OS Incomplete/32 bytecode/중앙 경로 보존이다. 관련31파일 **1888 수집/1888 실행/1888 통과·신규165**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1657 전후SHA 일치/기존1650 불변·전체0다. 제품657/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 외부 peer·preexisting/pool/deferred 참조와 원래 target graph 완전성·owner 상실/경쟁/재시작을 검증한다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 exporter/importer 순서 시험 반복·oldGap/Unknown 소급 해제0다.

## v0.667 이력 — Linux DMA-BUF exporter·원래 FD 정리

[설계](../../design/linux-dmabuf-export-lifetime-v0667.md)/[증거](../../evidence/linux-dmabuf-export-lifetime-v0667-2026-10-16.json). 같은 승인 helper/RO host/current·자기 root2/16KiB·기존60 trace FD와 DMA-BUF2FD·정상 RM duplicate1이다. 외부 전송/importer/peer·GPU 계산/VA/mmap·새 host/Pod/RBAC/mount/OS/제품/DB 변경0이다. 모호한 copyout의 미확인 FD는 강제 탐색/종료하지 않는다. 연속·비연속 두 순차 자기 메모리에서 실제 Linux DMA-BUF FD와 복제본의 exporter/size/inode 일치·root2/일반 FD/원본 export FD 종료 뒤 page1/DMA1 유지·마지막 복제 FD 뒤 같은 free1/unmap1을 확인했다(오류/누락0·각 trace60FD/export2FD 정리). raw GPU ioctl217/2608 ABI와 기존 FD 소유권·정리를 공유하며, 모호한 출력의 채택/재시도·불완전 setup의 clean report를 거절한다. 실제 module SHA는 최종 소스와 일치한다. importer/peer/전체 target 반환·정산 권위는 false·원래 OS Incomplete/32 bytecode/중앙 경로 보존이다. 관련29파일 **1723 수집/1723 실행/1723 통과·신규87**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1653 전후SHA 일치/기존1648 불변·전체0다. 제품657/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 importer/peer·preexisting/pool/deferred 책임과 원래 target graph 완전성·owner 상실/경쟁/재시작을 검증해 적격 반환 출처를 닫는다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 RM/DMA-BUF exporter 실험 반복·oldGap/Unknown 소급 해제0다.

## v0.666 이력 — RM export 참조·마지막 복제 FD

[설계](../../design/rm-export-reference-lifetime-v0666.md)/[증거](../../evidence/rm-export-reference-lifetime-v0666-2026-10-16.json). 같은 승인 helper/RO host root/current·자기 root2/16KiB/trace60FD와 자기 export2FD다. 외부 FD 전송/recipient·Linux DMA-BUF·GPU 계산/VA/mmap·새 host파일/Pod/RBAC/mount/OS/제품/DB 변경0이다. 연속·비연속 두 순차 자기 메모리에서 root2·일반 FD 종료 뒤에도 export FD/복제본이 page1/DMA1을 유지했고, 마지막 복제본 close 뒤 같은 page free1/unmap1을 확인했다(오류/누락0·각 trace60FD/export2FD 정리). Linux DMA-BUF/전체 target 반환·정산 권위는 false다. 실제 overlay 뒤 최종 소스는 마지막 관측 오류 거절 한 줄만 추가했고 해당 오류 주입은 LOCAL로 검증했다. 원래 OS Incomplete·32 bytecode·중앙 경로를 보존한다. 관련28파일 **1636 수집/1636 실행/1636 통과·신규98**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1651 전후SHA 일치/기존1647 불변·전체0다. 제품657/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 Linux DMA-BUF/exporter-peer·preexisting/pool/deferred 책임과 원래 target graph 완전성·owner 상실/경쟁/재시작을 확인해 적격 반환 출처를 닫는다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 RM export 실험을 반복하거나 oldGap/Unknown을 소급 해제하지 않는다.

## v0.665 이력 — 같은 helper·두 순차 own-memory 실험

[설계](../../design/rm-page-DMA-lifecycle-v0665.md)/[증거](../../evidence/rm-page-DMA-lifecycle-v0665-2026-10-16.json). 현재 UID/boot/권한·Ready4/DB UID·고정 module·normal ftrace6을 확인했다. 각 root2/16KiB NO_MAP/dup1과60 transient FD/16hook을 사용·정리했다. contiguous 차이는 public PHYSICALITY뿐이다. 새 host파일/Pod/RBAC/mount/OS/제품/DB·GPU VA/channel/mmap/연산/export/reset 변경0이다. 원래 OS Incomplete·28 bytecode·중앙 경로 보존·전체 DMA/반환 권위 false다. 관련27파일 **1538 수집/1538 실행/1538 통과·신규191**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1649 전후SHA 일치/기존1641 불변·전체0다. 제품657/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** target의 imported/exported/preexisting/pool/deferred 참조와 exporter 책임을 실패/경쟁/재시작에서 검증하고, 같은 원래 S1/current/end/fence/완전 FD-VMA·실제 user GPU→기존 중앙 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 page/DMA 실험·OS/lock 진단을 반복하거나 부분 ALL/관측만으로 oldGap·Unknown을 소급 해제하지 않는다.

## v0.664 이력 — 같은 승인 helper·공유 페이지 관측

[설계](../../design/rm-shared-system-pages-v0664.md)/[증거](../../evidence/rm-shared-system-pages-v0664-2026-10-16.json). 같은 helper/boot/ROroot/current/Ready4·고정 module와 정상 ftrace2를 대조했다. 자기 root2/16KiB NO_MAP/duplicate1에 page15FD를 더해45FD/12hook을 사용·정리했다. 새 host파일/Pod/RBAC/mount/OS/제품/DB 변경0·GPU VA/channel/mmap/연산/export/reset0다. 실제 shared page1→마지막 참조 뒤 free1·오류/누락0·원래 OS Incomplete 보존이다. 관련25파일 **1347 수집/1347 실행/1347 통과·신규100**·경고3종(8 shard 총17회)·실패/오류/skip0·collection/JUnit exact·source1646 전후SHA 일치/기존1641 불변·전체0다. 제품657/Unknown180·Credit/예약 보존·첫 배포판 미완료다.

다음 **P1-O3/R2:** target의 contiguous/import/export/preexisting/pool/deferred/DMA 지원 경계·같은 원래 signed S1/current/end/fence/완전 FD-VMA를 연결하고 실제 user GPU→기존 중앙 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수를 수용한다. 부분 ALL fallback·host-heap-zero 새 gate·oldGap/Unknown 소급 해제0다.

## v0.663 이력 — 같은 승인 public wrapper·원래 FD 정리

[실제 영향·원문·경계](../../design/rm-rwlock-positive-destruction-v0663.md)/[증거](../../evidence/rm-rwlock-positive-destruction-v0663-2026-10-16.json). 같은 helper/boot/ROroot/현재 권한·자기 child/root/sysmem 범위에서 typed15FD를 더해 일시60FD를 사용/정리했다. 같은 lock2 파괴/OSpending2 exact pointer 일치·주소 비출력·고정 module/tool 원래 FD의 RO binary 대조다. 새 host파일/Pod/RBAC/mount/상주 observer/OS/제품/DB SQL 변경0·제품657/Ready4/Unknown180 보존·관련904 통과/new79·전체0·첫 배포판 미완료다. 자기 lock 진단은 종료하고 실제 user GPU/필수 target 반환·기존 정산/P2/P3/RC로 이어간다.

## v0.662 이력 — 같은 승인 일시 관측·주소 비출력

[실제 영향·원문·경계](../../design/rm-lock-call-provenance-v0662.md)/[증거](../../evidence/rm-lock-call-provenance-v0662-2026-10-16.json). 같은 helper/boot/ROroot/현재 권한·부모15+child30FD·자기 child/root2/sysmem duplicate 범위에 max8 public kernel-helper frame·RO module text/kallsyms 이름 대조만 추가했다. 주소 출력/원문 저장0·actual client RW-lock 생성 경로·자기 정리 완료다. 두 metadata 형식 거절은 BPF/실험 child/GPU 효과0로 분리했다. 새 host파일/Pod/RBAC/mount/상주 observer/OS/제품/DB SQL 변경0·제품657/Ready4/Unknown180 보존·관련825 통과/new80·전체0·첫 배포판 미완료다. 다음 public typed lock 파괴와 inline/누락/경쟁/재시작·같은 user GPU/중앙 비영 정산·P2/P3/RC다.

## v0.661 이력 — 같은 승인 영향·자기 map 읽기 전용 열거

[실제 영향·원문·경계](../../design/rm-os-request-sizes-v0661.md)/[증거](../../evidence/rm-os-request-sizes-v0661-2026-10-16.json). 동일 helper/boot/ROroot/현재 권한에서 부모15+child30FD·자기 CPU child/root2/16KiB sysmem duplicate를 유지하고 원래 자기 map의 공개 요청 크기만 읽기 전용 열거했다. actual40 bytes×2·누락/오류0·원래 child/pidfd/FD 정리 완료·새 host파일/Pod/RBAC/mount/상주 observer/OS/제품/DB SQL 변경0다. 제품657/Ready4/Unknown180·Credit/예약 보존·관련745 통과/new82·전체0·첫 배포판 미완료다. 다음 P1-O3/R2는 실제 자원 귀속/완전성→같은 user GPU/기존 중앙 비영 정산·P2/P3/RC다.

## v0.660 이력 — 동일 승인 helper·원래 child 단회 정리

[실제 영향·원문 위치·경계](../../design/rm-shared-owner-exit-v0660.md)/[증거](../../evidence/rm-shared-owner-exit-v0660-2026-10-16.json). 기존 helper/boot/RO root/현재 권한을 대조하고 일시 부모15+child30 trace FD·자기 CPU child1/root2/16KiB sysmem duplicate만 사용했다. child exit0·원래 pidfd/pipe/trace 정리 완료·종료 전후 pending2 유지·반환 권위 false다. 새 host파일/mount/Pod/RBAC/상주 observer/OS/제품/DB SQL 변경0·제품657/Ready4/Unknown180 보존·관련663 통과/new60·전체0다. Spark OS/driver·노드 복귀는 완료 이력으로 재요청하지 않는다. 다음 P1-O3/R2는 잔여 자원 귀속·완전성→같은 실제 user GPU/중앙 비영 정산·P2/P3/RC·첫 배포판 미완료다.

## v0.659 이력 — 공유 RM 수명·root 종료 뒤 잔여 관측

[계약·실제/로컬 경계](../../design/rm-shared-lifetime-boundary-v0659.md)/[증거](../../evidence/rm-shared-lifetime-boundary-v0659-2026-10-16.json). 기존 root624/UVM 기본 bytecode8개를 보존하고 명시적 RM OS-block 관측·자기 공유 sysmem probe를 구현했다. 정상 자기 FD 등록과 root/FD의 단회 정리를 시험했다. 실제 자기 root1/1 종료 뒤에도 마지막 FD close 후 OS block69/68·pending1이 남아 **Incomplete로 거절**했다(오류/누락0·자기 정리 완료). 잔여1의 GPU/보조 metadata 구분은 미입증이며 새 제품 반환 gate가 아니다. 최종 관련10파일 **686 수집/686 실행/686 통과·신규125**·경고2·실패/오류/skip0·collection/JUnit exact·source1636 전후SHA 일치/기존1630 SHA 불변·전체 회귀0이다. 후속 제품4 Ready/사용자 TLS·Unknown180/예약/Credit 차단 보존·제품source7b63306/image657 유지·실제 user GPU/물리 반환/비영 정산/RC·첫 배포판은 미완료다.

다음 필수 **P1-O3/R2:** 잔여 OS block의 정체와 target shared/export/deferred/DMA 완전성을 검증해 적격 반환 출처를 정한다. 보조 cache로 추정해 제외하거나 all-host-heap-zero를 새 release 조건으로 삼지 않는다. 같은 원래 user grant 전 capture/GPU/S1/raw/archive/headACK/current·독립 end/fence/host FD-VMA→기존 중앙 비영 정산→실제 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수로 이어간다. oldGap/Unknown 소급 해제·ALL 부분 목록 fallback·완료한657 공급 반복0이다.

## v0.658 이력 — runtime657 같은 설치 실제 공급·기동 수용

[계약·실제/로컬 경계](../../design/runtime-candidate-pilot-acceptance-v0658.md)/[증거](../../evidence/runtime-candidate-pilot-acceptance-v0658-2026-10-16.json). 제품 source7b63306/image657을 재빌드 없이 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고, 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import15 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발658은 설치자 allowlist/TEST만 변경한다. 임시 import4/smoke1은 원래 UID 정리 완료·이미지/원문 보존이다. 관련12파일 **423 수집/423 실행/423 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1632 전후SHA 일치/기존1630 SHA 불변·전체 회귀0이다. non-release Secret/PVC/DB UID·SQL001..062/lock/원본/동결·Unknown180/oldGap 유지·새 GPU/물리 반환/비영 정산/ARM 설치/P2 전체/RC 수용은 아니다. 첫 배포판 미완료다.

다음 필수 **P1-O3/R2:** 지원580의 적격 shared/export/deferred/DMA 전체 반환 출처·원래 end/fence/완전 host FD-VMA와 기존 ALL 호환 경계를 닫고, 같은 user grant 전 capture/GPU/S1/raw/archive/headACK/current→기존 중앙 비영 정산을 실제 수용한다. 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수로 이어간다. 완료한657 공급을 반복하거나 ACK/pin/Pod 종료로 과거 Gap·Unknown을 승격·해제하지 않는다.

## v0.657 이력 — offline runtime import closure·새 고정 소스 CPU 후보

[계약·로컬/실제 경계](../../design/release-runtime-import-closure-v0657.md)/[증거](../../evidence/release-runtime-import-closure-v0657-2026-10-16.json). 공식 fresh venv/image 설치 검증에서 실행·관측·복구 핵심 module15개를 실제 import하고 정확한 fresh 경로/원문 SHA를 같은 wheel의 단일 regular member와 대조하도록 구현했다. 누락/의존 오류·외부 shadow·변조/중복/symlink/크기 초과를 거절하며 기존 payload/lock/CLI 검사는 유지한다. 관련7파일 **179 수집/179 실행/179 통과·신규15**·경고2·실패/오류/skip0·collection/JUnit exact·source1632 전후SHA 일치/기존1627 SHA 불변·전체 회귀0이다. source7b63306에서 외부 다운로드 없는 wheel7·새 venv(개발 dependency bridge 명시)·offline AMD 후보657을 만들고 network=none/비특권/RO/no-host-mount에서 payload724·핵심 import15·CLI27/pip check를 수용했다. base/기존 archive 보존·클러스터 import/rollout/GPU/운영DB/35DB 접촉0이다. 실제 ARM·사용자 GPU·반환/정산·P2 동일 설치·RC 수용은 아니다. 제품 마지막 수용 b401f05/image616·SQL/lock/원본/동결/Unknown180/oldGap 유지·첫 배포판 미완료다.

다음 필수 **P1-O3/R2:** 지원580 대상의 shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA의 적격 반환 출처와 기존 ALL 호환 경계를 닫는다. 공식 같은 user grant 전 capture/S1·GPU/raw/archive/headACK/current→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 P2 공식 여정/복구→P3 runbook/RC·고정 source 전수다. 새 offline 후보나 import 성공을 GPU 권위로 승격하거나 oldGap/Unknown을 소급 해제하지 않는다. 이 후보의 target 공급/ARM 설치와 실제 수용은 별도 현재성·영향 검증이 필요하다.

## v0.656 이력 — 공식 예약 전 target 관측 호환성 검사

[계약·실제/로컬 경계](../../design/target-driver-before-reserve-v0656.md)/[증거](../../evidence/target-driver-before-reserve-v0656-2026-10-16.json). 공식 native 준비에서 opt-in target 관측의 읽기 전용 kernel/module 호환 검사를 기존 bootstrap ready·중앙 예약 앞으로 연결했다. 기존 exact context/compiled/loaded 검사와 packet SHA를 재사용하며, 뒤의 NVML ALL 및 원래 capture/Ready/grant 검사는 유지한다. 실제 기존 RO Spark helper에서 v1/v2 module SHA/build-id/srcversion·UVM 버전 일치를 확인했다. GPU FD/BPF/Pod/mount/RBAC/OS/제품/DB 효과0이며 실제 capture·ALL·user GPU/S1/반환/정산 수용은 아니다. 관련9파일 **277 수집/277 실행/277 통과·신규22**·경고2·실패/오류/skip0·collection/JUnit exact·source1631 전후SHA 일치/기존1625 SHA 불변·전체 회귀0이다. 예비94pass·초기 import 실패는 최종과 분리·원문 보존했다. 제품 b401f05/image616·35DB/SQL/lock/원본/동결/Unknown180/oldGap 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원580의 대상 shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA의 적격 반환 출처와 기존 ALL 호환 경계를 닫는다. 공식 같은 user grant 전 capture/S1·GPU/raw/archive/headACK/current→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 P2 공식 여정/복구→P3 runbook/RC·고정 source 전체 회귀다. 호환 metadata·pin·계획 정리·부분 목록을 반환 권위로 승격하거나 oldGap/Unknown을 소급 해제하지 않는다.

## v0.655 이력 — 원래 pin 계획 정리·owner 상실 뒤 새 이벤트 실제 검증

[계약·실제/로컬 경계](../../design/original-pin-planned-retirement-v0655.md)/[증거](../../evidence/original-pin-planned-retirement-v0655-2026-10-16.json). 원래 signed S1의 명시적 관측 종료와 현재 delete/Owned를 요구하는 Known pin 정리 profile을 구현했다(LOCAL). 기존 writer lock/read-only 원문과 no-replace rename을 재사용해 inode 대조·부분/철회/경쟁 보존·기본 read 동작을 유지한다. ACTUAL component는 원래 pin26개 보존→원래 pidfd로 FD owner 종료 확인→그 뒤 새 자기 RM3/빈UVM2 생성·종료의 원래 map counter 3/3/3/3·2/2/2/2, 오류0을 독립 검증했다. Known26 정리·자기 FD close·임시 Pod 원래 UID 정리 후 RO helper에서 original/quarantine52 이름 부재·기존 mount 보존을 확인했다. 실제 user S1/중앙 delete·GPU 계산·deferred/전체 반환·정산 수용은 아니다. 관련6파일 **187 수집/187 실행/187 통과·신규23**·경고 shard별2(총6회/2종)·실패/오류/skip0·collection/JUnit exact·source1629 전후SHA 일치/기존1625 SHA 불변·전체 회귀0이다. 제품 b401f05/image616·35DB/SQL/lock/원본/동결/Unknown180/oldGap 보존·첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 실제 kernel 객체 수명을 공식 user grant 전 capture/S1·동일 GPU 실행·raw/archive/headACK/current에 연결한다. 기존 ALL/first-driver gate와 shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA의 적격 반환→기존 중앙 비영 정산을 수용한다. 이어 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 runbook/RC·고정 source 전체 회귀다. pin 존재/계획된 정리나 새 source로 과거 Gap·Unknown을 승격/해제하지 않는다.

## v0.654 이력 — 새 boot 전용 bpffs 실제 설치·원래 출력 보존

[계약·실제/로컬 경계](../../design/boot-scoped-link-mount-v0654.md)/[증거](../../evidence/boot-scoped-link-mount-v0654-2026-10-16.json). 새 boot에서 과거 전용 bpffs가 소실되고 원래 ext4 경로만 남은 것을 확인했다. 기존 stdlib 설치기에 boot UUID로 고정한 opt-in v3 출력만 추가해 과거 출력·같은 boot의 부분/Unknown 이름을 보존했다. 같은 승인 hostPID/Unconfined/CHROOT·PTRACE·ADMIN/RO host root/RW platform-parent 조합으로 Spark 새 전용 mount1/private child를 실제 설치·새 process check·원래 UID의 임시 Pod/ConfigMap 정리·기존 RO helper readback까지 수용했다. 설치 receiver/check exit0·mount6363/private4965892·과거 경로 불변이며 임시 wrapper 실패는 원문 보존·CREATE/mount 재전송0으로 분리했다. 관련6파일 **181 수집/181 실행/181 통과·신규23**·경고2/실패·오류·skip0·collection/JUnit exact·source1627 전후SHA 일치/기존1624 SHA 불변·전체0이다. 실제 BPF pin/owner 상실 연속성/GPU 반환·정산은 아직 아니다. 제품 b401f05/image616·35DB/SQL/lock/원본/동결/Unknown180/oldGap 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 원래 새 boot receipt를 기존 pin port/builder에 공급하고 알려진 객체·명시적 관측 종료의 정리와 실제 pin→FD owner 상실→**그 뒤 새 RM/빈 UVM 생성·종료** 양성 대조를 검증한다. 같은 boot mount 재설치·옛 receipt 채택·pin 존재/누락0만으로 연속성 승격0이다. 이어 실제 user GPU/기존 중앙 비영 정산·다중노드→같은 설치 P2 공식 여정/복구→P3 runbook/RC·고정 source 전수다.

## v0.653 이력 — 원래 signed S1·현재 권한의 보존 capture 읽기

[계약·CLI·경계](../../design/original-capture-read-recovery-v0653.md)/[증거](../../evidence/original-capture-read-recovery-v0653-2026-10-16.json). 원래 signed bootstrap/S1·독점 writer.lock·read-only DB를 재사용해 보존 receipt를 읽는 공식 Python/CLI를 구현했다(LOCAL). 자격 읽기 전 managed GPU/worker/origin/ref·완전 Pins/Ready를 검사하고 매 kernel I/O 전후 원래 신원과 현재 중앙 Owned 권한을 재검사한다. 키·binary·bundle 재구성/새 observer·source·fact·회계기·pin 삭제0·출력의 연속성/반환/정산/실행 권위 false다. 관련6파일 **212 수집/212 실행/212 통과·신규31**, 경고2·실패/오류/skip0·collection/JUnit exact·source1626 전후SHA 일치/기존1623 SHA 불변·전체0이다. 새 /tmp PG만·35DB/SQL/lock/원본/동결/oldGap/Unknown180 보존이다. ACTUAL은 SSH/cluster RO 사전조회뿐이며 Spark 새boot/7.0-1019/580.178/RKE2 active·Node3 Ready·기존 bpffs를 확인했다. host/RBAC/mount/OS/배포/운영 DB 변경0·제품 b401f05/image616 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 private 목적지/helper/권한·쓰기 영향을 기존 승인과 대조한 뒤 원래 객체 pin·owner 상실 **후 새 RM/빈 UVM 생성·종료**로 수명/연속성을 검증한다. 적격 terminal의 알려진 pin 정리·전향적 독립 복구 fact와 같은 실제 user GPU/기존 중앙 비영 정산→다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수는 남는다.

## v0.652 이력 — 원래 S1 pin 이력·관측 스레드·grant 전 준비 연결

[계약·구현·경계](../../design/target-trace-durable-ready-v0652.md)/[증거](../../evidence/target-trace-durable-ready-v0652-2026-10-16.json). 기존 공식 runtime의 관측 profile+원래 root pin 목적지를 재사용해 Start(pins필수)→PinIntent→완전 Pins→Ready(hash)→기존 attempt/claim/grant/Open을 연결했다(LOCAL). 순수 object 계약을 공유하고 caller의 원래 lock/현재 권한 검사를 fixed actor 작업의 rendezvous로 수행·actor에 callback/journal/권한 잠금을 보내지 않는다. 권한 검사 밖 취소도 caller finally의 명시적 신호로 같은 worker 정리를 기다린다. 부분 pin/append 응답 유실·철회·취소는 같은 원래 이력/Unknown을 보존·재pin/재채택/새 actor·grant 거절이다. 기존 기록 생략 shape·원장/Credit/ALL/end/fence 경계를 유지한다. source1624·관련11파일 **331 수집/331 실행/331 통과·신규41**·경고2/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/기존1614 SHA 불변·전체0다. 실제 pin/owner 상실 연속성·물리 반환/정산 수용은 아니다. 실행 클러스터/노드·실제 GPU/운영 DB 접근·배포0이다. 기존 root pin private directory만 재사용·새 mount/directory/unpin0다. 생존 capture readonly readback과 whole-owner 상실 뒤 원래 bootstrap 소비·물리 수용은 구분한다.

다음 **P1-O3/R2:** 원래 read-only bootstrap/S1 lock·현재 권한으로 보존 receipt 소비/owner 상실 복구와 알려진 적격 terminal 정리를 구현·시험한다. fresh 대상/bpffs/승인 영향 대조 후 실제 pin·원래 FD owner 상실 수명을 검증한다. 동일 실제 user GPU/S1/raw/archive/headACK/current·shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수는 남는다. 제품 b401f05/image616·35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v651 이하는 이력이다.

## v0.651 이력 — 원래 관측 객체 pin 보존·읽기 전용 복구 포트

[계약·구현·경계](../../design/original-trace-pin-custody-v0651.md)/[증거](../../evidence/original-trace-pin-custody-v0651-2026-10-16.json). 기존 private bpffs pin IO를 재사용해 원래 RM/UVM map/program/link22개(v1)/26개(deferred v2)의 닫힌 보존·복구 포트를 구현했다. exact boot/namespace/inode/object·누락0·현재 권한을 I/O 전후 검사하고 map은 readonly로 열어 count만 읽는다. 부분/응답 유실 재시도·재채택/주소 출력/새 observer·source·key·회계기0다. 공식 startup/actor/S1 intent·완전 receipt→Ready/grant 통합과 실제 pin/owner 상실 연속성·GPU 반환/정산은 아직 아니다. LOCAL source1621·관련8파일 **424 수집/424 실행/424 통과·신규69**·경고2/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/기존1618 SHA 불변·전체0이다. 기존 production1개 보정+production/test2개 추가·실제 pin/cluster/DB/GPU 효과0·별도 SSH 환경 RO 확인만 수행했다. 포트는 기존 private bpffs directory만 요구·자동 mount/새 directory/unpin0다. 완전 receipt의 원래 signed S1 provenance는 아직 호출 경로가 제공해야 하며 이 포트만으로 owner 상실 복구를 승인하지 않는다.

다음 **P1-O3/R2:** 원래 S1의 grant 전 pin intent→완전 receipt→Ready와 원래 전용 actor·읽기 전용 복구 소비/알려진 적격 종료 정리를 연결·시험한다. fresh 대상/bpffs/권한·영향 대조 후 실제 pin/owner 상실 수명을 검증한다. 원래 Gap·ALL/end/fence/완전 host FD-VMA를 유지하고 동일 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수로 진행한다. 제품 b401f05/image616·35DB/Unknown180 보존·첫 배포판 미완료·v650 이하는 이력이다.

## v0.650 이력 — 별도 PID target 생성·종료 실제 대조·불필요한 변경 배제

[실제/LOCAL 경계·다음](../../design/target-cross-process-observation-v0650.md)/[증거](../../evidence/target-cross-process-observation-v0650-2026-10-16.json). 기존 승인 helper의 같은10hook/36FD에서 observer/actor와 다른 CPU19 자식 PID가 자기 RM3/빈UVM2를 생성·종료했고, 살아 있을 때 생성3/2·종료0→종료 후3/2 일치·오류/누락0·FD36 정리/child exit0를 확인했다. create의 perf TID 배치를 사용자 BPF selector로 오인한 초기 판단은 kernel 소스/actual로 정정·제품 코드/권한 변경0이다. 실제 user GPU 계산/원래 pilot S1·전체 shared/deferred/DMA 반환/중앙 정산·owner 상실 수용은 아니다. LOCAL source1619·관련5파일 **309 수집/309 실행/309 통과·신규24**·경고2/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/기존1617 SHA 불변·전체0이다. TEST interpreter1개 확장+새 시험1개이며 실제/합성을 합산하지 않는다. 후속 Rancher Ready4·원래DB Ready·Longhorn6에 WS1/Spark RW각1/degraded 유지·배포/DB/Unknown 변경0이다. 신규 host 권한/Pod/RBAC/mount/상주 observer0·같은 원래 helper/자기 일회용 child·own FD만 사용했다. desired3/actual2 degraded는 HA/RPO-RTO 수용이 아니다.

다음 **P1-O3/R2:** 생성 hook 배치의 추측 수정 대신 원래 kernel capture 수명의 내구화·fact commit 전 owner 상실의 적격 독립 반환/복구다. 기존 S1/current·원래 Gap·ALL/end/fence/전체 host FD-VMA를 보존한다. 같은 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current·target shared/export/deferred/DMA→기존 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수는 남는다. 35DB/Unknown180 보존·첫 배포판 미완료·v649 이하는 이력이다.

## v0.649 이력 — owner 상실 뒤 commit된 release 원문만 복구

[계약·구현·복구 입력](../../design/runtime-release-raw-recovery-v0649.md)/[증거](../../evidence/runtime-release-raw-recovery-v0649-2026-10-16.json). 원래 owner 상실 뒤 이미 signed S1에 commit된 deadline/fence/physical fact만 같은 release outbox로 복구한다. 기존 allocation recovery의 read-only bootstrap/S1·writer lock을 공유하고, 자격 읽기 전 원래 source.json·FIRST initializer SHA·등록/session/목적지를 검사한다. 기존 현재 등록·lookup-before-retry·ACK/quarantine과 모든 remote I/O 전후 원래 신원 검사를 재사용한다. 새 fact/time/source/key/owner·물리 권위·회계기0이며 fact 전 owner 상실/Gap의 적격 복구는 미완료다. LOCAL source1618·관련11파일 **429 수집/429 실행/429 통과·신규36**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1615 SHA 불변이다. 새 /tmp PG/API·CLI·경쟁/재시작을 검증했으며 GPU/kernel/end 긍정은 TEST·실제 cluster/host/GPU/제품 배포·실제 DB 접속/새 실제 수용0·전체 프로젝트 수집/실행0이다. 새 복구 CLI는 원래 private config와 설치 당시 보관한 SHA만 받는다. manifest 상실 시 재작성·현재 SHA 재채택·원래 owner 재생성0이다. 새 host/RBAC/권한/민감 데이터 목적지 변경0이다.

다음 **P1-O3/R2:** fact commit 전 owner 상실의 적격 독립 반환/복구, target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA와 같은 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current 수용이다. 기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 offline/TLS/분리 역할/API·CLI·worker/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v648 이하는 이력이다.

## v0.648 이력 — grant 전 capture 시작·준비의 내구 이력

[계약·구현·잔여](../../design/target-driver-durable-capture-v0648.md)/[증거](../../evidence/target-driver-durable-capture-v0648-2026-10-16.json). 기존 member signed S1에 Start(관측 FD 이전)/Ready(원래 probe 준비 이후)를 기록하고 profile·creator/GPUMap/device/cgroup·prefix·zero-miss descriptor를 고정했다. 기존 allocator의 claim/attempt·native grant·Open 전에 같은 살아 있는 capture/현재 probe coverage·전후 현재성을 재검사한다. 첫 raw 전 두 메모리 slot 상실도 signed Start로 검출해 재생성·새 grant·Close·physical 승격을 거절한다. Start/Ready는 연속성/반환 권위가 아니며 whole-owner 적격 복구는 미완료다. 기존 Open/Close 원문 복구·과거 replay shape·v647 종료 순서/ALL/end/fence·중앙 usage/release/원장/Credit을 유지한다. S1 kind2개 확장 외 서버 API/SQL/중앙 release wire·새 key/회계기0다. LOCAL source1616·관련21파일 **666 수집/실행/통과·신규40**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1609 SHA 불변·전체0다. 실제 cluster/host/GPU/제품 배포·실제 DB 접속/새 실제 수용0이다.

다음 **P1-O3/R2:** whole-owner 상실 뒤 원래 Gap을 보존한 적격 독립 반환/복구, target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA와 같은 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current 수용이다. 기존 중앙 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v647 이하는 이력이다.

## v0.647 이력 — 완료 raw를 먼저 보존한 뒤 새 불변 Close

[계약·구현·잔여](../../design/target-driver-prospective-close-v0647.md)/[증거](../../evidence/target-driver-prospective-close-v0647-2026-10-16.json). 기존 producer가 원래 live/명시적 retired end를 재검사하며 완료 nonterminal을 먼저 보존한다. 미완료면 Open·원래 시각·claim·같은 actor/outbox를 유지하고 Close를 기록하지 않는다. 완료 뒤 현재 권한/slot을 재검사해 새 불변 Close→같은 counter의 terminal을 기록한다. 기존 Close/응답 유실은 원문·시각 그대로 복구한다. physical interlock은 완료 raw의 Close 이전/terminal의 이후 순서를 요구하며 early planned end·늦은 완료를 반환 권위로 승격하지 않는다. 기존 ALL/end/fence·중앙 usage/release·원장/Credit/SQL/wire는 유지한다. LOCAL source1615·관련15파일 **473 수집/실행/통과·신규25**(새 파일24+기존 parameter1)·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1609 SHA 불변·전체0다. 실제 cluster/host/GPU/제품 배포·실제 DB 접속/새 실제 수용0이다.

다음 **P1-O3/R2:** grant 이전 durable capture 시작/연속성·전체 owner 상실 복구, target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA 적격 독립 반환이다. 같은 실제 user GPU/S1/raw/archive/headACK/current→기존 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v646 이하는 이력이다.

## v0.646 이력 — 원래 end 후 관측 유지·반환 모순 거절

[계약·구현·잔여](../../design/target-driver-post-end-v0646.md)/[증거](../../evidence/target-driver-post-end-v0646-2026-10-16.json). 기존 issuer의 signed Close/원래 end 검사를 먼저 처리하고 미완료 RM/UVM/deferred 관측은 같은 actor에 유지한다. 기존 live-end 또는 명시적 retired-end로 종료 후 현재성을 검사하며 path 부재 fallback/재채택0다. controller lock은 원래 metadata→journal로 맞추고 fork는 lock 전에 거절한다. 기존 physical 경로는 관측의 pending/failed/논리 end만 있음/slot 유실 및 signed 이력과 두 slot 동시 유실을 거절한다. 동일 완료 raw가 Close 이전에 있어야 하며 늦은 완료를 이전 반환시각으로 소급하지 않는다. 이는 deny-only 검사이며 ALL/end/fence·중앙 회계 조건을 대체하지 않는다. LOCAL source1614·관련13파일 **407 수집/실행/통과·신규29**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1608 SHA 불변·전체0다. 실제 cluster/GPU/DB 접속·제품 배포0·과거 actual 재합산0다.

다음 **P1-O3/R2:** 완료 관측과 원래 불변 allocation end 시각의 전향적 연결·grant 이전 durable capture 시작/연속성·전체 owner 상실 복구와 target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA 적격 독립 반환이다. 관측 raw 첫 commit 전 전체 metadata 유실까지 해결했다고 주장하지 않는다. 같은 실제 user GPU/S1/raw/archive/headACK/current→기존 비영 정산/다중노드·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v645 이하는 이력이다.

## v0.645 이력 — 같은 helper 10hooks/36FD·OS/노드 복귀 반복 대기0

[계약·구현·경계](../../design/target-uvm-deferred-lifecycle-v0645.md)/[증거](../../evidence/target-uvm-deferred-lifecycle-v0645-2026-10-16.json). actual helper RM3/UVM2·retired2·deferred0·10hook 누락0·metadata pool2/조회16/36FD 정리다. 실제 deferred 분기/사용자 GPU/원래 pilot S1/전체 shared·export·DMA 반환/중앙 정산 수용은 아니다. 같은 Spark boot/kernel7.0-1019/580.178·기존 root/hostPID·RO helper 자기 cgroup·다른 thread/CPU19만 사용했다. 신규 CAP/RBAC/Pod/mount/host 파일/상주 observer/OS/제품/DB/power·GPU 계산 변경0·후속 Rancher4/원래DB Ready/volume6 양 node RW각1·desired3 degraded 유지다. actual7모듈 SHA는 최신 source와 일치하며 original producer terminal 보정은 별도 LOCAL이다. OS/firmware 재부팅·노드 복귀는 이미 수용된 이력으로 같은 명령을 재요청하지 않는다. 최종 source1613·관련21파일 **1022 수집/실행/통과·net 신규99**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치·이전1600 SHA 불변·전체0다.

다음 **P1-O3/R2:** 지원 target shared/export/deferred/DMA 완전성·원래 end/fence/완전 host FD-VMA의 적격 독립 반환과 동일 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current 수용이다. 기존580 ALL/first-driver gate를 생략하지 않는다. 이어 기존 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 첫 배포판 미완료·35DB/Unknown180/oldGap 보존·v644 이하는 이력이다.

## v0.644 이력 — 원래 trace thread 실제 검증·배포/DB 불변

[영향·잔여](../../design/target-driver-official-startup-v0644.md)/[증거](../../evidence/target-driver-official-startup-v0644-2026-10-16.json). 같은 Spark boot/kernel7.0-1019/580.178/기존 root·hostPID·RO helper 자기 cgroup에서 전용 thread/8hook/30FD·RM3/빈UVM2·다른 thread/CPU19·metadata pool2/조회16·누락0·join/FD EBADF를 수용했다. 이전 성공 payload와 최신 close-uncertainty 보정 payload는 분리·intent에 실제 빈 VA 효과를 명시했다. 신규 CAP/RBAC/Pod/mount/host 파일/OS/제품/DB/다른 client/GPU 계산 변경0·후속 Rancher4/원래DB Ready/volume6 양 node RW각1·desired3 degraded 유지다. 같은 intent 재전송·dead actor 채택/Unknown180·oldGap 해제0·35DB/SQL/lock/원본/동결/native/서명/dump 보존이다. 다음 공식 opt-in의 같은 실제 user GPU/S1·적격 독립 반환→P1/같은P2/P3/RC·v643 이하는 이력이다.

## v0.643 이력 — 같은 helper 다중 RM/UVM 진단·기존 상태 보존

[실제 영향·잔여](../../design/target-driver-lifecycle-s1-v0643.md)/[증거](../../evidence/target-driver-lifecycle-s1-v0643-2026-10-16.json). 같은 Spark boot/kernel7.0-1019/580.178·기존 root/hostPID/RO helper 자기 cgroup에서 RM root3/빈 UVM2를 생성·다른 thread/CPU19 종료·여덟 hook 누락0/30FD 정리를 확인했다. 신규 CAP/RBAC/Pod/mount/host 파일/상주 observer/OS/제품/DB 변경0·GPU 등록/mmap/채널/메모리/계산/reset/다른 client 종료0다. inherited root-only intent label은 실제 mixed 효과의 근거로 쓰지 않고 보존·실행SHA/RM3/UVM2로 정정한다. 후속 Rancher4/원래DB Ready/volume6 양 node RW각1·desired3 degraded 유지다. same intent 재전송/trace 재채택0·35DB/SQL/lock/원본/동결/native/서명/dump·oldGap/Unknown180 보존이다. 다음 공식 original startup의 grant 전 관측·실제 user/GPU/S1·shared/deferred/DMA 적격 반환→P1/같은P2/P3/RC이며 OS/재부팅 확인 반복 대기가 아니다. v642 이하는 이력이다.

## v0.642 이력 — 같은 승인 helper·RM root 단회 진단 후 보존

[실제 영향·다음](../../design/rm-root-class-lifecycle-v0642.md)/[증거](../../evidence/rm-root-class-lifecycle-v0642-2026-10-16.json). 같은 Spark boot/kernel7.0-1019/580.178에서 root1개 생성·다른 thread/CPU19 close·정확한 block free/누락0와 UVM actual 회귀를 수용했다. 기존 root/hostPID/RO helper·자기14FD만·새 CAP/RBAC/Pod/mount/host 파일/상주 observer·OS/제품/DB 변경0이다. 후속 Rancher4/원래DB Pod Ready/volume6 양 node RW각1·목표3의 degraded 유지다. trace/actor는 종료됐으며 재채택/같은 intent 재전송하지 않는다. local timeout/FD close만으로 반환하지 않고 oldGap/Unknown180을 보존한다. 다음 원래 실행 전체 RM/UVM target·shared/export/지연 정리·S1/kernel/FD-VMA 연결→actual P1/같은P2/P3/RC이며 추가 OS 교체 대기가 아니다. v641 이하는 이력이다.

## v0.641 현재 — 정확한 UVM 객체·다른 CPU/thread 파괴 실제 성공·관련552pass

[구현·실제/로컬 구분·다음](../../design/uvm-object-lifecycle-v0641.md)/[증거](../../evidence/uvm-object-lifecycle-v0641-2026-10-16.json). 공개 ABI의 성공한 create output으로 자기 새 UVM 객체만 선택하고 다른 thread의 정확한 destroy 진입·복귀를 연결했다. 최종 같은 소스 actual은 빈 VA1개·create1/1/destroy1/1·CPU0 anchor/CPU19 close·오류0·네 hook의 kernel/BPF missed0·own FD 정리다. 초기 per-CPU 중복 BPF19오류는 거절·별도 보존 후 함수당 단일 global event/link로 보정했다. 새 source/key/회계기·notrace 우회는 없다.

최종8파일 **552 수집/실행/통과·신규78**, collection/JUnit exact·source1601/기존1599 SHA 불변·전체 회귀0다. 원래 thread/boot/namespace/driver/current·device·CPU/link 신원과 누락을 검사하고 start 중단/늦은 worker·timeout에도 같은 FD를 재차 닫지 않는다. 실제 ARM/로컬 공개 UAPI assertion13개씩은 pytest 수에 더하지 않는다. 기존 helper 승인 범위·자기 일회용 thread affinity만 사용·신규 CAP/RBAC/host 파일/배포/DB·Unknown/원장 변경0이며 Rancher4/원래 DB Pod Ready/volume6 양 node RW각1·degraded 유지다.

**아직 실제 사용자 GPU·RM 전체 반환·kernel deferred 분기·original S1/중앙 정산 수용은 아니다.** 다음 P1-O3/R2는 이 UVM 관측의 original owner/target·기존 S1 연결과 지원 OS allocation/free/worker 경계의 RM root/전체 자원·지연 정리 증거를 닫고 현재성·실패/경쟁/재시작을 검증하는 것이다. 기존 kernel/pidfd/cgroup·전체 host FD/VMA 결합→실제 P1 GPU/기존 비영 정산·다중 노드→같은 P2/P3/RC·고정 source 전수다. UVM 하나/control/wrapper return을 전체 반환으로 승격하거나 oldGap/Unknown180을 소급 해제하지 않는다. 첫 배포판 미완료다.

## v0.640 이력 — 실제 kernel control·NVIDIA notrace 거절·관련474pass

[구현·실제 반례·다음](../../design/rm-cleanup-probe-policy-v0640.md)/[증거](../../evidence/rm-cleanup-probe-policy-v0640-2026-10-16.json). 자기 main thread·고정 함수의 bounded BPF/perf callback 진단과 부분 실패/권한 상실 시 own FD 정리를 구현했다. 최신 소스 실제 kernel control은 진입1/복귀1/depth0/error0·정리 성공이다. 그러나 **NVIDIA destructor 수용은 아니다**. core 함수는 현재 notrace 보호/ftrace 비노출로 EINVAL이며 kernel/wrapper 대조군 생성은 성공했다. 보호 설정/주소·offset 우회 없이 현재 config SHA·whitelist 사전검사로 GPU FD/root 생성 전에 거절한다.

최종7파일 **474 수집/실행/통과·신규85**, collection/JUnit exact·source1599/기존1597 SHA 불변·전체 회귀0다. 기존 승인 helper/권한만 사용·새 CAP/RBAC/host 파일/제품 배포·DB/Unknown/원장 변경0이다. 후속 Rancher4/원래 DB Pod Ready/volume6 양 node RW각1 유지·desired3/actual2 degraded는 남는다. 직전 답변의 OS 재확인 요청과 달리 새boot/스케줄링 복구는 이미 수용된 이력이다.

다음 **P1-O3/R2:** 보호된 core probe 재시도/추가 OS 교체를 반복하지 않고 지원 OS allocator/worker·UVM 경계와 원래 target RM root/지연 정리의 전향적 연결을 정확한 source/ABI·실제 관측으로 검증한다. 기존 kernel/pidfd/cgroup·전체 host FD/VMA와 결합하는 적격 독립 반환/실패·경쟁·재시작→실제 P1 GPU/기존 비영 정산·다중 노드→같은 P2/P3/RC·고정 source 전수다. control/wrapper return·FD 누락을 물리 반환으로 승격하거나 oldGap/Unknown180을 소급 해제하지 않는다. 첫 배포판 미완료다.

## v0.637 이력 — 단회 스케줄링 원복·양 노드 RW 복구·관련93pass

[계약·실제 복구·잔여](../../design/spark-scheduling-storage-recovery-v0637.md)/[증거](../../evidence/spark-scheduling-storage-recovery-v0637-2026-10-16.json). 기존 승인 Spark 유지보수에서 새boot/Ready·현재 권한·대기/active GPU0·원래 spec을 재검사하고 server dry-run/불변 intent/UID·RV·boot·old-value CAS로 unschedulable만 true→false 원복했다. controller의 instance-manager running→WO→**volume6 모두 WS1/Spark RW각1 복구·후속 GET 유지**를 확인했다. 목표3/실제2로 degraded는 기존대로 남으며 HA/RPO-RTO 수용은 아니다. Longhorn 설정/수동 replica/DB/회계/Unknown 변경0이다.

false 생략·표준 taint timeAdded 처리를 순수 저장소 계약으로 추가·기존 custom taint/spec/Ready/신원/현재성·no-resend 유지다. 관련3파일 **93 수집/실행/통과·신규32**, collection/JUnit exact·source1591/기존1589 SHA 불변·전체0·35DB 보존이다. actual retained patch/응답/GET 대조는 추가 PATCH0이며 새CLI 실행/물리 권위가 아니다. 다음 P1-O3/R2는580 ALL 호환 관측/적격 독립 recovery 계약·구현·시험과 새boot 전향적 신원 검증→실제P1 GPU/기존 비영 정산/다중노드→동일P2/P3/RC·전수다. 첫 배포판 미완료·oldGap/Unknown180 보존이다.

## v0.636 이력 — 새boot/firmware3 성공·저장소 복제/ALL 잔여

[실제 진단·다음 티켓](../../design/spark-new-boot-acceptance-v0636.md)/[증거](../../evidence/spark-new-boot-acceptance-v0636-2026-10-15.json). 같은 Spark UID/새boot740756ad·kernel7.0-1019/driver580.178/RKE2 active·fwupd 현재버전/이력 EC/SoC/USB-C PD 목표3개 일치·Success/error없음을 확인했다. Rancher Ready4/원래 WS1 관리 UID·DB UID/Ready·양 nodeReady다. OS/firmware 재부팅 확인은 완료지만 첫 배포판/GPU 수용은 아니다.

**현재 Longhorn6은 WS1 RW각1/단일 copy·degraded이며 Spark replica CR0이다.** Longhorn node/disk Ready이나 cordon으로 instance-manager가 Unschedulable/error임을 확인·자동 uncordon/설정변경0이다. 새boot NVML 비특권 uid1000 조회는 mode0/1/2 성공·ALL3/invalid4 오류2로 ALL 미해결·부분합성/반환권위0이다. 다음 P1-O3/R2는 저장소 복제 복구/현재성·GPU 위험격리/스케줄링 원복 범위 확인과580 관측/적격독립 recovery 계약·시험→실제P1 GPU/기존 비영 정산/다중노드→동일P2/P3/RC·전수다. source1589/35DB/Unknown 보존·이번 agent RO only·새pytest 수집/실행/통과0/0/0·전체0다.

## v0.635 이력 — refresh no-op 해석 정정·실제 firmware3 대상 확인

[원인·실제 후보·다음 명령](../../design/spark-firmware-target-review-v0635.md)/[증거](../../evidence/spark-firmware-target-review-v0635-2026-10-15.json). metadata 최신 안내는 firmware 최신이 아니다. fwupd2.0.20의 refresh NOTHING_TO_DO/nonzero로 이전 안내의 && 뒤 조회가 건너뛰어진다. 별도 GET/JSON exit0에서 EC→0x03000508·SoC→0x02009b0b·USB-C PD→0x00000516, stable LVFS/trusted metadata·signed-payload/require-ac/needs-reboot를 확인했다. CAB 검증/실제 설치·새boot 완료는 아니다. v634 cached 업데이트 없음은 당시 이력이며 새 cluster/DB 수용 주장은 없다.

다음 기존 승인 범위의 사용자 `sudo fwupdmgr upgrade`→정상 완료 후 reboot→새boot 장치 적용/API/ABI/ALL/runtime·현재 관리/storage/독립 recovery다. 전원 유지·강제/검사우회/자동 -y0·보고 업로드N·actual 결과 미입력이다. 이어 실제P1 GPU/기존 중앙 비영 정산/다중노드→동일P2/P3/RC·전수·첫 배포판 미완료다. source1589/35DB/Unknown 보존·agent firmware/OS/cluster/회계 변경0·새pytest 수집/실행/통과0/0/0·전체0다.

## v0.634 이력 — OS 7.6 설치 확인·firmware 조회/재부팅 다음

[실제 결과·다음 명령](../../design/spark-os-install-acceptance-v0634.md)/[증거](../../evidence/spark-os-install-acceptance-v0634-2026-10-15.json). 실제 Spark OS7.6/driver580.178/kernel7.0-1019 패키지5개 ii·dpkg audit/의존 점검 exit0·APT/DPKG 부재·새 kernel/initrd·RKE2 active다. 현재 실행 kernel6.11/기존 boot·reboot-required는 재부팅 전 상태다. Rancher Ready4/원래 WS1 관리 UID·DB UID/Ready·Spark cordon 유지·현재 engine6에 양 노드 RW각1·volume6 degraded다. 중단 중 WS1 단일 copy 위험은 남는다.

cached firmware 조회는 업데이트 없음/exit2지만 fresh metadata 수용은 아니다. 다음 사용자 `sudo fwupdmgr refresh && fwupdmgr get-updates`→성공 후 업데이트 없음이면 별도 reboot·있으면 대상 검토 후 공식 적용이다. 이후 **P1-O3/R2** 새boot current/API/ABI/ALL/runtime·관리/storage·적격 독립 recovery→실제P1 GPU/기존 중앙 비영 정산/다중노드→같은P2/P3/RC·전수다. 실제 firmware/reboot·GPU/회계 수용0·자동 uncordon/Unknown 해제0·source1589/SQL/lock/원본/동결/native/서명/35DB 보존·새pytest 수집/실행/통과0/0/0·전체0·첫 배포판 미완료다.

## v0.633 이력 — root repack2 보존·Spark cordon/원복 상태 기록

[실제 결과·설치 명령](../../design/spark-factory-repack-acceptance-v0633.md)/[증거](../../evidence/spark-factory-repack-acceptance-v0633-2026-10-15.json). 사용자 root의 factory +1000/arm64 deb2에서 원래 모듈/문서9개 전체 bytes/SHA/mode/uid/gid·control 전체·원래 dir/root0755를 확인했다. usr-merge 경고는 diversion 표시 줄이며 모듈 누락0다. 최초 dpkg-deb temp 생성은 기존 RO에서 거절·공개 deb2만 새 개발host /tmp로 복사해 검사·RO 우회/키·사용자데이터 반출0이다. 로컬 repack은 vendor 서명/실제 boot 원복이 아니다.

캐시793 full SHA 재검증·WS1 CA/SNI TLS2/cluster UID·Rancher Ready4/원래 WS1 UID·DB UID/Ready·engine6에 양 노드 RW각1을 확인했다. **승인된 Spark 유지보수의 UID/RV CAS·dry-run·단회 intent로 Spark만 cordon(false→true)**·eviction/drain/worker/Longhorn 설정/다른 노드 변경0·자동 uncordon0다. 일반 admission preflight 완화·GPU fence/반환/Unknown180 해제0다. 다음은 SSH/tmux 안에서 GUI stop 성공 후 `sudo apt-get --no-download dist-upgrade`의 사용자 실제 결과이며 아직 설치/GUI/firmware/reboot0이다. 이후 새boot API·ABI·ALL/runtime/독립 recovery→실제P1 GPU/기존 정산/다중노드→같은P2/P3/RC·전수다. source1589/SQL/lock/원본/동결/native/서명/35DB 보존·새pytest 수집/실행/통과0/0/0·전체0·첫 배포판 미완료다.

## v0.632 이력 — 다운로드 종료·현재 factory +1000 원복 준비

[실제 검증·다음 블록](../../design/spark-package-cache-acceptance-v0632.md)/[증거](../../evidence/spark-package-cache-acceptance-v0632-2026-10-15.json). 사용자 download-only 완료·APT/DPKG 종료를 확인하고 같은 Spark에서 현재 후보793개와 캐시793개/3,578,330,246 bytes의 전체 Size/SHA256을 대조했다. 메모리 APT 표시만·commit/install0·pytest793pass로 세지 않는다. no-download 모의745/48/2/6·실제580.95/6.11/OS7.2.3·기존 boot 유지다. 앞선 cache lock은 작업 종료로 해소·삭제/kill/autoremove0다.

다음 P1-O3/R2는 삭제 예정 factory +1000 모듈2개를 원래 설치 상태의 deb로 보관·검증하는 것이다. 공식 dpkg-repack=1.52의 모의는0갱신/1신규/0제거·의존 추가0이며 승인된 root 터미널용 단일 블록을 제공·실행 결과 미입력이다. 로컬 repack을 vendor 서명/실제 boot 원복으로 승격하지 않는다. 이어 원문key/quarantine·현재 degraded storage/관리→공식 설치/새boot API·ABI·ALL/runtime/독립 recovery→실제P1 GPU/기존 비영 정산/다중노드→같은P2/P3/RC·전수다. source1589/SQL/lock/원본/동결/native/서명/35DB/Unknown 보존·새pytest 수집/실행/통과0/0/0·전체0·첫 배포판 미완료다.

## v0.631 이력 — 공개 키 실제 복구·degraded storage 유지

[실제 결과·다음 명령](../../design/spark-workbench-key-acceptance-v0631.md)/[증거](../../evidence/spark-workbench-key-acceptance-v0631-2026-10-15.json). 사용자 sudo의 공개 키 교체/strict apt update가 오류 없이 완료됐고 agent도 같은 boot의 새 키/원래 백업 SHA·미변경580.95/6.11을 확인했다. cp 호환성 경고는 실패가 아니다. 새 모의745갱신/48신규/2제거/6보류·Rancher Ready4/원래 WS1 UID 유지·Longhorn6은 모두WS1 attached/degraded/양 노드 running replica각6·Spark47/Running42다. 키 복구 대기는 해소됐으나 OS/GPU/회계 변경0이다.

다음 사용자 명령은 `sudo apt-get --download-only dist-upgrade` 한 줄이며 **파일 다운로드만·실제 결과 미입력**이다. 설치/firmware/reboot와 구별한다. 이어 P1-O3/R2 실제 원복/원문key/quarantine·현재 관리/저장소→승인된 공식 유지보수/새boot API·ABI·ALL/runtime/독립 recovery→실제 P1 GPU/기존 비영 정산/다중노드→같은P2/P3/RC·전수다. source1589/직전private29/과거100/기존dump SHA 보존·새pytest 수집/실행/통과0/0/0·전체0·35DB 불변·Unknown180 해제0·첫 배포판 미완료다.

## v0.630 이력 — Workbench 키만 좁게 복구·새 kernel 계획 구분

[복구 블록·범위](../../design/spark-workbench-key-recovery-v0630.md)/[증거](../../evidence/spark-workbench-key-recovery-v0630-2026-10-15.json). Spark NTP yes/같은 boot·Workbench 만료 공개 키 및 Signed-By를 확인했다. 공식 동일 전체 지문의 갱신 키로 실제 InRelease 서명 통과·단일 공개 키 백업/교체/strict update 절차를 사용자 터미널에 제공·실제 결과 대기다. 제품 private key 회전/반출·root 자격 요청/RO mount 우회·서명검증해제0다.

전체 모의745갱신/48신규/2제거/6보류·OS7.6/580.178/7.0-1019와 factory6.11 module 제거/runtime 영향이 최신이다. 기존dump SHA는 보존 확인했으나 새 RPO/실제 factory boot 원복은 아니다. v629 degraded volume6을 정상으로 가정하지 않는다. 다음 키 복구→원문key/quarantine·실제 원복/현재 관리·storage→공식 유지보수/새boot 검증→실제P1/기존 정산→같은P2/P3/RC·전수다. 실제 install/firmware/reboot/GPU/DB 변경0·pytest/전수0·보존35DB 불변·첫 배포판 미완료다.

## v0.629 이력 — 사용자 root 운영 가능·공식 Spark 업데이트 우선

[실제·방법](../../design/spark-official-update-compatibility-v0629.md)/[증거](../../evidence/spark-official-update-compatibility-v0629-2026-10-14.json). 사용자가root/6.11/GB10/580.95를 직접 확인·관리자 명령을 대신 실행한다. agent SSH의sudo cache 공유나 자격/NOPASSWD 요구·기존RO helper remount는 하지 않는다. 현재DGX OS7.2.3/GUIactive·driver/library580일치·ARMABI일치이며 official문서는OS7.5/driver580.159/kernel6.17·Dashboard우선/CLI대안이다. generic610 강제 교체안은 과거 준비 이력으로 보존한다.

latest metadata 갱신/모의계획은 사용자root 요청·실제설치/firmware/reboot0다. cached계획은현재factorymodule제거·570 Inst/2 Remv/570 Conf이고 기존 backup만으로 실제 root/boot 원복 수용을 주장하지 않는다. 다음 원문key/quarantine·실제factory원복·현재Rancher/Longhorn/현장복구를 갖춘 공식 유지보수 → 새boot/source 현재성·API/ABI/ALL/runtime 재검증 → 실제P1/기존 비영정산 → 같은P2/P3/RC·전수다. Unknown180/예약·DB/PVC/원문키/과거서명·35DB 보존·첫 배포판 미완료다.

## v0.628 이력 — S1 원문 보존·종료 metadata 보정/실제 root 미확보

[보정·영향](../../design/native-closure-prepared-journal-v0628.md)/[증거](../../evidence/native-closure-prepared-journal-v0628-2026-10-13.json). 이미 준비한 S1의 정상 terminal은 준비true/무효과false이며 FD 종료/미시작을 과거 journal 부재로 바꾸지 않는다. local 실제 원문 hash·재시작 거절/pipe·packet/current 회귀159pass/new5·전체0다. 실제 제품616/source b401f05/TLS/Ready4/Unknown180/DB/PVC/Secret 유지·보정 native 미공급·키/epoch/OS/GPU/회계 변경0이다.

현재 Spark 같은 boot/SSH 접속은 가능하지만 sudo password 요구가 지속된다. root 운영 경로 입력이 필요하며 기존 RO helper를 remount/우회하지 않는다. OS 유지보수 승인 재요청0·SSH 불가 부팅 실패 시 사용자 현장 복구 대응 유지다. 다음 원문key/실제 factory 원복·허용 root 경로 → 검토된 actual maintenance/ALL/native/독립 recovery → 실제 P1 GPU/기존 비영 정산 → 같은 P2/P3/RC·전수다. 이미 보관된 private DB dump/원복 archives·과거 Unknown/서명 이력 보존·첫 배포판 미완료다.

## v0.627 이력 — 실제 DB private 백업·로컬 격리 복원 완료

[실제·잔여](../../design/pilot-maintenance-database-restore-v0627.md)/[증거](../../evidence/pilot-maintenance-database-restore-v0627-2026-10-13.json). exact 승인·현재 v580 DB Pod UID/권한 확인 후 readonly dump를 `/tmp/gp625.27xsvzI5/maintenance-database.dump`(부모0700/파일0600)에 보존했다. 원문/자격/덤프 출력·커밋0다. 임시 사본은 장기 백업 SLA가 아니다. 새 `/tmp` PG만 복원·schema062/회계 감사/Unknown180·blocker3 유지·종료/정리·기존 DB/worker/35DB·GPU/host 변경0이다.

운영 ACL/역할·공동 원문/key snapshot·RPO/RTO·정상 재개는 미수용이다. 다음 P1-O3 원문/key 보존·quarantine/허용 root 실행·실제 factory 원복 → 검토된 actual build/load/필요 boot·same-node ALL/native/독립 recovery → P1 GPU/기존 비영 정산 → 같은 P2/P3/RC·전수다. 기존 helper RO mount remount/우회0·SSH 불가 부팅 실패 시 사용자의 현장 복구 대응을 요청한다. 완료한 DB 백업/로컬 복원 반복·Unknown 해제0·첫 배포판 미완료다.

## v0.626 이력 — 설치후보27 private local 준비·DB목적지 승인 대기

[현재준비·실행경계](../../design/spark-target-package-cohort-v0626.md)/[증거](../../evidence/spark-target-package-cohort-v0626-2026-10-13.json). 원복20/factory모듈 원본을 유지하고,610/6.17 새headers/common 포함exactcohort27/596MB를 기존trusted public-key signed fresh/cached index와 bytes/SHA/deb로 검증했다. 개발host private/tmp에만 보관·nodecopy/hostapt/GUI/restart/build/boot/GPU0·DB/35DB/Unknown180 보존이다. cachedUbuntu2026-05 cohort/olderBaseOS26.02는 최신보안·실제root원복/권한 증거가 아니다.

현재v580민감DB의 exact새local `/tmp/gp625.27xsvzI5/maintenance-database.dump` 반출/격리restore는 승인답변없음·기존자동검토거절보존·backup접속/dump/우회0다. 공개software 준비를 이권한으로 사용하지 않고 같은질문을 재전송하지 않았다. 다음 해당승인/DB·원문/keybackup/quarantine·factoryroot원복/허용root운영→exactcohort actualmaintenance/current ALL/native/독립recovery→same P1/P2/P3/RC·전수·첫배포판 미완료다.

## v0.625 이력 — 서명 검증 원복20·factory 모듈 원문·민감목적지 경계

[원복 준비·잔여](../../design/spark-signed-rollback-preparation-v0625.md)/[증거](../../evidence/spark-signed-rollback-preparation-v0625-2026-10-13.json). 기존 local trusted Ubuntu keyring→VALIDSIG InRelease2→arm64 index→원래driver14/kernel/header/common6 exactdeb20의 signature/hash chain을 확인했다. factory +1000 module2는 Ubuntu +4와 별도며 원본module/doc9/dpkgmetadata tar/allSHA·local bytes/mode replay9로 보존·vendor signeddeb/root/dpkg/실제boot 원복 아님이다. oldarchive/서명자료·nodeboot/제품/Rancher4/DB/PVC/Unknown180/35DB 유지다.

현재v580 민감DB를 개발host 신규 `/tmp/gp625.27xsvzI5/maintenance-database.dump`로 반출/격리restore하는 단계는 자동검토가 exact payload/목적지 승인 부족으로 실행 전에 거절했다. 구체0700/0600·비출력/비커밋·원본DB/35DB/worker/Unknown 불변 조건으로 사용자에게 요청·아직 답변없음·DB접속/dump/restore0·다른transport/helper로 우회0다. 독립 local복구17pass/freshPG 정리다. 다음 허용된 민감backup·quarantine/root원복/coherentdriver/kernel/headers/DKMS·유지보수→same-node actual P1→same P2/P3/RC·전수다.

## v0.624 이력 — 실제 WS1 Rancher 준비·SSH/현장 원복 대응 확인

[유지보수 실제/다음](../../design/spark-maintenance-management-acceptance-v0624.md)/[증거](../../evidence/spark-maintenance-management-acceptance-v0624-2026-10-13.json). 승인된 같은 Rancher UID/RV·replicas3→4로 새WS1 Pod Ready/endpoint·TLS2/2/exact backend2/2를 수용했다. 기존3/template/Secret/RBAC/WS2 cordon 보존·Spark 실제 장애중 접속 수용은 아직 아니다. SSH config workstation3/jinwon으로 current Spark boot/uid1000 확인·비대화형 sudo password 요구이며 사용자가 부팅 실패로SSH 불가하면 현장 처리한다고 확인했다. 새 유지보수 승인을 재질의하지 않는다.

Longhorn volume6 모두WS1 attached/degraded·replica WS1 6/Spark6/미배치5이므로 원래580/kernel/module·서명 archive와 DB/원문 실제 백업·복구/replica current를 확보하기 전 Spark disruption으로 넘어가지 않는다. 공식 build/Snapshot에서 받은 partial은 반환/원복 성공 자료가 아니다. 원본35DB·SQL/lock·Unknown180/DB/PVC/source/key/epoch/원문 보존·GUI/OS/driver/reboot/GPU0다. 향후 새boot current는 미래실행에만 적용·다음은 유지보수완결→same-node P1→same P2/P3/RC다.

## v0.623 이력 — Spark 유지보수 전 관리 접속과 실제 원복 artifact

[계획](../../design/spark-maintenance-recovery-plan-v0623.md)/[증거](../../evidence/spark-maintenance-recovery-plan-v0623-2026-10-13.json). Rancher3/PDB0 모두Spark·WS2 cordon/NoSchedule·WS1 nonbinding 후보/server cache 미확인·Spark6.11 kernel/initrd hash/modules/headers 존재·driver/kernel deb cache0다. current files는 boot/패키지 원복 수용이 아니다. 승인된 GUI/driver610/kernel6.17/restart 창 전에 정확한580 archive·boot/console 경로와 Spark 외 실제 Rancher Ready/TLS를 확보해야 한다. WS2 자동uncordon/광역자격 암묵발급·oldboot receipt 재사용·Unknown 해제0다. 이번 sourceunchanged·pytest/DB0·actual 적용0·첫 배포판 미완료다.

## v0.594 현재 — 실제 RO pre-reserve 거절·원래 설치 유지

[현재 재개 범위](../../design/user-serving-catalog-pre-reservation-v0594.md)/[검증](../../evidence/user-serving-catalog-pre-reservation-v0594-2026-10-12.json). same v580/API586/source25ea/ARM588/a762/source8r2/595SHA/Ready13·policy2/Draft1/placement1 유지다. 기존 token/TLS·원래 API UID의 GET-only interface로 current helper source만 메모리 대조해503·예약0을 확인·새 issuer/token/RBAC 요청/host/GPU/SQL/35DB 접촉0이다. prepared catalog plan은 특정 승인 전 execute하지 않는다. local178 통과/전체17,006 수집만·초기 TEST query 누락/format drift 자료/원문·SQL/lock/원본/frozen/native/서명은 보존한다. 승인 후 동일 설치/원래 plan/current 권한·UID→original custody·actual member/observer를 재개하며 완료 metadata/공급을 반복하지 않는다.

## v0.593 이력 — 같은 설치의 실제 metadata·자격/전송 실패 보존

[현재 환경·정확한 재개](../../design/official-user-serving-foundation-v0593.md)/[검증](../../evidence/official-user-serving-foundation-v0593-2026-10-12.json). same v580/API586/source25ea·ARM588/a762/source8r2/Ready13·원래595SHA 유지, policy2/Draft1/placement1은 게시 완료다. 긴 exec URI414·기존1h token 만료401·profile revision1 거절409·actual catalog GET20=403을 보존했다. 시험키 갱신은 원본 official renderer 생성/SHA/0600 근거를 읽기 전용 확인해 동일 작업 재검토 허용 후 수행·우회0/값출력0이다.

같은 DB native verify-full TLS byte relay는 원래 API/DB UID·scope-worker 역할로 준비에만 사용하고 자기 원래 pidfd SIGTERM/terminal0·process 부재/listener refused로 정리했다. Conda pidfd 부재·sandbox PID namespace 진단 실패는 signal0·원래 host/remote/user/GPU 신호0이다. canonical catalog RBAC10 실행은 구체적 승인 부족으로 프로세스 전에 차단·grant0이며 원래 prepared plan/owner 자료를 보존한다. 다음 승인 후 같은 plan/current 권한/UID를 재심사하며 metadata/image/source/parent를 재생성하지 않는다. 기존 Unknown/35DB/SQL001..062/lock·원본/frozen·native/서명은 보존한다.

## v0.571 이력 — 정리·원본 수명 보정의 양 노드 실제 공급

[실제 계약·다음 실행](../../design/runtime-current-retention-host-supply-v0571.md)/[검증](../../evidence/runtime-current-retention-host-supply-v0571-2026-10-12.json). 기준 `17bfe26` / schema062. v568 빈 parent 정리와 v570 불확실 drain의 원본 프로세스 보존을 같은 source570의 offline v6 wheel7·payload706·source-bound whole ELF6으로 양 노드의 새 불변 prefix `runtime-pilot-461732e457f0954641bb39256a3313f8`에 공급했다. 실제 CLI27/arch·전체 payload/layout/CNI/archive·옛 설치18/14·원문343/84·원래 키를 검증했다. 같은 source ID/principal/scope/device의 material v2 CAS AMD12→13·ARM3→4 각4, exact replay·FIRST/current·old token401/stale CAS412 각8과 원래 UID 정리 후 독립 current8을 수용했다. 빈 source/ACK는 allocation/fence/물리 반환 권위가 아니다.

최종 관련16파일 **526 수집/실행/통과**(신규0·JUnit 692.308초·동일 source/collection-JUnit exact·fail/error/skip0), 전체576파일 **16,522 수집만/전수 실행0**이다. 앞 sandbox 실행526의 247 통과·35 실패·244 setup 오류는 보존하며 최종에 합산0이다. 같은 kernel inspector의 실제 자기 신원은 sandbox에서 거절/기존 로컬 환경에서 수용됐고 guard 완화0이다. 제품/TEST 소스1527 변경0·native70·SQL/lock63·원본11/frozen45·직전39증거/private5952·서명 이력을 보존했다.

임시 CPU Pod4/정책4만 원래 UID 조건으로 정리했다. 독립 RO helper가 옛 S1 전체 상태/Unknown false·원래 host history 파일과 native-root pin·빈 상태를 재확인했다. 제품 image523·제품4/Secret/API·DB Pod/node/helper·Ready3/placement2/Draft1/policy2/Credit·native DB TLS READ ONLY 중앙0은 유지했다. 설치 코드는 source570이며 개발 기록571과 구분한다. 기존 material v2는 새 epoch별 signing key/token/material/source8을 생성하고 옛 파일·native key는 보존했다. 새 RBAC/native key 회전/CNI ADD·DEL/SELF·S1·native daemon/whole·kubelet route·signal/GPU·사용자 group·예약0, 보존35DB·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 설치570/source13·4와 같은 current scope3/placement2를 재사용한다. 예약 전 자동화와 fresh original manager/primary/kubelet 전 수명 → 공식 actual group/Pod member wire·checked 전환/실패 원복·first whole/SELF/GPU → 독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 공식 사용자/복구 → P3 운영/RC/최종 전수다. 새 결함이 없는 공급/metadata 준비 반복·같은 승인 재질의·새 owner/profile/회계기0이다. 불확실 원본 보유는 복구 완료가 아니다. **실제 GPU·정산과 첫 배포판은 미완료**다.

## v0.570 이력 — 불확실 drain의 원본 프로세스 수명 보존

[구현·증거 경계](../../design/runtime-uncertain-process-retention-v0570.md)/[검증](../../evidence/runtime-uncertain-process-retention-v0570-2026-10-12.json). 기준 `652a9cc` / schema062. 최초 whole/기존 Owned frontend의 drain 실패 후 전역 목록에 원본을 넣고 오류를 반환하면 공식 자식의 SystemExit가 FD·객체를 소실시킬 수 있는 경로를 보정했다. 같은 원래 tuple/ExitStack을 현재 프로세스·호출 frame에 유지하고 SIGINT/TERM·interrupt/SystemExit·진단 sink 유실·전역 목록 소실을 종료/반환으로 사용하지 않는다. 새 기동·재시도·timeout 해제·자동 native 정리·새 owner/profile/source/journal/회계기0이다. 정상 종료·기동 전 거절과 기존 현재 권한/CAS/불변 이력/중앙 usage/release·원장·Credit는 유지한다. 보유는 복구·GPU 반환 완료가 아니며 SIGKILL/host loss에도 영속 수명을 보장하지 않는다.

최종 관련9파일 **289 수집/실행/통과**(신규19·JUnit 461.641초·동일 source/collection-JUnit exact·fail/error/skip0), 전체576파일 **16,522 수집만/전수 실행0**이다. 신규19는 실제 로컬 isolated 자식·original pidfd/private FD/원래 stack 미종료를 대조했다. lifecycle/native/permission 양성은 TEST이고 SIGKILL은 정확한 자기 disposable 자식 종료에만 사용했다. 초기31·source drift 예비 관련 실행/16,517 수집은 최종에 합산0이다. source1527 중 기존 제품2/TEST2 수정·TEST1 추가, 다른 기존1522/native70·SQL/lock63·원본11/frozen45·서명 이력·직전38증거/private5896 보존·자체 /tmp PG 잔존0이다.

실제 pilot은 API/CLI TLS·native DB TLS READ ONLY만 수행했다. 제품4/Secret/API·DB Pod/node/helper·같은 Ready3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0을 전후 확인했다. 제품 image523·host source566/payload706은 변경하지 않았다. 보정570은 미설치이며 actual native/whole/GPU 기동·kubelet signal·source CAS/FIRST/rawACK·host/RBAC/Pod 변경0이다. 보존35DB·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 v568/v570 보정을 한 coherent offline 공급물로 연결하되 옛 prefix/원문·키·source ID/이력은 보존한다. 같은 current scope/placement의 예약 전 준비 → 공식 actual group/Pod·원래 manager/primary/fresh kubelet 전 수명·checked 전환/실패 원복·first whole/SELF/GPU → 독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 완료한 metadata/준비 반복·같은 승인 재질의·선택 기능 확대0이다. **실제 GPU·정산과 첫 배포판은 미완료**다.

## v0.569 이력 — 실제 제한 native 자격·예약 전 원본 준비

[실제 범위](../../design/runtime-native-pre-reservation-custody-v0569.md)/[검증](../../evidence/runtime-native-pre-reservation-custody-v0569-2026-10-12.json). 기준 `1d545ab` / schema062. 같은 설치566/source12·3에서 AMD/ARM의 fresh original credential FD·manager/primary/kubelet 수명을 유지하며 native TLS SSR, SSAR22(허용8/거절14), 지정 GET5와 current poll 각2를 수용했다. 현재 설치/layout·plugin·kubelet 자원/보안/DNS/mount 입력으로 예약 전 template2를 작성했다. 미래 group/Pod selector·binding·deadline은 만들지 않았고 prepared hash는 실행 권위가 아니다. 기존 작성기/중앙 usage/release·원장·Credit 재사용·제품/시험 소스 변경0·새 profile/source/회계기0이다.

원래 세션2는 자격 만료 전 정상 exit0/FD 종료/namespace 복원했다. 같은 격리 emptyDir의 exact 임시 leaf14(자격10 포함)·원래 UID/RV CPU Pod2/정책2를 정리했다. 승인된 같은 클러스터 native Service443/endpoint6443만 한정 egress에 연결했다. 새 RBAC/Secret/hostNetwork/privileged0이다. current prefix의 native-root0700 두 개는 원래 pin·빈 상태로 보존했다. 독립 RO helper의 직전 S1 불변 이력/Unknown false·source current8·원문28/layout29/키/CNI/archive·제품4/Secret/API·DB Pod/node/helper·Ready3/placement2/Draft1/policy2/Credit·중앙0을 재확인했다. 이번 SELF/S1/native daemon/CRI/CNI/BPF/GPU/route/signal/group/예약0이다. 닫힌 actor를 다음 owner로 채택하지 않는다.

최종 관련6파일 **192 수집/실행/통과**(신규0·JUnit 208.977초·동일 source/collection-JUnit exact·fail/error/skip0), 전체575파일 **16,503 수집만/전수 실행0**이다. source1526/native70·SQL/lock63·원본11/frozen45·서명 이력·직전37증거/private5727 보존·자체 /tmp PG 잔존0이다. 제품 image523·host source566/payload706은 개발569와 구분한다. 보존35DB·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 같은 설치/source/scope/placement에서 공식 actual group/Pod member wire와 fresh original full execution/SELF/whole을 연결하고 원래 kubelet의 checked 전환·실패 원복을 수행한다. 완료한 예약 전 준비/metadata 기동/공급 반복·guard 완화·같은 승인 재질의0이다. actual GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. **실제 GPU·정산과 첫 배포판은 미완료**다.

## v0.568 이력 — 실제 원본 자격·SELF 수명과 중지된 빈 parent 정리

[구현·실제 범위](../../design/runtime-original-live-custody-empty-parent-v0568.md)/[검증](../../evidence/runtime-original-live-custody-empty-parent-v0568-2026-10-12.json). 기준 `450edc8` / schema062. AMD/ARM의 실제 한정 자격 private FD·original PID1 manager/primary stream/kubelet pidfd를 같은 actor에 유지하고 native13·현재 bootstrap·SELF·daemon Known·current poll 각2·원래 daemon Exited0/namespace 복원을 수용했다. 같은 승인 Rancher 목적지·격리 emptyDir만 사용·새 RBAC0이다. 중지된 빈 bootstrap parent 정리는 metadata/rootful 두 프로필의 exact host operations·Known/Exited0·현재 invocation/cgroup empty·원래 JobRemoved·CAS/불변 이력을 그대로 요구한다. member/GPU/creator/root/Unknown·fence/물리 반환·Credit 조건은 완화하지 않았다.

양 노드 실제 parent JobRemoved done과 독립 RO helper의 같은 S1/Unknown false·source12/3 TLS current8·원문/키/CNI/archive 유지·임시 Pod/정책 부재/host mountpoint empty를 확인했다. 임시 자격 leaf12·CPU Pod2/정책2만 원래 신원으로 정리했다. 제품 image523·host source566/payload706은 불변이며 보정 cleanup module만 검증 SHA의 메모리에서 실행했다(새 wheel 설치 아님). original actor는 CLOSED·재채택 불가다. 제품4/Secret/API·DB Pod/node/helper·Ready3/placement2/Draft1/policy2/Credit·native DB TLS READ ONLY 중앙0을 유지했다.

최종 관련9파일 **331 수집/실행/통과**(전체 수집 순증31·JUnit 260.660초·경고2·fail/error/skip0·동일 source/collection exact), 전체575파일 **16,503 수집만/전수 실행0**이다. 집중112·source drift 예비300은 합산0이다. source1526의 기존3파일만 변경·native70/SQL·lock63/원본11/frozen45/서명 이력/직전36증거/private5541 보존·자체 /tmp PG 잔존0이다. 수동 SQL·보존35DB·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 같은 설치566/source12·3/Ready3/placement2를 재사용해 official actual group/Pod wire와 한정 native Kubernetes/operator 자격을 **예약 전에** 준비한다. 종료한 actor/S1 owner 채택·완료한 metadata-only 기동 반복 없이 별도 fresh S1 attempt의 한 original full execution+whole frontend+SELF를 연결한다. actual CRI/OCI·조건부 원복·GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 같은 승인 재질의0·선택 기능 확대0·**첫 배포판과 실제 GPU/반환/정산은 미완료**다.

## v0.567 이력 — 최신 kubelet 작성기 양 노드 공급·같은 source 현재성

[실제 범위·다음 절차](../../design/runtime-coherent-kubelet-host-acceptance-v0567.md)/[검증](../../evidence/runtime-coherent-kubelet-host-acceptance-v0567-2026-10-12.json). 기준 `e8d6c1c` / schema062. 현재 source566의 wheel7·payload706과 새 whole ELF6을 공식 offline v6로 양 노드의 새 불변 prefix `runtime-pilot-9498dfbeddcfeee9ac3d7ae3fb0b76fe`에 설치했다. 실제 CLI27/arch·전체 payload/layout/CNI/archive·옛 설치17/13·원문315/56·키를 검증했다. 같은 source ID/principal/device/scope의 material v2 CAS AMD11→12·ARM2→3 각4·exact replay·FIRST/current·old token401/stale CAS412 각8을 수용하고 원래 UID 정리 뒤 독립 current8을 재확인했다. source 초기화/빈 ACK는 allocation/fence/반환 권위가 아니다.

이번 관련7파일 **237 수집/실행/통과**(신규0·75.431초·경고2·fail/error/skip0·동일 source/collection-JUnit exact), 전체575파일 **16,472 수집만/전수 실행0**이다. source1526/native70·SQL/lock63·원본11/frozen45·서명 이력·직전35증거/private4953 보존이다. 실제 CPU Pod4/정책4만 알려진 UID로 정리했다. 제품 image523·제품4/Secret/API·DB Pod/node/helper·Ready scope3/placement2/Draft1/policy2/Credit와 native DB TLS READ ONLY 중앙0은 유지했다. 새 RBAC/원래 키/CNI 실행·kubelet signal·GPU·수동 SQL·보존35DB·Unknown/Credit/slot 강제 해제0이다. 과거 scope GET 오류·필수 CLI 인자 누락·다른 설치 Pod 존재 거절은 변경 전에 보존하고 guard를 낮추지 않았다.

**다음 개발·시험:** P1-O3 설치566/source12·3과 같은 Ready3/placement2를 재사용한다. 한정 live Kubernetes/operator 자격 custody·fresh original SELF/caller·manager/primary/kubelet 전 수명 → 공식 실제 group/Pod·full CRI/OCI·first whole/Owned·조건부 원복 → GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 종료한 actor/SELF 채택·완료한 작성기/공급 반복·같은 승인 재질의0이다. **실제 GPU/반환/정산과 첫 배포판은 미완료**다.

## v0.566 이력 — 독립 kubelet 보안·DNS·mount 입력 연결

[구현·실제 경계](../../design/runtime-independent-kubelet-fields-v0566.md)/[검증](../../evidence/runtime-independent-kubelet-fields-v0566-2026-10-12.json). 기준 `0146227` / schema062. 기존 compiler에 독립 보안·DNS·known mount 작성기와 `--prepare --kubelet-inputs`를 연결했다. fsGroup 보조 그룹·AppArmor 필드 부재·CPU thermal masked 경로·최종 SELinux 활성 조건을 정확히 작성한다. 기존 정책 덮어쓰기·received CRI/Pod 정책 채택·guard 완화·새 source/profile/권위 journal/회계기0이다.

원래 kubelet PID/start ticks/실행 파일과 pidfd를 유지해 읽은 입력에서 AMD thermal16·ARM0, host search `.`와 양 노드 SELinux 비활성을 확인했다. 최종 owner-root pure 준비2가 통과했다. 영구 image523/host557(payload705·source11/2)·RBAC/Secret/Pod·native/signal/GPU/DB 변경0이며 actor/SELF는 CLOSED다. 실제 full CRI/Allocate/GPU/적격 반환/비영 정산 수용은 아니다.

최종 관련13파일 **670 수집/실행/통과**(신규63·JUnit235.22초·경고3·fail/error/skip0·source1526/collection exact)다. 전체575파일 **16,472 수집만/전수 실행0**이다. 초기196·보정 전662 통과/16,464 수집은 합산0·새 /tmp DB fixture 종료다. 공식 user API/CLI TLS·gp_api native DB TLS READ ONLY의 동일 Ready scope3/placement2/Draft1/policy2/Credit·중앙0·제품4/Secret/API·DB Pod/node/helper 유지다. 다른source1523/native70·SQL/lock63·원본11/frozen45·서명 이력·직전 private4808 보존·보존35DB/Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 한정 live Kubernetes/operator 자격 custody·fresh original SELF/caller·manager/primary/kubelet 전 수명 → 한 coherent 공급/current → 공식 실제 group/Pod·full CRI/OCI·first whole/Owned·조건부 원복 → GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 완료한 resource/CDI/control/security/DNS/mount 작성기 반복 확장·같은 승인 재질의0·첫 배포판 미완료다.

## v0.565 이력 — 독립 plugin 제어 환경·원래 중앙 program 연결

[구현·실제 경계](../../design/runtime-device-plugin-controls-program-v0565.md)/[검증](../../evidence/runtime-device-plugin-controls-program-v0565-2026-10-12.json). 기준 `55c3239` / schema062. 독립 세 bool flag로 정확한 `NVIDIA_GDRCOPY/GDS/MOFED=enabled`만 작성하고 기존 manager `gpu.runtime_environment`를 원래 startup·ServingProgram·full CRI·최종 OCI 검사에 연결했다. 받은 요청에서 정책을 만들지 않고 누락/추가/변경/중복·중앙 env 충돌·고정 후 drift를 거절한다. 원래 중앙 draft/intent hash·current/CAS/멱등성·불변 이력·usage/release/원장/Credit·원자 회계/감사 유지·새 source/profile/권위 journal/회계기0이다.

양 노드 원래 plugin PID1 실행 파일/argv·allowlisted flag 환경·동일 바이너리 기본값을 독립 읽어 세 flag=True를 확인했다. 직전 후보의 제어 literal3만 추가한 owner-root pure 준비2가 통과했다. Allocate RPC·RDMA/device/hook/native 권위·실제 GPU/반환/정산 수용은 아니다. 제품 image523/host557(payload705·source11/2) 설치는 그대로이고 original actor/SELF는 종료 상태다. 같은 승인 재질의·plugin DS/host/권한/GPU/DB 쓰기·새 source current 수용0이다.

최종 관련15파일 **625 수집/실행/통과**(507+118·신규61·JUnit511.08초·경고4·fail/error/skip0·source1525/collection exact)다. 전체574파일 **16,409 수집만/전수 실행0**이다. 초기1fail/93pass·보정94pass 합산0·원래 producer 고정 전 TEST 입력 순서만 보정·guard 완화0·새 /tmp DB fixture 종료다. 다른source1518/native70/SQL·lock63/원본11/frozen45/서명 이력/직전 private4720 보존이며, 공식 user TLS·gp_api native DB TLS READ ONLY의 동일 Ready scope3/placement2/Draft1/policy2/Credit·중앙0·제품4/Secret/API·DB Pod/node/helper를 확인했다. 보존35DB·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 남은 독립 security/DNS/mount·full actual CRI/OCI·한정 live Kubernetes 자격 custody를 연결한다. 완료 control/GET/source 공급 반복·새 사용자 Draft/placement 생성0이다. fresh original SELF/manager-primary-kubelet 전 수명과 한 coherent 공급/current → 공식 actual group/Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 선택 기능 확대0·첫 팀 사용 배포판 미완료다.

## v0.564 이력 — 실제 member GET 연결·MOFED metadata 권위 분리

[구현·실제 경계](../../design/runtime-member-reads-mofed-metadata-v0564.md)/[검증](../../evidence/runtime-member-reads-mofed-metadata-v0564-2026-10-12.json). 기준 `50970d6` / schema062. 기존 scope/catalog/current·불변 install journal로 실행 SA의 자기 namespace StatefulSet·지정 RuntimeClass **GET-only4개**를 실제 설치·보존했다. reopen POST0·현재 권한/UID 재검사, native TLS SSR1·SSAR22(허용8/거절14)·지정 GET5(200·UID 일치)를 확인했다. list/watch/write·다른 대상·Secret/Pod 생성 권한은 추가하지 않았다. 같은 승인 재질의0이다.

기존 CDI 비교기에 명시적 `mofed_metadata_only=True`의 정확한 ARM 추가 이름 하나만 허용했다. legacy·full GPU UUID/ordered opaque/S1·중앙 환경/usage/release/원장/Credit·현재 권한/CAS/멱등성·불변 이력·원자 회계/감사를 유지했다. 실제 양 노드 pure 정적 준비2가 통과했지만 RDMA/device/hook/mount/env/OCI 권위는 추가0이다. original actor/SELF는 종료 상태이며 제품 image523/host557(payload705·source11/2) 설치 변경0·full actual CRI/OCI/GPU/반환/정산 수용은 아니다.

최종 관련12파일 **448 수집/실행/통과**(434+14·신규55·JUnit306.82초·경고4·fail/error/skip0·source1523/collection exact)다. 전체573파일 **16,348 수집만/전수 실행0**이다. 초기 실패2+3·중간44/51/92pass 합산0·새 /tmp DB fixture 종료다. 다른source1517/native70/SQL·lock63/원본11/frozen45/서명 이력/직전 private4584를 보존했다. 제품4/Secret/API·DB Pod/node/helper·같은 Ready scope3/placement2/Draft1/policy2/Credit·native DB TLS READ ONLY 중앙0을 확인했다. private relay pidfd 종료/port 폐쇄·임시 shm token 정상 정리 확인, host/GPU/DB 쓰기·보존35DB/Unknown/Credit/slot 강제 해제0·이번 fresh source TLS current 수용0이다.

**다음 개발·시험:** P1-O3 device-plugin 제어 환경의 독립 중앙 program 계약·security/DNS/mount·전체 실제 CRI/OCI·한정 live Kubernetes 자격 custody를 연결한다. fresh original SELF/manager-primary-kubelet 전 수명과 한 coherent 공급/current → 공식 actual group/Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 완료 GET/source 공급 반복·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.563 이력 — 실제 device-plugin CDI 계약·실행 계정 TLS 검증

[구현·실제 경계](../../design/runtime-device-plugin-cdi-access-v0563.md)/[검증](../../evidence/runtime-device-plugin-cdi-access-v0563-2026-10-12.json). 기준 `3c86f28` / schema062. 원래 CDI 비교기에 명시적 `k8s.device-plugin.nvidia.com/gpu=` qualifier만 추가했다. legacy 기본값·전체 ordered opaque/S1·현재 권한/CAS/멱등성·중앙 usage/release/원장/Credit는 유지·새 profile/source/회계기0이다.

현재 plugin/CDI/GPU mapping을 독립 읽어 AMD pure 정적 준비1을 수용했으나 ARM의 실제 `mofed=all` 추가 class는 기존 guard로 거절했다. 기존 실행 SA의 native TLS SSR1·SSAR13과 named GET4(200·UID 일치)를 확인했다. 지정 RuntimeClass GET403·자기 namespace StatefulSet GET 거절이 남는다. 진단 오류와 임시 shm token 파일1의 정확한 SHA/owner/0600 제거·최종 정상 정리도 보존했다. 제품 image523/host557(payload705·source11/2)·종료한 actor를 구분한다. 새 RBAC·host 쓰기·설치/GPU/예약/DB 변경0이며 실제 first whole/Owned·물리 반환·정산 수용은 아니다.

최종 관련10파일 **558 수집/실행/통과**(신규37·188.00초·경고2·fail/error/skip0·동일 source·collection/JUnit exact)다. 전체571파일 **16,293 수집만/전수 실행0**이다. 초기95·정렬 전558을 합산0·새 /tmp DB fixture 종료·다른source1519/native70/SQL·lock63/원본11/frozen45/서명 이력/직전 private4478 보존이다. 최종 공식 user TLS·gp_api native DB TLS READ ONLY의 같은 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0·제품4/Secret/API·DB Pod/node/helper를 확인했다. 보존35DB·Unknown/Credit/slot 강제 해제0·이번 fresh source TLS current 수용0이다.

**다음 개발·시험:** P1-O3 지정 RuntimeClass·namespace StatefulSet GET-only를 기존 공식 scope/catalog/current/CAS에 연결하고 ARM 추가 CDI의 opaque 비교와 OCI/RDMA/device 권위를 최소 계약으로 분리한다. 남은 독립 security/DNS/mount/full CRI·OCI·live 자격 custody → fresh original SELF/manager-primary-kubelet 전 수명 → 예약 전 검사/공식 actual group·Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 → P3 운영/RC/최종 전수다. 같은 승인 재질의·완료 공급 반복·선택 기능 확대0·첫 팀 사용 배포판 미완료다.

## v0.562 이력 — 독립 Guaranteed 자원 작성

[구현·운영 계약](../../design/runtime-independent-guaranteed-resources-v0562.md)/[검증](../../evidence/runtime-independent-guaranteed-resources-v0562-2026-10-12.json). 기준 `f579bcf` / schema062. P1-O3의 독립 Guaranteed 자원 작성과 공식 `--prepare --kubelet-resources`를 연결했다. 여섯 키/네 빈 slot·현재 member/native 심사·중앙 usage/release·원장·Credit를 유지한다. 기존 resource 정책 덮어쓰기·새 profile/source/journal/회계기0이다.

양 노드 실제 configz/MemoryQoS metric/원래 kubelet·host hugepage 순서/swap controller를 독립 읽고, 최종 pure 작성기5개를 stdin 메모리에서만 사용해 owner-root 정적 검사2를 수용했다. 후보 OOM -998→-997·미확인 OOM-group 제거·각 node hugepage zero limit을 보정했다. 제품 image523/host557(payload705·source11/2) 설치 변경0·이전 actor/SELF lifetime은 종료 상태다. 전체 CRI/OCI·first whole/Owned/GPU/적격 반환·비영 정산 수용은 아니다.

최종 관련8파일 **463 수집/실행/통과**(신규82·177.66초·경고2·fail/error/skip0·동일 source·collection/JUnit exact)다. 전체570파일 **16,256 수집만/전수 실행0**이다. 초기66·중간450/462 통과와 최초 CLI 회귀460통과/2시험 예외 오류를 최종에 합산하지 않는다. 기존 guard를 유지하고 시험 예외 기대값을 수정·CPU int64 곱셈 경계를 보강했다. 새 /tmp DB fixture 종료·다른source1517/native70·SQL/lock63·원본11/frozen45/서명 이력·직전 private4342 보존이다. 공식 사용자 TLS·gp_api native DB TLS READ ONLY에서 같은 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0·제품4/Secret/API·DB Pod/node/helper를 확인했다. 이번 source TLS current 새 수용0·host/cluster/DB 변경·보존35DB/Unknown·Credit·slot 강제 해제0이다.

**다음 개발·시험:** 완료한 자원 작성·설치/source 공급은 반복하지 않고 P1-O3 남은 독립 security/DNS/mount/CDI/OCI 호환과 live operator·한정 Kubernetes TLS custody를 연결한다. 같은 scope3/placement2에서 fresh original SELF/caller·manager/primary/kubelet의 전 수명 유지→예약 전 검사→공식 actual group/Pod→first whole/Owned·조건부 원복→실제 GPU·독립 allocation/fence/raw/headACK/current/적격 반환·기존 비영 정산/다중 노드→같은 설치 P2→P3 운영/RC/전수다. 같은 승인 재질의0·첫 팀 사용 배포판 미완료다.

## v0.561 이력 — 양 노드 실제 예약 전 template 준비

[실제 수행·운영 경계](../../design/runtime-actual-pre-reservation-template-v0561.md)/[검증](../../evidence/runtime-actual-pre-reservation-template-v0561-2026-10-12.json). 기준 `58ccd79` / 제품 소스560 / schema062. 동일 승인 native13·격리 system namespace의 CPU Pod2에서 양 노드 original PID1 manager/primary stream/kubelet pidfd를 같은 live parent에 보존하고 각3회 current poll했다. source11·2/설치557·caller/layout/driver/infrastructure 입력을 담은 candidate template2가 기존 예약 전 pure API/private-FD 발행을 통과했다. 미래 group/Pod selector/name/binding/deadline/CID0·네 slot은 원래 빈 값이다. operator plan/release session nonce는 권위가 아니다. 새 source/profile/journal/key/회계기0이다.

native root와 shim routing root를 분리해 현재 prefix `state/native-runc`0700 leaf2만 최초 준비·원래 pin/빈 상태로 보존했다. 검증된 개발560 순수 작성기4개는 임시 stdin 입력뿐이며 host/native 설치557 덮어쓰기0이다. 원래 holder2는 정상 FD close/cgroup-view 원복/exit0 했으므로 지금 live lifetime을 주장하지 않는다. 이번 Pod2/NetworkPolicy2만 UID/RV 조건 정리·독립 부재4를 확인했다. source TLS current 준비 전8/정리 후8·원문28/layout29/key2/노드·제품4/Secret/API·DB/node/helper와 같은 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0을 확인했다. 부재·빈 ACK/원문·prepared hash는 물리 권위가 아니다.

**이번 pytest 수집/실행/통과0**·제품source1519/native70 변경0이다. 직전 동일 source 관련1,152 통과/전체16,174 수집만은 이전 결과이며 새 통과로 재표시0이다. 문서/design/OpenAPI/CRI/diff·링크/비밀 검토 및 SQL·lock63/원본11/frozen45/서명 이력/직전 private4224 보존을 확인한다. 초기 AMD namespace-relative cgroup identity 거절은 host 쓰기 전 실패로 보존했고 기존 OriginalCgroupView 진입/원복으로 새 label을 검증했다. guard 완화0이다.

actual CRI/OCI byte/의미 호환·live transport·retained SELF lifetime·first whole/Owned/GPU/반환/정산은 **미완료**다. 후보의 DNS/security/resource/mount/CDI와 아직 공급하지 않은 token/CA 경로를 actual 수용으로 해석하지 않는다. 같은 승인 재질의·source CAS/FIRST/raw/ACK·키/CNI/capsule 재공급·kubelet route/signal/BPF/GPU/reserve·manual DB/보존35DB/Unknown·Credit·slot 강제 해제0이다.

**다음 개발·실제 시험:** P1-O3 같은 scope3(`d6554cc2-8358-4da8-824d-382bb528c0e7`, 만료 `2026-10-12T14:21:25.133645Z`)/placement2/설치557/source11·2에서 독립 actual CRI/OCI 정책·live transport를 완결하고 fresh original parent의 실제 caller/SELF·manager/primary/kubelet를 전체 수명 유지→예약 전 검사→공식 actual group/Pod→first whole/Owned·조건부 원복→GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드다. 종료한 owner/FD metadata를 채택하지 않는다. 그 뒤 같은 설치 P2→P3 운영/runbook·RC/전수다. **첫 팀 사용 배포판은 미완료**다.

## v0.560 이력 — 예약 전 독립 입력 검증·실제 selector 후속 연결

[구현·운영 순서](../../design/runtime-pre-reservation-member-preparation-v0560.md)/[검증](../../evidence/runtime-pre-reservation-member-preparation-v0560-2026-10-12.json). 기준 `0e45f7d` / schema062. 기존 compiler에 예약 전 `--prepare`와 실제 `--member` 연결을 추가했다. selector/Pod name은 None·빈 값으로도 만들지 않고 네 빈 slot·원래 operator template을 보존한다. 준비 결과는 기동 선언이 아니며 기존 startup/Owned/member 조회가 거절한다. 실제 selector를 붙일 때 모든 정적 검사를 다시 수행하고 기존 compiler와 byte-exact 같은 unbound 선언을 만든다. 이후 원래 중앙/graph/권한/native 심사를 생략하지 않는다. 새 실행 profile/source/journal/회계기0·기존 Pod-bound termination UUID/path·중앙 usage/release·원장·Credit 유지다.

관련25파일 **1,152 수집/실행/통과**(800+352·신규53·고유 case·동일 source·collection/JUnit exact), fail/error/skip0·경고4·합산720.64초다. 전체569파일 **16,174 수집만/전수 실행0**이다. 초기 시험 alias 오류2·sandbox kernel fixture 오류17·시험명 collection exit4/실행0과 release FIRST에 없는 session 참조 거절은 최종에 합산하지 않는다. 새 /tmp fixture 종료·자체 PostgreSQL 잔존0·source1519 중 기존4 변경/신규test1·다른1514/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private4141 보존이다.

실제 readonly host 입력에서 양 node UID/boot·설치557/manifest/native ELF·원래 kubelet/primary/PID1·driver/GPU mapping·infrastructure3/노드를 확인했다. 같은 AMD source11·ARM2의 실제 TLS current 각4와 원문28/layout29/CNI6/key2/노드·기존 user/pause archive를 검증했다. 공식 user TLS 및 gp_api native TLS READ ONLY에서 같은 Ready scope3/current placement2/Draft1/policy2/Credit·group/예약/hold/authority/usage/ledger0을 확인했다. 제품4 UID/fullspec/Ready1·API/DB Pod/Secret·node/helper 보존이며 scope-worker 원래 Pod 보존은 주장하지 않는다.

제품 image523 / 실제 host557(payload705·source11/2) / 개발560을 구분한다. 새 기능 host 영구 설치·완전 actual first-start template·retained original native lifetime·first whole/Owned·GPU·반환·정산은 미완료다. 이번 cluster/host 쓰기·source CAS/FIRST/append/ACK·capsule/CNI/key 재공급·native/kubelet signal/BPF/GPU/start/reserve0·보존35DB/DB 수동 변경/Unknown·Credit·slot 강제 해제0다. 새 fixture 읽기 token2는 같은 issuer/key/subject·private /tmp뿐이며 제품 자격 회전0이다. 같은 승인 재질의0·읽기/준비/fixture를 물리 권위로 해석0이다.

**다음 개발·실제 시험:** P1-O3 같은 Ready scope3(`d6554cc2-8358-4da8-824d-382bb528c0e7`, 만료 `2026-10-12T14:21:25.133645Z`)/placement2/설치557/source11·2에서 original parent/SELF·manager/primary/kubelet와 독립 actual 입력을 고정→예약 전 검증→공식 actual group/Pod selector→기존 first whole/Owned·조건부 원복→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드다. 이후 같은 설치 P2 사용자/복구→P3 운영/runbook·RC/최종 전수다. operator 작성기만을 이유로 완료 공급/source 회전을 반복하거나 optional 범위를 늘리지 않는다. **첫 팀 사용 배포판은 미완료**다.

## v0.559 이력 — 만료 scope 정리·같은 사용자 placement의 현재 연결

[실제 수용·운영 절차](../../design/runtime-current-user-scope-placement-v0559.md)/[검증](../../evidence/runtime-current-user-scope-placement-v0559-2026-10-12.json). 기준 `061750b` / schema062. 공식 TLS/READ ONLY DB에서 이전 scope Absent3·활성/Unknown group/예약/hold0을 확인했다. 같은 프로젝트·두 노드·기존 quota의 공식 새 scope `d6554cc2-8358-4da8-824d-382bb528c0e7`를 최초 생성11회로 Ready3 수용하고 scope-worker 원래 Deployment UID/full spec/Ready1을 복구했다. 새 namespace `gpu-platform-p-e120bd32-d6554cc28358`, 만료 `2026-10-12T14:21:25.133645Z`다. 이전 scope의 만료 연장·새 프로젝트/Unknown 우회0이다.

공식 named4/catalog10 설치·GET-only reopen, 원래 kube-system GET-only2 보존·실제 scoped subject2/worker subject1의 native TLS SSR와 SSAR43을 확인했다. 만료 scope의 잔여 named2/catalog8만 원래 UID/RV로 삭제·전체 target4/10 부재를 확인했다. 과거 private 원본 변경0이며 별도 metadata 사본에서 정리했다. 같은 placement ID `db5d581c-7536-4759-9bc3-8c438e9dc0e9`의 generation1→2 CAS/정확 재전송/Forbidden·stale CAS·키-body 충돌 거절/현재 dependency-check를 실제 수용했다. 기존 Draft1/policy2/Credit·그룹/예약/hold/usage/ledger0을 유지했다. dependency-check는 admission/execution 권한이 아니다.

관련14파일 **264 수집/실행/통과**(202+62·고유 case·동일 source·collection/JUnit exact), 신규0·fail/error/skip0·경고4·697.90초다. 전체568파일 **16,121 수집만/전수 실행0**이다. 최초 sandbox socket 거절(1fail/81pass/120error), 부재 미확인 거절과 relay 참조 날짜 오류는 보존·최종 통과 합산0이다. 새 /tmp fixture DB 종료·자체 잔존0, source1518/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3791 보존이다.

제품 image523와 v558의 host557/payload705/AMD source11·ARM2를 구분한다. 이번 host/source current 새 수용·capsule/CNI/key 공급/CAS/FIRST 반복0·native daemon/kubelet signal/BPF/GPU/start/reserve0이다. scope-worker Pod의 정상 교체는 원래 Pod 보존이나 GPU 반환이 아니다. 효과 전 subject·UID/boot·영향을 동일 승인과 대조했고 같은 승인 재질의0·Secret/DB PVC 변경0·manual SQL/보존35DB/Unknown·Credit·slot 강제 해제0이다. own loopback relay는 원래 pidfd terminal/port 폐쇄를 확인했다.

**다음 개발·실제 시험:** P1-O3 새 Ready3/current placement2와 설치557/source11·2를 재사용해 독립 actual recipes·공식 실제 group/Pod selector와 한 retained original manager/primary/kubelet first whole/Owned·조건부 원복을 연결한다. 효과 직전 source/current scope/권한/UID/boot 재검사→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 비영 정산/다중 노드→같은 설치 P2 사용자/복구→P3 운영/runbook·RC/최종 전수다. 준비 없이 scope를 반복 생성하지 않고 optional 기능을 늘리지 않는다. **first whole/GPU/반환/정산·첫 팀 사용 배포판은 미완료**다.

## v0.558 이력 — 양 노드 GPU 소비 코드 공급·같은 source 현재성 연결

[실제 수용·경계](../../design/runtime-current-gpu-consumer-host-acceptance-v0558.md)/[검증](../../evidence/runtime-current-gpu-consumer-host-acceptance-v0558-2026-10-12.json). 기준 `8e9f612` / schema062. 고정 v557 AMD/ARM pair와 현재 wheel7·의존31/arch·payload705를 기존 공식 offline v6 설치물로 공급했다. 새 불변 prefix `runtime-pilot-fa84dc54c1e3783e8c11c0f145cade55`의 설치 CLI27·전체 payload·layout29·CNI6/arch·원래 archive/pause를 실제 검증했다. 기존 ID/principal/device/scope를 유지하여 공식 material v2 CAS AMD10→11·ARM1→2 각4·exact replay·새 epoch source 초기화/current·old token401/stale CAS412 각8을 수용했다. 원래 UID 정리 뒤 독립 helper가 TLS/current8·옛 파일/원문·키·설치와 빈 stage를 재검사했다. **first whole/Owned·실제 GPU·적격 물리 반환·비영 중앙 정산/다중 노드는 아직 미완료**다.

관련6파일 **174 수집/실행/통과**·신규0·fail/error/skip0·경고2·89.48초·같은 source/고유 case/collection-JUnit exact다. 전체568파일 **16,121 수집만/전수 실행0**이다. 이번 새 Go build0·직전 동일 소스 ELF6을 정확히 재사용했다. 제품/시험 source1518 변경0·native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3229를 보존했다. 중간 실패·과거 시험·실제 설치를 pytest 통과에 합산0이다.

양 노드 원래 CNI 자격의 과거 SHA 불일치를 공급 전에 거절했다. 파일 신원/config/ELF는 동일했고 독립 원래 CA·protected API service/Canal SA와 실제 TLS SelfSubjectReview로 현재 principal을 인증했다. 자격 원문 출력/복사·자체 회전0·과거 SHA 기록 수정0이며 새 bounded 공급은 현재 입력을 exact 고정했다. 동일 승인 installer3cap·RO host root/RW exact parent의 임시 CPU Pod4/정책4만 사용·원래 UID 정리했다. 제품 image523와 host source557를 구분하며 제품4/Secret/API·DB Pod/node UID·boot/helper·공식 사용자 Draft/scope/policy/Credit는 전후 보존했다. scope 만료 `2026-10-11T15:08:20.940314Z` 연장0·native daemon/kubelet signal/BPF/CNI ADD/DEL/GPU/group/예약·수동 SQL·보존35DB 시작/migrate·Unknown/Credit/slot 강제 해제0이다. 빈 ACK·등록/CAS·GET 부재를 allocation/fence/반환 권위로 보지 않는다.

**다음 개발·실제 시험:** P1-O3 설치된557/AMD11·ARM2를 재사용해 독립 actual first-start/native recipes·원래 manager/primary/kubelet lifetime→retained first whole/Owned·조건부 원복→실제 CUDA·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 비영 정산/다중 노드다. 효과 직전 현재 scope·권한·UID/boot/source·영향을 승인과 대조한다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 완료 공급/CNI/key/archive/source FIRST 반복·동일 승인 재질의·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.557 이력 — 원래 Go/containerd GPU 생성 전 원문 소비 연결

[구현·경계](../../design/runtime-original-gpu-oci-consumer-v0557.md)/[검증](../../evidence/runtime-original-gpu-oci-consumer-v0557-2026-10-11.json). 기준 `3755ac4` / schema062. 원래 full Create protobuf/unknown fields·SandboxStore/CNI·image/config·numeric user와 기존 pinned Python source를 Go 생성부에 연결했다. 같은 연결의 bounded 네 검사에서 현재 Create·중앙 program/환경·원문을 재검사한다. 기본 CDI/spec 대신 원문을 NRI·snapshot·store 전에 연결하고 NRI drift는 고쳐 쓰지 않고 거절한다. 불확실한 name/IO/directory/store/snapshot은 원래 containerd GC lease로 expiration 없이 보존하며 실패 context fallback·lease adoption이 없다. 기존 CPU/일반 처리·full handoff·중앙 usage/release/원장/Credit를 유지한다. **로컬 연결 완료이며 실제 creator/native/GPU·적격 반환·정산/다중 노드 수용은 미완료**다.

관련10파일 **231 수집/실행/통과**(신규19)·fail/error/skip0·경고2·332.10초·동일 최종 source/고유 case/collection-JUnit exact다. 별도 새 Go case event103(실제 client/specopts46×새 프로세스2·full Create/GC lease API11)은 Python 통과에 합산0이다. 실제 로컬 Go/Python kernel peer와 TEST store/snapshot/central/native를 구분한다. 전체568파일 **16,121 수집만/전수 실행0**이다. 초기 실패·보정 전 회귀/빌드는 최종 성공에 합산0이다. 최종 offline AMD/ARM daemon/shim/frontend ELF6·원래 upstream1409 전후 보존·source1518 중 기존2 변경/신규6·다른1510/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3129 보존이다.

이번 fresh cluster/API TLS/host 읽기·설치/source CAS·group/예약·kubelet signal·native/CNI/BPF/GPU 효과0이다. image523/host550 payload703·AMD source10/ARM source1은 이전 설치 증거이지 이번 current 수용이 아니다. 개발 payload705·새 ELF는 미설치다. GC lease/metadata·TEST/ACK를 allocation/fence/물리 반환으로 취급하지 않는다. 새 authority profile/journal/key/회계기·보존35DB 시작/migrate·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·실제 시험:** P1-O3 호환된 source/pair/payload 한 묶음의 공식 offline 공급과 같은 source material CAS/current를 연결한다. 효과 직전 현재 scope·권한/영향·UID/boot/source·원래 manager/primary/kubelet를 승인과 대조한다. retained first whole/Owned·조건부 원복→실제 CUDA/독립 allocation·fence/raw/headACK/current/적격 물리 반환/기존 비영 정산·다중 노드→같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 완료 archive/CNI/키/source FIRST 반복·동일 승인 재질의·scope 연장·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.556 이력 — 원래 GPU 생성 전 Python 원문 source 연결

[구현·경계](../../design/runtime-original-gpu-oci-source-v0556.md)/[검증](../../evidence/runtime-original-gpu-oci-source-v0556-2026-10-11.json). 기준 `60e3e2f` / schema062. 같은 원래 execution·GPU plan lease·이미지/CNI·현재 활성 Create 요청에 typed producer를 연결하고 기존 enrollment 채널로 생성 전 OCI 원문을 제공한다. 실제 Pod 전후·중앙 program/환경·Create SHA·numeric user/current를 재검사한다. producer I/O 전에 단 하나의 CID/입력·최초 시도를 보존하며 실패 후 재생성은 거절하고 동일 원문 재전송만 허용한다. store 이후 기존 전체 handoff에 원문 SHA를 대조하며 명시된 SHA를 덮어쓰지 않는다. **Go/containerd GPU 생성부의 소비 연결과 실제 GPU 수용은 아직 미완료**다.

관련22파일 **780 수집/실행/통과**(신규41)·fail/error/skip0·경고2·1414.55초·동일 최종 source/고유 case/collection-JUnit exact다. 실제 로컬 seqpacket/kernel peer·응답 유실·fork와 명시적 TEST execution/lease/central/native 포트를 구분한다. 전체567파일 **16,102 수집만/전수 실행0**이다. 초기 fixture 실패/중간 source-drift 및 집중 시험은 최종 통과에 합산0이다. 새 /tmp PostgreSQL 종료·source1512 중 기존6 변경/신규2·다른1504/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3063 보존이다.

이번 실제 cluster/API TLS/host 읽기·설치/source CAS·Go build·group/예약·native/CNI/BPF/GPU 효과0이다. image523/host550 payload703·AMD source10/ARM source1은 이전 설치 증거를 이어온 상태이지 이번 fresh current 수용이 아니다. 개발 payload705는 미설치다. 기존 중앙 usage/release·원장·Credit와 old bound/readonly/Owned 조건은 유지·새 profile/권위/회계기·보존35DB 시작/migrate·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 원래 Go/containerd GPU pre-store consumer를 연결한다. full Create protobuf SHA·현재 SandboxStore/image/config/CNI/user·pinned source를 대조하고 받은 원문을 실제 store 입력으로 연결하며 NRI 변경은 store 전에 거절한다. 부분 실패/응답 유실/재시작의 원래 시도 보존·동결 native70 보존·고정 upstream overlay/AMD·ARM paired build 및 실제 SpecOpts/transport 시험을 묶는다. 호환성 확보 후 한 번의 coherent 공급/current→retained first whole/Owned·조건부 원복→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환/기존 비영 정산·다중 노드→동일 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수다. 완료 archive/CNI/키/source FIRST 반복·동일 승인 재질의·scope 연장·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.555 이력 — 원래 GPU OCI 생성기 공통화·기존 발행 guard 유지

[구현·남은 연결](../../design/runtime-original-gpu-oci-renderer-v0555.md)/[검증](../../evidence/runtime-original-gpu-oci-renderer-v0555-2026-10-11.json). 기준 `1cdd819` / schema062. 독립 GPUSpec/DeadlinePlan/ServingProgram의 pure OCI 생성기를 기존 `prepare_bundle`과 공통화했다. 이전 commit과 발행 bytes/정책이 같고, 손상된 hook·추가 GID·namespace·환경·프로그램·자원·장치 rule은 기존 전체 spec 검사에서 파일 생성 전에 거절한다. 이미지/current/lease·원래 발행/cleanup·중앙 usage/release·원장·Credit는 유지한다. **GPU pre-store source/creator 연결과 실제 CUDA 수용은 아직 미완료**다.

관련12파일 **518 수집/실행/통과**(신규27)·fail/error/skip0·경고2·424.58초·동일 최종 source/고유 case/collection-JUnit exact다. 전체566파일 **16,061 수집만/전수 실행0**이다. 중간 source drift 회귀509/집중 시험은 최종 통과 수에 합산0이다. 새 /tmp PostgreSQL 종료·source1510 중 기존1 변경/신규 test1·다른1508/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3018 보존이다.

이번 fresh cluster/API TLS/host 읽기·source CAS·설치·group/예약·native/CNI/BPF/GPU 효과0이다. image523/host550 payload703·AMD source10/ARM source1은 이전 증거를 이어온 상태이지 이번 current 수용이 아니다. 개발 payload704·이번 함수는 미설치이며 v554 ELF6을 이번 소스의 빌드로 재표시하지 않는다. 새 권위/회계기·보존35DB 접촉·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 원래 GPU pre-store source/creator transport에 actual CID/accepted Create·이미지/CNI/retained lease/current를 동일 생성 시도로 연결하고 sole-first/원자 claim·불일치·응답 유실/재전송/경쟁/새 프로세스 재시작 경계를 검증한다. 호환성 확보 후 한 번의 coherent 공급/source current→실제 retained first whole/Owned·조건부 원복→GPU/독립 allocation·fence/raw/headACK/current/적격 반환/기존 비영 중앙 정산·다중 노드다. 이어 동일 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수다. 같은 승인 재질의·완료 archive/CNI/키/source FIRST 반복·scope 연장0·첫 배포판 미완료다.

## v0.554 이력 — 최초 사용자 OCI namespace 생성 연결

[구현·경계](../../design/runtime-original-application-namespaces-v0554.md)/[검증](../../evidence/runtime-original-application-namespaces-v0554-2026-10-11.json). 기준 `6fbcddd` / schema062. 고정 containerd의 전용 application 최초 spec 생성에서 private IPC/UTS와 원래 sandbox CNI 경로를 작성한다. 받은 OCI/CRI 원문을 바꾸거나 namespace·GPU 권위를 채택하지 않는다. 새 unbound compiler는 독립 Run/Create namespace ABI를 조회·효과 전에 거절/검사하며 old bound/Owned/current 조건·중앙 usage/release·원장·Credit는 그대로다. 일반 런타임·동결 native70/SQL·lock/원본11/동결45/직전 private2870 보존이다.

신규45 포함 관련17파일 **792 수집/실행/통과**·fail/error/skip0·경고2·254.56초·동일 source/고유 case/collection-JUnit exact다. 전체565파일 **16,034 수집만/전수 실행0**이다. 별도 실제 Go SpecOpts27 case를 새 프로세스2에서 시험했으며 Python 통과 수에 합산0이다. 동일 원문1409 전후 보존·AMD64/ARM64 daemon/shim/frontend ELF6 offline 빌드 성공은 cluster/native/GPU 수용이 아니다.

실제 양 노드의 원래 GPU infrastructure3씩·typed PID1 읽기·driver610.43.02/580.95.05·mapping/보호 major·CDI3/4·Pod/DS binding·configz/UID/boot/제품4/Secret/API·DB Pod를 읽고 전후 대조했다. FD는 진단 후 닫았으며 retained native lifetime이 아니다. 제품 image523/host550 payload703·source AMD10/ARM1은 이전 공급 기준으로 유지·이번 source CAS/host 설치/group/예약/native/GPU 효과0이다. 개발 payload704·namespace 수정은 아직 미설치다. 실제 CDI metadata의 hook·추가 장치/GID/env는 기존 closed GPU OCI와 맞지 않으며 실제 사용자 OCI 관측으로 표시하지 않는다.

**다음 개발·시험:** P1-O3의 남은 CUDA/CDI 최초 OCI 생성 경로를 독립 정책으로 닫고 임의 hook/graphics/장치 권한 확대 없이 기존 fullwire/current/CAS/S1를 보존한다. 호환성이 갖춰진 한 묶음으로 coherent 공급/source current→실제 group/Pod selector·원래 manager/primary/kubelet의 retained first whole/Owned·조건부 원복→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환·기존 비영 정산/다중 노드를 검증한다. 이어 동일 설치 P2 사용자/복구→P3 운영/RC/최종 전수다. 같은 승인 재질의·완료 source FIRST/CNI/키/archive 반복·scope 연장·Unknown/Credit/slot 임의 해제0·첫 배포판 미완료다.

## v0.553 이력 — ARM source FIRST·원래 FD 시작 준비 실제 수용

[실제 준비·경계](../../design/runtime-arm-source-original-preparation-v0553.md)/[검증](../../evidence/runtime-arm-source-original-preparation-v0553-2026-10-11.json). 기준 `4939915` / schema062. 승인된 AMD native13 CPU Pod에서 기존 typed manager/primary/kubelet kernel FD5를 한 세션으로 유지·current2회·close/원래 cgroup namespace 복구했다. 이 준비 세션은 native owner/accepted caller/first whole lifetime lease가 아니다. 양 노드의 실제 anchor/caller ELF·원래 PID1/kubelet 입력을 독립 수집했다.

ARM source4를 최신 host551 manifest/payload703에 공식 material v1 FIRST CAS0→1·exact replay·빈 source initialize/current reopen으로 처음 연결했다. stale CAS412×4·추가 변경0·정리 후 독립 TLS current8(AMD10/ARM1)·AMD 원문287/ARM 새28·capsule16/12/layout29/CNI6/key2/archive/parent pin 보존이다. 임시 CPU Pod2/정책2는 원래 UID 정리·실제 부재 확인, 제품4/Secret/API·DB Pod/node UID·boot/공식 사용자/scope/policy/Credit 보존이다. 빈 retained=ACK0·central session0을 allocation/fence/GPU/물리 반환 권위로 해석하지 않는다.

관련13파일 **669 수집/실행/통과**·신규0·fail/error/skip0·경고7·354.98초·동일 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**·source1504 변경0다. 효과 전 private 이미지 대조/전체-stat 비교 실패와 이전 입력 probe 실패를 보존했고 제품 guard/old Gap 완화·수정0이다. 새 회계기/권위0·보존35DB/수동 SQL/Unknown·Credit·slot 강제 해제0다.

**다음 개발·시험:** P1-O3 AMD source10/ARM source1·이미 공급된 compiler/CNI/키/archive를 재사용한다. 남은 독립 ARM infrastructure/native 선언·actual first-start recipes를 조합하고 공식 actual group/Pod selector→원래 manager/primary/kubelet를 실제 first whole 동안 유지하는 checked startup/Owned·조건부 원복→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 중앙 정산/다중 노드를 검증한다. 이어 동일 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 완료한 공급/source FIRST/준비 세션 반복은 다음 작업이 아니다. 첫 배포판 미완료·scope 만료 연장0·동일 승인 재질의0·효과 직전 현재 권한/UID/boot/source/영향 대조는 유지한다.

## v0.552 이력 — 최신 manifest에 기존 source4 실제 연결

[실제 연결·경계](../../design/runtime-current-manifest-source-acceptance-v0552.md)/[검증](../../evidence/runtime-current-manifest-source-acceptance-v0552-2026-10-11.json). 기준 `3a05e34` / schema062. 기존 AMD source ID4·principal/device/scope를 유지하고 공식 material v2 CAS9→10으로 host551의 payload703/current manifest에 연결했다. exact replay/FIRST/current reopen4·old token401×4/stale CAS412×4·원래 UID Pod/정책 정리 후 독립 TLS current4가 실제 통과했다. 옛 원문259+새28·옛 capsule16/layout29/CNI6/key2/user archive·parent/link·제품4/Secret/API·DB Pod/node UID·boot·공식 사용자/scope/policy/Credit 보존이다.

관련14파일 **686 수집/실행/통과**·신규0·fail/error/skip0·경고2·370.09초·동일 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**이다. 제품·시험 source1504 변경0·새 회계기/상태 권위/원래 Gap 수정0이다. 빈 retained=ACK0·central session0은 실제 allocation/fence/GPU/물리 반환·정산 권위가 아니다. 제품 image523/실제 host source550·AMD source10과 ARM source 미수용을 구분한다. 같은 설치물 재공급·동일 source 재회전은 다음 작업이 아니다.

**다음 개발·시험:** P1-O3 공급된 compiler/CNI/key/archive/source10으로 독립 actual first-start 입력·원래 caller/native anchor·ARM source/infrastructure·한 retained original manager/primary/kubelet FD lifetime/조건부 원복→공식 actual group/Pod selector·checked first whole/Owned→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환·기존 비영 중앙 정산/다중 노드다. 이어 동일 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 첫 배포판 미완료·scope 만료 연장0·효과 직전 current 권한/UID/boot/source와 영향 대조·동일 승인 재질의/Unknown·Credit·slot 강제 해제/새 프로젝트 우회0이다.

## v0.551 이력 — 최신 코드의 양 노드 실제 offline 공급

[실제 설치·경계](../../design/runtime-current-offline-host-acceptance-v0551.md)/[검증](../../evidence/runtime-current-offline-host-acceptance-v0551-2026-10-11.json). 기준 `cf3cd0c` / schema062. 제품·시험 source1504 변경0이며 source550의 CDI/Options/metadata/compiler를 기존 v6 capsule/공식 installer로 실제 양 노드에 공급했다. 각 payload703/CLI27/layout29/CNI6·설치된 RO 사용자 archive/pause 검증·원래 UID 정리/독립 readback을 수용했다. 키/Calico 자격/옛 capsule15·11/AMD 원문259·원래 layout/parent/link·제품4/Secret/API·DB Pod/node UID·boot·공식 TLS 사용자/scope/policy/Credit 보존·새 권위/회계기0이다.

관련21파일 **1,042 수집/실행/통과**·신규0·fail/error/skip0·경고2·329.20초·같은 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**이다. 설치된 양 아키텍처 공식 compiler의 TEST 선언2 성공/재시작 거절4는 실제 first-start/member/native/GPU 수용이 아니다. 원래 root owner guard의 TEST 거절1과 private driver 실패를 보존·guard 완화0이다. source9 TLS current 전후 fresh·CAS0이며 아직 host544 manifest binding이다. 제품 image523·host source550의 실제 설치와 개발/사용자 수용 수준을 구분한다.

**다음 개발·시험:** P1-O3 같은 ID4의 새 manifest 공식 CAS9→10·replay/FIRST/current/old token/stale CAS 거절·옛 Gap/원문 보존→이미 공급된 compiler/CNI/키/archive로 독립 actual first-start 입력·caller/native anchor·ARM source/infrastructure·한 retained original manager/primary/kubelet FD lifetime/조건부 원복→actual group/Pod selector·checked first whole/Owned→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환·기존 비영 중앙 정산/다중 노드다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 첫 배포판 미완료·scope 만료 연장0·효과 직전 current/권한/UID/boot/source와 host/CNI 영향 대조·동일 승인 재질의/완료 공급 반복/Unknown·Credit·slot 강제 해제/새 프로젝트 우회0이다.

## v0.550 이력 — 공식 offline member compiler·기동/복구 경계

[구현·경계](../../design/runtime-member-offline-compiler-v0550.md)/[검증](../../evidence/runtime-member-offline-compiler-v0550-2026-10-11.json). 기준 `4dba313` / schema062. 독립 설치 config·CRI 설정을 기존 unbound 선언의 빈4 slot에만 작성하는 공식 CLI를 연결했다. 같은 원래 caller predicate는 새 member 조회 전에만 적용하고 bound/readonly/Owned에는 새 gate를 넣지 않는다. 원래 exact fullwire/S1/current/lease/CAS·중앙 usage/release/원장/Credit 유지·새 profile/journal/source/권위/회계기0다.

신규56 포함 관련21파일 **1,082 수집/실행/통과**·실패/오류/skip0·경고2·300.35초·동일 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**이다. 실제 양 노드 설치 config/manifest/ELF3를 RO 대조하고 같은 설정으로 개발 호스트 공식 CLI의 TEST 선언2/새 프로세스 재시작 거절2를 실행했다. 실제 first-start/member/native/GPU 수용이 아니다. AMD source9 네 개의 공식 TLS current는 이번 fresh 읽기·새 token/key/CAS0다. 초기 오류·53/56 집중·변경 전1,034 통과는 최종 합산0이다.

**다음 개발·시험:** P1-O3 공식 compiler로 독립 실제 first-start 입력 조합·남은 caller/native anchor·ARM source/infrastructure·한 retained original manager/primary/kubelet FD lifetime/조건부 원복→새547..550 포함 coherent 설치/source current→공식 actual group/Pod selector·checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 중앙 비영 정산/다중 노드다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544 payload699/source9 유지·새 코드 미설치·이번 공식 사용자 API/CLI 새 읽기0·첫 배포판 미완료다. 같은 승인/CNI/key/archive 재사용·Unknown/Credit/slot 임의 해제/새 프로젝트 우회0·효과 직전 현재 권한/source/scope/UID/boot/version 및 영향 대조는 유지한다. 과거 다음 작업이나 TEST/GET/TLS를 실제 수용으로 대체하지 않는다.

## v0.549 이력 — 원래 pilot 보존·GET-only 호환성 확인

[구현·경계](../../design/runtime-member-container-metadata-v0549.md)/[검증](../../evidence/runtime-member-container-metadata-v0549-2026-10-11.json). 기존 Rancher 자격·helper로 제품4 UID/spec/Ready·Secret/API/DB Pod·양 node UID/boot/helper를 전후 GET-only 대조한다. host/클러스터·CNI/key/token/source CAS·GPU 변경0·보존35DB/수동 SQL/old product API·DB 접촉0이다. 기존 snapshot의 old namespace UID GET-only는 구분한다. scope 만료2026-10-11T15:08:20.940314Z 연장0이다.

신규60 포함 관련19파일 **907 수집/실행/통과**·실패/오류/skip0·경고2·388.90초·동일 최종 source/고유 case/collection-JUnit exact다. 전체562파일 **15,933 수집만/전수 실행0**이다. 실제 양 노드 v1.35.5+rke2r2·UID/boot 및 기존 API Pod hash2의 로컬 Go equality는 호환성 진단이며 사용자 Create/native/GPU 수용이 아니다.

**다음 개발·시험:** P1-O3 독립 first-start 선언 조합·남은 opaque/native/caller·ARM source/infrastructure·한 retained original manager/primary/kubelet FD와 조건부 원복→새547..549 포함 coherent 설치/source current→공식 actual group/Pod selector·checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드다. 이어 같은 설치 P2 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544/source9 유지·새 코드 미설치·source9 최신 실제 TLS current는 직전547·이번 공식 사용자 CLI/source TLS 읽기0·첫 배포판 미완료다. 같은 승인/CNI/key/archive 재사용·Unknown/Credit/slot 강제 해제0·효과 직전 current 권한/source/scope/UID/boot/version과 영향 대조는 유지한다.

## v0.548 이력 — 원래 설치 config custody 보존

[구현·경계](../../design/runtime-native-options-authoring-v0548.md)/[검증](../../evidence/runtime-native-options-authoring-v0548-2026-10-11.json). 같은 RO helper에서 양 노드 원래 prefix/manifest/config inode·full SHA와 ELF3를 대조했다. host/클러스터 변경·CNI/키 공급·새 token/source CAS/daemon/kubelet 신호/BPF/GPU0이다. 제품4 UID/spec/Ready·Secret/API·DB Pod/node boot/helper 전후 보존·보존35DB/수동 DB/old product API·DB 접촉0이다.

신규36 포함 관련10파일 **600 수집/실행/통과**·실패/오류/skip0·경고2·481.99초·동일 최종 source/고유 case/collection-JUnit exact다. 전체561파일 **15,873 수집만/전수 실행0**·초기26 중복 합산0이다. 양 노드의 기존 설치 config에서 독립 Options2개를 로컬 작성하고 원래 upstream bytes 전체/CPU·GPU validator4회가 수용했다. 이것은 실제 입력 custody/오프라인 검증이며 native Task/Create나 GPU 수용이 아니다.

**다음 개발·시험:** P1-O3 남은 Create fixed opaque·ARM source/infrastructure·원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결한다. 새547/548 구현을 포함한 coherent 설치/source current를 실제 효과 전에 확인→공식 actual group/Pod selector와 checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 중앙 비영 정산/다중 노드다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544 payload699 유지·새 코드 미설치·source9의 최신 실제 current는 직전547 증거·이번 공식 사용자 CLI/source TLS 읽기0이다. 이미 공급한 CNI/키/archive는 재사용하며 동일 승인 재질의·Unknown/Credit/slot 강제 해제0다. 효과 직전 현재 환경·권한·source/scope/UID/boot와 영향을 기존 승인과 재대조한다. 첫 배포판은 미완료다.

## v0.547 이력 — 기존 설치·키·source 보존, 새 구현 미설치

[구현·경계](../../design/runtime-cdi-create-policy-v0547.md)/[검증](../../evidence/runtime-cdi-create-policy-v0547-2026-10-11.json). 이번 클러스터/host/native 변경0·CNI/키/원문 공급0·새 token/source CAS0이다. 기존 source9 AMD4 TLS current와 제품4 UID/spec/Ready·Secret hash/API·DB Pod/node boot/helper를 대조했다. 공식 사용자 읽기는 직전546과 비교·balance.as_of만 전진한다. 독립 새 /tmp DB fixture 종료/제거·자체 잔존0·보존35DB/수동 SQL/old product API·DB 접촉0이며 old namespace UID GET-only는 구분한다.

최종 관련28파일 **1,405 수집/실행/통과**·신규58 포함·실패/오류/skip0·동일 최종 source/고유 case/collection-JUnit exact다. 겹치지 않는 두 실행은 507통과(578.00초·경고2)와 898통과(595.72초·경고2)다. 전체560파일 **15,837 수집만/전수 실행0**·이전 실패/중복 통과 합산0이다. SQL001..062/uv.lock63/native70/원본11/동결45/서명 이력·직전 private1895를 보존했다.

**다음 개발·시험:** P1-O3 남은 독립 Create fixed/native 입력·ARM source/infrastructure·원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결한다. 새 CDI 구현을 포함한 coherent 설치/source current를 실제 효과 전에 확인→공식 actual group/Pod selector와 checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 비영 정산/다중 노드다. 이어 같은 설치 P2 사용자·복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544 payload699/source9 유지·새547 코드 미설치·첫 whole/GPU/반환/정산/첫 배포판 미완료다. 이미 공급한 CNI/키/archive 반복·같은 승인 재질의·Unknown/Credit/slot 강제 해제0이다. 효과 직전 현재 환경·권한·scope·UID/boot/source와 영향 범위를 기존 승인과 재대조한다.

## v0.546 이력 — ARM CNI·키 보존과 원래 UID 정리

[실제 준비·경계](../../design/runtime-arm-native-input-preparation-v0546.md)/[검증](../../evidence/runtime-arm-native-input-preparation-v0546-2026-10-11.json). 기준 `3393465` / schema062. 기존 host544 ARM prefix에 공식 installer로 CNI ELF5/config1·native journal 키2를 최초 공급했다. 원본 CNI 자격 복사/ADD·DEL/native daemon/GPU0·키 원문 export0·새 source/CAS0다. 원래 UID 임시 CPU Pod1/deny-all 정책1 정리·실제 부재·독립 RO inode/full SHA·capsule11/layout29/old layout29/user archive/parent·link pin 보존을 확인했다. AMD source9 네 개의 공식 TLS current·제품4/Secret/API·DB Pod/양 node·helper·기존 공식 사용자 Draft1/placement1/Ready scope5/policy2/Credit 유지다. 사용자 읽기는 공급 후와 직전545 읽기의 대조이며 이번 공급 전 사용자 읽기라고 표시하지 않는다.

관련10파일 **464 수집/실행/통과**·fail/error/skip0·경고2·60.82초·고유 case/최종 source/JUnit exact·신규0다. 전체559파일 **15,779 수집만/전수 실행0**이다. 잘못된 시험명 collection exit4/실행0·RO exec URI414 실행 전 거절·private wrapper 변환 assertion을 보존하고 통과에 합산하지 않았다. source1492 변경0/SQL·lock63/native70/원본11/동결45/서명 이력/직전 private1792 보존·새 /tmp DB 종료/자체 잔존0이다. image523/host544/source9·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0·보존35DB/수동 SQL/old product API·DB 접촉0다. 기존 snapshot의 old namespace UID GET-only는 구분한다.

실제 nvidia-device-plugin 설정은 `cdi-annotations,cdi-cri` / UUID이며 클러스터 설정 변경0·실제 사용자 Create 수신/GPU allocation 관측0이다. CDI 이름과 임의 request UUID를 미래 수신 packet에서 자체 승인하지 않는다. native FD lifetime/ARM source/first whole/GPU/반환/비영 정산·첫 배포판은 미완료다. 다음 P1-O3 개발·시험은 실제 CDI-only(annotations+CRI) 설정에 맞는 독립 Create 검증 연결이다. 독립 승인 device 목록과 일치하는 UUID annotation만 비교하고 원래 전체 wire/S1/current/native·중앙 usage/release·원장·Credit를 유지한다. 이어 ARM source/infrastructure·원래 caller incarnation·한 retained original manager/primary/kubelet FD와 조건부 원복→공식 actual group/Pod selector→checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·비영 정산/다중 노드다. 동일 설치 P2 사용자·복구→P3 운영/RC/최종 전수 실행 순서와 첫 배포판 종료 조건을 유지한다.

## v0.545 이력 — source9 원문 보존·진단 FD의 경계

[현재 상태](../../design/status.md)/[실제 검증](../../design/runtime-coherent-source-current-v0545.md)/[증거](../../evidence/runtime-coherent-source-current-v0545-2026-10-11.json). source9 새 leaf8/원문28과 old231·host544/capsule15/layout29/CNI6/원래 host536 key2/user archive inode·SHA를 보존했다. 임시 Pod1/NetworkPolicy1은 원래 UID 조건 정리·stage 빈 상태·actual current9 독립 읽기 완료다. source8 old 원문은 여전히 loadable지만 옛 token은401이다. PID1 persistence unit은 같은 original private stream typed 조회·FD 종료/원래 native lifetime lease는 아니다. 새 capsule/CNI/native key 공급0·수동DB/보존35DB/old product API·DB 접촉0·legacy old namespace UID GET-only는 구분한다. image523/host shadow544/source9·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다. P1-O3: source9/host544와 이미 공급한 원문·CNI·layout·키를 재사용한다. 남은 독립 Create fixed policy/native CRI·원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결하고, 공식 actual group/Pod selector→checked first whole/Owned를 검증한다. ARM 원래 CNI·키/source 준비와 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 usage/release·원장·Credit 비영 정산/다중 노드는 필수다. 이어 동일 설치 P2 공식 사용자·재시작/복구→P3 운영/runbook·RC·최종 전수 실행이다. first whole/GPU/반환/정산·첫 배포판 미완료다. 같은 승인 재질의·완료 공급/회전 반복·fixture/GET/ACK/Pod 종료를 권위로 해석·Unknown/Credit/slot 강제 해제·새 프로젝트 우회·선택 기능/종료 조건 축소0이다.

## v0.544 이력 — 양 노드 불변 새 prefix 보존

[현재 상태](../../design/status.md)/[실제 설치·경계](../../design/runtime-coherent-host-supply-v0544.md)/[검증](../../evidence/runtime-coherent-host-supply-v0544-2026-10-11.json). 양 노드 새 prefix `/var/lib/gpu-platform/runtime-pilot-bea9163d28b56364c13a7fce785b2fc7`·payload699/CLI27/layout29와 AMD CNI6을 보존한다. 기존 user archive/native key2는 host536 prefix 그대로 재사용·새 키 생성/자격 복사0이다. 승인3-cap/hostPID/Unconfined/RO host root/RW exact parent·CPU Pod2/deny-all 정책2만 원래 UID 조건으로 정리·stage 빈 상태·원래 source231/layout29/키2/capsule14·10/parent/link/mount 독립 재검증했다. raw 비밀 출력/전송·보존35DB/old pilot/수동 DB 접촉0이다.

PID1 private socket의 kernel peer/pidfd 및 원래 infrastructure3/binding2는 진단 읽기다. 진단 FD는 닫혔고 persistence unit은 별도 연결·원래 native lifetime lease/caller namespace로 채택0이다. image523/host shadow544/source8 old536 binding·source CAS0다. same-issuer fixture read token2만 1시간·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다. 제품/Secret/node/helper·공식 TLS 사용자/Credit 전후 유지·관련1,573 통과·전체15,779 수집만이다. 다음은 same-ID source8→9/retained original FD·조건부 원복/actual selector→first whole/GPU/반환/중앙 비영 정산→동일 P2→P3이며 첫 배포판 미완료다. 완료 공급 반복/같은 승인 재질의/Unknown 강제 해제0이다.

## v0.543 이력 — 실제 native 키 보존·원래 UID 정리

[최신 상태](../../design/status.md)/[계약·검증](../../design/runtime-native-journal-key-preparation-v0543.md)/[증거](../../evidence/runtime-native-journal-key-preparation-v0543-2026-10-11.json). AMD 기존 prefix `/var/lib/gpu-platform/runtime-pilot-cdb7d5ee61934db68708d5eb723487de/keys/`에 sandbox.key/gpu.key를 root0600/raw32·디렉터리0700로 생성했다. 원문은 host에만 보존·개발 호스트 전송/출력0·기존/부분 디렉터리 자동 재생성/채택/삭제0이다. 독립 RO helper로 원래 UID Pod/정책 정리 전후 같은 inode/SHA와 기존 loader 호환을 확인했다. 키 생성/Pod 부재는 GPU 권위/반환이 아니다.

기존 Rancher·동일 승인3-cap/hostPID/Unconfined/RO host root/RW exact parent CPU Pod1/deny-all 정책1 범위·원래 UID 정리·RBAC/privileged/hostNetwork/제품 rollout/원래 source 자격 변경0이다. source4/revision8 공식 TLS GET/CNI6/원본 Calico 자격/layout29/source231/capsule45+manifest1·실제 anchor/interpreter/CLI/shim static pin·제품4/Secret/API·DB Pod/두 node UID·boot/helper 전후 유지다. 실제 caller incarnation/namespace 채택·GPU/CNI 실행/daemon/kubelet 신호/BPF·수동 DB/보존35DB/old pilot 접촉0이다. 사용자/Credit TLS API 이번 검사0·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다.

source1492 중 기존1/신규1·다른 기존1490/native70·SQL/lock63·원본11/frozen45/서명 이력·직전 private1288 보존·새 /tmp DB 종료/자체 잔존0이다. image523/host536/source8 유지·code539..543 coherent 설치 미완료다. 다음은 남은 fixed/native/원래 infrastructure/caller FD→coherent/source current 연결→actual selector·한 retained manager/primary/kubelet FD/조건부 원복→first whole/Owned이며 P1 GPU/반환/비영 정산/P2/P3/첫 배포판 미완료다. 같은 승인 재질의·완료 공급/회전 반복·Unknown 강제 해제0이다.

## v0.542 이력 — 같은 설치와 kubelet pods root pin 보존

[최신 상태](../../design/status.md)/[계약·검증](../../design/runtime-member-create-policy-v0542.md)/[증거](../../evidence/runtime-member-create-policy-v0542-2026-10-11.json). 기존 Rancher/승인 RO helper만 사용·새 fixture token/자격/범위 연장0이다. 제품4 UID/spec/Ready1·Secret hash/API·DB Pod/두 node UID·boot/helper 전후와 AMD host536 파일46/payload metadata697/device mapping1/CDI3/binary·driver pin·양 노드 configz/원래 pods root pin을 확인했다. 진단 Pod/native RPC는 사용자 정책/권위가 아니다. 이번 source/사용자/Credit TLS API 재검사0·host write/새 자원/source CAS/CNI 실행/group·예약/GPU/kubelet 신호/BPF/수동 DB·보존35DB·old pilot 접촉0이다.

image523/host536/source8 유지·code539..542 coherent 설치 미완료다. 다음은 fixed policy/native/journal/caller/anchor·원래 infrastructure PID1/FD lease→필요한 coherent/source current 연결→actual selector·한 retained original manager/primary/kubelet FD/조건부 원복→checked first whole/Owned다. current/host/CNI 영향을 기존 승인과 대조·같은 승인 재질의/완료 공급·회전 반복/준비 전 SELF probe·Unknown0·만료 `2026-10-11T15:08:20.940314Z` 연장0이다. partial/Unknown 자동 채택·재전송·해제0·GPU/반환/기존 비영 정산·P2/P3/첫 배포판 미완료다.

최종 관련1110 통과·전체15751 수집만이다. source1491 중 기존1/신규2·다른1488/native70·SQL/lock63·원본11/동결45/서명 이력·직전 private1218 보존·새 /tmp DB 종료/자체 잔존0이다.

## v0.541 이력 — 같은 설치·현재 설정과 원래 FD 경계

[최신 상태](../../design/status.md)/[계약·구현](../../design/runtime-member-sandbox-policy-v0541.md)/[증거](../../evidence/runtime-member-sandbox-policy-v0541-2026-10-11.json). 기존 Rancher/v539 fixture 읽기 token2 재사용·새 자격/범위 연장0이다. 같은 승인 RO helper에서 AMD host536 파일46/payload metadata697·원래 device/driver pin·양 노드 configz와 source4/revision8 공식 TLS GET/CNI6/원본 Calico 자격/layout29를 대조했다. 제품4/Secret/API·DB Pod/두 node UID·boot/helper·공식 TLS 사용자 전후 보존이다. host write/새 자원/source CAS/CNI 실행/group·예약/GPU/kubelet 신호/BPF/수동 DB/보존35DB/old pilot 접촉0이다. SQL001..062/lock/native70/원본11/동결45/서명 이력/직전 private1165 보존·새 /tmp fixture 종료/자체 잔존0이다.

image523/host536/source8 유지·coherent code539/540/541 미설치다. member recipe/base 후보·기존 static/공급 원문은 재사용하되 실제 실행 선언/권위로 소급 채택0이다. 다음은 남은 Create/native/원래 infrastructure PID1/FD lease·actual selector·한 retained original manager/primary/kubelet FD/조건부 복구→checked first whole/Owned다. current와 host/CNI 영향을 기존 승인과 대조·같은 승인 재질의0·만료 `2026-10-11T15:08:20.940314Z` 연장0이다. partial/Unknown 자동 채택·재전송·해제0·실제 GPU/반환/기존 비영 정산·P2/P3·첫 배포판 미완료다.

## v0.540 이력 — 같은 설치·source와 읽기 증거 보존

[최신 상태](../../design/status.md)/[계약·구현](../../design/runtime-independent-input-preflight-v0540.md)/[증거](../../evidence/runtime-independent-input-preflight-v0540-2026-10-11.json). 원래 Rancher와 v539 fixture 읽기 token2를 재사용·새 자격/범위 연장0이다. 같은 승인 RO helper에서 AMD host536/current node-runtime metadata와 source4/revision8의 공식 TLS GET/CNI6·원본 Calico 자격/layout29/빈 구조를 대조·host write/새 자원·source CAS/CNI 실행·GPU/kubelet 신호/BPF0이다. 제품4 UID/spec/Ready1/API·DB Pod/Secret hash/두 node UID·boot/helper·Draft1/placement1/scope5/policy2/Credit은 전후 보존이다. SQL001..062/uv.lock/원본11/동결45/native70/서명 이력/직전 private1110 보존·보존35DB/old pilot/수동 DB 접촉0·새 /tmp fixture 종료/자체 잔존0이다.

현재 product image523/host package536/source8을 보존한다. code539/540은 아직 coherent host 설치되지 않았다. 준비한 private actual static 입력은 불완전하고 원문/pause 공급539는 과거 실제 검증으로 재사용한다. 기존 API sandbox/name/UID는 미래 LWS 정책/실행 권위가 아니다. partial·Unknown을 자동 채택/재전송/해제하지 않는다. 다음은 남은 독립 opaque/native·원래 infrastructure PID1/FD 협력·actual selector→retained original manager/primary/kubelet FD/조건부 복구의 checked first whole/Owned다. current와 host/CNI 영향을 기존 승인과 대조하고 같은 범위는 재질의하지 않는다. scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다. 실제 GPU/독립 반환/기존 비영 정산·P2/P3·첫 배포판 미완료다.

## v0.539 이력 — 보존 사용자 원문과 원래 UID 정리

[최신 상태](../../design/status.md)/[현재 원문·검증](../../design/runtime-readonly-image-inputs-v0539.md)/[증거](../../evidence/runtime-readonly-image-inputs-v0539-2026-10-11.json). 실제 양 노드의 기존 prefix `/var/lib/gpu-platform/runtime-pilot-cdb7d5ee61934db68708d5eb723487de/images/`에 `approved-user-amd64.tar` 또는 `approved-user-arm64.tar`를600/root·O_EXCL·fsync 공급했다. 기존 v507 원문·pause·source8/CNI와 archive의 실제 inode/hash를 보존한다. 재전송/덮어쓰기·partial 채택/자동 재시도하지 않는다. 임시 Pod2/정책2는 원래 UID 조건으로 정리했고 independent RO full readback을 완료했다. 부재는 물리 반환 권위가 아니다.

기존 승인3-cap/hostPID/Unconfined/RO host root/RW exact parent 범위다. 새 권한/observer·cache/import·kubelet 신호/BPF/GPU·수동 DB/보존35DB/old pilot 접촉0이다. Secret/제품/노드·Draft/placement/Ready scope5/policy2/Credit 보존·fixture1시간 읽기 token2만 새 준비·제품/Rancher/CNI 자격 회전0·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다. image523/host536/source8 유지·verifier539는 operator-side뿐이며 coherent 새 설치는 아직 없다. 다음은 원문 재사용·coherent 보정/독립 입력/실제 selector·retained manager FD의 first whole/조건부 복구/Owned다. 같은 범위 재승인은 요청하지 않는다.


## v0.538 이력 — private 기동 자격과 재시작 경계

[최신 상태](../../design/status.md)/[현재 입력·검증](../../design/runtime-startup-credentials-current-v0538.md). 기존 Rancher 자격은 새 `/tmp/gp538.162Wssdf/bootstrap-credentials`의 private0700/파일0600에 원래 bytes로 추출했다. 새 자격 발급·회전·host staging은 없다. 비밀을 출력/커밋하지 말고 효과 직전 현재 subject/access/scope를 기존 bootstrap으로 확인한다. materializer의 부분 출력은 보존·재시작/채택 거절이며 artifact `--verify` 성공을 새로운 권위/lease로 취급하지 않는다.

제품4·API/DB Pod/Secret·두 node/boot/helper·host536/source8/CNI6와 원문231·bpffs mount/pin을 보존했다. host write/S1/daemon/kubelet 신호/BPF/GPU/Unknown release0·보존35DB/old pilot DB 접촉0이다. 같은 승인 범위의 다음 작업은 반복 승인 없이 진행한다. scope 만료 `2026-10-11T15:08:20.940314Z`는 연장하지 않았다. 다음은 완전한 정적 실행 입력과 actual selector를 준비한 retained manager의 first whole/조건부 복구·Owned다.

## v0.537 이력 — 원래 Canal 입력 공급과 source8 실제 연결

[계약·구현](../../design/runtime-canal-inputs-source-binding-v0537.md)/[실제 source/CNI·최종 회귀](../../evidence/runtime-canal-inputs-source-binding-v0537-2026-10-11.json). 기준 `29ba490` / v0.536 / schema062다.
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

[계약·구현](../../design/runtime-private-layout-host-supply-v0536.md)/[실제 두 노드·최종 회귀](../../evidence/runtime-private-layout-host-supply-v0536-2026-10-11.json). 기준 `7391bef` / v0.535 / schema062다.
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

[계약·구현](../../design/runtime-kubelet-annotation-contract-v0535.md)/[실제 읽기·로컬 회귀](../../evidence/runtime-kubelet-annotation-contract-v0535-2026-10-11.json). 기준 `713ebfe` / schema062다.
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

[계약·구현](../../design/runtime-cri-policy-authoring-v0534.md)/[로컬·실제 읽기 검증](../../evidence/runtime-cri-policy-authoring-v0534-2026-10-11.json).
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

[계약·구현](../../design/runtime-member-input-preflight-v0533.md)/[로컬 검증](../../evidence/runtime-member-input-preflight-v0533-2026-10-11.json).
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

[공급·계약·영향](../../design/runtime-current-guard-host-supply-v0532.md)/[실제·로컬 검증](../../evidence/runtime-current-guard-host-supply-v0532-2026-10-11.json).
기준 `bc52b45` / schema062·source1480 변경0이다. installed host527에 없던 개발528/529 기동 사전 검사를 기존 offline 경로로 양 노드에 실제 설치·원래 UID 정리 후 readback했다.
새 prefix는 `runtime-pilot-f08b9ecbfab824c91bf9c0d8f4cf67ed`·source ID4의 공식 CAS6→7/replay/FIRST/current reopen4·old401×4/stale412×4가 통과했다. 등록/빈 retained·ACK0/session0은 native allocation/fence 권위가 아니다.
관련128 수집/실행/통과·전체15,238 수집만·제품 image523/제품4/Secret/DB·scope/Credit 보존이다. first whole/Owned/GPU/반환/비영 중앙 정산·첫 배포판 미완료다.
다음 P1-O3는 이번 prefix/source7을 그대로 사용해 독립 나머지 opaque/native·실제 group/Pod selector·원래 manager FD/조건부 복구→한 retained owner의 checked first whole/Owned→GPU/기존 정산·멀티노드→같은 P2 사용자/복구→P3 RC/최종 전수 실행이다. 공급/rollout 반복·동일 승인 질의·Unknown 강제 해제0이다.

## v0.531 이력 — 실제 GPU device 거절 원인과 SELF 기동 순서 검증

[계약·실제 원인](../../design/runtime-device-policy-cause-v0531.md)/[검증](../../evidence/runtime-device-policy-cause-v0531-2026-10-11.json).
기존 승인13의 workstation1 전용 Pod에서 실제 device BPF를 읽었다. 상위4에는 program0·container leaf에는2가 있고 두 원문 모두 NVIDIA read/write를 거부한다. 실제 GPU open3 EPERM과 일치·충분한 원인이며 다른 LSM/driver 배제 증명은 아니다.
원래 view 복원·Pod1/정책1 original UID 정리·제품/Secret/DB·scope/Credit 보존·device filter/host/S1/kubelet/GPU/새 예약/source 변경0이다.
정식 parent→creator→원래 SELF→daemon/owner 순서와 실패 시 재기동 거부의 신규5 포함 관련349 수집/실행/통과·전체15,238 수집만이다. 실제 SELF 배치/GPU 접근·first whole/Owned/물리 반환/비영 중앙 정산·첫 배포판은 미완료다.
다음 P1-O3는 개발529 coherent 설치 조합/독립 opaque·native/source·실제 group/Pod selector·원래 manager FD 준비→한 retained whole owner의 checked first/조건부 원복·Owned→실제 GPU/기존 정산·멀티노드→같은 P2 사용자/복구→P3 RC/최종 전수 실행이다. 같은 승인 반복 질의·일회성 SELF probe·장치 필터 우회0이다.

## v0.530 이력 — 승인13의 실제 전달과 원래 FD 준비 검증

[최신 상태](../../design/status.md)/[계약·실제 영향](../../design/runtime-native-parent-envelope-acceptance-v0530.md)/[검증](../../evidence/runtime-native-parent-envelope-acceptance-v0530-2026-10-11.json).
추가7 변경분 승인·workstation1 실제13-cap 전달과 원래 kubelet/primary FD 준비·원복을 검증했다. GPU 장치 open EPERM·실제 first whole/GPU/반환/비영 정산은 미완료다.
관련111 수집/실행/통과·전체15,233 수집만·source1480 변경0·원래 UID 정리·제품/DB 보존이다. 동일7 재승인 없이 device 접근/기존 creator·S1 순서→P1 실제 수용→같은 P2→P3/전수 실행으로 진행한다.

## v0.529 이력 — FIRST native 사전 검사와 전환·bind 이전 거절

[계약·경계](../../design/runtime-kubelet-native-preflight-v0529.md)/[검증](../../evidence/runtime-kubelet-native-preflight-v0529-2026-10-11.json).
개발529 FIRST floor 검사 미설치·이번 actual cluster/host 작업0이다. 마지막 실제528의 installed image523/host527/source6/prefix ca632d9a3a1521010abe57a6206b9fe0와 현재성을 혼동하지 않는다.
추가7 cap 승인 응답 없음·부여0·새 예약/노드 전환0이다. 기존6은 이미 실제 검사했고 동일 범위 재질의0·새효과 전 current환경/권한/UID/boot/FD 재확인 필수다.
로컬 시험은 새 `/tmp/gp529.2iUqG1Tm`만 사용·execution-host fixture PG 잔존0·private94/history/원본11/frozen45 보존·보존35DB/old pilot 접촉0이다. resource FD/read/close는 실제 native/GPU/물리 반환 수용이 아니다.

## v0.528 이력 — 실제 native capability 차이 확인과 S1 이전 거부

[현재 계약·경계](../../design/runtime-native-launch-envelope-v0528.md)/[검증](../../evidence/runtime-native-launch-envelope-v0528-2026-10-11.json).
현재 installed prefix는 양 node `/var/lib/gpu-platform/runtime-pilot-ca632d9a3a1521010abe57a6206b9fe0`·source4 revision6·host Python527/제품 image523이다. 개발528 검사 미설치·native/state/netns 아직 부재다.
실제6-cap Pod의 CapEff/Prm/Bnd는 모두 기존6만 있다. CHOWN/DAC_OVERRIDE/FOWNER/KILL/SETGID/SETUID/MKNOD7 추가0·새 permission delta 미확정이다. 임시 Pod1/NetworkPolicy1은 original UID 조건 정리·제품4 spec/Ready·node UID/boot/helper 보존이다.
`/tmp/gp528.CPTFVO48`는 민감 원문·후보·비공개 CLI 결과의 private root다. 비밀 출력/커밋0·직전private371/history/원본11/frozen45 보존·보존35DB/old pilot 접촉0이다. PID/candidate/ACK/GET 부재를 native 권위·물리 반환으로 채택하지 않는다.

## v0.526 이력 — 현재 installed 조합과 source 복구 기준

[설계·실제 계약](../../design/runtime-current-host-source-supply-v0526.md)/[검증](../../evidence/runtime-current-host-source-supply-v0526-2026-10-11.json).
양 node current prefix는 `/var/lib/gpu-platform/runtime-pilot-d0e785662b8e6d26fbddc00ecc0ed9e0`·source4 current revision5다. 임시 설치2/source1 Pod와 정책은 original UID로 정리했고 source loader4는 정리 후 current reopen을 검증했다.
기존 AMD capsule10→11/source119+28=147·ARM capsule6→7·원래 parent/mount/link pin/defaults inode·bytes/99 부재·빈 stage를 보존한다. 옛 source/token 파일·Gap·Unknown·역사적 서명 삭제0·새 epoch로 과거 물리 반환 소급 증명0이다.
operator는 임시 emptyDir만·Pod 부재를 민감 byte 물리 삭제 증거로 쓰지 않는다. 만료 TEST access token은 같은 issuer/key/subject1시간 token으로 읽기 재검증·scope 만료/권한·제품 OIDC 자격 변경0이다.
actual manager first/whole endpoint/Owned recovery는 아직 미완료다. 다음은 같은 승인 workstation1 범위에서 효과 직전 original FD/current/feature/공유 Pod 영향→checked first whole/조건부 UID/inode/bytes 원복·Owned 수용이다. 새 PID 검색/whole RKE2/containerd/GPU 재시작/보존35DB·기존 pilot DB 접촉/Unknown 강제 해제0이다.

## v0.525 이력 — 생성 파일 pin과 metadata 복구 분리

[설계·계약](../../design/runtime-termination-mount-v0525.md)/[검증](../../evidence/runtime-termination-mount-v0525-2026-10-11.json).
Create/Start는 원래 FD·현재 Pod/log path 신원을 재검사한다. Pod/log 부재 후 Owned/result/read/worker 재시작·자기 FD close에는 새 생성 permission을 요구하지 않는다.
whole owner 손실은 기존 signed S1/Owned 심사로 복구·원문/Unknown 보존·Create/Start 재전송/새 file authority 재포획0이다. unlink/chmod 후 metadata close는 물리 반환·예약/Credit 해제 증거가 아니다.
실제 image523/기존 capsule10/source119/defaults·99 부재·빈 stage 보존·개발525 미설치다. 다음은 승인 workstation1 coherent first whole/조건부 original UID/inode/bytes 원복·Owned endpoint 수용이며 전체 RKE2/containerd/GPU 재시작·보존35DB/기존 pilot DB 접촉0이다.

## v0.524 이력 — 부모 manager와 현재 member 해석 연결

[설계·계약](../../design/runtime-manager-member-resolution-v0524.md)/[검증](../../evidence/runtime-manager-member-resolution-v0524-2026-10-11.json). 기준 `240ba3a` / schema062·actual 제품 image523 유지다.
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

[설계·공급·경계](../../design/runtime-product-manager-supply-v0523.md)/[검증](../../evidence/runtime-product-manager-supply-v0523-2026-10-11.json).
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

[설계·계약](../../design/runtime-kubelet-manager-v0522.md)/[검증](../../evidence/runtime-kubelet-manager-v0522-2026-10-11.json).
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

[설계·계약](../../design/runtime-kubelet-fd-custody-v0521.md)/[검증](../../evidence/runtime-kubelet-fd-custody-v0521-2026-10-11.json).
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

[설계·계약](../../design/runtime-kubelet-recovery-v0520.md)/[검증](../../evidence/runtime-kubelet-recovery-v0520-2026-10-11.json).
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

[설계·계약](../../design/runtime-host-owned-cri-worker-v0519.md)/[검증](../../evidence/runtime-host-owned-cri-worker-v0519-2026-10-11.json).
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

[설계·계약](../../design/runtime-host-owned-cri-v0518.md)/[검증](../../evidence/runtime-host-owned-cri-v0518-2026-10-11.json).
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

[설계·계약](../../design/runtime-current-member-resolution-v0517.md)/[검증](../../evidence/runtime-current-member-resolution-v0517-2026-10-11.json).
새 최초 기동의 중앙 resolution은 **NewAdmission 읽기**다. stopped/철회된 원래 실행의 Owned 복구에 새 current binding을 발급하는 데 사용하지 않는다.
그 경우 기존 원래 signed CPU/GPU/S1/ref·최초 wire/CID·현재 actor/중앙 Owned를 재검사한다. 새 source/key/상태 권위로 원래 이력이나 누락을 대체하지 않는다.
승인 host cgroup-view 앞에서는 실제 현재 SELF pidfd와 cgroup 이외 신원을 확인·entry 뒤 기존 전체 actor 검사는 그대로 필수다.
private 입력·operator/Kubernetes credential/CA 교체, Pod/owner/runtime/404·central-after 변경은 효과 전에 중단·timeout/404로 Unknown을 해제하지 않는다.
private `/tmp/gp517.KbrZzABb` 원문/JUnit/hash 보존·관련 fixture PG 종료/제거·보존35DB/기존 pilot DB/실제 cluster/host/GPU 접촉0이다.
다음 전체 endpoint 프로세스 signed Owned 조회/중지 복구는 아직 미완료다. dispatch flock 보유 상태에서 외부 worker에 같은 lock을 재요구하지 않는다.
같은 승인 범위는 재질문하지 않고 actual 전 현재 UID/boot/권한·coherent artifact·영향/조건부 원복을 대조한다.

## v0.516 이력 — 최초 Run 분리·기존 내구 원문/Unknown 경계 유지

[계약](../../design/runtime-deferred-run-v0516.md)/[검증](../../evidence/runtime-deferred-run-v0516-2026-10-11.json).
first Run은 인증된 원래 ingress/current Pod·독립 opaque 뒤 기존 S1에 최초 bytes를 보존한다. 재시도·새 store/키·Unknown 해제는 없다.
worker 재시작·v515 별도 프로세스 raw reopen과 전체 endpoint 프로세스 복구는 구분한다. 후자는 아직 미완료다.
private `/tmp/gp516.VZIQHO1R` 최종 원문/실패/receipt/JUnit/hash 보존·보존35DB/기존 pilot DB·actual cluster/host/GPU 접촉0이다.
같은 승인 범위는 재질문하지 않고 actual 전 현재 UID/boot/권한·전체 입력/coherent artifact·영향/조건부 원복을 확인한다.

## v0.465 이력 — 생성과 Owned 정리 분리·whole-owner 보존

[설계](../../design/runtime-kubelet-owned-v0465.md)/[검증](../../evidence/runtime-kubelet-owned-v0465-2026-10-08.json).
same-owner Owned는 생성 source 없이 원래 signed node/central permission/socket·creator를 재검사한다. missing consumed node는 미발행 빈 metadata가 아니다.
retiring은 새 생성/시작을 차단하는 process-local latch·durable native history는 기존 journals만이다. Unknown/유실 뒤 latch 재설정/new owner 생성 없음이다.
정리/상태는 fresh Owned 심사·cache/자동 retry0·outer lease는 native daemon IO 전에 해제·ACK는 물리 반환/정산이 아니다.
close는 metadata만·borrowed handles/native/source/예약/Credit/slot 유지·whole-owner signed 복구 연결은 다음 필수다.
actual cluster/host 설치/제품DB/GPU/source/key/자격 접촉·변경0·image/node455 유지·기존 pilot/새 설치457/source458/scope459 보존이다.
private `/tmp/gp465.vUqsGydb` 실패/원문/JUnit/audit 보존·추가 중앙 시험 DB는 새 /tmp PG만·보존35DB0·SQL/lock63/원본11/frozen45/history/직전19 보존이다.
actual 전 scope TTL/UID/boot/권한·primary endpoint/두 artifact/CNI·NP 대조·부분15-method server primary 설치 없음이다.
전역 영향/롤백 별도 한정·NET_ADMIN/NET_RAW 미답변/적용0·동일 기존 승인 재질문 없음이다.

## v0.464 이력 — fresh scoped 조회와 Unknown/Owned 경계

[설계](../../design/runtime-kubelet-queries-v0464.md)/[검증](../../evidence/runtime-kubelet-queries-v0464-2026-10-08.json).
active query는 같은 original lock/current/socket/source를 IO 전후 확인·응답 캐시/자동 retry 없음이다.
미발행 빈 metadata만 허용·원래 Run 응답 유실/failed/Unknown은 빈 목록으로 바꾸지 않는다.
native 상태/Ready/이미지·목록 부재는 GPU 반환/fence/정산 권위가 아니다. 철회/Unknown 상태·Stop/Remove는 기존 Owned 경로 연결이 다음이다.
close는 metadata만·borrowed handles/native/source/예약/Credit/slot 유지·whole-owner loss는 기존 signed 복구다.
actual cluster/host 설치/DB/GPU/source/key/자격 접촉·변경0·image/node455 유지·기존 pilot/새 설치457/source458/scope459 보존이다.
private `/tmp/gp464.LeKtPm7o` 원문/실패/JUnit/audit 보존·PG 필요 없음/보존35DB0·SQL/lock63/원본11/frozen45/history/직전44 보존이다.
actual 전에 scope TTL/신원/권한·effective primary endpoint/두 artifact/CNI·NP를 확인·부분11-method server primary 설치 없음이다.
전역 변경은 기존 Pod 영향/롤백 별도 한정·NET_ADMIN/NET_RAW 추가 미답변/적용0·기존 승인 재질문 없음이다.

## v0.463 이력 — ingress 상속 custody·확정 응답과 Unknown 구분

[설계](../../design/runtime-kubelet-ingress-v0463.md)/[검증](../../evidence/runtime-kubelet-ingress-v0463-2026-10-08.json).
사전 고정 원래 kubelet/Go child pidfd·creator socketpair를 같은 실행에 한 번 retain한다. 재생성/re-enrollment로 failed 포트를 복구하지 않는다.
client 응답 유실은 원래 확정 metadata/current로만 재조회한다. 원래 native RPC 유실/whole-owner loss는 기존 Unknown/signed Owned 복구 경계다.
close는 채널만·borrowed pidfds/native/source/예약/Credit/slot은 보존한다. 신호 중단은 같은 FD의 읽기 관측만 bounded 재검사하며 native/Send 재발행0이다.
이번 actual cluster/host 설치/DB/GPU/source/key/자격 접촉·변경0·image/node455 미재배포다. 기존 pilot/새 설치457/source458/scope459 보존이다.
private `/tmp/gp463.csFU6lwp` 실패/JUnit/stack/trace/최종 audit는 보존한다. PostgreSQL 필요 없음·보존35DB0·SQL/lock63/원본11/frozen45/history/직전16 보존이다.
다음 실제 전환 전 scope TTL/신원/권한·effective primary endpoint/두 node artifact/CNI·NP를 대조한다. 현재3-method ingress를 primary로 설치하지 않는다.
전역 RKE2/containerd 변경은 기존 Pod 영향과 롤백을 별도로 한정한다. NET_ADMIN/NET_RAW 추가 미답변·적용0·기존 승인 재질문 없음이다.

## v0.462 이력 — 단계별 실행은 같은 원래 custody에 한정

[설계](../../design/runtime-kubelet-stages-v0462.md)/[검증](../../evidence/runtime-kubelet-stages-v0462-2026-10-08.json).
새 조정기 prepare/Run/Create/Start는 같은 owner/lease/source/socket을 보존한다. 응답 유실에 새 객체/프로세스로 RPC를 재발행하지 않는다.
부분 단계 worker restart는 확장하지 않았고 whole-owner 복구는 기존 signed custody/Owned 경로다. close는 metadata만 정리하며 native/GPU/Unknown을 해제하지 않는다.
이번 cluster/host/DB/source/key/자격 변경·접촉0·actual image/node455 유지다. 기존 pilot/PVC/source437/S1과 새 설치457/source458/scope459는 그대로다.
private `/tmp/gp462.xoBSXPyd`의 실패/최종 terminal·JUnit/수집·audit를 보존한다. DB 시험 필요 없음·보존35DB0·SQL/lock63/원본11/frozen45/native62/history 보존이다.
다음 실제 kubelet/CRI lifecycle·클러스터 CNI/NP/원래 native 연결이다. 노드 endpoint 전환은 기존 Pod에도 영향을 줄 수 있으므로 private prefix/독립 namespace 승인과 구분한다.

## v0.459 이력 — 새 scope/권한 보존·worker 원래 설정 복구

[설계](../../design/runtime-independent-scope-v0459.md)/[검증](../../evidence/runtime-independent-scope-v0459-2026-10-08.json).
새 설치457에 scope `64f17ede-d18e-42d5-9ec4-382f2f68e2fd`·namespace `gpu-platform-p-e120bd32-64f17eded18e` UID `6d8c4626-4500-4604-a9e7-3f9e8c0c2d8a`·Queue `gp-serve-64f17eded18e` UID `56659bf1-4e7c-4498-95af-2312f8863f6e`를 만든 상태로 보존한다.
11개 제품 소유 객체/Ready3·TTL12시간·Pod0이다. namespace/default-deny/권한 spec은 확인했지만 실제 packet enforcement/user GPU 실행 수용은 아니다.
새 scope worker만 CAS pause→official owner11객체→원래 full spec/replica1 복구·새 Pod `8d6b1fad-3953-4b52-a7c9-f72a585e11fd` Ready/restart0이다. API/나머지2worker 원래 Pod UID는 같다.
Rancher owner kubeconfig는 개발 호스트 FD에만 둔다. 제품 SA 광역 create·원격 listener·DB HBA 변경0·기존 scope-worker 역할 native TLS/password를 재사용했다.
진단용600초 SA 토큰은 최초 미검증2/최종 native 검증2다. 메모리/stdin·임시 devshm0600에서만 사용하고 제거했다. 실제 사용자/worker 자격·원문 권위로 재사용하지 않는다.
원래 임시 DB relay PID379962만 SIGTERM·original session29681 terminal0/부재/listener 종료·owner proxy/dir0이다. SQL 재전송·unknown spawn 재발행·host/GPU/user workload 신호0이다.
private `/tmp/gp459.yhodGmnr`의 owner plan/receipt·history·각 terminal/예비 실패/현재성/JUnit·100 refs와0600 DSN/토큰을 보존한다. 기존 issuer token 갱신만 있고 signing key·DB/source key rotation0이다.
기존8자원·source4377파일/신규 source28파일·두 node/helper·old Unknown 예약/hold1·중앙 공통 집계 보존·SQL/lock63/원본11/frozen45/native62/history/458 private106/보존35DB0이다.
다음 이 scope의 signed first host bootstrap/원래 native/source 연결·actual GPU/비영 LWS 정산/멀티노드→same P2/P3/RC다. 완료한 scope/키 공급을 반복하지 않는다. 첫 배포판 미완료다.

## v0.458 이력 — 새 출처 보존·임시 자격 정리·기존 pilot 그대로

[설계](../../design/runtime-independent-sources-v0458.md)/[검증](../../evidence/runtime-independent-sources-v0458-2026-10-08.json).
새 설치NS/DB·archive/API/worker는457/image455다. 기존 product/systemNS/두 node/boot/helper/host parent/S1/source437/Unknown 예약·hold1은 보존한다.
workstation1에 새 allocation material/source1쌍·세 release material/source3쌍·새 설치 public CA를 보존했다. 네 키/토큰은0600 host private leaf뿐이며 raw/fact/outbox0이다.
임시 Pod UID `9b798504-c594-44f3-94e1-a795440f24d1`/정책 UID `06697c93-937c-4424-9bdd-3908d1136ff5`만 조건부 삭제했다. emptyDir operator copy 부재·source/CA/hash 보존을 actual 확인했다.
`/var/lib/gpu-platform/runtime-source-stage-v0458`는 비어 있고 unmounted인 host mountpoint로 남았다. 비밀/원문 없음이며 자동 recursive 삭제·secure erasure 보장을 하지 않는다.
private `/tmp/gp458.fcvS3ygb`의0700/0600 coordination history/원래 실패·성공 terminal/로그/JUnit/UID·104 refs를 보존한다. 같은 material/key/body 등록 replay만 수용했고 실제 응답 유실 복구는 별도 미검증이다.
원래 source437 키/token/outbox7파일·8자원 UID/full spec·Secret hash·중앙 RO 전후 공통 집계 동일이다. 기존 Unknown의 과거 복구나 native 반환 완료로 해석하지 않는다.
이번 old resource/DB·S1/unit/daemon/kernel/GPU/NET/RBAC 변경0·보존35DB 접촉0·관련348 pass다. 다음 새 원래 사용자 실행·실제 authority/GPU/LWS 정산/멀티노드→same P2/P3/RC다. 첫 배포판 미완료다.

## v0.457 이력 — 기존 pilot 보존·신규 설치 복구 기준

[설계](../../design/runtime-independent-install-v0457.md)/[검증](../../evidence/runtime-independent-install-v0457-2026-10-08.json).
새 제품NS `gpu-platform-pilot-release-v0457` UID `d3d9de5e-9e19-42fb-97f1-72c7bd901433`, 시험NS `gpu-platform-pilot-trial-v0457` UID `69aa9e7b-89c3-406b-ac02-37d2b5ceafbe`다.
새 DB PVC UID `bb330664-f5fd-4670-b190-2d0438810b2b`/5Gi, archive UID `f6b0fb99-1149-427b-9fb1-1523114bad11`/1Gi Longhorn·Bound이다. 둘 다 보존하며 자동 uninstall/정리하지 않는다.
fresh TLS/DB roles/OIDC/tenant·기존 image455 캐시를 사용한다. 신규 in-cluster PG/TLS 역할 수용이지 외부 managed DB HA/backup/RPO/RTO 수용이 아니다.
기존 product/systemNS·두 노드/helper/host parent·source437/key/token/outbox/네 S1·old DB/archive/Unknown·Credit는 그대로다. 기존8자원/중앙 RO 공통 집계 전후 동일을 확인했다.
same-install은 새 설치의 P1→P2→P3 안에서 유지한다. 기존 Unknown 원문 부족을 신규 설치 선행조건으로 반복하지 않지만 원래 Unknown을 해제/복구 성공 처리하지 않는다.
private `/tmp/gp457.terkdhpc`의0700 bundle/bundle-current/bundle-recovery·0600 inputs/history/로그/UID를 보존한다. 최초 exit2 migration과 수정된 별도 exit0 Job을 구분하며 timeout으로 Job을 삭제/재발행하지 않는다.
Job TTL은 기존3600초다. live 객체의 장기 보존 보장은 없으므로 원래 terminal/log/UID 이력을 먼저 보존했다. 직접 cleanup0·DB/archive 원문 보존이다.
initial scope worker exit1/restart1/current Ready를 기록한다. worker Ready는 실제 사용자 프로그램 처리·whole-host 재시작/복구/GPU 정산 수용과 다르다.
다음 새 설치의 원래 authority/GPU/LWS 비영 정산→전체 사용자 여정→backup/restore/운영/RC 수용이다. 보존35DB 접촉0·첫 배포판 미완료다.

## v0.456 이력 — 원래 Unknown 복구 입력 경계

[설계](../../design/runtime-original-unknown-gate-v0456.md)/[검증](../../evidence/runtime-original-unknown-gate-v0456-2026-10-08.json).
현재 두 node/API·worker 정상·actual image/node455 유지다. host 조합 승인 부족이 아니라 원래 실행의 적격 증거/current Credit gate다.
원래 Create Done/ApiAbsent/Cancel·Unknown 예약/hold1이며 중앙 allocation/release/usage/provenance/정산0이다.
기존 batch recovery·미발행 환불·Owned→새 admission 전환을 적용하지 않는다. native TLS RO Credit guard409다.
현재 중앙 원문 부재는 모든 외부 보존 원문 부재의 증명이 아니다. 원래 실행에 연결된 native/custody·signed 원문/provenance를 복구 입력으로 확보해야 한다.
새 source/key/epoch로 과거 Gap을 소급 증명하거나 SQL/timeout·새 tenant/project로 해제하지 않는다.
관련 기존4 pass·새 /tmp PG/합성 LWS·문서/증거 증분이며 실제 host/GPU/정산 복구는 미완료다. 보존35DB 접촉0이다.
입력이 없으면 같은 배포/권한/부재 확인을 반복하지 않는다. 대상/수용 경로 변경은 별도 결정이고 동일 host 승인 재질문은 없다.

## v0.455 이력 — actual 최신 prefix·원래 이력 보존

[설계](../../design/runtime-current-pilot-rollout-v0455.md)/[검증](../../evidence/runtime-current-pilot-rollout-v0455-2026-10-08.json).
actual API/worker image455/제품454·새 prefix `/var/lib/gpu-platform/runtime-pilot-ad9467ce714293ed08e9f559a3d12e86`/663 payload를 공식 설치했다.
installer Pod7863f446-30ac-430a-b4d9-f80161f8c9a0만 UID 정리했다. 네 original S1/log/prefix·433/436/452 capsule·source437 material/key/token/outbox·새 설치물 hash를 actual 대조했다.
system Pod/임시 stage 부재·새 S1/custody/daemon 없음이다. 원래 allocation/claim·GPU/fence/physical authority를 adoption/재구성하지 않았다.
Secret nonrelease/DB·역할/TLS/OIDC/archive·두 PVC 보존·rollout apply/rerun Pod/ReplicaSet/Deployment 동일·current TLS200이다.
actual gp_api TLS READ ONLY 전후 Unknown/hold1·적격0·usage/ledger0 동일이다. SQL/timeout·새 tenant/project 우회는 없다.
temporary 반입 자격 copies3만 삭제·원본/비공개 증거 유지·secure erasure/recovery 보장 없음이다. installed TEST dependency 실패381/3와 성공final384를 각각 보존한다.
관련 양쪽384 final pass·전체12,896 수집만·SQL/lock63·원본11/동결45/native62/history·454 private89·보존35DB0 유지다.
다음 original 충분한 native 증거/정상 복구/current 적격→v3 actual 집행/GPU 반환/비영 정산·claim 수용이다. byte 설치를 전체 host 복구/GPU 권위로 취급하지 않는다.

## v0.454 이력 — original claim CAS의 내구 복구·history 경계

[설계](../../design/runtime-gpu-claim-release-v0454.md)/[검증](../../evidence/runtime-gpu-claim-release-v0454-2026-10-08.json).
원래 owner/lease/native handles·같은 metadata→S1 잠금 아래 immutable intent/result를 보존한다. 새 owner의 빈 index를 adopt하지 않는다.
intent 전 소실은 claim 유지·intent 뒤 소실은 fresh native/중앙을 재검사한다. CAS 뒤 result 유실은 같은 original index의 interrupted batch만 복구한다.
missing 자체가 physical 반환은 아니다. foreign claim 하나라도 있으면 지우지 않는다. 완료 replay는 새 claim을 보존하며 stopped driver를 재기동하지 않는다.
최종 native readback에 지연이 있으면 central receipt 시간 경계를 다시 검사한다. 현재 권한·source·root/end/ALL driver 없이 미완료 CAS를 진행하지 않는다.
SQLite reopen은 same live owner 시험이며 whole-host 교체/actual 복구 수용은 다음이다. Unknown·Credit/quota/slot SQL/timeout 변경은 없다.
이번 actual 접촉/변경0·API/worker435·node452 제품451은 이전 v452 증거다. 보존35DB0·SQL/lock63·원본11/동결45/native62/history·453 private102 유지다.

## v0.453 이력 — fresh 중앙 receipt와 원래 claim 유지

[설계](../../design/runtime-settlement-receipt-v0453.md)/[검증](../../evidence/runtime-settlement-receipt-v0453-2026-10-08.json).
새 reader는 nonce/current/native-custody 전후/clock을 검사한다. 응답 유실이나 receipt 파일만으로 original claim/Unknown·Credit/quota/slot을 해제하지 않는다.
이 API는 같은 잠금 snapshot UoW의 비변경 읽기다. 기존 bridge CLI의 SERIALIZABLE SQL READ ONLY 및 파일 O_EXCL은 보존했다.
현재 source/head/reviewer 변화·원문/shape/binding 불일치는 deny다. 이미 내구 수용된 사실과 현재 native 실행 권한을 구분한다.
Credit는 native int64가 아니며 기존 numeric(38) 도메인을 유지한다. legacy Approved/metadata custody SHA를 실제 native 증명으로 adopt하지 않는다.
S1/journal intent/result·원래 claim CAS·durable 재시작/응답 유실 복구는 다음 구현이다. 이번 service object 재생성을 whole-owner 복구라고 보고하지 않는다.
이번 actual 접촉/변경0이다. API/worker435·node452 제품451·old source/key/outbox/S1을 보존한 v452 actual 기록과 local453을 구분한다.
SQL/lock63·원본11/동결45/native62/history·452 private59·보존35DB 접촉0·같은 승인 재질문/Unknown 우회 없음이다.

## v0.452 이력 — 새 immutable node prefix·기존 source 원문 보존

[설계](../../design/runtime-offline-node-current-v0452.md)/[검증](../../evidence/runtime-offline-node-current-v0452-2026-10-08.json).
최신 node prefix `/var/lib/gpu-platform/runtime-pilot-ecb79f9b9cc6d42c63b9fa2dcf2ae146`/659 payload를 공식 once-only 설치했다.
install intent/terminal/receipt를 보존한다. timeout이나 응답 유실로 미설치를 추정해 재실행하지 않는다. 기존 node436/source437를 adoption/덮어쓰기하지 않았다.
임시 Pod14659f22-ca57-4aa8-93ee-a6e81f288baf만 UID 조건부 삭제했고 stage files/system Pod 부재를 확인했다.
네 원래 S1/log/prefix·433/436 capsule·source437 material/key/token/outbox·새 설치물은 보존했다. 새 S1/custody/daemon·Unknown 해제 없음이다.
actual 중앙05:53:36/05:59:24 UTC Unknown 예약/hold1씩·적격0/usage·ledger0 동일이다. 정상 두 노드/API와 실행 적격/물리 반환을 구분한다.
다음 원래 Unknown custody/native 이력의 정상 복구/current 중앙 적격·설치한 v3 actual 집행/반환이다. SQL/lock63·원본11/동결45/native62/history·451 private166/보존35DB 접촉0을 유지한다.

## v0.451 이력 — original placement/idle·불확실 session 복구 경계

[설계](../../design/runtime-gpu-observer-boundary-v0451.md)/[검증](../../evidence/runtime-gpu-observer-boundary-v0451-2026-10-08.json).
driver는 기존 새 SELF의 pre-pin managed creator placement를 요구한다. 이미 pin한 owner를 이동/adopt하거나 root 예외를 추가하지 않는다.
unknown shutdown/종료 후 protected FD/VMA·incomplete idle은 latch하며 같은 driver 새 init은 불가다. claim을 해제하지 않는다.
committed raw만 기존 원래 source/current custody로 복구한다. 새 owner/key/epoch/session로 누락/반환을 만들지 않는다.
같은 actual UID/boot/helper/API·exec를 재확인한 뒤 latest SELF reader 성공이다. exec1/driver0/attach0/host·자격·DB·Unknown 변경0이다.
기존 node436 의존성 standalone reader를 공식451 배포/root device 접근·GPU 반환으로 표시하지 않는다. 다음은 공식 v3/current 중앙 적격·actual 집행이다.
SQL/lock63·원본11/동결45/native62/history·450 private162/보존35DB 접촉0을 유지한다. 같은 승인 범위는 재질문하지 않는다.

## v0.450 이력 — original driver/원문 복구와 실제 scope 재확인

[설계](../../design/runtime-gpu-physical-fact-v0450.md)/[검증](../../evidence/runtime-gpu-physical-fact-v0450-2026-10-08.json).
실제 원래 cluster/system namespace/node/boot/helper·기존 API Pod/Service와 system namespace exec 권한을 읽기 전용 재확인했다.
node exec/서비스·자원·자격·DB·Unknown 변경0이다. 중앙 source/allocation authority는 재검증하지 않았고 제품435/node436은 보존 이력이다.
원래 creator/library/function mapping/device inode가 바뀌거나 ALL query가 실패하면 fresh physical 원문을 발행하지 않는다.
닫힌 원래 driver에서도 committed raw만 기존 source/current 파일/claim/prefix로 복구한다. 새 key/epoch/owner로 과거 missing proof를 만들지 않는다.
v3 설치의 부분 original source는 creator slot에 먼저 보존한다. 설치/ACK로 claim·예약·Credit/quota/slot을 해제하지 않는다.
root 정책 아래 original observer의 device 접근은 아직 미수용이다. helper exec/SYS_ADMIN/TEST C ABI로 실제 접근·반환을 주장하지 않는다.
SQL/lock63·원본11/동결45/native62/history·449 private91 보존/보존35DB 접촉0이다. 다음 최소 observer 접근/수명→actual P1→same P2/P3다.

## v0.449 이력 — 같은 pilot의 VMA/NVML read capability

[설계](../../design/runtime-gpu-mappings-v0449.md)/[검증](../../evidence/runtime-gpu-mappings-v0449-2026-10-08.json).
기존 same workstation1/helper/boot/system namespace·pods/exec 권한을 전후 재검사했다. 새 host observer/서비스/정책/NET 권한은 만들지 않았다.
TITAN RTX/driver610.43.02의 ALL 조회와 `/proc/TID/map_files`가 동작했다. final2,308tasks/82,844entries/incomplete0은 physical return 권위가 아니다.
NVML 조회자 원래 PID/birth/cgroup을 확인하고 shutdown 후 보호 FD0이다. driver read I/O가 있어 kernel 동작0으로 과장하지 않는다.
exec URI414는 remote 미기동이다. 같은 권한의 짧은 launcher/stdin으로 보정했으며 proxy/클러스터 설정을 변경하지 않았다.
원래44/mount4635/partial/source 원문/PVC·제품435/node436과448 private180을 보존했다. DB·Unknown·Credit/quota/slot 변경0이다.
공식 최신 설치·current source/allocation authority·root/member attach·GPU 반환/정산은 미수용이다. 관측자가 끝났다는 이유로 재시작 adoption/Unknown 해제하지 않는다.
다음 original driver ALL inventory·독립 physical-release issuer를 기존 signed journal/중앙 경로에 연결하고 실제 P1→same P2→P3/RC를 수용한다.

## v0.448 이력 — original GPU 인프라·kernel/FD 호환성 연결

[설계](../../design/runtime-gpu-infrastructure-v0448.md)/[검증](../../evidence/runtime-gpu-infrastructure-v0448-2026-10-08.json).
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

동일 helper/RO host를 이용한 명시 기록 읽기와 임시 미부착 load뿐이다. 원래44/mount4635/partial·source 원문/PVC·제품435/node436 보존이다.
managed parent 부재는 물리 반환/권위/정산/Unknown 해제 증거가 아니다. 다음 공식 설치에서 v2 명시 infrastructure 입력과 현재 적격을 먼저 대조한다.

## v0.447 이력 — actual GPU 인프라 FD 출처·필수 호환성 보정

[설계](../../design/runtime-gpu-system-holder-provenance-v0447.md)/[검증](../../evidence/runtime-gpu-system-holder-provenance-v0447-2026-10-08.json).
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

기존 서비스/Pod를 정지·재시작·이동하지 않았다. plugin/exporter는 container restartCount1이지만 이번 probe 동안 original PID/start/container가 같았다.
`nvidia-persistenced.service` active/running·원래 MainPID/InvocationID/cgroup을 확인했고 실제 process UID/GID110이다. 이름이나 root 여부만으로 trust하지 않는다.
새 observation/권한·node/network/host mount 또는 mutable source/DB를 만들지 않았다. 이 snapshot으로 미래 재시작 trust나 실제 반환을 소급하지 않는다.

## v0.446 이력 — original live launch-fence 사실·actual 읽기 전용 출처 점검

[설계](../../design/runtime-gpu-fence-fact-v0446.md)/[검증](../../evidence/runtime-gpu-fence-fact-v0446-2026-10-08.json).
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

동일 승인된 기존 toolkit helper/RO host 경로만 읽었다. 새로운 observer/권한/mount/RBAC/source/Secret/Pod/DB 변경은 하지 않았다.
현재 exec 가능/노드 Ready는 native authority가 이미 설치됐다는 뜻이 아니다. old custody absent·원래44/mount/partial 보존을 다시 확인했다.
내부 명시 `release-fence`/`release-fence-recover`는 same original node/existing-only source 연결이 필요하다. owner/kernel 유실·retired/expired positive fallback 없음이다.
FD holder의 executable/cgroup/Pod UID 등 비밀 없는 provenance와 driver context/VMA를 확인한 뒤 trusted 참여/수명을 판단한다. 임의 PID whitelist나 기존 작업 중지는 하지 않는다.

## v0.445 이력 — original GPU deadline 사실·기존 독립 source

[설계](../../design/runtime-gpu-deadline-fact-v0445.md)/[검증](../../evidence/runtime-gpu-deadline-fact-v0445-2026-10-08.json).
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

trusted 설치가 원래 node와 existing-only 독립 release source를 연결한다. 내부 mTLS operation은 `release-deadline`/`release-deadline-recover`다.
이미 committed된 raw만 복구하는 `recover()`와 current 등록/기존 relay의 `flush()`는 새 fact/regrant/claim 해제가 아니다.
원래 creator/kernel 유실·deadline 후 fresh 발행·다른 session prefix는 거절한다. 승인 host 조합을 이 증분에서 새로 설치하거나 변경하지 않았다.

## v0.444 이력 — owner 유실 뒤 committed Close 원문 복구

[설계](../../design/runtime-allocation-raw-recovery-v0444.md)/[검증](../../evidence/runtime-allocation-raw-recovery-v0444-2026-10-08.json).
기준 `df85abbf12935d5924393ea78abf5aaf5f672e2b`/개발444/schema062·actual 제품435/node436은 보존 이력이다.
원래 bootstrap/public key·exclusive noncreating lock으로 native journal을 읽기 전용 검증한다.
이미 committed된 Close 원문만 원래 source/outbox에 복사하고 기존 publisher/lookup-before-retry/ACK/중앙 회계를 재사용한다.
미커밋 Close·owner/handle 부재·deadline으로 종료나 반환을 만들지 않는다. claim/Unknown/Credit/quota/slot 유지다.
원래 private recovery 입력/profile/directory pin/bootstrap hash/registration/session/max_age를 사용한다.
`python -m gpu_platform_agent.runtime_allocation_recovery --input /absolute/private/recovery-input.json`은 HTTP 없는 raw 복구다.
`--flush`만 기존 current registration/relay/lookup-before-retry/ACK를 사용한다. 새 key/source/session/observer 설치가 아니다.
기존 owner 또는 다른 복구가 flock을 보유하면 거절한다. 미커밋 Close·hot journal·lost native journal/source key는 보존하고 거절한다.
원래 private native key/binary/bundle이 없더라도 이미 signed committed Close만 복구한다. 새 PID/cgroup/handle adoption은 없다.
신규33·고정1,339·관련19파일 source/새 offline prefix 각각 **651 수집/실행/통과**·fail/error/skip0이다.
원래4 Popen씩 terminal·699.566/690.991초·raw ID648/기존 import-time UUID3 정규화 후651 동일·원래 차이를 보존한다.
7제품31의존성 offline wheel·제품 module374는 새 prefix다. TEST 의존성/scripts bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,175/mypy569·전체470파일 **12,387은 수집만**·최종 전체 회귀 실행0(관련651 별도)이다.
예비 JSON text/bytes·bootstrap inode 검사와 ACK 기대 오류를 보정했다. 원래 예비9 중8통과/1실패·보정 tail7통과는 최종 수에 합산하지 않는다.
actual cluster/host/resource/credential/DB 연결·변경0·보존35DB 접촉0·444 actual 배포0이다.
SQL/lock63·원본11/동결45/native62/history·v443 private72를 대조했다. 실제 GPU 반환/fence/정산 수용은 아니다.
다음 P1-O3 독립 launch-fence/deadline/physical-release producer/원래 중앙 적격→공식 rollout/same LWS·GPU·전체 반환·비영 정산·멀티노드→P2/P3/RC다.
첫 배포판 미완료·동일 승인 host 조합 재질문/NET 확대·SQL/timeout·새 tenant/project 우회 없음이다.

## v0.443 이력 — same owner retained kernel 종료와 handle 유실 분리

[설계](../../design/runtime-gpu-allocation-retired-v0443.md)/[검증](../../evidence/runtime-gpu-allocation-retired-v0443-2026-10-08.json).
개발443/schema062·actual 제품435/node436은 직전 이력이다. 이번 cluster/host/DB 연결·변경0·443 actual 배포0이다.
관련 source/새 prefix 각각693 수집/실행/통과·전체12,354 수집만이며 실제 로컬 child와 TEST GPU/root/cgroup 증거를 구분한다.
원래 retained pidfd POLLIN/cgroup2 inode unlink·Empty와 original root/creator/current 권한으로 deadline 후 Close를 연결한다.
실제 retired FD readback 호환성은 미수용이다. ENODEV/읽기 거절·lost owner/handle·PID/path 부재를 positive로 바꾸지 않는다.
Open/resources/claim 유지·committed Close raw 재전송은 새 native effect 없음·Unknown/Credit/quota/slot 변경0이다.
보존35DB 접촉0·새 /tmp PG만·SQL/lock63/원본11/동결45/native62/history/v442 private75 보존이다.
같은 승인 hostPID/Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO root/RW exact parent는 재질문하지 않는다.
NET_ADMIN/NET_RAW 확대·privileged helper 우회·SQL/timeout·새 tenant/project 우회 없음이다.
다음 original retained custody/독립 release→공식 최신 rollout/current same LWS/GPU/전체 반환/정산·멀티노드→P2/P3/RC다.

## v0.442 이력 — normal Close와 종료 복구의 경계

[설계](../../design/runtime-gpu-allocation-close-v0442.md)/[검증](../../evidence/runtime-gpu-allocation-close-v0442-2026-10-08.json).
개발442/schema062·actual 제품435/node436은 직전 확인 이력이다. 이번 cluster/host/DB 연결·변경0·442 actual 배포0이다.
관련 source/새 prefix 각각593 수집/실행/통과·전체12,286 수집만이며 양성 native fixture를 실제 권위로 표시하지 않는다.
Close는 같은 live original anchor/cgroup/pidfd/invocation·root BPF/deny·현재 owner/claim/권한을 요구한다.
committed Close는 원문 그대로 재전송하고 새 fact/effect를 만들지 않는다. raw 유실/whole-owner loss를 source 재생성으로 수리하지 않는다.
기존 timer/RuntimeMaxSec가 anchor를 중지한 뒤의 복구는 아직 미완료다. 부재/404를 end/물리 반환으로 바꾸지 않는다.
claim/Unknown/Credit/quota/slot 유지·보존35DB 접촉0·새 /tmp PG만·SQL/lock63/원본11/동결45/native62/history/private76 보존이다.
같은 승인 hostPID/Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO root/RW exact parent는 재질문하지 않는다.
NET_ADMIN/NET_RAW 확대·privileged helper 우회·SQL/timeout·새 tenant/project 우회 없음이다.
다음 original deadline/owner 종료 recovery/독립 release producer→공식 최신 rollout/current same LWS/GPU/전체 반환/정산·멀티노드→P2/P3/RC다.

## v0.441 이력 — 정산 자원 계약 보정과 원래 Unknown 경계

[설계](../../design/bounded-serving-metering-v0441.md)/[검증](../../evidence/bounded-serving-metering-v0441-2026-10-08.json).
개발441/schema062와 actual 제품435/AMD capsule436를 구분한다. 실제441 rollout/source/host/resource 변경0이다.
같은 cluster/두 node UID·boot/Ready/helper/권한을 대조한 뒤 API GET/LIST와 원래 v243 보존6파일만 읽었다.
원래34events·Pending Pod1·node/container binding 없음은 never-executed/반환 증명이 아니다.
CreateDone LWS Unknown은 unissued 취소나 batch-only 일반 recovery로 해제하지 않는다. SQL/timeout/새 tenant 우회 없음이다.
apiserver는 workstation2다. Pod metadata args audit flag 없음만 확인했고 이 노드 host/config/audit에는 접근하지 않았다.
과거 audit/외부 로그 부재를 확정하지 않는다. node 분류 보정은 host exec target 확대가 아니다.
actual DB 접속/write/migrate·Unknown/Credit/quota/slot 변경·보존35DB 접촉0이다. 로컬 DB 시험은 새 /tmp fixture만 사용한다.
bounded 중앙 보정은 기존 immutable plan/3 meter/원장/Credit/원자 감사 그대로이며 CPU/GPU0의 무상/자동 반환을 만들지 않는다.
승인 hostPID/Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO root/RW exact parent는 같은 격리 pilot에서 재질문하지 않는다.
NET_ADMIN/NET_RAW 확대나 privileged helper 우회는 없다. 실제 수용 전 최신 묶음을 기존 공유 release/CAS/공식 설치로 배포한다.
다음 original GPU Close·독립 release producer→현재 중앙 적격/same LWS/GPU/전체 반환/정산·멀티노드→same P2/P3/RC다.

## v0.440 이력 — original 관측 재개·CPU Unknown의 복구 경계

[설계](../../design/runtime-gpu-allocation-observe-v0440.md)/[검증](../../evidence/runtime-gpu-allocation-observe-v0440-2026-10-08.json).
개발440과 actual 제품435/schema062·AMD capsule436를 구분한다. actual440 rollout/새 source/키/host/resource mutation0이다.
동일 cluster/두 node UID·boot/Ready·현재 권한/API UID/TLS를 확인하고 gp_api password/native TLS READ ONLY로 조사했다.
원래 Unknown CPU group은 GPU0·2 nodes·Create/Delete Done·동일 Pod1 Pending·권위/publisher/usage raw 없음이다.
미실행/반환을 확정하지 않는다. tenant Unknown 노출1·Unknown 예약/hold1씩·eligible0·source1/session0·release source/session0·usage/ledger0 유지다.
원래 내구 key/token/material/source/SQLite/CA·네 S1/log/prefix·capsule433/436·pin/부분 root를 RO로 대조·보존했다.
기존 임시437 Pod/정책·operator stage·runtime-custody 부재는 반환/fence 증거가 아니다. DB writes/migrate·보존35 접촉0이다.
observed_at을 ACK/새 clock으로 덮어쓰지 않는다. pending journal 원문은 먼저 그대로 복구한다.
fresh 관측에는 같은 원래 creator/claim/kernel/현재 권한이 필요하다. metadata 재시작과 whole-owner 상실을 구분한다.
다른 PID나 device-deny 뒤 관측은 거절하며 Close/물리 반환·새 grant를 추정하지 않는다.
같은 승인 hostPID/Unconfined/세 capability/RO root/RW exact parent는 재질문하지 않는다. NET_ADMIN/NET_RAW 확대는 없다.
다음 original CPU member/집행 증거·중앙 복구 조건과 별도 original GPU custody/독립 release→same P1/P2/P3다.
Unknown SQL/timeout 해제·새 tenant/project 우회는 없다.

## v0.439 이력 — FIRST와 기존 release 원문 재개의 복구 경계

[설계](../../design/runtime-release-source-v0439.md)/[검증](../../evidence/runtime-release-source-v0439-2026-10-08.json).
개발439와 actual 제품435/schema062·AMD capsule436를 구분한다. actual 새439 배포·release source/키 생성0이다.
같은 cluster/두 node UID·boot/Ready/API UID/current 권한을 확인하고 gp_api native TLS/password RO를 사용했다.
Unknown 예약/hold1씩·같은 tenant Credit 집행1/노출1·eligible0·allocation source1/session0·release source/session0·usage/ledger0이다.
원래 내구 key/token/material/source.json/SQLite/CA·네 S1/log/prefix·capsule433/436·mount/pin/부분 root를 보존했다.
임시437 Pod/정책·operator stage 파일은 부재이고 runtime-custody도 부재다. 부재를 fence/물리 반환으로 해석하지 않는다.
새 host/resource/rollout·DB writes/migrate·보존35DB 접촉0이다. 기존 승인 범위와 비교했고 같은 승인을 다시 묻지 않았다.
release FIRST는 새 empty root만 명시 생성하며 실패/응답 유실/process death 뒤 partial root를 보존·거절한다.
복구는 원래 source.json/pin/등록/key/token/SQLite를 existing-only로 연다. schema/scope/raw/ACK를 수리하지 않는다.
원래 협력 issuer/relay가 접근을 직렬화해야 한다. path pin은 hostile root를 막는 OS lock이나 독립 반환 증거가 아니다.
다음 원래 독립 issuer/custody/집행·해당 실행 증거와 기존 중앙 심사→same 적격 LWS/GPU/반환/정산→P1/P2/P3다.
Unknown SQL/timeout 해제·새 tenant/project 우회·NET_ADMIN/NET_RAW 확대는 없다.

## v0.438 이력 — 적격 실행 조건·독립 자격 공급과 원래 원문 보존

[설계](../../design/runtime-release-material-v0438.md)/[검증](../../evidence/runtime-release-material-v0438-2026-10-08.json).
actual 제품435/schema062·AMD capsule436·현재 같은 cluster/두 node UID/boot/Ready/API UID를 RO 대조했다.
gp_api native TLS/password RO에서 Credit 집행1/같은 tenant Unknown 노출1·eligible group0을 확인했다.
allocation source1/session0·release source/session0·usage/ledger0이다. 새 admission·host/resource/키/rollout 변경0이다.
v437 내구 material/key/token/request/source.json/SQLite/CA·네 S1/log/prefix·capsule433/436·mount4635/pin/부분 root는 보존했다.
임시437 Pod/정책 부재·operator stage 파일 부재·runtime-custody 부재를 유지한다. 보존35DB 접촉/수작업 SQL writes0이다.
로컬 release material은 새 explicit leaf만 허용한다. 부분/완료 root·원문은 삭제/재생성하지 않는다.
allocation CLI/기존 원문은 release profile로 채택하지 않는다. 서로 다른 출처의 키/자격은 별개다.
등록 metadata·계획·빈 outbox·404/Pod 종료를 독립 fence/반환으로 해석하지 않는다.
다음 원래 independent issuer/custody와 existing-only/FIRST 공급·중앙 심사→같은 tenant 적격 LWS/signed custody→P1/P2/P3다.
새 tenant/project/SQL/timeout 우회·동일 승인 재질문·NET_ADMIN/NET_RAW 확대는 없다.

## v0.437 이력 — 실제 내구 source 보존과 signed custody 대기

[설계](../../design/runtime-allocation-first-pilot-v0437.md)/[검증](../../evidence/runtime-allocation-first-pilot-v0437-2026-10-08.json).
actual 제품435/schema062·AMD node capsule436·같은 cluster/두 node UID/boot/Ready/주체/현재 권한이다.
같은 승인 hostPID/Unconfined/세 capability/RO root/RW exact parent로 임시 Pod1·Pod UID의 좁은 API 정책1을 사용했다.
기존 공식 OIDC JWKS 회전/issuer Pod 갱신·TLS key/cert/spec 보존이다. API/worker/DB/RBAC·새 S1/daemon/GPU 변경0다.
source `01fa5edd-813f-44d4-945d-8d93169cf07b`, epoch `53115b2d-f553-46d1-8162-eeb88b7d2947`,
session metadata `991eddcd-72a5-4aed-9267-8aa7f9eb382f`다. source/등록/멱등/감사1·중앙 session0·retained/ACK0이다.
material/source root는 source/epoch 고정 leaf, inode2230485/1875768·owner0/0700다. pinned manifest/원문 hash는 검증 자료를 따른다.
내구 key/token/source.json/SQLite·공개 CA·원래 네 S1/log/prefix·capsule433/436·mount4635/pin/부분 root를 보존했다.
임시 Pod/정책 known UID 부재와 operator/config emptyDir 복사본 부재를 확인했다. secure erasure는 보장하지 않는다.
gp_api TLS RO 등록 후/정리 후 집계 동일·Unknown/hold1씩·eligible0·usage/ledger0·보존35DB 접촉/수작업 SQL writes0이다.
빈 outbox/중앙 등록 metadata를 native allocation·signed custody·과거 Unknown/fence 권위로 채택하지 않는다.
이미 생성된 source/키를 다시 준비하지 말고 다음 signed first/restore custody·적격 LWS→actual P1→same P2/P3/RC를 검증한다.
동일 승인 재질문·NET_ADMIN/NET_RAW 확대·Unknown SQL/timeout 해제·새 tenant/project 우회는 없다.

## v0.436 이력 — 승인 범위의 모듈 설치와 내구 키 복구 경계

[설계](../../design/runtime-allocation-material-v0436.md)/[검증](../../evidence/runtime-allocation-material-v0436-2026-10-08.json).
actual 제품435/schema062·AMD node capsule436다. 같은 cluster/두 node UID·boot·Ready/주체/권한/API·원래 pin을 대조했다.
같은 승인 hostPID/Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW exact parent에서 Pod1·불변637payload만 설치했다.
NetworkPolicy·새 daemon/source/key/token/outbox/S1/GPU·API/worker/DB/RBAC 변경0·임시 자격 공급0이다.
기록된 Pod UID 삭제/부재·emptyDir stage 원문 부재·네 S1/log/prefix·capsule433·새637payload·mount4635/pin/부분 root를 보존했다.
same gp_api native TLS/password RO 전후 aggregate 동일·Unknown 예약/hold1씩·source0·eligible0·usage/ledger0·보존35DB 접촉0이다.
material prepare는 새 leaf 전용이다. 부분 root는 보존/거절하며 등록 응답 유실은 같은 내구 request/key로 중앙 replay한다.
운영자 자격을 source root에 복사하지 않는다. source 신원/등록 ACK·CLI 조회를 원래 custody/native 권위로 채택하지 않는다.
다음 actual 원래 binding/material 등록/FIRST→signed first/restore custody/적격 LWS→GPU/fence/전체 반환/중앙 정산→same P2/P3/RC다.
동일 승인 재질문·NET_ADMIN/NET_RAW 확대·Unknown SQL/timeout 해제는 없다.

## v0.435 이력 — 같은 실제 릴리스와 원래 이력 보존

[설계](../../design/runtime-source-pilot-rollout-v0435.md)/[검증](../../evidence/runtime-source-pilot-rollout-v0435-2026-10-08.json).
actual 제품435/schema062·AMD node capsule433다. 같은 cluster/주체/두 node UID·boot/Ready/issuer/API service를 대조했다.
공식 CAS가 same Secret release fields와 Deployment4 이미지만 변경했다. DB/OIDC/TLS/archive/scope/DSN/PVC UID·mount는 보존했다.
네 제품 Ready/restart0·apply/rerun 같은 Pod/ReplicaSet이다. 새 source/key/S1/host config/RBAC/GPU 변경0이다.
gp_api native TLS/password read-only 전후 공통 aggregate 동일·Unknown 예약/hold1씩·source0·eligible0·usage/ledger0다.
수작업 SQL write/migrate·보존35DB 접촉0이다. source 등록/custody·GPU 반환/정산 수용으로 확대하지 않는다.
임시5 객체 known UID 삭제/부재 확인·임시 자격 복사3만 삭제/fsync, 복구/secure erasure는 보장하지 않는다.
이미지·원본 자격·private forensic 자료·네 S1/log/prefix·node capsule433·원래 mount4635/pin/부분 root를 보존했다.
same 승인 hostPID/Unconfined/세 capability/RO root/RW exact parent는 재질문하지 않으며 NET_ADMIN/NET_RAW 확대 해석은 없다.
다음 original node-bound 등록/키·지속 자격/FIRST→signed custody/적격 LWS→actual GPU/fence/반환/중앙 정산→same P2/P3/RC다.

## v0.434 이력 — FIRST와 원래 signed custody 복구 경계

[설계](../../design/runtime-allocation-source-install-v0434.md)/[검증](../../evidence/runtime-allocation-source-install-v0434-2026-10-08.json).
FIRST는 기존 등록/키·중앙 현재 인증/digest·빈 catalog·fresh root를 요구한다. 재등록/키 생성/원문 수리/복구 채택은 없다.
원래 key/token 파일 목적지를 임의 이동하지 않는다. 실제 공급 전 same 승인 대상/목적지·현재 권한을 대조한다.
실패/종료/경로 교체 뒤 partial leaf를 보존하고 initialize 재실행을 거절한다. 원래 loader/signed bootstrap만 기존 custody를 읽는다.
빈 source/pin/등록 GET는 원래 GPU owner·signed first/restore receipt·fence/반환/정산을 대신하지 않는다.
actual RO에서 두 node/API350/주체·custody 부재·원래 mount4635/pin을 확인했다. 설치된 새 GET route는 없다.
host/resource/source/key/S1·API/worker/DB/RBAC 변경0·보존35/managed DB 접촉0·기존 Unknown/Credit/slot 불변이다.
SQL001..062/lock·원본11/동결45/native62/history·v433 private147을 보존했다. 새636 capsule은 로컬 준비만이다.
다음 actual API 배포/original 공급→signed custody/사용자 LWS→GPU/독립 fence/전체 반환/중앙 정산→same P2/P3/RC다.
동일 승인 재질문 없음·CNI NET_ADMIN/NET_RAW 확대 해석 없음이다.

## v0.433 이력 — same Rancher 목적지와 원문 보존

[설계](../../design/runtime-execution-tls-v0433.md)/[검증](../../evidence/runtime-execution-tls-v0433-2026-10-08.json).
같은 승인 hostPID/Unconfined/세 capability/RO host root/RW exact parent 조합을 효과 전후 현재 UID·boot·Ready·권한과 대조했다.
새 leaf만 공식 offline 설치했다. 자격은 same 격리 system namespace private emptyDir뿐이며 host token0이다.
원래 Rancher URL/SNI/CA와 literal10.1.92.12:443·해당 Pod UID egress만 사용했다. DNS/hosts/setns/host namespace 설정 변경0이다.
actual GET5·잘못된 hostname/token 경로 부재 거절·404 보존이다. 새 daemon/unit/source/S1·DB/rollout0이다.
임시 Pod/정책/private 자격만 known UID로 정리했다. 독립 RO helper가 네 S1/log/prefix·pin과 새44files hash를 대조했다.
SQL001..062/lock·원본11/동결45/native62/history·v432 private182를 보존했다. 보존35/managed PostgreSQL 접촉0이다.
삭제·exit·404·ACK를 fence/물리 반환/정산으로 채택하지 않으며 기존 Unknown/Credit/slot은 불변이다.
다음 original source/session·signed first/restore custody 공급·적격 사용자 LWS → actual GPU/반환/중앙 정산→same P2/P3/RC다.
동일 승인 재질문 없음·CNI NET_ADMIN/NET_RAW 확대 해석 없음이다.

## v0.432 이력 — 정식 view 복원과 자격 부재 Owned 종료

[설계](../../design/runtime-host-environment-v0432.md)/[검증](../../evidence/runtime-host-environment-v0432-2026-10-08.json).
same cluster/node UID·boot/Ready/subject·API350·원래 pin을 효과 전후 대조했다. 승인된 host 조합은 재질문하지 않는다.
정식 host CLI가 original PID1 cgroup view를 준비/복원하며 DNS·hosts/host namespace 설정을 바꾸지 않는다.
자격은 same 격리 system namespace private emptyDir뿐이다. host token 파일·NET_ADMIN/NET_RAW 추정은 없다.
actual 원래 daemon Exited0/Unknown false·token 경로 부재에서 exact empty parent job done·view 복원이다.
Known/Unknown owner의 재기동/metadata adoption·404/Pod 삭제를 반환/fence/정산 증거로 채택하지 않는다.
임시 Pod/정책만 known UID로 정리했다. 새 S1과 기존 세 S1/log/prefix·원래 mount4635/pin/부분 이력을 보존했다.
SQL001..062/lock·원본11/동결45/native62·v431 private321/history hash가 유지됐다. 보존35/managed PostgreSQL 접촉0이다.
다음 original source/session·signed custody·user LWS → actual GPU/whole-owner/fence/전체 반환/중앙 정산→same P2/P3/RC다.

## v0.408 original link FD 수명과 복구 경계

[설계](../../design/runtime-gpu-original-link-v0408.md)/[검증](../../evidence/runtime-gpu-original-link-v0408-2026-10-07.json).

같은 원래 FD가 남은 worker context 재시작만 검증했다. whole-owner/마지막 FD 소실은 새 link 발견/adoption으로 복구하지 않는다.
native syscall/readback 유실은 Unknown이다. close/부재/404/Pod 종료로 물리 반환·fence·정산을 만들지 않는다.
기존 signed journal/key/bootstrap·원래 S1/reference/head·SQL001..062/lock·원본/동결/native·이전 원문을 보존한다.
native detach primitive의 prior durable intent 및 중앙 Owned/S1 제어 연결, whole-owner 내구 custody는 다음 필수 작업이다.
이번 bpffs mount/pin·host 변경0이며 기본 운영 builder는 legacy다. 새 실제 영향은 기존 승인 대상/경로와 대조한다.
08:28:29Z RO에서 원래 UID/boot·Ready/GPU각1·system Pod 생성 권한을 재확인했다. 같은 host 조합 재승인은 요청하지 않는다.
외부 GPU FD 종료/이동/whitelist·보존35DB·Unknown/Credit/slot 강제 해제는 하지 않는다.
실제 GPU/전체 반환/기존 중앙 정산 → 같은 actual P2 → P3/RC 수용은 아직 미완료다.

## v0.407 original app 정리·parent 제어와 Unknown 보존

[설계](../../design/runtime-gpu-app-parent-cleanup-v0407.md)/[검증](../../evidence/runtime-gpu-app-parent-cleanup-v0407-2026-10-07.json)/[현재 상태](../../design/status.md).

기존 closed S1 목록·전체 signed journal/key/bootstrap/원문 flocks를 보존한다.
모든 member의 원래 device/native/unit invocation Receipt 뒤 원래 creator job done과 exact parent를 검사한다.
parent intent/job/result는 같은 S1에 기록하며 worker는 기존 pin 파일에 자신의 rw connection만 연다.
다른 정리 성공으로 creation Unknown을 지우지 않는다. parent job reply/result 유실은 원래 이력에 Unknown으로 남는다.
같은 listener의 관찰만 재개하고 whole actor restart·404·unit 부재로 StopUnit을 반복하지 않는다.
Known parent metadata 조회는 GPU/native 양성 복구나 반환/정산 승인이 아니다. root detach는 아직 없다.
07:46:33Z RO FD 표본3/6·미독0·spark vanished3은 유지하지만 독립 allocation/fence/반환으로 해석하지 않는다.
같은 승인 host 조합은 재요청하지 않으며 actual 효과 직전 현재 UID/boot/권한/영향을 대조한다.
외부 GPU FD 종료/이동/whitelist·보존35DB 접촉·Unknown/Credit/slot 강제 해제는 하지 않는다.
다음 root detach/control·지원 커널 경쟁 경계 → actual P1 GPU/전체 반환/기존 중앙 정산 → 같은 P2 → P3/RC다.

## v0.406 closed exact graph의 원래 journal 복구

[설계](../../design/runtime-gpu-owned-graph-v0406.md)/[검증](../../evidence/runtime-gpu-owned-graph-v0406-2026-10-07.json).

현재 원래 S1·signed bootstrap receipt/key·원문 directory/inode·전체 목록을 그대로 보존한다.
`restore_owned_graph`는 원래 첫 root와 모든 member의 flock을 획득해야 제공하며 후보 자신의 contexts만 닫는다.
다른 owner의 lock이 있거나 원문 하나가 누락되면 member를 생략하거나 새 journal/root를 발견하지 않는다.
공유 borrower는 원래 root의 Ready/program 이력을 읽기 참조하며 원문을 자기 journal에 복제하지 않는다.
같은 현재 중앙 Owned AND·native/device/deadline installer의 Receipt/Unknown과 멱등 replay를 사용한다.
actor는 새 creator/shim이 아니며 신규 admission은 차단한다. root/parent는 아직 stop/detach하지 않는다.
parent/root/물리 반환/정산 비트는 false이고 종료/PID 소실/API404/관측 누락으로 반환을 만들지 않는다.
06:53:14Z 최신 RO pilot의 UID/boot/Ready/GPU·system Pod 생성 권한을 확인했다. 이번 실제 변경·Secret/보존35DB 접촉0이다.
같은 승인 host 조합은 재요청하지 않고 actual 효과 직전 최신 대상/권한/영향을 대조한다.
다음 전체 original app prerequisite·parent/root 정리 → actual P1 → 같은 P2 → P3/RC다.

## v0.405 원래 전체 참조의 내구 복구와 admission cutoff

[설계](../../design/runtime-gpu-host-references-v0405.md)/[검증](../../evidence/runtime-gpu-host-references-v0405-2026-10-07.json).

운영 최초 효과 전에 같은 S1 이력에 원래 member bootstrap receipt/key 공개 신원·journal binding·inode를 보존한다.
첫 참조가 root이며 process-local claims/디렉터리/이름/tag로 inventory를 복원하지 않는다.
등록과 closed cutoff는 같은 기존 BEGIN IMMEDIATE/CAS·불변 hash chain에 보존한다. 새 store/schema/key는 없다.
bootstrap load와 최초 효과 전 native root/binary 검사를 구분한다. slow I/O 뒤 원래 참조/현재성을 대조한다.
worker의 기존 파일 rw connection은 original view/file pin을 검사하며 constructor/init/migrate를 하지 않는다.
commit 전 rollback과 commit 응답 유실을 구분하고 원래 이력을 보존한다. GPU Unknown 재실행 권한은 없다.
closed inventory는 신규 admission만 막는다. 기존 FD/context/DMA 종료·creator fence·root detach·물리 반환은 아니다.
`verify_inventory`의 exact signed bootstrap/key 목록 검증 뒤에도 각 cleanup의 현재 중앙 Owned 권한이 필요하다.
legacy 이력에 참조를 소급 채워 GPU 권위를 만들지 않는다. 원문/PVC/키/SQLite/Unknown/Credit/slot은 보존한다.
이번 구현의 host/PID1/BPF 양성은 TEST다. 실제 cluster/host/GPU 변경과 보존35DB 접촉은 없다.
이미 승인된 동일 host 조합은 다시 묻지 않는다. 실제 효과 전 현재 환경/권한/영향을 대조한다.
다음 공유 member Owned/root/parent/app 정리 → actual P1 → 같은 actual P2 → P3/RC·최종 전체 회귀다.

## v0.404 최초 native의 원래 설치 입력과 복구 한계

[설계](../../design/runtime-gpu-host-inputs-v0404.md)/[검증](../../evidence/runtime-gpu-host-inputs-v0404-2026-10-07.json).

member 구성 전에 같은 원래 runtime/lease/controller·승인 binary/root/pin·PID1 manager policy를 선언한다.
final spec/shim은 original accepted handoff에서만 확보한다. 기존 concrete reader의 UID0/caps/boot/namespace/inode 검사를 거친다.
metadata callback/TEST OS port/새 cfg/creator로 native 실패를 우회하지 않는다. pinned member factory는 사후 변경하지 않는다.
constructor 전에 attempt를 소비한다. 손실의 원래 reader/claim/OCI bytes를 보존하고 Unknown을 재실행하지 않는다.
constructor I/O 중 바뀐 입력을 새 pin으로 기억하지 않는다. 자체 acquired candidate handle만 닫는다.
metadata 재시작은 같은 plan/builder/member/source/입력을 재사용한다. 전체 owner 소실/shared root 복구는 아직 없다.
현재 중앙 Owned 권한·기존 journal/회계·예약/Credit/slot과 SQL001..062/uv.lock·원본11·동결45/native62/history를 보존한다.
이번 실제 작업은 원래 pilot UID/boot/권한 GET과 기존 RO helper의 host GPU FD census exec2다.
표본3/6·미독0을 보존했지만 allocation/fence/물리 반환/정산 권위는 아니다. 종료/이동/whitelist는 없다.
host/권한/BPF/GPU/DB/Unknown 변경·Secret 조회·보존35DB 접촉0이다. TEST 양성과 실제 로컬/실제 RO 증거를 구분한다.
승인된 hostPID/AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW platform-parent 조합은 재요청하지 않는다.
actual 효과 직전 최신 대상/권한/영향을 대조한다. 다음 내구 전체 original 공유 graph → actual P1 → 같은 actual P2 → P3/RC다.

## v0.403 원래 private PID1 unit write/Owned 종료

[설계](../../design/systemd-deadline-private-v0403.md)/[검증](../../evidence/systemd-deadline-private-v0403-2026-10-07.json).

marked GPU는 같은 승인 OS libsystemd와 original authenticated PID1 stream만 사용한다.
새 연결·범용 argv 실행·unit 발견/adoption은 없다. fixed plan의 anchor/timer/auxiliary helper만 생성한다.
timer의 조회 속성 Unit을 쓰지 않고 original helper와 동일 basename을 검사한다.
Owned actor는 원래 signed unit invocation과 현재 중앙 Owned 권한을 요구한다. old creator/shim 생존은 필요하지 않다.
Subscribe 뒤 current/identity를 다시 검사하고 같은 original job의 done만 받는다. 응답/signal 손실은 기존 Unknown이다.
같은 original failed invocation의 optional reset만 수행하며 actor 재시작으로 stop/reset을 재실행하지 않는다.
앱 device/native 정리 뒤 원래 unit을 중지한다. helper invocation이 없으면 거절하며 parent/root/전체 반환은 추론하지 않는다.
원래 root/parent 프로그램·원문·key·SQLite·Credit/예약/slot을 보존하고 own watcher/handles만 닫는다.
이 경로는 original root 설치 member만 지원한다. shared member/root graph의 내구 reference와 운영 builder 입력이 다음이다.
TEST OS/BPF/job과 실제 로컬 SQLite/ELF/socketpair codec을 구분한다. 이번 actual/보존35DB 변경은 없다.
SQL001..062/uv.lock·원본11·동결45·native62·과거 원문/미확정 실패를 보존한다.
승인된 hostPID/AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW platform-parent는 재요청하지 않는다.
실제 효과 직전 현재 대상·권한·영향을 대조한 뒤 actual P1 → 같은 actual P2 → P3/RC·최종 전체 회귀를 수행한다.

## v0.402 독립 actor의 원래 root 설치 member 정리

[설계](../../design/runtime-gpu-owned-v0402.md)/[검증](../../evidence/runtime-gpu-owned-v0402-2026-10-07.json).

`restore_owned`는 같은 원래 signed bootstrap/key/journal/native root와 root 설치 원문을 요구한다.
새 actor의 실제 birth/boot/root/user·PID namespace·capability와 원래 PID1을 확인하며 managed parent 밖이어야 한다.
현재 중앙 Owned 권한은 원래 signed peer/reference를 사용한다. actor가 peer/shim/creator를 교체하지 않는다.
새 실행·root 프로그램 발견/attach/detach·parent stop·공유 member 재구축·Unknown 완료/재시도는 없다.
기존 per-app device-deny/native 종료만 사용하고 실제 private deadline unit write는 아직 미구현이므로 차단한다.
close는 새 own actor/PID1/cgroup/private-manager handles만 닫고 원래 원문·key·SQLite·GPU 예약/Credit/slot은 보존한다.
이번 검증의 root/OS/BPF는 TEST다. 실제 GPU/권한/host/managed DB 변경 및 보존35DB 접촉은 하지 않는다.
SQL001..062·uv.lock·원본11·동결45·native62와 과거 미확정 실패를 보존한다.
이미 승인된 hostPID/AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW platform-parent는 재요청하지 않는다.
actual 효과 직전 최신 대상·권한·영향을 대조한다. v401 read-only 대조는 이번 새 실제 GPU 수용이 아니다.
다음 원래 private PID1 unit write·운영 builder 입력·내구 전체 member/root reference·공유 graph → actual P1 → P2 → P3/RC다.

## v0.401 같은 원래 GPU owner의 CRI 복구와 현재 pilot 대조 이력

[설계](../../design/runtime-gpu-cri-recovery-v0401.md)/[검증](../../evidence/runtime-gpu-cri-recovery-v0401-2026-10-07.json).

marked GPU의 기존 bootstrap/key/journal·runtime/creator lease·held shim/listener를 사용한다.
서명 중앙 origin/peer/ref와 단일 mask를 유지하며 활성화 I/O 중 바뀐 정책을 새 정상값으로 pin하지 않는다.
같은 origin 자격 회전은 허용한다. 새 origin/owner/Unknown 실행·회계/예약/Credit/slot 해제는 없다.
close는 own listener duplicate/authorizer handle/restored authority만 drain 후 닫는다.
legacy recovery_only는 기존 규칙을 유지하지만 marked GPU의 whole-owner fallback은 계속 거절한다.
이는 전체 original creator 소실 뒤 parent/root/app/native graph의 정리 복구가 아니다.

fresh read-only 조회 2026-10-07 03:59:03 UTC에서 원래 cluster/product/system namespace/node UID와
workstation1/spark-6bd6 boot가 일치했다. 두 노드 Ready·GPU allocatable 각1·system Pod 생성 권한을 확인했다.
system PSA privileged는 기존 설정이며 새 권한 변경이 아니다. node GPU 종류/driver-FD/actual root
authority/fence/물리 반환/정산을 검증한 것은 아니다. 최초 private 입력 path/alias 오류 report도 보존한다.
이미 승인된 hostPID/AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW platform-parent
조합은 재요청하지 않는다. 실제 효과 직전 최신 대상·현재 권한·영향을 다시 대조한다.
새 host/mount/RBAC/NET/BPF/GPU/managed DB/Unknown 변경0·보존35DB 접촉0이다.
SQL001..062/uv.lock63·원본11·동결45·native62·역사 원문을 보존한다.
다음 전체 original owner/Owned graph·trusted 운영 builder → actual P1 → same actual P2 → P3/RC다.

## v0.400 원래 GPU current의 복구 경계

[현재 상태](../../design/status.md)/[설계](../../design/runtime-gpu-current-v0400.md)/[검증](../../evidence/runtime-gpu-current-v0400-2026-10-07.json).

signed installation/permissions 쌍을 same root/key/journal/target에 보존하고 exact original runtime/lease/shim만 복원한다.
origin/kind/peer/ref·source 정책·native pins 교체, CPU 혼용, legacy unmarked 승격은 거절한다.
metadata 복원은 같은 original owner를 요구하며 recovery_only로 전체 owner 복구를 가장하지 못한다.
Owned reader는 fresh host/shim/source/deadline/bundle 없이 원래 control/root·현재 중앙 권한을 검사한다.
이는 아직 전체 creator 소실 뒤 parent/root/app/native 효과 graph 복구나 실제 GPU 반환/정산이 아니다.
close는 자체 획득한 handles만 닫고 원래 claims/raw/Unresolved/Unknown·예약/Credit/slot을 보존한다.
first source940/2·예비 실패·v396/v397 원문을 보존하며 재시작 실패 원인은 미확정이다.
관련 source/wheel942건씩·새 /tmp PG offline 재시작6/dump restore·정적/보호 검사는 통과했다.
이번 actual/host/mount/RBAC/NET/BPF/GPU/managed DB/Unknown 변경0·보존35DB 접촉0이다.
SQL001..062/uv.lock63·원본11·동결45·native62·역사 원문을 보존했다.
image350/payload9b8e9c8/nativepair365와 과거 FD census는 새 수용/배포가 아니다.
동일 승인 host 조합은 반복 요청하지 않으며 actual 효과 전 최신 UID/boot/현재 권한/영향을 대조한다.
다음 full original owner/Owned graph·trusted 운영 builder → actual P1 → same actual P2 → P3/RC다.

## v0.399 GPU deadline 원래 커널 이력 복구 경계

[설계](../../design/runtime-gpu-deadline-kernel-v0399.md)/[검증](../../evidence/runtime-gpu-deadline-kernel-v0399-2026-10-07.json).

새 GPU 첫 unit은 trusted 원래 host/runtime/shim/private manager와 필수 kernel marker를 요구한다.
서명 original snapshot/원래 target/key/journal만 복구하며 pid birth/cgroup inode/namespace/invocation 손실은 deny다.
이름/현재 metadata가 같아도 새 anchor capture/owner 채택/legacy unmarked 이력 승격은 없다.
publication 손실·권한 철회 뒤 handles/Unresolved/Unknown을 보존한다. close는 획득한 로컬 handles만 닫는다.
metadata journal 복원은 full creator/owner·Owned parent/root/app 복구나 GPU 물리 반환·정산이 아니다.
전체 GPU current/driver-FD·독립 fence와 원래 trusted 정리 경로가 남았다. API404/Pod 종료/관측 누락은 반환 증거가 아니다.
이번 actual 요청/exec/host/mount/RBAC/NET/BPF/GPU/managed DB/Unknown 변경0·보존35DB 접촉0이다.
새 /tmp PG만 사용했고 offline API/CLI/worker 재시작6/dump restore를 통과했다.
SQL001..062/uv.lock 63·원본11·동결45·native62·역사 원문 보존 검사를 통과했다.
이미 승인된 동일 host 조합은 재요청하지 않으며 실제 효과 직전 최신 UID/boot/현재 권한/영향을 대조한다.
과거 FD census와 image350/payload9b8e9c8/nativepair365를 새 actual 검증·배포로 표시하지 않는다.

## v0.398 제한된 로컬 진단과 원래 복구 경계

[설계](../../design/runtime-source-diagnostic-v0398.md)/[검증](../../evidence/runtime-source-diagnostic-v0398-2026-10-07.json).

최초 실패 snapshot은 같은 source 객체·같은 metadata 재시작/close에서만 보존하는 process-local 이력이다.
새 owner는 None일 수 있으며 이것은 성공/권한/내구 이력 복원을 뜻하지 않는다.
finish_received/ACK/idle/단계 시간은 native fence·물리 반환·정산의 증거가 아니다.
원래 불변 record bytes/inode·소비된 attempt·자원을 보존하며 full owner 소실을 자동 채택/재생성하지 않는다.
수락한 효과는 원래 handle로 drain하고 timeout/SQL/새 tenant로 Unknown·예약/Credit/slot을 해제하지 않는다.
이번 actual 요청/exec/host/mount/RBAC/NET/BPF/GPU/managed DB/Unknown 변경0·보존35DB 접촉0이다.
새 /tmp PG만 사용했고 SQL001..062/uv.lock·원본11·동결45·native62·역사 원문을 검증했다.
이미 승인된 동일 host 조합은 재요청하지 않되 실제 효과 직전 원래 UID/boot/held resources/현재 권한/영향을 재확인한다.
과거 FD census와 image350/payload9b8e9c8/native pair365는 이번의 새 actual 수용이 아니다.
다음 운영 native-current/driver-FD와 전체 original owner/Owned parent/root/app 복구가 남았다.

## v0.397 최초 시작 검증과 원래 자원 보존

[설계](../../design/runtime-accept-readiness-v0397.md)/[검증](../../evidence/runtime-accept-readiness-v0397-2026-10-07.json).

running lock은 최초 검증 완료가 아니다. 기존 accept_ready까지 같은 원래 worker로 기다리며
5초 제한·실패 검사·소비된 시도·원래 자원을 보존한다. thread 조기 종료/검증 실패 뒤 자동 재생성하지 않는다.
같은 CPU service의 metadata 재시작은 기존 owner/plan/ports·record bytes/inode만 재사용한다.
이는 전체 creator/parent/root/app/GPU 복구와 다르다. 이미 수락한 효과는 원래 handle로 drain한다.
관측 timeout이나 준비/종료 신호로 Unknown·예약/Credit/slot을 해제하지 않는다.
이번 actual 요청/exec/host/mount/RBAC/NET/BPF/GPU/managed DB/Unknown 변경은 0이다.
새 /tmp DB만 사용했고 보호 SQL001..062/uv.lock·원본11·동결45·native62·역사 원문을 검증했다.
이미 승인된 동일 host 조합은 재요청하지 않는다. 실제 효과 직전 원래 UID/boot/held resources/영향을 재확인한다.
과거 FD census와 image350/payload9b8e9c8/native pair365를 이번의 새 actual 수용으로 표시하지 않는다.

## v0.396 원래 member 공급·metadata 재시작 경계

[설계](../../design/runtime-gpu-host-member-v0396.md)/[검증](../../evidence/runtime-gpu-host-member-v0396-2026-10-07.json).

같은 원래 plan/builder/lease/member/source/listener만 metadata owner 재시작에 재사용한다.
builder attempted나 실패를 초기화하지 않는다. 후검사 실패로 반환된 자원도 원래 builder에 남기며 자동 close/adopt/rebuild하지 않는다.
전체 creator 소실은 metadata 재시작과 다르다. 기존 Unknown/root/member claim·중앙 예약/Credit/slot을 timeout/임의 SQL/새 tenant로 지우지 않는다.
기존 host 조합 승인 범위는 반복하지 않되 actual 대상/원래 UID/boot/현재성/구체 영향은 직전 재확인한다.

## v0.395 fresh 효과와 원래 Unknown/Owned 분리

[설계](../../design/runtime-gpu-host-native-v0395.md)/[검증](../../evidence/runtime-gpu-host-native-v0395-2026-10-07.json).

원래 writable S1 연결을 다른 worker/thread로 공유하지 않는다. 같은 private directory/database inode와
원래 inputs/header/PID를 pin한 read-only view로 불변 이력과 stop marker를 재검사한다. clone/adoption/cache는 없다.
원래 creator metadata→runtime→host/manager 잠금을 유지하며 startup 중 owner 게시 경쟁도 같은 순서를 따른다.
root/deadline/grant 준비 실패 뒤 original node/bootstrap/root slot·원래 unit/grant/Open/source/claim은 남는다.
fresh 효과는 signed journal intent 뒤에도 host deny를 재검사한다. 보존된 Unresolved 읽기에는 새 admission을
요구하지 않지만 원래 중앙 권한/이력·caller/kernel을 확인하고 재실행은 허용하지 않는다. Owned 정리도 같은 권한이다.
same live node는 boundary를 rebind하지 않으며 closed original journal 복원만 기존 rebind 계약을 사용한다.
host stop marker·job done·fixture Open은 독립 GPU fence/물리 반환/정산이나 Unknown/Credit/slot 해제 권위가 아니다.
전체 original owner의 parent/root/app 복구·운영 native-current/driver-FD와 actual GPU/P2/P3/RC는 아직 미완료다.
이번 actual은 GET-only/exec0·원래 UID/boot/helper 재확인이다. host/BPF/GPU/NET/RBAC/DB/Unknown 변경과 보존35DB 접촉0이다.
같은 host 권한은 반복 승인 요청하지 않는다. 실제 root BPF의 parent 밖 신규 open 영향과 원래 foreign FD 조건은
배포 전 현재 scope/원래 host/init/root/parent·기존 승인과 대조한다. 기존 GPU FD/DMA를 소급 철회했다고 해석하지 않는다.

## v0.394 원래 creator job만 종료하는 복구 이력

[설계](../../design/runtime-gpu-host-stop-v0394.md)/[검증](../../evidence/runtime-gpu-host-stop-v0394-2026-10-07.json).

전체 original owner가 없어도 독립 승인 외부 root actor는 same init/boot/PID·user ns와 원래 S1 Known creator를
재검사해 TERM-only StopUnit 한 번만 요청한다. actor는 original parent 밖이어야 하며 parent/GPU/app unit은 종료하지 않는다.
Subscribe는 효과 전에 같은 stream에 설치한다. 유실/timeout 뒤 새로운 actor/listener/404/matching unit을 근거로
Unknown을 완료하거나 재신호하지 않는다. 살아 있는 원래 actor의 accepted job/original listener만 기록을 보완한다.
기존 daemon/GPU/root/중앙 Unknown과 원문·예약/Credit/slot은 남는다. JobRemoved done은 fence/물리 반환/정산이 아니다.
새 host v2는 TERM/no SIGKILL/5초를 명시하며 기존 v1 request/digest/Description/생성 속성은 바꾸지 않는다.
private module CLI는 same S1 read-only snapshot과 directory/database inode custody 뒤 writable로 다시 연다.
정책·현재성·파일 drift는 효과 전에 거절한다. stop intent는 host admission deny marker이지 전체 member fence는 아니다.
actual GET-only/exec0이며 이번 실제 unit 생성/종료/BPF/GPU 집행과 보존35DB 접촉은0이다. 로컬 fresh /tmp PG만 사용했다.
다음 기존 Owned parent/root/app·운영 CRI/native/member 공급/전체 owner 시험→actual GPU·중앙 정산→동일 P2/P3/RC다.
같은 host 권한 승인 반복·새 tenant/회계기/whitelist fallback 없음·첫 배포판 미완료다.

## v0.393 original daemon owned 종료와 host 수명 이력

[설계](../../design/runtime-gpu-host-runtime-v0393.md)/[검증](../../evidence/runtime-gpu-host-runtime-v0393-2026-10-07.json).
새 시작은 host 배치/current 뒤 original creator/child만 허용한다. 새 owner나 matching child로
Unknown을 채택하지 않는다. private module inspect는 같은 S1 read-only이며 host 효과가 없다.
owned metadata stop은 새로운 PID1/admission 없이 original held child/pidfd만 SIGTERM한다.
GPU claim/root installer slot이 있으면 단순 stop을 거절하며 startup Unknown은 terminal abort 뒤에도 남는다.
StopIntent/timeout은 재신호·SIGKILL·GPU 반환·Credit/slot 해제 권위가 아니다. 기존 host unit/PVC/raw는 보존한다.
actual GET-only의 동일 UID/boot/Ready2/helper 재확인은 host unit/GPU/정산/RPO/RTO 수용이 아니다.
첫 coarse assertion 거절 뒤 같은 scope 재확인이 통과했고 최초 정확한 원인은 미확정이다.
FD의 inode/소유권/mode/nlink/size/mtime/ctime은 pin하고 읽기로 바뀔 수 있는 atime은 custody로 쓰지 않는다.
새 /tmp PG/공식 offline 여정만 수행했으며 보존35DB 시작/migrate/접촉0·host/NET/RBAC/DB/Unknown 변경0다.
다음 전체 owner/host 수명·정리 복구/운영 member 공급→실제 GPU·중앙 정산→동일 P2/P3/RC다.
동일 승인 반복/일반 system.slice·whitelist·새 tenant/회계기 우회 없음·첫 배포판 미완료다.

## v0.380 actual READ ONLY와 로컬 client 결과의 분리

[설계](../../design/runtime-product-client-budget-v0380.md)/[검증](../../evidence/runtime-product-client-budget-v0380-2026-10-06.json).
13:42:26 UTC 동일 subject/UID/boot/API350·TLS200·Ready node2/Pod6를 확인했다. 제품 역할
gp_api의 REPEATABLE READ/READ ONLY는 적격0/Unknown 예약1·Credit1/usage·ledger0/schema62다.
원래 선언 nodes2/GPU0는 실제 노출/반환/fence·pool/예산 격리 근거가 아니다. 실제 접촉은 이
읽기 전용 조회뿐·host/network/RBAC/자격/DB DML·Unknown 변경0·보존35DB 시작/migrate0다.
제품 IO10에서 timeout 없이 거절된 TEST 경로는 actual positive/native/GPU 수용이 아니다.
기존 중앙 복구/원장/Credit을 유지하며 SQL/timeout/새 tenant·DB 우회 없음이다. 승인된 동일
host 조합은 반복 질문하지 않고 추가 NET 생성의 기존 자동 검토 거절을 우회하지 않는다.

## v0.379 전체 해시와 메모리/authority 경계

[설계](../../design/runtime-executable-digest-v0379.md)/[검증](../../evidence/runtime-executable-digest-v0379-2026-10-06.json).
fresh 전체 실행파일 bytes를 매번 해시하며 임시 메모리만 제한한다. FD/완전 seal/전후 identity/
boot/ticks/namespace/pidfd/현재성/lease/CAS·native·기존 중앙 회계는 유지한다. digest/메모리
통과는 physical allocation/return/fence·Unknown/Credit/호출 slot 해제 또는 복구 권위가 아니다.
actual image350/payload9b8e9c8/pair365·마지막 중앙 v375 11:35:49 UTC는 이전 이력이다.
이번 actual 접촉/host/network/RBAC/DB/Unknown 변경0·보존35DB 시작/migrate0이며 로컬 DB는
새 /tmp PostgreSQL만 사용했다. offline 로컬 복구의 합성 외부 원문은 actual RPO/RTO/RC가 아니다.
추가 NET 생성 검토 거절은 우회하지 않고 승인된 동일 host 조합은 반복 질문하지 않는다.

## v0.378 ACK 복원과 물리·회계 경계

[설계](../../design/runtime-control-observation-v0378.md)/[검증](../../evidence/runtime-control-observation-v0378-2026-10-06.json).
control ACK send5초 이하/finally timeout 복원은 동일 metadata 수명만 보호한다. native kill/
reconnect/replay·source/key/journal/새 회계·Unknown/Credit/중앙 slot 해제는 없다.
TEST 관측60초는 제품 CRI10/Control5/metadata60·실행 기한이나 lease 변경이 아니다.
새 offline 로컬 dump/restore의 합성 외부 원문은 실제 복구/RPO/RTO/정산/fence로 올리지 않는다.
actual image350/payload9b8e9c8/pair365/중앙 마지막11:35:49 UTC는 이전 이력·이번 actual 변경0이다.
추가 NET 검토 거절은 우회하지 않으며 승인된 동일 host 조합은 반복 질문하지 않는다.

## v0.377 ACK 유실의 정리와 실제 권한 경계

[설계](../../design/runtime-daemon-reply-budget-v0377.md)/[검증](../../evidence/runtime-daemon-reply-budget-v0377-2026-10-06.json).
metadata peer가 읽기를 멈춘 ACK 전송만 기존5초로 제한한다. accepted idle silence는 무제한이며
native work/실행 기한·Go metadata60·중앙 회계는 바꾸지 않는다. timeout 뒤 소비한 SAME member/
원문/claim·재시작 거절을 유지한다. TEST peer socket close는 fixture 정리이지 physical fence가 아니다.
이번 actual 접촉/host/network/DB DML/Unknown 변경0이다. 추가 NET/Pod 범위 자동 검토 거절은
우회하지 않았고 기존 privileged helper로 CNI를 실행하지 않았다. actual image350/payload9b8e9c8/
pair365·보존35DB/SQL/lock·역사 raw를 유지한다. 새 /tmp offline 여정/복구는 모의 runtime/합성
external proof이며 actual RPO/RTO/CPU/GPU/중앙 수용이 아니다. 다음은 원래 적격 source/Owned/
현재 중앙 복구·추가 범위 승인 후 현재 환경/실제 제한 CNI·same CPU/GPU → 동일 P2/P3/RC다.

## v0.375 TEST namespace와 실제 CNI 영향 구분

[설계](../../design/runtime-daemon-cni-privilege-v0375.md)/[검증](../../evidence/runtime-daemon-cni-privilege-v0375-2026-10-06.json).
새 CNI3cap E/P/B·I/A0·NNP1 프로파일은 현재 로컬 자식 TEST user/net namespace에서만
검증했다. v368 native10+PTRACE 접근과 다르며 NET_ADMIN의 interface/route/firewall 및 NET_RAW
packet 효과를 actual 대상·기존 승인에 대조해야 한다. 이번 host/network/Pod/RBAC/mount 변경0다.
actual READ ONLY는 같은 UID/boot/subject·두 node/API 정상·적격0/Unknown1·usage/ledger0다.
권한 성공을 새 admission/물리 반환/fence로 올리지 않으며 같은 Unknown의 SQL/timeout/새
namespace·tenant·DB 우회 없음이다. own daemon stop은 fresh current와 분리하고 원문을 보존한다.
두 새 private root의 final346/346/offline/wheel-only TEST raw와 최초 실패를 보존한다.
보존35DB/managed DB 시작·migrate·DML0·새 자격/source/key/journal0이다. actual pair/image 유지다.

## v0.374 로컬 종료·보존과 실제 승인 범위

[설계](../../design/runtime-regression-corrections-v0374.md)/[검증](../../evidence/runtime-regression-corrections-v0374-2026-10-06.json).
원래 전수의 known TEST helper pidfd 보조 종료는 개발 host의 자기 fixture 한 개만 대상으로 했다.
실제 native/cluster fence·Unknown 반환이 아니다. 최종 관련331/331·새 offline 로컬 PG 여정/
dump·restore를 완료했으며 두 private root와 raw는 보존한다. 보존35DB 시작/migrate0이다.
이번 actual cluster 접촉/host·mount·RBAC·credential·production DB 변경0이다. image350/
payload9b8e9c8/native pair365 그대로이며 마지막 actual 조회는 v0.373 이력이다.
hostPID/AppArmor Unconfined/승인 capabilities/RO host root/RW platform-parent 조합은 반복 질문
없이 기존 대상·영향과 대조한다. 이 승인은 원래 source/Owned/현재성이나 물리 반환 증거가 아니다.
다음 P1-O3의 명시 CNI 실행 권한/네트워크·수명 영향과 원래 적격 중앙 복구를 함께 검증한다.
같은 Unknown의 SQL/timeout/새 DB·tenant 우회나 generic helper/setns 우회 없음이다.

## v0.373 요청 자원·중앙 위험·CNI 실행의 구분

[설계](../../design/runtime-regression-preflight-v0373.md)/[검증](../../evidence/runtime-regression-preflight-v0373-2026-10-06.json).
actual 두 node/API 정상이며 Unknown immutable 요청은 두 node/GPU0다. 이것은 실제 장치 노출0,
물리 반환/fence·예산 격리 또는 새 admission 권한이 아니다. CPU/메모리/Credit 위험을 유지한다.
현재 Unknown1/적격0/usage·ledger0·host/DB/권한/credential 변경0·보존35DB 접촉0이다.
Cap0 daemon Version과 실제 non-host-network CNI는 다르다. 제품 caller의 IO 전 current/Pod-LWS
검사는 이미 있으며 중복 source/helper/권위/회계 대신 실행 privilege의 구체 영향과 기존 승인을
대조한다. 같은 host 조합 승인 반복·Unknown 강제 해제/새 DB·tenant 우회 없음이다.
원래 session73667/네 handle의 전수 회귀가 실행 중이다. 종료 전 소스 변경/새 실행으로 교체하지
않으며 문서-only checkpoint를 전체 RC로 올리지 않는다. terminal 뒤 type 보정부터 이어간다.

## v0.372 권한 승인과 중앙 적격성·복구 범위의 구분

[설계](../../design/runtime-current-admission-audit-v0372.md)/[검증](../../evidence/runtime-current-admission-audit-v0372-2026-10-06.json).
승인된 host 조합을 다시 묻지 않는다. 현재 두 node/API 정상이어도 같은 tenant의 Unknown 노출로
새 예약은409 거절된다. 실제 installed READ ONLY 진단이며 공개 사용자 인증/admission은 아니다.
제품/DB/권한/credential/host 쓰기/Unknown 변경0다. 지정 custody 경로 부재는 과거 source/다른
실행 부재·반환/fence가 아니다. 일반 batch/Job/DDP 복구를 사용자 LWS에 적용하지 않는다.
원래 독립 source/Owned와 existing serving candidate/challenge/attest/decide를 통한 심사가 필요하다.
새 source 소급 증명·SQL/timeout/새 namespace/DB/tenant 우회·Unknown 강제 해제 없음이다.
별도 첫 설치로 전환하려면 미확정 실행과 공유 physical pool/상위 예산 위험의 격리 근거·대상
신원/영향을 먼저 고정한다. 원래 DB/원문/설치/35DB를 보존하고 그 대상에서 P1/P2/P3를 같은
설치로 수용해야 한다. 최종 집중8/8·전체9,743 수집만이며 실제 CPU/GPU/전체 RC 수용은 아니다.

## v0.371 기동과 own 정리·전체 복구 경계

[설계](../../design/runtime-original-daemon-process-v0371.md)/[검증](../../evidence/runtime-original-daemon-process-v0371-2026-10-06.json).
실제 cluster/pilot 접촉·node/host 설치·DB/credential/권한/Unknown 변경0이다. actual image350/
nodepayload9b8e9c8/v365 pair·원문/보존35DB를 유지한다. dev host local v5 ELF의 기본 Root socket
chown 실패를 보존하고 TEST UID/GID로 새 prefix에서 검증했다. actual setting 완화가 아니다.
새 기동기는 원래 calling-thread view에서 별도 child만 Cap0/NNP1로 만들고 원래 child pidfd
확보 실패 시 Go 실행 전에 EOF 거절한다. same metadata worker 재시작은 same handle을 유지한다.
fresh input/current 철회 뒤에도 explicit own stop은 별도이며 timeout은 handle/log를 유지한다.
whole manager 유실은 기존 signed Owned다. 새 객체/경로·log·Version·종료를 과거 custody/물리
반환/fence/Unknown·Credit·slot 해제로 채택하지 않는다. 기존 tenant Credit guard를 유지하고
다음 actual 전 현재 권한/Credit·원래 실행의 적격 증거를 fresh 대조한다. 관련573/573·보호63/
11/45/native62/history·own fixture 잔여0·unrelated pytest1 변경0이며 전체 RC는 미실행이다.

## v0.370 metadata 대기와 실제 중앙 조건

[설계](../../design/runtime-original-metadata-budget-v0370.md)/[검증](../../evidence/runtime-original-metadata-budget-v0370-2026-10-06.json).
60초 metadata IO 상한은 lease/실행 deadline/fence/반환이 아니며 더 짧은 caller deadline·취소를
유지한다. native 제어5초·기존 signed Owned/current/CAS/회계는 그대로다. actual READ ONLY
현재 최소 적격 LWS0·Unknown user-LWS Cancel/기한 경과·독립 source/연결0·usage/ledger0·노출
tenant1이다. 예약/Credit Unknown1씩을 SQL/timeout/새 project로 해제/우회하지 않는다.
새 두 arch pair는 /tmp 빌드이며 실제 image350/nodepayload9b8e9c8/v365 pair/원문을 대체하지
않았다. DB DML·새 host observer/Pod·권한/mount/credential 변경0·보존35DB 기동/migrate0다.
다음 같은 승인 범위의 독립 source/Owned/current/same LWS 실제 full CPU/복구/부하 → GPU/P2/P3다.

## v0.369 caller 불확실성·복구 보존

[설계](../../design/runtime-original-sandbox-rpc-v0369.md)/[검증](../../evidence/runtime-original-sandbox-rpc-v0369-2026-10-06.json).
호출기는 독립 installer 요청/동일 concrete lease/service를 사용한다. 응답 유실/철회 뒤 coordinator
소모와 no replay·metadata close/worker restart 유지·전체 manager 유실의 기존 signed Owned 복구다.
timeout/gRPC 단절/Pod 부재/source ACK/socket pin을 native 완료/물리 반환/fence로 올리지 않는다.
첫 병렬 두 Begin 거절은 보존했고 같은 소스 새 /tmp fixture의 단독55 통과는 실제 재전송이 아니다.
기존 metadata5초와 actual 부하 예산 수용은 분리한다. actual cluster/host/권한/mount/DB/Unknown/
credentials 변경0·보존35DB 기동/migrate0·SQL62/lock/11/45/native61/원문 보존이다. actual image350/
nodepayload9b8e9c8/v365 pair를 새 로컬 wheel로 교체하지 않았다. 다음 같은 승인 범위의 source/
Owned/current/same LWS 실제 full CPU/복구/부하 → GPU 정산/멀티노드 → P2/P3/RC다.

## v0.368 명시 native cap 영향·접근 Pod 정리

[설계](../../design/runtime-native-access-live-v0368.md)/[검증](../../evidence/runtime-native-access-live-v0368-2026-10-06.json).
native10+PTRACE 명시11cap은 file/신호/user/cap/device-node 접근 영향이 있다. 같은 isolated pilot
승인과 비교한 이번 효과는 original cgroup view 및 calling-thread effective cap 변경/복원뿐이다.
privileged helper RW/setns 우회·native task/OS unit/GPU·source/key/journal·host 쓰기0다. known UID
8ce285c3-e0a0-4fd0-90e4-2026cc60861f Pod1만 정리/fresh 부재·44artifact/root/v365 pair/log/receipt/
빈 stage·actual image350/nodepayload9b8e9c8 보존이다. 중앙 Unknown/독립 출처0/usage·ledger0를
유지하며 접근 성공/Pod 부재를 fence/물리 반환으로 해석하지 않는다. 보존35DB·credentials 변경0다.
다음 original source/Owned/current/same LWS 실제 full CPU/복구 → GPU 중앙 정산/멀티노드 → P2/P3/RC다.

## v0.367 지정 custody 부재와 원래 CNI 보존

[설계](../../design/runtime-prestore-member-graph-v0367.md)/[검증](../../evidence/runtime-prestore-member-graph-v0367-2026-10-06.json).
actual Unknown user-LWS의 중앙 독립 allocation/release source/연결은0이다. 두 node 지정
`/var/lib/gpu-platform/runtime-custody`는 metadata 부재(workstation1 parent 존재/spark parent 부재)다.
다른 경로/실행 부재·물리 반환·fence가 아니다. 새로운 key/journal/source로 소급 재채택하거나 SQL/
timeout/새 tenant·project로 노출 보호/Unknown을 해제·우회하지 않는다. 중앙 READ ONLY·helper
RO mount/UID/image 전후 대조·node exec 시도5/최종읽기2·key/원문 내용 읽기0·helper 권한/host 쓰기0다.
Python 부재/첫 stat 가정 오류 원문을 보존했다. 기존 actual image350/nodepayload9b8e9c8/v365 pair/
root/state/log/receipt·보존35DB는 유지한다. 로컬429/429·offline7/31/27/585는 실제 CPU/GPU가 아니다.
pre-store gate 이전 CNI/netns 효과는 이미 있을 수 있다. 실패는 준비 lost만 만들며 기존 CNI 원문/
namespace/native task를 자동 파괴하지 않는다. Owned는 기존 signed 복구만 사용한다. 다음 P1-O3
독립 original source/Owned/current·same LWS 실제 full CPU/복구 → GPU 비영 중앙 정산/멀티노드 →
동일 offline P2 → 실제 P3/전체 RC다. 같은 승인 반복 없음·첫 배포판 미완료다.

## v0.366 동일 creator/source 수명과 실제 중앙 현재성

[설계](../../design/runtime-creator-source-lease-v0366.md)/[검증](../../evidence/runtime-creator-source-lease-v0366-2026-10-06.json).
metadata worker restart는 동일 creator/lease/plan/listener다. 전체 manager 유실은 기존 signed Owned
복구이며 새로운 pidfd/coordinator를 과거 기원으로 채택하지 않는다. metadata close는 RPC 기다림/
borrowed FD close/native 취소/물리 release가 아니고 원래 source Finish/drain을 보존한다.
현재 exact API Pod UID/image350/두 node Ready·TLS health200·API 역할 managed pilot DB READ ONLY
조회에서 Unknown 예약/Credit1씩·기한 경과 Cancel LWS2·usage/ledger0다. 권한 endpoint 수용이 아니다.
새 Pod/host/node exec·credentials 회전·DB DML·보존35DB 기동/migrate·Unknown 해제0다. v365 pair/
원문·node 설치9b8e9c8/site-packages 유지, 신규 lease는 fresh local wheel까지이며 node upgrade는 아니다.
다음 actual 독립 출처/Owned 복구/current 중앙/same LWS full CPU·GPU 정산 → P2/P3/전체 RC다.

## v0.365 원래 creator 입구와 종료/복구 경계

[설계](../../design/runtime-original-creator-v0365.md)/[검증](../../evidence/runtime-original-creator-v0365-2026-10-06.json).
승인된 same hostPID/Pod-only Unconfined/세-cap/RO host root/RW parent로 새 격리 Pod만 실행했다.
새 `/var/lib/gpu-platform/runtime-creator-v0365`의 pair/config/root/state/0600 로그/receipt·빈 stage와
기존 runtime-pilot44artifact/v363 root pin/site-packages를 보존한다. Pod UID
`5d53aa88-7ff0-4156-ae4d-10cba669f467`만 조건부 정리/fresh 부재 확인, 원래 child pidfd exit0/view
복원·정리 뒤 RO helper 원문 readback이다. helper RW/setns 우회·native Create/unit/GPU/DB 변경0다.
pidfd Clone/새 요청/UID-only를 복원 근거로 쓰지 않으며 transport 종료는 작업 취소/physical release가
아니다. 기존 signed journal/current/중앙 AND·Owned cleanup/OS deadline 복구 연결은 다음 P1-O3이다.
보존35DB/Unknown/Credit/slot은 그대로다. 현재 제품4/OIDC1·두 node Ready다.

## v0.364 최초 admission 검사와 복구 경계

[설계](../../design/runtime-installer-admission-access-v0364.md)/[검증](../../evidence/runtime-installer-admission-access-v0364-2026-10-06.json).
admission_access는 새 service/source 첫 bind 전에만 실행한다. metadata worker restart/close·Owned
정리/서명 복원에는 fresh capability/source/user process를 다시 요구하지 않는다. native first의 현재
중앙/source/OS/signed 검사·원래 lease/current/CAS/원자 회계는 계속 필요하다.
actual helper는 권한·mount 불변/RO, 현재 prefix의 원래 v363 root pin(64512,1868608)·44artifact·held
FD 보존을 확인했다. setns/host 쓰기·source/daemon/native/unit/GPU 호출0이며 기존 root/state/log/
receipt/capsule/cache·site-packages9b8e9c8을 보존한다. helper 권한을 native 실행 승인으로 올리지 않는다.
보존35DB 기동/migrate0·Unknown/Credit/slot 해제0·ordinary RKE2/CNI/unit/RBAC/Secret/DB/GPU 변경0다.
로컬 API/DB 관련 시험은 새 /tmp PG만 사용했고 모든 original terminal 뒤 fixture 잔여0을 확인했다.

## v0.363 승인된 실제 진입·복원과 보존 상태

[설계](../../design/runtime-original-view-live-v0363.md)/[검증](../../evidence/runtime-original-view-live-v0363-2026-10-06.json).
hostPID/Pod-only AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW
platform-parent는 명시 승인됐다. 새 Pod에서 한 thread의 cgroup view만 진입/복원했고 기존 helper
RW/setns 우회0다. Cap0 original daemon child는 original held pidfd로 종료·terminal exit0를 확인했다.
known UID Pod만 정리했으며 node prefix/44artifact·새 Root0700 root/state·Root0600 log/receipt·빈
Root0755 stage-v0363·기존 capsule/cache/원문은 보존한다. root/state가 이제 존재하므로 최초 절차를
지워 재실행하지 않는다. node 설치 payload9b8e9c8/site-packages 그대로이고 두 최신 module만 메모리
실행했다. source/signed key/journal/custody·OS unit/native/GPU 요청은 없다. 일반 RKE2/CNI/unit/
RBAC/Secret/DB/GPU·Unknown/Credit/slot·보존35DB 변경0다. 종료/부재는 GPU 반환/fence가 아니다.

## v0.362 이력 capture 입력과 service/view 수명 연결

[설계](../../design/runtime-sandbox-kernel-capture-v0362.md)/[검증](../../evidence/runtime-sandbox-kernel-capture-v0362-2026-10-06.json).
`capture_original`은 이미 준비한 view의 kernel 신원을 읽기만 한다. 운영자는 view 진입 뒤 원래
installer/creator/service를 구성하고 member·모든 worker/handle 종료 뒤 복원한다. whole manager 복구에
이 함수를 새 기원으로 쓰거나 이전 signed identity/key/journal을 재작성하지 않는다. 기존 native/OS/
current/중앙 lease·정산 경로는 유지한다. actual node 설치9b8e9c8·staging3/capsule/원문/cache를 보존한다.
이번 actual metadata는 두 node/제품 Ready·정리된3Pod/차단 fourth 이름 부재 확인뿐이며 node exec/
변경0이다. v361 새 SYS_ADMIN 조합은 auto-review 차단/승인 대기·helper RW/setns 우회0다.
보존35DB 시작/migrate0·새 /tmp PG0·ordinary RKE2/CNI/unit·DB/GPU/Unknown/Credit/slot 변경0이다.

## v0.361 actual 진단3Pod 정리·새 권한 차단·원래 view 복원

[설계](../../design/runtime-cgroup-view-v0361.md)/[검증](../../evidence/runtime-cgroup-view-v0361-2026-10-06.json).
system namespace/workstation1 actual 진단 Pod3은 각각 known UID 조건으로 삭제하고 현재 부재를
확인했다. hostPID/hostPath2/RW parent·SYS_CHROOT·SYS_PTRACE/Pod-only AppArmor Unconfined 영향을
기록한다. daemon은 시작 전 거절이며 existing Root0700 설치·44artifact·host Python/runc/CNI·PID1은
보존했다. 실제 빈 Root0755 staging `runtime-pilot-stage-v0361`, `runtime-pilot-stage-v0361-identity`,
`runtime-pilot-stage-v0361-lsm`도 보존한다. `runtime-pilot-stage-v0361-view`는 없다.
SYS_ADMIN 추가 네 번째 Pod는 server dry-run만 통과하고 actual create 자동 보안검토 차단/미실행이다.
기존 privileged helper RW 전환/setns로 우회하지 않는다. helper는 unchanged readOnly same-view module
읽기만 했다. 새 original-view primitive는 service/controller identity·workers 생성 전 준비/종료 후
원래 owned FD 복원 계약이며 신원 경로 normalize·옛 signed journal 채택/재작성 수단이 아니다.
복원 실패 시 해당 프로세스를 계속 서비스/재채택하지 않는다. ordinary RKE2/CNI/unit·DB/GPU 설정,
Unknown/Credit/slot·보존35DB 변경0이다. node custody/root/state/log/receipt는 아직 없다.
원본 capsule·원문·node prefix와 `/tmp/gp359.WHgUsZT7/preserved-uv-cache`는 삭제하지 않는다.

## v0.360 실제 node 설치 보존과 임시 Pod 정리

[설계](../../design/runtime-pilot-node-install-v0360.md)/[검증](../../evidence/runtime-pilot-node-install-v0360-2026-10-06.json).
workstation1의 `/var/lib/gpu-platform/runtime-pilot`은 **실제 설치 완료/Root0700**이므로 새 설치를
반복하여 채택/덮어쓰지 않는다. node Python3.12.3의 독립 SHA와 기존 capsule/installer pin을 유지한다.
known UID0cbe9bf8 Pod만 정리했고 actual 설치·local 원본/원문·Root0755 빈
`/var/lib/gpu-platform/runtime-pilot-stage-v0360` host placeholder는 보존했다. placeholder 부재로
보고하거나 prefix/부모를 재귀 삭제하지 않는다. hostPath2/RW platform-parent·SYS_CHROOT만 추가한
실제 영향과 node storage 사용은 있지만 ordinary runtime/CNI/unit·RBAC·Secret·DB·GPU 변경0다.
기존 helper는 readOnly/원래 권한 그대로이며 fresh node package로 PID1 stream/pidfd77·OS loader를
읽기 검증했다. unit/DBus 요청·daemon 시작·native/key/journal 발급은 없다. custody는 아직 미설치다.
signed first/전체 manager 복구는 기존 중앙/현재성/CAS/journal을 재사용해야 하며 OS peer나 Root만으로
권위·Unknown/Credit/slot 해제를 추정하지 않는다. 보존35DB 기동/migrate0다. recoverable 개발 cache
`/tmp/gp359.WHgUsZT7/preserved-uv-cache` 보존/복구 조건도 계속 유효하며 root/cache를 삭제하지 않는다.

## v0.359 개발 disk·private 설치·upstream default path 복구

[설계](../../design/runtime-pilot-install-v0359.md)/[검증](../../evidence/runtime-pilot-install-v0359-2026-10-06.json).
backup filesystem의 비root 가용0으로 새 untracked 파일 apply가 부분 실패했다. 보호 자료와 무관한
ignored `.local/uv-cache` 약533MiB만 `/tmp/gp359.WHgUsZT7/preserved-uv-cache`로 recoverable 이동/
symlink했고 삭제0·가용 약558MiB를 확보했다. `/tmp` root/cache를 삭제하지 않는다. volatile cache이므로
backup 공간 확보 뒤 원래 경로로 복구하거나 별도 새 `UV_CACHE_DIR`를 준비한다. 보존35DB·SQL/lock63·
원본11·동결45·native59/history는 그대로이며 보존35DB 기동/migrate0다.

stdlib installer는 기존/부분 prefix를 채택하지 않는다. 실제414는 실행 전, 후속 import/sys/json/
readonly TMPDIR는 install/postprobe 실패였다. 원문/개별 source/capsule을 보존하고 새 known UID로
검증한다. private TMPDIR·AST 동일 packaged probes가 최종 actual restricted offline 설치를 통과했다.
최초 daemon은 private config여도 upstream이 `/run/containerd`를 생성하려다 exit1이었다. 다음 trial은
그 경로를 Pod-local16Mi emptyDir로 격리하여 실제 paired serve/Version RPC·cap0/NoNewPrivs1·원래
pidfd child 종료/exit0을 검증했다. 노드 경로 공유·readOnly helper RW 전환·capability/SA/
RBAC 승격은 하지 않는다. UID cleanup/404/Version/exit/timeout은 GPU 반환/fence/Unknown 증명이 아니다.
actual host/source owner/sole creator·원래 LWS/CNI/native/OS/signed 복구는 아직 연결해야 한다.
기존 central usage/release·Credit/current/CAS/원자 감사·Unknown을 유지하며 같은 승인 반복은 하지 않는다.

## v0.358 원래 image 누락·입력물 복구와 실제 설치 경계

[설계](../../design/runtime-pilot-inputs-v0358.md)/[검증](../../evidence/runtime-pilot-inputs-v0358-2026-10-06.json).
동일 subject/cluster/ns/node UID/boot/Ready/helper/readOnly mount/access를 전후 대조했다. 원래
known API Pod 이미지의 compressed selected layer가 없어 export가 실패했다. 원래 index/manifest/
config bytes와 공개 registry의 동일 digest layer를 개발 호스트에 준비했으며 실제 store는 수리하지
않았다. token은 메모리에만 두고 redirect에 인증을 전달하지 않으며 raw ref/config/env는 공개하지 않는다.
공식 입력물의 private 실패 출력은 보존하고 재시작 시 채택/덮어쓰지 않는다. 준비 hash/manifest/config
dump/console 성공을 creator·native/OS·allocation/fence 권위로 해석하지 않는다. host/runtime/CNI/
RBAC/Secret/PVC/DB/GPU 변경0·보존35DB 기동/migrate0·actual 제품4 Ready/image350이다.
다음 실제 설치는 stable private prefix·같은 중앙 LWS member·sole creator/source owner·CNI/native/OS/
signed 복구를 현재 승인 pilot의 구체 영향/복구와 대조해 진행한다. readOnly helper를 임의 RW로 바꾸거나
ordinary runtime/전역 CNI를 변경하지 않는다. 같은 승인 반복 없음·Unknown 임의 해제 없음이다.

## v0.357 process user·host Root·복구 경계

[설계](../../design/runtime-sandbox-user-v0357.md)/[검증](../../evidence/runtime-sandbox-user-v0357-2026-10-06.json).
actual current subject/cluster/ns/node/helper/readOnly host mount/access·known API Pod UID를 재대조해
그 sandbox와 original image 숫자 사용자만 읽었다. raw config/env/ref·비밀 공개 없음·actual 제품4
Ready/image350·host/runtime/RBAC/Secret/PVC/DB/GPU 변경0·보존35DB 기동/migrate0다. 새 숫자 사용자
정책은 같은 original metadata/current/CID에 결합하고 signed bootstrap/Known/Owned 복구는 기존 원문/
journal을 사용한다. host Root creator/controller를 내부 UID10001과 혼동하지 않는다. 원래 user 변경이나
전체 owner 손실을 새 admission·UID0 rewrite·새 source/key/회계로 우회하지 않는다. metadata/exit/404/
timeout/fixture로 Unknown·물리 반환·fence를 증명하지 않는다. concrete 전용 sole-creator 실제 설치의
영향/복구는 current approved pilot와 대조하며 ordinary runtime/전역 CNI를 바꾸지 않는다.
같은 승인 반복 없음·실제 full CPU/GPU/전체 manager 복구/P2/P3는 미수용이다.

## v0.356 이력 — 승인 이미지·사용자 연결과 실제 영향

[설계](../../design/runtime-sandbox-image-v0356.md)/[검증](../../evidence/runtime-sandbox-image-v0356-2026-10-06.json).
같은 approved current subject/cluster/ns/node/helper/readOnly host mount/access와 known API Pod UID를
대조해 original sandbox/image 하나만 읽었다. actual API/worker3는 Ready/image350이다. raw config/env/
reference·비밀을 공개/커밋하지 않는다. host runtime/image/unit/native/RBAC/Secret/PVC/DB/GPU 변경0·
보존35DB 기동/migrate0다. local archive pin·peer·같은 CID/current 원문만 재전송하며 새 이미지로
재채택하지 않는다. image metadata는 content-store 불변성·native/OS/allocation/fence 증명이 아니다.
다음 숫자 user 정책/sole creator 설치는 승인된 current pilot 영향/복구와 대조해 실행한다. ordinary
runtime/전역 CNI를 변경하지 않고 host Root controller와 sandbox process user를 분리한다. Known/Owned
복구는 기존 signed 원문/current/journal을 재사용하며 404/exit/timeout/fixture로 Unknown을 해제하지 않는다.
같은 승인을 다시 묻지 않는다. 실제 full CPU/GPU·전체 manager 복구/P2/P3 수용은 아직 남는다.

## v0.355 이력 — CNI metadata·현재 실제 영향/복구

[설계](../../design/runtime-sandbox-cni-v0355.md)/[검증](../../evidence/runtime-sandbox-cni-v0355-2026-10-06.json).
actual 원래 subject/cluster/ns·노드 UID/boot/Ready/helper·제품 image350/Ready를 읽기 전용 대조했다.
host unit/runtime/CNI/namespace·RBAC/Secret/PVC/managed DB/GPU 변경0·보존35DB 기동/migrate0다.
설치자는 canonical CNI parent를 기존 readonly BundleParentPin으로 별도 명시한다. private listener/
leaf 조건은 바꾸지 않는다. 같은 retained plan의 CID/원문/FD/inode만 재전송하며 전체 owner 손실 뒤
새 admission으로 재채택하지 않는다. FD close는 namespace unmount/물리 반환/Unknown 정리가 아니다.
Owned 정리는 기존 signed 원문/current/journal 경로를 쓰고 새 source/key/권위/회계를 만들지 않는다.
전용 daemon의 state/netns 설정/sole creator 설치 영향은 승인된 current pilot와 대조하고 ordinary
runtime/전역 CNI는 변경하지 않는다. 같은 승인을 반복해서 묻지 않는다.

## v0.354 영향·불확실 복구 경계

[설계](../../design/runtime-sandbox-cri-producer-v0354.md)/[검증](../../evidence/runtime-sandbox-cri-producer-v0354-2026-10-06.json).
실제 host/node/runtime/helper/RBAC/Secret/PVC/managed DB/GPU 변경0·보존35DB 기동/migrate0다.
기존 record v1/wire는 보존하고 명시 v2 member reference만 추가했다. strict v1 reader를 위해 새 raw를
trim/재서명하지 않으며 v2 조사/정리 도구를 보존한다. 전용 CRI 실패는 기존 원문/metadata/CNI/name/lease를
보존하고 기존 current/journal의 승인 정리를 사용한다. 이것은 native/fence/물리 반환 권한이 아니다.
Source CNI 설치 입력과 실제 sole creator 도입은 남으며 host 영향/복구를 승인된 격리 pilot와 대조한다.
같은 승인 반복·timeout/404/exit/ACK에 의한 Unknown/Credit/slot 해제는 없다.


## v0.353 영향/복구 경계

[설계](../../design/runtime-sandbox-oci-transport-v0353.md)/[검증](../../evidence/runtime-sandbox-oci-transport-v0353-2026-10-06.json).
실제 host/runtime/helper/RBAC/Secret/PVC/managed DB/GPU 변경0이고 새 /tmp 로컬 시험뿐이다.
기존 enrollment listener/원래 peer/CAS record와 source plan을 그대로 보존한다. 같은 retained plan의
metadata worker 재시작은 동일 CID/OCI만 재전송하며 전체 manager/새 source 복원 권한은 아니다.
최초 실패·late receipt·외부 CID/현재성 거절을 다른 creator/default runtime/Unknown 해제로 우회하지
않는다. 다음 actual CRI 설치의 구체적 host/runtime 영향은 승인된 격리 pilot 대상과 대조한다.

## v0.352 영향/복구 경계

[설계](../../design/runtime-sandbox-original-oci-v0352.md)/[검증](../../evidence/runtime-sandbox-original-oci-v0352-2026-10-06.json).
이번은 local 코드·새 /tmp 시험이다. actual image350을 변경하지 않았다. 기존 native manifests/
source43은 보존하고 producer build manifests를 별도로 추가했다. 개발 공개 dependency cache 보충 뒤
최종 시험은 offline이다. existing host/helper/RBAC/Secret/PVC/managed DB/GPU·보존35DB 효과0다.
legacy 이름과 target 원문은 유지하며 새 naming의 Owned 정리에는 그 field를 읽는 reader를 남겨야 한다.
새 source/기한/404/fixture로 Unknown/물리 반환을 증명하지 않는다. 동일 승인은 반복하지 않는다.

다음 P1-O3은 pre-store original producer의 인증 transport·실제 전용 CRI 생성 호출/sole creator 설치,
full CPU native/절대 OS·단절/전체 manager crash/Root 복원·철회/경쟁/부하다. 이후 actual GPU allocation/
fence/Open·같은 사용자 LWS 비영 중앙 정산·멀티노드/진척·ETA/중지/drain → 동일 offline P2 공식
API/CLI/worker 여정 → P3 actual 장애/복구/RPO/RTO·고정 전체 RC다. 첫 배포판 미완료·동일 승인 반복 없음.

v0.351 [설계](../../design/runtime-sandbox-oci-approval-v0351.md)/
[검증](../../evidence/runtime-sandbox-oci-approval-v0351-2026-10-06.json): fresh same subject/cluster/ns/node
UID·boot/Ready·helper/readOnly host mount/access를 대조해 현재 API Pod UID 하나의 crictl pods/inspectp만
읽었다. raw OCI/env는 공개하지 않고 field/count/hash만 보존했다. 이 canonical runtimeSpec SHA를
bundle raw SHA/승인 template·native/GPU/fence 권한으로 사용하지 않는다. AFTER에서도 제품4 Ready/
image350·original node/helper를 확인했다. 이번 host file/config/runtime/RBAC/observer·Secret/DB/GPU
변경0·보존35DB 기동/migrate0이며 local351은 실제 미배포다. 새 writer/installer 효과는 기존 승인과
구체적으로 대조한다. 같은 승인/반입을 반복하지 않는다. SQL/lock63·원본11·동결45/native43/history와
원래 signed descriptor를 보존하며 cold PID1 restore 실패/actual whole manager 복원은 아직 미수용이다.

## v0.350 이력

v0.350 [설계](../../design/release-runtime-candidate-v0350.md)/
[검증](../../evidence/release-runtime-candidate-v0350-2026-10-06.json): same subject/cluster/ns/node boot/
helper UID/readOnly mount/access를 확인해 workstation1/amd64 cache 반입과 제품4 image-only CAS를
수행했다. 현재 actual API·worker3 image는 local-v0350/config ID b4b88a…이며 제품 payload235b910이다.
비release 자격·DB/archive PVC UID/Bound·archive mount·OIDC v0.236을 보존했다. TLS live/ready와
멱등 재실행을 수용했지만 DB5역할/actual fault-rollback/whole CPU native/OS/GPU 수용은 아니다.
임시5객체는 known UID로 정리했고 listener0 뒤 사본3개만 삭제했다. 원본 kubeconfig/key/outbox/
history·node image·forensic plan/receipt를 보존했다. 삭제 사본 복구/secure erasure는 보장하지 않는다.
새 RBAC/observer/helper권한/전역 host·runtime·GPU/BPF/Unknown 해제·직접 DB migrate는 없다.
롤백은 기존 archive/서명 원문을 덮어쓰거나 trim/재서명하지 않으며 새 raw를 읽는 정리 도구가 필요하다.
이 이미지 update를 P3 전체 복구 수용으로 해석하지 않는다. 보존35DB 기동/migrate0·보호63/11/45/
native43/history 유지·동일 승인 반복 없음이다.

## v0.349 이력

v0.349 [설계](../../design/runtime-sandbox-recovery-v0349.md)/
[검증](../../evidence/runtime-sandbox-recovery-v0349-2026-10-06.json)은 같은 signed CPU 원문을 Owned-only
metadata로 복원한다. legacy 원문 없는 bootstrap은 새 source receipt를 만들지 않는다. 명시 독립 승인된
새 Root controller의 현재 kernel/boot/PID·user/ELF/native pin/중앙 권한을 확인하며 원래 signed controller/
shim/descriptor는 보존한다. 새 권위/key/journal/회계·namespace 진입·Unknown 해제는 없다.
실제 Root/native/absolute OS/whole manager crash 수용은 아직 아니며 actual child는 metadata-only다.
cold restore PID1 연결 불가 시 fail-closed이며 재연결 fallback을 추가하지 않았다. 이번 actual cluster/
host unit/node/helper 권한/Secret/managed DB/GPU 효과0·보존35DB 기동/migrate0다. SQL001..062/lock·
원본11·동결45/native43·역사 raw 보존·같은 승인 범위 대조 후 진행·동일 승인 반복 없음을 유지한다.
새 loader의 legacy 읽기만 호환되며 이전 strict loader의 새 raw 필드 읽기를 보장하지 않는다.
롤백은 원문 trim/재서명 없이 해당 자료를 읽는 정리 도구를 보존해야 한다. actual upgrade/rollback 수용은 남는다.

## v0.348 이력

v0.348 [설계](../../design/runtime-sandbox-service-v0348.md)/
[검증](../../evidence/runtime-sandbox-service-v0348-2026-10-06.json)은 explicit 원래 handles/private listener4와
기존 source/control/enrollment/CPU installer의 운영 수명을 조립한다. 같은 worker 재시작만 검증하며
전체 manager crash 복구/sole creator 설치를 수용하지 않았다. node bundle 부모0711을 chmod하지 않고
별도 readonly pin을 쓰며 private source/listener/CID/root/key 조건은 유지한다. 이번 pilot metadata 읽기 외
exec/host unit·namespace·node/helper 권한/Secret/managed DB/GPU·보존35DB 변경0이다. 모든 원래 관련
pytest terminal 뒤 source를 보완했고 초기 관측 assert/Finish-only drain은 최종 통과와 구분한다.
SQL001..062/lock·원본11·동결45/native43·역사 raw를 보존한다. 다음 actual sole creator/source-control 설치,
CPU native/독립 OS/client-agent 단절/전체 manager/부하 → actual GPU/LWS → 같은 offline P2/P3다.
같은 승인 범위는 실제 대상/수명/영향/rollback을 대조해 진행하며 동일 승인은 반복하지 않는다.

## v0.347 이력

v0.347 [설계](../../design/runtime-sandbox-installation-v0347.md)/
[검증](../../evidence/runtime-sandbox-installation-v0347-2026-10-06.json)은 같은 original source/control에서
pre-CID 설치 입력을 actual post-Start Connect/receipt/CID/bundle pin으로 연결한다. PID1 OS 연결/claim은
authenticated first 뒤 기존 경로가 맡는다. source 종료는 unbound reader만 닫고 기존 native authority/
manager custody를 보존한다. 현재 pilot 두 노드 original UID/boot/Ready/helper/readOnly mount를 전후
읽기 전용 대조했으며 exec/host unit·namespace·node/helper 권한/Secret/managed DB/GPU 변경0다.
초기 sandbox 네트워크 거절은 cluster outage가 아니다. TEST Finish 누락 진단은 알려진 fixture에 metadata
Finish만 전달해 drain했으며 native 취소/Unknown 해제와 다르다. final 회귀에 초기 실패를 합산하지 않는다.
SQL001..062/uv.lock·원본11·동결45/native43·역사 raw를 보존하고 보존35DB 기동/migrate0다.
실제 sole creator 설치/CPU native·독립 OS·단절 복구 → actual GPU/LWS → 같은 offline P2/P3는 남는다.
동일 승인은 반복하지 않으며 새 영향은 구체적 기존 승인 범위와 대조한다.

## v0.346 이력

v0.346 [설계](../../design/runtime-original-worker-view-v0346.md)/
[검증](../../evidence/runtime-original-worker-view-v0346-2026-10-06.json)은 명시 설치한 원래 실행 shim view와
controller view를 같은 signed custody/현재 권한으로 연결한다. 실제 host namespace 진입·unit/cgroup·
node/helper 권한·Secret/managed DB/GPU나 보존35DB 변경은 없다. 개발 호스트 제약을 cluster 장애로
해석하지 않는다. original pytest가 terminal/같은 fixture host 잔여0 뒤에만 TEST를 보완했고 제품4는 그대로다.
최신 검증은 보완52 전체 재실행·변경 없는629의 동일 source 대조와 actual local/fixture 양성을 분리한다.
SQL001..062/lock·원본11·동결45/native43·역사 raw를 보존한다. 실제 sole creator source/control 설치·CPU
native/absolute OS·client/agent 단절/원래 manager 재개 → actual GPU/LWS → 같은 offline P2/P3가 남는다.
metadata lease/ACK/exit/absence/서명을 실제 fence/물리 반환/Unknown 해제나 전체 manager 복구로 바꾸지 않는다.
같은 승인 범위는 환경/영향을 대조해 진행하고 반복 질문하지 않는다.

## v0.330 이력

v0.330 [원래 pause source](../../design/runtime-pause-source-v0330.md)/
[증거](../../evidence/runtime-pause-source-v0330-2026-10-05.json)는 원래 typed identity·pinned record/pidfd/ELF/
namespace와 같은 current/한 publication/불확실 이력을 유지한다. Finish/ACK/fixture가 native 권한·반환/정산
권위는 아니다. 기존 stale CID record를 새 enrollment로 우회하지 않는다. Python CPU owner/plan/provider의 운영
설치와 전체 manager crash 복구는 아직 미수용이다. 다음 설치의 listener/held handle/native permission/deadline/
kernel custody·image/OCI 지원/host 영향/restart/rollback은 이미 승인된 exact pilot 범위와 대조해 진행한다.
동일 승인은 반복하지 않는다. actual pilot/host runtime/node/Secret/GPU/managed DB 변경0·보존35DB 기동/migrate0다.
SQL001..062/lock/원본11/동결45/역사 raw·원래 Go manifests는 보존한다. 로컬 DB는 새 /tmp PG만 사용한다.
종료 점검의 이번 fixture 잔여와 무관한 프로세스 관측/변경0은 새 증거를 따른다. Unknown/Credit/slot은 timeout/
임의 SQL로 해제하지 않는다. actual CPU/provider/manager → GPU/LWS → 같은 offline P2/P3가 남는다.
관련 회귀 실패2는 미해결이다. 먼저 metadata Finish/Owned 종료/stop 경쟁을 수정·검증한다. 계측 중 멈춘
disposable 진단 peer2만 확인된 pidfd로 종료했고 진단 결과는 회귀 통과로 계산하지 않는다. read-only GDB attach
거절 후 host ptrace 정책을 바꾸지 않았다. 최종 이번 fixture pytest/새 /tmp PG 잔여0·무관한 pytest1 관측/변경0다.

## v0.329 이력

v0.329 [pause CPU 실행 연결](../../design/runtime-sandbox-execution-v0329.md)/
[증거](../../evidence/runtime-sandbox-execution-v0329-2026-10-05.json)는 same installer/member/lease·기존 signed
journal의 Known/Unresolved/Owned 복구를 재사용한다. NewAdmission에는 central/store/TLS graph를 반복 검사하지만
Owned 정리/Known replay에 lost admission/image/source를 다시 요구하지 않는다. current permission/ownership은
복구에도 필수며 journal/ACK/CLI 종료가 allocation/fence/물리 반환/정산 권위는 아니다.
CPU pause에는 GPU allocation/device gate/unit 작업을 붙이지 않으며 native current/deadline의 양성 default가 없다.
실제 upstream 기본 OCI와 이번 mounts/capabilities 없는 profile의 차이는 explicit installer 조립 대상이다.
native Go/overlay/원래 manifests·SQL001..062/lock/원본11/동결45를 보존했다. actual pilot/host/node/runtime/
Secret/자격 목적지/GPU/managed DB 변경0·보존35DB 기동/migrate0며 local DB는 새 /tmp PG다.
종료 후 actual host에서 이번 fixture pytest/새 /tmp PG 잔여0·무관한 pytest1 관측/변경0을 확인했다.
초기 종료 점검 helper의 process-name 파싱 오류는 보완 후 재검증했으며 무관한 프로세스를 종료하지 않았다.
실제 pause hook/transport/provider 설치 및 manager 전체 crash 복구는 미수용이다. 해당 실제 환경·영향·restart/
rollback을 기존 exact pilot 승인과 대조해 다음 필수 작업을 진행하며 동일 승인은 반복하지 않는다.
Unknown 예약/Credit/slot은 timeout/SQL로 해제하지 않는다. 다음 P1-O3 actual CPU/provider/manager → GPU/LWS →
같은 offline P2/P3·고정 전체 RC이고 첫 배포판은 미완료다.

## v0.328 이력

v0.328 [pause 중앙 준비·원래 sandbox 신원](../../design/runtime-sandbox-member-v0328.md)의
[증거](../../evidence/runtime-sandbox-member-v0328-2026-10-05.json)는 fixed source/최종 terminal/초기 실패를 구분한다.
동일 runtimeClass의 pause는 GPU engine 권한이 아니며 independent typed target와 원래 두 store/TLS owner graph를
사용한다. 중앙 준비 read·metadata mutex/lease·receipt/hash는 sole native creator/fence/반환 권위가 아니다.
응답 유실/철회/graph 손실의 lost flag는 metadata lock 안에서 고정하고 receipt를 보존한다. 새 준비를 native 재실행이나
전체 manager crash 복구로 사용하지 않는다. 기존 journal Owned/Known/Unresolved cleanup/recovery에는 생성 전
NewAdmission graph를 재적용하지 않는다. Unknown 예약/Credit/slot을 지우거나 새 프로젝트로 우회하지 않는다.
초기 sandbox EPERM 시험은 terminal 확인 뒤 실패 원문을 보존하고, 허용된 로컬 IPC fixture 범위에서 최종 source를
검증한다. 실제 node 권한 확대/daemon restart/cluster 변경이 아니다. 이번 actual pilot/host/node/runtime/Secret/
자격 목적지/GPU/managed DB 변경0·보존35DB 기동/migrate0다. 새 /tmp PG만 사용하며 보호63/원본11/동결45/raw/
원래 Go manifests를 보존한다. 실제 설치의 pair 교체·pause/app process/socket/FD/memory·restart/rollback 영향은
기존 exact pilot 승인과 대조하고 RC 부하로 수용한다. 동일 범위 승인은 반복하지 않는다.
다음 bounded CPU/OCI/image/native pause 권한·same installer/source/기존 journal·manager 기존 복구/GPU provider→
실제 GPU/LWS 비영 정산/다중 노드→같은 offline P2/P3다. 첫 배포판은 미완료다.

## v0.327 이력

v0.327 [GPU 앱 CID-owned shim·같은 build pair](../../design/runtime-grouping-v0327.md)의
[증거](../../evidence/runtime-grouping-v0327-2026-10-05.json)는 fixed source/terminal·paired artifact input/hash·보호 자료를
우선한다. `--build-architecture`는 compile만 하고 node install/serve/mount/GPU/managed DB를 바꾸지 않는다.
partial/기존 artifact는 보존하고 새 generated output을 사용한다. build metadata가 native allocation/fence 권위는 아니다.
전용 GPU 앱의 fresh endpoint는 독립 boot/ELF/namespaces와 current/graph/원래 creator lease를 거쳐 동일 member에
보존하며 first-client adoption이나 pause GPU0 fallback이 없다. 별도 CPU pause 권한·whole-manager/listener/held handle/
custody crash 복구와 기존 signed bootstrap/journal Known/Unresolved 연결은 미수용이다.
이번 actual pilot/node/host 권한/runtime restart·Secret/자격 목적지/GPU/managed DB 변경0·보존35DB 기동/migrate0다.
local DB는 새 /tmp PG·SQL001..062/uv.lock/원본11/동결45/raw/원래 Go manifests를 보존한다. 향후 exact actual host/
service/socket/dirs/권한/restart/rollback 영향을 기존 승인과 대조하며 동일 범위 승인은 반복하지 않는다.
다음 pause 독립 준비/current/CPU OCI/image·운영 installer/native provider/기존 manager 복구→실제 GPU/LWS 정산/
다중 노드→같은 offline P2/P3다. 첫 배포판은 미완료다.

## v0.326 이력

v0.326 [원래 Pod UID 계획→실제 CID 등록](../../design/runtime-daemon-enrollment-v0326.md)의
[증거](../../evidence/runtime-daemon-enrollment-v0326-2026-10-05.json)는 source/terminal/JUnit/native/offline/보호 hash를
우선한다. 새로운 Pod UID declaration과 기존 per-CID source record는 closed schema/원래 kernel incarnation/
immutable CAS로 분리되며 stale CID record를 새 계획으로 우회하지 않는다. 같은 plan/member/listener의
worker 교체만 검증한 것이고 fresh plan/whole-manager crash 복구는 미수용이다. 운영 installer는 원래 listeners/
current/native providers/held resources를 보유하고 기존 signed bootstrap/journal Known/Unresolved 복구로 연결해야 한다.
ACK/404/Pod 종료/관측 누락/timeout은 allocation/fence/GPU 반환·Unknown/예약/Credit/slot 해제 권위가 아니다.
이번 actual pilot 접촉/변경·node/host 권한/runtime restart·Secret/자격 목적지/GPU/managed DB 변경0·보존35DB
기동/migrate0다. local DB는 새 /tmp PG만 사용하며 SQL001..062/uv.lock/원본11/동결45/raw/원래 Go manifests를 보존한다.
향후 실제 installer의 exact target/새 socket·private dirs·서비스/host 영향/권한/restart/rollback을 기존 승인과
대조하되 동일 범위 승인을 반복하지 않는다. 다음 sandbox/app·native provider·manager 기존 복구/RC 부하→
offline actual GPU/LWS·다중 노드→동일 offline P2/P3다. 첫 배포판은 미완료다.

## v0.325 이력

v0.325 [원래 store↔현재 member 신원](../../design/runtime-member-identity-v0325.md)의 검증은 local kernel/
Go↔Python·원래 TaskManager 메서드·fresh offline 설치·새 /tmp PG와 synthetic central/Pod/TLS/GPU를 구분한다.
[증거](../../evidence/runtime-member-identity-v0325-2026-10-05.json)의 최종 terminal·잔여 프로세스/보호 hash를 우선한다.
이번 actual pilot 접촉/변경·node exec/host 권한/runtime restart·Secret/자격 목적지/GPU/managed DB 변경0,
보존35DB 기동/migrate0다. SQL001..062/uv.lock/원본11/동결45/raw와 원래 Go/build manifests를 보존한다.
같은 member의 source owner 재시작은 전체 manager crash 복구가 아니다. 운영 enrollment·sandbox/app·전체
manager/held handles/custody와 기존 signed bootstrap/journal 조립이 다음이다. 새 actual 영향은 manifest/target/
권한/host/socket/restart/rollback을 기존 승인에 대조하고 동일 범위의 승인은 반복하지 않는다. 첫 배포판은 미완료다.

## v0.324 이력

v0.324 [중앙 member 준비·source idle 분리](../../design/runtime-member-preparation-v0324.md)의 proof는
`/tmp/gp324.RDYXNrfV`0700이다. [검증](../../evidence/runtime-member-preparation-v0324-2026-10-05.json)의 source10·
terminal/JUnit·baseline negative·offline/hash를 우선한다.
최종18파일492/492/492·비중복96/164/232 exit0·offline console27/wheel-only26module/561payload를 확인했다.
actual host의 이번 pytest·새 /tmp PG 잔여0·무관한 pytest1 보존·무관한 프로세스 변경0이다.
새 member read는 private template의 준비 자료일 뿐,
현재 실제 Pod owner UID/rank·원래 daemon CID/role/sandbox·같은 lease/custody·독립 권위는 installer가 확인해야 한다.
응답 ceiling/Ready/404/Pod 종료/ACK/pidfd/fixture를 GPU 반환/fence·Unknown/예약/Credit/slot 해제로 올리지 않는다.
idle source transport는 held handles/listener/record pin을 유지하고 실제 요청/publication은 full current를 유지한다.
accepted Finish만 metadata drain하며 전체 manager crash 복구는 미수용이다. baseline 행동 실패2의 수정은 과거
병렬 지연 전체 원인 해결이 아니다. 부하/지연 재현과 stage 진단은 남는다.
이번 pilot/node/host/권한/runtime restart/Secret·자격 목적지/GPU/managed DB 변경0·보존35DB 기동/migrate0다.
local DB는 새 /tmp PG이고 SQL001..062/lock/원본11/동결45/capture/raw/Go/native/template bytes는 보존한다.
native v0323 증거는 기존 증거로 참조한다. actual 설치 영향/rollback을 기존 승인과 대조하며 동일 승인은 반복하지 않는다.
다음 actual CID/Pod UID 연계·같은 installer·sandbox/app/전체 manager 수명/기존 복구·부하 수용→allocation/Open/
scoped 설치→실제 GPU/LWS 정산/다중 노드→동일 offline P2/P3·전체 RC다. 첫 배포판은 미완료다.

## v0.323 이력

v0.323 [원래 ShimInstance receipt](../../design/runtime-daemon-endpoint-v0323.md)의 proof는 `/tmp/gp323.TIXoX6nV`0700이다.
[검증](../../evidence/runtime-daemon-endpoint-v0323-2026-10-05.json)의 source11·terminal/JUnit/race/ELF/offline/hash를 우선한다.
v2 receipt를 포함한 동일 checksummed daemon·Python artifact를 함께 설치해야 한다. 운영 enrollment/중앙 UID/CID·독립
boot/ELF/namespaces·원래 listener/kernel handles·sandbox/app 권한/grouping은 독립 입력이며 이번 설치 수용이 아니다.
원래 bootstrap0644 bytes/identity·socket은 보존한다. failed accept/current 뒤 fresh member/port로 Unknown을 우회하지 않는다.
Finish/drain은 metadata/owned duplicate만 닫고 원문/history/Unknown/예약/Credit/slot을 지우지 않는다. 전체 manager 복구는 남는다.
새로운 source connection 정리 시험·별도 진단 통과는 중간 병렬 실패의 원인 해결이 아니다. RC 부하/지연 재현은 미완료다.
이번 runtime serve/restart·node/host/권한·Secret/자격 목적지·pilot/GPU/managed DB 변경0·보존35DB 기동/migrate0다.
local DB는 새 /tmp PG만 사용하며 보호63/원본11/동결45/capture/raw/Go manifests를 보존한다.
최종 actual host의 이번 fixture pytest·새 /tmp PG 잔여0·무관한 pytest1 보존·무관한 프로세스 변경0을 확인했다.
실제 설치 영향/rollback은 기존 승인과 대조하며 동일 승인·완료한 receipt/protocol/capture를 반복하지 않는다.
다음 enrollment·sandbox/app·전체 manager
수명/복구·allocation/Open/scoped 설치→실제 GPU/LWS 정산/다중 노드→동일 offline P2/P3·전체 RC다. 첫 배포판은 미완료다.

## v0.322 이력

v0.322 [원래 daemon 공급 통신→같은 Python owner](../../design/runtime-daemon-bridge-v0322.md)의 final proof는
`/tmp/gp322.accept.2U3cOVcO`0700이다. [검증](../../evidence/runtime-daemon-bridge-v0322-2026-10-05.json)의 frozen15,
native leaf261/race·upstream 연결 leaf10·whole8,357 수집만·static daemon/shim과 fresh offline 설치 증거를 우선한다.
초기 `/tmp/gp322.QRZIkH4g`·중간 `/tmp/gp322.final.8wZ2y9ys`는 최종 합계가 아니다.
plugin은 fixed-root LocalSource를 등록하지만 운영 member/listener/endpoint receipt/kernel handles는 원래 installer가
독립 공급해야 한다. 미등록 대상은 NewBundle 전에 거절하며 incoming CID/labels로 enrollment하지 않는다.
공유 metadata mutex→원래 creator lease 순서·잠금 전 PID 검사·원래 lease를 native 대기 전에 놓는 규칙을 유지한다.
통신 침묵은 native failure/peer death가 아니며 Finish/ACK 유실은 같은 owner/control/원문/Unknown을 지우지 않는다.
Close는 accepted calls를 drain하고 owned duplicate/held scope만 닫는다. 전체 node/authority/history는 원래 manager 소유다.
같은 process/member/held handles의 source owner 교체는 전체 crash 복구가 아니며 기존 bootstrap/journal 수명이 필요하다.
시험만의 idle source connection 정체와 actual native effect를 구분한다. 해당 PID SIGINT 진단은 로컬 합성 시험에만 적용했고
host ptrace 설정/원래 권한 검사/실제 GPU는 변경하지 않았다. 중단 run은 최종에 더하지 않는다.
SQL001..062/uv.lock/원본11/동결45/capture/raw/기존 Go manifests는 보존한다. local DB는 새 /tmp PG만 사용한다.
최종 actual host audit의 이번 fixture pytest·새 /tmp PG 잔여0·무관한 pytest1은 보존했고 무관한 프로세스 변경0이다.
actual pilot 접촉/변경·node exec/권한 변경/runtime restart/Secret·자격 목적지/GPU/managed DB 변경0·보존35DB 기동/migrate0다.
과거 v0312 GET의 선언 v0259는 이번 재조회가 아니다. 다음 운영 member/receipt·sandbox/app grouping/권한·전체 manager
수명/복구와 allocation/Open/scoped 설치의 exact 영향/권한/자격 목적지/restart/rollback은 기존 승인과 대조한다.
완료한 protocol/capture/same-owner 조립·동일 승인은 반복하지 않는다. 첫 팀 배포판은 미완료다.

## v0.321 이력

v0.321 [원래 daemon 공급 hook·불확실한 생성 자료 보존](../../design/runtime-daemon-supply-v0321.md)의 final proof는
`/tmp/gp321.0l9dcYe3`0700이다. [검증](../../evidence/runtime-daemon-supply-v0321-2026-10-05.json)의 관련165/
native 검증 leaf237·upstream 연결 leaf9·전체8,333 수집만·두 architecture 전체 daemon/shim ELF를 우선한다.
별도 daemon build view와 cache 밖 pristine source copy1,409파일을 사용하며 원래 Go/uv manifests는 유지한다.
Source는 최초 전용 runtime 생성 전에 한번 등록한다. 운영 Source가 없는 이번 binary의 GPU 생성은 fail-closed다.
생성 불확실성의 bundle/activation/shim을 보존하고 current 권한의 기존 owner/bootstrap/journal로 복구해야 한다.
Finish/drain·RPC 성공/PID/오류·보존 자료는 GPU 반환/Unknown/예약/Credit/slot 해제 증거가 아니다.
전체 manager crash/dead shim의 다른 upstream cleanup·actual source/endpoint/provider lifetime은 수용되지 않았다.
source/mount/sandbox/Taskservice는 fixture이며 actual daemon serve/node 설치/restart·GPU/managed DB 변경은 없다.
actual host fixture pytest/새 /tmp PG 잔여0·무관한 프로세스 종료/변경0·보존35DB 기동/migrate0다.
SQL001..062·uv.lock·원본11·동결45·capture/raw·기존 Go manifests와 Python product bytes를 보존했다.
과거 v0312 선언 v0259는 이번 재조회가 아니다. 실제 host/권한/영향/자격 목적지/restart/rollback은 기존 승인과 대조한다.
다음 운영 Source/Session↔Python publication/중앙 program·sandbox/app 구분/grouping·manager/listener/held handle/custody
조립 및 allocation/Open/offline scoped 설치다. 완료한 hook/보존·동일 승인/metadata는 반복하지 않는다.

## v0.320 이력

v0.320 [원래 mount 뒤 인증된 최초 실행 준비](../../design/runtime-cri-mount-inputs-v0320.md)의 final proof는
`/tmp/gp320.final.ygil14ZC`0700이다. [검증](../../evidence/runtime-cri-mount-inputs-v0320-2026-10-05.json)의 관련991통과/
전체8,321 수집만·native 검증 leaf203/race·offline console27/wheel-only22module/557payload를 우선한다.
`/tmp/gp320.uiEHiO1B`는 초기/중간 source 증거로만 보존하며 final 합계에 넣지 않는다.
원래 program/archive/bundle/lease/current를 capture하고 root mount는 원래 shim만 수행한다. 같은 authenticated
BinaryName caller의 worker mount namespace가 held shim과 같아야 한다. 다른 view이면 거절하며 setns하지 않는다.
native 대기 중 thread-owned lease를 잡지 않는다. 준비 실패 뒤 같은 first attempt는 재실행하지 않는다.
warm custody/init.pid는 재준비하지 않으며 기존 bootstrap/journal/held handle 복원을 사용한다.
실제 local image/kernel/API/새 PG와 fixture rename/creator/current/program/OS/BPF/GPU를 구분한다.
devsafe system Python3.12.3 개발 bridge와 별도 fresh wheel Python3.12.10을 구분한다.
actual host 이번 fixture pytest/새 /tmp PG 잔여0·무관한 pytest 종료/변경0(최종 관측0)·보존35DB 기동/migrate0다.
SQL001..062·uv.lock·원본11·동결45·capture/raw·Go manifests를 보존했고 실제 credential 목적지 변경은 없다.
actual pilot 접촉/변경·node exec/host privilege/runtime restart/Secret/자격 목적지/GPU/managed DB 변경0다.
과거 v0312 선언 v0259는 이번 재조회가 아니다. 다음 actual daemon port/원래 OCI/launch owner·sandbox/app/manager
lifetime 및 allocation/Open/offline scoped 설치의 exact 환경/권한/영향/자격 목적지/restart/rollback을 기존 승인과 대조한다.
완료한 post-mount first 연결·동일 승인은 반복하지 않는다. 실제 GPU/같은 LWS 정산/다중 노드·P2/P3/RC는 남아 있다.

## v0.319 이력

v0.319 [중앙 원래 실행 내용·CRI 프로그램/이미지 준비](../../design/runtime-cri-inputs-v0319.md)의 final proof는
`/tmp/gp319.UIiTT05x`0700이다. [검증](../../evidence/runtime-cri-inputs-v0319-2026-10-05.json)의 관련943통과/
전체8,283 수집만·native 검증 leaf203/race·offline console27/wheel-only21module/556payload를 우선한다.
실제 local API/auth/OIDC/새 PG/image bytes와 fixture creator/current/OS/BPF/GPU를 구분한다.
원래 nested creator lease/current/bundle·시작 창을 유지하며 중앙 I/O 전후 image/신원을 다시 확인한다.
warm custody/init.pid가 있으면 새 준비를 하지 않는다. 원래 bootstrap/journal/held handle 복원 경로를 사용한다.
claim 전 동일 process reader reopen은 전체 manager crash/실행 재허가/Unknown 해제가 아니다.
제품 운영자 credential과 source-ingest credential은 별개이며 이번 실제 credential 목적지 변경은 없다.
devsafe system Python3.12.3의 명시적 개발 bridge와 별도 bridge 없는 fresh wheel Python3.12.10을 구분한다.
actual host 이번 fixture pytest/새 /tmp PG 잔여0·무관한 pytest1 보존·보존35DB 기동/migrate0다.
SQL001..062·uv.lock·원본11·동결45·capture/raw·Go manifests를 보존했고 초기42통과4실패를 최종에 더하지 않는다.
actual pilot 접촉/변경·node exec/host privilege/runtime restart/Secret/자격 목적지/GPU/managed DB 변경0다.
과거 v0312의 선언 v0259는 이번 재조회가 아니다. 다음 actual daemon post-activation 공급 port/sandbox/app/manager
수명·allocation/Open/offline scoped 설치의 exact 환경/영향/권한/자격 목적지/restart/rollback을 기존 승인과 대조한다.
완료한 draft/image 준비와 동일 승인은 반복하지 않는다. 실제 GPU/같은 LWS 정산/다중 노드·동일 P2/P3/RC는 남아 있다.

## v0.318 이력

v0.318 [원래 daemon CreateOpts의 전체 요청 공급](../../design/runtime-original-create-v0318.md)의 final proof는
`/tmp/gp318.UMX8ZhIh`다. [검증](../../evidence/runtime-original-create-v0318-2026-10-05.json)의 관련111통과·native
검증 leaf203/race·두 architecture shim ELF/amd64 version·전체8,236 수집만을 우선한다. compiler는 pure metadata 공급이며
새 listener/원문/key/journal/authority/회계·native 호출을 만들지 않는다. 기존 owner/current/bootstrap/Unknown을 유지한다.
compilation은 original lease/mount activation 뒤에 하며 restart에서 snapshot으로 hook을 새로 등록하지 않는다.
실제 sandbox/app·승인 program/image·daemon post-activation 공급 port와 manager 수명/권위/GPU 수용은 미완료다.
실제 영향/권한/자격 목적지/restart/rollback은 기존 승인과 대조하며 동일 승인/완료한 compiler/late owner/publisher/wire를 반복하지 않는다.

private proof ancestor0700·actual host UID/pidfd 검사를 유지한다. Python3.12.3 private dev bridge를 썼고 제품 Python/시험
bytes가 같아 fresh wheel/console은 이번 재실행하지 않았다. actual host 이번 fixture pytest 잔여0·새 /tmp PG 잔여0다.
다른 workspace의 pytest1은 종료/변경하지 않았다. 초기 global 잔여0 assertion 거절과 문자열 진단 오탐을 최종 argv token
검사와 분리하며 전 host의 pytest0라고 주장하지 않는다. 보호63/원본11/동결45/capture/raw/Go manifests를 보존한다.
보존35DB 기동/migrate0·actual pilot 접촉/변경/host runtime/Secret/자격 목적지/GPU/managed DB 변경0이다.
이전 v0312 GET의 v0259 선언은 이번 재조회가 아니다. 다음 actual creator/program/image/sandbox/app/manager 조립·
allocation/Open/offline scoped 설치→실제 GPU/전체 반환/같은 LWS 비영 정산/다중 노드·동일 P2/P3·고정 전체 RC가 남는다.

## v0.317 이력

v0.317 [late CRI owner 복원](../../design/runtime-cri-recovery-v0317.md)의 최종 local proof는
`/tmp/gp317.accepted.CLjz7fbW`, offline wheel/install은 `/tmp/gp317.djcabCMN/final`이다.
wheel build 제품 source와 최종 source는 같으며 차이는 포장하지 않는 시험 파일뿐이다.
[검증](../../evidence/runtime-cri-recovery-v0317-2026-10-05.json)의 관련778통과·전체8,236 수집만·actual host 최종
pytest/새 /tmp PG 잔여0·보존35DB 기동/migrate0를 우선한다. 초기/중간 source·실패는 별도다.
private fixture ancestor0700·actual host UID와 sandbox UID 매핑·개발 bridge/fresh wheel 환경을 구분하며 제품 검사를 낮추지 않는다.

원래 signed bootstrap SHA/key/journal과 살아 있는 held original shim pidfd·installation-held listener를 공급한다.
새 PID/endpoint/launch를 발견하거나 first factory/Connect를 호출하지 않는다. 서비스 context 종료는 stop/drain→자체FD→
복원된 authority이며 manager 원래 listener/handle/원문을 닫거나 덮어쓰지 않는다. Known/Unresolved는 같은 이력으로 남는다.
head 없이 명시적 recovery_only는 새 Create/Start 허가나 GPU 반환·Unknown/Credit/slot 해제가 아니다.
original manager 전체 상실 뒤의 실제 복구는 아직 수용하지 않았다. fixture shim 사망 거절도 actual GPU 반환이 아니다.
actual pilot/host/자격 목적지/Secret/GPU/managed DB 변경0이며 이전 v0312의 선언 v0259를 이번 재조회로 해석하지 않는다.
다음 actual creator의 독립 승인 request/sandbox/app/manager 조립·allocation/Open·offline scoped 설치의 exact 영향/권한/
자격 목적지/restart/rollback을 기존 승인에 대조한다. 동일 승인/완료한 조립·metadata를 반복하지 않는다.
실제 GPU 전체 반환/같은 LWS 비영 정산/다중 노드·동일 설치 P2/P3·고정 전체 RC·첫 팀 배포판은 남아 있다.

## v0.306 이력

v0.306 [할당 전 실행 준비](../../design/runtime-allocation-intent-v0306.md)의 고정 proof/wheel은
`/tmp/gp306.zMCMsk/final`다. actual pilot 접촉·host/runtime/helper/Secret/GPU/managed DB·원래 source/key/Gap/Unknown/
중앙 회계 변경0·보존35DB 기동/migrate0이다. 최종 관련38파일1,530통과·전체7,974 수집만·offline console27/payload547·
보호 자료와 최종 pytest/새 /tmp PG process0을 확인했다. 실제 새 profile/provider/creator는 미배포다.
intent-v2의 첫 bootstrap은 시각 없는 할당 신원과 원래 source/session 정책을 보존한다. 원문이 아직 없어도 원래 SHA/
pin/key/journal로만 복원하며, pending reader는 ACK/원문 유실을 복구하거나 신규 실행을 허가하지 않는다. partial claim은
다른 journal/key/generation으로 재공급하지 않는다. 최초 signed open의 실제 시각·자원을 새 heartbeat/재시작으로
바꾸지 않고 종료/Gap/Unknown을 유지한다. 구형 snapshot-v1 이력을 자동 업그레이드하거나 downgrade하지 않는다.
다음 실제 할당 effect/result·원래 source 발행과 sole creator/current provider·CRI/owner의 scoped 배포는 exact 영향/
권한/자격 목적지/restart/rollback을 기존 승인에 직접 대조한다. 같은 승인을 반복 요청하지 않는다. actual GPU/전체
반환/같은 LWS 비영 정산·다중 노드·동일 설치 P2/P3·고정 전체 RC·첫 팀 배포판은 남아 있다. 아래는 당시 이력이다.

v0.305 [원래 CRI shim 신원](../../design/runtime-cri-peer-v0305.md)의 최종 private proof/wheel은
`/tmp/gp305.SAOFC6/final`다. actual pilot 접촉·host/runtime/helper/Secret/GPU/managed DB·원래 source/key/Gap/Unknown/
중앙 회계 변경0·보존35DB 기동/migrate0이다. v0.304의 node/config 읽기는 이 단계의 현재 cluster 수용이 아니다.
최종 관련34파일1,417통과·전체7,922 수집만·offline console27·payload546과 보호 자료를 확인했고 새 /tmp PG process0이다.
shim/owner/handler/provider는 아직 실제 배포하지 않았다. 원래 shim tuple/digest로만 pidfd를 다시 열며 죽거나 교체된
shim이나 boot를 자동 채택하지 않는다. SO_PEERPIDFD 미지원/권한 거절은 launch 거절이며 숫자 PID로 우회하지 않는다.
peer 응답 유실·현재 권한 철회 뒤 원래 Known/Unresolved를 새 key/journal/generation으로 우회하지 않는다.
현재 권한과 원래 custody를 지키는 별도 controller owned 복구는 유지하며 API404/Pod 종료를 반환으로 올리지 않는다.
다음 actual creator/current provider·immutable launcher/kernel 지원·원래 OCI/cgroupfs/image/Secret/mount/CNI·scoped 배포의
exact 영향/권한/자격 목적지/restart/rollback을 기존 승인에 직접 대조한다. 같은 승인·peer/IPC/FD/metadata는 반복하지 않는다.
actual GPU/전체 반환/LWS 비영 정산·다중 노드·동일 설치 P2/P3·고정 전체 RC는 남아 있다. 아래는 당시 이력이다.

v0.300 [동일 CRI native 호출과 PID 입출력](../../design/runtime-cri-native-io-v0300.md)의 private proof와 고정 wheel7은
`/tmp/gp300.lbZO2V`다. 실제 cluster/node/global runtime/helper/Secret/managed DB/GPU·중앙 회계·원래 source/key/
outbox/Gap/Unknown 변경0이며 새 BinaryName/provider/wheel은 pilot 미배포다. v0.299의 product v0.259/config 읽기는
과거 기록이고 이번 제품 API/schema/head 재조회가 아니다. 최종 시험/새 /tmp PostgreSQL 잔여 process0이다.

CRI 옵션이 있는 원래 bootstrap은 동일 key/SHA/root/bundle/target/pin으로 복원한다. shim root를 actual native root로
쓰거나 다른 args/PID/log로 바꾸지 않는다. 사라진 init.pid를 새 숫자로 재구성하지 않고 Known Create도 재실행하지 않는다.
native effect 뒤 PID/fsync/Receipt 손실은 같은 원래 Unresolved로 남는다. 복구 때문에 launch bundle/source/timer를
재생성하거나 새 journal/key/generation을 만들지 않으며 owned Kill/Delete는 현재 permission/ownership와 원래 root를
유지한다. KILL/9-only는 SIGTERM/전체 shim 호환성 수용이 아니다. 새 option의 구형 reader downgrade는 주장하지 않는다.
다음 actual sole CRI provider/BinaryName·OCI/argv/mount/CNI/cgroup/stop 연결과 GPU/전체 반환/LWS 정산·다중 노드·
동일 offline 설치 P2/P3·고정 RC를 진행한다. 기존 승인은 직접 대조하며 metadata/동일 승인 질문을 반복하지 않는다.
보존35DB를 시작/migrate하지 않으며 SQL/lock·원본11·동결45·historical capture/raw를 보존한다. 아래는 당시 이력이다.

v0.299 [사용자 LWS 지정 CRI 선택](../../design/user-lws-cri-routing-v0299.md)의 private proof와 새 wheel7은
`/tmp/gp299.A9z8Ie`다. 현재 exact cluster/node/boot/helper를 대조하고 원래 RO helper에서 비밀을 제외한 containerd
설정만 읽었다. product deployment v0.259 readiness는 재조회했지만 제품 API 인증/schema/head는 재조회하지 않았다.
NRI 원문 table 생략은 disabled의 증거가 아니며 import/default/active daemon은 미확정이다. global runtime/기존 helper
mount·privilege·listener/Secret/DB/GPU/회계·원래 source/key/outbox/Gap/Unknown 변경0이다. 새 wheel은 pilot 미배포다.

class pin이 없는 기존 binding bytes는 유지한다. 새 pin이 있는 binding을 구형 reader로 downgrade하거나 실제 class
부재를 이유로 default runc를 사용하지 않는다. registry/route 원래 digest와 UID를 보존하며 응답 유실/발행 후 실패는
기존 Unknown으로 남긴다. class가 삭제돼도 owned LWS 정리는 원래 namespace/UID 조건으로 가능하지만 ApiAbsent를
GPU 반환·Credit 해제로 취급하지 않는다. Go upstream 회귀의 callback timeout/단절 허용은 실제 fence가 아니므로
기존 NRI source의 capability나 키를 승격하지 않는다. 다음은 동일 CRI의 실제 scoped native 집행과 cooperating
provider·GPU/전체 반환/LWS 정산, 지원 다중 노드·동일 설치 P2/P3·고정 RC다. 같은 승인/metadata를 반복하지 않는다.
보존35DB를 시작/migrate하지 않고 DB 시험은 새 /tmp fixture만 사용한다. 아래는 당시 이력이다.

v0.298 [최초 OCI와 custody 공급](../../design/runtime-initial-provision-v0298.md)의 private proof/fixed wheel7은
`/tmp/gp298.iCB622`다. Secret을 담는 config와 초기 claim은 원래 0700 bundle에 0600으로 남기며 output/error/record에
값을 넣지 않는다. 일부 fsync/검증/bootstrap/lease 종료 실패는 owned handle만 닫고 원래 bytes를 보존한다. bootstrap이
있으면 원래 SHA/pin/key/source로 restore하며, 없으면 자동 재준비/fresh journal/key/generation 채택을 하지 않는다.
Unknown/Credit/slot/Gap과 보존35DB는 건드리지 않는다. 초기 mount/netns pin은 ongoing provider의 실제 custody를
대신하지 않는다. 새 wheel은 actual pilot 미배포이고 product v0.259/schema062는 과거 읽기이며 이번 재조회가 아니다.
다음은 actual sole creator/CRI·현재 native provider 연결·scoped GPU/전체 반환/LWS 비영 정산·다중 노드·동일 설치 P2/P3·RC다.
같은 승인은 직접 읽고 대조하고 이미 완료한 metadata/diagnostic은 반복하지 않는다. 아래는 당시 이력이다.

v0.297 [이미지와 실제 rootfs 검증](../../design/runtime-image-rootfs-v0297.md)의 private proof/stable wheel7은
`/tmp/gp297.lKyY6A`다. 원래 program/image가 있는 GPU v3는 같은 signed custody/bootstrap에서 복원하며 root inode를
recapture하거나 구형 v1/v2로 downgrade하지 않는다. Known/owned 복구는 원래 image/archive의 재준비를 요구하지 않고,
Dispatch-only/Unresolved는 파일을 되돌려도 재시도하지 않는다. 실제 snapshot 독점성과 Secret/mount/network 소유는
trusted provisioner가 별도로 공급해야 한다. hash를 물리 권위로 올리거나 original Gap/Unknown/Credit/slot을 해제하지 않는다.
실제 cluster/host/global runtime/helper mount·privilege/GPU/Secret/managed DB·원래 source/key/outbox/중앙 회계 변경은 없다.
보존35DB는 기동/migrate하지 않는다. 다음 실제 producer/worker/CRI scoped 배포·GPU/전체 반환/LWS 비영 정산·다중 노드·
동일 설치 P2/P3·고정 RC가 남았으며 실제 product v0.259/schema062는 이번 재조회가 아니다.
최종 두 회귀의 source/JUnit/wheel hash·보존 검사·잔여 process0은
[검증 기록](../../evidence/runtime-image-rootfs-v0297-2026-10-05.json)으로 확인한다. 실패한 이전 wheel/시험은 최종 stable 결과와 구분한다.
아래는 당시 이력이다.

v0.296 [사용자 프로그램 연결](../../design/runtime-user-program-v0296.md)의 private proof/wheel7은 /tmp/gp296.M1UbRf다.
기존 native journal/key·signed bootstrap에서 원래 program과 options를 복원하며 새로운 key/store나 긍정 provider를 만들지
않는다. program이 있는 GPU v2를 v1로 downgrade하거나 구형 reader가 새 record/두 program digest를 읽는다고 가정하지 않는다.
중앙/API/node는 matching wheel을 공급해야 하며 wire 거절 시 legacy 조회로 자동 fallback하지 않는다.

program record와 중앙 조회에는 해결한 Secret 값을 저장하지 않는다. 실제 Secret UID/resourceVersion/key, image/rootfs 내용,
managed mount/PVC/PV·network namespace inode 검증은 trusted provisioner의 필수 작업이다. 파일 변조를 되돌려도 원래
Dispatch-only/Unresolved를 재시도하지 않는다. Known/owned 복구는 현재 운영자/프로젝트 권한을 유지하고 새 사용자 launch
정책과 분리한다. 실제 cluster/host child/unit/GPU/Secret/managed DB·원래 source/key/outbox/Gap/Unknown·중앙 회계 변경0이며
35DB는 기동/migrate하지 않았다. product v0.259/schema062는 이번 재조회가 아니다. 다음 실제 producer/worker/CRI 배포·
GPU/전체 반환/LWS 비영 정산·다중 노드·동일 설치 P2/P3·고정 전체 RC가 남았다. 아래는 당시 이력이다.

v0.295 [중앙 현재 권한 연결](../../design/runtime-central-permissions-v0295.md)의 private proof/wheel7은 /tmp/gp295.h5lf5Q다.
현재 제품 운영자 credential로 고정 HTTPS origin/private CA를 사용해야 하며 allocation ingest bearer를 대신 쓰지 않는다.
개발 loopback HTTP/API/TLS와 새 /tmp PostgreSQL만 사용했고 실제 pilot Secret·host child·listener·GPU·managed DB는 변경하지
않았다. 원래 native reader를 mandatory로 조립하고 중앙 조회 뒤 다시 읽는다. 중앙 True는 native False를 승격하지 않는다.

phase는 같은 원래 journal에서 계산한다. admission의 exit_code=None은 intent 뒤라도 NewAdmission이며, 권한 철회/응답 유실
뒤 Unresolved는 다시 실행하지 않는다. Known/owned 복구는 현재 운영자/프로젝트 권한과 원래 target/custody를 유지하고
launch source/시간 상실과 분리한다. 중앙 조회는 분산 원자 fence나 물리 소유/반환 증거가 아니다. 원래 source/key/outbox/Gap/
Unknown/Credit/slot을 바꾸지 않는다. SQL001..062·uv.lock·원본11·동결45·capture/raw와 기존 runtime20모듈/회계 구현을
보존하며35DB 기동/migrate0이다. product v0.259/schema062는 이번 재조회가 아니다. 다음 실제 producer/worker/CRI 연결과
scoped 배포·GPU/장애/전체 반환·같은 LWS 기존 비영 정산·다중 노드·동일 설치 P2/P3·고정 RC가 남았다.

v0.294 [GPU controller 상호 TLS](../../design/runtime-control-transport-v0294.md)의 proof/wheel7은 /tmp/gp294.jF8M2v다. 개발
loopback 시험만 하며 실제 pilot listener·host child·Secret·GPU·원래 source/key/outbox/Gap/Unknown은 변경하지 않는다.
server는 이미 accept된 socket만 처리하므로 배포가 listener/concurrency·분리 peer credential·current authorize/provider를
공급해야 한다. 인증/응답 실패는 효과 없음이나 반환이 아니고 client 자동 재전송은 없다. 같은 원래 journal로 Known/
Unresolved를 재검토하며 새 key/store로 과거 Unknown을 우회하지 않는다. recovery-only도 현재 peer/permission/ownership을
유지한다. response IO timeout은 독립 GPU deadline이 아니다. 다음 실제 producer/worker/CRI 배포·GPU/LWS·P2/P3·RC가 남았다.

v0.293 [GPU node 복원과 actual 집행 시험](../../design/runtime-gpu-node-v0293.md)의 proof/wheel7은 /tmp/gp293.t8bYR9다.
복원은 원래 descriptor·key/journal create=False·GPUSpec을 필수로 요구하고 같은 policy의 device gate를 명시적으로 조립한다.
기존 검사 CLI는 자동 gate 생성이 없고 actual provider를 합성하지 않는다. recovery-only 새 launch는 거절하되 Known/owned
복구의 현재 permission/ownership은 계속 검사한다. original source/key/outbox/Gap/Unknown/Credit/slot은 변경하지 않는다.
actual 최종 원문은 workstation1-enforcement.json·spark-6bd6-enforcement.json이며 초기 workstation1-enforcement-initial.json과
workstation1-enforcement-before-membership.json·spark-6bd6-enforcement-before-membership.json을 별도로 보존한다.
각 원래 InvocationID/PID/group·program ID로 정리 완료했다. controller가 끊겨도 살아 있는 diagnostic
CPU child는 RuntimeMaxSec20초 대상으로 제한하지만 RemainAfterExit metadata 자동 회수/manager fault 수용은 아니다.
미확인 creation이나 교체된 invocation은 이름으로 adopt/stop하지 않는다. 직접 host 파일 변경0과 manager transient metadata
생성을 구분한다. 35DB 기동/migrate0·로컬 DB는 새 /tmp만 사용하며 실제 GPU 전체 반환/LWS·동일 설치 P2/P3·RC는 남아 있다.

v0.292 [GPU 매핑과 실행 spec 제한](../../design/runtime-gpu-spec-v0292.md)의 proof/wheel7은 /tmp/gp292.B96K41다.
원래 mapping·approved root/mount/network namespace는 같은 signed bootstrap에 보존하며 restore에서 재관측/adopt하지
않는다. Known/owned 복구는 사라진 launch map/gate 때문에 막지 않고 현재 권한/원래 pin은 유지한다. 신규 GPU launch는
같은 원래 policy의 DeviceInstaller를 trusted provisioner가 다시 공급해야 한다. 키나 journal/descriptor를 새로 만들거나
positive provider를 합성하지 않는다. 기존 CPU descriptor bytes는 유지하지만 구형 reader의 GPU field 전방 호환은 주장하지 않는다.
actual 두 node metadata 원문과 미부착 verifier 원문은 각각 pilot-map-read.json·workstation1-verifier.json·spark-6bd6-verifier.json에
보존한다. vendor query의 driver 읽기와 명시 device metadata reader open0을 구분한다. 신규 source/key/host child/unit/GPU
프로그램·Unknown/Credit/slot 해제·원래 Gap 수정은 없다. 35DB 기동/migrate0이며 로컬 DB는 새 /tmp만 쓴다.
다음 actual producer/필수 GPU profile의 API/worker/CRI scoped 배포·GPU/장애/전체 반환·LWS·동일 설치 P2/P3·RC로 진행한다.

v0.291 [원래 device 정책](../../design/runtime-device-policy-v0291.md)의 private proof/wheel7은 /tmp/gp291.XFPxEw다.
원래 journal/boot/plan/cgroup/program ID/tag/load_time을 재개하며 Unresolved를 재부착하거나 이름으로 adopt하지 않는다.
Known 반환은 새 kernel 효과가 아니고, bootstrap 재개 뒤 device gate가 없으면 새 launch를 거절한다. trusted provisioner가
같은 원래 policy/plan을 다시 조립해야 한다. owned deny는 원래 cgroup/현재 권한을 요구하며 source/기한 단절과 분리한다.
deny로 이미 열린 FD/context/DMA나 Unknown/Credit/slot을 해제하지 않는다. 저장 schema 보존을 구형 reader rollback 허가로
해석하지 않는다. actual x86 결과는 원래 terminal projection·raw 파일 없음, arm 결과는 생성된 receipt로 구분해 보존한다.
성공한 미부착8개 ID는 FD 종료 후 ENOENT이며 실제 attach/task/GPU/host file/global config/helper/Secret/DB/회계 변경0이다.
35DB 기동/migrate0·로컬 DB는 새 /tmp만 사용한다. 다음 actual mapping/spec/producer/CRI/scoped 배포·GPU/LWS·P2/P3·RC다.

v0.290 [custody 복원과 설치 검사](../../design/runtime-bootstrap-v0290.md)의 private proof와 wheel7은 /tmp/gp290.BhHxhz다.
원래 raw32 key는 출력/커밋하지 않고 original key/public key·expected bootstrap SHA·directory pin을 검증한다. 복원은 기존
journal create=False이고 누락/교체 때 key/descriptor/DB를 재생성하지 않는다. source 단절은 recovery-only로 명시하되 새
launch는 거절하며 current permission은 기존 provider가 재검사한다. live owner의 lock은 빼앗지 않는다. publish/link 중간 crash의
잔여 hardlink는 원래 pin/정확한 파일을 확인하여 복구하며 자동 삭제/재기준화하지 않는다. actual cluster/host/GPU/Secret/managed
DB/회계 변경0·35DB 기동/migrate0이다. 다음은 실제 provider/CRI/handler 연결·scoped 배포와 GPU/LWS·P2/P3·RC다.

v0.289 [노드 실행 경로 조립](../../design/runtime-handler-v0289.md)의 private proof는 /tmp/gp289.zUuCop다.
handler는 동일 native target/custody·production unit Receipt·source registration/session/max_age·OCI 부모를 보존한다.
재시작 때 원래 journal/key·root/bundle pin/target/plan을 그대로 재개하고 Known/Unresolved를 재실행하지 않는다.
source 없는 recovery-only 조립은 가능하지만 새로운 launch에는 쓰지 않는다. source/OS 단절은 owned 복구/State를
막지 않으며 현재 permission/ownership·native 신원 검사는 유지한다. Unknown/Credit/slot·원래 Gap은 해제하지 않는다.

실제 최종 stat projection은 placement-current.json, 초기 별도 후보 projection은 placement-final.json에 보존한다.
이름을 혼동하여 초기 자료를 현재 경로 판정으로 쓰지 않는다. 현재 app/관측 root0:0/0755는 유지했고 제안된
`/var/lib/gpu-platform/runtime-custody`는 없었으며 생성하지 않았다. root/DBus metadata는 쓰기/권한/설치 승인이 아니다.
기존 readOnly helper·source/Secret/key·host/global config·GPU·managed DB·중앙 회계 변경0이다. 보존35DB는 기동/migrate하지
않고 새 /tmp PostgreSQL만 사용했다. 관련1,118/1,118·전체6,898 수집만·SQL/lock63·원본11·동결45·capture/raw/key/outbox 보존이다.
다음은 exact offline artifact/executable·target child0700/파일0600·원래 key/journal 지속성·system manager/native mount/주체·
rollback을 기존 pilot 승인에 대조한 실제 producer/handler 배포다. source root를 runtime root로 전용하거나 기존 CRI root/
전역 정책을 변경하지 않는다. 이어 GPU/LWS 비영 정산·다중 노드·동일 설치 P2/P3·RC이며 첫 배포판은 미완료다.

v0.288 [설치와 재시작 복구](../../design/systemd-deadline-install-v0288.md)의 private proof는 /tmp/gp288.Juikny다.
최종 success.i5_j6pe5/loss.5qbuisg4는 원래 key/plan/target/custody와 install-journal을 재개했다. 새로운 진단 key는 private
`install.key`의 raw32바이트이고 출력/커밋하지 않는다. source signing key/Secret는 읽지 않았다. 원래 unit InvocationID는
Observation으로 보존하며 Dispatch-only를 이름으로 adopt하거나 Unresolved를 재실행하지 않는다. 원래 pin이 보존된 unit만
정리할 수 있고 정리 이후 timer Unresolved/null·기존 Unknown/Credit/slot을 유지한다.

최종 실제 dev CPU 정상/유실2시험의 정확한 user unit6개는 not-found다. private ELF/key/journal/Persistent stamp는 보존한다.
helper 성공·pidfd 종료·unit 부재는 GPU 반환/fence/정산 권한이 아니다. 초기 거절5directory는 cpu ELF만 있고 unit/key/journal
생성 전 실패였다. 중간2시험은 별도 이력으로 유지하고 최종에 합산하지 않는다. 보존35DB 기동/migrate0이며 관련 DB는 새 /tmp만
사용했다. 관련1,075/1,075·전체6,855 수집만·SQL/lock63·원본11·동결45·원래 capture/raw/key/outbox/Gap·Unknown 보존이다.
새 event/operation을 모르는 구형 reader는 거절하므로 저장 schema 보존을 구형 image rollback 허가로 해석하지 않는다.
실제 cluster/node/GPU/managed DB·전역 설정/Secret/중앙 회계 변경0, package v0.263·actual image v0.259/schema062 유지다.
다음은 actual producer/node handler에 installer/current head/native transport를 조립한 bounded pilot 배포다. host path/owner/mode·
지속성·비밀 목적지·DBus/runtime mount·rollback/타 workload 영향은 기존 승인에 대조하고 readOnly helper를 몰래 바꾸지 않는다.
이어 실제 manager/restart/단절/clock·GPU 전체 반환·LWS 비영 정산·다중 노드·동일 설치 P2/P3·RC이며 첫 배포판은 미완료다.

v0.287 [원래 OS 기한 연결](../../design/runtime-native-deadline-v0287.md)의 private proof는 /tmp/gp287.JtZVBa다.
SystemdDeadlineReader의 원래 target/plan/boot/service/timer invocation을 보존해야 한다. restart 때 GetUnit의 새
invocation으로 재기준화하지 않으며 손실은 launch 거절/Dispatch-only다. owned Kill/Delete/State에는 launch OS
readback을 요구하지 않지만 현재 permission/ownership·기존 이력은 유지한다. Unknown/Credit/slot은 해제하지 않는다.
실제 node/helper UID·boot/Ready·readOnly mount·권한을 확인한 도구/Manager/cgroup 읽기의 final projection은
native-final.json에만 보존했다. 최초2exec는 terminal-only이고 최종2exec와 합산해 총4reads이지 실제 unit 시험4건이 아니다.
unit·native CPU/GPU 실행·host 설정/mount/권한·Secret·DB·회계 변경0이다. 보존35DB 기동/migrate0, 로컬 DB는 새 /tmp만
사용하며 SQL/lock63·원본11·동결45·capture/raw/key/outbox/Gap·Unknown을 보존한다. package v0.263·image v0.259/schema062다.
다음은 exact host path/owner/mode·비밀·지속성·rollback을 기존 pilot 승인에 대조한 scoped unit/native 설치 transaction과
실제 allocation/node handler·GPU/LWS·다중 노드·P2/P3·RC다. 같은 읽기/ACK/승인 반복은 하지 않는다.

v0.286 [현재 head 연결](../../design/runtime-allocation-head-v0286.md)의 private proof는 /tmp/gp286.niNzdB다.
원래 allocation row/target/registration/session·fresh 중앙 head/불변 ACK를 재검사하고 reader는 raw/ACK나 quarantine을
쓰지 않는다. 원래 source가 사라져도 Known/Unresolved·owned Kill/Delete·fresh State는 현재 permission/ownership·
기존 이력 아래 처리한다. 효과 뒤 철회는 Dispatch-only를 보존하며 재실행/SQL 해제는 하지 않는다.
reader의 max_age 정책과 pins는 설치 custody에서 그대로 보존해야 한다. HTTP 조회는 분산 원자 lease가 아니다.
실제 dev CPU 최종 success.xfh0scyg/loss.e9l_ib2u의 unit5개씩10개는 not-found이고 private rootfs/key/journal/timer stamp는
보존했다. 그 CPU 시험에는 allocation head reader가 없고 긍정 launch 권한은 시험용이다. events ENODEV/null은 반환이 아니다.
중간 success.0uicqjl1/loss._3xx9pvg의 별도10unit도 not-found지만 최종 시험에 합산하지 않는다.
관련985/985·전체6,765 수집만·SQL/lock63·원본11·동결45·원래 capture/raw/key/outbox/Gap·Unknown 보존이다.
보존35DB 기동/migrate0·실제 node/global config/source/GPU/managed DB/회계 변경0·package v0.263·image v0.259/schema062다.
다음은 actual allocation custody producer/node handler·이번 reader 실제 조립·GPU/LWS·다중 노드·P2/P3·RC다.

v0.285 [보호된 native 실행](../../design/scoped-native-launch-v0285.md)의 private proof는 /tmp/gp285.wzvkZf다.
최종 success.Rn7Vkv/loss.oon96B의 각각 sealed Create/Start·State3회·기한 종료·stopped/Delete·정확한 unit5개
not-found를 확인했다. 선행 prototype5개도 not-found이며 최종 시험 수에는 합산하지 않는다. private fixture JSON은
새 진단 key를 포함하므로 출력/커밋하지 않는다. 원래 target/key/root/bundle pin을 그대로 재개한다.
Receipt 유실 journal은 최종5건이며 owned Delete 뒤에도 Start exit_code=None을 보존한다. 재실행/SQL 해제는 하지 않는다.
기본 reader는 negative authority, launch용 긍정 boolean은 명시적 시험 전용이다. 실제 source/private key·node config·
GPU·managed DB·중앙 회계/Unknown 변경0이며 populated_zero=null을 반환/fence로 해석하지 않는다.
관련854/854·전체6,674 수집만·SQL/lock63·원본11·동결45·capture/raw/key/outbox/Gap 보존이다. 보존35DB 기동/migrate0,
package v0.263·actual image v0.259/schema062 유지다. 다음은 actual allocation/source reader·node handler 영향/권한/
지속성/config/reload/rollback과 실제 OCI 연결·GPU/LWS·P2/P3·고정 RC다. 완료한 bundle FD 시험을 반복하지 않는다.

v0.284 [native State와 PID 연결](../../design/native-runtime-state-v0284.md)의 private proof는 /tmp/gp284.ETwxoN이다.
실제 dev CPU container1개·unit5개를 생성하고 sealed State3회·원래 PID pin·signed journal 재시작·기한 종료와
stopped/Delete를 확인했다. 정확한5개 unit은 not-found이며 rootfs/진단 journal/Persistent stamp는 보존했다.
State는 이력을 추가하지 않는다. 실패/timeout/손상된 JSON·stopped/PID0·events ENODEV는 반환이나 fence 권한이 아니다.
consumer는 같은 custody 아래에서 읽고 최종 재검사 전 게시하거나 authority를 변경하지 않는다.
실제 pilot GET은 기존 session의 head16/Gap·실행/회계 false를 확인했다. 원래 signing key/Secret·등록/ACK·DB·node
설정·GPU·중앙 회계/Unknown 변경0이며 기존 source를 positive current reader로 승격하지 않는다.
관련829/829·전체6,649 수집만·보존35DB 기동/migrate0·SQL/lock63·원본11·동결45·capture/raw/key/outbox/Gap 보존이다.
package v0.263·actual image v0.259/schema062를 유지한다. 다음은 actual allocation/source current reader·node handler
영향/권한/지속성·sealed Create/Start bundle FD 확인과 GPU/LWS 비영 정산·지원 다중 노드·동일 설치 P2/P3·RC다.

v0.283 [OCI 기한 연결](../../design/oci-deadline-v0283.md)의 private proof는 /tmp/gp283.Tyhrzh다. 최종 rootless CPU
container1개를 stopped/Delete·runtime root entry0로 확인하고 known unit5개 not-found를 수용했다. 앞선 ENODEV 실패의
helper1개도 Id/InvocationID/고정 ExecStart 대조 후 정리했다. private rootfs/fixture/Persistent stamp는 보존한다.
events ENODEV는 null이고 PID 재사용/exec/이동/다른 boot·cgroup 읽기 실패는 성공/반환이 아니다. Resource 이름은
spec SHA와 분리하지만 full target/plan/native custody에는 spec/anchor SHA를 유지한다. 기존 invocation을 재캡처하거나
root/bundle/spec를 임의 재기준화해 Known 결과를 새 generation에 쓰지 않는다.
실제 node/source head/독립 fence/모든 generation/thread와 GPU/정산 수용은 미완료다. cluster/node/global config·
GPU·managed DB·원래 Secret/key·Unknown 변경0·보존35DB 기동/migrate0이며 새 /tmp PostgreSQL만 사용했다.
관련523/523·전체6,606 수집만·SQL/lock63·원본11·동결45·capture/raw/key/outbox/Gap을 보존한다. package v0.263·
actual image v0.259/schema062·새 agent 모듈 미배포다. 다음은 actual head/current reader/native State/PID·node handler
영향/권한/지속성·우회/단절/restart/manager/clock fault/전체 generation/thread·GPU/LWS 비영 정산·동일 설치 P2/P3·RC다.

v0.282 [OS 절대 기한](../../design/systemd-deadline-v0282.md)의 JUnit/수집 요약/최종 CPU 결과·보존 감사는
`/tmp/gp282.RBsVwY`에 보존한다. 실제 개발 host user manager/cgroup v2만 사용하고 cluster/node/GPU/DB/비밀과
기존 서비스/global config는 변경하지 않았다. 고유 unit3개는 known invocation 정리 뒤 not-found를 확인했으며
owned Persistent timer stamp2개는 보존한다. user diagnostic/WakeSystem=no·synthetic binding은 production 기한,
allocation/fence/모든 generation/GPU 물리 반환/정산 권한으로 승격하지 않는다.
기한 이후 재시작은 원래 deadline을 연장하지 않는다. 부재·읽기 실패·changed boot/invocation은 Unknown/거절이며
이전 timer나 native journal receipt로 새 launch를 허용하지 않는다. production 연결은 기존 custody/head·actual
allocation/source·system manager와 정확한 OCI cgroup/process/exe의 현재성을 함께 확인해야 한다.
관련480/480·전체6,563 수집만·보존35DB 기동/migrate0·SQL/lock63·원본11·동결45·capture/raw/key/outbox/Gap/Unknown을
유지한다. package v0.263·actual image v0.259/schema062·새 agent 모듈 미배포다. 다음은 CPU OCI 연결/우회/단절/restart/
manager 장애/전체 generation, 이어 실제 GPU/LWS 비영 정산·동일 설치 P2/P3·고정 source 전체 RC다.

v0.281 [내구 dispatch 연결](../../design/runtime-dispatch-journal-v0281.md)의 JUnit/수집 요약·보존 감사는
`/tmp/gp281.zhDhz3`에 보존한다. 기존 journal schema·불변 trigger·EXTRA/fsync/flock을 재사용하며 native 서명 domain은
합성과 분리한다. owner process와 같은 RLock custody 아래에서만 lease를 사용한다. Dispatch-only는 Unresolved로
남기고 Receipt까지 커밋됐으면 현재 권한/소유 확인 후 무재실행한다. old prefix restore는 최신성/미실행 증명이 아니다.
실제 head/witness/current source·독립 OS deadline과 복구 fence 연결이 필요하며 이 current_reader는 시험 전용이다.

actual cluster/node/config/socket·GPU·managed DB·원래 Secret/key·회계/Unknown 변경0·보존35DB 기동/migrate0이며
관련410/410·전체6,493 수집만이다. SQL/lock63·원본11·동결45·원래 capture/raw/key/outbox/Gap을 보존하고 actual image는
v0.259/schema062다. 신규 agent1/evidence1 모듈은 미배포다. 다음은 actual current head/custody·독립 OS deadline 및 CPU
container 우회/단절/재시작·FD/cgroup/모든 generation, 이어 GPU/LWS·비영 정산·P2/P3/RC다. 같은 승인은 반복하지 않는다.

v0.280 [고정 native 연결](../../design/scoped-native-runc-v0280.md)의 JUnit/수집 요약/native State proof·보존 감사는
`/tmp/gp280.mm5d86`에 보존한다. native ABI는 Linux libc/memfd/seals이며 거절 시 unsealed/disk 실행으로 fallback하지 않는다.
설치 receipt의 root/bundle device/inode/owner/mode pin은 재시작에도 유지한다. replacement path를 다시 capture하여
ownership을 재기준화하지 않는다. 같은 private writer custody를 유지하고 effect 뒤 spec 변경은 Unresolved로 보존한다.
State/Kill/Delete 복구는 원래 bundle 부재를 허용하지만 현재 ownership/permission과 root pin은 요구한다.

개발 호스트 runc1.3.5는 새 private `/tmp` root의 State2회/exit1·entry0·binary 불변만 검증했다. Create/Start/Kill/Delete·
runtime socket·cluster/node·managed DB/GPU·source key/원래 Secret·회계/Unknown 변경0이다. 관련256/256·전체6,438 수집만·
보존35DB 기동/migrate0·SQL/lock63·원본11·동결45·원래 capture receipt/journal을 유지했다. actual image는 v0.259/schema062다.
다음은 기존 불변 dispatch의 실제 custody/head·독립 OS deadline 연결과 CPU Create/Start·우회/단절/재시작·FD 검증이다.
실제 LWS/GPU 전체 반환·비영 정산·P2/P3/RC·첫 배포판은 미완료이며 아래는 당시 이력이다.

v0.279 [사용자 runtime guard](../../design/scoped-runtime-guard-v0279.md)의 JUnit/수집 log·보존 감사는
`/tmp/gp279.Ankmju`에 보존한다. actual cluster/node exec/config/socket·managed DB·source key/원래 Secret·GPU·정산
접촉/변경0이고 개발 호스트 `runc --version`만 조회했다. 새 `/tmp` PostgreSQL/SQLite fixture는 실제 source/집행기가 아니다.
관련187/187·전체6,369 수집만·보존35DB 기동/migrate0·SQL/lock63·원본11·동결45·원래 capture receipt/journal을 유지한다.
Known 결과는 권한/소유 확인 후 무재실행하며 Unresolved는 자동 retry/성공 합성 없이 provider reconciliation을 요구한다.
Kill/Delete는 expired launch/source/old boot 자체가 아니라 current ownership/permission으로 제한한다. State는 fresh read다.
실제 native producer 연결·독립 OS deadline·GPU 전체 반환·LWS 정산·P2/P3/RC는 남으며 아래는 당시 이력이다.

v0.278 [실제 imports 조사](../../design/release-pilot-runtime-import-actual-v0278.md)의 안전한 actual projection·JUnit/
수집 log는 `/tmp/gp278.SRUKKG`에 보존한다. 원문/base64 원문/파일명·임의 설정 값은 저장하지 않았다.
기존 두 helper UID/readOnly host mount만 사용했고 imports8/root4·fresh 권한/주체/node/boot를 확인했다.
runtime socket/host 설정·source key/원래 capture Secret·managed DB/GPU에는 접촉하지 않았다. 객체/PSA/RBAC/
원장/Unknown 변경0·보존35DB/새 PostgreSQL 기동0이다. 일반 read의 atime 변화 가능성은 있다.
관련250/250·전체6,287 수집만·SQL/lock63·원본11·동결45·원래 capture receipt/journal을 유지한다.
다음은 전용 사용자 실행의 실제 producer·우회/연결 소실/기한/재시작/반환·기존 정산이다. 추가 읽기 대기는 해소됐고
같은 질문을 반복하지 않는다. 전역 runtime/advertiser 변경 영향과 지속성/복구는 기존 pilot 승인과 대조한다.
아래 응답 대기 표시는 당시 이력이다.

v0.277 [imports 제한 읽기](../../design/release-pilot-runtime-import-read-v0277.md)의 local JUnit/수집 log·보존 감사는
`/tmp/gp277.yQuJNh`에 보존한다. 실제 host/cluster·DB·token·source·GPU·원장 접촉/변경0·새 PostgreSQL/보존35DB 기동0이다.
직전 `/tmp/gp276.m8dIGq`의 실제 상태/자격을 이번 fresh 증거로 복제하지 않는다. `capture`는 민감 raw를 메모리로만
반환하고 공개 CLI는 이름/경로/원문/비밀을 제외한다. 임시 fixture 경합·32reader·CLI 재시작은 native host 집행이 아니다.
관련214/214·전체6,251 수집만이며 추가 config-v3.toml.d 읽기 응답은 아직 없다. 같은 질문을 반복하지 않는다.
다음은 해당 범위 확정과 fresh UID/권한·실제 bounded 읽기/native 검토·독립 O3/사용자 중앙 정산/GPU/P2/P3다.
SQL/lock63·원본11·동결45·원래 raw/key/outbox/Gap·Unknown을 유지했으며 아래는 당시 이력이다.

v0.276 [사용자와 runtime 범위](../../design/release-pilot-user-runtime-scope-v0276.md)의 private proof/JUnit/수집 log·
현재 operator/user 입력은 `/tmp/gp276.m8dIGq`에 보존한다. token/plan/signing key·원본 사용자 응답은 출력/첨부/커밋하지
않는다. 같은 승인 pilot/issuer/주체/TTL3600 공식 OIDC 갱신은 수용됐고 owned API tunnel2개는 모두 종료했다.
제품/archive runtime은 전후 검증했으며 TLS·DB·worker·Unknown은 변경하지 않았다. 사용자 GET의 hold Unknown은
현재 조회이지만 native DB 원장 전체 재조회는 아니다. preflight는 non-Draft 거절이며 새 reserve를 실행하지 않았다.

기존 두 helper의 동일 root config만 총16회 제한 메모리 읽기했다. 원문 저장·imports 파일/디렉터리·socket·host 설정
변경0이며 다음 정확한 읽기 후보는 `/var/lib/rancher/rke2/agent/etc/containerd/config-v3.toml.d/*.toml`이다.
추가 범위 응답은 아직 없고 기존 root/relay 승인을 확장하지 않는다. source raw/key/outbox/Gap·capture bytes·SQL/lock63·
원본11·동결45와 보존35DB를 유지했다. 관련165/165·전체6,202 수집만·첫 배포판 미완료이며 아래는 이력이다.

v0.275 [실제 노드 relay](../../design/observation-node-relay-actual-v0275.md)는 목적지 명시 승인 후 기존
`/tmp/gp274.wRqeEg/split-plan`의 같은 SHA/journal을 재개했다. 새 증거/JUnit/수집 log·현재성 보고는 private
`/tmp/gp275.b28TO0`에 보존한다. plan에는 bearer가 있으므로 출력/첨부/커밋하지 않는다. v1/head0와 원래 capture
receipt/journal·서명키는 그대로이며 새 서명키 조회/socket/host exec·DB 직접 연결/Unknown 해제는 없다.

실제 원본 ACK/witness16은 기존 outbox에 남고 raw16/head/Gap은 보존했다. 두 번째 Pod DB SHA는 첫 after와 같다.
임시 Pod2/정책2/Secret1만 실제 UID 조건으로 정리했고 독립5이름 부재·PSA/API pin·source receipt/archive16을
재확인했다. Secret API 부재를 secure erasure로 주장하지 않는다. owned tunnel2개는 종료했다. 제품 PSA/RBAC/
DB/PVC/worker/GPU·회계는 변경하지 않았다. native DB 원장은 이번 fresh 조회가 아니며 v0.266 이력을 따른다.
로컬 DB는 새 `/tmp` fixture만 사용하고 보존35DB를 시작/migrate하지 않았다. 관련395/395·전체6,177 수집만이다.
다음은 실제 사용자 LWS 전체 현재성·O3 독립 증거/비영 정산·지원 GPU·동일 설치 P2/P3·고정 RC다. 아래는 이력이다.

v0.274 [relay/API namespace 분리](../../design/observation-relay-namespaces-v0274.md)는 실제 대상 변경 없이
로컬 계약·회귀와 private v2 후보만 준비했다. 증거/JUnit/수집 log와 후보는 `/tmp/gp274.wRqeEg`에 보존하며
`split-plan/relay.private.json`에는 source bearer가 있으므로 출력/첨부/커밋하지 않는다. 별도 target/입력 SHA와
공식 init/status·head0/intent0을 수용했지만 namespace UID는 v0.273 pin이고 이번 native 수용은 아니다.
옛 `/tmp/gp268.2JM0ix/plan`의 같은 plan SHA/head0와 guard source bytes를 유지했다. signing key/socket·실제
host/cluster/source HTTP/managed DB·GPU/회계 접촉/변경0이며 새 DB 시험은 `/tmp` fixture만 사용했다.
관련367/367·전체6,149 수집만이다. 목적지 변경 응답 뒤 fresh 두 namespace/PSA/node/source/capture를 재확인하고
같은 원본 ACK/재시작/known UID 정리로 진행한다. 제품 namespace/RBAC/DB/worker 정책은 변경하지 않는다.
아래는 당시 이력이다.

v0.273 [실제 relay admission 거절](../../design/observation-relay-admission-v0273.md)은 승인된 기존 pilot의
현재 subject·namespace/node UID/boot/Ready·API image와 source/capture를 재확인했다. 제품 namespace의 baseline
hostPath 거절로 영속 생성/host 원본 조회·ACK/source token 영속 전달/DB 직접 접속/GPU/회계 변경0이다.
제품 정책·worker·Unknown은 유지했고 private plan/journal과 원래 capture receipt/journal은 보존했다.
공개 자료와 원래 Secret/signing key를 구분하며 원래 key는 다시 읽지 않았다. Secret의 승인된 server dry-run을
영속 자격 전달0과 혼동하지 않는다. owned TLS passthrough1개는 종료했다.

실제 trace·공개 결과·JUnit/수집 log는 private `/tmp/gp273.fcl1aT`에 보존한다. 새로운 test DB는 `/tmp` fixture만
사용했으며 보존35DB는 시작/migrate하지 않았다. 관련230/230·전체6,091 수집만이다. 다음은 source Secret1·
Pod2·egress1만 기존 system namespace로 옮기는 범위 확정과 명시 relay/API UID 계약→실제 ACK/재시작/UID 정리다.
제품 namespace/RBAC/DB/worker 정책을 변경하지 않는다. 승인된 동일 범위는 재승인하지 않는다. 아래는 이력이다.

v0.272 [전체 로컬 회귀 기록](../../evidence/local-full-regression-v0272-2026-10-03.json)은8개 native 실행의 종료를
확인했다. 알려진8개 새 `/tmp` PostgreSQL과 runner는 남지 않았고 원본 log/JUnit/목록·초기 tracked hash는
`/tmp/gp-full-v0271.99hUjH`에 보존했다. 초기6,084통과/월 fixture1실패와 수정 후46통과를 구분한다. unchanged
6,040+관련46의 수용 집합은 현재6,086건과 일치하지만 단일 최신 전체/고정 RC·actual cluster 수용이 아니다.
제품 source·SQL/lock63·원본11·동결45·보존35DB를 유지한다. 이번 node/source 자격·managed DB·실제 GPU/제품
회계 접촉/변경0이다. 다음은 승인 범위를 대조한 actual node ACK/재시작/UID 정리·O3/GPU·동일 설치 P2/P3다.
아래 실행 중·재승인 대기·과거 환경 표시는 당시 이력이며 최신 상태와 구체 변경분을 우선한다.

v0.271 [Credit 월 구분 검증](../../evidence/credit-month-regression-v0271-2026-10-03.json)은 개발 호스트의 새 `/tmp`
PostgreSQL만 사용했다. 원래35DB·managed DB·클러스터·node 원본·source 자격·실제 GPU/제품 원장에 접촉/변경하지 않았다.
SQL/lock63·원본11·동결45와 제품 source를 유지했고 현재/이전 월 fixture 보정의 최종 관련46/46을 수용했다.
초기 전체6,085건8개 실행은 아직 진행 중이며 수정 후6,086 수집을 통과로 바꾸지 않는다. 같은 handle의 종료
결과/현재 source SHA와 중복을 대조한 뒤 actual node ACK/재시작/UID 정리·O3/GPU·동일 설치 P2/P3를 잇는다.
같은 승인 작업은 반복 승인하지 않으며 이 로컬 실행은 새 host/자격 목적지의 변경 권한이 아니다. 아래는 이력이다.

v0.270의 [관리 capture 범위 검증](../../design/observation-capture-check-v0270.md)을 우선한다. 2026-10-02
16:29:21~16:29:35 UTC에 현재 source system namespace·node UID/boot·권한을 확인하고 원래 Job/session/stage child의
부재와 source Pod list2 빈 결과를 수용했다. 원래 v0.245 capture receipt/journal의 bytes·head는 같으며 original Secret/
manifest/key 없이 기존 readonly 이력을 검증했다. node 원본/socket·source HTTP·host exec·DB 직접 접속·영속 객체/
ACK·GPU/정산 변경0이다. 현재 제품 건강/image를 이번에 다시 조회하지 않았으며 최신 확인은 v0.269다.
관리 API 범위가 clear여도 host 전체 writer 부재/후속 쓰기 승인/fence/반환으로 승격하지 않는다. 다음은 구체 범위
응답 뒤 fresh node 원본 guard와 공식 relay ACK/재시작/UID 정리이며 같은 승인은 반복하지 않는다. 아래는 이력이다.

v0.269의 [source 사전 확인](../../design/observation-source-check-v0269.md)을 우선한다. 2026-10-02
16:11:30~16:11:34 UTC에 기존 cluster/namespace·workstation1 UID/boot·API Service/Deployment/Pod UID·image
v0.259와 pinned CA의 공식 source GET38·receipt/archive16·현재 등록/head16/store·원래 Gap을 확인했다.
제품 package v0.263/schema062이며 owned tunnel4개는 종료했다. node 원본/ACK·Secret 전달·host exec·클러스터
객체·DB 직접 접속/GPU/정산 변경0이다. 초기 outbox SHA를 현재 조회값으로 쓰지 않는다. source snapshot은
closed-writer·host 변경 승인·fence/반환·Unknown 해제의 근거가 아니다. 다음은 구체 범위 응답 후 fresh writer/
원본 확인과 공식 node relay ACK/재시작/UID 정리다. 같은 승인 범위는 재승인하지 않는다. 아래 환경/복구/승인
미해결 표시는 각 버전 당시의 이력이며 최신 status·남은 티켓을 우선한다.

v0.260의 [최신 image 실제 반입](../../design/release-pilot-latest-image-v0260.md)을 우선한다.
2026-10-02 fresh 고정 target/subject·권한14·boot/건강/helper/disk를 대조하고 v0.259 amd64 image를 workstation1에
승인된 TLS-ACK로 반입했다. 독립 node ref/content·GPU0/hostPath0 smoke·임시5 UID cleanup/receipt·listener0을
수용했다. private `/tmp/gp260.kd7BIk`의 plan/journal/receipt와 원본 kubeconfig·노드 image·보호 source/key/outbox는
보존했다. exact 임시 credential 사본3개만 삭제했고 복구 보장/secure erasure를 주장하지 않는다.
actual 제품 DB/자격/API trust/PVC·GPU·정산·Unknown 변경0이다. 제품 v0.244는 과거 GET 이력이며 이번 건강
재조회가 아니다. 기존 노출 사고와 actual 복구·전체 client custody/별도 archive 승인은 계속 미해결이다.
next는 공식 actual 복구 수용→이번 image CAS rollout→archive/node ACK·O3/GPU/P2/P3이며 반입을 반복하지 않는다.
아래는 이력이다.

v0.259의 [목표 manifest와 최신 image](../../design/release-target-manifest-image-v0259.md)를 참조한다.
새 local-v0259는 최신 Client/target 명령 보정이 포함된 개발 host amd64 후보다. config ID·source SHA·wheel/설치512·
target3.12.14/x86_64·CLI25·native TLS fixture를 확인했고 tar/gzip은 private `/tmp/gp259.M4706S`에 보존한다.
최초 실패 local-v0257과 기존 base/v0.254 tag는 유지한다. 기존 node v0.254·제품 v0.244는 이번 건강 재조회가 아니다.
이번 actual cluster/DB·제품 자격/API trust/PVC·host/GPU·Unknown 변경0이다. actual 복구·전체 client custody와
별도 archive 승인은 대기다. next는 fresh 환경/권한/disk/helper 후 승인된 새 image 반입과 독립 ref/content·CPU0
smoke·known UID 정리, 실제 복구 승인 뒤 제품 복귀/CAS rollout·archive/node ACK·O3/GPU/P2/P3다. 아래는 이력이다.

v0.258의 [현재 pilot과 authority 범위](../../design/release-pilot-authority-scope-v0258.md)를 우선한다.
2026-10-02 06:28:19 UTC 재검사에서 고정 UID/boot·subject와 두 노드 Ready/GPU1 광고·지정8권한 허용을
확인했다. workstation1 amd64/TITAN RTX와 spark-6bd6 arm64/GB10은 API label이며 NVML/CUDA 실측이 아니다.
과거 H200 service account 권한 부족을 현재 Rancher pilot 장애로 반복하지 않는다. 기술적 RBAC와 변경 승인,
GPU 광고와 점유/건강·독립 authority를 구분한다. 이번 제품 Secret/DB·host/Operator·GPU·Unknown 변경0이다.
기존 노출 사고의 실제 자격/API CA·전체 client trust/custody 복구와 별도 archive/PVC 승인은 대기다.
현재 node image amd64/v0.254는 최신 Client나 arm64 수용이 아니며 next는 공식 actual 복구→최신 artifact/CAS
배포→archive/node ACK/currentness·O3 독립 증거/비영 정산·GPU/P2/P3다. 아래 값은 당시 이력이다.

v0.257의 [사용자 CLI TLS와 재시작](../../design/release-cli-tls-recovery-v0257.md)을 우선한다. local TLS의
새 CA 접속·옛/default CA/hostname 거절·redirect GET/POST 실패와 같은 새 `/tmp` DB의 공식 HTTPS API/CLI/worker/
선택 agent 여정·API 재시작/usage/table/sequence 불변을 수용했다. fixture gateway·fake runtime이며 actual pilot 복구/
전체 client custody나 GPU 증거가 아니다. 이번 cluster/실제 DB·제품 자격/API trust/PVC·Unknown 변경0이다.
기존 실제 node image v0.254는 이번 Client 보정이 없으며 최신 wheel7/source512는 local artifact다. next는 승인 확인 후
actual 자격/trust 복구와 전체 client custody·제품 복귀→최신 artifact 대조/rollout이다. 별도 archive와 P1/P2/P3는 남는다.
기존 자격 노출 사고는 실제 복구 검증 전까지 미해결이다. 아래 값은 과거 이력이다.

v0.256의 [실제 관측 보정 image 반입](../../design/release-pilot-relay-image-v0256.md)을 참조한다. current
대상/boot/권한·기존 helper·rke2 containerd disk 재검사 후 v0.254를 workstation1에 반입했다. TLS ACK·독립 ref/content·
비특권 GPU0/hostPath0 smoke 및 임시5 UID 정리/receipt·listener0을 수용했다. node image/보호 원문/key/outbox는
보존하고 임시 token/bearer/server key 사본3개만 삭제했다. private plan/journal은 보존하며 secure erasure를 주장하지 않는다.
제품 DB/Secret/API CA·trust/PVC와 GPU 실행은 변경0이고 기존 노출 사고는 미해결이다. next는 승인된 actual 자격/
trust·전체 client custody·제품 복귀 수용→이번 image exact manifest/CAS rollout이다. 반입을 반복하지 않는다.
별도 archive 승인·actual node ACK/user currentness·O3/GPU/P2/P3는 남는다. 아래 값은 과거 이력이다.

v0.255의 [offline 후보 image](../../design/release-runtime-relay-image-v0255.md)를 참조한다. 후보 v0.254는 개발
host의 exact config ID이며 source068ec20/wheel7/설치512·CLI25·NRI import2와 synthetic receipt/native20relay를 검증했다.
기존 node image v0.248·제품 v0.244는 이전 조회 이력이고 이번 actual 건강 확인은 아니다. actual cluster/DB/Secret/
pilot host/GPU 접촉·전송/반입/rollout·Unknown 변경0이다. 보존35DB·SQL/lock·동결/원본 hash·보호 raw/key/outbox를 유지한다.
next는 승인된 actual 자격/API trust 복구·전체 client custody·제품 복귀 수용과 승인 범위의 fresh 환경/권한/disk/helper
검사→새 artifact TLS-ACK/ref-content/CPU0 smoke/UID 정리다. product rollout은 실제 복구 뒤 동일 manifest/CAS로 수행한다.
별도 archive/PVC·node ACK/user currentness·O3/GPU/P2/P3는 남는다. 아래 값은 과거 이력이다.

v0.254의 [관측 relay 경쟁 보정](../../design/observation-outbox-concurrency-v0254.md)을 우선한다.
공식 read-only target probe에서 기존 cluster/system/trial namespace와 workstation1 UID/boot/Ready를 두 round 대조했다.
subject/create 권한·격리·GPU 점유·host socket/journal·제품 건강 검사는 아니며 신규 변경 승인으로 확대하지 않는다.
이번 cluster 쓰기·pilot DB/Secret 접촉·host/GPU 변경·Unknown 해제0이다. source/key/노드 original outbox를 보존한다.
로컬 ACK/witness 경쟁 보정과 새 wheel7/source512 exact를 실제 노드 ACK·영속 archive·GPU 정산으로 표시하지 않는다.
새 소스는 기존 node image에 없으므로 실제 rollout 전 최신 artifact 대조가 필요하다. 다음은 승인된 actual 자격/API
trust 복구·전체 client custody·제품 복귀, 이어 별도 archive 승인과 P1/P2/P3다. 아래 값은 이력이다.

v0.253의 [TLS와 역할 검사](../../design/release-pilot-credential-checks-v0253.md)를 우선한다. verify-credentials는
실제 복구 뒤 승인된 loopback route에서 CA/Host/SNI/exact leaf·health·5역할 TLS/새 로그인·42501·옛28P01을 읽기 검사한다.
current 대상과 native desired·private 입력/trust를 계속 대조하며 trace를 disk/stdout에 남기지 않는다. 새 client CA 파일과
검사 성공만으로 전체 client handoff/custody나 사고 복구 완료를 선언하지 않는다. 실제 회전/CA·trust 및 storage/API 승인
응답은 대기이고 이번 actual 접촉/변경0이다. 다음은 공식 actual 복구·검사와 trust/custody 수용이다. 아래 값은 이력이다.

v0.252의 [공식 자격 복구 운영자](../../design/release-pilot-credential-operator-v0252.md)를 우선한다.
고정 plan·현재 권한/대상·Pod0·native 회전/세션 부재·Secret CAS·trust 파일·제품 복귀를 단계 CLI로 연결했다.
부분 DB/Secret/4개 Deployment는 같은 plan/intent와 current 상태로 재개하며 옛 자격 rollback·키 재생성·Unknown
해제는 하지 않는다. 실제 회전/API CA·trust와 별도 storage/API 승인은 대기다. 이번 실제 cluster/DB 접촉0이고
Ready4/client CA 파일을 실제 TLS·역할별 로그인·trust 전환 완료로 표시하지 않는다. 다음은 승인된 exact 대상에서
공식 실제 적용·옛 자격 거절/새 TLS·역할/client trust·제품 복귀 수용이다. 아래 값은 과거 환경/건강 관측이다.

v0.251의 [pilot 자격 회전 준비와 부분 완료 복구](../../design/release-pilot-credential-recovery-v0251.md)를 우선한다.
v0.250 도구 출력의 DB5역할/API 개인키/cursor 노출은 실제 회전과 검증 전까지 해소된 것으로 표시하지 않는다.
API CA·trust 변경 범위와 기존 회전·storage/API 승인은 아직 응답 대기다. 이번 준비 CLI/DB 함수는 새 `/tmp` fixture로만
시험했으며 실제 자격·Secret·CA/trust·제품·클러스터/DB는 변경하지 않았다. CA 유지의 일반 회전은 사고 복구가 아니다.
기존35DB·원문/key/outbox·Unknown은 보존한다. 다음은 현재 권한/대상·제품 Pod0를 확인하는 공식 operator 흐름과
고정 plan의 실제 회전·세션 부재·Secret CAS·새 trust·제품 복귀 수용이다. 아래 환경/건강 값은 과거 관측과 구분한다.

[시작점](README.md). 과거 값은 식별 대조용이고 v0.224의 현재 확인은 아래에 따로 적는다. v0.201에서는 Rancher
local direct API로 node/LWS/Volcano와 전용 pilot 범위를 확인하고 bootstrap13개 및8객체 server-side dry-run을
수행했다. v0.203에서는 H200 없이 새 전용 scope의 actual CPU user LWS 두 rank를 실행하고 생성 객체10개를 UID
조건으로 모두 정리했다. v0.204는 새 LWS source와 admission8/8까지 확인했지만 host helper는 create 전 거절돼
세 번째 시도의 host NRI·GPU·DB/회계 접촉은 없었다. v0.205는 socket lease와 원복 gate를 로컬 구현·시험했으며
실제 host 변경은 여전히0이다. v0.206은 lease CLI 포함 AMD64 image를 개발 host Docker에만 빌드했다.
v0.207은 current Rancher transport target과 exact archive/import plan까지 만들었지만 실제 create/import는 승인
경계에서 거절돼 cluster/node 변경0이다.
v0.208은 clear HTTP를 local TLS/bearer/hash ACK server로 교체하고 실제78MB loopback 전송을 검증했지만 actual
cluster helper/import는 시작하지 않았다.
v0.209는 현재 target/helper digest를 read-only 재확인하고 secure 4객체 plan의 server dry-run4/4만 수행했다.
실제 객체와 node image는0이며 임시 key/token/certificate/plan은 삭제했다.
v0.210은 네 객체의 exact scope create/cleanup journal을 로컬 구현·시험했다. 실제 API create/delete, node import,
host/GPU/DB 변경은0이다.
v0.211은 이 journal에 pinned HTTPS 한 객체 실행 CLI를 연결했지만 합성 transport로만 시험했다. actual credential을
읽거나 cluster API를 호출하지 않았고 node/host/GPU/DB 변경은 계속0이다.
v0.212는 current owner-only Rancher kubeconfig로 target 두 round와 SelfSubjectReview를 actual read-only 실행하고
CA/token/private receipt 물질화와 offline verify를 마쳤다. 임시 credential directory는 삭제해 잔존0이고 actual
object create/delete, image import, host permission, GPU, DB/회계 변경은0이다.
v0.213은 exact transfer ACK를204 전 private hash-chain에 fsync하도록 로컬 구현·시험했다. actual transfer/server/
cluster/node/host/GPU/DB 변경은0이다.
v0.214는 import Pod terminal/log와 독립 node ref/content verifier를 로컬 구현·시험했다. actual current toolkit helper의
UID/digest/read-only `/host`와 기존 helper image의 ctr list/check 출력 형식만 read-only 확인했다. 후보 image import,
cluster object/host permission/runtime/GPU/DB·회계 변경은0이다.
v0.215는 node-import receipt에 고정된 no-hostPath smoke plan과 create/terminal/cleanup lifecycle을 로컬 구현·시험했다.
개발 host의 기존 exact image를 network none/read-only/non-root/cap-drop/host-mount0으로 transient 실행하고 `--rm` 정리했다.
actual cluster Pod, node image, host permission, GPU, DB·회계 변경은0이다.
v0.216은 새 Rancher kubeconfig로 target/subject/권한/helper/disk/artifact를 actual read-only 재확인했다. ephemeral
credential/plan은 Secret API 전송 승인 gate에서 중단한 뒤 parent 전체를 삭제했다. broad Pod GET transcript에 나온 unrelated
Rancher machine credential은 값 없이 incident로 기록했으며 Rancher에서 회전해야 한다. 완료 Pod 삭제나 local file 삭제는
credential 무효화 증거가 아니다.
v0.217은 transfer CA/key/bearer의 새 private generator와 restart verifier를 구현·시험하고 실제 local generate/verify 후
exact directory를 삭제했다. 승인 전 material은 재사용하지 않고 actual attempt마다 새 path/hash로 생성한다. local 삭제는
Rancher credential 회전, cluster cleanup, node image/GPU 반환 증거가 아니다.
v0.218은 import4 server dry-run을 immutable event chain과 current plan/target/subject/access/absence에 묶었다. actual API에는
실행하지 않았고 합성 response loss/persistence/drift/restart만 시험했다. incomplete/intent chain은 재사용하지 않으며 Secret
intent를 payload 전송으로 단정하거나 dry-run API absence를 real cleanup/node 반환으로 해석하지 않는다.
v0.219는 v0.218까지의 전체5,069건을 네 새 `/tmp` PostgreSQL shard에서 모두 통과하고 종료 뒤 fixture process 잔존0을
확인했다. 보존35DB·cluster·host·GPU·managed DB·production accounting 접촉이나 실제 수용 증거는 아니다.
v0.220은 새 kubeconfig의 owner-private 사본으로 target/subject/권한12/12와 node/helper/disk/artifact를 read-only
재확인하고 임시 private parent를 삭제했다. prior Rancher machine credential 회전 완료나 actual import 수용 증거는 아니다.
v0.221은 보존 Go toolchain/module cache로 checkpoint/NRI oracle을 offline 재수용하고 `/tmp` binary/cache를 삭제했다.
제품 runtime·실행 cluster·host package 설치나 원격 CI 증거가 아니다.
v0.222는 현재 tree 정적·생성물·offline lock과 제품 wheel7개/archive7/7/payload505/505 source-byte 일치를 재수용하고
`/tmp` build/추출 directory를 삭제했다. Git remote가 없어 원격 CI는 실행하지 않았으며 cluster/host/managed DB/GPU·
회계 변경은0이다. H200은 이 로컬 gate나 일반 NVIDIA GPU pilot의 선행 조건이 아니다.
v0.223은 최신 wheel의 current console entry point24개를 fresh offline venv에서 실행하고 새 `/tmp` PostgreSQL로
API·CLI·worker·중앙 정산·actual local dump/restore·합성 disposition 재시작을 다시 수용했다. 제한 sandbox의 최초
`pg_ctl` 실패는 제품 판정에서 제외하고 socket 허용 환경의 새 fixture 결과와 분리했다. 실제 cluster/host/managed DB/
GPU·production accounting 변경은0이고 exact 임시 parent는 삭제했다.
v0.224는 v0.223 변경 뒤 current HEAD 전체5,070건을 네 새 `/tmp` PostgreSQL shard에서 모두 통과하고 종료 뒤
fixture process/directory 잔존0을 확인했다. 보존35DB·cluster·host·GPU·managed DB·production accounting 접촉이나
실제 수용 증거는 아니다.
v0.229는 fresh actual CPU LWS source와 exact 7객체 plan을 만들고 server dry-run7/7을 통과했다. source-stage Job과
session Pod는 실제 생성하지 않아 host child/socket permission/NRI connection은0이다. 별도 승인된 current image import와
GPU0 smoke는 수행했으며 임시 LWS10+bootstrap SA1+import4+smoke1은 known UID로 정리했다. workstation1에는
`gpu-platform-nri-s1:local-v0229-live-session` OCI index `sha256:7508f08f…67bb`의 ref/content만 보존된다. 새 actual
lease는 이 source를 재사용하지 말고 another fresh LWS/source와 새 private credential/plan/lifecycle로 시작한다.
v0.230은 그 7객체 plan의 create/reconcile/terminal/UID cleanup lifecycle을 로컬 구현했다. actual API·host/socket은
호출하지 않았다. journal이 Unknown create를 표시하면 같은 이름을 재POST하거나 임의로 입양·삭제하지 않는다. cleanup
완료 receipt도 API 객체 범위일 뿐 host source 제거·socket 원복·GPU/회계 반환이 아니다. 새 actual 시도는 another fresh
LWS/source, 새0700 journal/credential/plan을 쓰며, source binding의 node UID/boot/runtime과 current subject/access가
달라지면 중단한다.
v0.231 actual 시도에서 API default omission과 sidecar cleanup 결함을 발견했다. 현재 workstation1 `/run/nri/nri.sock`은
device26/inode2076240을 유지하지만 root:10001 mode0770이며, 관련 API/LWS 객체는 정리됐어도 host 복원은 미완료다.
새 session을 시작하거나 임의 chmod/chown하지 않는다. source5 exact journal의 CAS restore를 수행하는 일회성 root hostPath
Pod는 CHOWN/DAC_OVERRIDE/FOWNER, token/network 없음, 동일 inode root:root0755 독립 확인과 exact UID cleanup 범위를
명시 승인받은 뒤에만 실행한다. source child 제거는 복구 receipt 보존 뒤 별도 exact-file/rmdir 절차다.

## 1. 개발 호스트와 실행 클러스터

| 대상 | 확인/기록 | 의미 |
| --- | --- | --- |
| 개발 저장소 | `/home/san/backup/gpu_platform/platform` | 실제 Git root, main의 제품 기준점 bae0e6a |
| 상위 workspace | `/home/san/backup/gpu_platform` | 첨부에서 시작한 설계/개발 작업 공간 |
| 개발 호스트 | san-Precision-5820-Tower / x86_64 / Python3.12.10 | 이번 인계 작성 중 read-only 확인 |
| 개발 호스트 IP | 과거10.1.92.1 | CPU composition의 DB 연결에 사용한 값, 새 실행 전 현재 network 대조 |
| 현재 Rancher kubeconfig | 사용자 첨부를 owner-private `/tmp`로 복사 | Cluster Owner 확인. 내용·token은 출력/커밋하지 않으며 영구 경로로 간주하지 않음 |
| API endpoint | 과거 `https://10.1.92.12:6443` | 지정 테스트 클러스터 식별 기준 |
| cluster 식별 UID | `6ed4093c-ef08-4bab-947c-d60283ac91d1` | 과거 kube-system UID 기준. context 이름만으로 대체하지 않음 |
| CA SHA256 | `9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86` | 과거 승인 연결의 CA pin |
| workstation1 | 10.1.92.11 / amd64 / worker / TITAN RTX | UID cc37d04e-4cc6-4613-b278-7b1f5ee6bea2, 최신 GPU/driver/건강 재검사 필요 |
| spark-6bd6 | 10.1.92.13 / arm64 / worker / NVIDIA GB10 | UID 3b7cf6ae-2634-45f6-9296-55f72f24035e, 최신 GPU/driver/건강 재검사 필요 |
| workstation2 | control-plane/etcd, 마지막 기록 cordoned | UID ac30ad63-82a6-4248-b35c-9f9a96446ba6. 일반 worker로 가정하지 않음 |

v0.201 current 확인에서 `workstation1`은 TITAN RTX1·Ready/schedulable, `spark-6bd6`은 GB10 1·
Ready/schedulable, `workstation2`는 GPU0·cordoned였다. LWS controller와 Volcano deployment3은 각 1/1 Ready다.
H200은 없으며 일반 기능 pilot은 이 두 GPU 모델로 진행할 수 있다. H200 driver/NCCL·메모리·성능·실기종 호환은
H200 target이 생긴 뒤 별도 실행한다.

v0.202에서 workstation1에만 current AMD64 observer manifest
`sha256:a98c452e4a84432799af50ed5517ee9f040ceb030606874047179c0a22803553`를 node-local로 import했다.
registry pull이나 spark-6bd6/ARM64 availability가 아니다. 실제 canary 전 `ctr images check`와 node UID/boot를
다시 확인한다. import helper·smoke Pod와 임시 egress 정책은 UID 조건 삭제됐고 host staging 파일도 남기지 않았다.
node-local image를 정리할 때는 실행 container가 없고 해당 두 image reference가 같은 manifest를 가리키는지
확인한 뒤 reference 단위로 제거한다. content garbage collection을 수동 강제하거나 다른 cached image를 지우지 않는다.

v0.206 개발 host local 후보는 tag `gpu-platform-nri-s1:local-v0206-socket-lease`, image ID
`sha256:0eddcaa122830e6385a1cb2619d482fbde942f194c4de2471e23f4dba539574d`다. RepoDigests가 없으므로 이
값을 workstation1의 containerd manifest digest로 쓰지 않는다. 반입 전 exact ID로 새 archive를 만들고 size/SHA,
current node UID/boot/runtime/disk를 기록한다. partial transfer를 import하지 않고, 성공 import 뒤 containerd가 만든
manifest digest와 content ready를 별도로 읽어 새 admission에 사용한다. 과거 `a98c…3553` reference를 새 image처럼
덮어쓰거나 content GC로 제거하지 않는다. 이번 local build 자체는 node image나 실행 승인이 아니다.

v0.207 current kubeconfig는 Rancher proxy endpoint를 사용해 v0.201 direct endpoint target과 섞을 수 없다. private
target `/tmp/gpu-platform-pilot-v0206/target.json`은 current endpoint/CA와 같은 기존 cluster/node UID/boot를
고정했고 GET-only probe를 통과했다. 재사용 전 kubeconfig/target mode0600과 probe를 다시 확인한다. exact gzip은
78,337,830 bytes/SHA `b71795f1…20b`이며, 실제 전송/import는 사용자에게 구체 영향 승인을 받은 새 실행에서만 한다.
현재 port18766 server, import Pod/NetworkPolicy, 새 node image는 없다. 과거 dry-run을 create/cleanup 증거로 쓰지 않는다.

v0.208의 transfer server는 artifact를 최대128MiB immutable memory snapshot으로 읽으므로 gzip만 제공하고196MiB
tar를 직접 제공하지 않는다. bind0.0.0.0, public CIDR, unprivate parent/file, hash/size mismatch를 고치기 위해
검사를 끄지 않는다. actual 실행의 ephemeral CA/key/token은 새 mode0700 directory/mode0600 files에 만들고, public
CA만 ConfigMap, bearer만 Secret으로 투영한다. receiver ACK 뒤 server를 종료하고 key/token/수신 임시 bytes를
삭제한다. ACK나 import 실패를 node image ready로 합성하지 않으며 old image/content를 지우지 않는다.

v0.213부터 actual transfer CLI는 새 owner-private receipt directory도 필수다. `01-prepared`/`02-ready` 뒤 receiver
ACK가 내구화돼야 `03-ack`과204가 나오며 timeout은 `03-failure`다. existing/terminal directory를 재사용하거나 event
head를 편집하지 않는다. `AckCommitted`도 client가204를 받았거나 import가 실행됐다는 증거가 아니므로 import Pod와
node content/ref/no-hostPath smoke를 별도로 확인한다.

v0.214 verifier는 같은 attempt의 current plan, `AckCommitted` transfer directory와 lifecycle SQLite를 그대로 요구한다.
plan/transfer/lifecycle가 불완전하면 kubeconfig 접근 전 닫히고, current subject/access와 target을 exec 전후 재검사한다.
toolkit helper에서 허용된 node 명령은 exact ref의 `ctr images list`와 `ctr images check --quiet`뿐이다. output은 새
owner-private O_EXCL path로 만들고 재시작은 offline verifier로 읽는다. 이 receipt가 있어도 no-hostPath smoke, GPU,
physical release, allocation/fence, Credit/usage/release는 수용되지 않는다. candidate import 전에 과거 helper image에 대한
read-only 출력 확인을 candidate 수용으로 재사용하지 않는다.

v0.215 smoke plan은 v0.214 receipt를 복사·편집하지 않고 같은 private path에서 읽어 source plan SHA, target, image ref/config
ID와 node manifest digest를 재대조한다. plan/journal directory를 재사용하거나 event head를 자동 갱신하지 않는다. actual
create 전 server-side dry-run, current trial namespace Pod create/delete와 pods/log access, target boot/health를 다시 확인한다.
success terminal을 보존한 뒤에도 known UID cleanup 전 receipt를 완료하지 않는다. cleanup receipt의 API absence는 node
image 삭제나 GPU/Credit 반환이 아니며 old reference/content GC를 이 흐름에서 수행하지 않는다.

v0.209 dry-run plan hash `f3748a9c…9284`는 삭제한 임시 credential을 포함하므로 actual create에 재사용하지 않는다.
재개할 때 current target과 helper `@sha256:c927adbc…029c`를 다시 읽고 새 owner-private credential/plan/hash를 만든다.
renderer verify와 server dry-run 뒤에도 실제 create는 exact node-containerd 영향 승인이 있어야 한다. dry-run 객체는
잔존0이고 port18766 listener도0이다. 승인 뒤 실패하더라도 알 수 없는 UID를 이름만으로 삭제하지 않으며 journal한
UID만 precondition cleanup한다. node ref/content와 no-hostPath smoke 전에는 import 수용을 표시하지 않는다.

v0.210 actual attempt는 새 mode0700 lifecycle directory와 새 attempt UUID를 사용한다. journal header는 target 전체
digest와 expected subject, plan/request hash를 고정하므로 endpoint/context/CA나 UID/boot를 바꿔 같은 DB를 열지 않는다.
`UnknownCreateOutcome`이면 같은 이름 POST, 이름만 보고 채택, known UID cleanup 또는 receipt 생성을 하지 않는다.
`CreateCurrentUnconfirmed`은 response UID가 이미 내구화된 뒤 GET만 유실된 상태이므로 exact UID/inventory reconciliation만
허용한다. 만료 certificate는 새 create에 쓰지 않지만 known UID cleanup을 막기 위해 삭제하거나 journal을 새로 만들지
않는다. cleanup receipt는 API 객체 부재만 뜻하며 node image/GPU/physical release/Credit 반환으로 해석하지 않는다.

v0.212 credential materializer는 owner-only kubeconfig와 target을 입력받아 live target 두 round와 current subject가
검증된 뒤에만 새0700 directory의 `cluster-ca.pem`, `token`, `receipt.json`을0600으로 쓴다. stdout은 token-free이고
offline verify는 세 파일/mode/hash/target digest를 검사한다. token expiry는 검증되지 않는다. 이번 actual dry
materialization은 subject `user-25cp2`, current Rancher CA hash와 target identity로 성공한 뒤 directory까지 삭제됐다.
재실행은 기존 output을 덮지 말고 새 경로를 사용한다. 첨부 원본 mode0664나 삭제된 fixture를 actual credential로
사용하지 않는다.

v0.211 execute는 먼저 `--initialize`, 이어 credential-free `--status`에서 확인한 exact event head가 있어야 한다.
각 step은 새 transport와 current CA/token을 사용하고 두 target snapshot이 같을 때만 create/reconcile/delete 하나를
수행한다. status head를 shell에서 자동으로 읽어 네 단계를 loop하지 않고 객체마다 출력 UID/head와 target currentness를
검토한다. stale head를 새 값으로 무조건 바꾸거나 unknown create journal을 삭제해 재시작하지 않는다. terminating UID는
404 전까지 pending이며 DELETE를 반복하지 않는다. CA/token/plan/journal은 Git에 넣거나 stdout에 출력하지 않는다.

v0.203 actual CPU LWS의 임시 namespace `gp-serving-user-a6a89ba9eb`과 같은 이름의 Queue는 삭제 확인됐다.
private 결과는 `/tmp/gpu-platform-user-lws-v0203a`에만 있고 executor token을 커밋하거나 출력하지 않았다. 재실행은
새 directory를 사용하고 기존 결과를 덮어쓰지 않는다. H200 부재는 CPU/source 기능 검증의 복구 장애가 아니며,
H200 특화 수용을 현재 TITAN RTX/GB10 결과로 대체해서도 안 된다.

v0.204의 최신 임시 namespace `gp-serving-user-77420b9232`와 Queue/LWS/Pod는 삭제 확인됐고 helper
`nri-host-prepare-v0204c`, egress `nri-observer-egress-v0204c`, S1 후보8개는 생성되지 않았거나 최종 부재다.
private 결과는 `/tmp/gpu-platform-user-lws-v0204c`, registration/receipt/token은
`/tmp/gpu-platform-nri-live-v0204c`에만 있으며 Git에 넣지 않는다. 재시도는 이 source/attempt를 재사용하지 않는다.
승인될 제한 helper는 exact 새 source directory와 `/run/nri/nri.sock`만 mount하고 socket device/inode/uid/gid/mode를
변경 직전 재확인한다. 원래 `root:root 0755`와 같은 inode를 connection 직후 복원하지 못하면 canary를 중단하고
Unknown host mutation으로 조사한다. containerd restart, `/run/nri` 상위 chmod, 전체 `/var/lib` mount는 범위 밖이다.

v0.205의 `gpu-platform-nri-s1-socket-lease`는 위 제한 helper가 사용할 로컬 상태 기계다. source directory의
`socket-lease.sqlite`가 registration/node/boot, exact `/run/nri/nri.sock`, 최초 root:root0755 metadata와
임시 root:10001 0770 정책을 고정한다. 실제 적용 순서는 새 source에서 `prepare`→현재 event head를 넣은 `apply`→
observer connection 확인→현재 event head를 넣은 `restore`→read-only `status`다. apply/restore 사이의 프로세스
중단은 새 apply가 아니라 status의 Unknown/partial을 확인하고 같은 head로 restore한다. socket이 없어졌거나
device/inode/ctime 전이가 허용 범위를 벗어나면 임의 chmod/chown으로 맞추지 말고 host mutation Unknown으로
격리한다. `Restored` 뒤에도 실제 current metadata가 event와 다르면 cleanup을 진행하지 않는다. 기존 v0.202
node-local image에는 이 CLI가 없으므로 새 image를 build/review/import해야 한다. 이번 로컬 시험은 실제 helper,
NRI connection, raw/head/ACK 또는 GPU/회계 수용이 아니다.

사용자는 workstation1을 재설치할 수 있다고 말했지만 실제 재설치 완료를 확인한 상태는 아니다.
노드 이름이 같아도 UID/boot가 바뀌면 기존 승인·binding을 재사용하지 않는다.

## 2. 디스크와 네트워크의 알려진 이력

workstation1은 사용자 제공 출력에서 LVM LV를100GiB→500GiB로 늘리는 것은 성공했으나 ext4 online resize가
I/O error로 실패했다. 이후 Ready/pressure 없음·일부 GPU 학습/CPU 추론 성공은 관측했지만 파일시스템 수리나
스토리지 내구성의 완료 증거가 아니다. 과거 `df`/free space만으로 image pull·긴 GPU 작업을 승인하지 않는다.

개발자는 이 인계만으로 host filesystem repair, lvextend/resize2fs/e2fsck, 재부팅, 노드 재설치/탈퇴·재등록을 수행하지 않는다.
이 작업들은 공유 클러스터/데이터에 별도 영향을 준다. 사용자가 실제 지시한 유지보수와 범위를 구분한다.

과거 DNS 지연과 frontend TLS socket timeout을 관측했다. v0.91의 한 squares 실패에서는 직접 TLS socket의
10초 제한을 의도한40초 응답 대기에 맞춰 수정했다. v0.92 첫 drain 실패는 당시 상세 응답이 없어 근본 원인이 미확인이다.
두 실패를 같은 원인으로 합쳐 설명하지 않는다. 이후 성공은 네트워크 SLA 보장이 아니다.

## 3. 승인 이력과 현재 행동 범위

사용자는 테스트 클러스터를 개발 대상으로 지정했고, 과거 Volcano1.15.2/LWS0.10.0의63새 자원·14CRD·
controller4개·RBAC/webhook 설치와 CPU 시험을 명시 허용했다. 관련 변경은 이미 수행된 이력이다.
이후 제한된 CPU/GPU 수용의 실제 실행 결과도 저장되어 있다.

이미 승인된 같은 범위의 작업을 습관적으로 재확인하지 않는다. 다만 그 승인이 새 privileged observer·
host socket/노드 daemon/runtime 설정·임의 GPU 수/시간·기존 데이터 삭제까지 포함한다는 뜻도 아니다.
새 영향은 exact plan/manifest·수량·권한·대상·기한·정리 방법으로 구체화한 뒤 기존 승인과 대조한다.
자동 승인 검토가 거절하면 우회하지 않고 거절된 행동/이유를 알리고, 독립적인 로컬 개발은 계속한다.

최신 사용자 요청은 제품 개발 지속이다. 이 문서 자체나 로컬 backup custody 계약이 새 cluster/host 설치·실행
승인은 아니다. 다음 세션은 그때의 사용자 요청과 기존 승인 이력을 함께 적용한다.

## 4. 보존해야 할 로컬 자료

| 자료 | 기준 위치 | 규칙 |
| --- | --- | --- |
| 35개 기존 PostgreSQL | `.local/workloads-v093/preservation.json`의 preserved_databases | 시작/migrate/재초기화/삭제하지 않음. 마지막 상태 exit3 |
| 동결45파일 | `.local/serving-v050/verification.json`의 immutable_sha256 | 기존 bytes와 SHA 보존 |
| 기존 SQL001..053 | `packages/server/src/gpu_platform/adapters/postgres/migrations/` | 변경 금지, 필요한 새 SQL만 추가 |
| exact 의존성 | `uv.lock` | 관련 변경 필요성/호환성 검토 없이 재생성하지 않음 |
| 원본11 handoff | `docs/handoff/gpu-cluster-research/MANIFEST.sha256` | 원본의 지시와 현재 요청을 구분, bytes/hash 보존 |
| 최신 raw 검증 | `.local/workloads-v093/` | 시험 log/보존·wheel 확인 자료 |
| 실제 CPU trace | `.local/workloads-v092/` | 첫 drain 실패·성공 drain/rank0/rank1 scope 모두 보존 |
| 빌드 | `.local/wheels-v093/` | 7wheel/422source/data 기준, 새 build는 새 디렉터리 |

이 폴더에는 민감한 config/credentials가 있을 수 있다. `cat .local/**/*.json` 같은 전체 출력은 하지 않는다.
정확한 검증 키만 읽어 count/hash/status로 보고한다. `.local` 전체를 Git에 추가하지 않는다.
동결 파일의 내용이 없거나 해시가 다르면 그 사실을 기록한다. 현재 값을 새 기준으로 덮어써서 정상처럼 만들지 않는다.

다음은 기존 DB를 **시작하지 않고** 정지 상태만 조회하는 예다. pgserver가 준비된 같은 호스트에서 사용한다.

```bash
.venv/bin/python - <<'PY'
import json, subprocess, sys
from pathlib import Path
root = Path.cwd()
sys.path.insert(0, str(root / 'scripts'))
from local_postgres import LocalPostgres
saved = json.loads((root / '.local/workloads-v093/preservation.json').read_text())
statuses = {}
for relative in saved['preserved_databases']:
    pg = LocalPostgres(root / relative)
    result = subprocess.run([str(pg.bin / 'pg_ctl'), '-D', str(pg.data), 'status'], capture_output=True)
    statuses[relative] = result.returncode
print({'count': len(statuses), 'status_counts': {s: list(statuses.values()).count(s) for s in set(statuses.values())}})
assert len(statuses) == 35 and set(statuses.values()) == {3}
PY
```

예상과 다르게 살아 있는 DB가 발견되면 소유자/세션을 먼저 확인한다. 이 예에 자동 stop/delete를 붙이지 않는다.
새 버전에서 승인된 보존 자료가 늘었다면 최신 evidence의 목록을 사용하고35라는 숫자를 맹목 고정하지 않는다.

## 5. 새 환경에 저장소만 있을 때

Git 저장소의 코드·docs·api·lock·시험은 재현 가능한 부분이다. `.venv`, private kubeconfig,
`.local`의 보존 DB/raw/key와 wheels는 Git clone으로 전달되지 않는다.

1. Python3.12와 lock에서 요구하는 uv를 준비한다. 기존 호스트의 다른 Conda/시스템 환경을 임의 수정하지 않는다.
2. repo root에서 `uv sync --all-packages --frozen`으로 환경을 만든다. offline cache가 충분하면 `--offline`을 쓸 수 있다.
   의존성 다운로드가 필요한지와 실행 환경의 network/승인 제한을 확인한다.
3. product source/lock/OpenAPI baseline hash·원본 MANIFEST를 대조한다.
4. `tests/conftest.py`의 새 임시 PostgreSQL 시험을 실행한다. 과거 DB 파일이 없어도 단위/통합 fixture 개발은 가능하다.
5. 실제 cluster 시험은 지정 kubeconfig와 승인된 설치/UID 기록·현재 topology가 확보된 뒤 진행한다.
   파일이 없으면 새로운 실제 자격/대상 정보를 요청하고, 역사적 fixture 자격으로 대체하지 않는다.
6. `.local`의 원시 자료가 없으면 tracked evidence의 한계까지 인계한다. raw를 직접 대조하지 않았다는 점을 기록한다.

이 인계는 비밀 포함 archive를 만들지 않는다. kubeconfig/private key를 handoff ZIP이나 Git에 넣지 않는다.

## 6. 클러스터 작업 직전의 읽기 확인

사용 중인 기본 context를 암묵 사용하지 않는다. 명시 kubeconfig로 다음을 확인한다.

- API endpoint/CA·cluster UID가 승인 대상과 같은지.
- 각 node UID/boot·architecture·Ready/pressure·taint/cordon과 role.
- 현재 GPU capacity/allocatable/점유와 승인된 자원 요청. GB10의 memory N/A를 임의 숫자로 보충하지 않음.
- 실행 image의 두 architecture digest·현재 cache/pull 필요성과 디스크 여유/오류.
- Volcano/LWS controller4/webhook2의 현재 UID/spec·webhook 적용 범위.
- namespace/SA/Queue·DNS·전체 NetworkPolicy·Secret/PVC/PV UID/mode와 필요한 참조 권한.
- 실제 authority/observer/fence가 있을 경우 현재 source/epoch/boot/key·raw 보존 경로·Gap 유무.

kubeconfig의 token/client key를 출력하지 않는 `kubectl --kubeconfig <경로> get ... -o json`이나 기존 scoped reader로
필요한 비밀 없는 필드만 추출한다. output 전체를 채팅/문서에 복사하지 않는다. context 이름만 같다고 같은 cluster가 아니다.

## 7. 새 scope 실행/cleanup

pilot process 복구에서는 먼저 새 release/config hash와 DB schema061 exact check를 대조한다. process restart가
migration이나 local seed를 실행하게 만들지 않는다. 호환되지 않는 schema downgrade를 시도하지 말고 새 process를
정지한 뒤 schema061과 호환되는 검토된 release로 되돌린다. service/config 제거는 DB·관측 archive·원장·Unknown
hold·사용자 PVC/모델 삭제나 반환 승인이 아니다. 현재 test TLS terminator 절차를 운영 managed DB 복구 절차로
재사용하지 않는다. v0.115의 custody bundle은 지정 dump·외부 artifact의 hash와 operator가 선언한 목표만 묶는다.
운영 managed DB provider, backup/WAL·off-host 보관, key custodian, 실제 recovery point/복원 소요시간은 수용하지
않았다. 복원할 때는 새 격리 DB에 동일 dump를 복원해 `verify-restored-database`와 기존 restore-quarantine/current
authority 경로를 별도로 실행하고, worker·credential·dispatch는 잠근 상태로 둔다. 그 전에는 Unknown/Credit/slot
해제, GPU 반환/fence 또는 정상 process 재시작을 추정하지 않는다.
v0.116 drill handoff는 custody→quarantine의 exact backup file path/SHA와 후보 DB의 read-only 상태 동등성만 묶는다.
후보가 원본 DB여도 상태 동등성은 참일 수 있어 `database_dump_restored_provenance_validated=false`다. 운영 복원에서는
승인된 새 격리 target을 사전 확인하고 실제 dump/WAL restore 명령·시각/로그, snapshot 동일 시점, 외부 artifact/
current authority/credential 폐기 근거를 별도로 수집한다. 이 receipt는 그런 단계의 실행이나 두 단계 승인을 대신하지
않는다.
v0.117의 `scripts/isolated_restore_drill.py`는 현재 사용자가 만든 private `/tmp` fixture dump만 별도 새
Unix-socket PostgreSQL에 적용하는 개발 도구다. 실행 전에 dump/temp/time 예산과 디스크 여유를 확인한다. 표본 용량
한계는 hard quota가 아니며 archive SQL은 host sandbox가 아니므로 운영/외부 dump로 사용하지 않는다. 성공 뒤에도
임시 DB는 지워져 독립 운영 복원 증거가 되지 않는다. 현재 읽기 전용 확인은 역사적 test cluster와 node UID 일치에
한정되고, 승인된 pilot host config/account spec·managed DB 대상은 없다.

v0.118 `scripts/isolated_wal_recovery_drill.py`는 스스로 만든 새 `/tmp` PostgreSQL에서만 base backup 이후
WAL을 재생한다. 공급자 backup이나 보존 DB 입력을 받지 않고, 새 `gpuwal-*` 임시 cluster는 성공/실패 후
정지·제거한다. receipt의 local elapsed·WAL marker는 실제 RPO/RTO, off-host 보관 또는 정상 process 재시작
권한이 아니다. 현재 test cluster preflight는 UID/Ready 일치만 확인했고 PostgreSQL image cache/operator가
없었다. `workstation2`는 cordoned, `workstation1`의 과거 I/O 오류는 해결되지 않았다. 격리 pilot의 정확한
provider/host/storage/권한 변경 범위를 특정하기 전에 image pull·operator·PVC를 암묵 설치하지 않는다.

v0.185 시점 H200 current context는 API read-only 접속은 되지만 kubeconfig mode0664, 공유 namespace의
기존 workload, Node GET과 새 namespace/DaemonSet/SA/Role/RoleBinding CREATE 권한 부재 때문에 격리
authority 대상이 아니다. 현재 namespace의 Job/Pod CREATE 허용만으로 host observer/source 설치 권한을
추정하지 않는다. 전용 target이 제공되면 node/boot·namespace UID·주체와 exact 권한을 다시 읽고,
schema061 managed DB/API/CA·owner-private token을 고정한 뒤 `gpu-platform-authority-acceptance`를 실행한다.
그 receipt는 relay 복구 자료일 뿐 process 재시작, Unknown/Credit/slot 해제나 물리 GPU 반환 승인이 아니다.

v0.187(2026-09-27) 재확인에서도 server v1.33.4, context/namespace UID와 default ServiceAccount가 같고
Kubeflow/Istio 공유 label과 기존 Pod가 남아 있다. Job/Pod CREATE 외 Node GET, Namespace·DaemonSet·SA·Role·
RoleBinding CREATE는 없다. 따라서 현재 namespace에 workload만 추가하거나 mode0664 kubeconfig를 pilot
credential로 재사용하지 않는다. 전용 target·node UID/boot·owner-private credential·host rollback과
schema061 managed DB/private authority custody가 같이 제공될 때 위 절차를 처음부터 다시 수행한다.

v0.188의 namespace 권한 대조에서는 LWS/Volcano CRD는 설치됐으나 LeaderWorkerSet CREATE/DELETE와
NetworkPolicy·ResourceQuota·LimitRange CREATE가 거절됐다. PodGroup·Pod·Job CREATE만으로 수동 실행을
구성하거나 그 결과를 사용자 LWS 수용으로 기록하지 않는다. 전용 target의 최소 주체에는 LWS 수명·격리
객체와 UID 조건 cleanup 권한을 object/name 범위로 포함하고, 별도의 host source 권한과 혼합하지 않은 채
각 현재 주체를 mutation 직전에 다시 확인한다.

v0.119에서는 같은 fixture의 snapshot 뒤 transaction을 추가해, WAL을 끝까지 재생한 후보와 정확한 target LSN에서
승격한 후보를 구분한다. `pg_is_in_recovery()`가 true인 동안의 snapshot 조회 성공은 복원 성공이 아니다.
운영 provider에서는 현재 백업/외부 artifact와 같은 recovery point, 승격 후 재시작·자격 폐기·현재 authority를
별도로 검증해야 한다. 이 로컬 LSN을 운영 활성화 승인으로 재사용하지 않는다.

v0.100 systemd bundle은 운영자가 기록한 bundle SHA-256 없이 신뢰하거나 제거하지 않는다. unit/executable/config가
drift하면 새 process를 시작하거나 `remove-service-bundle`로 흔적을 숨기지 말고 새 staging bundle을 검토한다.
staging 제거는 daemon disable/stop이나 `/etc/systemd` 설치 제거가 아니며 DB, observation archive, 원장, Unknown
hold, 사용자 PVC/모델을 삭제하지 않는다. journal retention·disk-full과 backup/restore 책임이 확정되지 않은 환경은
그 항목을 수용 완료로 올리지 않는다.

v0.114 journal bundle의 `journald@gpu-platform.conf`는 컴파일 산출물이지 설치 영수증이 아니다. 합성 JSONL/ENOSPC
문서는 `real_host_journal_validated=false`이며 root ownership만으로 실제 관측이 되지 않는다. host 적용 전 namespace
daemon·persistent directory·disk quota/rotation 영향과 rollback을 검토하고, 실제 fault는 기존 filesystem과 분리된 승인
범위에서만 수행한다. journal 쓰기 실패로 service를 종료하거나 GPU 반환·회계·Unknown 해제를 수행하지 않는다.

v0.101 install root는 `recover-install-root` 전에 root owner/mode와 pending source bundle의 보존 여부를 확인한다.
event/release를 임의 편집하거나 active SHA를 SQL/파일 덮어쓰기로 바꾸지 않는다. recovery 뒤 status의 active 값은
systemd process 상태가 아니라 local receipt이므로 별도 승인된 service-manager reconcile과 health 확인이 필요하다.
active release는 제거하지 않으며 이전 release가 참조하는 config/executable drift가 있으면 rollback을 수용하지 않는다.

v0.102 account bundle도 source config/executable뿐 아니라 외부 DSN/key/token의 세대별 path/hash를 요구한다.
`accounts_resolved=false` artifact를 실제 account/credstore 설치 완료로 해석하지 않는다. 승인된 host apply 전에는
계정을 생성·변경하거나 `/etc/credstore`, `/etc/systemd`에 복사하지 않는다. 적용 뒤에는 각 process user가 자기
credential로만 preflight/start되고 다른 unit credential을 읽지 못하는지 확인한다. observation archive가 있으면
공유 storage owner·retention·backup/restore 책임이 확정되기 전 v2 우회 생성이나 archive 삭제를 하지 않는다.

v0.103 acceptance bundle은 실제 cluster 조작 계획이 아니라 지원/시험 입력의 불변 snapshot이다. 과거 environment
문서나 synthetic fixture hash를 `resolved`/`accepted`로 복사하지 않는다. 현재 담당자가 ENV-01..11과 P1/P2 gate의
의미를 검토한 파일만 pin한다. `declared_ready_for_acceptance_run=true`도 실행 승인이나 support 수용이 아니며,
실제 시험 직전에 node/장치/디스크/권한과 생성 자원·GPU-second·wall time·정리 책임을 다시 승인받는다.

v0.104 restore bundle은 복구를 수행하지 않고 오히려 process 시작을 계속 거절한다. DB dump와 immutable object,
observation archive, revocation/invocation journal, policy/runtime revision, signing-key reference 및 외부 current anchor를
독립 보존한 뒤 exact hash로 대조한다. anchor exact match도 자동 활성화가 아니며 더 최신 external generation은 과거 DB에
합성하거나 버리지 않는다. 새 `/tmp` fixture의 restore drill과 원장 재계산·현재 cluster/runtime 대조·운영 승인 receipt가
없으면 API/worker/issuer를 정상 시작하거나 Unknown quota/Credit/호출 slot을 해제하지 않는다.

CPU composition은 과거 scope당 bootstrap25개·GPU0을 사용했다. 이는 다음 observer/GPU 시험의 자원 예산이 아니다.
다음 계획에서 정확한 생성 수·CPU/memory/GPU·Pod 수·시간·network·storage를 다시 계산한다.
v0.120의 최신 CPU 여정에서는 첫 실패가 control TLS worker의 `database_url` KeyError였고 소유25/25를
정리했다. 수정 후 새 두 scope에서 실제 sum/squares·rank-1 장애가 통과했고 각각25/25 정리됐다.
`.local/workloads-v120/`은 private credential/key를 포함할 수 있어 Git에 추가하거나 전체 내용을 출력하지
않는다. 기존 CPU 승인 범위를 새로운 NRI host socket·GPU/노드 변경 또는 managed DB 설치 승인으로
해석하지 않는다.

- 새 namespace/scope ID·새 DB·새 source·새 credential, 현재 bundle hash를 사용한다.
- create 전에 uncertain intent를 저장한다. 생성 결과의 UID를 받은 뒤 소유 기록을 보존한다.
- create 응답 유실이면 그 상태를 기록하고 같은 이름 POST를 무조건 반복하지 않는다.
- cleanup은 저장된 소유 UID 조건으로 한다. prefix 전체 삭제·cluster-wide label delete를 기본으로 하지 않는다.
- 삭제 후 API404, executor 자격401, controller/webhook 기존 UID/config·노드 상태를 재확인한다.
- workload 실행 객체, controller 자식, bootstrap 자원, 데이터 PVC/PV를 구분한다.
- user 데이터/참조 Secret/PVC는 ownership 검증 없이 삭제하지 않는다.
- cleanup 실패는 시험 미완료 결과에 포함하고 경로/UID·현재 상태와 다음 조치를 남긴다.

## 8. 장애별 조치

| 증상 | 조사/조치 | 금지할 지름길 |
| --- | --- | --- |
| tests DB socket 권한 오류 | 새 fixture 경로·PG log·sandbox 범위 확인 | 기존 DB 시작, SQLite 대체 |
| Create 응답 유실 | issued journal·동일 scope/name/UID·manifest 조사 | 재생성 반복으로 중복 가능성 은폐 |
| engine 응답 유실 | invocation Unknown·slot·현재 backend, 독립 종료 조사 | timeout만으로 slot 삭제·요청 재전송 |
| node NotReady/단절 | current UID/boot·독립 runtime/fence·전체 열거, Unknown 유지 | Pod force-delete 후 Credit 반환 |
| third Pod generation | 전체 graph·runtime generation 조사 | len(graph) 조건만 완화 |
| source Gap/rollback | raw/head/epoch 비교·격리·조사 | observed_at를 시작/종료 시간으로 합성 |
| 권한 철회 | 새 요청 거절·기존 실행 내구 stop·결과 차단 | 과거 성공 replay를 권한 복구로 사용 |
| audit/ledger error | 같은 UoW rollback·로그/원인 분석 | DB trigger 제거·부분 금액 보정 |
| 디스크 I/O error | host 담당 유지보수·현재 자료와 작업 영향 정리 | 임의 fs repair/재부팅·데이터 삭제 |
| old backup 복원 | recovery mode·외부 epoch/head/fence·키 대조 | API/worker/issuer를 바로 정상 시작 |

독립 증거가 없으면 Unknown이 정답일 수 있다. 제품은 원장 정합성/자원 회수를 증명해야 하며,
운영자가 사용하기 불편하다는 이유로 Unknown을 Released로 바꾸는 SQL을 제공하지 않는다.

## 9. 아직 미확정인 환경 입력

- 운영 OIDC issuer/audience/client·실제 로그인 flow/CA.
- 운영 DB/TLS·backup 저장소·복구 책임과 목표.
- 노드 장기 사용/정비 계획, workstation1 filesystem 수리/재등록 여부.
- 사용자 LWS live allocation/fence/deadline/physical-release source의 private transport·credential·설치 방식/영향.
- 첫 팀 배포판의 최대 실행시간/동시 사용자·작업량·ETA/latency/복구 목표.
- 운영 저장소 access mode·내구성/장애 허용·원시 증거 보존 기간.

확인되지 않은 값은 ENV 항목으로 남긴다. 독립적인 코드/시험은 진행하고, 해당 값에 의존하는 실제 배포 gate만 미완료로 표시한다.
