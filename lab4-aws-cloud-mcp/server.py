"""
AWS Cloud MCP Server  - Manage EC2 instances, S3 buckets, and more via natural language.
Runs on an EC2 instance and exposes tools over HTTP (SSE transport) so Claude Desktop
or any remote MCP client can connect.
"""
import os
import json
import boto3
import uvicorn
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

load_dotenv()

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

ec2_client = boto3.client("ec2", region_name=AWS_REGION)
ec2_resource = boto3.resource("ec2", region_name=AWS_REGION)
s3_client = boto3.client("s3", region_name=AWS_REGION)

mcp = FastMCP(
    "aws-cloud-mcp-server",
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False,
    ),
)

# ─────────────────────────────────────────────
# EC2 TOOLS
# ─────────────────────────────────────────────


@mcp.tool()
def list_ec2_instances(state: str = "all") -> str:
    """List EC2 instances in the configured AWS region.

    Args:
        state: Filter by state  - 'running', 'stopped', 'terminated', or 'all' (default: 'all')
    """
    filters = []
    if state != "all":
        filters.append({"Name": "instance-state-name", "Values": [state]})

    response = ec2_client.describe_instances(Filters=filters)

    instances = []
    for reservation in response["Reservations"]:
        for inst in reservation["Instances"]:
            name = ""
            for tag in inst.get("Tags", []):
                if tag["Key"] == "Name":
                    name = tag["Value"]

            instances.append({
                "instance_id": inst["InstanceId"],
                "name": name,
                "type": inst["InstanceType"],
                "state": inst["State"]["Name"],
                "public_ip": inst.get("PublicIpAddress", "N/A"),
                "private_ip": inst.get("PrivateIpAddress", "N/A"),
                "launch_time": inst["LaunchTime"].isoformat(),
            })

    return json.dumps({
        "region": AWS_REGION,
        "count": len(instances),
        "instances": instances
    }, indent=2)


@mcp.tool()
def create_ec2_instance(
    name: str,
    instance_type: str = "t2.micro",
    ami_id: str = "",
    key_name: str = "",
    security_group_ids: str = "",
    subnet_id: str = "",
) -> str:
    """Create (launch) a new EC2 instance.

    Args:
        name: Name tag for the instance (e.g., 'web-server-prod')
        instance_type: EC2 instance type (default: 't2.micro'  - free tier eligible)
        ami_id: AMI ID to use. Leave empty to auto-select latest Amazon Linux 2023.
        key_name: SSH key pair name. Leave empty for no SSH key.
        security_group_ids: Comma-separated security group IDs. Leave empty for default.
        subnet_id: Subnet ID. Leave empty for default VPC subnet.
    """
    if not ami_id:
        ssm = boto3.client("ssm", region_name=AWS_REGION)
        param = ssm.get_parameter(
            Name="/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-6.1-x86_64"
        )
        ami_id = param["Parameter"]["Value"]

    launch_params = {
        "ImageId": ami_id,
        "InstanceType": instance_type,
        "MinCount": 1,
        "MaxCount": 1,
        "TagSpecifications": [{
            "ResourceType": "instance",
            "Tags": [
                {"Key": "Name", "Value": name},
                {"Key": "CreatedBy", "Value": "MCP-Agent"},
            ]
        }],
    }

    if key_name:
        launch_params["KeyName"] = key_name
    if security_group_ids:
        launch_params["SecurityGroupIds"] = [
            sg.strip() for sg in security_group_ids.split(",")
        ]
    if subnet_id:
        launch_params["SubnetId"] = subnet_id

    response = ec2_client.run_instances(**launch_params)
    instance = response["Instances"][0]

    return json.dumps({
        "success": True,
        "instance_id": instance["InstanceId"],
        "name": name,
        "type": instance["InstanceType"],
        "state": instance["State"]["Name"],
        "ami": instance["ImageId"],
        "message": f"Instance '{name}' is launching. It will be running in ~30 seconds."
    }, indent=2)


@mcp.tool()
def stop_ec2_instance(instance_id: str) -> str:
    """Stop a running EC2 instance.

    Args:
        instance_id: The EC2 instance ID (e.g., 'i-0abc123def456')
    """
    response = ec2_client.stop_instances(InstanceIds=[instance_id])
    state = response["StoppingInstances"][0]

    return json.dumps({
        "success": True,
        "instance_id": instance_id,
        "previous_state": state["PreviousState"]["Name"],
        "current_state": state["CurrentState"]["Name"],
        "message": f"Instance {instance_id} is stopping."
    }, indent=2)


