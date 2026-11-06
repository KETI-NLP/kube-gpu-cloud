# 동일 개발 GPU 노드 재사용·유지보수 admission 가드

2026-11-06 후속 [예약 전 검사와 공식 종료 조회](maintenance-admission-exit.md)에서
`verify-removed/probe-open`을 추가하고 admission의 각 변경 전 현재 유지보수 목록을 확인한다.
실제 원래 guard2는 자동 안전 검토가 삭제 실행을 거절해 유지 중이다. 아래 최초 설치/제안 당시 상태와 구분한다.

2026-11-02 · 기반 `4a86068b` · v0.829 후속 / schema066.
[실제 검증](../evidence/operating-same-node-maintenance-2026-11-02.json).

## 방향 정정과 이번 완료 범위

사용자가 이 클러스터 전체를 플랫폼 개발 전용으로 확인했다. 기존 승인된
[동일 노드 유지보수 계획](first-admission-recovery-hardening-v0619.md)의 기본안도
workstation1(TITAN RTX)·spark-6bd6(GB10) 재사용이다. 추가 GPU·H200·별도 클러스터는 필수가 아니다.
직전의 원래 이력 없는 Unknown을 해제할 수 없다는 판단과, 개발 자체에 다른 GPU가 필요하다는
판단은 다르다. 후자를 현재 작업의 필수 조건처럼 둔 것은 정정한다.

현재 R2 Unknown은 기존 Create 발행 후 관측 준비 중 시험 기한이 만료된 이력과 연결된다.
이번에는 재부팅이나 사용자 사용이 원인이라고 새로 확정하지 않았다. 개발 전용이라는 사실만으로
원래 사용량·반환 이력이 생기거나 보류 Credit이 해제되는 것도 아니다.
원래 pilot/DB/PVC/Unknown/원문을 보존하고 명시 유지보수 경계를 실제로 만드는 경로로 진행한다.
새 namespace/DB 이름이나 GPU 별칭만 바꿔 기존 예약을 우회하지 않는다.

이번 증분은 그 첫 단계인 **새로 선언된 GPU 실행의 admission 차단**을 구현·실제 검증했다.
과거 GPU 반환·악의적 host 실행 차단·물리 fence·정산 수용을 완료한 것은 아니다.

## 구현·영향·복구 계약

`scripts/pilot_maintenance_admission.py`는 기존 `Installer`의 create-only 불변 SQLite 원장,
독점 잠금, session/body pin, fsync intent와 credential FD를 재사용한다. 별도 회계기나
Unknown 해제 API는 추가하지 않는다. 공개 CLI는 `prepare/install/verify/probe/remove`다.

- 준비는 개발 전용 선언, cluster UID·현재 사용자·보존 namespace UID·명시 세대·계획 SHA를 고정한다.
- 현재 SSR/SSAR를 재검사하고 policy와 binding 두 객체만 생성한다. 새 RBAC grant는 없다.
- 전체 namespace의 Pod CREATE/UPDATE와 ephemeralcontainers UPDATE를 대상으로,
  일반/init 컨테이너의 NVIDIA 자원 requests/limits 및 `gpu-platform-scoped` RuntimeClass를 거절한다.
  검사식에는 ephemeral 컨테이너도 포함한다. CPU Pod 일반 생성은 허용한다.
