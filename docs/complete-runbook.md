# Complete Setup Runbook

This document provides a **sequential, copy-paste ready** list of ALL commands needed to set up the Kusto Parquet Webhook Source test environment from scratch.

**Use this when:** You need to reproduce the exact setup or onboard a new team member.

---

## Prerequisites

Ensure you have completed `guides/00-prerequisites.md`:
- Azure CLI installed and logged in
- Python 3.8+
- ngrok configured
- kubectl, Kind, Docker installed
- Drasi CLI installed

---

## Phase 1: Azure Resources Setup

### 1.1 Set Environment Variables

```bash
# For new resources (generates random suffixes)
export RESOURCE_GROUP="kusto-oct20-demo-rg"
export LOCATION="eastus"
export KUSTO_CLUSTER_NAME="kustoexportdemo$(shuf -i 10000-99999 -n 1)"
export KUSTO_DB_NAME="BuildEventsDB"
export STORAGE_ACCOUNT_NAME="kustostore$(shuf -i 10000-99999 -n 1)"
export CONTAINER_NAME="parquet-exports"

# OR for existing resources (use your actual names)
export RESOURCE_GROUP="kusto-export-demo-rg"
export LOCATION="eastus"
export KUSTO_CLUSTER_NAME="kustoexportdemo20943"
export KUSTO_DB_NAME="BuildEventsDB"
export STORAGE_ACCOUNT_NAME="kustoexportdemostore8023"
export CONTAINER_NAME="parquet-exports"

# Verify
echo "Resource Group: $RESOURCE_GROUP"
echo "Kusto Cluster: $KUSTO_CLUSTER_NAME"
echo "Storage Account: $STORAGE_ACCOUNT_NAME"
```

### 1.2 Create Resource Group (Skip if exists)

```bash
az group create \
  --name "$RESOURCE_GROUP" \
  --location "$LOCATION"
```

### 1.3 Create Kusto Cluster (Skip if exists, ~10-15 minutes)

```bash
az kusto cluster create \
  --name "$KUSTO_CLUSTER_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --location "$LOCATION" \
  --sku name="Dev(No SLA)_Standard_E2a_v4" tier="Basic"
```

**OR if cluster exists but is stopped:**

```bash
az kusto cluster start \
  --name "$KUSTO_CLUSTER_NAME" \
  --resource-group "$RESOURCE_GROUP"
# Takes 2-3 minutes
```

### 1.4 Create Kusto Database (Skip if exists)

```bash
az kusto database create \
  --cluster-name "$KUSTO_CLUSTER_NAME" \
  --name "$KUSTO_DB_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --read-write-database soft-delete-period=P7D hot-cache-period=P3D
```

**OR update retention policy if database exists:**

```bash
az kusto database update \
  --cluster-name "$KUSTO_CLUSTER_NAME" \
  --database-name "$KUSTO_DB_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --read-write-database soft-delete-period=P7D hot-cache-period=P3D
```

### 1.5 Create Storage Account (Skip if exists)

```bash
az storage account create \
  --name "$STORAGE_ACCOUNT_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --location "$LOCATION" \
  --sku Standard_LRS
```

### 1.6 Create Blob Container (Skip if exists)

```bash
az storage container create \
  --name "$CONTAINER_NAME" \
  --account-name "$STORAGE_ACCOUNT_NAME" \
  --auth-mode login
```

### 1.7 Enable Managed Identity for Kusto

```bash
az kusto cluster update \
  --name "$KUSTO_CLUSTER_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --set identity.type=SystemAssigned
```

### 1.8 Grant Storage Permissions

```bash
# Get managed identity principal ID
PRINCIPAL_ID=$(az kusto cluster show \
  --name "$KUSTO_CLUSTER_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --query "identity.principalId" -o tsv)

# Get storage account resource ID
STORAGE_SCOPE=$(az storage account show \
  --name "$STORAGE_ACCOUNT_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --query "id" -o tsv)

echo "Assigning Storage Blob Data Contributor role to Principal ID: $PRINCIPAL_ID"

# Assign role for Kusto managed identity (for continuous export)
az role assignment create \
  --role "Storage Blob Data Contributor" \
  --assignee-object-id "$PRINCIPAL_ID" \
  --scope "$STORAGE_SCOPE"
```

### 1.9 Create Service Principal for Drasi

```bash
# Create Service Principal with Storage Blob Data Reader role
SP_OUTPUT=$(az ad sp create-for-rbac \
  --name "drasi-kusto-source-${KUSTO_CLUSTER_NAME}" \
  --role "Storage Blob Data Reader" \
  --scopes "$STORAGE_SCOPE" \
  --output json)

# Extract credentials
export AZURE_TENANT_ID=$(echo $SP_OUTPUT | jq -r '.tenant')
export AZURE_CLIENT_ID=$(echo $SP_OUTPUT | jq -r '.appId')
export AZURE_CLIENT_SECRET=$(echo $SP_OUTPUT | jq -r '.password')

# Display (save these!)
echo "Service Principal Created:"
echo "AZURE_TENANT_ID=$AZURE_TENANT_ID"
echo "AZURE_CLIENT_ID=$AZURE_CLIENT_ID"
echo "AZURE_CLIENT_SECRET=$AZURE_CLIENT_SECRET"
```

