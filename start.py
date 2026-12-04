"""Zapasowa Grażyna na GitHub Actions.

  python start.py sprawdz   -> czy dom milczy? (zapisuje uruchom=true/false do $GITHUB_OUTPUT)
  python start.py przygotuj -> tworzy katalog ha/ z konfiguracją HA, wpisem integracji i danymi bota

Sekrety (env): WPIS – wpis integracji discord_dom z core.config_entries (z tokenem),
               ZAPAS – {"kanal": id kanału zapasu, "klucz": klucz Fernet}.
"""
import asyncio, json, os, sys, time
from pathlib import Path

import aiohttp

sys.path.insert(0, str(Path("ha-discord-dom/custom_components/discord_dom").resolve()))
import zapas as ZP  # noqa: E402  (moduł z integracji – ten sam protokół co w domu)

WPIS, CFG = json.loads(os.environ["WPIS"]), json.loads(os.environ["ZAPAS"])
TOKEN = WPIS["data"]["token"]


def wynik(k: str, v: str) -> None:
    print(f"{k}={v}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"{k}={v}\n")


async def sprawdz() -> None:
    async with aiohttp.ClientSession() as s:
        st = await ZP.Kanal(s, TOKEN, CFG["kanal"]).odczyt()
    teraz = time.time()
    dom, gh = teraz - st["dom"][0], teraz - st["gh"]
    print(f"puls domu: {dom/60:.1f} min temu, puls GitHuba: {'brak' if st['gh'] == 0 else f'{gh/60:.1f} min temu'}")
    wynik("uruchom", "true" if dom > ZP.MARTWY_PO and (st["gh"] == 0 or gh > ZP.MARTWY_PO) else "false")


async def przygotuj() -> None:
    ha = Path("ha"); (ha / ".storage").mkdir(parents=True, exist_ok=True)
    (ha / "custom_components").mkdir(exist_ok=True)
    cel = ha / "custom_components" / "discord_dom"
    if not cel.exists():
        cel.symlink_to(Path("ha-discord-dom/custom_components/discord_dom").resolve())
    (ha / "configuration.yaml").write_text(
        "homeassistant:\n  name: Grażyna – zapas\n  time_zone: Europe/Warsaw\n  country: PL\n  language: pl\n"
        "  unit_system: metric\n  latitude: 51.3\n  longitude: 17.7\n  elevation: 150\n"
        "http:\nlogger:\n  default: warning\n  logs:\n    custom_components.discord_dom: info\n", encoding="utf-8")
    (ha / ".storage" / "core.config_entries").write_text(json.dumps(
        {"version": 1, "minor_version": 5, "key": "core.config_entries", "data": {"entries": [WPIS]}}), encoding="utf-8")
    (ha / ".storage" / "discord_dom.zapas").write_text(json.dumps(CFG), encoding="utf-8")
    async with aiohttp.ClientSession() as s:
        k = ZP.Kanal(s, TOKEN, CFG["kanal"])
        st = await k.odczyt()
        if st["stan"]:
            dane = await k.pobierz_stan(st["stan"][2], CFG["klucz"])
            (ha / ".storage" / f"discord_dom.{WPIS['entry_id']}").write_text(json.dumps(
                {"version": 1, "minor_version": 1, "key": f"discord_dom.{WPIS['entry_id']}", "data": dane}, ensure_ascii=False), encoding="utf-8")
            print(f"Dane bota z {time.strftime('%d.%m %H:%M', time.gmtime(st['stan'][0]))} UTC ({st['stan'][1]})")
        else:
            print("UWAGA: brak kopii danych – bot wystartuje z pustymi ustawieniami")


asyncio.run({"sprawdz": sprawdz, "przygotuj": przygotuj}[sys.argv[1]]())
