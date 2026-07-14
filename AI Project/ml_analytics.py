"""
ml_analytics.py
---------------
K-Means clustering and behavior analysis for the Attendance Management System.
"""

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from collections import defaultdict


# ──────────────────────────────────────────────
# Cluster label names (assigned after analysis)
# ──────────────────────────────────────────────
CLUSTER_LABELS = {
    0: "🌅 Early Bird",
    1: "🕙 Regular",
    2: "🌆 Late Arriver",
    3: "⚠️  Irregular",
}


def _day_to_num(day: str) -> int:
    mapping = {
        "Monday": 0, "Tuesday": 1, "Wednesday": 2,
        "Thursday": 3, "Friday": 4, "Saturday": 5, "Sunday": 6,
    }
    return mapping.get(day, 0)


def run_kmeans(df: pd.DataFrame, n_clusters: int = 3):
    """
    Run K-Means on attendance data.

    Parameters
    ----------
    df : pd.DataFrame
        Must have columns: student_name, hour, day_of_week, date

    Returns
    -------
    dict with keys:
        - 'df_clustered'  : original df with added 'cluster' and 'cluster_label' columns
        - 'centroids'     : cluster centroid coordinates
        - 'cluster_counts': per-cluster count
        - 'student_clusters': {name: most_common_cluster_label}
        - 'n_clusters'    : actual number of clusters used
        - 'error'         : error string if clustering failed, else None
    """
    if df is None or df.empty or len(df) < n_clusters:
        return {"error": f"Not enough data for clustering (need ≥ {n_clusters} records, got {len(df) if df is not None else 0})."}

    df = df.copy()
    df["day_num"] = df["day_of_week"].apply(_day_to_num)

    features = df[["hour", "day_num"]].values.astype(float)
    scaler = StandardScaler()
    features_scaled = scaler.fit_transform(features)

    # Clamp clusters to available data
    actual_clusters = min(n_clusters, len(df))
    km = KMeans(n_clusters=actual_clusters, random_state=42, n_init=10)
    km.fit(features_scaled)

    df["cluster"] = km.labels_

    # Assign human-readable labels based on centroid hour
    centroids_original = scaler.inverse_transform(km.cluster_centers_)
    centroid_hours = {i: centroids_original[i][0] for i in range(actual_clusters)}
    sorted_by_hour = sorted(centroid_hours.items(), key=lambda x: x[1])

    label_map = {}
    label_names = ["🌅 Early Bird", "🕙 Regular", "🌆 Late Arriver"]
    for rank, (cluster_id, _) in enumerate(sorted_by_hour):
        label_map[cluster_id] = label_names[min(rank, len(label_names) - 1)]

    df["cluster_label"] = df["cluster"].map(label_map)

    # Per-student most common cluster
    student_clusters = {}
    for name, group in df.groupby("student_name"):
        most_common = group["cluster_label"].value_counts().idxmax()
        student_clusters[name] = most_common

    cluster_counts = df["cluster"].value_counts().to_dict()

    return {
        "df_clustered": df,
        "centroids": centroids_original,
        "cluster_counts": cluster_counts,
        "student_clusters": student_clusters,
        "label_map": label_map,
        "n_clusters": actual_clusters,
        "error": None,
    }


def run_behavior_analysis(df: pd.DataFrame):
    """
    Compute per-student behavioral metrics.

    Returns list of dicts with keys:
        name, total_days, attendance_rate, avg_hour, most_common_day,
        streak, earliest, latest
    """
    if df is None or df.empty:
        return []

    df = df.copy()
    df["date_parsed"] = pd.to_datetime(df["date"], format="%d-%m-%Y", errors="coerce")

    results = []

    # Total school days = unique dates in the dataset
    all_dates = df["date_parsed"].dropna().unique()
    total_school_days = max(len(all_dates), 1)

    for name, group in df.groupby("student_name"):
        group = group.sort_values("date_parsed")
        attended_dates = group["date_parsed"].dropna().unique()
        total_attended = len(attended_dates)
        attendance_rate = round((total_attended / total_school_days) * 100, 1)

        avg_hour = round(group["hour"].mean(), 1)

        most_common_day = (
            group["day_of_week"].value_counts().idxmax()
            if not group["day_of_week"].empty
            else "N/A"
        )

        # Compute max consecutive streak
        streak = _compute_streak(attended_dates, all_dates)

        # Earliest / latest arrival
        earliest = group["hour"].min()
        latest = group["hour"].max()

        results.append({
            "name": name,
            "total_days": total_attended,
            "attendance_rate": attendance_rate,
            "avg_hour": avg_hour,
            "most_common_day": most_common_day,
            "streak": streak,
            "earliest": f"{earliest:02d}:xx",
            "latest": f"{latest:02d}:xx",
        })

    return results


def _compute_streak(attended_dates, all_dates):
    """Compute the longest consecutive attendance streak."""
    if len(attended_dates) == 0:
        return 0
    attended_set = set(pd.Timestamp(d) for d in attended_dates)
    sorted_all = sorted(pd.Timestamp(d) for d in all_dates)

    max_streak = 0
    current_streak = 0
    for d in sorted_all:
        if d in attended_set:
            current_streak += 1
            max_streak = max(max_streak, current_streak)
        else:
            current_streak = 0
    return max_streak


def get_daily_counts(df: pd.DataFrame):
    """Returns a dict {day_of_week: count} for bar chart."""
    if df is None or df.empty:
        return {}
    counts = df["day_of_week"].value_counts().to_dict()
    ordered = {}
    for day in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]:
        ordered[day] = counts.get(day, 0)
    return ordered


def get_hourly_distribution(df: pd.DataFrame):
    """Returns a dict {hour: count} for histogram."""
    if df is None or df.empty:
        return {}
    return df["hour"].value_counts().sort_index().to_dict()


def get_student_monthly_trend(df: pd.DataFrame):
    """Returns monthly attendance count per student."""
    if df is None or df.empty:
        return {}
    df = df.copy()
    df["month"] = pd.to_datetime(df["date"], format="%d-%m-%Y", errors="coerce").dt.strftime("%b %Y")
    pivot = df.groupby(["month", "student_name"]).size().unstack(fill_value=0)
    return pivot
