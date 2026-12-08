# Work with project data

Keep shared project files in a private Blob container and work from local copies
under `data/`. Fetch the input version you need, run the analysis on the VM, then
publish the outputs other people or services need.

## Access prerequisites

Use your work sign-in through Microsoft Entra ID for the project data commands.
IT granted **HLE.Azure.HLEML-Dev** Blob data access on the storage account
`ttdvukwdevsthlemlshared`. Members can use that grant for new project containers.
If access fails, check the active account and group membership before requesting
another assignment. The storage account is in resource group
`ttdevopsukwdevrg-hleml`, subscription `ttdevopsukdev`.

For read-only contributors, Storage Blob Data Reader is sufficient. Management
roles that allow container creation do not establish Blob data access through
Entra. Existing portal or connection-string access can use account keys instead.
The project commands use Entra authentication and require the appropriate data role.
[Blob data roles and scopes](https://learn.microsoft.com/en-us/azure/storage/blobs/assign-azure-role-data-access)

## Start a new project

The project owner creates one private container in the team's existing account,
`ttdvukwdevsthlemlshared`. Choose a lowercase, hyphenated name such as `my-project`.
In Azure Portal, open the account, choose Containers → Add container, and set
anonymous access to Private. The CLI equivalent uses the owner's work sign-in.

```bash
az login
az account set --subscription ttdevopsukdev
az storage container create \
  --account-name ttdvukwdevsthlemlshared \
  --name my-project \
  --auth-mode login \
  --public-access off \
  --fail-on-exist
```

Replace `my-project` with the project's container name. If the name exists,
confirm that it belongs to this project or choose a distinct name. A repo named
`energy_analysis` could use container `energy-analysis`.

If you left `blob_project_url` blank when generating this repository, set it now
in `conf/storage.yaml`. If you supplied it already, check that it names the right
container. For this example, the URL is
`https://ttdvukwdevsthlemlshared.blob.core.windows.net/my-project`.
Keep credentials and SAS tokens out of that configuration.

## Set up access on the VM

Install [Azure CLI](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli-linux)
and [AzCopy v10](https://learn.microsoft.com/en-us/azure/storage/common/storage-use-azcopy-v10)
if the VM does not already have them. Run `make setup` once for the project.
Then run these commands from the project root:

```bash
az login
make data-list
```

Sign in with your work identity when needed. The Make commands read the URL from
`conf/storage.yaml`. Their helper, `scripts/blob.py`, reads the active Azure CLI
account and passes the AzCopy authentication settings to the copy process.
A successful empty listing is expected for a new project.

If listing or copying returns 403 `AuthorizationPermissionMismatch`, check the
active identity with `az account show` and ask IT to confirm its Blob data role
at the project container or account scope. Send the container URL, identity and
requested read/write access to the team's normal IT or storage-administrator contact.
[AzCopy sign-in](https://learn.microsoft.com/en-us/azure/storage/common/storage-use-azcopy-authorize-user-identity)

If IT has granted the Azure ML VM's configured identity access, you can sign in
using that identity instead of your work account:

```bash
az login --identity --username "$DEFAULT_IDENTITY_CLIENT_ID"
make data-list
```

`DEFAULT_IDENTITY_CLIENT_ID` is supplied by Azure ML on configured VMs. The helper
uses that selected identity for AzCopy. The VM identity needs its own Blob data
role. Signing in as it does not grant access automatically. Use `az login` to
return to your work account.

## Receive original files

Save an incoming delivery under the ignored `data/01_raw/` folder and upload it
once, keeping its original bytes. The example below copies the contents of that
delivery folder, including its subdirectories.

```bash
make data-push SOURCE=data/01_raw/meter-readings/delivery-001 DEST=raw/meter-readings/delivery-001
```

`SOURCE` is the local file or folder. `DEST` is a path relative to the configured
Blob project location. Folder contents go directly into that destination, without
an extra copy of the source folder's name. Quote paths containing spaces.

Record the delivery URI, source, date and file hashes with the analysis. Use
`sha256sum` to calculate hashes. Give a corrected delivery a new delivery ID.

## Fetch inputs and analyse locally

For a small project, download `raw/` into the ignored `data/01_raw/` folder:

```bash
make data-pull
```

For a larger project, download only the delivery recorded for the analysis:

```bash
make data-pull SOURCE=raw/meter-readings/delivery-001 DEST=data/01_raw/meter-readings/delivery-001
```

For downloads, `SOURCE` is the relative Blob path and `DEST` is the local path.
Supply both when overriding the default. Both transfer commands accept a file or
folder and create missing local parent directories when downloading.

Run the project's scripts or notebooks against those local files. Write scratch
transformations to `data/02_intermediate/`, prepared model inputs to
`data/03_model_input/` and results to `data/04_model_output/`. Keep reusable logic
in `src/{{ cookiecutter.package_name }}/` and record units, timezones, parameters
and input versions needed to reproduce the result.

## Publish an output

Choose a fresh run or release ID and upload the required result.

```bash
make data-push SOURCE=data/04_model_output/run-001/report.csv DEST=outputs/run-001/report.csv
```

Record the output URI, hash, input versions and producing Git commit before
handing it to a consumer. Use `git rev-parse HEAD` to identify the commit after
committing the producing code. Publish a new output version when correcting a result.

| Data | Shared path | Local working location |
| --- | --- | --- |
| Original deliveries | `raw/<dataset>/<delivery-id>/` | `data/01_raw/` |
| Disposable intermediates | Share when another person needs them or regeneration is expensive | `data/02_intermediate/` |
| Reusable tables and prepared inputs | `processed/<dataset>/<version>/` | `data/03_model_input/` |
| Released reports and results | `outputs/<run-or-release>/` | `data/04_model_output/` |
| Selected models | `models/<model>/<version>/` | `models/` |

## Check transfers

The Make commands always copy recursively with `--overwrite=false`. Existing
destination files are skipped, and destination-only files are kept. These are
copy commands, so rerunning a download fetches missing files without mirroring
deletions. Review the failed and skipped counts, and compare
hashes before reusing a skipped file. Use distinct delivery or run IDs for
concurrent work. Finish verification before sharing a multi-file upload as ready.

After an interrupted transfer, rerun the same Make command and check the counts
and hashes. Completed files will be skipped. Inspect a job with
`azcopy jobs show JOB_ID` when troubleshooting. For a local file with the wrong
hash, fetch into a fresh local directory and verify the working copy.
For a mistaken remote change, stop writes to that path and contact the account owner.
[AzCopy copy behaviour](https://github.com/Azure/azure-storage-azcopy/wiki/azcopy_copy)

## Fabric and deployed applications

Query curated Fabric sources through their SQL endpoint. Begin with the
[team Gold example](https://github.com/HoareLea/gold_data_access).
Record the query, extraction time and available source version or boundary.
Save a versioned extract to Blob when a required historical snapshot cannot be
recreated from the source.

If Fabric users need a particular delivery, the Data Platform team can add an
Azure Blob Storage shortcut under **Files** in the Bronze lakehouse, pointing
to that project folder. Fabric users can then read the source through OneLake
without maintaining a second copy. Agree the audience and a read-only connection
first because Fabric accesses the target using the connection identity. On the VM,
continue using the same Blob URL and Make commands. Add the shortcut only when
there is a Fabric consumer. [Microsoft’s Blob shortcut guide](https://learn.microsoft.com/en-us/fabric/onelake/shortcuts/create-blob-shortcut)

For a deployed app or API, give its managed identity read access to the project
container and configure an explicit published data/model version. Record that
version alongside the image digest for release and rollback. Add the Azure Blob
SDK when the application needs to read storage directly.
{% if cookiecutter.include_reference_examples == 'yes' %}

## Try the examples

The [Blob example](../examples/blob/README.md) uses synthetic UTC/kWh data to
demonstrate this flow. The [Fabric example](../examples/fabric/README.md) shows
a query using the Azure CLI sign-in. Run them from the project root.
{% endif %}
