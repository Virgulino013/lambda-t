from __future__ import annotations
from pathlib import Path
import pandas as pd

def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    rename_map = {}
    for c in df.columns:
        lc = c.strip().lower()
        if lc == "date":
            rename_map[c] = "Date"
        elif lc == "open":
            rename_map[c] = "Open"
        elif lc == "high":
            rename_map[c] = "High"
        elif lc == "low":
            rename_map[c] = "Low"
        elif lc in {"close", "price"}:
            rename_map[c] = "Close"
        elif lc in {"adj close", "adj_close", "adjclose"}:
            rename_map[c] = "Adj Close"
        elif lc in {"volume", "vol"}:
            rename_map[c] = "Volume"
    df = df.rename(columns=rename_map)
    if "Adj Close" not in df.columns and "Close" in df.columns:
        df["Adj Close"] = df["Close"]
    present = [c for c in ["Date", "Open", "High", "Low", "Close", "Adj Close", "Volume"] if c in df.columns]
    return df[present]

def load_csv_or_download(symbol: str, start: str, end: str, data_dir: str = "data") -> pd.DataFrame:
    path = Path(data_dir) / f"{symbol.upper()}.csv"
    if path.exists():
        df = pd.read_csv(path)
    else:
        url = f"https://stooq.com/q/d/l/?s={symbol.lower()}&i=d"
        try:
            df = pd.read_csv(url)
            path.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(path, index=False)
        except Exception as e:
            raise RuntimeError(f"Could not load data for {symbol}. Place a CSV at {path}. Error: {e}")

    df = _normalize_columns(df)
    if "Date" not in df.columns:
        raise ValueError("Input data must contain a 'Date' column.")
    df["Date"] = pd.to_datetime(df["Date"]).dt.tz_localize(None)
    mask = (df["Date"] >= pd.to_datetime(start)) & (df["Date"] <= pd.to_datetime(end))
    df = df.loc[mask].sort_values("Date").reset_index(drop=True)
    if df.empty:
        raise ValueError("No data after filtering by date. Check your start/end.")
    return df

def to_backtrader_feed(df: pd.DataFrame, price_field: str = "adjclose"):
    import backtrader as bt
    pf = price_field.strip().lower()
    if pf in {"adjclose", "adj close", "adj_close"} and "Adj Close" in df.columns:
        base_close = "Adj Close"
    else:
        base_close = "Close" if "Close" in df.columns else None
    if base_close is None:
        raise ValueError("Could not find a price column to use as Close. Provide 'Close' or 'Adj Close'.")
    df_bt = df.copy()
    if base_close != "Close":
        df_bt["Close"] = df_bt[base_close]
    df_bt = df_bt.set_index("Date")
    data = bt.feeds.PandasData(
        dataname=df_bt,
        datetime=None,
        open="Open" if "Open" in df_bt.columns else None,
        high="High" if "High" in df_bt.columns else None,
        low="Low" if "Low" in df_bt.columns else None,
        close="Close",
        volume="Volume" if "Volume" in df_bt.columns else None,
        openinterest=None,
    )
    return data
