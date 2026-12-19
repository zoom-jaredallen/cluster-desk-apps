"""Build an immutable Preview snapshot. No cluster, local approvals or signing key required."""

import base64
import copy
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from candidates import ROOT, digest, encode, read, require, unique
from watch import number, prepare, PILOTS

ROOT_PATH = "applications/preview/"
FORMAT = "clusterdesk/preview-v1"
LIMIT = 32 << 20


def b64(b):
    return base64.b64encode(b).decode()


def raw(s):
    return base64.b64decode(s, validate=True)


def check_matrix(app, proof, jobs):
    rows = [j for j in jobs if j["app"] == app]
    require(
        sorted(j["arch"] for j in rows) == ["amd64", "arm64"]
        and all("sha256:" + j["proof"] == proof for j in rows),
        "native evidence mismatch",
    )


def advance(old, previous, version, pin):
    a, b = number(old), number(version)
    require(
        a[0] == b[0] and b >= a and (a != b or previous == pin),
        "major, rollback or republished chart",
    )
    return a != b


def load(path):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    require(path.stat().st_size <= LIMIT, "snapshot too large")
    envelope = json.loads(path.read_bytes(), object_pairs_hook=unique)
    pub = Ed25519PublicKey.from_public_bytes(
        raw((ROOT / "preview.pub").read_text().strip())
    )
    payload = raw(envelope["payload"])
    pub.verify(raw(envelope["signature"]), payload)
    data = json.loads(payload, object_pairs_hook=unique)
    require(data["format"] == FORMAT, "wrong channel")
    return data


def package(app, work, report, version):
    source = ROOT / "applications" / app
    base = work / "recipe"
    base.mkdir()
    template = read(source / "template.yaml")
    lock = read(source / "chart.lock.json")
    scenario = read(source / "scenario.json")
    require(
        scenario["policy"]["packageDigest"] == digest(encode(template)), "recipe drift"
    )
    template["metadata"]["version"] = version
    template["spec"]["distribution"].update(
        version=report["version"], archiveDigest=report["archive"]
    )
    if "manifest" in report:
        require(
            template["spec"]["distribution"]["manifestDigest"]
            == report["previousManifest"],
            "wrong source manifest",
        )
        template["spec"]["distribution"]["manifestDigest"] = report["manifest"]
    lock["archiveDigest"] = report["archive"]
    scenario["policy"]["packageDigest"] = digest(encode(template))
    for name, obj in (
        ("template.yaml", template),
        ("chart.lock.json", lock),
        ("scenario.json", scenario),
    ):
        (base / name).write_bytes(encode(obj))
    shutil.copyfile(source / "README.md", base / "README.md")
    shutil.copyfile(work / "new.tgz", base / "chart.tgz")
    outputs = []
    for i in range(2):
        target = work / f"packed-{i}"
        subprocess.run(
            ["deskapp", "application", "pack", base, target],
            stdout=subprocess.DEVNULL,
            check=True,
            timeout=60,
        )
        outputs.append(target.read_bytes())
    require(
        outputs[0] == outputs[1]
        and json.loads(outputs[0])["simulation"]["status"] == "eligible",
        "package did not qualify",
    )
    return outputs[0]


def verify_transition(current, candidate):
    # A reviewed recipe change needs its own package version and pair of
    # native jobs. It must never count as a compatible automatic chart update.
    before = copy.deepcopy(current["template"])
    after = candidate["template"]
    major, minor, patch = number(before["metadata"]["version"])
    require(number(after["metadata"]["version"]) == (major, minor, patch + 1),
            "expected a new patch package")
    before["metadata"]["version"] = after["metadata"]["version"]
    if before["metadata"].get("id") == "jellyfin":
        # Only the reviewed non-root profile may replace this baseline.
        require((major, minor, patch) == (1, 0, 1)
                and before["spec"]["compatibility"]["reconcilers"] == ["k3s", "flux"],
                "unexpected Jellyfin baseline")
        profile, = before["spec"]["deployment"]["profiles"]
        mount = profile["storage"][0]
        config = profile["configuration"]
        field = config["inputs"][0]
        fixed = config["fixedValues"]
        require(mount["input"] == field["id"] == "config"
                and "minimumCapacity" not in mount
                and "podSecurityContext" not in fixed and "securityContext" not in fixed,
                "unexpected settings binding")
        mount["minimumCapacity"] = "4Gi"
        field["help"] = "Choose a dedicated writable volume of at least 4 GiB with 2 GiB free."
        fixed["podSecurityContext"] = {"fsGroup": 16542}
        fixed["securityContext"] = dict(runAsNonRoot=True, runAsUser=16542, runAsGroup=16542,
                                        allowPrivilegeEscalation=False, capabilities={"drop": ["ALL"]})
    else:
        require(before["spec"]["compatibility"]["reconcilers"] == ["flux"],
                "unexpected controller transition")
        before["spec"]["compatibility"]["reconcilers"] = ["k3s"]
    require(
        before == after and current["lock"] == candidate["lock"],
        "changed chart or deployment",
    )


