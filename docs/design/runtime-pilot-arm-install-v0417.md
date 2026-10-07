# v0.417 — 실제 Spark ARM64 완전 offline 설치

검증 증분 v0.417, 제품 소스 `ec41477dd7782d706277990aa3dd8bc29a5e51c2`/v0.416/schema062.
[검증](../evidence/runtime-pilot-arm-install-v0417-2026-10-07.json),
[현재 상태](status.md), [이전 workstation 설치](runtime-pilot-fresh-install-v0416.md).

## 필수 ARM 설치 조건을 실제로 충족

직전 두 architecture ELF 컴파일과 workstation 설치만으로 ARM 실행을 수용하지 않았다.
이번에는 기존 공식 preparer/stdlib installer를 수정 없이 사용해 Spark에 architecture-complete
입력을 설치했다. 제품/scripts/tests/API/lock의 1,286개 SHA는 직전 고정 소스와 동일하다.
7제품 wheel은 직전 검증본을 재사용하며 현재 source payload625와 대조했다. 새 제품 image rollout은 없다.

변경하지 않은 `uv.lock`의 URL/버전/크기/SHA에 맞는 ARM Python3.12 dependency31과
uv0.12.15를 개발 호스트의 새 `/tmp`에서 준비했다. 기존 pure wheel은 대조해 재사용했다.
다운로드는 개발 호스트의 lock-pinned PyPI artifact에만 해당하며 설치 클러스터에서는 다운로드하지 않았다.
uv wheel SHA와 추출한 ELF의 ARM machine183/SHA를 별도 기록했다. lock/기존 wheelhouse를 고치지 않았다.

Spark의 현재 original helper UID에 해당하는 **Ready sandbox**를 CRI GET으로 확인하고
기존 pause의 root index·선택 ARM manifest·config·layer4개를 containerd content GET으로 읽었다.
네 blob이 모두 기존 host에 있었으며 이미지 pull/import/unpack/repair나 공개 layer 다운로드는 없다.
현재 sandbox 재조회는 이미지 입력의 결속이지 GPU allocation/fence 권위가 아니다.
root digest는 `74c424…a893`, ARM config는 `7d46a0…850e`다. AMD config와 구분한다.
현재 blob으로 새 로컬 OCI tar를 만든 뒤 기존 full image verifier로 manifest/config/tree/User/Entrypoint를 대조했다.

현재 native 입력67과 동일한 v416 same-overlay build의 ARM daemon/shim 쌍을 사용했다.
기존 v1 capsule은 다른 host의 이미 설치된 v1을 덮어쓰는 계약이 아니다. Spark의 해당 출력 부재를
현재 검사한 뒤 Spark에만 최초 `/var/lib/gpu-platform/runtime-pilot` 설치를 허용했다.
workstation v1/v2 실패/v3 ready와 Spark 원래 bpffs/private pin은 변경하지 않았다.

## 현재 승인과 실제 영향

cluster UID·subject `user-25cp2`·system/product namespace UID·두 node UID/boot/Ready·original helper
UID/image/mount와 create/exec/delete 권한을 실제 단계마다 다시 검사했다. Spark regular
`/usr/bin/python3.12`는3.12.3, SHA `eb5ade…b76e`이고 symlink를 설치 입력으로 넘기지 않았다.
platform-parent device66306/inode11010780/root0755·mount3484/private163292026을 유지했다.

같은 승인 조합으로 system namespace에 cached ARM toolkit image의 Never-pull 임시 Pod 하나를 만들었다.
server dry-run 수용 뒤 actual UID `2c9c5d24-b4c9-4282-ab91-6b8bb7c3ba98`를 기록했다.
hostPID/root/Unconfined/RuntimeDefault/ALL drop+SYS_CHROOT·SYS_PTRACE·SYS_ADMIN,
RO host root·RW 정확한 platform-parent이며 privileged/hostNetwork/SA token/GPU request는 없다.
bounded256Mi emptyDir staging과127,907,840-byte capsule·독립 SHA의 stdlib installer만 사용했다.
긴 source URI 대신 짧은 명령·bounded stdin/O_EXCL/길이/SHA/fsync를 사용하고 재전송하지 않았다.

