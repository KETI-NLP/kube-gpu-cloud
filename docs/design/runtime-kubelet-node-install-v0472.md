# v0.472 — 기존 pilot을 보존한 새 frontend capsule의 실제 node 설치 수용

기준 `4eb7102df41f5c5a147aad0452e6d942d0c93f5e`/schema062.
[상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md),
[검증](../evidence/runtime-kubelet-node-install-v0472-2026-10-09.json).
기존 pilot 보존·독립 신규 설치457에서 P1→same P2→P3 순서를 유지한다.
이번 변경은 **실제 설치 수용 증거와 문서**다. 제품 구현·SQL·lock·native를 다시 변경하지 않았다.

## 실제 설치와 영향 범위

v471에서 완성한 세 ELF/같은 Python release capsule v5를 개발 호스트의 /tmp staging에서
승인된 workstation1의 새 content-addressed 경로로 옮겨 **기존 공식 설치기**로 한 번 설치했다.
기존 node455 prefix를 덮어쓰거나 제품 namespace457의 image455를 교체하지 않았다.

- 새 prefix: `/var/lib/gpu-platform/runtime-pilot-76dfe57b87689b33d5d4fa8bfb3d0456`.
- capsule SHA256: `121cfa7ec4e35505c3cce179cb710cffb4242fbe458bb47532c0f5b017d7db6b`.
- manifest SHA256: `38bb0a3f248c0bb906281122a7da87ce9fd166c82158cdb188d30c2685e67400`.
- **45 payload artifact entries + manifest.json = 46 capsule regular files**·143,134,720 bytes.
- 674 current Python payload·7 product wheel·31 dependency wheel·daemon/shim/frontend 세 ELF·secret/key0.

주체·cluster/namespace UID·두 node UID/boot·원래 toolkit helper UID/containerID·새 제품4개
deployment UID/Ready를 작업 전후 확인했다. system namespace의 현재 create/delete/exec/NetworkPolicy
권한을 재검사하고 Pod/정책 server dry-run 뒤 알려진 UID를 기록했다.

기존 승인 hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root·
RW 정확한 `/var/lib/gpu-platform` 조합만 사용했다. privileged=false·allowPrivilegeEscalation=false·
read-only container root·RuntimeDefault seccomp·hostNetwork=false·GPU 요청0·SA token 자동 mount=false다.
전용 label의 ingress/egress deny-all NetworkPolicy를 생성했다. **정책 선언/metadata**이며 실제
CNI 격리 수용은 아니다. 설치는 UV_OFFLINE/--offline/--no-index/고정 해시의 기존 경로다.

긴 검사 코드/보존 hash map을 exec URL로 보내는 초기 RO 검사는 Rancher/nginx **414**로 거절됐다.
권한·node 장애로 해석하지 않았다. 같은 검사를 짧은 고정 bootstrap과 stdin envelope로 전달해
성공했다. 새 source/provider·자격·network 목적지나 권한을 추가하지 않았다.
길이/SHA/O_EXCL의 임시 private emptyDir 전송 뒤 공식 설치기를 한 번 실행했다.
부분 설치/native Unknown을 재진입하거나 채택하지 않았다.

## 실제 node 결과와 증거 경계

공식 설치기는 fresh wheel-only 환경에서 모듈7·콘솔 도움말27·원래 sandbox image와
전체 payload674 일치를 수용했다. 설치 후 현재 frontend/execution/host-runtime **8개 모듈 SHA**와
세 ELF/전체 artifact hash·불변 manifest를 재검토하고 공식 host-runtime의 kubelet/Owned5개
옵션 도움말·같은 containerd ELF의 `config dump` exit0을 확인했다. daemon은 기동하지 않았다.

실제 지정 `/usr/bin/python3.12`와 새 installed venv의 Python은 **3.12.3**이다.
pilot container image의 Python3.12.14와 host interpreter를 혼동하지 않는다.
이번에 앞서 3.12.14를 기대한다고 말한 설명은 actual readback으로 정정했다.
Go frontend/shim은 node에서 hash/ELF 설치를 확인했지만 실제 native GPU/CRI 실행 수용은 아니다.

