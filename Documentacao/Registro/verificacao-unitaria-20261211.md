# Verificacao unitaria e integracao ampliada

Branch `feature/unit-testbenches`, base `main/d730696`.

Pull Request: https://github.com/JoaoGoncalvesPaesNunes/engg56-handshake-rtl/pull/13

Issue #5 atualizada com os resultados e o PR; cartao correspondente movido para
`In Review` no Project existente, sem criar itens adicionais ou fechar Issues.

O projeto tinha apenas o testbench completo. Foram adicionados testes isolados
de Sender e Receiver e ampliados os monitores do TB integrado, preservando
todos os cenarios antigos e os cinco RTL. O TB integrado continua em seu
caminho historico; os unitarios estao em `SystemVerilog/Testbenches`.

## Resultado verificavel

| Suite | Cenarios | Execucoes PASS | Checks |
|---|---:|---:|---:|
| Sender | 9 | 27 | 62.085 |
| Receiver | 10 | 30 | 130.689 |
| Integracao | 19 nomes (15 estimulos distintos) | 63 | 461.822 |
| Total | 38 pares suite/nome de CASE (33 simulacoes distintas por seed) | 120 | 654.596 |

Seeds 1/7/42; zero falhas na regressao final `unit_20261210_01`. As tres
compilacoes tiveram stderr vazio. O conferidor validou fontes atuais,
resumos, logs, planos, metricas e hashes dos VCDs. A baseline antiga de 60
continua preservada, auditada contra o TB original arquivado.

O alvo legado `regression` tambem executou 63 casos aprovados, em outro RUN_ID.
Nao entra na matriz de 120. Dois controles negativos em copias isoladas
confirmaram que os scoreboards detectam corrupcao e retornam codigo 1.

## Reproducao

```bash
make -f Makefile.simulation test_all RUN_ID=review_NOVO_ID SEEDS=1,7,42
python3 Scripts/conferir_verificacao.py --run-id review_NOVO_ID
```

Os alvos `test_sender`, `test_receiver`, `test_integration` e os tres `wave_*`
funcionam separadamente. GUI nao e dependencia da regressao.

## Erros e decisoes

- Guest Control nao iniciava sessoes na VM congelada. O usuario autorizou
  reinicializacao forcada; cold boot recuperou a execucao.
- O primeiro TB Receiver provocou abort interno do vvp 12 em `case(string)`.
  O despacho passou a `if/else` equivalente. Dez aborts foram preservados nos
  registros; reteste 10/10 e regressao final 120/120 passaram.
- Foram preservadas exportacoes PS reais de GTKWave e sua conversao para
  PNG/PDF. A captura direta Wayland apresentou limitacoes de desenho; isso
  esta documentado. Cinco graficos adicionais leem eventos reais dos VCDs
  e sao identificados como graficos derivados, nao screenshots.
- Os cinco modulos de projeto e configuracoes fisicas nao mudaram. As copias
  de injecao de erros estao isoladas da lista de fontes de sintese.

## Evidencias e revisao

- [Metodo, testes e limites](../VERIFICACAO_FUNCIONAL.md).
- [Matriz detalhada por execucao](../Verificacao/unit_20261210_01/MATRIZ_TESTES.csv).
- [Auditoria](../Verificacao/unit_20261210_01/AUDITORIA.json).
- [Figuras e exportacoes](../Figuras/VerificacaoFuncional/README.md).
- [Erros preservados](../Verificacao/diagnostico_20261210/README.md).
- [Resumo para outro assistente](../../RESUMO_VERIFICACAO_FUNCIONAL_PARA_CHATGPT.txt).

Relaciona-se a issue #5 e complementa o PR #11. Os arquivos de figuras do
colega e os PRs de sintese #9/#10/#12 nao foram alterados. Esta branch nao faz
merge em main nem fecha Issues automaticamente; a revisao do grupo continua
necessaria. Simulacao digital nao prova ausencia de metastabilidade ou
signoff fisico de CDC/STA.
