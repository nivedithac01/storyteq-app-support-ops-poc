"""Generate realistic sample data for the Storyteq Application Support Operations Dashboard.

Creates an SQLite database with three tables:
  - tickets: Jira-style support tickets with resolution metrics
  - app_health: Application health check records (response times, uptime, errors)
  - kb_articles: Knowledge base articles with view/vote counts

Usage:
    python data_generator.py
"""

import sqlite3
import random
import os
from datetime import datetime, timedelta
from faker import Faker

fake = Faker("en_GB")
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "support_ops.db")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
PRIORITIES = ["P1-Critical", "P2-High", "P3-Medium", "P4-Low"]
PRIORITY_WEIGHTS = [5, 15, 45, 35]

STATUSES = ["Open", "In Progress", "Resolved", "Closed"]
STATUS_WEIGHTS = [10, 15, 35, 40]

CATEGORIES = [
    "Application Bug",
    "Integration Failure",
    "Database Issue",
    "Authentication/SSO",
    "API Error",
    "Performance Degradation",
    "UI/UX Issue",
    "Configuration Change",
    "Change Request",
    "Data Discrepancy",
]

ASSIGNEES = [
    "Niveditha C.",
    "James H.",
    "Sarah M.",
    "Ravi K.",
    "Emily T.",
]

SERVICES = [
    "Storyteq Creative Automation",
    "Asset Management API",
    "Template Engine",
    "User Auth Service",
    "Campaign Manager",
    "Analytics Pipeline",
    "Media Transcoder",
    "Webhook Gateway",
]

KB_CATEGORIES = [
    "Application Troubleshooting",
    "Database Queries",
    "API Integration",
    "Monitoring & Alerting",
    "Deployment Procedures",
    "User Access Management",
    "Performance Tuning",
    "Change Management",
]

KB_TITLES = [
    "How to diagnose slow API response times",
    "SQL queries for identifying orphaned records",
    "Troubleshooting SSO authentication failures",
    "Restarting the Template Engine service safely",
    "Monitoring alert thresholds and escalation paths",
    "Database connection pool exhaustion resolution",
    "Handling webhook delivery failures",
    "Campaign Manager cache invalidation procedure",
    "Steps to validate a Change Request deployment",
    "Resolving media transcoding timeout errors",
    "User permission matrix and access levels",
    "Datadog dashboard setup for new services",
    "New Relic APM integration guide",
    "Postman collection for internal API testing",
    "Jira Service Management workflow configuration",
    "SQL query templates for monthly reporting",
    "Google Cloud project resource monitoring",
    "Confluence space organisation best practices",
    "Incident severity classification guide",
    "Post-incident review template and process",
    "Load balancer health check configuration",
    "Database index optimisation for ticket queries",
    "API rate limiting troubleshooting guide",
    "Automated deployment rollback procedures",
    "Cross-service dependency mapping",
    "Log aggregation and search in Datadog",
    "Setting up alerts for SLA breach risk",
    "Bulk user provisioning via API",
    "Network connectivity diagnostics checklist",
    "MarTech platform integration patterns",
]

TICKET_SUMMARIES = [
    "Creative Automation template rendering fails for large assets",
    "API returns 500 on batch asset upload",
    "Campaign Manager dashboard loading slowly",
    "SSO login redirect loop for new users",
    "Webhook delivery failure to client endpoint",
    "Database query timeout on reporting page",
    "Template Engine crashes with special characters",
    "Media transcoding stuck in queue",
    "Analytics Pipeline missing data for last 24h",
    "User unable to access shared campaign workspace",
    "Duplicate entries appearing in asset library",
    "API rate limit exceeded for integration partner",
    "Performance degradation during peak hours",
    "Configuration change needed for new client region",
    "Change Request: Update email template branding",
    "Data discrepancy between dashboard and raw export",
    "Mobile preview not rendering correctly",
    "Scheduled campaign not triggering at set time",
    "Permission error when approving creative assets",
    "Export to PDF generating blank pages",
]


# ---------------------------------------------------------------------------
# SLA targets (hours) by priority
# ---------------------------------------------------------------------------
SLA_TARGETS = {
    "P1-Critical": 4,
    "P2-High": 8,
    "P3-Medium": 24,
    "P4-Low": 72,
}


def create_tables(conn: sqlite3.Connection) -> None:
    """Create the three main tables."""
    conn.executescript("""
        DROP TABLE IF EXISTS tickets;
        DROP TABLE IF EXISTS app_health;
        DROP TABLE IF EXISTS kb_articles;

        CREATE TABLE tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_key TEXT NOT NULL UNIQUE,
            summary TEXT NOT NULL,
            priority TEXT NOT NULL,
            status TEXT NOT NULL,
            category TEXT NOT NULL,
            assignee TEXT NOT NULL,
            created_at DATETIME NOT NULL,
            resolved_at DATETIME,
            resolution_hours REAL,
            sla_met BOOLEAN
        );

        CREATE TABLE app_health (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            service_name TEXT NOT NULL,
            timestamp DATETIME NOT NULL,
            response_time_ms REAL NOT NULL,
            status_code INTEGER NOT NULL,
            uptime_pct REAL NOT NULL,
            error_count INTEGER NOT NULL DEFAULT 0,
            cpu_usage REAL,
            memory_usage REAL
        );

        CREATE TABLE kb_articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            author TEXT NOT NULL,
            created_at DATETIME NOT NULL,
            last_updated DATETIME NOT NULL,
            view_count INTEGER NOT NULL DEFAULT 0,
            helpful_votes INTEGER NOT NULL DEFAULT 0,
            linked_tickets INTEGER NOT NULL DEFAULT 0
        );
    """)


