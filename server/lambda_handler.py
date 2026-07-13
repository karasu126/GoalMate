from mangum import Mangum
from app import app

# Unified lambda handler wrapping the FastAPI app for serverless execution
handler = Mangum(app)
