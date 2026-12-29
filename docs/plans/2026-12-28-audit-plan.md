# PAPA-H (`R1.1.1`) — Android Auto · HUD · 순정 복원 감사 리포트 & 수정 계획

- **대상 저장소**: `nu4ddi4/genesis-dh-carplay-androidauto` (포크) — `main` @ `d99a4eda24c7e6d1c1281a28c505a511b58992f3` (2026-12-25 23:00 KST, `R1.1.1`).
  - 업스트림 `PAPA-H/genesis-dh-carplay-androidauto` `main` @ 동일 커밋과 **완전 일치**(`git diff` 0). 포크는 아직 별도 커밋/릴리스가 없음(이슈 비활성, open issue 0, 마지막 push 2026-12-25 14:02 UTC).
- **클론(읽기 전용)**: 로컬 임시 클론 — **수정·커밋·푸시 없음**.
- **배포물 대조**: 로컬 임시 폴더에 내려받은 `R1.1.1` ZIP(65개 항목, 1,659,767 B)과 `recover` ZIP(4개 항목, 8,158 B)을 저장소와 대조 → 내용 동일(차이는 `.cmd`/`.ps1`/README의 CRLF 정규화뿐). **R1.1.1 ZIP 안에 `recover/` 폴더와 `README.md`가 함께 들어 있음**.
  - payload MD5 전수 검증: `AA_INSTALL` 16/16, `CP_INSTALL` 15/15, `IM_INSTALL` 9/9 모두 `OK`.
  - `aahu`/`dh-h264dec` 바이너리(ELF32 i386)에서 현행 소스의 기능 문자열(`AAHU_NAVI_MUTE`, `aa navi volume loaded`, `video stats: mode=`, `parser zero-progress`, `XSync pacing`, `nonref` 등)이 확인됨 → 릴리스 바이너리와 HEAD 소스가 같은 세대.
  - `AA_INSTALL`의 `aa-hud.py`·`aa-mix.py`·`dh-ui.py`는 `CP_INSTALL`에도 **같은 MD5의 사본**으로 들어 있음(수정 시 양쪽 번들 MD5SUMS 갱신 필요).
- **감사 방식**: 정적 코드 감사(읽기 전용). 32비트 툴체인/Docker 빌드·실차·OEM 바이너리 실행은 하지 않음.
- **카페 실차 후기 4건**(`2371090`, `2370685`, `2370572`, `2371044`)은 브리프의 요약을 근거로 매핑했고, 원문(다음 카페 로그인)은 직접 열람하지 못함. GitHub 공개 이슈 2건은 원문 확인.

---

## 0. 총평 (한눈에)

- **아키텍처는 "비침습 오버레이"로 일관**: 순정 서명 펌웨어·지도·`BIN/APPNAVI` 원본은 건드리지 않고 `/rw_data/{aahu,dhcp,imirror}` + `/home/meego/myip.sh` 시작 블록 + SD `AppUpgrade` 부트스트랩만 사용. `recover/AppUpgrade`는 그 훅·디렉터리·SD 패치 폴더를 제거하도록 설계돼 있음.
- **하지만 "확실한 순정 복원"은 현재 문서/스크립트대로는 성립하지 않는다**:
  - README §"원래 순정 상태로 되돌리기"(`README.md:118-123`)와 `Patch-SD [2]`는 **SD카드만** 되돌린다. 차량 내부(`/rw_data/aahu`, `myip.sh` 훅)는 그대로 남아 **다음 시동에도 AA가 그대로 뜬다**. → 카페 `2371090`의 "`Patch-SD.cmd 2번` 원복 실패"와 정확히 일치하는 경로.
  - `.bak`이 없는 SD에서 `Invoke-Restore`는 경고만 찍고 **성공 메시지**를 낸다(`patch-sd.ps1:412,422`). 패치된 `AppUpgrade` 스크립트도 SD에 남는다.
- **AA "출발/지도 이동 시 랙·깜빡임 죽었다 켜짐"**은 단일 원인으로 단정할 수 없으나, 코드상 **복구 경로가 "화면 소실 → AA 전체 비활성 → 3~5초 뒤 재활성"으로 이어지는 구조**가 확인됨:
  - 디코더가 한 번 끊기면 `VideoFocus` 재요청 펄스에 **5초 쿨다운**(`aahu.c:1394`)이 걸리고, `dh-ui.py`는 영상 창이 사라진 뒤 **3.0초**면 AA를 내렸다가 다시 올린다(`dh-ui.py:3637-3646`). 두 시간이 어긋나 "죽었다 켜짐"이 만들어질 수 있다.
  - `dh-h264dec`가 X 오류/타임아웃(rc 21/23/30)을 두 번 내면 **그 부팅 내내** legacy `gst-launch ffdec_h264` 720p로 떨어져 저FPS가 지속된다(`aa-video.sh:114-131`, `aahu.c:1782-1795`).
  - 지도 이동 시 부하 증가는 `CPU0`에 함께 묶인 `AppNavi`(nice+10)와 디코더가 **Atom 2-HT(같은 물리 코어의 형제 스레드)**를 나눠 쓰는 구조라 경합이 커진다(`dh-ui.py:698,1066-1090,1092-1142`, `dh-h264dec.c:1196-1200`).
