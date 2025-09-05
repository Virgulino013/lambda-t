from __future__ import annotations
import argparse
from pathlib import Path
from utils.logger import setup_logger
from utils.seed import set_global_seed
from simulator.data_loader import load_csv_or_download
from simulator.backtest import run_backtest

def parse_args():
    p = argparse.ArgumentParser(description="lambda T - Week 1 Backtest Runner")
    p.add_argument("--symbol", type=str, default="AAPL", help="Ticker symbol (default: AAPL)")
    p.add_argument("--start", type=str, default="2019-01-01", help="Start date YYYY-MM-DD")
    p.add_argument("--end", type=str, default="2024-12-31", help="End date YYYY-MM-DD")
    p.add_argument("--timeframe", type=str, default="1d", help="Timeframe (currently only 1d)")
    p.add_argument("--cash", type=float, default=10_000.0, help="Initial cash")
    p.add_argument("--commission", type=float, default=0.001, help="Commission (0.001 = 0.1%)")
    p.add_argument("--slippage", type=float, default=0.0005, help="Slippage percent (0.0005 = 0.05%)")
    p.add_argument("--size_pct", type=float, default=0.10, help="Position size as fraction of cash")
    p.add_argument("--ma_fast", type=int, default=20, help="Fast SMA period")
    p.add_argument("--ma_slow", type=int, default=50, help="Slow SMA period")
    p.add_argument("--price_field", type=str, default="adjclose", help="Price field to use as Close (adjclose|close)")
    return p.parse_args()

def main():
    args = parse_args()
    set_global_seed(42)
    logger = setup_logger()

    for d in ["data", "reports", "models", "dashboards", "notebooks", "strategies", "simulator", "utils"]:
        Path(d).mkdir(exist_ok=True, parents=True)

    try:
        logger.info(f"Loading data for {args.symbol} from {args.start} to {args.end}")
        df = load_csv_or_download(args.symbol, args.start, args.end, data_dir="data")

        logger.info("Running backtest (SMA crossover)")
        result = run_backtest(
            df=df,
            symbol=args.symbol,
            cash=args.cash,
            commission=args.commission,
            slippage_perc=args.slippage,
            stake_pct=args.size_pct,
            sma_fast=args.ma_fast,
            sma_slow=args.ma_slow,
            price_field=args.price_field,
            reports_dir="reports",
        )

        logger.info(f"Backtest complete. Summary: {result.summary_path}")
        logger.info(f"Equity curve: {result.equity_curve_path}")
        logger.info(f"Trades: {result.trades_path}")
        logger.info(f"Plot: {result.plot_path}")
        logger.info(f"Metadata: {result.meta_path}")
        print("\n=== Outputs ===")
        print(f"Summary CSV: {result.summary_path}")
        print(f"Equity CSV:  {result.equity_curve_path}")
        print(f"Trades CSV:  {result.trades_path}")
        print(f"Plot:        {result.plot_path}")
        print(f"Run meta:    {result.meta_path}")
    except Exception as e:
        logger.exception(f"Run failed: {e}")
        print("Run failed. Check reports/run.log for details.")

if __name__ == "__main__":
    main()
