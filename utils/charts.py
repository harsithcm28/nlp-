"""
Chart builders using Plotly for the Streamlit dashboard.
All charts are returned as Plotly figure objects.
"""

import plotly.graph_objects as go
import plotly.express as px


def build_charts(match_result: dict) -> dict:
    """Build all dashboard charts from match results."""
    return {
        "gauge": _gauge_chart(match_result),
        "scores_radar": _scores_radar(match_result),
        "skills_bar": _skills_bar(match_result),
        "missing_skills": _missing_skills_chart(match_result),
        "score_breakdown": _score_breakdown(match_result),
    }


def _gauge_chart(result: dict) -> go.Figure:
    """Overall score gauge."""
    score = result.get("overall_score", 0)
    color = "#22c55e" if score >= 70 else "#f59e0b" if score >= 50 else "#ef4444"

    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=score,
        domain={"x": [0, 1], "y": [0, 1]},
        title={"text": "Overall Match Score", "font": {"size": 20, "color": "#e2e8f0"}},
        delta={"reference": 70, "increasing": {"color": "#22c55e"}, "decreasing": {"color": "#ef4444"}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#94a3b8", "tickfont": {"color": "#94a3b8"}},
            "bar": {"color": color, "thickness": 0.25},
            "bgcolor": "#1e293b",
            "borderwidth": 0,
            "steps": [
                {"range": [0, 40], "color": "#1e293b"},
                {"range": [40, 70], "color": "#1e3a5f"},
                {"range": [70, 100], "color": "#14532d"},
            ],
            "threshold": {
                "line": {"color": "#ffffff", "width": 3},
                "thickness": 0.75,
                "value": 70,
            },
        },
        number={"suffix": "%", "font": {"size": 40, "color": "#e2e8f0"}},
    ))

    fig.update_layout(
        paper_bgcolor="#0f172a",
        plot_bgcolor="#0f172a",
        font={"color": "#e2e8f0"},
        height=280,
        margin=dict(l=30, r=30, t=60, b=20),
    )
    return fig


def _scores_radar(result: dict) -> go.Figure:
    """Radar chart comparing all score dimensions."""
    categories = ["Overall", "Semantic", "TF-IDF", "Skills Match", "ATS"]
    values = [
        result.get("overall_score", 0),
        result.get("semantic_score", 0),
        result.get("tfidf_score", 0),
        result.get("skill_match_pct", 0),
        result.get("ats_score", 0),
    ]
    # Close the radar
    categories.append(categories[0])
    values.append(values[0])

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=values,
        theta=categories,
        fill="toself",
        fillcolor="rgba(99,102,241,0.25)",
        line={"color": "#6366f1", "width": 2},
        marker={"color": "#6366f1", "size": 6},
        name="Score",
    ))

    fig.update_layout(
        polar=dict(
            bgcolor="#1e293b",
            radialaxis=dict(
                visible=True, range=[0, 100],
                tickfont={"color": "#94a3b8", "size": 10},
                gridcolor="#334155",
                linecolor="#334155",
            ),
            angularaxis=dict(
                tickfont={"color": "#e2e8f0", "size": 12},
                linecolor="#334155",
                gridcolor="#334155",
            ),
        ),
        showlegend=False,
        paper_bgcolor="#0f172a",
        font={"color": "#e2e8f0"},
        height=320,
        margin=dict(l=60, r=60, t=40, b=40),
        title={"text": "Score Dimensions", "font": {"size": 16, "color": "#e2e8f0"}, "x": 0.5},
    )
    return fig


