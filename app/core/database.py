import sqlite3,json
from contextlib import contextmanager
from app.core.config import DATA_DIR
DB=DATA_DIR/'agentic_qa.sqlite3'
@contextmanager
def conn():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
 try: yield c; c.commit()
 finally: c.close()
def init_db():
 with conn() as c:
  c.executescript('''CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY,kind TEXT,title TEXT,payload TEXT,status TEXT DEFAULT 'pending',source TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP,reviewed_at TEXT,note TEXT DEFAULT ''); CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,action TEXT,details TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP); CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY,agent TEXT,title TEXT,payload TEXT,source TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP); CREATE TABLE IF NOT EXISTS imports(id INTEGER PRIMARY KEY,source TEXT,external_id TEXT,title TEXT,payload TEXT,UNIQUE(source,external_id));''')
def audit(action,details=None):
 with conn() as c:c.execute('INSERT INTO audit(action,details) VALUES(?,?)',(action,json.dumps(details or {},ensure_ascii=False)))
def review(kind,title,payload,source=''):
 with conn() as c: cur=c.execute('INSERT INTO reviews(kind,title,payload,source) VALUES(?,?,?,?)',(kind,title,json.dumps(payload,ensure_ascii=False),source)); rid=cur.lastrowid
 audit('review_created',{'id':rid,'kind':kind,'source':source}); return rid
def run(agent,title,payload,source=''):
 with conn() as c: cur=c.execute('INSERT INTO runs(agent,title,payload,source) VALUES(?,?,?,?)',(agent,title,json.dumps(payload,ensure_ascii=False),source)); return cur.lastrowid
def rows(table):
 with conn() as c: data=[dict(x) for x in c.execute(f'SELECT * FROM {table} ORDER BY id DESC LIMIT 1000')]
 for x in data:
  if 'payload' in x:x['payload']=json.loads(x['payload'])
  if 'details' in x:x['details']=json.loads(x['details'])
 return data
def get_review(i):
 with conn() as c:r=c.execute('SELECT * FROM reviews WHERE id=?',(i,)).fetchone()
 if not r:return None
 d=dict(r);d['payload']=json.loads(d['payload']);return d
def set_status(i,status,note=''):
 with conn() as c:c.execute('UPDATE reviews SET status=?,note=?,reviewed_at=CURRENT_TIMESTAMP WHERE id=?',(status,note,i))
 audit('review_'+status,{'id':i,'note':note})
def save_import(source,eid,title,payload):
 with conn() as c:c.execute('INSERT INTO imports(source,external_id,title,payload) VALUES(?,?,?,?) ON CONFLICT(source,external_id) DO UPDATE SET title=excluded.title,payload=excluded.payload',(source,str(eid),title,json.dumps(payload,ensure_ascii=False)))
 audit('work_item_imported',{'source':source,'external_id':str(eid),'title':title})

def transition_review(review_id, expected_status, status, note):
 with conn() as c:
  updated = c.execute(
   'UPDATE reviews SET status=?,note=?,reviewed_at=CURRENT_TIMESTAMP WHERE id=? AND status=?',
   (status, note, review_id, expected_status),
  ).rowcount
  if updated:
   c.execute('INSERT INTO audit(action,details) VALUES(?,?)',
             ('review_' + status, json.dumps({'id': review_id, 'note': note})))
 return bool(updated)


def get_import(source, external_id):
 with conn() as c:
  row = c.execute("SELECT payload FROM imports WHERE source=? AND external_id=?",
                  (source, external_id)).fetchone()
 return json.loads(row["payload"]) if row else None
