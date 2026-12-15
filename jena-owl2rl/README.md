# OWL 2 RL (GraphDB owl2-rl-optimized) -> Apache Jena / Fuseki

File: `owl2rl-optimized.rules` (306 assiomi + ~90 regole), `owl2rl-sameas.rules` (opzionale),
`config.ttl` (Fuseki + TDB2), `test.ttl` / `test.rq` (smoke test).

Stato: scritto ma NON eseguito (nessun Jena disponibile dove l'ho generato). Prima prova:
`fuseki-server --config=config.ttl`, carica `test.ttl` su `/owl2rl/data`, lancia `test.rq`
e cerca le violazioni con `SELECT * { ?s <http://example.org/owl2rl#violation> ?r }`.

Differenze rispetto a GraphDB: niente gestione interna di sameAs (vedi file dedicato);
helper `x:*` visibili nel grafo; consistenze come triple `x:violation` invece di errore in
scrittura; `[Cut]` ignorato; prp_key legato alla classe; inferenze in memoria (non persistite in TDB).
Il .pie non contiene alcune regole RL (es. cls-int2, cls-uni, cax-adc): non le ho aggiunte.
