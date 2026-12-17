from __future__ import annotations

import html as html_lib
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "01_data"
SUMMARY_PATH = DATA_DIR / "daily_ibi_summary.csv"
GTA6_PATH = DATA_DIR / "gta6_attention_summary.csv"
EVENTS_PATH = DATA_DIR / "events.csv"
VALIDATION_PATH = DATA_DIR / "validation_summary.json"
GALLERY_PATH = DATA_DIR / "sample" / "chat_autopsy_samples.json"
CI_PATH = DATA_DIR / "ibi_confidence_intervals.csv"
SERIES_PATH = DATA_DIR / "ibi_5min_series.csv"
SENSITIVITY_PATH = DATA_DIR / "sensitivity_summary.json"

EVENT_COLORS = {
    "launch": "#fbbf24",
    "ooc": "#fb7185",
    "meta": "#38bdf8",
    "controversy": "#f97316",
    "special": "#6aa7ff",
    "pre-gta6": "#34d399",
    "routine": "#94a3b8",
    "unlabeled": "#64748b",
}
EVENT_LABELS = {
    "launch": "Launch",
    "ooc": "Real-life / OOC",
    "meta": "Meta discussion",
    "controversy": "Server controversy",
    "special": "Special server event",
    "pre-gta6": "Pre-GTA6 NoPixel",
    "routine": "Routine RP",
    "unlabeled": "No event label",
}
TAG_COLORS = {
    "character": "#60a5fa",
    "streamer": "#fb7185",
    "both": "#c084fc",
    "protagonist": "#34d399",
    "title": "#fbbf24",
    "neutral": "#94a3b8",
}
TAG_LABELS = {
    "character": "Character name",
    "streamer": "Streamer name",
    "both": "Both identities",
    "protagonist": "GTA6 protagonist",
    "title": "GTA6 title",
    "neutral": "Ordinary chat",
}


def load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data
def load_data():
    summary = pd.read_csv(SUMMARY_PATH, parse_dates=["stream_date"])
    events = pd.read_csv(EVENTS_PATH, parse_dates=["stream_date"])
    gta6 = pd.read_csv(GTA6_PATH, parse_dates=["stream_date"])
    summary = summary.merge(
        events[["stream_date", "event_type", "event_label", "source_url"]],
        on="stream_date",
        how="left",
    )
    summary["event_type"] = summary["event_type"].fillna("unlabeled")
    summary["event_label"] = summary["event_label"].fillna("No event label")
    ci = pd.read_csv(CI_PATH, parse_dates=["stream_date"])
    summary = summary.merge(ci[["stream_date", "ci_low", "ci_high"]], on="stream_date", how="left")
    summary = summary.sort_values("stream_date")
    series = pd.read_csv(SERIES_PATH, parse_dates=["stream_date", "bin_start_utc", "bin_end_utc"])
    return summary, gta6.sort_values("stream_date"), series


def safe(value: object) -> str:
    return html_lib.escape(str(value or ""))


