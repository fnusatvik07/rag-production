# ============================================================================
# DocuMind DEV — Azure App Service Deployment
# ============================================================================
#
# Why App Service (not Container Apps)?
#   Branch 05 has no Dockerfile yet. App Service deploys Python source directly.
#   Azure builds the app using Oryx (detects requirements.txt + pyproject.toml).
#
# Prerequisites:
#   1. Azure CLI installed & logged in:  az login
#   2. Terraform >= 1.5 installed
#
# Usage:
#   cd infra/azure
#   terraform init
#   terraform plan -var-file=env/dev.tfvars
#   terraform apply -var-file=env/dev.tfvars
#
# Quick alternative (no Terraform):
#   ./deploy.sh
# ============================================================================

terraform {
  required_version = ">= 1.5"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.100"
    }
  }
}

provider "azurerm" {
  features {}
}

# ---------------------------------------------------------------------------
# Variables
# ---------------------------------------------------------------------------

variable "location" {
  description = "Azure region"
  type        = string
  default     = "eastus"
}

variable "environment" {
  description = "Environment name"
  type        = string
  default     = "dev"
}

variable "app_name" {
  description = "Application name"
  type        = string
  default     = "documind"
}

variable "sku_name" {
  description = "App Service Plan SKU (B1=Basic, S1=Standard)"
  type        = string
  default     = "B1"
}

locals {
  name_prefix = "${var.app_name}-${var.environment}"
}

# ---------------------------------------------------------------------------
# Resource Group
# ---------------------------------------------------------------------------

resource "azurerm_resource_group" "main" {
  name     = "${local.name_prefix}-rg"
  location = var.location

  tags = {
    Environment = var.environment
    Project     = var.app_name
  }
}

# ---------------------------------------------------------------------------
# App Service Plan (Linux)
# ---------------------------------------------------------------------------

resource "azurerm_service_plan" "main" {
  name                = "${local.name_prefix}-plan"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  os_type             = "Linux"
  sku_name            = var.sku_name

  tags = {
    Environment = var.environment
  }
}

# ---------------------------------------------------------------------------
# App Service (Python 3.11)
# ---------------------------------------------------------------------------

resource "azurerm_linux_web_app" "main" {
  name                = local.name_prefix
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  service_plan_id     = azurerm_service_plan.main.id

  site_config {
    application_stack {
      python_version = "3.11"
    }
    # FastAPI needs uvicorn — Oryx default is gunicorn
    app_command_line = "pip install . && python -m uvicorn rag_pipeline.api:app --host 0.0.0.0 --port 8000"
    always_on        = false # save cost in dev
  }

  app_settings = {
    # Build settings
    SCM_DO_BUILD_DURING_DEPLOYMENT = "true"
    ENABLE_ORYX_BUILD              = "true"

    # App settings
    APP_ENV    = var.environment
    WEBSITE_PORT = "8000"

    # Secrets — set these after deployment via:
    #   az webapp config appsettings set --name documind-dev \
    #     --resource-group documind-dev-rg \
    #     --settings OPENAI_API_KEY=sk-... MILVUS_URI=... MILVUS_TOKEN=...
  }

  tags = {
    Environment = var.environment
  }
}

# ---------------------------------------------------------------------------
# Outputs
# ---------------------------------------------------------------------------

output "app_url" {
  description = "Application URL"
  value       = "https://${azurerm_linux_web_app.main.default_hostname}"
}

output "resource_group" {
  description = "Resource group name (for cleanup: az group delete --name <this>)"
  value       = azurerm_resource_group.main.name
}

output "set_secrets_command" {
  description = "Run this to set API keys after deployment"
  value       = "az webapp config appsettings set --name ${local.name_prefix} --resource-group ${azurerm_resource_group.main.name} --settings OPENAI_API_KEY=<key> MILVUS_URI=<uri> MILVUS_TOKEN=<token>"
}
