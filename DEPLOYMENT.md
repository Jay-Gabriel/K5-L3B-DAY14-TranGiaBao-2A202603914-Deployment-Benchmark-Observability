# Deployment Information

## Public URL
https://k5-l3b-day14-trangiabao-2a202603914.onrender.com

## Platform
Render (Web Service `Docker` + Managed Key Value Redis, `Root Directory: 06-lab-complete`)

## Test Commands

### Health & Readiness Check
```bash
export BASE="https://k5-l3b-day14-trangiabao-2a202603914.onrender.com"

curl -sS -o /dev/null -w '%{http_code}\n' "$BASE/health"
# Output: 200 ({"status":"ok","environment":"production"})

curl -sS -o /dev/null -w '%{http_code}\n' "$BASE/ready"
# Output: 200 ({"ready":true,"redis":"ok"})
```

### API Test (authentication check)
```bash
# Không có X-API-Key → 401
curl -sS -o /dev/null -w '%{http_code}\n' -X POST "$BASE/ask" \
  -H 'Content-Type: application/json' \
  -d '{"question":"Hello"}'
# Output: 401 ({"detail":"Invalid or missing API key"})

# Có X-API-Key hợp lệ → 200
curl -sS -o /dev/null -w '%{http_code}\n' -X POST "$BASE/ask" \
  -H 'Content-Type: application/json' \
  -H "X-API-Key: $AGENT_API_KEY" \
  -d '{"question":"Hello"}'
# Output: 200 ({"question":"Hello","answer":"Đây là câu trả lời từ AI agent (mock)...","usage":{"input_tokens":1,"output_tokens":24,"cost_usd":1.5e-05}})
```

### Production Readiness Check (với Public URL)
```bash
cd 06-lab-complete
python check_production_ready.py --public-url "$BASE"
```

## Environment Variables Set
- `PORT` (do Render tự động cấp, chạy trên port `10000`)
- `ENVIRONMENT=production`
- `REDIS_URL` (Internal Key Value Redis URL trên Render)
- `AGENT_API_KEY` (đặt trực tiếp trên Render Dashboard, không commit vào Git)
- `RATE_LIMIT_PER_MINUTE=10`
- `DAILY_BUDGET_USD=1.0`
- `MONTHLY_BUDGET_USD=10.0`
- `LOG_LEVEL=INFO`

## Screenshots
- [Deployment dashboard](screenshots/dashboard.png)
- [Service running](screenshots/running.png)
- [Test results](screenshots/test.png)
