import csv
from html import escape
from io import StringIO
from pathlib import Path

import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from .intelligence import readiness
from .reports import cite_line, export


def graph(result):
    if not result.relationships:
        st.info("No relationships were recorded.")
        return
    network = nx.Graph()
    network.add_edges_from((r.source, r.target) for r in result.relationships)
    coordinates = nx.spring_layout(network, seed=19)
    connections = {name: [] for name in network}
    for edge in result.relationships:
        relationship = escape(edge.relationship)
        if edge.status == "Inferred":
            relationship += " (inferred)"
        connections[edge.source].append(f"{relationship} · {escape(edge.target)}")
        connections[edge.target].append(f"{relationship} · {escape(edge.source)}")

    fig = go.Figure()
    for status, color, dash in [("Documented", "#54776b", "solid"), ("Inferred", "#977c42", "dot")]:
        xs, ys = [], []
        for edge in result.relationships:
            if edge.status == status:
                x1, y1 = coordinates[edge.source]
                x2, y2 = coordinates[edge.target]
                xs.extend([float(x1), float(x2), None])
                ys.extend([float(y1), float(y2), None])
        if xs:
            fig.add_scatter(x=xs, y=ys, mode="lines", name=status, hoverinfo="skip", line=dict(color=color, dash=dash))
    names = sorted(network.nodes)
    fig.add_scatter(x=[float(coordinates[n][0]) for n in names], y=[float(coordinates[n][1]) for n in names],
                    mode="markers+text", text=[escape(n) for n in names], textposition="top center", showlegend=False,
                    customdata=["<br>".join(connections[n]) for n in names],
                    hovertemplate="<b>%{text}</b><br>%{customdata}<extra></extra>",
                    marker=dict(size=13, color="#24594D", line=dict(color="#F8F7F3", width=1)))
    fig.update_layout(height=400, margin=dict(l=30, r=30, t=35, b=15), hovermode="closest",
                      legend=dict(orientation="h"), xaxis=dict(visible=False), yaxis=dict(visible=False))
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False})
    edge = st.selectbox("Inspect a relationship", result.relationships,
                        format_func=lambda r: f"{r.source} → {r.target} · {r.relationship}")
    st.text(edge.status)
    for item in edge.evidence:
        st.text(cite_line(item))


def timeline_chart(milestones):
    st.caption("Follow the dated milestones in the case files. Planned dates are targets.")
    fig = go.Figure()
    for status, color, symbol in [
        ("Recorded", "#24594D", "circle"),
        ("New evidence", "#386ca2", "square"),
        ("Planned", "#977233", "diamond"),
    ]:
        points = [item for item in milestones if item[2] == status]
        if points:
            fig.add_scatter(
                x=[day for day, _, _, _, _ in points],
                y=[title for _, title, _, _, _ in points],
                mode="markers", name=status,
                marker=dict(size=12, color=color, symbol=symbol),
                customdata=[[detail, source.replace("_", " ")] for _, _, _, source, detail in points],
                hovertemplate="%{x|%d %b %Y}<br>%{y}<br>%{customdata[0]}<br>%{customdata[1]}<extra></extra>",
            )
    fig.update_layout(height=120 + 41 * len(milestones), margin=dict(l=10, r=20, t=10, b=15),
                      legend=dict(orientation="h", y=-0.28))
    fig.update_xaxes(type="date", tickformat="%d %b", nticks=5)
    fig.update_yaxes(categoryorder="array", categoryarray=[item[1] for item in milestones], autorange="reversed")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    with st.expander("Read the dates and sources"):
        for day, title, status, source, detail in milestones:
            date = pd.Timestamp(day).strftime("%d %b %Y")
            st.markdown(f"**{date} · {title}** ({status})")
            st.write(detail)
            st.caption(source.replace("_", " "))


def report_buttons(matter, result, details=None):
    with st.container(horizontal=True):
        for kind, mime in [("pdf", "application/pdf"),
                           ("docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")]:
            name = f"{matter.replace(' ', '_')}_Briefing.{kind}"
            label = "Download PDF" if kind == "pdf" else "Download Word"
            st.download_button(label, export(kind, matter, result, details=details), file_name=name,
                               mime=mime, on_click="ignore")


