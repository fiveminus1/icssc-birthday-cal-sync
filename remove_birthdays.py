from __future__ import annotations

import argparse
import os
from typing import Any

from dotenv import load_dotenv
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from sync_birthdays import get_credentials

SUFFIX = "'s birthday"


def find_birthday_events(cal: Any, cal_id: str) -> list[dict[str, Any]]:
    """Return every event whose title ends with "'s Birthday" (case-insensitive)."""
    found: list[dict[str, Any]] = []
    page_token: str | None = None
    while True:
        resp = (
            cal.events()
            .list(
                calendarId=cal_id,
                q="birthday",  
                singleEvents=False,
                maxResults=250,
                pageToken=page_token,
            )
            .execute()
        )
        for ev in resp.get("items", []):
            if ev.get("summary", "").lower().endswith(SUFFIX):
                found.append(ev)
        page_token = resp.get("nextPageToken")
        if not page_token:
            return found


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args()

    load_dotenv()
    cal = build("calendar", "v3", credentials=get_credentials())
    cal_id = os.getenv("CALENDAR_ID")

    events = find_birthday_events(cal, cal_id)
    print(f"Found {len(events)} birthday events")

    deleted = failed = 0
    for ev in events:
        if args.test:
            print(f"[test] would delete {ev['summary']}")
            continue
        try:
            cal.events().delete(calendarId=cal_id, eventId=ev["id"]).execute()
            deleted += 1
            print(f"deleted {ev['summary']}")
        except HttpError as e:
            failed += 1
            print(f"[failed] {ev['summary']}: HTTP {e.resp.status} {e.reason}")
    if not args.test:
        print(f"Deleted {deleted}, failed {failed}")


if __name__ == "__main__":
    main()
