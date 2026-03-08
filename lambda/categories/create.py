import json
import os
from aws_lambda_powertools import Logger
from shared.dynamo import put_item
from shared.response import api_response
from shared.ids import generate_uuid, get_iso_timestamp

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing create category request", extra={"event": event})
        
        # Parse body
        body = json.loads(event.get('body', '{}'))
        name = body.get('name')
        description = body.get('description', '')
        
        if not name:
            logger.warning("Missing required field: name")
            return api_response(400, {"message": "Missing required field: name"})
        
        category_id = generate_uuid()
        timestamp = get_iso_timestamp()
        
        # Create category item
        category_item = {
            'pk': f'CATEGORY#{category_id}',
            'sk': 'METADATA',
            'id': category_id,
            'categoryId': category_id, # For GSI4 PK
            'name': name,
            'description': description,
            'entityType': 'CATEGORY',
            'startDateTime': name, # For GSI1 sorting by name
            'createdAt': timestamp,
            'updatedAt': timestamp
        }
        
        logger.info(f"Saving category: {category_id}")
        put_item(category_item)
        
        return api_response(201, category_item)
        
    except Exception as e:
        logger.exception("Failed to create category")
        return api_response(500, {"message": "Internal Server Error"})
