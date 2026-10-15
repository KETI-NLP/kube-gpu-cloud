# v0.633 — 실제 factory 원복 deb 검증·Spark cordon·OS 설치 안내

기준 `e7c4920` / schema062. [검증 기록](../evidence/spark-factory-repack-acceptance-v0633-2026-10-15.json). 사용자가 root에서 현재 factory 모듈2개를 `/var/tmp/gp-spark-rollback.1shdPwPO`에 실제 repack했다. 이번 호출의 apt는 이미 설치된 dpkg-repack1.52를 유지·0갱신/0신규/0제거다. 두 deb 생성·경고의 실제 영향과 유지보수 상태를 검증했다. OS 설치/GUI 중단/firmware/reboot는 **아직 실행하지 않았다**.

## 경고와 원복 파일 실제 검증

사용자 경고의 대상은 `diverted by base-files to: /lib.usr-is-merged`라는 diversion 표시 줄이다. 현재 `/lib`는 `/usr/lib`로 연결되고 base-files의 diversion metadata가 있다. 설치된 dpkg-repack1.52의 파일 목록 파서와 실제 생성물 검사를 대조했다. 이 경고를 무조건 무시한 것이 아니라, 아래 전수 검사에서 모듈/문서 누락과 임의 payload·symlink가 없음을 확인했다.

최초 RO helper의 `dpkg-deb --field`는 host `/tmp` 임시 디렉터리 생성이 거절돼 exit1이었다. 패키지 결함이나 OS 손상으로 판정하지 않았다. 원래 RO mount를 변경하지 않고 **공개 소프트웨어 deb2개만** 개발host 신규 private `/tmp`에 복사·원본 전후 SHA/신원 확인 후 검사했다. 사용자 데이터/비밀 키·권한 반출0이며 실패 원문도 보존했다.

- 두 패키지명/버전 `6.11.0-1016.16+1000`/arm64 및 현재 설치 status의 SHA는 v625 원래 상태와 일치한다.
- 원래 모듈5·문서4, 총9개 모두 bytes/SHA256/mode0644/uid0/gid0가 일치한다. data tar의 예상 밖 파일·symlink·hardlink는 없다.
- 디렉터리는 전부 원래 dpkg 파일 목록에 있고 root:root0755다. control 파일 세트 전체가 있으며 md5sums·postinst·postrm의 SHA가 원래 metadata와 일치한다. 스크립트 권한0755/control·md5sums0644와 root 소유도 확인했다. Description repack 표시/Installed-Size/설치 Status 제거를 제외한 control 의미 필드를 대조했다.
- 원본 디렉터리는 root:root0700, deb는 root:root0644다. 현재 파일은 각각7,902,812/14,570 bytes이며 SHA를 고정했다. 이것은 **root에서 생성한 로컬 repack/header 검사**이지 vendor 서명 원본이나 실제 dpkg 복원·module load/boot 성공이 아니다. 기존 서명 연결 driver/kernel20 deb·원래 tar/키/원문/DB dump도 보존한다.

## 현재 관리·저장소와 단회 cordon

설치 후보793개의 캐시는 현재 APT 레코드와 전체 Size/SHA가 다시 일치한다. 이미 설치된 dpkg-repack1.52의 정확한 cached deb1개만 추가로 분리 허용했고 다른 미확인 extra는 거절한다. selected793/3,578,330,246 bytes이며 실제 install0다. 같은 Spark boot·driver580.95/OS7.2.3/kernel6.11·APT/DPKG 부재·GUI/RKE2 active를 확인했다.

현재 Rancher Ready4·원래 workstation1 관리 Pod UID, DB Pod UID/Ready/workstation1을 GET 확인했다. workstation1 경유 CA/SNI 검증 TLS `/ping`·현재 cluster UID GET도2/2 통과다. Longhorn6은 여전히 degraded·engine6은 workstation1에서 running이며 **각 volume마다 workstation1/Spark의 RW replica가 하나씩** 있다. running process 수만을 완전 데이터 복구로 쓰지 않는다. Spark 중단 중 남는 WS1 단일 copy 위험과 실제 장애 중 HA/RPO/RTO 미수용은 남는다.

기존 명시적 Spark OS/driver/GUI 유지보수 승인 안에서 영향 범위를 알리고 **Spark만 cordon**했다. 현재 cluster/node UID/boot·patch 권한 재검사→server dry-run→단회 불변 intent→UID/RV CAS→GET 확인으로 `spec.unschedulable:false→true`만 변경했다. node controller의 표준 unschedulable/NoSchedule taint 외 다른 taint/spec 변화는 허용하지 않는다. workstation1/worker/RBAC/Secret·기존 Pod eviction/drain·Longhorn 설정 변경0이다. 예외 시 GET-only 기록/no-resend이며 자동 uncordon은 없다.

