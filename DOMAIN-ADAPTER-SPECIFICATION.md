# Domain adapter specification

Each adapter declares its stable identity, entity, supported units, clock, data structures, registered methods, validation rules, source requirements and limitations. Sports supports dated league fixtures and team appearances. Climate supports annual station observations in ppm. General records define hypotheses and numerical or textual claims for which an executable method may still be needed.

A climate import is a JSON object with domain, title, url, entity, unit and rows. Each row is [calendar year, annual mean ppm, source-reported uncertainty ppm]. Years must be unique and finite positive means require nonnegative finite uncertainty. A sports row is [ISO date, league, season, home, away, home goals, away goals, source ID]. The unit is goals. Reject duplicate keys and malformed scores. Each import has a separate content-derived identity and can name its reference URL or document identifier.

Use `import_dataset` with a `dataset` object. Supply its returned ID as the plan's `parameters.dataset`. New rows never overwrite a prior dataset version. Up to 50,000 input rows are supported per import. The shared bootstrap consumes labeled blocks and finite measurements. Add a new adapter only when its units and sampling assumptions can be tested with an independently documented example. Importing an unfamiliar domain does not enable executable code.

Automatic scheduling and explicit execution check that the station identity matches the named Mauna Loa population. Measurements from another station stay available for independent future protocols. A question about conceding goals, a global quantity, or an unsupported weather effect remains unmapped.
