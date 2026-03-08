import json
from aws_lambda_powertools import Logger
from shared.dynamo import put_item, get_item
from shared.response import api_response
from shared.ids import get_iso_timestamp
from shared.auth import get_user_sub

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing event rollback request", extra={"event": event})
        
        path_parameters = event.get('pathParameters', {})
        event_id = path_parameters.get('eventId')
        
        if not event_id:
            return api_response(400, {"message": "Missing eventId in path"})

        # Parse body
        body = json.loads(event.get('body', '{}'))
        version_id = body.get('versionId') or body.get('historyId') # The SK of the version item
        
        if not version_id:
            return api_response(400, {"message": "Missing versionId or historyId in body"})

        pk = f'EVENT#{event_id}'
        
        # Fetch the version item
        version_item = get_item(pk, version_id)
        if not version_item:
            return api_response(404, {"message": "Version not found"})
            
        # Fetch current METADATA to get current version number
        current_item = get_item(pk, 'METADATA')
        if not current_item:
            return api_response(404, {"message": "Event METADATA not found"})

        timestamp = get_iso_timestamp()
        editor_sub = get_user_sub(event) or 'ANONYMOUS'
        
        # Increment version
        new_version_number = current_item.get('version', 1) + 1
        
        # Prepare updated item from version_item
        updated_item = version_item.copy()
        updated_item['sk'] = 'METADATA'
        updated_item['id'] = event_id
        updated_item['version'] = new_version_number
        updated_item['updatedAt'] = timestamp
        
        # VERSION snapshot
        new_version_sk = f'VERSION#{timestamp}#{editor_sub}'
        new_version_item = updated_item.copy()
        new_version_item['sk'] = new_version_sk
        
        # Edit Log Item
        edit_log_item = {
            'pk': f'EDITLOG#{editor_sub}',
            'sk': f'{timestamp}#{event_id}',
            'editLogPartition': 'EDITLOG',
            'editLogSortKey': f'{timestamp}#{editor_sub}#{event_id}',
            'entityId': event_id,
            'editorSub': editor_sub,
            'timestamp': timestamp,
            'action': f'ROLLBACK to {version_id}'
        }
        
        logger.info(f"Rolling back event: {event_id} to version {version_id}")
        put_item(updated_item)
        put_item(new_version_item)
        put_item(edit_log_item)
        
        return api_response(200, updated_item)
        
    except Exception as e:
        logger.exception("Failed to rollback event")
        return api_response(500, {"message": f"Internal Server Error: {str(e)}"})
