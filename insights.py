"""Read only. Never log Instagram responses or credentials."""
import os
import requests

BASE = "https://graph.instagram.com/v23.0"


def get(path, **params):
    r = requests.get(f"{BASE}/{path}", params=params, timeout=15,
                     headers={"Authorization": "Bearer "+os.environ["IG_TOKEN"]})
    if not r.ok:
        code = r.json().get("error", {}).get("code")
        raise RuntimeError(f"Instagram HTTP {r.status_code}, API code {code}")
    return r.json()["data"]


def metrics(mid):
    rows = get(f"{mid}/insights", metric="reach,saved,shares,views")
    return {r["name"]: r["values"][0]["value"] for r in rows if r.get("values")}


if __name__ == "__main__":
    user = os.getenv("IG_USER_ID") or "me"
    import sys
    if "--due" in sys.argv:
        from growth import datetime, IST
        start = datetime.now(IST).replace(hour=9,minute=0,second=0,microsecond=0)
        recent = get(f"{user}/media", fields="timestamp,media_product_type", limit=25)
        already = any(i["media_product_type"] == "REELS" and
                      datetime.fromisoformat(i["timestamp"].replace("Z","+00:00")) >= start
                      for i in recent)
        print("false" if already else "true")
        sys.exit()
    items = get(f"{user}/media", fields="id,media_product_type")
    reel = next(i for i in items if i["media_product_type"] == "REELS")
    print("::notice::Available Reel metrics " + ", ".join(metrics(reel["id"])))
