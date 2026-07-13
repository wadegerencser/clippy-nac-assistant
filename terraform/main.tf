###############################################################################
# Clippy – Network as Code Assistant  |  Terraform module
#
# Deploys the Clippy headless API server onto a Linux VM (AWS EC2 example).
# After each resource is provisioned, a local-exec notifies your desktop Clippy.
#
# Usage:
#   terraform init
#   terraform apply -var="key_name=my-keypair"
###############################################################################

terraform {
  required_version = ">= 1.5"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# ── Data sources ──────────────────────────────────────────────────────────────

data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd/ubuntu-*-22.04-amd64-server-*"]
  }
}

# ── Security group ────────────────────────────────────────────────────────────

resource "aws_security_group" "clippy" {
  name        = "clippy-nac"
  description = "Clippy Network as Code API server"

  ingress {
    description = "Clippy API"
    from_port   = var.clippy_port
    to_port     = var.clippy_port
    protocol    = "tcp"
    cidr_blocks = var.allowed_cidrs
  }

  ingress {
    description = "SSH"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = var.allowed_cidrs
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = { Name = "clippy-nac" }
}

# ── EC2 instance ──────────────────────────────────────────────────────────────

resource "aws_instance" "clippy" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  key_name               = var.key_name
  vpc_security_group_ids = [aws_security_group.clippy.id]

  user_data = <<-EOF
    #!/bin/bash
    apt-get update -y
    apt-get install -y python3-pip git
    git clone https://github.com/wadegerencser/clippy-nac-assistant /opt/clippy
    cd /opt/clippy
    pip3 install -r requirements.txt
    nohup python3 clippy_server.py --port ${var.clippy_port} &
  EOF

  tags = { Name = "clippy-nac-server" }

  # Notify desktop Clippy when the instance is created
  provisioner "local-exec" {
    command = <<-CMD
      curl -s -X POST ${var.desktop_clippy_url}/message \
        -H 'Content-Type: application/json' \
        -d '{"text":"Terraform: EC2 instance created!\n${self.public_ip}","duration":10000}' || true
    CMD
  }
}

# ── Outputs ───────────────────────────────────────────────────────────────────

output "clippy_api_url" {
  description = "Remote Clippy API base URL"
  value       = "http://${aws_instance.clippy.public_ip}:${var.clippy_port}"
}

output "ssh_command" {
  description = "SSH command to reach the instance"
  value       = "ssh ubuntu@${aws_instance.clippy.public_ip}"
}
