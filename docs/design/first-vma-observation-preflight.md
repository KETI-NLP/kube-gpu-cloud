# 공식 VMA 관측 진입과 예약 전 공개 ABI 검사

후속 현재: [ARM891 offline 후보·startup 봉인](vma-offline-startup-candidate.md)에서 정확한 후보와 공식 packet 전달 경계를 검증했다. 사전검사 스크립트는 host capsule의 설치 파일이 아니라 현재 코드/SHA로 startup packet에 봉인한다. 아래 구현/303시험은 유지하며 실제 operator packet 전송·source/S1/GPU 수용은 여전히 미완료다.

2026-10-23 KST · 기준 `6b47017` · v0.829 후속 · schema064.
[검증](../evidence/first-vma-observation-preflight-2026-10-23.json) ·
[기존 v2/v3 분리](first-observation-preflight.md) · [현재 상태](status.md).

## 발견한 공식 연결 결함과 수정

하위 compiler·capture·S1·중앙 parser는 이미 명시적인 VMA history를 지원한다.
하지만 공식 `runtime_first_driver_probe.probe_template()`의 관측용 v2 분기는
Root-Free만 허용했다. 따라서 올바른 VMA template도 실제 metadata 조회 이전에
`FirstDriverALLReadabilityRejected`로 거절됐다. 새 회귀1건으로 수정 전 실패를 재현했다.
이는 현재 Kubernetes 권한 부족이나 새로운 GPU 드라이버 문제가 아니다.

기존 전체 `prepare_template()` 검증·detached 입력·GPUMap scope·current 검사 뒤,
명시 v2에서 기존 Root-Free와 **기존 VMA profile 두 개만** 허용한다. 다른 history를
일괄 허용하거나 v3 실패를 v2로 바꾸지 않는다. v2의 driver/release_sources 혼합은
전체 compiler가 계속 metadata 조회 전에 거절한다.

같은 `_capture_preflight()`에서 VMA가 명시된 경우에만 기존 GSP/target compatibility 뒤
기존 `_context(boot, current, driver=True)`와 `public_layout(original)`을 재사용한다.
원래 PID/TID·root·host PID namespace·boot·driver와 고정 compiled/loaded module,
공개 BTF/type/offset·세 VMA 함수의 정확한 목록을 다시 확인한다. 반환 layout은 정확한
기존 `LAYOUT`과 같아야 하며 읽기 뒤 원래 current를 재검사한다. 실패/철회/다른 layout은
positive 결과·ALL fallback·새 capture를 만들지 않는다. 다음 호출도 실제 검사를 반복한다.

기존 target readability 결과는 변경하지 않고 복사본에 선택 history와 공개 layout만 붙인다.
이는 로컬 사전검사 보고 필드이며 source 인증·Begin/Ready·native 실행·quiescence·물리 반환·
정산 권위가 아니다. 실제 capture는 기존과 같이 map/hook 생성 전에 공개 ABI를 재검사한다.
새 execution/profile/wire/API/SQL/회계기는 없다. Root-Free는 새 VMA 검사를 실행하지 않는다.

반환용 v3에도 명시 VMA의 ABI 검사를 먼저 적용하지만 그 뒤 **기존 정확한 NVML ALL**이
여전히 필수다. AST 대조에서 `_capture_preflight`와 `probe_template` 외 함수·상수·
isolated child 원문은 동일하다. source 조립·allocation/end/fence·원래 claim/holder·
signed journal/CAS·usage/release·원장·Credit 경로는 변경하지 않았다.

## 실제 실행한 시험과 실패 이력

안정화 source4107의 관련13개 전체 TEST 파일 **303수집/303실행/303통과**
(신규20/기존283),909 phase·JUnit606.504초·원래 pytest/driver exit0,
실패/오류/skip0·기존 경고2다. 전후 source SHA는 같다. Ruff/format/mypy·문서/원본11 hash·
diff 검사5개도 exit0이다. 전체 프로젝트 수집/실행0·DB 시험/새 PostgreSQL0이다.

새20건은 전체 VMA template→공식 source 조립→기존 preflight, 정확 ABI/소유 context/current
실패와 철회, 재호출의 fresh 검사, v2 반환 입력 혼합 거절, v3 ALL 필수/실패 비전환,
원래 보고 불변·Root-Free 비회귀를 검사한다. 양성 host metadata 포트는 **TEST**다.
기존 S1/사용자 holder·Raw COMMIT/응답 유실/Gap·전송 계약과 bootstrap 복구도 회귀했다.
로컬 원래 journal/프로세스와 합성 native/VMA 입력이며 실제 사용자 클러스터 수용이 아니다.

수정 전1건 실패와 중간76통과는 별도 보존/합산0이다. 일반 `.venv` Python으로 확장 회귀를
시작한 회차는303수집/287실행·통과/16 setup 오류·exit1이었다. 사용자 소유 실행파일을
원래 kernel process로 읽는 엄격한 검사가 거절했다. production 검사를 낮추거나 실행파일을
chown하지 않고 기존 root-owned devsafe Python으로 위303건을 다시 검증했다.
중간 mypy의 Optional dict narrowing 오류는 기존 check 뒤 명시 assert로 보정하고
보정된 코드 전체 관련 시험을 다시 실행했다. 초기 format 거절도 보존했다.

감사 `/tmp/gp-vma-preflight.mQsaBTJu/audit-result.json`
SHA `ef0ff32abcd3da22da64bb3ff27ced4a68e1593a09f8c487e521ddd24e4fa3d0`는
61개 원문 참조와 collection/JUnit/phase/원래 종료코드·source/AST 대조를 결속한다.
보존35DB·SQL001..064·uv.lock·원본11/동결45·기존 서명 Raw/Gap·Unknown/Credit/slot을 보존했다.
실제 cluster/host/GPU/source 작업·source365 반출0이며 **보정 코드를 담은 실제 startup packet 전송 미수행**이다.

## 다음 필수 개발·시험

P1-O3/R2의 다음 단계는 이 공식 진입 보정을 포함한 정확한 frontend/산출물과 실제 operator 입력을
원래 prospective 실행창에 결속하는 것이다. 현재 권한·원래 보유 객체 또는 적격 독립 allocation/fence·
구체 위험 분리를 확인하고 arm 뒤 새 file birth·mmap/clone/open/close를 같은 사용자/source/epoch/holder,
native seal·Raw COMMIT/archive/head/ACK/유실/재전송/current까지 실제 수용한다.
만료 reader 갱신·새 source/project·단독 helper 통과로 옛 Gap/Unknown을 대체하지 않는다.
완료된 중앙 VMA parser/CPU CAS는 자동 반복하지 않는다.

이어서 적격 backing/GSP end/fence→같은 실제 LWS/GPU 비영 중앙 정산·지원 다중노드→
P2 동일 설치의 공식 API/CLI/worker 사용자·복구 여정→P3 공동 복구/동시/in-flight·최종 전수/RC다.
관측용 v2의 준비 통과를 반환용 v3의 수용으로 바꾸지 않으며 **첫 배포판 미완료**다.
