# 현재 R2·부팅·source의 전체 실행 입력 연결 수용

2026-11-01 · 기반 `3afa27a2` · v0.829 후속 / schema066.
[검증](../evidence/operating-r2-template-acceptance-2026-11-01.json).

## 이번에 실제로 완료한 것

workstation1의 연결 복구 후 같은 개발 클러스터의 현재 인증·두 노드 Ready·UID/boot/helper·
R2 API와 중앙 user-worker replica0를 확인했다. 과거 준비 자료를 현재 실행 권한으로 재사용하지 않았다.
현재 R2의 같은 Draft `63059bb3`·프로젝트 `13be347a`·Ready scope `3a782eca`를 유지했다.

현재 Draft의 placement 목록이 비어 있었다. 기존 공식 gateway API/CLI로 현재 scope의
11개 의존 객체·노드/아키텍처·RuntimeClass·정책·gateway 신원을 결속한 profile `49d738b4`를
expected generation0으로 등록했다. 정확 등록 replay는 같은 generation1/같은 행이며 이력은1개다.
정상 API의 placement·멱등 기록·불변 이력·감사는 발생했다. DB 쓰기0이라고 표시하지 않는다.
일반 사용자의 운영자 placement 검사는 Forbidden으로 거절됐다.
현재 의존성 검사는 성공했지만 admission 권한·예약·실행 허가는 모두 false다.

## 현재 노드의 입력과 기존 구현 연결

기존 FIRST 입력 수집기·환경 수집기·자원/보안 정책 writer·compute mount writer·
root 소유 source 검사·전체 template compiler·원래 installer packet 검증을 재사용했다.
새 제품 코드·권위·회계기·source 등록을 추가하지 않았다.

| 항목 | workstation1 / TITAN RTX | spark-6bd6 / GB10 |
| --- | ---: | ---: |
| 현재 PID1/kubelet/FIRST 입력 | 확인 | 확인 |
| 현재 infrastructure 프로세스 | 3 | 3 |
| 기존 layout 디렉터리 pin | 29 | 29 |
| 현재 드라이버 기반 compute mount 입력 | 28 | 28 |
| 현재 source 입력 | allocation1 / operational-release1 | allocation1 / operational-release1 |
| 현재 부팅용 빈 bpffs mount ID | 5697 | 11325 |
| 설치된 UID0의 전체 template/packet 검사 | 통과 | 통과 |

infrastructure는 현재 device-plugin/DCGM의 Pod·DaemonSet UID/컨테이너 ID/image와
원래 system manager의 persistenced 신원·invocation을 확인했다. 같은 컨테이너에 여러 프로세스가
있으면 보호 장치 FD를 실제 보유한 프로세스가 정확히 하나인지 검사했다.
검사 프로세스의 원래 cgroup view를 들어갔다 복구하고 자기 FD를 닫았다.
이 결과는 다음 실행이 보유해야 할 원래 live FD를 직렬화·채택한 것이 아니다.

현재 kubelet configz/MemoryQoS metric·DNS·자원·보안·드라이버 ELF·장치 mapping과
원래 producer의 선택 환경/실행 파일 help를 대조했다. 임의 환경·자격 원문은 반환하지 않았다.
같은 image_store를 사용하며 새 대용량 cache 복제나 이미지 재설치를 하지 않았다.
기존 native key는 노드 안에서 owner/mode/inode/hash만 대조하고 원문을 반출하지 않았다.
archive의 최초 실제 이미지 준비·원래 child 보유는 다음 실행에서 수행해야 한다.

전체 operating-v4 template은 현재 R2 namespace·정책·scope·두 boot·새 source4·현재
infrastructure/compute·LWS/TLS에 연결했다. 실제 설치933/ceaac의 UID0 compiler와 원래 공개
operator 함수에서 template·이미지 선택 선언·동일 daemon 설정·source/layout/key·bootstrap
transport/startup 선언을 검사했다. 미래 Group/Pod/member selector는 만들지 않았다.
이는 순수 입력 검사다. 원래 installer/Go child·native daemon·GPU/LWS 실행은 아직 시작하지 않았다.

## 승인 범위·실제 호스트 변경과 정리

기존 명시 승인 hostPID·AppArmor Unconfined·CHROOT/PTRACE/ADMIN·host root RO/platform-parent RW
범위 안에서 기존 system namespace와 같은 cached toolkit digest를 사용했다.
노드별 임시 Pod1/deny-all NetworkPolicy1을 직렬 사용했다. SA token·외부 egress 없음,
기존 quota·RBAC·DB/PVC·서비스·driver 변경0이다.

