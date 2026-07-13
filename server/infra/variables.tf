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
  description = "Bedrock model ID for AI Coaching (Claude 3 Haiku)."
  default     = "anthropic.claude-3-haiku-20240307-v1:0"
}
