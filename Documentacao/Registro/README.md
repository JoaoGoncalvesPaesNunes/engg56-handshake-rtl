# Registro dos pull requests

Cada PR registra o resultado, os comandos, as decisões, as evidências e as dificuldades. A descrição do GitHub é copiada para o arquivo abaixo para acompanhar a entrega e ajudar a preparação do grupo.

Foi seguido o padrão proposto por Celso na [branch docs/padrao-pr](https://github.com/JoaoGoncalvesPaesNunes/engg56-handshake-rtl/tree/docs/padrao-pr). O PR desse padrão foi encerrado sem merge; os registros da Pessoa A ficam nesta branch, sem incorporar alterações de outras pessoas.

| PR | Registro | Escopo | Autor |
|---|---|---|---|
| [#9](https://github.com/JoaoGoncalvesPaesNunes/engg56-handshake-rtl/pull/9) | [09-nangate45.md](09-nangate45.md) | Issue #2, Nangate45 | João |
| [#10](https://github.com/JoaoGoncalvesPaesNunes/engg56-handshake-rtl/pull/10) | [10-sky130hd.md](10-sky130hd.md) | Issue #3, Sky130HD; depende de #9 | João |

Os PRs precisam de revisão de outro integrante antes do merge. A conferência automatizada e a revisão técnica por agentes estão documentadas como tais e não substituem essa revisão do grupo.

Ordem de integração: revisar e fazer merge do #9; depois alterar a base do #10 de `etapa4/nangate45` para `main`, revisar e fazer seu merge. As issues permanecem abertas até a integração dos PRs.
