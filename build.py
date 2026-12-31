#!/usr/bin/env python3
"""Gera o site da Campinas Vinil (home + loja + blog + newsletter) em sitegen/out/.

Entrada: products.json (dados da Nuvemshop), posts/*.html (blog), base/ (site no ar),
fotos JPG locais em FOTOS. Saída: out/campinasvinil-site/ pronta para arrastar no Netlify.
"""
import html, json, os, re, shutil, glob
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, 'base')            # cópia do site no ar (index.html + img/)
FOTOS = os.path.join(HERE, 'fotos')          # JPGs "NN Artista - Album - k (IMG_x).jpg"
OUT = os.path.join(HERE, 'site')
LOJA = 'https://campinasvinil.lojavirtualnuvem.com.br'
WHATS = '5519990489155'
SITE = 'https://campinasvinil.com.br'
GSC = open(os.path.join(HERE, 'gsc-meta.txt')).read().strip() if os.path.exists(os.path.join(HERE, 'gsc-meta.txt')) else ''
SAME_AS = ['https://instagram.com/campinasvinil', 'https://www.youtube.com/@CampinasVinil']
CIDADES = ['Campinas', 'Valinhos', 'Vinhedo', 'Paulínia', 'Sumaré', 'Hortolândia', 'Indaiatuba']
VIDEOS = json.load(open(os.path.join(HERE, 'videos.json'))) if os.path.exists(os.path.join(HERE, 'videos.json')) else {}

e = html.escape


def money(v):
    s = f'{float(v):,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    return 'R$ ' + s


def slugify(s):
    import unicodedata
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def wa(text):
    from urllib.parse import quote
    return f'https://wa.me/{WHATS}?text=' + quote(text, safe='')


# ---------- produtos ----------
def parse(o):
    name = o['name']
    m = re.match(r'LP (?:Vinil (?:Duplo )?|Picture Disc )(.*?) - (.*?)(?: \((.*?)\))?( Completo)?$', name)
    artist, title, extra = m.group(1), m.group(2), (m.group(3) or '')
    if m.group(4):
        extra = (extra + ' · completo').strip(' ·')
    fmt = 'LP duplo' if 'Duplo' in name else ('Picture disc' if 'Picture' in name else 'LP')
    d = html.unescape(o['desc_html'])
    ps = re.findall(r'<p>(.*?)</p>', d, re.S)
    clean = lambda t: re.sub(r'<[^>]+>', '', t).replace('\xa0', ' ').strip()
    info = {}
    for p in ps:
        mm = re.match(r'\s*<strong>(.*?):</strong>\s*(.*)', p, re.S)
        if mm:
            info[mm.group(1).strip()] = clean(mm.group(2))
    resumo = clean(ps[0]) if ps else ''
    if not info and len(ps) >= 3:
        # formato novo (30/12): parágrafos livres; "Estado: ..." em texto corrido
        txt = [clean(p) for p in ps]
        est = next((t for t in txt if t.startswith('Estado:')), '')
        G = r'(NM|EX|VG\+|VG-|VG|G\+|G)(?![\w+-])'
        gc = re.search(r'[Cc]apa[^.]*?\b' + G, est)
        gm = re.search(r'[Vv]inil:? ' + G, est)
        if gc and gm:
            info = {'Ficha': txt[1], 'Estado': f'CAPA {gc.group(1)} / MÍDIA {gm.group(1)}',
                    'Vem junto': (lambda v: v[:1].upper() + v[1:])(est[len('Estado:'):].strip())}
    estado = info.get('Estado', '')
    g = re.match(r'CAPA(?: \(PVC\))? (\S+) / MÍDIAS? (\S+)', estado)
    capa, midia = (g.group(1), g.group(2)) if g else (('SS', 'SS') if estado.startswith('SS') else ('', ''))
    nums = [m.group(1) for m in (re.search(r'img_(\d+)', i) for i in o['imgs']) if m]
    slug = slugify(f'{artist} {title}')
    return dict(id=o['id'], slug=slug, artist=artist, title=title, extra=extra, fmt=fmt,
                price=o['price'], pix=float(o['price']) * 0.95, url=o['url'], cat=(o['cat'] or ['Outros'])[0],
                resumo=resumo, ficha=info.get('Ficha', ''), estado=estado, vem=info.get('Vem junto', ''),
                capa=capa, midia=midia, nums=nums, stock=o.get('stock'), video=VIDEOS.get(str(o['id'])),
                vendido=bool(o.get('vendido')) or not (o.get('stock') or 0) > 0)


def fotos(p, outdir, raw_imgs=None):
    os.makedirs(outdir, exist_ok=True)
    res = []
    faltando = [n for n in p['nums'] if not glob.glob(os.path.join(FOTOS, f'*(IMG_{n}).jpg'))]
    if faltando or not p['nums']:
        # sem foto local: usa as fotos da própria Nuvemshop
        print(f"aviso: {p['artist']} - {p['title']} sem foto local; usando as fotos da loja")
        return [('https:' + u + '-1024-1024.webp', 'https:' + u + '-480-0.webp', (1024, 1024)) for u in (raw_imgs or [])]
    for k, n in enumerate(p['nums'], 1):
        src = glob.glob(os.path.join(FOTOS, f'*(IMG_{n}).jpg'))[0]
        im = Image.open(src).convert('RGB')
        big = im.copy(); big.thumbnail((1400, 1400))
        big.save(os.path.join(outdir, f'{k}.jpg'), quality=80, progressive=True)
        sm = im.copy(); sm.thumbnail((600, 600))
        sm.save(os.path.join(outdir, f'{k}-p.jpg'), quality=78, progressive=True)
        res.append((f'{k}.jpg', f'{k}-p.jpg', big.size))
    return res


# ---------- layout ----------
FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wdth,wght@12..96,75..100,400..800&family=IBM+Plex+Mono:wght@400;500&family=Instrument+Sans:wght@400;600&display=swap">'


