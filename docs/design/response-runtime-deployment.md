# 응답 보정본946의 두 노드 비활성 설치·원래 자료 보존

2026-11-03 · 기반 `5cc3f9ae` · v0.829 후속 / schema067.
[직전 고정 전수](response-offline-install.md#수정본-고정-전수-완료) · [검증](../evidence/response-runtime-install-2026-11-03.json).

이 문서는 비활성 설치 시점의 기록이다. 이후 FIRST/source9·중앙 연결 완료와 현재 다음 티켓은
[후속 실제 연결](response-runtime-connection.md)을 따른다.

## 이번 실제 완료

검증한 제품946/`180021bb6977`을 같은 개발 전용 workstation1/Spark에 새 전용 경로로 설치했다.
기존 prefix를 덮어쓰거나 활성 daemon/서비스를 바꾸지 않았다. 새 prefix는
`/var/lib/gpu-platform/runtime-pilot-180021bb6977388e447e73e8c3062320`다.

중앙의 직전946 대비 제품 차이는 CRI/TLS 응답 처리2파일뿐이다. 노드944 대비로는
기동 창 보정까지 포함해 신규2/변경18/불변926/제거0이다. 그 중 DB067은 중앙에 이미
적용돼 있다. 이번 node capsule의 migration 파일 복사를 DB 재이행으로 해석하지 않는다.

| 대상 | 이번 결과 | 아직 하지 않은 것 |
| --- | --- | --- |
| workstation1 / amd64 | 새 비활성946·독립45자료 대조·entrypoint27 | FIRST/source 연결·daemon/GPU 기동 |
| Spark / arm64 | 새 비활성946·독립45자료 대조·entrypoint27 | FIRST/source 연결·daemon/GPU 기동 |
| 중앙 / 원래 source | 기존946(`195ab52af379`)/067·source8 유지 | 새 image·같은 ID의 다음 세대 연결 |

## 준비·영향 범위·검증

전체35,052를 통과한 기존7 wheel/31의존을 그대로 재사용했다. 새 전체 입력에 결속해야 하는
native3바이너리씩만 양 아키텍처로 offline 빌드했다. 원본 containerd1,409자료와 고정 도구161을
보존·네트워크 다운로드0·새 wheel 재빌드0이다. 공식 V6 생성/설치 함수를 사용해 독립 입력과
각45자료의 SHA/크기/mode·946파일·원래 image/의존/uv를 대조하고 공개 설치물9개를 backup에 남겼다.

현재 권한·cluster/namespace/node/boot/helper/API 신원·기존944파일·새 경로 부재·용량·quota를
실제 읽기 전용으로 먼저 확인했다. 기존 승인과 같은 system namespace에서 노드별 임시 Pod/
NetworkPolicy 한 개씩을 직렬 사용했다. hostPID/AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/
SYS_ADMIN은 기존과 같고 host root는 RO·platform 부모만 host RW다. `/tmp`는 Pod 자기 emptyDir이며
host `/tmp`의 mode나 내용을 변경하지 않았다. 새 권한/RBAC·driver/reset/reboot·실행 서비스 변경0이다.

검토한 원래 단회 설치/현재 검사/불확실 효과 재시도 금지/UID·RV 정리 코드를 재사용했다.
AST 대조상 공개 임시 라벨과 기대 파일 수 외의 설치·정리 동작 변경0이다. installer exit0 두 번과
새 wheel-only/원본 image/entrypoint 검증을 확인했다. 각각 원래 UID의 임시2자원을 정리한 후
별도 기존 helper가 새946/45자료·기존944/45자료·과거 manifest99개와 source821파일을 독립 대조했다.
원래 API·DB·node/boot/helper 신원·DB Ready/PVC2 Bound·system Pod0/quota0도 확인했다.

제품 DB 내용/자격을 내보내지 않았고 제품 DB·Unknown·Credit 쓰기 명령0이다.
source/키/epoch·FIRST·GPU/native daemon/BPF 기동0·실제 사용자 실행/반환/정산 수용0이다.
관측 원문과 과거 Unknown은 이번 설치의 해제/재작성 대상이 아니다. 보존35DB를 시작하거나
migrate하지 않았고 SQL001..067/uv.lock/원본11/동결 자료·원래 서명 이력을 보존한다.

## 시험 수와 미완료 조건

제품/공개script/TEST 변경0·4,890소스 SHA 동일이다. **이번 새 pytest 수집/실행/통과는0**이며
직전 고정 전체35,052수집/실행/통과와 같은 제품/script/TEST bytes를 참조한다. 이를 새 시험에
가산하지 않는다. compiler6/실제 설치2/독립 자료 대조와 합성 GPU 수용을 혼동하지 않는다.
private 어댑터 초기 import 정렬/미사용 import 정적 오류만 보정했고 최종9파일 Ruff를 통과했다.
제품 mypy는 새로 실행하지 않았다. private 감사117참조를 대조했다.

이번은 두 노드의 **비활성 설치**까지다. 새 prefix의 FIRST·원래 seed/공개 CNI·tools 준비와
같은 source ID의 현재 세대 재검사/필요 CAS, 보정 중앙 image의 기존 UID·RV CAS 공급이 다음이다.
이미 완료한 설치2/기존 DB067 이행/전체 회귀를 독립 반복 gate로 붙이지 않는다.
이후 P1-O3/R2 원래 복구·적격 반환/현재 사용자 GPU-LWS·기존 중앙 비영 정산/지원 다중노드→
동일 설치P2 공식 여정→P3 복구·운영/RC를 진행한다. 새 source로 과거 누락을 소급 증명하거나
Unknown/quota를 SQL·timeout·새 namespace/DB/physical 별칭으로 우회하지 않는다. 첫 배포판 미완료다.
