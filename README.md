# Zapasowa Grażyna

Gdy domowy Home Assistant (a z nim bot Discord **Grażyna**) przestanie działać –
brak prądu, awaria serwera, brak internetu – po ok. 10–20 minutach pełna kopia bota
uruchamia się na GitHub Actions. Po powrocie domu kopia oddaje pracę razem z danymi.

Jak to działa:
- domowe HA co 2 min zostawia puls na prywatnym kanale `🔒┃grazyna-zapas` i co ~10 min
  wrzuca tam zaszyfrowaną kopię danych bota (tickety, konkursy, warny…)
- ten workflow co 10 min sprawdza puls; gdy dom milczy > 6 min, instaluje Home Assistanta,
  wczytuje dane i uruchamia **ten sam kod** integracji `discord_dom` (ochrona, weryfikacja,
  logi, filtr linków, tickety, muzyka…)
- po powrocie dom prosi kopię o oddanie pracy, przejmuje jej dane i dopiero wtedy łączy się z Discordem
- GitHub pozwala na 6 h na przebieg – przed limitem kopia zapisuje dane i uruchamia następną zmianę

Nie działa w kopii: sterowanie domem, AI przez lokalny OmniRoute, donaty z lokalnego API, panel WWW.

Sekrety repozytorium: `WPIS` (wpis integracji z tokenem), `ZAPAS` (kanał + klucz szyfrowania).
Test bez przejmowania bota: Actions → *Zapasowa Grażyna* → *Run workflow* → zaznacz **test**.
