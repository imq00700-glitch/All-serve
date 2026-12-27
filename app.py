from flask import Flask, request, jsonify, send_from_directory
import sqlite3, os
app=Flask(__name__)
DB=os.environ.get('ALLSERVE_DB','allserve.db')
CATEGORIES=['Home Repair','AC & Electrical','Cleaning','Auto & Transport','Solar & Energy','EV','Construction & Property','IT & Digital','Events']
TRANS={'New Request':['Assigned','Cancelled'],'Assigned':['In Progress','Cancelled'],'In Progress':['Completed','Disputed'],'Completed':['Settled','Disputed'],'Disputed':['Completed','Cancelled'],'Settled':[],'Cancelled':[]}
def conn():
 c=sqlite3.connect(DB);c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON');return c
def init():
 with conn() as c:
  c.executescript('''CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY,name TEXT NOT NULL,phone TEXT NOT NULL UNIQUE);CREATE TABLE IF NOT EXISTS vendors(id INTEGER PRIMARY KEY,name TEXT NOT NULL,phone TEXT NOT NULL UNIQUE,category TEXT NOT NULL,verified INTEGER NOT NULL DEFAULT 0);CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,customer_id INTEGER NOT NULL REFERENCES customers(id),vendor_id INTEGER REFERENCES vendors(id),category TEXT NOT NULL,description TEXT NOT NULL,amount INTEGER NOT NULL CHECK(amount>=0),status TEXT NOT NULL DEFAULT 'New Request',created TEXT DEFAULT CURRENT_TIMESTAMP);CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY,order_id INTEGER NOT NULL REFERENCES orders(id),old_status TEXT,new_status TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP);''')
def err(s):return jsonify(error=s),400
def data():return request.get_json(silent=True) or {}
def required(d,keys):return all(isinstance(d.get(k),str) and d[k].strip() for k in keys)
@app.get('/')
def index():return send_from_directory('.', 'index.html')
@app.get('/api/categories')
def categories():return jsonify(CATEGORIES)
@app.route('/api/customers',methods=['GET','POST'])
def customers():
 with conn() as c:
  if request.method=='GET':return jsonify([dict(r) for r in c.execute('SELECT * FROM customers')])
  d=data()
  if not required(d,['name','phone']):return err('Name and phone required')
  try:
   r=c.execute('INSERT INTO customers(name,phone) VALUES(?,?)',(d['name'].strip(),d['phone'].strip()));return jsonify(id=r.lastrowid),201
  except sqlite3.IntegrityError:return err('Phone already registered')
@app.route('/api/vendors',methods=['GET','POST'])
def vendors():
 with conn() as c:
  if request.method=='GET':return jsonify([dict(r) for r in c.execute('SELECT * FROM vendors')])
  d=data()
  if not required(d,['name','phone','category']) or d['category'] not in CATEGORIES:return err('Valid name, phone and category required')
  try:
   r=c.execute('INSERT INTO vendors(name,phone,category) VALUES(?,?,?)',(d['name'].strip(),d['phone'].strip(),d['category']));return jsonify(id=r.lastrowid),201
  except sqlite3.IntegrityError:return err('Phone already registered')
@app.post('/api/orders')
def create_order():
 d=data();a=d.get('amount')
 if not required(d,['category','description']) or d['category'] not in CATEGORIES or type(d.get('customer_id')) is not int or type(a) is not int or a<0:return err('Valid customer, category, description and nonnegative integer amount required')
 with conn() as c:
  if not c.execute('SELECT 1 FROM customers WHERE id=?',(d['customer_id'],)).fetchone():return err('Customer not found')
  r=c.execute('INSERT INTO orders(customer_id,category,description,amount) VALUES(?,?,?,?)',(d['customer_id'],d['category'],d['description'].strip(),a));i=r.lastrowid
  c.execute('INSERT INTO history(order_id,new_status) VALUES(?,?)',(i,'New Request'));return jsonify(id=i),201
@app.get('/api/orders')
def orders():
 with conn() as c:return jsonify([dict(r) for r in c.execute('SELECT o.*,cu.name customer,cu.phone customer_phone,v.name vendor FROM orders o JOIN customers cu ON cu.id=o.customer_id LEFT JOIN vendors v ON v.id=o.vendor_id ORDER BY o.id DESC')])
@app.post('/api/orders/<int:i>/transition')
def transition(i):
 d=data();new=d.get('status');v=d.get('vendor_id')
 with conn() as c:
  o=c.execute('SELECT * FROM orders WHERE id=?',(i,)).fetchone()
  if not o:return jsonify(error='Order not found'),404
  if new not in TRANS[o['status']]:return err('Invalid status transition')
  if new=='Assigned':
   if type(v) is not int:return err('Vendor required')
   vendor=c.execute('SELECT * FROM vendors WHERE id=?',(v,)).fetchone()
   if not vendor or vendor['category']!=o['category']:return err('Vendor category mismatch or vendor not found')
   # Demo admin must verify vendors before assigning; no public endpoint bypass.
   if not vendor['verified']:return err('Vendor not verified')
  else:v=o['vendor_id']
  c.execute('UPDATE orders SET status=?,vendor_id=? WHERE id=?',(new,v,i));c.execute('INSERT INTO history(order_id,old_status,new_status) VALUES(?,?,?)',(i,o['status'],new));return jsonify(ok=True)
@app.get('/api/orders/<int:i>/history')
def history(i):
 with conn() as c:return jsonify([dict(r) for r in c.execute('SELECT * FROM history WHERE order_id=? ORDER BY id',(i,))])
@app.get('/api/summary')
def summary():
 with conn() as c:
  rows=c.execute('SELECT * FROM orders').fetchall();eligible=[r for r in rows if r['status'] in ('Completed','Settled')];settled=[r for r in rows if r['status']=='Settled'];fee=lambda r:(r['amount']*125+500)//1000
  return jsonify(orders=len(rows),customers=c.execute('SELECT count(*) FROM customers').fetchone()[0],vendors=c.execute('SELECT count(*) FROM vendors').fetchone()[0],gross=sum(r['amount'] for r in eligible),commission=sum(fee(r) for r in eligible),vendor_share=sum(r['amount']-fee(r) for r in eligible),settled_commission=sum(fee(r) for r in settled))
init()
if __name__=='__main__':app.run(host='127.0.0.1',port=5000)