def generate_tickets(conn: sqlite3.Connection, count: int = 500) -> None:
    """Generate realistic support tickets over the past 6 months."""
    now = datetime.now()
    start = now - timedelta(days=180)
    rows = []

    for i in range(1, count + 1):
        ticket_key = f"STORY-{1000 + i}"
        summary = random.choice(TICKET_SUMMARIES)
        priority = random.choices(PRIORITIES, weights=PRIORITY_WEIGHTS, k=1)[0]
        status = random.choices(STATUSES, weights=STATUS_WEIGHTS, k=1)[0]
        category = random.choice(CATEGORIES)
        assignee = random.choice(ASSIGNEES)

        created_at = start + timedelta(
            seconds=random.randint(0, int((now - start).total_seconds()))
        )

        resolved_at = None
        resolution_hours = None
        sla_met = None

        if status in ("Resolved", "Closed"):
            sla_target = SLA_TARGETS[priority]
            # Most tickets resolve within SLA; some breach
            if random.random() < 0.85:
                resolution_hours = round(random.uniform(0.5, sla_target * 0.95), 2)
            else:
                resolution_hours = round(random.uniform(sla_target * 1.05, sla_target * 3), 2)
            resolved_at = created_at + timedelta(hours=resolution_hours)
            sla_met = resolution_hours <= sla_target

        rows.append((
            ticket_key, summary, priority, status, category, assignee,
            created_at.strftime("%Y-%m-%d %H:%M:%S"),
            resolved_at.strftime("%Y-%m-%d %H:%M:%S") if resolved_at else None,
            resolution_hours,
            sla_met,
        ))

    conn.executemany(
        "INSERT INTO tickets (ticket_key, summary, priority, status, category, "
        "assignee, created_at, resolved_at, resolution_hours, sla_met) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        rows,
    )


def generate_app_health(conn: sqlite3.Connection, days: int = 30) -> None:
    """Generate application health records — one check per service per hour."""
    now = datetime.now()
    start = now - timedelta(days=days)
    rows = []

    for service in SERVICES:
        # Each service has baseline characteristics
        base_response = random.uniform(50, 300)
        base_uptime = random.uniform(98.5, 99.99)
        ts = start

        while ts <= now:
            # Simulate occasional degradation
            is_degraded = random.random() < 0.03
            response_time = (
                round(base_response * random.uniform(3, 8), 1)
                if is_degraded
                else round(base_response * random.uniform(0.7, 1.5), 1)
            )
            status_code = 500 if is_degraded and random.random() < 0.5 else 200
            uptime = round(
                max(90.0, base_uptime - random.uniform(0, 8))
                if is_degraded
                else base_uptime - random.uniform(0, 0.5),
                2,
            )
            error_count = random.randint(5, 50) if is_degraded else random.randint(0, 3)
            cpu = round(random.uniform(20, 95 if is_degraded else 65), 1)
            memory = round(random.uniform(30, 92 if is_degraded else 70), 1)

            rows.append((
                service,
                ts.strftime("%Y-%m-%d %H:%M:%S"),
                response_time,
                status_code,
                uptime,
                error_count,
                cpu,
                memory,
            ))
            ts += timedelta(hours=1)

    conn.executemany(
        "INSERT INTO app_health (service_name, timestamp, response_time_ms, "
        "status_code, uptime_pct, error_count, cpu_usage, memory_usage) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        rows,
    )


def generate_kb_articles(conn: sqlite3.Connection) -> None:
    """Generate knowledge base articles."""
    now = datetime.now()
    rows = []

    for i, title in enumerate(KB_TITLES):
        category = KB_CATEGORIES[i % len(KB_CATEGORIES)]
        author = random.choice(ASSIGNEES)
        created_at = now - timedelta(days=random.randint(30, 365))
        last_updated = created_at + timedelta(days=random.randint(1, 60))
        if last_updated > now:
            last_updated = now
        view_count = random.randint(10, 500)
        helpful_votes = int(view_count * random.uniform(0.1, 0.6))
        linked_tickets = random.randint(0, 30)

        rows.append((
            title, category, author,
            created_at.strftime("%Y-%m-%d"),
            last_updated.strftime("%Y-%m-%d"),
            view_count, helpful_votes, linked_tickets,
        ))

    conn.executemany(
        "INSERT INTO kb_articles (title, category, author, created_at, "
        "last_updated, view_count, helpful_votes, linked_tickets) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        rows,
    )


def main() -> None:
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    try:
        create_tables(conn)
        generate_tickets(conn, count=500)
        generate_app_health(conn, days=30)
        generate_kb_articles(conn)
        conn.commit()
        print(f"Database created: {DB_PATH}")
        for table in ("tickets", "app_health", "kb_articles"):
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"  {table}: {count} rows")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
