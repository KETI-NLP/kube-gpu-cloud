# 원래 DMA-BUF getter·birth·file·exporter 수명과 사용자 backing 연결

2026-10-23 KST · 기준 `b882d65` · v0.829 후속 · schema064. [검증](../evidence/original-user-import-backing-lifetimes-2026-10-23.json).

P1-O3/R2의 원래 import 수명 연결을 구현했다. 기존 Root/cut·정밀 reference replay·BackingObligation·callback graph와 COMMIT/current/holder·중앙 관측/회계를 재사용했다. 새 sensor/hook/source·wire/API·SQL·회계기·물리 gate는 없다. **실제 GPU 독립 반환/fence·동일 사용자 LWS 비영 정산·첫 배포판은 미완료**다.

기존 [v0.793 사용자 import 수명 관측](original-user-import-lifetimes.md)과 실제 자기 SCM_RIGHTS 두 양상 증거는 그대로 보존한다. 이번 변경은 이를 반복하는 새 관측기가 아니라 원래 전체 getter/file 수명을 Root의 기존 backing 의무에 연결하는 파생 구현이다.

## 원래 객체·선별·공유 계약

[기존 backing 파생기](../../packages/agent/src/gpu_platform_agent/runtime_rm_user_backings.py)의 `FileLifetime`은 한 원래 task/file lineage 내부의 Birth·File·Buffer 객체를 그대로 참조한다. `ImportLink`는 원래 combined.Import와 getter를 보존한다. generation 집합/중복·epoch·원래 호출 task·creator 관계·정확한 bool·file/exporter 반환 관계를 사용자 선별 전 검증한다. 별도 capture·늦은 checkpoint·같은 PID/FD/주소·시간으로 연결하지 않는다. DMA-BUF/file 수명과 NVIDIA private NVFP 수명은 같은 숫자 ordinal로 합치지 않는다.

알려진 getter generation에만 그 원래 birth/file/exporter를 연결한다. getter가 birth 미관측이면 나중 birth나 최종 callback이 있어도 lifetime은 None이고 원래 미확인 이유를 유지한다. file release 반환과 exporter release 반환은 별도 flag다. 둘 모두 반환됐거나 resource callback이 모두 반환돼도 전체 FD/VMA·위임 종료·물리 반환을 선언하지 않는다.

여러 native origin이 같은 captured file generation을 가져오면 동일 FileLifetime을 공유하되 **기존 backing 의무는 각각 보존**한다. 새 file generation은 별개 수명이다. copied-policy 정밀 reference origin을 사용하며 legacy replay로 바꾸지 않는다. backing identity/전체 alias·FD/VMA·delegation·physical/accounting 권위는 계속 false이고 생성 인수로 올릴 수 없다.

[RootUserView](../../packages/agent/src/gpu_platform_agent/runtime_rm_user_tasks.py)의 `import_observations`는 외부/pre-cut/실패를 포함한 원래 모든 getter 관측을 유지한다. `Backing.import_observations`는 같은 origin의 연결을 참조한다. 외부 호출은 사용자 자신의 imports/import_lifetimes에 편입하지 않는다. failed native import의 알려진 file 관측도 버리지 않지만 성립하지 않은 backing을 만들지 않는다. import resource와 getter의 original invocation/origin이 맞아야 하며, 기존 obligation/alias interval·resource·native unresolved·descriptor와 다른 mode의 정확한 UserView 타입/필드는 그대로다.

## S1·전송·회계의 경계

기존 Raw COMMIT 뒤 선별 안에서 연결하며 원래 pidfd/cut/current/holder 전후 재검사를 재사용한다. 선별 직후 holder 상실은 새 사용자 뷰 없이 COMMIT Raw·Gap·정리를 보존한다. 종료 뒤 알려진 Raw/뷰 재사용은 새로운 birth나 현재성/재실행 권위가 아니다. 서명·원문·head/ACK·현재 권한/CAS/멱등성·불변 이력·중앙 usage/release/원장/Credit 경로는 바꾸지 않았다.

새 known-file 원문은 설치 fixture 두 모드에서 로컬 publisher→API(TestClient)→새 /tmp PostgreSQL→archive verify/export→ACK를 통과했다. signed chunk/복원 Raw의 정확한 bytes와 원장·예약·quota·비영 Credit hold 전후 동일성을 검증했다. hold는 **별도 합성 실행**의 보호 회귀이며 같은 실제 GPU 실행의 사용량 정산 수용이 아니다. 실제 TLS/mTLS 네트워크 전송은 0회다.

## 실제 Spark 읽기 전용 적격성 확인

기존 승인 root helper의 UID/spec/image/container/restart와 cluster/node/boot·현재 exec 권한을 전후 대조해 고정 함수명만 available_filter_functions에서 읽었다. boot `740756ad-e5bb-4547-8f43-85c3dba85604`·driver `580.178.04`·ARM64/초기 PID namespace를 확인했다. 명령29개/원래 remote exit0이며 주소·비밀·자격·기존 민감 관측 원문은 반출하지 않았다.

