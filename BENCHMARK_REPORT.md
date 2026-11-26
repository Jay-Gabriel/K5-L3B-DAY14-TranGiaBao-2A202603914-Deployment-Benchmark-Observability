# Benchmark & Observability Report — Day 14

**Họ tên:** Trần Gia Bảo (MSSV: 2A202603914)  
**Ngày chạy:** 2026-11-26  
**Môi trường:** Arch Linux, 16 vCPU, 30Gi RAM, Docker 29.6.1, Python 3.11.15  

---

## 1. SLO của agent

| SLI | SLO | Lý do chọn ngưỡng này |
|---|---|---|
| p95 latency `/ask` | `< 500 ms` | Request bình thường của mock LLM + retrieval mất ~180–220 ms; ngưỡng 500 ms đảm bảo 95% người dùng nhận phản hồi nhanh ngay cả khi có dao động jitter nhẹ, nhưng sẽ bắt được tình trạng quá tải hoặc tỷ lệ request chậm bất thường vượt quá 5%. |
| Error rate `/ask` | `< 2.0 %` | Mock upstream có lỗi nền ~1% (`MOCK_ERROR_RATE=0.01`); đặt SLO < 2% tạo khoảng an toàn cho nhiễu nhỏ nhưng kịp cảnh báo khi tỷ lệ lỗi upstream tăng bất thường (ví dụ alert ở mức > 5%). |
| Accuracy trên golden dataset | `≥ 80 %` *(mục tiêu sau sửa KB: `100 %`)* | Đảm bảo agent v2 (RAG) trả lời đúng phần lớn bộ 23 câu hỏi cốt lõi và không xảy ra regression khi thay đổi prompt/KB trước khi merge PR. |

---

## 2. Benchmark hiệu năng (develop, `load_test.py`)

### 2.1 Concurrency vs latency (agent v2)

| Concurrency | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Error rate | SLO |
|---|---|---|---|---|---|---|
| 1 | 3.77 | 188.4 | 1659.4 | 1705.9 | 1.33% | ❌ FAIL |
| 10 | 40.26 | 187.4 | 217.6 | 1674.8 | 1.33% | ✅ PASS |
| 50 | 103.49 | 197.7 | 246.0 | 1717.7 | 1.00% | ✅ PASS |
| 100 | 70.99 | 385.3 | 3511.2 | 3903.1 | 1.33% | ❌ FAIL |

**Nhận xét:** RPS có tăng tuyến tính theo concurrency không? Vì sao?

RPS **không** tăng tuyến tính mãi theo concurrency. Từ `c=1` → `c=10` → `c=50`, vì agent xử lý bất đồng bộ (`async` / `asyncio.sleep`), server tận dụng thời gian chờ I/O để phục vụ song song nên RPS tăng mạnh (`3.77 → 40.26 → 103.49 req/s`) trong khi `p50` gần như giữ nguyên (`188.4 → 187.4 → 197.7 ms`). Tuy nhiên khi lên tới `c=100` trên một tiến trình uvicorn đơn lẻ, hàng đợi (queue) và tranh chấp tài nguyên/event loop bắt đầu xuất hiện làm `p50` tăng gần gấp đôi (`385.3 ms`), `p95` vọt lên `3511.2 ms` và tổng RPS tụt xuống `70.99 req/s`. Ngoài ra ở `c=1`, mẫu ngẫu nhiên có > 5% request rơi vào nhánh slow nên đẩy `p95` lên `1659.4 ms`.

### 2.2 Tail latency (`concurrency=20`, `requests=300`)

| `MOCK_SLOW_RATE` | avg (ms) | p95 (ms) | p99 (ms) |
|---|---|---|---|
| 0 | 187.3 | 213.3 | 220.8 |
| 0.03 (mặc định) | 209.6 | 218.1 | 1670.9 |
| 0.1 | 340.5 | 1684.4 | 1715.5 |

**Nhận xét:** Chỉ số nào nhạy nhất với request chậm? Vì sao SLO không nên đặt theo average?

**`p99` (và `p95` khi tỷ lệ chậm vượt 5%)** nhạy nhất với request chậm: ở `MOCK_SLOW_RATE=0.03` (chỉ 3% request chậm), `avg` chỉ nhích nhẹ từ `187.3 ms` lên `209.6 ms` (+22.3 ms) nhưng **`p99` nhảy vọt hơn 7.5 lần lên `1670.9 ms`**. Khi tăng lên `0.1` (> 5% request chậm), cả `p95` cũng vọt lên `1684.4 ms` trong khi `avg` mới là `340.5 ms`. Đặt SLO theo average sẽ bị các request bình thường "kéo trung bình xuống" và che giấu trải nghiệm tệ của nhóm người dùng gặp tail latency.

