# 실제 첫 실행 입력 연결·TLS 목적지 사전검사

기준 `e102f5e2` / schema066. [검증](../evidence/operating-actual-first-inputs-2026-10-31.json).
이번 수용은 **실제 설치본의 독립 입력/정책 검사와 Spark의 설치 기반 복구**다.
실제 native 시작·GPU 실행/반환·LWS/TLS 사용자 응답·중앙 정산이나 첫 배포판 완료는 아니다.

## 연결한 실제 입력

같은 개발 클러스터의 workstation1/amd64와 Spark/arm64에 이미 설치한933/ceaac를 재사용했다.
같은 사용자 TLS Draft/revision1·placement generation2를 API/설치 CLI로 읽고,
실제 이미지 archive·기존 image-store root/pin·독립 compute mount28·LWS/member/TLS/Pod recipe·
기존 allocation/operational-release source/session·FIRST layout/key 경로를 연결했다.
새 Group/Pod/member UID를 꾸며 넣거나 합성 fixture를 실제 입력으로 사용하지 않았다.
pre-CID host attempt ID는 미래 Group/attempt의 대용이 아니다.

실제 device-plugin의 원래 프로세스 신원/인자·선택된 환경과 같은 실행파일의 `--help`를 대조했다.
세 기능 플래그는 환경변수 부재를 false로 추정하지 않고 실제 기본 true와 override 부재를 확인했다.
이는 CDI 주입·GPU 할당 권한이나 추가 RDMA 장치/mount 허용이 아니다.

양 노드의 실제933 설치 Python/UID0에서 원래 `prepare_template`, asset/source composition,
bootstrap declaration/`_startup_inputs`와 최종 TLS 사전검사 함수를 검증했다.
현재 PID1/kubelet·고정 route metadata·원래 bpffs directory·빈 native root도 대조했다.
source의 **설정·소유 UID·session 불변 연결** 검사이며, source writer 재개/중앙 현재 권한/실행 허가를
이미 얻었다는 뜻은 아니다. native executor TokenRequest·credential stage·원래 installer child 시작은0이다.
API/CLI 읽기용 단기 OIDC 자격만 메모리/자기 tmpfs에서 사용·정리했고 비밀은 출력/커밋하지 않았다.

## 구현한 조기 거절

실제 입력 연결 중 `bootstrap_connect_address`에 Rancher hostname을 넣은 private wrapper 오류를
기존 `PilotTLSConfig`가 거절했다. native 시작 전에 순수 검사에서 잡았으며 원래 실패 입력은 보존했다.
독립 DNS 읽기에서 현재 literal10.1.92.12를 확인해 아직 전송하지 않은 입력만 보정했다.
server/SNI/CA·대상·source·같은 host attempt는 변경하지 않았다.

`runtime_original_native_frame.first_bootstrap_transport_inputs`는 기존 transport 정책을 재사용한다.
원래 `packet` 작성 전과 `_main`의 **private 파일 쓰기 전**에 hostname·잘못된 IP·None/다른형·
잘못된 stage/target을 거절한다. hostname 자동 해석·fallback·자격 발견·네트워크/파일 IO는 없다.
기존 image→config 거절 순서를 보존하고, TLS 검사도 모든 private 쓰기/host 효과보다 앞에 둔다.
중앙 usage/release·원장·Credit·CAS/멱등성/불변 이력/원자 감사 경로는 변경하지 않았다.

## 실제 mount와 복구 경계

Spark 현재 boot `1c87abbf-9d3a-4f78-b1d1-1a8e79b0b525`에서 전용 목적지는 없었고,
과거 v0415/이전 boot 경로에는 원래 ext4 디렉터리만 남아 있었다. 옛 receipt를 현재 boot에 채택하지 않았다.
기존 승인 hostPID·Unconfined·CHROOT/PTRACE/ADMIN·RO host root/RW platform-parent 범위의
별도 임시 Pod/deny-all 정책으로 공식 v3 설치를 **1회** 수행했다.

```text
/var/lib/gpu-platform/runtime-link-pins-boot-1c87abbf9d3a4f78b1d11a8e79b0b525/original
mount ID8389 / device1048716 / private inode52339964 / root0700
```

install/check exit0·원래 같은 receipt를 확인하고 임시2UID만 조건부 정리했다.
그 뒤 원래 RO helper에서 host namespace의 같은 mount/FS/private inode를 독립 검증했다.
새 host 디렉터리2/mount1 외 source/key/epoch·GPU/BPF 객체·서비스·RBAC·quota 설정·DB 변경은0이다.
이 mount는 boot 간 디스크 내구성이 아니다. 같은 boot에서 재설치/부분 출력 채택/자동 unmount를 하지 않는다.

