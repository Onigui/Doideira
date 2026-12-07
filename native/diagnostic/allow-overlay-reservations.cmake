# PS2Recomp GPL-3.0. Compatibilidade com reservas de overlays sem bytes no ELF.
set(runtime "${SOURCE_DIR}/ps2xRuntime/src/lib/ps2_runtime.cpp")
file(READ "${runtime}" original)
string(REPLACE "\r\n" "\n" original "${original}")
set(marker "// Doideira: empty executable overlay reservation outside RAM.")
string(FIND "${original}" "${marker}" already_applied)
if(NOT already_applied EQUAL -1)
    return()
endif()

set(anchor [=[        if (segmentMemEnd > regionSize)
        {]=])
set(replacement [=[        // Doideira: empty executable overlay reservation outside RAM.
        // A reserved overlay has no file payload to copy into guest memory.
        if (segmentMemEnd > regionSize && !scratch && ph.filesz == 0u && (ph.flags & 0x1u))
        {
            RUNTIME_LOG("Skipping empty overlay reservation " << i << std::endl);
            continue;
        }

        if (segmentMemEnd > regionSize)
        {]=])
string(REPLACE "${anchor}" "${replacement}" updated "${original}")
if(updated STREQUAL original)
    message(FATAL_ERROR "PS2Recomp mudou a checagem de segmentos ELF. Revise o ajuste de overlays.")
endif()
file(WRITE "${runtime}" "${updated}")
