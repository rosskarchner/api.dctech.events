import pytest
import os
import boto3

@pytest.fixture(scope="session")
def base_url():
    # Use the provided URL as default
    return os.getenv("API_BASE_URL", "https://sdaa1b4o6h.execute-api.us-east-1.amazonaws.com/")

@pytest.fixture(scope="session")
def user_pool_id():
    return os.getenv("COGNITO_USER_POOL_ID", "us-east-1_8Ay4dTt8j")

@pytest.fixture(scope="session")
def client_id():
    return os.getenv("COGNITO_CLIENT_ID", "58j1h73i72v1kaim503bk2amgb")

@pytest.fixture(scope="session")
def auth_token(client_id):
    username = os.getenv("COGNITO_USERNAME", "testuser@example.com")
    password = os.getenv("COGNITO_PASSWORD", "TestPass123!")
    
    client = boto3.client("cognito-idp", region_name="us-east-1")
    
    try:
        response = client.initiate_auth(
            AuthFlow='USER_PASSWORD_AUTH',
            AuthParameters={
                'USERNAME': username,
                'PASSWORD': password
            },
            ClientId=client_id
        )
        return response['AuthenticationResult']['IdToken']
    except Exception as e:
        pytest.fail(f"Cognito login failed: {str(e)}")

@pytest.fixture(scope="session")
def api_headers(auth_token):
    return {
        "Authorization": f"Bearer {auth_token}",
        "Content-Type": "application/json"
    }
