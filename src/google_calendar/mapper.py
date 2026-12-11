from src.events.schemas import EventCreate
from src.events.schemas import EventCreate, EventUpdate

def event_to_google_resource(data: EventCreate) -> dict:
    """Convert our API event schema into Google's event resource format."""

    resource = {
        "summary": data.title,
        "start": {
            "dateTime": data.start_at.isoformat(),
            "timeZone": data.timezone,
        },
        "end": {
            "dateTime": data.end_at.isoformat(),
            "timeZone": data.timezone,
        },
    }

    if data.description is not None:
        resource["description"] = data.description

    if data.location is not None:
        resource["location"] = data.location

    if data.recurrence_rules:
        resource["recurrence"] = data.recurrence_rules

    return resource

def event_update_to_google_resource(
    data: EventUpdate,
    existing_timezone: str,
) -> dict:
    updates = data.model_dump(exclude_unset=True)
    resource = {}

    if "title" in updates:
        resource["summary"] = updates["title"]

    if "description" in updates:
        resource["description"] = updates["description"] or ""

    if "location" in updates:
        resource["location"] = updates["location"] or ""

    timezone_name = updates.get("timezone", existing_timezone)

    if "start_at" in updates or "timezone" in updates:
        resource["start"] = {"timeZone": timezone_name}

        if "start_at" in updates:
            resource["start"]["dateTime"] = updates["start_at"].isoformat()

    if "end_at" in updates or "timezone" in updates:
        resource["end"] = {"timeZone": timezone_name}

        if "end_at" in updates:
            resource["end"]["dateTime"] = updates["end_at"].isoformat()

    if "recurrence_rules" in updates:
        resource["recurrence"] = updates["recurrence_rules"] or []

    return resource