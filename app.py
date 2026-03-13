"""Storyteq Application Support Operations Dashboard.

Streamlit application with four tabs:
  1. Ticket Analytics  -- Jira-style ticket tracking and metrics
  2. Application Health -- Uptime, response times, error rates
  3. SQL Query Runner   -- Interactive SQL against the SQLite database
  4. KB Articles        -- Knowledge base article tracking and stats

Requires: support_ops.db (run data_generator.py first)
"""

import sqlite3
import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "support_ops.db")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

@st.cache_resource
def get_connection():
    """Return a shared SQLite connection (read-only for safety)."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def query_df(sql: str, params: tuple = ()) -> pd.DataFrame:
    """Run a SQL query and return a DataFrame."""
    conn = get_connection()
    return pd.read_sql_query(sql, conn, params=params)


# ---------------------------------------------------------------------------
# Page Config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Storyteq App Support Ops",
    page_icon="\U0001f4ca",
    layout="wide",
)

st.title("Storyteq Application Support Operations Dashboard")
st.caption("Demonstrating SQL proficiency, ticket analytics, application health monitoring, and KB management")

tab1, tab2, tab3, tab4 = st.tabs([
    "Ticket Analytics",
    "Application Health",
    "SQL Query Runner",
    "KB Articles",
])


# ===================================================================
# TAB 1 -- TICKET ANALYTICS
# ===================================================================
with tab1:
    st.header("Support Ticket Analytics")

    # -- Filters --
    col_f1, col_f2, col_f3 = st.columns(3)
    priorities = query_df("SELECT DISTINCT priority FROM tickets ORDER BY priority")["priority"].tolist()
    statuses = query_df("SELECT DISTINCT status FROM tickets ORDER BY status")["status"].tolist()
    assignees = query_df("SELECT DISTINCT assignee FROM tickets ORDER BY assignee")["assignee"].tolist()

    with col_f1:
        sel_priority = st.multiselect("Priority", priorities, default=priorities)
    with col_f2:
        sel_status = st.multiselect("Status", statuses, default=statuses)
    with col_f3:
        sel_assignee = st.multiselect("Assignee", assignees, default=assignees)

    # Build WHERE clause dynamically
    where_parts = []
    params = []
    if sel_priority:
        where_parts.append(f"priority IN ({','.join('?' * len(sel_priority))})")
        params.extend(sel_priority)
    if sel_status:
        where_parts.append(f"status IN ({','.join('?' * len(sel_status))})")
        params.extend(sel_status)
    if sel_assignee:
        where_parts.append(f"assignee IN ({','.join('?' * len(sel_assignee))})")
        params.extend(sel_assignee)
    where_clause = " AND ".join(where_parts) if where_parts else "1=1"

    # -- KPI cards --
    kpi_sql = f"""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN status = 'Open' THEN 1 ELSE 0 END) AS open_count,
            ROUND(AVG(resolution_hours), 1) AS avg_resolution,
            ROUND(100.0 * SUM(CASE WHEN sla_met = 1 THEN 1 ELSE 0 END)
                / NULLIF(SUM(CASE WHEN sla_met IS NOT NULL THEN 1 ELSE 0 END), 0), 1) AS sla_pct
        FROM tickets WHERE {where_clause}
    """
    kpis = query_df(kpi_sql, tuple(params))

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Tickets", int(kpis["total"].iloc[0]))
    k2.metric("Open Tickets", int(kpis["open_count"].iloc[0]))
    k3.metric("Avg Resolution (hrs)", kpis["avg_resolution"].iloc[0] or "N/A")
    k4.metric("SLA Compliance", f"{kpis['sla_pct'].iloc[0] or 0:.1f}%")

    # -- Charts row 1 --
    c1, c2 = st.columns(2)

    with c1:
        st.subheader("Tickets by Priority")
        pri_df = query_df(
            f"SELECT priority, COUNT(*) AS count FROM tickets WHERE {where_clause} GROUP BY priority ORDER BY priority",
            tuple(params),
        )
        fig = px.bar(pri_df, x="priority", y="count", color="priority",
                     color_discrete_sequence=["#d32f2f", "#f57c00", "#1976d2", "#388e3c"])
        fig.update_layout(showlegend=False, height=320, margin=dict(t=10, b=10))
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.subheader("Tickets by Status")
        stat_df = query_df(
            f"SELECT status, COUNT(*) AS count FROM tickets WHERE {where_clause} GROUP BY status",
            tuple(params),
        )
        fig2 = px.pie(stat_df, names="status", values="count", hole=0.4,
                      color_discrete_sequence=px.colors.qualitative.Set2)
        fig2.update_layout(height=320, margin=dict(t=10, b=10))
        st.plotly_chart(fig2, use_container_width=True)

    # -- Charts row 2 --
    c3, c4 = st.columns(2)

    with c3:
        st.subheader("Daily Ticket Volume (Last 30 Days)")
        vol_df = query_df(
            f"""SELECT DATE(created_at) AS day, COUNT(*) AS count
                FROM tickets WHERE {where_clause}
                GROUP BY DATE(created_at) ORDER BY day""",
            tuple(params),
        )
        if not vol_df.empty:
            vol_df["day"] = pd.to_datetime(vol_df["day"])
            last_30 = vol_df[vol_df["day"] >= vol_df["day"].max() - pd.Timedelta(days=30)]
            fig3 = px.line(last_30, x="day", y="count", markers=True)
            fig3.update_layout(height=300, margin=dict(t=10, b=10))
            st.plotly_chart(fig3, use_container_width=True)

    with c4:
        st.subheader("Avg Resolution by Category")
        cat_df = query_df(
            f"""SELECT category, ROUND(AVG(resolution_hours), 1) AS avg_hours
                FROM tickets WHERE {where_clause} AND resolution_hours IS NOT NULL
                GROUP BY category ORDER BY avg_hours DESC""",
            tuple(params),
        )
        if not cat_df.empty:
            fig4 = px.bar(cat_df, x="avg_hours", y="category", orientation="h",
                          color="avg_hours", color_continuous_scale="RdYlGn_r")
            fig4.update_layout(height=300, margin=dict(t=10, b=10, l=10), yaxis_title="")
            st.plotly_chart(fig4, use_container_width=True)

    # -- Recent tickets table --
    st.subheader("Recent Tickets")
    recent = query_df(
        f"""SELECT ticket_key, summary, priority, status, category, assignee,
                   created_at, resolution_hours, sla_met
            FROM tickets WHERE {where_clause}
            ORDER BY created_at DESC LIMIT 20""",
        tuple(params),
    )
    st.dataframe(recent, use_container_width=True, hide_index=True)


# ===================================================================
# TAB 2 -- APPLICATION HEALTH
# ===================================================================
with tab2:
    st.header("Application Health Monitor")

    services = query_df("SELECT DISTINCT service_name FROM app_health ORDER BY service_name")["service_name"].tolist()
    sel_service = st.selectbox("Select Service", services)

    svc_df = query_df(
        "SELECT * FROM app_health WHERE service_name = ? ORDER BY timestamp DESC LIMIT 720",
        (sel_service,),
    )
    if not svc_df.empty:
        svc_df["timestamp"] = pd.to_datetime(svc_df["timestamp"])

        # KPIs
        h1, h2, h3, h4 = st.columns(4)
        h1.metric("Avg Response (ms)", f"{svc_df['response_time_ms'].mean():.0f}")
        h2.metric("Avg Uptime (%)", f"{svc_df['uptime_pct'].mean():.2f}")
        h3.metric("Total Errors (30d)", int(svc_df["error_count"].sum()))
        h4.metric("Avg CPU (%)", f"{svc_df['cpu_usage'].mean():.1f}")

        # Response time chart
        st.subheader("Response Time Trend")
        fig_rt = px.line(svc_df.sort_values("timestamp"), x="timestamp", y="response_time_ms",
                         title="", labels={"response_time_ms": "Response Time (ms)"})
        fig_rt.update_layout(height=300, margin=dict(t=10, b=10))
        st.plotly_chart(fig_rt, use_container_width=True)

        # Error count & uptime
        ec1, ec2 = st.columns(2)
        with ec1:
            st.subheader("Error Count Over Time")
            err_daily = svc_df.set_index("timestamp").resample("D")["error_count"].sum().reset_index()
            fig_err = px.bar(err_daily, x="timestamp", y="error_count",
                             color_discrete_sequence=["#d32f2f"])
            fig_err.update_layout(height=280, margin=dict(t=10, b=10))
            st.plotly_chart(fig_err, use_container_width=True)

        with ec2:
            st.subheader("Uptime Percentage Over Time")
            up_daily = svc_df.set_index("timestamp").resample("D")["uptime_pct"].mean().reset_index()
            fig_up = px.area(up_daily, x="timestamp", y="uptime_pct",
                             color_discrete_sequence=["#388e3c"])
            fig_up.update_layout(height=280, margin=dict(t=10, b=10), yaxis_range=[90, 100])
            st.plotly_chart(fig_up, use_container_width=True)

        # Resource usage
        st.subheader("Resource Usage")
        res1, res2 = st.columns(2)
        with res1:
            fig_cpu = px.line(svc_df.sort_values("timestamp"), x="timestamp", y="cpu_usage",
                              labels={"cpu_usage": "CPU %"}, color_discrete_sequence=["#1976d2"])
            fig_cpu.update_layout(height=250, margin=dict(t=10, b=10))
            st.plotly_chart(fig_cpu, use_container_width=True)
        with res2:
            fig_mem = px.line(svc_df.sort_values("timestamp"), x="timestamp", y="memory_usage",
                              labels={"memory_usage": "Memory %"}, color_discrete_sequence=["#7b1fa2"])
            fig_mem.update_layout(height=250, margin=dict(t=10, b=10))
            st.plotly_chart(fig_mem, use_container_width=True)

    # All services overview
    st.subheader("All Services -- Latest Health Check")
    overview = query_df("""
        SELECT service_name,
               ROUND(AVG(response_time_ms), 0) AS avg_response_ms,
               ROUND(AVG(uptime_pct), 2) AS avg_uptime,
               SUM(error_count) AS total_errors,
               ROUND(AVG(cpu_usage), 1) AS avg_cpu,
               ROUND(AVG(memory_usage), 1) AS avg_memory
        FROM app_health
        GROUP BY service_name
        ORDER BY avg_uptime ASC
    """)
    st.dataframe(overview, use_container_width=True, hide_index=True)


# ===================================================================
# TAB 3 -- SQL QUERY RUNNER
# ===================================================================
with tab3:
    st.header("SQL Query Runner")
    st.info("Run SQL queries against the support operations database. "
            "SELECT queries only -- the database is read-only in this interface.")

    # Pre-built templates
    templates = {
        "-- Select a template --": "",
        "Top 10 longest resolution times": (
            "SELECT ticket_key, summary, priority, category, resolution_hours\n"
            "FROM tickets\n"
            "WHERE resolution_hours IS NOT NULL\n"
            "ORDER BY resolution_hours DESC\n"
            "LIMIT 10;"
        ),
        "SLA compliance by priority": (
            "SELECT priority,\n"
            "       COUNT(*) AS total,\n"
            "       SUM(CASE WHEN sla_met = 1 THEN 1 ELSE 0 END) AS met,\n"
            "       ROUND(100.0 * SUM(CASE WHEN sla_met = 1 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct\n"
            "FROM tickets\n"
            "WHERE sla_met IS NOT NULL\n"
            "GROUP BY priority\n"
            "ORDER BY priority;"
        ),
        "Daily ticket volume trend": (
            "SELECT DATE(created_at) AS day, COUNT(*) AS ticket_count\n"
            "FROM tickets\n"
            "GROUP BY DATE(created_at)\n"
            "ORDER BY day DESC\n"
            "LIMIT 30;"
        ),
        "Category breakdown with avg resolution": (
            "SELECT category,\n"
            "       COUNT(*) AS total,\n"
            "       ROUND(AVG(resolution_hours), 1) AS avg_hours,\n"
            "       SUM(CASE WHEN sla_met = 0 THEN 1 ELSE 0 END) AS sla_breaches\n"
            "FROM tickets\n"
            "WHERE resolution_hours IS NOT NULL\n"
            "GROUP BY category\n"
            "ORDER BY total DESC;"
        ),
        "Service uptime summary": (
            "SELECT service_name,\n"
            "       ROUND(AVG(uptime_pct), 2) AS avg_uptime,\n"
            "       ROUND(AVG(response_time_ms), 0) AS avg_response_ms,\n"
            "       SUM(error_count) AS total_errors\n"
            "FROM app_health\n"
            "GROUP BY service_name\n"
            "ORDER BY avg_uptime ASC;"
        ),
        "Most referenced KB articles": (
            "SELECT title, category, view_count, helpful_votes, linked_tickets\n"
            "FROM kb_articles\n"
            "ORDER BY linked_tickets DESC\n"
            "LIMIT 10;"
        ),
    }

    selected_template = st.selectbox("Query Templates", list(templates.keys()))
    default_query = templates[selected_template] or "SELECT * FROM tickets LIMIT 10;"

    user_query = st.text_area("SQL Query", value=default_query, height=180)

    if st.button("Run Query", type="primary"):
        try:
            trimmed = user_query.strip().rstrip(";").strip()
            upper = trimmed.upper()
            if not upper.startswith("SELECT") and not upper.startswith("WITH"):
                st.error("Only SELECT queries are allowed.")
            else:
                result = query_df(user_query)
                st.success(f"Query returned {len(result)} row(s)")
                st.dataframe(result, use_container_width=True, hide_index=True)
        except Exception as e:
            st.error(f"Query error: {e}")

    # Schema reference
    with st.expander("Database Schema Reference"):
        st.markdown("""