- **`AAHU_NAVI_MUTE`(순정 내비 음성 차단)**는 `haeu1133-code` `8a9c1c2` 아이디어보다 단순하지만 "OEM 내비가 자기 경로 안내를 시작했을 때 양보"가 빠져 있고, 장치 경합으로 한 번 막히면 `aa_guard_blocked`가 AA 화면이 내려갈 때까지 유지되는 약점이 있다(`aahu.c:1039-1041`).
- **이슈 #1(DPI)**은 R1.0.1/R1.1.0에서 이미 `AAHU_DPI`(80~320, 기본 180)로 해결돼 있음 → 코드 수정 불필요, 안내만. **이슈 #2(CarPlay FPS)**는 CarPlay 범위라 스킵.

---

## 1. ① 즉시 수정 가능 (실차 불필요)

> 정적으로 확정된 결함/문서 불일치. PowerShell·셸·문서 레벨이라 실차 없이 고치고 PC에서 시뮬레이션(`AA_ROOT=` 테스트 트리, 임시 SD 폴더)으로 검증 가능.

| ID | 우선 | 위치 | 증상 / 원인 | 수정안 |
|---|---|---|---|---|
| **A1** | **상** | `sd_patch/patch-sd.ps1:391-424`, `README.md:118-123`, `sd_patch/README.txt` [3], `sd_patch/설치설명서.html:694`, `sd_patch/patch-sd.ps1:436` | `Patch-SD [2]`는 SD의 `AppUpgrade` 복원 + `AA_INSTALL/CP_INSTALL/IM_INSTALL` 삭제만 한다. 차량 내부 `/rw_data/{aahu,dhcp,imirror}`와 `myip.sh` 시작 블록은 **그대로** 남아 재부팅해도 AA가 다시 뜬다. 그런데 README §"원래 순정 상태로 되돌리기"는 이 [2]만 안내하고, 완료 문구도 "SD카드 순정 복원 완료"뿐이라 사용자는 "원복 실패"로 인식(카페 2371090). | (1) `Invoke-Restore` 완료 메시지에 **"SD카드만 원복됨 · 차량 내부 제거는 `recover` 필요"**를 명시. (2) 더 좋게: 릴리스 ZIP에 이미 동봉된 `recover/AppUpgrade`를 SD 루트에 함께 배치하는 선택지(또는 [2] 기본 동작)로 바꿔 **차량 `업데이트` 1회로 SD+차량 내부를 한 번에 정리**. (3) README §"원래 순정 상태로 되돌리기"를 `recover` 절차(또는 통합 [2])로 교체하고 `sd_patch/README.txt`의 "엔지니어링 콘솔" 안내도 현행화. |
| **A2** | **상** | `sd_patch/patch-sd.ps1:412, 422` / `352-359` | `.bak`(순정 ELF)이 없을 때 `Invoke-Restore`는 `Write-Warn`만 하고 그대로 진행 → **패치된 `AppUpgrade` 스크립트가 SD에 남은 채** "SD카드 순정 복원 완료"로 끝난다. `.bak`이 없는 원인은 Apply 쪽에도 있다: 기존 `AppUpgrade`가 ELF가 아니고 `.bak`도 없으면 경고만 찍고 덮어써 버림(`:358`) → 이후 복원 불가 상태를 스스로 만든다. | (1) Apply에서 ELF도 `.bak`도 없으면 **중단**(또는 `recover/AppUpgrade`를 대체본으로 쓸지 확인). (2) Restore는 시작 전 `.bak` ELF 존재를 **사전 확인**하고, 없으면 → `recover/AppUpgrade`를 SD 루트에 복사하는 "차량 완전 복원" 폴백을 제안하거나, 최소한 패치 스크립트(non-ELF) `AppUpgrade`를 **삭제**하고 `exit 1`. (3) 끝에 `Invoke-Verify`에 준하는 사후 확인 + 실패 시 exit 1. |
| **A3** | **중** | `sd_patch/patch-sd.ps1:367-372` | 패치 재적용(업데이트) 때 `CP_INSTALL`/`AA_INSTALL`/`IM_INSTALL` 폴더를 통째로 `Remove-Item` 후 재복사 → 사용자가 README대로 SD에 넣어 둔 **`aahu.conf`(`AAHU_DPI` 등), `dhcp.conf`, `disable-*`/`enable-mixvideo`/`show-volpill` 등 플래그 파일이 매 업데이트마다 소실**. (`aahu.conf`는 SD `AA_INSTALL/aahu.conf`에서도 읽음: `run-aahu.sh:69-70` `load_aahu_conf "$D/aahu.conf"` · `load_aahu_conf /navi/AA_INSTALL/aahu.conf`.) | 삭제 전 `AA_INSTALL`/`CP_INSTALL`의 사용자 파일(`*.conf`, `disable*`, `enable-*`, `show-volpill`, `force-*`, `use-usb`)을 임시 보관 후 복사 뒤 되돌리기. payload에 없는 파일만 보존-복원하면 안전. |
| **A4** | **중** | `sd_patch/payload/AA_INSTALL/start-aa.sh:244-283` (특히 `:257`), 호출 `:283`, `:212`(`sleep 20`) | `export_boot_logs_once`가 부팅 후 약 20초 뒤 **한 번 무조건 `/navi`를 `remount,rw`** 하고 로그를 복사한다. 주차 중이 아니라 출발 직후 주행 중일 수 있어 "주행 중 `/navi` 강제 RW 리마운트 차단(순정 지도 보호)" 원칙(`README`, v7.4 기록)과 충돌. FAT SD 쓰기 창에서 시동 차단 시 지도 SD 손상 위험. | 기본 비활성(옵트인 `enable-boot-log`)으로 바꾸거나, **정차 신호 확인 시에만** 실행(예: 차량 CAN 속도 0 또는 기어 P — `aa-hud.py`처럼 can0 raw를 쓰는 헬퍼/플래그, 또는 `/tmp/aa-boot-log-request` 마커가 있을 때만). 로그는 이미 정차 중 `업데이트`(AppUpgrade)가 SD로 복사하므로 자동 export는 없어도 수집 경로가 유지됨. |
| **A5** | **중** | `sd_patch/payload/AA_INSTALL/aa-hud.py:684-698`, `:571-700` (관련 `aahu.c:2004-2028 set_shown`, 세션 종료 `:3135 hud_send("reset")`) | `aa-hud.py`는 "AA가 화면에 보이는지"를 모른다. AA 세션이 살아 있으면 사용자가 순정 홈/순정 지도로 나가도 `tx_active`가 유지되고, 순정 AppNavi가 idle compass(`0x0115 b0=0x08`)를 보낼 때마다 **직전 AA 회전 화살표를 HUD에 다시 덮어쓴다**(`poll_stock_navi` 재전송 블록). `dh-ui.py`의 `clear_stock_hud()`는 1회만 지우므로 곧 되살아남 → "순정 화면인데 AA HUD가 남음/번쩍임" 가능. | `aahu.c` `set_shown(on)`에서 HUD 파이프로 `screen 0/1` 한 줄 전송 → `aa-hud.py`는 `screen 0`이면(또는 일정 유예 후) idle-0x08 재전송을 중단하고 `send_clear` 1회. 단, "순정 화면에서도 AA 길안내 HUD 유지"가 의도라면 문서화하고 그대로 둘 것 — **제품 판단 1줄 필요**. |
| **A6** | **중** | `recover/AppUpgrade:250-258, 382`, `recover/patch-recover-sd.ps1:18-72` | (1) Step 6은 `$SDROOT`가 쓰기 가능할 때만 조용히 실행하고, remount 실패로 SD 정리가 건너뛰어도 **초록 `DH FACTORY STOCK RESTORED OK!` 배너**를 띄운다. (2) SD에 `AppUpgrade.stock.bak`·`cp-appupgrade.log`·`dh-hwinfo.log`·`diag-logs.txt`가 남고, `/rw_data/cp-appupgrade.log`·`dh-recover.log`도 남는다(경미). (3) `patch-recover-sd.ps1`은 `patch-sd.ps1`의 `Assert-SafeTarget` 같은 **SD 식별 검증·MBR/FAT 검사가 없다**(C:\만 차단, 사용자가 아무 드라이브 문자를 입력해도 진행). | (1) SD 정리 실패 시 배너 문구를 실패로 바꾸고 로그에 이유 기록. (2) 잔여물 정리 목록 추가(또는 "남겨도 무해" 문서화). (3) recover ps1에 `.lge.upgrade.xml`/`GENESIS_DH_2014_DIS_Bluelink.ver`/`Bin\AppNavi` 확인 + YES 확인, 실패 카운트 시 exit 1. |
| **A7** | **하** | `sd_patch/payload/AA_INSTALL/run-aahu.sh:57-58` vs `:215`, `:58`(`AAHU_HUD`), `aahu.conf.example` | `aahu.conf` 화이트리스트에 `AAHU_QUIET`가 빠져 있는데 `:215`는 `AAHU_QUIET`를 읽음(설정 불가). 반대로 `AAHU_HUD`는 허용목록에 있으나 어디서도 사용 안 함(`aa-hud.py`는 `AAHU_HUD_TX`/`AAHU_HUD_LOG` 사용, `run-aahu.sh`가 export하지 않음). | 화이트리스트 정리(`AAHU_QUIET`, `AAHU_HUD_TX` 추가 / `AAHU_HUD` 제거). 소스(`androidauto/car/run-aahu.sh`)와 payload 동일 유지 + `MD5SUMS` 갱신. |
| **A8** | **하** | `README.md:131` (버전 표기), `README.md:54-60`("PASS" 문구), 이슈 #1 회신 | README 기술정보의 "최신 버전: aahu R1.1.0 (v8.2)"가 실제 payload `VERSION`(`2026-12-25 R1.1.1 (v8.3)`)과 불일치. 이슈 #1의 DPI 요청은 `AAHU_DPI`(80~320, 기본 180; `aahu.c:719, 1963-1978`, `run-aahu.sh:69-70`의 `load_aahu_conf /navi/AA_INSTALL/aahu.conf`)로 이미 가능한데 회신·안내가 없음. | README 버전 줄 정정, 이슈 #1에 "`AA_INSTALL\aahu.conf`에 `AAHU_DPI=200` 한 줄(기본 180)" 안내. (`-p` CLI 옵션은 불필요; 굳이 원하면 `aahu.c` getopt에 추가 — i386 재빌드 필요라 하위 우선.) |
| **A9** | **하** | `sd_patch/collect-logs.ps1:135-137` (마스킹), README `🐛` 절 | 자동 마스킹은 `SerialNumber:`/`bt addr:` 두 패턴뿐. 수집 대상 `op-latest.log`/`diag-logs.txt`에는 `myip.sh` 전문, `ps` 목록, `amixer` 덤프, `dmesg`, HUD 로그의 목적지·도로명(hex)·곡명 메타 등이 포함된다. "시리얼·BT 자동 가림" 문구만 보고 공개 이슈에 올리기 쉬움. | 수집 후 요약 경고 한 줄 추가("목적지·곡명·myip 내용이 남아 있으니 공개 전 확인"), 가능하면 휴대폰 번호·이메일 패턴 마스킹 추가. |