이전 runtime-pilot과 node455의 전체 artifact·원래 mount4635/partial·source437/458 **35파일 SHA**를
설치 전/후/임시 Pod 정리 후 확인했다. source458의 old455 manifest binding을 새 prefix로
adopt/rebind/소급 해석하지 않았다. source/key/token/epoch/raw/outbox·S1·Unknown·회계 변경0이다.

임시 Pod `b68ac945-b699-45b1-ae24-3875281b08a3`와 전용 정책은 각각 실제 UID precondition으로
정리했다. temporary emptyDir의 capsule/설치기 파일은 제거되고, kubelet이 host parent에 만든
**빈 mountpoint leaf** `runtime-node-bootstrap-stage-v0472`만 보존했다.
device64512/inode2241742/owner0/mode0755·내용0을 확인했다. host root 쓰기 확대나 재귀 삭제를
추정하지 않는다. 새 prefix와 이 정확한 빈 leaf 이외 parent inventory는 작업 전과 같다.
초기 post-cleanup 검사의 “leaf도 사라진다” 가정은 실패로 보존하고, read-only 검토를 보정했다.
빈 leaf의 향후 정리는 해당 현재 identity/empty/no-mount 재검사와 승인된 parent 쓰기 범위에서만 한다.
삭제/빈 디렉터리/Ready는 GPU 물리 반환·fence 또는 정산 권위가 아니다.

18:16:14 UTC(한국 날짜 2026-10-09) 실제 readback에서 새 제품4개 ready1·scope Pod0·
정확한 scoped RuntimeClass Absent다. 두 node의 primary는 여전히
`unix:///run/k3s/containerd/containerd.sock`/cgroupDriver=systemd다.
이번 primary/config/RKE2/kubelet/host network/DB/GPU 변경0·보존35DB 접촉0이다.

## 회귀·보존·다음 필수 단계

같은 고정 source/실제 v471 pair를 사용한 관련7파일 **215 수집/실행/통과**·단일 안정화 실행·
fail/error/skip0·51.89초다. 실제 installed node pytest0이며 위 installed smoke와 별도다.
전체 **13,374 수집만/전수 실행0**·이번 collection 출력은 도구에서 잘려 terminal summary를 기록했다.
PG/API/UoW 실행0·새 /tmp PG parent empty다. 기존 제품/scripts/tests 전 파일·SQL/lock63·
원본11/frozen45·native·역사 원문·직전 private49 참조를 보존했다. 설계/OpenAPI/descriptor/diff를 검토한다.
초기 coordinator의 45+manifest 집계 오류·414·빈 leaf 오해는 수용 수에 합산하지 않는다.

1. **P1-O3 다음 개발·시험:** 실제 사전 Pod/member wire·원래 inherited FD provision·현재
   source/실행 binding을 연결한다. effective scoped kubelet handler/route·CNI/NP·두 architecture
   실제 node 실행을 검증한다. 새 artifact 설치를 자동 source rebind나 primary 전환 승인으로 보지 않는다.
   부분15-method frontend를 primary로 설치하지 않으며 node-global 변경은 영향/rollback 범위를 먼저 한정한다.
2. same-install 실제 GPU/source raw/head-ACK/current·철회/반환→같은 LWS 비영 기존 중앙 usage/release·
   원장/Credit/claim 정산·멀티노드 수용이다. NET_ADMIN/NET_RAW 추가 미답변/적용0이다.
3. same-install P2 전체 offline/API·CLI·worker 사용자/실패/재시작→P3 운영/복구/RPO/RTO/RC·전체 회귀다.

첫 배포판 미완료다. 설치 수용 한 묶음을 완료했지만 잔여 실제 GPU/정산·멀티노드 수용에서의
수정량을 아직 알 수 없어 완료 날짜/완료율을 확정하지 않는다. 선택 기능/목표 축소/동일 승인 재질문 없음이다.
