COURSE = "425"
NETID = "wppark"

import matplotlib
matplotlib.use("Agg")  # draw charts to files, no window
import matplotlib.pyplot as plt
import pandas as pd

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday",
             "Friday", "Saturday", "Sunday"]
TODAY = pd.Timestamp("2022-12-01")  # the lab's "as of" date


def md_table(df):
    """Turn a DataFrame into a markdown table for FACTS.md."""
    def fmt(col, v):
        if pd.isna(v):
            return ""
        if isinstance(v, pd.Timestamp):
            return v.strftime("%Y-%m-%d")
        if isinstance(v, float):
            s = f"{v:.4f}".rstrip("0")  # up to 4 decimals, no trailing zeros
            return s + "0" if s.endswith(".") else s
        if isinstance(v, int) and col != "LogEntry":  # IDs stay plain
            return f"{v:,}"
        return str(v)
    cols = list(df.columns)
    rows = ["| " + " | ".join(cols) + " |",
            "|" + "---|" * len(cols)]
    for rec in df.itertuples(index=False):
        rows.append("| " + " | ".join(fmt(c, v) for c, v in zip(cols, rec)) + " |")
    return "\n".join(rows)


def load_data():
    employees = pd.read_csv("data/employee_data.csv",
                            parse_dates=["StartDate", "EndDate"])
    logins = pd.read_csv("data/login_log.csv.gz",
                         parse_dates=["Date"])
    return employees, logins


# ---------- Part 2: basic questions ----------

def total_attempts(logins):
    """2a. Every row in the log is one login attempt."""
    return len(logins)


def failure_pct(logins):
    """2b. Failed attempts as a percent of all attempts, 2 decimals."""
    failed = (logins["LoginSuccess"] == "Failure").sum()
    return round(failed / len(logins) * 100, 2)


def attempts_by_weekday(logins):
    """2c. Attempt counts by day of week, Monday to Sunday."""
    counts = logins["Date"].dt.day_name().value_counts()
    return counts.reindex(DAY_ORDER, fill_value=0)


