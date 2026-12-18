import os, hmac, hashlib, secrets
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from flask import Flask, request, jsonify, send_from_directory, make_response
import psycopg
from psycopg.errors import UniqueViolation

app=Flask(__name__, static_folder='public', static_url_path='')
DATABASE_URL=os.environ.get('DATABASE_URL')
SECRET=os.environ.get('VOTE_SECRET')
if not DATABASE_URL: raise RuntimeError('DATABASE_URL is required; configure Render Postgres.')
if not SECRET or len(SECRET)<32: raise RuntimeError('VOTE_SECRET must be 32+ characters.')
CLOSE_AT=datetime(2026,12,18,23,59,0,tzinfo=ZoneInfo('America/Los_Angeles'))
NAMES=['FROM THE VIDEO CREW', 'ALL I WANT FOR CHRISTMAS', 'SNOWGLOBE CHRISTMAS', 'A CHARLIE BROWN CHRISTMAS', 'SNOWFLAKE VILLAGE', 'HOGWARTS CHRISTMAS', 'CHRISTMAS ON THE COLUMBIA', 'ELF', 'A CHRISTMAS STORY', 'THE NUTCRACKER', 'YAKAMA GINGERBREAD VILLAGE', 'MERRY FISH-MAS']

def connect():
    return psycopg.connect(DATABASE_URL,connect_timeout=8)

def init_db():
    with connect() as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS votes (visitor_hash TEXT PRIMARY KEY, door SMALLINT NOT NULL CHECK (door BETWEEN 1 AND 12), created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())')
        conn.execute('CREATE INDEX IF NOT EXISTS votes_door_idx ON votes (door)')

init_db()

def digest(value):return hmac.new(SECRET.encode(),value.encode(),hashlib.sha256).hexdigest()
def identifier():
    token=request.cookies.get('contest_visitor')
    if not token or len(token)!=64 or any(c not in '0123456789abcdef' for c in token):
        token=secrets.token_hex(32)
    return token

def close():return datetime.now(ZoneInfo('America/Los_Angeles'))>=CLOSE_AT

def response_with_cookie(payload,token,code=200):
    res=make_response(jsonify(payload),code)
    res.set_cookie('contest_visitor',token,httponly=True,secure=True,samesite='Lax',max_age=60*60*24*31)
    res.headers['Cache-Control']='no-store'
    res.headers['X-Content-Type-Options']='nosniff'
    return res

def counts_and_status(token):
    with connect() as conn:
        rows=conn.execute('SELECT door, COUNT(*) FROM votes GROUP BY door').fetchall()
        already=conn.execute('SELECT door FROM votes WHERE visitor_hash=%s',(digest('browser:'+token),)).fetchone()
    counts={int(a):int(b) for a,b in rows}
    total=sum(counts.values())
    results=[{'number':i,'title':NAMES[i-1],'votes':counts.get(i,0),'percentage':(counts.get(i,0)/total*100 if total else 0)} for i in range(1,13)]
    return {'total_votes':total,'results':results,'already_voted':bool(already),'closed':close(),'closes_at':'2026-12-19T07:59:00Z'}

@app.route('/healthz')
def health():return jsonify({'ok':True})

@app.route('/api/results')
def results():
    token=identifier()
    return response_with_cookie(counts_and_status(token),token)

@app.route('/api/vote',methods=['POST'])
def vote():
    token=identifier()
    if close():return response_with_cookie({'error':'Voting has closed.'},token,403)
    if not request.is_json:return response_with_cookie({'error':'Invalid request.'},token,400)
    data=request.get_json(silent=True) or {}
    door=data.get('door')
    if type(door) is not int or not 1<=door<=12:return response_with_cookie({'error':'Choose one of the 12 doors.'},token,400)
    if request.headers.get('Origin'):
        from urllib.parse import urlparse
        origin=urlparse(request.headers['Origin'])
        if origin.netloc!=request.host:return response_with_cookie({'error':'Invalid origin.'},token,403)
    # A token and a unique database key stop repeat submissions from the same browser,
    # including simultaneous requests; separate browsers/devices cannot be conclusively linked anonymously.
    try:
        with connect() as conn:
            if close():return response_with_cookie({'error':'Voting has closed.'},token,403)
            conn.execute('INSERT INTO votes(visitor_hash,door) VALUES(%s,%s)',(digest('browser:'+token),door))
    except UniqueViolation:return response_with_cookie({'error':'This browser has already voted.'},token,409)
    return response_with_cookie(counts_and_status(token),token,201)

@app.route('/')
def home():return send_from_directory('public','index.html')

if __name__=='__main__':
    app.run(port=int(os.environ.get('PORT','10000')),host='0.0.0.0')
