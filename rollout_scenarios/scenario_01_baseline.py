"""
Scenario 1: Baseline State

Establishes initial graph state for queries.

Creates:
- 3 completed rollouts (Succeeded)
- 2 running rollouts (1 at 60% progress, 1 at 30% progress)
- 1 failed rollout
- 1 pending rollout

Total: 7 rollouts across US regions

Purpose: Provides baseline data for all queries to demonstrate.
Demo Queries: 1 (Active Rollouts), 2 (Failed Steps), 3 (Regional Health)
"""

from datetime import datetime, timedelta
import random
from .base import RolloutEventBuilder as Builder


def generate_events() -> list[dict]:
    """
    Generate baseline state events.

    Returns:
        List of RolloutEvents dicts
    """
    events = []
    base_time = datetime.utcnow()

    # Helper to pick random region and service group
    def random_region():
        return random.choice(Builder.US_REGIONS)

    def random_service():
        return random.choice(Builder.SERVICE_GROUPS)

    # === 1. Three Completed Rollouts (Succeeded) ===

    for i in range(3):
        rollout_id = Builder.generate_id()
        region = random_region()
        service = random_service()
        rollout_name = f"{service}-Upgrade-{region}-{random.randint(1000, 9999)}"
        start_time = base_time - timedelta(hours=random.randint(1, 24))
        end_time = start_time + timedelta(minutes=random.randint(15, 60))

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

        # All steps succeeded
        steps = random.sample(Builder.STEP_NAMES, k=random.randint(3, 5))
        current_time = start_time + timedelta(minutes=1)

        for step_name in steps:
            step_start = current_time
            step_end = step_start + timedelta(minutes=random.randint(2, 10))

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

            current_time = step_end

        # Rollout succeeded
        events.append(Builder.build_rollout_completed(
            rollout_id=rollout_id,
            rollout_name=rollout_name,
            service_group=service,
            region=region,
            rollout_status="Succeeded",
            rollout_start_time=start_time,
            rollout_end_time=end_time,
            event_timestamp=end_time,
        ))

    # === 2. Running Rollout at 60% Progress (3/5 steps complete) ===

    rollout_id = Builder.generate_id()
    region = random_region()
    service = random_service()
    rollout_name = f"{service}-Upgrade-{region}-{random.randint(1000, 9999)}"
    start_time = base_time - timedelta(minutes=15)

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

    # 3 of 5 steps completed
    steps = ["HealthCheck", "PreRequisites", "DeployConfig", "RolloutBinaries", "RunTests"]
    current_time = start_time + timedelta(minutes=1)

    for i, step_name in enumerate(steps[:3]):  # First 3 succeeded
        step_start = current_time
        step_end = step_start + timedelta(minutes=random.randint(2, 5))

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

    # 4th step currently running
    step_start = current_time
    events.append(Builder.build_step_event(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        rollout_start_time=start_time,
        step_name=steps[3],
        step_status="Running",
        event_timestamp=step_start,
        step_start_time=step_start,
    ))

    # === 3. Running Rollout at 30% Progress (1/3 steps complete) ===

    rollout_id = Builder.generate_id()
    region = random_region()
    service = random_service()
    rollout_name = f"{service}-Upgrade-{region}-{random.randint(1000, 9999)}"
    start_time = base_time - timedelta(minutes=8)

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

    # 1 of 3 steps completed
    steps = ["HealthCheck", "PreRequisites", "DeployConfig"]
    step_start = start_time + timedelta(minutes=1)
    step_end = step_start + timedelta(minutes=3)

    # First step succeeded
    events.append(Builder.build_step_event(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        rollout_start_time=start_time,
        step_name=steps[0],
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
        step_name=steps[0],
        step_status="Succeeded",
        event_timestamp=step_end,
        step_start_time=step_start,
        step_end_time=step_end,
    ))

    # Second step currently running
    step_start = step_end + timedelta(seconds=30)
    events.append(Builder.build_step_event(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        rollout_start_time=start_time,
        step_name=steps[1],
        step_status="Running",
        event_timestamp=step_start,
        step_start_time=step_start,
    ))

    # === 4. Failed Rollout ===

    rollout_id = Builder.generate_id()
    region = random_region()
    service = random_service()
    rollout_name = f"{service}-Upgrade-{region}-{random.randint(1000, 9999)}"
    start_time = base_time - timedelta(hours=2)
    end_time = start_time + timedelta(minutes=25)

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

    # First 2 steps succeeded
    steps = ["HealthCheck", "PreRequisites", "DeployConfig"]
    current_time = start_time + timedelta(minutes=1)

    for step_name in steps[:2]:
        step_start = current_time
        step_end = step_start + timedelta(minutes=random.randint(3, 7))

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

    # Third step failed
    step_start = current_time
    step_end = step_start + timedelta(minutes=5)

    events.append(Builder.build_step_event(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        rollout_start_time=start_time,
        step_name=steps[2],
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
        step_name=steps[2],
        step_status="Failed",
        event_timestamp=step_end,
        step_start_time=step_start,
        step_end_time=step_end,
    ))

    # Rollout failed
    events.append(Builder.build_rollout_completed(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        rollout_status="Failed",
        rollout_start_time=start_time,
        rollout_end_time=end_time,
        event_timestamp=end_time,
    ))

    # === 5. Pending Rollout ===

    rollout_id = Builder.generate_id()
    region = random_region()
    service = random_service()
    rollout_name = f"{service}-Upgrade-{region}-{random.randint(1000, 9999)}"
    start_time = base_time - timedelta(minutes=2)

    # Rollout started (still pending, no steps yet)
    events.append(Builder.build_rollout_started(
        rollout_id=rollout_id,
        rollout_name=rollout_name,
        service_group=service,
        region=region,
        event_timestamp=start_time,
        rollout_start_time=start_time,
    ))

    return events


def get_description() -> str:
    """Get scenario description"""
    return """
Scenario 1: Baseline State

Establishes initial graph with:
- 3 completed rollouts (Succeeded)
- 2 running rollouts (60% and 30% progress)
- 1 failed rollout
- 1 pending rollout

Total: 7 rollouts across US regions

Purpose: Provides baseline data for all queries.
Demo Queries: 1 (Active Rollouts), 2 (Failed Steps), 3 (Regional Health)

NOTE: Wait ~8 minutes after ingestion for data to flow through Kusto → Parquet → Drasi.
    """.strip()
