# v0.789 — 실제 native13 bootstrap·기록된 creator 종료 뒤 빈 parent 복구

[봉인 증거](../evidence/bootstrap-orphan-parent-recovery-2026-10-20.json). 기준은 `2812c16`/v0.788/schema062다. workstation1 UID/boot·610.43.02·기존 승인과 설치 `0054fe1c80da3149c4d299e9885e0a34`를 재확인했다. 실제 제품 image는 v0.718이며 rollout하지 않았다.

## 실제 기동·발견한 복구 조건

기존 승인 native13/hostPID/Unconfined/RuntimeDefault·RO host root/RW platform-parent·지정 GPU UUID/nvidia RuntimeClass의 자기 Pod1과 Kubernetes API `10.1.92.12:443`만 허용하는 정책1을 사용했다. 추가 capability/mount/RBAC·kubelet 설정/신호·OS/driver 변경은 없다. 현재 kubeconfig 자격을 같은 system namespace의 자기 stage로 전달했으며 새 Kubernetes/source 자격은 발급하지 않았다. **실제 stage는 emptyDir medium 미지정이며 Memory가 아니다.** 파일 제거와 Pod 정리는 확인했지만 노드 저장매체의 잔존 원문 제거·자격 회전을 주장하지 않는다. 다음 자격 전달 전에 기존 byte-only 설치용 stage와 구분해 Memory 선언/admitted spec 검사를 강제해야 한다.

공식 `prepare_layout`으로 빈 디렉터리29개를 최초 생성했다. 현재 PID1/ELF/libsystemd/layout을 재확인하고 기존 host environment·FIRST bootstrap S1·OriginalGPUHostRuntime으로 **원래 PID1 stream/native13·parent/creator/containerd Known/Ready·unknown_request_outcome=false**를 실제 확인했다. 이는 host bootstrap S1이지 live 제품 관측 source의 S1 수용은 아니다. primary/whole factory·runc Create/Start·사용자 admission·GPU 커널은 수행하지 않았다.

시험 도구의 non-TTY 입력이 닫혀 정상 close를 전달하지 못했다. 제품 Ready 실패가 아니며 원래 부모/FD/daemon을 재채택하거나 재기동하지 않았다. 기존 OriginalGPUHostStop이 자기 S1의 Known plan/unit/invocation/cgroup을 검증해 creator StopUnit을 단회 요청하고 **원래 JobRemoved(done), job815350**을 기록했다. 원래 tool session도 terminal exit0이다. daemon의 **stop_requested=false/exited=false/exit_code=null**은 보존하며 creator 종료를 daemon Exited0나 GPU 반환으로 바꾸지 않는다.

기존 OriginalNodeParentStop은 원래 daemon Exited0만 요구해, 적격 creator 복구 뒤에도 빈 자기 bootstrap slice를 정리할 수 없었다. 필수 복구의 조건 분리 대상이다.

## 구현 계약

기존 Exited0 분기는 유지한다. 별도 creator 복구 분기는 원래 bootstrap header·Known parent/creator/daemon·동일 daemon request와 완결 creator_stop만 허용한다. 선택적인 같은 node_parent_stop 외 GPU/sandbox/root/CRI 이력은 거절한다.

creator stop의 plan/operator·creator unit·accepted job 경로/ID·JobRemoved가 일치하고 done이어야 한다. intent만 있거나 응답 유실·다른 job/unit·실패/timeout/canceled/dependency/skipped는 거절한다. 불확실한 daemon stop이나 사후 만든 Exited0와 섞지 않으며 원래 daemon 이력에 쓰지 않는다.

기존 PID1 peer·parent invocation/cgroup pin·효과 직전과 마지막 느린 조회 뒤 **독립 populated=0**·구독→내구 intent→단회 StopUnit→원래 job 결과·CAS/불변 hash chain을 유지한다. 새 source/key/table/journal/회계기는 없다. GPU_parent_cleanup/root_detached/allocation_authority_verified/physical_release_verified/settlement_authorized는 모두 false다. 빈 bootstrap slice 정리는 GPU parent/member drain·물리/fence·중앙 usage/release/원장/Credit 정산이 아니다. 404/누락/시간 경과는 근거가 아니다.

