import logging
from datetime import date
from typing import List, Optional

from steps.base import Step
from fetchers.new_stock_fetcher import fetch_events_on


class FetchNewStockEvents(Step):
    """查今天可申购、今天上市的 A 股新股，两类混在一个列表里往下传。

    都没有就返回空列表，由通知步骤决定不发。
    """

    def __init__(self, today: Optional[date] = None):
        self.name = "FetchNewStockEvents"
        self._today = today

    async def process(self, items: list = ()) -> List:
        day = self._today or date.today()
        subscriptions, listings = await fetch_events_on(day)
        logging.info(f"[{self.name}] {day} 申购新股 {len(subscriptions)} 只，上市新股 {len(listings)} 只")
        return [*subscriptions, *listings]
