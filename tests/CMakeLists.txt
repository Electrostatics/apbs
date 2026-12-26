include (CTest)
enable_testing()

message(STATUS "******* TESTING ADDED *****************")
#set (Python3_FIND_ABI "OFF" "ANY" "ANY")
find_package(Python3 ${PYTHON_VERSION} EXACT REQUIRED COMPONENTS Interpreter)

set(TESTS_CFG_FILE ${CMAKE_SOURCE_DIR}/tests/test_cases.cfg)

# Some native solvers write a fixed io.mc filename in the working directory.
function(add_isolated_native_test name)
    set(work_dir "${CMAKE_CURRENT_BINARY_DIR}/work/${name}")
    file(MAKE_DIRECTORY "${work_dir}")
    add_test(NAME "${name}" COMMAND $<TARGET_FILE:${name}> WORKING_DIRECTORY "${work_dir}")
endfunction()

add_test(NAME atom_potentials_test
    COMMAND ${Python3_EXECUTABLE}
        ${CMAKE_CURRENT_SOURCE_DIR}/test_atom_potentials.py $<TARGET_FILE:apbs>)
set_tests_properties(atom_potentials_test PROPERTIES TIMEOUT 180 LABELS regression)

add_test(NAME born_regression_test
    COMMAND ${Python3_EXECUTABLE}
        ${CMAKE_CURRENT_SOURCE_DIR}/test_born_regression.py $<TARGET_FILE:apbs>)
set_tests_properties(born_regression_test PROPERTIES TIMEOUT 300 LABELS regression)

add_test(NAME mgprol_keyword_test
    COMMAND ${Python3_EXECUTABLE}
        ${CMAKE_CURRENT_SOURCE_DIR}/test_mgprol.py $<TARGET_FILE:apbs>)
set_tests_properties(mgprol_keyword_test PROPERTIES TIMEOUT 300 LABELS regression)

if(EXISTS ${TESTS_CFG_FILE})
    file(READ ${TESTS_CFG_FILE} TEST_CASES_FILE)
    string(REPLACE "\n" ";" TEST_CASES_LINES ${TEST_CASES_FILE}) 
    foreach(_line ${TEST_CASES_LINES})
        if(${_line} MATCHES "^\\[")
            string(REPLACE "[" "" _line ${_line})
            string(REPLACE "]" "" _line ${_line})
            string(REGEX REPLACE "[-].*$" "" _shortname ${_line})
            string(TOUPPER "ENABLE_${_shortname}" OPTION_NAME)
            message(STATUS "******* FOUND TEST CASE ${_shortname}, ${_line}")
            if (DEFINED "${OPTION_NAME}" AND NOT ${OPTION_NAME})
                message(STATUS "******* SKIPPING TEST CASE ${_shortname}, ${_line}")
            else()
                add_test(NAME "${_line}_test" WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
                    COMMAND ${Python3_EXECUTABLE} "${CMAKE_CURRENT_SOURCE_DIR}/apbs_tester.py"
                        -e $<TARGET_FILE:apbs> -t "${_line}"
                        -l "${CMAKE_CURRENT_BINARY_DIR}/${_line}_test.log")
            endif()
        endif()
    endforeach()
else()
    message(FATAL  "******* MISSING Test Config (${TESTS_CFG_FILE})")
endif()

add_executable(vacc_surf_test vacc_surf_test.c)
target_link_libraries(vacc_surf_test
    apbs_generic
    apbs_mg
    apbs_pmgc
    apbs_fem
    apbs_routines
    ${APBS_LIBS}
)
if(APPLE)
    target_link_libraries(vacc_surf_test "-framework CoreFoundation")
endif()
add_isolated_native_test(vacc_surf_test)
set_tests_properties(vacc_surf_test PROPERTIES TIMEOUT 60 LABELS unit)

add_executable(pmg_trilin_test pmg_trilin_test.c)
target_link_libraries(pmg_trilin_test
    apbs_generic
    apbs_mg
    apbs_pmgc
    apbs_fem
    apbs_routines
    ${APBS_LIBS}
)
if(APPLE)
    target_link_libraries(pmg_trilin_test "-framework CoreFoundation")
endif()
add_isolated_native_test(pmg_trilin_test)
set_tests_properties(pmg_trilin_test PROPERTIES TIMEOUT 60 LABELS unit)

