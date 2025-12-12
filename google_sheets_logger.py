# google_sheets_logger.py

import gspread
import pandas as pd
from oauth2client.service_account import ServiceAccountCredentials
from typing import List

# 1. 服務帳戶憑證檔案的路徑 (使用您的實際檔名)
SERVICE_ACCOUNT_FILE = 'cool-arch-473307-c4-8390158ecc84.json' 

# 🚨 關鍵修改：使用試算表「名稱」
SHEET_NAME = 'PygameMonopolyGameLog' 


def authenticate_google_sheets():
    """使用服務帳戶憑證進行認證"""
    try:
        scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
        creds = ServiceAccountCredentials.from_json_keyfile_name(SERVICE_ACCOUNT_FILE, scope)
        client = gspread.authorize(creds)
        return client
    except Exception as e:
        print(f"Google Sheets 認證失敗，請檢查 JSON 檔案名稱與位置。")
        print(f"詳細錯誤: {e}") 
        return None

def write_log_to_sheet(log_messages: List[str], final_leaderboard: List[dict]):
    client = authenticate_google_sheets()
    if client is None:
        return

    try:
        # 🚨 關鍵修改：使用 open(名稱) 來開啟試算表
        sheet = client.open(SHEET_NAME) 
        
        # 2. 寫入日誌 (工作表 1)
        try:
            log_worksheet = sheet.worksheet('Game Log')
        except gspread.WorksheetNotFound:
            log_worksheet = sheet.add_worksheet(title="Game Log", rows="1000", cols="5")
        
        log_data = [[i+1, log_messages[i]] for i in range(len(log_messages))]
        log_data.insert(0, ["Index", "Log Message"])
        
        log_worksheet.clear()
        log_worksheet.update('A1', log_data)
        print(f"日誌已成功寫入工作表 'Game Log'。總共 {len(log_messages)} 條記錄。")

        # 3. 寫入排行榜 (工作表 2)
        try:
            lb_worksheet = sheet.worksheet('Leaderboard')
        except gspread.WorksheetNotFound:
            lb_worksheet = sheet.add_worksheet(title="Leaderboard", rows="100", cols="10")
            
        df = pd.DataFrame(final_leaderboard)
        lb_data = [df.columns.values.tolist()] 
        lb_data.extend(df.values.tolist())
        
        lb_worksheet.clear()
        lb_worksheet.update('A1', lb_data)
        print("排行榜已成功寫入工作表 'Leaderboard'。")

    except Exception as e:
        # 🚨 保持詳細錯誤輸出
        print(f"寫入 Google Sheets 失敗，請檢查試算表名稱是否正確，以及是否已共用給服務帳戶 Email。")
        print(f"詳細錯誤: {e}")
        
# 測試區塊，用於獨立測試連線
if __name__ == '__main__':
    print("--- 正在獨立測試 Google Sheets 連線與寫入 ---")
    test_logs = ["Game start!", "Player A rolls 3", "Player B buys land", "Game Over!"]
    test_leaderboard = [
        {'Rank': 1, 'Name': 'Player A', 'Total_Asset': 35000, 'Cash': 10000},
        {'Rank': 2, 'Name': 'AI-Red', 'Total_Asset': 25000, 'Cash': 5000},
    ]
    write_log_to_sheet(test_logs, test_leaderboard)
    print("--- 測試結束。請檢查您的 Google Sheets ---")