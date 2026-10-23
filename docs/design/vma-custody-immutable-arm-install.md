# VMA 수집 코드의 고정 ARM offline 설치

2026-10-23 KST · 제품 source `8967759` · v0.829 후속 · schema064. [검증](../evidence/vma-custody-immutable-arm-install-2026-10-23.json).

후속: [실제54link loader와 중앙 parser 후보](vma-loader-and-central-parser-candidate.md)에서 unarmed 전체 부착/소유 정리를 완료하고 현재 API 미지원 확인·같은 payload CPU image를 준비했다. 본 비활성 설치 결과를 실제 VMA/S1나 제품 rollout으로 소급하지 않는다.

[실제 미부착 verifier6 수용](unattached-vma-verifier-qualification.md) 다음, 최신 VMA 수집 코드를 **기존 공식 capsule/불변 설치 경로**로 Spark에 공급했다. 개발 소스 파일을 기존 환경에 덮어쓰거나 메모리 module 교체로 제품 설치를 대신하지 않았다. 설치는 비활성이며 daemon·hook·GPU·source/S1를 시작하지 않았다. **첫 팀 사용 배포판은 미완료다.**

## 같은 고정 소스의 offline 산출물

깨끗한 `8967759`의4085개 tracked 파일을 고정하고 조립·실제 설치/정리가 끝날 때까지 전부 재해시했다. 기존 builder/installer/생산 코드·TEST·SQL·uv.lock 변경0이다. 같은 소스로 wheel7개와 ARM containerd/shim/frontend3개를 offline 빌드했다. frontend의 전체 Python/native 입력 manifest와 wheel의 실제 payload **888개**가 현재 소스와 일치한다. 기존 upstream1409개·빌드 도구161개·Go binary hash를 전후 보존했다.

공식 v6 capsule은138,557,440byte/SHA `1fead56e3e4b2374a4f07d54a5a761b1ebda67593058c9965c92e95e1a9b6e8a`다. manifest SHA `a06786ec893f98a421be4a96321e98f847882d48016b2b21a1c3dcfd4153a88d`이며 파일45개+manifest1개, product wheel7개/의존 wheel31개다. 현재 uv.lock의 frozen export와 원래 requirements가 일치한다. 자격·키·관측 원문을 넣지 않았다.

AMD 개발 호스트의 새 `/tmp` venv에서 공식 offline 설치·wheelhouse 의존31개·CLI27개와 import smoke를 실행했다. development dependency bridge·cluster·관리 DB 접속0이다. 이 결과를 ARM 실행이나 pilot 수용으로 세지 않는다.

## 같은 승인 범위의 실제 비활성 설치

기존 Guard/installer transport를 고정 SHA로 재사용했다. 현재 subject·system/product namespace UID·Spark node/helper/container UID/image/boot·권한·기존 parent/25개 설치를 다시 확인했다. 기존 hostPID·Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root/RW platform-parent 범위에서 임시 설치 Pod 하나와 ingress/egress-deny NetworkPolicy 하나를 생성했다. 새 권한·hostNetwork·RBAC·서비스 변경은 없다.

같은 source의 capsule과 공식 standalone installer만 자기 emptyDir에 O_EXCL·SHA로 전송했다. 공식 installer는 새 불변 prefix `/var/lib/gpu-platform/runtime-pilot-f292f3f987ed5e5822a5e3df61fd3dbf`에 **단회** 실행했다. 기존/부분 prefix를 재사용하지 않았다. 같은 kernel7.0.0-1019-nvidia·driver580.178.04·boot `740756ad-e5bb-4547-8f43-85c3dba85604`의 ARM Python3.12.3에서 다음을 실제 확인했다.

- fresh wheel-only offline 설치: payload888·CLI27, daemon/source/native allocation/fence 권한 생성0.
- 설치 파일45개·manifest·site-packages payload888개 SHA, 기존9+VMA5개 핵심 모듈14개를 **설치된 interpreter에서** 재검증.
- 새 mode/profile 등록과35frame/351,632byte, 기존 Root-Free31frame/347,408byte 계약 확인. import/등록 검증이지 capture 실행이 아니다.
- containerd/shim/uv 버전3개 exit0, containerd config dump exit0, 권한 FD 없는 frontend는 예상 exit2로 거절. daemon 기동0.

