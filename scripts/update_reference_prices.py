#!/usr/bin/env python3
"""每日更新當沖練習模擬器的參考價（最近交易日收盤價）。

資料來源（公開、免金鑰、每日收盤統計，非即時行情）：
- 上市：臺灣證券交易所 OpenAPI STOCK_DAY_ALL
- 上櫃：證券櫃檯買賣中心 OpenAPI tpex_mainboard_daily_close_quotes

輸出 reference-prices.json，放在模擬器 HTML 同一個資料夾，
頁面開啟時只讀這個同站檔案，不會讓每位訪客各查一次行情，
也不會用到任何個人 API 金鑰額度。
"""
import argparse
import json
import sys
import urllib.request
from pathlib import Path

TWSE_URL = "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL"
TPEX_URL = "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes"


def roc_to_iso(date_str):
    """民國年月日字串（如 1151224）轉 ISO 日期（2026-12-24）。"""
    d = str(date_str).strip()
    if len(d) == 7 and d.isdigit():
        return f"{int(d[:3]) + 1911}-{d[3:5]}-{d[5:7]}"
    return d


def to_float(value):
    try:
        return float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "day-trade-simulator-reference-price/1.0"})
    with urllib.request.urlopen(req, timeout=60) as res:
        return json.loads(res.read().decode("utf-8"))


def parse_twse(rows):
    prices, dates = {}, []
    for row in rows:
        code = str(row.get("Code", "")).strip()
        close = to_float(row.get("ClosingPrice"))
        if not code or not close or close <= 0:
            continue
        date = roc_to_iso(row.get("Date", ""))
        dates.append(date)
        prices[code] = {
            "name": str(row.get("Name", "")).strip(),
            "close": close,
            "high": to_float(row.get("HighestPrice")),
            "low": to_float(row.get("LowestPrice")),
            "date": date,
        }
    return prices, max(dates) if dates else None


def parse_tpex(rows):
    prices, dates = {}, []
    for row in rows:
        code = str(row.get("SecuritiesCompanyCode", "")).strip()
        close = to_float(row.get("Close"))
        if not code or not close or close <= 0:
            continue
        date = roc_to_iso(row.get("Date", ""))
        dates.append(date)
        prices[code] = {
            "name": str(row.get("CompanyName", "")).strip(),
            "close": close,
            "high": to_float(row.get("High")),
            "low": to_float(row.get("Low")),
            "date": date,
        }
    return prices, max(dates) if dates else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="reference-prices.json")
    parser.add_argument("--input-twse", help="測試用：改讀本機 TWSE JSON 檔")
    parser.add_argument("--input-tpex", help="測試用：改讀本機 TPEx JSON 檔")
    args = parser.parse_args()

    twse_rows = (json.loads(Path(args.input_twse).read_text(encoding="utf-8"))
                 if args.input_twse else fetch_json(TWSE_URL))
    prices, twse_date = parse_twse(twse_rows)
    if len(prices) < 500:
        print(f"TWSE 資料異常：只取得 {len(prices)} 檔，保留舊檔不覆寫", file=sys.stderr)
        return 1

    # 上櫃抓不到時不讓整體失敗，上市資料照常更新
    try:
        tpex_rows = (json.loads(Path(args.input_tpex).read_text(encoding="utf-8"))
                     if args.input_tpex else fetch_json(TPEX_URL))
        tpex_prices, _ = parse_tpex(tpex_rows)
        for code, item in tpex_prices.items():
            prices.setdefault(code, item)
    except Exception as exc:  # noqa: BLE001
        print(f"TPEx 更新失敗（略過）：{exc}", file=sys.stderr)

    payload = {
        "date": twse_date,
        "source": "TWSE / TPEx OpenAPI 每日收盤統計（非即時行情）",
        "prices": dict(sorted(prices.items())),
    }
    Path(args.output).write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(f"已更新 {args.output}：{len(prices)} 檔，資料日期 {twse_date}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
