from __future__ import annotations

import argparse

from fabric_delta_generator.db.sql_connector import DatabaseConnector
from fabric_delta_generator.generators.patient_delta import patientUpdates
from fabric_delta_generator.runners.common import (
    RunnerConfig,
    add_common_args,
    config_from_args,
    get_table_parameters,
    load_table,
    print_connected_database,
)

TABLE_KEY = "patient"
DEFAULT_TABLE_NAME = "ExtractICE_PATIENT"


def run_patient_delta(config: RunnerConfig):
    table_name = config.source_table(TABLE_KEY, DEFAULT_TABLE_NAME)

    if not config.table_enabled(TABLE_KEY):
        print(f"Patient delta skipped because table '{TABLE_KEY}' is disabled.")
        return None

    connector = DatabaseConnector(
        server=config.server,
        database=config.database,
        driver=config.driver,
        trusted_connection=config.trusted_connection,
    )

    try:
        print_connected_database(connector)

        print("Reading patient parameters...")
        no_new_inserts, no_changed_rows, no_del_rows = get_table_parameters(
            connector=connector,
            config=config,
            table_name=table_name,
        )
        print(
            f"Parameters loaded: Inserts={no_new_inserts}, "
            f"Updates={no_changed_rows}, Deletes={no_del_rows}"
        )

        print("Loading patient base table...")
        base_patient_table = load_table(
            connector=connector,
            config=config,
            table_name=table_name,
        )
        print(f"Patient base table loaded: {len(base_patient_table)} rows")

        existing_nhs_numbers = set(base_patient_table["New_NHS_Number"].unique())

        patient_delta = patientUpdates(
            db_connector=connector,
            basePatientTable=base_patient_table,
        )

        print("Generating patient inserts...")
        patient_inserts = patient_delta.generatePatientInserts(
            units=no_new_inserts,
            time_input=config.start_time,
            existing_nhs_numbers=existing_nhs_numbers,
            old_patient_df=base_patient_table,
        )
        print(f"Patient inserts generated: {len(patient_inserts)}")

        print("Generating patient updates...")
        patient_updates = patient_delta.modifyPatientBase(
            noChangedRows=no_changed_rows,
        )
        print(f"Patient updates generated: {len(patient_updates)}")

        print("Generating patient deletes...")
        patient_deletes = patient_delta.generate_del_patient_data(
            noDelRows=no_del_rows,
        )
        print(f"Patient deletes generated: {len(patient_deletes)}")

        print("Merging patient delta rows...")
        merged_patient_delta = patient_delta.mergerInsertUpdatePatient(
            insert_df1=patient_inserts,
            update_df2=patient_updates,
            delPatientRecords=patient_deletes,
        )
        print(f"Merged patient delta rows: {len(merged_patient_delta)}")

        print("Writing patient delta rows to stream table...")
        patient_delta.write_to_db(merged_patient_delta)
        print("Patient delta completed successfully.")

        return merged_patient_delta

    finally:
        connector.close_connection()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run patient synthetic delta generation."
    )
    add_common_args(parser)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = config_from_args(args)
    run_patient_delta(config)


if __name__ == "__main__":
    main()