@mcp.tool()
def start_ec2_instance(instance_id: str) -> str:
    """Start a stopped EC2 instance.

    Args:
        instance_id: The EC2 instance ID (e.g., 'i-0abc123def456')
    """
    response = ec2_client.start_instances(InstanceIds=[instance_id])
    state = response["StartingInstances"][0]

    return json.dumps({
        "success": True,
        "instance_id": instance_id,
        "previous_state": state["PreviousState"]["Name"],
        "current_state": state["CurrentState"]["Name"],
        "message": f"Instance {instance_id} is starting."
    }, indent=2)


@mcp.tool()
def terminate_ec2_instance(instance_id: str) -> str:
    """Terminate (permanently delete) an EC2 instance. This action is irreversible.

    Args:
        instance_id: The EC2 instance ID to terminate
    """
    response = ec2_client.terminate_instances(InstanceIds=[instance_id])
    state = response["TerminatingInstances"][0]

    return json.dumps({
        "success": True,
        "instance_id": instance_id,
        "previous_state": state["PreviousState"]["Name"],
        "current_state": state["CurrentState"]["Name"],
        "message": f"Instance {instance_id} is being terminated. This is irreversible."
    }, indent=2)


@mcp.tool()
def get_ec2_instance_details(instance_id: str) -> str:
    """Get detailed information about a specific EC2 instance.

    Args:
        instance_id: The EC2 instance ID
    """
    response = ec2_client.describe_instances(InstanceIds=[instance_id])
    inst = response["Reservations"][0]["Instances"][0]

    name = ""
    tags = {}
    for tag in inst.get("Tags", []):
        tags[tag["Key"]] = tag["Value"]
        if tag["Key"] == "Name":
            name = tag["Value"]

    return json.dumps({
        "instance_id": inst["InstanceId"],
        "name": name,
        "type": inst["InstanceType"],
        "state": inst["State"]["Name"],
        "public_ip": inst.get("PublicIpAddress", "N/A"),
        "private_ip": inst.get("PrivateIpAddress", "N/A"),
        "vpc_id": inst.get("VpcId", "N/A"),
        "subnet_id": inst.get("SubnetId", "N/A"),
        "security_groups": [
            {"id": sg["GroupId"], "name": sg["GroupName"]}
            for sg in inst.get("SecurityGroups", [])
        ],
        "key_name": inst.get("KeyName", "N/A"),
        "ami": inst["ImageId"],
        "launch_time": inst["LaunchTime"].isoformat(),
        "tags": tags,
    }, indent=2)


@mcp.tool()
def list_key_pairs() -> str:
    """List all EC2 key pairs in the region."""
    response = ec2_client.describe_key_pairs()
    pairs = [{
        "name": kp["KeyName"],
        "id": kp.get("KeyPairId", ""),
        "fingerprint": kp["KeyFingerprint"],
        "type": kp.get("KeyType", "unknown"),
    } for kp in response["KeyPairs"]]

    return json.dumps({"region": AWS_REGION, "key_pairs": pairs}, indent=2)


@mcp.tool()
def list_security_groups() -> str:
    """List all security groups in the region."""
    response = ec2_client.describe_security_groups()
    groups = [{
        "id": sg["GroupId"],
        "name": sg["GroupName"],
        "description": sg["Description"],
        "vpc_id": sg.get("VpcId", "N/A"),
        "inbound_rules": len(sg["IpPermissions"]),
        "outbound_rules": len(sg["IpPermissionsEgress"]),
    } for sg in response["SecurityGroups"]]

    return json.dumps({"region": AWS_REGION, "security_groups": groups}, indent=2)


@mcp.tool()
def create_security_group(name: str, description: str, vpc_id: str = "") -> str:
    """Create a new security group.

    Args:
        name: Security group name
        description: Description of the security group
        vpc_id: VPC ID. Leave empty for default VPC.
    """
    params = {"GroupName": name, "Description": description}
    if vpc_id:
        params["VpcId"] = vpc_id

    response = ec2_client.create_security_group(**params)
    group_id = response["GroupId"]

    ec2_client.create_tags(
        Resources=[group_id],
        Tags=[{"Key": "CreatedBy", "Value": "MCP-Agent"}]
    )

    return json.dumps({
        "success": True,
        "group_id": group_id,
        "name": name,
        "message": f"Security group '{name}' created. Add inbound rules to allow traffic."
    }, indent=2)


