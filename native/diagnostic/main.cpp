#include <array>
#include <charconv>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <memory>
#include <string_view>

#include "ps2_runtime.h"
#include "ps2_runtime_macros.h"
#include "Syscalls/RPC.h"

namespace
{
using Quad = std::array<uint32_t, 4>;
constexpr uint32_t resultAddress = 0x00180000;
constexpr uint32_t finished = 0x01FFFFFC;
constexpr std::array operations = {
    "addu", "and", "daddu", "dsllv", "dsrav", "dsrlv", "dsubu", "nor",
    "or", "sllv", "slt", "sltu", "srav", "srlv", "subu", "xor",
};

bool parseQuad(std::string_view hex, Quad& result)
{
    if (hex.size() != 32)
    {
        return false;
    }
    for (size_t index = 0; index < result.size(); ++index)
    {
        const char* first = hex.data() + (3 - index) * 8;
        const char* last = first + 8;
        const auto parsed = std::from_chars(first, last, result[index], 16);
        if (parsed.ec != std::errc{} || parsed.ptr != last)
        {
            return false;
        }
    }
    return true;
}

void printQuad(const Quad& value)
{
    for (auto word = value.rbegin(); word != value.rend(); ++word)
    {
        std::cout << std::hex << std::setw(8) << std::setfill('0') << *word;
    }
}

void prepareAlu(PS2Runtime& runtime, const std::array<Quad, 3>& input)
{
    auto* cpu = &runtime.cpu();
    SET_GPR_U32(cpu, 4, resultAddress);
    SET_GPR_U32(cpu, 7, 1);
    uint32_t address = resultAddress;
    for (const auto& quad : input)
    {
        for (uint32_t word : quad)
        {
            runtime.memory().write32(address, word);
            address += 4;
        }
    }
}

void printAlu(PS2Runtime& runtime)
{
    std::cout << '\n';
    for (size_t index = 0; index < operations.size(); ++index)
    {
        Quad actualRegister;
        std::memcpy(actualRegister.data(), &runtime.cpu().r[8 + index], sizeof(actualRegister));
        Quad actualMemory;
        const auto address = resultAddress + 48 + static_cast<uint32_t>(index) * 16;
        for (uint32_t word = 0; word < actualMemory.size(); ++word)
        {
            actualMemory[word] = runtime.memory().read32(address + word * 4);
        }
        std::cout << "DOIDEIRA_ALU " << operations[index] << ' ';
        printQuad(actualRegister);
        std::cout << ' ';
        printQuad(actualMemory);
        std::cout << '\n';
    }
}

bool verifyRpcBinding(PS2Runtime& runtime)
{
    auto* ram = runtime.memory().getRDRAM();
    auto* cpu = &runtime.cpu();
    constexpr uint32_t sid = 0x01234567;
    constexpr uint32_t queue = 0x00181000;
    constexpr uint32_t server = 0x00181100;
    constexpr uint32_t buffer = 0x00181200;
    constexpr uint32_t callbackBuffer = 0x00181300;
    constexpr uint32_t stack = 0x00181400;
    const auto isUnbound = [ram](uint32_t id)
    {
        const auto request = ps2_syscalls::findEeRpcServer(ram, id);
        return !request.server && !request.buffer && !request.callbackBuffer;
    };

    if (!isUnbound(sid))
        return false;
    SET_GPR_U32(cpu, 4, queue);
    SET_GPR_U32(cpu, 5, 1);
    ps2_syscalls::SifSetRpcQueue(ram, cpu, &runtime);

    const auto registerServer = [&]
    {
        SET_GPR_U32(cpu, 4, server);
        SET_GPR_U32(cpu, 5, sid);
        SET_GPR_U32(cpu, 6, cpu->pc);
        SET_GPR_U32(cpu, 7, buffer);
        SET_GPR_U32(cpu, 29, stack);
        runtime.memory().write32(stack + 0x10, 0);
        runtime.memory().write32(stack + 0x14, callbackBuffer);
        runtime.memory().write32(stack + 0x18, queue);
        ps2_syscalls::SifRegisterRpc(ram, cpu, &runtime);
    };
    registerServer();
    const auto binding = ps2_syscalls::findEeRpcServer(ram, sid);
    if (binding.server != server || binding.buffer != buffer ||
        binding.callbackBuffer != callbackBuffer || !isUnbound(sid + 1))
        return false;

    SET_GPR_U32(cpu, 4, server);
    SET_GPR_U32(cpu, 5, queue);
    ps2_syscalls::SifRemoveRpc(ram, cpu, &runtime);
    if (!isUnbound(sid))
        return false;

    registerServer();
    SET_GPR_U32(cpu, 4, queue);
    ps2_syscalls::SifRemoveRpcQueue(ram, cpu, &runtime);
    return isUnbound(sid);
}
}

