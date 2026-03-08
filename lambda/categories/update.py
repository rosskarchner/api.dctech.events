import json
from aws_lambda_powertools import Logger
from shared.dynamo import get_table, get_item, put_item
from shared.response import api_response
from shared.ids import get_iso_timestamp

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing update category request", extra={"event": event})
        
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
            
        # Parse body
        body = json.loads(event.get('body', '{}'))
        name = body.get('name')
        description = body.get('description')
        
        # Update fields if provided
        if name:
            existing_item['name'] = name
            existing_item['startDateTime'] = name # Update sort field for GSI1
            
        if description is not None:
            existing_item['description'] = description
            
        existing_item['updatedAt'] = get_iso_timestamp()
        
        logger.info(f"Updating category: {category_id}")
        put_item(existing_item)
        
        return api_response(200, existing_item)
        
    except Exception as e:
        logger.exception("Failed to update category")
        return api_response(500, {"message": "Internal Server Error"})
