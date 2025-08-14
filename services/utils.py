import base64

def generate_zendesk_auth_token(email: str, api_token: str) -> str:
    """
    Generates a base-64 encoded authentication token for Zendesk API.
    
    Args:
    - email (str): The email address of the Zendesk user.
    - api_token (str): The API token for the Zendesk user.
    
    Returns:
    - str: The base-64 encoded authentication token.
    """
    auth_string = f'{email}/token:{api_token}'
    auth_bytes = auth_string.encode('utf-8')
    base64_bytes = base64.b64encode(auth_bytes)
    base64_string = base64_bytes.decode('utf-8')
    return base64_string


