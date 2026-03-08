import json
from aws_lambda_powertools import Logger
from shared.dynamo import put_item
from shared.response import api_response
from shared.ids import generate_uuid, get_iso_timestamp
from shared.auth import get_user_sub

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing create group request", extra={"event": event})
        
        # Parse body
        body = json.loads(event.get('body', '{}'))
        name = body.get('name')
        description = body.get('description', '')
        category_id = body.get('categoryId')
        ical_feed_url = body.get('icalFeedUrl')
        
        if not name or not category_id:
            logger.warning("Missing required fields: name, categoryId")
            return api_response(400, {"message": "Missing required fields: name, categoryId"})
        
        group_id = generate_uuid()
        timestamp = get_iso_timestamp()
        editor_sub = get_user_sub(event) or 'ANONYMOUS'
        
        # Create group item
        group_item = {
            'pk': f'GROUP#{group_id}',
            'sk': 'METADATA',
            'id': group_id,
            'groupId': group_id, # For GSI3
            'name': name,
            'description': description,
            'categoryId': category_id, # For GSI4
            'icalFeedUrl': ical_feed_url,
            'entityType': 'GROUP',
            'startDateTime': name, # For GSI1 sorting by name
            'createdAt': timestamp,
            'updatedAt': timestamp
        }
        
        # Edit Log Item
        edit_log_item = {
            'pk': f'EDITLOG#{editor_sub}',
            'sk': f'{timestamp}#{group_id}',
            'editLogPartition': 'EDITLOG',
            'editLogSortKey': f'{timestamp}#{editor_sub}#{group_id}',
            'entityId': group_id,
            'editorSub': editor_sub,
            'timestamp': timestamp,
            'action': 'CREATE'
        }
        
        logger.info(f"Saving group: {group_id}")
        put_item(group_item)
        put_item(edit_log_item)
        
        return api_response(201, group_item)
        
    except Exception as e:
        logger.exception("Failed to create group")
        return api_response(500, {"message": "Internal Server Error"})
