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
