# Contribuir com o projeto

1. Faça um fork e crie uma branch para a alteração.
2. Explique o problema e mantenha a separação entre RTL sintetizável e testbench.
3. Execute `make -f Makefile.simulation regression RUN_ID=NOVO_ID SEEDS=1,7,42` no ambiente da disciplina. Não desabilite testes para obter aprovação.
4. Abra um pull request com o que mudou, o motivo e os resultados da execução.

`Simulacao/etapa2_reg_02` é a referência histórica, não uma pasta para sobrescrever. Se o RTL mudar, a conferência dos hashes históricos apontará a diferença; gere evidências novas e explique a alteração no pull request. Não atualize o hash antigo apenas para suprimir a diferença.

Não inclua imagens de VM, materiais originais do professor, senhas ou arquivos de configuração locais. Novas simulações são ignoradas pelo Git; selecione conscientemente as evidências necessárias à revisão.

As mudanças desta etapa se concentram no RTL e na verificação funcional. A síntese e a implementação física devem manter documentação e resultados próprios.
