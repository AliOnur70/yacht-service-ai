/* Preserve review context across the server's POST/redirect/GET flow.
   Only element IDs and scroll offsets are saved, never quote contents or credentials. */
(() => {
    'use strict';
    const key = 'yachtservice:review:' + location.pathname;
    document.addEventListener('submit', event => {
        const form = event.target;
        if (!(form instanceof HTMLFormElement)) return;
        const action = new URL(form.action).pathname;
        if (!['/action/review', '/action/extract', '/action/bulk_review'].includes(action)) return;
        if (action === '/action/bulk_review') {
            const decision = event.submitter?.value;
            const prompts = {
                approve: 'Confirm you have checked the original source. Approve all supported candidates, preserve corrections, and leave unknown fields unresolved?',
                open: 'Leave all nine fields unresolved? Previous review history will be retained.',
                reject: 'Reject all nine candidate fields? Previous review history will be retained.'
            };
            if (!prompts[decision] || !window.confirm(prompts[decision])) {
                event.preventDefault();
                return;
            }
        }
        const anchor = form.closest('.field, .source');
        if (!anchor || !anchor.id) return;
        const states = Array.from(document.querySelectorAll('#sources details[id]'),
            el => [el.id, el.open]);
        try {
            sessionStorage.setItem(key, JSON.stringify({
                anchor: anchor.id, offset: anchor.getBoundingClientRect().top, states
            }));
        } catch (_) { /* Fragment redirect remains available. */ }
        if (action === '/action/extract') {
            const loading=form.querySelector('.loading');
            if (loading) loading.hidden=false;
            const button=form.querySelector('button');
            if (button) { button.disabled=true; button.textContent='Processing…'; }
        }
    });
    let saved;
    try {
        saved = JSON.parse(sessionStorage.getItem(key));
        sessionStorage.removeItem(key);
    } catch (_) { return; }
    if (!saved || location.hash !== '#' + saved.anchor || !Array.isArray(saved.states)) return;
    for (const [id, open] of saved.states) {
        const el = document.getElementById(id);
        if (el instanceof HTMLDetailsElement) el.open = open === true;
    }
    const anchor = document.getElementById(saved.anchor);
    if (!anchor || !Number.isFinite(saved.offset)) return;
    if (anchor instanceof HTMLDetailsElement) anchor.open = true;
    const restore = () => requestAnimationFrame(() => requestAnimationFrame(() => {
        window.scrollTo(0, window.scrollY + anchor.getBoundingClientRect().top - saved.offset);
    }));
    if (document.readyState === 'complete') restore();
    else window.addEventListener('load', restore, {once:true});
})();

/* Progressive enhancement: retain three usable modes without mixing input fields. */
(() => {
    const mode=document.getElementById('input-method');
    if (!mode) return;
    const panels=document.querySelectorAll('[data-input-mode]');
    const sync=() => {
        for (const panel of panels) {
            const active=panel.dataset.inputMode===mode.value;
            panel.hidden=!active;
            panel.disabled=!active;
        }
    };
    mode.addEventListener('change',sync);
    sync();
})();

/* Search filters and source-line navigation, with ancestor details expanded. */
(() => {
    for (const group of document.querySelectorAll('[data-filter-group]')) {
        const items=Array.from(document.querySelectorAll('[data-filter-item]')).filter(el=>el.dataset.filterItem===group.dataset.filterGroup);
        const search=group.querySelector('[data-search]');
        const category=group.querySelector('[data-category]');
        const apply=()=> {
            const q=(search?.value||'').toLowerCase().trim();
            const c=category?.value||'';
            for (const item of items) item.hidden=!(item.textContent.toLowerCase().includes(q)&&(!c||item.dataset.categoryValue===c));
        };
        search?.addEventListener('input',apply);
        category?.addEventListener('change',apply);
        apply();
    }
    function reveal(sourceLinks=false) {
        const id=location.hash.slice(1);
        if (!id.startsWith('line-') && !(sourceLinks && id.startsWith('SRC-'))) return;
        const line=document.getElementById(id);
        if (!line) return;
        const source=line.closest('.source');
        if(source?.hidden) {
            const group=document.querySelector('[data-filter-group="sources"]');
            if(group) {
                for(const control of group.querySelectorAll('input,select')) {control.value='';control.dispatchEvent(new Event('input'));control.dispatchEvent(new Event('change'));}
            }
            source.hidden=false;
        }
        for(let parent=line.parentElement;parent;parent=parent.parentElement) if(parent instanceof HTMLDetailsElement) parent.open=true;
        if (line===source) {
            const panel=source.querySelector('.vendor-panel');
            if(panel) panel.open=true;
        }
        requestAnimationFrame(()=>line.scrollIntoView({block:'center'}));
    }
    window.addEventListener('hashchange',()=>reveal(true));
    document.addEventListener('click',event=>{
        const link=event.target.closest('a[href^="#SRC-"],a[href^="#line-"]');
        if(link && link.hash===location.hash) reveal(true);
    });
    reveal();
})();

/* Local presentation controls. No data changes, network calls or review decisions. */
(() => {
    const list=document.getElementById('exception-list');
    if(list) {
        const groups=Array.from(list.querySelectorAll('[data-exception-group]'));
        const buttons=Array.from(list.querySelectorAll('[data-flag-filter]'));
        const result=list.querySelector('[data-exception-result]');
        for(const button of buttons) button.addEventListener('click',()=>{
            const type=button.dataset.flagFilter;
            for(const other of buttons) other.setAttribute('aria-pressed',String(other===button));
            let total=0;
            for(const group of groups) {
                const flags=Array.from(group.querySelectorAll('[data-flag-type]'));
                let shown=0;
                for(const flag of flags) {
                    flag.hidden=Boolean(type && flag.dataset.flagType!==type);
                    if(!flag.hidden) shown++;
                }
                total+=shown;
                group.hidden=shown===0;
                const counter=group.querySelector('[data-group-count]');
                const noun=group.dataset.exceptionGroup==='cross-vendor'?'difference':'exception';
                counter.textContent=(type ? shown+' of '+flags.length : String(flags.length))+' '+noun+(flags.length===1?'':'s');
                if(type && shown) group.open=true;
            }
            if(result) result.textContent=total+' '+(total===1?'flag':'flags')+' shown';
        });
    }
    const targets={'.exception-group':'.exception-group','.vendor-panel':'.vendor-panel'};
    for(const button of document.querySelectorAll('[data-panel-action]')) button.addEventListener('click',()=>{
        const selector=targets[button.dataset.panelTarget];
        if(!selector) return;
        for(const panel of document.querySelectorAll(selector)) {
            if(panel.hidden || panel.closest('[hidden]')) continue;
            panel.open=button.dataset.panelAction==='expand';
        }
    });
    for(const control of document.querySelectorAll('[data-candidate-filter]')) {
        const panel=control.closest('.vendor-panel');
        const fields=Array.from(panel.querySelectorAll('[data-review-status]'));
        const result=panel.querySelector('[data-candidate-result]');
        control.addEventListener('change',()=>{
            const value=control.value;
            let count=0;
            for(const field of fields) {
                const status=field.dataset.reviewStatus;
                const match=!value || status===value || (value==='approved' && ['approve','correct'].includes(status));
                field.hidden=!match;
                if(!match) field.open=false;
                if(match) count++;
            }
            result.textContent=count+' of '+fields.length+' fields shown';
        });
    }
    for(const el of document.querySelectorAll('[data-enhance]')) el.hidden=false;
})();
