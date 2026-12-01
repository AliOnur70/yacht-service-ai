"""Local-first web workbench. Run with python -m src.web."""
import argparse
import getpass
import hmac
import json
import os
import secrets
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from starlette.applications import Starlette
from starlette.responses import HTMLResponse, RedirectResponse, Response
from starlette.routing import Route, Mount
from starlette.staticfiles import StaticFiles
from starlette.datastructures import UploadFile

from .pipeline import Pipeline, OfflineProvider, OpenAIProvider
from .store import PolicyError
from .report import comparison_pdf
from .operations import SCENARIOS, load_scenario, system_status, evidence_zip

ROOT = Path(__file__).resolve().parent
TEMPLATES = Environment(loader=FileSystemLoader(ROOT / 'templates'), autoescape=select_autoescape(['html']))
COOKIE = 'ys_session'
FLASH = 'ys_notice'
CSRF = 'ys_csrf'


def create_app(path=None):
    path = Path(path or os.environ.get('YACHT_DB', 'instance/yacht.sqlite'))
    path.parent.mkdir(parents=True, exist_ok=True)
    Pipeline(path).close()

    def page(request, view, status=200, **context):
        csrf = request.cookies.get(CSRF) or secrets.token_urlsafe(32)
        response = HTMLResponse(TEMPLATES.get_template('workbench.html').render(
            view=view, csrf=csrf, notice=request.cookies.get(FLASH,''), **context), status_code=status)
        response.set_cookie(CSRF, csrf, httponly=True, samesite='strict', max_age=28800)
        response.delete_cookie(FLASH)
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        return response

    def token(request):
        return request.cookies.get(COOKIE, '')

    def identity(db, request):
        name = db.actor(token(request))
        return {'name': name, 'role': db.db.execute('SELECT role FROM users WHERE username=?',(name,)).fetchone()[0]}

    def check_csrf(request, form):
        expected = request.cookies.get(CSRF, '')
        actual = form.get('csrf', '')
        if not expected or not isinstance(actual,str) or not hmac.compare_digest(expected,actual):
            raise PolicyError('Invalid form token')

    def go(url):
        return RedirectResponse(url, status_code=303)

    async def login(request):
        if request.method=='GET':
            return page(request,'login')
        db=Pipeline(path)
        try:
            form=await request.form()
            check_csrf(request,form)
            sid=db.login(str(form.get('username','')),str(form.get('password','')))
            response=go('/')
            response.set_cookie(COOKIE,sid,httponly=True,samesite='strict',max_age=28800)
            response.set_cookie(CSRF,secrets.token_urlsafe(32),httponly=True,samesite='strict',max_age=28800)
            return response
        except PolicyError:
            return page(request,'login',403,error='Sign-in or form validation failed.')
        finally:
            db.close()

    def request_presentation(sources,comparison):
        # UI ordering only: never change the domain payload or its fingerprints.
        sources=sorted(sources,key=lambda s:(s['vendor'].casefold(),not s['active'],s['received_at'],s['id']))
        rank={s['id']:i for i,s in enumerate(sources)}
        display=dict(comparison,offers=sorted(comparison['offers'],key=lambda o:rank.get(o['source_id'],len(rank))))
        by_source={}
        counts={}
        for flag in comparison['flags']:
            by_source.setdefault(flag['source_id'],[]).append(flag)
            counts[flag['type']]=counts.get(flag['type'],0)+1
        groups=[]
        for s in sources:
            flags=by_source.pop(s['id'],[])
            s['exception_count']=len(flags)
            s['price_conflict']=any(flag['type']=='conflict' and flag['field']=='price' for flag in flags)
            if flags:
                groups.append({'id':s['id'],'label':s['vendor']+' — '+s['label'],'flags':flags})
        for sid,flags in by_source.items():
            groups.append({'id':sid or 'cross-vendor','label':'Cross-vendor comparison' if sid is None else 'Source '+sid,'flags':flags})
        return sources,display,groups,counts

    async def screen(request):
        db=Pipeline(path)
        try:
            user=identity(db,request)
            rid=request.path_params.get('rid')
            if request.url.path=='/guide':
                return page(request,'guide',user=user)
            if request.url.path=='/health':
                return page(request,'health',user=user,health=system_status(db,token(request)))
            if request.url.path=='/diagnostics':
                return page(request,'diagnostics',user=user,diagnostics=db.diagnostics(token(request)))
            if request.url.path=='/audit':
                return page(request,'audit',user=user,events=db.audit_history(token(request)))
            if not rid:
                rows=[dict(r) for r in db.db.execute('SELECT * FROM requests ORDER BY received_at DESC')]
                return page(request,'home',user=user,requests=rows,scenarios=SCENARIOS)
            req=db.request(token(request),rid)
            sources=db.sources(token(request),rid)
            for s in sources:
                s['candidates']=db.candidates(token(request),s['id'])
                s['runs']=db.runs(token(request),s['id'])
            briefs=[dict(r) for r in db.db.execute('SELECT id,current,created_at FROM briefs WHERE request_id=? ORDER BY rowid DESC',(rid,))]
            sources,comparison,exception_groups,exception_counts=request_presentation(sources,db.comparison(token(request),rid))
            return page(request,'request',user=user,req=req,sources=sources,comparison=comparison,exception_groups=exception_groups,exception_counts=exception_counts,briefs=briefs,approval=db.approval_record(token(request),rid))
        except PolicyError:
            return go('/login') if not token(request) else page(request,'error',403,error='Access denied. Sign in with an authorized account.')
        except ValueError as exc:
            return page(request,'error',404,error=str(exc))
        finally:
            db.close()

    async def action(request):
        db=Pipeline(path)
        form=None
        try:
            user=identity(db,request)
            form=await request.form(max_files=1,max_fields=20,max_part_size=150000)
            try:
                check_csrf(request,form)
            except PolicyError:
                db.deny(user['name'],'csrf','web')
            t=token(request)
            op=request.path_params['op']
            rid=str(form.get('rid',''))
            def val(key): return str(form.get(key,''))
            notice='Changes saved.'
            if op=='logout':
                db.logout(t)
                response=go('/login'); response.delete_cookie(COOKIE); response.delete_cookie(CSRF)
                return response
            if op=='create':
                rid=db.create_request(t,val('category'),val('summary'),val('yacht') or None,authorized=val('authorized')=='yes')
            elif op=='demo':
                db.actor(t,{'coordinator'})
                data=load_scenario(val('scenario') or 'ac_maintenance')
                rid=db.create_request(t,**data['request'],authorized=True)
                for q in data['quotes']:
                    db.register_source(t,rid,**q,authorized=True)
            elif op=='export':
                if val('authorized')!='yes':
                    raise ValueError('Confirm that this request is safe to export')
                raw=evidence_zip(db,t,rid)
                return Response(raw,media_type='application/zip',headers={'Content-Disposition':'attachment; filename="yacht-evidence-'+rid+'.zip"','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
            elif op=='source':
                db.actor(t,{'coordinator'})
                kwargs={'revision_of':val('revision') or None,'authorized':val('authorized')=='yes'}
                upload=form.get('pdf')
                has_pdf=isinstance(upload,UploadFile) and bool(upload.filename)
                mode=val('input_mode') or ('pdf' if has_pdf else 'text')
                manual={f:val('manual_'+f) for f in ('scope','price','currency','price_basis','availability','duration','exclusions','terms')}
                if mode not in {'text','pdf','manual'}:
                    raise ValueError('Choose a supported input method')
                if (mode!='text' and val('content').strip()) or (mode!='pdf' and has_pdf) or (mode!='manual' and any(v.strip() for v in manual.values())):
                    raise ValueError('Submit only one input method at a time')
                if mode=='pdf':
                    if not has_pdf: raise ValueError('Choose a text-based PDF')
                    raw=await upload.read(5_000_001)
                    sid=db.register_pdf(t,rid,val('vendor'),val('label'),raw,**kwargs)
                elif mode=='manual':
                    sid=db.register_manual(t,rid,val('vendor'),val('label'),manual,**kwargs)
                else:
                    sid=db.register_source(t,rid,val('vendor'),val('label'),val('content'),**kwargs)
            elif op=='exclude':
                sid=val('sid')
                db.exclude_source(t,rid,sid,val('reason'))
            elif op=='bulk_review':
                sid=val('sid')
                counts=db.bulk_review(t,rid,sid,val('decision'))
                notice=(f"{counts['approve']} approved; {counts['open']} unresolved; "
                        f"{counts['reject']} rejected; {counts['preserved_corrections']} corrections preserved.")
            elif op=='acknowledge':
                db.acknowledge_exception(t,rid,val('fingerprint'),val('note'))
                notice='Exception acknowledged. The underlying flag remains visible.'
            elif op in {'extract','review'}:
                sid=val('sid')
                if not any(s['id']==sid for s in db.sources(t,rid)):
                    raise ValueError('Source is not part of this request')
                if op=='extract':
                    if val('mode') not in {'live','offline'}: raise ValueError('Unknown extraction mode')
                    provider=OpenAIProvider() if val('mode')=='live' else OfflineProvider()
                    db.extract(t,sid,provider,allow_external=val('external')=='yes')
                    run=db.runs(t,sid)[-1]
                    notice='Extraction completed; review the candidates.' if run['status']!='insufficient' else 'Insufficient quotation information; inspect or exclude this source.'
                else:
                    cid=val('cid')
                    if not any(c['id']==cid for c in db.candidates(t,sid)): raise ValueError('Field is not part of this source')
                    db.review(t,cid,val('decision'),val('value') or None,val('evidence') or None,int(val('line')) if val('line') else None)
            elif op=='transition': db.transition(t,rid,val('state'),note=val('note'))
            elif op=='brief': db.compose_brief(t,rid)
            else: raise ValueError('Unsupported action')
            anchor = '#'+cid if op=='review' else '#'+sid if op in {'extract','source','exclude','bulk_review'} else '#briefs' if op in {'brief','transition'} else ''
            if op=='acknowledge': anchor='#comparison'
            response=go('/request/'+rid+anchor)
            response.set_cookie(FLASH,notice,httponly=True,samesite='strict',max_age=60)
            return response
        except PolicyError:
            return page(request,'error',403,error='Action denied. Check account permissions and form authorization.')
        except ValueError as exc:
            return page(request,'error',400,error=str(exc))
        finally:
            if form is not None: await form.close()
            db.close()

    async def download(request):
        db=Pipeline(path)
        try:
            t=token(request); db.actor(t)
            sid=request.path_params['id']
            if request.url.path.startswith('/pdf/'):
                return Response(db.original_pdf(t,sid),media_type='application/pdf',headers={'Content-Disposition':'attachment; filename="source.pdf"','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
            row=db.db.execute('SELECT * FROM briefs WHERE id=?',(sid,)).fetchone()
            if not row: raise ValueError('Unknown brief')
            if request.url.path.startswith('/report/'):
                req=db.request(t,row['request_id'])
                approval=db.approval_record(t,row['request_id'])
                if approval and approval['brief_id']!=sid: approval=None
                raw=comparison_pdf(json.loads(row['payload']),req,dict(row),approval)
                return Response(raw,media_type='application/pdf',headers={'Content-Disposition':'attachment; filename="comparison-'+sid+'.pdf"','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
            return Response(row['payload'],media_type='application/json',headers={'Content-Disposition':'attachment; filename="comparison.json"','Cache-Control':'no-store'})
        except PolicyError: return page(request,'error',403,error='Access denied.')
        except ValueError as exc: return page(request,'error',404,error=str(exc))
        finally: db.close()

    return Starlette(routes=[Route('/login',login,methods=['GET','POST']),Route('/',screen),Route('/request/{rid}',screen),Route('/audit',screen),Route('/diagnostics',screen),Route('/guide',screen),Route('/health',screen),Route('/action/{op}',action,methods=['POST']),Route('/pdf/{id}',download),Route('/brief/{id}',download),Route('/report/{id}',download),Mount('/static',StaticFiles(directory=ROOT/'static'))])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',default=os.environ.get('YACHT_DB','instance/yacht.sqlite'))
    parser.add_argument('--init-user',choices=['coordinator','approver','viewer'])
    parser.add_argument('--username')
    parser.add_argument('--port',type=int,default=8000)
    args=parser.parse_args()
    if args.init_user:
        if not args.username: parser.error('--username is required')
        password=getpass.getpass('New password (at least 12 characters): ')
        if password!=getpass.getpass('Confirm password: '): parser.error('Passwords do not match')
        Path(args.db).parent.mkdir(parents=True,exist_ok=True)
        db=Pipeline(args.db)
        try: db.bootstrap_user(args.username,password,args.init_user)
        finally: db.close()
        print('Local account created.')
    else:
        import uvicorn
        uvicorn.run(create_app(args.db),host='127.0.0.1',port=args.port)


if __name__=='__main__': main()
