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