def head(title, desc, path, img='/img/compartilhar.png', ld=''):
    return f'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="theme-color" content="#17130F">
{GSC}
<link rel="canonical" href="https://campinasvinil.com.br{path}">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="https://campinasvinil.com.br{path}">
<meta property="og:image" content="{img if img.startswith('http') else 'https://campinasvinil.com.br' + img}">
<link rel="icon" href="/img/simbolo-pos.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png">
{FONTS}
<link rel="stylesheet" href="/css/site.css">
{ld}</head>
<body>
'''


def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace('</', '<\\/') + '</script>\n'


STORE_LD = {
    '@context': 'https://schema.org', '@type': 'Store', '@id': SITE + '/#loja',
    'name': 'Campinas Vinil', 'url': SITE + '/', 'logo': SITE + '/img/apple-touch-icon.png',
    'image': SITE + '/img/compartilhar.png',
    'description': 'Discos de vinil usados, garimpados e avaliados em Campinas/SP. Compramos coleções de discos em Campinas e região.',
    'telephone': '+55 19 99048-9155', 'email': 'contato@campinasvinil.com.br',
    'address': {'@type': 'PostalAddress', 'addressLocality': 'Campinas', 'addressRegion': 'SP', 'addressCountry': 'BR'},
    'areaServed': [{'@type': 'City', 'name': c} for c in CIDADES],
    'currenciesAccepted': 'BRL', 'paymentAccepted': 'Pix, cartão de crédito',
    'sameAs': SAME_AS,
}


def topo(ativo=''):
    def a(href, txt, key):
        cur = ' aria-current="page"' if key == ativo else ''
        return f'<a href="{href}"{cur}>{txt}</a>'
    return f'''<header class="topo">
  <div class="wrap">
    <a href="/" aria-label="Campinas Vinil, início"><img src="/img/logo-horizontal-pos.svg" alt="Campinas Vinil" width="113" height="40"></a>
    <nav aria-label="Seções">
      {a('/loja/', 'Discos à venda', 'loja')}
      {a('/#gradacao', 'Gradação', 'grad')}
      {a('/blog/', 'Blog', 'blog')}
      {a('/vender-colecao/', 'Vender sua coleção', 'vender')}
    </nav>
    <a class="btn" href="/loja/">Ver os discos</a>
  </div>
</header>
'''


BREVO_FORM = 'https://d8766dca.sibforms.com/serve/MUIFAKPYuaTdamaoxwZQNErFKE3GVaf0fr7T_XoVgKJe5-VpxRqegoDt0qvF4TTfTr26OlALKCRSCIKLZGfMUuOK7NiPy9OSzmynxiiNFhpFehw685n5Mlt-vWS3Bx5ogFUCabiw7fS8qH4C0boIjBuyc9usLVvIrkxwqfT10IzsAp9RvZDazwAk1YURs8cCsWGu16KfZaBaCeWlGw=='

NEWS = '''<section class="news" id="newsletter" aria-labelledby="t-news">
  <div class="wrap">
    <div class="news-txt">
      <p class="mono">Newsletter</p>
      <h2 id="t-news">o garimpo da semana no seu e-mail<span class="ponto">.</span></h2>
      <p>Uma vez por semana: os discos que chegaram, a história de um deles e o aviso antes de ir pro Instagram. Sem spam, sai quando quiser.</p>
    </div>
    <form class="news-form" method="POST" action="{BREVO_FORM}">
      <p class="oculto"><label>Não preencha: <input name="email_address_check" value="" tabindex="-1" autocomplete="off"></label></p>
      <input type="hidden" name="locale" value="pt">
      <label for="news-email">E-mail</label>
      <input id="news-email" name="EMAIL" type="email" autocomplete="email" required placeholder="voce@email.com">
      <button class="btn btn-selo" type="submit">Quero receber <span class="seta" aria-hidden="true">→</span></button>
      <p class="news-aviso">Você vai receber um e-mail para confirmar a inscrição.</p>
    </form>
  </div>
</section>
'''.replace('{BREVO_FORM}', BREVO_FORM)

RODAPE = f'''<footer class="sulco">
  <div class="wrap">
    <img src="/img/assinatura-neg.svg" alt="Campinas Vinil · discos · garimpo · Campinas/SP" width="260" height="71">
    <nav aria-label="Links">
      <a href="/loja/">Discos à venda</a>
      <a href="/blog/">Blog</a>
      <a href="https://instagram.com/campinasvinil">Instagram @campinasvinil</a>
      <a href="https://www.youtube.com/@CampinasVinil">YouTube</a>
      <a href="{e(wa('Oi! Vim pelo site da Campinas Vinil.'))}">WhatsApp (19) 99048-9155</a>
    </nav>
    <small>© 2026 Campinas Vinil · Campinas/SP · contato@campinasvinil.com.br</small>
  </div>
</footer>
</body>
</html>
'''


def pagina(title, desc, path, corpo, ativo='', img='/img/compartilhar.png', news=True, ld=''):
    return head(title, desc, path, img, ld) + topo(ativo) + '<main>\n' + corpo + (NEWS if news else '') + '</main>\n' + RODAPE


def selo(p):
    if p['capa'] == 'SS':
        return '<span class="pilula-mini">Lacrado</span>'
    return f'<span class="pilula-mini" title="Capa {e(p["capa"])} / Disco {e(p["midia"])}">Capa {e(p["capa"])} · Disco {e(p["midia"])}</span>'


def card(p, imgs):
    capa = imgs[0][1] if imgs[0][1].startswith('http') else f'/loja/{p["slug"]}/{imgs[0][1]}'
    sub = ' · '.join(x for x in [p['fmt'], p['extra']] if x)
    vend = '<span class="tarja-vendido">Vendido</span>' if p['vendido'] else ''
    preco = '<p class="preco"><strong>Vendido</strong></p>' if p['vendido'] else f'<p class="preco"><strong>{money(p["price"])}</strong> <span>{money(p["pix"])} no Pix</span></p>'
    return f'''<li class="disco-card{' vendido' if p['vendido'] else ''}" data-cat="{e(slugify(p['cat']))}">
  <a href="/loja/{p['slug']}/">
    <div class="capa">{vend}<img src="{capa}" alt="Capa de {e(p['title'])}, {e(p['artist'])}" loading="lazy" width="600" height="600"></div>
    <p class="mono artista">{e(p['artist'])}</p>
    <h3>{e(p['title'])}</h3>
    <p class="sub">{e(sub)}</p>
    {selo(p)}
    {preco}
  </a>
