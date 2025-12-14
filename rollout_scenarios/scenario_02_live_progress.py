"""
Scenario 2: Live Progress

Demonstrates real-time percentComplete updates.

Creates:
- 1 new rollout in eastus
- 5 steps that complete one by one over time

Purpose: Show percentComplete incrementing in real-time (20% → 40% → 60% → 80% → 100%)
Demo Query: Query 1 (Active Rollouts Dashboard)

NOTE: This scenario generates events over time. Run this AFTER scenario_01_baseline
      has already populated the graph (wait 8+ minutes after baseline ingestion).

      Then ingest these events with delays:
      - Send all "start" events (rollout + first step)
      - Wait 8 minutes (for Kusto → Parquet → Drasi)
      - Observe percentComplete = 20%
      - Send next step completion
      - Wait 8 minutes
      - Observe percentComplete = 40%
      - Repeat...

      Alternatively, send all events at once and observe the final state.
"""

from datetime import datetime, timedelta
from .base import RolloutEventBuilder as Builder


def generate_events() -> list[dict]:
    """
    Generate live progress events.

    All events for a single rollout progressing through 5 steps.

    Returns:
        List of RolloutEvents dicts
    """
    events = []
    base_time = datetime.utcnow()

    rollout_id = Builder.generate_id()
    region = "eastus"
    service = "Storage"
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

    # 5 steps completing sequentially
    steps = ["HealthCheck", "PreRequisites", "DeployConfig", "RolloutBinaries", "RunTests"]
    current_time = start_time + timedelta(minutes=1)

    for i, step_name in enumerate(steps):
        step_start = current_time
        step_end = step_start + timedelta(minutes=3)  # Each step takes 3 minutes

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

        current_time = step_end + timedelta(seconds=30)

    # Rollout succeeded
    rollout_end_time = current_time
    events.append(Builder.build_rollout_completed(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        rollout_status="Succeeded",
        rollout_start_time=start_time,
        rollout_end_time=rollout_end_time,
        event_timestamp=rollout_end_time,
    ))

    return events


def get_description() -> str:
    """Get scenario description"""
    return """
Scenario 2: Live Progress

Demonstrates real-time percentComplete updates.

Creates:
- 1 new rollout with 5 steps completing sequentially

Purpose: Show Query 1 (Active Rollouts) percentComplete incrementing:
  20% → 40% → 60% → 80% → 100% → (rollout disappears from "Running" query)

Demo Query: Query 1 (Active Rollouts Dashboard)

NOTE: For best live demo, send events with 8-minute delays between each step.
      Or send all at once to see final 100% state.
    """.strip()