생성한 Pod UID `aa3f6634-a272-4cfb-b3fa-4856ea26c715`와 정책 UID `587c8ad2-6c3b-460a-9cc0-3a5cac6fae5f`를 각각 원래 UID precondition으로만 삭제하고 API 부재를 확인했다. 자기 emptyDir 전송본2개는 소멸했으며 로컬 capsule과 새 설치 prefix는 보존한다. 원래 helper에서 새 prefix를 다시 열어 **같은 inode·manifest·888개 payload·14모듈**을 대조했다. 기존25개 manifest와 모든 기존 parent 자식의 inode/owner/mode 목록 digest가 설치 전과 같다. 새 stage는 부재 또는 비어 있다.

제품 core4의 image는 `local-v0829-recovery-c34b29e` 그대로다. VMA host 입력888개와 기존 CPU 제품 image의 검증 수준을 혼동하지 않는다. 새 CPU image build/제품 rollout0·실제 source/S1·TLS/mTLS 관측 전송·hook/BPF/perf/VMA 표본·GPU 호출·DB/Unknown/Credit/slot 쓰기0이다. 보존35DB/기존 DB 접속0·source365 등록/자격/관측 반출0이다.

## 실패와 증거 수준

첫 capsule 조립 driver는 uv가 읽기 전용 공용 cache에 임시 파일을 만들려다exit1이었다. capsule 출력 생성 전이며 완료 wheel/native 빌드를 재시작하지 않았다. 실패 원본을 보존하고 새 driver에서 **새 `/tmp` 전용 UV_CACHE_DIR**를 명시해 같은 frozen export 일치와 조립 성공을 확인했다. uv.lock/공용 cache 권한이나 제품 검사를 바꾸지 않았다.

처음 보존 조회 wrapper는 namespace의 전체 Deployment가4개라는 과거 가정을 단언해exit1이었다. 그 실패 전에 snapshot을 저장하지 못했으므로 설치 전 제품 보존 비교가 성공했다고 표시하지 않는다. 후속 실제 목록은 core4+기존 `pilot-oidc`1개이며5개 모두 desired/Ready1이다. **설치 후 첫 성공 조회와 임시 자원 정리 후 조회**의 UID/spec SHA/image/Ready가 같다. 제품 장애를 고쳤다거나 이 비교로 설치 이전 snapshot을 복원했다고 주장하지 않는다. 실패 wrapper와 원문을 보존했다.

이번 신규 pytest **수집0/실행0/통과0**, 전체 프로젝트0·DB 시험/새 PG0이다. 앞선490통과는 이전 증분의 검증이며 재실행/합산하지 않았다. 이번 증거는 실제 빌드·offline smoke·ARM 비활성 설치/등록·소유 정리다. 외부 명령228개는 모두exit0지만, 위 두 상위 driver/wrapper의exit1을 숨기거나228개를 테스트 수로 세지 않는다.

감사 `/tmp/gp-vma-capsule.HCcXUPKb/audit-result.json` SHA `6aa11614182873ddf702020b89d33d15582323ff6a1392074ea8251542677953`는407개 산출물/실제 명령/실패 참조를 고정한다. SQL001..064·uv.lock·원본11/동결45·기존 signed Raw/Gap·과거 Unknown은 보존했다. 이번 repo 변경은 아래 수용 기록 문서뿐이다.

## 다음 필수 개발·시험

**P1-O3/R2: 이 고정 설치물의 전체 원래 parent48link와 추가6hook loader/부착·arm 이후 원래 성공 file birth에서의 실제 자기 VMA 표본**이 다음이다. 기존 actor의 미관측 open FD를 나중에 채택하지 않는다. 현재 host/helper/권한과 전역 hook 영향을 대조하고 원래 native seal/read·miss·현재성·소유 정리·같은 Raw COMMIT로 연결한다. 이번 설치나 이전 미부착6개 통과를 다시 수행해 실제 표본을 대신하지 않는다.

중앙 수용 전에는 **기존 CPU API image의 새 profile 수용 가능성 및 같은 source의 공식 image/CAS 공급 필요성**을 대조한다. 옛 API image나 개발 TEST 통과를 최신 원문의 실제 중앙 수용으로 표시하지 않는다. 이어 독립 allocation/backing·GSP completion/end/fence·승인된 물리/제어/예산 위험 분리→같은 실제 LWS/GPU 비영 중앙 usage/release·원장·Credit·지원 다중노드→P2 같은 설치의 공식 사용자/복구 여정→P3 운영 공동 복구·동시/in-flight·최종 전수/runbook/RC다. 새 tenant/source·SQL/timeout/fixture로 과거 Unknown을 우회하지 않는다.
