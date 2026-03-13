# Storyteq Application Support Operations Dashboard

A Streamlit-based dashboard demonstrating application support operations for a MarTech environment. Built to showcase SQL proficiency, ticket analytics, application health monitoring, and knowledge base management -- key skills for an Application Support Analyst role.

## Features

### 1. Ticket Analytics
- Real-time ticket volume trends (daily, weekly, monthly)
- Priority and status distribution charts
- Average resolution time by category
- SLA compliance tracking
- Filter by date range, priority, status, and assignee

### 2. Application Health Monitor
- Service uptime percentage over configurable time windows
- Response time trends per application
- Error rate monitoring with threshold alerts
- Infrastructure status overview (CPU, memory, disk)

### 3. SQL Query Runner
- Interactive SQL query interface against the SQLite database
- Pre-built query templates for common support scenarios
- Query results displayed in tabular format with export capability
- Demonstrates proficiency in SQL and relational databases

### 4. Knowledge Base Articles
- Article listing with category, author, and view counts
- Most referenced articles dashboard
- Article creation tracking over time
- Category distribution and coverage analysis

## Architecture

```
storyteq-app-support-ops-poc/
├── app.py                 # Main Streamlit application (4 tabs)
├── data_generator.py      # SQLite database seeding with realistic data
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variable template
├── .gitignore             # Git ignore rules
└── README.md              # This file
```

### Tech Stack
- **Frontend:** Streamlit
- **Database:** SQLite (demonstrates SQL proficiency)
- **Charts:** Plotly Express
- **Data Processing:** Pandas
- **Sample Data:** Faker

## Setup

### Prerequisites
- Python 3.9+

### Installation

```bash
# Clone the repository
git clone https://github.com/nivedithac01/storyteq-app-support-ops-poc.git
cd storyteq-app-support-ops-poc

# Install dependencies
pip install -r requirements.txt

# Generate sample data
python data_generator.py

# Run the dashboard
streamlit run app.py
```

The dashboard will open at `http://localhost:8501`.

## Database Schema

### tickets
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| ticket_key | TEXT | Jira-style key (e.g., STORY-1234) |
| summary | TEXT | Ticket summary |
| priority | TEXT | P1-Critical, P2-High, P3-Medium, P4-Low |
| status | TEXT | Open, In Progress, Resolved, Closed |
| category | TEXT | Application Bug, Integration, Database, etc. |
| assignee | TEXT | Support analyst name |
| created_at | DATETIME | Ticket creation timestamp |
| resolved_at | DATETIME | Resolution timestamp (nullable) |
| resolution_hours | REAL | Hours to resolve |
| sla_met | BOOLEAN | Whether SLA target was met |

### app_health
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| service_name | TEXT | Application/service name |
| timestamp | DATETIME | Health check timestamp |
| response_time_ms | REAL | Response time in milliseconds |
| status_code | INTEGER | HTTP status code |
| uptime_pct | REAL | Uptime percentage |
| error_count | INTEGER | Errors in the check window |
| cpu_usage | REAL | CPU usage percentage |
| memory_usage | REAL | Memory usage percentage |

### kb_articles
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| title | TEXT | Article title |
| category | TEXT | Article category |
| author | TEXT | Author name |
| created_at | DATETIME | Creation date |
| last_updated | DATETIME | Last update date |
| view_count | INTEGER | Number of views |
| helpful_votes | INTEGER | Helpful vote count |
| linked_tickets | INTEGER | Number of linked tickets |

## SQL Query Examples

The SQL Query Runner tab includes pre-built templates:

- **Top 10 longest resolution times** -- identify bottleneck tickets
- **SLA compliance by priority** -- track performance against targets
- **Daily ticket volume trend** -- spot volume spikes
- **Category breakdown with avg resolution** -- find problem areas
- **Service uptime summary** -- application reliability overview
- **Most referenced KB articles** -- identify high-value documentation

## Relevance to the Storyteq Role

This project directly demonstrates the following requirements from the Storyteq Application Support Analyst job description:

| JD Requirement | How This POC Demonstrates It |
|----------------|------------------------------|
| SQL and relational databases | SQLite database with complex queries, interactive SQL runner |
| Jira Service Management | Jira-style ticket tracking and analytics |
| Confluence knowledge bases | KB article tracking and metrics |
| Monitoring tools (Datadog, New Relic) | Application health monitoring dashboard |
| 2nd line application support | Ticket resolution analytics and SLA tracking |
| Change Requests | Ticket category tracking includes change requests |
| ITSM processes | Full incident lifecycle tracking |

## License

MIT
