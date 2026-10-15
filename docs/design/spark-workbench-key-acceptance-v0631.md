# v0.631 — Spark 공개 저장소 키 실제 복구 수용·다운로드 단계 분리

기준 `959c744` / schema062. [실제 검증 기록](../evidence/spark-workbench-key-acceptance-v0631-2026-10-15.json). 사용자가 Spark sudo 터미널에서 v630의 공개 키 백업/전체 지문 확인/교체·strict apt update를 실제 수행했다. Workbench InRelease/arm64 Packages를 받아 EXPKEYSIG 없이 `키 복구 완료`까지 도달했다. agent도 기존 SSH의 같은 boot에서 새 공개 키 SHA와 원래 백업 SHA를 독립 확인했다. **키 복구는 완료됐지만 OS 설치·재부팅·GPU 검증은 아직 아니다.**

## 실제 결과와 영향

- 현재 `/usr/share/keyrings/ai-workbench-desktop-key.gpg` SHA는 v630에서 서명을 검증한 `e2d8269adf4417edb281b2f6f647486c9283a8a0bc3bd320aee7a4a152ce3628`과 같다. 전체 지문은 `52ECDF6597CFBD86D5BF4DB3CD63F8B21266DE3C`다.
- Spark의 `/tmp/gp-workbench-key.oiXan86v/key.before.gpg` SHA는 원래 만료 키 `42fe0e1d152c6275f28f98619710a7b5ac86a5d8faab606c60236042d5a2b523`와 같다. 고유 임시 디렉터리0700·백업 root-owned0644/916 bytes를 확인했다. 공개 키이며 비밀 자격 반출은 없다. `cp -n` 호환성 경고는 이번 실패가 아니며 실제 백업 SHA를 별도로 대조했다. 백업은 보존한다.
- kernel6.11.0-1016·원래 Spark boot·driver580.95.05·factory module6.11.0-1016.16+1000·DGX OS7.2.3은 그대로다. `/`와 `/boot`는 같은3.7T 파일시스템·가용3.4T이며 rke2-agent active/running이다. 공간 관찰을 다운로드 전체/설치/부팅 성공으로 대체하지 않는다.
- 복구 후 전체 모의 계산은 **745갱신/48신규/2제거/6보류**, Inst793/Remv2/Conf793으로 유지된다. 대상은OS7.6.0/Ubuntu driver580.178.04/kernel7.0-1019이며 현재 factory 모듈 제거·컨테이너/네트워크/OS 영향은 여전히 검토 범위다. 새 모의 결과가 실제 설치를 뜻하지 않는다.
- 현재 Kubernetes GET에서 Rancher replicas/Ready4와 원래 workstation1 관리 Pod UID의 Ready를 확인했다. Longhorn6은 모두 workstation1 attached/degraded이며 running replica는 workstation1 6·Spark6·미배치0이다. Spark 배치47/Running42다. degraded를 정상이나 데이터 유실로 단정하지 않고, Spark 중단의 저장소 위험이 남았다고 기록한다. 강제 drain/replica 축소·Unknown 해제는 하지 않았다.

