# v0.625 — 원복 archive 서명 체인·factory 모듈 백업·복구 도구 로컬 시험

기준 `ce0e927` / schema062. [v624 실제 관리 접속](spark-maintenance-management-acceptance-v0624.md)을 이어 승인된 원복 준비를 수행했다. [이번 증거](../evidence/spark-signed-rollback-preparation-v0625-2026-10-13.json)는 실제 공개 archive/RO host backup·로컬 replay·기존 복구 시험이며 GUI·OS 적용·재시작·GPU·정산·첫 배포판 수용 완료는 아니다.

## 서명 연결을 실제 검증한 원복 파일20개

- 공식 Ubuntu Snapshot `20251021T000000Z`의 `noble-updates`/`noble-security` InRelease를 기존 `/usr/share/keyrings/ubuntu-archive-keyring.gpg`로 gpgv 검증했다. VALIDSIG·Suite/Codename 확인 뒤 각 main/restricted arm64 Packages.xz의 bytes/SHA256을 서명된 Release에 대조했다. host apt update·source/키 변경은 없다.
- v624의14개 arm64 driver deb는 exact Package/Version/Architecture/Size/SHA256이 이 서명 체인의 catalog와 일치했다. 과거 build `.changes`만으로 서명 검증을 주장했던 것이 아니라 이번에 별도 보강한 것이다. 역사적 Snapshot의 진위 검증이지 최신 보안 업데이트 수용은 아니다.
- 추가로 원래6.11.0-1016 kernel image·modules·headers·공통 headers·nvidia-fs와 libnvidia-common-580(all) **6개**를 새 private `/tmp`로 받았다. 36 Range·최종 deb의 bytes/SHA/Package/Version/Architecture를 검증했다. 이전14와 중복 없이 총20개의 서명 연결 archive다.
- headers companion은 실제 Depends의 `linux-nvidia-6.11-headers-6.11.0-1016`이다. 처음 비슷한 이름을 추정했던 진단을 정확한 catalog dependency로 정정·보존했다. 패키지 이름·커널 파일 존재를 의존성 전체 또는 부팅 원복 성공으로 대체하지 않는다.

출처는 [Ubuntu Snapshot 공식 안내](https://snapshot.ubuntu.com/)와 해당 실제 InRelease/catalog/file bytes다. 공개 검색의 비슷한 타인의 장애 사례를 이 호스트의 원인·권한 근거로 채택하지 않았다.

## 공장 설치+1000 모듈은 별도 원본 백업

현재 Spark의 `linux-modules-nvidia-580-open-6.11.0-1016-nvidia`와 `linux-modules-nvidia-580-open-nvidia-hwe-24.04`는 `6.11.0-1016.16+1000`이다. apt policy에서 전자는 installed/status priority100·공개Ubuntu +4가 구분되며, 후자의 current 후보/Canonical NVIDIA PPA 기록도 별도로 읽었다. signed Ubuntu snapshot에는 exact +1000 두 개가 없고, 지정 Canonical PPA의 Superseded exact binary 조회도0이었다. 이 한 조회로 모든 원본 보관소에서 없다고 단정하지 않고, +4를 +1000으로 대체하지 않는다.

기존 승인 RO helper의 exact node UID/boot·현재 root-owned 두 package/version을 확인했다. 패키지 목록의 **파일만** 명시적으로 읽었고 `/`·ancestor directory 재귀 export는 하지 않았다. module/doc9개·해당 dpkg metadata·status와 각 SHA를 private tar로 백업했다. 전후 원본 bytes/SHA·boot와 모든 archive member SHA를 대조했다. 압축 archive는11,540,642 bytes다. 최초 ancestor directory whitelist 진단 실패/0-byte archive는 보존했고, directory를 비재귀 skip한 수정 후 성공했다.

새 private local replay에서 module/doc9개의 bytes/SHA/mode가 원본 manifest와 일치했다. 이것은 **현재 factory 파일의 백업과 로컬 replay**이지 vendor 서명 deb·root UID/GID 복원·dpkg 재설치·실제 host/kernel 로드/boot 원복 수용은 아니다. raw tar를 그대로 live `/`에 푸는 절차로 제시하지 않는다. 원래 S1·source/key/epoch·Unknown에 대한 allocation/fence/반환 권위도 아니다.

## 실제 DB 반출은 실행 전 거절·우회하지 않음

현재v580 PostgreSQL Pod UID `acafc568-a472-4517-9093-6ce4b9e601b5`의 read-only pg_dump를 개발 host `/tmp/gp625.27xsvzI5/maintenance-database.dump`에 저장하고 새 /tmp PostgreSQL에만 격리 복원하는 단계는 자동 안전 검토가 **실행 전에 거절**했다. 현재 사용자·권한·Credit·Unknown·관측 데이터를 포함할 수 있는 payload와 이 구체적 목적지의 명시 승인이 부족하다는 사유다. 해당 dump/DB 접속·restore는0이며 다른 helper/SQL/transport로 우회하지 않았다. 사용자에게 이 exact 범위/0700·0600/원문 비출력·비커밋/기존 DB·35DB·worker·Unknown 불변 조건의 승인을 요청했다. 일반 Spark 유지보수나 과거 다른 pilot backup을 이 새 반출의 승인으로 사용하지 않는다.

이 단계와 무관한 signed public archive·factory public module/doc 백업·로컬 복구 시험은 진행했다. DB export를 위한 준비 script 존재를 실행 또는 backup 성공으로 세지 않는다. 제품 Ready4·own API TLS·DB/PVC·non-release Secret·node boot/helper·Unknown180/ExecutionUnknown6/예약/exposure block 보존을 기존 API GET으로 재확인했다. 기존 issuer/subject의 private token만 갱신·새 Secret/RBAC/issuer0다.

## 로컬 시험과 남은 실행

같은 source1589에서 기존 `test_restore_database_audit.py`와 `test_isolated_restore_drill.py`를 새 `/tmp` PostgreSQL fixture로 수집/실행했다. fixture의 populated graph와 합성 external/kernel 입력을 실제 pilot backup/물리 수용으로 해석하지 않는다. 최종 literal collection/JUnit·동일 before/after source·통과 수·cleanup은 증거에 기록한다. 최초 recorder/runner 로그명 충돌의 예비 자료/JUnit은 보존·최종에 합산하지 않는다. 제품·TEST code 변경0·이번 전수0·SQL001..062/lock/원본11/동결/native/서명 이력·35DB 보존이다.

다음 필수 작업은 exact 승인된 현재 DB 민감 반출/격리 restore와 observation archive·외부 원문/key 백업·회수 경계, factory 모듈의 실제 root 원복 절차 및 승인된 root 유지보수 운영 경로를 확보하는 것이다. root credential을 출력/채팅에 요구하거나 SSH UID1000을 root로 간주하지 않는다. 새 kernel/headers/modules/DKMS·검토한 driver 조합의 서명·의존성·원복 입력과 관리/스토리지 준비를 먼저 확보한다. 그 뒤 승인된 유지보수로 install/build/load/필요boot를 수행하고 same-node actual ALL/headless/native gate를 검증한다. 이어 P1 actual GPU/NRI/raw/headACK/독립 반환/기존 비영 정산·다중 노드→same P2/P3/RC·고정 source 전수다. 선택 HA/지원 확대/중복 회계기·Unknown 강제 해제0·첫 배포판 미완료다.
