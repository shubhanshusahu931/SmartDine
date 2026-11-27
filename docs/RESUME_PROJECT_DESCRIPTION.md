# SmartDine — Resume Project Title, Description & Bullet Points

---

## 1. Recommended Project Titles

- **Full-Stack / Backend Role:**
  **SmartDine — Real-Time QR Restaurant Ordering & Operations Platform**
- **Full-Stack + Docker/CI-CD Role:**
  **SmartDine — Containerized Restaurant Management System with Automated CI/CD**

---

## 2. Tech Stack Line (Copy-Paste Below Title)

`Python, FastAPI, SQLAlchemy, MySQL 8.0, Redis, WebSockets, HTML5/CSS3/JavaScript, Nginx, Docker, Docker Compose, GitHub Actions`

---

## 3. Short Summary (2–3 Lines)

> Built and containerized a full-stack restaurant ordering and operations platform featuring QR-based table ordering, a real-time Kitchen Display System (KDS), Waiter floor management, automated GST billing with PDF invoices, and an automated Docker CI/CD pipeline using GitHub Actions.

---

## 4. ATS-Friendly Resume Bullet Points

- **Full-Stack Web Application:** Engineered a multi-role restaurant platform using **FastAPI, SQLAlchemy 2.0, MySQL 8.0, and Vanilla JavaScript**, featuring QR table ordering, live menu customization, online reservations, and **ReportLab** PDF tax invoice generation.
- **Real-Time Kitchen & Floor Sync:** Implemented a role-isolated **WebSockets** architecture (`kitchen_staff`, `waiter`, `restaurant_admin`, `guest`) for live order dispatch, waiter assistance alerts, and automatic table release upon bill payment.
- **Containerization & Reverse Proxy:** Containerized the FastAPI backend (multi-stage build with non-root user) and **Nginx** frontend reverse proxy using **Docker** and **Docker Compose** alongside **MySQL 8.0** and **Redis**.
- **CI/CD Automation:** Configured an automated **GitHub Actions** pipeline executing **Flake8** linting, **Pytest** suites, **Trivy** security scans, multi-image **Docker** builds to **GHCR**, and SSH-based **Docker Compose** deployment.

---

## 5. Key Interview Talking Points
1. **Why Docker & Docker Compose?** Ensures consistent environments across local development and production servers (`Nginx + FastAPI + MySQL + Redis`) with isolated networking and healthchecks.
2. **Why Nginx in Front of FastAPI?** Handles static asset caching, gzip compression, and proxies `/api/`, `/ws/` (WebSocket upgrades), `/uploads/`, and `/generated_qr/` to the backend container.
3. **How CI/CD Works:** Every push to GitHub triggers automated linting and unit tests; on `main`, GitHub Actions builds Docker images, scans for vulnerabilities with Trivy, pushes to GHCR, and deploys via Docker Compose.
