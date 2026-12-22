from __main__ import ctk, qt
import re
import slicer

# longer messages of the AI tools are cut so the progress dialog does not grow wider than the screen
MAXIMUM_LENGTH_OF_AI_SEGMENTATION_MESSAGE = 90

class AISegmentationProgressDialog:
    """
    Progress dialog shown while an AI segmentation runs. DentalSegmentator, MOOSE and FennecSeg all use it,
    so the user sees the same dialog whatever the AI tool: a busy bar, the latest message of the AI tool
    or of the post-processing, and no cancel button (none of the AI tools can be stopped once started)
    """
    def __init__(self, aiToolName):
        self.progressDialog = slicer.util.createProgressDialog(
            windowTitle = f"Running AI segmentation with {aiToolName}",
            labelText = f"Starting {aiToolName}...",
            value = 0,
            # busy bar, the AI tools do not report how much work is left
            maximum = 0
        )
        self.progressDialog.setCancelButton(None)
        # the rest of the application waits till the segmentation is finished
        self.progressDialog.setWindowModality(qt.Qt.ApplicationModal)
        self.progressDialog.setMinimumWidth(600)
        self.progressDialog.show()
        slicer.app.processEvents()

    def showMessage(self, message):
        """
        Show the last line of the message, the AI tools send their console output in chunks of several lines
        """
        messageWithoutTerminalColors = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", str(message))
        linesOfMessage = [
            line.strip() for line in re.split(r"[\r\n]+", messageWithoutTerminalColors) if line.strip() != ""
        ]
        if len(linesOfMessage) == 0:
            return
        lastLineOfMessage = linesOfMessage[-1]
        if len(lastLineOfMessage) > MAXIMUM_LENGTH_OF_AI_SEGMENTATION_MESSAGE:
            lastLineOfMessage = lastLineOfMessage[:MAXIMUM_LENGTH_OF_AI_SEGMENTATION_MESSAGE - 3] + "..."
        self.progressDialog.labelText = lastLineOfMessage
        slicer.app.processEvents()

    def close(self):
        self.progressDialog.close()

class checkablePushButtonWithIcon(ctk.ctkCheckablePushButton):
    def __init__(self, text="", icon=qt.QIcon(), parent=None):
        super().__init__(parent)
        self.text = text
        #
        self._mainLayout = qt.QHBoxLayout(self)
        self._mainLayout.setContentsMargins(0, 0, 0, 0)
        #self._mainLayout.setSpacing(15)
        #self._mainLayout.setSpacing(300)
        #
        self.icon = icon
        self._iconSize = qt.QSize(36, 36)
        pixmap = self.icon.pixmap(self._iconSize)
        self._iconLabel = qt.QLabel()
        self._iconLabel.setAlignment(qt.Qt.AlignCenter)
        self._iconLabel.setPixmap(pixmap)
        self._iconLabel.setFixedSize(self._iconSize)
        self._mainLayout.addSpacing(self.sizeHint.width())
        self._mainLayout.addWidget(self._iconLabel)
        self.setMinimumWidth(self.sizeHint.width() + self._iconSize.width())
        self.setSizePolicy(qt.QSizePolicy.Maximum, qt.QSizePolicy.Fixed)

# use it with ctk.ctkCheckBox.indicatorIcon = iconWithGreyOut(iconPath)
def iconWithGreyOut(iconPath, size = qt.QSize(24, 24)):
    iconPixmap = qt.QPixmap(iconPath)
    iconWithGreyOut = qt.QIcon()
    iconWithGreyOut.addPixmap(iconPixmap, qt.QIcon.Normal, qt.QIcon.On)
    grayed = iconWithGreyOut.pixmap(size, qt.QIcon.Disabled, qt.QIcon.On)
    iconWithGreyOut.addPixmap(grayed, qt.QIcon.Normal, qt.QIcon.Off)
    return iconWithGreyOut