# ENGG56 — Handshake assíncrono de quatro fases

Projeto acadêmico de circuitos integrados digitais da UFBA, disciplina ENGG56, professor Wagner Luiz Alves de Oliveira, semestre 2026.2.

O RTL transfere um bloco de **16 palavras de 16 bits** entre Sender/CLK_A e Receiver/CLK_B usando REQ/ACK de quatro fases e bundled-data. As interfaces externas usam valid/ready. Há uma transação por reset, sincronizadores de dois FF para controles e liberação de reset independente por domínio.

**Etapa 2 validada:** 60 execuções aprovadas, zero falhas ou omissões, 18 nomes de CASE (nem todos com estímulo distinto), seeds 1/7/42 e variações de clocks/fases. Os fontes correspondem exatamente aos hashes simulados na VM do professor. A checagem preliminar do Yosys não encontrou latches. A implementação física de Nangate45 e Sky130HD foi concluída até o GDS (resultados e limites em [SinteseFisica](SinteseFisica/README.md)) e a síntese lógica independente está em [SinteseLogica](SinteseLogica/README.md). O relatório técnico é um entregável à parte.

**Verificação ampliada aprovada na VM:** 120 execuções, zero falhas, seeds 1/7/42 e 654.596 checagens procedurais. Sender: 9 nomes de CASE/27 execuções; Receiver: 10/30; integração: 19/63. Por seed, as 40 configurações geram apenas 33 simulações distintas (Sender 8, Receiver 10, integração 15; ver seção 8 da metodologia). Os 60 PASS históricos permanecem preservados e separados. Veja [metodologia e resultados](Documentacao/VERIFICACAO_FUNCIONAL.md) e a [matriz rastreável](Documentacao/Verificacao/unit_20261210_01/MATRIZ_TESTES.md). Em 12/12/2026 o CASE `backpressure_stability` passou a segurar todas as palavras da saída (não só a 1ª), e a reexecução `unit_20261212_m6` no host deu 120/120 PASS e 660.752 checagens (integração com 16 simulações distintas por seed; [matriz](Documentacao/Verificacao/unit_20261212_m6/MATRIZ_TESTES.md)).

## Estudar os três testbenches

O [guia em PDF](Documentacao/Guias/ENGG56_Guia_dos_Tres_Testbenches.pdf) explica Sender, Receiver e integração, todos os cenários, as 120 execuções aprovadas e os comandos para cada teste na VM. Inclui formas de onda, roteiro de apresentação e as pendências verificadas no GitHub em 12/12/2026. É material de estudo, separado do relatório final da disciplina.

Os testbenches ampliados fazem parte desta versão integrada.

## Obter o projeto

```bash
git clone https://github.com/JoaoGoncalvesPaesNunes/engg56-handshake-rtl.git
cd engg56-handshake-rtl
```

Também é possível baixar o código em **Code → Download ZIP** no GitHub. Não é preciso clonar a máquina virtual para ler o RTL e a documentação.

## Executar as simulações

O ambiente validado é a VM Linux da disciplina: Icarus Verilog/vvp 12.0, GNU Make 4.3 e Python 3.12.3. O runner usa somente a biblioteca padrão do Python e exige **Python 3.11 ou superior**. GTKWave é necessário apenas para abrir ondas; Yosys é opcional para a análise estrutural. Nenhuma instalação é feita pelos scripts.

Na VM ou em um ambiente Linux com essas ferramentas disponíveis, execute a partir da raiz do repositório:

```bash
make -f Makefile.simulation
make -f Makefile.simulation compile RUN_ID=compilacao_local_01
make -f Makefile.simulation sim RUN_ID=nominal_local_01 CASE=nominal_complete SEED=1
make -f Makefile.simulation regression RUN_ID=regressao_local_01 SEEDS=1,7,42
```

Use sempre um RUN_ID novo: o runner recusa sobrescrever resultados. `run` é alias de `sim`; `wave` abre a GUI explicitamente. Os novos resultados ficam em `Simulacao/<RUN_ID>` e são ignorados pelo Git. Não há alvo `clean` destrutivo.

Para os três níveis de verificação, sem abrir interfaces gráficas:

```bash
make -f Makefile.simulation test_sender RUN_ID=sender_local_01 SEEDS=1,7,42
make -f Makefile.simulation test_receiver RUN_ID=receiver_local_01 SEEDS=1,7,42
make -f Makefile.simulation test_integration RUN_ID=integracao_local_01 SEEDS=1,7,42
make -f Makefile.simulation test_all RUN_ID=consolidada_local_01 SEEDS=1,7,42
python3 Scripts/conferir_verificacao.py --run-id consolidada_local_01
```

As saídas ficam separadas em `Simulacao/Sender`, `Receiver`, `Integracao` e `Regressoes`. `test_all` produz resumo JSON e CSV; o conferidor valida fontes/logs/VCDs e gera a matriz rastreável. `TEST_CASE=nome` seleciona um cenário da suíte independente; `CASE` continua sendo a seleção dos comandos antigos. Os alvos `wave_sender`, `wave_receiver` e `wave_integration` abrem a onda aprovada mais recente, ou a execução indicada por `RUN_ID`.

### Alvos de verificação