def add_artwork(card, artwork, add, directory=None):
    """Bind a reviewed local image to this upstream identity in signed cards."""
    app = card["id"]
    if app not in artwork:
        return
    entry = artwork[app]
    require(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", app)
            and card["website"] == entry["website"], "artwork identity mismatch")
    path = (directory or ROOT / "preview/icons") / (app + ".png")
    require(not path.is_symlink() and path.is_file()
            and 33 <= path.stat().st_size <= 65536, "invalid artwork file")
    data = path.read_bytes()
    require(digest(data) == entry["digest"]
            and data.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR")
            and all(1 <= int.from_bytes(data[i:i+4], "big") <= 512 for i in (16, 20))
            and b"acTL" not in data, "unreviewed or unsupported artwork")
    card["iconDigest"] = add(data)


def build(directory, jobs, previous, bootstrap):
    artwork = read(ROOT / "preview/artwork.json")
    offers = read(ROOT / "preview/offers.json")
    pins = read(ROOT / "packages.lock")
    transitions = read(ROOT / "preview/transitions.json")
    require(set(offers) == set(pins), "missing decision")
    files, profiles, listings, cards = {}, {}, [], []
    prior = {}
    if previous:
        before = previous["files"]
        root = json.loads(raw(before[ROOT_PATH + "root.json"]))
        for ref in root["shards"]:
            for row in json.loads(raw(before["blobs/sha256/" + ref["digest"][7:]])):
                prior[row["id"]] = row
        require(set(prior) <= set(offers), "use an explicit withdrawal")
    else:
        require(bootstrap, "missing previous release")

    def add(data):
        pin = digest(data)
        files["blobs/sha256/" + pin[7:]] = b64(data)
        return pin

    def retain(pin):
        if pin in previous["profiles"]:
            profile = profiles[pin] = previous["profiles"][pin]
            for field in ["archive", "render", "values"]:
                name = "blobs/sha256/" + profile[field][7:]
                files[name] = before[name]

    for app, decision in sorted(offers.items()):
        state = decision["state"]
        require(state in ("preview", "local", "pending", "withdrawn"), "unknown state")
        if state == "withdrawn":
            continue
        require(
            (app != "plex" or state == "pending")
            and (state != "preview" or app in PILOTS),
            "unsupported promotion",
        )
        initial = (ROOT / "preview/packages" / (app + ".json")).read_bytes()
        require(digest(initial) == pins[app], "unreviewed package")
        meta = json.loads(initial)["template"]["metadata"]
        require(meta["id"] == app, "wrong application")
        versions = []
        transition = False
        if app in prior:
            versions = list(prior[app]["versions"])
            if versions[-1]["digest"] != pins[app]:
                require(
                    transitions.get(app)
                    == {"from": versions[-1]["digest"], "to": pins[app]},
                    "changed baseline",
                )
                transition = len(versions) == 1
                if not transition:
                    require(
                        versions[-2]["digest"] == pins[app],
                        "unverified package history",
                    )
            for v in versions:
                pin = v["digest"]
                require(
                    add(raw(before["blobs/sha256/" + pin[7:]])) == pin,
                    "damaged history",
                )
                if state == "preview":
                    retain(pin)
        else:
            versions = [dict(version=meta["version"], digest=add(initial))]
        if state == "preview" and any(j["app"] == app for j in jobs):
            work = directory / app
            report = prepare(app, work, False, bootstrap)
            require(report["state"] in ("baseline", "candidate"), "no eligible chart")
            check_matrix(app, report["proof"], jobs)
            head = versions[0]
            current = json.loads(raw(files["blobs/sha256/" + head["digest"][7:]]))
            dist = current["template"]["spec"]["distribution"]
            changed = advance(
                dist["version"],
                dist["archiveDigest"],
                report["version"],
                report["archive"],
            )
            if transition:
                require(
                    report["state"] == "baseline"
                    and not changed
                    and os.getenv("ENROLL") == "true"
                    and os.getenv("PROFILE") == app,
                    "recipe change requires explicit native enrollment",
                )
                verify_transition(current, json.loads(initial))
                # Preserve the historical package, but retire its superseded proof.
                retired = profiles.pop(head["digest"])
                for field in ("archive", "values", "render"):
                    key = retired[field]
                    if not any(key in p.values() for p in profiles.values()):
                        files.pop("blobs/sha256/" + key[7:], None)
                changed = True
            if changed or head["digest"] not in profiles:
                major, minor, patch = number(head["version"])
                version = f"{major}.{minor}.{patch + int(changed)}"
                payload = package(app, work, report, version)
                if transition:
                    require(payload == initial, "unreviewed replacement package")
                pin = add(payload)
                if changed:
                    require(len(versions) < 12, "history limit")
                    versions.insert(0, dict(version=version, digest=pin))
                else:
                    require(pin == head["digest"], "baseline changed")
                chart = (work / "new.tgz").read_bytes()
                require(digest(chart) == report["archive"], "native archive changed")
                profiles[pin] = dict(
                    archive=add(chart),
                    values=add((work / "values.json").read_bytes()),
                    render=add((work / "render.yaml").read_bytes()),
                    proof=report["proof"],
                )
        if state == "preview":
            require(versions[0]["digest"] in profiles, "missing qualification")
        listings.append(
            dict(
                id=app,
                title=meta["title"],
                categories=meta["categories"],
                versions=versions,
            )
        )
        card = dict(
            id=app,
            digest=versions[0]["digest"],
            website=meta["website"],
            description=decision["description"],
            tags=decision["tags"],
        )
        if state == "pending":
            card["blocked"] = decision["blocked"]
        add_artwork(card, artwork, add)
        cards.append(card)
    shards = []
    for start in range(0, len(listings), 128):
        part = listings[start : start + 128]
        data = encode(part)
        shards.append(dict(digest=add(data), size=len(data), count=len(part)))
    revision = 1 if not previous else previous["revision"] + 1
    root = encode(
        dict(
            apiVersion="marketplace.clusterdesk.local/discovery/v1alpha1",
            publisher="cluster-desk",
            repository="preview",
            revision=revision,
            minHost="1.0.0",
            shards=shards,
        )
    )
    files[ROOT_PATH + "root.json"] = b64(root)
    files[ROOT_PATH + "cards.json"] = b64(
        encode(
            dict(
                apiVersion="marketplace.clusterdesk.local/presentation/v1alpha1",
                rootDigest=digest(root),
                cards=cards,
            )
        )
    )
    if (
        previous
        and profiles == previous["profiles"]
        and shards == json.loads(raw(before[ROOT_PATH + "root.json"]))["shards"]
        and cards == json.loads(raw(before[ROOT_PATH + "cards.json"]))["cards"]
    ):
        return None
    return dict(format=FORMAT, revision=revision, files=files, profiles=profiles)


