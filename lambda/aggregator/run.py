import os
import json
import hashlib
import requests
import icalendar
import recurring_ical_events
import usaddress
from datetime import datetime, timedelta, timezone
from aws_lambda_powertools import Logger
from shared.dynamo import get_table, put_item, get_item, query_gsi
from shared.ids import get_iso_timestamp

# Optional: extruct for JSON-LD extraction
try:
    import extruct
    HAS_EXTRUCT = True
except ImportError:
    HAS_EXTRUCT = False

logger = Logger()

def get_week_id(date_str):
    """date_str: YYYY-MM-DD"""
    try:
        dt = datetime.strptime(date_str, '%Y-%m-%d')
        year, week, _ = dt.isocalendar()
        return f"{year}-W{week:02d}"
    except Exception:
        return None

def extract_luma_url(location, description):
    """Extract lu.ma URL from location or description."""
    import re
    pattern = r'https?://(?:www\.)?lu\.ma/[a-zA-Z0-9_-]+'
    
    # Check location first
    if location:
        match = re.search(pattern, location)
        if match:
            return match.group(0)
            
    # Then check description
    if description:
        match = re.search(pattern, description)
        if match:
            return match.group(0)
            
    return None

def parse_location(location_str):
    """Parse city and state from location string using usaddress."""
    city = None
    state = None
    if not location_str:
        return city, state
        
    try:
        parsed_address, address_type = usaddress.tag(location_str)
        city = parsed_address.get('PlaceName')
        state = parsed_address.get('StateName')
    except Exception:
        # Fallback: simple split if usaddress fails
        parts = [p.strip() for p in location_str.split(',')]
        if len(parts) >= 2:
            city = parts[-2]
            state = parts[-1].split(' ')[0] # Handle zip codes
            
    return city, state

def fetch_json_ld(url):
    """Use extruct to extract JSON-LD from a URL."""
    if not HAS_EXTRUCT or not url:
        return {}
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = extruct.extract(response.text, base_url=url, syntaxes=['json-ld'])
            if data and data.get('json-ld'):
                # Return the first Event object found
                for item in data['json-ld']:
                    if item.get('@type') == 'Event' or 'Event' in item.get('@type', []):
                        return item
    except Exception as e:
        logger.warning(f"Failed to extract JSON-LD from {url}: {str(e)}")
    return {}

