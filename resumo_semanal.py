#!/usr/bin/env python3
"""Resumo semanal da loja a partir de products.json (sem login na Nuvemshop).

Mostra: discos vendidos nos últimos 7 dias e o total, estoque disponível e seu valor,
e os discos parados há mais tempo. Uso: python3 resumo_semanal.py
"""
import json, os
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, 'products.json'), encoding='utf-8'))
hoje = date.today()
corte = (hoje - timedelta(days=7)).isoformat()
brl = lambda v: ('R$ %.2f' % float(v)).replace('.', ',')

vend = [o for o in d if o.get('vendido') and (o.get('vendido_em') or '') >= corte]
disp = [o for o in d if not o.get('vendido')]
print(f'Resumo da semana até {hoje.strftime("%d/%m/%Y")}')
print(f'Vendidos na semana: {len(vend)}' + (f' · {brl(sum(float(o["price"]) for o in vend))} (preço de tabela)' if vend else ''))
for o in vend:
    print(f'  - {o["name"]} · {brl(o["price"])} · {o.get("vendido_em")}')
print(f'À venda: {len(disp)} discos · {brl(sum(float(o["price"]) for o in disp))} em estoque')
parados = sorted(disp, key=lambda o: o.get('desde') or '')[:5]
if parados:
    print('Parados há mais tempo:')
    for o in parados:
        dias = (hoje - date.fromisoformat(o.get('desde') or hoje.isoformat())).days
        print(f'  - {o["name"]} · {brl(o["price"])} · {dias} dias')
