import os
import shutil
from glob import glob
import distutils
from distutils import dir_util
import numpy as np
import tqdm
import shlex
import subprocess

def makeDirs(path,clean=False):
    try:
        os.makedirs(path)
    except:
        if clean:
            shutil.rmtree(path)
            os.makedirs(path)
        pass



def getAbsPath(r_path):  
    abs_path = ''
    try:
        root = os.path.dirname(os.getcwd())
        rel_path = os.path.join(".", r_path)

        abs_path = os.path.join(os.getcwd(), r_path)
        #os.chdir(abs_path)
        #ack = 0
    except Exception as details:
        print('problem to get to the path '+r_path+' (0001) : ' + str(details))
    return abs_path


def get_immediate_subdirectories(a_dir):
    return [name for name in os.listdir(a_dir) if os.path.isdir(os.path.join(a_dir, name))]

def replaceLineInDict(fname,lineOld,lineNew,skipRows=0,term="\n"):
    lineCount=0
    s = open(fname,"r")
    data=s.readlines()
    s.close()
    for i in range(skipRows,len(data)):
        line=data[i]
        if lineOld in data[i]:
            data[i]=lineNew+term
            print('replaced : {:s}  with: {:s}'.format(lineOld,lineNew))

    s = open(fname,"w")
    s.writelines(data)
    s.close()

def replaceLinesInDict(fname,rDict,skipRows=0,term="\n"):
    lineCount=0
    s = open(fname,"r")
    data=s.readlines()
    s.close()
    linesOld=rDict.keys()
    for i in range(skipRows,len(data)):
        line=data[i]
        for lineOld in linesOld:
            if lineOld in data[i]:
                data[i]=rDict[lineOld]+term
                print('replaced : {:s}  with: {:s}'.format(lineOld,rDict[lineOld]))

    s = open(fname,"w")
    s.writelines(data)
    s.close()
    
    
def npArrayToString(arr,delimiter=' '):
    return str(arr).replace('[','').replace(']','')

def findMaxTimeInFolder(path,prn='processor0/'):
    tmax=0
    timesStr=get_immediate_subdirectories(path+prn)
    times=np.empty(0,dtype=np.int)

    for i in timesStr:
        try:
            times=np.append(times,int(i))
        except:
            pass
    return str(times.max())

def findNProc(path):
    paths=get_immediate_subdirectories(path)
    nproc=0
    for i in paths:
        if 'processor' in i:
            nproc+=1
    return nproc

def copyCase(pathOld,pathNew,tt=None):
    cccDict={'location    ':'''location    "0/uniform";''', 'value':  'value           0;','index':'index           0;','name':'name            "0";'}
    makeDirs(pathNew,True)

    distutils.dir_util.copy_tree(pathOld+'constant/',pathNew+'constant/')
    distutils.dir_util.copy_tree(pathOld+'system/',pathNew+'system/')

    if tt is not None:
        tmax=tt
    else:
        tmax=findMaxTimeInFolder(pathOld)#########+'processor{:d}/'.format(0))

    nproc=findNProc(pathOld)
    

    for i in tqdm.tqdm(range(0,nproc)):
        procPathOld=pathOld+'processor{:d}/'.format(i)
        procPathNew=pathNew+'processor{:d}/'.format(i)

        makeDirs(procPathNew)
        distutils.dir_util.copy_tree(procPathOld+str(tmax)+'/',procPathNew+'0/')
        distutils.dir_util.copy_tree(procPathOld+'constant/',procPathNew+'constant/')

    
        #try:
            #replaceLinesInDict(procPathNew+'0/uniform/time',cccDict)
        #except:
            #pass

def getVelocityEuler(vm,roll,pitch,yaw):
	a=np.deg2rad(yaw)
	b=np.deg2rad(pitch)
	c=np.deg2rad(roll)
	VEC=np.array([vm,0,0])
	sin=np.sin
	cos=np.cos
	sina=sin(a)
	cosa=cos(a)
	sinb=sin(b)
	cosb=cos(b)
	sinc=sin(c)
	cosc=cos(c)
	RM=np.array(\
	[\
	[cosb*cosa, sinc*sinb*cosa - cosc*sina , cosc*sinb*cosa + sinc*sina],\
	[cosb*sina, sinc*sinb*sina + cosc*cosa, cosc*sinb*sina - sinc*cosa],\
	[- sinb, sinc*cosb, cosc*cosb],\
	])
	return np.dot(VEC,RM)

 
