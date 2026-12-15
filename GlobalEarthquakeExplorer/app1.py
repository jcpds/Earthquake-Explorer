import streamlit as st
import pandas as pd
import numpy as np
import requests

st.set_page_config(
    page_title="Earthquake Explorer",
    page_icon="🌎",
    layout="wide"
)

# Title and introduction
st.title("Earthquake Explorer")
st.caption("Streamlit Interactive dashboard using the USGS public earthquake API.")

st.info(
    "This app lets you explore recent earthquake activity. "
    "Use the controls in the sidebar to filter by time range, magnitude, and event type. "
    "Data source: USGS Earthquake Hazards Program (public API)."
)

# Sidebar
st.sidebar.header("Filters & Controls")

# Time range
time_range_label = st.sidebar.selectbox(
    "Time range",
    ["Past Day", "Past 7 Days", "Past 30 Days"],
    help="Choose how far back in time to look for earthquakes."
)

time_range_map = {
    "Past Day": "day",
    "Past 7 Days": "week",
    "Past 30 Days": "month",
}
period = time_range_map[time_range_label]

# Magnitude filter
min_mag = st.sidebar.slider(
    "Minimum magnitude",
    min_value=0.0,
    max_value=8.0,
    value=2.5,
    step=0.1,
    help="Show only earthquakes with magnitude bigger than this."
)

# Significant only checkbox
significant_only = st.sidebar.checkbox(
    "Show only strong earthquakes (M ≥ 4.5)",
    value=False,
    help="Quick filter to focus on relevant earthquakes."
)

# Text highlighter
highlight_text = st.sidebar.text_input(
    "Highlight by location keyword",
    value="",
    help="Type a word like 'Florida' or 'New York' to highlight matching locations in the table."
)

# Max rows to see
max_rows = st.sidebar.number_input(
    "Max rows in table",
    min_value=10,
    max_value=2000,
    value=200,
    step=10,
    help="Limit how many rows are shown."
)

# Refresh button
refresh_clicked = st.sidebar.button("↻ Refresh data")
st.sidebar.caption("Click to get the latest data available.")

# Data loading function API request
@st.cache_data(show_spinner=True)
def load_earthquake_data(period: str) -> pd.DataFrame:
    """Fetch earthquake data from USGS API for the given period (day, week, month)."""
    url = f"https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_{period}.geojson"
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    records = []
    for feat in data.get("features", []):
        props = feat.get("properties", {}) or {}
        geom = feat.get("geometry", {}) or {}
        coords = geom.get("coordinates", [None, None, None])

        records.append({
            "time_utc": pd.to_datetime(props.get("time"), unit="ms", utc=True),
            "place": props.get("place"),
            "magnitude": props.get("mag"),
            "type": props.get("type"),
            "longitude": coords[0],
            "latitude": coords[1],
            "depth_km": coords[2],
            "felt_reports": props.get("felt"),
            "alert_level": props.get("alert"),
            "detail_url": props.get("url"),
        })

    df = pd.DataFrame.from_records(records)
    # Clean data
    df = df.dropna(subset=["latitude", "longitude", "magnitude"])
    df["depth_km"] = df["depth_km"].fillna(0.0)
    df["time_local"] = df["time_utc"].dt.tz_convert("US/Eastern")
    return df

# User hits refresh button
if refresh_clicked:
    st.cache_data.clear()
    st.success("Data cleared. Latest information loaded.")

# Error handling
try:
    df_raw = load_earthquake_data(period)
except requests.exceptions.RequestException as e:
    st.error("There was a problem contacting the earthquake data server.")
    st.exception(e)
    st.stop()

if df_raw.empty:
    st.warning("No earthquake data was returned for this period.")
    st.stop()

# Apply filters
df = df_raw.copy()

if significant_only:
    df = df[df["magnitude"] >= 4.5]

df = df[df["magnitude"] >= min_mag]

event_types = sorted(df["type"].dropna().unique().tolist())
selected_types = st.sidebar.multiselect(
    "Event types to include",
    options=event_types,
    default=event_types,
    help="Filter by type of seismic event."
)
if selected_types:
    df = df[df["type"].isin(selected_types)]

if highlight_text.strip():
    mask_highlight = df["place"].str.contains(highlight_text, case=False, na=False)
else:
    mask_highlight = pd.Series(False, index=df.index)

if df.empty:
    st.warning("No earthquakes match your current filters. Try lowering the minimum magnitude or including more event types.")
    st.stop()

# Summary feedback
st.success(
    f"Loaded {len(df)} earthquakes in {time_range_label.lower()} "
    f"with magnitude ≥ {min_mag:.1f}."
)

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Total events", f"{len(df):,}")
with col2:
    st.metric("Strongest magnitude", f"{df['magnitude'].max():.1f}")
with col3:
    st.metric("Average magnitude", f"{df['magnitude'].mean():.2f}")
with col4:
    st.metric("Average depth (km)", f"{df['depth_km'].mean():.1f}")

# Map
st.subheader("Earthquake Locations")
map_df = df[["latitude", "longitude", "magnitude"]].rename(
    columns={"latitude": "lat", "longitude": "lon"}
)
if map_df.empty:
    st.warning("No locations available to display on the map.")
else:
    st.map(map_df)

# Charts
st.subheader("Activity vs Magnitude")
chart_col1, chart_col2 = st.columns(2)
with chart_col1:
    st.markdown("**Events over time**")
    df_time = df.set_index("time_local").sort_index()
    count_by_hour = df_time["magnitude"].resample("3H").count()
    if not count_by_hour.empty:
        st.line_chart(count_by_hour, height=250)
    else:
        st.info("Not enough data points.")

with chart_col2:
    st.markdown("**Magnitude distribution**")
    # Simple histogram-style bar chart using value_counts
    mag_bins = pd.cut(df["magnitude"], bins=np.arange(0, 10, 0.5), right=False)
    mag_counts = mag_bins.value_counts().sort_index()
    mag_chart_data = pd.DataFrame({
        "Magnitude range": mag_counts.index.astype(str),
        "Count": mag_counts.values
    }).set_index("Magnitude range")
    if not mag_chart_data.empty:
        st.bar_chart(mag_chart_data, height=250)
    else:
        st.info("Not enough data points.")

# Interactive table
st.subheader("Earthquake Details")
table_df = df[[
    "time_local",
    "place",
    "magnitude",
    "depth_km",
    "type",
    "felt_reports",
    "alert_level",
    "detail_url",
]].sort_values("time_local", ascending=False)
if len(table_df) > max_rows:
    st.warning(
        f"There are {len(table_df):,} matching earthquakes. "
        f"Showing only the most recent {max_rows:,} rows."
    )
    table_df = table_df.head(max_rows)

# Mark highlighted rows
if highlight_text.strip():
    table_df.insert(
        0,
        "Matches keyword?",
        np.where(
            table_df["place"].str.contains(highlight_text, case=False, na=False),
            "✓",
            ""
        )
    )
st.dataframe(table_df, use_container_width=True, height=400)

# Additional info expander
with st.expander("About this app"):
    st.markdown(
        """
        **App information:**
        - Made by: Julio Perez-Delgado Jr.
        - Class: CAP4104
        - Project: 2
        - Semester: Fall2025
        """
    )
# Dev section showing raw data
with st.expander("Advanced / Raw data preview (for developers)"):
    st.write("First 5 rows of the raw dataset returned from the API:")
    st.dataframe(df_raw.head(), use_container_width=True)
    st.caption("This section is for debugging and development purposes.")
