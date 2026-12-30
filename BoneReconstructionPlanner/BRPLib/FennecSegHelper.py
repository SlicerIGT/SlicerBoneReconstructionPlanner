import importlib.util
import json
import shutil
from pathlib import Path
import qt
import slicer

from BRPLib.LegsAISegmentationHelper import LegsAISegmentationHelper, bone_names


class FennecSegHelper(LegsAISegmentationHelper):
    """
    Legs segmentation with the limbs28 model of FennecSeg (FennecSeg extension). Its labels are the ones of
    the MOOSE peripheral bones model, so both share the post-processing of LegsAISegmentationHelper.
    """
    def __init__(self, fennecSegAIModelDir = ""):
        super().__init__()
        self.AI_TOOL_NAME = "FennecSeg"
        self.AI_MODEL_NAME = "limbs28"
        self.FENNECSEG_AI_MODEL_DIR = fennecSegAIModelDir or qt.QStandardPaths.writableLocation(qt.QStandardPaths.AppDataLocation) + "/FennecSegAIModel/"
        # FennecSeg names the segments with spaces instead of underscores, e.g. "fibula left"
        self.segmentNamesRenameDict = {
            boneName.replace("_", " "): newBoneName for boneName, newBoneName in bone_names.items()
        }

    def installAIDependenciesIfNeeded(self, forceReinstall=False):
        from FennecSeg import FennecSegLogic
        fennecSegLogic = FennecSegLogic()
        fennecSegLogic.logCallback = self.progressCallback
        # PyTorch (from the PyTorch extension, asking the user first) and the fennecseg library
        pythonRequirementsAreInstalled = fennecSegLogic.setupPythonRequirements(upgrade=forceReinstall)
        if not pythonRequirementsAreInstalled:
            raise RuntimeError("FennecSeg cannot run without PyTorch.")

    def isAIToolInstalled(self):
        from FennecSeg import FennecSegLogic
        fennecSegLibraryIsInstalled = FennecSegLogic.installedFennecSegVersion() is not None
        pyTorchIsInstalled = importlib.util.find_spec("torch") is not None
        return fennecSegLibraryIsInstalled and pyTorchIsInstalled

    def runSegmentationAI(
        self
    ):
        inputVolume = self.getVolumeNode()
        if not inputVolume:
            raise RuntimeError("Please select an input volume.")

        temporaryDirectoryPath = Path(slicer.util.tempDirectory("FennecSeg"))
        try:
            inputVolumeFilePath = temporaryDirectoryPath / "ct.nii"
            # uncompressed, compressing the CT takes tens of seconds while Slicer cannot be used
            # (a new properties dictionary, exportNode keeps the file format in its default one)
            if not slicer.util.exportNode(inputVolume, str(inputVolumeFilePath), {}):
                raise RuntimeError(f"Could not write {inputVolume.GetName()} for {self.AI_TOOL_NAME}.")
            outputDirectoryPath = temporaryDirectoryPath / "out"
            self.runFennecSegWhileProcessingEvents(inputVolumeFilePath, outputDirectoryPath)
            newSegmentationNode = self.loadSegmentationOfFennecSeg(outputDirectoryPath, inputVolume)
        finally:
            shutil.rmtree(temporaryDirectoryPath, ignore_errors=True)

        if not self.isAnySegmentOfInterestInSegmentation(newSegmentationNode):
            slicer.mrmlScene.RemoveNode(newSegmentationNode)
            raise RuntimeError(f"{self.AI_TOOL_NAME} found no fibula in {inputVolume.GetName()}. Check the FOV.")

        self.useNewSegmentationOrCopyItsSegmentsToTheSelectedOne(newSegmentationNode)

    def runFennecSegWhileProcessingEvents(self, inputVolumeFilePath, outputDirectoryPath):
        """
        FennecSegLogic.process reads what FennecSeg writes in a loop that freezes Slicer while the AI model runs,
        so the runner script of FennecSeg is started here in a QProcess, like nnUNet does for DentalSegmentator
        """
        from FennecSeg import FennecSegLogic
        # the environment Slicer was started with, like slicer.util.launchConsoleProcess does
        processEnvironment = slicer.app.startupEnvironment()
        # FennecSeg downloads the AI model with the Hugging Face library, on the first run, to this folder
        qt.QDir().mkpath(self.FENNECSEG_AI_MODEL_DIR)
        processEnvironment.insert("HF_HUB_CACHE", self.FENNECSEG_AI_MODEL_DIR)
        fennecSegProcess = qt.QProcess()
        fennecSegProcess.setProcessEnvironment(processEnvironment)
        fennecSegProcess.setProcessChannelMode(qt.QProcess.MergedChannels)
        fennecSegProcess.start(
            shutil.which("PythonSlicer"),
            [
                FennecSegLogic.runnerPath(),
                "--input", str(inputVolumeFilePath),
                "--out-dir", str(outputDirectoryPath),
                # the model weights are downloaded on the first run
                "--models", self.AI_MODEL_NAME,
                # "auto", "cuda", "mps" or "cpu", the runner of FennecSeg picks the GPU for "auto"
                "--device", self.device
            ]
        )
        if not fennecSegProcess.waitForStarted():
            raise RuntimeError(f"{self.AI_TOOL_NAME} could not be started: {fennecSegProcess.errorString()}")
        # the console output of FennecSeg reaches the progress dialog while it runs
        self.waitForProcessOfAIToolToFinishWhileProcessingEvents(fennecSegProcess, showOutputOfProcess=True)
        self.raiseErrorIfProcessOfAIToolFailed(fennecSegProcess)

    def loadSegmentationOfFennecSeg(self, outputDirectoryPath, inputVolume):
        from FennecSeg import FennecSegLogic
        # the runner script of FennecSeg writes one result per AI model
        resultOfAIModel = json.loads((outputDirectoryPath / "result.json").read_text())[0]
        if "error" in resultOfAIModel:
            raise RuntimeError(f"{self.AI_TOOL_NAME} could not run its {self.AI_MODEL_NAME} model: {resultOfAIModel['error']}")

        newSegmentationNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentationNode", f"{inputVolume.GetName()} FennecSeg")
        newSegmentationNode.CreateDefaultDisplayNodes()
        newSegmentationNode.SetReferenceImageGeometryParameterFromVolumeNode(inputVolume)
        # one segment per structure found, named and colored like FennecSeg does
        FennecSegLogic().importLabelmap(
            resultOfAIModel["file"],
            resultOfAIModel["labels"],
            newSegmentationNode,
            self.AI_MODEL_NAME
        )
        return newSegmentationNode
