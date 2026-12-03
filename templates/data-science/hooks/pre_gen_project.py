import keyword
import sys
from urllib.parse import urlsplit


package_name = {{ cookiecutter.package_name | tojson }}
blob_project_url = {{ cookiecutter.blob_project_url | tojson }}

if (
    not package_name.isascii()
    or not package_name.isidentifier()
    or keyword.iskeyword(package_name)
):
    print("ERROR: %s is not a valid Python package name!" % package_name)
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
