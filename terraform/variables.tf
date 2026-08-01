variable "app_name" {
  description = "Unique name for the App Platform application."
  type        = string
  default     = "inference-ticket-triage"
}

variable "region" {
  description = "App Platform region slug."
  type        = string
  default     = "ams"
}

variable "github_repo" {
  description = "GitHub repository in owner/repository format."
  type        = string

  validation {
    condition     = can(regex("^[^/]+/[^/]+$", var.github_repo))
    error_message = "github_repo must use the owner/repository format."
  }
}

variable "github_branch" {
  description = "Git branch App Platform should deploy."
  type        = string
  default     = "main"
}

variable "instance_size_slug" {
  description = "App Platform service instance size."
  type        = string
  default     = "apps-s-1vcpu-0.5gb"
}

variable "inference_model" {
  description = "DigitalOcean Inference model ID used for ticket analysis."
  type        = string
  default     = "mimo-v2.5-pro"
}

variable "inference_key" {
  description = "DigitalOcean model access key. This value is stored in Terraform state."
  type        = string
  sensitive   = true
}

variable "app_access_token" {
  description = "Optional shared code that protects the public demo endpoint."
  type        = string
  sensitive   = true
  default     = ""
}
