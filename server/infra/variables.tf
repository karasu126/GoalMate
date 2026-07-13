variable "aws_region" {
  type        = string
  description = "The target AWS Region for deploying GoalMate services."
  default     = "us-east-1"
}

variable "project_name" {
  type        = string
  description = "Prefix identifier for naming resources."
  default     = "goalmate"
}

variable "dynamodb_table_name" {
  type        = string
  description = "Name of the DynamoDB table."
  default     = "GoalMateTable"
}

variable "bedrock_model_id" {
  type        = string
  description = "Bedrock model ID for AI Coaching (Amazon Nova Micro)."
  default     = "amazon.nova-micro-v1:0"
}

variable "gemini_api_key" {
  type        = string
  description = "Google Gemini API key for AI coaching (primary). Set via terraform.tfvars or TF_VAR_gemini_api_key."
  default     = ""
  sensitive   = true
}
