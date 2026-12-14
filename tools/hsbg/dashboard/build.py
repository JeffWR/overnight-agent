"""Build the Battlegrounds card + hero dashboard.

    python3 tools/hsbg/dashboard/build.py --out OUT_DIR [--art ART_DIR]

Writes OUT_DIR/index.html (copied from page.html next to this file) and
OUT_DIR/data.json (cards, heroes, your games) from data/hsbg/. If --art points at
a folder of HearthstoneJSON 256x art (<card id>.jpg) and Pillow is installed, it
also packs the art into two sprite sheets (cards.jpg, heroes.jpg); the page works
without them and just shows tribe-coloured tiles. Art: https://art.hearthstonejson.com/v1/256x/<id>.jpg
"""
import argparse, collections, csv, json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HS = ROOT / "data" / "hsbg"
HERE = Path(__file__).resolve().parent
COLS = 20
CARD_TILE = (120, 160)   # 3:4 portrait crop
HERO_TILE = (128, 128)

# Placements and MMR changes from reports/2026-12-13-round2/your-10-games.md
MMR = [214, 300, 87, 200, 2, 60, 141, -97, 158, None]
MMR_START = 5862


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def load():
    cards = json.load((HS / "profiles" / "cards.json").open())["cards"]
    heroes = list(csv.DictReader((HS / "processed" / "heroes.csv").open()))
    ht = collections.defaultdict(dict)
    for r in csv.DictReader((HS / "processed" / "hero_tribe.csv").open()):
        ht[r["hero"]][r["tribe"]] = num(r["impact_avg_place"])
    games = json.load((HS / "games" / "2026-12-12.json").open())
    return cards, heroes, ht, games


def build(out, art):
    cards, heroes, ht, games = load()
    by_name = {c["name"]: c["id"] for c in cards}
    C = [{k: c[k] for k in ("id", "name", "kind", "tier", "cost", "attack", "health", "tribes",
                             "keywords", "tags", "played", "avg_place", "lift", "lift_early",
                             "lift_late", "curve", "text", "labels", "rank_in_tier")} for c in cards]
    for c in C:
        if c["avg_place"] is not None:
            c["avg_place"] = round(c["avg_place"], 3)
    H = []
    for h in heroes:
        H.append({"id": h["id"], "name": h["name"], "armor": int(h["armor"] or 0),
                  "hp": h["hero_power"], "hp_text": h["hero_power_text"],
                  **{k: num(h[k]) for k in ("games", "pick_rate", "avg_place", "avg_place_shrunk",
                                             "win_pct", "top4_pct", "bottom2_pct", "avg_place_top25",
                                             "skill_gap", "combat_wr_t4_7", "combat_wr_t10_13")},
                  "tribes": ht.get(h["name"], {})})
    G, bought = [], collections.Counter()
    for i, g in enumerate(games):
        names = [n for r in g["rounds"] for n in r["buys"] + r["buy_spells"]]
        bought.update(names)
        G.append({"n": i + 1, "hero": g["hero"], "id": g["hero_card"], "place": g["placement"],
                  "rounds": len(g["rounds"]), "tier": max(r.get("tier", 1) for r in g["rounds"]),
                  "rerolls": sum(r["rerolls"] for r in g["rounds"]), "buys": len(names),
                  "mmr": MMR[i] if i < len(MMR) else None,
                  "hp": [r.get("health_end") for r in g["rounds"]]})
    mine = [{"id": by_name[n], "n": k} for n, k in bought.most_common() if n in by_name]
    data = {"cards": C, "heroes": H, "games": G, "mine": mine, "mmr_start": MMR_START}

    out.mkdir(parents=True, exist_ok=True)
    if art:
        data["sprites"] = sprites(art, out, [c["id"] for c in C],
                                  sorted({h["id"] for h in H} | {g["id"] for g in G}))
    (out / "data.json").write_text(json.dumps(data, separators=(",", ":")))
    shutil.copy(HERE / "page.html", out / "index.html")
    print(f"{len(C)} cards, {len(H)} heroes, {len(G)} games -> {out}")


def sprites(art, out, card_ids, hero_ids):
    try:
        from PIL import Image  # optional, only for packing art
    except ImportError:
        print("Pillow not installed: skipping sprite sheets")
        return None

    def sheet(ids, tile, box, name):
        rows = (len(ids) + COLS - 1) // COLS
        im = Image.new("RGB", (COLS * tile[0], rows * tile[1]), (40, 24, 18))
        idx = {}
        for i, cid in enumerate(ids):
            p = art / f"{cid}.jpg"
            if not p.exists():
                continue
            a = Image.open(p).convert("RGB").crop(box).resize(tile, Image.LANCZOS)
            im.paste(a, ((i % COLS) * tile[0], (i // COLS) * tile[1]))
            idx[cid] = i
        im.save(out / name, quality=78, optimize=True, progressive=True)
        return {"file": name, "cols": COLS, "rows": rows, "w": tile[0], "h": tile[1], "idx": idx}

    return {"cards": sheet(card_ids, CARD_TILE, (38, 8, 218, 248), "cards.jpg"),
            "heroes": sheet(hero_ids, HERO_TILE, (40, 6, 216, 182), "heroes.jpg")}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--art", type=Path)
    a = ap.parse_args()
    build(a.out, a.art)