**tickets** -- Support ticket records
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| ticket_key | TEXT | Jira-style key (STORY-xxxx) |
| summary | TEXT | Ticket summary |
| priority | TEXT | P1-Critical to P4-Low |
| status | TEXT | Open / In Progress / Resolved / Closed |
| category | TEXT | Issue category |
| assignee | TEXT | Assigned analyst |
| created_at | DATETIME | Creation timestamp |
| resolved_at | DATETIME | Resolution timestamp |
| resolution_hours | REAL | Hours to resolve |
| sla_met | BOOLEAN | SLA target met |

**app_health** -- Application health checks
| Column | Type |
|--------|------|
| service_name | TEXT |
| timestamp | DATETIME |
| response_time_ms | REAL |
| status_code | INTEGER |
| uptime_pct | REAL |
| error_count | INTEGER |
| cpu_usage | REAL |
| memory_usage | REAL |

**kb_articles** -- Knowledge base articles
| Column | Type |
|--------|------|
| title | TEXT |
| category | TEXT |
| author | TEXT |
| created_at | DATETIME |
| last_updated | DATETIME |
| view_count | INTEGER |
| helpful_votes | INTEGER |
| linked_tickets | INTEGER |
        """)


# ===================================================================
# TAB 4 -- KB ARTICLES
# ===================================================================
with tab4:
    st.header("Knowledge Base Articles")

    kb_df = query_df("SELECT * FROM kb_articles ORDER BY view_count DESC")

    # KPIs
    kb1, kb2, kb3, kb4 = st.columns(4)
    kb1.metric("Total Articles", len(kb_df))
    kb2.metric("Total Views", int(kb_df["view_count"].sum()))
    kb3.metric("Avg Helpful Votes", f"{kb_df['helpful_votes'].mean():.0f}")
    kb4.metric("Total Linked Tickets", int(kb_df["linked_tickets"].sum()))

    # Charts
    kbc1, kbc2 = st.columns(2)

    with kbc1:
        st.subheader("Articles by Category")
        cat_counts = query_df(
            "SELECT category, COUNT(*) AS count FROM kb_articles GROUP BY category ORDER BY count DESC"
        )
        fig_kbc = px.bar(cat_counts, x="count", y="category", orientation="h",
                         color_discrete_sequence=["#1976d2"])
        fig_kbc.update_layout(height=300, margin=dict(t=10, b=10), yaxis_title="")
        st.plotly_chart(fig_kbc, use_container_width=True)

    with kbc2:
        st.subheader("Top 10 Most Viewed Articles")
        top_viewed = kb_df.head(10)
        fig_tv = px.bar(top_viewed, x="view_count", y="title", orientation="h",
                        color="helpful_votes", color_continuous_scale="Blues")
        fig_tv.update_layout(height=300, margin=dict(t=10, b=10), yaxis_title="")
        st.plotly_chart(fig_tv, use_container_width=True)

    # Most linked to tickets
    st.subheader("Articles Most Linked to Support Tickets")
    linked = query_df(
        "SELECT title, category, author, linked_tickets, view_count, helpful_votes "
        "FROM kb_articles ORDER BY linked_tickets DESC LIMIT 10"
    )
    st.dataframe(linked, use_container_width=True, hide_index=True)

    # Full article list
    st.subheader("All Knowledge Base Articles")
    st.dataframe(kb_df[["title", "category", "author", "created_at", "last_updated",
                         "view_count", "helpful_votes", "linked_tickets"]],
                 use_container_width=True, hide_index=True)


# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------
st.divider()
st.caption("Storyteq Application Support Operations Dashboard | Built with Streamlit, SQLite, Plotly")
