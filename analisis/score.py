import pandas as pd, numpy as np
S=pd.read_csv('units_stats.csv')
S['eko_ha']=S.terumbu_ha+S.lamun_ha
S['dens_eko']=S.eko_ha/S.luas_km2   # ha per km2
S['dens_alki']=S.alki_km/S.luas_km2*1000  # km per 1000 km2
S['p_eut']=S.p_K3+S.p_K4
CT={'W07','W08','W09','W10','W11','W12','W13','W14','W15','W16','P19','P20'}
nz=S.loc[S.dens_eko>0,'dens_eko']; q1,q2=nz.quantile([1/3,2/3])
def habitat(r):
    if r.dens_eko>=q2: c=3
    elif r.dens_eko>=q1: c=2
    else: c=1
    d=3 if r.zona=='HD' else (2 if r.p_highrelief>=0.3 and r.zona in('BT','AB') else 1)
    return max(c,d)
def nursery(r):
    s=1
    if r.dens_eko>=q1: s+=1
    if r.p_K2>=0.5 or r.p_K1>=0.5 or r.p_eut>=0.1: s+=1
    return s
def prod(r): return 3 if r.chl>=0.5 else (2 if r.chl>=0.25 else 1)
def biodiv(r): return 3 if r.kode in CT else 2
S['f_habitat']=S.apply(habitat,axis=1); S['f_asuhan']=S.apply(nursery,axis=1); S['f_prod']=S.apply(prod,axis=1); S['f_biodiv']=S.apply(biodiv,axis=1)
S['nilai_skor']=S[['f_habitat','f_asuhan','f_prod','f_biodiv']].sum(axis=1)
S['nilai']=pd.cut(S.nilai_skor,[0,5,8,12],labels=['Rendah','Sedang','Tinggi']).astype(str)
# tekanan
nza=S.loc[S.dens_alki>0,'dens_alki'].median()
def t_ship(r): return 1 if r.dens_alki==0 else (2 if r.dens_alki<nza else 3)
def t_wq(r):
    if r.ikal_n==0: return 1
    if r.ikal_bad/r.ikal_n>=0.1 or r.ikal_mean<50: return 3
    return 2 if (r.ikal_mean<70 or r.ikal_bad>0) else 1
def t_land(r):
    s=3 if r.p_eut>=0.2 else (2 if r.p_eut>=0.05 or (r.zona=='PP' and r.kerangka=='Paparan Sunda') else 1)
    if r.sampah_n>0 and r.sampah_kgb>=50: s=max(s,3)
    return s
S['t_pelayaran']=S.apply(t_ship,axis=1); S['t_kualitas_air']=S.apply(t_wq,axis=1); S['t_daratan']=S.apply(t_land,axis=1)
S['tekanan_skor']=S[['t_pelayaran','t_kualitas_air','t_daratan']].sum(axis=1)
S['tekanan']=pd.cut(S.tekanan_skor,[0,4,6,9],labels=['Rendah','Sedang','Tinggi']).astype(str)
def sens(r):
    if r.dens_eko>=q2: return 'Tinggi'
    if r.dens_eko>=q1 or r.zona in ('PP','PT') and r.eko_ha>0: return 'Sedang'
    return 'Rendah'
S['sensitivitas']=S.apply(sens,axis=1)
M={('Tinggi','Rendah'):'Sedang',('Tinggi','Sedang'):'Tinggi',('Tinggi','Tinggi'):'Tinggi',('Sedang','Rendah'):'Rendah',('Sedang','Sedang'):'Sedang',('Sedang','Tinggi'):'Tinggi',('Rendah','Rendah'):'Rendah',('Rendah','Sedang'):'Rendah',('Rendah','Tinggi'):'Sedang'}
S['kerentanan']=S.apply(lambda r:M[(r.tekanan,r.sensitivitas)],axis=1)
def arah(r):
    hi=r.nilai=='Tinggi'; kv=r.kerentanan=='Tinggi'
    return {(True,False):'Perlindungan',(True,True):'Pemulihan',(False,False):'Pemanfaatan berkelanjutan',(False,True):'Pengendalian tekanan'}[(hi,kv)]
S['arahan']=S.apply(arah,axis=1)
S.to_csv('units_scored.csv',index=False)
print('q1,q2',q1,q2,'alki median',nza)
pd.set_option('display.width',250)
print(S[['unit','luas_km2','chl','dens_eko','dens_alki','p_eut','ikal_n','ikal_mean','f_habitat','f_asuhan','f_prod','f_biodiv','nilai_skor','nilai','t_pelayaran','t_kualitas_air','t_daratan','tekanan','sensitivitas','kerentanan','arahan']].round(2).to_string())
print(S.nilai.value_counts(),S.kerentanan.value_counts(),S.arahan.value_counts())