</li>'''


def comprar_form(p, cls='btn btn-selo', txt='Comprar'):
    return f'''<form class="form-comprar" method="post" action="{LOJA}/comprar/">
        <input type="hidden" name="add_to_cart" value="{p['id']}">
        <input type="hidden" name="quantity" value="1">
        <button class="{cls}" type="submit">{txt} <span class="seta" aria-hidden="true">→</span></button>
      </form>'''


def produto_page(p, imgs):
    galeria = '\n'.join(
        f'<li><a href="{g}" class="thumb{" ativo" if i == 0 else ""}" data-grande="{g}"><img src="{t}" alt="Foto {i+1} de {e(p["title"])}" loading="lazy" width="600" height="600"></a></li>'
        for i, (g, t, _) in enumerate(imgs))
    video = ''
    vthumb = ''
    vslot = ''
    vbotao = ''
    if p['video']:
        vthumb = f'<li><button type="button" class="thumb-video" data-video="{e(p["video"])}" aria-label="Ver o disco tocando"><img src="{imgs[0][1]}" alt="" loading="lazy" width="600" height="600"><span class="play" aria-hidden="true">▶</span><span class="rotulo">tocando</span></button></li>'
        vslot = f'<div class="video-grande" id="video-grande" hidden data-titulo="{e(p["artist"])} - {e(p["title"])} tocando"></div>'
        vbotao = '<button type="button" class="btn-ouvir" id="btn-ouvir"><span aria-hidden="true">▶</span> Ver e ouvir o disco tocando</button>'
    sub = ' · '.join(x for x in [p['fmt'], p['extra']] if x)
    if p['vendido']:
        compra = f'''<p class="preco-grande vendido"><strong>Vendido</strong><span>Este disco já foi para uma nova casa.</span></p>
        <div class="acoes-compra">
          <a class="btn btn-selo" href="/loja/">Ver discos disponíveis <span class="seta" aria-hidden="true">→</span></a>
          <a class="btn btn-linha" href="{e(wa(f"Oi! Vi no site que o disco {p['artist']} - {p['title']} foi vendido. Vocês têm outro parecido?"))}">Procurar um parecido</a>
        </div>'''
    else:
        compra = f'''<p class="preco-grande"><strong>{money(p['price'])}</strong><span>{money(p['pix'])} no Pix (5% off)</span></p>
        <div class="acoes-compra">
          {comprar_form(p)}
          <a class="btn btn-linha" href="{e(wa(f"Oi! Vi no site o disco {p['artist']} - {p['title']}. Ainda está disponível?"))}">Perguntar no WhatsApp</a>
        </div>
        <p class="aviso">Você finaliza a compra na nossa loja segura (Nuvemshop): frete, Pix ou cartão. É peça única.</p>
        <p class="aviso aviso-local">Mora em Campinas? <a href="{e(wa(f"Oi! Moro em Campinas e quero o disco {p['artist']} - {p['title']}. Dá pra combinar a retirada sem frete?"))}">Chame no WhatsApp</a> para combinar a retirada sem frete.</p>'''
    from urllib.parse import quote
    link = f"{SITE}/loja/{p['slug']}/"
    texto = f"{p['artist']} - {p['title']} na Campinas Vinil"
    compartilhar = f'''<div class="compartilhar">
          <p class="mono">Mostre pra alguém</p>
          <div class="cmp-botoes">
            <button type="button" class="cmp-btn" id="cmp-nativo" hidden data-titulo="{e(texto)}" data-url="{link}">Compartilhar</button>
            <a class="cmp-btn" href="https://wa.me/?text={quote(texto + ': ' + link, safe='')}" target="_blank" rel="noopener">WhatsApp</a>
            <a class="cmp-btn" href="https://www.facebook.com/sharer/sharer.php?u={quote(link, safe='')}" target="_blank" rel="noopener">Facebook</a>
            <button type="button" class="cmp-btn" id="cmp-copiar" data-url="{link}">Copiar link</button>
          </div>
          <p class="cmp-ok" id="cmp-ok" role="status" aria-live="polite"></p>
        </div>
<script>
(function(){{
  var n=document.getElementById('cmp-nativo'), c=document.getElementById('cmp-copiar'), ok=document.getElementById('cmp-ok');
  if(navigator.share){{n.hidden=false;n.addEventListener('click',function(){{navigator.share({{title:n.dataset.titulo,text:n.dataset.titulo,url:n.dataset.url}}).catch(function(){{}});}});}}
  c.addEventListener('click',function(){{var u=c.dataset.url;function feito(){{ok.textContent='Link copiado. É só colar no Instagram, WhatsApp ou onde quiser.';}}
    if(navigator.clipboard){{navigator.clipboard.writeText(u).then(feito,function(){{prompt('Copie o link:',u);}});}}else{{prompt('Copie o link:',u);}}}});
}})();
</script>'''
    nota = 'Lacrado de fábrica' if p['capa'] == 'SS' else f'Capa <b>{e(p["capa"])}</b> · Disco <b>{e(p["midia"])}</b>'
    corpo = f'''<section class="produto">
  <div class="wrap">
    <p class="mono trilha"><a href="/loja/">Discos à venda</a> / {e(p['cat'])}</p>
    <div class="produto-grid">
      <div class="galeria">
        <a class="foto-grande" href="{imgs[0][0]}"><img id="foto-grande" src="{imgs[0][0]}" alt="{e(p['artist'])} - {e(p['title'])}" width="{imgs[0][2][0]}" height="{imgs[0][2][1]}"></a>
        {vslot}
        <ul class="thumbs">{galeria}{vthumb}</ul>
      </div>
      <div class="info">
        <p class="mono artista">{e(p['artist'])}</p>
        <h1>{e(p['title'])}</h1>
        <p class="sub">{e(sub)}</p>
        <p class="nota-disco">{nota}</p>
        {vbotao}
        {compra}
        <p class="resumo">{e(p['resumo'])}</p>
        <dl class="ficha">
          <dt>Ficha</dt><dd>{e(p['ficha'])}</dd>
          <dt>Estado</dt><dd>{e(p['estado'])} <a href="/#gradacao">o que é isso?</a></dd>
          <dt>Vem junto</dt><dd>{e(p['vem'])}</dd>
          <dt>Envio</dt><dd>Para todo o Brasil, com o vinil fora da capa para não rasgar a emenda. Ou retirada em Campinas, combinada pelo WhatsApp.</dd>
        </dl>
        {compartilhar}
        {video}
      </div>
    </div>
  </div>
</section>
<dialog class="lb" id="lb" aria-label="Fotos de {e(p['title'])}">
  <button class="lb-fechar" type="button" aria-label="Fechar">×</button>
  <button class="lb-seta lb-ant" type="button" aria-label="Foto anterior">‹</button>
  <div class="lb-palco"><img id="lb-img" alt=""></div>
  <button class="lb-seta lb-prox" type="button" aria-label="Próxima foto">›</button>
  <p class="lb-info mono"><span id="lb-n"></span> · toque na foto para dar zoom</p>
