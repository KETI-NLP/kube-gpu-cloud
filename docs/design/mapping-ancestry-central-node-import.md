# 최신 계보 중앙 이미지의 실제 반입과 CPU 수용

2026-10-24 · 개발 v0.829 / schema064 · 검증 기준 `32cbcd555f90fe47723a4864575cfb9233254751`.
[검증](../evidence/mapping-ancestry-central-node-import-2026-10-24.json) · [현재 상태](status.md).

## 완료한 실제 범위

[준비한 정확 이미지](mapping-ancestry-offline-supply.md)를 기존 공식 secure-import/TLS 전송/
내구 journal/노드 검증/CPU smoke 경로로 workstation1에 반입했다. 새 공급기·회계기·제품 코드는
만들지 않았다. [Spark 비활성 설치](mapping-ancestry-arm-inactive-install.md)는 반복하지 않았다.

현재 subject·CA/context·namespace/node UID와 boot·원래 완료 parent/access/shared Secret·
중앙4개 Deployment→ReplicaSet→Pod 소유관계와 Ready·DB Pod·OIDC를 확인했다.
Secret/DSN은 메모리에서만 비교했다. 제품4개는 자기 DSN만 사용해 기존 설치 검증기로
schema064·owner 신원과 기대5역할의 플래그/ACL을 읽기 전용 검증했다. principal 이름5개만
stdin으로 보냈고 다른 역할의 DSN/비밀번호는 전달하지 않았다. migration 재인증/DDL/DML은0이다.
순수 전환 계획은 release 정보와 이미지 참조를 바꾸며 DB/route/다른 Secret 값을 보존한다.
이미 schema064이므로 migrate/bootstrap을 반복하지 않았다.

## 정확 이미지와 전송

새 ref는 `gpu-platform-pilot-runtime:local-v0829-ancestry-0fabe6c62c71`이다.
config ID는 `sha256:3912a4e088763fe3515b360f3df760c506c61dc0cf8868f1ea760643eddffa4f`이며
registry digest와 구분한다. 노드에서 확인한 OCI index manifest는
`sha256:b71a75976f044ca56af33ea3f6d739b04595cf2d5557f24a4bb87c76c4d8466d`다.
전송 gzip은 132271080byte/SHA
`3f63df080d2213b043c90fdccd5b6b97f73de5a0b1ec831fa4e873ee154a7636`,
원래 tar는 315190784byte/SHA
`9b3e66c98c6341006a71f5d1690a2fd144deb6340c8e120af780fc55f2b0f1b2`다.

기존 승인 endpoint `10.1.92.1:18766`과 수신자 `10.1.92.11/32`만 사용했다.
전용 /tmp0700/파일0600에 임시 TLS/bearer와 고정 pilot 자격을 보관했으며 출력/커밋하지 않았다.
서버 자기 PID/birth와 정확 LISTEN을 확인하고 server dry-run4개 후 임시 자원4개를 생성했다.
원래 서버 exit0·다운로드1회·내구 `AckCommitted`를 확인했다.
`client_received_ack_response_verified`는 false다. 이 artifact ACK는 source/S1의 head/ACK나
Raw COMMIT·물리 반환·정산 권위가 아니다.

원래 import Pod UID `b2ae4bdc-00c5-4d61-95ff-b2a558326cf9`는 Succeeded/exit0/restart0다.
기존 helper에서 제한된 ctr ref/content 읽기로 정확 반입을 수용했다.
CPU smoke UID `3d43929e-26d0-4fbf-b342-a1919f49884a`는 정확 marker/config ID·
Succeeded/exit0/restart0다. nonroot/read-only/cap-drop/SA token0·hostPath0·GPU 요청0이다.
이는 실제 node의 CPU canary 수용이다. 앞선 개발 호스트의897 payload/15모듈 SHA 검증과
같은 증거로 합치거나 실제62link 장착/source/S1/GPU 실행으로 표현하지 않는다.

## 실패·대기·정리와 보존

초기 역할 검사는 임시 wrapper가 공개 Python 문자열의 들여쓰기를 바꿔 exit1이었다.
같은 코드의 로컬 compile에서 line2 IndentationError를 확인했으며 DB 연결 전 실패다.
보조 코드 형식만 보정한 새 단계에서 역할4개/40명령을 통과했다. 제품 검증기/정책 완화0이다.

