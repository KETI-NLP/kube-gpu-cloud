# 공개 VMA ABI 사전조건과 실제 선언 확인

후속 현재: 사용자가 정확한 코드/목적지를 승인한 뒤 동일 production 코드의 실제 Spark 메모리 검사29명령/exit0을 완료했다. 아래 pending/거절 내용은 당시 이력이며 현재 승인 대기가 아니다. 로컬 초기 mmap 구현·관련499와 남은 open/close/COMMIT 작업은 [후속 설계](original-vma-mmap-attempts.md)·[검증](../evidence/original-vma-mmap-attempts-2026-10-23.json)을 우선한다. 실제 새 hook/VMA 표본·GPU/DB 변경0·첫 배포판 미완료다.

2026-10-23 KST · 기준 `34504a4` · v0.829 후속 · schema064. [검증](../evidence/public-vma-abi-precondition-2026-10-23.json).

P1-O3/R2의 VMA 수집 선행조건을 구현하고 실제 공개 선언·현재 module pin을 확인했다. 이것은 VMA 수집기 완성이나 사용자 실행의 전체 FD/VMA·물리 반환/fence·회계 수용이 아니다. **첫 배포판은 미완료**다. 기존 [사용자 import/backing 연결](original-user-import-backing-lifetimes.md)·[v0.793 SCM 양상](original-user-import-lifetimes.md)은 보존·재사용하며 반복 관측으로 대체하지 않는다.

## 기존 판독기를 재사용한 구현

[공유 공개 BTF 판독기](../../packages/agent/src/gpu_platform_agent/runtime_rm_export_private.py)의 닫힌 내부 `vma_identity=True` 분기를 추가했다. 기존 export/file/task/Unix-file 모드와 배타적이며 정확한 bool만 받는다. 기본 모드·기존 호출자의 kwargs·기존 frame/wire/profile·source 등록·중앙 API/usage/release/원장/Credit은 바꾸지 않았다.

[새 사전조건](../../packages/agent/src/gpu_platform_agent/runtime_rm_vma_layout.py)은 다음을 검증한다. 다른 구조 크기·offset·target type·const 순환·누락/중복·잘못된 callback 반환/매개변수/varargs를 근접 값으로 수리하거나 추측하지 않는다.

- `vm_area_struct`192byte: vm_mm16·vm_ops72·vm_file88·vm_private_data96byte.
- `vm_operations_struct`128byte: open0·close8byte. 두 필드는 void 반환·인수 하나인 원래 VMA pointer 함수의 pointer여야 한다.
- vm_mm은 원래 mm_struct1536, vm_file은 원래 file184, vm_ops는 원래 vm_operations_struct의 const-qualified pointer여야 한다.
- vm_private_data와 file.private_data24byte는 void pointer다. private driver 객체는 역참조하지 않는다. vm_start/end의 anonymous aggregate offset을 추정하지 않는다.

bounded64MiB·최대100만 type·고정 kind/문자열 한도·O_NOFOLLOW/CLOEXEC·root-owned/non-writable·동일 dev/inode/mode·현재성 전후 검사와 자기 FD 정리를 기존 경로에서 재사용한다. 공개 offsets 반환 전에 기존 `_compiled_profile`로 디스크 module SHA·loaded build ID/srcversion·kernel pin을 전후 확인하고 세 함수의 정확한 [nvidia] 목록 항목을 요구한다. 실패/빈 목록/다른 module·중복·긴 줄·current 상실은 그대로 거절하며 cache·대체 경로·호출자 지정 private offset은 없다.

이 코드 자체는 BPF/perf/map/hook을 만들거나 kernel 객체를 읽지 않고, 수집/물리 gate나 source profile로 설치되지 않는다. 새 상태 권위·회계기·해제 조건이 아니다. 전체 VMA inventory·위임/독립 backing·GSP/end/fence를 선언하지 않는다.

## 실제 Spark: 공개 선언 확인과 미실행 단계 구분

기존 승인 helper `gpu-operator/nvidia-container-toolkit-daemonset-jg55w` UID `5a209c69-1b17-49fe-bf2c-6e3d564e8750`의 spec/image/container/restart·cluster/node/boot·현재 exec 권한을 전후 확인했다. 자기 host Python의 읽기 전용 조회는 원래 remote exit0·명령29개였고 아래 실제 metadata를 얻었다.

- boot `740756ad-e5bb-4547-8f43-85c3dba85604`·kernel `7.0.0-1019-nvidia`·driver `580.178.04`.
- 기존 module SHA `b6ec4003f5cebfde5d45c21d94c0929a98bca89a28dd4ca326de32447da47719`·build ID `5a0ca94ed7552d0098a416f0e07bab6246e70155`·srcversion `B9F87D2C66AEAE721A6DFF6`를 재검증했다. 기존 root profile의 object_bytes624는 VMA/private allocation 구조 크기 증거로 쓰지 않는다.
- 공개 kernel BTF는8,235,576byte/SHA `89a05ad03e17cb1d654812491b29d4bf9d99839f04c948f60217868d30412cb0`이며 위 구조 크기·직접 필드 선언과 callback prototype의 원래 type 참조를 수집했다.
- `/sys/kernel/btf/nvidia`는 없다. 공개 kernel BTF 존재를 NVIDIA private 구조체 layout 증거로 확대하지 않는다. 세 함수 목록 조회는 직전 이력이며 이번 선언 조회가 attach 성공의 재검증은 아니다.

