# R2 권한 교체 승인과 workstation1 연결 장애

2026-11-01 UTC · 기준 commit `3de9084e` · v0.829 후속 · schema066.
[검증](../evidence/operating-r2-node-outage-2026-11-01.json) ·
[직전 전체 로컬 회귀](operating-full-regression-acceptance.md).

## 승인과 실제 수행의 구분

사용자가 같은 gateway의 **scoped RBAC10 설치·검증 후 이번 미사용 generic10을 원래 UID 조건으로 철회**하는 범위를 명시적으로 승인했다.
앞선 자동 검토 거절 이력은 보존하지만, 이 동일 범위의 승인을 다시 요구하지 않는다.
더 높은 kubeconfig가 필요한 상황이 아니다. 현재 인증은 `user-25cp2`로 성공했다.

기존 공식 prepare/execute/replay/verify/revoke 경로를 사용하기 전 현재성 확인에서
원래 gateway Pod 집합이 달라 검사가 실패했다. 처음 6회의 인증/metadata 조회는 성공했고,
**새 RBAC 생성0·기존 RBAC 철회0**인 채 원래 실패 기록을 보존했다.
현재 DB/Ready/원래 소비자 확인을 건너뛰어 RBAC만 설치하거나 임의 적용 명령으로 우회하지 않았다.

독립적인 로컬 정책 검증은 완료했다. 기존·새 렌더 각각 10개를 공식 해석기로 읽고,
객체 이름/roleRef 이름 대응을 제외한 모든 필드를 대조했다.
같은 namespace/ServiceAccount UID와 기존 규칙을 유지하며 실제 권한 차이는
RuntimeClass GET 대상 **`nvidia` → `gpu-platform-scoped` 한 곳**뿐이다.
이는 설치·권한 행사·GPU 검증 통과가 아니며 pytest 시험 개수로 세지 않는다.

## 실제 연결 장애의 근거

추가 읽기 전용 **28회 모두 성공**으로 node/Lease·R2/gateway Pod/Deployment·PVC·RBAC metadata를 확인했다.
관찰 시작은 `2026-11-01T05:24:31Z`다. Secret 조회·exec·클러스터 쓰기는 0이다.

- workstation1의 Ready는 Unknown이며 원인은 `NodeStatusUnknown`이다.
  마지막 기록된 Lease 갱신은 **11월 1일 04:13:28 한국시간**이고,
  unreachable taint가 기록된 시각은 **같은 날 13:30:19 한국시간**이다.
  두 시각을 같은 장애 발생 시각으로 합치지 않는다.
- 개발 호스트에서 같은 네트워크의 `10.1.92.11`로 향하는 경로는 존재하지만,
  ARP 이웃 상태는 FAILED이고 SSH22·Kubernetes6443 연결은 모두 errno113/No route to host다.
  이는 연결 불가 증거이지 전원 꺼짐·디스크 고장·GPU 반환의 확정 증거가 아니다.
- spark-6bd6와 workstation2는 Ready True이고 Lease가 갱신 중이다.
  workstation2의6443 TCP 연결은 성공했다. 이 TCP 성공만으로 etcd/전체 제어면 정상까지 수용하지 않는다.
- R2 API/worker/OIDC/DB와 gateway의 원래 Pod는 workstation1에 있고 Ready False/삭제 진행 상태다.
  대체 Pod도 같은 nodeName으로 Pending이다. 삭제 중인 원래 Pod의 오래된 Running/container-ready 값은 현재 정상 실행 증거가 아니다.
- R2의 DB·archive PVC는 metadata상 Bound다. 이것만으로 데이터·파일시스템·복제본 정상이나 안전한 강제 detach를 추정하지 않는다.
- 개발 호스트 루트는 1.8T 중 14% 사용/약1.5T 여유이며 backup 파일시스템은 82% 사용/약607G 여유다.
  이번 연결 장애를 개발 호스트 루트 용량 부족으로 판정하지 않는다.

사용자에게 workstation1의 화면·전원·랜 연결 상태 확인을 요청했다.
자동 reboot/reset·강제 Pod 삭제·taint 제거·서비스/DB의 다른 노드 이주·PVC detach는 수행하지 않았다.
원래 프로세스 생존과 저장소 접근을 확인할 수 없으므로 이런 동작으로 현재성을 가장하지 않는다.

## 보존과 검증 수준

이번 제품/운영 도구/TEST/SQL 변경은 0이며 공개 문서는 현재 장애와 승인 상태만 갱신한다.
제품933/3ab·SQL001..066·uv.lock·원본11/동결45와 보존35DB를 유지한다.
이번 DB/PVC/Unknown/Credit 변경0이며, 장애 중 DB 내부의 현재 예약/예산 값은 새로 검증하지 못했다.
기존 Unknown180 이력은 과거 기록으로 보존하고 현재 읽기 확인으로 재분류하지 않는다.

전체 로컬 회귀의 **6ead2f77/33,847 수집·실제 실행·통과**는 이미 완료한 증거로 유지한다.
이번에는 전수·관련 pytest를 재실행하지 않았고 문서·정책 대조/증거 검증만 별도 수행한다.
실제 source/NRI/GPU/독립 allocation-fence/비영 정산·첫 배포판은 미완료다.

비공개 증거는 `.local/regression-evidence/operating-r2-scoped-20261101/`의
승인·최초 현재성 실패·로컬 정책 대조·추가 실제 진단 원문과 실행 코드를 보존한다.
공개 검증 자료는 그 SHA만 연결하며 자격·Secret·관측 원문은 포함하지 않는다.

## 다음 개발·시험

1. workstation1 연결 복구 후 현재 node/boot/Lease·실제 RKE2 상태와 같은 DB/PVC의 정상 복구를 확인한다.
   Pod/연결 부재를 프로세스 종료나 물리 반환으로 해석하지 않는다.
2. controller가 교체한 Pod는 새 UID로 공식 복구/current 절차를 거친다.
   원래 receipt를 덮어쓰거나 과거 Pod 신원으로 채택하지 않는다.
   같은 Draft/scope/gateway·권한·예산·scope 만료도 재검사하고 TTL을 임의 연장하지 않는다.
3. **이미 승인된** scoped10 설치 → current/정확 replay/검증 → 이번 미사용 generic10의 원래 UID/RV 조건 철회를 수행한다.
   이후 예약 전 원래 소비자 종료·단일 gateway 소비자 전환을 검증한다.
4. **P1-O3/R2** 실제 NRI/source/raw/archive/headACK/current·유실/재전송/재시작·GPU/LWS/TLS·독립 심사·
   기존 중앙 비영 정산/다중노드 → 동일P2 공식 사용자 여정 → P3 배포/장애/복구/runbook/RC를 수용한다.
   완료한 설치/전수를 반복하거나 선택 기능을 추가하지 않는다.
