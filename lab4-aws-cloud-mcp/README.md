# Lab 4: AWS Cloud MCP Server  - Run on EC2, Connect from Claude Desktop

Build an AWS MCP server with 15 tools that can create EC2 instances, manage security groups, list S3 buckets, and more. Deploy it on an EC2 instance and connect to it remotely from Claude Desktop on your laptop.

When you tell Claude "Create an EC2 instance called web-server"  - **it actually creates one.**

## Architecture

```
┌─────────────────────┐          ┌──────────────────────────────┐
│   Your Laptop       │          │   EC2 Instance (AWS)         │
│                     │          │                              │
│  Claude Desktop     │◄────────►│   AWS MCP Server             │
│  (MCP Client)       │  SSE/HTTP│   (port 8080)                │
│                     │          │        │                     │
└─────────────────────┘          │        ▼                     │
                                 │   boto3 (AWS SDK)            │
                                 │        │                     │
                                 │   ┌────┴─────┐              │
                                 │   │ EC2 API  │  S3 API      │
                                 │   └──────────┘              │
                                 └──────────────────────────────┘
```

## Tools You Get (15 total)

### EC2 Management (10 tools)

| Tool | What It Does |
|------|-------------|
| `list_ec2_instances` | List all instances (filter by running/stopped/all) |
| `create_ec2_instance` | Launch a new EC2 instance with name, type, AMI |
| `stop_ec2_instance` | Stop a running instance |
| `start_ec2_instance` | Start a stopped instance |
| `terminate_ec2_instance` | Permanently delete an instance |
| `get_ec2_instance_details` | Full details  - IPs, security groups, tags, etc. |
| `list_key_pairs` | List SSH key pairs |
| `list_security_groups` | List security groups with rule counts |
| `create_security_group` | Create a new security group |
| `add_security_group_rule` | Add inbound rules (ports, protocols, CIDRs) |

### S3 Storage (2 tools)

| Tool | What It Does |
|------|-------------|
| `list_s3_buckets` | List all S3 buckets in the account |
| `list_s3_objects` | List objects in a bucket with prefix filtering |

### Account (2 tools)

| Tool | What It Does |
|------|-------------|
| `get_account_id` | Show current AWS account and IAM identity |
| `list_available_regions` | List all AWS regions |

---

## Part A: Run Locally First (Test on Your Machine)

Before deploying to EC2, test everything locally.

### Step 1: Setup

```bash
cd lab4-aws-cloud-mcp

# Create virtual environment
python -m venv venv

# Activate
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Step 2: Configure AWS Credentials

You need AWS credentials with EC2 and S3 permissions.

**Option A: Use AWS CLI (recommended)**

```bash
# Install AWS CLI if not already installed
pip install awscli

# Configure credentials
aws configure
# Enter: Access Key ID, Secret Access Key, Region (us-east-1), Output (json)
```

**Option B: Use .env file**

```bash
cp .env.example .env
```

Edit `.env`:

```
AWS_ACCESS_KEY_ID=AKIA...your-key
AWS_SECRET_ACCESS_KEY=your-secret-key
AWS_REGION=us-east-1
MCP_TRANSPORT=stdio
```

### Step 3: Create an IAM User (if you don't have one)

1. Go to **AWS Console** → **IAM** → **Users** → **Create user**
2. Name: `mcp-server-user`
3. Attach policy: **AmazonEC2FullAccess** and **AmazonS3ReadOnlyAccess**
4. Go to **Security credentials** → **Create access key** → **CLI**
5. Copy the Access Key ID and Secret Access Key

### Step 4: Test Locally

```bash
# Run with MCP Inspector
mcp dev server.py

