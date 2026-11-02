# 같은 두 개발 노드의 원래 bootstrap·이미지 준비 child 수용

2026-11-02 · 기반 `9bf4c688` · v0.829 후속 / schema066.
[검증](../evidence/operating-native-bootstrap-acceptance-2026-11-02.json) ·
[직전 FIRST/source CAS](operating-native-first-source-cas.md).

## 이번에 완료한 실제 경로

사용자가 지정한 개발 전용 W1/Spark를 그대로 사용했다. 추가 GPU/H200/클러스터·상위 kubeconfig나
반복 승인을 요구하지 않았다. 완료 설치·FIRST 파일 준비·source CAS도 반복하지 않았다.

1. 같은933/45e866c0 prefix·source revision2에서 현재 FIRST/계정·kubelet·manager·CNI·인프라6·
   compute mount28씩을 확인하고 전체 template/packet2를 실제 설치 UID0에서 검증했다.
2. 기존 `OriginalInstallerTransport`/`OriginalInstallerStartup`으로 원래 프로세스·pipe를 유지했다.
   각 실제 executor의 SSAR22(허용8/거절14)/GET5, 현재 host/credential FD 및
   **실제 Python 이미지 준비 child**의 원래 이미지 검증·Ready를 수용했다.
3. 같은 caller/원래 연결에서 current 재검사→close→exit0·FD 종료/namespace 복원·자격 제거를
   확인했다. 임시 helper2/NetworkPolicy2를 원래 UID/RV 조건으로 정리·system quota 사용0이다.
4. 정리 뒤 별도 기존 RO helper에서 원래 actor 종료·Memory mount/자격0·빈 native root·
   기존 kubelet route·각 S1 operations0/초기 head를 독립 대조했다. 현재 source4/revision2·
   옛 자격401×4·옛 source247/새82파일·45artifact/933파일·원래92파일을 보존했다.

새 S1 header2와 route plan2는 **실제 host 쓰기**다. 각 prefix의
`state/journal/host/<attempt>`와 `state/journal/route-<attempt>`에 보존한다.
이미지 준비 child가 향후 frontend가 될 원래 프로세스이지만, 이번에는 member bind·native activation·
Go frontend·사용자 GPU 프로그램을 시작하지 않았다. NRI/raw/headACK·반환 심사/정산도 미수용이다.
빈 S1 이력/원래 CPU 종료·source 등록을 물리 fence/반환이나 옛 Unknown 해제 근거로 삼지 않는다.

## 구현한 종료 지연 복구

`FirstPilotDriver.close()`의 예약 전 분기에서 첫 노드 close 응답이 지연되면 기존 상위 재호출은
이미 시도한 close를 다시 호출해 거절됐다. 두 번째 노드까지 진행할 수 없는 결함이다.
원래 HEAD 구현을 메모리에서만 불러 새 CPU pipe 시험4개로 재현했다.

수정은 기존 port를 재사용한다. 원래 close가 pending이면 같은 버퍼의 응답만 관찰하고,
이미 검증된 close는 건너뛰며 아직 명령을 보내지 않은 노드에만 불변 intent 후 close를 보낸다.
호출은 명시적이며 자동 재시도/close 재전송·새 프로세스/FD 채택·현재 권한 캐시·환불은 없다.
EOF/독성 transport·다른 pending·PID/thread/port 변경은 거절한다. 두 응답이 수용되기 전
driver 전체 closed를 선언하지 않으며 terminal exit/자격 제거 관찰도 별도다.
예약 이후에는 기존 sequence의 실제 복원/종료 계약을 그대로 사용한다.

이 보정의 지연/유실 양성은 로컬 실제 CPU pipe에 TEST native 응답을 사용한 시험이다.
별도 클러스터 시험은 원래 startup/port의 정상 close2를 검증했으며 실제 응답 유실을 주입하지 않았다.

## 줄인 중복과 실제 영향

중지된 gateway와 과거 Draft를 요구하던 private 시험 조합을 그대로 실행하지 않았다.
공식 제품 API에서 원래 Unknown의 불변 spec/placement/status만 읽어 준비 선언을 조립했다.
이는 admission/current gateway의 양성이나 Unknown 상태 변경이 아니다.
실제 이미지 child가 수행하는 전체 OCI 검증은 유지하고 앞단의 동일 대용량 cache 재검사만 제거했다.
입력 pin 검사는 전체 이미지 검증으로 보고하지 않는다.

