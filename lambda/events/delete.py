from aws_lambda_powertools import Logger
from shared.dynamo import delete_item, get_item, put_item
from shared.response import api_response
from shared.ids import get_iso_timestamp
from shared.auth import get_user_sub

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing delete event request", extra={"event": event})
        
        path_parameters = event.get('pathParameters', {})
        event_id = path_parameters.get('eventId')
        
        if not event_id:
            return api_response(400, {"message": "Missing eventId in path"})

        # Fetch existing item to confirm existence and for logging
        pk = f'EVENT#{event_id}'
        existing_item = get_item(pk, 'METADATA')
        
        if not existing_item:
            return api_response(404, {"message": "Event not found"})

        timestamp = get_iso_timestamp()
        editor_sub = get_user_sub(event) or 'ANONYMOUS'
        
        # Edit Log Item
        edit_log_item = {
            'pk': f'EDITLOG#{editor_sub}',
            'sk': f'{timestamp}#{event_id}',
            'editLogPartition': 'EDITLOG',
            'editLogSortKey': f'{timestamp}#{editor_sub}#{event_id}',
            'entityId': event_id,
            'editorSub': editor_sub,
            'timestamp': timestamp,
            'action': 'DELETE'
        }
        
        logger.info(f"Deleting event: {event_id}")
        put_item(edit_log_item)
        delete_item(pk, 'METADATA')
        
        return api_response(204, {})
        
    except Exception as e:
        logger.exception("Failed to delete event")
        return api_response(500, {"message": f"Internal Server Error: {str(e)}"})