</dialog>
<script>
(function(){{
  var fotos=[].map.call(document.querySelectorAll('.thumb'),function(a){{return a.dataset.grande}});
  var atual=0, lb=document.getElementById('lb'), im=document.getElementById('lb-img'), n=document.getElementById('lb-n'), palco=lb.querySelector('.lb-palco');
  var g=document.getElementById('foto-grande');
  function marca(i){{document.querySelectorAll('.thumb').forEach(function(t,k){{t.classList.toggle('ativo',k===i)}});}}
  function mostra(i){{atual=(i+fotos.length)%fotos.length;im.src=fotos[atual];n.textContent=(atual+1)+' de '+fotos.length;palco.classList.remove('zoom');im.style.transformOrigin='';}}
  function abre(i){{mostra(i);lb.showModal();document.body.style.overflow='hidden';}}
  lb.addEventListener('close',function(){{document.body.style.overflow='';g.src=fotos[atual];marca(atual);}});
  var fg=document.querySelector('.foto-grande'), vg=document.getElementById('video-grande'), vt=document.querySelector('.thumb-video');
  function soFoto(){{if(vg){{vg.hidden=true;vg.innerHTML='';fg.hidden=false;if(vt)vt.classList.remove('ativo');}}}}
  function tocar(){{if(!vg)return;fg.hidden=true;vg.hidden=false;vg.innerHTML='<iframe src="https://www.youtube-nocookie.com/embed/'+vt.dataset.video+'?autoplay=1&rel=0&playsinline=1" title="'+vg.dataset.titulo+'" referrerpolicy="strict-origin-when-cross-origin" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>';document.querySelectorAll('.thumb').forEach(function(t){{t.classList.remove('ativo')}});vt.classList.add('ativo');}}
  if(vt){{vt.addEventListener('click',function(ev){{ev.preventDefault();tocar();}});document.getElementById('btn-ouvir').addEventListener('click',function(){{tocar();vg.scrollIntoView({{behavior:'smooth',block:'center'}});}});}}
  document.querySelectorAll('.thumb').forEach(function(a,k){{a.addEventListener('click',function(ev){{ev.preventDefault();soFoto();atual=k;g.src=fotos[k];marca(k);}});}});
  document.querySelector('.foto-grande').addEventListener('click',function(ev){{ev.preventDefault();abre(atual);}});
  lb.querySelector('.lb-fechar').onclick=function(){{lb.close();}};
  lb.querySelector('.lb-ant').onclick=function(){{mostra(atual-1);}};
  lb.querySelector('.lb-prox').onclick=function(){{mostra(atual+1);}};
  lb.addEventListener('click',function(ev){{if(ev.target===lb)lb.close();}});
  document.addEventListener('keydown',function(ev){{if(!lb.open)return;if(ev.key==='ArrowLeft')mostra(atual-1);if(ev.key==='ArrowRight')mostra(atual+1);}});
  function origem(ev){{var r=im.getBoundingClientRect();var x=((ev.clientX-r.left)/r.width*100),y=((ev.clientY-r.top)/r.height*100);im.style.transformOrigin=x+'% '+y+'%';}}
  im.addEventListener('click',function(ev){{origem(ev);palco.classList.toggle('zoom');}});
  im.addEventListener('mousemove',function(ev){{if(palco.classList.contains('zoom'))origem(ev);}});
  var x0=null;
  palco.addEventListener('touchstart',function(ev){{x0=ev.touches[0].clientX;}},{{passive:true}});
  palco.addEventListener('touchend',function(ev){{if(x0===null||palco.classList.contains('zoom'))return;var dx=ev.changedTouches[0].clientX-x0;if(Math.abs(dx)>50)mostra(atual+(dx<0?1:-1));x0=null;}});
}})();
</script>
'''
    if p['vendido']:
        desc = f"{p['artist']} - {p['title']} ({p['extra']}). Disco já vendido pela Campinas Vinil. Veja os discos disponíveis."
    else:
        desc = f"{p['artist']} - {p['title']} ({p['extra']}). {p['estado']}. {money(p['price'])} ou {money(p['pix'])} no Pix."
    url = f"{SITE}/loja/{p['slug']}/"
    ld = {
        '@context': 'https://schema.org', '@type': 'Product',
        'name': f"{p['artist']} - {p['title']}" + (f" ({p['extra']})" if p['extra'] else ''),
        'description': p['resumo'], 'sku': str(p['id']), 'category': f"Discos de vinil > {p['cat']}",
        'image': [g if g.startswith('http') else url + g for g, _, _ in imgs], 'url': url,
        'brand': {'@type': 'Brand', 'name': p['artist']},
        'itemCondition': 'https://schema.org/NewCondition' if p['capa'] == 'SS' else 'https://schema.org/UsedCondition',
        'offers': {'@type': 'Offer', 'url': url, 'priceCurrency': 'BRL', 'price': f"{float(p['price']):.2f}",
                   'availability': 'https://schema.org/SoldOut' if p['vendido'] else 'https://schema.org/InStock',
                   'itemCondition': 'https://schema.org/NewCondition' if p['capa'] == 'SS' else 'https://schema.org/UsedCondition',
                   'seller': {'@type': 'Organization', 'name': 'Campinas Vinil', 'url': SITE + '/'},
                   # Política da página "Trocas e devoluções" da loja: 7 dias corridos, devolução pelo correio.
                   'hasMerchantReturnPolicy': {'@type': 'MerchantReturnPolicy', 'applicableCountry': 'BR',
                                               'returnPolicyCategory': 'https://schema.org/MerchantReturnFiniteReturnWindow',
                                               'merchantReturnDays': 7, 'returnMethod': 'https://schema.org/ReturnByMail',
                                               'merchantReturnLink': LOJA + '/trocas-e-devolucoes/'}},
    }
    return pagina(f"{p['artist']} - {p['title']} · vinil usado · Campinas Vinil", desc, f"/loja/{p['slug']}/", corpo, 'loja',
                  img=(imgs[0][0] if imgs[0][0].startswith('http') else f"/loja/{p['slug']}/{imgs[0][0]}"), ld=jsonld(ld))


def loja_page(prods, cards):
    cats = []
    for p in prods:
        if p['cat'] not in cats:
            cats.append(p['cat'])
    chips = '<button class="chip ativo" data-f="todos">Todos</button>' + ''.join(
        f'<button class="chip" data-f="{slugify(c)}">{e(c)}</button>' for c in cats)
    disp = [c for p, c in zip(prods, cards) if not p['vendido']]
    vend = [c for p, c in zip(prods, cards) if p['vendido']]
    vend_html = f'''<h2 class="titulo-vendidos">já vendidos<span class="ponto">.</span></h2>
    <ul class="grade-discos vendidos">
{chr(10).join(vend)}
    </ul>''' if vend else ''
    corpo = f'''<section class="loja-topo">
  <div class="wrap">
    <div class="intro">
      <p class="mono">Discos à venda · {len(disp)} discos</p>
      <h1>discos garimpados<span class="ponto">.</span></h1>
      <p>Cada disco tem foto de verdade, nota separada para a capa e para o disco, e preço com 5% de desconto no Pix. É peça única: quando vende, sai da lista.</p>
    </div>
    <div class="chips" role="group" aria-label="Filtrar por estilo">{chips}</div>
    <ul class="grade-discos">
{chr(10).join(disp)}
    </ul>
    {vend_html}
  </div>
