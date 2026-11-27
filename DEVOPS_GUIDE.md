# SmartDine — Docker & GitHub Actions CI/CD Guide

Is project me ek clean, production-ready **Docker + Docker Compose + GitHub Actions CI/CD** architecture use kiya gaya hai.

---

## 1. Architecture Flow

```mermaid
flowchart LR
    DEV["Developer (git push)"] --> GHA["GitHub Actions CI/CD"]
    GHA --> TEST["Flake8 Lint + Pytest"]
    TEST --> BUILD["Multi-Stage Docker Build"]
    BUILD --> GHCR["GitHub Container Registry (GHCR)"]
    GHCR --> SCAN["Trivy Security Scan"]
    SCAN --> DEPLOY["Server: docker compose up -d"]
```

---

## 2. Docker Stack (`docker-compose.yml`)

| Service | Technology | Purpose |
| :--- | :--- | :--- |
| **frontend** | Nginx 1.25 Alpine (`frontend/Dockerfile`) | Serves static UI, reverse-proxies `/api/`, `/ws/`, `/uploads/`, `/generated_qr/` to backend |
| **backend** | Python 3.11 FastAPI (`Dockerfile`) | Multi-stage rootless container running Uvicorn API & WebSockets |
| **db** | MySQL 8.0 | Primary relational database with persistent volume & healthcheck |
| **redis** | Redis 7 Alpine | Caching & real-time pub/sub support |

---

## 3. Local Development Commands

```powershell
# Start complete stack (build + run in background)
docker compose up -d --build

# Check container status
docker compose ps

# View backend logs
docker compose logs -f backend

# Stop containers
docker compose down
```

- **Website:** `http://localhost`
- **Backend API Docs:** `http://localhost:8001/api/docs`

---

## 4. GitHub Actions CI/CD (`.github/workflows/ci-cd.yml`)

Har `push` ya `pull_request` par automatically run hota hai:
1. **Test & Lint:** Python 3.11 environment me `flake8` aur `pytest` run karta hai.
2. **Build & Push:** `main` branch par push hone par Backend aur Frontend ke Docker images build karke `ghcr.io` par push karta hai.
3. **Security Scan:** Aqua Trivy se HIGH/CRITICAL vulnerabilities scan karta hai.
4. **Deploy (Optional SSH):** Agar GitHub Repository Variable `ENABLE_SSH_DEPLOY=true` aur SSH secrets (`SERVER_HOST`, `SERVER_USER`, `SERVER_SSH_KEY`) set hain, toh server par automatically `docker compose up -d --build` run karta hai.
