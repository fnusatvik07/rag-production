#!/usr/bin/env bash
# ============================================================================
# DocuMind PROD — Deploy to AWS ECS Fargate (Production)
# ============================================================================
#
# This wraps Terraform for production deployment.
# For CI/CD, use the GitHub Actions workflow: .github/workflows/deploy-prod.yml
#
# Prerequisites:
#   1. AWS CLI v2:    brew install awscli
#   2. Configured:    aws configure
#   3. Terraform:     brew install terraform
#   4. Docker:        docker --version
#   5. Env vars:      OPENAI_API_KEY, MILVUS_URI, MILVUS_TOKEN
#
# Usage:
#   chmod +x infra/terraform/deploy.sh
#   ./infra/terraform/deploy.sh [staging|prod]
# ============================================================================
set -euo pipefail

ENVIRONMENT="${1:-staging}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
TFVARS="${SCRIPT_DIR}/env/${ENVIRONMENT}.tfvars"

if [ ! -f "$TFVARS" ]; then
  echo "ERROR: $TFVARS not found. Use 'staging' or 'prod'."
  exit 1
fi

echo "============================================"
echo "  DocuMind -> AWS ECS Fargate ($ENVIRONMENT)"
echo "============================================"
echo ""

# ------- Pre-flight -------
command -v aws >/dev/null 2>&1 || { echo "ERROR: AWS CLI not installed"; exit 1; }
command -v terraform >/dev/null 2>&1 || { echo "ERROR: Terraform not installed"; exit 1; }
command -v docker >/dev/null 2>&1 || { echo "ERROR: Docker not installed"; exit 1; }

AWS_REGION=$(grep aws_region "$TFVARS" | awk -F'"' '{print $2}')
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
APP_NAME=$(grep app_name "$TFVARS" | awk -F'"' '{print $2}')
ECR_REPO="${APP_NAME}-${ENVIRONMENT}"
ECR_URI="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${ECR_REPO}"

# ------- Step 1: Terraform -------
echo "[1/4] Running Terraform..."
cd "$SCRIPT_DIR"
terraform init -input=false
terraform apply -var-file="env/${ENVIRONMENT}.tfvars" -auto-approve

# ------- Step 2: Build & Push -------
echo "[2/4] Building Docker image..."
cd "$SCRIPT_DIR/../.."
docker build -t "${ECR_URI}:latest" .

echo "[3/4] Pushing to ECR..."
aws ecr get-login-password --region "$AWS_REGION" | \
  docker login --username AWS --password-stdin "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"
docker push "${ECR_URI}:latest"

# ------- Step 3: Deploy -------
echo "[4/4] Deploying to ECS..."
aws ecs update-service \
  --cluster "${ECR_REPO}" \
  --service "${APP_NAME}" \
  --force-new-deployment \
  --region "$AWS_REGION" \
  --output text

echo "Waiting for deployment to stabilize..."
aws ecs wait services-stable \
  --cluster "${ECR_REPO}" \
  --services "${APP_NAME}" \
  --region "$AWS_REGION"

ALB_DNS=$(aws elbv2 describe-load-balancers \
  --names "${ECR_REPO}" \
  --region "$AWS_REGION" \
  --query "LoadBalancers[0].DNSName" \
  --output text)

echo ""
echo "============================================"
echo "  $ENVIRONMENT Deployment Complete!"
echo "============================================"
echo "  URL:      http://$ALB_DNS"
echo "  Health:   http://$ALB_DNS/api/health"
echo "  Docs:     http://$ALB_DNS/docs"
echo "============================================"
