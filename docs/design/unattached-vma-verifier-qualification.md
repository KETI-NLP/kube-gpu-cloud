# 실제 Spark의 미부착 VMA 프로그램 verifier 검증

2026-10-23 KST · 기준 `0be7cba` · v0.829 후속 · schema064. [검증](../evidence/unattached-vma-verifier-qualification-2026-10-23.json).

후속: [같은 최신 VMA 코드의 고정 ARM 비활성 설치](vma-custody-immutable-arm-install.md)를 완료했다. 이번 여섯 미부착 프로그램 수용을 재실행/재집계하지 않으며, 실제 capture 부착·VMA 표본·source/S1와 중앙 정산은 여전히 다음 단계다.

P1-O3/R2의 다음 실제 loader 적격성 중 **새 VMA 여섯 프로그램의 실제 커널 verifier/의존 map 형식**을 확인했다. 합성 커널 TEST만의 통과에서 진전했지만, hook 부착·실제 VMA 표본·원래 실행의 source/S1·GPU 반환/fence·같은 LWS 비영 정산 수용은 아니다. **첫 팀 사용 배포판은 미완료다.** 완료된14,599byte ABI 검증을 반복하지 않았다.

## 구현·고정 입력과 영향 범위

[운영자 전용 시험 코드](../../scripts/runtime_vma_verifier_probe.py)는 기존 `rm_vma_mmap_program`/`rm_vma_callback_program`의 production builder를 그대로 호출한다. 별도 BPF 구현·수집기·source·회계기나 공개 API/CLI를 만들지 않는다. 합성 Scope임을 명시한 여섯 프로그램과 실제 production 크기의 의존 map14개를 고정하며, 상수와 pseudo-map-FD를 구별해 후자만 자기 새 FD로 relocation한다. 전체 명령/해시·프로그램 이름/순서·map 형식을 첫 kernel IO 전에 검사한다.

이14개는 새 VMA 표의7개와 native/file/binding 의존7개를 **별도로 만든 빈 map**이다. 원래 실행의 live map을 채택하거나 current·source·사용자 권한을 그 합성 Scope에서 얻지 않는다. 전체 production capture의 추가10map/6hook을 설치한 것도 아니다. 특히 native active value128byte·rows1024·file generation16byte·task calls1024 등 현재 Root 경로의 형식을 사용하며 실제 map ID/형식도 확인한다.

표준 BPF UAPI의 create(0), unattached KPROBE program load(5), info(15)만 사용한다. map lookup/update/delete·perf/link·attach·pin·arm·GPU FD/ioctl·VMA read·source 등록·호스트 설치/파일 쓰기·서비스·RBAC/노드·DB/Unknown 변경은 없다. 실패 시 첫 실패 지점/errno만 남기고 재시도하지 않는다. verifier 본문·커널 주소는 출력하지 않는다. map/program FD는 생성 직후 현재성 재검사보다 먼저 소유 목록에 넣고, 철회 후에도 정리는 원래 소유권으로 수행한다. 역순 close 한 개 실패 때도 나머지를 시도하되 성공으로 보고하거나 불확실한 숫자 FD를 재정리하지 않는다.

운영자용 고정 packet은 로컬에서 먼저 bytes/SHA를 고정한다. 이번 remote code는40,843byte/SHA `5112d91975de43765ec0d172db16174e94028c4b7cd4f2d06c1d283f585e003f`, plan SHA `15f0e92cd0065236f5df94a9f7273fbe7affb4e27a3617c7b30713dcc7051a4b`다. 코드/빈 map/미부착 load라는 추가 영향을 기존 개발용 pilot 승인 범위와 대조하고 실행 도구 심사를 거쳐 같은 helper 자기 메모리에서 실행했다. 이전14,599byte 한정 답변을 새 hook 설치 승인으로 확대하지 않았으며 거절된 source365 등록/자격/관측 반출은 실행하지 않았다. 이 packet은 제품 공급이나 불변 prefix 설치 경로의 대체물이 아니다.

## 실제 결과

현재 권한·node/helper/container/boot를 전후 대조하는 기존 Guard를 재사용했다. 대상은 `gpu-operator/nvidia-container-toolkit-daemonset-jg55w`, UID `5a209c69-1b17-49fe-bf2c-6e3d564e8750`, Spark boot `740756ad-e5bb-4547-8f43-85c3dba85604`다. kernel7.0.0-1019-nvidia·driver580.178.04 및 기존 compiled/loaded module SHA/build/srcversion 검사를 통과했다. **29개 guard/실행 명령 모두exit0, remote exit0·stdout694byte/stderr0**다.

