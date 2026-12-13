import json, os, re, requests
from pathlib import Path

SHOP = "https://puppetmart.base.shop"
TOPIC = os.environ["NTFY_TOPIC"]          # set as a GitHub secret
SEEN_FILE = Path("seen.json")
HEADERS = {"User-Agent": "Mozilla/5.0 (personal new-item checker)"}
ITEM_RE = re.compile(r'href="(?:https://puppetmart\.base\.shop)?/items/(\d+)"[^>]*>(.*?)</a>', re.S)

def get_items():
    r = requests.get(SHOP, headers=HEADERS, timeout=20)
    r.raise_for_status()
    items = {}
    for item_id, inner in ITEM_RE.findall(r.text):
        text = re.sub(r"<[^>]+>", " ", inner)
        text = re.sub(r"\s+", " ", text).strip()
        if item_id not in items or len(text) > len(items[item_id]):
            items[item_id] = text
    return items

first_run = not SEEN_FILE.exists()
seen = set(json.loads(SEEN_FILE.read_text())) if not first_run else set()

items = get_items()
print(f"Found {len(items)} items on the page")
if not items:
    raise SystemExit("Found 0 items - page layout may have changed")

for item_id, text in items.items():
    if item_id not in seen:
        seen.add(item_id)
        if first_run:
            continue
        print("NEW:", item_id, text)
        requests.post(f"https://ntfy.sh/{TOPIC}",
                      data=f"{text[:150]}\n{SHOP}/items/{item_id}".encode("utf-8"),
                      headers={"Title": "Puppet Mart: new item"}, timeout=20)

SEEN_FILE.write_text(json.dumps(sorted(seen)))