add_executable(pmg_opprol_test pmg_opprol_test.c)
target_link_libraries(pmg_opprol_test
    apbs_generic
    apbs_mg
    apbs_pmgc
    apbs_fem
    apbs_routines
    ${APBS_LIBS}
)
if(APPLE)
    target_link_libraries(pmg_opprol_test "-framework CoreFoundation")
endif()
add_isolated_native_test(pmg_opprol_test)
set_tests_properties(pmg_opprol_test PROPERTIES TIMEOUT 60 LABELS unit)

add_executable(vpbe_reuse_test vpbe_reuse_test.c)
target_link_libraries(vpbe_reuse_test
    apbs_generic
    apbs_mg
    apbs_pmgc
    apbs_fem
    apbs_routines
    ${APBS_LIBS}
)
if(APPLE)
    target_link_libraries(vpbe_reuse_test "-framework CoreFoundation")
endif()
add_isolated_native_test(vpbe_reuse_test)
set_tests_properties(vpbe_reuse_test PROPERTIES TIMEOUT 60 LABELS unit)

add_executable(vpmg_fill_test vpmg_fill_test.c)
target_link_libraries(vpmg_fill_test
    apbs_generic
    apbs_mg
    apbs_pmgc
    apbs_fem
    apbs_routines
    ${APBS_LIBS}
)
if(APPLE)
    target_link_libraries(vpmg_fill_test "-framework CoreFoundation")
endif()
add_isolated_native_test(vpmg_fill_test)
set_tests_properties(vpmg_fill_test PROPERTIES TIMEOUT 60 LABELS unit)

add_executable(vgrid_dx_test vgrid_dx_test.c)
target_link_libraries(vgrid_dx_test
    apbs_generic
    apbs_mg
    apbs_pmgc
    apbs_fem
    apbs_routines
    ${APBS_LIBS}
)
if(APPLE)
    target_link_libraries(vgrid_dx_test "-framework CoreFoundation")
endif()
add_isolated_native_test(vgrid_dx_test)
set_tests_properties(vgrid_dx_test PROPERTIES TIMEOUT 60 LABELS unit)

if(ENABLE_OPENMP)
    add_executable(openmp_parity_test openmp_parity_test.c)
    target_link_libraries(openmp_parity_test
        apbs_generic
        apbs_mg
        apbs_pmgc
        apbs_fem
        apbs_routines
        ${APBS_LIBS}
    )
    if(APPLE)
        target_link_libraries(openmp_parity_test "-framework CoreFoundation")
    endif()
    add_isolated_native_test(openmp_parity_test)
    set_tests_properties(openmp_parity_test PROPERTIES TIMEOUT 60 SKIP_RETURN_CODE 77 LABELS unit)
endif()

add_executable(npbe_boltzmann_test npbe_boltzmann_test.c)
target_link_libraries(npbe_boltzmann_test
    apbs_generic
    apbs_mg
    apbs_pmgc
    apbs_fem
    apbs_routines
    ${APBS_LIBS}
)
if(APPLE)
    target_link_libraries(npbe_boltzmann_test "-framework CoreFoundation")
endif()
add_isolated_native_test(npbe_boltzmann_test)
set_tests_properties(npbe_boltzmann_test PROPERTIES TIMEOUT 60 LABELS unit)

add_executable(mg_para_test mg_para_test.c)
target_link_libraries(mg_para_test
    apbs_generic
    apbs_mg
    apbs_pmgc
    apbs_fem
    apbs_routines
    ${APBS_LIBS}
)
if(APPLE)
    target_link_libraries(mg_para_test "-framework CoreFoundation")
endif()
add_isolated_native_test(mg_para_test)
set_tests_properties(mg_para_test PROPERTIES TIMEOUT 60 LABELS unit)

add_executable(gsrb7_pipeline_test gsrb7_pipeline_test.c)
target_link_libraries(gsrb7_pipeline_test
    apbs_generic
    apbs_mg
    apbs_pmgc
    apbs_fem
    apbs_routines
    ${APBS_LIBS}
)
if(APPLE)
    target_link_libraries(gsrb7_pipeline_test "-framework CoreFoundation")
endif()
add_isolated_native_test(gsrb7_pipeline_test)
set_tests_properties(gsrb7_pipeline_test PROPERTIES TIMEOUT 60 LABELS unit)