def _skills_bar(result: dict) -> go.Figure:
    """Matched vs Missing skills horizontal bar."""
    matched = len(result.get("matched_skills", []))
    missing = len(result.get("missing_skills", []))
    extra = len(result.get("extra_skills", []))

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Matched",
        x=[matched],
        orientation="h",
        marker_color="#22c55e",
        text=[f"{matched} Matched"],
        textposition="inside",
        textfont={"color": "white", "size": 14},
    ))
    fig.add_trace(go.Bar(
        name="Missing",
        x=[missing],
        orientation="h",
        marker_color="#ef4444",
        text=[f"{missing} Missing"],
        textposition="inside",
        textfont={"color": "white", "size": 14},
    ))
    fig.add_trace(go.Bar(
        name="Additional",
        x=[extra],
        orientation="h",
        marker_color="#6366f1",
        text=[f"{extra} Extra"],
        textposition="inside",
        textfont={"color": "white", "size": 14},
    ))

    fig.update_layout(
        barmode="stack",
        paper_bgcolor="#0f172a",
        plot_bgcolor="#0f172a",
        font={"color": "#e2e8f0"},
        height=140,
        margin=dict(l=10, r=10, t=30, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font={"size": 11}),
        title={"text": "Skill Distribution", "font": {"size": 14, "color": "#e2e8f0"}},
        xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
        yaxis=dict(showticklabels=False),
    )
    return fig


def _missing_skills_chart(result: dict) -> go.Figure:
    """Missing skills priority chart."""
    missing = result.get("missing_skills", [])[:10]
    if not missing:
        fig = go.Figure()
        fig.update_layout(
            paper_bgcolor="#0f172a",
            annotations=[{"text": "🎉 No critical skills missing!", "showarrow": False,
                           "font": {"size": 18, "color": "#22c55e"}, "x": 0.5, "y": 0.5}],
            height=200,
        )
        return fig

    # Simulate priority scores (in a real app this could be weighted by JD)
    priority = list(range(len(missing), 0, -1))
    colors = ["#ef4444" if p > len(missing) * 0.6 else "#f59e0b" if p > len(missing) * 0.3 else "#6366f1"
              for p in priority]

    fig = go.Figure(go.Bar(
        x=priority,
        y=missing,
        orientation="h",
        marker_color=colors,
        text=[f"Priority {i+1}" for i in range(len(missing))],
        textposition="outside",
        textfont={"color": "#94a3b8", "size": 10},
    ))

    fig.update_layout(
        paper_bgcolor="#0f172a",
        plot_bgcolor="#0f172a",
        font={"color": "#e2e8f0"},
        height=max(200, len(missing) * 35),
        margin=dict(l=10, r=80, t=30, b=10),
        title={"text": "Missing Skills (by Priority)", "font": {"size": 14, "color": "#e2e8f0"}},
        xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
        yaxis=dict(tickfont={"size": 12}),
    )
    return fig


def _score_breakdown(result: dict) -> go.Figure:
    """Bar chart of all score components."""
    labels = ["Overall Match", "Semantic Sim.", "TF-IDF", "Skill Match", "ATS Score"]
    values = [
        result.get("overall_score", 0),
        result.get("semantic_score", 0),
        result.get("tfidf_score", 0),
        result.get("skill_match_pct", 0),
        result.get("ats_score", 0),
    ]
    colors = ["#6366f1" if v >= 70 else "#f59e0b" if v >= 50 else "#ef4444" for v in values]

    fig = go.Figure(go.Bar(
        x=labels,
        y=values,
        marker_color=colors,
        text=[f"{v:.1f}%" for v in values],
        textposition="outside",
        textfont={"color": "#e2e8f0", "size": 13},
        width=0.6,
    ))

    fig.add_hline(y=70, line_dash="dash", line_color="#22c55e",
                  annotation_text="Target 70%", annotation_font_color="#22c55e")

    fig.update_layout(
        paper_bgcolor="#0f172a",
        plot_bgcolor="#0f172a",
        font={"color": "#e2e8f0"},
        height=320,
        margin=dict(l=20, r=20, t=40, b=60),
        title={"text": "Score Breakdown", "font": {"size": 16, "color": "#e2e8f0"}, "x": 0.5},
        yaxis=dict(range=[0, 110], gridcolor="#1e293b", ticksuffix="%"),
        xaxis=dict(tickfont={"size": 12}),
    )
    return fig
