# Day 14 Lab - Mission Answers

---

## Part 1: Localhost vs Production

### Exercise 1.1: Anti-patterns found (`01-localhost-vs-production/develop/app.py`)
1. **Dòng 17–18 — Hardcode secrets trong source code:** `OPENAI_API_KEY = "sk-hardcoded-fake-key-never-do-this"` và `DATABASE_URL = "postgresql://admin:password123@localhost:5432/mydb"` được ghi trực tiếp trong code; push lên Git là lộ credential ngay lập tức.
2. **Dòng 21–22 — Không quản lý cấu hình theo môi trường:** `DEBUG = True`, `MAX_TOKENS = 500` bị gắn cứng, không đọc từ biến môi trường (vi phạm nguyên tắc 12-Factor App).
3. **Dòng 33–38 — Dùng `print()` và lộ secret ra log:** Dùng `print()` thay cho structured logging (không có timestamp, level, JSON format) và đặc biệt **in thẳng `OPENAI_API_KEY` ra stdout ở dòng 34**.
4. **Dòng 42–43 — Thiếu health check / readiness endpoint:** Không có `GET /health` hay `GET /ready`, khiến nền tảng cloud hoặc load balancer không biết container còn sống hay đã sẵn sàng nhận traffic.
5. **Dòng 47–54 — Bind `localhost`, hardcode port và bật `reload=True`:** `host="localhost"` khiến traffic bên ngoài container không kết nối vào được; `port=8000` không nhận biến `PORT` do cloud inject; `reload=True` gây tốn tài nguyên và mất ổn định trên production.
6. **Thiếu graceful shutdown:** Không dùng `lifespan` hay xử lý `SIGTERM`, khiến container bị ngắt ngang khi redeploy/scale down và có thể cắt ngang request đang xử lý.

### Exercise 1.2: Test output (`develop/app.py`)
Lưu ý: bản `develop` nhận `question` qua query param (`POST /ask?question=Hello`), nếu gửi JSON body sẽ trả `422`.

```text
HTTP/1.1 200 OK
date: Thu, 26 Nov 2026 07:49:27 GMT
server: uvicorn
content-length: 95
content-type: application/json

{"answer":"Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đi nhé."}
```

Khi chạy thử bản `production/app.py` với `ENVIRONMENT=production` nhưng chưa set `AGENT_API_KEY`, app fail-fast ngay lúc khởi động (`ValueError: AGENT_API_KEY must be set in production!`). Khi bổ sung `AGENT_API_KEY`, các endpoint `/health`, `/ready`, `/ask` trả `200 OK` và tắt êm khi nhận `SIGTERM`.

### Exercise 1.3: Comparison table
| Feature | Develop (`develop/app.py`) | Production (`production/app.py`) | Why Important? |
| :--- | :--- | :--- | :--- |
| Config & Secrets | Hardcode trực tiếp `OPENAI_API_KEY`, `DATABASE_URL`, `DEBUG=True`, `port=8000` (dòng 17–22, 52) | Đọc từ biến môi trường qua `config.py` (`Settings().validate()`), bắt buộc có `AGENT_API_KEY` khi `ENVIRONMENT=production` | Đổi cấu hình giữa dev/staging/prod không cần sửa code, tránh lộ secret lên Git và fail-fast nếu thiếu biến bắt buộc. |
| Health check | Không có (dòng 42–43) | Có `/health` (liveness), `/ready` (readiness, trả 503 nếu chưa sẵn sàng) và `/metrics` (dòng 135–173) | Cloud platform dùng `/health` để tự restart khi treo; load balancer dùng `/ready` để không route request vào instance chưa khởi động xong. |
| Logging | Dùng `print(...)` tự do, lộ cả `OPENAI_API_KEY` (dòng 33–38) | `logging` định dạng JSON (`{"time":...,"level":...,"msg":...}`), không log secret (dòng 28–32, 111–122) | Log JSON dễ thu thập, lọc và tìm kiếm trên Loki/Datadog/Cloud Logging, không làm lộ thông tin nhạy cảm. |
| Network & Binding | `host="localhost"`, `port=8000`, `reload=True` (dòng 51–53) | `host="0.0.0.0"`, `port=settings.port` (đọc từ `PORT`), `reload=settings.debug`, cấu hình CORS (dòng 77–82, 194–198) | Bắt buộc phải bind `0.0.0.0` và đọc `PORT` thì container/PaaS mới nhận được traffic; tắt `reload` để ổn định hiệu năng. |
| Shutdown | Tắt đột ngột | `lifespan` context manager + `signal.signal(signal.SIGTERM, handle_sigterm)` (dòng 39–68, 180–189) | Cho phép request đang chạy hoàn tất và đóng kết nối sạch sẽ trước khi container tắt, tránh lỗi 502 cho người dùng. |

