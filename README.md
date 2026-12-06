# Doideira

O Doideira é um projeto de sistema de jogos instalável em aparelhos compatíveis. A visão é reunir uma loja, instalação automatizada e uma biblioteca que organiza os jogos por console e exibe suas capas em um carrossel. O primeiro console de origem é o PlayStation 2. Windows x64 e Android ARM64 são os primeiros destinos do conversor.

A meta é preservar o comportamento dos jogos, incluindo gráficos, áudio, controles, ritmo e saves. O projeto combina recompilação estática com uma camada de compatibilidade. Cada versão de jogo será validada com testes de execução antes de ser declarada compatível.

## Estado do projeto

Etapa 2 concluída. O importador local está disponível e a suíte automatizada roda em Windows e Linux. A próxima etapa integra a recompilação. O primeiro alvo de execução continua sendo um programa de diagnóstico próprio de PS2.

- [Cronograma e progresso](CRONOGRAMA.md)
- [Base técnica e critérios de validação](BASE_TECNICA.md)

## Importar uma imagem de PS2

Com Python 3.12, execute estes comandos na raiz do repositório. O segundo argumento é uma pasta nova, com o diretório pai já existente.

```sh
python -m pip install -r requirements.txt
python -m doideira import-iso "caminho/do/jogo.iso" "saida-do-jogo"
```

O comando lê uma imagem ISO 9660 com setores de 2048 bytes, encontra a entrada `BOOT2` no `SYSTEM.CNF` e valida o cabeçalho e os segmentos carregáveis do executável ELF32 MIPS little-endian. A pasta criada contém `boot.elf` e `manifest.json`. O manifesto registra o serial, quando identificável, os hashes SHA-256 da ISO e do ELF, o caminho no disco e o ponto de entrada. A identificação da edição fica vinculada ao hash da imagem.

CHD e BIN/CUE bruto ficam fora dos formatos aceitos nesta etapa. A saída fica pronta para a etapa de recompilação, que ainda será integrada.

## Executar os testes

```sh
python -m unittest discover -s tests -v
```

Os testes criam as imagens de entrada durante a execução. O GitHub Actions roda a mesma suíte em Windows e Linux.
