# ============================================================================
# DocuMind QA — GCP Cloud Run Deployment
# ============================================================================
#
# Infrastructure:
#   - Artifact Registry (container images)
#   - Cloud Run service (serverless containers)
#   - Secret Manager (API keys)
#   - IAM bindings (allow public access to service)
#
# Why Cloud Run?
#   Serverless containers with zero infra management. Pay only when requests
#   arrive. Auto-scales to zero in QA when no one is testing.
#
# Prerequisites:
#   1. gcloud CLI installed & logged in:  gcloud auth login
#   2. Project selected:  gcloud config set project <project-id>
#   3. Terraform >= 1.5
#
# Usage:
#   cd infra/gcp
#   terraform init
#   terraform plan -var-file=env/qa.tfvars -var="project_id=<your-project>"
#   terraform apply -var-file=env/qa.tfvars -var="project_id=<your-project>"
#
# Quick alternative (no Terraform):
#   ./deploy.sh
# ============================================================================

terraform {
  required_version = ">= 1.5"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# ---------------------------------------------------------------------------
# Variables
# ---------------------------------------------------------------------------

variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region"
  type        = string
  default     = "us-central1"
}

variable "environment" {
  description = "Environment name"
  type        = string
  default     = "qa"
}

variable "app_name" {
  description = "Application name"
  type        = string
  default     = "documind"
}

variable "cpu" {
  description = "CPU allocation (e.g. '1' or '2')"
  type        = string
  default     = "1"
}

variable "memory" {
  description = "Memory allocation (e.g. '512Mi', '1Gi')"
  type        = string
  default     = "1Gi"
}

variable "max_instances" {
  description = "Maximum number of Cloud Run instances"
  type        = number
  default     = 3
}

locals {
  service_name = "${var.app_name}-${var.environment}"
  repo_name    = "${var.app_name}-${var.environment}"
}

# ---------------------------------------------------------------------------
# Enable Required APIs
# ---------------------------------------------------------------------------

resource "google_project_service" "apis" {
  for_each = toset([
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "secretmanager.googleapis.com",
    "cloudbuild.googleapis.com",
  ])
  service            = each.value
  disable_on_destroy = false
}

# ---------------------------------------------------------------------------
# Artifact Registry (container images)
# ---------------------------------------------------------------------------

resource "google_artifact_registry_repository" "app" {
  location      = var.region
  repository_id = local.repo_name
  format        = "DOCKER"
  description   = "DocuMind ${var.environment} container images"

  depends_on = [google_project_service.apis["artifactregistry.googleapis.com"]]
}

# ---------------------------------------------------------------------------
# Secret Manager (API keys)
# ---------------------------------------------------------------------------

resource "google_secret_manager_secret" "openai_key" {
  secret_id = "${local.service_name}-openai-key"

  replication {
    auto {}
  }

  depends_on = [google_project_service.apis["secretmanager.googleapis.com"]]
}

resource "google_secret_manager_secret" "milvus_uri" {
  secret_id = "${local.service_name}-milvus-uri"

  replication {
    auto {}
  }

  depends_on = [google_project_service.apis["secretmanager.googleapis.com"]]
}

resource "google_secret_manager_secret" "milvus_token" {
  secret_id = "${local.service_name}-milvus-token"

  replication {
    auto {}
  }

  depends_on = [google_project_service.apis["secretmanager.googleapis.com"]]
}

# ---------------------------------------------------------------------------
# Cloud Run Service
# ---------------------------------------------------------------------------

resource "google_cloud_run_v2_service" "app" {
  name     = local.service_name
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL"

  template {
    scaling {
      min_instance_count = 0 # Scale to zero in QA
      max_instance_count = var.max_instances
    }

    containers {
      image = "${var.region}-docker.pkg.dev/${var.project_id}/${local.repo_name}/${var.app_name}:latest"

      ports {
        container_port = 8000
      }

      resources {
        limits = {
          cpu    = var.cpu
          memory = var.memory
        }
      }

      env {
        name  = "APP_ENV"
        value = var.environment
      }

      env {
        name = "OPENAI_API_KEY"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.openai_key.secret_id
            version = "latest"
          }
        }
      }

      env {
        name = "MILVUS_URI"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.milvus_uri.secret_id
            version = "latest"
          }
        }
      }

      env {
        name = "MILVUS_TOKEN"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.milvus_token.secret_id
            version = "latest"
          }
        }
      }

      startup_probe {
        http_get {
          path = "/api/health"
        }
        initial_delay_seconds = 10
        period_seconds        = 5
        failure_threshold     = 3
      }

      liveness_probe {
        http_get {
          path = "/api/health"
        }
        period_seconds = 30
      }
    }

    # Allow Cloud Run to access secrets
    service_account = google_service_account.cloud_run.email
  }

  depends_on = [
    google_project_service.apis["run.googleapis.com"],
  ]
}

# ---------------------------------------------------------------------------
# Service Account for Cloud Run
# ---------------------------------------------------------------------------

resource "google_service_account" "cloud_run" {
  account_id   = "${local.service_name}-sa"
  display_name = "DocuMind ${var.environment} Cloud Run"
}

# Grant Secret Manager access to the service account
resource "google_secret_manager_secret_iam_member" "openai_access" {
  secret_id = google_secret_manager_secret.openai_key.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.cloud_run.email}"
}

resource "google_secret_manager_secret_iam_member" "milvus_uri_access" {
  secret_id = google_secret_manager_secret.milvus_uri.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.cloud_run.email}"
}

resource "google_secret_manager_secret_iam_member" "milvus_token_access" {
  secret_id = google_secret_manager_secret.milvus_token.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.cloud_run.email}"
}

# ---------------------------------------------------------------------------
# Public Access (allow unauthenticated for QA)
# ---------------------------------------------------------------------------

resource "google_cloud_run_v2_service_iam_member" "public" {
  name     = google_cloud_run_v2_service.app.name
  location = var.region
  role     = "roles/run.invoker"
  member   = "allUsers"
}

# ---------------------------------------------------------------------------
# Outputs
# ---------------------------------------------------------------------------

output "service_url" {
  description = "Cloud Run service URL"
  value       = google_cloud_run_v2_service.app.uri
}

output "artifact_registry" {
  description = "Container image path — push images here"
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${local.repo_name}/${var.app_name}"
}

output "set_secrets_command" {
  description = "Run these to set API keys after deployment"
  value       = <<-EOT
    echo -n "sk-..." | gcloud secrets versions add ${local.service_name}-openai-key --data-file=-
    echo -n "https://..." | gcloud secrets versions add ${local.service_name}-milvus-uri --data-file=-
    echo -n "..." | gcloud secrets versions add ${local.service_name}-milvus-token --data-file=-
  EOT
}