---

## 3. Benchmark chất lượng (develop, `eval/run_eval.py`)

| Chỉ số | Agent v1 | Agent v2 | Agent v2 (sau khi sửa KB) |
|---|---|---|---|
| Accuracy | 4.3% (1/23) | 91.3% (21/23) | 100.0% (23/23) |
| Avg tokens / câu | 57.5 | 108.8 | 113.7 |
| Tổng cost (USD) | $0.000409 | $0.000757 | $0.000790 |
| Cost / câu đúng (USD) | $0.00040935 | $0.00003607 | $0.00003436 |
| Quality gate | FAIL | PASS | PASS |

**Những câu v2 trả lời sai ban đầu và cách bạn sửa:**

| ID | Keyword bị thiếu | Bạn đã sửa gì |
|---|---|---|
| `scaling-03` | `cpu`, `memory`, `custom metrics` | Thêm entry `(["hpa", "kubernetes", "autoscal"], ...)` giải thích cơ chế scale của Kubernetes HPA dựa trên CPU, memory và custom metrics vào `KNOWLEDGE_BASE` trong `utils/mock_llm.py` (cả bản `develop/` và `production/`). |
| `security-02` | `token`, `hết hạn`, `chữ ký` | Thêm entry `(["jwt"], ...)` phân biệt API key cố định với JWT có chữ ký số và thời điểm hết hạn vào `KNOWLEDGE_BASE` trong `utils/mock_llm.py`. |

**Nhận xét về trade-off chất lượng / chi phí / latency giữa v1 và v2:**

Agent `v2` (có bước retrieval/RAG) chèn thêm context tài liệu vào prompt nên tốn gần **gấp đôi token mỗi câu** (`108.8–113.7` vs `57.5` tokens), tổng chi phí 23 câu tăng từ `$0.000409` lên `$0.000790` và latency `p95` tăng thêm ~`19–34 ms` (`187.0 ms` → `205.9–220.7 ms`). Đổi lại, độ chính xác vọt từ **4.3% lên 100%**, kéo **cost trên mỗi câu trả lời đúng** giảm gần **12 lần** (từ `$0.00040935` xuống `$0.00003436`). Đây là đánh đổi hoàn toàn xứng đáng.

**Quality gate trong CI:** Đã tạo [.github/workflows/eval.yml](.github/workflows/eval.yml) chạy `python eval/run_eval.py --url http://localhost:8000 --min-accuracy 0.85` trên mỗi PR. Đã kiểm chứng thực tế khi chạy `v1` với `--baseline reports/eval_v2.json`, script phát hiện 20 câu regression và trả về **exit code `1`** (`Quality gate: ❌ FAIL`), qua đó tự động chặn merge PR nếu chất lượng sụt giảm.

---

## 4. Observability stack (production)

### 4.1 Screenshot & Quan sát Exercise 7.4

- [x] Dashboard Grafana khi đang có tải (thấy rõ Golden Signals): [screenshots/grafana-dashboard.png](screenshots/grafana-dashboard.png)
- [x] Một trace chậm trong Jaeger (thấy span nào chiếm thời gian): [screenshots/jaeger-slow-trace.png](screenshots/jaeger-slow-trace.png)
- [x] Một trace lỗi trong Jaeger (có event `exception`): [screenshots/jaeger-error-trace.png](screenshots/jaeger-error-trace.png)
- [x] Trang Alerts của Prometheus với ít nhất 1 alert đang **firing**: [screenshots/prometheus-alert-firing.png](screenshots/prometheus-alert-firing.png)

