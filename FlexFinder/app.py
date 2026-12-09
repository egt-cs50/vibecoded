"""Room Lookup
Upload a roster .xlsx (one tab per period) and type a student's name.
For every period the student appears in, shows who else is in the same room.

Expected columns on every tab:
Student Last | Student First | Advisory | Teacher Last | Teacher First | Room
"""
import difflib
import re

import pandas as pd
import streamlit as st

REQUIRED = [
    "Student Last", "Student First", "Advisory",
    "Teacher Last", "Teacher First", "Room",
]


def norm(value) -> str:
    """Lowercase, trim, collapse whitespace; blank/NaN becomes ''."""
    if pd.isna(value):
        return ""
    return re.sub(r"\s+", " ", str(value)).strip().casefold()


def norm_query(query: str) -> str:
    """'Smith, Jane' and 'Jane Smith' both become comparable strings."""
    return norm(query.replace(",", " "))


@st.cache_data(show_spinner=False)
def load_workbook(file_bytes: bytes):
    """Return ({period: DataFrame}, [warnings]). Every cell is read as text."""
    import io

    sheets = pd.read_excel(io.BytesIO(file_bytes), sheet_name=None, dtype=str)
    periods, warnings = {}, []
    for name, df in sheets.items():
        df.columns = [str(c).strip() for c in df.columns]
        missing = [c for c in REQUIRED if c not in df.columns]
        if missing:
            warnings.append(f"Tab '{name}' skipped, missing columns: {', '.join(missing)}")
            continue
        df = df[REQUIRED].copy()
        df = df.dropna(how="all")
        for col in REQUIRED:
            df[col] = df[col].fillna("").astype(str).str.strip()
        df["_first"] = df["Student First"].map(norm)
        df["_last"] = df["Student Last"].map(norm)
        df["_room"] = df["Room"].map(norm)
        df["_full"] = df["_first"] + " " + df["_last"]
        df["_rev"] = df["_last"] + " " + df["_first"]
        periods[name] = df.reset_index(drop=True)
    return periods, warnings


def find_student(df: pd.DataFrame, query: str) -> pd.DataFrame:
    q = norm_query(query)
    hits = df[(df["_full"] == q) | (df["_rev"] == q)]
    return hits.drop_duplicates(subset=["_first", "_last", "Advisory", "_room"])


def classmates(df: pd.DataFrame, student: pd.Series) -> pd.DataFrame:
    same_room = df[df["_room"] == student["_room"]]
    is_self = (
        (same_room["_first"] == student["_first"])
        & (same_room["_last"] == student["_last"])
        & (same_room["Advisory"] == student["Advisory"])
    )
    out = same_room[~is_self].drop_duplicates(
        subset=["_first", "_last", "Advisory"]
    )
    return out.sort_values(["_last", "_first"])


def suggestions(periods: dict, query: str, n: int = 5):
    q = norm_query(query)
    names = {}
    for df in periods.values():
        for _, r in df.iterrows():
            names[r["_full"]] = f'{r["Student First"]} {r["Student Last"]}'
    close = difflib.get_close_matches(q, list(names), n=n, cutoff=0.6)
    return [names[c] for c in close]


def main():
    st.set_page_config(page_title="Room Lookup", page_icon="🏫")
    st.title("Room Lookup")

    upload = st.file_uploader("Roster spreadsheet (.xlsx)", type=["xlsx"])
    query = st.text_input("Student name", placeholder="Jane Smith  or  Smith, Jane")

    if not upload:
        st.info("Upload a roster to begin.")
        return

    try:
        periods, warnings = load_workbook(upload.getvalue())
    except Exception as exc:
        st.error(f"Could not read that file: {exc}")
        return

    for w in warnings:
        st.warning(w)
    if not periods:
        st.error("No usable tabs found.")
        return
    if not query.strip():
        st.caption(f"Loaded {len(periods)} periods: {', '.join(periods)}")
        return

    st.header(query.strip())
    found_any = False

    for period, df in periods.items():
        st.subheader(period)
        hits = find_student(df, query)

        if hits.empty:
            st.write("Not found in this period.")
            continue
        found_any = True

        if len(hits) > 1:
            labels = [
                f'{r["Student First"]} {r["Student Last"]} | Advisory {r["Advisory"]} | Room {r["Room"]}'
                for _, r in hits.iterrows()
            ]
            choice = st.radio(
                "More than one match, pick one:", labels, key=f"pick-{period}"
            )
            student = hits.iloc[labels.index(choice)]
        else:
            student = hits.iloc[0]

        if not student["_room"]:
            st.warning("This student has no room listed for this period.")
            continue

        teacher = f'{student["Teacher First"]} {student["Teacher Last"]}'.strip()
        others = classmates(df, student)
        st.markdown(
            f'**Room {student["Room"]}**'
            + (f" · {teacher}" if teacher else "")
            + f' · Advisory {student["Advisory"]}'
            + f" · {len(others)} other students"
        )
        if not others.empty:
            table = others[["Student Last", "Student First", "Advisory"]]
            st.dataframe(table, hide_index=True, use_container_width=True)

    if not found_any:
        st.error("No student by that name in any period.")
        close = suggestions(periods, query)
        if close:
            st.write("Did you mean: " + ", ".join(close))


if __name__ == "__main__":
    main()