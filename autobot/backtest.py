def run_backtest(df, cfg):
    strat = TripleTFStrategy(cfg)
    risk = RiskManager(cfg)
    equity = cfg["backtest"]["initial_capital"]
    fee = cfg["backtest"].get("fee_pct", 0)
    pos_qty = 0.0
    entry = 0.0
    trades = []

    for ts, row in df.iterrows():
        if pos_qty == 0:
            sig = strat.on_bar(row)
            if sig:
                qty = risk.position_size(equity, row["close"], sig["sl"])
                if qty > 0:
                    pos_qty, entry, sl, tp = qty, row["close"], sig["sl"], sig["tp"]
                    trades.append({"ts": ts, "type": "BUY", "price": entry, "qty": qty})
        else:
            if row["close"] <= sl or row["close"] >= tp:
                pnl = pos_qty * (row["close"] - entry)
                equity += pnl - abs(entry * pos_qty) * fee
                trades.append({"ts": ts, "type": "SELL", "price": row["close"], "qty": pos_qty, "pnl": pnl})
                pos_qty, entry = 0.0, 0.0
    return trades, equity - cfg["backtest"]["initial_capital"], equity