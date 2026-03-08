from aws_lambda_powertools import Logger
from shared.dynamo import delete_item, get_item, put_item
from shared.response import api_response
from shared.ids import get_iso_timestamp
from shared.auth import get_user_sub

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing delete group request", extra={"event": event})
        
        group_id = event.get('pathParameters', {}).get('groupId')
        if not group_id:
            logger.warning("Missing groupId in path")
            return api_response(400, {"message": "Missing groupId in path"})
            
        pk = f'GROUP#{group_id}'
        existing_group = get_item(pk)
        if not existing_group:
            logger.warning(f"Group not found: {group_id}")
            return api_response(404, {"message": "Group not found"})
            
        timestamp = get_iso_timestamp()
        editor_sub = get_user_sub(event) or 'ANONYMOUS'
        
        # Edit Log Item
        edit_log_item = {
            'pk': f'EDITLOG#{editor_sub}',
            'sk': f'{timestamp}#{group_id}',
            'editLogPartition': 'EDITLOG',
            'editLogSortKey': f'{timestamp}#{editor_sub}#{group_id}',
            'entityId': group_id,
            'editorSub': editor_sub,
            'timestamp': timestamp,
            'action': 'DELETE'
        }
        
        logger.info(f"Deleting group: {group_id}")
        delete_item(pk)
        put_item(edit_log_item)
        
        return api_response(204, None)
        
    except Exception as e:
        logger.exception("Failed to delete group")
        return api_response(500, {"message": "Internal Server Error"})
