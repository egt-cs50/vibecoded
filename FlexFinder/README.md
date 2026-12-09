# Room Lookup

A small [Streamlit](https://streamlit.io) app. Upload a roster spreadsheet, type a
student's name, and see who else is in the same room, for every period.

## How it works

1. Upload an `.xlsx` roster. Each tab is one class period.
2. Enter a student name as `Jane Smith` or `Smith, Jane` (case doesn't matter).
3. For each period the student appears in, the app shows:
   - the room, teacher, and advisory
   - every other student in that same room, sorted by last name
4. Periods where the student isn't listed say "Not found in this period."

Other behavior:

- If two different students share a name in one period, a picker lets you choose.
- If the name isn't found anywhere, the app suggests close matches.
- A tab with missing columns is skipped with a warning instead of crashing.
- Rows with a blank Room are never grouped together.

## Spreadsheet format

Every tab must have these column headers (exact names, any order):

| Student Last | Student First | Advisory | Teacher Last | Teacher First | Room |
|--------------|---------------|----------|--------------|---------------|------|

Room is read as text, so values like `204B` or `Gym` work.

If your roster is in Google Sheets, use **File → Download → Microsoft Excel (.xlsx)**.

## Setup

Requires Python 3.9+.

```bash
git clone <your-repo-url>
cd room_lookup
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

The app opens at <http://localhost:8501>.

To let other computers on the same network use it:

```bash
streamlit run app.py --server.address 0.0.0.0
```

## Privacy and student data

This app is built for student rosters, which are sensitive.

- **No roster data is stored in this repository.** `.gitignore` excludes spreadsheets
  (`.xlsx`, `.csv`, etc.), secrets, environment files, and local data folders.
  Do not remove those rules.
- Uploaded files are processed in memory and are not written to disk by the app.
- Run it locally or on a trusted school network. A public host such as Streamlit
  Community Cloud sends uploaded data through a third party's servers, so don't
  use one for real student data without approval from your school or district.
- Test only with fake data. Never commit a real roster, even in a "test" folder.

### If a roster was already committed

Adding a file to `.gitignore` does not remove it from Git history. If real data was
committed:

```bash
git rm --cached path/to/roster.xlsx     # stop tracking it
git commit -m "Remove roster"
```

That only removes it going forward. To erase it from history, use
[`git filter-repo`](https://github.com/newren/git-filter-repo) or
[BFG Repo-Cleaner](https://rtyley.github.io/bfg-repo-cleaner/), then force-push.
If the repo was ever public or shared, treat the data as exposed and tell your
school's data privacy contact.

## Project layout

```
room_lookup/
├── app.py             # the Streamlit app
├── requirements.txt   # streamlit, pandas, openpyxl
├── .gitignore         # keeps rosters and secrets out of Git
└── README.md
```

## Troubleshooting

| Problem | Fix |
|---|---|
| "Tab 'X' skipped, missing columns" | Check the header row on that tab matches the six column names exactly. |
| Student "not found" | Check spelling, or try `Last, First`. Suggestions appear if close matches exist. |
| `streamlit: command not found` | Activate the virtual environment, then rerun `pip install -r requirements.txt`. |
