#!/usr/bin/env python3
"""
RolloutEvents Batched Scenario Runner

Runs scenario_01_baseline in 4 chronologically-ordered batches with 10-minute gaps.
Ensures sequential Parquet file processing with zero race conditions.

Usage:
    python run_rollout_scenario_batched.py
    python run_rollout_scenario_batched.py --gap-minutes 7
    python run_rollout_scenario_batched.py --dry-run
"""

import os
import sys
import time
import argparse
from pathlib import Path
from datetime import datetime, timedelta
from dotenv import load_dotenv
from azure.kusto.data import KustoConnectionStringBuilder
from azure.kusto.ingest import QueuedIngestClient
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeRemainingColumn
from rich import print as rprint

# Add rollout_scenarios to path
sys.path.insert(0, str(Path(__file__).parent))

from rollout_scenarios.scenario_01_baseline_batched import generate_batched_events, get_batched_description
from rollout_scenarios.base import ingest_events, print_event_summary


def run_batched_scenario(
    kusto_uri: str,
    database_name: str,
    gap_minutes: int = 10,
    dry_run: bool = False
):
    """
    Run scenario in batches with time gaps.

    Args:
        kusto_uri: Kusto cluster URI
        database_name: Database name
        gap_minutes: Minutes to wait between batches (default: 10)
        dry_run: If True, only show plan without ingesting
    """
    console = Console()

    # Display header
    console.print()
    console.print(Panel.fit(
        f"[bold]Scenario 1: Baseline (Batched Mode)[/bold]\n\n{get_batched_description()}",
        title="Running Batched Scenario",
        border_style="cyan"
    ))
    console.print()

    # Generate batches
    console.print("[cyan]Generating batched events...[/cyan]")
    batches = generate_batched_events()

    batch_info = [
        ("Batch 1", batches['batch1'], "Completed rollouts (historical)"),
        ("Batch 2", batches['batch2'], "Failed rollout"),
        ("Batch 3", batches['batch3'], "Long-running rollout (SLA alert)"),
        ("Batch 4", batches['batch4'], "Active rollouts (low progress + pending)"),
    ]

    total_events = sum(len(b[1]) for b in batch_info)
    console.print(f"[green]✓[/green] Generated {total_events} events across 4 batches\n")

    # Show batch summary
    table = Table(title="Batch Summary")
    table.add_column("Batch", style="cyan", width=10)
    table.add_column("Events", justify="right", style="magenta")
    table.add_column("Description", style="green")

    for name, events, desc in batch_info:
        table.add_row(name, str(len(events)), desc)

    console.print(table)
    console.print()

    # Dry run mode
    if dry_run:
        console.print("[yellow]DRY RUN MODE - No data will be ingested[/yellow]\n")
        for i, (name, events, desc) in enumerate(batch_info, 1):
            console.print(f"[bold cyan]{name}:[/bold cyan] {len(events)} events - {desc}")
            if i < len(batch_info):
                console.print(f"  ↓ Wait {gap_minutes} minutes\n")
        console.print(f"\n[bold]Total time:[/bold] {gap_minutes * 3} minutes")
        return

    # Initialize Kusto client
    console.print("[cyan]Connecting to Kusto...[/cyan]")
    ingest_uri = kusto_uri.replace('https://', 'https://ingest-')
    kcsb = KustoConnectionStringBuilder.with_az_cli_authentication(ingest_uri)
    ingest_client = QueuedIngestClient(kcsb)
    console.print(f"[green]✓[/green] Connected to {ingest_uri} (using Azure CLI auth)\n")

    # Ingest batches with gaps
    total_duration = timedelta(minutes=gap_minutes * 3)
    start_time = datetime.now()
    estimated_end = start_time + total_duration

    console.print(Panel.fit(
        f"[bold]Ingestion Timeline[/bold]\n\n"
        f"Start time: {start_time.strftime('%H:%M:%S')}\n"
        f"Gap between batches: {gap_minutes} minutes\n"
        f"Estimated completion: {estimated_end.strftime('%H:%M:%S')}\n"
        f"Total duration: ~{gap_minutes * 3} minutes",
        border_style="yellow"
    ))
    console.print()

    for i, (name, events, desc) in enumerate(batch_info, 1):
        batch_start = datetime.now()

        console.print(f"\n[bold cyan]═══ {name} ═══[/bold cyan]")
        console.print(f"[dim]{desc}[/dim]")
        console.print(f"Events: {len(events)}")
        console.print(f"Time: {batch_start.strftime('%H:%M:%S')}\n")

        # Show event preview (first 5)
        console.print("[cyan]Event preview:[/cyan]")
        for j, event in enumerate(events[:5], 1):
            icon = "→"
            print_event_summary(event, icon=icon)
        if len(events) > 5:
            console.print(f"  ... and {len(events) - 5} more events\n")

        # Ingest
        console.print(f"[cyan]Ingesting to {database_name}/RolloutEvents...[/cyan]")
        count = ingest_events(events, ingest_client, database_name, table_name="RolloutEvents")
        console.print(f"[green]✓[/green] Ingested {count} events")

        # Wait between batches (except after last batch)
        if i < len(batch_info):
            console.print(f"\n[yellow]⏳ Waiting {gap_minutes} minutes for Kusto export + Drasi processing...[/yellow]")

            # Progress bar for waiting
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
                TimeRemainingColumn(),
                console=console,
            ) as progress:
                wait_task = progress.add_task(
                    f"Waiting for {gap_minutes} minutes...",
                    total=gap_minutes * 60
                )

                for _ in range(gap_minutes * 60):
                    time.sleep(1)
                    progress.update(wait_task, advance=1)

            console.print("[green]✓[/green] Wait complete\n")

    # Final summary
    actual_duration = datetime.now() - start_time
    console.print()
    console.print(Panel.fit(
        f"[bold green]All Batches Completed![/bold green]\n\n"
        f"Total events ingested: {total_events}\n"
        f"Total batches: {len(batch_info)}\n"
        f"Actual duration: {actual_duration}\n\n"
        f"[bold]Next Steps:[/bold]\n"
        f"1. Wait ~5 minutes for final batch to process\n"
        f"2. Query Kusto tables to verify data\n"
        f"3. Check Drasi queries for results\n"
        f"4. All 5 queries should show expected data:\n"
        f"   - active-rollouts: 2 rollouts\n"
        f"   - failed-steps: 1 failed step\n"
        f"   - regional-health: 6 regions\n"
        f"   - step-performance: Multiple steps\n"
        f"   - long-running-rollouts: 1 rollout",
        border_style="green"
    ))
    console.print()


