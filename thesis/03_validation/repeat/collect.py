"""Loopback-only HTTP/3 measurement. Inert synthetic arithmetic. No classifier import."""
import asyncio,os,json,sys,time,ctypes as C,hashlib,subprocess,tempfile,ipaddress,datetime,platform
from pathlib import Path
import aioquic
from aioquic.asyncio.server import QuicServer
from aioquic.asyncio.protocol import QuicConnectionProtocol
from aioquic.quic.configuration import QuicConfiguration
from aioquic.quic.events import ProtocolNegotiated,HandshakeCompleted
from aioquic.h3.connection import H3Connection
from aioquic.h3.events import HeadersReceived,DataReceived
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import ec
IP='127.0.0.1'
def cert(folder):
 key=ec.generate_private_key(ec.SECP256R1());n=x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,'localhost')])
 now=datetime.datetime.now(datetime.timezone.utc)
 c=x509.CertificateBuilder().subject_name(n).issuer_name(n).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(days=1)).not_valid_after(now+datetime.timedelta(days=1)).add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(IP)),x509.DNSName('localhost')]),False).add_extension(x509.BasicConstraints(ca=True,path_length=None),True).sign(key,hashes.SHA256())
 p=Path(folder)/'local.pem';p.write_bytes(c.public_bytes(serialization.Encoding.PEM))
 conf=QuicConfiguration(is_client=False,alpn_protocols=['h3'],supported_versions=[1])
 conf.certificate=c;conf.private_key=key
 return conf,os.fsencode(p)
class Recorder:
 def __init__(self,t,state):self.t=t;self.state=state
 def sendto(self,b,addr):
  self.state['events'].append([time.monotonic_ns(),-1,len(b)])
  self.t.sendto(b,addr)
 def __getattr__(self,k):return getattr(self.t,k)
class Server(QuicServer):
 def connection_made(self,t):super().connection_made(Recorder(t,self.state))
 def datagram_received(self,b,addr):
  assert addr[0]==IP
  self.state['events'].append([time.monotonic_ns(),1,len(b)])
  super().datagram_received(b,addr)
def value(j):return (137*j+31)%997
def body(n,v):return int(v).to_bytes(4,'big')+bytes(n-4)
class Protocol(QuicConnectionProtocol):
 def quic_event_received(self,e):
  if isinstance(e,ProtocolNegotiated):
   self.http=H3Connection(self._quic);self.bodies={};self.record['alpn']=e.alpn_protocol
  if isinstance(e,HandshakeCompleted):
   self.record['handshakes']+=1;self.record['version']=int(self._quic._version)
  if not hasattr(self,'http'):return
  for item in self.http.handle_event(e):
   if not isinstance(item,(HeadersReceived,DataReceived)):continue
   s=item.stream_id;data=self.bodies.setdefault(s,bytearray())
   if isinstance(item,DataReceived):data.extend(item.data)
   if item.stream_ended:
    j=self.record['verified'];a,b,_=self.row['steps'][j]
    simulated=self.row['role']=='simulated'
    # No instruction parser. Only a fixed numeric transform of a small number.
    expected=0 if j==0 else ((value(j-1)+7)%997 if simulated else j)
    if bytes(data)!=body(a,expected):raise ValueError('body mismatch')
    self.record['verified']+=1
    self.http.send_headers(stream_id=s,headers=[(b':status',b'200'),(b'content-length',str(b).encode())])
    self.http.send_data(stream_id=s,data=body(b,value(j) if simulated else j),end_stream=True)
    self.transmit()
