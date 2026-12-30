import os
import sys
import unittest
import logging
import vtk, qt, ctk, slicer, math
import numpy as np
from slicer.ScriptedLoadableModule import *
from slicer.util import VTKObservationMixin
from BRPLib.helperFunctions import *
from BRPLib.guiWidgets import *
from BRPLib.MOOSEHelper import *
from BRPLib.FennecSegHelper import *
from BRPLib.DentalSegmentatorHelper import *
from BRPLib.VSPAnimation import VirtualSurgicalPlanAnimation
import json
import traceback

#
# BoneReconstructionPlanner
#

class BoneReconstructionPlanner(ScriptedLoadableModule):
  """Uses ScriptedLoadableModule base class, available at:
  https://github.com/Slicer/Slicer/blob/master/Base/Python/slicer/ScriptedLoadableModule.py
  """

  def __init__(self, parent):
    ScriptedLoadableModule.__init__(self, parent)
    self.parent.title = "BoneReconstructionPlanner"  # TODO: make this more human readable by adding spaces
    self.parent.categories = ["Planning"]  # TODO: set categories (folders where the module shows up in the module selector)
    self.parent.dependencies = ["Markups"]  # Markups is listed so it unloads after BRP: exit() calls slicer.modules.markups during shutdown
    self.parent.contributors = ["Mauro I. Dominguez, Andras Lasso, Manjula Herath"]  # TODO: replace with "Firstname Lastname (Organization)"
    # TODO: update with short description of the module and a link to online module documentation
    self.parent.helpText = """
A 3D Slicer module for virtual surgical planning of mandibular reconstruction with vascularized fibula free flap and generation of patient-specific surgical guides.
See the whole project in <a href="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner">this link</a>.
"""
    # TODO: replace with organization, grant and thanks
    self.parent.acknowledgementText = """
Mauro I. Dominguez developed this module for his final project of engineering studies ​at FCEIA-UNR under the supervision and advice of PhD. Andras Lasso at PerkLab, and the clinical inputs of Dr. Manjula Herath.
"""

    # Avoid a crash at exit on Linux if python-gdcm is installed
    makePythonGDCMUseItsOwnSymbols()

    # Additional initialization step after application startup is complete
    slicer.app.connect("startupCompleted()", registerSampleData)
    slicer.app.connect("startupCompleted()", addBRPLayout)

#
# Register sample data sets in Sample Data module
#

def registerSampleData():
  """
  Add datasets to Sample Data module.
  """
  # It is always recommended to provide sample data for users to make it easy to try the module,
  # but if no sample data is available then this method (and associated startupCompeted signal connection) can be removed.

  import SampleData
  iconsPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons')

  # To ensure that the source code repository remains small (can be downloaded and installed quickly)
  # it is recommended to store data sets that are larger than a few MB in a Github release.

  # BoneReconstructionPlanner1
  SampleData.SampleDataLogic.registerCustomSampleDataSource(
    # Category and sample name displayed in Sample Data module
    category='BoneReconstructionPlanner',
    sampleName='CTFibulaCropped',
    # Thumbnail should have size of approximately 260x280 pixels and stored in Resources/Icons folder.
    # It can be created by Screen Capture module, "Capture all views" option enabled, "Number of images" set to "Single".
    thumbnailFileName=os.path.join(iconsPath, 'iconCTFibulaCropped.png'),
    # Download URL and target file name
    uris="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/CTFibulaCropped.nrrd",
    fileNames='CTFibulaCropped.nrrd',
    # Checksum to ensure file integrity. Can be computed by this command:
    #  import hashlib; print(hashlib.sha256(open(filename, "rb").read()).hexdigest())
    checksums = 'SHA256:5febc47a8fba6b43440be2b475f9defadffe9b47b1316d04217208b4497a4f72',
    # This node name will be used when the data set is loaded
    nodeNames='CTFibulaCropped'
  )

  # BoneReconstructionPlanner2
  SampleData.SampleDataLogic.registerCustomSampleDataSource(
    # Category and sample name displayed in Sample Data module
    category='BoneReconstructionPlanner',
    sampleName='CTFibula',
    thumbnailFileName=os.path.join(iconsPath, 'iconCTFibula.png'),
    # Download URL and target file name
    uris="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/CTFibula.nrrd",
    fileNames='CTFibula.nrrd',
    checksums = 'SHA256:715ae01091b642677e6065b8d7bb4d15ed9adaf31c057f4b53ea70a425bba7a4',
    # This node name will be used when the data set is loaded
    nodeNames='CTFibula'
  )

  # BoneReconstructionPlanner3
  SampleData.SampleDataLogic.registerCustomSampleDataSource(
    # Category and sample name displayed in Sample Data module
    category='BoneReconstructionPlanner',
    sampleName='CTMandible',
    thumbnailFileName=os.path.join(iconsPath, 'iconCTMandible.png'),
    # Download URL and target file name
    uris="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/CTMandible.nrrd",
    fileNames='CTMandible.nrrd',
    checksums = 'SHA256:352aefed1905bd2ad7373972a6bb115bd494e26e4fc438d2c8679384dcfd2654',
    # This node name will be used when the data set is loaded
    nodeNames='CTMandible'
  )

  # BoneReconstructionPlanner4
  SampleData.SampleDataLogic.registerCustomSampleDataSource(
    # Category and sample name displayed in Sample Data module
    category='BoneReconstructionPlanner',
    sampleName='FibulaSegmentation',
    thumbnailFileName=os.path.join(iconsPath, 'iconFibulaSegmentation.png'),
    loadFileType='SegmentationFile',
    # Download URL and target file name
    uris="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/FibulaSegmentation.seg.nrrd",
    fileNames='FibulaSegmentation.seg.nrrd',
    checksums = 'SHA256:517bfe11a87b709cb8aa6d4187f41d8c86a8d9a033667a4fc8c8b95bf3eeb99d',
    # This node name will be used when the data set is loaded
    nodeNames='FibulaSegmentation'
  )
  
  # BoneReconstructionPlanner5
  SampleData.SampleDataLogic.registerCustomSampleDataSource(
    # Category and sample name displayed in Sample Data module
    category='BoneReconstructionPlanner',
    sampleName='FibulaSegmentationWithFakeVessels',
    thumbnailFileName=os.path.join(iconsPath, 'iconFibulaSegmentation.png'),
    loadFileType='SegmentationFile',
    # Download URL and target file name
    uris="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/FibulaSegmentationWithFakeVessels.seg.nrrd",
    fileNames='FibulaSegmentation.seg.nrrd',
    checksums = 'SHA256:e6e305f156c6a2f875ec1e05cc8cfe062edc81a5874c79a45365e7e3ce6b282b',
    # This node name will be used when the data set is loaded
    nodeNames='FibulaSegmentation'
  )

  # BoneReconstructionPlanner6
  SampleData.SampleDataLogic.registerCustomSampleDataSource(
    # Category and sample name displayed in Sample Data module
    category='BoneReconstructionPlanner',
    sampleName='MandibleSegmentation',
    thumbnailFileName=os.path.join(iconsPath, 'iconMandibleSegmentation.png'),
    loadFileType='SegmentationFile',
    # Download URL and target file name
    uris="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/MandibleSegmentation.seg.nrrd",
    fileNames='MandibleSegmentation.seg.nrrd',
    checksums = 'SHA256:d815406843f7945997c8eee6d7cd906e707ed5a1a6aabb2787c5203297e3ef01',
    # This node name will be used when the data set is loaded
    nodeNames='MandibleSegmentation'
  )

  # BoneReconstructionPlanner7
  SampleData.SampleDataLogic.registerCustomSampleDataSource(
    # Category and sample name displayed in Sample Data module
    category='BoneReconstructionPlanner',
    sampleName='TestPlanBRP',
    thumbnailFileName=os.path.join(iconsPath, 'iconTestPlanBRP.png'),
    loadFileType='SceneFile',
    loadFiles="True",
    # Download URL and target file name
    uris="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/TestPlanBRP.mrb",
    fileNames='TestPlanBRP.mrb',
    checksums = 'SHA256:8d377afbad96d494d51d8752fea7837ccf2177c54e0182ff3f712e01d90f8057',
    # This node name will be used when the data set is loaded
    nodeNames='TestPlanBRP'
  )

  # BoneReconstructionPlanner8
  SampleData.SampleDataLogic.registerCustomSampleDataSource(
    # Category and sample name displayed in Sample Data module
    category='BoneReconstructionPlanner',
    sampleName='personalizedFibulaGuide',
    thumbnailFileName=os.path.join(iconsPath, 'iconFibulaGuide.png'),
    # Download URL and target file name
    uris="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/example_FibulaSurgicalGuidePrototype.stl",
    fileNames='example_FibulaSurgicalGuidePrototype.stl',
    checksums = 'SHA256:c737827f1c3f8f2ba3384a6946a0570cbc174485442d823c8a1490318db686ff',
    # This node name will be used when the data set is loaded
    nodeNames='personalizedFibulaGuide'
  )

  # BoneReconstructionPlanner9
  SampleData.SampleDataLogic.registerCustomSampleDataSource(
    # Category and sample name displayed in Sample Data module
    category='BoneReconstructionPlanner',
    sampleName='personalizedMandibleGuide',
    thumbnailFileName=os.path.join(iconsPath, 'iconMandibleGuide.png'),
    # Download URL and target file name
    uris="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/example_MandibleSurgicalGuidePrototype.stl",
    fileNames='example_MandibleSurgicalGuidePrototype.stl',
    checksums = 'SHA256:645805038a74737a6a04017e3d6e786342b5e61d47c0f925789b7fed442bc187',
    # This node name will be used when the data set is loaded
    nodeNames='personalizedMandibleGuide'
  )

  # BoneReconstructionPlanner10
  SampleData.SampleDataLogic.registerCustomSampleDataSource(
    # Category and sample name displayed in Sample Data module
    category='BoneReconstructionPlanner',
    sampleName='neoMandible',
    thumbnailFileName=os.path.join(iconsPath, 'iconNeoMandible.png'),
    # Download URL and target file name
    uris="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/example_MandibleReconstructionModel.stl",
    fileNames='example_MandibleReconstructionModel.stl',
    checksums = 'SHA256:e1e5a355c6752802161185d087002645dc5f5d6a02892f690a02a412f333b7d8',
    # This node name will be used when the data set is loaded
    nodeNames='neoMandible'
  )

def readDefaultParameters():
  """
  Return default parameters as a dict
  """
  defaultParametersPath = os.path.join(os.path.dirname(__file__), 'Resources/defaultParameters.json')
  # read as json and convert to dictionary
  with open(defaultParametersPath, 'r') as file:
    defaultParametersDict = json.load(file)
  return defaultParametersDict

def setRemoteCacheLimit(cacheLimit_MB):
  """
  Set the size limit of the folder where the downloaded files are cached
  (Edit->Application Settings->Cache) and save it for the next sessions
  """
  # this panel updates the cache manager and saves the setting at once
  cachePanel = slicer.app.settingsDialog().findChild("qSlicerSettingsCachePanel")
  if cachePanel is not None:
    cachePanel.setCacheSize(cacheLimit_MB)
  else:
    slicer.mrmlScene.GetCacheManager().SetRemoteCacheLimit(cacheLimit_MB)
    slicer.app.userSettings().setValue("Cache/Size", cacheLimit_MB)

def confirm_cache_size_is_enough_for_test_data():
  """
  The test data does not fit in the default cache so it gets deleted after each download
  (the cache is pruned) and it has to be downloaded again on each load.
  Show dialog to increase the cache size limit if it is too small.
  """
  cacheManager = slicer.mrmlScene.GetCacheManager()
  if cacheManager is None:
    return
  cacheLimit_MB = cacheManager.GetRemoteCacheLimit()
  if cacheLimit_MB >= TEST_DATA_SIZE_MB:
    return

  increase_cache_msg_box = ctk.ctkMessageBox()
  increase_cache_msg_box.setAttribute(qt.Qt.WA_DeleteOnClose)
  increase_cache_msg_box.setWindowTitle("Increase the cache size?")
  increase_cache_msg_box.setText(
    f"The test data takes around {TEST_DATA_SIZE_MB}MB but the cache size limit is only "
    f"{cacheLimit_MB}MB, so the downloaded files get deleted and they have to be downloaded "
    "again each time the test data is loaded.\n\n"
    f"Do you want to increase the cache size limit to {RECOMMENDED_CACHE_SIZE_MB}MB "
    "(Edit->Application Settings->Cache) so the test data is downloaded only once?"
  )
  increase_cache_msg_box.setIcon(qt.QMessageBox.Question)
  increase_cache_msg_box.setStandardButtons(qt.QMessageBox.Yes | qt.QMessageBox.No)
  increase_cache_msg_box.setDefaultButton(qt.QMessageBox.Yes)
  increase_cache_msg_box.dontShowAgainVisible = True
  increase_cache_msg_box.dontShowAgainSettingsKey = "BRP/IncreaseCacheSizeForTestData"

  if increase_cache_msg_box.exec() == qt.QMessageBox.Yes:
    setRemoteCacheLimit(RECOMMENDED_CACHE_SIZE_MB)

def confirm_clean_and_load_test_data():
  """
  Show dialog to load test data
  """
  confirm_close_msg_box = ctk.ctkMessageBox()
  confirm_close_msg_box.setAttribute(qt.Qt.WA_DeleteOnClose)
  confirm_close_msg_box.setWindowTitle("Delete everything and load test data?")
  confirm_close_msg_box.setText("The scene will be cleaned and test data will be loaded. Do you want to proceed?")

  confirm_close_msg_box.addButton("Clean scene and load test data", qt.QMessageBox.AcceptRole)
  confirm_close_msg_box.addButton(qt.QMessageBox.Cancel)

  confirm_close_msg_box.setIcon(qt.QMessageBox.Question)
  result_code = confirm_close_msg_box.exec()

  if result_code == qt.QMessageBox.Cancel:
    return False
  if result_code == qt.QMessageBox.AcceptRole:
    confirm_cache_size_is_enough_for_test_data()
    cleanSceneAndLoadTestData()
  return True

def cleanSceneAndLoadTestData():
  """
  Clean the scene and load the test data without asking for confirmation.
  The CDash test calls this directly because nobody can click the modal confirmation dialog there.
  """
  slicer.mrmlScene.Clear()
  import SampleData
  sampleDataLogic = SampleData.SampleDataLogic()
  sampleDataLogic.downloadSample('CTMandible')
  sampleDataLogic.downloadSample('CTFibula')
  sampleDataLogic.downloadSample('MandibleSegmentation')
  #sampleDataLogic.downloadSample('FibulaSegmentation')
  sampleDataLogic.downloadSample('FibulaSegmentationWithFakeVessels')

def getLightsModuleLogic():
  """
  Get the logic of the Lights module (Sandbox extension), None if the module is not available
  """
  try:
    return slicer.modules.lights.widgetRepresentation().self().logic
  except:
    return None

def showMessageIfLightsModuleIsMissing():
  """
  Tell the user to install the Sandbox extension if the Lights module is not available
  """
  if getLightsModuleLogic() is None:
    errorString = "BoneReconstructionPlanner: Lights module is not available. Install Sandbox extension"
    slicer.util.messageBox(
      errorString,
      dontShowAgainSettingsKey = "BRP/MissingSandboxExtension"
    )

def setLightingMode(renderingMode = "Lamp"):
  """
  Select rendering mode
  """
  layoutManager = slicer.app.layoutManager()
  if layoutManager is None:
    # no views to light (e.g. running without main window)
    return
  lightsLogic = getLightsModuleLogic()
  if lightsLogic is None:
    # the missing module is reported by showMessageIfLightsModuleIsMissing on enter and on lighting mode change,
    # not here: exit() calls this while the application quits, after the Lights module was unloaded
    return
  layoutViewNodes = [layoutManager.threeDWidget(i).mrmlViewNode() for i in range(layoutManager.threeDViewCount)]
  viewNodesList = slicer.util.getNodesByClass("vtkMRMLViewNode")
  for viewNode in viewNodesList:
    # the Lights module can only light views that are shown in the layout
    if viewNode.IsA("vtkMRMLVirtualRealityViewNode") or viewNode in layoutViewNodes:
      lightsLogic.addManagedView(viewNode)
  if renderingMode == "Lamp":
    lightsLogic.setUseLightKit(False)
    lightsLogic.setSingleLightIntensity(1.0)
    lightsLogic.setUseSSAO(False)
  elif renderingMode == "Lamp and Shadows":
    lightsLogic.setUseLightKit(False)
    lightsLogic.setSingleLightIntensity(1.0)
    lightsLogic.setUseSSAO(True)
  elif renderingMode == "MultiLamp":
    lightsLogic.setUseLightKit(True)
    lightsLogic.setUseSSAO(False)
  elif renderingMode == "MultiLamp and Shadows":
    lightsLogic.setUseLightKit(True)
    lightsLogic.setUseSSAO(True)

def displayOrientation3DCube(display):
  """
  Select visibility of the 3D Cube on the corner of the 3D views
  """
  threeDViewNodes = slicer.util.getNodesByClass("vtkMRMLViewNode")
  if len(threeDViewNodes) == 0:
    return
  for viewNode in threeDViewNodes:
    if display:
      viewNode.SetOrientationMarkerType(slicer.vtkMRMLAbstractViewNode.OrientationMarkerTypeCube)
    else:
      viewNode.SetOrientationMarkerType(slicer.vtkMRMLAbstractViewNode.OrientationMarkerTypeNone)
    viewNode.SetOrientationMarkerSize(slicer.vtkMRMLAbstractViewNode.OrientationMarkerSizeMedium)

def setModelsLightingInterpolationMethod(interpolationMethod = "Gouraud"):
  """
  Select models' lighting interpolation method
  """
  DEFAULT_LIGHTING_VALUES_GOURAUD = {
    "Ambient": 0.0,
    "Diffuse": 1.0,
    "Specular": 0.0,
    "Power": 1.0,
    "Metallic": 0.0,
    "Roughness": 0.5
  }
  PREFERRED_LIGHTING_EMPIRICAL_VALUES_PBR = {
    "Diffuse": 1.0,
    "Metallic": 0.0,
    "Roughness": 0.3
  }

  shNode = slicer.vtkMRMLSubjectHierarchyNode.GetSubjectHierarchyNode(slicer.mrmlScene)
  folderSubjectHierarchyID = shNode.GetItemByName("BoneReconstructionPlanner")
  childIDs = vtk.vtkIdList()
  shNode.GetItemChildren(folderSubjectHierarchyID, childIDs, True)

  for id in range(childIDs.GetNumberOfIds()):
    itemID = childIDs.GetId(id)
    dataNode = shNode.GetItemDataNode(itemID)
    if (dataNode is None) or not(dataNode.IsA("vtkMRMLModelNode")):
      continue
    displayNode = dataNode.GetDisplayNode()
    if displayNode:
      if interpolationMethod == "PBR":
        # Set interpolation to PBR
        displayNode.SetInterpolation(slicer.vtkMRMLDisplayNode.PBRInterpolation)
        displayNode.SetDiffuse(PREFERRED_LIGHTING_EMPIRICAL_VALUES_PBR["Diffuse"])
        displayNode.SetMetallic(PREFERRED_LIGHTING_EMPIRICAL_VALUES_PBR["Metallic"])
        displayNode.SetRoughness(PREFERRED_LIGHTING_EMPIRICAL_VALUES_PBR["Roughness"])
      elif interpolationMethod == "Gouraud":
        # Set interpolation to Gouraud
        displayNode.SetInterpolation(slicer.vtkMRMLDisplayNode.GouraudInterpolation)
        displayNode.SetAmbient(DEFAULT_LIGHTING_VALUES_GOURAUD["Ambient"])
        displayNode.SetDiffuse(DEFAULT_LIGHTING_VALUES_GOURAUD["Diffuse"])
        displayNode.SetSpecular(DEFAULT_LIGHTING_VALUES_GOURAUD["Specular"])
        displayNode.SetPower(DEFAULT_LIGHTING_VALUES_GOURAUD["Power"])
        displayNode.SetMetallic(DEFAULT_LIGHTING_VALUES_GOURAUD["Metallic"])
        displayNode.SetRoughness(DEFAULT_LIGHTING_VALUES_GOURAUD["Roughness"])

slicer.MANDIBLE_VIEW_SINGLETON_TAG = "1"
slicer.FIBULA_VIEW_SINGLETON_TAG = "2"
slicer.RED_VIEW_ID = "vtkMRMLSliceNodeRed"
slicer.MANDIBLE_VIEW_ID = "vtkMRMLViewNode1"
slicer.FIBULA_VIEW_ID = "vtkMRMLViewNode2"
slicer.BRPLayoutId=101
slicer.PLANE_SIDE_SIZE = 50.
slicer.PLANE_GLYPH_SCALE = 2.5
slicer.THREE_D_PRINTABLE_OBJECT_COLOR = [243/255, 149/255, 42/255] # orange

slicer.FIBULA_SEGMENTS_MEASUREMENT_MODES = ["center2center", "proximal2proximal", "distal2distal"]

# AI models of the legs segmentation (items of legsSegmentationAIModelComboBox) -> [extension name, module name]
LEGS_SEGMENTATION_AI_MODEL_EXTENSION_AND_MODULE_NAMES = {
  "FennecSeg": ["FennecSeg", "fennecseg"],
  "MOOSE": ["SlicerMOOSE", "moose"],
}

# devices where each AI model can run (items of its device combobox), as the AI tool names them,
# "auto" runs on the GPU if PyTorch sees one, otherwise on the CPU
if sys.platform.startswith("darwin"):
  # no CUDA on macOS, SlicerMOOSE turns MPS off because the PyTorch of Slicer has no Conv3D on MPS
  AI_MODEL_DEVICES_DICT = {
    "DentalSegmentator": ["auto", "mps", "cpu"],
    "FennecSeg": ["auto", "mps", "cpu"],
    "MOOSE": ["auto", "cpu"],
  }
else:
  AI_MODEL_DEVICES_DICT = {
    "DentalSegmentator": ["auto", "cuda", "cpu"],
    "FennecSeg": ["auto", "cuda", "cpu"],
    "MOOSE": ["auto", "cuda", "cpu"],
  }

TEXT_LABEL_OVERLAP_EPSILON = 0.3 # mm, overlap of text labels into the guide boxes so boolean operations are robust

BIGGER_MITER_BOX_DISTANCE_TO_FIBULA_STEP = 0.5 # mm, the bigger miter boxes move away from the fibula in steps of this size till their bottom face does not touch it

SAW_BOX_PLANE_OUT_OF_PLANE_TOLERANCE = 1e-6 # mm, smaller movements of a saw box plane out of its plane are kept

TEST_DATA_SIZE_MB = 500 # approximate size of CTMandible, CTFibula and their segmentations
RECOMMENDED_CACHE_SIZE_MB = 1024

USING_GUI = not(slicer.app.commandOptions().noMainWindow)

def addBRPLayout():
  if not USING_GUI:
    return

  BRPLayout = f"""
    <layout type="vertical">
    <item>
      <layout type="horizontal">
      <item>
        <view class="vtkMRMLViewNode" singletontag="{slicer.MANDIBLE_VIEW_SINGLETON_TAG}">
        <property name="viewlabel" action="default">1</property>
        </view>
      </item>
      <item>
        <view class="vtkMRMLSliceNode" singletontag="Red">
        <property name="orientation" action="default">Axial</property>
        <property name="viewlabel" action="default">R</property>
        <property name="viewcolor" action="default">#F34A33</property>
        </view>
      </item>
      </layout>
    </item>
    <item>
      <view class="vtkMRMLViewNode" singletontag="{slicer.FIBULA_VIEW_SINGLETON_TAG}">
      <property name="viewlabel" action="default">2</property>
      </view>
    </item>
    </layout>
  """
  # Built-in layout IDs are all below 100, so you can choose any large random number
  # for your custom layout ID.

  # Add button to layout selector toolbar for this custom layout
  viewToolBar = slicer.util.mainWindow().findChild('QToolBar', 'ViewToolBar')
  layoutMenu = viewToolBar.widgetForAction(viewToolBar.actions()[0]).menu()
  layoutSwitchActionParent = layoutMenu  # use `layoutMenu` to add inside layout list, use `viewToolBar` to add next the standard layout list
  BRPLayoutExists = False
  for action in layoutSwitchActionParent.actions():
    if action.data() == slicer.BRPLayoutId:
      BRPLayoutExists = True
      break
  if not BRPLayoutExists:
    layoutManager = slicer.app.layoutManager()
    layoutManager.layoutLogic().GetLayoutNode().AddLayoutDescription(slicer.BRPLayoutId, BRPLayout)
    # add it to layout menu
    layoutSwitchAction = layoutSwitchActionParent.addAction("BoneReconstructionPlanner") # add inside layout list
    layoutSwitchAction.setData(slicer.BRPLayoutId)
    layoutSwitchAction.setIcon(qt.QIcon(':Icons/Go.png'))
    layoutSwitchAction.setToolTip('3D Mandible View, Red Slice and 3D Fibula View')
    return True
  return False

def setBRPLayout():
  if not USING_GUI:
    return
  layoutManager = slicer.app.layoutManager()
  layoutManager.setLayout(slicer.BRPLayoutId)

#
# BoneReconstructionPlannerWidget
#

class BoneReconstructionPlannerWidget(ScriptedLoadableModuleWidget, VTKObservationMixin):
  """Uses ScriptedLoadableModuleWidget base class, available at:
  https://github.com/Slicer/Slicer/blob/master/Base/Python/slicer/ScriptedLoadableModule.py
  """

  def __init__(self, parent=None):
    """
    Called when the user opens the module the first time and the widget is initialized.
    """
    self.version = "5.13.0.26.12" # Slicer preview release version + BRP code date (YY.MM)
    ScriptedLoadableModuleWidget.__init__(self, parent)
    VTKObservationMixin.__init__(self)  # needed for parameter node observation
    self.logic = None
    self._parameterNode = None
    self._shNode = None
    self._updatingGUIFromParameterNode = False
    self.sceneImportInProgress = False
    self.pristinePlanFolderIDBeforeSceneImport = 0
    self.vspAnimation = None
    # the .mrb file the plan was last saved to or loaded from with the "Save plan" and "Load plan" buttons
    self.planFilePathOfLastSaveOrLoad = ""

  def setup(self):
    """
    Called when the user opens the module the first time and the widget is initialized.
    """
    ScriptedLoadableModuleWidget.setup(self)

    # Load widget from .ui file (created by Qt Designer).
    # Additional widgets can be instantiated manually and added to self.layout.
    uiWidget = slicer.util.loadUI(self.resourcePath('UI/BoneReconstructionPlanner.ui'))
    self.layout.addWidget(uiWidget)
    self.ui = slicer.util.childWidgetVariables(uiWidget)

    # Set scene in MRML widgets. Make sure that in Qt designer the top-level qMRMLWidget's
    # "mrmlSceneChanged(vtkMRMLScene*)" signal in is connected to each MRML widget's.
    # "setMRMLScene(vtkMRMLScene*)" slot.
    uiWidget.setMRMLScene(slicer.mrmlScene)

    #processingLabel = qt.QLabel("Processing...")
    #processingLabel.setAlignment(qt.Qt.AlignCenter)
    #processingLabel.setStyleSheet("QLabel {color: green; font-family: 'Lato Semibold'; font-size: 30pt;}")
    #slicer.util.mainWindow().statusBar().insertWidget(0,processingLabel)
    #self.ui.processingLabel = processingLabel

    # additional UI setup
    self.ui.versionLabel.text = f"Version: {self.version}" 

    import os
    updatePlanningIconPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons/update_48.svg')

    generateFibulaPlanesFibulaBonePiecesAndTransformThemToMandibleButton = checkablePushButtonWithIcon(
      "Update\nvirtual\nplan",
      qt.QIcon(updatePlanningIconPath)
    )
    generateFibulaPlanesFibulaBonePiecesAndTransformThemToMandibleButton.setToolTip(
      "Update fibula planes and update fibula bone pieces and preview them on the mandible"
    )
    
    updateVSPButtonsLayout = self.ui.updateVSPButtonsFrame.layout()
    updateVSPButtonsLayout.insertWidget(0, generateFibulaPlanesFibulaBonePiecesAndTransformThemToMandibleButton)

    self.ui.generateFibulaPlanesFibulaBonePiecesAndTransformThemToMandibleButton = generateFibulaPlanesFibulaBonePiecesAndTransformThemToMandibleButton

    mailIconPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons/mail_48.svg')
    self.ui.emailBugReportButton.setIcon(qt.QIcon(mailIconPath))
    self.ui.emailFeatureRequestButton.setIcon(qt.QIcon(mailIconPath))
    
    openDocumentationIconPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons/quick_reference_48.svg')
    self.ui.openDocumentationButton.setIcon(qt.QIcon(openDocumentationIconPath))

    testDataIconPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons/experiment_48.svg')
    self.ui.loadTestCaseButton.setIcon(qt.QIcon(testDataIconPath))

    boneIconPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons/bone_48.svg')
    self.ui.makeModelsButton.setIcon(qt.QIcon(boneIconPath))

    fibulaNormalizationTransformIconPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons/fibula_normalization_transform.png')
    self.ui.fibulaNormalizationTransformButton.setIcon(qt.QIcon(fibulaNormalizationTransformIconPath))

    #targetIconPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons/target_48.svg')
    #self.ui.centerFibulaLineButton.setIcon(qt.QIcon(targetIconPath))
    
    planeIconPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons/MarkupsPlaneMouseModePlaceAdd.png')
    self.ui.addCutPlaneButton.setIcon(qt.QIcon(planeIconPath))
    trashbinIconPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons/MarkupsDelete.png')
    self.ui.removeCutPlaneButton.setIcon(qt.QIcon(trashbinIconPath))
    visibilityIconPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons/visibility_48.svg')
    self.ui.interCondylarBeamVisibilityToolButton.setIcon(qt.QIcon(visibilityIconPath))
    increaseIconPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons/add_48.svg')
    self.ui.interCondylarBeamIncreaseSizeButton.setIcon(qt.QIcon(increaseIconPath))
    decreaseIconPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons/remove_48.svg')
    self.ui.interCondylarBeamDecreaseSizeButton.setIcon(qt.QIcon(decreaseIconPath))

    self.ui.neomandibleVisibilityButton.setIcon(qt.QIcon(visibilityIconPath))
    
    recycleIconPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons/recycle_48.svg')
    self.ui.hardVSPUpdateButton.setIcon(qt.QIcon(recycleIconPath))
    
    lockIconPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons/lock_48.svg')
    self.ui.lockVSPButton.setIcon(qt.QIcon(lockIconPath))

    self.ui.playVSPAnimationButton.setIcon(
      self.ui.playVSPAnimationButton.style().standardIcon(qt.QStyle.SP_MediaPlay)
    )
    self.ui.exportVSPAnimationButton.setIcon(
      self.ui.exportVSPAnimationButton.style().standardIcon(qt.QStyle.SP_DialogSaveButton)
    )
    self.ui.exportSurgicalGuidesAndNeomandibleAsSTLFilesButton.setIcon(
      self.ui.exportSurgicalGuidesAndNeomandibleAsSTLFilesButton.style().standardIcon(qt.QStyle.SP_DialogSaveButton)
    )
    self.ui.savePlanButton.setIcon(
      self.ui.savePlanButton.style().standardIcon(qt.QStyle.SP_DialogSaveButton)
    )
    self.ui.loadPlanButton.setIcon(
      self.ui.loadPlanButton.style().standardIcon(qt.QStyle.SP_DialogOpenButton)
    )

    self.ui.showMandiblePlanesToolButton.setIcon(qt.QIcon(visibilityIconPath))
    self.ui.showMandiblePlanesToolButton.setIconSize(qt.QSize(24,24))
    self.ui.showMandiblePlanesToolButton.setMinimumSize(24,24)

    axesIconPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons/axes.svg')
    self.ui.showMandiblePlanesInteractionHandlesToolButton.setIcon(qt.QIcon(axesIconPath))
    self.ui.showMandiblePlanesInteractionHandlesToolButton.setIconSize(qt.QSize(24,24))
    self.ui.showMandiblePlanesInteractionHandlesToolButton.setMinimumSize(24,24)

    inCameraPlaneIconPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons/linked_camera_48.svg')
    self.ui.inCameraPlaneInteractionHandlesToolButton.setIcon(qt.QIcon(inCameraPlaneIconPath))
    self.ui.inCameraPlaneInteractionHandlesToolButton.setIconSize(qt.QSize(24,24))
    self.ui.inCameraPlaneInteractionHandlesToolButton.setMinimumSize(24,24)

    booleanOperationsIconPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons/construction_48.svg')
    self.ui.create3DModelOfTheReconstructionButton.setIcon(qt.QIcon(booleanOperationsIconPath))
    self.ui.makeBooleanOperationsToFibulaSurgicalGuideBaseButton.setIcon(qt.QIcon(booleanOperationsIconPath))
    self.ui.makeBooleanOperationsToFibulaSurgicalGuideBaseButton.setIconSize(qt.QSize(48,48))
    self.ui.makeBooleanOperationsToMandibleSurgicalGuideBaseButton.setIcon(qt.QIcon(booleanOperationsIconPath))
    self.ui.makeBooleanOperationsToMandibleSurgicalGuideBaseButton.setIconSize(qt.QSize(48,48))

    #self.ui.dentalImplantCylinderSelector.addAttribute('vtkMRMLModelNode','isDentalImplantCylinder','True')



    # Create logic class. Logic implements all computations that should be possible to run
    # in batch mode, without a graphical user interface.
    self.logic = BoneReconstructionPlannerLogic()
    self.vspAnimation = VirtualSurgicalPlanAnimation(
      self.logic,
      self.onVSPAnimationStateChanged,
    )

    # mandibularCurvePlaceWidget
    placeWidget = self.ui.mandibleCurvePlaceWidget
    placeWidget.setInteractionNode(slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton"))
    placeWidget.setCurrentNode(self.logic.getMandibularCurve())
    placeWidget.buttonsVisible = False
    placeWidget.placeButton().show()
    placeWidget.deleteButton().show()
    placeWidget.placeMultipleMarkups = slicer.qSlicerMarkupsPlaceWidget.ForcePlaceSingleMarkup
    placeWidget.setDeleteAllControlPointsOptionVisible(False)

    # fibulaLinePlaceWidget
    placeWidget = self.ui.fibulaLinePlaceWidget
    placeWidget.setInteractionNode(slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton"))
    placeWidget.setCurrentNode(self.logic.getFibulaLine())
    placeWidget.buttonsVisible = False
    placeWidget.placeButton().show()
    placeWidget.deleteButton().show()
    #placeWidget.placeMultipleMarkups = slicer.qSlicerMarkupsPlaceWidget.ForcePlaceMultipleMarkups
    placeWidget.placeMultipleMarkups = slicer.qSlicerMarkupsPlaceWidget.ForcePlaceSingleMarkup
    placeWidget.setDeleteAllControlPointsOptionVisible(False)

    # interCondylarBeamLinePlaceWidget
    placeWidget = self.ui.interCondylarBeamLinePlaceWidget
    placeWidget.setInteractionNode(slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton"))
    placeWidget.setCurrentNode(self.logic.getInterCondylarBeamLine())
    placeWidget.buttonsVisible = False
    placeWidget.placeButton().show()
    placeWidget.deleteButton().show()
    #placeWidget.placeMultipleMarkups = slicer.qSlicerMarkupsPlaceWidget.ForcePlaceMultipleMarkups
    placeWidget.placeMultipleMarkups = slicer.qSlicerMarkupsPlaceWidget.ForcePlaceSingleMarkup
    placeWidget.setDeleteAllControlPointsOptionVisible(False)

    # miterBoxLinePlaceWidget
    placeWidget = self.ui.miterBoxDirectionLinePlaceWidget
    placeWidget.setInteractionNode(slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton"))
    placeWidget.setCurrentNode(self.logic.getMiterBoxDirectionLine())
    placeWidget.buttonsVisible = False
    placeWidget.placeButton().show()
    placeWidget.deleteButton().show()
    #placeWidget.placeMultipleMarkups = slicer.qSlicerMarkupsPlaceWidget.ForcePlaceMultipleMarkups
    placeWidget.placeMultipleMarkups = slicer.qSlicerMarkupsPlaceWidget.ForcePlaceSingleMarkup
    placeWidget.setDeleteAllControlPointsOptionVisible(False)

    # fibulaFiducialsPlaceWidget
    placeWidget = self.ui.fibulaFiducialsPlaceWidget
    placeWidget.setInteractionNode(slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton"))
    placeWidget.setCurrentNode(self.logic.getFibulaFiducials())
    placeWidget.buttonsVisible = False
    placeWidget.placeButton().show()
    placeWidget.deleteButton().show()
    #placeWidget.placeMultipleMarkups = slicer.qSlicerMarkupsPlaceWidget.ForcePlaceMultipleMarkups
    placeWidget.placeMultipleMarkups = slicer.qSlicerMarkupsPlaceWidget.ForcePlaceSingleMarkup
    placeWidget.setDeleteAllControlPointsOptionVisible(False)

    # mandibleFiducialsPlaceWidget
    placeWidget = self.ui.mandibleFiducialsPlaceWidget
    placeWidget.setInteractionNode(slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton"))
    placeWidget.setCurrentNode(self.logic.getMandibleFiducials())
    placeWidget.buttonsVisible = False
    placeWidget.placeButton().show()
    placeWidget.deleteButton().show()
    #placeWidget.placeMultipleMarkups = slicer.qSlicerMarkupsPlaceWidget.ForcePlaceMultipleMarkups
    placeWidget.placeMultipleMarkups = slicer.qSlicerMarkupsPlaceWidget.ForcePlaceSingleMarkup
    placeWidget.setDeleteAllControlPointsOptionVisible(False)

    # mandibleBridgeCurvePlaceWidget
    placeWidget = self.ui.mandibleBridgeCurvePlaceWidget
    placeWidget.setInteractionNode(slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton"))
    placeWidget.setCurrentNode(self.logic.getMandibleBridgeCurve())
    placeWidget.buttonsVisible = False
    placeWidget.placeButton().show()
    placeWidget.deleteButton().show()
    #placeWidget.placeMultipleMarkups = slicer.qSlicerMarkupsPlaceWidget.ForcePlaceMultipleMarkups
    placeWidget.placeMultipleMarkups = slicer.qSlicerMarkupsPlaceWidget.ForcePlaceSingleMarkup
    placeWidget.setDeleteAllControlPointsOptionVisible(False)

    # leftSideMandibleGuideBaseCurvePlaceWidget
    placeWidget = self.ui.leftSideMandibleGuideBaseCurvePlaceWidget
    placeWidget.setInteractionNode(slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton"))
    placeWidget.setCurrentNode(self.logic.getLeftSideMandibleGuideBaseCurve())
    placeWidget.buttonsVisible = False
    placeWidget.placeButton().show()
    placeWidget.deleteButton().show()
    #placeWidget.placeMultipleMarkups = slicer.qSlicerMarkupsPlaceWidget.ForcePlaceMultipleMarkups
    placeWidget.placeMultipleMarkups = slicer.qSlicerMarkupsPlaceWidget.ForcePlaceSingleMarkup
    placeWidget.setDeleteAllControlPointsOptionVisible(False)

    # rightSideMandibleGuideBaseCurvePlaceWidget
    placeWidget = self.ui.rightSideMandibleGuideBaseCurvePlaceWidget
    placeWidget.setInteractionNode(slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton"))
    placeWidget.setCurrentNode(self.logic.getRightSideMandibleGuideBaseCurve())
    placeWidget.buttonsVisible = False
    placeWidget.placeButton().show()
    placeWidget.deleteButton().show()
    #placeWidget.placeMultipleMarkups = slicer.qSlicerMarkupsPlaceWidget.ForcePlaceMultipleMarkups
    placeWidget.placeMultipleMarkups = slicer.qSlicerMarkupsPlaceWidget.ForcePlaceSingleMarkup
    placeWidget.setDeleteAllControlPointsOptionVisible(False)

    # booleanOperationsBackendComboBox
    installedBackends = combineModelsRobustLogic.getInstalledBackends()
    for i in range(self.ui.booleanOperationsBackendComboBox.count):
      if self.ui.booleanOperationsBackendComboBox.itemText(i) not in installedBackends:
        self.ui.booleanOperationsBackendComboBox.setItemData(
          i, "Not installed, the next installed backend is used instead", qt.Qt.ToolTipRole)

    # legsSegmentationAIModelComboBox
    for i in range(self.ui.legsSegmentationAIModelComboBox.count):
      legsSegmentationAIModel = self.ui.legsSegmentationAIModelComboBox.itemText(i)
      extensionName, moduleName = LEGS_SEGMENTATION_AI_MODEL_EXTENSION_AND_MODULE_NAMES[legsSegmentationAIModel]
      if not hasattr(slicer.modules, moduleName):
        self.ui.legsSegmentationAIModelComboBox.setItemData(
          i, f"Not installed, install the {extensionName} extension", qt.Qt.ToolTipRole)

    # device comboboxes of the AI models
    self.ui.dentalSegmentatorDeviceComboBox.addItems(AI_MODEL_DEVICES_DICT["DentalSegmentator"])
    self.ui.fennecSegDeviceComboBox.addItems(AI_MODEL_DEVICES_DICT["FennecSeg"])
    self.ui.MOOSEDeviceComboBox.addItems(AI_MODEL_DEVICES_DICT["MOOSE"])

    # Connections

    # These connections ensure that we update parameter node when scene is closed
    self.addObserver(slicer.mrmlScene, slicer.mrmlScene.StartCloseEvent, self.onSceneStartClose)
    self.addObserver(slicer.mrmlScene, slicer.mrmlScene.EndCloseEvent, self.onSceneEndClose)
    # Loading a scene into the current scene (e.g. a .mrb file) can bring a plan
    self.addObserver(slicer.mrmlScene, slicer.mrmlScene.StartImportEvent, self.onSceneStartImport)
    # negative priority so the displayable managers process the imported nodes before the pristine plan is removed
    self.addObserver(slicer.mrmlScene, slicer.mrmlScene.EndImportEvent, self.onSceneEndImport, priority=-10.0)

    slicer.mrmlScene.AddObserver(slicer.mrmlScene.NodeAboutToBeRemovedEvent, self.onNodeAboutToBeRemovedEvent) 
    slicer.mrmlScene.AddObserver(slicer.mrmlScene.NodeRemovedEvent, self.onNodeRemovedEvent)

    # These connections ensure that whenever user changes some settings on the GUI, that is saved in the MRML scene
    # (in the selected parameter node).
    self.ui.headCTSelector.connect("currentNodeChanged(vtkMRMLNode*)", self.updateParameterNodeFromGUI)
    self.ui.legsCTSelector.connect("currentNodeChanged(vtkMRMLNode*)", self.updateParameterNodeFromGUI)
    self.ui.mandibularSegmentSelector.connect("currentNodeChanged(vtkMRMLNode*)", self.updateParameterNodeFromGUI)
    self.ui.mandibularSegmentSelector.connect("currentSegmentChanged(QString)", self.updateParameterNodeFromGUI)
    self.ui.fibulaSegmentSelector.connect("currentNodeChanged(vtkMRMLNode*)", self.updateParameterNodeFromGUI)
    self.ui.fibulaSegmentSelector.connect("currentSegmentChanged(QString)", self.updateParameterNodeFromGUI)
    self.ui.vesselsSegmentSelector.connect("currentNodeChanged(vtkMRMLNode*)", self.updateParameterNodeFromGUI)
    self.ui.vesselsSegmentSelector.connect("currentSegmentChanged(QString)", self.updateParameterNodeFromGUI)
    self.ui.fibulaSurgicalGuideBaseSelector.connect("currentNodeChanged(vtkMRMLNode*)", self.updateParameterNodeFromGUI)
    self.ui.fibulaSurgicalGuideBaseSelector.connect("nodeAboutToBeRemoved(vtkMRMLNode*)", self.onFibulaSurgicalGuideBaseAboutToBeRemoved)
    self.ui.scalarVolumeSelector.connect("currentNodeChanged(vtkMRMLNode*)", self.updateParameterNodeFromGUI)
    self.ui.mandibleSurgicalGuideBaseSelector.connect("currentNodeChanged(vtkMRMLNode*)", self.updateParameterNodeFromGUI)
    self.ui.dentalImplantFiducialListSelector.connect("currentNodeChanged(vtkMRMLNode*)", self.updateParameterNodeFromGUI)
    #self.ui.dentalImplantCylinderSelector.connect("currentNodeChanged(vtkMRMLNode*)", self.updateParameterNodeFromGUI)
    self.ui.plateCurveSelector.connect("currentNodeChanged(vtkMRMLNode*)", self.updateParameterNodeFromGUI)

    self.ui.headCTCorticalBoneThresholdSlider.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.legsCTCorticalBoneThresholdSlider.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.legsSegmentationAIModelComboBox.textActivated.connect(self.updateParameterNodeFromGUI)
    self.ui.dentalSegmentatorDeviceComboBox.textActivated.connect(self.updateParameterNodeFromGUI)
    self.ui.fennecSegDeviceComboBox.textActivated.connect(self.updateParameterNodeFromGUI)
    self.ui.MOOSEDeviceComboBox.textActivated.connect(self.updateParameterNodeFromGUI)

    self.ui.initialSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.betweenSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.securityMarginOfFibulaPiecesSpinBox.valueChanged.connect(self.updateMiterBoxes)
    self.ui.miterBoxSlotWidthSpinBox.valueChanged.connect(self.updateMiterBoxes)
    self.ui.miterBoxSlotLengthSpinBox.valueChanged.connect(self.updateMiterBoxes)
    self.ui.miterBoxSlotHeightSpinBox.valueChanged.connect(self.updateMiterBoxes)
    self.ui.miterBoxSlotWallSpinBox.valueChanged.connect(self.updateMiterBoxes)
    self.ui.fibulaScrewHoleCylinderRadiusSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.clearanceFitPrintingToleranceSpinBox.valueChanged.connect(self.updateMiterBoxes)
    self.ui.biggerMiterBoxDistanceToFibulaSpinBox.valueChanged.connect(self.updateMiterBoxes)
    self.ui.fibulaTextLabelsDepthSpinBox.valueChanged.connect(self.updateMiterBoxes)
    self.ui.fibulaGuidebaseThicknessSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.fibulaGuidebaseMarginSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.fibulaGuidebaseAngleSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.sawBoxSlotWidthSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.sawBoxSlotLengthSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.sawBoxSlotHeightSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.sawBoxSlotWallSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.biggerSawBoxDistanceToMandibleSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.mandibleTextLabelsDepthSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.mandibleScrewHoleCylinderRadiusSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.mandibleBridgeRadiusSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.mandibleGuidebaseThicknessSpinBox.valueChanged.connect(self.updateMandibleGuideBases)
    self.ui.mandibleGuidebaseMarginSpinBox.valueChanged.connect(self.updateMandibleGuideBases)
    self.ui.mandibleGuideBasesDomainComboBox.currentTextChanged.connect(self.updateMandibleGuideBases)
    self.ui.dentalImplantCylinderRadiusSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.dentalImplantCylinderHeightSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.dentalImplantDrillGuideWallSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.plateCrossSectionalWidthSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.plateCrossSectionalLengthSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.plateCrossSectionalBevelRadiusPorcentageSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.plateTipsBevelRadiusSpinBox.valueChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.generateFibulaPlanesFibulaBonePiecesAndTransformThemToMandibleButton.checkBoxToggled.connect(self.updateParameterNodeFromGUI)
    self.ui.updateFibulaDentalImplantCylindersButton.checkBoxToggled.connect(self.updateParameterNodeFromGUI)
    self.ui.donorLegComboBox.currentTextChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.fibulaSegmentsMeasurementModeComboBox.currentTextChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.kindOfMandibleResectionComboBox.currentTextChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.mandibleSideToRemoveComboBox.currentTextChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.miterBoxesGuideTypeComboBox.currentTextChanged.connect(self.updateMiterBoxes)
    self.ui.miterBoxesBoxTypeComboBox.currentTextChanged.connect(self.updateMiterBoxes)
    self.ui.fibulaTextLabelsModeComboBox.currentTextChanged.connect(self.updateMiterBoxes)
    self.ui.sawBoxesGuideTypeComboBox.currentTextChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.mandibleTextLabelsModeComboBox.currentTextChanged.connect(self.updateParameterNodeFromGUI)
    self.ui.vspAnimationModeComboBox.currentTextChanged.connect(self.updateParameterNodeFromGUI)

    # Buttons
    self.ui.emailBugReportButton.connect('clicked(bool)',self.onEmailBugReportButton)
    self.ui.emailFeatureRequestButton.connect('clicked(bool)',self.onEmailFeatureRequestButton)
    self.ui.openDocumentationButton.connect('clicked(bool)',self.onOpenDocumentationButton)
    self.ui.loadTestCaseButton.connect('clicked(bool)', self.onLoadTestCaseButton)
    self.ui.installAISegmentationsButton.connect('clicked(bool)', self.onInstallAISegmentationsButton)
    self.ui.runHeadSegmentationButton.connect('clicked(bool)', self.onRunHeadSegmentationButton)
    self.ui.runLegsSegmentationButton.connect('clicked(bool)', self.onRunLegsSegmentationButton)
    self.ui.runHeadAndLegsSegmentationButton.connect('clicked(bool)', self.onRunHeadAndLegsSegmentationButton)
    self.ui.addCutPlaneButton.connect('clicked(bool)',self.onAddCutPlaneButton)
    self.ui.removeCutPlaneButton.connect('clicked(bool)',self.onRemoveCutPlaneButton)
    self.ui.makeModelsButton.connect('clicked(bool)',self.onMakeModelsButton)
    self.ui.generateFibulaGuidebaseButton.connect('clicked(bool)',self.onGenerateFibulaGuidebaseButton)
    self.ui.makeBooleanOperationsToFibulaSurgicalGuideBaseButton.connect('clicked(bool)', self.onMakeBooleanOperationsToFibulaSurgicalGuideBaseButton)
    self.ui.createSawBoxesFromFirstAndLastMandiblePlanesButton.connect('clicked(bool)', self.onCreateSawBoxesFromFirstAndLastMandiblePlanesButton)
    self.ui.makeBooleanOperationsToMandibleSurgicalGuideBaseButton.connect('clicked(bool)', self.onMakeBooleanOperationsToMandibleSurgicalGuideBaseButton)
    self.ui.generateFibulaPlanesFibulaBonePiecesAndTransformThemToMandibleButton.connect('clicked(bool)', self.onGenerateFibulaPlanesFibulaBonePiecesAndTransformThemToMandibleButton)
    self.ui.updateFibulaDentalImplantCylindersButton.connect('clicked(bool)', self.onUpdateFibulaDentalImplantCylindersButton)
    self.ui.create3DModelOfTheReconstructionButton.connect('clicked(bool)', self.onCreate3DModelOfTheReconstructionButton)
    self.ui.createDentalImplantCylindersFiducialListButton.connect('clicked(bool)', self.onCreateDentalImplantCylindersFiducialListButton)
    self.ui.createCylindersFromFiducialListAndNeomandiblePiecesButton.connect('clicked(bool)', self.onCreateCylindersFromFiducialListAndNeomandiblePiecesButton)
    self.ui.createPlateCurveButton.connect('clicked(bool)', self.onCreatePlateCurveButton)
    self.ui.createCustomPlateButton.connect('clicked(bool)', self.onCreateCustomPlateButton)
    self.ui.hardVSPUpdateButton.connect('clicked(bool)', self.onHardVSPUpdateButton)
    self.ui.interCondylarBeamIncreaseSizeButton.connect('clicked(bool)', self.onInterCondylarBeamIncreaseSizeButton)
    self.ui.interCondylarBeamDecreaseSizeButton.connect('clicked(bool)', self.onInterCondylarBeamDecreaseSizeButton)
    self.ui.interCondylarBeamVisibilityToolButton.connect('clicked(bool)', self.updateParameterNodeFromGUI)
    self.ui.lockVSPButton.connect('toggled(bool)', self.onLockVSPButton)
    self.ui.playVSPAnimationButton.connect('toggled(bool)', self.onPlayVSPAnimationButton)
    self.ui.exportVSPAnimationButton.connect('clicked(bool)', self.onExportVSPAnimationButton)
    self.ui.exportSurgicalGuidesAndNeomandibleAsSTLFilesButton.connect('clicked(bool)', self.onExportSurgicalGuidesAndNeomandibleAsSTLFilesButton)
    self.ui.savePlanButton.connect('clicked(bool)', self.onSavePlanButton)
    self.ui.loadPlanButton.connect('clicked(bool)', self.onLoadPlanButton)
    self.ui.neomandibleVisibilityButton.connect('toggled(bool)', self.onNeomandibleVisibilityButton)
    self.ui.fibulaNormalizationTransformButton.connect('toggled(bool)', self.onFibulaNormalizationTransformButton)
    self.ui.includeVesselsOnPlanCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.makeAllMandiblePlanesRotateTogetherCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.useMoreExactVersionOfPositioningAlgorithmCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.useNonDecimatedModelsForPreviewCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.mandiblePlanesPositioningForMaximumBoneContactCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.fixCutGoesThroughTheMandibleTwiceCheckBox.connect('stateChanged(int)', self.onFixCutGoesThroughTheMandibleTwiceCheckBox)
    self.ui.checkSecurityMarginOnMiterBoxCreationCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.fibulaSurgicalGuideElementsVisibleCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.fibulaSurgicalGuideVisibleCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.mandibleSurgicalGuideElementsVisibleCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.mandibleSurgicalGuideVisibleCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.AISegmentationsCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.dentalImplantsPlanningAndFibulaDrillGuidesCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.customTitaniumPlateDesingCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.makeAllDentalImplanCylindersParallelCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.showFibulaSegmentsLengthsCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.showOriginalMandibleCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.useMandibleGuideBasesFromCurvesCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.showMandiblePlanesToolButton.connect('clicked(bool)', self.updateParameterNodeFromGUI)
    self.ui.showMandiblePlanesInteractionHandlesToolButton.connect('clicked(bool)', self.updateParameterNodeFromGUI)
    self.ui.inCameraPlaneInteractionHandlesToolButton.connect('clicked(bool)', self.updateParameterNodeFromGUI)
    self.ui.orientation3DCubeCheckBox.connect('stateChanged(int)', self.updateParameterNodeFromGUI)
    self.ui.lightingModeComboBox.textActivated.connect(self.updateParameterNodeFromGUI)
    self.ui.lightingModeComboBox.textActivated.connect(self.onLightingModeComboBoxTextActivated)
    self.ui.lightingInterpolationMethodComboBox.textActivated.connect(self.updateParameterNodeFromGUI)
    self.ui.booleanOperationsBackendComboBox.textActivated.connect(self.updateParameterNodeFromGUI)
    self.ui.booleanOperationsBackendComboBox.textActivated.connect(self.onBooleanOperationsBackendComboBoxTextActivated)
    self.ui.restoreDefaultSettingsButton.connect('clicked(bool)', self.onRestoreDefaultSettingsButton)
    self.ui.overwriteDefaultSettingsButton.connect('clicked(bool)', self.onOverwriteDefaultSettingsButton)

    # Make sure parameter node is initialized (needed for module reload)
    self.initializeParameterNode()

  def onLoadTestCaseButton(self):
    """
    Load BoneReconstructionPlanner test data using SampleData module
    """
    self._parameterNode.SetParameter("currentlyProcessing", str(True))
    confirm_clean_and_load_test_data()
    self._parameterNode.SetParameter("currentlyProcessing", str(False))

  def onInstallAISegmentationsButton(self):
    """
    Install Head and Legs segmentation
    """
    self.logic.installAISegmentations()
    # enable the run buttons if everything was installed
    self.updateGUIFromParameterNode()

  def onLightingModeComboBoxTextActivated(self, lightingMode):
    """
    The lighting mode is applied through the Lights module, tell the user if it is missing
    """
    showMessageIfLightsModuleIsMissing()

  def onBooleanOperationsBackendComboBoxTextActivated(self, backend):
    """
    Offer to install the VESPA extension if its CGAL backend is selected but not installed
    """
    if backend != "CGAL" or "CGAL" in combineModelsRobustLogic.getInstalledBackends():
      return
    if slicer.util.confirmYesNoDisplay(
      "The CGAL backend is provided by the VESPA extension, which is not installed. "
      "Until it is installed, the next installed backend is used instead.\n\n"
      "Do you want to install the VESPA extension from the Extensions Manager now?",
      windowTitle="Install VESPA extension"):
      installVESPA()

  def onRunHeadSegmentationButton(self):
    """
    Run head segmentation
    """
    with slicer.util.tryWithErrorDisplay("Head segmentation failed.", waitCursor=True):
      self.logic.runHeadSegmentation()

  def onRunLegsSegmentationButton(self):
    """
    Run legs segmentation
    """
    with slicer.util.tryWithErrorDisplay("Legs segmentation failed.", waitCursor=True):
      self.logic.runLegsSegmentation()

  def onRunHeadAndLegsSegmentationButton(self):
    """
    Run head and legs segmentations. If the head segmentation fails the legs are segmented anyway,
    the errors are shown together at the end so the user does not have to close a box between them
    """
    with slicer.util.tryWithErrorDisplay(waitCursor=True):
      errorMessagesList = []
      for segmentationName, runSegmentation in [
        ["Head", self.logic.runHeadSegmentation],
        ["Legs", self.logic.runLegsSegmentation]
      ]:
        try:
          runSegmentation()
        except Exception as e:
          logging.error(traceback.format_exc())
          errorMessagesList.append(f"{segmentationName} segmentation failed.\n\n{e}")
      if len(errorMessagesList) > 0:
        raise RuntimeError("\n\n".join(errorMessagesList))

  def updateMiterBoxes(self, caller=None, event=None):
    """
    Update miterBoxes parameters and start update timer countdown
    """
    # do not react to widget changes that come from updateGUIFromParameterNode
    if self._updatingGUIFromParameterNode:
      return
    self.updateParameterNodeFromGUI(caller=None, event=None)
    self.logic.createMiterBoxesFromFibulaPlanes()

  def updateMandibleGuideBases(self, caller=None, event=None):
    """
    Update mandible guide bases parameters and start update timer countdown
    """
    # do not react to widget changes that come from updateGUIFromParameterNode
    if self._updatingGUIFromParameterNode:
      return
    self.updateParameterNodeFromGUI(caller=None, event=None)
    self.logic.updateMandibleGuideBasesTimer.start()
  
  def cleanup(self):
    """
    Called when the application closes and the module widget is destroyed.
    """
    if self.vspAnimation:
      self.vspAnimation.stop(restore=True)
    self.removeObservers()

  @vtk.calldata_type(vtk.VTK_OBJECT)
  def onNodeAboutToBeRemovedEvent(self, caller, event, callData):
    """
    Processing to do before a node is removed from the scene
    """
    if callData.GetClassName() == 'vtkMRMLMarkupsPlaneNode':
      if callData.GetAttribute("isMandibularPlane") == 'True':
        # a plane whose placement was cancelled has no observer yet and is not part of the plan
        observerIndex = None
        for i in range(len(self.logic.mandiblePlaneObserversAndNodeIDList)):
          if self.logic.mandiblePlaneObserversAndNodeIDList[i][1] == callData.GetID():
            observerIndex = i
        if observerIndex is not None:
          callData.RemoveObserver(self.logic.mandiblePlaneObserversAndNodeIDList.pop(observerIndex)[0])
        if callData.GetIsPlaneValid():
          self.logic.onPlaneModifiedSetTimer(None,None)
      if callData.GetAttribute("isSawBoxPlane") == 'True':
        observerIndex = None
        for i in range(len(self.logic.sawBoxPlaneObserversPlaneNodeIDAndTransformIDList)):
          if self.logic.sawBoxPlaneObserversPlaneNodeIDAndTransformIDList[i][1] == callData.GetID():
            observerIndex = i
        if observerIndex is not None:
          callData.RemoveObserver(self.logic.sawBoxPlaneObserversPlaneNodeIDAndTransformIDList.pop(observerIndex)[0])
      if callData.GetAttribute("isDentalImplantPlane") == 'True':
        observerIndex = None
        for i in range(len(self.logic.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList)):
          if self.logic.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList[i][1] == callData.GetID():
            observerIndex = i
        if observerIndex is not None:
          callData.RemoveObserver(self.logic.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList.pop(observerIndex)[0])
    
    if callData.GetClassName() == 'vtkMRMLMarkupsLineNode':
      if callData.GetAttribute("isFibulaLine") == 'True':
        callData.RemoveObserver(self.logic.fibulaLineControlPointDefinedObserver)
        callData.RemoveObserver(self.logic.fibulaLineControlPointEndInteractionObserver)
        callData.RemoveObserver(self.logic.fibulaLineControlPointRemovedObserver)
        self.logic.fibulaLineControlPointDefinedObserver = 0
        self.logic.fibulaLineControlPointEndInteractionObserver = 0
        self.logic.fibulaLineControlPointRemovedObserver = 0
        for observer in self.logic.fibulaLineInstructionsEventsObserversList:
          callData.RemoveObserver(observer)
        self.logic.fibulaLineInstructionsEventsObserversList = []
      if callData.GetAttribute("isInterCondylarBeamLine") == 'True':
        callData.RemoveObserver(self.logic.interCondylarBeamLineControlPointDefinedObserver)
        callData.RemoveObserver(self.logic.interCondylarBeamLineControlPointEndInteractionObserver)
        callData.RemoveObserver(self.logic.interCondylarBeamLineControlPointRemovedObserver)
        self.logic.interCondylarBeamLineControlPointDefinedObserver = 0
        self.logic.interCondylarBeamLineControlPointEndInteractionObserver = 0
        self.logic.interCondylarBeamLineControlPointRemovedObserver = 0
      if callData.GetAttribute("isMiterBoxDirectionLine") == 'True':
        callData.RemoveObserver(self.logic.miterBoxDirectionLineControlPointDefinedObserver)
        callData.RemoveObserver(self.logic.miterBoxDirectionLineControlPointEndInteractionObserver)
        callData.RemoveObserver(self.logic.miterBoxDirectionLineControlPointRemovedObserver)
        self.logic.miterBoxDirectionLineControlPointDefinedObserver = 0
        self.logic.miterBoxDirectionLineControlPointEndInteractionObserver = 0
        self.logic.miterBoxDirectionLineControlPointRemovedObserver = 0
    
    if callData.GetClassName() == 'vtkMRMLMarkupsFiducialNode':
      if callData.GetAttribute("isFibulaFiducials") == 'True':
        callData.RemoveObserver(self.logic.fibulaFiducialListControlPointDefinedObserver)
        callData.RemoveObserver(self.logic.fibulaFiducialListControlPointEndInteractionObserver)
        callData.RemoveObserver(self.logic.fibulaFiducialListControlPointRemovedObserver)
        self.logic.fibulaFiducialListControlPointDefinedObserver = 0
        self.logic.fibulaFiducialListControlPointEndInteractionObserver = 0
        self.logic.fibulaFiducialListControlPointRemovedObserver = 0
      if callData.GetAttribute("isMandibleFiducials") == 'True':
        callData.RemoveObserver(self.logic.mandibleFiducialListControlPointDefinedObserver)
        callData.RemoveObserver(self.logic.mandibleFiducialListControlPointEndInteractionObserver)
        callData.RemoveObserver(self.logic.mandibleFiducialListControlPointRemovedObserver)
        self.logic.mandibleFiducialListControlPointDefinedObserver = 0
        self.logic.mandibleFiducialListControlPointEndInteractionObserver = 0
        self.logic.mandibleFiducialListControlPointRemovedObserver = 0

    if callData.GetClassName() == 'vtkMRMLMarkupsCurveNode':
      if callData.GetAttribute("isMandibleCurve") == 'True':
        for observer in self.logic.mandibularCurveInstructionsEventsObserversList:
          callData.RemoveObserver(observer)
        self.logic.mandibularCurveInstructionsEventsObserversList = []
      if callData.GetAttribute("isMandibleBridgeCurve") == 'True':
        callData.RemoveObserver(self.logic.mandibleBridgeCurveControlPointDefinedObserver)
        callData.RemoveObserver(self.logic.mandibleBridgeCurveControlPointEndInteractionObserver)
        callData.RemoveObserver(self.logic.mandibleBridgeCurveControlPointRemovedObserver)
        self.logic.mandibleBridgeCurveControlPointDefinedObserver = 0
        self.logic.mandibleBridgeCurveControlPointEndInteractionObserver = 0
        self.logic.mandibleBridgeCurveControlPointRemovedObserver = 0
    
    if callData.GetClassName() == 'vtkMRMLMarkupsClosedCurveNode':
      if callData.GetAttribute("isLeftSideMandibleGuideBaseCurve") == 'True':
        callData.RemoveObserver(self.logic.leftSideMandibleGuideBaseCurveControlPointDefinedObserver)
        callData.RemoveObserver(self.logic.leftSideMandibleGuideBaseCurveControlPointEndInteractionObserver)
        callData.RemoveObserver(self.logic.leftSideMandibleGuideBaseCurveControlPointRemovedObserver)
        self.logic.leftSideMandibleGuideBaseCurveControlPointDefinedObserver = 0
        self.logic.leftSideMandibleGuideBaseCurveControlPointEndInteractionObserver = 0
        self.logic.leftSideMandibleGuideBaseCurveControlPointRemovedObserver = 0
      if callData.GetAttribute("isRightSideMandibleGuideBaseCurve") == 'True':
        callData.RemoveObserver(self.logic.rightSideMandibleGuideBaseCurveControlPointDefinedObserver)
        callData.RemoveObserver(self.logic.rightSideMandibleGuideBaseCurveControlPointEndInteractionObserver)
        callData.RemoveObserver(self.logic.rightSideMandibleGuideBaseCurveControlPointRemovedObserver)
        self.logic.rightSideMandibleGuideBaseCurveControlPointDefinedObserver = 0
        self.logic.rightSideMandibleGuideBaseCurveControlPointEndInteractionObserver = 0
        self.logic.rightSideMandibleGuideBaseCurveControlPointRemovedObserver = 0

  @vtk.calldata_type(vtk.VTK_OBJECT)
  def onNodeRemovedEvent(self, caller, event, callData):
    """
    Processing to do after a node is removed from the scene
    """
    # the pristine plan removed after a scene import must not modify the imported plan
    if self._parameterNode is None or self.sceneImportInProgress:
      return

    if callData.GetClassName() == 'vtkMRMLMarkupsCurveNode' and callData.GetAttribute("isMandibleCurve") == 'True':
      #print(callData.GetName())
      placeWidget = self.ui.mandibleCurvePlaceWidget
      placeWidget.setCurrentNode(self.logic.getMandibularCurve())
    if callData.GetClassName() == 'vtkMRMLMarkupsLineNode' and callData.GetAttribute("isFibulaLine") == 'True':
      #print(callData.GetName())
      placeWidget = self.ui.fibulaLinePlaceWidget
      placeWidget.setCurrentNode(self.logic.getFibulaLine())
    if callData.GetClassName() == 'vtkMRMLMarkupsLineNode' and callData.GetAttribute("isInterCondylarBeamLine") == 'True':
      #print(callData.GetName())
      placeWidget = self.ui.interCondylarBeamLinePlaceWidget
      placeWidget.setCurrentNode(self.logic.getInterCondylarBeamLine())
    if callData.GetClassName() == 'vtkMRMLMarkupsLineNode' and callData.GetAttribute("isMiterBoxDirectionLine") == 'True':
      #print(callData.GetName())
      placeWidget = self.ui.miterBoxDirectionLinePlaceWidget
      placeWidget.setCurrentNode(self.logic.getMiterBoxDirectionLine())
    if callData.GetClassName() == 'vtkMRMLMarkupsFiducialNode' and callData.GetAttribute("isFibulaFiducials") == 'True':
      #print(callData.GetName())
      placeWidget = self.ui.fibulaFiducialsPlaceWidget
      placeWidget.setCurrentNode(self.logic.getFibulaFiducials())
    if callData.GetClassName() == 'vtkMRMLMarkupsFiducialNode' and callData.GetAttribute("isMandibleFiducials") == 'True':
      #print(callData.GetName())
      placeWidget = self.ui.mandibleFiducialsPlaceWidget
      placeWidget.setCurrentNode(self.logic.getMandibleFiducials())
    if callData.GetClassName() == 'vtkMRMLMarkupsCurveNode' and callData.GetAttribute("isMandibleBridgeCurve") == 'True':
      #print(callData.GetName())
      placeWidget = self.ui.mandibleBridgeCurvePlaceWidget
      placeWidget.setCurrentNode(self.logic.getMandibleBridgeCurve())
    if callData.GetClassName() == 'vtkMRMLMarkupsClosedCurveNode' and callData.GetAttribute("isLeftSideMandibleGuideBaseCurve") == 'True':
      #print(callData.GetName())
      # The curve node was deleted as a whole, so drop its guide base model and refresh the combined model
      leftSideMandibleGuideBaseModel = self._parameterNode.GetNodeReference("leftSideMandibleGuideBaseModel")
      if leftSideMandibleGuideBaseModel is not None:
        self._parameterNode.SetNodeReferenceID("leftSideMandibleGuideBaseModel", "")
        slicer.mrmlScene.RemoveNode(leftSideMandibleGuideBaseModel)
        self.logic.updateBothMandibleGuideBaseModels()
      placeWidget = self.ui.leftSideMandibleGuideBaseCurvePlaceWidget
      placeWidget.setCurrentNode(self.logic.getLeftSideMandibleGuideBaseCurve())
    if callData.GetClassName() == 'vtkMRMLMarkupsClosedCurveNode' and callData.GetAttribute("isRightSideMandibleGuideBaseCurve") == 'True':
      #print(callData.GetName())
      # The curve node was deleted as a whole, so drop its guide base model and refresh the combined model
      rightSideMandibleGuideBaseModel = self._parameterNode.GetNodeReference("rightSideMandibleGuideBaseModel")
      if rightSideMandibleGuideBaseModel is not None:
        self._parameterNode.SetNodeReferenceID("rightSideMandibleGuideBaseModel", "")
        slicer.mrmlScene.RemoveNode(rightSideMandibleGuideBaseModel)
        self.logic.updateBothMandibleGuideBaseModels()
      placeWidget = self.ui.rightSideMandibleGuideBaseCurvePlaceWidget
      placeWidget.setCurrentNode(self.logic.getRightSideMandibleGuideBaseCurve())
    if callData.GetClassName() == 'vtkMRMLLinearTransformNode' and callData.GetAttribute("isFibulaNormalizationTransform") == 'True':
      #print(callData.GetName())
      # The fibula nodes lost their transform, so recreate it keeping the normalization state of the button
      # (it can only be applied if the fibula line still has its two points)
      fibulaLine = self._parameterNode.GetNodeReference("fibulaLine")
      fibulaNormalizationTransformChecked = (
        (self._parameterNode.GetParameter("fibulaNormalizationTransform") == "True") and
        (fibulaLine is not None) and
        (fibulaLine.GetNumberOfControlPoints() == 2)
      )
      self.logic.updateNormalizationFibulaLineTransform(fibulaNormalizationTransformChecked)

  def enter(self):
    """
    Called each time the user opens this module.
    """
    # Make sure parameter node exists and observed
    self.initializeParameterNode()

    # Backward compatibility: older scenes used "Plane Cuts" for what is now "Bone Plane Cuts"
    renameFolderByName("Plane Cuts", "Bone Plane Cuts")

    mandibularPlanesList = createListFromFolderName("Mandibular planes")
    sawBoxesPlanesList = createListFromFolderName("sawBoxes Planes")
    dentalImplantsPlanesList = createListFromFolderName("dentalImplants Planes")

    #self.setMandiblePlanesInteractionHandlesVisibility(visibility=True)
    if self._parameterNode.GetParameter("lockVSP") == "False":
      self._parameterNode.SetParameter("showMandiblePlanesInteractionHandles","True")
    self.logic.setMarkupsListLocked(mandibularPlanesList,locked=False)
    self.logic.addMandiblePlaneObservers()

    # make it not visible to not clutter the mandible 3D view
    self.logic.setMarkupsListLocked(sawBoxesPlanesList,locked=False)
    self.logic.addSawBoxPlaneObservers()

    self.logic.setInteractiveHandlesVisibilityOfMarkups(
      dentalImplantsPlanesList,
      visibility=True
    )
    self.logic.setMarkupsListLocked(dentalImplantsPlanesList,locked=False)
    self.logic.addDentalImplantsPlaneObservers()

    self.setMarkupControlPointsVisibility(self.logic.getMandibularCurve(), visibility=True)
    self.setMarkupControlPointsVisibility(self.logic.getInterCondylarBeamLine(), visibility=True)
    self.setMarkupControlPointsVisibility(self.logic.getFibulaLine(), visibility=True)
    self.setMarkupControlPointsVisibility(self.logic.getFibulaFiducials(), visibility=True)
    self.setMarkupControlPointsVisibility(self.logic.getMandibleFiducials(), visibility=True)
    self.setMarkupControlPointsVisibility(self.logic.getMandibleBridgeCurve(), visibility=True)
    self.setMarkupControlPointsVisibility(self.logic.getLeftSideMandibleGuideBaseCurve(), visibility=True)
    self.setMarkupControlPointsVisibility(self.logic.getRightSideMandibleGuideBaseCurve(), visibility=True)

    markupsList = [
      self.logic.getMandibularCurve(),
      self.logic.getInterCondylarBeamLine(),
      self.logic.getFibulaLine(),
      self.logic.getFibulaFiducials(),
      self.logic.getMandibleFiducials(),
      self.logic.getMandibleBridgeCurve(),
      self.logic.getLeftSideMandibleGuideBaseCurve(),
      self.logic.getRightSideMandibleGuideBaseCurve()
    ]
    self.logic.setMarkupsListLocked(markupsList,locked=False)
    
    if self.logic.interCondylarBeamLineControlPointDefinedObserver == 0:
      observerTag = self.logic.getInterCondylarBeamLine().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent,
        self.logic.onInterCondylarLinePointUpdated
      )
      self.logic.interCondylarBeamLineControlPointDefinedObserver = observerTag
    
    if self.logic.interCondylarBeamLineControlPointEndInteractionObserver == 0:
      observerTag = self.logic.getInterCondylarBeamLine().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent,
        self.logic.onInterCondylarLinePointUpdated
      )
      self.logic.interCondylarBeamLineControlPointEndInteractionObserver = observerTag  
    
    if self.logic.interCondylarBeamLineControlPointRemovedObserver == 0:
      observerTag = self.logic.getInterCondylarBeamLine().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent,
        self.logic.onInterCondylarLinePointUpdated
      )
      self.logic.interCondylarBeamLineControlPointRemovedObserver = observerTag  

    if self.logic.fibulaLineControlPointDefinedObserver == 0:
      observerTag = self.logic.getFibulaLine().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent,
        self.logic.onFibulaLinePointUpdated
      )
      self.logic.fibulaLineControlPointDefinedObserver = observerTag
    
    if self.logic.fibulaLineControlPointEndInteractionObserver == 0:
      observerTag = self.logic.getFibulaLine().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent,
        self.logic.onFibulaLinePointUpdated
      )
      self.logic.fibulaLineControlPointEndInteractionObserver = observerTag
    
    if self.logic.fibulaLineControlPointRemovedObserver == 0:
      observerTag = self.logic.getFibulaLine().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent,
        self.logic.onFibulaLinePointUpdated
      )
      self.logic.fibulaLineControlPointRemovedObserver = observerTag

    if self.logic.fibulaFiducialListControlPointDefinedObserver == 0:
      observerTag = self.logic.getFibulaFiducials().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent,
        self.logic.onFibulaFiducialsPointModified
      )
      self.logic.fibulaFiducialListControlPointDefinedObserver = observerTag
    
    if self.logic.fibulaFiducialListControlPointEndInteractionObserver == 0:
      observerTag = self.logic.getFibulaFiducials().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent,
        self.logic.onFibulaFiducialsPointModified
      )
      self.logic.fibulaFiducialListControlPointEndInteractionObserver = observerTag  
    
    if self.logic.fibulaFiducialListControlPointRemovedObserver == 0:
      observerTag = self.logic.getFibulaFiducials().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent,
        self.logic.onFibulaFiducialsPointModified
      )
      self.logic.fibulaFiducialListControlPointRemovedObserver = observerTag  

    if self.logic.mandibleFiducialListControlPointDefinedObserver == 0:
      observerTag = self.logic.getMandibleFiducials().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent,
        self.logic.onMandibleFiducialsPointModified
      )
      self.logic.mandibleFiducialListControlPointDefinedObserver = observerTag
    
    if self.logic.mandibleFiducialListControlPointEndInteractionObserver == 0:
      observerTag = self.logic.getMandibleFiducials().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent,
        self.logic.onMandibleFiducialsPointModified
      )
      self.logic.mandibleFiducialListControlPointEndInteractionObserver = observerTag  
    
    if self.logic.mandibleFiducialListControlPointRemovedObserver == 0:
      observerTag = self.logic.getMandibleFiducials().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent,
        self.logic.onMandibleFiducialsPointModified
      )
      self.logic.mandibleFiducialListControlPointRemovedObserver = observerTag  

    if self.logic.mandibleBridgeCurveControlPointDefinedObserver == 0:
      observerTag = self.logic.getMandibleBridgeCurve().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent,
        self.logic.onMandibleBridgeCurvePointUpdated
      )
      self.logic.mandibleBridgeCurveControlPointDefinedObserver = observerTag

    if self.logic.mandibleBridgeCurveControlPointEndInteractionObserver == 0:
      observerTag = self.logic.getMandibleBridgeCurve().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent,
        self.logic.onMandibleBridgeCurvePointUpdated
      )
      self.logic.mandibleBridgeCurveControlPointEndInteractionObserver = observerTag

    if self.logic.mandibleBridgeCurveControlPointRemovedObserver == 0:
      observerTag = self.logic.getMandibleBridgeCurve().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent,
        self.logic.onMandibleBridgeCurvePointUpdated
      )
      self.logic.mandibleBridgeCurveControlPointRemovedObserver = observerTag

    if self.logic.miterBoxDirectionLineControlPointDefinedObserver == 0:
      observerTag = self.logic.getMiterBoxDirectionLine().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent,
        self.logic.onMiterBoxDirectionLinePointUpdated
      )
      self.logic.miterBoxDirectionLineControlPointDefinedObserver = observerTag

    if self.logic.miterBoxDirectionLineControlPointEndInteractionObserver == 0:
      observerTag = self.logic.getMiterBoxDirectionLine().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent,
        self.logic.onMiterBoxDirectionLinePointUpdated
      )
      self.logic.miterBoxDirectionLineControlPointEndInteractionObserver = observerTag

    if self.logic.miterBoxDirectionLineControlPointRemovedObserver == 0:
      observerTag = self.logic.getMiterBoxDirectionLine().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent,
        self.logic.onMiterBoxDirectionLinePointUpdated
      )
      self.logic.miterBoxDirectionLineControlPointRemovedObserver = observerTag

    if self.logic.leftSideMandibleGuideBaseCurveControlPointDefinedObserver == 0:
      observerTag = self.logic.getLeftSideMandibleGuideBaseCurve().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent,
        self.logic.onLeftSideMandibleGuideBaseCurvePointUpdated
      )
      self.logic.leftSideMandibleGuideBaseCurveControlPointDefinedObserver = observerTag

    if self.logic.leftSideMandibleGuideBaseCurveControlPointEndInteractionObserver == 0:
      observerTag = self.logic.getLeftSideMandibleGuideBaseCurve().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent,
        self.logic.onLeftSideMandibleGuideBaseCurvePointUpdated
      )
      self.logic.leftSideMandibleGuideBaseCurveControlPointEndInteractionObserver = observerTag

    if self.logic.leftSideMandibleGuideBaseCurveControlPointRemovedObserver == 0:
      observerTag = self.logic.getLeftSideMandibleGuideBaseCurve().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent,
        self.logic.onLeftSideMandibleGuideBaseCurvePointUpdated
      )
      self.logic.leftSideMandibleGuideBaseCurveControlPointRemovedObserver = observerTag

    if self.logic.rightSideMandibleGuideBaseCurveControlPointDefinedObserver == 0:
      observerTag = self.logic.getRightSideMandibleGuideBaseCurve().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent,
        self.logic.onRightSideMandibleGuideBaseCurvePointUpdated
      )
      self.logic.rightSideMandibleGuideBaseCurveControlPointDefinedObserver = observerTag

    if self.logic.rightSideMandibleGuideBaseCurveControlPointEndInteractionObserver == 0:
      observerTag = self.logic.getRightSideMandibleGuideBaseCurve().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent,
        self.logic.onRightSideMandibleGuideBaseCurvePointUpdated
      )
      self.logic.rightSideMandibleGuideBaseCurveControlPointEndInteractionObserver = observerTag

    if self.logic.rightSideMandibleGuideBaseCurveControlPointRemovedObserver == 0:
      observerTag = self.logic.getRightSideMandibleGuideBaseCurve().AddObserver(
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent,
        self.logic.onRightSideMandibleGuideBaseCurvePointUpdated
      )
      self.logic.rightSideMandibleGuideBaseCurveControlPointRemovedObserver = observerTag
    
    if (self.ui.scalarVolumeSelector.nodeCount() != 0) and (self.ui.scalarVolumeSelector.currentNode() == None):
      self.ui.scalarVolumeSelector.setCurrentNodeIndex(0)#0 == first scalarVolume

    # the markups were unlocked above, lock (and hide) again the ones that can't be modified at the moment
    # (e.g. the planning objects of a locked plan or the elements of a visible surgical guide)
    self.updateLockedStateAndVisibilityOfMarkupsFromParameterNode()

    # the lighting mode needs the Lights module of the Sandbox extension
    showMessageIfLightsModuleIsMissing()

  def exit(self):
    """
    Called each time the user opens a different module.
    """
    if self.vspAnimation:
      self.vspAnimation.stop(restore=True)

    # Do not react to parameter node changes (GUI wlil be updated when the user enters into the module)
    self.removeObserver(self._parameterNode, vtk.vtkCommand.ModifiedEvent, self.updateGUIFromParameterNode)

    mandibularPlanesList = createListFromFolderName("Mandibular planes")
    sawBoxesPlanesList = createListFromFolderName("sawBoxes Planes")
    dentalImplantsPlanesList = createListFromFolderName("dentalImplants Planes")

    #self.logic.setInteractiveHandlesVisibilityOfMarkups(
    #  mandibularPlanesList,
    #  visibility=False
    #)
    if self._parameterNode.GetParameter("lockVSP") == "False":
      self._parameterNode.SetParameter("showMandiblePlanesInteractionHandles","False")
      self.updateGUIFromParameterNode() # needed because parameterNode observer was removed
    self.logic.setMarkupsListLocked(mandibularPlanesList,locked=True)
    self.logic.removeMandiblePlaneObservers()

    #self.logic.setInteractiveHandlesVisibilityOfMarkups(
    #  sawBoxesPlanesList,
    #  visibility=False
    #)

    self.updateGUIFromParameterNode() # needed because parameterNode observer was removed
    self.logic.setMarkupsListLocked(sawBoxesPlanesList,locked=True)
    self.logic.removeSawBoxPlaneObservers()

    self.logic.setInteractiveHandlesVisibilityOfMarkups(
      dentalImplantsPlanesList,
      visibility=False
    )
    self.logic.setMarkupsListLocked(dentalImplantsPlanesList,locked=True)
    self.logic.removeDentalImplantsPlaneObservers()

    self.setMarkupControlPointsVisibility(self.logic.getMandibularCurve(), visibility=False)
    self.setMarkupControlPointsVisibility(self.logic.getInterCondylarBeamLine(), visibility=False)
    self.setMarkupControlPointsVisibility(self.logic.getFibulaLine(), visibility=False)
    self.setMarkupControlPointsVisibility(self.logic.getFibulaFiducials(), visibility=False)
    self.setMarkupControlPointsVisibility(self.logic.getMandibleFiducials(), visibility=False)
    self.setMarkupControlPointsVisibility(self.logic.getMandibleBridgeCurve(), visibility=False)
    self.setMarkupControlPointsVisibility(self.logic.getRightSideMandibleGuideBaseCurve(), visibility=False)
    self.setMarkupControlPointsVisibility(self.logic.getRightSideMandibleGuideBaseCurve(), visibility=False)

    markupsList = [
      self.logic.getMandibularCurve(),
      self.logic.getInterCondylarBeamLine(),
      self.logic.getFibulaLine(),
      self.logic.getFibulaFiducials(),
      self.logic.getMandibleFiducials(),
      self.logic.getMandibleBridgeCurve(),
      self.logic.getLeftSideMandibleGuideBaseCurve(),
      self.logic.getRightSideMandibleGuideBaseCurve()
    ]
    self.logic.setMarkupsListLocked(markupsList,locked=True)

    self.logic.getInterCondylarBeamLine().RemoveObserver(self.logic.interCondylarBeamLineControlPointDefinedObserver)
    self.logic.interCondylarBeamLineControlPointDefinedObserver = 0

    self.logic.getInterCondylarBeamLine().RemoveObserver(self.logic.interCondylarBeamLineControlPointEndInteractionObserver)
    self.logic.interCondylarBeamLineControlPointEndInteractionObserver = 0

    self.logic.getInterCondylarBeamLine().RemoveObserver(self.logic.interCondylarBeamLineControlPointRemovedObserver)
    self.logic.interCondylarBeamLineControlPointRemovedObserver = 0

    self.logic.getFibulaFiducials().RemoveObserver(self.logic.fibulaFiducialListControlPointDefinedObserver)
    self.logic.fibulaFiducialListControlPointDefinedObserver = 0

    self.logic.getFibulaFiducials().RemoveObserver(self.logic.fibulaFiducialListControlPointEndInteractionObserver)
    self.logic.fibulaFiducialListControlPointEndInteractionObserver = 0

    self.logic.getFibulaFiducials().RemoveObserver(self.logic.fibulaFiducialListControlPointRemovedObserver)
    self.logic.fibulaFiducialListControlPointRemovedObserver = 0

    self.logic.getMandibleFiducials().RemoveObserver(self.logic.mandibleFiducialListControlPointDefinedObserver)
    self.logic.mandibleFiducialListControlPointDefinedObserver = 0

    self.logic.getMandibleFiducials().RemoveObserver(self.logic.mandibleFiducialListControlPointEndInteractionObserver)
    self.logic.mandibleFiducialListControlPointEndInteractionObserver = 0

    self.logic.getMandibleFiducials().RemoveObserver(self.logic.mandibleFiducialListControlPointRemovedObserver)
    self.logic.mandibleFiducialListControlPointRemovedObserver = 0

    self.logic.getFibulaLine().RemoveObserver(self.logic.fibulaLineControlPointDefinedObserver)
    self.logic.fibulaLineControlPointDefinedObserver = 0

    self.logic.getFibulaLine().RemoveObserver(self.logic.fibulaLineControlPointEndInteractionObserver)
    self.logic.fibulaLineControlPointEndInteractionObserver = 0

    self.logic.getFibulaLine().RemoveObserver(self.logic.fibulaLineControlPointRemovedObserver)
    self.logic.fibulaLineControlPointRemovedObserver = 0

    self.logic.getMandibleBridgeCurve().RemoveObserver(self.logic.mandibleBridgeCurveControlPointDefinedObserver)
    self.logic.mandibleBridgeCurveControlPointDefinedObserver = 0

    self.logic.getMandibleBridgeCurve().RemoveObserver(self.logic.mandibleBridgeCurveControlPointEndInteractionObserver)
    self.logic.mandibleBridgeCurveControlPointEndInteractionObserver = 0

    self.logic.getMandibleBridgeCurve().RemoveObserver(self.logic.mandibleBridgeCurveControlPointRemovedObserver)
    self.logic.mandibleBridgeCurveControlPointRemovedObserver = 0

    self.logic.getMiterBoxDirectionLine().RemoveObserver(self.logic.miterBoxDirectionLineControlPointDefinedObserver)
    self.logic.miterBoxDirectionLineControlPointDefinedObserver = 0

    self.logic.getMiterBoxDirectionLine().RemoveObserver(self.logic.miterBoxDirectionLineControlPointEndInteractionObserver)
    self.logic.miterBoxDirectionLineControlPointEndInteractionObserver = 0

    self.logic.getMiterBoxDirectionLine().RemoveObserver(self.logic.miterBoxDirectionLineControlPointRemovedObserver)
    self.logic.miterBoxDirectionLineControlPointRemovedObserver = 0

    self.logic.getLeftSideMandibleGuideBaseCurve().RemoveObserver(self.logic.leftSideMandibleGuideBaseCurveControlPointDefinedObserver)
    self.logic.leftSideMandibleGuideBaseCurveControlPointDefinedObserver = 0

    self.logic.getLeftSideMandibleGuideBaseCurve().RemoveObserver(self.logic.leftSideMandibleGuideBaseCurveControlPointEndInteractionObserver)
    self.logic.leftSideMandibleGuideBaseCurveControlPointEndInteractionObserver = 0

    self.logic.getLeftSideMandibleGuideBaseCurve().RemoveObserver(self.logic.leftSideMandibleGuideBaseCurveControlPointRemovedObserver)
    self.logic.leftSideMandibleGuideBaseCurveControlPointRemovedObserver = 0

    self.logic.getRightSideMandibleGuideBaseCurve().RemoveObserver(self.logic.rightSideMandibleGuideBaseCurveControlPointDefinedObserver)
    self.logic.rightSideMandibleGuideBaseCurveControlPointDefinedObserver = 0

    self.logic.getRightSideMandibleGuideBaseCurve().RemoveObserver(self.logic.rightSideMandibleGuideBaseCurveControlPointEndInteractionObserver)
    self.logic.rightSideMandibleGuideBaseCurveControlPointEndInteractionObserver = 0

    self.logic.getRightSideMandibleGuideBaseCurve().RemoveObserver(self.logic.rightSideMandibleGuideBaseCurveControlPointRemovedObserver)
    self.logic.rightSideMandibleGuideBaseCurveControlPointRemovedObserver = 0

  def onSceneStartClose(self, caller, event):
    """
    Called just before the scene is closed.
    """
    if self.vspAnimation:
      self.vspAnimation.stop(restore=True)
    # Parameter node will be reset, do not use it anymore
    self.setParameterNode(None)

  def onSceneEndClose(self, caller, event):
    """
    Called just after the scene is closed.
    """
    # the next saved plan must not suggest overwriting (a version of) the closed one
    self.planFilePathOfLastSaveOrLoad = ""
    # If this module is shown while the scene is closed then recreate a new parameter node immediately
    if self.parent.isEntered:
      self.initializeParameterNode()

  def onSceneStartImport(self, caller, event):
    """
    Called just before a scene is imported into the current scene (e.g. a .mrb file is loaded).
    """
    # The parameter node of the imported scene is copied into the current one during the import,
    # so the GUI must not be synchronized with the parameter node until onSceneEndImport
    self.sceneImportInProgress = True
    # the empty markups created when the module is opened are replaced by the ones of the imported plan
    BRPFolderID = slicer.mrmlScene.GetSubjectHierarchyNode().GetItemByName("BoneReconstructionPlanner")
    if BRPFolderID and self.logic.isFolderOfPristinePlan(BRPFolderID):
      self.pristinePlanFolderIDBeforeSceneImport = BRPFolderID

  def onSceneEndImport(self, caller, event):
    """
    Called just after a scene was imported into the current scene.
    """
    try:
      # plans saved with an older BRP version lack the parameters added since then
      if self._parameterNode is not None:
        self.logic.setDefaultParameters(self._parameterNode)
      self.logic.removePristinePlanFolderIfUnreferenced(self.pristinePlanFolderIDBeforeSceneImport)
    finally:
      self.sceneImportInProgress = False
      self.pristinePlanFolderIDBeforeSceneImport = 0
    if self.parent.isEntered:
      self.updateGUIFromParameterNode()

  def initializeParameterNode(self):
    """
    Ensure parameter node exists and observed.
    """
    # Parameter node stores all user choices in parameter values, node selections, etc.
    # so that when the scene is saved and reloaded, these settings are restored.

    self.setParameterNode(self.logic.getParameterNode())
    #self.setShNode(slicer.mrmlScene.GetSubjectHierarchyNode())

  def setShNode(self, inputShNode):
    """
    Set and observe subject hierarchy node.
    Observation is needed because when the subject hierarchy node is changed then the GUI must be updated immediately.
    """
    
    # Unobserve previously selected subject hierarchy node and add an observer to the newly selected.
    # Changes of subject hierarchy node are observed so that whenever it is changed by a script or any other module
    # those are reflected immediately in the GUI.
    if self._shNode is not None:
      self.removeObserver(self._shNode, slicer.vtkMRMLSubjectHierarchyNode.SubjectHierarchyItemModifiedEvent, self.logic.onShNodeModified)
    self._shNode = inputShNode
    if self._shNode is not None:
      self.addObserver(self._shNode, slicer.vtkMRMLSubjectHierarchyNode.SubjectHierarchyItemModifiedEvent, self.logic.onShNodeModified)

    self.logic.onShNodeModified(caller = self._shNode, event = None, callData = 0)
  
  def setParameterNode(self, inputParameterNode):
    """
    Set and observe parameter node.
    Observation is needed because when the parameter node is changed then the GUI must be updated immediately.
    """

    if inputParameterNode:
      self.logic.setDefaultParameters(inputParameterNode)

    # Unobserve previously selected parameter node and add an observer to the newly selected.
    # Changes of parameter node are observed so that whenever parameters are changed by a script or any other module
    # those are reflected immediately in the GUI.
    if self._parameterNode is not None:
      self.removeObserver(self._parameterNode, vtk.vtkCommand.ModifiedEvent, self.updateGUIFromParameterNode)
    self._parameterNode = inputParameterNode
    if self._parameterNode is not None:
      self.addObserver(self._parameterNode, vtk.vtkCommand.ModifiedEvent, self.updateGUIFromParameterNode)

    # Initial GUI update
    self.updateGUIFromParameterNode()

  def updateGUIFromParameterNode(self, caller=None, event=None):
    """
    This method is called whenever parameter node is changed.
    The module GUI is updated to show the current state of the parameter node.
    """

    # during a scene import the parameter node references nodes that are not imported yet
    if self._parameterNode is None or self.sceneImportInProgress:
      return
    
    # only put here code that updates the GUI but does not cause any changes in the parameterNode,
    # in other words, only widgets that do not have any connections, otherwise put them below
    # the _updatingGUIFromParameterNode flag

    if self._updatingGUIFromParameterNode:
      return

    # Make sure GUI changes do not call updateParameterNodeFromGUI (it could cause infinite loop)
    self._updatingGUIFromParameterNode = True
    try:
      self.updateWidgetsFromParameterNode()
    finally:
      # All the GUI updates are done. Reset the flag also after an error (e.g. a parameter that is not a number),
      # otherwise the GUI would stop following the parameter node and stop saving the user's changes into it
      self._updatingGUIFromParameterNode = False

  def updateWidgetsFromParameterNode(self):
    """
    Show the parameter node values in the widgets. Only call it from updateGUIFromParameterNode,
    that blocks the widget signals from writing back into the parameter node meanwhile.
    """

    # The line below is for selector updates
    currentScalarVolume = self._parameterNode.GetNodeReference("currentScalarVolume")
    self.ui.scalarVolumeSelector.setCurrentNode(currentScalarVolume)
    if currentScalarVolume is not None:
      scalarVolumeID = currentScalarVolume.GetID()
      if USING_GUI:
        if scalarVolumeID:
          self.logic.setBackgroundVolumeFromID(scalarVolumeID)
          self.logic.setRedSliceForModelsDisplayNodes()
          self.logic.setRedSliceForMarkupsDisplayNodes()
    else:
      if USING_GUI:
        # removes the models and markups from the red slice
        self.logic.setRedSliceForModelsDisplayNodes()
        self.logic.setRedSliceForMarkupsDisplayNodes()

    areAISegmentationsInstalled = self.logic.areAISegmentationsInstalled()
    self.ui.installAISegmentationsButton.enabled = not areAISegmentationsInstalled
    self.ui.runAISegmentationsFrame.enabled = areAISegmentationsInstalled
    self.ui.runHeadSegmentationButton.enabled = self._parameterNode.GetNodeReference("headCT") is not None
    self.ui.runLegsSegmentationButton.enabled = self._parameterNode.GetNodeReference("legsCT") is not None
    self.ui.runHeadAndLegsSegmentationButton.enabled = (
      (self._parameterNode.GetNodeReference("headCT") is not None) and 
      (self._parameterNode.GetNodeReference("legsCT") is not None)
    )
    #if self._parameterNode.GetNodeReference("headCT") is not None:
    #scalarRange = self._parameterNode.GetNodeReference("headCT").GetImageData().GetScalarRange()
    #self.ui.headCTCorticalBoneThresholdSlider.maximum = scalarRange[1]
    self.ui.headCTCorticalBoneThresholdSlider.enabled = self._parameterNode.GetNodeReference("headCT") is not None
    self.ui.legsCTCorticalBoneThresholdSlider.enabled = self._parameterNode.GetNodeReference("legsCT") is not None
    self.ui.headCTCorticalBoneThresholdSlider.value = float(self._parameterNode.GetParameter("headCTCorticalBoneThreshold"))
    self.ui.legsCTCorticalBoneThresholdSlider.value = float(self._parameterNode.GetParameter("legsCTCorticalBoneThreshold"))
    self.ui.legsSegmentationAIModelComboBox.currentText = self._parameterNode.GetParameter("legsSegmentationAIModel")
    self.ui.dentalSegmentatorDeviceComboBox.currentText = self._parameterNode.GetParameter("dentalSegmentatorDevice")
    self.ui.fennecSegDeviceComboBox.currentText = self._parameterNode.GetParameter("fennecSegDevice")
    self.ui.MOOSEDeviceComboBox.currentText = self._parameterNode.GetParameter("MOOSEDevice")

    # Update node selectors
    self.ui.headCTSelector.setCurrentNode(self._parameterNode.GetNodeReference("headCT"))
    self.ui.legsCTSelector.setCurrentNode(self._parameterNode.GetNodeReference("legsCT"))
    self.ui.mandibularSegmentSelector.setCurrentNode(self._parameterNode.GetNodeReference("mandibularSegmentation"))
    self.ui.mandibularSegmentSelector.setCurrentSegmentID(self._parameterNode.GetParameter("mandibularSegment"))
    self.ui.fibulaSegmentSelector.setCurrentNode(self._parameterNode.GetNodeReference("fibulaSegmentation"))
    self.ui.fibulaSegmentSelector.setCurrentSegmentID(self._parameterNode.GetParameter("fibulaSegment"))
    self.ui.vesselsSegmentSelector.setCurrentNode(self._parameterNode.GetNodeReference("vesselsSegmentation"))
    self.ui.vesselsSegmentSelector.setCurrentSegmentID(self._parameterNode.GetParameter("vesselsSegment"))
    self.ui.fibulaSurgicalGuideBaseSelector.setCurrentNode(self._parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel"))
    self.ui.mandibleSurgicalGuideBaseSelector.setCurrentNode(self._parameterNode.GetNodeReference("mandibleSurgicalGuideBaseModel"))
    self.ui.dentalImplantFiducialListSelector.setCurrentNode(self._parameterNode.GetNodeReference("dentalImplantsFiducialList"))
    #self.ui.dentalImplantCylinderSelector.setCurrentNode(self._parameterNode.GetNodeReference("selectedDentalImplantCylinderModel"))
    self.ui.plateCurveSelector.setCurrentNode(self._parameterNode.GetNodeReference("plateCurve"))

    # Keep the planning place widgets pointing to the currently referenced nodes.
    # They are otherwise only bound at setup or on node removal, so loading a scene
    # (which switches the referenced nodes) would leave the widgets bound to stale nodes.
    self.ui.mandibleCurvePlaceWidget.setCurrentNode(self.logic.getMandibularCurve())
    self.ui.fibulaLinePlaceWidget.setCurrentNode(self.logic.getFibulaLine())
    self.ui.interCondylarBeamLinePlaceWidget.setCurrentNode(self.logic.getInterCondylarBeamLine())
    self.ui.miterBoxDirectionLinePlaceWidget.setCurrentNode(self.logic.getMiterBoxDirectionLine())
    self.ui.fibulaFiducialsPlaceWidget.setCurrentNode(self.logic.getFibulaFiducials())
    self.ui.mandibleFiducialsPlaceWidget.setCurrentNode(self.logic.getMandibleFiducials())
    self.ui.mandibleBridgeCurvePlaceWidget.setCurrentNode(self.logic.getMandibleBridgeCurve())
    self.ui.leftSideMandibleGuideBaseCurvePlaceWidget.setCurrentNode(self.logic.getLeftSideMandibleGuideBaseCurve())
    self.ui.rightSideMandibleGuideBaseCurvePlaceWidget.setCurrentNode(self.logic.getRightSideMandibleGuideBaseCurve())

    self.ui.donorLegComboBox.currentText = self._parameterNode.GetParameter("donorLeg")
    
    self.ui.initialSpinBox.setValue(float(self._parameterNode.GetParameter("initialSpace_mm")))
    self.ui.betweenSpinBox.setValue(float(self._parameterNode.GetParameter("additionalBetweenSpaceOfFibulaPlanes_mm")))
    self.ui.securityMarginOfFibulaPiecesSpinBox.setValue(float(self._parameterNode.GetParameter("securityMarginOfFibulaPieces_mm")))
    self.ui.miterBoxSlotWidthSpinBox.setValue(float(self._parameterNode.GetParameter("miterBoxSlotWidth_mm")))
    self.ui.miterBoxSlotLengthSpinBox.setValue(float(self._parameterNode.GetParameter("miterBoxSlotLength_mm")))
    self.ui.miterBoxSlotHeightSpinBox.setValue(float(self._parameterNode.GetParameter("miterBoxSlotHeight_mm")))
    self.ui.miterBoxSlotWallSpinBox.setValue(float(self._parameterNode.GetParameter("miterBoxSlotWall_mm")))
    self.ui.fibulaScrewHoleCylinderRadiusSpinBox.setValue(float(self._parameterNode.GetParameter("fibulaScrewHoleCylinderRadius_mm")))
    self.ui.clearanceFitPrintingToleranceSpinBox.setValue(float(self._parameterNode.GetParameter("clearanceFitPrintingTolerance_mm")))
    self.ui.fibulaGuidebaseThicknessSpinBox.setValue(float(self._parameterNode.GetParameter("fibulaGuidebaseThickness_mm")))
    self.ui.fibulaGuidebaseMarginSpinBox.setValue(float(self._parameterNode.GetParameter("fibulaGuidebaseMargin_mm")))
    self.ui.fibulaGuidebaseAngleSpinBox.setValue(float(self._parameterNode.GetParameter("fibulaGuidebaseAngle_mm")))
    self.ui.biggerMiterBoxDistanceToFibulaSpinBox.setValue(float(self._parameterNode.GetParameter("biggerMiterBoxDistanceToFibula_mm")))
    self.ui.fibulaTextLabelsDepthSpinBox.setValue(float(self._parameterNode.GetParameter("fibulaTextLabelsDepth_mm")))
    self.ui.sawBoxSlotWidthSpinBox.setValue(float(self._parameterNode.GetParameter("sawBoxSlotWidth_mm")))
    self.ui.sawBoxSlotLengthSpinBox.setValue(float(self._parameterNode.GetParameter("sawBoxSlotLength_mm")))
    self.ui.sawBoxSlotHeightSpinBox.setValue(float(self._parameterNode.GetParameter("sawBoxSlotHeight_mm")))
    self.ui.sawBoxSlotWallSpinBox.setValue(float(self._parameterNode.GetParameter("sawBoxSlotWall_mm")))
    self.ui.biggerSawBoxDistanceToMandibleSpinBox.setValue(float(self._parameterNode.GetParameter("biggerSawBoxDistanceToMandible_mm")))
    self.ui.mandibleTextLabelsDepthSpinBox.setValue(float(self._parameterNode.GetParameter("mandibleTextLabelsDepth_mm")))
    self.ui.mandibleScrewHoleCylinderRadiusSpinBox.setValue(float(self._parameterNode.GetParameter("mandibleScrewHoleCylinderRadius_mm")))
    self.ui.mandibleBridgeRadiusSpinBox.setValue(float(self._parameterNode.GetParameter("mandibleBridgeRadius_mm")))
    self.ui.mandibleGuidebaseThicknessSpinBox.setValue(float(self._parameterNode.GetParameter("mandibleGuidebaseThickness_mm")))
    self.ui.mandibleGuidebaseMarginSpinBox.setValue(float(self._parameterNode.GetParameter("mandibleGuidebaseMargin_mm")))
    self.ui.dentalImplantCylinderRadiusSpinBox.setValue(float(self._parameterNode.GetParameter("dentalImplantCylinderRadius_mm")))
    self.ui.dentalImplantCylinderHeightSpinBox.setValue(float(self._parameterNode.GetParameter("dentalImplantCylinderHeight_mm")))
    self.ui.dentalImplantDrillGuideWallSpinBox.setValue(float(self._parameterNode.GetParameter("dentalImplantDrillGuideWall_mm")))
    self.ui.plateCrossSectionalWidthSpinBox.setValue(float(self._parameterNode.GetParameter("plateCrossSectionalWidth_mm")))
    self.ui.plateCrossSectionalLengthSpinBox.setValue(float(self._parameterNode.GetParameter("plateCrossSectionalLength_mm")))
    self.ui.plateCrossSectionalBevelRadiusPorcentageSpinBox.setValue(float(self._parameterNode.GetParameter("plateCrossSectionalBevelRadiusPorcentage")))
    self.ui.plateTipsBevelRadiusSpinBox.setValue(float(self._parameterNode.GetParameter("plateTipsBevelRadius")))

    self.ui.fibulaNormalizationTransformButton.checked = self._parameterNode.GetParameter("fibulaNormalizationTransform") == "True"
    self.ui.makeAllMandiblePlanesRotateTogetherCheckBox.checked = self._parameterNode.GetParameter("makeAllMandiblePlanesRotateTogether") == "True"
    self.ui.useMoreExactVersionOfPositioningAlgorithmCheckBox.checked = self._parameterNode.GetParameter("useMoreExactVersionOfPositioningAlgorithm") == "True"
    self.ui.mandiblePlanesPositioningForMaximumBoneContactCheckBox.checked = self._parameterNode.GetParameter("mandiblePlanesPositioningForMaximumBoneContact") == "True"
    
    includeVesselsOnPlanChecked = self._parameterNode.GetParameter("includeVesselsOnPlan") == "True"
    self.ui.includeVesselsOnPlanCheckBox.checked = includeVesselsOnPlanChecked
    self.setOriginalAndTranslatedVesselsVisibility(includeVesselsOnPlanChecked)

    useNonDecimatedModelsForPreviewChecked = self._parameterNode.GetParameter("useNonDecimatedModelsForPreview") == "True"
    self.ui.useNonDecimatedModelsForPreviewCheckBox.checked = useNonDecimatedModelsForPreviewChecked
    self.showInputModelsAsNonDecimated(useNonDecimatedModelsForPreviewChecked)

    # While a surgical guide is visible its elements are hidden and they can't be modified:
    # the frame of the elements widgets and the button that creates the guide are disabled.
    # The elements checkbox is disabled and shown unchecked, but its parameter is kept,
    # so the elements come back when the guide is hidden.
    fibulaSurgicalGuideIsShown = self.logic.isFibulaSurgicalGuideVisible()
    fibulaSurgicalGuideElementsVisible = (
      (self._parameterNode.GetParameter("fibulaSurgicalGuideElementsVisible") == "True") and
      (not fibulaSurgicalGuideIsShown)
    )
    self.ui.fibulaSurgicalGuideElementsVisibleCheckBox.checked = fibulaSurgicalGuideElementsVisible
    self.ui.fibulaSurgicalGuideElementsVisibleCheckBox.enabled = not fibulaSurgicalGuideIsShown
    self.setFibulaGuideBaseElementsVisibility(fibulaSurgicalGuideElementsVisible)
    self.ui.fibulaSurgicalGuideElementsFrame.enabled = not fibulaSurgicalGuideIsShown
    self.ui.makeBooleanOperationsToFibulaSurgicalGuideBaseButton.enabled = not fibulaSurgicalGuideIsShown

    fibulaSurgicalGuideVisible = self._parameterNode.GetParameter("fibulaSurgicalGuideVisible") == "True"
    self.ui.fibulaSurgicalGuideVisibleCheckBox.checked = fibulaSurgicalGuideVisible
    self.setFibulaSurgicalGuideVisibility(fibulaSurgicalGuideVisible)
    self.ui.fibulaSurgicalGuideVisibleCheckBox.enabled = (
      self._parameterNode.GetNodeReference("fibulaSurgicalGuidePrototypeModel") is not None
    )

    mandibleSurgicalGuideIsShown = self.logic.isMandibleSurgicalGuideVisible()
    mandibleSurgicalGuideElementsVisible = (
      (self._parameterNode.GetParameter("mandibleSurgicalGuideElementsVisible") == "True") and
      (not mandibleSurgicalGuideIsShown)
    )
    self.ui.mandibleSurgicalGuideElementsVisibleCheckBox.checked = mandibleSurgicalGuideElementsVisible
    self.ui.mandibleSurgicalGuideElementsVisibleCheckBox.enabled = not mandibleSurgicalGuideIsShown
    self.setMandibleGuideBaseElementsVisibility(mandibleSurgicalGuideElementsVisible)
    self.ui.mandibleSurgicalGuideElementsFrame.enabled = not mandibleSurgicalGuideIsShown
    self.ui.makeBooleanOperationsToMandibleSurgicalGuideBaseButton.enabled = not mandibleSurgicalGuideIsShown

    mandibleSurgicalGuideVisible = self._parameterNode.GetParameter("mandibleSurgicalGuideVisible") == "True"
    self.ui.mandibleSurgicalGuideVisibleCheckBox.checked = mandibleSurgicalGuideVisible
    self.setMandibleSurgicalGuideVisibility(mandibleSurgicalGuideVisible)
    self.ui.mandibleSurgicalGuideVisibleCheckBox.enabled = (
      self._parameterNode.GetNodeReference("mandibleSurgicalGuidePrototypeModel") is not None
    )

    self.updateExportSurgicalGuidesAndNeomandibleButtonEnabledStateAndToolTip()

    # the clearance changes the miterBoxes and it is used by the sawBoxes
    self.ui.clearanceFitPrintingToleranceSpinBox.enabled = (
      (not fibulaSurgicalGuideIsShown) and
      (not mandibleSurgicalGuideIsShown)
    )

    if self._parameterNode.GetParameter("miterBoxesNeedUpdate") == "True":
      # always hide till the GUI feedback feature is complete
      self.ui.miterBoxesNeedUpdateLabel.hide()
      # self.ui.miterBoxesNeedUpdateLabel.show()
    else:
      self.ui.miterBoxesNeedUpdateLabel.hide()

    if self._parameterNode.GetParameter("sawBoxesNeedUpdate") == "True":
      # always hide till the GUI feedback feature is complete
      # self.ui.sawBoxesNeedUpdateLabel.show()
      self.ui.sawBoxesNeedUpdateLabel.hide()
    else:
      self.ui.sawBoxesNeedUpdateLabel.hide()

    useMandibleGuideBasesFromCurvesChecked = self._parameterNode.GetParameter("useMandibleGuideBasesFromCurves") == "True"
    self.ui.mandibleSurgicalGuideBaseSelector.enabled = not useMandibleGuideBasesFromCurvesChecked
    self.ui.useMandibleGuideBasesFromCurvesCheckBox.checked = useMandibleGuideBasesFromCurvesChecked

    doDisplayOrientation3DCube = self._parameterNode.GetParameter("displayOrientation3DCube") == "True"
    self.ui.orientation3DCubeCheckBox.checked = doDisplayOrientation3DCube
    displayOrientation3DCube(doDisplayOrientation3DCube)
    
    self.ui.lightingModeComboBox.currentText = self._parameterNode.GetParameter("lightingMode")
    setLightingMode(self._parameterNode.GetParameter("lightingMode"))
    self.ui.lightingInterpolationMethodComboBox.currentText = self._parameterNode.GetParameter("lightingInterpolationMethod")
    setModelsLightingInterpolationMethod(self._parameterNode.GetParameter("lightingInterpolationMethod"))
    self.ui.booleanOperationsBackendComboBox.currentText = self._parameterNode.GetParameter("booleanOperationsBackend")

    self.ui.makeModelsButton.enabled = (
      (self._parameterNode.GetNodeReference("mandibularSegmentation") is not None) and
      (self._parameterNode.GetNodeReference("fibulaSegmentation") is not None) and
      (self._parameterNode.GetParameter("mandibularSegment") != "") and
      (self._parameterNode.GetParameter("fibulaSegment") != "")
    )
    
    checkSecurityMarginOnMiterBoxCreationChecked = self._parameterNode.GetParameter("checkSecurityMarginOnMiterBoxCreation") != "False"
    self.ui.checkSecurityMarginOnMiterBoxCreationCheckBox.checked = checkSecurityMarginOnMiterBoxCreationChecked
    self.ui.securityMarginOfFibulaPiecesFrame.enabled = checkSecurityMarginOnMiterBoxCreationChecked

    self.ui.fibulaSegmentsMeasurementModeComboBox.currentText = self._parameterNode.GetParameter("fibulaSegmentsMeasurementMode")
    
    self.ui.mandibleSideToRemoveComboBox.removeItem(2)
    kindOfMandibleResection = self._parameterNode.GetParameter("kindOfMandibleResection")
    self.ui.kindOfMandibleResectionComboBox.currentText = kindOfMandibleResection
    if kindOfMandibleResection == "Segmental Mandibulectomy":
      self.ui.mandibleBridgeCurvePlaceWidget.enabled = True
      self.ui.mandibleBridgeCurvePlaceWidget.toolTip = "Bridge model to connect both mandible guides (optional)."

      self.ui.mandibleSideToRemoveComboBox.enabled = False
      self.ui.mandibleSideToRemoveComboBox.addItem("")
      self.ui.mandibleSideToRemoveComboBox.currentText = ""
    else:
      self.ui.mandibleBridgeCurvePlaceWidget.enabled = False
      self.ui.mandibleBridgeCurvePlaceWidget.toolTip = "Bridge model will not be used since you selected an hemimandibulectomy."

      self.ui.mandibleSideToRemoveComboBox.enabled = True
      self.ui.mandibleSideToRemoveComboBox.removeItem(2)
      self.ui.mandibleSideToRemoveComboBox.currentText = self._parameterNode.GetParameter("mandibleSideToRemove")


    # TODO: finish implementation, probably needs turning around the fibula centerline support of miterBoxes
    self.ui.miterBoxesGuideTypeLabel.hide()
    self.ui.miterBoxesGuideTypeComboBox.hide()
    self.ui.miterBoxesGuideTypeComboBox.currentText = self._parameterNode.GetParameter("miterBoxesGuideType")
    self.ui.sawBoxesGuideTypeLabel.hide()
    self.ui.sawBoxesGuideTypeComboBox.hide()
    self.ui.sawBoxesGuideTypeComboBox.currentText = self._parameterNode.GetParameter("sawBoxesGuideType")

    self.ui.fibulaTextLabelsModeComboBox.currentText = self._parameterNode.GetParameter("fibulaTextLabelsMode")
    self.ui.mandibleTextLabelsModeComboBox.currentText = self._parameterNode.GetParameter("mandibleTextLabelsMode")
    self.ui.mandibleGuideBasesDomainComboBox.currentText = self._parameterNode.GetParameter("mandibleGuideBasesDomain")


    #if self._parameterNode.GetParameter("miterBoxesGuideType") == "Slot":
    #  self.ui.miterBoxesBoxTypeLabel.show()
    #  self.ui.miterBoxesBoxTypeComboBox.show()
    #else:
    #  self.ui.miterBoxesBoxTypeLabel.hide()
    #  self.ui.miterBoxesBoxTypeComboBox.hide()
    self.ui.miterBoxesBoxTypeComboBox.currentText = self._parameterNode.GetParameter("miterBoxesBoxType")


    #if self._parameterNode.GetParameter("sawBoxesGuideType") == "Slot":
    #  self.ui.sawBoxesBoxTypeLabel.show()
    #  self.ui.sawBoxesBoxTypeComboBox.show()
    #else:
    #  self.ui.sawBoxesBoxTypeLabel.hide()
    #  self.ui.sawBoxesBoxTypeComboBox.hide()
    #self.ui.sawBoxesBoxTypeComboBox.currentText = self._parameterNode.GetParameter("sawBoxesBoxType")

    
    AISegmentationsChecked = self._parameterNode.GetParameter("AISegmentations") == "True"
    dentalImplantsPlanningAndFibulaDrillGuidesChecked = self._parameterNode.GetParameter("dentalImplantsPlanningAndFibulaDrillGuides") == "True"
    customTitaniumPlateDesingChecked = self._parameterNode.GetParameter("customTitaniumPlateDesing") == "True"
    makeAllDentalImplanCylindersParallelChecked = self._parameterNode.GetParameter("makeAllDentalImplanCylindersParallel") == "True"
    self.ui.AISegmentationsCheckBox.checked = AISegmentationsChecked
    self.ui.dentalImplantsPlanningAndFibulaDrillGuidesCheckBox.checked = dentalImplantsPlanningAndFibulaDrillGuidesChecked
    self.ui.customTitaniumPlateDesingCheckBox.checked = customTitaniumPlateDesingChecked
    self.ui.makeAllDentalImplanCylindersParallelCheckBox.checked = makeAllDentalImplanCylindersParallelChecked

    if AISegmentationsChecked:
      self.ui.AISegmentationCollapsibleButton.show()
    else:
      self.ui.AISegmentationCollapsibleButton.hide()
    
    if dentalImplantsPlanningAndFibulaDrillGuidesChecked:
      self.ui.dentalImplantsPlanningCollapsibleButton.show()
      self.ui.makeBooleanOperationsToFibulaSurgicalGuideBaseButton.text = (
        "Create fibula\nand implants\nsurgical guide"
      )
    else:
      self.ui.dentalImplantsPlanningCollapsibleButton.hide()
      self.ui.makeBooleanOperationsToFibulaSurgicalGuideBaseButton.text = (
        "Create fibula\nsurgical guide"
      )
    
    if customTitaniumPlateDesingChecked:
      self.ui.customTitaniumPlateGenerationCollapsibleButton.show()
    else:
      self.ui.customTitaniumPlateGenerationCollapsibleButton.hide()

    # While the neomandible is visible its components (transformed fibula pieces, resected mandible and
    # intercondylar beam) are hidden and they can't be modified, neither can the plan they come from
    neomandibleIsShown = self.logic.isNeomandibleVisible()
    self.ui.neomandibleVisibilityButton.checked = self._parameterNode.GetParameter("neomandibleVisible") == "True"
    self.ui.create3DModelOfTheReconstructionButton.enabled = not neomandibleIsShown
    self.setNeomandibleComponentsVisibility(not neomandibleIsShown)

    # the beam button is disabled and shown unchecked while the neomandible is visible, but its parameter is kept
    showInterCondylarBeamBoxChecked = self._parameterNode.GetParameter("showInterCondylarBeamBox") == "True"
    showInterCondylarBeamBox = showInterCondylarBeamBoxChecked and (not neomandibleIsShown)
    self.ui.interCondylarBeamVisibilityToolButton.checked = showInterCondylarBeamBox
    self.ui.interCondylarBeamVisibilityToolButton.enabled = not neomandibleIsShown
    self.setInterCondylarBeamVisibility(showInterCondylarBeamBox)
    self.setInterCondylarBeamWidgetsEnabled(not neomandibleIsShown)

    lockVSPChecked = self._parameterNode.GetParameter("lockVSP") == "True"
    if self.vspAnimation and self.vspAnimation.playing and not lockVSPChecked:
      self.vspAnimation.stop(restore=True)
    self.updateVSPAnimationWidgetsEnabledStateAndToolTips()
    self.ui.vspAnimationModeComboBox.currentText = self._parameterNode.GetParameter("vspAnimationMode")

    # the plan can't be edited while it is locked or while the neomandible made from it is visible
    vspCanBeEdited = (not lockVSPChecked) and (not neomandibleIsShown)

    # the mandible planes are hidden while the plan can't be edited, their button is disabled and
    # shown unchecked, but its parameter is kept so they come back when the plan can be edited again
    showMandiblePlanesChecked = self._parameterNode.GetParameter("showMandiblePlanes") == "True"
    self.ui.showMandiblePlanesToolButton.checked = showMandiblePlanesChecked and vspCanBeEdited
    self.ui.showMandiblePlanesToolButton.enabled = vspCanBeEdited
    self.setMandiblePlanesVisibility(showMandiblePlanesChecked and vspCanBeEdited)
    
    showMandiblePlanesInteractionHandlesChecked = self._parameterNode.GetParameter("showMandiblePlanesInteractionHandles") == "True"
    showMandiblePlanesInteractionHandles = (
      showMandiblePlanesChecked and showMandiblePlanesInteractionHandlesChecked and
      vspCanBeEdited
    )
    self.ui.showMandiblePlanesInteractionHandlesToolButton.checked = (
      showMandiblePlanesInteractionHandles
    )
    self.setMandiblePlanesInteractionHandlesVisibility(showMandiblePlanesInteractionHandles)
    self.ui.showMandiblePlanesInteractionHandlesToolButton.enabled = (
      showMandiblePlanesChecked and
      vspCanBeEdited
    )
    
    inCameraPlaneInteractionHandlesChecked = self._parameterNode.GetParameter("inCameraPlaneInteractionHandles") == "True"
    inCameraPlaneInteractionHandles = (
      showMandiblePlanesChecked and 
      showMandiblePlanesInteractionHandlesChecked and 
      inCameraPlaneInteractionHandlesChecked and
      vspCanBeEdited
    )
    self.ui.inCameraPlaneInteractionHandlesToolButton.checked = (
      inCameraPlaneInteractionHandles
    )
    self.setMandiblePlanesInCameraPlaneInteractionHandles(inCameraPlaneInteractionHandles)
    self.ui.inCameraPlaneInteractionHandlesToolButton.enabled = (
      showMandiblePlanesChecked and
      showMandiblePlanesInteractionHandlesChecked and 
      vspCanBeEdited
    )

    self.ui.lockVSPButton.checked = lockVSPChecked
    self.ui.parametersOfVSPFrame.enabled = vspCanBeEdited
    self.ui.updateVSPButtonsFrame.enabled = vspCanBeEdited


    if self._parameterNode.GetParameter("updateOnMandiblePlanesMovement") == "True":
      self.ui.generateFibulaPlanesFibulaBonePiecesAndTransformThemToMandibleButton.checkState = 2
    else:
      self.ui.generateFibulaPlanesFibulaBonePiecesAndTransformThemToMandibleButton.checkState = 0

    if self._parameterNode.GetParameter("updateOnDentalImplantPlanesMovement") == "True":
      self.ui.updateFibulaDentalImplantCylindersButton.checkState = 2
    else:
      self.ui.updateFibulaDentalImplantCylindersButton.checkState = 0

    # the fibula segments lengths are hidden while the plan is locked, the checkbox is disabled and
    # shown unchecked, but its parameter is kept so they come back when the plan is unlocked
    showFibulaSegmentsLengthsChecked = self._parameterNode.GetParameter("showFibulaSegmentsLengths") == "True"
    showFibulaSegmentsLengths = showFibulaSegmentsLengthsChecked and (not lockVSPChecked)
    self.ui.showFibulaSegmentsLengthsCheckBox.checked = showFibulaSegmentsLengths
    self.ui.showFibulaSegmentsLengthsCheckBox.enabled = not lockVSPChecked
    self.ui.fibulaSegmentsMeasurementModeComboBox.enabled = not lockVSPChecked
    self.setFibulaSegmentsLengthsVisibility(showFibulaSegmentsLengths)
    
    showOriginalMandibleChecked = self._parameterNode.GetParameter("showOriginalMandible") == "True"
    self.ui.showOriginalMandibleCheckBox.checked = showOriginalMandibleChecked
    self.setOriginalMandibleVisibility(showOriginalMandibleChecked)

    # we are going to change the instructions any time the parameterNode is modified
    self.logic.setPlanningInformativeText()
    self.ui.planningInformativeLabel.text = self._parameterNode.GetParameter("planningInformativeText")
    self.ui.planningInformativeLabel.hide() # hide until new BRP version supports it fully

    self.updateLockedStateAndVisibilityOfMarkupsFromParameterNode()

  def updateLockedStateAndVisibilityOfMarkupsFromParameterNode(self):
    """
    Lock and hide the markups that can't be modified at the moment, and unlock and show the others:
    - the planning objects while the plan is locked or while the neomandible made from it is visible
      (the visibility of the mandible planes also depends on their button, so it is set in updateWidgetsFromParameterNode)
    - the fibula surgical guide markups while the fibula surgical guide is visible
    - the mandible surgical guide markups while the mandible surgical guide is visible
      (the sawBoxes planes are hidden with the other guide elements, see setMandibleGuideBaseElementsVisibility)
    - the intercondylar beam line while the neomandible is visible
    The nodes are read from the parameter node, so missing ones are not created.
    """
    if self._parameterNode is None:
      return

    lockVSPChecked = self._parameterNode.GetParameter("lockVSP") == "True"
    neomandibleIsShown = self.logic.isNeomandibleVisible()
    vspCanBeEdited = (not lockVSPChecked) and (not neomandibleIsShown)

    planningMarkupsList = [
      self._parameterNode.GetNodeReference("fibulaLine"),
      self._parameterNode.GetNodeReference("mandibleCurve")
    ]
    self.logic.setMarkupsListLocked(
      createListFromFolderName("Mandibular planes") + planningMarkupsList,
      locked=not vspCanBeEdited
    )
    self.setMarkupsListVisibility(planningMarkupsList, vspCanBeEdited)

    fibulaSurgicalGuideIsShown = self.logic.isFibulaSurgicalGuideVisible()
    fibulaSurgicalGuideMarkupsList = [
      self._parameterNode.GetNodeReference("fibulaFiducialList"),
      self._parameterNode.GetNodeReference("miterBoxDirectionLine")
    ]
    self.logic.setMarkupsListLocked(fibulaSurgicalGuideMarkupsList, locked=fibulaSurgicalGuideIsShown)
    self.setMarkupsListVisibility(fibulaSurgicalGuideMarkupsList, not fibulaSurgicalGuideIsShown)

    mandibleSurgicalGuideIsShown = self.logic.isMandibleSurgicalGuideVisible()
    mandibleSurgicalGuideMarkupsList = [
      self._parameterNode.GetNodeReference("mandibleFiducialList"),
      self._parameterNode.GetNodeReference("mandibleBridgeCurve"),
      self._parameterNode.GetNodeReference("leftSideMandibleGuideBaseCurve"),
      self._parameterNode.GetNodeReference("rightSideMandibleGuideBaseCurve")
    ]
    self.logic.setMarkupsListLocked(
      createListFromFolderName("sawBoxes Planes") + mandibleSurgicalGuideMarkupsList,
      locked=mandibleSurgicalGuideIsShown
    )
    self.setMarkupsListVisibility(mandibleSurgicalGuideMarkupsList, not mandibleSurgicalGuideIsShown)

    interCondylarBeamMarkupsList = [self._parameterNode.GetNodeReference("interCondylarBeamLine")]
    self.logic.setMarkupsListLocked(interCondylarBeamMarkupsList, locked=neomandibleIsShown)
    self.setMarkupsListVisibility(interCondylarBeamMarkupsList, not neomandibleIsShown)

  def setMarkupsListVisibility(self, markupsList, visibility):
    """
    Set visibility of the markups of the list, missing ones are skipped
    """
    if not USING_GUI:
      return

    for markupsNode in markupsList:
      if (markupsNode is not None) and (markupsNode.GetDisplayNode() is not None):
        markupsNode.GetDisplayNode().SetVisibility(visibility)

  def updateParameterNodeFromGUI(self, caller=None, event=None):
    """
    This method is called when the user makes any change in the GUI.
    The changes are saved into the parameter node (so that they are restored when the scene is saved and loaded).
    """

    if (
      self._parameterNode is None or 
      self._updatingGUIFromParameterNode or
      # the node selectors react to the imported nodes, but the widgets still show the values from before the import,
      # writing them would overwrite the parameters of the imported plan
      self.sceneImportInProgress or
      not USING_GUI
    ):
      return

    wasModified = self._parameterNode.StartModify()  # Modify all properties in a single batch

    previousScalarVolume = self._parameterNode.GetNodeReference("currentScalarVolume")
    self._parameterNode.SetNodeReferenceID("currentScalarVolume", self.ui.scalarVolumeSelector.currentNodeID)
    currentScalarVolumeChanged = str(
      self.ui.scalarVolumeSelector.currentNode() is not previousScalarVolume
    )
    if currentScalarVolumeChanged == "True":
      self._parameterNode.SetParameter("scalarVolumeChangedThroughParameterNode", "True")
      # the normalization stays on the fibula CT, it is not handed to the newly shown CT
      self.logic.updateFibulaNormalizationTransformOfCurrentScalarVolume()

    self._parameterNode.SetNodeReferenceID("headCT", self.ui.headCTSelector.currentNodeID)
    self._parameterNode.SetNodeReferenceID("legsCT", self.ui.legsCTSelector.currentNodeID)
    self._parameterNode.SetNodeReferenceID("mandibularSegmentation", self.ui.mandibularSegmentSelector.currentNodeID())
    self._parameterNode.SetParameter("mandibularSegment", self.ui.mandibularSegmentSelector.currentSegmentID())
    self._parameterNode.SetNodeReferenceID("fibulaSegmentation", self.ui.fibulaSegmentSelector.currentNodeID())
    self._parameterNode.SetParameter("fibulaSegment", self.ui.fibulaSegmentSelector.currentSegmentID())
    self._parameterNode.SetNodeReferenceID("vesselsSegmentation", self.ui.vesselsSegmentSelector.currentNodeID())
    self._parameterNode.SetParameter("vesselsSegment", self.ui.vesselsSegmentSelector.currentSegmentID())
    previousFibulaSurgicalGuideBaseModel = self._parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel")
    self._parameterNode.SetNodeReferenceID("fibulaSurgicalGuideBaseModel", self.ui.fibulaSurgicalGuideBaseSelector.currentNodeID)
    if self.ui.fibulaSurgicalGuideBaseSelector.currentNode() is not previousFibulaSurgicalGuideBaseModel:
      self.logic.updateFibulaNormalizationTransformOfFibulaSurgicalGuideBase(previousFibulaSurgicalGuideBaseModel)
    self._parameterNode.SetNodeReferenceID("mandibleSurgicalGuideBaseModel", self.ui.mandibleSurgicalGuideBaseSelector.currentNodeID)
    self._parameterNode.SetNodeReferenceID("dentalImplantsFiducialList", self.ui.dentalImplantFiducialListSelector.currentNodeID)
    #self._parameterNode.SetNodeReferenceID("selectedDentalImplantCylinderModel", self.ui.dentalImplantCylinderSelector.currentNodeID)
    self._parameterNode.SetNodeReferenceID("plateCurve", self.ui.plateCurveSelector.currentNodeID)

    self._parameterNode.SetParameter("headCTCorticalBoneThreshold", str(self.ui.headCTCorticalBoneThresholdSlider.value))
    self._parameterNode.SetParameter("legsCTCorticalBoneThreshold", str(self.ui.legsCTCorticalBoneThresholdSlider.value))
    self._parameterNode.SetParameter("legsSegmentationAIModel", self.ui.legsSegmentationAIModelComboBox.currentText)
    self.logic.overwriteParameter("legsSegmentationAIModel")
    self._parameterNode.SetParameter("dentalSegmentatorDevice", self.ui.dentalSegmentatorDeviceComboBox.currentText)
    self.logic.overwriteParameter("dentalSegmentatorDevice")
    self._parameterNode.SetParameter("fennecSegDevice", self.ui.fennecSegDeviceComboBox.currentText)
    self.logic.overwriteParameter("fennecSegDevice")
    self._parameterNode.SetParameter("MOOSEDevice", self.ui.MOOSEDeviceComboBox.currentText)
    self.logic.overwriteParameter("MOOSEDevice")

    self._parameterNode.SetParameter("initialSpace_mm", str(self.ui.initialSpinBox.value))
    self._parameterNode.SetParameter("additionalBetweenSpaceOfFibulaPlanes_mm", str(self.ui.betweenSpinBox.value))
    self._parameterNode.SetParameter("securityMarginOfFibulaPieces_mm", str(self.ui.securityMarginOfFibulaPiecesSpinBox.value))
    self._parameterNode.SetParameter("miterBoxSlotWidth_mm", str(self.ui.miterBoxSlotWidthSpinBox.value))
    self._parameterNode.SetParameter("miterBoxSlotLength_mm", str(self.ui.miterBoxSlotLengthSpinBox.value))
    self._parameterNode.SetParameter("miterBoxSlotHeight_mm", str(self.ui.miterBoxSlotHeightSpinBox.value))
    self._parameterNode.SetParameter("miterBoxSlotWall_mm", str(self.ui.miterBoxSlotWallSpinBox.value))
    self._parameterNode.SetParameter("fibulaScrewHoleCylinderRadius_mm", str(self.ui.fibulaScrewHoleCylinderRadiusSpinBox.value))
    self._parameterNode.SetParameter("clearanceFitPrintingTolerance_mm", str(self.ui.clearanceFitPrintingToleranceSpinBox.value))
    self._parameterNode.SetParameter("biggerMiterBoxDistanceToFibula_mm", str(self.ui.biggerMiterBoxDistanceToFibulaSpinBox.value))
    self._parameterNode.SetParameter("fibulaTextLabelsDepth_mm", str(self.ui.fibulaTextLabelsDepthSpinBox.value))
    self._parameterNode.SetParameter("fibulaGuidebaseThickness_mm", str(self.ui.fibulaGuidebaseThicknessSpinBox.value))
    self._parameterNode.SetParameter("fibulaGuidebaseMargin_mm", str(self.ui.fibulaGuidebaseMarginSpinBox.value))
    self._parameterNode.SetParameter("fibulaGuidebaseAngle_mm", str(self.ui.fibulaGuidebaseAngleSpinBox.value))
    self._parameterNode.SetParameter("sawBoxSlotWidth_mm", str(self.ui.sawBoxSlotWidthSpinBox.value))
    self._parameterNode.SetParameter("sawBoxSlotLength_mm", str(self.ui.sawBoxSlotLengthSpinBox.value))
    self._parameterNode.SetParameter("sawBoxSlotHeight_mm", str(self.ui.sawBoxSlotHeightSpinBox.value))
    self._parameterNode.SetParameter("sawBoxSlotWall_mm", str(self.ui.sawBoxSlotWallSpinBox.value))
    self._parameterNode.SetParameter("biggerSawBoxDistanceToMandible_mm", str(self.ui.biggerSawBoxDistanceToMandibleSpinBox.value))
    self._parameterNode.SetParameter("mandibleTextLabelsDepth_mm", str(self.ui.mandibleTextLabelsDepthSpinBox.value))
    self._parameterNode.SetParameter("mandibleScrewHoleCylinderRadius_mm", str(self.ui.mandibleScrewHoleCylinderRadiusSpinBox.value))
    self._parameterNode.SetParameter("mandibleBridgeRadius_mm", str(self.ui.mandibleBridgeRadiusSpinBox.value))
    self._parameterNode.SetParameter("mandibleGuidebaseThickness_mm", str(self.ui.mandibleGuidebaseThicknessSpinBox.value))
    self._parameterNode.SetParameter("mandibleGuidebaseMargin_mm", str(self.ui.mandibleGuidebaseMarginSpinBox.value))
    self._parameterNode.SetParameter("dentalImplantCylinderRadius_mm", str(self.ui.dentalImplantCylinderRadiusSpinBox.value))
    self._parameterNode.SetParameter("dentalImplantCylinderHeight_mm", str(self.ui.dentalImplantCylinderHeightSpinBox.value))
    self._parameterNode.SetParameter("dentalImplantDrillGuideWall_mm", str(self.ui.dentalImplantDrillGuideWallSpinBox.value))
    self._parameterNode.SetParameter("plateCrossSectionalWidth_mm", str(self.ui.plateCrossSectionalWidthSpinBox.value))
    self._parameterNode.SetParameter("plateCrossSectionalLength_mm", str(self.ui.plateCrossSectionalLengthSpinBox.value))
    self._parameterNode.SetParameter("plateCrossSectionalBevelRadiusPorcentage", str(self.ui.plateCrossSectionalBevelRadiusPorcentageSpinBox.value))
    self._parameterNode.SetParameter("plateTipsBevelRadius", str(self.ui.plateTipsBevelRadiusSpinBox.value))

    self._parameterNode.SetParameter("fibulaSegmentsMeasurementMode", self.ui.fibulaSegmentsMeasurementModeComboBox.currentText)
    self._parameterNode.SetParameter("miterBoxesGuideType", self.ui.miterBoxesGuideTypeComboBox.currentText)
    self._parameterNode.SetParameter("miterBoxesBoxType", self.ui.miterBoxesBoxTypeComboBox.currentText)
    self._parameterNode.SetParameter("fibulaTextLabelsMode", self.ui.fibulaTextLabelsModeComboBox.currentText)
    self._parameterNode.SetParameter("sawBoxesGuideType", self.ui.sawBoxesGuideTypeComboBox.currentText)
    self._parameterNode.SetParameter("mandibleTextLabelsMode", self.ui.mandibleTextLabelsModeComboBox.currentText)
    self._parameterNode.SetParameter("mandibleGuideBasesDomain", self.ui.mandibleGuideBasesDomainComboBox.currentText)
    self._parameterNode.SetParameter("vspAnimationMode", self.ui.vspAnimationModeComboBox.currentText)
    self._parameterNode.SetParameter("kindOfMandibleResection", self.ui.kindOfMandibleResectionComboBox.currentText)
    if self.ui.mandibleSideToRemoveComboBox.currentText != "":
      self._parameterNode.SetParameter("mandibleSideToRemove", self.ui.mandibleSideToRemoveComboBox.currentText)

    self._parameterNode.SetParameter("donorLeg", self.ui.donorLegComboBox.currentText)

    if self.ui.includeVesselsOnPlanCheckBox.checked:
      self._parameterNode.SetParameter("includeVesselsOnPlan","True")
    else:
      self._parameterNode.SetParameter("includeVesselsOnPlan","False")
    if self.ui.makeAllMandiblePlanesRotateTogetherCheckBox.checked:
      self._parameterNode.SetParameter("makeAllMandiblePlanesRotateTogether","True")
    else:
      self._parameterNode.SetParameter("makeAllMandiblePlanesRotateTogether","False")
    if self.ui.mandiblePlanesPositioningForMaximumBoneContactCheckBox.checked:
      self._parameterNode.SetParameter("mandiblePlanesPositioningForMaximumBoneContact","True")
    else:
      self._parameterNode.SetParameter("mandiblePlanesPositioningForMaximumBoneContact","False")
    if self.ui.useMoreExactVersionOfPositioningAlgorithmCheckBox.checked:
      self._parameterNode.SetParameter("useMoreExactVersionOfPositioningAlgorithm","True")
    else:
      self._parameterNode.SetParameter("useMoreExactVersionOfPositioningAlgorithm","False")
    if self.ui.useNonDecimatedModelsForPreviewCheckBox.checked:
      self._parameterNode.SetParameter("useNonDecimatedModelsForPreview","True")
    else:
      self._parameterNode.SetParameter("useNonDecimatedModelsForPreview","False")
    # disabled while the neomandible is visible and shown unchecked, don't save that
    if self.ui.interCondylarBeamVisibilityToolButton.enabled:
      if self.ui.interCondylarBeamVisibilityToolButton.checked:
        self._parameterNode.SetParameter("showInterCondylarBeamBox","True")
      else:
        self._parameterNode.SetParameter("showInterCondylarBeamBox","False")
    # disabled while the plan can't be edited and shown unchecked, don't save that
    if self.ui.showMandiblePlanesToolButton.enabled:
      if self.ui.showMandiblePlanesToolButton.checked:
        self._parameterNode.SetParameter("showMandiblePlanes","True")
      else:
        self._parameterNode.SetParameter("showMandiblePlanes","False")
    # disabled buttons are shown unchecked, don't save that so the previous
    # interaction state is restored when the mandible planes are shown again
    if self.ui.showMandiblePlanesInteractionHandlesToolButton.enabled:
      if self.ui.showMandiblePlanesInteractionHandlesToolButton.checked:
        self._parameterNode.SetParameter("showMandiblePlanesInteractionHandles","True")
      else:
        self._parameterNode.SetParameter("showMandiblePlanesInteractionHandles","False")
    if self.ui.inCameraPlaneInteractionHandlesToolButton.enabled:
      if self.ui.inCameraPlaneInteractionHandlesToolButton.checked:
        self._parameterNode.SetParameter("inCameraPlaneInteractionHandles","True")
      else:
        self._parameterNode.SetParameter("inCameraPlaneInteractionHandles","False")
    if self.ui.checkSecurityMarginOnMiterBoxCreationCheckBox.checked:
      self._parameterNode.SetParameter("checkSecurityMarginOnMiterBoxCreation","True")
    else:
      self._parameterNode.SetParameter("checkSecurityMarginOnMiterBoxCreation","False")
    # disabled while the guide is visible and shown unchecked, don't save that so the elements come back when the guide is hidden
    if self.ui.fibulaSurgicalGuideElementsVisibleCheckBox.enabled:
      if self.ui.fibulaSurgicalGuideElementsVisibleCheckBox.checked:
        self._parameterNode.SetParameter("fibulaSurgicalGuideElementsVisible","True")
      else:
        self._parameterNode.SetParameter("fibulaSurgicalGuideElementsVisible","False")
    if self.ui.fibulaSurgicalGuideVisibleCheckBox.checked:
      self._parameterNode.SetParameter("fibulaSurgicalGuideVisible","True")
    else:
      self._parameterNode.SetParameter("fibulaSurgicalGuideVisible","False")
    # disabled while the guide is visible and shown unchecked, don't save that so the elements come back when the guide is hidden
    if self.ui.mandibleSurgicalGuideElementsVisibleCheckBox.enabled:
      if self.ui.mandibleSurgicalGuideElementsVisibleCheckBox.checked:
        self._parameterNode.SetParameter("mandibleSurgicalGuideElementsVisible","True")
      else:
        self._parameterNode.SetParameter("mandibleSurgicalGuideElementsVisible","False")
    if self.ui.mandibleSurgicalGuideVisibleCheckBox.checked:
      self._parameterNode.SetParameter("mandibleSurgicalGuideVisible","True")
    else:
      self._parameterNode.SetParameter("mandibleSurgicalGuideVisible","False")
    if self.ui.useMandibleGuideBasesFromCurvesCheckBox.checked:
      self._parameterNode.SetParameter("useMandibleGuideBasesFromCurves","True")
    else:
      self._parameterNode.SetParameter("useMandibleGuideBasesFromCurves","False")
    if self.ui.generateFibulaPlanesFibulaBonePiecesAndTransformThemToMandibleButton.checkState == qt.Qt.Checked:
      self._parameterNode.SetParameter("updateOnMandiblePlanesMovement","True")
    else:
      self._parameterNode.SetParameter("updateOnMandiblePlanesMovement","False")
    if self.ui.updateFibulaDentalImplantCylindersButton.checkState == qt.Qt.Checked:
      self._parameterNode.SetParameter("updateOnDentalImplantPlanesMovement","True")
    else:
      self._parameterNode.SetParameter("updateOnDentalImplantPlanesMovement","False")
    if self.ui.AISegmentationsCheckBox.checked:
      self._parameterNode.SetParameter("AISegmentations","True")
    else:
      self._parameterNode.SetParameter("AISegmentations","False")
    self.logic.overwriteParameter("AISegmentations")
    if self.ui.dentalImplantsPlanningAndFibulaDrillGuidesCheckBox.checked:
      self._parameterNode.SetParameter("dentalImplantsPlanningAndFibulaDrillGuides","True")
    else:
      self._parameterNode.SetParameter("dentalImplantsPlanningAndFibulaDrillGuides","False")
    if self.ui.customTitaniumPlateDesingCheckBox.checked:
      self._parameterNode.SetParameter("customTitaniumPlateDesing","True")
    else:
      self._parameterNode.SetParameter("customTitaniumPlateDesing","False")
    if self.ui.makeAllDentalImplanCylindersParallelCheckBox.checked:
      self._parameterNode.SetParameter("makeAllDentalImplanCylindersParallel","True")
    else:
      self._parameterNode.SetParameter("makeAllDentalImplanCylindersParallel","False")

    # disabled while the plan is locked and shown unchecked, don't save that
    if self.ui.showFibulaSegmentsLengthsCheckBox.enabled:
      if self.ui.showFibulaSegmentsLengthsCheckBox.checked:
        self._parameterNode.SetParameter("showFibulaSegmentsLengths", "True")
      else:
        self._parameterNode.SetParameter("showFibulaSegmentsLengths", "False")
    if self.ui.showOriginalMandibleCheckBox.checked:
      self._parameterNode.SetParameter("showOriginalMandible", "True")
    else:
      self._parameterNode.SetParameter("showOriginalMandible", "False")
    if self.ui.orientation3DCubeCheckBox.checked:
      self._parameterNode.SetParameter("displayOrientation3DCube", "True")
    else:
      self._parameterNode.SetParameter("displayOrientation3DCube", "False")

    self._parameterNode.SetParameter("lightingInterpolationMethod", self.ui.lightingInterpolationMethodComboBox.currentText)
    self._parameterNode.SetParameter("lightingMode", self.ui.lightingModeComboBox.currentText)
    self._parameterNode.SetParameter("booleanOperationsBackend", self.ui.booleanOperationsBackendComboBox.currentText)
    self.logic.overwriteParameter("booleanOperationsBackend")

    self._parameterNode.EndModify(wasModified)

  def onRestoreDefaultSettingsButton(self):
    """
    Execute function to restore default parameters
    """
    self.logic.restoreDefaultParameters()

  def onOverwriteDefaultSettingsButton(self):
    """
    Execute function to overwrite default parameters
    """
    self.logic.overwriteDefaultParameters()

  def onEmailBugReportButton(self):
    """
    Execute function to start an email client with an email draft about a bug
    """
    send2 = ".".join("bone reconstruction planner+bug report@gmail com".split(" "))
    self.logic.prepareSendEmailOnWebBrowser(
      emailVariable = send2,
      subjectVariable = "[WRITE BUG TITLE]",
      bodyVariable = "Please describe the bug you found here." + "\n\n" + "Please attach the error log file here." 
    )

  def onEmailFeatureRequestButton(self):
    """
    Execute function to start an email client with an email draft requesting a feature
    """
    send2 = ".".join("bone reconstruction planner+feature request@gmail com".split(" "))
    self.logic.prepareSendEmailOnWebBrowser(
      emailVariable = send2,
      subjectVariable = "[WRITE FEATURE REQUEST TITLE]",
      bodyVariable = "Please describe the new feature you'd like here." 
    )
  
  def onOpenDocumentationButton(self):
    """
    Execute function to open the online BoneReconstructionPlanner documentation using a web-browser 
    """
    self.logic.openDocumentationOnWebBrowser()
  
  def onFixCutGoesThroughTheMandibleTwiceCheckBox(self):
    """
    Function to remember the checkbox was changed, and to update the parameterNode as usual 
    """
    # TODO this should use the updateParameterNodeFromGUI function
    if self._parameterNode is None or self._updatingGUIFromParameterNode:
      return

    wasModified = self._parameterNode.StartModify()
    if self.ui.fixCutGoesThroughTheMandibleTwiceCheckBox.checked:
      self._parameterNode.SetParameter("fixCutGoesThroughTheMandibleTwice","True")
    else:
      self._parameterNode.SetParameter("fixCutGoesThroughTheMandibleTwice","False")
    self._parameterNode.SetParameter("fixCutGoesThroughTheMandibleTwiceCheckBoxChanged","True")
    self._parameterNode.EndModify(wasModified)
    
  def onAddCutPlaneButton(self):
    """
    Function to start creating a mandible plane
    """
    self.logic.addCutPlane()

  def onRemoveCutPlaneButton(self):
    """
    Function to delete last mandible plane according to mandible curve index decreasing order
    """
    self.logic.removeCutPlane()
  
  def processingLabelShow(self, show):
    """
    Show processing label on the lower left corner of screen
    """
    # TODO: replace this function by using a dialog that is cancellable and that changes the mouse cursor to busy mode
    if not USING_GUI:
      return
    if show:
      self.ui.processingLabel.show()
    else:
      self.ui.processingLabel.hide()
    slicer.app.processEvents()

  def onMakeModelsButton(self):
    """
    Callback function to create bone models from segmentations
    """
    self.logic.makeModels()

  def onGenerateFibulaGuidebaseButton(self):
    """
    Callback function to create the fibula surgical guide base before boolean operations
    """
    self.logic.generateFibulaGuidebase()
  
  def onMakeBooleanOperationsToFibulaSurgicalGuideBaseButton(self):
    """
    Callback function to create the fibula surgical guide
    """
    self.logic.makeBooleanOperationsToFibulaSurgicalGuideBase()
  
  def onCreateDentalImplantCylindersFiducialListButton(self):
    """
    Callback function to create fiducials for dental implant cylinders
    """
    # TODO: remove this function and show the user a markupsSimpleWidget
    self.logic.createDentalImplantCylindersFiducialList()

  def onCreateCylindersFromFiducialListAndNeomandiblePiecesButton(self):
    """
    Callback function to create implant cylinders
    """
    self.logic.createCylindersFromFiducialListAndNeomandiblePieces()

  def onCreateSawBoxesFromFirstAndLastMandiblePlanesButton(self):
    """
    Callback function to create sawBoxes
    """
    self.logic.createSawBoxesFromFirstAndLastMandiblePlanes()

  def onMakeBooleanOperationsToMandibleSurgicalGuideBaseButton(self):
    """
    Callback function to create mandible surgical guide
    """
    self.logic.makeBooleanOperationsToMandibleSurgicalGuideBase()

  def onGenerateFibulaPlanesFibulaBonePiecesAndTransformThemToMandibleButton(self):
    """
    Callback function to execute the main pipeline for virtual surgical planning
    """
    self.logic.onGenerateFibulaPlanesTimerTimeout()
  
  def onHardVSPUpdateButton(self):
    """
    Callback function clean earlier, might be faulty, visualization and execute the main pipeline for virtual surgical planning again
    """
    self.logic.hardVSPUpdate()

  def onInterCondylarBeamIncreaseSizeButton(self):
    """
    Callback function to increase the intercondylar beam size
    """
    self.logic.interCondylarBeamSizeChange(positive = True)
  
  def onInterCondylarBeamDecreaseSizeButton(self):
    """
    Callback function to decrease the intercondylar beam size
    """
    self.logic.interCondylarBeamSizeChange(positive = False)

  def onFibulaSurgicalGuideBaseAboutToBeRemoved(self, node):
    """
    When the current node is removed the selector selects a neighboring model, which would become the fibula
    guide base and get the fibula normalization without being chosen by the user. Select "None" instead
    """
    if (node is not None) and (node == self.ui.fibulaSurgicalGuideBaseSelector.currentNode()):
      self.ui.fibulaSurgicalGuideBaseSelector.setCurrentNode(None)

  def onFibulaNormalizationTransformButton(self,checked):
    """
    Callback function to avoid GUI modification of VSP parameters
    """
    self.logic.updateNormalizationFibulaLineTransform(checked)
  
  def onLockVSPButton(self,checked):
    """
    Callback function to avoid GUI modification of VSP parameters
    """
    self.logic.lockVSP(checked)

  def onPlayVSPAnimationButton(self, checked):
    """
    Callback function to play or stop the Virtual Surgical Plan animation
    """
    if checked:
      self.playVirtualSurgicalPlanAnimation()
    else:
      self.stopVirtualSurgicalPlanAnimation()

  def playVirtualSurgicalPlanAnimation(self):
    """
    Play the Virtual Surgical Plan animation
    """
    if not self.vspAnimation.play():
      self.onVSPAnimationStateChanged(False)

  def stopVirtualSurgicalPlanAnimation(self):
    """
    Stop the Virtual Surgical Plan animation and restore its initial state
    """
    self.vspAnimation.stop(restore = True)

  def onExportVSPAnimationButton(self):
    """
    Callback function to export the Virtual Surgical Plan animation as a mp4 video
    """
    if self.vspAnimation.playing:
      self.vspAnimation.stop(restore = True)
    defaultVideoFilePath = os.path.join(slicer.app.defaultScenePath, "VirtualSurgicalPlanAnimation.mp4")
    videoFilePath = qt.QFileDialog.getSaveFileName(
      slicer.util.mainWindow(),
      "Export Virtual Surgical Plan animation",
      defaultVideoFilePath,
      "MP4 video (*.mp4)"
    )
    if videoFilePath == "":
      return
    if not videoFilePath.lower().endswith(".mp4"):
      videoFilePath = videoFilePath + ".mp4"
    self.vspAnimation.exportVideo(videoFilePath)

  def onExportSurgicalGuidesAndNeomandibleAsSTLFilesButton(self):
    """
    Callback function to export the latest fibula surgical guide, mandible surgical guide and neomandible
    as STL files (the format used by 3D printers) to a folder chosen by the user
    """
    if (self.vspAnimation is not None) and self.vspAnimation.playing:
      self.vspAnimation.stop(restore = True)

    folderPath = qt.QFileDialog.getExistingDirectory(
      slicer.util.mainWindow(),
      "Export surgical guides and neomandible as STL files",
      slicer.app.defaultScenePath
    )
    if folderPath == "":
      return

    latestSurgicalGuidesAndNeomandibleModels = self.logic.getLatestSurgicalGuidesAndNeomandibleModels()
    stlFilePathsToOverwriteList = [
      self.logic.getSTLFilePathOfModelInFolder(model, folderPath)
      for description, model in latestSurgicalGuidesAndNeomandibleModels
      if model is not None
    ]
    stlFilePathsToOverwriteList = [
      stlFilePath for stlFilePath in stlFilePathsToOverwriteList if os.path.exists(stlFilePath)
    ]
    if len(stlFilePathsToOverwriteList) > 0:
      overwriteAccepted = slicer.util.confirmOkCancelDisplay(
        "These files already exist and will be overwritten:\n" +
        "\n".join(os.path.basename(stlFilePath) for stlFilePath in stlFilePathsToOverwriteList),
        windowTitle="Overwrite STL files"
      )
      if not overwriteAccepted:
        return

    with slicer.util.tryWithErrorDisplay("Failed to export the STL files.", waitCursor=True):
      exportedSTLFilePathsList = self.logic.exportLatestSurgicalGuidesAndNeomandibleAsSTLFilesToFolder(folderPath)

    exportResultText = (
      "Exported to " + folderPath + ":\n" +
      "\n".join(os.path.basename(stlFilePath) for stlFilePath in exportedSTLFilePathsList)
    )
    notCreatedDescriptionsList = [
      description for description, model in latestSurgicalGuidesAndNeomandibleModels if model is None
    ]
    if len(notCreatedDescriptionsList) > 0:
      exportResultText += "\n\nNot created yet, so not exported: " + ", ".join(notCreatedDescriptionsList)
    slicer.util.infoDisplay(exportResultText, windowTitle="STL files exported")

  def updateExportSurgicalGuidesAndNeomandibleButtonEnabledStateAndToolTip(self):
    """
    Enable the export button if at least one of the surgical guides or the neomandible exists
    and name the ones that are not created yet on its tooltip
    """
    latestSurgicalGuidesAndNeomandibleModels = self.logic.getLatestSurgicalGuidesAndNeomandibleModels()
    notCreatedDescriptionsList = [
      description for description, model in latestSurgicalGuidesAndNeomandibleModels if model is None
    ]
    button = self.ui.exportSurgicalGuidesAndNeomandibleAsSTLFilesButton
    button.enabled = len(notCreatedDescriptionsList) < len(latestSurgicalGuidesAndNeomandibleModels)
    if not button.enabled:
      button.toolTip = "Create a surgical guide or the neomandible to enable this feature"
      return
    # the tooltip is set at once because Slicer may give it back as rich text (e.g. wrapped in <p>)
    toolTip = (
      "Export the latest fibula surgical guide, mandible surgical guide and neomandible as STL files for 3D printing"
    )
    if len(notCreatedDescriptionsList) > 0:
      toolTip += " (not created yet: " + ", ".join(notCreatedDescriptionsList) + ")"
    button.toolTip = toolTip

  def onSavePlanButton(self):
    """
    Callback function to save the whole scene (i.e. the plan) as a .mrb file chosen by the user
    """
    self.askPlanFilePathAndSavePlan()

  def onLoadPlanButton(self):
    """
    Callback function to close the current scene and load a plan saved as a .mrb file chosen by the user.
    If the current scene has unsaved changes the user is asked to save them first.
    """
    planFilePath = qt.QFileDialog.getOpenFileName(
      slicer.util.mainWindow(),
      "Load plan",
      self.getFolderOfLastPlanFileOrDefaultScenePath(),
      "Slicer scene (*.mrb *.mrml)"
    )
    if planFilePath == "":
      return
    if not self.askToSavePlanBeforeClosingTheScene():
      return
    with slicer.util.tryWithErrorDisplay("Failed to load the plan.", waitCursor=True):
      self.loadPlanFromFile(planFilePath)

  def getFolderOfLastPlanFileOrDefaultScenePath(self):
    """
    Folder of the plan file last saved or loaded, the default scene folder of Slicer if there is none
    """
    if self.planFilePathOfLastSaveOrLoad != "":
      return os.path.dirname(self.planFilePathOfLastSaveOrLoad)
    return slicer.app.defaultScenePath

  def getSuggestedPlanFilePathForSaving(self):
    """
    Next version of the plan file last saved or loaded (e.g. "case_v03.mrb" gives "case_v04.mrb"),
    so that the saved versions of the plan are kept, as the README suggests.
    Without one, "BRP_Case_v01.mrb" in the default scene folder of Slicer.
    """
    lastPlanFilePath = self.planFilePathOfLastSaveOrLoad
    if lastPlanFilePath == "":
      # e.g. the scene was saved as a .mrb file with the "Save" dialog of Slicer
      sceneURL = slicer.mrmlScene.GetURL()
      if sceneURL and sceneURL.lower().endswith(".mrb") and os.path.exists(sceneURL):
        lastPlanFilePath = sceneURL
    if lastPlanFilePath != "":
      return self.logic.getNextVersionOfPlanFilePath(lastPlanFilePath)
    defaultPlanFilePath = os.path.join(slicer.app.defaultScenePath, "BRP_Case_v01.mrb")
    if not os.path.exists(defaultPlanFilePath):
      return defaultPlanFilePath
    return self.logic.getNextVersionOfPlanFilePath(defaultPlanFilePath)

  def askPlanFilePathAndSavePlan(self):
    """
    Ask the user where to save the plan, suggesting its next version, and save it.
    Returns True if the plan was saved.
    """
    planFilePath = qt.QFileDialog.getSaveFileName(
      slicer.util.mainWindow(),
      "Save plan",
      self.getSuggestedPlanFilePathForSaving(),
      "Medical Reality Bundle (*.mrb)"
    )
    if planFilePath == "":
      return False
    if not planFilePath.lower().endswith(".mrb"):
      planFilePath = planFilePath + ".mrb"
      # the file dialog only asked about overwriting the file name without the extension
      if os.path.exists(planFilePath):
        overwriteAccepted = slicer.util.confirmOkCancelDisplay(
          "This file already exists and will be overwritten:\n" + os.path.basename(planFilePath),
          windowTitle="Overwrite plan file"
        )
        if not overwriteAccepted:
          return False

    with slicer.util.tryWithErrorDisplay("Failed to save the plan.", waitCursor=True):
      self.savePlanToFile(planFilePath)
      return True
    return False

  def savePlanToFile(self, planFilePath):
    """
    Save the whole scene (i.e. the plan) as a .mrb file and remember its path to suggest its next version
    """
    # the animation changes the visibility and transforms of the plan objects, save the plan as it is without it
    if (self.vspAnimation is not None) and self.vspAnimation.playing:
      self.vspAnimation.stop(restore = True)
    self.logic.savePlanToFile(planFilePath)
    self.planFilePathOfLastSaveOrLoad = planFilePath
    slicer.util.showStatusMessage("Plan saved to " + planFilePath, 5000)

  def askToSavePlanBeforeClosingTheScene(self):
    """
    If closing the scene would lose unsaved changes, ask the user to save the plan, discard the changes or cancel.
    Returns True if the scene can be closed.
    """
    modifiedNodesList = self.logic.getModifiedNodesThatWouldBeLostByClosingTheScene()
    if len(modifiedNodesList) == 0:
      return True

    # kept as a local variable (not deleted on close) so that clickedButton() can be queried after exec()
    confirmCloseMessageBox = ctk.ctkMessageBox(slicer.util.mainWindow())
    confirmCloseMessageBox.setWindowTitle("Save plan before loading another one?")
    confirmCloseMessageBox.setText(
      "The current scene will be closed to load the plan. Do you want to save it first?"
    )
    discardButton = confirmCloseMessageBox.addButton("Close without saving and load", qt.QMessageBox.AcceptRole)
    saveButton = confirmCloseMessageBox.addButton("Save plan...", qt.QMessageBox.RejectRole)
    confirmCloseMessageBox.addButton(qt.QMessageBox.Cancel)
    confirmCloseMessageBox.setDetailedText(
      "Modified:\n" + "\n".join("- " + (node.GetName() or node.GetID()) for node in modifiedNodesList)
    )
    confirmCloseMessageBox.setIcon(qt.QMessageBox.Question)
    confirmCloseMessageBox.exec()

    # the clicked button identifies the choice, exec() returns an opaque value for custom buttons
    clickedButton = confirmCloseMessageBox.clickedButton()
    if clickedButton == discardButton:
      return True
    if clickedButton == saveButton:
      return self.askPlanFilePathAndSavePlan()
    # Cancel or dialog closed
    return False

  def loadPlanFromFile(self, planFilePath):
    """
    Close the current scene and load the plan saved on planFilePath (a .mrb or .mrml file).
    While this module is shown, the observers of the current plan objects are removed before the scene is closed
    and the ones of the loaded plan objects are added after it is loaded, as if the user left and opened the module.
    """
    moduleIsShown = self.parent.isEntered
    if moduleIsShown:
      self.exit()
    try:
      self.logic.loadPlanFromFileClosingTheCurrentScene(planFilePath)
    finally:
      if moduleIsShown:
        self.enter()
    self.planFilePathOfLastSaveOrLoad = planFilePath

  def onVSPAnimationStateChanged(self, playing):
    """
    Update the animation button according to the animation state
    """
    button = self.ui.playVSPAnimationButton
    wasBlockingSignals = button.blockSignals(True)
    button.checked = playing
    standardPixmap = qt.QStyle.SP_MediaStop if playing else qt.QStyle.SP_MediaPlay
    button.setIcon(button.style().standardIcon(standardPixmap))
    button.blockSignals(wasBlockingSignals)
    self.updateVSPAnimationWidgetsEnabledStateAndToolTips()

  def updateVSPAnimationWidgetsEnabledStateAndToolTips(self):
    """
    Enable the VSP animation widgets only while the plan is locked and set their tooltips accordingly
    """
    lockVSPChecked = (
      self._parameterNode is not None and
      self._parameterNode.GetParameter("lockVSP") == "True"
    )
    playing = self.vspAnimation is not None and self.vspAnimation.playing
    lockVSPToolTip = "Lock the plan to enable this feature"

    self.ui.playVSPAnimationButton.enabled = lockVSPChecked
    if not lockVSPChecked:
      self.ui.playVSPAnimationButton.toolTip = lockVSPToolTip
    elif playing:
      self.ui.playVSPAnimationButton.toolTip = "Stop Virtual Surgical Plan animation"
    else:
      self.ui.playVSPAnimationButton.toolTip = "Play Virtual Surgical Plan animation"

    self.ui.exportVSPAnimationButton.enabled = lockVSPChecked
    if lockVSPChecked:
      self.ui.exportVSPAnimationButton.toolTip = "Export Virtual Surgical Plan animation as a MP4 video"
    else:
      self.ui.exportVSPAnimationButton.toolTip = lockVSPToolTip

    # The animation mode can only be changed while the plan is locked and the animation is not playing
    self.ui.vspAnimationModeComboBox.enabled = lockVSPChecked and not playing
    if lockVSPChecked:
      self.ui.vspAnimationModeComboBox.toolTip = (
        "Virtual Surgical Plan animation mode. Schematic: plain models. Realistic: operating room background, "
        "bone and vessel textures, and head and leg dissections from the CTs"
      )
    else:
      self.ui.vspAnimationModeComboBox.toolTip = lockVSPToolTip

  def onNeomandibleVisibilityButton(self,checked):
    """
    Callback function to avoid GUI modification of VSP parameters
    """
    self.logic.setNeomandibleVisibility(checked)

  def setNeomandibleComponentsVisibility(self, visibility):
    """
    Set visibility of the models the neomandible is made from: the transformed fibula pieces and the resected mandible
    (the intercondylar beam has its own visibility button). The visibility is set on each model, not on their folders,
    so the Virtual Surgical Plan animation can still show them.
    """
    if not USING_GUI:
      return

    neomandibleComponentsList = createListFromFolderName("Transformed Fibula Pieces")
    cutBonesList = createListFromFolderName("Cut Bones")
    if len(cutBonesList) > 0:
      resectedMandible = cutBonesList[-1]
      neomandibleComponentsList.append(resectedMandible)

    for neomandibleComponent in neomandibleComponentsList:
      displayNode = neomandibleComponent.GetDisplayNode()
      if displayNode is not None:
        displayNode.SetVisibility(visibility)

  def setInterCondylarBeamWidgetsEnabled(self, enabled):
    """
    Enable the widgets that modify the intercondylar beam (it is a component of the neomandible)
    """
    interCondylarBeamWidgetsList = [
      self.ui.interCondylarBeamLinePlaceWidget,
      self.ui.interCondylarBeamIncreaseSizeButton,
      self.ui.interCondylarBeamDecreaseSizeButton,
    ]
    for widget in interCondylarBeamWidgetsList:
      widget.enabled = enabled

  def setBiggerSawBoxesInteractionHandlesVisibility(self, visibility):
    """
    Set bigger sawBoxes interactive handles visibility
    """
    if not USING_GUI:
      return
    
    sawBoxesPlanesList = createListFromFolderName("sawBoxes Planes")

    for i in range(len(sawBoxesPlanesList)):
      displayNode = sawBoxesPlanesList[i].GetDisplayNode()
      displayNode.SetHandlesInteractive(visibility)

  def setMandiblePlanesVisibility(self, visibility):
    """
    Set mandible planes visibility
    """
    if not USING_GUI:
      return
    
    mandibularPlanesList = createListFromFolderName("Mandibular planes")

    for i in range(len(mandibularPlanesList)):
      displayNode = mandibularPlanesList[i].GetDisplayNode()
      displayNode.SetVisibility(visibility)

  def setMarkupControlPointsVisibility(self, markupsNode, visibility):
    """
    Set visibility of all control points in a markupNode. Does not affect rendering of interpolating lines.
    """
    if not USING_GUI:
      return
    
    if markupsNode is not None:
      for i in range(markupsNode.GetNumberOfControlPoints()):
        markupsNode.SetNthControlPointVisibility(i, visibility)
  
  def setInterCondylarBeamVisibility(self, visibility):
    """
    Set visibility of intercondylar beam model
    """
    if not USING_GUI:
      return
    
    interCondylarBeamBox = self._parameterNode.GetNodeReference("interCondylarBeamBox")

    if interCondylarBeamBox is not None:
      displayNode = interCondylarBeamBox.GetDisplayNode()
      displayNode.SetVisibility(visibility)

  def showInputModelsAsNonDecimated(self, nonDecimated):
    """
    Set visibility of fibula surgical guide elements
    """
    if not USING_GUI:
      return
    
    showOriginalMandibleChecked = self._parameterNode.GetParameter("showOriginalMandible") == "True"
    includeVesselsOnPlanChecked = self._parameterNode.GetParameter("includeVesselsOnPlan") == "True"

    nonDecimatedFibulaModelNode = self._parameterNode.GetNodeReference("fibulaModelNode")
    decimatedFibulaModelNode = self._parameterNode.GetNodeReference("decimatedFibulaModelNode")
    nonDecimatedMandibleModelNode = self._parameterNode.GetNodeReference("mandibleModelNode")
    decimatedMandibleModelNode = self._parameterNode.GetNodeReference("decimatedMandibleModelNode")
    nonDecimatedVesselsModelNode = self._parameterNode.GetNodeReference("vesselsModelNode")
    decimatedVesselsModelNode = self._parameterNode.GetNodeReference("decimatedVesselsModelNode")

    if not (
      nonDecimatedFibulaModelNode and 
      decimatedFibulaModelNode and 
      nonDecimatedMandibleModelNode and 
      decimatedMandibleModelNode
    ):
      return
    
    if nonDecimated:
      nonDecimatedFibulaModelDisplayNode = nonDecimatedFibulaModelNode.GetDisplayNode()
      decimatedFibulaModelDisplayNode = decimatedFibulaModelNode.GetDisplayNode()
      nonDecimatedFibulaModelDisplayNode.SetVisibility(True)
      decimatedFibulaModelDisplayNode.SetVisibility(False)

      nonDecimatedMandibleModelDisplayNode =  nonDecimatedMandibleModelNode.GetDisplayNode()
      decimatedMandibleModelDisplayNode = decimatedMandibleModelNode.GetDisplayNode()
      nonDecimatedMandibleModelDisplayNode.SetVisibility(True and showOriginalMandibleChecked)
      decimatedMandibleModelDisplayNode.SetVisibility(False)

      if nonDecimatedVesselsModelNode and decimatedVesselsModelNode:
        nonDecimatedVesselsModelDisplayNode = nonDecimatedVesselsModelNode.GetDisplayNode()
        decimatedVesselsModelDisplayNode = decimatedVesselsModelNode.GetDisplayNode()
        nonDecimatedVesselsModelDisplayNode.SetVisibility(True and includeVesselsOnPlanChecked)
        decimatedVesselsModelDisplayNode.SetVisibility(False)
      
    else:
      nonDecimatedFibulaModelDisplayNode = nonDecimatedFibulaModelNode.GetDisplayNode()
      decimatedFibulaModelDisplayNode = decimatedFibulaModelNode.GetDisplayNode()
      nonDecimatedFibulaModelDisplayNode.SetVisibility(False)
      decimatedFibulaModelDisplayNode.SetVisibility(True)

      nonDecimatedMandibleModelDisplayNode =  nonDecimatedMandibleModelNode.GetDisplayNode()
      decimatedMandibleModelDisplayNode = decimatedMandibleModelNode.GetDisplayNode()
      nonDecimatedMandibleModelDisplayNode.SetVisibility(False)
      decimatedMandibleModelDisplayNode.SetVisibility(True and showOriginalMandibleChecked)

      if nonDecimatedVesselsModelNode and decimatedVesselsModelNode:
        nonDecimatedVesselsModelDisplayNode = nonDecimatedVesselsModelNode.GetDisplayNode()
        decimatedVesselsModelDisplayNode = decimatedVesselsModelNode.GetDisplayNode()
        nonDecimatedVesselsModelDisplayNode.SetVisibility(False)
        decimatedVesselsModelDisplayNode.SetVisibility(True and includeVesselsOnPlanChecked)
    
    # and since the other models are created from them (e.g. dynamic modeler ones), they share the current visibility mode
    # after planning update
  
  def setFibulaGuideBaseElementsVisibility(self, visibility):
    """
    Set visibility of fibula surgical guide elements
    """
    if not USING_GUI:
      return
    
    fibulaSurgicalGuideBase = self._parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel")
    
    if fibulaSurgicalGuideBase is not None:
      fibulaSurgicalGuideBase.GetDisplayNode().SetVisibility(visibility)

    folderNames = [
      "previewMiterBoxes Models",
      "Fibula Cylinders Models",
      "fibulaTextLabels Models"
    ]

    for folderName in folderNames:
      folderItem = getFolder(folderName)
      setFolderItemVisibility(folderItem, visibility)

  def setOriginalAndTranslatedVesselsVisibility(self, visibility):
    """
    Set visibility of original and translated vessels
    """
    if not USING_GUI:
      return
    
    vesselsModel = self.logic.getCurrentVesselsModel()
    
    if vesselsModel is not None:
      vesselsModel.GetDisplayNode().SetVisibility(visibility)
    
    folderNames = [
      "Cut Vessels",
      "Transformed Vessels Pieces"
    ]

    for folderName in folderNames:
      folderItem = getFolder(folderName)
      setFolderItemVisibility(folderItem, visibility)

  def setFibulaSurgicalGuideVisibility(self, visibility):
    """
    Set visibility of fibula surgical guide
    """
    if not USING_GUI:
      return
    
    fibulaSurgicalGuide = self._parameterNode.GetNodeReference("fibulaSurgicalGuidePrototypeModel")

    if fibulaSurgicalGuide is not None:
      fibulaSurgicalGuide.GetDisplayNode().SetVisibility(visibility)

  def setMandibleGuideBaseElementsVisibility(self, visibility):
    """
    Set visibility of mandible surgical guide elements
    """
    if not USING_GUI:
      return

    mandibleSurgicalGuideBase = self._parameterNode.GetNodeReference("mandibleSurgicalGuideBaseModel")

    if mandibleSurgicalGuideBase is not None:
      mandibleSurgicalGuideBase.GetDisplayNode().SetVisibility(visibility)
      mandibleViewNode = slicer.mrmlScene.GetSingletonNode(slicer.MANDIBLE_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
      mandibleSurgicalGuideBase.GetDisplayNode().AddViewNodeID(mandibleViewNode.GetID())
      mandibleSurgicalGuideBase.GetDisplayNode().SetVisibility2D(True)
      moveNodeToFolder(mandibleSurgicalGuideBase, getFolder("BoneReconstructionPlanner"))
      self.logic.setRedSliceForModelsDisplayNodes()
      self.logic.setRedSliceForMarkupsDisplayNodes()

    bothSidesMandibleGuideBaseModel = self._parameterNode.GetNodeReference("bothSidesMandibleGuideBaseModel")
    if bothSidesMandibleGuideBaseModel is not None:
      bothSidesMandibleGuideBaseModel.GetDisplayNode().SetVisibility(visibility)
      mandibleViewNode = slicer.mrmlScene.GetSingletonNode(slicer.MANDIBLE_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
      bothSidesMandibleGuideBaseModel.GetDisplayNode().AddViewNodeID(mandibleViewNode.GetID())
      bothSidesMandibleGuideBaseModel.GetDisplayNode().SetVisibility2D(True)
      moveNodeToFolder(bothSidesMandibleGuideBaseModel, getFolder("BoneReconstructionPlanner"))
      self.logic.setRedSliceForModelsDisplayNodes()
      self.logic.setRedSliceForMarkupsDisplayNodes()

    mandibleBridgeTube = self._parameterNode.GetNodeReference("mandibleBridgeTube")

    if mandibleBridgeTube is not None:
      mandibleBridgeTube.GetDisplayNode().SetVisibility(visibility)

    folderNames = [
      "previewSawBoxes Models",
      "biggerSawBoxes Models",
      "Mandible Cylinders Models",
      "sawBoxes Planes",
      "sawBoxTextLabels Models"
    ]

    for folderName in folderNames:
      folderItem = getFolder(folderName)
      setFolderItemVisibility(folderItem, visibility)

  def setMandibleSurgicalGuideVisibility(self, visibility):
    """
    Set visibility of mandible surgical guide
    """
    if not USING_GUI:
      return

    mandibleSurgicalGuide = self._parameterNode.GetNodeReference("mandibleSurgicalGuidePrototypeModel")

    if mandibleSurgicalGuide is not None:
      mandibleSurgicalGuide.GetDisplayNode().SetVisibility(visibility)

  def setMandiblePlanesInteractionHandlesVisibility(self, visibility):
    """
    Set visibility of mandible planes interactive handles
    """
    if not USING_GUI:
      return
    
    mandibularPlanesList = createListFromFolderName("Mandibular planes")

    for i in range(len(mandibularPlanesList)):
      displayNode = mandibularPlanesList[i].GetDisplayNode()
      displayNode.SetHandlesInteractive(visibility)

  def setMandiblePlanesInCameraPlaneInteractionHandles(self, visibility):
    """
    Set visibility of rotation interactive handles of mandible planes to inPlane only if True
    """
    if not USING_GUI:
      return
    
    mandibularPlanesList = createListFromFolderName("Mandibular planes")

    for i in range(len(mandibularPlanesList)):
      displayNode = mandibularPlanesList[i].GetDisplayNode()
      if visibility:
        x = False
        y = False
        z = False
        inPlane = True
      else:
        x = True
        y = True
        z = True
        inPlane = False
      displayNode.SetRotationHandleComponentVisibility(x,y,z,inPlane)
  
  def setFibulaSegmentsLengthsVisibility(self, visibility):
    """
    Set fibula segment measurement lines visibility.
    Only the lines of the currently selected measurement mode are shown.
    """
    if not USING_GUI:
      return

    fibulaSegmentsMeasurementMode = self._parameterNode.GetParameter("fibulaSegmentsMeasurementMode")

    for mode in slicer.FIBULA_SEGMENTS_MEASUREMENT_MODES:
      modeVisibility = visibility and (mode == fibulaSegmentsMeasurementMode)
      fibulaSegmentsLengthsList = createListFromFolderName("Fibula Segments Lengths %s" % mode)
      for lineNode in fibulaSegmentsLengthsList:
        lineNode.GetDisplayNode().SetVisibility(modeVisibility)

  def onCreate3DModelOfTheReconstructionButton(self):
    """
    Callback to create a 3D model of the neomandible (with or without an intercondylar beam)
    """
    self.logic.create3DModelOfTheReconstruction()

  def setOriginalMandibleVisibility(self, visibility):
    """
    Set original mandible visibility
    """
    if not USING_GUI:
      return
    
    mandibleModelNode = self._parameterNode.GetNodeReference("mandibleModelNode")
    decimatedMandibleModelNode = self._parameterNode.GetNodeReference("decimatedMandibleModelNode")
    
    if (mandibleModelNode is None) and (decimatedMandibleModelNode is None):
      return

    useNonDecimatedModelsForPreviewChecked = self._parameterNode.GetParameter("useNonDecimatedModelsForPreview") == "True"

    mandibleModelDisplayNode = mandibleModelNode.GetDisplayNode()
    decimatedMandibleModelDisplayNode = decimatedMandibleModelNode.GetDisplayNode()

    if useNonDecimatedModelsForPreviewChecked:
      mandibleModelDisplayNode.SetVisibility(visibility)
      decimatedMandibleModelDisplayNode.SetVisibility(False)
    else:
      decimatedMandibleModelDisplayNode.SetVisibility(visibility)
      mandibleModelDisplayNode.SetVisibility(False)

  def onUpdateFibulaDentalImplantCylindersButton(self):
    """
    Callback to update fibula drill guides according to dental implants
    """
    self.logic.onUpdateFibulaDentalImplantsTimerTimeout()

  def onCreatePlateCurveButton(self):
    """
    Callback to create a plate curve
    """
    self.logic.createPlateCurve()

  def onCreateCustomPlateButton(self):
    """
    Callback to create a custom plate
    """
    self.logic.createCustomPlate()

#
# BoneReconstructionPlannerLogic
#

class BoneReconstructionPlannerLogic(ScriptedLoadableModuleLogic):
  """This class should implement all the actual
  computation done by your module.  The interface
  should be such that other python code can import
  this class and make use of the functionality without
  requiring an instance of the Widget.
  Uses ScriptedLoadableModuleLogic base class, available at:
  https://github.com/Slicer/Slicer/blob/master/Base/Python/slicer/ScriptedLoadableModule.py
  """

  def __init__(self):
    """
    Called when the logic class is instantiated. Can be used for initializing member variables.
    """
    ScriptedLoadableModuleLogic.__init__(self)
    self.mandibleToFibulaRegistrationTransformMatricesList = []
    self.mandiblePlaneObserversAndNodeIDList = []
    self.sawBoxPlaneObserversPlaneNodeIDAndTransformIDList = []
    self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList = []
    self.fibulaLineInstructionsEventsObserversList = []
    self.mandibularCurveInstructionsEventsObserversList = []
    self.resectedMandibleAndObserver = []
    self.planeNodeAndObserver = []
    self.mandiblePlanePlacementObserversList = []
    self.colorIndexBeforeAndOfMandiblePlaneBeingPlaced = []
    # self.mandibleCurveModifiedObserver = 0 # TODO: could be implemented on the future
    self.interCondylarBeamLineControlPointDefinedObserver = 0
    self.interCondylarBeamLineControlPointEndInteractionObserver = 0
    self.interCondylarBeamLineControlPointRemovedObserver = 0
    self.mandibleBridgeCurveControlPointDefinedObserver = 0
    self.mandibleBridgeCurveControlPointEndInteractionObserver = 0
    self.mandibleBridgeCurveControlPointRemovedObserver = 0
    self.miterBoxDirectionLineControlPointDefinedObserver = 0
    self.miterBoxDirectionLineControlPointEndInteractionObserver = 0
    self.miterBoxDirectionLineControlPointRemovedObserver = 0
    self.fibulaLineControlPointEndInteractionObserver = 0
    self.fibulaLineControlPointRemovedObserver = 0
    self.fibulaLineControlPointDefinedObserver = 0
    self.fibulaFiducialListControlPointDefinedObserver = 0
    self.fibulaFiducialListControlPointEndInteractionObserver = 0
    self.fibulaFiducialListControlPointRemovedObserver = 0
    self.mandibleFiducialListControlPointDefinedObserver = 0
    self.mandibleFiducialListControlPointEndInteractionObserver = 0
    self.mandibleFiducialListControlPointRemovedObserver = 0
    self.leftSideMandibleGuideBaseCurveControlPointDefinedObserver = 0
    self.leftSideMandibleGuideBaseCurveControlPointEndInteractionObserver = 0
    self.leftSideMandibleGuideBaseCurveControlPointRemovedObserver = 0
    self.rightSideMandibleGuideBaseCurveControlPointDefinedObserver = 0
    self.rightSideMandibleGuideBaseCurveControlPointEndInteractionObserver = 0
    self.rightSideMandibleGuideBaseCurveControlPointRemovedObserver = 0
    self.generateFibulaPlanesTimer = qt.QTimer()
    self.generateFibulaPlanesTimer.setInterval(300)
    self.generateFibulaPlanesTimer.setSingleShot(True)
    self.generateFibulaPlanesTimer.connect('timeout()', self.onGenerateFibulaPlanesTimerTimeout)
    self.updateFibuladentalImplantsTimer = qt.QTimer()
    self.updateFibuladentalImplantsTimer.setInterval(150)
    self.updateFibuladentalImplantsTimer.setSingleShot(True)
    self.updateFibuladentalImplantsTimer.connect('timeout()', self.onUpdateFibulaDentalImplantsTimerTimeout)
    # the margin makes each guide base update take seconds, so wait for the spinboxes to settle
    self.updateMandibleGuideBasesTimer = qt.QTimer()
    self.updateMandibleGuideBasesTimer.setInterval(500)
    self.updateMandibleGuideBasesTimer.setSingleShot(True)
    self.updateMandibleGuideBasesTimer.connect('timeout()', self.onUpdateMandibleGuideBasesTimerTimeout)

  def setDefaultParameters(self, parameterNode):
    """
    Initialize parameter node with default settings.
    Parameters the parameter node already has (e.g. of a loaded plan) are kept, even if the settings are empty
    (e.g. on a fresh install).
    """
    # plans saved before the mandible guide bases domain could be chosen extruded their guide bases from curves,
    #   showing the default domain would hide that their guide bases were not made with it
    if (
      not parameterNode.HasParameter("mandibleGuideBasesDomain") and (
        parameterNode.GetNodeReference("leftSideMandibleGuideBaseModel") is not None or
        parameterNode.GetNodeReference("rightSideMandibleGuideBaseModel") is not None
      )
    ):
      wp(parameterNode, "mandibleGuideBasesDomain", "Triangles")

    defaultParametersDict = readDefaultParameters()
    for parameterName, parameterValue in defaultParametersDict.items():
      valueFromSettings = rs(parameterName)
      if valueFromSettings is None:
        valueFromSettings = str(parameterValue)
        ws(parameterName, valueFromSettings)
      if not parameterNode.HasParameter(parameterName):
        wp(parameterNode, parameterName, valueFromSettings)

  def isFolderOfPristinePlan(self, folderID):
    """
    True if the folder has no nodes other than markups without control points and the fibula normalization
    transform (subfolders are allowed), e.g. the BoneReconstructionPlanner folder created when the module
    is opened on an empty scene
    """
    shNode = slicer.mrmlScene.GetSubjectHierarchyNode()
    childIDs = vtk.vtkIdList()
    shNode.GetItemChildren(folderID, childIDs, True)
    for i in range(childIDs.GetNumberOfIds()):
      dataNode = shNode.GetItemDataNode(childIDs.GetId(i))
      # folders own a folder display node once their visibility is set
      if (dataNode is None) or dataNode.IsA("vtkMRMLFolderDisplayNode"):
        continue
      # created by the GUI update of the fibula normalization button
      if dataNode.IsA("vtkMRMLLinearTransformNode") and (dataNode.GetName() == "FibulaNormalizationTransform"):
        continue
      if (not dataNode.IsA("vtkMRMLMarkupsNode")) or (dataNode.GetNumberOfControlPoints() > 0):
        return False
    return True

  def removePristinePlanFolderIfUnreferenced(self, pristinePlanFolderID):
    """
    Remove the folder of the pristine plan created when the module was opened if, after a scene import,
    the parameter node references the nodes of the imported plan instead
    """
    if not pristinePlanFolderID or not self.isFolderOfPristinePlan(pristinePlanFolderID):
      return
    parameterNode = self.getParameterNode()
    pristinePlanReferenceRoles = [
      "mandibleCurve",
      "fibulaLine",
      "interCondylarBeamLine",
      "miterBoxDirectionLine",
      "fibulaFiducialList",
      "mandibleFiducialList",
      "mandibleBridgeCurve",
      "leftSideMandibleGuideBaseCurve",
      "rightSideMandibleGuideBaseCurve",
      "fibulaNormalizationTransformNode"
    ]
    referencedNodeIDs = [parameterNode.GetNodeReferenceID(referenceRole) for referenceRole in pristinePlanReferenceRoles]
    shNode = slicer.mrmlScene.GetSubjectHierarchyNode()
    childIDs = vtk.vtkIdList()
    shNode.GetItemChildren(pristinePlanFolderID, childIDs, True)
    for i in range(childIDs.GetNumberOfIds()):
      dataNode = shNode.GetItemDataNode(childIDs.GetId(i))
      if (dataNode is not None) and (dataNode.GetID() in referencedNodeIDs):
        # the imported scene had no plan, so the pristine plan is still in use
        return
    # removes the empty markups and the subfolders too
    shNode.RemoveItem(pristinePlanFolderID)

  def restoreDefaultParameters(self):
    """
    Restore parameterNode and settings to default parameters from the defaultParameters.json
    """
    defaultParametersDict = readDefaultParameters()
    parameterNode = self.getParameterNode()
    for parameterName, parameterValue in defaultParametersDict.items():
      ws(parameterName, parameterValue)
      wp(parameterNode, parameterName, parameterValue)

  def overwriteDefaultParameters(self):
    """
    Overwrite default settings to current values on the parameterNode
    """
    defaultParametersDict = readDefaultParameters()
    parameterNode = self.getParameterNode()
    for parameterName in defaultParametersDict.keys():
      valueFromParameterNode = rp(parameterNode, parameterName)
      ws(parameterName, valueFromParameterNode)
  
  def overwriteParameter(self, parameterName):
    """
    Overwrite default setting to current value on the parameterNode
    """
    parameterNode = self.getParameterNode()
    valueFromParameterNode = rp(parameterNode, parameterName)
    ws(parameterName, valueFromParameterNode)

  @saveExecutedMethodWithTelemetry
  def prepareSendEmailOnWebBrowser(self, emailVariable, subjectVariable, bodyVariable, ccVariable="", bccVariable=""):
    parsedBodyVariable = bodyVariable.replace(" ", "%20").replace("\n", "%0D%0A")
    #
    prepareEmailString = (
      f'mailto:{emailVariable}?'
      f'subject={subjectVariable}&'
      f'body={parsedBodyVariable}'
    )
    #
    if ccVariable != "":
      prepareEmailString += f'&cc={ccVariable}'
    #
    if bccVariable != "":
      prepareEmailString += f'&bcc={bccVariable}'
    #
    prepareEmailUrl = qt.QUrl(prepareEmailString)
    #
    # Open email client
    qt.QDesktopServices.openUrl(prepareEmailUrl)
  
  @saveExecutedMethodWithTelemetry
  def openDocumentationOnWebBrowser(self):
    documentationUrl = qt.QUrl("https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner#table-of-contents")
    qt.QDesktopServices.openUrl(documentationUrl)
  
  @vtk.calldata_type(vtk.VTK_LONG)
  def onShNodeModified(self, caller, event, callData):
    shNode = slicer.mrmlScene.GetSubjectHierarchyNode()
    shItemIDModified = callData
    
    #if shNode.GetItemByName("Mandibular planes 2"):
    #  return

    validFolderIDs = [
      shNode.GetItemByName("Mandibular planes"),
      shNode.GetItemByName("Cut Bones"),
      shNode.GetItemByName("Transformed Fibula Pieces")
    ]

    if shItemIDModified in validFolderIDs:
      self.setPlanningInformativeText()
  
  def setPlanningInformativeText(self, sourceNode=None, event=None, callData=None):
    """
    Set informative text for the user during the planning
    """
    # abort until new BRP version supports it fully
    return

    if not USING_GUI:
      return
    
    parameterNode = self.getParameterNode()
    
    fibulaSegmentation = parameterNode.GetNodeReference("fibulaSegmentation")
    mandibularSegmentation = parameterNode.GetNodeReference("mandibularSegmentation")
    fibulaModel = self.getCurrentFibulaModel()
    mandibleModel = self.getCurrentMandibleModel()
    mandibularCurve = self.getMandibularCurve()
    fibulaLine = self.getFibulaLine()
    mandibleReconstructionModel = parameterNode.GetNodeReference("mandibleReconstructionModel")

    virtualPlanWasSuccessfulFlag = parameterNode.GetParameter("virtualPlanWasSuccessful") == "True"
    lockVSPChecked = parameterNode.GetParameter("lockVSP") == "True"
    virtualPlanFailedDueToCutGoesThroughMandibleTwiceChecked = (
      parameterNode.GetParameter("virtualPlanFailedDueToCutGoesThroughMandibleTwice") == "True"
    )
    
    numberOfMandiblePlanes = len(createListFromFolderName("Mandibular planes"))

    numberOfCutBones = len(createListFromFolderName("Cut Bones"))
    numberOfTransformedFibulaPieces = len(createListFromFolderName("Transformed Fibula Pieces"))
    numberOfCutBonesValid = numberOfCutBones == numberOfMandiblePlanes
    numberOfTransformedFibulaPiecesValid = numberOfTransformedFibulaPieces == (numberOfMandiblePlanes - 1)
    virtualPlanResultsExist = (numberOfCutBones >= 2) and (numberOfTransformedFibulaPieces >= 1)
    virtualPlanResultsAreValid = numberOfCutBonesValid and numberOfTransformedFibulaPiecesValid
    

    # I'm not sure if this variable is robust
    probablyNeedsFixCutGoesThroughTheMandibleTwice = False
    if numberOfCutBones >= 2:
      # numberOfComponentsOfResectedMandible is not a good measurement because there could be small floating 
      #   islands cut that change the count
      resectedMandibleModel = createListFromFolderName("Cut Bones")[-1]
      if resectedMandibleModel:
        if resectedMandibleModel.GetPolyData():
          if resectedMandibleModel.GetPolyData().GetNumberOfPoints() > 0:
            numberOfComponentsOfResectedMandible = countComponentsInPolyData(
              resectedMandibleModel.GetPolyData()
            )
            kindOfMandibleResection = parameterNode.GetParameter("kindOfMandibleResection")
            if kindOfMandibleResection == "Segmental Mandibulectomy":
              probablyNeedsFixCutGoesThroughTheMandibleTwice = numberOfComponentsOfResectedMandible > 4


    # conditions list
    instruction_loadTestData = not fibulaSegmentation and not mandibularSegmentation
    instruction_selectFibulaSegmentation = not fibulaSegmentation
    instruction_selectMandibularSegmentation = not mandibularSegmentation
    finishedSelectingSegmentations = fibulaSegmentation and mandibularSegmentation
    instruction_selectDonorLeg = finishedSelectingSegmentations and (not fibulaModel and not mandibleModel)
    instruction_createBoneModels = finishedSelectingSegmentations and (not fibulaModel and not mandibleModel)
    finishedCreatingBoneModels = fibulaModel and mandibleModel
    instruction_verifyMandibularCurvePoints = finishedCreatingBoneModels and (mandibularCurve.GetNumberOfControlPoints() < 2)
    instruction_verifyFibulaLinePoints = finishedCreatingBoneModels and (fibulaLine.GetNumberOfControlPoints() != 2)
    finishedVerifyingMandibularCurveAndFibulaLine = (
      finishedCreatingBoneModels and 
      (mandibularCurve.GetNumberOfControlPoints() >= 2) and 
      (fibulaLine.GetNumberOfControlPoints() == 2)
    )
    instruction_addMandiblePlanes = finishedVerifyingMandibularCurveAndFibulaLine and (numberOfMandiblePlanes < 2)
    finishedVirtualPlanComponentsCreation = (
      fibulaModel and 
      mandibleModel and 
      (mandibularCurve.GetNumberOfControlPoints() >= 2) and
      (fibulaLine.GetNumberOfControlPoints() == 2) and
      (numberOfMandiblePlanes >= 2)
    )
    instruction_createFirstPlan = finishedVirtualPlanComponentsCreation and (not virtualPlanResultsExist)
    instruction_virtualPlanFailed = (
      finishedVirtualPlanComponentsCreation and 
      virtualPlanResultsExist and
      (
        (not virtualPlanResultsAreValid) or (not virtualPlanWasSuccessfulFlag)
      )
    )
    instruction_updateVirtualPlan = (
      finishedVirtualPlanComponentsCreation and 
      virtualPlanResultsExist and
      virtualPlanResultsAreValid and
      virtualPlanWasSuccessfulFlag and
      (not lockVSPChecked)
    )
    finishedVirtualPlan = (
      finishedVirtualPlanComponentsCreation and 
      virtualPlanResultsExist and
      virtualPlanResultsAreValid and
      virtualPlanWasSuccessfulFlag
    )
    instruction_lockPlan = finishedVirtualPlan and not lockVSPChecked
    instruction_planLocked = finishedVirtualPlan and lockVSPChecked

    instruction_createNeoMandibleModel = (
      finishedVirtualPlan and
      (not lockVSPChecked)
    )
    instruction_neoMandibleModelSuccessful = (
      finishedVirtualPlan and
      (not lockVSPChecked) and
      mandibleReconstructionModel
    )

    instruction_fixCutGoesThroughMandibleTwice = (
      finishedVirtualPlan and
      (not lockVSPChecked) and
      (not virtualPlanFailedDueToCutGoesThroughMandibleTwiceChecked) and
      probablyNeedsFixCutGoesThroughTheMandibleTwice
    )

    instructionsDict = {
      "- Please click 'Load test case' if using BRP for the first time.\n": instruction_loadTestData,

      "- Please select the fibula segmentation.\n": instruction_selectFibulaSegmentation,

      "- Please select the mandibular segmentation.\n": instruction_selectMandibularSegmentation,
      
      "- Please select donor leg.\n": instruction_selectDonorLeg,

      "- Please click create bone models.\n": instruction_createBoneModels,
      
      "- Please verify the mandibular curve has at least 2 points.\n": instruction_verifyMandibularCurvePoints,
      
      "- Please verify the fibula line has 2 points.\n": instruction_verifyFibulaLinePoints,
      
      "- Please create at least 2 mandible planes.\n": instruction_addMandiblePlanes,
      
      "- Please move a mandibular plane or click on\n'update virtual plan' to continue with the workflow.\n": instruction_createFirstPlan,
      
      "- Plan failed, please click the reset button next to 'update virtual plan'.\n": instruction_virtualPlanFailed,
      
      "- Plan successful. Keep editing if desired. \n": instruction_updateVirtualPlan,
      
      "- Click on the lock button if finished to avoid accidental modifications of the plan.\n": instruction_lockPlan,

      "- Plan locked. Please unlock if you want to keep editing the plan.\n": instruction_planLocked,
      
      "- You can click 'Create neomandible' to get a 3D printable model and, optionally, " + 
      "you can add an intercondylar beam to it.\n": instruction_createNeoMandibleModel,

      "- Neomandible model created successfully. \n": instruction_neoMandibleModelSuccessful,

      "- Please use 'Fix cut goes through the mandible twice' if needed.\n": instruction_fixCutGoesThroughMandibleTwice
    }

    planningInformativeText = ""
    for instruction, condition in instructionsDict.items():
      if condition:
        planningInformativeText += instruction
        #break
    
    parameterNode.SetParameter(
      "planningInformativeText", planningInformativeText
    )
    return




    # consider using, they look very nice:
    slicer.modules.BoneReconstructionPlannerWidget.ui.mandibleCurvePlaceWidget.setStyleSheet("background-color:red;")
    slicer.modules.BoneReconstructionPlannerWidget.ui.mandibleCurvePlaceWidget.setStyleSheet("background-color:yellow;")
    slicer.modules.BoneReconstructionPlannerWidget.ui.mandibleCurvePlaceWidget.setStyleSheet("background-color:green;")
    slicer.modules.BoneReconstructionPlannerWidget.ui.reconstructionPlanningFrame.setStyleSheet("background-color:lightgreen;")
  
  def setNeomandibleVisibility(self, visibility):
    """
    Set neomandible visibility
    """
    if not USING_GUI:
      return
    
    parameterNode = self.getParameterNode()
    parameterNode.SetParameter("neomandibleVisible", str(visibility))
    
    mandibleReconstructionModel = parameterNode.GetNodeReference("mandibleReconstructionModel")
    
    if mandibleReconstructionModel is not None:
      mandibleReconstructionModel.GetDisplayNode().SetVisibility(visibility)

  def isFibulaSurgicalGuideVisible(self):
    """
    The fibula surgical guide is visible if it exists and its "Guide visible" option is checked.
    While it is visible its elements are hidden and can't be modified.
    """
    parameterNode = self.getParameterNode()
    return (
      (parameterNode.GetParameter("fibulaSurgicalGuideVisible") == "True") and
      (parameterNode.GetNodeReference("fibulaSurgicalGuidePrototypeModel") is not None)
    )

  def isMandibleSurgicalGuideVisible(self):
    """
    The mandible surgical guide is visible if it exists and its "Guide visible" option is checked.
    While it is visible its elements are hidden and can't be modified.
    """
    parameterNode = self.getParameterNode()
    return (
      (parameterNode.GetParameter("mandibleSurgicalGuideVisible") == "True") and
      (parameterNode.GetNodeReference("mandibleSurgicalGuidePrototypeModel") is not None)
    )

  def isNeomandibleVisible(self):
    """
    The neomandible is visible if it exists and its visibility button is checked.
    While it is visible its components (transformed fibula pieces, resected mandible and intercondylar beam)
    are hidden and they, and the virtual surgical plan they come from, can't be modified.
    """
    parameterNode = self.getParameterNode()
    return (
      (parameterNode.GetParameter("neomandibleVisible") == "True") and
      (parameterNode.GetNodeReference("mandibleReconstructionModel") is not None)
    )

  def getMandibularCurve(self, startPlacementMode = False):
    parameterNode = self.getParameterNode()
    mandibularCurve = parameterNode.GetNodeReference("mandibleCurve")
    if mandibularCurve is None:
      mandibularCurve = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsCurveNode", "temp")
      slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(mandibularCurve)
      mandibularCurve.SetAttribute("isMandibleCurve","True")
      moveNodeToFolder(mandibularCurve, getFolder("BoneReconstructionPlanner"))
      mandibularCurve.SetName(slicer.mrmlScene.GetUniqueNameByString("mandibularCurve"))
      parameterNode.SetNodeReferenceID("mandibleCurve",mandibularCurve.GetID())

      displayNode = mandibularCurve.GetDisplayNode()
      displayNode.AddViewNodeID(slicer.MANDIBLE_VIEW_ID)
      self.setRedSliceForMarkupsDisplayNodes()

      # update instructions events
      instructionsEvents = [
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent, 
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent, 
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent
      ]
      self.mandibularCurveInstructionsEventsObserversList = []
      for event in instructionsEvents:
        observer = mandibularCurve.AddObserver(
          event,
          self.setPlanningInformativeText
        )
        self.mandibularCurveInstructionsEventsObserversList.append(observer)

    if startPlacementMode:
      #setup placement
      slicer.modules.markups.logic().SetActiveListID(mandibularCurve)
      interactionNode = slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton")
      interactionNode.SwitchToSinglePlaceMode()
    
    return mandibularCurve

  def getFibulaLine(self, startPlacementMode = False):
    parameterNode = self.getParameterNode()
    fibulaLine = parameterNode.GetNodeReference("fibulaLine")
    if fibulaLine is None:
      fibulaLine = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsLineNode", "temp")
      slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(fibulaLine)
      fibulaLine.SetAttribute("isFibulaLine","True")
      moveNodeToFolder(fibulaLine, getFolder("BoneReconstructionPlanner"))
      fibulaLine.SetName(slicer.mrmlScene.GetUniqueNameByString("fibulaLine"))
      parameterNode.SetNodeReferenceID("fibulaLine",fibulaLine.GetID())

      displayNode = fibulaLine.GetDisplayNode()
      displayNode.AddViewNodeID(slicer.FIBULA_VIEW_ID)
      self.setRedSliceForMarkupsDisplayNodes()

      #connections
      self.fibulaLineControlPointDefinedObserver = fibulaLine.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent,
        self.onFibulaLinePointUpdated
      )
      self.fibulaLineControlPointEndInteractionObserver = fibulaLine.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent,
        self.onFibulaLinePointUpdated
      )
      self.fibulaLineControlPointRemovedObserver = fibulaLine.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent,
        self.onFibulaLinePointUpdated
      )

      # update instructions events
      instructionsEvents = [
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent, 
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent, 
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent
      ]
      self.fibulaLineInstructionsEventsObserversList = []
      for event in instructionsEvents:
        observer = fibulaLine.AddObserver(
          event,
          self.setPlanningInformativeText
        )
        self.fibulaLineInstructionsEventsObserversList.append(observer)

    if startPlacementMode:
      #setup placement
      slicer.modules.markups.logic().SetActiveListID(fibulaLine)
      interactionNode = slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton")
      interactionNode.SwitchToSinglePlaceMode()
    
    return fibulaLine

  def getInterCondylarBeamLine(self, startPlacementMode = False):
    parameterNode = self.getParameterNode()
    interCondylarBeamLine = parameterNode.GetNodeReference("interCondylarBeamLine")
    if interCondylarBeamLine is None:
      interCondylarBeamLine = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsLineNode")
      interCondylarBeamLine.SetName("temp")
      slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(interCondylarBeamLine)
      interCondylarBeamLine.SetAttribute("isInterCondylarBeamLine","True")
      moveNodeToFolder(interCondylarBeamLine, getFolder("BoneReconstructionPlanner"))
      interCondylarBeamLine.SetName(slicer.mrmlScene.GetUniqueNameByString("interCondylarBeamLine"))
      parameterNode.SetNodeReferenceID("interCondylarBeamLine",interCondylarBeamLine.GetID())

      displayNode = interCondylarBeamLine.GetDisplayNode()
      displayNode.AddViewNodeID(slicer.MANDIBLE_VIEW_ID)
      displayNode.SetOccludedVisibility(True)
      self.setRedSliceForMarkupsDisplayNodes()

      #conections
      self.interCondylarBeamLineControlPointDefinedObserver = interCondylarBeamLine.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent,
        self.onInterCondylarLinePointUpdated
      )
      self.interCondylarBeamLineControlPointEndInteractionObserver = interCondylarBeamLine.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent,
        self.onInterCondylarLinePointUpdated
      )
      self.interCondylarBeamLineControlPointRemovedObserver = interCondylarBeamLine.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent,
        self.onInterCondylarLinePointUpdated
      )

    if startPlacementMode:
      #setup placement
      slicer.modules.markups.logic().SetActiveListID(interCondylarBeamLine)
      interactionNode = slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton")
      interactionNode.SwitchToSinglePlaceMode()
    
    return interCondylarBeamLine
  
  def getMiterBoxDirectionLine(self, startPlacementMode = False):
    parameterNode = self.getParameterNode()
    miterBoxDirectionLine = parameterNode.GetNodeReference("miterBoxDirectionLine")
    if miterBoxDirectionLine is None:
      miterBoxDirectionLine = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsLineNode")
      miterBoxDirectionLine.SetName("temp")
      slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(miterBoxDirectionLine)
      miterBoxDirectionLine.SetAttribute("isMiterBoxDirectionLine","True")
      moveNodeToFolder(miterBoxDirectionLine, getFolder("BoneReconstructionPlanner"))
      miterBoxDirectionLine.SetName(slicer.mrmlScene.GetUniqueNameByString("miterBoxDirectionLine"))
      parameterNode.SetNodeReferenceID("miterBoxDirectionLine",miterBoxDirectionLine.GetID())

      displayNode = miterBoxDirectionLine.GetDisplayNode()
      displayNode.AddViewNodeID(slicer.FIBULA_VIEW_ID)
      displayNode.SetOccludedVisibility(True)
      self.setRedSliceForMarkupsDisplayNodes()

      #conections
      self.miterBoxDirectionLineControlPointDefinedObserver = miterBoxDirectionLine.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent,
        self.onMiterBoxDirectionLinePointUpdated
      )
      self.miterBoxDirectionLineControlPointEndInteractionObserver = miterBoxDirectionLine.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent,
        self.onMiterBoxDirectionLinePointUpdated
      )
      self.miterBoxDirectionLineControlPointRemovedObserver = miterBoxDirectionLine.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent,
        self.onMiterBoxDirectionLinePointUpdated
      )

    if startPlacementMode:
      #setup placement
      slicer.modules.markups.logic().SetActiveListID(miterBoxDirectionLine)
      interactionNode = slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton")
      interactionNode.SwitchToSinglePlaceMode()
    
    return miterBoxDirectionLine
  
  def getFibulaFiducials(self, startPlacementMode = False):
    parameterNode = self.getParameterNode()
    fibulaFiducialList = parameterNode.GetNodeReference("fibulaFiducialList")
    if fibulaFiducialList is None:
      fibulaFiducialList = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsFiducialNode")
      fibulaFiducialList.SetName("temp")
      slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(fibulaFiducialList)
      fibulaFiducialList.SetAttribute("isFibulaFiducials","True")
      moveNodeToFolder(fibulaFiducialList, getFolder("BoneReconstructionPlanner"))
      fibulaFiducialList.SetName(slicer.mrmlScene.GetUniqueNameByString("fibulaFiducialList"))
      parameterNode.SetNodeReferenceID("fibulaFiducialList",fibulaFiducialList.GetID())
      # the fiducials are placed over the fibula side, so they are kept in its coordinates (without the fibula normalization)
      fibulaNormalizationTransformNode = parameterNode.GetNodeReference("fibulaNormalizationTransformNode")
      if fibulaNormalizationTransformNode is not None:
        fibulaFiducialList.SetAndObserveTransformNodeID(fibulaNormalizationTransformNode.GetID())

      displayNode = fibulaFiducialList.GetDisplayNode()
      displayNode.AddViewNodeID(slicer.FIBULA_VIEW_ID)
      displayNode.SetOccludedVisibility(True)
      self.setRedSliceForMarkupsDisplayNodes()

      #conections
      self.fibulaFiducialListControlPointDefinedObserver = fibulaFiducialList.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent,
        self.onFibulaFiducialsPointModified
      )
      self.fibulaFiducialListControlPointEndInteractionObserver = fibulaFiducialList.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent,
        self.onFibulaFiducialsPointModified
      )
      self.fibulaFiducialListControlPointRemovedObserver = fibulaFiducialList.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent,
        self.onFibulaFiducialsPointModified
      )

    if startPlacementMode:
      #setup placement
      slicer.modules.markups.logic().SetActiveListID(fibulaFiducialList)
      interactionNode = slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton")
      interactionNode.SwitchToPersistentPlaceMode()
    
    return fibulaFiducialList
  
  def getMandibleFiducials(self, startPlacementMode = False):
    parameterNode = self.getParameterNode()
    mandibleFiducialList = parameterNode.GetNodeReference("mandibleFiducialList")
    if mandibleFiducialList is None:
      mandibleFiducialList = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsFiducialNode")
      mandibleFiducialList.SetName("temp")
      slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(mandibleFiducialList)
      mandibleFiducialList.SetAttribute("isMandibleFiducials","True")
      moveNodeToFolder(mandibleFiducialList, getFolder("BoneReconstructionPlanner"))
      mandibleFiducialList.SetName(slicer.mrmlScene.GetUniqueNameByString("mandibleFiducialList"))
      parameterNode.SetNodeReferenceID("mandibleFiducialList",mandibleFiducialList.GetID())

      displayNode = mandibleFiducialList.GetDisplayNode()
      displayNode.AddViewNodeID(slicer.MANDIBLE_VIEW_ID)
      displayNode.SetOccludedVisibility(True)
      self.setRedSliceForMarkupsDisplayNodes()

      #conections
      self.mandibleFiducialListControlPointDefinedObserver = mandibleFiducialList.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent,
        self.onMandibleFiducialsPointModified
      )
      self.mandibleFiducialListControlPointEndInteractionObserver = mandibleFiducialList.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent,
        self.onMandibleFiducialsPointModified
      )
      self.mandibleFiducialListControlPointRemovedObserver = mandibleFiducialList.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent,
        self.onMandibleFiducialsPointModified
      )

    if startPlacementMode:
      #setup placement
      slicer.modules.markups.logic().SetActiveListID(mandibleFiducialList)
      interactionNode = slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton")
      interactionNode.SwitchToPersistentPlaceMode()
    
    return mandibleFiducialList
  
  def getMandibleBridgeCurve(self, startPlacementMode = False):
    parameterNode = self.getParameterNode()
    mandibleBridgeCurve = parameterNode.GetNodeReference("mandibleBridgeCurve")
    if mandibleBridgeCurve is None:
      mandibleBridgeCurve = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsCurveNode")
      mandibleBridgeCurve.SetName("temp")
      slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(mandibleBridgeCurve)
      mandibleBridgeCurve.SetAttribute("isMandibleBridgeCurve","True")
      moveNodeToFolder(mandibleBridgeCurve, getFolder("BoneReconstructionPlanner"))
      mandibleBridgeCurve.SetName(slicer.mrmlScene.GetUniqueNameByString("mandibleBridgeCurve"))
      parameterNode.SetNodeReferenceID("mandibleBridgeCurve",mandibleBridgeCurve.GetID())

      displayNode = mandibleBridgeCurve.GetDisplayNode()
      displayNode.AddViewNodeID(slicer.MANDIBLE_VIEW_ID)
      displayNode.SetOccludedVisibility(True)
      self.setRedSliceForMarkupsDisplayNodes()

      #conections
      self.mandibleBridgeCurveControlPointDefinedObserver = mandibleBridgeCurve.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent,
        self.onMandibleBridgeCurvePointUpdated
      )
      self.mandibleBridgeCurveControlPointEndInteractionObserver = mandibleBridgeCurve.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent,
        self.onMandibleBridgeCurvePointUpdated
      )
      self.mandibleBridgeCurveControlPointRemovedObserver = mandibleBridgeCurve.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent,
        self.onMandibleBridgeCurvePointUpdated
      )

    if startPlacementMode:
      #setup placement
      slicer.modules.markups.logic().SetActiveListID(mandibleBridgeCurve)
      interactionNode = slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton")
      interactionNode.SwitchToSinglePlaceMode()
    
    return mandibleBridgeCurve
  
  def getLeftSideMandibleGuideBaseCurve(self, startPlacementMode = False):
    parameterNode = self.getParameterNode()
    leftSideMandibleGuideBaseCurve = parameterNode.GetNodeReference("leftSideMandibleGuideBaseCurve")
    if leftSideMandibleGuideBaseCurve is None:
      leftSideMandibleGuideBaseCurve = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsClosedCurveNode")
      leftSideMandibleGuideBaseCurve.SetName("temp")
      slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(leftSideMandibleGuideBaseCurve)
      leftSideMandibleGuideBaseCurve.SetAttribute("isLeftSideMandibleGuideBaseCurve","True")
      moveNodeToFolder(leftSideMandibleGuideBaseCurve, getFolder("BoneReconstructionPlanner"))
      leftSideMandibleGuideBaseCurve.SetName(slicer.mrmlScene.GetUniqueNameByString("leftSideMandibleGuideBaseCurve"))
      parameterNode.SetNodeReferenceID("leftSideMandibleGuideBaseCurve",leftSideMandibleGuideBaseCurve.GetID())

      displayNode = leftSideMandibleGuideBaseCurve.GetDisplayNode()
      displayNode.AddViewNodeID(slicer.MANDIBLE_VIEW_ID)
      displayNode.SetOccludedVisibility(True)
      self.setRedSliceForMarkupsDisplayNodes()

      #conections
      self.leftSideMandibleGuideBaseCurveControlPointDefinedObserver = leftSideMandibleGuideBaseCurve.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent,
        self.onLeftSideMandibleGuideBaseCurvePointUpdated
      )
      self.leftSideMandibleGuideBaseCurveControlPointEndInteractionObserver = leftSideMandibleGuideBaseCurve.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent,
        self.onLeftSideMandibleGuideBaseCurvePointUpdated
      )
      self.leftSideMandibleGuideBaseCurveControlPointRemovedObserver = leftSideMandibleGuideBaseCurve.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent,
        self.onLeftSideMandibleGuideBaseCurvePointUpdated
      )

    if startPlacementMode:
      #setup placement
      slicer.modules.markups.logic().SetActiveListID(leftSideMandibleGuideBaseCurve)
      interactionNode = slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton")
      interactionNode.SwitchToSinglePlaceMode()
    
    return leftSideMandibleGuideBaseCurve

  def getRightSideMandibleGuideBaseCurve(self, startPlacementMode = False):
    parameterNode = self.getParameterNode()
    rightSideMandibleGuideBaseCurve = parameterNode.GetNodeReference("rightSideMandibleGuideBaseCurve")
    if rightSideMandibleGuideBaseCurve is None:
      rightSideMandibleGuideBaseCurve = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsClosedCurveNode")
      rightSideMandibleGuideBaseCurve.SetName("temp")
      slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(rightSideMandibleGuideBaseCurve)
      rightSideMandibleGuideBaseCurve.SetAttribute("isRightSideMandibleGuideBaseCurve","True")
      moveNodeToFolder(rightSideMandibleGuideBaseCurve, getFolder("BoneReconstructionPlanner"))
      rightSideMandibleGuideBaseCurve.SetName(slicer.mrmlScene.GetUniqueNameByString("rightSideMandibleGuideBaseCurve"))
      parameterNode.SetNodeReferenceID("rightSideMandibleGuideBaseCurve",rightSideMandibleGuideBaseCurve.GetID())

      displayNode = rightSideMandibleGuideBaseCurve.GetDisplayNode()
      displayNode.AddViewNodeID(slicer.MANDIBLE_VIEW_ID)
      displayNode.SetOccludedVisibility(True)
      self.setRedSliceForMarkupsDisplayNodes()

      #conections
      self.rightSideMandibleGuideBaseCurveControlPointDefinedObserver = rightSideMandibleGuideBaseCurve.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent,
        self.onRightSideMandibleGuideBaseCurvePointUpdated
      )
      self.rightSideMandibleGuideBaseCurveControlPointEndInteractionObserver = rightSideMandibleGuideBaseCurve.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent,
        self.onRightSideMandibleGuideBaseCurvePointUpdated
      )
      self.rightSideMandibleGuideBaseCurveControlPointRemovedObserver = rightSideMandibleGuideBaseCurve.AddObserver(
        slicer.vtkMRMLMarkupsNode.PointRemovedEvent,
        self.onRightSideMandibleGuideBaseCurvePointUpdated
      )

    if startPlacementMode:
      #setup placement
      slicer.modules.markups.logic().SetActiveListID(rightSideMandibleGuideBaseCurve)
      interactionNode = slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton")
      interactionNode.SwitchToSinglePlaceMode()
    
    return rightSideMandibleGuideBaseCurve

  def onMandibleBridgeCurvePointUpdated(self,sourceNode,event):
    parameterNode = self.getParameterNode()
    mandibleBridgeCurve = parameterNode.GetNodeReference("mandibleBridgeCurve")
    mandibleBridgeTube = parameterNode.GetNodeReference("mandibleBridgeTube")
    if mandibleBridgeCurve.GetNumberOfControlPoints() <= 1:
      if mandibleBridgeTube is not None:
        parameterNode.SetNodeReferenceID("mandibleBridgeTube", "")
        slicer.mrmlScene.RemoveNode(mandibleBridgeTube)
    else:
      self.updateMandibleBridgeTube()

  def updateMandibleBridgeTube(self):
    parameterNode = self.getParameterNode()
    mandibleBridgeCurve = self.getMandibleBridgeCurve()
    mandibleBridgeTube = parameterNode.GetNodeReference("mandibleBridgeTube")
    mandibleBridgeRadius = float(parameterNode.GetParameter("mandibleBridgeRadius_mm"))

    if mandibleBridgeCurve.GetNumberOfControlPoints() <= 1:
      return
    
    if mandibleBridgeTube is None:
      # create the placeholder model
      mandibleBridgeTube = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
      mandibleBridgeTube.SetName("temp")
      mandibleBridgeTube.CreateDefaultDisplayNodes()
      parentFolder = getFolder("Mandible reconstruction")
      moveNodeToFolder(mandibleBridgeTube, parentFolder)
      mandibleBridgeTube.SetName(slicer.mrmlScene.GetUniqueNameByString("mandibleBridgeTube"))
      parameterNode.SetNodeReferenceID("mandibleBridgeTube",mandibleBridgeTube.GetID())

      mandibleBridgeTubeDisplayNode = mandibleBridgeTube.GetDisplayNode()
      mandibleBridgeTubeDisplayNode.SetVisibility2D(True)
      mandibleBridgeTubeDisplayNode.SetVisibility(True) # now make it visible
      mandibleBridgeTubeDisplayNode.AddViewNodeID(slicer.MANDIBLE_VIEW_ID)
      self.setRedSliceForModelsDisplayNodes()
      self.setRedSliceForMarkupsDisplayNodes()

    markupsToModel = slicer.modules.markupstomodel.logic()
    # see https://github.com/SlicerIGT/SlicerMarkupsToModel/blob/312cf9f8ccb84613e191a0a3f18cd3f865026aeb/MarkupsToModel/Logic/vtkSlicerMarkupsToModelLogic.h#L78-L85
    markupsToModel.UpdateOutputCurveModel( 
      mandibleBridgeCurve, mandibleBridgeTube, slicer.vtkMRMLMarkupsToModelNode.CardinalSpline, 
      False, mandibleBridgeRadius, 8, 5, True, 3, slicer.vtkMRMLMarkupsToModelNode.RawIndices, 
      None, slicer.vtkMRMLMarkupsToModelNode.MovingLeastSquares 
    )
  
  @renderOnlyTheResultOfMethod
  def onFibulaFiducialsPointModified(self,sourceNode,event):
    fibulaCylindersModelsList = createListFromFolderName("Fibula Cylinders Models")
    for i in range(len(fibulaCylindersModelsList)):
      fibulaCylindersModelsList[i].GetDisplayNode().SetVisibility(False)
    self.createCylindersFromFiducialListAndFibulaSurgicalGuideBase()

  @renderOnlyTheResultOfMethod
  def onMandibleFiducialsPointModified(self,sourceNode,event):
    mandibleCylindersModelsList = createListFromFolderName("Mandible Cylinders Models")
    for i in range(len(mandibleCylindersModelsList)):
      mandibleCylindersModelsList[i].GetDisplayNode().SetVisibility(False)
    self.createCylindersFromFiducialListAndMandibleSurgicalGuideBase()

  def onMiterBoxDirectionLinePointUpdated(self,sourceNode,event):
    miterBoxDirectionLine = self.getMiterBoxDirectionLine()
    if miterBoxDirectionLine.GetNumberOfControlPoints() == 2:
      self.createMiterBoxesFromFibulaPlanes()
  
  def interCondylarBeamSizeChange(self, positive = True):
    parameterNode = self.getParameterNode()
    interCondylarBeamBoxSize = float(parameterNode.GetParameter("interCondylarBeamBoxSize_mm"))
    interCondylarBeamBoxSizeStep = float(parameterNode.GetParameter("interCondylarBeamBoxSizeStep_mm"))

    if positive:
      interCondylarBeamBoxSize += interCondylarBeamBoxSizeStep
    elif interCondylarBeamBoxSize >= 2*interCondylarBeamBoxSizeStep:
      interCondylarBeamBoxSize -= interCondylarBeamBoxSizeStep

    parameterNode.SetParameter("interCondylarBeamBoxSize_mm", str(interCondylarBeamBoxSize))

    self.updateInterCondylarBeamBox()
  
  def areAISegmentationsInstalled(self):
    """
    Check if this Slicer has all the AI tools. It is checked each time (it takes a few milliseconds) and not saved on the
    settings or on the plan, because all the Slicer versions share the settings and a plan can come from another computer
    """
    try:
      return all(
        aiSegmentationHelper.isAIToolInstalled()
        for aiSegmentationHelper in [MOOSEHelper(), FennecSegHelper(), DentalSegmentatorHelper()]
      )
    except Exception:
      # the extension of an AI tool is missing or it can't be imported, the rest of the GUI must be updated anyway
      return False

  def installAISegmentations(self):
    try:
      mooseHelper = MOOSEHelper()
      mooseHelper.installAIDependenciesIfNeeded()

      fennecSegHelper = FennecSegHelper()
      fennecSegHelper.installAIDependenciesIfNeeded()

      dentalSegmentatorHelper = DentalSegmentatorHelper()
      dentalSegmentatorHelper.installAIDependenciesIfNeeded()
    except Exception as e:
      logging.error("Error installing AI dependencies: " + str(e))
      if USING_GUI:
        qt.QMessageBox.critical(
          slicer.util.mainWindow(), 
          "Error installing AI dependencies", 
          "An error occurred while installing AI dependencies. Please do a complete restart of Slicer and try again."
        )

  @saveExecutedMethodWithTelemetry
  def runHeadSegmentation(self):
    parameterNode = self.getParameterNode()
    headVolume = parameterNode.GetNodeReference("headCT")
    mandibularSegmentation = parameterNode.GetNodeReference("mandibularSegmentation")
    
    dentalSegmentatorHelper = DentalSegmentatorHelper()
    dentalSegmentatorHelper.setVolumeNode(headVolume)
    dentalSegmentatorHelper.setSegmentationNode(mandibularSegmentation)
    dentalSegmentatorHelper.setDevice(parameterNode.GetParameter("dentalSegmentatorDevice"))
    dentalSegmentatorHelper.setParameter(
      "headCTCorticalBoneThreshold", 
      int(float(parameterNode.GetParameter("headCTCorticalBoneThreshold")))
    )

    self.doFullAIWorkflowWithProgressDialog(dentalSegmentatorHelper)
    
    mandibularSegmentation = dentalSegmentatorHelper.getSegmentationNode()
    print("mandibularSegmentationName " + mandibularSegmentation.GetName())
    parameterNode.SetNodeReferenceID("mandibularSegmentation", mandibularSegmentation.GetID())

  @saveExecutedMethodWithTelemetry
  def runLegsSegmentation(self):
    parameterNode = self.getParameterNode()
    legsVolume = parameterNode.GetNodeReference("legsCT")
    fibulaSegmentation = parameterNode.GetNodeReference("fibulaSegmentation")
    legsSegmentationAIModel = parameterNode.GetParameter("legsSegmentationAIModel")

    # FennecSeg and MOOSE give the same bones, the post-processing script is the same
    if legsSegmentationAIModel == "FennecSeg":
      legsSegmentationHelper = FennecSegHelper()
      legsSegmentationHelper.setDevice(parameterNode.GetParameter("fennecSegDevice"))
    else:
      legsSegmentationHelper = MOOSEHelper()
      legsSegmentationHelper.setDevice(parameterNode.GetParameter("MOOSEDevice"))
    legsSegmentationHelper.setVolumeNode(legsVolume)
    legsSegmentationHelper.setSegmentationNode(fibulaSegmentation)
    legsSegmentationHelper.setParameter(
      "legsCTCorticalBoneThreshold",
      int(float(parameterNode.GetParameter("legsCTCorticalBoneThreshold")))
    )

    self.doFullAIWorkflowWithProgressDialog(legsSegmentationHelper)

    legsAISegmentation = legsSegmentationHelper.getSegmentationNode()
    print("legsAISegmentationName " + legsAISegmentation.GetName())
    parameterNode.SetNodeReferenceID("fibulaSegmentation", legsAISegmentation.GetID())

  def doFullAIWorkflowWithProgressDialog(self, aiSegmentationHelper):
    """
    Run the AI segmentation and its post-processing with the same progress dialog for every AI tool
    (DentalSegmentator, MOOSE or FennecSeg), the messages of the AI tool are shown on it
    """
    aiSegmentationProgressDialog = AISegmentationProgressDialog(aiSegmentationHelper.AI_TOOL_NAME)
    aiSegmentationHelper.setProgressCallback(aiSegmentationProgressDialog.showMessage)
    try:
      aiSegmentationHelper.doFullAIWorkflow()
    finally:
      aiSegmentationHelper.setProgressCallback(None)
      aiSegmentationProgressDialog.close()

  def addCutPlane(self):
    parameterNode = self.getParameterNode()

    # a mandible plane that is still waiting for its first point is replaced by the new one
    if len(self.planeNodeAndObserver) != 0:
      notPlacedPlaneNode = self.planeNodeAndObserver[0]
      colorIndexBeforeThePlane, colorIndexOfThePlane = self.colorIndexBeforeAndOfMandiblePlaneBeingPlaced
      self.removeMandiblePlanePlacementObservers()
      self.removeMandiblePlaneIfItHasNoDefinedControlPoints(
        notPlacedPlaneNode,
        colorIndexBeforeThePlane,
        colorIndexOfThePlane
      )

    colorIndexStr = parameterNode.GetParameter("colorIndex")
    if colorIndexStr != "":
      colorIndex = int(colorIndexStr) + 1
      parameterNode.SetParameter("colorIndex", str(colorIndex))
    else:
      colorIndex = 0
      parameterNode.SetParameter("colorIndex", str(colorIndex))
    self.colorIndexBeforeAndOfMandiblePlaneBeingPlaced = [colorIndexStr, str(colorIndex)]

    planeNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsPlaneNode")
    planeNode.SetName("temp")
    slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(planeNode)
    parentFolder = getFolder("Mandibular planes")
    moveNodeToFolder(planeNode, parentFolder)
    planeNode.SetName(slicer.mrmlScene.GetUniqueNameByString("mandibularPlane"))
    planeNode.SetAttribute("isMandibularPlane","True")
    planeNode.SetSize(slicer.PLANE_SIDE_SIZE,slicer.PLANE_SIDE_SIZE)
    planeNode.SetPlaneType(slicer.vtkMRMLMarkupsPlaneNode.PlaneType3Points)

    aux = slicer.mrmlScene.GetNodeByID('vtkMRMLColorTableNodeFileMediumChartColors.txt')
    colorTable = aux.GetLookupTable()
    ind = colorIndex%8
    colorwithalpha = colorTable.GetTableValue(ind)
    color = [colorwithalpha[0],colorwithalpha[1],colorwithalpha[2]]

    #display node of the plane
    displayNode = planeNode.GetDisplayNode()
    displayNode.SetGlyphScale(slicer.PLANE_GLYPH_SCALE)
    displayNode.SetSelectedColor(color)
    displayNode.HandlesInteractiveOn()
    displayNode.RotationHandleVisibilityOn()
    displayNode.TranslationHandleVisibilityOn()
    displayNode.ScaleHandleVisibilityOff()

    mandibleViewNode = slicer.mrmlScene.GetSingletonNode(slicer.MANDIBLE_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
    displayNode.AddViewNodeID(mandibleViewNode.GetID())

    self.setRedSliceForMarkupsDisplayNodes()

    #conections
    self.planeNodeAndObserver = [
      planeNode,
      planeNode.AddObserver(slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent,self.onPlanePointAdded)
    ]

    #setup placement
    slicer.modules.markups.logic().SetActiveListID(planeNode)
    interactionNode = slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton")
    interactionNode.SwitchToSinglePlaceMode()

    # if the placement ends before the first point is placed (e.g. right-click on the view) the empty plane is removed
    selectionNode = slicer.app.applicationLogic().GetSelectionNode()
    self.mandiblePlanePlacementObserversList = [
      [
        interactionNode,
        interactionNode.AddObserver(
          slicer.vtkMRMLInteractionNode.InteractionModeChangedEvent,
          self.onMandiblePlanePlacementInteractionChanged
        )
      ],
      [
        selectionNode,
        selectionNode.AddObserver(
          slicer.vtkMRMLSelectionNode.ActivePlaceNodeIDChangedEvent,
          self.onMandiblePlanePlacementInteractionChanged
        )
      ],
    ]

  def onMandiblePlanePlacementInteractionChanged(self,caller=None,event=None):
    if len(self.planeNodeAndObserver) == 0:
      return

    planeNode = self.planeNodeAndObserver[0]
    interactionNode = slicer.app.applicationLogic().GetInteractionNode()
    selectionNode = slicer.app.applicationLogic().GetSelectionNode()
    planeIsStillBeingPlaced = (
      interactionNode.GetCurrentInteractionMode() == slicer.vtkMRMLInteractionNode.Place and
      selectionNode.GetActivePlaceNodeID() == planeNode.GetID()
    )
    if planeIsStillBeingPlaced:
      return

    colorIndexBeforeThePlane, colorIndexOfThePlane = self.colorIndexBeforeAndOfMandiblePlaneBeingPlaced
    self.removeMandiblePlanePlacementObservers()
    # the markups widget that ended the placement may still be using the plane, so it is removed after this event
    qt.QTimer.singleShot(
      0,
      lambda: self.removeMandiblePlaneIfItHasNoDefinedControlPoints(
        planeNode,
        colorIndexBeforeThePlane,
        colorIndexOfThePlane
      )
    )

  def removeMandiblePlanePlacementObservers(self):
    if len(self.planeNodeAndObserver) != 0:
      self.planeNodeAndObserver[0].RemoveObserver(self.planeNodeAndObserver[1])
      self.planeNodeAndObserver = []

    for observedNode, observer in self.mandiblePlanePlacementObserversList:
      observedNode.RemoveObserver(observer)
    self.mandiblePlanePlacementObserversList = []
    self.colorIndexBeforeAndOfMandiblePlaneBeingPlaced = []

  def removeMandiblePlaneIfItHasNoDefinedControlPoints(self,planeNode,colorIndexBeforeThePlane,colorIndexOfThePlane):
    if not slicer.mrmlScene.IsNodePresent(planeNode):
      return
    if planeNode.GetNumberOfDefinedControlPoints() != 0:
      return
    slicer.mrmlScene.RemoveNode(planeNode)

    # the plane was never placed, so the next plane gets its color (unless another plane was added after it)
    parameterNode = self.getParameterNode()
    if parameterNode.GetParameter("colorIndex") == colorIndexOfThePlane:
      parameterNode.SetParameter("colorIndex", colorIndexBeforeThePlane)

  def removeCutPlane(self):
    mandibularPlanesList = createListFromFolderName("Mandibular planes")

    if len(mandibularPlanesList) > 0:
      # remove the last plane
      planeNode = mandibularPlanesList[-1]
      slicer.mrmlScene.RemoveNode(planeNode)

  def onInterCondylarLinePointUpdated(self,sourceNode,event):
    parameterNode = self.getParameterNode()
    interCondylarBeamLine = parameterNode.GetNodeReference("interCondylarBeamLine")
    interCondylarBeamBox = parameterNode.GetNodeReference("interCondylarBeamBox")
    if interCondylarBeamLine.GetNumberOfControlPoints() <= 1:
      if interCondylarBeamBox is not None:
        parameterNode.SetNodeReferenceID("interCondylarBeamBox", "")
        slicer.mrmlScene.RemoveNode(interCondylarBeamBox)
    else:
      self.updateInterCondylarBeamBox()
  
  # def onInterCondylarLineTimerTimeout(self):
  #   self.updateInterCondylarBeamBox()

  def updateInterCondylarBeamBox(self):
    parameterNode = self.getParameterNode()
    interCondylarBeamLine = parameterNode.GetNodeReference("interCondylarBeamLine")
    interCondylarBeamBox = parameterNode.GetNodeReference("interCondylarBeamBox")
    interCondylarBeamBoxSize = float(parameterNode.GetParameter("interCondylarBeamBoxSize_mm"))

    if interCondylarBeamLine.GetNumberOfControlPoints() != 2:
      return

    if interCondylarBeamBox is None:
      # create the placeholder model
      interCondylarBeamBox = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
      interCondylarBeamBox.SetName("temp")
      interCondylarBeamBox.CreateDefaultDisplayNodes()
      parentFolder = getFolder("Mandible reconstruction")
      moveNodeToFolder(interCondylarBeamBox, parentFolder)
      interCondylarBeamBox.SetName(slicer.mrmlScene.GetUniqueNameByString("interCondylarBeamBox"))
      parameterNode.SetNodeReferenceID("interCondylarBeamBox",interCondylarBeamBox.GetID())

      interCondylarBeamBoxDisplayNode = interCondylarBeamBox.GetDisplayNode()
      interCondylarBeamBoxDisplayNode.SetVisibility2D(True)
      interCondylarBeamBoxDisplayNode.SetVisibility(True) # now make it visible
      interCondylarBeamBoxDisplayNode.AddViewNodeID(slicer.MANDIBLE_VIEW_ID)
      self.setRedSliceForModelsDisplayNodes()
      self.setRedSliceForMarkupsDisplayNodes()

    markupsToModel = slicer.modules.markupstomodel.logic()
    # see https://github.com/SlicerIGT/SlicerMarkupsToModel/blob/312cf9f8ccb84613e191a0a3f18cd3f865026aeb/MarkupsToModel/Logic/vtkSlicerMarkupsToModelLogic.h#L78-L85
    markupsToModel.UpdateOutputCurveModel( 
      interCondylarBeamLine, interCondylarBeamBox, slicer.vtkMRMLMarkupsToModelNode.CardinalSpline, 
      False, interCondylarBeamBoxSize/2, 4, 5, True, 3, slicer.vtkMRMLMarkupsToModelNode.RawIndices, 
      None, slicer.vtkMRMLMarkupsToModelNode.MovingLeastSquares 
    )

  def onFibulaLinePointUpdated(self,sourceNode,event):
    fibulaLine = self.getFibulaLine()
    if fibulaLine.GetNumberOfControlPoints() == 2:
      self.centerFibulaLine()
  
  @renderOnlyTheResultOfMethod
  def onUpdateMandibleGuideBasesTimerTimeout(self):
    self.onLeftSideMandibleGuideBaseCurvePointUpdated()
    self.onRightSideMandibleGuideBaseCurvePointUpdated()

  @renderOnlyTheResultOfMethod
  def onLeftSideMandibleGuideBaseCurvePointUpdated(self,sourceNode=None,event=None):
    parameterNode = self.getParameterNode()
    leftSideMandibleGuideBaseCurve = self.getLeftSideMandibleGuideBaseCurve()
    leftSideMandibleGuideBaseModel = parameterNode.GetNodeReference("leftSideMandibleGuideBaseModel")
    if leftSideMandibleGuideBaseCurve.GetNumberOfControlPoints() < 3:
      if leftSideMandibleGuideBaseModel is not None:
        parameterNode.SetNodeReferenceID("leftSideMandibleGuideBaseModel", "")
        slicer.mrmlScene.RemoveNode(leftSideMandibleGuideBaseModel)
        self.updateBothMandibleGuideBaseModels()
    else:
      self.updateLeftSideMandibleGuideBaseModel()

  @renderOnlyTheResultOfMethod
  def onRightSideMandibleGuideBaseCurvePointUpdated(self,sourceNode=None,event=None):
    parameterNode = self.getParameterNode()
    rightSideMandibleGuideBaseCurve = self.getRightSideMandibleGuideBaseCurve()
    rightSideMandibleGuideBaseModel = parameterNode.GetNodeReference("rightSideMandibleGuideBaseModel")
    if rightSideMandibleGuideBaseCurve.GetNumberOfControlPoints() < 3:
      if rightSideMandibleGuideBaseModel is not None:
        parameterNode.SetNodeReferenceID("rightSideMandibleGuideBaseModel", "")
        slicer.mrmlScene.RemoveNode(rightSideMandibleGuideBaseModel)
        self.updateBothMandibleGuideBaseModels()
    else:
      self.updateRightSideMandibleGuideBaseModel()

  def updateLeftSideMandibleGuideBaseModel(self):
    parameterNode = self.getParameterNode()
    leftSideMandibleGuideBaseCurve = self.getLeftSideMandibleGuideBaseCurve()

    leftSideMandibleGuideBaseModel = parameterNode.GetNodeReference("leftSideMandibleGuideBaseModel")
    if leftSideMandibleGuideBaseModel is None:
      leftSideMandibleGuideBaseModel = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
      leftSideMandibleGuideBaseModel.SetName(slicer.mrmlScene.GetUniqueNameByString("leftSideMandibleGuideBaseModel"))
      leftSideMandibleGuideBaseModel.CreateDefaultDisplayNodes()
      parameterNode.SetNodeReferenceID("leftSideMandibleGuideBaseModel", leftSideMandibleGuideBaseModel.GetID())
      mandibleViewNode = slicer.mrmlScene.GetSingletonNode(slicer.MANDIBLE_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
      leftSideMandibleGuideBaseModel.GetDisplayNode().AddViewNodeID(mandibleViewNode.GetID())
      leftSideMandibleGuideBaseModel.GetDisplayNode().SetVisibility2D(True)
      moveNodeToFolder(leftSideMandibleGuideBaseModel, getFolder("BoneReconstructionPlanner"))
      parameterNode.SetNodeReferenceID("leftSideMandibleGuideBaseModel", leftSideMandibleGuideBaseModel.GetID())

    guideBasePolyData = self.createMandibleGuideBasePolyDataFromCurve(leftSideMandibleGuideBaseCurve)
    if guideBasePolyData is None:
      return

    leftSideMandibleGuideBaseModel.SetAndObservePolyData(calculateNormals(guideBasePolyData))

    self.updateBothMandibleGuideBaseModels()

  def updateRightSideMandibleGuideBaseModel(self):
    parameterNode = self.getParameterNode()
    rightSideMandibleGuideBaseCurve = self.getRightSideMandibleGuideBaseCurve()

    rightSideMandibleGuideBaseModel = parameterNode.GetNodeReference("rightSideMandibleGuideBaseModel")
    if rightSideMandibleGuideBaseModel is None:
      rightSideMandibleGuideBaseModel = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
      rightSideMandibleGuideBaseModel.SetName(slicer.mrmlScene.GetUniqueNameByString("rightSideMandibleGuideBaseModel"))
      rightSideMandibleGuideBaseModel.CreateDefaultDisplayNodes()
      parameterNode.SetNodeReferenceID("rightSideMandibleGuideBaseModel", rightSideMandibleGuideBaseModel.GetID())
      mandibleViewNode = slicer.mrmlScene.GetSingletonNode(slicer.MANDIBLE_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
      rightSideMandibleGuideBaseModel.GetDisplayNode().AddViewNodeID(mandibleViewNode.GetID())
      rightSideMandibleGuideBaseModel.GetDisplayNode().SetVisibility2D(True)
      moveNodeToFolder(rightSideMandibleGuideBaseModel, getFolder("BoneReconstructionPlanner"))
      parameterNode.SetNodeReferenceID("rightSideMandibleGuideBaseModel", rightSideMandibleGuideBaseModel.GetID())

    guideBasePolyData = self.createMandibleGuideBasePolyDataFromCurve(rightSideMandibleGuideBaseCurve)
    if guideBasePolyData is None:
      return

    rightSideMandibleGuideBaseModel.SetAndObservePolyData(calculateNormals(guideBasePolyData))

    self.updateBothMandibleGuideBaseModels()

  def createMandibleGuideBasePolyDataFromCurve(self, mandibleGuideBaseCurve):
    """
    Return the guide base over the patch of the mandible surface enclosed by the closed curve,
    or None if the curve encloses none of it.
    The mandibleGuideBasesDomain parameter chooses how the guide base is computed:
    - "Voxels": in labelmap domain, see createMandibleGuideBasePolyDataInVoxelsDomain
    - "Triangles": the patch extruded along its average normal, see createMandibleGuideBasePolyDataInTrianglesDomain
    """
    parameterNode = self.getParameterNode()
    mandibleModelNode = parameterNode.GetNodeReference("mandibleModelNode")
    mandibleGuideBasesDomain = parameterNode.GetParameter("mandibleGuideBasesDomain")

    # Extract the patch of the mandible surface enclosed by the closed curve using a dynamic modeler Curve cut
    curveCutModel = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", "temporalMandibleGuideBaseCurveCutModel")
    curveCutModel.CreateDefaultDisplayNodes()
    curveCutModel.GetDisplayNode().SetVisibility(False)

    dynamicModelerNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLDynamicModelerNode")
    dynamicModelerNode.SetToolName("Curve cut")
    dynamicModelerNode.SetNodeReferenceID("CurveCut.InputModel", mandibleModelNode.GetID())
    dynamicModelerNode.SetNodeReferenceID("CurveCut.InputCurve", mandibleGuideBaseCurve.GetID())
    dynamicModelerNode.SetNodeReferenceID("CurveCut.OutputInside", curveCutModel.GetID())
    dynamicModelerNode.SetAttribute("CurveCut.StraightCut", "1")
    slicer.modules.dynamicmodeler.logic().RunDynamicModelerTool(dynamicModelerNode)

    guideBasePolyData = None
    curveCutPolyData = curveCutModel.GetPolyData()
    if curveCutPolyData is not None and curveCutPolyData.GetNumberOfPoints() > 0:
      if mandibleGuideBasesDomain == "Triangles":
        guideBasePolyData = self.createMandibleGuideBasePolyDataInTrianglesDomain(mandibleGuideBaseCurve, curveCutModel)
      else:
        guideBasePolyData = self.createMandibleGuideBasePolyDataInVoxelsDomain(mandibleGuideBaseCurve, curveCutModel)
      if guideBasePolyData is None:
        logging.warning("No guide base could be made over the mandible surface enclosed by " + mandibleGuideBaseCurve.GetName())

    slicer.mrmlScene.RemoveNode(dynamicModelerNode)
    slicer.mrmlScene.RemoveNode(curveCutModel)

    return guideBasePolyData

  def createMandibleGuideBasePolyDataInVoxelsDomain(self, mandibleGuideBaseCurve, curveCutModel):
    """
    Return the guide base computed in labelmap domain over the patch of the mandible surface enclosed by
    the closed curve (curveCutModel), or None if it could not be made.
    It is mandibleGuidebaseThickness_mm thick measured perpendicular to the bone, and mandibleGuidebaseMargin_mm
    away from it. Its rim follows the curve moved along the average normal of the patch.
    It never self-intersects
    """
    parameterNode = self.getParameterNode()
    mandibleModelNode = parameterNode.GetNodeReference("mandibleModelNode")
    mandibleGuidebaseThickness = float(parameterNode.GetParameter("mandibleGuidebaseThickness_mm"))
    mandibleGuidebaseMargin = float(parameterNode.GetParameter("mandibleGuidebaseMargin_mm"))

    return createGuideBaseOnPatchWithMarginAndThickness(
      mandibleModelNode.GetPolyData(),
      curveCutModel.GetPolyData(),
      mandibleGuidebaseMargin,
      mandibleGuidebaseThickness,
      self.getMandibularSegmentationSpacing(),
      slicer.util.arrayFromMarkupsCurvePoints(mandibleGuideBaseCurve, world=True)
    )

  def createMandibleGuideBasePolyDataInTrianglesDomain(self, mandibleGuideBaseCurve, curveCutModel):
    """
    Return the guide base made by extruding the patch of the mandible surface enclosed by the closed curve
    (curveCutModel) along its average normal by mandibleGuidebaseThickness_mm, or None if it could not be made.
    With a margin, the patch enclosed by the curve of the mandible surface grown by mandibleGuidebaseMargin_mm
    is extruded instead.
    The extrusion walls may self-intersect where the bone is steep
    """
    parameterNode = self.getParameterNode()
    mandibleModelNode = parameterNode.GetNodeReference("mandibleModelNode")
    mandibleGuidebaseThickness = float(parameterNode.GetParameter("mandibleGuidebaseThickness_mm"))
    mandibleGuidebaseMargin = float(parameterNode.GetParameter("mandibleGuidebaseMargin_mm"))

    # Compute the average normal of the curve-cut patch
    curveCutModel.SetAndObservePolyData(calculateNormals(curveCutModel.GetPolyData()))
    normalsArray = slicer.util.arrayFromModelPointData(curveCutModel, 'Normals')
    averageNormal = np.mean(normalsArray, axis=0)
    averageNormal = averageNormal/np.linalg.norm(averageNormal)

    # Force the extrusion to point outward (away from the mandible), not into the bone.
    # AutoOrientNormals is unreliable on open patches, so the sign of the averaged normal
    # cannot be trusted; determine the outward direction geometrically instead.
    outwardDirection = getCentroid(curveCutModel) - getCentroid(mandibleModelNode)
    if np.dot(averageNormal, outwardDirection) < 0:
      averageNormal = -averageNormal

    # With a margin, extrude the patch of the mandible surface grown by the margin instead,
    # so the bone touching face of the guide base stays separated from the bone
    polyDataToExtrude = curveCutModel.GetPolyData()
    if mandibleGuidebaseMargin > 0:
      polyDataToExtrude = self.createMarginGuideBasePatch(mandibleGuideBaseCurve, curveCutModel)
      if polyDataToExtrude is None:
        return None

    # Extrude the patch along the average normal to give it the requested thickness
    extrudeFilter = vtk.vtkLinearExtrusionFilter()
    extrudeFilter.SetInputData(polyDataToExtrude)
    extrudeFilter.SetExtrusionTypeToVectorExtrusion()
    extrudeFilter.SetVector(averageNormal * mandibleGuidebaseThickness)
    extrudeFilter.CappingOn()
    extrudeFilter.Update()

    return extrudeFilter.GetOutput()

  def createMarginGuideBasePatch(self, mandibleGuideBaseCurve, curveCutModel):
    """
    Return the patch enclosed by the guide base curve of the mandible surface grown by the margin.
    The margin is computed in labelmap domain only inside a small box around this side's patch
    """
    parameterNode = self.getParameterNode()
    mandibleModelNode = parameterNode.GetNodeReference("mandibleModelNode")
    mandibleGuidebaseMargin = float(parameterNode.GetParameter("mandibleGuidebaseMargin_mm"))

    patchBounds = [0.0]*6
    curveCutModel.GetPolyData().GetBounds(patchBounds)
    marginSurfacePolyData = createMarginSurfaceInsideBounds(
      mandibleModelNode.GetPolyData(),
      patchBounds,
      mandibleGuidebaseMargin,
      self.getMandibularSegmentationSpacing()
    )

    marginSurfaceModel = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", "temporalMarginMandibleSurfaceModel")
    marginSurfaceModel.SetAndObservePolyData(marginSurfacePolyData)

    # The margin surface is closed by flat walls where the box cut it, so the smallest region
    # enclosed by the curve may not be the right one. Use the point of the original patch closest
    # to its centroid instead: it is on the bone inside the curve, so the closest point of the
    # margin surface to it is right above it, inside the curve
    patchPolyData = curveCutModel.GetPolyData()
    insidePointID = patchPolyData.FindPoint(getCentroid(curveCutModel))
    insidePointPosition = patchPolyData.GetPoint(insidePointID)
    insidePointNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsFiducialNode", "temporalMarginPatchInsidePoint")
    insidePointNode.AddControlPoint(insidePointPosition)
    if insidePointNode.GetDisplayNode() is not None:
      insidePointNode.GetDisplayNode().SetVisibility(False)

    marginPatchModel = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", "temporalMarginPatchModel")

    dynamicModelerNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLDynamicModelerNode")
    dynamicModelerNode.SetToolName("Curve cut")
    dynamicModelerNode.SetNodeReferenceID("CurveCut.InputModel", marginSurfaceModel.GetID())
    dynamicModelerNode.SetNodeReferenceID("CurveCut.InputCurve", mandibleGuideBaseCurve.GetID())
    dynamicModelerNode.SetNodeReferenceID("CurveCut.InsidePoint", insidePointNode.GetID())
    dynamicModelerNode.SetNodeReferenceID("CurveCut.OutputInside", marginPatchModel.GetID())
    dynamicModelerNode.SetAttribute("CurveCut.StraightCut", "1")
    slicer.modules.dynamicmodeler.logic().RunDynamicModelerTool(dynamicModelerNode)

    marginPatchPolyData = None
    if marginPatchModel.GetPolyData() is not None and marginPatchModel.GetPolyData().GetNumberOfPoints() > 0:
      marginPatchPolyData = vtk.vtkPolyData()
      marginPatchPolyData.DeepCopy(marginPatchModel.GetPolyData())
    else:
      logging.warning("The guide base curve did not cut the mandible surface grown by the margin")

    slicer.mrmlScene.RemoveNode(dynamicModelerNode)
    slicer.mrmlScene.RemoveNode(marginPatchModel)
    slicer.mrmlScene.RemoveNode(insidePointNode)
    slicer.mrmlScene.RemoveNode(marginSurfaceModel)

    return marginPatchPolyData

  def getMandibularSegmentationSpacing(self):
    """
    Return the smallest spacing of the mandibular segment labelmap, or None if there is none.
    The fine grids of the mandible guide bases do not need to be coarser than the mandible segmentation
    """
    parameterNode = self.getParameterNode()
    mandibularSegmentation = parameterNode.GetNodeReference("mandibularSegmentation")
    if mandibularSegmentation is None:
      return None
    mandibularSegment = mandibularSegmentation.GetSegmentation().GetSegment(parameterNode.GetParameter("mandibularSegment"))
    if mandibularSegment is None:
      return None
    mandibularLabelmap = mandibularSegment.GetRepresentation(slicer.vtkSegmentationConverter.GetSegmentationBinaryLabelmapRepresentationName())
    if mandibularLabelmap is None:
      return None
    return min(mandibularLabelmap.GetSpacing())

  def updateBothMandibleGuideBaseModels(self):
    # append both left and right guide base models into a single model to be used for boolean operations when creating the surgical guide
    parameterNode = self.getParameterNode()
    leftSideMandibleGuideBaseModel = parameterNode.GetNodeReference("leftSideMandibleGuideBaseModel")
    rightSideMandibleGuideBaseModel = parameterNode.GetNodeReference("rightSideMandibleGuideBaseModel")

    if leftSideMandibleGuideBaseModel is None and rightSideMandibleGuideBaseModel is None:
      # No guide base sides remain, so remove the combined model entirely instead of
      # leaving an empty node behind (an empty model would also break later boolean operations).
      bothSidesMandibleGuideBaseModel = parameterNode.GetNodeReference("bothSidesMandibleGuideBaseModel")
      if bothSidesMandibleGuideBaseModel is not None:
        parameterNode.SetNodeReferenceID("bothSidesMandibleGuideBaseModel", "")
        slicer.mrmlScene.RemoveNode(bothSidesMandibleGuideBaseModel)
      return

    appendFilter = vtk.vtkAppendPolyData()
    
    if leftSideMandibleGuideBaseModel is not None:
      appendFilter.AddInputData(leftSideMandibleGuideBaseModel.GetPolyData())
      leftSideMandibleGuideBaseModel.GetDisplayNode().SetVisibility(False)
    
    if rightSideMandibleGuideBaseModel is not None:
      appendFilter.AddInputData(rightSideMandibleGuideBaseModel.GetPolyData())
      rightSideMandibleGuideBaseModel.GetDisplayNode().SetVisibility(False)
    
    appendFilter.Update()

    combinedPolyData = appendFilter.GetOutput()

    # clean the combined polydata to avoid issues in later boolean operations
    cleanFilter = vtk.vtkCleanPolyData()
    cleanFilter.SetInputData(combinedPolyData)
    cleanFilter.Update()

    combinedCleanedPolyData = cleanFilter.GetOutput()

    finalPolyData = calculateNormals(combinedCleanedPolyData)

    bothSidesMandibleGuideBaseModel = parameterNode.GetNodeReference("bothSidesMandibleGuideBaseModel")
    if bothSidesMandibleGuideBaseModel is None:
      # create the placeholder model
      bothSidesMandibleGuideBaseModel = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
      bothSidesMandibleGuideBaseModel.SetName("temp")
      bothSidesMandibleGuideBaseModel.CreateDefaultDisplayNodes()
      parentFolder = getFolder("Mandible reconstruction")
      moveNodeToFolder(bothSidesMandibleGuideBaseModel, parentFolder)
      bothSidesMandibleGuideBaseModel.SetName(slicer.mrmlScene.GetUniqueNameByString("bothSidesMandibleGuideBaseModel"))
      parameterNode.SetNodeReferenceID("bothSidesMandibleGuideBaseModel", bothSidesMandibleGuideBaseModel.GetID())

      bothSidesMandibleGuideBaseModelDisplayNode = bothSidesMandibleGuideBaseModel.GetDisplayNode()
      bothSidesMandibleGuideBaseModelDisplayNode.SetVisibility2D(True)
      bothSidesMandibleGuideBaseModelDisplayNode.SetVisibility(True) # now make it visible
      bothSidesMandibleGuideBaseModelDisplayNode.AddViewNodeID(slicer.MANDIBLE_VIEW_ID)
      self.setRedSliceForModelsDisplayNodes()
      self.setRedSliceForMarkupsDisplayNodes()
    
    bothSidesMandibleGuideBaseModel.SetAndObservePolyData(finalPolyData)

  def onPlanePointAdded(self,sourceNode,event):
    parameterNode = self.getParameterNode()
    mandibleCurve = parameterNode.GetNodeReference("mandibleCurve")
    if mandibleCurve.GetNumberOfControlPoints() < 2:
      interactionNode = slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton")
      interactionNode.SwitchToViewTransformMode()
      slicer.mrmlScene.RemoveNode(sourceNode)
      slicer.util.errorDisplay("Did you draw the mandibular curve before adding the planes? If not, please draw it first.")
      return

    mandibularPlanesList = createListFromFolderName("Mandibular planes")

    temporalOrigin = [0,0,0]
    sourceNode.GetNthControlPointPosition(0,temporalOrigin)
    
    self.setupMandiblePlaneStraightOverMandibleCurve(sourceNode,temporalOrigin, mandibleCurve)

    displayNode = sourceNode.GetDisplayNode()
    displayNode.HandlesInteractiveOn()
    for i in range(3):
      sourceNode.SetNthControlPointVisibility(i,False)
    observer = sourceNode.AddObserver(slicer.vtkMRMLMarkupsNode.PointModifiedEvent,self.onPlaneModifiedSetTimer)
    self.mandiblePlaneObserversAndNodeIDList.append([observer,sourceNode.GetID()])

    self.reorderMandiblePlanes()
  
  def onPlaneModifiedSetTimer(self,sourceNode,event):
    parameterNode = self.getParameterNode()
    updateOnMandiblePlanesMovementChecked = parameterNode.GetParameter("updateOnMandiblePlanesMovement") == "True"
    makeAllMandiblePlanesRotateTogetherChecked = parameterNode.GetParameter("makeAllMandiblePlanesRotateTogether") == "True"
    
    if makeAllMandiblePlanesRotateTogetherChecked and sourceNode != None:
      parameterNode.SetNodeReferenceID("mandiblePlaneOfRotation", sourceNode.GetID())

    if updateOnMandiblePlanesMovementChecked:
      self.generateFibulaPlanesTimer.start()

  @saveExecutedMethodWithTelemetry
  def onGenerateFibulaPlanesTimerTimeout(self):
    parameterNode = self.getParameterNode()
    if self.isNeomandibleVisible():
      # the neomandible is made from the plan results, so they are kept as they are while it is visible
      logging.info('VSP updates are frozen while the neomandible is visible. Please hide the neomandible to update the plan.')
      return
    parameterNode.SetParameter("virtualPlanWasSuccessful", str(False))
    parameterNode.SetParameter("currentlyProcessing", str(True))
    lockVSPChecked = parameterNode.GetParameter("lockVSP") == "True"
    if lockVSPChecked:
      logging.info('VSP updates are locked. Please set "lockVSP" parameter to "False".')
      parameterNode.SetParameter("currentlyProcessing", str(False))
      return
    
    import time
    startTime = time.time()
    logging.info('Processing started')

    mandibularPlanesList = createListFromFolderName("Mandibular planes")

    parameterNode = self.getParameterNode()
    mandiblePlanesPositioningForMaximumBoneContactChecked = parameterNode.GetParameter("mandiblePlanesPositioningForMaximumBoneContact") == "True"
    makeAllMandiblePlanesRotateTogetherChecked = parameterNode.GetParameter("makeAllMandiblePlanesRotateTogether") == "True"
    mandiblePlaneOfRotation = parameterNode.GetNodeReference("mandiblePlaneOfRotation")
    fibulaLine = parameterNode.GetNodeReference("fibulaLine")

    if len(mandibularPlanesList) == 0:
      stopTime = time.time()
      logging.info('Processing completed in {0:.2f} seconds\n'.format(stopTime-startTime))
      parameterNode.SetParameter("currentlyProcessing", str(False))
      return    
  
    errorMessage = None
    # the views are rendered once with the result, instead of hundreds of times with the partial results of the update
    with slicer.util.RenderBlocker():
      self.removeMandiblePlaneObservers()

      self.reorderMandiblePlanes()

      if makeAllMandiblePlanesRotateTogetherChecked and mandiblePlanesPositioningForMaximumBoneContactChecked:
        self.mandiblePlanesPositioningForMaximumBoneContact()
        self.transformMandiblePlanesZRotationToBeTheSameAsInputPlane(mandiblePlaneOfRotation)
      elif mandiblePlanesPositioningForMaximumBoneContactChecked:
        self.mandiblePlanesPositioningForMaximumBoneContact()
      elif makeAllMandiblePlanesRotateTogetherChecked:
        self.transformMandiblePlanesZRotationToBeTheSameAsInputPlane(mandiblePlaneOfRotation)
      
      self.addMandiblePlaneObservers()

      if fibulaLine != None:
        try:
          # Compute output
          self.generateFibulaPlanesFibulaBonePiecesAndTransformThemToMandible()

        except Exception as e:
          errorMessage = "Failed to compute results: "+str(e)
          import traceback
          traceback.print_exc()  

    if errorMessage is not None:
      # shown once the rendering is resumed, so the views are updated behind the dialog
      slicer.util.errorDisplay(errorMessage)
    
    parameterNode.SetParameter("miterBoxesNeedUpdate", str(True))
    parameterNode.SetParameter("sawBoxesNeedUpdate", str(True))
    parameterNode.SetParameter("virtualPlanWasSuccessful", str(True))

    stopTime = time.time()
    logging.info('Processing completed in {0:.2f} seconds\n'.format(stopTime-startTime))
    parameterNode.SetParameter("currentlyProcessing", str(False))

  def transformMandiblePlanesZRotationToBeTheSameAsInputPlane(self,mandiblePlaneOfRotation):
    mandibularPlanesList = createListFromFolderName("Mandibular planes")
    mandiblePlanesTransformsFolder = getFolder("Mandible Planes Transforms")

    if mandiblePlaneOfRotation == None:
      mandiblePlaneOfRotation = mandibularPlanesList[0]

    mandiblePlaneOfRotationMatrix = vtk.vtkMatrix4x4()
    mandiblePlaneOfRotation.GetObjectToWorldMatrix(mandiblePlaneOfRotationMatrix)
    mandiblePlaneOfRotationX = np.array([mandiblePlaneOfRotationMatrix.GetElement(0,0),mandiblePlaneOfRotationMatrix.GetElement(1,0),mandiblePlaneOfRotationMatrix.GetElement(2,0)])
    mandiblePlaneOfRotationY = np.array([mandiblePlaneOfRotationMatrix.GetElement(0,1),mandiblePlaneOfRotationMatrix.GetElement(1,1),mandiblePlaneOfRotationMatrix.GetElement(2,1)])
    mandiblePlaneOfRotationZ = np.array([mandiblePlaneOfRotationMatrix.GetElement(0,2),mandiblePlaneOfRotationMatrix.GetElement(1,2),mandiblePlaneOfRotationMatrix.GetElement(2,2)])
        
    for i in range(len(mandibularPlanesList)):
      if mandiblePlaneOfRotation.GetID() != mandibularPlanesList[i].GetID():
        mandiblePlaneMatrix = vtk.vtkMatrix4x4()
        mandibularPlanesList[i].GetObjectToWorldMatrix(mandiblePlaneMatrix)
        mandiblePlaneX = np.array([mandiblePlaneMatrix.GetElement(0,0),mandiblePlaneMatrix.GetElement(1,0),mandiblePlaneMatrix.GetElement(2,0)])
        mandiblePlaneY = np.array([mandiblePlaneMatrix.GetElement(0,1),mandiblePlaneMatrix.GetElement(1,1),mandiblePlaneMatrix.GetElement(2,1)])
        mandiblePlaneZ = np.array([mandiblePlaneMatrix.GetElement(0,2),mandiblePlaneMatrix.GetElement(1,2),mandiblePlaneMatrix.GetElement(2,2)])
        mandiblePlaneOrigin = np.array([mandiblePlaneMatrix.GetElement(0,3),mandiblePlaneMatrix.GetElement(1,3),mandiblePlaneMatrix.GetElement(2,3)])

        rotatedMandiblePlaneX = np.copy(mandiblePlaneX)
        rotatedMandiblePlaneY =  np.copy(mandiblePlaneY)
        rotatedMandiblePlaneZ = np.copy(mandiblePlaneZ)
        
        epsilon = 0.0001
        if not (vtk.vtkMath.Dot(rotatedMandiblePlaneZ, mandiblePlaneOfRotationZ) >= 1.0 - epsilon):
          angleRadians = vtk.vtkMath.AngleBetweenVectors(rotatedMandiblePlaneZ, mandiblePlaneOfRotationZ)
          rotationAxis = [0,0,0]
          vtk.vtkMath.Cross(mandiblePlaneOfRotationZ, rotatedMandiblePlaneZ, rotationAxis)
          if (vtk.vtkMath.Norm(rotationAxis) < epsilon):
            #New + old normals are facing opposite directions.
            #Find a perpendicular axis to flip around.
            vtk.vtkMath.Perpendiculars(mandiblePlaneOfRotationZ, rotationAxis, None, 0)
          rotationAxis = rotationAxis/np.linalg.norm(rotationAxis)
          finalTransform = vtk.vtkTransform()
          finalTransform.PostMultiply()
          finalTransform.RotateWXYZ(vtk.vtkMath.DegreesFromRadians(angleRadians), rotationAxis)

          finalTransform.TransformVector(mandiblePlaneOfRotationX, rotatedMandiblePlaneX)
          finalTransform.TransformVector(mandiblePlaneOfRotationY, rotatedMandiblePlaneY)

        mandiblePlaneToWorldRotationMatrix = self.getAxes1ToWorldRotationMatrix(mandiblePlaneX, mandiblePlaneY, mandiblePlaneZ)
        rotatedMandiblePlaneToWorldRotationMatrix = self.getAxes1ToWorldRotationMatrix(rotatedMandiblePlaneX, rotatedMandiblePlaneY, rotatedMandiblePlaneZ)

        mandiblePlaneToRotatedMandiblePlaneRotationMatrix = self.getAxes1ToAxes2RotationMatrix(mandiblePlaneToWorldRotationMatrix, rotatedMandiblePlaneToWorldRotationMatrix)

        transformNode = slicer.vtkMRMLLinearTransformNode()
        transformNode.SetName("temp%d" % i)
        slicer.mrmlScene.AddNode(transformNode)

        finalTransform = vtk.vtkTransform()
        finalTransform.PostMultiply()
        finalTransform.Translate(-mandiblePlaneOrigin)
        finalTransform.Concatenate(mandiblePlaneToRotatedMandiblePlaneRotationMatrix)
        finalTransform.Translate(mandiblePlaneOrigin)
        transformNode.SetMatrixTransformToParent(finalTransform.GetMatrix())

        transformNode.UpdateScene(slicer.mrmlScene)

        mandibularPlanesList[i].SetAndObserveTransformNodeID(transformNode.GetID())
        mandibularPlaneTransformationSuccess = mandibularPlanesList[i].HardenTransform()
        if not (mandibularPlaneTransformationSuccess):
          Exception('Hardening transforms was not successful')
        
        moveNodeToFolder(transformNode, mandiblePlanesTransformsFolder)
      
    removeFolder(mandiblePlanesTransformsFolder)

  def setInteractiveHandlesVisibilityOfMarkups(self,markupsList,visibility):
    for i in range(len(markupsList)):
      displayNode = markupsList[i].GetDisplayNode()
      if visibility:
        displayNode.HandlesInteractiveOn()
      else:
        displayNode.HandlesInteractiveOff()

  def setMarkupsListLocked(self,markupsList,locked):
    for i in range(len(markupsList)):
      if markupsList[i] is not None:
        markupsList[i].SetLocked(locked)
  
  def addMandiblePlaneObservers(self):
    mandibularPlanesList = createListFromFolderName("Mandibular planes")

    for i in range(len(mandibularPlanesList)):
      if len(self.planeNodeAndObserver) != 0:
        if (self.planeNodeAndObserver[0] == mandibularPlanesList[i]):
          continue
      observer = mandibularPlanesList[i].AddObserver(slicer.vtkMRMLMarkupsNode.PointModifiedEvent,self.onPlaneModifiedSetTimer)
      self.mandiblePlaneObserversAndNodeIDList.append([observer,mandibularPlanesList[i].GetID()])

  def removeMandiblePlaneObservers(self):
    if len(self.mandiblePlaneObserversAndNodeIDList) == 0:
      return

    for i in range(len(self.mandiblePlaneObserversAndNodeIDList)):
      mandiblePlane = slicer.mrmlScene.GetNodeByID(self.mandiblePlaneObserversAndNodeIDList[i][1])
      mandiblePlane.RemoveObserver(self.mandiblePlaneObserversAndNodeIDList[i][0])
    self.mandiblePlaneObserversAndNodeIDList = []

  def addSawBoxPlaneObservers(self):
    sawBoxesPlanesList = createListFromFolderName("sawBoxes Planes")
    sawBoxesTransformsList = createListFromFolderName("sawBoxes Transforms")

    for i in range(len(sawBoxesPlanesList)):
      observer = sawBoxesPlanesList[i].AddObserver(slicer.vtkMRMLMarkupsNode.PointModifiedEvent,self.onSawBoxPlaneMoved)
      self.sawBoxPlaneObserversPlaneNodeIDAndTransformIDList.append([observer,sawBoxesPlanesList[i].GetID(),sawBoxesTransformsList[i].GetID()])

  def removeSawBoxPlaneObservers(self):
    sawBoxesPlanesList = createListFromFolderName("sawBoxes Planes")
 
    if len(self.sawBoxPlaneObserversPlaneNodeIDAndTransformIDList) == 0:
      return

    for i in range(len(sawBoxesPlanesList)):
      sawBoxPlane = slicer.mrmlScene.GetNodeByID(self.sawBoxPlaneObserversPlaneNodeIDAndTransformIDList[i][1])
      sawBoxPlane.RemoveObserver(self.sawBoxPlaneObserversPlaneNodeIDAndTransformIDList[i][0])
    self.sawBoxPlaneObserversPlaneNodeIDAndTransformIDList = []

  def addDentalImplantsPlaneObservers(self):
    dentalImplantsPlanesList = createListFromFolderName("dentalImplants Planes")
    dentalImplantsCylindersTransformsList = createListFromFolderName("Dental Implants Cylinders Transforms")

    for i in range(len(dentalImplantsPlanesList)):
      observer = dentalImplantsPlanesList[i].AddObserver(slicer.vtkMRMLMarkupsNode.PointModifiedEvent,self.onDentalImplantPlaneMoved)
      self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList.append([observer,dentalImplantsPlanesList[i].GetID(),dentalImplantsCylindersTransformsList[i].GetID()])

  def removeDentalImplantsPlaneObservers(self):
    dentalImplantsPlanesList = createListFromFolderName("dentalImplants Planes")
 
    if len(self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList) == 0:
      return

    for i in range(len(dentalImplantsPlanesList)):
      dentalImplantsPlane = slicer.mrmlScene.GetNodeByID(self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList[i][1])
      dentalImplantsPlane.RemoveObserver(self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList[i][0])
    self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList = []

  def transformFibulaPlanes(self):
    parameterNode = self.getParameterNode()
    fibulaLine = parameterNode.GetNodeReference("fibulaLine")
    initialSpace = float(parameterNode.GetParameter("initialSpace_mm"))
    additionalBetweenSpaceOfFibulaPlanes = float(parameterNode.GetParameter("additionalBetweenSpaceOfFibulaPlanes_mm"))
    rightSideLegIsDonor = parameterNode.GetParameter("donorLeg") == "Right"
    useMoreExactVersionOfPositioningAlgorithmChecked = parameterNode.GetParameter("useMoreExactVersionOfPositioningAlgorithm") == "True"
    fibulaModelNode = parameterNode.GetNodeReference("fibulaModelNode")
    planeList = createListFromFolderName("Mandibular planes")
    
    fibulaPlanesList = createListFromFolderName("Fibula planes")
    
    #Delete old fibulaPlanesTransforms
    mandible2FibulaTransformsFolder = getFolder("Mandible2Fibula transforms", reset = True)
    
    #Improve code readability by deleting if-else block that avoided recalculation if mandiblePlane rotated
    #Create fibula axis:
    fibulaX, fibulaY, fibulaZ, fibulaOrigin = self.createFibulaAxisFromFibulaLineAndRightSideLegChecked(fibulaLine,rightSideLegIsDonor) 
    
    #NewPlanes position and distance
    self.fibulaPlanesPositionA = []
    self.fibulaPlanesPositionB = []
    boneSegmentsDistance = []

    #Set up transform for intersections to measure betweenSpace
    intersectionsFolder = getFolder("Intersections")

    fibulaToRASRotationMatrix = self.getAxes1ToWorldRotationMatrix(fibulaX,fibulaY,fibulaZ)

    fibulaToRASRotationTransformNode = slicer.vtkMRMLLinearTransformNode()
    fibulaToRASRotationTransformNode.SetName("fibulaToRASRotationTransform")
    slicer.mrmlScene.AddNode(fibulaToRASRotationTransformNode)

    #rotation executed around fibulaOrigin
    fibulaToRASRotationTransform = vtk.vtkTransform()
    fibulaToRASRotationTransform.PostMultiply()
    fibulaToRASRotationTransform.Translate(-fibulaOrigin)
    fibulaToRASRotationTransform.Concatenate(fibulaToRASRotationMatrix)
    fibulaToRASRotationTransform.Translate(fibulaOrigin)

    fibulaToRASRotationTransformNode.SetMatrixTransformToParent(fibulaToRASRotationTransform.GetMatrix())
    fibulaToRASRotationTransformNode.UpdateScene(slicer.mrmlScene)

    moveNodeToFolder(fibulaToRASRotationTransformNode, intersectionsFolder)

    intersectionsList = []
    j=0

    self.mandibleToFibulaRegistrationTransformMatricesList = []
    #Transform fibula planes to their final position-orientation
    for i in range(len(planeList)-1):
      mandiblePlane0 = planeList[i]
      mandiblePlane1 = planeList[i+1]
      mandiblePlane0X = [0,0,0]
      mandiblePlane0Y = [0,0,0]
      mandiblePlane0Z = [0,0,0]
      mandiblePlane0.GetAxes(mandiblePlane0X,mandiblePlane0Y,mandiblePlane0Z)
      mandiblePlane1X = [0,0,0]
      mandiblePlane1Y = [0,0,0]
      mandiblePlane1Z = [0,0,0]
      mandiblePlane1.GetAxes(mandiblePlane1X,mandiblePlane1Y,mandiblePlane1Z)
      mandiblePlane0Origin = np.zeros(3)
      mandiblePlane0.GetOrigin(mandiblePlane0Origin)
      mandiblePlane1Origin = np.zeros(3)
      mandiblePlane1.GetOrigin(mandiblePlane1Origin)
      fibulaPlaneA = fibulaPlanesList[2*i]
      fibulaPlaneB = fibulaPlanesList[2*i+1]
      fibulaPlaneA.SetAxes(mandiblePlane0X,mandiblePlane0Y,mandiblePlane0Z)
      fibulaPlaneA.SetOrigin(mandiblePlane0Origin)
      fibulaPlaneB.SetAxes(mandiblePlane1X,mandiblePlane1Y,mandiblePlane1Z)
      fibulaPlaneB.SetOrigin(mandiblePlane1Origin)

      #Create origin1-origin2 vector
      or0 = np.zeros(3)
      or1 = np.zeros(3)
      mandiblePlane0.GetOrigin(or0)
      mandiblePlane1.GetOrigin(or1)
      boneSegmentsDistance.append(np.linalg.norm(or1-or0))
      mandibleAxisZ = (or1-or0)/np.linalg.norm(or1-or0)
      
      #Get Y component of mandiblePlane0
      mandiblePlane0matrix = vtk.vtkMatrix4x4()
      mandiblePlane0.GetObjectToWorldMatrix(mandiblePlane0matrix)
      mandiblePlane0Y = np.array([mandiblePlane0matrix.GetElement(0,1),mandiblePlane0matrix.GetElement(1,1),mandiblePlane0matrix.GetElement(2,1)])
      
      mandibleAxisX = [0,0,0]
      vtk.vtkMath.Cross(mandiblePlane0Y, mandibleAxisZ, mandibleAxisX)
      mandibleAxisX = mandibleAxisX/np.linalg.norm(mandibleAxisX)
      mandibleAxisY = [0,0,0]
      vtk.vtkMath.Cross(mandibleAxisZ, mandibleAxisX, mandibleAxisY)
      mandibleAxisY = mandibleAxisY/np.linalg.norm(mandibleAxisY)

      #Create fibula axis:
      fibulaX, fibulaY, fibulaZ, fibulaOrigin = self.createFibulaAxisFromFibulaLineAndRightSideLegChecked(fibulaLine,rightSideLegIsDonor) 
      
      if i==0:
        self.fibulaPlanesPositionA.append(fibulaOrigin + fibulaZ*initialSpace)
        self.fibulaPlanesPositionB.append(self.fibulaPlanesPositionA[i] + boneSegmentsDistance[i]*fibulaZ)

        intersectionModelB = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','Intersection%d_B' % i)
        intersectionModelB.CreateDefaultDisplayNodes()

        afterMandibleToWorldChangeOfFrameMatrix = self.getAxes1ToWorldChangeOfFrameMatrix(mandibleAxisX, mandibleAxisY, mandibleAxisZ, mandiblePlane1Origin)
        afterFibulaToWorldChangeOfFrameMatrix = self.getAxes1ToWorldChangeOfFrameMatrix(fibulaX, fibulaY, fibulaZ, self.fibulaPlanesPositionB[i])

        afterMandibleToAfterFibulaRegistrationTransformMatrix = self.getAxes1ToAxes2RegistrationTransformMatrix(afterMandibleToWorldChangeOfFrameMatrix,afterFibulaToWorldChangeOfFrameMatrix)

        getIntersectionBetweenModelAnd1TransformedPlane(fibulaModelNode, afterMandibleToAfterFibulaRegistrationTransformMatrix, mandiblePlane1, intersectionModelB)
        intersectionsList.append(intersectionModelB)
        intersectionsList[j].SetAndObserveTransformNodeID(fibulaToRASRotationTransformNode.GetID())
        intersectionsList[j].HardenTransform()
        moveNodeToFolder(intersectionModelB, intersectionsFolder)
        j += 1

      else:
        boundsB = [0,0,0,0,0,0]
        boundsA = [0,0,0,0,0,0]

        intersectionModelA = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','Intersection%d_A' % i)
        intersectionModelA.CreateDefaultDisplayNodes()

        beforeMandibleToWorldChangeOfFrameMatrix = self.getAxes1ToWorldChangeOfFrameMatrix(mandibleAxisX, mandibleAxisY, mandibleAxisZ, mandiblePlane0Origin)
        beforeFibulaToWorldChangeOfFrameMatrix = self.getAxes1ToWorldChangeOfFrameMatrix(fibulaX, fibulaY, fibulaZ, self.fibulaPlanesPositionB[i-1])

        beforeMandibleToBeforeFibulaRegistrationTransformMatrix = self.getAxes1ToAxes2RegistrationTransformMatrix(beforeMandibleToWorldChangeOfFrameMatrix,beforeFibulaToWorldChangeOfFrameMatrix)

        getIntersectionBetweenModelAnd1TransformedPlane(fibulaModelNode, beforeMandibleToBeforeFibulaRegistrationTransformMatrix, mandiblePlane0, intersectionModelA)
        intersectionsList.append(intersectionModelA)
        moveNodeToFolder(intersectionModelA, intersectionsFolder)
        intersectionsList[j].SetAndObserveTransformNodeID(fibulaToRASRotationTransformNode.GetID())
        intersectionsList[j].HardenTransform()
        j += 1

        intersectionsList[j-2].GetBounds(boundsB)
        intersectionsList[(j-2)+1].GetBounds(boundsA)

        #calculate how much each FibulaPlaneA should be translated so that it doesn't intersect with fibulaPlaneB
        zBSup = boundsB[5]
        zAInf = boundsA[4]
        deltaZ = zBSup - zAInf

        self.fibulaPlanesPositionA.append(self.fibulaPlanesPositionB[i-1] + fibulaZ*(deltaZ + additionalBetweenSpaceOfFibulaPlanes))
        self.fibulaPlanesPositionB.append(self.fibulaPlanesPositionA[i] + boneSegmentsDistance[i]*fibulaZ)

        if i!=(len(planeList)-2):
          afterMandibleToWorldChangeOfFrameMatrix = self.getAxes1ToWorldChangeOfFrameMatrix(mandibleAxisX, mandibleAxisY, mandibleAxisZ, mandiblePlane1Origin)
          afterFibulaToWorldChangeOfFrameMatrix = self.getAxes1ToWorldChangeOfFrameMatrix(fibulaX, fibulaY, fibulaZ, self.fibulaPlanesPositionB[i])

          afterMandibleToAfterFibulaRegistrationTransformMatrix = self.getAxes1ToAxes2RegistrationTransformMatrix(afterMandibleToWorldChangeOfFrameMatrix,afterFibulaToWorldChangeOfFrameMatrix)

          intersectionModelB = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','Intersection%d_B' % i)
          intersectionModelB.CreateDefaultDisplayNodes()
          getIntersectionBetweenModelAnd1TransformedPlane(fibulaModelNode, afterMandibleToAfterFibulaRegistrationTransformMatrix, mandiblePlane1, intersectionModelB)
          intersectionsList.append(intersectionModelB)
          moveNodeToFolder(intersectionModelB, intersectionsFolder)
          intersectionsList[j].SetAndObserveTransformNodeID(fibulaToRASRotationTransformNode.GetID())
          intersectionsList[j].HardenTransform()
          j += 1

      if useMoreExactVersionOfPositioningAlgorithmChecked:
        intersectionsForCentroidCalculationFolder = getFolder("Intersections For Centroid Calculation")

        lineStartPos = self.fibulaPlanesPositionA.pop()
        lineEndPos = self.fibulaPlanesPositionB.pop()

        numberOfRepetitionsOfPositioningAlgorithm = 5
        for k in range(numberOfRepetitionsOfPositioningAlgorithm):
          oldLineStartPos = lineStartPos
          oldLineEndPos = lineEndPos

          fibulaLineNorm = np.linalg.norm(lineEndPos-lineStartPos)
          fibulaLineDirection = (lineEndPos-lineStartPos)/fibulaLineNorm

          intersectionA = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','Intersection A %d' % i)
          intersectionB = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','Intersection B %d' % i)
          intersectionA.CreateDefaultDisplayNodes()
          intersectionB.CreateDefaultDisplayNodes()
          
          moveNodeToFolder(intersectionA, intersectionsForCentroidCalculationFolder)
          moveNodeToFolder(intersectionB, intersectionsForCentroidCalculationFolder)
          
          getIntersectionBetweenModelAnd1PlaneWithNormalAndOrigin(fibulaModelNode,fibulaLineDirection,lineStartPos,intersectionA)
          getIntersectionBetweenModelAnd1PlaneWithNormalAndOrigin(fibulaModelNode,fibulaLineDirection,lineEndPos,intersectionB)
          lineStartPos = getCentroid(intersectionA)
          lineEndPos = getCentroid(intersectionB)

          #Create fibula axis:
          fibulaX, fibulaY, fibulaZ, fibulaOrigin = self.createFibulaAxisFromFibulaLineAndRightSideLegChecked_2(lineStartPos,lineEndPos,rightSideLegIsDonor)
          
          lineEndPos = lineStartPos + boneSegmentsDistance[i]*fibulaZ

          error = np.linalg.norm(lineStartPos-oldLineStartPos) + np.linalg.norm(lineEndPos-oldLineEndPos)
          if error < 0.01:# Unavoidable errors because of fibula bone shape are about 0.6-0.8mm
            break
        
        self.fibulaPlanesPositionA.append(lineStartPos)
        self.fibulaPlanesPositionB.append(lineEndPos)

        removeFolder(intersectionsForCentroidCalculationFolder)

      mandibleToFibulaRegistrationTransformNode = slicer.vtkMRMLLinearTransformNode()
      mandibleToFibulaRegistrationTransformNode.SetName("Mandible2Fibula Registration Transform%d" % i)
      slicer.mrmlScene.AddNode(mandibleToFibulaRegistrationTransformNode)

      mandibleToWorldChangeOfFrameMatrix = self.getAxes1ToWorldChangeOfFrameMatrix(mandibleAxisX, mandibleAxisY, mandibleAxisZ, (mandiblePlane0Origin + mandiblePlane1Origin)/2)
      fibulaToWorldChangeOfFrameMatrix = self.getAxes1ToWorldChangeOfFrameMatrix(fibulaX, fibulaY, fibulaZ, (self.fibulaPlanesPositionA[i] + self.fibulaPlanesPositionB[i])/2)
      
      mandibleToFibulaRegistrationTransformMatrix = self.getAxes1ToAxes2RegistrationTransformMatrix(mandibleToWorldChangeOfFrameMatrix,fibulaToWorldChangeOfFrameMatrix)

      self.mandibleToFibulaRegistrationTransformMatricesList.append(mandibleToFibulaRegistrationTransformMatrix)

      mandibleToFibulaRegistrationTransformNode.SetMatrixTransformToParent(mandibleToFibulaRegistrationTransformMatrix)
      mandibleToFibulaRegistrationTransformNode.UpdateScene(slicer.mrmlScene)

      fibulaPlaneA.SetAndObserveTransformNodeID(mandibleToFibulaRegistrationTransformNode.GetID())
      fibulaPlaneB.SetAndObserveTransformNodeID(mandibleToFibulaRegistrationTransformNode.GetID())
      fibulaPlaneA.HardenTransform()
      fibulaPlaneB.HardenTransform()

      moveNodeToFolder(mandibleToFibulaRegistrationTransformNode, mandible2FibulaTransformsFolder)
      
    removeFolder(intersectionsFolder)

    #Create measurement lines
    self.createFibulaSegmentsLengthsLines()
  
  def createFibulaSegmentsLengthsLines(self):
    parameterNode = self.getParameterNode()
    fibulaModelNode = parameterNode.GetNodeReference("fibulaModelNode")

    # Create the lines for every measurement mode at once, each mode in its own folder.
    # When the mode changes only the corresponding folder is made visible (see
    # setFibulaSegmentsLengthsVisibility), so the lines don't need to be recomputed.
    fibulaSegmentsLengthsFolders = {
      mode: getFolder("Fibula Segments Lengths %s" % mode, reset = True)
      for mode in slicer.FIBULA_SEGMENTS_MEASUREMENT_MODES
    }
    intersectionsFolder = getFolder("Intersections For Lines Calculation", reset = True)

    fibulaPlanesList = createListFromFolderName("Fibula planes")
    fibulaViewNode = slicer.mrmlScene.GetSingletonNode(slicer.FIBULA_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")

    for i in range(len(fibulaPlanesList)//2):
      intersectionA = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','Intersection A %d' % i)
      intersectionB = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','Intersection B %d' % i)
      intersectionA.CreateDefaultDisplayNodes()
      intersectionB.CreateDefaultDisplayNodes()

      moveNodeToFolder(intersectionA, intersectionsFolder)
      moveNodeToFolder(intersectionB, intersectionsFolder)

      getIntersectionBetweenModelAnd1Plane(fibulaModelNode,fibulaPlanesList[2*i],intersectionA)
      getIntersectionBetweenModelAnd1Plane(fibulaModelNode,fibulaPlanesList[2*i+1],intersectionB)

      for mode in slicer.FIBULA_SEGMENTS_MEASUREMENT_MODES:
        positionA, positionB = (
          getIntersectionPointsOfEachModelByMode(intersectionA,intersectionB,mode)
        )

        lineNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsLineNode")
        lineNode.SetName("S%d" %i)
        slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(lineNode)
        moveNodeToFolder(lineNode, fibulaSegmentsLengthsFolders[mode])

        displayNode = lineNode.GetDisplayNode()
        displayNode.AddViewNodeID(fibulaViewNode.GetID())
        displayNode.SetOccludedVisibility(True)

        lineNode.AddControlPoint(vtk.vtkVector3d(positionA))
        lineNode.AddControlPoint(vtk.vtkVector3d(positionB))

        lineNode.SetLocked(True)

    removeFolder(intersectionsFolder)
  
  def createFibulaPlanesFromMandiblePlanesAndFibulaAxis(self,mandiblePlanesList,fibulaPlanesList):
    fibulaPlanesFolder = getFolder("Fibula planes")
    for i in range(len(mandiblePlanesList)-1):
      mandiblePlane0 = mandiblePlanesList[i]
      mandiblePlane1 = mandiblePlanesList[i+1]
      mandiblePlane0X = [0,0,0]
      mandiblePlane0Y = [0,0,0]
      mandiblePlane0Z = [0,0,0]
      mandiblePlane0.GetAxes(mandiblePlane0X,mandiblePlane0Y,mandiblePlane0Z)
      mandiblePlane1X = [0,0,0]
      mandiblePlane1Y = [0,0,0]
      mandiblePlane1Z = [0,0,0]
      mandiblePlane1.GetAxes(mandiblePlane1X,mandiblePlane1Y,mandiblePlane1Z)
      mandiblePlane0Origin = [0,0,0]
      mandiblePlane0.GetOrigin(mandiblePlane0Origin)
      mandiblePlane1Origin = [0,0,0]
      mandiblePlane1.GetOrigin(mandiblePlane1Origin)

      fibulaPlaneA = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsPlaneNode", "FibulaPlane%d_A" % i)
      slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(fibulaPlaneA)
      fibulaPlaneA.SetSize(slicer.PLANE_SIDE_SIZE,slicer.PLANE_SIDE_SIZE)
      fibulaPlaneA.SetPlaneType(slicer.vtkMRMLMarkupsPlaneNode.PlaneType3Points)

      displayNode = fibulaPlaneA.GetDisplayNode()
      fibulaViewNode = slicer.mrmlScene.GetSingletonNode(slicer.FIBULA_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
      displayNode.AddViewNodeID(fibulaViewNode.GetID())
      displayNode.SetPropertiesLabelVisibility(False)
      displayNode.HandlesInteractiveOff()

      moveNodeToFolder(fibulaPlaneA, fibulaPlanesFolder)

      fibulaPlaneA.SetAxes(mandiblePlane0X,mandiblePlane0Y,mandiblePlane0Z)
      fibulaPlaneA.SetOrigin(mandiblePlane0Origin)
      fibulaPlaneA.SetLocked(True)
      fibulaPlanesList.append(fibulaPlaneA)


      fibulaPlaneB = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsPlaneNode", "FibulaPlane%d_B" % i)
      slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(fibulaPlaneB)
      fibulaPlaneB.SetSize(slicer.PLANE_SIDE_SIZE,slicer.PLANE_SIDE_SIZE)
      fibulaPlaneB.SetPlaneType(slicer.vtkMRMLMarkupsPlaneNode.PlaneType3Points)

      displayNode = fibulaPlaneB.GetDisplayNode()
      displayNode.AddViewNodeID(fibulaViewNode.GetID())
      displayNode.SetPropertiesLabelVisibility(False)
      displayNode.HandlesInteractiveOff()

      moveNodeToFolder(fibulaPlaneB, fibulaPlanesFolder)

      fibulaPlaneB.SetAxes(mandiblePlane1X,mandiblePlane1Y,mandiblePlane1Z)
      fibulaPlaneB.SetOrigin(mandiblePlane1Origin)
      fibulaPlaneB.SetLocked(True)
      fibulaPlanesList.append(fibulaPlaneB)


      #Set new planes size
      oldPlanes = [mandiblePlane0,mandiblePlane1]
      newPlanes = [fibulaPlaneA,fibulaPlaneB]
      for j in range(2):
        o1 = np.zeros(3)
        x1 = np.zeros(3)
        y1 = np.zeros(3)
        oldPlanes[j].GetNthControlPointPosition(0,o1)
        oldPlanes[j].GetNthControlPointPosition(1,x1)
        oldPlanes[j].GetNthControlPointPosition(2,y1)
        xd1 = np.sqrt(vtk.vtkMath.Distance2BetweenPoints(o1,x1)) 
        yd1 = np.sqrt(vtk.vtkMath.Distance2BetweenPoints(o1,y1)) 

        on1 = np.zeros(3)
        xn1 = np.zeros(3)
        yn1 = np.zeros(3)
        newPlanes[j].GetNthControlPointPosition(0,on1)
        newPlanes[j].GetNthControlPointPosition(1,xn1)
        newPlanes[j].GetNthControlPointPosition(2,yn1)
        xnpv1 = (xn1-on1)/np.linalg.norm(xn1-on1)
        ynpv1 = (yn1-on1)/np.linalg.norm(yn1-on1)
        newPlanes[j].SetNthControlPointPosition(1,on1+xd1*xnpv1)
        newPlanes[j].SetNthControlPointPosition(2,on1+yd1*ynpv1)

        for i in range(3):
          newPlanes[j].SetNthControlPointVisibility(i,False)

    #Set up color for fibula planes
    for i in range(len(mandiblePlanesList)):
      if i == 0:
        oldDisplayNode = mandiblePlanesList[i].GetDisplayNode()
        color = oldDisplayNode.GetSelectedColor()

        displayNode = fibulaPlanesList[0].GetDisplayNode()
        displayNode.SetSelectedColor(color)
      else:
        if i == len(mandiblePlanesList)-1:
          oldDisplayNode = mandiblePlanesList[i].GetDisplayNode()
          color = oldDisplayNode.GetSelectedColor()

          displayNode = fibulaPlanesList[len(fibulaPlanesList)-1].GetDisplayNode()
          displayNode.SetSelectedColor(color)
        else:
          oldDisplayNode = mandiblePlanesList[i].GetDisplayNode()
          color = oldDisplayNode.GetSelectedColor()

          displayNode1 = fibulaPlanesList[2*i-1].GetDisplayNode()
          displayNode1.SetSelectedColor(color)
          displayNode2 = fibulaPlanesList[2*i].GetDisplayNode()
          displayNode2.SetSelectedColor(color)

    self.setRedSliceForMarkupsDisplayNodes()

  def createAndUpdateDynamicModelerNodes(self):
    parameterNode = self.getParameterNode()
    #useNonDecimatedModelsForPreviewChecked = parameterNode.GetParameter("useNonDecimatedModelsForPreview") == "True"
    #mandibularCurve = parameterNode.GetNodeReference("mandibleCurve")
    #nonDecimatedFibulaModelNode = parameterNode.GetNodeReference("fibulaModelNode")
    #decimatedFibulaModelNode = parameterNode.GetNodeReference("decimatedFibulaModelNode")
    #nonDecimatedMandibleModelNode = parameterNode.GetNodeReference("mandibleModelNode")
    #decimatedMandibleModelNode = parameterNode.GetNodeReference("decimatedMandibleModelNode")
    fixCutGoesThroughTheMandibleTwiceCheckBoxChanged = parameterNode.GetParameter('fixCutGoesThroughTheMandibleTwiceCheckBoxChanged') == "True"
    fixCutGoesThroughTheMandibleTwiceChecked = parameterNode.GetParameter('fixCutGoesThroughTheMandibleTwice') == "True"
    planeToFixCutGoesThroughTheMandibleTwice = parameterNode.GetNodeReference("planeToFixCutGoesThroughTheMandibleTwice")
    planeList = createListFromFolderName("Mandibular planes")
     
    fibulaPlanesList = createListFromFolderName("Fibula planes")

    fibulaModelNode = self.getCurrentFibulaModel()
    mandibleModelNode = self.getCurrentMandibleModel()
    vesselsModelNode = self.getCurrentVesselsModel()

    bonePlaneCutsList = createListFromFolderName("Bone Plane Cuts")
    if len(bonePlaneCutsList) == 0 or fixCutGoesThroughTheMandibleTwiceCheckBoxChanged:
      bonePlaneCutsFolder = getFolder("Bone Plane Cuts", reset = True)
      cutBonesFolder = getFolder("Cut Bones", reset = True)
      vesselsPlaneCutsFolder = getFolder("Vessels Plane Cuts", reset = True)
      cutVesselsFolder = getFolder("Cut Vessels", reset = True)

      for i in range(0,len(fibulaPlanesList),2):
        modelNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
        modelNode.SetName("Fibula Segment {0}A-{1}B".format(i//2,i//2))
        modelNode.CreateDefaultDisplayNodes()
        modelDisplayNode = modelNode.GetDisplayNode()
        modelDisplayNode.SetVisibility2D(True)

        fibulaViewNode = slicer.mrmlScene.GetSingletonNode(slicer.FIBULA_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
        modelDisplayNode.AddViewNodeID(fibulaViewNode.GetID())

        #Set color of the model
        aux = slicer.mrmlScene.GetNodeByID('vtkMRMLColorTableNodeFileMediumChartColors.txt')
        colorTable = aux.GetLookupTable()
        nColors = colorTable.GetNumberOfColors()
        ind = int((nColors-1) - i/2)
        colorwithalpha = colorTable.GetTableValue(ind)
        color = [colorwithalpha[0],colorwithalpha[1],colorwithalpha[2]]
        modelDisplayNode.SetColor(color)

        dynamicModelerNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLDynamicModelerNode")
        dynamicModelerNode.SetToolName("Plane cut")
        dynamicModelerNode.SetNodeReferenceID("PlaneCut.InputModel", fibulaModelNode.GetID())
        dynamicModelerNode.AddNodeReferenceID("PlaneCut.InputPlane", fibulaPlanesList[i+1].GetID())
        dynamicModelerNode.AddNodeReferenceID("PlaneCut.InputPlane", fibulaPlanesList[i].GetID()) 
        dynamicModelerNode.SetNodeReferenceID("PlaneCut.OutputNegativeModel", modelNode.GetID())
        dynamicModelerNode.SetAttribute("OperationType", "Difference")
        dynamicModelerNode.SetAttribute("CapSurface", "1")
        #slicer.modules.dynamicmodeler.logic().RunDynamicModelerTool(dynamicModelerNode)
        
        moveNodeToFolder(dynamicModelerNode, bonePlaneCutsFolder)
        moveNodeToFolder(modelNode, cutBonesFolder)
      
      if vesselsModelNode:
        for i in range(0,len(fibulaPlanesList),2):
          modelNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
          modelNode.SetName("Vessels Segment {0}A-{1}B".format(i//2,i//2))
          modelNode.CreateDefaultDisplayNodes()
          modelDisplayNode = modelNode.GetDisplayNode()
          modelDisplayNode.SetVisibility2D(True)

          fibulaViewNode = slicer.mrmlScene.GetSingletonNode(slicer.FIBULA_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
          modelDisplayNode.AddViewNodeID(fibulaViewNode.GetID())

          #Set color of the model
          aux = slicer.mrmlScene.GetNodeByID('vtkMRMLColorTableNodeFileMediumChartColors.txt')
          colorTable = aux.GetLookupTable()
          nColors = colorTable.GetNumberOfColors()
          ind = int((nColors-1) - i/2)
          colorwithalpha = colorTable.GetTableValue(ind)
          color = [colorwithalpha[0],colorwithalpha[1],colorwithalpha[2]]
          modelDisplayNode.SetColor(color)

          dynamicModelerNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLDynamicModelerNode")
          dynamicModelerNode.SetToolName("Plane cut")
          dynamicModelerNode.SetNodeReferenceID("PlaneCut.InputModel", vesselsModelNode.GetID())
          dynamicModelerNode.AddNodeReferenceID("PlaneCut.InputPlane", fibulaPlanesList[i+1].GetID())
          dynamicModelerNode.AddNodeReferenceID("PlaneCut.InputPlane", fibulaPlanesList[i].GetID()) 
          dynamicModelerNode.SetNodeReferenceID("PlaneCut.OutputNegativeModel", modelNode.GetID())
          dynamicModelerNode.SetAttribute("OperationType", "Difference")
          dynamicModelerNode.SetAttribute("CapSurface", "1")
          #slicer.modules.dynamicmodeler.logic().RunDynamicModelerTool(dynamicModelerNode)
          
          moveNodeToFolder(dynamicModelerNode, vesselsPlaneCutsFolder)
          moveNodeToFolder(modelNode, cutVesselsFolder)
      
      modelNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
      modelNode.SetName("Resected mandible")
      modelNode.CreateDefaultDisplayNodes()
      modelDisplayNode = modelNode.GetDisplayNode()
      modelDisplayNode.SetVisibility2D(True)
      modelNode.SetAttribute("isResectedMandibleModel","True")

      self.resectedMandibleAndObserver = [
        modelNode, 
        modelNode.AddObserver(slicer.vtkMRMLModelNode.MeshModifiedEvent, self.setPlanningInformativeText)
      ]

      mandibleViewNode = slicer.mrmlScene.GetSingletonNode(slicer.MANDIBLE_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
      modelDisplayNode.AddViewNodeID(mandibleViewNode.GetID())

      #Set color of the model
      aux = slicer.mrmlScene.GetNodeByID('vtkMRMLColorTableNodeFileMediumChartColors.txt')
      colorTable = aux.GetLookupTable()
      nColors = colorTable.GetNumberOfColors()
      ind = int((nColors-1) - (len(fibulaPlanesList)-1)/2 -1)
      colorwithalpha = colorTable.GetTableValue(ind)
      color = [colorwithalpha[0],colorwithalpha[1],colorwithalpha[2]]
      modelDisplayNode.SetColor(color)

      dynamicModelerNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLDynamicModelerNode")
      dynamicModelerNode.SetToolName("Plane cut")
      dynamicModelerNode.SetNodeReferenceID("PlaneCut.InputModel", mandibleModelNode.GetID())
      dynamicModelerNode.AddNodeReferenceID("PlaneCut.InputPlane", planeList[len(planeList)-1].GetID())
      dynamicModelerNode.AddNodeReferenceID("PlaneCut.InputPlane", planeList[0].GetID()) 
      dynamicModelerNode.SetAttribute("CapSurface", "1")
      
      if fixCutGoesThroughTheMandibleTwiceChecked:
        #if planeToFixCutGoesThroughTheMandibleTwice == None:

        # TODO, maybe the 2 lines below or the whole if block could be avoided by
        # using dynamicModelerNode.RemoveNodeReferenceIDs("") in combination with other methods
        parameterNode.SetNodeReferenceID("planeToFixCutGoesThroughTheMandibleTwice", "")
        slicer.mrmlScene.RemoveNode(planeToFixCutGoesThroughTheMandibleTwice)

        mandibleCentroidX = parameterNode.GetParameter("mandibleCentroidX")
        mandibleCentroidY = parameterNode.GetParameter("mandibleCentroidY")
        mandibleCentroidZ = parameterNode.GetParameter("mandibleCentroidZ")
        mandibleCentroid = np.array([float(mandibleCentroidX),float(mandibleCentroidY),float(mandibleCentroidZ)])

        planeToFixCutGoesThroughTheMandibleTwice = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsPlaneNode")
        planeToFixCutGoesThroughTheMandibleTwice.SetName("planeToFixCutGoesThroughTheMandibleTwice")
        slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(planeToFixCutGoesThroughTheMandibleTwice)
        parentFolder = getFolder("Mandible reconstruction")
        moveNodeToFolder(planeToFixCutGoesThroughTheMandibleTwice, parentFolder)
        parameterNode.SetNodeReferenceID("planeToFixCutGoesThroughTheMandibleTwice",planeToFixCutGoesThroughTheMandibleTwice.GetID())

        displayNode = planeToFixCutGoesThroughTheMandibleTwice.GetDisplayNode()
        displayNode.SetVisibility(False)
        displayNode.HandlesInteractiveOff()

        planeOriginStart = np.zeros(3)
        planeOriginEnd = np.zeros(3)
        planeList[0].GetNthControlPointPosition(0,planeOriginStart)
        planeList[len(planeList)-1].GetNthControlPointPosition(0,planeOriginEnd)

        rightDirection = np.array([1.,0.,0.])
        centerBetweenStartAndEndPlanes = (planeOriginStart + planeOriginEnd)/2
        planeToFixCutGoesThroughTheMandibleTwice.SetAxes([1,0,0],[0,1,0],[0,0,1])
        planeToFixCutGoesThroughTheMandibleTwice.SetOrigin(mandibleCentroid)
        if vtk.vtkMath.Dot(centerBetweenStartAndEndPlanes - mandibleCentroid, rightDirection) > 0:
          planeToFixCutGoesThroughTheMandibleTwice.SetNormal(rightDirection)
        else:
          planeToFixCutGoesThroughTheMandibleTwice.SetNormal(-rightDirection)

        dynamicModelerNode.AddNodeReferenceID("PlaneCut.InputPlane", planeToFixCutGoesThroughTheMandibleTwice.GetID())

      #else:
      #  slicer.mrmlScene.RemoveNode(planeToFixCutGoesThroughTheMandibleTwice)
      #  parameterNode.SetNodeReferenceID("planeToFixCutGoesThroughTheMandibleTwice",None)

      dynamicModelerNode.SetNodeReferenceID("PlaneCut.OutputPositiveModel", modelNode.GetID())
      dynamicModelerNode.SetAttribute("OperationType", "Difference")

      moveNodeToFolder(dynamicModelerNode, bonePlaneCutsFolder)
      moveNodeToFolder(modelNode, cutBonesFolder)

      if fixCutGoesThroughTheMandibleTwiceCheckBoxChanged:
        parameterNode.SetParameter('fixCutGoesThroughTheMandibleTwiceCheckBoxChanged','False')
    
    else:
      dynamicModelerNodesList = createListFromFolderName("Bone Plane Cuts")
      for i in range(len(dynamicModelerNodesList)):
        if i != (len(dynamicModelerNodesList) -1):
          dynamicModelerNodesList[i].SetNodeReferenceID("PlaneCut.InputModel", fibulaModelNode.GetID())
        else:
          dynamicModelerNodesList[i].SetNodeReferenceID("PlaneCut.InputModel", mandibleModelNode.GetID())
          dynamicModelerNodesList[i].RemoveNodeReferenceIDs("PlaneCut.InputPlane")
          dynamicModelerNodesList[i].AddNodeReferenceID("PlaneCut.InputPlane", planeList[len(planeList)-1].GetID())
          dynamicModelerNodesList[i].AddNodeReferenceID("PlaneCut.InputPlane", planeList[0].GetID()) 
          if fixCutGoesThroughTheMandibleTwiceChecked:
            dynamicModelerNodesList[i].AddNodeReferenceID("PlaneCut.InputPlane", planeToFixCutGoesThroughTheMandibleTwice.GetID())

      if vesselsModelNode:
        dynamicModelerNodesList = createListFromFolderName("Vessels Plane Cuts")
        for i in range(len(dynamicModelerNodesList)):
          dynamicModelerNodesList[i].SetNodeReferenceID("PlaneCut.InputModel", vesselsModelNode.GetID())

    inversePlaneCutsList = createListFromFolderName("Inverse Plane Cuts")
    inverseAppendList = createListFromFolderName("Inverse Append")
    numberOfFibulaPieces = len(createListFromFolderName("Bone Plane Cuts")) -1
    if (
      (len(inversePlaneCutsList) != numberOfFibulaPieces) or
      (len(inverseAppendList) != numberOfFibulaPieces)
    ):
      inverseMandibleReconstructionFolder = getFolder("Inverse mandible reconstruction", reset = True)
      setFolderItemVisibility(inverseMandibleReconstructionFolder, False)
      inversePlaneCutsFolder = getFolder("Inverse Plane Cuts", reset = True)
      inverseAppendFolder = getFolder("Inverse Append", reset = True)
      cutMandiblePiecesFolder = getFolder("Cut Mandible Pieces", reset = True)
      fullMandiblesFolder = getFolder("Full Mandibles", reset = True)

      qt.QTimer.singleShot(0, lambda: setFolderItemVisibility(fullMandiblesFolder, 0))

      for i in range(len(planeList)-1):
        modelNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
        modelNode.SetName("Mandible Segment {0}".format(i))
        modelNode.CreateDefaultDisplayNodes()
        modelDisplayNode = modelNode.GetDisplayNode()
        modelDisplayNode.SetVisibility2D(True)

        fullModelNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
        fullModelNode.SetName("Mandible {0}".format(i))
        fullModelNode.CreateDefaultDisplayNodes()
        fullModelDisplayNode = fullModelNode.GetDisplayNode()
        fullModelDisplayNode.SetVisibility2D(True)

        mandibleViewNode = slicer.mrmlScene.GetSingletonNode(slicer.MANDIBLE_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
        modelDisplayNode.AddViewNodeID(mandibleViewNode.GetID())
        fullModelDisplayNode.AddViewNodeID(mandibleViewNode.GetID())

        #Set color of the model
        aux = slicer.mrmlScene.GetNodeByID('vtkMRMLColorTableNodeFileMediumChartColors.txt')
        colorTable = aux.GetLookupTable()
        nColors = colorTable.GetNumberOfColors()
        ind = int((nColors-1) - i)
        colorwithalpha = colorTable.GetTableValue(ind)
        color = [colorwithalpha[0],colorwithalpha[1],colorwithalpha[2]]
        modelDisplayNode.SetColor(color)
        fullModelDisplayNode.SetColor(color)

        dynamicModelerNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLDynamicModelerNode")
        dynamicModelerNode.SetToolName("Plane cut")
        dynamicModelerNode.SetNodeReferenceID("PlaneCut.InputModel", mandibleModelNode.GetID())
        dynamicModelerNode.AddNodeReferenceID("PlaneCut.InputPlane", planeList[i+1].GetID())
        dynamicModelerNode.AddNodeReferenceID("PlaneCut.InputPlane", planeList[i].GetID()) 
        dynamicModelerNode.SetNodeReferenceID("PlaneCut.OutputNegativeModel", modelNode.GetID())
        dynamicModelerNode.SetAttribute("OperationType", "Difference")
        dynamicModelerNode.SetAttribute("CapSurface", "1")
        #slicer.modules.dynamicmodeler.logic().RunDynamicModelerTool(dynamicModelerNode)
        
        dynamicModelerNode2 = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLDynamicModelerNode")
        dynamicModelerNode2.SetToolName("Append")
        dynamicModelerNode2.SetNodeReferenceID("Append.InputModel", mandibleModelNode.GetID())
        dynamicModelerNode2.SetNodeReferenceID("Append.OutputModel", fullModelNode.GetID())

        moveNodeToFolder(dynamicModelerNode, inversePlaneCutsFolder)
        moveNodeToFolder(dynamicModelerNode2, inverseAppendFolder)
        moveNodeToFolder(modelNode, cutMandiblePiecesFolder)
        moveNodeToFolder(fullModelNode, fullMandiblesFolder)
        
    
    else:
      dynamicModelerNodesList = createListFromFolderName("Inverse Plane Cuts")
      for i in range(len(dynamicModelerNodesList)):
        dynamicModelerNodesList[i].SetNodeReferenceID("PlaneCut.InputModel", mandibleModelNode.GetID())

      dynamicModelerNodesList = createListFromFolderName("Inverse Append")
      for i in range(len(dynamicModelerNodesList)):
        dynamicModelerNodesList[i].SetNodeReferenceID("Append.InputModel", mandibleModelNode.GetID())

  @renderOnlyTheResultOfMethod
  def resetPlan(self):
    removeFolder(getFolder("Fibula planes"))
    removeFolder(getFolder("Bone Plane Cuts"))
    removeFolder(getFolder("Cut Bones"))
    removeFolder(getFolder("Transformed Fibula Pieces"))
    removeFolder(getFolder("Vessels Plane Cuts"))
    removeFolder(getFolder("Cut Vessels"))
    removeFolder(getFolder("Transformed Vessels Pieces"))
    #self.getParameterNode().SetParameter("fixCutGoesThroughTheMandibleTwiceCheckBoxChanged", str(True))
  
  @saveExecutedMethodWithTelemetry
  def hardVSPUpdate(self):
    self.resetPlan()
    self.onGenerateFibulaPlanesTimerTimeout()

  @saveExecutedMethodWithTelemetry
  def lockVSP(self, doLock):
    parameterNode = self.getParameterNode()
    parameterNode.SetParameter("lockVSP", str(doLock))

  def generateFibulaPlanesFibulaBonePiecesAndTransformThemToMandible(self):
    parameterNode = self.getParameterNode()
    useNonDecimatedModelsForPreviewChecked = parameterNode.GetParameter("useNonDecimatedModelsForPreview") == "True"
    nonDecimatedMandibleModelNode = parameterNode.GetNodeReference("mandibleModelNode")
    decimatedMandibleModelNode = parameterNode.GetNodeReference("decimatedMandibleModelNode")
    planeList = createListFromFolderName("Mandibular planes")
    includeVesselsOnPlan = parameterNode.GetParameter("includeVesselsOnPlan") == "True"

    if useNonDecimatedModelsForPreviewChecked:
      mandibleModelNode = nonDecimatedMandibleModelNode
    else:
      mandibleModelNode = decimatedMandibleModelNode

    #delete all folders because there is only one plane and show mandible model
    if len(planeList) <= 1:
      self.resetPlan()
      mandibleDisplayNode = mandibleModelNode.GetDisplayNode()
      mandibleDisplayNode.SetVisibility(True)
      return

    fibulaPlanesList = createListFromFolderName("Fibula planes")

    #delete all the folders that are not updated
    if (len(fibulaPlanesList) != (2*len(planeList) - 2)) or (len(fibulaPlanesList) == 0):
      removeFolder(getFolder("Bone Plane Cuts"))
      removeFolder(getFolder("Cut Bones"))
      removeFolder(getFolder("Transformed Fibula Pieces"))
      removeFolder(getFolder("Vessels Plane Cuts"))
      removeFolder(getFolder("Cut Vessels"))
      removeFolder(getFolder("Transformed Vessels Pieces"))
      fibulaPlanesFolder = getFolder("Fibula planes", reset = True)
      fibulaPlanesList = createListFromFolderName("Fibula planes")
      #Create fibula planes and set their size
      self.createFibulaPlanesFromMandiblePlanesAndFibulaAxis(planeList,fibulaPlanesList)

    self.transformFibulaPlanes()

    kindOfMandibleResection = parameterNode.GetParameter("kindOfMandibleResection")
    if kindOfMandibleResection == "Hemimandibulectomy":
      # this is needed because otherwise decimation will make rendering of one mandible piece fail
      parameterNode.SetParameter("useNonDecimatedModelsForPreview", "True")

    self.createAndUpdateDynamicModelerNodes()

    # the plane cuts are made in world coordinates, so the fibula planes (hardened by transformFibulaPlanes) and the
    #   cut bones and vessels (they may be new) get the fibula normalization of the fibula model before the cuts
    self.updateNormalizationFibulaLineTransform(None)
  
    self.updateFibulaPieces()
    
    self.updateVesselsPieces()

    self.updateInverseMandiblePieces()

    self.tranformFibulaPiecesToMandible()

    if includeVesselsOnPlan:
      self.tranformVesselsPiecesToMandible()

    # self.tranformMandiblePiecesToFibula()

    self.setRedSliceForModelsDisplayNodes()
    self.setRedSliceForMarkupsDisplayNodes()

    self.updateNormalizationFibulaLineTransform(None)

  def reorderMandiblePlanes(self):
    planeList = createListFromFolderName("Mandibular planes")
    parameterNode = self.getParameterNode()
    mandibularCurve = parameterNode.GetNodeReference("mandibleCurve")

    if len(planeList) < 2:
      return
    
    reverseOrder = False
    mandiblePlanesIndicesList = []
    if len(planeList) == 2:
      #Determinate plane creation direction and set up dynamic modeler
      planeOriginStart = np.zeros(3)
      planeOriginEnd = np.zeros(3)
      planeList[0].GetNthControlPointPosition(0,planeOriginStart)
      planeList[1].GetNthControlPointPosition(0,planeOriginEnd)
      closestCurvePointStart = [0,0,0]
      closestCurvePointEnd = [0,0,0]
      closestCurvePointIndexStart = mandibularCurve.GetClosestPointPositionAlongCurveWorld(planeOriginStart,closestCurvePointStart)
      closestCurvePointIndexEnd = mandibularCurve.GetClosestPointPositionAlongCurveWorld(planeOriginEnd,closestCurvePointEnd)
      mandiblePlanesIndicesList.append([
        planeList[0],
        closestCurvePointIndexStart
      ])
      mandiblePlanesIndicesList.append([
        planeList[1],
        closestCurvePointIndexEnd
      ])
    else:
      #there are n mandible planes
      originsList = []
      mandiblePlanesIndicesList = []
      for i in range(len(planeList)):
        planeOrigin = np.zeros(3)
        planeList[i].GetNthControlPointPosition(0,planeOrigin)
        originsList.append(planeOrigin)
        closestCurvePoint = [0,0,0]
        closestCurvePointIndex = mandibularCurve.GetClosestPointPositionAlongCurveWorld(
          planeOrigin,closestCurvePoint
        )
        mandiblePlanesIndicesList.append([
          planeList[i],
          closestCurvePointIndex
        ])

      normalOfPoints = getBestFittingPlaneNormalFromPoints(
        np.array(
            originsList
        )
      )

      curvePoints = slicer.util.arrayFromMarkupsCurvePoints(mandibularCurve)
      bestFittingPlaneNormalOfCurvePoints = getBestFittingPlaneNormalFromPoints(curvePoints)
      
      reverseOrder = vtk.vtkMath.Dot(normalOfPoints,bestFittingPlaneNormalOfCurvePoints) < 0

      mandiblePlanesIndicesList.sort(key=lambda item: item[1], reverse=reverseOrder)

    #print(mandiblePlanesIndicesList)

    mandibularPlanesFolder2 = getFolder("Mandibular planes 2")

    for i in range(len(mandiblePlanesIndicesList)):
      mandiblePlane = mandiblePlanesIndicesList[i][0]
      moveNodeToFolder(mandiblePlane, mandibularPlanesFolder2)

    removeFolder(getFolder("Mandibular planes"))
    renameFolder(mandibularPlanesFolder2,"Mandibular planes")

  def getBoneOfCurrentScalarVolume(self):
    """
    Returns "fibula" or "mandible" depending on which bone centroid is closer to the center
    of the currentScalarVolume. Returns "" when it can't be decided because there is no
    currentScalarVolume or the bone models were not created yet
    """
    parameterNode = self.getParameterNode()
    scalarVolume = parameterNode.GetNodeReference("currentScalarVolume")
    fibulaCentroidX = parameterNode.GetParameter("fibulaCentroidX")
    fibulaCentroidY = parameterNode.GetParameter("fibulaCentroidY")
    fibulaCentroidZ = parameterNode.GetParameter("fibulaCentroidZ")
    mandibleCentroidX = parameterNode.GetParameter("mandibleCentroidX")
    mandibleCentroidY = parameterNode.GetParameter("mandibleCentroidY")
    mandibleCentroidZ = parameterNode.GetParameter("mandibleCentroidZ")

    if (scalarVolume is None) or (fibulaCentroidX == "") or (mandibleCentroidX == ""):
      return ""

    fibulaCentroid = np.array([float(fibulaCentroidX),float(fibulaCentroidY),float(fibulaCentroidZ)])
    mandibleCentroid = np.array([float(mandibleCentroidX),float(mandibleCentroidY),float(mandibleCentroidZ)])

    bounds = [0,0,0,0,0,0]
    scalarVolume.GetBounds(bounds)
    bounds = np.array(bounds)
    centerOfScalarVolume = np.array([(bounds[0]+bounds[1])/2,(bounds[2]+bounds[3])/2,(bounds[4]+bounds[5])/2])

    if np.linalg.norm(fibulaCentroid-centerOfScalarVolume) < np.linalg.norm(mandibleCentroid-centerOfScalarVolume):
      return "fibula"
    else:
      return "mandible"

  def setRedSliceForModelsDisplayNodes(self):
    redSliceNode = slicer.mrmlScene.GetSingletonNode("Red", "vtkMRMLSliceNode")
    if redSliceNode is None:
      # no slice views (e.g. running without main window)
      return

    parameterNode = self.getParameterNode()
    boneOfCurrentScalarVolume = self.getBoneOfCurrentScalarVolume()

    fibulaSurgicalGuideBase = parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel")
    mandibleSurgicalGuideBase = parameterNode.GetNodeReference("mandibleSurgicalGuideBaseModel")
    bothSidesMandibleGuideBaseModel = parameterNode.GetNodeReference("bothSidesMandibleGuideBaseModel")
    cutBonesList = createListFromFolderName("Cut Bones")
    transformedFibulaPiecesList = createListFromFolderName("Transformed Fibula Pieces")
    transformedMandiblePiecesList = createListFromFolderName("Transformed Mandible Pieces")
    transformedFullMandiblesList = createListFromFolderName("Transformed Full Mandible")
    cutMandiblePiecesList = createListFromFolderName("Cut Mandible Pieces")
    interCondylarBeamBox = parameterNode.GetNodeReference("interCondylarBeamBox")
    mandibleBridgeTube = parameterNode.GetNodeReference("mandibleBridgeTube")
    biggerSawBoxesModelsList = createListFromFolderName("biggerSawBoxes Models")
    biggerMiterBoxesList = createListFromFolderName("biggerMiterBoxes Models")

    fibulaModelsList = cutBonesList[0:-1] + transformedMandiblePiecesList + transformedFullMandiblesList + [fibulaSurgicalGuideBase] + biggerMiterBoxesList
    mandibleModelsList = cutBonesList[-1:] + transformedFibulaPiecesList + cutMandiblePiecesList + [interCondylarBeamBox, mandibleBridgeTube, mandibleSurgicalGuideBase, bothSidesMandibleGuideBaseModel] + biggerSawBoxesModelsList

    if boneOfCurrentScalarVolume == "fibula":
      #When fibulaScalarVolume:
      addIterationList = fibulaModelsList
      removeIterationList = mandibleModelsList

    elif boneOfCurrentScalarVolume == "mandible":
      #When mandibleScalarVolume:
      addIterationList = mandibleModelsList
      removeIterationList = fibulaModelsList

    else:
      #When there is no scalarVolume the red slice has no bone context, so none of them is shown there
      addIterationList = []
      removeIterationList = fibulaModelsList + mandibleModelsList

    for i in range(len(removeIterationList)):
      if removeIterationList[i] is not None:
        displayNode = removeIterationList[i].GetDisplayNode()
        displayNode.RemoveViewNodeID(redSliceNode.GetID())

    for i in range(len(addIterationList)):
      if addIterationList[i] is not None:
        displayNode = addIterationList[i].GetDisplayNode()
        displayNode.AddViewNodeID(redSliceNode.GetID())

  def setRedSliceForMarkupsDisplayNodes(self):
    redSliceNode = slicer.mrmlScene.GetSingletonNode("Red", "vtkMRMLSliceNode")
    if redSliceNode is None:
      # no slice views (e.g. running without main window)
      return

    parameterNode = self.getParameterNode()
    boneOfCurrentScalarVolume = self.getBoneOfCurrentScalarVolume()

    # if set to None or [] is because I don't consider them important to be shown in the red slice
    fibulaLine = None
    fibulaFiducialList = parameterNode.GetNodeReference("fibulaFiducialList")
    miterBoxDirectionLine = parameterNode.GetNodeReference("miterBoxDirectionLine")
    fibulaPlanesList = []
    mandibleCurve = parameterNode.GetNodeReference("mandibleCurve")
    mandibleFiducialList = parameterNode.GetNodeReference("mandibleFiducialList")
    interCondylarBeamLine = parameterNode.GetNodeReference("interCondylarBeamLine")
    mandibleBridgeCurve = parameterNode.GetNodeReference("mandibleBridgeCurve")
    leftSideMandibleGuideBaseCurve = None
    rightSideMandibleGuideBaseCurve = None
    plateCurve = parameterNode.GetNodeReference("plateCurve")
    dentalImplantsFiducialList = parameterNode.GetNodeReference("dentalImplantsFiducialList")
    mandibularPlanesList = []
    sawBoxesPlanesList = createListFromFolderName("sawBoxes Planes")
    dentalImplantsPlanesList = createListFromFolderName("dentalImplants Planes")

    fibulaMarkupsList = [fibulaLine, fibulaFiducialList, miterBoxDirectionLine] + fibulaPlanesList
    mandibleMarkupsList = (
      [mandibleCurve, mandibleFiducialList, interCondylarBeamLine, mandibleBridgeCurve,
       leftSideMandibleGuideBaseCurve, rightSideMandibleGuideBaseCurve, plateCurve, dentalImplantsFiducialList]
      + mandibularPlanesList + sawBoxesPlanesList + dentalImplantsPlanesList
    )

    if boneOfCurrentScalarVolume == "fibula":
      #When fibulaScalarVolume:
      addIterationList = fibulaMarkupsList
      removeIterationList = mandibleMarkupsList

    elif boneOfCurrentScalarVolume == "mandible":
      #When mandibleScalarVolume:
      addIterationList = mandibleMarkupsList
      removeIterationList = fibulaMarkupsList

    else:
      #When there is no scalarVolume the red slice has no bone context, so none of them is shown there
      addIterationList = []
      removeIterationList = fibulaMarkupsList + mandibleMarkupsList

    for i in range(len(removeIterationList)):
      if removeIterationList[i] is not None:
        displayNode = removeIterationList[i].GetDisplayNode()
        displayNode.RemoveViewNodeID(redSliceNode.GetID())

    for i in range(len(addIterationList)):
      if addIterationList[i] is not None:
        displayNode = addIterationList[i].GetDisplayNode()
        displayNode.AddViewNodeID(redSliceNode.GetID())

  def getAxes1ToWorldRotationMatrix(self,axis1X,axis1Y,axis1Z):
    "rotationMatrix is the transpose of a non-translation changeOfFrameMatrix"
    axes1ToWorldRotationMatrix = vtk.vtkMatrix4x4()
    axes1ToWorldRotationMatrix.DeepCopy((1, 0, 0, 0,
                                         0, 1, 0, 0,
                                         0, 0, 1, 0,
                                         0, 0, 0, 1))
    
    axes1ToWorldRotationMatrix.SetElement(0,0,axis1X[0])
    axes1ToWorldRotationMatrix.SetElement(0,1,axis1X[1])
    axes1ToWorldRotationMatrix.SetElement(0,2,axis1X[2])
    axes1ToWorldRotationMatrix.SetElement(1,0,axis1Y[0])
    axes1ToWorldRotationMatrix.SetElement(1,1,axis1Y[1])
    axes1ToWorldRotationMatrix.SetElement(1,2,axis1Y[2])
    axes1ToWorldRotationMatrix.SetElement(2,0,axis1Z[0])
    axes1ToWorldRotationMatrix.SetElement(2,1,axis1Z[1])
    axes1ToWorldRotationMatrix.SetElement(2,2,axis1Z[2])

    return axes1ToWorldRotationMatrix
  
  def getAxes1ToAxes2RotationMatrix(self,axes1ToWorldRotationMatrix,axes2ToWorldRotationMatrix):
    worldToAxes2RotationMatrix = vtk.vtkMatrix4x4()
    worldToAxes2RotationMatrix.DeepCopy(axes2ToWorldRotationMatrix)
    worldToAxes2RotationMatrix.Invert()
    
    axes1ToAxes2RotationMatrix = vtk.vtkMatrix4x4()
    vtk.vtkMatrix4x4.Multiply4x4(worldToAxes2RotationMatrix, axes1ToWorldRotationMatrix, axes1ToAxes2RotationMatrix)

    return axes1ToAxes2RotationMatrix
  
  def getAxes1ToWorldChangeOfFrameMatrix(self,axis1X,axis1Y,axis1Z,axisOrigin):
    axes1ToWorldChangeOfFrameMatrix = vtk.vtkMatrix4x4()
    axes1ToWorldChangeOfFrameMatrix.DeepCopy((1, 0, 0, 0,
                                          0, 1, 0, 0,
                                          0, 0, 1, 0,
                                          0, 0, 0, 1))
    axes1ToWorldChangeOfFrameMatrix.SetElement(0,0,axis1X[0])
    axes1ToWorldChangeOfFrameMatrix.SetElement(1,0,axis1X[1])
    axes1ToWorldChangeOfFrameMatrix.SetElement(2,0,axis1X[2])
    axes1ToWorldChangeOfFrameMatrix.SetElement(0,1,axis1Y[0])
    axes1ToWorldChangeOfFrameMatrix.SetElement(1,1,axis1Y[1])
    axes1ToWorldChangeOfFrameMatrix.SetElement(2,1,axis1Y[2])
    axes1ToWorldChangeOfFrameMatrix.SetElement(0,2,axis1Z[0])
    axes1ToWorldChangeOfFrameMatrix.SetElement(1,2,axis1Z[1])
    axes1ToWorldChangeOfFrameMatrix.SetElement(2,2,axis1Z[2])
    axes1ToWorldChangeOfFrameMatrix.SetElement(0,3,axisOrigin[0])
    axes1ToWorldChangeOfFrameMatrix.SetElement(1,3,axisOrigin[1])
    axes1ToWorldChangeOfFrameMatrix.SetElement(2,3,axisOrigin[2])
    return axes1ToWorldChangeOfFrameMatrix

  def getAxes1ToAxes2RegistrationTransformMatrix(self,axes1ToWorldChangeOfFrameMatrix,axes2ToWorldChangeOfFrameMatrix):
    worldToAxes1ChangeOfFrameMatrix = vtk.vtkMatrix4x4()
    worldToAxes1ChangeOfFrameMatrix.DeepCopy(axes1ToWorldChangeOfFrameMatrix)
    worldToAxes1ChangeOfFrameMatrix.Invert()
    axes1ToAxes2RegistrationTransformMatrix = vtk.vtkMatrix4x4()
    vtk.vtkMatrix4x4.Multiply4x4(axes2ToWorldChangeOfFrameMatrix, worldToAxes1ChangeOfFrameMatrix, axes1ToAxes2RegistrationTransformMatrix)
    return axes1ToAxes2RegistrationTransformMatrix

  @saveExecutedMethodWithTelemetry
  def makeModels(self):
    setBRPLayout()
    slicer.util.resetSliceViews()

    parameterNode = self.getParameterNode()
    parameterNode.SetParameter("currentlyProcessing", str(True))
    fibulaSegmentation = parameterNode.GetNodeReference("fibulaSegmentation")
    fibulaSegment = parameterNode.GetParameter("fibulaSegment")
    mandibularSegmentation = parameterNode.GetNodeReference("mandibularSegmentation")
    mandibularSegment = parameterNode.GetParameter("mandibularSegment")
    vesselsSegmentation = parameterNode.GetNodeReference("vesselsSegmentation")
    vesselsSegment = parameterNode.GetParameter("vesselsSegment")
    useNonDecimatedModelsForPreviewChecked = parameterNode.GetParameter("useNonDecimatedModelsForPreview") == "True"

    wasModified = parameterNode.StartModify()

    segmentationModelsFolder = getFolder("Segmentation Models", reset = True)
    
    fibulaModelNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", "fibula")
    mandibleModelNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", "mandible")
    decimatedFibulaModelNode = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','decimatedFibula')
    decimatedMandibleModelNode = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','decimatedMandible')
    segmentations = [fibulaSegmentation,mandibularSegmentation]
    models = [fibulaModelNode,mandibleModelNode]
    decimatedModels = [decimatedFibulaModelNode,decimatedMandibleModelNode]
    segmentNames = ["Fibula","Mandible"]
    segmentIDs = [fibulaSegment,mandibularSegment]
    laterality = [parameterNode.GetParameter("donorLeg") + " ", ""]
    if vesselsSegmentation is not None and vesselsSegment != "":
      vesselsModelNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", "vessels")
      decimatedVesselsModelNode = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','decimatedVessels')
      segmentations.append(vesselsSegmentation)
      models.append(vesselsModelNode)
      decimatedModels.append(decimatedVesselsModelNode)
      segmentNames.append("Vessels")
      segmentIDs.append(vesselsSegment)
      laterality.append("")

    for i in range(len(models)):
      models[i].CreateDefaultDisplayNodes()
      decimatedModels[i].CreateDefaultDisplayNodes()

      seg = segmentations[i]
      seg.GetSegmentation().CreateRepresentation(slicer.vtkSegmentationConverter.GetSegmentationClosedSurfaceRepresentationName())
      name = laterality[i] + segmentNames[i]
      segmentID = segmentIDs[i]
      segment = seg.GetSegmentation().GetSegment(segmentID)
      segDisplayNode = seg.GetDisplayNode()
      segDisplayNode.SetVisibility(False)

      logic = slicer.modules.segmentations.logic()
      # this replaces original model names by segment names
      logic.ExportSegmentToRepresentationNode(segment, models[i])

      modelDisplayNode = models[i].GetDisplayNode()

      decimatedModelDisplayNode = decimatedModels[i].GetDisplayNode()
      decimatedModelDisplayNode.SetColor(models[i].GetDisplayNode().GetColor())

      param = {
              "inputModel": models[i],
              "outputModel": decimatedModels[i],
              "reductionFactor": 0.95,
              "method": "FastQuadric"
              }

      slicer.cli.runSync(slicer.modules.decimation, parameters=param)

      moveNodeToFolder(models[i], segmentationModelsFolder)
      moveNodeToFolder(decimatedModels[i], segmentationModelsFolder)

      if (i==0) or (i==2):
        singletonTag = slicer.FIBULA_VIEW_SINGLETON_TAG
      else:
        singletonTag = slicer.MANDIBLE_VIEW_SINGLETON_TAG
      viewNode = slicer.mrmlScene.GetSingletonNode(singletonTag, "vtkMRMLViewNode")
      cameraNode = slicer.modules.cameras.logic().GetViewActiveCameraNode(viewNode)

      modelDisplayNode.AddViewNodeID(viewNode.GetID())
      decimatedModelDisplayNode.AddViewNodeID(viewNode.GetID())

      centroid = getCentroid(models[i])
      if (i==0) or (i==2):
        viewUpDirection = np.array([0.,1.,0.])
        cameraDirection = np.array([1.,0.,0.])
      else:
        viewUpDirection = np.array([0.,0.,1.])
        cameraDirection = np.array([0.,-1.,0.])
      if (i==0) or (i==1):
        cameraNode.SetPosition(centroid-cameraDirection*300)
        cameraNode.SetFocalPoint(centroid)
        cameraNode.SetViewUp(viewUpDirection)
        cameraNode.ResetClippingRange()

      if (i==0):
        parameterNode.SetParameter("fibulaCentroidX",str(centroid[0]))
        parameterNode.SetParameter("fibulaCentroidY",str(centroid[1]))
        parameterNode.SetParameter("fibulaCentroidZ",str(centroid[2]))
      elif (i==1):
        parameterNode.SetParameter("mandibleCentroidX",str(centroid[0]))
        parameterNode.SetParameter("mandibleCentroidY",str(centroid[1]))
        parameterNode.SetParameter("mandibleCentroidZ",str(centroid[2]))

      if i==0:
        fibulaSegmentID = segmentID

    fibulaModelNode.SetName("fibula")
    mandibleModelNode.SetName("mandible")
    if vesselsSegmentation is not None and vesselsSegment != "":
      vesselsModelNode.SetName("vessels")

    parameterNode.SetNodeReferenceID("fibulaModelNode", fibulaModelNode.GetID())
    parameterNode.SetNodeReferenceID("mandibleModelNode", mandibleModelNode.GetID())
    parameterNode.SetNodeReferenceID("decimatedFibulaModelNode", decimatedFibulaModelNode.GetID())
    parameterNode.SetNodeReferenceID("decimatedMandibleModelNode", decimatedMandibleModelNode.GetID())
    if vesselsSegmentation is not None and vesselsSegment != "":
      parameterNode.SetNodeReferenceID("vesselsModelNode", vesselsModelNode.GetID())
      parameterNode.SetNodeReferenceID("decimatedVesselsModelNode", decimatedVesselsModelNode.GetID())

    decimatedFibulaModelNode.SetAndObserveMesh(calculateNormals(decimatedFibulaModelNode.GetMesh()))
    decimatedMandibleModelNode.SetAndObserveMesh(calculateNormals(decimatedMandibleModelNode.GetMesh()))
    if vesselsSegmentation is not None and vesselsSegment != "":
      decimatedVesselsModelNode.SetAndObserveMesh(calculateNormals(decimatedVesselsModelNode.GetMesh()))

    self.autocreateFibulaLine(fibulaSegmentID, fibulaSegmentation)

    parameterNode.EndModify(wasModified)

    if USING_GUI:
      slicer.util.forceRenderAllViews()

    parameterNode.SetParameter("currentlyProcessing", str(False))

  def autocreateFibulaLine(self, segmentID, segmentationNode):
    obbOrigin, obbDiameters, principalZAxis = getSegmentStatistics(segmentID, segmentationNode)

    safeDistanceToFibulaTip = float(self.getParameterNode().GetParameter("safeDistanceToFibulaTip_mm"))

    superiorDirection = np.array([0.,0.,1.])
    # the next if expression body is not intuitive but its because of how segmentStatistics works
    if vtk.vtkMath.Dot(principalZAxis, superiorDirection) > 0:
      startPoint = obbOrigin
      endPoint = obbOrigin + principalZAxis*obbDiameters[2]
      fibulaFirstPoint = startPoint + principalZAxis*safeDistanceToFibulaTip
      fibulaLastPoint = endPoint - principalZAxis*safeDistanceToFibulaTip
    else:
      startPoint = obbOrigin + principalZAxis*obbDiameters[2]
      endPoint = obbOrigin
      fibulaFirstPoint = startPoint - principalZAxis*safeDistanceToFibulaTip
      fibulaLastPoint = endPoint + principalZAxis*safeDistanceToFibulaTip

    print("principalZAxis: " + str(principalZAxis))
    print("obbDiameters[2]: " + str(obbDiameters[2]))
    print("obbOrigin: " + str(obbOrigin))
    print("startPoint: " + str(startPoint))
    print("endPoint: " + str(endPoint))
    print("fibulaFirstPoint: " + str(fibulaFirstPoint))
    print("fibulaLastPoint: " + str(fibulaLastPoint))

    self.getFibulaLine().RemoveAllControlPoints()
    self.getFibulaLine().AddControlPoint(fibulaFirstPoint)
    self.getFibulaLine().AddControlPoint(fibulaLastPoint)

  # WORKAROUND
  def runPlaneCutDynamicModelerNode(self, dynamicModelerNode):
    # Workaround for a bug of the Dynamic Modeler plane cut tool (up to at least Slicer 5.12.4):
    # the end cap is generated from the input mesh of the previous run of the tool, so the first run
    # after the tool instance is created (new node or scene load) or after its input model, mesh or
    # parent transform changed produces an uncapped output. The tool is run again in that case.
    # Upstream fix: https://github.com/Slicer/SlicerSurfaceToolbox (vtkSlicerDynamicModelerPlaneCutTool)
    dynamicModelerLogic = slicer.modules.dynamicmodeler.logic()
    dynamicModelerLogic.RunDynamicModelerTool(dynamicModelerNode)

    # the tool caps by default when the attribute is not set (e.g. nodes from scenes saved with older BRP versions)
    capSurface = dynamicModelerNode.GetAttribute("CapSurface")
    if (capSurface is not None) and (capSurface != "1"):
      return

    tool = dynamicModelerLogic.GetDynamicModelerTool(dynamicModelerNode)
    if tool is None:
      return

    inputModel = dynamicModelerNode.GetNodeReference("PlaneCut.InputModel")
    capInputState = ""
    if inputModel is not None:
      capInputState = inputModel.GetID()
      if inputModel.GetMesh() is not None:
        capInputState += ":" + str(inputModel.GetMesh().GetMTime())
      parentTransformNode = inputModel.GetParentTransformNode()
      if parentTransformNode is not None:
        capInputState += ":" + parentTransformNode.GetID() + ":" + str(parentTransformNode.GetMTime())

    # the state is stored on the tool instance itself so it does not outlive the tool
    if tool.GetObjectName() != capInputState:
      tool.SetObjectName(capInputState)
      dynamicModelerLogic.RunDynamicModelerTool(dynamicModelerNode)

  def updateFibulaPieces(self):
    planeCutsList = createListFromFolderName("Bone Plane Cuts")
    for i in range(len(planeCutsList)):
      self.runPlaneCutDynamicModelerNode(planeCutsList[i])
    
    # update resected mandible model according to the kindOfMandibleResection
    resectedMandibleModel = None
    cutBonesList = createListFromFolderName("Cut Bones")
    for i in range(len(cutBonesList)):
      if cutBonesList[i].GetAttribute("isResectedMandibleModel") == "True":
        resectedMandibleModel = cutBonesList[i]
        break
    
    if resectedMandibleModel is None:
      return
    self.filterOutUnconnectedModelPiecesAccordingToKindOfMandibleResection(resectedMandibleModel)

  def filterOutUnconnectedModelPiecesAccordingToKindOfMandibleResection(self, modelPieces):
    parameterNode = self.getParameterNode()
    kindOfMandibleResection = parameterNode.GetParameter("kindOfMandibleResection")
    if kindOfMandibleResection == "Segmental Mandibulectomy":
      return
    elif kindOfMandibleResection == "Hemimandibulectomy":
      rightMandiblePlane, leftMandiblePlane = self.getRightAndLeftMandibleResectionPlanes()
      mandibleSideToRemove = parameterNode.GetParameter("mandibleSideToRemove")
      if mandibleSideToRemove == "Removing right side":
        nearestPlane = leftMandiblePlane
      elif mandibleSideToRemove == "Removing left side":
        nearestPlane = rightMandiblePlane
      nearestPlaneOrigin = np.zeros(3)
      nearestPlane.GetNthControlPointPosition(0,nearestPlaneOrigin)
      #
      cleanPolyData = vtk.vtkCleanPolyData()
      cleanPolyData.SetInputData(modelPieces.GetPolyData())
      cleanPolyData.Update()
      # connectivity filter with point seed
      connectivityFilter = vtk.vtkPolyDataConnectivityFilter()
      connectivityFilter.SetInputData(cleanPolyData.GetOutput())
      connectivityFilter.SetExtractionModeToClosestPointRegion()
      connectivityFilter.SetClosestPoint(nearestPlaneOrigin)
      connectivityFilter.Update()
      closestRegion = vtk.vtkPolyData()
      closestRegion.DeepCopy(connectivityFilter.GetOutput())
      #
      modelPieces.SetAndObservePolyData(calculateNormals(closestRegion))

  def updateVesselsPieces(self):
    parameterNode = self.getParameterNode()
    
    includeVesselsOnPlan = parameterNode.GetParameter("includeVesselsOnPlan") == "True"
    if not includeVesselsOnPlan:
      return
    
    vesselsPlaneCutsList = createListFromFolderName("Vessels Plane Cuts")
    for i in range(len(vesselsPlaneCutsList)):
      self.runPlaneCutDynamicModelerNode(vesselsPlaneCutsList[i])

  def updateInverseMandiblePieces(self):
    inversePlaneCutsList = createListFromFolderName("Inverse Plane Cuts")
    for i in range(len(inversePlaneCutsList)):
      self.runPlaneCutDynamicModelerNode(inversePlaneCutsList[i])

    inverseAppendList = createListFromFolderName("Inverse Append")
    for i in range(len(inverseAppendList)):
      slicer.modules.dynamicmodeler.logic().RunDynamicModelerTool(inverseAppendList[i])

  def tranformMandiblePiecesToFibula(self):
    mandible2FibulaTransformsList = createListFromFolderName("Mandible2Fibula transforms")
    transformedMandiblePiecesFolder = getFolder("Transformed Mandible Pieces", reset = True)
    transformedFullMandiblesFolder = getFolder("Transformed Full Mandible", reset = True)

    cutMandiblePiecesList = createListFromFolderName("Cut Mandible Pieces")
    for i in range(len(cutMandiblePiecesList)):
      transformedMandiblePiece = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode',slicer.mrmlScene.GetUniqueNameByString('Transformed ' + cutMandiblePiecesList[i].GetName()))
      transformedMandiblePiece.CreateDefaultDisplayNodes()
      transformedMandiblePiece.CopyContent(cutMandiblePiecesList[i])
      transformedMandiblePieceDisplayNode = transformedMandiblePiece.GetDisplayNode()
      transformedMandiblePieceDisplayNode.SetColor(cutMandiblePiecesList[i].GetDisplayNode().GetColor())
      transformedMandiblePieceDisplayNode.SetVisibility2D(True)

      fibulaViewNode = slicer.mrmlScene.GetSingletonNode(slicer.FIBULA_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
      transformedMandiblePieceDisplayNode.AddViewNodeID(fibulaViewNode.GetID())

      transformedMandiblePiece.SetAndObserveTransformNodeID(mandible2FibulaTransformsList[i].GetID())
      transformedMandiblePieceTransformationSuccess = transformedMandiblePiece.HardenTransform()
      if not (transformedMandiblePieceTransformationSuccess):
        Exception('Hardening transforms was not successful')

      moveNodeToFolder(transformedMandiblePiece, transformedMandiblePiecesFolder)

    mandibleList = createListFromFolderName("Full Mandibles")
    for i in range(len(mandibleList)):
      transformedMandible = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode',slicer.mrmlScene.GetUniqueNameByString('Transformed ' + mandibleList[i].GetName()))
      transformedMandible.CreateDefaultDisplayNodes()
      transformedMandible.CopyContent(mandibleList[i])
      transformedMandibleDisplayNode = transformedMandible.GetDisplayNode()
      transformedMandibleDisplayNode.SetColor(mandibleList[i].GetDisplayNode().GetColor())
      transformedMandibleDisplayNode.SetVisibility2D(True)

      fibulaViewNode = slicer.mrmlScene.GetSingletonNode(slicer.FIBULA_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
      transformedMandibleDisplayNode.AddViewNodeID(fibulaViewNode.GetID())

      transformedMandible.SetAndObserveTransformNodeID(mandible2FibulaTransformsList[i].GetID())
      transformedMandibleTransformationSuccess = transformedMandible.HardenTransform()
      if not (transformedMandibleTransformationSuccess):
        Exception('Hardening transforms was not successful')

      moveNodeToFolder(transformedMandible, transformedFullMandiblesFolder)

    qt.QTimer.singleShot(0, lambda: setFolderItemVisibility(transformedFullMandiblesFolder, 1))

  def tranformFibulaPiecesToMandible(self):
    parameterNode = self.getParameterNode()
    planeList = createListFromFolderName("Mandibular planes")

    bonePiecesTransformFolder = getFolder("Bone Pieces Transforms", reset = True)
    transformedFibulaPiecesFolder = getFolder("Transformed Fibula Pieces", reset = True)

    cutBonesList = createListFromFolderName("Cut Bones")
    for i in range(len(cutBonesList)-1):
      fibulaToMandibleRegistrationTransformMatrix = vtk.vtkMatrix4x4()
      fibulaToMandibleRegistrationTransformMatrix.DeepCopy(self.mandibleToFibulaRegistrationTransformMatricesList[i])
      fibulaToMandibleRegistrationTransformMatrix.Invert()

      fibulaPieceToMandibleAxisTransformNode = slicer.vtkMRMLLinearTransformNode()
      fibulaPieceToMandibleAxisTransformNode.SetName("Fibula Segment {0} Transform".format(i))
      slicer.mrmlScene.AddNode(fibulaPieceToMandibleAxisTransformNode)

      fibulaPieceToMandibleAxisTransformNode.SetMatrixTransformToParent(fibulaToMandibleRegistrationTransformMatrix)
      fibulaPieceToMandibleAxisTransformNode.UpdateScene(slicer.mrmlScene)

      transformedFibulaPiece = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode',slicer.mrmlScene.GetUniqueNameByString('Transformed ' + cutBonesList[i].GetName()))
      transformedFibulaPiece.CreateDefaultDisplayNodes()
      transformedFibulaPiece.CopyContent(cutBonesList[i])
      transformedFibulaPieceDisplayNode = transformedFibulaPiece.GetDisplayNode()
      transformedFibulaPieceDisplayNode.SetColor(cutBonesList[i].GetDisplayNode().GetColor())
      transformedFibulaPieceDisplayNode.SetVisibility2D(True)

      mandibleViewNode = slicer.mrmlScene.GetSingletonNode(slicer.MANDIBLE_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
      transformedFibulaPieceDisplayNode.AddViewNodeID(mandibleViewNode.GetID())

      transformedFibulaPiece.SetAndObserveTransformNodeID(fibulaPieceToMandibleAxisTransformNode.GetID())
      transformedFibulaPieceTransformationSuccess = transformedFibulaPiece.HardenTransform()
      if not (transformedFibulaPieceTransformationSuccess):
        Exception('Hardening transforms was not successful')

      moveNodeToFolder(transformedFibulaPiece, transformedFibulaPiecesFolder)
      moveNodeToFolder(fibulaPieceToMandibleAxisTransformNode, bonePiecesTransformFolder)

  def tranformVesselsPiecesToMandible(self):
    vesselsPiecesTransformFolder = getFolder("Vessels Pieces Transforms", reset = True)
    transformedVesselsPiecesFolder = getFolder("Transformed Vessels Pieces", reset = True)

    cutVesselsList = createListFromFolderName("Cut Vessels")
    for i in range(len(cutVesselsList)):
      fibulaToMandibleRegistrationTransformMatrix = vtk.vtkMatrix4x4()
      fibulaToMandibleRegistrationTransformMatrix.DeepCopy(self.mandibleToFibulaRegistrationTransformMatricesList[i])
      fibulaToMandibleRegistrationTransformMatrix.Invert()

      vesselsPieceToMandibleAxisTransformNode = slicer.vtkMRMLLinearTransformNode()
      vesselsPieceToMandibleAxisTransformNode.SetName("Vessels Segment {0} Transform".format(i))
      slicer.mrmlScene.AddNode(vesselsPieceToMandibleAxisTransformNode)

      vesselsPieceToMandibleAxisTransformNode.SetMatrixTransformToParent(fibulaToMandibleRegistrationTransformMatrix)
      vesselsPieceToMandibleAxisTransformNode.UpdateScene(slicer.mrmlScene)

      transformedVesselsPiece = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode',slicer.mrmlScene.GetUniqueNameByString('Transformed ' + cutVesselsList[i].GetName()))
      transformedVesselsPiece.CreateDefaultDisplayNodes()
      transformedVesselsPiece.CopyContent(cutVesselsList[i])
      transformedVesselsPieceDisplayNode = transformedVesselsPiece.GetDisplayNode()
      transformedVesselsPieceDisplayNode.SetColor(cutVesselsList[i].GetDisplayNode().GetColor())
      transformedVesselsPieceDisplayNode.SetVisibility2D(True)

      mandibleViewNode = slicer.mrmlScene.GetSingletonNode(slicer.MANDIBLE_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
      transformedVesselsPieceDisplayNode.AddViewNodeID(mandibleViewNode.GetID())

      transformedVesselsPiece.SetAndObserveTransformNodeID(vesselsPieceToMandibleAxisTransformNode.GetID())
      transformedVesselsPieceTransformationSuccess = transformedVesselsPiece.HardenTransform()
      if not (transformedVesselsPieceTransformationSuccess):
        Exception('Hardening transforms was not successful')

      moveNodeToFolder(transformedVesselsPiece, transformedVesselsPiecesFolder)
      moveNodeToFolder(vesselsPieceToMandibleAxisTransformNode, vesselsPiecesTransformFolder)

  @saveExecutedMethodWithTelemetry
  def mandiblePlanesPositioningForMaximumBoneContact(self):
    parameterNode = self.getParameterNode()
    mandibularCurve = parameterNode.GetNodeReference("mandibleCurve")
    planeList = createListFromFolderName("Mandibular planes")

    mandiblePlaneTransformsFolder = getFolder("Mandible Planes Transforms")
    
    for i in range(0,len(planeList)-2):
      or0 = np.zeros(3)
      or1 = np.zeros(3)
      or2 = np.zeros(3)
      planeList[i].GetOrigin(or0)
      planeList[i+1].GetOrigin(or1)
      planeList[i+2].GetOrigin(or2)
      lineDirectionVector0 = (or1-or0)/np.linalg.norm(or1-or0)
      lineDirectionVector1 = (or2-or1)/np.linalg.norm(or2-or1)

      #Get X, Y, Z components of mandiblePlane1
      mandiblePlane1matrix = vtk.vtkMatrix4x4()
      planeList[i+1].GetObjectToWorldMatrix(mandiblePlane1matrix)
      mandiblePlane1X = np.array([mandiblePlane1matrix.GetElement(0,0),mandiblePlane1matrix.GetElement(1,0),mandiblePlane1matrix.GetElement(2,0)])
      mandiblePlane1Y = np.array([mandiblePlane1matrix.GetElement(0,1),mandiblePlane1matrix.GetElement(1,1),mandiblePlane1matrix.GetElement(2,1)])
      mandiblePlane1Z = np.array([mandiblePlane1matrix.GetElement(0,2),mandiblePlane1matrix.GetElement(1,2),mandiblePlane1matrix.GetElement(2,2)])

      middleAxisZ = (lineDirectionVector0+lineDirectionVector1)/np.linalg.norm(lineDirectionVector0+lineDirectionVector1)
      middleAxisX = [0,0,0]
      middleAxisY = [0,0,0]
      vtk.vtkMath.Cross(mandiblePlane1Y, middleAxisZ, middleAxisX)
      middleAxisX = middleAxisX/np.linalg.norm(middleAxisX)
      vtk.vtkMath.Cross(middleAxisZ, middleAxisX, middleAxisY)
      middleAxisY = middleAxisY/np.linalg.norm(middleAxisY)

      mandibleAxisToWorldRotationMatrix = self.getAxes1ToWorldRotationMatrix(mandiblePlane1X, mandiblePlane1Y, mandiblePlane1Z)
      middleAxisToWorldRotationMatrix = self.getAxes1ToWorldRotationMatrix(middleAxisX, middleAxisY, middleAxisZ)

      mandiblePlane0ToMiddleAxisRotationMatrix = self.getAxes1ToAxes2RotationMatrix(mandibleAxisToWorldRotationMatrix, middleAxisToWorldRotationMatrix)

      transformNode = slicer.vtkMRMLLinearTransformNode()
      transformNode.SetName("temp%d" % (i+1))
      slicer.mrmlScene.AddNode(transformNode)

      finalTransform = vtk.vtkTransform()
      finalTransform.PostMultiply()
      finalTransform.Translate(-or1[0], -or1[1], -or1[2])
      finalTransform.Concatenate(mandiblePlane0ToMiddleAxisRotationMatrix)
      finalTransform.Translate(or1)

      transformNode.SetMatrixTransformToParent(finalTransform.GetMatrix())

      transformNode.UpdateScene(slicer.mrmlScene)

      planeList[i+1].SetAndObserveTransformNodeID(transformNode.GetID())
      planeTransformationSuccess = planeList[i+1].HardenTransform()
      if not (planeTransformationSuccess):
        Exception('Hardening transforms was not successful')
      
      moveNodeToFolder(transformNode, mandiblePlaneTransformsFolder)
    
    removeFolder(mandiblePlaneTransformsFolder)
  
  def setupMandiblePlaneStraightOverMandibleCurve(self,planeNode,temporalOrigin, mandibleCurve):
    closestCurvePoint = [0,0,0]
    closestCurvePointIndex = mandibleCurve.GetClosestPointPositionAlongCurveWorld(temporalOrigin,closestCurvePoint)
    matrix = vtk.vtkMatrix4x4()
    mandibleCurve.GetCurvePointToWorldTransformAtPointIndex(closestCurvePointIndex,matrix)
    mandiblePlaneStraightOrigin = np.array([matrix.GetElement(0,3),matrix.GetElement(1,3),matrix.GetElement(2,3)])
    mandiblePlaneStraightZ = np.array([matrix.GetElement(0,2),matrix.GetElement(1,2),matrix.GetElement(2,2)])
    mandiblePlaneStraightY = [0,0,0]
    posterior = [0,-1,0]
    vtk.vtkMath.Cross(mandiblePlaneStraightZ, posterior, mandiblePlaneStraightY)
    mandiblePlaneStraightY = mandiblePlaneStraightY/np.linalg.norm(mandiblePlaneStraightY)
    mandiblePlaneStraightX = [0,0,0]
    vtk.vtkMath.Cross(mandiblePlaneStraightY, mandiblePlaneStraightZ, mandiblePlaneStraightX)
    mandiblePlaneStraightX = mandiblePlaneStraightX/np.linalg.norm(mandiblePlaneStraightX)
    dx = 25#Numbers choosen so the planes are visible enough
    dy = 25
    self.removeMandiblePlanePlacementObservers()
    planeNode.SetNormal(mandiblePlaneStraightZ)
    planeNode.SetNthControlPointPosition(0,mandiblePlaneStraightOrigin)
    planeNode.SetNthControlPointPosition(1,mandiblePlaneStraightOrigin + mandiblePlaneStraightX*dx)
    planeNode.SetNthControlPointPosition(2,mandiblePlaneStraightOrigin + mandiblePlaneStraightY*dy)

  def createFibulaAxisFromFibulaLineAndRightSideLegChecked(self,fibulaLine,rightSideLegIsDonor):
    # in the coordinates of the fibula model (the fibula normalization is not applied), so the fibula axis does not depend on it
    lineStartPos = np.zeros(3)
    lineEndPos = np.zeros(3)
    fibulaLine.GetNthControlPointPosition(0, lineStartPos)
    fibulaLine.GetNthControlPointPosition(1, lineEndPos)
    fibulaOrigin = lineStartPos
    fibulaZLineNorm = np.linalg.norm(lineEndPos-lineStartPos)
    fibulaZ = (lineEndPos-lineStartPos)/fibulaZLineNorm
    fibulaX = [0,0,0]
    fibulaY = [0,0,0]
    anteriorDirection = [0,1,0]
    posteriorDirection = [0,-1,0]
    # make fibulaX always point in the medial direction
    if rightSideLegIsDonor:
      vtk.vtkMath.Cross(fibulaZ, anteriorDirection, fibulaX)
      fibulaX = fibulaX/np.linalg.norm(fibulaX)
    else:
      vtk.vtkMath.Cross(fibulaZ, posteriorDirection, fibulaX)
      fibulaX = fibulaX/np.linalg.norm(fibulaX)
    vtk.vtkMath.Cross(fibulaZ, fibulaX, fibulaY)
    fibulaY = fibulaY/np.linalg.norm(fibulaY)

    return fibulaX, fibulaY, fibulaZ, fibulaOrigin

  def createFibulaAxisFromFibulaLineAndRightSideLegChecked_2(self,lineStartPos,lineEndPos,rightSideLegIsDonor):
    fibulaOrigin = lineStartPos
    fibulaZLineNorm = np.linalg.norm(lineEndPos-lineStartPos)
    fibulaZ = (lineEndPos-lineStartPos)/fibulaZLineNorm
    fibulaX = [0,0,0]
    fibulaY = [0,0,0]
    anteriorDirection = [0,1,0]
    posteriorDirection = [0,-1,0]
    # make fibulaX always point in the medial direction
    if rightSideLegIsDonor:
      vtk.vtkMath.Cross(fibulaZ, anteriorDirection, fibulaX)
      fibulaX = fibulaX/np.linalg.norm(fibulaX)
    else:
      vtk.vtkMath.Cross(fibulaZ, posteriorDirection, fibulaX)
      fibulaX = fibulaX/np.linalg.norm(fibulaX)
    vtk.vtkMath.Cross(fibulaZ, fibulaX, fibulaY)
    fibulaY = fibulaY/np.linalg.norm(fibulaY)

    return fibulaX, fibulaY, fibulaZ, fibulaOrigin
  
  @saveExecutedMethodWithTelemetry
  def createMiterBoxesFromFibulaPlanes(self):
    with slicer.util.RenderBlocker():
      errorMessage = self.createMiterBoxesFromFibulaPlanesAndGetErrorMessage()

    if errorMessage is not None:
      # shown once the rendering is resumed, so the views are updated behind the dialog
      slicer.util.errorDisplay(errorMessage)

  def createMiterBoxesFromFibulaPlanesAndGetErrorMessage(self):
    """
    Return None if there is no error to show to the user.
    The fibula planes and lines are read in the coordinates of the fibula model (their local coordinates, the fibula
    normalization is not applied to them), so the miter boxes are made in those coordinates and they do not depend on
    the normalization. At the end the miter boxes are transformed by the normalization like the rest of the fibula side
    """
    __unusedVar = None

    parameterNode = self.getParameterNode()
    fibulaLine = parameterNode.GetNodeReference("fibulaLine")
    miterBoxDirectionLine = parameterNode.GetNodeReference("miterBoxDirectionLine")
    
    if (not fibulaLine) or (not miterBoxDirectionLine):
      return
    if (fibulaLine.GetNumberOfControlPoints() < 2) or (miterBoxDirectionLine.GetNumberOfControlPoints() < 2):
      return

    miterBoxSlotWidth = float(parameterNode.GetParameter("miterBoxSlotWidth_mm"))
    miterBoxSlotLength = float(parameterNode.GetParameter("miterBoxSlotLength_mm"))
    miterBoxSlotHeight = float(parameterNode.GetParameter("miterBoxSlotHeight_mm"))
    miterBoxSlotWall = float(parameterNode.GetParameter("miterBoxSlotWall_mm"))
    clearanceFitPrintingTolerance = float(parameterNode.GetParameter("clearanceFitPrintingTolerance_mm"))
    biggerMiterBoxDistanceToFibula = float(parameterNode.GetParameter("biggerMiterBoxDistanceToFibula_mm"))
    securityMarginOfFibulaPieces = float(parameterNode.GetParameter("securityMarginOfFibulaPieces_mm"))
    rightSideLegIsDonor = parameterNode.GetParameter("donorLeg") == "Right"
    checkSecurityMarginOnMiterBoxCreationChecked = parameterNode.GetParameter("checkSecurityMarginOnMiterBoxCreation") == "True"
    useMoreExactVersionOfPositioningAlgorithmChecked = parameterNode.GetParameter("useMoreExactVersionOfPositioningAlgorithm") == "True"
    miterBoxesGuideType = parameterNode.GetParameter("miterBoxesGuideType")
    miterBoxesBoxType = parameterNode.GetParameter("miterBoxesBoxType")
    fibulaTextLabelsMode = parameterNode.GetParameter("fibulaTextLabelsMode")
    fibulaTextLabelsDepth = float(parameterNode.GetParameter("fibulaTextLabelsDepth_mm"))
    fibulaModelNode = parameterNode.GetNodeReference("fibulaModelNode")

    boneOfCurrentScalarVolume = self.getBoneOfCurrentScalarVolume()

    fibulaPlanesList = createListFromFolderName("Fibula planes")

    if checkSecurityMarginOnMiterBoxCreationChecked:
      cutBonesList = createListFromFolderName("Cut Bones")
      duplicateFibulaBonePiecesModelsFolder = getFolder("Duplicate Fibula Bone Pieces")
      duplicateFibulaBonePiecesTransformsFolder = getFolder("Duplicate Fibula Bone Pieces Transforms")
      
      for i in range(0,len(cutBonesList)-1):
        duplicateFibulaPiece = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','Duplicate ' + cutBonesList[i].GetName())
        duplicateFibulaPiece.CreateDefaultDisplayNodes()
        duplicateFibulaPiece.CopyContent(cutBonesList[i])

        moveNodeToFolder(duplicateFibulaPiece, duplicateFibulaBonePiecesModelsFolder)

      duplicateFibulaBonePiecesList = createListFromFolderName("Duplicate Fibula Bone Pieces")

      for i in range(1,len(duplicateFibulaBonePiecesList)):
        lineStartPos = np.zeros(3)
        lineEndPos = np.zeros(3)
        fibulaPlanesList[i*2].GetOrigin(lineStartPos)
        fibulaPlanesList[i*2 +1].GetOrigin(lineEndPos)
        #Create fibula axis:
        fibulaZ = (lineEndPos - lineStartPos)/np.linalg.norm(lineEndPos - lineStartPos)

        duplicateFibulaPieceTransformNode = slicer.vtkMRMLLinearTransformNode()
        duplicateFibulaPieceTransformNode.SetName("Duplicate Fibula Piece Transform {0}".format(i))
        slicer.mrmlScene.AddNode(duplicateFibulaPieceTransformNode)

        duplicateFibulaPieceTransform = vtk.vtkTransform()
        duplicateFibulaPieceTransform.PostMultiply()
        duplicateFibulaPieceTransform.Translate(-i*(securityMarginOfFibulaPieces + 1e-2)*fibulaZ)

        duplicateFibulaPieceTransformNode.SetMatrixTransformToParent(duplicateFibulaPieceTransform.GetMatrix())

        duplicateFibulaBonePiecesList[i].SetAndObserveTransformNodeID(duplicateFibulaPieceTransformNode.GetID())
        duplicateFibulaBonePieceTransformationSuccess = duplicateFibulaBonePiecesList[i].HardenTransform()
        if not (duplicateFibulaBonePieceTransformationSuccess):
          Exception('Hardening transforms was not successful')

        moveNodeToFolder(duplicateFibulaPieceTransformNode, duplicateFibulaBonePiecesTransformsFolder)

      collisionDetected = False
      for i in range(0,len(duplicateFibulaBonePiecesList) -1):
        collisionDetection = vtk.vtkCollisionDetectionFilter()
        collisionDetection.SetInputData(0, duplicateFibulaBonePiecesList[i].GetPolyData())
        collisionDetection.SetInputData(1, duplicateFibulaBonePiecesList[i+1].GetPolyData())
        matrix1 = vtk.vtkMatrix4x4()
        collisionDetection.SetMatrix(0, matrix1)
        collisionDetection.SetMatrix(1, matrix1)
        collisionDetection.SetBoxTolerance(0.0)
        collisionDetection.SetCellTolerance(0.0)
        collisionDetection.SetNumberOfCellsPerNode(2)
        collisionDetection.Update()
        
        if collisionDetection.GetNumberOfContacts() > 0:
          collisionDetected = True
          break
      
      removeFolder(duplicateFibulaBonePiecesTransformsFolder)
      removeFolder(duplicateFibulaBonePiecesModelsFolder)
      if collisionDetected:
        return (f"Planned fibula segments could overlap each other (the distance in between them do not satisfy the security margin of {securityMarginOfFibulaPieces}mm). " +
            "You can fix this by increasing 'between space' and pressing the update button")


    biggerMiterBoxesModelsFolder = getFolder("biggerMiterBoxes Models", reset = True)
    rectangletModelsFolder = getFolder("rectanglet Models", reset = True)
    lowResolutionBiggerMiterBoxesModelsFolder = getFolder("lowResolutionBiggerMiterBoxes Models", reset = True)
    fibulaTextLabelsModelsFolder = getFolder("fibulaTextLabels Models", reset = True)
    if miterBoxesGuideType == "Slot":
      miterBoxesModelsFolder = getFolder("miterBoxes Models", reset = True)
      previewMiterBoxesModelsFolder = getFolder("previewMiterBoxes Models", reset = True)
    miterBoxesTransformsFolder = getFolder("miterBoxes Transforms")
    intersectionsFolder = getFolder("Intersections")
    pointsIntersectionsFolder = getFolder("Points Intersections")

    if not useMoreExactVersionOfPositioningAlgorithmChecked:
      #Create fibula axis:
      fibulaX, fibulaY, fibulaZ, fibulaOrigin = self.createFibulaAxisFromFibulaLineAndRightSideLegChecked(fibulaLine,rightSideLegIsDonor) 

    fibulaViewNode = slicer.mrmlScene.GetSingletonNode(slicer.FIBULA_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")

    obb_tree = build_surface_locator(fibulaModelNode.GetPolyData())
    enc = vtk.vtkSelectEnclosedPoints()
    enc.SetSurfaceData(fibulaModelNode.GetPolyData())
    enc.CheckSurfaceOff()   # skip surface-integrity check for speed

    booleanOperationsBackend = parameterNode.GetParameter("booleanOperationsBackend")
    biggerMiterBoxInfoList = []
    for i in range(len(fibulaPlanesList)):
      if useMoreExactVersionOfPositioningAlgorithmChecked:
        lineStartPos = np.zeros(3)
        lineEndPos = np.zeros(3)
        fibulaPlanesList[(i//2)*2].GetOrigin(lineStartPos)
        fibulaPlanesList[(i//2)*2 +1].GetOrigin(lineEndPos)
        #Create fibula axis:
        fibulaX, fibulaY, fibulaZ, fibulaOrigin = self.createFibulaAxisFromFibulaLineAndRightSideLegChecked_2(lineStartPos,lineEndPos,rightSideLegIsDonor)

      #miterBoxModel: the numbers are selected arbitrarily to make a box with the correct size then they'll be GUI set
      if i%2 == 0:
        miterBoxName = "miterBox%d_A" % (i//2)
        biggerMiterBoxName = "biggerMiterBox%d_A" % (i//2)
        previewMiterBoxName = "previewMiterBox%d_A" % (i//2)
      else:
        miterBoxName = "miterBox%d_B" % (i//2)
        biggerMiterBoxName = "biggerMiterBox%d_B" % (i//2)
        previewMiterBoxName = "previewMiterBox%d_B" % (i//2)
      miterBoxWidth = miterBoxSlotWidth+2*clearanceFitPrintingTolerance
      miterBoxLength = miterBoxSlotLength
      miterBoxHeight = 70
      if miterBoxesGuideType == "Slot":
        miterBoxModel, __unusedVar = createBox(miterBoxLength,miterBoxHeight,miterBoxWidth,miterBoxName)
        slicer.mrmlScene.RemoveNode(__unusedVar)

        miterBoxDisplayNode = miterBoxModel.GetDisplayNode()
        miterBoxDisplayNode.SetVisibility(False)
        miterBoxDisplayNode.AddViewNodeID(fibulaViewNode.GetID())

        moveNodeToFolder(miterBoxModel, miterBoxesModelsFolder)

      elif miterBoxesGuideType == "Border":
        pass # not need to create the sawBox

      if miterBoxesGuideType == "Slot":
        biggerMiterBoxWidth = miterBoxSlotWidth+2*clearanceFitPrintingTolerance+2*miterBoxSlotWall
        biggerMiterBoxLength = miterBoxSlotLength+2*miterBoxSlotWall
      elif miterBoxesGuideType == "Border":
        biggerMiterBoxWidth = miterBoxSlotWidth+clearanceFitPrintingTolerance
        biggerMiterBoxLength = miterBoxSlotLength
      
      fibulaPlaneMatrix = vtk.vtkMatrix4x4()
      fibulaPlanesList[i].GetObjectToNodeMatrix(fibulaPlaneMatrix)
      fibulaPlaneZ = np.array([fibulaPlaneMatrix.GetElement(0,2),fibulaPlaneMatrix.GetElement(1,2),fibulaPlaneMatrix.GetElement(2,2)])
      fibulaPlaneOrigin = np.array([fibulaPlaneMatrix.GetElement(0,3),fibulaPlaneMatrix.GetElement(1,3),fibulaPlaneMatrix.GetElement(2,3)])

      lineStartPos = np.zeros(3)
      lineEndPos = np.zeros(3)
      miterBoxDirectionLine.GetNthControlPointPosition(0, lineStartPos)
      miterBoxDirectionLine.GetNthControlPointPosition(1, lineEndPos)
      miterBoxDirection = (lineEndPos-lineStartPos)/np.linalg.norm(lineEndPos-lineStartPos)

      miterBoxAxisX = [0,0,0]
      miterBoxAxisY =  [0,0,0]
      miterBoxAxisZ = fibulaPlaneZ
      if vtk.vtkMath.Dot(fibulaZ, miterBoxAxisZ) < 0:
        miterBoxAxisZ = -miterBoxAxisZ
      vtk.vtkMath.Cross(miterBoxDirection, miterBoxAxisZ, miterBoxAxisX)
      miterBoxAxisX = miterBoxAxisX/np.linalg.norm(miterBoxAxisX)
      vtk.vtkMath.Cross(miterBoxAxisZ, miterBoxAxisX, miterBoxAxisY)
      miterBoxAxisY = miterBoxAxisY/np.linalg.norm(miterBoxAxisY)
      
      biggerMiterBoxHeight = miterBoxSlotHeight
      if miterBoxesBoxType == "Regular":
        biggerMiterBoxModel, rectangletModel = createBox(biggerMiterBoxLength,biggerMiterBoxHeight,biggerMiterBoxWidth,biggerMiterBoxName)
      elif miterBoxesBoxType == "Adapted":
        biggerMiterBoxModel, rectangletModel = createAdaptedBox(
          biggerMiterBoxLength,
          biggerMiterBoxHeight,
          biggerMiterBoxWidth,
          biggerMiterBoxName,
          miterBoxAxisX,
          miterBoxAxisZ,
          fibulaZ,
          highResolution = True
        )
      # lowResolutionBiggerMiterBoxModels are used by algorithm that creates fibula guidebase
      lowResolutionBiggerMiterBoxModel, __unusedVar = createBox(
        biggerMiterBoxLength,
        biggerMiterBoxHeight,
        biggerMiterBoxWidth,
        biggerMiterBoxName + "_lowRes",
        highResolution=False
      )
      slicer.mrmlScene.RemoveNode(__unusedVar)
      lowResolutionBiggerMiterBoxModel.GetDisplayNode().SetVisibility3D(False)

      biggerMiterBoxDisplayNode = biggerMiterBoxModel.GetDisplayNode()
      biggerMiterBoxDisplayNode.AddViewNodeID(fibulaViewNode.GetID())
      if miterBoxesGuideType == "Slot":
        biggerMiterBoxDisplayNode.SetVisibility3D(False)
      elif miterBoxesGuideType == "Border":
        biggerMiterBoxDisplayNode.SetVisibility3D(True)
      biggerMiterBoxDisplayNode.SetVisibility2D(True)
      if boneOfCurrentScalarVolume == "fibula":
        redSliceNode = slicer.mrmlScene.GetSingletonNode("Red", "vtkMRMLSliceNode")
        biggerMiterBoxDisplayNode.AddViewNodeID(redSliceNode.GetID())
      rectangletDisplayNode = rectangletModel.GetDisplayNode()
      rectangletDisplayNode.SetVisibility(False)

      moveNodeToFolder(biggerMiterBoxModel, biggerMiterBoxesModelsFolder)
      moveNodeToFolder(rectangletModel, rectangletModelsFolder)
      moveNodeToFolder(lowResolutionBiggerMiterBoxModel, lowResolutionBiggerMiterBoxesModelsFolder)

      if miterBoxesGuideType == "Slot":
        # previewMiterBoxes
        previewMiterBoxModel = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", previewMiterBoxName)
        combineModelsRobustLogic.makeBooleanOperation(
          biggerMiterBoxModel, miterBoxModel, previewMiterBoxModel, 'difference',
          backend = booleanOperationsBackend
        )
        previewMiterBoxDisplayNode = previewMiterBoxModel.GetDisplayNode()
        previewMiterBoxDisplayNode.AddViewNodeID(fibulaViewNode.GetID())

        moveNodeToFolder(previewMiterBoxModel, previewMiterBoxesModelsFolder)

      normalToMiterBoxDirectionAndFibulaZ = [0,0,0]
      vtk.vtkMath.Cross(miterBoxDirection, fibulaZ, normalToMiterBoxDirectionAndFibulaZ)
      normalToMiterBoxDirectionAndFibulaZ = normalToMiterBoxDirectionAndFibulaZ/np.linalg.norm(normalToMiterBoxDirectionAndFibulaZ)

      if i%2 == 0:
        intersectionModel = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','Intersection%d_A' % (i//2))
      else:
        intersectionModel = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','Intersection%d_B' % (i//2))
      intersectionModel.CreateDefaultDisplayNodes()
      getIntersectionBetweenModelAnd1Plane(fibulaModelNode,fibulaPlanesList[i],intersectionModel)
      intersectionModelCentroid = getCentroid(intersectionModel)
      if i%2 == 0:
        pointsIntersectionModel = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','Points Intersection%d_A' % (i//2))
      else:
        pointsIntersectionModel = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','Points Intersection%d_B' % (i//2))
      pointsIntersectionModel.CreateDefaultDisplayNodes()
      getIntersectionBetweenModelAnd1PlaneWithNormalAndOrigin(intersectionModel,normalToMiterBoxDirectionAndFibulaZ,intersectionModelCentroid,pointsIntersectionModel)
      pointOfIntersection = nearestPointOverLineWithTheVectorDirection(pointsIntersectionModel,miterBoxDirection)
      moveNodeToFolder(intersectionModel, intersectionsFolder)
      moveNodeToFolder(pointsIntersectionModel, pointsIntersectionsFolder)

      miterBoxToWorldChangeOfFrameTransformNode = slicer.vtkMRMLLinearTransformNode()
      miterBoxToWorldChangeOfFrameTransformNode.SetName("temp%d" % i)
      slicer.mrmlScene.AddNode(miterBoxToWorldChangeOfFrameTransformNode)

      if miterBoxesGuideType == "Border":
        auxTransform = vtk.vtkTransform()
        auxTransform.PostMultiply()
        if i%2 == 0:
          auxTransform.Translate(0,0,miterBoxSlotWidth)
        else:
          auxTransform.Translate(0,0,-miterBoxSlotWidth)
        miterBoxToWorldChangeOfFrameTransformNode.SetMatrixTransformToParent(auxTransform.GetMatrix())
        biggerMiterBoxModel.SetAndObserveTransformNodeID(miterBoxToWorldChangeOfFrameTransformNode.GetID())
        biggerSawBoxTransformationSuccess = biggerMiterBoxModel.HardenTransform()
        if not (biggerSawBoxTransformationSuccess):
          Exception('Hardening transforms was not successful')
        lowResolutionBiggerMiterBoxModel.SetAndObserveTransformNodeID(miterBoxToWorldChangeOfFrameTransformNode.GetID())
        lowResolutionBiggerMiterBoxTransformationSuccess = lowResolutionBiggerMiterBoxModel.HardenTransform()
        if not (lowResolutionBiggerMiterBoxTransformationSuccess):
          Exception('Hardening transforms was not successful')

      if miterBoxesGuideType == "Border":
        # the box polydata was shifted along its local Z axis and hardened above
        if i%2 == 0:
          biggerMiterBoxZCenterOffset = miterBoxSlotWidth
        else:
          biggerMiterBoxZCenterOffset = -miterBoxSlotWidth
      else:
        biggerMiterBoxZCenterOffset = 0

      if i%2 == 0:
        miterBoxAxisXTranslation = 0
        miterBoxAxisYTranslation = biggerMiterBoxHeight/2
        miterBoxAxisZTranslation = -miterBoxSlotWidth/2
      else:
        miterBoxAxisXTranslation = 0
        miterBoxAxisYTranslation = biggerMiterBoxHeight/2
        miterBoxAxisZTranslation = miterBoxSlotWidth/2
      


      miterBoxOrigin = pointOfIntersection + miterBoxAxisX*miterBoxAxisXTranslation + miterBoxAxisY*miterBoxAxisYTranslation + miterBoxAxisZ*miterBoxAxisZTranslation
      miterBoxToWorldChangeOfFrameMatrix = self.getAxes1ToWorldChangeOfFrameMatrix(miterBoxAxisX, miterBoxAxisY, miterBoxAxisZ, miterBoxOrigin)


      # iterative rectanglet position correction until no bone collision is detected (in case of collision, the miter box is moved away from the fibula along the miter box direction)

      touchingBone = True
      while touchingBone:
    

        surface_polydata = fibulaModelNode.GetPolyData()

        # transform filter
        transformFilter = vtk.vtkTransformPolyDataFilter()
        transformFilter.SetInputData(rectangletModel.GetPolyData())
        transform = vtk.vtkTransform()
        transform.PostMultiply()
        transform.SetMatrix(miterBoxToWorldChangeOfFrameMatrix)
        transformFilter.SetTransform(transform)
        transformFilter.Update()
        rect_polydata = transformFilter.GetOutput()
        

        touchingBone = False  # reset: assume no collision, prove otherwise
        skipSecondTest = False
        skipThirdTest = False
        # 0. Quick bounding-box rejection (microseconds)
        r_bounds = rect_polydata.GetBounds()
        s_bounds = surface_polydata.GetBounds()
        for axis in range(3):
          if r_bounds[2*axis+1] < s_bounds[2*axis] or r_bounds[2*axis] > s_bounds[2*axis+1]:
            skipSecondTest = True
            skipThirdTest = True
            break

        if not skipSecondTest:
          # 1. Edge-intersection test (each edge is O(log N) with OBBTree)
          hit_pts = vtk.vtkPoints()
          for p1, p2 in rectangles_edges(rect_polydata):
            if obb_tree.IntersectWithLine(p1, p2, hit_pts, None) > 0:
              touchingBone = True
              skipThirdTest = True
              break

        if not skipThirdTest:
          # 2. Check if any rectangle vertex is *inside* the closed surface
          #    (handles case where rectangle is fully contained)
          enc.SetInputData(rect_polydata)
          enc.Update()
          pts = rect_polydata.GetPoints()
          for j in range(pts.GetNumberOfPoints()):
            if enc.IsInside(j):
              touchingBone = True
              break

        if touchingBone:
          miterBoxAxisYTranslation += BIGGER_MITER_BOX_DISTANCE_TO_FIBULA_STEP
          miterBoxOrigin = pointOfIntersection + miterBoxAxisX*miterBoxAxisXTranslation + miterBoxAxisY*miterBoxAxisYTranslation + miterBoxAxisZ*miterBoxAxisZTranslation
          miterBoxToWorldChangeOfFrameMatrix = self.getAxes1ToWorldChangeOfFrameMatrix(miterBoxAxisX, miterBoxAxisY, miterBoxAxisZ, miterBoxOrigin)




      miterBoxAxisYTranslation += biggerMiterBoxDistanceToFibula
      miterBoxOrigin = pointOfIntersection + miterBoxAxisX*miterBoxAxisXTranslation + miterBoxAxisY*miterBoxAxisYTranslation + miterBoxAxisZ*miterBoxAxisZTranslation
      miterBoxToWorldChangeOfFrameMatrix = self.getAxes1ToWorldChangeOfFrameMatrix(miterBoxAxisX, miterBoxAxisY, miterBoxAxisZ, miterBoxOrigin)

      biggerMiterBoxInfoList.append({
        "miterBoxToWorldChangeOfFrameMatrix": miterBoxToWorldChangeOfFrameMatrix,
        "miterBoxOrigin": np.array(miterBoxOrigin),
        "biggerMiterBoxWidth": biggerMiterBoxWidth,
        "miterBoxAxisX": np.array(miterBoxAxisX),
        "miterBoxAxisZ": np.array(miterBoxAxisZ),
        "fibulaZ": np.array(fibulaZ),
        "zCenterOffset": biggerMiterBoxZCenterOffset,
      })

      miterBoxToWorldChangeOfFrameTransformNode.SetMatrixTransformToParent(miterBoxToWorldChangeOfFrameMatrix)
      miterBoxToWorldChangeOfFrameTransformNode.UpdateScene(slicer.mrmlScene)

      biggerMiterBoxModel.SetAndObserveTransformNodeID(miterBoxToWorldChangeOfFrameTransformNode.GetID())
      biggerMiterBoxTransformationSuccess = biggerMiterBoxModel.HardenTransform()
      if not (
        biggerMiterBoxTransformationSuccess
      ):
        Exception('Hardening transforms was not successful')
      rectangletModel.SetAndObserveTransformNodeID(miterBoxToWorldChangeOfFrameTransformNode.GetID())
      rectangletTransformationSuccess = rectangletModel.HardenTransform()
      if not (rectangletTransformationSuccess):
        Exception('Hardening transforms was not successful')
      lowResolutionBiggerMiterBoxModel.SetAndObserveTransformNodeID(miterBoxToWorldChangeOfFrameTransformNode.GetID())
      lowResolutionBiggerMiterBoxTransformationSuccess = lowResolutionBiggerMiterBoxModel.HardenTransform()
      if not (
        lowResolutionBiggerMiterBoxTransformationSuccess
      ):
        Exception('Hardening transforms was not successful')
      
      if miterBoxesGuideType == "Slot":
        miterBoxModel.SetAndObserveTransformNodeID(miterBoxToWorldChangeOfFrameTransformNode.GetID())
        miterBoxTransformationSuccess = miterBoxModel.HardenTransform()
        previewMiterBoxModel.SetAndObserveTransformNodeID(miterBoxToWorldChangeOfFrameTransformNode.GetID())
        previewMiterBoxTransformationSuccess = previewMiterBoxModel.HardenTransform()
        if not (
          miterBoxTransformationSuccess and 
          previewMiterBoxTransformationSuccess
        ):
          Exception('Hardening transforms was not successful')

      moveNodeToFolder(miterBoxToWorldChangeOfFrameTransformNode, miterBoxesTransformsFolder)

    if len(biggerMiterBoxInfoList) > 0:
      lineStartPos = np.zeros(3)
      lineEndPos = np.zeros(3)
      fibulaLine.GetNthControlPointPosition(0, lineStartPos)
      fibulaLine.GetNthControlPointPosition(1, lineEndPos)
      # the fibula line is drawn from distal to proximal
      proximalDirection = (lineEndPos-lineStartPos)/np.linalg.norm(lineEndPos-lineStartPos)
      boxProjectionsList = [info["miterBoxOrigin"] @ proximalDirection for info in biggerMiterBoxInfoList]
      distalBoxIndex = int(np.argmin(boxProjectionsList))
      proximalBoxIndex = int(np.argmax(boxProjectionsList))
      donorLegLetter = "R" if rightSideLegIsDonor else "L"

      for textLabel, boxIndex, faceSign in [("D", distalBoxIndex, -1.0), (donorLegLetter, proximalBoxIndex, 1.0)]:
        info = biggerMiterBoxInfoList[boxIndex]
        yFaceCenterOffset = 0.0
        if miterBoxesBoxType == "Adapted":
          # the adapted box has one of its local Z faces shifted by -delta along its local Y axis (see createAdaptedBox)
          miterBoxAxisY = np.cross(info["miterBoxAxisZ"], info["miterBoxAxisX"])
          fibulaZOverMiterBoxAxisY = info["fibulaZ"] @ miterBoxAxisY
          delta = info["biggerMiterBoxWidth"]*abs(fibulaZOverMiterBoxAxisY)/(info["fibulaZ"] @ info["miterBoxAxisZ"])
          shiftedFaceSign = 1.0 if fibulaZOverMiterBoxAxisY < 0 else -1.0
          if faceSign == shiftedFaceSign:
            yFaceCenterOffset = -delta
        faceCenter = np.array([0.0, yFaceCenterOffset, info["zCenterOffset"] + faceSign*info["biggerMiterBoxWidth"]/2])
        faceNormal = np.array([0.0, 0.0, faceSign])
        textUp = np.array([0.0, 1.0, 0.0])
        textLabelModel = self.createTextLabelModel(textLabel, fibulaTextLabelsMode, fibulaTextLabelsDepth,
          faceCenter, faceNormal, textUp, "fibulaTextLabel_" + textLabel)

        textLabelTransformNode = slicer.vtkMRMLLinearTransformNode()
        textLabelTransformNode.SetName("textLabelTemp_" + textLabel)
        slicer.mrmlScene.AddNode(textLabelTransformNode)
        textLabelTransformNode.SetMatrixTransformToParent(info["miterBoxToWorldChangeOfFrameMatrix"])
        textLabelModel.SetAndObserveTransformNodeID(textLabelTransformNode.GetID())
        textLabelTransformationSuccess = textLabelModel.HardenTransform()
        if not (textLabelTransformationSuccess):
          Exception('Hardening transforms was not successful')
        moveNodeToFolder(textLabelTransformNode, miterBoxesTransformsFolder)

        textLabelDisplayNode = textLabelModel.GetDisplayNode()
        textLabelDisplayNode.AddViewNodeID(fibulaViewNode.GetID())
        moveNodeToFolder(textLabelModel, fibulaTextLabelsModelsFolder)

    removeFolder(miterBoxesTransformsFolder)
    removeFolder(intersectionsFolder)
    removeFolder(pointsIntersectionsFolder)

    parameterNode.SetParameter("miterBoxesNeedUpdate", str(False))

    self.setRedSliceForModelsDisplayNodes()
    self.setRedSliceForMarkupsDisplayNodes()

    self.updateNormalizationFibulaLineTransform(None)

  @renderOnlyTheResultOfMethod
  def generateFibulaGuidebase(self):
    parameterNode = self.getParameterNode()
    fibulaGuidebaseThickness = float(parameterNode.GetParameter("fibulaGuidebaseThickness_mm"))
    fibulaGuidebaseMargin = float(parameterNode.GetParameter("fibulaGuidebaseMargin_mm"))
    fibulaGuidebaseAngle = float(parameterNode.GetParameter("fibulaGuidebaseAngle_mm"))

    fibulaLine = self.getFibulaLine()
    miterBoxDirectionLine = self.getMiterBoxDirectionLine()
    fibulaSegmentation = parameterNode.GetNodeReference("fibulaSegmentation")
    lowResolutionBiggerMiterBoxesModelsList = createListFromFolderName("lowResolutionBiggerMiterBoxes Models")


    projectedPointsStartingBoxPoints, projectedPointsEndingBoxPoints = projectBoxesOverFibulaLine(
      lowResolutionBiggerMiterBoxesModelsList,
      fibulaLine
    )
    distantPoint1, distantPoint2 = getMostDistantPoints(
      projectedPointsStartingBoxPoints, projectedPointsEndingBoxPoints
    )
    distantPoint1 = np.array(distantPoint1)
    distantPoint2 = np.array(distantPoint2)


    middlePoint = (distantPoint1 + distantPoint2)/2
    verticalPlaneNormal1 = middlePoint - distantPoint1
    verticalPlaneNormal1 = verticalPlaneNormal1/np.linalg.norm(verticalPlaneNormal1)
    verticalPlaneNormal2 = middlePoint - distantPoint2
    verticalPlaneNormal2 = verticalPlaneNormal2/np.linalg.norm(verticalPlaneNormal2)
    verticalPlaneOrigin1 = distantPoint1
    verticalPlaneOrigin2 = distantPoint2

    fibulaLineStartPoint = np.zeros(3)
    fibulaLineEndPoint = np.zeros(3)
    fibulaLine.GetNthControlPointPosition(0, fibulaLineStartPoint)
    fibulaLine.GetNthControlPointPosition(1, fibulaLineEndPoint)
    fibulaLineDirection = fibulaLineEndPoint - fibulaLineStartPoint
    fibulaLineDirection = fibulaLineDirection/np.linalg.norm(fibulaLineDirection)

    miterBoxDirectionLineStartPoint = np.zeros(3)
    miterBoxDirectionLineEndPoint = np.zeros(3)
    miterBoxDirectionLine.GetNthControlPointPosition(0, miterBoxDirectionLineStartPoint)
    miterBoxDirectionLine.GetNthControlPointPosition(1, miterBoxDirectionLineEndPoint)
    miterBoxDirectionLineDirection = miterBoxDirectionLineEndPoint - miterBoxDirectionLineStartPoint
    miterBoxDirectionLineDirection = miterBoxDirectionLineDirection/np.linalg.norm(miterBoxDirectionLineDirection)

    correctedMiterBoxDirectionLineDirection = np.zeros(3) 
    auxiliarVector = np.zeros(3)
    vtk.vtkMath.Cross(fibulaLineDirection, miterBoxDirectionLineDirection, auxiliarVector)
    vtk.vtkMath.Cross(auxiliarVector, fibulaLineDirection, correctedMiterBoxDirectionLineDirection)

    rotatedMiterBoxDirectionLine1 = np.zeros(3)
    rotatedMiterBoxDirectionLine2 = np.zeros(3)
    wxyz = np.zeros(4)
    radians = vtk.vtkMath.RadiansFromDegrees(fibulaGuidebaseAngle/2 - 90)
    wxyz[0] = radians
    wxyz[1:] = fibulaLineDirection
    vtk.vtkMath.RotateVectorByWXYZ(
      correctedMiterBoxDirectionLineDirection,
      wxyz,
      rotatedMiterBoxDirectionLine1
    )
    rotatedMiterBoxDirectionLine1 = rotatedMiterBoxDirectionLine1/np.linalg.norm(rotatedMiterBoxDirectionLine1)
    wxyz[0] = -radians
    vtk.vtkMath.RotateVectorByWXYZ(
      correctedMiterBoxDirectionLineDirection,
      wxyz,
      rotatedMiterBoxDirectionLine2
    )
    rotatedMiterBoxDirectionLine2 = rotatedMiterBoxDirectionLine2/np.linalg.norm(rotatedMiterBoxDirectionLine2)

    sidePlane1Normal = rotatedMiterBoxDirectionLine2
    sidePlane2Normal = rotatedMiterBoxDirectionLine1
    sidePlane1Origin = middlePoint
    sidePlane2Origin = middlePoint

    normalsList = [verticalPlaneNormal1, verticalPlaneNormal2, sidePlane1Normal, sidePlane2Normal]
    originsList = [verticalPlaneOrigin1, verticalPlaneOrigin2, sidePlane1Origin, sidePlane2Origin]
    planeCollection = vtk.vtkPlaneCollection()
    for normal, origin in zip(normalsList, originsList):
      plane = vtk.vtkPlane()
      plane.SetNormal(normal)
      plane.SetOrigin(origin)
      planeCollection.AddItem(plane)


    # use the fibula segment selected by the user, it can be anywhere in the segment list
    fibulaSegmentID = parameterNode.GetParameter("fibulaSegment")
    fibulaSegment = fibulaSegmentation.GetSegmentation().GetSegment(fibulaSegmentID)
    if fibulaSegment is not None:
      fibulaSegmentName = fibulaSegment.GetName()
    else:
      # name given by the AI segmentation
      laterality = parameterNode.GetParameter("donorLeg") + " "
      organ = "Fibula"
      fibulaSegmentName = laterality + organ
    hollowWithMarginSegmentID = createHollowWithMargin(
      fibulaSegmentation,
      fibulaSegmentName,
      fibulaGuidebaseMargin,
      fibulaGuidebaseThickness,
      planeCollection
    )

    hollowWithMarginModel = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", "fibulaHollowWithMarginModel")
    hollowWithMarginModel.CreateDefaultDisplayNodes()

    seg = fibulaSegmentation
    seg.GetSegmentation().CreateRepresentation(slicer.vtkSegmentationConverter.GetSegmentationClosedSurfaceRepresentationName())

    segment = seg.GetSegmentation().GetSegment(hollowWithMarginSegmentID)

    logic = slicer.modules.segmentations.logic()
    # this replaces original model names by segment names
    logic.ExportSegmentToRepresentationNode(segment, hollowWithMarginModel)
    hollowWithMarginModel.SetName(slicer.mrmlScene.GetUniqueNameByString('fibulaHollowWithMarginModel'))
    hollowWithMarginModel.GetDisplayNode().SetVisibility(False)


    # delete the hollowWithMargin segment from the segmentation node, since we don't need it anymore
    seg.GetSegmentation().RemoveSegment(hollowWithMarginSegmentID)


    ensureExplicitCellArraysStorage(hollowWithMarginModel.GetPolyData()) # WORKAROUND
    clipper = vtk.vtkClipClosedSurface()
    clipper.SetInputData(hollowWithMarginModel.GetPolyData())
    clipper.SetClippingPlanes(planeCollection)
    clipper.InsideOutOff()
    clipper.Update()

    # drop the guide base model from a previous run so repeated executions
    #   don't accumulate duplicate fibulaSurgicalGuideBaseModel nodes. Only a model generated here is dropped,
    #   the selector accepts any model and one picked by the user may be their only copy of it
    previousFibulaSurgicalGuideBaseModel = parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel")
    if (
      previousFibulaSurgicalGuideBaseModel is not None and
      previousFibulaSurgicalGuideBaseModel.GetAttribute("isGeneratedFibulaSurgicalGuideBase") == "True"
    ):
      slicer.mrmlScene.RemoveNode(previousFibulaSurgicalGuideBaseModel)
      previousFibulaSurgicalGuideBaseModel = None

    modelsLogic = slicer.modules.models.logic()
    fibulaSurgicalGuideBaseModel = modelsLogic.AddModel(calculateNormals(clipper.GetOutput()))
    fibulaSurgicalGuideBaseModel.SetName(slicer.mrmlScene.GetUniqueNameByString('fibulaSurgicalGuideBaseModel'))
    fibulaSurgicalGuideBaseModel.SetAttribute("isGeneratedFibulaSurgicalGuideBase","True")
    parameterNode.SetNodeReferenceID("fibulaSurgicalGuideBaseModel", fibulaSurgicalGuideBaseModel.GetID())
    fibulaViewNode = slicer.mrmlScene.GetSingletonNode(slicer.FIBULA_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
    fibulaSurgicalGuideBaseModel.GetDisplayNode().AddViewNodeID(fibulaViewNode.GetID())
    fibulaSurgicalGuideBaseModel.GetDisplayNode().SetVisibility2D(True)
    moveNodeToFolder(fibulaSurgicalGuideBaseModel, getFolder("BoneReconstructionPlanner"))

    slicer.mrmlScene.RemoveNode(hollowWithMarginModel)

    self.updateNormalizationFibulaLineTransform(None)
    self.updateFibulaNormalizationTransformOfFibulaSurgicalGuideBase(previousFibulaSurgicalGuideBaseModel)
  
  def createDentalImplantCylindersFiducialList(self):
    dentalImplantCylindersFiducialsListsFolder = getFolder("Dental Implants Cylinders Fiducials", reset = True)
    
    dentalImplantFiducialListNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsFiducialNode")
    dentalImplantFiducialListNode.SetName("temp")
    slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(dentalImplantFiducialListNode)
    moveNodeToFolder(dentalImplantFiducialListNode, dentalImplantCylindersFiducialsListsFolder)
    dentalImplantFiducialListNode.SetName(slicer.mrmlScene.GetUniqueNameByString("dentalImplantCylindersFiducialsList"))

    displayNode = dentalImplantFiducialListNode.GetDisplayNode()
    mandibleViewNode = slicer.mrmlScene.GetSingletonNode(slicer.MANDIBLE_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
    displayNode.AddViewNodeID(mandibleViewNode.GetID())

    #setup placement
    slicer.modules.markups.logic().SetActiveListID(dentalImplantFiducialListNode)
    interactionNode = slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton")
    interactionNode.SwitchToPersistentPlaceMode()

  def getCurrentFibulaModel(self):
    parameterNode = self.getParameterNode()
    useNonDecimatedModelsForPreviewChecked = parameterNode.GetParameter("useNonDecimatedModelsForPreview") == "True"
    
    if useNonDecimatedModelsForPreviewChecked:
      fibulaModelNode = parameterNode.GetNodeReference("fibulaModelNode")
    else:
      fibulaModelNode = parameterNode.GetNodeReference("decimatedFibulaModelNode")
    
    return fibulaModelNode

  def getCurrentVesselsModel(self):
    parameterNode = self.getParameterNode()
    useNonDecimatedModelsForPreviewChecked = parameterNode.GetParameter("useNonDecimatedModelsForPreview") == "True"
    
    vesselsModelNode = parameterNode.GetNodeReference("vesselsModelNode")
    decimatedVesselsModelNode = parameterNode.GetNodeReference("decimatedVesselsModelNode")
    if vesselsModelNode and decimatedVesselsModelNode:
      if useNonDecimatedModelsForPreviewChecked:
        currentVesselsModelNode = vesselsModelNode
      else:
        currentVesselsModelNode = decimatedVesselsModelNode
    else:
      currentVesselsModelNode = None

    return currentVesselsModelNode

  def getCurrentMandibleModel(self):
    parameterNode = self.getParameterNode()
    useNonDecimatedModelsForPreviewChecked = parameterNode.GetParameter("useNonDecimatedModelsForPreview") == "True"
    
    if useNonDecimatedModelsForPreviewChecked:
      mandibleModelNode = parameterNode.GetNodeReference("mandibleModelNode")
    else:
      mandibleModelNode = parameterNode.GetNodeReference("decimatedMandibleModelNode")

    return mandibleModelNode

  @saveExecutedMethodWithTelemetry
  def createCylindersFromFiducialListAndFibulaSurgicalGuideBase(self):
    fibulaCylindersModelsFolder = getFolder("Fibula Cylinders Models", reset = True)
    cylindersTransformsFolder = getFolder("Cylinders Transforms")
    
    parameterNode = self.getParameterNode()
    fibulaFiducialList = self.getFibulaFiducials()
    fibulaSurgicalGuideBaseModel = parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel")
    if fibulaSurgicalGuideBaseModel is None:
      fibulaSurgicalGuideBaseModel = self.getCurrentFibulaModel() # we are just reading a normal
    fibulaScrewHoleCylinderRadius = float(parameterNode.GetParameter("fibulaScrewHoleCylinderRadius_mm"))

    normalsOfSurgicalGuideBaseModel = slicer.util.arrayFromModelPointData(fibulaSurgicalGuideBaseModel, 'Normals')
    
    surgicalGuideBaseMesh = fibulaSurgicalGuideBaseModel.GetMesh()

    for i in range(fibulaFiducialList.GetNumberOfControlPoints()):
      cylinderOrigin = [0,0,0]
      fibulaFiducialList.GetNthControlPointPosition(i,cylinderOrigin)

      pointID = surgicalGuideBaseMesh.FindPoint(cylinderOrigin)

      normalAtPointID = normalsOfSurgicalGuideBaseModel[pointID]

      cylinderAxisX = [0,0,0]
      cylinderAxisY = [0,0,0]
      cylinderAxisZ = normalAtPointID
      vtk.vtkMath.Perpendiculars(cylinderAxisZ,cylinderAxisX,cylinderAxisY,0)

      cylinderModel = createCylinder("cylinder%d" % i, fibulaScrewHoleCylinderRadius)
      moveNodeToFolder(cylinderModel, fibulaCylindersModelsFolder)
      
      cylinderToWorldChangeOfFrameMatrix = self.getAxes1ToWorldChangeOfFrameMatrix(cylinderAxisX, cylinderAxisY, cylinderAxisZ, cylinderOrigin)

      cylinderToWorldChangeOfFrameTransformNode = slicer.vtkMRMLLinearTransformNode()
      cylinderToWorldChangeOfFrameTransformNode.SetName("temp%d" % i)
      slicer.mrmlScene.AddNode(cylinderToWorldChangeOfFrameTransformNode)

      cylinderToWorldChangeOfFrameTransformNode.SetMatrixTransformToParent(cylinderToWorldChangeOfFrameMatrix)

      cylinderToWorldChangeOfFrameTransformNode.UpdateScene(slicer.mrmlScene)

      cylinderModel.SetAndObserveTransformNodeID(cylinderToWorldChangeOfFrameTransformNode.GetID())
      cylinderModel.HardenTransform()
      
      cylinderTransformationSuccess = cylinderModel.HardenTransform()
      if not (cylinderTransformationSuccess):
        Exception('Hardening transforms was not successful')

      displayNode = cylinderModel.GetDisplayNode()
      displayNode.AddViewNodeID(slicer.FIBULA_VIEW_ID)

      moveNodeToFolder(cylinderToWorldChangeOfFrameTransformNode, cylindersTransformsFolder)
    
    removeFolder(cylindersTransformsFolder)

    # the cylinders are shown with the fibula normalization like the guide base they go through
    self.updateNormalizationFibulaLineTransform(None)
  
  @saveExecutedMethodWithTelemetry
  def createCylindersFromFiducialListAndMandibleSurgicalGuideBase(self):
    mandibleCylindersModelsFolder = getFolder("Mandible Cylinders Models", reset = True)
    cylindersTransformsFolder = getFolder("Cylinders Transforms")
    
    parameterNode = self.getParameterNode()
    mandibleFiducialList = self.getMandibleFiducials()
    mandibleSurgicalGuideBaseModel = parameterNode.GetNodeReference("mandibleSurgicalGuideBaseModel")
    if mandibleSurgicalGuideBaseModel is None:
      mandibleSurgicalGuideBaseModel = self.getCurrentMandibleModel() # we are just reading a normal
    mandibleScrewHoleCylinderRadius = float(parameterNode.GetParameter("mandibleScrewHoleCylinderRadius_mm"))

    normalsOfSurgicalGuideBaseModel = slicer.util.arrayFromModelPointData(mandibleSurgicalGuideBaseModel, 'Normals')
    
    surgicalGuideBaseMesh = mandibleSurgicalGuideBaseModel.GetMesh()

    for i in range(mandibleFiducialList.GetNumberOfControlPoints()):
      cylinderOrigin = [0,0,0]
      mandibleFiducialList.GetNthControlPointPosition(i,cylinderOrigin)

      pointID = surgicalGuideBaseMesh.FindPoint(cylinderOrigin)

      normalAtPointID = normalsOfSurgicalGuideBaseModel[pointID]

      cylinderAxisX = [0,0,0]
      cylinderAxisY = [0,0,0]
      cylinderAxisZ = normalAtPointID
      vtk.vtkMath.Perpendiculars(cylinderAxisZ,cylinderAxisX,cylinderAxisY,0)

      cylinderModel = createCylinder("cylinder%d" % i, mandibleScrewHoleCylinderRadius)
      moveNodeToFolder(cylinderModel, mandibleCylindersModelsFolder)
      
      cylinderToWorldChangeOfFrameMatrix = self.getAxes1ToWorldChangeOfFrameMatrix(cylinderAxisX, cylinderAxisY, cylinderAxisZ, cylinderOrigin)

      cylinderToWorldChangeOfFrameTransformNode = slicer.vtkMRMLLinearTransformNode()
      cylinderToWorldChangeOfFrameTransformNode.SetName("temp%d" % i)
      slicer.mrmlScene.AddNode(cylinderToWorldChangeOfFrameTransformNode)

      cylinderToWorldChangeOfFrameTransformNode.SetMatrixTransformToParent(cylinderToWorldChangeOfFrameMatrix)

      cylinderToWorldChangeOfFrameTransformNode.UpdateScene(slicer.mrmlScene)

      cylinderModel.SetAndObserveTransformNodeID(cylinderToWorldChangeOfFrameTransformNode.GetID())
      cylinderModel.HardenTransform()

      cylinderTransformationSuccess = cylinderModel.HardenTransform()
      if not (cylinderTransformationSuccess):
        Exception('Hardening transforms was not successful')
      
      displayNode = cylinderModel.GetDisplayNode()
      displayNode.AddViewNodeID(slicer.MANDIBLE_VIEW_ID)
      
      moveNodeToFolder(cylinderToWorldChangeOfFrameTransformNode, cylindersTransformsFolder)

    removeFolder(cylindersTransformsFolder)

  def createCylindersFromFiducialListAndNeomandiblePieces(self):
    #self.create3DModelOfTheReconstruction()

    parameterNode = self.getParameterNode()
    mandibularCurve = parameterNode.GetNodeReference("mandibleCurve")
    mandibleReconstructionModel = parameterNode.GetNodeReference("mandibleReconstructionModel")
    dentalImplantsFiducialList = parameterNode.GetNodeReference("dentalImplantsFiducialList")
    dentalImplantCylinderRadius = float(parameterNode.GetParameter("dentalImplantCylinderRadius_mm"))
    dentalImplantCylinderHeight = float(parameterNode.GetParameter("dentalImplantCylinderHeight_mm"))
    dentalImplantDrillGuideWall = float(parameterNode.GetParameter("dentalImplantDrillGuideWall_mm"))

    #mandibleReconstructionModelDisplayNode = mandibleReconstructionModel.GetDisplayNode()
    #mandibleReconstructionModelDisplayNode.SetVisibility(False)

    dentalImplantsCylindersModelsFolder = getFolder("Dental Implants Cylinders Models", reset = True)
    dentalImplantsPlanesFolder = getFolder("dentalImplants Planes", reset = True)
    dentalImplantsCylindersTransformsFolder = getFolder("Dental Implants Cylinders Transforms", reset = True)
    fibulaDentalImplantsCylindersModelsFolder = getFolder("Fibula Dental Implants Cylinders Models", reset = True)
    biggerFibulaDentalImplantsCylindersModelsFolder = getFolder("Bigger Fibula Dental Implants Cylinders Models", reset = True)
    
    transformedFibulaPiecesList = createListFromFolderName("Transformed Fibula Pieces")

    noCapsTransformedFibulaPiecesFolder = getFolder("No Caps Transformed Fibula Pieces", reset = True)

    #create noCapsTransformedFibulaPieces
    for i in range(len(transformedFibulaPiecesList)):
      noCapsTransformedFibulaPiece = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode')
      noCapsTransformedFibulaPiece.SetName(f"noCapsTransformedFibulaPiece {i}")
      noCapsTransformedFibulaPiece.CreateDefaultDisplayNodes()
      noCapsTransformedFibulaPiece.GetDisplayNode().SetVisibility(False)

      connectivityFilter = vtk.vtkConnectivityFilter()
      connectivityFilter.SetInputData(transformedFibulaPiecesList[i].GetMesh())
      connectivityFilter.SetExtractionModeToLargestRegion()
      connectivityFilter.Update()

      noCapsTransformedFibulaPiece.SetAndObserveMesh(calculateNormals(connectivityFilter.GetOutput()))
      moveNodeToFolder(noCapsTransformedFibulaPiece, noCapsTransformedFibulaPiecesFolder)

    noCapsTransformedFibulaPiecesList = createListFromFolderName("No Caps Transformed Fibula Pieces")
    
    mandibleViewNode = slicer.mrmlScene.GetSingletonNode(slicer.MANDIBLE_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
    fibulaViewNode = slicer.mrmlScene.GetSingletonNode(slicer.FIBULA_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")

    aux = slicer.mrmlScene.GetNodeByID('vtkMRMLColorTableNodeFileMediumChartColors.txt')
    colorTable = aux.GetLookupTable()
    ind = 0# Because it is the last color fibula segments will take
    colorwithalpha = colorTable.GetTableValue(ind)
    color = [colorwithalpha[0],colorwithalpha[1],colorwithalpha[2]]

    for i in range(dentalImplantsFiducialList.GetNumberOfControlPoints()):
      dentalImplantCylinderModel = createCylinder("implantCylinder%d" % i,dentalImplantCylinderRadius,dentalImplantCylinderHeight)
      moveNodeToFolder(dentalImplantCylinderModel, dentalImplantsCylindersModelsFolder)

      dentalImplantCylinderDisplayNode = dentalImplantCylinderModel.GetDisplayNode()
      dentalImplantCylinderDisplayNode.AddViewNodeID(mandibleViewNode.GetID())
      dentalImplantCylinderDisplayNode.SetColor(color)

      fibulaDentalImplantCylinderModel = createCylinder("fibulaImplantCylinder%d" % i,dentalImplantCylinderRadius)
      moveNodeToFolder(fibulaDentalImplantCylinderModel, fibulaDentalImplantsCylindersModelsFolder)
      
      fibulaDentalImplantCylinderDisplayNode = fibulaDentalImplantCylinderModel.GetDisplayNode()
      fibulaDentalImplantCylinderDisplayNode.AddViewNodeID(fibulaViewNode.GetID())
      fibulaDentalImplantCylinderDisplayNode.SetVisibility(False)
      fibulaDentalImplantCylinderDisplayNode.SetColor(color)

      biggerFibulaDentalImplantCylinderModel = createCylinder("biggerFibulaImplantCylinder%d" % i,dentalImplantCylinderRadius + dentalImplantDrillGuideWall,dentalImplantCylinderHeight)
      moveNodeToFolder(biggerFibulaDentalImplantCylinderModel, biggerFibulaDentalImplantsCylindersModelsFolder)
      
      biggerFibulaDentalImplantCylinderDisplayNode = biggerFibulaDentalImplantCylinderModel.GetDisplayNode()
      biggerFibulaDentalImplantCylinderDisplayNode.AddViewNodeID(fibulaViewNode.GetID())
      biggerFibulaDentalImplantCylinderDisplayNode.SetVisibility(False)
      biggerFibulaDentalImplantCylinderDisplayNode.SetColor(color)

      #Create dentalImplant plane
      dentalImplantPlane = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsPlaneNode", "dentalImplant Plane%d" % i)
      slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(dentalImplantPlane)
      moveNodeToFolder(dentalImplantPlane, dentalImplantsPlanesFolder)

      dentalImplantPlane.SetAxes([1,0,0],[0,1,0],[0,0,1])
      dentalImplantPlane.SetOrigin([0,0,0])
      dentalImplantPlane.SetAttribute("isDentalImplantPlane","True")
      dentalImplantPlane.SetPlaneType(slicer.vtkMRMLMarkupsPlaneNode.PlaneType3Points)

      displayNode = dentalImplantPlane.GetDisplayNode()
      mandibleViewNode = slicer.mrmlScene.GetSingletonNode(slicer.MANDIBLE_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
      displayNode.AddViewNodeID(mandibleViewNode.GetID())
      displayNode.SetGlyphScale(slicer.PLANE_GLYPH_SCALE)
      displayNode.SetOpacity(0)
      displayNode.HandlesInteractiveOn()
      displayNode.RotationHandleVisibilityOn()
      displayNode.TranslationHandleVisibilityOn()
      displayNode.ScaleHandleVisibilityOff()
      displayNode.SetRotationHandleComponentVisibility(True,True,False,False)

      pos = [0,0,0]
      dentalImplantsFiducialList.GetNthControlPointPosition(i,pos)
      pos = np.array(pos)

      # searchModelClosestToPointFromList
      nearestPieceIndex = 0
      nearestDistance = 1e5
      for j in range(1,len(noCapsTransformedFibulaPiecesList)):
        currentDistance = np.linalg.norm(
          pos - getClosestModelPointToPosition(noCapsTransformedFibulaPiecesList[j],pos)
        )
        
        if currentDistance < nearestDistance:
          nearestPieceIndex = j
          nearestDistance = currentDistance

      dentalImplantAxisZ = getAverageNormalFromModelPoint2(
        noCapsTransformedFibulaPiecesList[nearestPieceIndex],
        pos
      )

      if dentalImplantAxisZ is None:
        dentalImplantAxisZ = np.zeros(3)
        dentalImplantAxisZ[2] = 1

      dentalImplantAxisZ = dentalImplantAxisZ/np.linalg.norm(dentalImplantAxisZ)

      closestCurvePoint = [0,0,0]
      closestCurvePointIndex = mandibularCurve.GetClosestPointPositionAlongCurveWorld(pos,closestCurvePoint)
      matrix = vtk.vtkMatrix4x4()
      mandibularCurve.GetCurvePointToWorldTransformAtPointIndex(closestCurvePointIndex,matrix)
      mandibularCurveX = np.array([matrix.GetElement(0,0),matrix.GetElement(1,0),matrix.GetElement(2,0)])
      normalToDentalImplantAxisZAndMandibularCurveX = [0,0,0]
      vtk.vtkMath.Cross(dentalImplantAxisZ, mandibularCurveX, normalToDentalImplantAxisZAndMandibularCurveX)
      normalToDentalImplantAxisZAndMandibularCurveX = normalToDentalImplantAxisZAndMandibularCurveX/np.linalg.norm(normalToDentalImplantAxisZAndMandibularCurveX)


      dentalImplantAxisX = [0,0,0]
      dentalImplantAxisY =  [0,0,0]
      vtk.vtkMath.Cross(normalToDentalImplantAxisZAndMandibularCurveX, dentalImplantAxisZ, dentalImplantAxisX)
      dentalImplantAxisX = dentalImplantAxisX/np.linalg.norm(dentalImplantAxisX)
      vtk.vtkMath.Cross(dentalImplantAxisZ, dentalImplantAxisX, dentalImplantAxisY)
      dentalImplantAxisY = dentalImplantAxisY/np.linalg.norm(dentalImplantAxisY)

      dentalImplantPlane.SetAxes(dentalImplantAxisX,dentalImplantAxisY,dentalImplantAxisZ)
      dentalImplantPlane.SetOrigin(pos)

      dentalImplantCylinderTransformNode = slicer.vtkMRMLLinearTransformNode()
      dentalImplantCylinderTransformNode.SetName("dentalImplantTransform%d" % i)
      slicer.mrmlScene.AddNode(dentalImplantCylinderTransformNode)

      dentalImplantPlaneToWorldMatrix = vtk.vtkMatrix4x4()
      dentalImplantPlane.GetObjectToWorldMatrix(dentalImplantPlaneToWorldMatrix)
      dentalImplantCylinderTransformNode.SetMatrixTransformToParent(dentalImplantPlaneToWorldMatrix)

      dentalImplantCylinderTransformNode.UpdateScene(slicer.mrmlScene)

      dentalImplantCylinderModel.SetAndObserveTransformNodeID(dentalImplantCylinderTransformNode.GetID())
      
      moveNodeToFolder(dentalImplantCylinderTransformNode, dentalImplantsCylindersTransformsFolder)

      observer = dentalImplantPlane.AddObserver(slicer.vtkMRMLMarkupsNode.PointModifiedEvent,self.onDentalImplantPlaneMoved)
      self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList.append([observer,dentalImplantPlane.GetID(),dentalImplantCylinderTransformNode.GetID()])

    self.setRedSliceForMarkupsDisplayNodes()

    self.onUpdateFibulaDentalImplantsTimerTimeout()

  def onUpdateFibulaDentalImplantsTimerTimeout(self):
    #check if self.mandibleToFibulaRegistrationTransformMatricesList exists, if not, create it
    if len(self.mandibleToFibulaRegistrationTransformMatricesList) == 0:
      mandibleToFibulaRegistrationTransformNodesList = createListFromFolderName("Mandible2Fibula transforms")
      if len(mandibleToFibulaRegistrationTransformNodesList) != 0:
        for i in range(len(mandibleToFibulaRegistrationTransformNodesList)):
          mandibleToFibulaRegistrationMatrix = vtk.vtkMatrix4x4()
          mandibleToFibulaRegistrationTransformNodesList[i].GetMatrixTransformToParent(mandibleToFibulaRegistrationMatrix)
          self.mandibleToFibulaRegistrationTransformMatricesList.append(mandibleToFibulaRegistrationMatrix)
      else:
        self.generateFibulaPlanesFibulaBonePiecesAndTransformThemToMandible()

    #Check collision of dentalImplantCylinder with cutBones, create/update a transform and apply it to cylinders
    fibulaDentalImplantsCylindersTransformsFolder = getFolder("Fibula Dental Implants Cylinders Transforms", reset = True)

    transformedFibulaPiecesList = createListFromFolderName("Transformed Fibula Pieces")
    dentalImplantsCylindersModelsList = createListFromFolderName("Dental Implants Cylinders Models")
    fibulaDentalImplantsCylindersModelsList = createListFromFolderName("Fibula Dental Implants Cylinders Models")
    biggerFibulaDentalImplantsCylindersModelsList = createListFromFolderName("Bigger Fibula Dental Implants Cylinders Models")
    fibulaPlanesList = createListFromFolderName("Fibula planes")
    mandiblePlanesList = createListFromFolderName("Mandibular planes")

    for i in range(len(dentalImplantsCylindersModelsList)):
      dentalImplantCylinderModel = dentalImplantsCylindersModelsList[i]
      fibulaDentalImplantCylinderModel = fibulaDentalImplantsCylindersModelsList[i]
      biggerFibulaDentalImplantCylinderModel = biggerFibulaDentalImplantsCylindersModelsList[i]

      biggerFibulaDentalImplantCylinderDisplayNode = biggerFibulaDentalImplantCylinderModel.GetDisplayNode()
      biggerFibulaDentalImplantCylinderDisplayNode.SetVisibility(True)

      #check in what reconstructed bone piece the implant is positioned
      transformedFibulaPieceIndex = 0
      for j in range(len(transformedFibulaPiecesList)):
        transformedFibulaPiece = transformedFibulaPiecesList[j]
        collisionDetection = vtk.vtkCollisionDetectionFilter()
        collisionDetection.SetInputData(0, dentalImplantCylinderModel.GetPolyData())
        collisionDetection.SetInputData(1, transformedFibulaPiece.GetPolyData())
        dentalImplantCylinderModelTransformMatrix = dentalImplantCylinderModel.GetParentTransformNode().GetTransformToParent().GetMatrix()
        collisionDetection.SetMatrix(0, dentalImplantCylinderModelTransformMatrix)
        identityMatrix = vtk.vtkMatrix4x4()
        collisionDetection.SetMatrix(1, identityMatrix)
        collisionDetection.SetBoxTolerance(0.0)
        collisionDetection.SetCellTolerance(0.0)
        collisionDetection.SetNumberOfCellsPerNode(2)
        collisionDetection.Update()
          
        if collisionDetection.GetNumberOfContacts() > 0:
          transformedFibulaPieceIndex = j
          break

      fibulaDentalImplantCylinderTransformNode = slicer.vtkMRMLLinearTransformNode()
      fibulaDentalImplantCylinderTransformNode.SetName("fibulaDentalImplantTransform%d" % i)
      slicer.mrmlScene.AddNode(fibulaDentalImplantCylinderTransformNode)

      dentalImplantCylinderToWorldChangeOfFrameMatrix = (dentalImplantCylinderModel.
        GetParentTransformNode().GetTransformToParent().GetMatrix())
      fibulaDentalImplantCylinderTransform = vtk.vtkTransform()
      fibulaDentalImplantCylinderTransform.PostMultiply()
      fibulaDentalImplantCylinderTransform.Concatenate(dentalImplantCylinderToWorldChangeOfFrameMatrix)
      fibulaDentalImplantCylinderTransform.Concatenate(self.mandibleToFibulaRegistrationTransformMatricesList[transformedFibulaPieceIndex])

      biggerFibulaDentalImplantCylinderTransformMatrix = fibulaDentalImplantCylinderTransform.GetMatrix()
      biggerFibulaDentalImplantCylinderAxisZ = np.array([biggerFibulaDentalImplantCylinderTransformMatrix.GetElement(0,2),
        biggerFibulaDentalImplantCylinderTransformMatrix.GetElement(1,2),biggerFibulaDentalImplantCylinderTransformMatrix.GetElement(2,2)])
      heightOfBiggerFibulaDentalImplantCylinder = float(biggerFibulaDentalImplantCylinderModel.GetAttribute('height'))
      #fibulaDentalImplantCylinderTransform.Translate(heightOfBiggerFibulaDentalImplantCylinder/2*biggerFibulaDentalImplantCylinderAxisZ)

      fibulaDentalImplantCylinderTransformNode.SetMatrixTransformToParent(fibulaDentalImplantCylinderTransform.GetMatrix())

      fibulaDentalImplantCylinderTransformNode.UpdateScene(slicer.mrmlScene)

      fibulaDentalImplantCylinderModel.SetAndObserveTransformNodeID(fibulaDentalImplantCylinderTransformNode.GetID())
      biggerFibulaDentalImplantCylinderModel.SetAndObserveTransformNodeID(fibulaDentalImplantCylinderTransformNode.GetID())
      
      moveNodeToFolder(fibulaDentalImplantCylinderTransformNode, fibulaDentalImplantsCylindersTransformsFolder)

    self.updateNormalizationFibulaLineTransform(None)
  
  @saveExecutedMethodWithTelemetry
  def makeBooleanOperationsToFibulaSurgicalGuideBase(self):
    parameterNode = self.getParameterNode()
    fibulaSurgicalGuideBaseModel = parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel")
    dentalImplantsPlanningAndFibulaDrillGuidesChecked = parameterNode.GetParameter("dentalImplantsPlanningAndFibulaDrillGuides") == "True"

    cylindersModelsList = createListFromFolderName("Fibula Cylinders Models")
    miterBoxesModelsList = createListFromFolderName("miterBoxes Models")
    biggerMiterBoxesModelsList = createListFromFolderName("biggerMiterBoxes Models")
    fibulaDentalImplantsCylindersModelsList = createListFromFolderName("Fibula Dental Implants Cylinders Models")
    biggerFibulaDentalImplantsCylindersModelsList = createListFromFolderName("Bigger Fibula Dental Implants Cylinders Models")
    fibulaTextLabelsModelsList = createListFromFolderName("fibulaTextLabels Models")
    fibulaTextLabelsMode = parameterNode.GetParameter("fibulaTextLabelsMode")

    booleanOperationsBackend = parameterNode.GetParameter("booleanOperationsBackend")

    surgicalGuideModel = slicer.modules.models.logic().AddModel(fibulaSurgicalGuideBaseModel.GetPolyData())
    surgicalGuideModel.SetName(slicer.mrmlScene.GetUniqueNameByString('FibulaSurgicalGuidePrototype'))
    parentFolder = getFolder("Mandible reconstruction")
    moveNodeToFolder(surgicalGuideModel, parentFolder)

    displayNode = surgicalGuideModel.GetDisplayNode()
    fibulaViewNode = slicer.mrmlScene.GetSingletonNode(slicer.FIBULA_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
    displayNode.AddViewNodeID(fibulaViewNode.GetID())
    displayNode.SetColor(slicer.THREE_D_PRINTABLE_OBJECT_COLOR)

    modelsToUnite = list(biggerMiterBoxesModelsList)
    if fibulaTextLabelsMode == "Emboss":
      modelsToUnite += fibulaTextLabelsModelsList
    if dentalImplantsPlanningAndFibulaDrillGuidesChecked:
      modelsToUnite += biggerFibulaDentalImplantsCylindersModelsList

    modelsToSubtract = cylindersModelsList + miterBoxesModelsList
    if dentalImplantsPlanningAndFibulaDrillGuidesChecked:
      modelsToSubtract += fibulaDentalImplantsCylindersModelsList
    if fibulaTextLabelsMode == "Engrave":
      modelsToSubtract += fibulaTextLabelsModelsList

    # the boolean operations are made in the coordinates of the guide, so it gets the transform of the guide base
    #   (the fibula normalization) like the models united to it or subtracted from it
    self.updateNormalizationFibulaLineTransform(None)
    surgicalGuideModel.SetAndObserveTransformNodeID(fibulaSurgicalGuideBaseModel.GetTransformNodeID())

    combineModelsRobustLogic.makeMultiStepBooleanOperation(
      [surgicalGuideModel] + modelsToUnite + modelsToSubtract,
      ['union']*len(modelsToUnite) + ['difference']*len(modelsToSubtract),
      surgicalGuideModel,
      backend = booleanOperationsBackend
    )

    if surgicalGuideModel.GetPolyData().GetNumberOfPoints() == 0:
      slicer.mrmlScene.RemoveNode(surgicalGuideModel)
      slicer.util.errorDisplay("ERROR: Boolean operations to make fibula surgical guide failed")
      return
    
    # the guide elements are hidden while the guide is visible, and they come back when the guide is hidden
    parameterNode.SetParameter("fibulaSurgicalGuideVisible", str(False)) # hide earlier one
    parameterNode.SetNodeReferenceID("fibulaSurgicalGuidePrototypeModel", surgicalGuideModel.GetID())
    parameterNode.SetParameter("fibulaSurgicalGuideVisible", str(True))

    self.updateNormalizationFibulaLineTransform(None)

  @renderOnlyTheResultOfMethod
  def createSawBoxesFromFirstAndLastMandiblePlanes(self):
    parameterNode = self.getParameterNode()
    mandibularCurve = parameterNode.GetNodeReference("mandibleCurve")
    sawBoxSlotWidth = float(parameterNode.GetParameter("sawBoxSlotWidth_mm"))
    sawBoxSlotLength = float(parameterNode.GetParameter("sawBoxSlotLength_mm"))
    sawBoxSlotHeight = float(parameterNode.GetParameter("sawBoxSlotHeight_mm"))
    sawBoxSlotWall = float(parameterNode.GetParameter("sawBoxSlotWall_mm"))
    clearanceFitPrintingTolerance = float(parameterNode.GetParameter("clearanceFitPrintingTolerance_mm"))
    biggerSawBoxDistanceToMandible = float(parameterNode.GetParameter("biggerSawBoxDistanceToMandible_mm"))
    mandibleModelNode = parameterNode.GetNodeReference("mandibleModelNode")
    kindOfMandibleResection = parameterNode.GetParameter("kindOfMandibleResection")
    sawBoxesGuideType = parameterNode.GetParameter("sawBoxesGuideType")
    mandibleTextLabelsMode = parameterNode.GetParameter("mandibleTextLabelsMode")
    mandibleTextLabelsDepth = float(parameterNode.GetParameter("mandibleTextLabelsDepth_mm"))

    mandibularPlanesList = createListFromFolderName("Mandibular planes")

    if len(mandibularPlanesList) < 2:
      return

    if kindOfMandibleResection == "Segmental Mandibulectomy":
      resectionPlanesList = [mandibularPlanesList[0],mandibularPlanesList[-1]]
      rightMandiblePlane, leftMandiblePlane = self.getRightAndLeftMandibleResectionPlanes()
      sawBoxSidesList = ["Right" if plane.GetID() == rightMandiblePlane.GetID() else "Left" for plane in resectionPlanesList]
    elif kindOfMandibleResection == "Hemimandibulectomy":
      rightMandiblePlane, leftMandiblePlane = self.getRightAndLeftMandibleResectionPlanes()
      mandibleSideToRemove = parameterNode.GetParameter("mandibleSideToRemove")
      if mandibleSideToRemove == "Removing right side":
        resectionPlanesList = [leftMandiblePlane]
        sawBoxSidesList = ["Left"]
      elif mandibleSideToRemove == "Removing left side":
        resectionPlanesList = [rightMandiblePlane]
        sawBoxSidesList = ["Right"]

    biggerSawBoxesModelsFolder = getFolder("biggerSawBoxes Models", reset = True)
    sawBoxTextLabelsModelsFolder = getFolder("sawBoxTextLabels Models", reset = True)
    if sawBoxesGuideType == "Slot":  
      sawBoxesModelsFolder = getFolder("sawBoxes Models", reset = True)
      previewSawBoxesModelsFolder = getFolder("previewSawBoxes Models", reset = True)
    sawBoxesPlanesFolder = getFolder("sawBoxes Planes", reset = True)
    sawBoxesTransformsFolder = getFolder("sawBoxes Transforms", reset = True)
    intersectionsFolder = getFolder("Intersections", reset = True)
    pointsIntersectionsFolder = getFolder("Points Intersections", reset = True)

    mandibleViewNode = slicer.mrmlScene.GetSingletonNode(slicer.MANDIBLE_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")

    #get best fitting plane to curve with curveCrescent normal direction
    curvePoints = slicer.util.arrayFromMarkupsCurvePoints(mandibularCurve)
    if len(curvePoints) <= 2:
      bestFittingPlaneNormalOfCurvePoints = np.array([0,0,1])
    else:
      bestFittingPlaneNormalOfCurvePoints = getBestFittingPlaneNormalFromPoints(curvePoints)

    startIndex = 0
    curveLength = mandibularCurve.GetCurveLengthWorld()
    middleIndex = mandibularCurve.GetCurvePointIndexAlongCurveWorld(startIndex,curveLength/2)
    endIndex = mandibularCurve.GetCurvePointIndexAlongCurveWorld(startIndex,curveLength)
    matrix = vtk.vtkMatrix4x4()
    mandibularCurve.GetCurvePointToWorldTransformAtPointIndex(startIndex,matrix)
    startPoint = np.array([matrix.GetElement(0,3),matrix.GetElement(1,3),matrix.GetElement(2,3)])
    mandibularCurve.GetCurvePointToWorldTransformAtPointIndex(middleIndex,matrix)
    middlePoint = np.array([matrix.GetElement(0,3),matrix.GetElement(1,3),matrix.GetElement(2,3)])
    mandibularCurve.GetCurvePointToWorldTransformAtPointIndex(endIndex,matrix)
    endPoint = np.array([matrix.GetElement(0,3),matrix.GetElement(1,3),matrix.GetElement(2,3)])
    startToMiddle = middlePoint - startPoint
    middleToEnd = endPoint - middlePoint
    normalToCurve = [0,0,0]
    vtk.vtkMath.Cross(startToMiddle, middleToEnd, normalToCurve)
    
    if vtk.vtkMath.Dot(bestFittingPlaneNormalOfCurvePoints,normalToCurve) < 0:
      bestFittingPlaneNormalOfCurvePoints *= -1


    booleanOperationsBackend = parameterNode.GetParameter("booleanOperationsBackend")
    for i in range(len(resectionPlanesList)):
      #sawBoxModel: the numbers are selected arbitrarily to make a box with the correct size then they'll be GUI set
      if i == 0:
        sawBoxName = "sawBox_%d" % i
        biggerSawBoxName = "biggerSawBox%d" % i
        previewSawBoxName = "previewSawBox%d" % i
      else:
        sawBoxName = "sawBox_%d" % (len(mandibularPlanesList)-1)
        biggerSawBoxName = "biggerSawBox%d" % (len(mandibularPlanesList)-1)
        previewSawBoxName = "previewSawBox%d" % (len(mandibularPlanesList)-1)
      sawBoxWidth = sawBoxSlotWidth+2*clearanceFitPrintingTolerance
      sawBoxLength = sawBoxSlotLength
      sawBoxHeight = 70
      if sawBoxesGuideType == "Slot":
        sawBoxModel, __unusedVar = createBox(sawBoxLength,sawBoxHeight,sawBoxWidth,sawBoxName)
        slicer.mrmlScene.RemoveNode(__unusedVar)
        moveNodeToFolder(sawBoxModel, sawBoxesModelsFolder)

        sawBoxDisplayNode = sawBoxModel.GetDisplayNode()
        sawBoxDisplayNode.AddViewNodeID(mandibleViewNode.GetID())
        sawBoxDisplayNode.SetVisibility(False)
      
      elif sawBoxesGuideType == "Border":
        pass # not need to create the sawBox


      if sawBoxesGuideType == "Slot":
        biggerSawBoxWidth = sawBoxSlotWidth+2*clearanceFitPrintingTolerance+2*sawBoxSlotWall
        biggerSawBoxLength = sawBoxSlotLength+2*sawBoxSlotWall
      elif sawBoxesGuideType == "Border":
        biggerSawBoxWidth = sawBoxSlotWidth+clearanceFitPrintingTolerance
        biggerSawBoxLength = sawBoxSlotLength
      biggerSawBoxHeight = sawBoxSlotHeight
      biggerSawBoxModel, __unusedVar = createBox(biggerSawBoxLength,biggerSawBoxHeight,biggerSawBoxWidth,biggerSawBoxName)
      slicer.mrmlScene.RemoveNode(__unusedVar)
      moveNodeToFolder(biggerSawBoxModel, biggerSawBoxesModelsFolder)

      biggerSawBoxDisplayNode = biggerSawBoxModel.GetDisplayNode()
      biggerSawBoxDisplayNode.AddViewNodeID(mandibleViewNode.GetID())

      if sawBoxesGuideType == "Slot":
        # previewSawBoxes
        previewSawBoxModel = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", previewSawBoxName)
        combineModelsRobustLogic.makeBooleanOperation(biggerSawBoxModel, sawBoxModel, previewSawBoxModel, 'difference', backend = booleanOperationsBackend)
        previewSawBoxDisplayNode = previewSawBoxModel.GetDisplayNode()
        previewSawBoxDisplayNode.AddViewNodeID(mandibleViewNode.GetID())

        moveNodeToFolder(previewSawBoxModel, previewSawBoxesModelsFolder)

      #Create sawBox plane
      sawBoxPlane = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsPlaneNode", "sawBox Plane%d" % i)
      slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(sawBoxPlane)
      moveNodeToFolder(sawBoxPlane, sawBoxesPlanesFolder)
      biggerSawBoxDisplayNode.SetVisibility2D(True)
      if sawBoxesGuideType == "Slot":
        biggerSawBoxDisplayNode.SetVisibility3D(False)
      elif sawBoxesGuideType == "Border":
        biggerSawBoxDisplayNode.SetVisibility3D(True)

      sawBoxPlane.SetAxes([1,0,0],[0,1,0],[0,0,1])
      sawBoxPlane.SetOrigin([0,0,0])
      sawBoxPlane.SetAttribute("isSawBoxPlane","True")
      sawBoxPlane.SetPlaneType(slicer.vtkMRMLMarkupsPlaneNode.PlaneType3Points)

      displayNode = sawBoxPlane.GetDisplayNode()
      mandibleViewNode = slicer.mrmlScene.GetSingletonNode(slicer.MANDIBLE_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
      displayNode.AddViewNodeID(mandibleViewNode.GetID())
      displayNode.SetGlyphScale(slicer.PLANE_GLYPH_SCALE)
      displayNode.SetOpacity(0)
      displayNode.HandlesInteractiveOn()
      displayNode.RotationHandleVisibilityOn()
      displayNode.TranslationHandleVisibilityOn()
      displayNode.ScaleHandleVisibilityOff()
      displayNode.SetTranslationHandleComponentVisibility(True,True,False,False)
      displayNode.SetRotationHandleComponentVisibility(False,False,True,False)

      mandiblePlaneMatrix = vtk.vtkMatrix4x4()
      resectionPlanesList[i].GetObjectToWorldMatrix(mandiblePlaneMatrix)
      mandiblePlaneZ = np.array([mandiblePlaneMatrix.GetElement(0,2),mandiblePlaneMatrix.GetElement(1,2),mandiblePlaneMatrix.GetElement(2,2)])
      
      if i == 0:
        intersectionModel = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','Intersection%d' % i)
      else:
        intersectionModel = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','Intersection%d' % (len(mandibularPlanesList)-1))
      intersectionModel.CreateDefaultDisplayNodes()
      getOuterLoopAtPlaneOriginOfIntersectionBetweenModelAnd1Plane(mandibleModelNode,resectionPlanesList[i],intersectionModel)
      
      curvePlanarConvexityDirection = [0,0,0]
      vtk.vtkMath.Cross(mandiblePlaneZ, bestFittingPlaneNormalOfCurvePoints, curvePlanarConvexityDirection)

      if intersectionModel.GetPolyData().GetNumberOfPoints() != 0:
        intersectionModelCentroid = getCentroid(intersectionModel)
        if i == 0:
          pointsIntersectionModel = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','Points Intersection%d' % i)
        else:
          pointsIntersectionModel = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','Points Intersection%d' % (len(mandibularPlanesList)-1))
        pointsIntersectionModel.CreateDefaultDisplayNodes()
        getIntersectionBetweenModelAnd1PlaneWithNormalAndOrigin(intersectionModel,bestFittingPlaneNormalOfCurvePoints,intersectionModelCentroid,pointsIntersectionModel)
        if pointsIntersectionModel.GetPolyData().GetNumberOfPoints() != 0:
          pointOfIntersection = nearestPointOverLineWithTheVectorDirection(pointsIntersectionModel,curvePlanarConvexityDirection)
        else:
          logging.warning(
            f"The saw box of {resectionPlanesList[i].GetName()} is placed from the centroid of its intersection with the mandible "
            "because the line through the centroid does not cross the intersection, the saw box may not be over the mandible"
          )
          pointOfIntersection = intersectionModelCentroid
      else:
        pointOfIntersection = [0,0,0]
        resectionPlanesList[i].GetOrigin(pointOfIntersection)
      moveNodeToFolder(intersectionModel, intersectionsFolder)
      moveNodeToFolder(pointsIntersectionModel, pointsIntersectionsFolder)

      # Y is contralingual
      # Z is curve crescent (and normal of the mandible plane)
      # X is inferior
      sawBoxAxisX = [0,0,0]
      sawBoxAxisY =  [0,0,0]
      sawBoxAxisZ = mandiblePlaneZ
      vtk.vtkMath.Cross(sawBoxAxisZ, bestFittingPlaneNormalOfCurvePoints, sawBoxAxisY)
      sawBoxAxisY = sawBoxAxisY/np.linalg.norm(sawBoxAxisY)
      vtk.vtkMath.Cross(sawBoxAxisY, sawBoxAxisZ, sawBoxAxisX)
      sawBoxAxisX = sawBoxAxisX/np.linalg.norm(sawBoxAxisX)

      if i == 0:
        sawBoxAxisXTranslation = 0
        sawBoxAxisYTranslation = biggerSawBoxHeight/2+biggerSawBoxDistanceToMandible
        sawBoxAxisZTranslation = sawBoxSlotWidth/2
      else:
        sawBoxAxisXTranslation = 0
        sawBoxAxisYTranslation = biggerSawBoxHeight/2+biggerSawBoxDistanceToMandible
        sawBoxAxisZTranslation = -sawBoxSlotWidth/2
      sawBoxAxisOrigin = pointOfIntersection + sawBoxAxisX*sawBoxAxisXTranslation + sawBoxAxisY*sawBoxAxisYTranslation + sawBoxAxisZ*sawBoxAxisZTranslation

      sawBoxPlane.SetAxes(sawBoxAxisX,sawBoxAxisY,sawBoxAxisZ)
      sawBoxPlane.SetOrigin(sawBoxAxisOrigin)

      transformNode = slicer.vtkMRMLLinearTransformNode()
      transformNode.SetName("sawBoxTransform%d" % i)
      slicer.mrmlScene.AddNode(transformNode)

      if sawBoxesGuideType == "Border":
        auxTransform = vtk.vtkTransform()
        auxTransform.PostMultiply()
        if i == 0:
          auxTransform.Translate(0,0,-sawBoxSlotWidth)
        else:
          auxTransform.Translate(0,0,sawBoxSlotWidth)
        transformNode.SetMatrixTransformToParent(auxTransform.GetMatrix())
        biggerSawBoxModel.SetAndObserveTransformNodeID(transformNode.GetID())
        biggerSawBoxTransformationSuccess = biggerSawBoxModel.HardenTransform()
        if not (biggerSawBoxTransformationSuccess):
          Exception('Hardening transforms was not successful')

      sawBoxPlaneToWorldMatrix = vtk.vtkMatrix4x4()
      sawBoxPlane.GetObjectToWorldMatrix(sawBoxPlaneToWorldMatrix)
      transformNode.SetMatrixTransformToParent(sawBoxPlaneToWorldMatrix)

      transformNode.UpdateScene(slicer.mrmlScene)

      biggerSawBoxModel.SetAndObserveTransformNodeID(transformNode.GetID())
      if sawBoxesGuideType == "Slot":
        sawBoxModel.SetAndObserveTransformNodeID(transformNode.GetID())
        previewSawBoxModel.SetAndObserveTransformNodeID(transformNode.GetID())
      
      moveNodeToFolder(transformNode, sawBoxesTransformsFolder)

      observer = sawBoxPlane.AddObserver(slicer.vtkMRMLMarkupsNode.PointModifiedEvent,self.onSawBoxPlaneMoved)
      self.sawBoxPlaneObserversPlaneNodeIDAndTransformIDList.append([observer,sawBoxPlane.GetID(),transformNode.GetID()])

      # every sawBox gets the laterality letter of its side ("R" or "L")
      sawBoxSide = sawBoxSidesList[i]
      textLabel = "R" if sawBoxSide == "Right" else "L"
      if sawBoxSide == "Right":
        sideDirection = np.array([1.0,0.0,0.0])
      else:
        sideDirection = np.array([-1.0,0.0,0.0])
      if np.dot(sawBoxAxisZ, sideDirection) > 0:
        faceSign = 1.0
      else:
        faceSign = -1.0
      if sawBoxesGuideType == "Border":
        # the box polydata was shifted along its local Z axis and hardened above
        if i == 0:
          sawBoxZCenterOffset = -sawBoxSlotWidth
        else:
          sawBoxZCenterOffset = sawBoxSlotWidth
      else:
        sawBoxZCenterOffset = 0
      faceCenter = np.array([0.0, 0.0, sawBoxZCenterOffset + faceSign*biggerSawBoxWidth/2])
      faceNormal = np.array([0.0, 0.0, faceSign])
      # make the letter upright: world superior direction expressed in the
      # sawBox local frame, projected onto the label face (perpendicular to
      # the local Z faceNormal)
      worldSuperior = np.array([0.0, 0.0, 1.0])
      textUp = np.array([
        np.dot(worldSuperior, sawBoxAxisX),
        np.dot(worldSuperior, sawBoxAxisY),
        0.0,
      ])
      textUp = textUp/np.linalg.norm(textUp)
      textLabelModel = self.createTextLabelModel(textLabel, mandibleTextLabelsMode, mandibleTextLabelsDepth,
        faceCenter, faceNormal, textUp, "sawBoxTextLabel_" + textLabel)
      textLabelModel.SetAndObserveTransformNodeID(transformNode.GetID())
      textLabelDisplayNode = textLabelModel.GetDisplayNode()
      textLabelDisplayNode.AddViewNodeID(mandibleViewNode.GetID())
      moveNodeToFolder(textLabelModel, sawBoxTextLabelsModelsFolder)

    removeFolder(intersectionsFolder)
    removeFolder(pointsIntersectionsFolder)

    mandibleSurgicalGuideElementsVisible = (
      (parameterNode.GetParameter("mandibleSurgicalGuideElementsVisible") == "True") and
      (not self.isMandibleSurgicalGuideVisible())
    )
    setFolderItemVisibility(getFolder("sawBoxes Planes"), mandibleSurgicalGuideElementsVisible)
    setFolderItemVisibility(getFolder("previewSawBoxes Models"), mandibleSurgicalGuideElementsVisible)
    setFolderItemVisibility(getFolder("sawBoxTextLabels Models"), mandibleSurgicalGuideElementsVisible)

    self.setRedSliceForModelsDisplayNodes()
    self.setRedSliceForMarkupsDisplayNodes()

    parameterNode.SetParameter("sawBoxesNeedUpdate", str(False))

  def onSawBoxPlaneMoved(self,sourceNode,event):
    for i in range(len(self.sawBoxPlaneObserversPlaneNodeIDAndTransformIDList)):
      if self.sawBoxPlaneObserversPlaneNodeIDAndTransformIDList[i][1] == sourceNode.GetID():
        sawBoxPlane = slicer.mrmlScene.GetNodeByID(self.sawBoxPlaneObserversPlaneNodeIDAndTransformIDList[i][1])
        transformNode = slicer.mrmlScene.GetNodeByID(self.sawBoxPlaneObserversPlaneNodeIDAndTransformIDList[i][2])
        self.removeMovementAlongZAxisFromSawBoxPlaneWithTransform(sawBoxPlane, transformNode)
        sawBoxPlaneToWorldMatrix = vtk.vtkMatrix4x4()
        sawBoxPlane.GetObjectToWorldMatrix(sawBoxPlaneToWorldMatrix)
        transformNode.SetMatrixTransformToParent(sawBoxPlaneToWorldMatrix)

  def removeMovementAlongZAxisFromSawBoxPlaneWithTransform(self, sawBoxPlane, sawBoxTransform):
    """
    The saw box can only translate along its X and Y axes and rotate around its Z axis (the interaction handles it shows).
    Some mouse interactions of Slicer also move the plane along its Z axis or tilt it: middle-button drag of the plane,
    shift + left-button drag of the plane and dragging one of its control points.
    So the plane is put back over the plane of the saw box transform (its last allowed pose): same Z axis and same
    position along it, and the movement inside the plane is kept.
    """
    previousSawBoxToWorld = slicer.util.arrayFromTransformMatrix(sawBoxTransform, toWorld=True)
    previousAxisX = previousSawBoxToWorld[:3,0]
    previousAxisZ = previousSawBoxToWorld[:3,2]/np.linalg.norm(previousSawBoxToWorld[:3,2])
    previousOrigin = previousSawBoxToWorld[:3,3]

    sawBoxPlaneToWorldMatrix = vtk.vtkMatrix4x4()
    sawBoxPlane.GetObjectToWorldMatrix(sawBoxPlaneToWorldMatrix)
    sawBoxPlaneToWorld = slicer.util.arrayFromVTKMatrix(sawBoxPlaneToWorldMatrix)
    axisX = sawBoxPlaneToWorld[:3,0]
    axisZ = sawBoxPlaneToWorld[:3,2]/np.linalg.norm(sawBoxPlaneToWorld[:3,2])
    origin = sawBoxPlaneToWorld[:3,3]

    distanceAlongAxisZ = np.dot(origin - previousOrigin, previousAxisZ)
    objectToBase = slicer.util.arrayFromVTKMatrix(sawBoxPlane.GetObjectToBaseMatrix())
    if (
      abs(distanceAlongAxisZ) < SAW_BOX_PLANE_OUT_OF_PLANE_TOLERANCE and
      np.linalg.norm(axisZ - previousAxisZ) < SAW_BOX_PLANE_OUT_OF_PLANE_TOLERANCE and
      np.allclose(objectToBase, np.eye(4), atol=SAW_BOX_PLANE_OUT_OF_PLANE_TOLERANCE)
    ):
      return

    allowedAxisX = axisX - np.dot(axisX, previousAxisZ)*previousAxisZ
    if np.linalg.norm(allowedAxisX) < SAW_BOX_PLANE_OUT_OF_PLANE_TOLERANCE:
      # the plane was tilted till its X axis is along the previous Z axis
      allowedAxisX = previousAxisX - np.dot(previousAxisX, previousAxisZ)*previousAxisZ
    allowedAxisX = allowedAxisX/np.linalg.norm(allowedAxisX)
    allowedAxisY = np.cross(previousAxisZ, allowedAxisX)
    allowedSawBoxPlaneToWorld = np.eye(4)
    allowedSawBoxPlaneToWorld[:3,0] = allowedAxisX
    allowedSawBoxPlaneToWorld[:3,1] = allowedAxisY
    allowedSawBoxPlaneToWorld[:3,2] = previousAxisZ
    allowedSawBoxPlaneToWorld[:3,3] = origin - distanceAlongAxisZ*previousAxisZ

    # shift + left-button drag moves the plane with its ObjectToBase matrix instead of its control points,
    #   that movement is given to the control points so they keep defining the frame of the saw box
    sawBoxPlane.GetObjectToBaseMatrix().Identity()
    baseToWorldMatrix = vtk.vtkMatrix4x4()
    sawBoxPlane.GetBaseToWorldMatrix(baseToWorldMatrix)
    baseToWorld = slicer.util.arrayFromVTKMatrix(baseToWorldMatrix)
    correctionTransform = vtk.vtkTransform()
    correctionTransform.SetMatrix(slicer.util.vtkMatrixFromArray(allowedSawBoxPlaneToWorld @ np.linalg.inv(baseToWorld)))
    # the interaction handles move the plane with ApplyTransform too
    sawBoxPlane.ApplyTransform(correctionTransform, False)

  def onDentalImplantPlaneMoved(self,sourceNode,event):
    parameterNode = self.getParameterNode()
    makeAllDentalImplanCylindersParallelChecked = parameterNode.GetParameter("makeAllDentalImplanCylindersParallel") == "True"

    orientationToCopyIndex = 0
    copyOrientationIndices = []
    
    for i in range(len(self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList)):
      if self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList[i][1] == sourceNode.GetID():
        orientationToCopyIndex = i
        dentalImplantPlane = slicer.mrmlScene.GetNodeByID(self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList[i][1])
        transformNode = slicer.mrmlScene.GetNodeByID(self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList[i][2])
        dentalImplantPlaneToWorldMatrix = vtk.vtkMatrix4x4()
        dentalImplantPlane.GetObjectToWorldMatrix(dentalImplantPlaneToWorldMatrix)
        transformNode.SetMatrixTransformToParent(dentalImplantPlaneToWorldMatrix)
      else:
        copyOrientationIndices.append(i)

    
    if makeAllDentalImplanCylindersParallelChecked:
      copyFromPlane = slicer.mrmlScene.GetNodeByID(
          self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList[orientationToCopyIndex][1]
      )
      copyFromPlaneObserverTag = (
          self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList[orientationToCopyIndex][0]
      )

      #copyFromPlane.RemoveObserver(copyFromPlaneObserverTag)

      orientationToCopyMatrix = vtk.vtkMatrix4x4()
      copyFromPlane.GetObjectToWorldMatrix(orientationToCopyMatrix)

      for i in range(len(copyOrientationIndices)):
        copyToIndex = copyOrientationIndices[i]
        observerTag = self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList[copyToIndex][0]
        currentDentalImplantPlane = slicer.mrmlScene.GetNodeByID(
          self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList[copyToIndex][1]
        )
        transformNode = slicer.mrmlScene.GetNodeByID(
          self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList[copyToIndex][2]
        )

        currentDentalImplantPlane.RemoveObserver(observerTag)

        currentPlaneToWorld = vtk.vtkMatrix4x4()
        currentDentalImplantPlane.GetObjectToWorldMatrix(currentPlaneToWorld)
        origin = [0,0,0]
        currentPlanePos = [0,0,0,0]
        currentPlaneToWorld.MultiplyPoint(np.append(origin,1.0),currentPlanePos)
        currentPlanePos = currentPlanePos[0:3]

        worldToCurrentPlane = vtk.vtkMatrix4x4()
        vtk.vtkMatrix4x4.Invert(currentPlaneToWorld, worldToCurrentPlane)

        parallelTransform = vtk.vtkTransform()
        parallelTransform.PostMultiply()
        parallelTransform.Concatenate(orientationToCopyMatrix)
        oldTranslation = [0,0,0]
        parallelTransform.GetPosition(oldTranslation)
        parallelTransform.Translate(-oldTranslation[0],-oldTranslation[1],-oldTranslation[2])
        parallelTransform.Translate(currentPlanePos[0],currentPlanePos[1],currentPlanePos[2])

        transformForCurrentDentalImplantPlane = vtk.vtkTransform()
        transformForCurrentDentalImplantPlane.PostMultiply()
        transformForCurrentDentalImplantPlane.Concatenate(worldToCurrentPlane)
        transformForCurrentDentalImplantPlane.Concatenate(parallelTransform)

        for j in range(3):
          oldPos = currentDentalImplantPlane.GetNthControlPointPosition(j)
          newPos = [0,0,0]
          transformForCurrentDentalImplantPlane.TransformPoint(oldPos,newPos)
          currentDentalImplantPlane.SetNthControlPointPosition(j,newPos)

        observerTag = currentDentalImplantPlane.AddObserver(slicer.vtkMRMLMarkupsNode.PointModifiedEvent,self.onDentalImplantPlaneMoved)
        self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList[copyToIndex][0] = observerTag

        transformNode.SetMatrixTransformToParent(parallelTransform.GetMatrix())

      #observerTag = copyFromPlane.AddObserver(slicer.vtkMRMLMarkupsNode.PointModifiedEvent,self.onDentalImplantPlaneMoved)
      #self.dentalImplantPlaneObserversPlaneNodeIDAndTransformIDList[orientationToCopyIndex][0] = observerTag
    
    updateOnDentalImplantPlanesMovement = parameterNode.GetParameter("updateOnDentalImplantPlanesMovement") == "True"

    if updateOnDentalImplantPlanesMovement:
      self.updateFibuladentalImplantsTimer.start()

  @saveExecutedMethodWithTelemetry
  def makeBooleanOperationsToMandibleSurgicalGuideBase(self):
    parameterNode = self.getParameterNode()
    mandibleSurgicalGuideBaseModel = parameterNode.GetNodeReference("mandibleSurgicalGuideBaseModel")
    bothSidesMandibleGuideBaseModel = parameterNode.GetNodeReference("bothSidesMandibleGuideBaseModel")
    useMandibleGuideBasesFromCurves = parameterNode.GetParameter("useMandibleGuideBasesFromCurves") == "True"

    if useMandibleGuideBasesFromCurves:
      mandibleSurgicalGuideBaseModel = bothSidesMandibleGuideBaseModel

    mandibleBridgeModel = parameterNode.GetNodeReference("mandibleBridgeTube")
    
    kindOfMandibleResection = parameterNode.GetParameter("kindOfMandibleResection")

    cylindersModelsList = createListFromFolderName("Mandible Cylinders Models")
    sawBoxesModelsList = createListFromFolderName("sawBoxes Models")
    biggerSawBoxesModelsList = createListFromFolderName("biggerSawBoxes Models")
    sawBoxTextLabelsModelsList = createListFromFolderName("sawBoxTextLabels Models")
    mandibleTextLabelsMode = parameterNode.GetParameter("mandibleTextLabelsMode")

    booleanOperationsBackend = parameterNode.GetParameter("booleanOperationsBackend")

    surgicalGuideModel = slicer.modules.models.logic().AddModel(mandibleSurgicalGuideBaseModel.GetPolyData())
    surgicalGuideModel.SetName(slicer.mrmlScene.GetUniqueNameByString('MandibleSurgicalGuidePrototype'))
    parentFolder = getFolder("Mandible reconstruction")
    moveNodeToFolder(surgicalGuideModel, parentFolder)

    displayNode = surgicalGuideModel.GetDisplayNode()
    mandibleViewNode = slicer.mrmlScene.GetSingletonNode(slicer.MANDIBLE_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
    displayNode.AddViewNodeID(mandibleViewNode.GetID())
    displayNode.SetColor(slicer.THREE_D_PRINTABLE_OBJECT_COLOR)

    self.filterOutUnconnectedModelPiecesAccordingToKindOfMandibleResection(surgicalGuideModel)

    modelsToUnite = list(biggerSawBoxesModelsList)
    if mandibleTextLabelsMode == "Emboss":
      modelsToUnite += sawBoxTextLabelsModelsList
    if (
      mandibleBridgeModel and
      (kindOfMandibleResection == "Segmental Mandibulectomy")
    ):
      modelsToUnite.append(mandibleBridgeModel)

    modelsToSubtract = cylindersModelsList + sawBoxesModelsList
    if mandibleTextLabelsMode == "Engrave":
      modelsToSubtract += sawBoxTextLabelsModelsList

    combineModelsRobustLogic.makeMultiStepBooleanOperation(
      [surgicalGuideModel] + modelsToUnite + modelsToSubtract,
      ['union']*len(modelsToUnite) + ['difference']*len(modelsToSubtract),
      surgicalGuideModel,
      backend = booleanOperationsBackend
    )

    if surgicalGuideModel.GetPolyData().GetNumberOfPoints() == 0:
      slicer.mrmlScene.RemoveNode(surgicalGuideModel)
      slicer.util.errorDisplay("ERROR: Boolean operations to make mandible surgical failed")
      return

    # the guide elements are hidden while the guide is visible, and they come back when the guide is hidden
    parameterNode.SetParameter("mandibleSurgicalGuideVisible", str(False)) # hide earlier one
    parameterNode.SetNodeReferenceID("mandibleSurgicalGuidePrototypeModel", surgicalGuideModel.GetID())
    parameterNode.SetParameter("mandibleSurgicalGuideVisible", str(True))

  def getRightAndLeftMandibleResectionPlanes(self):
    parameterNode = self.getParameterNode()
    mandibleModelNode = parameterNode.GetNodeReference("mandibleModelNode")
    mandibleCentroid = getCentroid(mandibleModelNode)

    planeList = createListFromFolderName("Mandibular planes")
    
    firstMandiblePlaneOrigin = np.zeros(3)
    planeList[0].GetNthControlPointPosition(0,firstMandiblePlaneOrigin)
    lastMandiblePlaneOrigin = np.zeros(3)
    planeList[-1].GetNthControlPointPosition(0,lastMandiblePlaneOrigin)
    centroidToFirstPlane = firstMandiblePlaneOrigin - mandibleCentroid
    centroidToLastPlane = lastMandiblePlaneOrigin - mandibleCentroid
    crossProductResult = np.zeros(3)
    vtk.vtkMath.Cross(centroidToFirstPlane,centroidToLastPlane,crossProductResult)
    crossProductResult = crossProductResult/np.linalg.norm(crossProductResult)
    
    superiorDirection = np.zeros(3)
    superiorDirection[2] = 1

    mandiblePlanesDrawnRightToLeft = (crossProductResult @ superiorDirection) > 0

    if mandiblePlanesDrawnRightToLeft:
      rightPlaneOrigin = firstMandiblePlaneOrigin
      leftPlaneOrigin = lastMandiblePlaneOrigin
      rightPlane = planeList[0]
      leftPlane = planeList[-1]
    else:
      rightPlaneOrigin = lastMandiblePlaneOrigin
      leftPlaneOrigin = firstMandiblePlaneOrigin
      rightPlane = planeList[-1]
      leftPlane = planeList[0]

    #return rightPlaneOrigin, leftPlaneOrigin
    return rightPlane, leftPlane

  @saveExecutedMethodWithTelemetry
  def centerFibulaLine(self):
    with slicer.util.RenderBlocker():
      errorMessage = self.centerFibulaLineAndGetErrorMessage()

    if errorMessage is not None:
      # shown once the rendering is resumed, so the views are updated behind the dialog
      raise slicer.util.errorDisplay(errorMessage)

  def centerFibulaLineAndGetErrorMessage(self):
    """
    Return None if there is no error to show to the user.
    """
    parameterNode = self.getParameterNode()
    fibulaLine = parameterNode.GetNodeReference("fibulaLine")
    fibulaModelNode = parameterNode.GetNodeReference("fibulaModelNode")

    intersectionsFolder = getFolder("Intersections")

    # in the coordinates of the fibula model (the fibula normalization is not applied), like the intersections below
    lineStartPos = np.zeros(3)
    lineEndPos = np.zeros(3)
    fibulaLine.GetNthControlPointPosition(0, lineStartPos)
    fibulaLine.GetNthControlPointPosition(1, lineEndPos)

    numberOfRepetitionsOfPositioningAlgorithm = 5
    for i in range(numberOfRepetitionsOfPositioningAlgorithm):
      fibulaLineNorm = np.linalg.norm(lineEndPos-lineStartPos)
      fibulaLineDirection = (lineEndPos-lineStartPos)/fibulaLineNorm

      fibulaStartIntersectionModel = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','FibulaStartIntersection %d' % i)
      fibulaEndIntersectionModel = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','FibulaEndIntersection %d' % i)
      fibulaStartIntersectionModel.CreateDefaultDisplayNodes()
      fibulaEndIntersectionModel.CreateDefaultDisplayNodes()

      moveNodeToFolder(fibulaStartIntersectionModel, intersectionsFolder)
      moveNodeToFolder(fibulaEndIntersectionModel, intersectionsFolder)

      getIntersectionBetweenModelAnd1PlaneWithNormalAndOrigin(fibulaModelNode,fibulaLineDirection,lineStartPos,fibulaStartIntersectionModel)
      getIntersectionBetweenModelAnd1PlaneWithNormalAndOrigin(fibulaModelNode,fibulaLineDirection,lineEndPos,fibulaEndIntersectionModel)
      lineStartPos = getCentroid(fibulaStartIntersectionModel)
      lineEndPos = getCentroid(fibulaEndIntersectionModel)
      if lineStartPos is None or lineEndPos is None:
        removeFolder(intersectionsFolder)
        return "ERROR: Line has invalid direction, please re-draw it"

    fibulaLine.SetNthControlPointPosition(0,lineStartPos)
    fibulaLine.SetNthControlPointPosition(1,lineEndPos)

    removeFolder(intersectionsFolder)

    fibulaNormalizationTransformChecked = parameterNode.GetParameter("fibulaNormalizationTransform") == "True"
    self.updateNormalizationFibulaLineTransform(fibulaNormalizationTransformChecked)

  def getNodesLinkedToFibula(self):
    parameterNode = self.getParameterNode()
    nodes = []

    for refKey in ["fibulaModelNode", "decimatedFibulaModelNode", "fibulaLine",
                   "fibulaSurgicalGuidePrototypeModel", "miterBoxDirectionLine",
                   "fibulaSurgicalGuideBaseModel", "vesselsModelNode", "decimatedVesselsModelNode",
                   "fibulaFiducialList"]:
      node = parameterNode.GetNodeReference(refKey)
      if node is not None:
        nodes.append(node)

    # Cut Bones: skip last item because it is the resected mandible, not a fibula piece
    cutBonesList = createListFromFolderName("Cut Bones")
    nodes.extend(cutBonesList[:-1])

    folderNames = [
      "Fibula planes",
      "Transformed Mandible Pieces",
      "Transformed Full Mandible",
      "miterBoxes Models",
      "biggerMiterBoxes Models",
      "lowResolutionBiggerMiterBoxes Models",
      "rectanglet Models",
      "previewMiterBoxes Models",
      "fibulaTextLabels Models",
      "Fibula Cylinders Models",
      "Dental Implants Cylinders Models",
      "Fibula Dental Implants Cylinders Models",
      "Bigger Fibula Dental Implants Cylinders Models",
      "Cut Vessels",
    ]
    for mode in slicer.FIBULA_SEGMENTS_MEASUREMENT_MODES:
      folderNames.append("Fibula Segments Lengths %s" % mode)
    for folderName in folderNames:
      nodesList = createListFromFolderName(folderName)
      nodes.extend(nodesList)

    return nodes

  def updateFibulaNormalizationTransformOfCurrentScalarVolume(self):
    """
    The fibula normalization only goes on the fibula CT. The currentScalarVolume observes the
    fibulaNormalizationTransformNode when it is the fibula CT. When it is the mandible CT it stops
    observing it (scenes saved when the normalization went with the shown CT). Other CTs keep their transform
    """
    parameterNode = self.getParameterNode()
    currentScalarVolume = parameterNode.GetNodeReference("currentScalarVolume")
    fibulaNormalizationTransformNode = parameterNode.GetNodeReference("fibulaNormalizationTransformNode")
    if (currentScalarVolume is None) or (fibulaNormalizationTransformNode is None):
      return

    boneOfCurrentScalarVolume = self.getBoneOfCurrentScalarVolume()
    if boneOfCurrentScalarVolume == "fibula":
      currentScalarVolume.SetAndObserveTransformNodeID(fibulaNormalizationTransformNode.GetID())
    elif (
      (boneOfCurrentScalarVolume == "mandible") and
      (currentScalarVolume.GetTransformNodeID() == fibulaNormalizationTransformNode.GetID())
    ):
      currentScalarVolume.SetAndObserveTransformNodeID("")

  def updateFibulaNormalizationTransformOfFibulaSurgicalGuideBase(self, previousFibulaSurgicalGuideBaseModel):
    """
    The fibula normalization goes with the selected fibula guide base. The fibulaSurgicalGuideBaseModel observes the
    fibulaNormalizationTransformNode and the model that was selected before stops observing it, unless it is still
    part of the fibula side (e.g. the fibula model was selected as guide base)
    """
    parameterNode = self.getParameterNode()
    fibulaSurgicalGuideBaseModel = parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel")
    fibulaNormalizationTransformNode = parameterNode.GetNodeReference("fibulaNormalizationTransformNode")
    if fibulaNormalizationTransformNode is None:
      # updateNormalizationFibulaLineTransform creates it and makes the selected guide base observe it
      return

    if fibulaSurgicalGuideBaseModel is not None:
      fibulaSurgicalGuideBaseModel.SetAndObserveTransformNodeID(fibulaNormalizationTransformNode.GetID())

    if (
      (previousFibulaSurgicalGuideBaseModel is not None) and
      (previousFibulaSurgicalGuideBaseModel.GetTransformNodeID() == fibulaNormalizationTransformNode.GetID()) and
      (previousFibulaSurgicalGuideBaseModel not in self.getNodesLinkedToFibula())
    ):
      previousFibulaSurgicalGuideBaseModel.SetAndObserveTransformNodeID("")

  def updateNormalizationFibulaLineTransform(self, fibulaNormalizationTransformChecked):
    parameterNode = self.getParameterNode()
    fibulaLine = parameterNode.GetNodeReference("fibulaLine")
    
    fibulaNormalizationTransformNode = parameterNode.GetNodeReference("fibulaNormalizationTransformNode")
    if fibulaNormalizationTransformNode is None:
      fibulaNormalizationTransformNode = slicer.vtkMRMLLinearTransformNode()
      fibulaNormalizationTransformNode.SetName("FibulaNormalizationTransform")
      fibulaNormalizationTransformNode.SetAttribute("isFibulaNormalizationTransform","True")
      slicer.mrmlScene.AddNode(fibulaNormalizationTransformNode)
      parameterNode.SetNodeReferenceID("fibulaNormalizationTransformNode", fibulaNormalizationTransformNode.GetID())
      moveNodeToFolder(fibulaNormalizationTransformNode, getFolder("BoneReconstructionPlanner"))

    self.updateFibulaNormalizationTransformOfCurrentScalarVolume()

    if fibulaNormalizationTransformChecked is not None:
      parameterNode.SetParameter("fibulaNormalizationTransform", str(fibulaNormalizationTransformChecked))
      if not fibulaNormalizationTransformChecked:
        identityMatrix = vtk.vtkMatrix4x4()
        identityMatrix.Identity()
        fibulaNormalizationTransformNode.SetMatrixTransformToParent(identityMatrix)
      else:
        lineStartPos = np.zeros(3)
        lineEndPos = np.zeros(3)
        fibulaLine.GetNthControlPointPosition(0, lineStartPos)
        fibulaLine.GetNthControlPointPosition(1, lineEndPos)
        fibulaLineDirection = (lineEndPos-lineStartPos)/np.linalg.norm(lineEndPos-lineStartPos)
        lineCenter = (lineStartPos+lineEndPos)/2
        #get rotation
        referenceDirection = np.array([0,0,1])
        rotationAxis = np.cross(fibulaLineDirection, referenceDirection)
        rotationAngle = np.arccos(np.dot(fibulaLineDirection, referenceDirection))
        rotationTransform = vtk.vtkTransform()
        rotationTransform.PostMultiply()
        rotationTransform.Translate(-lineCenter)
        rotationTransform.RotateWXYZ(np.degrees(rotationAngle), rotationAxis)
        rotationTransform.Translate(lineCenter)
        fibulaNormalizationTransformNode.SetMatrixTransformToParent(rotationTransform.GetMatrix())

    fibulaLinkedNodes = self.getNodesLinkedToFibula()
    for node in fibulaLinkedNodes:
      node.SetAndObserveTransformNodeID(fibulaNormalizationTransformNode.GetID())
  
  def setBackgroundVolumeFromID(self,scalarVolumeID):
    redSliceLogic = slicer.app.layoutManager().sliceWidget('Red').sliceLogic()
    redSliceLogic.GetSliceCompositeNode().SetBackgroundVolumeID(scalarVolumeID)
    greenSliceLogic = slicer.app.layoutManager().sliceWidget('Green').sliceLogic()
    greenSliceLogic.GetSliceCompositeNode().SetBackgroundVolumeID(scalarVolumeID)
    yellowSliceLogic = slicer.app.layoutManager().sliceWidget('Yellow').sliceLogic()
    yellowSliceLogic.GetSliceCompositeNode().SetBackgroundVolumeID(scalarVolumeID)

  @saveExecutedMethodWithTelemetry
  def create3DModelOfTheReconstruction(self):
    import time
    startTime = time.time()
    logging.info('Processing started')

    parameterNode = self.getParameterNode()

    if parameterNode.GetParameter("useNonDecimatedModelsForPreview") != "True":
      parameterNode.SetParameter("useNonDecimatedModelsForPreview","True")
      self.onGenerateFibulaPlanesTimerTimeout()

    transformedFibulaPiecesList = createListFromFolderName("Transformed Fibula Pieces")
    planeList = createListFromFolderName("Mandibular planes")

    if len(transformedFibulaPiecesList) == 0:
      return

    modelsLogic = slicer.modules.models.logic()
    mandibleReconstructionModel = modelsLogic.AddModel(vtk.vtkPolyData())
    mandibleReconstructionModel.SetName(slicer.mrmlScene.GetUniqueNameByString('MandibleReconstructionModel'))

    displayNode = mandibleReconstructionModel.GetDisplayNode()
    mandibleViewNode = slicer.mrmlScene.GetSingletonNode(slicer.MANDIBLE_VIEW_SINGLETON_TAG, "vtkMRMLViewNode")
    displayNode.AddViewNodeID(mandibleViewNode.GetID())
    displayNode.SetColor(slicer.THREE_D_PRINTABLE_OBJECT_COLOR)

    parentFolder = getFolder("Mandible reconstruction")
    moveNodeToFolder(mandibleReconstructionModel, parentFolder)

    cutBonesList = createListFromFolderName("Cut Bones")
    resectedMandible = cutBonesList[-1]

    scaledFibulaPiecesFolder = getFolder("Scaled Fibula Pieces")
    self.exportScaledFibulaPiecesForNeomandibleReconstructionToFolder(scaledFibulaPiecesFolder)
    scaledFibulaPiecesList = createListFromFolderName("Scaled Fibula Pieces")

    booleanOperationsBackend = parameterNode.GetParameter("booleanOperationsBackend")
    listOfObjectsToUnite = scaledFibulaPiecesList + [resectedMandible]
    interCondylarBeamBox = parameterNode.GetNodeReference("interCondylarBeamBox")
    if interCondylarBeamBox is not None:
      listOfObjectsToUnite.append(interCondylarBeamBox)
    combineModelsRobustLogic.makeMultiStepBooleanOperation(
      listOfObjectsToUnite,
      ['union']*(len(listOfObjectsToUnite)-1),
      mandibleReconstructionModel,
      backend = booleanOperationsBackend
    )

    removeFolder(scaledFibulaPiecesFolder)

    if mandibleReconstructionModel.GetPolyData().GetNumberOfPoints() == 0:
      slicer.mrmlScene.RemoveNode(mandibleReconstructionModel)
      slicer.util.errorDisplay("ERROR: Boolean operations to make neomandible model failed")
      return
    
    parameterNode.SetNodeReferenceID("mandibleReconstructionModel", mandibleReconstructionModel.GetID())
    parameterNode.SetParameter("neomandibleVisible", "True")

  def getLatestSurgicalGuidesAndNeomandibleModels(self):
    """
    Returns the latest created fibula surgical guide, mandible surgical guide and neomandible, in that order,
    as (description, model) pairs. The model is None if it was not created yet.
    """
    parameterNode = self.getParameterNode()
    return [
      ("fibula surgical guide", parameterNode.GetNodeReference("fibulaSurgicalGuidePrototypeModel")),
      ("mandible surgical guide", parameterNode.GetNodeReference("mandibleSurgicalGuidePrototypeModel")),
      ("neomandible", parameterNode.GetNodeReference("mandibleReconstructionModel")),
    ]

  def getSTLFilePathOfModelInFolder(self, model, folderPath):
    """
    The STL file is named after the model, without the characters that are not valid on file names
    (the model ID is used if no character is left)
    """
    fileNameWithoutExtension = slicer.app.coreIOManager().forceFileNameValidCharacters(model.GetName())
    if fileNameWithoutExtension == "":
      fileNameWithoutExtension = model.GetID()
    return os.path.join(folderPath, fileNameWithoutExtension + ".stl")

  @saveExecutedMethodWithTelemetry
  def exportLatestSurgicalGuidesAndNeomandibleAsSTLFilesToFolder(self, folderPath):
    """
    Export the latest created fibula surgical guide, mandible surgical guide and neomandible as STL files
    (the format used by 3D printers) to folderPath. The ones not created yet are skipped.
    The models are exported in their own coordinates (their parent transform, e.g. the fibula normalization, is not applied)
    and their storage nodes are not changed, so saving the scene is not affected.
    Returns the list of the exported file paths.
    """
    exportedSTLFilePathsList = []
    for description, model in self.getLatestSurgicalGuidesAndNeomandibleModels():
      if model is None:
        continue
      stlFilePath = self.getSTLFilePathOfModelInFolder(model, folderPath)
      if not slicer.util.exportNode(model, stlFilePath, {}):
        raise RuntimeError(f"Failed to export {model.GetName()} to {stlFilePath}")
      exportedSTLFilePathsList.append(stlFilePath)
    return exportedSTLFilePathsList

  def getNextVersionOfPlanFilePath(self, planFilePath):
    """
    Path of the next version of a plan file, in the same folder and as a .mrb file:
    "case_v03.mrb" gives "case_v04.mrb" (the zero padding is kept, "case_v09.mrb" gives "case_v10.mrb")
    and a name without version, e.g. "case.mrb", gives "case_v02.mrb" because it counts as the first version.
    The version number keeps increasing while the file exists, so the suggested file is never overwritten.
    """
    import re
    folderPath = os.path.dirname(planFilePath)
    fileNameWithoutExtension = os.path.splitext(os.path.basename(planFilePath))[0]
    versionMatch = re.match(r"^(.*[_\- ][vV])(\d+)$", fileNameWithoutExtension)
    if versionMatch:
      fileNamePrefix = versionMatch.group(1)
      versionNumberText = versionMatch.group(2)
      version = int(versionNumberText) + 1
    else:
      fileNamePrefix = fileNameWithoutExtension + "_v"
      versionNumberText = "01"
      version = 2
    versionDigits = len(versionNumberText)
    nextPlanFilePath = os.path.join(folderPath, f"{fileNamePrefix}{version:0{versionDigits}d}.mrb")
    while os.path.exists(nextPlanFilePath):
      version += 1
      nextPlanFilePath = os.path.join(folderPath, f"{fileNamePrefix}{version:0{versionDigits}d}.mrb")
    return nextPlanFilePath

  @saveExecutedMethodWithTelemetry
  def savePlanToFile(self, planFilePath):
    """
    Save the whole scene (CTs, segmentations, plan and surgical guides) to planFilePath,
    as a single .mrb file (Medical Reality Bundle)
    """
    if not slicer.util.saveScene(planFilePath, {}):
      raise RuntimeError(f"Failed to save the plan to {planFilePath}")

  @saveExecutedMethodWithTelemetry
  def loadPlanFromFileClosingTheCurrentScene(self, planFilePath):
    """
    Close the current scene and load the plan (i.e. the scene) saved on planFilePath, a .mrb or .mrml file.
    The scene is closed so that the loaded plan is not mixed with the current one.
    Raises RuntimeError if the plan can't be loaded.
    """
    if not os.path.isfile(planFilePath):
      raise RuntimeError(f"The plan file does not exist: {planFilePath}")
    # Closed as "File > Close scene" does and then loaded, not with the "clear" loading option: that option closes
    # and imports in batch processing mode, so the subject hierarchy of the loaded plan would only be created after
    # the import ends and BRP would create a second plan folder while updating its GUI at the end of the import
    slicer.mrmlScene.Clear(0)
    slicer.mrmlScene.SetURL("")
    slicer.util.loadScene(planFilePath)

  def getModifiedNodesThatWouldBeLostByClosingTheScene(self):
    """
    Nodes modified since the scene was loaded or saved, the same check as the "Close scene" of Slicer.
    Empty if the scene has nothing to save, e.g. only the pristine plan created when the module is opened.
    Slicer marks the data of the scene as modified after saving or loading a .mrb file (its data files are
    only in the bundle), so in practice the list is not empty while a plan with data is open: unsaved work
    is never lost without asking.
    """
    scene = slicer.mrmlScene
    shNode = scene.GetSubjectHierarchyNode()
    BRPFolderID = shNode.GetItemByName("BoneReconstructionPlanner")
    nodeIDsOfPristinePlan = set()
    if BRPFolderID and self.isFolderOfPristinePlan(BRPFolderID):
      childIDs = vtk.vtkIdList()
      shNode.GetItemChildren(BRPFolderID, childIDs, True)
      for i in range(childIDs.GetNumberOfIds()):
        dataNode = shNode.GetItemDataNode(childIDs.GetId(i))
        if dataNode is not None:
          nodeIDsOfPristinePlan.add(dataNode.GetID())
    sceneHasDisplayableNodesOutsidePristinePlan = any(
      (not displayableNode.GetHideFromEditors()) and (displayableNode.GetID() not in nodeIDsOfPristinePlan)
      for displayableNode in slicer.util.getNodesByClass("vtkMRMLDisplayableNode")
    )
    if not sceneHasDisplayableNodesOutsidePristinePlan:
      return []

    modifiedStorableNodes = vtk.vtkCollection()
    scene.GetStorableNodesModifiedSinceRead(modifiedStorableNodes)
    modifiedNodesInScene = vtk.vtkCollection()
    scene.GetModifiedSinceRead(modifiedNodesInScene)
    modifiedNodesList = []
    for collection in [modifiedStorableNodes, modifiedNodesInScene]:
      for i in range(collection.GetNumberOfItems()):
        node = collection.GetItemAsObject(i)
        if node not in modifiedNodesList:
          modifiedNodesList.append(node)
    return modifiedNodesList

  def exportScaledFibulaPiecesForNeomandibleReconstructionToFolder(self, scaledFibulaPiecesFolder, scaleFactor=1.001, overlap=0.05):
    planeList = createListFromFolderName("Mandibular planes")
    transformedFibulaPiecesList = createListFromFolderName("Transformed Fibula Pieces")

    def rotationMatrixDirToZ(d):
      # Rotation (3x3) that maps the unit vector d onto the +Z axis (Rodrigues' formula)
      z = np.array([0.0, 0.0, 1.0])
      v = np.cross(d, z)
      c = np.dot(d, z)
      if c > 1.0 - 1e-8:
        return np.eye(3)
      if c < -1.0 + 1e-8:
        return np.diag([1.0, -1.0, -1.0])
      skew = np.array([
        [0.0, -v[2], v[1]],
        [v[2], 0.0, -v[0]],
        [-v[1], v[0], 0.0],
      ])
      return np.eye(3) + skew + skew @ skew * (1.0 / (1.0 + c))

    def vtkMatrixFrom3x3(R):
      m = vtk.vtkMatrix4x4()
      m.Identity()
      for r in range(3):
        for col in range(3):
          m.SetElement(r, col, R[r][col])
      return m

    for i in range(len(transformedFibulaPiecesList)):
      or0 = np.zeros(3)
      planeList[i].GetOrigin(or0)
      or1 = np.zeros(3)
      planeList[i+1].GetOrigin(or1)
      origin = (or0+or1)/2

      # Extend the piece by a fixed amount (overlap) past each cut plane along the
      # inter-plane axis. This guarantees adjacent pieces overlap enough for the
      # boolean union to succeed, independently of the piece length (a proportional
      # scale alone leaves short pieces with minimal contact).
      axis = or1 - or0
      length = np.linalg.norm(axis)
      if length > 0:
        direction = axis / length
        axialScale = (length + 2*overlap) / length
        R = rotationMatrixDirToZ(direction)
      else:
        axialScale = 1.0
        R = np.eye(3)

      scaleTransform = vtk.vtkTransform()
      scaleTransform.PostMultiply()
      scaleTransform.Translate(-origin)
      #Just scale them enough so that boolean union is successful
      scaleTransform.Scale(scaleFactor, scaleFactor, scaleFactor)
      # Align the inter-plane axis with Z, stretch along it, then rotate back
      scaleTransform.Concatenate(vtkMatrixFrom3x3(R))
      scaleTransform.Scale(1.0, 1.0, axialScale)
      scaleTransform.Concatenate(vtkMatrixFrom3x3(R.T))
      scaleTransform.Translate(origin)

      scaleTransformer = vtk.vtkTransformPolyDataFilter()
      scaleTransformer.SetTransform(scaleTransform)
      scaleTransformer.SetInputData(transformedFibulaPiecesList[i].GetPolyData())
      scaleTransformer.Update()

      scaledFibulaPiece = vtk.vtkPolyData()
      scaledFibulaPiece.ShallowCopy(scaleTransformer.GetOutput())

      scaledFibulaPieceModel = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','Scaled Fibula Piece %d' % i)
      scaledFibulaPieceModel.CreateDefaultDisplayNodes()
      scaledFibulaPieceModel.SetAndObservePolyData(scaledFibulaPiece)

      moveNodeToFolder(scaledFibulaPieceModel, scaledFibulaPiecesFolder)

    return

  def t2pd(self, text):
    """Convert a string to a vtkPolyData object."""
    fontPath = os.path.join(os.path.dirname(__file__), 'Resources/Fonts/OpenSans-Bold.ttf')
    return text_to_polydata(text, fontPath)

  def createTextLabelModel(self, text, textLabelsMode, textLabelsDepth,
      faceCenter, faceNormal, textUp, modelName):
    """Create a model node with extruded 3D text positioned over a box face.
    faceCenter, faceNormal (pointing outward) and textUp are given in the
    box-local frame and the output polydata is in that same frame, so the
    model can observe the same transform node as the box it belongs to.
    If textLabelsMode is "Emboss" the text protrudes from the face by
    textLabelsDepth, if it is "Engrave" the text sinks into the box by
    textLabelsDepth. Either way the text overlaps the box face by
    TEXT_LABEL_OVERLAP_EPSILON so boolean operations are robust."""
    # do not merge duplicate points of the flat text with vtkCleanPolyData before
    # extruding: glyph contours touch themselves at pinch points (e.g. where the
    # leg of the "R" meets its bowl) and merging those points makes the extruded
    # solid non-manifold
    flatTextPolydata = self.t2pd(text)

    bounds = flatTextPolydata.GetBounds()
    centerTransform = vtk.vtkTransform()
    centerTransform.Translate(-(bounds[0]+bounds[1])/2, -(bounds[2]+bounds[3])/2, 0)
    centerTransformFilter = vtk.vtkTransformPolyDataFilter()
    centerTransformFilter.SetInputData(flatTextPolydata)
    centerTransformFilter.SetTransform(centerTransform)

    extrusionFilter = vtk.vtkLinearExtrusionFilter()
    extrusionFilter.SetInputConnection(centerTransformFilter.GetOutputPort())
    extrusionFilter.SetExtrusionTypeToVectorExtrusion()
    extrusionFilter.SetVector(0, 0, 1)
    extrusionFilter.SetScaleFactor(textLabelsDepth + TEXT_LABEL_OVERLAP_EPSILON)
    extrusionFilter.CappingOn()

    triangleFilter = vtk.vtkTriangleFilter()
    triangleFilter.SetInputConnection(extrusionFilter.GetOutputPort())

    normalsFilter = vtk.vtkPolyDataNormals()
    normalsFilter.SetInputConnection(triangleFilter.GetOutputPort())
    normalsFilter.ConsistencyOn()
    normalsFilter.AutoOrientNormalsOn()
    # splitting would duplicate points along sharp edges and open the solid
    normalsFilter.SplittingOff()

    if textLabelsMode == "Engrave":
      originShift = -textLabelsDepth
    else:
      originShift = -TEXT_LABEL_OVERLAP_EPSILON
    textOrigin = np.array(faceCenter) + originShift*np.array(faceNormal)
    textX = np.cross(textUp, faceNormal)
    textX = textX/np.linalg.norm(textX)
    textToBoxChangeOfFrameMatrix = self.getAxes1ToWorldChangeOfFrameMatrix(textX, textUp, faceNormal, textOrigin)
    textToBoxTransform = vtk.vtkTransform()
    textToBoxTransform.SetMatrix(textToBoxChangeOfFrameMatrix)
    textToBoxTransformFilter = vtk.vtkTransformPolyDataFilter()
    textToBoxTransformFilter.SetInputConnection(normalsFilter.GetOutputPort())
    textToBoxTransformFilter.SetTransform(textToBoxTransform)
    textToBoxTransformFilter.Update()

    textLabelModel = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode')
    textLabelModel.SetName(slicer.mrmlScene.GetUniqueNameByString(modelName))
    textLabelModel.CreateDefaultDisplayNodes()
    textLabelModel.SetAndObservePolyData(textToBoxTransformFilter.GetOutput())
    return textLabelModel

  def createPlateCurve(self):
    curveNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsCurveNode")
    curveNode.SetName("temp")
    slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(curveNode)
    moveNodeToFolder(curveNode, getFolder("BoneReconstructionPlanner"))
    curveNode.SetName(slicer.mrmlScene.GetUniqueNameByString("plateCurve"))

    displayNode = curveNode.GetDisplayNode()
    mandibleViewNode = slicer.mrmlScene.GetSingletonNode("1", "vtkMRMLViewNode")
    displayNode.AddViewNodeID(mandibleViewNode.GetID())

    self.setRedSliceForMarkupsDisplayNodes()

    #setup placement
    slicer.modules.markups.logic().SetActiveListID(curveNode)
    interactionNode = slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeSingleton")
    interactionNode.SwitchToSinglePlaceMode()

  def createCustomPlate(self):
    #self.create3DModelOfTheReconstruction()

    parameterNode = self.getParameterNode()
    plateCurve = parameterNode.GetNodeReference("plateCurve")

    mandibleReconstructionModel = parameterNode.GetNodeReference("mandibleReconstructionModel")
    if mandibleReconstructionModel is None:
      self.create3DModelOfTheReconstruction()
      mandibleReconstructionModel = parameterNode.GetNodeReference("mandibleReconstructionModel")

    plateCrossSectionalWidth = float(parameterNode.GetParameter("plateCrossSectionalWidth_mm"))
    plateCrossSectionalLength = float(parameterNode.GetParameter("plateCrossSectionalLength_mm"))
    plateCrossSectionalBevelRadiusPorcentage = float(parameterNode.GetParameter("plateCrossSectionalBevelRadiusPorcentage"))
    plateTipsBevelRadius = float(parameterNode.GetParameter("plateTipsBevelRadius"))

    #create cross sectional area of the curve
    cornerOfRectangleXY = np.array([plateCrossSectionalWidth/2, plateCrossSectionalLength/2])
    
    if (plateCrossSectionalWidth < plateCrossSectionalLength):
      plateCrossSectionalBevelRadius = (plateCrossSectionalBevelRadiusPorcentage/100)*plateCrossSectionalWidth
    else:
      plateCrossSectionalBevelRadius = (plateCrossSectionalBevelRadiusPorcentage/100)*plateCrossSectionalLength

    twoJoinPoinstOfBevelAndLinesXY = np.array(
            [
                [cornerOfRectangleXY[0] - plateCrossSectionalBevelRadius, cornerOfRectangleXY[1]],
                [cornerOfRectangleXY[0], cornerOfRectangleXY[1] - plateCrossSectionalBevelRadius]
            ]
        )

    allJoinPointsOfBevelsAndLinesXY = np.array(
            [
                twoJoinPoinstOfBevelAndLinesXY[0],
                twoJoinPoinstOfBevelAndLinesXY[1],
                [twoJoinPoinstOfBevelAndLinesXY[1][0], -twoJoinPoinstOfBevelAndLinesXY[1][1]],
                [twoJoinPoinstOfBevelAndLinesXY[0][0], -twoJoinPoinstOfBevelAndLinesXY[0][1]],
                -twoJoinPoinstOfBevelAndLinesXY[0],
                -twoJoinPoinstOfBevelAndLinesXY[1],
                [-twoJoinPoinstOfBevelAndLinesXY[1][0], twoJoinPoinstOfBevelAndLinesXY[1][1]],
                [-twoJoinPoinstOfBevelAndLinesXY[0][0], twoJoinPoinstOfBevelAndLinesXY[0][1]]
            ]
        )

    bevelCircleArcCenterXY = np.array(
                [cornerOfRectangleXY[0] - plateCrossSectionalBevelRadius, cornerOfRectangleXY[1] - plateCrossSectionalBevelRadius]
        )
    
    bevelCircleArcsCenterXY = np.array(
            [
                bevelCircleArcCenterXY,
                [bevelCircleArcCenterXY[0], -bevelCircleArcCenterXY[1]],
                [-bevelCircleArcCenterXY[0], -bevelCircleArcCenterXY[1]],
                [-bevelCircleArcCenterXY[0], bevelCircleArcCenterXY[1]]
            ]
        )

    #createBevelArcs
    bevelArcsPointList = []
    #segments 0 to n
    nOfsegments = 5
    for i in range(0,len(allJoinPointsOfBevelsAndLinesXY),2):
      bevelArcPoints = self.createAlmostQuarterArcFromPointsAndCenter(allJoinPointsOfBevelsAndLinesXY[i],
        allJoinPointsOfBevelsAndLinesXY[i+1],bevelCircleArcsCenterXY[i//2],nOfsegments)
      bevelArcsPointList.append(bevelArcPoints)

    if len(bevelArcsPointList[0]) != 0:
      arcSegmentLength = np.linalg.norm(bevelArcsPointList[0][0] - allJoinPointsOfBevelsAndLinesXY[0])
    else:
      arcSegmentLength = np.linalg.norm(allJoinPointsOfBevelsAndLinesXY[1] - allJoinPointsOfBevelsAndLinesXY[0])

    allJoinPointsOfBevelsAndLinesXYList = allJoinPointsOfBevelsAndLinesXY.tolist()
    allJoinPointsOfBevelsAndLinesXYListFirstLast = allJoinPointsOfBevelsAndLinesXYList[1:] + [allJoinPointsOfBevelsAndLinesXYList[0]]
    linesPointList = []
    for i in range(0,len(allJoinPointsOfBevelsAndLinesXYListFirstLast),2):
      linePoints = self.createLineFromPointsAndDistanceBetweenPoints(allJoinPointsOfBevelsAndLinesXYListFirstLast[i],
        allJoinPointsOfBevelsAndLinesXYListFirstLast[i+1],arcSegmentLength)
      linesPointList.append(linePoints)

    polygonPoints = []
    for i in range(4):
      polygonPoints += [np.array(allJoinPointsOfBevelsAndLinesXYList[2*i])] + bevelArcsPointList[i] + [np.array(allJoinPointsOfBevelsAndLinesXYList[2*i+1])] + linesPointList[i]


    #Resample input curve
    plateCurveResampled = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsCurveNode")
    plateCurveResampled.SetName("plateCurveResampled")
    slicer.modules.markups.logic().AddNewDisplayNodeForMarkupsNode(plateCurveResampled)

    points = vtk.vtkPoints()
    curvePointsArray = slicer.util.arrayFromMarkupsControlPoints(plateCurve)
    vtkPointsData = vtk.util.numpy_support.numpy_to_vtk(curvePointsArray, deep=1)
    points.SetNumberOfPoints(len(curvePointsArray))
    points.SetData(vtkPointsData)
    plateCurveResampled.SetControlPointPositionsWorld(points)

    plateCurveResampled.ResampleCurveWorld(10)


    cellArray = vtk.vtkCellArray()
    points = vtk.vtkPoints()
    pointID = 0

    startIndex = 0
    curveMatrix = vtk.vtkMatrix4x4()
    plateCurveResampled.GetCurvePointToWorldTransformAtPointIndex(startIndex,curveMatrix)
    plateCurveResampledX = np.array([curveMatrix.GetElement(0,0),curveMatrix.GetElement(1,0),curveMatrix.GetElement(2,0)])
    plateCurveResampledY = np.array([curveMatrix.GetElement(0,1),curveMatrix.GetElement(1,1),curveMatrix.GetElement(2,1)])
    plateCurveResampledZ = np.array([curveMatrix.GetElement(0,2),curveMatrix.GetElement(1,2),curveMatrix.GetElement(2,2)])
    plateCurveResampledOrigin = np.array([curveMatrix.GetElement(0,3),curveMatrix.GetElement(1,3),curveMatrix.GetElement(2,3)])

    
    normalsOfMandibleReconstructionModel = slicer.util.arrayFromModelPointData(mandibleReconstructionModel, 'Normals')
    
    pointsLocator = vtk.vtkPointLocator()
    pointsLocator.SetDataSet(mandibleReconstructionModel.GetPolyData())
    pointsLocator.BuildLocator()

    
    pointIDOfClosestPoint = pointsLocator.FindClosestPoint(plateCurveResampledOrigin)
    normalAtPointID = normalsOfMandibleReconstructionModel[pointIDOfClosestPoint]
    
    vectorSimilarToPlateCurveY = [0,0,0]
    vtk.vtkMath.Cross(plateCurveResampledZ, normalAtPointID, vectorSimilarToPlateCurveY)
    vectorSimilarToPlateCurveY = vectorSimilarToPlateCurveY/np.linalg.norm(vectorSimilarToPlateCurveY)

    epsilon = 0.0001
    angleRadians = vtk.vtkMath.AngleBetweenVectors(plateCurveResampledY,vectorSimilarToPlateCurveY)
    if not (vtk.vtkMath.Dot(plateCurveResampledY,vectorSimilarToPlateCurveY) >= 1.0 - epsilon):
      rotationAxis = [0,0,0]
      vtk.vtkMath.Cross(plateCurveResampledY, vectorSimilarToPlateCurveY, rotationAxis)
      if (vtk.vtkMath.Norm(rotationAxis) < epsilon):
        #plateCurveResampledY + vectorSimilarToPlateCurveY are facing opposite directions.
        rotationAxis = np.copy(plateCurveResampledZ) 
      rotationAxis = rotationAxis/np.linalg.norm(rotationAxis)
    else:
      rotationAxis = np.copy(plateCurveResampledZ)

    if vtk.vtkMath.Dot(plateCurveResampledZ,rotationAxis) < 0:
      rotationAxisMultiplier = -1
    else:
      rotationAxisMultiplier = 1


    curveToWorldTransform = vtk.vtkTransform()
    curveToWorldTransform.PostMultiply()
    curveToWorldTransform.Concatenate(curveMatrix)
    #rotate around plateCurveResampledOrigin
    curveToWorldTransform.Translate(-plateCurveResampledOrigin)
    curveToWorldTransform.RotateWXYZ(vtk.vtkMath.DegreesFromRadians(angleRadians), rotationAxisMultiplier*plateCurveResampledZ)
    curveToWorldTransform.Translate(plateCurveResampledOrigin)
    curveToWorldTransform.TransformVector([1,0,0],plateCurveResampledX)
    #give offset to be away of the mandibleReconstruction
    curveToWorldTransform.Translate(plateCurveResampledX*plateCrossSectionalWidth/2)

    firstTransformedPolygonPoints = []
    for i in range(len(polygonPoints)):
      transformedPolygonPoint = np.zeros(3)
      curveToWorldTransform.TransformPoint(np.append(polygonPoints[i], 0.0), transformedPolygonPoint)
      firstTransformedPolygonPoints.append(transformedPolygonPoint)

    polygon = vtk.vtkPolygon()
    polygon.GetPointIds().SetNumberOfIds(len(firstTransformedPolygonPoints))
    for i in range(len(firstTransformedPolygonPoints)):
        points.InsertNextPoint(firstTransformedPolygonPoints[i])
        polygon.GetPointIds().SetId(i, pointID)
        pointID += 1

    cellArray.InsertNextCell(polygon)

    curvePoints = slicer.util.arrayFromMarkupsCurvePoints(plateCurveResampled)

    for j in range(1,len(curvePoints)):
      curvePoint = curvePoints[j]
      
      secondTransformedPolygonPoints = []
      
      closestCurvePoint = [0,0,0]
      closestCurvePointIndex = plateCurveResampled.GetClosestPointPositionAlongCurveWorld(curvePoint,closestCurvePoint)
      
      curveMatrix = vtk.vtkMatrix4x4()
      plateCurveResampled.GetCurvePointToWorldTransformAtPointIndex(closestCurvePointIndex,curveMatrix)
      plateCurveResampledX = np.array([curveMatrix.GetElement(0,0),curveMatrix.GetElement(1,0),curveMatrix.GetElement(2,0)])
      plateCurveResampledZ = np.array([curveMatrix.GetElement(0,2),curveMatrix.GetElement(1,2),curveMatrix.GetElement(2,2)])
      plateCurveResampledOrigin = np.array([curveMatrix.GetElement(0,3),curveMatrix.GetElement(1,3),curveMatrix.GetElement(2,3)])

      curveToWorldTransform = vtk.vtkTransform()
      curveToWorldTransform.PostMultiply()
      curveToWorldTransform.Concatenate(curveMatrix)
      #rotate around plateCurveResampledOrigin
      curveToWorldTransform.Translate(-plateCurveResampledOrigin)
      curveToWorldTransform.RotateWXYZ(vtk.vtkMath.DegreesFromRadians(angleRadians), rotationAxisMultiplier*plateCurveResampledZ)
      curveToWorldTransform.Translate(plateCurveResampledOrigin)
      curveToWorldTransform.TransformVector([1,0,0],plateCurveResampledX)
      #give offset to be away of the mandibleReconstruction
      curveToWorldTransform.Translate(plateCurveResampledX*plateCrossSectionalWidth/2)
      
      for i in range(len(polygonPoints)):
        transformedPolygonPoint = np.zeros(3)
        curveToWorldTransform.TransformPoint(np.append(polygonPoints[i], 0.0), transformedPolygonPoint)
        secondTransformedPolygonPoints.append(transformedPolygonPoint)

      if self.pointsOverlap(firstTransformedPolygonPoints,secondTransformedPolygonPoints) == True:
        continue
      
      for i in range(len(secondTransformedPolygonPoints)):
        points.InsertNextPoint(secondTransformedPolygonPoints[i])
        pointID += 1

      for k in range(len(firstTransformedPolygonPoints)):
        polygon = vtk.vtkPolygon()
        polygon.GetPointIds().SetNumberOfIds(3)
        polygon.GetPointIds().SetId(0, k + pointID - len(secondTransformedPolygonPoints))
        polygon.GetPointIds().SetId(2, k + pointID - 2*len(secondTransformedPolygonPoints))
        if k!=(len(firstTransformedPolygonPoints) -1):
          polygon.GetPointIds().SetId(1, k + 1 + pointID - len(secondTransformedPolygonPoints))
        else:
          polygon.GetPointIds().SetId(1, pointID - len(secondTransformedPolygonPoints))
        
        cellArray.InsertNextCell(polygon)
        
        polygon = vtk.vtkPolygon()
        polygon.GetPointIds().SetNumberOfIds(3)
        polygon.GetPointIds().SetId(0, k + pointID - 2*len(secondTransformedPolygonPoints))
        if k!=(len(firstTransformedPolygonPoints) -1):
          polygon.GetPointIds().SetId(1, k + 1 + pointID - len(secondTransformedPolygonPoints))
          polygon.GetPointIds().SetId(2, k + 1 + pointID - 2*len(secondTransformedPolygonPoints))
        else:
          polygon.GetPointIds().SetId(1, pointID - len(secondTransformedPolygonPoints))
          polygon.GetPointIds().SetId(2, pointID - 2*len(secondTransformedPolygonPoints))
        
        cellArray.InsertNextCell(polygon)
      
      firstTransformedPolygonPoints = secondTransformedPolygonPoints.copy()

      if j == (len(curvePoints)-1):
        polygon = vtk.vtkPolygon()
        polygon.GetPointIds().SetNumberOfIds(len(polygonPoints))
        for i in range(len(polygonPoints)):
            polygon.GetPointIds().SetId(i, pointID-len(polygonPoints) +i)
        
        cellArray.InsertNextCell(polygon)

    polydata = vtk.vtkPolyData()
    polydata.SetPoints(points)
    polydata.SetPolys(cellArray)

    triangleFilter = vtk.vtkTriangleFilter()
    triangleFilter.SetInputData(polydata)
    triangleFilter.Update()

    extrusionModel = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
    extrusionModel.SetName(slicer.mrmlScene.GetUniqueNameByString('customTitaniumPlatePrototype'))
    extrusionModel.CreateDefaultDisplayNodes()
    extrusionModel.SetAndObservePolyData(triangleFilter.GetOutput())

    slicer.mrmlScene.RemoveNode(plateCurveResampled)

  def pointsOverlap(self,firstPolygonPoints,secondPolygonPoints):
    firstPolygonPoints_np = np.array(firstPolygonPoints, dtype="float")
    secondPolygonPoints_np = np.array(secondPolygonPoints, dtype="float")
    centroidFirstPolygonPoints = np.average(firstPolygonPoints_np, axis=0)
    centroidSecondPolygonPoints = np.average(firstPolygonPoints_np, axis=0)
    defaultDirection = (
      (centroidSecondPolygonPoints - centroidFirstPolygonPoints) / 
      np.linalg.norm(centroidSecondPolygonPoints - centroidFirstPolygonPoints)
    )
    
    for i in range(len(firstPolygonPoints_np)):
      firstPolygonPoint = firstPolygonPoints_np[i]
      for j in range(len(secondPolygonPoints_np)):
        secondPolygonPoint = secondPolygonPoints_np[j]
        direction = secondPolygonPoint - firstPolygonPoint
        projectedOrientedDistance = defaultDirection @ direction.T
        if projectedOrientedDistance < 0:
          return True
    
    return False
  
  def createAlmostQuarterArcFromPointsAndCenter(self,pointStartXY,pointEndXY,centerXY,nOfsegments):
    if nOfsegments <= 1:
      return []

    almostQuarterArcPoints = []

    vectorStart = np.append(pointStartXY - centerXY, 0.0)
    vectorEnd = np.append(pointEndXY - centerXY, 0.0)
    center = np.append(centerXY, 0.0)
    angleRadians = vtk.vtkMath.AngleBetweenVectors(vectorStart, vectorEnd)/nOfsegments
    rotationAxis = [0,0,0]
    vtk.vtkMath.Cross(vectorStart, vectorEnd, rotationAxis)
    rotationAxis = rotationAxis/np.linalg.norm(rotationAxis)
    rotationTransform = vtk.vtkTransform()
    rotationTransform.PostMultiply()
    rotationTransform.Translate(-center)
    rotationTransform.RotateWXYZ(vtk.vtkMath.DegreesFromRadians(angleRadians), rotationAxis)
    rotationTransform.Translate(center)

    transformedPoint = np.append(np.copy(pointStartXY), 0.0)
    for i in range(nOfsegments-1):
      rotationTransform.TransformPoint(transformedPoint, transformedPoint)
      almostQuarterArcPoints.append(transformedPoint[:2])
      transformedPoint = np.copy(transformedPoint)

    return almostQuarterArcPoints

  def createLineFromPointsAndDistanceBetweenPoints(self,pointStartXY,pointEndXY,arcSegmentLength):
    return []

#
# BoneReconstructionPlannerTest
#

class BoneReconstructionPlannerTest(ScriptedLoadableModuleTest):
  """
  This is the test case for your scripted module.
  Uses ScriptedLoadableModuleTest base class, available at:
  https://github.com/Slicer/Slicer/blob/master/Base/Python/slicer/ScriptedLoadableModule.py
  """

  def setUp(self):
    """ Do whatever is needed to reset the state - typically a scene clear will be enough.
    """
    #slicer.util.mainWindow().enabled = False
    slicer.app.processEvents()
    slicer.mrmlScene.Clear()
    slicer.app.processEvents()

  def closeUp(self):
    """ Do whatever is needed to reset the state - typically a scene clear will be enough.
    """
    slicer.app.processEvents()
    slicer.mrmlScene.Clear()
    #slicer.util.mainWindow().enabled = True
    slicer.app.processEvents()
    
  def runTest(self):
    """Used only by 'Reload and Test' button. For cdash tests use test_* as function name.
    """
    self.setUp()
    self.test_FullWorkflow()
    #self.closeUp()
  
  def test_CheckDependencies(self):
    """CDash test that checks the modules and functions BoneReconstructionPlanner uses from the extensions in EXTENSION_DEPENDS are available.
    AI segmentation dependencies are optional (nice to have), so if they are missing only a warning is logged.
    """
    self.section_CheckRequiredDependencies()
    self.section_CheckOptionalAISegmentationDependencies()

  def section_CheckRequiredDependencies(self):
    # Keep in sync with EXTENSION_DEPENDS in CMakeLists.txt
    moduleNameOfExtensionDict = {
      "SurfaceWrapSolidify": "segmenteditorwrapsolidify",
      "MarkupsToModel": "markupstomodel",
      "Sandbox": "combinemodels",
      "Telemetry": "telemetry",
    }
    # What BoneReconstructionPlanner.py and BRPLib/helperFunctions.py call
    attributeNamesOfPythonModuleDict = {
      "slicer": ["vtkMRMLMarkupsToModelNode"],
      "CombineModels": [
        "CombineModelsLogic.availableBackends",
        "CombineModelsLogic.process",
        "CombineModelsLogic.processSteps",
      ],
    }
    missingDependenciesList = (
      self.getMissingModulesList(moduleNameOfExtensionDict)
      + self.getMissingAttributesList(attributeNamesOfPythonModuleDict)
    )
    registeredEffectNamesList = [
      effect.name for effect in slicer.qSlicerSegmentEditorEffectFactory.instance().registeredEffects()
    ]
    if "Wrap Solidify" not in registeredEffectNamesList:
      missingDependenciesList.append('"Wrap Solidify" segment editor effect')
    self.assertEqual(missingDependenciesList, [])

  def section_CheckOptionalAISegmentationDependencies(self):
    # Keep in sync with EXTENSION_DEPENDS in CMakeLists.txt
    moduleNameOfExtensionDict = {
      "SlicerMOOSE": "moose",
      "FennecSeg": "fennecseg",
      "NNUNet": "slicernnunet",
      "DentalSegmentator": "dentalsegmentator",
    }
    # What BRPLib/MOOSEHelper.py, BRPLib/FennecSegHelper.py and BRPLib/DentalSegmentatorHelper.py call
    attributeNamesOfPythonModuleDict = {
      "MOOSE": ["DependencyManager", "MOOSELogic.prepare_data"],
      "FennecSeg": ["FennecSegLogic"],
      "SlicerNNUNetLib": ["InstallLogic", "Parameter", "SegmentationLogic"],
      "DentalSegmentatorLib": ["PythonDependencyChecker"],
    }
    missingDependenciesList = (
      self.getMissingModulesList(moduleNameOfExtensionDict)
      + self.getMissingAttributesList(attributeNamesOfPythonModuleDict)
    )
    if len(missingDependenciesList) > 0:
      logging.warning(
        "AI segmentation will not be available, missing optional dependencies: "
        + ", ".join(missingDependenciesList)
      )

  def getMissingModulesList(self, moduleNameOfExtensionDict):
    return [
      f"{moduleName} module (from {extensionName})"
      for extensionName, moduleName in moduleNameOfExtensionDict.items()
      if not hasattr(slicer.modules, moduleName)
    ]

  def getMissingAttributesList(self, attributeNamesOfPythonModuleDict):
    import importlib
    missingAttributesList = []
    for pythonModuleName, attributeNamesList in attributeNamesOfPythonModuleDict.items():
      try:
        pythonModule = importlib.import_module(pythonModuleName)
      except Exception as e:
        # Not only ImportError: a library can fail while being imported
        missingAttributesList.append(f"{pythonModuleName} ({e})")
        continue
      for attributeName in attributeNamesList:
        attributeOwner = pythonModule
        for attributeNamePart in attributeName.split("."):
          attributeOwner = getattr(attributeOwner, attributeNamePart, None)
        if attributeOwner is None:
          missingAttributesList.append(f"{pythonModuleName}.{attributeName}")
    return missingAttributesList

  def test_PythonGDCMUsesItsOwnSymbols(self):
    """CDash test that checks python-gdcm (installed by MOOSE) does not use the GDCM libraries of Slicer on Linux,
    because that makes Slicer crash at exit. If python-gdcm is not installed only its loader is checked.
    """
    if not hasattr(os, "RTLD_DEEPBIND"):
      self.skipTest("Only Linux mixes the GDCM symbols of python-gdcm and Slicer")

    import importlib.machinery
    import importlib.metadata
    import importlib.util
    import tempfile

    findersList = [
      finder for finder in sys.meta_path if type(finder).__name__ == "GDCMFinderWithItsOwnSymbols"
    ]
    self.assertEqual(len(findersList), 1)
    with tempfile.TemporaryDirectory() as folderPath:
      # An empty file is enough because the library is found but not loaded
      libraryPath = os.path.join(folderPath, "_gdcmswig" + importlib.machinery.EXTENSION_SUFFIXES[0])
      open(libraryPath, "w").close()
      spec = findersList[0].find_spec("_gdcm._gdcmswig", [folderPath])
      self.assertEqual(type(spec.loader).__name__, "GDCMLoaderWithItsOwnSymbols")
      self.assertEqual(spec.origin, libraryPath)

    if importlib.util.find_spec("gdcm") is not None:
      import gdcm
      # If it uses the libraries of Slicer it returns the version of the GDCM of ITK
      self.assertEqual(gdcm.Version.GetVersion(), importlib.metadata.version("python-gdcm"))
    self.delayDisplay("PythonGDCMUsesItsOwnSymbols test successful")

  def test_AIModelsDeviceComboBoxes(self):
    """CDash test of the device (hardware) selected for each AI model: the device comboboxes, the selected device
    saved on the plan and as the default of new plans, and the error when the selected GPU is not available.
    The settings it changes are restored at the end, so it can also be run with the user's settings (e.g. "Reload and Test").
    """
    self.section_EnterBRP()
    self.section_GetWidget()
    self.section_GetLogic()

    parameterNode = self.logicBRP.getParameterNode()
    deviceParameterNamesList = ["dentalSegmentatorDevice", "fennecSegDevice", "MOOSEDevice"]
    settings = qt.QSettings()
    settingValuesBeforeTest = {
      parameterName: (
        settings.contains(f"BoneReconstructionPlanner/{parameterName}"),
        rs(parameterName),
        parameterNode.GetParameter(parameterName)
      )
      for parameterName in deviceParameterNamesList
    }
    try:
      self.section_SelectDeviceOfEachAIModel()
    finally:
      for parameterName, (wasSaved, settingValue, parameterValue) in settingValuesBeforeTest.items():
        if wasSaved:
          ws(parameterName, settingValue)
        else:
          settings.remove(f"BoneReconstructionPlanner/{parameterName}")
        parameterNode.SetParameter(parameterName, parameterValue)
    self.section_RaiseErrorIfSelectedGPUIsNotAvailable()
    self.delayDisplay("AIModelsDeviceComboBoxes test successful")

  def section_SelectDeviceOfEachAIModel(self):
    parameterNode = self.logicBRP.getParameterNode()
    deviceComboBoxAndAIModelNameOfParameterDict = {
      "dentalSegmentatorDevice": (self.widgetBRP.ui.dentalSegmentatorDeviceComboBox, "DentalSegmentator"),
      "fennecSegDevice": (self.widgetBRP.ui.fennecSegDeviceComboBox, "FennecSeg"),
      "MOOSEDevice": (self.widgetBRP.ui.MOOSEDeviceComboBox, "MOOSE"),
    }
    for parameterName, (deviceComboBox, AIModelName) in deviceComboBoxAndAIModelNameOfParameterDict.items():
      devicesOfComboBoxList = [deviceComboBox.itemText(i) for i in range(deviceComboBox.count)]
      self.assertEqual(devicesOfComboBoxList, AI_MODEL_DEVICES_DICT[AIModelName])
      self.assertIn("cpu", devicesOfComboBoxList)

      # as the user picks the device: the combobox changes and then it emits textActivated
      deviceComboBox.currentText = "cpu"
      deviceComboBox.textActivated("cpu")
      self.assertEqual(parameterNode.GetParameter(parameterName), "cpu")
      self.assertEqual(rs(parameterName), "cpu")

      # a device set on the parameter node (e.g. by loading a plan) is shown
      parameterNode.SetParameter(parameterName, "auto")
      slicer.app.processEvents()
      self.assertEqual(deviceComboBox.currentText, "auto")

  def section_RaiseErrorIfSelectedGPUIsNotAvailable(self):
    try:
      import torch
    except Exception as e:
      # e.g. on CDash, where the AI segmentation tools are not installed
      logging.info(f"PyTorch could not be imported ({e}), the check of a selected GPU that is not available is skipped")
      return
    # as on a computer without a GPU usable by PyTorch
    isCUDAAvailableFunction = torch.cuda.is_available
    torch.cuda.is_available = lambda: False
    try:
      for aiSegmentationHelper in [DentalSegmentatorHelper(), FennecSegHelper(), MOOSEHelper()]:
        aiSegmentationHelper.setDevice("cuda")
        with self.assertRaisesRegex(RuntimeError, f'{aiSegmentationHelper.AI_TOOL_NAME} is set to run on "cuda" but PyTorch sees no such GPU'):
          aiSegmentationHelper.raiseErrorIfSelectedDeviceIsNotAvailable()
        # a plan saved before the device could be selected has no device, it runs as "auto"
        for device in ["auto", "cpu", ""]:
          aiSegmentationHelper.setDevice(device)
          aiSegmentationHelper.raiseErrorIfSelectedDeviceIsNotAvailable()
        self.assertEqual(aiSegmentationHelper.device, "auto")
    finally:
      torch.cuda.is_available = isCUDAAvailableFunction
    # nnUNet has no "auto" device
    dentalSegmentatorHelper = DentalSegmentatorHelper()
    dentalSegmentatorHelper.setDevice("cpu")
    self.assertEqual(dentalSegmentatorHelper.getDeviceForNNUNet(), "cpu")
    dentalSegmentatorHelper.setDevice("auto")
    self.assertIn(dentalSegmentatorHelper.getDeviceForNNUNet(), ["cuda", "mps", "cpu"])

  def test_AISegmentationPostProcessingOfHiddenSegmentation(self):
    """CDash test that the post-processing of the AI segmentations (the one of DentalSegmentator, and the one FennecSeg and MOOSE share)
    runs whole and without asking the user when the selected segmentation and its segments are hidden: its Segment Editor effects
    ask to show a hidden segment and skip their step on Cancel. The AI tools are not run, a synthetic CT and AI result are used.
    The setting it changes is restored at the end, so it can also be run with the user's settings (e.g. "Reload and Test").
    """
    self.section_EnterBRP()
    self.section_GetWidget()
    self.section_GetLogic()

    # the user can choose to not be asked again, then the effects would not ask during the test either
    settings = qt.QSettings()
    confirmEditHiddenSegmentSettingName = "Segmentations/ConfirmEditHiddenSegment"
    confirmEditHiddenSegmentSettingWasSaved = settings.contains(confirmEditHiddenSegmentSettingName)
    confirmEditHiddenSegmentSettingValue = settings.value(confirmEditHiddenSegmentSettingName)
    settings.remove(confirmEditHiddenSegmentSettingName)

    # the boxes are cancelled (as the user could do), so the test does not wait for an answer
    self.textsOfInvisibleSegmentMessageBoxesList = []
    invisibleSegmentMessageBoxesTimer = qt.QTimer()
    invisibleSegmentMessageBoxesTimer.setInterval(100)
    invisibleSegmentMessageBoxesTimer.timeout.connect(self.cancelInvisibleSegmentMessageBoxes)
    invisibleSegmentMessageBoxesTimer.start()
    try:
      self.section_PostProcessAISegmentationOfHiddenSegmentation(
        FennecSegHelper(),
        segmentNamesOfAIList=["fibula left", "fibula right", "tibia left"],
        segmentNamesShownAtTheEndList=["Left Fibula", "Right Fibula"]
      )
      self.section_PostProcessAISegmentationOfHiddenSegmentation(
        DentalSegmentatorHelper(),
        segmentNamesOfAIList=["Mandible", "Upper Skull", "Lower Teeth"],
        segmentNamesShownAtTheEndList=["Mandible", "Upper Skull"]
      )
    finally:
      invisibleSegmentMessageBoxesTimer.stop()
      if confirmEditHiddenSegmentSettingWasSaved:
        settings.setValue(confirmEditHiddenSegmentSettingName, confirmEditHiddenSegmentSettingValue)
    self.delayDisplay("AISegmentationPostProcessingOfHiddenSegmentation test successful")

  def cancelInvisibleSegmentMessageBoxes(self):
    """
    The box a Segment Editor effect shows before editing a hidden segment
    """
    for widget in slicer.app.topLevelWidgets():
      if widget.visible and widget.windowTitle == "Operate on invisible segment?":
        self.textsOfInvisibleSegmentMessageBoxesList.append(widget.text)
        widget.button(qt.QMessageBox.Cancel).click()

  def section_PostProcessAISegmentationOfHiddenSegmentation(self, aiSegmentationHelper, segmentNamesOfAIList, segmentNamesShownAtTheEndList):
    slicer.mrmlScene.Clear()
    # 60 mm of air with three bone cylinders along the z axis, the cylinders found by the AI are thinner,
    # so the post-processing grows them up to the bone
    numberOfVoxelsPerAxis = 60
    k, j, i = np.mgrid[0:numberOfVoxelsPerAxis, 0:numberOfVoxelsPerAxis, 0:numberOfVoxelsPerAxis]
    voxelsOfCTArray = np.full(k.shape, -1000, dtype=np.int16)
    labelsOfAIArray = np.zeros(k.shape, dtype=np.uint8)
    for labelValue, (centerI, centerJ) in enumerate([(18, 18), (42, 18), (30, 42)], start=1):
      squaredDistanceToCylinderAxisArray = (i - centerI)**2 + (j - centerJ)**2
      voxelsOfCTArray[(squaredDistanceToCylinderAxisArray <= 6**2) & (k > 5) & (k < 55)] = 1200
      labelsOfAIArray[(squaredDistanceToCylinderAxisArray <= 3**2) & (k > 8) & (k < 52)] = labelValue
    ctVolumeNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLScalarVolumeNode", "syntheticCT")
    slicer.util.updateVolumeFromArray(ctVolumeNode, voxelsOfCTArray)

    # the segmentation selected on BRP, hidden by the user
    selectedSegmentationNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentationNode", "selectedSegmentation")
    selectedSegmentationNode.CreateDefaultDisplayNodes()
    selectedSegmentationNode.SetReferenceImageGeometryParameterFromVolumeNode(ctVolumeNode)
    selectedSegmentationNode.GetSegmentation().AddEmptySegment("", "segment of the user")
    selectedSegmentationNode.GetDisplayNode().SetVisibility(False)

    def putSegmentsOfAIOnSelectedSegmentationAndHideThem():
      labelsOfAINode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLLabelMapVolumeNode", "labelsOfAI")
      slicer.util.updateVolumeFromArray(labelsOfAINode, labelsOfAIArray)
      selectedSegmentation = selectedSegmentationNode.GetSegmentation()
      selectedSegmentation.RemoveAllSegments()
      slicer.modules.segmentations.logic().ImportLabelmapToSegmentationNode(labelsOfAINode, selectedSegmentationNode)
      slicer.mrmlScene.RemoveNode(labelsOfAINode)
      for segmentIndex, segmentName in enumerate(segmentNamesOfAIList):
        selectedSegmentation.GetNthSegment(segmentIndex).SetName(segmentName)
      selectedSegmentationNode.GetDisplayNode().SetAllSegmentsVisibility(False)

    aiSegmentationHelper.setVolumeNode(ctVolumeNode)
    aiSegmentationHelper.setSegmentationNode(selectedSegmentationNode)
    aiSegmentationHelper.raiseErrorIfAIToolIsNotInstalled = lambda: None
    aiSegmentationHelper.raiseErrorIfSelectedDeviceIsNotAvailable = lambda: None
    aiSegmentationHelper.runSegmentationAI = putSegmentsOfAIOnSelectedSegmentationAndHideThem
    numberOfBoxesBefore = len(self.textsOfInvisibleSegmentMessageBoxesList)
    self.logicBRP.doFullAIWorkflowWithProgressDialog(aiSegmentationHelper)

    self.assertEqual(self.textsOfInvisibleSegmentMessageBoxesList[numberOfBoxesBefore:], [], aiSegmentationHelper.AI_TOOL_NAME)
    resultSegmentationNode = aiSegmentationHelper.getSegmentationNode()
    self.assertIs(resultSegmentationNode, selectedSegmentationNode)
    resultSegmentationDisplayNode = resultSegmentationNode.GetDisplayNode()
    self.assertTrue(resultSegmentationDisplayNode.GetVisibility(), aiSegmentationHelper.AI_TOOL_NAME)
    resultSegmentation = resultSegmentationNode.GetSegmentation()
    shownSegmentNamesList = [
      resultSegmentation.GetNthSegment(segmentIndex).GetName()
      for segmentIndex in range(resultSegmentation.GetNumberOfSegments())
      if resultSegmentationDisplayNode.GetSegmentVisibility(resultSegmentation.GetNthSegmentID(segmentIndex))
    ]
    self.assertEqual(shownSegmentNamesList, segmentNamesShownAtTheEndList)
    # every step ran: the first bone grew from the AI result up to the bone of the CT
    firstBoneSegmentID = resultSegmentation.GetSegmentIdBySegmentName(segmentNamesShownAtTheEndList[0])
    numberOfVoxelsOfFirstBone = np.count_nonzero(
      slicer.util.arrayFromSegmentBinaryLabelmap(resultSegmentationNode, firstBoneSegmentID, ctVolumeNode)
    )
    numberOfVoxelsOfFirstBoneOfAI = np.count_nonzero(labelsOfAIArray == 1)
    self.assertGreater(numberOfVoxelsOfFirstBone, 2*numberOfVoxelsOfFirstBoneOfAI, aiSegmentationHelper.AI_TOOL_NAME)

  def test_AISegmentationsErrors(self):
    """CDash test of what the user can do if something of the AI segmentations is missing or fails: install the AI tools this Slicer
    does not have, install them again if the installation of DentalSegmentator failed, and get the legs segmentation even if
    the head segmentation failed. The AI tools are not used.
    The setting it changes is restored at the end, so it can also be run with the user's settings (e.g. "Reload and Test").
    """
    self.section_EnterBRP()
    self.section_GetWidget()
    self.section_GetLogic()

    # older BRP versions saved on the settings and on the plan that the AI tools were installed
    parameterNode = self.logicBRP.getParameterNode()
    settings = qt.QSettings()
    AISegmentationsInstalledSettingName = "BoneReconstructionPlanner/AISegmentationsInstalled"
    AISegmentationsInstalledSettingWasSaved = settings.contains(AISegmentationsInstalledSettingName)
    AISegmentationsInstalledSettingValue = rs("AISegmentationsInstalled")
    try:
      ws("AISegmentationsInstalled", "True")
      parameterNode.SetParameter("AISegmentationsInstalled", "True")
      self.section_InstallAIToolsThisSlicerDoesNotHave()
    finally:
      if AISegmentationsInstalledSettingWasSaved:
        ws("AISegmentationsInstalled", AISegmentationsInstalledSettingValue)
      else:
        settings.remove(AISegmentationsInstalledSettingName)
      parameterNode.UnsetParameter("AISegmentationsInstalled")
    self.section_InstallAISegmentationsAgainIfDentalSegmentatorWasNotInstalled()
    self.section_RunLegsSegmentationEvenIfHeadSegmentationFails()
    self.delayDisplay("AISegmentationsErrors test successful")

  def section_InstallAIToolsThisSlicerDoesNotHave(self):
    import itertools
    from unittest import mock
    missingExtensionError = ModuleNotFoundError("No module named 'MOOSE'")
    for isMOOSEInstalled, isFennecSegInstalled, isDentalSegmentatorInstalled, areAllInstalled in [
      [True, True, True, True],
      [False, True, True, False],
      [True, False, True, False],
      [True, True, False, False],
      [missingExtensionError, True, True, False],
    ]:
      testCase = f"{isMOOSEInstalled}, {isFennecSegInstalled}, {isDentalSegmentatorInstalled}"
      with (
        mock.patch.object(MOOSEHelper, "isAIToolInstalled", side_effect=itertools.repeat(isMOOSEInstalled)),
        mock.patch.object(FennecSegHelper, "isAIToolInstalled", return_value=isFennecSegInstalled),
        mock.patch.object(DentalSegmentatorHelper, "isAIToolInstalled", return_value=isDentalSegmentatorInstalled),
      ):
        self.widgetBRP.updateGUIFromParameterNode()
      self.assertEqual(self.widgetBRP.ui.installAISegmentationsButton.enabled, not areAllInstalled, testCase)
      self.assertEqual(self.widgetBRP.ui.runAISegmentationsFrame.enabled, areAllInstalled, testCase)

  def section_InstallAISegmentationsAgainIfDentalSegmentatorWasNotInstalled(self):
    from unittest import mock

    # the installers used by DentalSegmentatorHelper, these fake ones install nothing
    nnUNetLibrary = mock.MagicMock()
    dentalSegmentatorLibrary = mock.MagicMock()

    # the error box is closed (as the user would do), so the test does not wait for it
    textsOfErrorBoxesList = []
    def closeErrorBoxes():
      for widget in slicer.app.topLevelWidgets():
        if widget.visible and widget.windowTitle == "Error installing AI dependencies":
          textsOfErrorBoxesList.append(widget.text)
          widget.button(qt.QMessageBox.Ok).click()
    errorBoxesTimer = qt.QTimer()
    errorBoxesTimer.setInterval(100)
    errorBoxesTimer.timeout.connect(closeErrorBoxes)
    errorBoxesTimer.start()
    try:
      # DentalSegmentator can be used only if nnU-Net and the AI model are there, e.g. there is no AI model without internet connection.
      # A newer AI model that was not downloaded is not an error if there is an older one
      for nnUNetInstallerSucceeds, AIModelInstallerSucceeds, isDentalSegmentatorInstalled, isInstallationExpectedToSucceed in [
        [False, True, False, False],
        [True, False, False, False],
        [True, False, True, True],
        [True, True, True, True],
      ]:
        testCase = f"{nnUNetInstallerSucceeds}, {AIModelInstallerSucceeds}, {isDentalSegmentatorInstalled}"
        nnUNetLibrary.InstallLogic.return_value.setupPythonRequirements.return_value = nnUNetInstallerSucceeds
        dentalSegmentatorLibrary.PythonDependencyChecker.return_value.downloadWeightsIfNeeded.return_value = AIModelInstallerSucceeds
        textsOfErrorBoxesList.clear()
        with (
          mock.patch.dict(sys.modules, {"SlicerNNUNetLib": nnUNetLibrary, "DentalSegmentatorLib": dentalSegmentatorLibrary}),
          mock.patch.object(MOOSEHelper, "installAIDependenciesIfNeeded"),
          mock.patch.object(FennecSegHelper, "installAIDependenciesIfNeeded"),
          mock.patch.object(MOOSEHelper, "isAIToolInstalled", return_value=True),
          mock.patch.object(FennecSegHelper, "isAIToolInstalled", return_value=True),
          mock.patch.object(DentalSegmentatorHelper, "isAIToolInstalled", return_value=isDentalSegmentatorInstalled),
        ):
          self.widgetBRP.onInstallAISegmentationsButton()
        self.assertEqual(self.widgetBRP.ui.installAISegmentationsButton.enabled, not isInstallationExpectedToSucceed, testCase)
        self.assertEqual(self.widgetBRP.ui.runAISegmentationsFrame.enabled, isInstallationExpectedToSucceed, testCase)
        self.assertEqual(len(textsOfErrorBoxesList), 0 if isInstallationExpectedToSucceed else 1, testCase)
    finally:
      errorBoxesTimer.stop()

  def section_RunLegsSegmentationEvenIfHeadSegmentationFails(self):
    from unittest import mock
    headError = RuntimeError("DentalSegmentator found no mandible")
    legsError = RuntimeError("FennecSeg found no fibula")
    for errorOfHeadSegmentation, errorOfLegsSegmentation, expectedErrorMessage in [
      [None, None, ""],
      [headError, None, f"Head segmentation failed.\n\n{headError}"],
      [None, legsError, f"Legs segmentation failed.\n\n{legsError}"],
      [headError, legsError, f"Head segmentation failed.\n\n{headError}\n\nLegs segmentation failed.\n\n{legsError}"],
    ]:
      errorMessage = ""
      with (
        mock.patch.object(self.logicBRP, "runHeadSegmentation", side_effect=errorOfHeadSegmentation) as runHeadSegmentation,
        mock.patch.object(self.logicBRP, "runLegsSegmentation", side_effect=errorOfLegsSegmentation) as runLegsSegmentation,
      ):
        try:
          self.widgetBRP.onRunHeadAndLegsSegmentationButton()
        except RuntimeError as e:
          errorMessage = str(e)
      runHeadSegmentation.assert_called_once()
      runLegsSegmentation.assert_called_once()
      self.assertEqual(errorMessage, expectedErrorMessage)

  def test_TelemetryReminderWeightedCounter(self):
    """CDash test of the reminder to allow anonymous usage statistics for BRP: the weighted counter of BRP functions,
    allowing the statistics on the Telemetry settings and the reminder message box (it is not shown).
    The settings it changes are restored at the end, so it can also be run with the user's settings (e.g. "Reload and Test").
    """
    settings = qt.QSettings()
    counterSettingName = "BoneReconstructionPlanner/" + brpTelemetryReminderLogic.FUNCTIONS_WEIGHTED_COUNTER_SETTING_NAME
    changedSettingNamesList = [
      counterSettingName,
      "enabledExtensions",
      "disabledExtensions",
      "defaultExtensions",
      "TelemetryDefaultPermission",
      "TelemetrySendPolicy",
      "TelemetryUserResponse",
    ]
    settingValuesBeforeTest = {
      settingName: (settings.contains(settingName), settings.value(settingName))
      for settingName in changedSettingNamesList
    }
    try:
      self.section_IncreaseFunctionsWeightedCounter()
      self.section_AllowAnonymousUsageStatisticsForBRP()
      self.section_CreateTelemetryReminderMessageBox()
    finally:
      for settingName, (wasSaved, settingValue) in settingValuesBeforeTest.items():
        if wasSaved:
          settings.setValue(settingName, settingValue)
        else:
          settings.remove(settingName)

  def section_IncreaseFunctionsWeightedCounter(self):
    counterSettingName = brpTelemetryReminderLogic.FUNCTIONS_WEIGHTED_COUNTER_SETTING_NAME
    eventsPeriod = brpTelemetryReminderLogic.EVENTS_PERIOD
    self.assertEqual(eventsPeriod, 80)

    # going past a multiple of the period
    ws(counterSettingName, eventsPeriod - 3)
    self.assertTrue(brpTelemetryReminderLogic.increaseFunctionsWeightedCounterWithWeightOfFunction("savePlanToFile"))
    self.assertEqual(brpTelemetryReminderLogic.getFunctionsWeightedCounter(), eventsPeriod + 4)
    self.assertEqual(rs(counterSettingName), str(eventsPeriod + 4))
    self.assertFalse(brpTelemetryReminderLogic.increaseFunctionsWeightedCounterWithWeightOfFunction("onGenerateFibulaPlanesTimerTimeout"))
    self.assertEqual(brpTelemetryReminderLogic.getFunctionsWeightedCounter(), eventsPeriod + 5)
    # functions without weight don't change it
    self.assertFalse(brpTelemetryReminderLogic.increaseFunctionsWeightedCounterWithWeightOfFunction("loadPlanFromFileClosingTheCurrentScene"))
    self.assertEqual(brpTelemetryReminderLogic.getFunctionsWeightedCounter(), eventsPeriod + 5)

    # landing exactly on a multiple of the period
    ws(counterSettingName, 2*eventsPeriod - 15)
    self.assertTrue(
      brpTelemetryReminderLogic.increaseFunctionsWeightedCounterWithWeightOfFunction("exportLatestSurgicalGuidesAndNeomandibleAsSTLFilesToFolder")
    )
    self.assertEqual(brpTelemetryReminderLogic.getFunctionsWeightedCounter(), 2*eventsPeriod)

    # an invalid counter starts again from 0
    ws(counterSettingName, "abc")
    self.assertEqual(brpTelemetryReminderLogic.getFunctionsWeightedCounter(), 0)
    self.assertFalse(brpTelemetryReminderLogic.increaseFunctionsWeightedCounterWithWeightOfFunction("create3DModelOfTheReconstruction"))
    self.assertEqual(brpTelemetryReminderLogic.getFunctionsWeightedCounter(), 10)

    # the telemetry decorator increases the counter (from 0, so the period is not reached and the reminder is not scheduled)
    class logicWithDecoratedSavePlanToFile:
      @saveExecutedMethodWithTelemetry
      def savePlanToFile(self):
        return "saved"
    ws(counterSettingName, 0)
    # no plan is saved, so the usage event of the decorator (a signal of slicer.app) must not reach the Telemetry extension
    wasBlockingSignals = slicer.app.blockSignals(True)
    try:
      returnedValue = logicWithDecoratedSavePlanToFile().savePlanToFile()
    finally:
      slicer.app.blockSignals(wasBlockingSignals)
    self.assertEqual(returnedValue, "saved")
    self.assertEqual(brpTelemetryReminderLogic.getFunctionsWeightedCounter(), 7)

    # tests can't answer dialogs, so in testing mode the reminder is never scheduled
    if slicer.app.testingEnabled():
      ws(counterSettingName, eventsPeriod - 1)
      brpTelemetryReminderLogic.updateFunctionsWeightedCounterAndRemindAboutTelemetryIfNeeded("savePlanToFile")
      self.assertEqual(brpTelemetryReminderLogic.getFunctionsWeightedCounter(), eventsPeriod + 6)
      self.assertFalse(brpTelemetryReminderLogic.isTelemetryReminderDialogScheduled)

  def section_AllowAnonymousUsageStatisticsForBRP(self):
    self.assertTrue(hasattr(slicer.modules, "telemetry"))
    getListFromSettingsValue = brpTelemetryReminderLogic.getListFromSettingsValue
    self.assertEqual(getListFromSettingsValue(None), [])
    self.assertEqual(getListFromSettingsValue(""), [])
    self.assertEqual(getListFromSettingsValue("Sandbox"), ["Sandbox"])
    self.assertEqual(getListFromSettingsValue(("Sandbox", "MarkupsToModel")), ["Sandbox", "MarkupsToModel"])

    settings = qt.QSettings()
    settings.setValue("TelemetryUserResponse", "yes")
    settings.setValue("enabledExtensions", ["SurfaceWrapSolidify"])
    settings.setValue("disabledExtensions", ["BoneReconstructionPlanner", "Sandbox"])
    settings.setValue("defaultExtensions", ["MarkupsToModel"])
    settings.setValue("TelemetrySendPolicy", "never")
    self.assertFalse(brpTelemetryReminderLogic.isAnonymousUsageStatisticsAllowedForBRP())

    brpTelemetryReminderLogic.allowAnonymousUsageStatisticsForBRP()
    self.assertTrue(brpTelemetryReminderLogic.isAnonymousUsageStatisticsAllowedForBRP())
    self.assertEqual(getListFromSettingsValue(settings.value("enabledExtensions")), ["SurfaceWrapSolidify", "BoneReconstructionPlanner"])
    self.assertEqual(getListFromSettingsValue(settings.value("disabledExtensions")), ["Sandbox"])
    self.assertEqual(getListFromSettingsValue(settings.value("defaultExtensions")), ["MarkupsToModel"])
    self.assertEqual(settings.value("TelemetrySendPolicy"), "ask")

    # logged but never sent counts as not allowed
    settings.setValue("TelemetrySendPolicy", "never")
    self.assertFalse(brpTelemetryReminderLogic.isAnonymousUsageStatisticsAllowedForBRP())
    settings.setValue("TelemetrySendPolicy", "always")
    self.assertTrue(brpTelemetryReminderLogic.isAnonymousUsageStatisticsAllowedForBRP())

    # with the default permission, read from the settings as a "true" or "false" string
    settings.setValue("enabledExtensions", [])
    settings.setValue("defaultExtensions", ["BoneReconstructionPlanner"])
    settings.setValue("TelemetryDefaultPermission", "false")
    self.assertFalse(brpTelemetryReminderLogic.isAnonymousUsageStatisticsAllowedForBRP())
    settings.setValue("TelemetryDefaultPermission", "true")
    self.assertTrue(brpTelemetryReminderLogic.isAnonymousUsageStatisticsAllowedForBRP())
    brpTelemetryReminderLogic.allowAnonymousUsageStatisticsForBRP()
    self.assertEqual(getListFromSettingsValue(settings.value("enabledExtensions")), ["BoneReconstructionPlanner"])
    self.assertEqual(getListFromSettingsValue(settings.value("defaultExtensions")), [])
    self.assertEqual(settings.value("TelemetrySendPolicy"), "always")

    # "No data collection" counts as not allowed, also with BRP enabled (older Telemetry versions would still log it)
    import Telemetry
    def isUsageEventLogged(extensionName):
      return str(Telemetry.TelemetryLogic.shouldLogUsageEvent(extensionName)).lower() == "true"
    settings.setValue("TelemetryUserResponse", "no")
    settings.setValue("TelemetryDefaultPermission", "false")
    settings.setValue("enabledExtensions", ["SurfaceWrapSolidify", "BoneReconstructionPlanner"])
    settings.setValue("disabledExtensions", ["Sandbox"])
    settings.setValue("defaultExtensions", ["MarkupsToModel"])
    self.assertFalse(brpTelemetryReminderLogic.isAnonymousUsageStatisticsAllowedForBRP())
    # allowing makes it "Disable by default" with only BRP enabled, the other enabled extensions don't start logging
    brpTelemetryReminderLogic.allowAnonymousUsageStatisticsForBRP()
    self.assertTrue(brpTelemetryReminderLogic.isAnonymousUsageStatisticsAllowedForBRP())
    self.assertEqual(settings.value("TelemetryUserResponse"), "yes")
    self.assertEqual(str(settings.value("TelemetryDefaultPermission")).lower(), "false")
    self.assertEqual(getListFromSettingsValue(settings.value("enabledExtensions")), ["BoneReconstructionPlanner"])
    self.assertEqual(getListFromSettingsValue(settings.value("disabledExtensions")), ["Sandbox", "SurfaceWrapSolidify"])
    self.assertEqual(getListFromSettingsValue(settings.value("defaultExtensions")), ["MarkupsToModel"])
    self.assertTrue(isUsageEventLogged("BoneReconstructionPlanner"))
    for otherExtensionName in ["SurfaceWrapSolidify", "Sandbox", "MarkupsToModel"]:
      self.assertFalse(isUsageEventLogged(otherExtensionName), otherExtensionName)

  def section_CreateTelemetryReminderMessageBox(self):
    messageBox, allowButton = brpTelemetryReminderLogic.createTelemetryReminderMessageBox()
    try:
      self.assertEqual(sorted(button.text for button in messageBox.buttons()), ["Allow", "Not now"])
      self.assertEqual(allowButton.text, "Allow")
      self.assertEqual(messageBox.defaultButton(), allowButton)
      self.assertIn("anonymous usage statistics", messageBox.text)
      # the user must know where to change it later
      self.assertIn("Telemetry module", messageBox.text)
    finally:
      messageBox.deleteLater()

  def test_GetOuterLoopAtPlaneOriginOfIntersection(self):
    """CDash test that checks the intersection loop the saw boxes are placed from: the outer loop of the bone section at the resection plane origin.
    The intersection of the bone with the plane can have inner loops (a hollow bone model) and loops of other parts of the bone
    the plane also goes through (e.g. the other side of the mandible arch), also both at the same time.
    Tubes are used instead of a mandible: the plane y = 0 cuts each of their cylinders in a circle.
    """
    cylinderResolution = 64
    tubeACenter = np.array([0.0, 0.0, 0.0])
    tubeAOuterRadius = 10.0
    tubeAInnerRadius = 6.0
    # tube B is bigger than tube A so the biggest loop or the furthest loop is not the expected one
    tubeBCenter = np.array([40.0, 0.0, 0.0])
    tubeBOuterRadius = 15.0
    tubeBInnerRadius = 9.0

    hollowTubeAModel = self.createTubesModelFromCylinders(
      "hollowTubeA",
      [(tubeACenter, tubeAOuterRadius), (tubeACenter, tubeAInnerRadius)],
      cylinderResolution
    )
    solidTubesModel = self.createTubesModelFromCylinders(
      "solidTubes",
      [(tubeACenter, tubeAOuterRadius), (tubeBCenter, tubeBOuterRadius)],
      cylinderResolution
    )
    hollowTubesModel = self.createTubesModelFromCylinders(
      "hollowTubes",
      [
        (tubeACenter, tubeAOuterRadius),
        (tubeACenter, tubeAInnerRadius),
        (tubeBCenter, tubeBOuterRadius),
        (tubeBCenter, tubeBInnerRadius),
      ],
      cylinderResolution
    )

    # model, plane origin, center and radius of the expected loop
    casesList = [
      # inner and outer loops of the bone section: origin in the hole, in the wall and outside
      (hollowTubeAModel, [3.0, 0.0, 0.0], tubeACenter, tubeAOuterRadius),
      (hollowTubeAModel, [8.0, 0.0, 0.0], tubeACenter, tubeAOuterRadius),
      (hollowTubeAModel, [-12.0, 0.0, 0.0], tubeACenter, tubeAOuterRadius),
      # the plane also cuts another part of the bone: origin inside, outside and between both bone sections
      (solidTubesModel, [0.0, 0.0, 5.0], tubeACenter, tubeAOuterRadius),
      (solidTubesModel, [-12.0, 0.0, 0.0], tubeACenter, tubeAOuterRadius),
      (solidTubesModel, [12.0, 0.0, 0.0], tubeACenter, tubeAOuterRadius),
      (solidTubesModel, [23.0, 0.0, 0.0], tubeBCenter, tubeBOuterRadius),
      # both at the same time
      (hollowTubesModel, [3.0, 0.0, 0.0], tubeACenter, tubeAOuterRadius),
      (hollowTubesModel, [0.0, 0.0, -8.0], tubeACenter, tubeAOuterRadius),
      (hollowTubesModel, [-12.0, 0.0, 0.0], tubeACenter, tubeAOuterRadius),
      (hollowTubesModel, [12.0, 0.0, 0.0], tubeACenter, tubeAOuterRadius),
      (hollowTubesModel, [43.0, 0.0, 0.0], tubeBCenter, tubeBOuterRadius),
      (hollowTubesModel, [50.0, 0.0, 0.0], tubeBCenter, tubeBOuterRadius),
    ]
    for model, planeOrigin, expectedLoopCenter, expectedLoopRadius in casesList:
      plane = self.createPlaneOverYZeroWithOrigin(planeOrigin)
      intersectionModel = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
      getOuterLoopAtPlaneOriginOfIntersectionBetweenModelAnd1Plane(model, plane, intersectionModel)
      self.assertLoopIsCircleOfCylinder(
        intersectionModel,
        expectedLoopCenter,
        expectedLoopRadius,
        cylinderResolution,
        msg=f"{model.GetName()} with plane origin {planeOrigin}"
      )

    # a plane that does not cut the bone gives an empty intersection
    plane = self.createPlaneOverYZeroWithOrigin([0.0, 1000.0, 0.0])
    intersectionModel = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
    getOuterLoopAtPlaneOriginOfIntersectionBetweenModelAnd1Plane(hollowTubesModel, plane, intersectionModel)
    self.assertEqual(intersectionModel.GetPolyData().GetNumberOfPoints(), 0)

  def createTubesModelFromCylinders(self, name, centerAndRadiusOfCylindersList, cylinderResolution):
    """Closed cylinders along Y from y = -10 to y = 10, two cylinders with the same center make a hollow tube"""
    appendFilter = vtk.vtkAppendPolyData()
    for center, radius in centerAndRadiusOfCylindersList:
      cylinderSource = vtk.vtkCylinderSource()
      cylinderSource.SetCenter(center.tolist())
      cylinderSource.SetRadius(radius)
      cylinderSource.SetHeight(20.0)
      cylinderSource.SetResolution(cylinderResolution)
      cylinderSource.CappingOn()
      appendFilter.AddInputConnection(cylinderSource.GetOutputPort())
    appendFilter.Update()
    tubesModel = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", name)
    tubesModel.CreateDefaultDisplayNodes()
    tubesModel.SetAndObservePolyData(appendFilter.GetOutput())
    return tubesModel

  def createPlaneOverYZeroWithOrigin(self, origin):
    """Plane of type PlaneType3Points with normal along Y, its first control point is its origin"""
    plane = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsPlaneNode")
    plane.SetPlaneType(slicer.vtkMRMLMarkupsPlaneNode.PlaneType3Points)
    origin = np.array(origin, dtype=float)
    for point in [origin, origin + [1.0, 0.0, 0.0], origin + [0.0, 0.0, 1.0]]:
      plane.AddControlPoint(point.tolist())
    return plane

  def assertLoopIsCircleOfCylinder(self, loopModel, center, radius, cylinderResolution, msg):
    """The loop is one closed loop with only the points of the circle of the cylinder:
    a plane perpendicular to a cylinder cuts its vertical edges, so every point is at the radius
    """
    loopPolyData = loopModel.GetPolyData()
    self.assertEqual(
      loopPolyData.GetNumberOfPoints(),
      cylinderResolution,
      msg=f"{msg}: number of points"
    )
    loopPoints = slicer.util.arrayFromModelPoints(loopModel)
    distancesToCenter = np.linalg.norm(loopPoints - center, axis=1)
    self.assertTrue(
      np.allclose(distancesToCenter, radius, atol=1e-4),
      msg=f"{msg}: distances to {center.tolist()} from {distancesToCenter.min():.6f} to {distancesToCenter.max():.6f}, expected {radius}"
    )
    # every point is the end of 2 of the line segments the cutter makes
    from vtk.util.numpy_support import vtk_to_numpy
    lineConnectivity = vtk_to_numpy(loopPolyData.GetLines().GetConnectivityArray())
    self.assertEqual(loopPolyData.GetNumberOfLines(), cylinderResolution, msg=f"{msg}: number of lines")
    self.assertEqual(
      np.bincount(lineConnectivity, minlength=cylinderResolution).tolist(),
      [2]*cylinderResolution,
      msg=f"{msg}: segments of each point"
    )

  def test_ExportLatestSurgicalGuidesAndNeomandibleAsSTLFiles(self):
    """CDash test that checks the export of the planning outputs as STL files: the latest created fibula surgical guide,
    mandible surgical guide and neomandible are exported, named after them, and the ones not created yet are skipped.
    The export button is enabled only if there is something to export. Spheres stand in for the planning outputs.
    """
    self.section_EnterBRP()
    self.section_GetWidget()
    self.section_GetLogic()

    import shutil
    exportFolderPath = os.path.join(slicer.app.temporaryPath, "BoneReconstructionPlannerExportSTLFilesTest")
    if os.path.exists(exportFolderPath):
      shutil.rmtree(exportFolderPath)
    os.makedirs(exportFolderPath)

    parameterNode = self.logicBRP.getParameterNode()
    exportButton = self.widgetBRP.ui.exportSurgicalGuidesAndNeomandibleAsSTLFilesButton

    # nothing was created yet
    slicer.app.processEvents()
    self.assertFalse(exportButton.enabled)
    self.assertEqual(
      self.logicBRP.exportLatestSurgicalGuidesAndNeomandibleAsSTLFilesToFolder(exportFolderPath),
      []
    )
    self.assertEqual(os.listdir(exportFolderPath), [])

    # the fibula surgical guide was created twice and the mandible surgical guide once, the neomandible was not created
    firstFibulaSurgicalGuide = self.createSphereModel("FibulaSurgicalGuidePrototype", [0.0, 0.0, 0.0], 10.0)
    parameterNode.SetNodeReferenceID("fibulaSurgicalGuidePrototypeModel", firstFibulaSurgicalGuide.GetID())
    latestFibulaSurgicalGuide = self.createSphereModel("FibulaSurgicalGuidePrototype_1", [30.0, 0.0, 0.0], 12.0)
    parameterNode.SetNodeReferenceID("fibulaSurgicalGuidePrototypeModel", latestFibulaSurgicalGuide.GetID())
    mandibleSurgicalGuide = self.createSphereModel("MandibleSurgicalGuidePrototype", [0.0, 40.0, 0.0], 8.0)
    parameterNode.SetNodeReferenceID("mandibleSurgicalGuidePrototypeModel", mandibleSurgicalGuide.GetID())
    slicer.app.processEvents()

    self.assertTrue(exportButton.enabled)
    self.assertIn("(not created yet: neomandible)", exportButton.toolTip)

    exportedSTLFilePathsList = self.logicBRP.exportLatestSurgicalGuidesAndNeomandibleAsSTLFilesToFolder(exportFolderPath)
    self.assertEqual(
      exportedSTLFilePathsList,
      [
        os.path.join(exportFolderPath, "FibulaSurgicalGuidePrototype_1.stl"),
        os.path.join(exportFolderPath, "MandibleSurgicalGuidePrototype.stl"),
      ]
    )
    self.assertEqual(
      sorted(os.listdir(exportFolderPath)),
      ["FibulaSurgicalGuidePrototype_1.stl", "MandibleSurgicalGuidePrototype.stl"]
    )
    for model, stlFilePath in zip([latestFibulaSurgicalGuide, mandibleSurgicalGuide], exportedSTLFilePathsList):
      exportedModel = slicer.util.loadModel(stlFilePath)
      self.assertModelsAreGeometricallyEqual(model, exportedModel)
      slicer.mrmlScene.RemoveNode(exportedModel)

    # characters that are not valid on file names are left out, so the file is written inside the folder
    shutil.rmtree(exportFolderPath)
    os.makedirs(exportFolderPath)
    latestFibulaSurgicalGuide.SetName("Fibula/Surgical:Guide")
    exportedSTLFilePathsList = self.logicBRP.exportLatestSurgicalGuidesAndNeomandibleAsSTLFilesToFolder(exportFolderPath)
    fibulaSurgicalGuideSTLFilePath = exportedSTLFilePathsList[0]
    self.assertEqual(os.path.dirname(fibulaSurgicalGuideSTLFilePath), exportFolderPath)
    self.assertNotIn("/", os.path.basename(fibulaSurgicalGuideSTLFilePath))
    self.assertNotIn(":", os.path.basename(fibulaSurgicalGuideSTLFilePath))
    self.assertTrue(os.path.exists(fibulaSurgicalGuideSTLFilePath))
    self.assertEqual(len(os.listdir(exportFolderPath)), 2)

    # deleting the mandible surgical guide leaves only the fibula surgical guide to export
    slicer.mrmlScene.RemoveNode(mandibleSurgicalGuide)
    slicer.app.processEvents()
    self.assertTrue(exportButton.enabled)
    self.assertIn("(not created yet: mandible surgical guide, neomandible)", exportButton.toolTip)

    # deleting the fibula surgical guide leaves nothing to export
    slicer.mrmlScene.RemoveNode(latestFibulaSurgicalGuide)
    slicer.app.processEvents()
    self.assertFalse(exportButton.enabled)

    shutil.rmtree(exportFolderPath)

  def test_SavePlanAndLoadItBack(self):
    """CDash test that checks the "Save plan" and "Load plan" buttons logic: the next version of the plan file is
    suggested without overwriting existing files, the whole plan is saved as a .mrb file and loading it closes the
    current scene, restores the plan and attaches BRP to the loaded plan objects as if the module was opened.
    A sphere stands in for a planning output.
    """
    self.section_EnterBRP()
    self.section_GetWidget()
    self.section_GetLogic()

    import shutil
    planFolderPath = os.path.join(slicer.app.temporaryPath, "BoneReconstructionPlannerSaveLoadPlanTest")
    if os.path.exists(planFolderPath):
      shutil.rmtree(planFolderPath)
    os.makedirs(planFolderPath)

    # next version of the plan file
    self.delayDisplay('Checking the suggested next version of the plan file')
    def pathInPlanFolder(fileName):
      return os.path.join(planFolderPath, fileName)
    nextVersionsDict = {
      "case_v03.mrb": "case_v04.mrb",
      "case_v09.mrb": "case_v10.mrb",
      "case_v1.mrb": "case_v2.mrb",
      "case-V7.mrb": "case-V8.mrb",
      "case v12.mrb": "case v13.mrb",
      "case.mrb": "case_v02.mrb",
      "plan2.mrb": "plan2_v02.mrb",
      "2026-12-16-Scene.mrml": "2026-12-16-Scene_v02.mrb",
    }
    for fileName, nextVersionFileName in nextVersionsDict.items():
      self.assertEqual(
        self.logicBRP.getNextVersionOfPlanFilePath(pathInPlanFolder(fileName)),
        pathInPlanFolder(nextVersionFileName),
        fileName
      )
    # existing files are never suggested
    open(pathInPlanFolder("case_v04.mrb"), "w").close()
    self.assertEqual(
      self.logicBRP.getNextVersionOfPlanFilePath(pathInPlanFolder("case_v03.mrb")),
      pathInPlanFolder("case_v05.mrb")
    )
    os.remove(pathInPlanFolder("case_v04.mrb"))

    # with only the pristine plan created when the module is opened there is nothing to save before closing the scene
    slicer.app.processEvents()
    self.assertEqual(self.logicBRP.getModifiedNodesThatWouldBeLostByClosingTheScene(), [])

    # plan to save
    parameterNode = self.logicBRP.getParameterNode()
    savedParameterValuesDict = {
      "sawBoxSlotWidth_mm": "1.7",
      "securityMarginOfFibulaPieces_mm": "2.5",
    }
    # set through the parameter node, setting the widgets would start updating the miter boxes and guide bases
    wasModified = parameterNode.StartModify()
    for parameterName, parameterValue in savedParameterValuesDict.items():
      parameterNode.SetParameter(parameterName, parameterValue)
    parameterNode.EndModify(wasModified)
    mandibularCurvePointsList = [[0.0, 0.0, 0.0], [20.0, 10.0, 0.0], [40.0, 0.0, 0.0]]
    mandibularCurve = self.logicBRP.getMandibularCurve()
    for point in mandibularCurvePointsList:
      mandibularCurve.AddControlPoint(point)
    # only one point, the second one would center the fibula line on the fibula model
    fibulaLinePoint = [5.0, 6.0, 7.0]
    self.logicBRP.getFibulaLine().AddControlPoint(fibulaLinePoint)
    fibulaSurgicalGuide = self.createSphereModel("FibulaSurgicalGuidePrototype", [0.0, 0.0, 0.0], 10.0)
    parameterNode.SetNodeReferenceID("fibulaSurgicalGuidePrototypeModel", fibulaSurgicalGuide.GetID())
    savedFibulaSurgicalGuidePolyData = vtk.vtkPolyData()
    savedFibulaSurgicalGuidePolyData.DeepCopy(fibulaSurgicalGuide.GetPolyData())
    slicer.app.processEvents()
    self.assertAlmostEqual(self.widgetBRP.ui.sawBoxSlotWidthSpinBox.value, 1.7)
    modifiedNodesList = self.logicBRP.getModifiedNodesThatWouldBeLostByClosingTheScene()
    self.assertIn(fibulaSurgicalGuide, modifiedNodesList)

    # save the plan
    self.delayDisplay('Saving the plan')
    planFilePath = pathInPlanFolder("BRPSaveLoadTest_v01.mrb")
    self.widgetBRP.savePlanToFile(planFilePath)
    self.assertTrue(os.path.exists(planFilePath))
    self.assertEqual(self.widgetBRP.planFilePathOfLastSaveOrLoad, planFilePath)
    self.assertEqual(self.widgetBRP.getSuggestedPlanFilePathForSaving(), pathInPlanFolder("BRPSaveLoadTest_v02.mrb"))

    # change the plan after saving it
    wasModified = parameterNode.StartModify()
    parameterNode.SetParameter("sawBoxSlotWidth_mm", "3.3")
    parameterNode.SetParameter("securityMarginOfFibulaPieces_mm", "4.4")
    parameterNode.EndModify(wasModified)
    mandibularCurve.RemoveAllControlPoints()
    slicer.mrmlScene.RemoveNode(fibulaSurgicalGuide)
    slicer.app.processEvents()
    self.assertAlmostEqual(self.widgetBRP.ui.sawBoxSlotWidthSpinBox.value, 3.3)

    # load the saved plan
    self.delayDisplay('Loading the saved plan')
    self.widgetBRP.loadPlanFromFile(planFilePath)
    slicer.app.processEvents()
    self.assertEqual(self.widgetBRP.planFilePathOfLastSaveOrLoad, planFilePath)
    # an error while updating the GUI would leave it frozen
    self.assertFalse(self.widgetBRP._updatingGUIFromParameterNode)
    self.assertFalse(self.widgetBRP.sceneImportInProgress)

    # the loaded plan replaced the current one, so there is only one plan
    parameterNode = self.logicBRP.getParameterNode()
    parameterNodesOfBRPList = [
      scriptedModuleNode for scriptedModuleNode in slicer.util.getNodesByClass("vtkMRMLScriptedModuleNode")
      if scriptedModuleNode.GetAttribute("ModuleName") == parameterNode.GetAttribute("ModuleName")
    ]
    self.assertEqual(parameterNodesOfBRPList, [parameterNode])
    shNode = slicer.mrmlScene.GetSubjectHierarchyNode()
    allItemIDs = vtk.vtkIdList()
    shNode.GetItemChildren(shNode.GetSceneItemID(), allItemIDs, True)
    planFolderItemIDsList = [
      allItemIDs.GetId(i) for i in range(allItemIDs.GetNumberOfIds())
      if shNode.GetItemName(allItemIDs.GetId(i)) == "BoneReconstructionPlanner"
    ]
    self.assertEqual(len(planFolderItemIDsList), 1)
    self.assertEqual(len(slicer.util.getNodes("mandibularCurve*")), 1)
    self.assertEqual(len(slicer.util.getNodes("fibulaLine*")), 1)

    # the loaded plan is the saved one
    for parameterName, parameterValue in savedParameterValuesDict.items():
      self.assertEqual(parameterNode.GetParameter(parameterName), parameterValue, parameterName)
    loadedMandibularCurve = self.logicBRP.getMandibularCurve()
    self.assertEqual(loadedMandibularCurve.GetNumberOfControlPoints(), len(mandibularCurvePointsList))
    for pointIndex, point in enumerate(mandibularCurvePointsList):
      np.testing.assert_allclose(loadedMandibularCurve.GetNthControlPointPosition(pointIndex), point, atol=1e-6)
    loadedFibulaLine = self.logicBRP.getFibulaLine()
    self.assertEqual(loadedFibulaLine.GetNumberOfControlPoints(), 1)
    np.testing.assert_allclose(loadedFibulaLine.GetNthControlPointPosition(0), fibulaLinePoint, atol=1e-6)
    loadedFibulaSurgicalGuide = parameterNode.GetNodeReference("fibulaSurgicalGuidePrototypeModel")
    self.assertIsNotNone(loadedFibulaSurgicalGuide)
    savedFibulaSurgicalGuide = slicer.modules.models.logic().AddModel(savedFibulaSurgicalGuidePolyData)
    self.assertModelsAreGeometricallyEqual(loadedFibulaSurgicalGuide, savedFibulaSurgicalGuide)
    slicer.mrmlScene.RemoveNode(savedFibulaSurgicalGuide)

    # BRP is attached to the loaded plan objects as if the module was opened with the plan loaded
    self.assertNotEqual(self.logicBRP.fibulaLineControlPointDefinedObserver, 0)
    self.assertTrue(loadedFibulaLine.HasObserver(slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent))
    self.assertNotEqual(self.logicBRP.mandibleBridgeCurveControlPointDefinedObserver, 0)
    self.assertTrue(
      self.logicBRP.getMandibleBridgeCurve().HasObserver(slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent)
    )
    # the GUI shows the loaded plan and keeps following the parameter node
    self.assertAlmostEqual(self.widgetBRP.ui.sawBoxSlotWidthSpinBox.value, 1.7)
    parameterNode.SetParameter("sawBoxSlotWidth_mm", "1.9")
    slicer.app.processEvents()
    self.assertAlmostEqual(self.widgetBRP.ui.sawBoxSlotWidthSpinBox.value, 1.9)

    # a plan that can't be loaded raises an error and BRP stays attached to the plan objects
    self.delayDisplay('Loading a missing plan file')
    with self.assertRaises(RuntimeError):
      self.widgetBRP.loadPlanFromFile(pathInPlanFolder("missingPlan.mrb"))
    slicer.app.processEvents()
    self.assertNotEqual(self.logicBRP.fibulaLineControlPointDefinedObserver, 0)
    self.assertTrue(
      self.logicBRP.getFibulaLine().HasObserver(slicer.vtkMRMLMarkupsNode.PointPositionDefinedEvent)
    )
    parameterNode = self.logicBRP.getParameterNode()
    parameterNode.SetParameter("sawBoxSlotWidth_mm", "2.1")
    slicer.app.processEvents()
    self.assertAlmostEqual(self.widgetBRP.ui.sawBoxSlotWidthSpinBox.value, 2.1)

    shutil.rmtree(planFolderPath)
    self.delayDisplay('Saved plan loaded back')

  def createSphereModel(self, name, center, radius):
    """Closed sphere model with a display node, it stands in for a planning output"""
    sphereSource = vtk.vtkSphereSource()
    sphereSource.SetCenter(center)
    sphereSource.SetRadius(radius)
    sphereSource.SetThetaResolution(32)
    sphereSource.SetPhiResolution(32)
    sphereSource.Update()
    sphereModel = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", name)
    sphereModel.CreateDefaultDisplayNodes()
    sphereModel.SetAndObservePolyData(sphereSource.GetOutput())
    return sphereModel

  def test_FullWorkflow(self):
    """CDash test that checks full workflow from data loading, going through virtual surgical plan till getting neomandible and surgical guides 3D models.
    The sections follow the README instructions and the plan they create is compared with the TestPlanBRP sample data.
    """
    self.section_EnterBRP()
    self.section_GetWidget()
    self.section_GetLogic()
    self.section_LoadSampleData()
    self.section_SelectSampleSegmentations()
    self.section_MakeModels()
    self.section_VerifyFibulaLine()
    self.section_SetMandibularCurve()
    self.section_SetVirtualSurgicalPlanParameters()
    self.section_AddMandiblePlanes()
    self.section_CancelAddingMandiblePlanesAndVerifyNoEmptyPlaneIsLeft()
    self.section_MoveMandiblePlanesAndUpdateVirtualSurgicalPlan()
    self.section_LastVirtualSurgicalPlanUpdate()
    self.section_CenterFibulaLineWithAndWithoutFibulaNormalizationAndVerifyTheyMatch()
    self.section_UpdateVirtualSurgicalPlanWithFibulaNormalizationAndVerifyItDoesNotChange()
    self.section_LockVirtualSurgicalPlan()
    self.section_CreateMiterBoxes()
    self.section_RebuildMiterBoxesWithFibulaNormalizationAndVerifyTheyDoNotMove()
    self.section_TurnOnFibulaNormalizationToMakeTheFibulaSurgicalGuideWithIt()
    self.section_SelectFibulaGuideBasesAndVerifyOnlyTheSelectedOneHasTheFibulaNormalization()
    self.section_GenerateFibulaGuideBaseWithAModelChosenByTheUserAndVerifyItIsKept()
    self.section_GenerateFibulaGuideBase()
    self.section_AddFibulaScrewHoles()
    self.section_CreateFibulaSurgicalGuide()
    self.section_TurnOffFibulaNormalizationAfterMakingTheFibulaSurgicalGuide()
    self.section_CreateSawBoxes()
    self.section_MoveSawBoxesOverTheirPlanes()
    self.section_CreateMandibleGuideBasesFromCurves()
    self.section_AddMandibleBridge()
    self.section_AddMandibleScrewHoles()
    self.section_CreateMandibleSurgicalGuide()
    self.section_CreateNeomandible()
    self.section_SetVisualizationOptionsAndFibulaNormalization()
    self.section_PlayVirtualSurgicalPlanAnimation()
    self.section_ExportPlanningOutputs()
    self.section_SavePlanAndLoadItBack()
    self.section_VerifyPlanMatchesTestPlanBRP()

  def section_EnterBRP(self):
    self.assertIsNotNone(slicer.modules.bonereconstructionplanner)
    slicer.util.selectModule('Data')
    slicer.util.selectModule('BoneReconstructionPlanner')
    self.assertEqual(slicer.util.selectedModule(),'BoneReconstructionPlanner')
  
  def section_GetWidget(self):
    self.widgetBRP = slicer.modules.bonereconstructionplanner.widgetRepresentation().self()
      
  def section_GetLogic(self):
    self.logicBRP = self.widgetBRP.logic  
      
  def test_LoadFinishedPlanSampleData(self):
    """CDash test that checks full plan is correctly detected by current BoneReconstructionPlanner.
    """

    # this test should be updated with a new TestPlanBRP sample data.
    self.section_EnterBRP()
    self.section_GetWidget()
    self.section_GetLogic()

    self.delayDisplay("Started loading TestPlanBRP scene")
    import SampleData
    SampleData.downloadSample('TestPlanBRP')
    self.delayDisplay('Loaded TestPlanBRP scene')


    self.delayDisplay('Checking correct import')

    expecterNumberOfNodesByClass = {
      'vtkMRMLScalarVolumeNode': 2,
      'vtkMRMLSegmentationNode': 2,
      'vtkMRMLModelNode': 81,
      'vtkMRMLMarkupsCurveNode': 4,
      'vtkMRMLMarkupsClosedCurveNode': 2,
      'vtkMRMLMarkupsPlaneNode': 12,
      'vtkMRMLMarkupsLineNode': 12,
      'vtkMRMLDynamicModelerNode': 13,
      'vtkMRMLMarkupsFiducialNode': 2,
      'vtkMRMLLinearTransformNode': 15,
    }

    for nodeClass, expectedNumberOfNodesInScene in expecterNumberOfNodesByClass.items():
      self.assertEqual(
        slicer.mrmlScene.GetNumberOfNodesByClass(nodeClass),
        expectedNumberOfNodesInScene
      )

    # other modules (e.g. DataProbe) add their own parameter nodes, their number depends on the installed extensions
    scriptedModuleNodes = slicer.util.getNodesByClass('vtkMRMLScriptedModuleNode')
    self.assertIn(self.logicBRP.getParameterNode(), scriptedModuleNodes)

    # weak test to ensure integrity of the folder hierarchy, 
    #   just check if the number of leaf/one-level-below-BRPFolder items is okay
    shNode = slicer.mrmlScene.GetSubjectHierarchyNode()
    sceneItemId = shNode.GetSceneItemID()
    leafIdList = vtk.vtkIdList()
    shNode.GetItemChildren(sceneItemId,leafIdList,True)

    expectedSceneChildrenNumber = 176
    self.assertEqual(
      leafIdList.GetNumberOfIds(),
      expectedSceneChildrenNumber
    )

    BRPFolder = shNode.GetItemByName("BoneReconstructionPlanner")
    oneLevelBelowBRPIdList = vtk.vtkIdList()
    shNode.GetItemChildren(BRPFolder,oneLevelBelowBRPIdList,False)

    expectedBRPChildrenNumber = 22
    self.assertEqual(
      oneLevelBelowBRPIdList.GetNumberOfIds(),
      expectedBRPChildrenNumber
    )

    self.delayDisplay('Test data imported correctly')

    # TestPlanBRP was saved before the mandible guide bases domain could be chosen, its guide bases were extruded
    self.assertEqual(self.logicBRP.getParameterNode().GetParameter("mandibleGuideBasesDomain"), "Triangles")
    self.assertEqual(self.widgetBRP.ui.mandibleGuideBasesDomainComboBox.currentText, "Triangles")

    self.section_VerifyLoadedPlanParametersAreKeptWithEmptySettings()
    self.section_VerifyLoadedPlanHidesLockedAndFrozenObjects()

  def section_VerifyLoadedPlanHidesLockedAndFrozenObjects(self):
    """
    TestPlanBRP was saved with the plan locked, the fibula surgical guide and the neomandible shown, and the
    mandible surgical guide elements shown instead of the guide. So the mandibular curve, the fibula line,
    the fibula segments lengths, the fibula guide elements and the neomandible components are hidden and
    can't be modified, while the mandible guide elements are shown and can be modified.
    """
    self.delayDisplay('Checking loaded plan hides the objects of the locked plan and the components of the shown models')

    self.assertParameterNodeHasParameterValues({
      "lockVSP": "True",
      "fibulaSurgicalGuideElementsVisible": "False",
      "fibulaSurgicalGuideVisible": "True",
      "mandibleSurgicalGuideElementsVisible": "True",
      "mandibleSurgicalGuideVisible": "False",
      "neomandibleVisible": "True",
      "showInterCondylarBeamBox": "False",
    })
    self.assertPlanningObjectsVisibilityAndLockedStateWithPlanLocked(True)
    self.assertFibulaSurgicalGuideElementsVisibilityAndLockedStateWithGuideVisible(True)
    self.assertMandibleSurgicalGuideElementsVisibilityAndLockedStateWithGuideVisible(False)
    self.assertNeomandibleComponentsVisibilityAndLockedStateWithNeomandibleVisible(True)

    self.delayDisplay('Loaded plan hides the objects of the locked plan and the components of the shown models')

  def section_VerifyLoadedPlanParametersAreKeptWithEmptySettings(self):
    """
    On a fresh install the settings have no BoneReconstructionPlanner values. Opening BRP after a plan
    was loaded must fill the empty settings with the defaults, not replace the plan's parameters with them.
    """
    self.delayDisplay('Checking loaded plan parameters are kept when opening BRP with empty settings')
    parameterNode = self.logicBRP.getParameterNode()
    defaultParametersDict = readDefaultParameters()
    parameterValuesOfLoadedPlan = {
      parameterName: parameterNode.GetParameter(parameterName)
      for parameterName in defaultParametersDict.keys()
      if parameterNode.HasParameter(parameterName)
    }
    parameterNamesMissingOnLoadedPlan = [
      parameterName for parameterName in defaultParametersDict.keys()
      if parameterName not in parameterValuesOfLoadedPlan
    ]
    parameterNamesWithNonDefaultValueOnLoadedPlan = [
      parameterName for parameterName, parameterValue in parameterValuesOfLoadedPlan.items()
      if parameterValue != str(defaultParametersDict[parameterName])
    ]
    # otherwise the check would pass even if the defaults replaced the plan's parameters
    self.assertGreater(len(parameterNamesWithNonDefaultValueOnLoadedPlan), 0)

    # empty the settings, the ones of the user (e.g. when run from the Python console) are restored at the end
    settings = slicer.app.settings()
    settings.beginGroup("BoneReconstructionPlanner")
    settingsValuesBeforeCheck = {settingName: settings.value(settingName) for settingName in settings.allKeys()}
    settings.remove("")
    settings.endGroup()
    try:
      for parameterName in defaultParametersDict.keys():
        self.assertIsNone(rs(parameterName), parameterName)

      # open BRP with the plan loaded, as on a fresh install
      slicer.util.selectModule('Data')
      slicer.util.selectModule('BoneReconstructionPlanner')
      slicer.app.processEvents()

      for parameterName, parameterValue in parameterValuesOfLoadedPlan.items():
        self.assertEqual(parameterNode.GetParameter(parameterName), parameterValue, parameterName)
      # parameters added to BRP after the plan was saved get the default value
      for parameterName in parameterNamesMissingOnLoadedPlan:
        self.assertEqual(parameterNode.GetParameter(parameterName), str(defaultParametersDict[parameterName]), parameterName)
      for parameterName, parameterValue in defaultParametersDict.items():
        self.assertEqual(rs(parameterName), str(parameterValue), parameterName)
    finally:
      settings.beginGroup("BoneReconstructionPlanner")
      settings.remove("")
      for settingName, settingValue in settingsValuesBeforeCheck.items():
        settings.setValue(settingName, settingValue)
      settings.endGroup()

    self.delayDisplay(
      f'Loaded plan parameters kept with empty settings '
      f'({len(parameterNamesWithNonDefaultValueOnLoadedPlan)} with non-default values, '
      f'{len(parameterNamesMissingOnLoadedPlan)} missing on the plan got the default)'
    )

  def test_LoadOlderPlanWithBRPOpen(self):
    """CDash test that checks a plan saved with an older BoneReconstructionPlanner version, loaded while BRP is open,
    keeps its parameters and the parameters added to BRP since then get the default value.
    During the scene import the widgets still show the values from before the load, they must not overwrite the plan.
    """
    self.section_EnterBRP()
    self.section_GetWidget()
    self.section_GetLogic()

    parameterNode = self.logicBRP.getParameterNode()
    defaultParametersDict = readDefaultParameters()
    # parameters added to BRP after the older plan was saved, the GUI reads the first three as numbers
    parameterNamesMissingOnOlderPlan = [
      "fibulaTextLabelsDepth_mm",
      "mandibleTextLabelsDepth_mm",
      "mandibleGuidebaseMargin_mm",
      "booleanOperationsBackend",
      "mandibleGuideBasesDomain",
      "dentalSegmentatorDevice",
      "fennecSegDevice",
      "MOOSEDevice",
    ]
    parameterValuesChangedOnOlderPlan = {
      "sawBoxSlotWidth_mm": "1.7",
      "securityMarginOfFibulaPieces_mm": "2.5",
      "initialSpace_mm": "20.0",
    }
    # values the widgets show before the load, different from the older plan and from the defaults
    parameterValuesShownBeforeLoad = {
      "sawBoxSlotWidth_mm": "3.3",
      "securityMarginOfFibulaPieces_mm": "4.4",
      "initialSpace_mm": "5.0",
      "fibulaTextLabelsDepth_mm": "2.7",
      "mandibleTextLabelsDepth_mm": "2.8",
      "mandibleGuidebaseMargin_mm": "1.25",
    }
    for parameterName in list(parameterValuesShownBeforeLoad.keys()) + parameterNamesMissingOnOlderPlan:
      self.assertIn(parameterName, defaultParametersDict)

    # set through the parameter node, setting the widgets would start updating the miter boxes and guide bases
    wasModified = parameterNode.StartModify()
    for parameterName, parameterValue in parameterValuesShownBeforeLoad.items():
      parameterNode.SetParameter(parameterName, parameterValue)
    parameterNode.EndModify(wasModified)
    slicer.app.processEvents()
    self.assertAlmostEqual(self.widgetBRP.ui.sawBoxSlotWidthSpinBox.value, 3.3)
    self.assertAlmostEqual(self.widgetBRP.ui.fibulaTextLabelsDepthSpinBox.value, 2.7)

    # the older plan is a scene with only the BRP parameter node, saved without the newer parameters
    parameterValuesOfOlderPlan = {
      parameterName: parameterValuesChangedOnOlderPlan.get(parameterName, str(parameterValue))
      for parameterName, parameterValue in defaultParametersDict.items()
      if parameterName not in parameterNamesMissingOnOlderPlan
    }
    olderPlanScene = slicer.vtkMRMLScene()
    olderPlanParameterNode = olderPlanScene.CreateNodeByClass("vtkMRMLScriptedModuleNode")
    olderPlanParameterNode.UnRegister(None)
    olderPlanParameterNode.SetSingletonTag(parameterNode.GetSingletonTag())
    olderPlanParameterNode.SetName(parameterNode.GetName())
    olderPlanParameterNode.SetAttribute("ModuleName", parameterNode.GetAttribute("ModuleName"))
    for parameterName, parameterValue in parameterValuesOfOlderPlan.items():
      olderPlanParameterNode.SetParameter(parameterName, parameterValue)
    olderPlanScene.AddNode(olderPlanParameterNode)
    olderPlanPath = os.path.join(slicer.app.temporaryPath, "BRPOlderPlan.mrml")
    olderPlanScene.Commit(olderPlanPath)

    self.delayDisplay('Loading an older plan while BRP is open')
    try:
      slicer.util.loadScene(olderPlanPath)
      slicer.app.processEvents()
    finally:
      os.remove(olderPlanPath)

    # an error while updating the GUI would leave it frozen
    self.assertFalse(self.widgetBRP._updatingGUIFromParameterNode)
    # as {parameterName: (saved on the plan, after the load)}, to list all the changed parameters on failure
    parameterValuesChangedByLoad = {
      parameterName: (parameterValue, parameterNode.GetParameter(parameterName))
      for parameterName, parameterValue in parameterValuesOfOlderPlan.items()
      if parameterNode.GetParameter(parameterName) != parameterValue
    }
    self.assertEqual(parameterValuesChangedByLoad, {})
    # as {parameterName: (default from settings, after the load)}
    parameterValuesMissingOnOlderPlanWithoutDefault = {
      parameterName: (rs(parameterName), parameterNode.GetParameter(parameterName))
      for parameterName in parameterNamesMissingOnOlderPlan
      if rs(parameterName) is None or parameterNode.GetParameter(parameterName) != rs(parameterName)
    }
    self.assertEqual(parameterValuesMissingOnOlderPlanWithoutDefault, {})

    # the GUI shows the loaded plan and keeps following the parameter node
    self.assertAlmostEqual(self.widgetBRP.ui.sawBoxSlotWidthSpinBox.value, 1.7)
    self.assertAlmostEqual(self.widgetBRP.ui.fibulaTextLabelsDepthSpinBox.value, float(rs("fibulaTextLabelsDepth_mm")))
    # the older plan has no guide bases, so it gets the default domain
    self.assertEqual(self.widgetBRP.ui.mandibleGuideBasesDomainComboBox.currentText, rs("mandibleGuideBasesDomain"))
    parameterNode.SetParameter("sawBoxSlotWidth_mm", "1.9")
    slicer.app.processEvents()
    self.assertAlmostEqual(self.widgetBRP.ui.sawBoxSlotWidthSpinBox.value, 1.9)

    self.delayDisplay('Older plan loaded while BRP is open keeps its parameters')

  def section_LoadSampleData(self):
    # load with the function behind the 'Load test data' button, clicking the button
    #   opens a modal confirmation dialog that blocks unattended runs till the CDash timeout
    slicer.app.processEvents()
    cleanSceneAndLoadTestData()
    slicer.app.processEvents()
    fibulaVolumeThroughGUI = slicer.util.getNode('CTFibula')
    mandibleVolumeThroughGUI = slicer.util.getNode('CTMandible')
    fibulaSegmentationThroughGUI = slicer.util.getNode('FibulaSegmentation')
    mandibleSegmentationThroughGUI = slicer.util.getNode('MandibleSegmentation')

    # load using SampleData module for comparison
    import SampleData
    fibulaVolumeThroughSampleData = SampleData.downloadSample('CTFibula')
    mandibleVolumeThroughSampleData = SampleData.downloadSample('CTMandible')
    fibulaSegmentationThroughSampleData = SampleData.downloadSample('FibulaSegmentationWithFakeVessels')
    mandibleSegmentationThroughSampleData = SampleData.downloadSample('MandibleSegmentation')

    self.assertTrue(
      areVolumesEqual(
        fibulaVolumeThroughGUI, 
        fibulaVolumeThroughSampleData
      )      
    )
    self.assertTrue(
      areVolumesEqual(
        mandibleVolumeThroughGUI, 
        mandibleVolumeThroughSampleData
      )      
    )
    self.assertTrue(
      areSegmentationsEqual(
        fibulaSegmentationThroughGUI, 
        fibulaSegmentationThroughSampleData
      )      
    )
    self.assertTrue(
      areSegmentationsEqual(
        mandibleSegmentationThroughGUI, 
        mandibleSegmentationThroughSampleData
      )      
    )

    # remove duplicate of data
    slicer.mrmlScene.RemoveNode(fibulaVolumeThroughSampleData)
    slicer.mrmlScene.RemoveNode(mandibleVolumeThroughSampleData)
    slicer.mrmlScene.RemoveNode(fibulaSegmentationThroughSampleData)
    slicer.mrmlScene.RemoveNode(mandibleSegmentationThroughSampleData)

  def section_SelectSampleSegmentations(self):
    fibulaSegmentationThroughGUI = slicer.util.getNode('FibulaSegmentation')
    vesselsSegmentationThroughGUI = slicer.util.getNode('FibulaSegmentation')
    mandibleSegmentationThroughGUI = slicer.util.getNode('MandibleSegmentation')

    fibulaSegmentIdThroughGUI = fibulaSegmentationThroughGUI.GetSegmentation().GetSegmentIdBySegmentName("Fibula")
    vesselsSegmentIdThroughGUI = vesselsSegmentationThroughGUI.GetSegmentation().GetSegmentIdBySegmentName("vessels")
    mandibleSegmentIdThroughGUI = mandibleSegmentationThroughGUI.GetSegmentation().GetSegmentIdBySegmentName("Mandible")

    slicer.app.processEvents()
    self.widgetBRP.ui.fibulaSegmentSelector.setCurrentNode(fibulaSegmentationThroughGUI)
    self.widgetBRP.ui.vesselsSegmentSelector.setCurrentNode(vesselsSegmentationThroughGUI)
    self.widgetBRP.ui.mandibularSegmentSelector.setCurrentNode(mandibleSegmentationThroughGUI)
    slicer.app.processEvents()

    slicer.app.processEvents()
    self.widgetBRP.ui.fibulaSegmentSelector.setCurrentSegmentID(fibulaSegmentIdThroughGUI)
    self.widgetBRP.ui.vesselsSegmentSelector.setCurrentSegmentID(vesselsSegmentIdThroughGUI)
    self.widgetBRP.ui.mandibularSegmentSelector.setCurrentSegmentID(mandibleSegmentIdThroughGUI)
    slicer.app.processEvents()

    parameterNode = self.logicBRP.getParameterNode()
    fibulaSegmentationThroughLogic = parameterNode.GetNodeReference("fibulaSegmentation")
    vesselsSegmentationThroughLogic = parameterNode.GetNodeReference("vesselsSegmentation")
    mandibleSegmentationThroughLogic = parameterNode.GetNodeReference("mandibularSegmentation")
    
    self.assertEqual(
      fibulaSegmentationThroughGUI.GetID(),
      fibulaSegmentationThroughLogic.GetID()
    )
    self.assertEqual(
      vesselsSegmentationThroughGUI.GetID(),
      vesselsSegmentationThroughLogic.GetID()
    )
    self.assertEqual(
      mandibleSegmentationThroughGUI.GetID(),
      mandibleSegmentationThroughLogic.GetID()
    )

    fibulaSegmentIdThroughLogic = parameterNode.GetNodeReference("fibulaSegmentation").GetSegmentation().GetSegmentIdBySegmentName("Fibula")
    vesselsSegmentIdThroughLogic = parameterNode.GetNodeReference("vesselsSegmentation").GetSegmentation().GetSegmentIdBySegmentName("vessels")
    mandibleSegmentIdThroughLogic = parameterNode.GetNodeReference("mandibularSegmentation").GetSegmentation().GetSegmentIdBySegmentName("Mandible")

    self.assertEqual(
      fibulaSegmentIdThroughGUI,
      fibulaSegmentIdThroughLogic
    )
    self.assertEqual(
      vesselsSegmentIdThroughGUI,
      vesselsSegmentIdThroughLogic
    )
    self.assertEqual(
      mandibleSegmentIdThroughGUI,
      mandibleSegmentIdThroughLogic
    )

  def exampleTest(self):
    """ Ideally you should have several levels of tests.  At the lowest level
    tests should exercise the functionality of the logic with different inputs
    (both valid and invalid).  At higher levels your tests should emulate the
    way the user would interact with your code and confirm that it still works
    the way you intended.
    One of the most important features of the tests is that it should alert other
    developers when their changes will have an impact on the behavior of your
    module.  For example, if a developer removes a feature that you depend on,
    your test should break so they know that the feature is needed.
    """
    return

  def test_checkDependencies(self):
    return
  
  def section_MakeModels(self):

    # test both ways of creating 3D models
    #self.logicBRP.makeModels()
    slicer.app.processEvents()
    self.widgetBRP.ui.makeModelsButton.click()
    slicer.app.processEvents()

    parameterNode = self.logicBRP.getParameterNode()

    # assertions
    # assertions on meshes centroids
    fibulaCentroid = [
      float(parameterNode.GetParameter("fibulaCentroidX")),
      float(parameterNode.GetParameter("fibulaCentroidY")),
      float(parameterNode.GetParameter("fibulaCentroidZ"))
    ]    
    mandibleCentroid = [
      float(parameterNode.GetParameter("mandibleCentroidX")),
      float(parameterNode.GetParameter("mandibleCentroidY")),
      float(parameterNode.GetParameter("mandibleCentroidZ"))
    ]

    precomputedFibulaCentroid = [-95.32889, -8.86916, -18.44151]
    precomputedMandibleCentroid = [0.1073946, 65.49171, -57.415688]

    relativeTolerance = 0.01
    self.assertTrue(
      np.allclose(fibulaCentroid,precomputedFibulaCentroid, rtol=relativeTolerance)
    )
    self.assertTrue(
      np.allclose(mandibleCentroid,precomputedMandibleCentroid, rtol=relativeTolerance)
    )

    # assert models are not None
    fibulaModelNode = parameterNode.GetNodeReference("fibulaModelNode")
    vesselsModelNode = parameterNode.GetNodeReference("vesselsModelNode")
    mandibleModelNode = parameterNode.GetNodeReference("mandibleModelNode")
    decimatedFibulaModelNode = parameterNode.GetNodeReference("decimatedFibulaModelNode")
    decimatedVesselsModelNode = parameterNode.GetNodeReference("decimatedVesselsModelNode")
    decimatedMandibleModelNode = parameterNode.GetNodeReference("decimatedMandibleModelNode")
    self.assertIsNotNone(fibulaModelNode)
    self.assertIsNotNone(vesselsModelNode) 
    self.assertIsNotNone(mandibleModelNode)
    self.assertIsNotNone(decimatedFibulaModelNode)
    self.assertIsNotNone(decimatedVesselsModelNode)
    self.assertIsNotNone(decimatedMandibleModelNode)

    shNode = slicer.mrmlScene.GetSubjectHierarchyNode()
    BRPFolder = getFolder("BoneReconstructionPlanner")
    segmentationModelsFolder = getFolder("Segmentation Models")
    fibulaModelItemID = getItem(fibulaModelNode)
    vesselsModelItemID = getItem(vesselsModelNode)
    mandibleModelItemID = getItem(mandibleModelNode)
    decimatedFibulaModelItemID = getItem(decimatedFibulaModelNode)
    decimatedVesselsModelItemID = getItem(decimatedVesselsModelNode)
    decimatedMandibleModelItemID = getItem(decimatedMandibleModelNode)
    self.assertNotEqual(BRPFolder,shNode.GetInvalidItemID())
    self.assertNotEqual(segmentationModelsFolder,shNode.GetInvalidItemID())
    self.assertNotEqual(fibulaModelItemID,shNode.GetInvalidItemID())
    self.assertNotEqual(vesselsModelItemID,shNode.GetInvalidItemID())
    self.assertNotEqual(mandibleModelItemID,shNode.GetInvalidItemID())
    self.assertNotEqual(decimatedFibulaModelItemID,shNode.GetInvalidItemID())
    self.assertNotEqual(decimatedVesselsModelItemID,shNode.GetInvalidItemID())
    self.assertNotEqual(decimatedMandibleModelItemID,shNode.GetInvalidItemID())

    self.assertEqual(
      BRPFolder,
      shNode.GetItemParent(segmentationModelsFolder)
    )
    self.assertEqual(
      segmentationModelsFolder,
      shNode.GetItemParent(fibulaModelItemID)
    )
    self.assertEqual(
      segmentationModelsFolder,
      shNode.GetItemParent(vesselsModelItemID)
    )
    self.assertEqual(
      segmentationModelsFolder,
      shNode.GetItemParent(mandibleModelItemID)
    )
    self.assertEqual(
      segmentationModelsFolder,
      shNode.GetItemParent(decimatedFibulaModelItemID)
    )
    self.assertEqual(
      segmentationModelsFolder,
      shNode.GetItemParent(decimatedVesselsModelItemID)
    )
    self.assertEqual(
      segmentationModelsFolder,
      shNode.GetItemParent(decimatedMandibleModelItemID)
    )

    # assertions on meshes number of points
    allowedRelativeDifference = 0.02
    targetFibulaPoints = 197962
    targetMandiblePoints = 109820
    targetVesselsPoints = 33232
    targetDecimatedFibulaPoints = 11120
    targetDecimatedMandiblePoints = 6602
    targetDecimatedVesselsPoints = 1697

    self.assertTrue(
      np.allclose(fibulaModelNode.GetMesh().GetNumberOfPoints(), targetFibulaPoints, rtol=allowedRelativeDifference)
    )
    self.assertTrue(
      np.allclose(vesselsModelNode.GetMesh().GetNumberOfPoints(), targetVesselsPoints, rtol=allowedRelativeDifference)
    )
    self.assertTrue(
      np.allclose(mandibleModelNode.GetMesh().GetNumberOfPoints(), targetMandiblePoints, rtol=allowedRelativeDifference)
    )
    self.assertTrue(
      np.allclose(decimatedFibulaModelNode.GetMesh().GetNumberOfPoints(), targetDecimatedFibulaPoints, rtol=allowedRelativeDifference)
    )
    self.assertTrue(
      np.allclose(decimatedVesselsModelNode.GetMesh().GetNumberOfPoints(), targetDecimatedVesselsPoints, rtol=allowedRelativeDifference)
    )
    self.assertTrue(
      np.allclose(decimatedMandibleModelNode.GetMesh().GetNumberOfPoints(), targetDecimatedMandiblePoints, rtol=allowedRelativeDifference)
    )

  def section_SetMandibularCurve(self):
    mandibularCurvePoints = [
      [ 38.67119598388672, 73.03700256347656, -64.94901275634766],
      [ 25.81249237060547, 97.55998229980467, -74.84774780273438],
      [ 10.800031661987305, 109.9460220336914, -81.60169219970703],
      [ -12.332231521606444, 107.2898941040039, -82.28964233398438],
      [ -26.98303985595703, 84.34806823730469, -76.77703094482422],
      [ -37.7578239440918, 63.82407760620117, -69.2663345336914],
    ]

    mandibularCurveFromLogic = self.logicBRP.getMandibularCurve()
    for point in mandibularCurvePoints:
      mandibularCurveFromLogic.AddControlPoint(*point)
    interactionNode = slicer.app.applicationLogic().GetInteractionNode()
    interactionNode.SwitchToViewTransformMode()

    self.assertEqual(
      len(mandibularCurvePoints),
      mandibularCurveFromLogic.GetNumberOfControlPoints()
    )

    for i in range(len(mandibularCurvePoints)):
      self.assertTrue(
        np.allclose(
          mandibularCurveFromLogic.GetNthControlPointPosition(i),
          mandibularCurvePoints[i],
          atol=1e-2
        )
      )

    # check placement in the SH
    shNode = slicer.mrmlScene.GetSubjectHierarchyNode()
    BRPFolder = getFolder("BoneReconstructionPlanner")
    mandibularCurveItemID = getItem(mandibularCurveFromLogic)
    self.assertEqual(
      BRPFolder,
      shNode.GetItemParent(mandibularCurveItemID)
    )

    mandibleCurveFromGUI = self.widgetBRP.ui.mandibleCurvePlaceWidget.currentNode()
    self.assertEqual(
      mandibularCurveFromLogic.GetID(),
      mandibleCurveFromGUI.GetID()
    )

  def section_SetVirtualSurgicalPlanParameters(self):
    self.delayDisplay("Starting the SetVirtualSurgicalPlanParameters test")

    # set the virtual surgical plan parameters of TestPlanBRP through the GUI
    slicer.app.processEvents()
    self.widgetBRP.ui.donorLegComboBox.currentText = "Left"
    self.widgetBRP.ui.initialSpinBox.value = 20.0
    self.widgetBRP.ui.betweenSpinBox.value = 1.5
    self.widgetBRP.ui.includeVesselsOnPlanCheckBox.checked = True
    self.widgetBRP.ui.useNonDecimatedModelsForPreviewCheckBox.checked = True
    self.widgetBRP.ui.mandiblePlanesPositioningForMaximumBoneContactCheckBox.checked = True
    self.widgetBRP.ui.makeAllMandiblePlanesRotateTogetherCheckBox.checked = True
    # the plan is updated with the "Update virtual plan" button, so it is not recomputed while the planes are placed
    self.widgetBRP.ui.generateFibulaPlanesFibulaBonePiecesAndTransformThemToMandibleButton.checkState = qt.Qt.Unchecked
    slicer.app.processEvents()

    self.assertParameterNodeHasParameterValues({
      "donorLeg": "Left",
      "initialSpace_mm": "20.0",
      "additionalBetweenSpaceOfFibulaPlanes_mm": "1.5",
      "includeVesselsOnPlan": "True",
      "useNonDecimatedModelsForPreview": "True",
      "mandiblePlanesPositioningForMaximumBoneContact": "True",
      "makeAllMandiblePlanesRotateTogether": "True",
      "updateOnMandiblePlanesMovement": "False",
      "kindOfMandibleResection": "Segmental Mandibulectomy",
      "fibulaSegmentsMeasurementMode": "center2center",
    })

    self.delayDisplay("SetVirtualSurgicalPlanParameters test successful")

  def section_AddMandiblePlanes(self):
    self.delayDisplay("Starting the AddMandiblePlanes test")

    # control points of the mandibular planes of TestPlanBRP, in mandibular curve order
    mandibularPlanesPoints = [
      [
        [34.2412223815918, 81.95752716064453, -68.43669128417969],
        [17.681754479693335, 68.3501932858761, -81.30620905395546],
        [18.90018628448042, 81.95752716064453, -48.69707093658623],
      ],
      [
        [24.273244857788086, 100.03739166259766, -75.95537567138672],
        [8.404696192370164, 84.08617011136023, -86.85251723587977],
        [10.121037165756377, 100.03739166259766, -55.34676054465881],
      ],
      [
        [6.518194198608398, 110.56795501708984, -82.14813232421875],
        [4.705286916383013, 85.63426641034704, -82.3047836824589],
        [4.365990999129225, 110.56795501708984, -57.240944177257006],
      ],
      [
        [-14.227987289428711, 105.87507629394531, -82.04802703857422],
        [2.7540218400726317, 87.7760003881611, -85.05382431753264],
        [-9.870741176329117, 105.87507629394531, -57.4306671819633],
      ],
    ]

    # click where each plane goes, the plane is created straight over the mandibular curve
    for planePoints in mandibularPlanesPoints:
      slicer.app.processEvents()
      self.widgetBRP.ui.addCutPlaneButton.click()
      slicer.app.processEvents()
      selectionNode = slicer.app.applicationLogic().GetSelectionNode()
      mandibularPlaneNode = slicer.mrmlScene.GetNodeByID(
        selectionNode.GetActivePlaceNodeID()
      )
      mandibularPlaneNode.AddControlPoint(*planePoints[0])
      interactionNode = slicer.app.applicationLogic().GetInteractionNode()
      interactionNode.SwitchToViewTransformMode()

    mandibularPlanesList = createListFromFolderName("Mandibular planes")
    self.assertEqual(
      len(mandibularPlanesList),
      len(mandibularPlanesPoints)
    )

    shNode = slicer.mrmlScene.GetSubjectHierarchyNode()
    BRPFolder = getFolder("BoneReconstructionPlanner")
    mandibularPlanesFolderItemID = shNode.GetItemByName("Mandibular planes")
    self.assertEqual(
      BRPFolder,
      shNode.GetItemParent(mandibularPlanesFolderItemID)
    )

    # the planes keep the mandibular curve order
    mandibularPlanesList = createListFromFolderName("Mandibular planes")
    self.assertEqual(
      len(mandibularPlanesList),
      len(mandibularPlanesPoints)
    )
    #WORKAROUND, fixed on new Slicer Preview release, uncomment code below when fixed
    """
    for i in range(len(mandibularPlanesList)):
      for j in range(3):
        self.assertTrue(
          np.allclose(
            mandibularPlanesList[i].GetNthControlPointPosition(j),
            mandibularPlanesPoints[i][j],
            atol=1e-3
          )
        )
    """
        
    colorArray = []

    for planeNode in mandibularPlanesList:
      self.assertEqual(
        planeNode.GetNumberOfControlPoints(),
        3
      )
      self.assertTrue(
        planeNode.GetAttribute("isMandibularPlane") == "True"
      )
      self.assertTrue(
        np.allclose(
          np.array(planeNode.GetSize()),
          np.array([slicer.PLANE_SIDE_SIZE,slicer.PLANE_SIDE_SIZE])
        )
      )
      self.assertEqual(
        planeNode.GetPlaneType(),
        slicer.vtkMRMLMarkupsPlaneNode.PlaneType3Points
      )

      displayNode = planeNode.GetDisplayNode()
      self.assertEqual(
        displayNode.GetGlyphScale(),
        slicer.PLANE_GLYPH_SCALE
      )
      self.assertTrue(
        displayNode.GetHandlesInteractive(),
      )
      self.assertTrue(
        displayNode.GetTranslationHandleVisibility(),
      )
      self.assertTrue(
        displayNode.GetRotationHandleVisibility(),
      )
      self.assertFalse(
        displayNode.GetScaleHandleVisibility(),
      )

      colorArray.append(displayNode.GetSelectedColor())

    colorArray = np.array(colorArray)

    # check that plane colors do not repeat
    for i in range(len(colorArray)):
      for j in range(len(colorArray)):
        if i!=j:
          self.assertFalse(
            np.allclose(
              colorArray[i],
              colorArray[j]
            )
          )

    # check planes order
    mandibleCurve = self.logicBRP.getMandibularCurve()
    closestCurvePoint = [0,0,0]
    smallerCurvePointIndex = 0
    for i in range(len(mandibularPlanesList)):
      origin = [0,0,0]
      mandibularPlanesList[i].GetOrigin(origin)
      curvePointIndex = mandibleCurve.GetClosestPointPositionAlongCurveWorld(
        origin,closestCurvePoint
      )
      self.assertLessEqual(smallerCurvePointIndex, curvePointIndex)
      if smallerCurvePointIndex <= curvePointIndex:
        smallerCurvePointIndex = curvePointIndex

    
    parameterNode = self.logicBRP.getParameterNode()

    # mandiblePlaneOfRotation is not set because no plane has moved yet (appart to its snapping to the mandibular curve after creation)
    self.assertIsNone(
      parameterNode.GetNodeReferenceID("mandiblePlaneOfRotation")
    )
    
    self.assertParameterNodeHasParameterValues({
      "colorIndex": "3",
    })

    self.delayDisplay("AddMandiblePlanes test successful")

  def section_CancelAddingMandiblePlanesAndVerifyNoEmptyPlaneIsLeft(self):
    self.delayDisplay("Starting the CancelAddingMandiblePlanesAndVerifyNoEmptyPlaneIsLeft test")

    interactionNode = slicer.app.applicationLogic().GetInteractionNode()
    parameterNode = self.logicBRP.getParameterNode()
    mandibularPlanesNamesAtStart = [
      planeNode.GetName() for planeNode in createListFromFolderName("Mandibular planes")
    ]
    colorIndexAtStart = parameterNode.GetParameter("colorIndex")

    def getMandibularPlanesNames():
      return [
        planeNode.GetName() for planeNode in slicer.util.getNodesByClass("vtkMRMLMarkupsPlaneNode")
        if planeNode.GetAttribute("isMandibularPlane") == "True"
      ]

    def assertNoMandiblePlaneIsLeftAfterCancelling():
      self.assertEqual(
        interactionNode.GetCurrentInteractionMode(),
        slicer.vtkMRMLInteractionNode.ViewTransform
      )
      self.assertEqual(
        getMandibularPlanesNames(),
        mandibularPlanesNamesAtStart
      )
      self.assertEqual(
        parameterNode.GetParameter("colorIndex"),
        colorIndexAtStart
      )
      self.assertEqual(len(self.logicBRP.planeNodeAndObserver), 0)
      self.assertEqual(len(self.logicBRP.mandiblePlanePlacementObserversList), 0)

    # the mandible view is maximized so the right-clicks can only land on it
    mandibleViewNode = slicer.mrmlScene.GetNodeByID(slicer.MANDIBLE_VIEW_ID)
    layoutNode = slicer.app.layoutManager().layoutLogic().GetLayoutNode()
    layoutNode.AddMaximizedViewNode(mandibleViewNode)
    slicer.app.processEvents()
    mandibleView = None
    layoutManager = slicer.app.layoutManager()
    for i in range(layoutManager.threeDViewCount):
      threeDWidget = layoutManager.threeDWidget(i)
      if threeDWidget.mrmlViewNode().GetID() == slicer.MANDIBLE_VIEW_ID:
        mandibleView = threeDWidget.threeDView()
    self.assertIsNotNone(mandibleView)

    def rightClickOnTheMandibleView():
      mandibleViewInteractor = mandibleView.interactor()
      mandibleViewSize = mandibleView.renderWindow().GetSize()
      mandibleViewCenter = [mandibleViewSize[0]//2, mandibleViewSize[1]//2]
      for eventName, position in [
        ["MouseMoveEvent", [mandibleViewCenter[0] + 1, mandibleViewCenter[1]]],
        ["MouseMoveEvent", mandibleViewCenter],
        ["RightButtonPressEvent", mandibleViewCenter],
        ["RightButtonReleaseEvent", mandibleViewCenter],
      ]:
        mandibleViewInteractor.SetEventPosition(position[0], position[1])
        mandibleViewInteractor.InvokeEvent(eventName)
        slicer.app.processEvents()
      # the not placed plane is removed after the right-click event
      slicer.app.processEvents()

    # right-click on the mandible view before placing the first point of the plane
    self.widgetBRP.ui.addCutPlaneButton.click()
    slicer.app.processEvents()
    self.assertEqual(
      interactionNode.GetCurrentInteractionMode(),
      slicer.vtkMRMLInteractionNode.Place
    )
    self.assertEqual(
      len(getMandibularPlanesNames()),
      len(mandibularPlanesNamesAtStart) + 1
    )
    rightClickOnTheMandibleView()
    assertNoMandiblePlaneIsLeftAfterCancelling()

    # click the add button twice, the first plane is replaced by the second one
    self.widgetBRP.ui.addCutPlaneButton.click()
    slicer.app.processEvents()
    self.widgetBRP.ui.addCutPlaneButton.click()
    slicer.app.processEvents()
    self.assertEqual(
      len(getMandibularPlanesNames()),
      len(mandibularPlanesNamesAtStart) + 1
    )
    rightClickOnTheMandibleView()
    assertNoMandiblePlaneIsLeftAfterCancelling()

    # leave the placement mode from the mouse mode toolbar
    self.widgetBRP.ui.addCutPlaneButton.click()
    slicer.app.processEvents()
    interactionNode.SwitchToViewTransformMode()
    slicer.app.processEvents()
    assertNoMandiblePlaneIsLeftAfterCancelling()

    layoutNode.RemoveMaximizedViewNode(mandibleViewNode)
    slicer.app.processEvents()

    self.delayDisplay("CancelAddingMandiblePlanesAndVerifyNoEmptyPlaneIsLeft test successful")

  def section_MoveMandiblePlanesAndUpdateVirtualSurgicalPlan(self):
    self.delayDisplay("Starting the MoveMandiblePlanesAndUpdateVirtualSurgicalPlan test")

    mandibularPlanesList = createListFromFolderName("Mandibular planes")
    mandibularPlanesPointsListOfTestPlanBRP = self.getmandibularPlanesPointsListOfTestPlanBRP()
    self.assertEqual(
      len(mandibularPlanesList),
      len(mandibularPlanesPointsListOfTestPlanBRP)
    )
    parameterNode = self.logicBRP.getParameterNode()

    # first preview of the reconstruction, with the planes straight over the mandibular curve
    self.updateVirtualSurgicalPlanWithButtonAndCheckMandiblePlanes()
    self.delayDisplay("Reconstruction with the mandibular planes straight over the mandibular curve")

    # move each plane with its interaction handles to its TestPlanBRP position and orientation, and update the plan after each movement,
    #   the first plane is moved last so it is the plane the others rotate together with, as in TestPlanBRP
    for i in reversed(range(len(mandibularPlanesList))):
      planeNode = mandibularPlanesList[i]
      targetPlaneAxes, targetPlaneOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(
        mandibularPlanesPointsListOfTestPlanBRP[i]
      )
      self.delayDisplay(f"Moving {planeNode.GetName()} to its TestPlanBRP position and orientation")
      self.translateMandiblePlaneWithInteractionHandles(planeNode, targetPlaneOrigin)
      self.rotateMandiblePlaneWithInteractionHandles(planeNode, targetPlaneAxes)

      self.assertMandiblePlaneIsDefinedByThreePoints(planeNode)
      planePoints = self.getControlPointsOfMandiblePlane(planeNode)
      for j in range(3):
        self.assertTrue(
          np.allclose(
            planePoints[j],
            mandibularPlanesPointsListOfTestPlanBRP[i][j],
            atol=1e-3
          ),
          msg=f"{planeNode.GetName()} control point {j} {planePoints[j].tolist()}"
        )

      # the last moved plane is the one the other planes rotate together with
      self.assertEqual(
        parameterNode.GetNodeReferenceID("mandiblePlaneOfRotation"),
        planeNode.GetID()
      )

      if i == 0:
        # section_LastVirtualSurgicalPlanUpdate makes the last update of the plan
        break

      self.updateVirtualSurgicalPlanWithButtonAndCheckMandiblePlanes()
      self.delayDisplay(f"Reconstruction updated after moving {planeNode.GetName()}")

    self.delayDisplay("MoveMandiblePlanesAndUpdateVirtualSurgicalPlan test successful")

  def section_VerifyFibulaLine(self):
    self.delayDisplay("Start CheckValidFibulaLineTest")

    fibulaLineFromLogic = self.logicBRP.getFibulaLine()

    expectedFibulaLinePoints = [
      [-86.85494995117188, -10.078784942626953, -114.89635467529297],
      [-103.36023712158203, -8.548652648925781, 78.05206298828125],
    ]

    """
    for point in fibulaLinePoints:
      fibulaLineNode.AddControlPoint(*point)
    interactionNode = slicer.app.applicationLogic().GetInteractionNode()
    interactionNode.SwitchToViewTransformMode()
    """

    self.assertEqual(
      len(expectedFibulaLinePoints),
      fibulaLineFromLogic.GetNumberOfControlPoints()
    )

    BRPFolder = getFolder("BoneReconstructionPlanner")
    fibulaLineItemID = getItem(fibulaLineFromLogic)
    shNode = slicer.mrmlScene.GetSubjectHierarchyNode()
    self.assertEqual(
      BRPFolder,
      shNode.GetItemParent(fibulaLineItemID)
    )

    for i in range(2):
      self.assertTrue(
        np.allclose(
          fibulaLineFromLogic.GetNthControlPointPosition(i),
          expectedFibulaLinePoints[i],
          atol=1e-2
        )
      )

    fibulaLineFromGUI = self.widgetBRP.ui.fibulaLinePlaceWidget.currentNode()
    self.assertEqual(
      fibulaLineFromLogic.GetID(),
      fibulaLineFromGUI.GetID()
    )

    self.delayDisplay("CheckValidFibulaLineTest successful")

  def section_LastVirtualSurgicalPlanUpdate(self):
    self.delayDisplay("Starting the UpdateVirtualSurgicalPlan test")

    # the first plane was moved last, so the other planes rotate together with it, as in TestPlanBRP
    mandibularPlanesList = createListFromFolderName("Mandibular planes")
    parameterNode = self.logicBRP.getParameterNode()
    self.assertEqual(
      parameterNode.GetNodeReferenceID("mandiblePlaneOfRotation"),
      mandibularPlanesList[0].GetID()
    )

    self.updateVirtualSurgicalPlanWithButtonAndCheckMandiblePlanes()

    self.assertParameterNodeHasParameterValues({
      "virtualPlanWasSuccessful": "True",
      "miterBoxesNeedUpdate": "True",
      "sawBoxesNeedUpdate": "True",
    })

    # maximum bone contact and rotating together with the first plane bring the planes to their TestPlanBRP poses
    mandibularPlanesPointsListOfTestPlanBRP = self.getmandibularPlanesPointsListOfTestPlanBRP()
    mandibularPlanesList = createListFromFolderName("Mandibular planes")
    self.assertEqual(
      len(mandibularPlanesList),
      len(mandibularPlanesPointsListOfTestPlanBRP)
    )
    for i in range(len(mandibularPlanesList)):
      planePoints = self.getControlPointsOfMandiblePlane(mandibularPlanesList[i])
      for j in range(3):
        self.assertTrue(
          np.allclose(
            planePoints[j],
            mandibularPlanesPointsListOfTestPlanBRP[i][j],
            atol=1e-3
          ),
          msg=f"{mandibularPlanesList[i].GetName()} control point {j} {planePoints[j].tolist()}"
        )

    # control points of the fibula planes of TestPlanBRP
    expectedFibulaPlanesNamesAndPoints = [
      [
        "FibulaPlane0_A",
        [
          [-88.55952100631913, -9.92076168671747, -94.96975270284052],
          [-63.70384260246214, -9.983630271981582, -92.28809302550948],
          [-88.80003014911502, 14.919471794658236, -92.15817735386484],
        ],
      ],
      [
        "FibulaPlane0_B",
        [
          [-91.28129917642909, -9.668437650705414, -63.15190029397988],
          [-66.96181509943989, -10.591924061052438, -57.43264622732269],
          [-92.85075252753867, 13.038776108331264, -52.81172333804221],
        ],
      ],
      [
        "FibulaPlane1_A",
        [
          [-91.72303312386867, -9.627486446935151, -57.987987342525344],
          [-66.82709237450203, -11.352967232909036, -59.476224642575986],
          [-90.80305496197536, 12.922269144435576, -68.74262182962354],
        ],
      ],
      [
        "FibulaPlane1_B",
        [
          [-93.85963830216974, -9.429411215134962, -33.01086431106054],
          [-71.04586639636577, -10.03700370217635, -22.804854179787696],
          [-97.00601149888472, 13.898073151391545, -24.58894001571918],
        ],
      ],
      [
        "FibulaPlane2_A",
        [
          [-94.30165526755056, -9.388433774021138, -27.84364285225567],
          [-70.2837055843948, -12.56177988734791, -34.0135672814874],
          [-93.5321901488177, 13.92456040925839, -36.83876517724002],
        ],
      ],
      [
        "FibulaPlane2_B",
        [
          [-95.8932003641365, -9.240888655658466, -9.238325364838404],
          [-71.47173609268242, -12.34627852480304, -4.8853221947608745],
          [-94.62490989399294, 13.894325055866034, 0.15067489106927923],
        ],
      ],
    ]
    fibulaPlanesList = createListFromFolderName("Fibula planes")
    self.assertEqual(
      len(fibulaPlanesList),
      len(expectedFibulaPlanesNamesAndPoints)
    )
    for fibulaPlane, (expectedName, expectedPlanePoints) in zip(fibulaPlanesList, expectedFibulaPlanesNamesAndPoints):
      self.assertEqual(
        fibulaPlane.GetName(),
        expectedName
      )
      self.assertEqual(
        fibulaPlane.GetPlaneType(),
        slicer.vtkMRMLMarkupsPlaneNode.PlaneType3Points,
        msg=expectedName
      )
      self.assertEqual(
        fibulaPlane.GetNumberOfControlPoints(),
        3,
        msg=expectedName
      )
      for j in range(3):
        planePoint = np.array(fibulaPlane.GetNthControlPointPosition(j))
        self.assertTrue(
          np.allclose(planePoint, expectedPlanePoints[j], atol=1e-3),
          msg=f"{expectedName} control point {j} {planePoint.tolist()}"
        )

    # the registration transforms of TestPlanBRP place each fibula piece on the mandible
    expectedMandibleToFibulaRegistrationMatrices = [
      [[0.350464, 0.379494, 0.856247, -72.1634], [0.893036, 0.140106, -0.427618, -77.2728], [-0.282243, 0.914524, -0.2898, -172.422], [0.0, 0.0, 0.0, 1.0]],
      [[0.208807, 0.64382, 0.736136, -105.613], [0.291763, 0.677438, -0.675242, -137.444], [-0.933421, 0.355773, -0.0463888, -76.5866], [0.0, 0.0, 0.0, 1.0]],
      [[-0.461665, 0.655926, 0.597183, -119.058], [-0.369379, 0.469924, -0.801705, -125.288], [-0.806489, -0.590705, 0.0253376, 38.3313], [0.0, 0.0, 0.0, 1.0]],
    ]
    mandibleToFibulaTransformsList = createListFromFolderName("Mandible2Fibula transforms")
    self.assertEqual(
      len(mandibleToFibulaTransformsList),
      len(expectedMandibleToFibulaRegistrationMatrices)
    )
    for i in range(len(mandibleToFibulaTransformsList)):
      self.assertEqual(
        mandibleToFibulaTransformsList[i].GetName(),
        f"Mandible2Fibula Registration Transform{i}"
      )
      registrationMatrix = slicer.util.arrayFromTransformMatrix(mandibleToFibulaTransformsList[i])
      self.assertTrue(
        np.allclose(registrationMatrix, expectedMandibleToFibulaRegistrationMatrices[i], atol=1e-2),
        msg=f"Mandible2Fibula Registration Transform{i} {registrationMatrix.tolist()}"
      )

    # 3 fibula pieces and the resected mandible
    cutBonesList = createListFromFolderName("Cut Bones")
    self.assertEqual(
      [cutBone.GetName() for cutBone in cutBonesList],
      ["Fibula Segment 0A-0B", "Fibula Segment 1A-1B", "Fibula Segment 2A-2B", "Resected mandible"]
    )
    # each fibula piece (and its vessels piece) is moved to the mandible with the inverse of its registration transform,
    # so it fills the space between its two mandibular planes
    mandibularPlanesList = createListFromFolderName("Mandibular planes")
    transformedFibulaPiecesList = createListFromFolderName("Transformed Fibula Pieces")
    cutVesselsList = createListFromFolderName("Cut Vessels")
    transformedVesselsPiecesList = createListFromFolderName("Transformed Vessels Pieces")
    for piecesList in [transformedFibulaPiecesList, cutVesselsList, transformedVesselsPiecesList]:
      self.assertEqual(
        len(piecesList),
        len(mandibleToFibulaTransformsList)
      )
    for i in range(len(mandibleToFibulaTransformsList)):
      for transformedPiece, cutPiece in [(transformedFibulaPiecesList[i], cutBonesList[i]), (transformedVesselsPiecesList[i], cutVesselsList[i])]:
        self.assertTransformedPieceIsCutPieceMovedToMandibleWithInverseOfTransform(
          transformedPiece,
          cutPiece,
          mandibleToFibulaTransformsList[i]
        )
        self.assertModelIsClosedSurfaceWithEulerCharacteristic(transformedPiece, 2)
        self.assertModelIsBetweenPlanesAndReachesBoth(
          transformedPiece,
          mandibularPlanesList[i],
          mandibularPlanesList[i+1]
        )

    # the fibula pieces are in contact over the mandibular plane between them: moved a bit toward the next piece
    # they overlap it and moved a bit apart they don't touch it. The first and the last pieces reach the resected mandible
    contactTranslation_mm = 1e-3
    for i in range(len(transformedFibulaPiecesList) - 1):
      directionToNextPiece = self.getNormalOfPlanePointingAwayFromOtherPlane(mandibularPlanesList[i+1], mandibularPlanesList[i])
      message = f"{transformedFibulaPiecesList[i].GetName()} and {transformedFibulaPiecesList[i+1].GetName()} over {mandibularPlanesList[i+1].GetName()}"
      self.assertTrue(
        self.isModelTouchingOtherModelAfterTranslation(
          transformedFibulaPiecesList[i],
          transformedFibulaPiecesList[i+1],
          contactTranslation_mm*directionToNextPiece
        ),
        msg=message
      )
      self.assertFalse(
        self.isModelTouchingOtherModelAfterTranslation(
          transformedFibulaPiecesList[i],
          transformedFibulaPiecesList[i+1],
          -contactTranslation_mm*directionToNextPiece
        ),
        msg=message
      )
    resectedMandible = cutBonesList[-1]
    for transformedFibulaPiece, resectionPlane, otherPlaneOfPiece in [
      (transformedFibulaPiecesList[0], mandibularPlanesList[0], mandibularPlanesList[1]),
      (transformedFibulaPiecesList[-1], mandibularPlanesList[-1], mandibularPlanesList[-2]),
    ]:
      self.assertTrue(
        self.isModelTouchingOtherModelAfterTranslation(
          transformedFibulaPiece,
          resectedMandible,
          contactTranslation_mm*self.getNormalOfPlanePointingAwayFromOtherPlane(resectionPlane, otherPlaneOfPiece)
        ),
        msg=f"{transformedFibulaPiece.GetName()} and {resectedMandible.GetName()} over {resectionPlane.GetName()}"
      )

    # transformed fibula pieces and transformed vessels pieces of TestPlanBRP
    expectedVolumesAreasAndBoundsList = [
      [1794.7218, 1027.2784, [17.8653, 35.4865, 72.353, 105.3067, -81.2848, -60.585]],
      [1482.2676, 911.0092, [-1.9568, 25.7211, 98.0076, 113.5042, -85.3309, -71.4286]],
      [1122.9993, 728.9384, [-17.7383, 0.1765, 94.9655, 113.9107, -86.4301, -74.4709]],
      [216.1215, 309.649, [18.8077, 31.2333, 69.2734, 97.8405, -85.2393, -70.5423]],
      [139.5694, 205.3182, [0.5067, 21.2678, 95.5226, 104.838, -86.3284, -81.5229]],
      [96.654, 147.0499, [-8.9227, 1.286, 91.1557, 104.3925, -87.9011, -82.602]],
    ]
    modelsList = transformedFibulaPiecesList + transformedVesselsPiecesList
    self.assertEqual(
      len(modelsList),
      len(expectedVolumesAreasAndBoundsList)
    )
    for model, (expectedVolume, expectedArea, expectedBounds) in zip(modelsList, expectedVolumesAreasAndBoundsList):
      self.assertModelHasVolumeAreaAndBounds(model, expectedVolume, expectedArea, expectedBounds)

    # lengths of the fibula segments of TestPlanBRP for each measurement mode
    expectedFibulaSegmentsLengthsByMode = {
      "center2center": [31.646541485361844, 24.24446790640224, 17.802852336152966],
      "proximal2proximal": [29.53724525007719, 18.34510340496193, 12.376725670033606],
      "distal2distal": [33.40267754818801, 28.341936469193854, 21.221807743721808],
    }
    for mode, expectedFibulaSegmentsLengths in expectedFibulaSegmentsLengthsByMode.items():
      fibulaSegmentsLengthsList = createListFromFolderName(f"Fibula Segments Lengths {mode}")
      self.assertEqual(
        [lineNode.GetName() for lineNode in fibulaSegmentsLengthsList],
        ["S0", "S1", "S2"]
      )
      fibulaSegmentsLengths = [lineNode.GetLineLengthWorld() for lineNode in fibulaSegmentsLengthsList]
      self.assertTrue(
        np.allclose(fibulaSegmentsLengths, expectedFibulaSegmentsLengths, atol=1e-2),
        msg=f"{mode} lengths {fibulaSegmentsLengths}"
      )

    self.delayDisplay("UpdateVirtualSurgicalPlan test successful")

  def section_CenterFibulaLineWithAndWithoutFibulaNormalizationAndVerifyTheyMatch(self):
    """
    The fibula line is centered over the fibula model in the coordinates of the model, so the fibula normalization
    does not change where it is centered
    """
    self.delayDisplay("Starting the CenterFibulaLineWithAndWithoutFibulaNormalizationAndVerifyTheyMatch test")

    parameterNode = self.logicBRP.getParameterNode()
    self.assertParameterNodeHasParameterValues({
      "fibulaNormalizationTransform": "False",
    })
    fibulaNormalizationTransform = parameterNode.GetNodeReference("fibulaNormalizationTransformNode")
    self.assertIsNotNone(fibulaNormalizationTransform)

    fibulaLine = self.logicBRP.getFibulaLine()
    self.assertEqual(fibulaLine.GetTransformNodeID(), fibulaNormalizationTransform.GetID())
    fibulaLinePoints = np.array([fibulaLine.GetNthControlPointPosition(i) for i in range(2)])
    fibulaLineDirection = (fibulaLinePoints[1] - fibulaLinePoints[0])/np.linalg.norm(fibulaLinePoints[1] - fibulaLinePoints[0])
    # the user drags the distal point of the fibula line 2mm away from the center of the fibula
    sidewaysDirection = np.cross(fibulaLineDirection, [0.0, 1.0, 0.0])
    sidewaysDirection = sidewaysDirection/np.linalg.norm(sidewaysDirection)
    draggedFibulaLineStartPoint = fibulaLinePoints[0] + 2.0*sidewaysDirection

    centeredFibulaLinePointsDict = {}
    for fibulaNormalizationTransformChecked in [False, True]:
      slicer.app.processEvents()
      self.widgetBRP.ui.fibulaNormalizationTransformButton.checked = fibulaNormalizationTransformChecked
      slicer.app.processEvents()
      self.assertParameterNodeHasParameterValues({
        "fibulaNormalizationTransform": str(fibulaNormalizationTransformChecked),
      })
      fibulaLine.SetNthControlPointPosition(0, draggedFibulaLineStartPoint)
      fibulaLine.SetNthControlPointPosition(1, fibulaLinePoints[1])
      # the fibula line is centered when the user stops dragging its point
      fibulaLine.InvokeEvent(slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent)
      slicer.app.processEvents()
      centeredFibulaLinePointsDict[fibulaNormalizationTransformChecked] = np.array(
        [fibulaLine.GetNthControlPointPosition(i) for i in range(2)]
      )
      if fibulaNormalizationTransformChecked:
        # otherwise the check would pass even if the centering depended on the normalization
        self.assertFalse(np.allclose(slicer.util.arrayFromTransformMatrix(fibulaNormalizationTransform), np.eye(4)))

    # the dragged point went back to the center of the fibula
    self.assertGreater(np.linalg.norm(centeredFibulaLinePointsDict[False][0] - draggedFibulaLineStartPoint), 1.0)
    centeredPointsDistances = np.linalg.norm(centeredFibulaLinePointsDict[True] - centeredFibulaLinePointsDict[False], axis=1)
    self.assertTrue(
      np.allclose(centeredFibulaLinePointsDict[True], centeredFibulaLinePointsDict[False], rtol=0.0, atol=1e-6),
      msg=f"the fibula line centered with the fibula normalization moved {centeredPointsDistances.tolist()}mm"
    )

    # the fibula line of the plan is restored and the rest of the workflow is made without the normalization
    fibulaLine.SetNthControlPointPosition(0, fibulaLinePoints[0])
    fibulaLine.SetNthControlPointPosition(1, fibulaLinePoints[1])
    slicer.app.processEvents()
    self.widgetBRP.ui.fibulaNormalizationTransformButton.checked = False
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "fibulaNormalizationTransform": "False",
    })
    self.assertTrue(np.allclose(slicer.util.arrayFromTransformMatrix(fibulaNormalizationTransform), np.eye(4)))
    self.assertTrue(np.array_equal(np.array([fibulaLine.GetNthControlPointPosition(i) for i in range(2)]), fibulaLinePoints))

    self.delayDisplay(
      f"CenterFibulaLineWithAndWithoutFibulaNormalizationAndVerifyTheyMatch test successful "
      f"(centered points distances {centeredPointsDistances.tolist()}mm)"
    )

  def section_UpdateVirtualSurgicalPlanWithFibulaNormalizationAndVerifyItDoesNotChange(self):
    """
    The virtual surgical plan is made in the coordinates of the fibula model, so updating it while the fibula
    normalization is on gives the same fibula planes, fibula pieces and neomandible pieces as without it
    """
    self.delayDisplay("Starting the UpdateVirtualSurgicalPlanWithFibulaNormalizationAndVerifyItDoesNotChange test")

    parameterNode = self.logicBRP.getParameterNode()
    self.assertParameterNodeHasParameterValues({
      "fibulaNormalizationTransform": "False",
      "lockVSP": "False",
    })

    markupsFoldersNames = ["Fibula planes"] + [
      "Fibula Segments Lengths %s" % mode for mode in slicer.FIBULA_SEGMENTS_MEASUREMENT_MODES
    ]
    # the last cut bone is the resected mandible
    modelsFoldersNames = ["Cut Bones", "Cut Vessels", "Transformed Fibula Pieces", "Transformed Vessels Pieces"]
    fibulaSideFoldersNames = ["Fibula planes", "Cut Vessels"] + markupsFoldersNames[1:]

    # the virtual surgical plan of section_LastVirtualSurgicalPlanUpdate was made while the fibula normalization was off
    namesAndPointsWithoutNormalizationDict = {
      folderName: self.getNamesAndPointsOfNodesInFolder(folderName) for folderName in markupsFoldersNames + modelsFoldersNames
    }
    for folderName in ["Fibula planes", "Cut Bones", "Cut Vessels", "Transformed Fibula Pieces"]:
      self.assertGreater(len(namesAndPointsWithoutNormalizationDict[folderName]), 0, folderName)
    mandibularPlanesPointsWithoutNormalization = [
      self.getControlPointsOfMandiblePlane(planeNode) for planeNode in createListFromFolderName("Mandibular planes")
    ]

    slicer.app.processEvents()
    self.widgetBRP.ui.fibulaNormalizationTransformButton.checked = True
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "fibulaNormalizationTransform": "True",
    })
    fibulaNormalizationTransform = parameterNode.GetNodeReference("fibulaNormalizationTransformNode")
    # otherwise the check would pass even if the virtual surgical plan depended on the normalization
    self.assertFalse(np.allclose(slicer.util.arrayFromTransformMatrix(fibulaNormalizationTransform), np.eye(4)))

    self.updateVirtualSurgicalPlanWithButtonAndCheckMandiblePlanes()

    # the mandibular planes were already where the update puts them
    for planeNode, planePointsWithoutNormalization in zip(createListFromFolderName("Mandibular planes"), mandibularPlanesPointsWithoutNormalization):
      self.assertTrue(
        np.allclose(self.getControlPointsOfMandiblePlane(planeNode), planePointsWithoutNormalization, rtol=0.0, atol=1e-6),
        msg=planeNode.GetName()
      )

    import re
    maximumPointsDistance = 0.0
    for folderName, namesAndPointsWithoutNormalization in namesAndPointsWithoutNormalizationDict.items():
      namesAndPointsWithNormalization = self.getNamesAndPointsOfNodesInFolder(folderName)
      # the nodes made again get a unique name (e.g. Transformed Fibula Segment 0A-0B_1), the scene keeps counting the names of the removed ones
      self.assertEqual(
        [re.sub(r"_[0-9]+$", "", nodeName) for nodeName, points in namesAndPointsWithNormalization],
        [re.sub(r"_[0-9]+$", "", nodeName) for nodeName, points in namesAndPointsWithoutNormalization],
        folderName
      )
      for (nodeName, pointsWithNormalization), (nodeNameWithoutNormalization, points) in zip(namesAndPointsWithNormalization, namesAndPointsWithoutNormalization):
        self.assertEqual(pointsWithNormalization.shape, points.shape, nodeName)
        pointsDistance = np.max(np.linalg.norm(pointsWithNormalization - points, axis=1)) if len(points) > 0 else 0.0
        maximumPointsDistance = max(maximumPointsDistance, pointsDistance)
        self.assertTrue(
          np.allclose(pointsWithNormalization, points, rtol=0.0, atol=1e-6),
          msg=f"{folderName}: {nodeName} made with the fibula normalization moved up to {pointsDistance:.4f}mm"
        )

    # the fibula side is shown with the normalization, the neomandible pieces are on the mandible side
    fibulaSideNodesList = [node for folderName in fibulaSideFoldersNames for node in createListFromFolderName(folderName)]
    fibulaSideNodesList += createListFromFolderName("Cut Bones")[:-1]
    for node in fibulaSideNodesList:
      self.assertEqual(node.GetTransformNodeID(), fibulaNormalizationTransform.GetID(), node.GetName())
    for node in createListFromFolderName("Transformed Fibula Pieces") + createListFromFolderName("Transformed Vessels Pieces"):
      self.assertIsNone(node.GetTransformNodeID(), node.GetName())

    # the rest of the workflow is made without the normalization, section_SetVisualizationOptionsAndFibulaNormalization turns it on
    slicer.app.processEvents()
    self.widgetBRP.ui.fibulaNormalizationTransformButton.checked = False
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "fibulaNormalizationTransform": "False",
    })
    self.assertTrue(np.allclose(slicer.util.arrayFromTransformMatrix(fibulaNormalizationTransform), np.eye(4)))

    self.delayDisplay(
      f"UpdateVirtualSurgicalPlanWithFibulaNormalizationAndVerifyItDoesNotChange test successful "
      f"(maximum points distance {maximumPointsDistance:.2e}mm)"
    )

  def getNamesAndPointsOfNodesInFolder(self, folderName):
    """Names and copies of the points of the models (or of the control points of the markups) of the folder,
    in the coordinates of each node (without its parent transform)
    """
    namesAndPointsList = []
    for node in createListFromFolderName(folderName):
      if node.IsA("vtkMRMLMarkupsNode"):
        points = slicer.util.arrayFromMarkupsControlPoints(node).copy()
      else:
        points = slicer.util.arrayFromModelPoints(node).copy()
      namesAndPointsList.append((node.GetName(), points))
    return namesAndPointsList

  def section_LockVirtualSurgicalPlan(self):
    self.delayDisplay("Starting the LockVirtualSurgicalPlan test")

    slicer.app.processEvents()
    self.widgetBRP.ui.lockVSPButton.checked = True
    slicer.app.processEvents()

    self.assertParameterNodeHasParameterValues({
      "lockVSP": "True",
    })

    self.assertPlanningObjectsVisibilityAndLockedStateWithPlanLocked(True)
    # the animation can only be played while the plan is locked
    self.assertTrue(self.widgetBRP.ui.playVSPAnimationButton.enabled)

    # entering the module again keeps the plan locked
    slicer.util.selectModule('Data')
    slicer.util.selectModule('BoneReconstructionPlanner')
    slicer.app.processEvents()
    self.assertPlanningObjectsVisibilityAndLockedStateWithPlanLocked(True)

    # unlocking brings back the hidden planning objects, then the plan is locked again
    slicer.app.processEvents()
    self.widgetBRP.ui.lockVSPButton.checked = False
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "lockVSP": "False",
    })
    self.assertPlanningObjectsVisibilityAndLockedStateWithPlanLocked(False)

    slicer.app.processEvents()
    self.widgetBRP.ui.lockVSPButton.checked = True
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "lockVSP": "True",
    })
    self.assertPlanningObjectsVisibilityAndLockedStateWithPlanLocked(True)

    self.delayDisplay("LockVirtualSurgicalPlan test successful")

  def assertPlanningObjectsVisibilityAndLockedStateWithPlanLocked(self, planLocked):
    """While the plan is locked the planning objects are locked and hidden, and the VSP parameters and update buttons are disabled.
    The fibula segments lengths are hidden too, and the lengths checkbox is disabled and shown unchecked,
    but its parameter is kept so the lengths come back when the plan is unlocked.
    """
    self.assertPlanningObjectsVisibilityAndLockedStateWithPlanEditable(not planLocked)

    self.assertParameterNodeHasParameterValues({
      "showFibulaSegmentsLengths": "True",
    })
    self.assertEqual(self.widgetBRP.ui.showFibulaSegmentsLengthsCheckBox.checked, not planLocked)
    self.assertEqual(self.widgetBRP.ui.showFibulaSegmentsLengthsCheckBox.enabled, not planLocked)
    self.assertEqual(self.widgetBRP.ui.fibulaSegmentsMeasurementModeComboBox.enabled, not planLocked)
    fibulaSegmentsMeasurementMode = self.logicBRP.getParameterNode().GetParameter("fibulaSegmentsMeasurementMode")
    for mode in slicer.FIBULA_SEGMENTS_MEASUREMENT_MODES:
      fibulaSegmentsLengthsList = createListFromFolderName(f"Fibula Segments Lengths {mode}")
      self.assertGreater(len(fibulaSegmentsLengthsList), 0, msg=mode)
      for lineNode in fibulaSegmentsLengthsList:
        self.assertEqual(
          bool(lineNode.GetDisplayNode().GetVisibility()),
          (not planLocked) and (mode == fibulaSegmentsMeasurementMode),
          msg=f"{mode} {lineNode.GetName()}"
        )

  def assertPlanningObjectsVisibilityAndLockedStateWithPlanEditable(self, vspCanBeEdited):
    """The plan can't be edited while it is locked or while the neomandible made from it is visible.
    Meanwhile the planning objects (mandible planes, mandibular curve and fibula line) are locked and hidden,
    and the VSP parameters and update buttons are disabled. The mandible planes button is disabled and
    shown unchecked, but its parameter is kept so the planes come back when the plan can be edited again.
    """
    ui = self.widgetBRP.ui
    showMandiblePlanesChecked = self.logicBRP.getParameterNode().GetParameter("showMandiblePlanes") == "True"
    self.assertEqual(ui.parametersOfVSPFrame.enabled, vspCanBeEdited)
    self.assertEqual(ui.updateVSPButtonsFrame.enabled, vspCanBeEdited)
    self.assertEqual(ui.showMandiblePlanesToolButton.enabled, vspCanBeEdited)
    self.assertEqual(ui.showMandiblePlanesToolButton.checked, showMandiblePlanesChecked and vspCanBeEdited)

    mandibularPlanesList = createListFromFolderName("Mandibular planes")
    self.assertGreater(len(mandibularPlanesList), 0)
    for mandibularPlane in mandibularPlanesList:
      self.assertEqual(mandibularPlane.GetLocked(), not vspCanBeEdited, msg=mandibularPlane.GetName())
      self.assertEqual(
        bool(mandibularPlane.GetDisplayNode().GetVisibility()),
        showMandiblePlanesChecked and vspCanBeEdited,
        msg=mandibularPlane.GetName()
      )

    for planningMarkupsNode in [self.logicBRP.getFibulaLine(), self.logicBRP.getMandibularCurve()]:
      self.assertEqual(planningMarkupsNode.GetLocked(), not vspCanBeEdited, msg=planningMarkupsNode.GetName())
      self.assertEqual(
        bool(planningMarkupsNode.GetDisplayNode().GetVisibility()),
        vspCanBeEdited,
        msg=planningMarkupsNode.GetName()
      )

  def section_CreateMiterBoxes(self):
    self.delayDisplay("Starting the CreateMiterBoxes test")

    # show the fibula CT to draw the miter box direction line over it
    fibulaVolume = slicer.util.getNode("CTFibula")
    slicer.app.processEvents()
    self.widgetBRP.ui.scalarVolumeSelector.setCurrentNode(fibulaVolume)
    slicer.app.processEvents()
    parameterNode = self.logicBRP.getParameterNode()
    self.assertEqual(
      parameterNode.GetNodeReferenceID("currentScalarVolume"),
      fibulaVolume.GetID()
    )

    # miter boxes parameters of TestPlanBRP (default ones)
    self.assertParameterNodeHasParameterValues({
      "checkSecurityMarginOnMiterBoxCreation": "True",
      "securityMarginOfFibulaPieces_mm": "1.0",
      "miterBoxSlotWidth_mm": "1.0",
      "miterBoxSlotLength_mm": "20.0",
      "miterBoxSlotHeight_mm": "15.0",
      "miterBoxSlotWall_mm": "3.0",
      "clearanceFitPrintingTolerance_mm": "0.25",
      "biggerMiterBoxDistanceToFibula_mm": "1.5",
      "miterBoxesGuideType": "Slot",
      "miterBoxesBoxType": "Adapted",
      "fibulaTextLabelsMode": "Emboss",
      "fibulaTextLabelsDepth_mm": "1.0",
      # the miter boxes axes depend on it
      "useMoreExactVersionOfPositioningAlgorithm": "False",
    })

    miterBoxDirectionLinePoints = [
      [-92.20835344724804, -8.772122434188056, -61.5539968799553],
      [-99.88485941683058, -6.4014367671111, -61.5539968799553],
    ]

    # the miter boxes are created as soon as the line has its two points
    miterBoxDirectionLine = self.logicBRP.getMiterBoxDirectionLine()
    for point in miterBoxDirectionLinePoints:
      miterBoxDirectionLine.AddControlPoint(*point)
    interactionNode = slicer.app.applicationLogic().GetInteractionNode()
    interactionNode.SwitchToViewTransformMode()
    slicer.app.processEvents()

    self.assertEqual(
      len(miterBoxDirectionLinePoints),
      miterBoxDirectionLine.GetNumberOfControlPoints()
    )
    self.assertNodeIsInsideFolder(miterBoxDirectionLine, "BoneReconstructionPlanner")
    self.assertEqual(
      miterBoxDirectionLine.GetID(),
      self.widgetBRP.ui.miterBoxDirectionLinePlaceWidget.currentNode().GetID()
    )

    self.assertParameterNodeHasParameterValues({
      "miterBoxesNeedUpdate": "False",
    })

    expectedMiterBoxesNames = ["miterBox0_A", "miterBox0_B", "miterBox1_A", "miterBox1_B", "miterBox2_A", "miterBox2_B"]
    self.assertEqual(
      [miterBox.GetName() for miterBox in createListFromFolderName("miterBoxes Models")],
      expectedMiterBoxesNames
    )
    self.assertEqual(
      [miterBox.GetName() for miterBox in createListFromFolderName("biggerMiterBoxes Models")],
      ["bigger" + miterBoxName[0].upper() + miterBoxName[1:] for miterBoxName in expectedMiterBoxesNames]
    )
    self.assertEqual(
      [miterBox.GetName() for miterBox in createListFromFolderName("previewMiterBoxes Models")],
      ["preview" + miterBoxName[0].upper() + miterBoxName[1:] for miterBoxName in expectedMiterBoxesNames]
    )
    # distal label and laterality label of the left leg
    self.assertEqual(
      [textLabel.GetName() for textLabel in createListFromFolderName("fibulaTextLabels Models")],
      ["fibulaTextLabel_D", "fibulaTextLabel_L"]
    )
    self.assertEqual(
      [miterBox.GetName() for miterBox in createListFromFolderName("lowResolutionBiggerMiterBoxes Models")],
      ["bigger" + miterBoxName[0].upper() + miterBoxName[1:] + "_lowRes" for miterBoxName in expectedMiterBoxesNames]
    )
    self.assertEqual(
      [rectanglet.GetName() for rectanglet in createListFromFolderName("rectanglet Models")],
      ["bigger" + miterBoxName[0].upper() + miterBoxName[1:] + "_rectanglet" for miterBoxName in expectedMiterBoxesNames]
    )

    # geometry of the miter boxes, measured along the axes of the miter box of each fibula plane (see getMiterBoxAxesFromFibulaPlane)
    miterBoxSlotWidth = float(parameterNode.GetParameter("miterBoxSlotWidth_mm"))
    miterBoxSlotLength = float(parameterNode.GetParameter("miterBoxSlotLength_mm"))
    miterBoxSlotHeight = float(parameterNode.GetParameter("miterBoxSlotHeight_mm"))
    miterBoxSlotWall = float(parameterNode.GetParameter("miterBoxSlotWall_mm"))
    clearanceFitPrintingTolerance = float(parameterNode.GetParameter("clearanceFitPrintingTolerance_mm"))
    biggerMiterBoxDistanceToFibula = float(parameterNode.GetParameter("biggerMiterBoxDistanceToFibula_mm"))
    fibulaTextLabelsDepth = float(parameterNode.GetParameter("fibulaTextLabelsDepth_mm"))

    # the miter box is the slot of the saw blade, createMiterBoxesFromFibulaPlanes makes it 70mm tall so it goes through its bigger miter box
    miterBoxDimensions = np.array([
      miterBoxSlotLength,
      70.0,
      miterBoxSlotWidth + 2*clearanceFitPrintingTolerance,
    ])
    biggerMiterBoxDimensions = np.array([
      miterBoxSlotLength + 2*miterBoxSlotWall,
      miterBoxSlotHeight,
      miterBoxSlotWidth + 2*clearanceFitPrintingTolerance + 2*miterBoxSlotWall,
    ])

    fibulaLine = self.logicBRP.getFibulaLine()
    fibulaLineStartPoint = np.array(fibulaLine.GetNthControlPointPosition(0))
    fibulaLineEndPoint = np.array(fibulaLine.GetNthControlPointPosition(1))
    fibulaZ = (fibulaLineEndPoint - fibulaLineStartPoint)/np.linalg.norm(fibulaLineEndPoint - fibulaLineStartPoint)
    miterBoxDirectionLineStartPoint = np.array(miterBoxDirectionLine.GetNthControlPointPosition(0))
    miterBoxDirectionLineEndPoint = np.array(miterBoxDirectionLine.GetNthControlPointPosition(1))
    miterBoxDirection = (
      (miterBoxDirectionLineEndPoint - miterBoxDirectionLineStartPoint)/
      np.linalg.norm(miterBoxDirectionLineEndPoint - miterBoxDirectionLineStartPoint)
    )

    fibulaModel = parameterNode.GetNodeReference("fibulaModelNode")

    fibulaPlanesList = createListFromFolderName("Fibula planes")
    miterBoxesList = createListFromFolderName("miterBoxes Models")
    biggerMiterBoxesList = createListFromFolderName("biggerMiterBoxes Models")
    previewMiterBoxesList = createListFromFolderName("previewMiterBoxes Models")
    lowResolutionBiggerMiterBoxesList = createListFromFolderName("lowResolutionBiggerMiterBoxes Models")
    rectangletsList = createListFromFolderName("rectanglet Models")
    self.assertEqual(
      len(fibulaPlanesList),
      len(expectedMiterBoxesNames)
    )

    for i in range(len(fibulaPlanesList)):
      miterBox = miterBoxesList[i]
      biggerMiterBox = biggerMiterBoxesList[i]
      previewMiterBox = previewMiterBoxesList[i]
      lowResolutionBiggerMiterBox = lowResolutionBiggerMiterBoxesList[i]
      rectanglet = rectangletsList[i]
      miterBoxAxes, fibulaPlaneOrigin = self.getMiterBoxAxesFromFibulaPlane(fibulaPlanesList[i], fibulaZ, miterBoxDirection)
      # the fibula piece is after its plane A and before its plane B along the fibula axis,
      #   the slot is on the other side of the plane
      sideOfSlot = -1.0 if i%2 == 0 else 1.0

      # closed surfaces, the slot goes through the preview miter box
      for model in [miterBox, biggerMiterBox, lowResolutionBiggerMiterBox]:
        self.assertModelIsClosedSurfaceWithEulerCharacteristic(model, 2)
      self.assertModelIsClosedSurfaceWithEulerCharacteristic(previewMiterBox, 0)

      # the Adapted bigger miter box is a sheared box, so it keeps the volume of the regular box and
      #   any line along the miter box direction that goes through it crosses miterBoxSlotHeight of it
      expectedVolumesList = [
        (miterBox, np.prod(miterBoxDimensions)),
        (biggerMiterBox, np.prod(biggerMiterBoxDimensions)),
        (lowResolutionBiggerMiterBox, np.prod(biggerMiterBoxDimensions)),
        (previewMiterBox, np.prod(biggerMiterBoxDimensions) - miterBoxSlotLength*miterBoxSlotHeight*miterBoxDimensions[2]),
      ]
      for model, expectedVolume in expectedVolumesList:
        volume, area, bounds = getVolumeAreaAndBoundsOfModel(model)
        self.assertTrue(
          np.isclose(volume, expectedVolume, rtol=1e-5),
          msg=f"{model.GetName()} volume {volume:.4f} expected {expectedVolume:.4f}"
        )

      miterBoxRanges = self.getRangesOfModelPointsAlongAxes(miterBox, miterBoxAxes, fibulaPlaneOrigin)
      biggerMiterBoxPointsCoordinates = self.getCoordinatesOfModelPointsAlongAxes(biggerMiterBox, miterBoxAxes, fibulaPlaneOrigin)
      biggerMiterBoxRanges = self.getRangesOfPointsCoordinates(biggerMiterBoxPointsCoordinates)
      lowResolutionBiggerMiterBoxRanges = self.getRangesOfModelPointsAlongAxes(lowResolutionBiggerMiterBox, miterBoxAxes, fibulaPlaneOrigin)
      message = (
        f"{miterBox.GetName()} ranges {np.round(miterBoxRanges, 4).tolist()}, " +
        f"bigger miter box ranges {np.round(biggerMiterBoxRanges, 4).tolist()}, " +
        f"low resolution bigger miter box ranges {np.round(lowResolutionBiggerMiterBoxRanges, 4).tolist()}"
      )

      # the slot is perpendicular to the fibula plane and has the expected size
      self.assertTrue(
        np.allclose(miterBoxRanges[:,1] - miterBoxRanges[:,0], miterBoxDimensions, atol=1e-3),
        msg=message
      )
      # the saw blade cuts on the side of the fibula plane away from the fibula piece,
      #   the slot only overlaps the fibula piece by the clearance
      expectedMiterBoxRangeAlongZ = sideOfSlot*miterBoxSlotWidth/2 + np.array([-1.0, 1.0])*miterBoxDimensions[2]/2
      self.assertTrue(
        np.allclose(miterBoxRanges[2], expectedMiterBoxRangeAlongZ, atol=1e-3),
        msg=message
      )
      # the slot is centered on its bigger miter box along X and Z, and it goes through it along Y
      self.assertTrue(
        np.allclose(biggerMiterBoxRanges[[0,2],1] - biggerMiterBoxRanges[[0,2],0], biggerMiterBoxDimensions[[0,2]], atol=1e-3),
        msg=message
      )
      self.assertTrue(
        np.allclose(biggerMiterBoxRanges[[0,2]].mean(axis=1), miterBoxRanges[[0,2]].mean(axis=1), atol=1e-3),
        msg=message
      )
      # createAdaptedBox shears one Z face of the Adapted bigger miter box along Y so its rectanglet contains the fibula axis,
      #   that makes the box longer along Y than its height by the shear
      expectedShearAlongY = (
        biggerMiterBoxDimensions[2]*abs(np.dot(fibulaZ, miterBoxAxes[:,1]))/
        np.dot(fibulaZ, miterBoxAxes[:,2])
      )
      self.assertAlmostEqual(
        biggerMiterBoxRanges[1,1] - biggerMiterBoxRanges[1,0],
        biggerMiterBoxDimensions[1] + expectedShearAlongY,
        delta=1e-3,
        msg=message + f", expected shear along Y {expectedShearAlongY:.4f}"
      )
      self.assertLess(miterBoxRanges[1,0], biggerMiterBoxRanges[1,0], msg=message)
      self.assertGreater(miterBoxRanges[1,1], biggerMiterBoxRanges[1,1], msg=message)
      # the low resolution bigger miter box, used to create the fibula guide base, is a regular box at the same place
      self.assertTrue(
        np.allclose(lowResolutionBiggerMiterBoxRanges[:,1] - lowResolutionBiggerMiterBoxRanges[:,0], biggerMiterBoxDimensions, atol=1e-3),
        msg=message
      )
      self.assertTrue(
        np.allclose(lowResolutionBiggerMiterBoxRanges[[0,2]], biggerMiterBoxRanges[[0,2]], atol=1e-3),
        msg=message
      )

      # the Adapted bigger miter box rests parallel to the fibula: its bottom face (the rectanglet) contains the fibula axis direction
      rectangletPoints = slicer.util.arrayFromModelPoints(rectanglet).astype(float)
      rectangletNormal = np.cross(rectangletPoints[1] - rectangletPoints[0], rectangletPoints[2] - rectangletPoints[0])
      rectangletNormal = rectangletNormal/np.linalg.norm(rectangletNormal)
      self.assertAlmostEqual(
        np.dot(rectangletNormal, fibulaZ),
        0.0,
        delta=1e-5,
        msg=f"{rectanglet.GetName()} normal {rectangletNormal.tolist()} fibula axis {fibulaZ.tolist()}"
      )
      # and the rectanglet is a face of the bigger miter box
      biggerMiterBoxPoints = slicer.util.arrayFromModelPoints(biggerMiterBox).astype(float)
      for rectangletPoint in rectangletPoints:
        self.assertLess(
          np.min(np.linalg.norm(biggerMiterBoxPoints - rectangletPoint, axis=1)),
          1e-3,
          msg=f"{rectanglet.GetName()} point {rectangletPoint.tolist()} is not a point of {biggerMiterBox.GetName()}"
        )
      distancesToRectangletPlane = (biggerMiterBoxPoints - rectangletPoints[0]) @ rectangletNormal
      self.assertTrue(
        np.all(distancesToRectangletPlane >= -1e-3) or np.all(distancesToRectangletPlane <= 1e-3),
        msg=f"{biggerMiterBox.GetName()} is on both sides of {rectanglet.GetName()}: distances range [{distancesToRectangletPlane.min():.4f}, {distancesToRectangletPlane.max():.4f}]"
      )

      # the bigger miter box rests over the fibula, outside it: createMiterBoxesFromFibulaPlanes moves it along Y in
      #   BIGGER_MITER_BOX_DISTANCE_TO_FIBULA_STEP steps till its bottom face (the rectanglet) does not touch the bone,
      #   then by biggerMiterBoxDistanceToFibula. So the bottom face moved back along Y by biggerMiterBoxDistanceToFibula
      #   does not touch the bone, and moved back by one more step it does.
      #   The euclidean distance to the bone is not checked: it is smaller than the gap along Y when the bottom face is tilted
      #   from Y (Adapted box) or the bone is beside the bottom face
      for distanceAlongY, expectedTouchingFibula in [
        (biggerMiterBoxDistanceToFibula, False),
        (biggerMiterBoxDistanceToFibula + BIGGER_MITER_BOX_DISTANCE_TO_FIBULA_STEP, True),
      ]:
        self.assertEqual(
          self.isModelTouchingOtherModelAfterTranslation(rectanglet, fibulaModel, -distanceAlongY*miterBoxAxes[:,1]),
          expectedTouchingFibula,
          msg=f"{rectanglet.GetName()} moved back {distanceAlongY:.4f} along Y touches the fibula"
        )

    # the distal label is over the outer face of the distal bigger miter box (the first one, the fibula line goes from distal to proximal)
    #   and the laterality label (left leg) over the outer face of the proximal one (the last one), embossed by fibulaTextLabelsDepth
    fibulaTextLabelsList = createListFromFolderName("fibulaTextLabels Models")
    for fibulaTextLabel, boxIndex, outerFaceSign, eulerCharacteristic in [
      (fibulaTextLabelsList[0], 0, -1.0, 0), # the D has a hole
      (fibulaTextLabelsList[1], len(biggerMiterBoxesList) - 1, 1.0, 2),
    ]:
      self.assertModelIsClosedSurfaceWithEulerCharacteristic(fibulaTextLabel, eulerCharacteristic)

      miterBoxAxes, fibulaPlaneOrigin = self.getMiterBoxAxesFromFibulaPlane(fibulaPlanesList[boxIndex], fibulaZ, miterBoxDirection)
      fibulaTextLabelRanges = self.getRangesOfModelPointsAlongAxes(fibulaTextLabel, miterBoxAxes, fibulaPlaneOrigin)
      biggerMiterBoxPointsCoordinates = self.getCoordinatesOfModelPointsAlongAxes(biggerMiterBoxesList[boxIndex], miterBoxAxes, fibulaPlaneOrigin)
      if outerFaceSign < 0:
        outerFaceZ = biggerMiterBoxPointsCoordinates[:,2].min()
      else:
        outerFaceZ = biggerMiterBoxPointsCoordinates[:,2].max()
      outerFaceRanges = self.getRangesOfPointsCoordinates(
        biggerMiterBoxPointsCoordinates[np.abs(biggerMiterBoxPointsCoordinates[:,2] - outerFaceZ) < 1e-3]
      )
      message = (
        f"{fibulaTextLabel.GetName()} ranges {np.round(fibulaTextLabelRanges, 4).tolist()}, " +
        f"outer face of {biggerMiterBoxesList[boxIndex].GetName()} ranges {np.round(outerFaceRanges, 4).tolist()}"
      )

      # the label goes out of the face by fibulaTextLabelsDepth and into the box by TEXT_LABEL_OVERLAP_EPSILON
      expectedFibulaTextLabelRangeAlongZ = sorted([
        outerFaceZ - outerFaceSign*TEXT_LABEL_OVERLAP_EPSILON,
        outerFaceZ + outerFaceSign*fibulaTextLabelsDepth,
      ])
      self.assertTrue(
        np.allclose(fibulaTextLabelRanges[2], expectedFibulaTextLabelRangeAlongZ, atol=1e-3),
        msg=message
      )
      # the label is centered on the face and inside it
      self.assertTrue(
        np.allclose(fibulaTextLabelRanges[:2].mean(axis=1), outerFaceRanges[:2].mean(axis=1), atol=1e-3),
        msg=message
      )
      self.assertTrue(
        np.all(fibulaTextLabelRanges[:2,0] >= outerFaceRanges[:2,0]) and np.all(fibulaTextLabelRanges[:2,1] <= outerFaceRanges[:2,1]),
        msg=message
      )

    # previewMiterBoxes and fibulaTextLabels of TestPlanBRP
    expectedVolumesAreasAndBoundsList = [
      [2475.0, 1980.0403, [-113.2999, -90.5347, -21.2313, 8.7316, -102.5289, -90.4742]],
      [2475.0, 1980.0021, [-115.3033, -92.729, -21.3705, 8.7378, -74.1814, -54.2646]],
      [2475.0, 1980.3750, [-115.2805, -93.6755, -22.0364, 7.7958, -67.8506, -49.2466]],
      [2475.0, 1985.1075, [-118.1184, -96.3612, -20.5609, 10.6071, -47.9386, -25.4116]],
      [2475.0, 1991.2211, [-118.8105, -97.7229, -21.1591, 10.0647, -35.533, -15.5907]],
      [2475.0, 1980.0007, [-121.8476, -99.1859, -20.7594, 9.5893, -19.9073, -1.2709]],
      [33.5665, 99.0946, [-104.8864, -97.0963, -8.8863, -1.846, -101.676, -99.2488]],
      [18.7566, 58.8822, [-115.4475, -107.2755, -10.3912, -5.6618, -8.6443, -5.0682]],
    ]
    modelsList = previewMiterBoxesList + fibulaTextLabelsList
    self.assertEqual(
      len(modelsList),
      len(expectedVolumesAreasAndBoundsList)
    )
    for model, (expectedVolume, expectedArea, expectedBounds) in zip(modelsList, expectedVolumesAreasAndBoundsList):
      self.assertModelHasVolumeAreaAndBounds(model, expectedVolume, expectedArea, expectedBounds)

    self.delayDisplay("CreateMiterBoxes test successful")

  def section_RebuildMiterBoxesWithFibulaNormalizationAndVerifyTheyDoNotMove(self):
    """
    The fibula normalization only changes how the fibula side is shown. So the miter boxes rebuilt while it is on
    are the same as the ones built while it was off
    """
    self.delayDisplay("Starting the RebuildMiterBoxesWithFibulaNormalizationAndVerifyTheyDoNotMove test")

    parameterNode = self.logicBRP.getParameterNode()
    self.assertParameterNodeHasParameterValues({
      "fibulaNormalizationTransform": "False",
    })

    miterBoxesFoldersNames = [
      "miterBoxes Models",
      "biggerMiterBoxes Models",
      "previewMiterBoxes Models",
      "lowResolutionBiggerMiterBoxes Models",
      "rectanglet Models",
      "fibulaTextLabels Models",
    ]
    # the miter boxes of section_CreateMiterBoxes were built while the fibula normalization was off
    modelsNamesCellsAndPointsBuiltWithoutNormalizationDict = {
      folderName: [
        (model.GetName(), model.GetPolyData().GetNumberOfCells(), slicer.util.arrayFromModelPoints(model).copy())
        for model in createListFromFolderName(folderName)
      ]
      for folderName in miterBoxesFoldersNames
    }

    slicer.app.processEvents()
    self.widgetBRP.ui.fibulaNormalizationTransformButton.checked = True
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "fibulaNormalizationTransform": "True",
    })
    fibulaNormalizationTransform = parameterNode.GetNodeReference("fibulaNormalizationTransformNode")
    self.assertIsNotNone(fibulaNormalizationTransform)
    # otherwise the check would pass even if the miter boxes depended on the normalization
    self.assertFalse(np.allclose(slicer.util.arrayFromTransformMatrix(fibulaNormalizationTransform), np.eye(4)))

    # rebuild the miter boxes as the user does, the last rebuild has the former slot width
    miterBoxSlotWidth = self.widgetBRP.ui.miterBoxSlotWidthSpinBox.value
    self.widgetBRP.ui.miterBoxSlotWidthSpinBox.value = miterBoxSlotWidth + 0.5
    slicer.app.processEvents()
    self.widgetBRP.ui.miterBoxSlotWidthSpinBox.value = miterBoxSlotWidth
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "miterBoxSlotWidth_mm": str(miterBoxSlotWidth),
    })

    import re
    maximumPointsDistance = 0.0
    for folderName, modelsNamesCellsAndPointsBuiltWithoutNormalization in modelsNamesCellsAndPointsBuiltWithoutNormalizationDict.items():
      modelsList = createListFromFolderName(folderName)
      # the rebuilt models get a unique name (e.g. miterBox0_A_2), the scene keeps counting the names of the removed ones
      self.assertEqual(
        [re.sub(r"_[0-9]+$", "", model.GetName()) for model in modelsList],
        [modelName for modelName, numberOfCells, points in modelsNamesCellsAndPointsBuiltWithoutNormalization]
      )
      for model, (modelName, numberOfCells, points) in zip(modelsList, modelsNamesCellsAndPointsBuiltWithoutNormalization):
        # the miter boxes are shown with the normalization like the rest of the fibula side
        self.assertEqual(model.GetTransformNodeID(), fibulaNormalizationTransform.GetID(), modelName)
        self.assertEqual(model.GetPolyData().GetNumberOfCells(), numberOfCells, modelName)
        pointsRebuiltWithNormalization = slicer.util.arrayFromModelPoints(model)
        self.assertEqual(pointsRebuiltWithNormalization.shape, points.shape, modelName)
        # the boolean backend gives the points of the preview miter boxes in a different order on each rebuild,
        #   so the points are compared sorted by their coordinates
        sortedPoints = points[np.lexsort(points.T[::-1])]
        sortedPointsRebuiltWithNormalization = pointsRebuiltWithNormalization[np.lexsort(pointsRebuiltWithNormalization.T[::-1])]
        pointsDistance = np.max(np.abs(sortedPointsRebuiltWithNormalization - sortedPoints))
        maximumPointsDistance = max(maximumPointsDistance, pointsDistance)
        self.assertTrue(
          np.allclose(sortedPointsRebuiltWithNormalization, sortedPoints, rtol=0.0, atol=1e-6),
          msg=f"{modelName} rebuilt with the fibula normalization differs up to {pointsDistance:.4f}mm in the coordinates of its sorted points"
        )

    # the rest of the workflow is made without the normalization, section_SetVisualizationOptionsAndFibulaNormalization turns it on
    slicer.app.processEvents()
    self.widgetBRP.ui.fibulaNormalizationTransformButton.checked = False
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "fibulaNormalizationTransform": "False",
    })
    self.assertTrue(np.allclose(slicer.util.arrayFromTransformMatrix(fibulaNormalizationTransform), np.eye(4)))

    self.delayDisplay(
      f"RebuildMiterBoxesWithFibulaNormalizationAndVerifyTheyDoNotMove test successful "
      f"(maximum difference of the coordinates of the sorted points {maximumPointsDistance:.2e}mm)"
    )

  def section_TurnOnFibulaNormalizationToMakeTheFibulaSurgicalGuideWithIt(self):
    """
    The fibula normalization only changes how the fibula side is shown, so the fibula guide base, its screw holes and the
    fibula surgical guide made while it is on are the ones of TestPlanBRP (made while it was off)
    """
    self.delayDisplay("Starting the TurnOnFibulaNormalizationToMakeTheFibulaSurgicalGuideWithIt test")

    parameterNode = self.logicBRP.getParameterNode()
    self.assertParameterNodeHasParameterValues({
      "fibulaNormalizationTransform": "False",
    })
    slicer.app.processEvents()
    self.widgetBRP.ui.fibulaNormalizationTransformButton.checked = True
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "fibulaNormalizationTransform": "True",
    })
    fibulaNormalizationTransform = parameterNode.GetNodeReference("fibulaNormalizationTransformNode")
    # otherwise the checks of the fibula surgical guide would pass even if it depended on the normalization
    self.assertFalse(np.allclose(slicer.util.arrayFromTransformMatrix(fibulaNormalizationTransform), np.eye(4)))

    self.delayDisplay("TurnOnFibulaNormalizationToMakeTheFibulaSurgicalGuideWithIt test successful")

  def section_TurnOffFibulaNormalizationAfterMakingTheFibulaSurgicalGuide(self):
    """
    The fibula guide base, its screw holes and the fibula surgical guide are shown with the fibula normalization like the
    rest of the fibula side. The rest of the workflow is made without it, section_SetVisualizationOptionsAndFibulaNormalization turns it on
    """
    self.delayDisplay("Starting the TurnOffFibulaNormalizationAfterMakingTheFibulaSurgicalGuide test")

    parameterNode = self.logicBRP.getParameterNode()
    self.assertParameterNodeHasParameterValues({
      "fibulaNormalizationTransform": "True",
    })
    fibulaNormalizationTransform = parameterNode.GetNodeReference("fibulaNormalizationTransformNode")
    fibulaSideNodesList = [
      parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel"),
      parameterNode.GetNodeReference("fibulaSurgicalGuidePrototypeModel"),
      self.logicBRP.getFibulaFiducials(),
    ] + createListFromFolderName("Fibula Cylinders Models")
    for node in fibulaSideNodesList:
      self.assertEqual(node.GetTransformNodeID(), fibulaNormalizationTransform.GetID(), node.GetName())

    slicer.app.processEvents()
    self.widgetBRP.ui.fibulaNormalizationTransformButton.checked = False
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "fibulaNormalizationTransform": "False",
    })
    self.assertTrue(np.allclose(slicer.util.arrayFromTransformMatrix(fibulaNormalizationTransform), np.eye(4)))

    self.delayDisplay("TurnOffFibulaNormalizationAfterMakingTheFibulaSurgicalGuide test successful")

  def section_SelectFibulaGuideBasesAndVerifyOnlyTheSelectedOneHasTheFibulaNormalization(self):
    """
    The model selected as fibula guide base is shown with the fibula normalization like the rest of the fibula side,
    and the model that was selected before goes back to its own position
    """
    self.delayDisplay("Starting the SelectFibulaGuideBasesAndVerifyOnlyTheSelectedOneHasTheFibulaNormalization test")

    parameterNode = self.logicBRP.getParameterNode()
    fibulaSurgicalGuideBaseSelector = self.widgetBRP.ui.fibulaSurgicalGuideBaseSelector
    fibulaNormalizationTransform = parameterNode.GetNodeReference("fibulaNormalizationTransformNode")
    self.assertIsNotNone(fibulaNormalizationTransform)
    self.assertIsNone(parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel"))

    userModelsList = []
    for i in range(2):
      sphereSource = vtk.vtkSphereSource()
      sphereSource.Update()
      userModel = slicer.modules.models.logic().AddModel(sphereSource.GetOutput())
      userModel.SetName("userFibulaSurgicalGuideBaseModel%d" % i)
      userModelsList.append(userModel)
    firstUserModel, secondUserModel = userModelsList

    def selectFibulaSurgicalGuideBase(model):
      slicer.app.processEvents()
      fibulaSurgicalGuideBaseSelector.setCurrentNode(model)
      slicer.app.processEvents()
      self.assertEqual(parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel"), model)

    selectFibulaSurgicalGuideBase(firstUserModel)
    self.assertEqual(firstUserModel.GetParentTransformNode(), fibulaNormalizationTransform)
    self.assertIsNone(secondUserModel.GetParentTransformNode())

    selectFibulaSurgicalGuideBase(secondUserModel)
    self.assertEqual(secondUserModel.GetParentTransformNode(), fibulaNormalizationTransform)
    self.assertIsNone(firstUserModel.GetParentTransformNode())

    # the fibula model keeps the normalization after it is not selected anymore, it is part of the fibula side
    fibulaModel = parameterNode.GetNodeReference("fibulaModelNode")
    selectFibulaSurgicalGuideBase(fibulaModel)
    self.assertEqual(fibulaModel.GetParentTransformNode(), fibulaNormalizationTransform)
    self.assertIsNone(secondUserModel.GetParentTransformNode())
    selectFibulaSurgicalGuideBase(firstUserModel)
    self.assertEqual(fibulaModel.GetParentTransformNode(), fibulaNormalizationTransform)
    self.assertEqual(firstUserModel.GetParentTransformNode(), fibulaNormalizationTransform)

    # only the fibula normalization is removed, not a transform that the user set to the selected model
    userTransform = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLLinearTransformNode", "userTransform")
    firstUserModel.SetAndObserveTransformNodeID(userTransform.GetID())
    selectFibulaSurgicalGuideBase(secondUserModel)
    self.assertEqual(firstUserModel.GetParentTransformNode(), userTransform)

    selectFibulaSurgicalGuideBase(None)
    self.assertIsNone(secondUserModel.GetParentTransformNode())

    # deleting the selected model does not select another one
    selectFibulaSurgicalGuideBase(secondUserModel)
    slicer.mrmlScene.RemoveNode(secondUserModel)
    slicer.app.processEvents()
    self.assertIsNone(fibulaSurgicalGuideBaseSelector.currentNode())
    self.assertIsNone(parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel"))
    self.assertEqual(firstUserModel.GetParentTransformNode(), userTransform)

    slicer.mrmlScene.RemoveNode(firstUserModel)
    slicer.mrmlScene.RemoveNode(userTransform)
    slicer.app.processEvents()

    self.delayDisplay("SelectFibulaGuideBasesAndVerifyOnlyTheSelectedOneHasTheFibulaNormalization test successful")

  def section_GenerateFibulaGuideBaseWithAModelChosenByTheUserAndVerifyItIsKept(self):
    """
    The fibula guide base selector accepts any model (e.g. a guide base the user edited elsewhere and loaded back),
    generating the guide base must not delete it, only a guide base generated before is replaced
    """
    self.delayDisplay("Starting the GenerateFibulaGuideBaseWithAModelChosenByTheUserAndVerifyItIsKept test")

    parameterNode = self.logicBRP.getParameterNode()
    sphereSource = vtk.vtkSphereSource()
    sphereSource.Update()
    userFibulaSurgicalGuideBaseModel = slicer.modules.models.logic().AddModel(sphereSource.GetOutput())
    userFibulaSurgicalGuideBaseModel.SetName("userFibulaSurgicalGuideBaseModel")
    numberOfPointsOfUserFibulaSurgicalGuideBase = userFibulaSurgicalGuideBaseModel.GetPolyData().GetNumberOfPoints()

    slicer.app.processEvents()
    self.widgetBRP.ui.fibulaSurgicalGuideBaseSelector.setCurrentNode(userFibulaSurgicalGuideBaseModel)
    slicer.app.processEvents()
    self.assertEqual(
      parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel"),
      userFibulaSurgicalGuideBaseModel
    )

    numberOfModelsBeforeGeneration = slicer.mrmlScene.GetNumberOfNodesByClass("vtkMRMLModelNode")
    slicer.app.processEvents()
    self.widgetBRP.ui.generateFibulaGuidebaseButton.click()
    slicer.app.processEvents()

    # the model chosen by the user is kept untouched and the generated guide base is added and selected instead
    self.assertTrue(slicer.mrmlScene.IsNodePresent(userFibulaSurgicalGuideBaseModel))
    self.assertEqual(
      userFibulaSurgicalGuideBaseModel.GetPolyData().GetNumberOfPoints(),
      numberOfPointsOfUserFibulaSurgicalGuideBase
    )
    self.assertIsNone(userFibulaSurgicalGuideBaseModel.GetAttribute("isGeneratedFibulaSurgicalGuideBase"))
    self.assertEqual(
      slicer.mrmlScene.GetNumberOfNodesByClass("vtkMRMLModelNode"),
      numberOfModelsBeforeGeneration + 1
    )
    generatedFibulaSurgicalGuideBaseModel = parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel")
    self.assertIsNotNone(generatedFibulaSurgicalGuideBaseModel)
    self.assertNotEqual(generatedFibulaSurgicalGuideBaseModel, userFibulaSurgicalGuideBaseModel)
    self.assertEqual(generatedFibulaSurgicalGuideBaseModel.GetAttribute("isGeneratedFibulaSurgicalGuideBase"), "True")
    self.assertEqual(
      generatedFibulaSurgicalGuideBaseModel.GetID(),
      self.widgetBRP.ui.fibulaSurgicalGuideBaseSelector.currentNodeID
    )
    # the fibula normalization goes with the selected guide base
    self.assertEqual(
      generatedFibulaSurgicalGuideBaseModel.GetParentTransformNode(),
      parameterNode.GetNodeReference("fibulaNormalizationTransformNode")
    )
    self.assertIsNone(userFibulaSurgicalGuideBaseModel.GetParentTransformNode())

    # the user model is not part of the plan, section_GenerateFibulaGuideBase replaces the generated guide base
    slicer.mrmlScene.RemoveNode(userFibulaSurgicalGuideBaseModel)
    slicer.app.processEvents()

    self.delayDisplay("GenerateFibulaGuideBaseWithAModelChosenByTheUserAndVerifyItIsKept test successful")

  def section_GenerateFibulaGuideBase(self):
    self.delayDisplay("Starting the GenerateFibulaGuideBase test")

    slicer.app.processEvents()
    self.widgetBRP.ui.fibulaGuidebaseThicknessSpinBox.value = 4.0
    self.widgetBRP.ui.fibulaGuidebaseAngleSpinBox.value = 120.0
    self.widgetBRP.ui.fibulaGuidebaseMarginSpinBox.value = 0.5
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "fibulaGuidebaseThickness_mm": "4.0",
      "fibulaGuidebaseAngle_mm": "120.0",
      "fibulaGuidebaseMargin_mm": "0.5",
    })

    # generating again replaces the guide base generated before instead of accumulating duplicates
    parameterNode = self.logicBRP.getParameterNode()
    previousFibulaSurgicalGuideBaseModel = parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel")
    self.assertIsNotNone(previousFibulaSurgicalGuideBaseModel)
    self.assertEqual(previousFibulaSurgicalGuideBaseModel.GetAttribute("isGeneratedFibulaSurgicalGuideBase"), "True")
    # the selector would select this model when the previous guide base is deleted because it is next to it
    modelNextToPreviousGuideBase = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", "modelNextToPreviousGuideBase")
    numberOfModelsBeforeGeneration = slicer.mrmlScene.GetNumberOfNodesByClass("vtkMRMLModelNode")

    slicer.app.processEvents()
    self.widgetBRP.ui.generateFibulaGuidebaseButton.click()
    slicer.app.processEvents()

    fibulaSurgicalGuideBaseModel = parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel")
    self.assertIsNotNone(fibulaSurgicalGuideBaseModel)
    self.assertFalse(slicer.mrmlScene.IsNodePresent(previousFibulaSurgicalGuideBaseModel))
    self.assertEqual(
      slicer.mrmlScene.GetNumberOfNodesByClass("vtkMRMLModelNode"),
      numberOfModelsBeforeGeneration
    )
    self.assertEqual(fibulaSurgicalGuideBaseModel.GetAttribute("isGeneratedFibulaSurgicalGuideBase"), "True")
    self.assertEqual(
      fibulaSurgicalGuideBaseModel.GetID(),
      self.widgetBRP.ui.fibulaSurgicalGuideBaseSelector.currentNodeID
    )
    # deleting the previous guide base does not give the fibula normalization to another model
    self.assertIsNone(modelNextToPreviousGuideBase.GetParentTransformNode())
    slicer.mrmlScene.RemoveNode(modelNextToPreviousGuideBase)
    self.assertNodeIsInsideFolder(fibulaSurgicalGuideBaseModel, "BoneReconstructionPlanner")

    # fibulaSurgicalGuideBaseModel of TestPlanBRP
    self.assertModelHasVolumeAreaAndBounds(
      fibulaSurgicalGuideBaseModel,
      5806.0821,
      3959.9915,
      [-105.5741, -88.9078, -16.2738, 0.0033, -101.4610, -0.9477]
    )

    self.delayDisplay("GenerateFibulaGuideBase test successful")

  def section_AddFibulaScrewHoles(self):
    self.delayDisplay("Starting the AddFibulaScrewHoles test")

    self.assertParameterNodeHasParameterValues({
      "fibulaScrewHoleCylinderRadius_mm": "1.5",
    })

    fibulaScrewHolesPoints = [
      [-96.80113220214844, -4.2820725440979, -79.77377319335938],
      [-99.53946685791016, -3.1816823482513428, -46.18998336791992],
      [-103.43215942382812, -3.046214818954468, -18.31334114074707],
    ]

    # the user clicks the points over the guide base as it is shown (with the fibula normalization when it is on), so the
    #   fiducials already have the transform of the guide base, otherwise the clicked points would be kept away from it
    parameterNode = self.logicBRP.getParameterNode()
    fibulaSurgicalGuideBaseModel = parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel")
    fibulaFiducialList = self.logicBRP.getFibulaFiducials()
    self.assertEqual(fibulaFiducialList.GetTransformNodeID(), fibulaSurgicalGuideBaseModel.GetTransformNodeID())

    # a cylinder perpendicular to the guide base is created for each point
    for point in fibulaScrewHolesPoints:
      fibulaFiducialList.AddControlPoint(*point)
    interactionNode = slicer.app.applicationLogic().GetInteractionNode()
    interactionNode.SwitchToViewTransformMode()
    slicer.app.processEvents()

    self.assertEqual(
      len(fibulaScrewHolesPoints),
      fibulaFiducialList.GetNumberOfControlPoints()
    )
    self.assertNodeIsInsideFolder(fibulaFiducialList, "BoneReconstructionPlanner")
    self.assertEqual(
      fibulaFiducialList.GetID(),
      self.widgetBRP.ui.fibulaFiducialsPlaceWidget.currentNode().GetID()
    )

    fibulaCylindersList = createListFromFolderName("Fibula Cylinders Models")
    self.assertEqual(
      len(fibulaCylindersList),
      len(fibulaScrewHolesPoints)
    )

    # the cylinders are in the order of their points
    fibulaScrewHoleCylinderRadius = float(parameterNode.GetParameter("fibulaScrewHoleCylinderRadius_mm"))
    for i in range(len(fibulaCylindersList)):
      self.assertScrewHoleCylinderGoesThroughGuideBaseAlongNormalOfModelAtPoint(
        fibulaCylindersList[i],
        fibulaSurgicalGuideBaseModel,
        fibulaSurgicalGuideBaseModel,
        fibulaFiducialList.GetNthControlPointPosition(i),
        fibulaScrewHoleCylinderRadius,
        slicer.FIBULA_VIEW_ID
      )

    # fibula cylinders of TestPlanBRP
    expectedVolumesAreasAndBoundsList = [
      [352.4997, 485.0289, [-118.4198, -75.1825, -19.3346, 10.7705, -82.8462, -76.7014]],
      [352.4997, 485.0289, [-119.277, -79.802, -20.5226, 14.1592, -51.0257, -41.3543]],
      [352.4997, 485.0289, [-124.6637, -82.2006, -18.5756, 12.4831, -22.2395, -14.3872]],
    ]
    self.assertEqual(
      len(fibulaCylindersList),
      len(expectedVolumesAreasAndBoundsList)
    )
    for model, (expectedVolume, expectedArea, expectedBounds) in zip(fibulaCylindersList, expectedVolumesAreasAndBoundsList):
      self.assertModelHasVolumeAreaAndBounds(model, expectedVolume, expectedArea, expectedBounds)

    self.delayDisplay("AddFibulaScrewHoles test successful")

  def section_CreateFibulaSurgicalGuide(self):
    self.delayDisplay("Starting the CreateFibulaSurgicalGuide test")

    self.assertParameterNodeHasParameterValues({
      "booleanOperationsBackend": "kigumi",
    })

    slicer.app.processEvents()
    self.widgetBRP.ui.makeBooleanOperationsToFibulaSurgicalGuideBaseButton.click()
    slicer.app.processEvents()

    parameterNode = self.logicBRP.getParameterNode()
    fibulaSurgicalGuide = parameterNode.GetNodeReference("fibulaSurgicalGuidePrototypeModel")
    self.assertIsNotNone(fibulaSurgicalGuide)
    self.assertEqual(
      fibulaSurgicalGuide.GetName(),
      "FibulaSurgicalGuidePrototype"
    )
    self.assertNodeIsInsideFolder(fibulaSurgicalGuide, "Mandible reconstruction")
    # the guide is shown and its elements are hidden, but the elements parameter is kept
    self.assertParameterNodeHasParameterValues({
      "fibulaSurgicalGuideElementsVisible": "True",
      "fibulaSurgicalGuideVisible": "True",
    })
    self.assertFibulaSurgicalGuideElementsVisibilityAndLockedStateWithGuideVisible(True)
    self.assertFalse(self.widgetBRP.ui.clearanceFitPrintingToleranceSpinBox.enabled)

    # FibulaSurgicalGuidePrototype of TestPlanBRP
    import SampleData
    exampleFibulaSurgicalGuide = SampleData.downloadSample('personalizedFibulaGuide')
    self.assertModelsAreGeometricallyEqual(fibulaSurgicalGuide, exampleFibulaSurgicalGuide)
    slicer.mrmlScene.RemoveNode(exampleFibulaSurgicalGuide)

    # hiding the guide brings back its elements
    slicer.app.processEvents()
    self.widgetBRP.ui.fibulaSurgicalGuideVisibleCheckBox.checked = False
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "fibulaSurgicalGuideElementsVisible": "True",
      "fibulaSurgicalGuideVisible": "False",
    })
    self.assertFibulaSurgicalGuideElementsVisibilityAndLockedStateWithGuideVisible(False)
    self.assertTrue(self.widgetBRP.ui.clearanceFitPrintingToleranceSpinBox.enabled)

    # TestPlanBRP was saved showing the guide with its elements unchecked
    slicer.app.processEvents()
    self.widgetBRP.ui.fibulaSurgicalGuideElementsVisibleCheckBox.checked = False
    self.widgetBRP.ui.fibulaSurgicalGuideVisibleCheckBox.checked = True
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "fibulaSurgicalGuideElementsVisible": "False",
      "fibulaSurgicalGuideVisible": "True",
    })
    self.assertFibulaSurgicalGuideElementsVisibilityAndLockedStateWithGuideVisible(True)
    self.assertFalse(self.widgetBRP.ui.clearanceFitPrintingToleranceSpinBox.enabled)

    self.delayDisplay("CreateFibulaSurgicalGuide test successful")

  def assertFibulaSurgicalGuideElementsVisibilityAndLockedStateWithGuideVisible(self, guideVisible):
    """While the fibula surgical guide is visible its elements are hidden, the widgets that modify them (and the one
    that creates the guide) are disabled and its markups are locked and hidden. The elements checkbox is disabled and shown
    unchecked, but its parameter is kept so the elements come back when the guide is hidden.
    """
    parameterNode = self.logicBRP.getParameterNode()
    ui = self.widgetBRP.ui
    fibulaSurgicalGuideElementsChecked = parameterNode.GetParameter("fibulaSurgicalGuideElementsVisible") == "True"
    fibulaSurgicalGuideElementsVisible = fibulaSurgicalGuideElementsChecked and (not guideVisible)

    fibulaSurgicalGuide = parameterNode.GetNodeReference("fibulaSurgicalGuidePrototypeModel")
    self.assertEqual(bool(fibulaSurgicalGuide.GetDisplayNode().GetVisibility()), guideVisible)
    self.assertEqual(ui.fibulaSurgicalGuideVisibleCheckBox.checked, guideVisible)
    self.assertTrue(ui.fibulaSurgicalGuideVisibleCheckBox.enabled)

    self.assertEqual(ui.fibulaSurgicalGuideElementsVisibleCheckBox.checked, fibulaSurgicalGuideElementsVisible)
    self.assertEqual(ui.fibulaSurgicalGuideElementsVisibleCheckBox.enabled, not guideVisible)
    fibulaSurgicalGuideBase = parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel")
    self.assertEqual(
      bool(fibulaSurgicalGuideBase.GetDisplayNode().GetVisibility()),
      fibulaSurgicalGuideElementsVisible
    )
    for folderName in ["previewMiterBoxes Models", "Fibula Cylinders Models", "fibulaTextLabels Models"]:
      self.assertEqual(
        self.getFolderDisplayVisibility(folderName),
        fibulaSurgicalGuideElementsVisible,
        msg=folderName
      )

    for markupsNode in [self.logicBRP.getFibulaFiducials(), self.logicBRP.getMiterBoxDirectionLine()]:
      self.assertEqual(markupsNode.GetLocked(), guideVisible, msg=markupsNode.GetName())
      self.assertEqual(bool(markupsNode.GetDisplayNode().GetVisibility()), not guideVisible, msg=markupsNode.GetName())

    fibulaSurgicalGuideElementsWidgetsList = [
      ui.securityMarginOfFibulaPiecesFrame,
      ui.miterBoxSlotWidthSpinBox,
      ui.biggerMiterBoxDistanceToFibulaSpinBox,
      ui.miterBoxDirectionLinePlaceWidget,
      ui.fibulaTextLabelsModeComboBox,
      ui.fibulaSurgicalGuideBaseSelector,
      ui.generateFibulaGuidebaseButton,
      ui.fibulaScrewHoleCylinderRadiusSpinBox,
      ui.fibulaFiducialsPlaceWidget,
      ui.makeBooleanOperationsToFibulaSurgicalGuideBaseButton,
    ]
    for widget in fibulaSurgicalGuideElementsWidgetsList:
      self.assertEqual(widget.enabled, not guideVisible, msg=widget.objectName)

  def getFolderDisplayVisibility(self, folderName):
    """Visibility of the folder itself (its children are hidden when it is hidden), as the Data module eye button shows it
    """
    shNode = slicer.mrmlScene.GetSubjectHierarchyNode()
    folderItemID = shNode.GetItemByName(folderName)
    self.assertNotEqual(folderItemID, shNode.GetInvalidItemID(), msg=folderName)
    folderPlugin = slicer.qSlicerSubjectHierarchyPluginHandler().instance().pluginByName("Folder")
    return bool(folderPlugin.getDisplayVisibility(folderItemID))

  def section_CreateSawBoxes(self):
    self.delayDisplay("Starting the CreateSawBoxes test")

    # show the mandible CT for the mandible surgical guide
    mandibleVolume = slicer.util.getNode("CTMandible")
    slicer.app.processEvents()
    self.widgetBRP.ui.scalarVolumeSelector.setCurrentNode(mandibleVolume)
    slicer.app.processEvents()
    parameterNode = self.logicBRP.getParameterNode()
    self.assertEqual(
      parameterNode.GetNodeReferenceID("currentScalarVolume"),
      mandibleVolume.GetID()
    )

    # saw boxes parameters of TestPlanBRP (default ones)
    self.assertParameterNodeHasParameterValues({
      "sawBoxSlotWidth_mm": "1.0",
      "sawBoxSlotLength_mm": "20.0",
      "sawBoxSlotHeight_mm": "15.0",
      "sawBoxSlotWall_mm": "3.0",
      "biggerSawBoxDistanceToMandible_mm": "3.0",
      "sawBoxesGuideType": "Slot",
      "mandibleTextLabelsMode": "Emboss",
      "mandibleTextLabelsDepth_mm": "1.0",
    })

    slicer.app.processEvents()
    self.widgetBRP.ui.createSawBoxesFromFirstAndLastMandiblePlanesButton.click()
    slicer.app.processEvents()

    self.assertParameterNodeHasParameterValues({
      "sawBoxesNeedUpdate": "False",
    })

    sawBoxSlotWidth = float(parameterNode.GetParameter("sawBoxSlotWidth_mm"))
    sawBoxSlotLength = float(parameterNode.GetParameter("sawBoxSlotLength_mm"))
    sawBoxSlotHeight = float(parameterNode.GetParameter("sawBoxSlotHeight_mm"))
    sawBoxSlotWall = float(parameterNode.GetParameter("sawBoxSlotWall_mm"))
    clearanceFitPrintingTolerance = float(parameterNode.GetParameter("clearanceFitPrintingTolerance_mm"))
    biggerSawBoxDistanceToMandible = float(parameterNode.GetParameter("biggerSawBoxDistanceToMandible_mm"))
    mandibleTextLabelsDepth = float(parameterNode.GetParameter("mandibleTextLabelsDepth_mm"))

    # the saw box is the slot of the saw blade, createSawBoxesFromFirstAndLastMandiblePlanes makes it 70mm tall so it goes through its bigger saw box
    sawBoxDimensions = np.array([
      sawBoxSlotLength,
      70.0,
      sawBoxSlotWidth + 2*clearanceFitPrintingTolerance,
    ])
    biggerSawBoxDimensions = np.array([
      sawBoxSlotLength + 2*sawBoxSlotWall,
      sawBoxSlotHeight,
      sawBoxSlotWidth + 2*clearanceFitPrintingTolerance + 2*sawBoxSlotWall,
    ])

    # the resection planes of the segmental mandibulectomy are the first and the last mandible planes,
    #   the mandible plane next to each one is inside the resected segment
    mandiblePlanesList = createListFromFolderName("Mandibular planes")
    resectionPlanesList = [mandiblePlanesList[0], mandiblePlanesList[-1]]
    planesInsideResectedSegmentList = [mandiblePlanesList[1], mandiblePlanesList[-2]]

    # one saw box for each resection plane, the lists are in the order of the resection planes
    sawBoxesList = createListFromFolderName("sawBoxes Models")
    biggerSawBoxesList = createListFromFolderName("biggerSawBoxes Models")
    previewSawBoxesList = createListFromFolderName("previewSawBoxes Models")
    sawBoxesPlanesList = createListFromFolderName("sawBoxes Planes")
    sawBoxesTransformsList = createListFromFolderName("sawBoxes Transforms")
    for nodesList in [sawBoxesList, biggerSawBoxesList, previewSawBoxesList, sawBoxesPlanesList, sawBoxesTransformsList]:
      self.assertEqual(
        len(nodesList),
        len(resectionPlanesList),
        msg=[node.GetName() for node in nodesList]
      )

    mandibleModel = parameterNode.GetNodeReference("mandibleModelNode")
    mandibleCurve = parameterNode.GetNodeReference("mandibleCurve")
    mandibleCurvePlaneNormal = getBestFittingPlaneNormalFromPoints(slicer.util.arrayFromMarkupsCurvePoints(mandibleCurve))
    mandibleCellLocator = vtk.vtkCellLocator()
    mandibleCellLocator.SetDataSet(mandibleModel.GetPolyData())
    mandibleCellLocator.BuildLocator()
    mandibleOBBTree = vtk.vtkOBBTree()
    mandibleOBBTree.SetDataSet(mandibleModel.GetPolyData())
    mandibleOBBTree.BuildLocator()
    mandibleBounds = np.array(mandibleModel.GetPolyData().GetBounds())
    mandibleBoundsDiagonalLength = np.linalg.norm(mandibleBounds[1::2] - mandibleBounds[0::2])

    for i in range(len(resectionPlanesList)):
      sawBox = sawBoxesList[i]
      biggerSawBox = biggerSawBoxesList[i]
      previewSawBox = previewSawBoxesList[i]
      sawBoxPlane = sawBoxesPlanesList[i]
      sawBoxTransform = sawBoxesTransformsList[i]
      self.assertMandiblePlaneIsDefinedByThreePoints(sawBoxPlane)

      # the saw box models are shown in the mandible view, and the bigger saw box also in the red slice because it shows the mandible CT,
      #   they move with their plane: they observe the transform of the plane
      self.assertIsNone(sawBoxTransform.GetParentTransformNode(), msg=sawBoxTransform.GetName())
      for model, expectedViewNodeIDs in [
        (sawBox, {slicer.MANDIBLE_VIEW_ID}),
        (biggerSawBox, {slicer.MANDIBLE_VIEW_ID, slicer.mrmlScene.GetSingletonNode("Red", "vtkMRMLSliceNode").GetID()}),
        (previewSawBox, {slicer.MANDIBLE_VIEW_ID}),
      ]:
        self.assertEqual(
          model.GetTransformNodeID(),
          sawBoxTransform.GetID(),
          msg=model.GetName()
        )
        self.assertEqual(
          set(model.GetDisplayNode().GetViewNodeIDs()),
          expectedViewNodeIDs,
          msg=model.GetName()
        )

      # closed surfaces, the slot goes through the preview saw box
      for model in [sawBox, biggerSawBox]:
        self.assertModelIsClosedSurfaceWithEulerCharacteristic(model, 2)
      self.assertModelIsClosedSurfaceWithEulerCharacteristic(previewSawBox, 0)
      expectedVolumesList = [
        (sawBox, np.prod(sawBoxDimensions)),
        (biggerSawBox, np.prod(biggerSawBoxDimensions)),
        (previewSawBox, np.prod(biggerSawBoxDimensions) - sawBoxSlotLength*sawBoxSlotHeight*sawBoxDimensions[2]),
      ]
      for model, expectedVolume in expectedVolumesList:
        volume, area, bounds = getVolumeAreaAndBoundsOfModel(model)
        self.assertTrue(
          np.isclose(volume, expectedVolume, rtol=1e-5),
          msg=f"{model.GetName()} volume {volume:.4f} expected {expectedVolume:.4f}"
        )

      self.assertSawBoxPlaneIsOverResectionPlaneOnResectedSide(sawBoxPlane, resectionPlanesList[i], planesInsideResectedSegmentList[i], sawBoxSlotWidth)
      self.assertSawBoxModelsAreCenteredOnSawBoxPlaneWithDimensions(
        sawBoxPlane,
        sawBoxTransform,
        [(sawBox, sawBoxDimensions), (biggerSawBox, biggerSawBoxDimensions), (previewSawBox, biggerSawBoxDimensions)]
      )

      # the saw box Y axis is parallel to the plane of the mandible curve and points out of the mandible,
      #   the bottom face of the bigger saw box is biggerSawBoxDistanceToMandible along Y from the mandible:
      #   the contact point (the bottom face center moved back by biggerSawBoxDistanceToMandible along Y, over the resection plane)
      #   is a point of the mandible surface and there is no mandible after it along Y
      sawBoxPlaneAxes, sawBoxPlaneOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(self.getControlPointsOfMandiblePlane(sawBoxPlane))
      self.assertAlmostEqual(
        np.dot(sawBoxPlaneAxes[:,1], mandibleCurvePlaneNormal),
        0.0,
        delta=1e-6,
        msg=f"{sawBoxPlane.GetName()} Y axis {sawBoxPlaneAxes[:,1].tolist()} mandible curve plane normal {mandibleCurvePlaneNormal.tolist()}"
      )
      resectionPlaneAxes, resectionPlaneOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(self.getControlPointsOfMandiblePlane(resectionPlanesList[i]))
      contactPoint = sawBoxPlaneOrigin - (biggerSawBoxDimensions[1]/2 + biggerSawBoxDistanceToMandible)*sawBoxPlaneAxes[:,1]
      contactPoint = contactPoint - np.dot(contactPoint - resectionPlaneOrigin, resectionPlaneAxes[:,2])*resectionPlaneAxes[:,2]
      closestMandiblePoint = np.zeros(3)
      closestMandibleCellId = vtk.reference(0)
      closestMandibleSubId = vtk.reference(0)
      squaredDistanceToMandible = vtk.reference(0.0)
      mandibleCellLocator.FindClosestPoint(contactPoint, closestMandiblePoint, closestMandibleCellId, closestMandibleSubId, squaredDistanceToMandible)
      self.assertLess(
        np.sqrt(squaredDistanceToMandible.get()),
        1e-3,
        msg=f"{biggerSawBox.GetName()} contact point {contactPoint.tolist()} is {np.sqrt(squaredDistanceToMandible.get()):.4f} from the mandible"
      )
      intersectionPoints = vtk.vtkPoints()
      mandibleOBBTree.IntersectWithLine(
        contactPoint + 1e-3*sawBoxPlaneAxes[:,1],
        contactPoint + mandibleBoundsDiagonalLength*sawBoxPlaneAxes[:,1],
        intersectionPoints,
        None
      )
      self.assertEqual(
        intersectionPoints.GetNumberOfPoints(),
        0,
        msg=f"{biggerSawBox.GetName()} Y axis from the contact point {contactPoint.tolist()} crosses the mandible at " +
          f"{[np.dot(np.array(intersectionPoints.GetPoint(j)) - contactPoint, sawBoxPlaneAxes[:,1]) for j in range(intersectionPoints.GetNumberOfPoints())]} mm"
      )

    # each saw box has the laterality label of its side over the face of its bigger saw box that looks to that side
    #   (the patient's right is +X in RAS): "R" over the saw box of the right resection plane and "L" over the left one
    sawBoxTextLabelsList = createListFromFolderName("sawBoxTextLabels Models")
    self.assertEqual(
      len(sawBoxTextLabelsList),
      len(resectionPlanesList),
      msg=[textLabel.GetName() for textLabel in sawBoxTextLabelsList]
    )
    # index of plane most to the right (largest X coordinate)
    rightResectionPlaneIndex = int(np.argmax([resectionPlane.GetNthControlPointPosition(0)[0] for resectionPlane in resectionPlanesList]))
    sawBoxTextLabelOfResectionPlaneList = []
    sideDirectionOfResectionPlaneList = []
    for i in range(len(resectionPlanesList)):
      if i == rightResectionPlaneIndex:
        text = "R"
        sideDirection = np.array([1.0, 0.0, 0.0])
        expectedEulerCharacteristic = 0 # the R has a hole
      else:
        text = "L"
        sideDirection = np.array([-1.0, 0.0, 0.0])
        expectedEulerCharacteristic = 2
      # the label moves with its saw box plane: it observes the transform of the plane
      sawBoxTextLabelsOfSawBoxList = [
        textLabel for textLabel in sawBoxTextLabelsList
        if textLabel.GetTransformNodeID() == sawBoxesTransformsList[i].GetID()
      ]
      self.assertEqual(
        len(sawBoxTextLabelsOfSawBoxList),
        1,
        msg=f"text labels observing {sawBoxesTransformsList[i].GetName()}: {[textLabel.GetName() for textLabel in sawBoxTextLabelsOfSawBoxList]}"
      )
      sawBoxTextLabel = sawBoxTextLabelsOfSawBoxList[0]
      sawBoxTextLabelOfResectionPlaneList.append(sawBoxTextLabel)
      sideDirectionOfResectionPlaneList.append(sideDirection)
      self.assertEqual(
        set(sawBoxTextLabel.GetDisplayNode().GetViewNodeIDs()),
        {slicer.MANDIBLE_VIEW_ID},
        msg=sawBoxTextLabel.GetName()
      )
      self.assertModelIsClosedSurfaceWithEulerCharacteristic(sawBoxTextLabel, expectedEulerCharacteristic)
      self.assertTextLabelIsEmbossedOnBiggerSawBoxFaceLookingToSide(
        sawBoxTextLabel,
        sawBoxesPlanesList[i],
        biggerSawBoxDimensions,
        sideDirection,
        mandibleTextLabelsDepth
      )
      self.assertTextLabelIsUprightOnBiggerSawBoxFaceLookingToSide(
        sawBoxTextLabel,
        text,
        sawBoxesPlanesList[i],
        biggerSawBoxDimensions,
        sideDirection
      )

    # move the saw boxes inside their cut planes to their TestPlanBRP position
    sawBoxesPlanesPoints = [
      [
        [41.740839374516995, 81.88722654659472, -58.29159947692982],
        [20.6508065921236, 88.9261222352835, -13.506954064452463],
        [81.99505952230638, 107.51397332494618, -43.362848361999],
      ],
      [
        [-25.53522701764169, 104.92003590875116, -79.10475848016888],
        [-12.318084763622997, 107.61361804853362, -30.958608417123592],
        [-66.58764909944618, 131.739030359017, -69.33540958200865],
      ],
    ]
    self.assertEqual(
      len(sawBoxesPlanesList),
      len(sawBoxesPlanesPoints)
    )
    for sawBoxPlane, sawBoxPlanePoints in zip(sawBoxesPlanesList, sawBoxesPlanesPoints):
      wasModified = sawBoxPlane.StartModify()
      for j in range(3):
        sawBoxPlane.SetNthControlPointPosition(j, sawBoxPlanePoints[j])
      sawBoxPlane.EndModify(wasModified)
    slicer.app.processEvents()

    # the saw box planes stay over their resection planes (their handles only translate along X and Y and rotate around Z),
    #   and the saw box models and the labels follow their planes
    for i in range(len(resectionPlanesList)):
      self.assertSawBoxPlaneIsOverResectionPlaneOnResectedSide(sawBoxesPlanesList[i], resectionPlanesList[i], planesInsideResectedSegmentList[i], sawBoxSlotWidth)
      self.assertSawBoxModelsAreCenteredOnSawBoxPlaneWithDimensions(
        sawBoxesPlanesList[i],
        sawBoxesTransformsList[i],
        [(sawBoxesList[i], sawBoxDimensions), (biggerSawBoxesList[i], biggerSawBoxDimensions), (previewSawBoxesList[i], biggerSawBoxDimensions)]
      )
      self.assertTextLabelIsEmbossedOnBiggerSawBoxFaceLookingToSide(
        sawBoxTextLabelOfResectionPlaneList[i],
        sawBoxesPlanesList[i],
        biggerSawBoxDimensions,
        sideDirectionOfResectionPlaneList[i],
        mandibleTextLabelsDepth
      )

    self.delayDisplay("CreateSawBoxes test successful")

  def section_MoveSawBoxesOverTheirPlanes(self):
    self.delayDisplay("Starting the MoveSawBoxesOverTheirPlanes test")

    parameterNode = self.logicBRP.getParameterNode()
    sawBoxSlotWidth = float(parameterNode.GetParameter("sawBoxSlotWidth_mm"))
    sawBoxSlotLength = float(parameterNode.GetParameter("sawBoxSlotLength_mm"))
    sawBoxSlotHeight = float(parameterNode.GetParameter("sawBoxSlotHeight_mm"))
    sawBoxSlotWall = float(parameterNode.GetParameter("sawBoxSlotWall_mm"))
    clearanceFitPrintingTolerance = float(parameterNode.GetParameter("clearanceFitPrintingTolerance_mm"))
    sawBoxDimensions = np.array([
      sawBoxSlotLength,
      70.0,
      sawBoxSlotWidth + 2*clearanceFitPrintingTolerance,
    ])
    biggerSawBoxDimensions = np.array([
      sawBoxSlotLength + 2*sawBoxSlotWall,
      sawBoxSlotHeight,
      sawBoxSlotWidth + 2*clearanceFitPrintingTolerance + 2*sawBoxSlotWall,
    ])

    mandiblePlanesList = createListFromFolderName("Mandibular planes")
    resectionPlanesList = [mandiblePlanesList[0], mandiblePlanesList[-1]]
    planesInsideResectedSegmentList = [mandiblePlanesList[1], mandiblePlanesList[-2]]
    sawBoxesList = createListFromFolderName("sawBoxes Models")
    biggerSawBoxesList = createListFromFolderName("biggerSawBoxes Models")
    previewSawBoxesList = createListFromFolderName("previewSawBoxes Models")
    sawBoxesPlanesList = createListFromFolderName("sawBoxes Planes")
    sawBoxesTransformsList = createListFromFolderName("sawBoxes Transforms")
    sawBoxTextLabelsList = createListFromFolderName("sawBoxTextLabels Models")

    # the saw boxes can only move over their planes: their handles only translate along X and Y and rotate around Z.
    #   These mouse interactions of Slicer also move the plane along Z or tilt it, each movement below changes the plane
    #   node as the interaction does and only the movement inside the saw box plane must be kept:
    #   - middle-button drag of the plane translates its control points along the view plane
    #   - shift + left-button drag of the plane translates it with its ObjectToBase matrix
    #   - left-button drag of a control point moves only that point
    #   The movement is given in the axes of the saw box plane before the movement
    movementsList = [
      ("middle-button drag along X, Y and Z", np.array([3.0, 2.0, 5.0])),
      ("middle-button drag along Z", np.array([0.0, 0.0, 5.0])),
      ("shift + left-button drag along X, Y and Z", np.array([-1.0, 4.0, -6.0])),
      ("left-button drag of control point 2 along Z", np.array([0.0, 0.0, 5.0])),
      ("left-button drag of control point 1 along Z", np.array([0.0, 0.0, 5.0])),
      ("translation handles along X and Y", np.array([-2.0, -6.0, 0.0])),
    ]

    for i in range(len(resectionPlanesList)):
      sawBoxPlane = sawBoxesPlanesList[i]
      sawBoxTransform = sawBoxesTransformsList[i]
      modelsAndDimensionsList = [
        (sawBoxesList[i], sawBoxDimensions),
        (biggerSawBoxesList[i], biggerSawBoxDimensions),
        (previewSawBoxesList[i], biggerSawBoxDimensions),
      ]
      sawBoxPlanePointsBeforeMovements = self.getControlPointsOfMandiblePlane(sawBoxPlane)
      sawBoxTransformMatrixBeforeMovements = slicer.util.arrayFromTransformMatrix(sawBoxTransform, toWorld=True)

      # every movement keeps the saw box inside the plane defined by the normal and origin of its saw box plane when it was created
      #   (not only the plane before each movement): the saw box models and its text label, that follow the saw box transform,
      #   keep the distance of each of their points to that plane
      sawBoxTextLabelsOfSawBoxList = [
        textLabel for textLabel in sawBoxTextLabelsList
        if textLabel.GetTransformNodeID() == sawBoxTransform.GetID()
      ]
      self.assertEqual(
        len(sawBoxTextLabelsOfSawBoxList),
        1,
        msg=f"text labels observing {sawBoxTransform.GetName()}: {[textLabel.GetName() for textLabel in sawBoxTextLabelsOfSawBoxList]}"
      )
      sawBoxPlaneAxesWhenCreated, sawBoxPlaneOriginWhenCreated = self.getAxesAndOriginOfPlaneFromControlPoints(sawBoxPlanePointsBeforeMovements)
      sawBoxPlaneNormalWhenCreated = sawBoxPlaneAxesWhenCreated[:,2]
      modelsFollowingSawBoxTransformList = [model for model, dimensions in modelsAndDimensionsList] + sawBoxTextLabelsOfSawBoxList
      distancesToPlaneWhenCreatedOfModelsPointsList = [
        self.getDistancesToPlaneWithNormalAndOriginOfModelPoints(model, sawBoxPlaneNormalWhenCreated, sawBoxPlaneOriginWhenCreated)
        for model in modelsFollowingSawBoxTransformList
      ]

      for movementName, movementAlongSawBoxPlaneAxes in movementsList:
        sawBoxPlaneAxes, sawBoxPlaneOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(self.getControlPointsOfMandiblePlane(sawBoxPlane))
        movement = sawBoxPlaneAxes @ movementAlongSawBoxPlaneAxes
        if movementName.startswith("middle-button drag"):
          self.translateSawBoxPlaneAsMiddleButtonDragDoes(sawBoxPlane, movement)
        elif movementName.startswith("shift + left-button drag"):
          self.translateSawBoxPlaneAsShiftLeftButtonDragDoes(sawBoxPlane, movement)
        elif movementName.startswith("left-button drag of control point 2"):
          self.moveControlPointOfSawBoxPlaneAsLeftButtonDragDoes(sawBoxPlane, 2, movement)
        elif movementName.startswith("left-button drag of control point 1"):
          self.moveControlPointOfSawBoxPlaneAsLeftButtonDragDoes(sawBoxPlane, 1, movement)
        elif movementName.startswith("translation handles"):
          self.translateMandiblePlaneWithInteractionHandles(sawBoxPlane, sawBoxPlaneOrigin + movement)

        # the movement along Z is removed and the movement along X and Y is kept,
        #   the control points (point 0 is the origin) don't move along Z so the plane doesn't tilt
        expectedOrigin = sawBoxPlaneOrigin + sawBoxPlaneAxes[:,:2] @ movementAlongSawBoxPlaneAxes[:2]
        self.assertSawBoxPlaneHasAxesAndOrigin(sawBoxPlane, sawBoxPlaneAxes, expectedOrigin, movementName)
        self.assertSawBoxPlaneIsOverResectionPlaneOnResectedSide(sawBoxPlane, resectionPlanesList[i], planesInsideResectedSegmentList[i], sawBoxSlotWidth)
        self.assertSawBoxModelsAreCenteredOnSawBoxPlaneWithDimensions(sawBoxPlane, sawBoxTransform, modelsAndDimensionsList)
        self.assertSawBoxIsInsidePlaneWithNormalAndOrigin(
          sawBoxPlane,
          sawBoxTransform,
          modelsFollowingSawBoxTransformList,
          distancesToPlaneWhenCreatedOfModelsPointsList,
          sawBoxPlaneNormalWhenCreated,
          sawBoxPlaneOriginWhenCreated,
          movementName
        )

      # the rotation handle around Z still works
      sawBoxPlaneAxes, sawBoxPlaneOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(self.getControlPointsOfMandiblePlane(sawBoxPlane))
      rotationAngleRadians = vtk.vtkMath.RadiansFromDegrees(30.0)
      rotationTransform = vtk.vtkTransform()
      rotationTransform.PostMultiply()
      rotationTransform.Translate((-sawBoxPlaneOrigin).tolist())
      rotationTransform.RotateWXYZ(30.0, sawBoxPlaneAxes[:,2].tolist())
      rotationTransform.Translate(sawBoxPlaneOrigin.tolist())
      self.moveMandiblePlaneWithInteractionHandle(sawBoxPlane, rotationTransform)
      expectedAxes = np.column_stack([
        np.cos(rotationAngleRadians)*sawBoxPlaneAxes[:,0] + np.sin(rotationAngleRadians)*sawBoxPlaneAxes[:,1],
        -np.sin(rotationAngleRadians)*sawBoxPlaneAxes[:,0] + np.cos(rotationAngleRadians)*sawBoxPlaneAxes[:,1],
        sawBoxPlaneAxes[:,2],
      ])
      self.assertSawBoxPlaneHasAxesAndOrigin(sawBoxPlane, expectedAxes, sawBoxPlaneOrigin, "rotation handle around Z")
      self.assertSawBoxPlaneIsOverResectionPlaneOnResectedSide(sawBoxPlane, resectionPlanesList[i], planesInsideResectedSegmentList[i], sawBoxSlotWidth)
      self.assertSawBoxModelsAreCenteredOnSawBoxPlaneWithDimensions(sawBoxPlane, sawBoxTransform, modelsAndDimensionsList)
      self.assertSawBoxIsInsidePlaneWithNormalAndOrigin(
        sawBoxPlane,
        sawBoxTransform,
        modelsFollowingSawBoxTransformList,
        distancesToPlaneWhenCreatedOfModelsPointsList,
        sawBoxPlaneNormalWhenCreated,
        sawBoxPlaneOriginWhenCreated,
        "rotation handle around Z"
      )

      # put the saw box back where it was so the next sections get the TestPlanBRP saw boxes
      wasModified = sawBoxPlane.StartModify()
      for j in range(3):
        sawBoxPlane.SetNthControlPointPosition(j, sawBoxPlanePointsBeforeMovements[j])
      sawBoxPlane.EndModify(wasModified)
      slicer.app.processEvents()
      sawBoxTransformMatrix = slicer.util.arrayFromTransformMatrix(sawBoxTransform, toWorld=True)
      self.assertTrue(
        np.allclose(sawBoxTransformMatrix, sawBoxTransformMatrixBeforeMovements, atol=1e-9),
        msg=f"{sawBoxTransform.GetName()} {sawBoxTransformMatrix.tolist()} before the movements {sawBoxTransformMatrixBeforeMovements.tolist()}"
      )

    self.delayDisplay("MoveSawBoxesOverTheirPlanes test successful")

  def section_CreateMandibleGuideBasesFromCurves(self):
    self.delayDisplay("Starting the CreateMandibleGuideBasesFromCurves test")

    slicer.app.processEvents()
    self.widgetBRP.ui.useMandibleGuideBasesFromCurvesCheckBox.checked = True
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "useMandibleGuideBasesFromCurves": "True",
      "mandibleGuidebaseThickness_mm": "4.0",
      "mandibleGuidebaseMargin_mm": "0.3",
      "mandibleGuideBasesDomain": "Voxels",
    })

    leftSideMandibleGuideBaseCurvePoints = [
      [-18.76785659790039, 98.6606216430664, -77.97579956054688],
      [-15.944913864135742, 97.193115234375, -73.44181823730469],
      [-24.895193099975586, 94.31151580810547, -76.98101806640625],
      [-20.633953094482425, 96.13446044921876, -84.90292358398438],
    ]
    rightSideMandibleGuideBaseCurvePoints = [
      [41.02055740356445, 67.37428283691406, -65.9588394165039],
      [38.337276458740234, 66.54925537109375, -57.59656524658203],
      [34.85908508300781, 71.0242691040039, -57.73741912841797],
      [38.1411018371582, 74.52709197998047, -64.6688232421875],
    ]

    # the guide bases cover the mandible surface inside each closed curve, guide base thickness thick
    #   and guide base margin away from the bone, and their rims follow the curves
    leftSideMandibleGuideBaseCurve = self.logicBRP.getLeftSideMandibleGuideBaseCurve()
    for point in leftSideMandibleGuideBaseCurvePoints:
      leftSideMandibleGuideBaseCurve.AddControlPoint(*point)
    rightSideMandibleGuideBaseCurve = self.logicBRP.getRightSideMandibleGuideBaseCurve()
    for point in rightSideMandibleGuideBaseCurvePoints:
      rightSideMandibleGuideBaseCurve.AddControlPoint(*point)
    interactionNode = slicer.app.applicationLogic().GetInteractionNode()
    interactionNode.SwitchToViewTransformMode()
    slicer.app.processEvents()

    self.assertEqual(
      len(leftSideMandibleGuideBaseCurvePoints),
      leftSideMandibleGuideBaseCurve.GetNumberOfControlPoints()
    )
    self.assertEqual(
      len(rightSideMandibleGuideBaseCurvePoints),
      rightSideMandibleGuideBaseCurve.GetNumberOfControlPoints()
    )
    self.assertNodeIsInsideFolder(leftSideMandibleGuideBaseCurve, "BoneReconstructionPlanner")
    self.assertNodeIsInsideFolder(rightSideMandibleGuideBaseCurve, "BoneReconstructionPlanner")
    self.assertEqual(
      leftSideMandibleGuideBaseCurve.GetID(),
      self.widgetBRP.ui.leftSideMandibleGuideBaseCurvePlaceWidget.currentNode().GetID()
    )
    self.assertEqual(
      rightSideMandibleGuideBaseCurve.GetID(),
      self.widgetBRP.ui.rightSideMandibleGuideBaseCurvePlaceWidget.currentNode().GetID()
    )

    # mandible guide bases of TestPlanBRP as {domain: {model reference role: (volume, area, bounds)}}
    #   "Voxels" computes them in labelmap domain, "Triangles" extrudes the enclosed mandible surface
    expectedGuideBasesByDomain = {
      "Voxels": {
        "leftSideMandibleGuideBaseModel": (
          285.4942, 272.2933, [-26.3657, -15.4882, 93.4067, 101.3192, -84.6881, -72.5476]
        ),
        "rightSideMandibleGuideBaseModel": (
          370.9365, 319.6118, [35.0544, 44.7680, 66.5913, 76.9723, -66.9626, -54.5807]
        ),
        "bothSidesMandibleGuideBaseModel": (
          656.4308, 591.9051, [-26.3657, 44.7680, 66.5913, 101.3192, -84.6881, -54.5807]
        ),
      },
      "Triangles": {
        "leftSideMandibleGuideBaseModel": (
          214.6802, 272.3743, [-25.8097, -15.3982, 93.0585, 101.4784, -85.0455, -72.2309]
        ),
        "rightSideMandibleGuideBaseModel": (
          336.5020, 337.9618, [34.8597, 44.4189, 66.3528, 77.3131, -66.8327, -54.2666]
        ),
        "bothSidesMandibleGuideBaseModel": (
          551.1822, 610.3361, [-25.8097, 44.4189, 66.3528, 101.4784, -85.0455, -54.2666]
        ),
      },
    }
    parameterNode = self.logicBRP.getParameterNode()
    # ends on the default domain, the later sections use its guide bases
    for mandibleGuideBasesDomain in ["Voxels", "Triangles", "Voxels"]:
      if self.widgetBRP.ui.mandibleGuideBasesDomainComboBox.currentText != mandibleGuideBasesDomain:
        self.widgetBRP.ui.mandibleGuideBasesDomainComboBox.currentText = mandibleGuideBasesDomain
        # the guide bases are updated when the timer started by the combobox times out
        self.assertTrue(self.logicBRP.updateMandibleGuideBasesTimer.isActive())
        while self.logicBRP.updateMandibleGuideBasesTimer.isActive():
          slicer.app.processEvents()
      self.assertEqual(parameterNode.GetParameter("mandibleGuideBasesDomain"), mandibleGuideBasesDomain)

      for modelReferenceRole, (expectedVolume, expectedArea, expectedBounds) in expectedGuideBasesByDomain[mandibleGuideBasesDomain].items():
        guideBaseModel = parameterNode.GetNodeReference(modelReferenceRole)
        self.assertIsNotNone(guideBaseModel, msg=modelReferenceRole)
        self.assertModelHasVolumeAreaAndBounds(guideBaseModel, expectedVolume, expectedArea, expectedBounds)
      if mandibleGuideBasesDomain == "Voxels":
        # the guide bases are computed in labelmap domain, so they are closed and the boolean operations accept them
        self.assertModelIsClosedSurfaceWithEulerCharacteristic(parameterNode.GetNodeReference("leftSideMandibleGuideBaseModel"), 2)
        self.assertModelIsClosedSurfaceWithEulerCharacteristic(parameterNode.GetNodeReference("rightSideMandibleGuideBaseModel"), 2)

    self.delayDisplay("CreateMandibleGuideBasesFromCurves test successful")

  def section_AddMandibleBridge(self):
    self.delayDisplay("Starting the AddMandibleBridge test")

    self.assertParameterNodeHasParameterValues({
      "mandibleBridgeRadius_mm": "3.0",
    })

    mandibleBridgeCurvePoints = [
      [45.18038284891739, 80.50115984324941, -68.80426025390625],
      [41.96454688677228, 98.67063302936928, -68.80426025390625],
      [34.71068134010402, 114.3398037362694, -68.80426025390625],
      [20.5140971810942, 126.0706653834512, -68.80426025390625],
      [4.001228238245929, 127.49032379935215, -68.80426025390625],
      [-9.89648046478473, 122.33472218371176, -68.80426025390625],
      [-19.08690073614372, 113.06958304835798, -68.80426025390625],
      [-23.868908031810193, 106.04600983284786, -68.80426025390625],
    ]

    # the bridge joins both mandible guide bases
    mandibleBridgeCurve = self.logicBRP.getMandibleBridgeCurve()
    for point in mandibleBridgeCurvePoints:
      mandibleBridgeCurve.AddControlPoint(*point)
    interactionNode = slicer.app.applicationLogic().GetInteractionNode()
    interactionNode.SwitchToViewTransformMode()
    slicer.app.processEvents()

    self.assertEqual(
      len(mandibleBridgeCurvePoints),
      mandibleBridgeCurve.GetNumberOfControlPoints()
    )
    self.assertNodeIsInsideFolder(mandibleBridgeCurve, "BoneReconstructionPlanner")
    self.assertEqual(
      mandibleBridgeCurve.GetID(),
      self.widgetBRP.ui.mandibleBridgeCurvePlaceWidget.currentNode().GetID()
    )

    parameterNode = self.logicBRP.getParameterNode()
    mandibleBridgeTube = parameterNode.GetNodeReference("mandibleBridgeTube")
    self.assertIsNotNone(mandibleBridgeTube)
    self.assertNodeIsInsideFolder(mandibleBridgeTube, "Mandible reconstruction")

    # mandibleBridgeTube of TestPlanBRP
    self.assertModelHasVolumeAreaAndBounds(
      mandibleBridgeTube,
      2742.0418,
      2030.4229,
      [-26.4025, 48.1503, 80.0777, 131.0776, -71.8043, -65.8043]
    )

    self.delayDisplay("AddMandibleBridge test successful")

  def section_AddMandibleScrewHoles(self):
    self.delayDisplay("Starting the AddMandibleScrewHoles test")

    self.assertParameterNodeHasParameterValues({
      "mandibleScrewHoleCylinderRadius_mm": "1.5",
    })

    mandibleScrewHolesPoints = [
      [42.213417053222656, 71.67859649658203, -59.11856842041016],
      [-25.22905921936035, 98.1306381225586, -78.51023864746094],
    ]

    # a cylinder perpendicular to the mandible is created for each point
    mandibleFiducialList = self.logicBRP.getMandibleFiducials()
    for point in mandibleScrewHolesPoints:
      mandibleFiducialList.AddControlPoint(*point)
    interactionNode = slicer.app.applicationLogic().GetInteractionNode()
    interactionNode.SwitchToViewTransformMode()
    slicer.app.processEvents()

    self.assertEqual(
      len(mandibleScrewHolesPoints),
      mandibleFiducialList.GetNumberOfControlPoints()
    )
    self.assertNodeIsInsideFolder(mandibleFiducialList, "BoneReconstructionPlanner")
    self.assertEqual(
      mandibleFiducialList.GetID(),
      self.widgetBRP.ui.mandibleFiducialsPlaceWidget.currentNode().GetID()
    )

    mandibleCylindersList = createListFromFolderName("Mandible Cylinders Models")
    self.assertEqual(
      len(mandibleCylindersList),
      len(mandibleScrewHolesPoints)
    )

    # the guide bases from curves leave mandibleSurgicalGuideBaseModel empty, so the cylinders read the normal of the mandible
    #   (not decimated, because useNonDecimatedModelsForPreview is True) and the screw holes go through bothSidesMandibleGuideBaseModel
    self.assertParameterNodeHasParameterValues({
      "useMandibleGuideBasesFromCurves": "True",
      "useNonDecimatedModelsForPreview": "True",
    })
    parameterNode = self.logicBRP.getParameterNode()
    self.assertIsNone(parameterNode.GetNodeReference("mandibleSurgicalGuideBaseModel"))
    mandibleModel = parameterNode.GetNodeReference("mandibleModelNode")
    bothSidesMandibleGuideBaseModel = parameterNode.GetNodeReference("bothSidesMandibleGuideBaseModel")
    mandibleScrewHoleCylinderRadius = float(parameterNode.GetParameter("mandibleScrewHoleCylinderRadius_mm"))

    # the cylinders are in the order of their points
    for i in range(len(mandibleCylindersList)):
      self.assertScrewHoleCylinderGoesThroughGuideBaseAlongNormalOfModelAtPoint(
        mandibleCylindersList[i],
        bothSidesMandibleGuideBaseModel,
        mandibleModel,
        mandibleFiducialList.GetNthControlPointPosition(i),
        mandibleScrewHoleCylinderRadius,
        slicer.MANDIBLE_VIEW_ID
      )

    # mandible cylinders of TestPlanBRP
    expectedVolumesAreasAndBoundsList = [
      [352.4997, 485.0289, [26.9197, 57.5071, 52.0293, 91.3279, -69.4429, -48.7942]],
      [352.4998, 485.0289, [-46.8728, -3.5853, 83.6332, 112.6281, -84.1037, -72.9168]],
    ]
    self.assertEqual(
      len(mandibleCylindersList),
      len(expectedVolumesAreasAndBoundsList)
    )
    for model, (expectedVolume, expectedArea, expectedBounds) in zip(mandibleCylindersList, expectedVolumesAreasAndBoundsList):
      self.assertModelHasVolumeAreaAndBounds(model, expectedVolume, expectedArea, expectedBounds)

    self.delayDisplay("AddMandibleScrewHoles test successful")

  def section_CreateMandibleSurgicalGuide(self):
    self.delayDisplay("Starting the CreateMandibleSurgicalGuide test")

    slicer.app.processEvents()
    self.widgetBRP.ui.makeBooleanOperationsToMandibleSurgicalGuideBaseButton.click()
    slicer.app.processEvents()

    parameterNode = self.logicBRP.getParameterNode()
    mandibleSurgicalGuide = parameterNode.GetNodeReference("mandibleSurgicalGuidePrototypeModel")
    self.assertIsNotNone(mandibleSurgicalGuide)
    self.assertEqual(
      mandibleSurgicalGuide.GetName(),
      "MandibleSurgicalGuidePrototype"
    )
    self.assertNodeIsInsideFolder(mandibleSurgicalGuide, "Mandible reconstruction")
    # the guide is shown and its elements are hidden, but the elements parameter is kept
    self.assertParameterNodeHasParameterValues({
      "mandibleSurgicalGuideElementsVisible": "True",
      "mandibleSurgicalGuideVisible": "True",
    })
    self.assertMandibleSurgicalGuideElementsVisibilityAndLockedStateWithGuideVisible(True)
    self.assertFalse(self.widgetBRP.ui.clearanceFitPrintingToleranceSpinBox.enabled)

    # MandibleSurgicalGuidePrototype of TestPlanBRP
    import SampleData
    exampleMandibleSurgicalGuide = SampleData.downloadSample('personalizedMandibleGuide')
    self.assertModelsAreGeometricallyEqual(mandibleSurgicalGuide, exampleMandibleSurgicalGuide)
    slicer.mrmlScene.RemoveNode(exampleMandibleSurgicalGuide)

    # TestPlanBRP was saved showing the guide elements instead of the guide,
    #   hiding the guide brings back its elements
    slicer.app.processEvents()
    self.widgetBRP.ui.mandibleSurgicalGuideVisibleCheckBox.checked = False
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "mandibleSurgicalGuideElementsVisible": "True",
      "mandibleSurgicalGuideVisible": "False",
    })
    self.assertFalse(mandibleSurgicalGuide.GetDisplayNode().GetVisibility())
    self.assertMandibleSurgicalGuideElementsVisibilityAndLockedStateWithGuideVisible(False)
    # the fibula surgical guide is still visible
    self.assertFalse(self.widgetBRP.ui.clearanceFitPrintingToleranceSpinBox.enabled)

    self.delayDisplay("CreateMandibleSurgicalGuide test successful")

  def assertMandibleSurgicalGuideElementsVisibilityAndLockedStateWithGuideVisible(self, guideVisible):
    """While the mandible surgical guide is visible its elements are hidden, the widgets that modify them (and the one
    that creates the guide) are disabled and its markups are locked and hidden (the sawBoxes planes with their folder).
    The elements checkbox is disabled and shown unchecked, but its parameter is kept so the elements come back when
    the guide is hidden.
    """
    parameterNode = self.logicBRP.getParameterNode()
    ui = self.widgetBRP.ui
    mandibleSurgicalGuideElementsChecked = parameterNode.GetParameter("mandibleSurgicalGuideElementsVisible") == "True"
    mandibleSurgicalGuideElementsVisible = mandibleSurgicalGuideElementsChecked and (not guideVisible)

    mandibleSurgicalGuide = parameterNode.GetNodeReference("mandibleSurgicalGuidePrototypeModel")
    self.assertEqual(bool(mandibleSurgicalGuide.GetDisplayNode().GetVisibility()), guideVisible)
    self.assertEqual(ui.mandibleSurgicalGuideVisibleCheckBox.checked, guideVisible)
    self.assertTrue(ui.mandibleSurgicalGuideVisibleCheckBox.enabled)

    self.assertEqual(ui.mandibleSurgicalGuideElementsVisibleCheckBox.checked, mandibleSurgicalGuideElementsVisible)
    self.assertEqual(ui.mandibleSurgicalGuideElementsVisibleCheckBox.enabled, not guideVisible)
    for referenceRole in ["bothSidesMandibleGuideBaseModel", "mandibleBridgeTube"]:
      mandibleSurgicalGuideElement = parameterNode.GetNodeReference(referenceRole)
      self.assertEqual(
        bool(mandibleSurgicalGuideElement.GetDisplayNode().GetVisibility()),
        mandibleSurgicalGuideElementsVisible,
        msg=referenceRole
      )
    for folderName in [
      "previewSawBoxes Models",
      "biggerSawBoxes Models",
      "Mandible Cylinders Models",
      "sawBoxes Planes",
      "sawBoxTextLabels Models"
    ]:
      self.assertEqual(
        self.getFolderDisplayVisibility(folderName),
        mandibleSurgicalGuideElementsVisible,
        msg=folderName
      )

    sawBoxesPlanesList = createListFromFolderName("sawBoxes Planes")
    self.assertEqual(len(sawBoxesPlanesList), 2)
    for sawBoxPlane in sawBoxesPlanesList:
      self.assertEqual(sawBoxPlane.GetLocked(), guideVisible, msg=sawBoxPlane.GetName())
    for markupsNode in [
      self.logicBRP.getMandibleFiducials(),
      self.logicBRP.getMandibleBridgeCurve(),
      self.logicBRP.getLeftSideMandibleGuideBaseCurve(),
      self.logicBRP.getRightSideMandibleGuideBaseCurve(),
    ]:
      self.assertEqual(markupsNode.GetLocked(), guideVisible, msg=markupsNode.GetName())
      self.assertEqual(bool(markupsNode.GetDisplayNode().GetVisibility()), not guideVisible, msg=markupsNode.GetName())

    mandibleSurgicalGuideElementsWidgetsList = [
      ui.sawBoxSlotWidthSpinBox,
      ui.biggerSawBoxDistanceToMandibleSpinBox,
      ui.mandibleTextLabelsModeComboBox,
      ui.createSawBoxesFromFirstAndLastMandiblePlanesButton,
      ui.mandibleBridgeRadiusSpinBox,
      ui.mandibleBridgeCurvePlaceWidget,
      ui.mandibleGuidebaseThicknessSpinBox,
      ui.leftSideMandibleGuideBaseCurvePlaceWidget,
      ui.rightSideMandibleGuideBaseCurvePlaceWidget,
      ui.mandibleGuideBasesDomainComboBox,
      ui.useMandibleGuideBasesFromCurvesCheckBox,
      ui.mandibleScrewHoleCylinderRadiusSpinBox,
      ui.mandibleFiducialsPlaceWidget,
      ui.makeBooleanOperationsToMandibleSurgicalGuideBaseButton,
    ]
    for widget in mandibleSurgicalGuideElementsWidgetsList:
      self.assertEqual(widget.enabled, not guideVisible, msg=widget.objectName)
    # the guide base selector is only used when the guide bases are not made from curves
    self.assertFalse(ui.mandibleSurgicalGuideBaseSelector.enabled)

  def section_CreateNeomandible(self):
    self.delayDisplay("Starting the CreateNeomandible test")

    self.assertParameterNodeHasParameterValues({
      "interCondylarBeamBoxSize_mm": "6.0",
    })

    interCondylarBeamLinePoints = [
      [49.12575938295235, 20.268077392253005, -25.295671463012695],
      [-48.719208021868354, 29.620222499804058, -21.86989974975586],
    ]

    # the beam goes from one condyle to the other
    interCondylarBeamLine = self.logicBRP.getInterCondylarBeamLine()
    for point in interCondylarBeamLinePoints:
      interCondylarBeamLine.AddControlPoint(*point)
    interactionNode = slicer.app.applicationLogic().GetInteractionNode()
    interactionNode.SwitchToViewTransformMode()
    slicer.app.processEvents()

    self.assertEqual(
      len(interCondylarBeamLinePoints),
      interCondylarBeamLine.GetNumberOfControlPoints()
    )
    self.assertNodeIsInsideFolder(interCondylarBeamLine, "BoneReconstructionPlanner")
    self.assertEqual(
      interCondylarBeamLine.GetID(),
      self.widgetBRP.ui.interCondylarBeamLinePlaceWidget.currentNode().GetID()
    )

    parameterNode = self.logicBRP.getParameterNode()
    interCondylarBeamBox = parameterNode.GetNodeReference("interCondylarBeamBox")
    self.assertIsNotNone(interCondylarBeamBox)

    # interCondylarBeamBox of TestPlanBRP
    self.assertModelHasVolumeAreaAndBounds(
      interCondylarBeamBox,
      1770.3108,
      1705.0648,
      [-49.0047, 49.4112, 17.2817, 32.6066, -28.2939, -18.8717]
    )

    slicer.app.processEvents()
    self.widgetBRP.ui.create3DModelOfTheReconstructionButton.click()
    slicer.app.processEvents()

    neomandible = parameterNode.GetNodeReference("mandibleReconstructionModel")
    self.assertIsNotNone(neomandible)
    # the neomandible is shown and its components are hidden, but the beam parameter is kept
    self.assertParameterNodeHasParameterValues({
      "neomandibleVisible": "True",
      "showInterCondylarBeamBox": "True",
      "lockVSP": "True",
    })
    self.assertNeomandibleComponentsVisibilityAndLockedStateWithNeomandibleVisible(True)

    # MandibleReconstructionModel of TestPlanBRP
    import SampleData
    exampleNeomandible = SampleData.downloadSample('neoMandible')
    self.assertModelsAreGeometricallyEqual(neomandible, exampleNeomandible)
    slicer.mrmlScene.RemoveNode(exampleNeomandible)

    # the plan can't be edited while the neomandible is visible, even if it is unlocked
    slicer.app.processEvents()
    self.widgetBRP.ui.lockVSPButton.checked = False
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "lockVSP": "False",
    })
    self.assertNeomandibleComponentsVisibilityAndLockedStateWithNeomandibleVisible(True)

    # hiding the neomandible brings back its components and lets the unlocked plan be edited
    slicer.app.processEvents()
    self.widgetBRP.ui.neomandibleVisibilityButton.click()
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "neomandibleVisible": "False",
    })
    self.assertNeomandibleComponentsVisibilityAndLockedStateWithNeomandibleVisible(False)

    # TestPlanBRP was saved with the beam and the mandible planes hidden, the locked plan and the neomandible shown,
    #   the planes button can only be used while the plan can be edited
    slicer.app.processEvents()
    self.widgetBRP.ui.interCondylarBeamVisibilityToolButton.click()
    if self.widgetBRP.ui.showMandiblePlanesToolButton.checked:
      self.widgetBRP.ui.showMandiblePlanesToolButton.click()
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "showInterCondylarBeamBox": "False",
      "showMandiblePlanes": "False",
    })
    self.assertNeomandibleComponentsVisibilityAndLockedStateWithNeomandibleVisible(False)

    slicer.app.processEvents()
    self.widgetBRP.ui.lockVSPButton.checked = True
    self.widgetBRP.ui.neomandibleVisibilityButton.click()
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "neomandibleVisible": "True",
      "showInterCondylarBeamBox": "False",
      "lockVSP": "True",
    })
    self.assertNeomandibleComponentsVisibilityAndLockedStateWithNeomandibleVisible(True)

    self.delayDisplay("CreateNeomandible test successful")

  def assertNeomandibleComponentsVisibilityAndLockedStateWithNeomandibleVisible(self, neomandibleVisible):
    """While the neomandible is visible its components (transformed fibula pieces, resected mandible and intercondylar beam)
    are hidden, the beam widgets and the create neomandible button are disabled, the beam line is locked, and the plan
    can't be edited as if it was locked (its planning objects are locked and hidden). The beam line is hidden too.
    The beam button is disabled and shown unchecked, but its parameter is kept so the beam comes back when the
    neomandible is hidden.
    """
    parameterNode = self.logicBRP.getParameterNode()
    ui = self.widgetBRP.ui
    planLocked = parameterNode.GetParameter("lockVSP") == "True"
    showInterCondylarBeamBoxChecked = parameterNode.GetParameter("showInterCondylarBeamBox") == "True"
    vspCanBeEdited = (not planLocked) and (not neomandibleVisible)

    neomandible = parameterNode.GetNodeReference("mandibleReconstructionModel")
    self.assertEqual(bool(neomandible.GetDisplayNode().GetVisibility()), neomandibleVisible)
    self.assertEqual(ui.neomandibleVisibilityButton.checked, neomandibleVisible)
    self.assertEqual(ui.create3DModelOfTheReconstructionButton.enabled, not neomandibleVisible)

    transformedFibulaPiecesList = createListFromFolderName("Transformed Fibula Pieces")
    self.assertEqual(len(transformedFibulaPiecesList), 3)
    resectedMandible = createListFromFolderName("Cut Bones")[-1]
    for neomandibleComponent in transformedFibulaPiecesList + [resectedMandible]:
      self.assertEqual(
        bool(neomandibleComponent.GetDisplayNode().GetVisibility()),
        not neomandibleVisible,
        msg=neomandibleComponent.GetName()
      )

    interCondylarBeamVisible = showInterCondylarBeamBoxChecked and (not neomandibleVisible)
    interCondylarBeamBox = parameterNode.GetNodeReference("interCondylarBeamBox")
    self.assertEqual(bool(interCondylarBeamBox.GetDisplayNode().GetVisibility()), interCondylarBeamVisible)
    self.assertEqual(ui.interCondylarBeamVisibilityToolButton.checked, interCondylarBeamVisible)
    for widget in [
      ui.interCondylarBeamVisibilityToolButton,
      ui.interCondylarBeamLinePlaceWidget,
      ui.interCondylarBeamIncreaseSizeButton,
      ui.interCondylarBeamDecreaseSizeButton,
    ]:
      self.assertEqual(widget.enabled, not neomandibleVisible, msg=widget.objectName)
    interCondylarBeamLine = self.logicBRP.getInterCondylarBeamLine()
    self.assertEqual(interCondylarBeamLine.GetLocked(), neomandibleVisible)
    self.assertEqual(bool(interCondylarBeamLine.GetDisplayNode().GetVisibility()), not neomandibleVisible)

    self.assertEqual(ui.lockVSPButton.checked, planLocked)
    self.assertPlanningObjectsVisibilityAndLockedStateWithPlanEditable(vspCanBeEdited)

  def section_SetVisualizationOptionsAndFibulaNormalization(self):
    self.delayDisplay("Starting the SetVisualizationOptionsAndFibulaNormalization test")

    mandibleVolume = slicer.util.getNode("CTMandible")
    fibulaVolume = slicer.util.getNode("CTFibula")

    # the CTs are needed by the realistic mode of the animation
    slicer.app.processEvents()
    self.widgetBRP.ui.headCTSelector.setCurrentNode(mandibleVolume)
    self.widgetBRP.ui.legsCTSelector.setCurrentNode(fibulaVolume)
    slicer.app.processEvents()
    parameterNode = self.logicBRP.getParameterNode()
    self.assertEqual(
      parameterNode.GetNodeReferenceID("headCT"),
      mandibleVolume.GetID()
    )
    self.assertEqual(
      parameterNode.GetNodeReferenceID("legsCT"),
      fibulaVolume.GetID()
    )

    # align the fibula line with the superior direction
    slicer.app.processEvents()
    self.widgetBRP.ui.fibulaNormalizationTransformButton.checked = True
    slicer.app.processEvents()
    self.assertParameterNodeHasParameterValues({
      "fibulaNormalizationTransform": "True",
    })

    fibulaNormalizationTransform = parameterNode.GetNodeReference("fibulaNormalizationTransformNode")
    self.assertIsNotNone(fibulaNormalizationTransform)
    self.assertNodeIsInsideFolder(fibulaNormalizationTransform, "BoneReconstructionPlanner")
    # FibulaNormalizationTransform of TestPlanBRP
    expectedFibulaNormalizationMatrix = [
      [0.996361, 0.000337321, 0.0852286, 1.22717],
      [0.000337321, 0.999969, -0.00790116, -0.113766],
      [-0.0852286, 0.00790116, 0.99633, -8.0999],
      [0.0, 0.0, 0.0, 1.0]
    ]
    fibulaNormalizationMatrix = slicer.util.arrayFromTransformMatrix(fibulaNormalizationTransform)
    self.assertTrue(
      np.allclose(fibulaNormalizationMatrix, expectedFibulaNormalizationMatrix, atol=1e-3),
      msg=str(fibulaNormalizationMatrix.tolist())
    )

    fibulaLinkedNodesList = (
      [
        self.logicBRP.getFibulaLine(),
        self.logicBRP.getMiterBoxDirectionLine(),
        parameterNode.GetNodeReference("fibulaModelNode"),
        parameterNode.GetNodeReference("fibulaSurgicalGuideBaseModel"),
        parameterNode.GetNodeReference("fibulaSurgicalGuidePrototypeModel"),
      ] +
      createListFromFolderName("Fibula planes") +
      createListFromFolderName("miterBoxes Models") +
      createListFromFolderName("Fibula Cylinders Models")
    )
    for fibulaLinkedNode in fibulaLinkedNodesList:
      self.assertEqual(
        fibulaLinkedNode.GetTransformNodeID(),
        fibulaNormalizationTransform.GetID(),
        msg=fibulaLinkedNode.GetName()
      )
    # the normalization only goes on the fibula CT: the fibula CT got it while it was shown (CreateMiterBoxes)
    # and kept it, the shown mandible CT never gets it
    self.assertEqual(
      fibulaVolume.GetTransformNodeID(),
      fibulaNormalizationTransform.GetID()
    )
    self.assertIsNone(mandibleVolume.GetTransformNodeID())

    # changing the shown CT does not hand the normalization to the other CT
    for shownVolume in [fibulaVolume, mandibleVolume]:
      slicer.app.processEvents()
      self.widgetBRP.ui.scalarVolumeSelector.setCurrentNode(shownVolume)
      slicer.app.processEvents()
      self.assertEqual(
        parameterNode.GetNodeReferenceID("currentScalarVolume"),
        shownVolume.GetID()
      )
      self.assertEqual(
        fibulaVolume.GetTransformNodeID(),
        fibulaNormalizationTransform.GetID(),
        msg=shownVolume.GetName()
      )
      self.assertIsNone(
        mandibleVolume.GetTransformNodeID(),
        msg=shownVolume.GetName()
      )

    # the transformed fibula pieces keep their place on the mandible
    fibulaSegmentsTransformsList = createListFromFolderName("Bone Pieces Transforms")
    self.assertEqual(
      len(fibulaSegmentsTransformsList),
      3
    )

    slicer.app.processEvents()
    self.widgetBRP.ui.showOriginalMandibleCheckBox.checked = False
    slicer.app.processEvents()
    # the mandible planes were hidden while the plan could be edited (CreateNeomandible),
    #   their button is disabled while the plan is locked
    self.assertFalse(self.widgetBRP.ui.showMandiblePlanesToolButton.enabled)
    self.assertParameterNodeHasParameterValues({
      "showOriginalMandible": "False",
      "showMandiblePlanes": "False",
    })
    self.assertFalse(parameterNode.GetNodeReference("mandibleModelNode").GetDisplayNode().GetVisibility())

    self.delayDisplay("SetVisualizationOptionsAndFibulaNormalization test successful")

  def section_PlayVirtualSurgicalPlanAnimation(self):
    self.delayDisplay("Starting the PlayVirtualSurgicalPlanAnimation test")

    self.assertParameterNodeHasParameterValues({
      "vspAnimationMode": "Schematic",
    })
    self.assertTrue(self.widgetBRP.ui.playVSPAnimationButton.enabled)

    sceneStateBeforeAnimation = self.getModelsAndMarkupsDisplayState()

    slicer.app.processEvents()
    self.widgetBRP.ui.playVSPAnimationButton.checked = True
    slicer.app.processEvents()
    self.assertTrue(self.widgetBRP.vspAnimation.playing)

    self.delayDisplay("Playing the virtual surgical plan animation", 2000)

    # stopping the animation restores the scene
    slicer.app.processEvents()
    self.widgetBRP.ui.playVSPAnimationButton.checked = False
    slicer.app.processEvents()
    self.assertFalse(self.widgetBRP.vspAnimation.playing)
    self.assertFalse(self.widgetBRP.ui.playVSPAnimationButton.checked)

    sceneStateAfterAnimation = self.getModelsAndMarkupsDisplayState()
    self.assertEqual(
      sceneStateBeforeAnimation,
      sceneStateAfterAnimation
    )

    self.delayDisplay("PlayVirtualSurgicalPlanAnimation test successful")

  def section_ExportPlanningOutputs(self):
    self.delayDisplay("Starting the ExportPlanningOutputs test")

    import shutil
    exportFolderPath = os.path.join(slicer.app.temporaryPath, "BoneReconstructionPlannerExportTest")
    if os.path.exists(exportFolderPath):
      shutil.rmtree(exportFolderPath)
    os.makedirs(exportFolderPath)

    # 3D printable models in the format used by 3D printers: the latest surgical guides and the neomandible
    parameterNode = self.logicBRP.getParameterNode()
    planningOutputsList = [
      parameterNode.GetNodeReference("fibulaSurgicalGuidePrototypeModel"),
      parameterNode.GetNodeReference("mandibleSurgicalGuidePrototypeModel"),
      parameterNode.GetNodeReference("mandibleReconstructionModel"),
    ]
    exportButton = self.widgetBRP.ui.exportSurgicalGuidesAndNeomandibleAsSTLFilesButton
    self.assertTrue(exportButton.enabled)
    self.assertNotIn("not created yet", exportButton.toolTip)

    exportedSTLFilePathsList = self.logicBRP.exportLatestSurgicalGuidesAndNeomandibleAsSTLFilesToFolder(exportFolderPath)
    self.assertEqual(
      exportedSTLFilePathsList,
      [os.path.join(exportFolderPath, planningOutput.GetName() + ".stl") for planningOutput in planningOutputsList]
    )
    self.assertEqual(len(os.listdir(exportFolderPath)), len(planningOutputsList))
    for planningOutput, stlFilePath in zip(planningOutputsList, exportedSTLFilePathsList):
      self.assertTrue(os.path.exists(stlFilePath))
      exportedPlanningOutput = slicer.util.loadModel(stlFilePath)
      self.assertModelsAreGeometricallyEqual(planningOutput, exportedPlanningOutput)
      slicer.mrmlScene.RemoveNode(exportedPlanningOutput)

    shutil.rmtree(exportFolderPath)

    self.delayDisplay("ExportPlanningOutputs test successful")

  def section_SavePlanAndLoadItBack(self):
    """
    The plan is saved and loaded back as with the "Save plan" and "Load plan" buttons, so the following
    comparison with TestPlanBRP checks the loaded plan
    """
    self.delayDisplay("Starting the SavePlanAndLoadItBack test")

    import shutil
    planFolderPath = os.path.join(slicer.app.temporaryPath, "BoneReconstructionPlannerSavePlanTest")
    if os.path.exists(planFolderPath):
      shutil.rmtree(planFolderPath)
    os.makedirs(planFolderPath)
    planFilePath = os.path.join(planFolderPath, "FullWorkflowPlan_v01.mrb")

    parameterNode = self.logicBRP.getParameterNode()
    parameterValuesBeforeSaving = {
      parameterName: parameterNode.GetParameter(parameterName)
      for parameterName in parameterNode.GetParameterNames()
    }
    numberOfModelsBeforeSaving = len(slicer.util.getNodesByClass("vtkMRMLModelNode"))
    numberOfMarkupsBeforeSaving = len(slicer.util.getNodesByClass("vtkMRMLMarkupsNode"))

    try:
      self.widgetBRP.savePlanToFile(planFilePath)
      self.assertTrue(os.path.exists(planFilePath))
      self.widgetBRP.loadPlanFromFile(planFilePath)
      slicer.app.processEvents()
    finally:
      shutil.rmtree(planFolderPath)

    self.assertFalse(self.widgetBRP._updatingGUIFromParameterNode)
    parameterNode = self.logicBRP.getParameterNode()
    # as {parameterName: (before saving, after loading)}, to list all the changed parameters on failure
    parameterValuesChangedBySaveAndLoad = {
      parameterName: (parameterValue, parameterNode.GetParameter(parameterName))
      for parameterName, parameterValue in parameterValuesBeforeSaving.items()
      if parameterNode.GetParameter(parameterName) != parameterValue
    }
    self.assertEqual(parameterValuesChangedBySaveAndLoad, {})
    self.assertEqual(len(slicer.util.getNodesByClass("vtkMRMLModelNode")), numberOfModelsBeforeSaving)
    self.assertEqual(len(slicer.util.getNodesByClass("vtkMRMLMarkupsNode")), numberOfMarkupsBeforeSaving)
    # BRP is attached to the loaded plan objects
    self.assertNotEqual(self.logicBRP.fibulaLineControlPointDefinedObserver, 0)
    self.assertEqual(
      len(self.logicBRP.mandiblePlaneObserversAndNodeIDList),
      len(createListFromFolderName("Mandibular planes"))
    )

    self.delayDisplay("SavePlanAndLoadItBack test successful")

  def section_VerifyPlanMatchesTestPlanBRP(self):
    self.delayDisplay("Starting the VerifyPlanMatchesTestPlanBRP test")

    # parameters of TestPlanBRP, except the bone models centroids, the informative text and the processing flags
    self.assertParameterNodeHasParameterValues({
      "additionalBetweenSpaceOfFibulaPlanes_mm": "1.5",
      "AISegmentations": "True",
      "biggerMiterBoxDistanceToFibula_mm": "1.5",
      "biggerSawBoxDistanceToMandible_mm": "3.0",
      "booleanOperationsBackend": "kigumi",
      "checkSecurityMarginOnMiterBoxCreation": "True",
      "clearanceFitPrintingTolerance_mm": "0.25",
      "colorIndex": "3",
      "customTitaniumPlateDesing": "False",
      "dentalImplantCylinderHeight_mm": "14.0",
      "dentalImplantCylinderRadius_mm": "2.0",
      "dentalImplantDrillGuideWall_mm": "3.0",
      "dentalImplantsPlanningAndFibulaDrillGuides": "False",
      "displayOrientation3DCube": "False",
      "donorLeg": "Left",
      "fibulaGuidebaseAngle_mm": "120.0",
      "fibulaGuidebaseMargin_mm": "0.5",
      "fibulaGuidebaseThickness_mm": "4.0",
      "fibulaNormalizationTransform": "True",
      "fibulaScrewHoleCylinderRadius_mm": "1.5",
      "fibulaSegment": "Segment_1",
      "fibulaSegmentsMeasurementMode": "center2center",
      "fibulaSurgicalGuideElementsVisible": "False",
      "fibulaSurgicalGuideVisible": "True",
      "fibulaTextLabelsDepth_mm": "1.0",
      "fibulaTextLabelsMode": "Emboss",
      "fixCutGoesThroughTheMandibleTwice": "False",
      "growShrinkIterations": "4",
      "headCTCorticalBoneThreshold": "500.0",
      "inCameraPlaneInteractionHandles": "False",
      "includeVesselsOnPlan": "True",
      "initialSpace_mm": "20.0",
      "interCondylarBeamBoxSize_mm": "6.0",
      "interCondylarBeamBoxSizeStep_mm": "1.0",
      "kindOfMandibleResection": "Segmental Mandibulectomy",
      "legsCTCorticalBoneThreshold": "500.0",
      "lightingInterpolationMethod": "Gouraud",
      "lightingMode": "Lamp",
      "lockVSP": "True",
      "makeAllDentalImplanCylindersParallel": "False",
      "makeAllMandiblePlanesRotateTogether": "True",
      "mandibleBridgeRadius_mm": "3.0",
      "mandibleGuidebaseMargin_mm": "0.3",
      "mandibleGuideBasesDomain": "Voxels",
      "mandibleGuidebaseThickness_mm": "4.0",
      "mandiblePlanesPositioningForMaximumBoneContact": "True",
      "mandibleScrewHoleCylinderRadius_mm": "1.5",
      "mandibleSideToRemove": "Removing right side",
      "mandibleSurgicalGuideElementsVisible": "True",
      "mandibleSurgicalGuideVisible": "False",
      "mandibleTextLabelsDepth_mm": "1.0",
      "mandibleTextLabelsMode": "Emboss",
      "mandibularSegment": "Segment_2",
      "miterBoxesBoxType": "Adapted",
      "miterBoxesGuideType": "Slot",
      "miterBoxSlotHeight_mm": "15.0",
      "miterBoxSlotLength_mm": "20.0",
      "miterBoxSlotWall_mm": "3.0",
      "miterBoxSlotWidth_mm": "1.0",
      "neomandibleVisible": "True",
      "plateCrossSectionalBevelRadiusPorcentage": "30.0",
      "plateCrossSectionalLength_mm": "7.0",
      "plateCrossSectionalWidth_mm": "2.5",
      "plateTipsBevelRadius": "49.0",
      "safeDistanceToFibulaTip_mm": "75.0",
      "sawBoxesBoxType": "Regular",
      "sawBoxesGuideType": "Slot",
      "sawBoxSlotHeight_mm": "15.0",
      "sawBoxSlotLength_mm": "20.0",
      "sawBoxSlotWall_mm": "3.0",
      "sawBoxSlotWidth_mm": "1.0",
      "scalarVolumeChangedThroughParameterNode": "True",
      "securityMarginOfFibulaPieces_mm": "1.0",
      "showBiggerSawBoxesInteractionHandles": "False",
      "showFibulaSegmentsLengths": "True",
      "showInterCondylarBeamBox": "False",
      "showMandiblePlanes": "False",
      "showMandiblePlanesInteractionHandles": "True",
      "showOriginalMandible": "False",
      "updateOnDentalImplantPlanesMovement": "True",
      "updateOnMandiblePlanesMovement": "False",
      "useMandibleGuideBasesFromCurves": "True",
      "useMoreExactVersionOfPositioningAlgorithm": "False",
      "useNonDecimatedModelsForPreview": "True",
      "vesselsSegment": "2.25.178440348611415292844993760580138142491",
      "virtualPlanWasSuccessful": "True",
      "vspAnimationMode": "Schematic",
    })

    # node references of TestPlanBRP
    parameterNode = self.logicBRP.getParameterNode()
    referenceRolesList = [
      "bothSidesMandibleGuideBaseModel",
      "currentScalarVolume",
      "decimatedFibulaModelNode",
      "decimatedMandibleModelNode",
      "decimatedVesselsModelNode",
      "fibulaFiducialList",
      "fibulaLine",
      "fibulaModelNode",
      "fibulaNormalizationTransformNode",
      "fibulaSegmentation",
      "fibulaSurgicalGuideBaseModel",
      "fibulaSurgicalGuidePrototypeModel",
      "headCT",
      "interCondylarBeamBox",
      "interCondylarBeamLine",
      "leftSideMandibleGuideBaseCurve",
      "leftSideMandibleGuideBaseModel",
      "legsCT",
      "mandibleBridgeCurve",
      "mandibleBridgeTube",
      "mandibleCurve",
      "mandibleFiducialList",
      "mandibleModelNode",
      "mandiblePlaneOfRotation",
      "mandibleReconstructionModel",
      "mandibleSurgicalGuidePrototypeModel",
      "mandibularSegmentation",
      "miterBoxDirectionLine",
      "rightSideMandibleGuideBaseCurve",
      "rightSideMandibleGuideBaseModel",
      "vesselsModelNode",
      "vesselsSegmentation",
    ]
    for referenceRole in referenceRolesList:
      self.assertIsNotNone(
        parameterNode.GetNodeReference(referenceRole),
        msg=referenceRole
      )
    mandibleVolume = slicer.util.getNode("CTMandible")
    fibulaVolume = slicer.util.getNode("CTFibula")
    self.assertEqual(parameterNode.GetNodeReferenceID("currentScalarVolume"), mandibleVolume.GetID())
    self.assertEqual(parameterNode.GetNodeReferenceID("headCT"), mandibleVolume.GetID())
    self.assertEqual(parameterNode.GetNodeReferenceID("legsCT"), fibulaVolume.GetID())
    self.assertEqual(
      parameterNode.GetNodeReferenceID("fibulaSegmentation"),
      parameterNode.GetNodeReferenceID("vesselsSegmentation")
    )
    self.assertEqual(
      parameterNode.GetNodeReferenceID("mandiblePlaneOfRotation"),
      createListFromFolderName("Mandibular planes")[0].GetID()
    )

    self.delayDisplay("VerifyPlanMatchesTestPlanBRP test successful")

  def getmandibularPlanesPointsListOfTestPlanBRP(self):
    """Control points of the mandibular planes of TestPlanBRP, in mandibular curve order
    """
    return [
      [
        [32.54102873923069, 74.0465056955266, -65.28580186587095],
        [40.439023455028355, 85.92272551397735, -44.75345951792954],
        [53.846417965586426, 80.00674508361615, -76.92865101675113],
      ],
      [
        [22.83209800720215, 102.14715576171878, -76.94503021240234],
        [28.916271978245124, 116.4772691949198, -57.38408248276329],
        [39.64197795105282, 114.1893090077745, -90.99545659283068],
      ],
      [
        [-0.8704084241075876, 109.79193095502887, -79.81026868970173],
        [-5.810498315690872, 127.6992978180478, -63.079407268473965],
        [-2.5824929378404073, 126.5654476322514, -98.26881426883044],
      ],
      [
        [-15.19514165371224, 97.82707175601648, -80.40758469692383],
        [-28.83325207809499, 109.81509990225511, -63.22360596039916],
        [-31.898449592223713, 103.98463971599676, -97.95990251336856],
      ],
    ]

  def getControlPointsOfMandiblePlane(self, planeNode):
    return [np.array(planeNode.GetNthControlPointPosition(j)) for j in range(3)]

  def getAxesAndOriginOfPlaneFromControlPoints(self, planePoints):
    """Axes (as columns) and origin of a plane of type PlaneType3Points,
    computed from its 3 control points as vtkMRMLMarkupsPlaneNode does
    """
    point0, point1, point2 = [np.array(point, dtype=float) for point in planePoints]
    planeX = (point1 - point0)/np.linalg.norm(point1 - point0)
    planeZ = np.cross(planeX, point2 - point0)
    planeZ = planeZ/np.linalg.norm(planeZ)
    planeY = np.cross(planeZ, planeX)
    planeY = planeY/np.linalg.norm(planeY)
    return np.column_stack([planeX, planeY, planeZ]), point0

  def assertMandiblePlaneIsDefinedByThreePoints(self, planeNode):
    self.assertEqual(
      planeNode.GetPlaneType(),
      slicer.vtkMRMLMarkupsPlaneNode.PlaneType3Points,
      msg=planeNode.GetName()
    )
    self.assertEqual(
      planeNode.GetNumberOfControlPoints(),
      3,
      msg=planeNode.GetName()
    )

  def moveMandiblePlaneWithInteractionHandle(self, planeNode, handleTransform):
    """Move the plane as dragging one of its interaction handles in a view does
    """
    planeNode.InvokeEvent(slicer.vtkMRMLMarkupsNode.PointStartInteractionEvent)
    planeNode.ApplyTransform(handleTransform, False)
    planeNode.InvokeEvent(slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent)
    slicer.app.processEvents()

  def translateMandiblePlaneWithInteractionHandles(self, planeNode, targetPlaneOrigin):
    """Drag the X, Y and Z translation handles of the plane till its origin is on the target origin
    """
    planeAxes, planeOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(
      self.getControlPointsOfMandiblePlane(planeNode)
    )
    translationVector = np.array(targetPlaneOrigin) - planeOrigin
    for axisIndex in range(3):
      handleAxis = planeAxes[:,axisIndex]
      translationTransform = vtk.vtkTransform()
      translationTransform.Translate((np.dot(translationVector, handleAxis)*handleAxis).tolist())
      self.moveMandiblePlaneWithInteractionHandle(planeNode, translationTransform)

  def rotateMandiblePlaneWithInteractionHandles(self, planeNode, targetPlaneAxes):
    """Drag the X, Y and Z rotation handles of the plane, one after the other, till its axes are the target axes.
    The rotation handles turn the plane around its origin
    """
    planeAxes, planeOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(
      self.getControlPointsOfMandiblePlane(planeNode)
    )
    # rotation from the plane axes to the target axes in plane coordinates, split as rotationAroundX*rotationAroundY*rotationAroundZ
    rotationMatrix = planeAxes.T @ np.array(targetPlaneAxes)
    angleAroundY = np.arcsin(np.clip(rotationMatrix[0,2], -1.0, 1.0))
    angleAroundX = np.arctan2(-rotationMatrix[1,2], rotationMatrix[2,2])
    angleAroundZ = np.arctan2(-rotationMatrix[0,1], rotationMatrix[0,0])
    for axisIndex, angleRadians in [(0, angleAroundX), (1, angleAroundY), (2, angleAroundZ)]:
      # each rotation is around an axis of the plane after the previous rotation
      planeAxes, planeOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(
        self.getControlPointsOfMandiblePlane(planeNode)
      )
      rotationTransform = vtk.vtkTransform()
      rotationTransform.PostMultiply()
      rotationTransform.Translate((-planeOrigin).tolist())
      rotationTransform.RotateWXYZ(
        vtk.vtkMath.DegreesFromRadians(angleRadians),
        planeAxes[:,axisIndex].tolist()
      )
      rotationTransform.Translate(planeOrigin.tolist())
      self.moveMandiblePlaneWithInteractionHandle(planeNode, rotationTransform)

  def updateVirtualSurgicalPlanWithButtonAndCheckMandiblePlanes(self):
    """Click the "Update virtual plan" button and check how it positioned the mandibular planes:
    it only rotates them around their origins, the middle planes get maximum bone contact and
    the first and last planes keep their normals
    """
    mandibularPlanesList = createListFromFolderName("Mandibular planes")
    planesAxesAndOriginsBeforeUpdate = [
      self.getAxesAndOriginOfPlaneFromControlPoints(self.getControlPointsOfMandiblePlane(planeNode)) for planeNode in mandibularPlanesList
    ]

    slicer.app.processEvents()
    self.widgetBRP.ui.generateFibulaPlanesFibulaBonePiecesAndTransformThemToMandibleButton.click()
    slicer.app.processEvents()

    self.assertParameterNodeHasParameterValues({
      "virtualPlanWasSuccessful": "True",
    })

    # the planes keep the mandibular curve order
    self.assertEqual(
      [planeNode.GetID() for planeNode in createListFromFolderName("Mandibular planes")],
      [planeNode.GetID() for planeNode in mandibularPlanesList]
    )

    planesAxesAndOrigins = []
    for planeNode in mandibularPlanesList:
      self.assertMandiblePlaneIsDefinedByThreePoints(planeNode)
      planesAxesAndOrigins.append(
        self.getAxesAndOriginOfPlaneFromControlPoints(self.getControlPointsOfMandiblePlane(planeNode))
      )

    for i in range(len(mandibularPlanesList)):
      planeAxes, planeOrigin = planesAxesAndOrigins[i]
      planeAxesBeforeUpdate, planeOriginBeforeUpdate = planesAxesAndOriginsBeforeUpdate[i]
      # the update rotates the planes around their origins
      self.assertTrue(
        np.allclose(planeOrigin, planeOriginBeforeUpdate, atol=1e-6),
        msg=f"{mandibularPlanesList[i].GetName()} origin {planeOrigin.tolist()} before update {planeOriginBeforeUpdate.tolist()}"
      )
      if i == 0 or i == len(mandibularPlanesList) - 1:
        # the first and last planes only rotate together with the plane of rotation, around their normals
        self.assertTrue(
          np.allclose(planeAxes[:,2], planeAxesBeforeUpdate[:,2], atol=1e-6),
          msg=f"{mandibularPlanesList[i].GetName()} normal {planeAxes[:,2].tolist()} before update {planeAxesBeforeUpdate[:,2].tolist()}"
        )
      else:
        # maximum bone contact: the normal of a middle plane bisects the directions to the origins of its neighbour planes
        previousPlaneOrigin = planesAxesAndOrigins[i-1][1]
        nextPlaneOrigin = planesAxesAndOrigins[i+1][1]
        directionFromPreviousPlane = (planeOrigin - previousPlaneOrigin)/np.linalg.norm(planeOrigin - previousPlaneOrigin)
        directionToNextPlane = (nextPlaneOrigin - planeOrigin)/np.linalg.norm(nextPlaneOrigin - planeOrigin)
        expectedPlaneNormal = (directionFromPreviousPlane + directionToNextPlane)/np.linalg.norm(directionFromPreviousPlane + directionToNextPlane)
        self.assertTrue(
          np.allclose(planeAxes[:,2], expectedPlaneNormal, atol=1e-6),
          msg=f"{mandibularPlanesList[i].GetName()} normal {planeAxes[:,2].tolist()} expected {expectedPlaneNormal.tolist()}"
        )

    # a fibula piece for each pair of consecutive mandibular planes
    self.assertEqual(
      len(createListFromFolderName("Fibula planes")),
      2*len(mandibularPlanesList) - 2
    )
    transformedFibulaPiecesList = createListFromFolderName("Transformed Fibula Pieces")
    self.assertEqual(
      len(transformedFibulaPiecesList),
      len(mandibularPlanesList) - 1
    )
    for transformedFibulaPiece in transformedFibulaPiecesList:
      self.assertGreater(
        transformedFibulaPiece.GetPolyData().GetNumberOfPoints(),
        0,
        msg=transformedFibulaPiece.GetName()
      )

  def assertParameterNodeHasParameterValues(self, expectedParameterValuesDict):
    """Numbers are compared as numbers (e.g. "500" and "500.0" are equal), other values as text
    """
    parameterNode = self.logicBRP.getParameterNode()
    for parameterName, expectedParameterValue in expectedParameterValuesDict.items():
      parameterValue = parameterNode.GetParameter(parameterName)
      try:
        self.assertAlmostEqual(
          float(parameterValue),
          float(expectedParameterValue),
          places=6,
          msg=parameterName
        )
      except ValueError:
        self.assertEqual(
          parameterValue,
          expectedParameterValue,
          msg=parameterName
        )

  def assertNodeIsInsideFolder(self, dataNode, folderName):
    shNode = slicer.mrmlScene.GetSubjectHierarchyNode()
    folderItemID = shNode.GetItemByName(folderName)
    self.assertNotEqual(
      folderItemID,
      shNode.GetInvalidItemID(),
      msg=folderName
    )
    self.assertEqual(
      shNode.GetItemParent(getItem(dataNode)),
      folderItemID,
      msg=dataNode.GetName()
    )

  def assertModelHasVolumeAreaAndBounds(self, modelNode, expectedVolume, expectedArea, expectedBounds):
    """Compare the model with precomputed values of the TestPlanBRP model
    """
    relativeTolerance = 0.01
    boundsTolerance_mm = 0.5
    volume, area, bounds = getVolumeAreaAndBoundsOfModel(modelNode)
    message = f"{modelNode.GetName()} volume {volume:.4f} area {area:.4f} bounds {bounds}"
    self.assertTrue(
      np.isclose(volume, expectedVolume, rtol=relativeTolerance),
      msg=message
    )
    self.assertTrue(
      np.isclose(area, expectedArea, rtol=relativeTolerance),
      msg=message
    )
    self.assertTrue(
      np.allclose(bounds, expectedBounds, atol=boundsTolerance_mm),
      msg=message
    )

  def assertModelsAreGeometricallyEqual(self, modelNode, referenceModelNode):
    """Compare the model with a reference model (e.g. one created with TestPlanBRP)
    """
    relativeTolerance = 0.01
    distanceTolerance_mm = 0.5
    differencesDict = getGeometricDifferencesBetweenModels(modelNode, referenceModelNode)
    message = f"{modelNode.GetName()} differences with {referenceModelNode.GetName()}: {differencesDict}"
    self.assertLessEqual(differencesDict["relativeVolumeDifference"], relativeTolerance, msg=message)
    self.assertLessEqual(differencesDict["relativeAreaDifference"], relativeTolerance, msg=message)
    self.assertLessEqual(differencesDict["maximumBoundsDifference_mm"], distanceTolerance_mm, msg=message)
    self.assertLessEqual(differencesDict["hausdorffDistance_mm"], distanceTolerance_mm, msg=message)

  def assertModelIsClosedSurfaceWithEulerCharacteristic(self, modelNode, expectedEulerCharacteristic):
    """The model is one closed manifold surface, with as many through holes as the Euler characteristic says
    (2 for no holes, 0 for one hole)
    """
    topologyDict = getTopologyOfModel(modelNode)
    message = f"{modelNode.GetName()} topology {topologyDict}"
    self.assertEqual(topologyDict["numberOfBoundaryEdges"], 0, msg=message)
    self.assertEqual(topologyDict["numberOfNonManifoldEdges"], 0, msg=message)
    self.assertEqual(topologyDict["numberOfRegions"], 1, msg=message)
    self.assertEqual(topologyDict["eulerCharacteristic"], expectedEulerCharacteristic, msg=message)

  def assertScrewHoleCylinderGoesThroughGuideBaseAlongNormalOfModelAtPoint(self, cylinderModel, guideBaseModel, normalsModel, point, expectedRadius, viewNodeID):
    """The cylinder is a closed surface of the expected radius, shown only in the view and with the transform of the guide base
    (its polydata is subtracted from the guide base). It is centered at the point and its axis is the normal of the normals model at its closest point
    to the point (the 'Normals' point data of the normals model, the guide base itself or the bone when there is no guide base model to read it from).
    Both ends are outside the guide base and the axis crosses it, so the screw hole goes through it.
    """
    self.assertEqual(cylinderModel.GetTransformNodeID(), guideBaseModel.GetTransformNodeID(), msg=cylinderModel.GetName())
    cylinderDisplayNode = cylinderModel.GetDisplayNode()
    self.assertTrue(cylinderDisplayNode.GetVisibility(), msg=cylinderModel.GetName())
    self.assertEqual(cylinderDisplayNode.GetViewNodeIDs(), (viewNodeID,), msg=cylinderModel.GetName())
    self.assertModelIsClosedSurfaceWithEulerCharacteristic(cylinderModel, 2)

    closestPointIDOfNormalsModel = normalsModel.GetPolyData().FindPoint(point)
    normalOfModel = slicer.util.arrayFromModelPointData(normalsModel, "Normals")[closestPointIDOfNormalsModel].astype(float)
    normalOfModel = normalOfModel/np.linalg.norm(normalOfModel)

    # cylinder points measured from the point, along the normal and away from it
    cylinderPointsFromPoint = slicer.util.arrayFromModelPoints(cylinderModel).astype(float) - np.array(point)
    coordinatesAlongNormal = cylinderPointsFromPoint @ normalOfModel
    distancesToNormal = np.linalg.norm(cylinderPointsFromPoint - np.outer(coordinatesAlongNormal, normalOfModel), axis=1)
    cylinderHeight = float(cylinderModel.GetAttribute("height"))
    message = (
      f"{cylinderModel.GetName()} range along the normal of {normalsModel.GetName()} [{coordinatesAlongNormal.min():.4f}, {coordinatesAlongNormal.max():.4f}], " +
      f"distance to the normal [{distancesToNormal.min():.4f}, {distancesToNormal.max():.4f}], " +
      f"expected height {cylinderHeight} and radius {expectedRadius}"
    )
    self.assertTrue(
      np.allclose([coordinatesAlongNormal.min(), coordinatesAlongNormal.max()], [-cylinderHeight/2, cylinderHeight/2], atol=1e-3),
      msg=message
    )
    self.assertTrue(
      np.allclose(distancesToNormal, expectedRadius, atol=1e-3),
      msg=message
    )

    cylinderAxisEndPoints = [np.array(point) + side*cylinderHeight/2*normalOfModel for side in [-1.0, 1.0]]
    enclosedPointsSelector = vtk.vtkSelectEnclosedPoints()
    enclosedPointsSelector.Initialize(guideBaseModel.GetPolyData())
    for cylinderAxisEndPoint in cylinderAxisEndPoints:
      self.assertFalse(
        enclosedPointsSelector.IsInsideSurface(*cylinderAxisEndPoint),
        msg=f"{cylinderModel.GetName()} end {cylinderAxisEndPoint} is inside {guideBaseModel.GetName()}"
      )
    enclosedPointsSelector.Complete()
    guideBaseOBBTree = vtk.vtkOBBTree()
    guideBaseOBBTree.SetDataSet(guideBaseModel.GetPolyData())
    guideBaseOBBTree.BuildLocator()
    intersectionPoints = vtk.vtkPoints()
    guideBaseOBBTree.IntersectWithLine(*cylinderAxisEndPoints, intersectionPoints, None)
    self.assertGreater(
      intersectionPoints.GetNumberOfPoints(),
      0,
      msg=f"{cylinderModel.GetName()} axis does not cross {guideBaseModel.GetName()}"
    )

  def assertSawBoxPlaneIsOverResectionPlaneOnResectedSide(self, sawBoxPlane, resectionPlane, planeInsideResectedSegment, sawBoxSlotWidth):
    """The saw box plane has the normal of the resection plane and its origin (the center of the slot) is sawBoxSlotWidth/2 from
    the resection plane, on the side of the resected segment: one face of the saw blade is over the resection plane and the saw blade
    cuts the resected segment
    """
    sawBoxPlaneAxes, sawBoxPlaneOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(self.getControlPointsOfMandiblePlane(sawBoxPlane))
    resectionPlaneAxes, resectionPlaneOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(self.getControlPointsOfMandiblePlane(resectionPlane))
    sideOfResectedSegment = np.sign(np.dot(np.array(planeInsideResectedSegment.GetNthControlPointPosition(0)) - resectionPlaneOrigin, resectionPlaneAxes[:,2]))
    distanceToResectionPlane = np.dot(sawBoxPlaneOrigin - resectionPlaneOrigin, resectionPlaneAxes[:,2])
    message = (
      f"{sawBoxPlane.GetName()} normal {sawBoxPlaneAxes[:,2].tolist()} and distance {distanceToResectionPlane:.6f} to {resectionPlane.GetName()} " +
      f"of normal {resectionPlaneAxes[:,2].tolist()}, the resected segment is on the side {sideOfResectedSegment}"
    )
    self.assertLess(np.linalg.norm(np.cross(sawBoxPlaneAxes[:,2], resectionPlaneAxes[:,2])), 1e-6, msg=message)
    self.assertGreater(np.dot(sawBoxPlaneAxes[:,2], resectionPlaneAxes[:,2]), 0.0, msg=message)
    self.assertAlmostEqual(distanceToResectionPlane, sideOfResectedSegment*sawBoxSlotWidth/2, delta=1e-4, msg=message)

  def assertSawBoxModelsAreCenteredOnSawBoxPlaneWithDimensions(self, sawBoxPlane, sawBoxTransform, modelsAndDimensionsList):
    """The saw box transform is the frame of the saw box plane, and each model in world coordinates, measured along the axes of
    the plane from its origin, is a box centered on the origin with its dimensions
    """
    sawBoxPlaneAxes, sawBoxPlaneOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(self.getControlPointsOfMandiblePlane(sawBoxPlane))
    sawBoxPlaneToWorldMatrix = np.eye(4)
    sawBoxPlaneToWorldMatrix[:3,:3] = sawBoxPlaneAxes
    sawBoxPlaneToWorldMatrix[:3,3] = sawBoxPlaneOrigin
    sawBoxTransformMatrix = slicer.util.arrayFromTransformMatrix(sawBoxTransform, toWorld=True)
    self.assertTrue(
      np.allclose(sawBoxTransformMatrix, sawBoxPlaneToWorldMatrix, atol=1e-6),
      msg=f"{sawBoxTransform.GetName()} {sawBoxTransformMatrix.tolist()} frame of {sawBoxPlane.GetName()} {sawBoxPlaneToWorldMatrix.tolist()}"
    )
    for model, dimensions in modelsAndDimensionsList:
      modelRanges = self.getRangesOfPointsCoordinates(
        self.getWorldCoordinatesOfModelPointsAlongAxes(model, sawBoxPlaneAxes, sawBoxPlaneOrigin)
      )
      self.assertTrue(
        np.allclose(modelRanges, np.column_stack([-dimensions/2, dimensions/2]), atol=1e-3),
        msg=f"{model.GetName()} ranges {np.round(modelRanges, 4).tolist()} along the axes of {sawBoxPlane.GetName()}, expected dimensions {dimensions.tolist()}"
      )

  def translateSawBoxPlaneAsMiddleButtonDragDoes(self, sawBoxPlane, translationVector):
    """Move the plane as a middle-button drag of the plane in a view does (vtkSlicerMarkupsWidget::TranslateWidget):
    all its control points are translated by the movement of the mouse along the view plane
    """
    translatedPoints = vtk.vtkPoints()
    for point in self.getControlPointsOfMandiblePlane(sawBoxPlane):
      translatedPoints.InsertNextPoint((point + translationVector).tolist())
    sawBoxPlane.InvokeEvent(slicer.vtkMRMLMarkupsNode.PointStartInteractionEvent)
    sawBoxPlane.SetControlPointPositionsWorld(translatedPoints, False)
    sawBoxPlane.InvokeEvent(slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent)
    slicer.app.processEvents()

  def translateSawBoxPlaneAsShiftLeftButtonDragDoes(self, sawBoxPlane, translationVector):
    """Move the plane as a shift + left-button drag of the plane outline in a view does (vtkSlicerPlaneWidget::ProcessPlaneTranslate):
    the translation, in plane coordinates, goes to the ObjectToBase matrix of the plane instead of its control points
    """
    sawBoxPlaneAxes, sawBoxPlaneOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(self.getControlPointsOfMandiblePlane(sawBoxPlane))
    translationVectorAlongSawBoxPlaneAxes = sawBoxPlaneAxes.T @ translationVector
    objectToBaseTransform = vtk.vtkTransform()
    objectToBaseTransform.PostMultiply()
    objectToBaseTransform.SetMatrix(sawBoxPlane.GetObjectToBaseMatrix())
    objectToBaseTransform.Translate(translationVectorAlongSawBoxPlaneAxes.tolist())
    sawBoxPlane.InvokeEvent(slicer.vtkMRMLMarkupsNode.PointStartInteractionEvent)
    sawBoxPlane.GetObjectToBaseMatrix().DeepCopy(objectToBaseTransform.GetMatrix())
    sawBoxPlane.InvokeEvent(slicer.vtkMRMLMarkupsNode.PointModifiedEvent)
    sawBoxPlane.InvokeEvent(slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent)
    slicer.app.processEvents()

  def moveControlPointOfSawBoxPlaneAsLeftButtonDragDoes(self, sawBoxPlane, pointIndex, translationVector):
    """Move the plane as a left-button drag of one of its control points in a view does (vtkSlicerMarkupsWidget::TranslatePoint):
    only that control point moves
    """
    point = np.array(sawBoxPlane.GetNthControlPointPositionWorld(pointIndex))
    sawBoxPlane.InvokeEvent(slicer.vtkMRMLMarkupsNode.PointStartInteractionEvent)
    sawBoxPlane.SetNthControlPointPositionWorld(pointIndex, (point + translationVector).tolist())
    sawBoxPlane.InvokeEvent(slicer.vtkMRMLMarkupsNode.PointEndInteractionEvent)
    slicer.app.processEvents()

  def assertSawBoxPlaneHasAxesAndOrigin(self, sawBoxPlane, expectedAxes, expectedOrigin, movementName):
    """The frame of the saw box plane from its control points is the expected one after the movement, and no movement is
    left in its ObjectToBase matrix (it would move the saw box away from the frame of the control points)
    """
    sawBoxPlaneAxes, sawBoxPlaneOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(self.getControlPointsOfMandiblePlane(sawBoxPlane))
    objectToBase = slicer.util.arrayFromVTKMatrix(sawBoxPlane.GetObjectToBaseMatrix())
    message = (
      f"{sawBoxPlane.GetName()} after {movementName}: axes {np.round(sawBoxPlaneAxes, 6).tolist()} origin {np.round(sawBoxPlaneOrigin, 6).tolist()}, " +
      f"expected axes {np.round(expectedAxes, 6).tolist()} origin {np.round(expectedOrigin, 6).tolist()}, ObjectToBase {np.round(objectToBase, 6).tolist()}"
    )
    self.assertTrue(np.allclose(sawBoxPlaneAxes, expectedAxes, atol=1e-6), msg=message)
    self.assertTrue(np.allclose(sawBoxPlaneOrigin, expectedOrigin, atol=1e-6), msg=message)
    self.assertTrue(np.allclose(objectToBase, np.eye(4), atol=1e-9), msg=message)

  def getDistancesToPlaneWithNormalAndOriginOfModelPoints(self, modelNode, planeNormal, planeOrigin):
    """Signed distance of each point of the model in world coordinates (its linear parent transform applied) to the plane
    with the normal and origin
    """
    return self.getWorldCoordinatesOfModelPointsAlongAxes(modelNode, np.array(planeNormal).reshape(3,1), planeOrigin)[:,0]

  def assertSawBoxIsInsidePlaneWithNormalAndOrigin(self, sawBoxPlane, sawBoxTransform, modelsList, distancesToPlaneOfModelsPointsList, planeNormal, planeOrigin, movementName):
    """The saw box only moved inside the plane with the normal and origin: the control points of the saw box plane stay over the plane,
    the saw box plane and its transform keep the normal, the origin of the transform stays over the plane, and every point of the models
    that follow the transform keeps its distance to the plane
    """
    distancesToPlaneOfControlPoints = np.array([
      np.dot(point - planeOrigin, planeNormal) for point in self.getControlPointsOfMandiblePlane(sawBoxPlane)
    ])
    sawBoxPlaneAxes, sawBoxPlaneOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(self.getControlPointsOfMandiblePlane(sawBoxPlane))
    sawBoxTransformMatrix = slicer.util.arrayFromTransformMatrix(sawBoxTransform, toWorld=True)
    distanceToPlaneOfTransformOrigin = np.dot(sawBoxTransformMatrix[:3,3] - planeOrigin, planeNormal)
    message = (
      f"{sawBoxPlane.GetName()} after {movementName}: distances of its control points to the plane {distancesToPlaneOfControlPoints.tolist()}, " +
      f"normal {sawBoxPlaneAxes[:,2].tolist()}, {sawBoxTransform.GetName()} Z axis {sawBoxTransformMatrix[:3,2].tolist()} " +
      f"and distance of its origin to the plane {distanceToPlaneOfTransformOrigin}, the plane has normal {np.array(planeNormal).tolist()} " +
      f"and origin {np.array(planeOrigin).tolist()}"
    )
    self.assertTrue(np.allclose(distancesToPlaneOfControlPoints, 0.0, rtol=0.0, atol=1e-6), msg=message)
    self.assertTrue(np.allclose(sawBoxPlaneAxes[:,2], planeNormal, rtol=0.0, atol=1e-6), msg=message)
    self.assertTrue(np.allclose(sawBoxTransformMatrix[:3,2], planeNormal, rtol=0.0, atol=1e-6), msg=message)
    self.assertAlmostEqual(distanceToPlaneOfTransformOrigin, 0.0, delta=1e-6, msg=message)
    for model, distancesToPlaneOfModelPoints in zip(modelsList, distancesToPlaneOfModelsPointsList):
      self.assertEqual(model.GetTransformNodeID(), sawBoxTransform.GetID(), msg=f"{model.GetName()} after {movementName}")
      distancesToPlaneOfModelPointsAfterMovement = self.getDistancesToPlaneWithNormalAndOriginOfModelPoints(model, planeNormal, planeOrigin)
      self.assertEqual(
        len(distancesToPlaneOfModelPointsAfterMovement),
        len(distancesToPlaneOfModelPoints),
        msg=f"{model.GetName()} after {movementName}: number of points"
      )
      maximumMovementAlongNormal = np.abs(distancesToPlaneOfModelPointsAfterMovement - distancesToPlaneOfModelPoints).max()
      self.assertLess(
        maximumMovementAlongNormal,
        1e-6,
        msg=f"{model.GetName()} after {movementName}: its points moved up to {maximumMovementAlongNormal} along the normal of the plane"
      )

  def getBiggerSawBoxFaceLookingToSide(self, sawBoxPlane, biggerSawBoxDimensions, sideDirection):
    """Sign along the Z axis of the saw box plane, outward normal and center (in world coordinates) of the face of the bigger
    saw box perpendicular to Z whose outward normal looks to the side direction
    """
    sawBoxPlaneAxes, sawBoxPlaneOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(self.getControlPointsOfMandiblePlane(sawBoxPlane))
    faceSign = 1.0 if np.dot(sawBoxPlaneAxes[:,2], sideDirection) > 0 else -1.0
    faceNormal = faceSign*sawBoxPlaneAxes[:,2]
    faceCenter = sawBoxPlaneOrigin + faceSign*biggerSawBoxDimensions[2]/2*sawBoxPlaneAxes[:,2]
    return faceSign, faceNormal, faceCenter

  def assertTextLabelIsEmbossedOnBiggerSawBoxFaceLookingToSide(self, textLabel, sawBoxPlane, biggerSawBoxDimensions, sideDirection, textLabelsDepth):
    """The text label is inside the face of the bigger saw box that looks to the side direction, it goes out of the face
    by textLabelsDepth and into the box by TEXT_LABEL_OVERLAP_EPSILON
    """
    sawBoxPlaneAxes, sawBoxPlaneOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(self.getControlPointsOfMandiblePlane(sawBoxPlane))
    faceSign, faceNormal, faceCenter = self.getBiggerSawBoxFaceLookingToSide(sawBoxPlane, biggerSawBoxDimensions, sideDirection)
    faceZ = faceSign*biggerSawBoxDimensions[2]/2
    textLabelRanges = self.getRangesOfPointsCoordinates(
      self.getWorldCoordinatesOfModelPointsAlongAxes(textLabel, sawBoxPlaneAxes, sawBoxPlaneOrigin)
    )
    message = (
      f"{textLabel.GetName()} ranges {np.round(textLabelRanges, 4).tolist()} along the axes of {sawBoxPlane.GetName()}, " +
      f"bigger saw box dimensions {biggerSawBoxDimensions.tolist()}, face at Z {faceZ}"
    )
    expectedTextLabelRangeAlongZ = sorted([
      faceZ - faceSign*TEXT_LABEL_OVERLAP_EPSILON,
      faceZ + faceSign*textLabelsDepth,
    ])
    self.assertTrue(
      np.allclose(textLabelRanges[2], expectedTextLabelRangeAlongZ, atol=1e-3),
      msg=message
    )
    self.assertTrue(
      np.all(textLabelRanges[:2,0] >= -biggerSawBoxDimensions[:2]/2) and np.all(textLabelRanges[:2,1] <= biggerSawBoxDimensions[:2]/2),
      msg=message
    )

  def assertTextLabelIsUprightOnBiggerSawBoxFaceLookingToSide(self, textLabel, text, sawBoxPlane, biggerSawBoxDimensions, sideDirection):
    """Seen from outside the face of the bigger saw box that looks to the side direction, the text label is the text upright
    (its up direction is the world superior direction projected onto the face) and centered on the face: its points, measured
    along the right and up directions of the face from the face center, are the points of the flat text centered on its bounds
    (the extrusion puts each point of the flat text at both ends of the label)
    """
    from vtk.util.numpy_support import vtk_to_numpy
    faceSign, faceNormal, faceCenter = self.getBiggerSawBoxFaceLookingToSide(sawBoxPlane, biggerSawBoxDimensions, sideDirection)
    superiorDirection = np.array([0.0, 0.0, 1.0])
    textUp = superiorDirection - np.dot(superiorDirection, faceNormal)*faceNormal
    textUp = textUp/np.linalg.norm(textUp)
    textRight = np.cross(textUp, faceNormal)
    textLabelPointsOverFace = self.getWorldCoordinatesOfModelPointsAlongAxes(textLabel, np.column_stack([textRight, textUp]), faceCenter)

    flatTextPolyData = self.logicBRP.t2pd(text)
    flatTextBounds = np.array(flatTextPolyData.GetBounds())
    flatTextPoints = vtk_to_numpy(flatTextPolyData.GetPoints().GetData()).astype(float)[:,:2]
    flatTextPoints = flatTextPoints - (flatTextBounds[[0,2]] + flatTextBounds[[1,3]])/2

    distancesBetweenPoints = np.linalg.norm(textLabelPointsOverFace[:,np.newaxis,:] - flatTextPoints[np.newaxis,:,:], axis=2)
    maximumDistanceOfTextLabelPointsToFlatText = distancesBetweenPoints.min(axis=1).max()
    maximumDistanceOfFlatTextPointsToTextLabel = distancesBetweenPoints.min(axis=0).max()
    message = (
      f"{textLabel.GetName()} points over the face are up to {maximumDistanceOfTextLabelPointsToFlatText:.4f} from the flat text '{text}' " +
      f"and the flat text points are up to {maximumDistanceOfFlatTextPointsToTextLabel:.4f} from them"
    )
    self.assertLess(maximumDistanceOfTextLabelPointsToFlatText, 1e-3, msg=message)
    self.assertLess(maximumDistanceOfFlatTextPointsToTextLabel, 1e-3, msg=message)

  def getWorldCoordinatesOfModelPointsAlongAxes(self, modelNode, axes, origin):
    """Coordinates of the model points in world coordinates (its linear parent transform applied, one row per point)
    along the axes (as columns), measured from the origin
    """
    modelToWorldMatrix = np.eye(4)
    if modelNode.GetParentTransformNode() is not None:
      modelToWorldMatrix = slicer.util.arrayFromTransformMatrix(modelNode.GetParentTransformNode(), toWorld=True)
    modelPoints = slicer.util.arrayFromModelPoints(modelNode).astype(float)
    worldPoints = modelPoints @ modelToWorldMatrix[:3,:3].T + modelToWorldMatrix[:3,3]
    return (worldPoints - np.array(origin)) @ np.array(axes)

  def getMiterBoxAxesFromFibulaPlane(self, fibulaPlane, fibulaZ, miterBoxDirection):
    """Axes (as columns) of the miter box of the fibula plane and origin of the plane, as createMiterBoxesFromFibulaPlanes computes them:
    Z is the plane normal pointing along the fibula axis, X is perpendicular to the miter box direction and Z,
    and Y is the miter box direction over the plane
    """
    planeAxes, planeOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(
      [fibulaPlane.GetNthControlPointPosition(j) for j in range(3)]
    )
    miterBoxZ = planeAxes[:,2]
    if np.dot(miterBoxZ, fibulaZ) < 0:
      miterBoxZ = -miterBoxZ
    miterBoxX = np.cross(miterBoxDirection, miterBoxZ)
    miterBoxX = miterBoxX/np.linalg.norm(miterBoxX)
    miterBoxY = np.cross(miterBoxZ, miterBoxX)
    miterBoxY = miterBoxY/np.linalg.norm(miterBoxY)
    return np.column_stack([miterBoxX, miterBoxY, miterBoxZ]), planeOrigin

  def getCoordinatesOfModelPointsAlongAxes(self, modelNode, axes, origin):
    """Coordinates of the model points (one row per point) along the axes (as columns), measured from the origin
    """
    return (slicer.util.arrayFromModelPoints(modelNode).astype(float) - np.array(origin)) @ np.array(axes)

  def getRangesOfPointsCoordinates(self, pointsCoordinates):
    """Minimum and maximum of the points coordinates along each axis (one [min, max] row per axis)
    """
    return np.column_stack([pointsCoordinates.min(axis=0), pointsCoordinates.max(axis=0)])

  def getRangesOfModelPointsAlongAxes(self, modelNode, axes, origin):
    """Minimum and maximum coordinates of the model points along each axis (one [min, max] row per axis),
    measured from the origin
    """
    return self.getRangesOfPointsCoordinates(
      self.getCoordinatesOfModelPointsAlongAxes(modelNode, axes, origin)
    )

  def getNormalOfPlanePointingAwayFromOtherPlane(self, planeNode, otherPlaneNode):
    """Normal of the plane (computed from its control points) pointing to the side of the plane where the other plane origin is not
    """
    planeAxes, planeOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(self.getControlPointsOfMandiblePlane(planeNode))
    otherPlaneAxes, otherPlaneOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(self.getControlPointsOfMandiblePlane(otherPlaneNode))
    return -planeAxes[:,2]*np.sign(np.dot(otherPlaneOrigin - planeOrigin, planeAxes[:,2]))

  def assertModelIsBetweenPlanesAndReachesBoth(self, modelNode, planeNode, otherPlaneNode):
    """No point of the model is past any of the planes (on the side of a plane where the other plane origin is not)
    and the closest points to each plane are over it, e.g. a bone piece cut by both planes with capped cut faces
    """
    distanceTolerance_mm = 1e-6
    for plane, otherPlane in [(planeNode, otherPlaneNode), (otherPlaneNode, planeNode)]:
      planeAxes, planeOrigin = self.getAxesAndOriginOfPlaneFromControlPoints(self.getControlPointsOfMandiblePlane(plane))
      directionToOtherPlane = -self.getNormalOfPlanePointingAwayFromOtherPlane(plane, otherPlane)
      distancesToPlane = self.getCoordinatesOfModelPointsAlongAxes(modelNode, directionToOtherPlane.reshape(3,1), planeOrigin)[:,0]
      self.assertAlmostEqual(
        distancesToPlane.min(),
        0.0,
        delta=distanceTolerance_mm,
        msg=f"{modelNode.GetName()} points are from {distancesToPlane.min()} to {distancesToPlane.max()} mm from {plane.GetName()} toward {otherPlane.GetName()}"
      )

  def assertTransformedPieceIsCutPieceMovedToMandibleWithInverseOfTransform(self, transformedPiece, cutPiece, mandibleToFibulaTransform):
    """The transformed piece is a copy of the cut piece (same cells and color) moved from the fibula to the mandible with the inverse
    of the mandible to fibula registration transform. The transform is hardened, and the piece is shown in the mandible view and not in the fibula view
    """
    message = f"{transformedPiece.GetName()} from {cutPiece.GetName()} with the inverse of {mandibleToFibulaTransform.GetName()}"
    # GetUniqueNameByString adds a counter to the name after the first virtual surgical plan update
    self.assertTrue(transformedPiece.GetName().startswith("Transformed " + cutPiece.GetName()), msg=message)
    self.assertIsNone(transformedPiece.GetParentTransformNode(), msg=message)
    self.assertIsNone(mandibleToFibulaTransform.GetParentTransformNode(), msg=message)
    transformedPieceDisplayNode = transformedPiece.GetDisplayNode()
    self.assertTrue(
      np.allclose(transformedPieceDisplayNode.GetColor(), cutPiece.GetDisplayNode().GetColor()),
      msg=message
    )
    self.assertIn(slicer.MANDIBLE_VIEW_ID, transformedPieceDisplayNode.GetViewNodeIDs(), msg=message)
    self.assertNotIn(slicer.FIBULA_VIEW_ID, transformedPieceDisplayNode.GetViewNodeIDs(), msg=message)
    self.assertTrue(
      np.array_equal(slicer.util.arrayFromModelPolyIds(transformedPiece), slicer.util.arrayFromModelPolyIds(cutPiece)),
      msg=message
    )
    fibulaToMandibleMatrix = np.linalg.inv(slicer.util.arrayFromTransformMatrix(mandibleToFibulaTransform))
    expectedPoints = slicer.util.arrayFromModelPoints(cutPiece).astype(float) @ fibulaToMandibleMatrix[:3,:3].T + fibulaToMandibleMatrix[:3,3]
    points = slicer.util.arrayFromModelPoints(transformedPiece).astype(float)
    self.assertEqual(points.shape, expectedPoints.shape, msg=message)
    maximumDistance = np.max(np.linalg.norm(points - expectedPoints, axis=1))
    self.assertLess(maximumDistance, 1e-6, msg=f"{message}: points are up to {maximumDistance} mm from the moved cut piece points")

  def isModelTouchingOtherModelAfterTranslation(self, modelNode, otherModelNode, translation):
    """Whether the surface of the model, translated, intersects the surface of the other model (vtkCollisionDetectionFilter)
    """
    translationMatrix = vtk.vtkMatrix4x4()
    for i in range(3):
      translationMatrix.SetElement(i, 3, translation[i])
    collisionDetection = vtk.vtkCollisionDetectionFilter()
    collisionDetection.SetInputData(0, modelNode.GetPolyData())
    collisionDetection.SetInputData(1, otherModelNode.GetPolyData())
    collisionDetection.SetMatrix(0, translationMatrix)
    collisionDetection.SetMatrix(1, vtk.vtkMatrix4x4())
    collisionDetection.SetBoxTolerance(0.0)
    collisionDetection.SetCellTolerance(0.0)
    collisionDetection.SetCollisionModeToFirstContact()
    collisionDetection.Update()
    return collisionDetection.GetNumberOfContacts() > 0

  def getModelsAndMarkupsDisplayState(self):
    """Visibility, transform and color of every model and markups node, and number of nodes of each class
    """
    displayStateDict = {}
    for nodeClass in ["vtkMRMLModelNode", "vtkMRMLMarkupsNode", "vtkMRMLTransformNode", "vtkMRMLScalarVolumeNode"]:
      displayStateDict[nodeClass] = slicer.mrmlScene.GetNumberOfNodesByClass(nodeClass)
    for nodeClass in ["vtkMRMLModelNode", "vtkMRMLMarkupsNode"]:
      for node in slicer.util.getNodesByClass(nodeClass):
        displayNode = node.GetDisplayNode()
        if displayNode is None:
          continue
        displayStateDict[node.GetID()] = (
          node.GetTransformNodeID(),
          displayNode.GetVisibility(),
          displayNode.GetVisibility3D(),
          displayNode.GetVisibility2D(),
          round(displayNode.GetOpacity(), 6),
          tuple(np.round(displayNode.GetColor(), 6)),
        )
    return displayStateDict
