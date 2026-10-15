# v0.632 — 실제 업데이트 캐시793개 전체 검증·factory 원복 패키지 준비

기준 `1b87d20` / schema062. [실제 검증 기록](../evidence/spark-package-cache-acceptance-v0632-2026-10-15.json). 사용자 첨부의 `Download complete and in download only mode`를 확인했다. 기존 download-only 작업은 종료됐고 agent의 SSH 관찰에도 APT/DPKG 프로세스가 없다. 앞선 cache lock은 새로 삭제/kill하지 않고 작업 종료로 해소됐다. 실제 OS 설치·GPU 검증·첫 배포판 완료와 구분한다.

## 실제 캐시 수용

사용자 출력은745 갱신/48 신규/2 제거/6 보류·`Need to get 0 B/3,578 MB`·download-only 완료다. 이번 명령이3.58GB를 새로 받았다는 뜻은 아니다. 이미 캐시된 파일을 포함한 준비 완료이며 전수 캐시 크기는3,578,330,246 bytes다.

같은 Spark의 Python APT를 읽기 전용으로 열어 `upgrade(dist_upgrade=True)`의 **메모리 표시만** 계산했다. commit/fetch/install은 호출하지 않았다. 삭제2를 제외한 후보793개 각각의 Size/SHA256 레코드를 읽고 실제 `/var/cache/apt/archives/*.deb`793개를 O_NOFOLLOW로 열어 전체 SHA256·크기를 대조했다. 파일별 전후 inode/크기/mtime/ctime 변경도 거절한다. 두 multiset이 정확히 일치했고 전체 검사는2.285초였다. 이것은 현재 APT 후보 레코드와 캐시 bytes의 대조이며 별도 수동 InRelease 체인을 새로 재구축하거나793개의 실제 설치/부팅을 시험한 것은 아니다. 앞선 strict update의 저장소 인증 수용을 유지한다.

`apt-get -s --no-download dist-upgrade`도 같은745/48/2/6·driver580.178/kernel7.0-1019를 선택한다. 현재 실제 driver580.95.05/OS7.2.3/kernel6.11 및 Spark boot는 그대로다. compute-app 조회에는 행이 없었고 GUI와 rke2-agent는 active/running이다. 빈 compute 부분 조회를 ALL 완전 목록/물리 반환으로 승격하지 않는다. 최신 Rancher/Longhorn GET 결과와 기존 원복/원문 보존 조건을 적용 직전 근거로 사용한다.

## 남은 실제 원복 준비와 다음 사용자 명령

전체 설치 계획은 현재 `linux-modules-nvidia-580-open-6.11.0-1016-nvidia`의 factory `6.11.0-1016.16+1000`을 제거한다. 기존 v625의 서명 연결 driver/kernel20 deb와 원래 module/doc9개·dpkg metadata tar는 보존돼 있다. 그러나 tar의 로컬 bytes/mode replay만으로 실제 root 소유/설치 가능한 factory 패키지를 확보했다고 하지는 않는다. 공개 Ubuntu의 +4를 원래 +1000으로 대체하지 않는다.

[Ubuntu noble의 dpkg-repack1.52](https://packages.ubuntu.com/noble/admin/dpkg-repack)는 [동일1.52 공식 매뉴얼](https://manpages.debian.org/bookworm/dpkg-repack/dpkg-repack.1.en.html)에 따라 현재 설치 파일·패키지 metadata에서 재설치용 deb를 만든다. agent의 정확한 `apt-get -s install --no-upgrade dpkg-repack=1.52`는 **0 갱신/1 신규/0 제거**이며 다른 의존성 추가가 없다. 공식 main 저장소의 약12KB 보관 도구1개 추가와 새 root-only `/var/tmp` 디렉터리·현재 모듈 두 패키지 복사만 다음 영향이다. 새 observer·RBAC/CAP·노드 권한 확대가 아니며 승인된 Spark 유지보수의 root 사용자 터미널에서 수행한다. 기존 RO helper를 writable로 바꾸지 않는다.

아래 블록을 사용자에게 제공했다. 첫 명령 실패 시 뒤 백업도 실행하지 않는다. 고유 디렉터리/umask077로 옛 파일 덮어쓰기·비밀 출력 없이 보관하며 root 비밀번호는 agent에게 전달하지 않는다. **이번 기록 시점에는 도구 설치·실제 repack 결과가 아직 없다.**

```bash
sudo apt-get install --no-upgrade dpkg-repack=1.52 &&
sudo bash -ec '
umask 077
backup_dir=$(mktemp -d /var/tmp/gp-spark-rollback.XXXXXXXX)
cd "$backup_dir"
dpkg-repack linux-modules-nvidia-580-open-6.11.0-1016-nvidia linux-modules-nvidia-580-open-nvidia-hwe-24.04
printf "원복 패키지 보관 위치: %s\n" "$backup_dir"
'
```

생성된 deb는 원래 설치 상태의 **로컬 repack**이지 vendor 원본 서명 archive가 아니다. 성공 출력 이후 패키지명/버전/아키텍처·파일 전수 hash/mode/소유자·maintainer script와 기존 snapshot을 읽기 전용 대조해야 한다. 생성 성공을 실제 dpkg 복원·부팅 원복의 성공으로 표시하지 않는다. 재설치·downgrade 명령을 이 블록에 넣지 않았다. `autoremove`, 강제610/기존 CUDA pin 해제, 무조건 firmware/reboot도 없다.

## 다음 티켓과 검증 수준

다음 P1-O3/R2는 원복 패키지 실제 생성/검증·원문key/quarantine/DB 보존과 현재 degraded storage/관리 영향을 연결한 뒤 승인된 공식 설치 단계다. 그 후 firmware 대상 검토·필요 reboot/새 boot의 driver/kernel/NVML/API/ABI/ALL/runtime·독립 recovery를 실제 검증한다. 공식580만의 ALL 해결을 보장하지 않는다. 이어 실제 NRI/raw/headACK/재전송/current/GPU/적격 반환·기존 중앙 비영 usage/원장/Credit/다중노드 → 동일 설치 P2 offline/TLS/분리 DB 역할/API·CLI·worker/복구 → P3 운영/RC·고정 source 전체 회귀다.

이번 실제793개 SHA 검사는 pytest793pass가 아니다. 새 pytest 수집/실행/통과0/0/0·전체0이며 기존159pass를 합산하지 않는다. 제품/TEST source1589·SQL001..062/uv.lock/원본11/동결/native/서명/과거 증거·35DB를 보존하고 새 회계기/예산 우회·Unknown180 해제·제품/API/DB 변경은 없다. 첫 배포판 미완료다.
