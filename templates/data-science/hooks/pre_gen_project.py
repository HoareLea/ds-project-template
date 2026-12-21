import keyword
import sys
from urllib.parse import urlsplit


package_name = {{ cookiecutter.package_name | string_literal }}
blob_project_url = {{ cookiecutter.blob_project_url | string_literal }}

if (
    not package_name.isascii()
    or not package_name.isidentifier()
    or keyword.iskeyword(package_name)
    or package_name.startswith("_")
    or package_name.endswith("_")
):
    print(
        "ERROR: Use an ASCII Python identifier starting with a letter and ending "
        "with a letter or digit. Python keywords are reserved."
    )
    sys.exit(1)

if blob_project_url:
    url = urlsplit(blob_project_url)
    if (
        url.scheme != "https"
        or not url.hostname
        or not url.path.strip("/")
        or url.query
        or url.fragment
        or url.username
        or url.password
    ):
        print("ERROR: Use an HTTPS Blob project URL without credentials or a query string.")
        sys.exit(1)
