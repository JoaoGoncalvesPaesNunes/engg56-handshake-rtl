# Matriz consolidada de verificacao

Run `unit_20261210_01`: **120 execucoes PASS**, zero falhas, **654596 verificacoes procedurais**.

| Testbench | Cenarios distintos | Execucoes PASS | Verificacoes |
|---|---:|---:|---:|
| sender | 9 | 27 | 62085 |
| receiver | 10 | 30 | 130689 |
| integration | 19 | 63 | 461822 |

A matriz CSV contem uma linha por execucao, com requisito, estimulo/cenario, esperado, obtido, status e evidencias. Um CASE pode ter varias seeds e configuracoes. Checagens sao avaliacoes procedurais repetidas, nao testes independentes ou percentual de cobertura. Os resultados historicos de 60 execucoes nao entram nesses totais.

Foram confrontados resumos/JSONs/logs, codigos de saida, hashes dos fontes atuais e VCDs. Isso nao comprova ausencia de metastabilidade, cobertura exaustiva, STA fisica ou signoff CDC.
