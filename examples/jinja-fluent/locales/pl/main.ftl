page-title = Wspólny licznik
language-label = Język
language-button = Zmień język
intro = Otwórz tę stronę w dwóch kartach i wybierz w każdej inny język. Każde kliknięcie aktualizuje oba liczniki w wybranych językach.
counter-value = { $count ->
    [one] Zarejestrowano { $count } kliknięcie.
    [few] Zarejestrowano { $count } kliknięcia.
    [many] Zarejestrowano { $count } kliknięć.
   *[other] Zarejestrowano { $count } kliknięcia.
    }
increment-button = Dodaj jeden
reset-button = Wyzeruj
details-heading = Jak to działa
details-text = Licznik jest wspólny, a każda karta zachowuje wybrany język. Fluent tłumaczy licznik, Jinja renderuje jego HTML, a Datastar wprowadza aktualizacje na żywo.
fallback-heading = Zapasowe tłumaczenie
# fallback-message is intentionally absent; Fluent falls back to en-US.
javascript-required = Włącz JavaScript, aby korzystać z przycisków licznika i aktualizacji na żywo.
