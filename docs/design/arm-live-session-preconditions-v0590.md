# v0.590 — ARM 실제 session 경로의 두 차단 조건 보정

기준 `d9c62c1` / schema062. [검증](../evidence/arm-live-session-preconditions-v0590-2026-10-12.json). v588에 공급한 ARM image를 재사용했다. 이번은 실제 NRI/GPU/정산 수용이 아니라 관측기를 기동하기 위한 필수 현재성·host 부모 경로 보정이다. 이미 완료한 이미지 공급/타입 보정을 반복하지 않았다.

## 실제 원인과 계약 보정

현재 같은 pilot/ARM target v3의 TLS GET에서 live-session lifecycle은 `amd64` 고정 조건으로 거절했다. import 경로만 v3를 지원하고 live 경로가 빠져 있었다. 기존 `target_architecture`를 재사용해 v3의 명시 amd64/arm64를 검사하고 snapshot에 architecture를 결합했다. v2의 AMD-only와 snapshot bytes는 그대로다. UID/boot/runtime/Ready/pressure·두 current GET·현재 subject/권한·journal/CAS·멱등·정리 경계를 낮추지 않았다. 보정 뒤 같은 CA/target/boot의 실제 GET8/두 동일 snapshot을 수용했다. `mutation_authorized=false`이며 새로운 생성/lease 권한은 아니다.

다음 공식 host-impact probe는 ARM `/var/lib/gpu-platform/boundary-observer` stat에서 실패했다. 별도 원래 NVIDIA helper의 lstat가 **부모 `/var/lib/gpu-platform`는 정상·관측 부모만 없음**을 확인했다. 이 실패를 노드 중단/GPU/자격 실패로 해석하거나 경로를 자동 채택하지 않았다.

새 `scripts/prepare_nri_s1_journal_root.py`는 승인된 trusted 설치 utility다. exact 부모의 사전 device/inode/UID/GID/mode와 현재 boot를 검사하고, 고정 leaf를 mkdir exclusive0700→같은 child FD/mode0755→child/parent fsync→전후 parent/boot 검사로 만든다. 기존·부분 leaf/경쟁 패자는 거절하며 실패 후 생성한 bytes를 삭제/repair/재채택하지 않는다. CLI는 root/고정 경로/닫힌 bounded JSON만 허용하고 네트워크·자격·socket·source·native/fence/회계를 다루지 않는다. 기존 `opened`/strict JSON을 재사용하며 새 상태 권위나 journal은 없다.

## 승인 대조와 실제 host 영향

같은 ARM spark-6bd6 UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`/boot `9758d236-4d56-4166-a689-39c9b4e8f1f4`, 기존 격리 system namespace/UID·Rancher subject `user-25cp2`와 **이미 승인된 exact RW `/var/lib/gpu-platform`** 범위를 대조했다. 새 대상·민감 자격 목적지·RBAC는 없다.

이미 반입한 observer imagev588/config5187을 재빌드하지 않고 CPU Pod1/deny-all policy1을 dry-run·현재 권한/UID 확인 뒤 생성했다. Pod는 UID0/dropALL/Unconfined·read-only root filesystem·hostPID/hostNetwork/자동 token/GPU request0이고 RW mount는 정확한 platform 부모 하나다. 승인된 host envelope보다 capability를 추가하지 않았으며 자격을 Pod에 넣지 않았다. 현재 script SHA와 독립 부모 pin을 프로그램에 결합했다.

원래 Pod UID `9fc2ca23-e031-406b-8694-697bc9831280`는 imageID/exit0/restart0·생성 marker를 수용했다. 생성된 root는 device66306/inode13895983/root:root0755다. 임시 Pod/정책은 원래 UID/RV로 조건부 정리하고 실제 부재를 확인했다. **host 디렉터리는 보존**한다. 재생성/재반입/retag0이다.

독립 host-impact stat3/전후 subject/권한/target는 같은 새 root와 원래 socket device28/inode40531/root:root0755·parent0700을 확인했다. socket connect/lease/chown·NRI observer/source 준비·native daemon/kubelet·GPU·DB 변경0이다. host-impact의 `host_mutation_performed=false`는 그 **읽기 probe**에만 적용한다. 전체 증분에는 journal-parent mkdir1이 실제로 있었다.

같은 제품4/Deployment·Pod UID/Secret/PVC/DB·Ready13·native source8 revision2/current/원래595파일 SHA와 중앙 observation/session/fact/group/usage/ledger0을 전후 대조했다. package/기존 native/source/key/epoch·회계 경로 변경0이다. 기존 원문·두 pilot·Unknown 강제 해제0이며 이전 evidence/private 원문을 보존했다.

## 실패·최종 시험·보존

실제 parent 생성은 exit0였지만 이후 private wrapper가 이미 JSON으로 해석한 GET 로그를 다시 json.loads해 TypeError로 끝났다. 원래 terminal/UID를 유지하고 GET-only 별도 조회로 marker를 검증했다. CREATE 재발행0이다. 첫 host probe 실패, TEST가 import cleanup 필드를 live snapshot에서 기대한 실패2, 첫 관련 실행의 sandbox UNIX socket bind 거절7/새 /tmp PG 시작 오류1을 보존했다. guard/시험 축소·skip으로 통과시키지 않았다.

최종 안정 source1546의 관련9파일 **215 수집/실행/통과**·신규24·failure/error/skip0·경고2다. 정확한 JUnit 시간은 검증 자료에 기록했다. case 대응은 **214 literal ID exact + 기존 import-time epoch UUID4 parameter1**이며 전체 literal exact라고 보고하지 않는다. 전체587파일 **16,971 수집만/전수 실행0**이다. 예비32/실패2·34·12·207/실패7/오류1은 합산하지 않는다. 해당 socket/PG fixture 권한으로 같은 최종 cohort를 새 /tmp에서 실행했고 PG 잔존0·35DB 접촉0이다. 정적 검사 결과는 연결된 검증을 따른다.

기존 source1544 중 script/TEST2 외·새 script/TEST2·SQL001..062/uv.lock63·원본11/frozen45/native70·서명 이력·직전58증거/private11,753을 보존했다. 실제 API/worker/native host는 source25ea357/image586, ARM observer는 image588이며 개발590으로 다시 표시하지 않는다.

## 다음 필수 개발·시험

**P1-O1/O2/O3:** 같은 v580/Ready13/API586/a762/native source8r2·이미 공급한 ARM image·이번 existing journal parent/actual v3 host-impact를 재사용한다. 다시 mkdir/rebuild/source 회전을 하지 않는다. 예약 전 original live custody·현재 권한/배치/원복 경로→같은 설치 actual admission/Submitted scheduled member→prospective source stage/register/publisher/observer Ready를 **first runtime Create/Start 전에** 연결한다. 이후 실제 GPU/raw/headACK·응답 유실/재전송/재시작/current·독립 반환/기존 비영 정산/다중 노드→same P2/P3/RC/전수 실행이다. 과거 backfill·Unknown 강제 해제·선택 확대·같은 승인 재질의0·첫 배포판 미완료다.