### ① 부가 메모 — 수정 시 같이 해야 하는 것
- payload의 AA 파일을 고치면: `sd_patch/payload/AA_INSTALL/MD5SUMS` 갱신 → `patch-sd.ps1`의 `Test-PayloadIntegrity`(MD5SUMS)·`Invoke-Verify`가 자동 검증. 소스 동기화 대상: `androidauto/car/*`(payload와 현재 바이트 동일) — `make-bundle.sh`/`stage-dist.sh` 계열 사용 여부 확인 필요. `aa-hud.py`/`aa-mix.py`/`dh-ui.py`를 고치면 `CP_INSTALL` 사본과 그 `MD5SUMS`도 함께 갱신.
- `recover/AppUpgrade`를 고치면 릴리스 ZIP의 `recover/`와 `recover` 태그 ZIP 양쪽이 대상(둘 다 같은 파일).

---

## 2. ② 실차 / i386 빌드·검증 필요

> 아래는 코드에서 확인한 **구조적 위험**과, 그것이 카페 신고 증상과 어떻게 이어지는지에 대한 가설이다. `Collect-Logs.cmd`로 받은 `op-latest.log`(내부 `aahu.log`, `video-mode.log`, `dh-ui.log`, `hud.log`, `bus-diag-*`)에서 아래 로그 문구가 나오는지로 판별한다.

