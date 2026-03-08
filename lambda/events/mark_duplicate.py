import json
from aws_lambda_powertools import Logger
from shared.dynamo import put_item, get_item
from shared.response import api_response
from shared.ids import get_iso_timestamp
from shared.auth import get_user_sub

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing mark event duplicate request", extra={"event": event})
        
        path_parameters = event.get('pathParameters', {})
        event_id = path_parameters.get('eventId')
        
        if not event_id:
            return api_response(400, {"message": "Missing eventId in path"})

        # Parse body
        body = json.loads(event.get('body', '{}'))
        duplicate_of = body.get('duplicateOf')
        
        if not duplicate_of:
            return api_response(400, {"message": "Missing duplicateOf in body"})

        pk = f'EVENT#{event_id}'
        
        # Fetch current METADATA
        current_item = get_item(pk, 'METADATA')
        if not current_item:
            return api_response(404, {"message": "Event not found"})

        timestamp = get_iso_timestamp()
        editor_sub = get_user_sub(event) or 'ANONYMOUS'
        
        # Prepare updated item
        updated_item = current_item.copy()
        updated_item['duplicateOf'] = duplicate_of
        updated_item['isDuplicate'] = True
        updated_item['version'] = current_item.get('version', 1) + 1
        updated_item['updatedAt'] = timestamp
        
        # VERSION snapshot
        version_sk = f'VERSION#{timestamp}#{editor_sub}'
        version_item = updated_item.copy()
        version_item['sk'] = version_sk
        
        # Edit Log Item
        edit_log_item = {
            'pk': f'EDITLOG#{editor_sub}',
            'sk': f'{timestamp}#{event_id}',
            'editLogPartition': 'EDITLOG',
            'editLogSortKey': f'{timestamp}#{editor_sub}#{event_id}',
            'entityId': event_id,
            'editorSub': editor_sub,
            'timestamp': timestamp,
            'action': 'MARK_DUPLICATE'
        }
        
        logger.info(f"Marking event: {event_id} as duplicate of {duplicate_of}")
        put_item(updated_item)
        put_item(version_item)
        put_item(edit_log_item)
        
        return api_response(200, updated_item)
        
    except Exception as e:
        logger.exception("Failed to mark event duplicate")
        return api_response(500, {"message": f"Internal Server Error: {str(e)}"})