---

## Part 2: Docker

### Exercise 2.1: Dockerfile questions (`02-docker/develop/Dockerfile`)
1. **Base image là gì?** `python:3.11` (full Debian + Python 3.11 distribution, kích thước lớn ~1 GB+).
2. **Working directory là gì?** `/app` (`WORKDIR /app` ở dòng 11) — thư mục làm việc mặc định bên trong container cho các lệnh `COPY`, `RUN`, `CMD` phía sau.
3. **Tại sao `COPY requirements.txt` trước `COPY . .`?** Để tận dụng cơ chế Docker layer cache. Khi chỉ sửa code ứng dụng (`app.py`) mà không đổi `requirements.txt`, Docker tái sử dụng layer đã `pip install`, không phải tải và cài lại toàn bộ thư viện mỗi lần build.
4. **CMD vs ENTRYPOINT khác nhau thế nào?** `CMD` định nghĩa lệnh/tham số mặc định và có thể bị ghi đè dễ dàng khi truyền thêm lệnh lúc `docker run <image> <cmd>`; `ENTRYPOINT` cố định file thực thi chính của container (các tham số ở `CMD` sẽ được nối vào sau `ENTRYPOINT`).

### Exercise 2.2: Build và test container `my-agent:develop`
```text
HTTP/1.1 200 OK
date: Thu, 26 Nov 2026 07:55:51 GMT
server: uvicorn
content-length: 103
content-type: application/json

{"answer":"Container là cách đóng gói app để chạy ở mọi nơi. Build once, run anywhere!"}
```

### Exercise 2.3: Multi-stage build & Image size comparison
- **Stage 1 (`builder`, `python:3.11-slim`):** Cài `gcc`, `libpq-dev` và biên dịch/cài toàn bộ thư viện Python vào `/root/.local` (`pip install --user`).
- **Stage 2 (`runtime`, `python:3.11-slim`):** Tạo non-root user `appuser`, chỉ `COPY --from=builder` thư mục `/root/.local` cùng `main.py` và `utils/mock_llm.py`, thiết lập `HEALTHCHECK` và chạy `uvicorn`. Nhờ bỏ hoàn toàn compiler (`gcc`, header C, apt cache) và chuyển từ base image `python:3.11` sang `python:3.11-slim`, dung lượng image giảm mạnh:
  - Kết quả đo thực tế (`docker images`):
    - **Develop (`my-agent:develop`):** `1.67 GB` *(kích thước `docker image inspect`: `426.3 MB`)*
    - **Production (`my-agent:advanced`):** `240 MB` *(kích thước `docker image inspect`: `57.4 MB`)*
    - **Chênh lệch:** Giảm **85.6%** theo `docker images` (từ `1.67 GB` xuống `240 MB`), hoặc giảm **86.5%** theo `docker image inspect` (`426.3 MB` → `57.4 MB`).

### Exercise 2.4: Docker Compose stack (`02-docker/production/`)
**Sơ đồ kiến trúc stack:**
```text
Client ──▶ Nginx (:80, reverse proxy & security headers)
              │
              ▼
           Agent (:8000, internal network)
              ├──▶ Redis (:6379, session cache & rate limit)
              └──▶ Qdrant (:6333, vector database cho RAG)
```
- **Cách giao tiếp:** Các container nằm trong bridge network `internal`, giao tiếp bằng tên service qua Docker DNS (`REDIS_URL=redis://redis:6379/0`, `QDRANT_URL=http://qdrant:6333`). Chỉ `nginx` mở cổng `80`/`443` ra host; `agent` chờ `redis` và `qdrant` healthy (`depends_on: condition: service_healthy`) trước khi khởi chạy.

**Kết quả test thực tế qua Nginx (`http://localhost`):**
```text
-- GET /health --
HTTP/1.1 200 OK
Server: nginx
Content-Type: application/json
X-Frame-Options: DENY
X-Content-Type-Options: nosniff
X-XSS-Protection: 1; mode=block

{"status":"ok","uptime_seconds":0.1,"version":"2.0.0","timestamp":"2026-11-26T07:56:33.078272"}

-- POST /ask --
HTTP/1.1 200 OK
Server: nginx
Content-Type: application/json

{"answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic."}
```

---

## Part 3: Cloud Deployment

