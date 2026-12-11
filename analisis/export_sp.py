import geopandas as gpd, pandas as pd
U=gpd.read_file('units.gpkg').to_crs(4326); S=pd.read_csv('units_scored.csv')
zn={'PP':'Paparan','PT':'Plato','BT':'Batial','AB':'Abisal','HD':'Hadal'}
kl={'K0':'oseanik','K1':'arus kuat','K2':'upwelling','K3':'eutrofik','K4':'pesisir','K5':'limpasan'}
order={'PP':0,'PT':1,'BT':2,'AB':3,'HD':4}
def nama(r):
    suf=r.unit.split('-')[2][2:]
    return f"{zn[r.zona]} {r.wilayah}, {kl[r.kdom]}"+(f" ({suf})" if suf else '')
S['nama_unit']=S.apply(nama,axis=1)
S['zo']=S.zona.map(order); S['kn']=S.kode.str[1:].astype(int)
S=S.sort_values(['kn','zo','unit']).drop(columns=['zo','kn'])
S.to_csv('units_sorted.csv',index=False)
cols=['unit','nama_unit','kode','wilayah','kerangka','zona','kdom','luas_km2','chl','spl','sal','arus','p_K0','p_K1','p_K2','p_K3','p_K4','p_K5','morf_top','d_dom','terumbu_ha','kba_platform','kba_dinding','kba_samudra','lamun_ha','kk_ha','kk_inti_ha','alki_km','batas_belum_final','ikal_n','ikal_mean','ikal_bad','sampah_n','sampah_kgb','f_habitat','f_asuhan','f_prod','f_biodiv','nilai_skor','nilai','t_pelayaran','t_kualitas_air','t_daratan','tekanan_skor','tekanan','sensitivitas','kerentanan','arahan']
G=U[['unit','geometry']].merge(S[cols],on='unit')
G=G.set_index('unit').loc[S.unit].reset_index()
from shapely.geometry import MultiPolygon
G['geometry']=G.geometry.apply(lambda g: g.geoms[0] if isinstance(g,MultiPolygon) and len(g.geoms)==1 else g)
assert (G.geometry.geom_type=='Polygon').all()
import os
for f in os.listdir('out'): os.remove('out/'+f)
G.to_file('out/Unit_Ekoregion_Laut_147unit.gpkg',layer='unit_ekoregion_laut')
S[cols].round(4).to_csv('out/Atribut_Unit_Ekoregion_Laut.csv',index=False)
print(len(G), G.geometry.geom_type.value_counts().to_dict())
print(S[['unit','nama_unit']].head(8).to_string())
