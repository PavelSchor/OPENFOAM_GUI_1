#! /usr/bin/python3
import numpy as np
import sys
sys.path.append('/usr/lib/python3/dist-packages')
import subprocess, shlex
from PyQt5.QtGui import QTextCursor
from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel, QLineEdit,QHBoxLayout, QVBoxLayout, QWidget, QFileDialog, QPushButton, QTabWidget, QCheckBox,    QTextEdit
from PyQt5.QtCore import QProcess, QSettings, QByteArray, Qt
from OFR_caseMngmt import makeCaseFromTemplates, runAlphaSeq
from OFR_CFD_postproc import extractOpenFOAMClCdCmToCSV,extractOpenFOAMCoeffsAllToCSV,makeOpenFOAMQuickPlots1,postProcYPLUS

class StreamRedirector:
    def __init__(self, text_widget):
        self.text_widget = text_widget

    def write(self, text):
        self.text_widget.moveCursor(QTextCursor.MoveOperation.End)
        self.text_widget.insertPlainText(text)
        self.text_widget.moveCursor(QTextCursor.MoveOperation.End)

    def flush(self):
        pass

class OutLog:
    def __init__(self, edit, out=None, color=None):
        """(edit, out=None, color=None) -> can write stdout, stderr to a
        QTextEdit.
        edit = QTextEdit
        out = alternate stream ( can be the original sys.stdout )
        color = alternate color (i.e. color stderr a different color)
        """
        self.edit = edit
        self.out = None
        self.color = color
    def flush(self):
        pass

    def write(self, m):
        if self.color:
            tc = self.edit.textColor()
            self.edit.setTextColor(self.color)

        self.edit.moveCursor(QTextCursor.MoveOperation.End)
        self.edit.insertPlainText( m )

        if self.color:
            self.edit.setTextColor(tc)

        if self.out:
            self.out.write(m)



