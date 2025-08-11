async def run_live():
    ex = Exchange()
    ex.set_keys(BINANCE_API_KEY, BINANCE_API_SECRET)
    symbol = CFG["symbol"]
    tf_low, tf_mid, tf_high = CFG["timeframes"].values()
    p = CFG["strategy"]["params"]

    while True:
        low = add_indicators(candles_to_df(await ex.ccxt.fetch_ohlcv(symbol, tf_low, limit=400)), CFG)
        mid = add_indicators(candles_to_df(await ex.ccxt.fetch_ohlcv(symbol, tf_mid, limit=400)), CFG)
        high = add_ema(candles_to_df(await ex.ccxt.fetch_ohlcv(symbol, tf_high, limit=400)), p["ema_high_period"], "ema_high")
        low["ATRr_14"] = ta.atr(low["high"], low["low"], low["close"], length=CFG["risk"]["atr_period"])

        df = align_timeframes(low, mid, high)
        sig = TripleTFStrategy(CFG).on_bar(df.iloc[-1].to_dict())
        if sig:
            qty = RiskManager(CFG).position_size(10000, df.iloc[-1]["close"], sig["sl"])
            if MODE == "live" and qty > 0:
                print(await Execution(ex, CFG).market_order(symbol, sig["side"], qty))
            else:
                print(f"[PAPER] {sig['side']} {qty} @ {df.iloc[-1]['close']} | SL {sig['sl']} TP {sig['tp']}")
        await asyncio.sleep(2)