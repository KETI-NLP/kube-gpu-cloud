# 저장소 진단64의 고정 비활성 검증 함수와 전달 승인 경계

2026-10-24 · v0.829 후속 / schema064 · 기준 `b21d3b12`.
[검증](../evidence/client-storage-inactive-qualification-2026-10-24.json) · [앞 수집기](rm-client-storage-collector.md) · [현재 상태](status.md).

## 구현과 실제 결과의 구분

[고정 내부 검증 함수](../../scripts/runtime_client_storage_qualification.py)는 실제 `_ClientStorageCapture`를 단 한 번 만들고 원래39/단일 getter·새 저장소6 map/free2의 **64link**를 두 번 검사한 뒤 자기 stack을 정리한다. caller 선택 hook/FD/offset·재시도·arm/seal/sample/boundary·GPU/source/S1/DB 호출이 없다. 기존62 metadata는 기존 validator로 검사하고 추가2는 별도 폐쇄 schema·ID/tag/zero miss·전체64 ID 유일성·전후 일치로 검사한다. native epoch/stamp·arm0/admission0/error0, arm/seal 미호출과 FD 번호뿐 아니라 inode/device/mode 전후 동일을 확인한다. 현재 권한/owner/deadline45초는 실행 전후 재검사하되 자기 정리는 권한 상실 뒤에도 수행한다. 실패는 단계/예외형만 남기며 private 메시지·주소를 내보내지 않는다.

**원격 최신 코드 실행과 실제 장착은 아직0회다.** 자동 검토가 변경된15모듈을 Spark root 프로세스에 전달·실행하는 단계에 대해 전체 payload/목적지의 명시 승인을 확인할 수 없다고 거절했다. 명령 프로세스 생성 전 차단이므로 원격 전달·probe 시도·부분 장착이 없었고 우회·재시도하지 않았다. 과거 고정4425byte/62link의 소진된 단회 승인을 재사용하지 않았다. 실제 Kubernetes 권한 부족이나 노드가 꺼졌다는 뜻이 아니다.

승인된 읽기 범위에서는 같은 user-25cp2·namespace/node/helper UID/Ready/spec/image/restart·boot와 ARM64/kernel7.0.0-1019-nvidia/driver580.178.04·root compiler stat를 확인했다. 정상 환경 확인16명령은 모두 exit0이다. 최초 sandbox 네트워크 제약의 subject 조회1실패와 앞 config 조회1성공도 보존하여 **실제 기록18명령/17 exit0/1 exit1**로 구분한다. 이 읽기 결과를 새 collector의 compiled ABI·BPF 또는 실제 전체897 prefix 재검사로 확대하지 않는다.

## 독립적인 로컬 검증

같은4271파일 SHA에서 **10전체파일375수집·375실행·375통과(신규34)**·1125phase·JUnit21.614초·pytest wall24.63초·원래 pytest/driver exit0·실패/오류/skip0·기존 경고2다. [신규 전체 시험 파일](../../tests/test_runtime_client_storage_qualification.py)은 구성/부분 장착/coverage·miss/recursion·native arm/admission/error/epoch/stamp 이상·현재 권한/45초 상실·정리 실패·FD 누수/번호 재사용·metadata 변조/순서/ID 충돌을 다룬다. 실제 로컬 새 Python 프로세스도 이전 양성 검증 metadata를 scope/권한으로 채택하지 못한다. syscall/capture/FD는 TEST 포트이며 실제 센서 재시작·커널 경쟁 증거가 아니다. 예비33/34나 직전868을 최종에 합산하지 않았다.

Ruff check/format2파일·mypy1모듈·diff의4검사는 통과했다. 전달물은 로컬에서만 재구성해 해시·현재소스·15모듈 compile·constructor/entry 각1과 금지 호출 부재를 검사했다. 이는 ARM 실행이나 실제 kernel verifier 성공이 아니다. 감사 `/tmp/gp-storage-links.WEurZdb8/audit-result.json` SHA `adb90347351e85c7869b90d83570fbcbcb392cc362d93a173309c52c764ed551`/63참조가 원래 시험·소스·환경 읽기·자동 검토 거절·pending 전달물을 결속한다.