</section>
<script>
document.querySelectorAll('.chip').forEach(function(b){{b.addEventListener('click',function(){{var f=b.dataset.f;document.querySelectorAll('.chip').forEach(function(c){{c.classList.toggle('ativo',c===b)}});document.querySelectorAll('.disco-card').forEach(function(c){{c.hidden=!(f==='todos'||c.dataset.cat===f)}});}});}});
</script>
'''
    return pagina('Discos de vinil usados à venda em Campinas · Campinas Vinil', 'Vinil usado garimpado em Campinas, com fotos reais, nota de capa e disco e 5% de desconto no Pix. Envio para todo o Brasil.', '/loja/', corpo, 'loja')


# ---------- blog ----------
def posts():
    res = []
    for f in sorted(glob.glob(os.path.join(HERE, 'posts', '*.html')), reverse=True):
        s = open(f, encoding='utf-8').read()
        meta = dict(re.findall(r'^(\w+):\s*(.*)$', s.split('---', 2)[1], re.M))
        meta['corpo'] = s.split('---', 2)[2]
        meta['slug'] = os.path.basename(f)[11:-5]
        meta['data'] = os.path.basename(f)[:10]
        res.append(meta)
    return res


MESES = 'janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro'.split()


def data_br(d):
    y, m, dd = d.split('-')
    return f'{int(dd)} de {MESES[int(m)-1]} de {y}'


def post_page(m):
    corpo = f'''<article class="post">
  <div class="wrap estreito">
    <p class="mono trilha"><a href="/blog/">Blog</a> · <time datetime="{m['data']}">{data_br(m['data'])}</time></p>
    <h1>{e(m['titulo'])}</h1>
    <p class="linha-fina">{e(m['resumo'])}</p>
    <div class="texto">{m['corpo']}</div>
  </div>
</article>
'''
    return pagina(f"{m['titulo']} · Blog Campinas Vinil", m['resumo'], f"/blog/{m['slug']}/", corpo, 'blog')


def blog_page(ps):
    itens = '\n'.join(f'''<li><a href="/blog/{m['slug']}/"><p class="mono"><time datetime="{m['data']}">{data_br(m['data'])}</time></p><h2>{e(m['titulo'])}</h2><p>{e(m['resumo'])}</p><span class="mais">Ler <span class="seta" aria-hidden="true">→</span></span></a></li>''' for m in ps)
    corpo = f'''<section class="blog-topo">
  <div class="wrap estreito">
    <div class="intro">
      <p class="mono">Blog</p>
      <h1>do garimpo pra vitrola<span class="ponto">.</span></h1>
      <p>Toda semana, a história de um disco que chegou, de um artista ou de uma prensagem.</p>
    </div>
    <ul class="lista-posts">{itens}</ul>
  </div>
</section>
'''
    return pagina('Blog · Campinas Vinil', 'Histórias dos discos garimpados pela Campinas Vinil.', '/blog/', corpo, 'blog')


def vender_page():
    cidades = ', '.join(CIDADES[:-1]) + ' e ' + CIDADES[-1]
    zap = e(wa('Oi! Tenho uma coleção de discos de vinil e queria uma avaliação.'))
    corpo = f'''<section class="vender-hero sulco">
  <div class="wrap">
    <p class="mono">Compramos sua coleção</p>
    <h1>vende seus discos de vinil pra gente<span class="ponto">.</span></h1>
    <p class="lead">Coleção herdada, caixa no armário, discos que ninguém mais toca. A Campinas Vinil compra discos de vinil usados em {cidades}. Você manda as fotos, a gente avalia e faz uma proposta justa, sem compromisso.</p>
    <div class="acoes"><a class="btn btn-selo" href="{zap}">Mandar fotos no WhatsApp <span class="seta" aria-hidden="true">→</span></a></div>
  </div>
</section>
<section>
  <div class="wrap">
    <div class="intro"><p class="mono">Como funciona</p><h2>do armário pro Pix em 3 passos<span class="ponto">.</span></h2></div>
    <div class="cards">
      <article class="card"><span class="num">01</span><h3>manda as fotos</h3><p>Foto das lombadas e de algumas capas já basta pra começar. Pode ser pelo WhatsApp (19) 99048-9155.</p></article>
      <article class="card"><span class="num">02</span><h3>a gente avalia</h3><p>Olhamos artista, prensagem e estado de cada disco, com o mesmo cuidado da nossa gradação de capa e disco.</p></article>
      <article class="card"><span class="num">03</span><h3>proposta e retirada</h3><p>Se a proposta fizer sentido pra você, combinamos pelo WhatsApp a retirada dos discos e o pagamento.</p></article>
    </div>
  </div>
</section>
<section class="gradacao">
  <div class="wrap">
    <div class="intro"><p class="mono">O que compramos</p><h2>de um disco a uma coleção inteira<span class="ponto">.</span></h2></div>
    <ul class="lista-compra">
      <li><b>MPB, samba e bossa nova</b>Chico, Gil, Caetano, Milton, Elis, Jorge Ben, Clara Nunes e companhia.</li>
      <li><b>Rock nacional e internacional</b>Dos anos 60 aos 90, nacionais e importados.</li>
      <li><b>Jazz, soul, reggae e black music</b>Discos de época e boas reedições.</li>
      <li><b>Discos raros e de colecionador</b>Primeiras prensagens, tiragens numeradas, picture discs, lacrados.</li>
      <li><b>Coleções inteiras</b>Herança, mudança, acervo de rádio ou de DJ.</li>
    </ul>
  </div>
</section>
<section>
  <div class="wrap">
    <div class="intro"><p class="mono">Área atendida</p><h2>buscamos em Campinas e região<span class="ponto">.</span></h2>
    <p>Atendemos {cidades}. Mora em outra cidade? Manda as fotos mesmo assim que a gente vê como faz.</p></div>
    <ul class="cidades">{''.join(f'<li>{c}</li>' for c in CIDADES)}</ul>
    <p style="margin-top:32px"><a class="btn btn-tinta" href="{zap}">Pedir avaliação no WhatsApp <span class="seta" aria-hidden="true">→</span></a></p>
  </div>
