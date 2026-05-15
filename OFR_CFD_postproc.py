import numpy as np
import matplotlib.pyplot as plt
import os
import subprocess, shlex


def findNProc(path):
    def get_immediate_subdirectories(a_dir):
        return [name for name in os.listdir(a_dir) if os.path.isdir(os.path.join(a_dir, name))]
    paths=get_immediate_subdirectories(path)
    nproc=0
    for i in paths:
        if 'processor' in i:
            nproc+=1
    return nproc

def postProcYPLUS(folder,cname):
    prn=findNProc(folder)
    flist=os.listdir(folder)
    for lname in flist:
        if cname in lname:
            if os.path.isdir(os.path.join(folder,lname)):
                try:
                    p = subprocess.Popen(shlex.split(f"mpirun -np {prn} simpleFoam -postProcess -parallel -latestTime -fields '(U p )' -func yPlus -dict {os.path.join(folder,lname)}/system/controlDict -case {os.path.join(folder,lname)}"), shell=False)
                    p.wait()
                except:
                    pass




def findOpenFoamRunsAlphaInFolder(folder,cname):
    flist=os.listdir(folder)
    aoas=[]
    aoaf=[]

    for lname in flist:
        if cname in lname:
            if os.path.isdir(os.path.join(folder,lname)):
                try:
                    astr=lname.split('_')[-1]
                    aoaf.append(float(astr))
                    aoas.append(astr)
                except:
                    pass

    n=len(aoas)
    coef={}
    alpha=np.array(aoaf)
    idx=list(np.argsort(alpha))
    return alpha[idx]

