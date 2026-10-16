# v0.658 — 같은 설치에 runtime657 실제 공급·기동 수용

기준 `d616572` / schema062. 개발658은 설치자 allowlist/TEST만 변경했다.
실제 제품은 source `7b6330641932a22df41ea791c9bae415606489a2` / image v0.657이며,
개발658과 혼동하지 않는다. [실제·로컬 검증 증거](../evidence/runtime-candidate-pilot-acceptance-v0658-2026-10-16.json).

## 실제 결과와 영향

기존 승인 범위를 현재 cluster/subject·node UID/boot·helper·제품 namespace/
Deployment4·Secret·PVC2·DB Pod UID/Ready와 권한에 대조했다. Spark는 새 커널
7.0.0-1019-nvidia/드라이버580.178.04/Ready이며 이번 OS·펌웨어 변경은 없다.
준비된657 archive를 재빌드하지 않고 기존 공식 TLS18766→workstation1 containerd
import→canonical ref/content 검증→no-hostpath CPU smoke로 공급했다.
원래 TLS 서버 terminal0/내구 ACK·원래 import Pod terminal0·CPU smoke terminal0이다.
config ID `sha256:d33f380ed0cc380e5871d2ff703375b35f25ec8033b5dc24f00d03c07cb5ffdc`는
registry manifest digest가 아니다. AMD 공급이며 ARM 설치 수용은 아니다.

원래 journal·현재 권한·UID 조건부 삭제로 임시 import4/smoke1의 API 부재를 확인하고
cleanup receipt를 봉인했다. 노드 이미지·원문·private 자격은 보존했다.
삭제는 이 증분의 임시 API 객체만이며 다른 pilot/DB/PVC/이미지를 삭제하지 않았다.
API 부재는 GPU 물리 반환 증거가 아니다.

공식 release-only CAS 도구에 검토된 v0.657 literal만 추가했다. 임의 버전·공백 suffix는
여전히 네트워크/쓰기 전에 거절한다. same062·non-release Secret·archive 설정·DB/PVC/
원래 UID·현재 권한·응답 유실 GET 재심사 조건을 완화하지 않았다.
server dry-run 뒤 같은 v0580 설치의 Secret release 자료와 Deployment4 이미지만 갱신했다.
원래 handle의 rollout 완료와 Ready4/restart0/config ID 일치·멱등 재검증을 수용했다.
설치된 핵심 runtime15와 runtime/health의 SHA가 후보 source와 일치하고, 같은 설치의
공식 사용자 API TLS GET이 성공했다. DB 수동 SQL/새 schema·RBAC/host 설정/mount/
observer/source/key/회계기 변경은 없다. 제품 프로세스는 원래 DB에 정상 연결하며,
운영 DB를 전혀 사용하지 않았다는 주장은 하지 않는다. 보존35DB 접촉0이다.

중앙 기존 실행은 ExecutionUnknown/revision6·reservation active·group ApiAbsent이며,
Unknown180µC/Credit exposure blocked·meter source0/report 없음/release false를 유지했다.
GPU 실행·물리 반환·비영 정산·다중노드·전체 P2/RC/첫 배포판 수용은 미완료다.

## 시험·실패 기록·보존

최종 같은 소스 관련12파일 **423 수집/423 실행/423 통과·신규10**, 경고2·실패/오류/
skip0·collection/JUnit exact·JUnit38.074초다. source1632 전후SHA 일치·기존1630 SHA
불변·전체 프로젝트 수집/실행0이다. 앞선 같은 소스386 및 단일 파일129 통과는 합산하지 않는다.
새 /tmp fixture만 사용했고 실제/합성·로컬을 구분했다.

private 어댑터의 PLAN_FILES import 위치 오류는 실제 쓰기 전, pathlib 누락은 API exec 전에
중단됐으며 보정 후 같은 대상 검증이 통과했다. 이미 부재가 commit된 smoke의 두 번째 Delete는
거절됐고 객체 재생성/권위 승격은 없었다. 실패 원문을 최종 성공과 함께 private로 보존했다.
SQL001..062/uv.lock/원본11 hash/동결/native/서명/민감 dump·oldGap/Unknown180을 유지한다.

## 다음 필수 개발·시험

P1-O3/R2의 적격 shared/export/deferred/DMA 전체 반환 출처·원래 end/fence/완전 host FD-VMA와
기존 ALL 호환 경계를 닫고, 같은 user grant 전 capture/GPU/S1/raw/archive/headACK/current를
기존 중앙 usage/release·원장/Credit의 비영 정산으로 연결한다. RM root 종료·UVM 일부 계수·
pin 존재·ACK만으로 전체 반환을 승인하지 않는다. 과거 Gap/Unknown을 소급 해제하지 않는다.
준비/공급한657의 재빌드/import/rollout을 다음 작업으로 반복하지 않는다.
이어 실제 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3
장애/복구·runbook/RC·고정 소스 전체 회귀가 남는다. 첫 배포판은 아직 완료되지 않았다.
