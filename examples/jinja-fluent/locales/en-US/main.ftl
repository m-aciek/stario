page-title = Shared counter
language-label = Language
language-button = Change language
intro = Open this page in two tabs and choose a different language in each. Every click updates both counters in their own language.
counter-value = { $count ->
    [one] The button has been clicked { $count } time.
   *[other] The button has been clicked { $count } times.
    }
increment-button = Add one
reset-button = Reset
details-heading = How it works
details-text = The count is shared, while each tab keeps its chosen language. Fluent translates the counter, Jinja renders its HTML, and Datastar applies live updates.
fallback-heading = Translation fallback
# Intentionally absent from Polish to demonstrate per-message fallback.
fallback-message = This message is available in English while its translation is being prepared.
javascript-required = Enable JavaScript to use the counter buttons and live updates.
