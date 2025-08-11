import pandas as pd
import pandas_ta as ta

def candles_to_df(raw):
    df = pd.DataFrame(raw, columns=["ts","open","high","low","close","volume"]) \
           .astype({"open":"float","high":"float","low":"float","close":"float","volume":"float"})
    df["datetime"] = pd.to_datetime(df["ts"], unit="ms", utc=True)
    df.set_index("datetime", inplace=True)
    return df

def add_indicators(df, cfg):
    p = cfg["strategy"]["params"]
    df["rsi"] = ta.rsi(df["close"], length=p["rsi_period"])
    macd = ta.macd(df["close"], fast=p["macd_fast"], slow=p["macd_slow"], signal=p["macd_signal"])
    df = pd.concat([df, macd], axis=1)
    return df

def add_ema(df, period, colname):
    df[colname] = ta.ema(df["close"], length=period)
    return df

def align_timeframes(low_df, mid_df, high_df):
    mid_cols = {c: f"mid_{c}" for c in ["MACD_12_26_9", "MACDs_12_26_9", "rsi"] if c in mid_df.columns}
    high_cols = {c: f"high_{c}" for c in ["ema_high"] if c in high_df.columns}
    mid_ff = mid_df.rename(columns=mid_cols).reindex(low_df.index, method="ffill")
    high_ff = high_df.rename(columns=high_cols).reindex(low_df.index, method="ffill")
    return pd.concat([low_df, mid_ff[list(mid_cols.values())], high_ff[list(high_cols.values())]], axis=1)