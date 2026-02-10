from pyiceberg.catalog.sql import SqlCatalog
from pyiceberg.schema import Schema
from pyiceberg.types import IntegerType, StringType, NestedField
from pyiceberg.exceptions import NoSuchTableError
import pyarrow as pa
import os
import duckdb

# Environment vars (from docker-compose)
DATABASE_URL = os.getenv("DATABASE_URL").replace("+asyncpg", "+psycopg2")  # Convert to psycopg2 for pyiceberg
MINIO_ENDPOINT = "http://minio:9000"
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY")
WAREHOUSE_BUCKET = "iceberg-warehouse"
WAREHOUSE_PATH = f"s3://{WAREHOUSE_BUCKET}/"

# Catalog config
catalog_config = {
    "uri": DATABASE_URL,
    "warehouse": WAREHOUSE_PATH,
    "s3.endpoint": MINIO_ENDPOINT,
    "s3.access-key-id": MINIO_ACCESS_KEY,
    "s3.secret-access-key": MINIO_SECRET_KEY,
    "py-io-impl": "pyiceberg.io.fsspec.FsspecFileIO",
}

catalog = SqlCatalog("production", **catalog_config)

# Sample schema
schema = Schema(
    NestedField(field_id=1, name="id", field_type=IntegerType(), required=True),
    NestedField(field_id=2, name="name", field_type=StringType(), required=False),
    NestedField(field_id=3, name="description", field_type=StringType(), required=False),
)

# Table identifier
TABLE_ID = ("farm_db", "items_iceberg")

def create_or_load_table():
    try:
        table = catalog.load_table(TABLE_ID)
    except NoSuchTableError:
        table = catalog.create_table(
            identifier=TABLE_ID,
            schema=schema,
        )
    return table

def append_sample_data(table):
    # Sample Arrow data (integrate with SQLModel if needed)
    data = pa.table({
        "id": [1, 2, 3],
        "name": ["item1", "item2", "item3"],
        "description": ["desc1", "desc2", "desc3"],
    })
    table.append(data)  # Append Arrow table directly

def read_as_arrow(table):
    return table.scan().to_arrow()  # Read to Arrow table

def query_with_duckdb(table_metadata_location):
    # Example DuckDB query on Iceberg (point to metadata for scanning)
    con = duckdb.connect()
    con.execute("INSTALL iceberg;")
    con.execute("LOAD iceberg;")
    result = con.execute(f"SELECT * FROM iceberg_scan('{table_metadata_location}')").arrow()
    return result