class RiskManager:
    def __init__(self, cfg):
        self.cfg = cfg

    def position_size(self, equity, entry_price, stop_price):
        risk_usd = equity * self.cfg["risk"]["risk_per_trade_pct"]
        stop_dist = max(1e-8, entry_price - stop_price)
        qty = risk_usd / stop_dist
        max_pos = self.cfg["risk"]["max_position_usd"] / entry_price
        return max(0, min(qty, max_pos))