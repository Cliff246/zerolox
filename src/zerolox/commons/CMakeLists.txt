
set(ZLX_COMMONS_CFILES ${ZLX_COMMONS_CFILES}
	${CMAKE_CURRENT_SOURCE_DIR}/isa/ISA_zerolox.c
	${CMAKE_CURRENT_SOURCE_DIR}/isa/ISA_versions.c
	${CMAKE_CURRENT_SOURCE_DIR}/pseudo/PSUDO_Operation.c
	${CMAKE_CURRENT_SOURCE_DIR}/syntax/SYTX_syntax.c
)


add_library(ZLX_commons ${ZLX_COMMONS_CFILES})


include_directories(ZLX_commons)

target_include_directories(ZLX_commons 
	PUBLIC

	${CMAKE_CURRENT_SOURCE_DIR}/
)


target_link_libraries(ZLX_commons

	MY_library
)

