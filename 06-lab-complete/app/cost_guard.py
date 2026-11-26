"""Cost guard (tiêu chí 8) — theo dõi chi phí LLM theo ngày và tháng trong Redis."""
from datetime import datetime, timezone

from fastapi import HTTPException

from app.config import settings
from app.redis_client import r

# Giá USD / 1K tokens (tham khảo gpt-4o-mini)
PRICE_INPUT_PER_1K = 0.00015
PRICE_OUTPUT_PER_1K = 0.0006


def _cost_keys() -> tuple[str, str]:
    now = datetime.now(timezone.utc)
    return f"cost:daily:{now:%Y-%m-%d}", f"cost:monthly:{now:%Y-%m}"


def check_budget() -> None:
    """Kiểm tra ngân sách trước khi gọi LLM; vượt ngưỡng → HTTP 402."""
    if r is None:
        raise HTTPException(status_code=503, detail="Cost guard backend unavailable")

    daily_key, monthly_key = _cost_keys()
    try:
        daily_spent = float(r.get(daily_key) or 0.0)
        monthly_spent = float(r.get(monthly_key) or 0.0)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Cost guard backend error") from exc

    if daily_spent >= settings.daily_budget_usd or monthly_spent >= settings.monthly_budget_usd:
        raise HTTPException(status_code=402, detail="Budget exceeded")


def record_cost(input_tokens: int, output_tokens: int) -> float:
    """Cộng chi phí request vào tổng chi tiêu ngày & tháng trong Redis."""
    cost = (input_tokens / 1000.0) * PRICE_INPUT_PER_1K + (output_tokens / 1000.0) * PRICE_OUTPUT_PER_1K
    if r is None:
        return cost

    daily_key, monthly_key = _cost_keys()
    try:
        pipe = r.pipeline()
        pipe.incrbyfloat(daily_key, cost)
        pipe.expire(daily_key, 2 * 86400)
        pipe.incrbyfloat(monthly_key, cost)
        pipe.expire(monthly_key, 32 * 86400)
        pipe.execute()
    except Exception:
        pass
    return cost
