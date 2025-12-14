"""
Scenario 5: Regional Burst

Demonstrates regional aggregation with concurrent rollouts.

Creates:
- 3 rollouts in eastus (2 running, 1 succeeded)
- 2 rollouts in westus2 (1 running, 1 succeeded)
- 1 rollout in centralus (running)

Total: 6 rollouts across 3 US regions

Purpose: Show Query 3 (Regional Rollout Health) with distribution.
Demo Query: Query 3 (Regional Rollout Health)

NOTE: This simulates a wave of concurrent rollouts across multiple regions.
"""

from datetime import datetime, timedelta
import random
from .base import RolloutEventBuilder as Builder


def generate_events() -> list[dict]:
    """
    Generate regional burst events.

    Creates multiple concurrent rollouts across regions.

    Returns:
        List of RolloutEvents dicts
    """
    events = []
    base_time = datetime.utcnow()

    # Helper to create a simple succeeded rollout
    def create_succeeded_rollout(region: str, service: str, minutes_ago: int) -> list[dict]:
        """Create a completed rollout"""
        rollout_events = []
        rollout_id = Builder.generate_id()
        rollout_name = f"{service}-Upgrade-{region}-{random.randint(1000, 9999)}"
        start_time = base_time - timedelta(minutes=minutes_ago)
        end_time = start_time + timedelta(minutes=random.randint(10, 20))

        # Started
        rollout_events.append(Builder.build_rollout_started(
            rollout_id=rollout_id,
            rollout_name=rollout_name,
            service_group=service,
            region=region,
            event_timestamp=start_time,
            rollout_start_time=start_time,
        ))

        # Running
        rollout_events.append(Builder.build_rollout_running(
            rollout_id=rollout_id,
            rollout_name=rollout_name,
            service_group=service,
            region=region,
            rollout_start_time=start_time,
            event_timestamp=start_time + timedelta(seconds=30),
        ))

        # One step succeeded
        step_start = start_time + timedelta(minutes=1)
        step_end = step_start + timedelta(minutes=5)

        rollout_events.append(Builder.build_step_event(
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

        rollout_events.append(Builder.build_step_event(
            rollout_id=rollout_id,
            rollout_name=rollout_name,
            service_group=service,
            region=region,
            rollout_start_time=start_time,
            step_name="DeployConfig",
            step_status="Succeeded",
            event_timestamp=step_end,
            step_start_time=step_start,
            step_end_time=step_end,
        ))

        # Completed
        rollout_events.append(Builder.build_rollout_completed(
            rollout_id=rollout_id,
            rollout_name=rollout_name,
            service_group=service,
            region=region,
            rollout_status="Succeeded",
            rollout_start_time=start_time,
            rollout_end_time=end_time,
            event_timestamp=end_time,
        ))

        return rollout_events

    # Helper to create a running rollout
    def create_running_rollout(region: str, service: str, minutes_ago: int, steps_completed: int = 1) -> list[dict]:
        """Create a running rollout with some completed steps"""
        rollout_events = []
        rollout_id = Builder.generate_id()
        rollout_name = f"{service}-Upgrade-{region}-{random.randint(1000, 9999)}"
        start_time = base_time - timedelta(minutes=minutes_ago)

        # Started
        rollout_events.append(Builder.build_rollout_started(
            rollout_id=rollout_id,
            rollout_name=rollout_name,
            service_group=service,
            region=region,
            event_timestamp=start_time,
            rollout_start_time=start_time,
        ))

        # Running
        rollout_events.append(Builder.build_rollout_running(
            rollout_id=rollout_id,
            rollout_name=rollout_name,
            service_group=service,
            region=region,
            rollout_start_time=start_time,
            event_timestamp=start_time + timedelta(seconds=30),
        ))

        # Some steps completed
        current_time = start_time + timedelta(minutes=1)
        for i in range(steps_completed):
            step_start = current_time
            step_end = step_start + timedelta(minutes=random.randint(2, 5))

            rollout_events.append(Builder.build_step_event(
                rollout_id=rollout_id,
                rollout_name=rollout_name,
                service_group=service,
                region=region,
                rollout_start_time=start_time,
                step_name=Builder.STEP_NAMES[i],
                step_status="Running",
                event_timestamp=step_start,
                step_start_time=step_start,
            ))

            rollout_events.append(Builder.build_step_event(
                rollout_id=rollout_id,
                rollout_name=rollout_name,
                service_group=service,
                region=region,
                rollout_start_time=start_time,
                step_name=Builder.STEP_NAMES[i],
                step_status="Succeeded",
                event_timestamp=step_end,
                step_start_time=step_start,
                step_end_time=step_end,
            ))

            current_time = step_end + timedelta(seconds=30)

        # One step currently running
        step_start = current_time
        rollout_events.append(Builder.build_step_event(
            rollout_id=rollout_id,
            rollout_name=rollout_name,
            service_group=service,
            region=region,
            rollout_start_time=start_time,
            step_name=Builder.STEP_NAMES[steps_completed],
            step_status="Running",
            event_timestamp=step_start,
            step_start_time=step_start,
        ))

        return rollout_events

    # === eastus: 3 rollouts (2 running, 1 succeeded) ===

    # eastus: Running rollout 1
    events.extend(create_running_rollout("eastus", "Storage", minutes_ago=10, steps_completed=2))

    # eastus: Running rollout 2
    events.extend(create_running_rollout("eastus", "Compute", minutes_ago=5, steps_completed=1))

    # eastus: Succeeded rollout
    events.extend(create_succeeded_rollout("eastus", "Network", minutes_ago=30))

    # === westus2: 2 rollouts (1 running, 1 succeeded) ===

    # westus2: Running rollout
    events.extend(create_running_rollout("westus2", "Database", minutes_ago=8, steps_completed=1))

    # westus2: Succeeded rollout
    events.extend(create_succeeded_rollout("westus2", "Security", minutes_ago=45))

    # === centralus: 1 rollout (running) ===

    # centralus: Running rollout
    events.extend(create_running_rollout("centralus", "Analytics", minutes_ago=12, steps_completed=3))

    return events


def get_description() -> str:
    """Get scenario description"""
    return """
Scenario 5: Regional Burst

Demonstrates regional aggregation with concurrent rollouts.

Creates:
- eastus: 3 rollouts (2 running, 1 succeeded)
- westus2: 2 rollouts (1 running, 1 succeeded)
- centralus: 1 rollout (running)

Total: 6 rollouts across 3 US regions

Purpose: Show Query 3 (Regional Rollout Health) with distribution.

Demo Query: Query 3 (Regional Rollout Health)

Expected Result (after ~8 min):
  region    | totalRollouts | running | succeeded | failed | pending
  eastus    | 3             | 2       | 1         | 0      | 0
  westus2   | 2             | 1       | 1         | 0      | 0
  centralus | 1             | 1       | 0         | 0      | 0

NOTE: This simulates a coordinated rollout wave across multiple regions.
    """.strip()
