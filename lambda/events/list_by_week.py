from aws_lambda_powertools import Logger
from boto3.dynamodb.conditions import Key, Attr
from shared.dynamo import get_table
from shared.response import api_response

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing list events by week request", extra={"event": event})
        
        path_parameters = event.get('pathParameters', {})
        week_id = path_parameters.get('weekId')
        
        if not week_id:
            return api_response(400, {"message": "Missing weekId in path"})

        table = get_table()
        
        # Query GSI2: ByWeek
        # Filter out isDuplicate=true
        response = table.query(
            IndexName='ByWeek',
            KeyConditionExpression=Key('weekId').eq(week_id),
            FilterExpression=Attr('isDuplicate').ne(True)
        )
        
        items = response.get('Items', [])
        
        return api_response(200, items)
        
    except Exception as e:
        logger.exception("Failed to list events by week")
        return api_response(500, {"message": f"Internal Server Error: {str(e)}"})
