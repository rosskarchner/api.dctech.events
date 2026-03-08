import json
from aws_lambda_powertools.shared.json_encoder import Encoder

def api_response(status_code, body):
    response = {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*" # Enable CORS
        }
    }
    
    if status_code == 204 or body is None:
        response["body"] = ""
        if status_code == 204 and "Content-Type" in response["headers"]:
            del response["headers"]["Content-Type"]
    else:
        # Use powertools Encoder to handle Decimal and other types
        response["body"] = json.dumps(body, cls=Encoder)
        
    return response
