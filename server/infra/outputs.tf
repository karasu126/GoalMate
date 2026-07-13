output "api_gateway_url" {
  value       = aws_apigatewayv2_stage.default.invoke_url
  description = "The public invoke URL of the API Gateway routing to our FastAPI Lambda."
}