### B1. 디코더 재시작 ↔ VideoFocus 5초 쿨다운 ↔ dh-ui 3초 grace → "화면이 죽었다 켜짐" (우선 상)
- 근거:
  - `aahu.c:1392-1395` `V_PULSE_FIRST_MS=4500`, `V_PULSE_REPEAT_MS=6000`, `V_PULSE_COOLDOWN_MS=5000`.
  - `aahu.c:1557-1605` (`vwr_await_idr_locked`, `vwr_decoder_lost_locked`) → 디코더가 죽거나 3초 쓰기 타임아웃·overflow 시 `v_wait_next_idr=1, v_idr_urgent=1`, **IDR이 올 때까지 모든 P프레임 폐기**.
  - `aahu.c:1749-1815` `vwr_handle_sink_failure`: 재시작 시 `vwr_idr_request_due_locked()`가 **쿨다운(5초) 안이면 펄스를 미룸** → 화면은 마지막 프레임에서 최대 5초+α 정지, 이후 `pulse_video_focus()`(UNFOCUSED→20ms→FOCUSED, `:1402-1412`)로 IDR 요청.
  - `dh-ui.py:3637-3646`: 영상 창이 사라지면(`real_video == 0`, 디코더 재시작) `vid_lost_since` 기록 → **3.0초** 뒤 `deactivate('AA session dropped')` + `auto_activate_pending=True`, 그와 동시에 `resume_appnavi('video lost grace')`로 AppNavi를 nice 0·전체 CPU로 **되살림**(`dh-ui.py:3629-3633`, `:1025-1053`) → 복구 중 경합 가중. `check_not_shown()`도 4초 뒤 `resume_appnavi`(`:997-1007`).
  - 즉 `5초 쿨다운` > `3.0초 grace`라 디코더 재시작 한 번이 AA 화면 OFF→(AppNavi 복귀)→자동 재진입 사이클로 번질 수 있다. dh-ui.log에 `video window disappeared -> holding host for 3.0s`, `... session dropped`, `auto-resuming aa after AppCamera exit`/`activating aa via switch/auto`가 연달아 찍히면 이 경로.
