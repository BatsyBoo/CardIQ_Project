import pandas as pd
import numpy as np
import timesfm

_model = None

def get_model():
    global _model
    if _model is None:
        _model = timesfm.TimesFm(
            hparams=timesfm.TimesFmHparams(
                backend="cpu",
                per_core_batch_size=32,
                horizon_len=30,
            ),
            checkpoint=timesfm.TimesFmCheckpoint(
                huggingface_repo_id="google/timesfm-1.0-200m-pytorch"
            ),
        )
    return _model

def forecast_spend(daily_series, horizon=30):
    model = get_model()

    df = daily_series.copy()
    df["unique_id"] = "total_spend"

    forecast_df = model.forecast_on_df(
        inputs=df,
        freq="D",
        value_name="y",
        num_jobs=1,
    )

    last_date = pd.to_datetime(daily_series["ds"].max())
    future = forecast_df[pd.to_datetime(forecast_df["ds"]) > last_date].copy()
    future = future.rename(columns={
        "timesfm":       "yhat",
        "timesfm-q-0.1": "yhat_lower",
        "timesfm-q-0.9": "yhat_upper",
    })
    return future[["ds", "yhat", "yhat_lower", "yhat_upper"]].head(horizon)

def forecast_category(cat_series, horizon=1):
    model = get_model()

    values = cat_series.values.astype(float)
    if len(values) < 32:
        values = np.pad(values, (32 - len(values), 0), mode="edge")

    temp_df = pd.DataFrame({
        "unique_id": "category",
        "ds": pd.date_range(end="2024-01-01", periods=len(values), freq="MS"),
        "y":  values
    })

    result = model.forecast_on_df(
        inputs=temp_df,
        freq="MS",
        value_name="y",
        num_jobs=1,
    )
    return result["timesfm"].values[:horizon]

def detect_anomalies(daily_series, forecast_df=None):
    df = daily_series.copy()
    df["rolling_mean"] = df["y"].rolling(7, min_periods=1).mean()
    df["rolling_std"]  = df["y"].rolling(7, min_periods=1).std().fillna(0)
    df["upper_bound"]  = df["rolling_mean"] + 2 * df["rolling_std"]
    df["is_anomaly"]   = df["y"] > df["upper_bound"]
    return df