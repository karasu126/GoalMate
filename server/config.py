import os

# Configuration Mode: "LOCAL" (SQLite/Template simulation) or "AWS" (DynamoDB/Bedrock API)
GOALMATE_MODE = os.environ.get("GOALMATE_MODE", "LOCAL").upper()

# Toggle whether to call Amazon Bedrock (True) or directly fallback to local templates (False)
USE_BEDROCK = os.environ.get("USE_BEDROCK", "TRUE").upper() == "TRUE"

# AWS Configurations
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
DYNAMODB_TABLE_NAME = os.environ.get("DYNAMODB_TABLE_NAME", "GoalMateTable")
BEDROCK_MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")
