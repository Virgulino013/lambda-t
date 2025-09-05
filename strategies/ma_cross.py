import backtrader as bt

class SMACrossStrategy(bt.Strategy):
    params = dict(
        sma_fast=20,
        sma_slow=50,
        stake_pct=0.10,  # 10% of available cash
    )

    def __init__(self):
        self.sma_fast = bt.indicators.SMA(self.data.close, period=self.p.sma_fast)
        self.sma_slow = bt.indicators.SMA(self.data.close, period=self.p.sma_slow)
        self.crossover = bt.indicators.CrossOver(self.sma_fast, self.sma_slow)

        self.trade_log = []
        self.order_log = []
        self._order = None

    def log(self, txt):
        dt = self.datas[0].datetime.date(0)
        print(f"{dt}: {txt}")

    def notify_order(self, order):
        if order.status in [order.Submitted, order.Accepted]:
            return
        if order.status in [order.Completed]:
            side = "BUY" if order.isbuy() else "SELL"
            self.order_log.append(dict(
                datetime=self.data.datetime.datetime(0),
                side=side,
                price=order.executed.price,
                size=order.executed.size,
                value=order.executed.value,
                commission=order.executed.comm,
            ))
            self.log(f"ORDER {side} EXECUTED, Price: {order.executed.price:.2f}, Size: {order.executed.size:.4f}, Comm: {order.executed.comm:.2f}")
        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            self.log("Order Canceled/Margin/Rejected")
        self._order = None

    def notify_trade(self, trade):
        if trade.isclosed:
            self.trade_log.append(dict(
                datetime=self.data.datetime.datetime(0),
                pnl=trade.pnl,
                pnlcomm=trade.pnlcomm,
                price=self.data.close[0],
            ))
            self.log(f"TRADE CLOSED, GROSS PnL: {trade.pnl:.2f}, NET PnL: {trade.pnlcomm:.2f}")

    def next(self):
        if self._order:
            return
        if not self.position:
            if self.crossover[0] > 0:
                cash = self.broker.get_cash()
                stake_value = cash * self.p.stake_pct
                size = stake_value / max(self.data.close[0], 1e-9)
                self._order = self.buy(size=size)
        else:
            if self.crossover[0] < 0:
                self._order = self.sell(size=self.position.size)