int main(int argc, char** argv)
{
    const bool aluMode = argc == 6 && std::string_view(argv[2]) == "--alu";
    const bool loadOnly = argc == 3 && std::string_view(argv[2]) == "--load-only";
    const bool rpcBinding = argc == 3 && std::string_view(argv[2]) == "--rpc-bind";
    if (argc != 3 && !aluMode)
    {
        std::cerr << "Uso: doideira-diagnostic.exe boot.elf LIMITE, --load-only, --rpc-bind ou --alu A B DESTINO\n";
        return 2;
    }
    std::array<Quad, 3> input;
    uint32_t limit = 0;
    if (aluMode)
    {
        for (size_t index = 0; index < input.size(); ++index)
        {
            if (!parseQuad(argv[3 + index], input[index]))
            {
                std::cerr << "Cada valor da ALU deve ter 32 dígitos hexadecimais.\n";
                return 2;
            }
        }
    }
    else if (!loadOnly && !rpcBinding)
    {
        const std::string_view limitArgument = argv[2];
        const auto end = limitArgument.data() + limitArgument.size();
        const auto parsed = std::from_chars(limitArgument.data(), end, limit);
        if (parsed.ec != std::errc{} || parsed.ptr != end || limit > 65535)
        {
            std::cerr << "Limite deve ser um inteiro de 0 a 65535.\n";
            return 2;
        }
    }

    auto runtime = std::make_unique<PS2Runtime>();
    runtime->setMissingFunctionPolicy(PS2Runtime::MissingFunctionPolicy::Stop);
    if (!runtime->memory().initialize() || !runtime->syncCoreSubsystems() || !runtime->loadELF(argv[1]))
    {
        std::cerr << "Não foi possível inicializar o diagnóstico de PS2.\n";
        return 1;
    }
    if (loadOnly)
    {
        std::cout << "\nDOIDEIRA_ELF_LOADED entry=0x" << std::hex << runtime->cpu().pc << '\n';
        return 0;
    }
    if (rpcBinding)
    {
        if (!verifyRpcBinding(*runtime))
        {
            std::cerr << "O registro de serviços RPC do EE divergiu.\n";
            return 1;
        }
        std::cout << "\nDOIDEIRA_RPC_BIND_PASSED\n";
        return 0;
    }

    auto* cpu = &runtime->cpu();
    SET_GPR_U32(cpu, 31, finished);
    if (aluMode)
    {
        prepareAlu(*runtime, input);
    }
    else
    {
        SET_GPR_U32(cpu, 4, limit);
        SET_GPR_U32(cpu, 5, resultAddress);
        SET_GPR_U32(cpu, 7, 0);
        runtime->memory().write32(resultAddress, 0xFFFFFFFFu);
    }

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

    if (aluMode)
    {
        printAlu(*runtime);
    }
    else
    {
        std::cout << "\nDOIDEIRA_RESULT limit=" << limit
                  << " return=" << GPR_U32(cpu, 2)
                  << " memory=" << runtime->memory().read32(resultAddress) << '\n';
    }
    return 0;
}
