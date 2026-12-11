"""
A股量化交易系统 v4.0 - 最终专业版
VS Code暗黑主题 | 四象限布局 | 3段式图表 | 智能选股/择时/风控 | 数据持久化
"""
import sys, os, json, time, csv, zlib
import numpy as np
import pandas as pd
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

if getattr(sys, 'frozen', False):
    base_path = os.path.dirname(sys.executable)
    qt_plugin_path = os.path.join(base_path, 'lib', 'PyQt5', 'plugins')
    if os.path.exists(qt_plugin_path):
        os.environ['QT_PLUGIN_PATH'] = qt_plugin_path
else:
    base_path = os.path.dirname(os.path.abspath(__file__))

import matplotlib
matplotlib.use('Qt5Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import matplotlib.dates as mdates
import matplotlib.dates as mdates
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
import mplfinance as mpf

from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QGroupBox, QLabel, QPushButton, QComboBox, QTableWidget, QTableWidgetItem, QHeaderView,
                             QProgressBar, QDoubleSpinBox, QSpinBox, QDateEdit, QSplitter, QMessageBox, QSizePolicy, QFrame,
                             QGridLayout, QTextEdit, QScrollArea, QStackedWidget, QDialog, QAbstractItemView)
# 【新增/补全】PyQt5 核心组件导入（修复 QThread 和 pyqtSignal 报错）
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QDate, QTimer
from PyQt5.QtGui import QFont, QColor, QCursor
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

# ==================== 数据持久化管理器 ====================
class ConfigManager:
    """管理4类持久化数据：环境参数、账户、交易历史、股票池"""
    DIR = os.path.join(base_path, 'quant_data')
    ENV_F = os.path.join(DIR, '0_env_params.json')
    ACC_F = os.path.join(DIR, '1_account_data.json')
    HIS_F = os.path.join(DIR, '2_trade_history.csv')
    POOL_F = os.path.join(DIR, '3_stock_pool.json')
    STOCK_DIR = os.path.join(DIR, 'stocks')

    @classmethod
    def init_all(cls):
        os.makedirs(cls.DIR, exist_ok=True)
        os.makedirs(cls.STOCK_DIR, exist_ok=True)
        if not os.path.exists(cls.ENV_F):
            cls._w_json(cls.ENV_F, {'tp': 0.10, 'sl': 0.05, 'capital': 1000000,
                'start': '2024-01-01', 'end': '2025-06-30'})
        if not os.path.exists(cls.ACC_F):
            cls._w_json(cls.ACC_F, {'balance': 1000000, 'positions': {}, 'total': 1000000})
        if not os.path.exists(cls.HIS_F):
            with open(cls.HIS_F, 'w', newline='', encoding='utf-8') as f:
                csv.writer(f).writerow(['日期','操作','代码','名称','价格','数量','金额','盈亏','备注'])

    @classmethod
    def _r_json(cls, p, d=None):
        try:
            with open(p, 'r', encoding='utf-8') as f: return json.load(f)
        except: return d or {}
    @classmethod
    def _w_json(cls, p, d):
        with open(p, 'w', encoding='utf-8') as f: json.dump(d, f, ensure_ascii=False, indent=2)
    @classmethod
    def load_env(cls): return cls._r_json(cls.ENV_F, {'tp':0.1,'sl':0.05,'capital':1000000,'start':'2024-01-01','end':'2025-06-30'})
    @classmethod
    def save_env(cls, d): cls._w_json(cls.ENV_F, d)
    @classmethod
    def load_acc(cls): return cls._r_json(cls.ACC_F, {'balance':1000000,'positions':{},'total':1000000})
    @classmethod
    def save_acc(cls, d): cls._w_json(cls.ACC_F, d)
    @classmethod
    def load_pool(cls): return cls._r_json(cls.POOL_F, {})
    @classmethod
    def save_pool(cls, d): cls._w_json(cls.POOL_F, d)
    @classmethod
    def append_trade(cls, row):
        with open(cls.HIS_F, 'a', newline='', encoding='utf-8') as f:
            csv.writer(f).writerow(row)

ConfigManager.init_all()

# ==================== VS Code 暗黑主题 QSS ====================
DARK_QSS = """
* { font-family: 'Consolas','Microsoft YaHei','Segoe UI'; }
QMainWindow, QWidget { background: #1e1e1e; color: #d4d4d4; }
QGroupBox { border: 1px solid #3c3c3c; border-radius: 6px; margin-top: 12px;
    padding: 16px 8px 8px 8px; font-weight: bold; color: #569cd6; font-size: 13px; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; }
QPushButton { background: #0e639c; border: none; padding: 7px 14px; border-radius: 4px;
    color: #fff; font-weight: bold; font-size: 12px; min-height: 18px; }
QPushButton:hover { background: #1177bb; }
QPushButton:pressed { background: #0d5689; }
QPushButton:disabled { background: #3c3c3c; color: #666; }
QPushButton#btn_buy { background: #c62828; }
QPushButton#btn_buy:hover { background: #e53935; }
QPushButton#btn_sell { background: #2e7d32; }
QPushButton#btn_sell:hover { background: #43a047; }
QPushButton#btn_fetch { background: #00695c; }
QPushButton#btn_fetch:hover { background: #00897b; }
QComboBox, QDateEdit, QDoubleSpinBox, QSpinBox {
    background: #3c3c3c; border: 1px solid #555; padding: 5px 8px;
    border-radius: 4px; color: #d4d4d4; min-height: 18px; font-size: 12px; }
QComboBox::drop-down { border: none; width: 20px; }
QComboBox QAbstractItemView { background: #252526; color: #d4d4d4;
    selection-background-color: #094771; border: 1px solid #555; }
QTableWidget { background: #252526; gridline-color: #3c3c3c; border: 1px solid #3c3c3c;
    color: #d4d4d4; font-size: 11px; selection-background-color: #264f78; }
QHeaderView::section { background: #333; color: #9cdcfe; padding: 4px;
    border: none; border-right: 1px solid #3c3c3c; font-weight: bold; font-size: 11px; }
QProgressBar { border: 1px solid #3c3c3c; border-radius: 4px; text-align: center;
    background: #3c3c3c; color: #fff; min-height: 16px; font-size: 11px; }
QProgressBar::chunk { background: #0e639c; border-radius: 3px; }
QLabel { color: #d4d4d4; font-size: 12px; }
QLabel#info_bar { background: #252526; padding: 8px 12px; border-radius: 4px;
    font-size: 13px; color: #9cdcfe; font-weight: bold; border: 1px solid #3c3c3c; }
QLabel#lbl_title { color: #569cd6; font-size: 14px; font-weight: bold; }
QLabel#lbl_value { color: #dcdcaa; font-size: 13px; font-weight: bold; }
QLabel#lbl_profit_pos { color: #f44747; font-size: 13px; font-weight: bold; }
QLabel#lbl_profit_neg { color: #6a9955; font-size: 13px; font-weight: bold; }
QStatusBar { background: #007acc; color: #fff; font-weight: bold; font-size: 12px; }
QTextEdit { background: #1e1e1e; border: 1px solid #3c3c3c; color: #ce9178;
    font-family: 'Consolas'; font-size: 11px; border-radius: 4px; }
QSplitter::handle { background: #3c3c3c; }
QSplitter::handle:horizontal { width: 3px; }
QSplitter::handle:vertical { height: 3px; }
QScrollArea { border: none; background: transparent; }
QFrame#line_sep { background: #3c3c3c; max-height: 1px; }
"""

