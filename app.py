from flask import Flask, request, jsonify, render_template, session
import sqlite3, os, hashlib, secrets, datetime

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, 'restaurant.db')
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'restaurant-demo-change-this-secret')

CATEGORIES = ['Starters', 'Main Course', 'Breads', 'Biryani', 'Beverages', 'Desserts']

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def pw_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 120000).hex()
    return salt + '$' + digest

def verify_pw(password, stored):
    try:
        salt, digest = stored.split('$', 1)
        return hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 120000).hex() == digest
    except Exception:
        return False

def init_db():
    con = db(); cur = con.cursor()
    cur.executescript('''
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, password_hash TEXT, role TEXT, display_name TEXT);
    CREATE TABLE IF NOT EXISTS menu_items(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, category TEXT NOT NULL, price REAL NOT NULL, food_type TEXT NOT NULL DEFAULT 'Veg', available INTEGER NOT NULL DEFAULT 1);
    CREATE TABLE IF NOT EXISTS tables_info(table_no TEXT PRIMARY KEY, status TEXT NOT NULL DEFAULT 'Free');
    CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT, table_no TEXT, order_type TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Open', created_at TEXT NOT NULL, cashier TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS order_items(id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL, menu_item_id INTEGER, item_name TEXT NOT NULL, qty INTEGER NOT NULL, rate REAL NOT NULL, FOREIGN KEY(order_id) REFERENCES orders(id));
    CREATE TABLE IF NOT EXISTS bills(id INTEGER PRIMARY KEY AUTOINCREMENT, bill_no TEXT UNIQUE, order_id INTEGER, table_label TEXT, cashier TEXT, created_at TEXT, subtotal REAL, discount REAL, cgst REAL, sgst REAL, grand_total REAL, round_off REAL, status TEXT DEFAULT 'Paid');
    CREATE TABLE IF NOT EXISTS bill_items(id INTEGER PRIMARY KEY AUTOINCREMENT, bill_id INTEGER, item_name TEXT, qty INTEGER, rate REAL, amount REAL);
    CREATE TABLE IF NOT EXISTS payments(id INTEGER PRIMARY KEY AUTOINCREMENT, bill_id INTEGER, mode TEXT, amount REAL);
    ''')
    if not cur.execute('SELECT COUNT(*) FROM users').fetchone()[0]:
        cur.executemany('INSERT INTO users(username,password_hash,role,display_name) VALUES(?,?,?,?)', [
            ('admin', pw_hash('Admin@123'), 'Admin', 'Restaurant Admin'),
            ('cashier', pw_hash('Cashier@123'), 'Cashier', 'Demo Cashier')])
    if not cur.execute('SELECT COUNT(*) FROM tables_info').fetchone()[0]:
        cur.executemany('INSERT INTO tables_info(table_no,status) VALUES(?,?)', [(f'T{i}','Free') for i in range(1,11)])
    if not cur.execute('SELECT COUNT(*) FROM menu_items').fetchone()[0]:
        seed = [
          ('Paneer Tikka','Starters',220,'Veg'),('Chicken 65','Starters',240,'Non-Veg'),('Veg Manchurian','Starters',180,'Veg'),
          ('Paneer Butter Masala','Main Course',280,'Veg'),('Chicken Curry','Main Course',320,'Non-Veg'),('Dal Tadka','Main Course',190,'Veg'),
          ('Butter Naan','Breads',45,'Veg'),('Roti','Breads',30,'Veg'),('Garlic Naan','Breads',65,'Veg'),
          ('Veg Biryani','Biryani',220,'Veg'),('Chicken Biryani','Biryani',280,'Non-Veg'),('Mutton Biryani','Biryani',350,'Non-Veg'),
          ('Fresh Lime Soda','Beverages',70,'Veg'),('Coke','Beverages',60,'Veg'),('Masala Chai','Beverages',40,'Veg'),
          ('Gulab Jamun','Desserts',90,'Veg'),('Ice Cream','Desserts',110,'Veg')]
        cur.executemany('INSERT INTO menu_items(name,category,price,food_type,available) VALUES(?,?,?,?,1)', seed)
    con.commit(); con.close()

