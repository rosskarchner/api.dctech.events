from aws_lambda_powertools import Logger
from boto3.dynamodb.conditions import Key
from shared.dynamo import get_table
from shared.response import api_response

logger = Logger()

def handler(event, context):
    """
    GET /history
    Lists edit log items.
    If 'userId' query parameter is provided, queries for edits by that user.
    Otherwise, queries the entire site edit log (GSI5).
    """
    try:
        logger.info("Processing history list request", extra={"event": event})
        
        query_params = event.get('queryStringParameters') or {}
        user_id = query_params.get('userId')
        
        table = get_table()
        
        if user_id:
            # Access pattern: Query for specific user's edits
            # PK: EDITLOG#<editorSub>, SK: <ISO_ts>#<entityId>
            pk = f"EDITLOG#{user_id}"
            logger.info(f"Querying edit log for user: {user_id}", extra={"pk": pk})
            
            response = table.query(
                KeyConditionExpression=Key('pk').eq(pk),
                ScanIndexForward=False  # Latest first
            )
        else:
            # Access pattern: Query all site edits via GSI5
            # GSI5 PK: editLogPartition="EDITLOG", GSI5 SK: editLogSortKey=<ISO_ts>#<editorSub>#<entityId>
            logger.info("Querying site-wide edit log via GSI5")
            
            response = table.query(
                IndexName='SiteEditLog',
                KeyConditionExpression=Key('editLogPartition').eq('EDITLOG'),
                ScanIndexForward=False  # Latest first
            )
            
        items = response.get('Items', [])
        
        return api_response(200, items)
        
    except Exception as e:
        logger.exception("Failed to list history")
        return api_response(500, {"message": f"Internal Server Error: {str(e)}"})
