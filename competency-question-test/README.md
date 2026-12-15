# Competency-question tests

How many of the ECMO competency questions (CQs) pass under each reasoner, as opposed to
the construct-by-construct tests of [`reasoning-capability-test/`](../reasoning-capability-test/README.md).

| Folder | Triplestore | Status |
|---|---|---|
| [`fuseki/`](fuseki/README.md) | Apache Jena (Fuseki engine), built-in reasoners and the compiled rule profile | 155 CQs run on ECMO 0.3.1 + DUL 4.3; findings in the README |

GraphDB has not been run on the CQs; the folder layout follows the conventions of the
[root README](../README.md#conventions), so it can be added as `graphdb/`.
