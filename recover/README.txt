==============================================================
 제네시스 DH 9.2" 완전 순정 복원 (Recover) 안내
==============================================================

이 폴더는 차량에 설치된 AA / CarPlay / 미러링 패치를
차량 내부(/rw_data, /home/meego/myip.sh)와 SD카드에서
완전히 제거하고 100% 공장 순정 상태로 되돌리는 복원 패키지입니다.

[사용 방법 - 3단계]
1. 차량 내비게이션 SD카드를 PC에 꽂고,
   legacy\Patch-Recover-SD.cmd 를 더블클릭해 실행합니다.
   (또는 AppUpgrade 파일 1개만 SD카드 최상위 폴더에 직접 복사해도 됩니다.)
   - SD 식별 파일(.lge.upgrade.xml / GENESIS_DH_2014_DIS_Bluelink.ver / Bin\AppNavi)과
     MBR/FAT 파티션을 확인합니다. 확인에 경고가 있으면 대문자 YES 를 입력해야 진행됩니다.
   - 제거/복사/검증 중 하나라도 실패하면 [FAIL] 로 끝나고 exit 1 로 종료합니다.

2. SD카드를 안전하게 제거한 뒤 차량 내비 슬롯에 꽂고 시동을 켭니다.

3. 차량 화면에서 [홈] -> [설정] -> [시스템 정보] -> [업데이트] 를 1회 누릅니다.
   - 초록색 "DH FACTORY STOCK RESTORED OK!" 배너가 뜨면 복원 완료입니다.
   - 차량 내부 패치 파일, 자동 실행 훅, SD카드 패치 파일이 모두 자동 삭제됩니다.
     (SD: AA_INSTALL, CP_INSTALL, IM_INSTALL, 복원용 AppUpgrade, AppUpgrade.previous·AppUpgrade.new-* 잔여물,
      cp-appupgrade.log, dh-hwinfo.log, diag-logs.txt·.old / 내부: /rw_data/{aahu,dhcp,imirror},
      cp-appupgrade.log, dh-recover.log, myip.sh 훅)
   - SD의 순정 백업 AppUpgrade.stock.bak(ELF)은 삭제하지 않고 AppUpgrade 자리로 되돌려 놓습니다.
     (백업이 비었거나 ELF가 아니면 지우지 않고 그대로 둡니다)
   - 차량 내부 정리가 실패하면 "STOCK RESTORE PARTIAL - INTERNAL CLEANUP FAILED"가 표시됩니다.
     복원용 SD 파일을 보존하므로 같은 카드로 업데이트를 다시 실행할 수 있습니다.
   - "STOCK RESTORE PARTIAL - SD CLEANUP FAILED"(또는 STATUS WRITE FAILED·SD REMOUNT FAILED)가 표시되면
     차량 내부 정리는 이미 끝난 상태(순정)이고 SD카드 마무리만 실패한 것입니다. SD 쓰기 상태를 확인한 뒤
     같은 카드로 업데이트를 한 번 더 실행하세요.
   - 초록색 완료 배너가 표시된 뒤 재부팅하면 순정 상태로 돌아옵니다.

※ 참고:
- 순정 지도 파일, 시스템 펌웨어, DH_LOGS, DH_STOCK 백업은 절대 건드리지 않습니다.
- 복원 직전 기존 로그가 있었다면 SD카드 DH_LOGS\ 폴더에 자동 보존됩니다.
  (DH_LOGS\dh-recover.log 에 복원 로그도 함께 남습니다)
