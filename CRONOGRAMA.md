# Cronograma do Doideira

**Ponto atual em 5 de dezembro de 2026** · Etapa 1 concluída. Próxima etapa, 2 — importação da ISO e validação do ELF. **Aguardando autorização para iniciar.**

## Objetivo

Fazer jogos de PS2 rodarem nativamente no Windows e no Android com fidelidade ao original. A imagem de disco fornecida pelo usuário é a entrada. O `.exe` e o `.apk` são os formatos de distribuição. O resultado precisa executar código recompilado para a arquitetura de destino e reproduzir a partida, incluindo gráficos, áudio, controles, ritmo e saves. A camada compartilhada implementa os serviços do PS2 de que o jogo depende.

As definições de execução nativa e fidelidade, as ferramentas selecionadas e os requisitos de teste estão na [base técnica](BASE_TECNICA.md).

O primeiro marco é executar um programa de teste de PS2 recompilado no Windows. O segundo é completar um jogo piloto do início ao fim no Windows. O terceiro é repetir essa validação no Android. A cobertura do catálogo cresce a partir de versões de jogos verificadas individualmente.

## Direção da interface

O PS2 é o primeiro console. A identidade visual do aplicativo deve servir a outros consoles se o piloto der certo. A plataforma de origem deve ser identificada na importação e na lista de jogos. O destino, como Windows ou Android, deve ter um campo próprio. Biblioteca, compatibilidade, progresso e relatórios devem usar componentes comuns, com os formatos e as particularidades de cada console apresentados no contexto certo.

A primeira versão abre com o PS2 como origem e pode identificar essa origem automaticamente quando a imagem permitir. Um seletor de console passa a fazer sentido quando houver mais de um console disponível. A incorporação de um segundo console será planejada após a validação do piloto e depende de nova autorização.

No sistema Doideira, a tela inicial apresenta os ícones dos consoles em grade. Ao selecionar um console, a biblioteca abre um carrossel horizontal com as capas dos jogos daquele console já convertidos e prontos para abrir. Ao navegar para a esquerda ou para a direita, as capas deslizam e a próxima fica em destaque. O direcional deve permitir percorrer a grade e o carrossel, confirmar o jogo em foco e voltar à grade. A loja tem entrada própria para encontrar jogos novos.

## Referências para portáteis