### Exercise 3.1 & 3.2: Deploy Agent Part 6 (`06-lab-complete/`)
- **Nền tảng chính:** Render (Docker Web Service + Render Key Value Redis)
- **Public URL:** `https://k5-l3b-day14-trangiabao-2a202603914.onrender.com`
- **Kiểm tra thực tế:** `GET /health` → `200`, `GET /ready` → `200` (`{"ready":true,"redis":"ok"}`), `POST /ask` không có `X-API-Key` → `401`, `POST /ask` có `X-API-Key` hợp lệ → `200` (`cost_usd: 1.5e-05`).
- **Screenshots:** `screenshots/dashboard.png`, `screenshots/running.png`, `screenshots/test.png`.

### So sánh `railway.toml` vs `render.yaml`
| Tiêu chí | `railway.toml` | `render.yaml` |
| :--- | :--- | :--- |
| **Định dạng & phạm vi** | TOML ngắn gọn, cấu hình cho **1 service** trong thư mục hiện tại (`[build]`, `[deploy]`). | YAML Blueprint (IaC), có thể khai báo **nhiều services** (web service + managed Redis, disk...) trong cùng một file. |
| **Build & Start** | Dùng `builder = "DOCKERFILE"` (hoặc Nixpacks) và `startCommand` (nếu không dùng Dockerfile `CMD`). | Chỉ định `runtime: docker` hoặc `runtime: python` kèm `buildCommand`, `startCommand`, `plan`, `region`. |
| **Health check & Restart** | `healthcheckPath = "/health"`, `healthcheckTimeout = 30`, `restartPolicyType = "ON_FAILURE"`. | `healthCheckPath: /health`, `autoDeploy: true`. |
| **Quản lý biến môi trường & Secrets** | Đặt riêng qua Railway Dashboard hoặc `railway variables set`, không khai báo danh sách env trong `railway.toml`. | Khai báo trực tiếp block `envVars` ngay trong `render.yaml`, hỗ trợ `generateValue: true` (tự sinh random secret) hoặc `sync: false` (nhập tay trên dashboard để không lộ secret trong Git). |

### Exercise 3.3: GCP Cloud Run CI/CD Pipeline (`03-cloud-deployment/production-cloud-run/`)
Qua `cloudbuild.yaml` và `service.yaml`, pipeline CI/CD tự động kích hoạt khi push lên nhánh `main` gồm 4 bước tuần tự:
1. **`test`:** Chạy container `python:3.11-slim`, cài dependencies và chạy `pytest tests/ -v --tb=short` (fail thì dừng pipeline).
2. **`build`:** Build Docker image gắn cả tag `$COMMIT_SHA` và `:latest` (tận dụng `--cache-from` để tăng tốc).
3. **`push`:** Đẩy image đã build lên Google Container Registry (`gcr.io/$PROJECT_ID/ai-agent`).
4. **`deploy`:** Gọi `gcloud run deploy` triển khai image `$COMMIT_SHA` lên Cloud Run (`asia-southeast1`), cấu hình tài nguyên (`512Mi`, `1 CPU`), autoscale (`min-instances=1` tránh cold start, `max-instances=10`, `containerConcurrency=80` theo `service.yaml`), inject secrets từ GCP Secret Manager (`--set-secrets`) và gắn `livenessProbe` (`/health`) + `startupProbe` (`/ready`).

---

## Part 4: API Security

### Exercise 4.1–4.3: Test results
**1. API Key authentication (`04-api-gateway/develop/app.py`, bật với `AGENT_API_KEY=secret-key-123`):**
- Không có key → **401 Unauthorized**:
```text
HTTP/1.1 401 Unauthorized
date: Thu, 26 Nov 2026 07:49:35 GMT
server: uvicorn
content-length: 67
content-type: application/json

{"detail":"Missing API key. Include header: X-API-Key: <your-key>"}
```
- Đúng key (`X-API-Key: secret-key-123`) → **200 OK**:
```text
HTTP/1.1 200 OK
date: Thu, 26 Nov 2026 07:49:35 GMT
server: uvicorn
content-length: 122
content-type: application/json

{"question":"Hello","answer":"Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận."}
```
*(Cách rotate key: hỗ trợ danh sách key cũ + mới qua biến môi trường trong giai đoạn chuyển tiếp, cấp key mới cho client, theo dõi traffic hết dùng key cũ rồi mới gỡ bỏ.)*

**2. JWT authentication (`04-api-gateway/production/app.py`):**
- Lấy token tại `POST /auth/token` với `{"username":"student","password":"demo123"}`, sau đó gọi `POST /ask` với `Authorization: Bearer <REDACTED_JWT>` → **200 OK** (kèm security headers `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`):
```text
HTTP/1.1 200 OK
date: Thu, 26 Nov 2026 07:49:36 GMT
server: uvicorn
content-length: 215
content-type: application/json
x-content-type-options: nosniff
x-frame-options: DENY
x-xss-protection: 1; mode=block
referrer-policy: strict-origin-when-cross-origin

{"question":"Explain JWT","answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic.","usage":{"requests_remaining":9,"budget_remaining_usd":2.1e-05}}
```

