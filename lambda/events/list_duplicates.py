from aws_lambda_powertools import Logger
from boto3.dynamodb.conditions import Attr
from shared.dynamo import get_table
from shared.response import api_response

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing list event duplicates request", extra={"event": event})
        
        path_parameters = event.get('pathParameters', {})
        event_id = path_parameters.get('eventId')
        
        if not event_id:
            return api_response(400, {"message": "Missing eventId in path"})

        table = get_table()
        
        # Scan with FilterExpression for duplicateOf == eventId
        # Note: In a larger table, this should be a GSI.
        response = table.scan(
            FilterExpression=Attr('duplicateOf').eq(event_id)
        )
        
        items = response.get('Items', [])
        
        return api_response(200, items)
        
    except Exception as e:
        logger.exception("Failed to list event duplicates")
        return api_response(500, {"message": f"Internal Server Error: {str(e)}"})
