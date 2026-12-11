import geopandas as gpd, pandas as pd, numpy as np, warnings, json; warnings.filterwarnings('ignore')
from shapely import make_valid
EA='+proj=collg +lon_0=118 +datum=WGS84 +units=m'
D='../data/'
O=gpd.read_file('overlay_u.gpkg').to_crs(EA)
W=gpd.read_file('wilayah.gpkg').to_crs(EA)
U=gpd.read_file('units_sp.gpkg').to_crs(EA)[['unit','kode','wilayah','kerangka','zona','kdom','luas_km2','geometry']]
# oceanography
def wavg(df,c): return (df[c]*df.luas_km2).sum()/df.luas_km2.sum()
rows=[]
for u,df in O.groupby('unit'):
    d={'unit':u,'chl':wavg(df,'klorofil_mg_m3'),'arus':wavg(df,'arus_m_s'),'sal':wavg(df,'salinitas_psu')}
    dd=df[df.klaster!='K4']; d['spl']=wavg(dd,'sst_c') if len(dd) else np.nan
    cs=df.groupby('klaster').luas_km2.sum()/df.luas_km2.sum()
    for k in ['K0','K1','K2','K3','K4','K5']: d['p_'+k]=cs.get(k,0)
    rs=df.groupby('regim').luas_km2.sum()/df.luas_km2.sum(); d['regim_dom']=rs.idxmax(); d['regim_list']=';'.join(f'{k}:{v:.0%}' for k,v in rs.sort_values(ascending=False).items())
    ms=df.groupby('morfologi').luas_km2.sum().sort_values(ascending=False)/df.luas_km2.sum()
    d['morf_top']='; '.join(f'{k} ({v:.0%})' for k,v in ms.head(3).items()); d['n_morf']=len(ms)
    d['p_highrelief']=ms[[m for m in ms.index if 'high-relief' in m or 'hill' in m.lower()]].sum()
    rows.append(d)
S=U.merge(pd.DataFrame(rows),on='unit')
# depth bands
B=gpd.read_file(D+'batimetri.json').set_crs(4326,allow_override=True).to_crs(EA); B['geometry']=B.geometry.apply(make_valid).buffer(0)
bi=gpd.overlay(U[['unit','geometry']],B[['depth','geometry']],how='intersection',keep_geom_type=True); bi['a']=bi.area/1e6
dep=bi.groupby(['unit','depth']).a.sum().reset_index()
def dsum(g):
    g=g[g.a>g.a.sum()*0.01].sort_values('depth'); tot=g.a.sum()
    dom=g.loc[g.a.idxmax(),'depth']
    return pd.Series({'d_min':g.depth.min(),'d_max':g.depth.max(),'d_dom':dom})
S=S.merge(dep.groupby('unit').apply(dsum).reset_index(),on='unit',how='left')
# allocation helper: pieces -> unit within same wilayah, by nearest
Ug=U[['unit','kode','geometry']]
def alloc(G,val=None):
    G=G.explode(index_parts=False).reset_index(drop=True)
    G=G[~G.is_empty]
    if 'ha' in G.columns: G['ha']=G.area/1e4
    G['pt']=G.geometry.representative_point()
    P=gpd.GeoDataFrame(G.drop(columns='geometry'),geometry='pt',crs=EA)
    Pw=gpd.sjoin_nearest(P,W[['kode','geometry']],how='left').drop_duplicates(subset=P.columns.tolist()[:-0] if False else None)
    Pw=Pw[~Pw.index.duplicated()]
    out=[]
    for k,sub in Pw.groupby('kode'):
        uu=Ug[Ug.kode==k]
        j=gpd.sjoin_nearest(sub.drop(columns=['index_right']),uu[['unit','geometry']],how='left')
        out.append(j[~j.index.duplicated()])
    return pd.concat(out)
def alloc_pt(G):
    a=alloc(G)
    # titik pantau pesisir -> unit paparan terdekat dalam wilayah yang sama
    a=a.drop(columns=['index_right'],errors='ignore')
    out=[]
    for k,sub in a.groupby('kode'):
        uu=Ug[(Ug.kode==k)&(Ug.unit.str.split('-').str[1]=='PP')]
        if len(uu)==0: out.append(sub); continue
        j=gpd.sjoin_nearest(sub.drop(columns=['unit']),uu[['unit','geometry']],how='left')
        out.append(j[~j.index.duplicated()].drop(columns=['index_right']))
    return pd.concat(out)
def layer(path):
    g=gpd.read_file(path).set_crs(4326,allow_override=True); g['geometry']=g.geometry.apply(make_valid)
    g=g[g.geom_type.isin(['Polygon','MultiPolygon','GeometryCollection'])].to_crs(EA)
    g=g.explode(index_parts=False); g=g[g.geom_type.isin(['Polygon','MultiPolygon'])]
    g['ha']=g.area/1e4; return g
