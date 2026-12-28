# -*- coding: utf-8 -*-
"""poe.ninja'nin acik ekonomi API'sinden PoE 2 fiyatlarini alir, fiyatlar.json yazar.
GitHub Actions'ta calisir; oyuncunun bilgisayari poe.ninja'ya hic istek atmaz (poe.ninja kurali: masaustu programlar kendi sunucusundan gecsin)."""
import datetime, json, os, sys, time, urllib.error, urllib.parse, urllib.request

LIG = os.environ.get("LIG", "Conquerors of Wraeclast")
KOK = os.environ.get("KOK", "https://poe.ninja/poe2/api/economy")
KIM = "poe2-helper-fiyat/1.0 (+https://github.com/%s)" % os.environ.get("GITHUB_REPOSITORY", "kisisel-kullanim")
BORSA = ["Currency", "Fragments", "Abyss", "UncutGems", "LineageSupportGems", "Essences", "SoulCores", "Idols", "Runes", "Ritual", "Expedition", "Delirium", "Breach", "Verisium", "Forgemarks"]
UNIQUE = ["UniqueWeapons", "UniqueArmours", "UniqueAccessories", "UniqueFlasks", "UniqueJewels", "UniqueCharms", "UniqueTablets", "UniqueSanctumRelics"]
ARA = float(os.environ.get("ARA", "1.5"))


def al(yol, tip):
    u = f"{KOK}/{yol}/overview?" + urllib.parse.urlencode({"league": LIG, "type": tip})
    for deneme in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": KIM, "Accept": "application/json"}), timeout=30) as r:
                time.sleep(ARA); return json.load(r)
        except urllib.error.HTTPError as e:
            print(tip, e.code)
            if e.code in (403, 404): return None          # engellendiyse israr etme
        except (OSError, ValueError) as e: print(tip, e)
        time.sleep(20 * (deneme + 1))
    return None


def yuvarla(x): return round(x) if x >= 100 else round(x, 1)
def taze(): return os.path.exists("fiyatlar.json") and time.time() - datetime.datetime.strptime(json.load(open("fiyatlar.json", encoding="utf-8"))["tarih"] + " +0300", "%Y-%m-%d %H:%M %z").timestamp() < 100 * 60

def main():
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule" and taze(): return print("Liste yeni, atlandi")
    fiyat, unique = {}, {}
    for t in BORSA:
        j = al("exchange/current", t)
        if not j: continue
        ad, kur = {i["id"]: i["name"] for i in j["items"]}, j["core"]["rates"]["exalted"]
        for l in j["lines"]:
            if l["id"] in ad and l.get("primaryValue"): fiyat[ad[l["id"]]] = yuvarla(l["primaryValue"] * kur)
        if t == "Currency":
            fiyat["Divine Orb"] = yuvarla(kur); fiyat["Exalted Orb"] = 1.0; fiyat["Chaos Orb"] = yuvarla(kur / j["core"]["rates"]["chaos"])
    j = al("stash/current/item", "PrecursorTablets")
    if j:
        for l in j["lines"]:
            if l.get("listingCount", 0) < 20: continue    # 5 ilanlik fiyata guvenme
            v = yuvarla(l["primaryValue"] * j["core"]["rates"]["exalted"])
            fiyat[f"{l['name']}|{l.get('variant', '')}"] = v; fiyat[l["name"]] = min(v, fiyat.get(l["name"], v))
    for t in UNIQUE:
        j = al("stash/current/item", t)
        if not j: continue
        for l in j["lines"]:
            if l.get("corrupted") or not l.get("primaryValue"): continue
            v = yuvarla(l["primaryValue"] * j["core"]["rates"]["exalted"]); unique[l["name"]] = min(v, unique.get(l["name"], v))
    if len(fiyat) < 300 or "Divine Orb" not in fiyat:
        sys.exit(f"Eksik veri ({len(fiyat)} fiyat), eski dosya kaliyor.")
    simdi = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).strftime("%Y-%m-%d %H:%M")
    with open("fiyatlar.json", "w", encoding="utf-8") as f:
        json.dump({"tarih": simdi, "kaynak": "poe.ninja", "lig": LIG, "fiyat": fiyat, "unique": unique}, f, ensure_ascii=False, indent=0)
    print(len(fiyat), "fiyat,", len(unique), "unique yazildi")


if __name__ == "__main__": main()