def metric_card(label: str, value: str, note: str, accent: str = "#6aa7ff") -> None:
    st.markdown(
        f"""
        <div class="metric-card" style="--accent:{accent}">
          <div class="metric-label">{safe(label)}</div>
          <div class="metric-value">{safe(value)}</div>
          <div class="metric-note">{safe(note)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def insight_card(title: str, value: str, body: str, accent: str = "#6aa7ff") -> None:
    st.markdown(
        f"""
        <div class="insight-card" style="--accent:{accent}">
          <div class="insight-kicker">{safe(title)}</div>
          <div class="insight-value">{safe(value)}</div>
          <div class="insight-body">{safe(body)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def chat_card(item: dict) -> None:
    tag = item.get("tag", "neutral")
    accent = TAG_COLORS.get(tag, "#94a3b8")
    label = TAG_LABELS.get(tag, tag.title())
    timestamp = str(item.get("created_at", ""))[11:19]
    st.markdown(
        f"""
        <div class="chat-card" style="--tag:{accent}">
          <div class="chat-meta"><span>{safe(label)}</span><small>{safe(timestamp)} UTC</small></div>
          <div class="chat-text">{safe(item.get("text", ""))}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


st.set_page_config(
    page_title="xQc Immersion Break Index",
    page_icon="🎭",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    :root {
      --ink:#0b0c0f;
      --paper:#111216;
      --paper2:#15171c;
      --cream:#f3ede2;
      --muted:#9a9da6;
      --line:#2a2d34;
      --jp:#6aa7ff;
      --xqc:#ff8178;
      --mint:#7dd7af;
      --gold:#f2c96d;
    }
    .stApp {
      background-color: var(--ink);
      background-image:
        linear-gradient(rgba(255,255,255,.018) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255,255,255,.018) 1px, transparent 1px);
      background-size: 30px 30px;
      color: var(--cream);
    }
    .block-container { max-width: 1380px; padding-top: 1.7rem; padding-bottom: 4rem; }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stToolbar"] { visibility: hidden; }
    h1, h2, h3, h4 { letter-spacing: -.025em; }

    .hero {
      display: grid; grid-template-columns: minmax(0, 1.55fr) minmax(320px, .62fr);
      margin: 6px 0 24px; overflow: hidden; border: 1px solid #343841; border-radius: 8px;
      background: var(--paper); box-shadow: 10px 10px 0 rgba(106,167,255,.12), -8px 10px 0 rgba(255,129,120,.10);
    }
    .hero-left { padding: 32px 34px 30px; }
    .hero-right {
      padding: 29px 26px; border-left: 1px solid var(--line);
      background: linear-gradient(180deg, #15171c 0%, #101116 100%);
    }
    .eyebrow {
      color: var(--jp); font-family: Consolas, "Courier New", monospace;
      font-size: .72rem; font-weight: 800; letter-spacing: .13em; text-transform: uppercase;
    }
    .hero-title {
      margin: 12px 0 12px; color: var(--cream); font-family: Impact, "Arial Black", sans-serif;
      font-size: clamp(3.3rem, 6vw, 6.8rem); line-height: .86; letter-spacing: -.035em;
      text-transform: uppercase; max-width: 920px;
    }
    .hero-title em { color: var(--xqc); font-style: normal; }
    .hero-copy { color:#b8bac2; font-size:1rem; line-height:1.62; max-width:820px; }
    .pill-row { display:flex; gap:7px; flex-wrap:wrap; margin-top:18px; }
    .pill {
      display:inline-flex; padding:6px 9px; border-radius:3px; font-family:Consolas, monospace;
      font-size:.7rem; font-weight:700; letter-spacing:.02em; border:1px solid #3b3f49; color:#c8cbd2; background:#0d0e12;
    }
    .signal-label { color:var(--muted); font-family:Consolas, monospace; font-size:.67rem; font-weight:800; letter-spacing:.12em; text-transform:uppercase; }
    .duo { display:flex; align-items:center; gap:9px; margin:17px 0 21px; }
    .name-jp, .name-xqc { flex:1; padding:12px 8px; text-align:center; font-family:"Arial Black", sans-serif; font-size:1.08rem; font-weight:900; letter-spacing:.02em; }
    .name-jp { color:#07101f; background:var(--jp); transform:rotate(-1deg); }
    .name-xqc { color:#210707; background:var(--xqc); transform:rotate(1deg); }
    .duo-arrow { color:var(--cream); font-size:1.4rem; font-weight:900; }
    .hero-chat { margin-top:8px; border-top:1px solid var(--line); }
    .hero-chat-line { padding:10px 2px; border-bottom:1px dashed #30333b; font-family:Consolas, monospace; font-size:.78rem; color:#d8dae0; }
    .hero-chat-tag { display:inline-block; width:72px; color:var(--jp); font-size:.62rem; font-weight:800; text-transform:uppercase; letter-spacing:.08em; }
    .hero-chat-line.red .hero-chat-tag { color:var(--xqc); }
    .hero-micro { margin-top:15px; color:#777b84; font-family:Georgia, serif; font-style:italic; font-size:.84rem; }

    .metric-card {
      min-height:128px; padding:18px 18px 16px; border-radius:5px; background:var(--paper);
      border:1px solid var(--line); border-top:4px solid var(--accent);
      box-shadow:4px 4px 0 #17191e;
    }
    .metric-label { color:var(--muted); font-family:Consolas, monospace; font-size:.68rem; font-weight:800; text-transform:uppercase; letter-spacing:.08em; }
    .metric-value { color:var(--cream); font-family:Consolas, monospace; font-size:1.92rem; line-height:1.1; font-weight:800; margin:8px 0 4px; }
    .metric-note { color:#818590; font-size:.76rem; line-height:1.35; }
    .insight-card {
      min-height:142px; padding:18px 19px; border-radius:4px; border:1px solid var(--line);
      background:var(--paper); border-left:5px solid var(--accent); box-shadow:4px 4px 0 #17191e;
    }
    .insight-kicker { color:var(--muted); font-family:Consolas, monospace; font-size:.68rem; font-weight:800; letter-spacing:.09em; text-transform:uppercase; }
    .insight-value { font-family:Consolas, monospace; font-size:1.36rem; font-weight:800; color:var(--cream); margin:8px 0 5px; }
    .insight-body { color:#a8abb4; font-size:.82rem; line-height:1.45; }
    .panel-title { color:var(--cream); font-family:Georgia, serif; font-size:1.05rem; font-weight:700; margin:18px 0 4px; }

    .section-kicker { color:var(--jp); font-family:Consolas, monospace; font-size:.69rem; font-weight:800; letter-spacing:.12em; text-transform:uppercase; margin-bottom:3px; }
    .section-title { font-family:Georgia, "Times New Roman", serif; font-size:1.75rem; font-weight:800; color:var(--cream); margin-bottom:4px; }
    .section-copy { color:#979ba5; margin-bottom:16px; max-width:960px; font-size:.92rem; }
    .event-chip {
      display:inline-flex; align-items:center; gap:8px; padding:7px 11px; border-radius:3px;
      border:1px solid var(--accent); border-left-width:5px; background:#111318;
      color:#e3e5e8; font-family:Consolas, monospace; font-size:.76rem; font-weight:700; margin-bottom:14px;
    }
    .identity-row { display:flex; justify-content:space-between; color:#cbd0d8; font-family:Consolas, monospace; font-size:.78rem; font-weight:700; margin:15px 3px 7px; }
    .identity-bar { height:24px; display:flex; overflow:hidden; border-radius:2px; border:1px solid #3b3f49; background:#08090c; }
    .identity-role { background:repeating-linear-gradient(135deg, var(--jp), var(--jp) 10px, #5b95e8 10px, #5b95e8 20px); height:100%; }
    .identity-streamer { background:repeating-linear-gradient(135deg, var(--xqc), var(--xqc) 10px, #e96d65 10px, #e96d65 20px); height:100%; }

    .chat-card {
      min-height:112px; margin-bottom:10px; padding:14px 15px 13px; border-radius:3px;
      background:#111216; border:1px solid var(--line); border-left:4px solid var(--tag);
      box-shadow:3px 3px 0 #17191e;
    }
    .chat-meta { display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; }
    .chat-meta span { color:var(--tag); font-family:Consolas, monospace; text-transform:uppercase; font-size:.65rem; font-weight:800; letter-spacing:.08em; }
    .chat-meta small { color:#646872; font-family:Consolas, monospace; font-size:.66rem; }
    .chat-text { color:#e1e3e7; font-size:.91rem; line-height:1.45; overflow-wrap:anywhere; }

    [data-testid="stTabs"] [data-baseweb="tab-list"] { gap:0; margin-bottom:17px; border-bottom:1px solid var(--line); }
    [data-testid="stTabs"] [data-baseweb="tab"] {
      height:44px; padding:0 17px; border-radius:0; color:#858995; background:transparent;
      border:0; border-bottom:3px solid transparent; font-family:Consolas, monospace; font-size:.76rem; font-weight:800;
    }
    [data-testid="stTabs"] [aria-selected="true"] { color:var(--cream); border-bottom-color:var(--jp); background:#101116; }
    [data-testid="stMetric"] { background:transparent; }
    [data-testid="stSelectbox"] label { color:#d6d8dd !important; font-family:Consolas, monospace; font-size:.8rem; font-weight:700; }
    [data-baseweb="select"] > div { background:#111216 !important; border:1px solid #383c45 !important; border-radius:3px !important; }
    [data-testid="stExpander"] { background:#111216; border:1px solid var(--line); border-radius:4px; }
    .stButton>button, .stDownloadButton>button { border-radius:3px; background:var(--jp); color:#07101f; border:0; font-weight:800; }
    a { color:var(--jp); }
    .soft-rule { height:1px; margin:25px 0; background:var(--line); }
    @media (max-width: 900px) {
      .hero { grid-template-columns:1fr; }
      .hero-right { border-left:0; border-top:1px solid var(--line); }
      .hero-left { padding:25px 22px; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

summary, gta6, series = load_data()
validation = load_json(VALIDATION_PATH)
sensitivity = load_json(SENSITIVITY_PATH)
gallery_data = load_json(GALLERY_PATH)
gallery = pd.DataFrame(gallery_data.get("messages", []))

mean_ibi = float(summary["ibi_score"].mean())
best = summary.loc[summary["ibi_score"].idxmax()]
worst = summary.loc[summary["ibi_score"].idxmin()]
holdout = validation.get("holdout", {})

st.markdown(
    f"""
    <div class="hero">
      <div class="hero-left">
        <div class="eyebrow">A fan-built study · made with too many xqcLLLLL · Unofficial</div>
        <div class="hero-title">WHEN CHAT<br/><em>REMEMBERS</em><br/>xQc.</div>
        <div class="hero-copy">
          A fan-built study of the second Jean Paul feels real to chat — and the moment everybody remembers the guy behind him.
          No verdict. No mind-reading. Just 754,367 messages, two voices, and one question I could not stop asking.
        </div>
        <div class="pill-row">
          <span class="pill">{len(summary)} NoPixel captures</span>
          <span class="pill">{int(summary['message_count'].sum()):,} messages analyzed</span>
          <span class="pill">200 development labels</span>
          <span class="pill">100 independent holdout labels</span>
          <span class="pill">Behavioral proxy, not a mind-reading score</span>
        </div>
      </div>
      <div class="hero-right">
        <div class="signal-label">Live fragments from the chat</div>
        <div class="duo">
          <div class="name-jp">JEAN PAUL</div>
          <div class="duo-arrow">↔</div>
          <div class="name-xqc">xQc</div>
        </div>
        <div class="hero-chat">
          <div class="hero-chat-line"><span class="hero-chat-tag">character</span>“JP is back.”</div>
          <div class="hero-chat-line red"><span class="hero-chat-tag">streamer</span>“good xqc.”</div>
          <div class="hero-chat-line"><span class="hero-chat-tag">both</span>“xQc is still grinding the burger joint shift as Jean Paul.”</div>
        </div>
        <div class="hero-micro">Two names. One voice. A boundary that moves.</div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

k1, k2, k3, k4 = st.columns(4)
with k1:
    metric_card("Mean captured-segment IBI", f"{mean_ibi:.3f}", "Higher means more explicit streamer-name reference", "#6aa7ff")
with k2:
    metric_card("NoPixel chat analyzed", f"{int(summary['message_count'].sum()):,}", f"{summary['duration_hours'].sum():.1f} captured hours", "#38bdf8")
with k3:
    metric_card("Holdout precision", f"{holdout.get('unweighted_precision', 0):.1%}", "100 fresh messages, unweighted", "#34d399")
with k4:
    metric_card("Holdout recall", f"{holdout.get('unweighted_recall', 0):.1%}", "Residual gaps are playful name variants", "#fb7185")

overview_tab, explorer_tab, gta_tab, validation_tab = st.tabs(
    ["01 · Overview", "02 · Stream Explorer", "03 · GTA6 Attention", "04 · Validation & Method"]
)

with overview_tab:
    st.markdown('<div class="section-kicker">A very human signal</div><div class="section-title">The room starts to remember xQc</div><div class="section-copy">Every point is one night of NoPixel, caught between Jean Paul and the person behind the keyboard. The blue ribbon is temporal uncertainty, not extra confidence in a web page.</div>', unsafe_allow_html=True)

    chart = go.Figure()
    chart.add_trace(go.Scatter(
        x=summary["stream_date"], y=summary["ci_high"], mode="lines",
        line={"width": 0}, hoverinfo="skip", showlegend=False,
    ))
    chart.add_trace(go.Scatter(
        x=summary["stream_date"], y=summary["ci_low"], mode="lines",
        line={"width": 0}, fill="tonexty", fillcolor="rgba(106,167,255,.13)",
        hoverinfo="skip", name="95% block-bootstrap interval",
    ))
    chart.add_trace(
        go.Scatter(
            x=summary["stream_date"],
            y=summary["ibi_score"],
            mode="lines+markers",
            line={"color": "#6aa7ff", "width": 3},
            marker={"size": 9, "color": "#f3ede2", "line": {"color": "#3a6ca6", "width": 2}},
            customdata=list(zip(summary["event_label"], summary["character_mentions"], summary["streamer_mentions"], summary["valid_mentions"], summary["ci_low"], summary["ci_high"])),
            hovertemplate=(
                "<b>%{x|%b %d, %Y}</b><br>"
                "IBI %{y:.3f}<br>"
                "%{customdata[0]}<br>"
                "Character %{customdata[1]:,} · Streamer %{customdata[2]:,}<br>"
                "Valid mentions %{customdata[3]:,}<br>"
                "95% block-bootstrap CI %{customdata[4]:.3f}–%{customdata[5]:.3f}<extra></extra>"
            ),
            name="Captured-segment IBI",
        )
    )
    chart.add_hline(y=mean_ibi, line_dash="dot", line_color="#64748b", annotation_text=f"Mean {mean_ibi:.3f}", annotation_position="top left")
    highlighted = summary[summary["event_type"].isin(["ooc", "controversy", "special", "launch", "pre-gta6"])]
    if not highlighted.empty:
        chart.add_trace(
            go.Scatter(
                x=highlighted["stream_date"],
                y=highlighted["ibi_score"],
                mode="markers",
                marker={
                    "size": 14,
                    "symbol": "diamond",
                    "color": [EVENT_COLORS.get(value, "#94a3b8") for value in highlighted["event_type"]],
                    "line": {"color": "#ffffff", "width": 1},
                },
                text=highlighted["event_label"],
                hovertemplate="<b>%{text}</b><br>IBI %{y:.3f}<extra></extra>",
                name="Documented event",
            )
        )
    chart.update_layout(
        template="plotly_dark",
        height=475,
        margin={"l": 18, "r": 18, "t": 36, "b": 26},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(8,12,22,.55)",
        yaxis={"range": [0.25, 0.95], "title": "IBI", "gridcolor": "rgba(148,163,184,.11)"},
        xaxis={"title": "", "gridcolor": "rgba(148,163,184,.05)"},
        legend={"orientation": "h", "y": 1.08, "x": 0},
        hoverlabel={"bgcolor": "#111827", "bordercolor": "#6aa7ff"},
    )
    st.plotly_chart(chart, width="stretch", config={"displayModeBar": False})

    a, b, c = st.columns(3)
    with a:
        insight_card("Most streamer-facing capture", f"{best['ibi_score']:.3f}", f"{best['stream_date']:%b %d, %Y} · {best['event_label']}", "#fb7185")
    with b:
        insight_card("Most character-facing capture", f"{worst['ibi_score']:.3f}", f"{worst['stream_date']:%b %d, %Y} · {worst['event_label']}", "#60a5fa")
    with c:
        routine = summary[summary["event_type"].eq("routine")]
        insight_card("Routine stream mean", f"{routine['ibi_score'].mean():.3f}", f"{len(routine)} routine-labelled captures; events remain descriptive, not causal.", "#34d399")

    st.markdown('<div class="soft-rule"></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-kicker">Reading the index</div><div class="section-title">A ratio with a visible meaning</div>', unsafe_allow_html=True)
    st.latex(r"IBI = \frac{\text{messages naming xQc}}{\text{messages naming Jean Paul, Pierre or JP} + \text{messages naming xQc}}")
    st.caption("Messages containing both identities are reported separately and excluded from the denominator. Automated notices and URL-only names are filtered before matching.")

with explorer_tab:
    st.markdown('<div class="section-kicker">One night, up close</div><div class="section-title">Step inside a single stream</div><div class="section-copy">Compare the whole capture with one median-density window, then read the anonymized messages behind the score. This is where the numbers start to sound like a room.</div>', unsafe_allow_html=True)
    event_lookup = dict(zip(summary["stream_date"].dt.date, summary["event_label"]))
    selected_date = st.selectbox(
        "Choose a captured date",
        options=summary["stream_date"].dt.date.tolist(),
        format_func=lambda value: f"{value:%b %d, %Y} · {event_lookup.get(value, 'Observed stream')}",
    )
    row = summary.loc[summary["stream_date"].dt.date.eq(selected_date)].iloc[0]
    ecolor = EVENT_COLORS.get(row["event_type"], "#94a3b8")
    st.markdown(f'<div class="event-chip" style="--accent:{ecolor}">◆ {safe(row["event_label"])}</div>', unsafe_allow_html=True)

    d1, d2, d3, d4 = st.columns(4)
    with d1:
        metric_card("Captured-segment IBI", f"{row['ibi_score']:.3f}", f"{row['duration_hours']:.1f} captured hours", "#6aa7ff")
    with d2:
        window_text = f"{row['window_ibi_score']:.3f}" if pd.notna(row.get("window_ibi_score")) else "n.a."
        metric_card("30-minute window IBI", window_text, f"{int(row['window_valid_mentions']):,} valid mentions", "#38bdf8")
    with d3:
        metric_card("Character mentions", f"{int(row['character_mentions']):,}", "Explicit roleplay identity", "#60a5fa")
    with d4:
        metric_card("Streamer mentions", f"{int(row['streamer_mentions']):,}", "Explicit real-streamer identity", "#fb7185")

    left, right = st.columns([1.05, .95])
    with left:
        role_share = 1 - float(row["ibi_score"])
        st.markdown(
            f"""
            <div class="panel-title">Identity balance in the captured segment</div>
            <div class="identity-row"><span>Character-facing · {role_share:.1%}</span><span>Streamer-facing · {row['ibi_score']:.1%}</span></div>
            <div class="identity-bar"><div class="identity-role" style="width:{role_share*100:.2f}%"></div><div class="identity-streamer" style="width:{row['ibi_score']*100:.2f}%"></div></div>
            """,
            unsafe_allow_html=True,
        )
        compare = pd.DataFrame({
            "View": ["Captured segment", "30-minute window"],
            "IBI": [row["ibi_score"], row.get("window_ibi_score")],
        }).dropna()
        bar = px.bar(compare, x="View", y="IBI", text="IBI", color="View", color_discrete_sequence=["#6aa7ff", "#38bdf8"])
        bar.update_traces(texttemplate="%{text:.3f}", textposition="outside")
        bar.update_layout(template="plotly_dark", height=290, showlegend=False, yaxis_range=[0, 1], paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(8,12,22,.55)", margin={"l": 10, "r": 10, "t": 20, "b": 15})
        st.plotly_chart(bar, width="stretch", config={"displayModeBar": False})
    with right:
        counts = pd.DataFrame({"Identity": ["Character", "Streamer", "Both"], "Messages": [row["character_mentions"], row["streamer_mentions"], row["both_mentions"]]})
        count_fig = px.bar(counts, x="Identity", y="Messages", color="Identity", text="Messages", color_discrete_map={"Character": "#60a5fa", "Streamer": "#fb7185", "Both": "#c084fc"})
        count_fig.update_traces(textposition="outside")
        count_fig.update_layout(template="plotly_dark", height=290, showlegend=False, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(8,12,22,.55)", margin={"l": 10, "r": 10, "t": 45, "b": 15}, title="What viewers explicitly named")
        st.plotly_chart(count_fig, width="stretch", config={"displayModeBar": False})

    day_series = series[series["stream_date"].dt.date.eq(selected_date)].copy()
    if not day_series.empty:
        st.markdown('<div class="soft-rule"></div><div class="section-kicker">Five-minute pulse</div><div class="section-title">How the room moved inside one capture</div><div class="section-copy">Raw five-minute mention counts. Blue belongs to Jean Paul / Pierre / JP; red belongs to xQc. The shaded band marks the median-density review window.</div>', unsafe_allow_html=True)
        day_series["bin_start_utc"] = pd.to_datetime(day_series["bin_start_utc"], utc=True)
        window_start = pd.to_datetime(row["window_start"], utc=True)
        window_end = pd.to_datetime(row["window_end"], utc=True)
        pulse = go.Figure()
        pulse.add_trace(go.Scatter(
            x=day_series["bin_start_utc"], y=day_series["character_mentions"],
            mode="lines", name="Jean Paul / Pierre / JP", line={"color": "#6aa7ff", "width": 2.5},
            fill="tozeroy", fillcolor="rgba(106,167,255,.10)",
            hovertemplate="%{x|%H:%M UTC}<br>Character messages %{y}<extra></extra>",
        ))
        pulse.add_trace(go.Scatter(
            x=day_series["bin_start_utc"], y=day_series["streamer_mentions"],
            mode="lines", name="xQc", line={"color": "#ff8178", "width": 2.5},
            fill="tozeroy", fillcolor="rgba(255,129,120,.08)",
            hovertemplate="%{x|%H:%M UTC}<br>Streamer messages %{y}<extra></extra>",
        ))
        pulse.add_vrect(
            x0=window_start, x1=window_end, fillcolor="rgba(243,237,226,.07)", line_width=0,
            annotation_text="30-min review window", annotation_position="top left",
            annotation_font_color="#d6d0c5",
        )
        pulse.update_layout(
            template="plotly_dark", height=390, margin={"l": 18, "r": 18, "t": 30, "b": 28},
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(10,11,15,.70)",
            yaxis={"title": "messages per five minutes", "rangemode": "tozero", "gridcolor": "rgba(148,163,184,.10)"},
            xaxis={"title": "captured time (UTC)", "gridcolor": "rgba(148,163,184,.05)"},
            legend={"orientation": "h", "y": 1.10, "x": 0}, hoverlabel={"bgcolor": "#111216", "bordercolor": "#6aa7ff"},
        )
        st.plotly_chart(pulse, width="stretch", config={"displayModeBar": False})
    if not gallery.empty:
        day_messages = gallery[(gallery["stream_date"] == selected_date.isoformat()) & (gallery["content_type"] == "nopixel")]
        if not day_messages.empty:
            st.markdown('<div class="soft-rule"></div><div class="section-kicker">Chat autopsy</div><div class="section-title">Messages behind the line</div><div class="section-copy">Anonymized examples from the median-density window. Labels shown here are the v2 detector view, not hand-verified answers.</div>', unsafe_allow_html=True)
            cols = st.columns(2)
            ordered_tags = ["character", "streamer", "both", "neutral"]
            ordered = pd.concat([day_messages[day_messages["tag"].eq(tag)] for tag in ordered_tags], ignore_index=True).drop_duplicates(subset=["text"]).head(8)
            for index, (_, item) in enumerate(ordered.iterrows()):
                with cols[index % 2]:
                    chat_card(item.to_dict())

    if "vod_id" in row and pd.notna(row["vod_id"]):
        st.markdown(f"[Open the source VOD on Twitch ↗](https://www.twitch.tv/videos/{int(row['vod_id'])})")

with gta_tab:
    st.markdown('<div class="section-kicker">When the city changes</div><div class="section-title">From Jean Paul to GTA6</div><div class="section-copy">GTA6 is single-player, so it is not treated as another roleplay persona or folded into IBI. This view shows how explicit attention shifts between the streamer, the game title, and the new protagonists.</div>', unsafe_allow_html=True)
    g1, g2 = st.columns([1.25, .75])
    with g1:
        melted = gta6.melt(
            id_vars=["stream_date"],
            value_vars=["streamer_per_1000", "protagonist_per_1000", "gta6_title_per_1000"],
            var_name="signal",
            value_name="mentions_per_1000",
        )
        melted["stream_date_label"] = melted["stream_date"].dt.strftime("%b %d")
        label_map = {
            "streamer_per_1000": "xQc",
            "protagonist_per_1000": "Jason / Lucia",
            "gta6_title_per_1000": "GTA6 title",
        }
        melted["signal"] = melted["signal"].map(label_map)
        gchart = px.bar(melted, x="stream_date_label", y="mentions_per_1000", color="signal", barmode="group", text_auto=".2f", color_discrete_sequence=["#fb7185", "#34d399", "#fbbf24"], title="Explicit mentions per 1,000 messages")
        gchart.update_layout(template="plotly_dark", height=420, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(8,12,22,.55)", legend_title="", margin={"l": 12, "r": 12, "t": 45, "b": 18})
        st.plotly_chart(gchart, width="stretch", config={"displayModeBar": False})
    with g2:
        for _, g_row in gta6.iterrows():
            insight_card(
                f"{g_row['stream_date']:%b %d, %Y}",
                f"{g_row['protagonist_per_1000']:.2f} protagonist / 1k",
                f"Streamer {g_row['streamer_per_1000']:.2f} · title {g_row['gta6_title_per_1000']:.2f} · {int(g_row['message_count']):,} messages",
                "#34d399" if g_row.name == gta6.index[0] else "#fbbf24",
            )
            st.write("")
    st.info("Observed shift: protagonist attention rises from 6.55 to 10.62 mentions per 1,000 messages, while streamer attention falls from 6.71 to 3.45. This is a two-capture descriptive comparison, not a causal estimate.")
    gta_messages = gallery[gallery["content_type"].eq("gta6")] if not gallery.empty else pd.DataFrame()
    if not gta_messages.empty:
        st.markdown('<div class="section-kicker">Anonymized chat evidence</div><div class="section-title">How GTA6 chat sounds</div>', unsafe_allow_html=True)
        focus = gta_messages[gta_messages["tag"].isin(["protagonist", "title", "neutral"])].drop_duplicates(subset=["text"]).head(6)
        cols = st.columns(2)
        for index, (_, item) in enumerate(focus.iterrows()):
            with cols[index % 2]:
                chat_card(item.to_dict())

with validation_tab:
    st.markdown('<div class="section-kicker">Love is not an excuse to skip the checking</div><div class="section-title">Built with affection. Tested without mercy.</div><div class="section-copy">The 200-message development set found systematic URL and automated-message errors. The Regex was revised, then frozen and tested against 100 new messages with zero overlap.</div>', unsafe_allow_html=True)
    dev = validation.get("development", {})
    v1, v2, v3, v4 = st.columns(4)
    with v1:
        metric_card("Development set", "200", "Used to discover errors and revise Regex", "#6aa7ff")
    with v2:
        metric_card("Holdout precision", f"{holdout.get('unweighted_precision', 0):.1%}", "Binary identity detection", "#34d399")
    with v3:
        metric_card("Holdout recall", f"{holdout.get('unweighted_recall', 0):.1%}", "Binary identity detection", "#38bdf8")
    with v4:
        metric_card("Weighted holdout recall", f"{holdout.get('weighted_recall', 0):.1%}", "Conservative estimate; only 12 resolved hard negatives", "#fb7185")

    validation_rows = pd.DataFrame([
        {"Dataset": "Development · weighted", "Precision": dev.get("weighted_precision"), "Recall": dev.get("weighted_recall"), "F1": dev.get("weighted_f1")},
        {"Dataset": "Holdout · unweighted", "Precision": holdout.get("unweighted_precision"), "Recall": holdout.get("unweighted_recall"), "F1": holdout.get("unweighted_f1")},
        {"Dataset": "Holdout · weighted", "Precision": holdout.get("weighted_precision"), "Recall": holdout.get("weighted_recall"), "F1": holdout.get("weighted_f1")},
    ])
    vchart = px.bar(validation_rows.melt(id_vars="Dataset", var_name="Metric", value_name="Score"), x="Dataset", y="Score", color="Metric", barmode="group", text_auto=".1%", color_discrete_sequence=["#60a5fa", "#34d399", "#fbbf24"])
    vchart.update_layout(template="plotly_dark", height=390, yaxis_range=[0, 1], paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(8,12,22,.55)", legend_title="", margin={"l": 15, "r": 15, "t": 20, "b": 25})
    st.plotly_chart(vchart, width="stretch", config={"displayModeBar": False})

    st.markdown('<div class="soft-rule"></div><div class="section-kicker">Sensitivity checks</div><div class="section-title">Which choices actually move the answer?</div>', unsafe_allow_html=True)
    variant_names = {
        "both_as_character": "Count both names toward character",
        "both_as_streamer": "Count both names toward xQc",
        "core_names_only": "Drop JP / Pierre / Felix aliases",
    }
    sensitivity_rows = pd.DataFrame([
        {
            "Definition test": variant_names.get(name, name),
            "Rank correlation": details.get("spearman_rank_correlation"),
            "Largest rank move": details.get("max_rank_shift"),
            "Largest IBI change": details.get("max_abs_ibi_difference"),
        }
        for name, details in sensitivity.get("variants", {}).items()
    ])
    st.dataframe(sensitivity_rows, width="stretch", hide_index=True)
    st.info("Treating dual-name messages as character- or streamer-leaning barely changes the ordering. Dropping common aliases such as JP changes the level and ordering much more, so IBI should always be read under its fixed name lexicon.")
    st.markdown('<div class="section-kicker">Remaining limits</div><div class="section-title">What the index still cannot see</div>', unsafe_allow_html=True)
    for residual in validation.get("residual_errors", []):
        st.warning(residual)
    st.info("IBI measures explicit audience naming behavior. It does not read intention, prove immersion, or establish causality for an event. Captured segments are selected observations, not a probability sample of all September–November streams.")
    c1, c2 = st.columns(2)
    c1.download_button("Download NoPixel summary CSV", SUMMARY_PATH.read_bytes(), file_name="daily_ibi_summary.csv", mime="text/csv", width="stretch")
    c2.download_button("Download GTA6 attention CSV", GTA6_PATH.read_bytes(), file_name="gta6_attention_summary.csv", mime="text/csv", width="stretch")

st.markdown(
    """
    <div class="soft-rule"></div>
    <div style="display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap;color:#64748b;font-size:.78rem;">
      <span>Made with care, curiosity, and one very long xqcLLLLL · NoPixel captures are the only inputs to IBI · Raw chat and usernames are not redistributed.</span>
      <span>IBI is a naming-behavior proxy, not a direct measure of immersion.</span>
    </div>
    """,
    unsafe_allow_html=True,
)
