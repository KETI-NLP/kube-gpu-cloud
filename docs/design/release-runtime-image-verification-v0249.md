# 최신 제품 image의 offline 빌드와 설치 파일 검증

2026-10-02 KST. 기준 `e336527`, 개발 증분 v0.249, 제품 package/image v0.248, schema062다.
P1-O2 archive 설치에 필요한 최신 image를 준비하고 P2/R4의 임시 검사 의존을 기존 설치 검증 도구로 옮겼다.
[증거](../evidence/release-runtime-image-verification-v0249-2026-10-02.json)를 함께 읽는다. 실제 Deployment4개는 v0.244다.
로컬 image 성공을 node 반입·제품 rollout·archive 수용으로 표시하지 않는다.

## 기존 도구의 exact image 검사

[`verify_release_install.py`](../../scripts/verify_release_install.py)에 `--runtime-image-id`를 추가했다. 기존 fresh venv/
journey 옵션은 유지하며 image 모드와 혼용하면 거절한다. tag가 아닌 local config ID, linux/amd64, User10001:10001을
요구한다. current source와 wheel7의 모든 package data를 대조하고 non-root/read-only/network-none/no-mount container에서
distribution/module·SQL/protobuf를 포함한 설치 파일512개와 내부 release manifest를 대조한다. pycache/pyc·dist-info는
payload 집계 대상이 아니다. frozen lock export의 marker를 target CPython3.12.14/linux/x86_64로 평가해 dependency31개와
기존 base installer pip25.0.1을 검사한다. 추가·누락·다른 버전을 허용하지 않는다. dependency 버전 대조이며 설치된
third-party 파일 전체 hash·취약점/license 수용은 아니다. 기존 wheelhouse 검증을 대체하지 않는다.

기존 module/entry point 계약의 CLI25 help와 pip check를 실행하고 마지막에 source/wheel/lock을 다시 읽는다.
경쟁, 잘못된 신원/manifest/byte, 실패/timeout/큰 출력에서 성공 receipt를 내지 않는다. 새 DB·상태 권위·회계기는 없다.
반복 read-only 검사 시험은 실제 observer 재시작/관측 연속성 수용과 다르다.

## 공식 recipe와 실제 로컬 결과

[`Containerfile`](../../deploy/pilot-runtime/Containerfile)은 reviewed cached runtime base 위에 최신 wheel7만 offline
재설치한다. REVIEWED_BASE와 source revision/version은 명시 build argument다. config ID는 registry manifest digest가
아니므로 FROM sha256:CONFIG_ID로 쓰지 않는다. cached tag의 base config ID와 결과의 base layer prefix를 전후 inspect한다.
tag를 immutable registry digest로 표현하지 않는다. private context의 공개 wheel hash manifest는0600으로 유지하며
image 내부 사본만 COPY --chmod=644로 non-root 읽기를 허용한다. credential은 복사하지 않는다.

base ID `sha256:4b9fbd375c372df0c2f221fb0dcf65c8b346acf9ed57cfd77d006dbe30c8b7eb`는 전후 같다.
최종 공식 image ID는 `sha256:57f868d8a3139ce24f0851344303f80dc218cb9c219ae13ad08e1806f6652b44`다.
base14 layer가 image17 layer의 exact prefix이며 RepoDigests=[]다. network-none/pull=false 빌드 뒤 pull=never·UID/GID10001·
cap-drop ALL·no-new-privileges로 제품 module7·payload512·manifest·dependency31·pip check·CLI25와 NRI import2단계를
통과했다. `/tmp/gp249.fx5n79`의 tar282,823,680/gzip120,610,886bytes를 export하고 saved manifest/config ID·SHA를 대조했다.
기존134,217,728bytes 제한을 늘리지 않았다. archive/receipt는 보존하며 TLS 전송/containerd import/CPU smoke/rollout은0이다.

## 실패와 시험 범위

첫 pytest launcher는 scripts import 수집 오류2·실행0이었다. module launcher로 수정한 첫 cohort는 fixture wheel mode와
same-line requirement hash 때문에57통과/실패1/오류29였다. mode600과 hash 분리를 보정했다. 초기87/120/124통과는
최종 집합과 중복이므로 합산하지 않는다. 첫 config-ID FROM은 registry 이름으로 해석되어 metadata resolution exit1이었다.
이 실패까지 network-free였다고 표시하지 않는다. cached base의 초기 image manifest는 root:root0600/readable=false라
non-root 검사 exit1이었다. image 내부 공개 manifest mode만 수정했다. 실패/임시 recipe image와 최종 공식 image를 구분한다.
명시 base 입력을 요구하는 recipe의 InvalidDefaultArgInFrom 경고1은 남지만 전달한 base의 실제 빌드는 성공했다.

최종5파일125/125·exit0·1.27초·실패/오류/건너뜀0·경고2다. 신규35건은 exact 격리·반복 검사, 잘못된 target/manifest/
dependency·symlink/payload/CLI, timeout/출력 제한, source/lock/wheel 경쟁을 포함한다. 전체5,469건은 수집만1.53초다.
Docker 검사를 pytest 수에 합산하지 않는다. Ruff/format832·제품 mypy439·변경script follow-imports=skip1·OpenAPI/두 proto는
통과했다. transitive script mypy는 기존 journey 분기와 신규 typing 문제를 보고했다. 신규 typing은 보정했지만 전체 scripts
typing 통과를 주장하지 않는다. 최초 SDK 경로 오타 호출도 최종439 결과와 구분한다.
문서 검증은 요구268·원본11hash·링크3,060개·fence 균형과 인계9문서/540링크를 통과했다. 동결45 SHA와 SQL001..062/
uv.lock63파일은 exact 불변이며 새 한국어 문단의 중국어 문자0과 diff를 확인했다. 보존35DB를 시작하지 않았다.

## 실제 대상과 다음 필수 작업

03:37:24 UTC owner/cluster/namespace/node UID·boot·Ready와 Deployment4개 GET은 actual read-only다. observed generation
일치·Available1·v0.244, API/DB PVC UID·Bound 불변, archive PVC 부재다. 이번 DB 접촉·cluster 쓰기·새 host observer/권한·
Unknown 해제0이며 회계 잔액을 재조회했다고 주장하지 않는다. 신규 archive PVC/Secret/API 변경은 구체 승인 응답 대기다.

다음은 현재 대상/disk/helper/ref 재검사와 **이미 승인된 TLS-ACK 반입→node ref/content→GPU0/hostPath0 smoke→known UID
정리**, 같은 image의 제품 rollout 준비다. storage/API 승인 후 전용 PVC UID/PV/owner·CAS 설치→actual raw16 intent/verify/
source witness·API 재시작 same-store readback으로 이어간다. node-side ACK·전체 user source/currentness·O3 독립 authority/
비영 정산·지원 GPU·P2/P3는 남는다. 첫 배포판은 미완료이며 선택 기능이나 반복 시험으로 실제 gate를 대신하지 않는다.
