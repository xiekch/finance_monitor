import logging

from clients.wechat_notifier import WeChatNotifier
from config.new_stock import NEW_STOCK_WEBHOOK_URLS
from models.market import NewStockSubscription
from steps.notify.base import BaseNotifyStep


def _head(s: NewStockSubscription) -> str:
    place = s.exchange if s.board in ("", s.exchange) else f"{s.exchange} {s.board}"
    return f"**{s.name}**（{s.symbol}）{place}".rstrip()


def _pe_text(s: NewStockSubscription) -> str | None:
    if s.issue_pe is None:
        return None
    text = f"发行市盈率 {s.issue_pe:.2f}"
    if s.industry_pe is not None:
        text += f"（行业 {s.industry_pe:.2f}）"
    return text


def format_new_stock_message(subs: list[NewStockSubscription]) -> str:
    day = subs[0].subscribe_date
    lines = [f"## 📝 今日新股申购（{day.isoformat()}）共 {len(subs)} 只", ""]
    for s in subs:
        details = []
        if s.subscribe_code and s.subscribe_code != s.symbol:
            details.append(f"申购代码 {s.subscribe_code}")
        if s.issue_price is not None:
            details.append(f"发行价 {s.issue_price:.2f} 元")
        else:
            details.append("发行价未公布")
        pe = _pe_text(s)
        if pe:
            details.append(pe)
        if s.max_subscribe_shares is not None:
            details.append(f"申购上限 {s.max_subscribe_shares:.0f} 股")
        if s.required_market_value is not None:
            details.append(f"顶格需配市值 {s.required_market_value:g} 万元")
        if s.issue_shares is not None:
            details.append(f"发行 {s.issue_shares:.0f} 万股")
        if s.result_date is not None:
            details.append(f"中签号公布日 {s.result_date.isoformat()}")
        lines.append(f"- {_head(s)}")
        lines.append(f"  {'，'.join(details)}")
    return "\n".join(lines)


class NewStockNotifyStep(BaseNotifyStep):
    """新股申购推送：今天有可申购的才发，没有就静默。

    配置了 NEW_STOCK_WEBHOOK_URL 就发到专用群，否则用默认 webhook。
    """

    def __init__(self, notifier: WeChatNotifier | None = None):
        super().__init__(
            notifier=notifier or WeChatNotifier(NEW_STOCK_WEBHOOK_URLS or None),
            name="NewStockNotifyStep",
        )

    async def process(self, items: list) -> list:
        subscriptions = [i for i in items if isinstance(i, NewStockSubscription)]
        if not subscriptions:
            logging.info(f"[{self.name}] 今天没有新股申购，不推送")
            return []
        ok = self.notifier.send_markdown(format_new_stock_message(subscriptions))
        if ok:
            logging.info(f"[{self.name}] 新股申购推送成功，{len(subscriptions)} 只")
        else:
            logging.error(f"[{self.name}] 新股申购推送失败")
        return []
