output "app_id" {
  description = "ID of the App Platform application."
  value       = digitalocean_app.ticket_triage.id
}

output "app_url" {
  description = "Public URL of the deployed application."
  value       = digitalocean_app.ticket_triage.live_url
}
