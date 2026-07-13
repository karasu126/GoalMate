provider "aws" {
  region = var.aws_region
}

# ==========================================
# DYNAMODB TABLE (SINGLE TABLE DESIGN)
# ==========================================
resource "aws_dynamodb_table" "goalmate_table" {
  name         = var.dynamodb_table_name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "PK"
  range_key    = "SK"

  attribute {
    name = "PK"
    type = "S"
  }

  attribute {
    name = "SK"
    type = "S"
  }

  tags = {
    Environment = "Production"
    Project     = var.project_name
  }
}

# ==========================================
# IAM SECURITY ROLES & POLICIES
# ==========================================
resource "aws_iam_role" "lambda_exec_role" {
  name = "${var.project_name}_lambda_execution_role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })
}

# Attach standard CloudWatch Logs access
resource "aws_iam_role_policy_attachment" "lambda_logs" {
  role       = aws_iam_role.lambda_exec_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# DynamoDB CRUD inline policy
resource "aws_iam_policy" "lambda_dynamodb_policy" {
  name        = "${var.project_name}_lambda_dynamodb_policy"
  description = "Allows GoalMate Lambda function to read and write to the GoalMate DynamoDB table."

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "dynamodb:GetItem",
          "dynamodb:PutItem",
          "dynamodb:UpdateItem",
          "dynamodb:DeleteItem",
          "dynamodb:Query",
          "dynamodb:Scan"
        ]
        Resource = aws_dynamodb_table.goalmate_table.arn
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "lambda_dynamodb" {
  role       = aws_iam_role.lambda_exec_role.name
  policy_arn = aws_iam_policy.lambda_dynamodb_policy.arn
}

# Amazon Bedrock execution policy
resource "aws_iam_policy" "lambda_bedrock_policy" {
  name        = "${var.project_name}_lambda_bedrock_policy"
  description = "Allows GoalMate Lambda function to invoke Amazon Bedrock model inference."

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "bedrock:InvokeModel"
        ]
        Resource = "*" # Model usage permissions are configured globally or at IAM model levels
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "lambda_bedrock" {
  role       = aws_iam_role.lambda_exec_role.name
  policy_arn = aws_iam_policy.lambda_bedrock_policy.arn
}

# ==========================================
# AWS LAMBDA SERVERLESS FUNCTION
# ==========================================
resource "aws_lambda_function" "goalmate_api" {
  filename      = "${path.module}/lambda.zip"
  function_name = "${var.project_name}_api_handler"
  role          = aws_iam_role.lambda_exec_role.arn
  handler       = "lambda_handler.handler" # Routes requests through Mangum
  runtime       = "python3.12"
  timeout       = 20
  memory_size   = 256

  # Ensure code updates deploy correctly by mapping package hash
  source_code_hash = fileexists("${path.module}/lambda.zip") ? filebase64sha256("${path.module}/lambda.zip") : ""

  environment {
    variables = {
      GOALMATE_MODE       = "AWS"
      DYNAMODB_TABLE_NAME = var.dynamodb_table_name
      BEDROCK_MODEL_ID    = var.bedrock_model_id
      GEMINI_API_KEY      = var.gemini_api_key
    }
  }
}

# ==========================================
# AMAZON API GATEWAY V2 (HTTP API PROXY)
# ==========================================
resource "aws_apigatewayv2_api" "http_api" {
  name          = "${var.project_name}_http_api"
  protocol_type = "HTTP"
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.http_api.id
  name        = "$default"
  auto_deploy = true
}

resource "aws_apigatewayv2_integration" "lambda_integration" {
  api_id             = aws_apigatewayv2_api.http_api.id
  integration_type   = "AWS_PROXY"
  integration_method = "POST"
  integration_uri    = aws_lambda_function.goalmate_api.invoke_arn
  payload_format_version = "2.0"
}

# Route proxy routing ANY traffic to FastAPI
resource "aws_apigatewayv2_route" "proxy_route" {
  api_id    = aws_apigatewayv2_api.http_api.id
  route_key = "ANY /{proxy+}"
  target    = "integrations/${aws_apigatewayv2_integration.lambda_integration.id}"
}

# Lambda invoke permission for API Gateway
resource "aws_lambda_permission" "apigw_lambda" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.goalmate_api.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.http_api.execution_arn}/*/*"
}