초기 dry-run/init의 현재성 조회 로그명이 기존 파일과 충돌해 계획 영수증/저널 생성 전
중단됐다. 로그명을 호출별로 분리했다. 일부 조회 명령은 저장 전에 실패했으므로 전체 실제
명령이 전부 기록됐다고 주장하지 않는다. 최종 기록된 metadata/role 명령은310개(309 exit0,
1 exit1)이며 공식 TLS/HTTP lifecycle journal은 별도다. 최초 반입 검증도 ACK 직후 아직
실행 중인 Pod를 `NodeImportPodNotAccepted`로 거절했다. 같은 UID의 실제 terminal을 기다린
후 읽기 재검증했고 서버/Pod 재시작·재반입은0이다.

임시 import4개와 CPU smoke1개를 원래 UID 조건과 내구 삭제 intent로 정리했다.
일부 DELETE 뒤 부재가 즉시 확인되지 않아 같은 intent를 관찰했고 두 cleanup receipt에서
UID5개 부재/미확인 삭제 결과 없음이 확인됐다. 대체 UID 삭제나 API404의 물리 해석은0이다.
임시 ConfigMap/Secret/정책/Pod만 제거했으며 새 노드 image와 로컬 산출물·저널은 보존했다.
기존 node ref 삭제/prune0이다. 정리한 임시 자원은 재사용/복원 대상이 아니다.

전후 각33개 읽기 명령에서 중앙4개·DB Pod·OIDC·parent/access/shared Secret·현재 신원은
원래 snapshot과 동일했다. 제품4개는 기존 f5e964e8 이미지이며 Secret/Deployment CAS는0이다.
DB fingerprint/잔액을 이번에 조회한 것은 아니며 DB/Unknown/Credit/slot 쓰기는0이다.
보존35DB/source365 키·원문 접근0·SQL001..064/uv.lock·원본11/동결45·역사 Raw/Gap 보존이다.

## 관련 회귀와 감사

원래 session50558/PID4185797/birth922188587의 **8전체파일351수집/351실행/351통과**·
1053phase·pytest/driver exit0·JUnit35.571초/경고2다. 정확 전송·secure-import dry-run/lifecycle·
node 검증·no-hostPath smoke·rollout CAS의 변조/실패/경쟁/재시작 회귀다.
처음 sandbox 실행은340통과/11실패(직접 socket PermissionError10개와 서버 경쟁0개 생성
assertion1개)였다. 제품/TEST 변경 없이 loopback을 허용한 환경의 새 /tmp에서 전체8파일을
통과했다. 초기340·과거351/260/312를 합산하지 않는다. 새PG/SQLite·전체 프로젝트 수집/실행·
새 Ruff/mypy0이다. 시험 두 cohort 전후와 실제 정리 후까지4196파일 SHA가 같다.

문서 전 `/tmp/gp-ancestry-central.bYbAgfZa/audit-result.json` SHA
`d24938e8b456e94811bff12ca3661b8ef0780ba64fa9f83b98483f6660bf1a5d`/542참조가 원래
시험/실패·phase/JUnit/terminal·현재성·전송·실제 반입·smoke·정리·정확 산출물을 결속한다.
감사 스크립트의 처음 명령수32/실패 문자열11개 가정은 각각 실제33/직접10개로 보정했다.
새 실제 작업이나 제품 계약 완화로 해결한 것이 아니다.

문서 후 검토는 변경11파일·감사542참조·원래4196 비문서 SHA·SQL64/lock·빌드도구161/
upstream1409 보존, 요구사항268/원본hash11·상대링크9600개·fence 균형을 통과했다.

## 다음 필수 개발·시험

다음 공급 단계는 새 HEAD/current 권한·UID·parent/Secret·DB역할·영향을 다시 대조한
**공식 Secret+제품4개 Deployment CAS 전환**, 실제 image/Ready/API·worker와 기존 데이터
보존 검증이다. 완료한 이미지 반입/CPU smoke·Spark 설치·uncordon/RW3는 반복하지 않는다.

P1-O3/R2 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence와 같은 실제
사용자/source/S1/Raw/archive/headACK·유실/재전송/재시작/current·비영GPU 중앙정산/다중노드는
계속 필수다. 별도27map/14program 비장착 BPF scope 승인 미수신·우회0이며 이 반입이 그
승인이나 물리 증거를 대신하지 않는다. 이후 동일P2 공식 사용자 여정·복구→P3 무결성/
공동복구/RPO-RTO/동시·in-flight/최종 전체 회귀/RC를 닫는다. **첫 배포판 미완료**다.
