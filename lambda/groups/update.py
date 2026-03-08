import json
from aws_lambda_powertools import Logger
from shared.dynamo import get_item, put_item
from shared.response import api_response
from shared.ids import get_iso_timestamp
from shared.auth import get_user_sub

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing update group request", extra={"event": event})
        
        group_id = event.get('pathParameters', {}).get('groupId')
        if not group_id:
            logger.warning("Missing groupId in path")
            return api_response(400, {"message": "Missing groupId in path"})
            
        existing_group = get_item(f'GROUP#{group_id}')
        if not existing_group:
            logger.warning(f"Group not found: {group_id}")
            return api_response(404, {"message": "Group not found"})
            
        body = json.loads(event.get('body', '{}'))
        timestamp = get_iso_timestamp()
        editor_sub = get_user_sub(event) or 'ANONYMOUS'
        
        # Update fields
        updated = False
        for field in ['name', 'description', 'categoryId', 'icalFeedUrl']:
            if field in body:
                existing_group[field] = body[field]
                updated = True
        
        # Update sorting name if name changed
        if 'name' in body:
            existing_group['startDateTime'] = body['name']
            
        if not updated:
            return api_response(200, existing_group)
            
        existing_group['updatedAt'] = timestamp
        
        # Edit Log Item
        edit_log_item = {
            'pk': f'EDITLOG#{editor_sub}',
            'sk': f'{timestamp}#{group_id}',
            'editLogPartition': 'EDITLOG',
            'editLogSortKey': f'{timestamp}#{editor_sub}#{group_id}',
            'entityId': group_id,
            'editorSub': editor_sub,
            'timestamp': timestamp,
            'action': 'UPDATE'
        }
        
        logger.info(f"Updating group: {group_id}")
        put_item(existing_group)
        put_item(edit_log_item)
        
        return api_response(200, existing_group)
        
    except Exception as e:
        logger.exception("Failed to update group")
        return api_response(500, {"message": "Internal Server Error"})
