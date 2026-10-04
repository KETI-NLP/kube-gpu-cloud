# Runtime imports 제한 읽기와 로컬 검증

2026-10-04 KST, 기준 `16c9204`, 증분 v0.277이다. [검증 기록](../evidence/release-pilot-runtime-import-read-v0277-2026-10-04.json),
[최신 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.
P1-O3의 추가 읽기 응답을 기다리는 동안 실제 읽기에 필요한 한도·비밀 제외·경합 처리를 구현했다.
이번 actual cluster/host 접촉은0이며 로컬 수집 성공을 승인·native 설정 적용·fence·정산으로 바꾸지 않는다.

## 읽기 계약

`scripts.inspect_release_pilot_runtime_imports`는 명시한 absolute 디렉터리 하나만 읽는 로컬 CLI다.
호스트 수집 daemon이나 새 observer·allocation authority·회계기가 아니다. 원격 전송/exec·socket·재귀 imports·
containerd merge/migration·설정 변경을 실행하지 않는다. 실제 사용 전에 별도 현재 대상/권한/승인 대조가 필요하다.

모든 path component를 directory FD와 `O_NOFOLLOW`로 연다. 각 이름은 부모 FD에 상대적으로 다시 확인한다.
마지막 디렉터리만 없으면 `Absent`이며 중간 경로 부재/접근 불가를 같은 증거로 취급하지 않는다.
`Absent`나 파일0개는 설정 목록 관측일 뿐 GPU 반환·재실행 차단 증거가 아니다.

목록은 최대256항목, 선택한 `*.toml`은 최대32파일·각1MiB·합계4MiB다. 그 밖의 이름은 읽지 않는다.
파일은 no-follow/nonblocking·regular/single-link이며 mode/owner/group/device/inode/size/link/mtime/ctime를
읽기 전후 비교한다. 모두 읽은 뒤 디렉터리 metadata/목록·앞서 읽은 각 파일·부모 경로 identity도 다시 확인한다.
ancestor의 관련 없는 mtime 변화까지 성공 조건으로 요구하지 않고, 경로 교체는 거절한다. FD는 실패 때도 닫는다.
일반 읽기의 atime 변화는 가능하며 검사하지 않는다.

`capture(directory)`의 원문 bytes는 내부 메모리 반환값이다. 민감 입력이므로 출력·파일 저장·첨부하지 않는다.
공개 `inspect`/CLI는 파일명/경로/원문 없이 정렬 index·원문 SHA/길이·안전한 fragment projection만 반환한다.
registry 비밀·임의 값·nested import 경로·native 오류/parser 상세는 공개하지 않는다.
전체 SHA는 바이트 대조용이지 host 신원이나 외부 권위의 인증이 아니다.

기존 root parser/projection을 공유한다. root의 명시 version3·nonempty/SHA 계약과 출력은 유지했다.
별도 `project_import`는 empty/주석-only 및 version 생략·0..3의 원래 SHA/길이/선언 version을 보존한다.
version3이 아니면 `native_version_migration_unresolved=true`다. 이를 v3로 변환하지 않으며 effective 설정을
합성하지 않는다. legacy table/default/merge의 실제 의미는 native 적용 검토에 남는다.
공개 계약은 imports 읽기 결과, fragment 선언, 기존 root 검사를 분리한다.

## 시험 결과

신규49·최종5파일 수집/실행/통과214/214/214·9.15초·exit0·실패/오류/건너뜀0·경고2다.
전체6,251은 수집만이며 선행137/214통과를 더하지 않는다. 초기 mypy2오류는 tuple/list annotation을
보정했고 최종 Ruff/format4·mypy2는 통과했다. 새 DB나 native cluster/GPU 시험을 시작하지 않았다.

실제 로컬 filesystem에서 한도/empty/hidden fragment·정렬·invalid version/TOML·비밀 제외·경로 shape,
symlink/부모 symlink/hardlink/FIFO/디렉터리 거절, 읽는 중 content/mode/link/삭제/추가/파일·디렉터리·부모 교체,
나중 파일 읽기 중 앞선 파일 변경, absent 경로의 출현을 시험했다.32동시 reader는 같은 결과이며 native CLI2회
재시작과 malformed 입력 거절·반복 성공/실패의 FD 누수0을 확인했다. 이 native CLI는 개발 호스트 프로세스이지
노드 containerd 또는 실제 집행기가 아니다. 기존 root93건도 최종 cohort에 포함했다.

SQL/lock63·원본11·동결45·package v0.263·actual image v0.259/schema062와 중앙 경로를 보존했다.
보존35DB·managed DB·source/key/outbox/Gap·Unknown·제품/runtime/PSA/RBAC/GPU 변경0이다.
새 network 요청·클러스터 객체·token 갱신·host exec도0이며 마지막 actual 현재성은 v0.276을 따른다.

## 다음 실제 작업

[이전 실제 root 조회](release-pilot-user-runtime-scope-v0276.md)가 확인한 정확한 추가 후보는 두 노드의
`/var/lib/rancher/rke2/agent/etc/containerd/config-v3.toml.d/*.toml`이다. 이 추가 읽기의 응답은 아직 없다.
기존 질문을 반복하지 않고 pending 범위를 유지한다. 로컬 CLI나 코드의 false flag를 권한 요청/승인으로 삼지 않는다.

범위 확정 뒤 현재 cluster/node/boot/helper UID·exec 권한을 다시 확인하고 제한된 메모리 읽기를 수행한다.
원문/비밀 출력·저장·다른 imports·socket·host 설정/GPU/DB/Unknown 변경은 제외한다. 이후 native 적용과 독립
allocation/fence/기한/모든 generation 반환·LWS 전체 현재성·같은 실행의 기존 중앙 비영 정산으로 잇는다.
지원 GPU 다중 노드·동일 설치 P2/P3·source 고정 RC 및 첫 팀 사용 배포판은 미완료다.
