from __future__ import annotations

import argparse
import time
from collections.abc import Callable

from fabric_delta_generator.runners.common import (
    RunnerConfig,
    add_common_args,
    config_from_args,
)
from fabric_delta_generator.runners.run_patient_delta import run_patient_delta
from fabric_delta_generator.runners.run_clinician_delta import run_clinician_delta
from fabric_delta_generator.runners.run_service_investigations_delta import (
    run_service_investigations_delta,
)
from fabric_delta_generator.runners.run_service_samples_delta import (
    run_service_samples_delta,
)
from fabric_delta_generator.runners.run_service_user_delta import run_service_user_delta
from fabric_delta_generator.runners.run_location_delta import run_location_delta
from fabric_delta_generator.runners.run_service_request_delta import (
    run_service_request_delta,
)
from fabric_delta_generator.runners.run_service_report_delta import (
    run_service_report_delta,
)
from fabric_delta_generator.runners.run_service_result_delta import (
    run_service_result_delta,
)


DeltaRunner = Callable[[RunnerConfig], object]


RUN_ORDER: list[tuple[str, str, DeltaRunner]] = [
    ("patient", "Patient delta", run_patient_delta),
    ("clinician", "Clinician delta", run_clinician_delta),
    (
        "service_investigations",
        "Service investigations delta",
        run_service_investigations_delta,
    ),
    ("service_samples", "Service samples delta", run_service_samples_delta),
    ("service_user", "Service user delta", run_service_user_delta),
    ("location", "Location delta", run_location_delta),
    ("service_request", "Service request delta", run_service_request_delta),
    ("service_report", "Service report delta", run_service_report_delta),
    ("service_result", "Service result delta", run_service_result_delta),
]


def _parse_csv_argument(value: str | None) -> set[str]:
    """Parse a comma-separated CLI argument into a clean set of values."""

    if not value:
        return set()

    return {
        item.strip()
        for item in value.split(",")
        if item.strip()
    }


def run_all_deltas(
    config: RunnerConfig,
    only: set[str] | None = None,
    skip: set[str] | None = None,
    continue_on_error: bool = False,
) -> None:
    """
    Run all configured delta generators in a fixed order.

    This intentionally calls the existing table-level runners rather than
    changing generator or writer logic.
    """

    only = only or set()
    skip = skip or set()

    print("=" * 80)
    print("Starting Fabric Delta Generator run-all process")
    print("=" * 80)
    print(f"Database: {config.database}")
    print(f"Source schema: {config.source_schema}")
    print(f"Stream schema: {config.stream_schema}")
    print(f"Start days ago: {config.start_days_ago}")
    print("=" * 80)

    successful: list[str] = []
    failed: list[str] = []
    skipped: list[str] = []

    overall_start = time.perf_counter()

    for table_key, label, runner in RUN_ORDER:
        if only and table_key not in only:
            skipped.append(table_key)
            print(f"\nSkipping {label}: not included in --only")
            continue

        if table_key in skip:
            skipped.append(table_key)
            print(f"\nSkipping {label}: included in --skip")
            continue

        if not config.table_enabled(table_key):
            skipped.append(table_key)
            print(f"\nSkipping {label}: disabled in config")
            continue

        print("\n" + "-" * 80)
        print(f"Running: {label}")
        print("-" * 80)

        start = time.perf_counter()

        try:
            runner(config)
            elapsed = time.perf_counter() - start
            successful.append(table_key)
            print(f"Completed: {label} in {elapsed:,.2f} seconds")

        except Exception as exc:
            elapsed = time.perf_counter() - start
            failed.append(table_key)

            print(f"Failed: {label} after {elapsed:,.2f} seconds")
            print(f"Error: {exc}")

            if not continue_on_error:
                print("\nStopping run-all process because continue-on-error is false.")
                raise

            print("Continuing to next runner because --continue-on-error was set.")

    overall_elapsed = time.perf_counter() - overall_start

    print("\n" + "=" * 80)
    print("Run-all summary")
    print("=" * 80)
    print(f"Successful: {successful if successful else 'None'}")
    print(f"Skipped: {skipped if skipped else 'None'}")
    print(f"Failed: {failed if failed else 'None'}")
    print(f"Total elapsed time: {overall_elapsed:,.2f} seconds")
    print("=" * 80)

    if failed:
        raise RuntimeError(
            "One or more delta runners failed: " + ", ".join(failed)
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run all synthetic delta generators in the configured order."
    )

    add_common_args(parser)

    parser.add_argument(
        "--only",
        default=None,
        help=(
            "Comma-separated list of table keys to run. "
            "Example: patient,clinician,location"
        ),
    )

    parser.add_argument(
        "--skip",
        default=None,
        help=(
            "Comma-separated list of table keys to skip. "
            "Example: service_request,service_report"
        ),
    )

    parser.add_argument(
        "--continue-on-error",
        action="store_true",
        help="Continue running later deltas if one runner fails.",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = config_from_args(args)

    only = _parse_csv_argument(args.only)
    skip = _parse_csv_argument(args.skip)

    run_all_deltas(
        config=config,
        only=only,
        skip=skip,
        continue_on_error=args.continue_on_error,
    )


if __name__ == "__main__":
    main()