init_db()

def current_user():
    return session.get('user')

def require_login():
    if not current_user(): return jsonify({'error':'Please log in'}), 401
    return None

def admin_only():
    if not current_user(): return jsonify({'error':'Please log in'}), 401
    if current_user()['role'] != 'Admin': return jsonify({'error':'Admin access required'}), 403
    return None

@app.route('/')
def home():
    return render_template('index.html')

@app.post('/api/login')
def login():
    data=request.get_json(force=True); con=db()
    user=con.execute('SELECT * FROM users WHERE username=? OR username=?',(data.get('username',''),data.get('username',''))).fetchone()
    con.close()
    if not user or not verify_pw(data.get('password',''), user['password_hash']): return jsonify({'error':'Invalid username or password'}),401
    session['user']={'username':user['username'],'role':user['role'],'name':user['display_name']}
    return jsonify({'user':session['user']})

@app.post('/api/logout')
def logout():
    session.clear(); return jsonify({'ok':True})

@app.get('/api/me')
def me(): return jsonify({'user':current_user()})

@app.get('/api/dashboard')
def dashboard():
    if not current_user(): return jsonify({'error':'Login required'}),401
    con=db(); today=datetime.date.today().isoformat()
    bills=con.execute("SELECT * FROM bills WHERE date(created_at)=? AND status='Paid'",(today,)).fetchall()
    sales=sum(b['grand_total'] for b in bills); total_bills=len(bills)
    orders=con.execute("SELECT COUNT(*) FROM orders WHERE date(created_at)=?",(today,)).fetchone()[0]
    pay={m:0 for m in ['Cash','UPI','Card']}
    for p in con.execute('SELECT p.mode,p.amount FROM payments p JOIN bills b ON b.id=p.bill_id WHERE date(b.created_at)=? AND b.status=\'Paid\'',(today,)):
        pay[p['mode']]=pay.get(p['mode'],0)+p['amount']
    top=con.execute("SELECT item_name,SUM(qty) qty FROM bill_items bi JOIN bills b ON b.id=bi.bill_id WHERE date(b.created_at)=? AND b.status='Paid' GROUP BY item_name ORDER BY qty DESC LIMIT 5",(today,)).fetchall()
    con.close(); return jsonify({'sales':sales,'bills':total_bills,'orders':orders,'payments':pay,'top_items':[dict(x) for x in top]})

@app.get('/api/menu')
def menu_list():
    if not current_user(): return jsonify({'error':'Login required'}),401
    con=db(); rows=con.execute('SELECT * FROM menu_items ORDER BY category,name').fetchall(); con.close(); return jsonify([dict(r) for r in rows])

@app.post('/api/menu')
def menu_add():
    err=admin_only()
    if err:return err
    d=request.get_json(force=True)
    if not d.get('name') or d.get('category') not in CATEGORIES or float(d.get('price',0))<=0: return jsonify({'error':'Please provide a valid name, category and price'}),400
    con=db(); con.execute('INSERT INTO menu_items(name,category,price,food_type,available) VALUES(?,?,?,?,?)',(d['name'].strip(),d['category'],float(d['price']),d.get('food_type','Veg'),int(bool(d.get('available',True))))); con.commit(); con.close(); return jsonify({'ok':True})

@app.put('/api/menu/<int:item_id>')
def menu_edit(item_id):
    err=admin_only()
    if err:return err
    d=request.get_json(force=True)
    con=db(); con.execute('UPDATE menu_items SET name=?,category=?,price=?,food_type=?,available=? WHERE id=?',(d['name'].strip(),d['category'],float(d['price']),d.get('food_type','Veg'),int(bool(d.get('available',True))),item_id)); con.commit(); con.close(); return jsonify({'ok':True})

@app.delete('/api/menu/<int:item_id>')
def menu_delete(item_id):
    err=admin_only()
    if err:return err
    con=db(); con.execute('DELETE FROM menu_items WHERE id=?',(item_id,)); con.commit(); con.close(); return jsonify({'ok':True})