- 수정안(빌드+실차):
  1. `vwr_handle_sink_failure`에서 `v_idr_urgent`(디코더 상실 유래)일 때는 쿨다운을 무시하고 즉시 펄스(집중 폭주 방지는 “연속 2회 이상 실패 시”로 제한).
  2. `dh-ui.py`의 `vid_lost_since` grace를 3.0 → 8~10초로 늘리거나, aahu의 세션/디코더 상태(`aahu` 프로세스·`/tmp/aa-active-dec`·`/tmp/aa-nativedec-failed` 등)로 "세션 종료"와 "디코더 재시작 중"을 구분해 재시작 중엔 deactivate하지 않기.
  3. `check_not_shown`의 4초 `resume_appnavi`도 같은 기준으로 조정.
- 판별 로그: `aahu.log`의 `sink ch3 ... broken/stalled >3s`, `native transient stream restart (rc=31, n/6)`, `pulse`, `video queue full`, `video stats: ... drops=`; `video-mode.log`의 `dh-h264dec failed (rc=…)`, `transient rc=…`, `running legacy SW`; `dh-ui.log`의 위 문구.

### B2. 네이티브 디코더 "부팅 단위 영구 블랙리스트" → legacy gst 720p 저FPS (우선 상)
- 근거: `aa-video.sh:114-131` — `dh-h264dec`가 rc `21|23|30`(XError·Xv 포트/포맷 / XShm 2초 타임아웃 / X 연결 끊김; `dh-h264dec.c:25-35` 종료 코드표)을 **두 번** 내거나 그 외 rc면 `/tmp/aa-nativedec-failed` 기록 → 이후 이 부팅 동안 `gst-launch-0.10 ... ffdec_h264 ! xvimagesink` 720p로 폴백(`aa-video.sh:132-144`). Atom에서 2010년대 SW 디코더는 사실상 저FPS. `aahu.c:1782-1795`도 stall 1회(`werr==-2`)면 즉시 `arm_nativedec_gst_only`, `rc=31`이 6회 누적돼도 블랙리스트.
- 수정안: (1) 블랙리스트를 "영구" 대신 **TTL(예: 90초) 후 재시도**로. (2) gst로 가기 전에 **다른 Xv 포트(`-p 64` 등, `AAHU_XV_PORT`/`DH_XV_PORT`) 재시도** 또는 480p(`-w/-h`는 고정 1280x720라도 Xv 포트) 우선. (3) stall 1회는 재시작 1회 더 허용.
- 판별 로그: `video-mode.log`의 `native_rc=…`, `transient rc`, `running legacy SW (720p)`, `stats: … disp_fps=`.

### B3. CPU0 고정(디코더+AppNavi)의 실제 이득/손해 — 지도 이동 시 부하 (우선 중)
- 근거: `dh-ui.py:698` (`NAVI_NICE_BG=10`), `:1066-1090` (`_pin_decoder_cpu0` → 0x1), `:1092-1142` (`pause_appnavi` → AppNavi nice 10 + affinity 0x1), `:1025-1053` (`resume_appnavi` → nice 0 + 전체 CPU). `dh-h264dec.c:1191-1200` 페이서 30→24→20 FPS(디코드 EMA 28ms/46ms 초과 시).
- 구조: Atom E6xx 2-HT는 **같은 물리 코어의 형제 스레드**라 CPU0/CPU1 분리는 SMT 경합을 없애지 못한다. 정차 중엔 AppNavi가 조용하지만 **지도 이동 시 AppNavi 부하가 커지고**, 그 순간 디코드 시간이 28ms/46ms를 넘어 페이서가 24/20fps로 내려가며(이산 드롭 느낌) `OVERLAY_WAIT_MS=12`(`dh-h264dec.c:982-1030`) 초과 시 프레임 skip이 늘 수 있다. 반대로 dh-ui가 3~4초 grace로 AppNavi nice를 0으로 풀면(`B1`) 경합이 더 커진다.
- 검증/수정 후보: `op-latest.log`의 `AppNavi throttled (nice=10 pids=… cpu0=… dec_cpu0=…)`, `video stats`(dec_ms avg/p95/max, skips, paced, disp_fps), `ps -eo pcpu` 상위 줄로 CPU 분배 확인. 후보: Xorg(+USB IRQ)를 CPU1로 명시 고정해 CPU0을 디코더 전용에 가깝게, AppNavi nice를 15~19로, 또는 `disable-cpu-pin` 비교 주행. 실차 필요.

