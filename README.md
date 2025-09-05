# lambda_t — Semana 1 (Skeleton)

## Rodando
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python main.py --symbol AAPL --start 2019-01-01 --end 2024-12-31 --timeframe 1d   --ma_fast 20 --ma_slow 50 --cash 10000 --commission 0.001 --slippage 0.0005   --size_pct 0.10 --price_field adjclose
```
**Defaults**: `AAPL`, `adjclose` como preço, `SMA(20/50)`, caixa 10k, comissão 0.1%, slippage 0.05%, 10% por trade.

## Saídas (em `reports/`)
- `backtest_summary.csv`: start/end value, total_return, CAGR, max_drawdown, Sharpe (diário), num_days
- `equity_curve.csv`: curva de capital (por data)
- `ma_cross_trades.csv`: trades fechados (datetime, pnl, pnlcomm, price)
- `plot_ma_cross.png`: preço + SMAs + sinais
- `run_meta.json`: parâmetros usados, versões de libs, timestamp, caminhos dos arquivos

## Notas
- Se `data/<SYMBOL>.csv` não existir, o loader tentará baixar CSV diário do **Stooq**. Você pode também prover um CSV próprio com: `Date,Open,High,Low,Close,Adj Close,Volume`.
- Semente global em `utils/seed.py` para melhorar reprodutibilidade.
