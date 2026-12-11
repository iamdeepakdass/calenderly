
from datetime import date, datetime, time
from zoneinfo import ZoneInfo


def parse_google_datetime(
    value: dict,
    timezone_name: str = "UTC",
) -> datetime:
    """
    Convert Google's dateTime/date representation
    into a Python datetime.
    """

    if "dateTime" in value:
        parsed = datetime.fromisoformat(value["dateTime"])

        if parsed.tzinfo is None:
            parsed = parsed.replace(
                tzinfo=ZoneInfo(timezone_name)
            )

        return parsed

    if "date" in value:
        event_date = date.fromisoformat(value["date"])

        return datetime.combine(
            event_date,
            time.min,
            tzinfo=ZoneInfo(timezone_name),
        )

    raise ValueError("Google event has no valid start/end date")


def google_event_to_model(
    google_event: dict,
    calendar_id: str = "primary",
) -> dict:
    """
    Convert a Google Calendar event into Event model fields.
    """

    start = google_event["start"]
    end = google_event["end"]

    timezone_name = (
        start.get("timeZone")
        or end.get("timeZone")
        or "UTC"
    )

    return {
        "google_event_id": google_event["id"],
        "calendar_id": calendar_id,
        "title": google_event.get("summary", "(No title)"),
        "description": google_event.get("description"),
        "start_at": parse_google_datetime(
            start,
            timezone_name,
        ),
        "end_at": parse_google_datetime(
            end,
            timezone_name,
        ),
        "timezone": timezone_name,
        "location": google_event.get("location"),
        "recurrence_rules": google_event.get("recurrence"),
        "google_etag": google_event.get("etag"),
        "google_updated_at": (
            datetime.fromisoformat(google_event["updated"])
            if google_event.get("updated")
            else None
        ),
    }