def extractOpenFOAMCoeffsForce(folder,cname,runOFPost=True):
    prn=findNProc(folder)
    flist=os.listdir(folder)
    aoas=[]
    aoaf=[]

    for lname in flist:
        if cname in lname:
            if os.path.isdir(os.path.join(folder,lname)):
                try:
                    if runOFPost:
                        p = subprocess.Popen(shlex.split(f"mpirun -np {prn} simpleFoam -postProcess -parallel -latestTime -fields '(U p )'  -case {os.path.join(folder,lname)}"), shell=False)
                        p.wait()
                    else:
                        print(f'Skipping OF post processing case: {os.path.join(folder,lname)}')
                except:
                    pass

    for lname in flist:
        if cname in lname:
            if os.path.isdir(os.path.join(folder,lname)):
                try:
                    astr=lname.split('_')[-1]
                    aoaf.append(float(astr))
                    aoas.append(astr)
                except:
                    pass

    n=len(aoas)
    coef={}
    alpha=np.array(aoaf)
    idx=list(np.argsort(alpha))

    alphaRad=np.deg2rad(float(aoas[0]))
    fname=cname+'_a_'+aoas[0]
    objsAll0=os.listdir(f'{os.path.join(folder,fname)}/postProcessing/')
    objsAll=[o for o in objsAll0 if 'yPlus' not in o]
    
    objs=[ o.removeprefix('force_') for o in objsAll]
    #objs=['aircraft']#,'wing','tail','vtu','htu','fuselage','nacelle1','nacelle2']#,'wing_2','wing_3','wing_4','wing_5','fuselage']#,'tail']


    #alpha[idx]
    coef={}
    coef['Cl']={}
    coef['Cd']={}
    coef['Cs']={}
    coef['Cl_s']={}
    coef['Cd_s']={}
    coef['CmRoll']={}
    coef['CmPitch']={}
    coef['CmYaw']={}
    coef['t']={}
    for o in objs:
        coef['Cl'][o]=np.zeros(n)
        coef['Cd'][o]=np.zeros(n)
        coef['Cl_s'][o]=np.zeros(n)
        coef['Cd_s'][o]=np.zeros(n)
        coef['Cs'][o]=np.zeros(n)
        coef['CmRoll'][o]=np.zeros(n)
        coef['CmPitch'][o]=np.zeros(n)
        coef['CmYaw'][o]=np.zeros(n)
        coef['t'][o]=np.zeros(n)
    for i in idx:
        alphaRad=np.deg2rad(float(aoas[i]))
        fname=cname+'_a_'+aoas[i]
        for o in objs:
            pname=f'{os.path.join(folder,fname)}/postProcessing/force_{o}/'
            timess=os.listdir(pname)
            times=[]
            for t in timess:
                try:
                    times.append(int(t))
                except:
                    pass
            timeMax=timess[np.argmax(times)]
            pathCoeff=f'{pname}/{timeMax}/'
            coefFilesAll=os.listdir(pathCoeff)
            coefFilesAll.sort()
            coefFile=coefFilesAll[-1]
            with open(pathCoeff+'/'+coefFile, 'r') as f:
                linesAll=f.read().splitlines()
                dataLine=linesAll[-1]

            CofR=np.zeros(3)
            for line in linesAll[0:13]:
                if 'CofR' in line:
                    
                    CofR=np.array(line.split(':')[1].strip('( )').rsplit(),dtype=float)
                    
                
            data=dataLine.split()


            # Time  Cd  Cs Cl  CmRoll   CmPitch     CmYaw      Cd(f)                   	Cd(r)                   	Cs(f)                   	Cs(r)                   	Cl(f)                   	Cl(r)                   
            
            
            
            
            
            
            
            # Time                  	Cd                      	Cd(f)                   	Cd(r)                   	Cl                      	Cl(f)                   	Cl(r)                   	CmPitch                 	CmRoll                  	CmYaw                   	Cs                      	Cs(f)                   	Cs(r)                   
            coef['t'][o][i] =float(data[0])
            coef['Cd_s'][o][i]=float(data[1])
            coef['Cs'][o][i]=float(data[10])
            coef['Cl_s'][o][i]=float(data[4])
            coef['CmRoll'][o][i]=float(data[8])
            coef['CmPitch'][o][i]=float(data[7])
            coef['CmYaw'][o][i]=float(data[9])
            
            #coef['Cl'][o][i]=np.cos(alphaRad)*coef['Cl_s'][o][i] - np.sin(alphaRad)*coef['Cd_s'][o][i]
            #coef['Cd'][o][i]=np.cos(alphaRad)*coef['Cd_s'][o][i] + np.sin(alphaRad)*coef['Cl_s'][o][i]
            
            coef['Cl'][o][i]=coef['Cl_s'][o][i]
            coef['Cd'][o][i]=coef['Cd_s'][o][i]
    for o in objs:
        coef['Cs'][o]=coef['Cs'][o][idx]
        coef['Cl'][o]=coef['Cl'][o][idx]
        coef['Cd'][o]=coef['Cd'][o][idx]
        coef['CmRoll'][o]=coef['CmRoll'][o][idx]
        coef['CmPitch'][o]=coef['CmPitch'][o][idx]
        coef['CmYaw'][o]=coef['CmYaw'][o][idx]

    return coef

def extractOpenFOAMClCdCmToCSV(folder,cname,folderRes=None,runOFPost=True):
    if folderRes is None:
        folderRes=folder
    coef=extractOpenFOAMCoeffsForce(folder,cname,runOFPost)
    objs=coef['t'].keys()
    head=['alpha']+[[ f'Cl {o}',f'Cd {o}', f'CmPitch {o}' ] for o in objs][0]
    res=np.vstack ( [findOpenFoamRunsAlphaInFolder(folder,cname) , [ [coef['Cl'][o], coef['Cd'][o], coef['CmPitch'][o]] for o in objs][0] ]).T
    np.savetxt(f'{os.path.realpath(folderRes)}/{cname}_CL_CD_CM_COEFFICIENTS.csv' ,res,header= '; '.join(map(str,head)) ,delimiter=';' )