class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.mainFolder=''
        self.postMainFolder=''
        self.postResFolder=''

        self.setWindowTitle("Open FOAM Case Runner v 1")


        # create a tab widget
        tab = QTabWidget(self)

        self.logWindow = QTextEdit()
        self.logWindow.setReadOnly(True)
        #self.logWindow.setFixedHeight(150)
        self.logWindow.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        self.logWindow.verticalScrollBar().setValue(self.logWindow.verticalScrollBar().maximum())

        #############PREPROCESS
        self.leInpMainFolder = QLineEdit()
        self.btnMainFldr= QPushButton('Select Main Folder')
        self.btnMainFldr.clicked.connect(self.openMainFolderDialog)

        labelRunName= QLabel('CASE NAME:')
        self.leRunName = QLineEdit()


        self.leInputMeshT = QLineEdit()
        self.btnMeshT= QPushButton('Select Mesh Template')
        self.btnMeshT.clicked.connect(self.openMeshTDialog)

        self.leInputCaseT = QLineEdit()
        self.btnCaseT= QPushButton('Select Case Template')
        self.btnCaseT.clicked.connect(self.openCaseTDialog)


        labelVelMagn= QLabel('Velocity magnitude [m/s]')
        self.leVelMagn = QLineEdit('41.66')
        
        labelBetaSweep= QLabel('Beta Sweep range')
        self.leBetaRng = QLineEdit('0')
        
        self.cbBetaFromZero = QCheckBox('Beta sweeps starts from Zero', self)
        self.cbBetaFromZero.setChecked(True)

        labelAlphaSweep= QLabel('Alpha Sweep range')
        self.leAlphaRng = QLineEdit('-6,-5,-4,-3,-2,-1,0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16')

        self.cbAlphaFromZero = QCheckBox('Alpha sweeps starts from Zero', self)
        self.cbAlphaFromZero.setChecked(True)

        self.btnRunOF_simple= QPushButton('RUN simpleFoam')
        self.btnRunOF_simple.clicked.connect(self.runSimpleFoam)
        
        #############POSTPROCESS
        self.lePostMainFolder = QLineEdit()
        self.btnPostMainFldr= QPushButton('Select Main Folder')
        self.btnPostMainFldr.clicked.connect(self.openPostMainFolderDialog)

        self.lePostResFolder = QLineEdit()
        self.btnPostResFldr= QPushButton('Select Results Folder')
        self.btnPostResFldr.clicked.connect(self.openPostMainFolderDialog)

        labelPostName= QLabel('CASE NAME:')
        self.lePostName = QLineEdit()

        self.cbPostCoefs1= QCheckBox('Force coeffs CL CD CM to CSV', self)
        self.cbPostRunSF1 = QCheckBox('simpleFoam postprocessing', self)
        
        self.cbPostCoefs2= QCheckBox('Force coeffs all to CSV', self)
        self.cbPostRunSF2 = QCheckBox('simpleFoam postprocessing', self)
        
        self.cbPostQuickPlots1= QCheckBox('Make Quick Plots 1', self)
        self.cbPostRunSF3 = QCheckBox('simpleFoam postprocessing', self)
        self.cbPostYPLUS = QCheckBox('simpleFoam postprocess YPLUS', self)
        
        self.btnPostRun= QPushButton('RUN POSTPROCESSING')
        self.btnPostRun.clicked.connect(self.runPostProcess1)
        
        ################# LAYOUT
        preprocPage = QWidget(self)
        layoutPreproc = QVBoxLayout()
        preprocPage.setLayout(layoutPreproc)


        layoutRun = QVBoxLayout()
        inp1Layout = QHBoxLayout()
        inp1Layout.addWidget(self.leInpMainFolder)
        inp1Layout.addWidget(self.btnMainFldr)
        layoutPreproc.addLayout(inp1Layout)

        layoutPreproc.addWidget(labelRunName)
        layoutPreproc.addWidget(self.leRunName)

        inpVelLayout = QHBoxLayout()
        inpVelLayout.addWidget(labelVelMagn)
        inpVelLayout.addWidget(self.leVelMagn)
        layoutPreproc.addLayout(inpVelLayout)

        inp3Layout = QHBoxLayout()
        inp3Layout.addWidget(self.leInputCaseT)
        inp3Layout.addWidget(self.btnCaseT)
        layoutPreproc.addLayout(inp3Layout)
        
        inp2Layout = QHBoxLayout()
        inp2Layout.addWidget(self.leInputMeshT)
        inp2Layout.addWidget(self.btnMeshT)
        layoutPreproc.addLayout(inp2Layout)



        layoutPreproc.addWidget(labelBetaSweep)
        layoutPreproc.addWidget(self.leBetaRng)
        layoutPreproc.addWidget(self.cbBetaFromZero)


        layoutPreproc.addWidget(labelAlphaSweep)
        layoutPreproc.addWidget(self.leAlphaRng)
        layoutPreproc.addWidget(self.cbAlphaFromZero)


        runPage = QWidget(self)
        layoutRunOF_simple = QVBoxLayout()
        layoutRunOF_simple.addWidget(self.logWindow)
        layoutRunOF_simple.addWidget(self.btnRunOF_simple)
        runPage.setLayout(layoutRunOF_simple)


        self.lePostMainFolder = QLineEdit()
        self.btnPostMainFldr= QPushButton('Select Main Folder')
        self.btnPostMainFldr.clicked.connect(self.openPostMainFolderDialog)

        self.lePostResFolder = QLineEdit()
        self.btnPostResFldr= QPushButton('Select Results Folder')
        self.btnPostResFldr.clicked.connect(self.openPostResFolderDialog)

        labelPostName= QLabel('CASE NAME:')
        self.lePostName = QLineEdit()

        labelPostOptions= QLabel('Postprocessing options:')
        
        postprocPage = QWidget(self)
        
        layoutPostproc = QVBoxLayout()
        post1Layout = QHBoxLayout()
        post1Layout.addWidget(self.lePostMainFolder)
        post1Layout.addWidget(self.btnPostMainFldr)
        post2Layout = QHBoxLayout()
        post2Layout.addWidget(self.lePostResFolder)
        post2Layout.addWidget(self.btnPostResFldr)
        post3Layout = QHBoxLayout()
        post3Layout.addWidget(labelPostName)
        post3Layout.addWidget(self.lePostName)
        post4Layout = QHBoxLayout()
        post4Layout.addWidget(self.cbPostCoefs1)
        post4Layout.addWidget(self.cbPostRunSF1)
        post5Layout = QHBoxLayout()
        post5Layout.addWidget(self.cbPostCoefs2)
        post5Layout.addWidget(self.cbPostRunSF2)
        post6Layout = QHBoxLayout()
        post6Layout.addWidget(self.cbPostQuickPlots1)
        post6Layout.addWidget(self.cbPostRunSF3)
    
        layoutPostproc.addLayout(post1Layout)
        layoutPostproc.addLayout(post2Layout)
        layoutPostproc.addLayout(post3Layout)
        layoutPostproc.addWidget(labelPostOptions)
        layoutPostproc.addLayout(post4Layout)
        layoutPostproc.addLayout(post5Layout)
        layoutPostproc.addLayout(post6Layout)
        layoutPostproc.addWidget(self.cbPostYPLUS)
        layoutPostproc.addWidget(self.btnPostRun)
        # layoutPostproc.addWidget(self.btnRunOF_simple)
        postprocPage.setLayout(layoutPostproc)

        tab.addTab(preprocPage, 'PREPROCESS')
        tab.addTab(runPage, 'RUN simpleFoam')
        tab.addTab(postprocPage, 'POSTPROCESS RESULTS')


        layoutRun.addWidget(tab)

        widget = QWidget()
        widget.setLayout(layoutRun)
        self.setCentralWidget(widget)

        self.settings = QSettings("SC_ENGINEERING", "OpenFOAMCaseRunner")
        self.read_settings()
        
        #sys.stdout = StreamRedirector(self.logWindow)
        #sys.stderr = StreamRedirector(self.logWindow)

        #container = QWidget()
        #container.setLayout(layout)

        # Set the central widget of the Window.
        #self.setCentralWidget(container)


        #        btn = QPushButton("red")
        #btn.pressed.connect(self.activate_tab_1)
        #button_layout.addWidget(btn)
        #self.stacklayout.addWidget(Color("red"))

    def write_settings(self):
        self.settings.setValue("geometry", self.saveGeometry())
        self.settings.setValue("windowState", self.saveState())

    def read_settings(self):
        self.restoreGeometry(self.settings.value("geometry", QByteArray()))
        self.restoreState(self.settings.value("windowState", QByteArray()))
        
    def closeEvent(self, event):
        self.write_settings()
        super().closeEvent(event)
        event.accept()
        
    def openMainFolderDialog(self):
        #QFileDialog.getExistingDirectory(None, 'Select a folder:', 'C:\\', QtGui.QFileDialog.ShowDirsOnly)

        fname = QFileDialog.getExistingDirectory( self,   "Select MAIN FOLDER:")
        self.leInpMainFolder.setText(str(fname))
        self.lePostMainFolder.setText(str(fname))
        self.lePostResFolder.setText(str(fname))
        self.leInputMeshT.setText(str(fname))
        self.leInputCaseT.setText(str(fname))
        self.mainFolder=str(fname)

    def openCaseTDialog(self):
        #QFileDialog.getExistingDirectory(None, 'Select a folder:', 'C:\\', QtGui.QFileDialog.ShowDirsOnly)

        fname = QFileDialog.getExistingDirectory( self,   "Select CASE TEMPLATE FOLDER:",self.mainFolder)
        self.leInputCaseT.setText(str(fname))


    def openMeshTDialog(self):
        #QFileDialog.getExistingDirectory(None, 'Select a folder:', 'C:\\', QtGui.QFileDialog.ShowDirsOnly)

        fname = QFileDialog.getExistingDirectory( self,   "Select MESH TEMPLATE FOLDER:",self.mainFolder)
        self.leInputMeshT.setText(str(fname))

    def openPostMainFolderDialog(self):
        #QFileDialog.getExistingDirectory(None, 'Select a folder:', 'C:\\', QtGui.QFileDialog.ShowDirsOnly)

        fname = QFileDialog.getExistingDirectory( self,   "Select MAIN FOLDER:",self.mainFolder)
        self.lePostMainFolder.setText(str(fname))
        self.lePostResFolder.setText(str(fname))
        self.postMainFolder=str(fname)
        self.postResFolder=str(fname)
        
    def openPostResFolderDialog(self):
        #QFileDialog.getExistingDirectory(None, 'Select a folder:', 'C:\\', QtGui.QFileDialog.ShowDirsOnly)

        fname = QFileDialog.getExistingDirectory( self,   "Select RESULTS FOLDER:",self.postResFolder)
        self.lePostResFolder.setText(str(fname))
        self.postResFolder=str(fname)        
    
    def runSimpleFoam(self):
        print(self.leInpMainFolder.text())
        print(self.leRunName.text())
        print(self.leInputMeshT.text())
        print(self.leInputCaseT.text())
        self.velocityMagnitude=float(self.leVelMagn.text())
        self.baseName0=f'{self.leInpMainFolder.text()}/{self.leRunName.text()}'
        #sys.stdout = OutLog( self.logWindow, sys.stdout)
        #sys.stderr = OutLog( self.logWindow, sys.stderr)
        print(self.cbAlphaFromZero.isChecked())
        aRng=np.array(self.leAlphaRng.text().split(','),dtype=float)
        aRng.sort()
        
        idxPosA=np.array(aRng,dtype=float)>=0
        idxNegA=np.array(aRng,dtype=float)< 0
        alphaFirst=aRng[idxPosA][0]
        aRngPos=aRng[idxPosA]#; aRngPos.sort()
        aRngNeg=aRng[idxNegA]#; aRngNeg.sort()
        aRngNeg=aRngNeg[::-1]

        bRng=np.array(self.leBetaRng.text().split(','),dtype=float)
        
        idxPosB=np.array(bRng,dtype=float)>=0
        idxNegB=np.array(bRng,dtype=float)< 0
        bRngPos=bRng[idxPosB]; bRngPos.sort()
        bRngNeg=bRng[idxNegB]; bRngNeg.sort()
        bRngNeg=bRngNeg[::-1]
        
        bFirst=bRng[0]
        aFirst=aRng[0]
        if self.cbBetaFromZero.isChecked():
            bFirst=bRngPos[0]
        if self.cbAlphaFromZero.isChecked():
            aFirst=aRngPos[0]
        Uinf=self.velocityMagnitude
        firstName=f'{self.baseName0}_v_{Uinf:.3f}_b_{bFirst:.3f}_a_{aFirst:.3f}/'
                
        makeCaseFromTemplates(f'{self.baseName0}_v_{Uinf:.3f}_b_{bFirst:.3f}_a_{aFirst:.3f}/',self.leInputCaseT.text(),self.leInputMeshT.text(),self.velocityMagnitude,aFirst,bFirst)
 
        if self.cbBetaFromZero.isChecked():
            for beta in bRngPos:
                if self.cbAlphaFromZero.isChecked():
                    runAlphaSeq(f'{self.baseName0}_v_{Uinf:.3f}_b_{beta:.3f}_a_{aRngPos[0]:.3f}',self.velocityMagnitude,aRngPos[1::],True)
                    runAlphaSeq(f'{self.baseName0}_v_{Uinf:.3f}_b_{beta:.3f}_a_{aRngPos[0]:.3f}',self.velocityMagnitude,aRngNeg,False)
                else:
                    runAlphaSeq(f'{self.baseName0}_v_{Uinf:.3f}_b_{beta:.3f}_a_{aRng[0]:.3f}',self.velocityMagnitude,aRng[1::],True)
                for beta in bRngNeg:
                    if self.cbAlphaFromZero.isChecked():
                        runAlphaSeq(f'{self.baseName0}_v_{Uinf:.3f}_b_{beta:.3f}_a_{aRngPos[0]:.3f}',self.velocityMagnitude,aRngPos[1::],True)
                        runAlphaSeq(f'{self.baseName0}_v_{Uinf:.3f}_b_{beta:.3f}_a_{aRngPos[0]:.3f}',self.velocityMagnitude,aRngNeg,False)
                else:
                    runAlphaSeq(f'{self.baseName0}_v_{Uinf:.3f}_b_{beta:.3f}_a_{aRng[0]:.3f}',self.velocityMagnitude,aRng[1::],True)
        else:
            for beta in bRng:
                if self.cbAlphaFromZero.isChecked():
                    runAlphaSeq(f'{self.baseName0}_v_{Uinf:.3f}_b_{beta:.3f}_a_{aRngPos[0]:.3f}',self.velocityMagnitude,aRngPos[1::],True)
                    runAlphaSeq(f'{self.baseName0}_v_{Uinf:.3f}_b_{beta:.3f}_a_{aRngPos[0]:.3f}',self.velocityMagnitude,aRngNeg,False)
                else:
                    runAlphaSeq(f'{self.baseName0}_v_{Uinf:.3f}_b_{beta:.3f}_a_{aRng[0]:.3f}',self.velocityMagnitude,aRng[1::],True)
        
        
        #runAlphaSeq('C0012AA_CFMESH3_a_0/',150.0/3.6,[1],False)
        #path='.'
        #p = subprocess.Popen(["python3","runSimpleFoamMPI.py"],shell=False,cwd=getAbsPath(path))
        #p.wait()
        ##### NOT FORWARDING STDOUT
        #self.p = QProcess()
        #self.p.setProcessChannelMode(QProcess.ForwardedChannels);
        #self.p.start("python3", ['runSimpleFoamMPI.py'])
        #WORKS
        #p = subprocess.Popen(['xterm', '-e', 'python3 runSimpleFoamMPI.py ' ]); p.wait();

    def runPostProcess1(self):
        if self.cbPostCoefs1.isChecked():
            extractOpenFOAMClCdCmToCSV(self.postMainFolder,self.lePostName.text(),folderRes=self.postResFolder,runOFPost=self.cbPostRunSF1.isChecked())
        if self.cbPostCoefs2.isChecked():
            extractOpenFOAMCoeffsAllToCSV(self.postMainFolder,self.lePostName.text(),folderRes=self.postResFolder,runOFPost=self.cbPostRunSF2.isChecked())
        if self.cbPostQuickPlots1.isChecked():
            makeOpenFOAMQuickPlots1(self.postMainFolder,self.lePostName.text(),folderRes=self.postResFolder,runOFPost=self.cbPostRunSF3.isChecked())
        if self.cbPostYPLUS.isChecked():
            postProcYPLUS(self.postMainFolder,self.lePostName.text())
app = QApplication(sys.argv)

window = MainWindow()
window.show()

app.exec()
