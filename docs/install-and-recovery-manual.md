# 설치·복구 매뉴얼 — `needs-car-test` @ `6d81d5e` (2014 제네시스 DH 9.2")

2026-12-29 KST · `nu4ddi4/genesis-dh-carplay-androidauto` `needs-car-test` @ `6d81d5ecc19d83ab595fa4cac4007ab4a3cb26a5`

| 항목 | 값 |
|---|---|
| 대상 | `needs-car-test` @ `6d81d5ecc19d83ab595fa4cac4007ab4a3cb26a5` |
| CI | [#52475136548](https://github.com/nu4ddi4/genesis-dh-carplay-androidauto/actions/runs/52475136548) ✅ — `linux-checks` ✅ · `windows-powershell` ✅ |
| 버전 | `aahu 2026-12-29 R1.1.2 (v8.4)` · `dhcp 2026-12-25 R1.1.1 (v8.3)` · `imirror 2026-12-23 v1.5` |
| 차량·역할 | 2014 제네시스 DH 9.2" DIS 2.0 · 부모님 운전 / 조수석에서 확인 · 유선 Android Auto |
| 실차 기능 확인 | **[실차 기능 테스트 체크리스트](car-feature-checklist.md)** — 조수석에서 하나씩 탭하며 보는 기능 체크리스트 |
| 이전 기준 | `361e344` 기준 체크리스트 → 달라진 점은 맨 아래 |

> **`dist/`는 쓰지 않는다.** `androidauto/car/dist/DEPRECATED.txt`(AA)·`carplay/car/dist/DEPRECATED.txt`(CP)가 붙었고 내용은 2026-12-22 구버전(`oem-v7.3` / `oem-v6.2`) 그대로다. 페이로드 정본은 **`sd_patch/payload/` 하나뿐**. `androidauto/car` 소스 폴더도 SD에 직접 넣지 말고 `Patch-SD.cmd`로만.

## 핵심 지문 (6d81d5e — PC에서 대조)

| 파일 | MD5 | 메모 |
|---|---|---|
| `AA_INSTALL/aahu` | `c27a66ba5c7116f3e13cb20e49521065` | 717,272 B · SHA-256 `d2239d71027789f3a08a334f5fbf55cebe3472f21dd2305b1fd4fa140c655b77` |
| `AA_INSTALL/VERSION` | `eae942023c3b7f0497cb1b1b48bcf075` | `aahu 2026-12-29 R1.1.2 (v8.4)` |
| `CP_INSTALL/VERSION` | `5a5902d7516d23af8cc9463653c0ed51` | `dhcp 2026-12-25 R1.1.1 (v8.3)` |
| `IM_INSTALL/VERSION` | `714579587bc990506367b0616007242f` | `imirror 2026-12-23 v1.5` |
| `AA_INSTALL/aa-video.sh` | `8a8a76ecf594f94650d0dd96ff1fe039` | M3 시계 되감기 로그 |
| `AA_INSTALL/aa-hud.py` = `CP_INSTALL/aa-hud.py` | `67c8294f9dc568624f487225026f1e4c` | M2/B4 |
| `AA_INSTALL/start-aa.sh` | `74b30ba09134a2d03e0fbd9110d77f96` | `video-mode` 헤더·H1 동기화·`AA mix config` |
| `AA_INSTALL/run-aahu.sh` | `5ec8982cd8b176e9fad50a0f38a0651a` | 변경 없음 |
| `AA_INSTALL/install.sh` | `30e44da51a16f043f53022c24f74e20d` | M1/M3/M4 · L7 스모크 TTL |
| `AA_INSTALL/aahu.conf.example` | `757d32c0aa12d3e16249929d1ff1bd79` | 20~1000 |
| `AA_INSTALL/MD5SUMS` | `31a6c5831bcf7156e9ed3810594777ef` | 16줄 |
| `CP_INSTALL/MD5SUMS` | `62a8e1ebc328ac4109fbe7f4c8c03f42` | 14줄 |
| `IM_INSTALL/MD5SUMS` | `a8aca8447d92c41b7525f75a05c2a7a5` | 9줄 |
| `payload/AppUpgrade` = `carplay/car/AppUpgrade` | `152c33d84e064e4f3b59865927ae6a86` | 설치 부트스트랩 (M2·L2) |
| `recover/AppUpgrade` | `baca776f25665c1c5181b985ccf7548f` | 복구 스크립트 (M5/M6·L4/L5) |
| `sd_patch/check-logs.ps1` | `03b1bd79fd3a774e69d134316312c82e` | 6d81d5e 판정 |
| `sd_patch/collect-logs.ps1` | `35c5bfe19641dd0ee6b29df4e350cc12` | |
| `sd_patch/patch-sd.ps1` | `02ef536438bef6f094376af514a365dd` | |
| `recover/patch-recover-sd.ps1` | `4075f7c64b36e9196d682bca870bce17` | |

**순서**: `[0]` PC 준비 → `[1]` 첫 설치 → (실차 기능 테스트: [기능 체크리스트](car-feature-checklist.md)) → `[2]` 로그 수집·판정 → `[3]` 복구 리허설.

---

## [0] PC 사전 준비 (집에서)

- [ ] **payload가 6d81d5e인지 확인**: `sd_patch\payload\AA_INSTALL\aahu` MD5 `c27a66ba5c7116f3e13cb20e49521065`, `VERSION`이 `aahu 2026-12-29 R1.1.2 (v8.4)`인지 위 표와 대조(`certutil -hashfile <파일> MD5` 또는 PowerShell `Get-FileHash -Algorithm MD5`). **`dist\`·`androidauto\car`·`carplay\car`에서 복사 금지.**
- [ ] **원본 SD 백업**: 차에서 쓰던 순정 내비 SD를 PC에 꽂아 루트 전체를 PC의 다른 폴더에 복사해 둔다(지도 용량 때문에 오래 걸리면 최소 `.lge.upgrade.xml`, `GENESIS_DH_2014_DIS_Bluelink.ver`, `AppUpgrade` 3파일만이라도). 원본 SD 카드와 패치 SD를 물리적으로 구분(라벨·스티커).
- [ ] **2014 DH 순정 카드 3파일 대조**: SD 루트에 `.lge.upgrade.xml`, `GENESIS_DH_2014_DIS_Bluelink.ver`, `Bin\AppNavi`가 있는지. `Patch-SD`는 앞의 두 개를 SD 식별로 보고, `Patch-Recover-SD`는 3개 모두 확인한다(없으면 경고 → 다른 카드면 중단).
- [ ] **복구 SD 분리 권장**: 빈 SD 하나(또는 최소 PC의 다른 폴더)에 `recover\Patch-Recover-SD.cmd`와 같은 폴더의 `recover\AppUpgrade`를 준비해 둔다. 패치 SD와 같은 카드에 섞지 않는다. `Patch-SD [2]`를 쓰려면 `sd_patch`와 `recover`가 같은 상위 폴더에 있는 압축 해제 그대로의 구조여야 한다.
- [ ] **패치 적용**: `sd_patch\Patch-SD.cmd` → **`1`** (`[1] CarPlay + Android Auto 패치 적용 (추천)`). `[OK]` 여러 줄, `AppUpgrade.stock.bak`(순정 ELF) 생성(또는 기존 백업 보존), 끝에 **`>>> 검증 결과: SD카드 패치 정상 (PASS) <<<`** 확인. 이어서 `Patch-SD.cmd` → **`3`** (`[3] SD카드 패치 상태 / 파티션 / MD5 무결성 점검만 하기`) → `PASS` 한 번 더 확인. 기존 `aahu.conf`·`disable-*`·`enable-*`는 보존된다.
- [ ] **기본 설정 유지(건드리지 않기)**: `AAHU_MIX_TAIL_MS` 미설정(=200 ms, `action=default`), `AAHU_HUD_TX` 기본(1), `disable-hud`·`disable-navi-mute`·`enable-vaapi`·`enable-mixvideo` 같은 킬/옵트인 파일 없음. 클램프를 따로 시험할 때만 SD `AA_INSTALL\aahu.conf`(UTF-8)에 `AAHU_MIX_TAIL_MS=0`(→20 ms clamp) / `=abc`(→200 ms invalid) / `=1500`(→1000 ms clamp) 한 줄을 넣고, 시험 후 지운다.
- [ ] **비상 스위치 기억**: AA가 폭주하면 SD `AA_INSTALL\`에 빈 파일 `disable`를 두고 재시동 → `start-aa.sh`가 아예 안 뜬다(순정 기능만 동작, `off() { [ -e "$D/disable" ] || [ -e /navi/AA_INSTALL/disable ]; }`). 이 파일은 [업데이트]를 다시 해도 지워지지 않는다(M4). **정상 테스트 중에는 만들지 않는다.**
- [ ] Windows에서 **하드웨어 안전하게 제거** 후 SD 분리.

---

## [1] 첫 설치 — 주차 + 시동 ON

> 시동을 끄면 업데이트가 중단될 수 있으니 **주차 상태에서 시동을 켠 채로** 한다. 초록 배너가 사라지고 `cp-appupgrade.log`에 `done`이 찍힌 뒤에만 SD를 만진다.

- [ ] SD를 내비 슬롯에 꽂고 시동 ON → **`홈 > 설정 > 시스템 정보 > 업데이트`를 딱 1회.**
- [ ] 초록 배너 **`DH CarPlay + AA PATCH INSTALLED OK!`** / **`Build: aahu 2026-12-29 R1.1.2 (v8.4)`** 확인(4초 안쪽으로 짧게 뜸).
  - 빨간 배너 **`DH PATCH FAILED - CHECK SD cp-appupgrade.log`** / `Please safely eject SD, re-verify, and retry Update`면 진행을 멈추고 SD의 `cp-appupgrade.log`부터 확인. 원인 해결 전 재시도 금지.
  - 배너를 못 봤으면 SD `cp-appupgrade.log` 마지막 블록에 `all bundles installed OK - CarPlay & Android Auto will auto-start from next boot`가 있는지로 판정한다.
- [ ] **재부팅 전 1차 확인** — 업데이트가 끝난 걸 확인한 뒤 SD를 뽑아 **PC 또는 폰 OTG 카드리더**로 `cp-appupgrade.log`를 연다:
  - `[AppUpgrade/DH] start (uid=0); sdroot=/navi arg=-USB` 아래에 `CP_INSTALL MD5 OK`·`CP_INSTALL install.sh OK`·`AA_INSTALL MD5 OK`·`AA_INSTALL install.sh OK`·`IM_INSTALL MD5 OK`·`IM_INSTALL install.sh OK`.
  - `[AA 설치] 파일 복사: /rw_data/aahu (aahu 2026-12-29 R1.1.2 (v8.4))`, `[AA 설치] 시작 줄 추가: /home/meego/myip.sh`(재설치면 `시작 줄은 이미 있음`), `[AA 설치] dh-h264dec 실행 점검 통과`(또는 `경고: dh-h264dec 점검 rc=… -> gst-launch 폴백으로 자동 전환` — 비치명, [2]에서 확인).
  - `WARN: sync failed (rc=…) before restoring … mount state`는 L2 경고일 뿐 설치 실패가 아니다.
  - `[AA 설치] 실패:`·`FAILED`가 한 번도 없어야 한다. 있으면 빨간 배너와 같은 실패로 보고 [3] 복구.
- [ ] 같은 SD의 `diag-logs.txt` 맨 마지막 `=== snapshot … ===` 블록에서 **`--- myip.sh ---`** 아래를 확인.
  - **주의: 이 스냅샷은 AppUpgrade가 설치를 시작하기 *전에* 찍는다.** 첫 설치면 `--- myip.sh ---`에 아직 `# >>> aahu` 훅이 없는 순정 내용이 정상이다(훅이 이미 보이면 이전 설치 잔재 또는 두 번째 업데이트). `myip.sh`가 비어 있지 않고 순정 내용 그대로인지 확인해 두고, 훅이 제대로 들어갔는지는 위 `cp-appupgrade.log`의 `시작 줄 추가` 줄과 [2]의 두 번째 [업데이트] 스냅샷(`--- myip.sh ---`에 `# >>> aahu (Android Auto): …` 블록이 최상위 `exit` 앞/파일 끝에 있는지)으로 본다.
- [ ] SD를 다시 꽂고 시동 OFF → ON. **순정 홈·내비·라디오·후방카메라·블루투스가 먼저 정상인지 확인.** 순정 UI가 안 뜨거나 부팅이 이상하면 즉시 [3] 복구로.
- [ ] 재시동 후 실차 기능 테스트는 **[실차 기능 테스트 체크리스트](car-feature-checklist.md)**로 진행(주차 → 부모님 운전 중 조수석).

---

## [2] 로그 수집 & `Check-Logs` 판정

### 수집 순서

1. 주차 후 시동 ON, SD를 꽂은 상태에서 **`홈 > 설정 > 시스템 정보 > 업데이트` 1회**(같은 payload SD). AppUpgrade가 시작 시점에 `/rw_data` 로그를 SD로 복사한다 — `DH_LOGS\op-latest.log`·`op-prev.log`·`bus-diag-*.log`, `diag-logs.txt` 새 스냅샷(`--- /rw_data/aahu/video-mode.log ---`, `--- AA mix config (latest) ---`, `--- myip.sh ---`에 이제 훅이 보임). 같은 번들을 다시 설치하고 AA를 재시작하는 것은 정상이다.
2. 시동 OFF, SD 뽑기.
3. PC에서 `sd_patch\Collect-Logs.cmd` 더블클릭(자동 감지 실패 시 `Collect-Logs.cmd E:`). 바탕화면에 `DH_Logs_<날짜>.zip` 생성 + 콘솔에 리포트 출력. ZIP 안에 `diagnostics.txt`·`coverage.txt`.
4. 다시 보기: `sd_patch\Check-Logs.cmd "DH_Logs_….zip"` (인자 없으면 파일 선택 창, ZIP을 끌어다 놓아도 됨).

### 리포트 읽는 법 (6d81d5e)

- 파일별로 `[DH_LOGS_op-latest.log]` → `[diag-logs.txt]` → `[cp-appupgrade.log]` … 순서. 같은 신호가 파일마다 따로 나온다(합산 아님).
- 기본 4줄: `AA`, `영상`, `HUD`, `안내음`.
- 조건부 줄(해당 기록이 있을 때만): `B1 디코더 복구`, `B2 디코더 폴백`, `B4 OEM 음성 양보`, `B1 IDR`, `B2 재시도`, `B4 경로 플래그`, `B5 설정`, `B5 믹스 테일`, `VERSION`, `SD 자동 동기화 건너뜀 WARN`(이건 WARN 줄).

정상 기대 표본:

```
[DH_LOGS_op-latest.log]
  [SEEN] AA  TLS 연결 1 / 협상 실패 0 / 치명 오류 0
  [SEEN] 영상  프레임 수신 구간 3 / 드롭 0
  [SEEN] HUD  두 메시지 처리 12 / 불완전 0 / 해제 3 / 통신 오류 0
  [SEEN] 안내음  믹스 요청 2 / 누락 0 / 출력 오류 0 / 경로 오류 0 / ALSA 오류 줄 0
  [SEEN] B2 디코더 폴백  native 기동 4 / TTL 재시도 0 / stall 재시도 0 / 실패 0 / legacy 0 / TTL 차단 0
  [SEEN] B5 설정  처리 default / 적용 200ms / voice_tail_chunks=10 / 무효 0 오버플로 0 클램프 0
  [SEEN] B5 믹스 테일  테일 200ms / 믹스 ON 2 OFF 2 (구간 2 회 평균 2100ms 최대 2400ms)
  [SEEN] VERSION  aahu 2026-12-29 R1.1.2 (v8.4) | dhcp 2026-12-25 R1.1.1 (v8.3) | imirror 2026-12-23 v1.5
[diag-logs.txt]
  (위와 같은 형식의 스냅샷 분석)
[cp-appupgrade.log]
  [SEEN] 설치  마지막 설치 기록 기준
```

### 판정 체크

- [ ] **VERSION**: `[SEEN] VERSION  aahu 2026-12-29 R1.1.2 (v8.4) | dhcp 2026-12-25 R1.1.1 (v8.3) | imirror 2026-12-23 v1.5`. 값이 `src-…` 등으로 다르면 옛 번들이 설치된 것(원문은 `DH_LOGS\op-latest.log`의 `--- version ---` 아래). **`[WARN] SD 자동 동기화 건너뜀 N 회 …`가 평소(같은 payload)에 뜨면 안 된다** — SD VERSION이 비숫자·더 오래됨이거나 설치본 VERSION이 비숫자일 때만(H1 fail-closed).
- [ ] **H1 / B5 (기본값)**: `[SEEN] B5 설정  처리 default / 적용 200ms / voice_tail_chunks=10 / … / 무효 0 오버플로 0 클램프 0` + `[SEEN] B5 믹스 테일  테일 200ms / 믹스 ON n OFF n (구간 n 회 평균 …ms 최대 …ms)`. **`ON == OFF`, n ≥ 1**(안내음 1회당 ON/OFF 1쌍). 기본인데 `[WARN] B5 설정`이면 이상. `[WARN]` `B5 믹스 테일 … / OFF 누락 N회(믹스 고착 의심)`이면 실패.
  - 설정 줄이 없으면 `설정 미확인(수집 구간에 없음)`(더 이상 `구버전` 추정 아님). 원문 `DH_LOGS\op-latest.log`의 `--- AA mix config (latest) ---` 아래 `[0.123] speaker mix tail = 200ms action=default applied_ms=200 voice_tail_chunks=10 raw="" truncated=0`을 찾는다.
  - 클램프 시험을 했으면 그 회차에만 `무효/오버플로/클램프 1`과 `[WARN] B5 설정`, `적용 20ms`/`1000ms`가 정상.
- [ ] **M1 / B1** (디코더 손실·재시작이 있었을 때만): `[SEEN] B1 디코더 복구  grace n / 연장 n / 세션드롭 n / 긴급 IDR 펄스 n`(세션드롭 >0이면 WARN), `[SEEN] B1 IDR  VideoFocus 펄스 n / 차단 2초 n 5초 n / 연속 10프레임 해제 n / 150프레임 초기화 n`. 원문 aahu.log: `video: urgent decoder-lost IDR pulse (bypass cooldown, fail_streak=1)`, `video: … -> pulsing VideoFocus for a fresh IDR`, `idr_block gate_ms=2000 fail_streak=N` / `idr_block gate_ms=5000`(게이트에 처음 걸린 1회만), `decoder_recovered frames=10 broken_streak=N`, `native_reset reason=frames150 native_fail_cnt=N native_rc31_cnt=N`. 조용한 주행이면 B1 줄 자체가 안 나오는 게 정상(지도 확대/재연결로 유도).
- [ ] **M2 / B4**: 순정 AppNavi 안내를 켜고 껐다면 `[SEEN] B4 OEM 음성 양보  aahu OEM 양보 on/off n/n (hud n/n) / 가드 차단 n / TTL 재시도 n` — aahu·hud 모두 on/off가 짝(≥1/≥1). 원문: aahu.log `oem-route-active=1 -> yielding stock AppNavi voice (AA guard off)` / `=0 -> AA voice guard enabled`; hud.log `oem-route-active=1 (stock AppNavi guidance/search active: AA voice guard yields)` / `=0 (stock AppNavi idle/ended: AA voice guard enabled)`. `B4 경로 플래그`가 `[WARN]`이면 `oem_route_ignore reason=stale|future …` 또는 `oem_route_init … can0_failed / result=failed`(시계 역행·HUD 꺼짐 등). aahu 전이는 음성 가드 평가 때만 찍혀 몇 초 늦을 수 있다.
- [ ] **M3 / B2**: `[SEEN] B2 디코더 폴백  native 기동 n / TTL 재시도 n / stall 재시도 n / 실패 n / legacy n / TTL 차단 n` — 정상은 `native 기동 ≥1`에 나머지 0. `legacy n` 또는 `TTL 차단 n` >0이면 `[WARN]`(폴백 동작). `[SEEN/WARN] B2 재시도  TTL 카운터 초기화 n / 시계 역행 n / rc=31 aahu n 영상 n` — 시계 역행(`native_ttl_expired reason=clock_rollback now=… ts=…`) >0이면 WARN. TTL 재시도는 video-mode.log `native blacklist TTL (90s) expired -> retrying dh-h264dec` (B1으로 `--- /rw_data/aahu/video-mode.log ---` 섹션이 op-latest에도 들어옴).
- [ ] **기본 4줄**: `AA` 협상 실패 0·치명 오류 0, `영상` 드롭 0(또는 소수), `HUD` 불완전 0·통신 오류 0, `안내음` 누락 0·출력 오류 0·경로 오류 0. `[WARN]`이 하나라도 있으면 ZIP 경로와 함께 보고.
- [ ] **`coverage.txt`**: `OK | <경로> | <UTC> | <sections>` 형태. `DH_LOGS_op-latest.log`의 sections에 `AA`, `HUD`, `UI`, **`VIDEO`**가 들어와야 한다(6d81d5e부터 op-latest에 `--- /rw_data/aahu/video-mode.log ---` 헤더가 있음). 선택 파일(`boot-snapshot.log` 등 옵트인) `MISSING`은 정상, 핵심 파일 `ERROR`/`EMPTY`면 재수집.
- [ ] **개인정보**: ZIP에는 목적지·도로명·곡명·`myip.sh`·`ps` 목록이 남는다(자동 가림은 부분적). 공개 이슈·외부 공유 전에 열어서 확인.
- 원칙: 로그가 없다는 건 "장애 없음"이 아니라 "그 분기에 안 들어갔다"는 뜻. HUD 표시·스피커 소리는 [기능 체크리스트](car-feature-checklist.md)의 눈/귀로 판정한다.

---

## [3] 복구 리허설

- [ ] **복구 SD 준비 (둘 중 하나)**
  - **A (권장)**: `sd_patch`와 같은 상위 폴더에 `recover\`가 있는 상태에서 `Patch-SD.cmd` → **`2`** (`[2] 완전 순정 복원 (SD카드 + 차량 내부 — 차량 [업데이트] 1회 필요)`). `완전 복원용 recover/AppUpgrade 배치 완료 (<MD5>)` + `차량 완전 순정 복원 SD 준비 완료 (SD 패치 폴더 정리됨)` 확인. SD에서 `AA_INSTALL`·`CP_INSTALL`·`IM_INSTALL`·`cp-appupgrade.log`·`dh-hwinfo.log`·`diag-logs.txt`·`diag-logs.txt.old`·`AppUpgrade.previous`·`AppUpgrade.new-*`가 지워지고, SD 루트 `AppUpgrade`(복구 스크립트)와 `DH_LOGS\`·`AppUpgrade.stock.bak`은 남는다. `recover\`가 없으면 SD만 순정으로 돌아가고 차량은 패치 상태로 남는다 — `SD카드만 순정 복원 완료 (차량 내부는 아직 패치 상태!)` 경고가 뜨면 이 SD로 복구하지 말 것.
  - **B (전용 복구 SD)**: 별도 SD에 `recover\Patch-Recover-SD.cmd` 실행 → SD 루트에 `AppUpgrade` 1개 배치(`[PASS] 순정 복원 SD카드 준비 완료!`). 패치 SD와 분리.
- [ ] SD를 꽂고 시동 ON → **`홈 > 설정 > 시스템 정보 > 업데이트` 1회.**
- [ ] **초록 배너** **`DH FACTORY STOCK RESTORED OK!`** / `All AA/CarPlay patch files removed. Please reboot.` → 재시동 → 순정 홈·내비·라디오·후방카메라 정상, AA 아이콘 없음. 성공.
- [ ] **빨간 배너**가 뜰 때:
  - `STOCK RESTORE PARTIAL - INTERNAL CLEANUP FAILED` (2번째 줄 `Keep the recovery SD and retry Update.`) → 차량 내부 정리 실패. 복구 SD 보존 후 재시도. `DH_LOGS\dh-recover.log`의 `ERROR: …` 확인(예: `unsafe hook markers or unreadable /home/meego/myip.sh; kept patch files`).
  - `STOCK RESTORE PARTIAL - SD CLEANUP FAILED` / `RECOVERY BACKUP FAILED` / `STATUS WRITE FAILED` / `SD REMOUNT FAILED` → **차량 내부는 이미 순정**, SD 마무리만 실패. `DH_LOGS\dh-recover.log`에 `internal cleanup complete: patch files and myip.sh hooks removed (vehicle is stock)`, `NOTE: internal cleanup already succeeded (vehicle is stock); only SD card finishing failed: <사유>`, `=== Factory Stock Recovery PARTIAL - <사유> (INTERNAL OK - SD RETRY) ===`, `reported upgrade_fail marker (upgrade_pass removed)`가 남는다. SD 쓰기 상태(잠금·용량)를 고치고 **같은 SD로 [업데이트] 한 번 더** → `=== Factory Stock Recovery COMPLETE - rebooting returns to stock ===` + 초록 배너. (배너 1번째 줄과 로그 PARTIAL 제목에만 `(INTERNAL OK - SD RETRY)`가 붙고, 배너 2번째 줄은 `Vehicle is stock; fix SD and retry Update.` 등으로 나온다.) 복구 스크립트는 재시도용으로 SD에 다시 놓인다.
  - M5: 훅 마커가 손상됐으면 `hook markers damaged - restored myip.sh from /rw_data/…/myip.sh.before-aa` 등으로 백업에서 `myip.sh`를 복원한다(백업이 `sh -n`을 통과 못 하면 `WARNING: backup … failed sh -n - skipping` 후 PARTIAL).
- [ ] **`.stock.bak` 복원 동작 (M6)**: 복구가 끝나면 `AppUpgrade.stock.bak`이 비어 있지 않은 ELF일 때 SD 루트 `AppUpgrade` 자리로 되돌리고 `.stock.bak`을 정리한다 → 로그 `restored stock AppUpgrade from AppUpgrade.stock.bak`, `removed SD patch artifact: <SD>/AppUpgrade.stock.bak`. `.stock.bak`이 없으면 그냥 넘어가고, **비어 있거나 ELF가 아니면** `WARNING: … is empty or not an ELF - kept intact (not restored, not deleted)`만 남기고 지우지 않는다(복구 실패 아님).
- [ ] **복구 로그 확인(원하면 PC에서)**: `Collect-Logs.cmd` → `Check-Logs.cmd` 리포트의 `[DH_LOGS_dh-recover.log]`에 `[SEEN] 순정 복구  마지막 복구 기록 기준` (또는 `[WARN]` → `PARTIAL`/`ERROR:`/`WARNING:` 줄 확인. `WARNING: could not chown/chmod … (continuing)`만 있어도 WARN으로 뜨니 원문을 본다). 복구 전 로그는 `DH_LOGS\*.pre-recover`로 보존된다.
- [ ] 복구 리허설 후 다시 시험할 거면 [0]의 `Patch-SD [1]` → [1]의 `[업데이트]`를 반복한다(복구 성공 시 SD 루트 `AppUpgrade`는 순정 ELF로 돌아가 있고 `.stock.bak`은 없으므로, 다시 [1]하면 순정 ELF가 새 `.stock.bak`으로 백업된다).

---

## `361e344` 체크리스트와 달라진 점

앞선 `361e344` 기준 체크리스트와 비교.

| 항목 | `361e344` 체크리스트 | 이번 `6d81d5e` |
|---|---|---|
| 대상·CI | `361e344` (CI 표기 없음) | `6d81d5e` · CI [#52475136548](https://github.com/nu4ddi4/genesis-dh-carplay-androidauto/actions/runs/52475136548) ✅ |
| `aahu` | `1033956dbc8afd7a9319fcfaceb98716` · 716,056 B | `c27a66ba5c7116f3e13cb20e49521065` · 717,272 B (`af6cda3` 재빌드, 진단 로그 추가) |
| `VERSION` | `aahu 2026-12-29 src-bb6e1ab7` → `ver_num()` 빈 값, 부팅 자동 동기화 불가 | `aahu 2026-12-29 R1.1.2 (v8.4)` → 숫자 파싱(1010102), 한쪽이 비숫자면 fail-closed, SD가 더 새로우면 자동 동기화 |
| 스크립트 | aa-video `4cf24557…` · aa-hud `241f01e2…` · start-aa `dfdf55a9…` · payload AppUpgrade `e36f03ce…` · recover `7a48c8b6…` · check-logs `612cf54c…` | `8a8a76ec…` · `67c8294f…` · `74b30ba0…` · `152c33d8…` · `baca776f…` · `03b1bd79…` |
| 설치·첫 부팅 | VERSION을 수집 ZIP 파일로만 확인 | 재부팅 전 SD에서 `cp-appupgrade.log` + `diag-logs.txt` `--- myip.sh ---` 확인 추가(단, 그 스냅샷은 설치 *전* 기록 — 첫 설치엔 훅이 없는 게 정상). 초록 배너 `Build:` 값이 `R1.1.2 (v8.4)`인지 확인 |
| 로그·Check-Logs | op-latest에 video-mode 헤더 없음(B2 TTL 4종 미탐지) · VERSION 미표시 · B5 ON>OFF 경고 없음 · `설정 줄 없음(구버전)` 오표시 · `==>` 본문 줄이 섹션 절단 | op-latest에 `--- /rw_data/aahu/video-mode.log ---`·`--- AA mix config (latest) ---` 추가 · `B1 IDR`·`B2 재시도`·`B4 경로 플래그`·`B5 설정`·`VERSION`·`SD 자동 동기화 건너뜀` 줄 신설 · B5 ON>OFF→WARN · `설정 미확인(수집 구간에 없음)` · `==> file <==` 한 줄 전체만 헤더 |
| 복구 | `.stock.bak` 삭제 · INTERNAL/SD 실패 구분 없음 | M6 `.stock.bak`(ELF)→`AppUpgrade` 복원 · L5 SD만 실패 시 `(INTERNAL OK - SD RETRY)`로 차량은 순정임을 명시하고 같은 SD로 재시도 · L4 `AppUpgrade.previous`/`.new-*` 정리 |
| 그 밖 | `dist/` 낡음 문구만 | M7 `DEPRECATED.txt` 추가 · H1·M1–M6·L1–L3·L7(벽돌·복구 보강, 설치 스모크 실패를 90초 TTL 형식으로) · B1·B5 로그/판정 보강 |

커밋 참조: `6d81d5ecc19d83ab595fa4cac4007ab4a3cb26a5` (`needs-car-test`) ← `af6cda3` ← `d898734` ← `1472479` ← `361e344`. `main`·업스트림·`androidauto/src/aahu.c` 등 저장소는 이 문서 작업에서 수정하지 않았다.
