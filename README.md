# Fabric Delta Generator

A Python package for generating synthetic incremental delta data for SQL Server and Microsoft Fabric-style testing pipelines.

The package reads existing base tables, generates synthetic inserts, updates and deletes, and writes the generated delta records into stream tables. It is currently designed for internal testing of ingestion and merge/upsert workflows.

> **Important:** This package generates synthetic data for development and testing only. Do not commit real extracts, real database credentials, real patient data, server names, internal connection strings, logs, or local configuration files to source control.

---

## 1. Current project status

This project has been packaged from an existing set of working Python scripts.

The current version supports:

* Local editable Python package installation.
* SQL Server connectivity using `pyodbc`.
* Windows trusted authentication.
* TOML-based local configuration.
* Environment-variable based secrets/configuration loading.
* Individual table-level runners.
* Writing generated rows into the existing `Stream` schema tables.

The current version does **not yet** include:

* A single `run all` orchestrator.
* A formal command-line package entry point such as `fabric-delta run`.
* Fully dynamic stream schema/table routing inside the writer methods.
* SQL username/password authentication.
* A full automated test suite.
* Separation of generator logic from SQL writer logic.

Those items are planned for later phases.

---

## 2. What the package does

The package generates synthetic incremental data that mimics real operational changes.

For each supported table, the package can generate one or more of the following:

* **Inserts**: new synthetic records.
* **Updates**: modified versions of existing base records.
* **Deletes**: existing records marked with delete flags.

The generated records are written into the corresponding stream tables, where the existing database-side merge/upsert process can consume them.

Current table-level runners include:

| Runner                             | Purpose                                                       |
| ---------------------------------- | ------------------------------------------------------------- |
| `run_patient_delta`                | Generates patient inserts, updates and deletes.               |
| `run_clinician_delta`              | Generates clinician inserts, updates and deletes.             |
| `run_service_investigations_delta` | Generates service investigation inserts, updates and deletes. |
| `run_service_samples_delta`        | Generates service sample inserts, updates and deletes.        |
| `run_service_user_delta`           | Generates service user inserts, updates and deletes.          |
| `run_location_delta`               | Generates location inserts and deletes.                       |
| `run_service_request_delta`        | Generates service request inserts and deletes.                |
| `run_service_report_delta`         | Generates service report inserts, updates and deletes.        |
| `run_service_result_delta`         | Generates service result inserts and updates.                 |

---

## 3. High-level workflow

The current workflow is:

```text
Read local config
    ↓
Connect to SQL Server using pyodbc
    ↓
Read insert/update/delete counts from configuration table
    ↓
Read current base table from source schema
    ↓
Generate synthetic inserts, updates and deletes
    ↓
Merge generated delta records into one DataFrame
    ↓
Write generated rows into Stream schema table
```

The package currently preserves the existing database write logic. Most writer methods still directly insert into `Stream.<table_name>`.

---

## 4. Project structure

Expected folder structure:

```text
fabric-synthetic-delta-generator/
│
├── pyproject.toml
├── README.md
├── .env.example
├── .gitignore
│
├── config/
│   ├── config.example.toml
│   └── local.toml              # Local only. Do not commit.
│
├── src/
│   └── fabric_delta_generator/
│       ├── __init__.py
│       ├── config.py
│       │
│       ├── core/
│       │   ├── __init__.py
│       │   └── timediff.py
│       │
│       ├── db/
│       │   ├── __init__.py
│       │   └── sql_connector.py
│       │
│       ├── generators/
│       │   ├── __init__.py
│       │   ├── patient_delta.py
│       │   ├── clinician_delta.py
│       │   ├── location_delta.py
│       │   ├── service_investigations_delta.py
│       │   ├── service_samples_delta.py
│       │   ├── service_user_delta.py
│       │   ├── service_request_delta.py
│       │   ├── service_report_delta.py
│       │   └── service_result_delta.py
│       │
│       └── runners/
│           ├── __init__.py
│           ├── common.py
│           ├── legacy_main.py
│           ├── run_patient_delta.py
│           ├── run_clinician_delta.py
│           ├── run_service_investigations_delta.py
│           ├── run_service_samples_delta.py
│           ├── run_service_user_delta.py
│           ├── run_location_delta.py
│           ├── run_service_request_delta.py
│           ├── run_service_report_delta.py
│           └── run_service_result_delta.py
```

