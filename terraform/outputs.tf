output "clippy_message_endpoint" {
  description = "Full URL to POST messages to the remote Clippy server"
  value       = "http://${aws_instance.clippy.public_ip}:${var.clippy_port}/message"
}
