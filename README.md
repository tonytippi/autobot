# Spot Multi‑Timeframe Trading Bot — README

> Bot Spot dùng 3 timeframe (5m, 15m, 1h). Mục tiêu: xác nhận xu hướng đa khung, vào lệnh đúng hướng, kiểm soát rủi ro 0.5%/lệnh, TP 2%.

---

## 1) Tổng quan & Mục tiêu

* **Triết lý:** chỉ giao dịch khi **HTF trend** ủng hộ, **MTF momentum** xác nhận, **LTF trigger** kích hoạt. Tránh bắt đỉnh/đáy, hạn chế nhiễu.
* **Phạm vi:** Spot (long‑only). Có thể mở rộng futures/short sau.
* **Chế độ:** backtest → paper → live (testnet/real).

---

## 2) Kiến trúc hệ thống

```
Data (REST/WS) → Indicators → Strategy (Triple‑TF) → Risk (sizing/SL/TP)
→ Execution (Order Router) → Storage/Logs → Notify (tùy chọn)
```

**Thành phần chính:**

* `data.py`: lấy nến, tính chỉ báo (RSI/MACD/EMA/ATR), **align** 15m/1h về trục thời gian 5m.
* `strategy.py`: logic **TripleTFStrategy** (EMA200 1h + MACD 15m + RSI 5m + MACD 5m cắt lên).
* `risk.py`: position sizing = (equity × 0.5%) / (entry − SL), kèm `max_position_usd`.
* `backtest.py`: mô phỏng SL/TP, tính PnL sau phí.
* `main.py`: vòng lặp live/paper.
* `config.yaml`: cấu hình chuẩn hoá.

---

## 3) Thuật toán giao dịch (Triple‑TF)

**Inputs:** nến 5m/15m/1h, tham số trong `config.yaml`.

**Bộ lọc xu hướng (HTF — 1h):**

* Tính **EMA200** trên khung **1h**.
* **Trend Up** nếu Close hiện tại (đồng bộ về 5m) > EMA200\_1h.

**Động lượng (MTF — 15m):**

* Tính **MACD(12,26,9)** trên 15m.
* **Momentum OK** nếu `MACD > Signal`.

**Kích hoạt vào lệnh (LTF — 5m):**

* **RSI(14) ≤ 35** (quá bán nhẹ, kỳ vọng bật lên theo xu hướng).
* **MACD(5m) cắt lên**: `MACD > Signal` tại thời điểm kiểm tra.

**Điểm vào/ra:**

* **Entry:** giá close hiện tại trên 5m khi tất cả điều kiện thoả.
* **Stop‑Loss (SL):** mặc định **ATR(14) × 1.5** dưới entry; fallback 1% nếu thiếu ATR.
* **Take‑Profit (TP):** **+2%** từ entry.

**Không vào lệnh khi:** thiếu dữ liệu, trend up không thoả, momentum không thoả, hoặc trigger không thoả.

---

## 4) Quản trị rủi ro & kích thước lệnh

* **Rủi ro cố định mỗi lệnh:** `risk_per_trade_pct = 0.005` (0.5%).
* **Kích thước lệnh (qty)**:
  `qty = (equity × 0.5%) / (entry − SL)`  (long‑only).
* **Giới hạn tối đa:** `max_position_usd` (trần giá trị vị thế).
* **Phí & trượt giá:** cấu hình trong backtest (`fee_pct`), nên giả lập trượt giá khi live thật.

---

## 5) Luồng hoạt động

**Backtest**

1. Tải dữ liệu lịch sử 5m/15m/1h.
2. Tính chỉ báo; **align** mid/high xuống trục thời gian 5m.
3. Duyệt từng nến 5m: sinh tín hiệu → tính SL/TP → sizing → ghi lệnh → thoát khi chạm SL/TP.
4. Tổng hợp kết quả: PnL, WinRate, MaxDD, Equity Curve.

