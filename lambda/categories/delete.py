from aws_lambda_powertools import Logger
from shared.dynamo import get_item, delete_item
from shared.response import api_response

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing delete category request", extra={"event": event})
        
        path_params = event.get('pathParameters', {})
        category_id = path_params.get('categoryId')
        
        if not category_id:
            logger.warning("Missing categoryId in path parameters")
            return api_response(400, {"message": "Missing categoryId in path parameters"})
            
        pk = f'CATEGORY#{category_id}'
        existing_item = get_item(pk)
        
        if not existing_item:
            logger.warning(f"Category not found: {category_id}")
            return api_response(404, {"message": f"Category not found: {category_id}"})
            
        logger.info(f"Deleting category: {category_id}")
        delete_item(pk)
        
        return api_response(204, None)
        
    except Exception as e:
        logger.exception("Failed to delete category")
        return api_response(500, {"message": "Internal Server Error"})
