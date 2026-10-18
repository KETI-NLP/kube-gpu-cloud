# 현재 ARM offline 설치·공식 사전검사 진입 수용

2026-10-19 KST·v0.749·schema062·고정 source `bf06c793d3f8f56e47aef7d8380cf1589f83543b`. [봉인 증거](../evidence/current-arm-offline-preflight-install-2026-10-19.json). [앞선 프로세스 수명 보정](nvml-preflight-process-lifetime.md)의 구형 설치 GSP 모듈 부재를 새 공식 설치물에서 해소했다. **첫 팀 배포판/RC·전체 native 기동·사용자 LWS·물리 반환/fence·비영 정산 수용은 아니다.**

## 승인 범위와 고정 산출물

기존 Spark 새 경로 offline 설치·hostPID/AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root/RW 정확한 platform-parent 승인 envelope를 재사용했다. 새 capsule의 package bytes는 바뀌었지만 활성 runtime·권한/RBAC·driver/OS·새 observer hook/RUN·GPU application·source/key/epoch/Unknown/DB를 바꾸지 않았다. 동작하지 않는 정의를 설치한 것과 실제 새 OS-copy2hook을 활성화하는 것은 다르며, 별도2hook 요청의 답변을 가정하지 않는다. 기존 V6 4hook/전체 owner-loss 검증도 반복하지 않았다.

개발 호스트에서 같은 source1751·보존45/원본11/SQL001..062/uv.lock을 고정하고, readonly build tools161·upstream1409·native Go38 입력을 전후 대조했다. 기존 hatchling backend로 wheel7을 offline 빌드해 RECORD·metadata·의존·CLI27·source payload770 전체의 일치를 검증했다. whole frontend에는 전체 package payload SHA가 포함되므로 이전 ELF/pair를 relabel하지 않고 ARM64 native3개를 새로 빌드했다. 네트워크/Docker/제품 image rollout0이다.

| 새 고정 ARM 설치물 | 값 |
| --- | --- |
| capsule bytes / SHA256 | 138250240 / `4652182cebda7a086f9117a55954260a290c5dee4890e6bf1248e0b2a653401f` |
| manifest SHA256 | `1e62b1e32f1d9f0a53fba3d5f3006b5f34eb0e018478e40ac6053d91a6916021` |
| 불변 prefix | `/var/lib/gpu-platform/runtime-pilot-5da5377f604ec26a70ca865e10177600` |
| 내용 | product wheel7·dependency wheel31·payload770·regular45+manifest1 |

현재 lock export·target ARM/glibc tag·원래 pause/uv 입력·새 pair 전체 입력과 별도 `/tmp` unpack bytes를 대조했다. 새로운 운영 최소 사양이나 지원 규모를 추가한 것은 아니다. capsule에는 자격/native signing key가 없다. 로컬 준비10명령은 모두 actual exit0이며 제품 소프트웨어 설치와 GPU 실행 권위는 구분한다.

## 실제 설치와 모듈 누락 해소

직전/각 쓰기 사이/직후 현재 TLS endpoint/CA·subject `user-25cp2`·cluster/제품/system namespace UID·Spark node UID/boot/Ready·같은 helper UID/image/restart2와 권한을 재검사했다. 대상은 기존 Spark/GB10·kernel7.0.0-1019·loaded module580.178.04다. 별도 system namespace에 GPU 요청/SA token 없는 임시 installer Pod1·deny-all 정책1을 생성했다. 기존 보안 envelope 외 권한/노드 설정을 추가하지 않았다.

새 prefix 부재·원래 host Python SHA·현재 capsule/installer SHA를 확인하고 private emptyDir에 O_EXCL·fsync로 전달했다. 공식 `install_runtime_pilot_inputs.py`를 **단회** 실행해 새 prefix에 설치했다. 기존/부분 설치를 덮어쓰거나 재호출하지 않았다. 실제 wheel-only offline 설치의 payload770·CLI27 검증이 통과했다.

원래 승인된 RO host metadata helper에서 새 환경을 독립 재개방해 manifest45파일·설치770payload의 경로/SHA·새 GSP 등14모듈 import를 대조했다. 같은 공식 `probe_execution`과 committed source SHA를 사용했고 개발 site/임시 provider를 끼우지 않았다. 이전의 `runtime_gsp_origin` 부재는 발생하지 않았으며 **공식 entry가 ALL 호출까지 도달**했다. 새 namespace/source/S1/native key·layout·daemon/CNI/runtime은 생성·시작하지 않았다.

## 실행 actor 경계와 실패 보존

설치 전용 Pod와 GPU metadata actor를 혼동하지 않는다. 설치 Pod에서는 root와 char device가 보여도 `/dev/nvidiactl` O_RDONLY open은 EPERM1, NVML init은 status999로 거절됐다. 후속 닫힌 actor 검사에서 GSP module import/공식 entry 진입·init999·부모FD 복원을 확인했다. 이것만으로 구체적인 kernel 정책 종류까지 단정하지는 않지만, 설치 성공/UID0/클러스터 권한이 GPU 장치 접근 허가를 뜻하지 않음은 실제로 확인했다. 설치 Pod에 GPU 요청이나 권한을 추가하지 않았다.

