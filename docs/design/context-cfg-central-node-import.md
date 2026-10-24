# CFG 보정 중앙 이미지의 실제 반입·CPU 수용

2026-10-24 · 개발v0.829/schema064 · 검증 기준 `bb35001abf88d1b511af2b2bdf4bb8142c8416e8`.
[검증](../evidence/context-cfg-central-node-import-2026-10-24.json) · [현재 상태](status.md).

후속 [공식 중앙4개 CAS·DB149 보존](context-cfg-central-runtime-rollout.md)도 완료했다.
아래3912a4e0/CAS0과 다음전환 계획은 반입 시점 이력이며 새current는 후속완료parent다.

## 완료 범위와 현재성·역할

[준비한 정확 이미지](context-cfg-offline-supply.md)를 기존 공식 secure-import/TLS/내구 journal/
node ref·content 검증/CPU smoke로 workstation1에 반입했다. 새 공급기·회계기·제품/TEST 코드는
추가하지 않았고 [완료 ARM 비활성 설치](context-cfg-arm-inactive-install.md)도 반복하지 않았다.

현재 subject·CA/context·namespace/node UID/boot·완료parent eb9bc8be/access/shared Secret과
중앙4개 Deployment→ReplicaSet→Pod 소유관계·Ready·DB Pod/OIDC를 확인했다.
Secret/DSN은 메모리에서만 비교했다. 제품4개가 자기 DSN으로 기존 설치 검증기를 사용해
schema064·owner·기대5역할 flags/ACL을 읽기 검증했다. stdin은 principal 이름5개뿐이고
다른 역할 DSN/비밀번호를 넘기지 않았다. migration 재인증·DDL/DML은0이며 이미064인
migrate/bootstrap을 반복하지 않았다. 순수 전환 계획은 release/이미지 외 DB/route/Secret을 보존한다.

## 정확 반입과 CPU 결과

ref `gpu-platform-pilot-runtime:local-v0829-cfg-209b6e2e78c7`, config ID
`sha256:9b591ea4f01f0491919dd6dbfc6840fbc780d7cab95bc523b81b819cbbc43746`를 수용했다.
노드 OCI index는 `sha256:2d1e436625bbfaa6bfa445bd006c0ba31b13e0732397d21d1246130517db04f4`다.
전송 gzip132261901byte/SHA `b71af17bb18f5a0efda9733d86b4c130259379b3993f0a156d0251e5918cdcb4`,
원래tar315190784byte/SHA `33c352b9eb8b96ac023a27126ab6d6a5579499073a7eb753017ba1bb805779fd`다.

기존 승인 endpoint10.1.92.1:18766·수신자10.1.92.11/32만 사용했고 임시TLS/bearer/pilot
자격은 전용/tmp0700/파일0600에 보관했다. 원문/자격은 출력·커밋하지 않았다.
server dry-run4개 뒤 원래PID/birth·자기LISTEN을 확인하고 journal로 임시4개를 생성했다.
원래서버exit0·다운로드1회·내구 AckCommitted/receiver_ack_durable을 확인했다.
`client_received_ack_response_verified`는 false다. artifact ACK는 source/S1 head/ACK·
Raw COMMIT·물리 반환/정산 권위가 아니다.

import Pod UID `8b8deeff-95b4-47c8-8bd2-4b1a68560b68`의 Running→container exit0→
실제 Succeeded를 같은 UID로 관찰한 후 검증했다. 아직Running인 Pod를 완료로 추정하거나
서버/Pod를 재시작·재반입하지 않았다. 기존 RO helper의 제한ctr읽기로 ref/content를 수용했다.
CPU smoke UID `3cfcb498-a78a-4bb5-888b-a53b4b411ba1`는 정확 marker/config ID·
Succeeded/exit0/restart0이다. nonroot/read-only/cap-drop/SA token0·hostPath0·GPU요청0이다.
이는 실제 node CPU canary이며, 개발호스트897 payload/15모듈/보정CFG 검증과 구분한다.
실제 장착/source/S1/GPU 실행 증거는 아니다.

## 소유 정리·보존

임시 import4개와 CPU smoke1개를 원래UID와 내구 삭제intent로 정리했다. 삭제 요청 직후
부재를 가정하지 않고 같은 journal을 관찰해 cleanup receipt2개에 UID5개 부재·미확인 삭제
결과 없음이 기록됐다. force·대체UID 삭제·재생성0이며 API404를 물리 반환으로 해석하지 않았다.
임시 ConfigMap/Secret/정책/Pod만 제거했고 새 node image·옛ref·로컬 산출물/저널은 보존했다.
기존image prune0이며 정리한 임시 자원은 재사용 대상이 아니다.

전후각33개 읽기 명령에서 중앙4개·DB Pod/OIDC·완료parent/access/shared Secret·현재 신원은
원래 snapshot과 동일했다. 중앙4개는 여전히3912a4e0이며 Secret/Deployment CAS는0이다.
DB fingerprint/잔액은 이번에 조회하지 않았고 DB/Unknown/Credit/slot 쓰기도0이다.
metadata/역할 기록289명령 모두exit0이며 실제TLS/HTTP lifecycle은 별도journal이다.
이289개를 모든 실제 transport GET의 완전한 로그라고 부르지 않는다.

## 관련 회귀·감사와 다음 개발/시험

같은4208파일 SHA의 **8전체파일351수집/351실행/351통과**·1053phase·원래pytest/driver
exit0·JUnit34.992초/경고2다. 정확 TLS 전송·secure-import dry-run/lifecycle·node검증·
no-hostPath smoke·rollout CAS의 실패/변조·경쟁·재시작 회귀를 포함한다.
loopback이 필요한 시험은 처음부터 허용된 환경의 새/tmp에서 실행했다. 이번 초기실패0·
제품/TEST/SQL/lock 수정0·새Ruff/mypy0·전체프로젝트전수/새PG/SQLite0·이전296/351 합산0이다.

감사 `/tmp/gp-cfg-central.WMYlKtRZ/audit-result.json` SHA
`8371ef4eca67b2ee7ae9690ba7e109f2f22c658e03d413428e90ed63d6b8c664`/496참조가
원래 source/phase/JUnit/terminal·current/role·전송·실제반입/CPU·소유정리/보존을 결속한다.
bb35001a 일회 guard는 문서 커밋 뒤 재생하지 않는다. SQL001..064/uv.lock/원본11/동결45·
역사Raw/Gap·보존35DB/source365 키/원문·Unknown/Credit/slot을 보존했다.

**다음 P1-O3/R2 공급 단계:** 새HEAD/current 권한/UID/parent/Secret/역할·영향 대조와
공식 Secret+중앙4개 Deployment CAS 전환, 실제 image/Ready/API·worker 및 DB 데이터
fingerprint/기존 원장·Credit·Unknown 보존 검증이다. 완료 반입/CPU/ARM/비장착/064/uncordon/
RW3를 반복하지 않는다. 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence와
같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/
다중노드→동일P2→P3 무결성/공동복구/RPO-RTO/최종전수/RC는 계속 필수며 첫 배포판은 미완료다.
