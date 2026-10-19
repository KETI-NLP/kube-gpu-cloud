# v0.790 — 자격 전달 전 Memory 선언·현재성 및 원래 tmpfs FD 검사

[봉인 증거](../evidence/original-memory-credential-stage-2026-10-20.json). 기준은 `98baf80`/v0.789/schema062다. [직전 실제 bootstrap/복구](bootstrap-orphan-parent-recovery.md)에서 stage emptyDir의 medium이 미지정(디스크)이었음을 확인했다. 이번 수정은 **앞으로의 자격 전달 전에** Pod 선언과 실제 커널 파일시스템을 모두 검사한다. 과거 디스크 stage의 잔존 원문 제거·자격 회전은 증명하지 않는다.

## 계약·구현

`runtime_installer_transport.plan_credential_stage`는 새 Pod 생성 전의 순수 계획이다. 기존 stage volume/mount만 검사해 emptyDir.medium=Memory 한 필드를 바꾸며 입력·host mount/capability/RBAC/네트워크/회계는 바꾸지 않는다. 기존 또는 실행 중인 Pod를 patch하거나 디스크 stage를 사후 Memory로 바꾸지 않는다. stage는 installer 단일 컨테이너 전용, 256Mi 상한과 정확한 /host/var/lib/gpu-platform/runtime-first-stage-* 경로다. hostPath/Secret 혼합·중복/중첩 mount·subPath/propagation·sidecar/init/ephemeral 공유·readOnly·다른 경로는 거절한다.

공식 `OriginalInstallerTransport.launch_once`는 현재 UID/spec/image/restart 검사 뒤 **Memory 선언을 필수 검사하고**, 기존 SSAR→현재 readback 뒤 단회 기동한다. 연결된 Startup.send는 원래 stage 경로/callback identity를 pin하고 실제 private pipe 첫 바이트 전 현재 Pod/RuntimeClass·SSAR·현재 readback을 다시 확인한다. stage 경로/Pod UID·권한·callback 교체는 쓰기 전 거절하며 거절을 실행 재기동 권한으로 바꾸지 않는다. byte-only 설치자의 current 조회와 원래 정상 close/복구는 별개다. 직접 Popen을 받는 내부 handshake는 Kubernetes 저장소 권한 제공자가 아니며 실제 자격 전달에는 원래 transport를 사용한다.

원격 `runtime_original_native_frame.main`은 **모든 자격 파일 생성 전에** 원래 stage 디렉터리 FD를 no-follow component walk로 열고 root:root/0700·커널 fstatfs TMPFS_MAGIC=0x01021994를 검사한다. main의 동일 문맥에서 FD를 보유하고, 매 파일 쓰기 전후 원래 FD/현재 경로의 device/inode/owner/group/mode·tmpfs를 대조한다. 고정7개 leaf·각2MiB 상한·O_EXCL/O_NOFOLLOW/0600·파일/디렉터리 fsync를 유지하며 쓰기는 **보유 dir_fd 기준**이다. 경로가 마지막 검사 후 디스크로 교체돼도 바이트는 원래 tmpfs에만 쓰이고 사후 검사가 거절한다. 부분 쓰기는 자동 덮어쓰기·삭제·재전송하지 않는다. FD 종료·unlink·Pod 부재를 안전 삭제나 GPU 반환으로 승격하지 않는다.

이 검사는 저장 매체의 제한이지 tmpfs의 swap/hibernation 부재나 모든 매체의 안전 삭제 증명이 아니다. 새 source/key/table/journal/회계기·양의 allocation/fence/정산 권한은 없다. 기존 source/S1/CAS·원래 process/FD 수명·현재 권한·중앙 usage/release/원장/Credit 경로는 그대로다.

## 실제 클러스터 검증

