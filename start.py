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


async def _stan(s) -> dict:
    return await ZP.Kanal(s, TOKEN, CFG["kanal"]).odczyt()


def _opis(st: dict) -> str:
    t = time.time()
    return (f"dom {t - st['dom'][0]:.0f} s temu{' (restart)' if st['restart'] else ''}, "
            f"kopia {'nie działa' if st['gh'] == 0 else f'{t - st[chr(103) + chr(104)]:.0f} s temu'}")


async def sprawdz() -> None:
    async with aiohttp.ClientSession() as s:
        st = await _stan(s)
    print(_opis(st))
    wynik("uruchom", "true" if ZP.dom_milczy(st) else "false")


async def czuwaj() -> None:
    """Czekaj (maks. CZUWANIE_MIN) aż dom zamilknie; potem uruchom = true. Inaczej zleć następną zmianę czuwania."""
    limit = time.time() + float(os.environ.get("CZUWANIE_MIN", "300")) * 60
    n = 0
    async with aiohttp.ClientSession() as s:
        while time.time() < limit:
            try:
                if n % 3 == 0:  # co minutę: „czuwam” – dom wznowi czuwanie, gdyby ten puls zniknął
                    await ZP.Kanal(s, TOKEN, CFG["kanal"]).puls(ZP.CZUWAM, f"{time.time():.0f}")
                st = await _stan(s)
                if n % 30 == 0:
                    print(time.strftime("%H:%M:%S"), _opis(st), flush=True)
                if ZP.dom_milczy(st):
                    print(time.strftime("%H:%M:%S"), "DOM MILCZY –", _opis(st), flush=True)
                    wynik("uruchom", "true")
                    return
            except Exception as err:  # noqa: BLE001
                print("błąd sprawdzania:", err, flush=True)
            n += 1
            await asyncio.sleep(20)
    print("Koniec zmiany czuwania – zlecam następną", flush=True)
    await ZP._nastepna_zmiana()
    wynik("uruchom", "false")


async def przygotuj() -> None:
    ha = Path("ha"); (ha / ".storage").mkdir(parents=True, exist_ok=True)
    (ha / "custom_components").mkdir(exist_ok=True)
    cel = ha / "custom_components" / "discord_dom"
    if not cel.exists():
        cel.symlink_to(Path("ha-discord-dom/custom_components/discord_dom").resolve())
    (ha / "configuration.yaml").write_text(
        "homeassistant:\n  name: Grażyna – zapas\n  time_zone: Europe/Warsaw\n  country: PL\n  language: pl\n"
        "  unit_system: metric\n  latitude: 51.3\n  longitude: 17.7\n  elevation: 150\n"
        "logger:\n  default: warning\n  logs:\n    custom_components.discord_dom: info\n", encoding="utf-8")
    (ha / ".storage" / "core.config_entries").write_text(json.dumps(
        {"version": 1, "minor_version": 5, "key": "core.config_entries", "data": {"entries": [WPIS]}}), encoding="utf-8")
    (ha / ".storage" / "discord_dom.zapas").write_text(json.dumps(CFG), encoding="utf-8")
    # HTTP od razu jako „stable” (HA 2026.12 cofa niezatwierdzone zmiany z YAML po 5 min i restartuje = koniec kopii)
    (ha / ".storage" / "http").write_text(json.dumps({"version": 3, "minor_version": 2, "key": "http", "data": {
        "stable": {"server_port": 8123, "ssl_profile": "modern_v6", "cors_allowed_origins": [], "use_x_frame_options": True,
                   "ip_ban_enabled": True, "login_attempts_threshold": 5, "use_x_forwarded_for": True,
                   "trusted_proxies": ["127.0.0.1", "::1"], "created_at": "2026-12-04T00:00:00+00:00",
                   "error": None, "error_message": None, "ssl_peer_certificate_remote": False},
        "pending": None, "yaml_migration_done": True}}), encoding="utf-8")
    # onboarding zakończony i brak kont HA -> nikt nie przejmie tej instancji przez publiczny tunel
    (ha / ".storage" / "onboarding").write_text(json.dumps({"version": 4, "minor_version": 1, "key": "onboarding",
        "data": {"done": ["user", "core_config", "analytics", "integration"]}}), encoding="utf-8")
    async with aiohttp.ClientSession() as s:
        k = ZP.Kanal(s, TOKEN, CFG["kanal"])
        st = await k.odczyt()
        if st["stan"]:
            dane = await k.pobierz_stan(st["stan"][2], CFG["klucz"])
            panel = dane.pop("__panel__", None)
            if panel:
                (ha / ".storage" / "discord_dom.panel").write_text(json.dumps(panel, ensure_ascii=False), encoding="utf-8")
                print("Konta panelu: skopiowane")
            (ha / ".storage" / f"discord_dom.{WPIS['entry_id']}").write_text(json.dumps(
                {"version": 1, "minor_version": 1, "key": f"discord_dom.{WPIS['entry_id']}", "data": dane}, ensure_ascii=False), encoding="utf-8")
            print(f"Dane bota z {time.strftime('%d.%m %H:%M', time.gmtime(st['stan'][0]))} UTC ({st['stan'][1]})")
        else:
            print("UWAGA: brak kopii danych – bot wystartuje z pustymi ustawieniami")


asyncio.run({"sprawdz": sprawdz, "czuwaj": czuwaj, "przygotuj": przygotuj}[sys.argv[1]]())