### 1.10 Verify Azure Setup

```bash
# Check cluster is running
az kusto cluster show \
  --name "$KUSTO_CLUSTER_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --query "{Name:name, State:state, Identity:identity.type}" \
  --output table

# Check container exists
az storage container exists \
  --name "$CONTAINER_NAME" \
  --account-name "$STORAGE_ACCOUNT_NAME" \
  --auth-mode login
```

---

## Phase 2: Kusto Schema Setup (In ADX Portal)

Open **Azure Portal → Your Kusto Cluster → Query**

### 2.1 Configure Security (Run setup/kusto/00-security-setup.kql)

```kql
// IMPORTANT: Replace <PASTE_PRINCIPAL_ID_HERE> with the value from: echo $PRINCIPAL_ID

// Configure managed identity policy
.alter-merge database BuildEventsDB policy managed_identity @'[{"ObjectId": "<PASTE_PRINCIPAL_ID_HERE>", "AllowedUsages": "AutomatedFlows, ExternalTable"}]'

// Verify
.show database BuildEventsDB policy managed_identity

// Grant viewer permission
.add database BuildEventsDB viewers ('aadapp=<PASTE_PRINCIPAL_ID_HERE>')

// Verify
.show database BuildEventsDB principals
```

### 2.2 Create Tables (Run setup/kusto/01-create-tables.kql)

```kql
// RAW TABLE: Receives all events
.create table Oct20_RawBuildEvents (
    EventType: string,
    Timestamp: datetime,
    WorkflowId: string,
    WorkflowName: string,
    WorkflowStatus: string,
    WorkflowStartTime: datetime,
    WorkflowEndTime: datetime,
    WorkflowTriggeredBy: string,
    WorkflowVersion: string,
    CommitSha: string,
    Branch: string,
    Environment: string,
    Region: string,
    StepId: string,
    StepName: string,
    StepOrder: int,
    StepStatus: string,
    StepStartTime: datetime,
    StepEndTime: datetime,
    StepDurationMs: long,
    StepAgent: string,
    StepError: string,
    StepArtifacts: string
)

// FILTERED TABLE: Same schema
.create table Oct20_FilteredBuildEvents (
    EventType: string,
    Timestamp: datetime,
    WorkflowId: string,
    WorkflowName: string,
    WorkflowStatus: string,
    WorkflowStartTime: datetime,
    WorkflowEndTime: datetime,
    WorkflowTriggeredBy: string,
    WorkflowVersion: string,
    CommitSha: string,
    Branch: string,
    Environment: string,
    Region: string,
    StepId: string,
    StepName: string,
    StepOrder: int,
    StepStatus: string,
    StepStartTime: datetime,
    StepEndTime: datetime,
    StepDurationMs: long,
    StepAgent: string,
    StepError: string,
    StepArtifacts: string
)

// Verify
.show tables | where TableName startswith "Oct20_"
```

### 2.3 Create Filter Function (Run setup/kusto/02-create-filter-function.kql)

```kql
.create-or-alter function Oct20_FilterUSWest() {
    Oct20_RawBuildEvents
    | where Region == "us-west-2"
}

// Verify
.show functions | where Name == "Oct20_FilterUSWest"
```

### 2.4 Create Update Policy (Run setup/kusto/03-create-update-policy.kql)

```kql
.alter table Oct20_FilteredBuildEvents policy update @'[{"IsEnabled": true, "Source": "Oct20_RawBuildEvents", "Query": "Oct20_FilterUSWest()", "IsTransactional": false, "PropagateIngestionProperties": false}]'

// Verify
.show table Oct20_FilteredBuildEvents policy update
```

### 2.5 Configure Continuous Export (Run setup/kusto/04-continuous-export.kql)