def changeCaseVelocity(path,Uinf,alphaDeg,betaDeg=0.0,tToFix=None):
    alpha=np.deg2rad(alphaDeg)
    beta=np.deg2rad(betaDeg)
    
    if isinstance(Uinf,np.ndarray):
        U=Uinf.copy()
        yDir=np.array([0.,1.,0.])
        dirDrag=U/np.linalg.norm(U)
        dirLift=np.cross(dirDrag,yDir)
    else:
        U=getVelocityEuler(Uinf,0.,alphaDeg,betaDeg)
        dirDrag=np.array([np.cos(alpha), 0 , np.sin(alpha)])
        dirLift=np.array([-np.sin(alpha), 0 , np.cos(alpha)])

    replaceLinesInDict(path+'system/controlDict',{'liftDir':'liftDir ({:s});'.format(npArrayToString(dirLift)),'dragDir':'dragDir ({:s});'.format(npArrayToString(dirDrag)) })  
    
    replaceLinesInDict(path+'system/changeDictionaryDict',{'freestreamValue uniform':'freestreamValue uniform ({:s});'.format(npArrayToString(U))})  

    try:
        replaceLinesInDict(path+'system/fvOptions',{'inletVelocity':'inletVelocity   ({:s});'.format(npArrayToString(U))}) 
    except:
        print(f'skipping: {path}system/fvOptions')
    #replaceLinesInDict(path+'system/forceCoeffs',{'liftDir':'liftDir ({:s});'.format(npArrayToString(dirLift)),'dragDir':'dragDir ({:s});'.format(npArrayToString(dirDrag)) })


    tmax=0
    if tToFix is not None:
        tmax=findMaxTimeInFolder(path)
    prn=findNProc(path)
    freeStream='freestreamValue uniform ( {:s} );'.format(npArrayToString(U))

    for i in range(0,prn):
        replaceLineInDict(path+'processor{:d}/{:d}/uniform/time'.format(i,tmax),'value','value    0;')
        replaceLineInDict(path+'processor{:d}/{:d}/uniform/time'.format(i,tmax),'index','index    0;')
        replaceLineInDict(path+'processor{:d}/{:d}/uniform/time'.format(i,tmax),'name','name    "0";')
        replaceLineInDict(path+'processor{:d}/{:d}/uniform/time'.format(i,tmax),'location','location    "0/uniform"; ')
        #replaceLineInDict(path+'processor{:d}/{:d}/U'.format(i,tmax),'freestreamValue uniform (',freeStream)
        #replaceLineInDict(path+'processor{:d}/{:d}/U'.format(i,tmax),'freestreamValue nonuniform 0(',freeStream)

    p = subprocess.Popen(shlex.split("mpirun -np {:d} changeDictionary -parallel".format(prn)), shell=False,cwd=getAbsPath(path))
    p.wait()
    
def makeCaseFromTemplates(pathNew,pathCase,pathMesh,Uinf,alphaDeg,betaDeg=0.0):
    alpha=np.deg2rad(alphaDeg)
    beta=np.deg2rad(betaDeg)
    makeDirs(pathNew,True)
    distutils.dir_util.copy_tree(pathCase,pathNew)
    distutils.dir_util.copy_tree(pathMesh,f'{pathNew}constant/')
    if isinstance(Uinf,np.ndarray):
        U=Uinf.copy()
        yDir=np.array([0.,1.,0.])
        dirDrag=U/np.linalg.norm(U)
        dirLift=np.cross(dirDrag,yDir)
    else:
        U=getVelocityEuler(Uinf,0.,alphaDeg,betaDeg)
        dirDrag=np.array([np.cos(alpha), 0 , np.sin(alpha)])
        dirLift=np.array([-np.sin(alpha), 0 , np.cos(alpha)])

    replaceLinesInDict(pathNew+'system/controlDict',{'liftDir':'liftDir ({:s});'.format(npArrayToString(dirLift)),'dragDir':'dragDir ({:s});'.format(npArrayToString(dirDrag)) })  
    replaceLinesInDict(pathNew+'system/changeDictionaryDict',{'freestreamValue uniform':'freestreamValue uniform ({:s});'.format(npArrayToString(U))})  
    p = subprocess.Popen(shlex.split("changeDictionary"), shell=False,cwd=getAbsPath(pathNew))
    p.wait()
    p = subprocess.Popen(shlex.split("decomposePar"), shell=False,cwd=getAbsPath(pathNew))
    p.wait()
    


def runCase(path):
	prn=findNProc(path)
	p = subprocess.Popen(shlex.split("mpirun -np {:d} simpleFoam -parallel".format(prn)), shell=False,cwd=getAbsPath(path))
	p.wait()

def fixPath(path):
	#if 
	return 	path+'/'  if path[-1]!='/' else path

def changePathAlpha(path,aNew):
	x=path.rsplit('_')
	x.pop()
	x.append(str(aNew))
	return fixPath(os.path.abspath( '_'.join(x) ))

def runAlphaSeq(path0,Uinf,rng,runFirst=True):
	if runFirst:
		runCase(path0)
	alpha=rng[0]
	pathNew=changePathAlpha(path0,alpha)
	copyCase(path0,pathNew)
	changeCaseVelocity(pathNew,Uinf,alpha)
	runCase(pathNew)
	for i in range(1,len(rng)):
		alpha=rng[i]
		pathOld=changePathAlpha(path0,rng[i-1])
		pathNew=changePathAlpha(path0,rng[i])
		copyCase(pathOld,pathNew)
		changeCaseVelocity(pathNew,Uinf,alpha)
		runCase(pathNew)		

              
if __name__ == '__main__':
    pathOld = input("Case to copy: ") 
    pathNew = input("Case to make: ")
    copyCase(pathOld,pathNew)
#runAlphaSeq('airfoils/LS0317_COARSE_a_0/',40.,np.linspace(1,15,15,dtype=np.int))