---

## 5. Prerequisites for colleagues

Before running this package, make sure the machine has:

1. **Python 3.10 or later**
2. **Access to the SQL Server instance**
3. **ODBC Driver 17 for SQL Server**
4. **Windows trusted authentication access to the target database**
5. Permission to:

   * read from the source/base schema;
   * read from the configuration table;
   * insert into the stream schema.

The current connector uses:

```text
Trusted_Connection=yes
```

So the package connects using the Windows account currently running the terminal.

If SQL Server rejects the login, the issue is usually one of these:

* wrong server name in `.env` or `config/local.toml`;
* wrong database name;
* the Windows user does not have access to the database;
* the ODBC driver is missing;
* the terminal is running under a different Windows/domain account.

---

## 6. First-time setup for non-Python users

These instructions assume Windows and PowerShell.

### Step 1: Open the project folder

Open PowerShell in the project root folder, for example:

```powershell
cd C:\Path\To\fabric-synthetic-delta-generator
```

The project root is the folder that contains:

```text
pyproject.toml
src/
config/
```

---

### Step 2: Check Python is installed

Run:

```powershell
python --version
```

Expected example:

```text
Python 3.10.x
```

or later.

If Python is not found, install Python first, then reopen PowerShell.

---

### Step 3: Create a virtual environment

Run:

```powershell
python -m venv .venv
```

This creates a local Python environment inside the project folder.

---

### Step 4: Activate the virtual environment

Run:

```powershell
.\.venv\Scripts\Activate.ps1
```

After activation, the terminal should show something like:

```text
(.venv)
```

at the start of the command line.

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then activate again:

```powershell
.\.venv\Scripts\Activate.ps1
```

---

### Step 5: Install the package locally

Run:

```powershell
pip install -e .
```

For development tools as well, run:

```powershell
pip install -e ".[dev]"
```

---

### Step 6: Confirm the package imports correctly

Run:

```powershell
python -c "import fabric_delta_generator; print(fabric_delta_generator.__version__)"
```

Expected output:

```text
0.1.0
```

Then run:

```powershell
python -c "from fabric_delta_generator.config import load_config; print('Config import OK')"
```

Expected output:

```text
Config import OK
```

---

## 7. Local configuration

The package uses a local TOML configuration file and optional `.env` file.

### Files used

| File                         | Purpose                       | Commit to Git? |
| ---------------------------- | ----------------------------- | -------------- |
| `config/config.example.toml` | Safe example config           | Yes            |
| `config/local.toml`          | Local working config          | No             |
| `.env.example`               | Safe example environment file | Yes            |
| `.env`                       | Local environment values      | No             |

---

### Step 1: Create `config/local.toml`

Copy:

```text
config/config.example.toml
```

to:

```text
config/local.toml
```

The local file should not be committed to Git.

---

### Step 2: Create `.env`

Copy:

```text
.env.example
```

to:

```text
.env
```

Then update the values in `.env`.

Example:

```env
DATA_GENERATOR_SQL_SERVER=YOUR_SQL_SERVER_NAME
DATA_GENERATOR_SQL_DATABASE=ModernDataPlatform

DATA_GENERATOR_IDENTIFIER_DATABASE=YOUR_IDENTIFIER_DATABASE
DATA_GENERATOR_IDENTIFIER_TABLE=YOUR_IDENTIFIER_TABLE
```

If your SQL Server uses an instance name, use the correct format:

```env
DATA_GENERATOR_SQL_SERVER=SERVER_NAME\INSTANCE_NAME
```

---

### Step 3: Check `config/local.toml`

The local config can reference the `.env` values:

```toml
[connection]
server = "${DATA_GENERATOR_SQL_SERVER}"
database = "${DATA_GENERATOR_SQL_DATABASE}"
driver = "ODBC Driver 17 for SQL Server"
trusted_connection = true
```

