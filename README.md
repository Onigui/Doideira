# Doideira

O Doideira é um projeto de sistema de jogos instalável em aparelhos compatíveis. A visão é reunir uma loja, instalação automatizada e uma biblioteca que organiza os jogos por console e exibe suas capas em um carrossel. O primeiro console de origem é o PlayStation 2. Windows x64 e Android ARM64 são os primeiros destinos do conversor.

A meta é preservar o comportamento dos jogos, incluindo gráficos, áudio, controles, ritmo e saves. O projeto combina recompilação estática com uma camada de compatibilidade. Cada versão de jogo será validada com testes de execução antes de ser declarada compatível.

## Estado do projeto

O importador, a tradução para C++ e o primeiro diagnóstico nativo para Windows x64 estão disponíveis. A execução de jogos completos será validada em etapas posteriores.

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

A saída inclui `output/` com as fontes C++, `recomp.toml`, os logs do analisador e do recompilador e `recompile.json` com a revisão das ferramentas e os hashes do ELF, da configuração, dos binários das ferramentas e do código gerado. Alguns ELFs permitem gerar fontes mesmo com erros de tradução. O comando informa esses erros e os registra no relatório para apoiar o diagnóstico de compatibilidade.

## Verificar a execução nativa no Windows x64

Use PowerShell na raiz do repositório, com Git, CMake e Ninja disponíveis. O script prepara o assembler e o linker do Emotion Engine a partir da versão fixada do PS2DEV. A opção `-WithHostCompiler` também prepara o LLVM-MinGW para Windows x64 e o seleciona na sessão atual do PowerShell. Quem já tem as ferramentas do Emotion Engine pode usar `--ps2-bin` para indicar o diretório `ee/bin`.

```powershell
.\tools\prepare-ps2dev-windows.ps1 -WithHostCompiler
New-Item -ItemType Directory -Force saida | Out-Null
python -m doideira native-diagnostic "saida/diagnostico"
```

O comando monta o ELF de [`sum.s`](native/diagnostic/sum.s), cria uma ISO própria, importa e recompila o ELF e liga o C++ gerado à camada de compatibilidade do PS2Recomp. Na pasta `native/` ficam `doideira-diagnostic.exe` e o `boot.elf` de que ele precisa para carregar os segmentos. O diagnóstico usa uma chamada de função, um laço, um desvio e uma escrita em RAM. `native-diagnostic.json` e `native-run.log` registram o resultado de quatro entradas. O diagnóstico roda no console de texto, sem BIOS original ou emulador externo.

Para repetir uma execução, entre em `saida/diagnostico/native` e use `./doideira-diagnostic.exe boot.elf 12`. O resultado esperado é `DOIDEIRA_RESULT limit=12 return=78 memory=78`.

## Investigar a inicialização de um jogo no Windows x64

Use a mesma sessão do PowerShell preparada com LLVM-MinGW e Ninja. O processador precisa ter SSE4.1 para o código vetorial gerado. Informe o diretório `output` do comando `recompile` e execute a sonda com o `boot.elf` desse mesmo resultado e a ISO usada na importação.

```powershell
cmake -S native/diagnostic -B saida/boot-windows -G Ninja -DDOIDEIRA_BUILD_BOOT=ON `
  -DPS2RECOMP_REVISION=ccc1655f4fe015b1615eb1a5d63e15acf6d69561 `
  "-DDOIDEIRA_GENERATED=$((Resolve-Path saida/recompilado/output).Path)"
cmake --build saida/boot-windows --target doideira-boot --parallel 6
$iso = "caminho/do/jogo.iso"
New-Item -ItemType Directory saida/disco | Out-Null
tar.exe -xf $iso -C saida/disco
& ./saida/boot-windows/doideira-boot.exe ./saida/recompilado/boot.elf $iso ./saida/disco 2>&1 |
  Tee-Object -FilePath ./saida/boot-windows/execucao.log
```

A sonda usa a ISO para leituras por setor e a pasta extraída para os serviços que abrem arquivos pelo nome. Ela abre a janela do runtime e executa o código recompilado pelo escalonador do Emotion Engine. O log registra a entrada e, caso o runtime reporte uma função ausente, o endereço da primeira falha. Nesse caso o processo retorna código 3. Consulte o log de tradução e o de execução ao avaliar a compatibilidade.

## Comparar com resultados de um PS2 físico

Depois de criar o diagnóstico atualizado, rode a comparação na mesma sessão do PowerShell. Se o PS2DEV estiver em outro local, use `--ps2-bin` também neste comando.

```powershell
python -m doideira native-compare "saida/diagnostico" "saida/comparacao"
```

O Doideira executa 16 instruções inteiras com 12 pares de operandos e compara os 192 resultados de 128 bits no registrador e na RAM com a [referência do ps2autotests](reference/ps2autotests/README.md). `native-comparison.json` registra as verificações e, quando há uma falha, a primeira divergência observada. A comparação diferencia uma divergência de CPU de uma falha no executor ou na escrita em RAM. Sondas separadas verificam a rejeição de uma ISO truncada e comparam a primeira instrução gerada com o ELF, incluindo o caso conhecido de sobreposição entre `.reginfo` e `.text`.

## Executar os testes

```sh
python -m unittest discover -s tests -v
```

Os testes criam as imagens de entrada durante a execução. O GitHub Actions roda a suíte em Windows e Linux. A verificação com o PS2Recomp real é ativada com `DOIDEIRA_RECOMP_TEST_CACHE` apontando para a pasta de cache das ferramentas. A CI usa esse modo no Linux e roda o diagnóstico nativo e a comparação no Windows.
