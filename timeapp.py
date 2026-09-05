import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import date, time, datetime, timedelta
import json


# =========================================================
# APP SETTINGS
# =========================================================

st.set_page_config(
    page_title="My Work Hours",
    page_icon="⏱️",
    layout="centered"
)

DATA_FILE = Path("work_hours.csv")
TARGET_FILE = Path("monthly_targets.json")

BREAK_MINUTES = 30


# =========================================================
# LOAD WORK DATA
# =========================================================

def load_data():

    columns = [
        "Date",
        "Clock In",
        "Clock Out",
        "Break Minutes",
        "Hours"
    ]

    if DATA_FILE.exists():

        try:

            df = pd.read_csv(DATA_FILE)

            # Add missing columns if using an older version
            for column in columns:

                if column not in df.columns:
                    df[column] = ""

            return df[columns]

        except Exception:

            return pd.DataFrame(columns=columns)

    return pd.DataFrame(columns=columns)


# =========================================================
# SAVE WORK DATA
# =========================================================

def save_data(df):

    df.to_csv(
        DATA_FILE,
        index=False
    )


# =========================================================
# LOAD MONTHLY TARGETS
# =========================================================

def load_targets():

    if TARGET_FILE.exists():

        try:

            with open(
                TARGET_FILE,
                "r"
            ) as file:

                return json.load(file)

        except Exception:

            return {}

    return {}


# =========================================================
# SAVE MONTHLY TARGETS
# =========================================================

def save_targets(targets):

    with open(
        TARGET_FILE,
        "w"
    ) as file:

        json.dump(
            targets,
            file,
            indent=4
        )


# =========================================================
# CALCULATE SHIFT HOURS
# =========================================================

def calculate_shift_hours(
    work_date,
    clock_in,
    clock_out
):

    start = datetime.combine(
        work_date,
        clock_in
    )

    end = datetime.combine(
        work_date,
        clock_out
    )

    # If clock-out is before clock-in,
    # assume the shift finished the next day.
    #
    # Example:
    # 22:00 -> 06:00
    if end <= start:

        end += timedelta(days=1)

    total_minutes = (
        end - start
    ).total_seconds() / 60

    # Automatically remove 30 minute break
    worked_minutes = (
        total_minutes
        - BREAK_MINUTES
    )

    if worked_minutes <= 0:
        return 0

    worked_hours = (
        worked_minutes / 60
    )

    return round(
        worked_hours,
        2
    )


# =========================================================
# FORMAT HOURS
# =========================================================

def format_hours(hours):

    hours = float(hours)

    whole_hours = int(hours)

    minutes = round(
        (hours - whole_hours)
        * 60
    )

    if minutes == 60:

        whole_hours += 1
        minutes = 0

    if minutes == 0:

        return f"{whole_hours} h"

    return (
        f"{whole_hours} h "
        f"{minutes} min"
    )


# =========================================================
# LOAD FILES
# =========================================================

df = load_data()

monthly_targets = load_targets()


# =========================================================
# TITLE
# =========================================================

st.title("⏱️ My Work Hours")

st.caption(
    "Enter your clock-in and clock-out time. "
    "A 30-minute break is automatically deducted."
)


# =========================================================
# CURRENT DATE
# =========================================================

today = date.today()


# =========================================================
# SELECT MONTH
# =========================================================

month_names = [

    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December"

]


col_month, col_year = st.columns(2)


with col_month:

    selected_month = st.selectbox(

        "Month",

        range(1, 13),

        index=today.month - 1,

        format_func=lambda x:
        month_names[x - 1]

    )


with col_year:

    selected_year = st.number_input(

        "Year",

        min_value=2020,

        max_value=2100,

        value=today.year,

        step=1

    )


selected_year = int(
    selected_year
)


# =========================================================
# MONTH KEY
# =========================================================

month_key = (

    f"{selected_year}-"
    f"{selected_month:02d}"

)


# =========================================================
# MONTHLY TARGET
# =========================================================

if month_key not in monthly_targets:

    monthly_targets[
        month_key
    ] = 60.0


target_hours = st.number_input(

    "Required hours this month",

    min_value=0.0,

    value=float(
        monthly_targets[
            month_key
        ]
    ),

    step=1.0,

    key=f"target_{month_key}"

)


# Save target automatically

if (
    monthly_targets[
        month_key
    ]
    != target_hours
):

    monthly_targets[
        month_key
    ] = target_hours

    save_targets(
        monthly_targets
    )


# =========================================================
# FILTER DATA FOR SELECTED MONTH
# =========================================================

if not df.empty:

    dates = pd.to_datetime(
        df["Date"],
        errors="coerce"
    )

    month_df = df[
        (
            dates.dt.month
            == selected_month
        )
        &
        (
            dates.dt.year
            == selected_year
        )
    ].copy()

else:

    month_df = df.copy()


# =========================================================
# CALCULATE MONTHLY TOTAL
# =========================================================

if not month_df.empty:

    worked_total = pd.to_numeric(
        month_df["Hours"],
        errors="coerce"
    ).fillna(0).sum()

else:

    worked_total = 0


remaining_hours = max(
    target_hours
    - worked_total,
    0
)


extra_hours = max(
    worked_total
    - target_hours,
    0
)


# =========================================================
# SUMMARY
# =========================================================

st.divider()

st.subheader(
    f"{month_names[selected_month - 1]} "
    f"{selected_year}"
)


col1, col2, col3 = st.columns(3)


with col1:

    st.metric(
        "Target",
        format_hours(
            target_hours
        )
    )


with col2:

    st.metric(
        "Worked",
        format_hours(
            worked_total
        )
    )


