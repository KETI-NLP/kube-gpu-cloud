# v0.634 — Spark OS 설치 확인·새 커널 재부팅 전

기준 `8411571` / schema062. [실제 증거](../evidence/spark-os-install-acceptance-v0634-2026-10-15.json). 사용자 dist-upgrade 종료 출력 이후 같은 Spark를 SSH 읽기 전용으로 확인했다. 설치된 패키지와 실행 커널을 구분하며 실제 부팅·GPU 수용 완료는 아니다.

## 실제 확인

- DGX OS `7.6.0`, driver/NVML 패키지 `580.178.04-0ubuntu0.24.04.1`, kernel `7.0.0-1019.19~24.04.2`, 해당 open GPU module `7.0.0-1019.19~24.04.2+2`가 모두 dpkg `ii`다. 새 vmlinuz와 initrd도 존재한다. 파일 존재만으로 부팅 성공을 주장하지 않는다.
- `dpkg --audit` exit0/출력 없음, `apt-get -s check` exit0, 실행 중 apt/apt-get/dpkg 없음이다. 추가 configure/repair/재설치할 근거가 없다. 사용자 마지막 출력만으로 실제745/48/2개 전체 transaction 대조를 완료했다고 주장하지 않는다.
- 실행 커널은 아직 `6.11.0-1016-nvidia`, boot는 기존 `9758d236-4d56-4166-a689-39c9b4e8f1f4`다. reboot-required가 있어 사용자 메시지와 일치한다. reboot 전 driver/library mismatch가 나타나더라도 추가 driver를 강제 설치하지 않는다.
- RKE2 agent active/running, display manager inactive/dead다. 설치 중 서비스 재시작은 사용자 출력이며 이번 agent는 서비스를 재시작하지 않았다.
- 현재 cluster/namespace/node UID·같은 양 노드 boot·Spark cordon/WS1 uncordoned, Rancher Ready4/원래 WS1 관리 Pod UID/Ready, DB 원래 UID/Ready/WS1을 GET 확인했다. Longhorn6은 degraded이며 **현재** replica metadata와 engine mode를 volume별 연결해 WS1/Spark RW각1을 확인했다. 재부팅 중 WS1 단일 copy 위험과 장애 중 HA/RPO/RTO 미수용은 남는다.
- `fwupdmgr get-updates` exit2/`No updatable devices`다. **기존 metadata 조회**이며 이번 refresh0이므로 최신 firmware 없음/실제 firmware 설치 완료로 승격하지 않는다.

최초 진단의 dpkg format을 원격 shell double quote로 전달해 변수가 확장된 출력은 패키지 증거로 채택하지 않았다. 원격 Python subprocess argv 재조회로 package/status/version과 개별 종료코드를 보존했다. 최초 sandbox SSH socket 거절은 허용된 네트워크 실행으로 재검증했다. 제품 실패나 OS 손상으로 해석하지 않는다.

## 사용자 다음 명령

[NVIDIA 공식 Spark CLI 안내](https://docs.nvidia.com/dgx/dgx-spark/os-and-component-update.html)의 남은 firmware/reboot 단계다. OS 설치는 반복하지 않는다. Spark SSH 터미널에서 다음은 **metadata 갱신과 조회**이며 firmware 설치/재부팅이 아니다.

```bash
sudo fwupdmgr refresh && fwupdmgr get-updates
```

refresh 성공 후 업데이트 없음이면 다음을 별도로 실행한다. refresh 실패/인증·서명 오류를 업데이트 없음으로 해석하지 않는다. firmware 업데이트가 표시되면 대상/버전을 확인한 뒤 공식 upgrade로 진행하며 무검토 `upgrade -y`/자동 재부팅은 안내하지 않는다. 기존 유지보수 승인을 다시 묻는 단계가 아니다.

```bash
sudo reboot
```

SSH 단절은 재부팅 중 예상되는 현상이다. 전원을 유지한다. 복귀 후 `uname -r`·`nvidia-smi` 및 agent의 새boot/API/RKE2/관리/storage·NVML ABI/ALL/runtime 검증으로 이어간다. 복귀하지 않으면 사용자가 약속한 현장 console 복구로 연결한다. Spark cordon은 유지·current 확인 전 자동 uncordon하지 않는다. 재부팅 자체나 합성 fixture를 기존 Unknown의 fence/물리 반환 증거로 쓰지 않는다.

## 시험·보존·잔여

이번은 실제 호스트/클러스터 RO 진단이다. 새pytest 수집/실행/통과0/0/0·전체 수집/실행0·과거159pass 합산0이다. source1589/SQL001..062/uv.lock/원본11/동결/native/서명·과거 증거와 기존 DB dump SHA를 보존한다. 보존35DB 접촉·새 DB 실행·Unknown180/예약/회계 변경0이다. 정상 admission의 uncordoned 요구를 완화하지 않고 유지보수 전용 GET만 사용했다.

다음 **P1-O3/R2:** fresh firmware 조회→필요한 공식 적용/실제 reboot→새boot current/API/ABI/ALL/runtime·관리/storage·적격 독립 recovery다. 이어 실제P1 NRI/raw/headACK/재전송/current/GPU/적격 반환·기존 중앙 비영 usage/원장/Credit/다중노드→같은 설치 P2/P3/RC·고정 source 전체 회귀다. OS 설치만으로 ALL 호환성 해결·첫 배포판 완료를 선언하지 않는다.