설치는 한 번 실행해 exit0이었다. prefix device66306/inode11010840/root0700,
Python inode11010891, manifest `1487d4…19e6`이다. source/키/journal/schema/회계기를 만들지 않았다.
기존 중앙 usage/release·원장·Credit/current/CAS/멱등/감사를 그대로 유지했다.
actual create1/UID 조건부 delete1, 새 host install prefix1·emptyDir placeholder1·전용 Python/cache/tmp가 영향 범위다.
설치 원문/Python은 보존했고 placeholder는 Pod 정리 뒤 남는 빈 host directory다. 정확한 최종 storage byte는 미측정이다.
ordinary runtime/CNI/unit/RBAC/Secret/managed DB/보존35DB/GPU·기존 Unknown 변경0이다.

## 검증 결과와 실패 이력

실제 설치본의27entrypoint 도움말·625제품 payload·원래 image 검증이 통과했다.
ARM containerd `--version`, shim `-v`, uv `--version`이 각각 exit0이지만 daemon serve가 아니다.
같은 Known Pod의 readback과 UID 조건부 정리 뒤 original helper RO readback이
44파일 SHA/mode/owner·625payload·prefix/Python inode·version 결과에서 정확히 같았다.
이것은 installer Pod 소실 뒤 설치 보존이며 host reboot/전체 runtime owner crash 수용은 아니다.
마지막 두 host RO 검사는 workstation 원래 세 설치/실패 prefix의44SHA·inode,
원래 부분1868683/mount4635/private170930924와 Spark mount3484/private163292026을 대조했다.
system Pod0·두 runtime-custody 부재 표본은 GPU 반환이나 Unknown 해제 권위가 아니다.

처음 두 RO preflight는 Rancher mirrored-pause 이름을 놓친 필터에서 실패했다.
두 읽기 사이에 ctr 경로를 명시화했지만 경로 오류가 실패 원인이었다고 보고하지 않는다.
첫 image 검사는 같은 UID의 전체 sandbox가 하나이고 Ready일 것을 요구해 거절됐다.
현재 Ready sandbox만 선택한 다음 읽기와 최종 수용을 구분하며 앞선 실패 log는 보존한다.
당시 세부 sandbox 개수/상태는 별도 기록하지 않았으므로 정확한 값이나 변경 원인을 소급 보고하지 않는다.
실패는 설치 효과 전의 읽기 진단이며 과거 host/S1/정산 Unknown을 제거하지 않았다.

이번 저장소 변경은 문서/증거뿐이며 신규 시험/pytest 실행·통과0, 제품 wheel 재빌드0이다.
v416 source382/382·새 AMD 설치본382/382는 **이전 동일 소스의 기록**이지 ARM pytest 통과가 아니다.
전체11,057도 이전 수집만이며 이번 전체 실행·통과0이다. ARM27help/625payload를 pytest 수에 더하지 않는다.
문서 링크/원본11/268요구사항·source1286·SQL/lock63·동결45/native62와 이전 검증 참조는 별도로 대조한다.

## 다음 필수 개발·시험

ARM 파일 설치 미완료 조건은 이 실제 수용으로 닫는다. 다음은 두 설치와 원래 private pin에
**같은 중앙 사용자 LWS의 공식 source 등록/admission/S1·original source/sole creator·signed first/restore
custody·canonical CNI/native OS·pin builder**를 연결하는 P1-O3 startup/stop/recovery다.
기존 S1 complete 응답을 fixture로 채우거나 종료된 source의 누락을 새 source로 소급 증명하지 않는다.
실제 owner 소실/독립 GPU 집행·전체 반환·적격 기존 중앙 비영 정산/지원 멀티노드 결과·진척/ETA/중지/drain,
같은 actual P2 공식 여정 → P3 장애/배포/복구/RPO/RTO·고정 RC·최종 전체 회귀가 남는다.
첫 배포판은 미완료다. 이미 같은 승인 범위에서 진행했고 추가 UI/선택 기능은 만들지 않았다.
