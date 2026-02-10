from fastapi import FastAPI, Depends
from sqlmodel import create_engine, SQLModel, Session, select
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.ext.asyncio import create_async_engine
import duckdb
import pyarrow as pa
from prometheus_fastapi_instrumentator import Instrumentator
from minio import Minio
import asyncio
from .iceberg import create_or_load_table, append_sample_data, read_as_arrow, query_with_duckdb, WAREHOUSE_BUCKET

app = FastAPI()

# ... (existing code)

minio_client = Minio("minio:9000", access_key="minioadmin", secret_key="minioadmin", secure=False)

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    
    # Create Minio bucket for Iceberg warehouse if not exists
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, lambda: minio_client.make_bucket(WAREHOUSE_BUCKET) if not minio_client.bucket_exists(WAREHOUSE_BUCKET) else None)

# ... (existing endpoints)

@app.get("/iceberg", response_model=bytes)  # Arrow-based response
async def handle_iceberg(session: AsyncSession = Depends(get_session)):
    # Create/load Iceberg table
    table = create_or_load_table()
    
    # Append sample data (in prod, use real data from Postgres or elsewhere)
    append_sample_data(table)
    
    # Read back as Arrow
    arrow_data = read_as_arrow(table)
    
    # Optional: Query with DuckDB for processing
    # metadata_location = table.metadata_location  # e.g., s3://.../metadata/v1.metadata.json
    # processed = query_with_duckdb(metadata_location)
    # For demo, just return raw read
    
    # Serialize to Arrow IPC
    sink = pa.BufferOutputStream()
    with pa.ipc.new_stream(sink, arrow_data.schema) as writer:
        writer.write_table(arrow_data)
    return sink.getvalue().to_pybytes()