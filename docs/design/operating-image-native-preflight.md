# 원래 파일 메타데이터와 전체 저장량 사전검사 — v0.829 후속

2026-10-31 · 기준 `46658cf0` · schema066 · [검증](../evidence/operating-image-native-preflight-2026-10-31.json).

기존 CNI3cap은 namespace/network 검증용이었다. 실제 이미지의 다른 UID/GID 파일을 보존하는 native 복사까지 증명한 것은 아니었다.
이번에는 필요한 실행 프로필을 명시적으로 분리하고, 큰 파일을 쓰기 전에 원래 메타데이터·전체 batch 용량·실행 ELF를 검사하도록 구현했다.
GPU 드라이버 교체나 더 높은 kubeconfig로 해결하는 작업이 아니다. 중앙 usage/release·원장·Credit 경로 변경은0이다.

## 구현 계약

기존 `metadata-only-v1`/`rootful-cni-v1`은 유지한다. 새 `rootful-native-images-v1`은 기존 SYS_ADMIN/NET_ADMIN/NET_RAW에
CHOWN/DAC_OVERRIDE/FOWNER/FSETID만 더한 **7cap**을 E/P/B에 한정하며 Inh/Amb0·NNP1·원래 PIDFD/current/개별 CNI 경로 검사를 유지한다.
임의 mask나 SETFCAP을 허용하지 않는다. 새 trusted native frame은 이 프로필을 선택하고 원래 GPU admission 조건과 합친 **14cap parent**를 재검사한다.
종전13cap parent와의 차이는 FSETID 하나다. daemon7과 GPU broker14를 혼동하지 않는다. 프로필은 설치 입력이며 tenant/CRI 요청의 선택지가 아니다.
원래 입력/header/journal의 같은 프로필 결속·CAS·Known 이력과 이전/새 프로필의 Owned 종료·재시작 복구를 함께 검증했다.
종료/readonly 복구에 새 launch 권한을 요구하거나 과거 실행 owner를 다시 채택하지 않는다.

`runtime_image_prepare.metadata_requirements`는 같은 full verifier의 UID/GID/mode/xattr에서 필요한 bit를 유도한다.
own UID/GID만 필요한 일반 로컬 입력에 root를 강요하지 않는다. 다른 UID의 chown 뒤 chmod/utime·현재 read, 다른 group의 SGID와 파일 capability 등을 구분한다.
부족한 E/P/B는 rootfs 작성 전에 거절한다. UID/GID remap·set-ID/xattr 제거는 하지 않는다. SETFCAP 등이 필요한 입력은7cap을 성공 증거로 사용하지 않는다.
이는 필요한 접근 사전검사일 뿐 LSM/파일시스템의 모든 동작이나 allocation/fence 허가를 대신하지 않는다. 실제 full rootfs 검증은 그대로다.

캐시는 원래 OCI를 batch 전체에서 한 번씩 검증하고 **내부에서만** 그 결과를 작성기에 전달한다. 외부 serialized plan/positive callback은 받지 않는다.
같은 archive FD/최종 이름/current pin·실제 전체 rootfs 검증을 유지하며 예산을 넘는 batch와 잘못된 ELF는 큰 staging 작성 전에 거절한다.

`cache_storage_preflight`는 각 이미지의 base+active 복사, 새로 쓸 archive, directory/symlink/xattr allowance, 추가 설치물과 여유 byte/inode를 합산한다.
`storage_policy`는 active_copies·archive_copies_to_write·additional_bytes/inodes·headroom_bytes/inodes의 닫힌 입력이다.
기본은 이미지당 active1, 이미 존재하는 archive 추가0, 최소16MiB/1024inode 여유다. 정책은 workload quota/Credit이 아니다.
각 작성 전과 batch 작성 후 남은 총량을 다시 검사한다. 작성된 base는 현재 free에 이미 반영되므로 이중 청구하지 않는다.
공간 감소/ENOSPC 시 partial을 보존하고 cache commit/승인을 하지 않는다. metadata allowance는 물리 사용량의 절대 상한이나 공간 예약이 아니다.

## 검증과 실제 영향

