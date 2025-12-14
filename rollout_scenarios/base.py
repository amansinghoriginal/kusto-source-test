"""
Base utilities for RolloutEvents scenario generation.

Provides helper class for building event dicts and ingestion utilities.
"""

import json
import io
import uuid
from datetime import datetime, timedelta
from typing import Optional, List
from azure.kusto.data import DataFormat
from azure.kusto.ingest import QueuedIngestClient, IngestionProperties


class RolloutEventBuilder:
    """
    Helper for building RolloutEvents dicts.

    Simplifies creation of event rows matching the RolloutEvents schema.
    Each event represents a SNAPSHOT of rollout state at a point in time.
    """

    # Azure region constants
    US_REGIONS = ["eastus", "eastus2", "westus", "westus2", "centralus", "northcentralus", "southcentralus"]
    NON_US_REGIONS = ["westeurope", "northeurope", "uksouth", "australiaeast"]

    # Service groups
    SERVICE_GROUPS = ["Storage", "Compute", "Network", "Database", "Security", "Analytics"]

    # Status values
    ROLLOUT_STATUSES = ["Pending", "Running", "Succeeded", "Failed", "Cancelled"]
    STEP_STATUSES = ["Running", "Succeeded", "Failed"]

    # Common step names
    STEP_NAMES = [
        "HealthCheck",
        "PreRequisites",
        "DeployConfig",
        "RolloutBinaries",
        "RunTests",
        "ValidateMetrics",
        "Cleanup"
    ]

    @staticmethod
    def generate_id(prefix: str = "rollout") -> str:
        """Generate unique ID"""
        return f"{prefix}-{uuid.uuid4().hex[:8]}"

    @staticmethod
    def to_epoch_millis(dt: datetime) -> int:
        """Convert datetime to epoch milliseconds"""
        return int(dt.timestamp() * 1000)

    @staticmethod
    def build_event(
        rollout_id: str,
        rollout_name: str,
        rollout_status: str,
        service_group: str,
        region: str,
        event_timestamp: Optional[datetime] = None,
        rollout_start_time: Optional[datetime] = None,
        rollout_end_time: Optional[datetime] = None,
        step_name: Optional[str] = None,
        step_status: Optional[str] = None,
        step_start_time: Optional[datetime] = None,
        step_end_time: Optional[datetime] = None,
    ) -> dict:
        """
        Build a RolloutEvents row.

        Args:
            rollout_id: Unique rollout identifier
            rollout_name: Human-readable rollout name
            rollout_status: Pending, Running, Succeeded, Failed, Cancelled
            service_group: Storage, Compute, Network, etc.
            region: Azure region (eastus, westus2, etc.)
            event_timestamp: When this event occurred (defaults to now)
            rollout_start_time: When rollout started (nullable)
            rollout_end_time: When rollout ended (nullable)
            step_name: Step name if present (nullable)
            step_status: Step status if present (nullable)
            step_start_time: Step start time (nullable)
            step_end_time: Step end time (nullable)

        Returns:
            Dict matching RolloutEvents schema
        """
        if event_timestamp is None:
            event_timestamp = datetime.utcnow()

        return {
            "EventTimestamp": event_timestamp.isoformat() + 'Z',  # Fixed: Use ISO string, not epoch millis
            "RolloutId": rollout_id,
            "RolloutName": rollout_name,
            "RolloutStatus": rollout_status,
            "RolloutStartTime": rollout_start_time.isoformat() + 'Z' if rollout_start_time else None,
            "RolloutEndTime": rollout_end_time.isoformat() + 'Z' if rollout_end_time else None,
            "ServiceGroup": service_group,
            "Region": region,
            "StepName": step_name,
            "StepStatus": step_status,
            "StepStartTime": step_start_time.isoformat() + 'Z' if step_start_time else None,
            "StepEndTime": step_end_time.isoformat() + 'Z' if step_end_time else None,
        }

    @staticmethod
    def build_rollout_started(
        rollout_id: str,
        rollout_name: str,
        service_group: str,
        region: str,
        event_timestamp: Optional[datetime] = None,
        rollout_start_time: Optional[datetime] = None,
    ) -> dict:
        """
        Build event for rollout starting.

        Status = Pending, no steps yet.
        """
        if event_timestamp is None:
            event_timestamp = datetime.utcnow()
        if rollout_start_time is None:
            rollout_start_time = event_timestamp

        return RolloutEventBuilder.build_event(
            rollout_id=rollout_id,
            rollout_name=rollout_name,
            rollout_status="Pending",
            service_group=service_group,
            region=region,
            event_timestamp=event_timestamp,
            rollout_start_time=rollout_start_time,
        )

    @staticmethod
    def build_rollout_running(
        rollout_id: str,
        rollout_name: str,
        service_group: str,
        region: str,
        rollout_start_time: datetime,
        event_timestamp: Optional[datetime] = None,
    ) -> dict:
        """
        Build event for rollout transitioning to Running.

        Status = Running, no specific step.
        """
        if event_timestamp is None:
            event_timestamp = datetime.utcnow()

        return RolloutEventBuilder.build_event(
            rollout_id=rollout_id,
            rollout_name=rollout_name,
            rollout_status="Running",
            service_group=service_group,
            region=region,
            event_timestamp=event_timestamp,
            rollout_start_time=rollout_start_time,
        )

    @staticmethod
    def build_step_event(
        rollout_id: str,
        rollout_name: str,
        service_group: str,
        region: str,
        rollout_start_time: datetime,
        step_name: str,
        step_status: str,
        event_timestamp: Optional[datetime] = None,
        step_start_time: Optional[datetime] = None,
        step_end_time: Optional[datetime] = None,
    ) -> dict:
        """
        Build event for step execution.

        Rollout status = Running, includes step details.
        """
        if event_timestamp is None:
            event_timestamp = datetime.utcnow()

        return RolloutEventBuilder.build_event(
            rollout_id=rollout_id,
            rollout_name=rollout_name,
            rollout_status="Running",
            service_group=service_group,
            region=region,
            event_timestamp=event_timestamp,
            rollout_start_time=rollout_start_time,
            step_name=step_name,
            step_status=step_status,
            step_start_time=step_start_time,
            step_end_time=step_end_time,
        )

    @staticmethod
    def build_rollout_completed(
        rollout_id: str,
        rollout_name: str,
        service_group: str,
        region: str,
        rollout_status: str,  # Succeeded or Failed
        rollout_start_time: datetime,
        rollout_end_time: Optional[datetime] = None,
        event_timestamp: Optional[datetime] = None,
    ) -> dict:
        """
        Build event for rollout completion.

        Status = Succeeded/Failed, no active step.
        """
        if event_timestamp is None:
            event_timestamp = datetime.utcnow()
        if rollout_end_time is None:
            rollout_end_time = event_timestamp

        return RolloutEventBuilder.build_event(
            rollout_id=rollout_id,
            rollout_name=rollout_name,
            rollout_status=rollout_status,
            service_group=service_group,
            region=region,
            event_timestamp=event_timestamp,
            rollout_start_time=rollout_start_time,
            rollout_end_time=rollout_end_time,
        )


def ingest_events(
    events: List[dict],
    ingest_client: QueuedIngestClient,
    database_name: str,
    table_name: str = "RolloutEvents"
) -> int:
    """
    Ingest events to Kusto.

    Args:
        events: List of event dicts
        ingest_client: Kusto ingest client
        database_name: Target database
        table_name: Target table (default: RolloutEvents)

    Returns:
        Number of events ingested
    """
    props = IngestionProperties(database=database_name, table=table_name, data_format=DataFormat.JSON)

    count = 0
    for event in events:
        json_data = json.dumps(event)
        ingest_client.ingest_from_stream(io.StringIO(json_data), ingestion_properties=props)
        count += 1

    return count


def print_event_summary(event: dict, icon: str = "✓"):
    """
    Print a formatted event summary.

    Args:
        event: Event dict
        icon: Icon to display
    """
    rollout_status = event['RolloutStatus']
    step_info = f"Step: {event['StepName']} ({event['StepStatus']})" if event['StepName'] else "No step"
    region = event['Region']

    print(f"  {icon} Status={rollout_status:10s} | {step_info:40s} | Region: {region}")
