# 수정940 실행 패키지의 실제 설치·source7·중앙 정렬

2026-11-03 KST · 기반 `5511fc1b` · v0.829 후속 / schema066 · P1-O3/R2.
[직전 구현](transient-table-provenance.md) · [검증](../evidence/runtime-observation-deployment-2026-11-03.json).

## 완료한 실제 범위

직전 원래 owner의 metadata 사전 검사를 반복하지 않고 그때 검증한 전체 변경을
실제 설치본으로 공급했다. 제품·TEST 소스 변경0이며 이전 통과 수를 이번에 더하지 않는다.
개발 전용 W1/Spark의 기존 승인 안에서 진행했다. routine 재승인·새 RBAC·드라이버/
reset·재부팅·별도 GPU·새 회계기·Unknown 우회는 없다.

| 대상 | 이전 | 이번 실제 상태 |
| --- | --- | --- |
| W1 / Spark 패키지 | 933 / `2611b96e14fc` | 새 전용 경로940 / `3a107d6a0ea7` |
| allocation/operating source 네 ID | revision6 | 같은 ID CAS6→7·새 epoch/key/build 결속 |
| 원래 Secret/네 Deployment | `2611b96e14fc` | 같은940 payload·Ready3/사용자 worker0 |

전체 payload SHA256은 `3a107d6a0ea726a6459ad3ca8bb44579beba80eb248276fb80a84e86f85e1180`다.
933 대비 변경11(신규7/기존 변경4)·불변929·제거0이다. 부분 메모리 패치가 아닌 새 prefix
`/var/lib/gpu-platform/runtime-pilot-3a107d6a0ea726a6459ad3ca8bb44579`의 완전 설치다.

고정 offline 입력으로 제품7 wheel·의존31 wheel을 공급했다. 공개 containerd/v2@v2.2.3
원본1,409개를 대조하고 별도 복사본에서 양 아키텍처 native 세 바이너리씩 빌드했다.
원본 cache는 수정하지 않았다. V6는 각45자료/940파일·전체 바이트/mode 대조다.
추가 계획량은 amd64 520,383,278바이트·arm64 511,763,059바이트이며 공개9자료는
backup 볼륨에 보존했다. 첫 공개 디렉터리 basename만 이전 짧은 digest였으므로 전체
바이트/소유권 확인 후 `RENAME_NOREPLACE`로 이 증분의 새 디렉터리만 바로잡았다.
최초 기록은 보존했고 기존 출력 덮어쓰기·설치 재전송·클러스터 효과는 없다.

매 단계 원래 node UID/boot/helper·namespace/권한·제품 상태를 재검사했다. 두 노드를
직렬 단회 설치하고 별도 helper에서 각45자료/940파일·옛933파일·기존 manifest40/55개·
source328/329파일을 읽기 전용 대조했다. 새 설치는 daemon/GPU/BPF를 시작하지 않는다.
각 노드의 공식 FIRST layout29·빈 native root·호스트 보관 native journal seed2·CNI
공개6자료·도구8개도 준비/독립 대조했다. CNI 자격은 원래 경로/해시만 결속하며
복사·출력하지 않았다.

현재 source6의 원래 네 ID·빈 세션·retained/ACK0 확인 후 기존 v2 material CLI로
CAS6→7·정확 replay·FIRST를 수행했다. 공식 CLI16회 exit0·옛401×4·현재 등록 본문/
epoch/key/build·호스트 원본·READ ONLY DB 본문을 독립 대조했다. 옛657파일과 새82파일을
보존했다. 등록/FIRST/빈 ACK는 allocation/fence/물리 반환 권위가 아니며 과거 Gap/
Unknown을 소급 증명하지 않는다.

## 중앙 갱신과 보존

같은7 wheel의 `--network=none` 빌드·공식 이미지 검사(940파일/54모듈/27 entry point/
recovery help3/pip check)를 완료했다. 원래 base14 layer·기존 로컬 tag137개를 보존했다.
image config ID는 `sha256:9522f29a107c2db3a77b2a9506be0fac3b6267929c54371e06c903b75c978f27`이며
registry manifest digest와 구분한다. 승인된 고정 TLS18766 전송/import·ref/content
검증·실제 CPU smoke exit0/restart0/정확 image·marker를 수용했다.

