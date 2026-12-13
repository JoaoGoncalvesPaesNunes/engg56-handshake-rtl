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

**Proveniência das evidências.** As evidências físicas commitadas das duas plataformas foram regeneradas em 13/12/2026 com o SDC atual (`comum/restricoes_cdc.tcl` sha256 `6c0f523b…`) na imagem Docker `openroad/orfs:26Q4-174-gf52850725` (ORFS `f52850725`, o commit da VM), com `Scripts/executar_fluxo_fisico.py` e `Scripts/coletar_resultados_fisicos.py`; imagem, comando e hashes estão em cada `evidencias/execucao.json`. A Nangate45 passou a usar `HOLD_SLACK_MARGIN = 0.02` (20 ps) no `config.mk`: o removal do reset fecha com +33,8 ps (antes, sem margem, +2,1 ps na VM e violação de −3,1 ps com OpenROAD `26Q4-2853`); o mesmo config em `openroad/orfs:latest` (`26Q4-2853`) fecha com +30,6 ps. A Sky130HD não mudou de configuração, e seus números ficaram idênticos aos da execução anterior na VM. Detalhes nos READMEs de cada plataforma.

As [restrições comuns e seus limites](comum/README.md) mantêm o bundled-data temporizado. Sucesso do fluxo e DRC do roteador não constituem signoff de foundry, prova de ausência de metastabilidade ou LVS do GDS.