**Paper/Live**

1. Cứ mỗi chu kỳ (ví dụ 2s): fetch 3 timeframe.
2. Tính chỉ báo + align → lấy dòng mới nhất 5m.
3. Strategy sinh tín hiệu; Risk tính `qty`.
4. **MODE=live**: gửi market order; **MODE=paper**: in log.
5. Ghi log & (tuỳ chọn) gửi Telegram/Discord.

---

## 6) Giả mã (pseudocode)

```pseudo
loop:
  low  = indicators(fetch(symbol, 5m))
  mid  = indicators(fetch(symbol, 15m))
  high = ema(fetch(symbol, 1h), 200)
  low.ATR = ATR(low, 14)
  df = align(low, mid, high)

  row = df.last()
  if row.close > row.high_ema_high      # trend up 1h
     and row.mid_MACD > row.mid_MACDs   # momentum 15m
     and row.rsi <= 35                  # rsi trigger 5m
     and row.MACD > row.MACDs:          # macd cross 5m
        SL = row.close - ATR*1.5
        TP = row.close * 1.02
        qty = min( (equity*0.005)/(row.close - SL), max_position_usd/row.close )
        if qty > 0: send_order("buy", qty)
```

---

## 7) Cấu hình nhanh (`config.yaml`)

* `timeframes.low/mid/high`: `5m/15m/1h` (có thể thay đổi).
* `strategy.params.ema_high_period`: mặc định 200.
* `risk.take_profit_pct`: 0.02;
* `risk.stop_loss_method`: `atr`; `atr_period`: 14; `atr_mult`: 1.5.
* `risk.risk_per_trade_pct`: 0.005.

---

## 8) Chạy thử & triển khai

**Local**

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # thêm API nếu live
python -m autobot.main
```

**Docker**

```bash
docker build -t mtf-bot .
docker run --env-file .env mtf-bot
```

---

## 9) Đánh giá & giám sát

* **Backtest**: thêm các metric (Sharpe, Sortino, MaxDD, Calmar), vẽ equity curve.
* **Walk‑forward**: tránh overfit; dùng giai đoạn out‑of‑sample.
* **Giám sát**: log có cấu trúc, cảnh báo khi lỗi API/đơn từ chối/PNL bất thường.

---

## 10) Giới hạn & lưu ý quan trọng

* **Spot long‑only**: không bảo vệ khi thị trường down mạnh; cân nhắc dừng giao dịch khi trend yếu.
* **Chỉ báo trễ**: EMA/MACD là chỉ báo trễ; tránh kỳ vọng bắt đáy.
* **Latency & dữ liệu**: khác biệt giữa REST và WS; khi live thật nên dùng WS.
* **Phí & trượt giá** ảnh hưởng mạnh kết quả khung nhỏ.
* **Tuân thủ ToS sàn** và pháp luật sở tại; bảo mật API key (chỉ quyền cần thiết, IP whitelist nếu có).

---

## 11) Hướng mở rộng

* Trailing‑stop, partial take‑profit, time‑based exit.
* Thêm filter volatility (ATR percentile) & session filter.
* Multi‑symbol, portfolio engine, position sizing theo volatility targeting.
* Web UI (FastAPI + React), Telegram/Discord notifier.
* Tối ưu tham số với Optuna (kèm ràng buộc để tránh overfit).

---

## 12) Câu hỏi thường gặp (FAQ)

**Q:** Tại sao dùng RSI≤35 thay vì 30?
**A:** 35 giảm rủi ro lỡ nhịp trong trend up mạnh; nên backtest để xác nhận.

**Q:** Có nên đảo chiều/short?
**A:** Trong Spot, mặc định không. Có thể mở rộng futures (hedge/short) sau khi kiểm thử.

**Q:** Vì sao dùng EMA200 1h?
**A:** Là mốc xu hướng dài trung hạn phổ biến; dễ lọc nhiễu ở khung nhỏ.