# Or run directly
python server.py
```

In the inspector, try:
- `list_ec2_instances`  - see your running instances
- `get_account_id`  - verify your AWS account
- `list_s3_buckets`  - see your S3 buckets

### Step 5: Connect to Claude Desktop (Local)

Edit `claude_desktop_config.json`:

- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`
- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "aws": {
      "command": "python",
      "args": ["C:/full/path/to/lab4-aws-cloud-mcp/server.py"],
      "env": {
        "AWS_ACCESS_KEY_ID": "AKIA...",
        "AWS_SECRET_ACCESS_KEY": "your-secret",
        "AWS_REGION": "us-east-1"
      }
    }
  }
}
```

Restart Claude Desktop and try:
- **"List all my EC2 instances"**
- **"Create an EC2 instance called test-server with t2.micro"**
- **"Show me my S3 buckets"**

---

## Part B: Deploy to EC2 (Remote Server)

Now let's deploy the MCP server ON an EC2 instance so Claude Desktop connects remotely.

### Step 1: Launch an EC2 Instance for the MCP Server

Go to **AWS Console** → **EC2** → **Launch Instance**:

| Setting | Value |
|---------|-------|
| **Name** | `mcp-server` |
| **AMI** | Amazon Linux 2023 (free tier) |
| **Instance type** | t2.micro (free tier) |
| **Key pair** | Create new or select existing (you'll need this for SSH) |
| **Security group** | Create new  - allow SSH (22) and Custom TCP (8080) from your IP |

Click **Launch instance**.

### Step 2: Configure the Security Group

Make sure your security group has these inbound rules:

| Type | Port | Source | Purpose |
|------|------|--------|---------|
| SSH | 22 | Your IP | SSH access |
| Custom TCP | 8080 | Your IP | MCP server |

> **Security:** Only allow your IP address, not `0.0.0.0/0`.

### Step 3: SSH Into the Instance

```bash
# Get the public IP from the EC2 console
ssh -i your-key.pem ec2-user@<PUBLIC_IP>
```

### Step 4: Run the Setup Script

Either copy the setup script or run the commands manually:

**Option A: Copy and run the script**

```bash
# From your local machine, copy files to EC2
scp -i your-key.pem server.py ec2-user@<PUBLIC_IP>:~/aws-mcp-server/
scp -i your-key.pem ec2-setup.sh ec2-user@<PUBLIC_IP>:~/

# On EC2
chmod +x ec2-setup.sh
./ec2-setup.sh
```

**Option B: Manual setup on EC2**

```bash
# Update system
sudo yum update -y
sudo yum install -y python3.11 python3.11-pip git

# Create project
mkdir -p ~/aws-mcp-server
cd ~/aws-mcp-server

# Setup Python
python3.11 -m venv venv
source venv/bin/activate
pip install mcp boto3 python-dotenv uvicorn starlette

# Create .env
cat > .env << 'EOF'
AWS_REGION=us-east-1
MCP_TRANSPORT=sse
EOF
```

### Step 5: Copy the Server Code

```bash
# From your local machine
scp -i your-key.pem server.py ec2-user@<PUBLIC_IP>:~/aws-mcp-server/
```

### Step 6: Use IAM Role Instead of Keys (Best Practice)

Instead of putting AWS keys on the EC2 instance, attach an IAM Role:

1. Go to **IAM** → **Roles** → **Create role**
2. Trusted entity: **AWS service** → **EC2**
3. Attach policies: **AmazonEC2FullAccess**, **AmazonS3ReadOnlyAccess**
4. Name: `mcp-server-role`
5. Go to **EC2 Console** → Select your instance → **Actions** → **Security** → **Modify IAM role**
6. Select `mcp-server-role` → **Update IAM role**

Now the server uses the IAM role automatically  - no keys needed on the instance.

### Step 7: Start the MCP Server on EC2

```bash
cd ~/aws-mcp-server
source venv/bin/activate
python server.py
```

You should see:

```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8080
```

### Step 8: Run as a Background Service (Stay Running)

To keep the server running after you disconnect from SSH:

**Quick way (screen):**

```bash
screen -S mcp
cd ~/aws-mcp-server
source venv/bin/activate
python server.py
# Press Ctrl+A then D to detach
# Reconnect later: screen -r mcp
```

**Production way (systemd):**

```bash
# Copy the service file
sudo cp systemd-service.conf /etc/systemd/system/aws-mcp-server.service

# Enable and start
sudo systemctl daemon-reload
sudo systemctl enable aws-mcp-server
sudo systemctl start aws-mcp-server

# Check status
sudo systemctl status aws-mcp-server

