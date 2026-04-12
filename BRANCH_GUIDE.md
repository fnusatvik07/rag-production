# Branch 14: Cloud Deployment & IaC

**Environment:** PROD
**Previous Branch:** `13-secrets-management`
**Next Branch:** `15-llm-fallback-and-retry`

---

## What Changed From Branch 13

| File | What Changed |
|------|-------------|
| `infra/terraform/main.tf` | **MOVED** from `infra/aws/` — enhanced AWS ECS Fargate config |
| `infra/terraform/env/staging.tfvars` | **MOVED** — staging environment config |
| `infra/terraform/env/prod.tfvars` | **MOVED** — production environment config |
| `.github/workflows/deploy-staging.yml` | **NEW** — Auto-deploy to staging on push to main |
| `.github/workflows/ci.yml` | Added Docker build + Trivy security scan job |
| `render.yaml` | **NEW** — Render.com PaaS deploy config (alternative to AWS) |

---

## Commands to Run

```bash
# Kill any existing processes on the ports
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"

# 1. Switch to this branch
git checkout 14-cloud-deployment

# 2. Show the Terraform infrastructure
cat infra/terraform/main.tf

# 3. Show the staging deploy workflow
cat .github/workflows/deploy-staging.yml

# 4. Show the Render config (simpler PaaS alternative)
cat render.yaml
```

### Walk through the Terraform resources

```bash
# Show all resources defined:
grep "^resource" infra/terraform/main.tf
```

```
resource "aws_vpc" "main"              # Virtual Private Cloud
resource "aws_subnet" "public"         # 2 subnets in 2 AZs
resource "aws_internet_gateway" "main" # Internet access
resource "aws_security_group" "alb"    # ALB security rules
resource "aws_security_group" "ecs"    # Container security rules
resource "aws_ecr_repository" "app"    # Docker image registry
resource "aws_secretsmanager_secret"   # API keys storage
resource "aws_ecs_cluster" "main"      # Container orchestration
resource "aws_ecs_task_definition"     # Container spec (CPU, RAM, image)
resource "aws_lb" "main"              # Load balancer
resource "aws_ecs_service" "app"      # Running containers
```

> "This is Infrastructure as Code. Every piece of cloud infrastructure is defined in code, version-controlled, and reviewable. No clicking around in the AWS console."

### Compare staging vs prod configs

```bash
diff infra/terraform/env/staging.tfvars infra/terraform/env/prod.tfvars
```

```
< cpu           = 512      →  cpu           = 1024
< memory        = 1024     →  memory        = 2048
< desired_count = 1        →  desired_count = 2
```

> "Same Terraform code, different variables. Staging gets 0.5 vCPU and 1 task. Prod gets 1 vCPU and 2 tasks for redundancy."

### Show the staging CD pipeline

```bash
cat .github/workflows/deploy-staging.yml
```

> "Push to main triggers CI, which then automatically deploys to staging. No manual steps. This is Continuous Deployment."

### Show Render as a simpler alternative

```bash
cat render.yaml
```

> "Not every app needs ECS + Terraform. Render.com provides Docker deployments in 30 seconds. Good for early-stage startups. Both options are available here."

### Start the Frontend

```bash
# Start the frontend (separate terminal)
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### Cleanup

```bash
# Cleanup (before switching branches)
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## IaC Benefits

| Manual (Console) | IaC (Terraform) |
|---|---|
| Click, click, click... | `terraform apply` |
| "Who changed the security group?" | `git blame` |
| Cannot reproduce | `terraform apply` on new account = identical infra |
| No review process | PR review for infra changes |
| Drift over time | `terraform plan` detects drift |

---

## Teaching Summary

> "Infrastructure as Code means cloud resources are defined in code files, just like the application. Changes can be reviewed, rolled back, and the entire infrastructure reproduced on a new account with one command. The staging CD pipeline means every merge to main automatically deploys."

**Next:** `git checkout 15-llm-fallback-and-retry` — Multi-provider LLM fallback with retry and circuit breaker.
