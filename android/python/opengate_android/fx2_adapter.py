# SPDX-License-Identifier: GPL-3.0-or-later
"""Android adapter for the unchanged Arcane Lantern FX2 1.01 kit.
Based on Arcane Lantern https://github.com/ArcaneLantern; ddxbase by Maximapple.
Experimental PR #31 at 8fe1aa030c00d75e8167ac4782658c9c9e120da1.
No camera patch is constructed here: use the original plans, pins and guards.
"""
from __future__ import annotations
import contextlib, importlib, io, json, sys, threading, time
from pathlib import Path
from .crypto_shim import install_cryptodome_sha256_fallback
from .usb_bridge_shim import install_usb_shim, uninstall_usb_shim
from .runtime import verify_unpacked_payload
_LOCK = threading.RLock()
BODY = 'fx2_101'

def _names(n):
    return n in {'ct1_common','ct1_stage2_service','ct6_level1_run','one_session','fx2_apply','fx2_batch','fx2_run'} or n.startswith(('emu_', 'pmca'))

@contextlib.contextmanager
def kit(root, sessions):
    """Temporarily isolate the author's own runner modules from Studio's runners."""
    with _LOCK:
        paths=list(sys.path); saved={n:m for n,m in sys.modules.items() if _names(n)}
        for n in list(saved):sys.modules.pop(n,None)
        tools=Path(root)/'fx2_vendor/windows/tools'
        sys.path[:0]=[str(tools/'camera_tests/CT6_memory_read_check'),str(tools/'camera_tests/CT1_usb_first_contact'),str(tools/'third_party/sony-pmca-re')]
        install_cryptodome_sha256_fallback()
        try:
            A=importlib.import_module('fx2_apply')
            A.c.PRIVATE_ROOT=Path(sessions)/'camera_private/fx2'
            A.PRIVATE=A.c.PRIVATE_ROOT
            A.fx2_run.R.PRIVATE_ROOT=A.c.PRIVATE_ROOT
            yield A
        finally:
            for n in list(sys.modules):
                if _names(n):sys.modules.pop(n,None)
            sys.modules.update(saved);sys.path[:]=paths

def build_plan(A, action, packs):
    allowed={'mp4_3x2','screen_3x2','ddxbase','fx2_pal'}
    if set(packs)-allowed:raise ValueError('FX2 supports the 3840 x 2560 preset only; Cinema Full is unavailable.')
    back=action in ('putback','express-putback')
    if action in ('preflight','dump'):return (('check',) if action=='preflight' else ('dump',))
    if action not in ('apply','express-apply','putback','express-putback'):raise ValueError('Unsupported FX2 action')
    steps=A.STEPS['putback-2560' if back else 'og2560']
    if 'ddxbase' in packs:steps=A.DDX_PUTBACK+steps if back else steps+A.DDX_STEPS
    if 'fx2_pal' in packs:steps=tuple(A.PAL_STEPS.get(s,s) for s in steps)
    return A.plan_for(steps,not back)

def query(root,sessions,offline=False):
    pins=verify_unpacked_payload(Path(root));folder=Path(sessions)/'fx2-summary';latest={'found':False}
    files=sorted(folder.glob('*.json')) if folder.exists() else []
    matching=[p for p in files if json.loads(p.read_text()).get('mode')==('mock' if offline else 'live_usb')]
    if matching:latest=json.loads(matching[-1].read_text())|{'found':True,'ok':True}
    return dict(ok=pins['ok'],pins_verified=pins['ok'],checked_files=pins.get('checked_files',0),pin_errors=pins.get('errors',[]),body_id=BODY,offline_mock=offline,decision='already_applied' if latest.get('state')=='applied' else 'run_preflight_then_safe_daily_apply',packs=['mp4_3x2','screen_3x2'],latest_session=latest,left_behind=False,live_preflight_valid=False)

