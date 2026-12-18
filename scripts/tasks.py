"""Application tests for a disposable native runner. Credentials never enter chart values."""

import hashlib
import http.client
import json
import os
from pathlib import Path
import secrets
import socket
import struct
import subprocess
import sys
import time
from contextlib import contextmanager


def check(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def k(*args, body=None):
    return subprocess.check_output(
        ["kubectl", "-n", app, *args],
        input=json.dumps(body).encode() if body else None,
        timeout=360,
    )


def create(kind, name, **kwargs):
    api = kwargs.pop("apiVersion", "v1")
    k(
        "create",
        "-f",
        "-",
        body=dict(apiVersion=api, kind=kind, metadata=dict(name=name), **kwargs),
    )


def secret(name, values):
    create("Secret", name, immutable=True, type="Opaque", stringData=values)


def initialize():
    if app in ("victoria-logs-single", "grafana"):
        create("NetworkPolicy", "private", apiVersion="networking.k8s.io/v1",
               spec=dict(podSelector={}, policyTypes=["Ingress"], ingress=[]))
        if app == "grafana":
            secret("admin", {"admin-user": user, "admin-password": pw})
    elif app == "emqx":
        create("ServiceAccount", "emqx-private", automountServiceAccountToken=False)
        secret(
            "emqx-dashboard",
            dict(
                EMQX_DASHBOARD__DEFAULT_PASSWORD="DeskZ3!" + secrets.token_hex(20),
                EMQX_NODE__COOKIE=secrets.token_hex(32),
            ),
        )
        secret(
            "emqx-users",
            {"users.csv": f"user_id,password,is_superuser\nreader,{pw},false\n"},
        )
    elif app == "rustfs":
        secret("rustfs", dict(RUSTFS_ACCESS_KEY=user, RUSTFS_SECRET_KEY=pw))
    elif app == "valkey":
        secret("credentials", {"default": pw})
    elif app == "renovate":
        cfg = dict(
            platform="local",
            onboarding=False,
            requireConfig="ignored",
            dryRun="full",
            enabledManagers=["npm"],
            autodiscover=False,
        )
        secret("renovate-config", {"config.json": json.dumps(cfg)})
        create(
            "NetworkPolicy",
            "offline",
            apiVersion="networking.k8s.io/v1",
            spec=dict(
                podSelector=dict(
                    matchLabels={"app.kubernetes.io/instance": "renovate"}
                ),
                policyTypes=["Egress"],
                egress=[],
            ),
        )


@contextmanager
def tunnel(port):
    pf = subprocess.Popen(
        [
            "kubectl",
            "-n",
            app,
            "port-forward",
            "--address=127.0.0.1",
            "pod/" + pod,
            ":" + str(port),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    try:
        local = pf.stdout.readline().decode().split(" ->")[0].split(":")[-1]
        check(local.isdigit(), "service port unavailable")
        yield int(local)
    finally:
        pf.terminate()
        pf.wait(timeout=10)


def h(data):
    return hashlib.sha256(data).hexdigest()


def mqtt(port, seed):
    def length(s):
        return struct.pack("!H", len(s)) + s

    def send(c, h, payload):
        assert len(payload) < 128
        c.sendall(bytes([h, len(payload)]) + payload)

    def receive(c):
        def read(n):
            out = b""
            while len(out) < n:
                chunk = c.recv(n - len(out))
                if not chunk:
                    raise Exception("connection closed")
                out += chunk
            return out

        h, n = read(2)
        assert n < 128
        return h, read(n)

    def connect(password):
        c = socket.create_connection(("127.0.0.1", port), timeout=10)
        send(
            c,
            16,
            length(b"MQTT")
            + bytes([4, 194 if password else 2, 0, 30])
            + length(b"cdtest")
            + (length(b"reader") + length(password.encode()) if password else b""),
        )
        h, d = receive(c)
        assert h == 32 and d[:1] == b"\0"
        if password != pw:
            assert d[1] in (4, 5), "anonymous or invalid credentials accepted"
            c.close()
        else:
            assert d[1] == 0, "valid credential denied"
            return c

    connect("")
    connect("incorrect")
    topic = length(b"desk/test")
    if seed:
        with connect(pw) as c:
            send(c, 51, topic + b"\x00\x01" + testval.encode())
            assert receive(c) == (64, b"\x00\x01")
            send(c, 224, b"")
        time.sleep(4)
    with connect(pw) as c:
        send(c, 130, b"\x00\x02" + topic + b"\x00")
        assert receive(c) == (144, b"\x00\x02\x00")
        assert receive(c) == (49, topic + testval.encode())
        send(c, 224, b"")
    print(
        "MQTT login, denial, retained payload verified",
        "initial" if seed else "after restart",
    )


def rustfs_test(port, seed):
    def request(method, path, data=b"", signed=True):
        args = [
            "curl",
            "-q",
            "--noproxy",
            "*",
            "--max-time",
            "12",
            "-s",
            "-X",
            method,
            "-w",
            "\n%{http_code}",
            "http://127.0.0.1:" + str(port) + path,
        ]
        if signed:
            args += ["--aws-sigv4", "aws:amz:us-east-1:s3", "--config", "-"]
        if method == "PUT":
            args += [
                "--data-binary",
                data.decode(),
                "-H",
                "x-amz-content-sha256: " + h(data),
            ]
        r = subprocess.run(
            args,
            input=('user = "' + user + ":" + pw + '"\n').encode() if signed else b"",
            capture_output=True,
        )
        assert r.returncode == 0, "S3 connection"
        out, status = r.stdout.rsplit(b"\n", 1)
        if not signed:
            assert status == b"403", status
        else:
            assert status in (b"200", b"204"), (method, status)
        return out

    if seed:
        request("PUT", "/clusterdesk-fixture")
        request("PUT", "/clusterdesk-fixture/object", testval.encode())
    request("GET", "/clusterdesk-fixture/object", signed=False)
    assert h(request("GET", "/clusterdesk-fixture/object")) == h(testval.encode())
    print(
        "S3 access, anonymous denial, object SHA-256 passed",
        "initial" if seed else "restored",
    )


def valkey(port, seed):
    with socket.create_connection(("127.0.0.1", port), timeout=10) as sock:
        stream = sock.makefile("rb")

        def cmd(text):
            sock.sendall((text + "\r\n").encode())
            return stream.readline()

        check(cmd("PING").startswith(b"-NOAUTH"), "anonymous access")
        check(cmd("AUTH " + pw) == b"+OK\r\n", "authentication")
        check(cmd("SET outside denied").startswith(b"-NOPERM"), "prefix restriction")
        check(cmd("DEL desk:probe").startswith(b"-NOPERM"), "ACL restriction")
        if seed:
            check(cmd("SET desk:probe " + testval) == b"+OK\r\n", "write")
            time.sleep(3)
        check(
            cmd("GET desk:probe").startswith(b"$")
            and stream.readline().strip() == testval.encode(),
            "retained value",
        )


def request(port, method, path, data=None, headers=None, statuses=(200,)):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        conn.request(method, path, data, headers or {})
        res = conn.getresponse()
        body = res.read(2 << 20)
        check(res.status in statuses, f"{method} {path} returned {res.status}")
        return body
    finally:
        conn.close()


def logs(port, seed):
    args = json.loads(k("get", "pod", pod, "-o", "json"))["spec"]["containers"][0]["args"]
    check("--retentionPeriod=7d" in args and "--retention.maxDiskSpaceUsageBytes=1GiB" in args,
          "unexpected retention settings")
    if seed:
        request(port, "POST", "/insert/jsonline", json.dumps({"_msg": testval}) + "\n",
                {"Content-Type": "application/stream+json"}, (200, 204))
    for _ in range(30):
        rows = request(port, "GET", "/select/logsql/query?query=" + testval)
        if any(json.loads(row).get("_msg") == testval for row in rows.splitlines()):
            return
        time.sleep(1)
    raise RuntimeError("retained log missing")


def grafana(port, seed):
    import base64

    headers = {"Authorization": "Basic " + base64.b64encode(f"{user}:{pw}".encode()).decode(),
               "Content-Type": "application/json"}
    request(port, "GET", "/api/user", statuses=(401,))
    if seed:
        model = {"uid": testval, "title": testval, "panels": []}
        request(port, "POST", "/api/dashboards/db", json.dumps({"dashboard": model}), headers)
    body = request(port, "GET", "/api/dashboards/uid/" + testval, headers=headers)
    check(json.loads(body)["dashboard"]["title"] == testval, "dashboard missing")
    check(json.loads(request(port, "GET", "/api/health"))["database"] == "ok", "database unavailable")


def metrics(port, seed):
    def request(method, path, data=None):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=8)
        conn.request(method, path, data, {"Content-Type": "text/plain"})
        res = conn.getresponse()
        data = res.read()
        conn.close()
        check(res.status in (200, 204), "metrics request failed")
        return data

    if seed:
        request("POST", "/api/v1/import/prometheus", "desk_reading 73\n")
    for _ in range(30):
        result = json.loads(
            request(
                "GET",
                "/api/v1/query?nocache=1&query=last_over_time(desk_reading%5B1h%5D)",
            )
        )["data"]["result"]
        if len(result) == 1 and result[0]["value"][1] == "73":
            return
        time.sleep(1)
    raise RuntimeError("retained sample missing")


def renovate():
    cron = json.loads(k("get", "cronjob", "renovate", "-o", "json"))["spec"]
    check(cron["suspend"] and cron["concurrencyPolicy"] == "Forbid", "active schedule")
    check(
        not k("get", "jobs", "-l", "app.kubernetes.io/instance=renovate", "-o", "name"),
        "unexpected scheduled job",
    )
    job = cron["jobTemplate"]["spec"]
    check(job["activeDeadlineSeconds"] <= 300, "unbounded run")
    job["backoffLimit"] = 0
    (c,) = job["template"]["spec"]["containers"]
    check(
        {v["name"]: v["value"] for v in c["env"]}["RENOVATE_DRY_RUN"] == "full",
        "not a dry run",
    )
    c["command"] = [
        "sh",
        "-ec",
        """mkdir -p /tmp/sample
cd /tmp/sample
printf '%s' '{"name":"fixture","version":"1.0.0","private":true,"dependencies":{}}' > package.json
git init -q
git add package.json
git -c user.name=Fixture -c user.email=fixture@example.invalid commit -qm fixture
initial=$(git rev-parse HEAD)
renovate > /tmp/output 2>&1 || exit 12
grep -q 'Repository finished' /tmp/output || exit 13
test "$(git rev-parse HEAD)" = "$initial" || exit 14
test -z "$(git status --porcelain)" || exit 15
test "$(git branch --list | wc -l)" -eq 1 || exit 16""",
    ]
    create("Job", "dry-run", apiVersion="batch/v1", spec=job)
    k("wait", "--for=condition=complete", "job/dry-run", "--timeout=320s")
    k("delete", "job", "dry-run", "--cascade=foreground", "--wait")


if __name__ == "__main__":
    if not __debug__ or os.getenv("RUNNER_ENVIRONMENT") != "github-hosted":
        raise SystemExit(2)
    app = os.environ["APP"]
    work = Path(sys.argv[1])
    mode = sys.argv[2]
    data = work / "synthetic.json"
    if mode == "init":
        data.write_text(
            json.dumps(
                [
                    secrets.token_hex(18),
                    "fixture" + secrets.token_hex(5),
                    secrets.token_hex(14),
                ]
            )
        )
    pw, user, testval = json.loads(data.read_text())
    if mode == "init":
        initialize()
    elif app == "renovate":
        renovate()
    else:
        pod = sys.argv[3]
        port, task = {
            "rustfs": (9000, rustfs_test),
            "valkey": (6379, valkey),
            "emqx": (1883, mqtt),
            "victoria-metrics-single": (8428, metrics),
            "victoria-logs-single": (9428, logs),
            "grafana": (3000, grafana),
        }[app]
        with tunnel(port) as local:
            task(local, mode == "seed")
