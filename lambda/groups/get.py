from aws_lambda_powertools import Logger
from shared.dynamo import get_item
from shared.response import api_response

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing get group request", extra={"event": event})
        
        group_id = event.get('pathParameters', {}).get('groupId')
        if not group_id:
            logger.warning("Missing groupId in path")
            return api_response(400, {"message": "Missing groupId in path"})
            
        group = get_item(f'GROUP#{group_id}')
        if not group:
            logger.warning(f"Group not found: {group_id}")
            return api_response(404, {"message": "Group not found"})
            
        return api_response(200, group)
        
    except Exception as e:
        logger.exception("Failed to get group")
        return api_response(500, {"message": "Internal Server Error"})
