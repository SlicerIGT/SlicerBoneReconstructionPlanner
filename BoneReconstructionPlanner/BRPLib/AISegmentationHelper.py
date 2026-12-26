import collections
import logging
import time
import qt
import slicer


class AISegmentationHelper:
    """
    What the helpers of the AI tools (DentalSegmentator, MOOSE and FennecSeg) share, so the user sees the same
    progress messages and errors whatever the AI tool
    """
    def __init__(self):
        # set by each helper, e.g. "MOOSE"
        self.AI_TOOL_NAME = ""
        # called with each progress message while the AI segmentation runs
        self.progressCallback = None
        # some AI tools write many messages (e.g. the spinner of MOOSE), only the last ones are logged if the AI tool fails
        self.lastMessagesOfAITool = collections.deque(maxlen=20)
        # hardware where the AI tool runs: "auto" (the GPU if PyTorch sees one, otherwise the CPU), "cuda", "mps" or "cpu"
        self.device = "auto"

    def isAIToolInstalled(self):
        raise NotImplementedError

    def raiseErrorIfAIToolIsNotInstalled(self):
        if not self.isAIToolInstalled():
            raise RuntimeError(f'{self.AI_TOOL_NAME} is not installed. Press "Install AI segmentation tools" and try again.')

    def setDevice(self, device):
        # a plan saved before the device could be selected has no device
        self.device = device or "auto"

    def isSelectedDeviceAvailable(self):
        """
        PyTorch is imported only if a GPU was selected, "auto" and "cpu" can always run
        """
        if self.device in ["auto", "cpu"]:
            return True
        import torch
        if self.device == "cuda":
            return torch.cuda.is_available()
        if self.device == "mps":
            return self.isAppleGPUAvailable()
        return False

    def isAppleGPUAvailable(self):
        """
        An Intel build of Slicer under Rosetta sees the Apple GPU (MPS) but crashes when it is used
        """
        import platform
        import torch
        return platform.machine() == "arm64" and torch.backends.mps.is_available()

    def raiseErrorIfSelectedDeviceIsNotAvailable(self):
        """
        The user selected a GPU, running on the CPU instead could take many minutes without the user expecting it
        """
        if not self.isSelectedDeviceAvailable():
            raise RuntimeError(
                f'{self.AI_TOOL_NAME} is set to run on "{self.device}" but PyTorch sees no such GPU. '
                f'Select "auto" or "cpu" as the device of {self.AI_TOOL_NAME} in the AI section and try again.'
            )

    def showSegmentationAndAllItsSegments(self):
        """
        The Segment Editor effects of the post-processing ask the user to show the selected segment if it, or its
        segmentation, is hidden (a box on top of the progress dialog) and skip their step if the user cancels, so
        everything is shown before them. setVisibleSegments hides the segments that are not of interest at the end
        """
        segmentationNode = self.getSegmentationNode()
        # for the Segment Editor effects a segmentation without display node is hidden
        segmentationNode.CreateDefaultDisplayNodes()
        segmentationDisplayNode = segmentationNode.GetDisplayNode()
        segmentationDisplayNode.SetVisibility(True)
        segmentationDisplayNode.SetAllSegmentsVisibility(True)

    def setProgressCallback(self, progressCallback):
        self.progressCallback = progressCallback

    def showProgressMessage(self, message):
        """
        Messages of BRP itself, e.g. the post-processing steps, they are logged
        """
        logging.info(message)
        if self.progressCallback:
            self.progressCallback(message)

    def showMessageOfAITool(self, message):
        """
        What the AI tool writes while it runs, it is logged only if the AI tool fails
        """
        self.lastMessagesOfAITool.append(str(message).rstrip())
        if self.progressCallback:
            self.progressCallback(message)

    def raiseErrorOfAIToolWithExitCode(self, exitCode):
        logging.error(f"Last messages of {self.AI_TOOL_NAME}:\n" + "\n".join(self.lastMessagesOfAITool))
        raise RuntimeError(f"{self.AI_TOOL_NAME} stopped with an error (exit code {exitCode}), see the Python console.")

    def waitForProcessOfAIToolToFinishWhileProcessingEvents(self, processOfAITool, showOutputOfProcess=False):
        """
        Keep the progress dialog updated while the AI tool runs in its own process (a QProcess), waiting with
        waitForFinished would freeze Slicer until the AI tool finishes
        """
        while processOfAITool.state() != qt.QProcess.NotRunning:
            slicer.app.processEvents()
            if showOutputOfProcess:
                self.showOutputOfProcessOfAITool(processOfAITool)
            time.sleep(0.05)

    def showOutputOfProcessOfAITool(self, processOfAITool):
        outputOfProcess = bytes(processOfAITool.readAll().data()).decode("utf-8", errors="replace")
        if outputOfProcess.strip():
            self.showMessageOfAITool(outputOfProcess)

    def raiseErrorIfProcessOfAIToolFailed(self, processOfAITool):
        if processOfAITool.exitStatus() != qt.QProcess.NormalExit or processOfAITool.exitCode() != 0:
            self.raiseErrorOfAIToolWithExitCode(processOfAITool.exitCode())