@mcp.tool()
def add_security_group_rule(
    group_id: str,
    port: int,
    protocol: str = "tcp",
    cidr: str = "0.0.0.0/0",
    description: str = ""
) -> str:
    """Add an inbound rule to a security group.

    Args:
        group_id: Security group ID (e.g., 'sg-0abc123')
        port: Port number to allow (e.g., 22 for SSH, 80 for HTTP, 443 for HTTPS)
        protocol: Protocol  - 'tcp', 'udp', or 'icmp' (default: 'tcp')
        cidr: Allowed IP range in CIDR format (default: '0.0.0.0/0' = all IPs)
        description: Rule description
    """
    ec2_client.authorize_security_group_ingress(
        GroupId=group_id,
        IpPermissions=[{
            "IpProtocol": protocol,
            "FromPort": port,
            "ToPort": port,
            "IpRanges": [{
                "CidrIp": cidr,
                "Description": description or f"Allow port {port}"
            }]
        }]
    )

    return json.dumps({
        "success": True,
        "group_id": group_id,
        "rule": f"Allow {protocol.upper()} port {port} from {cidr}",
    }, indent=2)


# ─────────────────────────────────────────────
# S3 TOOLS
# ─────────────────────────────────────────────


@mcp.tool()
def list_s3_buckets() -> str:
    """List all S3 buckets in the AWS account."""
    response = s3_client.list_buckets()
    buckets = [{
        "name": b["Name"],
        "created": b["CreationDate"].isoformat()
    } for b in response["Buckets"]]

    return json.dumps({"count": len(buckets), "buckets": buckets}, indent=2)


@mcp.tool()
def list_s3_objects(bucket: str, prefix: str = "", max_keys: int = 20) -> str:
    """List objects in an S3 bucket.

    Args:
        bucket: Bucket name
        prefix: Filter by prefix/folder (e.g., 'logs/' or 'data/2024/')
        max_keys: Maximum objects to return (default: 20)
    """
    params = {"Bucket": bucket, "MaxKeys": max_keys}
    if prefix:
        params["Prefix"] = prefix

    response = s3_client.list_objects_v2(**params)
    objects = [{
        "key": obj["Key"],
        "size_bytes": obj["Size"],
        "last_modified": obj["LastModified"].isoformat()
    } for obj in response.get("Contents", [])]

    return json.dumps({
        "bucket": bucket,
        "prefix": prefix,
        "count": len(objects),
        "objects": objects
    }, indent=2)


# ─────────────────────────────────────────────
# COST / ACCOUNT TOOLS
# ─────────────────────────────────────────────


@mcp.tool()
def get_account_id() -> str:
    """Get the current AWS account ID and identity info."""
    sts = boto3.client("sts", region_name=AWS_REGION)
    identity = sts.get_caller_identity()

    return json.dumps({
        "account_id": identity["Account"],
        "arn": identity["Arn"],
        "user_id": identity["UserId"],
        "region": AWS_REGION,
    }, indent=2)


@mcp.tool()
def list_available_regions() -> str:
    """List all available AWS regions."""
    response = ec2_client.describe_regions()
    regions = [{
        "name": r["RegionName"],
        "endpoint": r["Endpoint"]
    } for r in response["Regions"]]

    return json.dumps({"regions": regions}, indent=2)


# ─────────────────────────────────────────────
# RESOURCE: AWS Account Summary
# ─────────────────────────────────────────────


@mcp.resource("aws://account/summary")
def get_account_summary() -> str:
    """Quick summary of AWS resources in the current region."""
    instances = ec2_client.describe_instances()
    running = sum(
        1 for r in instances["Reservations"]
        for i in r["Instances"] if i["State"]["Name"] == "running"
    )
    total = sum(
        1 for r in instances["Reservations"]
        for i in r["Instances"] if i["State"]["Name"] != "terminated"
    )

    buckets = s3_client.list_buckets()

    return json.dumps({
        "region": AWS_REGION,
        "ec2_running": running,
        "ec2_total": total,
        "s3_buckets": len(buckets["Buckets"]),
    }, indent=2)


# ─────────────────────────────────────────────
# SERVER ENTRY POINT
# ─────────────────────────────────────────────

if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "stdio")
    if transport == "sse":
        app = mcp.sse_app()
        uvicorn.run(app, host="0.0.0.0", port=8080)
    else:
        mcp.run(transport="stdio")
