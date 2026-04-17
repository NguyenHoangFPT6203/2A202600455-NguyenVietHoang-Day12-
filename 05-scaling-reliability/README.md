# Section 5 — Scaling & Reliability

## Mục tiêu
- Health check + readiness probe (`GET /health`, `GET /ready`)
- Graceful shutdown (SIGTERM)
- Stateless design với Redis (scale nhiều instances không mất session)
- Load balancing với Nginx

---

## develop/ — Health + Readiness + Graceful shutdown

```bash
cd 05-scaling-reliability/develop
pip install -r requirements.txt
python app.py
```

Test:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/ready
curl -X POST "http://localhost:8000/ask?question=hello"
```

---

## production/ — Stateless + Redis + Nginx LB

Chạy stack (từ repo root):

```bash
docker compose -f 05-scaling-reliability/production/docker-compose.yml up --scale agent=3
```

Test qua Nginx:

```bash
curl http://localhost:8080/health
```

Gợi ý: chạy script `test_stateless.py` (nếu có trong folder production) để thấy `served_by` thay đổi giữa instances nhưng session vẫn giữ nhờ Redis.

