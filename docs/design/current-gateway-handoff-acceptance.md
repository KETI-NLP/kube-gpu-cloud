# 현재 gateway 인계·설치된 사용자 경로 실제 수용

2026-11-17 KST · 기반 `e0276ccf` · schema068 유지.
[현재 상태](status.md) · [검증 기록](../evidence/current-gateway-handoff-acceptance-2026-11-17.json).

기존 개발 설치에서 gateway를 새 실행 구역에 **실제로 연결·복귀·seal**했다.
직전의 목적지 준비만 완료한 상태와 다르다. 현재 배치 승인과 설치된 CLI도 확인했지만,
새 native/S1·GPU 실행·비영 중앙 정산과 첫 배포판 전체 수용은 아직이다.

## 현재 구역과 실제 변경

현재 관리 subject·클러스터/namespace UID·노드 UID/boot·API Pod UID·중앙 Secret 전체 hash를 먼저 확인했다.
3노드는 Ready이고 직전 `ae62a1b8`를 포함한 기존4구역은 Absent였다. 만료 구역의 Ready 전용 renew나 과거 Unknown 재실행은 하지 않았다.

- 새 scope `4ebe7670-6188-481c-b08e-87267b748c3e`: **Ready revision3**, 원래 renderer의11객체 UID 확인.
- namespace `gpu-platform-p-13be347a-4ebe76706188`, UID `773c10e5-d149-47ca-ad58-f9566df14b91`.
- Queue `gp-serve-4ebe76706188`. 기존 프로젝트·pool·두 노드·자원/default·이미지·명령·저장소 범위를 유지했다.
- 정책은 공식 CAS **6→7**로 revision/기한만 변경했다. 기존 `01dd10f8/Draft1`을 재사용했으며 새 Draft·예약은 생성하지 않았다.

구역/정책 기한은 **2026-11-18 12:23:32 KST**다. 이 문서의 snapshot은 기한 경과 뒤 현재 승인이 아니다.
현재 실행 전 다시 검사하고, Ready 재승인과 Absent 신규 생성을 구분한다.

scope worker만 원래 UID/RV/전체 spec CAS로1→0→1하고 원래 설정·Ready1 복귀를 대조했다.
배치 Pod 부재를 이 worker의 CPU 종료나 GPU 반환 증거로 사용하지 않았다.
공식 one-shot owner는12turn·GET12/POST11/DELETE0으로 완료했고11객체의 create_attempts는 모두1이다.
직전 CreateRejected의 원인을 이번 결과로 소급 확정하지 않는다. 같은 owner의 named GET/DELETE 권한4개도 설치·재생0을 확인했다.

## 지워진 과거 제어 이력 복구

최초 읽기 전용 유지보수 준비는 과거 `/tmp/gpgateway-successor.y2fpj7mt` 누락으로 CAS 전에 멈췄다.
현재 인계 계보가 참조하던 과거 gateway4파일·중지6파일, 총10개가 `/tmp`에서 없었다.
backup mount의 기존 보존 사본을 현재 보존 context의 원래 SHA256과 전부 대조한 뒤,
비어 있는 정확한 과거 경로에 owner-only·배타 생성·fsync로 같은 bytes만 복원했다.
전체 선행 이력32파일의 기존 hash 검증도 통과했다. 원본 계획·영수증·불변 원장을 편집하지 않았다.

이는 **과거 제어 데이터의 복구**다. 복사본으로 현재 실행 권한을 얻거나 옛 SSH/FD/프로세스를 채택하지 않았다.
실제 중지·복귀는 그 뒤의 현재 권한/UID·CPU/DB 검사로 별도 수용했다. DB 복원·RPO/RTO 수용도 아니다.
새 원장/증거는 backup mount에 보관하며, `/tmp` 정리 전에 선행 참조와 정확한 보존 사본을 확인해야 한다.

## gateway의 실제 중지·복귀

기존 closed-scope handoff·maintenance·resume 도구와 원래 생성/CAS 원장을 사용했다.
실제 활성 gateway의 직전 owner `348e6215`에서 인계했으며, 목적지만 준비했던 `ae62a1b8`를 활성 선행자로 꾸미지 않았다.

1. 원래 TLS bytes의 새 목적지 Secret/Role/Binding3개를 설치했다. 같은 원장 재생의 추가 생성0을 확인했다.
2. 원래 CPU Deployment2개를 UID/RV/spec CAS로 중지했다. 실제 host CPU cgroup census2회·CRI Ready와
   원래 `gp_api`/`gp_user_serving_worker` 역할의 verify-full/READ ONLY 연결 종료를 확인했다.
3. 같은 route SA의 기존 제한 접근10개를 새 namespace/owner Queue에 설치하고 정확 재생 POST0/DELETE0을 확인했다.
   일반 Secret 읽기·Pod exec·직접 Pod 생성/삭제·namespace/RBAC 쓰기 권한을 추가하지 않았다.
