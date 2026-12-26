# Dependencies and licensing

Pinned Python runtime packages are installed from wheels with hash checks. The client lockfile records exact npm dependencies. The client build is shipped precompiled. esbuild (MIT) builds the UI. Playwright 1.62.0 (Apache-2.0) is a host-side test tool. The browser engines are installed separately under their own licenses. The optional QR generator uses qrcode-generator 2.0.4 (MIT) exclusively at build time.

**Compatibility exception.** The mandated Python 3.12 runtime is distributed under the Python Software Foundation license. Its required typing backport `typing-extensions` is PSF-2.0 as well. Treat the backport as subject to explicit approval where policy only lists MIT, Apache-2.0, BSD and PostgreSQL. No waiver is assumed. All other application packages below are MIT, Apache-2.0 or BSD. There is no GPL or AGPL application package in this list.

PostgreSQL 16 uses the PostgreSQL License. Valkey 8.1 uses BSD-3-Clause. The application imports the MIT-licensed redis-py client and uses **Valkey** as its server. It does not install a Redis server. This inventory describes the application packages. Base operating-system layers and their utilities have their own notices and are not covered by the package table.

See [NOTICE.txt](NOTICE.txt) for the included license texts. Upstream authorship credits in these notices belong to the packages. This file does not grant a license to the original application code.

## Server packages

| Package | Version | License |
|---|---|---|
| annotated-types | 0.8.0 | MIT |
| anyio | 4.16.0 | MIT |
| asyncpg | 0.30.0 | Apache-2.0 |
| click | 8.5.1 | BSD-3-Clause |
| fastapi | 0.119.0 | MIT |
| h11 | 0.16.0 | MIT |
| idna | 3.22 | BSD-3-Clause |
| pydantic | 2.12.3 | MIT |
| pydantic_core | 2.41.4 | MIT |
| redis | 5.2.1 | MIT |
| starlette | 0.48.0 | BSD-3-Clause |
| typing-inspection | 0.4.5 | MIT |
| typing_extensions | 4.16.0 | PSF-2.0 |
| uvicorn | 0.37.0 | BSD-3-Clause |

## Client packages contributing code to the bundle

| Package | Version | License |
|---|---|---|
| react | 18.3.1 | MIT |
| react-dom | 18.3.1 | MIT |
| scheduler | 0.23.2 | MIT |

