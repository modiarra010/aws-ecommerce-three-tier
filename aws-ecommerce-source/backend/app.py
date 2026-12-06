import os, json, secrets
from functools import lru_cache
import boto3, pymysql
from flask import Flask, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config.update(SECRET_KEY=os.environ['FLASK_SECRET_KEY'], SESSION_COOKIE_SECURE=True, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax', MAX_CONTENT_LENGTH=16384)

@lru_cache(maxsize=1)
def credentials():
    client = boto3.client('secretsmanager', region_name=os.getenv('AWS_REGION','us-east-1'))
    return json.loads(client.get_secret_value(SecretId=os.environ['DB_SECRET_ARN'])['SecretString'])

def db():
    c = credentials()
    return pymysql.connect(host=c['host'], user=c['username'], password=c['password'], port=int(c.get('port',3306)), database='ecommerce', ssl_ca=os.environ['RDS_CA_BUNDLE'], ssl_verify_cert=True, ssl_verify_identity=True, cursorclass=pymysql.cursors.DictCursor, connect_timeout=5, read_timeout=10, write_timeout=10)

def body():
    return request.get_json(silent=True) or {}

@app.before_request
def csrf():
    if request.method == 'POST':
        token = session.get('csrf','')
        if not token or not secrets.compare_digest(token, request.headers.get('X-CSRF-Token','')):
            return jsonify(error='Invalid request token'),403

@app.get('/api/session')
def status():
    if 'csrf' not in session: session['csrf'] = secrets.token_urlsafe(32)
    return jsonify(csrf=session['csrf'], authenticated='uid' in session)

@app.get('/api/health')
def health():
    with db() as conn, conn.cursor() as cur:
        cur.execute('SELECT 1')
    return jsonify(status='ok')

@app.post('/api/signup')
def signup():
    d=body(); name=str(d.get('name','')).strip(); email=str(d.get('email','')).strip().lower(); password=str(d.get('password',''))
    if not 1<=len(name)<=100 or not 3<=len(email)<=254 or '@' not in email or not 12<=len(password)<=128:
        return jsonify(error='Enter a name, valid email and password of 12–128 characters'),400
    try:
        with db() as conn, conn.cursor() as cur:
            cur.execute('INSERT INTO customers (name,email,password_hash) VALUES (%s,%s,%s)',(name,email,generate_password_hash(password)))
            conn.commit()
    except pymysql.err.IntegrityError:
        return jsonify(error='Account could not be created'),409
    return jsonify(message='Account created'),201

@app.post('/api/login')
def login():
    d=body(); email=str(d.get('email','')).strip().lower(); password=str(d.get('password',''))
    if len(email)>254 or len(password)>128: return jsonify(error='Invalid credentials'),401
    with db() as conn, conn.cursor() as cur:
        cur.execute('SELECT id,password_hash FROM customers WHERE email=%s',(email,)); row=cur.fetchone()
    if not row or not check_password_hash(row['password_hash'],password): return jsonify(error='Invalid credentials'),401
    session.clear(); session['uid']=row['id']; session['csrf']=secrets.token_urlsafe(32)
    return jsonify(csrf=session['csrf'], authenticated=True)

@app.post('/api/logout')
def logout():
    session.clear(); session['csrf']=secrets.token_urlsafe(32)
    return jsonify(csrf=session['csrf'],authenticated=False)

@app.get('/api/products')
def products():
    with db() as conn, conn.cursor() as cur:
        cur.execute('SELECT id,name,description,price FROM products ORDER BY id'); rows=cur.fetchall()
    return jsonify(rows)

@app.route('/api/orders',methods=['GET','POST'])
def orders():
    if 'uid' not in session: return jsonify(error='Login required'),401
    uid=session['uid']
    with db() as conn, conn.cursor() as cur:
        if request.method=='GET':
            cur.execute('SELECT o.id,p.name,o.quantity,o.unit_price,o.created_at FROM orders o JOIN products p ON p.id=o.product_id WHERE o.customer_id=%s ORDER BY o.id DESC',(uid,))
            return jsonify(cur.fetchall())
        items=body().get('items',[])
        if not isinstance(items,list) or not 1<=len(items)<=20: return jsonify(error='Invalid cart'),400
        for item in items:
            if not isinstance(item,dict) or type(item.get('id')) is not int or type(item.get('quantity')) is not int or not 1<=item['quantity']<=99: return jsonify(error='Invalid item'),400
            cur.execute('SELECT price FROM products WHERE id=%s',(item['id'],)); product=cur.fetchone()
            if not product: return jsonify(error='Unknown product'),400
            cur.execute('INSERT INTO orders(customer_id,product_id,quantity,unit_price) VALUES (%s,%s,%s,%s)',(uid,item['id'],item['quantity'],product['price']))
        conn.commit()
    return jsonify(message='Demo order placed'),201

@app.errorhandler(500)
def internal_error(_): return jsonify(error='Service unavailable'),500
