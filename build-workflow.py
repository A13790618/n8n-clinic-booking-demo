import json
nodes=[];con={}
def n(name,typ,ver,x,y,params,**k): nodes.append(dict(id=str(len(nodes)+1),name=name,type='n8n-nodes-base.'+typ,typeVersion=ver,position=[x,y],parameters=params,**k))
def link(a,b,out=0):
    m=con.setdefault(a,{}).setdefault('main',[])
    while len(m)<=out: m.append([])
    m[out].append(dict(node=b,type='main',index=0))
CR={'mySql':{'id':'clinicdb00000001','name':'Clinic demo DB'}}
def sql(name,x,y,q,vals=None,**k):
    p=dict(operation='executeQuery',query=q,options={}); 
    if vals: p['options']['queryReplacement']='={{ ['+', '.join(vals)+'] }}'
    n(name,'mySql',2.4,x,y,p,credentials=CR,**k)
def iff(name,x,y,expr): n(name,'if',2.2,x,y,dict(options={},conditions=dict(options=dict(caseSensitive=True,leftValue='',typeValidation='strict',version=2),combinator='and',conditions=[dict(id=name,leftValue='={{ '+expr+' }}',rightValue='',operator=dict(type='boolean',operation='true',singleValue=True))])))
L="$('Check the form').item.json."
n('New enquiry','webhook',2,0,0,dict(httpMethod='POST',path='clinic-lead',responseMode='responseNode',options={}),webhookId='clinic-lead-demo')
n('Check the form','code',2,220,0,dict(jsCode=r'''const b = $input.first().json.body || {};
const s = (v, max) => String(v ?? '').trim().slice(0, max);
const lead = { name: s(b.name, 80), contact: s(b.contact, 120), message: s(b.message, 1000), wanted: s(b.wanted, 16).replace('T', ' ') };
const errors = [];
if (!lead.name) errors.push('Please enter your name.');
if (!/^\S+@\S+\.\S+$/.test(lead.contact)) errors.push('Please enter a valid email.');
if (!lead.message) errors.push('Please tell us what you need.');
if (!/^\d{4}-\d\d-\d\d \d\d:\d\d$/.test(lead.wanted)) errors.push('Please choose a time.');
const lead_id = 'L' + Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
return [{ json: { ...lead, lead_id, ok: errors.length === 0, errors } }];'''))
iff('Form complete?',440,0,'$json.ok')
n('Ask for missing details','respondToWebhook',1.1,660,200,dict(respondWith='json',responseBody="={{ { status: 'invalid', errors: $json.errors } }}",options=dict(responseCode=400)))
n('AI reads the message','httpRequest',4.2,660,0,dict(method='POST',url='http://127.0.0.1:8790/ai',sendBody=True,specifyBody='json',jsonBody='={{ { message: $json.message } }}',options=dict(timeout=45000)),onError='continueRegularOutput')
n('Safety rules','code',2,880,0,dict(jsCode=r'''const lead = $('Check the form').first().json;
const ai = $input.first().json;
const aiOk = ['normal', 'urgent'].includes(ai.urgency);
// The rule can raise the urgency. The AI can never lower it.
const danger = /(can.?t|cannot|trouble|hard to|difficulty) (breath|swallow)|won.?t stop bleeding|bleeding (won.?t|will not|does not|doesn.?t) stop|swollen face|face is swollen|unconscious/i.test(lead.message);
const urgency = danger || ai.urgency === 'urgent' ? 'urgent' : 'normal';
const summary = String(aiOk && ai.summary ? ai.summary : lead.message).slice(0, 280);
return [{ json: { ...lead, urgency, danger, summary, read_by: aiOk ? 'AI' : 'rules' } }];'''))
W="$('Safety rules').item.json."
sql('Try to book the slot',1100,0,'INSERT IGNORE INTO bookings (slot_time, lead_id, name, contact) SELECT slot_time, $1, $2, $3 FROM slots WHERE slot_time = $4 AND slot_time > NOW()',[W+'lead_id',W+'name',W+'contact',W+'wanted'])
sql('Who has the slot?',1320,0,'SELECT EXISTS(SELECT 1 FROM bookings WHERE slot_time = $1 AND contact = $2) AS mine',[W+'wanted',W+'contact'])
iff('Booked for this person?',1540,0,'Number($json.mine) === 1')
sql('Find the next free times',1760,160,"SELECT GROUP_CONCAT(t ORDER BY t) AS free FROM (SELECT DATE_FORMAT(s.slot_time, '%Y-%m-%d %H:%i') t FROM slots s LEFT JOIN bookings b USING (slot_time) WHERE b.slot_time IS NULL AND s.slot_time > NOW() ORDER BY ABS(TIMESTAMPDIFF(MINUTE, s.slot_time, $1)), s.slot_time LIMIT 3) x",[W+'wanted'])
n('Write both messages','code',2,1980,0,dict(jsCode=r'''const lead = $('Safety rules').first().json;
const r = $input.first().json;
const booked = Number(r.mine) === 1;
const free = booked ? [] : String(r.free || '').split(',').filter(Boolean);
const first = lead.name.split(' ')[0];
const warn = lead.danger ? ' If you have trouble breathing or swallowing, or bleeding that does not stop, call your local emergency number now.' : '';
const customer_reply = (booked ? `Hi ${first}, you are booked for ${lead.wanted}.`
  : free.length ? `Hi ${first}, ${lead.wanted} is not available. The closest free times are ${free.join(', ')}.`
  : `Hi ${first}, we have no free times right now. The clinic will contact you.`) + warn;
const owner_alert = `${lead.urgency === 'urgent' ? 'URGENT: ' : ''}${lead.name}, ${booked ? 'booked ' + lead.wanted : 'NOT booked, wanted ' + lead.wanted}. ${lead.summary}`;
return [{ json: { ...lead, status: booked ? 'booked' : 'offered', free, customer_reply, owner_alert } }];'''))
M="$('Write both messages').item.json."
sql('Save the enquiry',2200,0,'INSERT INTO leads (lead_id,name,contact,message,wanted,status,urgency,summary,read_by,customer_reply,owner_alert) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)',[M+k for k in 'lead_id name contact message wanted status urgency summary read_by customer_reply owner_alert'.split()])
n('Reply to the page','respondToWebhook',1.1,2420,0,dict(respondWith='json',responseBody="={{ { status: "+M+"status, urgency: "+M+"urgency, reply: "+M+"customer_reply, free: "+M+"free } }}",options={}))
n('Owner opens the board','webhook',2,0,420,dict(httpMethod='GET',path='clinic-board',responseMode='responseNode',options={}),webhookId='clinic-board-demo')
sql('Load slots and enquiries',220,420,"SELECT (SELECT JSON_ARRAYAGG(JSON_OBJECT('t', DATE_FORMAT(s.slot_time,'%Y-%m-%d %H:%i'), 'who', b.name) ORDER BY s.slot_time) FROM slots s LEFT JOIN bookings b USING (slot_time)) AS slots, (SELECT JSON_ARRAYAGG(JSON_OBJECT('alert', owner_alert, 'urgency', urgency, 'status', status, 'read_by', read_by) ORDER BY (urgency = 'urgent') DESC, created_at DESC, lead_id DESC) FROM leads) AS leads")
n('Send the board','respondToWebhook',1.1,440,420,dict(respondWith='json',responseBody="={{ { slots: typeof $json.slots === 'string' ? JSON.parse($json.slots) : ($json.slots || []), leads: typeof $json.leads === 'string' ? JSON.parse($json.leads) : ($json.leads || []) } }}",options={}))
for a,b,o in [('New enquiry','Check the form',0),('Check the form','Form complete?',0),('Form complete?','AI reads the message',0),('Form complete?','Ask for missing details',1),('AI reads the message','Safety rules',0),('Safety rules','Try to book the slot',0),('Try to book the slot','Who has the slot?',0),('Who has the slot?','Booked for this person?',0),('Booked for this person?','Write both messages',0),('Booked for this person?','Find the next free times',1),('Find the next free times','Write both messages',0),('Write both messages','Save the enquiry',0),('Save the enquiry','Reply to the page',0),('Owner opens the board','Load slots and enquiries',0),('Load slots and enquiries','Send the board',0)]: link(a,b,o)
json.dump(dict(id='clinicBooking001',name='Clinic booking assistant (demo)',nodes=nodes,connections=con,settings=dict(executionOrder='v1'),active=False),open('workflow.json','w'),indent=2)
print(len(nodes),'nodes')
