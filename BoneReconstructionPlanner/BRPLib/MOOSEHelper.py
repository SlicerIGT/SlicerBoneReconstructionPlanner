import glob
import json
import os
import shutil
import sys
import qt
import slicer

from BRPLib.LegsAISegmentationHelper import LegsAISegmentationHelper, bone_names


class MOOSEHelper(LegsAISegmentationHelper):
    def __init__(self, MOOSEAIModelDir = ""):
        super().__init__()
        self.AI_TOOL_NAME = "MOOSE"
        self.AI_MODEL_NAME = "clin_ct_peripheral_bones"
        # by default moosez saves the AI model in its Python package, so each new Slicer would download it again
        self.MOOSE_AI_MODEL_DIR = MOOSEAIModelDir or qt.QStandardPaths.writableLocation(qt.QStandardPaths.AppDataLocation) + "/MOOSEAIModel/"
        # MOOSE names the segments with underscores, e.g. "fibula_left"
        self.segmentNamesRenameDict = bone_names
        # install dependencies if needed
        # self.installAIDependenciesIfNeeded(forceReinstall=False)

    def isAIToolInstalled(self):
        from MOOSE import DependencyManager
        return DependencyManager().get_dependencies_install_status()

    def installAIDependenciesIfNeeded(self, forceReinstall=False):
        from MOOSE import DependencyManager
        dependencyManager = DependencyManager()
        if forceReinstall or (dependencyManager.get_dependencies_install_status() is False):
            print("Installing AI dependencies, this may take a while...")
            dependencyManager.install_all_dependencies()
            # After installing/upgrading packages (e.g., pydicom 2.x → 3.x),
            # stale modules remain cached in sys.modules from the old version.
            # Clear them so the newly installed versions are imported correctly
            # without requiring a Slicer restart.
            self._clearStaleModules()

    @staticmethod
    def _clearStaleModules():
        """Remove cached modules that may be stale after dependency installation."""
        import sys
        prefixes_to_clear = ["pydicom", "dicom2nifti", "moosez"]
        stale_keys = [
            key for key in sys.modules
            if any(key == prefix or key.startswith(prefix + ".")
                   for prefix in prefixes_to_clear)
        ]
        for key in stale_keys:
            del sys.modules[key]

    def runSegmentationAI(
        self
    ):
        inputVolume = self.getVolumeNode()
        segmentationNode = self.getSegmentationNode()
        AIModelName = self.AI_MODEL_NAME

        # now segment using AI
        if not inputVolume or not AIModelName:
            raise RuntimeError("Please select an input volume and model.")

        from MOOSE import MOOSELogic
        mooseLogic = MOOSELogic()
        # the messages of MOOSELogic reach the progress dialog
        mooseLogic.status_callback = self.showMessageOfAITool
        moose_folder, subject_folder = mooseLogic.prepare_data(inputVolume)
        try:
            self.runMOOSEWhileProcessingEvents(mooseLogic, moose_folder)
            segmentation_file, label_indices = self.readSegmentationFileAndLabelsOfMOOSE(subject_folder)
            properties = {"name": f"{inputVolume.GetName()}_{AIModelName}_segmentation"}
            segmentation_node = slicer.util.loadSegmentation(segmentation_file, properties=properties)
        finally:
            shutil.rmtree(moose_folder, ignore_errors=True)

        segmentation = segmentation_node.GetSegmentation()
        for segmentIndex in range(segmentation.GetNumberOfSegments()):
            segmentID = segmentation.GetNthSegmentID(segmentIndex)
            segmentID_numeric = int(segmentID.replace("Segment_", ""))
            segment = segmentation.GetSegment(segmentID)
            newName = label_indices[segmentID_numeric]
            segment.SetName(newName)

        if not self.isAnySegmentOfInterestInSegmentation(segmentation_node):
            slicer.mrmlScene.RemoveNode(segmentation_node)
            raise RuntimeError(f"{self.AI_TOOL_NAME} found no fibula in {inputVolume.GetName()}. Check the FOV.")

        self.useNewSegmentationOrCopyItsSegmentsToTheSelectedOne(segmentation_node)

    def runMOOSEWhileProcessingEvents(self, mooseLogic, mooseFolder):
        """
        MOOSELogic.run_segmentation cannot be told the device and reads what moosez writes in a loop that freezes
        Slicer, so moosez is started here in a QProcess, like the runner script of FennecSeg
        """
        argumentsOfMOOSE = ["--main_directory", mooseFolder, "--model_names", self.AI_MODEL_NAME]
        if sys.platform.startswith("darwin"):
            # like SlicerMOOSE: the PyTorch of Slicer on macOS has no Conv3D on the Apple GPU (MPS), so moosez must not pick it
            argumentsOfPythonSlicer = [
                "-c",
                "import torch; torch.backends.mps.is_available = lambda: False; from moosez.moosez import main; main()"
            ] + argumentsOfMOOSE
        else:
            argumentsOfPythonSlicer = [mooseLogic.moosez] + argumentsOfMOOSE
        # the environment Slicer was started with, like slicer.util.launchConsoleProcess does
        processEnvironment = slicer.app.startupEnvironment()
        # the AI model is downloaded to this folder on the first run
        qt.QDir().mkpath(self.MOOSE_AI_MODEL_DIR)
        processEnvironment.insert("MOOSE_MODELS_DIR", self.MOOSE_AI_MODEL_DIR)
        if self.device == "cpu":
            # moosez has no device option, it runs on the GPU whenever PyTorch sees one
            processEnvironment.insert("CUDA_VISIBLE_DEVICES", "")
        mooseProcess = qt.QProcess()
        mooseProcess.setProcessEnvironment(processEnvironment)
        mooseProcess.setProcessChannelMode(qt.QProcess.MergedChannels)
        mooseProcess.start(mooseLogic.python_slicer, argumentsOfPythonSlicer)
        if not mooseProcess.waitForStarted():
            raise RuntimeError(f"{self.AI_TOOL_NAME} could not be started: {mooseProcess.errorString()}")
        # the console output of MOOSE reaches the progress dialog while it runs
        self.waitForProcessOfAIToolToFinishWhileProcessingEvents(mooseProcess, showOutputOfProcess=True)
        self.raiseErrorIfProcessOfAIToolFailed(mooseProcess)

    def readSegmentationFileAndLabelsOfMOOSE(self, subjectFolder):
        """
        Like MOOSELogic.run_segmentation: moosez writes the segmentation and a JSON file with its labels to a moosez-* folder
        """
        segmentationFilePaths = glob.glob(os.path.join(subjectFolder, "moosez-*", "segmentations", "*.nii.gz"))
        labelsFilePaths = glob.glob(os.path.join(subjectFolder, "moosez-*", "segmentations", "*.json"))
        if not segmentationFilePaths or not labelsFilePaths:
            raise RuntimeError(f"{self.AI_TOOL_NAME} wrote no segmentation. Check the FOV.")
        with open(labelsFilePaths[0]) as labelsFile:
            labelsOfMOOSE = json.load(labelsFile)
        labelIndices = {
            int(labelIndex): labelEntry["name"]
            for labelIndex, labelEntry in labelsOfMOOSE.get("organ_indices", {}).items()
        }
        return segmentationFilePaths[0], labelIndices