</section>
'''
    ld = dict(STORE_LD)
    ld = {'@context': 'https://schema.org', '@type': 'Service', 'name': 'Compra de discos de vinil e coleções',
          'serviceType': 'Compra de discos de vinil usados', 'provider': {'@id': SITE + '/#loja', '@type': 'Store', 'name': 'Campinas Vinil', 'url': SITE + '/'},
          'areaServed': [{'@type': 'City', 'name': c} for c in CIDADES], 'url': SITE + '/vender-colecao/'}
    return pagina('Vender discos de vinil em Campinas · compramos sua coleção · Campinas Vinil',
                  f'A Campinas Vinil compra discos de vinil usados e coleções em {cidades}. Mande fotos pelo WhatsApp e receba uma proposta.',
                  '/vender-colecao/', corpo, 'vender', ld=jsonld(ld))


def sitemap(prods, ps):
    from datetime import date
    hoje = date.today().isoformat()
    urls = [('/', hoje, '1.0'), ('/loja/', hoje, '0.9'), ('/vender-colecao/', hoje, '0.8'), ('/blog/', hoje, '0.7')]
    urls += [(f"/loja/{p['slug']}/", hoje, '0.5' if p['vendido'] else '0.8') for p in prods]
    urls += [(f"/blog/{m['slug']}/", m['data'], '0.6') for m in ps]
    body = ''.join(f'<url><loc>{SITE}{u}</loc><lastmod>{d}</lastmod><priority>{pr}</priority></url>\n' for u, d, pr in urls)
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + '</urlset>\n'


def obrigado_page():
    corpo = '''<section class="obrigado">
  <div class="wrap estreito">
    <p class="mono">Newsletter</p>
    <h1>falta só confirmar<span class="ponto">.</span></h1>
    <p>Mandamos um e-mail para você. Clique no link de confirmação e pronto: toda semana chega o garimpo novo. Se não achar, olhe no spam ou em Promoções.</p>
    <p><a class="btn btn-tinta" href="/loja/">Ver os discos <span class="seta" aria-hidden="true">→</span></a></p>
  </div>
