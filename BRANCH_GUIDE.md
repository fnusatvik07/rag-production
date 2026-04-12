# Branch 14: Cloud Deployment & IaC

**Environment:** PROD
**Previous Branch:** `13-secrets-management`
**Next Branch:** `15-llm-fallback-and-retry`

---

## What Changed From Branch 13

| File | What Changed |
|------|-------------|
| `infra/terraform/main.tf` | **MOVED** from `infra/aws/` - enhanced AWS ECS Fargate config |
| `infra/terraform/env/staging.tfvars` | **MOVED** - staging environment variables |
| `infra/terraform/env/prod.tfvars` | **MOVED** - production environment variables |
| `.github/workflows/deploy-staging.yml` | **NEW** - Auto-deploy to staging on push to main |
| `.github/workflows/ci.yml` | Added Docker build + Trivy security scan job |
| `render.yaml` | **NEW** - Render.com PaaS deploy config (alternative to AWS) |

---

## Setup

```bash
git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout 14-cloud-deployment
uv sync

lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"
```

---

## Try It

### 1. List every Terraform resource

```bash
grep "^resource" infra/terraform/main.tf
```

You will see resources for VPC, subnets, internet gateway, security groups, ECR repository, Secrets Manager, ECS cluster, task definition, load balancer, and ECS service. Every piece of AWS infrastructure is defined in code - no console clicking.

### 2. Compare staging vs production sizing

```bash
diff infra/terraform/env/staging.tfvars infra/terraform/env/prod.tfvars
```

Staging: 512 CPU (0.5 vCPU), 1024 MB RAM, 1 task. Prod: 1024 CPU (1 vCPU), 2048 MB RAM, 2 tasks for redundancy. Same Terraform code, different variable files.

### 3. Look at the staging CD pipeline

```bash
cat .github/workflows/deploy-staging.yml
```

Pushing to `main` triggers this workflow. It logs into ECR, builds the Docker image, pushes it, then tells ECS to deploy the new image. No manual steps - that is Continuous Deployment.

### 4. Look at the Render alternative

```bash
cat render.yaml
```

Not every app needs ECS + Terraform. Render.com provides Docker deployments from a single YAML file. Secrets marked `sync: false` are set manually in the Render dashboard - they never appear in the repo. `generateValue: true` on JWT_SECRET means Render auto-generates a secure random string.

### 5. Preview a Terraform plan (dry run - no AWS account needed)

```bash
cd infra/terraform
terraform init 2>&1 | tail -3
terraform plan -var-file=env/staging.tfvars 2>&1 | head -30
```

`terraform plan` shows what would be created without creating anything. Even without AWS credentials, `terraform init` downloads the provider plugins and `plan` shows the resource graph. With credentials, `terraform apply` creates the actual infrastructure.

### 6. Check the CI pipeline for Docker + security scanning

```bash
cat .github/workflows/ci.yml
```

Look for the Docker build job and the Trivy security scan step. CI now builds the container image and scans it for vulnerabilities before it can be deployed.

---

## Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 - the app works exactly as before. IaC changes are infrastructure-only and do not affect the application runtime.

---

## Cleanup

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## Summary

This branch moves infrastructure into code. Terraform defines the full AWS stack - VPC, ECS Fargate, ALB, ECR, Secrets Manager - and variable files control sizing per environment. A staging CD pipeline auto-deploys on every push to main. Render.yaml provides a simpler PaaS alternative for teams that do not need full AWS control.

**Next:** `git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout 15-llm-fallback-and-retry`
