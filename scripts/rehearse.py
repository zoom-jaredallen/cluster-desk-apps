"""Local synthetic signing exercise. Never run in a pull request job."""
import argparse
import base64
import json
import subprocess
import tempfile
from pathlib import Path

from candidates import build, digest, encode, read, require, ROOT

VERSION = "marketplace.clusterdesk.local/v1"


def openssl(*args):
    return subprocess.check_output(["openssl", *args], stderr=subprocess.PIPE)


def identity(path):
    openssl("genpkey", "-algorithm", "ED25519", "-out", path)
    raw = openssl("pkey", "-in", path, "-pubout", "-outform", "DER")
    return base64.b64encode(raw[-32:]).decode()


def stage(directory, revision, packages, key):
    rows = []
    for name, content in sorted(packages.items()):
        rows.append(dict(id=name, title=name, version=json.loads(content)["files"]["template.yaml"]["metadata"]["version"], kind="application",
                         architectures=["amd64", "arm64"], minHost="1.5.0",
                         dependencies=[], permissions=[], cpuM=0, memoryMiB=0,
                         artifact="https://example.invalid/" + name + ".json",
                         digest=digest(content)))
    data = encode(dict(apiVersion=VERSION, publisher="fixture", repository="sandbox",
                       revision=revision, packages=rows))
    index = directory / "index.json"
    index.write_bytes(data)
    sig = openssl("pkeyutl", "-sign", "-rawin", "-in", index, "-inkey", key)
    (directory / "signature").write_bytes(base64.b64encode(sig))
    layer = directory / "blobs" / "sha256" / digest(data)[7:]
    layer.parent.mkdir(parents=True, exist_ok=True)
    layer.write_bytes(data)
    return layer


def confirm(directory, public, floor, packages, kit, expected=True):
    index = directory / "index.json"
    sig = directory / "signature"
    data = index.read_bytes()
    der = bytes.fromhex("302a300506032b6570032100") + base64.b64decode(public)
    pub = directory / "public.der"
    pub.write_bytes(der)
    raw = directory / "signature.bin"
    raw.write_bytes(base64.b64decode(sig.read_bytes(), validate=True))
    result = subprocess.run(["openssl", "pkeyutl", "-verify", "-rawin", "-pubin",
                             "-inkey", pub, "-keyform", "DER", "-sigfile", raw,
                             "-in", index], capture_output=True)
    obj = json.loads(data)
    ok = (result.returncode == 0 and obj["revision"] >= floor and
          obj["apiVersion"] == VERSION and obj["publisher"] == "fixture" and
          obj["repository"] == "sandbox" and
          all(row["kind"] == "application" for row in obj["packages"]))
    require(ok == expected, "unexpected signature or revision decision")
    if kit:
        policy = directory / "policy.json"
        grant = dict(publisher="fixture", repository="sandbox", publicKey=public,
                     kinds=["application"], minimumRevision=floor)
        policy.write_bytes(encode(dict(apiVersion=VERSION, grants=[grant], revoked=[])))
        for source in (["verify", index], ["oci", directory, digest(data)]):
            run = subprocess.run([kit, "registry", *source, sig, policy], capture_output=True)
            require((run.returncode == 0) == expected, "kit decision mismatch")
    if ok:
        hashes = {p["id"]: p["digest"] for p in obj["packages"]}
        require(hashes == {k: digest(v) for k, v in packages.items()}, "package mismatch")


def rehearse(kit):
    original = build(kit)
    require(read(ROOT / "candidates.lock") == {k: digest(v) for k, v in original.items()},
            "unreviewed candidate changes")
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        a, b = base / "a.pem", base / "b.pem"
        first, next_key = identity(a), identity(b)
        layer = stage(base, 1, original, a)
        confirm(base, first, 1, original, kit)
        confirm(base, first, 2, original, kit, False)
        confirm(base, next_key, 1, original, kit, False)
        try:
            confirm(base, first, 1, {**original, "jellyfin": b"corrupt"}, kit)
        except ValueError as error:
            require(str(error) == "package mismatch", "wrong rejection")
        else:
            raise ValueError("corruption accepted")
        if kit:
            layer.write_bytes(b"corrupt")
            result = subprocess.run([kit, "registry", "oci", base, "sha256:" + layer.name,
                                     base / "signature", base / "policy.json"], capture_output=True)
            require(result.returncode != 0, "altered OCI layer accepted")
        subset = {k: v for k, v in original.items() if k != "jellyfin"}
        stage(base, 2, subset, b)
        confirm(base, first, 2, subset, kit, False)
        confirm(base, next_key, 2, subset, kit)
        stage(base, 3, original, b)
        confirm(base, next_key, 3, original, kit)
    print("Passed offline signatures, corruption, rotation, revision floor and recovery")
    if kit:
        print("Passed deskapp offline and staged OCI layer checks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit")
    rehearse(parser.parse_args().kit)