# View logs
sudo journalctl -u aws-mcp-server -f
```

### Step 9: Test the Remote Server

From your local machine, verify the server is reachable:

```bash
curl http://<EC2_PUBLIC_IP>:8080/sse
```

You should see an SSE stream starting (event data flowing).

---

## Part C: Connect Claude Desktop to the Remote EC2 Server

This is the final piece  - connecting Claude Desktop on your laptop to the MCP server running on EC2.

### Using `mcp-remote` Proxy

Claude Desktop's built-in MCP client uses `stdio` transport. To connect to a remote SSE server, use the `mcp-remote` bridge:

```bash
# Install on your local machine
npm install -g mcp-remote
```

Edit `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "aws-remote": {
      "command": "npx",
      "args": [
        "mcp-remote",
        "http://<EC2_PUBLIC_IP>:8080/sse"
      ]
    }
  }
}
```

Replace `<EC2_PUBLIC_IP>` with your actual EC2 public IP.

Restart Claude Desktop. You'll see the AWS tools in the hammer (🔨) menu.

### Try These Prompts

Now Claude Desktop on your laptop is controlling AWS through the EC2 server:

```
"List all my EC2 instances"

"Create a new EC2 instance called web-server with t2.micro"

"What security groups do I have? Create a new one called web-sg that allows HTTP port 80"

"Show me details about instance i-0abc123..."

"Stop the instance called test-server"

"What S3 buckets do I have?"

"Show me the objects in my-data-bucket"

"What AWS account am I using?"
```

---

## Part D: Production Hardening (Optional)

### Add HTTPS with Nginx

For production, put Nginx in front with SSL:

```bash
# Install Nginx
sudo yum install -y nginx

# Copy the config
sudo cp nginx-proxy.conf /etc/nginx/conf.d/aws-mcp-server.conf
sudo nginx -t
sudo systemctl start nginx

# Add SSL with Let's Encrypt (if you have a domain)
sudo yum install -y certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

Update Claude Desktop config to use HTTPS:

```json
{
  "mcpServers": {
    "aws-remote": {
      "command": "npx",
      "args": [
        "mcp-remote",
        "https://your-domain.com/sse"
      ]
    }
  }
}
```

### Add API Key Authentication

Add a simple API key check to the server. Create `server_auth.py`:

```python
import os
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Mount

API_KEY = os.getenv("MCP_API_KEY", "change-me-to-a-real-key")

class APIKeyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith(f"Bearer {API_KEY}"):
            return JSONResponse({"error": "Unauthorized"}, status_code=401)
        return await call_next(request)

# Import your existing mcp server
from server import mcp

app = Starlette(
    routes=[Mount("/mcp", app=mcp.sse_app())],
    middleware=[Middleware(APIKeyMiddleware)]
)

# Run: uvicorn server_auth:app --host 0.0.0.0 --port 8080
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `NoCredentialsError` | Run `aws configure` or set credentials in `.env` |
| `UnauthorizedOperation` on EC2 | Your IAM user/role needs `AmazonEC2FullAccess` policy |
| Can't connect from Claude Desktop | Check EC2 security group allows port 8080 from your IP |
| `Connection refused` on port 8080 | Make sure `MCP_TRANSPORT=sse` in `.env` and the server is running |
| `mcp-remote` not found | Run `npm install -g mcp-remote` on your local machine |
| Instance creation fails | Check your region's vCPU limits in the EC2 Service Quotas dashboard |
| SSE stream disconnects | Check Nginx proxy_read_timeout is set high (86400) |

---

## Files

```
lab4-aws-cloud-mcp/
├── README.md                  # This file
├── server.py                  # AWS MCP server (15 tools + 1 resource)
├── requirements.txt           # Python dependencies
├── .env.example               # Template for AWS credentials
├── ec2-setup.sh               # Automated EC2 instance setup script
├── systemd-service.conf       # systemd service file (keep server running)
└── nginx-proxy.conf           # Nginx reverse proxy config (HTTPS)
```

## Cost Warning

> **Important:** This lab creates real AWS resources that cost money.
> - `t2.micro` instances are free-tier eligible (750 hours/month for 12 months)
> - Always terminate instances you don't need: `"Terminate instance i-0abc123..."`
> - Use `"List all my EC2 instances"` regularly to check what's running
> - Set up billing alerts in AWS Console → Billing → Budgets