The package will load `.env` and expand the placeholders.

---

### Step 4: Test config loading

Run:

```powershell
python -c "from fabric_delta_generator.config import load_config; c = load_config('config/local.toml'); print(c.connection.server); print(c.connection.database)"
```

Confirm the output shows the expected server and database.

---

## 8. Running the package

Each table currently has its own runner.

General pattern:

```powershell
python -m fabric_delta_generator.runners.<runner_name> --config config/local.toml
```

For example:

```powershell
python -m fabric_delta_generator.runners.run_patient_delta --config config/local.toml
```

---

## 9. Recommended run order

Some generated tables depend on other base tables. Use this order when running multiple generators:

### 1. Patient delta

```powershell
python -m fabric_delta_generator.runners.run_patient_delta --config config/local.toml
```

### 2. Clinician delta

```powershell
python -m fabric_delta_generator.runners.run_clinician_delta --config config/local.toml
```

### 3. Service investigations delta

```powershell
python -m fabric_delta_generator.runners.run_service_investigations_delta --config config/local.toml
```

### 4. Service samples delta

```powershell
python -m fabric_delta_generator.runners.run_service_samples_delta --config config/local.toml
```

### 5. Service user delta

```powershell
python -m fabric_delta_generator.runners.run_service_user_delta --config config/local.toml
```

### 6. Location delta

```powershell
python -m fabric_delta_generator.runners.run_location_delta --config config/local.toml
```

### 7. Service request delta

```powershell
python -m fabric_delta_generator.runners.run_service_request_delta --config config/local.toml
```

### 8. Service report delta

```powershell
python -m fabric_delta_generator.runners.run_service_report_delta --config config/local.toml
```

### 9. Service result delta

```powershell
python -m fabric_delta_generator.runners.run_service_result_delta --config config/local.toml
```

---

## 10. What successful output looks like

A successful run should show messages similar to:

```text
Connection successful
Connected database: ModernDataPlatform
Reading patient parameters...
Parameters loaded: Inserts=10, Updates=5, Deletes=2
Loading patient base table...
Patient base table loaded: 100000 rows
Generating patient inserts...
Patient inserts generated: 10
Generating patient updates...
Patient updates generated: 5
Generating patient deletes...
Patient deletes generated: 2
Merging patient delta rows...
Merged patient delta rows: 17
Writing patient delta rows to stream table...
Patient delta completed successfully.
Connection closed
```

The numbers will vary depending on the values in the database configuration table.

---

## 11. Checking the database output

After a successful run, check the stream table in SQL Server.

Example for patient:

```sql
SELECT COUNT(*) AS RowCount
FROM [ModernDataPlatform].[Stream].[ExtractICE_PATIENT];
```

To view recent records:

```sql
SELECT TOP 20 *
FROM [ModernDataPlatform].[Stream].[ExtractICE_PATIENT]
ORDER BY RecordDateTime DESC;
```

Repeat the same pattern for other stream tables.

---

## 12. Configuration table

The package reads insert, update and delete volumes from the database configuration table.

The current runners expect a configuration table in the source schema, usually:

```text
[ModernDataPlatform].[DataGeneration].[Configuration]
```

Expected fields include:

```text
TableID
TableName
Inserts
Updates
Deletes
Comments
```

Example check:

```sql
SELECT *
FROM [ModernDataPlatform].[DataGeneration].[Configuration]
WHERE TableName = 'ExtractICE_PATIENT';
```

The values in `Inserts`, `Updates` and `Deletes` control how many rows are generated for each run, where supported by the current generator.

---

## 13. Notes on individual runners

### Patient

Generates:

* inserts;
* updates;
* deletes.

Writes to:

```text
Stream.ExtractICE_PATIENT
```

---

### Clinician

Generates:

* inserts;
* updates;
* deletes.

Writes to:

```text
Stream.ExtractICE_ICE_CLINICIAN
```

---

### Service investigations

Generates:

