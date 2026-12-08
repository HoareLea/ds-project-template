# Query Fabric from the VM

`query_gold.py` reads five rows from the team's `de_lakehouse_gold` SQL endpoint.
The endpoint comes from the existing [team Fabric example](https://github.com/HoareLea/gold_data_access).
Server and database names identify the source and can be recorded in the project.

## Try the query

Ask the Data Platform team for access to the Gold lakehouse. On the VM, use your
work sign-in, then run the example with its optional dependency environment.

```bash
az login
uv run --with-requirements examples/fabric/requirements.txt \
  python examples/fabric/query_gold.py
```

The script explicitly uses `AzureCliCredential` so the connection uses the CLI
sign-in. The driver obtains a token and sends the query over an encrypted connection.
The script closes the connection after reading the sample.

If the SQL service reports that the Fabric capacity is inactive, check with the
capacity owner and rerun the same command when the capacity is available.

On Debian/Ubuntu, the driver needs `libltdl7`, `libkrb5-3` and
`libgssapi-krb5-2`. If an import reports a missing native library, use the VM's
normal package-installation process to install the prerequisites. Follow the
[Microsoft driver setup guide](https://learn.microsoft.com/en-us/sql/connect/python/mssql-python/python-sql-driver-mssql-python-quickstart).

## Adopt it in a project

Use `uv add 'mssql-python>=1.19,<2' 'azure-identity>=1.20,<2'` when the project
needs this connection. Keep the endpoint, database and readable query with the
project's source configuration. Move the specific query into `src/` when it becomes
reusable project logic.

For analysis results, record the query, extraction time and available source
version or boundary. Save a versioned extract to the project's Blob container
when the source cannot reproduce the required historical snapshot. Keep the
extract's source and units with it. The small sample query demonstrates a
connection. Adopt it by selecting the fields and filters required by the analysis.