def chart_attempts_by_weekday(counts, path="logins_by_day.png"):
    """2c. Bar chart of attempts by day of week, saved as a PNG."""
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(counts.index, counts.values, color="#3b6ea5")
    ax.set_title("Login attempts by day of week (May-Nov 2022)")
    ax.set_ylabel("Login attempts")
    ax.yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    for i, v in enumerate(counts.values):
        ax.text(i, v, f"{v:,}", ha="center", va="bottom", fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def avg_attempts_per_employee_active_day(logins, employees):
    """2d. Attempts per employee per day they were active, 2 decimals.

    Only usernames in the employee file count (inner join), so the
    non-employee 'Admin' account is excluded. An employee is 'active'
    on a date if they made at least one attempt (success or failure)
    that day. Days with no attempts are not counted.
    """
    emp_logins = logins[logins["UserName"].isin(employees["UserName"])]
    active_days = emp_logins[["UserName", "Date"]].drop_duplicates()
    return round(len(emp_logins) / len(active_days), 2), len(emp_logins), len(active_days)


# ---------- Part 3: employee analysis ----------

def employee_login_counts(logins, employees, path="employee_logins.csv"):
    """3. Successful and failed logins for every employee.

    Starts from the employee file (left join) so employees with no
    logins still appear. Their counts are 0 here because "number of
    logins" really is zero for them, not unknown.
    """
    counts = (logins.groupby(["UserName", "LoginSuccess"]).size()
              .unstack(fill_value=0)
              .rename(columns={"Success": "SuccessfulLogins",
                               "Failure": "FailedLogins"}))
    df = employees[["UserName", "FirstName", "LastName"]].merge(
        counts, left_on="UserName", right_index=True, how="left")
    df[["SuccessfulLogins", "FailedLogins"]] = (
        df[["SuccessfulLogins", "FailedLogins"]].fillna(0).astype(int))
    df["EmployeeName"] = df["FirstName"] + " " + df["LastName"]
    df = (df[["UserName", "EmployeeName", "SuccessfulLogins", "FailedLogins"]]
          .sort_values(["SuccessfulLogins", "UserName"],
                       ascending=[False, True]))
    df.to_csv(path, index=False)
    return df


def username_failure_rates(logins):
    """3. Failure rate for every username in the log (employee or not)."""
    g = logins.groupby("UserName")["LoginSuccess"]
    df = pd.DataFrame({
        "TotalAttempts": g.size(),
        "FailedAttempts": g.apply(lambda s: (s == "Failure").sum()),
    })
    df["FailureRate"] = df["FailedAttempts"] / df["TotalAttempts"]
    df = (df.reset_index()
          .sort_values(["FailureRate", "TotalAttempts"], ascending=False))
    return df


def chart_failure_rates(rates, top_n=15, path="failure_rates_top15.png"):
    """3. Horizontal bar chart of the highest username failure rates."""
    top = rates.head(top_n).iloc[::-1]  # highest at the top of the chart
    overall = rates["FailedAttempts"].sum() / rates["TotalAttempts"].sum()
    colors = ["#c0392b" if r >= 0.99 else "#3b6ea5" for r in top["FailureRate"]]
    fig, ax = plt.subplots(figsize=(8, 5.5))
    ax.barh(top["UserName"], top["FailureRate"] * 100, color=colors)
    ax.axvline(overall * 100, color="gray", linestyle="--", linewidth=1)
    ax.text(overall * 100, len(top) - 0.5, f" overall {overall:.1%}",
            color="gray", fontsize=8, va="bottom")
    for y, (r, n) in enumerate(zip(top["FailureRate"], top["TotalAttempts"])):
        ax.text(r * 100, y, f" {r:.1%}  ({n:,} attempts)", va="center",
                fontsize=8)
    ax.set_xlim(0, 125)
    ax.set_xlabel("Failure rate (%)")
    ax.set_title(f"Top {top_n} usernames by login failure rate")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def post_termination_logins(logins, employees,
                            path="post_termination_logins.csv"):
    """3. Logins dated one day or more after the employee's EndDate.

    Inner join: only employees with an EndDate can qualify. Blank
    EndDates stay null and never match.
    """
    m = logins.merge(employees, on="UserName", how="inner")
    m = m[(m["Date"] - m["EndDate"]).dt.days >= 1].copy()
    m["EmployeeName"] = m["FirstName"] + " " + m["LastName"]
    df = (m.rename(columns={"Date": "LoginDate"})
          [["LogEntry", "EmployeeName", "EndDate", "LoginDate", "LoginSuccess"]]
          .sort_values("LogEntry"))
    df.to_csv(path, index=False)
    return df


def inactive_accounts(logins, employees, days=30):
    """3. Current employees whose last login was 30+ days before TODAY.

    Only employees with no EndDate and at least one login. Employees who
    never logged in have no last-login date (null), so they are left out
    rather than treated as day 0.
    """
    last = logins.groupby("UserName")["Date"].max().rename("LastLoginDate")
    current = employees[employees["EndDate"].isna()]
    df = current.merge(last, left_on="UserName", right_index=True,
                       how="inner")
    df["TimeToLogin"] = (TODAY - df["LastLoginDate"]).dt.days
    df = (df[df["TimeToLogin"] >= days]
          [["UserName", "LastLoginDate", "TimeToLogin"]]
          .sort_values("TimeToLogin", ascending=False))
    return df


def non_employee_logins(logins, employees):
    """3. Attempts by usernames not found in the employee file."""
    ne = logins[~logins["UserName"].isin(employees["UserName"])]
    outcome = ne["LoginSuccess"].value_counts()
    failures_by_country = (ne[ne["LoginSuccess"] == "Failure"]["Country"]
                           .value_counts().rename_axis("Country")
                           .reset_index(name="FailedAttempts"))
    return {
        "total": len(ne),
        "usernames": sorted(ne["UserName"].unique()),
        "succeeded": int(outcome.get("Success", 0)),
        "failed": int(outcome.get("Failure", 0)),
        "failures_by_country": failures_by_country,
    }


# ---------- Part 4: data integrity ----------

def missing_log_entries(logins, path="missing_log_entries.csv"):
    """4. Every LogEntry number missing between the lowest and highest ID."""
    present = set(logins["LogEntry"])
    full = range(logins["LogEntry"].min(), logins["LogEntry"].max() + 1)
    missing = pd.DataFrame({"MissingLogEntry": [n for n in full
                                                 if n not in present]})
    missing.to_csv(path, index=False)
    return missing


def gap_days(logins):
    """4. For each gap in LogEntry, the date and time of the record just
    after it. Grouped by date, this shows when records were deleted."""
    s = logins.sort_values("LogEntry").reset_index(drop=True)
    s["ts"] = s["Date"] + pd.to_timedelta(s["LoginTime"])
    after = s[s["LogEntry"].diff() > 1].copy()
    after["Missing"] = (s["LogEntry"].diff()[after.index] - 1).astype(int)
    df = (after.groupby(after["Date"].dt.date)
          .agg(Gaps=("LogEntry", "size"), MissingRecords=("Missing", "sum"),
               FirstGapAround=("ts", "min"), LastGapAround=("ts", "max"))
          .reset_index().rename(columns={"Date": "GapDate"}))
    df["Weekday"] = pd.to_datetime(df["GapDate"]).dt.day_name()
    df["FirstGapAround"] = df["FirstGapAround"].dt.strftime("%H:%M")
    df["LastGapAround"] = df["LastGapAround"].dt.strftime("%H:%M")
    return df[["GapDate", "Weekday", "Gaps", "MissingRecords",
               "FirstGapAround", "LastGapAround"]]


def deletion_suspects(logins, gaps, top_n=10):
    """4. Who was successfully logged in on the days records went missing?

    Someone who deleted records had to be in the system that day. Count,
    for every username, how many of the gap days they had at least one
    successful login. Also show how many days they were active overall,
    so a person who simply logs in every day can be told apart.
    """
    days = set(pd.to_datetime(gaps["GapDate"]).dt.date)
    ok = logins[logins["LoginSuccess"] == "Success"]
    on_gap_days = (ok[ok["Date"].dt.date.isin(days)]
                   .groupby("UserName")["Date"].nunique())
    active_days = ok.groupby("UserName")["Date"].nunique()
    df = pd.DataFrame({"GapDaysPresent": on_gap_days,
                       "TotalActiveDays": active_days[on_gap_days.index]})
    df["OfGapDays"] = f"of {len(days)}"
    df = (df.reset_index()
          .sort_values(["GapDaysPresent", "UserName"], ascending=[False, True]))
    return df.head(top_n)[["UserName", "GapDaysPresent", "OfGapDays",
                           "TotalActiveDays"]]


def gap_timing(logins, usernames):
    """4. How close each candidate's logins were to the gaps.

    For every gap, find the candidate's most recent successful login
    earlier that same day and measure the minutes between it and the
    record just after the gap. A gap with no earlier same-day login for
    that person is left out (null), not counted as 0 minutes.
    """
    s = logins.sort_values("LogEntry").reset_index(drop=True)
    s["ts"] = s["Date"] + pd.to_timedelta(s["LoginTime"])
    gap_ts = (s.loc[s["LogEntry"].diff() > 1, ["ts"]]
              .sort_values("ts").reset_index(drop=True))
    ok = s[s["LoginSuccess"] == "Success"]
    rows = []
    for u in usernames:
        mine = ok[ok["UserName"] == u]
        prior = (mine[["ts"]].rename(columns={"ts": "login_ts"})
                 .sort_values("login_ts"))
        m = pd.merge_asof(gap_ts, prior, left_on="ts", right_on="login_ts",
                          direction="backward")
        m = m[m["login_ts"].dt.date == m["ts"].dt.date]
        mins = (m["ts"] - m["login_ts"]).dt.total_seconds() / 60
        rows.append({
            "UserName": u,
            "SuccessfulLoginsPerActiveDay":
                round(len(mine) / mine["Date"].nunique(), 1),
            "GapsWithEarlierLoginSameDay": f"{len(m)} of {len(gap_ts)}",
            "MedianMinutesBeforeGap": round(mins.median(), 1),
            "GapsWithin15Min": int((mins <= 15).sum()),
        })
    return pd.DataFrame(rows)


# ---------- Part 5: holidays ----------

HOLIDAYS = {
    "Memorial Day": "2022-05-30",
    "Independence Day": "2022-07-04",
    "Labor Day": "2022-09-05",
    "Thanksgiving": "2022-11-24",
}


def holiday_summary(logins, path="holiday_summary.csv", weeks=2):
    """5. Logins on each company holiday vs. a normal-workday baseline.

    Baseline: the average number of attempts on the same weekday in the
    2 weeks before and 2 weeks after the holiday. Dates outside the data
    (after Nov 30) and other holidays are skipped, not counted as 0.
    """
    first, last = logins["Date"].min(), logins["Date"].max()
    holiday_dates = {pd.Timestamp(d) for d in HOLIDAYS.values()}
    daily = logins.groupby("Date").size()
    rows = []
    for name, d in HOLIDAYS.items():
        day = pd.Timestamp(d)
        on = logins[logins["Date"] == day]
        base_days = [day + pd.Timedelta(weeks=k)
                     for k in range(-weeks, weeks + 1) if k != 0]
        base_days = [b for b in base_days
                     if first <= b <= last and b not in holiday_dates]
        base_avg = daily.reindex(base_days).mean()
        actual = len(on)
        fails = on[on["LoginSuccess"] == "Failure"]
        top_country = fails["Country"].value_counts()
        top_user = fails["UserName"].value_counts()
        rows.append({
            "Holiday": name,
            "Date": day.strftime("%Y-%m-%d"),
            "Weekday": day.day_name(),
            "ActualAttempts": actual,
            "SuccessfulAttempts": int((on["LoginSuccess"] == "Success").sum()),
            "FailedAttempts": int((on["LoginSuccess"] == "Failure").sum()),
            "UniqueUsernames": on["UserName"].nunique(),
            "BaselineDates": "; ".join(b.strftime("%Y-%m-%d") for b in base_days),
            "BaselineAvgAttempts": round(base_avg, 1),
            "ActualAsPctOfBaseline": round(actual / base_avg * 100, 1),
            # breakdown of the failures (added after the agent's follow-up)
            "FailedOutsideUS": int((fails["Country"] != "United States").sum()),
            "TopFailedCountry": top_country.index[0] if len(top_country) else "",
            "TopFailedCountryCount": int(top_country.iloc[0]) if len(top_country) else 0,
            "TopFailedUsername": top_user.index[0] if len(top_user) else "",
            "TopFailedUsernameCount": int(top_user.iloc[0]) if len(top_user) else 0,
            "DistinctFailedIPs": fails["IPAddress"].nunique(),
        })
    df = pd.DataFrame(rows)
    df.to_csv(path, index=False)
    return df


def chart_holidays(summary, path="holiday_vs_baseline.png"):
    """5. Side-by-side bars: actual holiday attempts vs. baseline."""
    x = range(len(summary))
    w = 0.38
    fig, ax = plt.subplots(figsize=(8, 4.5))
    b1 = ax.bar([i - w / 2 for i in x], summary["BaselineAvgAttempts"], w,
                label="Baseline: same weekday ±2 weeks (avg)", color="#9aa5b1")
    b2 = ax.bar([i + w / 2 for i in x], summary["ActualAttempts"], w,
                label="Actual on holiday", color="#3b6ea5")
    for bars in (b1, b2):
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                    f"{bar.get_height():,.0f}", ha="center", va="bottom",
                    fontsize=8)
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"{h}\n{d}" for h, d in
                        zip(summary["Holiday"], summary["Date"])])
    ax.set_ylabel("Login attempts")
    ax.yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_title("Login attempts on company holidays vs. a normal workday")
    ax.legend(fontsize=8, loc="upper left", bbox_to_anchor=(0, -0.18), ncol=2,
              frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def holiday_anomaly_breakdown(logins, employees, summary):
    """5. Detail on the holiday furthest above its baseline.

    The agent asked: where did the failures come from, which usernames
    were targeted, when did they happen, and did anyone get in?
    """
    row = summary.loc[summary["ActualAsPctOfBaseline"].idxmax()]
    day = pd.Timestamp(row["Date"])
    on = logins[logins["Date"] == day]
    fails = on[on["LoginSuccess"] == "Failure"]
    ok = on[on["LoginSuccess"] == "Success"]

    by_location = (fails.groupby(["Country", "State"]).size()
                   .rename("FailedAttempts").reset_index()
                   .sort_values("FailedAttempts", ascending=False))

    # Targeted usernames, left-joined to the employee file: a username
    # not in the file keeps a null status instead of being dropped.
    users = (fails.groupby("UserName").agg(
                 FailedAttempts=("LogEntry", "size"),
                 DistinctIPs=("IPAddress", "nunique"),
                 Countries=("Country", lambda s: ", ".join(sorted(s.unique()))))
             .reset_index()
             .merge(employees[["UserName", "EndDate"]], on="UserName",
                    how="left", indicator=True))
    users["EmployeeStatus"] = users.apply(
        lambda r: "not in employee file" if r["_merge"] == "left_only"
        else ("terminated" if pd.notna(r["EndDate"]) else "current"), axis=1)
    users = (users.drop(columns=["_merge"])
             .sort_values("FailedAttempts", ascending=False))

    by_hour = (fails["LoginTime"].str[:2].astype(int).value_counts()
               .reindex(range(24), fill_value=0).rename_axis("Hour")
               .reset_index(name="FailedAttempts"))

    top_country = row["TopFailedCountry"]
    attack = fails[fails["Country"] == top_country]
    attack_ips = set(attack["IPAddress"])
    ever_ok_from_attack_ips = int(
        ((logins["IPAddress"].isin(attack_ips))
         & (logins["LoginSuccess"] == "Success")).sum())
    target = row["TopFailedUsername"]
    target_ok = ok[ok["UserName"] == target][["LogEntry", "LoginTime",
                                              "IPAddress", "State", "Country"]]
    return {
        "holiday": row["Holiday"], "date": row["Date"],
        "by_location": by_location, "users": users, "by_hour": by_hour,
        "top_country": top_country,
        "attack_count": len(attack), "attack_ips": len(attack_ips),
        "attack_first": attack["LoginTime"].min(),
        "attack_last": attack["LoginTime"].max(),
        "attack_ip_prefixes": sorted({ip.rsplit(".", 1)[0] + ".x"
                                      for ip in attack_ips}),
        "ever_ok_from_attack_ips": ever_ok_from_attack_ips,
        "country_other_days": int(((logins["Country"] == top_country)
                                   & (logins["Date"] != day)).sum()),
        "target": target, "target_ok": target_ok,
    }


def chart_holiday_failures_by_hour(b, path="holiday_anomaly_by_hour.png"):
    """5. Failed attempts by hour on the anomalous holiday."""
    h = b["by_hour"]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(h["Hour"], h["FailedAttempts"], color="#c0392b")
    ax.set_xticks(range(0, 24, 2))
    ax.set_xlabel("Hour of day (log time)")
    ax.set_ylabel("Failed attempts")
    ax.yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_title(f"Failed login attempts by hour on {b['holiday']} ({b['date']})")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


# ---------- Part 6: travel distance ----------

FLAG_MILES = 500   # farther than you could reasonably drive...
FLAG_HOURS = 24    # ...between one login and the next within a day
EARTH_RADIUS_MI = 3958.8


def haversine_miles(lat1, lon1, lat2, lon2):
    """Great-circle distance in miles between two lat/long points."""
    import numpy as np
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    a = (np.sin((lat2 - lat1) / 2) ** 2
         + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_RADIUS_MI * np.arcsin(np.sqrt(a))


def consecutive_us_pairs(logins):
    """6. Each U.S. login attempt paired with the same username's previous
    U.S. attempt (success or failure: either way someone was at that
    location), with the distance and time between them."""
    u = logins[logins["Country"] == "United States"].copy()
    u["ts"] = u["Date"] + pd.to_timedelta(u["LoginTime"])
    u = u.sort_values(["UserName", "ts", "LogEntry"])
    prev = u.groupby("UserName")[["LogEntry", "ts", "State", "IPAddress",
                                  "Latitude", "Longitude"]].shift()
    u = u.join(prev.add_prefix("Prev")).dropna(subset=["PrevLogEntry"])
    u["DistanceMiles"] = haversine_miles(u["PrevLatitude"], u["PrevLongitude"],
                                         u["Latitude"], u["Longitude"])
    u["HoursBetween"] = (u["ts"] - u["Prevts"]).dt.total_seconds() / 3600
    return u


def distance_flags(pairs, path="distance_flags.csv"):
    """6. Flag pairs more than FLAG_MILES apart within FLAG_HOURS.

    Expectation: an employee's consecutive logins should be close
    together. Moving 500+ miles from one login to the next within a day
    means a flight (or a VPN/location error), which is worth a look.
    """
    f = pairs[(pairs["DistanceMiles"] > FLAG_MILES)
              & (pairs["HoursBetween"] < FLAG_HOURS)].copy()
    f["ImpliedMPH"] = (f["DistanceMiles"] / f["HoursBetween"]).round(1)
    f["SameDay"] = f["Prevts"].dt.date == f["ts"].dt.date
    out = pd.DataFrame({
        "UserName": f["UserName"],
        "PrevLogEntry": f["PrevLogEntry"].astype(int),
        "PrevDateTime": f["Prevts"].dt.strftime("%Y-%m-%d %H:%M:%S"),
        "PrevState": f["PrevState"],
        "PrevIPAddress": f["PrevIPAddress"],
        "PrevLatitude": f["PrevLatitude"], "PrevLongitude": f["PrevLongitude"],
        "LogEntry": f["LogEntry"],
        "DateTime": f["ts"].dt.strftime("%Y-%m-%d %H:%M:%S"),
        "State": f["State"], "IPAddress": f["IPAddress"],
        "Latitude": f["Latitude"], "Longitude": f["Longitude"],
        "LoginSuccess": f["LoginSuccess"],
        "DistanceMiles": f["DistanceMiles"].round(1),
        "HoursBetween": f["HoursBetween"].round(2),
        "ImpliedMPH": f["ImpliedMPH"],
        "SameDay": f["SameDay"],
    }).sort_values("PrevLogEntry")
    out.to_csv(path, index=False)
    return out


def chart_distance(pairs, flags, path="distance_vs_time.png"):
    """6. Distance vs. hours between consecutive logins. Every pair where
    the location changed is grey; flagged pairs are red; the shaded box
    is the flag zone (500+ miles in under 24 hours)."""
    moved = pairs[pairs["DistanceMiles"] > 0]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.axvspan(0, FLAG_HOURS, ymin=0, ymax=1, alpha=0)  # keep x range
    ax.fill_between([0, FLAG_HOURS], FLAG_MILES, 2000, color="#c0392b",
                    alpha=0.08, label="Flag zone: >500 mi in <24 h")
    ax.scatter(moved["HoursBetween"].clip(upper=96), moved["DistanceMiles"],
               s=6, color="#9aa5b1", alpha=0.4,
               label=f"Location changed, not flagged ({len(moved) - len(flags):,})")
    ax.scatter(flags["HoursBetween"], flags["DistanceMiles"], s=22,
               color="#c0392b", label=f"Flagged ({len(flags)})", zorder=3)
    ax.set_xlim(0, 96)
    ax.set_ylim(0, 2000)
    ax.set_xlabel("Hours since previous login (capped at 96)")
    ax.set_ylabel("Distance from previous login (miles)")
    ax.set_title("Distance vs. time between consecutive U.S. logins")
    ax.legend(fontsize=8, loc="upper right")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


# ---------- Part 7: our own check ----------

SPIKE_RATIO = 4      # a day with 4x the person's usual number of attempts
SPIKE_MIN_ATTEMPTS = 50  # ...and at least 50 attempts, so tiny counts don't count


def volume_spikes(logins, path="volume_spikes.csv"):
    """7. Days when one username made far more attempts than usual for them.

    "Usual" is that username's own median attempts per active day.
    A spike day is SPIKE_RATIO times that median and at least
    SPIKE_MIN_ATTEMPTS attempts. For each spike day we also record how
    many attempts failed and how many states/IPs were used, to tell a
    busy workday apart from an attack.
    """
    ud = (logins.groupby(["UserName", "Date"])
          .agg(Attempts=("LogEntry", "size"),
               Failed=("LoginSuccess", lambda s: int((s == "Failure").sum())),
               States=("State", "nunique"),
               IPs=("IPAddress", "nunique"))
          .reset_index())
    ud["UsualPerDay"] = ud.groupby("UserName")["Attempts"].transform("median")
    ud["TimesUsual"] = (ud["Attempts"] / ud["UsualPerDay"]).round(1)
    spikes = ud[(ud["TimesUsual"] >= SPIKE_RATIO)
                & (ud["Attempts"] >= SPIKE_MIN_ATTEMPTS)].copy()
    spikes["FailedPct"] = (spikes["Failed"] / spikes["Attempts"] * 100).round(1)
    spikes = spikes.sort_values("TimesUsual", ascending=False)
    spikes.to_csv(path, index=False)
    return ud, spikes


def chart_volume_spikes(ud, spikes, path="volume_vs_usual.png"):
    """7. How each user-day compares to that person's usual volume.
    Most days sit near 1x; the dashed line is the spike cutoff."""
    import numpy as np
    fig, ax = plt.subplots(figsize=(8, 4.5))
    bins = np.logspace(np.log10(0.05), np.log10(600), 60)
    ax.hist(ud["TimesUsual"].clip(lower=0.05), bins=bins, color="#9aa5b1",
            label=f"All user-days ({len(ud):,})")
    ax.hist(spikes["TimesUsual"], bins=bins, color="#c0392b",
            label=f"Spike days ({len(spikes):,})")
    ax.axvline(SPIKE_RATIO, color="black", linestyle="--", linewidth=1)
    ax.text(SPIKE_RATIO, ax.get_ylim()[1] * 0.9, f"  {SPIKE_RATIO}x usual",
            fontsize=8)
    top = spikes.iloc[0]
    ax.annotate(f"{top['UserName']}\n{top['Date']:%Y-%m-%d}\n"
                f"{top['TimesUsual']:,.0f}x usual",
                xy=(top["TimesUsual"], 1), xytext=(top["TimesUsual"] / 8, 40),
                fontsize=8, arrowprops=dict(arrowstyle="->", color="#c0392b"))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Attempts that day ÷ the person's usual attempts per day (log scale)")
    ax.set_ylabel("Number of user-days (log scale)")
    ax.set_title("Daily login volume compared to each person's own normal")
    ax.legend(fontsize=8, loc="upper right")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


# ---------- FACTS.md ----------

def write_facts(f):
    lines = [
        "# FACTS",
        "",
        f"Course {COURSE} · {NETID}",
        "",
        "_Generated by `bot.py`. Do not edit by hand; rerun `python3 bot.py` instead._",
        "",
        "## Part 2 — Basic questions",
        "",
        f"**a. Total login attempts:** {f['total']:,}",
        "",
        f"**b. Percent of attempts that failed:** {f['fail_pct']:.2f}%",
        "",
        "**c. Login attempts by day of week:**",
        "",
        "| Day | Attempts |",
        "|---|---:|",
    ]
    lines += [f"| {day} | {n:,} |" for day, n in f["by_day"].items()]
    lines += [
        "",
        f"![Login attempts by day of week]({f['day_chart']})",
        "",
        "**d. Average login attempts per employee per active day:** "
        f"{f['per_active_day']:.2f}",
        "",
        f"_Method: {f['emp_attempts']:,} attempts by usernames found in "
        f"employee_data.csv ÷ {f['active_days']:,} distinct (employee, date) "
        "pairs with at least one attempt. Usernames not in the employee "
        "file (e.g. `Admin`) are excluded._",
        "",
    ]

    emp = f["emp_counts"]
    pt = f["post_term"]
    pt_summary = (pt.groupby("EmployeeName")
                  .agg(EndDate=("EndDate", "first"),
                       Logins=("LogEntry", "size"),
                       FirstLogin=("LoginDate", "min"),
                       LastLogin=("LoginDate", "max"))
                  .reset_index().sort_values("Logins", ascending=False))
    ne = f["non_emp"]
    lines += [
        "## Part 3 — Employee analysis",
        "",
        "### Logins per employee",
        "",
        f"Saved to `employee_logins.csv`: **{len(emp):,} rows** "
        "(one per employee in employee_data.csv; employees with no logins "
        f"show 0). {int((emp[['SuccessfulLogins','FailedLogins']].sum(axis=1) == 0).sum()):,} "
        "employees have no login attempts at all.",
        "",
        "Top 10 by successful logins:",
        "",
        md_table(emp.head(10)),
        "",
        "### Username failure rates (top 15)",
        "",
        "Every username in the log, employee or not. "
        "FailureRate = failed ÷ total attempts.",
        "",
        md_table(f["fail_rates"].head(15)),
        "",
        f"![Top 15 usernames by login failure rate]({f['fail_chart']})",
        "",
        "### Logins after termination",
        "",
        f"**{len(pt):,} login attempts** are dated one day or more after "
        f"the employee's EndDate, across **{pt['EmployeeName'].nunique()} "
        f"employees** ({(pt['LoginSuccess'] == 'Success').sum():,} succeeded, "
        f"{(pt['LoginSuccess'] == 'Failure').sum():,} failed). "
        "Full list (LogEntry ascending) in `post_termination_logins.csv`.",
        "",
        "Summary by employee:",
        "",
        md_table(pt_summary),
        "",
        "First 20 rows of the full list:",
        "",
        md_table(pt.head(20)),
        "",
        "### Inactive accounts (not terminated, no login for 30+ days as of 2022-12-01)",
        "",
        f"**{len(f['inactive'])} accounts.**",
        "",
        md_table(f["inactive"]) if len(f["inactive"]) else "_None._",
        "",
        "### Login attempts by usernames not in the employee file",
        "",
        f"**{ne['total']:,} attempts** by username(s) "
        f"{', '.join('`' + u + '`' for u in ne['usernames'])}: "
        f"**{ne['succeeded']:,} succeeded, {ne['failed']:,} failed.**",
        "",
        "Failures by country:",
        "",
        md_table(ne["failures_by_country"]),
        "",
    ]

    miss = f["missing"]
    gaps = f["gaps"]
    sus = f["suspects"]
    lines += [
        "## Part 4 — Data integrity",
        "",
        "### Missing LogEntry numbers",
        "",
        f"LogEntry runs from {f['first_id']} to {f['last_id']}. "
        f"**{len(miss):,} numbers are missing**, in {gaps['Gaps'].sum():,} "
        f"separate gaps on {len(gaps)} dates. Full list (ascending) in "
        "`missing_log_entries.csv`.",
        "",
        "Gaps by date (times are of the record just after each gap):",
        "",
        md_table(gaps),
        "",
        "### Who was in the system on every gap day?",
        "",
        "Method: whoever deleted the records had to be logged in on the "
        "days they went missing. For each username, count the gap days on "
        "which they had at least one *successful* login. TotalActiveDays "
        "is shown for context (someone who logs in every day would show up "
        "on most gap days by chance).",
        "",
        md_table(sus),
        "",
        "### Timing: how close were each candidate's logins to the gaps?",
        "",
        "For every gap, the candidate's most recent successful login earlier "
        "that same day, and the minutes between it and the record just after "
        "the gap. Same candidates as the table above.",
        "",
        md_table(f["gap_timing"]),
        "",
    ]

    hol = f["holidays"]
    lines += [
        "## Part 5 — Holidays",
        "",
        "**Expectation:** the company is closed on these days, so logins "
        "should be far below a normal workday. **Baseline:** the average "
        "number of attempts on the same weekday in the 2 weeks before and "
        "after each holiday (dates past the end of the data, Nov 30, are "
        "skipped, so Thanksgiving uses only the 2 Thursdays before it). "
        "Saved to `holiday_summary.csv`.",
        "",
        md_table(hol),
        "",
        f"![Login attempts on holidays vs. baseline]({f['holiday_chart']})",
        "",
    ]

    b = f["hol_break"]
    lines += [
        f"### Breakdown: {b['holiday']} ({b['date']})",
        "",
        "Added after the agent's follow-up questions: where did the failed "
        "attempts come from, which usernames were targeted, when did they "
        "happen, and did anyone get in?",
        "",
        f"**From {b['top_country']}:** {b['attack_count']:,} failed attempts "
        f"between {b['attack_first']} and {b['attack_last']}, from "
        f"{b['attack_ips']} different IP addresses "
        f"({', '.join(b['attack_ip_prefixes'])}). Successful logins ever "
        f"recorded from those IPs: **{b['ever_ok_from_attack_ips']}**. "
        f"Attempts from {b['top_country']} on any other day: "
        f"{b['country_other_days']}.",
        "",
        "Failed attempts by location:",
        "",
        md_table(b["by_location"]),
        "",
        "Failed attempts by username (left join to the employee file):",
        "",
        md_table(b["users"]),
        "",
        f"![Failed attempts by hour]({f['hol_hour_chart']})",
        "",
        f"Successful logins by the most-targeted username `{b['target']}` "
        "that day:",
        "",
        md_table(b["target_ok"]) if len(b["target_ok"]) else "_None._",
        "",
    ]

    p, fl = f["pairs"], f["dist_flags"]
    by_user = (fl.groupby("UserName")
               .agg(FlaggedPairs=("LogEntry", "size"),
                    States=("State", lambda s: ", ".join(sorted(
                        set(s) | set(fl.loc[s.index, "PrevState"])))),
                    MinHoursBetween=("HoursBetween", "min"),
                    MaxImpliedMPH=("ImpliedMPH", "max"))
               .reset_index())
    lines += [
        "## Part 6 — Travel distance",
        "",
        "**Method:** U.S. attempts only. Each attempt is paired with the same "
        "username's previous U.S. attempt (success or failure). Distance is "
        "the great-circle (haversine) distance between the two lat/long "
        "points, in miles.",
        "",
        f"**Expectation and threshold:** consecutive logins should be close "
        f"together. A pair is flagged if the two logins are **more than "
        f"{FLAG_MILES} miles apart and less than {FLAG_HOURS} hours apart**: "
        "too far to drive between the end of one workday and the next "
        "morning, so it needs a flight or points to a VPN or location error.",
        "",
        f"Pairs checked: {len(p):,}. Pairs where the location changed at all: "
        f"{int((p['DistanceMiles'] > 0).sum()):,}. Fastest implied speed of "
        f"any pair: {(p['DistanceMiles'] / p['HoursBetween']).max():.1f} mph.",
        "",
        f"**Flagged pairs: {len(fl)}.** On the same calendar day: "
        f"**{int(fl['SameDay'].sum())}**. Full list in `distance_flags.csv`.",
        "",
        md_table(by_user),
        "",
        f"![Distance vs. time between consecutive logins]({f['dist_chart']})",
        "",
    ]

    ud, sp = f["user_days"], f["spikes"]
    top = sp.iloc[0]
    rest = sp.iloc[1:]
    lines += [
        "## Part 7 — Our own check: unusual volume for one person",
        "",
        "**What we checked:** days when a username made far more login "
        "attempts than is normal *for that person*. \"Usual\" is each "
        "username's own median attempts per active day. A spike day is "
        f"at least {SPIKE_RATIO}x that usual number and at least "
        f"{SPIKE_MIN_ATTEMPTS} attempts. Full list in `volume_spikes.csv`.",
        "",
        f"User-days checked: {len(ud):,}. **Spike days: {len(sp):,}** across "
        f"{sp['UserName'].nunique()} usernames.",
        "",
        f"- The biggest spike by far is `{top['UserName']}` on "
        f"{top['Date']:%Y-%m-%d}: {top['Attempts']:,} attempts, "
        f"{top['TimesUsual']:,.0f}x usual (the July 4 attack from Part 5).",
        f"- Every other spike day is at most {rest['TimesUsual'].max():.1f}x "
        f"usual. Their failure share is {rest['Failed'].sum() / rest['Attempts'].sum():.1%}, "
        f"close to the overall {ud['Failed'].sum() / ud['Attempts'].sum():.1%}. "
        f"{int((rest['States'] == 1).sum())} of {len(rest)} came from a single "
        f"state and {int((rest['IPs'] == 1).sum())} from a single IP address. "
        f"Each username has a median of "
        f"{rest['UserName'].value_counts().median():.0f} spike days.",
        "",
        "Top 15 spike days:",
        "",
        md_table(sp.head(15)[["UserName", "Date", "Attempts", "UsualPerDay",
                              "TimesUsual", "Failed", "FailedPct", "States",
                              "IPs"]]),
        "",
        f"![Daily volume vs. each person's usual]({f['spike_chart']})",
        "",
    ]
    with open("FACTS.md", "w") as out:
        out.write("\n".join(lines))


def main():
    employees, logins = load_data()
    print(f"Loaded {len(employees):,} employees and {len(logins):,} login attempts")

    facts = {}
    facts["total"] = total_attempts(logins)
    facts["fail_pct"] = failure_pct(logins)
    facts["by_day"] = attempts_by_weekday(logins)
    facts["day_chart"] = chart_attempts_by_weekday(facts["by_day"])
    (facts["per_active_day"], facts["emp_attempts"],
     facts["active_days"]) = avg_attempts_per_employee_active_day(logins, employees)

    facts["emp_counts"] = employee_login_counts(logins, employees)
    facts["fail_rates"] = username_failure_rates(logins)
    facts["fail_chart"] = chart_failure_rates(facts["fail_rates"])
    facts["post_term"] = post_termination_logins(logins, employees)
    facts["inactive"] = inactive_accounts(logins, employees)
    facts["non_emp"] = non_employee_logins(logins, employees)

    facts["missing"] = missing_log_entries(logins)
    facts["first_id"] = logins["LogEntry"].min()
    facts["last_id"] = logins["LogEntry"].max()
    facts["gaps"] = gap_days(logins)
    facts["suspects"] = deletion_suspects(logins, facts["gaps"])
    facts["gap_timing"] = gap_timing(logins, facts["suspects"]["UserName"])

    facts["holidays"] = holiday_summary(logins)
    facts["holiday_chart"] = chart_holidays(facts["holidays"])
    facts["hol_break"] = holiday_anomaly_breakdown(logins, employees,
                                                   facts["holidays"])
    facts["hol_hour_chart"] = chart_holiday_failures_by_hour(facts["hol_break"])

    facts["pairs"] = consecutive_us_pairs(logins)
    facts["dist_flags"] = distance_flags(facts["pairs"])
    facts["dist_chart"] = chart_distance(facts["pairs"], facts["dist_flags"])

    facts["user_days"], facts["spikes"] = volume_spikes(logins)
    facts["spike_chart"] = chart_volume_spikes(facts["user_days"],
                                               facts["spikes"])

    write_facts(facts)
    print("Wrote FACTS.md")


if __name__ == "__main__":
    main()
