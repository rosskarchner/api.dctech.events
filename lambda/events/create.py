import json
from aws_lambda_powertools import Logger
from shared.dynamo import put_item
from shared.response import api_response
from shared.ids import generate_uuid, get_iso_timestamp
from shared.auth import get_user_sub

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing create event request", extra={"event": event})
        
        path_parameters = event.get('pathParameters', {})
        week_id = path_parameters.get('weekId')
        
        if not week_id:
            return api_response(400, {"message": "Missing weekId in path"})

        # Parse body
        body = json.loads(event.get('body', '{}'))
        name = body.get('name')
        description = body.get('description', '')
        date = body.get('date') # Expected format YYYY-MM-DD
        time = body.get('time') # Expected format HH:MM
        url = body.get('url', '')
        group_id = body.get('groupId')
        category_id = body.get('categoryId')
        source_locked = body.get('sourceLocked', False)
        
        if not all([name, date, time, group_id, category_id]):
            logger.warning("Missing required fields")
            return api_response(400, {"message": "Missing required fields: name, date, time, groupId, categoryId"})
        
        event_id = generate_uuid()
        timestamp = get_iso_timestamp()
        editor_sub = get_user_sub(event) or 'ANONYMOUS'
        
        start_date_time = f"{date}T{time}:00Z"
        
        # Event item (METADATA)
        event_item = {
            'pk': f'EVENT#{event_id}',
            'sk': 'METADATA',
            'id': event_id,
            'weekId': week_id,
            'groupId': group_id,
            'categoryId': category_id,
            'entityType': 'EVENT',
            'name': name,
            'description': description,
            'date': date,
            'time': time,
            'startDateTime': start_date_time,
            'url': url,
            'sourceLocked': source_locked,
            'isDuplicate': False,
            'duplicateOf': None,
            'version': 1,
            'action': 'CREATE',
            'createdAt': timestamp,
            'updatedAt': timestamp
        }
        
        # VERSION#1 snapshot
        version_item = event_item.copy()
        version_item['sk'] = 'VERSION#1'
        version_item['id'] = 'VERSION#1'
        
        # Edit Log Item
        edit_log_item = {
            'pk': f'EDITLOG#{editor_sub}',
            'sk': f'{timestamp}#{event_id}',
            'editLogPartition': 'EDITLOG',
            'editLogSortKey': f'{timestamp}#{editor_sub}#{event_id}',
            'entityId': event_id,
            'editorSub': editor_sub,
            'timestamp': timestamp,
            'action': 'CREATE'
        }
        
        logger.info(f"Saving event: {event_id}")
        put_item(event_item)
        put_item(version_item)
        put_item(edit_log_item)
        
        return api_response(201, event_item)
        
    except Exception as e:
        logger.exception("Failed to create event")
        return api_response(500, {"message": f"Internal Server Error: {str(e)}"})
