# v0.616 — 현재 Unknown source 감사와 policy snapshot 분리

기준 `1dbda49` / schema062. [검증](../evidence/unknown-source-audit-snapshot-v0616-2026-10-12.json). 목표 active·첫 배포판 미완료다.

같은 살아 있는 original tool handle74303/parent828603을 관찰했다. 그룹 `ccb70706-7b36-4c0e-a22f-82bac690c263`의 active Unknown 예약/hold180·ApiAbsent/ExecutionUnknown은 유지한다. native frame2/CPU·NP를 종료·재기동·정리하거나 예산을 우회하지 않는다. 원래 holder의 sleep3600/단기 token은 무한 수명이 아니며, terminal/소실은 반환 증거가 아니다.

기존 RO helper에서 원래 boot/manifest·source directory pin·SQLite inode/bytes·public 등록/current TLS를 읽었다. SQLite는 mode=ro/query_only/trusted_schema=OFF·sidecar 부재·전후 SHA/stat 유지다. private native/signing key·runtime owner를 열거나 new raw/ACK/epoch/키/GPU를 쓰지 않았다. source8 모두 current revision2·raw/ACK/quarantine/central sessions0·이번 original host journal2 부재·원래 native-root pin/빈 상태다. 빈 기록/root는 물리 NeverAllocated/fence/반환 권위가 아니다.

기존 `RuntimeAllocationRawRecovery`는 original bootstrap·lock·signed committed Close가 필요하고, live owner/Open-only/missing Close를 거절한다. fence/physical issuer도 original allocation Closed·claim·kernel/driver custody가 필요하다. 따라서 이번 상태에서 raw-copy recovery나 새 사실 발행을 실행하지 않았다. cleanup용 serving object recovery는 Unknown Create/UID-null에만 적용되므로 이미 UID/ApiAbsent인 이번 그룹의 accounting recovery가 아니다. source8을 새 source/새 key로 회전하거나 과거를 소급하지 않는다.

읽기 전용 감사의 local manifest 위치·tuple/dictionary pin 표현·authority current-registration 응답 계약 오류는 각각 보존하고 원래 네 필드/digest/current/revision2 비교로 바로잡았다. observation API의 revoked/revision 응답을 authority API에 가정하지 않았으며 성공 가정·guard 완화0이다.

offline wheel7·AMD image 후보v0.615(source1dbda49/config ID `sha256:a443095fad799cb50d247352a8bc2e41f059820e8f24dc6a02eca3a01e8eecef`)를 기존 base/cache만으로 network=none/pull=false 빌드했다. full source/wheel/installed payload709·CLI27·기본 CPU 설치 검증은 통과했으나, 추가 health CPU 검증에서 mutable policy snapshot이 `spec`/labels/annotations를 원본과 공유하는 결함을 확인했다. 미배포 후보·원래 archive를 보존하고 target import/rollout을 하지 않았다.

`resource_policy_snapshot`은 전체 결과를 deepcopy해 저장 이후 원본 policy/metadata 변화가 기준값을 바꾸지 않게 했다. 기존 status/RV 제외·UID/owner/spec/generation 검사·launch full/사용량 경합·current 권한/CAS/원자 accounting/Unknown 보존은 변경하지 않는다. 신규3은 spec/labels/annotations 변경의 독립성을 검증한다. 실제 health 실패 원인을 이번 alias 결함으로 소급 확정하지 않는다.

기존 source1dbda49 recovery6파일 **172 수집/실행/통과**·fail/error/skip0·경고3·새 /tmp PG 정리다. 이후 보정된 source의 policy5파일 **136 수집/실행/통과**·신규3·fail/error/skip0·경고2·새 /tmp PG 정리다. 두 cohort는 다른 소스라 합산0이다. 전체606파일 **17,469 수집만/전수 실행0**다. 보존35DB 접촉0·SQL001..062/uv.lock·원본11/frozen45/native70·서명/직전84증거 보존이다.

보정된 source commit `b401f05`에서 별도 wheel/context/image tag `gpu-platform-pilot-runtime:local-v0616`를 재빌드했다. config ID `sha256:379453ad3ec7410f19dd0a58de006f6a204459ad462192d19b9f2875d7bcfed0`·full payload709/CLI27/basic install와 실패했던 동일 health CPU/spec 변화 검출·두 모듈 전체 SHA 검증이 통과했다. 기존 base/실패 후보615/모든 archive를 보존·network none/pull false·target import/rollout0이다. config ID를 registry manifest digest로 쓰지 않는다. 후보616의 immutable source는 b401f05이며 후속 검증 문서 commit과 구분한다.

제품 image586·node host prefix/source8/키/원문/PVC·현재 Unknown과 원래 frame은 보존한다. 다음 필수 P1-O1/O2/O3는 **issued-before-native/Close 부재인 이번 실행에 적용할 적격 independent recovery**이며 기존 raw-copy로 처리 가능하다고 주장하지 않는다. 실제 hardware/driver authority·원래 수명·영향/승인 범위를 확인하고, 새 authority/계량기를 만들거나 metadata/404/timeout으로 해제하지 않는다. corrected 후보의 actual 공급/rollout·관측 준비창→actual NRI/whole/GPU/독립 반환/기존 비영 정산·다중 노드→same P2/P3/RC·전수는 아직 미완료다.
