# obs-metrics

## Executive Overview

**obs-metrics** is an internal Flow Intelligence and Delivery Governance
platform built on top of Jira data.

The objective of this project is to transform operational information
into strategic indicators, enabling predictability, reduced variability,
and continuous delivery maturity.

This is not a visual dashboard project. It is a structured flow
analytics system.

------------------------------------------------------------------------

## Strategic Purpose

The platform was designed to:

-   Reduce delivery variability
-   Identify structural bottlenecks
-   Increase stakeholder predictability
-   Provide a reliable foundation for DORA metrics
-   Ensure operational traceability and auditability

The core principle: measure the system, not individuals.

------------------------------------------------------------------------

## Core Principles

1.  Predictability before speed\
2.  Governance based on persisted data\
3.  Full transition traceability\
4.  Audit-driven operational transparency\
5.  Incremental evolution based on measurable outcomes

------------------------------------------------------------------------

## Architecture

### Technology Stack

-   Python 3.10+
-   Streamlit (Interface Layer)
-   SQLite (Internal Local Database)
-   Jira Cloud REST API
-   Fernet Encryption (Credential Security)

### Layered Structure

    obs_metrics/
      app.py                → Streamlit entry point
      pages/                → Functional UI domains
      services/             → Business logic orchestration
      integrations/         → Jira API integration
      db/                   → SQLite persistence layer
      security/             → Credential encryption
      core/                 → Global configuration

------------------------------------------------------------------------

## Functional Modules

### 1. Configuration

-   Jira project selection
-   Secure credential storage
-   Encrypted API token persistence
-   Scope control for analysis

------------------------------------------------------------------------

### 2. Executive Metrics

-   Consolidated Lead Time
-   Percentiles (P50 / P85 / P95)
-   Variability analysis
-   Rework indicators
-   Blocked time tracking
-   QA queue visibility

------------------------------------------------------------------------

### 3. Cycle Time & Lead Time Analysis

-   Total Lead Time
-   Cycle Time per stage:
    -   Discovery
    -   Development
    -   QA (Queue vs Execution)
    -   Homologation
-   Distribution analysis
-   Outlier identification

------------------------------------------------------------------------

### 4. Audit & Logging

-   Synchronization logs
-   Failure tracking
-   Rate limit handling (HTTP 429)
-   Administrative traceability
-   Historical event records

------------------------------------------------------------------------

## Synchronization Model

### Process Flow

1.  Incremental JQL-based issue retrieval
2.  Updated issue download
3.  Changelog extraction per issue
4.  Transition persistence
5.  Audit logging of execution results

### Built-in Protections

-   Exponential backoff retry mechanism
-   HTTP 429 handling
-   Per-issue failure logging
-   Incremental sync state control

------------------------------------------------------------------------

## Data Model Overview

### Core Tables

-   `app_settings`
-   `jira_sync_state`
-   `jira_issues`
-   `jira_transitions`
-   `audit_log`

The data model follows an event-history persistence approach.

------------------------------------------------------------------------

## Metrics Roadmap

### Phase 1 -- Flow Foundation

-   Lead Time
-   Cycle Time
-   Percentile distribution
-   QA queue analysis
-   Rework rate

### Phase 2 -- Efficiency Layer

-   Flow Efficiency
-   WIP per stage
-   Weekly/monthly distribution
-   Demand-type segmentation

### Phase 3 -- Strategic Metrics

-   Change Failure Rate
-   Deployment Frequency
-   MTTR (via observability integration)
-   Incident-to-delivery correlation

------------------------------------------------------------------------

## Security & Governance

-   Jira API Token encrypted via Fernet
-   Key derived from `APP_SECRET_KEY`
-   Local internal database storage
-   No plaintext credentials
-   Fully auditable execution logs

------------------------------------------------------------------------

## Operational Setup

### 1. Create virtual environment

``` bash
python -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

``` bash
pip install -r requirements.txt
```

### 3. Configure environment variables

``` bash
SQLITE_PATH=./data/obs_metrics.sqlite
APP_SECRET_KEY=your-secret-key
JIRA_BASE_URL=https://your-domain.atlassian.net
```

### 4. Run application

``` bash
streamlit run obs_metrics/app.py
```

------------------------------------------------------------------------

## Organizational Impact

obs-metrics enables:

-   Data-driven decision making
-   Operational transparency
-   Reduced delivery uncertainty
-   Structured maturity evolution
-   Reliable executive-level reporting

------------------------------------------------------------------------

## Status

Active development phase. Primary focus: delivery predictability and
variability control.

------------------------------------------------------------------------

## Ownership

Internal product initiative focused on flow optimization, governance,
and delivery intelligence.
