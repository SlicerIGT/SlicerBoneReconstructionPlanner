
#slicer_add_python_unittest(SCRIPT ${MODULE_NAME}ModuleTest.py)

# Test of the real AI segmentation tools. It is off by default (e.g. on the dashboards) because it is slow and it installs
# several gigabytes of Python packages (PyTorch, nnU-Net, MOOSE and FennecSeg) in the Slicer that runs it.
# It can also be run without CTest, on a Slicer that has the extensions BoneReconstructionPlanner depends on:
#  Slicer --testing --additional-module-paths <qt-scripted-modules and qt-loadable-modules folders of those extensions> <this repository>/BoneReconstructionPlanner --python-code "import slicer.testing; slicer.testing.runUnitTest(['<this folder>'], 'BoneReconstructionPlannerAISegmentationsTest')"
option(BRP_TEST_AI_SEGMENTATIONS "Test that installs the AI segmentation tools and runs them on the sample data" OFF)
mark_as_advanced(BRP_TEST_AI_SEGMENTATIONS)
if(BRP_TEST_AI_SEGMENTATIONS)
  # _dependency_module_paths is set in the CMakeLists.txt of the module.
  # PyTorch is not there because only the installers of FennecSeg and NNUNet use it
  set(_ai_test_module_paths ${_dependency_module_paths})
  if(EXISTS "${PyTorch_DIR}/${Slicer_QTSCRIPTEDMODULES_LIB_DIR}")
    list(APPEND _ai_test_module_paths ${PyTorch_DIR}/${Slicer_QTSCRIPTEDMODULES_LIB_DIR})
  endif()
  slicer_add_python_unittest(SCRIPT ${MODULE_NAME}AISegmentationsTest.py
    SLICER_ARGS --additional-module-paths ${_ai_test_module_paths}
    )
  # the first run downloads several gigabytes and without a GPU the AI models take many minutes
  set_tests_properties(py_${MODULE_NAME}AISegmentationsTest PROPERTIES TIMEOUT 7200)
endif()