**Trả lời Exercise 7.4 (số liệu thực tế từ Prometheus khi đang chạy 2 instance với tải 30 users):**
1. **p95 và avg:** `p95 = 296.9 ms`, `avg = 248.3 ms` (trên Grafana lúc chụp đạt `293.34 ms`, còn `p99` giữ ở vùng ~`1.7–1.8s`). Khoảng cách gần giữa `avg` và `p95` cho thấy 95% request ổn định quanh ~200–300 ms, trong khi đường `p99` tách hẳn lên ~1.8s phản ánh nhóm 3% request tail latency.
2. **Requests/s theo instance:** `172.20.0.7:8000` đạt `5.07 req/s` và `172.20.0.8:8000` đạt `5.11 req/s` → Nginx phân phối tải rất đồng đều (~50/50) giữa 2 instance.
3. **Input tokens/s vs Output tokens/s:** `input = 787.6 tokens/s` lớn hơn gần gấp đôi `output = 411.8 tokens/s` vì mỗi lần gọi LLM ở bản `v2` đều gắn thêm `SYSTEM_PROMPT` và đoạn tài liệu retrieve được vào input prompt.
4. **`GET /metrics` qua Nginx:** Trả về **`404 Not Found`** vì `nginx.conf` chủ động chặn route `/metrics` không cho truy cập từ bên ngoài internet, chỉ cho Prometheus nội bộ trong Docker network scrape trực tiếp từng container `agent:8000`.

### 4.2 Thí nghiệm "phá hệ thống"

*(Unit test alert rules: `promtool test rules /p/alert_rules_test.yml` → `SUCCESS`.)*

| # | Thay đổi | Alert nào firing | Thời gian từ lúc đổi → firing | Panel nào phản ánh rõ nhất |
|---|---|---|---|---|
| A | `MOCK_ERROR_RATE=0.2` | `AgentHighErrorRate` *(cùng `LLMCostBurnRateHigh` firing ở `37s` do tải liên tục)* | **87 giây** (`for: 1m` + độ trễ cửa sổ `rate([1m])`) | **Error rate** (Golden Signals chuyển đỏ) & **Requests/s theo status code** (`503` tăng vọt) |
| B | `MOCK_SLOW_RATE=0.3` | *(Chưa chạy trực tiếp ở stack Docker; đã kiểm chứng hiệu ứng p95 nhảy lên `1684.4 ms` với `0.1` ở mục 2.2)* | — | **Latency /ask — p50 / p95 / p99** |
| C | `LLM_MODEL=mock-llm-large` | *(Chưa chạy; xem lưu ý mở rộng)* | — | **Cost burn rate (USD/giờ)** & **LLM latency p95 theo model** |
| D | `docker pause k5-day14-observability-agent-3` | `AgentInstanceDown` | **40 giây** (`for: 30s` + chu kỳ scrape `5s`) | **Instances up** (`2 → 1`) & **Requests/s theo instance** |
| E | `AGENT_VERSION=v1` | **Không có alert nào firing** | — | **Retrieval hit ratio** mất (về 0) & **Tokens/s** giảm; bảng **agent_info** đổi `v2 → v1` |

*(Trong ảnh [screenshots/prometheus-alert-firing.png](screenshots/prometheus-alert-firing.png) ghi nhận đồng thời 2 alert `AgentHighErrorRate` và `AgentInstanceDown` đang ở trạng thái `FIRING`.)*

**Thí nghiệm E không làm alert nào firing. Bạn sẽ phát hiện loại sự cố này trong production bằng cách nào?**

Các alert hạ tầng (error rate 5xx, latency p95, `up == 0`) chỉ đo được dịch vụ có "sống và phản hồi nhanh" hay không, chứ không đánh giá được câu trả lời có "đúng/hữu ích" không. Để phát hiện sụt giảm chất lượng ở production cần:
1. Chạy **Eval CI/CD quality gate** (`run_eval.py` trên golden dataset) bắt buộc trước mọi lần deploy/đổi cấu hình.
2. Giám sát các **metric chất lượng đặc thù của AI/RAG** như `retrieval_hit_ratio`, độ dài câu trả lời / token input bất thường, kết hợp **online evaluation** (sampling traffic thật chấm bằng LLM-as-a-judge) và phản hồi người dùng (thumbs up/down).

### 4.3 Debug bằng trace

Chọn 1 trace chậm nhất tìm được trong Jaeger (`trace_id` khớp log JSON):

- `trace_id`: `5f74758b920cdfa3becbb68573c3049c`
- Tổng thời gian: **1765.7 ms** (`POST /ask` span; log `http_request` ghi nhận `1765.3 ms`)
- Span chiếm nhiều thời gian nhất: **`chat mock-llm-small`** (**1689.2 ms**, **95.7%** tổng thời gian request; còn `agent.retrieve_context` chỉ mất **23.3 ms**)
- Dòng log tương ứng (trích từ log container `agent` theo `trace_id`):

