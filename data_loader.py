import pandas as pd

def load_data(filepath):
    df = pd.read_csv(filepath)
    df["trans_date_trans_time"] = pd.to_datetime(df["trans_date_trans_time"])
    df["date"] = df["trans_date_trans_time"].dt.date
    df["hour"] = df["trans_date_trans_time"].dt.hour
    df["month"] = df["trans_date_trans_time"].dt.to_period("M").astype(str)
    return df

def get_daily_spend(df, mode="average"):
    if mode == "average":
        daily = (df.groupby("date")["amt"]
                   .mean()
                   .reset_index()
                   .rename(columns={"date": "ds", "amt": "y"}))
    else:
        daily = (df.groupby("date")["amt"]
                   .sum()
                   .reset_index()
                   .rename(columns={"date": "ds", "amt": "y"}))
    daily["ds"] = pd.to_datetime(daily["ds"])
    return daily.sort_values("ds").reset_index(drop=True)

def get_category_spend(df):
    cat = (df.groupby(["month", "category"])["amt"]
             .sum()
             .reset_index())
    return cat

def get_hourly_spend(df):
    return df.groupby("hour")["amt"].sum().reset_index()