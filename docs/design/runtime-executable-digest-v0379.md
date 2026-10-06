# v0.379 — 원래 실행파일의 fresh 전체 해시와 bounded 메모리

2026-10-06 KST, 기준 `ea194e0`, DB schema062.
[검증](../evidence/runtime-executable-digest-v0379-2026-10-06.json).

## 범위와 유지 계약

v0.378 계측은 원래 kernel inspector의 전체 ELF 읽기/해시 비용을 보여줬다. 이번 변경은
`scoped_runc.executable_sha256`에서 매번 원래 FD의 전체 bytes를 SHA256에 순차 반영하며,
`runtime_cri_peer.ShimIdentity._inspect`만 이를 사용한다. cache/mmap/seek/부분 sampling이 없다.
기존64KiB chunk·최대 크기+1 sentinel·전후 정확한 file identity·전체 길이·ELF prefix를 유지한다.
합법적인 짧은 read 여러 개에 걸친4-byte prefix도 완전하게 검증한다.

공유 `_validated_file`은 기존 regular/소유자/권한/nlink1 및 명시된 완전 sealed executable
memfd(nlink0, WRITE/GROW/SHRINK/SEAL 모두) 검사를 그대로 사용한다. 일반 삭제 파일의
F_GET_SEALS OSError도 기존과 같다. 기본 private config/data용 `file_bytes`는 전체 bytes를
반환하는 기존 계약을 유지하며 비ELF data를 거절하거나 반쪽 flag에 sealed memfd를 허용하지 않는다.
원래 boot/stat/start ticks/UID·GID/Tgid/cgroup/namespace/pidfd의 전후 현재성 검사는 그대로다.

제품 CRI IO10초/Control5초/Go metadata60초·절대 기한/현재 권한/lease/CAS/native·불변 이력·
중앙 usage/release·원장·Credit 경로는 변경하지 않는다. 새 권위/회계/재접속·replay/취소·Unknown/
Credit/중앙 slot 해제는 없다. 해시/메모리 개선은 allocation/fence/물리 반환의 증거가 아니다.

## 진단과 측정의 한계

처음 새48건은46 통과/2 실패였다. 삭제된 ordinary file의 기존 F_GET_SEALS OSError를 TEST가
NativeTransportError만 기대한 오류다. 제품 예외 계약은 변경하지 않고 해당 TEST만 보정했다.
보정52/52·추가 실제 kernel memory 포함53/53·새 wheel-only53/53은 별도 결과다.
private TEST interpreter에만 이전 commit의 inspector를 로드한 첫 sandbox baseline은 kernel
신원 거절로 실패했으므로 메모리 red 증거가 아니다. 같은 실제 host의 baseline은 원래 inspector
성공 뒤 peak16,946,443 bytes가1MiB 한계를 초과해 실패했다. 두 결과와 원래 XML을 보존한다.

17,657,386-byte 고정 TEST artifact의30회 교차 측정에서 기존 full-buffer median0.037730초,
완전 검증 제품 helper0.034861초였다. 따로 측정한 tracemalloc peak는36,090,157 대131,923 bytes다.
pre-check 없는 초기 prototype 측정은 완전 검증 제품 증거에 사용하지 않는다. 이 microbenchmark는
전체 pipeline/actual 지연 적합성/과거 Finish·최초 Publish의 원인 해결을 입증하지 않는다.

## 최종 검증과 다음 필수 작업

최종 고정1,212 source/관련19파일의 비중복316+95+162는 **573 수집/실행/통과**·실패/오류/
skip0·원래 세 Popen exit0(630.615초)다. log/XML/terminal·56개 private reference SHA와 own
fixture process 잔류0/signal0을 확인했다. 문서 선행 검사는 아직 생성 전인 evidence 링크로 실패했고,
evidence 생성 후 최종 검사와 구분해 보존한다.
초기/설치/이전 결과를 최종에 합산하지 않는다. 전체399파일9,852는 수집만이며 전수 통과가 아니다.
제품 mypy515·Ruff/format1,043·SQL/lock63·원본11·동결45·native62·역사 원문을 확인했다.
새 offline7/31/27/591의 공식 로컬 API/CLI/worker 재시작6·fixture 원장/Credit 정산·로컬 dump/
restore·후보 snapshot 일치·닫힌 disposition gate는 모의 runtime/합성 외부 증거다. actual P2/P3/
RPO/RTO/RC가 아니다. 보존35DB 시작/migrate·actual 접촉·host/network/RBAC/DB/Unknown 변경0다.

actual image350/payload9b8e9c8/pair365 및 마지막 중앙 v0.375 11:35:49 UTC 적격0/Unknown1은
이전 이력이다. 새 조회/복구 완료로 올리지 않는다. 추가 NET Pod 생성의 자동 검토 거절을 우회하거나
승인된 동일 host 조합을 반복 질문하지 않는다.
다음 **P1-O3**: 제품 CRI10/Control5/metadata60의 전체 지연 비용·부하/실패/경쟁/재시작 검증과
과거 Finish/최초 Publish 원인 → 원래 적격 독립 source/Owned/current 중앙 복구·허용 actual CNI/
caller/service/lease/native/OS → same actual CPU/GPU 독립 authority·비영 중앙 정산/멀티노드 →
동일 offline P2 공식 사용자 여정 → actual P3/RPO/RTO/고정 RC 전수다. Unknown/새 DB·tenant
우회·선택 기능 없음·첫 배포판 미완료를 유지한다.
