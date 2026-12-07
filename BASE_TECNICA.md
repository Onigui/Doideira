# Base técnica do Doideira

## O que conta como execução nativa

O jogo deve executar no processador e na GPU do destino como um aplicativo próprio. O `.exe` e o `.apk` são formas de distribuição. A lógica compilada originalmente para o Emotion Engine deve ser traduzida antes da execução para código nativo de Windows x64 ou Android `arm64-v8a`. A camada de compatibilidade implementará os serviços e os comportamentos de hardware exigidos pelo jogo, como leitura do disco, sincronização, gráficos, áudio, controles e saves. O aplicativo final deve rodar sem PCSX2 e sem carregar a BIOS original do PS2.

O código de jogo enviado a coprocessadores também faz parte da avaliação. Um diagnóstico pode usar interpretação para localizar uma falha. Se a versão distribuída ainda depender de um interpretador para executar algum código do jogo ou de seus módulos, o relatório deve indicar essa dependência e o perfil ainda não cumpre o critério de execução inteiramente nativa. Reimplementar um serviço com as APIs do destino ou traduzir uma operação gráfica para shaders do destino atende ao critério.

## Ferramentas avaliadas

Revisões observadas em 05/12/2026. O PS2Recomp será o ponto de partida. As demais revisões registram as referências avaliadas. Cada build de validação deve registrar as dependências que realmente usou.

