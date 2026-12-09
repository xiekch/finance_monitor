import asyncio
from datetime import date

import pandas as pd

from fetchers.new_stock_fetcher import listings_on, subscriptions_on
from models.market import NewStockListing, NewStockSubscription
from steps.notify.new_stock import NewStockNotifyStep, format_new_stock_message
from tasks import TASK_REGISTRY
from config.schedule import TASK_SCHEDULE

TODAY = date(2026, 11, 23)


def _table():
    return pd.DataFrame([
        {   # 今天上市（Timestamp）
            "股票代码": "920067", "股票简称": "华晟智能", "交易所": "北京证券交易所",
            "板块": "北交所", "发行价格": 23.52, "发行市盈率": 13.88, "行业市盈率": 38.47,
            "发行总数": 1666.6667, "申购日期": "2026-11-11",
            "上市日期": pd.Timestamp("2026-11-23"),
        },
        {   # 今天上市（字符串日期，缺发行价）
            "股票代码": "688001", "股票简称": "测试科技", "交易所": "上海证券交易所",
            "板块": "科创板", "发行价格": float("nan"), "发行市盈率": None, "行业市盈率": None,
            "发行总数": None, "申购日期": pd.NaT, "上市日期": "2026-11-23",
        },
        {   # 别的日子上市
            "股票代码": "920309", "股票简称": "菊乐股份", "交易所": "北京证券交易所",
            "板块": "北交所", "发行价格": 31.92, "发行市盈率": 11.99, "行业市盈率": 19.4,
            "发行总数": 1175.0, "申购日期": "2026-11-04",
            "上市日期": pd.Timestamp("2026-11-17"),
        },
        {   # 还没排上市日
            "股票代码": "301661", "股票简称": "猎奇智能", "交易所": "深圳证券交易所",
            "板块": "非科创板", "发行价格": None, "发行市盈率": None, "行业市盈率": 36.92,
            "发行总数": 1375.0, "申购日期": "2026-11-26", "上市日期": pd.NaT,
        },
    ])


def test_listings_on_picks_only_today_sorted_by_symbol():
    result = listings_on(_table(), TODAY)
    assert [s.symbol for s in result] == ["688001", "920067"]
    first, second = result
    assert first.issue_price is None and first.subscribe_date is None
    assert first.exchange == "上交所"
    assert second.issue_price == 23.52
    assert second.subscribe_date == date(2026, 11, 11)


def test_listings_on_empty_or_none():
    assert listings_on(None, TODAY) == []
    assert listings_on(pd.DataFrame(), TODAY) == []
    assert listings_on(_table(), date(2026, 1, 1)) == []


def test_message_lists_every_stock_and_skips_missing_fields():
    text = format_new_stock_message([], listings_on(_table(), TODAY))
    assert "今日新股上市" in text and "今日新股申购" not in text
    assert "共 2 只" in text
    assert "测试科技" in text and "688001" in text
    assert "华晟智能" in text and "发行价 23.52 元" in text
    assert "行业 38.47" in text


def _subscribe_table():
    return pd.DataFrame([
        {   # 今天申购，发行价已公布
            "股票代码": "301661", "股票简称": "猎奇智能", "申购代码": "301661",
            "交易所": "深圳证券交易所", "板块": "非科创板", "发行总数": 1375.0,
            "顶格申购需配市值": 2.5, "申购上限": 2500, "发行价格": 97.53,
            "申购日期": "2026-11-26", "中签号公布日": "2026-11-30", "上市日期": pd.NaT,
            "发行市盈率": 31.3, "行业市盈率": 36.46,
        },
        {   # 今天申购，科创板申购代码和股票代码不同，发行价缺失
            "股票代码": "688845", "股票简称": "傲拓科技", "申购代码": "787845",
            "交易所": "上海证券交易所", "板块": "科创板", "发行总数": 3775.8334,
            "顶格申购需配市值": 9.0, "申购上限": 9000, "发行价格": float("nan"),
            "申购日期": pd.Timestamp("2026-11-26"), "中签号公布日": pd.NaT, "上市日期": None,
            "发行市盈率": None, "行业市盈率": None,
        },
        {   # 别的日子申购
            "股票代码": "301639", "股票简称": "优邦科技", "申购代码": "301639",
            "交易所": "深圳证券交易所", "板块": "非科创板", "发行总数": 2666.6667,
            "顶格申购需配市值": 6.5, "申购上限": 6500, "发行价格": None,
            "申购日期": "2026-12-10", "中签号公布日": "2026-12-14", "上市日期": pd.NaT,
            "发行市盈率": None, "行业市盈率": 52.39,
        },
    ])


SUBSCRIBE_DAY = date(2026, 11, 26)