- 빈 map14개 생성·실제 ID/형식 검사 성공.
- `mmap:return/entry`, `close:return/entry`, `open:return/entry` **6개 실제 verifier 수용**, 각 errno0.
- 자기 map14/program6의 FD 정리 성공.
- attach/hook/perf/link/pin·실제 VMA 표본·GPU 호출0. 제품 image/prefix·설치·서비스·DB·과거 Unknown 변경0.

원문은 `/tmp/gp-vma-verifier-actual.KExwljzB`의 고정 request/packet·intent·각 명령 결과·terminal/stdout/result에 보존했다. 제품 pilot image에 새 VMA capture가 설치됐다고 표시하지 않는다. 독립 allocation·GSP end/fence·물리 반환·실제 정산은 이번 검증으로 입증되지 않는다.

## 로컬 실패/경쟁/소유 정리 회귀

코드가 안정된 뒤9개 전체 TEST 파일 **490수집/490실행/490통과**(신규49/기존441)·1470phase·JUnit113.826초·실패/오류/skip0·Starlette 경고2·원래 pytest/driver exit0다. source4083 전후 동일·DB 시험/새 PG0·전체 프로젝트 수집/실행0이다. 후보49와 이전408/921 등은 합산하지 않는다.

신규49는 실제 production capture builder와의 byte 일치·현재 map 형식·잘못된 relocation/고정 입력 거절·map/각 program 실패·생성 직후와 중간/마지막 현재성 상실·역순 정리/실패 후 재정리 거절·다른 thread 소유권·금지된 UAPI·고정 packet의 import 무효과를 시험했다. syscall/loader는 로컬 TEST 대역이며, 이49개만으로 실제 verifier 통과를 주장하지 않는다. 위 실제 별도 실행이 그 증거다. 기존 capture26/mmap74/callback111/ABI64/UVM78/Root lifecycle88을 함께 회귀했다.

첫 후보는 telemetry plugin의 명시 native cache 환경 누락으로 pytest 수집 전exit1·수집/실행0이었다. 환경을 명시한 후보49통과를 보존하고 최종에 합산하지 않았다. 제품 소유권/현재성 검사는 완화하지 않았다.

감사 `/tmp/gp-vma-verifier-final.Dc8KPtId/audit-result.json` SHA `2d83510b92275a4dd041075abe5a465264b75da80fef98db4c215507ece5858c`는 최종 raw20·실제38·후보5와 초기 실패 기록, 직전 감사 및 도구161개 hash를 대조한다. SQL001..064·uv.lock·원본11/동결45·옛 signed Raw/Gap을 보존했다. 보존35DB·기존 DB에 접속하지 않았다.

## 다음 필수 개발·시험

**P1-O3/R2: 고정 제품 산출물의 전체 원래 capture loader/6hook 부착·실제 자기 VMA 표본·같은 Raw COMMIT 수용**이 다음이다. 이번 미부착6개 검사를 그대로 반복하지 않는다. 현재 설치/호스트/권한·global hook 영향을 재확인하고 필요 제품 공급은 기존 불변 산출물/설치·CAS 경로를 사용한다. 전체 원래 parent48link가 함께 적격인지도 확인해야 한다.

원래 `nvidia_open`의 성공 birth가 arm 이후 관측돼야 한다. 설치/arm 전에 열려 있던 actor FD를 나중에 찾아 채택하면 표본이 아니므로 사용하지 않는다. 실제 원래 사용자 생성/cut·file birth→mmap 진입/성공 또는 실패·open/close paired generation→동일 native seal/read·Raw COMMIT/현재성·miss/소유 정리를 확인하고, 실패/pending·clone 부모·opaque private/backing 미확인은 그대로 남긴다. 실패 mmap 관측을 성공 VMA/전체 FD-VMA 수용으로 바꾸지 않는다.

이후 독립 allocation/backing·GSP completion/end/fence·승인된 물리/제어/예산 위험 분리→동일 실제 LWS/GPU 비영 중앙 usage/release·원장·Credit 및 지원 다중노드→P2 같은 설치의 공식 offline/TLS/분리 DB/API/CLI/worker 사용자·복구 여정→P3 운영 공동 복구/동시/in-flight·최종 전수/runbook/RC를 완료한다. ACK/종료/timeout/합성 fixture나 새 tenant/SQL로 Unknown을 우회하지 않는다.
