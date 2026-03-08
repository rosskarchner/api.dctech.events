from aws_lambda_powertools import Logger
from shared.dynamo import query_by_pk
from shared.response import api_response

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing list event history request", extra={"event": event})
        
        path_parameters = event.get('pathParameters', {})
        event_id = path_parameters.get('eventId')
        
        if not event_id:
            return api_response(400, {"message": "Missing eventId in path"})

        # Query PK=EVENT#<eventId>, SK begins_with VERSION#
        pk = f'EVENT#{event_id}'
        items = query_by_pk(pk, 'VERSION#')
        
        return api_response(200, items)
        
    except Exception as e:
        logger.exception("Failed to list event history")
        return api_response(500, {"message": f"Internal Server Error: {str(e)}"})