- policy의 비동기 타입 검사 완료·현재 generation·경고0을 확인한 뒤에만 binding을 생성한다.
  이미 생성된 정책 UID/spec/타입 상태도 다음 효과 직전 현재 검사에 포함한다.
  서버의 [타입 검사 동작](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/#type-checking)을 따른다.
- 응답 유실·현재 권한/UID/spec 변경 시 blind CREATE/DELETE 재전송은 없다.
  원래 intent 후 GET으로 확인할 수 있는 결과만 기존 원장으로 수용한다.
- 명시 `remove`는 원래 binding→policy 순서, 현재 delete 권한과 원래 UID/RV 조건으로만 철회한다.
  잘못된 자기 정책의 타입 경고는 철회를 막지 않지만 UID/spec 검사는 완화하지 않는다.
  namespace 장애가 있어도 자기 객체 정리를 할 수 있다. 외부 CREATE 미발행 객체만 건너뛴다.

현재 유지하는 세대는 `eb8d43f5-daff-453e-aaf4-21aef5585e7f`, 계획 SHA는
`9a7030416aef8f164cf7fee9c5b358c37bcb61a9f9c888c8ebc64c370b54e6f9`다.
policy UID `1f2b104d-9fa8-4f59-831c-6b3e8e1bb79a`, binding UID
`2e27c009-e8ac-45df-b83e-72b46f54875e`를 유지한다.
원래 원장은 `/tmp/gp-maintenance-eb8d43f5-daff-453e-aaf4-21aef5585e7f`에 있다.
작업 증거의 `retained-qualified-guard`에 동일 SHA 보존본도 남겼다.
보존본은 자동으로 현재 custody/새 CREATE 권한이 되지 않는다. 유지보수 중 원래 디렉터리를 지우지 않는다.
철회 시 기존 kubeconfig·이 원래 directory·동일 plan SHA로 `remove`를 명시 호출한다.
삭제 응답 미확정·원래 객체 교체 시 중단하고 GET-only로 판단하며 재전송하지 않는다.

이 가드는 현재 클러스터가 제공하는 VAP v1을 쓰는 유지보수 어댑터다. 이를 제품의 모든 대상
클러스터에 대한 새 필수 설치 조건으로 확대하지 않는다. 기존 Pod·host root 권한·직접 장치 접근을
멈추는 기능은 없으므로 **가드만 설치하고 새 GPU 작업을 발행해서는 안 된다**.
모든 receipt의 `physical_return_verified/host_fence_verified/settlement_authorized/old_Unknown_released`
값은 false다.

## 실제 pilot 결과와 실패 기록

현재 user-25cp2, 같은 cluster/node UID·boot와 기존 helper를 확인했다.
GPU 요청 Pod는 두 노드 모두0, 전용 parent는 loaded/inactive/dead·빈 ControlGroup이다.
전체 /proc 장치 FD census는 완료·권한 거절0이며 GPU FD 보유 프로세스는 workstation1에3개,
Spark에6개다. persistenced·DCGM/디바이스 플러그인과 Spark 로그인 화면 프로세스를 관측했다.
이는 진단이며 전체 FD0·GPU 반환·fence 증거가 아니다. 해당 서비스 중지·host 변경·reset·재부팅0이다.

가드 적용 전 두 세대의 기준 dry-run 각4개가 허용됐다. 최종 가드 적용 후와 최종 코드 재실행에서
각각 CPU1 허용·일반 GPU/init GPU/scoped3 거절을 확인했다. 거절은 다른 quota/RBAC 오류가 아니라
자기 세대의 고유 policy 메시지와 Forbidden이어야 한다. 합계 서버 dry-run16개·허용10/자기 거절6,
실제 Pod 생성·이미지 실행·GPU 계산0이다. 새 CLI 프로세스 재실행 두 번에서 같은 UID/원장 SHA·추가 CREATE0이다.

첫 preflight는 API 컨테이너 이름을 잘못 지정해 효과 전에 StopIteration으로 중단됐다.
첫 실제 policy/binding은 `resources.limits/requests`의 CEL undefined-field 타입 경고로 수용하지 않았다.
두 원래 UID만 조건부 철회·부재 확인했고 그 원장도 보존했다. 이 경고가 클러스터에서 관측된 원인이다.
타입 검사 선행 gate와 동적 자원 필드 접근으로 보정한 **별도 명시 세대**를 실제 검증했다.
첫 실패 세대를 성공으로 소급하거나 경고를 무시하지 않는다. 첫 정책이 존속한 동안 모든 제어기 요청의
영향을 전수 계측한 것은 아니므로 CPU 서비스 영향0을 단정하지 않는다.

최종 공식 CLI GET4/4·ExecutionUnknown6/예약 활성·보류180/청구0·각 quota GPU2 유지다.
원래 보관92파일 해시와 노드/기존 API 신원도 확인했다. API404나 관측 누락으로 해제한 것은 없다.

## 로컬 시험·보존

고정4,747파일 SHA에서 관련4전체파일 **151수집/151실행/151통과**, 신규44다.
Installer/OIDC/credential operator와 새 가드 전체 파일을 포함한다. 실패/오류/skip/중복/잔여 임시 PG0,
Ruff check/format2·mypy1(import 추적 제외) 통과다. 별도 collect-only는151수집/실제 실행0이다.
계획 변조·현재 권한/credential/UID/spec/selector/원장 교체, 단일 writer, 타입 검사 미완료/경고의
binding 미발행, 부분 생성 원복, CREATE/DELETE 전후 응답 유실·재시작/no resend와 다른 오류의
가드 거절 오인을 검증했다. 합성 Kubernetes는 실제 admission·GPU 권위가 아니다.

초기 선택 시험28통과/13실패와31통과/10실패는 모형의 권한/문자열/SSR 구조 오류다.
관련 첫 실행은 잘못된 파일명으로0수집/exit4였다. 중간148·150통과와 선택43·44는 최종151에 더하지 않는다.
현재 프로젝트 전체 수집/전수0이며 과거33,847은 `6ead2f77`의 이력이다.
audit66참조·직전 audit20참조·중앙933/3ab·SQL001..066·uv.lock·원본11·동결45·보존35DB를 보존했다.
기존 DB 기동/migrate·원장/Credit/Unknown·source/키·GPU/driver 변경0이다.

## 다음 개발·시험

다음 필수 티켓은 **P1-O3/R2 동일 노드 유지보수 인계**다. 현재 admission 가드를 유지한 상태에서
기존 실행 제어/재발행 주체와 GPU FD 인프라의 실제 소유권·원래 native 제어 경계를 대조하고,
현재성을 갖춘 prospective physical/native gate 및 제어 인계를 검증한다.
가드 철회·새 발행 전에 source/boot/현재 권한/정상 quota·예산과 분리 수용 세대의 적격성을 확인한다.
옛 Unknown은 보존하며 새 source로 과거 이력을 만들거나 DB/physical 별칭만 바꾸지 않는다.
이어서 같은 새 수용 세대의 실제 GPU/LWS/NRI/raw/archive/headACK·유실/재전송/재시작,
독립 allocation/반환 심사·기존 비영 원자 정산/claim·다중노드→동일P2 공식 API/CLI/worker 여정→
P3 장애/복구/RPO·RTO/runbook/고정 RC 전수를 수용한다. 첫 배포판은 아직 미완료다.
