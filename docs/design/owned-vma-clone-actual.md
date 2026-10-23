# 설치 제품의 실제 자기 CPU VMA clone 수명 검증

2026-10-23 · 실행 기준 `b36196ccf0205bba169b9453ec1b4e31c6bb6008` · v0.829 후속 · schema064.
[검증](../evidence/owned-vma-clone-actual-2026-10-23.json) · [현재 상태](status.md) ·
[기존 clone 계약](owned-vma-clone-lifetime.md) · [효과 전 거절 보정](vma-clone-effect-free-preflight.md).

## 이번에 진행한 필수 부분

직전 단계는 원래 DB/archive의 실제 healthy/RW3 복구와 보정 포함 후보의 관련475 검증이었다.
이번에는 아직 실제 수행하지 않은 **부모 VMA 정리 후 원래 fork 자식 생존/종료 경로**를 확인했다.
완료한 단일 VMA 검사를 반복하거나 같은 로컬 시험을 새 진척으로 집계하지 않는다.
중앙의 Unknown180·tenant 보호와 GPU quota2/2 때문에 새 사용자 실행을 우회 발행하지 않았다.
이 검사는 관측 actor를 fork하거나 원래 LWS/FD를 재채택하는 복구 기능이 아니다.

## 정확한 후보의 공식 비활성 설치

이미 승인된 Spark V6 전달·새 경로 설치와 hostPID/Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·
RO host root/RW platform-parent 범위를 대조했다. system namespace/현재 권한·node/helper UID·
새 boot/driver·완료 parent/Secret·core4를 검사하고 제품5개 UID/spec/image/Ready도 전후 비교했다.

