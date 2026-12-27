import sqlite3
from pathlib import Path

import streamlit as st

from contentflow import DB_FILE, list_runs, run_workflow
from stress_tests import run as run_stress_tests


st.set_page_config(page_title="ContentFlow AI", page_icon="✦", layout="wide")
st.title("ContentFlow AI")
st.caption("Free, local, multi-agent content generation powered by Ollama.")

with st.sidebar:
    st.header("Configuration")
    model = st.text_input("Ollama model", "qwen3:0.6b")
    ollama_url = st.text_input("Ollama URL", "http://localhost:11434")
    st.divider()
    st.subheader("Run history")
    runs = list_runs(DB_FILE)
    if runs:
        labels = {
            f"{run['created_at']} — {run.get('brand') or 'Untitled'}": run["id"]
            for run in runs
        }
        selected_label = st.selectbox("Previous run", list(labels))
        selected_run_id = labels[selected_label]
    else:
        st.caption("No completed runs yet.")
        selected_run_id = None

brand = st.text_input("Brand", "Duolingo")
business = st.text_input("Business information", "Online language learning")
audience = st.text_input("Target audience", "Busy beginner and intermediate language learners")
theme = st.text_input("Weekly theme", "make language practice small and repeatable")

if st.button("Generate weekly content", type="primary"):
    status = st.status("Starting agents...", expanded=True)

    def progress(message: str) -> None:
        status.update(label=message)

    try:
        result = run_workflow(
            brand=brand,
            business=business,
            audience=audience,
            theme=theme,
            model=model,
            ollama_url=ollama_url,
            progress=progress,
        )
        status.update(label="Workflow complete", state="complete")
        tabs = st.tabs(["Final pack", "Plan", "Research", "Draft", "Review", "Unsupported claims"])
        output_dir = Path(result["output_dir"])
        final_pack = output_dir / "final_content_pack.md"
        unsupported_report = output_dir / "05_unsupported_claim_report.md"
        contents = [
            final_pack.read_text(encoding="utf-8"),
            result["plan"],
            result["research"],
            result["draft"],
            result["review"],
            unsupported_report.read_text(encoding="utf-8"),
        ]
        for tab, content in zip(tabs, contents):
            with tab:
                st.markdown(content)

        st.download_button(
            "Download Markdown",
            data=final_pack.read_text(encoding="utf-8"),
            file_name="final_content_pack.md",
            mime="text/markdown",
        )
        if result["docx"]:
            docx_path = Path(result["docx"])
            if docx_path.exists():
                st.download_button(
                    "Download Word document",
                    data=docx_path.read_bytes(),
                    file_name=docx_path.name,
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
    except Exception as exc:
        status.update(label="Workflow failed", state="error")
        st.error(str(exc))

if selected_run_id:
    st.divider()
    st.subheader("Saved run")
    connection = sqlite3.connect(DB_FILE)
    connection.row_factory = sqlite3.Row
    run = connection.execute("SELECT * FROM runs WHERE id = ?", (selected_run_id,)).fetchone()
    connection.close()
    if run:
        st.caption(f"Run {run['id']} • {run['created_at']}")
        history_tabs = st.tabs(["Plan", "Research", "Draft", "Review", "Unsupported claims"])
        history_content = [
            run["plan"] or "",
            run["research"] or "",
            run["draft"] or "",
            run["review"] or "",
            run["unsupported_report"] or "",
        ]
        for tab, content in zip(history_tabs, history_content):
            with tab:
                st.markdown(content)

st.divider()
st.subheader("Stress Testing")
st.caption("Run 240 reproducible synthetic application-classification scenarios.")
if st.button("Run synthetic stress tests"):
    report = run_stress_tests()
    col1, col2, col3 = st.columns(3)
    col1.metric("Scenarios", report["total"])
    col2.metric("Passed", report["passed"])
    col3.metric("Pass percentage", f"{report['pass_percentage']}%")
    for category, values in report["by_category"].items():
        st.write(f"{category}: {values['passed']}/{values['total']} passed")