**3. Rate limiting (`04-api-gateway/production/rate_limiter.py`):**
- **Thuật toán:** **Sliding Window Counter** (dùng `deque` lưu timestamp các request trong 60 giây gần nhất; dọn các timestamp quá `now - 60s` ở đầu mỗi lần check).
- **Giới hạn:** Tài khoản `student` (role `user`) bị giới hạn **10 requests/phút** (`rate_limiter_user`); role `admin` là **100 requests/phút** (`rate_limiter_admin`) và trong `app.py` có thể bypass hoặc áp hạn mức riêng dựa vào claim `role` trong JWT.
- **Kết quả vòng lặp `curl -i` (sau request khởi động ở trên, Iter 1–9 trả `200`, Iter 10 vượt 10 req/phút trả `429 Too Many Requests`):**
```text
Iter 1: HTTP/1.1 200 OK
...
Iter 9: HTTP/1.1 200 OK
Iter 10: HTTP/1.1 429 Too Many Requests
HTTP/1.1 429 Too Many Requests
date: Thu, 26 Nov 2026 07:49:37 GMT
server: uvicorn
x-ratelimit-limit: 10
x-ratelimit-remaining: 0
x-ratelimit-reset: 1795679437
retry-after: 59
content-length: 98
content-type: application/json
x-content-type-options: nosniff
x-frame-options: DENY
x-xss-protection: 1; mode=block
referrer-policy: strict-origin-when-cross-origin

{"detail":{"error":"Rate limit exceeded","limit":10,"window_seconds":60,"retry_after_seconds":59}}
```

### Exercise 4.4: Cost guard implementation
- **Tại sao cần cả Rate Limit và Cost Guard?** Rate limit chỉ khống chế *tần suất* request (requests/phút), nhưng một request prompt rất dài hoặc dùng model đắt vẫn có thể đốt tiền rất nhanh; Cost Guard khống chế trực tiếp *ngân sách tiền USD* theo ngày/tháng.
- **Cách triển khai với Redis (áp dụng trong Part 6 `06-lab-complete/app/cost_guard.py`):**
  1. Lưu tổng chi tiêu vào Redis theo key ngày (`cost:daily:YYYY-MM-DD`, TTL 2 ngày) và key tháng (`cost:monthly:YYYY-MM`, TTL 32 ngày).
  2. **Trước khi gọi LLM (`check_budget`)**: đọc giá trị từ Redis, nếu `>= DAILY_BUDGET_USD` hoặc `>= MONTHLY_BUDGET_USD` thì lập tức chặn bằng **HTTP 402 Payment Required**.
  3. **Sau khi gọi LLM (`record_cost`)**: tính chi phí từ `input_tokens` và `output_tokens` theo bảng giá model rồi cộng nguyên tử vào Redis bằng `INCRBYFLOAT` và đặt `EXPIRE`, đảm bảo mọi worker/instance dùng chung một bộ đếm ngân sách.

---

## Part 5: Scaling & Reliability

### Exercise 5.1–5.5: Implementation notes
- **Liveness (`/health`) vs Readiness (`/ready`):**
  - `/health` chỉ kiểm tra tiến trình app còn sống hay đã treo (`200 OK`), **không** phụ thuộc Redis/DB — vì nếu Redis tạm thời chập chờn mà `/health` fail, orchestrator sẽ restart container vô ích (restart loop).
  - `/ready` kiểm tra các dependency bắt buộc (ping Redis). Nếu mất kết nối Redis, trả **HTTP 503** để load balancer tạm ngừng điều hướng traffic tới instance đó cho đến khi Redis phục hồi.
- **Graceful shutdown:** Khi container nhận tín hiệu `SIGTERM` (lúc `docker stop` hoặc rolling update), `uvicorn` + FastAPI `lifespan` ngừng nhận kết nối mới, đợi các request đang xử lý (in-flight) trả xong kết quả `200`, đóng Redis connection pool sạch sẽ rồi thoát với exit code `0`.
- **Stateless design:** Lưu session history, rate limit và cost counter vào **Redis** thay vì biến dict/deque trong RAM của từng process Python, giúp scale nhiều worker/container mà mọi instance đều nhìn thấy cùng một trạng thái.

