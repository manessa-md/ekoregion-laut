import geopandas as gpd, pandas as pd, numpy as np, warnings
from shapely.geometry import box, Polygon
from shapely import make_valid
warnings.filterwarnings('ignore')
D='../data/'
EA='+proj=collg +lon_0=118 +datum=WGS84 +units=m'
eez=gpd.read_file('eez_approx.gpkg').to_crs(4326)
E_=gpd.read_file(D+'ekoregion_250.topojson').set_crs(4326)
E_['geometry']=E_.geometry.apply(make_valid)
# cluster codes
def clus(r):
    t=(r.klorofil_mg_m3,r.arus_m_s)
    return {(0.154,0.414):'K1',(0.459,0.078):'K5',(0.196,0.086):'K0',(0.36,0.116):'K2',(7.055,0.065):'K3',(4.698,0.06):'K4'}[t]
E_['klaster']=E_.apply(clus,axis=1)
zmap={'Shelf':'PP','Plateau':'PT','Bathyal':'BT','Abyssal':'AB','Hadal':'HD'}
E_['zona']=E_.morfologi.str.split().str[0].map(zmap)
E_['regim']=E_.trofik.str[0]+E_.arus.map({'Low-current':'L','High-current':'K'})
E_['regim']=E_.regim.str.replace('ML','ML')
# wilayah perairan from IHO
I=gpd.read_file(D+'iho.topojson').set_crs(4326); I['geometry']=I.geometry.apply(make_valid)
m={'Malacca Strait':'S01','Singapore Strait':'S01','Java Sea':'S04','Andaman or Burma Sea':'S05','Bay of Bengal':'S05',
'Makassar Strait':'W07','Celebes Sea':'W08','Sulu Sea':'W08','Gulf of Tomini':'W09','Molukka Sea':'W10','Halmahera Sea':'W11',
'Ceram Sea':'W12','Banda Sea':'W13','Flores Sea':'W14','Bali Sea':'W14','Gulf of Boni':'W14','Savu Sea':'W15','Timor Sea':'P17','Arafura Sea':'P18',
'North Pacific Ocean':'P20','South Pacific Ocean':'P20','Philippine Sea':'P20','Gulf of Thailand':'S02'}
parts=[]
for _,r in I.iterrows():
    n=r['name']; g=r.geometry
    if n=='South China Sea':
        parts+= [('S02',g.intersection(box(80,3,150,30))),('S03',g.difference(box(80,3,150,30)))]
    elif n=='Indian Ocean':
        parts+= [('S05',g.intersection(box(80,-30,105.8,30))),('S06',g.intersection(box(105.8,-30,115.8,30))),('W16',g.intersection(box(115.8,-30,150,30)))]
    elif n in m: parts.append((m[n],g))
W=gpd.GeoDataFrame(parts,columns=['kode','geometry'],crs=4326).dissolve('kode').reset_index()
cend=Polygon([(134.0,-0.85),(136.4,-0.85),(137.95,-1.45),(137.95,-3.8),(134.0,-3.8)])
pac=W.loc[W.kode=='P20','geometry'].iloc[0]
cend=cend.intersection(pac)
W['geometry']=W.apply(lambda r: r.geometry.difference(cend) if r.kode=='P20' else r.geometry,axis=1)
W=pd.concat([W,gpd.GeoDataFrame([('P19',cend)],columns=['kode','geometry'],crs=4326)],ignore_index=True)
W['geometry']=W.geometry.intersection(eez.geometry.iloc[0])
W=W[~W.is_empty]
# leftover eez not covered -> nearest wilayah
left=gpd.GeoDataFrame(geometry=[eez.geometry.iloc[0].difference(W.union_all())],crs=4326).explode(index_parts=False)
left=left[left.to_crs(EA).area>1e6]
if len(left):
    lp=left.to_crs(EA); wp=W.to_crs(EA)
    j=gpd.sjoin_nearest(lp,wp[['kode','geometry']],how='left').to_crs(4326)
    W=pd.concat([W,j[['kode','geometry']]]).dissolve('kode').reset_index()
names={'S01':'Selat Malaka','S02':'Laut Natuna Utara','S03':'Laut Natuna dan Selat Karimata','S04':'Laut Jawa','S05':'Samudra Hindia barat Sumatra','S06':'Samudra Hindia selatan Jawa','W07':'Selat Makassar','W08':'Laut Sulawesi','W09':'Teluk Tomini','W10':'Laut Maluku','W11':'Laut Halmahera','W12':'Laut Seram','W13':'Laut Banda','W14':'Laut Flores dan Laut Bali','W15':'Laut Sawu','W16':'Samudra Hindia selatan Nusa Tenggara','P17':'Laut Timor','P18':'Laut Arafura','P19':'Teluk Cenderawasih','P20':'Samudra Pasifik utara Papua'}
W['nama']=W.kode.map(names); W['kerangka']=W.kode.str[0].map({'S':'Paparan Sunda','W':'Wallacea','P':'Sahul-Papua'})
W.to_file('wilayah.gpkg')
# overlay eco x wilayah
E_=E_.clip(eez)
O=gpd.overlay(E_[['eid','nama','morfologi','zona','regim','klaster','trofik','arus','salinitas_psu','klorofil_mg_m3','arus_m_s','sst_c','geometry']],W[['kode','nama','kerangka','geometry']].rename(columns={'nama':'wilayah'}),how='intersection',keep_geom_type=True)
O['luas_km2']=O.to_crs(EA).area/1e6
O=O[O.luas_km2>0.01]
O['unit']=O.kode+'-'+O.zona
O.to_file('overlay.gpkg')
print(W[['kode','nama']].assign(luas=W.to_crs(EA).area/1e6).round(0).to_string())
print('eez area',eez.to_crs(EA).area.sum()/1e6,'eco in eez',O.luas_km2.sum())
print(O.groupby('unit').luas_km2.sum().round(0).to_string())
