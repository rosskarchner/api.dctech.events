from aws_lambda_powertools import Logger
from shared.dynamo import get_item
from shared.response import api_response

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing get event request", extra={"event": event})
        
        path_parameters = event.get('pathParameters', {})
        event_id = path_parameters.get('eventId')
        
        if not event_id:
            return api_response(400, {"message": "Missing eventId in path"})

        # Fetch existing item
        pk = f'EVENT#{event_id}'
        item = get_item(pk, 'METADATA')
        
        if not item:
            return api_response(404, {"message": "Event not found"})

        return api_response(200, item)
        
    except Exception as e:
        logger.exception("Failed to get event")
        return api_response(500, {"message": f"Internal Server Error: {str(e)}"})
