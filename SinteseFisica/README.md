# Implementação física

O fluxo usa o OpenROAD-flow-scripts instalado na VM da disciplina e uma adaptação do Makefile físico do professor. Cada execução usa um diretório próprio fora do checkout.

- [Nangate45: configuração, execução e resultados](nangate45/README.md).
- [Sky130HD: configuração, execução e resultados](sky130hd/README.md), reutilizando o wrapper e as restrições comuns.

Na raiz do projeto, com a instalação ORFS disponível:

```bash
make -f Makefile.physical
make -f Makefile.physical finish PLATAFORMA=nangate45 RUN_ID=minha_execucao_01
make -f Makefile.physical gui PLATAFORMA=nangate45 RUN_ID=minha_execucao_01
```

`finish` resolve os pré-requisitos anteriores. Também é possível executar explicitamente `synth floorplan place cts grt route finish`, mantendo o mesmo RUN_ID. Alterações nas entradas exigem um identificador novo; não há alvo destrutivo de limpeza.

O runner `Scripts/executar_fluxo_fisico.py` registra comandos e códigos de saída por etapa. O coletor `Scripts/coletar_resultados_fisicos.py` exporta artefatos selecionados, métricas e manifesto SHA-256. As imagens de layout e CTS são geradas pelo OpenROAD em modo offscreen.

**Proveniência das evidências.** As evidências físicas commitadas (OpenROAD `26Q4-518`, VM de referência) foram geradas com a versão anterior de `comum/restricoes_cdc.tcl` (sha256 `650bc789…`); o arquivo entregue (sha256 `6c0f523b…`) acrescenta só `set_input_delay -clock CLK_A 0.0 [get_ports RESET]`, sem efeito de temporização (slacks idênticos em reprodução controlada). Detalhes nos READMEs de cada plataforma. Reexecutado com OpenROAD `26Q4-2853`, o removal da Nangate45 não fecha (ver "Riscos aceitos" em [nangate45/README.md](nangate45/README.md)).

As [restrições comuns e seus limites](comum/README.md) mantêm o bundled-data temporizado. Sucesso do fluxo e DRC do roteador não constituem signoff de foundry, prova de ausência de metastabilidade ou LVS do GDS.
