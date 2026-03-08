from aws_lambda_powertools import Logger
from shared.dynamo import query_gsi
from shared.response import api_response

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing list weeks request", extra={"event": event})
        
        # Query ByTypeAndDate index (GSI1) for all weeks
        # PK: entityType="WEEK", SK: startDateTime (startDate)
        weeks = query_gsi('ByTypeAndDate', 'entityType', 'WEEK')
        
        logger.info(f"Found {len(weeks)} weeks")
        
        return api_response(200, weeks)
        
    except Exception as e:
        logger.exception("Failed to list weeks")
        return api_response(500, {"message": "Internal Server Error"})
