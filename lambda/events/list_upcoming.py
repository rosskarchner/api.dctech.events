from aws_lambda_powertools import Logger
from boto3.dynamodb.conditions import Key, Attr
from shared.dynamo import get_table
from shared.response import api_response
from shared.ids import get_iso_timestamp

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing list upcoming events request", extra={"event": event})
        
        timestamp = get_iso_timestamp()
        table = get_table()
        
        logger.info(f"Querying ByTypeAndDate GSI with timestamp: {timestamp}")
        
        # Query GSI1: ByTypeAndDate
        # PK="EVENT", SK >= current ISO timestamp
        # Filter out isDuplicate=true
        response = table.query(
            IndexName='ByTypeAndDate',
            KeyConditionExpression=Key('entityType').eq('EVENT') & Key('startDateTime').gte(timestamp),
            FilterExpression=Attr('isDuplicate').ne(True)
        )
        
        items = response.get('Items', [])
        logger.info(f"Found {len(items)} upcoming events")
        
        return api_response(200, items)
        
    except Exception as e:
        logger.exception("Failed to list upcoming events")
        return api_response(500, {"message": f"Internal Server Error: {str(e)}"})
