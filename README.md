# Portfolio Website & Central API 🚀

**🌍 [View the Live Site: rajivwallace.com](https://rajivwallace.com)**

## 🚀 Overview

This repository contains the source code for my portfolio website and the **central API backend** serving data to my other applications. It showcases my journey as a self-taught Software Engineer transitioning from a career as a Scientific Researcher and NYC Asbestos Inspector into a passionate **Backend Developer** and **DevOps** practitioner.

More than just a digital resume, this application serves as a live demonstration of my ability to own the entire software development lifecycle—from writing code to managing bare-metal infrastructure. It highlights my capability to build, containerize, deploy, and monitor full-stack applications independently.

The application is built with a **Django REST backend** and a **React TypeScript frontend**. The entire stack is self-hosted on a bare-metal **Raspberry Pi 4B** in my [Home Lab](https://github.com/rajivghandi767/homelab-iac), orchestrated with **Docker**, and features a complete CI/CD pipeline using **GitHub Actions** for automated builds and zero-downtime deployments. Secrets are dynamically managed by **HashiCorp Vault**, and system health is monitored via **Prometheus** and **Grafana**.

## 🌟 Features & Technical Highlights

- **🚀 Central Django REST API (Smart Server)**: A scalable backend architecture serving dynamic, server-sorted content (`switcher_order`) for my projects, blog, and wallet, with N+1 query prefetching (`Post` prefetches `categories`, `Project` prefetches `tags`), bounded `?limit=` slicing, abstract `?tag=` filtering, shared slug/PK resolution (`get_object_by_pk_or_slug`), `Content-Disposition` resume downloads, `POST`-only rate-limited contact submissions (`20/hour`), and full static type checking (`mypy` + `django-stubs` + `djangorestframework-stubs`).
- **⚛️ React & TypeScript (Dumb Client)**: A modern, responsive, and strictly-typed frontend (`typescript-eslint` type-checked rules across `src/` and tests) built for performance, in-flight API request deduplication (`useApi`), and anchor-aware lazy section mounting (`LazySection`).
- **🐳 Consolidated Production Containerization**: In production, a multi-stage `portfolio-nginx` container builds and serves the compiled React SPA directly while reverse-proxying `/api/`, `/admin/`, `/health/`, and social-crawler SEO endpoints to `portfolio-backend`. Local development preserves hot-reloading containers via `docker-compose.yml`.
- **🤖 Automated CI/CD (GitHub Actions)**: A robust pipeline that automatically runs tests, builds Docker images, and deploys updates to my production server upon merging to `main`.
- **🔐 Enterprise-Grade Secrets Management**: Integration with HashiCorp Vault to securely inject environment variables dynamically, completely eliminating hardcoded secrets.
- **🔴 Aggressive Redis Caching**: Bypasses ORM lookups and JSON rendering to accelerate API response times (see Performance Optimization below).
- **🥧 Bare-Metal Self-Hosting**: Production environment successfully runs on constrained hardware (Raspberry Pi 4B running DietPi) within a highly segmented Ubiquiti network.
- **Observability**: Integrated Prometheus & Grafana stack (Node Exporter, cAdvisor) for real-time performance tracking and system health monitoring, with automated Alertmanager triggers sent to Discord.

### Performance Optimization

As a public-facing portfolio and blog, traffic is overwhelmingly read-heavy. The Django REST Framework (DRF) backend is optimized to handle viral traffic spikes using industry-standard caching middlewares:

- **Versioned Dispatch Interception:** A namespace-versioned `@versioned_cache_page` decorator wraps the DRF ViewSets and social-crawler SEO endpoints (`/api/seo/home/`, `/api/seo/blog/<slug>/`), intercepting the request lifecycle before it reaches Postgres or the JSON renderer.
- **O(1) Write-Time Invalidation:** Django `post_save`, `post_delete`, and `m2m_changed` signals rotate only the affected namespace token after transaction commit (`transaction.on_commit`), so Django Admin edits reflect immediately without flushing Redis sessions or DRF throttle counters.
- **Instant Response Times:** Complex ORM operations for fetching serialized blog posts, categories, projects, and `?limit=`-bounded lists are bypassed entirely, serving pagination-free responses directly from Redis memory for ultra-fast, sub-10ms delivery.

---

## 🔧 Technologies Used

### **Backend**

- 🐍 Python
- 🚀 Django & Django REST Framework
- ⚡ uv (Deterministic Package & Dependency Management)

### **Frontend**

- ⚛️ React
- 🔵 TypeScript
- 🍃 Tailwind CSS

### **Database & Caching**

- 🐘 PostgreSQL (Containerized within a private database network)
- 🔴 Redis (In-memory data store for high-speed caching)

### **DevOps & Infrastructure**

- 🐳 Docker & Docker Compose
- 🤖 GitHub Actions (CI/CD)
- 🔐 HashiCorp Vault
- 🌐 Nginx Proxy Manager & Cloudflare (Ingress & DNS)
- 📈 Prometheus, Grafana & Alertmanager
- 🥧 Raspberry Pi 4B (DietPi OS) & Ubiquiti UniFi Hardware

---

## 📂 Project Structure

```text
.
├── 📁 backend/
│   ├── 📝 blog/
│   ├── 📧 contacts/
│   ├── 🏥 health_check/
│   ├── ℹ️ info/
│   ├── 🏗️ projects/
│   ├── 💳 wallet/
│   ├── ⚙️ config/
│   ├── 🔍 mypy.ini
│   ├── 📦 pyproject.toml
│   ├── 🔒 uv.lock
│   ├── 🐳 Dockerfile
│   ├── 🐳 Dockerfile.prod
│   └── 🚀 manage.py
├── 📁 frontend/
│   ├── 📁 src/
│   └── 🐳 Dockerfile
├── 📁 nginx/
│   ├── 🌐 nginx.conf
│   └── 🐳 Dockerfile
├── 📁 terraform/
│   ├── ☁️ main.tf
│   ├── ⚙️ provider.tf
│   └── 🔧 variables.tf
├── 🐳 docker-compose.yml
├── 🐳 docker-compose.prod.yml
├── 📄 .env.example
└── 📄 README.md
```

---

## 🚀 Deployment & Infrastructure (Production)

This project is deployed in a custom [Home Lab](https://github.com/rajivghandi767/homelab-iac) environment. The architecture is designed to mimic enterprise DevOps workflows on a micro-scale, incorporating Zero-Trust network segmentation and strict access controls.

### Infrastructure & Networking

- **Network Segmentation**: Incoming traffic routes through **Cloudflare** into a **Ubiquiti UXG-Fiber Gateway**, mapped strictly to an isolated **Homelab VLAN**. This VLAN enforces a Zero-Trust posture, blocking unauthorized lateral movement across personal subnets.
- **Host**: 🥧 Raspberry Pi 4B running a headless Debian distro (DietPi).
- **Reverse Proxy & Routing**: 🌐 Nginx Proxy Manager handles request routing, terminating SSL connections before proxying requests into isolated Docker networks.
- **Database Tier**: Connects to a self-hosted PostgreSQL instance running on a dedicated, isolated `database` Docker network. User roles and catalogs are provisioned dynamically via initialization scripts.

### CI/CD Pipeline

> [!NOTE]
> **CI/CD Evolution:** This project is deployed using a decentralized **GitHub Actions** edge runner, having migrated from a legacy Jenkins/JVM monolith to optimize compute overhead and security. 
> The legacy Groovy pipelines have been preserved for historical context in the [`archive/jenkins-pipeline`](https://github.com/rajivghandi767/portfolio-website/tree/archive/jenkins-pipeline) branch.



**GitHub Actions** monitors the `main` branch. On commit:

1.  Automated tests and static checks are executed (`python manage.py test`, `mypy .`, `Dockerfile.prod` + `gunicorn --check-config`, `npm ci`, `eslint`, `tsc -b && vite build`, and `vitest`).
2.  Docker images are built, tagged, and pushed to a **Private GitHub Container Registry**.
3.  **HashiCorp Vault** is securely queried during the deploy stage to dynamically inject environment variables into the host agent.
4.  The production environment immediately pulls the new images and updates the containers via host-serialized (`flock`) rolling restarts (`docker compose up -d --wait`) with automatic rollback on healthcheck failure.
5.  Build and deployment reports (with Triggered, Server Started, and Finished/Duration timestamps) are dispatched via **Discord Webhooks**.

---

## 💻 Local Replication

This section details how to replicate this environment locally. Everything is fully plug-and-play for local development without the need to modify `docker-compose.yml` configurations or environment paths manually.

> ⚠️ **Architecture Note:** To ensure strict parity with the production environment and eliminate local dependency issues, this project is exclusively containerized. Please ensure you have Docker installed before proceeding.

### Prerequisites

- 🐳 Docker & Docker Compose

### Getting Started

Local `docker-compose.yml` and `Dockerfile` configurations are already set to build directly from the source code folder for local development rather than pulling registry images. The `docker-compose.yml` is hardcoded to use `.env.example`, so absolutely no environment configuration is required.

**Spin up the stack:**
```bash
docker compose up -d --build
```
*Note: The database migrations and seed data scripts are automatically executed during container startup!*

**Accessing Local Services:**

- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000`

---

## 📄 License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for more details.

---

## 📬 Let's Connect

**Rajiv Wallace**  
*Self-taught Software Engineer based in NYC (originally from Dominica 🇩🇲). Aviation nerd, Formula One fan, Chelsea FC supporter, and passionate about robust Backend Development and bare-metal DevOps.*

[![LinkedIn](https://img.shields.io/badge/LinkedIn-0A66C2?style=flat-square&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/rajiv-wallace)
[![Email](https://img.shields.io/badge/Email-EA4335?style=flat-square&logo=gmail&logoColor=white)](mailto:dev@rajivwallace.com)
[![Portfolio](https://img.shields.io/badge/Portfolio-000000?style=flat-square&logo=dev.to&logoColor=white)](https://rajivwallace.com)
