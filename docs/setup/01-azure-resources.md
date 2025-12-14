# Creating Azure Resources

This guide walks through creating all necessary Azure resources.

## Step 1: Set Environment Variables

Copy these commands to your terminal and edit the values:

```bash
# Configuration variables
export RESOURCE_GROUP="kusto-oct20-demo-rg"
export LOCATION="eastus"
export KUSTO_CLUSTER_NAME="kustoexportdemo$(shuf -i 10000-99999 -n 1)"
export KUSTO_DB_NAME="BuildEventsDB"
export STORAGE_ACCOUNT_NAME="kustostore$(shuf -i 10000-99999 -n 1)"
export CONTAINER_NAME="parquet-exports"

# Verify
echo "Resource Group: $RESOURCE_GROUP"
echo "Kusto Cluster: $KUSTO_CLUSTER_NAME"
echo "Storage Account: $STORAGE_ACCOUNT_NAME"
```

**IMPORTANT:** Save these values! You'll need them throughout the setup.

---

## Option A: Using Existing Resources (Skip to Step 1b)

If you already have Azure resources set up, you can reuse them:

### Step 1b: Find and Configure Existing Resources

**List existing resource groups:**
```bash
az group list --query "[?contains(name, 'kusto')].{Name:name, Location:location}" --output table
```

**List existing Kusto clusters:**
```bash
az kusto cluster list --output table
```

**List existing storage accounts:**
```bash
az storage account list --query "[].{Name:name, ResourceGroup:resourceGroup}" --output table
```

**Set environment variables for existing resources:**
```bash
export RESOURCE_GROUP="kusto-export-demo-rg"  # Your existing resource group
export LOCATION="eastus"  # Match your resource group location
export KUSTO_CLUSTER_NAME="kustoexportdemo20943"  # Your existing cluster
export KUSTO_DB_NAME="BuildEventsDB"
export STORAGE_ACCOUNT_NAME="kustoexportdemostore8023"  # Your existing storage
export CONTAINER_NAME="parquet-exports"
```

**If your cluster is stopped, start it:**
```bash
az kusto cluster start \
  --name "$KUSTO_CLUSTER_NAME" \
  --resource-group "$RESOURCE_GROUP"
# Takes 2-3 minutes
```

**Verify cluster is running:**
```bash
az kusto cluster show \
  --name "$KUSTO_CLUSTER_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --query "{Name:name, State:state, Identity:identity.type}" \
  --output table
```

Then **skip to Step 7** (Enable Managed Identity) if not already enabled, or **Step 9** (Configure Security Policies).

---

## Option B: Creating New Resources

## Step 2: Create Resource Group

```bash
az group create \
  --name "$RESOURCE_GROUP" \
  --location "$LOCATION"
```

## Step 3: Create Kusto Cluster

**⏱️ This takes 10-15 minutes**

```bash
az kusto cluster create \
  --name "$KUSTO_CLUSTER_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --location "$LOCATION" \
  --sku name="Dev(No SLA)_Standard_E2a_v4" tier="Basic" capacity=1 \
  --enable-auto-stop true
```

✅ **Success indicator:** Command completes without errors

## Step 4: Create Kusto Database

```bash
az kusto database create \
  --cluster-name "$KUSTO_CLUSTER_NAME" \
  --name "$KUSTO_DB_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --read-write-database soft-delete-period=P7D hot-cache-period=P3D
```

**Retention Policy Recommendations:**
- **Testing/Demo:** `soft-delete-period=P7D hot-cache-period=P3D` (7 days retention, 3 days hot cache)
- **Production:** `soft-delete-period=P90D hot-cache-period=P30D` (90 days retention, 30 days hot cache)

**To update retention policy later:**
```bash
az kusto database update \
  --cluster-name "$KUSTO_CLUSTER_NAME" \
  --database-name "$KUSTO_DB_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --read-write-database soft-delete-period=P7D hot-cache-period=P3D
```

## Step 5: Create Storage Account

```bash
az storage account create \
  --name "$STORAGE_ACCOUNT_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --location "$LOCATION" \
  --sku Standard_LRS
```

## Step 6: Create Blob Container

```bash
az storage container create \
  --name "$CONTAINER_NAME" \
  --account-name "$STORAGE_ACCOUNT_NAME" \
  --auth-mode login
```

## Step 7: Enable Managed Identity for Kusto

```bash
az kusto cluster update \
  --name "$KUSTO_CLUSTER_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --type SystemAssigned
```

## Step 8: Grant Storage Permissions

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

## Step 8b: Create Service Principal for Drasi

The Drasi source will run in a Kubernetes pod and needs its own credentials to download Parquet files.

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

# Display (save these - you'll need them later!)
echo "Service Principal Created:"
echo "AZURE_TENANT_ID=$AZURE_TENANT_ID"
echo "AZURE_CLIENT_ID=$AZURE_CLIENT_ID"
echo "AZURE_CLIENT_SECRET=$AZURE_CLIENT_SECRET"
echo ""
echo "⚠️  IMPORTANT: Save these values! The client secret cannot be retrieved later."
```

**Why two identities?**
- **Kusto Managed Identity**: Used by Kusto cluster to write Parquet files to blob storage
- **Service Principal**: Used by Drasi pod to read Parquet files from blob storage

## Step 9: Configure Kusto Security Policies

Run these commands in the **Kusto Web UI** query editor:

1. Open Azure Portal → Your Kusto Cluster → Query

2. Run this query to add managed identity to database policy:

```kql
.alter-merge database BuildEventsDB policy managed_identity @'[{"ObjectId": "<PASTE_PRINCIPAL_ID_HERE>", "AllowedUsages": "AutomatedFlows, ExternalTable"}]'
```

**IMPORTANT:** The `AllowedUsages` field must include **both**:
- `AutomatedFlows` - For continuous export jobs
- `ExternalTable` - For external table access to blob storage

(Replace `<PASTE_PRINCIPAL_ID_HERE>` with the value from `echo $PRINCIPAL_ID`)

3. Run this query to grant database viewer permission:

```kql
.add database BuildEventsDB viewers ('aadapp=<PASTE_PRINCIPAL_ID_HERE>')
```

## Step 10: Save Configuration

Create a `.env` file in the `manual-test/` directory with the Service Principal credentials:

**Automated approach (recommended):**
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

# Pipeline Verification Settings
EXPORT_WAIT_TIMEOUT_SECONDS=600
EXPORT_CHECK_INTERVAL_SECONDS=10
EOF
```

**Verify the configuration:**
```bash
cat manual-test/.env
```

**⚠️  Security Note**: The `.env` file contains sensitive credentials. Ensure it's in `.gitignore`.

## Verification

Run these commands to verify everything is created:

```bash
# Check resource group
az group show --name "$RESOURCE_GROUP" --query "properties.provisioningState"

# Check Kusto cluster
az kusto cluster show \
  --name "$KUSTO_CLUSTER_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --query "state"
# Should show: "Running"

# Check storage account
az storage container exists \
  --name "$CONTAINER_NAME" \
  --account-name "$STORAGE_ACCOUNT_NAME" \
  --auth-mode login
# Should show: "exists": true
```

## Next Steps

Proceed to **02-kusto-schema.md** to create database objects.
