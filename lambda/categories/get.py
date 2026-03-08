from aws_lambda_powertools import Logger
from shared.dynamo import get_item
from shared.response import api_response

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing get category request", extra={"event": event})
        
        category_id = event.get('pathParameters', {}).get('categoryId')
        if not category_id:
            logger.warning("Missing categoryId in path")
            return api_response(400, {"message": "Missing categoryId in path"})
            
        category = get_item(f'CATEGORY#{category_id}')
        if not category:
            logger.warning(f"Category not found: {category_id}")
            return api_response(404, {"message": "Category not found"})
            
        return api_response(200, category)
        
    except Exception as e:
        logger.exception("Failed to get category")
        return api_response(500, {"message": "Internal Server Error"})
