from aws_lambda_powertools import Logger
from boto3.dynamodb.conditions import Key, Attr
from shared.dynamo import get_table
from shared.response import api_response

logger = Logger()

def handler(event, context):
    try:
        logger.info("Processing list events by group request", extra={"event": event})
        
        path_parameters = event.get('pathParameters', {})
        group_id = path_parameters.get('groupId')
        
        if not group_id:
            return api_response(400, {"message": "Missing groupId in path"})

        table = get_table()
        
        # Query GSI3: ByGroup
        # Filter out isDuplicate=true
        response = table.query(
            IndexName='ByGroup',
            KeyConditionExpression=Key('groupId').eq(group_id),
            FilterExpression=Attr('isDuplicate').ne(True)
        )
        
        items = response.get('Items', [])
        
        return api_response(200, items)
        
    except Exception as e:
        logger.exception("Failed to list events by group")
        return api_response(500, {"message": f"Internal Server Error: {str(e)}"})