with col3:

    if extra_hours > 0:

        st.metric(
            "Extra",
            format_hours(
                extra_hours
            )
        )

    else:

        st.metric(
            "Remaining",
            format_hours(
                remaining_hours
            )
        )


# =========================================================
# PROGRESS
# =========================================================

if target_hours > 0:

    progress = (
        worked_total
        / target_hours
    )

else:

    progress = 0


st.progress(
    min(
        progress,
        1.0
    )
)


if target_hours > 0:

    st.write(
        f"**{progress * 100:.1f}%** "
        f"of your monthly hours completed."
    )


if (
    worked_total
    >= target_hours
    and target_hours > 0
):

    st.success(
        "🎉 You have completed your monthly target!"
    )


# =========================================================
# ADD SHIFT
# =========================================================

st.divider()

st.subheader(
    "➕ Add Work Shift"
)


work_date = st.date_input(

    "Work date",

    value=today

)


col_in, col_out = st.columns(2)


with col_in:

    clock_in = st.time_input(

        "Clock in",

        value=time(
            8,
            0
        )

    )


with col_out:

    clock_out = st.time_input(

        "Clock out",

        value=time(
            16,
            0
        )

    )


# =========================================================
# LIVE SHIFT CALCULATION
# =========================================================

calculated_hours = (
    calculate_shift_hours(
        work_date,
        clock_in,
        clock_out
    )
)


st.info(

    f"🕒 Shift: "
    f"{clock_in.strftime('%H:%M')} → "
    f"{clock_out.strftime('%H:%M')}\n\n"
    f"☕ Break: 30 minutes\n\n"
    f"✅ Paid working time: "
    f"**{format_hours(calculated_hours)}**"

)


# =========================================================
# ADD SHIFT BUTTON
# =========================================================

if st.button(
    "Add Shift",
    use_container_width=True,
    type="primary"
):

    shift_month = (
        work_date.month
    )

    shift_year = (
        work_date.year
    )


    # Make sure shift belongs
    # to currently selected month

    if (
        shift_month
        != selected_month
        or
        shift_year
        != selected_year
    ):

        st.error(

            "The work date must be inside "
            "the month you currently selected."

        )


    elif calculated_hours <= 0:

        st.error(

            "The shift must be longer "
            "than the 30-minute break."

        )


    else:

        new_entry = pd.DataFrame({

            "Date": [
                work_date.isoformat()
            ],

            "Clock In": [
                clock_in.strftime(
                    "%H:%M"
                )
            ],

            "Clock Out": [
                clock_out.strftime(
                    "%H:%M"
                )
            ],

            "Break Minutes": [
                BREAK_MINUTES
            ],

            "Hours": [
                calculated_hours
            ]

        })


        df = pd.concat(

            [
                df,
                new_entry
            ],

            ignore_index=True

        )


        save_data(
            df
        )


        st.success(

            f"Added "
            f"{format_hours(calculated_hours)} "
            f"for "
            f"{work_date.strftime('%d %B %Y')}."

        )


        st.rerun()


# =========================================================
# WORK HISTORY
# =========================================================

st.divider()

st.subheader(
    "📋 Work History"
)


if month_df.empty:

    st.info(
        "No shifts recorded "
        "for this month yet."
    )


else:

    # Sort newest first

    month_df["_date_sort"] = (
        pd.to_datetime(
            month_df["Date"],
            errors="coerce"
        )
    )

    month_df = (
        month_df
        .sort_values(
            "_date_sort",
            ascending=False
        )
    )


    for index, row in month_df.iterrows():

        st.markdown("---")


        # Date

        parsed_date = pd.to_datetime(
            row["Date"],
            errors="coerce"
        )


        if pd.notna(
            parsed_date
        ):

            readable_date = (
                parsed_date.strftime(
                    "%A, %d %B %Y"
                )
            )

        else:

            readable_date = str(
                row["Date"]
            )


        st.write(
            f"**{readable_date}**"
        )


        history_col1, \
        history_col2, \
        history_col3 = st.columns(
            [2, 2, 1]
        )


        # Clock times

        with history_col1:

            clock_in_value = (
                str(
                    row[
                        "Clock In"
                    ]
                )
            )

            clock_out_value = (
                str(
                    row[
                        "Clock Out"
                    ]
                )
            )


            # Support old entries
            if (
                clock_in_value
                not in [
                    "",
                    "nan"
                ]
            ):

                st.write(
                    f"🕒 "
                    f"{clock_in_value} "
                    f"→ "
                    f"{clock_out_value}"
                )

            else:

                st.write(
                    "🕒 Old manual entry"
                )


        # Hours

        with history_col2:

            hours_value = pd.to_numeric(
                row["Hours"],
                errors="coerce"
            )


            if pd.isna(
                hours_value
            ):

                hours_value = 0


            st.write(
                "✅ "
                + format_hours(
                    hours_value
                )
            )


        # Delete

        with history_col3:

            if st.button(

                "🗑️ Delete",

                key=f"delete_{index}"

            ):

                df = df.drop(
                    index
                )

                df = df.reset_index(
                    drop=True
                )

                save_data(
                    df
                )

                st.rerun()


# =========================================================
# MONTHLY TABLE
# =========================================================

if not month_df.empty:

    st.divider()

    st.subheader(
        "Monthly Details"
    )


    display_df = (
        month_df[
            [
                "Date",
                "Clock In",
                "Clock Out",
                "Break Minutes",
                "Hours"
            ]
        ]
        .copy()
    )


    display_df.columns = [

        "Date",

        "Clock In",

        "Clock Out",

        "Break (min)",

        "Worked Hours"

    ]


    st.dataframe(

        display_df,

        use_container_width=True,

        hide_index=True

    )