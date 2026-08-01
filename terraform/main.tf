resource "digitalocean_app" "ticket_triage" {
  spec {
    name   = var.app_name
    region = var.region

    service {
      name               = "web"
      instance_count     = 1
      instance_size_slug = var.instance_size_slug
      dockerfile_path    = "Dockerfile"
      http_port          = 8080

      github {
        repo           = var.github_repo
        branch         = var.github_branch
        deploy_on_push = true
      }

      health_check {
        http_path             = "/health"
        initial_delay_seconds = 10
        period_seconds        = 15
        timeout_seconds       = 5
        success_threshold     = 1
        failure_threshold     = 3
      }

      env {
        key   = "DIGITALOCEAN_INFERENCE_KEY"
        value = var.inference_key
        scope = "RUN_TIME"
        type  = "SECRET"
      }

      env {
        key   = "DIGITALOCEAN_INFERENCE_MODEL"
        value = var.inference_model
        scope = "RUN_TIME"
        type  = "GENERAL"
      }

      env {
        key   = "DIGITALOCEAN_INFERENCE_BASE_URL"
        value = "https://inference.do-ai.run/v1"
        scope = "RUN_TIME"
        type  = "GENERAL"
      }

      env {
        key   = "APP_ACCESS_TOKEN"
        value = var.app_access_token
        scope = "RUN_TIME"
        type  = "SECRET"
      }
    }
  }
}