## 수정 후 실제 검증·보존

최종 모듈 SHA `521db838c65b3f46df058546e772fefa9eae70c5624812281108f4554c8d8da5`를 새 복구 프로세스 메모리에만 적재해 기존 공식 --stop-node-parent-host를 실행했다. 자기 stage CA/token 두 파일을 소유/mode/nlink/hash로 확인해 **먼저 제거**했고 live bootstrap 자격 없이 **자기 parent job815476/done**을 기록했다. 원래 runtime owner는 채택하지 않았다.

이는 현재 모듈의 실제 구성요소 검증이며 **최신 전체 소스 설치/P2 수용은 아니다**. 디스크 payload825/regular46은 덮어쓰지 않았다. 새 종료 분기의 S1은 현재 reader로 검증해야 하며 옛 reader의 거절을 성공으로 표시하지 않는다.

자기 Pod1/정책1만 최초 응답 UID 조건으로 삭제·API 부재를 확인했다. 빈 stage underlay1·설치/layout·host S1·원문은 보존했다. 정리 뒤 **825/46 전체 hash·기존28 prefix manifest/sibling pin·제품6 Pod UID/image/Ready/restart 전후 동일**을 확인했다. 안전 삭제나 GPU 반환은 주장하지 않는다. source/native key·native-runc root·GPU root/member 설치는 없다.

현재 공식 API 읽기에서는 기존 배포 ExecutionUnknown/revision6, scope Ready/revision5이지만 만료 시각 2026-10-13T13:22:04.999225+00:00를 확인했다. 같은 로컬 pilot issuer/subject의 임시 토큰 갱신일 뿐 서버/제공자 변경이 아니다. 이번 도구의 제품DB/Secret/source/key/epoch·예약/Unknown/Credit/slot/정산 쓰기0·DB35 I/O0다. 이를 해제하거나 새 프로젝트로 우회하지 않았다.

## 시험·실패·다음

최종 source1912 **관련8파일466수집/실행/통과·실패/오류/skip0·경고2**, lint/format/type/collection/diff5exit0이다. 두 execution profile 각각 Exited0/creator 복구의 실제 /tmp S1·불변 replay·16경쟁 writer·populated 경쟁·응답/결과 유실·새 owner 재채택 거절을 검증했다. PID1/권한/cgroup 양성은 TEST이며 실제 클러스터와 구분한다. 타입 선언 전466통과는 보존/최종 가산0·**이번 전체 수집/실행0**이다.

초기 API Pod 이름 가정·helper layout 실패·생략된 readOnly=false에 대한 사적 matcher 실패·중복 cgroup view 진입·첫 mypy 상속 핸들 타입 오류·non-TTY close 실패를 보존했다. helper stderr 원문은 확보하지 못했으므로 구체 errno는 단정하지 않는다. 네 top-level 경로의 실제 부재를 확인한 뒤 RW 자기 Pod에서 FIRST 생성했다. Pod/정책 UID는 의미 검사보다 먼저 보존했고 POST를 반복하지 않았다. 살아 있는 reader 중 생산 source 수정·시험 중단/재기동0이다.

사적 root `/tmp/gp789-original.7WxO2OiX`의 원문338/audit `abad60c2`/result `d6836268`·이전657/22·SQL001..062/uv.lock/원본11/동결45를 보존했다. 검토/커밋/main clean은 같은 root review/postcommit 기록을 따른다.

**다음 P1-O3/R2-A:** 우선 다음 자격 전달 전 Memory stage 계약/현재 readback을 강제한다. 완료된 공급/ALL/독립 host bootstrap을 반복하지 않고 기존 Unknown의 적격 복구 근거·현재 권한과 구분한 **원래 whole native factory/primary/Create·anchor·Start/exit·재시작·live 관측 source/S1**, 독립 allocation/end/fence·전체 FD/VMA/위임·지원 inventory/지연 완료를 수용한다. 이어 같은 사용자 LWS **비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수**다. Unknown·만료/404·새 source/project 우회·선택 확대0·**첫 배포판 미완료**다.
