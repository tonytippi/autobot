class TripleTFStrategy:
    def __init__(self, cfg):
        self.p = cfg["strategy"]["params"]
        self.take_profit_pct = cfg["risk"]["take_profit_pct"]
        self.atr_mult = cfg["risk"]["atr_mult"]

    def on_bar(self, row):
        price = row["close"]
        # Xu hướng 1h
        trend_up = price > row.get("high_ema_high", 0)
        # Động lượng 15m
        mom_ok = row.get("mid_MACD_12_26_9", 0) > row.get("mid_MACDs_12_26_9", 0)
        # Trigger 5m
        trigger = row.get("rsi", 100) <= self.p["rsi_buy"] and row.get("MACD_12_26_9", 0) > row.get("MACDs_12_26_9", 0)

        if trend_up and mom_ok and trigger:
            atr = row.get("ATRr_14") or 0
            sl = price - atr * self.atr_mult if atr > 0 else price * 0.99
            tp = price * (1 + self.take_profit_pct)
            return {"side": "buy", "sl": sl, "tp": tp}
        return None