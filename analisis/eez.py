import geopandas as gpd, numpy as np, rasterio, rasterio.features as rf
from scipy.ndimage import distance_transform_edt
from shapely.geometry import shape
w=gpd.read_file('npm/node_modules/world-atlas/countries-10m.json', layer='countries').set_crs(4326,allow_override=True)
x0,x1,y0,y1,res=86.,146.,-18.,12.,0.02
W,H=int((x1-x0)/res),int((y1-y0)/res)
T=rasterio.transform.from_origin(x0,y1,res,res)
sub=w.cx[x0:x1,y0:y1].reset_index(drop=True)
best=np.full((H,W),np.inf,np.float32); who=np.full((H,W),-1,np.int16)
lat=y1-(np.arange(H)+.5)*res; kx=np.cos(np.radians(lat))[:,None]
for i,r in sub.iterrows():
    m=rf.rasterize([(r.geometry,1)],(H,W),transform=T,fill=0,dtype='uint8',all_touched=True)
    if m.sum()==0: continue
    # anisotropic edt: sampling (dy,dx) in km; use mean cos at domain ~0.99 -> approximate with row-wise scaling later
    d=distance_transform_edt(m==0,sampling=(res*111.32, res*111.32*0.985)).astype(np.float32)
    upd=d<best; best[upd]=d[upd]; who[upd]=i
idn=sub.index[sub.name=='Indonesia'][0]
land=rf.rasterize([(g,1) for g in sub.geometry],(H,W),transform=T,fill=0,dtype='uint8')
mask=((who==idn)&(best<=370.4)&(land==0)).astype('uint8')
polys=[shape(g) for g,v in rf.shapes(mask,mask=mask==1,transform=T) if v==1]
g=gpd.GeoSeries(polys,crs=4326).union_all()
gpd.GeoDataFrame(geometry=[g],crs=4326).to_file('eez_approx.gpkg')
sub.to_file('countries_sub.gpkg')
print('ok', g.bounds)
