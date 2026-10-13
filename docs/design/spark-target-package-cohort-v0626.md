# v0.626 — 실제 target27 선택·새 커널 headers·서명 연결 공개 설치자료

기준 `2895f98`/schema062. [v625 원복 자료](spark-signed-rollback-preparation-v0625.md)에 이어 DB 반출 승인과 독립적인 실제 software 준비를 수행했다. [증거](../evidence/spark-target-package-cohort-v0626-2026-10-13.json)는 RO apt solver/catalog·공개 deb 검증이며 actual OS/GPU/정산·첫 배포판 수용이 아니다.

## 헤더를 명시한 실제 조합

same Spark UID/boot/helper·현재 pods/exec 권한을 확인했다. `apt-get --simulate --no-install-recommends install`에 기존610.43.02 driver/compute/persistenced/modprobe와 명시적6.17.0-1018 image/modules/**headers**를 함께 넣었다. 이전 모의 계산에는 새 커널 headers 두 패키지가 없었고, 현재 host에도 새headers·DKMS는 미설치다. 명시한 결과 common headers를 포함한 새/교체27개 선택·solver exit0을 확인했다. GCC/G++13.2와 make는 installed이지만 실제 DKMS install/build/load/boot 성공은 아니다.

driver610는 당시 선택한 후보이며 GB10에서 ALL이 성공한다고 미리 주장하지 않는다. 실제 header/build/current·NVML/ABI를 검증해야 한다. 모의 계산의 제거 대상 old580/factory+1000은 v625 원본을 유지하며 실제 제거0다.

## actual signature/index/source 대조

예상한 `cuda-archive-keyring.gpg`는 없었으므로 새 키를 발급/다운로드·host trust 변경하지 않았다. 현재 root-owned apt public keyring을 제한 크기/PGP packet tag로 읽어 secret-key/subkey packet5/7은 배제했다. 실제 기존 `cuda_debian_prod.gpg`·`dgx_debian_prod.gpg`를 local 검증에만 사용했다. 이것은 archive public key이며 native source signing key/credential 회전이 아니다.

- NVIDIA CUDA 공식 InRelease→Packages hash에서 exact21개를 검증했다.
- Ubuntu 현재 cache의 root-owned InRelease/index inode·크기·time을 전후 고정하고 `apt-helper cat-file`의 uncompressed bytes/hash를 trusted Ubuntu 서명에 대조했다. exact pahole/커널4개=5개를 확인했다. 압축 확장자 `.lz4`를 가정해 첫 시도에서 index0을 얻은 진단은 보존·실제 파일명으로 수정했다.
- NVIDIA BaseOS fresh noble/common과 noble-updates/common은 서명 자체는 유효하지만 선택된 `nvidia-conf-xconfig 26.02-1`은 없었다. 이를 무시하거나 latest 후보로 바꾸지 않았다. actual host cache의 기존 signed InRelease/common index에서 exact26.02를 확인해 마지막1개를 연결했다. 잘못 추정한 `updates` component 진단·첫 target archive set mismatch before-download는 보존했다.

Ubuntu cache는 noble의2024-04-25 및 updates/security의2026-05-28 cohort다. 오래된 signed cache의 진위/정확한 선택 검증이지 최신 보안 상태·완전 offline host dependency closure의 증거가 아니다. Signed-Release와 실제 후보가 다른 경우 단순 exit0을 성공으로 세지 않는다. 앞선 사용자 설명의 “27개 모두 일치”는 마지막 항목 검증 전의 성급한 표현으로 정정했다.

## 공개 archive와 보존

서명으로 연결된 exact27개(596,069,582 bytes)를 새 `/tmp/gp626.OZ0DlPt9` private 디렉터리에만 다운로드했다. endpoint는 공식 NVIDIA/Ubuntu HTTPS·범위/bytes/hash를 제한하며 최종 전체 SHA256·Package/Version/Architecture가 일치한 deb만 집계한다. 최종 Range/성공/실패 수는 증거를 우선한다. root 설치·node 복사·apt update·GUI/driver/kernel/restart·실제GPU·계량/회계 변경은 없다.

제품 source1589·기존SQL001..062/uv.lock·원본11/동결/native/서명 이력·35DB·oldUnknown/원문을 보존한다. 이번 새pytest/전체회귀 수집·실행0이며 v62517pass를 새실행으로 표시하지 않는다. static·private/과거 증거/source hash를 별도 검증했다. Rancher sameUID/replicas4/Ready4·nodeboot/helper를 GET 재확인했다.

## 다음 실행과 실제 차단

현재v580 DB의 exact 민감payload/newlocal `/tmp/gp625.27xsvzI5/maintenance-database.dump`/격리restore에 대한 사용자 답변은 아직 없다. 자동 goal continuation을 승인으로 해석하지 않는다. v625의 사전 거절 뒤 DB반출/접속/restore·다른 경로 우회0이며 같은 질문을 반복하지 않는다.

다음은 해당 승인과 DB/observation archive·외부 원문/key backup/quarantine·실제factory root 원복/허용된root 운영 경로다. 그 뒤 이번 exact public cohort와 원래 root scope를 현재 재검사하고 검토된 유지보수 install/build/load/필요boot·actual ALL/headless/native/독립 recovery를 수용한다. 이어 same-node P1 GPU/NRI/raw/headACK/독립 반환/기존 비영 정산·다중node→same P2/P3/RC·고정source전수다. 현재Root권한·실제backups·GB10수용을 public artifact로 대체하지 않으며 선택 기능/Unknown 강제해제0·첫배포판 미완료다.
