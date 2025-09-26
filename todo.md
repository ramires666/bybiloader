## Testing Plan

- [x] Analyze existing test infrastructure and identify basic functions to cover.
- [x] Modify `tests/test_integration.py` to use PostgreSQL for database connections instead of SQLite.
- [x] Review `app/downloader` and create/enhance unit tests for `client.py`, `downloader.py`, `progress.py`, and `validator.py`.
  - [x] Create unit tests for `app/downloader/client.py`.
  - [x] Create unit tests for `app/downloader/downloader.py`.
  - [x] Create unit tests for `app/downloader/progress.py`.
  - [x] Create unit tests for `app/downloader/validator.py`.
- [x] Review `app/processor` and create/enhance unit tests for `aggregation.py`, `aggregator.py`, `parser.py`, `processor.py`, `reader.py`, and `saver.py`.
  - [x] Implement `_get_files_in_date_range` in `app/processor/processor.py`.
  - [x] Create unit tests for `app/processor/aggregation.py`.
  - [x] Create unit tests for `app/processor/aggregator.py`.
  - [x] Create unit tests for `app/processor/parser.py`.
  - [x] Create unit tests for `app/processor/processor.py`.
  - [x] Create unit tests for `app/processor/reader.py`.
  - [x] Create unit tests for `app/processor/saver.py`.
- [x] Review `app/storage` and create/enhance unit tests for `database.py`, `manager.py`, `models.py`, and `service.py`.
  - [x] Create unit tests for `app/storage/models.py`.
  - [x] Create unit tests for `app/storage/database.py`.
  - [x] Create unit tests for `app/storage/service.py`.
  - [x] Create unit tests for `app/storage/manager.py`.
- [x] Review `app/web/services` and create/enhance unit tests for `data_service.py`, `download_service.py`, `processing_service.py`, and `settings_service.py`.
  - [x] Create unit tests for `app/web/services/data_service.py`.
  - [x] Create unit tests for `app/web/services/download_service.py`.
  - [x] Create unit tests for `app/web/services/processing_service.py`.
  - [x] Create unit tests for `app/web/services/settings_service.py`.
- [x] Review `app/web/api` and create/enhance unit tests for `data_api.py`, `download_api.py`, `job_api.py`, and `settings_api.py` (using Flask test client).
  - [x] Create unit tests for `app/web/api/data_api.py`.
  - [x] Create unit tests for `app/web/api/download_api.py`.
  - [x] Create unit tests for `app/web/api/job_api.py`.
  - [x] Create unit tests for `app/web/api/settings_api.py`.
- [x] Review `app/manager.py` and create/enhance unit tests for its core logic.
- [x] Add integration tests for the full data pipeline (download -> process -> store) in `tests/test_integration.py`.
- [x] Add integration tests for the web API endpoints in `tests/test_integration.py` (or a new integration test file).
- [-] Ensure all tests can be run successfully using `docker compose -f docker-compose.test.yml up --build --abort-on-container-exit`.
- [ ] Fix any errors that appear during test execution in Docker.
- [ ] Document the testing process and any new test cases in `README.md` or a new `TESTING.md` file.

## New Features

- [x] Add a new page to the web interface to view application logs.
