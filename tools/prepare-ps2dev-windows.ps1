param(
    [string]$OutputRoot = (Join-Path $env:LOCALAPPDATA 'Doideira\ps2dev\v2.0.0')
)

$ErrorActionPreference = 'Stop'
$bin = Join-Path $OutputRoot 'ee\bin'
$assembler = 'mips64r5900el-ps2-elf-as.exe'
$linker = 'mips64r5900el-ps2-elf-ld.bfd.exe'
$downloads = Join-Path $OutputRoot 'downloads'
New-Item -ItemType Directory -Force -Path $bin, $downloads | Out-Null

function Get-VerifiedArchive([string]$Url, [string]$Name, [string]$Sha256) {
    $archive = Join-Path $downloads $Name
    if (!(Test-Path -LiteralPath $archive) -or (Get-FileHash -LiteralPath $archive).Hash -ne $Sha256) {
        curl.exe --fail --silent --show-error --location --retry 3 $Url -o $archive
        if ($LASTEXITCODE) { throw "Falha no download de $Name" }
    }
    if ((Get-FileHash -LiteralPath $archive).Hash -ne $Sha256) {
        throw "SHA-256 incorreto para $Name"
    }
    return $archive
}

$ps2dev = Get-VerifiedArchive `
    'https://github.com/ps2dev/ps2dev/releases/download/v2.0.0/ps2dev-windows-latest.tar.gz' `
    'ps2dev-windows-latest.tar.gz' 'bab98ee210c62aa3bd98d9bdda2af3f92a628e6e3d63e4b52f243ae56e3eb4ce'
$zstd = Get-VerifiedArchive `
    'https://github.com/meta/zstd/releases/download/v1.6.0/zstd-v1.6.0-win32.zip' `
    'zstd-v1.6.0-win32.zip' '22f3f40945660f832a427bdcb2e5113d681e4a342adf2196d31c81570248f537'

# O PS2DEV traz ferramentas x86. A DLL precisa ser da mesma arquitetura.
tar.exe -xf $ps2dev -C $downloads "ps2dev/ee/bin/$assembler" "ps2dev/ee/bin/$linker"
if ($LASTEXITCODE) { throw 'Falha ao extrair as ferramentas do Emotion Engine' }
tar.exe -xf $zstd -C $downloads 'zstd-v1.6.0-win32/dll/libzstd.dll'
if ($LASTEXITCODE) { throw 'Falha ao extrair a biblioteca zstd' }
Copy-Item -LiteralPath (Join-Path $downloads "ps2dev\ee\bin\$assembler") -Destination $bin
Copy-Item -LiteralPath (Join-Path $downloads "ps2dev\ee\bin\$linker") -Destination $bin
Copy-Item -LiteralPath (Join-Path $downloads 'zstd-v1.6.0-win32\dll\libzstd.dll') -Destination $bin
& (Join-Path $bin $assembler) --version | Select-Object -First 1
if ($LASTEXITCODE) { throw 'O assembler do Emotion Engine não iniciou' }
& (Join-Path $bin $linker) --version | Select-Object -First 1
if ($LASTEXITCODE) { throw 'O linker do Emotion Engine não iniciou' }
