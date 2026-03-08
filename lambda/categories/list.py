from aws_lambda_powertools import Logger
from shared.dynamo import query_gsi
from shared.response import api_response

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing list categories request", extra={"event": event})
        
        # Query GSI1: ByTypeAndDate
        # PK: entityType, SK: startDateTime (which we set to category name)
        categories = query_gsi(
            index_name='ByTypeAndDate',
            pk_attr='entityType',
            pk_value='CATEGORY'
        )
        
        logger.info(f"Found {len(categories)} categories")
        return api_response(200, categories)
        
    except Exception as e:
        logger.exception("Failed to list categories")
        return api_response(500, {"message": "Internal Server Error"})