def sign(data, seed):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    key = Ed25519PrivateKey.from_private_bytes(seed)
    for name in ("root.json", "cards.json"):
        path = ROOT_PATH + name
        data["files"][path + ".sig"] = b64(
            b64(key.sign(raw(data["files"][path]))).encode()
        )
    payload = encode(data)
    envelope = encode(dict(payload=b64(payload), signature=b64(key.sign(payload))))
    require(len(envelope) <= LIMIT, "snapshot too large")
    return envelope


if __name__ == "__main__":
    directory = Path(os.environ["RUNNER_TEMP"])
    draft = directory / "draft.json"
    if sys.argv[1] == "build":
        old = directory / "previous.json"
        previous = load(old) if old.exists() else None
        data = build(
            directory / "build",
            json.loads(os.environ["JOBS"]),
            previous,
            os.environ["BOOTSTRAP"] == "true",
        )
        if data:
            draft.write_bytes(encode(data))
        print("no change" if not data else f"staged Preview {data['revision']}")
    elif sys.argv[1] == "sign" and draft.exists():
        data = json.loads(draft.read_bytes(), object_pairs_hook=unique)
        output = directory / "preview.json"
        output.write_bytes(sign(data, raw(os.environ.pop("PREVIEW_ED25519"))))
        load(output)
        print(f"verified Preview {data['revision']} {digest(output.read_bytes())}")
