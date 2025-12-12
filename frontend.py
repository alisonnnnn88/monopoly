import pygame
import random
import time
import yfinance as yf
import math
import sys 
import csv 
import os # <--- 修正 1: 新增 os 模組用於處理路徑

# 移除了 tabulate 庫，因為它在 Pygame 介面中不使用

try:
    from google_sheets_logger import write_log_to_sheet
    SHEETS_LOGGING_ENABLED = True
except ImportError:
    # print("警告: 無法導入 google_sheets_logger.py，Google Sheets 日誌功能已停用。")
    SHEETS_LOGGING_ENABLED = False
    
# ====== 全局股票列表與價格 (使用你的後端程式碼) ======
STOCK_LIST = ["2330.TW", "2317.TW", "2454.TW", "2412.TW", "2303.TW", "2308.TW"]
stock_prices = {s: round(random.uniform(50, 700), 2) for s in STOCK_LIST}

# ====== Player 類別 (使用你的後端程式碼) ======
class Player:
    def __init__(self, name, color, money=20000, is_ai=False, personality=None):
        self.name = name
        self.color = color  # 玩家顏色
        self.money = money
        self.pos = 0
        self.skip_turn_count = 0
        self.is_ai = is_ai
        self.stocks = {}  # 股票代號 -> {"shares": 股數, "avg_price": 平均買入價}
        self.personality = personality

    def get_total_asset(self):
        """計算總資產：現金 + 股票市值"""
        stock_value = 0
        for stock_id, holding in self.stocks.items():
            if stock_id in stock_prices:
                # 這裡的 holding["shares"] 就是股數
                stock_value += holding["shares"] * stock_prices[stock_id]
        return self.money + stock_value

    def __str__(self):
        money_str = f"{self.money:.2f}"
        if self.is_ai:
            return f"{self.name} ({self.personality}): 錢 {money_str}, 位置 {self.pos}, 暫停 {self.skip_turn_count}, 股票 {self.stocks}"
        else:
            return f"{self.name}: 錢 {money_str}, 位置 {self.pos}, 暫停 {self.skip_turn_count}, 股票 {self.stocks}"


# ====== Tile 類別 (使用你的後端程式碼) ======
class Tile:
    def __init__(self, name, tile_type, price=0):
        self.name = name
        self.type = tile_type
        self.price = price
        self.owner = None
        self.color = (255, 255, 255) # 初始白色

    def __str__(self):
        if self.type == "land":
            owner = self.owner.name if self.owner else "無人"
            return f"{self.name} ({self.type}) 價格 {self.price} 所有者: {owner}"
        return f"{self.name} ({self.type})"

# ====== 建立遊戲板 (修正為 28 格) ======
board = [
    Tile("起點", "start"),
    Tile("象山站", "land", 3900),
    Tile("台北101/世貿站", "land", 4200),
    Tile("監獄", "jail"),
    Tile("信義安和站", "land", 3500),
    Tile("大安站", "land", 3400),
    Tile("大安森林公園站", "land", 3800),
    Tile("醫院", "hospital"),
    Tile("東門站", "land", 3200),
    Tile("股票市場", "stock"),
    Tile("中正紀念堂站", "land", 3100),
    Tile("台大醫院站", "land", 2900),
    Tile("台北車站", "land", 3300),
    Tile("中山站", "land", 3500),
    Tile("醫院", "hospital"),
    Tile("雙連站", "land", 3100),
    Tile("民權西路站", "land", 2800),
    Tile("監獄", "jail"),
    Tile("圓山站", "land", 3000),
    Tile("股票市場", "stock"),
    Tile("劍潭站", "land", 2400),
    Tile("士林站", "land", 2600),
    Tile("芝山站", "land", 2700),
    Tile("明德站", "land", 2500),
    Tile("醫院", "hospital"),
    Tile("芝山站", "land", 2700),
    Tile("忠義站", "land", 2600),
    Tile("監獄", "jail"),
    # 已移除關渡站和紅樹林站，使總格數為 28 (0-27)
]

# ====== 函式：抓取今日股票價格 (使用你的後端程式碼) ======
def update_real_stock_prices():
    """模擬更新現實股價，並增加小幅隨機波動"""
    for s in STOCK_LIST:
        try:
            ticker = yf.Ticker(s)
            # 使用更短的歷史週期，避免長時間抓取
            hist = ticker.history(period="1wk") 
            if not hist.empty:
                # 抓取最新的收盤價
                latest_close = hist['Close'].iloc[-1]
                # 增加隨機波動，讓遊戲更有趣
                fluctuation = random.uniform(0.98, 1.02) 
                stock_prices[s] = round(float(latest_close) * fluctuation, 2)
        except Exception as e:
            # 如果抓取失敗，則使用舊股價，並增加純隨機波動
            stock_prices[s] = round(stock_prices[s] * random.uniform(0.95, 1.05), 2)
            pass

# ====== 擲骰 (使用你的後端程式碼) ======
def roll_dice():
    return random.randint(1, 6)

# ====== AI 購地策略 (使用你的後端程式碼) ======
def ai_decision_buy_land(player, tile):
    money = player.money
    price = tile.price
    personality = player.personality
    if money < price + 1000:
        return False
    same_area_count = sum(1 for t in board if t.owner == player and t.type == "land" and abs(board.index(t)-board.index(tile)) <= 2)
    base_prob = 0.0
    if personality == "保守":
        base_prob = 0.3
        if money > 8000:
            base_prob += 0.2
        if same_area_count >= 2:
            base_prob += 0.3
        if price > 3000:
            base_prob -= 0.2
    elif personality == "激進":
        base_prob = 0.7
        if money > 5000:
            base_prob += 0.1
        if same_area_count >= 2:
            base_prob += 0.2
        if price > 3000:
            base_prob += 0.1
    elif personality == "投機":
        base_prob = 0.5 + random.uniform(-0.1, -0.1)
        if same_area_count >= 2:
            base_prob += 0.3
        if price > 4000:
            base_prob -= 0.2
    return random.random() < base_prob

