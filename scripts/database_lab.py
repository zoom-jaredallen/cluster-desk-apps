"""Compare chart-native storage layouts offline. No credentials or manifests leave the check."""
import argparse
import base64
from pathlib import Path
import secrets

from candidates import ROOT, read, require
from images import verify_image
from review import inspect_chart


def check_postgres(objects):
    db, = (o for o in objects if o and o["kind"] == "StatefulSet")
    claim, = db["spec"]["volumeClaimTemplates"]
    require(claim["spec"]["resources"]["requests"]["storage"] == "8Gi", "review database sizing")
    services = {o["metadata"]["name"] for o in objects if o and o["kind"] == "Service"
                and o["spec"].get("type", "ClusterIP") == "ClusterIP"
                and any(p["port"] == 5432 for p in o["spec"]["ports"])}
    refs = {o["metadata"]["name"]: o for o in objects if o and o["kind"] == "Secret"}

    def value(name, key):
        ref = refs[name]
        if key in ref.get("stringData", {}):
            return ref["stringData"][key]
        return base64.b64decode(ref["data"][key], validate=True).decode()

    require(value("test-authentik", "AUTHENTIK_WEB__BASE_URL") == "http://localhost:9000",
            "missing or unexpected lab base URL")
    host = value("test-authentik", "AUTHENTIK_POSTGRESQL__HOST")
    password = value("test-authentik", "AUTHENTIK_POSTGRESQL__PASSWORD")
    require(host == "test-postgresql" and host in services, "database host mismatch")
    require(password and password == value(host, "password"), "database credential mismatch")


def compare(folder, metadata):
    sqlite, = read(ROOT / "review/gitea.json")["charts"]
    require(sqlite["values"]["gitea"]["config"]["database"]["DB_TYPE"] == "sqlite3",
            "review SQLite settings")
    local = inspect_chart(sqlite, folder)
    require("StatefulSet" not in local["kinds"] and "TCP/5432" not in local["servicePorts"]
            and "PersistentVolumeClaim/settings" in local["externalInputs"], "review SQLite storage")
    print("Gitea SQLite uses the existing volume without a database StatefulSet.")
    chart, = read(ROOT / "review/authentik.json")["charts"]
    image = read(ROOT / "postgres-lab.lock")
    if metadata:
        verify_image(metadata, image)
    source, pin = image["ref"].split("@")
    require(source == "docker.io/library/postgres:17.11-trixie", "review PostgreSQL version")
    chart["images"].append({"ref": source.split(":")[0] + "@" + pin})
    # Supply synthetic inputs through stdin for this render only. Never install them.
    password = secrets.token_hex(24)
    chart["values"].update(
        authentik={"secret_key": secrets.token_hex(32), "postgresql": {"password": password},
                   "web": {"base_url": "http://localhost:9000"}},
        postgresql={"enabled": True, "image": {"digest": pin},
                    "auth": {"password": password, "postgresPassword": secrets.token_hex(24)}})
    facts = inspect_chart(chart, folder, check_postgres)
    require(facts["createdClaims"] == 1 and facts["createdSecrets"] == 2
            and facts["externalServices"] == facts["mutableImages"] == 0, "database layout changed")
    print("authentik lab profile uses the bundled PostgreSQL Service and one 8 GiB claim.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, required=True)
    parser.add_argument("--metadata", type=Path)
    args = parser.parse_args()
    compare(args.archives, args.metadata)
