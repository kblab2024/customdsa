#!/usr/bin/env python3
"""Mass-create student accounts on a Digital Slide Archive (DSA) instance.

This script reads a student list (CSV or TSV) and creates user accounts
via the Girder REST API. It requires admin credentials for authentication.

Usage:
    python create_students.py --api-url http://localhost:8080/api/v1 \\
        --admin-login admin --admin-password password \\
        --student-list students.csv

CSV format (with header row):
    login,password,firstName,lastName,email

TSV format (with header row):
    login\tpassword\tfirstName\tlastName\temail

If password is empty in the input file, a default password is generated
using the pattern: <login>@dsa
"""

import argparse
import csv
import json
import sys
import urllib.error
import urllib.parse
import urllib.request


def api_request(base_url, endpoint, method="GET", data=None, token=None):
    """Make a request to the Girder REST API.

    Args:
        base_url: Base API URL (e.g., http://localhost:8080/api/v1).
        endpoint: API endpoint path (e.g., /user/authentication).
        method: HTTP method.
        data: Dictionary of form data to send.
        token: Girder authentication token.

    Returns:
        Parsed JSON response.

    Raises:
        urllib.error.HTTPError: If the API returns an error.
    """
    url = base_url.rstrip("/") + "/" + endpoint.lstrip("/")
    encoded_data = None
    if data is not None:
        encoded_data = urllib.parse.urlencode(data).encode("utf-8")

    req = urllib.request.Request(url, data=encoded_data, method=method)
    if token:
        req.add_header("Girder-Token", token)
    if encoded_data is not None:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")

    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


def authenticate(base_url, login, password):
    """Authenticate with the Girder API and return the auth token.

    Args:
        base_url: Base API URL.
        login: Admin login username.
        password: Admin password.

    Returns:
        Authentication token string.
    """
    url = base_url.rstrip("/") + "/user/authentication"
    req = urllib.request.Request(url, method="GET")

    # Girder uses HTTP Basic Auth for the authentication endpoint
    import base64

    credentials = base64.b64encode(f"{login}:{password}".encode()).decode()
    req.add_header("Authorization", f"Basic {credentials}")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")

    with urllib.request.urlopen(req) as resp:
        result = json.loads(resp.read().decode("utf-8"))
        return result["authToken"]["token"]


def create_user(base_url, token, login, password, first_name, last_name, email):
    """Create a single user account via the Girder API.

    Args:
        base_url: Base API URL.
        token: Admin auth token.
        login: New user's login name.
        password: New user's password.
        first_name: New user's first name.
        last_name: New user's last name.
        email: New user's email address.

    Returns:
        Parsed JSON response with user details.
    """
    data = {
        "login": login,
        "password": password,
        "firstName": first_name,
        "lastName": last_name,
        "email": email,
    }
    return api_request(base_url, "/user", method="POST", data=data, token=token)


def read_student_list(filepath):
    """Read a student list from a CSV or TSV file.

    The file must have a header row. Recognized column names:
    login, password, firstName, lastName, email

    Args:
        filepath: Path to the student list file.

    Returns:
        List of dictionaries, each representing a student.
    """
    students = []
    with open(filepath, newline="", encoding="utf-8") as f:
        # Detect delimiter
        sample = f.read(4096)
        f.seek(0)
        if "\t" in sample.split("\n")[0]:
            delimiter = "\t"
        else:
            delimiter = ","

        reader = csv.DictReader(f, delimiter=delimiter)

        # Validate required columns
        required_columns = {"login", "firstName", "lastName", "email"}
        if reader.fieldnames is None:
            print("Error: Student list file is empty.", file=sys.stderr)
            sys.exit(1)
        actual_columns = set(reader.fieldnames)
        missing = required_columns - actual_columns
        if missing:
            print(
                f"Error: Missing required columns: {', '.join(sorted(missing))}",
                file=sys.stderr,
            )
            print(
                f"Found columns: {', '.join(reader.fieldnames)}",
                file=sys.stderr,
            )
            sys.exit(1)

        for row in reader:
            login = row["login"].strip()
            if not login:
                continue
            password = row.get("password", "").strip()
            if not password:
                password = f"{login}@dsa"
            students.append(
                {
                    "login": login,
                    "password": password,
                    "firstName": row["firstName"].strip(),
                    "lastName": row["lastName"].strip(),
                    "email": row["email"].strip(),
                }
            )
    return students


def main():
    parser = argparse.ArgumentParser(
        description="Mass-create student accounts on a DSA instance."
    )
    parser.add_argument(
        "--api-url",
        required=True,
        help="Girder API base URL (e.g., http://localhost:8080/api/v1)",
    )
    parser.add_argument(
        "--admin-login",
        default="admin",
        help="Admin username (default: admin)",
    )
    parser.add_argument(
        "--admin-password",
        default="password",
        help="Admin password (default: password)",
    )
    parser.add_argument(
        "--student-list",
        required=True,
        help="Path to CSV/TSV file with student information",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print actions without creating accounts",
    )
    args = parser.parse_args()

    # Read student list
    students = read_student_list(args.student_list)
    if not students:
        print("No students found in the input file.")
        return

    print(f"Found {len(students)} student(s) to create.")

    if args.dry_run:
        print("\n--- Dry Run (no accounts will be created) ---")
        for s in students:
            print(f"  Would create: {s['login']} ({s['firstName']} {s['lastName']}, {s['email']})")
        return

    # Authenticate
    print(f"\nAuthenticating as '{args.admin_login}'...")
    try:
        token = authenticate(args.api_url, args.admin_login, args.admin_password)
    except urllib.error.HTTPError as e:
        print(f"Authentication failed: {e}", file=sys.stderr)
        sys.exit(1)
    print("Authentication successful.")

    # Create accounts
    created = 0
    failed = 0
    for s in students:
        try:
            result = create_user(
                args.api_url,
                token,
                s["login"],
                s["password"],
                s["firstName"],
                s["lastName"],
                s["email"],
            )
            print(f"  Created: {s['login']} ({result.get('_id', 'N/A')})")
            created += 1
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            print(f"  Failed:  {s['login']} - {e.code} {body}", file=sys.stderr)
            failed += 1

    print(f"\nDone. Created: {created}, Failed: {failed}, Total: {len(students)}")


if __name__ == "__main__":
    main()
