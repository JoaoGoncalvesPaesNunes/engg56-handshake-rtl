# PR #1 — Padrão de documentação dos pull requests

## Issue

Não há issue: este PR organiza o trabalho das issues #2 a #8.

## O que foi feito

Criado o modelo de descrição de pull request e a pasta de registro, para que cada PR documente comandos, resultados, decisões e problemas. O `CONTRIBUINDO.md` passa a descrever o fluxo do grupo: branch no próprio repositório, um PR por issue, registro obrigatório e revisão por outro integrante.

## Como foi feito (passo a passo)

```bash
git checkout -b docs/padrao-pr
# criados .github/pull_request_template.md e Documentacao/Registro/
# atualizado CONTRIBUINDO.md
git add .github Documentacao/Registro CONTRIBUINDO.md
git commit
git push -u origin docs/padrao-pr
```

## Resultados e evidências

| Item | Arquivo |
|---|---|
| Modelo de PR | `.github/pull_request_template.md` |
| Instruções e índice do registro | `Documentacao/Registro/README.md` |
| Fluxo do grupo | `CONTRIBUINDO.md` |

## Decisões tomadas e por quê

- **Um arquivo de registro por PR**, em vez de um único arquivo de histórico, para não haver conflito de merge entre PRs paralelos.
- **Registro dentro do repositório**, além da descrição do PR, porque a descrição fica só no GitHub e o registro vai na entrega.
- **Branches no próprio repositório**, em vez de forks, porque os integrantes têm permissão de escrita.

## Problemas encontrados e como foram resolvidos

Nenhum.

## Como revisar / reproduzir

Abrir um PR de teste e conferir se a descrição já vem preenchida com o modelo.

## Checklist

- [x] Criei o registro deste PR
- [x] Não alterei `SystemVerilog/`
- [x] Não sobrescrevi `Simulacao/etapa2_reg_02/`
- [x] Não incluí arquivos da VM, PDFs do professor ou senhas
- [ ] Outro integrante revisou antes do merge
