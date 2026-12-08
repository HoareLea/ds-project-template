"""Track a Streamlit session and explicit actions without counting reruns as visits."""

import streamlit as st
from dotenv import load_dotenv

from examples.posthog.product_analytics import StreamlitAnalytics

load_dotenv()
st.set_page_config(page_title={{ cookiecutter.project_name | string_literal }})


analytics = StreamlitAnalytics(
    st.session_state,
    app_id={{ cookiecutter.repo_name | string_literal }} + "-streamlit",
    app={{ cookiecutter.project_name | string_literal }},
)

st.title({{ cookiecutter.project_name | string_literal }})
st.write("Run a small calculation using three synthetic readings.")
if st.button("Run calculation"):
    with analytics.operation("template"):
        readings = [1.0, 2.0, 3.0]
        total = sum(readings)
    st.metric("Total", total)
