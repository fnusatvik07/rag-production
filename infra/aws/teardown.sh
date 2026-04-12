#!/usr/bin/env bash
# Tear down AWS STAGING/PROD environment
# WARNING: Use Terraform destroy if you provisioned with Terraform
set -euo pipefail

ENVIRONMENT="${AWS_ENVIRONMENT:-staging}"

echo "To tear down the $ENVIRONMENT environment:"
echo ""
echo "  Option 1 (Terraform — recommended):"
echo "    cd infra/aws"
echo "    terraform destroy -var-file=env/${ENVIRONMENT}.tfvars"
echo ""
echo "  Option 2 (manual):"
echo "    aws ecs delete-service --cluster documind-${ENVIRONMENT} --service documind --force"
echo "    aws ecs delete-cluster --cluster documind-${ENVIRONMENT}"
echo "    aws ecr delete-repository --repository-name documind-${ENVIRONMENT} --force"
echo "    aws secretsmanager delete-secret --secret-id documind-${ENVIRONMENT}/app-secrets --force-delete-without-recovery"
echo ""
echo "Press Ctrl+C to cancel, or Enter to run terraform destroy..."
read -r

cd "$(dirname "$0")"
terraform destroy -var-file="env/${ENVIRONMENT}.tfvars" -auto-approve