# ==================== 兜底股票池 (100只精选A股) ====================
# 当网络断开或akshare爬虫彻底失败时，使用此池生成模拟数据，保证系统全流程可运行
STOCK_POOL_FALLBACK = {
    '600519.SH':'贵州茅台','601318.SH':'中国平安','600036.SH':'招商银行','000858.SZ':'五粮液',
    '000333.SZ':'美的集团','600276.SH':'恒瑞医药','601166.SH':'兴业银行','000651.SZ':'格力电器',
    '600900.SH':'长江电力','601398.SH':'工商银行','600030.SH':'中信证券','000002.SZ':'万科A',
    '601888.SH':'中国中免','600887.SH':'伊利股份','000568.SZ':'泸州老窖','002415.SZ':'海康威视',
    '601012.SH':'隆基绿能','300750.SZ':'宁德时代','002594.SZ':'比亚迪','600809.SH':'山西汾酒',
    '601899.SH':'紫金矿业','000001.SZ':'平安银行','002304.SZ':'洋河股份','603259.SH':'药明康德',
    '600585.SH':'海螺水泥','601668.SH':'中国建筑','600031.SH':'三一重工','002352.SZ':'顺丰控股',
    '601288.SH':'农业银行','600000.SH':'浦发银行','601601.SH':'中国太保','000725.SZ':'京东方A',
    '002230.SZ':'科大讯飞','000063.SZ':'中兴通讯','601225.SH':'陕西煤业','600050.SH':'中国联通',
    '601919.SH':'中远海控','600570.SH':'恒生电子','002027.SZ':'分众传媒','000661.SZ':'长春高新',
    '300059.SZ':'东方财富','600048.SH':'保利发展','002142.SZ':'宁波银行','000538.SZ':'云南白药',
    '603288.SH':'海天味业','601138.SH':'工业富联','002475.SZ':'立讯精密','300760.SZ':'迈瑞医疗',
    '600436.SH':'片仔癀','002714.SZ':'牧原股份','300122.SZ':'智飞生物','601688.SH':'华泰证券',
    '600016.SH':'民生银行','601328.SH':'交通银行','601818.SH':'光大银行','000100.SZ':'TCL科技',
    '601766.SH':'中国中车','600690.SH':'海尔智家','002049.SZ':'紫光国微','000876.SZ':'新希望',
    '601211.SH':'国泰君安','600346.SH':'恒力石化','600104.SH':'上汽集团','002271.SZ':'东方雨虹',
    '000776.SZ':'广发证券','601628.SH':'中国人寿','600703.SH':'三安光电','002032.SZ':'苏泊尔',
    '000625.SZ':'长安汽车','601100.SH':'恒立液压','600406.SH':'国电南瑞','300015.SZ':'爱尔眼科',
    '300033.SZ':'同花顺','002607.SZ':'中公教育','600763.SH':'通策医疗','300124.SZ':'汇川技术',
    '603501.SH':'韦尔股份','688981.SH':'中芯国际','688012.SH':'中微公司','688036.SH':'传音控股',
    '300408.SZ':'三环集团','002460.SZ':'赣锋锂业','300450.SZ':'先导智能','300142.SZ':'沃森生物',
    '002466.SZ':'天齐锂业','300413.SZ':'芒果超媒','688111.SH':'金山办公','688185.SH':'康希诺',
    '300782.SZ':'卓胜微','300661.SZ':'圣邦股份','688396.SH':'华润微','002371.SZ':'北方华创',
    '002050.SZ':'三花智控','601633.SH':'长城汽车','600745.SH':'闻泰科技','002241.SZ':'歌尔股份',
    '000066.SZ':'中国长城','000977.SZ':'浪潮信息','002236.SZ':'大华股份','000938.SZ':'紫光股份'
}

# ==================== 数据获取模块 (保守保留原版核心) ====================
class DataFetcher:
    @staticmethod
    def load_csv(ts_code):
        fp = os.path.join(ConfigManager.STOCK_DIR, f'{ts_code}.csv')
        if not os.path.exists(fp): return None
        try: df = pd.read_csv(fp, encoding='utf-8')
        except UnicodeDecodeError: df = pd.read_csv(fp, encoding='gbk')
        df = df.rename(columns={'股票代码':'ts_code','交易日期':'trade_date',
            '开盘价':'open','最高价':'high','最低价':'low','收盘价':'close'})
        df['trade_date'] = pd.to_datetime(df['trade_date'], errors='coerce')
        df = df.dropna(subset=['trade_date']).sort_values('trade_date').reset_index(drop=True)
        if 'vol' not in df.columns: df['vol'] = 0
        return df

    @staticmethod
    def generate_mock_data(ts_code, start_date='2024-01-01', end_date='2025-06-30'):
        dates = pd.bdate_range(start=start_date, end=end_date)
        n = len(dates)
        if n == 0: return pd.DataFrame()
        # 用稳定哈希代替内置 hash()：内置 hash 受 PYTHONHASHSEED 影响，
        # 同一只股票每次启动会生成不同模拟数据，不利于复现和截图对比。
        np.random.seed(zlib.crc32(ts_code.encode('utf-8')))
        bp = np.random.uniform(10, 50)
        mu, sigma = 0.0003, 0.02
        ret = np.random.normal(mu, sigma, n)
        close = bp * np.exp(np.cumsum(ret))
        high = close * (1 + np.random.uniform(0.005, 0.03, n))
        low = close * (1 - np.random.uniform(0.005, 0.03, n))
        opn = low + (high - low) * np.random.uniform(0.3, 0.7, n)
        vol = np.random.randint(100000, 1000000, n) * (1 + np.abs(ret) * 5)
        df = pd.DataFrame({'trade_date': dates.strftime('%Y-%m-%d'),
            'open': np.round(opn,2), 'high': np.round(high,2),
            'low': np.round(low,2), 'close': np.round(close,2), 'vol': np.round(vol,0)})
        fp = os.path.join(ConfigManager.STOCK_DIR, f'{ts_code}.csv')
        df.to_csv(fp, index=False)
        return df

    @staticmethod
    def get_stock_pool(limit=100):
        """获取股票池：本地缓存 -> 网络爬取(重试3次+递增延时) -> 100只备用池"""
        # 1. 优先读本地缓存
        cached = ConfigManager.load_pool()
        if len(cached) >= limit:
            print(f"✅ 从本地缓存加载 {len(cached)} 只股票")
            return dict(list(cached.items())[:limit])
        
        # 2. 网络爬取 (带重试和递增延时)
        import random
        max_retries = 3
        for attempt in range(max_retries):
            try:
                wait_time = random.uniform(1.5, 3.0) * (attempt + 1)
                print(f"⏳ 第{attempt+1}次尝试获取股票列表，等待 {wait_time:.1f}s...")
                time.sleep(wait_time)
                
                import akshare as ak
                df = ak.stock_zh_a_spot_em()
                codes = df['代码'].head(limit).tolist()
                pool = {}
                for code in codes:
                    tc = f"{code}.SZ" if code.startswith(('0','3')) else f"{code}.SH"
                    nm = df[df['代码']==code]['名称'].values[0]
                    pool[tc] = nm
                
                ConfigManager.save_pool(pool)
                print(f"✅ 成功获取并缓存 {len(pool)} 只股票")
                return pool
            except Exception as e:
                print(f"⚠️ 第{attempt+1}次获取股票池失败: {e}")
        
        # 3. 彻底失败，降级使用100只备用股票池
        print("❌ 网络获取彻底失败，降级使用 100 只本地备用股票池！")
        return dict(list(STOCK_POOL_FALLBACK.items())[:limit])

    @classmethod
    def fetch_real_data(cls, ts_code, start_date, end_date):
        """爬取单只股票真实数据 (带2次重试+防封延时，失败返回None交由外层降级)"""
        csv_path = os.path.join(ConfigManager.STOCK_DIR, f'{ts_code}.csv')
        
        # 缓存机制：已存在且非空则直接读取
        if os.path.exists(csv_path) and os.path.getsize(csv_path) > 200:
            try:
                df = pd.read_csv(csv_path)
                df['trade_date'] = pd.to_datetime(df['trade_date'])
                return df
            except: pass
        
        # 网络爬取 (重试2次)
        max_retries = 2
        for attempt in range(max_retries):
            try:
                if attempt > 0:
                    time.sleep(1.5 * attempt)  # 重试递增延时
                    
                import akshare as ak
                symbol = ts_code.split('.')[0]
                df = ak.stock_zh_a_hist(symbol=symbol, period="daily",
                    start_date=start_date.replace('-',''), end_date=end_date.replace('-',''), adjust="qfq")
                
                if df is None or df.empty: return None
                    
                df = df.rename(columns={"日期":"trade_date","开盘":"open","收盘":"close",
                    "最高":"high","最低":"low","成交量":"vol"})
                df['ts_code'] = ts_code
                df = df[['trade_date','open','high','low','close','vol','ts_code']]
                df.to_csv(csv_path, index=False)
                
                time.sleep(0.4)  # ⚠️ 关键防封延时
                return df
            except Exception as e:
                print(f"⚠️ {ts_code} 第{attempt+1}次爬取失败: {e}")
                
        return None  # 返回None，外层FetchThread会自动调用generate_mock_data降级

    @classmethod
    def get_data(cls, ts_code, sd='2024-01-01', ed='2025-06-30'):
        df = cls.load_csv(ts_code)
        if df is None or df.empty:
            df = cls.generate_mock_data(ts_code, sd, ed)
        return df


class FetchThread(QThread):
    progress_sig = pyqtSignal(int, str)
    pool_sig = pyqtSignal(dict)  # 【新增】股票池就绪信号，用于通知主线程更新下拉框
    finished_sig = pyqtSignal(dict)

    def __init__(self, sd, ed):  # 【修改】移除了 pool 参数，改在子线程中获取
        super().__init__()
        self.sd, self.ed = sd, ed

    def run(self):
        # 1. 在子线程中获取股票池（带详细UI状态反馈）
        pool = self._fetch_pool_with_ui()
        if not pool:
            pool = dict(list(STOCK_POOL_FALLBACK.items())[:100])
        self.pool_sig.emit(pool)  # 通知主线程更新下拉框

        # 2. 获取股票数据
        result, total, ok = {}, len(pool), 0
        for i, (tc, nm) in enumerate(pool.items()):
            df = DataFetcher.fetch_real_data(tc, self.sd, self.ed)
            if df is None or df.empty:
                df = DataFetcher.get_data(tc, self.sd, self.ed)
            if df is not None and not df.empty:
                result[tc] = df; ok += 1
            self.progress_sig.emit(int((i+1)/total*100), f'📥 获取数据中 ({i+1}/{total}): {nm}')
        
        self.progress_sig.emit(100, f'✅ 完成！成功 {ok}/{total}')
        self.finished_sig.emit(result)

    def _fetch_pool_with_ui(self):
        """带UI状态实时反馈的股票池获取逻辑"""
        import random
        # 1. 优先读本地缓存
        cached = ConfigManager.load_pool()
        if len(cached) >= 100:
            self.progress_sig.emit(0, f"✅ 从本地缓存加载 {len(cached)} 只股票")
            return dict(list(cached.items())[:100])

        # 2. 网络爬取 (带重试和递增延时)
        max_retries = 3
        for attempt in range(max_retries):
            try:
                wait_time = random.uniform(1.5, 3.0) * (attempt + 1)
                # 【核心】通过信号实时更新界面状态栏
                self.progress_sig.emit(0, f"⏳ 第{attempt+1}次尝试获取股票列表，等待 {wait_time:.1f}s...")
                time.sleep(wait_time)
                
                import akshare as ak
                df = ak.stock_zh_a_spot_em()
                codes = df['代码'].head(100).tolist()
                pool = {}
                for code in codes:
                    tc = f"{code}.SZ" if code.startswith(('0','3')) else f"{code}.SH"
                    nm = df[df['代码']==code]['名称'].values[0]
                    pool[tc] = nm
                ConfigManager.save_pool(pool)
                self.progress_sig.emit(0, f"✅ 成功获取并缓存 {len(pool)} 只股票")
                return pool
            except Exception as e:
                self.progress_sig.emit(0, f"⚠️ 第{attempt+1}次获取失败: {e}")
        
        # 3. 彻底失败，降级使用备用池
        self.progress_sig.emit(0, "❌ 网络获取彻底失败，降级使用 100 只本地备用股票池！")
        return dict(list(STOCK_POOL_FALLBACK.items())[:100])


