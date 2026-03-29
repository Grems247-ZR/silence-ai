"""
data_source_manager.py
数据源统一管理模块 - 优化版，减少重复登录
"""

import os
import json
import time
import logging
import hashlib
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path

logger = logging.getLogger(__name__)

# 设置日志级别，减少输出
logging.getLogger().setLevel(logging.WARNING)

# ─────────────────────────────────────────────
# 路径配置
# ─────────────────────────────────────────────
BASE_DIR = Path(__file__).parent.parent
CACHE_DIR = BASE_DIR / "cache"
STOCK_LIST_FILE = CACHE_DIR / "stock_list.json"
KLINE_CACHE_DIR = CACHE_DIR / "kline"
CACHE_DIR.mkdir(exist_ok=True)
KLINE_CACHE_DIR.mkdir(exist_ok=True)


class BaostockSession:
    """Baostock 会话管理 - 复用登录会话"""
    _instance = None
    _logged_in = False
    _login_time = 0
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def login(self):
        """登录（如果未登录或会话过期）"""
        now = time.time()
        # 如果已登录且未超过5分钟，直接返回
        if self._logged_in and (now - self._login_time) < 300:
            return True
        
        try:
            import baostock as bs
            # 先登出
            try:
                bs.logout()
            except:
                pass
            
            # 重新登录
            lg = bs.login()
            if lg.error_code == "0":
                self._logged_in = True
                self._login_time = now
                return True
            else:
                return False
        except:
            return False
    
    def logout(self):
        """登出"""
        try:
            import baostock as bs
            bs.logout()
        except:
            pass
        self._logged_in = False
    
    def __del__(self):
        try:
            self.logout()
        except:
            pass


class StockListManager:
    """管理 A 股代码 ↔ 名称映射"""
    
    CACHE_EXPIRE_DAYS = 7

    def __init__(self):
        self._data: dict[str, str] = {}
        self._loaded = False

    def get_name(self, code: str) -> str:
        self._ensure_loaded()
        return self._data.get(self._normalize(code), f"股票{code}")

    def get_all(self) -> dict[str, str]:
        self._ensure_loaded()
        return dict(self._data)

    def search(self, keyword: str) -> list[dict]:
        self._ensure_loaded()
        kw = keyword.upper()
        return [
            {"code": c, "name": n}
            for c, n in self._data.items()
            if kw in c or kw in n
        ][:50]

    def refresh(self) -> bool:
        success = self._fetch_from_akshare()
        if not success:
            success = self._fetch_from_baostock()
        return success

    def _ensure_loaded(self):
        if self._loaded:
            return
        if self._load_cache():
            return
        if not self.refresh():
            pass
        self._loaded = True

    def _normalize(self, code: str) -> str:
        return code.replace("sh", "").replace("sz", "").replace(".", "").zfill(6)[-6:]

    def _load_cache(self) -> bool:
        if not STOCK_LIST_FILE.exists():
            return False
        try:
            with open(STOCK_LIST_FILE, "r", encoding="utf-8") as f:
                obj = json.load(f)
            updated_at = datetime.fromisoformat(obj["updated_at"])
            if datetime.now() - updated_at > timedelta(days=self.CACHE_EXPIRE_DAYS):
                return False
            self._data = obj["data"]
            self._loaded = True
            return True
        except Exception:
            return False

    def _save_cache(self):
        obj = {"updated_at": datetime.now().isoformat(), "data": self._data}
        with open(STOCK_LIST_FILE, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)

    def _fetch_from_akshare(self) -> bool:
        try:
            import akshare as ak
            df = ak.stock_info_a_code_name()
            if df is None or df.empty:
                return False
            self._data = dict(zip(df["code"].astype(str).str.zfill(6), df["name"]))
            self._loaded = True
            self._save_cache()
            return True
        except Exception:
            return False

    def _fetch_from_baostock(self) -> bool:
        try:
            import baostock as bs
            session = BaostockSession()
            if not session.login():
                return False
            
            rs = bs.query_stock_basic()
            rows = []
            while rs.error_code == "0" and rs.next():
                rows.append(rs.get_row_data())
            
            if not rows:
                return False
            
            df = pd.DataFrame(rows, columns=rs.fields)
            df["pure_code"] = df["code"].str.split(".").str[1].str.zfill(6)
            self._data = dict(zip(df["pure_code"], df["code_name"]))
            self._loaded = True
            self._save_cache()
            return True
        except Exception:
            return False