관련36전체파일 **1,624수집/1,624실행/1,624통과(신규190)**·고정4,607 SHA다.
새930/cbf579f8 offline7wheel/31 runtime 의존성(+고정 TEST packaging)에서도 같은1,624를 재검증·제품 Python source bridge0·두 실행 합산0이다.
Go race297/297·daemonport 일반137/137·양 아키텍처 paired ELF 각3개를 재검증했다. 전체 **33,209는 수집만/전수0**, 기존33,019 ID 유지다.
Ruff/format12·mypy8·C fixture Werror·diff 통과·실패/오류/skip0·경고2·잔여 TMP PG pidfile0이다.
로컬 user/net namespace에서 새7cap 실제 ELF/current/32경쟁/정확한 자기 종료를 검증했고, file metadata·batch 예산·공간 감소·거절 전 무쓰기·재시작/복구를 시험했다.

실제 양 노드는 기존 helper UID/boot/설치 manifest를 전후 대조했다. 자기 child의 기존 권한을7개로 줄이고 **익명 RAM inode 하나**에 원래 제품 메타데이터 함수를 실행했다.
UID42/GID43·mode02640(SGID)·user xattr·mtime ns와 재읽기를 보존했다. host 파일/설정·RBAC·GPU/DB·서비스·source epoch는 바꾸지 않았다.
이는 실제 커널 메타데이터 동작이며 전체 vendor native clone·새 daemon 설치·GPU/LWS/정산 수용은 아니다.

pause 원문 반출 요청은 자동 안전 검토에서 거절되어 실행/재시도하지 않았다. 필요한 값은 노드 안의 기존 full verifier에서 **숫자 집계만** 받았다.
집계 코드의 proxy414는 보존하고 기존 bounded stdin 전달로 같은 조회를 완료했다. 원래 digest 반환을 바꾸거나 원문을 반출하지 않았다.
새 capsule의 pause 입력은 노드에서 가져온 것이 아니라 **기존 개발 호스트의 hash-pinned 공개 입력**이며, 실제 알려진 digest/tree와 같음을 확인했다.

실제 vendor2는 새 설치 verifier로 full OCI/최종 origin/mtime·같은 manifest/config/tree를 재검증했다. GPU base+active, pause base+active,
AMD 전송 예정 archive1/ARM 기존 archive0, 추가1GiB와 여유512MiB를 포함한 계산은 다음과 같다.

| 노드 | 계획 byte / inode | 관측 available byte | 구분 |
| --- | --- | --- | --- |
| workstation1 | 52,190,150,656 / 549,265 | 56,326,823,936 | 실제 쓰기·공간 예약 아님 |
| spark-6bd6 | 41,168,470,016 / 546,322 | 3,644,062,740,480 | 기존 archive를 다시 더하지 않음 |

새 표준 offline v6 capsule2개는 각45입력+manifest·전체 bytes/mode/payload를 독립 staging으로 검증했다.
retained TAR+추출 입력+설치 wheel 비압축 byte+entry allowance+128MiB 환경 여유의 별도 계산은 AMD519,872,457/ARM511,229,710바이트로1GiB 추가 예산 이내다.
새 prefix는 `/var/lib/gpu-platform/runtime-pilot-cbf579f8ba4fe8bfe5d614d05907b328`이며 아직 **host 설치 전**이다. byte 계산을 물리 FS 상한으로 표시하지 않는다.
private audit163참조·직전211 SHA·SQL001..066/uv.lock/원본11/동결45를 대조·보존했다. 보존35DB 미접촉·기존 host18c/중앙41b8353f/gateway fa36542f/단일 worker/Ready 유지다.

## 다음 필수 P1-O3/R2

완료한7cap/메타데이터/총량 구현을 다시 설계하지 않는다. 이번 capsule·원래 GPU 이미지의 필요한 공급과 현재 환경/승인 범위 대조로 실제 cache seed를 연결한다.
실제 effect 직전 available·UID/boot·원래 현재 권한/만료를 재검사하고, reserve 전 준비와60초 실행, 완전 operating-v4 template/제한 executor GET·원래 live FD·사전policy/pin/NRI/현재 Group을 잇는다.
같은 실제GPU/LWS/TLS·raw/archive/headACK/current/유실·재전송·재시작→기존 독립심사/원자 usage·원장·Credit 정산/정산후claim·지원다중노드→동일P2/P3/RC·최종 고정 전수 순서다.
cache 준비·RAM 시험·파일 해시를 physical backing/fence나 source head/ACK로 올리지 않는다. 실제 종단과 첫 배포판은 미완료다.
