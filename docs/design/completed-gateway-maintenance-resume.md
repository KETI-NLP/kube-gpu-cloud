# 완료된 gateway 유지보수의 같은 설치 복귀

2026-11-06 · 기반 `e9496bc8` · 중앙 제품 `f6f4b9d8` / schema068.

`scripts/resume_pilot_gateway.py`는 완료된 CPU gateway 유지보수의 원래 CREATE·중지·활성화 이력을
보존하면서 같은 Deployment를 현재 제품 이미지로 복귀시킨다. GPU 실행이나 회계 경로를 추가하지 않는다.
기존 [실제 gateway 복구](operating-live-gateway-recovery.md)의 CAS·현재 권한·원래 역할 DB 검사와
[명시적 scope 재승인](serving-scope-approval.md)을 재사용한다.

## 복귀 계약

원래 유지보수 완료 기록, 두 중지 intent/done, 이전 활성화와 CREATE 원장을 그대로 읽고 SHA·header·체인·
잠금·UID를 대조한다. 현재 scope와 원래 11개 객체의 소유권, 현재 승인과 승인자를 다시 검사한다.
과거 plan·승인·철회 receipt를 덮어쓰거나 새 source로 과거 실행을 증명하지 않는다.

허용하는 차이는 같은 노드의 현재 boot, 원래 제품 controller/PVC에서 파생된 현재 DB·OIDC Pod 주소,
중앙 API에서 실제 실행 중이며 containerd ref/content가 일치하는 이미지와 공개 release manifest다.
중앙 API의 제품 컨테이너와 같은 이미지의 보조 컨테이너도 모두 Ready·imageID를 대조한다.
gateway는 기존 단일 CPU 컨테이너·역할·TLS·자원·SA를 유지한다. GPU·host mount·capability를 추가하지 않는다.

과거 설치 기록은 `load_retained_bundle`로 schema066부터 현재 버전까지 원래 바이트와 SHA를 검증해 읽는다.
새 설치의 `load_bundle`은 여전히 현재 schema만 허용한다. 이 읽기 경로는 DB migration이나 현재 설치 수용이 아니다.

복귀 이력은 backup 마운트 등 절대 경로의 소유자 전용 0700 디렉터리에 둔다. 파일 0600·정규 파일·
canonical 경로·inode·fsync·exclusive writer를 유지하며 symlink를 거절한다. 기존 원래 `/tmp` 이력을
사본으로 대체하지 않고 읽는다. 필수 복구 자료를 새로 `/tmp`에만 보관하지 않는다.

## 운영 순서

현재 설치의 DB 분리 역할과 CA/SNI `verify-full` 연결을 준비한다. 자격은 비공개 파일로만 전달하고 출력하지 않는다.

1. 같은 scope의 owner 완료 기록과 기존 route renderer로 catalog를 확인한다. 이미 설치된 권한은 원래
   receipt의 UID·본문으로 재사용한다. 철회됐다면 원래 철회 이력을 보존하고 같은 권한만 공식
   `serving_catalog_scope_access prepare`와 `execute`로 새 원장에 설치한다. 철회 receipt를 지워 재생하지 않는다.
2. `python -m scripts.resume_pilot_gateway prepare`에 `--directory`, `--maintenance-directory`,
   `--runtime-update`, `--product-secret-uid`, `--catalog-directory`, `--kubeconfig`, `--database-url-file`을 준다.
   runtime JSON은 `image {reference, config_id}`와 base64 공개 `release_manifest`다. 현재 중앙 Secret의
   모든 바이트 hash, 원래 중지 spec, 완전 CPU census 두 번, 두 원래 DB 역할의 옛 연결 부재,
   CRI·boot·로컬 이미지 내용을 확인한다. CREATE·CAS·GPU 호출은 없다.
3. 저장된 같은 계획은 `verify`로 재검사한다. 가변 census 표본은 새 verification 파일에 추가하고
   처음 준비 기록을 덮어쓰지 않는다. catalog는 현재 승인과 같은 소비자 UID의 선언된 spec으로만 연결한다.
   원래 권한 계획·receipt·grant UID/body를 효과 직전에 다시 검사하며 이 연결은 GET-only다.
4. `inputs`는 원래 역할 Secret의 자격·TLS 바이트를 보존하고 공개 `release.json`만 현재 manifest로
   바꾼 immutable 입력 Secret 두 개를 기존 Installer로 생성한다. 부분 응답 유실은 원래 intent/UID로
   확인하며 불명확한 CREATE를 자동 재전송하지 않는다.
5. `step --step pause-api`, `pause-worker`, `policy`, `resume-api`, `resume-worker` 순서로 실행한다.
   처음 두 단계는 replicas0을 유지한 채 새 입력·설정 projection과 현재 이미지를 준비한다.
   UID/RV/spec CAS와 원래 writer·내구 intent/done을 사용한다. 기존 동명 client policy만 CAS하고 다른
   peer policy는 보존한다. replicas1 효과 전 이미지 ref/content도 재검사한다.
