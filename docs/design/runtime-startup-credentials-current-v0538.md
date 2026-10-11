# v0.538 — 원래 기동 자격의 추출 현재성과 실제 TLS 사전검사

기준 `a16132a` / v0.537 / schema062. [검증 기록](../evidence/runtime-startup-credentials-current-v0538-2026-10-11.json).
P1-O3 실행 준비에 기존 `scripts/materialize_nri_s1_pilot_credentials.py`를 재사용한다. 새로운 자격 서비스·권한·source·journal·회계기는 만들지 않는다.

## 수정한 결함과 계약

수정 전에는 두 차례 target 검사가 끝난 뒤 kubeconfig를 다시 열어 token/CA를 추출하고, 이어 다른 시점의 `whoami`를 확인했다. 입력이 그 사이 또는 `whoami` 중 바뀌면 서로 다른 자격을 하나의 확인 결과로 기록할 수 있었다. 동일 합성 경쟁에서 기준 코드가 성공을 보고했고 수정 코드는 파일 생성 전에 `PilotCredentialInputChanged`로 거절했다. 합성 재현은 실제 권위 증거가 아니다.

기존 profile·receipt·summary·파일 3개 계약은 그대로다. 최초 원래 private kubeconfig FD를 추출 전체 기간에 보유한다. probe/`config view`/`whoami` 전후와 각 exclusive write 전후에 원래 FD와 현재 경로의 device/inode/mode/owner/group/nlink/size/mtime/ctime 및 bytes hash, target 값을 대조한다. 읽기에 따라 바뀔 수 있는 atime은 신원 변경으로 취급하지 않는다. 입력의 한 차례 추출 중 교체만 거절하며, 기존 bootstrap의 **서로 다른 current poll 사이 자격 회전** 계약은 변경하지 않는다.

출력은 새 private0700 디렉터리만 허용한다. 원래 출력 directory FD를 보유하고 leaf를 `dir_fd` 상대 `O_EXCL|O_NOFOLLOW`/0600으로 쓰며 파일과 디렉터리를 fsync한다. 출력 경로 교체를 거절하고 다른 디렉터리에 다음 token/receipt를 쓰지 않는다. 부분 생성은 보존하고 새 프로세스 재시작·덮어쓰기·채택을 거절한다. 실패 뒤 receipt가 존재하더라도 디렉터리 검증은 과거 artifact 대조일 뿐 새 현재성·만료·실행 허가가 아니다.

## 실제 수행과 수행하지 않은 것

- 기존 Rancher kubeconfig의 bearer/CA를 개발 호스트의 새 `/tmp/gp538.162Wssdf/bootstrap-credentials`에 private로 추출했다. 새 Rancher/product/CNI 자격 발급·권한 변경은 없다. 대상은 기존 system namespace와 현재 사용자 프로젝트 scope namespace, workstation1의 원래 UID/boot다. 실제 사용자 `user-25cp2`를 확인했다.
- 기존 RO host helper에서 host536 manifest/파일46·directory29·원래 bpffs mount4635/private inode170930924·실제 manager/library/daemon 입력 및 source 원문231개를 검증했다. host write·SELF placement·S1·daemon·kubelet 전환·GPU 접근은 실행하지 않았다.
- **개발 호스트에서 실제 cluster API로** 기존 `OriginalGPUNodeBootstrap`의 TLS/두 차례 subject·access·namespace/node current 검사를 수행했다. 허용 권한은 non-persisted review로 확인했고 자원은 생성하지 않았다. host entry/checked first whole/Owned/native authority/Ready lease를 수용한 결과가 아니다. 추출한 자격의 host staging은 아직 수행하지 않았다.
- 기존 source ID4/revision8을 원래 bearer로 공식 TLS GET 재확인했다. 중앙 session0을 확인했으며 CAS·epoch 회전·head/ACK·원문 재전송은 반복하지 않았다. 공급된 AMD CNI6의 pin/hash·원본 CNI/자격·다른 빈 구조를 대조했다. CNI ADD/DEL·ARM CNI 공급은 이번에 수행하지 않았다.
- 공식 TLS CLI 전후 제품4 UID/spec/Ready1·API/DB Pod·Secret hash·두 node/boot/helper·Draft1/placement1/Ready scope5/policy2/Credit을 보존했다. 기존 fixture 읽기 token2를 재사용했으며 scope 만료 `2026-10-11T15:08:20.940314Z`를 연장하지 않았다.

## 시험과 보존

신규45 포함 자격 시험53은 각 review11 단계의 bytes/inode/mode drift33, target drift, 읽기, 부분 실패와 새 프로세스 재시작, 출력 교체, 32 경쟁 단일 승자, 예외 후 FD 종료를 포함한다. 관련10파일 **349 수집/실행/통과**, fail/error/skip0·경고2·481.75초다. 최종 source와 고유 case의 collection/JUnit이 일치한다. 집중8/53을 중복 합산하지 않는다. 전체556파일 **15,515 수집만**, 전수 실행0이다.

source1487 중 기존 script/test2만 변경하고 다른1485/native70·SQL001..062/uv.lock63·원본11/frozen45·서명 이력·직전 private917 reference를 보존했다. 새 `/tmp` PostgreSQL fixture만 사용하고 자체 PostgreSQL 잔존0을 실행 호스트에서 확인했다. 기존 image523/host536/source8·payload697을 유지하며 build/rollout/재설치0이다.

## 다음 필수 실행

이번 bootstrap/transport 선언과 원래 prefix/source8/CNI pin을 유지한다. 효과 직전 실제 자격·source/scope·actor/UID/boot/primary feature를 다시 확인하고, 남은 **독립 opaque/native 정적 입력**을 완성한 다음 기존 공식 user start의 actual group/Pod selector를 연결한다. 미래 Binding/attempt/time/Pod/CID/권위를 합성하거나 준비 전 Unknown 예약을 만들지 않는다.

한 retained original manager의 FD 수명과 조건부 복구로 checked first whole/Owned를 진행한다. 실제 Canal credential/IPAM/log/cache/route/NetworkPolicy 영향을 기존 승인과 대조한다. 실제 GPU·독립 allocation/fence/raw/headACK/current·물리 반환·기존 중앙 usage/release·원장·Credit의 비영 정산 및 멀티노드 → 같은 설치의 P2 공식 사용자/복구 → P3 운영/RC와 최종 전수 회귀가 남았다. **첫 배포판은 미완료**다. 같은 승인 재질의·timeout/SQL에 의한 Unknown 강제 해제·선택 기능 추가·종료 조건 축소는 하지 않는다.
