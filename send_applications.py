#!/usr/bin/env python3
"""Preview and send individually approved application messages. Python 3.10+, standard library."""
import argparse, getpass, json, os, re, smtplib, ssl, sqlite3, sys, time, hashlib
from email.message import EmailMessage
from email.utils import make_msgid
from pathlib import Path
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse
from mimetypes import guess_type

JST=timezone(timedelta(hours=9)); EMAIL=re.compile(r'^[^\s@,;<>]+@[^\s@,;<>]+\.[^\s@,;<>]+$')
def now():return datetime.now(JST)
def write_json(path, value):
    tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(path)
def eligible(r):
    return (isinstance(r,dict) and r.get('stage')=='Ready' and r.get('channel')=='Email' and r.get('verified') is True and r.get('approved') is True and not r.get('sent') and all(isinstance(r.get(k),str) and r[k].strip() for k in ('id','organization','role','reason','subject','message','to','source')) and bool(EMAIL.fullmatch(r['to'])) and '\n' not in r['subject'] and '\r' not in r['subject'] and urlparse(r['source']).scheme in ('https','http') and bool(urlparse(r['source']).netloc))
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('queue',type=Path);ap.add_argument('--send',action='store_true',help='Actually send; otherwise preview only');ap.add_argument('--from-email');ap.add_argument('--host',default='smtp.gmail.com');ap.add_argument('--port',type=int,default=465);ap.add_argument('--attach',type=Path,action='append',default=[],help='Optional CV/cover letter PDF; reviewed for every selected recipient');ap.add_argument('--limit',type=int,default=5,choices=range(1,11));ap.add_argument('--delay',type=int,default=30);ap.add_argument('--output',type=Path,default=Path('send_results.json'));ap.add_argument('--ledger',type=Path,default=Path('send_ledger.sqlite3'));args=ap.parse_args()
    if args.queue.resolve()==args.output.resolve():ap.error('Output must not overwrite queue')
    if args.delay<30:ap.error('Delay must be at least 30 seconds')
    if not 1<=args.port<=65535:ap.error('Invalid SMTP port')
    queue=json.loads(args.queue.read_text(encoding='utf-8-sig')); records=queue.get('records',[])
    if not isinstance(records,list):ap.error('Invalid queue')
    attachment=[]
    for f in args.attach:
        if not f.is_file() or f.suffix.lower()!='.pdf':ap.error('Attachments must be existing PDF files')
        if f.stat().st_size>10*1024*1024:ap.error('Attachment exceeds 10 MB')
        attachment.append((f.name,f.read_bytes()))
    db=sqlite3.connect(args.ledger);db.execute('CREATE TABLE IF NOT EXISTS sends (record_id TEXT PRIMARY KEY, fingerprint TEXT UNIQUE, state TEXT NOT NULL, stamp TEXT NOT NULL, message_id TEXT NOT NULL)');db.commit()
    results=[];candidate=[];seen=set();seen_keys=set()
    for r in records:
        if not eligible(r):print('SKIP: missing approval, verification, personalization or valid contact');continue
        # prevent duplicates for same recipient, organization and exact role even if ID changed
        key=hashlib.sha256('\0'.join([r['to'].strip().lower(),r['organization'].strip().casefold(),r['role'].strip().casefold()]).encode()).hexdigest()
        if r['id'] in seen or key in seen_keys or db.execute('SELECT 1 FROM sends WHERE record_id=? OR fingerprint=?',(r['id'],key)).fetchone():print('SKIP duplicate/previous attempt:',r['organization'],r['role']);continue
        seen.add(r['id']);seen_keys.add(key);candidate.append((r,key))
    candidate=candidate[:args.limit]
    print(f'{len(candidate)} eligible message(s), mode:', 'SEND WITH PER-MESSAGE CONFIRMATION' if args.send else 'PREVIEW ONLY')
    for r,key in candidate:
        print('\n'+'='*55+'\n'+f"{r['organization']} | {r['role']}\nTO: {r['to']}\nSOURCE: {r['source']}\nSUBJECT: {r['subject']}\n{r['message']}\nATTACHMENTS: {', '.join(n for n,b in attachment) or 'none'}")
    if not args.send or not candidate:print('\nNo email sent.');return
    sender=args.from_email or input('Your sending email: ').strip()
    if not EMAIL.fullmatch(sender):ap.error('Invalid sender')
    if input('Type SEND to enable the reviewed batch: ')!='SEND':print('Cancelled');return
    password=os.environ.get('ROBOT_SMTP_PASSWORD') or getpass.getpass('SMTP app password (not your normal account password): ')
    ctx=ssl.create_default_context()
    if args.port==465:smtp=smtplib.SMTP_SSL(args.host,args.port,context=ctx,timeout=30)
    else:
        smtp=smtplib.SMTP(args.host,args.port,timeout=30);smtp.ehlo();smtp.starttls(context=ctx);smtp.ehlo()
    try:
        smtp.login(sender,password)
        for r,key in candidate:
            print(f"\nReview: {r['organization']} | {r['role']} | {r['to']}\n{r['subject']}\n{r['message']}")
            if input('Send this exact message? [y/N] ').strip().lower()!='y':continue
            msg=EmailMessage();msg['From']=sender;msg['To']=r['to'];msg['Subject']=r['subject'];msg['Message-ID']=make_msgid();msg.set_content(r['message'])
            for n,b in attachment:msg.add_attachment(b,maintype='application',subtype='pdf',filename=n)
            # Record before SMTP: uncertain failures are intentionally blocked from automatic retry.
            try:
                db.execute('INSERT INTO sends VALUES(?,?,?,?,?)',(r['id'],key,'attempting',now().isoformat(),msg['Message-ID']));db.commit()
            except sqlite3.IntegrityError:print('Already attempted; skipped');continue
            updated=dict(r);updated['updated']=now().isoformat();updated['approved']=False
            try:
                refused=smtp.send_message(msg)
                if refused:raise RuntimeError('SMTP refused recipient')
                db.execute('UPDATE sends SET state=? WHERE record_id=?',('sent',r['id']));db.commit()
                updated.update(stage='Submitted',sent=now().date().isoformat(),follow=(now().date()+timedelta(days=10)).isoformat(),messageId=msg['Message-ID']);updated['history']=list(r.get('history') or [])+[{'stage':'Submitted','date':updated['updated']}];print('SMTP accepted message (not proof of delivery).')
            except Exception as exc:
                db.execute('UPDATE sends SET state=? WHERE record_id=?',('uncertain',r['id']));db.commit();updated['notes']=(r.get('notes') or '')+'\nSMTP attempt uncertain; check Sent folder before any retry.';print('Send uncertain; stopping to prevent duplicates:',type(exc).__name__);results.append(updated);write_json(args.output,{'version':2,'records':results});break
            results.append(updated);write_json(args.output,{'version':2,'records':results})
            if (r,key)!=candidate[-1]:time.sleep(args.delay)
    finally:
        try:smtp.quit()
        except Exception:smtp.close()
        db.close()
    print(f'Import {args.output} into tracker. {sum(r.get("stage")=="Submitted" for r in results)} submitted; check Sent folder and track replies manually.')
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,smtplib.SMTPException) as e:print('Stopped:',type(e).__name__,str(e),file=sys.stderr);sys.exit(1)
