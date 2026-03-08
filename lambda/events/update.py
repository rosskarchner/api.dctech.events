import json
from aws_lambda_powertools import Logger
from shared.dynamo import put_item, get_item
from shared.response import api_response
from shared.ids import get_iso_timestamp
from shared.auth import get_user_sub

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing update event request", extra={"event": event})
        
        path_parameters = event.get('pathParameters', {})
        event_id = path_parameters.get('eventId')
        
        if not event_id:
            return api_response(400, {"message": "Missing eventId in path"})

        # Fetch existing item
        pk = f'EVENT#{event_id}'
        existing_item = get_item(pk, 'METADATA')
        
        if not existing_item:
            return api_response(404, {"message": "Event not found"})

        # Parse body
        body = json.loads(event.get('body', '{}'))
        source_locked = existing_item.get('sourceLocked', False)
        
        timestamp = get_iso_timestamp()
        editor_sub = get_user_sub(event) or 'ANONYMOUS'
        
        # Increment version
        version = existing_item.get('version', 1) + 1
        
        # Prepare updated item
        updated_item = existing_item.copy()
        updated_item['version'] = version
        updated_item['updatedAt'] = timestamp
        updated_item['action'] = 'UPDATE'
        
        # Fields to potentially ignore if sourceLocked is True
        locked_fields = ['date', 'time', 'url', 'groupId']
        
        for key, value in body.items():
            if source_locked and key in locked_fields:
                continue
            # Also update name, description, categoryId, etc.
            if key in ['name', 'description', 'categoryId', 'sourceLocked']:
                updated_item[key] = value
            elif key in locked_fields:
                updated_item[key] = value

        # Recompute startDateTime if date or time changed
        if 'date' in updated_item and 'time' in updated_item:
            updated_item['startDateTime'] = f"{updated_item['date']}T{updated_item['time']}:00Z"

        # VERSION snapshot: VERSION#<ISO_ts>#<editorSub>
        version_sk = f'VERSION#{timestamp}#{editor_sub}'
        version_item = updated_item.copy()
        version_item['sk'] = version_sk
        version_item['id'] = version_sk
        
        # Edit Log Item
        edit_log_item = {
            'pk': f'EDITLOG#{editor_sub}',
            'sk': f'{timestamp}#{event_id}',
            'editLogPartition': 'EDITLOG',
            'editLogSortKey': f'{timestamp}#{editor_sub}#{event_id}',
            'entityId': event_id,
            'editorSub': editor_sub,
            'timestamp': timestamp,
            'action': 'UPDATE'
        }
        
        logger.info(f"Updating event: {event_id}")
        put_item(updated_item)
        put_item(version_item)
        put_item(edit_log_item)
        
        return api_response(200, updated_item)
        
    except Exception as e:
        logger.exception("Failed to update event")
        return api_response(500, {"message": f"Internal Server Error: {str(e)}"})