* inserts;
* updates;
* deletes.

Writes to:

```text
Stream.ExtractICE_SERVICE_INVESTIGATIONS
```

---

### Service samples

Generates:

* inserts;
* updates;
* deletes.

Writes to:

```text
Stream.ExtractICE_SERVICE_SAMPLES
```

---

### Service user

Generates:

* inserts;
* updates;
* deletes.

Writes to:

```text
Stream.ExtractICE_SERVICE_USER
```

---

### Location

Generates:

* inserts;
* deletes.

The current location generator does not currently implement update generation.

Writes to:

```text
Stream.ExtractICE_LOCATION
```

---

### Service request

Generates:

* inserts;
* deletes.

The current service request generator does not currently implement update generation.

It also depends on patient identifiers from an external identifier source configured under:

```toml
[external.patient_identifiers]
```

Writes to:

```text
Stream.ExtractICE_SERVICE_REQUESTS
```

---

### Service report

Generates:

* inserts;
* updates;
* deletes.

Insert volume is currently derived from missing request/report relationships in the existing logic, not directly from the configuration table insert count.

Writes to:

```text
Stream.ExtractICE_SERVICE_REPORTS
```

---

### Service result

Generates:

* inserts;
* updates.

The current service result generator does not currently implement delete generation.

Writes to:

```text
Stream.ExtractICE_SERVICE_RESULTS
```

---

## 14. Running with direct server/database arguments

Although config is preferred, runners can still be run with direct arguments.

Example:

```powershell
python -m fabric_delta_generator.runners.run_patient_delta --server YOUR_SQL_SERVER --database ModernDataPlatform
```

The preferred internal use is:

```powershell
python -m fabric_delta_generator.runners.run_patient_delta --config config/local.toml
```

---

## 15. Common errors and fixes

### Error: `ImportError: cannot import name 'load_config'`

Likely cause:

* `config.py` is in the wrong location;
* the file was not saved;
* Python is importing an old/cached version.

Expected location:

```text
src/fabric_delta_generator/config.py
```

The TOML config files belong here:

```text
config/
```

They are different locations.

---

### Error: `No module named fabric_delta_generator`

Likely cause:

* package has not been installed;
* virtual environment is not activated;
* command is being run outside the project environment.

Fix:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -e .
```

Then retry the command.

---

### Error: `Login failed for user` or `Cannot open database requested by the login`

Likely cause:

* wrong server name;
* wrong database name;
* current Windows account does not have access;
* terminal is running as a different user;
* SQL Server permissions are missing.

Check resolved config:

```powershell
python -c "from fabric_delta_generator.config import load_config; c = load_config('config/local.toml'); print(c.connection.server); print(c.connection.database)"
```

Then confirm the same server/database works in SQL Server Management Studio using Windows authentication.

---

### Error: ODBC driver not found

Likely cause:

* ODBC Driver 17 for SQL Server is not installed.

Fix:

* Install Microsoft ODBC Driver 17 for SQL Server.
* Reopen PowerShell.
* Retry the command.

---

### Runner appears to take a long time

Likely cause:

* large base table read;
* high insert/update/delete counts;
* slow SQL Server insert performance;
* external identifier table read is large.

The runners print progress messages to show the current stage.

For the service request runner, the external patient identifier load can be large because it may load many rows depending on the configured `top_rows` value.

---

### Stream table does not show new records

Check:

1. Did the runner complete successfully?
2. Did it report generated rows?
3. Are you checking the correct database?
4. Are you checking the `Stream` schema, not the source/base schema?
5. Is another process consuming or clearing the stream table after insert?

Example check:

```sql
SELECT TOP 20 *
FROM [ModernDataPlatform].[Stream].[ExtractICE_PATIENT]
ORDER BY RecordDateTime DESC;
```

---

## 16. Security and privacy rules

Do not commit:

* `.env`
* `config/local.toml`
* real server names
* real database connection strings
* real patient extracts
* real exported data
* logs containing internal details
* notebooks or scripts containing real identifiers
* screenshots showing internal server/database details

Only commit safe templates such as:

```text
.env.example
config/config.example.toml
```

This project should be shared as a synthetic data generation utility, not as a dump of internal infrastructure or real operational data.

---

## 17. Git ignore expectations

The `.gitignore` should exclude local secrets and generated files.

Recommended entries include:

```gitignore
.env
.env.*
!.env.example

