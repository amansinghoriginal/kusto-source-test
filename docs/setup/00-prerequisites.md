# Prerequisites

Before starting the manual testing setup, ensure you have the following.

## Azure Account & Permissions

### Required Permissions

Your Azure account needs these permissions:

**Subscription-Level Roles:**
- **`Contributor`** - For creating resources (resource group, Kusto cluster, storage)
- **`Owner`** OR **`User Access Administrator`** - **Required** for assigning roles to Kusto managed identity

**Kusto Database Roles (Data Plane):**
- **`Database Admin`** - For running KQL commands (automatically granted to database creator)

**Easiest Path:** Be an **Owner** on the subscription.

### Verify Your Permissions

```bash
# Check your role assignments
az role assignment list --assignee $(az account show --query user.name -o tsv) --output table

# Look for "Owner" or "Contributor + User Access Administrator"
```

## Required Tools

### 1. Azure CLI

```bash
# Install (macOS)
brew install azure-cli

# Install (Linux)
curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash

# Verify
az version

# Login
az login
```

### 2. Python 3.8+

```bash
# Verify
python3 --version

# Should show Python 3.8 or higher
```

### 3. ngrok

```bash
# Install (macOS)
brew install ngrok/ngrok/ngrok

# Install (Linux)
curl -s https://ngrok-agent.s3.amazonaws.com/ngrok.asc | \
  sudo tee /etc/apt/trusted.gpg.d/ngrok.asc >/dev/null && \
  echo "deb https://ngrok-agent.s3.amazonaws.com buster main" | \
  sudo tee /etc/apt/sources.list.d/ngrok.list && \
  sudo apt update && sudo apt install ngrok

# Verify
ngrok version

# Sign up and configure authtoken (free account)
# Visit: https://dashboard.ngrok.com/get-started/setup
ngrok config add-authtoken <YOUR_TOKEN>
```

### 4. kubectl (for Drasi)

```bash
# Install (macOS)
brew install kubectl

# Install (Linux)
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl

# Verify
kubectl version --client
```

### 5. Kind (Kubernetes in Docker)

```bash
# Install (macOS)
brew install kind

# Install (Linux)
curl -Lo ./kind https://kind.sigs.k8s.io/dl/v0.20.0/kind-linux-amd64
chmod +x ./kind
sudo mv ./kind /usr/local/bin/kind

# Verify
kind version
```

### 6. Docker

```bash
# Verify Docker is running
docker ps

# If not installed, visit: https://docs.docker.com/get-docker/
```

### 7. Drasi CLI

```bash
# Install
curl -fsSL https://drasi.io/install.sh | /bin/bash

# Verify
drasi version
```

## Checklist

Before proceeding, verify you have:

- [ ] Azure account with Owner or Contributor + User Access Administrator role
- [ ] Azure CLI installed and logged in (`az login`)
- [ ] Python 3.8+
- [ ] ngrok installed and configured with authtoken
- [ ] kubectl installed
- [ ] Kind installed
- [ ] Docker running
- [ ] Drasi CLI installed
- [ ] Active Azure subscription

## Next Steps

Once all prerequisites are met, proceed to **01-azure-resources.md** to create Azure resources.
