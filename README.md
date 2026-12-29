# Fess UI Test

Automated UI testing suite for [Fess](https://fess.codelibs.org/) (Enterprise Search Server) using Playwright with Python. This repository provides end-to-end testing for Fess admin interface functionality across multiple versions and search engine configurations.

## Key Features

- **Multi-Version Testing**: Supports Fess 15.x and snapshot builds across different OS distributions (Debian, AL2023, Noble)
- **Multi-Engine Support**: Tests against OpenSearch 3.x
- **Admin UI Coverage**: Tests admin functionality including search configurations, dictionaries, user management, and content management
- **Docker-Based**: Fully containerized test environment with dynamic compose file selection
- **Multi-Language UI Testing**: Runs against all 16 supported Fess UI locales, defaulting to a random pick per run
- **Logging**: Logging with configurable levels and browser interaction tracking

## Tech Stack

- **Testing Framework**: [Playwright](https://playwright.dev/) 1.56.0 with Python
- **Containerization**: Docker & Docker Compose
- **Search Engines**: OpenSearch 3.10.1
- **Fess Versions**: 15.10.0 (stable), snapshot builds
- **Base Images**: Microsoft Playwright (Ubuntu Noble), CodeLibs Fess & OpenSearch

## Status

| Status | Fess | SearchEngine |
| ------ | ---- | ------------ |
| [![run-fessx-opensearch3](https://github.com/codelibs/fess-test-ui/actions/workflows/run-fessx-opensearch3.yml/badge.svg)](https://github.com/codelibs/fess-test-ui/actions/workflows/run-fessx-opensearch3.yml) | Fess (snapshot-deb) | OpenSearch 3 |
| [![run-fessx-al2023-opensearch3](https://github.com/codelibs/fess-test-ui/actions/workflows/run-fessx-al2023-opensearch3.yml/badge.svg)](https://github.com/codelibs/fess-test-ui/actions/workflows/run-fessx-al2023-opensearch3.yml) | Fess (snapshot-rpm) | OpenSearch 3 |
| [![run-fessx-noble-opensearch3](https://github.com/codelibs/fess-test-ui/actions/workflows/run-fessx-noble-opensearch3.yml/badge.svg)](https://github.com/codelibs/fess-test-ui/actions/workflows/run-fessx-noble-opensearch3.yml) | Fess (snapshot-noble) | OpenSearch 3 |
| [![run-fessx-slim-opensearch3](https://github.com/codelibs/fess-test-ui/actions/workflows/run-fessx-slim-opensearch3.yml/badge.svg)](https://github.com/codelibs/fess-test-ui/actions/workflows/run-fessx-slim-opensearch3.yml) | Fess (snapshot-slim) | OpenSearch 3 |
| [![run-fessx-slim-al2023-opensearch3](https://github.com/codelibs/fess-test-ui/actions/workflows/run-fessx-slim-al2023-opensearch3.yml/badge.svg)](https://github.com/codelibs/fess-test-ui/actions/workflows/run-fessx-slim-al2023-opensearch3.yml) | Fess (snapshot-slim-al2023) | OpenSearch 3 |
| [![run-fessx-slim-noble-opensearch3](https://github.com/codelibs/fess-test-ui/actions/workflows/run-fessx-slim-noble-opensearch3.yml/badge.svg)](https://github.com/codelibs/fess-test-ui/actions/workflows/run-fessx-slim-noble-opensearch3.yml) | Fess (snapshot-slim-noble) | OpenSearch 3 |
| [![run-fess15-al2023-opensearch3](https://github.com/codelibs/fess-test-ui/actions/workflows/run-fess15-al2023-opensearch3.yml/badge.svg)](https://github.com/codelibs/fess-test-ui/actions/workflows/run-fess15-al2023-opensearch3.yml) | Fess 15 (al2023) | OpenSearch 3 |
| [![run-fess15-noble-opensearch3](https://github.com/codelibs/fess-test-ui/actions/workflows/run-fess15-noble-opensearch3.yml/badge.svg)](https://github.com/codelibs/fess-test-ui/actions/workflows/run-fess15-noble-opensearch3.yml) | Fess 15 (noble) | OpenSearch 3 |

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Linux/macOS/Windows with Docker support

### Basic Usage

1. **Clone the repository**
   ```bash
   git clone https://github.com/codelibs/fess-test-ui.git
   cd fess-test-ui
   ```

2. **Build the test container**
   ```bash
   docker compose build
   ```

3. **Run tests** (specify both Fess version and search engine)
   ```bash
   # Fess 15.x with OpenSearch 3
   ./run_test.sh fess15 opensearch3
   ./run_test.sh fess15-al2023 opensearch3
   ./run_test.sh fess15-noble opensearch3

   # Fess snapshot builds with OpenSearch 3
   ./run_test.sh fessx opensearch3
   ./run_test.sh fessx-al2023 opensearch3
   ./run_test.sh fessx-noble opensearch3

   # Fess snapshot slim images with OpenSearch 3
   ./run_test.sh fessx-slim opensearch3
   ./run_test.sh fessx-slim-al2023 opensearch3
   ./run_test.sh fessx-slim-noble opensearch3
   ```

## Available Configurations

### Fess Versions
- `fess15` - Fess 15.10.0 (Debian-based)
- `fess15-al2023` - Fess 15.10.0 (Amazon Linux 2023)
- `fess15-noble` - Fess 15.10.0 (Ubuntu Noble)
- `fessx` - Latest snapshot (Debian-based)
- `fessx-al2023` - Latest snapshot (Amazon Linux 2023)
- `fessx-noble` - Latest snapshot (Ubuntu Noble)
- `fessx-slim` - Latest snapshot, slim image (Alpine)
- `fessx-slim-al2023` - Latest snapshot, slim image (Amazon Linux 2023)
- `fessx-slim-noble` - Latest snapshot, slim image (Ubuntu Noble)

### Search Engines
- `opensearch3` - OpenSearch 3.10.1

## Configuration

### Environment Variables

#### Core Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `FESS_URL` | `http://localhost:8080` | Fess instance URL |
| `FESS_USERNAME` | `admin` | Admin username |
| `FESS_PASSWORD` | `admin` | Admin password |
| `BROWSER_LOCALE` | (auto from `TEST_LANG`) | BCP47 locale for Playwright (e.g. `ja-JP`); leave unset to derive from `TEST_LANG` |
| `HEADLESS` | `false` (CI: `true`) | Run browser in headless mode |
| `TEST_LABEL` | (auto-generated) | Override test label generation |
| `TEST_MODULES` | `all` | Comma-separated list of modules to run |
| `TEST_LANG` | `random` | Fess UI locale (e.g. `ja`, `pt_BR`, `zh_CN`) or `random` |
| `TEST_LANG_SEED` | (unset) | Seed for deterministic random language selection |
| `FESS_LABEL_DIR` | `/labels` (in container) | Directory containing extracted `fess_label_*.properties` |
| `FESS_DICTIONARY_PATH` | (engine-specific) | Dictionary path for Fess |

#### Logging Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR) |
| `LOG_FILE` | `false` | Enable file logging |
| `LOG_DIR` | `logs` | Directory for log files |

#### Tracing Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `TRACE_ON_FAILURE` | `false` | Save Playwright traces for failed tests |
| `TRACE_ALL` | `false` | Save traces for all tests |
| `TRACE_DIR` | `traces` | Directory for trace files |

#### HTML Capture

| Variable | Default | Description |
|----------|---------|-------------|
| `HTML_CAPTURE` | `false` | Enable HTML capture (`true`, `false`, `on_failure`) |
| `HTML_CAPTURE_DIR` | `html_snapshots` | Directory for HTML snapshots |

### Custom Configuration

Create a `.env.local` file to override defaults:
```bash
FESS_URL=http://my-fess-instance:8080
FESS_USERNAME=testuser
FESS_PASSWORD=testpass
HEADLESS=true
```

### Language Configuration

Tests can run in any of Fess's 16 supported UI locales. By default a random
locale is picked per run, so weekly CI rotates through every language and
surfaces language-specific regressions over time.

Supported locales: `de, en, es, fr, hi, id, it, ja, ko, nl, pl, pt_BR, ru, tr, zh_CN, zh_TW`

#### Selecting a language

```bash
# German
TEST_LANG=de ./run_test.sh fessx opensearch3

# Brazilian Portuguese
TEST_LANG=pt_BR ./run_test.sh fessx opensearch3

# Random with seed (deterministic — for reproducing a CI failure)
TEST_LANG_SEED=12345 ./run_test.sh fessx opensearch3
```

The chosen language is logged in the startup banner, recorded in
`test_results.json` (`environment.selected_language`,
`environment.lang_seed`), and embedded in CI artifact filenames
(`test-results-<fess>-<engine>-<lang>`). Failure screenshots and
Playwright traces also gain a `<lang>` segment in their filenames so
weekly history is interpretable.

#### Reproducing a CI failure

```bash
# If you know the exact language:
TEST_LANG=pt_BR ./run_test.sh fessx opensearch3

# If you only know the seed (e.g. seed=12345 picked pt_BR):
TEST_LANG_SEED=12345 ./run_test.sh fessx opensearch3
```

#### Running a single module locally with a non-default language

`run_test.sh` extracts label files from the chosen Fess Docker image
into `./labels/`. For single-module local runs (without compose), use the
helper script and point `FESS_LABEL_DIR` at the extracted directory:

```bash
# 1. Extract labels from the Fess image (one-time per Fess version)
./scripts/extract_labels.sh ghcr.io/codelibs/fess:snapshot

# 2. Run the module
cd src && TEST_LANG=de FESS_LABEL_DIR="$(pwd)/../labels" \
    python -m fess.test.ui.admin.badword.add
```

## Testing Features

The test suite covers the following Fess admin functionality:

### Core Admin Features
- **Access Tokens**: Create, update, delete access tokens
- **Bad Words**: Suggestion exclusion word management
- **Boost Documents**: Document ranking boost configuration
- **Users & Groups**: User account and group management
- **Roles**: Role-based access control
- **Role-based search visibility**: crawl pages with role/group permissions and check what each signed-in user and an anonymous visitor can find (`TEST_MODULES=role_search`)
- **Labels**: Search result labeling
- **Tags**: Per-user tag management (Fess 15.9+)
- **Virtual Hosts**: Virtual host configuration
- **Page structure**: every admin screen listed in the sidebar has one heading that its title names
- **Console shell**: the admin pages load every stylesheet, script and font without an error, the side menu opens, closes and collapses (also on a phone-sized screen, with no sideways scroll), and the search log date range survives a search; on the 15.10 console the long forms open in tabs and short fields stand side by side (`TEST_MODULES=admin_shell`; it checks what the page offers, so it runs on Fess 15.9 and on the console of 15.10)
- **Themes**: Upload a theme ZIP, make it the default, check what an anonymous visitor gets, reject bad archives (Fess 15.9+)

### Search Page
- **Query forms**: trailing `?`, wildcards, fuzzy typos and quoted exact words
- **Result markup**: markup in a title or snippet is neutralised, not run
- **History**: Back/Forward, reload and deep links restore the same view
- **Click redirect**: `/go/` appends the `hash` parameter only when it is a fragment (Fess 15.10+)

### Storage
- **Storage page**: against [shelfgate](https://github.com/codelibs/shelfgate) (S3 API, the `storage01` service), create a directory, upload, list, download, edit tags and delete (`TEST_MODULES=storage`)
- **Storage crawl**: crawl a bucket with an `s3://` file crawling configuration and find the file (`TEST_MODULES=storage_crawl`)

Both need the `fess-storage-s3` plugin, which each `compose-fess*.yaml` installs with `FESS_PLUGINS`; change its version together with the Fess image.

### Search Configuration
- **Web Crawl Config**: Web crawling configuration management
- **Web Authentication**: crawl a page behind BASIC authentication with and without a Web Authentication entry, and see the 401 on the failure URL list (`TEST_MODULES=webauth_crawl`)
- **File Crawl Config**: File system crawling setup
- **Duplicate Hosts**: Duplicate content handling
- **Key Match**: Keyword matching rules
- **Elevate Words**: Search result elevation
- **Related Content**: Related content suggestions
- **Related Queries**: Related query suggestions

### Dictionary Management
- **Kuromoji**: Japanese morphological analysis dictionary
- **Synonyms**: Synonym dictionary management
- **Mapping**: Field mapping configurations
- **Protected Words**: Word protection rules
- **Stemmer Override**: Stemming override rules
- **Stop Words**: Stop word management

## Project Structure

```
fess-test-ui/
├── src/                              # Test source code
│   ├── main.py                       # Test execution entry point
│   ├── run.sh                        # Container startup script
│   └── fess/
│       └── test/
│           ├── __init__.py           # Test utilities and assertions
│           ├── logging_config.py     # Logging configuration
│           ├── result.py             # Test result collection
│           ├── metrics.py            # Performance metrics tracking
│           ├── capture/              # HTML capture module
│           │   ├── __init__.py
│           │   └── html_capture.py   # HTML snapshot capture
│           └── ui/
│               ├── context.py        # FessContext class for browser management
│               └── admin/            # Admin UI test modules
│                   ├── badword/      # Bad word management tests
│                   ├── user/         # User management tests
│                   ├── dict/         # Dictionary management tests
│                   └── ...           # Other admin feature tests
├── compose.yaml                      # Base test container configuration
├── compose-fess15.yaml               # Fess 15 configuration
├── compose-fessx.yaml                # Fess snapshot configuration
├── compose-opensearch3.yaml          # OpenSearch 3 configuration
├── run_test.sh                       # Test execution script
├── Dockerfile                        # Test container image
└── requirements.txt                  # Python dependencies
```

## Test Development

### Running Individual Tests

```bash
# Run specific test module
cd src
python -m fess.test.ui.admin.badword.add

# Run with custom Playwright instance
python fess/test/ui/admin/user/add.py
```

### Test Pattern

Each test module follows a consistent pattern:

```python
def setup(playwright: Playwright) -> FessContext:
    """Create and configure test context"""

def run(context: FessContext) -> None:
    """Execute test steps"""

def destroy(context: FessContext) -> None:
    """Clean up test context"""
```

### Adding New Tests

1. Create test module in appropriate `src/fess/test/ui/admin/` subdirectory
2. Implement `run(context)` function with Playwright interactions
3. Use localized selectors via `t(Labels.X)` (e.g., `f"text={t(Labels.MENU_SUGGEST)}"`), never hardcoded Japanese — the default run picks a random locale from all 16 supported UI locales
4. Add assertions using `assert_equal` and `assert_not_equal`
5. Update module `__init__.py` to include new test

### Running Unit Tests

Unit tests cover the i18n layer and `_normalize_text_selector`; they need no Docker
or browser:
```bash
python -m pytest tests/ -q
```
`tests/conftest.py` puts `src/` on `sys.path`. CI runs the same command via
`.github/workflows/unit-tests.yml` on push/PR to main (a push to a feature
branch alone does not trigger it).

### Test Output Directories

| Directory | Description |
|-----------|-------------|
| `test_results.json` | Test execution results |
| `test_metrics_history.json` | Historical performance metrics |
| `screenshots/` | Failure screenshots |
| `traces/` | Playwright trace files |
| `logs/` | Test execution logs |
| `html_snapshots/` | Captured HTML pages |

## Troubleshooting

### Common Issues

**Tests fail with timeout errors**
- Increase wait time or check if Fess is properly started
- Verify container networking connectivity

**Browser launch failures**
- Ensure Docker container has sufficient resources
- Check Playwright installation in container

**Assertion failures**
- Verify the label key still resolves and the Fess label text for the selected locale (`TEST_LANG`) still matches current Fess UI
- Check that the selector isn't longer than the element's text — `_normalize_text_selector` forces exact match, so a longer selector can never match
- Check if test data cleanup completed properly

### Debug Mode

Run tests with visible browser:
```bash
export HEADLESS=false
./run_test.sh fess15 opensearch3
```

### Log Analysis

Container logs provide detailed execution information:
```bash
docker compose logs test01
```

## Cleanup

### Remove Test Containers and Volumes

```bash
docker system prune -f
docker volume prune -f
```

### Reset Test Environment

```bash
docker compose down -v
docker compose build --no-cache
```

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/new-test`)
3. Add tests following existing patterns
4. Ensure all tests pass: `./run_test.sh fess15 opensearch3`
5. Submit pull request

### Code Style

- Follow existing Python patterns and naming conventions
- Use descriptive test method and variable names
- Include appropriate assertions and error handling
- Document complex test scenarios

## License

This project is licensed under the Apache License 2.0 - see the LICENSE file for details.
