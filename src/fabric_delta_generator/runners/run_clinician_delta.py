from __future__ import annotations

import argparse

from fabric_delta_generator.db.sql_connector import DatabaseConnector
from fabric_delta_generator.generators.clinician_delta import clinicianInserts
from fabric_delta_generator.runners.common import (
    RunnerConfig,
    add_common_args,
    config_from_args,
    get_table_parameters,
    load_table,
    print_connected_database,
)

TABLE_NAME = "ExtractICE_ICE_CLINICIAN"


def run_clinician_delta(config: RunnerConfig):
    connector = DatabaseConnector(config.server, config.database)

    try:
        print_connected_database(connector)

        print("Reading clinician parameters...")
        no_new_inserts, no_changed_rows, no_del_rows = get_table_parameters(
            connector=connector,
            config=config,
            table_name=TABLE_NAME,
        )
        print(
            f"Parameters loaded: Inserts={no_new_inserts}, "
            f"Updates={no_changed_rows}, Deletes={no_del_rows}"
        )

        print("Loading clinician base table...")
        base_clinician_table = load_table(
            connector=connector,
            config=config,
            table_name=TABLE_NAME,
        )
        print(f"Clinician base table loaded: {len(base_clinician_table)} rows")

        clinician_delta = clinicianInserts(
            db_connector=connector,
            clinician_df=base_clinician_table,
            start_time=config.start_time,
        )

        print("Generating clinician inserts...")
        clinician_inserts = clinician_delta.generate_clinician_data(no_new_inserts)
        print(f"Clinician inserts generated: {len(clinician_inserts)}")

        print("Generating clinician updates...")
        clinician_updates = clinician_delta.generate_updated_clinician_data(
            no_changed_rows
        )
        print(f"Clinician updates generated: {len(clinician_updates)}")

        print("Generating clinician deletes...")
        clinician_deletes = clinician_delta.generate_del_clinician_data(no_del_rows)
        print(f"Clinician deletes generated: {len(clinician_deletes)}")

        print("Merging clinician delta rows...")
        merged_clinician_delta = clinician_delta.merged_clinician_data(
            insertedClinian=clinician_inserts,
            UpdatedClinician=clinician_updates,
            delClinician=clinician_deletes,
        )
        print(f"Merged clinician delta rows: {len(merged_clinician_delta)}")

        print("Writing clinician delta rows to stream table...")
        clinician_delta.write_to_db(merged_clinician_delta)
        print("Clinician delta completed successfully.")

        return merged_clinician_delta

    finally:
        connector.close_connection()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run clinician synthetic delta generation."
    )
    add_common_args(parser)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = config_from_args(args)
    run_clinician_delta(config)


if __name__ == "__main__":
    main()