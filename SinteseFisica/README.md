# Implementação física — Pessoa A (João)

O fluxo usa o OpenROAD-flow-scripts instalado na VM da disciplina e uma adaptação do Makefile físico do professor. Cada execução usa um diretório próprio fora do checkout.

- [Nangate45: configuração, execução e resultados](nangate45/README.md) — issue #2.
- [Sky130HD: configuração, execução e resultados](sky130hd/README.md) — issue #3, reutilizando o wrapper e as restrições comuns.

Na raiz do projeto, com a instalação ORFS disponível:

```bash
make -f Makefile.physical
make -f Makefile.physical finish PLATAFORMA=nangate45 RUN_ID=minha_execucao_01
make -f Makefile.physical gui PLATAFORMA=nangate45 RUN_ID=minha_execucao_01
```

`finish` resolve os pré-requisitos anteriores. Também é possível executar explicitamente `synth floorplan place cts grt route finish`, mantendo o mesmo RUN_ID. Alterações nas entradas exigem um identificador novo; não há alvo destrutivo de limpeza.

O runner `Scripts/executar_fluxo_fisico.py` registra comandos e códigos de saída por etapa. O coletor `Scripts/coletar_resultados_fisicos.py` exporta artefatos selecionados, métricas e manifesto SHA-256. As imagens de layout e CTS são geradas pelo OpenROAD em modo offscreen.

As [restrições comuns e seus limites](comum/README.md) mantêm o bundled-data temporizado. Sucesso do fluxo e DRC do roteador não constituem signoff de foundry, prova de ausência de metastabilidade ou LVS do GDS.