res={}
for name,path,filt in [('terumbu_big',D+'terumbu_karang_2.topojson',lambda g:g[g.Institusi=='BIG']),('lamun',D+'lamun.topojson',None),('kba',D+'kba_terumbu.topojson',None)]:
    g=layer(path); g=filt(g) if filt else g
    a=alloc(g); res[name]=a
    print(name, len(a), round(a.ha.sum()))
S=S.merge(res['terumbu_big'].groupby('unit').ha.sum().rename('terumbu_ha'),on='unit',how='left')
S=S.merge(res['lamun'].groupby('unit').ha.sum().rename('lamun_ha'),on='unit',how='left')
k=res['kba'].pivot_table(index='unit',columns='kelas',values='ha',aggfunc='sum').fillna(0)
k.columns=['kba_'+{'Terumbu Paparan Pelataran/ Platform Reef':'platform','Terumbu Dinding/ Wall Reef':'dinding','Terumbu Samudera/ Oceanic Reef':'samudra','Nilai Tidak Diketahui':'na'}[c] for c in k.columns]
S=S.merge(k.reset_index(),on='unit',how='left')
# conservation zonation
Z=gpd.read_file(D+'kkp_zonasi.json').set_crs(4326,allow_override=True); Z['geometry']=Z.geometry.apply(make_valid); Z=Z.to_crs(EA)
Z=Z.explode(index_parts=False); Z=Z[Z.geom_type.isin(['Polygon','MultiPolygon'])]; Z['ha']=Z.area/1e4
za=alloc(Z[['namaobj','sznkkp','ha','geometry']])
S=S.merge(za.groupby('unit').ha.sum().rename('kk_ha'),on='unit',how='left')
S=S.merge(za[za.sznkkp.str.contains('Inti')].groupby('unit').ha.sum().rename('kk_inti_ha'),on='unit',how='left')
S=S.merge(za.groupby('unit').namaobj.apply(lambda s:' | '.join(sorted(set(x.strip().title()[:70] for x in s)))).rename('kk_nama'),on='unit',how='left')
# ALKI & boundary lines
L=gpd.read_file(D+'batas_laut.json').set_crs(4326,allow_override=True).to_crs(EA)
alki=L[L.kategori.str.contains('Alur')]
li=gpd.overlay(gpd.GeoDataFrame(alki[['geometry']]),U[['unit','geometry']],how='intersection',keep_geom_type=False)
li=li[li.geom_type.str.contains('Line')]; li['km']=li.length/1e3
S=S.merge(li.groupby('unit').km.sum().rename('alki_km'),on='unit',how='left')
unr=L[L.kategori.str.contains('perlu kesepakatan|belum diratifikasi',case=False)]
bi2=gpd.sjoin(U[['unit','geometry']],gpd.GeoDataFrame(unr[['kategori','geometry']]),predicate='intersects')
S=S.merge(bi2.groupby('unit').kategori.apply(lambda s:'; '.join(sorted(set(s)))).rename('batas_belum_final'),on='unit',how='left')
# IKAL, sampah points
IK=gpd.read_file(D+'ikal.json').set_crs(4326,allow_override=True).to_crs(EA)
ia=alloc_pt(IK[['lokasi','peruntukan','ikal','peringkat','geometry']])
ig=ia.groupby('unit').agg(ikal_n=('ikal','size'),ikal_mean=('ikal','mean'),ikal_bad=('peringkat',lambda s:(s=='BAD').sum()),ikal_good=('peringkat',lambda s:(s=='GOOD').sum()))
S=S.merge(ig.reset_index(),on='unit',how='left')
SL=gpd.read_file(D+'sampah_laut.json').set_crs(4326,allow_override=True).to_crs(EA)
sa=alloc_pt(SL); sa['tot']=sa.kb_pl+sa.kb_n_pl
S=S.merge(sa.groupby('unit').agg(sampah_n=('tot','size'),sampah_kgb=('tot','mean'),sampah_plastik_pct=('pb_pl','mean')).reset_index(),on='unit',how='left')
for c in ['terumbu_ha','lamun_ha','kk_ha','kk_inti_ha','alki_km','ikal_n','ikal_bad','ikal_good','sampah_n','kba_platform','kba_dinding','kba_samudra','kba_na']:
    S[c]=S[c].fillna(0)
S.to_file('units.gpkg'); S.drop(columns='geometry').to_csv('units_stats.csv',index=False)
ia.drop(columns='pt',errors='ignore').drop(columns='geometry',errors='ignore').to_csv('ikal_alloc.csv',index=False)
sa.drop(columns=['pt','geometry'],errors='ignore').to_csv('sampah_alloc.csv',index=False)
za.drop(columns=['pt','geometry'],errors='ignore').to_csv('kk_alloc.csv',index=False)
print(S.drop(columns='geometry').round(2).to_string())