키 갱신은 [NVIDIA의 정확한 오류 복구 공지](https://forums.developer.nvidia.com/t/dgx-spark-apt-update-failure-expkeysig/354539)를 따른다. 제품 source signing private key/epoch나 allocation/fence 권위의 변경이 아니다. v630 문서/증거의 `실행 결과 대기`는 과거 시점이며 이 결과로 해소됐다. 만료 키 복구와 NVML ALL 호환성 문제는 별개다.

## 다음 실행 — 패키지 파일만 먼저 확보

후속 실제 [잠금 진단](../evidence/spark-download-cache-lock-v0631-2026-10-15.json): 사용자 두 재시도와 추가 autoremove는 cache lock 때문에 거절됐다. root PID3582285/parent3582284/pts/1의 원래 download-only 작업은10:44:56 KST부터 실행 중이며 HTTP(S) 자식6이 있다. 01:53:34 UTC 확인 때 완료 cache deb173개/2,603,456,768 bytes와 직전 ctime 변경이 관찰됐다. 이 파일 전체가 이번에 다운로드됐다고 단정하거나 전체 다운로드 완료로 세지 않는다. driver580.95/OS7.2.3/kernel6.11 그대로·dpkg 프로세스는 해당 관찰 순간 없었다. **이제 아래 명령을 다시 실행하지 않고 원래 pts/1 터미널의 완료/오류 결과를 확인한다.** lock 파일 삭제/프로세스 kill·autoremove는 하지 않는다. 이번 autoremove 시도도 잠금 확보 전에 실패해 제거를 수행하지 않았다. 최초 원격 rg 부재는 awk fallback으로 확인했으며 lslocks의 bind-mount alias 표시를 실제 cache lock 경로로 채택하지 않았다.

사용자에게 Spark 터미널에서 아래 **한 줄**을 제공했다. 일반 유지보수 승인을 다시 묻거나 root 비밀번호를 요구하지 않는다.

```bash
sudo apt-get --download-only dist-upgrade
```

진행 확인이 나오면 Y를 입력한다. [APT 공식 매뉴얼](https://manpages.ubuntu.com/manpages/jammy/man8/apt-get.8.html)의 download-only는 파일만 받고 압축 해제/설치를 하지 않는다. 기존 APT 인증/해시 검증을 유지하고 `/var/cache/apt/archives`에 현재 공식 후보를 준비한다. 다운로드 중 오류는 성공으로 표시하지 않는다. **이번 기록 시점에 이 명령의 실행 결과는 아직 없다.** 다운로드는 기존580 원복 파일이나 전체 air-gap 설치물, firmware 준비/업데이트, 실제 root/dpkg/boot 원복 수용도 아니다. 기존 개발host의 generic610 후보27을 현재 공식 cohort 대신 쓰지 않는다.

실제 설치/GUI 중단/firmware/reboot 전에는 현재 factory 원복 경로·원문/key/quarantine·DB 보존과 현재 degraded storage/관리 접속 영향을 연결한다. 기존 DB dump의 hash 확인은 새 RPO가 아니다. 본래 RO helper를 remount/우회하거나 과거 boot receipt를 새 boot에 재사용하지 않는다. [공식 Spark CLI 업데이트](https://docs.nvidia.com/dgx/dgx-spark/os-and-component-update.html)의 나머지 명령을 지금 한꺼번에 실행하지 않는다. 승인된 유지보수 범위와 사용자의 부팅 실패 현장 대응은 유지한다.

## 검증·보존·다음 개발 티켓

이번은 실제 사용자 키 복구/strict update와 agent의 독립 SSH 해시·새 모의 계획·Kubernetes GET이다. 새 pytest 수집/실행/통과0/0/0·전체 회귀0이며 기존159pass 합산0다. source1589·직전 private29·과거 증거100·기존 DB dump SHA를 대조했다. SQL001..062/uv.lock/원본11/동결/native/서명/35DB를 보존하고 새 source/계정/회계기/예산 우회는 없다. 이번 제품 API/TLS·Unknown 잔액의 새 GET 수용은 주장하지 않는다. 기존 Unknown180/예약/노출 차단을 해제한 작업도 없다.

다음 필수 P1-O3/R2는 다운로드 완료 확인·실제 원복/원문key/현재 관리·저장소 → 승인된 공식 유지보수·새boot API/ABI/ALL/runtime/독립 recovery → 실제 NRI/raw/headACK/재전송/current/GPU/적격 반환·기존 중앙 비영 usage/원장/Credit/다중노드다. 이어 같은 설치 P2 offline/TLS/분리 DB 역할/API·CLI·worker/복구 여정 → P3 운영/RC·고정 source 전수다. 공식580 업데이트만의 ALL 해결 보장·부분 inventory 합성·과거 Unknown 소급 반환은 없다. 첫 배포판 미완료다.
