import geopandas as gpd, pandas as pd, warnings; warnings.filterwarnings('ignore')
from shapely.ops import unary_union
EA='+proj=collg +lon_0=118 +datum=WGS84 +units=m'
U=gpd.read_file('units_sp_raw.gpkg').to_crs(EA)
O=gpd.read_file('overlay_u.gpkg').to_crs(EA)
dropped=[]
for i,r in U[U.nparts>1].iterrows():
    others=unary_union(U.drop(index=i).geometry.values)
    g=r.geometry.buffer(400).buffer(-400).difference(others).union(r.geometry)
    parts=sorted(getattr(g,'geoms',[g]),key=lambda p:p.area,reverse=True)
    for p in parts[1:]: dropped.append((r.unit,round(p.area/1e6,3)))
    U.at[i,'geometry']=parts[0]
U['nparts']=U.geometry.apply(lambda g: len(getattr(g,'geoms',[g])))
U['luas_km2']=U.area/1e6
print('multipart now',(U.nparts>1).sum(),'dropped',dropped)
# clip overlay pieces to final units
O2=gpd.overlay(O.drop(columns=['unit']),U[['unit','geometry']],how='intersection',keep_geom_type=True)
O2=O2[O2.area>1e4]; O2['luas_km2']=O2.area/1e6; O2['zona']=O2.unit.str.split('-').str[1]
O2['kode']=O2.unit.str[:3]
W=gpd.read_file('wilayah.gpkg'); O2['wilayah']=O2.kode.map(dict(zip(W.kode,W.nama))); O2['kerangka']=O2.kode.map(dict(zip(W.kode,W.kerangka)))
O2.to_crs(4326).to_file('overlay_u.gpkg')
U.to_crs(4326).to_file('units_sp.gpkg')
print(len(U), round(U.luas_km2.sum()), round(O2.luas_km2.sum()), U.groupby('kode').size().to_dict())
