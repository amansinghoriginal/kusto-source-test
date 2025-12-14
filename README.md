# Manual Testing for Kusto Parquet Webhook Source

Testing framework for the Drasi Kusto Parquet Webhook source.

## Quick Start

```bash
# 1. Setup
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your Kusto cluster details

# 2. Run a scenario (interactive demo mode)
python scripts/scenario_runner.py --scenario 01_happy_path --interactive --visual

# 3. Verify pipeline (10-minute timeout for realistic latency)
python scripts/pipeline_verifier.py --workflow-id wf-abc12345 --wait-for-export 600
```

## Architecture

```
Python Scripts → Kusto Raw Table → Update Policy → Filtered Table
                                                         ↓
Event Grid ← Parquet Export ← Continuous Export ← Filtered Table
    ↓
ngrok → Reactivator (Kind) → Drasi Change Router → Continuous Queries
```

## What This Tests

1. **Event Generation** - Python scripts emit workflow/step events
2. **Kusto Ingestion** - Events ingested to `Oct20_RawBuildEvents`
3. **Update Policy** - Auto-filters to `Oct20_FilteredBuildEvents` (us-west-2 only)
4. **Continuous Export** - Exports to Parquet files every 1 minute
5. **Event Grid** - Detects BlobCreated events
6. **Webhook** - Forwards to local reactivator via ngrok
7. **Drasi Processing** - Reactivator processes Parquet → graph updates
8. **Continuous Queries** - Drasi queries react to changes

## Prerequisites

See `setup-guides/00-prerequisites.md` for detailed requirements:
- Azure account with Owner or Contributor + User Access Administrator role
- Python 3.8+
- Azure CLI (logged in)
- ngrok
- kubectl
- Kind
- Docker
- Drasi CLI

## Setup Guides

Follow these guides in order:

1. **`setup-guides/00-prerequisites.md`** - Install required tools
2. **`setup-guides/01-azure-resources.md`** - Create Azure resources
3. **`setup-guides/02-kusto-schema.md`** - Set up Kusto tables and export
4. **`setup-guides/03-local-environment.md`** - Configure local machine
5. **`setup-guides/04-end-to-end-test.md`** - Run complete test

## Available Scenarios

| Scenario | Description | Duration |
|----------|-------------|----------|
| `01_happy_path` | 4 steps, all succeed | ~30s |
| `02_failed_deploy` | 3 steps succeed, deploy fails | ~25s |
| `03_retry_success` | Fail then retry with same commit | ~60s |
| `04_parallel_workflows` | 3 concurrent workflows | ~45s |

## Usage Examples

### Interactive Demo Mode

Perfect for live presentations:

```bash
python scripts/scenario_runner.py \
  --scenario 01_happy_path \
  --interactive \
  --visual
```

- Shows real-time visual workflow progress
- Waits for Enter key between events
- Displays event details

### Automated Testing Mode

For CI/CD pipelines:

```bash
python scripts/scenario_runner.py \
  --scenario 01_happy_path \
  --no-visual \
  --delay 1.0
```

### Run Multiple Scenarios

```bash
python scripts/scenario_runner.py \
  --scenarios "01_happy_path,02_failed_deploy,03_retry_success"
```

### Manual Workflow Control

For custom demos:

```python
from scripts.workflow_controller import WorkflowController
from scripts.core.event_emitter import EventEmitter
from azure.kusto.ingest import QueuedIngestClient
from azure.kusto.data import KustoConnectionStringBuilder

# Setup
kcsb = KustoConnectionStringBuilder.with_az_cli_authentication(kusto_uri)
client = QueuedIngestClient(kcsb)
emitter = EventEmitter(client, "BuildEventsDB")

# Create workflow
wf = WorkflowController(emitter, "MyCustomApp", environment="staging")

# Execute step-by-step
wf.start()
wf.queue_step("Checkout")
wf.start_step()
# ... observe Drasi query results ...
wf.complete_step("succeeded", duration_ms=5000)

wf.complete_workflow()
```

## Pipeline Verification

Check each stage of the pipeline:

```bash
# Full verification (waits for Parquet export with 10-minute timeout)
python scripts/pipeline_verifier.py \
  --workflow-id wf-abc12345 \
  --wait-for-export 600

# Quick check (Kusto only)
python scripts/pipeline_verifier.py \
  --workflow-id wf-abc12345 \
  --wait-for-export 0
```

Output shows:
- ✓ Kusto ingestion (events in raw table)
- ✓ Update policy (events in filtered table)
- ✓ Parquet export (files in blob storage)

## Kusto Queries

Useful queries in `kusto/` directory:

```bash
# Verify data flow
kusto/verify-data-flow.kql

# Query examples
kusto/query-examples.kql

# Cleanup (WARNING: Deletes all Oct20_* data)
kusto/cleanup.kql
```

## Expected Timeline

From event generation to Drasi query update:

```
T+0s          Python script emits event
T+1s          Kusto ingestion queue accepts event
T+90s-300s    Event visible in Oct20_RawBuildEvents (queued ingestion with batching)
T+90s-300s    Event in Oct20_FilteredBuildEvents (update policy executes inline)
T+150s-600s   Continuous export runs and creates Parquet (1-min interval + lag)
T+160s-630s   Parquet file in blob storage
T+165s-660s   Event Grid sends BlobCreated notification
T+170s-690s   ngrok forwards to reactivator
T+180s-720s   Reactivator downloads and processes Parquet
T+200s-750s   Drasi query results update
```

**Total latency: 3-12 minutes** (dominated by Kusto queued ingestion batching and continuous export scheduling)

### Latency Breakdown

1. **Kusto Ingestion (1-5 min)**: Queued ingestion waits for batch thresholds (default: 90s OR 1GB OR 1000 blobs)
2. **Update Policy (<5s)**: Executes inline during ingestion, near-instantaneous
3. **Continuous Export (1-5 min)**: Configured for 1-min intervals, but actual scheduling can lag
4. **Event Grid + Webhook (30-60s)**: Relatively fast and reliable
5. **Drasi Processing (10-30s)**: Download Parquet, parse, emit graph changes

## State Machine

Workflow lifecycle:

```
started (no steps) → running (has steps) → succeeded/failed
```

Step lifecycle:

```
pending (queued) → running (executing) → succeeded/failed/skipped
```

## Event Types

5 distinct event types emitted:

1. **WorkflowStarted** - Workflow created, status=started, no steps
2. **StepQueued** - Step added, status=pending, workflow→running
3. **StepStarted** - Step executing, status=running
4. **StepCompleted** - Step done, status=succeeded/failed
5. **WorkflowCompleted** - Workflow done, status=succeeded/failed

## Directory Structure

```
manual-test/
├── README.md                    # This file
├── requirements.txt             # Python dependencies
├── .env.example                # Config template
│
├── scripts/                    # Python orchestration
│   ├── core/                   # Event generation engine
│   │   ├── event_types.py     # Event dataclasses
│   │   ├── state_machine.py   # State validation
│   │   ├── event_emitter.py   # Kusto ingestion
│   │   └── visual_renderer.py # ASCII diagrams
│   ├── workflow_controller.py  # Manual control API
│   ├── scenario_runner.py      # CLI entry point
│   ├── kusto_helpers.py        # Query utilities
│   └── pipeline_verifier.py    # Verification tool
│
├── scenarios/                  # Pre-built test scenarios
│   ├── 01_happy_path.py
│   ├── 02_failed_deploy.py
│   ├── 03_retry_success.py
│   └── 04_parallel_workflows.py
│
├── kusto/                      # KQL scripts (Oct20 prefix)
│   ├── 01-create-tables.kql
│   ├── 02-create-filter-function.kql
│   ├── 03-create-update-policy.kql
│   ├── 04-continuous-export.kql
│   ├── verify-data-flow.kql
│   ├── query-examples.kql
│   └── cleanup.kql
│
├── setup-guides/               # Step-by-step setup
│   ├── 00-prerequisites.md
│   ├── 01-azure-resources.md
│   ├── 02-kusto-schema.md
│   ├── 03-local-environment.md
│   └── 04-end-to-end-test.md
│
└── drasi/                      # Drasi resource YAMLs
    ├── source-provider.yaml
    ├── source.yaml
    └── queries/
        ├── 01-active-workflows.yaml
        ├── 02-workflow-progress.yaml
        ├── 03-failed-steps.yaml
        └── 04-step-duration-stats.yaml
```

## Troubleshooting

### Events not appearing in Kusto

```bash
# Check ingestion status
az kusto data-ingestion list-operations \
  --cluster-name $KUSTO_CLUSTER_NAME \
  --database-name $KUSTO_DB_NAME
```

### Update policy not filtering

```kql
// Check policy
.show table Oct20_FilteredBuildEvents policy update

// Test function manually
Oct20_FilterUSWest() | count
```

### Parquet export not running

```kql
// Check export status
.show continuous-export Oct20_BuildEventsExport

// Check for errors
.show continuous-export Oct20_BuildEventsExport failures
```

### Event Grid not delivering

```bash
# Check subscription status
az eventgrid event-subscription show \
  --name KustoParquetExportNotification \
  --source-resource-id $STORAGE_ID
```

## Cleanup

To delete all test resources:

```bash
# Azure resources
az group delete --name $RESOURCE_GROUP --yes --no-wait

# Kind cluster
kind delete cluster --name drasi-demo

# Local venv
deactivate
rm -rf venv
```

## Contributing

When adding new scenarios:

1. Create `scenarios/XX_scenario_name.py`
2. Implement `run(emitter, **kwargs)` function
3. Use state machine for validation
4. Yield event context dicts
5. Test with `--interactive --visual`

## License

Copyright 2025 The Drasi Authors. Licensed under Apache 2.0.