def extractOpenFOAMCoeffsAllToCSV(folder,cname,folderRes=None,runOFPost=True):
    if folderRes is None:
        folderRes=folder
    coef=extractOpenFOAMCoeffsForce(folder,cname,runOFPost)
    objs=coef['t'].keys()
    head=['alpha']+[[ f'Cl {o}',f'Cd {o}',f'Cs {o}', f'CmRoll {o}', f'CmPitch {o}', f'CmYaw {o}' ] for o in objs][0]
    res=np.vstack ( [findOpenFoamRunsAlphaInFolder(folder,cname) , [ [coef['Cl'][o], coef['Cd'][o], coef['Cs'][o], coef['CmRoll'][o], coef['CmPitch'][o], coef['CmYaw'][o]] for o in objs][0] ]).T
    np.savetxt(f'{os.path.realpath(folderRes)}/{cname}_ALL_COEFFICIENTS.csv' ,res,header= '; '.join(map(str,head)) ,delimiter=';' )



def makeOpenFOAMQuickPlots1(folder,cname,folderRes,runOFPost=True):
    coef=extractOpenFOAMCoeffsForce(folder,cname,runOFPost)
    objs=coef['t'].keys()
    alpha=findOpenFoamRunsAlphaInFolder(folder,cname)
    resDict={}

    for c in ['Cl','Cd','CmPitch']:
        j=0
        resDict[c]=np.zeros((len(alpha),1+len(objs)))
        resDict[c][:,j]=alpha#[np.newaxis].T
        plt.clf()
        for o in objs:
            j+=1
            resDict[c][:,j]=coef[c][o]#[np.newaxis].T
            
            plt.plot(alpha,coef[c][o],linewidth=2,label=o)
        plt.title(f'{cname} : {c} = ('+r"$\alpha$"+ ')'   )
        plt.xlabel(r"$\alpha$ [deg]")
        plt.xlabel(f'{c} [-]')
        plt.grid(True)
        plt.legend(bbox_to_anchor=(0,1.02,1,0.2), loc="lower left", mode="expand", borderaxespad=0, ncol=3)
    #	plt.legend()
        plt.savefig(f'{os.path.realpath(folderRes)}/{cname}_{c}.png')
        np.savetxt(f'{os.path.realpath(folderRes)}/{cname}_{c}.txt',resDict[c],header='#alpha '+' '.join(objs))
        
    plt.clf()
    for o in objs:
        plt.plot(coef['Cd'][o],coef['Cl'][o],linewidth=2,label=o)
    plt.xlabel('Cd [-]')
    plt.ylabel('Cl [-]')
    plt.title(f'{cname} :  Cl = (Cd) ')
    plt.grid(True)
    plt.legend(bbox_to_anchor=(0,1.02,1,0.2), loc="lower left", mode="expand", borderaxespad=0, ncol=3)
    plt.savefig(f'{os.path.realpath(folderRes)}/{cname}_polar.png')

    plt.clf()
    for o in objs:

        plt.plot(alpha, coef['Cl'][o]/coef['Cd'][o],linewidth=2,label=o)
    plt.xlabel(r"$\alpha$ [deg]")
    plt.ylabel(f'L/D')
    plt.title(f'{cname} :  L/D = ('+r"$\alpha$"+ ')'   )
    plt.grid(True)
    plt.legend(bbox_to_anchor=(0,1.02,1,0.2), loc="lower left", mode="expand", borderaxespad=0, ncol=3)
    plt.savefig(f'{os.path.realpath(folderRes)}/{cname}_liftToDrag.png')


    plt.clf()
    for o in objs:

        plt.plot(coef['Cl'][o], coef['Cl'][o]/coef['Cd'][o],linewidth=2,label=o)
    plt.xlabel('Cl')
    plt.ylabel(f'L/D')
    plt.title(f'{cname} : L/D = (Cl)')
    plt.grid(True)
    plt.legend(bbox_to_anchor=(0,1.02,1,0.2), loc="lower left", mode="expand", borderaxespad=0, ncol=3)
    plt.savefig(f'{os.path.realpath(folderRes)}/{cname}_liftToDragOverCl.png')






