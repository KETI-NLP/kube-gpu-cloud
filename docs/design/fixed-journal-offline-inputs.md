# journal 수정 소스의 LOCAL offline 설치물 준비

2026-10-18 KST·개발 v732 추가 준비. **source b43a185/schema062**·[빌드/실행/독립 대조](../evidence/fixed-journal-offline-inputs-2026-10-18.json). 실제 제품은 기존718이며 새 설치/rollout·GPU/정산 수용은 아니다. 원래 main 전수57080은 수정/재시작하지 않았다.

## 같은 고정 소스의 산출물·실제 로컬 검증

선언한 `hatchling.build`와 이전 봉인161개 readonly build-tool 파일을 대조해 wheel7개를 새 private `/tmp`에 빌드했다. RECORD·metadata·의존·entry point27·전체 package payload756을 기존 고정 비교기로 검증했다. 수정 payload는 journal1파일뿐이며 SQL001..062/uv.lock·다른1712 source·원본11/보존45를 유지했다. 네트워크/lock 변경·개발 의존 bridge0이다.

Go source38개는 같지만 **whole payload에 journal SHA가 포함되므로** 이전 ELF/pair manifest를 새 소스로 relabel하지 않았다. 고정 upstream1409/공식 overlay·offline 캐시로 ARM64/AMD64 containerd/shim/frontend를 각각3개 새로 빌드하고 header/길이/SHA/pair의 전체 입력을 대조했다. 빌드 자기 프로세스는 nice19/GOMAXPROCS2로 제한했다. 원래 전수·노드 우선순위나 host 설정 변경은 없다.

각 새 v6 캡슐의 regular45+manifest/46파일·payload756·의존31·현재 lock export·명시적 LOCAL stage를 대조했다. ARM138209280바이트·SHA`f0264e42…3cf31d`, AMD143677440바이트·SHA`c18324a8…ec4aaa`이며 전체 값은 봉인 원문에 있다. 예정 prefix `/var/lib/gpu-platform/runtime-pilot-4df3ee57395e7c75a6cacaea951a9fa8`은 manifest의 선언일 뿐 실제 host에 만들지 않았다. ARM ELF 실행0이다. AMD의 공식 fresh offline 환경에서 wheel7/import39/CLI27/의존31을 실제 검증했고 min glibc는 ARM2.27/AMD2.34다.

CPU LOCAL 이미지 `gpu-platform-pilot-runtime:local-v0732`를 원래 Unix Docker·network-none/no-pull로 빌드했다. 원래 base20 layer를 유지한23 layer이며 config ID는 `sha256:58d083e22c89df695923da76fd346bc05916c0439b5cc9320ad7d02c12ccc3e8`다. registry digest가 아니다. 비-root10001:10001·RO rootfs·cap-drop ALL/no-new-privileges·네트워크/host mount0에서 payload756/import39/CLI27/의존31/pip check를 실제 대조했다. export tar/gzip·config/manifest/SHA를 확인했고 gzip130998482바이트로 기존 전송 상한 이내다. 원래10이미지·이전 캡슐2개와 source1714/보존45를 독립 대조했다. 독립 audit75157 actual exit0이다.

## 수용하지 않은 범위와 다음 개발/시험

생산/TEST 변경·새 pytest 수집/실행/통과0이다. 기존 journal 수정 관련148통과와 local import39/CLI27을 합산하지 않는다. 수정 소스682파일21532는 수집만·수정 소스 전수 통과0이며, 이전 소스 원전수21525의 scope 오류1건을 이 준비물로 소급 통과시키지 않는다.

**현재 공식 rollout의 닫힌 release allowlist는 v0.732를 아직 허용하지 않는다.** 이 LOCAL 이미지 준비를 그 계약 변경이나 실제 전달/배포 수용으로 표시하지 않았다. 다음 관련 구현은 필요한 단일 v0.732 literal만 검토·보정하고 실제 효과 없는 fixture에서 현재 권한·CAS·네 대상 선행 검증·응답 유실/멱등 재시작·non-release 자격/archive 보존·변형 버전 거절을 시험하는 것이다. 임의 버전 허용/검사 우회·새 계정/회계기는 만들지 않는다. 이 operator 변경이 package payload를 바꾸지 않는다면 빌드 당시 source b43a185와 최신 operator source의 검증 수준을 구분하고 해시 동등성을 입증해야 한다.

원래 full57080/main f6f698f/source1713은 마지막 reader 종료까지 고정한다. 종료된6 shard의 raw/collection/order/phase/JUnit16366건 중16365통과/실패1은 독립 대조했지만 최종 전체 수용이 아니다. 남은 원래 reader의 실제 종료→모든8 worker/전체 원문/source 감사·실패 보존→검토된 변경 통합/고정 수정 소스 전수를 수행한다. 문서는 별도 작업트리에만 검토·커밋한다.

그 뒤 같은 사용자GPU/LWS/source/S1·독립 allocation/end/fence/전체 대상/host FD-VMA의 적격 증거와 기존 중앙 비영 usage/release/원장/Credit·지원 다중노드가 필요하다. 이어 동일 설치P2 공식 offline/TLS/분리DB/migrate→owner bootstrap→check/API·CLI·worker/자격/복구→고정P3 장애/upgrade/민감 backup·restore/source revoke/RPO·RTO/runbook/RC다. 실제 클러스터/DB35/Unknown row·사용자TLS·기존 host 설치를 이번에 재검증한 것은 아니다. 원격 전송/host 설치/source/key/epoch/예약/정산 변경0·oldGap/Unknown180 보존·첫 배포판 미완료를 유지한다.
