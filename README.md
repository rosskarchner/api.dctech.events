# Wiki-like Events API

CDK v2 (TypeScript) project with Python Lambda functions, API Gateway HTTP v2, DynamoDB single-table, and JWT auth.

## Project Structure

- `bin/`: CDK app entry point.
- `lib/`: CDK stack and constructs.
- `lambda/`: Python Lambda functions.
  - `layer/`: Shared Lambda layer.
  - `categories/`, `groups/`, `weeks/`, `events/`, `history/`: Entity-specific handlers.
- `tests/`: Python integration test suite.
- `openapi.yaml`: API specification.

## Prerequisites

- AWS CLI configured.
- Node.js and npm installed.
- Python 3.12 installed.
- CDK CLI installed (`npm install -g aws-cdk`).

## Deployment

1. Install dependencies:
   ```bash
   npm install
   ```

2. Bootstrap CDK (if not already done):
   ```bash
   npx cdk bootstrap
   ```

3. Deploy the stack:
   ```bash
   npx cdk deploy
   ```

   **Note:** You must replace `DUMMY_CLIENT_ID` in `lib/api.dctech.events-stack.ts` with your actual Cognito User Pool Client ID.

## Testing

1. Set up a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install pytest requests
   ```

2. Run tests:
   ```bash
   export API_BASE_URL="https://your-api-url"
   export AUTH_TOKEN="your-jwt-token"
   pytest
   ```

## API Documentation

The API is defined in `openapi.yaml`. You can use Swagger UI or Redoc to visualize it.
