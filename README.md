# CDC Data Export System

This is a production-ready, containerized data export system utilizing Change Data Capture (CDC) principles to efficiently synchronize large datasets.

## Features

- **Asynchronous Processing**: Export jobs are handled using FastAPI's `BackgroundTasks`, returning a `202 Accepted` immediately so as not to block the API.
- **Memory Efficient**: Database results are streamed to a CSV file using SQLAlchemy's `yield_per` (server-side cursor equivalent pattern), preventing out-of-memory errors on large tables.
- **Watermarking**: Tracks export state efficiently, updating atomically upon successful export.
- **Idempotent DB Seeding**: Uses an SQL script mounted to the `postgres` container's entrypoint to auto-seed 100,000+ realistic records during initialization.
- **JSON Structured Logging**: Clear, machine-readable logs for export job lifecycle events.

## Setup Instructions

1.  **Clone the repository** (or navigate to this directory).
2.  **Ensure Docker and Docker Compose are installed**.
3.  **Start the services**:
    ```bash
    docker-compose up --build
    ```
4.  The application will wait for the PostgreSQL database to be healthy. During the database initialization, the `seeds/init.sql` script will automatically populate the database with over 100,000 user records (this may take a few seconds).
5.  The API will be available at `http://localhost:8080`.

## API Endpoints

### 1. Health Check
*   **GET** `/health`
*   Returns `200 OK` with system status.

### 2. Full Export
*   **POST** `/exports/full`
*   **Headers**: `X-Consumer-ID: <consumer-id-string>`
*   Starts a background task to export all non-deleted users to a CSV file in `./output`.

### 3. Incremental Export
*   **POST** `/exports/incremental`
*   **Headers**: `X-Consumer-ID: <consumer-id-string>`
*   Starts a background task to export only users updated since the consumer's last watermark, excluding soft-deleted users.

### 4. Delta Export
*   **POST** `/exports/delta`
*   **Headers**: `X-Consumer-ID: <consumer-id-string>`
*   Starts a background task to export all changed users, including an `operation` column (INSERT, UPDATE, DELETE).

### 5. Get Watermark
*   **GET** `/exports/watermark`
*   **Headers**: `X-Consumer-ID: <consumer-id-string>`
*   Returns the consumer's current watermark (`lastExportedAt`), or `404 Not Found`.

## Testing and Coverage

To run the test suite and view coverage, execute the following command while the `app` container is running:

```bash
docker-compose exec app pytest tests/ --cov=app --cov-report=term-missing
```

The test suite provides high coverage for both the API endpoints and the background export logic.
