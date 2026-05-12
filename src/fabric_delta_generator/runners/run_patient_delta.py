"""
Patient delta runner.

This runner executes the patient delta generation flow only:

1. Connect to SQL Server.
2. Read the patient configuration row.
3. Read the current patient base table.
4. Generate patient inserts, updates and deletes.
5. Merge the generated delta rows.
6. Write the result into the patient stream table.

This preserves the existing patient generation logic and SQL write behaviour.
"""

from __future__ import annotations

import argparse
import datetime
from dataclasses import dataclass

import pandas as pd

from fabric_delta_generator.db.sql_connector import DatabaseConnector
from fabric_delta_generator.generators.patient_delta import patientUpdates


@dataclass(frozen=True)
class PatientDeltaConfig:
    """Configuration needed to run the patient delta flow."""

    server: str
    database: str
    source_schema: str = "DataGeneration"
    stream_schema: str = "Stream"
    table_name: str = "ExtractICE_PATIENT"
    config_table: str = "Configuration"
    start_days_ago: int = 2


def get_patient_parameters(
    connector: DatabaseConnector,
    config: PatientDeltaConfig,
) -> tuple[int, int, int]:
    """
    Read insert, update and delete counts for the patient table
    from the configuration table.
    """

    query = f"""
        SELECT
            [TableID],
            [TableName],
            [Inserts],
            [Updates],
            [Deletes],
            [Comments]
        FROM [{config.database}].[{config.source_schema}].[{config.config_table}]
        WHERE [TableName] = '{config.table_name}'
    """

    parameters_df = connector.sql_to_df(query)
    parameters_df = pd.DataFrame(parameters_df)

    if parameters_df.empty:
        raise ValueError(
            f"No configuration row found for table '{config.table_name}' "
            f"in [{config.database}].[{config.source_schema}].[{config.config_table}]."
        )

    inserts = int(parameters_df["Inserts"].iat[0])
    updates = int(parameters_df["Updates"].iat[0])
    deletes = int(parameters_df["Deletes"].iat[0])

    return inserts, updates, deletes


def load_patient_base_table(
    connector: DatabaseConnector,
    config: PatientDeltaConfig,
) -> pd.DataFrame:
    """Load the current patient base table from SQL Server."""

    query = f"""
        SELECT *
        FROM [{config.database}].[{config.source_schema}].[{config.table_name}]
    """

    patient_df = connector.sql_to_df(query)
    return pd.DataFrame(patient_df)


def run_patient_delta(config: PatientDeltaConfig) -> pd.DataFrame:
    """
    Run the patient delta process and return the merged patient delta DataFrame.

    The returned DataFrame is useful for local debugging and later testing.
    The function still writes to SQL Server through the existing patientUpdates
    write_to_db method.
    """

    connector = DatabaseConnector(config.server, config.database)

    try:
        start_time = datetime.datetime.now() - datetime.timedelta(
            days=config.start_days_ago
        )

        no_new_inserts, no_changed_rows, no_del_rows = get_patient_parameters(
            connector=connector,
            config=config,
        )

        base_patient_table = load_patient_base_table(
            connector=connector,
            config=config,
        )

        existing_nhs_numbers = set(base_patient_table["New_NHS_Number"].unique())

        patient_delta = patientUpdates(
            db_connector=connector,
            basePatientTable=base_patient_table,
        )

        patient_inserts = patient_delta.generatePatientInserts(
            units=no_new_inserts,
            time_input=start_time,
            existing_nhs_numbers=existing_nhs_numbers,
            old_patient_df=base_patient_table,
        )

        patient_updates = patient_delta.modifyPatientBase(
            noChangedRows=no_changed_rows,
        )

        patient_deletes = patient_delta.generate_del_patient_data(
            noDelRows=no_del_rows,
        )

        merged_patient_delta = patient_delta.mergerInsertUpdatePatient(
            insert_df1=patient_inserts,
            update_df2=patient_updates,
            delPatientRecords=patient_deletes,
        )

        patient_delta.write_to_db(merged_patient_delta)

        print(
            "Patient delta completed successfully. "
            f"Inserts={no_new_inserts}, "
            f"Updates={no_changed_rows}, "
            f"Deletes={no_del_rows}, "
            f"Total rows written={len(merged_patient_delta)}"
        )

        return merged_patient_delta

    finally:
        connector.close_connection()


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""

    parser = argparse.ArgumentParser(
        description="Run patient synthetic delta generation."
    )

    parser.add_argument(
        "--server",
        required=True,
        help="SQL Server name or address.",
    )

    parser.add_argument(
        "--database",
        required=True,
        help="SQL Server database name.",
    )

    parser.add_argument(
        "--source-schema",
        default="DataGeneration",
        help="Schema containing the source/base tables and configuration table.",
    )

    parser.add_argument(
        "--stream-schema",
        default="Stream",
        help="Schema containing the stream tables.",
    )

    parser.add_argument(
        "--start-days-ago",
        type=int,
        default=2,
        help="Number of days before now to use as the delta start time.",
    )

    return parser.parse_args()


def main() -> None:
    """Command line entry point."""

    args = parse_args()

    config = PatientDeltaConfig(
        server=args.server,
        database=args.database,
        source_schema=args.source_schema,
        stream_schema=args.stream_schema,
        start_days_ago=args.start_days_ago,
    )

    run_patient_delta(config)


if __name__ == "__main__":
    main()