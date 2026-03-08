import pytest
import requests
import uuid
from datetime import datetime, timedelta

def test_categories_lifecycle(base_url, api_headers):
    # 1. Create
    cat_name = f"Test Category {uuid.uuid4().hex[:8]}"
    payload = {
        "name": cat_name,
        "description": "Integration test category"
    }
    response = requests.post(f"{base_url}categories", json=payload, headers=api_headers)
    assert response.status_code == 201
    category = response.json()
    cat_id = category["id"]
    assert category["name"] == cat_name

    # 2. List
    response = requests.get(f"{base_url}categories", headers=api_headers)
    assert response.status_code == 200
    categories = response.json()
    assert any(c["id"] == cat_id for c in categories)

    # 3. Update
    new_name = f"Updated {cat_name}"
    payload["name"] = new_name
    response = requests.put(f"{base_url}categories/{cat_id}", json=payload, headers=api_headers)
    assert response.status_code == 200
    assert response.json()["name"] == new_name

    # 4. Get
    response = requests.get(f"{base_url}categories/{cat_id}", headers=api_headers)
    assert response.status_code == 200
    assert response.json()["name"] == new_name

    # 5. Delete
    response = requests.delete(f"{base_url}categories/{cat_id}", headers=api_headers)
    assert response.status_code == 204

    # 6. Verify Delete
    response = requests.get(f"{base_url}categories/{cat_id}", headers=api_headers)
    assert response.status_code == 404

def test_groups_lifecycle(base_url, api_headers):
    # Setup: Create a category
    cat_payload = {"name": f"GroupCat {uuid.uuid4().hex[:4]}"}
    cat_res = requests.post(f"{base_url}categories", json=cat_payload, headers=api_headers)
    cat_id = cat_res.json()["id"]

    # 1. Create Group
    group_name = f"Test Group {uuid.uuid4().hex[:8]}"
    payload = {
        "name": group_name,
        "description": "Integration test group",
        "categoryId": cat_id
    }
    response = requests.post(f"{base_url}groups", json=payload, headers=api_headers)
    assert response.status_code == 201
    group = response.json()
    group_id = group["id"]

    # 2. Get Group
    response = requests.get(f"{base_url}groups/{group_id}", headers=api_headers)
    assert response.status_code == 200
    assert response.json()["name"] == group_name

    # 3. List Groups (Check if category filter works if supported)
    response = requests.get(f"{base_url}groups", params={"categoryId": cat_id}, headers=api_headers)
    assert response.status_code == 200
    groups = response.json()
    assert any(g["id"] == group_id for g in groups)

    # 4. Update Group
    new_name = f"Updated {group_name}"
    payload["name"] = new_name
    response = requests.put(f"{base_url}groups/{group_id}", json=payload, headers=api_headers)
    assert response.status_code == 200
    assert response.json()["name"] == new_name

    # 5. Delete Group
    response = requests.delete(f"{base_url}groups/{group_id}", headers=api_headers)
    assert response.status_code == 204

    # Cleanup Category
    requests.delete(f"{base_url}categories/{cat_id}", headers=api_headers)

def test_weeks(base_url, api_headers):
    # 1. List Weeks
    response = requests.get(f"{base_url}weeks", headers=api_headers)
    assert response.status_code == 200
    weeks = response.json()
    assert isinstance(weeks, list)

    # 2. Get Specific Week (Synthetic check)
    future_week = "2029-W01"
    response = requests.get(f"{base_url}weeks/{future_week}", headers=api_headers)
    assert response.status_code == 200
    week = response.json()
    assert week["id"] == future_week
    assert "startDate" in week
    assert "endDate" in week