@app.get('/api/tables')
def tables():
    if not current_user(): return jsonify({'error':'Login required'}),401
    con=db(); rows=con.execute('SELECT * FROM tables_info ORDER BY table_no').fetchall(); con.close(); return jsonify([dict(r) for r in rows])

@app.post('/api/orders')
def create_order():
    if not current_user(): return jsonify({'error':'Login required'}),401
    d=request.get_json(force=True); items=d.get('items',[])
    if not items: return jsonify({'error':'Add at least one item'}),400
    typ=d.get('order_type','Dine-In'); table=d.get('table_no') if typ=='Dine-In' else 'Takeaway'
    if typ=='Dine-In' and not table: return jsonify({'error':'Choose a table'}),400
    con=db();
    if typ=='Dine-In':
        t=con.execute('SELECT status FROM tables_info WHERE table_no=?',(table,)).fetchone()
        if not t or t['status']!='Free': con.close(); return jsonify({'error':'Selected table is not free'}),400
    order_id=con.execute('INSERT INTO orders(table_no,order_type,created_at,cashier) VALUES(?,?,?,?)',(table,typ,datetime.datetime.now().isoformat(timespec='seconds'),current_user()['name'])).lastrowid
    for it in items:
        mi=con.execute('SELECT * FROM menu_items WHERE id=? AND available=1',(it.get('id'),)).fetchone()
        qty=int(it.get('qty',1))
        if not mi or qty<1: con.rollback(); con.close(); return jsonify({'error':'Invalid item or quantity'}),400
        con.execute('INSERT INTO order_items(order_id,menu_item_id,item_name,qty,rate) VALUES(?,?,?,?,?)',(order_id,mi['id'],mi['name'],qty,mi['price']))
    if typ=='Dine-In': con.execute("UPDATE tables_info SET status='Running' WHERE table_no=?",(table,))
    con.commit(); con.close(); return jsonify({'order_id':order_id})

