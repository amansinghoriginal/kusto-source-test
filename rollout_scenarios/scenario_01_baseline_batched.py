"""
Scenario 1: Baseline State (Batched)

Generates events in 4 chronologically-ordered batches for sequential ingestion.
Batches are separated by 10-minute gaps to ensure sequential Parquet processing.

Batch 1 (T-70 to T-50): 3 completed rollouts
Batch 2 (T-45 to T-30): 1 failed rollout
Batch 3 (T-25 to T-12): 1 long-running rollout (SLA alert)
Batch 4 (T-8 to T-1): 2 active rollouts (low progress + pending)
"""

from datetime import datetime, timedelta
from typing import Optional, List, Dict
import random
from .base import RolloutEventBuilder as Builder


def _build_rollout_with_steps(
    rollout_id: str,
    rollout_name: str,
    service: str,
    region: str,
    start_time: datetime,
    steps: List[str],
    end_status: str = "Succeeded",
    end_time: Optional[datetime] = None,
    failed_step_index: Optional[int] = None,
    incomplete_step_index: Optional[int] = None
) -> List[Dict]:
    """Helper to build a complete rollout with steps"""
    events = []

    # Rollout started & running
    events.append(Builder.build_rollout_started(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        event_timestamp=start_time,
        rollout_start_time=start_time,
    ))

    events.append(Builder.build_rollout_running(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        rollout_start_time=start_time,
        event_timestamp=start_time + timedelta(seconds=30),
    ))

    # Process steps
    current_time = start_time + timedelta(minutes=1)
    for i, step_name in enumerate(steps):
        step_start = current_time
        step_duration = random.randint(2, 4)
        step_end = step_start + timedelta(minutes=step_duration)

        # Step running
        events.append(Builder.build_step_event(
            rollout_id=rollout_id,
            rollout_name=rollout_name,
            service_group=service,
            region=region,
            rollout_start_time=start_time,
            step_name=step_name,
            step_status="Running",
            event_timestamp=step_start,
            step_start_time=step_start,
        ))

        # Check if this step should fail or be incomplete
        if failed_step_index is not None and i == failed_step_index:
            # Step failed
            events.append(Builder.build_step_event(
                rollout_id=rollout_id,
                rollout_name=rollout_name,
                service_group=service,
                region=region,
                rollout_start_time=start_time,
                step_name=step_name,
                step_status="Failed",
                event_timestamp=step_end,
                step_start_time=step_start,
                step_end_time=step_end,
            ))
            break  # Stop processing further steps
        elif incomplete_step_index is not None and i == incomplete_step_index:
            # Leave step running (don't add completion event)
            break
        else:
            # Step succeeded
            events.append(Builder.build_step_event(
                rollout_id=rollout_id,
                rollout_name=rollout_name,
                service_group=service,
                region=region,
                rollout_start_time=start_time,
                step_name=step_name,
                step_status="Succeeded",
                event_timestamp=step_end,
                step_start_time=step_start,
                step_end_time=step_end,
            ))

        current_time = step_end

    # Rollout completion (if not still running)
    if end_status != "Running":
        if end_time is None:
            end_time = current_time
        events.append(Builder.build_rollout_completed(
            rollout_id=rollout_id,
            rollout_name=rollout_name,
            service_group=service,
            region=region,
            rollout_status=end_status,
            rollout_start_time=start_time,
            rollout_end_time=end_time,
            event_timestamp=end_time,
        ))

    return events


