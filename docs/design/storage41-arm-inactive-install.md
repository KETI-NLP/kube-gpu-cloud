# 최신907 V6의 Spark 비활성 설치 수용

2026-10-25 · v0.829 후속/schema064 · 기준 `191cc856`.
[검증](../evidence/storage41-arm-inactive-install-2026-10-25.json) · [현재 상태](status.md) ·
[기존 공급물](release-storage-offline-supply.md) · [직전 actual64](client-storage-actual64.md).

## 범위 대조와 실제 설치

직전 목표 turn은 실제 비활성64 단회 수용을 완료한 진전이었다. 해당 검사는 반복하지 않았다.
현재 소스의 mandatory physical 경로는 여전히 NVML ALL·독립 end/fence/FD-VMA 증거를 요구한다.
기존 R580 RM 진단을 새 물리 권위로 이름만 바꾸지 않고, 다음 필수 공급/설치 항목을 실제로 완료했다.

기존 사용자의 **Spark V6 전달·새 불변 경로 비활성 설치** 승인과 현재 host 영향을 대조했다.
공식 installer SHA `e5e33a476caaebe0cff7f2b9ab868cda0f94fd7c049a2e4909b4b204d8c182a4`·
native3/uv·pause image·고정 dependency requirements는 직전 설치와 같다.
897→907의 변경23모듈은 직전 승인된 공개23파일/SHA와 모두 같다.
이번은 기존 V6 설치 범위이며 unarmed64 승인을 arm/GPU 권한으로 확대하지 않았다.
같은 범위를 다시 승인받거나 capsule/wheel/native를 재빌드하지 않았다.

현재 subject·namespace3·node/helper UID/boot/spec/image·exec/create/delete 권한·
완료parent/head·reader/shared Secret·중앙5 Deployment UID/spec/Ready를 전후 확인했다.
비밀 값은 메모리에서만 비교하고 출력/저장하지 않았다. 기존 parent152개 항목 metadata와
37개 설치 manifest hash도 유지했다. 모든 과거 prefix의 전체 payload를 다시 해시한 것은 아니다.

임시 installer는 기존 승인과 같은 hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·
RO host root/RW exact `/var/lib/gpu-platform` parent다. privileged=false·권한상승false·RO rootfs·
seccomp RuntimeDefault·service-account token/hostNetwork/hostIPC/GPU request0이다.
같은 격리 system namespace의 자기 deny-all NetworkPolicy와 Pod만 생성했다.
새 RBAC·host/서비스/driver·source/관측키·GPU·DB 변경은 없다.

ARM capsule **138618880byte**, SHA
`9d5a829c0ceb65c28db728156e0f3617a1f971cfd119c7c072ec8bcfeb6a5d5c`와
같은 공식 installer를 자기 emptyDir에만 전달했다. 자격/키/사용자 Raw/DB 데이터는 없다.
전체 hash·현재 신원·부재를 재확인한 뒤 공식 installer를 **단1회** 실행했다.
기존/partial 경로를 채택하거나 덮어쓰지 않았다.

새 prefix는 `/var/lib/gpu-platform/runtime-pilot-a1ea3c2237a1906c726755b482ee4442`다.
manifest SHA `3f63b88c1b75044bb325d385826d8afa120fe16b141c83e770c850093c842454`,
payload SHA `a1ea3c2237a1906c726755b482ee444292619384045a651792cde7222a40f33f`다.
새 wheel-only ARM 환경의 제품7/고정 의존31·CLI27·pause image/전체907 검사가 exit0이다.
기존897 prefix를 최신 설치라고 재라벨하지 않았다.

## 설치된 동작·정리 뒤 재개방

새 prefix의45 artifact+manifest1·전체907 SHA를 설치 뒤와 UID 정리 뒤 각각 검사했다.
실제 설치된 공식 `RUNTIME_MODULES` **51개**를 import하고 같은 CPU-only 선언 검사에서
41frame/361104byte·64link·기존35/37/39·무권위 기본값을 검증했다.
이는 선언 검사이며 실제 collector/센서 시작·sample/GPU 호출은0이다.

ARM containerd/shim/uv의 version3개·containerd config dump가 exit0이며,
보호FD 없는 frontend는 예상exit2로 거절했다. daemon은 시작하지 않았다.
설치된 prefix에 state/keys/native/cni도 생성하지 않았다.
독립 읽기 두 프로세스의 FD집합 복귀와 같은 root inode **14823489/device66306/mode040700**을 확인했다.