@app.post('/api/bills')
def create_bill():
    if not current_user(): return jsonify({'error':'Login required'}),401
    d=request.get_json(force=True); order_id=int(d.get('order_id',0)); discount=float(d.get('discount',0)); discount_type=d.get('discount_type','amount'); payments=d.get('payments',[])
    con=db(); order=con.execute('SELECT * FROM orders WHERE id=? AND status=\'Open\'',(order_id,)).fetchone()
    if not order: con.close(); return jsonify({'error':'Order not found or already billed'}),404
    items=con.execute('SELECT * FROM order_items WHERE order_id=?',(order_id,)).fetchall(); subtotal=sum(x['qty']*x['rate'] for x in items)
    disc_amt=subtotal*discount/100 if discount_type=='percent' else discount
    disc_amt=max(0,min(subtotal,disc_amt)); taxable=subtotal-disc_amt; cgst=taxable*.025; sgst=taxable*.025; exact=taxable+cgst+sgst; total=round(exact); roundoff=total-exact
    paid=sum(float(p.get('amount',0)) for p in payments)
    if abs(paid-total)>0.01: con.close(); return jsonify({'error':f'Payment total must equal bill total ₹{total:.2f}'}),400
    bill_no='RB-'+datetime.datetime.now().strftime('%Y%m%d')+'-'+str(con.execute('SELECT COUNT(*) FROM bills').fetchone()[0]+1).zfill(4)
    bill_id=con.execute('INSERT INTO bills(bill_no,order_id,table_label,cashier,created_at,subtotal,discount,cgst,sgst,grand_total,round_off,status) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(bill_no,order_id,order['table_no'],current_user()['name'],datetime.datetime.now().isoformat(timespec='seconds'),subtotal,disc_amt,cgst,sgst,total,roundoff,'Paid')).lastrowid
    for it in items: con.execute('INSERT INTO bill_items(bill_id,item_name,qty,rate,amount) VALUES(?,?,?,?,?)',(bill_id,it['item_name'],it['qty'],it['rate'],it['qty']*it['rate']))
    for p in payments:
        if p.get('mode') not in ['Cash','UPI','Card'] or float(p.get('amount',0))<=0: con.rollback(); con.close(); return jsonify({'error':'Invalid payment entry'}),400
        con.execute('INSERT INTO payments(bill_id,mode,amount) VALUES(?,?,?)',(bill_id,p['mode'],float(p['amount'])))
    con.execute("UPDATE orders SET status='Billed' WHERE id=?",(order_id,))
    if order['order_type']=='Dine-In': con.execute("UPDATE tables_info SET status='Free' WHERE table_no=?",(order['table_no'],))
    con.commit(); con.close(); return jsonify({'bill_id':bill_id,'bill_no':bill_no})

@app.get('/api/bills')
def bill_list():
    if not current_user(): return jsonify({'error':'Login required'}),401
    con=db(); q='SELECT b.*, GROUP_CONCAT(p.mode, \' + \') modes FROM bills b LEFT JOIN payments p ON p.bill_id=b.id WHERE 1=1'; args=[]
    if request.args.get('search'): q+=' AND b.bill_no LIKE ?'; args.append('%'+request.args['search']+'%')
    if request.args.get('date'): q+=' AND date(b.created_at)=?'; args.append(request.args['date'])
    if request.args.get('mode'): q+=' AND EXISTS (SELECT 1 FROM payments px WHERE px.bill_id=b.id AND px.mode=?)'; args.append(request.args['mode'])
    q+=' GROUP BY b.id ORDER BY b.id DESC'; rows=con.execute(q,args).fetchall(); con.close(); return jsonify([dict(r) for r in rows])

@app.get('/api/bills/<int:bill_id>')
def bill_detail(bill_id):
    if not current_user(): return jsonify({'error':'Login required'}),401
    con=db(); b=con.execute('SELECT * FROM bills WHERE id=?',(bill_id,)).fetchone()
    if not b: con.close(); return jsonify({'error':'Bill not found'}),404
    items=con.execute('SELECT * FROM bill_items WHERE bill_id=?',(bill_id,)).fetchall(); payments=con.execute('SELECT * FROM payments WHERE bill_id=?',(bill_id,)).fetchall(); con.close()
    return jsonify({'bill':dict(b),'items':[dict(x) for x in items],'payments':[dict(x) for x in payments]})

@app.post('/api/bills/<int:bill_id>/cancel')
def cancel_bill(bill_id):
    if not current_user(): return jsonify({'error':'Login required'}),401
    con=db(); b=con.execute('SELECT * FROM bills WHERE id=?',(bill_id,)).fetchone()
    if not b: con.close(); return jsonify({'error':'Bill not found'}),404
    if b['status']=='Cancelled': con.close(); return jsonify({'error':'Bill is already cancelled'}),400
    con.execute("UPDATE bills SET status='Cancelled' WHERE id=?",(bill_id,)); con.commit(); con.close(); return jsonify({'ok':True})

@app.get('/api/reports')
def reports():
    if not current_user(): return jsonify({'error':'Login required'}),401
    date=request.args.get('date',datetime.date.today().isoformat()); con=db()
    bills=con.execute("SELECT * FROM bills WHERE date(created_at)=? AND status='Paid'",(date,)).fetchall()
    sales=sum(b['grand_total'] for b in bills); count=len(bills)
    payments=con.execute("SELECT p.mode,SUM(p.amount) amount FROM payments p JOIN bills b ON b.id=p.bill_id WHERE date(b.created_at)=? AND b.status='Paid' GROUP BY p.mode",(date,)).fetchall()
    items=con.execute("SELECT bi.item_name,SUM(bi.qty) qty,SUM(bi.amount) amount FROM bill_items bi JOIN bills b ON b.id=bi.bill_id WHERE date(b.created_at)=? AND b.status='Paid' GROUP BY bi.item_name ORDER BY qty DESC",(date,)).fetchall()
    con.close(); return jsonify({'date':date,'sales':sales,'bill_count':count,'payments':[dict(x) for x in payments],'items':[dict(x) for x in items]})

if __name__=='__main__':
    app.run(debug=False, host='127.0.0.1', port=5000)