config/*.toml
!config/config.example.toml

data/
exports/
output/
*.log

__pycache__/
*.py[cod]
.pytest_cache/
.ruff_cache/
dist/
build/
*.egg-info/
.venv/
```

---

## 18. Development notes

Current implementation intentionally preserves the original generation logic.

Avoid making logic changes casually, especially in:

* patient generation;
* clinician generation;
* service request generation;
* service report/result relationship logic;
* SQL insert column order.

The current priority is stable internal usage.

Future refactoring should be done gradually and tested table by table.

---

## 19. Future improvement areas

These are not yet implemented, but are sensible next phases:

* Single orchestrator to run all enabled tables in order.
* Formal CLI entry point.
* Dry-run mode to preview generated data without writing to SQL Server.
* Separation of generation logic from SQL writer logic.
* Config-driven stream schema and stream table names.
* SQL authentication or service-account support if required.
* Automated unit tests using small synthetic fixtures.
* Integration test mode for internal SQL Server environments.
* Better logging to file.
* Release/versioning workflow.

---

## 20. Quick start summary

For colleagues who just need to run it:

```powershell
cd C:\Path\To\fabric-synthetic-delta-generator
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
```

Create local files:

```text
.env
config/local.toml
```

Test config:

```powershell
python -c "from fabric_delta_generator.config import load_config; c = load_config('config/local.toml'); print(c.connection.server); print(c.connection.database)"
```

Run patient delta:

```powershell
python -m fabric_delta_generator.runners.run_patient_delta --config config/local.toml
```

Run clinician delta:

```powershell
python -m fabric_delta_generator.runners.run_clinician_delta --config config/local.toml
```
Run service investigations delta:

```powershell
python -m fabric_delta_generator.runners.run_service_investigations_delta --config config/local.toml
```

Run service report delta:

```powershell
python -m fabric_delta_generator.runners.run_service_report_delta --config config/local.toml
```

Run service request delta:

```powershell
python -m fabric_delta_generator.runners.run_service_request_delta --config config/local.toml
```

Run service result delta:

```powershell
python -m fabric_delta_generator.runners.run_service_result_delta --config config/local.toml
```

Run service samples delta:

```powershell
python -m fabric_delta_generator.runners.run_service_samples_delta --config config/local.toml
```

Run service user delta:

```powershell
python -m fabric_delta_generator.runners.run_service_user_delta --config config/local.toml
```

Check output in SQL Server:

```sql
SELECT TOP 20 *
FROM [ExtractICE_PATIENT]
ORDER BY RecordDateTime DESC;
```

---
## 21. Running all deltas

To run all table-level delta generators in the recommended order:

```powershell
python -m fabric_delta_generator.runners.run_all_deltas --config config/local.toml
```
The current run order is:

1. Patient
2. Clinician
3. Service Investigations
4. Service Samples
5. Service User
6. Location
7. Service Request
8. Service Report
9. Service Result

To run only selected deltas:

```powershell
python -m fabric_delta_generator.runners.run_all_deltas --config config/local.toml --only patient,clinician
```

To skip selected deltas:

```powershell
python -m fabric_delta_generator.runners.run_all_deltas --config config/local.toml --skip service_request,service_report,service_result
```
To continue even if one runner fails:

```powershell
python -m fabric_delta_generator.runners.run_all_deltas --config config/local.toml --continue-on-error
```

---

## 22. Support handover notes

If something fails, capture:

1. The exact command run.
2. The full error message.
3. The resolved server/database values from config.
4. The runner name.
5. Whether the same database can be opened in SSMS using Windows authentication.
6. Whether the stream table received any rows.

Do not share `.env`, `config/local.toml`, real server names or screenshots containing sensitive database details outside the approved internal team.