# ==================== 策略模块 ====================
class SelectionStrategy:
    @staticmethod
    def momentum_value(cache, top_n=5):
        """策略1：动量+价值综合评分"""
        res = []
        for tc, df in cache.items():
            if len(df) < 60: continue
            mom = (df['close'].iloc[-1] - df['close'].iloc[-60]) / df['close'].iloc[-60]
            val = 100 / df['close'].iloc[-1]
            sc = 0.6*(mom*100) + 0.4*val
            res.append({'ts_code':tc, 'score':round(sc,2), 'close':round(df['close'].iloc[-1],2)})
        res.sort(key=lambda x: x['score'], reverse=True)
        return res[:top_n]

    @staticmethod
    def volatility_trend(cache, top_n=5):
        """策略2：波动率+趋势强度"""
        res = []
        for tc, df in cache.items():
            if len(df) < 30: continue
            t = df.copy()
            t['ret'] = t['close'].pct_change()
            t['ma20'] = t['close'].rolling(20).mean()
            vol = t['ret'].std() * np.sqrt(252)
            trend = (t['ma20'].iloc[-1] - t['ma20'].iloc[-20]) / t['ma20'].iloc[-20]
            sc = (vol*10) * (trend*100)
            res.append({'ts_code':tc, 'score':round(sc,2), 'close':round(df['close'].iloc[-1],2)})
        res.sort(key=lambda x: x['score'], reverse=True)
        return res[:top_n]


class TimingStrategy:
    @staticmethod
    def ma_cross(df, short=5, long=20):
        """策略1：双均线金叉死叉"""
        d = df.copy()
        d['ma_s'] = d['close'].rolling(short).mean()
        d['ma_l'] = d['close'].rolling(long).mean()
        d['sig'] = 0
        d.loc[d['ma_s'] > d['ma_l'], 'sig'] = 1
        d['pos'] = d['sig'].diff()
        d['buy_signal'] = np.where(d['pos']==1, 1, 0)
        d['sell_signal'] = np.where(d['pos']==-1, 1, 0)
        return d

    @staticmethod
    def macd(df, fast=12, slow=26, sig=9):
        """策略2：MACD策略"""
        d = df.copy()
        d['ema_f'] = d['close'].ewm(span=fast, adjust=False).mean()
        d['ema_s'] = d['close'].ewm(span=slow, adjust=False).mean()
        d['dif'] = d['ema_f'] - d['ema_s']
        d['dea'] = d['dif'].ewm(span=sig, adjust=False).mean()
        d['macd_hist'] = 2 * (d['dif'] - d['dea'])
        d['sig'] = 0
        d.loc[d['dif'] > d['dea'], 'sig'] = 1
        d['pos'] = d['sig'].diff()
        d['buy_signal'] = np.where(d['pos']==1, 1, 0)
        d['sell_signal'] = np.where(d['pos']==-1, 1, 0)
        return d


# ==================== 交易账户模块 ====================
class TradingAccount:
    def __init__(self):
        data = ConfigManager.load_acc()
        env = ConfigManager.load_env()
        self.initial_capital = env.get('capital', 1000000)
        self.balance = data.get('balance', self.initial_capital)
        self.positions = data.get('positions', {})
        self.tp_pct = env.get('tp', 0.10)
        self.sl_pct = env.get('sl', 0.05)

    def save(self):
        tv = self.balance + sum(p['qty']*p['avg'] for p in self.positions.values())
        ConfigManager.save_acc({'balance': self.balance, 'positions': self.positions, 'total': tv})

    def buy(self, tc, name, price, qty, date):
        cost = price * qty
        if cost > self.balance:
            return False, f'资金不足! 需:{cost:.0f}, 可用:{self.balance:.0f}'
        self.balance -= cost
        if tc in self.positions:
            o = self.positions[tc]
            nq = o['qty'] + qty
            na = (o['qty']*o['avg'] + cost) / nq
            self.positions[tc] = {'qty':nq, 'avg':na, 'name':name, 'high':max(o.get('high',price),price)}
        else:
            self.positions[tc] = {'qty':qty, 'avg':price, 'name':name, 'high':price}
        ConfigManager.append_trade([date,'买入',tc,name,f'{price:.2f}',qty,f'{cost:.0f}','0','手动买入'])
        self.save()
        return True, f'买入成功！{name} {qty}股 @ {price:.2f}'

    def sell(self, tc, name, price, qty, date, note='手动卖出'):
        if tc not in self.positions or self.positions[tc]['qty'] < qty:
            return False, '持仓不足!'
        income = price * qty
        self.balance += income
        pos = self.positions[tc]
        pnl = (price - pos['avg']) * qty
        nq = pos['qty'] - qty
        if nq == 0:
            del self.positions[tc]
        else:
            self.positions[tc]['qty'] = nq
        ConfigManager.append_trade([date,'卖出',tc,name,f'{price:.2f}',qty,f'{income:.0f}',f'{pnl:.2f}',note])
        self.save()
        return True, f'卖出成功！盈亏: {pnl:+,.2f}'

    def check_risk(self, tc, cur_price):
        """动态追踪止损 + 固定止盈"""
        if tc not in self.positions: return False, None
        pos = self.positions[tc]
        pos['high'] = max(pos.get('high', cur_price), cur_price)
        avg = pos['avg']
        high = pos['high']
        if cur_price >= avg * (1 + self.tp_pct):
            return True, f'固定止盈(目标{avg*(1+self.tp_pct):.2f})'
        trail_stop = high * (1 - self.sl_pct)
        if cur_price <= trail_stop and cur_price < avg:
            return True, f'追踪止损(高点{high:.2f}→止损线{trail_stop:.2f})'
        return False, None

    def get_summary(self):
        tv = self.balance + sum(p['qty']*p['avg'] for p in self.positions.values())
        return {'balance':self.balance, 'pos_count':len(self.positions),
                'total':tv, 'profit':tv - self.initial_capital}