```json
{"ts": "2026-11-26T08:24:11.118739+00:00", "level": "INFO", "service": "observable-agent", "instance": "4523c4473b0b", "event": "llm_call", "trace_id": "5f74758b920cdfa3becbb68573c3049c", "span_id": "4fefd3ed5ffccda1", "request_id": "9aa7bb231bcb", "model": "mock-llm-small", "agent_version": "v2", "input_tokens": 74, "output_tokens": 37, "cost_usd": 3.3e-05, "llm_ms": 1689.5}
```

*(Trace lỗi tham khảo trong [screenshots/jaeger-error-trace.png](screenshots/jaeger-error-trace.png): `trace_id = 081c804cb9457304b35914107c7b812e`, status `503`, tổng thời gian `103 ms`, `chat mock-llm-small` mất `83.2 ms` và gắn tag `error=true` khớp với log `llm_error`.)*

---

## 5. Benchmark scaling (production, Locust headless, 100 users, 2 phút)

Số liệu trích xuất trực tiếp từ [benchmark-results/scale_1_stats.csv](benchmark-results/scale_1_stats.csv) và [benchmark-results/scale_3_stats.csv](benchmark-results/scale_3_stats.csv) (dòng `Aggregated`; chi tiết riêng `POST /ask` ghi trong ngoặc):

| Số instance | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Failures |
|---|---|---|---|---|---|
| 1 | 65.83 *(POST /ask: 59.89)* | 190 *(190)* | 220 *(220)* | 1700 *(1700)* | 68 / 7839 = 0.87% *(68 / 7132 = 0.95%)* |
| 3 | 66.26 *(POST /ask: 60.10)* | 190 *(190)* | 220 *(220)* | 1700 *(1700)* | 68 / 7891 = 0.86% *(68 / 7157 = 0.95%)* |

**Giải thích kết quả:** Scale có cải thiện p95 không? Nút thắt nằm ở đâu?

Scale từ 1 lên 3 instance **không** làm thay đổi `p50` (`190 ms`), `p95` (`220 ms`), `p99` (`1700 ms`) hay thông lượng tổng (~`66 req/s`) trong bài test này. Nguyên nhân là:
1. **Tác vụ bị I/O-bound chứ không phải CPU-bound:** Agent dùng `async` để chờ mock LLM (`~150–200 ms`), nên 1 container uvicorn bất đồng bộ hoàn toàn đủ sức gánh 100 Locust user (với `wait_time` nghỉ 1–2s giữa các request, mức tải phát ra chỉ khoảng ~66 req/s).
2. **Nút thắt nằm ở độ trễ LLM upstream và tốc độ sinh tải của client:** Dù tăng lên 3 instance thì mỗi request vẫn phải chờ thời gian xử lý của LLM (~190 ms ở p50, ~1700 ms ở nhánh 3% tail latency) và chịu tỷ lệ lỗi upstream ~1%. Việc scale ngang chỉ giúp tăng trần chịu tải khi CPU hoặc số kết nối đồng thời vượt ngưỡng bão hoà của 1 container, đồng thời đảm bảo tính sẵn sàng (HA) khi 1 instance gặp sự cố.

---

## 6. Kết luận

- **3 điều học được về benchmark & observability:**
  1. Không bao giờ đánh giá tốc độ bằng giá trị trung bình (`avg`) — phải dùng **p95/p99** để nhìn thấy tail latency thật sự ảnh hưởng tới người dùng.
  2. Benchmark chất lượng bằng **golden dataset** và chỉ số **cost / câu đúng** giúp định lượng rõ giá trị của RAG/model mới và chặn regression tự động ngay trên CI.
  3. **Metrics, Traces và Logs** bổ trợ chặt chẽ cho nhau: Prometheus/Grafana báo *có bất thường*, Jaeger chỉ ra *span nào chậm/lỗi*, còn `trace_id` dẫn thẳng tới dòng log JSON chi tiết.
- **Nếu đưa agent này lên production thật, sẽ thêm metric / alert nào nữa?**
  1. Metric & alert theo dõi **chất lượng RAG / câu trả lời**: `retrieval_empty_total` (tỷ lệ truy xuất không tìm thấy context) và tỷ lệ fallback/từ chối trả lời.
  2. Metric từ phía **Load Balancer (Nginx)** và **Redis**: cảnh báo lỗi `502`/`504` tại tầng Nginx (vốn không xuất hiện trong metric của agent) và độ trễ/bộ nhớ Redis (`rate_limit_rejected_total`, `budget_exceeded_total`).