- `nvidia_mmap`·`nvidia_vma_open`·`nvidia_vma_release`: 각각 정확한 [nvidia] 목록 항목 1개다.
- `nvidia_mmap_sysmem`·`nv_alloc_release`: 정확한 목록 항목 0개다. 함수 자체 부재나 권한 부족으로 단정하지 않고 해당 이름을 그대로 attach하지 않는다.
- 실제 BPF/perf 생성·VMA 표본 수집·GPU ioctl·새 권한/Pod·서비스/driver/노드/DB/Unknown 변경은 0이다. 현재 kernel ABI/BTF/layout·세 함수 attach 성공과 전체 매핑 완전성은 **미검증**이다.

보존된 580.178.04 원본 `kernel-open/nvidia/nv-mmap.c` 검토에서 초기 sysmem mmap은 usage_count를 별도로 올리고 실패 시 되돌린다. peer_io 분기는 private가 NULL이고 VMA 동작이 NOP이며 같은 count를 쓰지 않는다. NUMA 분기도 있고 VMA release 뒤 부모 file의 deferred free가 남을 수 있다. 따라서 목록의 세 함수나 open/close 합계 0만으로 전체 VMA·물리 반환/fence를 증명할 수 없다. 원본 파일 hash는 private 감사에 보존했다. 버전 문자열 일치를 private 구조체 offset/실행 ABI 검증으로 확대하지 않는다.

## 실제 시험·보존·검토

고정 소스4052파일의 관련 **281수집/281실행/281통과**(신규40/기존241)·843phase·JUnit1918.756초·실패/오류/skip0·기존 Starlette 경고2·원래 pytest/driver exit0이다. 정확한 범위는10개 전체 TEST 파일과 별도1파일의 parametrized 함수1개/4case, 총11파일이다. 소스 전후 동일·새 /tmp PostgreSQL fixture teardown 성공/pidfile0·전체 프로젝트 수집/실행0이다.

신규34는 알려진 birth·file/exporter의 서로 다른 반환·외부/pre-cut 호출·creator와 사용자 선별 분리·늦은 birth 채택 거절·공유 file/별도 native origin과 새 generation·실패 import·정밀 policy·변조/누락/중복 typed graph·4독자·새 decoder process다. 신규4는 두 설치 모드의 같은 COMMIT·종료 뒤 알려진 원문 재사용과 선별 직후 holder 상실의 Raw/Gap 보존/새 뷰 없음이다. 신규2는 새 known-file 원문의 로컬 API/archive/ACK와 비영 hold 보존이다. 기존 task/file/buffer CAS·재사용/재시작·Root/callback/backing·derived cut/import·응답/ACK 유실/중복/철회/keyless restart를 회귀했다.

kernel/GPU/OCI/source/counter boundary·privileged-current/holder 상태는 TEST 어댑터다. 실제 로컬 구현/파일·SQLite outbox·새 DB/API TestClient/archive·thread/새 process와 실제 Spark 읽기 조회를 구분한다. 실제 VMA 수집/attach·GPU/LWS 비영 정산·실제 TLS/mTLS 전송·제품 설치/rollout은0이다. DB149/Unknown180 지문은 이번에 재조회한 것이 아니며 과거 검증 이력으로 남긴다.

후보66수집/66실행/66통과는 최종281에 합산하지 않는다. 후보116자료와 실제 조회35자료를 보존했다. 감사 `/tmp/gp-user-imports-final.tbLWXunf/audit-result.json` SHA `3a5d4401027a97da40e1548a837a87076844da6f539a802a468142105e6573a5`·raw916·직전729/도구161 보존을 확인했다. SQL001..064·uv.lock·원본11 hash/동결 자료·옛 signed Raw/Gap·보존35DB 변경/접촉0이다. 테스트한 code/TEST bytes를 보존한 채 Ruff/format5파일·mypy2모듈·요구268행/원본11hash/문서 링크를 검토한다.

## 다음 필수 개발·시험

다음 P1-O3/R2는 목록에서 확인한 공개 VMA 세 지점의 실제 ABI/BTF 적격성과 초기 mmap·peer_io·NUMA·지연 해제 분기 계약을 확정하고 원래 generation 수집/연결을 구현·시험하는 것이다. FD 전달/재사용·누락/실패·CAS/현재성/holder 상실·재시작을 검증한다. 이어 독립 backing/GSP completion/end/fence·승인된 물리/제어/예산 분리→같은 실제 사용자 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 완료 getter/file 연결·미지원 hook/ALL/서비스 중지·방향 재승인·새 tenant/SQL Unknown 우회를 반복하지 않으며 첫 배포판은 미완료다.

공개 목록 항목을 전체 VMA/FD·위임·독립 backing 또는 물리 반환으로 승격하지 않는다. 새 수집 전 현재 환경·kernel/module ABI·기존 승인 대비 추가 hook/host 영향 범위를 확인한다. 미확인 private offset을 추정하거나 이전 Gap을 소급 수리하지 않는다. 완료한 자기 SCM_RIGHTS 두 양상·Root/reference/backing/callback/getter 연결과 기존 서비스 정상 원복은 다시 개발/승인 대기로 등록하지 않는다.
