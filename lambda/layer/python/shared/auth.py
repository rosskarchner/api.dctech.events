def get_user_sub(event):
    """Extract Cognito sub from JWT claims in the API Gateway v2 event."""
    authorizer = event.get('requestContext', {}).get('authorizer', {})
    jwt = authorizer.get('jwt', {})
    claims = jwt.get('claims', {})
    return claims.get('sub')

def get_user_email(event):
    """Extract email from JWT claims in the API Gateway v2 event."""
    authorizer = event.get('requestContext', {}).get('authorizer', {})
    jwt = authorizer.get('jwt', {})
    claims = jwt.get('claims', {})
    return claims.get('email')
