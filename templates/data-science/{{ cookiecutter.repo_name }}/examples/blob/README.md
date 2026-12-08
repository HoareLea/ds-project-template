# Files in Blob storage

This exercise uses synthetic, non-negative consumption readings. Each value is already
energy in kWh for one interval. All timestamps have a UTC offset. The expected
total is 6.0 kWh.

## Set up the project location

Follow the [new-project instructions](../../docs/data.md#start-a-new-project)
if the project does not yet have a private container. If you left the URL blank
when generating the repository, fill in `blob_project_url` in `conf/storage.yaml`.
Confirm the [Entra data-access role](../../docs/data.md#access-prerequisites) with IT.
Install Azure CLI and AzCopy as described in the [VM setup](../../docs/data.md#set-up-access-on-the-vm),
and run `make setup` once. From the project root, sign in when needed and check access:

```bash
az login
make data-list
```

The Make commands read the configured URL and reuse your Azure CLI sign-in.

## Receive and fetch a delivery

Give the synthetic source file its own delivery path in the project container.

```bash
make data-push SOURCE=examples/blob/readings.csv DEST=raw/blob-demo/delivery-001/readings.csv
```

Fetch the delivery as an analyst would on another VM.

```bash
make data-pull SOURCE=raw/blob-demo/delivery-001/readings.csv DEST=data/01_raw/blob-demo/delivery-001/readings.csv
sha256sum examples/blob/readings.csv data/01_raw/blob-demo/delivery-001/readings.csv
```

The hashes should match. Review AzCopy's failed and skipped counts. An existing
destination is skipped by `--overwrite=false`, so verify its hash before reusing it.
Give a changed delivery a fresh delivery ID.

## Process locally

```bash
uv run --locked python examples/blob/process_readings.py \
  data/01_raw/blob-demo/delivery-001/readings.csv \
  data/04_model_output/blob-demo/run-001/total.csv
```

The command creates a new CSV containing `total_energy_kwh` and `6.0`. It creates
the output exclusively, so choose a fresh run directory when repeating the exercise.
The local transformation can also be tried directly against `examples/blob/readings.csv`
before connecting to storage.

## Publish an output

```bash
make data-push SOURCE=data/04_model_output/blob-demo/run-001/total.csv DEST=outputs/blob-demo/run-001/total.csv
sha256sum data/01_raw/blob-demo/delivery-001/readings.csv \
  data/04_model_output/blob-demo/run-001/total.csv
git rev-parse HEAD
```

After the project's first commit, record the source URI and hash, output URI and
hash, and producing commit in the analysis or release record. Confirm that the
upload completed before sharing the versioned output URI with a consumer.
Publish reusable tables under `processed/` and released reports or results under
`outputs/`. Keep disposable intermediates local.
