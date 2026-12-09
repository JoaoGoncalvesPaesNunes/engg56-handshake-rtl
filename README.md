# ENGG56 — Handshake assíncrono de quatro fases

Projeto acadêmico de circuitos integrados digitais da UFBA, disciplina ENGG56, professor Wagner Luiz Alves de Oliveira, semestre 2026.2.

O RTL transfere um bloco de **16 palavras de 16 bits** entre Sender/CLK_A e Receiver/CLK_B usando REQ/ACK de quatro fases e bundled-data. As interfaces externas usam valid/ready. Há uma transação por reset, sincronizadores de dois FF para controles e liberação de reset independente por domínio.

**Etapa 2 validada:** 60 execuções aprovadas, zero falhas ou omissões, 18 cenários distintos, seeds 1/7/42 e variações de clocks/fases. Os fontes correspondem exatamente aos hashes simulados na VM do professor. A checagem preliminar do Yosys não encontrou latches. A implementação física de Nangate45 e Sky130HD foi concluída até o GDS; os resultados da Pessoa A estão em [SinteseFisica](SinteseFisica/README.md). A síntese lógica independente e o relatório técnico têm issues próprias.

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

- `SystemVerilog/`: cinco módulos RTL e testbench autochecável.
- `Scripts/`: runner portátil e conferência das evidências.
- `Documentacao/`: [arquitetura](Documentacao/ARQUITETURA.md), [interfaces](Documentacao/INTERFACES.md), FSMs, [reset e CDC](Documentacao/RESET_E_CDC.md), decisões e [matriz de requisitos](Documentacao/MATRIZ_REQUISITOS.md).
- `Documentacao/Diagramas/`: cinco diagramas Mermaid editáveis.
- `Simulacao/etapa2_reg_02/`: 60 execuções finais preservadas, incluindo VCDs.
- `LOGS/`: checagem Yosys preliminar, validação GTKWave e versões das ferramentas.
- `SinteseLogica/`: síntese lógica independente, em issue própria.
- `SinteseFisica/`: configurações, SDC, layouts e resultados da implementação física da Pessoa A.

O [relatório de testes](Documentacao/RESULTADOS_TESTES.md) documenta 395.201 verificações procedurais e 63 transações completas nos 60 testes, incluindo reinícios e resets que abortam blocos parciais. Cada transação concluída foi conferida em 16 entradas, 16 capturas e 16 saídas, com ordem e conteúdo preservados.

## Escopo desta cópia pública

Esta cópia mantém os fontes, as evidências finais e a documentação própria da Etapa 2. A entrega original completa foi preservada separadamente. O histórico anterior de 61 execuções e os logs de integração do Windows citados nos documentos pertencem à entrega original e não são republicados aqui. Os caminhos Linux presentes nos logs são registros do ambiente em que a execução ocorreu; o runner entregue resolve os caminhos relativamente ao checkout atual.

Os PDFs e apresentações originais do professor, a VM, executáveis compilados, credenciais e configurações locais do Windows não integram o repositório. Veja [referências da disciplina](Documentacao/Referencias/README.md). Os bytes dos RTL/TB foram preservados; a documentação recebeu ajustes de links e instruções para o GitHub.

Simulação RTL não comprova ausência física de metastabilidade ou signoff CDC/STA. Os 583 bits sequenciais encontrados pelo Yosys são recursos genéricos, sem área/Fmax mapeados. A implementação física usa Nangate45 e Sky130HD em PRs separados; consulte o índice de `SinteseFisica/` para o escopo já entregue nesta branch.

## Colaborar

Para sugerir alterações, faça um fork, crie uma branch e abra um pull request. Antes de propor alterações no circuito, execute a regressão e preserve os logs. Veja [CONTRIBUINDO.md](CONTRIBUINDO.md).
