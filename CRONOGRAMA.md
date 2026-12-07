# Cronograma do Doideira

**Ponto atual em 7 de dezembro de 2026** · Etapa 6 em andamento — jogo piloto no Windows. O piloto é Onimusha 3: Demon Siege (USA), edição `SLUS-20694`.

## Objetivo

Criar o **Doideira**, um sistema de jogos instalável em aparelhos compatíveis. O jogador abre a loja ou importa sua cópia, escolhe o jogo, acompanha a instalação automática e o encontra na biblioteca. O objetivo de execução é rodar o código recompilado na arquitetura do aparelho e preservar a partida, incluindo gráficos, áudio, controles, ritmo e saves.

O PS2 é o primeiro console de origem. Windows x64 e Android ARM64 são os primeiros ambientes de validação do conversor. Uma base Linux existente será o ponto de partida para o sistema instalável nos portáteis, com decisões por modelo. PS3 e Xbox 360 entrarão depois, cada um com seu próprio módulo de conversão e seu próprio piloto. A loja, a biblioteca, a instalação e o modelo de compatibilidade serão compartilhados entre os consoles.

As definições de execução nativa, a estratégia do piloto e os requisitos de teste estão na [base técnica](BASE_TECNICA.md).

## Direção da interface

O PS2 é o primeiro console. A identidade visual do aplicativo deve servir a outros consoles se o piloto der certo. A plataforma de origem deve ser identificada na importação e na lista de jogos. O destino, como Windows ou Android, deve ter um campo próprio. Biblioteca, compatibilidade, progresso e relatórios devem usar componentes comuns, com os formatos e as particularidades de cada console apresentados no contexto certo.

A primeira versão abre com o PS2 como origem e pode identificar essa origem automaticamente quando a imagem permitir. O catálogo registra a origem e a edição do jogo. A geração de um artefato registra, em campo próprio, o sistema e a arquitetura de destino. Isso permite que o conversor de linha de comando, o aplicativo e o serviço de instalação usem o mesmo resultado.

No sistema Doideira, a tela inicial apresenta os ícones dos consoles em grade. Ao selecionar um console, a biblioteca abre um carrossel horizontal com as capas dos jogos daquele console já convertidos e prontos para abrir. Ao navegar para a esquerda ou para a direita, as capas deslizam e a próxima fica em destaque. O direcional deve permitir percorrer a grade e o carrossel, confirmar o jogo em foco e voltar à grade. A loja tem entrada própria para encontrar jogos novos.

## Referências para portáteis

