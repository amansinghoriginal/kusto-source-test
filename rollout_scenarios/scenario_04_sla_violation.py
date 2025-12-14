"""
Scenario 4: SLA Violation

Demonstrates drasi.trueLater for time-based alerting.

Creates:
- 1 rollout that started 11 minutes ago (still running)

Purpose: Show Query 5 (Long-Running Rollouts) using drasi.trueLater.
Demo Query: Query 5 (SLA Violation)

The query uses:
  WHERE drasi.trueLater(true, datetime(r.startTime) + duration({minutes: 10}))

This means the rollout appears in results EXACTLY 10 minutes after starting.

By creating a rollout that started 11 minutes ago, it should appear
in the SLA violation query ~8 minutes after ingestion (once Kusto → Parquet → Drasi).

NOTE: The drasi.trueLater function is event-driven. It schedules a future
      re-evaluation at exactly startTime + 10 minutes. No polling!
"""

from datetime import datetime, timedelta
from .base import RolloutEventBuilder as Builder


def generate_events() -> list[dict]:
    """
    Generate SLA violation events.

    Creates a rollout that started 11 minutes ago (still running).

    Returns:
        List of RolloutEvents dicts
    """
    events = []
    base_time = datetime.utcnow()

    # Rollout started 11 minutes ago (exceeds 10-minute SLA)
    rollout_id = Builder.generate_id()
    region = "centralus"
    service = "Database"
    rollout_name = f"{service}-Upgrade-{region}-SLA-VIOLATION"
    start_time = base_time - timedelta(minutes=11)

    # Rollout started (11 minutes ago)
    events.append(Builder.build_rollout_started(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        event_timestamp=start_time,
        rollout_start_time=start_time,
    ))

    # Rollout running (still running now)
    events.append(Builder.build_rollout_running(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        rollout_start_time=start_time,
        event_timestamp=start_time + timedelta(seconds=30),
    ))

    # First step succeeded (took 5 minutes)
    step_start = start_time + timedelta(minutes=1)
    step_end = step_start + timedelta(minutes=5)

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

    # Second step currently running (started 4 minutes ago, still running)
    step_start = step_end + timedelta(seconds=30)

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

    return events


def get_description() -> str:
    """Get scenario description"""
    return """
Scenario 4: SLA Violation

Demonstrates drasi.trueLater for time-based alerting.

Creates:
- 1 rollout that started 11 minutes ago (still running)
- First step succeeded (took 5 minutes)
- Second step currently running (started 4 minutes ago)

Purpose: Show Query 5 (Long-Running Rollouts) using drasi.trueLater:

  MATCH (r:Rollout)
  WHERE r.status = 'Running'
    AND r.startTime IS NOT NULL
    AND drasi.trueLater(true, datetime(r.startTime) + duration({minutes: 10}))
  RETURN r.name, r.serviceGroup, r.region, r.startTime

Demo Query: Query 5 (SLA Violation)

Expected Result (after ~8 min):
  rollout                           | serviceGroup | region    | startTime
  Database-Upgrade-centralus-SLA... | Database     | centralus | <11 min ago>

NOTE: The drasi.trueLater function schedules a future event. No constant polling!
      The rollout appears in results EXACTLY 10 minutes after starting.
    """.strip()
