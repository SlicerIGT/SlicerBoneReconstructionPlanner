import logging
import sys
import time
from pathlib import Path
import numpy as np
import qt, slicer
import SampleData
from slicer.ScriptedLoadableModule import *
from BRPLib.DentalSegmentatorHelper import DentalSegmentatorHelper
from BRPLib.FennecSegHelper import FennecSegHelper
from BRPLib.MOOSEHelper import MOOSEHelper

#
# BoneReconstructionPlannerAISegmentationsTest
#

class BoneReconstructionPlannerAISegmentationsTest(ScriptedLoadableModuleTest):
  """
  Test of the real AI segmentation tools: it installs them and runs them on the CTs of the sample data, with the buttons
  the user clicks. The AI segmentation tests of BoneReconstructionPlanner.py use fake AI results instead.

  It is only run on request because it is slow (it runs 3 AI models) and it installs several gigabytes of Python packages
  (PyTorch, nnU-Net, MOOSE and FennecSeg) in the Slicer that runs it, see the CMakeLists.txt of this folder.
  """

  # Overlap with the segmentations of the sample data, 1.0 is a perfect match.
  # On 2026-12-29 it was 0.943 for DentalSegmentator, 0.947 for FennecSeg and 0.948 for MOOSE
  MINIMUM_DICE_OF_MANDIBLE = 0.89
  MINIMUM_DICE_OF_FIBULA = 0.90

  def setUp(self):
    slicer.util.selectModule('Data')
    slicer.mrmlScene.Clear()
    slicer.app.processEvents()

    # start as a user that never opened BRP, the settings of the user are restored at the end (e.g. when run from the Python console)
    settings = slicer.app.settings()
    settings.beginGroup("BoneReconstructionPlanner")
    self.settingsValuesBeforeTest = {settingName: settings.value(settingName) for settingName in settings.allKeys()}
    settings.remove("")
    settings.endGroup()

    slicer.util.selectModule('BoneReconstructionPlanner')
    self.widgetBRP = slicer.modules.bonereconstructionplanner.widgetRepresentation().self()
    self.logicBRP = self.widgetBRP.logic

    # what BRP logs (its steps, and the last messages of an AI tool that fails) is not written to the console while testing
    self.consoleLogHandler = logging.StreamHandler(sys.stdout)
    self.consoleLogHandler.setLevel(logging.INFO)
    self.consoleLogHandler.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
    logging.getLogger().addHandler(self.consoleLogHandler)

    # some installers ask with boxes that are also shown while testing, they are answered so the test does not wait for the user
    self.textsOfMessageBoxesList = []
    self.messageBoxesTimer = qt.QTimer()
    self.messageBoxesTimer.setInterval(100)
    self.messageBoxesTimer.timeout.connect(self.acceptMessageBoxes)
    self.messageBoxesTimer.start()

  def tearDown(self):
    self.messageBoxesTimer.stop()
    logging.getLogger().removeHandler(self.consoleLogHandler)
    slicer.util.selectModule('Data')
    slicer.mrmlScene.Clear()
    slicer.app.processEvents()

    settings = slicer.app.settings()
    settings.beginGroup("BoneReconstructionPlanner")
    settings.remove("")
    for settingName, settingValue in self.settingsValuesBeforeTest.items():
      settings.setValue(settingName, settingValue)
    settings.endGroup()

  def acceptMessageBoxes(self):
    """
    Click "Yes" (or "OK" if there is no "Yes") on the message boxes, e.g. "nnUNet will be installed to 3D Slicer. [...] Would you like to proceed?"
    """
    for widget in slicer.app.topLevelWidgets():
      if not (widget.visible and widget.inherits("QMessageBox")):
        continue
      print(f"Message box accepted by the test: [{widget.windowTitle}] {widget.text}")
      self.textsOfMessageBoxesList.append(f"{widget.windowTitle}: {widget.text}")
      for standardButton in [qt.QMessageBox.Yes, qt.QMessageBox.Ok]:
        button = widget.button(standardButton)
        if button is not None:
          button.click()
          break
      else:
        widget.reject()

  def test_InstallAndRunAISegmentations(self):
    """Install the AI segmentation tools and segment the head and the leg of the sample data with DentalSegmentator, FennecSeg and MOOSE.
    """
    self.section_InstallAISegmentationTools()
    self.section_SelectSampleCTs()
    self.section_RunHeadAndLegsSegmentation()
    self.section_RunLegsSegmentationWithMOOSE()
    self.delayDisplay("InstallAndRunAISegmentations test successful")

  def section_InstallAISegmentationTools(self):
    # the installers of the AI tools are in these extensions, PyTorch is a dependency of FennecSeg and NNUNet
    moduleNameOfExtensionDict = {
      "PyTorch": "pytorchutils",
      "SlicerMOOSE": "moose",
      "FennecSeg": "fennecseg",
      "NNUNet": "slicernnunet",
      "DentalSegmentator": "dentalsegmentator",
    }
    missingExtensionsList = [
      extensionName for extensionName, moduleName in moduleNameOfExtensionDict.items()
      if not hasattr(slicer.modules, moduleName)
    ]
    self.assertEqual(missingExtensionsList, [], "These extensions are needed by the AI segmentations")

    # the button is disabled if everything is installed, e.g. if this Slicer already ran this test
    if self.widgetBRP.ui.installAISegmentationsButton.enabled:
      self.assertFalse(self.widgetBRP.ui.runAISegmentationsFrame.enabled)
      self.clickButtonAndLogItsDuration(self.widgetBRP.ui.installAISegmentationsButton)
    else:
      print("The AI segmentation tools were already installed")

    # BRP shows this box if an installer raised an error
    errorTextsList = [text for text in self.textsOfMessageBoxesList if text.startswith("Error installing AI dependencies")]
    self.assertEqual(errorTextsList, [], "The installation failed, see the error above")
    for aiSegmentationHelper in [DentalSegmentatorHelper(), FennecSegHelper(), MOOSEHelper()]:
      self.assertTrue(
        aiSegmentationHelper.isAIToolInstalled(),
        f"{aiSegmentationHelper.AI_TOOL_NAME} was not installed, see the messages above"
      )
    self.checkAIModelIsSavedInFolderOfTheUser(DentalSegmentatorHelper().DENTAL_SEGMENTATOR_AI_MODEL_DIR, "dataset.json")
    self.assertFalse(self.widgetBRP.ui.installAISegmentationsButton.enabled)
    self.assertTrue(self.widgetBRP.ui.runAISegmentationsFrame.enabled)

  def section_SelectSampleCTs(self):
    self.mandibleVolume = SampleData.downloadSample('CTMandible')
    self.fibulaVolume = SampleData.downloadSample('CTFibula')
    self.widgetBRP.ui.headCTSelector.setCurrentNode(self.mandibleVolume)
    self.widgetBRP.ui.legsCTSelector.setCurrentNode(self.fibulaVolume)
    slicer.app.processEvents()

  def section_RunHeadAndLegsSegmentation(self):
    # no segmentation is selected, so BRP creates them
    parameterNode = self.logicBRP.getParameterNode()
    self.assertIsNone(parameterNode.GetNodeReference("mandibularSegmentation"))
    self.assertIsNone(parameterNode.GetNodeReference("fibulaSegmentation"))
    self.assertEqual(parameterNode.GetParameter("legsSegmentationAIModel"), "FennecSeg")
    self.clickButtonAndLogItsDuration(self.widgetBRP.ui.runHeadAndLegsSegmentationButton)

    headSegmentation = parameterNode.GetNodeReference("mandibularSegmentation")
    self.assertIsNotNone(headSegmentation, "DentalSegmentator gave no segmentation, see the error above")
    self.assertEqual(headSegmentation.GetName(), "HeadSegmentation")
    self.assertEqual(self.widgetBRP.ui.mandibularSegmentSelector.currentNodeID(), headSegmentation.GetID())
    self.checkSegmentIsShownAndIsNotEmpty(headSegmentation, "Upper Skull", self.mandibleVolume)
    self.checkSegmentMatchesSampleSegmentation(
      headSegmentation,
      "Mandible",
      'MandibleSegmentation',
      "Mandible",
      self.mandibleVolume,
      self.MINIMUM_DICE_OF_MANDIBLE,
      "DentalSegmentator"
    )

    legsSegmentation = parameterNode.GetNodeReference("fibulaSegmentation")
    self.assertIsNotNone(legsSegmentation, "FennecSeg gave no segmentation, see the error above")
    self.assertEqual(legsSegmentation.GetName(), "LegsSegmentation")
    self.assertEqual(self.widgetBRP.ui.fibulaSegmentSelector.currentNodeID(), legsSegmentation.GetID())
    self.checkSegmentMatchesSampleSegmentation(
      legsSegmentation,
      "Left Fibula",
      'FibulaSegmentation',
      "Fibula",
      self.fibulaVolume,
      self.MINIMUM_DICE_OF_FIBULA,
      "FennecSeg"
    )
    self.checkAIModelIsSavedInFolderOfTheUser(FennecSegHelper().FENNECSEG_AI_MODEL_DIR, "weights.safetensors")

  def section_RunLegsSegmentationWithMOOSE(self):
    parameterNode = self.logicBRP.getParameterNode()
    # as the user picks the AI model: the combobox changes and then it emits textActivated
    self.widgetBRP.ui.legsSegmentationAIModelComboBox.currentText = "MOOSE"
    self.widgetBRP.ui.legsSegmentationAIModelComboBox.textActivated("MOOSE")
    self.assertEqual(parameterNode.GetParameter("legsSegmentationAIModel"), "MOOSE")

    # the selected segmentation is reused, without its segments the result of FennecSeg can't be taken as the one of MOOSE
    legsSegmentation = parameterNode.GetNodeReference("fibulaSegmentation")
    legsSegmentation.GetSegmentation().RemoveAllSegments()
    self.clickButtonAndLogItsDuration(self.widgetBRP.ui.runLegsSegmentationButton)

    self.assertIs(parameterNode.GetNodeReference("fibulaSegmentation"), legsSegmentation)
    self.checkSegmentMatchesSampleSegmentation(
      legsSegmentation,
      "Left Fibula",
      'FibulaSegmentation',
      "Fibula",
      self.fibulaVolume,
      self.MINIMUM_DICE_OF_FIBULA,
      "MOOSE"
    )
    self.checkAIModelIsSavedInFolderOfTheUser(MOOSEHelper().MOOSE_AI_MODEL_DIR, "dataset.json")

  def clickButtonAndLogItsDuration(self, button):
    # the text of some buttons has two lines
    buttonText = " ".join(button.text.split())
    # a disabled button would ignore the click
    self.assertTrue(button.enabled, f'"{buttonText}" is disabled')
    startTime = time.time()
    button.click()
    slicer.app.processEvents()
    print(f'"{buttonText}" took {time.time() - startTime:.0f} s')

  def checkAIModelIsSavedInFolderOfTheUser(self, AIModelFolderPath, nameOfFileOfAIModel):
    """
    The folder is not one of Slicer, so the AI model is not downloaded again after Slicer is updated
    """
    self.assertFalse(Path(AIModelFolderPath).is_relative_to(slicer.app.slicerHome), AIModelFolderPath)
    self.assertTrue(any(Path(AIModelFolderPath).rglob(nameOfFileOfAIModel)), f"There is no AI model in {AIModelFolderPath}")

  def checkSegmentIsShownAndIsNotEmpty(self, segmentationNode, segmentName, volumeNode):
    """
    The voxels of the segment are returned as a boolean array with the geometry of the volume
    """
    segmentID = segmentationNode.GetSegmentation().GetSegmentIdBySegmentName(segmentName)
    self.assertNotEqual(segmentID, "", f"{segmentationNode.GetName()} has no {segmentName} segment, see the error above")
    self.assertTrue(segmentationNode.GetDisplayNode().GetVisibility(), segmentationNode.GetName())
    self.assertTrue(segmentationNode.GetDisplayNode().GetSegmentVisibility(segmentID), segmentName)
    voxelsOfSegmentArray = slicer.util.arrayFromSegmentBinaryLabelmap(segmentationNode, segmentID, volumeNode) > 0
    self.assertTrue(voxelsOfSegmentArray.any(), f"{segmentName} is empty")
    return voxelsOfSegmentArray

  def checkSegmentMatchesSampleSegmentation(
    self,
    segmentationNode,
    segmentName,
    sampleSegmentationName,
    sampleSegmentName,
    volumeNode,
    minimumDice,
    AIToolName
  ):
    voxelsOfSegmentArray = self.checkSegmentIsShownAndIsNotEmpty(segmentationNode, segmentName, volumeNode)

    # it is loaded after the AI tool ran because BRP replaces the segments of the selected segmentation
    sampleSegmentationNode = SampleData.downloadSample(sampleSegmentationName)
    sampleSegmentID = sampleSegmentationNode.GetSegmentation().GetSegmentIdBySegmentName(sampleSegmentName)
    voxelsOfSampleSegmentArray = slicer.util.arrayFromSegmentBinaryLabelmap(
      sampleSegmentationNode, sampleSegmentID, volumeNode
    ) > 0
    slicer.mrmlScene.RemoveNode(sampleSegmentationNode)

    dice = 2*np.count_nonzero(voxelsOfSegmentArray & voxelsOfSampleSegmentArray)/(
      np.count_nonzero(voxelsOfSegmentArray) + np.count_nonzero(voxelsOfSampleSegmentArray)
    )
    print(f"{AIToolName}: the Dice of {segmentName} with {sampleSegmentationName} is {dice:.3f}")
    self.assertGreaterEqual(dice, minimumDice, f"{segmentName} of {AIToolName} does not match {sampleSegmentationName}")