</section>
'''
    return pagina('Obrigado · Campinas Vinil', 'Confirme sua inscrição na newsletter.', '/obrigado/', corpo, news=False, ld='<meta name="robots" content="noindex">\n')


# ---------- home ----------
def home(prods, imgsmap):
    s = open(os.path.join(BASE, 'index.html'), encoding='utf-8').read()
    css = re.search(r'<style>(.*?)</style>', s, re.S).group(1)
    s = re.sub(r'<style>.*?</style>', '<link rel="stylesheet" href="/css/site.css">', s, flags=re.S)
    s = re.sub(r'\n?<script async src="/\.netlify/scripts/hud[^>]*>\s*</script>', '', s)
    s = s.replace('href="img/', 'href="/img/').replace('src="img/', 'src="/img/')
    # topo e rodapé novos
    s = re.sub(r'<header class="topo">.*?</header>\n', topo(), s, flags=re.S)
    s = re.sub(r'<footer class="sulco">.*', RODAPE, s, flags=re.S)
    # botões da loja apontam para a vitrine do site
    s = s.replace('<a class="btn btn-selo" href="https://campinasvinil.lojavirtualnuvem.com.br">Ir para a loja', '<a class="btn btn-selo" href="/loja/">Ver os discos')
    # vitrine com 6 discos depois do hero/faixa
    destaque = [p for p in prods if not p['vendido']][:8]
    s = s.replace('href="https://campinasvinil.lojavirtualnuvem.com.br">Ver o estoque', 'href="/loja/">Ver os discos')
    vitrine = f'''<section id="discos" class="vitrine" aria-labelledby="t-discos">
    <div class="wrap">
      <div class="intro">
        <p class="mono">Discos à venda</p>
        <h2 id="t-discos">chegou no garimpo<span class="ponto">.</span></h2>
      </div>
      <ul class="grade-discos">
{chr(10).join(card(p, imgsmap[p['id']]) for p in destaque)}
      </ul>
      <p class="ver-todos"><a class="btn btn-tinta" href="/loja/">Ver todos os {len([p for p in prods if not p['vendido']])} discos <span class="seta" aria-hidden="true">→</span></a></p>
    </div>
  </section>

  <section id="como-funciona"'''
    s = s.replace('<section id="como-funciona"', vitrine, 1)
    s = s.replace('</main>', NEWS + '</main>', 1)
    # SEO da home
    s = re.sub(r'<title>.*?</title>', '<title>Campinas Vinil · discos de vinil usados em Campinas · compramos sua coleção</title>', s)
    s = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="Discos de vinil usados em Campinas/SP, com fotos reais e nota honesta de capa e disco. Compramos coleções de discos em Campinas e região. Envio para todo o Brasil.">', s)
    s = re.sub(r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="Campinas Vinil · discos de vinil usados em Campinas">', s)
    if '<link rel="canonical"' not in s:
        s = s.replace('</title>', '</title>\n<link rel="canonical" href="https://campinasvinil.com.br/">', 1)
    s = s.replace('<link rel="stylesheet" href="/css/site.css">', (GSC + '\n' if GSC else '') + '<link rel="stylesheet" href="/css/site.css">\n' + jsonld(STORE_LD), 1)
    # botão do bloco "vender" da home leva à página completa
    s = re.sub(r'<a class="btn btn-claro" href="[^"]*">Mandar fotos', '<a class="btn btn-claro" href="/vender-colecao/">Como vender seus discos', s)
    return s, css


EXTRA_CSS = '''
/* ===== loja, blog, newsletter ===== */
[hidden]{display:none!important}
.video-grande{aspect-ratio:9/16;width:min(100%,calc(78vh*9/16));margin:0 auto;border-radius:6px;overflow:hidden;background:var(--vinil)}
.video-grande iframe{width:100%;height:100%;border:0;display:block}
.thumb-video{position:relative;display:block;width:100%;padding:0;cursor:pointer;border-radius:4px;overflow:hidden;aspect-ratio:1;border:2px solid transparent;background:var(--vinil)}
.thumb-video img{width:100%;height:100%;object-fit:cover;opacity:.45}
.thumb-video.ativo{border-color:var(--selo)}
.thumb-video .play{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:var(--papel);font-size:26px}
.thumb-video .rotulo{position:absolute;left:0;right:0;bottom:6px;text-align:center;font:500 10px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--papel)}
.btn-ouvir{justify-self:start;display:inline-flex;align-items:center;gap:10px;padding:10px 16px;border-radius:999px;border:1.5px solid var(--mogiana);background:transparent;color:var(--mogiana);font:600 15px/1 var(--texto);cursor:pointer}
.btn-ouvir:hover{background:var(--mogiana);color:var(--papel)}
.lb{border:0;padding:0;margin:0;width:100vw;height:100vh;max-width:none;max-height:none;background:rgba(23,19,15,.96);color:var(--papel)}
.lb::backdrop{background:rgba(23,19,15,.96)}
.lb[open]{display:grid;grid-template-columns:64px 1fr 64px;grid-template-rows:1fr auto;align-items:center}
.lb-palco{grid-column:2;grid-row:1;height:calc(100vh - 70px);display:flex;align-items:center;justify-content:center;overflow:hidden}
.lb-palco img{max-width:100%;max-height:100%;object-fit:contain;cursor:zoom-in;transition:transform .2s ease;user-select:none}
.lb-palco.zoom img{transform:scale(2.4);cursor:zoom-out}
.lb-seta{grid-row:1;width:52px;height:52px;margin:auto;border-radius:50%;border:1.5px solid #7C7264;background:transparent;color:var(--papel);font-size:34px;line-height:1;cursor:pointer}
.lb-seta:hover{border-color:var(--papel)}
.lb-ant{grid-column:1}.lb-prox{grid-column:3}
.lb-fechar{position:absolute;top:14px;right:18px;z-index:2;width:48px;height:48px;border-radius:50%;border:0;background:var(--selo-vivo);color:var(--vinil);font-size:30px;line-height:1;cursor:pointer}
.lb-info{grid-column:1/-1;grid-row:2;text-align:center;color:#CFC5B6;padding:16px 0 22px}
@media(max-width:640px){.lb[open]{grid-template-columns:44px 1fr 44px}.lb-seta{width:40px;height:40px;font-size:26px}}
.disco-card .capa{position:relative}
.tarja-vendido{position:absolute;top:10px;left:10px;z-index:1;font:500 12px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase;background:var(--selo);color:var(--papel);padding:6px 10px;border-radius:999px}
.disco-card.vendido .capa img{filter:grayscale(1) opacity(.7)}
.disco-card.vendido .preco strong{color:var(--tinta-suave)}
.titulo-vendidos{margin:72px 0 28px;font-size:clamp(32px,5vw,48px)}
.preco-grande.vendido strong{color:var(--selo-texto)}
.vender-hero{padding:72px 0 88px}
.vender-hero .mono{color:var(--mogiana-clara)}
.vender-hero h1{margin:16px 0 20px;max-width:12em}
.vender-hero .lead{font-size:19px;color:#CFC5B6;max-width:36em}
.vender-hero .acoes{margin-top:32px}
.lista-compra{list-style:none;margin:0;padding:0;display:grid;gap:0;border-top:2px solid var(--vinil)}
.lista-compra li{padding:18px 0;border-bottom:1px solid var(--linha-forte);color:var(--tinta-suave);display:grid;gap:4px}
.lista-compra b{font:800 26px/1 var(--display);font-variation-settings:'wdth' 75;color:var(--vinil)}
@media(min-width:760px){.lista-compra li{grid-template-columns:340px 1fr;align-items:center}}
.cidades{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:10px}
.cidades li{font:500 14px/1 var(--mono);letter-spacing:.06em;text-transform:uppercase;padding:12px 16px;border:1.5px solid var(--vinil);border-radius:999px}
.topo nav a[aria-current]{color:var(--selo-texto)}
h1{font-size:clamp(48px,9vw,96px)}
.oculto{position:absolute;left:-9999px}
.btn-linha{border-color:var(--vinil);color:var(--vinil);background:transparent}
.estreito{max-width:780px}
.mono.trilha{color:var(--tinta-suave);margin-bottom:24px}
.mono.trilha a{text-decoration:none;border-bottom:1px solid var(--linha-forte)}

.vitrine{padding-bottom:64px}
.ver-todos{margin-top:40px}
.loja-topo{padding-top:56px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:-16px 0 32px}
.chip{font:500 14px/1 var(--mono);letter-spacing:.06em;text-transform:uppercase;padding:10px 16px;border-radius:999px;border:1.5px solid var(--vinil);background:transparent;color:var(--vinil);cursor:pointer}
.chip.ativo,.chip:hover{background:var(--vinil);color:var(--papel)}
.grade-discos{list-style:none;margin:0;padding:0;display:grid;gap:28px 20px;grid-template-columns:repeat(2,1fr)}
@media(min-width:760px){.grade-discos{grid-template-columns:repeat(3,1fr)}}
@media(min-width:1040px){.grade-discos{grid-template-columns:repeat(4,1fr)}}
.disco-card a{display:grid;gap:6px;text-decoration:none}
.disco-card .capa{aspect-ratio:1;overflow:hidden;border-radius:6px;background:var(--recuado);margin-bottom:8px}
.disco-card .capa img{width:100%;height:100%;object-fit:cover;transition:transform .3s ease}
.disco-card a:hover .capa img{transform:scale(1.04)}
.disco-card .artista{font-size:12px;color:var(--selo-texto)}
.disco-card h3{font-size:24px}
.disco-card .sub{font-size:14px;color:var(--tinta-suave)}
.pilula-mini{justify-self:start;white-space:nowrap;font:500 11px/1 var(--mono);letter-spacing:0;padding:6px 10px;border-radius:999px;background:var(--vinil);color:var(--papel)}
.preco{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:baseline;margin-top:4px}
.preco strong{font:800 22px/1 var(--display);font-variation-settings:'wdth' 75}
.preco span{font-size:13px;color:var(--mogiana)}

.produto{padding-top:40px}
.produto-grid{display:grid;gap:40px}
@media(min-width:900px){.produto-grid{grid-template-columns:1.1fr .9fr;align-items:start}.galeria{position:sticky;top:92px}}
.foto-grande{display:block;cursor:zoom-in;border-radius:6px;overflow:hidden;background:var(--recuado)}
.foto-grande img{width:100%;height:auto}
.thumbs{list-style:none;margin:12px 0 0;padding:0;display:grid;grid-template-columns:repeat(5,1fr);gap:8px}
.thumb{display:block;border-radius:4px;overflow:hidden;aspect-ratio:1;border:2px solid transparent}
.thumb.ativo{border-color:var(--selo)}
.thumb img{width:100%;height:100%;object-fit:cover}
.info{display:grid;gap:14px;align-content:start}
.info .artista{color:var(--selo-texto)}
.info h1{font-size:clamp(44px,6vw,72px)}
.info .sub{color:var(--tinta-suave)}
.nota-disco{font-family:var(--mono);font-size:15px}
.nota-disco b{background:var(--vinil);color:var(--papel);padding:2px 8px;border-radius:999px;font-weight:500}
.preco-grande{display:grid;gap:4px;margin-top:6px}
.preco-grande strong{font:800 48px/1 var(--display);font-variation-settings:'wdth' 75}
.preco-grande span{color:var(--mogiana);font-weight:600}
.acoes-compra{display:flex;flex-wrap:wrap;gap:12px;margin-top:6px}
.form-comprar{margin:0}
.form-comprar .btn{cursor:pointer}
.aviso{font-size:14px;color:var(--tinta-suave)}
.resumo{font-size:19px;margin-top:10px}
.ficha{display:grid;grid-template-columns:110px 1fr;gap:12px 16px;margin:8px 0 0;padding-top:20px;border-top:2px solid var(--vinil)}
.ficha dt{font:500 12px/1.6 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--selo-texto)}
.ficha dd{margin:0;color:var(--tinta-suave)}
.video{margin-top:16px;display:grid;gap:10px}
.video-box{position:relative;aspect-ratio:9/16;max-width:360px;border-radius:6px;overflow:hidden;background:var(--vinil)}
.video-box iframe{position:absolute;inset:0;width:100%;height:100%;border:0}

.news{background:var(--selo);color:var(--vinil);border-top:2px solid var(--vinil)}
.news .wrap{display:grid;gap:32px;align-items:center}
@media(min-width:860px){.news .wrap{grid-template-columns:1.1fr .9fr}}
.news-txt{display:grid;gap:16px}
.news-txt p:not(.mono){font-size:19px;max-width:32em}
.news-form{display:grid;gap:8px;background:var(--papel);padding:28px;border-radius:6px;border:2px solid var(--vinil)}
.news-form label{font:500 12px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase;margin-top:6px}
.news-form input{font:17px/1.2 var(--texto);padding:14px;border:1.5px solid var(--linha-forte);border-radius:6px;background:var(--elevado);color:var(--vinil)}
.news-form input:focus{outline:2px solid var(--vinil);outline-offset:1px}
.news-form .btn{margin-top:12px;cursor:pointer;border:0}
.aviso-local a{color:inherit;font-weight:600;text-decoration:underline}
.compartilhar{margin:28px 0 0;padding:18px 0 0;border-top:1px solid var(--linha)}
.compartilhar .mono{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--tinta-suave);margin:0 0 10px}
.cmp-botoes{display:flex;flex-wrap:wrap;gap:8px}
.cmp-btn{font:inherit;font-size:15px;font-weight:600;color:var(--vinil);background:var(--elevado);border:1px solid var(--linha-forte);border-radius:999px;padding:9px 16px;text-decoration:none;cursor:pointer;line-height:1.2}
.cmp-btn:hover{background:var(--recuado)}
.cmp-btn:focus-visible{outline:2px solid var(--selo);outline-offset:2px}
#cmp-nativo{background:var(--vinil);color:var(--papel);border-color:var(--vinil)}
.cmp-ok{font-size:14px;color:var(--mogiana);margin:8px 0 0;min-height:1em}
.news-aviso{font-size:14px;margin:4px 0 0;opacity:.75}

.blog-topo,.post,.obrigado{padding-top:56px}
.lista-posts{list-style:none;margin:0;padding:0;border-top:2px solid var(--vinil)}
.lista-posts li a{display:grid;gap:10px;padding:28px 0;border-bottom:1px solid var(--linha-forte);text-decoration:none}
.lista-posts .mono{color:var(--selo-texto)}
.lista-posts h2{font-size:clamp(32px,5vw,48px)}
.lista-posts p:not(.mono){color:var(--tinta-suave)}
.lista-posts .mais{font-weight:600}
.post h1{font-size:clamp(44px,7vw,80px);margin-bottom:20px}
.linha-fina{font-size:21px;color:var(--tinta-suave);margin-bottom:36px}
.texto{display:grid;gap:20px;font-size:18px;line-height:1.65}
.texto h2{font-size:34px;margin-top:20px}
.texto a:not(.btn){color:var(--selo-texto)}
.post{padding-bottom:88px}
.news .ponto{color:var(--vinil)}
.texto figure{margin:8px 0}
.texto figure img{border-radius:6px}
.texto figcaption{font:13px/1.4 var(--mono);color:var(--tinta-suave);margin-top:8px}
.texto .disco-link{display:grid;grid-template-columns:96px 1fr;gap:16px;align-items:center;padding:14px;border:1px solid var(--linha);border-radius:6px;background:var(--elevado);text-decoration:none;color:var(--vinil)}
.texto .disco-link img{border-radius:4px}
.texto .disco-link b{font-family:var(--display);font-size:24px;font-variation-settings:'wdth' 75;display:block;line-height:1}
.obrigado .wrap{display:grid;gap:20px}
.obrigado p:not(.mono){font-size:19px}
'''


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    shutil.copytree(os.path.join(BASE, 'img'), os.path.join(OUT, 'img'))
    for d in ('whats', 'vender'):
        shutil.copytree(os.path.join(BASE, d), os.path.join(OUT, d))
    raw = json.load(open(os.path.join(HERE, 'products.json'), encoding='utf-8'))
    prods = [parse(o) for o in raw]
    ordem = json.load(open(os.path.join(HERE, 'ordem.json'))) if os.path.exists(os.path.join(HERE, 'ordem.json')) else []
    prods.sort(key=lambda p: (p['vendido'], ordem.index(p['id']) if p['id'] in ordem else 99, -float(p['price'])))
    imgsmap, cards = {}, []
    for p in prods:
        pdir = os.path.join(OUT, 'loja', p['slug'])
        imgs = fotos(p, pdir, next(o['imgs'] for o in raw if o['id'] == p['id']))
        if not imgs:
            print('aviso: sem fotos, fora do site:', p['name'] if 'name' in p else p['title']); continue
        imgsmap[p['id']] = imgs
        open(os.path.join(pdir, 'index.html'), 'w', encoding='utf-8').write(produto_page(p, imgs))
        cards.append(card(p, imgs))
    prods = [p for p in prods if p['id'] in imgsmap]
    open(os.path.join(OUT, 'loja', 'index.html'), 'w', encoding='utf-8').write(loja_page(prods, cards))
    ps = posts()
    for m in ps:
        d = os.path.join(OUT, 'blog', m['slug']); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(post_page(m))
    os.makedirs(os.path.join(OUT, 'blog'), exist_ok=True)
    open(os.path.join(OUT, 'blog', 'index.html'), 'w', encoding='utf-8').write(blog_page(ps))
    os.makedirs(os.path.join(OUT, 'vender-colecao'), exist_ok=True)
    open(os.path.join(OUT, 'vender-colecao', 'index.html'), 'w', encoding='utf-8').write(vender_page())
    open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8').write(sitemap(prods, ps))
    open(os.path.join(OUT, 'robots.txt'), 'w', encoding='utf-8').write(f'User-agent: *\nAllow: /\nDisallow: /obrigado/\n\nSitemap: {SITE}/sitemap.xml\n')
    os.makedirs(os.path.join(OUT, 'obrigado'), exist_ok=True)
    open(os.path.join(OUT, 'obrigado', 'index.html'), 'w', encoding='utf-8').write(obrigado_page())
    h, css = home(prods, imgsmap)
    open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(h)
    os.makedirs(os.path.join(OUT, 'css'), exist_ok=True)
    open(os.path.join(OUT, 'css', 'site.css'), 'w', encoding='utf-8').write(css.strip() + '\n' + EXTRA_CSS)
    print('ok', len(prods), 'discos,', len(ps), 'posts')


if __name__ == '__main__':
    main()