현재 WS1 UID/boot·610.43.02·기존 helper/권한·설치를 읽기 재확인했다. 같은 승인 native13·hostPID·Unconfined/RuntimeDefault·RO host root/RW platform-parent·지정 UUID/nvidia RuntimeClass에서 **새 Memory stage Pod1/deny-all 정책1**만 생성했다. stage medium만 바뀐 계획이며 추가 권한/host mount/RBAC/서비스/kubelet/OS/driver 변경은 없다. 기존 Pod는 채택/재기동하지 않았다.

- 실제 admitted spec/원래 생성 UID·Ready/restart0·현재 RuntimeClass를 확인했다.
- 현재 원격 코드의 실제 **tmpfs FD→TEST nonce 단회 쓰기/읽기·중복 거절·정리/FD복원**과 기존 root-owned0700 디스크 prefix에서 **main의 쓰기 전 거절**을 확인했다.
- 같은 공식 transport→Startup.send→현재 원격 frame을 한 번 실행해 **TEST 파일5개/0600/정확한 TEST 값**을 확인했다. manager 입력(files)을 의도적으로 생략했고 예상 KeyError/child exit1을 확인했다. 이는 성공한 native Ready가 아니라 **bootstrap/S1/manager 이전의 의도된 부정 시험**이다. 새 원래 process를 기다렸으며 timeout 재시작·FD/PID 재채택은 없다.
- **실제 자격/CA 전송0·새 source/key/S1/host runtime/GPU root/member·제품 DB/Secret/예약/Unknown/Credit/slot/정산 쓰기0**다. 현재 제품 API/예산을 재조회하거나 바꾸지 않았다.

자기 Pod1/정책1만 최초 응답 UID 조건으로 정리·API 부재를 확인했다. 빈 stage underlay1은 보존했다. 정리 뒤 기존 설치 **825 payload/46 regular 전체 hash·28 prefix manifest·기존 sibling pin·제품6 Pod UID/image/Ready/restart 전후 동일**을 확인했다. 실제 제품 image는 v0.718이고 node package는 기존 불변 설치 그대로다. 이번 operator script 실제 검증을 최신 전체 설치·whole factory/live 관측 source/S1·사용자 GPU/비영 정산/P2 수용으로 표시하지 않는다.

## 시험·보존·다음

최종 고정 source1913에서 **관련8파일270수집/실행/통과·신규35·실패/오류/skip0·경고2**, lint/format/type3모듈/collection/diff5exit0이다. 실제 local CPU pipe·FD/파일·부분 쓰기/중복/교체·권한 경합·callback 교체와 기존 bootstrap/재시작을 시험했다. root/tmpfs 양성 fixture는 TEST이며 별도의 local kernel fstatfs 및 위 실제 클러스터 양성과 구분한다. **이번 전체 수집/실행0**, 이전270/466/전수 수집을 가산하지 않는다.

준비 중 format 전 lint65 및 기존 ready Optional 타입2 오류는 final 이전에 보정했다. 최종 시험이나 실제 reader 도중 생산 source 수정·살아 있는 시험 중단/재실행0이다. 의도된 원격 exit1은 미해결 오류나 native 성공으로 집계하지 않는다. 원문259/audit `4a028e86`/result `d9f66ae8`를 `/tmp/gp790-memory.qIHdBfVp`에 봉인했고, 이전338/657/22·SQL001..062/uv.lock/원본11/동결45·자기 자격 사용 live 프로세스0·DB35 I/O0를 확인했다. 검토/커밋/main clean은 같은 root review/postcommit 기록을 따른다.

**다음 P1-O3/R2-A:** 이번 Memory 검사/공급/ALL/독립 host bootstrap을 반복하지 않고, 현재 권한·scope/source 자격·기존 Unknown의 적격 복구 근거를 구분해 **원래 whole native factory/primary/Create·anchor·Start/exit·재시작·live 관측 source/S1**를 수용한다. 독립 allocation/end/fence·전체 FD/VMA/위임·지원 inventory/지연 완료, 같은 사용자 LWS의 **비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수**가 남는다. 과거 디스크 stage의 잔존 제거/회전은 검증되지 않았다. Unknown·만료/404·새 source/project 우회·선택 확대0·**첫 배포판 미완료**다.
