"""Build daily California ISO peaks from US EIA-930 bulk files."""
from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlretrieve

import pandas as pd

ROOT = Path(__file__).resolve().parent
BASE = "https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/"
COLUMNS = ["Balancing Authority", "Data Date", "Hour Number", "UTC Time at End of Hour",
           "Demand Forecast (MW)", "Demand (MW)", "Demand (MW) (Adjusted)"]


def peaks(path: Path, year: int) -> pd.DataFrame:
    raw = pd.read_csv(path, usecols=COLUMNS, encoding="latin1")
    raw = raw[COLUMNS]
    raw.columns = ["area", "date", "he", "utc", "forecast", "reported", "actual"]
    raw = raw[raw.area == "CISO"].copy()
    raw["date"] = pd.to_datetime(raw.date, format="%m/%d/%Y")
    hours = raw[raw.date.dt.month.isin([7, 8, 9])].sort_values(["date", "he"])
    # CISO stays on Pacific daylight time (UTC-7) throughout this sample.
    expected = pd.date_range(f"{year}-07-01 08:00", periods=92 * 24, freq="h")
    utc = pd.to_datetime(hours.utc, format="%m/%d/%Y %I:%M:%S %p")
    local_to_utc = hours.date + pd.to_timedelta(hours.he, unit="h") + timedelta(hours=7)
    if not expected.equals(pd.DatetimeIndex(utc)) or not utc.equals(local_to_utc):
        raise ValueError(f"Missing, duplicate, or misaligned hours in {year}")
    if not (hours[["forecast", "actual"]] > 0).all().all():
        raise ValueError(f"Missing or nonpositive demand in {year}")

    def daily_max(field):
        index = hours.groupby("date")[field].idxmax()
        frame = hours.loc[index].set_index("date")[[field, "he"]]
        frame.columns = [field + "_mw", field + "_he"]
        return frame

    result = daily_max("forecast").join(daily_max("actual"))
    result["adjusted_hours"] = hours.reported.ne(hours.actual).groupby(hours.date).sum()
    return result


def rebuild(folder: Path):
    series = []
    for year in range(2019, 2026):
        name = f"EIA930_BALANCE_{year}_Jul_Dec.csv"
        path = folder / name
        if not path.exists():
            print(f"Downloading {name}")
            urlretrieve(BASE + name, path)
        series.append(peaks(path, year))
    pd.concat(series).to_csv(ROOT / "data/daily_peaks.csv", float_format="%.0f")


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        rebuild(Path(folder))
