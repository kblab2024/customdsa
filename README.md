# customdsa

A customization toolkit and detailed instructions for customization of [Digital Slide Archive](https://github.com/DigitalSlideArchive/digital_slide_archive) for use at China Medical University (中國醫藥大學).

## Features

1. **Custom translated HistomicsUI** — branded as **"中國醫藥大學數位切片資料庫"** with a Chinese-language homepage
2. **DSA Docker setting files** — ready-to-use `docker-compose.yml` with scripts to switch between the custom Chinese UI and the original English UI
3. **Mass student account creation** — a Python script to bulk-create student accounts from a CSV/TSV student list

---

## Quick Start

### Prerequisites

- Docker and Docker Compose installed on the host machine
- Python 3.6+ (for the student creation script)

### 1. Deploy DSA with the Custom Chinese UI

```bash
cd docker/

# Create and edit the environment file
cp .env.example .env
# Set DSA_USER to your host user id:
#   DSA_USER=$(id -u):$(id -g)
# Edit .env with the appropriate values

# Start DSA
docker compose up -d
```

The DSA instance will be available at `http://localhost:8080` (or the port configured in `.env`).

The homepage will display "中國醫藥大學數位切片資料庫" and the HistomicsUI viewer is accessible at `/histomics`.

### 2. Switch Between Custom and Original UI

```bash
cd docker/

# Switch to the original English UI
./switch-ui.sh original

# Switch back to the custom Chinese UI
./switch-ui.sh custom

# Check the current UI setting
./switch-ui.sh status
```

The script updates the provision configuration and restarts the Girder service to apply changes.

### 3. Mass-Create Student Accounts

Prepare a CSV file with the student list (see `scripts/sample_students.csv` for format):

```csv
login,password,firstName,lastName,email
student001,,王,小明,student001@mail.cmu.edu.tw
student002,,李,小華,student002@mail.cmu.edu.tw
```

- If the `password` field is left empty, a default password `<login>@dsa` is generated automatically.

Run the script:

```bash
# Dry run (preview without creating accounts)
python scripts/create_students.py \
    --api-url http://localhost:8080/api/v1 \
    --admin-login admin \
    --admin-password YOUR_ADMIN_PASSWORD \
    --student-list scripts/sample_students.csv \
    --dry-run

# Create the accounts
python scripts/create_students.py \
    --api-url http://localhost:8080/api/v1 \
    --admin-login admin \
    --admin-password YOUR_ADMIN_PASSWORD \
    --student-list scripts/sample_students.csv
```

---

## Project Structure

```
docker/
├── docker-compose.yml          # Docker Compose for DSA with custom UI support
├── provision.yaml              # Custom Chinese-branded provision configuration
├── provision.original.yaml     # Original English provision configuration
├── switch-ui.sh                # Script to switch between custom and original UI
└── .env.example                # Environment variable template

scripts/
├── create_students.py          # Mass student account creation script
└── sample_students.csv         # Sample student list (CSV format)
```

## Configuration Details

### Provision Files

The DSA instance is configured via YAML provision files. Key settings:

| Setting | Custom (Chinese) | Original (English) |
|---|---|---|
| `core.brand_name` | 中國醫藥大學數位切片資料庫 | Digital Slide Archive |
| `homepage.markdown` | Chinese welcome page | English welcome page |
| `histomicsui.webroot_path` | histomics | histomics |

### Default Admin Account

The default admin credentials (defined in `provision.yaml`) are:

- **Login:** `admin`
- **Password:** `password`

> **Important:** Change the default admin password after the first login.

## License

This project is intended for internal use at China Medical University.