# ==================== 3段式K线画布 ====================
class ProKLineCanvas(FigureCanvas):
    """专业K线画布：K线+均线 | 成交量 | MACD指标，支持鼠标交互"""
    info_sig = pyqtSignal(str)

    def __init__(self, main_window=None):
        self.main_window = main_window
        self.fig = Figure(dpi=100, facecolor='#1e1e1e')
        super().__init__(self.fig)
        # 【新增】启用 matplotlib 内置交互，为滚轮缩放提供支持
        self.setFocusPolicy(Qt.ClickFocus)
        self.setFocus()
        
        # 设置尺寸策略，确保画布填满父容器
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(0, 0)  # 允许无限缩小
        
        self.ax_main = self.ax_vol = self.ax_ind = None
        self.data = None
        self.vline = self.hline = self.annot = None
        self.mpl_connect('motion_notify_event', self._on_move)
        self.mpl_connect('axes_leave_event', self._on_leave)
        # === 新增：拖拽平移状态变量 ===
        self._is_dragging = False      # 是否正在拖拽
        self._drag_start_x = None      # 拖拽起始X坐标（像素）
        self._drag_start_xlim = None   # 拖拽起始时的X轴范围
        # 绑定鼠标按下、释放、拖拽事件
        self.mpl_connect('button_press_event', self._on_press)
        self.mpl_connect('button_release_event', self._on_release)
        # 注意：motion_notify_event 已在上方绑定 _on_move，我们将在 _on_move 中增加拖拽判断        
    def _rm(self, a):
        if a is not None:
            try: a.remove()
            except: pass
        return None

    def plot(self, df, name='', signals_df=None, risk_lines=None, use_macd=True):
        self.fig.clear()
        if df is None or df.empty:
            ax = self.fig.add_subplot(111, facecolor='#1e1e1e')
            ax.text(0.5, 0.5, '暂无数据', ha='center', va='center', fontsize=20, color='#666')
            self.draw()
            return
        # === 获取用户设定的起止时间 ===
        # === 获取用户设定的起止时间 ===
        try:
            main_window = self.main_window  # ✅ 直接读取初始化时保存的引用，绝对可靠！
            start_dt = pd.to_datetime(main_window.dt_start.date().toString("yyyy-MM-dd"))
            end_dt = pd.to_datetime(main_window.dt_end.date().toString("yyyy-MM-dd"))
        except Exception as e:
            print(f"[Plot Warning] 无法获取用户设定时间，使用数据范围: {e}")
            start_dt = pd.to_datetime(df['trade_date'].min()) if 'trade_date' in df.columns else df.index.min()
            end_dt = pd.to_datetime(df['trade_date'].max()) if 'trade_date' in df.columns else df.index.max()

        x_min_plot = mdates.date2num(start_dt)
        x_max_plot = mdates.date2num(end_dt)

        if x_min_plot >= x_max_plot:
            fallback_min = pd.to_datetime(df['trade_date'].min()) if 'trade_date' in df.columns else df.index.min()
            fallback_max = pd.to_datetime(df['trade_date'].max()) if 'trade_date' in df.columns else df.index.max()
            x_min_plot = mdates.date2num(fallback_min)
            x_max_plot = mdates.date2num(fallback_max)
        # --- 步骤1: 数据清洗与截取（解决X轴拥挤）---
        d = df.copy()
        if 'trade_date' in d.columns:
            d['trade_date'] = pd.to_datetime(d['trade_date'])
            d.set_index('trade_date', inplace=True)
        elif not isinstance(d.index, pd.DatetimeIndex):
            d.index = pd.to_datetime(d.index)
        # 标准化列名
        rename_map = {'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'vol': 'Volume'}
        for k, v in rename_map.items():
            if k in d.columns:
                d[v] = pd.to_numeric(d[k], errors='coerce')
        
        required_cols = ['Open', 'High', 'Low', 'Close']
        if not all(col in d.columns for col in required_cols):
            ax = self.fig.add_subplot(111, facecolor='#1e1e1e')
            ax.text(0.5, 0.5, '数据列缺失', ha='center', va='center', fontsize=20, color='#666')
            self.draw()
            return
            
        if 'Volume' not in d.columns:
            d['Volume'] = 0
            
        d = d[['Open', 'High', 'Low', 'Close', 'Volume']].dropna()
        if d.empty:
            ax = self.fig.add_subplot(111, facecolor='#1e1e1e')
            ax.text(0.5, 0.5, '无有效数据', ha='center', va='center', fontsize=20, color='#666')
            self.draw()
            return

        self.data = d.copy()

        # --- 步骤 2: 创建 3 个子图（使用 gridspec，确保窗口对齐）---
        gs = self.fig.add_gridspec(3, 1, height_ratios=[6, 2, 2], hspace=0.05,
                                   left=0.08, right=0.95, top=0.95, bottom=0.08)
        self.ax_main = self.fig.add_subplot(gs[0])
        self.ax_vol = self.fig.add_subplot(gs[1], sharex=self.ax_main)
        self.ax_ind = self.fig.add_subplot(gs[2], sharex=self.ax_main)  # 注意：这里改名为 ax_ind 以匹配十字线逻辑

        # 设置背景色和样式
        for ax in [self.ax_main, self.ax_vol, self.ax_ind]:
            ax.set_facecolor('#1e1e1e')
            ax.tick_params(colors='#888', labelsize=8)
            ax.grid(True, linestyle='--', alpha=0.3, color='#333')

        plt.setp(self.ax_vol.get_xticklabels(), visible=False)
        plt.setp(self.ax_ind.get_xticklabels(), visible=False)
        # === X轴范围严格对齐用户设定的起止时间 ===
        self.ax_main.set_xlim(x_min_plot, x_max_plot)
        if hasattr(self, 'ax_vol'):
            self.ax_vol.set_xlim(x_min_plot, x_max_plot)
        if hasattr(self, 'ax_ind'):
            self.ax_ind.set_xlim(x_min_plot, x_max_plot)
        # --- 步骤 3: 手动绘制 K 线（原生 matplotlib，绝对可靠）---
        dates = mdates.date2num(d.index)
        opens = d['Open'].values
        highs = d['High'].values
        lows = d['Low'].values
        closes = d['Close'].values
        volumes = d['Volume'].values

        # 计算 K 线宽度（单位：天）
        width = 0.6 if len(dates) > 50 else 0.8

        # 绘制蜡烛图
        for i, (date, o, h, l, c) in enumerate(zip(dates, opens, highs, lows, closes)):
            color = '#ef5350' if c >= o else '#26a69a'
            # 实体部分
            rect = Rectangle((date - width/2, min(o, c)), width, abs(c - o), 
                             facecolor=color, edgecolor='black', linewidth=0.5)
            self.ax_main.add_patch(rect)
            # 上影线
            self.ax_main.plot([date, date], [max(o, c), h], color='white', linewidth=0.8)
            # 下影线
            self.ax_main.plot([date, date], [l, min(o, c)], color='white', linewidth=0.8)

        # 绘制均线
        ma5 = d['Close'].rolling(5).mean()
        ma10 = d['Close'].rolling(10).mean()
        ma20 = d['Close'].rolling(20).mean()
        self.ax_main.plot(dates, ma5, color='#2196F3', linewidth=0.8, label='MA5')
        self.ax_main.plot(dates, ma10, color='#FF9800', linewidth=0.8, label='MA10')
        self.ax_main.plot(dates, ma20, color='#9C27B0', linewidth=0.8, label='MA20')

        # --- 步骤 4: 绘制成交量 ---
        colors = ['#ef5350' if c >= o else '#26a69a' for o, c in zip(opens, closes)]
        self.ax_vol.bar(dates, volumes, width=width, color=colors, alpha=0.7)

        # --- 步骤 5: 绘制 MACD（如果启用）---
        if use_macd:
            ema12 = d['Close'].ewm(span=12, adjust=False).mean()
            ema26 = d['Close'].ewm(span=26, adjust=False).mean()
            dif = ema12 - ema26
            dea = dif.ewm(span=9, adjust=False).mean()
            macd_hist = 2 * (dif - dea)

            colors_macd = ['#ef5350' if v >= 0 else '#26a69a' for v in macd_hist]
            self.ax_ind.bar(dates, macd_hist, width=width, color=colors_macd, alpha=0.7)
            self.ax_ind.plot(dates, dif, color='#2196F3', linewidth=0.8)
            self.ax_ind.plot(dates, dea, color='#FF9800', linewidth=0.8)
            self.ax_ind.set_ylabel('MACD', color='#888', fontsize=9)

        # --- 步骤 6: 设置坐标轴范围（修复窗口对不齐的核心！）---
        price_min = d['Low'].min()
        price_max = d['High'].max()
        y_margin = (price_max - price_min) * 0.1
        self.ax_main.set_ylim(price_min - y_margin, price_max + y_margin)
        self.ax_main.set_ylabel('Price', color='#888', fontsize=9)

        # 🔥 关键修复：强制设置 X 轴范围，确保窗口对齐
        x_min = dates[0] - width
        x_max = dates[-1] + width
        self.ax_main.set_xlim(x_min, x_max)

        # X 轴格式化
        self.ax_main.xaxis_date()
        self.ax_main.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
        self.ax_main.tick_params(axis='x', rotation=0)

        # 标题
        self.ax_main.set_title(f' {name} (最近 {len(d)} 交易日)', fontsize=14, fontweight='bold',
                               color='#569cd6', loc='left', pad=8)

        # === 新增：绘制买卖点标记（保守插入位置：在 self.draw() 之前）===
        if signals_df is not None and not signals_df.empty:
            try:
                sig = signals_df.copy()
                if 'trade_date' in sig.columns:
                    sig['trade_date'] = pd.to_datetime(sig['trade_date'])
                    sig.set_index('trade_date', inplace=True)
                sig = sig[sig.index.isin(d.index)]

                buy_dates = sig.index[sig['buy_signal'] == 1]
                sell_dates = sig.index[sig['sell_signal'] == 1]

                if len(buy_dates) > 0:
                    buy_prices = d.loc[buy_dates, 'Low'].values * 0.98
                    self.ax_main.scatter(mdates.date2num(buy_dates), buy_prices,
                                         marker='^', color='#26a69a', s=80, zorder=5, label='买入')
                if len(sell_dates) > 0:
                    sell_prices = d.loc[sell_dates, 'High'].values * 1.02
                    self.ax_main.scatter(mdates.date2num(sell_dates), sell_prices,
                                         marker='v', color='#ef5350', s=80, zorder=5, label='卖出')
            except Exception as e:
                print(f"⚠️ 买卖点标记异常 (不影响主图): {e}")
        # 重新绘制
        self.draw()
    def wheelEvent(self, event):
        """原生 PyQt5 滚轮事件：实现专业级 K 线缩放"""
        # 1. 基础防御：没有数据或坐标轴未初始化时直接放行给父类
        if self.data is None or self.data.empty or self.ax_main is None:
            super().wheelEvent(event)
            return

        # 2. 获取鼠标在画布上的位置，并转换为数据坐标
        # event.pos() 获取的是相对于 widget 的像素坐标
        x_pixel = event.pos().x()
        y_pixel = event.pos().y()
        
        # 遍历所有子图，判断鼠标到底在哪个图里
        target_ax = None
        for ax in [self.ax_main, self.ax_vol, self.ax_ind]:
            if ax is None:
                continue
            # 将像素坐标转换为 axes 坐标 (0~1)
            inv = ax.transData.inverted()
            try:
                # 注意：matplotlib 的像素坐标原点在左下，Qt 在左上，需要翻转 Y
                xdata, ydata = inv.transform((x_pixel, self.height() - y_pixel))
                # 检查 xdata 是否在 X 轴范围内
                xlim = ax.get_xlim()
                if xlim[0] <= xdata <= xlim[1]:
                    target_ax = ax
                    mouse_x = xdata
                    break
            except:
                continue

        # 如果鼠标不在任何图表区域内，直接返回
        if target_ax is None:
            super().wheelEvent(event)
            return

        # 3. 计算缩放逻辑
        x_min, x_max = self.ax_main.get_xlim()
        x_range = x_max - x_min
        
        # PyQt5 中 angleDelta().y() 向上滚是正数(120)，向下是负数(-120)
        delta = event.angleDelta().y()
        
        # 缩放因子：每次滚动缩放 15%
        zoom_factor = 0.15 
        
        if delta > 0:
            # 向上滚：放大 (缩小 X 轴范围)
            new_range = x_range * (1 - zoom_factor)
        elif delta < 0:
            # 向下滚：缩小 (放大 X 轴范围)
            new_range = x_range * (1 + zoom_factor)
        else:
            return

        # 4. 智能边界保护 (基于日期数值，而非行数)
        # 获取数据的最小和最大日期数值
        dates_num = mdates.date2num(self.data.index)
        data_min, data_max = dates_num[0], dates_num[-1]
        data_range = data_max - data_min
        
        # 限制：最少显示 10 天的跨度，最大显示全部数据跨度 + 边距
        min_range = 10.0  
        max_range = data_range + 10.0 
        
        if new_range < min_range:
            new_range = min_range
        elif new_range > max_range:
            new_range = max_range

        # 5. 以鼠标指针为中心，计算新的 X 轴边界
        ratio = (mouse_x - x_min) / x_range if x_range > 0 else 0.5
        new_x_min = mouse_x - new_range * ratio
        new_x_max = mouse_x + new_range * (1 - ratio)

        # 6. 应用到所有子图 (因为 sharex，其实改 main 就够了，但强制同步更稳妥)
        self.ax_main.set_xlim(new_x_min, new_x_max)
        if self.ax_vol is not None:
            self.ax_vol.set_xlim(new_x_min, new_x_max)
        if self.ax_ind is not None:
            self.ax_ind.set_xlim(new_x_min, new_x_max)

        # 7. 触发重绘
        self.draw_idle()
        
        # 接受事件，防止传递给父级导致页面滚动
        event.accept()
    def _on_move(self, event):
        # === 修复版：拖拽平移处理（增加渲染状态防御）===
        if self._is_dragging and event.x is not None and self._drag_start_x is not None:
            try:
                # 【关键修复】检查 axes 是否已完成渲染，避免 get_window_extent 返回 None
                bbox = self.ax_main.get_window_extent()
                if bbox is None or bbox.width <= 0:
                    return  # 画布未就绪，跳过本次拖拽刷新，等待下一帧
                
                # 计算鼠标移动的像素差值
                dx_pixels = event.x - self._drag_start_x
                
                # 将像素差值转换为X轴数据单位的偏移量
                canvas_width = bbox.width
                xlim = self._drag_start_xlim
                x_range = xlim[1] - xlim[0]
                
                # 像素转数据单位（向右拖 → 图表左移 → xlim减小）
                dx_data = -(dx_pixels / canvas_width) * x_range
                
                # 应用新的X轴范围（sharex 会自动同步成交量和MACD图）
                new_xlim = (xlim[0] + dx_data, xlim[1] + dx_data)
                self.ax_main.set_xlim(new_xlim)
                self.draw_idle()
                
            except Exception as e:
                # 保留异常捕获作为最后防线，但不再打印警告以免刷屏
                pass
            
            return  # 拖拽时跳过下方的十字线逻辑
        
        # === 以下为原有十字线逻辑，保持不变 ===
        if event.inaxes is None or self.data is None or self.data.empty:
            return
        # ... (原有代码继续)
        
        x = event.xdata
        if x is None:
            return

        try:
            # 【精准吸附】将鼠标x坐标与数据索引的date2num值做二分查找
            dates_num = mdates.date2num(self.data.index)
            idx = np.searchsorted(dates_num, x)
            
            # 边界处理 + 左右邻近比较，取距离更近的点
            if idx >= len(dates_num):
                idx = len(dates_num) - 1
            elif idx > 0:
                if abs(dates_num[idx] - x) > abs(dates_num[idx - 1] - x):
                    idx = idx - 1

            snap_x = dates_num[idx]
            row = self.data.iloc[idx]

            # 【三子图联动】在所有子图上绘制垂直十字线
            all_axes = [ax for ax in [self.ax_main, self.ax_vol, self.ax_ind] if ax is not None]
            
            # 初始化或更新垂直线
            if not hasattr(self, '_vlines'):
                self._vlines = []
                for ax in all_axes:
                    vline = ax.axvline(x=snap_x, color='#aaaaaa', linestyle='--', linewidth=0.8, alpha=0.7, zorder=10)
                    self._vlines.append(vline)
            else:
                # 如果子图数量变化（如切换MACD开关），重建线条
                if len(self._vlines) != len(all_axes):
                    for vl in self._vlines:
                        try: vl.remove()
                        except: pass
                    self._vlines = []
                    for ax in all_axes:
                        vline = ax.axvline(x=snap_x, color='#aaaaaa', linestyle='--', linewidth=0.8, alpha=0.7, zorder=10)
                        self._vlines.append(vline)
                else:
                    for vl in self._vlines:
                        vl.set_xdata([snap_x, snap_x])
                        vl.set_visible(True)

            # 在主图上绘制水平线（仅主图需要）
            if self.ax_main is not None:
                snap_y = row['Close']
                if not hasattr(self, '_hline'):
                    self._hline = self.ax_main.axhline(y=snap_y, color='#aaaaaa', linestyle='--', linewidth=0.8, alpha=0.7, zorder=10)
                else:
                    self._hline.set_ydata([snap_y, snap_y])
                    self._hline.set_visible(True)

            # 更新信息标签（固定在主图右上角）
            if self.ax_main is not None:
                if not hasattr(self, '_info_text'):
                    self._info_text = self.ax_main.text(
                        0.98, 0.98, '', transform=self.ax_main.transAxes, fontsize=9,
                        verticalalignment='top', horizontalalignment='right', zorder=11,
                        bbox=dict(boxstyle='round,pad=0.3', facecolor='#2d2d2d', alpha=0.9, edgecolor='#555'),
                        color='#d4d4d4', fontfamily='Consolas'
                    )
                
                date_str = row.name.strftime('%Y-%m-%d') if hasattr(row.name, 'strftime') else str(row.name)
                change = ((row['Close'] - row['Open']) / row['Open'] * 100) if row['Open'] != 0 else 0
                change_color = '#f44747' if change >= 0 else '#6a9955'
                
                info = (f"{date_str}\n"
                        f"O: {row['Open']:.2f}  C: {row['Close']:.2f}\n"
                        f"H: {row['High']:.2f}  L: {row['Low']:.2f}\n"
                        f"Vol: {int(row['Volume']/1e4)}万\n"
                        f"涨跌: {change:+.2f}%")
                self._info_text.set_text(info)
                self._info_text.get_bbox_patch().set_edgecolor(change_color)
                self._info_text.set_visible(True)

            # 发射信号更新顶部信息栏
            date_str = row.name.strftime('%Y-%m-%d') if hasattr(row.name, 'strftime') else str(row.name)
            self.info_sig.emit(f"📊 {date_str} | O:{row['Open']:.2f} C:{row['Close']:.2f} H:{row['High']:.2f} L:{row['Low']:.2f} | Vol:{int(row['Volume']/1e4)}万")

            self.draw_idle()

        except Exception as e:
            print(f"[KLine Cursor Warning] {e}")

    def _on_leave(self, event):
        """鼠标离开图表区域：隐藏十字线和标签"""
        try:
            if hasattr(self, '_vlines'):
                for vl in self._vlines:
                    vl.set_visible(False)
            if hasattr(self, '_hline'):
                self._hline.set_visible(False)
            if hasattr(self, '_info_text'):
                self._info_text.set_visible(False)
            self.draw_idle()
        except Exception:
            pass
    def _on_press(self, event):
        """鼠标左键按下：记录拖拽起始状态"""
        if event.button == 1 and event.inaxes is not None and self.data is not None:
            self._is_dragging = True
            self._drag_start_x = event.x
            self._drag_start_xlim = self.ax_main.get_xlim()
            # 拖拽时切换为移动光标样式
            self.setCursor(QCursor(Qt.ClosedHandCursor))

    def _on_release(self, event):
        """鼠标左键释放：结束拖拽"""
        if event.button == 1:
            self._is_dragging = False
            self._drag_start_x = None
            self._drag_start_xlim = None
            # 恢复默认光标
            self.setCursor(QCursor(Qt.ArrowCursor))

# ==================== 主窗口 (四象限布局) ====================
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('📈 A股量化交易系统 v4.0 Pro')
        self.setMinimumSize(1500, 950)
        self.setStyleSheet(DARK_QSS)

        env = ConfigManager.load_env()
        self.stock_pool = ConfigManager.load_pool()
        if not self.stock_pool:
            self.stock_pool = STOCK_POOL_FALLBACK

        self.data_cache = {}
        self.account = TradingAccount()
        self.selected_stocks = []
        self.current_signals = {}  # 保存择时信号

        self._build_ui()
        self._refresh_account()
        self.statusBar().showMessage('✅ 系统就绪 | 请先点击"初始化数据"加载股票池')

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        outer = QHBoxLayout(central)
        outer.setContentsMargins(4, 4, 4, 4)
        outer.setSpacing(4)

        # ===== 水平分割器 =====
        h_split = QSplitter(Qt.Horizontal)

        # ==========================================
        # 左部：数据图表区 (占60%)
        # ==========================================
        left_w = QWidget()
        left_l = QVBoxLayout(left_w)
        left_l.setContentsMargins(0, 0, 0, 0)
        left_l.setSpacing(4)

        # 动态信息栏
        self.info_bar = QLabel('📊 等待数据加载... 鼠标移至K线图查看详情')
        self.info_bar.setObjectName('info_bar')
        left_l.addWidget(self.info_bar)

        # 3段式K线画布
        self.canvas = ProKLineCanvas(self) # 👈 传入 self (MainWindow) 作为父组件
        self.canvas.info_sig.connect(lambda t: self.info_bar.setText(t))
        
        # 【已删除】移除自带的 NavigationToolbar，让界面更清爽、图表空间更大
        
        # 直接添加画布，设置伸缩因子为1，并确保尺寸策略为Expanding
        left_l.addWidget(self.canvas, 1)
        self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        h_split.addWidget(left_w)

        # ==========================================
        # 右部容器 (占40%)
        # ==========================================
        right_w = QWidget()
        right_l = QVBoxLayout(right_w)
        right_l.setContentsMargins(0, 0, 0, 0)

        v_split = QSplitter(Qt.Vertical)

        # ----- 右上：数据爬取 + 股票选择 -----
        ur_scroll = QScrollArea()
        ur_scroll.setWidgetResizable(True)
        ur_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        ur_widget = QWidget()
        ur_l = QVBoxLayout(ur_widget)
        ur_l.setSpacing(8)

        # 初始化区
        grp_init = QGroupBox('🔧 环境初始化')
        il = QVBoxLayout()
        dl = QHBoxLayout()
        self.dt_start = QDateEdit(QDate.fromString(ConfigManager.load_env().get('start','2024-01-01'),'yyyy-MM-dd'))
        self.dt_start.setCalendarPopup(True)
        self.dt_end = QDateEdit(QDate.fromString(ConfigManager.load_env().get('end','2025-06-30'),'yyyy-MM-dd'))
        self.dt_end.setCalendarPopup(True)
        dl.addWidget(QLabel('起始:')); dl.addWidget(self.dt_start)
        dl.addWidget(QLabel('结束:')); dl.addWidget(self.dt_end)
        il.addLayout(dl)

        self.btn_fetch = QPushButton('🚀 初始化股票池数据 (100只)')
        self.btn_fetch.setObjectName('btn_fetch')
        self.btn_fetch.clicked.connect(self._start_fetch)
        il.addWidget(self.btn_fetch)

        self.prog_bar = QProgressBar()
        self.prog_bar.setVisible(False)
        il.addWidget(self.prog_bar)
        self.lbl_status = QLabel('状态: 等待初始化...')
        il.addWidget(self.lbl_status)
        grp_init.setLayout(il)
        ur_l.addWidget(grp_init)

        # 股票选择区
        grp_stock = QGroupBox('📋 股票选择')
        sl = QVBoxLayout()
        self.cmb_stock = QComboBox()
        self.cmb_stock.setMinimumWidth(220)
        for tc, nm in self.stock_pool.items():
            self.cmb_stock.addItem(f'{nm} ({tc})', tc)
        self.cmb_stock.currentIndexChanged.connect(self._on_stock_changed)
        sl.addWidget(self.cmb_stock)

        # 最近30天数据表格
        self.tbl_data = QTableWidget()
        self.tbl_data.setColumnCount(6)
        self.tbl_data.setHorizontalHeaderLabels(['日期','开盘','最高','最低','收盘','成交量'])
        # 设置日期列固定宽度，其他列自适应
        self.tbl_data.horizontalHeader().setSectionResizeMode(0, QHeaderView.Fixed)
        self.tbl_data.setColumnWidth(0, 90)  # 日期列固定90像素
        for j in range(1, 6):
            self.tbl_data.horizontalHeader().setSectionResizeMode(j, QHeaderView.Stretch)
        self.tbl_data.setMaximumHeight(220)
        self.tbl_data.setAlternatingRowColors(True)
        self.tbl_data.setStyleSheet(self.tbl_data.styleSheet() +
            "QTableWidget { alternate-background-color: #2a2a2a; }")
        sl.addWidget(QLabel('最近30个交易日:'))
        sl.addWidget(self.tbl_data)
        grp_stock.setLayout(sl)
        ur_l.addWidget(grp_stock, stretch=1)

        ur_scroll.setWidget(ur_widget)
        v_split.addWidget(ur_scroll)

        # ----- 右下：策略 + 交易 -----
        lr_scroll = QScrollArea()
        lr_scroll.setWidgetResizable(True)
        lr_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        lr_widget = QWidget()
        lr_l = QVBoxLayout(lr_widget)
        lr_l.setSpacing(8)

        # 智能选股区
        grp_sel = QGroupBox('🎯 智能选股 (TOP5)')
        sel_l = QVBoxLayout()
        sel_l.addWidget(QLabel('选股策略:'))
        self.cmb_sel = QComboBox()
        self.cmb_sel.addItems(['动量+价值综合评分', '波动率+趋势强度'])
        sel_l.addWidget(self.cmb_sel)
        self.btn_select = QPushButton('🔍 执行选股')
        self.btn_select.clicked.connect(self._run_selection)
        sel_l.addWidget(self.btn_select)
        grp_sel.setLayout(sel_l)
        lr_l.addWidget(grp_sel)

        # 择时策略区
        grp_time = QGroupBox('⏰ 择时策略')
        tl = QVBoxLayout()
        tl.addWidget(QLabel('择时策略:'))
        self.cmb_timing = QComboBox()
        self.cmb_timing.addItems(['双均线金叉死叉 (MA5/MA20)', 'MACD策略'])
        tl.addWidget(self.cmb_timing)
        self.btn_timing = QPushButton('📊 执行择时 (标注买卖点)')
        self.btn_timing.clicked.connect(self._run_timing)
        tl.addWidget(self.btn_timing)
        grp_time.setLayout(tl)
        lr_l.addWidget(grp_time)

        # 分割线
        sep = QFrame()
        sep.setObjectName('line_sep')
        sep.setFrameShape(QFrame.HLine)
        lr_l.addWidget(sep)

        # 模拟交易区
        grp_trade = QGroupBox('💰 模拟交易 & 风控')
        trl = QVBoxLayout()

        # 账户信息网格
        acc_grid = QGridLayout()
        acc_grid.addWidget(QLabel('可用资金:'), 0, 0)
        self.lbl_bal = QLabel('¥0'); self.lbl_bal.setObjectName('lbl_value')
        acc_grid.addWidget(self.lbl_bal, 0, 1)
        acc_grid.addWidget(QLabel('总资产:'), 1, 0)
        self.lbl_total = QLabel('¥0'); self.lbl_total.setObjectName('lbl_value')
        acc_grid.addWidget(self.lbl_total, 1, 1)
        acc_grid.addWidget(QLabel('总盈亏:'), 2, 0)
        self.lbl_pnl = QLabel('¥0')
        acc_grid.addWidget(self.lbl_pnl, 2, 1)
        trl.addLayout(acc_grid)

        # 持仓下拉
        trl.addWidget(QLabel('持有股票:'))
        self.cmb_hold = QComboBox()
        self.cmb_hold.addItem('-- 无持仓 --')
        self.cmb_hold.currentIndexChanged.connect(self._on_hold_changed)
        trl.addWidget(self.cmb_hold)

        # 风控参数
        rl = QHBoxLayout()
        rl.addWidget(QLabel('止盈:'))
        self.spn_tp = QDoubleSpinBox()
        self.spn_tp.setRange(0.01, 1.0)
        self.spn_tp.setValue(self.account.tp_pct)
        self.spn_tp.setSingleStep(0.01)
        rl.addWidget(self.spn_tp)
        rl.addWidget(QLabel('止损:'))
        self.spn_sl = QDoubleSpinBox()
        self.spn_sl.setRange(0.01, 1.0)
        self.spn_sl.setValue(self.account.sl_pct)
        self.spn_sl.setSingleStep(0.01)
        rl.addWidget(self.spn_sl)
        trl.addLayout(rl)
        # 【新增】交易数量输入与快捷仓位区
        trl.addWidget(QLabel('交易数量 (股):'))
        qty_l = QHBoxLayout()
        self.spn_qty = QSpinBox()
        self.spn_qty.setRange(100, 1000000)
        self.spn_qty.setValue(100)
        self.spn_qty.setSingleStep(100)
        self.spn_qty.setToolTip('买入/卖出的股数，必须是100的整数倍')
        qty_l.addWidget(self.spn_qty)
        
        self.btn_half = QPushButton('半仓')
        self.btn_half.setFixedWidth(60)
        self.btn_half.clicked.connect(self._set_half_pos)
        qty_l.addWidget(self.btn_half)
        
        self.btn_all = QPushButton('全仓')
        self.btn_all.setFixedWidth(60)
        self.btn_all.clicked.connect(self._set_all_pos)
        qty_l.addWidget(self.btn_all)
        
        trl.addLayout(qty_l)
        # 买卖按钮
        bl = QHBoxLayout()
        self.btn_buy = QPushButton('📈 买入')
        self.btn_buy.setObjectName('btn_buy')
        self.btn_buy.clicked.connect(self._exec_buy)
        self.btn_sell = QPushButton('📉 卖出')
        self.btn_sell.setObjectName('btn_sell')
        self.btn_sell.clicked.connect(self._exec_sell)
        bl.addWidget(self.btn_buy)
        bl.addWidget(self.btn_sell)
        trl.addLayout(bl)

        grp_trade.setLayout(trl)
        lr_l.addWidget(grp_trade)
        lr_l.addStretch()

        lr_scroll.setWidget(lr_widget)
        v_split.addWidget(lr_scroll)

        v_split.setSizes([400, 500])
        right_l.addWidget(v_split)
        h_split.addWidget(right_w)

        h_split.setSizes([950, 450])
        outer.addWidget(h_split)

        self._update_stock_combo()

    # ==================== 事件处理 ====================
    def _update_stock_combo(self):
        """刷新股票下拉框"""
        self.cmb_stock.blockSignals(True)
        self.cmb_stock.clear()
        for tc, nm in self.stock_pool.items():
            self.cmb_stock.addItem(f'{nm} ({tc})', tc)
        self.cmb_stock.blockSignals(False)

    def _start_fetch(self):
        self.btn_fetch.setEnabled(False)
        self.prog_bar.setVisible(True)
        self.prog_bar.setValue(0)
        sd = self.dt_start.date().toString('yyyy-MM-dd')
        ed = self.dt_end.date().toString('yyyy-MM-dd')
        ConfigManager.save_env({
            'tp': self.spn_tp.value(), 'sl': self.spn_sl.value(),
            'capital': 1000000, 'start': sd, 'end': ed
        })
        
        # 【修改】不再同步获取股票池，直接启动子线程，避免界面卡死
        self.lbl_status.setText('⏳ 正在初始化环境...')
        self.fetch_thread = FetchThread(sd, ed)  # 移除了 self.stock_pool 参数
        self.fetch_thread.progress_sig.connect(self._on_fetch_prog)
        self.fetch_thread.pool_sig.connect(self._on_pool_ready)  # 【新增】连接股票池就绪信号
        self.fetch_thread.finished_sig.connect(self._on_fetch_done)
        self.fetch_thread.start()
    # 【新增】处理股票池就绪信号，更新下拉框
    def _on_pool_ready(self, pool):
        if pool:
            self.stock_pool = pool
            self._update_stock_combo()
    def _on_fetch_prog(self, p, s):
        self.prog_bar.setValue(p)
        self.lbl_status.setText(s)
        self.statusBar().showMessage(s)

    def _on_fetch_done(self, data):
        self.data_cache = data
        self.btn_fetch.setEnabled(True)
        self.prog_bar.setVisible(False)
        self.lbl_status.setText(f'✅ 已加载 {len(data)} 只股票')
        self.statusBar().showMessage(f'✅ 初始化完成！成功加载 {len(data)} 只股票数据')
        self._on_stock_changed()

    def _on_stock_changed(self):
        tc = self.cmb_stock.currentData()
        if not tc: return
        nm = self.stock_pool.get(tc, tc)
        if tc in self.data_cache:
            df = self.data_cache[tc]
            # 风控线
            risk_lines = self._get_risk_lines(tc)
            # 择时信号
            sig_df = self.current_signals.get(tc, None)
            self.canvas.plot(df, name=f'{nm} ({tc})', signals_df=sig_df, risk_lines=risk_lines)
            self._update_table(df.tail(30))
            # 更新信息栏
            last = df.iloc[-1]
            ds = str(last['trade_date'])[:10] if 'trade_date' in df.columns else ''
            self.info_bar.setText(f'📊 {nm} ({tc}) | 最新: {last["close"]:.2f} | 日期: {ds}')
        else:
            self.info_bar.setText(f'📊 {nm} ({tc}) | 数据未加载，请先初始化')

    def _get_risk_lines(self, tc):
        """生成风控辅助线"""
        lines = []
        if tc in self.account.positions:
            pos = self.account.positions[tc]
            avg = pos['avg']
            lines.append(('成本', avg, '#ffaa00'))
            lines.append(('止盈', avg * (1 + self.spn_tp.value()), '#00cc66'))
            high = pos.get('high', avg)
            trail = high * (1 - self.spn_sl.value())
            lines.append(('追踪止损', trail, '#ff4444'))
        return lines

    def _update_table(self, df):
        if df is None or df.empty: return
        d = df.copy()
        for c in ['open','high','low','close','vol']:
            if c in d.columns: d[c] = pd.to_numeric(d[c], errors='coerce')
        if not pd.api.types.is_datetime64_any_dtype(d['trade_date']):
            d['trade_date'] = pd.to_datetime(d['trade_date'], errors='coerce')
        self.tbl_data.setRowCount(len(d))
        for i, (_, row) in enumerate(d.iterrows()):
            ds = row['trade_date'].strftime('%Y-%m-%d') if pd.notna(row['trade_date']) else '-'
            item = QTableWidgetItem(ds)
            item.setTextAlignment(Qt.AlignCenter)
            self.tbl_data.setItem(i, 0, item)
            for j, c in enumerate(['open','high','low','close','vol']):
                v = row.get(c, np.nan)
                if c == 'vol':
                    txt = f"{int(v):,}" if pd.notna(v) else '-'
                else:
                    txt = f"{v:.2f}" if pd.notna(v) else '-'
                item = QTableWidgetItem(txt)
                item.setTextAlignment(Qt.AlignCenter)
                # 涨跌颜色
                if c == 'close' and i > 0:
                    prev = d.iloc[i-1].get('close', v)
                    if pd.notna(v) and pd.notna(prev):
                        item.setForeground(QColor('#f44747' if v >= prev else '#6a9955'))
                self.tbl_data.setItem(i, j+1, item)

    def _run_selection(self):
        if not self.data_cache:
            QMessageBox.warning(self, '提示', '请先初始化数据！'); return
        
        idx = self.cmb_sel.currentIndex()
        name = self.cmb_sel.currentText()
        if idx == 0:
            results = SelectionStrategy.momentum_value(self.data_cache)
        else:
            results = SelectionStrategy.volatility_trend(self.data_cache)
            
        self.selected_stocks = [r['ts_code'] for r in results]
        
        # 【新增】使用 QDialog 弹窗展示 TOP5，支持点击交互
        dialog = QDialog(self)
        dialog.setWindowTitle(f'🎯 {name} - TOP{len(results)} 优质股票')
        dialog.setMinimumSize(500, 350)
        dialog.setStyleSheet("""
            QDialog { background: #1e1e1e; color: #d4d4d4; }
            QTableWidget { background: #252526; gridline-color: #3c3c3c; border: 1px solid #3c3c3c;
                           color: #d4d4d4; font-size: 13px; selection-background-color: #094771; }
            QHeaderView::section { background: #0e639c; color: white; padding: 6px;
                                   border: none; font-weight: bold; font-size: 13px; }
            QLabel { font-size: 14px; color: #569cd6; font-weight: bold; padding: 10px; }
        """)
        
        dlg_layout = QVBoxLayout(dialog)
        lbl_tip = QLabel(f'🎯 {name} - TOP{len(results)} (💡 提示：双击或选中后按回车即可切换至该股票)')
        lbl_tip.setAlignment(Qt.AlignCenter)
        dlg_layout.addWidget(lbl_tip)
        
        tbl = QTableWidget()
        tbl.setColumnCount(4)
        tbl.setHorizontalHeaderLabels(['股票名称', '股票代码', '综合评分', '最新价'])
        tbl.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        tbl.setSelectionBehavior(QAbstractItemView.SelectRows)
        tbl.setSelectionMode(QAbstractItemView.SingleSelection)
        tbl.setEditTriggers(QAbstractItemView.NoEditTriggers) # 禁止编辑
        
        tbl.setRowCount(len(results))
        for i, r in enumerate(results):
            nm = self.stock_pool.get(r['ts_code'], r['ts_code'])
            tbl.setItem(i, 0, QTableWidgetItem(nm))
            tbl.setItem(i, 1, QTableWidgetItem(r['ts_code']))
            
            # 评分高亮
            score_item = QTableWidgetItem(str(r['score']))
            score_item.setForeground(QColor('#dcdcaa')) # 金色
            tbl.setItem(i, 2, score_item)
            
            tbl.setItem(i, 3, QTableWidgetItem(str(r['close'])))
            
            # 居中显示
            for j in range(4):
                tbl.item(i, j).setTextAlignment(Qt.AlignCenter)
                
        dlg_layout.addWidget(tbl)
        
        # 【核心交互】定义选中股票后的处理函数
        def on_select():
            selected_rows = tbl.selectionModel().selectedRows()
            if not selected_rows:
                return
            row_idx = selected_rows[0].row()
            selected_tc = results[row_idx]['ts_code']
            
            # 1. 切换主界面的下拉框
            for i in range(self.cmb_stock.count()):
                if self.cmb_stock.itemData(i) == selected_tc:
                    self.cmb_stock.setCurrentIndex(i)
                    break
                    
            # 2. 关闭弹窗
            dialog.accept()

        # 绑定双击事件和回车事件
        tbl.doubleClicked.connect(on_select)
        
        # 添加一个确认按钮（兼容不习惯双击的用户）
        btn_ok = QPushButton('✅ 确认切换至选中股票')
        btn_ok.setStyleSheet("background: #0e639c; padding: 10px; font-size: 14px; font-weight: bold; border-radius: 4px;")
        btn_ok.clicked.connect(on_select)
        dlg_layout.addWidget(btn_ok)
        
        # 显示弹窗（阻塞主界面，直到关闭）
        dialog.exec_()
        
        self.statusBar().showMessage(f'✅ 选出 {len(results)} 只优质股票，请在弹窗中选择')

    def _run_timing(self):
        tc = self.cmb_stock.currentData()
        if not tc or tc not in self.data_cache:
            QMessageBox.warning(self, '提示', '请先选择股票！'); return
        df = self.data_cache[tc]
        nm = self.stock_pool.get(tc, tc)
        idx = self.cmb_timing.currentIndex()
        sig_df = TimingStrategy.ma_cross(df) if idx == 0 else TimingStrategy.macd(df)
        self.current_signals[tc] = sig_df

        risk_lines = self._get_risk_lines(tc)
        use_macd = (idx == 1)
        self.canvas.plot(df, name=f'{nm} ({tc})', signals_df=sig_df,
            risk_lines=risk_lines, use_macd=use_macd)

        bc = int(sig_df['buy_signal'].sum())
        sc = int(sig_df['sell_signal'].sum())
        self.statusBar().showMessage(f'✅ {nm} 择时完成 | 买入信号:{bc} 卖出信号:{sc}')

    def _exec_buy(self):
        tc = self.cmb_stock.currentData()
        if not tc or tc not in self.data_cache:
            QMessageBox.warning(self, '提示', '请先选择股票！'); return
        df = self.data_cache[tc]
        nm = self.stock_pool.get(tc, tc)
        price = float(df['close'].iloc[-1])
        date = str(df['trade_date'].iloc[-1])[:10] if 'trade_date' in df.columns else str(df.index[-1])[:10]
        
        self.account.tp_pct = self.spn_tp.value()
        self.account.sl_pct = self.spn_sl.value()
        ConfigManager.save_env({
            'tp': self.spn_tp.value(), 'sl': self.spn_sl.value(),
            'capital': self.account.initial_capital,
            'start': self.dt_start.date().toString('yyyy-MM-dd'),
            'end': self.dt_end.date().toString('yyyy-MM-dd')
        })
        
        # 【修改】读取用户手动输入的股数
        qty = self.spn_qty.value()
        if qty < 100 or qty % 100 != 0:
            QMessageBox.warning(self, '提示', '买入数量必须是100的整数倍！'); return
            
        cost = price * qty
        if cost > self.account.balance:
            QMessageBox.warning(self, '提示', f'资金不足！\n需: ¥{cost:,.0f}\n可用: ¥{self.account.balance:,.0f}'); return

        ok, msg = self.account.buy(tc, nm, price, qty, date)
        if ok:
            self._refresh_account()
            self._run_timing()
            QMessageBox.information(self, '买入结果', msg)

    def _exec_sell(self):
        tc = self.cmb_stock.currentData()
        if not tc:
            QMessageBox.warning(self, '提示', '请先选择股票！'); return
        if tc not in self.account.positions:
            QMessageBox.warning(self, '提示', '没有该股票持仓！'); return
        if tc not in self.data_cache:
            QMessageBox.warning(self, '提示', '请先初始化数据！'); return
        
        df = self.data_cache[tc]
        nm = self.stock_pool.get(tc, tc)
        cp = float(df['close'].iloc[-1])
        date = str(df['trade_date'].iloc[-1])[:10] if 'trade_date' in df.columns else str(df.index[-1])[:10]
        
        self.account.tp_pct = self.spn_tp.value()
        self.account.sl_pct = self.spn_sl.value()
        
        triggered, rtype = self.account.check_risk(tc, cp)
        note = rtype if triggered else '手动卖出'
        
        if not triggered:
            reply = QMessageBox.question(self, '风控提示', 
                f'当前未触发止盈({self.spn_tp.value()*100:.0f}%)/止损({self.spn_sl.value()*100:.0f}%)\n确定手动卖出吗？',
                QMessageBox.Yes | QMessageBox.No)
            if reply != QMessageBox.Yes: return
        
        # 【修改】读取用户输入的股数，并校验是否超卖
        qty = self.spn_qty.value()
        hold_qty = self.account.positions[tc]['qty']
        if qty > hold_qty:
            QMessageBox.warning(self, '提示', f'持仓不足！\n当前持有: {hold_qty}股\n输入卖出: {qty}股'); return

        ok, msg = self.account.sell(tc, nm, cp, qty, date, note)
        if ok:
            self._refresh_account()
            self._run_timing()
            QMessageBox.information(self, '卖出结果', msg)

    # 【新增】快捷设置半仓
    def _set_half_pos(self):
        tc = self.cmb_stock.currentData()
        if not tc or tc not in self.data_cache: return
        price = float(self.data_cache[tc]['close'].iloc[-1])
        if price <= 0: return
        max_qty = int(self.account.balance / price)
        half_qty = (max_qty // 2) // 100 * 100
        self.spn_qty.setValue(max(100, half_qty))

    # 【新增】快捷设置全仓（智能判断买入还是卖出）
    def _set_all_pos(self):
        tc = self.cmb_stock.currentData()
        if not tc or tc not in self.data_cache: return
        price = float(self.data_cache[tc]['close'].iloc[-1])
        if price <= 0: return
        
        if tc in self.account.positions:
            # 已持有：全仓 = 卖出全部持仓
            self.spn_qty.setValue(self.account.positions[tc]['qty'])
        else:
            # 未持有：全仓 = 用光所有可用资金买入
            max_qty = int(self.account.balance / price) // 100 * 100
            self.spn_qty.setValue(max(100, max_qty))

    def _on_hold_changed(self, idx):
        tc = self.cmb_hold.currentData()
        if tc and tc in self.stock_pool:
            # 切换到该股票
            for i in range(self.cmb_stock.count()):
                if self.cmb_stock.itemData(i) == tc:
                    self.cmb_stock.setCurrentIndex(i)
                    break

    def _refresh_account(self):
        s = self.account.get_summary()
        self.lbl_bal.setText(f"¥{s['balance']:,.0f}")
        self.lbl_total.setText(f"¥{s['total']:,.0f}")
        pnl = s['profit']
        self.lbl_pnl.setText(f"¥{pnl:+,.0f}")
        self.lbl_pnl.setObjectName('lbl_profit_pos' if pnl >= 0 else 'lbl_profit_neg')
        self.lbl_pnl.setStyleSheet(f"color: {'#f44747' if pnl >= 0 else '#6a9955'}; font-size:13px; font-weight:bold;")

        # 刷新持仓下拉
        self.cmb_hold.blockSignals(True)
        self.cmb_hold.clear()
        if not self.account.positions:
            self.cmb_hold.addItem('-- 无持仓 --')
        else:
            for tc, pos in self.account.positions.items():
                nm = pos.get('name', self.stock_pool.get(tc, tc))
                cur_p = 0
                if tc in self.data_cache and not self.data_cache[tc].empty:
                    cur_p = float(self.data_cache[tc]['close'].iloc[-1])
                pnl_pct = ((cur_p - pos['avg']) / pos['avg'] * 100) if cur_p > 0 else 0
                color_emoji = '🔴' if pnl_pct >= 0 else '🟢'
                self.cmb_hold.addItem(
                    f'{color_emoji} {nm} | {pos["qty"]}股 | 均价:{pos["avg"]:.2f} | 盈亏:{pnl_pct:+.1f}%',
                    tc)
        self.cmb_hold.blockSignals(False)

    def _refresh_current_chart(self):
        """刷新当前图表（含风控线更新）"""
        tc = self.cmb_stock.currentData()
        if tc and tc in self.data_cache:
            df = self.data_cache[tc]
            nm = self.stock_pool.get(tc, tc)
            sig_df = self.current_signals.get(tc, None)
            risk_lines = self._get_risk_lines(tc)
            idx = self.cmb_timing.currentIndex()
            use_macd = (idx == 1)
            self.canvas.plot(df, name=f'{nm} ({tc})', signals_df=sig_df,
                risk_lines=risk_lines, use_macd=use_macd)


# ==================== 程序入口 ====================
if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setFont(QFont('Microsoft YaHei', 10))
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())