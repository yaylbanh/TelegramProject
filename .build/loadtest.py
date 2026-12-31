from core import *
from time import perf_counter
import tempfile
t=perf_counter()
rows=[[]]+[[str(i),'demo'+str(i)+'@example.org',stamp(),'4.99'] for i in range(10000)]
s,out=preview(initial(),rows,dict(ref=0,email=1,at=2,amt=3),0,1,7,'ISO','')
with tempfile.TemporaryDirectory() as tmp:
    db=Store(tmp);db.save(s,'test',True)
    assert len(list(tasks(db.read())))==10000
    db.undo();assert not db.s['people'];db.db.close()
print('10000 rows, save, read, tasks, undo',perf_counter()-t)
