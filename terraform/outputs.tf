# Return the public IP address of the server
output "public_ip" {
  description = "Public IP address of the EC2 instance"
  value       = aws_instance.server.public_ip
}

# Return the website URL
output "application_url" {
  description = "Vehicle tracker website URL"
  value       = "http://${aws_instance.server.public_ip}"
}

# Return the instance ID for automated deployments
output "instance_id" {
  description = "EC2 instance ID"
  value       = aws_instance.server.id
}