R36H e R36S são referências para testar navegação com direcional, legibilidade em tela pequena e fluidez do carrossel em hardware modesto. A compatibilidade da interface, a instalação do sistema e a execução de cada jogo são verificações separadas. Para uma futura imagem instalável, registrar modelo, revisão da placa e painel da unidade testada. Outros aparelhos da família entram na matriz à medida que forem verificados. Os primeiros marcos de execução nativa do PS2 continuam no Windows e no Android ARM64. [ArkOS para a família R3XS](https://github.com/mykofzone/AeolusUX-ArkOS-R3XS#r33s--r35s--r36s--r36h) · [Variantes de hardware](https://handhelds.wiki/R36S_Clones)

## Etapas e critérios de conclusão

As estimativas indicam dias úteis de trabalho, excluindo a espera entre autorizações. São faixas iniciais, sem datas prometidas. As etapas de compatibilidade serão reestimadas assim que houver resultados do piloto.

| Etapa | Trabalho | Critério para concluir | Estimativa | Estado |
| --- | --- | --- | --- | --- |
| 0 · Cronograma | Definir marcos, entregáveis, critérios e pausas. | Cronograma salvo e apresentado no chat. | Concluída | Concluída |
| 1 · Pesquisa e primeiro alvo | Avaliar PS2Recomp, PCSX2, PS2SDK e OpenGOAL. Conferir revisões, licenças, ferramentas de compilação e o que podemos reaproveitar. Escolher um programa homebrew de referência e definir como selecionar o jogo piloto. | Decisões registradas, com fontes, versões, requisitos e estratégia de teste para Windows e Android. | 2–4 dias | Concluída |
| 2 · Importação da ISO | Ler a imagem de disco, encontrar `BOOT2` no `SYSTEM.CNF`, validar o ELF e identificar a versão pelo conteúdo. Registrar erros de entrada e preparar os arquivos em uma pasta isolada. | Uma ISO de teste válida produz um ELF verificável. Imagens inválidas ou formatos ainda sem suporte recebem erros claros. | 2–4 dias | Aguardando ordem |
| 3 · Recompilação automatizada | Integrar o analisador e o recompilador, fixar as versões das ferramentas e registrar a configuração, o código gerado e os logs. Usar mapas de funções quando a análise exigir. | A mesma entrada pode ser processada novamente por um único comando, com a mesma configuração e resultados verificáveis. | 3–7 dias | Pendente |
| 4 · Primeira execução nativa no Windows | Compilar o código gerado junto à camada de compatibilidade. Ligar os serviços mínimos necessários ao programa homebrew. | O código recompilado é executado nativamente em Windows x64 e o homebrew produz a saída esperada. | 4–10 dias | Pendente |
| 5 · Testes comparativos | Registrar sequências de entrada e comparar resultados com o PCSX2 ou com um PS2 real onde houver acesso. Criar testes para localizar a primeira diferença em caso de falha. Usar IA para ajudar a analisar registros e escrever testes e correções verificáveis. | Testes repetíveis distinguem pelo menos falhas de importação, de CPU e de execução. Um relatório aponta a primeira divergência observável. | 4–10 dias | Pendente |
| 6 · Jogo piloto no Windows | Integrar os recursos do disco e corrigir as dependências do piloto. Verificar menus, fases, áudio, controles, saves e encerramento. Registrar ajustes por região e revisão. | Uma versão identificada do jogo pode ser concluída e tem resultados de compatibilidade e desempenho registrados. | 2–6 semanas | Pendente |
| 7 · Execução nativa no Android | Adaptar a camada compartilhada para ARM64, gráficos, áudio, armazenamento, controles e ciclo de vida do Android. Automatizar a compilação e a instalação de teste. | O piloto roda com código recompilado em aparelho ARM64 físico e passa pelos testes de partida, percurso completo, suspensão, retomada e save. | 2–5 semanas | Pendente |
| 8 · Aplicativo de conversão | Criar a interface para importar o jogo, identificar o console de origem e selecionar o destino. Exibir progresso, cancelamento, relatórios e o nível de compatibilidade conhecido de cada versão. | Uma pessoa consegue importar a ISO do piloto e gerar os pacotes validados pela interface. A estrutura da tela acomoda outra origem com os mesmos componentes. | 1–2 semanas | Pendente |
| 9 · Mais jogos e desempenho | Testar títulos com motores e exigências diferentes. Corrigir comportamento compartilhado, medir desempenho e registrar resultados por jogo, revisão, plataforma e aparelho. | Matriz publicada com os cenários testados, resultados reproduzíveis e limitações conhecidas. | Ciclos de 2–4 semanas | Pendente |
| 10 · Lançamento e manutenção | Preparar instalação, documentação, atribuições, testes de regressão e um procedimento para atualizar dependências e aceitar novos perfis. | Primeira versão distribuível reproduz a conversão dos jogos anunciados em instalações limpas. | 1–2 semanas | Pendente |

## Regra de avanço

1. Executar apenas a etapa autorizada pelo usuário.
2. Conferir os critérios da etapa e atualizar o estado neste arquivo. Se algum critério ficar pendente, registrar o bloqueio e o que já foi verificado.
3. Mostrar no chat o que foi entregue ou verificado, o ponto atual e a próxima etapa. Registrar mudanças de escopo ou de estimativa junto com o motivo.
4. Parar e aguardar uma ordem explícita antes de começar a etapa seguinte.

## Registro de progresso

| Data | Etapa | Resultado |
| --- | --- | --- |
| 05/12/2026 | 0 · Cronograma | Plano criado. A sondagem inicial verificou o workspace, o Python e o Git, e consultou o PS2Recomp. Nenhum código do conversor foi criado. |
| 05/12/2026 | 0 · Direção da interface | PS2 definido como primeira origem. Identidade visual e estrutura da interface passam a prever expansão para outros consoles. |
| 05/12/2026 | 1 · Pesquisa e primeiro alvo | Execução nativa e fidelidade definidas. PS2Recomp escolhido como base inicial, com PCSX2 para comparação e PS2SDK para o homebrew próprio de diagnóstico. As duas ferramentas do PS2Recomp foram compiladas no Windows e geraram C++ de um ELF de teste. Revisões, critérios de aceitação e limites da sondagem registrados na base técnica. |
| 05/12/2026 | Repositório | Doideira definido como nome do projeto. O desenvolvimento, os testes e os builds serão organizados em [Onigui/Doideira](https://github.com/Onigui/Doideira). A etapa 2 aguarda autorização. |
| 05/12/2026 | Visão do sistema | Registradas a grade de consoles, a biblioteca de jogos convertidos em carrossel e as referências de interface R36H e R36S. |
