## Deployment Information

Platform: Render

Application URL:
https://store-locator-service-6z0j.onrender.com

Swagger URL:
https://store-locator-service-6z0j.onrender.com/docs

Health Check:
https://store-locator-service-6z0j.onrender.com/health

Database:
Render PostgreSQL

Production start command:

```bash
gunicorn app.main:app -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:$PORT
