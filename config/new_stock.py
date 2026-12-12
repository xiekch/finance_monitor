"""新股提醒配置。"""

import os
from dotenv import load_dotenv

load_dotenv()

# 新股专用企微 webhook（可选，逗号分隔）；未配置时用默认 webhook
NEW_STOCK_WEBHOOK_URLS: list[str] = [
    u.strip() for u in os.getenv("NEW_STOCK_WEBHOOK_URL", "").split(",") if u.strip()
]

# 是否提醒北交所新股，默认不提醒：北交所按比例配售、零股按申购数量优先，小资金基本分不到。
# 设成 1/true/yes/on 才推送。
NEW_STOCK_INCLUDE_BSE: bool = os.getenv("NEW_STOCK_INCLUDE_BSE", "").strip().lower() in (
    "1", "true", "yes", "on",
)