from aioquic.asyncio import connect
class Client(QuicConnectionProtocol):
 def quic_event_received(self,e):
  if isinstance(e,ProtocolNegotiated):
   assert e.alpn_protocol=='h3'
   self.http=H3Connection(self._quic);self.buffers={};self.futures={}
  if not hasattr(self,'http'):return
  for item in self.http.handle_event(e):
   if not isinstance(item,(HeadersReceived,DataReceived)):continue
   k=item.stream_id
   if isinstance(item,DataReceived):self.buffers[k].extend(item.data)
   if item.stream_ended:self.futures[k].set_result(bytes(self.buffers[k]))
 async def post(self,req):
  k=self._quic.get_next_available_stream_id()
  self.buffers[k]=bytearray();self.futures[k]=asyncio.get_running_loop().create_future()
  self.http.send_headers(stream_id=k,headers=[(b':method',b'POST'),(b':scheme',b'https'),(b':authority',b'127.0.0.1'),(b':path',b'/sample'),(b'content-length',str(len(req)).encode())])
  self.http.send_data(stream_id=k,data=req,end_stream=True);self.transmit()
  return await asyncio.wait_for(self.futures[k],6)
async def request(row,port,ca):
 co=QuicConfiguration(is_client=True,alpn_protocols=['h3'],supported_versions=[1],cafile=os.fsdecode(ca))
 async with connect(IP,port,configuration=co,create_protocol=Client) as client:
  answer=0
  for j,(a,b,pause) in enumerate(row['steps']):
   await asyncio.sleep(pause/1000);sim=row['role']=='simulated'
   buf=await client.post(body(a,answer if sim else j))
   assert buf==body(b,value(j) if sim else j)
   answer=(int.from_bytes(buf[:4],'big')+7)%997
async def one(row,conf,ca):
 state=dict(id=row['id'],handshakes=0,verified=0,events=[],valid=False)
 def factory(*a,**kw):
  p=Protocol(*a,**kw);p.record=state;p.row=row;return p
 server=Server(configuration=conf,create_protocol=factory);server.state=state
 t,_=await asyncio.get_running_loop().create_datagram_endpoint(lambda:server,local_addr=(IP,0))
 try:
  await asyncio.wait_for(request(row,t.get_extra_info('sockname')[1],ca),12)
  await asyncio.sleep(.100)
  assert state['handshakes']==1 and state['verified']==len(row['steps']) and state['alpn']=='h3' and state['version']==1
  assert set(e[1] for e in state['events'])=={1,-1} and state['events'][0][1]==1 and state['events'][-1][0]>state['events'][0][0]
  state['valid']=True
 except Exception as e:
  state['error']=repr(e)
 finally:
  state['events']=list(state['events']);t.close()
  for p in set(server._protocols.values()):
   for obj in ('_timer','_transmit_task'):
    task=getattr(p,obj,None)
    if task:task.cancel()
 return json.loads(json.dumps(state))
async def main():
 with tempfile.TemporaryDirectory() as tmp:
  conf,ca=cert(tmp)
  if sys.argv[1]=='smoke':
   s=await one(dict(id='smoke',role='user',steps=[[19,21,0],[20,22,5]]),conf,ca)
   print({k:v for k,v in s.items() if k!='events'});assert s['valid'];return
  assert sys.argv[1]=='study'
  subprocess.run(['sha256sum','-c','locked.sha256'],check=True)
  rows=json.load(open('plan.json'));assert len(rows)==240
  meta=dict(platform=platform.platform(),python=sys.version,client="aioquic HTTP3",aioquic=aioquic.__version__,parallel=4,clock='monotonic_ns',drain_ms=100,start_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
  with open('events.jsonl','x') as f:
   for n in range(0,len(rows),4):
    batch=await asyncio.gather(*(one(row,conf,ca) for row in rows[n:n+4]))
    for s in batch:f.write(json.dumps(s)+'\n')
    f.flush();print(n+4,'completed; valid in batch',sum(s['valid'] for s in batch),flush=True)
  meta['end_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
  Path('environment.json').write_text(json.dumps(meta,indent=1))
  Path('capture.sha256').write_text(subprocess.check_output(['sha256sum','events.jsonl','environment.json','collect.py','QUIC_Technical_Repeat.txt']).decode())
asyncio.run(main())
