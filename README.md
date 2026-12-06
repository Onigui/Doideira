# Doideira

O Doideira é um projeto de sistema de jogos instalável em aparelhos compatíveis. A visão é reunir uma loja, instalação automatizada e uma biblioteca que organiza os jogos por console e exibe suas capas em um carrossel. O primeiro console de origem é o PlayStation 2. Windows x64 e Android ARM64 são os primeiros destinos do conversor.

A meta é preservar o comportamento dos jogos, incluindo gráficos, áudio, controles, ritmo e saves. O projeto combina recompilação estática com uma camada de compatibilidade. Cada versão de jogo será validada com testes de execução antes de ser declarada compatível.

## Estado do projeto

O importador e a tradução para C++ estão disponíveis. O primeiro alvo de execução continua sendo um programa de diagnóstico próprio de PS2.

- [Cronograma e progresso](CRONOGRAMA.md)
- [Base técnica e critérios de validação](BASE_TECNICA.md)

## Importar uma imagem de PS2

Com Python 3.12, execute estes comandos na raiz do repositório. O segundo argumento é uma pasta nova. `saida/` deve existir e está ignorada pelo Git.

```sh
python -m pip install -r requirements.txt
mkdir saida
python -m doideira import-iso "caminho/do/jogo.iso" "saida/importado"
```

O comando lê uma imagem ISO 9660 com setores de 2048 bytes, encontra a entrada `BOOT2` no `SYSTEM.CNF` e valida o cabeçalho e os segmentos carregáveis do executável ELF32 MIPS little-endian. A pasta criada contém `boot.elf` e `manifest.json`. O manifesto registra o serial, quando identificável, os hashes SHA-256 da ISO e do ELF, o caminho no disco e o ponto de entrada. A identificação da edição fica vinculada ao hash da imagem.

CHD e BIN/CUE bruto ficam fora dos formatos aceitos nesta etapa.

## Recompilar o ELF importado

```sh
python -m doideira recompile "saida/importado" "saida/recompilado"
```

Na primeira execução, o Doideira prepara o analisador e o recompilador da revisão fixada do [PS2Recomp](https://github.com/ran-j/PS2Recomp/tree/ccc1655f4fe015b1615eb1a5d63e15acf6d69561). São necessários Git, CMake 3.21 ou superior, um compilador C++20 e acesso à internet para obter as fontes e as dependências. O cache padrão fica em `%LOCALAPPDATA%\Doideira` no Windows e `~/.cache/Doideira` no Linux. A opção `--tool-cache` permite usar outro diretório. Para um ELF com poucos símbolos, `--function-map caminho.csv` usa um CSV exportado no formato do Ghidra aceito pelo PS2Recomp.

A saída inclui `output/` com as fontes C++, `recomp.toml`, os logs do analisador e do recompilador e `recompile.json` com a revisão das ferramentas e os hashes do ELF, da configuração, dos binários das ferramentas e do código gerado. Em caso de erro de recompilação, a pasta pode conter logs e arquivos parciais. `recompile.json` é publicado depois da geração verificada. A primeira execução do código traduzido, com a camada de compatibilidade, fica para a etapa seguinte.

## Executar os testes

```sh
python -m unittest discover -s tests -v
```

Os testes criam as imagens de entrada durante a execução. O GitHub Actions roda a suíte em Windows e Linux. A verificação com o PS2Recomp real é ativada com `DOIDEIRA_RECOMP_TEST_CACHE` apontando para a pasta de cache das ferramentas. A CI usa esse modo no Linux.
