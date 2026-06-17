variable "aws_region" {
  description = "AWS region for all resources"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Prefix for resource names"
  type        = string
  default     = "be-mysql-new"
}

variable "db_username" {
  description = "RDS master username (password stored in Secrets Manager)"
  type        = string
  default     = "app"
}

variable "db_name" {
  description = "Application database name"
  type        = string
  default     = "db_site"
}

variable "api_image_tag" {
  description = "Docker image tag pushed to ECR"
  type        = string
  default     = "latest"
}

variable "api_desired_count" {
  description = "Number of ECS tasks"
  type        = number
  default     = 1
}