선언 조회 스크립트와 새 production 함수의 직접 실행은 다른 증거다. 새 `public_layout`의 callback 인수 target 참조까지 포함한 동일 코드 전체를 Spark 자기 메모리에서 실행하는 단계는 자동 검토가 **구체적 소스 반출 승인 부족**으로 두 번 거절해 실행0이다. 파일 경로/도구/코드 변형으로 우회하지 않았다. 로컬 구현·시험·선언 확인을 이 직접 검증 성공으로 바꾸지 않는다.

요청 payload는 공개 BTF 검사 함수·상수만의 **14,599byte/SHA `709c34cd959cc144209cd8b582488d7213456cd9570ce38e20e12b64c8e853f9`**, 저장소3모듈에서 선택한6함수와 상수다. 목적지는 위 기존 Spark helper의 자기 Python 프로세스 메모리뿐이며 host 파일/패키지 설치·새 hook/BPF·GPU·DB·Unknown 변경은 없다. kubeconfig는 로컬 kubectl 인증에만 쓰고 payload에 포함하지 않는다. 자격·키·관측 원문·사용자 데이터는 전송하지 않는다. 해당 코드와 목적지의 구체 승인을 비차단 질문으로 요청했으며 원본 요청은 `/tmp/gp-vma-abi-actual.kytMkmBq/request.json`에 보존했다. 승인 후에도 같은 SHA·현재 환경/권한·전후 pin을 다시 확인한다.

실제 VMA 표본/attach·GPU ioctl·새 RBAC/Pod·driver/서비스/노드/제품/DB/source/Unknown 변경0이다. module BTF 부재나 자동 검토 거절을 노드 정지·Kubernetes 권한 부족·driver 교체 필요성으로 해석하지 않는다. 과거 DB149/Unknown180 지문은 이번에 조회하지 않았다.

## 실행한 시험과 실패 기록

고정 소스4056파일의 관련12개 전체 TEST 파일 **378수집/378실행/378통과**(신규64/기존314)·1134phase·JUnit33.611초·실패/오류/skip0·기존 Starlette 경고2·원래 pytest/driver exit0이다. 전후 source 동일·DB 시험/새 PostgreSQL 기동0·전체 프로젝트 수집/실행0이다. 직전281의 API/DB/S1 통과를 최신 코드의 재실행으로 합산하지 않는다.

신규64는 public VMA/file/mm/ops·callback 타입/offset·누락/중복/const 순환·상호 배타적 mode·실제 로컬 FD port의 현재성 전후/신원 변경/쓰기 가능/형식 거절과 자기 FD 닫힘·고정 build/BTF/함수 존재의 실행 순서/실패·4독자·새 process 재해석이다. 원문 BTF·kernel 권한·compiled metadata·함수 목록은 TEST 합성/어댑터이며 실제 kernel 객체나 GPU 표본 시험이 아니다. 기존 BTF46/file9/Unix-file11/task9·root lifecycle88·buffer capture11·file27/task-file19·Unix-file program40/decode28·task generation26을 회귀했다.

초기 후보61통과는 도구 출력에 남기고 최종378에 합산하지 않는다. 실제 선언 조회의 첫 두 remote 시도는 NUL 전달 문자열 SyntaxError와 sys import 누락 NameError로 exit1·stdout0이었고, BTF/module 검사를 시작하기 전 실패했다. 로컬 wrapper의 문자열 개수 assertion 실패1회도 별도다. 원문/기록을 보존하고 새 private 경로에서 수정된 선언 조회만 성공했다. 자동 검토의 새 production 코드 전달 거절2회는 명령 미실행이며 pytest 실패로 합산하지 않는다.

감사 `/tmp/gp-vma-abi-final.bch4lzLL/audit-result.json` SHA `9c43120fbad8ad2b520baba2c9d9d7fe4d58cbbc646e35ae5703daeee94f7e37`·local raw28·실제 선언35·실패 조회34/35·미실행 코드 요청2참조·직전916/도구161 보존이다. SQL001..064·uv.lock·원본11 hash/동결45·옛 signed Raw/Gap은 유지한다. 보존35DB 기동/접속/변경0이다. source/TEST3파일 lint/format·agent2모듈 type·요구268행/원본11hash/문서 링크를 함께 검토한다.

## 다음 필수 개발·시험

다음 P1-O3/R2는 승인 대기 중인 정확 코드/목적지의 자기 메모리 검증과 별개로, 원래 mmap 진입/성공 반환·open/close의 paired frame·VMA generation·원래 file/NVFP stamp 결속 수집기를 구현하는 것이다. 최초 mmap은 open과 별개로 관측하고 peer_io/private NULL·NUMA/지연 해제는 미확인으로 보존한다. FD 전달/재사용·동시/CAS·누락/오류·holder/current 상실·재시작을 시험한다. 이후 독립 backing/GSP completion/end/fence·승인된 물리/제어/예산 분리→동일 실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 완료된 SCM 양상/Root/backing/getter·미지원 내부 hook/ALL·서비스 중지·driver 교체·같은 방향 재승인·Unknown 우회를 반복하지 않으며 첫 배포판은 미완료다.

이 사전조건을 통과해도 첫 mmap·fork/open·close·peer_io/NUMA·지연 free의 전체 이력은 아직 없다. 수집기는 기존 admission/seal/current·원래 task/file generation·CAS·불변 Raw/Gap 경로에 연결해야 하며 callback 합계0이나 private NULL을 종료·물리 반환으로 해석해서는 안 된다. 실제 추가 hook/host 영향은 기존 승인 범위와 대조한 뒤 실행하고, 민감 원문/키의 기존 목적지별 승인 경계도 유지한다.