이번 제품 변경은 고정 qualification1모듈과 TEST1파일뿐이다. 기존 제품 소스·SQL001..064·uv.lock·원본11·동결45·역사 Raw/Gap·35DB·Unknown/Credit/slot은 변경하지 않았다. 새PG0·설치/서비스/노드·RBAC·driver/GPU reset·완료62/실패notrace4 반복0이다. 전체 프로젝트 전수/최종 RC·source/S1/physical/중앙 비영GPU 정산·첫 배포판은 미완료다.

## 필요한 승인: 고정 공개 소스 전달과 단회 비활성 검증

대상은 기존 `gpu-operator/nvidia-container-toolkit-daemonset-jg55w` / container `nvidia-container-toolkit-ctr`, helper UID `5a209c69-1b17-49fe-bf2c-6e3d564e8750`, Spark node UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`, boot `1c87abbf-9d3a-4f78-b1d1-1a8e79b0b525`다. 같은 `/host` chroot의 **새 독립 root Python 프로세스 메모리**만 사용한다. 기존 prefix `/var/lib/gpu-platform/runtime-pilot-3d7913d95a3d395b6b5c6e9b461614fc`와897파일은 읽기 검증·보존하며 파일을 설치/교체하지 않는다. prefix manifest SHA는 `9f3ce161308cd8db6d42b6dd286cfeac8c14c7f9faf5cf4ee5b58c5916961abe`다. **현재906 payload 중 기존과 다른15 Python 모듈**을 메모리 import overlay로 결속한다. 소스만 포함하고 source key·관측 원문·DB/자격은 포함하지 않는다. 공식 설치 수용이나 배포 공급으로 표시하지 않는다.

두 전달물은 같은 코드/소스이며 action만 다르다.

- 사전 import/compiled·원래39 ABI 읽기 검사1회: **173473byte**, SHA256 `0212f5fbcc29cc9bafc7a89cb8b08195e433d59b1ea6dfd29d7fe79425839eea`.
- 새 조합64link 단회 비활성 검사1회: **173471byte**, SHA256 `4d4294ef9dbc041d897fea008c4e60b2fe4892db2673deb1a4f680a26778d5e6`.

host loader6378byte SHA는 `2aab2b88a784baea1d43a84617a3d0e5e95f58b3007631994881596540b26b31`, 제품 qualification SHA는 `053be93f33d8fb2c83b5d44829a6bbd6ac231640ead7641811a054818fc1f248`다. 실행 전 새 HEAD/current·권한/UID/boot·동일 전달물/설치897을 다시 확인하며, 불일치는 장착 전 거절한다. 기존 소유62와의 **새 구성 시험**이지 과거62 코드를 재생하는 작업이 아니다. 예상 추가량은 저장소 map6/program2/perf2/link2의 자기 FD12이며 실제 FD 수는 실행 결과로 별도 확인해야 한다.

kernel probe/JIT·map 메모리/CPU의 일시적 부하가 생길 수 있다. probe 구간은45초 이내·자기 FD를 정리하고 pin/daemon은 만들지 않는다. **arm/표본·GPU 호출·source/키·DB/Unknown/Credit/slot·서비스·노드 설정·설치·자동 재부팅은 변경0**이다. read-only 사전 검사와 이 단회 비활성 범위까지 명시 승인해야 원격 단계를 진행할 수 있다. pending 원문은 승인 false/시도0으로 보존하고, 승인 응답은 이후 새 기록으로 결속한다.

## 다음 필수 개발·시험

**P1-O3/R2:** 위 전달/목적지 승인→새 current/같은 고정 코드·읽기 사전 검사→단회 새64 장착·map-ID/link/miss·소유 정리/FD 복귀다. 성공해도 source/S1/사용자 arm 권위가 아니며, 같은 실제 user/source/epoch/holder의 전향적41 Raw COMMIT/archive/headACK/응답 유실·재전송/키 없는 재시작/current를 기존 경로에 통합해야 한다. 적격 deferred GSP·독립 allocation/backing/공유·위임/FD-VMA/end/fence와 기존 중앙 비영 usage/release·원장·Credit·지원 다중노드 학습/추론·진척/ETA/stop/drain도 남는다.

동일P2 offline/TLS/분리 DB 역할/migrate→owner bootstrap→check/공식 API·CLI·worker 사용자여정·제한 자격/복구→P3 지원 범위·동시/in-flight·민감 공동복구/RPO-RTO·안정 RC 최종전수는 그대로 필수다. 이 진단 함수를 새 회계기·반환 issuer·옛 Gap의 소급 증명으로 쓰지 않는다.
