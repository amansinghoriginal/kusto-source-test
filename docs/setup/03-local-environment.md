# Local Environment Setup

This guide sets up your local machine for testing.

## Step 1: Create Python Virtual Environment

```bash
cd sources/parquet-webhook/manual-test

# Create venv
python3 -m venv venv

# Activate
source venv/bin/activate  # macOS/Linux
# or
.\venv\Scripts\activate  # Windows

# Verify
which python
# Should point to venv
```

## Step 2: Install Python Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt

# Verify
pip list | grep azure-kusto
```

## Step 3: Configure Environment

```bash
# Copy template
cp .env.example .env

# Edit .env
nano .env  # or your preferred editor
```

Update these values:

```env
KUSTO_CLUSTER_URI=https://kustoexportdemo12345.eastus.kusto.windows.net
KUSTO_DATABASE=BuildEventsDB
AZURE_STORAGE_ACCOUNT_NAME=kustostore12345
AZURE_STORAGE_CONTAINER_NAME=parquet-exports
```

## Step 4: Test Kusto Connection

```bash
# Should work (uses az cli auth)
python -c "
from azure.kusto.data import KustoConnectionStringBuilder
kcsb = KustoConnectionStringBuilder.with_az_cli_authentication('$KUSTO_CLUSTER_URI')
print('✓ Kusto connection configured')
"
```

## Step 5: Set Up Kind Cluster (for Drasi)

```bash
# Create Kind cluster
kind create cluster --name drasi-demo

# Verify
kubectl cluster-info --context kind-drasi-demo
```

## Step 6: Install Drasi

```bash
# Initialize Drasi
drasi init

# This will:
# - Install Dapr
# - Deploy Drasi control plane
# - Set up namespace

# Verify
kubectl get pods -n drasi-system
# All pods should be Running
```

## Step 6b: Create Kubernetes Secret for Azure Authentication

The Drasi source pod needs Azure credentials to access blob storage. Create a Kubernetes Secret from your `.env` file:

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

**What this does:**
- Creates a Kubernetes Secret named `kusto-azure-creds` in the `drasi-system` namespace
- Stores the Service Principal client secret securely
- The Source definition will reference this secret for authentication

## Step 7: Set Up ngrok

```bash
# Start ngrok (in a separate terminal)
ngrok http 80

# You'll see output like:
# Forwarding  https://abcd1234.ngrok.io -> http://localhost:80

# Copy the HTTPS URL for later use
```

**Keep ngrok running** for the entire testing session.

## Verification Checklist

- [ ] Python venv activated
- [ ] All pip packages installed
- [ ] .env file configured with Service Principal credentials
- [ ] Kusto connection test passes
- [ ] Kind cluster running
- [ ] Drasi installed
- [ ] Kubernetes Secret `kusto-azure-creds` created
- [ ] ngrok running with HTTPS URL

**Verify Service Principal credentials**:
```bash
# Check .env has SP credentials
grep AZURE_TENANT_ID manual-test/.env
grep AZURE_CLIENT_ID manual-test/.env
grep AZURE_CLIENT_SECRET manual-test/.env

# Verify Kubernetes Secret
kubectl get secret kusto-azure-creds -n drasi-system
```

## Next Steps

Proceed to **04-end-to-end-test.md** to run your first test.