def process_group(group):
    group_id = group['id']
    ical_url = group['icalFeedUrl']
    last_etag = group.get('lastEtag')
    last_modified = group.get('lastModified')
    fallback_url = group.get('fallback_url', '') # Use group's fallback_url if provided
    category_id = group.get('categoryId', 'other')
    
    headers = {}
    if last_etag:
        headers['If-None-Match'] = last_etag
    if last_modified:
        headers['If-Modified-Since'] = last_modified
        
    try:
        logger.info(f"Fetching iCal feed for group {group['name']} ({group_id})")
        response = requests.get(ical_url, headers=headers, timeout=30)
        
        if response.status_code == 304:
            logger.info(f"Feed not modified for group {group_id}")
            return True # Success, nothing to update
            
        if response.status_code != 200:
            logger.error(f"Failed to fetch feed for group {group_id}: {response.status_code}")
            return False
            
        # Update group metadata for next time
        new_etag = response.headers.get('ETag')
        new_last_modified = response.headers.get('Last-Modified')
        
        # Parse iCal
        calendar = icalendar.Calendar.from_ical(response.text)
        
        # Look ahead 60 days
        start_date = datetime.now(timezone.utc)
        end_date = start_date + timedelta(days=60)
        
        events = recurring_ical_events.of(calendar).between(start_date, end_date)
        
        for event in events:
            try:
                title = str(event.get('SUMMARY', 'Unnamed Event'))
                description = str(event.get('DESCRIPTION', ''))
                location = str(event.get('LOCATION', ''))
                dt_start = event.get('DTSTART').dt
                
                # Handle date/datetime
                if isinstance(dt_start, datetime):
                    date_str = dt_start.strftime('%Y-%m-%d')
                    time_str = dt_start.strftime('%H:%M')
                else:
                    date_str = dt_start.strftime('%Y-%m-%d')
                    time_str = "00:00"
                
                # Extract URL
                event_url = str(event.get('URL', ''))
                if not event_url:
                    event_url = extract_luma_url(location, description)
                if not event_url:
                    event_url = fallback_url
                
                # Parse location for city/state
                city, state = parse_location(location)
                
                # More stable Event ID
                # Use UID from iCal if available, it's the standard for unique events
                uid = event.get('UID')
                if uid:
                    event_id = hashlib.md5(str(uid).encode()).hexdigest()
                else:
                    # Fallback to a hash of core fields if UID is missing
                    # Including location to differentiate same-time events in different places
                    hash_input = f"{date_str}#{time_str}#{title}#{location}#{group_id}"
                    event_id = hashlib.md5(hash_input.encode()).hexdigest()
                
                # Check if event exists
                pk = f'EVENT#{event_id}'
                existing_event = get_item(pk, 'METADATA')
                
                timestamp = get_iso_timestamp()
                start_date_time = f"{date_str}T{time_str}:00Z"
                week_id = get_week_id(date_str)
                
                if existing_event:
                    # check if anything meaningful changed to avoid redundant updates
                    # we compare name, description, date, time, url, location
                    has_changed = (
                        existing_event.get('name') != title or
                        existing_event.get('description') != description or
                        existing_event.get('date') != date_str or
                        existing_event.get('time') != time_str or
                        existing_event.get('url') != event_url or
                        existing_event.get('location') != location or
                        existing_event.get('groupId') != group_id
                    )

                    if not has_changed:
                        logger.debug(f"Event {event_id} has not changed, skipping.")
                        continue

                    if existing_event.get('sourceLocked', False):
                        # Even if sourceLocked, we might want to update non-locked fields
                        # but PLAN.md says aggregator events ARE sourceLocked.
                        # If the aggregator itself is the source, it should be allowed to update.
                        # We'll allow aggregator to update its own events.
                        pass
                        
                    # Update existing event
                    updated_item = existing_event.copy()
                    updated_item.update({
                        'name': title,
                        'description': description,
                        'date': date_str,
                        'time': time_str,
                        'startDateTime': start_date_time,
                        'url': event_url,
                        'location': location,
                        'city': city,
                        'state': state,
                        'weekId': week_id,
                        'groupId': group_id,
                        'categoryId': category_id,
                        'updatedAt': timestamp,
                        'action': 'UPDATE_AGGREGATOR',
                        'sourceLocked': True 
                    })
                    updated_item['version'] = existing_event.get('version', 1) + 1
                    
                    logger.info(f"Updating event {event_id} (changed)")
                    put_item(updated_item)
                    
                    # Version snapshot
                    version_item = updated_item.copy()
                    version_item['sk'] = f"VERSION#{timestamp}#AGGREGATOR"
                    version_item['id'] = version_item['sk']
                    put_item(version_item)

                    # Edit Log only if changed
                    edit_log_item = {
                        'pk': 'EDITLOG#AGGREGATOR',
                        'sk': f'{timestamp}#{event_id}',
                        'editLogPartition': 'EDITLOG',
                        'editLogSortKey': f'{timestamp}#AGGREGATOR#{event_id}',
                        'entityId': event_id,
                        'editorSub': 'AGGREGATOR',
                        'timestamp': timestamp,
                        'action': 'AGGREGATE'
                    }
                    put_item(edit_log_item)
                else:
                    # Create new event
                    new_event = {
                        'pk': pk,
                        'sk': 'METADATA',
                        'id': event_id,
                        'entityType': 'EVENT',
                        'name': title,
                        'description': description,
                        'date': date_str,
                        'time': time_str,
                        'startDateTime': start_date_time,
                        'url': event_url,
                        'location': location,
                        'city': city,
                        'state': state,
                        'weekId': week_id,
                        'groupId': group_id,
                        'categoryId': category_id,
                        'sourceLocked': True,
                        'isDuplicate': False,
                        'duplicateOf': None,
                        'version': 1,
                        'action': 'CREATE_AGGREGATOR',
                        'createdAt': timestamp,
                        'updatedAt': timestamp
                    }
                    
                    logger.info(f"Creating new event {event_id}")
                    put_item(new_event)
                    
                    # Version snapshot
                    version_item = new_event.copy()
                    version_item['sk'] = f"VERSION#{timestamp}#AGGREGATOR"
                    version_item['id'] = version_item['sk']
                    put_item(version_item)

                    # Edit Log for new event
                    edit_log_item = {
                        'pk': 'EDITLOG#AGGREGATOR',
                        'sk': f'{timestamp}#{event_id}',
                        'editLogPartition': 'EDITLOG',
                        'editLogSortKey': f'{timestamp}#AGGREGATOR#{event_id}',
                        'entityId': event_id,
                        'editorSub': 'AGGREGATOR',
                        'timestamp': timestamp,
                        'action': 'AGGREGATE'
                    }
                    put_item(edit_log_item)
                
            except Exception as ee:
                logger.exception(f"Failed to process event in group {group_id}")
                continue

        # Update Group metadata
        updated_group = group.copy()
        updated_group.update({
            'lastIcalCheck': get_iso_timestamp(),
            'lastEtag': new_etag,
            'lastModified': new_last_modified
        })
        put_item(updated_group)
        return True

    except Exception as e:
        logger.exception(f"Failed to process group {group_id}")
        return False

def handler(event, context):
    try:
        logger.info("Starting aggregation run")
        
        # Scan for groups with icalFeedUrl
        table = get_table()
        # Since we don't have a GSI for icalFeedUrl, we use Scan
        response = table.scan(
            FilterExpression='attribute_exists(icalFeedUrl) AND icalFeedUrl <> :empty',
            ExpressionAttributeValues={':empty': ''}
        )
        groups = response.get('Items', [])
        
        now = datetime.now(timezone.utc)
        check_threshold = now - timedelta(hours=4)
        
        processed_count = 0
        for group in groups:
            last_check_str = group.get('lastIcalCheck')
            should_check = False
            
            if not last_check_str:
                should_check = True
            else:
                try:
                    last_check = datetime.fromisoformat(last_check_str.replace('Z', '+00:00'))
                    if last_check < check_threshold:
                        should_check = True
                except ValueError:
                    should_check = True
            
            if should_check:
                if process_group(group):
                    processed_count += 1
                    
        logger.info(f"Aggregation complete. Processed {processed_count} groups.")
        return {
            'statusCode': 200,
            'body': json.dumps({'message': f'Processed {processed_count} groups'})
        }
        
    except Exception as e:
        logger.exception("Aggregation failed")
        return {
            'statusCode': 500,
            'body': json.dumps({'message': 'Internal Server Error'})
        }