- Spark node UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`, boot
  `1c87abbf-9d3a-4f78-b1d1-1a8e79b0b525`, driver580.178.04다.
  helper UID `5a209c69-1b17-49fe-bf2c-6e3d564e8750`는 같고 현재 restartCount3을 고정했다.
  과거 boot/restartCount2를 재사용하지 않았다.
- [직전 후보](p1-current-admission-and-corrected-candidate.md)의 source8f6d1f7·payload891을 사용했다.
  b36196c는 이후 문서만 바뀌었으며 packages/scripts/tests/lock SHA가 후보/원래475 시험과 같음을
  대조했다. 새 native/wheel 빌드를 반복하지 않았다.
- capsule `/tmp/gpf.VIDipszx/capsule-arm64/inputs.tar` 138567680바이트,
  SHA `34d6d91ffa7820d4aba8aa4e287e75b2ffefe9738ae4e659fe955692d262cfec`,
  manifest SHA `2993f992d29481d35de0905cc2be1a1d171098079e0168ed43173860df9aca0b`다.
- 공식 installer로 새 불변 prefix
  `/var/lib/gpu-platform/runtime-pilot-9f9ca35ea7527eae181bf51bc575b2de`에 **단회 설치**했다.
  제품wheel7/의존31/ARM native3·artifact45/payload891 SHA·ARM CLI27/핵심16 import·
  native 버전3/config dump·authority FD 없는 frontend의 예상 exit2를 검증했다.
  daemon·source·키·hook은 시작/생성하지 않았다. 중앙 API image/generation19는 변경하지 않았다.
- 원래29개 설치 manifest/parent 항목은 전체 집합으로 보존했고 새 prefix의 device66306/inode11665410을
  설치 뒤와 정리 뒤에 다시 열어 확인했다. 부분 설치를 채택하거나 결과 유실로 재설치하지 않았다.

임시 installer Pod UID `d85fa9ab-b31d-4135-b21b-6412e56931ac`와 deny-network policy UID
`9c8ea9eb-06f8-4cea-8287-f143e663682c`만 UID 조건부 삭제하고 실제 API 부재를 확인했다.
이2개는 삭제됐지만 새 prefix·기존 설치·개발 호스트 공급 산출물은 보존했고 stage mountpoint는 빈 상태다.
PVC/원문은 삭제하지 않았다. 설치/검사 스크립트는 검증용이며 P2 공식 사용자 여정 수용으로 올리지 않는다.

## 실제 단회 clone 결과

같은 prefix의 Python·설치 모듈만 `-I`로 실행했다. 모듈 overlay/자격/원문 전달은 없다.
단일 스레드/pidfd 호환성 거절은 GPU 매핑 효과 전에 검사하며 실제 원래 fork 직전에도 재검사한다.
`probe(..., clone=True)` 한 번으로 다음을 수행했다.

1. 자기 새 FD/root·16KiB sysmem의 준비 없는 mmap EINVAL 거절→정확 RM 문맥·READ-only CPU VMA 생성.
2. 원래 한 자식의 Ready와 생존 확인→부모 VMA/원래 RM Unmap/root/FD 정리.
3. **부모 정리 후 원래 자식 생존** 확인→고정 release→원래 자식 exit86·단회 wait·IPC 정리.
4. 외부 probe/driver exit0·원래 FD 집합3→3 복귀·boot/driver/prefix/current 전후 보존.

실제 report의 `original_fork_child_alive_after_parent_closed=true`와 `original_child_exit=86`을 수용했다.
자식의 명시 GPU ioctl/데이터 접근·GPU VA/channel/compute·reset·서비스 재시작은0이다.
상속 VMA/FD의 kernel 종료 효과가 없다는 뜻은 아니며, **원래 NVIDIA callback 관측·전체 backing/GSP
end·물리 반환/fence·source/S1·정산 권위는 모두 미수용/false**다. 부모 Free/Unmap 성공을 모든 별칭의
완료로 오인하지 않아야 한다는 실제 수명 차이를 확인한 것이다.

## 사후 중앙/저장소·증거 집계

제품5개 UID/spec/image/Ready는 설치 전→clone 후 같고 core4/완료 parent/Secret도 각 current에서
대조했다. 원래 DB/archive volume UID·active engine UID·설정3/ScheduledTrue/healthy/RW3를 사후 GET으로
확인했다. 이것은 데이터 전체 무결성·archive end-to-end·backup/RPO-RTO 시험이 아니다.

원래 TLS/API GET7·Kubernetes14명령 exit0·원래 tunnel 종료-15/driver exit0을 확인했다.
Credit as_of `2026-10-23T12:02:04.183761Z`에서 held180µC/charged0/exposure_blocked=true,
deployment ExecutionUnknown/revision6·quota6scope reserved2/cap2는 그대로다. GET을 admission 승인이나
물리 복구로 쓰지 않고 새 프로젝트/timeout/SQL 우회·기존 Unknown/Credit/slot 쓰기0을 유지한다.

설치/검사/저장소의 **389명령 exit0**, 사후API의14명령을 합해403명령 exit0이다.
원래15개 하위 job terminal·원래 pipeline session78597·사후API58048·저장소89202는 각각 exit0을
직접 회수했다. 공급/정리/clone 효과를 재발행하지 않았다. 감사524참조는 연결된 검증에 결속했다.
문서 편집 전 source4126파일 SHA는 동일하다. 이번 **신규 pytest 수집0/실행0/통과0·전체0·DB/새PG0**이며,
동일 제품/TEST SHA의 직전475는 과거 실행으로만 연결한다. ARM CLI/실제 probe/명령을 pytest에 더하지 않는다.
초기 sandbox 네트워크 차단은 서버 접촉 전 실패였으며 허용된 읽기 조회로 현재 helper를 확인했다.
보존35DB 접근/시작/migrate·SQL001..064/uv.lock/원본11/동결45/역사 Raw·Gap 변경과 source365 반출은0이다.
마무리 문서 검증에서 감사 SHA/524개 참조의 바이트·SHA와 추가 상대 링크23개/JSON을 확인했다.
원래4126파일 중 의도한10개 문서만 변경됐고4116개는 동일하며 새2파일도 설계/증거뿐이다.
diff/변경 범위를 검토했고 문서만 갱신한 뒤 pytest를 새로 실행하지 않았다.

## 다음 개발·시험

**P1-O3/R2:** 완료한 설치/자기 clone을 반복하지 말고 정상 admission 가능한 원래 source/FD 보유
전향 실행창과 독립 증거/구체 위험 분리를 확보한다. 이번 설치본의 같은 사용자/source/epoch/holder에서
post-arm file birth·부모/clone open-close를 실제 observer로 수집하고 S1/native seal/Raw COMMIT/
archive/headACK/유실·재전송·재시작/current에 결속해야 한다. 숫자 PID/FD·부재·새 boot·ACK·자기
probe를 대신 넣거나 새 source로 과거 Gap을 소급 증명하지 않는다.
적격 allocation/end/fence·비영 GPU 중앙 정산/지원 다중노드→동일 설치P2 공식 사용자 여정→
P3 지원 범위/공동 복구/RPO-RTO/동시·in-flight/최종 전체 회귀/RC가 남는다. **첫 배포판 미완료**다.
