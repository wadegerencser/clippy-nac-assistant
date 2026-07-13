variable "aws_region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-east-1"
}

variable "instance_type" {
  description = "EC2 instance type"
  type        = string
  default     = "t3.micro"
}

variable "key_name" {
  description = "Name of the EC2 key pair to attach"
  type        = string
}

variable "clippy_port" {
  description = "Port the Clippy API listens on"
  type        = number
  default     = 5151
}

variable "allowed_cidrs" {
  description = "CIDRs allowed to reach the Clippy API and SSH"
  type        = list(string)
  default     = ["0.0.0.0/0"]
}

variable "desktop_clippy_url" {
  description = "Base URL of the local desktop Clippy instance (for local-exec notifications)"
  type        = string
  default     = "http://127.0.0.1:5151"
}
