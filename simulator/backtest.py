from __future__ import annotations
from pathlib import Path
from dataclasses import dataclass
import math
import pandas as pd
import backtrader as bt
import matplotlib.pyplot as plt
import json, sys, platform, datetime

from strategies.ma_cross import SMACrossStrategy

class EquityCurve(bt.Analyzer):
    def start(self):
        self.values = []
    def next(self):
        self.values.append(self.strategy.broker.getvalue())
    def get_analysis(self):
        return self.values

@dataclass
class BacktestResult:
    summary_path: str
    equity_curve_path: str
    trades_path: str
    plot_path: str
    meta_path: str

def _compute_metrics(equity: pd.Series, daily_returns: pd.Series) -> dict:
    total_return = equity.iloc[-1] / equity.iloc[0] - 1.0
    days = len(equity)
    years = max(days / 252.0, 1e-9)
    cagr = (equity.iloc[-1] / max(equity.iloc[0], 1e-9)) ** (1 / years) - 1.0
    roll_max = equity.cummax()
    drawdown = equity / roll_max - 1.0
    max_dd = float(drawdown.min()) if len(drawdown) else 0.0
    sharpe = 0.0
    if daily_returns.std(ddof=0) > 0:
        import math as _m
        sharpe = _m.sqrt(252) * daily_returns.mean() / daily_returns.std(ddof=0)
    return {
        "start_value": float(equity.iloc[0]),
        "end_value": float(equity.iloc[-1]),
        "total_return": float(total_return),
        "cagr": float(cagr),
        "max_drawdown": float(max_dd),
        "sharpe_daily": float(sharpe),
        "num_days": int(days),
    }

def set_slippage_safe(cerebro: bt.Cerebro, slippage_perc: float) -> str:
    try:
        cerebro.broker.set_slippage_perc(perc=slippage_perc)
        return "broker.set_slippage_perc"
    except Exception:
        try:
            from backtrader import slippage as bt_slip
            cerebro.broker.set_slippage(bt_slip.SlipPerc(perc=slippage_perc))
            return "broker.set_slippage(SlipPerc)"
        except Exception:
            return "none"

def run_backtest(
    df: pd.DataFrame,
    symbol: str,
    cash: float = 10_000.0,
    commission: float = 0.001,
    slippage_perc: float = 0.0005,
    stake_pct: float = 0.10,
    sma_fast: int = 20,
    sma_slow: int = 50,
    price_field: str = "adjclose",
    reports_dir: str = "reports",
) -> BacktestResult:
    Path(reports_dir).mkdir(parents=True, exist_ok=True)

    cerebro = bt.Cerebro()
    from simulator.data_loader import to_backtrader_feed
    data = to_backtrader_feed(df, price_field=price_field)
    cerebro.adddata(data, name=symbol.upper())

    cerebro.broker.setcash(cash)
    cerebro.broker.setcommission(commission=commission)
    slip_method = set_slippage_safe(cerebro, slippage_perc=slippage_perc)

    cerebro.addstrategy(SMACrossStrategy, stake_pct=stake_pct, sma_fast=sma_fast, sma_slow=sma_slow)

    cerebro.addanalyzer(EquityCurve, _name='equity_curve')
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
    cerebro.addanalyzer(bt.analyzers.TimeReturn, _name='timereturn')

    results = cerebro.run()
    strat = results[0]

    eq_values = strat.analyzers.equity_curve.get_analysis()
    eq_index = df["Date"].iloc[-len(eq_values):] if len(eq_values) else df["Date"]
    eq_series = pd.Series(eq_values, index=eq_index).astype(float)
    eq_path = Path(reports_dir) / "equity_curve.csv"
    eq_series.to_csv(eq_path, header=["equity_value"])

    tr = strat.analyzers.timereturn.get_analysis()
    ret_series = pd.Series(tr).sort_index().reindex(eq_series.index).fillna(0.0)

    summary = _compute_metrics(eq_series, ret_series)
    summ_path = Path(reports_dir) / "backtest_summary.csv"
    pd.DataFrame([summary]).to_csv(summ_path, index=False)

    trades = getattr(strat, 'trade_log', [])
    trades_df = pd.DataFrame(trades) if trades else pd.DataFrame(columns=["datetime","pnl","pnlcomm","price"])
    trades_path = Path(reports_dir) / "ma_cross_trades.csv"
    trades_df.to_csv(trades_path, index=False)

    figs = cerebro.plot(style='candlestick', iplot=False, volume=False)
    fig = figs[0][0]
    plot_path = Path(reports_dir) / "plot_ma_cross.png"
    fig.savefig(plot_path, dpi=160, bbox_inches='tight')
    plt.close(fig)

    meta = {
        "timestamp": datetime.datetime.utcnow().replace(tzinfo=datetime.timezone.utc).isoformat(),
        "symbol": symbol,
        "cash": cash,
        "commission": commission,
        "slippage_perc": slippage_perc,
        "slippage_method": slip_method,
        "stake_pct": stake_pct,
        "sma_fast": sma_fast,
        "sma_slow": sma_slow,
        "price_field": price_field,
        "versions": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "pandas": pd.__version__,
            "backtrader": getattr(bt, "__version__", "unknown"),
            "matplotlib": getattr(plt, "__version__", "unknown"),
        },
        "files": {
            "summary_csv": str(summ_path),
            "equity_curve_csv": str(eq_path),
            "trades_csv": str(trades_path),
            "plot_png": str(plot_path),
        },
    }
    meta_path = Path(reports_dir) / "run_meta.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    return BacktestResult(
        summary_path=str(summ_path),
        equity_curve_path=str(eq_path),
        trades_path=str(trades_path),
        plot_path=str(plot_path),
        meta_path=str(meta_path),
    )
