#!/usr/bin/env python3
"""Atualiza products.json a partir da loja Nuvemshop (página pública).

- Disco que continua na loja: atualiza preço, estoque, nome, descrição e categoria.
- Disco com estoque 0 ou que sumiu da loja: fica no site marcado "vendido": true.
- Disco novo na loja: entra em products.json, mas só aparece no site quando as fotos
  dele estiverem em fotos/ (o build avisa quais faltam).

Uso: python3 sync_loja.py   (imprime um resumo do que mudou)
"""
import html, json, os, re, sys, urllib.request
from datetime import date
HOJE = date.today().isoformat()

HERE = os.path.dirname(os.path.abspath(__file__))
LOJA = 'https://campinasvinil.lojavirtualnuvem.com.br'
UA = {'User-Agent': 'Mozilla/5.0 (compatible; campinasvinil-site-sync)'}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode('utf-8', 'replace')


def lista_urls():
    urls, pagina = [], 1
    while True:
        try:
            s = get(f'{LOJA}/produtos/' + (f'page/{pagina}/' if pagina > 1 else ''))
        except Exception:
            break
        achou = [u for u in dict.fromkeys(re.findall(rf'href="({re.escape(LOJA)}/produtos/[^"/?]+/)(?:\?[^"]*)?"', s)) if u not in urls]
        if not achou:
            break
        urls += achou
        pagina += 1
        if pagina > 30:
            break
    return urls


def le_produto(u):
    s = get(u)
    a = s.find('id="single-product"')
    b = s.find('js-product-related') if 'js-product-related' in s else len(s)
    sec = s[a:b]
    pid = re.search(r'name="add_to_cart" value="(\d+)"', sec).group(1)
    dv = json.loads(html.unescape(re.search(r'data-variants="([^"]+)"', sec).group(1)))[0]
    gal = sec[:sec.find('product_form')]
    imgs = list(dict.fromkeys(re.findall(r'(//dcdn-us\.mitiendanube\.com/stores/\d+/\d+/\d+/products/[^"\s]+?)-(?:\d+)-0\.(?:webp|jpg)', gal)))
    d = re.search(r'class="[^"]*user-content[^"]*"[^>]*>(.*?)</div>', sec, re.S)
    og = re.search(r'<meta property="og:title" content="([^"]*)"', s)
    cat = re.findall(r'"name": "([^"]+)",\s*"item": "' + re.escape(LOJA) + r'/(?!produtos)[^"]+"', s)
    return dict(id=pid, variant=dv.get('id'), name=html.unescape(og.group(1)) if og else '',
                price=dv['price_number'], pix=dv.get('price_with_payment_discount_short'),
                stock=dv.get('stock'), available=dv.get('available'), url=u, imgs=imgs,
                desc_html=(d.group(1).strip() if d else ''), cat=cat[:1])


def main():
    path = os.path.join(HERE, 'products.json')
    antigos = {o['id']: o for o in json.load(open(path, encoding='utf-8'))}
    vistos, mudou = set(), []
    urls = lista_urls()
    ativos = [o for o in antigos.values() if not o.get('vendido')]
    # trava de segurança: se a leitura da loja falhar, não marca nada como vendido
    if not urls or len(urls) < len(ativos) / 2:
        print(f'ERRO: só achei {len(urls)} produtos na loja (esperava ~{len(ativos)}). Nada foi alterado.')
        sys.exit(1)
    for u in urls:
        try:
            n = le_produto(u)
        except Exception as ex:  # página fora do padrão: mantém o que tinha
            print('aviso: não li', u, ex, file=sys.stderr)
            continue
        vistos.add(n['id'])
        velho = antigos.get(n['id'])
        if not velho:
            mudou.append(f"NOVO: {n['name']} (R$ {n['price']})")
            n['desde'] = HOJE
            antigos[n['id']] = n
            continue
        for k in ('price', 'stock', 'name', 'desc_html', 'cat', 'url', 'imgs', 'available'):
            if velho.get(k) != n[k]:
                if k in ('price', 'stock'):
                    mudou.append(f"{n['name']}: {k} {velho.get(k)} -> {n[k]}")
                velho[k] = n[k]
        vend = not ((n.get('stock') or 0) > 0)
        if vend and not velho.get('vendido'):
            mudou.append(f"VENDIDO: {n['name']}")
            velho['vendido_em'] = HOJE
        velho['vendido'] = vend
    if len(vistos) < len(urls) / 2:
        print(f'ERRO: só consegui ler {len(vistos)} de {len(urls)} produtos. Nada foi alterado.')
        sys.exit(1)
    for pid, o in antigos.items():
        if pid not in vistos and not o.get('vendido'):
            o['vendido'] = True
            o['vendido_em'] = HOJE
            mudou.append(f"SAIU DA LOJA (marcado vendido): {o['name']}")
    json.dump(list(antigos.values()), open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('\n'.join(mudou) if mudou else 'sem mudanças')


if __name__ == '__main__':
    main()
