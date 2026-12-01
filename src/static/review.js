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
    function reveal() {
        const id=location.hash.slice(1);
        if (!id.startsWith('line-')) return;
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
        requestAnimationFrame(()=>line.scrollIntoView({block:'center'}));
    }
    window.addEventListener('hashchange',reveal);
    reveal();
})();