4. 현재 중앙과 동일한 이미 캐시된 terminal-loss runtime을 사용했다. 입력3개·정지 설정 CAS3개·기동 CAS2개와
   설정2개 생성/seal을 수용했다. 이미지 build/import·원래 Secret 덮어쓰기·자격 회전은 없다.
   기존360초 DB 전송 한도를 늘리지 않고 두 기동 step과 seal을 각각 새 명시적 연결에서 실행해 모두 종료했다.

총 새 Kubernetes 객체는 **33개**(scope11+worker 접근4+TLS3+catalog10+복귀 입력3+기동 설정2)다.
gateway CAS는 중지2+정지 설정3+복귀2의7개이며 scope worker CAS2개와 구분한다.
원래 두 Deployment UID는 같고, 새 API Pod `4af72d3e`·worker Pod `92008c7c`는 **Ready2/restart0**이다.
중앙4개 Deployment UID/spec·Secret 전체 hash를 대조했다. 노드/driver·Rancher·BPF·GPU/reset/reboot·DB migration·source 회전은0이다.

## 실제 사용자 경로와 이전 권한 철회

현재 gateway를 통해 배치 profile `544fe580-4230-4430-8658-f66dec571a2e`의 Approved generation1을 게시했다.
같은 기존 Draft·새 구역11 UID·Queue/SA/default-deny/quota/LimitRange·새 gateway binding을 고정했다.
현재 배치 의존성 검사와 사용자 preflight가 통과했으며 예약·실행/물리 권한은 부여하지 않았다.
새 gateway Pod의 **설치된 gpuctl**로 원래 CA/SNI·기존 issuer/subject를 사용한 GET5개가 모두 exit0이었다.
짧은 token은 메모리·해당 CLI의 자기 `/dev/shm` 임시 파일만 사용했고 제거했다. Kubernetes token을 전달하지 않았다.

새10경로와 disjoint인 옛 catalog10개의 원래 UID/RV를 대조했다. 이미 없는2개를 제외한8개만 공식 철회했고 재생 DELETE0이다.
철회 뒤 현재 gateway endpoint에서 배치 검사를 다시 통과하고 새 catalog/11 UID도 GET-only 재검사했다.
최종 기존13개 실행 view·quota view·사용자 Credit 노출은 시작 전과 같다. 이는 전체 금융 DB snapshot이 아니며
Unknown·물리 반환·정산의 증거로 확대하지 않는다. 성공한 업무 API 변경은 scope plan/Apply·정책·배치 승인4개다.

## 중단 기록과 검증 수준

목적지 준비 첫 어댑터는 단계 출력과 공식 새 출력의 경로가 같아 CREATE 전에 거절됐다. 원본을 보존하고 별도 출력으로 진행했다.
배치 PUT은 처음 중앙 endpoint에서 ApiError로 거절됐다. 최초 HTTP 상태/code는 어댑터에 보존되지 않았다.
고정 control-binding 계약상 새 gateway endpoint가 필요하다는 코드 분석과, 실제 gateway GET의 NotFound를 구분해 기록했다.
같은 profile/body/CAS0/멱등키로 gateway에 게시·조회·검사를 수용했으며 중앙의 정확한 최초 오류 code를 소급 확정하지 않는다.
그 사이 공개 CA의 필드 이름을 잘못 쓴 KeyError도 gateway HTTP 전 실패로 보존했다. 제품/권한 검사는 완화하지 않았다.

관련12전체파일 **367수집/367실행/367통과**, 실패/오류/skip/중복0·경고2다. pytest847.48초/runner850.48초다.
신규 pytest0·직전361/688 미합산·전체 저장소 전수는 미실행이다. 실패/경쟁/재시작·불명확 CAS/CREATE·권한 철회·원본 보존 회귀를 포함한다.
새 `/tmp` PG 종료·제거·2,386 source pin 동일·SQL001..068/uv.lock/원본11/동결45/내구92·보존35 비기동을 확인했다.
직전 감사191참조와 이번 감사469참조를 검증했다. 제품/시험 Python·SQL·lock 변경0이며 실제 인계 수용 기록을 갱신한다.

다음은 현재 native·관측/operating TLS·노드 입력을 기존 원래 pair에 완성해 예약 전S1 → 같은 사용자 LWS GPU/raw/headACK/end/fence →
기존 중앙 비영 정산·반환과 지원P1을 수용하는 것이다. 완료한 gateway 인계·GPU-free 수명·사고 종결을 반복하지 않는다.
그 뒤 같은 설치 P2 사용자 여정 → P3 비영 복원/RPO·RTO·고정RC/최종 전체 회귀가 필요하며 첫 배포판은 미완료다.