### B4. `AAHU_NAVI_MUTE` 장치 가드 vs `haeu1133-code` `8a9c1c2` TTS 뮤트 — 비교 및 보강 (우선 중)
- `8a9c1c2` 요지: `aa_hud_bridge.c`가 `/tmp/aa_session_active`(AA nav 채널 open/teardown/appRequestNaviFocusChange 반영)를 쓰고, `navi_tbt_guard.c`가 AA 세션 활성 동안 **OEM 내비 내부 TTS 플래그** `main_app(0x085fff00)+0x330=0`을 켜 **APPNAVI_v24 발화를 직접 뮤트**; **OEM 내비가 스스로 경로 안내를 시작하면(`EVT_SET_ROUTE_GUIDE=1`/CAN `0x115 b0=0x09`) 해제**하고, AA 세션 `1→0` 전이 시 원복.
- PAPA-H 현행: `aahu.c:908-913` `aa_guard_wanted()` = `shown && aa_guard_cfg && host_app && voice_session_live && !aa_guard_blocked && voice_vol>0` → **AA 세션 내내(화면 표시 중) `plughw:0,0`을 aplay로 점유**해서 순정 `AppNavi`가 장치를 열지 못하게 막음(장치 선점 방식). 세션 teardown 시 `voice_session_live=0`(`:3124`) → voice_thread가 sink 해제 → **연결 해제 시 원복은 이미 있음**.
- 차이/보강점:
  1. **OEM 경로 안내 시작 시 양보가 없다** → 순정 내비로 안내하면서(예: SCC 도로정보 유지) AA 화면을 띄우는 조합에서 순정 음성이 완전히 막힘. `aa-hud.py:571-700`은 이미 CAN `0x0115`로 순정 AppNavi 활성/검색/종료를 판별하므로, 그 상태를 `/tmp/oem-route-active` 같은 플래그로 쓰고 `aa_guard_wanted()`에서 false로 만들면 8a9c1c2의 override와 같은 효과를 **OEM 메모리 쓰기 없이** 얻는다.
  2. **`aa_guard_blocked` sticky** (`aahu.c:1039-1041`): 가드가 장치를 잡기 직전에 *AppNavi/aplay가 아닌* 다른 소유자(예: AppVR, gst-launch, 라디오)가 잡고 있었다면 `aa_guard_blocked=1`로 AA 화면이 내려갈 때까지(`!shown`에서만 해제) 가드를 포기 → 그 세션 동안 순정 내비 음성이 겹칠 수 있음(카페 2370572/2371044 "겹침" 가설). **TTL(예: 5~10초) 후 재시도**로 바꾸는 게 안전.
  3. 8a9c1c2의 **내부 메모리 직접 쓰기(`main_app+0x330`)는 채택 비추천**: OEM 바이너리 오프셋·시그니처 의존이고 "안정성 우선" 목표와 상충. 아이디어(세션 플래그 + OEM 안내 override + 해제 시 복원)만 차용.
  4. 참고: 8a9c1c2는 "AA nav 채널 open" 기준인데 PAPA-H는 "AA 세션+화면 표시" 기준 — AA 화면을 내려도 순정 음성이 곧바로 해제돼(가드 해제) 이 점은 PAPA-H가 낫다.

### B5. "AA 안내음 시 음악 볼륨 감소" (2370572/2371044) — 설계상 ducking인지 확인 (우선 중)
- 경로: `aahu.c:677-706 mix_set_locked` → `aa-mix.py:244-258 send_mix`가 `0x112, 0x70, 1`(내비 믹스 채널 ON)을 Micom에 보냄 → 순정 내비 안내와 **같은 믹스 채널**이라 메인(BT/AUX/라디오)이 자동으로 감쇠(ducking)된다. 순정 볼륨 변경 명령(`0x0113`)은 코드 어디서도 보내지 않음(`dh-ui.py:221,316-320`은 읽기 전용 로그/0x0211 조회만) 확인.
- 즉시 의심 지점: `voice_on_stop`(`aahu.c:1313-1325`) 뒤 **테일 30청크(600ms, `:1323`) + `aa-voice.sh` ALSA 버퍼 320ms** 동안 0x70이 열려 있어 감쇠가 길어지고, 짧은 시스템 알림(CH_SYSTEM)도 같은 0x70을 켠다(`aahu.c:1267-1285`, `:1292`). 안내/알림 빈도 높은 구간에서 "볼륨이 계속 낮아졌다 돌아온다"로 체감될 수 있음.
- 검증: `aahu.log`의 `speaker mix on/off (ch5)`, `aa-mix` stderr의 `navigation mix on sent`, `peer 0x70 mix -> on/off (aa_mix=1)`의 ON/OFF 간격 실측. 실차에서 꼭 `AAHU_NAVI_MUTE`와 분리해(가드 OFF 상태) 비교.
- 대안(실차 실험): 테일 600ms→200ms, 0x70 수명을 발화 구간+최소한만, `CH_SYSTEM` 알림은 별도 채널 믹스가 가능한지 Micom 오디오 채널 표 조사.

