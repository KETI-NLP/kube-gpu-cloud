# 최신915의 실제 Spark 설치와 Root CPU 보관 검증

기준 `44e85633426cd4d812bbca3afc5d43c40704a774` / v0.829 후속 / schema064 / 2026-10-30. [검증](../evidence/settled-recovery-arm-root-cpu-2026-10-30.json) · [고정 공급물](settled-recovery-offline-cohort.md). 이번 제품/script/TEST 변경은0이며, 이미 구현한915를 실제 ARM 설치·Root CPU 실행으로 검증한 증분이다. 전체 첫 배포판은 미완료다.

## 승인 해소와 실제 실패 원인

사용자의 이번 승인은 대기하던 정확한 공개 host 읽기에 대한 응답이다. 기존 hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root/RW platform parent와 V6 전달·새 경로 설치·자기 임시 리소스 정리 승인도 현재 대상/영향과 대조해 재사용했다. 같은 승인 질문·더 높은 kubeconfig 요청·SSH/다른 host 우회는 하지 않았다.

기존 helper UID `5a209c69-1b17-49fe-bf2c-6e3d564e8750`·container/restart3·Spark UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`·boot `1c87abbf-9d3a-4f78-b1d1-1a8e79b0b525`를 전후 대조했다. 최초 읽기는 helper에 `/usr/bin/python3`가 없어 실패했다. RO host Python 직접 실행도 exit127이었다. 기존 승인된 chroot 안의 host Python으로 같은 공개 읽기를 완료했다. Python hash는 `c86f21d0da9290ece2d7d49a3f7ed52aed59cb029abdf0ea25c79634f6cbe960`이며 기존 b0b5 prefix inode/909 manifest는 동일했다. 인증/권한 부족 판정이 아니다.

임시 설치 Pod의 자기 emptyDir `/tmp`는 기본0777이었다. 공식 installer는 이 경로를 정상 거절했고 **새 제품 prefix는 생성되지 않았다**. Python/manifest 계약은 이미 통과했다. 같은 emptyDir inode만1777로 바꾸고 공개45 artifact·runtime 계약·prefix 부재를 확인한 뒤 공식 installer를 다시 호출했다. 두 번의 호출 중 첫 번째는 생성 전 거절, 두 번째가 새 prefix를 배타 생성·설치했다. 기존/부분 경로 채택·재설치·제품 guard 완화는0이다. 최초 실패와 진단은 보존한다.

## 같은 공급물의 실제 설치

ARM V6 `138670080byte / 41fc32e89467561c9d08f25b02fad3c3adad72a6e398f5bda5093b829c66f55b`, 공식 installer `56115byte / e6dfbe7c4e8e521b9959a2a8fed262afdd101a1ba4c33040f8d8440f8f89bc36`를 자기 emptyDir에 O_EXCL0600·SHA/fsync로 전달했다. 재빌드·다운로드·동일 공급물 재생성0이다.

namespace `gpu-platform-pilot-system-v0201`의 자기 deny-all 정책/Pod 각1개를 서버 dry-run 후 생성했다. Pod는 Spark에 고정·기존 이미지 digest·hostPID·위 승인 CAP3개와 mount 조합만 사용했다. privileged/권한 상승/hostNetwork/hostIPC/SA token/GPU request는 false/없음이다. 새 RBAC·PSA·기존 Deployment/서비스·노드 설정 변경0이다.

| 항목 | 실제 결과 |
| --- | --- |
| 새 prefix | `/var/lib/gpu-platform/runtime-pilot-8863a200aedca8a7afa67022b4a1bb68` |
| prefix pin | device66306 / inode15204353 / root / 040700 |
| manifest SHA | `0a50f22b9a2fca62d4c4bf051c652b849a2dec77cf40ef1827126353e3b144b3` |
| 전체 payload | 915파일 / `8863a200aedca8a7afa67022b4a1bb68ac004d96741045ef4b1575c9e138ecf8` |
| 공식 설치 검사 | 완전 offline / CLI27 / 전체915 bytes / 원래 pause image 검증 |
| 생성하지 않은 것 | daemon·hook·source/native key·실행/할당/fence/회계 권한 |

## 설치된 제품의 실제 Root CPU 시험

별도 개발 src/PYTHONPATH/pytest/monkeypatch 없이 설치된 Python/제품만 사용했다. manifest와 전체915 bytes·로드된 제품 module 위치를 시험 전후 검사했다. CPU record의 `TEST_CPU_metadata_only` 표시는 실제 GPU/S1 권위가 없음을 명시한다. Root/UID·capset·NNP·pidfd·SCM_RIGHTS·cgroup2 읽기·Unix socket·프로세스 종료는 실제 커널 동작이다.

표준 unittest의 **4수집/4실행/4통과**, 실패/오류/skip0·1.779초다.

1. 보관 전 실제 CapEff 비영 → retain ACK 전에 Eff/Prm/Inh/Amb0·NNP1, 원래 FD flags 유지, close 거절·명시 retire 멱등·자기 helper 정상 종료. 원래 CPU child는 살아 있다.
2. 32개 경쟁 retain 중 단1회 성공. 다른31개는 거절하고 같은 원래 control로 정리한다.
3. 읽기 전용 listener의 retain/retire/close/check 요청4종이 모두 거절되고 원래 control/current는 정상이다.
4. 자기 원래 부모를 **그 부모의 원래 pidfd**로 SIGKILL한 뒤 새 공식 읽기 CLI가 같은 보관 사본을 조회한다. 자기 helper TERM은 사본 폐기 지시가 아니며 자기 anchor가 종료해도 retained 상태와 모든 물리/정산 권위 false를 유지한다. 시험 감독자는 자기에게 넘겨진 helper pidfd만 종료·wait/reap한다. 기존 프로세스/PID 이름 검색·타인 종료는0이다.

각 시험의 감독자 FD집합은 전후 같고 자기 child/helper는 종료·wait했다. 32경쟁/4거절/새 CLI 호출은 추가 시험 개수로 가산하지 않는다. **이번 pytest/전체 프로젝트 수집·실행은0**이고 과거 로컬 회귀 통과도 가산하지 않는다. CPU 보관 시험은 실제 Root native 생성·GPU 할당/반환/fence·host 전체 복구·중앙 정산 수용이 아니다.

## 보존·정리·증거

옛 공개 manifest43개의 SHA/device/inode를 전후 대조했다. 설치 Pod와 독립된 기존 RO helper로 새915 bytes·45 artifact/mode/hash·prefix pin을 확인하고, 자기 Pod UID `b2ff8232-cd8f-4480-b3e5-9d8ab3f50b11`를 UID precondition/정상 삭제했다. Pod NotFound 확인 뒤 자기 정책을 UID 조건부 삭제·NotFound 확인했다. force 삭제0이다. 같은 helper의 정리 후 독립 읽기에서도 새/옛 pin·bytes가 같았다.

정책 UID는 `52c546ad-2dd8-4e4b-8b2f-dd501b5c500c`다. Pod와 함께 자기 emptyDir의 공개 전달 사본·TEST CPU socket/receipt가 제거됐으며 재현 코드와 stdout/stderr·진단·감사는 개발 backup의 private0700/0600에 보존했다. 새/옛 host prefix·Raw·source·키·DB는 삭제하지 않았다. Pod/API 부재를 물리 반환 증거로 쓰지 않는다.

[비공개 감사](../../.local/regression-evidence/approved-host-read.H1S7X2kJ/audit-result.json)는28참조·SHA `7ffc79874273064670dc7b9db8ba11d77486d874a4a02b7b2948567189e140df`다. 시작 tracked4491 SHA·깨끗한 기준과 결과를 결속했다. 제품/script/TEST·SQL001..064/uv.lock·원본11/동결45 유지·보존35DB 접근/새PG/GPU/source/키/Secret/DB/Unknown/Credit/slot 변경0이다. 중앙은 기존317 이력으로 남으며 새915 중앙 rollout/DB149 재전수 검증을 주장하지 않는다. 개발 host root/backup 여유는 약1.5TB/543GB였고 Spark 설치 전 여유는 약3.65TB였다.

## 다음 필수 티켓과 종료 기준

기존 공개 읽기 승인 대기는 해소됐다. 같은 설치/CPU 보관·로컬 탐색·선택 기능을 반복하지 않는다. **P1-O3/R2:** 같은915의 원래 Root/native 진행 중 IO·컨테이너/host 복구 및 적격 allocation/end/fence 생산. 이어 같은 실행 **P1-O2** source/S1/Raw/archive/headACK·재전송/재시작/현재성·기존 중앙 비영GPU/LWS/지원 다중노드 정산이다. 없는 원문/원래 권위·Unknown을 새 fixture나 timeout으로 해결하지 않는다.

이후 동일 설치 **P2** offline/TLS/분리DB 역할/migrate→owner bootstrap→check/API·CLI·worker 사용자 여정, **P3** 장애·백업/복원·RPO/RTO/runbook/RC·최종 고정 소스 전체 회귀를 수용한다. CPU 시험4개를 이 미완료 조건의 대체 증거로 쓰지 않으며 전체 완료율/완성 날짜는 추정하지 않는다.