6. 같은 새 Pod가 Running·imageID 일치·restart0이면 `seal --catalog-directory ...`로 최종 spec,
   Pod/ReplicaSet/Deployment 계보와 현재 catalog를 검사한다. 두 immutable 설정 Secret을 기존 Installer로
   발행하고 새 Pod UID에 binding한다. 기존 설정·키·원문은 보존한다.
7. 같은 Pod UID의 실제 서버 child·역할 파일·자기 projected SSR/SSAR와 TLS·인증·공식 CLI를 검증한다.
   Ready만으로 서버 기동이나 사용자 실행 수용을 단정하지 않는다. 새 binding으로 새 Draft placement를
   승인한 뒤 별도로 reserve 전 이미지·용량·접근·내구 journal을 준비한다.

각 하위 명령은 같은 `--directory`, `--kubeconfig`, `--database-url-file`을 사용한다.
`verify`와 `seal`에는 `--catalog-directory`도 필요하다. 결과가 불명확하면 원래 디렉터리와 intent를
보존하고 GET으로 효과를 확인한다. plan을 다시 렌더하거나 Pod를 임의 교체해 성공으로 바꾸지 않는다.

원래 CPU startup의 설정 대기 한도는 240초다. 느린 연결에서는 마지막 두 CAS 사이에 DB/proxy를 다시
열지 말고 공식 Python 함수에 같은 **현재 새 Session**을 사용한다. `core.cas_step(session, directory,
plan, step)`은 각 단계의 기존 검사를 그대로 수행한다. seal 조회 연결도 읽기 전용으로 미리 준비할 수 있지만,
설정 발행은 반드시 CAS5 완료 뒤 `run_pilot_gateway_recovery.seal(args, session_class=..., catalog_context=
resume_pilot_gateway.catalog_context)`로 수행한다. 이 연결 재사용은 과거 프로세스·FD 채택이나 권한 캐시가 아니다.
대기 한도를 넘긴 Pod를 restart0으로 간주하거나 설정 검사를 생략하지 않는다.

## 설정 일부 발행 후의 중지

`scripts/retire_partial_gateway.py`는 CAS5 뒤 seal이 실패한 경우의 **중지 전용** 도구다.
`sealed.json`이 없어야 하며, 원래 context·plan·activation·activation-history 네 파일의 바이트를
고정한다. 설정별 CreateIntent·Created 이력과 현재 실제 UID/body를 대조한다. CreateIntent만 있는
객체가 실제 존재해도 이를 Created 영수증이나 완료된 activation으로 소급 승격하지 않는다.
없어진 완료 객체·다른 UID/본문·출처 변경은 거절한다.

`prepare --directory <새 내구 디렉터리> --gateway-directory <실패한 복귀 디렉터리>`에 기존
`--kubeconfig`, `--database-url-file`을 전달한다. 같은 두 Pod UID·실제 imageID·CPU template·
ReplicaSet/Deployment 계보와 원래 두 Deployment의 replicas1 spec을 확인한다. resource CREATE는 없다.
이어서 같은 새 디렉터리에서 `step --step pause-api`, `step --step pause-worker`, `verify`를 수행한다.
각 명령은 같은 자격 파일 인자를 사용한다.

중지는 기존 `guarded_cas_step`의 writer·UID/RV/spec CAS·불변 intent/done·응답 유실 시 재전송 금지를
그대로 사용한다. 완료 상태는 원래 신뢰된 CPU 검사로 새로 중지한 두 Pod UID의 완전 cgroup census
두 번·CRI·boot와 자기 역할 DB의 해당 주소 연결 부재를 확인해야 한다. Pod/API 부재는 검사 대기 조건일
뿐 종료 증거가 아니다. 기존 설정·Secret·권한·원문을 지우지 않고 원래 미완료 이력을 보존한다.

이 결과는 새 복귀 세대나 GPU 실행을 허가하지 않는다. 다음 복귀에는 부분 발행 중지 기록을 명시적으로
연결하고, 설정 발행 검증과 Kubernetes projection 지연을 수용할 기동 대기 예산을 구현·시험해야 한다.
240초 한도를 단순히 무시하거나 현재 재시작한 Pod를 새 restart0 binding으로 취급하지 않는다.

## 검증 경계

CPU 복귀 검사는 `scripts/pilot_gateway_cpu.py`를 변경하지 않고 재사용한다. API404·Pod 부재만이 아니라
현재 boot의 완전 cgroup census와 CRI, 원래 역할 DB 연결을 확인한다. 이는 CPU 제어면 복귀 증거이며
GPU 물리 반환·fence·실제 계산·비영 정산의 증거가 아니다.

중앙 usage/release·원장·Credit·Unknown·retirement·호출 slot은 이 도구의 변경 대상이 아니다.
후속 P1은 같은 GPU의 새 정상 실행·원문/head/ACK·종료·차단·비영 중앙 정산이고, 이후 동일 설치 P2와 P3를 수용한다.
