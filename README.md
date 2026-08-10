# ⚡ PulseOps Kubernetes Orchestration Platform

![Kubernetes](https://img.shields.io/badge/Kubernetes-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white)
![Minikube](https://img.shields.io/badge/Minikube-226CFF?style=for-the-badge&logo=minikube&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![NGINX Ingress](https://img.shields.io/badge/NGINX_Ingress-009639?style=for-the-badge&logo=nginx&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-DC382D?style=for-the-badge&logo=redis&logoColor=white)

A production-style, declarative Kubernetes stack for a self-hosted micro-observability application and database backup pipeline. Built for local development and validation on Minikube, this platform features decoupled asynchronous workers, persistent storage, in-memory caching, NGINX Ingress path-based routing, and automated database maintenance via Kubernetes CronJobs.

---

## 🏗️ System Architecture

Traffic enters the cluster through the **NGINX Ingress Controller**, routing requests mapped to `app.pulseops.local` directly to the `pulseops-f-service` within the `pulseops-staging` namespace. Background workers independently process monitoring tasks from **Redis**, and long-term health metrics and state are stored in **PostgreSQL** backed by local hostPath persistent storage.

```text
[ Browser / Client ] 
        │ (app.pulseops.local)
        ▼
┌────────────────────────────────────────────────────────────────────────┐
│  Minikube Cluster (Docker Driver)                                      │
│                                                                        │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ NGINX Ingress Controller (Port 80 / 443)                         │  │
│  └─────────────────┬────────────────────────────────────────────────┘  │
│                    │                                                   │
│  Namespace: pulseops-staging                                           │
│                    │                                                   │
│                    ▼                                                   │
│  ┌─────────────────────────────────┐                                   │
│  │ pulseops-f-service (Port 80)    │                                   │
│  └─────────────────┬───────────────┘                                   │
│                    │                                                   │
│                    ▼                                                   │
│  ┌─────────────────────────────────┐                                   │
│  │ App Pod (pulseops-app:v1)       │                                   │
│  │ Container Port: 5000            │                                   │
│  └────────┬─────────────────┬──────┘                                   │
│           │                 │                                          │
│           ▼                 ▼                                          │
│  ┌────────────────┐  ┌───────────────┐        ┌─────────────────────┐  │
│  │ Redis Cache    │  │ PostgreSQL DB │◀───────│ CronJob (Backup)    │  │
│  │ (redis-service)│  │ (db-service)  │        │ (pg_dump -> PVC)    │  │
│  └────────────────┘  └───────┬───────┘        └─────────────────────┘  │
│                              │                                         │
│                              ▼                                         │
│                      ┌───────────────┐                                 │
│                      │ Persistent    │                                 │
│                      │ Volume (PV)   │                                 │
│                      └───────────────┘                                 │
└────────────────────────────────────────────────────────────────────────┘

```

---

## 📁 Repository Structure

```text
pulseops-k8s-platform/
├── app/                        # Application source code & Dockerfile
│   ├── app.py                  # Web application logic
│   └── Dockerfile              # App container image build logic
├── worker/                     # Asynchronous background worker logic
│   ├── worker.py               # Health-check polling & processing script
│   └── Dockerfile              # Worker container image build logic
├── k8s/                        # Declarative Kubernetes Manifests
│   ├── kustomization.yaml      # Kustomize aggregation manifest
│   ├── 01-namespace.yaml       # Namespace definition (pulseops-staging)
│   ├── 02-configmap.yaml       # Environment configuration logic
│   ├── 03-secret.yaml          # Encrypted runtime database credentials
│   ├── 04-postgres-pv.yaml     # PersistentVolume (HostPath bound)
│   ├── 05-postgres-pvc.yaml    # PersistentVolumeClaim for database
│   ├── 06-postgres-db.yaml     # PostgreSQL Deployment & Service
│   ├── 07-redis.yaml           # Redis Deployment & Service
│   ├── 08-app-deployment.yaml  # Web App Deployment & Service
│   ├── 09-worker.yaml          # Background Worker Deployment
│   ├── 10-ingress.yaml         # NGINX Ingress rules & host mapping
│   └── 11-cronjob.yaml         # Scheduled pg_dump database maintenance
├── README.md                   # Project documentation
└── .gitignore                  # Git tracking rules

```

---

## 🛠️ Tech Stack & Tools

* **Orchestration:** Kubernetes (v1.28+), Minikube
* **Manifest Management:** Kustomize
* **Ingress Controller:** NGINX Ingress Addon
* **Databases:** PostgreSQL 15, Redis 7 (In-Memory Queue/Cache)
* **Container Runtime:** Docker

---

## 🚀 Local Deployment Guide

Follow these step-by-step instructions to deploy the entire stack locally on Minikube.

### Prerequisites

Ensure you have the following installed on your machine:

* [Docker Desktop](https://www.docker.com/)
* [Minikube](https://minikube.sigs.k8s.io/docs/start/)
* [kubectl](https://kubernetes.io/docs/tasks/tools/)

---

### Step 1: Start Minikube & Enable Ingress

Start the local cluster using the Docker driver and enable the NGINX Ingress addon:

```bash
minikube start --driver=docker
minikube addons enable ingress

```

### Step 2: Build & Load Application Container Images

Build your application and background worker Docker images locally, then push them directly into the Minikube environment:

```bash
# Build images locally
docker build -t pulseops-app:v1 ./app
docker build -t pulseops-worker:v1 ./worker

# Load images into Minikube container runtime
minikube image load pulseops-app:v1
minikube image load pulseops-worker:v1

```

### Step 3: Deploy Kubernetes Manifests

Apply all declarative manifests using Kustomize:

```bash
kubectl apply -k ./k8s

```

Verify that the namespace, pods, services, volume claims, and ingress are up and running:

```bash
kubectl get all -n pulseops-staging
kubectl get pv,pvc -n pulseops-staging
kubectl get ingress -n pulseops-staging

```

---

## 🌐 Local Network & Ingress Routing

Because Minikube runs inside an isolated Docker container, Ingress traffic must be tunneled to `localhost` (`127.0.0.1`), and your system DNS must resolve `app.pulseops.local` accordingly.

### 1. Run Minikube Tunnel

In a **separate administrative terminal**, start and keep the tunnel running:

```bash
minikube tunnel

```

### 2. Configure Local DNS Host Entry

Map the custom domain `app.pulseops.local` to your local loopback address (`127.0.0.1`).

* **Windows:** Open PowerShell or Notepad as **Administrator** and edit `C:\Windows\System32\drivers\etc\hosts`:
```text
127.0.0.1  app.pulseops.local

```


* **Linux / macOS:** Run:
```bash
echo "127.0.0.1 app.pulseops.local" | sudo tee -a /etc/hosts

```



### 3. Access the Application

Open your web browser and navigate to:

```text
[http://app.pulseops.local](http://app.pulseops.local)

```

---

## 🔒 Configuration & Decoupling Patterns

* **Namespace Isolation:** All platform workloads are logically grouped and bounded within the `pulseops-staging` namespace.
* **Secrets & ConfigMaps:** Application environment logic (`REDIS_HOST`, `POSTGRES_HOST`) is dynamically mapped via ConfigMaps, while credentials (`POSTGRES_USER`, `POSTGRES_PASSWORD`) are securely mounted via Kubernetes Secrets.
* **Storage Persistence:** Database storage uses an explicit `PersistentVolume` (`postgres-pv`) bound via a `hostPath` mount (`/mnt/c/data/postgres-data`), ensuring database state survives pod teardowns or cluster restarts.
* **Database Maintenance:** A scheduled `CronJob` runs automated `pg_dump` commands to dump PostgreSQL data onto a persistent backup volume on a scheduled cadence.

---

## 🧹 Cleanup Instructions

To stop and remove all deployed Kubernetes resources and tear down the cluster:

```bash
# Delete Kubernetes resources
kubectl delete -k ./k8s

# Stop Minikube
minikube stop

```
