"""
Scenario 3: Failure Alert

Demonstrates instant alerting on step failures.

Creates:
- 1 new rollout in westus2
- First 2 steps succeed
- Third step fails

Purpose: Show Query 2 (Failed Steps Alert) triggering when a step fails.
Demo Query: Query 2 (Failed Steps Alert)

NOTE: The failed step and rollout should appear in the alert query
      ~8 minutes after ingestion.
"""

from datetime import datetime, timedelta
from .base import RolloutEventBuilder as Builder


def generate_events() -> list[dict]:
    """
    Generate failure alert events.

    Rollout with 2 successful steps, then 1 failed step.

    Returns:
        List of RolloutEvents dicts
    """
    events = []
    base_time = datetime.utcnow()

    rollout_id = Builder.generate_id()
    region = "westus2"
    service = "Compute"
    rollout_name = f"{service}-Upgrade-{region}-{base_time.strftime('%H%M')}"
    start_time = base_time

    # Rollout started
    events.append(Builder.build_rollout_started(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        event_timestamp=start_time,
        rollout_start_time=start_time,
    ))

    # Rollout running
    events.append(Builder.build_rollout_running(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        rollout_start_time=start_time,
        event_timestamp=start_time + timedelta(seconds=30),
    ))

    # Step 1: HealthCheck (succeeds)
    current_time = start_time + timedelta(minutes=1)
    step_start = current_time
    step_end = step_start + timedelta(minutes=2)

    events.append(Builder.build_step_event(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        rollout_start_time=start_time,
        step_name="HealthCheck",
        step_status="Running",
        event_timestamp=step_start,
        step_start_time=step_start,
    ))

    events.append(Builder.build_step_event(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        rollout_start_time=start_time,
        step_name="HealthCheck",
        step_status="Succeeded",
        event_timestamp=step_end,
        step_start_time=step_start,
        step_end_time=step_end,
    ))

    # Step 2: PreRequisites (succeeds)
    current_time = step_end + timedelta(seconds=30)
    step_start = current_time
    step_end = step_start + timedelta(minutes=3)

    events.append(Builder.build_step_event(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        rollout_start_time=start_time,
        step_name="PreRequisites",
        step_status="Running",
        event_timestamp=step_start,
        step_start_time=step_start,
    ))

    events.append(Builder.build_step_event(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        rollout_start_time=start_time,
        step_name="PreRequisites",
        step_status="Succeeded",
        event_timestamp=step_end,
        step_start_time=step_start,
        step_end_time=step_end,
    ))

    # Step 3: DeployConfig (FAILS)
    current_time = step_end + timedelta(seconds=30)
    step_start = current_time
    step_end = step_start + timedelta(minutes=4)

    events.append(Builder.build_step_event(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        rollout_start_time=start_time,
        step_name="DeployConfig",
        step_status="Running",
        event_timestamp=step_start,
        step_start_time=step_start,
    ))

    events.append(Builder.build_step_event(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        rollout_start_time=start_time,
        step_name="DeployConfig",
        step_status="Failed",
        event_timestamp=step_end,
        step_start_time=step_start,
        step_end_time=step_end,
    ))

    # Rollout failed
    rollout_end_time = step_end + timedelta(seconds=30)
    events.append(Builder.build_rollout_completed(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        rollout_status="Failed",
        rollout_start_time=start_time,
        rollout_end_time=rollout_end_time,
        event_timestamp=rollout_end_time,
    ))

    return events


def get_description() -> str:
    """Get scenario description"""
    return """
Scenario 3: Failure Alert

Demonstrates instant alerting on step failures.

Creates:
- 1 rollout in westus2
- Step 1 (HealthCheck) succeeds
- Step 2 (PreRequisites) succeeds
- Step 3 (DeployConfig) FAILS
- Rollout status changes to Failed

Purpose: Show Query 2 (Failed Steps Alert) triggering.

Demo Query: Query 2 (Failed Steps Alert)

Expected Result:
  rollout            | serviceGroup | region  | failedStep   | failureTime | rolloutStatus
  Compute-Upgrade-.. | Compute      | westus2 | DeployConfig | <timestamp> | Failed
    """.strip()
