# ICSSC Birthdays Calendar Sync
Scripts to sync birthdays from ICSSC's roster to the Internal Calendar.

## How to setup
1. If you don't already have a Google Service Account, set one up via the [Google Cloud Console](https://console.cloud.google.com/iam-admin/serviceaccounts) (there should already be one configured for ICSSC) 
2. Grant the service account "Make changes and see all event details."
3. Copy `.env.example` and rename it to `.env`
4. Configure the service account details
5. Specify the roster's Google Sheets ID: `docs.google.com/spreadsheets/d/{ID}/...`
6. Specify the Internal Calendar (or a private testing one)'s ID: `Settings and sharing > Scroll down... > Integrate calendar > Calendar ID`

--- 

### remove_birthdays.py
Deletes all birthday calendar events; to be ran once the roster is finalized every year, before `sync_birthdays.py`.

* To preview changes, run `remove_birthdays.py --test` 
* To run the script, run `remove_birthdays.py`
  
---

### sync_birthdays.py
Fetches all birthdays from the "All Members" tab of the roster and adds them to the calendar. 

* To preview changes, run `sync_birthdays.py --test` 
* To run the script, run `sync_birthdays.py`
