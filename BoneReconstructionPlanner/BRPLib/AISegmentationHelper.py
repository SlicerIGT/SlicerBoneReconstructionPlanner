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

    def isAIToolInstalled(self):
        raise NotImplementedError

    def raiseErrorIfAIToolIsNotInstalled(self):
        if not self.isAIToolInstalled():
            raise RuntimeError(f'{self.AI_TOOL_NAME} is not installed. Press "Install AI segmentation tools" and try again.')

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
