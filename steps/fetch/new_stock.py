import logging
from datetime import date
from typing import List, Optional

import config.new_stock as new_stock_config
from steps.base import Step
from fetchers.new_stock_fetcher import fetch_subscriptions_on

BSE = "北交所"


class FetchNewStockSubscriptions(Step):
    """查今天可以申购的 A 股新股。

    默认不含北交所（NEW_STOCK_INCLUDE_BSE 打开才含）。没有就返回空列表，由通知步骤决定不发。
    """

    def __init__(self, today: Optional[date] = None, include_bse: Optional[bool] = None):
        self.name = "FetchNewStockSubscriptions"
        self._today = today
        self._include_bse = include_bse

    async def process(self, items: list = ()) -> List:
        day = self._today or date.today()
        include_bse = (
            new_stock_config.NEW_STOCK_INCLUDE_BSE if self._include_bse is None else self._include_bse
        )
        subscriptions = await fetch_subscriptions_on(day)
        if not include_bse:
            skipped = [s for s in subscriptions if s.exchange == BSE]
            subscriptions = [s for s in subscriptions if s.exchange != BSE]
            if skipped:
                logging.info(f"[{self.name}] 跳过北交所 {len(skipped)} 只: {[s.name for s in skipped]}")
        logging.info(f"[{self.name}] {day} 申购新股 {len(subscriptions)} 只")
        return subscriptions