def main():
    """CLI entry point"""
    parser = argparse.ArgumentParser(
        description="Run RolloutEvents scenario in batches with time gaps",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run with default 10-minute gaps
  python run_rollout_scenario_batched.py

  # Run with 7-minute gaps
  python run_rollout_scenario_batched.py --gap-minutes 7

  # Dry run (show plan without ingesting)
  python run_rollout_scenario_batched.py --dry-run
        """
    )

    parser.add_argument(
        '--gap-minutes',
        type=int,
        default=10,
        help='Minutes to wait between batches (default: 10)'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show plan without ingesting data'
    )
    parser.add_argument(
        '--env-file',
        type=str,
        default='.env',
        help='Path to .env file (default: .env)'
    )

    args = parser.parse_args()

    # Load environment
    env_path = Path(__file__).parent / args.env_file
    if not env_path.exists():
        rprint(f"[red]Error:[/red] Environment file not found: {env_path}")
        rprint("Copy .env.example to .env and configure it.")
        sys.exit(1)

    load_dotenv(env_path)

    # Get Kusto configuration
    kusto_uri = os.getenv('KUSTO_CLUSTER_URI')
    database_name = os.getenv('KUSTO_DATABASE')

    if not kusto_uri or not database_name:
        rprint("[red]Error:[/red] Missing Kusto configuration in .env file")
        rprint("Required: KUSTO_CLUSTER_URI, KUSTO_DATABASE")
        sys.exit(1)

    # Run batched scenario
    run_batched_scenario(
        kusto_uri=kusto_uri,
        database_name=database_name,
        gap_minutes=args.gap_minutes,
        dry_run=args.dry_run
    )


if __name__ == '__main__':
    main()
