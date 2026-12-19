#!/usr/bin/env python3
"""Generate private configuration for a fresh Outline installation."""

import argparse
import getpass
import json
import os
from pathlib import Path
import secrets
import subprocess
from urllib.parse import urlsplit
from uuid import uuid4


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="HTTPS origin with no path or trailing slash")
    parser.add_argument("admin_email", help="Email used to sign in to Dex")
    parser.add_argument("admin_name")
    parser.add_argument(
        "--generate-password",
        action="store_true",
        help="write a random password to a private local file",
    )
    args = parser.parse_args()

    origin = urlsplit(args.url)
    if (
        origin.scheme != "https"
        or not origin.hostname
        or origin.netloc != origin.hostname + (f":{origin.port}" if origin.port else "")
        or args.url != f"https://{origin.netloc}"
        or not origin.hostname.isascii()
        or any(char not in "abcdefghijklmnopqrstuvwxyz0123456789-." for char in origin.hostname)
    ):
        parser.error("URL must be an HTTPS origin, with no path or trailing slash")

    os.chdir(Path(__file__).resolve().parent)
    os.umask(0o077)
    paths = [Path(".env"), Path("dex.local.yaml"), Path(".outline-admin-password")]
    if any(path.exists() for path in paths):
        parser.error("Local configuration already exists. Preserve it or move it before initializing.")

    if args.generate_password:
        password = secrets.token_urlsafe(32)
    else:
        password = getpass.getpass("Outline account password: ")
        if password != getpass.getpass("Confirm password: "):
            parser.error("Passwords did not match")
        if not 14 <= len(password.encode()) <= 72 or "\n" in password or "\r" in password:
            parser.error("Use a password of 14 to 72 UTF-8 bytes")

    result = subprocess.run(
        ["htpasswd", "-niB", "-C", "12", "outline"],
        input=f"{password}\n",
        capture_output=True,
        text=True,
        check=True,
    )
    password_hash = result.stdout.strip().split(":", 1)[1]
    client_secret = secrets.token_hex(32)
    dex = {
        "issuer": f"{args.url}/dex",
        "storage": {"type": "sqlite3", "config": {"file": "/var/dex/dex.db"}},
        "web": {"http": "0.0.0.0:5556"},
        "oauth2": {"responseTypes": ["code"], "skipApprovalScreen": True},
        "enablePasswordDB": True,
        "staticClients": [
            {
                "id": "outline",
                "name": "Outline",
                "secret": client_secret,
                "redirectURIs": [f"{args.url}/auth/oidc.callback"],
            }
        ],
        "staticPasswords": [
            {
                "email": args.admin_email,
                "hash": password_hash,
                "username": args.admin_name,
                "name": args.admin_name,
                "userID": str(uuid4()),
            }
        ],
    }
    env = {
        "OUTLINE_URL": args.url,
        "OUTLINE_SECRET_KEY": secrets.token_hex(32),
        "OUTLINE_UTILS_SECRET": secrets.token_hex(32),
        "OUTLINE_DB_PASSWORD": secrets.token_hex(32),
        "DEX_CLIENT_SECRET": client_secret,
    }
    config = ["".join(f"{key}={value}\n" for key, value in env.items()), json.dumps(dex, indent=2) + "\n"]
    if args.generate_password:
        config.append(password + "\n")

    created = []
    try:
        for path, contents in zip(paths, config):
            with path.open("x", encoding="utf-8") as config_file:
                created.append(path)
                config_file.write(contents)
    except OSError:
        for path in created:
            path.unlink()
        raise

    print("Wrote private Outline and Dex configuration.")


if __name__ == "__main__":
    main()