### B6. 나머지 (우선 하, 실차 확인 항목)
- **HUD 순정 화면 전환/yield 180s 재개**: `aa-hud.py:631-664` — 순정 AppNavi가 활성(`0x0115 b0∉{0x00,0x08,0x09}`)이면 180초 양보, 15초 무음이면 복귀, `0x09`(경로검색) 20초 양보. `dh-ui.py clear_stock_hud()`(`:910-925`)와 함께 순정 HUD로 돌아가는지 실차 확인(A5와 겹침).
- **dh-h264dec 페이서/Overlay 대기 상수 실차 타당성**: `dh-h264dec.c:1196-1200`(28/46ms), `:1217-1252`(tier 상승 1.2s), `:1725-1765`(`+8ms` 조기 허용치), `:982-1030`(12ms/200ms). `video-mode.log`의 `stats: ... dec_ms avg/p95/max skips paced cap disp_fps`로 판정.
- **HUD CAN 송신 안전성 재확인(변경 없음 권장)**: `aa-hud.py:35-40` 허용 ID `0x0114/0x0115/0x0123/0x0506` + CAN-TP `0x049B F0/F4`만, ADAS/SCC 금지 목록 유지. self-echo 미수신 전제(`CAN_RAW_RECV_OWN_MSGS` 기본 off)가 실제 커널 2.6.37에서 성립하는지 로그(`stock AppNavi active (0x0115 b0=0x…)`가 자기 송신 후 찍히는지)로 확인.

---

## 3. ③ 현행 유지 / CarPlay 무관 (스킵)

| 항목 | 판단 |
|---|---|
| GitHub 이슈 **#1** (AA 지도 글자 크기 / DPI 200) | **이미 해결됨**: `AAHU_DPI`(80~320, 기본 180)가 `aahu.c:719, 1963-1978`와 `run-aahu.sh`(`load_aahu_conf /navi/AA_INSTALL/aahu.conf`)로 지원. 이슈 요청의 `-p` CLI 옵션은 없어도 됨. 이슈에 사용법 회신만(선택: `-p` 추가는 i386 재빌드 동반 → 하). |
| GitHub 이슈 **#2** (무선 CarPlay 4분간 9~11.5 FPS) | `dhcp.c`/`cp-video.sh` CarPlay 범위 → 스킵. (참고: 요청자 로그의 디코드 시간 67–80ms는 CarPlay 디코더 스레드 옵션·CPU 경합 이슈로 보이며 AA `dh-h264dec` 경로와 별개.) |
| `dhcp.c`, `cp-*.sh`, `dh-mixwin.c`(MixVideo HW 가속 opt-in), `imirror/*` | 사용자 범위 밖(CarPlay/iMirror/실험 기능). MixVideo는 기본 꺼짐이므로 "안정성 우선"이면 켜지 말 것. |
| 카페 **2370685** (CarPlay 적용 중 후진기어 화면 밝기 이상·주차선 이중 → ENG모드 PGS 재코딩) | CarPlay(동글) 경로에서 꼬인 상태. AA만 쓰면 발생 경로 아님. AA 설치만 한 상태에서 후진카메라 전환·밝기·주차선 정상 여부는 1회 확인 권장(코드상 `dh-ui.py`가 `AppCamera` 최우선 양보, `dh-h264dec.c:343-372` tri-state fail-closed). |
| 과거 `SIGSTOP/SIGCONT` AppNavi 일시정지 등 폐기된 로직 | 현행 유지(폐기돼 있음, `dh-ui.py:694-699`). |
| `aa-mic.sh`(차량 마이크 경로, Gemini) | 이번 브리프 중점 범위 외. 기능 쓰려면 별도 감사 필요(현재 README도 "진행 중"). |

---

## 4. 카페 신고 → 코드 경로 매핑 (요약)

| 글 번호 | 증상 | 이 감사의 대응 | 1차 조치 |
|---|---|---|---|
| `2371090` | 정차 중 정상, 출발/지도 이동 시 화면 랙·깜빡임 죽었다 켜짐 | B1(쿨다운/grace 불일치), B2(legacy 폴백 영구화), B3(CPU0 경합) | 사용자 차량 로그 1회 수집으로 B1/B2/B3 판별 → 묶음 B |
| `2371090` | `Patch-SD.cmd 2번` 원복 실패 | **A1**(SD만 복원 + README 오안내), **A2**(.bak 없음 시 성공 메시지) | 묶음 A 최우선 |
| `2370685` | 후진기어 밝기 이상/주차선 이중 | CarPlay 경로 → ③ 스킵(AA 상태만 1회 육안 확인) | — |
| `2370572` / `2371044` | AA 안내음 시 음악 볼륨 감소, 순정 내비 음성 겹침/누락 | B5(0x70 ducking 설계), B4(가드 blocked sticky·OEM 안내 override) | 로그로 mix on/off 간격 확인, 가드 TTL + OEM override는 묶음 B |

---

## 5. 추천 수정 범위

### 묶음 A — "확실한 순정 복원 + 설정 보존 + 문서 정합" (1차, 실차 불필요)
- 포함: **A1, A2, A3, A4, A6, A7, A8, A9** (+ A5는 "순정 화면에서 HUD 유지 여부" 제품 결정 후)
- 손대는 파일: `sd_patch/patch-sd.ps1`, `recover/AppUpgrade`, `recover/patch-recover-sd.ps1`, `sd_patch/payload/AA_INSTALL/start-aa.sh`(+소스 `androidauto/car/start-aa.sh`), `sd_patch/payload/AA_INSTALL/run-aahu.sh`(+소스), `sd_patch/collect-logs.ps1`, `README.md`, `sd_patch/README.txt`/`설치설명서.html`, 그리고 수정된 payload의 `MD5SUMS`.
- 검증 방법(실차 없이): PowerShell에서 임시 폴더를 가짜 SD 트리로 두고 `patch-sd.ps1 -Target <tmp> -Action apply/verify/restore` 반복(.bak 있음/없음, 사용자 conf 보존, 실패 시 exit code), `recover/AppUpgrade`는 `AA_ROOT=` 테스트 트리나 `sh -n`·`dash -n` 문법 검사, payload `md5sum -c`.
- 기대 효과: "Patch-SD 2번 눌렀는데 그대로" 재발 차단, 업데이트 때 DPI 설정 날아가는 문제 해소, 주행 중 SD RW 리마운트 제거.

