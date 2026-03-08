import boto3
import uuid
from datetime import datetime

# Source and Destination table names
SOURCE_TABLE = 'dctech-events'
DEST_TABLE = 'WikiEventsTable'
REGION = 'us-east-1'

dynamodb = boto3.resource('dynamodb', region_name=REGION)
source_table = dynamodb.Table(SOURCE_TABLE)
dest_table = dynamodb.Table(DEST_TABLE)

def get_iso_timestamp():
    # Use timezone-aware UTC now if possible, or just ignore deprecation for now
    return datetime.utcnow().isoformat() + 'Z'

def get_week_id(date_str):
    # date_str: YYYY-MM-DD
    try:
        dt = datetime.strptime(date_str, '%Y-%m-%d')
        year, week, weekday = dt.isocalendar()
        return f"{year}-W{week:02d}"
    except:
        return None

def migrate_categories():
    print("Migrating Categories...")
    response = source_table.scan(
        FilterExpression='begins_with(PK, :prefix)',
        ExpressionAttributeValues={':prefix': 'CATEGORY#'}
    )
    items = response.get('Items', [])
    
    migrated_count = 0
    for item in items:
        category_id = item.get('PK').split('#')[1]
        name = item.get('name', category_id)
        description = item.get('description', '')
        
        timestamp = get_iso_timestamp()
        
        new_item = {
            'pk': f'CATEGORY#{category_id}',
            'sk': 'METADATA',
            'id': category_id,
            'categoryId': category_id,
            'name': name,
            'description': description,
            'entityType': 'CATEGORY',
            'startDateTime': name,
            'createdAt': timestamp,
            'updatedAt': timestamp
        }
        dest_table.put_item(Item=new_item)
        migrated_count += 1
    print(f"Migrated {migrated_count} categories.")

def migrate_groups():
    print("Migrating Groups...")
    response = source_table.scan(
        FilterExpression='begins_with(PK, :prefix)',
        ExpressionAttributeValues={':prefix': 'GROUP#'}
    )
    items = response.get('Items', [])
    
    migrated_count = 0
    for item in items:
        group_id = item.get('id') or item.get('PK').split('#')[1]
        name = item.get('name', 'Unnamed Group')
        description = item.get('description', '')
        categories = item.get('categories', [])
        category_id = categories[0] if categories else 'other'
        ical_url = item.get('ical', '')
        
        timestamp = get_iso_timestamp()
        
        new_item = {
            'pk': f'GROUP#{group_id}',
            'sk': 'METADATA',
            'id': group_id,
            'groupId': group_id,
            'name': name,
            'description': description,
            'entityType': 'GROUP',
            'startDateTime': name,
            'createdAt': item.get('created_at', timestamp),
            'updatedAt': timestamp
        }
        if category_id:
            new_item['categoryId'] = category_id
        if description:
            new_item['description'] = description
        if ical_url:
            new_item['icalFeedUrl'] = ical_url
            
        dest_table.put_item(Item=new_item)
        migrated_count += 1
    print(f"Migrated {migrated_count} groups.")

def migrate_manual_events():
    print("Migrating Manual Events...")
    response = source_table.scan(
        FilterExpression='begins_with(PK, :prefix) AND #s = :manual',
        ExpressionAttributeNames={'#s': 'source'},
        ExpressionAttributeValues={':prefix': 'EVENT#', ':manual': 'manual'}
    )
    items = response.get('Items', [])
    
    migrated_count = 0
    for item in items:
        event_id = item.get('PK').split('#')[1]
        name = item.get('title', 'Unnamed Event')
        description = item.get('description', '')
        date = item.get('date')
        time = item.get('time', '00:00')
        url = item.get('url', '')
        group_id = item.get('group_id', '')
        categories = item.get('categories', [])
        category_id = categories[0] if categories else 'other'
        
        if not date:
            continue
            
        timestamp = get_iso_timestamp()
        week_id = get_week_id(date)
        start_date_time = f"{date}T{time}:00Z"
        
        new_item = {
            'pk': f'EVENT#{event_id}',
            'sk': 'METADATA',
            'id': event_id,
            'name': name,
            'date': date,
            'time': time,
            'url': url,
            'entityType': 'EVENT',
            'startDateTime': start_date_time,
            'sourceLocked': False,
            'isDuplicate': False,
            'version': 1,
            'createdAt': item.get('created_at', timestamp),
            'updatedAt': timestamp
        }
        
        if group_id:
            new_item['groupId'] = group_id
        if category_id:
            new_item['categoryId'] = category_id
        if week_id:
            new_item['weekId'] = week_id
        if description:
            new_item['description'] = description
            
        dest_table.put_item(Item=new_item)
        
        version_sk = f"VERSION#{timestamp}#MIGRATION"
        version_item = new_item.copy()
        version_item['sk'] = version_sk
        dest_table.put_item(Item=version_item)
        migrated_count += 1
    print(f"Migrated {migrated_count} manual events.")

if __name__ == "__main__":
    migrate_categories()
    migrate_groups()
    migrate_manual_events()
