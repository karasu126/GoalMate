#!/usr/bin/env bash
# ==============================================================================
# GoalMate Serverless Deployment Automator
# Packages FastAPI, Mangum, and source code, and triggers Terraform deployment.
# ==============================================================================

set -eo pipefail

# Determine script base directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

BUILD_DIR="build_dist"
ZIP_PATH="infra/lambda.zip"

echo "=== [1/5] Cleaning previous builds ==="
rm -rf "$BUILD_DIR"
rm -f "$ZIP_PATH"

echo "=== [2/5] Installing production python dependencies ==="
mkdir -p "$BUILD_DIR"

# Install requirements to target directory
# Note: --no-user-cfg and --upgrade ensure isolation
pip install --target "$BUILD_DIR" -r requirements.txt --upgrade

echo "=== [3/5] Packaging GoalMate python source files ==="
cp app.py "$BUILD_DIR/"
cp database.py "$BUILD_DIR/"
cp ai_generator.py "$BUILD_DIR/"
cp config.py "$BUILD_DIR/"
cp lambda_handler.py "$BUILD_DIR/"

echo "=== [4/5] Creating Lambda package zip ==="
python3 -c "import shutil; shutil.make_archive('infra/lambda', 'zip', '$BUILD_DIR')"

# Cleanup build artifacts
rm -rf "$BUILD_DIR"

echo "Package size: $(du -sh "$ZIP_PATH" | cut -f1)"

echo "=== [5/5] Executing Terraform Cloud Infrastructure Deploy ==="
cd infra

# Ensure terraform is initialized
if [ ! -d ".terraform" ]; then
    echo "Initializing Terraform..."
    terraform init
fi

echo "Planning Terraform Deployment..."
terraform plan -out=tfplan

echo "--------------------------------------------------------"
echo "Package compiled successfully. Ready to run terraform apply."
echo "To finish deployment, execute:"
echo "  cd server/infra && terraform apply tfplan"
echo "--------------------------------------------------------"
