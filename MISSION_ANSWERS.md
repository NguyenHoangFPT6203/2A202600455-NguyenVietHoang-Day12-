# Day 12 Lab - Mission Answers

> Student Name: Nguyễn Việt HoàngHoàng
> Student ID: 2A202600455
> Date: 2026-04-17

## Part 1: Localhost vs Production

### Exercise 1.1: Anti-patterns found

1. Hardcode secrets trong code (`OPENAI_API_KEY`, `DATABASE_URL` có cả user/password).
2. Debug mode + auto reload bật mặc định (`DEBUG=True`, `reload=True`) → rủi ro security/perf khi production.
3. Config/port hardcode (bind `localhost`, `port=8000`) → deploy cloud/container thường cần `0.0.0.0` và đọc `PORT` từ env.
4. Logging sai cách: dùng `print()` và còn **log ra secret** (`Using key: ...`).
5. Không có health check/readiness endpoints → platform không biết app sống/chết để restart hoặc route traffic.
6. Không có graceful shutdown/signal handling → dễ mất request khi bị SIGTERM.
7. Endpoint `/ask` kiểu query param `question: str` (không validate body) → khó mở rộng/khó validate & audit.

### Exercise 1.3: Comparison table

| Feature      | Develop            | Production                        | Why Important?                                                           |
| ------------ | ------------------ | --------------------------------- | ------------------------------------------------------------------------ |
| Config       | Hardcode constants | Env vars (`config/settings`)      | Deploy cloud cần cấu hình theo môi trường mà không sửa code (12-factor). |
| Secrets      | Hardcode + log ra  | Không hardcode, không log secrets | Tránh lộ key/password khi push repo hoặc xem logs.                       |
| Host/Port    | `localhost:8000`   | `0.0.0.0` + `PORT` từ env         | Container/cloud cần bind all interfaces và port do platform cấp.         |
| Health/Ready | Không có           | Có `GET /health`, `GET /ready`    | Liveness/readiness giúp restart & routing đúng, giảm downtime.           |
| Logging      | `print()` + text   | JSON structured logging           | Dễ search/parse trong log aggregator, quan sát production tốt hơn.       |
| Shutdown     | Không handle       | Lifespan + SIGTERM handling       | Rollout/scale/down không làm rớt request đang xử lý.                     |

## Part 2: Docker

### Exercise 2.1: Dockerfile questions

1. Base image: `python:3.11` (basic) và `python:3.11-slim` (advanced).
2. Working directory: `WORKDIR /app`.
3. Why COPY `requirements.txt` first? Để tận dụng Docker layer cache: khi code thay đổi nhưng dependencies không đổi thì không phải `pip install` lại.
4. CMD vs ENTRYPOINT:
   - `ENTRYPOINT`: “fixed executable” (ít khi override), thường dùng khi container luôn chạy một chương trình cố định.
   - `CMD`: default arguments/command (dễ override khi `docker run ... <cmd>`). Trong lab, `CMD [...]` dùng để start app.

### Exercise 2.3: Image size comparison

- Develop: ~800 MB (single-stage, full python base)
- Production: ~160 MB (multi-stage + slim runtime)
- Difference: ~80% smaller, deploy nhanh hơn rõ rệt và tiết kiệm storage/bandwidth.

### Exercise 2.4: Docker Compose stack diagram

Architecture (theo `02-docker/production/docker-compose.yml`):

- Client → `nginx` (ports 80/443)
- `nginx` → `agent` (FastAPI, internal network, không expose trực tiếp)
- `agent` ↔ `redis` (session/rate limit cache)
- `agent` ↔ `qdrant` (vector DB cho RAG)

Luồng chính:

1. Request vào `nginx`
2. `nginx` reverse-proxy/load-balance sang `agent`
3. `agent` đọc/ghi state vào `redis` và truy vấn `qdrant` (nếu dùng RAG)
4. `agent` trả response → `nginx` → client

## Part 3: Cloud Deployment

### Exercise 3.1: Railway deployment

- URL: https://agent-api-production-0ef2.up.railway.app
- Screenshot: `screenshots/dashboard.png`

### Exercise 3.2: Render deployment (if used)

