import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import sys; sys.path.insert(0,'.')
import duckdb, pandas as pd
from src import rebuild as rb
raw=Path.home()/"Documents/Datos Guatemala/db_csv_"
con=duckdb.connect()
rb.load(con,raw,Path("data/crosswalk/crosswalk_2018_to_2002.csv"))
rb.household_traits(con)
# stayers-only 2008: people present 2018 aged>=10 (born by 2008), no emigrants added; and rebuilt version
con.execute(f"""CREATE TABLE s AS SELECT mun,viv,hog,count(*) size,count(*) FILTER (WHERE age-10<10) kids,count(*) FILTER (WHERE age-10>=60) old FROM p WHERE age>=10 GROUP BY ALL""")
rb.members_at(con)
q=f"""SELECT '{{v}}' v, dep, area, ident, {rb.BANDS}, any08, upper, count(*) n FROM ht LEFT JOIN {{src}} s USING (mun,viv,hog) GROUP BY ALL"""
df=con.execute(q.replace("{v}","reb").replace("{src}","(SELECT mun,viv,hog,size,kids,old FROM hy WHERE t=2008)")+" UNION ALL "+q.replace("{v}","stay").replace("{src}","s")).df()
p=pd.read_csv("reports/tipos_hogares/patrones.csv",dtype=str); p[['area','ident','tipo']]=p[['area','ident','tipo']].astype(int)
dev={1,3,4,5,6,7,8,9,11,13,14,16,17,18,19,20,21,22}
df=df[df.dep.isin(dev)&(df.size_b!='0')]
df=df.merge(p,on=['area','ident','size_b','kids_b','old_b'],how='left')
for v,d in df.groupby('v'):
    print(v,"N",d.n.sum())
    for t,e in d.groupby('tipo'):
        print(" ",t,e.n.sum(),round((e.any08*e.n).sum()/e.n.sum(),4))
    em=d[d.any08==1]; print("  emigrant hh in type3:",em[em.tipo==3].n.sum(),"of",em.n.sum())