기존 closed `runtime-link-mount/v3`로 이번 boot에 한정한 새 빈 bpffs1개와 두 디렉터리씩을
생성했다. W1은 `runtime-link-pins-boot-50813e25b22c40a5b9ec5e6c9d4fc38f`, Spark는
`runtime-link-pins-boot-82e960fd5a7d4b90b7c0092c48694858`이며 각각 `/original`을 보존했다.
노드의 `/var/lib/gpu-platform` 아래이며 부팅 전의 mount 영수증을 현재 것으로 채택하지 않았다.
각 install/check exit0·원래 영수증 일치 후 별도 기존 RO helper로 mount ID·inode·BPF_FS_MAGIC·
현재 PID1·빈 디렉터리를 확인했다. BPF map/program/link/pin은0개다.
원래 임시4UID만 조건 삭제·부재 확인했다. mount와 원문·source·과거 자료는 보존했다.
정리된 임시 객체는 재생성 가능한 시험 보조 객체이며 보존 source나 DB 자료를 삭제하지 않았다.

다음 실행에서 원래 child가 live FD를 보유해야 한다. 저장된 영수증·nonce·입력 hash는
물리 GPU 반환·fence·allocation·정산 권위가 아니다. 부팅이 바뀌면 현재 입력과 별도 mount가 필요하며
과거 mount/부분 출력을 자동 채택·unmount하거나 불명확한 실행을 재전송하지 않는다.

## 시험과 실패 기록

같은4,733파일 SHA에서 기존 관련15전체파일의 중복 없는 **584수집/584실행/584통과**다.
7파일123 + 2파일91 + 6파일370의 서로 겹치지 않는 세 실행이며 신규 TEST0,
실패/오류/skip/중복/잔여 임시PG0이다. 로컬 실제 pidfd/ELF와 합성 source/placement/부팅/재시작·
실패·경쟁 시험을 실제 클러스터 mount/template 검사와 구분한다.

첫6파일 시험은370수집/368실행/367통과/실패1/준비오류2였다. sandbox가 실제 root 소유 ELF를
uid65534로 보이게 해 원래 신원 검사가 거절했다. 기존 조건을 완화하거나 TEST를 제외하지 않고
실제 개발 호스트의 원래 소유권/namespace에서 같은6전체파일을 재실행해370통과했다.
Kubernetes/Docker 자격은 없는 새 `/tmp` 경로로 격리했다. 앞선 실패는 최종에 가산하지 않는다.

비공개 래퍼 오류도 보존했다. 환경 module main의 stdin 중복 소비·mount 독립 검사의 stdin 중복
소비는 각 읽기 전용 검사 안에서 거절됐고 추가 호스트 변경0이었다. infrastructure 준비의 불필요한 lifetime restartCount0 조건은
과거 재시작 이력을 지우지 않고 현재 컨테이너 ID/image/실행 상태/횟수의 전후 동일 검사로 보정했다.
placement 최종 assertion은 CLI 오류의 중첩 경로를 잘못 읽어 개별7명령 결과 저장 후 실패했다.
개별 결과와 현재 신원을 별도로 확인했으며 전체 래퍼 성공으로 바꾸지 않았다.
마지막 GET의 잘못된 인자3개 exit2도 보존했다. 기존 정상 명령과 대조한 최종4GET은4/4 성공이다.

최종 현재 placement 의존성 true·Draft1·quota 예약0·Credit held0를 확인했다.
실제 GPU 계산/reset·BPF 부착·사용자 LWS·원문/headACK 재전송·비영 정산은 이번에 수행하지 않았다.
제품/공개 script/TEST 변경0이므로 새 제품 mypy/Go 또는 현재 프로젝트 전수는 실행하지 않았다.
옛33,847은 `6ead2f77`의 전수 이력이며 이번584와 합산하지 않는다.

비공개 `operating-r2-template-20261101/audit.json`은175참조,
SHA `9d1f138c9ecd08a92ac06a027d7004b61a8fad74589f11938496f544a05d45a5`다.
직전 source audit64참조도 원래 SHA로 보존했다. 중앙933/3ab·node933/ceaac 재설치0·SQL001..066·
uv.lock·원본11/동결45 유지·보존35DB 시작/migrate0·Unknown 수동 해제0이다.

## 다음 필수 개발·시험

P1-O3/R2는 이번 전체 입력을 다시 조립하거나 source를 재등록하지 않는다. 실행 직전 현재
권한/승인/TTL/예산·source/node/boot·공간/합산 support capacity를 재검사하고 현재 observer 목적지와
용량을 같은 실행 범위에 연결한다. 기존 원래 installer/Go child/live FD를 한 부모에서 유지한
예약 전 이미지 준비→실제 사용자 GPU/LWS/NRI/raw/archive/headACK/current·응답 유실/재전송/
재시작을 검증한다. 저장된 입력은 live custody를 대체하지 않는다.

독립 allocation/운영 반환의 적격 증거를 같은 실행의 기존 중앙 심사·비영 원자 usage/release·
원장·Credit·claim CAS·다중노드 결과/진척·ETA/중지·drain에 연결한다.
이후 동일P2 공식 설치/사용자 여정→P3 활성 세대 반복 복구·장애/backup·restore·RPO/RTO/
운영 runbook·고정RC전수다. 선택 UI·새 회계기·과거 Unknown 강제 해제를 추가하지 않는다.
첫 팀 사용 배포판은 아직 미완료다.
