## Text Analyzor

small text-analysis service with three ways to use it: a **web UI**, a
**JSON API**, and a **command-line tool**. Text is analysed with pure Python


---

## Features

- **Three input modes** - paste text, upload a `.txt` file (UTF-8, max 1 MB),
  or browse your history.
- **User accounts** - registration and login with hashed passwords (Argon2) and
  JWT auth stored in an HttpOnly cookie.
- **Per-user history** - the last 50 analyses for the signed-in user.
- **Rate limiting** - separate limits for auth and analysis endpoints.
- **CLI mode** - the same analysis engine, usable from a terminal.
- **Docker ready** - one command brings up PostgreSQL and the API together.
- **automated test** - test api result and functionality with one command.

---

## Getting started

## 1-Install dependencies

    ```bash
    uv sync
    ```

## 2-Configure environment variables

    copy .env.example to .env and fill the variables.

    ```bash
    cp .env.example .env
    ```

## 3-Run the app

    Development server (auto-reload, port **8000**):

    ```bash
    uv run fastapi dev 
    ```
    
    Or with Docker Compose (API on port **3000**, PostgreSQL on host port **5433**):

    ```bash
    docker compose up --build
    ```

---

## Environment Variables
    SECRET_KEY = "any secret key" -> for password hashing
    <!-- database variables -->
    POSTGRES_USER=textapp 
    POSTGRES_PASSWORD=devpassword
    POSTGRES_DB=text_history
    DATABASE_URL=postgresql+psycopg2://USER:PASSWORD@localhost:5432/DBNAME     (Full SQLAlchemy connection string)
    <!-- Rate limit variables -->
    AUTH_RATE_LIMIT = "5/minute"
    ANALYZE_RATE_LIMIT = "5/minute"

---

## Command-line usage

The CLI reuses the same analysis functions and needs no database or `.env`.

```bash
# Analyse a file
uv run main.py path/to/file.txt --stats

# Top 3 words only
uv run main.py path/to/file.txt --top-words 3

# Interactive mode (paste text, enter a path, or use default.txt)
uv run main.py
```

Available flags: `--stats`, `--summary`, `--top-words N`, `--uppercase`,
`--lowercase`, `--capitalize`, `--clean-punctuation`.

`--stats`, `--summary`, `--top-words` and the transform flags are mutually
exclusive in practice - the first match wins in the order listed above.

---
## Tests :
you can run tests as you like with the code below
```bash
#Automatically finds every test 
pytest 

#Runs the exact test file that you want
pytest path/to/test.py 
```
## Database tests

The database tests need a separate PostgreSQL database. Never point them at your app database.

### 1. Create the test database (first time only)

With Docker:

```bash
docker compose up -d db
docker compose exec db sh -c 'createdb -U "$POSTGRES_USER" test_database'
```

Or with PostgreSQL installed on your machine:

```bash
sudo -u postgres psql -c 'CREATE DATABASE test_database OWNER your_user;'
```

On later runs, you only need to start the database (`docker compose up -d db` for Docker).

### 2. Set the connection URL

Add this to your `.env` file:

```env
TEST_DATABASE_URL=postgresql+psycopg2://your_user:your_password@localhost:5432/test_database
```

Or export it in your shell:

```bash
export TEST_DATABASE_URL="postgresql+psycopg2://your_user:your_password@localhost:5432/test_database"
```

It must be a different database from the one in `DATABASE_URL`. If `TEST_DATABASE_URL` is not set, the database tests are skipped.

### 3. Run the tests

```bash
uv run pytest
```

### Optional: add fake data

To fill the test database with sample data:

```bash
uv run python -m tests.fake_db
```