자기 Pod UID `a848f5ea-3bb9-4cd9-aa4b-9ba1c6241102`와 정책 UID
`73e0ac95-e747-4013-8fb2-c698d843d06c`만 UID precondition으로 삭제하고 두 자원의 부재를 GET으로 확인했다.
업로드 사본은 자기 emptyDir와 함께 제거됐고, 원본 capsule/기록·새prefix·기존prefix·빈 stage는 보존했다.
삭제한 임시 객체의 manifest/UID는 감사에 남겨 복구·재생성 참고가 가능하지만 원래 UID를 되살리는 것은 아니다.
API부재를 GPU 물리 반환/fence로 사용하지 않는다.

## 실패 이력과 최종 관련 시험

같은4297 tracked SHA·6전체파일에서 최종 **311수집/311실행/311통과**·933phase·
원래 pytest/driver exit0·경고2·실패/오류/skip0이다.
JUnit26.212초/pytest wall28.27초/driver wall29.595초다.
기존 native pair의 실제 AMD CPU IPC를 포함하지만 syscall/권위 입력은 TEST이며
이를 실제 GPU/원래 source 수용으로 바꾸지 않는다. 새PG/전체 프로젝트 수집/실행0이다.

초기 같은311은309실행·279통과·30실패·setup오류2/exit1이었다.
명시 Go module-cache 환경이 빠져 잘못된 기본 cache를 찾았고 제한 환경에서 AF_UNIX bind도 거절됐다.
기존 고정 cache/native pair와 허용된 로컬 socket 환경을 명시한 새 전체 실행으로 수용했다.
제품/TEST·거절 조건은 변경하지 않았다. 초기/과거311·375·562는 최종에 가산하지 않는다.

최초 로컬 준비는 옛 감사의 `references`를 `refs`로 읽어 KeyError였다.
기존 source snapshot을 보존하고 임시 준비 코드만 보정했다. 원격 작업 전 실패다.
첫 별도 원격 readback도 exit1이었다. 보조 코드에서 distribution 매핑 `MODULES`를
실제 module51 목록으로 순회한 오류를 찾아 `RUNTIME_MODULES`로 수정했다.
원격 stderr647byte의 내용은 저장하지 않아 그 원격 예외형/메시지를 새로 주장하지 않는다.
원래 코드/명령/exit/byte 기록과 실패를 보존했고 제품/설치물은 바꾸지 않았다.
읽기만 새 프로세스에서 수행했으며 설치/attach/arm/GPU는 재시도0이다.

실제 명령은 **389개/388 exit0/1 exit1**이며 위 readback 실패1을 포함한다.
작업 driver8개는 모두exit0이다. 직접 실행한 preflight/최종 readback2도exit0,
최초 readback은exit1이다. 이 숫자를 pytest 수에 더하지 않는다.
감사 `/tmp/gp-storage-actual.Wq6a2jmU/audit-result.json` SHA
`dda44200bef756604fc0a58b19e3ca6ef6b2643d38888f6ff537390e5d636e00`/485참조가
scope 비교·389명령·실제 설치/UID 정리/설치된 결과·초기 실패·최종 collection/phase/JUnit/PID/birth·
전후 source SHA를 결속한다. 기존 공급370·옛 CLI742·actual64의71참조/동결45도 재검사했다.

## 미완료와 다음 개발·시험

**최신907 ARM 비활성 설치는 완료**다. 공급/설치·비활성64·옛62/notrace4/reset을 반복하지 않는다.
이번은 설치 component 수용이지 같은 P2의 전체 운영자→사용자 API/CLI/worker 여정이나 RC 완료가 아니다.
중앙 runtime image도 롤아웃하지 않았으며 현재907 개발·새 비활성 ARM prefix·기존 중앙 실행을 구분한다.

다음 P1-O3/R2 핵심은 적격 exact580 physical backend의 완전 allocation/backing/end/fence와
같은 원래 user/source/epoch/holder 실행 전 S1/Raw·archive/headACK·유실/재전송·재시작/current다.
필요한 중앙907 전환은 기존 역할·parent·DB/archive/원장/Credit/Unknown 보존과 CAS로 수용해야 한다.
R580 ALL 미지원·RM 진단/FD·Free/ACK를 물리 증거로 승격하거나 새 source/tenant로 Gap/Unknown을 우회하지 않는다.
기존 중앙의 실제 GPU/LWS 비영 정산·지원 다중노드→같은P2 공식 여정/제한 자격/복구→
고정P3 배포·장애/민감 공동복구/RPO-RTO·최종 고정 RC 전체 회귀가 남는다.

제품/scripts/tests/SQL/lock 변경0·새 관측/권위/회계기0이다.
SQL001..064·uv.lock·원본11·동결45·보존35DB·역사 Raw/Gap·실제 Unknown/Credit/slot을 보존한다.
DB149/원장/Credit의 새 DB fingerprint를 조회한 것으로 주장하지 않는다. **첫 배포판은 미완료**다.