| Projeto | Revisão | Licença e papel |
| --- | --- | --- |
| [PS2Recomp](https://github.com/ran-j/PS2Recomp/tree/ccc1655f4fe015b1615eb1a5d63e15acf6d69561) | `ccc1655f4fe015b1615eb1a5d63e15acf6d69561` | GPLv3. Primeira base para análise e geração estática de C++ a partir do ELF. A integração Android upstream ajuda a identificar requisitos. Os caminhos de hardware incompletos e as limitações de VU e GS continuam sujeitos aos testes do projeto. |
| [Zmbor](https://github.com/m7kor/Zmbor/tree/d3d91a1e38a006b26a01863fe69ab8d6d8e1e6e4) | `d3d91a1e38a006b26a01863fe69ab8d6d8e1e6e4` | GPLv3. Derivado do PS2Recomp. Avaliar as melhorias separadamente, começando pela compilação de fontes de jogo fora da árvore do projeto e pelos recursos de diagnóstico, captura e entrada roteirizada. Os resultados publicados têm escopos diferentes e precisam ser reproduzidos antes de embasar uma troca de base. |
| [PCSX2](https://github.com/PCSX2/pcsx2/tree/ed0665a5cbd3166bd9b1b5a4a50d5f7722b7f880) | `ed0665a5cbd3166bd9b1b5a4a50d5f7722b7f880` | GPLv3. Referência externa de comparação e diagnóstico, com configuração registrada. Resultados dele serão identificados como resultados de emulador. |
| [PS2SDK](https://github.com/ps2dev/ps2sdk/tree/50896537637a35f7df44585803bbbc5026e65b23) | `50896537637a35f7df44585803bbbc5026e65b23` | AFL 2.0, conforme o projeto. Ferramenta para compilar o homebrew de referência como ELF do PS2 e documentação para entender chamadas de bibliotecas e periféricos. Conferir os avisos dos componentes usados. |
| [ps2autotests](https://github.com/unknownbrackets/ps2autotests/tree/97469ffbed8631277b94e28d01dabd702aa97ef3) | `97469ffbed8631277b94e28d01dabd702aa97ef3` | ISC, indicada no repositório. Casos pequenos com saídas registradas em hardware real, começando pelas operações inteiras do Emotion Engine. |
| [OpenGOAL](https://github.com/open-goal/jak-project/tree/acf0c39262c03b9df5f4e2b7ff377c593cd2ae88) | `acf0c39262c03b9df5f4e2b7ff377c593cd2ae88` | ISC. Referência de port nativo com recompilação e extração separada dos recursos de jogo. A reconstrução é própria da série Jak e serve como estudo de caso. |

A reutilização de código GPLv3 deve conservar os avisos e obrigações de distribuição aplicáveis ao componente incorporado, incluindo o fornecimento do código-fonte correspondente quando exigido. Antes da publicação, conferir os termos das dependências que forem empacotadas. O usuário fornece os arquivos do jogo. O conversor e o repositório serão distribuídos sem imagens de discos comerciais e sem BIOS da Sony.

## Organização proposta

1. O aplicativo recebe a imagem e produz um manifesto com console de origem, identificação da edição, hash da entrada e executável principal. O importador de PS2 resolve a entrada `BOOT2` e valida o ELF do Emotion Engine.
2. O backend de PS2 analisa o código, gera C++ e registra os parâmetros da tradução. Jogos comerciais sem símbolos poderão exigir um mapa de funções revisado. Chamadas sem implementação devem gerar um diagnóstico com contexto.
3. O build combina o código gerado com a camada de compatibilidade do PS2 e a integração do destino. A saída do Windows é um binário x64. A do Android contém uma biblioteca nativa para `arm64-v8a` empacotada em um APK. [ABIs do Android](https://developer.android.com/ndk/guides/abis)
4. A interface usa o manifesto e os resultados de execução. O backend concentra o conhecimento específico do PS2. Isso permite adicionar outros consoles posteriormente sem levar regras de ISO, `BOOT2` ou MIPS para as telas comuns.

## Primeiro alvo e seleção do piloto

**Primeiro alvo escolhido:** um homebrew de diagnóstico próprio, com símbolos de depuração, fonte curta e resultado previsível. A primeira versão executará cálculos inteiros com entradas conhecidas, uma chamada de função e um laço ou desvio, e emitirá um resultado verificável em log. O teste de importação usará uma ISO de desenvolvimento com `SYSTEM.CNF` e o ELF. A etapa de execução verificará que o programa recompilado chega ao resultado e que o código emitido é executado no destino. A primeira referência externa de CPU será o programa `tests/cpu/ee/alu.elf` do ps2autotests, com a saída de referência `alu.expected`. Antes de avançar para um jogo completo, acrescentaremos testes separados de vídeo, áudio, controle, arquivo e persistência aos marcos que dependem deles.

**Jogo comercial piloto:** selecionar uma única edição que o usuário possa fornecer. Priorizar uma campanha que permita repetir uma rota completa, um save verificável e transições que exercitem leitura do disco, controles, áudio e gráficos. Registrar serial, região, revisão e SHA-256 da ISO. A decisão sobre o título fica para a etapa 6, quando houver os resultados dos testes menores e acesso à edição. Uma intro ou menu funcionando é um resultado de diagnóstico.

## Como vamos verificar fidelidade

| Verificação | Evidência esperada |
| --- | --- |
| Código nativo | Arquitetura do artefato inspecionada e execução confirmada por log ou depurador no código recompilado. Registrar os caminhos usados por EE, VU e IOP e as dependências de compatibilidade observadas. |
| Correção pequena e reproduzível | Resultado do homebrew comparado ao valor esperado da fonte. Comparações posteriores com os vetores físicos do ps2autotests. Registrar revisões, entradas e saídas. |
| Fidelidade do jogo | Comparação com hardware real quando disponível e com PCSX2 como referência complementar. Fixar edição, sequência de entradas, ponto de partida e configurações. Verificar cenas, transições, controles, áudio e save após reiniciar. Registrar tolerâncias de imagem e áudio por cenário. |
| Desempenho | Medir tempos de quadro e ritmo da simulação com o jogo na apresentação original. Comparar com a referência nos mesmos trechos e registrar máquina, resolução e condições. No Android, medir também comportamento durante uma sessão prolongada e testar suspensão e retomada. |
| Aceitação de uma edição | Completar a rota do piloto do início ao fim nos destinos declarados, sem travamentos ou divergências conhecidas que alterem a experiência nos testes. Publicar a matriz da edição e os caminhos exercitados. |

## Ambiente local e requisitos pendentes

O workspace está em Windows 11 x64. Python 3.12.10, Git, CMake 4.5.1 e Ninja estão disponíveis, com CMake e Ninja no ambiente virtual do projeto. O Clang/LLVM-MinGW portátil 23.1.7 compilou e executou um programa C++20 mínimo. Em seguida, o mesmo ambiente compilou `ps2_analyzer.exe` e `ps2_recomp.exe` na revisão de PS2Recomp indicada acima. A configuração usou Ninja, modo `Debug` e `PS2X_BUILD_RUNTIME`, `PS2X_BUILD_STUDIO` e `PS2X_BUILD_TEST` desativados. O primeiro checkout de dependências falhou por caminho longo no Windows. A nova tentativa usou uma pasta de build mais curta e habilitou `core.longpaths` apenas para o processo de build.

Na sondagem de bancada, `ps2_analyzer alu.elf alu.toml` e `ps2_recomp alu.toml` terminaram com código 0 e produziram 155 arquivos C++, incluindo `register_functions.cpp`. O recompilador reportou saltos indiretos que não conseguiu resolver diretamente. A sondagem confirma que as ferramentas compilam e geram código neste Windows. Vincular o resultado à camada de compatibilidade e comparar sua saída com `alu.expected` são verificações posteriores.

O SDK Android e o Java 21 do Android Studio estão presentes. O NDK não foi encontrado no diretório padrão do SDK, e o ADB não listou aparelhos conectados. O desenvolvimento do APK exige uma revisão do NDK registrada no build, além de Gradle, CMake e um aparelho ARM64 para validar o jogo. O primeiro ELF de diagnóstico usa as ferramentas do Emotion Engine distribuídas pelo PS2DEV. O PS2SDK pode fornecer as bibliotecas para testes futuros que chamem serviços de PS2. A comparação com o PCSX2 deve usar uma BIOS obtida do console do usuário. Os vetores do ps2autotests permitem começar as comparações de CPU mesmo sem acesso imediato a hardware físico. [Requisitos do PS2Recomp](https://github.com/ran-j/PS2Recomp/tree/ccc1655f4fe015b1615eb1a5d63e15acf6d69561#requirements) · [Execução Android](https://github.com/ran-j/PS2Recomp/tree/ccc1655f4fe015b1615eb1a5d63e15acf6d69561/android) · [Preparação do PS2SDK](https://ps2dev.github.io/)

## Primeiro diagnóstico nativo

O diagnóstico próprio é montado para o R5900 com o assembler e o linker do PS2DEV 2.0.0. O ELF contém símbolos e informações DWARF. A ferramenta `native-diagnostic` cria uma ISO de desenvolvimento, passa pelo importador e pelo recompilador e compila o C++ gerado contra `ps2xRuntime`. O executor carrega o ELF, chama as funções recompiladas pelo endereço de entrada e verifica o retorno e a escrita em RAM. O teste roda sem BIOS original e com o `PATH` do processo restrito ao diretório de sistema do Windows.

O build deste diagnóstico usa LLVM-MinGW 23.1.7 em Windows. A revisão fixada de `ps2xRuntime` contém atributos GNU no código do Graphics Synthesizer que impediram a compilação com MSVC. O instalador de ferramentas consegue preparar o LLVM-MinGW com uma versão e um SHA-256 fixados.

Durante a montagem inicial, o linker deu a `.reginfo` e `.text` o mesmo endereço virtual. O PS2Recomp traduziu bytes de metadados como instruções para parte de `_start`, embora o relatório de geração não apontasse erro. O diagnóstico usa um endereço explícito para `.text` e passa nas verificações de retorno e RAM.

## Comparação com PS2 físico

O comando `native-compare` verifica 192 resultados registrados pelo ps2autotests em um PS2 real. A comparação cobre 16 operações inteiras do Emotion Engine e 12 pares de operandos nomeados da referência. Cada resultado é comparado em 128 bits no registrador de destino e na RAM. O relatório guarda os hashes da referência, do executável e do ELF. Dois testes com a mesma entrada produziram o mesmo relatório byte a byte. [Referência preservada](reference/ps2autotests/README.md)

A sonda de importação confirma que uma ISO truncada é rejeitada. A sonda de tradução compara a palavra da entrada no segmento ELF carregável com a palavra que o PS2Recomp identificou no C++ gerado. Com o layout normal, a palavra corresponde. No caso proposital com seções sobrepostas, o endereço `0x00100018` contém `0x10e00003` no segmento executável e o C++ registra `0x800300b4`. A leitura incorreta foi reproduzida e registrada. A correção geral da seleção de seção continua pendente no recompilador.

A comparação registra a primeira divergência com a fase, a operação e os valores disponíveis. Se o registrador divergir da referência, o relatório aponta a CPU. Se o registrador coincidir, mas a RAM divergir ou o executor falhar, aponta a execução. Este conjunto cobre as operações selecionadas do Emotion Engine. Vídeo, áudio, controles, saves e o percurso de um jogo inteiro precisam de suas próprias verificações.

## Piloto Onimusha 3 no Windows

A imagem de Onimusha 3: Demon Siege (USA) foi identificada como `SLUS-20694`, com SHA-256 `807efffe2531029673c7626c0bf7c654c9365b8b3ebe8204f9a02e8f4dd7b917`. O executável ocupa 4.332.576 bytes, tem entrada `0x00100008` e SHA-256 `22955889d3db316fb039d0c805debc8188c384211fb4ddbfedc3e1238e7dd78a`. O hash do ELF coincide com a edição examinada no projeto comunitário. [Onimusha 3 Recomp](https://github.com/wingsoficarus5674/Onimusha-3-Recomp/tree/9d9a932364b13404fb9e9fd5e35f31ec209dcf45)

A análise automática do PS2Recomp gerou fontes e reportou 16.472 ocorrências de instruções não tratadas. Com o mapa de funções do projeto comunitário, esse número caiu para 7.617, ainda com regiões de dados na tradução. A geração das fontes e os diagnósticos do tradutor ficam registrados separadamente.

O carregador original parou no segmento `198`, uma reserva de 256 bytes em `0x05000000` que tem zero bytes no arquivo. O ajuste permite ignorar reservas executáveis sem conteúdo fora da RAM. O teste sintético aceita a reserva e continua rejeitando um segmento equivalente com bytes para carregar. A sonda com o ELF real carregou a entrada `0x00100008`. Esse teste verifica o carregador usando `--load-only`.

Uma sonda PE x64 ligou uma amostra de fontes geradas ao runtime do Doideira e executou o código recompilado na entrada `0x00100008`. A primeira amostra avançou para `0x00115008` e chegou a uma chamada em `0x00114DD0`, que estava fora da tabela reduzida usada no teste. Uma segunda amostra com 137 fontes executou a chamada e avançou até `0x00114F80`, outro ponto de continuação presente na saída do recompilador que ficou fora da tabela da sonda. A abertura do jogo pelo Doideira segue pendente.

O inventário local encontrou 188 módulos de código no disco. Os segmentos executáveis de 178 módulos começam em `0x00D00000` e os dos outros 10 começam em `0x00D20000`. A mesma posição na memória pode apontar para código de módulos diferentes durante uma partida. A tabela de funções recompiladas precisa considerar o módulo que o jogo acabou de carregar.

Em um teste separado, o `ps2-native-recomp` na revisão `f6d3068d1bca74c69b86a38e8ed98a4399ea18f9` parou inicialmente no quadro 1.437, ao tentar executar código em `0x00D08100`. Após capturar e traduzir imagens de código carregadas pelo jogo, duas execuções com entradas programadas atingiram o limite de 40.000 quadros do teste. A inspeção visual confirmou as telas do cartão de memória e a cinemática. O teste não verificou uma fase jogável nem mediu a fluidez. Esse backend recompila o código principal e ainda usa interpretação para os módulos do IOP e programas da unidade vetorial. [Backend experimental](https://github.com/exoteric33/ps2-native-recomp/tree/f6d3068d1bca74c69b86a38e8ed98a4399ea18f9)

O emulador Play! 0.70 abriu a mesma ISO no Windows sem uma BIOS de PS2 e chegou à tela que pede permissão para criar o save. Essa tela serve como referência visual inicial para o piloto. A comparação com hardware original, a execução completa no Doideira e as verificações de fases, áudio, controles, saves e desempenho continuam pendentes. [Play!](https://purei.org/downloads.php) · [Registro de compatibilidade da edição](https://github.com/jpd002/Play-Compatibility/issues/855)

O alvo `doideira-boot` passou a construir todas as 64.308 unidades C++ geradas para o ELF principal e a executar a inicialização pelo escalonador do Emotion Engine. O build local de depuração produziu um PE x64 de cerca de 363 MiB. O compilador ainda emite diagnósticos para código gerado em regiões suspeitas, incluindo um acesso a registrador vetorial fora do intervalo. Um teste com um ELF próprio e um endereço de entrada sem função recompilada confirmou o diagnóstico e o retorno 3.

Com a ISO direta, a execução do piloto passou da instalação da tabela de chamadas do kernel e repetiu a tentativa de abrir `DS2O_S1.IRX`. O PS2Recomp lê setores da ISO, mas a abertura dos IRX pelo nome usa o sistema de arquivos do host. Ao fornecer a raiz extraída do disco ao executor, o runtime carregou 12 módulos IRX, incluindo o módulo citado e os primeiros drivers de áudio. Após o registro do serviço RPC `0x77777779`, a observação do escalonador mostrou a thread principal esperando semáforos no trecho que retorna a `0x0018A324`. A execução observada parou pelo limite de tempo do teste.

Em uma sondagem isolada, o ajuste comunitário de `sceSifBindRpc` do IOP para o EE permitiu carregar um décimo terceiro módulo e expôs um estouro da pilha do host. Com uma reserva de pilha maior, a sondagem continuou até o limite de tempo sem confirmar a tela inicial. Esse ajuste experimental simula a confirmação do vínculo. A implementação do vínculo real e a verificação do processamento das chamadas ainda estão pendentes, assim como a integração dos overlays. [Experimento comunitário de SIF](https://github.com/wingsoficarus5674/Onimusha-3-Recomp/blob/9d9a932364b13404fb9e9fd5e35f31ec209dcf45/patches/0004-iop-bind-rpc-to-ee.patch)

O executor passou a responder ao vínculo RPC do IOP com o descritor e os endereços dos buffers do serviço registrado pelo EE. Um pedido por serviço ausente retorna com os três campos zerados. O diagnóstico em ELF próprio verificou o vínculo e a invalidação ao retirar o serviço ou a fila. A ponte resolve vínculos de forma síncrona. As chamadas RPC no sentido IOP para EE continuam pendentes. [Estruturas e resposta de vínculo no PS2SDK](https://github.com/ps2dev/ps2sdk/blob/master/common/include/sifrpc-common.h)

Com o vínculo real, o piloto iniciou o driver CRI ADX como 13º IRX. O executável com a reserva padrão de 1 MiB terminou com `0xC00000FD`. A reserva de 64 MiB no PE x64 permitiu repetir o teste de inicialização sem esse estouro. Em uma sonda de dez segundos, o contador de sincronização vertical chegou a 599, enquanto a verificação do carregamento em `0x0018DCB4` repetiu o estado 2. O trecho espera pelo estado 3 antes de sair do laço. A tela inicial continua pendente e o próximo ponto a investigar é a conclusão dessa leitura.