### 묶음 B — "AA 안정성(랙·깜빡임)" (2차, 실차 로그 + Docker i386 재빌드 필요)
- 선행: 사용자 차량에서 `Collect-Logs.cmd`로 로그 확보(`DH_LOGS/op-latest.log`, `video-mode.log`, `aahu.log`, `dh-ui.log`, `hud.log`). 위 판별 문구로 B1/B2/B3 중 실제 발생 경로를 먼저 가린다.
- 포함: **B1**(즉시 펄스·grace 확대), **B2**(블랙리스트 TTL·Xv 포트 재시도), **B4**(OEM 경로 안내 override 플래그, `aa_guard_blocked` TTL), **B5**(믹스 테일 축소 실험), **B3**(CPU/affinity 튜닝), 필요 시 B6.
- 빌드: `androidauto/src/build-dh-h264dec.sh`(Wheezy i386, FFmpeg 4.4.9 `/work/ff_install`, GLIBC≤2.13 검사), `androidauto/build-docker-i386.ps1`/`build.sh`(aahu). `recover`·`AA_INSTALL` MD5SUMS 갱신·`VERSION` 갱신 필요.
- 안전 원칙: `dh-h264dec.c`의 AppCamera fail-closed, `aahu.c`의 세대 스탬프 MediaAck, HUD 금지 ID 목록은 건드리지 않는다.

---

## 6. 확인하지 못한 것

- 실차/32비트 컴파일·실행, `build-docker-i386.ps1`/`build.sh` 재현성.
- 카페 원문 4건(로그인 카페) — 증상 요약만 사용.
- 실제 차량 `op-latest.log`가 없어 B1~B3 중 어느 가설이 지배적인지, `aa_guard_blocked`가 실제로 걸리는 빈도, `0x70` 믹스 ON/OFF 간격은 판정하지 못함.
- `recover/AppUpgrade`·`patch-recover-sd.ps1`은 코드 정독만, 실행 테스트 없음.
- `aa-mic.sh`(차량 마이크/Gemini), `dh-mixwin.c`, `cp-*`(CarPlay), `imirror`는 이번 범위에서 정독하지 않음.
- 순정 AppUpgrade ELF가 차량에서 실제로 설치 스크립트를 대체할 때 `/rw_data`를 건드리지 않는다는 전제는 프로젝트의 recover 설계(별도 AppUpgrade가 `/rw_data`와 `myip.sh`를 제거)에 근거한 추론이며 실차 미확인.

---

## 부록 — 감사한 파일 / 사실 확인 로그

- 정독: `androidauto/src/aahu.c`(3,146줄) 주요 구간 전부(세션 루프·voice_thread·vwr_thread·HUD 파싱·X 스레드·세션 종료), `androidauto/src/dh-h264dec.c`(1,839줄: Xv/SHM·페이서·메인 루프), `androidauto/src/dh-mixwin.c`(목록만), `sd_patch/payload/AA_INSTALL/{aa-hud.py, aa-mix.py, aa-video.sh, aa-voice.sh, start-aa.sh, run-aahu.sh, install.sh, uninstall.sh, aahu.conf.example, dh-ui.py 주요 구간}`, `sd_patch/payload/AppUpgrade`(481줄), `recover/{AppUpgrade, patch-recover-sd.ps1, README.txt}`, `sd_patch/{patch-sd.ps1, collect-logs.ps1, README.txt}`, `README.md`, `sd_patch/payload/AA_INSTALL/MD5SUMS`.
- 대조만: `CP_INSTALL/start-cp.sh`(dongle 없을 때 `dhcp` 미기동 → AA가 CarPlay에 양보하지 않음 확인), `CP_INSTALL/install.sh`/`IM_INSTALL/install.sh`(myip.sh 블록 마커가 recover의 awk 패턴과 일치), `androidauto/src/build-dh-h264dec.sh`.
- 확인 명령 요지: `md5sum -c MD5SUMS`(AA/CP/IM 전부 OK), 릴리스 ZIP 대조(내용 동일), `git diff HEAD FETCH_HEAD`(빈 출력).
- GitHub: 업스트림 이슈 #1·#2(OPEN, 2026-12-24), 릴리스 `R1.1.1`(2026-12-25), `recover`; `haeu1133-code/genesis-dh-g80-gcs-aa@8a9c1c2` diff 확인(`aa_hud_bridge.c` +13, `navi_tbt_guard.c` +61/-13).