**Kết quả chạy thực tế `05-scaling-reliability/production/` với `--scale agent=3` và `python test_stateless.py`:**
```text
============================================================
Stateless Scaling Demo
============================================================

Session ID: faabc81e-05af-4a27-b8ca-940a21c56d31

Request 1: [instance-a0ce78]
  Q: What is Docker?
  A: Container là cách đóng gói app để chạy ở mọi nơi. Build once, run anywhere!...

Request 2: [instance-a0ce78]
  Q: Why do we need containers?
  A: Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ O...
...
Request 5: [instance-a0ce78]
  Q: What is Redis used for?
  A: Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận....

------------------------------------------------------------
Total requests: 5
Instances used: {'instance-a0ce78'}
ℹ️  Only 1 instance (scale up với: docker compose up --scale agent=3)

--- Conversation History ---
Total messages: 10
  [user]: What is Docker?...
  [assistant]: Container là cách đóng gói app để chạy ở mọi nơi. Build once...
  [user]: Why do we need containers?...
  [assistant]: Đây là câu trả lời từ AI agent (mock). Trong production, đây...
  [user]: What is Kubernetes?...
  [assistant]: Đây là câu trả lời từ AI agent (mock). Trong production, đây...
  [user]: How does load balancing work?...
  [assistant]: Đây là câu trả lời từ AI agent (mock). Trong production, đây...
  [user]: What is Redis used for?...
  [assistant]: Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã đư...

✅ Session history preserved across all instances via Redis!
```
**Giải thích kết quả:** Toàn bộ 10 messages (5 hỏi + 5 đáp) của session `faabc81e-05af-4a27-b8ca-940a21c56d31` đều được lưu bền vững trong Redis. Dù container chạy với `--scale agent=3`, `Instances used` chỉ hiện 1 ID (`instance-a0ce78`) vì Nginx mặc định phân giải tên miền `agent` một lần lúc khởi động (cache IP đầu tiên trong upstream block khi không khai báo `resolver` động), nên cả 5 request ngắn liên tiếp đi qua cùng một upstream IP. Khi dùng Docker DNS round-robin động (như ở stack Part 7) hoặc tắt container đang phục vụ, traffic chuyển sang instance khác và vẫn đọc lại đầy đủ lịch sử từ Redis.

---

## Part 6: Final Project (`06-lab-complete/`)

Kết quả chạy `python check_production_ready.py` (chế độ đầy đủ có Docker — image nặng **56 MB**, `docker stop` thoát với exit code `0` trong **0.7s**):

```text
================================================================
  📋 Checklist Deliverable
     ✅ Dockerfile (multi-stage, < 500 MB)
     ✅ docker-compose.yml (agent + redis)
     ✅ .dockerignore
     ✅ Health check endpoint (GET /health)
     ✅ Readiness endpoint (GET /ready)
     ✅ API Key authentication
     ✅ Rate limiting
     ✅ Cost guard
     ✅ Config từ environment variables
     ✅ Structured logging
     ✅ Graceful shutdown
     ✅ Public URL ready (Railway / Render config)
----------------------------------------------------------------
  Result: 12/12 tiêu chí đạt · 43/43 checks passed
  🎉 PASS 12/12 — PRODUCTION READY! Deploy nào!
================================================================
```

---

## AI log
- **Công cụ sử dụng:** Antigravity AI Assistant.
- **Nội dung hỏi & hỗ trợ:**
  1. Thiết kế cấu trúc Part 6 (`06-lab-complete/app/*`, `Dockerfile` multi-stage, `docker-compose.yml`, `railway.toml`, `render.yaml`) theo đúng 12 tiêu chí trong `check_production_ready.py`.
  2. Gỡ lỗi tương thích Python 3.14 trên Arch Linux (tạo `.venv` bằng Python 3.11 qua `uv`) và lỗi thiếu `ENV PYTHONUSERBASE=/home/agent/.local` trong `06-lab-complete/benchmark-observability/production/Dockerfile` khiến container agent báo `ModuleNotFoundError: No module named 'uvicorn'`.
  3. Hướng dẫn cấu hình metric `agent_question_length_chars`, bổ sung `KNOWLEDGE_BASE` cho 2 câu `scaling-03` & `security-02`, và tự động hóa chạy load test / Locust / chaos alert trên Docker.
- **Kiểm chứng thực tế:** Đã tự chạy toàn bộ lệnh kiểm tra trên máy: `check_production_ready.py` đạt `PASS 12/12` (43/43), `run_eval.py` đạt `100% (23/23)`, `promtool test rules` đạt `SUCCESS`, đối chiếu toàn bộ số liệu JSON/CSV và kiểm tra trực quan 4 ảnh Grafana/Jaeger/Prometheus.
