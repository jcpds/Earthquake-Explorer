# Global Earthquake Explorer

[Portfolio](https://jcpds.github.io/) · [Watch demo on YouTube](https://youtu.be/uG4tPFIerbQ)

Explore recent earthquake activity worldwide using the USGS Earthquake Hazards Program API. Filter the same time period by magnitude and event type to compare which events appear.

## Run locally

From the repository root, use a Python virtual environment and run

```sh
python -m pip install streamlit pandas numpy requests
python -m streamlit run app1.py
```

The dashboard needs an internet connection to fetch USGS data. [Read the dashboard code](app1.py).
