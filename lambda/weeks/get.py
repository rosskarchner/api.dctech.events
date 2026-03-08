import datetime
from aws_lambda_powertools import Logger
from shared.dynamo import get_item
from shared.response import api_response

logger = Logger()

def calculate_week_dates(week_id):
    """
    Calculate startDate (Monday) and endDate (Sunday) for an ISO week (e.g. 2026-W10).
    Returns (startDate, endDate, title)
    """
    try:
        # ISO week Monday: %G-W%V-%u where %u is 1 (Monday)
        monday = datetime.datetime.strptime(f"{week_id}-1", "%G-W%V-%u").date()
        sunday = monday + datetime.timedelta(days=6)
        
        # Parse week number and year for the title
        year_str, week_str = week_id.split("-W")
        title = f"Week {int(week_str)}, {year_str}"
        
        return monday.isoformat(), sunday.isoformat(), title
    except Exception as e:
        logger.error(f"Failed to calculate dates for week {week_id}: {e}")
        return None, None, None

def handler(event, context):
    try:
        logger.info("Processing get week request", extra={"event": event})
        
        week_id = event.get('pathParameters', {}).get('weekId')
        if not week_id:
            return api_response(400, {"message": "Missing weekId in path"})
            
        # Try to get from DynamoDB
        week = get_item(f'WEEK#{week_id}')
        
        if week:
            logger.info(f"Found week in DynamoDB: {week_id}")
            return api_response(200, week)
            
        # If not found, generate synthetic response
        logger.info(f"Week not found in DynamoDB, generating synthetic response: {week_id}")
        start_date, end_date, title = calculate_week_dates(week_id)
        
        if not start_date:
            return api_response(400, {"message": f"Invalid weekId format: {week_id}. Expected format: YYYY-Www"})
            
        synthetic_week = {
            "id": week_id,
            "startDate": start_date,
            "endDate": end_date,
            "title": title
        }
        
        return api_response(200, synthetic_week)
        
    except Exception as e:
        logger.exception("Failed to get week")
        return api_response(500, {"message": "Internal Server Error"})