def test_events_lifecycle_and_history(base_url, api_headers):
    # Setup: Create Category and Group
    cat_id = requests.post(f"{base_url}categories", json={"name": "EventCat"}, headers=api_headers).json()["id"]
    group_id = requests.post(f"{base_url}groups", json={"name": "EventGroup", "categoryId": cat_id}, headers=api_headers).json()["id"]

    # Use a future date (10 days from now)
    future_date = datetime.utcnow() + timedelta(days=10)
    date_str = future_date.strftime('%Y-%m-%d')
    time_str = "10:00"
    week_id = future_date.strftime('%Y-W%V')
    start_time = f"{date_str}T{time_str}:00Z"
    
    event_name = f"Test Event {uuid.uuid4().hex[:8]}"
    
    payload = {
        "name": event_name,
        "description": "Initial description",
        "date": date_str,
        "time": time_str,
        "startDateTime": start_time,
        "groupId": group_id,
        "categoryId": cat_id,
        "sourceLocked": False
    }

    # 1. Create Event
    response = requests.post(f"{base_url}weeks/{week_id}/events", json=payload, headers=api_headers)
    assert response.status_code == 201
    event = response.json()
    event_id = event["id"]

    # 2. Get Event
    response = requests.get(f"{base_url}events/{event_id}", headers=api_headers)
    assert response.status_code == 200
    assert response.json()["name"] == event_name

    # 3. Update Event
    payload["description"] = "Updated description"
    response = requests.put(f"{base_url}events/{event_id}", json=payload, headers=api_headers)
    assert response.status_code == 200
    
    # 4. List History
    response = requests.get(f"{base_url}events/{event_id}/history", headers=api_headers)
    assert response.status_code == 200
    history = response.json()
    assert len(history) >= 2 
    
    # 5. Rollback
    create_history_id = next(h["id"] for h in history if h["action"] in ["CREATE", "UPDATE"]) # The latest one or specific one
    # Actually, let's find the one that has "Initial description"
    create_history_entry = next(h for h in history if h.get("changes", {}).get("description", {}).get("old") is None or h["action"] == "CREATE")
    response = requests.post(f"{base_url}events/{event_id}/rollback", json={"historyId": create_history_entry["id"]}, headers=api_headers)
    assert response.status_code == 200
    assert response.json()["description"] == "Initial description"

    # 6. Global History
    response = requests.get(f"{base_url}history", headers=api_headers)
    assert response.status_code == 200
    global_history = response.json()
    assert any(h["entityId"] == event_id for h in global_history)

    # 7. List by Week
    response = requests.get(f"{base_url}weeks/{week_id}/events", headers=api_headers)
    assert response.status_code == 200
    events = response.json()
    assert any(e["id"] == event_id for e in events)

    # 8. List by Group
    response = requests.get(f"{base_url}groups/{group_id}/events", headers=api_headers)
    assert response.status_code == 200
    events = response.json()
    assert any(e["id"] == event_id for e in events)

    # 9. Upcoming
    response = requests.get(f"{base_url}events/upcoming", headers=api_headers)
    assert response.status_code == 200
    events = response.json()
    assert any(e["id"] == event_id for e in events)

    # 10. Source Lock Enforcement
    # Lock the event
    payload["sourceLocked"] = True
    payload["description"] = "Locked"
    requests.put(f"{base_url}events/{event_id}", json=payload, headers=api_headers)
    
    # Try to update locked field (date)
    payload["date"] = "2027-01-01"
    payload["description"] = "Attempt to change while locked"
    response = requests.put(f"{base_url}events/{event_id}", json=payload, headers=api_headers)
    assert response.status_code == 200
    updated_event = response.json()
    # Date should NOT have changed because it's in locked_fields
    assert updated_event["date"] == date_str
    # Description SHOULD have changed because it's NOT in locked_fields
    assert updated_event["description"] == "Attempt to change while locked"

    # 11. Delete
    response = requests.delete(f"{base_url}events/{event_id}", headers=api_headers)
    assert response.status_code == 204

    # Cleanup
    requests.delete(f"{base_url}groups/{group_id}", headers=api_headers)
    requests.delete(f"{base_url}categories/{cat_id}", headers=api_headers)

def test_duplicates(base_url, api_headers):
    # Setup
    cat_id = requests.post(f"{base_url}categories", json={"name": "DupCat"}, headers=api_headers).json()["id"]
    group_id = requests.post(f"{base_url}groups", json={"name": "DupGroup", "categoryId": cat_id}, headers=api_headers).json()["id"]
    
    common_payload = {
        "date": "2026-03-04",
        "time": "10:00",
        "startDateTime": "2026-03-04T10:00:00Z",
        "groupId": group_id,
        "categoryId": cat_id
    }
    
    e1 = requests.post(f"{base_url}weeks/2026-W10/events", json={**common_payload, "name": "Event 1"}, headers=api_headers).json()
    e2 = requests.post(f"{base_url}weeks/2026-W10/events", json={**common_payload, "name": "Event 2"}, headers=api_headers).json()
    
    e1_id = e1["id"]
    e2_id = e2["id"]

    # 1. Mark Duplicate
    response = requests.post(f"{base_url}events/{e2_id}/duplicate", json={"duplicateOf": e1_id}, headers=api_headers)
    assert response.status_code == 200

    # 2. Verify Duplicate status
    response = requests.get(f"{base_url}events/{e2_id}", headers=api_headers)
    event2 = response.json()
    assert event2["duplicateOf"] == e1_id
    assert event2["isDuplicate"] is True

    # 3. List Duplicates
    response = requests.get(f"{base_url}events/{e1_id}/duplicates", headers=api_headers)
    assert response.status_code == 200
    duplicates = response.json()
    assert any(d["id"] == e2_id for d in duplicates)

    # 4. Check filtering (includeDuplicates=false)
    response = requests.get(f"{base_url}weeks/2026-W10/events", params={"includeDuplicates": "false"}, headers=api_headers)
    assert response.status_code == 200
    events = response.json()
    assert not any(e["id"] == e2_id for e in events)

    # 5. Unmark Duplicate
    response = requests.delete(f"{base_url}events/{e2_id}/duplicate", headers=api_headers)
    assert response.status_code == 204
    
    response = requests.get(f"{base_url}events/{e2_id}", headers=api_headers)
    assert response.json().get("isDuplicate") is not True

    # Cleanup
    requests.delete(f"{base_url}events/{e1_id}", headers=api_headers)
    requests.delete(f"{base_url}events/{e2_id}", headers=api_headers)
    requests.delete(f"{base_url}groups/{group_id}", headers=api_headers)
    requests.delete(f"{base_url}categories/{cat_id}", headers=api_headers)
