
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
        src/zerolox/emulator/EMU__CPU_major.c
        src/zerolox/emulator/EMU__CPU_minor.c
        src/zerolox/emulator/EMU_Memory.c
    )
    target_include_directories(ZLX_ISA_compact_execution_test PRIVATE src/zerolox/emulator)
    target_link_libraries(ZLX_ISA_compact_execution_test PRIVATE ZLX_commons)
    add_test(NAME isa_compact_execution COMMAND ZLX_ISA_compact_execution_test)
    add_executable(ZLX_EMU_cpu_version_test
        tests/emu_cpu_version_test.c
        src/zerolox/emulator/EMU__CPU.c
        src/zerolox/emulator/EMU__CPU_major.c
        src/zerolox/emulator/EMU__CPU_minor.c
        src/zerolox/emulator/EMU_Machine.c
        src/zerolox/emulator/EMU_Memory.c
    )
    target_include_directories(ZLX_EMU_cpu_version_test PRIVATE src/zerolox/emulator)
    target_link_libraries(ZLX_EMU_cpu_version_test PRIVATE ZLX_commons)
    add_test(NAME emu_cpu_version COMMAND ZLX_EMU_cpu_version_test)
    foreach(case early_r64 unimplemented_r64 early_w unimplemented_w direct_major direct_minor)
        add_test(NAME emu_cpu_version_${case} COMMAND ZLX_EMU_cpu_version_test ${case})
        set_tests_properties(emu_cpu_version_${case} PROPERTIES WILL_FAIL TRUE)
    endforeach()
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
endif()


add_custom_target(copy_asm ALL
	COMMAND ${CMAKE_COMMAND} -E copy_directory
			${CMAKE_CURRENT_SOURCE_DIR}/asm
			${CMAKE_BINARY_DIR}/asm
	COMMENT "Copying asm directory to build"
)