기존 승인 native14/hostPID/Unconfined·RO host root/RW platform-parent·고정 kubelet drop-in·
Memory stage256Mi·기존 NVIDIA RuntimeClass/한정 API 목적지를 사용했다. 계정 토큰600초와
기존 issuer의 operator JWT는 메모리/원래 Memory stage에만 전달·제거했다.
새 RBAC·상주 daemon/unit·driver/reset/재부팅/서비스 변경·사용자 GPU/회계 쓰기는 없다.
중앙 image933/3ab는 유지했고 host 설치933/45e payload도 바꾸지 않았다.

정리 뒤에는 root 소유 **빈0755 host mountpoint 디렉터리**가 두 개 남는다. 실제 Memory mount·
자격 잔존과 구분하고 정확 pin/빈 항목/mount 부재를 대조했다. live Memory stage0700 검사는 그대로다.
원래 S1/route 계획·private transport 메타데이터는 보존하며 과거 Ready로 새 owner를 구성하지 않는다.

초기 private wrapper의 잘못된/tmp 출력 위치·기존 이름에 대한 dry-run·JSON stat 배열 변환·
빈 mountpoint 부재/모드 가정·중첩 출력 상대 경로 오류는 실패 기록으로 보존했다.
native 시작 전 wrapper 보정은 같은4UID를 유지했고 추가 CREATE0·원래 FD 채택0이다.
중복 RO cache 조회는180초 timeout 뒤 잔존해 원래 PID/start/boot/ELF/argv를 pidfd로 대조하고
자기 조회1개에만 SIGTERM을 보냈다. native/GPU/kubelet/상주 서비스 신호0이다.
보정 전 실패를 실제 성공으로 소급하지 않았다.

## 시험·보존·다음

고정4762 source SHA에서 관련8전체파일 **370수집/370실행/370통과·신규9**다.
지연/부분 응답×두 노드 위치4, EOF×두 위치2, PID/thread/port 변경3을 추가했다.
기존 bootstrap/권한/source/이미지 child와 로컬 Go·Unix RPC/SCM 수명 시험을 함께 실행했다.
실패/오류/skip/중복/잔여 임시PG0·별도 collect-only370/실행0·Ruff check/format3·mypy1 통과다.
초기369통과/Go fixture 오류1은 사라진/tmp module 기본 경로에 따른 것이다. 기존 backup의
offline Go cache를 명시해 같은 전체 파일을 수용·skip/다운로드/guard 완화0이다.
원래 HEAD 재현4실패·초기369/이전455를 최종 통과 수에 더하지 않는다. 현재 프로젝트 전수0이다.

비공개 audit174참조 SHA `3080d812d9aa851c759b0519a823694c99e204522c8ccb0629b07f409b235f67`와
직전157참조·SQL001..066·uv.lock·원본11/동결45·보존35DB·`pilot_gateway_cpu.py`를 대조했다.
공식 GET4/4는 Unknown revision6/예약 활성·보류180/청구0·각 quota GPU예약2를 확인했다.
제품 API/scope-worker/DB/PVC·gateway0/catalog10부재/가드2도 유지한다.

**다음 필수 P1-O3/R2:** 같은 노드의 원래 native/인프라 prospective 제어 인계·실패/경쟁/재시작을
실제 activation/Go frontend/GPU/LWS/NRI/raw/archive/headACK/current·유실/재전송/재시작·독립
allocation/반환 심사·기존 비영 원자 usage/release/원장/Credit/claim·다중노드에 연결한다.
중앙 image도 같은45e payload에 일치시킨다. 완료 공급/설치/FIRST/source CAS/전체 입력을 반복하지
않지만, 이번 원래 준비 수명은 종료했으므로 다음 실제 수명을 과거 FD/Ready로 재구성하지 않는다.
이후 동일P2 공식 API/CLI/worker 여정→P3 장애/upgrade/backup·restore/RPO·RTO/runbook/고정RC전수다.
옛 Unknown 임의 해제·새 DB/physical 별칭·새 회계/선택 기능 확대0·첫 배포판 미완료다.