기존 승인된 동일 metadata helper에서는 **mandatory ALL status2 거절·부모 current14회·자기 metadata child terminal·부모 FD집합 복원**을 확인했다. 따라서 모듈 부재는 해소됐지만 ALL 지원 문제는 그대로이며 fallback/partial 합집합·RM diagnostic 승격을 하지 않는다. 이 성공은 공식 사전검사 진입/거절 수용이지 전체 원래 native startup·user LWS·독립 allocation/end/fence/정산 수용이 아니다.

첫 Ready/upload는 Kubernetes가 writable mount의 `readOnly:false`를 생략한 것에 대한 로컬 비교가 실패했다. 실제 bit·경로·다른 모든 mount 옵션과 보안/자원은 동일했다. 최초 controller bytes와 실패를 보존하고 생략된 false만 동일 의미로 비교했다. 클러스터 spec/보안 정책을 바꾸거나 불확실한 upload를 재전송한 것은 아니다. 이때 upload는 시작 전 gate에서 멈췄다.

첫 installer-context 검증의 예상 ALL 비교 실패·추가 원격 진단 실패도 성공으로 세지 않는다. 앞선 진단 출력은 실패 단계만 보존했고, 출력하지 못한 추가 원격 결과를 복구/발명하지 않았다. 이후의 별도 정형 actor/원래 helper 결과만 최종으로 수용한다. kubectl **318명령 중316 exit0/2 exit1**이며 로컬 비교 gate 실패·원격 실패와 API 내부 요청 수는 다르다. raw kubeconfig/token/원격 SDK 예외 원문을 출력·저장·커밋하지 않았다.

## ARM CPU smoke·정리·독립 재개방

새 ARM containerd/shim/uv 버전3호출 exit0·보호 FD 없는 frontend 거절 exit2·config dump exit0·Python3.12.3을 실제 확인했다. 이는 pytest5건이나 GPU/daemon 기동 시험이 아니다. root prefix에 state/key/native/CNI가 없음을 대조했다.

자기 installer Pod UID `5aa442ea-4927-4ada-9a3b-3eb7d5878ff4`·정책 UID `44a86342-73d6-4eae-8324-5650b5d5de64`만 UID 전제조건으로 삭제하고 최종 부재를 확인했다. 두 임시 객체는 새 UID로 재생성할 수 있지만 삭제한 원래 UID를 복원/채택하지 않는다. capsule/원문/새 prefix는 보존했다. API 객체 부재를 GPU 반환/fence 근거로 사용하지 않는다.

처음 사후 검사는 staging **부재**를 요구해 실패했다. [원래 공식 설치 수용](arm-v6-export-private-acceptance-v0724.md)은 staging이 **비어 있음**을 확인한다. 실제 남은 것은 root 소유0755·group/other 비쓰기·빈 underlay directory였고 helper mount namespace에서는 mountpoint가 아니었다. 그 namespace 관측을 전체 host namespace 해제 권위로 확대하지 않는다. 불필요한 새 privileged cleanup Pod/재설치/삭제 없이 빈 디렉터리를 보존하고 원래 empty 기준을 대조했다. 이 빈 경로를 미래 설치나 source 권위로 채택하지 않는다.

원래 helper로 정리 뒤 prefix를 다시 열어 root0700 pin·manifest·regular46/payload770 SHA와 source/key/layout 부재를 확인했다. 기존21개 prefix의 manifest SHA와 top-level121경로의 inode/owner/mode digest가 전후 같다. 이는 모든 과거 SQLite/서명 내용의 새 전수 감사라는 뜻은 아니다. 이번 DB35·제품 실행/source/Unknown/oldGap 본체·중앙 정산 조회/변경/해제0이며 제품 image rollout도0이다. 과거718/Unknown180/source196 수치를 새로 재검증했다고 표시하지 않는다.

## 검증 기록과 다음 작업

audit59348/96baa1 actual exit0·SHA `539a991a8757dcbf200dbbac2267f25170d7e2a69df74c047472f73499a51831`은 source1751/보존45/원본11/SQL001..062/uv.lock·tools161/upstream1409·wheel/pair/capsule·설치/actor/정리·독립 재개방을 대조했다. private root `/tmp/gp760-current-install.T16HSQYD`의 command ledger318개와 artifact index96개의 path/bytes/SHA를 봉인했다. 실제 결과와 각 실패 terminal은 별도로 보존한다.

이번 생산/TEST source 수정·새 pytest 수집/실행/통과·전체 재수집/전수 실행은 **0**이다. 같은 source의 이전 관련252통과/전체704파일22414수집은 지난 증거로 참조할 뿐 새 통과에 가산하지 않는다. 이번 ARM/설치/import/CLI/거절 검증은 실제 component 증거이고 이전 합성/로컬 시험을 실제 GPU authority로 승격하지 않는다. 문서/링크/hash/diff 검토는 별도로 수행한다.

다음 **P1-O3/R2**는 exact580의 새 명시적 inventory 범위 계약·공유/위임/지연/GSP와 독립 전체 allocation/end/fence/host FD-VMA, 원래 source/S1의 실제 제한 capture/기존 raw/archive/headACK 수용이다. 이어 같은 사용자GPU/LWS·기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드→동일 설치P2 공식 사용자 여정/복구→고정P3/RC·최종 안정 source 전수/같은 설치 수용을 끝낸다. source가 달라지지 않았는데 완료한 설치·V6/OS·과거 전수를 반복하지 않는다. 선택 기능0·첫 팀 배포판 미완료다.
