<!--
Preencha todas as seções. Depois copie este mesmo texto para
Documentacao/Registro/NN-titulo-curto.md (NN = número deste PR, com dois dígitos).
Veja Documentacao/Registro/README.md.
-->

## Issue

Closes #

## O que foi feito

<!-- De 2 a 5 linhas: qual resultado este PR entrega (não é a lista de arquivos). -->

## Como foi feito (passo a passo)

<!-- Comandos exatamente como foram rodados na VM, na ordem, a partir da raiz do repositório.
Inclua arquivos copiados do ENGG56/Exemplo e o que foi alterado neles. -->

```bash

```

## Resultados e evidências

<!-- Números (células, área, WNS/TNS, utilização, testes aprovados...), prints e
caminhos dos logs e relatórios dentro do repositório. -->

| Métrica | Valor | Fonte (arquivo) |
|---|---|---|
|  |  |  |

## Decisões tomadas e por quê

<!-- Ex.: período de clock escolhido, exceções do SDC, utilização do core. -->

## Problemas encontrados e como foram resolvidos

<!-- Esta seção vira a parte de "dificuldades encontradas" do relatório.
Cole as mensagens de erro relevantes e diga o que resolveu. -->

## Como revisar / reproduzir

<!-- O que o revisor deve abrir ou rodar para conferir. -->

## Checklist

- [ ] Criei `Documentacao/Registro/NN-titulo-curto.md` com o mesmo conteúdo deste PR
- [ ] Se alterei `SystemVerilog/`, rodei `make -f Makefile.simulation regression RUN_ID=<novo> SEEDS=1,7,42` e a regressão passou 60/60
- [ ] Não sobrescrevi `Simulacao/etapa2_reg_02/`
- [ ] Não incluí imagem da VM, PDFs do professor, senhas nem configurações locais
- [ ] Outro integrante revisou antes do merge
