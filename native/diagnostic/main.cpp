#include <charconv>
#include <cstdint>
#include <iostream>
#include <memory>
#include <string_view>

#include "ps2_runtime.h"
#include "ps2_runtime_macros.h"

int main(int argc, char** argv)
{
    if (argc != 3)
    {
        std::cerr << "Uso: doideira-diagnostic.exe boot.elf LIMITE\n";
        return 2;
    }
    const std::string_view limitArgument = argv[2];
    const auto end = limitArgument.data() + limitArgument.size();
    uint32_t limit = 0;
    const auto parsed = std::from_chars(limitArgument.data(), end, limit);
    if (parsed.ec != std::errc{} || parsed.ptr != end || limit > 65535)
    {
        std::cerr << "Limite deve ser um inteiro de 0 a 65535.\n";
        return 2;
    }

    auto runtime = std::make_unique<PS2Runtime>();
    runtime->setMissingFunctionPolicy(PS2Runtime::MissingFunctionPolicy::Stop);
    if (!runtime->memory().initialize() || !runtime->syncCoreSubsystems() || !runtime->loadELF(argv[1]))
    {
        std::cerr << "Não foi possível inicializar o diagnóstico de PS2.\n";
        return 1;
    }

    constexpr uint32_t resultAddress = 0x00180000;
    constexpr uint32_t finished = 0x01FFFFFC;
    auto* cpu = &runtime->cpu();
    SET_GPR_U32(cpu, 4, limit);
    SET_GPR_U32(cpu, 5, resultAddress);
    SET_GPR_U32(cpu, 31, finished);
    runtime->memory().write32(resultAddress, 0xFFFFFFFFu);

    auto* ram = runtime->memory().getRDRAM();
    for (unsigned count = 0; cpu->pc != finished && count < 32; ++count)
    {
        if (runtime->isStopRequested() || !runtime->hasFunction(cpu->pc))
        {
            break;
        }
        runtime->lookupFunction(cpu->pc)(ram, cpu, runtime.get());
    }
    if (cpu->pc != finished || runtime->isStopRequested())
    {
        std::cerr << "O código recompilado não retornou ao executor. PC=0x" << std::hex << cpu->pc << '\n';
        return 1;
    }

    std::cout << "\nDOIDEIRA_RESULT limit=" << limit
              << " return=" << GPR_U32(cpu, 2)
              << " memory=" << runtime->memory().read32(resultAddress) << '\n';
    return 0;
}
