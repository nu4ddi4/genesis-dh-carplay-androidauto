==============================================================
 제네시스 DH 9.2" 완전 순정 복원 (Recover) 안내
==============================================================

이 폴더는 차량에 설치된 AA / CarPlay / 미러링 패치를
차량 내부(/rw_data, /home/meego/myip.sh)와 SD카드에서
완전히 제거하고 100% 공장 순정 상태로 되돌리는 복원 패키지입니다.

[사용 방법 - 3단계]
1. 차량 내비게이션 SD카드를 PC에 꽂고,
   Patch-Recover-SD.cmd 를 더블클릭해 실행합니다.
   (또는 AppUpgrade 파일 1개만 SD카드 최상위 폴더에 직접 복사해도 됩니다.)
   - SD 식별 파일(.lge.upgrade.xml / GENESIS_DH_2014_DIS_Bluelink.ver / Bin\AppNavi)과
     MBR/FAT 파티션을 확인합니다. 확인에 경고가 있으면 대문자 YES 를 입력해야 진행됩니다.
   - 제거/복사/검증 중 하나라도 실패하면 [FAIL] 로 끝나고 exit 1 로 종료합니다.

2. SD카드를 안전하게 제거한 뒤 차량 내비 슬롯에 꽂고 시동을 켭니다.

3. 차량 화면에서 [홈] -> [설정] -> [시스템 정보] -> [업데이트] 를 1회 누릅니다.
   - 초록색 "DH FACTORY STOCK RESTORED OK!" 배너가 뜨면 복원 완료입니다.
   - 차량 내부 패치 파일, 자동 실행 훅, SD카드 패치 파일이 모두 자동 삭제됩니다.
     (SD: AA_INSTALL, CP_INSTALL, IM_INSTALL, AppUpgrade, AppUpgrade.stock.bak,
      cp-appupgrade.log, dh-hwinfo.log, diag-logs.txt·.old / 내부: /rw_data/{aahu,dhcp,imirror},
      cp-appupgrade.log, dh-recover.log, myip.sh 훅)
   - SD카드가 쓰기 불가(remount rw 실패 등)라 SD 정리가 건너뛰어지면 초록 대신
     빨간 "STOCK RESTORE PARTIAL - SD CLEANUP FAILED" 배너가 뜹니다.
     이때 차량 내부는 이미 순정으로 정리된 상태이므로, SD카드의 패치 파일만 PC에서 정리하세요.
   - 시동을 껐다 켜면 100% 순정 상태로 돌아옵니다.

※ 참고:
- 순정 지도 파일, 시스템 펌웨어, DH_LOGS, DH_STOCK 백업은 절대 건드리지 않습니다.
- 복원 직전 기존 로그가 있었다면 SD카드 DH_LOGS\ 폴더에 자동 보존됩니다.
  (DH_LOGS\dh-recover.log 에 복원 로그도 함께 남습니다)
