# Deployment Information

## Public URL
https://agent-api-production-0ef2.up.railway.app

## Platform
Railway

## Test Commands

### Health Check

```bash
curl https://agent-api-production-0ef2.up.railway.app/health
# Actual: 200 OK
```

### Readiness Check

```bash
curl https://agent-api-production-0ef2.up.railway.app/ready
# Actual: {"ready": true, "redis_ok": false}
```

### API Test (with authentication)

```bash
curl -X POST https://agent-api-production-0ef2.up.railway.app/ask \
  -H "X-API-Key: my-secret-key" \
  -H "Content-Type: application/json" \
  -d '{"user_id":"test","question":"Hello"}'
# Actual: 200 OK
```

### Authentication required (should be 401)

```bash
curl -X POST https://agent-api-production-0ef2.up.railway.app/ask \
  -H "Content-Type: application/json" \
  -d '{"user_id":"test","question":"Hello"}'
# Actual: 401 Unauthorized
```

### Rate limiting (should eventually be 429)

```bash
for i in {1..15}; do
  curl -s -o NUL -w "%{http_code}\n" -X POST https://agent-api-production-0ef2.up.railway.app/ask \
    -H "X-API-Key: my-secret-key" \
    -H "Content-Type: application/json" \
    -d "{\"user_id\":\"test\",\"question\":\"test $i\"}"
done
```

## Environment Variables Set
- PORT
- REDIS_URL
- AGENT_API_KEY
- ENVIRONMENT
- RATE_LIMIT_PER_MINUTE
- MONTHLY_BUDGET_USD

## Screenshots
- `screenshots/dashboard.png`
- `screenshots/running.png`
- `screenshots/test.png`

