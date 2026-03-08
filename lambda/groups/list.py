from aws_lambda_powertools import Logger
from shared.dynamo import query_gsi
from shared.response import api_response

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing list groups request", extra={"event": event})
        
        query_params = event.get('queryStringParameters', {}) or {}
        category_id = query_params.get('categoryId')
        
        if category_id:
            # Query ByCategory index (GSI4)
            # This index contains Categories, Groups, and Events for that category
            logger.info(f"Listing groups for category: {category_id}")
            items = query_gsi('ByCategory', 'categoryId', category_id)
            # Filter for Groups
            groups = [item for item in items if item.get('entityType') == 'GROUP']
        else:
            # Query ByTypeAndDate index (GSI1) for all groups
            logger.info("Listing all groups")
            groups = query_gsi('ByTypeAndDate', 'entityType', 'GROUP')
            
        return api_response(200, groups)
        
    except Exception as e:
        logger.exception("Failed to list groups")
        return api_response(500, {"message": "Internal Server Error"})