R36H e R36S são referências para testar navegação com direcional, legibilidade em tela pequena e fluidez do carrossel em hardware modesto. A compatibilidade da interface, a instalação do sistema e a execução de cada jogo são verificações separadas. Para uma futura imagem instalável, registrar modelo, revisão da placa e painel da unidade testada. Outros aparelhos da família entram na matriz à medida que forem verificados. Os primeiros marcos de execução nativa do PS2 continuam no Windows e no Android ARM64. [ArkOS para a família R3XS](https://github.com/mykofzone/AeolusUX-ArkOS-R3XS#r33s--r35s--r36s--r36h) · [Variantes de hardware](https://handhelds.wiki/R36S_Clones)

## Etapas e critérios de conclusão

As faixas das primeiras etapas indicam esforço, excluindo a espera entre autorizações. As etapas de sistema e de novos consoles serão estimadas após os pilotos indicarem o alcance das dependências e o tempo de correção. Cada linha termina com verificação, atualização deste cronograma e pausa para autorização.

### A · Conversor e fidelidade no PS2

| Etapa | Trabalho | Critério para concluir | Estimativa | Estado |
| --- | --- | --- | --- | --- |
| 0 · Cronograma | Definir marcos, entregáveis, critérios e pausas. | Cronograma salvo e apresentado no chat. | Concluída | Concluída |
| 1 · Pesquisa e primeiro alvo | Avaliar PS2Recomp, PCSX2, PS2SDK e OpenGOAL. Conferir revisões, licenças, ferramentas de compilação e o que podemos reaproveitar. Escolher um programa homebrew de referência e definir como selecionar o jogo piloto. | Decisões registradas, com fontes, versões, requisitos e estratégia de teste para Windows e Android. | 2–4 dias | Concluída |
| 2 · Importação da ISO e testes no GitHub | Ler a imagem de disco, encontrar `BOOT2` no `SYSTEM.CNF`, validar o ELF e gerar um manifesto com edição e hash. Usar entradas de teste próprias no GitHub Actions. | O importador extrai e valida o ELF de uma ISO de teste. Os casos de imagem inválida e de formato sem suporte passam na CI com erros verificáveis. | 2–4 dias | Concluída |
| 3 · Recompilação automatizada | Integrar o analisador e o recompilador, fixar as versões e registrar configuração, código gerado e logs. Expor a operação por um comando documentado para reutilização pelo aplicativo e pela loja. | A mesma entrada pode ser processada novamente por um único comando, com a mesma configuração e resultados verificáveis. | 3–7 dias | Concluída |
| 4 · Primeira execução nativa no Windows | Compilar o código gerado junto à camada de compatibilidade. Ligar os serviços mínimos necessários ao programa homebrew. | O código recompilado é executado nativamente em Windows x64 e o homebrew produz a saída esperada. | 4–10 dias | Concluída |
| 5 · Testes comparativos | Registrar sequências de entrada e comparar resultados com o PCSX2 ou com um PS2 real onde houver acesso. Criar testes para localizar a primeira diferença em caso de falha. Usar IA para ajudar a analisar registros e escrever testes e correções verificáveis. | Testes repetíveis distinguem pelo menos falhas de importação, de CPU e de execução. Um relatório aponta a primeira divergência observável. | 4–10 dias | Concluída |
| 6 · Jogo piloto no Windows | Integrar os recursos do disco e corrigir as dependências do piloto. Verificar menus, fases, áudio, controles, saves e encerramento. Registrar ajustes por região e revisão. | Uma versão identificada do jogo pode ser concluída e tem resultados de compatibilidade e desempenho registrados. | 2–6 semanas | Em andamento |
| 7 · Execução nativa no Android | Adaptar a camada compartilhada para ARM64, gráficos, áudio, armazenamento, controles e ciclo de vida do Android. Automatizar a compilação e a instalação de teste. | O piloto roda com código recompilado em aparelho ARM64 físico e passa pelos testes de partida, percurso completo, suspensão, retomada e save. | 2–5 semanas | Pendente |
| 8 · Ampliação do piloto PS2 | Validar pelo menos um segundo título com motor ou exigência de hardware diferente. Medir desempenho, separar ajustes por edição e publicar a primeira matriz de compatibilidade. | Duas edições de jogos têm resultados reproduzíveis. A matriz mostra aparelho, versão, percurso testado, desempenho e limitações. | Ciclos de 2–4 semanas | Pendente |

### B · Biblioteca e sistema instalável

| Etapa | Trabalho | Critério para concluir | Estimativa | Estado |
| --- | --- | --- | --- | --- |
| 9 · Aplicativo e biblioteca | Criar a grade de ícones de consoles, o carrossel horizontal animado de capas e o fluxo de importação. Exibir progresso, cancelamento, compatibilidade e os jogos convertidos prontos para abrir. | Uma pessoa consegue usar o direcional para importar, localizar e abrir o piloto a partir da capa. O layout e os controles funcionam também em tela pequena. | A estimar após os pilotos | Pendente |
| 10 · Integração Linux ARM64 | Adaptar a execução e a interface ao Linux. Testar primeiro em ambiente Linux controlado e depois num portátil de referência, registrando o custo da interface e o desempenho de cada título. | O aplicativo abre no Linux ARM64 e executa um título apropriado ao aparelho. Há resultados separados para fluidez da interface e para execução de jogos. | A estimar após o piloto ARM64 | Pendente |
| 11 · Imagem instalável para portáteis | Selecionar uma revisão identificada de R36H ou R36S. Preparar uma imagem de teste para microSD, com inicialização direta na interface, armazenamento de saves e recuperação. Validar tela, áudio, controles e suspensão. | A imagem inicia em uma unidade física identificada, preserva o save após reiniciar e tem procedimento de recuperação testado. Outras revisões entram na matriz após teste próprio. | A estimar após a validação Linux | Pendente |
| 12 · Imagem instalável para celulares | Selecionar um modelo com caminho de instalação e recuperação conhecido. Avaliar a base Linux com suporte ao modelo ou uma base Android para o dispositivo. Integrar tela, toque, áudio, Wi-Fi e gerenciamento de energia. | Uma imagem do Doideira inicializa em um celular físico identificado, executa a interface e o jogo de teste, suspende e retoma e tem procedimento de recuperação verificado. | A estimar após a seleção do modelo | Pendente |

### C · Loja e instalação em um clique

| Etapa | Trabalho | Critério para concluir | Estimativa | Estado |
| --- | --- | --- | --- | --- |
| 13 · Catálogo e compatibilidade | Criar fichas por console e edição, metadados e capas autorizadas. Relacionar a edição aos aparelhos testados. Separar os conteúdos disponíveis para download das fichas que oferecem importação da cópia do usuário. | A loja lista o estado de compatibilidade para o aparelho, exibe o fluxo de obtenção de cada título e permite pesquisar pelo console. | A estimar após a biblioteca | Pendente |
| 14 · Instalação automatizada | Integrar catálogo, download ou importação, verificação de integridade, recompilação, empacotamento e instalação. Registrar versões, salvar progresso e lidar com falta de espaço, falha de rede e cancelamento. | Em um aparelho suportado, uma ação pela ficha do jogo inicia um fluxo que termina com o título pronto no carrossel. Uma falha intermediária permite tentar novamente sem corromper a biblioteca nem os saves. | A estimar após a integração do catálogo | Pendente |
| 15 · Primeira versão do sistema e manutenção | Preparar builds reproduzíveis no GitHub, pacotes e atualizações verificáveis, documentação de instalação e recuperação e testes de regressão. Conferir as licenças dos componentes e a autorização dos conteúdos distribuídos. | Em instalação limpa de cada modelo anunciado, o sistema inicia, acessa a loja, instala e abre um jogo validado. A atualização ou recuperação preserva os saves no cenário testado. | A estimar após a primeira instalação completa | Pendente |

### D · Expansão para outros consoles

| Etapa | Trabalho | Critério para concluir | Estimativa | Estado |
| --- | --- | --- | --- | --- |
| 16 · Viabilidade e piloto de PS3 | Avaliar recompiladores, formato de entrada, dependências de hardware e primeiros aparelhos candidatos. Criar o módulo e validar um homebrew e um jogo piloto, registrando execução nativa, fidelidade e desempenho. | A etapa entrega um relatório de viabilidade. O console só entra como suportado após um piloto passar do início ao fim em destino identificado e pelo fluxo de instalação da loja. | Pesquisa e piloto próprios | Pendente |
| 17 · Viabilidade e piloto de Xbox 360 | Repetir a avaliação para código, gráficos e serviços do Xbox 360, reaproveitando catálogo, biblioteca, instalação e testes comuns. | A etapa entrega um relatório de viabilidade. O console só entra como suportado após um piloto passar do início ao fim em destino identificado e pelo fluxo de instalação da loja. | Pesquisa e piloto próprios | Pendente |
| 18 · Ampliação do catálogo e dos aparelhos | Adicionar consoles e modelos conforme as provas de viabilidade. Repetir a validação por edição e aparelho e atualizar a matriz quando houver regressões. | Cada inclusão tem revisão do aparelho, edição do jogo, resultados reproduzíveis e integração verificada com a loja e a biblioteca. | Ciclos de expansão | Pendente |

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
| 05/12/2026 | Revisão do cronograma | O plano passou a cobrir o sistema instalável em portáteis e celulares, a loja com instalação automatizada e a expansão para PS3, Xbox 360 e outros consoles. A etapa 2 continua aguardando autorização. |
| 05/12/2026 | 2 · Importação da ISO e CI | O comando `import-iso` localiza `BOOT2`, valida os segmentos do ELF e grava `boot.elf` e `manifest.json`. Os 15 testes passaram localmente e no [GitHub Actions para Windows e Linux](https://github.com/Onigui/Doideira/actions/runs/47600784232). Um ELF de referência do ps2autotests foi extraído de uma ISO de teste com igualdade byte a byte. |
| 06/12/2026 | 3 · Recompilação automatizada | `recompile` prepara a revisão fixada do PS2Recomp, valida o hash do ELF importado e grava C++, configuração, logs e hashes em um relatório. Os 20 testes passaram no Windows local. O ELF `alu.elf` do ps2autotests gerou a mesma configuração e 157 arquivos C++ e cabeçalhos idênticos em duas execuções, com 16 avisos e zero erros do recompilador. O [GitHub Actions](https://github.com/Onigui/Doideira/actions/runs/47602194584) passou em Windows e Linux, com compilação real das ferramentas e teste de tradução repetida no Linux. |
| 06/12/2026 | 4 · Primeira execução nativa | O comando `native-diagnostic` montou o ELF R5900, criou a ISO, recompilou o ELF e ligou o C++ ao `ps2xRuntime`. O executável PE x64 passou nos quatro casos no Windows local e em um [runner Windows do GitHub Actions](https://github.com/Onigui/Doideira/actions/runs/47691453386). Foram verificados o retorno em registrador e a escrita em RAM sem BIOS original. A [base técnica](BASE_TECNICA.md#primeiro-diagnóstico-nativo) registra os ajustes de layout do ELF e a escolha de LLVM-MinGW. |
| 07/12/2026 | 5 · Testes comparativos | `native-compare` confirmou 192 resultados de 128 bits em registradores e RAM contra a saída de um PS2 físico. Dois testes locais produziram relatórios idênticos. O teste de ISO truncada foi rejeitado e a sonda ELF localizou a leitura de metadados no endereço `0x00100018`. Os 26 testes locais e o [GitHub Actions em Windows e Linux](https://github.com/Onigui/Doideira/actions/runs/47698083532) passaram. |
| 07/12/2026 | 6 · Onimusha 3 no Windows | Confirmada a edição `SLUS-20694`. O carregador do Doideira passou a aceitar a reserva de overlay sem dados e carregou o ELF até `0x00100008`. O teste continua na execução de código vindo dos overlays do disco. [Registro técnico do piloto](BASE_TECNICA.md#piloto-onimusha-3-no-windows) |
| 07/12/2026 | 6 · Execução da sonda e referência | Uma amostra recompilada executou a entrada do jogo em Windows x64. Foram identificados 188 módulos carregados durante a execução. O Play! abriu a ISO sem BIOS e chegou à tela de criação de save. Um backend experimental chegou à cinemática em duas sondagens de 40.000 quadros. A etapa continua na inicialização do jogo e na seleção das funções pelo módulo ativo no Doideira. [Registro técnico do piloto](BASE_TECNICA.md#piloto-onimusha-3-no-windows) |
| 07/12/2026 | 6 · Executável do piloto e acesso ao disco | `doideira-boot` compilou a saída completa do ELF principal para Windows x64. Com a raiz extraída do disco, o executor iniciou 12 módulos IRX e chegou à comunicação entre o EE e o IOP. Uma sonda de RPC avançou ao 13º módulo. A etapa continua na validação do RPC e dos overlays até chegar à tela inicial e à primeira fase. [Registro técnico do piloto](BASE_TECNICA.md#piloto-onimusha-3-no-windows) |
| 07/12/2026 | 6 · Registro de serviços RPC | O vínculo IOP–EE passou a usar o serviço registrado pelo jogo e iniciou o 13º módulo IRX, o CRI ADX. O teste com pilha maior superou o estouro inicial. A sonda localizou uma espera na conclusão da leitura, com a sincronização de vídeo ativa. A etapa continua até a tela inicial, a jogabilidade e a validação completa. [Registro técnico do piloto](BASE_TECNICA.md#piloto-onimusha-3-no-windows) |
