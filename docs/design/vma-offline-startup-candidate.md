# VMA/clone offline 후보와 공식 startup 코드 봉인

2026-10-23 KST · 고정 source `207a1cd`/4109파일 · v0.829 후속 · schema064.
[검증](../evidence/vma-offline-startup-candidate-2026-10-23.json) ·
[진입 보정](first-vma-observation-preflight.md) · [현재 상태](status.md).

## 공급 경계 확인

공식 `runtime_original_installer_startup.packet()`은 native frame과 first driver·bootstrap journal·
driver probe의 **현재 소스와 SHA를 직접 봉인**한다. `send()`가 같은 현재 소스와 다시 대조하고,
remote frame은 SHA 확인 뒤 해당 probe를 실행한다. 따라서 `runtime_first_driver_probe.py`의
VMA 사전검사 보정은 startup packet의 공급 대상이지 host capsule의 설치 파일이 아니다.
이 스크립트 하나를 반영하려고 완료한 중앙 image/CAS나 host 설치를 반복할 필요는 없다.

반면 직전 clone 모듈은 실제 ARM890에 없다. 실제 clone 수명 시험에 필요한 새 모듈을 포함해
기존 공식 build-pair/v6 capsule·wheel/source·의존/lock 검증을 재사용한 ARM891 후보를 만들었다.
새 실행/관측 권위·source·키·API·회계기를 만들지 않았다. 이 후보의 준비를 실제 S1/관측 수용으로
바꾸지 않으며, 유효한 원래 실행창을 준비하지 않고 임의로 설치/arm하지 않았다.

## 조립·검증한 산출물

offline wheel7/의존31·고정 ARM native3와 whole frontend inventory를 결속했다.
기존 도구161·upstream1409를 전후 확인했고 GOPROXY/GOSUMDB off·고정 module cache만 사용했다.
`uv.lock` export와 기존 hash 고정 requirements가 같다. payload891은 원래 package source와
wheel/manifest의 모든 SHA가 같으며 clone 모듈이 포함된다.

- Capsule: `/tmp/gp-vma-frontier.8oapBQmT/capsule-arm64/inputs.tar`,138,567,680byte,
  SHA `7e1d06063bbfbc0c8e8156bdfb2c93b7dc39df6870a5003e9d83d266bd7abe72`.
- Manifest SHA `908cf362545950e201842dc051239dc614148c3ce4010a420246e5ec8c1df6b8`.
  Artifact45개와 manifest1개를 포함한 regular file46개다. 개발 호스트의 별도 `/tmp` staging에서
  공식 `install_files`로 추출하고45개 SHA를 대조했으며 **ARM 실행/host 설치가 아니다**.
- 후보 content prefix는 `/var/lib/gpu-platform/runtime-pilot-0671e6495c135a07acf1e81ebac87a42`다.
  목적지를 계산했을 뿐 클러스터의 해당 경로를 생성하거나 기존 prefix를 채택하지 않았다.

새 AMD venv의 공식 offline 설치에서 wheel7/의존31·CLI27·기존 핵심 import42·복구 help3와
pip check가 성공했다. 별도 새 venv에서도 VMA/clone 관련6모듈을 `-I`로 import하고 설치 환경 내부
경로·현재 wheel SHA를 대조했다. 개발 checkout/PYTHONPATH bridge·실제 GPU 호출 없이
import 가능성을 확인한 것이며, ARM의 syscall/실제 clone/callback 검증은 아니다.

## startup 회귀와 코드-only 봉인

기존5개 전체 TEST 파일 **151수집/151실행/151통과**,453phase·JUnit13.624초,
원래 pytest/driver exit0·실패/오류/skip0·경고2다. 신규 TEST0이며 이전303과 합산하지 않는다.
원래 CPU Popen/pipe·partial write/late response·현재 source/SHA·다른 embedded code 거절·
VMA/Root-Free/v3 경계·기존 bootstrap 복구를 검사한다. native identity/권한 양성은 TEST다.
전체 프로젝트 수집/실행0·DB 시험/새 PostgreSQL0이다. 시험/빌드 전후 source4109는 같다.

실제 operator 입력이 아닌 `TEST-only-source-sealing` 값으로 공식 packet을 구성해77,441byte의
native frame 및 embedded3소스의 결속만 확인했다. packet은 **전송하지 않았다**.
driver probe16,956byte의 SHA는
`bb0469792609cae7ac2e034bb7254739f0429a1b1c483e078f33ecab8a336a4a`로 현재 파일과 같다.
이는 실제 operator 입력·원래 FD·bootstrap Ready·source 인증·S1·GPU 수용이 아니다.

감사 `/tmp/gp-vma-frontier.8oapBQmT/audit-result.json`
SHA `b5582a9660d92c091e58067ba60eadd9dfb30417e34c51770fd2aaa367709f57`는147참조로
산출물·원래 job exit/collection/phase/JUnit·source·startup 봉인을 결속한다.
전체 신제품 설치/실제 cluster·host 변경·native 시작·hook/arm·source/S1/Raw/ACK·GPU 연산·
Unknown/Credit/slot/DB 변경0·source365 반출0이다. 보존35DB·SQL001..064·uv.lock·원본11/동결45·
역사 서명 Raw/Gap을 보존했다. 기존 ARM890/중앙 CPU888을 ARM891로 relabel하지 않는다.

## 다음 필수 개발·시험

P1-O3/R2는 이 완료된 후보 조립/코드-only 검사를 반복하지 않는다. 실제 operator 입력·현재 권한과
원래 보유 객체 또는 적격 독립 allocation/fence·구체 위험 분리를 대조해 유효한 prospective window를
준비하고, 필요한 ARM891 공급은 기존 불변 설치 절차로 단회 수행한다. 보정된 startup probe는
공식 packet에 봉인해 전달한다. 같은 window의 post-arm 새 file birth·mmap/clone/open/close,
사용자/source/epoch/holder·native seal/Raw COMMIT/archive/headACK·유실/재전송/current를 실제 수용한다.
새 source/project나 만료 reader 갱신으로 옛 Gap/Unknown을 우회하지 않는다.

적격 backing/GSP end/fence·같은 실제 LWS/GPU 비영 중앙 정산·다중노드,
P2 동일 설치의 공식 사용자/복구 여정과 운영자 조립의 정식 수용,
P3 공동 복구/동시/in-flight/최종 전수/RC는 남는다. **첫 배포판 미완료**다.