def generate_batched_events() -> Dict:
    """
    Generate events in 4 chronologically-ordered batches.

    Returns:
        Dict with keys 'batch1', 'batch2', 'batch3', 'batch4'
    """
    base_time = datetime.utcnow()

    # === BATCH 1: Completed Rollouts (T-70 to T-50) ===
    batch1 = []

    # Completed Rollout 1
    batch1.extend(_build_rollout_with_steps(
        rollout_id=Builder.generate_id("rollout"),
        rollout_name="Network-Upgrade-eastus-" + str(random.randint(1000, 9999)),
        service="Network",
        region="eastus",
        start_time=base_time - timedelta(minutes=70),
        steps=["HealthCheck", "PreRequisites", "DeployConfig", "RolloutBinaries"],
        end_status="Succeeded",
        end_time=base_time - timedelta(minutes=55)
    ))

    # Completed Rollout 2
    batch1.extend(_build_rollout_with_steps(
        rollout_id=Builder.generate_id("rollout"),
        rollout_name="Compute-Upgrade-westus-" + str(random.randint(1000, 9999)),
        service="Compute",
        region="westus",
        start_time=base_time - timedelta(minutes=65),
        steps=["HealthCheck", "ValidateMetrics", "Cleanup"],
        end_status="Succeeded",
        end_time=base_time - timedelta(minutes=52)
    ))

    # Completed Rollout 3
    batch1.extend(_build_rollout_with_steps(
        rollout_id=Builder.generate_id("rollout"),
        rollout_name="Database-Upgrade-centralus-" + str(random.randint(1000, 9999)),
        service="Database",
        region="centralus",
        start_time=base_time - timedelta(minutes=60),
        steps=["PreRequisites", "DeployConfig", "RolloutBinaries", "RunTests", "ValidateMetrics"],
        end_status="Succeeded",
        end_time=base_time - timedelta(minutes=50)
    ))

    # === BATCH 2: Failed Rollout (T-45 to T-30) ===
    batch2 = _build_rollout_with_steps(
        rollout_id=Builder.generate_id("rollout"),
        rollout_name="Analytics-Upgrade-southcentralus-" + str(random.randint(1000, 9999)),
        service="Analytics",
        region="southcentralus",
        start_time=base_time - timedelta(minutes=45),
        steps=["HealthCheck", "PreRequisites", "DeployConfig"],
        end_status="Failed",
        end_time=base_time - timedelta(minutes=30),
        failed_step_index=2  # DeployConfig fails
    )

    # === BATCH 3: Long-Running Rollout (T-25 to T-12) ===
    batch3 = _build_rollout_with_steps(
        rollout_id=Builder.generate_id("rollout"),
        rollout_name="Storage-Upgrade-eastus2-" + str(random.randint(1000, 9999)),
        service="Storage",
        region="eastus2",
        start_time=base_time - timedelta(minutes=25),
        steps=["HealthCheck", "PreRequisites", "DeployConfig", "RolloutBinaries", "ValidateMetrics"],
        end_status="Running",  # Still running
        incomplete_step_index=4  # ValidateMetrics is running
    )

    # === BATCH 4: Active Rollouts (T-8 to T-1) ===
    batch4 = []

    # Active Rollout 1 (low progress)
    batch4.extend(_build_rollout_with_steps(
        rollout_id=Builder.generate_id("rollout"),
        rollout_name="Security-Upgrade-westus2-" + str(random.randint(1000, 9999)),
        service="Security",
        region="westus2",
        start_time=base_time - timedelta(minutes=8),
        steps=["HealthCheck", "PreRequisites", "DeployConfig", "RolloutBinaries", "RunTests", "ValidateMetrics"],
        end_status="Running",
        incomplete_step_index=2  # DeployConfig is running
    ))

    # Pending Rollout
    rollout_id = Builder.generate_id("rollout")
    batch4.append(Builder.build_rollout_started(
        rollout_id=rollout_id,
        rollout_name="Network-Upgrade-northcentralus-" + str(random.randint(1000, 9999)),
        service_group="Network",
        region="northcentralus",
        event_timestamp=base_time - timedelta(minutes=1),
        rollout_start_time=base_time - timedelta(minutes=1),
    ))

    return {
        'batch1': batch1,
        'batch2': batch2,
        'batch3': batch3,
        'batch4': batch4
    }


def get_batched_description() -> str:
    """Get batched scenario description"""
    return """
Scenario 1: Baseline State (Batched)

4 chronologically-ordered batches with 10-minute gaps for sequential processing:

Batch 1 (T-70 to T-50): 3 completed rollouts (Succeeded)
  - Network-Upgrade-eastus: 4 steps, 15 min duration
  - Compute-Upgrade-westus: 3 steps, 13 min duration
  - Database-Upgrade-centralus: 5 steps, 10 min duration

Batch 2 (T-45 to T-30): 1 failed rollout
  - Analytics-Upgrade-southcentralus: 2 succeeded steps, DeployConfig failed

Batch 3 (T-25 to T-12): 1 long-running rollout (triggers SLA alert)
  - Storage-Upgrade-eastus2: 4/5 steps completed (80%), ValidateMetrics running

Batch 4 (T-8 to T-1): 2 active rollouts
  - Security-Upgrade-westus2: 2/6 steps completed (33%), DeployConfig running
  - Network-Upgrade-northcentralus: Pending (no steps yet)

Total: 7 rollouts across 6 regions

Ingestion timeline: 30 minutes (4 batches × 10-min gaps)
    """.strip()
