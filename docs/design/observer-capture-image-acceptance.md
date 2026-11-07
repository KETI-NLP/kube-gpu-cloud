# 관측 수집 예산 이미지의 두 노드 공급 수용

2026-11-08 · 제품 소스 `a246350e` · 중앙/gateway `3e2de0ec` · native 설치 `5ec9cace` · DB schema068.

## 완료한 범위

[수집 예산 보완](observation-capture-budget.md)의 NRI canary 최대600초 코드를 고정 offline 이미지로
workstation1(amd64)과 Spark(arm64)에 공급했다. 현재 cluster/Node UID·boot·helper·namespace·중앙/gateway와
새 tag 부재를 먼저 대조했다. 기존 native prefix/986파일·source4·GET-only8·driver·reset은 변경하지 않았다.

기존 고정 도구161개와 의존 wheel을 재사용해 제품 wheel7개를 만들고, 소스와 wheel 및 source-free 로컬 설치본의
payload986파일을 대조했다. amd64는 기존 고정 base/config/layer를 보존하고 observer wheel4개만 교체했다.
arm64는 기존 고정 Python base와 의존 wheel10개를 재사용했다. 네트워크 패키지 다운로드·lock 변경은 없다.

기존 공식 TLS import renderer/journal/verifier와 no-hostPath CPU smoke lifecycle을 재사용했다.
노드별 정확한 IP/32만 허용한 `10.1.92.1:18766` TLS 전송이며 일시 bearer를 새로 만들었다.
공개 이미지 gzip만 전송했고 플랫폼/Kubernetes 자격·source 키·관측 원문은 이미지나 전송물에 넣지 않았다.
각 노드 server dry-run4개, 실제 import1개·전송 ACK/서버 exit0·CPU Pod1개 exit0/restart0을 확인했다.
두 노드를 직렬 처리하고 각각 import4개+CPU Pod1개를 원래 UID 조건으로 정리했다. 새 이미지는 보존했다.

이미지 캐시의 OCI/config/layer를 읽어 새 이미지의 관측 모듈32개가 현재 소스 SHA와 일치함을 양 노드에서 확인했다.
기존 이미지의 reference/config/root manifest와 기존 모듈32개도 보존했다. containerd import의 root index digest와
그 안에서 선택한 image manifest digest는 다를 수 있으므로 둘을 구분해 대조했다.
이 캐시 검사는 rootfs 추출·새 lease/container나 GPU 호출 없이 수행했다.

## publisher 배포 설명 정정

직전 문서의 “옛 publisher 이미지 상한150초 때문에 publisher 이미지 교체가 필수”라는 설명은 잘못됐다.
`render_live_observation_publisher.render_plan`은 `inspect.getsource(publish_live_observation)`을 Python literal
Pod command에 포함한다. 따라서 publisher의 현재600초 코드는 새 계획으로 전달되며 옛 이미지의 script를 로드하지 않는다.
실제 이미지 교체가 필요한 대상은 이미지에서 import하는 **NRI canary**다. 위 두 이미지는 그 변경을 공급했다.
직전 증거 JSON은 당시 기록으로 보존하며 이 문서와 [현재 검증](../evidence/observer-capture-image-acceptance-2026-11-08.json)이
배포 경계 설명을 정정한다. 과거 계획/이력을 새 코드로 다시 쓰지 않는다.

## 실패와 보존

개인 실행 glue의 wheel 후처리 import 누락, 공유 쓰기 ancestor를 거절한 OCI 검증2곳,
AMD의 빈 lifecycle 디렉터리 누락, 최종 읽기 영수증 필드명 오류를 숨기지 않고 별도 기록했다.
완료한 wheel/image 빌드는 반복하지 않았고, 공개 build 입력만 새 private `/tmp`에 staging해 엄격한 검사를 유지했다.
AMD lifecycle 오류는 journal/server/원격 CREATE 전이어서 미요청 suffix만 이어 받았다.
공급·CPU smoke·정리를 자동 재시도하지 않았으며 최종 필드 오류도 읽기 전용 검사만 보정했다.
산출물·원문·해시·비공개 증거는 backup 아래 보존한다.

최종 system/trial Pod0·system quota0, 기존 network policy·GET8·route UID/spec를 확인했다.
중앙 READ ONLY35테이블은 작업 전후 완전히 같다. source119·과거 S1 불변 봉인·직전459/175 감사 참조,
SQL001..068·uv.lock·원본11·동결45·내구92·기존 code/test2375 SHA를 보존했다. 보존35DB를 시작하지 않았다.

이번에는 제품/시험 코드를 수정하지 않아 pytest **수집0/실행0/통과0**이다.
직전426통과를 재실행하거나 합산하지 않는다. 실제 server dry-run8/이미지 import2/CPU smoke2와
전체 저장소 회귀는 서로 다른 증거다. 새600초 NRI 세션·사용자 GPU·정상 비영 정산 수용은 아직0이다.

## 다음 개발·시험

공급은 완료했으므로 같은 이미지/GET8/source 회전·사고/driver 작업을 반복하지 않는다.
새 원래 packet의 자격이 준비부터 그룹 deadline/drain까지 유효한지 대조하고, 같은 새 사용자 실행에서
실제 GPU 계산·독립 raw/headACK·긍정적 종료/차단·기존 중앙 usage/release·원장/Credit·claim CAS를 수용한다.
현재 인증/권한·CAS·멱등·불변 이력·원자 회계/감사는 완화하지 않는다.
CPU 성공·timeout/404/관측 종료를 allocation/fence/물리 반환이나 Unknown 해제 권한으로 승격하지 않는다.
이어 지원 다중노드/ETA·실패/경쟁/재시작 P1, **같은 설치** offline/TLS/분리DB/API·CLI·worker P2,
비영 복원·배포/복구 runbook·고정 RC/전체 회귀 P3가 남는다. 첫 배포판은 미완료다.
