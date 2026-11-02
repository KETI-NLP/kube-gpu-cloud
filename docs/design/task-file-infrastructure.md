# 실제 인프라·RKE2 FD 관측 수용과 남은 연결 결함

2026-11-02 · 기반 `5028bb68` · v0.829 후속 / schema066.
[구현 기준](task-file-census.md) · [검증](../evidence/task-file-infrastructure-2026-11-02.json).

## 실제로 확인한 범위

같은 승인 개발 W1/Spark의 원래 boot/helper UID·현재 계정과 exec 권한을 전후 대조했다.
제품4모듈을 같은 helper의 자기 메모리에서 실행하고 원래 선언의 DCGM/device-plugin/
persistenced 각3개, 총6개 프로세스의 보유 pidfd로 task/file 관측을 각1회 수행했다.
여섯 관측 모두 수용·노드별 task alias45개·자기 FD 집합 복구를 확인했다.
반복/새 PID 채택·프로세스 정지·새 인프라 허용은 없다.

W1의 이전 실제 FD 실패 PID1708도 별도 단회 검증했다. 현재 root/RKE2 unit cgroup·
실제 kernel boot/namespace/executable 신원을 읽고 `KernelProcessHandle`을 보유한 채
원래 신원을 반복 대조했다. 새 reader는49 TID·FD alias33,614개를 완전히 읽고
보호 character-device 행0·자기 FD 집합 복구를 확인했다. 시간3,558ms는 원래 executable
신원 검사·BTF·관측 비용을 함께 포함하며 순수 커널 수집 시간은 아니다.
그 PID를 허용 인프라에 등록하거나 GPU/physical absence 권한으로 취급하지 않았다.

총7회 수용·task alias139개·program14/익명 link14/iterator28·map/pin/상시 hook0이다.
file callback 동안 원래 참조가 잠시 보유될 수 있다는 영향을 기존 root helper/BPF 관측 승인과
대조해 진행했다. GPU FD 복제/ioctl/계산/reset·서비스/host파일/노드/RBAC/DB 변경0이다.
원래 own FD는 정리했으며 새 설치/source 회전/중앙 rollout은 하지 않았다.

## 해결됐다고 할 수 없는 부분

현재 제품 admission의 새 reader는 **이미 선언된 인프라3개에만** 연결돼 있다.
RKE2는 허용 인프라 밖이므로 여전히 기존 `/proc` FD reader를 사용한다.
따라서 실제 RKE2 단독 관측 성공을 전체 admission 결함 수정으로 확대하지 않는다.
관측 대상과 GPU 사용 허용 대상을 분리해 연결해야 하며 RKE2/root whitelist 추가는 해법이 아니다.

관측 앞뒤에 기존 전체 host inventory를 각1회·총6회 호출했다.
Spark의 두 cut은2,874항목으로 동일했다. W1 첫 호출은 PID task-directory 열거 단계에서
거절, 뒤 cut만2,957항목으로 완료했다. RKE2 별도 관측의 W1 두 cut은 각각 같은 열거 단계와
마지막 `/proc` PID 집합 대조에서 거절했다. 총3완료/3거절이며 재시도하지 않았다.
사라진/새 PID의 종류나 종료 이유는 이 닫힌 실패 위치만으로 확정할 수 없다.
이 값은 인프라 관측 앞뒤 membership cut일 뿐 다른 모든 task의 FD/VMA를 검사한 결과는 아니다.

원래 owner/lease의 전체 pre-grant·native 인계·GPU/LWS·독립 allocation/fence/반환·기존
비영 정산 수용은 이번에도0이다. 보호 행0·FD 종료나 Spark inventory 일치를 물리 반환으로
해석하지 않는다. strict end·현재 권한·기존 중앙 usage/release/원장/Credit 경로는 변경하지 않았다.

## 검증 기록과 다음 필수 구현

제품/공개 script/TEST 변경0·이번 pytest 수집/실행/통과0·Ruff/mypy 재실행0이다.
직전1,159 통과의30 source SHA가 그대로임을 확인했지만 이번 시험 수로 더하지 않는다.
기반4,817파일·직전 audit29참조와 이번 실제 audit21참조를 검증했다.
공식GET4/source6/옛401×4·원문92·Unknown6/보류180/청구0/GPU예약2·원래 API/DB/PVC/
Ready3/user-worker0/가드를 재확인했다. 실제 설치933/2611·SQL001..066/lock·원본11/
동결45/보존35DB 보존·현재 프로젝트 전체 수집/전수0·첫 배포판 미완료다.

**다음 P1-O3/R2는 두 연결을 함께 보정한다.** 일반 호스트 프로세스의 원래 metadata-only
핸들에도 커널 FD reader를 연결하되 사용 허용은 기존 creator/member/명시 인프라 심사로만
결정한다. 전체 task membership 경쟁은 긍정적인 원래 신원/완전 coverage로 처리하고
누락 무시·반복해서 통과하기·RKE2 중지/허용 목록·Unknown 우회로 해소하지 않는다.
실패/경쟁/재시작 시험과 원래 owner의 실제 전체 FD/VMA/current 검증·필요한 고정 전체
공급/적용·native 인계를 묶는다. 현재 한정 연결을 그대로 재배포해 같은 실패를 반복하지 않는다.
이어 실제 독립 반환·적격 GPU/LWS/관측/기존 비영 정산·다중노드→동일P2/P3/RC다.