```kql
// IMPORTANT: Replace <YOUR_STORAGE_ACCOUNT_NAME> and <YOUR_CONTAINER_NAME>
// Example: kustoexportdemostore8023 and parquet-exports

// Create external table
.create-or-alter external table Oct20_ParquetExportDestination
(
    EventType: string,
    Timestamp: datetime,
    WorkflowId: string,
    WorkflowName: string,
    WorkflowStatus: string,
    WorkflowStartTime: datetime,
    WorkflowEndTime: datetime,
    WorkflowTriggeredBy: string,
    WorkflowVersion: string,
    CommitSha: string,
    Branch: string,
    Environment: string,
    Region: string,
    StepId: string,
    StepName: string,
    StepOrder: int,
    StepStatus: string,
    StepStartTime: datetime,
    StepEndTime: datetime,
    StepDurationMs: long,
    StepAgent: string,
    StepError: string,
    StepArtifacts: string
)
kind=blob
partition by (Timestamp:datetime = bin(Timestamp, 1h))
pathformat = ("Timestamp=" datetime_pattern("yyyy/MM/dd/HH", Timestamp))
dataformat=parquet
(
    h@'https://<YOUR_STORAGE_ACCOUNT_NAME>.blob.core.windows.net/<YOUR_CONTAINER_NAME>;managed_identity=system'
)

// Create continuous export job
.create-or-alter continuous-export Oct20_BuildEventsExport
over (Oct20_FilteredBuildEvents)
to table Oct20_ParquetExportDestination
with (intervalBetweenRuns=1m, managedIdentity='system')
<| Oct20_FilteredBuildEvents

// Verify
.show continuous-export Oct20_BuildEventsExport
```

### 2.6 Verify Complete Setup (Run ../kusto/verify-setup.kql)

```kql
// Run all verification queries from ../kusto/verify-setup.kql
// Ensure all checks pass before proceeding
```

---

## Phase 3: Local Environment Configuration

### 3.1 Generate .env File

```bash
cat > manual-test/.env << EOF
# Azure Kusto Configuration
KUSTO_CLUSTER_URI=https://${KUSTO_CLUSTER_NAME}.${LOCATION}.kusto.windows.net
KUSTO_DATABASE=${KUSTO_DB_NAME}

# Azure Storage Configuration
AZURE_STORAGE_ACCOUNT_NAME=${STORAGE_ACCOUNT_NAME}
AZURE_STORAGE_CONTAINER_NAME=${CONTAINER_NAME}

# Service Principal Authentication (for Drasi pod)
AZURE_TENANT_ID=${AZURE_TENANT_ID}
AZURE_CLIENT_ID=${AZURE_CLIENT_ID}
AZURE_CLIENT_SECRET=${AZURE_CLIENT_SECRET}

# Test Configuration
DEFAULT_REGION=us-west-2
DEFAULT_ENVIRONMENT=production
DEFAULT_TRIGGERED_BY=demo-user@example.com

# Pipeline Verification
EXPORT_WAIT_TIMEOUT_SECONDS=600
EXPORT_CHECK_INTERVAL_SECONDS=10
EOF

# Verify
cat manual-test/.env
```

### 3.2 Set Up Python Environment

```bash
cd sources/parquet-webhook/manual-test

# Create virtual environment
python3 -m venv venv

# Activate
source venv/bin/activate  # macOS/Linux
# or .\venv\Scripts\activate  # Windows

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Verify
pip list | grep azure-kusto
```

### 3.3 Set Up Kind Cluster for Drasi

```bash
# Create cluster (if not exists)
kind create cluster --name drasi-demo

# Verify
kubectl cluster-info --context kind-drasi-demo
```

### 3.4 Install Drasi

```bash
drasi init

# Wait for pods to be ready
kubectl get pods -n drasi-system
```

### 3.4b Create Kubernetes Secret for Azure Authentication

```bash
# Load .env variables
cd sources/parquet-webhook/manual-test
source .env

# Create the secret
kubectl create secret generic kusto-azure-creds \
  --from-literal=client-secret="${AZURE_CLIENT_SECRET}" \
  -n drasi-system

# Verify
kubectl get secret kusto-azure-creds -n drasi-system
```

### 3.5 Start ngrok

```bash
# In a separate terminal
ngrok http 80

# Copy the HTTPS URL for later use
```

---

## Phase 4: Testing

### 4.1 Ingest Test Data

```bash
cd sources/parquet-webhook/manual-test
source venv/bin/activate
python ingest_and_test.py
```

### 4.2 Verify Data Flow (In ADX Portal)

```kql
// Run queries from ../kusto/verify-data-flow.kql
// Check that data flows through the pipeline:
// RawBuildEvents → FilteredBuildEvents → Parquet Export
```

---

## Summary of Files Created

| File | Purpose |
|------|---------|
| `setup/kusto/00-security-setup.kql` | Configure managed identity and permissions |
| `setup/kusto/01-create-tables.kql` | Create raw and filtered tables |
| `setup/kusto/02-create-filter-function.kql` | Create us-west-2 filter function |
| `setup/kusto/03-create-update-policy.kql` | Configure automatic filtering |
| `setup/kusto/04-continuous-export.kql` | Set up Parquet export to blob storage |
| `kusto/verify-setup.kql` | Verify all setup steps completed |
| `kusto/verify-data-flow.kql` | Verify data pipeline after ingestion |
| `.env` | Local environment configuration |

---

## Next Steps

After completing this runbook:
1. Follow `../docs/testing-guide.md` to run the full pipeline test
2. Set up Event Grid webhook for real-time notifications
3. Deploy Drasi Kusto Source and reactions
