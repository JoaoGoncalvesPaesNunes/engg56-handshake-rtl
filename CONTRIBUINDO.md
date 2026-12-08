# Contribuir com o projeto

## Fluxo do grupo

1. Pegue uma issue atribuída a você.
2. Crie uma branch no próprio repositório a partir de `main`, com o nome da etapa: `etapa3/yosys`, `etapa4/nangate45`, `relatorio/base` etc. Quem não é integrante do grupo pode usar um fork.
3. Faça o trabalho na VM da disciplina e anote os comandos exatamente como rodou.
4. Abra **um pull request por issue**. A descrição já vem com o modelo de `.github/pull_request_template.md`: preencha todas as seções e escreva `Closes #N` para fechar a issue.
5. Copie a descrição para `Documentacao/Registro/NN-titulo-curto.md` (NN = número do PR) e adicione a linha no índice de `Documentacao/Registro/README.md`. Veja as instruções nesse README.
6. Peça a revisão de **outro integrante**. O merge só acontece depois dessa revisão.

## Regras do circuito e da verificação

- Mantenha a separação entre RTL sintetizável e testbench.
- Se alterar `SystemVerilog/`, rode `make -f Makefile.simulation regression RUN_ID=NOVO_ID SEEDS=1,7,42` no ambiente da disciplina. Não desabilite testes para obter aprovação.
- `Simulacao/etapa2_reg_02` é a referência histórica, não uma pasta para sobrescrever. Se o RTL mudar, a conferência dos hashes históricos apontará a diferença; gere evidências novas e explique a alteração no pull request. Não atualize o hash antigo apenas para suprimir a diferença.

## O que não entra no repositório

Não inclua imagens de VM, materiais originais do professor, senhas ou arquivos de configuração locais. Novas simulações são ignoradas pelo Git; selecione conscientemente as evidências necessárias à revisão. Dos fluxos de síntese, faça commit só dos relatórios, logs, netlists e imagens que o relatório usa, não da pasta `results/` inteira.

## Onde cada etapa guarda seus resultados

| Etapa | Pasta |
|---|---|
| Simulação e formas de onda | `Simulacao/`, `Documentacao/Figuras/` |
| Síntese lógica (Yosys) | `SinteseLogica/` |
| Síntese física (OpenROAD) | `SinteseFisica/nangate45/`, `SinteseFisica/sky130hd/` |
| Relatório técnico | `Relatorio/` |