def test_subscriptions_on_picks_only_that_day_sorted_by_symbol():
    result = subscriptions_on(_subscribe_table(), SUBSCRIBE_DAY)
    assert [s.symbol for s in result] == ["301661", "688845"]
    first, second = result
    assert first.issue_price == 97.53
    assert first.max_subscribe_shares == 2500
    assert first.required_market_value == 2.5
    assert first.result_date == date(2026, 11, 30)
    assert first.listing_date is None
    assert first.exchange == "深交所"
    assert second.subscribe_code == "787845"
    assert second.issue_price is None and second.result_date is None


def test_subscriptions_on_empty_or_none():
    assert subscriptions_on(None, SUBSCRIBE_DAY) == []
    assert subscriptions_on(pd.DataFrame(), SUBSCRIBE_DAY) == []
    assert subscriptions_on(_subscribe_table(), date(2026, 1, 1)) == []


def test_subscription_message_has_what_you_need_to_place_the_order():
    subs = subscriptions_on(_subscribe_table(), SUBSCRIBE_DAY)
    text = format_new_stock_message(subs, [])
    assert "今日新股申购（2026-11-26）共 2 只" in text
    assert "今日新股上市" not in text
    assert "猎奇智能" in text and "发行价 97.53 元" in text
    assert "申购上限 2500 股" in text and "顶格需配市值 2.5 万元" in text
    assert "中签号公布日 2026-11-30" in text
    assert "申购代码 787845" in text and "发行价未公布" in text
    assert "申购代码 301661" not in text  # 和股票代码相同就不重复


def test_message_puts_subscriptions_before_listings():
    subs = subscriptions_on(_subscribe_table(), SUBSCRIBE_DAY)
    listings = [NewStockListing(
        symbol="920319", name="天广实", exchange="北交所", board="北交所",
        listing_date=SUBSCRIBE_DAY,
    )]
    text = format_new_stock_message(subs, listings)
    assert text.index("今日新股申购") < text.index("今日新股上市")
    assert "天广实" in text


class _Notifier:
    def __init__(self):
        self.sent = []

    def send_markdown(self, content):
        self.sent.append(content)
        return True


def test_notify_sends_once_when_there_are_listings():
    notifier = _Notifier()
    items = listings_on(_table(), TODAY)
    asyncio.run(NewStockNotifyStep(notifier=notifier).process(items))
    assert len(notifier.sent) == 1
    assert "华晟智能" in notifier.sent[0]


def test_notify_sends_one_message_for_subscriptions_and_listings():
    notifier = _Notifier()
    items = [
        *subscriptions_on(_subscribe_table(), SUBSCRIBE_DAY),
        NewStockListing(symbol="920319", name="天广实", exchange="北交所", board="北交所",
                        listing_date=SUBSCRIBE_DAY),
    ]
    asyncio.run(NewStockNotifyStep(notifier=notifier).process(items))
    assert len(notifier.sent) == 1
    assert "猎奇智能" in notifier.sent[0] and "天广实" in notifier.sent[0]


def test_notify_sends_when_only_subscriptions():
    notifier = _Notifier()
    items = subscriptions_on(_subscribe_table(), SUBSCRIBE_DAY)
    asyncio.run(NewStockNotifyStep(notifier=notifier).process(items))
    assert len(notifier.sent) == 1
    assert "今日新股申购" in notifier.sent[0]


def test_fetch_step_returns_both_kinds(monkeypatch):
    import steps.fetch.new_stock as mod

    async def fake(day):
        return subscriptions_on(_subscribe_table(), SUBSCRIBE_DAY), listings_on(_table(), TODAY)

    monkeypatch.setattr(mod, "fetch_events_on", fake)
    items = asyncio.run(mod.FetchNewStockEvents(today=SUBSCRIBE_DAY).process())
    assert sum(isinstance(i, NewStockSubscription) for i in items) == 2
    assert sum(isinstance(i, NewStockListing) for i in items) == 2


def test_notify_silent_when_nothing_lists():
    notifier = _Notifier()
    asyncio.run(NewStockNotifyStep(notifier=notifier).process([]))
    assert notifier.sent == []


def test_task_is_registered_and_scheduled_at_nine():
    assert "new_stock_subscription" in TASK_REGISTRY
    spec = TASK_SCHEDULE["new_stock_subscription"]
    assert spec["type"] == "cron"
    assert spec["kwargs"] == {"hour": 9, "minute": 0}
    assert TASK_REGISTRY["new_stock_subscription"]() is not None


def test_notifier_uses_dedicated_webhook_when_configured(monkeypatch):
    import steps.notify.new_stock as mod
    monkeypatch.setattr(mod, "NEW_STOCK_WEBHOOK_URLS", ["https://example.com/dedicated"])
    assert NewStockNotifyStep().notifier.webhook_urls == ["https://example.com/dedicated"]


def test_notifier_falls_back_to_default_webhook(monkeypatch):
    import steps.notify.new_stock as mod
    from config.settings import WECOM_CONFIG
    monkeypatch.setattr(mod, "NEW_STOCK_WEBHOOK_URLS", [])
    assert NewStockNotifyStep().notifier.webhook_urls == WECOM_CONFIG["webhook_urls"]