def execute(root,sessions,action,offline,bridge,firmware,consent,cancel,on_event,packs):
    result=dict(ok=False,body_id=BODY,action=action,mode='mock' if offline else 'live_usb',state='unknown',ready=False,verified=False)
    def emit(event_type,**kw):
        event={'type':event_type,**kw}
        if hasattr(on_event,'onEvent'):on_event.onEvent(json.dumps(event))
        elif callable(on_event):on_event(event)
    def cancelled():return bool(cancel and Path(cancel).exists())
    log=io.StringIO()
    live_started=False
    try:
        pins=verify_unpacked_payload(Path(root))
        if not pins.get('ok'):raise ValueError('FX2 payload verification failed: '+str(pins.get('errors')))
        if not offline and (firmware!='1.01' or not consent):raise ValueError('FX2 requires explicit firmware 1.01 and RAM-change acknowledgement. Nothing was sent.')
        if not offline and bridge is None:raise ValueError('FX2 requires the Android USB bridge. Nothing was sent.')
        packs=set(filter(None,(packs or 'mp4_3x2,screen_3x2').split(',')))
        with kit(root,sessions) as A,contextlib.redirect_stdout(log):
            plan=build_plan(A,action,packs);engine,B,ad=A.engine('android_fx2_'+action)
            # Preserve every original SHA pin, library refusal and in-connection check.
            libs=engine.libraries(list(plan),ad)
            family='PAL' if 'fx2_pal' in packs else 'NTSC';B.FAMILY=family
            emit('plan',body_id=BODY,firmware='1.01',steps=[{'id':s,'summary':ad.what(s)} for s in plan])
            with A.simulated_check(B):
                good,bad=engine.selftest(list(plan),libs,ad)
                if bad:raise ValueError('FX2 original engine self-test failed: '+str(bad))
                if cancelled():raise InterruptedError('Cancelled before any camera session.')
                if offline:
                    session,sim,stopped=engine.simulate(list(plan),libs,ad)
                    raw=session.results
                    if stopped:raise ValueError('Simulated FX2 session stopped: '+str(stopped))
                else:
                    def guard_cancel():
                        if cancelled():raise A.c.StopTest("Cancelled before the next USB operation.")
                        return False
                    install_usb_shim(bridge,cancel_check=guard_cancel)
                    live_started=False
                    original_prepare=ad.prepare;original_judge=ad.judge
                    def prepare(s):
                        if cancelled():raise A.c.StopTest('Cancelled at a step boundary. Previously completed steps may remain applied.')
                        if live_started:emit('step_start',step_id=s,step_index=list(plan).index(s)+1,total_steps=len(plan),summary=ad.what(s))
                        return original_prepare(s)
                    def judge(s,facts):
                        answer=original_judge(s,facts)
                        if live_started:emit('step_done',step_id=s,outcome=answer[1])
                        return answer
                    ad.prepare=prepare;ad.judge=judge
                    try:
                        emit('wait_drive',title='Waiting for FX2 1.01 in Stills / Mass Storage',detail='Experimental FX2 pixel port; original identity and firmware checks run before writes.')
                        def connect(session):
                            nonlocal live_started
                            service=importlib.import_module('ct1_stage2_service')
                            driver=service.connect(session)
                            live_started=True
                            return driver
                        raw=engine.run_live(list(plan),libs,ad,'1.01',connect=connect,record={'model':'ILME-FX2','form':action,'family':family})
                    finally:uninstall_usb_shim()
            rec=raw.get('one_session',{})
            if rec.get('done')!=len(plan):raise ValueError('FX2 session stopped: '+str(raw.get('one_session_stop',rec)))
            state='stock' if action in ('putback','express-putback') else 'applied' if action in ('apply','express-apply') else 'checked'
            result.update(ok=True,ready=True,verified=True,state=state,verdict='VERDICT READY (FX2 '+state+')',steps_run=list(plan),active_packs=sorted(packs),kind='fx2_'+action,family=family)
            emit('complete',**result)
    except (Exception,SystemExit) as e:
        result.update(ok=False,ready=False,verified=False,error=str(e),cancelled=cancelled(),left_behind=bool(live_started))
        emit('error',message=str(e))
    folder=Path(sessions)/'fx2-summary';folder.mkdir(parents=True,exist_ok=True)
    sid=str(time.time_ns());result['session_id']=sid
    (folder/(sid+'.json')).write_text(json.dumps(result,indent=2))
    # Logs contain original diagnostics and remain in the private tree, not export summaries.
    private=Path(sessions)/'camera_private/fx2';private.mkdir(parents=True,exist_ok=True)
    (private/(sid+'-runner.txt')).write_text(log.getvalue())
    return result
