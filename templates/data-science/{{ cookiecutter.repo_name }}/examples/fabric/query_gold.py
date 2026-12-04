"""Read a small sample from the team's Fabric Gold endpoint using az login."""

import mssql_python
from azure.identity import AzureCliCredential

SERVER = (
    "xlsa7jghvp7erb4swq4ite3eaa-uzfnsdt6xhbenj4xilvjqabzmi."
    "datawarehouse.fabric.microsoft.com"
)
DATABASE = "de_lakehouse_gold"
QUERY = """
SELECT TOP (5)
    sector,
    region,
    floorAreaM2 AS floor_area_m2
FROM dbo.d_building
WHERE floorAreaM2 > 0
ORDER BY sector, region, floorAreaM2
"""


def main():
    connection = mssql_python.connect(
        f"Server={SERVER};Database={DATABASE};Encrypt=yes;TrustServerCertificate=no;",
        token_provider=AzureCliCredential(),
        timeout=30,
    )
    try:
        cursor = connection.cursor()
        cursor.execute(QUERY)
        print([column[0] for column in cursor.description])
        for row in cursor.fetchall():
            print(row)
    finally:
        connection.close()


if __name__ == "__main__":
    main()
