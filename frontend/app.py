import streamlit as st
import requests
import pandas as pd

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="AWS Agreement Q&A", layout="wide")
st.title("AWS Customer Agreement — RAG Q&A System")

tab1, tab2 = st.tabs(["Chat", "Analytics Dashboard"])

# ---------------- TAB 1: CHAT ----------------
with tab1:
    st.subheader("Ask a question about the AWS Customer Agreement")

    query = st.text_input("Your question:", placeholder="e.g. What are AWS's responsibilities?")

    if st.button("Ask", type="primary"):
        if not query.strip():
            st.warning("Please enter a question.")
        else:
            with st.spinner("Generating answer..."):
                try:
                    response = requests.post(f"{API_URL}/ask", json={"query": query})
                    if response.status_code == 200:
                        data = response.json()

                        st.markdown("### Answer")
                        if data["answer_found"]:
                            st.success(data["answer"])
                        else:
                            st.info(data["answer"])

                        st.caption(f"Response time: {data['response_time_ms']} ms")

                        with st.expander("View source chunks used"):
                            for i, src in enumerate(data["sources"], 1):
                                st.markdown(f"**Chunk {i}:**")
                                st.text(src)
                    else:
                        st.error(f"Error: {response.json().get('detail', 'Unknown error')}")
                except requests.exceptions.ConnectionError:
                    st.error("Could not connect to backend. Is FastAPI running?")

# ---------------- TAB 2: ANALYTICS ----------------
with tab2:
    st.subheader("Usage Analytics")

    if st.button("Refresh Analytics"):
        st.rerun()

    try:
        response = requests.get(f"{API_URL}/analytics")
        if response.status_code == 200:
            data = response.json()

            col1, col2 = st.columns(2)
            col1.metric("Total Queries", data["total_queries"])
            col2.metric("Avg Response Time (ms)", data["avg_response_time_ms"])

            st.markdown("### Most Frequently Asked Questions")
            if data["most_frequent_queries"]:
                df_freq = pd.DataFrame(data["most_frequent_queries"])
                st.bar_chart(df_freq.set_index("query"))
                st.dataframe(df_freq, use_container_width=True)
            else:
                st.info("No queries logged yet.")

            st.markdown("### Queries With No Answer Found")
            if data["unanswered_queries"]:
                df_unans = pd.DataFrame(data["unanswered_queries"])
                st.dataframe(df_unans, use_container_width=True)
            else:
                st.info("No unanswered queries yet.")
        else:
            st.error("Could not fetch analytics.")
    except requests.exceptions.ConnectionError:
        st.error("Could not connect to backend. Is FastAPI running?")