원래 설치 이력의 Secret/네 Deployment UID·현재 RV를 확인한 공식 CAS는 replace5,
같은 명령 replay는 replace0이다. 별도 프로세스가 desired spec·image·Ready3/사용자
worker0을 대조했다. 원래 Deployment UID를 유지한 정상 rollout 뒤 새 API는
`gpu-platform-api-75d4d98cf8-5wpzm`(UID `775ce060-7ba2-4fb2-b5a4-a040cff60c50`)이다.
후속 current/author 입력은 과거 API Pod pin을 채택하지 않는다. 원래 API Deployment,
DB Pod/PVC·Secret의 다른 입력·source ID·권한/가드는 유지했다. 별도 READ ONLY 접속으로
`gp_api`·TLS `verify-full`을 확인했고 migrate/DB 수동 편집은 없다.

설치4/FIRST4/source4/import·smoke5, 총17개 임시 원래 UID 자원을 조건부 정리했다.
system quota0·기존 gateway0/가드2·이름 지정 GET 권한4를 확인했다. 공식 GET4는
Unknown/보류180/청구0/GPU예약2를 그대로 보고한다. 원문92파일·과거 닫힌 owner의
S1/process/unit/cgroup/route/빈 native root/Memory0·로그8개 inode/bytes/SHA도 별도
helper에서 이전 원문과 동일함을 확인했다. API404/Pod 종료를 물리 반환으로 삼지 않는다.

## 시험과 종료 조건

새 wheel-only 설치 환경의 관련38전체파일1,711개 + source material5전체파일333개,
중복 없는 **2,044수집/2,044실행/2,044통과**다. 제품2,036/운영자8·새 TEST0이며
각 별도 collect의 실행0/동일 ID와 실제 JUnit case를 대조했다. source bridge 없이
설치940파일·시험43파일의 전후 SHA를 확인했다. 실패/오류/skip/중복/잔여PG0이며
각 실행 경고는 기존 deprecation2종이다. 새 /tmp PostgreSQL fixture만 사용했다.
현재 프로젝트 전수 수집/실행0이며 FIRST122는1,711의 부분집합으로 다시 더하지 않는다.

이전 private172참조와 그 이전333참조 검사를 재검증했다(중복 포함 검사 수이며
고유 개수의 합계가 아니다). 기준 tracked4,843·SQL001..066·uv.lock·원본11 hash·
동결45·보존35DB 비기동·과거 서명 원문을 유지했다. 이번 private audit은406참조다.
비밀·관측 원문·키·개인 orchestration은 커밋하지 않는다.

이번은 새 설치/FIRST/source7/중앙 정렬 수용이다. **새940의 원래 native 제어·root
boundary 장착·현재 사용자 GPU/LWS·독립 allocation/fence/반환·비영 정산은 아직 미수용**이다.
직전 메모리940 metadata 통과는 과거 별도 증거다. 첫 팀 사용 배포판은 미완료다.

다음 필수 **P1-O3/R2**는 이 설치/source7/새 API의 현재 author·bootstrap/native 입력을
같은 원래 실행 수명에 인계하는 것이다. 만료 plan/과거 Ready·PID/FD를 채택하지 않고
현재 사용자 binding/권한·정상 quota/예산·원래 독립 제어의 실패/경쟁/재시작을 검증한다.
끝난 설치/FIRST/source 회전/중앙 정렬·단독 metadata 검사를 독립 gate로 반복하지 않는다.
이어 같은 개발 GPU의 실제 LWS/NRI/raw/archive/headACK/유실·재전송·독립 심사와 기존
중앙 usage/release·원장/Credit 비영 정산·다중노드→동일P2 공식 API/CLI/worker 여정→
P3 배포/장애/복구/고정RC·최종 전수로 진행한다. 선택 UI/부가 기능으로 범위를 늘리지 않는다.
