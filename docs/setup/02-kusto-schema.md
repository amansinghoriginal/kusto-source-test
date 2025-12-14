# Kusto Schema Setup

This guide sets up all Kusto database objects using the Oct20 prefix.

## Overview

We'll create:
1. **Oct20_RawBuildEvents** - Receives ALL events from ALL regions
2. **Oct20_FilteredBuildEvents** - Receives only us-west-2 events
3. **Oct20_FilterUSWest()** - Filter function
4. **Update Policy** - Auto-filters data during ingestion
5. **Continuous Export** - Exports to Parquet files

## Step 1: Create Tables

Open the **Kusto Web UI**:
1. Azure Portal → Your Kusto Cluster → Databases → BuildEventsDB
2. Click "Query" button

Run the entire `../kusto/01-create-tables.kql` file:

```bash
# Copy file contents
cat setup/kusto/01-create-tables.kql | pbcopy  # macOS
cat setup/kusto/01-create-tables.kql | xclip -selection clipboard  # Linux
```

Paste into Kusto Web UI and click "Run".

**Verify:**
```kql
.show tables | where TableName startswith "Oct20_"
```

Should show 2 tables.

## Step 2: Create Filter Function

Run `../kusto/02-create-filter-function.kql`:

```kql
.create-or-alter function Oct20_FilterUSWest() {
    Oct20_RawBuildEvents
    | where Region == "us-west-2"
}
```

**Verify:**
```kql
.show functions | where Name == "Oct20_FilterUSWest"
```

## Step 3: Apply Update Policy

Run `../kusto/03-create-update-policy.kql`:

```kql
.alter table Oct20_FilteredBuildEvents policy update
@'[{
    "IsEnabled": true,
    "Source": "Oct20_RawBuildEvents",
    "Query": "Oct20_FilterUSWest()",
    "IsTransactional": false,
    "PropagateIngestionProperties": false
}]'
```

**Verify:**
```kql
.show table Oct20_FilteredBuildEvents policy update
```

Should show enabled policy.

**Troubleshooting:** If you encounter parsing errors in the Web UI with the multi-line format, use the single-line version:
```kql
.alter table Oct20_FilteredBuildEvents policy update @'[{"IsEnabled": true, "Source": "Oct20_RawBuildEvents", "Query": "Oct20_FilterUSWest()", "IsTransactional": false, "PropagateIngestionProperties": false}]'
```

## Step 4: Configure Continuous Export

### Create External Table and Export Job

1. Open `../kusto/04-continuous-export.kql`
2. Replace `<YOUR_STORAGE_ACCOUNT_NAME>` and `<YOUR_CONTAINER_NAME>` with your actual values:
   - Storage account: From `$STORAGE_ACCOUNT_NAME` (e.g., `kustoexportdemostore8023`)
   - Container: From `$CONTAINER_NAME` (e.g., `parquet-exports`)

**Example:**
```kql
// External table - uses blob URI with managed identity (NOT connection string)
.create-or-alter external table Oct20_ParquetExportDestination
(...)
kind=blob
partition by (Timestamp:datetime = bin(Timestamp, 1h))
pathformat = ("Timestamp=" datetime_pattern("yyyy/MM/dd/HH", Timestamp))
dataformat=parquet
(
    h@'https://kustoexportdemostore8023.blob.core.windows.net/parquet-exports;managed_identity=system'
)

// Continuous export job
.create-or-alter continuous-export Oct20_BuildEventsExport
over (Oct20_FilteredBuildEvents)
to table Oct20_ParquetExportDestination
with (intervalBetweenRuns=1m, managedIdentity='system')
<| Oct20_FilteredBuildEvents
```

3. Run the script in Kusto Web UI

**Verify:**
```kql
.show continuous-export Oct20_BuildEventsExport
```

Should show export job with `State: Running` or `Completed`.

## Step 5: Test Data Flow

Run verification queries from `../../kusto/verify-data-flow.kql`:

```kql
// Check tables are empty (before ingestion)
Oct20_RawBuildEvents | count        // Should be 0
Oct20_FilteredBuildEvents | count  // Should be 0
```

## Troubleshooting

### Problem: "Insufficient permissions"
**Solution:** Ensure you have Database Admin role:
```kql
.show database BuildEventsDB principals
```

### Problem: Update policy not working
**Solution:** Check policy status:
```kql
.show table Oct20_FilteredBuildEvents policy update
```

Ensure `IsEnabled` is `true`.

### Problem: "Managed Identity 'system' is not allowed... for usage: ExternalTable"
**Solution:** Update the managed identity policy to include `ExternalTable`:
```kql
.alter-merge database BuildEventsDB policy managed_identity @'[{"ObjectId": "<PRINCIPAL_ID>", "AllowedUsages": "AutomatedFlows, ExternalTable"}]'
```

Replace `<PRINCIPAL_ID>` with your cluster's managed identity principal ID.

### Problem: "Invalid location... Supported URI schemes are: https://"
**Solution:** You're using a connection string instead of a blob URI. Use the format:
```
https://<storage-account>.blob.core.windows.net/<container>;managed_identity=system
```

NOT a connection string starting with `DefaultEndpointsProtocol=...`

### Problem: Continuous export fails
**Solution:** Check managed identity has storage permissions:
```bash
az role assignment list \
  --assignee $PRINCIPAL_ID \
  --scope $STORAGE_SCOPE
```

Should show "Storage Blob Data Contributor".

## Next Steps

Proceed to **03-local-environment.md** to set up your local machine.
