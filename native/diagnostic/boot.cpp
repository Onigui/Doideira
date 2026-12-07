#include <exception>
#include <filesystem>
#include <iostream>
#include <memory>

#include "ps2_runtime.h"

int main(int argc, char** argv)
{
    if (argc != 3 && argc != 4)
    {
        std::cerr << "Uso: doideira-boot.exe boot.elf jogo.iso [pasta-do-disco-extraido]\n";
        return 2;
    }

    try
    {
        const std::filesystem::path elf = argv[1];
        const std::filesystem::path disc = argv[2];
        const std::filesystem::path discRoot = argc == 4 ? argv[3] : "";
        if (!std::filesystem::is_regular_file(elf) || !std::filesystem::is_regular_file(disc))
        {
            std::cerr << "Informe o ELF recompilado e a imagem ISO usados na conversão.\n";
            return 2;
        }
        if (!discRoot.empty() && !std::filesystem::is_directory(discRoot))
        {
            std::cerr << "A pasta dos arquivos extraídos do disco não existe.\n";
            return 2;
        }

        auto runtime = std::make_unique<PS2Runtime>();
        runtime->setMissingFunctionPolicy(PS2Runtime::MissingFunctionPolicy::Stop);
        auto paths = PS2Runtime::getIoPaths();
        paths.cdImage = disc;
        PS2Runtime::setIoPaths(paths);
        if (!runtime->initialize("Doideira") || !runtime->loadELF(elf.string()))
        {
            std::cerr << "Falha ao inicializar o executor ou carregar o ELF.\n";
            return 1;
        }
        if (!discRoot.empty())
        {
            // loadELF aponta o VFS para a pasta do ELF antes de preparar o runtime.
            paths = PS2Runtime::getIoPaths();
            paths.cdRoot = discRoot;
            PS2Runtime::setIoPaths(paths);
        }
        std::cout << "\nDOIDEIRA_BOOT entry=0x" << std::hex << runtime->cpu().pc << std::dec << std::endl;
        runtime->run();
        if (runtime->hadMissingFunction())
        {
            std::cerr << "\nDOIDEIRA_BOOT_MISSING_FUNCTION\n";
            return 3;
        }
        std::cout << "\nDOIDEIRA_BOOT_STOPPED\n";
        return 0;
    }
    catch (const std::exception& error)
    {
        std::cerr << "Falha no executor de PS2. " << error.what() << '\n';
        return 1;
    }
}
