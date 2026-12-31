"""Local administrative commands. Never print credentials or session tokens."""
import argparse
import http.cookiejar
import json
import ssl
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

root = Path(__file__).resolve().parents[1]
env = dict(line.split("=", 1) for line in (root / ".env").read_text().splitlines() if "=" in line)
url = "https://" + env["BIND_IP"] + ":" + env["PORT"]
ca = root / ".local/ca.crt"
client = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=str(ca))),
                                     urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()), urllib.request.ProxyHandler({}))


def api(path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(url + "/api/" + path, data=data,
                                    headers={"Content-Type": "application/json", "X-Monitor": "1"})
    with client.open(request, timeout=30) as reply:
        return json.load(reply)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["pair", "backup", "settings", "status"])
    parser.add_argument("--name", default="Mac mini")
    parser.add_argument("--collector", type=Path, default=root / "collector/main.py")
    args = parser.parse_args()
    api("login", {"password": env["DASHBOARD_PASSWORD"]})
    try:
        if args.command == "pair":
            code = api("code", {})["code"]
            subprocess.run([sys.executable, str(args.collector), "pair", "--url", url,
                            "--ca", str(args.collector.parent / "ca.crt" if (args.collector.parent / "ca.crt").exists() else ca),
                            "--name", args.name], input=code+"\n", text=True, check=True)
        elif args.command == "backup":
            start = int(time.time())
            api("backup", {})
            for _ in range(30):
                time.sleep(2)
                if api("data?start=1970-01-01&end=1970-01-01")["stats"]["saved"] >= start:
                    print("Sicherung abgeschlossen.")
                    return
            sys.exit("Keine Bestätigung innerhalb von 60 Sekunden")
        else:
            result = api("data")
            if args.command == "settings":
                print(json.dumps(result["settings"], ensure_ascii=False, indent=2))
                return
            rows = result['events']
            print("Events", len(rows), "Tokens", sum(e["total"] or 0 for e in rows),
                  "Chats inkl. Agenten", len(set(e['chat'] for e in rows)),
                  "Projekte", len(set(e['project'] for e in rows)), "News", len(result["news"]))
            print("Qualität", [d["quality"] for d in result["devices"]])
            print("Limits", len(result['limits']), {w["key"]: w for w in result['limits']})
    finally:
        api("logout", {})


if __name__ == "__main__":
    main()