def report_preview(matter, result, details=None):
    st.subheader("Summary")
    st.write(result.summary)
    report_buttons(matter, result, details=details)

    with st.expander("Key findings"):
        for finding in result.findings:
            st.markdown(f"**{finding.title}**")
            st.write(finding.description)

        st.markdown("**Next steps and sources**")
        for action in result.actions:
            st.write(f"• {action}")
        for finding in result.findings:
            if finding.evidence:
                st.markdown(f"**{finding.title}**")
                for item in finding.evidence:
                    st.text(cite_line(item))


def changes_panel(changes):
    st.subheader("Change impact report")
    counts = [{"Impact": label, "Findings": len(items)} for label, items in changes.items()]
    st.dataframe(pd.DataFrame(counts), hide_index=True, width="stretch")
    for label, items in changes.items():
        if items:
            with st.expander(f"{label} · {len(items)}"):
                for item in items:
                    st.text(item)


def result_view(result, changes=None):
    score, rows = readiness(result.readiness)
    visible = st.segmented_control("Investigation view",
        ["Briefing", "Evidence", "Intelligence map", "Devil’s advocate"] + (["Change impact"] if changes else []),
        default="Briefing")
    if visible == "Briefing":
        a, b, c = st.columns(3)
        a.metric("Evidence readiness", f"{score:g}/100")
        b.metric("Findings", len(result.findings))
        c.metric("High or critical", sum(f.severity in ("High", "Critical") for f in result.findings))
        st.subheader("Executive summary")
        st.text(result.summary)
        for heading, items in [
            ("Financial exposure", result.financial), ("Contradictions", result.contradictions),
            ("Outstanding documentation", result.outstanding), ("Recommended actions", result.actions),
        ]:
            if items:
                st.subheader(heading)
                for item in items:
                    st.text(f"• {item}")
        with st.expander("Readiness checklist and limitations"):
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
            for item in result.limitations:
                st.text(item)
    elif visible == "Evidence":
        for item in result.findings:
            with st.expander(f"{item.severity} · {item.title}"):
                st.text(f"{item.category} · {item.evidence_status}")
                st.text(item.description)
                st.text(item.action)
                if item.lawyer_review:
                    st.caption("Qualified legal review required")
                for cite in item.evidence:
                    st.text(cite_line(cite))
                if item.counterevidence:
                    st.markdown("**Counterevidence**")
                    for cite in item.counterevidence:
                        st.text(cite_line(cite))
    elif visible == "Intelligence map":
        graph(result)
    elif visible == "Devil’s advocate":
        if not result.challenges:
            st.info("This example has no alternative findings to show.")
        for challenge in result.challenges:
            with st.container(border=True):
                for label, value in [("Original finding", challenge.original),
                                     ("Alternative interpretation", challenge.interpretation),
                                     ("Revised assessment", challenge.revised),
                                     ("Evidence required", challenge.required)]:
                    st.markdown(f"**{label}**")
                    st.text(value)
                for label, items in [("Supporting evidence", challenge.supporting),
                                     ("Counterevidence", challenge.counterevidence)]:
                    if items:
                        st.markdown(f"**{label}**")
                        for cite in items:
                            st.text(cite_line(cite))
    elif visible == "Change impact":
        changes_panel(changes)


def activity(events):
    if not events:
        st.caption("No tool activity was recorded.")
        return
    for item in events:
        seconds = item.get("seconds")
        label = f"{item['tool']} · {item['status']}" + (f" · {seconds:g} s" if seconds is not None else "")
        with st.expander(label):
            detail = item.get("detail")
            if isinstance(detail, dict):
                st.json(detail)
            else:
                st.text(detail or "No additional details.")


def document_view(docs, key="documents"):
    if not docs:
        st.info("This matter has no documents.")
        return
    doc = st.selectbox("File", docs, format_func=lambda d: d.name.replace("_", " "), key=key)
    st.download_button("Download original", doc.content, file_name=doc.name, on_click="ignore", key=f"{key}-download")
    suffix = Path(doc.name).suffix.lower()
    if suffix == ".csv":
        source = csv.DictReader(StringIO(doc.content.decode("utf-8-sig"), newline=""))
        table = pd.DataFrame(source, columns=source.fieldnames)
        if "Notice" in table and not table.empty and table["Notice"].nunique(dropna=False) == 1:
            st.caption(table["Notice"].iat[0])
            table = table.drop(columns="Notice")
        st.table(table, hide_index=True, border="horizontal")
    elif suffix == ".pdf":
        for page, text in doc.sections.items():
            if len(doc.sections) > 1:
                st.markdown(f"**{page}**")
            st.text(text)
    else:
        st.text("\n\n".join(doc.sections.values()))