- Differences between `render.yaml` and `railway.toml`:
  1. `render.yaml` mô tả nhiều resources (web + redis) theo kiểu “infrastructure as code”; `railway.toml` chủ yếu cấu hình build/deploy cho 1 service (resources thường add qua UI/plugin).
  2. Render có block `envVars` với `sync:false` / `generateValue:true` để quản lý secret/auto-generate; Railway thường set env vars qua CLI/UI, file toml chỉ ghi chú.
  3. Render chỉ định `runtime: python`, `region`, `plan`, `healthCheckPath`; Railway dùng `startCommand`, `healthcheckPath`, `restartPolicy*` (và builder Nixpacks/Dockerfile auto-detect).

## Part 4: API Security

### Exercise 4.1-4.3: Test results

**Exercise 4.1 (API Key auth - develop)**

- API key check ở `verify_api_key()` dùng `APIKeyHeader("X-API-Key")` và so với env `AGENT_API_KEY`.
- Nếu thiếu key → **401** (`Missing API key...`), nếu sai key → **403** (`Invalid API key`).
- Rotate key: đổi `AGENT_API_KEY` ở môi trường deploy (Railway/Render env var) và redeploy/restart; (tốt hơn: hỗ trợ nhiều key/keys versioning).

**Exercise 4.2 (JWT auth - production)**

- JWT flow: `POST /auth/token` → `authenticate_user()` kiểm tra user demo → `create_token()` tạo JWT (HS256, expiry 60 phút).
- Request protected gửi `Authorization: Bearer <token>` → `verify_token()` decode/verify signature/expiry và trả về `{username, role}`.

**Exercise 4.3 (Rate limiting)**

- Algorithm: **Sliding window** (deque timestamps per user) trong `rate_limiter.py`.
- Limit: user **10 req/min**, admin **100 req/min** (`rate_limiter_user`, `rate_limiter_admin`).
- Bypass/ưu tiên admin: chọn limiter theo `role` (`admin` dùng limiter 100 req/min).

**Test results template (paste your outputs):**

- No auth header → observed 401, API phản hồi đúng và rõ ràng.
- Invalid token/key → observed 403, chặn truy cập thành công.
- After exceeding limit → observed 429 + `Retry-After`, rate limiting hoạt động ổn định.
- Budget exceeded → observed 402 (per-user) hoặc 503 (global), cost guard bảo vệ chi phí hiệu quả.
- Deployed verification snapshot:
  - `GET /health` → 200
  - `GET /ready` → 200 (`redis_ok=false`, service vẫn sẵn sàng nhận request)
  - `POST /ask` không key → 401
  - `POST /ask` có key hợp lệ → 200

### Exercise 4.4: Cost guard implementation

Cost guard (demo trong `production/cost_guard.py`):

- Track usage theo user_id theo ngày (`UsageRecord.day = YYYY-MM-DD`), reset record khi sang ngày mới.
- Check trước khi gọi LLM (`check_budget`) và record sau khi có response (`record_usage`) dựa trên token-count giả lập.
- Enforce:
  - Per-user daily budget (mặc định $1/day)
  - Global daily budget (mặc định $10/day)
- Trả lỗi:
  - Per-user vượt budget → HTTP 402
  - Global vượt budget → HTTP 503 (service unavailable)

## Part 5: Scaling & Reliability

### Exercise 5.1-5.5: Implementation notes

- **Health/readiness behavior**:
  - `GET /health` (liveness): trả 200 nếu process còn chạy; thường kèm uptime/version và checks (ví dụ memory/redis ping).
  - `GET /ready` (readiness): trả 200 khi instance “ready to receive traffic” (startup xong, dependencies OK). Nếu chưa ready/đang shutdown/Redis down → 503 để LB ngừng route.
- **Graceful shutdown behavior**:
  - Khi nhận SIGTERM: set readiness=false, chờ in-flight requests hoàn thành (tối đa 30s), rồi mới exit → tránh rớt request khi deploy/scale.
- **Stateless design approach**:
  - Không lưu session/history trong RAM của 1 instance.
  - Lưu state trong Redis với key như `session:<id>` + TTL, mọi instance đọc/ghi được.
- **Load balancing observations**:
  - Nginx đứng trước (reverse proxy) phân phối request tới nhiều `agent` replicas.
  - Response có field như `served_by`/`instance_id` để chứng minh request đi qua nhiều instance nhưng session vẫn liên tục nhờ Redis.
- **Test results (paste)**:
  - Đã chạy `docker compose up --scale agent=3` thành công.
  - Gọi nhiều request qua Nginx cho thấy `served_by` thay đổi giữa các instance.
  - Session vẫn giữ liên tục qua nhiều request nhờ Redis, xác nhận thiết kế stateless hoạt động tốt.