cordon은 일반 scheduler 신규 배치 제한일 뿐 기존 Pod/DaemonSet/direct nodeName·GPU 실행의 fence나 물리 반환이 아니다. 정상 발행 preflight의 uncordoned 요구는 그대로 유지한다. cordon 후에는 기대한 유지보수 상태를 GET으로만 확인했으며 정상 admission 권한으로 승격하지 않는다. 새 boot 이후 기존 receipt를 재사용하지 않고 현재성 검증 및 별도 CAS로 원래 스케줄링 상태 복구를 검토한다. 현재 post-cordon Rancher Ready4/WS1 UID·DB UID/Ready·volume6/RW12를 재확인했다. 과거 Unknown180을 해제한 것은 아니다.

## 지금 사용자에게 안내한 실제 설치 단계

이제 기존 승인된 유지보수 창과 사용자 현장 복구 대응 안에서 실제 설치를 진행할 차례다. 아래는 **현재 결과가 미입력인 사용자 실행 안내**이며 완료 증거가 아니다. [NVIDIA 공식 Spark CLI 순서](https://docs.nvidia.com/dgx/dgx-spark/os-and-component-update.html)의 설치 단계에 기존 cache-only 제한과 SSH 수명 보호를 적용한다. 새 저장소/강제610/CUDA pin 해제·Ubuntu 배포판 전환이 아니다. firmware/reboot와 분리하며 이미 수용한 공개 키/다운로드를 반복하지 않는다.

Spark에 **SSH로 접속한 터미널**에서 작업을 저장한다. 첫 명령으로 새 tmux 화면에 들어간 후 그 안에서 두 번째 블록을 실행한다. 같은 이름이 이미 있다는 오류면 기존 세션을 무작정 재사용하지 말고 출력을 확인한다.

```bash
tmux new -s gp-spark-os-633
```

새 화면 안에서:

```bash
sudo systemctl stop display-manager &&
sudo apt-get --no-download dist-upgrade
```

GUI 중단으로 Spark의 그래픽/원격 GUI 작업은 종료된다. SSH/tmux에서 실행하며 전원을 유지한다. 두 번째 명령은 **실제 OS·driver·kernel을 변경**한다. `-y`·reboot·autoremove는 넣지 않았다. 검토된745갱신/48신규/2제거/6보류와 다른 변경이나 설정 충돌이 나오면 내용을 확인한다. GUI stop 실패면 && 때문에 설치는 실행하지 않는다. 설치 중 Ctrl+C/강제 종료·다른 APT 동시 실행을 하지 않는다. SSH 단절 시 `tmux attach -t gp-spark-os-633`로 원래 세션에 재접속하고 설치 명령을 중복 실행하지 않는다.

설치가 끝나면 마지막 출력/오류·설정 질문을 사용자에게 받아 실제 dpkg 상태를 검증한다. firmware는 대상 확인 후 별도 단계, reboot도 별도 단계다. [공식 package upgrade 참고](https://docs.nvidia.com/dgx/dgx-os-7-user-guide/upgrading-the-os.html#performing-package-upgrades-using-the-cli)는 driver 갱신 후 reboot 전 NVML driver/library mismatch가 나타날 수 있다고 설명한다. 이를 보고 추가 driver를 강제 설치하거나 과거 GPU 반환/Unknown 해제로 해석하지 않는다. 새로운 오류의 원인은 실제 상태로 구분한다.

## 검증 수준과 다음 필수 티켓

실제 root repack2/readback·원래9file/모든 control/dir 검사·캐시793 full SHA·WS1 TLS2·engine6/RW12·실제 server dry-run/CAS cordon/후속 GET이다. 이는 GPU/물리 반환·실제 원복 boot·전체 운영 복구 수용이 아니다. 새 pytest 수집/실행/통과0/0/0·전체0·과거159pass 합산0이다. 제품/TEST source1589·SQL001..062/uv.lock/원본11/동결/native/서명/35DB를 보존했다. 이번 agent의 실제 쓰기는 승인 범위의 단일 Spark cordon뿐이며 제품 회계/DB/Unknown·host OS/GUI/firmware 변경0이다.

다음 P1-O3/R2는 사용자 actual install 결과→필요 firmware/재부팅·새boot API/ABI/ALL/runtime/관리·storage·전향적 current/독립 recovery다. 이어 실제 NRI/raw/headACK/재전송/current/GPU/적격 반환·기존 중앙 비영 usage/원장/Credit/다중노드→같은 P2/P3/RC·고정 source 전체 회귀다. 공식580 갱신만으로 ALL 해결을 보장하지 않으며 첫 배포판은 미완료다.
