# 원래 VMA 불확실성과 joint S1의 main 통합

2026-10-24 · v0.829 / schema064.
[검증](../evidence/joint-vma-main-integration-2026-10-24.json).

## 완료한 로컬 구현·병합

main의 원래 불확실성 보정0707f77d 위에 같은 Git 후보 f25339f5(joint VMA/S1),
7fdad77d(실제 공개 ABI), 2e2608f0(순수 해석 현재성 경계)를 통합했다. 충돌은 기존
`VMAUserView.vma_mmap_unresolved/vma_callback_unresolved` 이름과 원래 두 tuple을
보존하고, 별도 `JointVMAUserView.mmap_unresolved/joint_unresolved`를 유지해 해결했다.
호환 alias나 중복 tuple·새 source/회계기를 만들지 않았다. 기존 신규15개 시험도 보존했다.

[joint 계약](original-vma-joint-s1.md)의37frame/355856byte/58link·같은 native seal/actor/
S1/Raw COMMIT/제한 user view를 재사용한다. 기본35frame/54link·기존 callback bytecode4개
골든·원래 객체 identity/독립 clock·누락/pending/Gap/current는 유지한다.
[순수 해석 보정](joint-vma-pure-decode-scope.md)은 실제 current 전후 재검사와 같은 PID/thread/활성 프레임에
한정하며 권한·서명·journal 상태 cache가 아니다. 모든 physical/accounting/complete 권위는
false다. 중앙 usage/release·원장/Credit·CAS/멱등성/불변 이력/원자 감사 경로는 그대로다.

## 실제 실행한 통합 회귀

원래session83433/PID3957418의 **18전체파일514수집/514실행/514통과**·1542phase·
pytest/driver exit0·JUnit1852.772초·경고2다. 시험 중4151파일 SHA는 전후 동일하며
종료 뒤 소스 변경 전에 단회 감사했다. 이전495·463·149는 각각 다른 source의 이력으로
합산하지 않는다. 통합 전 원래495 감사와 커밋을 먼저 완료했다.

단위 VM/원형/shape/CAS/세대 재사용·NULL/pending/늦은 반환·cold parser/프로세스·철회/
thread/PID/만료, 원래 VMA S1 전체8개와 joint S1 전체4개, 공식 FIRST/template/v3 ALL,
로컬 API/archive/ACK 유실·재전송/keyless outbox 재시작·부분 철회/비영 Credit hold 보호·
동시 중복/불변 receipt를 검증했다. 이 합성 source와 실제 사용자 source를 혼합하지 않는다.
새 `/tmp` PG fixture1은 종료/정리·잔여0이며 S1 합성 SQLite는 별개다. Ruff/format32파일·
mypy15모듈·diff 통과다. 경고는 기존 FastAPI/Starlette·anyio deprecation2개다.
전체 프로젝트 전수 수집/실행0·이번 실제 cluster/GPU/BPF/host/설치 변경0이다.

감사 `/tmp/gp-combined.zxrMed24/audit-result.json` SHA
`273694853730048fc9af91780eb07a4d53a918ed799cd6613503bb13a2f9f9f9`는31참조의 원래
terminal/phase/JUnit/source·정적 검사·이전 감사·공급 입력을 결속한다. 시험 완료 후 변경은
이 통합 기록 등 문서뿐이며 제품/TEST SHA는 검토에서 재대조한다. 관찰 명령1회가 자동 권한
검토 시간 초과로 응답하지 않았으나 읽기 전용 단회 재시도는 성공했다. 시험 중단/재시작0이다.
별도 최초 비동기 계측 SIGSEGV 원인 미확정/통과0 이력은 순수 해석 문서에 그대로 남겼다.

## 실제/공급 경계·다음 개발과 시험

기존 공식 `source_payload`/`frontend_inventory(whole=True)`로 **894payload**와 동결 lock을
대조했다. payload SHA는
`0400295be08939c0e6cb0d407b1bbf7fc3802e2c0b2bae0c15922a9230a5e60e`, 새 content prefix는
`/var/lib/gpu-platform/runtime-pilot-0400295be08939c0e6cb0d407b1bbf7f`다. 이는 입력 목록일
뿐 새 native pair/캡슐/중앙 image 빌드·설치 성공이 아니다. 기존 prefix를 파일 overlay로
덮거나 역사 Raw를 새37frame으로 재라벨링하지 않는다. 실제 dup/free 공개 ABI의28명령
성공은 [그 증거 수준](original-vma-joint-s1.md)의 이력이며 attach/물리 권위가 아니다.

다음 **P1-O3/R2 개발**은 적격 독립 backing/allocation/공유·위임/pool/deferred/GSP/end/fence
backend다. 부분 VMA/census/quiet·API404/Pod 종료/boot ID/fixture를 이를 대신할 권위로
올리지 않는다. **다음 검증**은 정확894 같은-release offline/native/중앙 새 모드 공급과
현재 권한/UID/boot/ABI·추가 node-global4지점 영향의 기존 승인 범위 대조 뒤, 같은 실제
사용자/source/S1/Raw/archive/headACK/재전송/재시작/current·독립 증거·비영 중앙 GPU 정산/
다중노드다. 단독 metadata/ABI 반복으로 대체하지 않는다. 이어 동일 설치P2 여정→P3 실제
공동 복구/무결성/RPO-RTO·최종 전체 회귀/RC다. 첫 배포판은 아직 미완료다.

workstation2 uncordon·원래 DB/archive RW3는 이미 완료된 이력으로 반복하지 않았다.
보존35DB·SQL001..064·uv.lock·원본11/동결45·역사 Raw/Gap·source365와 Unknown/Credit/slot을
보존했다. Unknown을 SQL/timeout/새 프로젝트로 우회하거나 모든 역사 Unknown=0을 새 종료
조건으로 만들지 않는다. 목표 축소·새 프로젝트/git init·push/PR·agent 사용0이다.
