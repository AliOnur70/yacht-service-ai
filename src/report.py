"""Render a saved comparison snapshot as a paginated, human-readable PDF."""
import io
from html import escape


def comparison_pdf(payload, request, brief, approval=None):
    import fitz
    def esc(value):
        return escape(str(value if value is not None else 'Unknown'), quote=True)

    labels={'approve':'Approved','correct':'Corrected','open':'Unresolved','reject':'Rejected','pending':'Pending review','not_extracted':'Not extracted'}
    details=payload.get('request_details',request)
    parts=['<h1>YachtService AI</h1><p class="kicker">REVIEWED VENDOR COMPARISON | ACADEMIC PROTOTYPE</p>',
           '<h2>'+esc(details.get('category'))+'</h2>',
           '<p><b>Request:</b> '+esc(payload['request_id'])+'<br><b>Yacht:</b> '+esc(details.get('yacht'))+'<br><b>Brief:</b> '+esc(brief['id'])+' | '+('Current' if brief['current'] else 'Historical')+'<br><b>Created (UTC):</b> '+esc(brief['created_at'])+'<br><b>Snapshot status:</b> '+esc(payload['status'])+'<br><b>Rules:</b> '+esc(payload.get('rule_version'))+'</p>',
           '<p>'+esc(details.get('summary'))+'</p>',
           '<p class="notice">Reviewed information only. Unknowns remain unresolved. Prices may have different bases; no vendor ranking, purchase or external commitment is authorized.</p>',
           '<h2>Offer overview</h2>']
    def value(offer,field):
        return offer['fields'].get(field,{}).get('value')
    for offer in payload.get('offers',[]):
        price=' / '.join(str(v) for v in (value(offer,'price'),value(offer,'currency'),value(offer,'price_basis')) if v is not None) or 'Unknown'
        parts.append('<p class="offer"><b>'+esc(offer['vendor_label'])+'</b> | '+esc(price)+' | Availability: '+esc(value(offer,'availability'))+'</p>')
    parts.append('<h2>Exceptions and differences</h2>')
    for flag in payload.get('flags',[]):
        parts.append('<p><b>'+esc(flag['type'].replace('_',' ').title())+' '+esc(flag.get('field') or '')+'</b> — '+esc(flag['detail'])+'<br><span class="ref">'+esc(flag.get('source_id') or 'Cross-offer comparison')+'</span></p>')
        if flag.get('acknowledgment'):
            a=flag['acknowledgment'];parts.append('<p class="ref">Acknowledged by '+esc(a['actor'])+': '+esc(a['note'])+'</p>')
    if not payload.get('flags'): parts.append('<p>No flags recorded in this snapshot.</p>')
    parts.append('<h2>Reviewed fields and source evidence</h2>')
    for offer in payload.get('offers',[]):
        parts.append('<h3>'+esc(offer['vendor_label'])+'</h3><p class="ref">Source '+esc(offer['source_id'])+'</p>')
        for field,c in offer['fields'].items():
            label=field.replace('_',' ').title()
            # Keep ordinary field/evidence pairs together in a single table row.
            # Long records use flowing paragraphs rather than an oversized indivisible row.
            compact=len(str(c.get('value') or ''))+len(str(c.get('evidence') or ''))<600
            parts.append(('<table class="field"><tr><td>' if compact else '<p class="field">')+'<b>'+esc(label)+'</b>: '+esc(c.get('value'))+' <span class="ref">('+esc(labels.get(c.get('status'),c.get('status') or 'Unknown'))+')</span>')
            if c.get('line'):
                parts.append('<br><span class="ref">'+esc(c.get('source_id'))+' | line '+esc(c['line'])+': '+esc(c.get('evidence'))+'</span>')
            parts.append('</td></tr></table>' if compact else '</p>')
    if approval:
        parts.append('<h2>Subsequent human approval</h2><p><b>'+esc(approval['actor'])+'</b> | '+esc(approval['at'])+'<br>'+esc(approval['note'])+'</p>')
    else:
        parts.append('<p class="notice">No approval note is linked to this saved brief.</p>')
    css='''body{font-family:sans-serif;font-size:10pt;color:#152b40;line-height:1.4}h1{font-size:25pt;color:#102a43;margin:0}h2{font-size:16pt;color:#176a83;margin:14pt 0 5pt}h3{font-size:13pt;color:#102a43;margin:10pt 0 2pt}p{margin:4pt 0 6pt;overflow-wrap:break-word}.kicker{font-size:9pt;color:#377b8b;font-weight:bold}.notice{background:#e5f0f9;padding:8pt}.offer{background:#eef4f7;padding:6pt}.ref{color:#52697e;font-size:9pt}.field{border-bottom:1pt solid #e1e9ef;padding-bottom:4pt}table.field{width:100%;border-collapse:collapse;margin:0 0 3pt}table.field td{padding:3pt 0;border-bottom:1pt solid #e1e9ef}'''
    buffer=io.BytesIO()
    story=fitz.Story(html=''.join(parts),user_css=css)
    writer=fitz.DocumentWriter(buffer)
    page=fitz.paper_rect('a4')
    def rectfn(rect_num,filled):
        return page,fitz.Rect(40,35,page.width-40,page.height-42),None
    story.write(writer,rectfn)
    writer.close()
    with fitz.open(stream=buffer.getvalue(),filetype='pdf') as doc:
        for i,p in enumerate(doc):
            p.draw_line((40,p.rect.height-31),(p.rect.width-40,p.rect.height-31),color=(.75,.81,.85),width=.5)
            p.insert_text((40,p.rect.height-18),'YachtService AI | Saved comparison snapshot',fontsize=8,color=(.32,.41,.49))
            p.insert_text((p.rect.width-82,p.rect.height-18),f'{i+1} / {len(doc)}',fontsize=8,color=(.32,.41,.49))
        return doc.tobytes(garbage=4,deflate=True)