# ====== AI 股票操作 (修正為以股為單位) ======
def ai_stock_action(player):
    """AI 自動執行一次買賣操作"""
    # AI 進入市場時也更新一次股價
    for s in STOCK_LIST:
        stock_prices[s] = round(stock_prices[s] * random.uniform(0.95, 1.05), 2)
    
    action_log = []
    
    for stock_id, price in stock_prices.items():
        holding = player.stocks.get(stock_id, {"shares": 0, "avg_price": 0})
        shares_owned = holding["shares"]
        money = player.money
        personality = player.personality

        # 買入邏輯
        buy_shares = 0
        if money >= price and random.random() < 0.5: # 50% 機率考慮買入
            # AI 交易以股為單位
            if personality == "保守":
                # 買入資金限制 (例如，最多用總現金的 1/5 買入)
                max_buy_money = money * 0.2
                buy_shares = max(0, int(max_buy_money // price))
            elif personality == "激進":
                max_buy_money = money * random.uniform(0.4, 0.7)
                buy_shares = max(0, int(max_buy_money // price))
            elif personality == "投機":
                max_buy_money = money * random.uniform(0.1, 0.5)
                buy_shares = max(0, int(max_buy_money // price))

            # 確保至少買 1 股
            buy_shares = max(0, buy_shares)
            
            if buy_shares > 0:
                max_affordable_shares = int(money // price)
                buy_shares = min(buy_shares, max_affordable_shares)
                
                # 確保是整數股數
                buy_shares = int(buy_shares)
                
                if buy_shares > 0:
                    cost = buy_shares * price
                    player.money -= cost
                    player.money = round(player.money, 2)
                    new_shares = shares_owned + buy_shares
                    prev_cost = holding["avg_price"] * shares_owned
                    avg_price = (prev_cost + cost) / new_shares if new_shares > 0 else 0
                    player.stocks[stock_id] = {"shares": new_shares, "avg_price": avg_price}
                    action_log.append(f"{player.name} 買入 {buy_shares} 股 {stock_id}，花費 {cost:.2f}")
                    
        # 賣出邏輯
        if shares_owned > 0 and random.random() < 0.3: # 30% 機率考慮賣出
            sell_shares = 0
            if personality == "保守":
                sell_shares = shares_owned // 4 # 賣出四分之一
            elif personality == "激進":
                sell_shares = max(1, int(shares_owned * random.uniform(0.1, 0.5)))
            else: # 投機
                sell_shares = random.randint(1, shares_owned // 2 + 1)
            
            sell_shares = max(0, sell_shares)
            sell_shares = min(sell_shares, shares_owned)
            
            # 確保是整數股數
            sell_shares = int(sell_shares)

            if sell_shares > 0:
                player.stocks[stock_id]["shares"] -= sell_shares
                income = sell_shares * price
                player.money += income
                player.money = round(player.money, 2)
                if player.stocks[stock_id]["shares"] == 0:
                    player.stocks[stock_id]["avg_price"] = 0
                action_log.append(f"{player.name} 賣出 {sell_shares} 股 {stock_id}，收入 {income:.2f}")
                
    return action_log

# ====== 隨機事件 (使用你的後端程式碼) ======
def random_event(player):
    events = [
        {"desc": "政策補貼", "money": 3000},
        {"desc": "捷運站撿到錢", "money": 500},
        {"desc": "發票中獎", "money": 1000},
        {"desc": "遇到車禍", "money": -1500},
        {"desc": "銀行罰款", "money": -1000},
        {"desc": "被搶劫", "money": -500},
    ]
    ev = random.choice(events)
    player.money += ev["money"]
    player.money = round(player.money, 2) # 確保精度
    return ev

# ====== Pygame 初始化設定 ======
pygame.init()

# 螢幕尺寸 (1000x600)
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 600
SCREEN = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Pygame 大富翁")

# 顏色
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
GREEN = (0, 255, 0)
GRAY = (200, 200, 200)
LIGHT_BLUE = (173, 216, 230) # 新增淡藍色
DARK_GRAY = (50, 50, 50) # 新增深灰色 (用於陰影)

# 玩家顏色 (紅色 藍色 黃色 綠色)
PLAYER_COLORS = [(255, 0, 0), (0, 0, 255), (255, 200, 0), (0, 150, 0)] 

pygame.font.init()
# 字型設定 (確保中文字型能正確顯示)
try:
    # 嘗試使用微軟正黑體，如果失敗則使用預設
    TITLE_FONT = pygame.font.SysFont("Microsoft JhengHei", 36)
    NORMAL_FONT = pygame.font.SysFont("Microsoft JhengHei", 16)
    SMALL_FONT = pygame.font.SysFont("Microsoft JhengHei", 12)
    STOCK_FONT = pygame.font.SysFont("Microsoft JhengHei", 20)
except Exception:
    TITLE_FONT = pygame.font.Font(None, 36)
    NORMAL_FONT = pygame.font.Font(None, 16)
    SMALL_FONT = pygame.font.Font(None, 12)
    STOCK_FONT = pygame.font.Font(None, 20)
    print("警告: 中文字型載入失敗，使用預設字型。")


# 遊戲板尺寸 (修正為 28 格)
BOARD_SIZE = 28 # 28 個格子
BOARD_RECT = pygame.Rect(0, 0, 600, 600) # 棋盤區域 600x600
STATUS_RECT = pygame.Rect(600, 0, 400, 600) # 狀態面板區域 400x600
TILE_COUNT_PER_SIDE = BOARD_SIZE // 4 + 1 # 8個邊長，8個格子
TILE_WIDTH = BOARD_RECT.width // TILE_COUNT_PER_SIDE # 75
TILE_HEIGHT = BOARD_RECT.height // TILE_COUNT_PER_SIDE # 75

# ====== 函數: 座標轉換 ======
def get_tile_rect(index):
    """根據格子索引回傳 Pygame Rect 物件"""
    side_length = TILE_COUNT_PER_SIDE - 1 # 7
    
    if index < side_length: # 底部 (0-6)
        x = index * TILE_WIDTH
        y = BOARD_RECT.height - TILE_HEIGHT
    elif index < side_length * 2: # 右側 (7-13)
        x = BOARD_RECT.width - TILE_WIDTH
        y = BOARD_RECT.height - TILE_HEIGHT - (index - side_length) * TILE_HEIGHT
    elif index < side_length * 3: # 頂部 (14-20)
        x = BOARD_RECT.width - TILE_WIDTH - (index - side_length * 2) * TILE_WIDTH
        y = 0
    else: # 左側 (21-27)
        x = 0
        y = (index - side_length * 3) * TILE_HEIGHT
        
    # 修正四個角
    if index == 0: # 左下角
        x = 0
        y = BOARD_RECT.height - TILE_HEIGHT
    elif index == side_length: # 右下角 (7)
        x = BOARD_RECT.width - TILE_WIDTH
        y = BOARD_RECT.height - TILE_HEIGHT
    elif index == side_length * 2: # 右上角 (14)
        x = BOARD_RECT.width - TILE_WIDTH
        y = 0
    elif index == side_length * 3: # 左上角 (21)
        x = 0
        y = 0
        
    return pygame.Rect(x, y, TILE_WIDTH, TILE_HEIGHT)

# ====== 函數: 繪製棋盤 ======
def draw_board(surface):
    for i, tile in enumerate(board):
        rect = get_tile_rect(i)
        
        # 繪製格子底色 (被購買的土地會變色)
        bg_color = tile.color
        if tile.owner:
            # 使用 owner 的顏色，但稍微淡化，區分玩家標記
            owner_color = tile.owner.color
            bg_color = (owner_color[0]//3 + 170, owner_color[1]//3 + 170, owner_color[2]//3 + 170)
        
        pygame.draw.rect(surface, bg_color, rect)
        pygame.draw.rect(surface, BLACK, rect, 1) # 邊框
        
        # 繪製格子名稱
        text_surf = SMALL_FONT.render(tile.name, True, BLACK)
        surface.blit(text_surf, (rect.x + 5, rect.y + 5))
        
        # 繪製價格/資訊
        info_text = ""
        if tile.type == "land":
            info_text = f"價:{tile.price:,.0f}" # 格式化顯示
        elif tile.type == "jail":
            info_text = "停2回"
        elif tile.type == "hospital":
            info_text = "停1回"
        elif tile.type == "stock":
            info_text = "市場"
            
        info_surf = SMALL_FONT.render(info_text, True, BLACK)
        surface.blit(info_surf, (rect.x + 5, rect.y + TILE_HEIGHT - 20))

# ====== 函數: 繪製玩家標記 ======
def draw_players(surface, players):
    for player in players:
        rect = get_tile_rect(player.pos)
        
        # 繪製玩家標記 (圓圈)
        center_x = rect.x + TILE_WIDTH // 2
        center_y = rect.y + TILE_HEIGHT // 2
        
        # 調整多個玩家在同一格時的位置
        player_index = players.index(player)
        offset_x = (player_index % 2) * 10 - 5
        offset_y = (player_index // 2) * 10 - 5
        
        pygame.draw.circle(surface, player.color, (center_x + offset_x, center_y + offset_y), 8)
        pygame.draw.circle(surface, BLACK, (center_x + offset_x, center_y + offset_y), 8, 1)

# ====== 函數: 繪製狀態面板 (可愛化修改) ======
def draw_status(surface, current_player, players, dice_result, log_messages):
    # 繪製狀態面板整體背景 (圓角)
    pygame.draw.rect(surface, LIGHT_BLUE, STATUS_RECT, border_radius=15)
    pygame.draw.rect(surface, BLACK, STATUS_RECT, 2, border_radius=15)
    
    # 標題 (使用較大的字體)
    title_surf = TITLE_FONT.render(" ", True, BLACK)
    surface.blit(title_surf, (STATUS_RECT.x + 10, 10))

    # --- 玩家資訊 ---
    y_offset = 50
    # 顯示所有玩家 (all_players 是 GameState 實例的一部分)
    active_players_for_display = game_state.all_players if 'game_state' in globals() else players
    card_width = STATUS_RECT.width - 20
    
    for player in active_players_for_display:
        total_asset = player.get_total_asset()
        
        name = f"{player.name}"
        money = f"現金: ${player.money:,.0f}"
        asset = f"資產: ${total_asset:,.0f}"
        status = f"暫停: {player.skip_turn_count} 回"
        
        is_current = player == current_player 
        
        # 1. 繪製陰影 (立體感)
        shadow_rect = pygame.Rect(STATUS_RECT.x + 15, y_offset + 5, card_width - 10, 75)
        pygame.draw.rect(surface, DARK_GRAY, shadow_rect, border_radius=8)

        # 2. 繪製玩家資訊卡片 (圓角)
        player_card_rect = pygame.Rect(STATUS_RECT.x + 10, y_offset, card_width, 75)
        bg_color = (255, 255, 255) if not is_current else (200, 255, 200) # 當前玩家用淡綠色
        pygame.draw.rect(surface, bg_color, player_card_rect, border_radius=8)
        
        # 3. 繪製玩家顏色標籤 (左側條狀)
        tag_rect = pygame.Rect(STATUS_RECT.x + 10, y_offset, 5, 75)
        pygame.draw.rect(surface, player.color, tag_rect, border_radius=8)
        
        # 4. 繪製邊框
        pygame.draw.rect(surface, BLACK, player_card_rect, 2, border_radius=8)
        
        # 5. 繪製文字
        name_surf = STOCK_FONT.render(name, True, BLACK) # 名字用大一點
        money_surf = NORMAL_FONT.render(money, True, RED if player.money < 0 else BLACK) 
        asset_surf = NORMAL_FONT.render(asset, True, BLACK)
        status_surf = NORMAL_FONT.render(status, True, BLACK)
        
        surface.blit(name_surf, (STATUS_RECT.x + 20, y_offset + 5))
        surface.blit(money_surf, (STATUS_RECT.x + 20, y_offset + 28))
        surface.blit(asset_surf, (STATUS_RECT.x + 20, y_offset + 48))
        surface.blit(status_surf, (STATUS_RECT.x + 150, y_offset + 5))
        
        y_offset += 80

    # --- 骰子結果 (圓角背景，向下移動) ---
    dice_text = f"骰子: {dice_result}" if dice_result > 0 else " "
    dice_surf = STOCK_FONT.render(dice_text, True, BLACK) # 骰子用大一點
    
    dice_bg_rect = pygame.Rect(STATUS_RECT.x + 10, 395, STATUS_RECT.width - 20, 50)
    pygame.draw.rect(surface, YELLOW, dice_bg_rect, border_radius=10) # 圓角黃色背景
    pygame.draw.rect(surface, BLACK, dice_bg_rect, 2, border_radius=10)
    
    # 居中放置骰子文字
    surface.blit(dice_surf, (STATUS_RECT.x + STATUS_RECT.width // 2 - dice_surf.get_width() // 2, 405)) 

    # --- 訊息日誌 (向下移動) ---
    log_title_surf = STOCK_FONT.render("訊息日誌:", True, (0, 100, 0)) # 標題使用深綠色
    surface.blit(log_title_surf, (STATUS_RECT.x + 10, 455)) 
    
    log_y = 475 # Y 座標從 470 改為 475
    for message in log_messages[-7:]: # 顯示最近 7 條
        log_surf = SMALL_FONT.render(message, True, BLACK)
        surface.blit(log_surf, (STATUS_RECT.x + 10, log_y))
        log_y += 15
        
# ====== 類別: 按鈕 (通用 - 添加圓角) ======
class Button:
    def __init__(self, rect, text, font, color, text_color, action=None, radius=8):
        self.rect = rect
        self.text = text
        self.font = font
        self.color = color
        self.text_color = text_color
        self.action = action
        self.radius = radius # 新增圓角參數
        
    def draw(self, surface):
        # 繪製陰影 (向下向右偏移 2 像素)
        shadow_rect = self.rect.move(2, 2)
        pygame.draw.rect(surface, DARK_GRAY, shadow_rect, border_radius=self.radius)

        # 繪製主按鈕 (圓角)
        pygame.draw.rect(surface, self.color, self.rect, border_radius=self.radius)
        pygame.draw.rect(surface, BLACK, self.rect, 1, border_radius=self.radius)
        
        text_surf = self.font.render(self.text, True, self.text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)
        
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                if self.action:
                    self.action()
                    return True
        return False
        
# ====== 類別: 數字鍵盤 (虛擬鍵盤) ======
class NumberPad:
    def __init__(self, x, y, width, height, target_ui):
        self.rect = pygame.Rect(x, y, width, height)
        self.target_ui = target_ui # 股票市場 UI 實例
        self.buttons = []
        self._setup_buttons()

    def _setup_buttons(self):
        # 鍵盤佈局: 1 2 3, 4 5 6, 7 8 9, CLR 0 (隱藏 OK，使用主介面的確認按鈕)
        button_size = 45
        padding = 5
        x_start = self.rect.x + padding
        y_start = self.rect.y + padding
        
        keys = ['1', '2', '3', '4', '5', '6', '7', '8', '9', 'C', '0'] # 移除 OK
        
        for i, key in enumerate(keys):
            row = i // 3
            col = i % 3
            
            x = x_start + col * (button_size + padding)
            # 'C' 和 '0' 在第四行
            if i >= 9:
                 row = 3
                 col = i - 9 + 1 # C 在第二欄, 0 在第三欄
                 x = x_start + (col-1) * (button_size + padding)
                 
            y = y_start + row * (button_size + padding)
            rect = pygame.Rect(x, y, button_size, button_size)
            
            color = GRAY
            text_color = BLACK
            action = None
            
            if key.isdigit():
                action = lambda k=key: self.target_ui.add_digit(int(k))
            elif key == 'C':
                color = RED
                action = self.target_ui.clear_input
                
            # 使用圓角按鈕
            btn = Button(rect, key, NORMAL_FONT, color, text_color, action, radius=5)
            self.buttons.append(btn)

    def draw(self, surface):
        # 繪製鍵盤背景 (圓角)
        pygame.draw.rect(surface, DARK_GRAY, self.rect, border_radius=10)
        pygame.draw.rect(surface, BLACK, self.rect, 2, border_radius=10)
        
        for button in self.buttons:
            button.draw(surface)

    def handle_event(self, event):
        for button in self.buttons:
            if button.handle_event(event):
                return True
        return False


# ====== 遊戲主邏輯 (簡化) ======
class GameState:
    def __init__(self):
        # 初始化玩家 (使用你的後端設定)
        player_names = ["玩家", "AI-藍", "AI-黃", "AI-綠"]
        personalities = [None, "保守", "激進", "投機"]
        player_colors = PLAYER_COLORS
        
        self.players = []
        for i, name in enumerate(player_names):
            is_ai = i > 0
            color = player_colors[i]
            self.players.append(Player(name, color, money=20000, is_ai=is_ai, personality=personalities[i]))
            
        # 存儲所有玩家，用於排行榜，即使破產也不會移除
        self.all_players = self.players[:] 
            
        self.current_player_index = 0
        self.dice_result = 0
        self.log_messages = ["遊戲開始！"]
        self.game_over = False
        # 新增 POST_ROLL_WAIT 狀態
        self.state = "ROLL" # ROLL, POST_ROLL_WAIT, MOVING, ACTION, BUY_LAND, STOCK_MARKET

        # 【房地產事件修正 1】：新增回合計數
        self.round_count = 0 
        # self.real_estate_event_triggered = False # 移除：因為現在是重複觸發

        # 初始化股票價格
        update_real_stock_prices()
        
        # UI 元素
        self.roll_button = Button(
            # Y 座標從 300 移到 400
            pygame.Rect(650, 400, 150, 40), 
            "擲骰子", 
            NORMAL_FONT, 
            WHITE, 
            BLACK, 
            self.roll_dice_action
        )
        self.buy_button = Button(
            pygame.Rect(810, 400, 80, 40), # Y 座標從 300 移到 400
            "購買", 
            NORMAL_FONT, 
            BLUE, 
            WHITE, 
            self.buy_land_action
        )
        self.skip_button = Button(
            pygame.Rect(900, 400, 80, 40), # Y 座標從 300 移到 400
            "跳過", 
            NORMAL_FONT, 
            RED, 
            WHITE, 
            self.skip_land_action
        )
        # 初始隱藏購買按鈕
        self.buy_button.rect.x = -100
        self.skip_button.rect.x = -100
        
        # 股票市場 UI 
        self.stock_market_ui = StockMarketUI(self)
        
        # 新增 CSV 匯出按鈕 (用於遊戲結束畫面)
        self.export_csv_button = Button(
            pygame.Rect(700, 550, 250, 40), # 放在右下方狀態面板區域
            "匯出 CSV 排行榜", 
            NORMAL_FONT, 
            (0, 150, 0), # 綠色
            WHITE, 
            self.export_leaderboard_to_csv
        )
        
    def current_player(self):
        # 修正 1: 檢查 self.players 是否為空，避免 IndexError
        if not self.players:
            return None
        # 確保索引不會越界，尤其是在有人破產後
        if self.current_player_index >= len(self.players):
             self.current_player_index = 0
             
        return self.players[self.current_player_index]

    def log(self, message):
        print(message) # 輸出到終端機
        self.log_messages.append(message)
        if len(self.log_messages) > 100: # 避免過長
            self.log_messages.pop(0)
            
    # 【房地產事件修正 2】：修改房地產事件檢查函式 (每 5 回合隨機變動)
    def check_real_estate_event(self):
        """檢查並執行房地產價格突然變動事件 (每 5 輪結束時隨機變動)"""
        
        # 檢查是否為 5 的倍數回合
        if self.round_count > 0 and self.round_count % 5 == 0:
            
            # === 事件執行：房地產市場隨機波動 (0.7 ~ 1.3 倍) ===
            price_change_factor = random.uniform(0.7, 1.3)
            # 將倍數限制在小數點後兩位顯示
            factor_display = f"{price_change_factor:.2f}" 
            
            self.log(f"\n===== 房地產市場巨變！第 {self.round_count} 輪觸發！=====")
            if price_change_factor > 1:
                self.log(f"【重磅新聞】所有土地價格上漲 {factor_display} 倍！")
            else:
                self.log(f"【重磅新聞】所有土地價格下跌 {factor_display} 倍！")
            
            for tile in board:
                if tile.type == "land":
                    # 直接修改 Tile 的價格 (會影響購買價和租金計算)
                    tile.price = int(tile.price * price_change_factor)
            
            # ====================================================

    # ====== 回合控制 ======
    # ====== 回合控制 ======
    def check_for_bankruptcy(self):
        """檢查是否有玩家破產，並結束遊戲 (改回：只要現金為負就破產)"""
        bankrupt_players = []
        for player in self.players:
            # === 修正後的破產條件：現金小於 0 即破產 ===
            if player.money < 0:
                bankrupt_players.append(player)
                
        if bankrupt_players:
            # 將破產的玩家從 active players 列表中移除 (避免 next_turn 錯誤)
            for p in bankrupt_players:
                if p in self.players:
                    self.players.remove(p)
                    # log 資訊顯示現金
                    self.log(f"\n{p.name} 現金為 {p.money:,.2f}，已破產。") 
            
            # 根據使用者需求：只要有玩家破產，遊戲就結束
            self.log("遊戲結束！有玩家破產，產生最終排行榜。")
            self.game_over = True
            
            # 寫入 Google Sheets (實際邏輯)
            if SHEETS_LOGGING_ENABLED:
                self._write_leaderboard_log() # <--- 替換原來的 pass
                
            return True
        
        # 破產檢查也包含只剩一位玩家的檢查 
        if not self.players:
            self.log("遊戲結束！所有玩家皆已破產。")
            self.game_over = True
            
            # 寫入 Google Sheets (實際邏輯)
            if SHEETS_LOGGING_ENABLED:
                self._write_leaderboard_log() # <--- 在所有玩家皆破產時也觸發

            return True
        
        return self.game_over
    
    def _write_leaderboard_log(self):
        """處理排行榜資料的準備和寫入 Google Sheets 的實際邏輯"""
        
        # 1. 排序邏輯：未破產在前，總資產高者在前
        ranked_players = sorted(
            self.all_players, 
            key=lambda p: (1 if p.money < 0 else 0, -p.get_total_asset())
        )
        
        # 2. 轉換為適合寫入表格的資料格式 (List of Dicts)
        # 配合 google_sheets_logger.py 中的 pandas.DataFrame 轉換
        final_leaderboard = []
        for rank, p in enumerate(ranked_players, 1):
            stock_value = p.get_total_asset() - p.money
            final_leaderboard.append({
                "排名": rank,
                "玩家": p.name,
                "個性": p.personality if p.personality else "人類",
                "現金": round(p.money, 2),
                "股票市值": round(stock_value, 2),
                "總資產": round(p.get_total_asset(), 2),
                "是否破產": '是' if p.money < 0 else '否'
            })
            
        # 3. 呼叫外部寫入函式 (傳入 log_messages 和 final_leaderboard)
        # 注意：使用 self.log_messages 傳遞完整的遊戲日誌
        if SHEETS_LOGGING_ENABLED:
            try:
                write_log_to_sheet(self.log_messages, final_leaderboard) 
                self.log("排行榜資料已成功寫入 Google Sheets。")
            except Exception as e:
                self.log(f"寫入 Google Sheets 失敗: {e}")

    def next_turn(self):
        self.buy_button.rect.x = -100 # 隱藏購買按鈕
        self.skip_button.rect.x = -100

        if self.check_for_bankruptcy():
            return

        if not self.players: # 如果所有人都破產了 (再次檢查以防萬一)
            self.game_over = True
            return
            
        # 確保在計算下一位玩家前，當前索引是有效的 (防止索引越界)
        if self.current_player_index >= len(self.players):
             self.current_player_index = 0
             
        # 【房地產事件修正 3】：回合計數和事件檢查
        is_last_player_of_round = (self.current_player_index == len(self.players) - 1)
        
        # 輪到下一位玩家
        self.current_player_index = (self.current_player_index + 1) % len(self.players)

        # 只有當最後一位玩家的回合結束時，才增加 round_count 並檢查事件
        if is_last_player_of_round:
            self.round_count += 1
            self.check_real_estate_event()
        # =======================================================
        
        player = self.current_player()
        self.dice_result = 0
        
        if player.skip_turn_count > 0:
            self.log(f"{player.name} 跳過回合（剩 {player.skip_turn_count} 回）")
            player.skip_turn_count -= 1
            self.next_turn() # 繼續到下一個玩家
            return

        if player.is_ai:
            self.state = "AI_TURN"
            self.ai_turn()
        else:
            self.state = "ROLL"
            self.log(f"請 {player.name} 擲骰子。")
            self.roll_button.rect.x = 650 # 顯示擲骰按鈕

    # 新增 CSV 匯出方法 (修正路徑以解決 Permission denied)
    def export_leaderboard_to_csv(self):
        """將最終排行榜匯出到 CSV 檔案"""
        # 排序邏輯與 draw_leaderboard 相同
        ranked_players = sorted(
            self.all_players, 
            key=lambda p: (1 if p.money < 0 else 0, -p.get_total_asset())
        )
        
        # 使用當前時間戳記作為檔名
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        
        # --- 修正區域：指定輸出到使用者桌面 ---
        try:
            # 嘗試找到並使用使用者桌面路徑
            # 注意: os 模組已在頂部導入
            desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')
            filename = os.path.join(desktop_path, f"game_leaderboard_{timestamp}.csv")
        except Exception:
            # 如果失敗，使用預設檔名（在程式執行目錄）
            filename = f"game_leaderboard_{timestamp}.csv"
        # --- 修正結束 ---
        
        try:
            # 使用 'utf-8-sig' 編碼，確保中文字元在 Excel 等軟體中正確顯示
            with open(filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
                fieldnames = ['排名', '玩家', '現金', '股票市值', '總資產', '是否破產']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

                writer.writeheader()

                for rank, p in enumerate(ranked_players, 1):
                    stock_value = p.get_total_asset() - p.money
                    writer.writerow({
                        '排名': rank,
                        '玩家': p.name,
                        '現金': round(p.money, 2),
                        '股票市值': round(stock_value, 2),
                        '總資產': round(p.get_total_asset(), 2),
                        '是否破產': '是' if p.money < 0 else '否'
                    })
            self.log(f"排行榜已匯出至 {filename}")
            return True
        except Exception as e:
            self.log(f"匯出 CSV 失敗: {e}")
            return False

    # ====== 動作處理 ======
    def roll_dice_action(self):
        player = self.current_player()
        if self.state != "ROLL":
            return
            
        self.roll_button.rect.x = -100 # 隱藏擲骰按鈕
        
        steps = roll_dice()
        self.dice_result = steps
        self.log(f"你擲到 {steps}")
        
        # === 修改點 1: 擲骰後先進入等待狀態，延遲 1.5 秒後才開始移動 ===
        self.state = "POST_ROLL_WAIT"
        # 使用 USEREVENT + 2 處理延遲
        pygame.time.set_timer(pygame.USEREVENT + 2, 800) # 1500ms (1.5s) 延遲

    def buy_land_action(self):
        player = self.current_player()
        tile = board[player.pos]
        
        if self.state == "BUY_LAND" and tile.type == "land" and tile.owner is None:
            if player.money >= tile.price:
                tile.owner = player
                # 土地顏色設為較淺的玩家顏色
                owner_color = player.color
                tile.color = (owner_color[0]//3 + 170, owner_color[1]//3 + 170, owner_color[2]//3 + 170)
                player.money -= tile.price
                player.money = round(player.money, 2)
                self.log(f"{player.name} 購買了 {tile.name}，花費 {tile.price:,.0f}")
                
            else:
                self.log(f"資金不足，無法購買 {tile.name}")
        
        # 結束當前行動
        self.next_turn()

    def skip_land_action(self):
        self.log(f"{self.current_player().name} 選擇不購買。")
        self.next_turn()
        
    def ai_turn(self):
        player = self.current_player()
        
        if player is None: # 確保 AI 玩家存在
            self.next_turn()
            return
            
        # 1. 擲骰
        steps = roll_dice()
        self.dice_result = steps
        self.log(f"{player.name} 擲到 {steps}")
        
        # 2. 移動 (AI直接移動，不顯示動畫)
        self.move_player_no_anim(steps)
        
        # 3. 處理格子
        self.handle_tile_ai(player)
        
        # 如果沒有進入特殊狀態（如股票市場），直接進入下一回合
        if self.state == "AI_TURN":
            self.next_turn()
        
    def move_player_no_anim(self, steps):
        """AI 直接移動，沒有動畫，減少遊戲時間"""
        player = self.current_player()
        
        player.pos += steps
        
        if player.pos >= len(board):
            player.pos %= len(board)
            player.money += 5000
            self.log(f"{player.name} 繞完一圈！獲得 5000 元！")

        self.handle_tile_pre_check(player)


    # ====== 格子處理 ======
    def handle_tile_pre_check(self, player):
        """檢查格子，並根據格子類型設定狀態"""
        tile = board[player.pos]
        self.log(f"{player.name} 到達 {tile.name} ({tile.type})")
        
        if self.check_for_bankruptcy():
            return
            
        if tile.type == "land":
            if tile.owner is None:
                if not player.is_ai and player.money >= tile.price:
                    self.state = "BUY_LAND"
                    self.log(f"{tile.name} 價格 {tile.price:,.0f}，要買嗎？")
                    self.buy_button.rect.x = 810 # 顯示購買按鈕
                    self.skip_button.rect.x = 900
                elif player.is_ai:
                    self.handle_tile_ai_land(player, tile)
                else:
                    self.handle_tile_event(player) # 沒錢買，跳過
            elif tile.owner != player:
                self.handle_tile_land_rent(player, tile)
            else:
                # 自己的地
                self.handle_tile_event(player)
                
        elif tile.type == "jail":
            player.skip_turn_count = 2
            self.log(f"{player.name} 被關進監獄（跳過 2 回合）")
            # 監獄不觸發隨機事件，直接結束回合
            if not player.is_ai:
                self.next_turn()

        elif tile.type == "hospital":
            player.skip_turn_count = 1
            self.log(f"{player.name} 進入醫院（跳過 1 回合）")
            # 醫院不觸發隨機事件，直接結束回合
            if not player.is_ai:
                self.next_turn()

        elif tile.type == "stock":
            if not player.is_ai:
                self.state = "STOCK_MARKET"
                self.stock_market_ui.reset()
            else:
                self.handle_tile_ai(player)
        
        elif tile.type == "start":
            self.handle_tile_event(player)
        else: # 確保任何情況下非 AI 玩家都能進入下一回合
             if not player.is_ai and self.state != "STOCK_MARKET":
                self.next_turn()


    def handle_tile_land_rent(self, player, tile):
        """處理土地繳納過路費"""
        # 租金計算依然根據 tile.price，因此事件觸發後會自動變動
        rent = math.ceil((tile.price // 2) * 1.1) 
        
        # 現金不足支付租金，直接扣款，並檢查是否破產
        player.money -= rent
        tile.owner.money += rent
        self.log(f"{player.name} 支付過路費 {rent:,.0f} 給 {tile.owner.name}")
        
        player.money = round(player.money, 2)
        tile.owner.money = round(tile.owner.money, 2)
            
        # 破產檢查：只要現金小於 0，遊戲就結束
        if self.check_for_bankruptcy(): 
            return
            
        self.handle_tile_event(player)
        
    def handle_tile_event(self, player):
        """處理完格子事件（非購買/股票）後，執行隨機事件並結束回合"""
        ev = random_event(player)
        self.log(f"{player.name} 遇到隨機事件：{ev['desc']}，金錢變動 {ev['money']:,.0f}")
        
        if self.check_for_bankruptcy():
            return
            
        if not player.is_ai and self.state != "STOCK_MARKET":
            self.next_turn()

    def handle_tile_ai(self, player):
        """處理 AI 玩家的格子行動 (非土地)"""
        tile = board[player.pos]
        
        if tile.type == "stock":
            log_actions = ai_stock_action(player)
            for action in log_actions:
                self.log(f"{action}")
        
        self.handle_tile_event(player)

    def handle_tile_ai_land(self, player, tile):
        """處理 AI 玩家的購地行動"""
        # AI 購地決策會使用最新的 tile.price
        if tile.owner is None:
            if ai_decision_buy_land(player, tile):
                tile.owner = player
                owner_color = player.color
                tile.color = (owner_color[0]//3 + 170, owner_color[1]//3 + 170, owner_color[2]//3 + 170)
                player.money -= tile.price
                player.money = round(player.money, 2)
                self.log(f"{player.name}（{player.personality}）購買了 {tile.name}，花費 {tile.price:,.0f}")
                
                # 購地後檢查是否破產
                if self.check_for_bankruptcy():
                    return
            else:
                self.log(f"{player.name}（{player.personality}）放棄購買 {tile.name}")
        
        self.handle_tile_event(player)


    # ====== 繪製主畫面 ======
    def draw_screen(self):
        SCREEN.fill(WHITE)
        draw_board(SCREEN)
        # current_player() 現在可能返回 None，但 draw_status 不會因此崩潰
        draw_players(SCREEN, self.players) 
        draw_status(SCREEN, self.current_player(), self.players, self.dice_result, self.log_messages)
        
        if self.state == "ROLL":
            self.roll_button.draw(SCREEN)
        elif self.state == "BUY_LAND":
            self.buy_button.draw(SCREEN)
            self.skip_button.draw(SCREEN)
        elif self.state == "STOCK_MARKET":
            self.stock_market_ui.draw(SCREEN)
        # POST_ROLL_WAIT 狀態不繪製任何按鈕，保持顯示骰子結果
        
        # 遊戲結束時才繪製排行榜
        if self.game_over:
            self.draw_leaderboard(SCREEN)
            self.export_csv_button.draw(SCREEN) # 繪製 CSV 匯出按鈕


        pygame.display.flip()
        
    def draw_leaderboard(self, surface):
        """繪製遊戲結束排行榜 (破產者排最後)"""
        
        # 修正後的排序：
        # 排序鍵使用 tuple: (破產狀態, -總資產)
        # 破產狀態 (現金 < 0) 設為 1，未破產 (現金 >= 0) 設為 0。
        # 這樣升序排列時，未破產者 (0) 會排在前面，破產者 (1) 會排在最後。
        # -總資產 (Total Asset) 用負號實現降序排列。
        ranked_players = sorted(
            self.all_players, 
            key=lambda p: (1 if p.money < 0 else 0, -p.get_total_asset())
        )
        
        # 繪製半透明背景 (圓角)
        s = pygame.Surface((700, 400), pygame.SRCALPHA)
        s.fill((0, 0, 0, 200)) # 黑色半透明
        
        # 繪製一個圓角矩形在 s 上
        pygame.draw.rect(s, (0, 0, 0, 200), s.get_rect(), border_radius=15)
        surface.blit(s, (150, 100))
        
        # 標題
        title_surf = TITLE_FONT.render("遊戲排行榜 (最終資產)", True, YELLOW)
        surface.blit(title_surf, (SCREEN_WIDTH//2 - title_surf.get_width()//2, 120))

        headers = ["排名", "玩家", "現金", "股票市值", "總資產"]
        col_widths = [100, 150, 150, 150, 150]
        x_start = 180
        y_pos = 180
        
        # 繪製表頭
        x = x_start
        for i, header in enumerate(headers):
            header_surf = STOCK_FONT.render(header, True, WHITE)
            surface.blit(header_surf, (x, y_pos))
            x += col_widths[i]
        
        # 繪製分隔線
        pygame.draw.line(surface, WHITE, (x_start, y_pos + 30), (x_start + sum(col_widths), y_pos + 30), 1)

        y_pos += 40
        for rank, p in enumerate(ranked_players, 1):
            x = x_start
            
            # 計算股票市值
            stock_value = p.get_total_asset() - p.money
            
            data = [
                str(rank), 
                p.name, 
                f"{p.money:,.0f}", 
                f"{stock_value:,.0f}", 
                f"{p.get_total_asset():,.0f}" # <--- TypeError 修正: 加上 () 呼叫方法
            ]
            
            # 突出顯示第一名，並用紅色標註破產玩家
            text_color = RED if p.money < 0 else YELLOW if rank == 1 else WHITE
            
            for i, text in enumerate(data):
                data_surf = STOCK_FONT.render(text, True, text_color)
                surface.blit(data_surf, (x, y_pos))
                x += col_widths[i]
            
            y_pos += 30
            
        # 退出提示文字的位置調整，避開 CSV 按鈕
        exit_surf = NORMAL_FONT.render("遊戲結束。請按任意鍵退出。", True, WHITE)
        surface.blit(exit_surf, (SCREEN_WIDTH//2 - exit_surf.get_width()//2, 550))


# ====== 股票市場 UI 介面 (修正為以股為單位) ======
class StockMarketUI:
    def __init__(self, game_state):
        self.gs = game_state
        self.rect = pygame.Rect(50, 50, 900, 500)
        self.title_font = pygame.font.Font(None, 40)
        self.normal_font = NORMAL_FONT
        self.stock_font = STOCK_FONT
        self.active_stock = None
        self.mode = "SELECT" # SELECT, BUY, SELL
        self.input_shares = 0 # 買賣股數
        
        # 按鈕 (使用圓角)
        self.buy_button = Button(pygame.Rect(self.rect.x + 10, self.rect.y + 450, 100, 40), "買入", NORMAL_FONT, BLUE, WHITE, lambda: self.set_mode("BUY"))
        self.sell_button = Button(pygame.Rect(self.rect.x + 120, self.rect.y + 450, 100, 40), "賣出", NORMAL_FONT, RED, WHITE, lambda: self.set_mode("SELL"))
        self.exit_button = Button(pygame.Rect(self.rect.x + 800, self.rect.y + 450, 80, 40), "離開", NORMAL_FONT, GRAY, BLACK, self.exit_market)
        
        self.confirm_button = Button(pygame.Rect(self.rect.x + 380, self.rect.y + 400, 120, 40), "確認交易", NORMAL_FONT, GREEN, WHITE, self.confirm_trade)
        
        # 數字鍵盤
        self.number_pad = NumberPad(self.rect.x + 650, self.rect.y + 300, 155, 205, self)
        
    def reset(self):
        # 更新股價並加入波動
        update_real_stock_prices()
        for s in STOCK_LIST:
            stock_prices[s] = round(stock_prices[s] * random.uniform(0.95, 1.05), 2)
            
        self.active_stock = None
        self.mode = "SELECT"
        self.input_shares = 0
        self.gs.log("股價已更新，進入股票市場。")

    def set_mode(self, mode):
        if self.active_stock is not None:
            self.mode = mode
            self.input_shares = 0
            
    def exit_market(self):
        self.gs.log("退出股票市場。")
        self.gs.next_turn()
        
    def select_stock(self, stock_id):
        self.active_stock = stock_id
        self.mode = "SELECT"
        self.input_shares = 0
        
    def add_digit(self, digit):
        if self.mode in ["BUY", "SELL"]:
            # 限制最多輸入 9999 股 (4 位數)
            if self.input_shares * 10 + digit <= 9999:
                self.input_shares = self.input_shares * 10 + digit
            else:
                 self.gs.log("股數輸入不可超過 9999 股。")

    def clear_input(self):
        self.input_shares = 0

    def confirm_trade(self):
        if self.active_stock is None or self.mode not in ["BUY", "SELL"] or self.input_shares <= 0:
            self.gs.log("請選擇股票、買賣模式並輸入股數。")
            return
            
        player = self.gs.current_player()
        if player is None: # 交易前再次確認玩家存在
            self.gs.log("玩家已破產，無法交易。")
            self.exit_market()
            return
            
        price = stock_prices[self.active_stock]
        holding = player.stocks.get(self.active_stock, {"shares": 0, "avg_price": 0})
        shares_to_trade = self.input_shares
        
        if self.mode == "BUY":
            cost = shares_to_trade * price
            if cost > player.money:
                self.gs.log("資金不足，無法購買")
            else:
                player.money -= cost
                player.money = round(player.money, 2)
                prev_shares = holding["shares"]
                total_shares = prev_shares + shares_to_trade
                avg_price = (holding["avg_price"] * prev_shares + cost) / total_shares if total_shares > 0 else 0
                player.stocks[self.active_stock] = {"shares": total_shares, "avg_price": avg_price}
                self.gs.log(f"成功買入 {self.input_shares} 股 {self.active_stock}，花費 {cost:,.2f}")
                
        elif self.mode == "SELL":
            shares_owned = holding["shares"]
            if shares_to_trade > shares_owned:
                self.gs.log("超過持有股數，無法賣出")
            else:
                # 檢查賣出後是否還有股票
                player.stocks[self.active_stock]["shares"] -= shares_to_trade
                income = shares_to_trade * price
                player.money += income
                player.money = round(player.money, 2)
                if player.stocks[self.active_stock]["shares"] == 0:
                    del player.stocks[self.active_stock] # 清除空持股
                self.gs.log(f"賣出 {self.input_shares} 股 {self.active_stock}，收入 {income:,.2f}")
        
        # 交易完成後，檢查是否破產 (現金 < 0)
        if self.gs.check_for_bankruptcy(): return
        
        self.input_shares = 0 # 交易完成清空
        self.mode = "SELECT"


    def handle_event(self, event):
        if self.gs.state != "STOCK_MARKET":
            return
            
        # 處理虛擬數字鍵盤 (優先處理)
        if self.number_pad.handle_event(event):
            return
            
        # 處理買賣、確認與離開按鈕
        if self.buy_button.handle_event(event): return
        if self.sell_button.handle_event(event): return
        if self.confirm_button.handle_event(event): return
        if self.exit_button.handle_event(event): return


        # 處理選股按鈕 (鼠標點擊選股)
        for i, stock in enumerate(STOCK_LIST):
            rect = pygame.Rect(self.rect.x + 10, self.rect.y + 70 + i * 40, 500, 30) # 點擊範圍
            if rect.collidepoint(pygame.mouse.get_pos()):
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.select_stock(stock)
                    return
        
        # 處理鍵盤輸入 (方便測試)
        if self.active_stock and event.type == pygame.KEYDOWN:
            if event.key == pygame.K_b:
                self.set_mode("BUY")
            elif event.key == pygame.K_s:
                self.set_mode("SELL")
            elif event.key == pygame.K_q or event.key == pygame.K_ESCAPE:
                self.exit_market()
            elif event.key == pygame.K_RETURN or event.key == pygame.K_e:
                self.confirm_trade()
            elif event.key == pygame.K_BACKSPACE:
                self.input_shares = self.input_shares // 10 if self.input_shares > 0 else 0
            
            # 數字鍵盤輸入
            elif (event.key >= pygame.K_KP0 and event.key <= pygame.K_KP9) or (event.key >= pygame.K_0 and event.key <= pygame.K_9):
                num = -1
                if event.key >= pygame.K_KP0 and event.key <= pygame.K_KP9:
                    num = event.key - pygame.K_KP0
                elif event.key >= pygame.K_0 and event.key <= pygame.K_9:
                    num = event.key - pygame.K_0
                    
                if num != -1:
                    self.add_digit(num)


    def draw(self, surface):
        # 繪製股票市場背景 (圓角)
        shadow_rect = self.rect.move(5, 5)
        pygame.draw.rect(surface, DARK_GRAY, shadow_rect, border_radius=15) # 陰影
        pygame.draw.rect(surface, BLACK, self.rect, border_radius=15) # 主背景
        pygame.draw.rect(surface, WHITE, self.rect, 2, border_radius=15)
        
        title_surf = self.title_font.render("STOCK MARKET", True, YELLOW)
        surface.blit(title_surf, (self.rect.x + 10, self.rect.y + 10))
        
        player = self.gs.current_player()
        if player:
            cash_surf = self.stock_font.render(f"現金: ${player.money:,.2f}", True, RED if player.money < 0 else WHITE)
            surface.blit(cash_surf, (self.rect.x + 300, self.rect.y + 15))
        
        # 繪製股票表格標題
        headers = ["股票", "現價", "持有股數", "平均買入價", "總市值"]
        x_start = self.rect.x + 10
        y_start = self.rect.y + 50
        col_widths = [120, 100, 100, 120, 150]
        
        x_pos = x_start
        for i, header in enumerate(headers):
            header_surf = self.normal_font.render(header, True, WHITE)
            surface.blit(header_surf, (x_pos, y_start))
            x_pos += col_widths[i]

        # 繪製股票數據
        y_pos = y_start + 30
        for i, stock in enumerate(STOCK_LIST):
            price = stock_prices[stock]
            # 即使 player 是 None，仍然可以安全地從 player.stocks 獲取資訊（此時 holding 為預設值）
            holding = player.stocks.get(stock, {"shares": 0, "avg_price": 0}) if player else {"shares": 0, "avg_price": 0}
            shares = holding['shares']
            total_value = holding['shares'] * price
            
            data = [stock, f"{price:.2f}", str(shares), f"{holding['avg_price']:.2f}", f"{total_value:,.2f}"]
            
            # 突出顯示選中的股票
            rect_row = pygame.Rect(self.rect.x + 10, y_pos - 5, self.rect.width - 20, 30)
            if stock == self.active_stock:
                pygame.draw.rect(surface, (50, 50, 50), rect_row, border_radius=5)
            
            x_pos = x_start
            for j, text in enumerate(data):
                data_surf = self.normal_font.render(text, True, WHITE)
                surface.blit(data_surf, (x_pos, y_pos))
                x_pos += col_widths[j]
            
            y_pos += 40

        # 交易區
        self.buy_button.draw(surface)
        self.sell_button.draw(surface)
        self.exit_button.draw(surface)
        
        # 顯示操作指示
        action_text = "買入" if self.mode == "BUY" else "賣出" if self.mode == "SELL" else "請選擇股票與操作"
        info_mode = self.stock_font.render(f"當前操作: {action_text}", True, WHITE)
        surface.blit(info_mode, (self.rect.x + 10, self.rect.y + 350))
        
        if self.active_stock:
            stock_info = f"交易 {self.active_stock}：現價 {stock_prices[self.active_stock]:,.2f}"
            info_surf = self.stock_font.render(stock_info, True, YELLOW)
            surface.blit(info_surf, (self.rect.x + 10, self.rect.y + 300))
            
            # 繪製輸入顯示 (圓角)
            input_rect = pygame.Rect(self.rect.x + 10, self.rect.y + 400, 160, 40)
            pygame.draw.rect(surface, WHITE, input_rect, border_radius=5)
            pygame.draw.rect(surface, YELLOW if self.input_shares else BLACK, input_rect, 2, border_radius=5)
            
            input_display = f"{self.input_shares} 股" if self.input_shares > 0 else "點擊右側鍵盤輸入..."
            input_surf = self.normal_font.render(input_display, True, BLACK)
            surface.blit(input_surf, (input_rect.x + 5, input_rect.y + 10))
            
            self.confirm_button.draw(surface)
            
        # 繪製虛擬鍵盤
        self.number_pad.draw(surface)


# ====== 遊戲主迴圈 ======
# 儲存初始的玩家列表，用於排行榜
# 已經在 GameState.__init__ 中處理：self.all_players = self.players[:]
game_state = GameState()
clock = pygame.time.Clock()
running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        
        if not game_state.game_over:
            # 處理按鈕事件
            if game_state.state == "ROLL":
                game_state.roll_button.handle_event(event)
            elif game_state.state == "BUY_LAND":
                game_state.buy_button.handle_event(event)
                game_state.skip_button.handle_event(event)
            elif game_state.state == "STOCK_MARKET":
                game_state.stock_market_ui.handle_event(event)
                
            # 處理擲骰後的延遲 (USEREVENT + 2)
            if event.type == pygame.USEREVENT + 2 and game_state.state == "POST_ROLL_WAIT":
                # 停止延遲計時器
                pygame.time.set_timer(pygame.USEREVENT + 2, 0)
                
                player = game_state.current_player()
                if player is None: 
                    # 如果玩家在等待期間破產
                    game_state.next_turn()
                    continue

                game_state.state = "MOVING"
                # 開始移動計時器 (250ms/步)
                pygame.time.set_timer(pygame.USEREVENT + 1, 250)
                
            # 處理玩家移動動畫
            if event.type == pygame.USEREVENT + 1 and game_state.state == "MOVING":
                player = game_state.current_player()
                if player is None: # 如果在移動中玩家破產被移除
                    pygame.time.set_timer(pygame.USEREVENT + 1, 0) # 停止計時器
                    game_state.next_turn()
                    continue

                # 每 250ms 移動一步
                if game_state.dice_result > 0:
                    player.pos = (player.pos + 1) % len(board)
                    game_state.dice_result -= 1
                    
                    # 只有在移動過程中經過起點才發錢
                    if player.pos == 0 and game_state.dice_result != 0:
                        player.money += 10000
                        game_state.log(f"{player.name} 繞完一圈！獲得 10000 元！")
                
                # 移動結束後
                if game_state.dice_result == 0:
                    pygame.time.set_timer(pygame.USEREVENT + 1, 0) # 停止計時器
                    game_state.handle_tile_pre_check(player)
            
        else:
            # 遊戲結束時處理 CSV 匯出按鈕事件
            game_state.export_csv_button.handle_event(event)
            
            # 遊戲結束時，按任意鍵退出
            if event.type == pygame.KEYDOWN:
                running = False


    if running:
        game_state.draw_screen()

    clock.tick(60) # 60 FPS

pygame.quit()
sys.exit()