```bash
make -f Makefile.simulation help
make -f Makefile.simulation all          # todos, para no primeiro erro; código != 0 se algum falhar
make -f Makefile.simulation unit         # unitários sender/receiver
make -f Makefile.simulation cdc-unit     # unitários reset_sync/cdc_sync
make -f Makefile.simulation e2e          # regressão de integração
make -f Makefile.simulation stress       # estresse de clock
make -f Makefile.simulation defeitos     # defeito injetado em cópias (exige FAIL)
make -f Makefile.simulation metaestabilidade
```

Cada alvo imprime seu tempo (`[tempo]`). Cópias, logs e VCDs pesados dos alvos novos ficam em `Simulacao/verificacao/<RUN_ID>` (ignorado pelo Git); use `RUN_ID` novo a cada execução nos alvos individuais. No `all`, **não** passe `RUN_ID` (cada sub-alvo gera o seu): com `RUN_ID` fixo, os runners de `unit` e `e2e` colidem na mesma pasta e o `all` falha.

As evidências completas da ampliação estão nas quatro subpastas `unit_20261210_01`. Para auditá-las sem simular novamente, execute `python3 Scripts/conferir_verificacao.py --run-id unit_20261210_01 --output-dir /tmp/auditoria_NOVO_ID`. O diretório de saída deve ser novo. A matriz já publicada pode ser lida diretamente, sem gerar outra cópia.

Para conferir os arquivos já publicados, sem simular novamente:

```bash
python3 Scripts/conferir_evidencias.py
```

Esse comando verifica hashes dos fontes e VCDs e confronta os 60 resultados individuais com o resumo. Ele não executa uma nova simulação.

## Abrir formas de onda

```bash
make -f Makefile.simulation wave \
 VCD=Simulacao/etapa2_reg_02/003_nominal_complete_s1_a20_b30_p0_7/waveform.vcd \
 GTKW=Simulacao/etapa2_reg_02/003_nominal_complete_s1_a20_b30_p0_7/waveform.gtkw
```

Cada cenário tem VCD, configuração GTKWave, logs, comando e resultado JSON próprios. Os casos 004/005/006 mostram lacunas e backpressure; 010/011/012, resets intermediários; 018, reinício após reset.

## Organização e documentação

- `SystemVerilog/`: cinco módulos RTL e o testbench de integração no caminho histórico.
- `SystemVerilog/Testbenches/`: `tb_sender.sv` e `tb_receiver.sv`, sem inclusão nas fontes de síntese.
- `Configuracoes/GTKWave/`: sinais agrupados para as três verificações.
- `Scripts/`: runner portátil e conferência das evidências.
- `Documentacao/`: [arquitetura](Documentacao/ARQUITETURA.md), [interfaces](Documentacao/INTERFACES.md), FSMs, [reset e CDC](Documentacao/RESET_E_CDC.md), decisões e [matriz de requisitos](Documentacao/MATRIZ_REQUISITOS.md).
- `Documentacao/Diagramas/`: cinco diagramas Mermaid editáveis.
- `Simulacao/etapa2_reg_02/`: 60 execuções finais preservadas, incluindo VCDs.
- `LOGS/`: checagem Yosys preliminar, validação GTKWave e versões das ferramentas.
- `SinteseLogica/`: síntese lógica independente (Yosys/ORFS, Nangate45 e Sky130HD).
- `SinteseFisica/`: configurações, SDC, layouts e resultados da implementação física.

O [relatório de testes](Documentacao/RESULTADOS_TESTES.md) documenta 395.201 verificações procedurais e 63 transações completas nos 60 testes, incluindo reinícios e resets que abortam blocos parciais. Cada transação concluída foi conferida em 16 entradas, 16 capturas e 16 saídas, com ordem e conteúdo preservados.

## Escopo desta cópia pública

Esta cópia mantém os fontes, as evidências finais e a documentação própria da Etapa 2. A entrega original completa foi preservada separadamente. O histórico anterior de 61 execuções e os logs de integração do Windows citados nos documentos pertencem à entrega original e não são republicados aqui. Os caminhos Linux presentes nos logs são registros do ambiente em que a execução ocorreu; o runner entregue resolve os caminhos relativamente ao checkout atual.

Os PDFs e apresentações originais do professor, a VM, executáveis compilados, credenciais e configurações locais do Windows não integram o repositório. Veja [referências da disciplina](Documentacao/Referencias/README.md). Os cinco RTL e o TB histórico arquivado foram preservados. O TB de integração atual foi ampliado; suas novas evidências são independentes da referência antiga.

Simulação RTL não comprova ausência física de metastabilidade ou signoff CDC/STA. A síntese lógica do Yosys (`SinteseLogica/README.md`) dá 583 flip-flops sem o passo `fsm` e 587 com ele, e mapeia o circuito em Nangate45 (5.049,7 µm²) e Sky130HD (22.756,8 µm²); não há estimativa de Fmax na síntese, o timing vem da STA física. A implementação física usa as mesmas duas plataformas; consulte o índice de `SinteseFisica/` para o escopo já entregue nesta branch.

## Colaborar

Para sugerir alterações, faça um fork, crie uma branch e abra um pull request. Antes de propor alterações no circuito, execute a regressão e preserve os logs. Veja [CONTRIBUINDO.md](CONTRIBUINDO.md).
