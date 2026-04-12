#!/usr/bin/env bash
# ============================================================================
# DocuMind STAGING — Quick Deploy to AWS ECS Fargate
# ============================================================================
#
# This is the FAST path (no Terraform). For IaC, use main.tf instead.
#
# Prerequisites:
#   1. AWS CLI v2:    brew install awscli
#   2. Configured:    aws configure  (Access Key + Secret + region us-east-1)
#   3. Docker:        docker --version  (needed to build image)
#   4. Env vars:      OPENAI_API_KEY, MILVUS_URI, MILVUS_TOKEN must be set
#
# Usage:
#   chmod +x infra/aws/deploy.sh
#   ./infra/aws/deploy.sh
#
# Teardown:
#   ./infra/aws/teardown.sh
# ============================================================================
set -euo pipefail

AWS_REGION="${AWS_REGION:-us-east-1}"
APP_NAME="${AWS_APP_NAME:-documind}"
ENVIRONMENT="${AWS_ENVIRONMENT:-staging}"
CLUSTER_NAME="${APP_NAME}-${ENVIRONMENT}"
SERVICE_NAME="${APP_NAME}"
ECR_REPO="${APP_NAME}-${ENVIRONMENT}"
SECRETS_NAME="${APP_NAME}-${ENVIRONMENT}/app-secrets"

echo "============================================"
echo "  DocuMind STAGING -> AWS ECS Fargate"
echo "============================================"
echo "  Region:    $AWS_REGION"
echo "  Cluster:   $CLUSTER_NAME"
echo "  Service:   $SERVICE_NAME"
echo "============================================"
echo ""

# ------- Pre-flight checks -------
command -v aws >/dev/null 2>&1 || { echo "ERROR: AWS CLI not installed. Run: brew install awscli"; exit 1; }
command -v docker >/dev/null 2>&1 || { echo "ERROR: Docker not installed."; exit 1; }
aws sts get-caller-identity >/dev/null 2>&1 || { echo "ERROR: AWS not configured. Run: aws configure"; exit 1; }

: "${OPENAI_API_KEY:?ERROR: Set OPENAI_API_KEY}"
: "${MILVUS_URI:?ERROR: Set MILVUS_URI}"
: "${MILVUS_TOKEN:?ERROR: Set MILVUS_TOKEN}"

AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ECR_URI="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${ECR_REPO}"

# ------- Step 1: Create ECR Repository -------
echo "[1/7] Creating ECR repository..."
aws ecr create-repository \
  --repository-name "$ECR_REPO" \
  --region "$AWS_REGION" \
  --image-scanning-configuration scanOnPush=true \
  --output text 2>/dev/null || echo "  (repository already exists)"

# ------- Step 2: Build & Push Docker Image -------
echo "[2/7] Logging into ECR..."
aws ecr get-login-password --region "$AWS_REGION" | \
  docker login --username AWS --password-stdin "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"

echo "[3/7] Building Docker image..."
docker build -t "${ECR_URI}:latest" .

echo "[4/7] Pushing to ECR..."
docker push "${ECR_URI}:latest"

# ------- Step 3: Store Secrets -------
echo "[5/7] Storing secrets in Secrets Manager..."
aws secretsmanager create-secret \
  --name "$SECRETS_NAME" \
  --region "$AWS_REGION" \
  --output text 2>/dev/null || true

aws secretsmanager put-secret-value \
  --secret-id "$SECRETS_NAME" \
  --region "$AWS_REGION" \
  --secret-string "{\"OPENAI_API_KEY\":\"${OPENAI_API_KEY}\",\"MILVUS_URI\":\"${MILVUS_URI}\",\"MILVUS_TOKEN\":\"${MILVUS_TOKEN}\"}"

# ------- Step 4: Deploy with Terraform (recommended) -------
echo "[6/7] Deploying infrastructure with Terraform..."
echo "  For first-time setup, run:"
echo "    cd infra/aws"
echo "    terraform init"
echo "    terraform apply -var-file=env/staging.tfvars"
echo ""
echo "  For subsequent deploys (image update only):"

# ------- Step 5: Force new deployment -------
echo "[7/7] Forcing new ECS deployment..."
aws ecs update-service \
  --cluster "$CLUSTER_NAME" \
  --service "$SERVICE_NAME" \
  --force-new-deployment \
  --region "$AWS_REGION" \
  --output text 2>/dev/null && {
    echo "Waiting for deployment to stabilize..."
    aws ecs wait services-stable \
      --cluster "$CLUSTER_NAME" \
      --services "$SERVICE_NAME" \
      --region "$AWS_REGION"
} || echo "  (ECS service not yet created — run Terraform first)"

# ------- Get ALB URL -------
ALB_DNS=$(aws elbv2 describe-load-balancers \
  --names "$CLUSTER_NAME" \
  --region "$AWS_REGION" \
  --query "LoadBalancers[0].DNSName" \
  --output text 2>/dev/null || echo "N/A — run terraform apply first")

echo ""
echo "============================================"
echo "  Deployment Complete!"
echo "============================================"
echo "  ALB URL:    http://$ALB_DNS"
echo "  Health:     http://$ALB_DNS/api/health"
echo "  API Docs:   http://$ALB_DNS/docs"
echo ""
echo "  View logs:  aws logs tail /ecs/$CLUSTER_NAME --follow"
echo "  Delete:     ./infra/aws/teardown.sh"
echo "============================================"