class KlineDataManager:
    """K 线数据管理"""
    
    PERIOD_MAP_BS = {"d": "d", "w": "w", "m": "m"}

    def __init__(self, stock_list: StockListManager):
        self.stock_list = stock_list

    def get_kline(self, code: str, period: str = "d", count: int = 300) -> list[dict]:
        code = self._normalize(code)
        cache_key = f"{code}_{period}"
        
        cached = self._load_kline_cache(cache_key)
        if cached is not None and len(cached) >= count:
            return cached[-count:]
        
        df = self._fetch_baostock(code, period, count + 50)
        if df is not None and not df.empty:
            self._save_kline_cache(cache_key, df)
            return self._df_to_list(df)[-count:]
        
        return self._generate_simulated(code, count)

    def get_realtime_quotes(self, codes: list[str]) -> list[dict]:
        result = self._fetch_realtime_akshare(codes)
        if result:
            return result
        return self._generate_realtime_simulated(codes)

    def _fetch_baostock(self, code: str, period: str, count: int) -> pd.DataFrame | None:
        if period not in self.PERIOD_MAP_BS:
            return None
        try:
            import baostock as bs
            session = BaostockSession()
            if not session.login():
                return None
            
            bs_period = self.PERIOD_MAP_BS[period]
            bs_code = self._to_bs_code(code)
            end_date = datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.now() - timedelta(days=count * 2)).strftime("%Y-%m-%d")
            
            fields = "date,open,high,low,close,volume,amount,pctChg"
            rs = bs.query_history_k_data_plus(
                bs_code, fields,
                start_date=start_date, end_date=end_date,
                frequency=bs_period, adjustflag="3"
            )
            rows = []
            while rs.error_code == "0" and rs.next():
                rows.append(rs.get_row_data())
            
            if not rows:
                return None
            
            df = pd.DataFrame(rows, columns=rs.fields)
            df = df.replace("", np.nan).dropna(subset=["open", "close"])
            for col in ["open", "high", "low", "close", "volume", "amount"]:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors="coerce")
            if "pctChg" in df.columns:
                df.rename(columns={"pctChg": "pct_chg"}, inplace=True)
                df["pct_chg"] = pd.to_numeric(df["pct_chg"], errors="coerce")
            df = df.dropna(subset=["open", "close"]).reset_index(drop=True)
            return df
        except Exception:
            return None

    def _fetch_realtime_akshare(self, codes: list[str]) -> list[dict] | None:
        try:
            import akshare as ak
            df = ak.stock_zh_a_spot_em()
            if df is None or df.empty:
                return None
            col_map = {"代码": "code", "名称": "name", "最新价": "price", "涨跌幅": "pct_chg", "成交额": "amount"}
            df.rename(columns=col_map, inplace=True)
            df["code"] = df["code"].astype(str).str.zfill(6)
            need = set(codes)
            sub = df[df["code"].isin(need)] if need else df
            return sub.to_dict("records")
        except Exception:
            return None

    def _load_kline_cache(self, key: str) -> list[dict] | None:
        path = KLINE_CACHE_DIR / f"{key}.csv"
        if not path.exists():
            return None
        try:
            df = pd.read_csv(path)
            return df.to_dict("records")
        except Exception:
            return None

    def _save_kline_cache(self, key: str, df: pd.DataFrame):
        try:
            path = KLINE_CACHE_DIR / f"{key}.csv"
            df.to_csv(path, index=False)
        except Exception:
            pass

    def _normalize(self, code: str) -> str:
        return code.replace("sh", "").replace("sz", "").replace(".", "").zfill(6)[-6:]

    def _to_bs_code(self, code: str) -> str:
        if code.startswith(("6", "9")):
            return f"sh.{code}"
        return f"sz.{code}"

    def _df_to_list(self, df: pd.DataFrame) -> list[dict]:
        df = df.copy()
        if "date" not in df.columns and "Date" in df.columns:
            df.rename(columns={"Date": "date"}, inplace=True)
        df["date"] = df["date"].astype(str)
        return df.to_dict("records")

    def _generate_simulated(self, code: str, count: int) -> list[dict]:
        seed = int(hashlib.md5(code.encode()).hexdigest()[:8], 16) % 100000
        rng = np.random.default_rng(seed)
        base_price = 5 + (seed % 200)
        dates = pd.bdate_range(end=datetime.now(), periods=count).strftime("%Y-%m-%d").tolist()
        prices = [base_price]
        for _ in range(count - 1):
            prices.append(max(0.5, prices[-1] * (1 + rng.normal(0, 0.015))))
        result = []
        for i, (d, c) in enumerate(zip(dates, prices)):
            o = c * (1 + rng.uniform(-0.01, 0.01))
            h = max(o, c) * (1 + rng.uniform(0, 0.02))
            l = min(o, c) * (1 - rng.uniform(0, 0.02))
            vol = int(rng.uniform(1e6, 5e7))
            prev_c = prices[i - 1] if i > 0 else c
            result.append({
                "date": d, "open": round(o, 2), "high": round(h, 2),
                "low": round(l, 2), "close": round(c, 2),
                "volume": vol, "amount": round(vol * c, 0),
                "pct_chg": round((c / prev_c - 1) * 100, 2)
            })
        return result

    def _generate_realtime_simulated(self, codes: list[str]) -> list[dict]:
        result = []
        for code in codes:
            seed = int(hashlib.md5(code.encode()).hexdigest()[:8], 16) % 100000
            rng = np.random.default_rng(seed + int(time.time() // 30))
            price = round(5 + (seed % 200) * (1 + rng.normal(0, 0.015)), 2)
            pct = round(rng.uniform(-5, 5), 2)
            result.append({
                "code": code,
                "name": self.stock_list.get_name(code),
                "price": max(0.1, price),
                "pct_chg": pct,
                "volume": int(rng.uniform(1e6, 5e7)),
                "amount": round(price * rng.uniform(1e6, 5e7), 0),
            })
        return result


class DataSourceManager:
    """统一数据入口"""

    def __init__(self):
        self._stock_list = StockListManager()
        self._kline = KlineDataManager(self._stock_list)

    def get_stock_name(self, code: str) -> str:
        return self._stock_list.get_name(code)

    def get_all_stocks(self) -> dict[str, str]:
        return self._stock_list.get_all()

    def search_stocks(self, keyword: str) -> list[dict]:
        return self._stock_list.search(keyword)

    def refresh_stock_list(self) -> bool:
        return self._stock_list.refresh()

    def get_kline(self, code: str, period: str = "d", count: int = 300) -> list[dict]:
        return self._kline.get_kline(code, period, count)

    def get_realtime_quotes(self, codes: list[str]) -> list[dict]:
        return self._kline.get_realtime_quotes(codes)

    def screen_stocks(self, min_pct: float = -10, max_pct: float = 10, min_amount: float = 1e7, top_n: int = 100) -> list[dict]:
        all_codes = list(self.get_all_stocks().keys())[:500]
        quotes = self.get_realtime_quotes(all_codes)
        filtered = [q for q in quotes if min_pct <= q.get("pct_chg", 0) <= max_pct and q.get("amount", 0) >= min_amount]
        filtered.sort(key=lambda x: x.get("amount", 0), reverse=True)
        return filtered[:top_n]


# 全局单例
dsm = DataSourceManager()
