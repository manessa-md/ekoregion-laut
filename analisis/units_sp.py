"""Unit poligon tunggal: wilayah x zona dipecah per poligon, bagian < MMU digabung ke tetangga
dengan batas bersama terpanjang di wilayah yang sama. Pengecualian: poligon hadal >= HD_MIN dipertahankan."""
import geopandas as gpd, pandas as pd, numpy as np, warnings
from shapely.ops import unary_union
warnings.filterwarnings('ignore')
EA = '+proj=collg +lon_0=118 +datum=WGS84 +units=m'
MMU, HD_MIN = 1000.0, 1000.0
zord = ['PP', 'PT', 'BT', 'AB', 'HD']

O = gpd.read_file('overlay.gpkg').to_crs(EA)           # potongan kelas ekoregion x wilayah, unit=kode-zona
O = O.explode(index_parts=False).reset_index(drop=True)
O = O[O.area > 1e4].copy()                               # buang serpihan < 0,01 km2
O['luas_km2'] = O.area / 1e6
O['zona0'] = O.unit.str[-2:]

# 1) bagian poligon awal: dissolve per kode-zona lalu explode
P = O.dissolve('unit').reset_index()[['unit', 'kode', 'geometry']]
P = P.explode(index_parts=False).reset_index(drop=True)
P['pid'] = np.arange(len(P)); P['zona'] = P.unit.str[-2:]
# potongan O -> pid (titik representatif)
rp = gpd.GeoDataFrame(O[['unit']], geometry=O.geometry.representative_point(), crs=EA)
j = gpd.sjoin(rp, P[['pid', 'unit', 'geometry']].rename(columns={'unit': 'u2'}), predicate='within', how='left')
j = j[~j.index.duplicated()]
O['pid'] = j.pid.values
miss = O.pid.isna()
if miss.any():  # fallback nearest same unit
    for i in O.index[miss]:
        c = P[P.unit == O.at[i, 'unit']]
        O.at[i, 'pid'] = c.loc[c.distance(O.at[i, 'geometry']).idxmin(), 'pid']
O['pid'] = O.pid.astype(int)
print('bagian awal', len(P))

# 2) penggabungan iteratif
geom = dict(zip(P.pid, P.geometry)); kode = dict(zip(P.pid, P.kode)); zona = dict(zip(P.pid, P.zona))
area = {k: g.area / 1e6 for k, g in geom.items()}
B = {k: g.buffer(150) for k, g in geom.items()}
sidx = gpd.GeoSeries(list(B.values()), index=list(B.keys()), crs=EA)
log = []

def neighbours(p):
    cand = sidx.index[sidx.sindex.query(B[p], predicate='intersects')]
    out = {}
    for q in cand:
        q = sidx.index[q] if not isinstance(q, (int, np.integer)) or q not in geom else q
    for q in sidx.iloc[sidx.sindex.query(B[p], predicate='intersects')].index:
        if q == p or q not in geom: continue
        sh = B[p].intersection(B[q]).area / 300.0 / 1000.0   # km batas bersama (perkiraan)
        if sh > 0.05: out[q] = sh
    return out

def keep(p):
    return area[p] >= MMU or (zona[p] == 'HD' and area[p] >= HD_MIN)

changed = True
while True:
    small = sorted([p for p in geom if not keep(p)], key=lambda p: area[p])
    if not small: break
    p = small[0]
    nb = neighbours(p)
    same = {q: s for q, s in nb.items() if kode[q] == kode[p]}
    pool = same or nb
    if not pool:
        log.append((p, kode[p], zona[p], round(area[p], 1), None, None, 'tanpa tetangga - dibuang'))
        del geom[p]; continue
    q = max(pool, key=pool.get)
    log.append((p, kode[p], zona[p], round(area[p], 1), q, zona[q], 'wilayah sama' if same else 'lintas wilayah'))
    geom[q] = unary_union([geom[q], geom[p]]); area[q] += area[p]; B[q] = geom[q].buffer(150)
    O.loc[O.pid == p, 'pid'] = q
    del geom[p], area[p], B[p]
    sidx = gpd.GeoSeries([B[k] for k in geom], index=list(geom.keys()), crs=EA)