workstation1은 기존 mount4635/device3145844/private inode170930924를 그대로 보존·대조했다.
과거 전체 receipt의 strict verify는 **현재 PID1 실행파일 SHA가 옛 plan과 달라 거절**됐다.
이를 성공으로 고쳐 쓰거나 원인을 OS 업데이트라고 단정하지 않았다.
원래 mountID/FS/inode와 현재 FIRST의 PID1을 별도로 검증한 **설치 directory metadata**만 사용한다.
옛 kernel 객체·닫힌 FD/owner·allocation/fence/물리 반환을 채택한 것이 아니다.

## 시험과 실패 보존

고정34전체파일·동일4,650 source SHA에서 소스와 별도 기존933 설치 환경이 각각
**1,113 수집/1,113 실행/1,113 통과**했다. 실패/오류/skip·잔여 TMP PG pidfile0,
JUnit 사례 일치·두 환경/예비 결과 합산0이다. 새19는 IPv4/IPv6·hostname/None/형·target/path 변조·
32경쟁·재구성 입력·무IO·원래 쓰기 전 검사 및 legacy packet 보존을 검증한다.
기존 whole-file 실패/응답 유실/재시작/원래 owner 시험도 포함하며, BPF/UID/central 양성 fixture는 실제 권위가 아니다.

전체 **33,516는 수집만/전수 실행0**이다. 기존33,497 ID를 모두 보존하고 새19만 추가했다.
Ruff/format3파일·원래 package map의 scoped mypy2파일·diff 검사를 통과했다.
제품933/ceaac·공급물/host 재설치·Go 시험0이다. SQL001..066/uv.lock·원본11/동결45·보존35DB는 유지했다.

초기 결과는 따로 보존·최종에 가산하지 않는다.

- private wrapper의 library metadata 키 오류, 개발 UID1000에서 root source 소유 검사 거절,
  literal 목적지 거절은 packet 전송/native 시도 전이었다. 실제 UID0에서 최종 검사했고 UID를 가장하지 않았다.
- 새19 예비의7통과/12실패는 예외형 기대11개와 None 허용 공백1개였다. 기존 ProtocolError형을 반영하고 None을 막았다.
- 첫 확장 묶음은 두 환경 각256실행/255통과/1실패였다. 기존 이미지 누락의 최초 거절 순서를 복원한 뒤
  같은34전체파일을 제외 없이 최종 재실행했다. 먼저 실행한275/별도275, 예비19와 초기 전체 수집도 이력이다.
- package map 없이 실행한 mypy는 모듈 중복/기존 NoReturn 해석 오류였다. 원래 MYPYPATH로 최종2파일을 확인했다.

private audit288개 참조와 직전 audit781개 참조를 모두 SHA 대조했다. 원문은 backup 마운트의 비공개
검증 디렉터리에 보존하며 자격·user program·source 원문은 공개 문서에 싣지 않는다.

## 다음 필수 P1-O3/R2

현재 system namespace `bounded`는 pods2, limits.cpu2/limits.memory2Gi,
requests.cpu1/requests.memory1Gi다. quota used0이지만 보존 terminal Pod1개가 있으며 삭제하지 않았다.
기존 원래 holder2 + NRI session2 + publisher2는 **최소6개 동시 비종료 Pod**가 필요하다.
이 읽기 결과는 용량 예약/입장 권한이나 GPU 반환 근거가 아니다. quota 변경은 이번에 하지 않았다.

다음은 실제 예정 manifest의 requests/limits·stage/수명 peak를 계산해 기존 승인 영향과 대조하고,
최소 bounded 예산·현재 quota/CAS/server dry-run 및 입장 전 capacity 검사를 연결하는 것이다.
새 노드/회계기·Unknown 해제·불필요한 권한 확대가 해법이 아니다.
완료한933 설치/FIRST/이번 mount·입력 연결을 진단용으로 반복하지 않는다.
그 뒤 현재 executor/source/pin/공간을 재검사하고 **같은 원래 installer/Go child/live FD**를 유지해
실제 startup·사용자 GPU/LWS/TLS·raw/headACK/current·유실/재전송/재시작·기존 원자 정산/지원 다중노드를 수용한다.
30초 시작 창/60초 제한은 유지한다. 이후 같은 P2 공식 설치/사용자 여정 → P3 운영/복구/RC·최종 전수다.
`physical_backing_verified=false`, 첫 배포판 미완료다.
