# Obstaculos de execucao — 10/12/2026

Os quatro diretorios anexos preservam jobs publicos, saida e resultados reais do
controlador Guest Control. Eles nao contem credenciais. As tentativas falharam
ANTES de abrir o shell convidado, com `Error starting guest session (current
status is: starting)`. Assim, nao houve compilacao Icarus nem simulacao desses
novos testbenches nessas tentativas. Nao sao falhas funcionais do RTL ou PASS.

A VM operacional `ASIC_ETAPA1` iniciou normalmente pelo VirtualBox. As Guest
Additions informaram versao 7.2.20 e o host VirtualBox 7.2.22. O estado foi
consultado como `running`; o framebuffer mostrou a tela de login asic com o
relogio em 20:04, que nao mudou nas capturas posteriores. Foi solicitada parada
normal ACPI, sem resposta observada. Pausa/retomada e salvamento/retomada do
estado tambem nao recuperaram Guest Control. Nenhum programa foi instalado nem
configuracao da VM foi alterada. A reinicializacao forcada da copia foi autorizada
pelo usuario. O reset simples nao recuperou o boot; um desligamento/boot completos
recuperaram Guest Control. As tres suites puderam entao executar. Nenhum reset
forcado ocorreu sem resposta.

`controle_negativo_automacao.json` corresponde a uma verificacao intencional no
host: um compilador inexistente fez o novo runner retornar codigo **1**, resumo
FAIL, zero PASS, zero simulacoes. O processo de conferencia desse controle
negativo confirmou o retorno esperado. Isso valida a propagacao de falha de
infraestrutura, e nao substitui compilacao/simulacao SystemVerilog.

A auditoria historica `Scripts/conferir_evidencias.py` passou: cinco RTL atuais,
TB original arquivado, 60 resultados/395201 checagens procedurais historicas e
hashes VCD preservados. `py_compile` dos scripts novos/alterados e `git diff
--check` tambem passaram. Nenhum desses checks e apresentado como simulacao
dos novos testes.
