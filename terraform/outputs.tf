output "clippy_message_endpoint" {
  description = "Full URL to POST messages to the remote Clippy server"
  value       = "${output.clippy_api_url.value}/message"
}
