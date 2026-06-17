output "ecr_repository_url" {
  description = "Push the API Docker image here before deploying"
  value       = aws_ecr_repository.api.repository_url
}

output "alb_dns_name" {
  description = "ALB endpoint — health check at /health"
  value       = aws_lb.api.dns_name
}

output "rds_endpoint" {
  description = "RDS endpoint (private; reachable from ECS tasks only)"
  value       = aws_db_instance.site.address
  sensitive   = true
}

output "database_secret_arn" {
  description = "Secrets Manager ARN containing DATABASE_URL for ECS tasks"
  value       = aws_secretsmanager_secret.database_url.arn
}
