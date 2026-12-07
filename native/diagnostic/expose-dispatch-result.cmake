# Expose the existing PS2Recomp missing-function counter to the boot diagnostic.
set(header "${SOURCE_DIR}/ps2xRuntime/include/ps2_runtime.h")
file(READ "${header}" original)
string(REPLACE "\r\n" "\n" original "${original}")
if(original MATCHES "bool hadMissingFunction\\(")
    return()
endif()
set(anchor "    void resetMissingFunctionReportOnce();")
set(replacement [=[    void resetMissingFunctionReportOnce();
    [[nodiscard]] bool hadMissingFunction() const
    {
        return m_missingFunctionReports.load(std::memory_order_acquire) != 0u;
    }]=])
string(REPLACE "${anchor}" "${replacement}" updated "${original}")
if(updated STREQUAL original)
    message(FATAL_ERROR "PS2Recomp mudou a interface dos diagnósticos de desvios.")
endif()
file(WRITE "${header}" "${updated}")
