# Deployment Information

> Hoàn thiện bước deploy **agent Part 6 (`06-lab-complete/`)** lên Railway hoặc Render, chạy 4 lệnh kiểm tra ở bên dưới và thay các chỗ `[TODO: ...]` bằng thông tin thực tế của bạn.

## Public URL
[TODO: https://your-agent.up.railway.app]

## Platform
[TODO: Railway / Render]

## Test Commands

### Health & Readiness Check
```bash
export BASE="[TODO: https://your-agent.up.railway.app]"
export AGENT_API_KEY="[TODO: key-ban-da-dat-tren-dashboard]"

curl -sS -o /dev/null -w '%{http_code}\n' "$BASE/health"
# Expected: 200

curl -sS -o /dev/null -w '%{http_code}\n' "$BASE/ready"
# Expected: 200
```

### API Test (authentication check)
```bash
# Không có X-API-Key → 401
curl -sS -o /dev/null -w '%{http_code}\n' -X POST "$BASE/ask" \
  -H 'Content-Type: application/json' \
  -d '{"question":"Hello"}'
# Expected: 401

# Có X-API-Key hợp lệ → 200
curl -sS -o /dev/null -w '%{http_code}\n' -X POST "$BASE/ask" \
  -H 'Content-Type: application/json' \
  -H "X-API-Key: $AGENT_API_KEY" \
  -d '{"question":"Hello"}'
# Expected: 200
```

### Production Readiness Check (với Public URL)
```bash
cd 06-lab-complete
python check_production_ready.py --public-url "$BASE"
```

## Environment Variables Set
- `PORT` (do Railway/Render tự động cấp)
- `ENVIRONMENT=production`
- `REDIS_URL` (trỏ tới service Redis trên Railway/Render)
- `AGENT_API_KEY` (đặt trực tiếp trên dashboard, không commit vào Git)
- `RATE_LIMIT_PER_MINUTE=10`
- `DAILY_BUDGET_USD=1.0`
- `MONTHLY_BUDGET_USD=10.0`
- `LOG_LEVEL=INFO`

## Screenshots
- [Deployment dashboard](screenshots/dashboard.png)
- [Service running](screenshots/running.png)
- [Test results](screenshots/test.png)
