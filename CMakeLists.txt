
cmake_minimum_required(VERSION 3.15)

project(zerolox C)



add_subdirectory(src)

include(CTest)
if(BUILD_TESTING)
    add_executable(ZLX_ISA_versions_test tests/isa_versions_test.c)
    target_link_libraries(ZLX_ISA_versions_test PRIVATE ZLX_commons)
    add_test(NAME isa_versions COMMAND ZLX_ISA_versions_test)
    add_executable(ZLX_ISA_width_test tests/isa_width_test.c)
    target_link_libraries(ZLX_ISA_width_test PRIVATE ZLX_commons)
    add_test(NAME isa_width COMMAND ZLX_ISA_width_test)
    add_executable(ZLX_ISA_compact_execution_test
        tests/isa_compact_execution_test.c
        src/zerolox/emulator/EMU__CPU.c
        src/zerolox/emulator/EMU_Memory.c
        src/zerolox/emulator/EMU_Machine.c
        src/zerolox/emulator/EMU_Device.c
        src/zerolox/emulator/EMU__NIC.c
        src/zerolox/emulator/EMU_Display.c
    )
    target_include_directories(ZLX_ISA_compact_execution_test PRIVATE src/zerolox/emulator)
    target_link_libraries(ZLX_ISA_compact_execution_test PRIVATE ZLX_commons)
    add_test(NAME isa_compact_execution COMMAND ZLX_ISA_compact_execution_test)
    add_executable(ZLX_EMU__NIC_test
        tests/emu_nic_test.c
        src/zerolox/emulator/EMU__CPU.c
        src/zerolox/emulator/EMU_Memory.c
        src/zerolox/emulator/EMU_Machine.c
        src/zerolox/emulator/EMU_Device.c
        src/zerolox/emulator/EMU__NIC.c
        src/zerolox/emulator/EMU_Display.c
    )
    target_include_directories(ZLX_EMU__NIC_test PRIVATE src/zerolox/emulator)
    target_link_libraries(ZLX_EMU__NIC_test PRIVATE ZLX_commons)
    add_test(NAME emu_nic COMMAND ZLX_EMU__NIC_test)
    add_executable(ZLX_ASM_argument_test
        tests/argument_test.c
        src/zerolox/assembler/ASM_Argument.c
    )
    target_include_directories(ZLX_ASM_argument_test PRIVATE src/zerolox/assembler)
    target_link_libraries(ZLX_ASM_argument_test PRIVATE MY_library)
    add_test(NAME assembler_argument COMMAND ZLX_ASM_argument_test)
    foreach(case invalid_head negative_head inactive_head null_group duplicate_root full)
        add_test(NAME assembler_argument_${case} COMMAND ZLX_ASM_argument_test ${case})
        set_tests_properties(assembler_argument_${case} PROPERTIES WILL_FAIL TRUE)
    endforeach()
    add_executable(MY_lexer_test tests/lexer_test.c)
    target_link_libraries(MY_lexer_test PRIVATE MY_library)
    add_test(NAME lexer COMMAND MY_lexer_test)
    add_executable(MY_token_group_test tests/token_group_test.c)
    target_link_libraries(MY_token_group_test PRIVATE MY_library)
    add_test(NAME token_group COMMAND MY_token_group_test)
    add_executable(ZLX_ASM_statement_test
        tests/statement_test.c
        src/zerolox/assembler/ASM_Statement.c
        src/zerolox/assembler/ASM_Operation.c
		src/zerolox/assembler/ASM_Argument.c

    )
    target_include_directories(ZLX_ASM_statement_test PRIVATE src/zerolox/assembler)
    target_link_libraries(ZLX_ASM_statement_test PRIVATE ZLX_commons MY_library)
    add_test(NAME assembler_statement COMMAND ZLX_ASM_statement_test)

    set_target_properties(
        ZLX_ISA_versions_test
        ZLX_ISA_width_test
        ZLX_ISA_compact_execution_test
        ZLX_EMU__NIC_test
        ZLX_ASM_argument_test
        MY_lexer_test
        MY_token_group_test
        ZLX_ASM_statement_test
        PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/testing"
    )
endif()


add_custom_target(copy_asm ALL
	COMMAND ${CMAKE_COMMAND} -E copy_directory
			${CMAKE_CURRENT_SOURCE_DIR}/asm
			${CMAKE_BINARY_DIR}/asm
	COMMENT "Copying asm directory to build"
)



# The experimental R assembler is staged independently of the official C assembler.
set(PYASM_DIR "${CMAKE_CURRENT_SOURCE_DIR}/experiments/tobe/assembler")
set(PYASM_ISA_DIR "${CMAKE_CURRENT_SOURCE_DIR}/src/zerolox/commons/isa")

add_custom_target(copy_pyasm ALL
	COMMAND ${CMAKE_COMMAND} -E make_directory "${CMAKE_BINARY_DIR}/pyasm/isa"
	COMMAND ${CMAKE_COMMAND} -E copy_if_different
		"${PYASM_DIR}/__main__.py"
		"${PYASM_DIR}/assembler.py"
		"${PYASM_DIR}/dialect.py"
		"${PYASM_DIR}/extra.py"
		"${PYASM_DIR}/image.py"
		"${PYASM_DIR}/linker.py"
		"${PYASM_DIR}/model.py"
		"${PYASM_DIR}/opcodes.py"
		"${PYASM_DIR}/syntax.py"
		"${PYASM_DIR}/values.py"
		"${PYASM_DIR}/example.zlx"
		"${CMAKE_BINARY_DIR}/pyasm"
	COMMAND ${CMAKE_COMMAND} -E copy_if_different
		"${PYASM_ISA_DIR}/ISA_zerolox.h"
		"${PYASM_ISA_DIR}/ISA_zerolox.c"
		"${CMAKE_BINARY_DIR}/pyasm/isa"
	COMMENT "Copying experimental Python R assembler to build"
	VERBATIM
)

add_custom_target(copy_networking ALL
	COMMAND ${CMAKE_COMMAND} -E make_directory "${CMAKE_BINARY_DIR}/networking"
	COMMAND ${CMAKE_COMMAND} -E copy_if_different
		"${CMAKE_CURRENT_SOURCE_DIR}/experiments/networking/peer.py"
		"${CMAKE_BINARY_DIR}/networking/peer.py"
	COMMENT "Copying network lab tools to build"
	VERBATIM
)

add_dependencies(zlx-emu copy_asm copy_pyasm copy_networking)
