
set(EMU_CFILE ${EMU_CFILE}
	${CMAKE_CURRENT_SOURCE_DIR}/EMU_zlx.c
	${CMAKE_CURRENT_SOURCE_DIR}/EMU_Context.c
	${CMAKE_CURRENT_SOURCE_DIR}/EMU__CPU.c
	${CMAKE_CURRENT_SOURCE_DIR}/EMU_Machine.c
	${CMAKE_CURRENT_SOURCE_DIR}/EMU_Memory.c
	${CMAKE_CURRENT_SOURCE_DIR}/EMU_Device.c
	${CMAKE_CURRENT_SOURCE_DIR}/EMU__NIC.c
	${CMAKE_CURRENT_SOURCE_DIR}/EMU_Display.c
)

add_executable(zlx-emu ${EMU_CFILE})

include_directories(zlx-emu)

target_link_libraries(zlx-emu
	PUBLIC

	ZLX_commons
	MY_library
)

target_include_directories(zlx-emu
	PUBLIC

	ZLX_commons
	MY_library
)

