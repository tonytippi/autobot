import asyncio
import pandas as pd
import pandas_ta as ta

from .settings import CFG
from .exchange import Exchange
from .data import candles_to_df, add_indicators, add_ema, align_timeframes
from .strategy import TripleTFStrategy
from .risk import RiskManager
from .backtest import run_backtest

async def load_data(ex, symbol, tf, limit=1500):
    raw = await ex.ccxt.fetch_ohlcv(symbol, timeframe=tf, limit=limit)
    return candles_to_df(raw)

async def main():
    ex = Exchange()
    symbol = CFG["symbol"]
    tf_low  = CFG["timeframes"]["low"]
    tf_mid  = CFG["timeframes"]["mid"]
    tf_high = CFG["timeframes"]["high"]

    p = CFG["strategy"]["params"]

    # 1) tải dữ liệu
    low  = await load_data(ex, symbol, tf_low,  1500)
    mid  = await load_data(ex, symbol, tf_mid,  1500)
    high = await load_data(ex, symbol, tf_high, 1500)

    # 2) tính chỉ báo
    low  = add_indicators(low, CFG)
    mid  = add_indicators(mid, CFG)
    high = add_ema(high, p["ema_high_period"], "ema_high")

    # ATR trên khung 5m để làm SL động
    low["ATRr_14"] = ta.atr(low["high"], low["low"], low["close"], length=CFG["risk"]["atr_period"])

    # 3) align 15m/1h về trục thời gian 5m
    df = align_timeframes(low, mid, high).dropna()

    # 4) chạy backtest
    trades, pnl, equity = run_backtest(df, CFG)

    # 5) in kết quả + lưu file
    print(f"Trades: {len(trades)} | PnL: {pnl:.2f} | Final equity: {equity:.2f}")
    res = pd.DataFrame(trades)
    res.to_csv("backtest_trades.csv", index=False)
    print("Đã lưu chi tiết lệnh: backtest_trades.csv")

if __name__ == "__main__":
    asyncio.run(main())