# 3) satukan unit bertetangga dengan kode & zona sama
def merge_same():
    global sidx
    merged = False
    for p in list(geom):
        if p not in geom: continue
        for q, s in neighbours(p).items():
            if q in geom and kode[q] == kode[p] and zona[q] == zona[p]:
                geom[p] = unary_union([geom[p], geom[q]]); area[p] += area[q]; B[p] = geom[p].buffer(150)
                O.loc[O.pid == q, 'pid'] = p; log.append((q, kode[q], zona[q], round(area[q], 1), p, zona[p], 'zona sama bertetangga'))
                del geom[q], area[q], B[q]
                sidx = gpd.GeoSeries([B[k] for k in geom], index=list(geom.keys()), crs=EA)
                merged = True
    return merged
while merge_same():
    pass

O = O[O.pid.isin(list(geom))].copy()
W = gpd.read_file('wilayah.gpkg')
wn = dict(zip(W.kode, W.nama)); wk = dict(zip(W.kode, W.kerangka))
O['kode'] = O.pid.map(kode); O['wilayah'] = O.kode.map(wn); O['kerangka'] = O.kode.map(wk)
U = O.dissolve('pid', aggfunc={'kode': 'first', 'wilayah': 'first', 'kerangka': 'first'}).reset_index()
U['zona'] = U.pid.map(zona)
U['geometry'] = U.geometry.buffer(1).buffer(-1)
U['nparts'] = U.geometry.apply(lambda g: len(getattr(g, 'geoms', [g])))
U['luas_km2'] = U.area / 1e6
# klaster dominan (tanpa K4)
kd = O[O.klaster != 'K4'].groupby(['pid', 'klaster']).luas_km2.sum().reset_index().sort_values('luas_km2').drop_duplicates('pid', keep='last').set_index('pid').klaster
kd_all = O.groupby(['pid', 'klaster']).luas_km2.sum().reset_index().sort_values('luas_km2').drop_duplicates('pid', keep='last').set_index('pid').klaster
U['kdom'] = U.pid.map(kd).fillna(U.pid.map(kd_all))
U['cx'] = U.to_crs(4326).geometry.representative_point().x
U['base'] = U.kode + '-' + U.zona + '-' + U.kdom
U = U.sort_values(['kode', 'zona', 'kdom', 'cx'])
cnt = U.groupby('base').pid.transform('count'); rank = U.groupby('base').cumcount()
U['unit'] = np.where(cnt > 1, U.base + pd.Series(list('abcdefghijklmnopqrstuvwxyz'))[rank.values].values, U.base)
O['unit'] = O.pid.map(dict(zip(U.pid, U.unit)))
O['zona'] = O.unit.str.split('-').str[1]
O.drop(columns=['pid']).to_crs(4326).to_file('overlay_u.gpkg')
pd.DataFrame(log, columns=['pid', 'kode', 'zona', 'luas_km2', 'ke_pid', 'ke_zona', 'aturan']).assign(
    ke_unit=lambda d: d.ke_pid.map(lambda x: None if pd.isna(x) else dict(zip(U.pid, U.unit)).get(int(x)))).to_csv('log_gabung_sp.csv', index=False)
U.to_crs(4326).to_file('units_sp_raw.gpkg')
print('unit', len(U), 'multipart', (U.nparts > 1).sum(), 'luas', round(U.luas_km2.sum()))
print(U.groupby('zona').size().to_dict())
print('min luas', U.luas_km2.min().round(1), U.nsmallest(12, 'luas_km2')[['unit', 'luas_km2']].to_string())
print('dup basis', (cnt > 1).sum())
L = pd.read_csv('log_gabung_sp.csv'); print(L.aturan.value_counts())
