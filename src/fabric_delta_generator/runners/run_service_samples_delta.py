from __future__ import annotations

import argparse

from fabric_delta_generator.db.sql_connector import DatabaseConnector
from fabric_delta_generator.generators.service_samples_delta import ServiceSamples
from fabric_delta_generator.runners.common import (
    RunnerConfig,
    add_common_args,
    config_from_args,
    get_table_parameters,
    load_table,
    print_connected_database,
)

TABLE_NAME = "ExtractICE_SERVICE_SAMPLES"


def run_service_samples_delta(
    config: RunnerConfig,
    interval: int = 40,
    max_seconds: int = 100,
):
    connector = DatabaseConnector(config.server, config.database)

    try:
        print_connected_database(connector)

        print("Reading service samples parameters...")
        no_new_inserts, no_changed_rows, no_del_rows = get_table_parameters(
            connector=connector,
            config=config,
            table_name=TABLE_NAME,
        )
        print(
            f"Parameters loaded: Inserts={no_new_inserts}, "
            f"Updates={no_changed_rows}, Deletes={no_del_rows}"
        )

        print("Loading service samples base table...")
        base_samples = load_table(
            connector=connector,
            config=config,
            table_name=TABLE_NAME,
            columns="""
                [Sample_Index],
                [Collection_DateTime],
                [Collection_DateTimeReceived]
            """,
        )
        print(f"Service samples base table loaded: {len(base_samples)} rows")

        samples_delta = ServiceSamples(
            db_connector=connector,
            base_df=base_samples,
            start_time=config.start_time,
            interval=interval,
            max_seconds=max_seconds,
        )

        print("Generating service sample inserts...")
        sample_inserts = samples_delta.insert_service_sample_df(no_new_inserts)
        print(f"Service sample inserts generated: {len(sample_inserts)}")

        print("Generating service sample updates...")
        sample_updates = samples_delta.update_service_sample_df(no_changed_rows)
        print(f"Service sample updates generated: {len(sample_updates)}")

        print("Generating service sample deletes...")
        sample_deletes = samples_delta.del_service_sample(no_del_rows)
        print(f"Service sample deletes generated: {len(sample_deletes)}")

        print("Merging service sample delta rows...")
        merged_samples = samples_delta.merged_service_samples(
            SampleInserts=sample_inserts,
            sampleUpdates=sample_updates,
            delServSamples=sample_deletes,
        )
        print(f"Merged service sample delta rows: {len(merged_samples)}")

        print("Writing service sample delta rows to stream table...")
        samples_delta.write_to_db(merged_samples)
        print("Service samples delta completed successfully.")

        return merged_samples

    finally:
        connector.close_connection()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run service samples synthetic delta generation."
    )
    add_common_args(parser)

    parser.add_argument(
        "--interval",
        type=int,
        default=40,
        help="Minimum interval used by the service samples time generator.",
    )

    parser.add_argument(
        "--max-seconds",
        type=int,
        default=100,
        help="Maximum seconds used by the service samples time generator.",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = config_from_args(args)

    run_service_samples_delta(
        config=config,
        interval=args.interval,
        max_seconds=args.max_seconds,
    )


if __name__ == "__main__":
    main()