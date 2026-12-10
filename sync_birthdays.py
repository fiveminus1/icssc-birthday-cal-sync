import argparse
import hashlib
import os
from datetime import date, timedelta

from dateutil import parser as dateparser
from dotenv import load_dotenv
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets.readonly",
    "https://www.googleapis.com/auth/calendar",
]


def get_credentials():
    info = {
        "type": "service_account",
        "client_email": os.getenv("SERVICE_ACCOUNT__EMAIL"),
        "private_key_id": os.getenv("SERVICE_ACCOUNT__ID"),
        "private_key": os.getenv("SERVICE_ACCOUNT__PEM").replace("\\n", "\n"),
        "token_uri": "https://oauth2.googleapis.com/token",
    }
    return service_account.Credentials.from_service_account_info(info, scopes=SCOPES)


TAB_NAME = "[Auto-Generated] All Members"
NAME_COL = 0  # col A
BDAY_COL = 5  # col F


def read_birthdays(sheets, sheet_id, tab):
    rows = (
        sheets.spreadsheets()
        .values()
        .get(spreadsheetId=sheet_id, range=f"'{tab}'")
        .execute()
        .get("values", [])
    )
    if not rows:
        return []

    out = []
    for n, row in enumerate(rows[1:], start=2):
        name = row[NAME_COL].strip() if len(row) > NAME_COL else ""
        raw = row[BDAY_COL].strip() if len(row) > BDAY_COL else ""
        if not name or not raw:
            continue
        try:
            d = dateparser.parse(raw, default=dateparser.parse("2000-01-01"))
        except (ValueError, OverflowError):
            print(f"can't parse birthday {raw!r} for {name}, skipping")
            continue
        out.append((name, d.month, d.day))
    return out


def event_for(name, month, day):
    # start on next occurrence 
    today = date.today()
    year = today.year
    try:
        start = date(year, month, day)
        if start < today:
            start = date(year + 1, month, day)
    except ValueError:  # Feb 29 -> use Feb 28 in non-leap years
        start = date(year, 2, 28)
            
    eid = hashlib.sha1(f"birthday:{name.lower()}:{month}:{day}".encode()).hexdigest()
    return {
        "id": eid,
        "summary": f"{name}'s Birthday",
        "start": {"date": start.isoformat()},
        "end": {"date": (start + timedelta(days=1)).isoformat()},
        "recurrence": ["RRULE:FREQ=YEARLY"],
        "transparency": "transparent",
        "status": "confirmed",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args()

    load_dotenv()
    creds = get_credentials()
    sheets = build("sheets", "v4", credentials=creds)
    cal = build("calendar", "v3", credentials=creds)
    cal_id = os.getenv("CALENDAR_ID")

    birthdays = read_birthdays(
        sheets,
        os.getenv("ROSTER_SHEET_ID"),
        TAB_NAME,
    )
    print(f"Found {len(birthdays)} birthdays")

    created = updated = failed = 0
    for name, month, day in birthdays:
        ev = event_for(name, month, day)
        if args.test:
            print(f"[test] {ev['summary']} on {ev['start']['date']} (yearly)")
            continue
        try:
            try:
                cal.events().insert(calendarId=cal_id, body=ev).execute()
                created += 1
                print(f"added {ev['summary']} on {ev['start']['date']}")
            except HttpError as e:
                if e.resp.status != 409:
                    raise
                cal.events().update(calendarId=cal_id, eventId=ev["id"], body=ev).execute()
                updated += 1
                print(f"updated {ev['summary']} (already existed)")
        except HttpError as e:
            failed += 1
            print(f"[failed] {ev['summary']}: HTTP {e.resp.status} {e.reason}")
    if not args.test:
        print(f"Created {created}, updated {updated}, failed {failed}")


if __name__ == "__main__":
    main()
